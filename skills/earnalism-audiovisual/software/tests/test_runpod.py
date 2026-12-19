"""The RunPod backend of the GPU route (references/runpod-route.md): plan and worst case, GPU choice under the rates.json
ceilings, refusals before any pod is made, an end-to-end run through the real relay server (eav/runpod_boot.py) and
worker (eav/runpod_worker.py) against a fake RunPod API, the time-limit stop, the sweep, the ledger and the CLI."""
import base64
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock

from eav import budget, cli, modal_requests, modal_run, runpod_run
from tests import test_modal_requests as _tmr
from tests.test_modal_run import run

RATES = {"runpod_usd_per_hour": {
    "A100-80GB": {"usd_per_hour": 2.2, "source": "test"},
    "H100-80GB": {"usd_per_hour": 3.0, "source": "test"},
    "H200": {"usd_per_hour": 3.0, "source": "test"},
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
        life = 600 + modal_run.TIMEOUT_MARGIN_S + 1500 + runpod_run.DIE_SLACK_S + runpod_run.SWEEP_LAG_S
        want = life / 3600 * (1.0 + 60 * 0.0002) * runpod_run.MARGIN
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
                         ["A100-80GB", "H100-80GB", "H200", "L4"])
        self.assertEqual(runpod_run.gpu_classes("edit", {"gpu": {"preferred": "a100"}}),
                         ["A100-80GB", "H100-80GB", "H200"])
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
        # no CUDA filter: RunPod's v2 API refused every allowedCudaVersions form (13 Dec 2026); the image's own
        # cuda>=12.8 start check is lifted and the relay refuses a driver older than CUDA 12
        self.assertEqual(body["gpu"], {"id": "NVIDIA L4", "count": 1})
        self.assertEqual(body["env"]["NVIDIA_DISABLE_REQUIRE"], "1")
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

    def test_pod_list_is_never_assumed_empty(self):
        """Only the whole list counts. An error body, another shape, an empty body, a missing paging field or a
        second page raises: an empty list would tell the duplicate check, the clean-up and the sweep that no pod
        exists."""
        def api_for(body):
            class Opener:
                def open(self, req, timeout=None):
                    class R:
                        status = 200
                        def read(self_):
                            return body
                        def __enter__(self_):
                            return self_
                        def __exit__(self_, *a):
                            return False
                    return R()
            return runpod_run.Api("k", opener=Opener(), sleep=lambda s: None)
        whole = {"pods": [{"id": "p1", "name": "eav-x"}], "pagination": {"hasNextPage": False, "nextCursor": None}}
        self.assertEqual(api_for(json.dumps(whole).encode()).pods(), whole["pods"])
        self.assertEqual(api_for(b'{"pods": [], "pagination": {"hasNextPage": false}}').pods(), [])
        for bad in (b"", b"null", b'{"error": "internal"}', b'{"data": [{"id": "p1"}]}', b'[{"id": "p1"}]',
                    b'{"pods": null, "pagination": {"hasNextPage": false}}', b'{"pods": ["p1"], "pagination": '
                    b'{"hasNextPage": false}}', b'{"pods": []}', b'{"pods": [], "pagination": {"hasNextPage": true, '
                    b'"nextCursor": "c"}}', b'{"pods": [], "pagination": {}}'):
            with self.assertRaises(runpod_run.RunPodError, msg=bad):
                api_for(bad).pods()
        with self.assertRaises(runpod_run.RunPodError):       # the sweep fails loudly instead of reporting nothing
            runpod_run.sweep(api_for(b'{"error": "internal"}'))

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


class StubApi:
    """RunPod's API with no relay behind it: create() is scripted per GPU id."""

    def __init__(self, outcomes):
        self.outcomes, self.created, self.terminated, self.live = dict(outcomes), [], [], []

    def gpus(self):
        return CATALOG

    def pods(self):
        return [x for x in self.live if x["id"] not in self.terminated]

    def pod(self, pod_id):
        return {"id": pod_id}

    def create(self, body):
        self.created.append(body)
        how = self.outcomes.get(body["gpu"]["id"], "ok")
        pod = {"id": f"pod{len(self.created)}", "name": body["name"]}
        if how in ("ok", "unknown", "no-id"):
            self.live.append(pod)   # RunPod made the pod whatever the answer said
        if how == "unknown":
            raise runpod_run.RunPodError("RunPod POST /v2/pods: no response timed out", None)
        if how == "no-id":
            return {"error": "?"}
        if how == "refused":
            raise runpod_run.RunPodError("There are no longer any instances available", 400)
        return pod

    def terminate(self, pod_id):
        self.terminated.append(pod_id)


class StubRelay:
    def __init__(self, phases):
        self.phases, self.calls = list(phases), []

    def health(self):
        return {"ok": True, "phase": "waiting"}

    def upload(self, payload):
        return 1

    def start(self, parts, payload, hf_token=""):
        self.calls.append("start")
        return {"phase": "starting"}

    def status(self):
        return {"phase": self.phases.pop(0) if len(self.phases) > 1 else self.phases[0]}

    def stop(self):
        self.calls.append("stop")

    def result(self):
        raise AssertionError("no result is fetched")


class RunPodFailureTests(unittest.TestCase):
    """The review's cases (13 Dec 2026): an unknown create outcome never makes a second pod and its pod is ended; the
    poll never outlives the pod's end; a container that comes back empty is a restart, never a second run."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.nb, self.inputs = notebook(self.d / "job", WORK)

    def go(self, api, relay=None, clock=None):
        t = {"now": 0.0}

        def tick(s):
            t["now"] += s
        return runpod_run.run_runpod(self.nb, self.inputs, self.d / "dl", rates=RATES, run_id="rp-test-1#1", api=api,
                                     relay_factory=lambda pid: relay or StubRelay(["finished"]),
                                     clock=clock or (lambda: t["now"]), sleep=tick, hf_token="")

    def test_an_unknown_create_outcome_never_tries_a_second_gpu_and_its_pod_is_terminated(self):
        for how in ("unknown", "no-id"):
            api = StubApi({"NVIDIA L4": how})
            if how == "unknown":   # the pod is not listed when the runner first looks, only later
                real = api.pods
                seen = {"n": 0}

                def pods():
                    seen["n"] += 1
                    return [] if seen["n"] <= 2 else real()
                api.pods = pods
            ticks = iter(range(0, 10 ** 6, 10))   # 10 s pass between any two readings of the clock
            result = self.go(api, clock=lambda: next(ticks))
            self.assertEqual(len(api.created), 1, how)   # the L40S was never tried
            self.assertEqual(api.terminated, ["pod1"], how)
            self.assertEqual(result["status"], "failed", how)
            self.assertGreater(result["usd"], 0, how)

    def test_definite_refusals_of_every_gpu_cost_nothing(self):
        api = StubApi({"NVIDIA L4": "refused", "NVIDIA L40S": "refused"})
        result = self.go(api)
        rounds = runpod_run.CAPACITY_WAIT_S // runpod_run.CAPACITY_RETRY_S + 1   # it waits for stock, then gives up
        self.assertEqual((len(api.created), api.terminated, result["status"], result["usd"]),
                         (2 * rounds, [], "failed", 0.0))
        self.assertIn(f"{rounds} round(s)", result["error"])

    def test_stock_that_appears_while_it_waits_is_taken(self):
        api = StubApi({"NVIDIA L4": "refused", "NVIDIA L40S": "refused"})
        real = api.create

        def create(body):
            if len(api.created) >= 6:   # the fourth round finds an L4
                api.outcomes.pop("NVIDIA L4", None)
            return real(body)
        api.create = create
        result = self.go(api)
        self.assertEqual((result["pod_id"], result["gpu"], len(api.created)), ("pod7", "NVIDIA L4", 7))
        self.assertEqual(api.terminated, ["pod7"])
        self.assertTrue(all(runpod_run.NAME_RE.match(b["name"]) for b in api.created))

    def test_a_relay_refused_by_the_proxy_stops_after_five_minutes_not_the_full_wait(self):
        # run #8 (13 Dec 2026): Cloudflare answered 403 (error 1010) to every relay call for 1500 s
        class Blocked(StubRelay):
            def health(self):
                raise runpod_run.RunPodError("relay GET /health: 403 error code: 1010", 403)
        api, t = StubApi({}), {"now": 0.0}
        result = runpod_run.run_runpod(self.nb, self.inputs, self.d / "dl", rates=RATES, run_id="rp-test-1#1",
                                       api=api, relay_factory=lambda pid: Blocked(["finished"]),
                                       clock=lambda: t["now"], sleep=lambda s: t.__setitem__("now", t["now"] + s),
                                       hf_token="")
        self.assertEqual(result["status"], "failed")
        self.assertIn("refused for 300 s", result["error"])
        self.assertLess(result["seconds"], runpod_run.RELAY_BLOCKED_S + 120)
        self.assertEqual(api.terminated, ["pod1"])

    def test_a_phase_that_never_ends_is_bounded_by_the_pods_end(self):
        api, relay = StubApi({}), StubRelay(["running", "packing"])
        result = self.go(api, relay)
        self.assertEqual(result["status"], "failed")
        self.assertIn("did not finish by the pod's end", result["error"])
        self.assertIn("stop", relay.calls)
        self.assertEqual(api.terminated, ["pod1"])
        limit = runpod_run.PROVISION_S + 600 + modal_run.TIMEOUT_MARGIN_S + runpod_run.DIE_SLACK_S
        self.assertLessEqual(result["seconds"], limit + 2 * runpod_run.POLL_S)

    def test_a_brief_proxy_404_during_the_run_is_waited_out(self):
        # run edit-thakurda-ownerfix-20261214a (14 Dec 2026): one 404 from RunPod's proxy 33 min into the run ended it,
        # the pod was terminated and US$1.17 of work was lost. A short loss of the relay is now waited out.
        class Flaky(StubRelay):
            def __init__(self, phases):
                super().__init__(phases)
                self.n = 0

            def status(self):
                self.n += 1
                if 3 <= self.n <= 6:   # about 80 s without an answer
                    raise runpod_run.RunPodError("relay GET /status: 404 ", 404)
                return super().status()
        api, relay = StubApi({}), Flaky(["running", "running", "running", "running", "running", "running", "restarted"])
        result = self.go(api, relay)
        self.assertEqual(result["status"], "restarted")   # it kept polling past the 404s and saw the real outcome
        self.assertNotIn("404", result["error"] or "")
        self.assertEqual(api.terminated, ["pod1"])

    def test_a_relay_lost_for_good_ends_after_the_grace_not_at_once_and_not_never(self):
        class Gone(StubRelay):
            def status(self):
                raise runpod_run.RunPodError("relay GET /status: 404 ", 404)
        api = StubApi({})
        result = self.go(api, Gone(["running"]))
        self.assertEqual(result["status"], "failed")
        self.assertIn("stopped answering", result["error"])
        self.assertGreaterEqual(result["seconds"], runpod_run.RELAY_LOST_S)
        self.assertLess(result["seconds"], runpod_run.RELAY_LOST_S + runpod_run.PROVISION_S)
        self.assertEqual(api.terminated, ["pod1"])

    def test_a_container_back_without_its_disk_is_a_restart(self):
        api = StubApi({})
        result = self.go(api, StubRelay(["running", "waiting"]))
        self.assertEqual(result["status"], "restarted")
        self.assertEqual(api.terminated, ["pod1"])

    def test_the_sweep_goes_on_past_a_pod_that_will_not_terminate(self):
        api = StubApi({})
        api.live = [{"id": "p1", "name": "eav-a-0123456789ab-0000001000"},
                    {"id": "p2", "name": "eav-b-0123456789ab-0000001000"}]
        real = api.terminate

        def terminate(pod_id):
            if pod_id == "p1":
                raise runpod_run.RunPodError("500", 500)
            real(pod_id)
        api.terminate = terminate
        with self.assertRaises(runpod_run.RunPodError):
            runpod_run.sweep(api, now=lambda: 5000)
        self.assertEqual(api.terminated, ["p2"])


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

    def test_only_regular_files_come_back(self):
        nb, inputs = notebook(self.d / "job", WORK + "os.symlink('out.txt', d / 'latest')\n(d / 'empty').mkdir()\n")
        api = FakeApi(self.d)
        result, _ = self.go(nb, inputs, api)
        self.assertEqual(result["status"], "ok", result)
        names = sorted(x.name for x in result["folder"].iterdir())
        self.assertEqual(names, ["inputs.zip", "manifest.json", "out.txt"])

    def test_a_repeated_start_is_answered_and_never_runs_twice(self):
        api = FakeApi(self.d)
        api.create(runpod_run.pod_body("eav-x-0123456789ab-1999999999", "NVIDIA L4", 60, "tok", 1999999999))
        self.addCleanup(api.terminate, "pod1")
        relay = runpod_run.Relay(f"http://127.0.0.1:{api.port}", "tok", sleep=lambda s: time.sleep(0.2))
        for _ in range(50):
            try:
                relay.health()
                break
            except runpod_run.RunPodError:
                time.sleep(0.1)
        blob = b"not a tar"
        relay.upload(blob)
        first = relay.start(1, blob)
        again = relay.start(1, blob)
        self.assertEqual(first["phase"], "starting")
        self.assertIn(again["phase"], ("starting", "start_failed"))
        with self.assertRaises(runpod_run.RunPodError):
            relay.start(1, b"another payload")
        for _ in range(50):
            st = relay.status()
            if st["phase"] == "start_failed":
                break
            time.sleep(0.1)
        self.assertEqual(st["phase"], "start_failed")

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
        self.assertIn('d.get("backend") == "runpod"', self.modal)   # any other value is run, or refused, by modal-jobs
        self.assertIn('[ "$backend" != runpod ]', self.text)          # the mark step checks the file at the branch head
        self.assertIn('[ "$backend" = runpod ]', self.modal)
        self.assertEqual(self.flow["concurrency"]["group"], "runpod-jobs")

    def test_secrets_are_scoped_to_their_steps(self):
        self.assertNotIn("MODAL_TOKEN", self.text)
        users = []
        for name, job in self.flow["jobs"].items():
            for step in job.get("steps", []):
                env = step.get("env") or {}
                if any("RUNPOD_API_KEY" in str(v) for v in env.values()):
                    users.append(step.get("name"))
        self.assertEqual(users, ["Terminate expired eav pods", "Preflight the RunPod balance (read only)", "Run on RunPod",
                                 "Terminate this run's pods"])

    def test_the_balance_preflight_gates_every_paid_step(self):
        """Spec 3.7: the RunPod balance is read and must cover the open RunPod requests before the probe, the inputs and
        the run; a failed preflight leaves RunPod uncontacted, so refuse-unstarted refuses the request."""
        steps = self.flow["jobs"]["run"]["steps"]
        names = [s_.get("name") for s_ in steps]
        pre = steps[names.index("Preflight the RunPod balance (read only)")]
        self.assertLess(names.index("Mark the request running (only the push token)"), names.index(pre["name"]))
        self.assertIn("preflight-spend", pre["run"])
        self.assertIn("--runpod-requests --require runpod", pre["run"])
        self.assertTrue(pre.get("continue-on-error"))
        probe = next(s_ for s_ in steps if s_.get("id") == "probe")
        self.assertEqual(probe["if"], "steps.preflight.outcome == 'success'")
        unstarted = next(s_ for s_ in steps if s_.get("id") == "unstarted")
        self.assertIn("preflight=${{ steps.preflight.outcome }}", unstarted["env"]["OUTCOMES"])

    def test_the_schedule_only_sweeps(self):
        """The schedule lives in runpod-sweep.yml with its own concurrency group: a long job run cannot keep a
        scheduled sweep waiting, and a sweep cannot displace a waiting job run. It runs no request."""
        import yaml
        self.assertNotIn("schedule", self.flow[True])   # yaml reads the key `on` as True
        self.assertIn("github.event_name != 'schedule'", self.flow["jobs"]["list"]["if"])
        self.assertNotIn("needs", self.flow["jobs"]["sweep"])
        text = _tmr.WORKFLOW.with_name("runpod-sweep.yml").read_text()
        sweep = yaml.safe_load(text)
        self.assertEqual(list(sweep[True]), ["schedule"])
        self.assertTrue(sweep[True]["schedule"][0]["cron"])
        self.assertEqual(sweep["concurrency"], {"group": "runpod-sweep", "cancel-in-progress": False})
        self.assertNotEqual(sweep["concurrency"]["group"], self.flow["concurrency"]["group"])
        self.assertEqual(list(sweep["jobs"]), ["sweep"])
        self.assertEqual(sweep["permissions"], {"contents": "read"})
        steps = sweep["jobs"]["sweep"]["steps"]
        self.assertEqual(steps[-1]["run"].strip().splitlines()[-1].strip(), "python3 -S -m eav.runpod_run sweep")
        self.assertEqual([k for st in steps for k in (st.get("env") or {})], ["RUNPOD_API_KEY"])
        for word in ("modal-requests", "modal-run", "CLOUDFLARE", "HF_TOKEN", "git push"):
            self.assertNotIn(word, text)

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
        # modal-request --backend runpod counts the pilot envelope on the provider ledger (tests/test_runpod_envelope.py)
        from tests.test_runpod_envelope import seed_envelope
        _, patch = seed_envelope(self.d / "provider")
        patch.start()
        self.addCleanup(patch.stop)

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



class UserAgentTests(unittest.TestCase):
    def test_every_call_names_the_client_not_python_urllib(self):
        seen = {}

        class Opener:
            def open(self, req, timeout=None):
                seen["ua"] = req.get_header("User-agent")
                raise urllib.error.HTTPError(req.full_url, 404, "x", {}, io.BytesIO(b"{}"))
        runpod_run._request(Opener(), "GET", "https://x-8000.proxy.runpod.net/health")
        self.assertEqual(seen["ua"], runpod_run.USER_AGENT)
        self.assertNotIn("urllib", seen["ua"].lower())


class HostDriverTests(unittest.TestCase):
    """The pod is made without a CUDA filter (RunPod refused every allowedCudaVersions form, 13 Dec 2026): the relay
    records the host's driver and refuses a run only on a driver older than CUDA 12."""

    def test_driver_older_than_cuda_12_is_refused_and_unknown_is_not(self):
        from eav import runpod_boot
        self.assertTrue(runpod_boot._driver_too_old({"cuda": "11.8"}))
        self.assertFalse(runpod_boot._driver_too_old({"cuda": "12.4"}))
        self.assertFalse(runpod_boot._driver_too_old({"cuda": "13.0"}))
        self.assertFalse(runpod_boot._driver_too_old({}))
        self.assertFalse(runpod_boot._driver_too_old({"cuda": "n/a"}))


if __name__ == "__main__":
    unittest.main()
