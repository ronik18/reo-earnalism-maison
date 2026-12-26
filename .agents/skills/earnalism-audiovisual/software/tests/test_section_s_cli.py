"""The CLI side of the one-time section S exception: the register is read by the run, close, supersede, import
and adopt paths. Synthetic fixtures only; no network, GPU, provider call or real record or ledger."""
import argparse
import hashlib
import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from eav import adopt, cli, colab_jobs as jobs, mediastore
from eav.record import Record
from tests import test_thakurda_section_s_job as fixture

LEDGER_REL = "../one-run-fixture-ledger.json"


class RunFixture(unittest.TestCase):
    """A section S record with a pinned ledger, built on the one-run fixture."""

    def setUp(self):
        self.case = fixture.SectionSOneRunTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.rec, self.ledger, self.root = self.case.rec, self.case.ledger, self.case.root
        self.rec.data["ledger"] = LEDGER_REL
        self.rec._save()

    def register(self):
        return Record.load(self.rec.root).data["section_s_run"]

    def states(self):
        return [r["state"] for r in self.register()["runs"]]

    def fallback(self):
        first = self.case.build("section-s-first")
        jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", self.case.outcome(first),
                                   ledger=self.ledger)
        return first, self.case.build("section-s-fallback", route="runpod")

    def args(self, **kw):
        return argparse.Namespace(root=self.rec.root, ledger=None, job_id=kw.pop("job_id", None), **kw)


class ModalJobGateTests(RunFixture):
    def modal_job(self, job_id, backend, stage):
        return cli._modal_job(Record.load(self.rec.root), job_id, self.ledger, backend, stage)

    def test_modal_is_refused_outright_and_nothing_is_marked(self):
        first, second = self.fallback()
        for job_id in (first["job_id"], second["job_id"]):
            for stage in ("request", "run", "dry"):
                with self.subTest(job=job_id, stage=stage), self.assertRaisesRegex(cli.Stop, "Modal is never used"):
                    self.modal_job(job_id, "modal", stage)
        self.assertEqual(self.states(), ["void", "built"])

    def test_the_colab_run_is_never_run_on_runpod_voided_or_not(self):
        first = self.case.build("section-s-first")
        with self.assertRaisesRegex(cli.Stop, "not the RunPod replacement"):
            self.modal_job(first["job_id"], "runpod", "request")
        self.assertEqual(self.states(), ["built"])
        jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", self.case.outcome(first),
                                   ledger=self.ledger)
        self.case.build("section-s-fallback", route="runpod")
        with self.assertRaisesRegex(cli.Stop, "not the RunPod replacement"):
            self.modal_job(first["job_id"], "runpod", "request")
        self.assertEqual(self.states(), ["void", "built"])

    def test_the_request_stage_checks_only_and_never_marks(self):
        _, second = self.fallback()
        with patch.object(jobs, "mark_section_s_attempt_started", side_effect=AssertionError("marked in _modal_job")):
            row = self.modal_job(second["job_id"], "runpod", "request")
        self.assertEqual(row["job_id"], second["job_id"])
        self.assertEqual(self.states(), ["void", "built"])

    def request(self, second, fail=None, mark=None):
        """cmd_modal_request on the replacement with every outside step recorded; `fail` names the step that fails."""
        import re
        order = []

        def step(name, result=None):
            def run(*a, **k):
                order.append(name)
                if fail == name:
                    raise {"preflight": cli.Stop("RunPod balance too low", "fund it"), "reserve": cli.Stop("cap", "x"),
                           "upload": mediastore.MediaError("R2 down"), "write": OSError("disk full"),
                           "rename": OSError("rename failed"), "envelope": cli.Stop("envelope refused", "x")}[name]
                return result
            return run
        sha = hashlib.sha256(Path(second["inputs_zip"]).read_bytes()).hexdigest()
        real = jobs.mark_section_s_attempt_started
        real_write, real_publish = cli.modal_requests.write_request, cli._publish_request
        self.files = []   # (step, request directory listing) at each of write, mark and rename

        def write(path, data):   # a real write (to the temporary name for section S), so the rename has a file
            step("write")()
            real_write(path, data)

        def publish(tmp, path):
            self.files.append(("rename", sorted(p.name for p in Path(path).parent.iterdir())))
            step("rename")()
            real_publish(tmp, path)

        def recording_mark(record, job_id, dispatcher):
            order.append("mark")
            self.files.append(("mark", sorted(p.name for p in Path(cli.modal_requests.request_path(
                self.rec.root, job_id)).parent.iterdir())))
            return mark(record, job_id, dispatcher) if mark else real(record, job_id, dispatcher)
        args = argparse.Namespace(root=self.rec.root, ledger=None, job_id=second["job_id"], backend="runpod",
                                  abandon=False, reason=None, colab_units=0.0, rates=None)
        with patch.object(cli.modal_requests, "repo_root", return_value=self.rec.root.parent), \
             patch.object(cli.modal_requests, "TITLE_ROOT_RE", re.compile(".*")), \
             patch.object(mediastore, "push_inputs", step("upload", {"sha256": sha})), \
             patch.object(cli, "_learn_first", step("learn")), \
             patch.object(cli, "_plan_or_stop", step("plan", {"gpu": "A100"})), \
             patch.object(cli, "_runpod_preflight", step("preflight")), \
             patch.object(cli, "_envelope_reserve", step("envelope", {"key": "k", "units": 1, "ledger": "l"})), \
             patch.object(cli, "_envelope_undo", step("envelope_undo")), \
             patch.object(cli, "_reserve_modal", step("reserve", (self.ledger, "run-1", 1.0, {"gpu": "A100"}))), \
             patch.object(cli.modal_requests, "write_request", write), \
             patch.object(cli, "_publish_request", publish), \
             patch.object(jobs, "mark_section_s_attempt_started", recording_mark):
            try:
                cli.cmd_modal_request(args)
                error = None
            except BaseException as e:
                error = e
        return order, error

    def test_a_refusal_or_upload_failure_before_the_end_leaves_the_register_built(self):
        _, second = self.fallback()
        for fail in ("preflight", "envelope", "reserve", "upload"):
            with self.subTest(fail=fail):
                order, error = self.request(second, fail=fail)
                self.assertIsNotNone(error)
                self.assertNotIn("mark", order)
                self.assertNotIn("write", order)
                self.assertEqual(self.states(), ["void", "built"])

    def test_success_marks_exactly_once_after_every_refusable_step_and_before_the_request_file(self):
        _, second = self.fallback()
        order, error = self.request(second)
        self.assertIsNone(error)
        self.assertEqual(order.count("mark"), 1)
        self.assertEqual(order[-3:], ["write", "mark", "rename"])   # R4-05: written, marked, then renamed into place
        self.assertLess(max(order.index(n) for n in ("upload", "plan", "preflight", "envelope", "reserve")),
                        order.index("mark"))
        self.assertEqual(self.states(), ["void", "attempt_started"])
        final = cli.modal_requests.request_path(self.rec.root, second["job_id"])
        self.assertTrue(final.is_file())
        self.assertEqual(sorted(p.name for p in final.parent.iterdir()), [final.name])   # no temporary file is left
        self.assertEqual(self.register()["runs"][-1]["dispatcher"],
                         f"eav modal-request --backend runpod {second['job_id']}")
        order, error = self.request(second)   # a second request finds the run started and writes nothing
        self.assertIsInstance(error, cli.Stop)
        self.assertNotIn("mark", order)
        self.assertNotIn("write", order)
        self.assertNotIn("rename", order)

    def test_a_failed_or_false_mark_stops_before_the_request_file_and_releases_the_row(self):
        _, second = self.fallback()
        for mark in (lambda *a: (_ for _ in ()).throw(ValueError("lock lost")), lambda *a: False):
            with self.subTest(mark=mark):
                order, error = self.request(second, mark=mark)
                self.assertIsInstance(error, cli.Stop)
                self.assertIn("was not marked started", str(error))
                self.assertNotIn("rename", order)   # R4-05: the request was written under a temporary name only
                self.assertIn("envelope_undo", order)
                self.assertEqual(self.states(), ["void", "built"])
                self.assertEqual(self.request_dir_names(second), [])   # the temporary file is removed

    def request_dir_names(self, second):
        folder = cli.modal_requests.request_path(self.rec.root, second["job_id"]).parent
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def test_r4_05_a_failed_write_uses_up_nothing_and_the_temporary_name_is_never_a_request(self):
        _, second = self.fallback()
        order, error = self.request(second, fail="write")
        self.assertIsInstance(error, OSError)
        self.assertEqual(self.states(), ["void", "built"])   # old order: marked first, so this was "attempt_started"
        self.assertNotIn("mark", order)
        self.assertIn("envelope_undo", order)
        self.assertEqual(self.request_dir_names(second), [])
        # while the mark runs the temporary file exists, under a name no request reader or workflow lists
        real, seen = jobs.mark_section_s_attempt_started, {}

        def spy(record, job_id, dispatcher):
            folder = cli.modal_requests.request_path(self.rec.root, job_id).parent
            seen["names"] = sorted(p.name for p in folder.iterdir())
            seen["globbed"] = sorted(p.name for p in folder.glob("*.json"))   # the workflow's own pattern
            seen["open"] = cli._open_request(Record.load(self.rec.root), job_id)
            return real(record, job_id, dispatcher)
        order, error = self.request(second, mark=spy)
        self.assertIsNone(error)
        self.assertEqual(len(seen["names"]), 1)
        self.assertEqual(seen["globbed"], [])
        self.assertIsNone(seen["open"])
        self.assertNotEqual(seen["names"][0], cli.modal_requests.request_path(self.rec.root, second["job_id"]).name)

    def test_a_failed_rename_after_the_mark_says_so_plainly_and_is_not_unmarked(self):
        _, second = self.fallback()
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            order, error = self.request(second, fail="rename")
        self.assertIsInstance(error, OSError)
        self.assertEqual(self.states(), ["void", "attempt_started"])
        self.assertIn("MARKED STARTED", out.getvalue())
        self.assertIn("no request file", out.getvalue())
        self.assertIn("nothing was sent", out.getvalue())
        self.assertIn("reconcile this by hand", out.getvalue())
        self.assertNotIn("envelope_undo", order)
        names = self.request_dir_names(second)   # the finished request waits under its temporary name, unlisted
        self.assertEqual(len(names), 1)
        self.assertFalse(names[0].endswith(".json"))
        # status names the state: started, no request file
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli._status_section_s(Record.load(self.rec.root), {"job_id": second["job_id"]})
        self.assertIn("attempt STARTED, no request file", out.getvalue())

    def test_status_says_nothing_for_an_ordinary_job_or_a_section_s_job_with_its_request_file(self):
        import contextlib
        import io
        _, second = self.fallback()
        jobs.mark_section_s_attempt_started(self.rec, second["job_id"], "fixture-dispatcher")
        rec = Record.load(self.rec.root)
        path = cli.modal_requests.request_path(rec.root, second["job_id"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}")
        for job_id in (second["job_id"], "ordinary-1"):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                cli._status_section_s(rec, {"job_id": job_id})
            self.assertEqual(out.getvalue(), "")

    def test_the_run_stage_needs_the_started_mark_and_the_dry_run_never_marks(self):
        _, second = self.fallback()
        with self.assertRaisesRegex(cli.Stop, "state built, not attempt_started"):
            self.modal_job(second["job_id"], "runpod", "run")
        with patch.object(jobs, "mark_section_s_attempt_started", side_effect=AssertionError("dry run marked")):
            self.assertEqual(self.modal_job(second["job_id"], "runpod", "dry")["job_id"], second["job_id"])
        self.assertEqual(self.states(), ["void", "built"])
        jobs.mark_section_s_attempt_started(self.rec, second["job_id"], "fixture-dispatcher")
        self.assertEqual(self.modal_job(second["job_id"], "runpod", "run")["job_id"], second["job_id"])
        self.assertEqual(self.states(), ["void", "attempt_started"])

    def test_a_spent_replacement_a_changed_packet_and_a_missing_register_entry_are_refused(self):
        _, second = self.fallback()
        notebook = Path(second["notebook"])
        raw = notebook.read_bytes()
        notebook.write_bytes(raw + b"\n")
        with self.assertRaises(cli.Stop):
            self.modal_job(second["job_id"], "runpod", "request")
        notebook.write_bytes(raw)
        self.assertEqual(self.states(), ["void", "built"])
        jobs.mark_section_s_return(self.rec, second["job_id"])
        with self.assertRaisesRegex(cli.Stop, "state spent, not built"):
            self.modal_job(second["job_id"], "runpod", "request")

    def test_an_ordinary_job_takes_none_of_the_section_s_paths(self):
        folder = self.root / "ordinary-job"
        folder.mkdir()
        zpath = folder / "inputs.zip"
        zpath.write_bytes(jobs._zip_bytes({"job.json": b'{"items": []}\n'}))
        sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
        (folder / "build.json").write_text(json.dumps({"inputs_sha256": sha}))
        (folder / "n.ipynb").write_text("{}")
        row = {"job_id": "ordinary-1", "kind": "narration", "imported": False, "superseded": False, "closed": False,
               "unfinished": False, "manifest": folder / "build.json", "inputs_zip": zpath, "notebook": folder / "n.ipynb"}
        with patch.object(cli, "_jobs", return_value=[row]), \
             patch.object(cli, "_section_s_run_gate", side_effect=AssertionError("gate ran")), \
             patch.object(jobs, "mark_section_s_attempt_started", side_effect=AssertionError("marked")):
            for backend in ("modal", "runpod"):
                for stage in ("request", "run", "dry"):
                    got = cli._modal_job(self.rec, "ordinary-1", self.ledger, backend, stage)
                    self.assertEqual(got["built_sha256"], sha)
        self.assertNotIn("section_s_run", Record.load(self.rec.root).data)


class RequestGateAndRunStageTests(RunFixture):
    """R4-02 (the request gate checks the void again) and R4-08 (the run stage refuses a contacted request)."""

    def modal_job(self, job_id, backend, stage):
        return cli._modal_job(Record.load(self.rec.root), job_id, self.ledger, backend, stage)

    def test_the_request_gate_refuses_when_the_pinned_ledger_no_longer_supports_the_void(self):
        first, second = self.fallback()
        self.assertEqual(self.modal_job(second["job_id"], "runpod", "request")["job_id"], second["job_id"])
        self.ledger.settle(first["job_id"], 2.0)   # CU spent on the voided job contradict the six no-GPU attempts
        with self.assertRaisesRegex(cli.Stop, "no longer verifies against the pinned ledger"):
            self.modal_job(second["job_id"], "runpod", "request")
        self.assertEqual(self.states(), ["void", "built"])

    def test_r4_02_f_a_positive_or_unknown_ledger_settlement_refuses_the_gate_though_the_register_says_void(self):
        first, second = self.fallback()
        real = self.ledger.__class__._load
        for state, units in (("settled", 1.5), ("weird", 0.0), ("settled", "abc")):
            def tampered(ledger, state=state, units=units):
                return [dict(e, state=state, units=units) if e.get("job_id") == first["job_id"] else e
                        for e in real(ledger)]
            with self.subTest(state=state, units=units), patch.object(self.ledger.__class__, "_load", tampered):
                with self.assertRaisesRegex(cli.Stop, "no longer verifies against the pinned ledger"):
                    self.modal_job(second["job_id"], "runpod", "request")
        self.assertEqual(self.states(), ["void", "built"])

    def test_a_voided_job_closed_at_zero_before_the_request_still_passes_and_a_positive_settlement_does_not(self):
        first, second = self.fallback()
        cli._end_job(self.args(job_id=first["job_id"], reason="never ran", units=0.0, group=False), "close")
        self.assertEqual(self.modal_job(second["job_id"], "runpod", "request")["job_id"], second["job_id"])
        real = self.ledger.__class__._load

        def tampered(ledger):
            return [dict(e, units=2.0) if e.get("job_id") == first["job_id"] else e for e in real(ledger)]
        with patch.object(self.ledger.__class__, "_load", tampered):
            with self.assertRaisesRegex(cli.Stop, "no longer verifies"):
                self.modal_job(second["job_id"], "runpod", "request")

    def test_the_run_and_dry_stages_do_not_recheck_the_void(self):
        # the workflow's checkout need not hold the void's evidence files: only the request stage re-checks
        first, second = self.fallback()
        with patch.object(cli, "_section_s_recheck_void", side_effect=AssertionError("rechecked")):
            self.assertEqual(self.modal_job(second["job_id"], "runpod", "dry")["job_id"], second["job_id"])
            jobs.mark_section_s_attempt_started(self.rec, second["job_id"], "fixture-dispatcher")
            self.assertEqual(self.modal_job(second["job_id"], "runpod", "run")["job_id"], second["job_id"])

    def request_file(self, job_id, **extra):
        path = cli.modal_requests.request_path(self.rec.root, job_id)
        cli.modal_requests.write_request(path, {"schema": cli.modal_requests.SCHEMA, "job_id": job_id,
                                                "status": "running", "backend": "runpod", **extra})
        return path

    def run_args(self, job_id, dry_run=False):
        return argparse.Namespace(root=self.rec.root, ledger=None, job_id=job_id, request=True, dry_run=dry_run,
                                  colab_units=None, download=None, rates=None)

    def test_the_run_stage_refuses_a_section_s_request_that_already_contacted_its_provider(self):
        _, second = self.fallback()
        jobs.mark_section_s_attempt_started(self.rec, second["job_id"], "fixture-dispatcher")
        self.request_file(second["job_id"], modal_contacted_at="2026-12-19T01:00:00+00:00")
        with patch.dict("os.environ", {"GITHUB_ACTIONS": "true"}), \
             patch.object(cli.runpod_run, "run_runpod", side_effect=AssertionError("provider contacted")), \
             patch.object(cli, "_requested_run", side_effect=AssertionError("run stage went on")):
            with self.assertRaisesRegex(cli.Stop, "already started"):
                cli.cmd_modal_run(self.run_args(second["job_id"]))
        self.assertEqual(self.states(), ["void", "attempt_started"])

    def test_a_section_s_request_without_a_contact_time_and_an_ordinary_contacted_request_pass_the_check(self):
        _, second = self.fallback()
        jobs.mark_section_s_attempt_started(self.rec, second["job_id"], "fixture-dispatcher")
        rec = Record.load(self.rec.root)
        job = next(j for j in cli._jobs(rec) if j["job_id"] == second["job_id"])
        path = self.request_file(second["job_id"])
        self.assertIsNone(cli._section_s_refuse_contacted(rec, job, path))
        ordinary = {"job_id": "ordinary-1", "kind": "narration", "manifest": None, "inputs_zip": None, "chunk": None}
        other = self.request_file("ordinary-1", modal_contacted_at="2026-12-19T01:00:00+00:00")
        self.assertIsNone(cli._section_s_refuse_contacted(rec, ordinary, other))   # an ordinary run is not touched
        self.assertIsNone(cli._section_s_refuse_contacted(rec, ordinary, other.with_name("absent.json")))


class CloseImportSupersedeTests(RunFixture):
    def close_args(self, job_id, units="1.5"):
        return self.args(job_id=job_id, reason="ran on Colab, output folder lost", units=float(units), group=False)

    def test_close_spends_the_run_so_a_later_void_or_replacement_is_refused(self):
        first = self.case.build("section-s-first")
        cli._end_job(self.close_args(first["job_id"]), "close")
        self.assertEqual(self.states(), ["spent"])
        with self.assertRaises(ValueError):
            jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", self.case.outcome(first),
                                   ledger=self.ledger)
        with self.assertRaises(ValueError):
            self.case.build("section-s-r1", route="runpod")
        self.assertEqual(self.ledger._load()[0]["state"], "settled")

    def test_close_that_cannot_spend_settles_nothing(self):
        first = self.case.build("section-s-first")
        with patch.object(jobs, "mark_section_s_closed", side_effect=ValueError("register unreadable")):   # the call close makes
            with self.assertRaisesRegex(cli.Stop, "could not be marked spent"):
                cli._end_job(self.close_args(first["job_id"]), "close")
        self.assertEqual(self.ledger._load()[0]["state"], "reserved")
        self.assertEqual(self.states(), ["built"])
        self.assertFalse(any(e["result"] in ("closing", "closed") for e in Record.load(self.rec.root).data["events"]))

    def test_closing_the_voided_run_does_not_spend_its_replacement(self):
        first, second = self.fallback()
        cli._end_job(self.close_args(first["job_id"], "0"), "close")
        self.assertEqual(self.states(), ["void", "built"])
        self.assertEqual(self.ledger._load()[0]["state"], "settled")

    def test_sr5f_01_closing_the_voided_run_at_zero_units_never_records_that_it_ran(self):
        import contextlib, io
        first, second = self.fallback()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli._end_job(self.close_args(first["job_id"], "0"), "close")
        events = Record.load(self.rec.root).data["events"]
        closed = [e["detail"] for e in events if e["stage"] == "job" and e["result"] == "closed"
                  and e["detail"].get("job_id") == first["job_id"]]
        self.assertEqual(len(closed), 1)
        self.assertIs(closed[0]["ran"], False)
        self.assertEqual((closed[0]["units"], closed[0]["imported"]), (0, False))
        self.assertIn("it never ran", out.getvalue())
        self.assertNotIn("it ran but", out.getvalue())
        self.assertEqual(self.states(), ["void", "built"])      # the replacement is not spent by it
        self.assertEqual(jobs.section_s_status(Record.load(self.rec.root), ledger=self.ledger)["state"], "built")

    def test_sr5f_01_an_interrupted_close_of_the_voided_run_also_finishes_as_never_ran(self):
        first, second = self.fallback()
        real = Record.event
        calls = []

        def interrupted(record, stage, result, detail=None, *a, **k):
            if stage == "job" and result == "closed":
                calls.append(detail)
                raise RuntimeError("interrupted before the final row")
            return real(record, stage, result, detail, *a, **k)
        with patch.object(Record, "event", interrupted), self.assertRaises(RuntimeError):
            cli._end_job(self.close_args(first["job_id"], "0"), "close")
        self.assertIs(calls[0]["ran"], False)
        cli._end_job(self.close_args(first["job_id"], "0"), "close")     # the rerun finishes the recorded close
        closed = [e["detail"] for e in Record.load(self.rec.root).data["events"]
                  if e["stage"] == "job" and e["result"] == "closed" and e["detail"].get("job_id") == first["job_id"]]
        self.assertEqual([c["ran"] for c in closed], [False])

    def test_sr5f_01_a_colab_run_closed_without_any_begun_execution_is_not_called_ran(self):
        # CHANGED for the engineering re-check (SRE-13; was "a run that did run still closes as ran", on a fixture in
        # which nothing ever began): a Colab run closed with no begun execution on record is not said to have run.
        # It is still SPENT. The run that did begin is ColabStartMarkTests.test_a_run_that_began_closes_as_ran...
        first = self.case.build("section-s-first")
        cli._end_job(self.close_args(first["job_id"]), "close")
        closed = [e["detail"] for e in Record.load(self.rec.root).data["events"]
                  if e["stage"] == "job" and e["result"] == "closed"]
        self.assertEqual([c["ran"] for c in closed], [False])
        self.assertEqual(self.states(), ["spent"])

    def test_r4_01_a_void_run_is_not_closed_before_its_replacement_exists(self):
        first = self.case.build("section-s-first")
        jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", self.case.outcome(first),
                                   ledger=self.ledger)
        with self.assertRaisesRegex(cli.Stop, "replacement is not built yet") as caught:
            cli._end_job(self.close_args(first["job_id"], "0"), "close")
        self.assertIn("Build the RunPod replacement first", caught.exception.next_action)
        self.assertEqual(self.states(), ["void"])
        self.assertEqual(self.ledger._load()[0]["state"], "reserved")
        self.assertFalse(any(e["result"] in ("closing", "closed") for e in Record.load(self.rec.root).data["events"]))
        second = self.case.build("section-s-fallback", route="runpod")   # the order that works: build first
        self.assertEqual(second["job_id"], "section-s-fallback")
        cli._end_job(self.close_args(first["job_id"], "0"), "close")
        self.assertEqual(self.states(), ["void", "built"])

    def test_r4_02_a_void_run_is_never_closed_with_units_above_zero(self):
        first, second = self.fallback()
        with self.assertRaisesRegex(cli.Stop, "contradicts the void"):
            cli._end_job(self.close_args(first["job_id"], "2"), "close")
        self.assertEqual(self.states(), ["void", "built"])
        self.assertEqual(self.ledger._load()[0]["state"], "reserved")
        self.assertFalse(any(e["result"] in ("closing", "closed") for e in Record.load(self.rec.root).data["events"]))
        cli._end_job(self.close_args(first["job_id"], "0"), "close")   # at zero it closes, as before
        self.assertEqual(self.ledger._load()[0]["state"], "settled")
        self.assertEqual(self.states(), ["void", "built"])

    def test_r4_02_b_unknown_or_unparsable_units_on_a_voided_original_fail_closed(self):
        first, second = self.fallback()
        for units in (None, float("nan"), float("inf"), -1.0, "abc"):
            with self.subTest(units=units), self.assertRaises(cli.Stop):
                cli._end_job(self.args(job_id=first["job_id"], reason="x", units=units, group=False), "close")
        self.assertEqual(self.ledger._load()[0]["state"], "reserved")
        self.assertEqual(self.states(), ["void", "built"])
        self.assertFalse(any(e["result"] in ("closing", "closed") for e in Record.load(self.rec.root).data["events"]))

    def test_r4_02_c_a_zero_unit_close_keeps_the_replacement_requestable(self):
        first, second = self.fallback()
        cli._end_job(self.close_args(first["job_id"], "0"), "close")
        row = cli._modal_job(Record.load(self.rec.root), second["job_id"], self.ledger, "runpod", "request")
        self.assertEqual(row["job_id"], second["job_id"])
        self.assertEqual(self.states(), ["void", "built"])

    def test_r4_02_d_a_late_return_of_the_voided_original_spends_the_replacement_through_cmd_import(self):
        first, second = self.fallback()
        try:
            cli.cmd_import(self.args(job_id=first["job_id"], source=str(self.root / "nowhere"), units=None,
                                     archive_sha256=None))
        except Exception:
            pass   # the return itself is not importable here; the register is spent at entry, before any check
        self.assertEqual(self.states(), ["spent", "spent"])
        with self.assertRaisesRegex(cli.Stop, "state spent"):
            cli._modal_job(Record.load(self.rec.root), second["job_id"], self.ledger, "runpod", "request")
        with self.assertRaises(cli.Stop):
            cli._section_s_mark_started(self.rec.root, second["job_id"])

    def test_supersede_of_the_section_s_job_is_refused_naming_the_void(self):
        first = self.case.build("section-s-first")
        with self.assertRaisesRegex(cli.Stop, "never superseded.*void"):
            cli._end_job(self.args(job_id=first["job_id"], reason="never ran", group=False), "supersede")
        self.assertEqual(self.ledger._load()[0]["state"], "reserved")
        self.assertEqual(self.states(), ["built"])
        self.assertFalse(any(e["result"] in ("superseding", "superseded") for e in Record.load(self.rec.root).data["events"]))

    def test_a_late_return_of_a_closed_or_superseded_job_is_still_marked_spent(self):
        first = self.case.build("section-s-late")
        self.rec.event("job", "closed", {"job_id": first["job_id"], "units": 0, "ran": True, "imported": False, "reason": "x"})
        self.assertEqual(self.states(), ["built"])
        with self.assertRaisesRegex(cli.Stop, "superseded, closed or retired"):
            cli.cmd_import(self.args(job_id=first["job_id"], source=str(self.root / "nowhere"), units=None,
                                     archive_sha256=None))
        self.assertEqual(self.states(), ["spent"])

    def test_a_late_return_of_a_superseded_job_is_marked_spent_too(self):
        first = self.case.build("section-s-late-2")
        self.rec.event("job", "superseded", {"job_id": first["job_id"], "reason": "x"})
        with self.assertRaisesRegex(cli.Stop, "superseded, closed or retired"):
            cli.cmd_import(self.args(job_id=first["job_id"], source=str(self.root / "nowhere"), units=None,
                                     archive_sha256=None))
        self.assertEqual(self.states(), ["spent"])

    def test_an_ordinary_ended_job_is_refused_as_before_with_no_register_write(self):
        row = {"job_id": "ordinary-1", "kind": "narration", "imported": False, "superseded": True, "closed": False,
               "unfinished": False}
        before = self.rec.path.read_bytes()
        with patch.object(cli, "_jobs", return_value=[row]):
            with self.assertRaisesRegex(cli.Stop, "superseded, closed or retired"):
                cli.cmd_import(self.args(job_id="ordinary-1", source="x", units=None, archive_sha256=None))
        self.assertEqual(self.rec.path.read_bytes(), before)
        self.assertNotIn("section_s_run", Record.load(self.rec.root).data)

    def test_an_ordinary_job_closes_without_touching_a_register(self):
        row = {"job_id": "ordinary-1", "kind": "narration", "imported": False, "superseded": False, "closed": False,
               "unfinished": False, "chunk": None, "manifest": None, "inputs_zip": None}
        with patch.object(cli, "_jobs", return_value=[row]), \
             patch.object(jobs, "mark_section_s_closed", side_effect=AssertionError("register touched")), \
             patch.object(jobs, "mark_section_s_return", side_effect=AssertionError("register touched")):
            self.assertFalse(cli._is_section_s_job(self.rec, row))
            with self.assertRaisesRegex(cli.Stop, "no open reservation|missing"):
                cli._end_job(self.close_args("ordinary-1"), "close")


class CloseOrderAndVoidLedgerTests(RunFixture):
    def close_args(self, job_id):
        return self.args(job_id=job_id, reason="ran on Colab, output folder lost", units=1.5, group=False)

    def test_close_calls_the_closed_marker_before_the_job_is_ended_or_any_unit_settled(self):
        first = self.case.build("section-s-first")
        seen = {}
        real = jobs.mark_section_s_closed

        def spy(record, job_id):
            data = Record.load(self.rec.root).data
            seen["ended_events"] = [e["result"] for e in data["events"] if e["result"] in ("closing", "closed")]
            seen["ledger_state"] = self.ledger._load()[0]["state"]
            return real(record, job_id)
        with patch.object(jobs, "mark_section_s_closed", spy):
            cli._end_job(self.close_args(first["job_id"]), "close")
        self.assertEqual(seen, {"ended_events": [], "ledger_state": "reserved"})
        self.assertEqual(self.states(), ["spent"])

    def test_a_failure_after_the_marker_leaves_the_run_spent_not_reusable(self):
        first = self.case.build("section-s-first")
        with patch.object(self.ledger.__class__, "settle", side_effect=RuntimeError("ledger write failed")):
            with self.assertRaises(RuntimeError):
                cli._end_job(self.close_args(first["job_id"]), "close")
        self.assertEqual(self.states(), ["spent"])
        with self.assertRaises(ValueError):
            self.case.build("section-s-r1", route="runpod")
        with self.assertRaises(ValueError):
            jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", self.case.outcome(first),
                                       ledger=self.ledger)

    def test_supersede_stays_refused_and_never_calls_the_marker(self):
        first = self.case.build("section-s-first")
        with patch.object(jobs, "mark_section_s_closed", side_effect=AssertionError("marker called")):
            with self.assertRaisesRegex(cli.Stop, "never superseded"):
                cli._end_job(self.args(job_id=first["job_id"], reason="never ran", group=False), "supersede")
        self.assertEqual(self.states(), ["built"])

    def test_the_cli_has_one_void_caller_and_the_library_void_needs_the_pinned_ledger(self):
        import inspect
        source = inspect.getsource(cli)   # the one caller is `section-s-void`, after its read-only proof
        self.assertEqual(source.count("jobs.record_section_s_void("), 1)
        self.assertEqual(inspect.getsource(cli.cmd_section_s_void).count("record_section_s_void("), 1)
        first = self.case.build("section-s-first")
        ref = self.case.outcome(first)
        from eav.budget import Ledger
        other = Ledger(self.root / "another-ledger.json")
        for wrong in (None, other):
            with self.subTest(ledger=wrong), self.assertRaisesRegex(ValueError, "pinned ledger"):
                jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", ref, ledger=wrong)
        self.assertEqual(self.states(), ["built"])
        jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", ref, ledger=self.ledger)
        self.assertEqual(self.states(), ["void"])


class SectionSVoidCommandTests(RunFixture):
    """`eav section-s-void`: honest events come from the real allocation client run with an injected clock, runner
    and observer (no provider, no wall clock); each refusing case alters one fact and checks nothing was changed."""

    def setUp(self):
        super().setUp()
        from tests import test_colab_cli_job as client
        from datetime import datetime, timedelta, timezone
        self.client, self.timedelta = client, timedelta
        self.mod = client.load_script()
        self.now = datetime(2026, 12, 19, tzinfo=timezone.utc)
        self.first = self.case.build("section-s-first")
        self.job_id = self.first["job_id"]

    # ---- the honest run
    def sleep(self, seconds):
        self.now += self.timedelta(seconds=seconds)

    def snapshot(self, count=0):
        return {"schema": "eav.colab-assignment-list/1", "observed_at": self.now.isoformat(), "readable": True,
                "assignment_count": count}

    def allocate(self, rec=None):
        def runner(argv, *, env_overrides):
            self.sleep(2)
            return {"returned_assignment": False, "evidence_sha256": None}
        result = self.mod.allocate_section_s(rec or self.rec, self.ledger, self.job_id, "fixture-dispatcher",
                                             runner=runner, listing_observer=self.client.observed(lambda **kw: self.snapshot()),
                                             clock=lambda: self.now, sleep=self.sleep)
        if self.CONCLUSIVE:   # owner section AK: what makes six refusals conclusive (the driver's reader records and
            fixture.ak_conclusive(Record.load(self.rec.root), self.job_id)   # that reader's positive control)
            if rec is None:
                self.rec = Record.load(self.rec.root)
        return result

    CONCLUSIVE = True

    def honest(self):
        self.result = self.allocate()
        self.assertEqual(self.result["outcome"], "NO_GPU_CONFIRMED")
        return self.result["outcome_file"]

    def args(self, **kw):
        return argparse.Namespace(root=self.rec.root, ledger=kw.pop("ledger", None), job_id=self.job_id,
                                  outcome=kw.pop("outcome", None))

    # ---- helpers for the refusing cases
    def edit_record(self, fn):
        data = json.loads(self.rec.path.read_text())
        fn(data)
        self.rec.path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")

    def detail(self, name, n=0):
        def pick(data):
            return [e["detail"] for e in data["events"] if e["stage"] == "job" and e["result"] == name][n]
        return pick

    def change(self, name, n, **fields):
        self.edit_record(lambda data: self.detail(name, n)(data).update(fields))

    def shift(self, name, n, key, seconds):
        def run(data):
            d = self.detail(name, n)(data)
            from datetime import datetime
            d[key] = (datetime.fromisoformat(d[key]) + self.timedelta(seconds=seconds)).isoformat()
        self.edit_record(run)

    def snapshot_bytes(self):
        authority = self.rec.root / ".section-s-authority.json"
        return (self.rec.path.read_bytes(), self.ledger.path.read_bytes(),
                authority.read_bytes() if authority.exists() else None)

    def refused(self, pattern, plain=True, **kw):
        before = self.snapshot_bytes()
        with self.assertRaisesRegex(cli.Stop, pattern) as caught:
            cli.cmd_section_s_void(self.args(**kw))
        if plain:   # the command's own refusals all say so; the shared pinned-ledger refusal has its own wording
            self.assertIn("Nothing was recorded", str(caught.exception))
        self.assertEqual(self.snapshot_bytes(), before)   # record, ledger and authority file are byte-identical
        self.assertEqual(self.states(), ["built"])
        return caught.exception

    def test_honest_events_record_the_void_once_and_change_nothing_else(self):
        rel = self.honest()
        ledger_before = self.ledger.path.read_bytes()
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.cmd_section_s_void(self.args())
        self.assertEqual(self.states(), ["void"])
        self.assertIn("Nothing was started", out.getvalue())
        self.assertEqual(self.ledger.path.read_bytes(), ledger_before)   # nothing settled or released
        data = Record.load(self.rec.root).data
        voids = [e["detail"] for e in data["events"] if e["result"] == "section_s_void"]
        self.assertEqual(len(voids), 1)
        self.assertEqual(voids[0]["evidence"]["path"], rel)   # the outcome file's hash is recorded
        self.assertEqual(voids[0]["evidence"]["sha256"], hashlib.sha256((self.rec.root / rel).read_bytes()).hexdigest())
        self.assertEqual(voids[0]["dispatcher"], "fixture-dispatcher")
        before = self.snapshot_bytes()   # a second call on the voided record refuses and changes nothing
        with self.assertRaisesRegex(cli.Stop, "already voided"):
            cli.cmd_section_s_void(self.args())
        self.assertEqual(self.snapshot_bytes(), before)

    # a. the client's start
    def test_a_client_hash_differing_by_one_byte_is_refused(self):
        self.honest()
        sha = self.detail("section_s_colab_start", 0)(json.loads(self.rec.path.read_text()))["client_sha256"]
        self.change("section_s_colab_start", 0, client_sha256=sha[:-1] + ("0" if sha[-1] != "0" else "1"))
        self.refused("client_sha256 differs")

    def test_the_client_hash_is_read_from_the_integrated_file_not_a_constant(self):
        self.honest()
        with patch.object(cli, "_client_sha256", return_value="0" * 64):
            self.refused("client_sha256 differs")
        self.assertEqual(cli._client_sha256(), hashlib.sha256(self.client.SCRIPT.read_bytes()).hexdigest())

    def test_a_missing_or_second_start_event_and_a_non_allocation_only_start_are_refused(self):
        self.honest()

        def drop(data):
            data["events"] = [e for e in data["events"] if e["result"] != "section_s_colab_start"]
        original = self.rec.path.read_text()
        self.edit_record(drop)
        self.refused("exactly one section_s_colab_start")
        self.rec.path.write_text(original)

        def twice(data):
            start = next(e for e in data["events"] if e["result"] == "section_s_colab_start")
            data["events"].append(json.loads(json.dumps(start)))
        self.edit_record(twice)
        self.refused("exactly one section_s_colab_start")
        self.rec.path.write_text(original)
        self.change("section_s_colab_start", 0, allocation_only=False)
        self.refused("not an allocation-only Colab start")

    # b. the six attempts
    def test_five_attempts_are_refused(self):
        self.honest()

        def drop_last(data):
            rows = [e for e in data["events"] if e["result"] == "section_s_allocation_attempt"]
            data["events"].remove(rows[-1])
        self.edit_record(drop_last)
        self.refused("six allocation attempts are required, found 5")

    def test_an_attempt_out_of_order_is_refused(self):
        self.honest()
        self.change("section_s_allocation_attempt", 1, attempt=3)
        self.change("section_s_allocation_attempt", 2, attempt=2)
        self.refused("not recorded in order 1 to 6")

    def test_a_gap_of_209_seconds_is_refused_and_210_is_the_honest_value(self):
        self.honest()
        attempts = self.detail("section_s_allocation_attempt", 2)(json.loads(self.rec.path.read_text()))
        previous = self.detail("section_s_allocation_attempt", 1)(json.loads(self.rec.path.read_text()))
        from datetime import datetime
        self.assertEqual((datetime.fromisoformat(attempts["started_at"])
                          - datetime.fromisoformat(previous["at"])).total_seconds(), 210)
        self.shift("section_s_allocation_attempt", 2, "started_at", -1)
        self.refused("209 s after attempt 2")

    # ---- SR5-01 helpers: the readings file beside the outcome file and the hashes that follow from it
    def readings_path(self, rel):
        return (self.rec.root / rel).with_name(jobs.SECTION_S_READINGS_NAME)

    def edit_readings(self, rel, fn):
        path = self.readings_path(rel)
        kept = json.loads(path.read_text())
        fn(kept)
        path.write_text(json.dumps(kept, indent=2) + "\n")

    def resync_hashes(self, rel):
        """Recompute every evidence hash in the events and in the outcome file from the stored readings."""
        kept = json.loads(self.readings_path(rel).read_text())
        digest = jobs.section_s_reading_hash
        self.change("section_s_colab_start", 0, precondition_evidence_sha256=digest(kept["precondition"]))
        for n, reading in enumerate(kept["attempts"]):
            self.change("section_s_allocation_attempt", n, evidence_sha256=digest(reading))
        self.change("section_s_allocation_close", 0, evidence_sha256=digest(kept["closing"]))
        path = self.rec.root / rel
        body = json.loads(path.read_text())
        body["precondition_observation"]["evidence_sha256"] = digest(kept["precondition"])
        for n, reading in enumerate(kept["attempts"]):
            body["attempts"][n]["evidence_sha256"] = digest(reading)
        body["closing_observation"]["evidence_sha256"] = digest(kept["closing"])
        path.write_text(json.dumps(body, indent=2) + "\n")

    def attempt_event(self, n):
        return self.detail("section_s_allocation_attempt", n)(json.loads(self.rec.path.read_text()))

    def iso_shift(self, value, seconds):
        from datetime import datetime
        return (datetime.fromisoformat(value) + self.timedelta(seconds=seconds)).isoformat()

    def test_a_listing_29_seconds_after_the_request_ended_is_refused(self):
        self.honest()
        a = self.attempt_event(3)
        from datetime import datetime
        self.assertEqual((datetime.fromisoformat(a["at"]) - datetime.fromisoformat(a["started_at"])).total_seconds(), 32)
        self.assertEqual((datetime.fromisoformat(a["at"]) - datetime.fromisoformat(a["request_ended_at"])).total_seconds(), 30)
        # 31 s after the request began, but only 29 s after it ended
        self.change("section_s_allocation_attempt", 3, started_at=self.iso_shift(a["started_at"], 1),
                    request_ended_at=self.iso_shift(a["at"], -29))
        self.refused("less than 30 s after its request ended")

    def test_a_request_of_95_seconds_with_a_listing_30_seconds_after_its_end_is_accepted(self):
        rel = self.honest()
        last = self.attempt_event(5)
        close = self.detail("section_s_allocation_close", 0)(json.loads(self.rec.path.read_text()))
        from datetime import datetime
        began = datetime.fromisoformat(last["started_at"])
        late = (began + self.timedelta(seconds=125)).isoformat()   # request 95 s, listing 30 s after its end
        ended = (began + self.timedelta(seconds=95)).isoformat()
        closed = self.iso_shift(close["at"], 125 - 32)
        self.change("section_s_allocation_attempt", 5, request_ended_at=ended, at=late)
        self.change("section_s_allocation_close", 0, at=closed)
        path = self.rec.root / rel
        body = json.loads(path.read_text())
        body["attempts"][5].update(request_ended_at=ended, at=late)
        body["closing_observation"]["at"] = closed
        path.write_text(json.dumps(body, indent=2) + "\n")
        # SR5-01: a reading's observed time must equal its event's time, so the two readings move with the events
        self.edit_readings(rel, lambda kept: (kept["attempts"][5].update(observed_at=late),
                                              kept["closing"].update(observed_at=closed)))
        self.resync_hashes(rel)
        cli.cmd_section_s_void(self.args())
        self.assertEqual(self.states(), ["void"])

    def test_a_missing_or_unreadable_request_end_is_refused(self):
        self.honest()
        for value in (None, "not-a-time", "2026-12-19T00:00:00"):
            with self.subTest(value=value):
                original = self.rec.path.read_text()
                self.change("section_s_allocation_attempt", 2, request_ended_at=value)
                self.refused("request end has no readable time|not a UTC time")
                self.rec.path.write_text(original)
        original = self.rec.path.read_text()
        self.edit_record(lambda data: self.detail("section_s_allocation_attempt", 2)(data).pop("request_ended_at"))
        self.refused("request end has no readable time")
        self.rec.path.write_text(original)

    def test_a_request_end_before_the_start_or_after_the_listing_is_refused(self):
        self.honest()
        a = self.attempt_event(2)
        for value in (self.iso_shift(a["started_at"], -1), self.iso_shift(a["at"], 1)):
            with self.subTest(value=value):
                original = self.rec.path.read_text()
                self.change("section_s_allocation_attempt", 2, request_ended_at=value)
                self.refused("not ordered started_at <= request_ended_at <= at")
                self.rec.path.write_text(original)

    def test_an_unknown_or_gpu_attempt_anywhere_is_refused(self):
        self.honest()
        for n, fields, pattern in ((0, {"outcome": "UNKNOWN", "evidence_status": "UNKNOWN", "confirmation": None,
                                       "evidence_sha256": None}, "is UNKNOWN"),
                                  (5, {"outcome": "GPU_ALLOCATED", "gpu_allocated": True}, "is GPU_ALLOCATED")):
            with self.subTest(attempt=n + 1):
                original = self.rec.path.read_text()
                self.change("section_s_allocation_attempt", n, **fields)
                self.refused(pattern)
                self.rec.path.write_text(original)

    def test_a_flag_a_wrong_method_or_a_missing_evidence_hash_on_an_attempt_is_refused(self):
        self.honest()
        for fields, pattern in (({"model_loaded": True}, "not a confirmed no-GPU"),
                                ({"attempt_marker_possible": True}, "not a confirmed no-GPU"),
                                ({"generation_started": True}, "not a confirmed no-GPU"),
                                ({"confirmation": "EXIT_CODE_ONE"}, "confirmation method"),
                                ({"evidence_sha256": None}, "no listing evidence hash"),
                                ({"evidence_sha256": "abc"}, "no listing evidence hash")):
            with self.subTest(fields=fields):
                original = self.rec.path.read_text()
                self.change("section_s_allocation_attempt", 2, **fields)
                self.refused(pattern)
                self.rec.path.write_text(original)

    # c. the closing listing
    def test_a_closing_listing_at_59_seconds_is_refused_and_60_is_the_honest_value(self):
        self.honest()
        data = json.loads(self.rec.path.read_text())
        from datetime import datetime
        last = self.detail("section_s_allocation_attempt", 5)(data)["at"]
        close = self.detail("section_s_allocation_close", 0)(data)["at"]
        self.assertEqual((datetime.fromisoformat(close) - datetime.fromisoformat(last)).total_seconds(), 60)
        self.shift("section_s_allocation_close", 0, "at", -1)
        self.refused("less than 60 s after the sixth confirmation")

    def test_a_missing_closing_event_and_a_non_empty_closing_listing_are_refused(self):
        self.honest()
        original = self.rec.path.read_text()
        self.edit_record(lambda data: data.__setitem__(
            "events", [e for e in data["events"] if e["result"] != "section_s_allocation_close"]))
        self.refused("section_s_allocation_close event.*missing")
        self.rec.path.write_text(original)
        self.change("section_s_allocation_close", 0, assignments_empty=False)
        self.refused("does not confirm an empty")

    # d. the outcome file
    def test_an_outcome_file_altered_after_the_events_is_refused(self):
        rel = self.honest()
        path = self.rec.root / rel
        body = json.loads(path.read_text())
        original = path.read_text()
        def later(b):
            b["attempts"][2]["at"] = "2026-12-19T00:00:01+00:00"
        for mutate, pattern in ((later, "attempt 3 at differs"),
                                (lambda b: b.update(job_id="another-job"), "another job"),
                                (lambda b: b.update(input_zip_sha256="0" * 64), "another job, authority, input hash"),
                                (lambda b: b.update(dispatcher="someone-else"), "another job, authority, input hash"),
                                (lambda b: b["attempts"].pop(), "differ from the recorded allocation events")):
            with self.subTest(pattern=pattern):
                changed = json.loads(original)
                mutate(changed)
                path.write_text(json.dumps(changed))
                self.refused(pattern)
        path.write_text(original)
        self.assertEqual(json.loads(path.read_text()), body)
        self.refused("cannot be read", outcome="jobs/absent.json")   # a missing or foreign outcome file is refused too
        self.refused("cannot be read", outcome="../escape.json")

    def test_an_outcome_file_that_disagrees_on_binding_closing_or_attempt_fields_is_refused(self):
        rel = self.honest()
        path = self.rec.root / rel
        original = path.read_text()
        flip = lambda h: h[:-1] + ("0" if h[-1] != "0" else "1")
        cases = (
            ("start_id", lambda b: b.update(start_id="another"), "start_id differs"),
            ("client", lambda b: b.update(client_sha256=flip(b["client_sha256"])), "client_sha256 differs"),
            ("closing missing", lambda b: b.pop("closing_observation"), "no closing_observation"),
            ("closing not dict", lambda b: b.update(closing_observation="x"), "no closing_observation"),
            ("closing time", lambda b: b["closing_observation"].update(
                at=self.iso_shift(b["closing_observation"]["at"], 1)), "closing observation time differs"),
            ("closing hash", lambda b: b["closing_observation"].update(
                evidence_sha256=flip(b["closing_observation"]["evidence_sha256"])), "closing observation evidence_sha256"),
            ("attempt hash", lambda b: b["attempts"][3].update(
                evidence_sha256=flip(b["attempts"][3]["evidence_sha256"])), "attempt 4 evidence_sha256 differs"),
            ("attempt request end", lambda b: b["attempts"][1].update(
                request_ended_at=self.iso_shift(b["attempts"][1]["request_ended_at"], -1)),
             "attempt 2 request_ended_at differs"),
            ("attempt request end missing", lambda b: b["attempts"][1].pop("request_ended_at"),
             "outcome attempt 2 has no readable time"),
            ("attempt start", lambda b: b["attempts"][4].update(
                started_at=self.iso_shift(b["attempts"][4]["started_at"], -1)), "attempt 5 started_at differs"),
            ("attempt listing", lambda b: b["attempts"][5].update(
                at=self.iso_shift(b["attempts"][5]["at"], 1)), "attempt 6 at differs"),
        )
        for name, mutate, pattern in cases:
            with self.subTest(name):
                changed = json.loads(original)
                mutate(changed)
                path.write_text(json.dumps(changed))
                self.refused(pattern)
        path.write_text(original)

    # e. identity
    def test_a_dispatcher_or_input_hash_that_differs_between_events_is_refused(self):
        self.honest()
        for name, n, fields, pattern in (
                ("section_s_dispatch", 0, {"dispatcher": "someone-else"}, "disagree on the job"),
                ("section_s_dispatch", 0, {"input_zip_sha256": "0" * 64}, "disagree on the job"),
                ("section_s_allocation_attempt", 3, {"dispatcher": "someone-else"}, "does not carry the start event's identity"),
                ("section_s_allocation_attempt", 3, {"input_zip_sha256": "0" * 64}, "does not carry the start event's identity"),
                ("section_s_allocation_close", 0, {"start_id": "another"}, "does not carry the start event's identity"),
                ("section_s_allocation_close", 0, {"authority_sha256": "0" * 64}, "does not carry the start event's identity")):
            with self.subTest(name=name, fields=fields):
                original = self.rec.path.read_text()
                self.change(name, n, **fields)
                self.refused(pattern)
                self.rec.path.write_text(original)

    # f. no runtime, return, close or earlier void
    def test_runtime_evidence_a_return_a_close_or_a_void_that_exists_are_refused(self):
        self.honest()
        original = self.rec.path.read_text()
        for result, detail in (("section_s_runtime_started", {"job_id": self.job_id}),
                               ("section_s_generation_started", {"job_id": self.job_id}),
                               ("closed", {"job_id": self.job_id, "units": 0, "ran": True, "imported": False,
                                           "reason": "x"})):
            with self.subTest(result=result):
                self.rec.event("job", result, detail)
                self.refused("cannot be voided|never void|runtime")
                self.rec.path.write_text(original)
                self.rec.data = json.loads(original)

    def test_a_returned_run_is_refused_because_its_register_is_spent(self):
        self.honest()
        jobs.mark_section_s_return(self.rec, self.job_id)
        before = self.snapshot_bytes()
        with self.assertRaisesRegex(cli.Stop, "state spent"):
            cli.cmd_section_s_void(self.args())
        self.assertEqual(self.snapshot_bytes(), before)

    # g. the reservation
    def test_an_untagged_or_settled_reservation_is_refused(self):
        self.honest()
        original = self.ledger.path.read_text()
        ledger = json.loads(original)
        entries = ledger["entries"] if isinstance(ledger, dict) and "entries" in ledger else ledger
        entries[0].pop("authority")
        self.ledger.path.write_text(json.dumps(ledger, indent=2, sort_keys=True))
        self.refused("untagged|authority|reservation")
        self.ledger.path.write_text(original)
        self.ledger.settle(self.job_id, 0.0)   # settled is not open
        self.refused("open authority-tagged reservation")

    def test_a_ledger_offered_by_the_caller_is_refused_and_the_pinned_one_is_used(self):
        self.honest()
        other = self.root / "another-ledger.json"
        other.write_text("[]")
        self.refused("differs from the ledger pinned", plain=False, ledger=str(other))
        with patch.dict("os.environ", {"EAV_LEDGER": str(other)}):
            self.refused("differs from the ledger pinned", plain=False)
        cli.cmd_section_s_void(self.args(ledger=str(self.ledger.path)))   # the pinned path itself is the same ledger
        self.assertEqual(self.states(), ["void"])

    # ---- SR5-01: the eight readings are kept and every hash is recomputed from them
    def test_the_honest_run_keeps_eight_readings_whose_hashes_and_times_equal_the_events(self):
        rel = self.honest()
        kept = json.loads(self.readings_path(rel).read_text())
        self.assertEqual(kept["schema"], jobs.SECTION_S_READINGS_SCHEMA)
        self.assertEqual(self.readings_path(rel).parent, (self.rec.root / rel).parent)
        self.assertEqual(len(kept["attempts"]), 6)
        events = json.loads(self.rec.path.read_text())["events"]
        attempts = [e["detail"] for e in events if e["result"] == "section_s_allocation_attempt"]
        for reading, event in zip(kept["attempts"], attempts):
            self.assertEqual(jobs.section_s_reading_hash(reading), event["evidence_sha256"])
            self.assertEqual(reading["observed_at"], event["at"])
        # the client hashes with the same shared function (no second serialisation)
        self.assertEqual(self.mod._listing_reading(kept["closing"], not_before=self.now.replace(year=2026), now=self.now
                         + self.timedelta(days=1))["evidence_sha256"], jobs.section_s_reading_hash(kept["closing"]))
        cli.cmd_section_s_void(self.args())
        self.assertEqual(self.states(), ["void"])

    def test_a_missing_unreadable_or_malformed_readings_file_is_refused(self):
        rel = self.honest()
        path = self.readings_path(rel)
        original = path.read_text()
        path.unlink()
        self.refused("allocation readings file .* cannot be read")
        path.write_text("{not json")
        self.refused("allocation readings file .* cannot be read")
        for mutate in (lambda k: k.update(extra=1), lambda k: k.pop("closing"), lambda k: k.update(job_id="other"),
                       lambda k: k.update(start_id="other"), lambda k: k.update(schema="eav.other/1")):
            with self.subTest(mutate=mutate):
                path.write_text(original)
                self.edit_readings(rel, mutate)
                self.refused("allocation readings file is malformed")

    def test_an_extra_or_missing_reading_is_refused(self):
        rel = self.honest()
        self.edit_readings(rel, lambda k: k["attempts"].append(dict(k["attempts"][0])))
        self.refused("exactly six attempt readings")
        self.edit_readings(rel, lambda k: (k["attempts"].pop(), k["attempts"].pop()))
        self.refused("exactly six attempt readings")

    def test_a_reading_edited_after_the_fact_is_refused_by_its_hash(self):
        rel = self.honest()
        for where in ("precondition", 0, 3, 5, "closing"):
            with self.subTest(where=where):
                def edit(kept, where=where):
                    reading = kept[where] if isinstance(where, str) else kept["attempts"][where]
                    reading["observed_at"] = reading["observed_at"].replace("+00:00", ".5+00:00") if "." not in reading["observed_at"] else reading["observed_at"][:-7] + "9+00:00"
                original = self.readings_path(rel).read_text()
                self.edit_readings(rel, edit)
                self.refused("hash of .* does not equal the recorded evidence_sha256")
                self.readings_path(rel).write_text(original)

    def test_a_reading_that_is_not_an_empty_readable_listing_is_refused(self):
        rel = self.honest()
        for change in ({"assignment_count": 1}, {"readable": False, "assignment_count": None}, {"assignment_count": True},
                       {"schema": "eav.other/1"}):
            with self.subTest(change=change):
                original = self.readings_path(rel).read_text()
                self.edit_readings(rel, lambda k, change=change: k["attempts"][2].update(change))
                self.refused("is not a readable account-wide listing with zero assignments")
                self.readings_path(rel).write_text(original)

    def test_a_reading_time_that_differs_from_its_event_is_refused_even_with_consistent_hashes(self):
        rel = self.honest()
        for where in ("precondition", 1, "closing"):
            with self.subTest(where=where):
                def edit(kept, where=where):
                    reading = kept[where] if isinstance(where, str) else kept["attempts"][where]
                    reading["observed_at"] = self.iso_shift(reading["observed_at"], -1)
                original, record, outcome = (self.readings_path(rel).read_text(), self.rec.path.read_text(),
                                             (self.rec.root / rel).read_text())
                self.edit_readings(rel, edit)
                self.resync_hashes(rel)   # every hash now agrees with the stored reading; only its time is wrong
                self.refused("observed time of .* differs from its event's time")
                self.readings_path(rel).write_text(original)
                self.rec.path.write_text(record)
                (self.rec.root / rel).write_text(outcome)

    def test_an_event_hash_that_differs_from_the_reading_is_refused(self):
        rel = self.honest()
        self.change("section_s_allocation_attempt", 2, evidence_sha256="0" * 64)
        self.refused("evidence_sha256 differs|does not equal the recorded evidence_sha256")

    # ---- SR5D-01: the register's own locked core checks again, whatever the command's proof saw
    def void_with_drift_after_the_proof(self, drift, pattern):
        """The honest command, with one fact changed after its proof and before the register's locked core: it refuses
        with no void event, no register transition and the ledger untouched."""
        real, seen = cli._section_s_void_proof, []
        def proof(*args):
            checked = real(*args)
            drift()
            seen.append(self.snapshot_bytes())
            return checked
        with patch.object(cli, "_section_s_void_proof", proof), self.assertRaisesRegex(cli.Stop, pattern) as caught:
            cli.cmd_section_s_void(self.args())
        self.assertIn("Nothing was recorded", str(caught.exception))
        self.assertEqual(len(seen), 1, "the command's own proof must have passed")
        self.assert_no_void(seen[0])

    def assert_no_void(self, before):
        now = self.snapshot_bytes()
        self.assertEqual(json.loads(now[0]), json.loads(before[0]))
        self.assertEqual(now[1:], before[1:])
        events = json.loads(now[0])["events"]
        self.assertEqual([e for e in events if e["result"] == "section_s_void"], [])
        self.assertEqual(self.states(), ["built"])

    def test_drift_control_honest_command_to_core_records_the_void(self):
        self.honest()
        real = cli._section_s_void_proof
        with patch.object(cli, "_section_s_void_proof", lambda *a: real(*a)):
            cli.cmd_section_s_void(self.args())
        self.assertEqual(self.states(), ["void"])

    def test_readings_deleted_after_the_proof_record_no_void(self):
        rel = self.honest()
        self.void_with_drift_after_the_proof(lambda: self.readings_path(rel).unlink(), "readings file .* cannot be read")

    def test_a_non_empty_precondition_reading_after_the_proof_records_no_void(self):
        rel = self.honest()
        self.void_with_drift_after_the_proof(
            lambda: self.edit_readings(rel, lambda k: k["precondition"].update(assignment_count=1)),
            "the preliminary reading is not a readable account-wide listing with zero")

    def test_a_reading_hash_or_time_drift_after_the_proof_records_no_void(self):
        rel = self.honest()
        original = self.readings_path(rel).read_text()
        def later():
            self.edit_readings(rel, lambda k: k["attempts"][2].update(
                observed_at=self.iso_shift(k["attempts"][2]["observed_at"], 1)))
        self.void_with_drift_after_the_proof(later, "hash of attempt 3's reading does not equal")
        self.readings_path(rel).write_text(original)

    def test_a_reading_time_that_differs_is_refused_by_the_core_itself(self):
        rel = self.honest()
        self.edit_readings(rel, lambda k: k["attempts"][2].update(
            observed_at=self.iso_shift(k["attempts"][2]["observed_at"], 1)))
        self.resync_hashes(rel)
        self.assert_library_void_refuses(rel, "observed time of attempt 3's reading differs")

    def test_the_start_events_sdk_identity_changed_after_the_proof_records_no_void(self):
        self.honest()
        original = self.rec.path.read_text()
        for field, value in (("sdk_version", "0.0.0-other"), ("sdk_sha256", "e" * 64)):
            with self.subTest(field=field):
                self.rec.path.write_text(original)
                self.rec = Record.load(self.rec.root)
                self.void_with_drift_after_the_proof(
                    lambda: self.change("section_s_colab_start", 0, **{field: value}), f"{field} differs")

    def assert_library_void_refuses(self, rel, pattern):
        evidence = {"path": rel, "sha256": hashlib.sha256((self.rec.root / rel).read_bytes()).hexdigest()}
        before = self.snapshot_bytes()
        with self.assertRaisesRegex(ValueError, pattern):
            jobs.record_section_s_void(Record.load(self.rec.root), self.job_id, "fixture-dispatcher", evidence,
                                       ledger=self.ledger)
        self.assert_no_void(before)

    def test_the_library_void_without_a_readings_file_is_refused(self):
        rel = self.honest()
        self.readings_path(rel).unlink()
        self.assert_library_void_refuses(rel, "readings file .* cannot be read")

    def test_the_library_void_with_a_bad_sdk_identity_is_refused(self):
        rel = self.honest()
        path = self.rec.root / rel
        record, outcome = self.rec.path.read_text(), path.read_text()
        for name, start, body, pattern in (
                ("blank", " ", " ", "no sdk_version|no sdk_sha256"),
                ("not hex", "Z" * 64, "Z" * 64, "64 lowercase hex"),
                ("unequal", None, "b" * 64, "differs from the start event")):
            with self.subTest(case=name):
                self.rec.path.write_text(record)
                data = json.loads(outcome)
                data["sdk_sha256"] = body
                path.write_text(json.dumps(data, indent=2) + "\n")
                if start is not None:
                    self.change("section_s_colab_start", 0, sdk_sha256=start)
                self.rec = Record.load(self.rec.root)
                self.assert_library_void_refuses(rel, pattern)

    def test_after_an_honest_void_deleted_or_edited_readings_stop_the_runpod_build_and_the_request_gate(self):
        rel = self.honest()
        cli.cmd_section_s_void(self.args())
        path = self.readings_path(rel)
        original = path.read_text()
        for name, damage, pattern in (
                ("deleted", path.unlink, "readings file .* cannot be read"),
                ("edited", lambda: self.edit_readings(rel, lambda k: k["closing"].update(assignment_count=1)),
                 "closing reading is not a readable")):
            with self.subTest(case=name, stage="build"):
                path.write_text(original)
                damage()
                with self.assertRaisesRegex(ValueError, pattern):
                    self.case.build("section-s-fallback", route="runpod", record=Record.load(self.rec.root))
                self.assertEqual(self.states(), ["void"])
        path.write_text(original)
        second = self.case.build("section-s-fallback", route="runpod", record=Record.load(self.rec.root))
        gate = lambda: cli._modal_job(Record.load(self.rec.root), second["job_id"], self.ledger, "runpod", "request")
        self.assertEqual(gate()["job_id"], second["job_id"])
        for name, damage, pattern in (
                ("deleted", path.unlink, "readings file .* cannot be read"),
                ("edited", lambda: self.edit_readings(rel, lambda k: k["closing"].update(assignment_count=1)),
                 "closing reading is not a readable")):
            with self.subTest(case=name, stage="request"):
                path.write_text(original)
                damage()
                with self.assertRaisesRegex(cli.Stop, pattern):
                    gate()

    # ---- SR5E-01: the last checks before dispatch run the one full validator too
    def voided_with_replacement(self):
        rel = self.honest()
        cli.cmd_section_s_void(self.args())
        second = self.case.build("section-s-fallback", route="runpod", record=Record.load(self.rec.root))
        return rel, second["job_id"]

    def close_voided_at_zero(self):
        cli._end_job(argparse.Namespace(root=self.rec.root, ledger=None, job_id=self.job_id, units=0.0, group=False,
                                        reason="never ran"), "close")

    def gate(self, job_id):
        return cli._modal_job(Record.load(self.rec.root), job_id, self.ledger, "runpod", "request")

    def test_a_voided_job_closed_at_zero_keeps_the_full_evidence_check_at_request_and_at_the_mark(self):
        rel, second = self.voided_with_replacement()
        self.close_voided_at_zero()
        self.assertEqual(self.gate(second)["job_id"], second)   # the honest closed-at-zero control still passes
        outcome, readings = self.rec.root / rel, self.readings_path(rel)
        kept = {p: p.read_bytes() for p in (self.rec.path, outcome, readings)}
        for name, damage in (
                ("readings deleted", readings.unlink),
                ("outcome deleted", outcome.unlink),
                ("start SDK hash changed", lambda: self.change("section_s_colab_start", 0, sdk_sha256="e" * 64)),
                ("attempt 6 GPU_ALLOCATED", lambda: self.change("section_s_allocation_attempt", 5,
                                                                outcome="GPU_ALLOCATED", gpu_allocated=True))):
            with self.subTest(case=name):
                for path, data in kept.items():
                    path.write_bytes(data)
                damage()
                before = self.snapshot_bytes()
                # CHANGED for owner section AK: evidence altered to show an ALLOCATION is refused one step earlier,
                # as an allocated runtime with no termination on record (still a refusal, nothing requested).
                with self.assertRaisesRegex(cli.Stop, "fallback refused: a Colab runtime of this run is allocated"
                                            if "GPU_ALLOCATED" in name else "no longer verifies"):
                    self.gate(second)
                with self.assertRaisesRegex(cli.Stop, "was not marked started"):
                    cli._section_s_mark_started(self.rec.root, second)
                self.assertEqual(self.states(), ["void", "built"])
                self.assertEqual(self.snapshot_bytes()[1:], before[1:])
        for path, data in kept.items():
            path.write_bytes(data)
        cli._section_s_mark_started(self.rec.root, second)
        self.assertEqual(self.states(), ["void", "attempt_started"])

    def test_a_close_above_zero_units_still_refuses_the_request(self):
        _, second = self.voided_with_replacement()
        self.close_voided_at_zero()
        self.change("closed", 0, units=1.5)
        with self.assertRaisesRegex(cli.Stop, "no longer verifies"):
            self.gate(second)

    def test_readings_deleted_between_the_gate_and_the_start_mark_leave_the_run_built(self):
        rel, second = self.voided_with_replacement()
        self.assertEqual(self.gate(second)["job_id"], second)
        self.readings_path(rel).unlink()
        before = self.snapshot_bytes()
        with self.assertRaisesRegex(cli.Stop, "was not marked started.*readings file"):
            cli._section_s_mark_started(self.rec.root, second)
        self.assertEqual(self.states(), ["void", "built"])
        self.assertEqual(self.snapshot_bytes()[1:], before[1:])

    # ---- SR5E-06: the readings and outcome files are parsed strictly
    def test_a_duplicate_key_or_a_too_deep_document_is_a_clean_refusal(self):
        rel = self.honest()
        path = self.readings_path(rel)
        original = path.read_text()
        path.write_text(original.replace('"assignment_count": 0', '"assignment_count": 1, "assignment_count": 0', 1))
        self.refused("duplicate key")
        path.write_text("[" * 100000 + "]" * 100000)
        self.refused("nested too deeply")
        path.write_text(original)
        outcome = self.rec.root / rel
        good = outcome.read_text()
        outcome.write_text(good.replace('"gpu_allocated": false', '"gpu_allocated": true, "gpu_allocated": false', 1))
        self.refused("duplicate key")
        outcome.write_text("[" * 100000 + "]" * 100000)
        self.refused("nested too deeply")
        outcome.write_text(good)
        cli.cmd_section_s_void(self.args())
        self.assertEqual(self.states(), ["void"])

    # ---- SR5-02: the SDK identity in the start event and the outcome file
    def test_the_start_event_and_outcome_carry_the_sdk_identity_and_agree(self):
        rel = self.honest()
        start = self.detail("section_s_colab_start", 0)(json.loads(self.rec.path.read_text()))
        body = json.loads((self.rec.root / rel).read_text())
        self.assertEqual((start["sdk_version"], start["sdk_sha256"]), (self.client.SDK_FIXTURE["version"], self.client.SDK_FIXTURE["sha256"]))
        self.assertEqual((body["sdk_version"], body["sdk_sha256"]), (start["sdk_version"], start["sdk_sha256"]))

    def test_a_missing_malformed_or_unequal_sdk_identity_is_refused(self):
        rel = self.honest()
        record, outcome = self.rec.path.read_text(), (self.rec.root / rel).read_text()
        def restore():
            self.rec.path.write_text(record)
            (self.rec.root / rel).write_text(outcome)
        def edit_outcome(**fields):
            path = self.rec.root / rel
            body = json.loads(path.read_text())
            for k, v in fields.items():
                body.pop(k) if v is None else body.__setitem__(k, v)
            path.write_text(json.dumps(body, indent=2) + "\n")
        cases = [("event version missing", lambda: self.edit_record(lambda d: self.detail("section_s_colab_start", 0)(d).pop("sdk_version")), "start event has no sdk_version"),
                 ("event hash missing", lambda: self.edit_record(lambda d: self.detail("section_s_colab_start", 0)(d).pop("sdk_sha256")), "start event has no sdk_sha256"),
                 ("event version empty", lambda: self.change("section_s_colab_start", 0, sdk_version="  "), "start event has no sdk_version"),
                 ("event hash uppercase", lambda: (self.change("section_s_colab_start", 0, sdk_sha256="A" * 64), edit_outcome(sdk_sha256="A" * 64)), "64 lowercase hex"),
                 ("event hash short", lambda: (self.change("section_s_colab_start", 0, sdk_sha256="a" * 63), edit_outcome(sdk_sha256="a" * 63)), "64 lowercase hex"),
                 ("outcome version missing", lambda: edit_outcome(sdk_version=None), "cannot be read|outcome file has no sdk_version|unknown or generation"),
                 ("outcome version differs", lambda: edit_outcome(sdk_version="0.0.1"), "sdk_version differs"),
                 ("outcome hash differs", lambda: edit_outcome(sdk_sha256="b" * 64), "sdk_sha256 differs")]
        for name, apply, pattern in cases:
            with self.subTest(case=name):
                restore()
                apply()
                try:
                    self.refused(pattern, plain=False)
                except cli.Stop:
                    raise
        restore()
        cli.cmd_section_s_void(self.args())
        self.assertEqual(self.states(), ["void"])

    # ---- SR5-03: status holds an unfinished or uncertain allocation, and stays read only
    def status(self):
        lock = Path(str(self.ledger.path.resolve()) + ".lock")
        if lock.exists():
            lock.unlink()
        before = self.snapshot_bytes()
        found = jobs.section_s_status(Record.load(self.rec.root), ledger=self.ledger)
        self.assertEqual(self.snapshot_bytes(), before)
        self.assertFalse(lock.exists(), "a status read must not create the ledger's lock file")
        return found

    def test_status_holds_after_an_unknown_attempt(self):
        def runner(argv, *, env_overrides):
            raise RuntimeError("raw error")
        result = self.mod.allocate_section_s(self.rec, self.ledger, self.job_id, "fixture-dispatcher", runner=runner,
                                             listing_observer=self.client.observed(lambda **kw: self.snapshot()),
                                             clock=lambda: self.now, sleep=self.sleep)
        self.assertEqual(result["outcome"], "UNKNOWN")
        found = self.status()
        self.assertEqual(found["state"], "HOLD")
        self.assertIn("UNKNOWN", found["message"])
        self.assertEqual(self.states(), ["built"])

    def test_status_holds_after_a_start_with_no_close_event(self):
        self.honest()
        self.edit_record(lambda d: d.__setitem__("events", [e for e in d["events"] if e["result"] != "section_s_allocation_close"]))
        found = self.status()
        self.assertEqual(found["state"], "HOLD")
        self.assertIn("no close event", found["message"])

    def test_status_holds_after_a_close_whose_listing_was_not_empty(self):
        self.honest()
        self.change("section_s_allocation_close", 0, assignments_empty=False)
        found = self.status()
        self.assertEqual(found["state"], "HOLD")
        self.assertIn("not empty", found["message"])

    def test_status_before_any_allocation_is_not_held_and_after_six_refusals_says_where_the_void_stands(self):
        # CHANGED for owner section AK (was: "... after a complete allocation ... is not held", status "built"). After
        # six refusals nothing more may be dispatched, so the status holds and says whether the void is complete.
        self.assertEqual(self.status()["message"], "Section S: built")
        self.honest()
        found = self.status()
        self.assertEqual(found["state"], "HOLD")
        self.assertIn("six conclusive refusals are on record with the reader's positive control", found["message"])
        self.assertIn("then the code waits (no further Colab attempt, no RunPod dispatch)", found["message"])

    def test_ak_six_refusals_without_the_readers_control_leave_the_void_pending(self):
        self.CONCLUSIVE = False
        self.honest()
        found = self.status()
        self.assertEqual(found["state"], "HOLD")
        self.assertIn("void is PENDING", found["message"])
        before = self.snapshot_bytes()
        with self.assertRaisesRegex(cli.Stop, "void is PENDING"):
            cli.cmd_section_s_void(self.args())
        self.assertEqual(self.snapshot_bytes(), before)
        self.assertEqual(self.states(), ["built"])
        self.assertEqual([r["state"] for r in self.ledger._load()], ["reserved"])
        fixture.ak_conclusive(Record.load(self.rec.root), self.job_id)
        cli.cmd_section_s_void(self.args())
        self.assertEqual(self.states(), ["void"])

    def test_ak_after_a_void_the_shipped_code_waits_at_the_build_and_at_the_request_gate(self):
        rel, second = self.voided_with_replacement()       # the replacement exists only because the fixture lifts it
        with patch.object(jobs, "_section_s_fallback_wait", fixture.SHIPPED_WAIT):
            before = self.snapshot_bytes()
            with self.assertRaisesRegex(cli.Stop, "the code waits after a void.*Nothing was requested") as caught:
                self.gate(second)
            self.assertIn("Report RunPod's eligibility to the owner; dispatch nothing", caught.exception.next_action)
            with self.assertRaises((cli.Stop, ValueError)):
                cli._section_s_mark_started(self.rec.root, second)
            with self.assertRaises(ValueError):       # (the build's own wait: SectionSAKWaitTests in the job tests)
                self.case.build("section-s-third", route="runpod", record=Record.load(self.rec.root))
            self.assertEqual(self.snapshot_bytes()[1:], before[1:])
            self.assertEqual(self.states(), ["void", "built"])

    # ---- SR5-04: an UNKNOWN run cannot be voided and cannot fall through to RunPod
    def test_a_timed_out_allocation_is_unknown_cannot_be_voided_and_cannot_reach_runpod(self):
        def runner(argv, *, env_overrides):
            raise TimeoutError("raw timeout")
        result = self.mod.allocate_section_s(self.rec, self.ledger, self.job_id, "fixture-dispatcher", runner=runner,
                                             listing_observer=self.client.observed(lambda **kw: self.snapshot()),
                                             clock=lambda: self.now, sleep=self.sleep)
        self.assertEqual(result["outcome"], "UNKNOWN")
        before = self.snapshot_bytes()
        with self.assertRaisesRegex(cli.Stop, "section S void refused"):
            cli.cmd_section_s_void(self.args())
        self.assertEqual(self.snapshot_bytes(), before)
        self.assertEqual(self.states(), ["built"])
        with self.assertRaises(ValueError):   # the replacement run cannot even be built without a recorded void
            self.case.build("section-s-fallback", route="runpod")
        with self.assertRaisesRegex(cli.Stop, "not the RunPod replacement"):
            cli._modal_job(Record.load(self.rec.root), self.job_id, self.ledger, "runpod", "request")

    def test_the_command_is_wired_and_the_status_shows_the_register_read_only(self):
        self.assertIs(cli.COMMANDS["section-s-void"], cli.cmd_section_s_void)
        parsed = cli._parser().parse_args(["section-s-void", self.job_id, "--root", str(self.root)])
        self.assertEqual((parsed.job_id, parsed.outcome), (self.job_id, None))
        import contextlib
        import io
        self.edit_record(lambda data: data["source"].update(revision_id="r1", language="en"))
        before = self.snapshot_bytes()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.cmd_status(argparse.Namespace(root=self.rec.root, ledger=None, rates=None))
        self.assertIn("Section S: built", out.getvalue())
        self.assertEqual(self.snapshot_bytes(), before)


class ColabStartMarkTests(RunFixture):
    """The Colab leg in its named order: allocated -> start mark -> stage -> execute -> stop. The allocation events are
    written by the real allocation client with an injected runner, observer and clock (no provider, no wall clock)."""

    def setUp(self):
        super().setUp()
        from tests import test_colab_cli_job as client
        from datetime import datetime, timedelta, timezone
        self.client, self.timedelta = client, timedelta
        self.mod = client.load_script()
        # the gate reads the clock (the watchdog's end time), and the staging command reads the real one: the
        # fixture's allocation is therefore dated now
        self.now = datetime.now(timezone.utc)
        self.first = self.case.build("section-s-first")
        self.job_id = self.first["job_id"]

    def sleep(self, seconds):
        self.now += self.timedelta(seconds=seconds)

    def live(self, **kw):
        """What the driver records between GPU_ALLOCATED and the mark: proof on record, watchdog armed, identity."""
        return fixture.ak_live(self.rec.root, self.job_id, self.now, **kw)

    def snapshot(self, **kw):
        return {"schema": "eav.colab-assignment-list/1", "observed_at": self.now.isoformat(), "readable": True,
                "assignment_count": 0}

    def allocate(self, answers, dispatcher="fixture-dispatcher"):
        """Run the client's sequence; `answers` are the runner's answers in order (True, False or an exception)."""
        left = list(answers)

        def runner(argv, *, env_overrides):
            self.sleep(2)
            answer = left.pop(0)
            if isinstance(answer, BaseException):
                raise answer
            return {"returned_assignment": answer, "evidence_sha256": "ab" * 32 if answer else None}
        return self.mod.allocate_section_s(Record.load(self.rec.root), self.ledger, self.job_id, dispatcher,
                                           runner=runner, listing_observer=self.client.observed(self.snapshot),
                                           clock=lambda: self.now, sleep=self.sleep)

    def mark(self, dispatcher="fixture-dispatcher"):
        return jobs.mark_section_s_colab_started(Record.load(self.rec.root), self.job_id, dispatcher)

    def ready(self):
        return jobs.section_s_colab_ready(Record.load(self.rec.root), self.job_id)

    def stage_args(self, signed=None):
        return argparse.Namespace(root=self.rec.root, ledger=None, job_id=self.job_id, signed=signed, account=None,
                                  bucket=None)

    def stage(self, signed=None):
        """exchange-stage up to the first step after the section S gate; returns "passed the gate" or the Stop."""
        class Passed(Exception):
            pass
        with patch.object(cli, "_exchange_job", side_effect=Passed), \
             patch.object(cli, "_refuse_done", return_value=None), \
             patch.object(mediastore, "push_inputs", side_effect=AssertionError("uploaded before the gate")):
            try:
                cli.cmd_exchange_stage(self.stage_args(signed))
            except Passed:
                return "passed the gate"
            except cli.Stop as stop:
                return stop
        return "returned"

    def refused_mark(self, pattern, dispatcher="fixture-dispatcher"):
        before = self.states()
        with self.assertRaisesRegex(ValueError, pattern):
            self.mark(dispatcher)
        self.assertEqual(self.states(), before)
        with self.assertRaises(ValueError):
            self.ready()

    def test_allocated_then_marked_then_staging_and_execution_are_open(self):
        result = self.allocate([False, True])
        self.assertEqual((result["outcome"], result["attempts"]), ("GPU_ALLOCATED", 2))
        self.assertEqual(self.states(), ["built"])
        with self.assertRaisesRegex(ValueError, "state built, not attempt_started"):
            self.ready()                                   # allocated but not marked: nothing is open yet
        stop = self.stage()
        self.assertIsInstance(stop, cli.Stop)
        self.assertIn("is the section S job and is not staged", str(stop))
        # CHANGED for owner section AK: an allocation alone no longer opens the mark. Without the runtime's identity
        # and the armed watchdog there is no generation.
        self.refused_mark("no generation without a confirmed and uniquely attributable runtime")
        self.live()
        allocation = self.mark()
        self.assertEqual(self.states(), ["attempt_started"])
        self.assertEqual((allocation["attempt"], allocation["dispatcher"], allocation["evidence_sha256"]),
                         (2, "fixture-dispatcher", "ab" * 32))
        self.assertEqual(self.register()["runs"][0]["dispatcher"], "fixture-dispatcher")
        self.assertEqual(self.ready(), allocation)
        self.assertEqual(self.stage(), "passed the gate")
        self.assertEqual(self.stage(signed="two-lines.txt"), "passed the gate")
        with self.assertRaisesRegex(ValueError, "already started"):
            self.mark()                                    # the mark is written once
        self.assertEqual(self.states(), ["attempt_started"])

    def test_staging_is_refused_before_the_mark_in_both_halves_and_nothing_is_uploaded(self):
        for signed in (None, "two-lines.txt"):
            with self.subTest(signed=signed):
                stop = self.stage(signed)
                self.assertIsInstance(stop, cli.Stop)
                self.assertIn("not staged", str(stop))
                self.assertIn("Nothing was uploaded or staged", str(stop))
        self.assertEqual(self.states(), ["built"])

    def test_no_allocation_on_record_means_no_mark(self):
        self.refused_mark("exactly one recorded dispatch and one allocation start")

    def test_an_unknown_answer_is_never_marked_started(self):
        result = self.allocate([RuntimeError("raw provider text")])
        self.assertEqual(result["outcome"], "UNKNOWN")
        self.refused_mark("not a confirmed GPU_ALLOCATED")
        self.assertIsInstance(self.stage(), cli.Stop)

    def test_six_refusals_are_never_marked_started(self):
        result = self.allocate([False] * 6)
        self.assertEqual(result["outcome"], "NO_GPU_CONFIRMED")
        self.refused_mark("allocation was closed")

    def test_another_dispatcher_cannot_mark_the_allocation(self):
        self.allocate([True])
        self.live()
        self.refused_mark("binds another dispatcher", dispatcher="someone-else")
        self.refused_mark("dispatcher is missing", dispatcher="  ")
        self.mark()

    def test_evidence_from_another_client_file_or_another_start_is_refused(self):
        self.allocate([False, True])
        self.live()

        def edit(result, n, **fields):   # on disk: a record's saved events are never rewritten through Record
            data = json.loads(self.rec.path.read_text())
            rows = [e for e in data["events"] if e["stage"] == "job" and e["result"] == result]
            rows[n]["detail"].update(fields)
            self.rec.path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
        original = self.rec.path.read_bytes()
        cases = {
            "another client file": lambda: edit("section_s_colab_start", 0, client_sha256="c" * 64),
            "attempt of another start": lambda: edit("section_s_allocation_attempt", 1, start_id="d" * 32),
            "model already loaded": lambda: edit("section_s_allocation_attempt", 1, model_loaded=True),
            "no evidence hash": lambda: edit("section_s_allocation_attempt", 1, evidence_sha256=None),
            "earlier attempt unknown": lambda: edit("section_s_allocation_attempt", 0, outcome="UNKNOWN"),
            "gap in the numbering": lambda: edit("section_s_allocation_attempt", 1, attempt=3),
            "another input": lambda: edit("section_s_dispatch", 0, input_zip_sha256="e" * 64),
        }
        for name, change in cases.items():
            with self.subTest(case=name):
                change()
                with self.assertRaises(ValueError):
                    self.mark()
                self.assertEqual(self.states(), ["built"])
                self.rec.path.write_bytes(original)
        self.mark()

    def test_the_runpod_marks_open_nothing_on_colab(self):
        try:   # the request-file mark of the other route, used on the Colab run: no allocation evidence behind it
            jobs.mark_section_s_attempt_started(Record.load(self.rec.root), self.job_id, "fixture-dispatcher")
        except ValueError:
            pass
        with self.assertRaises(ValueError):
            self.ready()
        self.assertIsInstance(self.stage(), cli.Stop)

    def test_the_replacement_run_is_never_staged_on_colab(self):
        self.allocate([False] * 6)
        fixture.ak_conclusive(Record.load(self.rec.root), self.job_id)   # AK: the reader's records and its control
        jobs.record_section_s_void(Record.load(self.rec.root), self.job_id, "fixture-dispatcher",
                                   {k: self.allocate_outcome()[k] for k in ("path", "sha256")}, ledger=self.ledger)
        second = self.case.build("section-s-fallback", route="runpod")
        with self.assertRaisesRegex(ValueError, "never staged or executed on Colab"):
            jobs.section_s_colab_ready(Record.load(self.rec.root), second["job_id"])
        with self.assertRaisesRegex(ValueError, "single registered Colab run"):
            jobs.mark_section_s_colab_started(Record.load(self.rec.root), second["job_id"], "fixture-dispatcher")
        self.assertEqual(self.states(), ["void", "built"])

    def allocate_outcome(self):
        path = self.rec.root / "jobs" / self.job_id / "section-s-allocation-outcome.json"
        return {"path": path.relative_to(self.rec.root).as_posix(),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    def test_a_started_colab_run_is_never_voided(self):
        self.allocate([True])
        self.live()
        self.mark()
        with self.assertRaises((ValueError, cli.Stop)):
            cli.cmd_section_s_void(argparse.Namespace(root=self.rec.root, ledger=None, job_id=self.job_id, outcome=None))
        self.assertEqual(self.states(), ["attempt_started"])

    def test_status_names_the_colab_step_order_once_started(self):
        import contextlib
        import io
        self.allocate([True])
        self.live()
        self.mark()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli._status_section_s(Record.load(self.rec.root), {"job_id": self.job_id})
        self.assertIn("Colab attempt STARTED", out.getvalue())
        # CHANGED for owner section AK (was "ALWAYS stop the session"): the stop names the identified endpoint and is
        # verified; a session is never stopped by its name alone.
        self.assertIn("the watchdog is armed, the runtime is identified", out.getvalue())
        self.assertIn("stops the identified endpoint and verifies it", out.getvalue())
        self.assertNotIn("no request file", out.getvalue())

    def close(self, units):
        return cli._end_job(argparse.Namespace(root=self.rec.root, ledger=None, job_id=self.job_id, units=units,
                                               group=False, reason="ran on Colab"), "close")

    def run_to_the_end(self, terminated=True):
        """Allocated, armed, identified, marked, begun, ended, stopped and (unless told otherwise) shown gone."""
        self.allocate([True])
        reader = self.live()
        self.mark()
        root = self.rec.root
        # SRE-20: the begin step needs the runtime confirmed again (the local entry's endpoint and a fresh listing)
        jobs.begin_section_s_colab_execution(
            Record.load(root), self.job_id, "fixture-dispatcher", now=self.now,
            local_endpoint_sha256=fixture.AK_ENDPOINT,
            guarded=fixture.ak_guarded(reader, self.now.isoformat(), [fixture.AK_ENDPOINT]))
        jobs.end_section_s_colab_execution(Record.load(root), self.job_id, exit_code=0, timed_out=False)
        jobs.record_section_s_stop(Record.load(root), self.job_id, endpoint_sha256=fixture.AK_ENDPOINT,
                                   reason="after execution", exit_code=0, timed_out=False)
        if terminated:
            self.sleep(40)
            jobs.record_section_s_termination(Record.load(root), self.job_id, via="stop",
                                              guarded=fixture.ak_guarded(reader, self.now.isoformat()))

    def closed(self):
        return [e["detail"] for e in Record.load(self.rec.root).data["events"]
                if e["stage"] == "job" and e["result"] == "closed"]

    def test_a_run_that_began_closes_as_ran_only_once_its_runtime_is_shown_gone_and_within_the_reservation(self):
        self.run_to_the_end()
        row = next(r for r in self.ledger._load() if r["job_id"] == self.job_id)
        with self.assertRaisesRegex((cli.Stop, ValueError), "above the reservation"):      # SRE-05: never settled above
            self.close(row["forecast_units"] + 0.01)
        with self.assertRaisesRegex((cli.Stop, ValueError), "0 CU contradicts the recorded GPU allocation"):
            self.close(0.0)
        self.assertEqual((self.states(), self.closed()), (["attempt_started"], []))
        self.assertEqual(next(r for r in self.ledger._load() if r["job_id"] == self.job_id)["state"], "reserved")
        self.close(1.5)
        self.assertEqual([c["ran"] for c in self.closed()], [True])
        self.assertEqual(self.states(), ["spent"])
        row = next(r for r in self.ledger._load() if r["job_id"] == self.job_id)
        self.assertEqual((row["state"], row["units"]), ("settled", 1.5))

    def test_a_run_whose_termination_is_not_established_is_never_closed_or_settled(self):
        # Owner section AK: "If termination cannot be established, retain the financial reservation and classify the
        # runtime state as unresolved."
        self.run_to_the_end(terminated=False)
        self.assertEqual(jobs.section_s_colab_runtime(Record.load(self.rec.root), self.job_id)["unresolved"],
                         ["STOP_UNCONFIRMED"])
        with self.assertRaisesRegex((cli.Stop, ValueError), "STOP_UNCONFIRMED|unresolved|termination"):
            self.close(1.5)
        self.assertEqual((self.states(), self.closed()), (["attempt_started"], []))
        self.assertEqual(next(r for r in self.ledger._load() if r["job_id"] == self.job_id)["state"], "reserved")
        status = jobs.section_s_status(Record.load(self.rec.root), ledger=self.ledger)
        self.assertEqual(status["state"], "HOLD")
        self.assertIn("UNRESOLVED", status["message"])

    def test_the_gate_refuses_each_missing_or_wrong_prerequisite_before_generation(self):
        # Owner section AK, "Before generation, require": identity, reservation, lifetime, tested termination.
        cases = {
            "no proof of this watchdog on record": (dict(proof=False), "not proven live on this route"),
            "the 40 GB card": (dict(receipt={"gpu_memory_mib": 40960}), "the job needs 71680 MiB"),
            "card memory unread": (dict(receipt={"gpu_memory_mib": None}), "the job needs 71680 MiB"),
            "no address on the runtime": (dict(receipt={"address_present": False}), "no address for the watchdog"),
            "watchdog not alive": (dict(receipt={"alive": False}), "no receipt of a live detached process"),
            "end time moved later": (dict(receipt={"end_epoch": 4102444800.0}), "end time is not the allocation"),
            "runtime clock off by ten minutes": (dict(receipt={"runtime_now": 0.0}), "clock differs"),
            "another watchdog source": (dict(receipt={"watchdog_sha256": "7" * 64}), "not proven live"),
            "two runtimes listed": (dict(endpoints=[fixture.AK_ENDPOINT, "a" * 64]), "uniquely attributable"),
            "only another runtime listed": (dict(endpoints=["a" * 64]), "IDENTITY_UNCONFIRMED|uniquely attributable"),
            "no runtime listed": (dict(endpoints=[]), "IDENTITY_UNCONFIRMED|uniquely attributable")}
        for name, (how, pattern) in cases.items():
            with self.subTest(case=name):
                case = type(self)("test_no_allocation_on_record_means_no_mark")
                case.setUp()
                self.addCleanup(case.doCleanups)
                case.allocate([True])
                case.live(**how)
                with self.assertRaisesRegex(ValueError, pattern):
                    case.mark()
                self.assertEqual(case.states(), ["built"])
                self.assertIsInstance(case.stage(), cli.Stop)
        with self.subTest(case="a reservation that does not cover the enforced lifetime"):
            self.allocate([True])
            self.live()
            rows = json.loads(self.ledger.path.read_text())
            target = rows if isinstance(rows, list) else rows.get("rows") or rows.get("entries")
            for row in target:
                if row.get("job_id") == self.job_id:
                    row["forecast_units"] = row["units"] = 0.2
            self.ledger.path.write_text(json.dumps(rows))
            with self.assertRaises(ValueError):
                self.mark()
            self.assertEqual(self.states(), ["built"])

    def test_no_staging_once_the_watchdogs_end_time_has_passed(self):
        self.allocate([True])
        self.live()
        self.mark()
        late = self.now + self.timedelta(hours=2)
        with self.assertRaisesRegex(ValueError, "0 s are left before the watchdog's end time"):
            jobs.section_s_colab_ready(Record.load(self.rec.root), self.job_id, now=late)
        with self.assertRaisesRegex(ValueError, "are left before the watchdog's end time"):
            jobs.begin_section_s_colab_execution(Record.load(self.rec.root), self.job_id, "fixture-dispatcher",
                                                 now=self.now + self.timedelta(seconds=950))
        self.assertEqual(jobs.section_s_colab_runtime(Record.load(self.rec.root), self.job_id)["begun"], False)


class ApprovePlansCommandTests(unittest.TestCase):
    """`eav section-s-approve-plans`: the command reads the request, supplies the pinned ledger and the shot rules,
    and prints the two plan file hashes; every refusal writes nothing."""

    def setUp(self):
        self.case = fixture.SectionSPlanApprovalTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.rec = self.case.rec
        self.rec.data["ledger"] = LEDGER_REL
        self.rec._save()
        self.request_path = self.case.reviewed / "approval-request.json"

    def run_command(self, request=None, raw=None):
        import contextlib
        import io
        self.request_path.write_bytes(raw if raw is not None else json.dumps(request or self.case.request).encode())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.cmd_section_s_approve_plans(argparse.Namespace(root=self.rec.root, ledger=None,
                                                               request=str(self.request_path)))
        return out.getvalue()

    def test_writes_the_plans_and_prints_the_two_hashes_for_the_spec(self):
        from eav import shotlint
        with patch.object(shotlint, "lint", return_value=[]):   # the synthetic subjects are not real shots (next test)
            text = self.run_command()
        approvals = json.loads(text.splitlines()[-2])
        self.assertEqual(set(approvals), {"neighbour", "kailas"})
        for variant, ref in approvals.items():
            path = self.rec.root / ref["film_dir"] / "shots/f01s008.json"
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), ref["plan_file_sha256"])
            self.assertIn(ref["plan_file_sha256"], text)
        self.assertIn("Nothing was built, reserved or started", text)
        self.assertIn("not a review and not media acceptance", text)
        self.assertNotIn(str(self.rec.root), text)
        self.assertIsNone(Record.load(self.rec.root).data.get("section_s_run"))

    def test_refusals_stop_with_nothing_written(self):
        before = self.case.tree()
        request = self.case.changed(lambda r: r["approval"].update(by="fixture-maker"))
        with self.assertRaisesRegex(cli.Stop, "maker .* is named as approver or reviewer.*Nothing was written"):
            self.run_command(request)
        with self.assertRaisesRegex(cli.Stop, "cannot be read as JSON"):
            self.run_command(raw=b"{not json")
        with self.assertRaisesRegex(cli.Stop, "cannot be read as JSON"):
            self.run_command(raw=b'{"schema": 1, "schema": 2}')            # a repeated key is not a reviewed request
        with self.assertRaisesRegex(cli.Stop, "not a regular file"):
            cli.cmd_section_s_approve_plans(argparse.Namespace(root=self.rec.root, ledger=None,
                                                               request=str(self.case.reviewed / "missing.json")))
        self.assertEqual(self.case.tree(), before)

    def test_the_real_shot_rules_run_on_the_candidate_plans(self):
        """Unpatched: the fixture's synthetic subjects break a real reference-v1 hard rule, so the command refuses
        them, which shows the rules plan-shots --approve applies are the ones applied here."""
        before = self.case.tree()
        with self.assertRaisesRegex(cli.Stop, r"shot rules refuse the plan: V\d"):
            self.run_command()
        self.assertEqual(self.case.tree(), before)

    def test_the_shot_rules_of_plan_shots_are_applied(self):
        from eav import shotlint
        before = self.case.tree()
        with patch.object(shotlint, "lint", return_value=[("X9", "a synthetic hard rule"), ("X8?", "a soft note")]):
            with self.assertRaisesRegex(cli.Stop, "shot rules refuse the plan: X9 a synthetic hard rule"):
                self.run_command()
        self.assertEqual(self.case.tree(), before)
        with patch.object(shotlint, "lint", return_value=[("X8?", "a soft note")]):
            self.run_command()                                             # a soft note alone does not refuse


class EnvelopeTagTests(RunFixture):
    """SR5-05: the RunPod dollars of the section S replacement carry the section S authority tag, and it is checked again
    before the RunPod request can be built. The provider ledger itself is stubbed; nothing is written or called."""

    def setUp(self):
        super().setUp()
        self.first, self.second = self.fallback()
        self.job = {"job_id": self.second["job_id"], "notebook": "nb", "built_sha256": "b" * 64, "manifest": None}
        self.args = argparse.Namespace(job_id=self.second["job_id"])
        self.rec = Record.load(self.rec.root)
        self.reserved = []

    def tag(self):
        return cli._section_s_envelope_suffix(self.rec, self.second["job_id"])

    def reserve(self, **kw):
        from decimal import Decimal
        from eav import provider_spend as ps
        def fake(ledger, policy, **fields):
            self.reserved.append(fields)
            return {"verdict": "ok", "reasons": [], "key": f"{fields['request_id']}#1", "duplicate": False}
        with patch.object(cli, "_envelope_paths", return_value=(Path("l"), Path("p"))), \
             patch.object(ps, "load_policy", return_value={}), patch.object(ps, "read_states", return_value={}), \
             patch.object(ps, "reserve", fake), patch.object(cli, "_modal_rates", return_value={}), \
             patch.object(cli, "_ledger", return_value=self.ledger), \
             patch.object(cli.runpod_run, "usd_rates", return_value={"A100": 1.0}), \
             patch.object(cli, "sha256_file", return_value="a" * 64):
            return cli._envelope_reserve(self.args, self.rec, self.job, {"gpus": ["A100"], "worst_usd": Decimal("1.5")}, None)

    def test_the_tag_has_the_closed_shape_of_the_title_ledger_tag(self):
        from eav import budget
        suffix = self.tag()
        self.assertTrue(suffix.startswith(cli._SECTION_S_ENVELOPE_MARK))
        found = json.loads(suffix[len(cli._SECTION_S_ENVELOPE_MARK):])
        self.assertEqual(budget.check_authority(found), found)
        self.assertEqual(found["kind"], "section_s")
        self.assertEqual(found["authority_sha256"], jobs._SECTION_S_AUTHORITY)
        rows = [r for r in self.ledger.authority_entries("section_s") if r["job_id"] == self.second["job_id"]]
        self.assertEqual(rows[0]["authority"], found)   # the same tag as on the title ledger row

    def test_the_section_s_reservation_carries_the_tag(self):
        self.reserve()
        self.assertEqual(len(self.reserved), 1)
        self.assertTrue(self.reserved[0]["model_version"].endswith(self.tag()))

    def test_an_ordinary_job_reservation_is_unchanged(self):
        other = {**self.job, "job_id": "ordinary-job"}
        self.args = argparse.Namespace(job_id="ordinary-job")
        self.reserve_ordinary = None
        from decimal import Decimal
        from eav import provider_spend as ps
        seen = []
        def fake(ledger, policy, **fields):
            seen.append(fields)
            return {"verdict": "ok", "reasons": [], "key": "ordinary-job#1", "duplicate": False}
        with patch.object(cli, "_envelope_paths", return_value=(Path("l"), Path("p"))), \
             patch.object(ps, "load_policy", return_value={}), patch.object(ps, "read_states", return_value={}), \
             patch.object(ps, "reserve", fake), patch.object(cli, "_modal_rates", return_value={}), \
             patch.object(cli, "_ledger", return_value=self.ledger), \
             patch.object(cli.runpod_run, "usd_rates", return_value={"A100": 1.0}), \
             patch.object(cli, "sha256_file", return_value="a" * 64):
            cli._envelope_reserve(self.args, self.rec, other, {"gpus": ["A100"], "worst_usd": Decimal("1.5")}, None)
        self.assertEqual(seen[0]["model_version"], "runpod secure cloud; classes A100; worst case priced at the dearest ceiling")

    def refusal(self, model_version):
        from eav import provider_spend as ps
        key = f"{self.second['job_id']}#1"
        state = {"released": False, "settles": [], "reserve": {
            "provider": "runpod", "project": "earnalism", "request_id": self.second["job_id"], "candidate_sha256": "a" * 64,
            "source_sha256": "b" * 64, "worst_case_usd": "2.00", "model_version": model_version}}
        with patch.object(cli, "_envelope_paths", return_value=(Path("l"), Path("p"))), \
             patch.object(ps, "read_states", return_value={key: state}), patch.object(cli, "sha256_file", return_value="a" * 64), \
             patch.object(cli, "_plan_or_stop", return_value={"worst_usd": 1}), patch.object(cli, "_ledger", return_value=self.ledger):
            return cli._envelope_runner_refusal(self.args, self.rec, self.job, {"provider_key": key})

    def test_a_tagged_reservation_passes_and_an_untagged_or_mistagged_one_is_refused(self):
        base = "runpod secure cloud; classes A100; worst case priced at the dearest ceiling"
        self.assertIsNone(self.refusal(base + self.tag()))
        for name, version in (("untagged", base), ("empty", ""), ("tag twice", base + self.tag() + self.tag()),
                              ("another contract", base + cli._SECTION_S_ENVELOPE_MARK
                               + json.dumps({"kind": "section_s", "authority_sha256": jobs._SECTION_S_AUTHORITY,
                                             "contract_sha256": "0" * 64}, sort_keys=True, separators=(",", ":"))),
                              ("tag not last", base + self.tag() + "; extra")):
            with self.subTest(case=name):
                self.assertIn("does not carry the section S authority tag", self.refusal(version) or "")


class AdoptTests(unittest.TestCase):
    def setUp(self):
        self.f = fixture.SectionSImportTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.rec, self.job_id = self.f.rec, self.f.job_id
        self.f.import_actual(self.f.outputs())
        self.rec.data["ledger"] = "../import-fixture-ledger.json"
        self.rec._save()

    def load(self, spec, base=None):
        load, _ = cli._adopt_sources(Record.load(self.rec.root), spec, base or self.rec.root)
        return load(self.job_id)

    def test_the_same_record_adopts_at_both_call_sites(self):
        for spec in ({}, {"sources": {self.job_id: {"root": "."}}}):
            with self.subTest(spec=spec):
                src = self.load(spec)
                self.assertEqual(src.job_id, self.job_id)
                self.assertEqual(src.kind, "edit")

    def test_another_record_is_held_even_with_a_copy_of_the_same_import(self):
        other = self.f.root / "another-title"
        shutil.copytree(self.rec.root, other)
        with self.assertRaisesRegex(adopt.Refused, "cross-record adoption"):
            self.load({"sources": {self.job_id: {"root": "../another-title"}}})

    def launder(self, job_id=None, strip_markers=False, fresh_bytes=None, relabel=False):
        fresh_bytes = strip_markers if fresh_bytes is None else fresh_bytes
        # relabel=True is the R4-03 reviewer's relabel: real (never imported) bytes, but the run's receipts and its
        # variant file names are kept. Otherwise fresh bytes make an ordinary pilot folder: no receipts, plain names.
        """R3-04: a raw folder whose job.json lost `section_s` and whose manifest was rehashed to match."""
        if fresh_bytes:   # an ordinary pilot's pictures are not the registered return's bytes
            self.f.png = fixture.png(fixture.Image.new("RGB", (1344, 768), (9, 99, 199)))
        def no_receipts(folder):   # an ordinary pilot has no pin or attempt receipt and names its own files
            for name in ("model-pin-receipt.json", "section-s-attempt.json"):
                (folder / name).unlink()
            for n, png in enumerate(sorted(folder.glob("*--v-*.png"))):
                png.rename(folder / f"pilot-shot-{n}.png")
        folder = self.f.outputs(file_mutate=no_receipts if fresh_bytes and not relabel else None)
        shutil.copy2(self.f.job["inputs_zip"], folder / "inputs.zip")
        with zipfile.ZipFile(folder / "inputs.zip") as z:
            members = {name: z.read(name) for name in z.namelist()}
        job = json.loads(members["job.json"])
        job.pop("section_s")
        if strip_markers:
            for n, item in enumerate(job["items"]):
                for k in ("variant", "native_size", "source_derivative"):
                    item.pop(k, None)
                item["key"] = f"pilot-shot-{n}"
        members["job.json"] = (json.dumps(job) + "\n").encode()
        (folder / "inputs.zip").write_bytes(jobs._zip_bytes(members))
        if relabel:   # the receipts and pictures of a return that was never imported are not the recorded bytes
            for name in ("model-pin-receipt.json", "section-s-attempt.json"):
                body = json.loads((folder / name).read_text())
                body["relabelled"] = True
                fixture.write_json(folder / name, body)
        manifest = json.loads((folder / "manifest.json").read_text())
        if relabel:
            manifest["outputs"] = {f.name: fixture.digest(f.read_bytes()) for f in folder.iterdir()
                                   if f.name not in ("manifest.json", "inputs.zip")}
        manifest["input_zip_sha256"] = fixture.digest((folder / "inputs.zip").read_bytes())
        manifest["job_id"] = job_id or self.job_id
        fixture.write_json(folder / "manifest.json", manifest)
        return folder

    def load_folder(self, folder, job_id):
        return cli._adopt_sources(Record.load(self.rec.root), {"sources": {job_id: {"folder": str(folder)}}},
                                  self.rec.root)[0](job_id)

    def test_laundered_folder_with_the_registered_job_id_is_refused(self):
        folder = self.launder()
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):   # its items still carry the markers
            adopt.folder_source(folder, self.job_id, "raw")
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):
            self.load_folder(folder, self.job_id)

    def test_laundered_folder_under_another_job_id_is_refused_by_its_markers(self):
        folder = self.launder(job_id="pilot-unregistered")
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):
            self.load_folder(folder, "pilot-unregistered")

    def test_every_adopt_call_passes_the_destination_root(self):
        seen = []
        real_f, real_r = adopt.folder_source, adopt.record_source
        with patch.object(adopt, "folder_source", lambda *a, **k: (seen.append(("folder", k.get("destination_root"))),
                                                                   real_f(*a, **k))[1]), \
             patch.object(adopt, "record_source", lambda *a, **k: (seen.append(("record", k.get("destination_root"))),
                                                                   real_r(*a, **k))[1]):
            self.load({})
            self.load({"sources": {self.job_id: {"root": "."}}})
            self.load_folder(self.launder(job_id="pilot-unregistered", strip_markers=True), "pilot-unregistered")
        self.assertEqual([k for k, _ in seen], ["record", "record", "folder"])
        self.assertTrue(all(Path(d).resolve() == self.rec.root.resolve() for _, d in seen))

    def test_the_library_alone_refuses_the_popped_folder_by_destination_evidence(self):
        # no key, marker or registered id is left in it: only the returned bytes are the registered return's
        folder = self.launder(job_id="pilot-renamed", strip_markers=True, fresh_bytes=False)
        adopt.folder_source(folder, "pilot-renamed", "raw")   # no destination given: nothing to compare against
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):
            adopt.folder_source(folder, "pilot-renamed", "raw", destination_root=self.rec.root)
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):   # and through the cli path
            self.load_folder(folder, "pilot-renamed")

    def test_r4_03_the_reviewers_relabel_is_refused_through_the_folder_route(self):
        # never imported bytes (no record evidence matches them); job id renamed; markers and keys stripped; only the
        # run's receipts and its variant file names are kept
        folder = self.launder(job_id="pilot-relabelled", strip_markers=True, fresh_bytes=True, relabel=True)
        self.assertTrue((folder / "model-pin-receipt.json").is_file())
        self.assertTrue(list(folder.glob("*--v-*.png")))
        adopt.folder_source(folder, "pilot-relabelled", "raw", destination_root=self.rec.root)   # the library lets it by
        with self.assertRaisesRegex(adopt.Refused, "cannot be adopted as section S output") as caught:
            self.load_folder(folder, "pilot-relabelled")
        for reason in ("section-s-attempt.json", "model-pin-receipt.json", "--v-"):
            self.assertIn(reason, str(caught.exception))

    def refusal(self, files, manifest_text=None, packet_text=None, folder_arg=True):
        """_refuse_section_s_folder on a stand-in source whose folder holds exactly `files` ({relative name: text})."""
        import types
        folder = Path(tempfile.mkdtemp(dir=self.f.root))
        for name, text in files.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(text)
        listed = {name: (folder / name, "0" * 64) for name in files if name.endswith(".png")}
        src = types.SimpleNamespace(job_id="pilot-plain", job={"items": []}, files=listed, prov={})
        rec = Record.load(self.rec.root)
        try:
            cli._refuse_section_s_folder(rec, src, folder if folder_arg else None)
        except adopt.Refused as e:
            return str(e)
        return None

    def test_r4_03_each_relabel_sign_refuses_on_its_own(self):
        self.assertIsNone(self.refusal({"a.png": "x", "manifest.json": "{}"}))   # a plain pilot folder
        for receipt in ("section-s-attempt.json", "model-pin-receipt.json"):
            for where in (receipt, "out/" + receipt):   # at the root or under out/
                with self.subTest(receipt=receipt, where=where):
                    self.assertIn(receipt, self.refusal({"a.png": "x", where: "{}"}) or "")
        with self.subTest("variant file name"):
            self.assertIn("--v-", self.refusal({"f01s008-4--v-kailas--c1.png": "x"}) or "")
        with self.subTest("packet hash named in a manifest"):
            register = Record.load(self.rec.root).data.get("section_s_run")
            packet = register["runs"][0]["packet"]["inputs_zip"]["sha256"]
            self.assertIn("packet hash", self.refusal({"a.png": "x", "manifest.json": json.dumps({"z": packet})}) or "")

    def test_an_ordinary_pilot_folder_is_still_adopted(self):
        folder = self.launder(job_id="pilot-unregistered", strip_markers=True)
        src = self.load_folder(folder, "pilot-unregistered")
        self.assertEqual(src.job_id, "pilot-unregistered")
        self.assertEqual(src.prov["origin"], "folder")


if __name__ == "__main__":
    unittest.main()
