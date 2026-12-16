"""The stopped-run release check, built INTO the job (RunPod route): no outside runner, no GPU in these tests.

An edit job with `"release_check": {"stop_after_steps": N}` stops itself after N denoising steps of its first candidate
(a private exception raised from the pipeline's per-step hook, callback_on_step_end), runs the GPU cell's release step
unchanged, reads the memory, and makes every candidate again in a second pass. The real cells of a built notebook run
here against a stand-in torch that keeps a small memory ledger, and stand-in pipelines that call the step hook the way
diffusers does. Nothing here has run on a GPU: these tests prove the job's logic, never a memory figure."""
import contextlib
import importlib.metadata
import io
import json
import pathlib
import sys
import types
from unittest.mock import MagicMock, patch

from eav import colab_jobs
from tests import test_edit as te
from tests._notebook_cells import pipeline
from tests.test_edit_resume import GIB, Fakes, ResumeCase, job_json
from tests.test_stopped_run_release import FakeTensor

MASK = {"boxes": [[10, 10, 30, 30]], "grow": 2, "feather": 2}
MODEL_GIB = 39.0


class MemFakes(Fakes):
    """Fakes plus a memory ledger: a loaded pipeline holds MODEL_GIB on the 'card' as a FakeTensor, a step adds
    transient memory, and the pipelines call callback_on_step_end after each step like diffusers does."""

    def __init__(self, *a, stubborn=False, ignore_hook=False, step_gib=lambda call: 2.0, fail_at=None, **k):
        super().__init__(*a, **k)
        self.events, self.hook_given, self.stubborn, self.ignore_hook = [], [], stubborn, ignore_hook
        self.step_gib, self.fail_at, self.activation, self.peak, self.pipe_calls = step_gib, fail_at, 0.0, 0.0, 0

    def allocated_gib(self):
        return sum(t.gib for t in list(FakeTensor.alive) if t.is_cuda and getattr(t, "owner", None) is self) \
            + self.activation

    def run(self, args, **kw):
        if "--query-gpu=memory.used" in args:
            return types.SimpleNamespace(returncode=0, stdout="%d\n" % (self.allocated_gib() * 1024 + 300), stderr="")
        return MagicMock()

    def modules(self):
        mods = super().modules()
        fakes, torch, d = self, mods["torch"], mods["diffusers"]
        torch.Tensor = FakeTensor
        torch.empty = lambda n, dtype=None: ("empty", n, dtype)
        cuda = torch.cuda
        cuda.is_available = lambda: True

        def alloc():
            fakes.events.append("memory_allocated")
            return int(fakes.allocated_gib() * GIB)

        def empty_cache():
            fakes.events.append("empty_cache")

        def reset():
            fakes.events.append("reset_peak")
            fakes.peak = fakes.allocated_gib()

        cuda.memory_allocated = alloc
        cuda.memory_reserved = lambda: int((fakes.allocated_gib() + 1) * GIB)
        cuda.max_memory_allocated = lambda: int(max(fakes.peak, fakes.allocated_gib()) * GIB)
        cuda.max_memory_reserved = lambda: int((max(fakes.peak, fakes.allocated_gib()) + 1) * GIB)
        cuda.reset_peak_memory_stats = reset
        cuda.empty_cache = empty_cache

        pipe_cls = d.QwenImageEditPlusPipeline
        real_load = pipe_cls.from_pretrained.__func__

        def load(cls, repo, **kw):
            inst = real_load(cls, repo, **kw)
            inst.weights = FakeTensor(MODEL_GIB, stubborn=fakes.stubborn)
            inst.weights.owner = fakes
            fakes.events.append("load")
            fakes.peak = max(fakes.peak, fakes.allocated_gib())
            return inst
        pipe_cls.from_pretrained = classmethod(load)

        for cls in (pipe_cls, d.QwenImageEditInpaintPipeline):
            def call(this, *a, _orig=cls.__call__, **kw):
                hook = kw.pop("callback_on_step_end", None)
                fakes.hook_given.append(hook is not None)
                n = fakes.pipe_calls
                fakes.pipe_calls += 1
                try:
                    for i in range(kw["num_inference_steps"]):
                        fakes.activation = fakes.step_gib(n)
                        fakes.peak = max(fakes.peak, fakes.allocated_gib())
                        fakes.events.append(("step", n, i))
                        if fakes.fail_at == (n, i):
                            raise RuntimeError("an ordinary failure inside the pipeline")
                        if hook is not None and not fakes.ignore_hook:
                            try:
                                hook(this, i, 0, {"latents": None})
                            except Exception:   # a handler between the hook and the job: it must not take the stop
                                fakes.events.append("swallowed")
                finally:
                    fakes.activation = 0.0   # the step's memory is gone when the call ends, however it ends
                return _orig(this, *a, **kw)
            cls.__call__ = call
        return mods


class InJobCase(ResumeCase):
    """ResumeCase.session, with nvidia-smi answered by the fakes (the base patches subprocess.run with a bare mock)."""

    def session(self, fakes=None, manifest=True):
        fakes = self.fakes = fakes or MemFakes()
        g = {}
        fakes.globals = g
        try:
            with patch.dict(sys.modules, fakes.modules()), patch("subprocess.run", side_effect=fakes.run), \
                    patch.object(importlib.metadata, "distribution",
                                 lambda name: types.SimpleNamespace(version="1.0", read_text=lambda f: None)):
                run, config, clock, verify, gen, man = pipeline(self.cells)
                exec(run, g)
                g["RUN"] = True
                exec(config, g)
                g.update(DRIVE_JOB_DIR=str(self.drive), DEADLINE_SECONDS=1000, LICENCES={"repo": "apache-2.0"})
                exec(clock, g)
                exec(verify, g)
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    try:
                        exec(gen, g)
                    finally:
                        self.said = said.getvalue()
                if manifest:
                    exec(man, g)
        finally:
            if "STOP_GUARD" in g:
                g["STOP_GUARD"].cancel()
            if "HEARTBEAT_STOP" in g:
                g["HEARTBEAT_STOP"].set()
        self.g = g
        return g

    def build(self, *items, **spec):
        job = colab_jobs.build_job("edit", self.record,
                                   {"target": "film-01", "items": list(items) or [te.item(candidates=2, mask=MASK)],
                                    "min_vram_gib": 70, **spec},
                                   self.ledger, te.RATES, self.out, month="2026-11")
        self.load(job)
        return job

    def readings(self):
        if not (self.drive / "progress.jsonl").is_file():
            return []
        return [r["release_check_reading"] for r in self.rows() if "release_check_reading" in r]

    def setUp(self):
        super().setUp()
        te.imported(self.record, "stills", te.BASE_JOB, "film-01",
                    {"f01s007-4.png": te.png((1, 2, 3)), "f01s008-1.png": te.png((4, 5, 6))})
        te.imported(self.record, "stills", te.CAND_JOB, "film-01",
                    {te.SOURCE_FILE: te.png(), "f01s007-4--c1.png": te.png((9, 9, 9))})


class BuildTests(InJobCase):
    def test_an_ordinary_edit_job_is_unchanged(self):
        job = self.build(job_id="edit-plain")
        self.assertNotIn("release_check", job_json(job))
        text = "\n".join(self.cells)
        self.assertNotIn("_ReleaseCheckStop", text)
        self.assertNotIn("release_check_in_job", text)
        self.assertIn("**STEP_HOOK", text)   # the one added word of the ordinary cell: nothing sets it, so it adds nothing
        self.assertNotIn("Release check inside the job", self.intro)

    def test_the_spec_key_reaches_job_json_with_a_default_of_ten_steps(self):
        self.assertEqual(job_json(self.build(job_id="edit-rc-1", release_check={}))["release_check"],
                         {"stop_after_steps": 10})
        self.assertEqual(job_json(self.build(job_id="edit-rc-2", release_check={"stop_after_steps": 3}))
                         ["release_check"], {"stop_after_steps": 3})
        self.assertIn("Release check inside the job", self.intro)
        self.assertIn("Nobody interrupts it", self.intro)

    def test_a_check_that_could_not_test_or_could_not_compare_is_refused(self):
        for bad, why in (({"stop_after_steps": 40}, "from 1 to 39"), ({"stop_after_steps": 0}, "from 1 to 39"),
                         ({"stop_after_steps": True}, "from 1 to 39"), ({"stop": 5}, "one optional key"),
                         ("yes", "one optional key")):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, why):
                self.build(job_id="edit-rc-bad", release_check=bad)
        with self.assertRaisesRegex(ValueError, "bf16"):
            self.build(job_id="edit-rc-small", release_check={}, min_vram_gib=30)
        with self.assertRaisesRegex(ValueError, "no L4 fallback"):
            self.build(job_id="edit-rc-fb", release_check={}, gpu_fallback="l4")

    def test_the_forecast_reserves_one_more_image_for_the_stopped_first_pass(self):
        spec = {"target": "film-01", "items": [te.item(candidates=3)], "min_vram_gib": 70}
        plain = colab_jobs.derive_compute("edit", spec, te.RATES, 3)
        checked = colab_jobs.derive_compute("edit", {**spec, "release_check": {}}, te.RATES, 3)
        self.assertEqual(plain["steps"], 40)
        self.assertGreater(checked["steps"], plain["steps"])
        self.assertEqual(checked["items"], plain["items"])   # still three pictures expected


class InJobRunTests(InJobCase):
    def run_check(self, fakes=None, stop=3, **build):
        self.build(job_id="edit-rc", release_check={"stop_after_steps": stop}, **build)
        return self.session(fakes or MemFakes())

    # --- what is caught ---

    def test_the_stop_is_a_private_base_exception_nothing_else_would_swallow(self):
        g = self.run_check()
        cls = g["_ReleaseCheckStop"]
        self.assertTrue(issubclass(cls, BaseException))
        for other in (Exception, KeyboardInterrupt, SystemExit):
            self.assertFalse(issubclass(cls, other), other)
        self.assertEqual(cls.__mro__[1], BaseException)
        self.assertEqual(sum(1 for c in "\n".join(self.cells).split("except ") if c.startswith("_ReleaseCheckStop")), 1)

    def test_a_handler_for_ordinary_exceptions_between_the_hook_and_the_job_cannot_take_the_stop(self):
        fakes = MemFakes()
        self.run_check(fakes)
        self.assertNotIn("swallowed", fakes.events)
        self.assertIn("empty_cache", fakes.events)   # the stop reached the job, which went on to the release step

    def test_the_hook_is_the_pipelines_own_per_step_callback_and_stops_after_n_steps(self):
        fakes = MemFakes()
        self.run_check(fakes, stop=3)
        steps = [e for e in fakes.events if isinstance(e, tuple) and e[0] == "step" and e[1] == 0]
        self.assertEqual([e[2] for e in steps], [0, 1, 2], "the first call ran three steps and no more")
        self.assertEqual(fakes.hook_given[0], True)
        info = self.manifest()["model"]["release_check_in_job"]
        self.assertEqual((info["stop_after_steps_asked"], info["stopped_after_steps"]), (3, 3))
        self.assertEqual(info["stopped_item"], "f01s007-4--c1")

    def test_another_exception_in_pass_one_still_fails_the_job(self):
        fakes = MemFakes(fail_at=(0, 1))
        self.build(job_id="edit-rc-fail", release_check={"stop_after_steps": 3})
        with self.assertRaisesRegex(RuntimeError, "an ordinary failure inside the pipeline"):
            self.session(fakes, manifest=False)
        self.assertNotIn("empty_cache", fakes.events, "the release step must not run after an ordinary failure")
        self.assertEqual(fakes.events.count("load"), 1, "no second pass")
        self.assertEqual(self.readings(), [])
        self.assertFalse((self.drive / "manifest.json").exists())

    def test_a_keyboard_interrupt_is_not_taken_for_the_check(self):
        class Hook(MemFakes):
            def modules(self):
                mods = super().modules()
                real = mods["diffusers"].QwenImageEditPlusPipeline.__call__

                def call(this, *a, **kw):
                    kw["callback_on_step_end"] = lambda *x: (_ for _ in ()).throw(KeyboardInterrupt())
                    return real(this, *a, **kw)
                mods["diffusers"].QwenImageEditPlusPipeline.__call__ = call
                mods["diffusers"].QwenImageEditInpaintPipeline.__call__ = (
                    lambda this, *a, **kw: call(this, *a, **kw))
                return mods
        self.build(job_id="edit-rc-kbd", release_check={"stop_after_steps": 3})
        fakes = Hook()
        with self.assertRaises(KeyboardInterrupt):
            self.session(fakes, manifest=False)
        self.assertNotIn("empty_cache", fakes.events)

    def test_a_pass_one_that_never_reaches_the_stop_fails_instead_of_passing_silently(self):
        fakes = MemFakes(ignore_hook=True)
        self.build(job_id="edit-rc-ignored", release_check={"stop_after_steps": 3})
        with self.assertRaisesRegex(RuntimeError, "nothing was tested"):
            self.session(fakes, manifest=False)
        self.assertEqual(fakes.events.count("load"), 1, "no release step and no second pass")
        self.assertEqual(self.readings(), [{"at": "pass_one_not_stopped", "steps_seen": 0}])
        self.assertIs(self.rows()[-1]["interrupt_made_inside_job"], False)

    def test_a_hook_that_is_never_called_ends_pass_one_before_a_second_candidate(self):
        fakes = MemFakes(ignore_hook=True)   # two candidates in the spec; without the guard pass one would make both
        self.build(job_id="edit-rc-guard", release_check={"stop_after_steps": 3})
        with self.assertRaisesRegex(RuntimeError, "nothing was tested"):
            self.session(fakes, manifest=False)
        self.assertEqual(fakes.pipe_calls, 1, "pass one stops when a second candidate would start")
        self.assertEqual(fakes.events.count("reset_peak"), 1, "the peak-reset wrapper is taken off again")
        self.assertEqual(self.readings(), [{"at": "pass_one_not_stopped", "steps_seen": 0}])

    def test_a_card_that_held_nothing_at_the_stop_is_never_reported_as_released(self):
        fakes = MemFakes()
        fakes.allocated_gib = lambda: 0.2   # nothing of the stopped run is on the card
        self.build(job_id="edit-rc-empty", release_check={"stop_after_steps": 3})
        with self.assertRaisesRegex(RuntimeError, "nothing was tested"):
            self.session(fakes, manifest=False)
        self.assertEqual([r["at"] for r in self.readings()], ["before_release"])
        self.assertEqual(fakes.events.count("load"), 1, "no second pass is paid for")

    def test_the_manifest_does_not_say_in_full_for_a_second_pass_that_stopped_early(self):
        self.run_check()
        self.assertIs(self.manifest()["model"]["release_check_in_job"]["second_pass"]
                      ["ran_in_full_through_the_edit_cell"], True)
        text = (pathlib.Path(colab_jobs.__file__).parent / "templates" / "edit_release_check_cell.py.txt").read_text()
        self.assertIn('"ran_in_full_through_the_edit_cell": not globals().get("INCOMPLETE", False)', text)

    # --- the order of things ---

    def test_the_existing_release_step_runs_between_the_two_passes(self):
        fakes = MemFakes()
        self.run_check(fakes)
        ev = fakes.events
        stop = max(i for i, e in enumerate(ev) if isinstance(e, tuple) and e[1] == 0)   # last step of pass one
        second_load = [i for i, e in enumerate(ev) if e == "load"][1]
        release = [i for i, e in enumerate(ev) if e == "empty_cache" and stop < i < second_load]
        self.assertTrue(release, "the release step's empty_cache is not between the passes")
        self.assertIn("An earlier run in this session was stopped with", self.said)   # the release step's own words
        self.assertIn("still holds from an earlier run: 0.00 GiB", self.said)
        self.assertEqual(ev.count("load"), 2)

    def test_the_release_step_is_the_gpu_cells_own_text_not_a_second_implementation(self):
        self.build(job_id="edit-rc-text", release_check={})
        cell = [c for c in self.cells if "_ReleaseCheckStop" in c][0]
        ns = {"RUN": True}
        head = cell[:cell.index("STOP_AFTER_STEPS =")]
        exec(head, ns)
        self.assertEqual(ns["RELEASE_SOURCE"], colab_jobs._RELEASE)
        self.assertIn(colab_jobs._RELEASE, colab_jobs._GPU)
        edit = (colab_jobs._TEMPLATES / "edit_cell.py.txt").read_text()
        self.assertEqual(ns["EDIT_SOURCE"], edit)

    def test_the_readings_are_recorded_in_order_before_and_after_the_release_and_at_the_peak(self):
        fakes = MemFakes()
        self.run_check(fakes)
        rows = self.readings()
        self.assertEqual([r["at"] for r in rows], ["before_release", "after_release", "second_pass_peak"])
        before, after, peak = rows
        self.assertEqual(before["torch_memory_allocated_gib"], MODEL_GIB + 0.0)
        self.assertEqual(after["torch_memory_allocated_gib"], 0.0)
        self.assertEqual(before["torch_memory_reserved_gib"], MODEL_GIB + 1)   # the stand-in reserves 1 GiB more
        self.assertEqual(before["nvidia_smi_used_mib"], int(MODEL_GIB * 1024 + 300))
        self.assertEqual(after["nvidia_smi_used_mib"], 300)
        for r in (before, after):
            self.assertEqual(set(r), {"at", "torch_memory_allocated_bytes", "torch_memory_reserved_bytes",
                                      "torch_memory_allocated_gib", "torch_memory_reserved_gib", "nvidia_smi_used_mib"})
        self.assertEqual(set(peak), {"at", "torch_max_memory_allocated_bytes", "torch_max_memory_reserved_bytes",
                                     "torch_max_memory_allocated_gib", "torch_max_memory_reserved_gib"})
        self.assertTrue(all(r.get("interrupt_made_inside_job") is True for r in self.rows()
                            if "release_check_reading" in r))
        manifest_rows = self.manifest()["model"]["release_check_in_job"]["readings"]
        self.assertEqual([manifest_rows["before_release"], manifest_rows["after_release"]], rows[:2])
        # the peaks are taken after a reset that comes after the release step and before pass two's load
        ev = fakes.events
        stop = max(i for i, e in enumerate(ev) if isinstance(e, tuple) and e[1] == 0)
        release = ev.index("empty_cache", stop)
        reset = ev.index("reset_peak", stop)
        self.assertLess(release, reset)
        self.assertLess(reset, [i for i, e in enumerate(ev) if e == "load"][1])

    def test_a_smi_that_cannot_be_read_is_null_not_invented(self):
        fakes = MemFakes()
        fakes.run = lambda args, **kw: types.SimpleNamespace(returncode=9, stdout="", stderr="no")
        self.run_check(fakes)
        self.assertEqual([r["nvidia_smi_used_mib"] for r in self.readings()[:2]], [None, None])

    # --- pass two ---

    def test_pass_two_makes_every_candidate_through_the_normal_cell_without_the_hook(self):
        fakes = MemFakes()
        self.run_check(fakes)
        self.assertEqual(fakes.calls, [123, 124], "both candidates were generated, in order, by the ordinary calls")
        self.assertEqual(fakes.hook_given, [True, False, False], "only pass one's first call carried the hook")
        m = self.manifest()
        self.assertEqual((m["status"], sorted(m["outputs"])), ("COMPLETE", ["f01s007-4--c1.png", "f01s007-4--c2.png"]))
        self.assertEqual(self.g["STEP_HOOK"], {}, "pass two ran with no hook")
        for facts in m["model"]["mask_items"].values():   # the mask and pixel-preservation checks still ran
            self.assertEqual(facts["outside_px"], 0)
        self.assertEqual([r["key"] for r in self.rows() if r.get("file")], ["f01s007-4--c1", "f01s007-4--c2"])
        self.assertEqual(sorted(m["model"]["peak_vram_gib"]), ["f01s007-4--c1", "f01s007-4--c2"])
        info = m["model"]["release_check_in_job"]
        self.assertEqual(info["second_pass"]["items_made"], ["f01s007-4--c1", "f01s007-4--c2"])
        self.assertIs(info["second_pass"]["ran_in_full_through_the_edit_cell"], True)
        self.assertIs(info["second_pass"]["reset_peak_memory_stats_before"], True)

    def test_nothing_is_written_by_the_stopped_pass(self):
        fakes = MemFakes(fail_at=None)
        self.run_check(fakes)
        first_write = [r for r in self.rows() if r.get("file")][0]
        readings_before = [i for i, r in enumerate(self.rows()) if "release_check_reading" in r]
        self.assertLess(readings_before[0], self.rows().index(first_write))

    def test_the_peak_is_the_largest_of_the_whole_second_pass_not_only_the_last_candidate(self):
        fakes = MemFakes(step_gib=lambda call: {0: 5.0, 1: 8.0, 2: 2.0}[call])
        self.run_check(fakes)
        peak = self.readings()[2]
        self.assertEqual(peak["torch_max_memory_allocated_gib"], MODEL_GIB + 8.0)
        self.assertEqual(peak["torch_max_memory_reserved_gib"], MODEL_GIB + 9.0)
        per_item = self.manifest()["model"]["release_check_in_job"]["second_pass"]["per_item_peak_vram_gib"]
        self.assertEqual(per_item["f01s007-4--c2"], MODEL_GIB + 2.0)   # the normal per-candidate figure is its own

    # --- the manifest ---

    def test_the_manifest_says_the_interrupt_was_made_inside_the_job(self):
        self.run_check()
        info = self.manifest()["model"]["release_check_in_job"]
        self.assertIs(info["interrupt_made_inside_job"], True)
        self.assertIn("no outside runner", info["interrupt"])
        self.assertIn("callback_on_step_end", info["interrupt"])
        self.assertIn("BaseException", info["stop_exception"])
        self.assertIn("unchanged", info["release_step"])
        self.assertIn("release check: held after the release", self.said)

    # --- the verdict ---

    def test_the_verdict_rule_is_the_release_steps_own_one_gib_rule(self):
        self.assertIn("_held >= 1", colab_jobs._RELEASE)   # the number and comparison this check copies
        template = (colab_jobs._TEMPLATES / "edit_release_check_cell.py.txt").read_text()
        self.assertIn("HELD_LIMIT_GIB = 1\n", template)
        self.assertIn("not HELD_AFTER_RELEASE_GIB >= HELD_LIMIT_GIB", template)
        self.assertIn("torch.cuda.memory_allocated", colab_jobs._RELEASE)   # the same quantity: allocated, not reserved
        self.run_check()
        info = self.manifest()["model"]["release_check_in_job"]
        self.assertEqual((info["held_after_release_gib"], info["held_limit_gib"], info["released"]), (0.0, 1, True))
        self.assertIn("1 GiB or more", info["verdict_rule"])

    def test_a_stopped_model_that_will_not_let_go_is_reported_as_not_released(self):
        fakes = MemFakes(stubborn=True)
        self.run_check(fakes)
        info = self.manifest()["model"]["release_check_in_job"]
        self.assertEqual((info["held_after_release_gib"], info["released"]), (MODEL_GIB, False))
        self.assertEqual(self.readings()[1]["torch_memory_allocated_gib"], MODEL_GIB)
        self.assertIn("did not let go of its model", self.said)

    def test_a_failed_second_pass_still_leaves_the_readings_in_the_journal(self):
        fakes = MemFakes(fail_at=(1, 4))   # an ordinary failure in pass two's first candidate
        self.build(job_id="edit-rc-oom", release_check={"stop_after_steps": 3})
        with self.assertRaisesRegex(RuntimeError, "ordinary failure"):
            self.session(fakes, manifest=False)
        self.assertEqual([r["at"] for r in self.readings()], ["before_release", "after_release"])
