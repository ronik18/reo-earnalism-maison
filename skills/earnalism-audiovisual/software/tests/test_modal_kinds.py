"""film_clips, retouch and edit on the one Modal route (the modal-jobs workflow), ported from the retired HTTPS
route: the GPU the build manifest prefers (A100 first, its L4 fallback where the build has one), the same time
limits (the longer notebook hard stop + SETUP_S, refused past the 3-hour FUNCTION_TIMEOUT_S), the same CPU, memory
and dollar forecast, and the same guards (both caps, run-once, the re-run guard, the ledger lock)."""
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from eav import budget, cli, modal_requests, modal_run
from eav.record import Record
from tests import test_cli as _cli_tests, test_edit as _edit_tests, test_retouch as _retouch_tests
from tests import test_modal_requests as _requests
from tests.test_modal_run import FakeModal, run

REPO = _requests.REPO
PROD_RATES = json.loads((REPO / "production" / "audiovisual" / "rates.json").read_text(encoding="utf-8"))
MODAL_TABLE = PROD_RATES["modal_usd_per_hour"]


def notebook(path: Path, kind: str, deadline: int, fallback_deadline: int) -> Path:
    cells = ["RUN = False",
             f"JOB_ID = 'job-1'\nKIND = {kind!r}\nINPUT_ZIP_SHA256 = 'x'\nDEADLINE_SECONDS = {deadline}\n"
             f"FALLBACK_DEADLINE_SECONDS = {fallback_deadline}\nDRIVE_JOB_DIR = '/content/drive/x/job-1'\n",
             "print('work')"]
    path.write_text(json.dumps({"cells": [{"cell_type": "code", "source": c} for c in cells]}), encoding="utf-8")
    return path


def build(preferred="a100", fallback="l4", min_vram=30, deadline=3000, l4_deadline=5000) -> dict:
    gpu = {"preferred": preferred, "fallback": fallback,
           "l4_settings": {"deadline_seconds": l4_deadline} if fallback else None}
    return {"gpu": gpu, "min_vram_gib": min_vram, "deadline_seconds": deadline}


class PortedGpuAndTimeTests(unittest.TestCase):
    """The HTTPS route's per-kind GPU and timeout logic, moved into modal_run (not rewritten)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.zip = self.d / "inputs.zip"
        with zipfile.ZipFile(self.zip, "w") as z:
            z.writestr("job.json", "{}")

    def test_the_kinds_run_on_the_workflow_route(self):
        for kind in ("film_clips", "retouch", "edit"):
            self.assertIn(kind, modal_run.RUNNABLE_KINDS)
            self.assertIn(kind, modal_run.BUILD_GPU_KINDS)
        self.assertNotIn("reel_clips", modal_run.RUNNABLE_KINDS)
        self.assertNotIn("sfx", modal_run.RUNNABLE_KINDS)

    def test_gpu_follows_the_build_manifest_a100_first_with_its_l4_fallback(self):
        self.assertEqual(modal_run.gpu_choice(build()), {"preferred": "A100-40GB", "fallback": "L4",
                                                         "function": "A100-40GB+L4"})
        self.assertEqual(modal_run.gpu_choice(build(min_vram=48))["preferred"], "A100-80GB")
        self.assertEqual(modal_run.gpu_choice(build(fallback=None)),
                         {"preferred": "A100-40GB", "fallback": None, "function": "A100-40GB"})
        self.assertEqual(modal_run.gpu_choice(build(preferred="l4", fallback=None))["function"], "L4")
        with self.assertRaises(ValueError):
            modal_run.gpu_choice(build(preferred="cpu"))
        self.assertEqual(modal_run.gpu_list(modal_run.gpu_choice(build())), ["A100-40GB", "L4"])

    def test_time_limit_is_the_longer_hard_stop_plus_setup_and_past_three_hours_is_refused(self):
        self.assertEqual(modal_run.watchdog_seconds(build(deadline=3000, l4_deadline=5000)),
                         5000 + modal_run.SETUP_S)
        self.assertEqual(modal_run.SETUP_S, 900)
        self.assertEqual(modal_run.FUNCTION_TIMEOUT_S, 3 * 3600)
        for kind in ("film_clips", "retouch", "edit"):
            nb = notebook(self.d / f"{kind}.ipynb", kind, 3000, 5000)
            p = modal_run.plan(nb, self.zip, build=build(), rates=PROD_RATES)
            self.assertEqual((p["kind"], p["gpu"], p["gpus"], p["timeout_seconds"]),
                             (kind, "A100-40GB+L4", ["A100-40GB", "L4"], 5900))
            self.assertAlmostEqual(p["forecast_usd"], modal_run.usd_forecast(build(), PROD_RATES))
            self.assertAlmostEqual(p["worst_usd"], p["forecast_usd"])
            with self.assertRaises(ValueError):   # the build manifest is required for these kinds
                modal_run.plan(nb, self.zip)
            long_ = build(deadline=3000, l4_deadline=modal_run.FUNCTION_TIMEOUT_S)
            with self.assertRaises(ValueError) as cm:
                modal_run.plan(nb, self.zip, build=long_, rates=PROD_RATES)
            self.assertIn("function timeout", str(cm.exception))
            other = build(deadline=2999)   # the notebook's hard stop must be the build's
            with self.assertRaises(ValueError):
                modal_run.plan(nb, self.zip, build=other, rates=PROD_RATES)

    def test_the_dollar_forecast_is_the_https_route_formula(self):
        """(watchdog + start overhead) at the dearer GPU + 4 cores + 48 GiB, x 1.25, from modal_usd_per_hour."""
        t = MODAL_TABLE
        hours = (5900 + t["start_overhead"]["seconds"]) / 3600
        want = hours * (t["A100-40GB"]["usd_per_hour"] + 4 * t["cpu_core"]["usd_per_hour"]
                        + 48 * t["memory_gib_hour"]["usd_per_hour"]) * 1.25
        self.assertAlmostEqual(modal_run.usd_forecast(build(), PROD_RATES), want)
        with self.assertRaises(ValueError):
            modal_run.usd_forecast(build(), {"modal_month_cap_usd": 42.5})   # no rate table: never defaulted
        self.assertAlmostEqual(modal_run.usd_estimate(100.0, ["A100-40GB", "L4"], PROD_RATES),
                               (100 + 600) / 3600 * (2.1 + 4 * 0.047 + 48 * 0.012) * 1.25)

    def test_the_longest_job_fits_the_github_actions_job(self):
        """A run that Modal may keep for FUNCTION_TIMEOUT_S, plus image build and GPU queue, ends well inside the
        workflow's per-request job timeout, and --abandon waits past it."""
        import yaml
        wf = yaml.safe_load(_requests.WORKFLOW.read_text(encoding="utf-8"))
        job_s = wf["jobs"]["run"]["timeout-minutes"] * 60
        self.assertLessEqual(modal_run.FUNCTION_TIMEOUT_S + modal_run.STARTUP_ALLOWANCE_S + 3600, job_s)
        self.assertGreater(modal_requests.ABANDON_AFTER_S, job_s)

    def test_run_modal_requests_the_gpu_list_cpu_memory_and_time_limit(self):
        nb = notebook(self.d / "edit.ipynb", "edit", 3000, 5000)
        fm = FakeModal(self.d / "vol", behavior=lambda v, c, j, a: (Path(v, j).mkdir(parents=True, exist_ok=True),
                                                                    {"hard_stopped": False})[1])
        with mock.patch.dict(sys.modules, {"modal": fm.module()}), mock.patch.dict(os.environ, {"HF_TOKEN": "t"}):
            out = modal_run.run_modal(nb, self.zip, self.d / "dl", build=build(), rates=PROD_RATES)
        kw = fm.function_kwargs
        self.assertEqual((kw["gpu"], kw["timeout"], kw["cpu"], kw["memory"]),
                         (["A100-40GB", "L4"], 5900, modal_run.CPU_CORES, modal_run.MEMORY_GIB * 1024))
        self.assertEqual(out["status"], "ok")
        self.assertAlmostEqual(out["usd"], modal_run.usd_estimate(out["seconds"], ["A100-40GB", "L4"], PROD_RATES))

    def test_narration_stills_and_music_are_unchanged(self):
        nb = notebook(self.d / "n.ipynb", "narration", 1000, 1000)
        p = modal_run.plan(nb, self.zip)
        self.assertEqual((p["gpu"], p["gpus"], p["timeout_seconds"]), ("L4", ["L4"], 1900))
        self.assertAlmostEqual(p["worst_usd"], modal_run.modal_cost(1900, "L4"))


def _workflow_layout(case):
    """The CliTests fixture moved into a checkout under production/audiovisual (modal-request refuses other roots),
    with the production rates.json (both caps and the Modal rate table) beside the ledger."""
    titles = case.d / "production" / "audiovisual"
    case.root, case.ledger = titles / "selfish-giant", titles / "allowance-ledger.json"
    (case.d / ".git").mkdir(exist_ok=True)
    titles.mkdir(parents=True)
    (titles / "rates.json").write_text(json.dumps(PROD_RATES), encoding="utf-8")
    for slug in PROD_RATES.get("modal_title_cap_usd_overrides", {}):   # the override keys are checked against
        (titles / slug).mkdir()                                          # the title folders beside the ledger
        (titles / slug / "record.json").write_text("{}", encoding="utf-8")


class _KindFlow:
    """Request, run (the workflow's modal-run --request) and finish one built job of a ported kind."""
    MONTH = "2026-11"

    def flow(self, job_id):
        p = mock.patch.object(cli, "_MONTH", self.MONTH)
        p.start()
        self.addCleanup(p.stop)
        # modal-request stores inputs.zip in the private R2 media store (12 Dec 2026, a627115): the in-memory fake
        from tests.test_modal_requests import FakeR2
        r2 = FakeR2()
        p = mock.patch.object(modal_requests, "default_opener", lambda: r2)
        p.start()
        self.addCleanup(p.stop)
        rec = Record.load(self.root)
        job = next(j for j in cli._jobs(rec) if j["job_id"] == job_id)
        b = json.loads(Path(job["manifest"]).read_text(encoding="utf-8"))
        choice = modal_run.gpu_choice(b)
        code, out = run("modal-request", job_id, "--root", self.root, "--colab-units", 0)
        self.assertEqual(code, 0, out)
        path = modal_requests.request_path(self.root, job_id)
        req = json.loads(path.read_text())
        self.assertEqual(req["gpu"], choice["function"])
        self.assertAlmostEqual(req["worst_case_usd"], round(modal_run.usd_forecast(b, PROD_RATES), 6))
        ledger = budget.Ledger(self.ledger)
        self.assertEqual([r["status"] for r in ledger.modal_rows(job_id=job_id)], ["pending"])
        code, out = run("modal-request", job_id, "--root", self.root, "--colab-units", 0)
        self.assertEqual(code, 2, out)   # run once: an open request is never requested again
        req["status"] = "running"
        path.write_text(json.dumps(req))
        seen = {}

        def runner(notebook, inputs_zip, download_dir, on_contact=None, expected_sha256=None, build=None,
                   rates=None, run_id=None):
            seen.update(build=build, rates=rates)
            on_contact()
            folder = Path(download_dir) / job_id
            folder.mkdir(parents=True, exist_ok=True)
            return {"seconds": 60.0, "usd": modal_run.usd_estimate(60.0, modal_run.gpu_list(choice), rates),
                    "folder": folder, "status": "ok", "error": None}
        with mock.patch.object(modal_run, "run_modal", runner), mock.patch.dict(os.environ, {"HF_TOKEN": "t"}):
            code, out = run("modal-run", job_id, "--root", self.root, "--request", "--download", self.d / "dl")
        self.assertEqual(code, 0, out)
        self.assertEqual(seen["build"], b)                     # the GPU and time limit come from the build
        self.assertEqual(seen["rates"]["modal_usd_per_hour"], MODAL_TABLE)
        row = ledger.modal_rows(job_id=job_id)[0]
        self.assertEqual(row["status"], "ok")
        self.assertAlmostEqual(row["usd"], modal_run.usd_estimate(60.0, modal_run.gpu_list(choice), PROD_RATES))
        req = json.loads(path.read_text())
        req["status"] = "done"
        path.write_text(json.dumps(req))
        code, out = run("modal-request", job_id, "--root", self.root, "--colab-units", 0)
        self.assertEqual(code, 2, out)   # done: fetched and imported, never run again
        return b


def _only(base):
    def deco(cls):
        for name in [n for n in dir(base) if n.startswith("test_")]:
            setattr(cls, name, None)
        return cls
    return deco


@_only(_cli_tests.CliTests)
class FilmClipsOnModal(_KindFlow, _cli_tests.CliTests):
    def setUp(self):
        super().setUp()
        _workflow_layout(self)

    def test_film_clips_run_on_the_workflow_route_on_the_build_manifests_gpu(self):
        from PIL import Image
        self.init_and_plan()
        rates = self.d / "film-rates.json"
        rates.write_text(json.dumps(self.FILM_RATES))
        art = self.d / "art"
        art.mkdir()
        Image.new("RGB", (1280, 704), (40, 80, 120)).save(art / "start.png")
        spec = self.d / "clips.json"
        spec.write_text(json.dumps({"art_dir": str(art), "items": [
            {"key": f"pilot-{i}", "image": "start.png", "width": 1280, "height": 704, "seed": i,
             "prompt": "A lamp flame flickers; static locked-off camera.", "continue_from": None} for i in (1, 2)]}))
        code, out = run("job", "film_clips", "--root", self.root, "--rates", rates, "--spec", spec, "--job-id", "fc-1")
        self.assertEqual(code, 0, out)
        b = self.flow("fc-1")   # flow() checks the request's GPU is gpu_choice(build) and its worst case
        self.assertEqual(modal_run.plan(self.root / "jobs" / "fc-1" / "film_clips.ipynb",
                                        self.root / "jobs" / "fc-1" / "inputs.zip", build=b,
                                        rates=PROD_RATES)["timeout_seconds"], modal_run.watchdog_seconds(b))

    def test_a_job_staged_on_the_colab_exchange_is_never_requested(self):
        """Ported: a job whose inputs were uploaded for the Colab exchange could run twice."""
        self.init_and_plan()
        rates = self.d / "film-rates.json"
        rates.write_text(json.dumps(self.FILM_RATES))
        from PIL import Image
        art = self.d / "art"
        art.mkdir()
        Image.new("RGB", (1280, 704), (40, 80, 120)).save(art / "start.png")
        spec = self.d / "clips.json"
        spec.write_text(json.dumps({"art_dir": str(art), "items": [
            {"key": "pilot-1", "image": "start.png", "width": 1280, "height": 704, "seed": 1,
             "prompt": "A lamp flame flickers.", "continue_from": None}]}))
        self.assertEqual(run("job", "film_clips", "--root", self.root, "--rates", rates, "--spec", spec,
                             "--job-id", "fc-2")[0], 0)
        Record.load(self.root).event("job", "exchange_uploaded", {"job_id": "fc-2"})
        code, out = run("modal-request", "fc-2", "--root", self.root, "--colab-units", 0)
        self.assertEqual(code, 2, out)
        self.assertIn("Colab exchange", out)
        self.assertFalse(modal_requests.request_path(self.root, "fc-2").exists())


@_only(_retouch_tests.RetouchCli)
class RetouchOnModal(_KindFlow, _retouch_tests.RetouchCli):
    def setUp(self):
        super().setUp()
        _workflow_layout(self)

    def test_retouch_runs_on_the_workflow_route_on_the_build_manifests_gpu(self):
        scenes, first, base, _ = self.retouch_ready()
        spec = self.d / "retouch.json"
        spec.write_text(json.dumps({"items": [{
            "key": first, "source": {"job": base, "file": f"{first}.png"},
            "regions": [{"find": "beard", "prompt": "smooth clean-shaven chin"}],
            "prompt": "Judge Mohit at his desk, 1880s", "seed": 5, "candidates": 2, "strength": 0.9}]}))
        rates = self.d / "rates-retouch.json"
        rates.write_text(json.dumps({"retouch": {"s_per_step": 1.0, "units_per_hour": 1.94,
                                                 "steps": _retouch_tests.colab_jobs.RETOUCH_STEPS,
                                                 "decode_s": 60, "export_s": 30}}))
        code, out = run("job", "retouch", "--root", self.root, "--rates", rates, "--spec", spec,
                        "--film", 1, "--job-id", "retouch-film-01")
        self.assertEqual(code, 0, out)
        self.flow("retouch-film-01")


@_only(_edit_tests.EditCli)
class EditOnModal(_KindFlow, _edit_tests.EditCli):
    def setUp(self):
        super().setUp()
        _workflow_layout(self)

    def test_edit_runs_on_the_workflow_route_on_an_a100(self):
        sid, base, key, _ = self.edit_ready()
        spec = self.d / "edit.json"
        spec.write_text(json.dumps({"items": [{
            "key": key, "source": {"job": base, "file": f"{key}.png"},
            "refs": [{"job": base, "file": f"{sid}-1.png"}], "refs_purpose": "the lighting of the room in image 2",
            "instruction": "Remove the beard; Judge Mohit is clean-shaven.", "negative": "beard",
            "seed": 5, "candidates": 2, "steps": 40, "true_cfg_scale": 4.0}], "min_vram_gib": 30}))
        rates = self.d / "rates-edit.json"
        rates.write_text(json.dumps({"edit": {"s_per_step": 3.75, "units_per_hour": 1.94,
                                              "units_per_hour_a100": 4.5, "steps": _edit_tests.colab_jobs.EDIT_RATE_STEPS,
                                              "decode_s": 1500, "export_s": 120}}))
        code, out = run("job", "edit", "--root", self.root, "--rates", rates, "--spec", spec,
                        "--film", 1, "--job-id", "edit-film-01")
        self.assertEqual(code, 0, out)
        b = self.flow("edit-film-01")
        self.assertTrue(modal_run.gpu_choice(b)["preferred"].startswith("A100"))


if __name__ == "__main__":
    unittest.main()
