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
                           "envelope": cli.Stop("envelope refused", "x")}[name]
                return result
            return run
        sha = hashlib.sha256(Path(second["inputs_zip"]).read_bytes()).hexdigest()
        real = jobs.mark_section_s_attempt_started

        def recording_mark(record, job_id, dispatcher):
            order.append("mark")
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
             patch.object(cli.modal_requests, "write_request", step("write")), \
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
        self.assertEqual(order[-2:], ["mark", "write"])
        self.assertLess(max(order.index(n) for n in ("upload", "plan", "preflight", "envelope", "reserve")),
                        order.index("mark"))
        self.assertEqual(self.states(), ["void", "attempt_started"])
        self.assertEqual(self.register()["runs"][-1]["dispatcher"],
                         f"eav modal-request --backend runpod {second['job_id']}")
        order, error = self.request(second)   # a second request finds the run started and writes nothing
        self.assertIsInstance(error, cli.Stop)
        self.assertNotIn("mark", order)
        self.assertNotIn("write", order)

    def test_a_failed_or_false_mark_stops_before_the_request_file_and_releases_the_row(self):
        _, second = self.fallback()
        for mark in (lambda *a: (_ for _ in ()).throw(ValueError("lock lost")), lambda *a: False):
            with self.subTest(mark=mark):
                order, error = self.request(second, mark=mark)
                self.assertIsInstance(error, cli.Stop)
                self.assertIn("was not marked started", str(error))
                self.assertNotIn("write", order)
                self.assertIn("envelope_undo", order)
                self.assertEqual(self.states(), ["void", "built"])

    def test_a_failed_request_file_write_after_the_mark_says_so_plainly_and_is_not_unmarked(self):
        _, second = self.fallback()
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            order, error = self.request(second, fail="write")
        self.assertIsInstance(error, OSError)
        self.assertEqual(self.states(), ["void", "attempt_started"])
        self.assertIn("MARKED STARTED", out.getvalue())
        self.assertIn("nothing was sent", out.getvalue())
        self.assertIn("reconcile this by hand", out.getvalue())
        self.assertNotIn("envelope_undo", order)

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
        with patch.object(jobs, "mark_section_s_return", side_effect=ValueError("register unreadable")):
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

    def test_the_cli_has_no_void_caller_and_the_library_void_needs_the_pinned_ledger(self):
        import inspect
        self.assertNotRegex(inspect.getsource(cli).replace("colab_jobs.record_section_s_void), then", ""),
                            r"record_section_s_void\(")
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

    def launder(self, job_id=None, strip_markers=False, fresh_bytes=None):
        fresh_bytes = strip_markers if fresh_bytes is None else fresh_bytes
        """R3-04: a raw folder whose job.json lost `section_s` and whose manifest was rehashed to match."""
        if fresh_bytes:   # an ordinary pilot's pictures are not the registered return's bytes
            self.f.png = fixture.png(fixture.Image.new("RGB", (1328, 1328), (9, 99, 199)))
        def no_receipts(folder):   # an ordinary pilot has no pin or attempt receipt
            for name in ("model-pin-receipt.json", "section-s-attempt.json"):
                (folder / name).unlink()
        folder = self.f.outputs(file_mutate=no_receipts if fresh_bytes else None)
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
        manifest = json.loads((folder / "manifest.json").read_text())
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

    def test_an_ordinary_pilot_folder_is_still_adopted(self):
        folder = self.launder(job_id="pilot-unregistered", strip_markers=True)
        src = self.load_folder(folder, "pilot-unregistered")
        self.assertEqual(src.job_id, "pilot-unregistered")
        self.assertEqual(src.prov["origin"], "folder")


if __name__ == "__main__":
    unittest.main()
