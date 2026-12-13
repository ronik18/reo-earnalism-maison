"""The RunPod backend of the GPU route (references/runpod-route.md): plan and worst case, GPU choice under the rates.json
ceilings, refusals before any pod is made, an end-to-end run through the real relay server (eav/runpod_boot.py) and
worker (eav/runpod_worker.py) against a fake RunPod API, the time-limit stop, the sweep, the ledger and the CLI."""
import base64
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock

from eav import budget, cli, modal_requests, modal_run, runpod_run
from tests import test_modal_requests as _tmr
from tests.test_modal_run import run

RATES = {"runpod_usd_per_hour": {
    "A100-80GB": {"usd_per_hour": 2.2, "source": "test"},
    "L40S": {"usd_per_hour": 1.0, "source": "test"},
    "L4": {"usd_per_hour": 0.6, "source": "test"},
    "disk_gb_hour": {"usd_per_hour": 0.0002, "source": "test"},
    "start_overhead": {"seconds": 1500, "source": "test"}}}
CATALOG = [{"id": "NVIDIA L4", "price": {"secure": 0.44, "community": 0.39}},
           {"id": "NVIDIA L40S", "price": {"secure": 0.86}},
           {"id": "NVIDIA A100 80GB PCIe", "price": {"secure": 1.64}},
           {"id": "NVIDIA A100-SXM4-80GB", "price": {"secure": 2.49}}]   # above the A100 ceiling: never taken


def notebook(folder: Path, body: str, deadline=60, kind="music", job_id="rp-test-1") -> tuple:
    """A minimal eav job notebook (RUN = False, the config cell, one work cell) and its inputs.zip."""
    folder.mkdir(parents=True, exist_ok=True)
    inputs = folder / "inputs.zip"
    with zipfile.ZipFile(inputs, "w") as z:
        z.writestr("hello.txt", "inputs\n")
    config = (f"JOB_ID = {job_id!r}\nKIND = {kind!r}\nINPUT_ZIP_SHA256 = 'x'\nDEADLINE_SECONDS = {deadline}\n"
              "DRIVE_JOB_DIR = '/content/drive/MyDrive/x'\n")
    nb = {"cells": [{"cell_type": "code", "source": "RUN = False"}, {"cell_type": "code", "source": config},
                    {"cell_type": "code", "source": body}], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    path = folder / "music.ipynb"
    path.write_text(json.dumps(nb))
    return path, inputs


WORK = ("import json, os, zipfile, pathlib\n"
        "d = pathlib.Path(DRIVE_JOB_DIR)\n"
        "names = zipfile.ZipFile(d / 'inputs.zip').namelist()\n"
        "(d / 'out.txt').write_text('made on ' + ','.join(names))\n"
        "(d / 'manifest.json').write_text(json.dumps({'job_id': JOB_ID, 'status': 'COMPLETE'}))\n")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class FakeApi:
    """RunPod's REST API in memory; create() really starts the relay the pod's start command would run (decoded from
    the body's EAV_BOOT) on a local port, with the body's environment."""

    def __init__(self, home: Path, catalog=CATALOG, fail_ids=()):
        self.home, self.catalog, self.fail_ids = home, catalog, set(fail_ids)
        self.created, self.terminated, self.live, self.procs = [], [], [], {}
        self.port = None

    def gpus(self):
        return self.catalog

    def pods(self):
        return [p for p in self.live if p["id"] not in self.terminated]

    def pod(self, pod_id):
        return {"id": pod_id, "cost": 0.5}

    def create(self, body):
        self.created.append(body)
        if body["gpu"]["id"] in self.fail_ids:
            raise runpod_run.RunPodError("There are no longer any instances available", 400)
        pod_id = f"pod{len(self.created)}"
        boot = self.home / "boot.py"
        boot.write_bytes(base64.b64decode(body["env"]["EAV_BOOT"]))
        self.port = free_port()
        env = {**os.environ, **body["env"], "EAV_HOME": str(self.home / "eav"), "EAV_PORT": str(self.port)}
        env.pop("PYTHONPATH", None)
        self.procs[pod_id] = subprocess.Popen([sys.executable, str(boot)], env=env, stdout=subprocess.DEVNULL,
                                              stderr=subprocess.DEVNULL)
        pod = {"id": pod_id, "name": body["name"]}
        self.live.append(pod)
        return pod

    def terminate(self, pod_id):
        self.terminated.append(pod_id)
        proc = self.procs.get(pod_id)
        if proc is not None:
            proc.kill()
            proc.wait()

    def relay(self, pod_id, body_token):
        return runpod_run.Relay(f"http://127.0.0.1:{self.port}", body_token, sleep=lambda s: time.sleep(0.1))


class RunPodUnitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def test_plan_prices_the_time_limit_at_the_dearest_ceiling_with_the_disk(self):
        nb, inputs = notebook(self.d / "job", WORK, deadline=600)
        p = runpod_run.plan(nb, inputs, rates=RATES)
        self.assertEqual((p["gpus"], p["gpu"], p["disk_gb"], p["cloud"]), (["L4", "L40S"], "L4+L40S", 60, "SECURE"))
        self.assertEqual(p["timeout_seconds"], 600 + modal_run.TIMEOUT_MARGIN_S)
        want = (600 + modal_run.TIMEOUT_MARGIN_S + 1500) / 3600 * (1.0 + 60 * 0.0002) * runpod_run.MARGIN
        self.assertAlmostEqual(p["worst_usd"], want)

    def test_plan_refuses_without_the_rates_table_or_its_sources(self):
        nb, inputs = notebook(self.d / "job", WORK)
        with self.assertRaisesRegex(ValueError, "runpod_usd_per_hour"):
            runpod_run.plan(nb, inputs, rates={})
        bad = json.loads(json.dumps(RATES))
        bad["runpod_usd_per_hour"]["L4"]["source"] = ""
        with self.assertRaisesRegex(ValueError, "L4 needs"):
            runpod_run.plan(nb, inputs, rates=bad)

    def test_built_jobs_follow_the_build_manifest(self):
        self.assertEqual(runpod_run.gpu_classes("film_clips", {"gpu": {"preferred": "a100", "fallback": "l4"}}),
                         ["A100-80GB", "L4"])
        self.assertEqual(runpod_run.gpu_classes("edit", {"gpu": {"preferred": "a100"}}), ["A100-80GB"])
        self.assertEqual(runpod_run.gpu_classes("retouch", {"gpu": {"preferred": "l4"}}), ["L4"])
        with self.assertRaises(ValueError):
            runpod_run.gpu_classes("edit", {"gpu": {"preferred": "h100"}})

    def test_choose_keeps_the_order_and_skips_gpus_above_their_ceiling(self):
        table = runpod_run.usd_rates(RATES)
        picks = runpod_run.choose(["A100-80GB", "L4"], CATALOG, table)
        self.assertEqual(picks, [("A100-80GB", "NVIDIA A100 80GB PCIe", 1.64), ("L4", "NVIDIA L4", 0.44)])

    def test_pod_body_is_secure_with_no_ssh_and_the_relay_port(self):
        body = runpod_run.pod_body("eav-x-0123456789ab-1999999999", "NVIDIA L4", 60, "tok", 1999999999)
        self.assertEqual((body["cloud"], body["startSsh"], body["ports"], body["image"]),
                         ("SECURE", False, ["8000/http"], runpod_run.IMAGE))
        self.assertEqual(body["gpu"], {"id": "NVIDIA L4", "count": 1, "allowedCudaVersions": ["12.8", "12.9", "13.0"]})
        self.assertEqual(base64.b64decode(body["env"]["EAV_BOOT"]).decode(), runpod_run.boot_source())
        self.assertNotIn("RUNPOD_API_KEY", json.dumps(body))

    def test_pod_names_carry_the_run_and_the_deadline(self):
        name = runpod_run.pod_name("edit-thakurda-ownerfix-20261213b", "edit-thakurda-ownerfix-20261213b#5", 1765000000)
        m = runpod_run.NAME_RE.match(name)
        self.assertIsNotNone(m, name)
        self.assertEqual((m.group(1), int(m.group(2))), (runpod_run.run_tag("edit-thakurda-ownerfix-20261213b#5"),
                                                         1765000000))

    def test_no_gpu_under_the_ceilings_is_refused_before_any_pod(self):
        nb, inputs = notebook(self.d / "job", WORK)
        api = FakeApi(self.d, catalog=[{"id": "NVIDIA L4", "price": {"secure": 0.9}}])
        contacted = []
        with self.assertRaisesRegex(runpod_run.NotStarted, "ceiling"):
            runpod_run.run_runpod(nb, inputs, self.d / "dl", on_contact=lambda: contacted.append(1), rates=RATES,
                                  run_id="rp-test-1#1", api=api)
        self.assertEqual((contacted, api.created), ([], []))

    def test_a_run_whose_pod_exists_is_never_started_again(self):
        nb, inputs = notebook(self.d / "job", WORK)
        api = FakeApi(self.d)
        api.live.append({"id": "old", "name": runpod_run.pod_name("rp-test-1", "rp-test-1#1", 1999999999)})
        with self.assertRaisesRegex(runpod_run.NotStarted, "never started twice"):
            runpod_run.run_runpod(nb, inputs, self.d / "dl", rates=RATES, run_id="rp-test-1#1", api=api)
        self.assertEqual(api.created, [])

    def test_missing_api_key_is_not_started(self):
        with self.assertRaisesRegex(runpod_run.NotStarted, "RUNPOD_API_KEY"):
            runpod_run.Api("")

    def test_sweep_terminates_only_expired_eav_pods_or_the_named_run(self):
        api = FakeApi(self.d)
        old = runpod_run.pod_name("a", "a#1", 1000)
        new = runpod_run.pod_name("b", "b#1", 4000000000)
        api.live += [{"id": "p1", "name": old}, {"id": "p2", "name": new}, {"id": "p3", "name": "someone-elses-pod"}]
        self.assertEqual(runpod_run.sweep(api, now=lambda: 5000), ["p1"])
        self.assertEqual(runpod_run.sweep(api, now=lambda: 5000, run_id="b#1"), ["p2"])
        self.assertNotIn("p3", api.terminated)

    def test_api_errors_never_carry_the_key(self):
        class Opener:
            def open(self, req, timeout=None):
                raise urllib.error.HTTPError(req.full_url, 400, "bad", {}, __import__("io").BytesIO(
                    b'{"detail": "bad key sk_live_SECRET"}'))
        import urllib.error
        api = runpod_run.Api("sk_live_SECRET", opener=Opener(), sleep=lambda s: None)
        with self.assertRaises(runpod_run.RunPodError) as ctx:
            api.create({})
        self.assertNotIn("sk_live_SECRET", str(ctx.exception))


class RunPodEndToEndTests(unittest.TestCase):
    """The real relay and worker as local processes; only the RunPod API is faked."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        # no apt or pip in a test: the job's install layers are emptied
        p = mock.patch.object(runpod_run, "APT", [])
        p.start()
        self.addCleanup(p.stop)
        real = runpod_run.payload

        def no_pip(cells, config, archive, build=None):
            data = real(cells, config, archive, build)
            import io
            import tarfile
            src, out = tarfile.open(fileobj=io.BytesIO(data)), io.BytesIO()
            with tarfile.open(fileobj=out, mode="w") as tar:
                for m in src.getmembers():
                    blob = src.extractfile(m).read()
                    if m.name == "job.json":
                        job = json.loads(blob)
                        job["pip_layers"] = []
                        blob = json.dumps(job).encode()
                        m.size = len(blob)
                    tar.addfile(m, io.BytesIO(blob))
            return out.getvalue()
        p = mock.patch.object(runpod_run, "payload", no_pip)
        p.start()
        self.addCleanup(p.stop)

    def go(self, nb, inputs, api, **kw):
        contacted = []
        result = runpod_run.run_runpod(
            nb, inputs, self.d / "dl", on_contact=lambda: contacted.append(1), rates=RATES, run_id="rp-test-1#1",
            api=api, relay_factory=lambda pid: api.relay(pid, api.created[-1]["env"]["EAV_TOKEN"]),
            sleep=lambda s: time.sleep(min(s, 0.2)), hf_token="", **kw)
        return result, contacted

    def test_a_run_returns_the_job_folder_and_terminates_its_pod(self):
        nb, inputs = notebook(self.d / "job", WORK)
        api = FakeApi(self.d, fail_ids={"NVIDIA L4"})   # the first GPU has no stock: the next class is taken
        result, contacted = self.go(nb, inputs, api)
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual((contacted, result["gpu"], api.terminated), ([1], "NVIDIA L40S", ["pod2"]))
        folder = result["folder"]
        self.assertEqual((folder / "out.txt").read_text(), "made on hello.txt")
        self.assertEqual(json.loads((folder / "manifest.json").read_text())["status"], "COMPLETE")
        self.assertTrue((folder / "inputs.zip").is_file())
        want = result["seconds"] / 3600 * (0.86 + 60 * 0.0002)   # the catalog price was above the pod's 0.5
        self.assertAlmostEqual(result["usd"], want, places=9)

    def test_a_failing_cell_returns_failed_with_its_error_and_the_folder(self):
        nb, inputs = notebook(self.d / "job", WORK + "raise RuntimeError('model exploded')\n")
        api = FakeApi(self.d)
        result, _ = self.go(nb, inputs, api)
        self.assertEqual(result["status"], "failed")
        self.assertIn("model exploded", result["error"])
        self.assertTrue((result["folder"] / "out.txt").is_file())
        self.assertEqual(api.terminated, ["pod1"])

    def test_the_time_limit_stops_the_worker_and_keeps_what_it_made(self):
        nb, inputs = notebook(self.d / "job", WORK + "import time\ntime.sleep(120)\n", deadline=1)
        api = FakeApi(self.d)
        with mock.patch.object(modal_run, "TIMEOUT_MARGIN_S", 1):
            result, _ = self.go(nb, inputs, api)
        self.assertEqual(result["status"], "failed")
        self.assertIn("time limit", result["error"])
        self.assertTrue((result["folder"] / "out.txt").is_file())
        self.assertLess(result["seconds"], 60)

    def test_the_relay_refuses_a_request_without_the_run_token(self):
        nb, inputs = notebook(self.d / "job", WORK)
        api = FakeApi(self.d)
        api.create(runpod_run.pod_body("eav-x-0123456789ab-1999999999", "NVIDIA L4", 60, "the-token", 1999999999))
        self.addCleanup(api.terminate, "pod1")
        url = f"http://127.0.0.1:{api.port}/health"
        for _ in range(50):
            try:
                urllib.request.urlopen(url, timeout=2)
            except urllib.error.HTTPError as e:
                self.assertEqual(e.code, 401)
                break
            except OSError:
                time.sleep(0.1)
        else:
            self.fail("the relay never answered")
        ok = urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": "Bearer the-token"}))
        self.assertEqual(json.loads(ok.read())["phase"], "waiting")


import urllib.error  # noqa: E402  (used above inside the tests)


class RunPodWorkflowTests(unittest.TestCase):
    """runpod-jobs.yml: only runpod requests, RUNPOD_API_KEY only where a pod is made or ended, never a Modal token;
    modal-jobs.yml skips runpod requests, so each request is run by one workflow."""

    def setUp(self):
        import yaml
        self.flow = yaml.safe_load(_tmr.WORKFLOW.with_name("runpod-jobs.yml").read_text())
        self.text = _tmr.WORKFLOW.with_name("runpod-jobs.yml").read_text()
        self.modal = _tmr.WORKFLOW.read_text()

    def test_each_request_goes_to_one_workflow(self):
        self.assertIn('d.get("backend") != "runpod"', self.text)
        self.assertIn('d.get("backend", "modal") != "modal"', self.modal)
        self.assertEqual(self.flow["concurrency"]["group"], "runpod-jobs")

    def test_secrets_are_scoped_to_their_steps(self):
        self.assertNotIn("MODAL_TOKEN", self.text)
        users = []
        for name, job in self.flow["jobs"].items():
            for step in job.get("steps", []):
                env = step.get("env") or {}
                if any("RUNPOD_API_KEY" in str(v) for v in env.values()):
                    users.append(step.get("name"))
        self.assertEqual(users, ["Terminate expired eav pods", "Run on RunPod", "Terminate this run's pods"])

    def test_up_to_eight_legs_and_the_cleanup_always_runs(self):
        run_job = self.flow["jobs"]["run"]
        self.assertEqual(run_job["strategy"]["max-parallel"], 8)
        step = next(s for s in run_job["steps"] if s.get("name") == "Terminate this run's pods")
        self.assertTrue(step["if"].startswith("always()"))


class RunPodLedgerTests(unittest.TestCase):
    def test_a_modal_bill_never_covers_a_runpod_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = budget.Ledger(Path(tmp) / "ledger.json")
            ledger.record_modal_spend("2026-12", "a", 2.0, 100.0, "ok", "2026-12-01T00:00:00+00:00")
            ledger.record_modal_spend("2026-12", "b", 3.0, 100.0, "ok", "2026-12-01T00:00:00+00:00",
                                      backend="runpod")
            self.assertEqual([r.get("backend") for r in ledger.modal_rows(month="2026-12")], [None, "runpod"])
            time.sleep(1.1)
            ledger.record_modal_bill("2026-12", 10.0, "test")
            self.assertAlmostEqual(ledger.modal_spent("2026-12"), 13.0)


class RunPodRequestTests(_tmr.ModalRequestTests):
    """modal-request --backend runpod and the workflow's modal-run --request on such a request."""

    def setUp(self):
        super().setUp()
        rates = json.loads((self.titles / "rates.json").read_text())
        (self.titles / "rates.json").write_text(json.dumps({**rates, **RATES}))

    def test_request_records_the_backend_and_its_worst_case(self):
        code, out = self.request("--backend", "runpod")
        self.assertEqual(code, 0, out)
        self.assertIn("runpod-jobs", out)
        req = self.req()
        self.assertEqual((req["backend"], req["gpu"]), ("runpod", "L4+L40S"))
        p = runpod_run.plan(self.root / "jobs" / self.job_id / "narration.ipynb",
                            self.root / "jobs" / self.job_id / "inputs.zip", rates=RATES)
        self.assertAlmostEqual(req["worst_case_usd"], round(p["worst_usd"], 6))
        row = next(r for r in self.ledger.modal_rows(job_id=self.job_id))
        self.assertEqual((row["backend"], row["status"]), ("runpod", "pending"))
        self.assertEqual(modal_requests.validate(req, self.req_path), [])

    def test_run_request_goes_to_runpod_and_records_the_pod(self):
        self.assertEqual(self.request("--backend", "runpod")[0], 0)
        self.set_status("running")
        seen = []

        def fake(notebook, inputs_zip, download_dir, on_contact=None, run_id=None, **kw):
            seen.append(run_id)
            on_contact()
            folder = Path(download_dir) / "job"
            folder.mkdir(parents=True, exist_ok=True)
            return {"seconds": 100.0, "usd": 0.02, "folder": folder, "status": "ok", "error": None,
                    "pod_id": "abc123", "gpu": "NVIDIA L4"}
        with mock.patch.object(runpod_run, "run_runpod", fake), \
                mock.patch.object(modal_run, "run_modal", side_effect=AssertionError("Modal must not run")):
            code, out = run("modal-run", self.job_id, "--root", self.root, "--request")
        self.assertEqual(code, 0, out)
        run_rec = self.req()["run"]
        self.assertEqual((seen, run_rec["backend"], run_rec["pod_id"], run_rec["gpu"], run_rec["usd"]),
                         ([self.req()["pending_run_id"]], "runpod", "abc123", "NVIDIA L4", 0.02))
        self.assertTrue(self.req()["modal_contacted_at"])

    def test_a_run_refused_before_any_pod_releases_its_row(self):
        self.assertEqual(self.request("--backend", "runpod")[0], 0)
        self.set_status("running")
        with mock.patch.object(runpod_run, "run_runpod",
                               side_effect=runpod_run.NotStarted("no GPU at or below its ceiling")):
            code, out = run("modal-run", self.job_id, "--root", self.root, "--request")
        self.assertEqual(code, 3, out)
        self.assertEqual(self.req()["status"], "refused")
        self.assertEqual([r["status"] for r in self.ledger.modal_rows(job_id=self.job_id)
                          if r["status"] == "pending"], [])

    def test_an_unknown_backend_is_an_invalid_request(self):
        self.assertEqual(self.request("--backend", "runpod")[0], 0)
        req = self.req()
        req["backend"] = "elsewhere"
        self.assertTrue(any("backend" in e for e in modal_requests.validate(req, self.req_path)))


# the inherited Modal request tests already run in tests/test_modal_requests.py
for _name in [n for n in dir(_tmr.ModalRequestTests) if n.startswith("test_")]:
    if getattr(RunPodRequestTests, _name) is getattr(_tmr.ModalRequestTests, _name):
        setattr(RunPodRequestTests, _name, None)


if __name__ == "__main__":
    unittest.main()
