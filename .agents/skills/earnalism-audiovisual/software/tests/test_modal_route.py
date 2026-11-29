"""Modal route (owner approval 29 Nov 2026, US$100/month cap): build with --via modal, submit, poll and import.

No network and no Modal SDK: the client's urllib opener is replaced by a fake Modal endpoint, and the Modal app's
pure handlers (auth, submission, notebook runner, status, outputs) run against a temporary jobs folder. No key
appears here: the client sends whatever $EAV_MODAL_KEY holds (a placeholder; the egress proxy injects the real one).
"""
import hashlib
import io
import json
import os
import re
import tarfile
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest import mock

from eav import budget, modal_app, modal_route
from eav.record import Record
from tests.test_cli import RATES, SOURCE, run

REPO = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
SKILL = REPO / "skills" / "earnalism-audiovisual"
SOURCE_NOTE = "modal.com/pricing per third-party summaries Nov 2026; confirm on modal.com"
MODAL_RATES = {"L4": {"usd_per_hour": 0.80, "source": SOURCE_NOTE},
               "A100-40GB": {"usd_per_hour": 2.10, "source": SOURCE_NOTE},
               "A100-80GB": {"usd_per_hour": 2.50, "source": SOURCE_NOTE},
               "cpu_core": {"usd_per_hour": 0.047, "source": SOURCE_NOTE}}
RATES_M = {**RATES, "modal_usd_per_hour": MODAL_RATES}
URL = "https://example-ws--earnalism-av-api.modal.run"


# ---------------------------------------------------------------- fake HTTP
class Resp:
    def __init__(self, status, body=b"", ctype="application/json"):
        self.status, self._body, self._at = status, body, 0
        self.headers = {"Content-Type": ctype}

    def read(self, n=-1):
        chunk = self._body[self._at:] if n is None or n < 0 else self._body[self._at:self._at + n]
        self._at += len(chunk)
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeModal:
    """The Modal app as the client sees it: POST /jobs/<id>, GET /jobs/<id>, GET /jobs/<id>/outputs."""

    def __init__(self):
        self.calls, self.submit_code, self.states, self.tar = [], 202, [], b""
        self.down = False

    def __call__(self, req, timeout=None):
        headers = {k.lower(): v for k, v in req.header_items()}
        self.calls.append({"method": req.get_method(), "url": req.full_url, "headers": headers,
                           "body": req.data})
        if self.down:
            raise urllib.error.URLError("connection reset")
        path = req.full_url[len(URL):]
        if req.get_method() == "POST" and re.fullmatch(r"/jobs/[a-z0-9-]+", path):
            if self.submit_code >= 400:
                raise urllib.error.HTTPError(req.full_url, self.submit_code, "refused", {},
                                             io.BytesIO(b'{"error": "refused"}'))
            return Resp(self.submit_code, json.dumps({"job_id": path.rsplit("/", 1)[1], "state": "queued",
                                                      "call_id": "fc-123"}).encode())
        if req.get_method() == "GET" and re.fullmatch(r"/jobs/[a-z0-9-]+", path):
            state = self.states.pop(0) if len(self.states) > 1 else self.states[0]
            return Resp(200, json.dumps(state).encode())
        if req.get_method() == "GET" and path.endswith("/outputs"):
            return Resp(200, self.tar, "application/x-tar")
        raise AssertionError(f"unexpected request {req.get_method()} {req.full_url}")

    def of(self, method, suffix=""):
        return [c for c in self.calls if c["method"] == method and c["url"].endswith(suffix)]


# ---------------------------------------------------------------- pure client helpers
class ModalRatesAndForecastTests(unittest.TestCase):
    def test_production_rates_carry_the_modal_table(self):
        rates = json.loads((REPO / "production" / "audiovisual" / "rates.json").read_text(encoding="utf-8"))
        table = rates["modal_usd_per_hour"]
        self.assertEqual({k: v["usd_per_hour"] for k, v in table.items()},
                         {"L4": 0.80, "A100-40GB": 2.10, "A100-80GB": 2.50, "cpu_core": 0.047})
        for v in table.values():
            self.assertEqual(v["source"], SOURCE_NOTE)
        self.assertEqual(modal_route.usd_rates(rates), {"L4": 0.80, "A100-40GB": 2.10, "A100-80GB": 2.50,
                                                         "cpu_core": 0.047})

    def test_missing_or_bad_modal_rates_are_refused(self):
        with self.assertRaisesRegex(modal_route.ModalError, "modal_usd_per_hour"):
            modal_route.usd_rates(RATES)
        bad = {**RATES, "modal_usd_per_hour": {**MODAL_RATES, "L4": {"usd_per_hour": -1, "source": "x"}}}
        with self.assertRaisesRegex(modal_route.ModalError, "L4"):
            modal_route.usd_rates(bad)

    def test_gpu_follows_the_build_manifest_with_the_l4_fallback(self):
        g = modal_route.gpu_choice
        self.assertEqual(g({"min_vram_gib": 0, "gpu": {"preferred": "l4", "fallback": None}}),
                         {"preferred": "L4", "fallback": None, "function": "L4"})
        self.assertEqual(g({"min_vram_gib": 30, "gpu": {"preferred": "a100", "fallback": "l4"}}),
                         {"preferred": "A100-40GB", "fallback": "L4", "function": "A100-40GB+L4"})
        self.assertEqual(g({"min_vram_gib": 70, "gpu": {"preferred": "a100", "fallback": None}}),
                         {"preferred": "A100-80GB", "fallback": None, "function": "A100-80GB"})
        self.assertEqual(g({"min_vram_gib": 70, "gpu": {"preferred": "a100", "fallback": "l4"}})["function"],
                         "A100-80GB+L4")
        with self.assertRaisesRegex(modal_route.ModalError, "GPU"):
            g({"min_vram_gib": 0, "gpu": {"preferred": "cpu", "fallback": None}})

    def test_dollar_forecast_is_the_watchdog_at_the_dearest_gpu_plus_cpu(self):
        build = {"deadline_seconds": 1800, "min_vram_gib": 30,
                 "gpu": {"preferred": "a100", "fallback": "l4", "l4_settings": {"deadline_seconds": 3600}}}
        self.assertEqual(modal_route.watchdog_seconds(build), 3600 + modal_route.SETUP_S)
        hours = (3600 + modal_route.SETUP_S) / 3600
        self.assertAlmostEqual(modal_route.usd_forecast(build, RATES_M),
                               hours * (2.10 + modal_route.CPU_CORES * 0.047), places=6)

    def test_usage_converts_to_dollars_and_cu(self):
        usage = {"gpu": "L4", "seconds": 1800.0, "cpu_cores": 4}
        self.assertAlmostEqual(modal_route.usd_of(usage, RATES_M), 0.5 * (0.80 + 4 * 0.047), places=6)
        self.assertAlmostEqual(modal_route.units_of(usage, "narration", RATES_M), 0.5 * 5.0, places=6)
        with self.assertRaisesRegex(modal_route.ModalError, "H100"):
            modal_route.usd_of({"gpu": "H100", "seconds": 1, "cpu_cores": 4}, RATES_M)

    def test_endpoint_must_be_https_on_modal_run(self):
        self.assertEqual(modal_route.endpoint(URL + "/"), URL)
        for bad in ("http://x--earnalism-av-api.modal.run", "https://evil.example.com",
                    "https://user:pw@x.modal.run", URL + "/jobs", "https://modal.run.evil.com", ""):
            with self.assertRaises(modal_route.ModalError, msg=bad):
                modal_route.endpoint(bad)

    def test_requests_carry_one_bearer_header_and_nothing_else_secret(self):
        fake = FakeModal()
        fake.states = [{"job_id": "j", "state": "running"}]
        with mock.patch.object(modal_route, "_urlopen", fake):
            modal_route.status(URL, "placeholder", "j")
        [call] = fake.calls
        self.assertEqual(call["headers"]["authorization"], "Bearer placeholder")
        self.assertEqual([k for k in call["headers"] if "auth" in k or "key" in k or "token" in k],
                         ["authorization"])
        self.assertEqual(call["url"], URL + "/jobs/j")


class LedgerModalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ledger = budget.Ledger(Path(tmp.name) / "ledger.json")
        self.ledger.reserve("t", "2026-11", 1.0, "a")
        self.ledger.reserve("t", "2026-11", 1.0, "b")

    def test_month_spend_counts_settled_dollars_and_open_forecasts(self):
        self.ledger.mark_modal("a", "2026-11", 30.0, {"gpu": "L4"})
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 30.0)
        self.ledger.settle("a", 0.5, modal={"usd": 12.5})
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 12.5)
        self.assertEqual(self.ledger.modal_spent("2026-12"), 0.0)

    def test_mark_refuses_past_the_month_cap_and_is_idempotent(self):
        self.ledger.mark_modal("a", "2026-11", 90.0, {})
        self.ledger.mark_modal("a", "2026-11", 90.0, {})          # the same job again: not counted twice
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 90.0)
        with self.assertRaisesRegex(budget.BudgetExceeded, "US\\$100"):
            self.ledger.mark_modal("b", "2026-11", 10.01, {})
        self.ledger.unmark_modal("a")
        self.assertEqual(self.ledger.modal_spent("2026-11"), 0.0)


# ---------------------------------------------------------------- CLI
class ModalCliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.root = self.d / "titles" / "selfish-giant"
        src = self.d / "selfish-giant.json"
        src.write_text(json.dumps(SOURCE), encoding="utf-8")
        self.rates = self.d / "rates.json"
        self.rates.write_text(json.dumps(RATES_M), encoding="utf-8")
        self.assertEqual(run("init", src, "--root", self.root)[0], 0)
        self.assertEqual(run("plan", "--root", self.root)[0], 0)
        self.job_id = "narration-m1"
        self.job_dir = self.root / "jobs" / self.job_id
        env = mock.patch.dict(os.environ, {"EAV_MODAL_KEY": "placeholder", "EAV_MODAL_URL": URL})
        env.start()
        self.addCleanup(env.stop)
        self.fake = FakeModal()
        patch = mock.patch.object(modal_route, "_urlopen", self.fake)
        patch.start()
        self.addCleanup(patch.stop)
        mock.patch.object(modal_route, "_sleep", lambda s: None).start()
        self.addCleanup(mock.patch.stopall)

    def build(self, *extra):
        code, out = run("job", "narration", "--root", self.root, "--rates", self.rates,
                        "--job-id", self.job_id, "--via", "modal", *extra)
        self.assertEqual(code, 0, out)
        return out

    def ledger_path(self):
        return (self.root / Record.load(self.root).data["ledger"]).resolve()

    def entry(self):
        return next(e for e in json.loads(self.ledger_path().read_text()) if e["job_id"] == self.job_id)

    def edit_ledger(self, change):
        p = self.ledger_path()
        p.write_text(json.dumps(change(json.loads(p.read_text()))), encoding="utf-8")

    def outputs_tar(self, status="COMPLETE", tamper=False):
        with zipfile.ZipFile(self.job_dir / "inputs.zip") as z:
            units = json.loads(z.read("job.json"))["units"]
        files, outputs = {}, {}
        for u in units:
            data = b"RIFF" + u["unit_key"].encode()
            files[f"{u['unit_key']}.wav"] = data
            outputs[f"{u['unit_key']}.wav"] = hashlib.sha256(data).hexdigest()
        if tamper:
            files[next(iter(files))] = b"tampered"
        files["manifest.json"] = json.dumps({
            "schema": "earnalism.audiovisual-outputs.v1", "job_id": self.job_id, "title": "selfish-giant",
            "kind": "narration",
            "input_zip_sha256": hashlib.sha256((self.job_dir / "inputs.zip").read_bytes()).hexdigest(),
            "model": {"repo": "ai4bharat/indic-parler-tts", "revision": "x"}, "status": status,
            "gpu": {"name": "NVIDIA L4", "vram_gib": None, "settings": "preferred"},
            "packages": {"parler_tts": "0.2.2"}, "outputs": outputs}).encode()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as t:
            for name in ["manifest.json"] + sorted(n for n in files if n != "manifest.json"):
                info = tarfile.TarInfo(name)
                info.size = len(files[name])
                t.addfile(info, io.BytesIO(files[name]))
        return buf.getvalue()

    def finished(self, seconds=1800.0, **kw):
        self.fake.tar = self.outputs_tar(**kw)
        return {"job_id": self.job_id, "state": "finished", "manifest_status": kw.get("status", "COMPLETE"),
                "usage": {"gpu": "L4", "seconds": seconds, "cpu_cores": modal_route.CPU_CORES},
                "outputs_sha256": hashlib.sha256(self.fake.tar).hexdigest(), "outputs_bytes": len(self.fake.tar)}

    def modal_run(self, *extra):
        return run("modal-run", self.job_id, "--root", self.root, "--rates", self.rates,
                   "--poll-seconds", 0, *extra)

    # -------------------------------------------------------- build
    def test_job_via_modal_builds_as_now_and_names_modal_run_next(self):
        out = self.build()
        self.assertTrue((self.job_dir / "narration.ipynb").is_file())
        self.assertEqual(self.entry()["state"], "reserved")           # CU reserved at build, as on Colab
        self.assertIn("Modal forecast US$", out)
        self.assertIn(f"Next: python3 -m eav.cli modal-run {self.job_id} --root {self.root}", out)
        rec = Record.load(self.root)
        target = [e for e in rec.data["events"] if e["result"] == "job_target"][-1]
        self.assertEqual(target["detail"]["via"], "modal")
        self.assertEqual(self.fake.calls, [])                          # building never calls Modal

    def test_job_via_modal_refuses_kinds_without_a_modal_route(self):
        code, out = run("job", "sfx", "--root", self.root, "--rates", self.rates, "--via", "modal",
                        "--spec", self.d / "none.json")
        self.assertEqual(code, 2, out)
        self.assertIn("no Modal route", out)
        self.assertIn("Next:", out)
        self.assertFalse((self.root / "jobs").exists() and any((self.root / "jobs").iterdir()))

    def test_job_via_modal_needs_the_modal_rate_table(self):
        self.rates.write_text(json.dumps(RATES), encoding="utf-8")
        code, out = run("job", "narration", "--root", self.root, "--rates", self.rates,
                        "--job-id", self.job_id, "--via", "modal")
        self.assertEqual(code, 2, out)
        self.assertIn("modal_usd_per_hour", out)
        self.assertFalse(self.job_dir.exists())

    # -------------------------------------------------------- run
    def test_modal_run_submits_polls_imports_and_settles_with_dollars(self):
        self.build()
        self.fake.states = [{"job_id": self.job_id, "state": "queued"},
                            {"job_id": self.job_id, "state": "running"}, self.finished()]
        code, out = self.modal_run()
        self.assertEqual(code, 0, out)
        [submit] = self.fake.of("POST")
        self.assertEqual(submit["url"], f"{URL}/jobs/{self.job_id}")
        self.assertEqual(submit["headers"]["authorization"], "Bearer placeholder")
        self.assertEqual(submit["headers"]["content-type"], "application/x-tar")
        with tarfile.open(fileobj=io.BytesIO(submit["body"])) as t:
            names = sorted(t.getnames())
            doc = json.loads(t.extractfile("submit.json").read())
            self.assertEqual(t.extractfile("inputs.zip").read(), (self.job_dir / "inputs.zip").read_bytes())
            self.assertEqual(t.extractfile("job.ipynb").read(), (self.job_dir / "narration.ipynb").read_bytes())
        self.assertEqual(names, ["inputs.zip", "job.ipynb", "submit.json"])
        self.assertEqual(doc["gpu_function"], "L4")
        self.assertEqual(doc["job_id"], self.job_id)
        self.assertEqual(len(self.fake.of("GET", "/outputs")), 1)
        entry = self.entry()
        self.assertEqual(entry["state"], "settled")
        self.assertAlmostEqual(entry["units"], 0.5 * 5.0, places=4)              # CU at the L4 rate
        self.assertAlmostEqual(entry["modal"]["usd"], 0.5 * (0.80 + 4 * 0.047), places=4)
        self.assertEqual(entry["modal"]["usage"]["gpu"], "L4")
        self.assertTrue(list((self.root / "narration" / self.job_id).glob("*.wav")))
        rec = Record.load(self.root)
        results = [e["result"] for e in rec.data["events"]]
        self.assertIn("modal_submitted", results)
        self.assertEqual(results[-1], "modal_collected")
        self.assertIn("US$0.49", out)
        self.assertIn("Next:", out)
        self.assertEqual([p.name for p in self.root.iterdir() if p.name.startswith(".modal")], [])

    def test_modal_run_refuses_past_the_month_dollar_cap_before_any_request(self):
        self.build()
        self.edit_ledger(lambda es: es + [{"job_id": "other", "title": "x", "month": "2026-11", "units": 0,
                                           "state": "settled", "modal": {"month": modal_route.month_now(),
                                                                          "usd": 99.9}}])
        code, out = self.modal_run()
        self.assertEqual(code, 3, out)
        self.assertIn("US$100", out)
        self.assertIn("Next:", out)
        self.assertEqual(self.fake.calls, [])
        self.assertNotIn("modal", self.entry())

    def test_modal_run_refuses_a_finished_job_before_any_request(self):
        self.build()
        self.edit_ledger(lambda es: [{**e, "state": "settled", "units": 0.7} if e["job_id"] == self.job_id else e
                                     for e in es])
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertIn(f"job {self.job_id} is already done", out)
        self.assertIn(f"--job-id {self.job_id}-r1", out)
        self.assertEqual(self.fake.calls, [])

    def test_modal_run_needs_the_open_reservation(self):
        self.build()
        self.edit_ledger(lambda es: [e for e in es if e["job_id"] != self.job_id])
        code, out = self.modal_run()
        self.assertEqual(code, 4, out)
        self.assertIn(f"job {self.job_id} has no reservation", out)
        self.assertEqual(self.fake.calls, [])

    def test_a_fix_id_without_its_first_attempt_is_refused_at_build(self):
        code, out = run("job", "narration", "--root", self.root, "--rates", self.rates,
                        "--job-id", "narration-m9-r1", "--via", "modal")
        self.assertEqual(code, 2, out)
        self.assertIn("-r1 means a fix", out)

    def test_rerun_polls_again_and_never_resubmits(self):
        self.build()
        self.fake.states = [{"job_id": self.job_id, "state": "running"}]
        code, out = self.modal_run("--wait-minutes", 0)
        self.assertEqual(code, 0, out)
        self.assertIn("still running", out)
        self.assertIn(f"modal-run {self.job_id}", out)
        self.assertEqual(self.entry()["state"], "reserved")
        self.assertIn("usd_forecast", self.entry()["modal"])
        self.fake.states = [self.finished()]
        code, out = self.modal_run()
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.fake.of("POST")), 1)
        self.assertEqual(self.entry()["state"], "settled")

    def test_server_conflict_means_already_submitted_and_is_not_run_twice(self):
        self.build()
        self.fake.submit_code = 409
        self.fake.states = [self.finished()]
        code, out = self.modal_run()
        self.assertEqual(code, 0, out)
        self.assertIn("already has", out)
        self.assertEqual(self.entry()["state"], "settled")

    def test_refused_submit_releases_the_dollar_mark(self):
        self.build()
        self.fake.submit_code = 401
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertIn("HTTP 401", out)
        self.assertNotIn("modal", self.entry())
        self.assertNotIn("modal_submitted", (self.root / "record.json").read_text())

    def test_lost_connection_keeps_the_mark_and_points_to_status(self):
        self.build()
        self.fake.down = True
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertIn("usd_forecast", self.entry()["modal"])
        self.assertIn(f"modal-status {self.job_id}", out)

    def test_hard_stop_is_held_and_names_close_with_units_and_dollars(self):
        self.build()
        self.fake.states = [{"job_id": self.job_id, "state": "hard_stop",
                             "usage": {"gpu": "L4", "seconds": 3600.0, "cpu_cores": 4}}]
        code, out = self.modal_run()
        self.assertEqual(code, 4, out)
        self.assertIn(f"close {self.job_id}", out)
        self.assertIn("--units 5", out)
        self.assertIn("--usd 0.988", out)
        self.assertEqual(self.fake.of("GET", "/outputs"), [])
        code, out = run("close", self.job_id, "--root", self.root, "--units", 5, "--reason", "hard stop")
        self.assertEqual(code, 2, out)
        self.assertIn("--usd", out)
        code, out = run("close", self.job_id, "--root", self.root, "--units", 5, "--usd", 0.988,
                        "--reason", "hard stop")
        self.assertEqual(code, 0, out)
        self.assertAlmostEqual(self.entry()["modal"]["usd"], 0.988)
        self.assertEqual(self.entry()["state"], "settled")

    def test_tampered_outputs_are_held_and_the_reservation_stays_open(self):
        self.build()
        self.fake.states = [self.finished(tamper=True)]
        code, out = self.modal_run()
        self.assertEqual(code, 4, out)
        self.assertIn("Import held", out)
        self.assertEqual(self.entry()["state"], "reserved")
        self.assertFalse((self.root / "narration" / self.job_id).exists())
        self.assertEqual([p.name for p in self.root.iterdir() if p.name.startswith(".modal")], [])

    def test_outputs_that_differ_from_the_reported_sha_are_held(self):
        self.build()
        state = self.finished()
        state["outputs_sha256"] = "0" * 64
        self.fake.states = [state]
        code, out = self.modal_run()
        self.assertEqual(code, 4, out)
        self.assertIn("sha256", out)
        self.assertEqual(self.entry()["state"], "reserved")

    def test_supersede_and_exchange_refuse_a_submitted_modal_job(self):
        self.build()
        self.fake.states = [{"job_id": self.job_id, "state": "running"}]
        self.assertEqual(self.modal_run("--wait-minutes", 0)[0], 0)
        code, out = run("supersede", self.job_id, "--root", self.root, "--reason", "x")
        self.assertEqual(code, 2, out)
        self.assertIn("submitted to Modal", out)
        with mock.patch.dict(os.environ, {"CLOUDFLARE_API_TOKEN": "placeholder"}):
            code, out = run("exchange-stage", self.job_id, "--root", self.root,
                            "--account", "0123456789abcdef0123456789abcdef", "--bucket", "maison-private")
        self.assertEqual(code, 2, out)
        self.assertIn("submitted to Modal", out)

    def test_modal_run_refuses_a_job_on_the_colab_exchange(self):
        self.build()
        rec = Record.load(self.root)
        rec.event("job", "exchange_uploaded", {"job_id": self.job_id, "key": "k", "sha256": "s", "bytes": 1})
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertIn("Colab exchange", out)
        self.assertEqual(self.fake.calls, [])

    def test_modal_status_reports_state_dollars_and_next(self):
        self.build()
        self.fake.states = [{"job_id": self.job_id, "state": "running",
                             "usage": {"gpu": "L4", "seconds": 900.0, "cpu_cores": 4}}]
        self.assertEqual(self.modal_run("--wait-minutes", 0)[0], 0)
        code, out = run("modal-status", self.job_id, "--root", self.root, "--rates", self.rates)
        self.assertEqual(code, 0, out)
        self.assertIn("running", out)
        self.assertIn("L4", out)
        self.assertIn("US$0.25", out)
        self.assertIn("Next:", out)
        self.assertEqual(self.fake.of("POST")[0]["url"], f"{URL}/jobs/{self.job_id}")

    def test_modal_run_needs_the_endpoint_and_key_variables(self):
        self.build()
        with mock.patch.dict(os.environ, {"EAV_MODAL_URL": ""}):
            code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertIn("EAV_MODAL_URL", out)
        with mock.patch.dict(os.environ, {"EAV_MODAL_KEY": ""}):
            code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertIn("EAV_MODAL_KEY", out)
        self.assertEqual(self.fake.calls, [])

    def test_status_next_action_names_modal_run(self):
        self.build()
        code, out = run("status", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn(f"modal-run {self.job_id}", out)


# ---------------------------------------------------------------- the Modal app's own logic (no Modal SDK)
def _nb(cells):
    return {"nbformat": 4, "nbformat_minor": 5, "metadata": {},
            "cells": [{"cell_type": "code", "source": c, "metadata": {}, "outputs": [], "execution_count": None}
                      for c in cells]}


class ModalAppTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.jobs = self.d / "jobs"
        self.jobs.mkdir()

    def test_client_and_app_agree_on_constants(self):
        self.assertEqual(modal_app.CPU_CORES, modal_route.CPU_CORES)
        self.assertEqual(set(modal_app.GPU_FUNCTIONS), set(modal_route.GPU_FUNCTIONS))
        self.assertEqual(modal_app.KINDS, modal_route.KINDS)
        self.assertEqual(modal_app.SUBMIT_SCHEMA, modal_route.SUBMIT_SCHEMA)
        self.assertGreaterEqual(modal_app.FUNCTION_TIMEOUT_S, modal_route.FUNCTION_TIMEOUT_S)
        self.assertEqual(modal_app.MAX_SUBMIT_BYTES, modal_route.MAX_SUBMIT_BYTES)

    def test_auth_is_a_constant_time_bearer_check_against_the_secret(self):
        self.assertTrue(modal_app.authorized("Bearer s3", "s3"))
        for header in (None, "", "Bearer", "Bearer s4", "Basic s3", "s3"):
            self.assertFalse(modal_app.authorized(header, "s3"), header)
        self.assertFalse(modal_app.authorized("Bearer ", ""))      # an unset secret never authorizes

    def submission(self, job_id="j-1", **over):
        inputs = io.BytesIO()
        with zipfile.ZipFile(inputs, "w") as z:
            z.writestr("job.json", json.dumps({"job_id": job_id}))
        inputs = inputs.getvalue()
        nb = json.dumps(_nb(["RUN = False", f"JOB_ID = {job_id!r}\nDRIVE_JOB_DIR = "
                             f"'/content/drive/MyDrive/earnalism-audiovisual/t/{job_id}'\n"])).encode()
        doc = {"schema": modal_app.SUBMIT_SCHEMA, "job_id": job_id, "title": "t", "kind": "narration",
               "gpu_function": "L4", "watchdog_seconds": 1200,
               "inputs_sha256": hashlib.sha256(inputs).hexdigest(),
               "notebook_sha256": hashlib.sha256(nb).hexdigest(), **over}
        files = {"submit.json": json.dumps(doc).encode(), "inputs.zip": inputs, "job.ipynb": nb}
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as t:
            for name, data in files.items():
                info = tarfile.TarInfo(name)
                info.size = len(data)
                t.addfile(info, io.BytesIO(data))
        return buf.getvalue()

    def test_submit_stores_the_job_spawns_the_chosen_gpu_and_refuses_a_second_time(self):
        spawned = []
        code, body = modal_app.handle_submit("Bearer k", "j-1", self.submission(), self.jobs, "k",
                                             lambda fn, jid: spawned.append((fn, jid)) or "fc-1")
        self.assertEqual(code, 202, body)
        self.assertEqual(spawned, [("L4", "j-1")])
        self.assertEqual(json.loads((self.jobs / "j-1" / "state.json").read_text())["state"], "queued")
        self.assertEqual(json.loads((self.jobs / "j-1" / "call.json").read_text()), {"call_id": "fc-1"})
        code, body = modal_app.handle_submit("Bearer k", "j-1", self.submission(), self.jobs, "k",
                                             lambda fn, jid: spawned.append((fn, jid)) or "fc-2")
        self.assertEqual(code, 409, body)
        self.assertEqual(len(spawned), 1)

    def test_submit_refuses_bad_auth_and_bad_submissions_before_storing(self):
        never = lambda fn, jid: self.fail("spawned")
        self.assertEqual(modal_app.handle_submit("Bearer x", "j-1", self.submission(), self.jobs, "k", never)[0],
                         401)
        for over, path in (({"gpu_function": "H100"}, "j-1"), ({"inputs_sha256": "0" * 64}, "j-1"),
                           ({"watchdog_seconds": modal_app.FUNCTION_TIMEOUT_S}, "j-1"),
                           ({"kind": "reel_clips"}, "j-1"), ({}, "j-2")):
            code, body = modal_app.handle_submit("Bearer k", path, self.submission(**over), self.jobs, "k", never)
            self.assertEqual(code, 400, (over, body))
        self.assertEqual(list(self.jobs.iterdir()), [])

    def test_status_and_outputs(self):
        self.assertEqual(modal_app.handle_status("Bearer k", "nope", self.jobs, "k", None)[0], 404)
        d = self.jobs / "j-1"
        d.mkdir()
        (d / "state.json").write_text(json.dumps({"job_id": "j-1", "state": "running"}))
        (d / "call.json").write_text(json.dumps({"call_id": "fc-1"}))
        seen = []
        code, body = modal_app.handle_status("Bearer k", "j-1", self.jobs, "k",
                                             lambda cid: seen.append(cid) or "error: OOM")
        self.assertEqual((code, body["state"], seen), (200, "failed", ["fc-1"]))
        self.assertIn("OOM", body["error"])
        self.assertEqual(modal_app.handle_outputs("Bearer k", "j-1", self.jobs, "k")[0], 409)
        (d / "outputs.tar").write_bytes(b"tar")
        (d / "state.json").write_text(json.dumps({"job_id": "j-1", "state": "finished"}))
        self.assertEqual(modal_app.handle_outputs("Bearer k", "j-1", self.jobs, "k"), (200, d / "outputs.tar"))
        self.assertEqual(modal_app.handle_outputs("Bearer x", "j-1", self.jobs, "k")[0], 401)

    def test_runner_executes_the_notebook_cells_with_run_true_and_tars_the_outputs(self):
        inputs = self.d / "inputs.zip"
        inputs.write_bytes(b"zip")
        cell = ('from google.colab import drive, userdata, runtime\n'
                'drive.mount("/content/drive")\n'
                'import hashlib, json, pathlib\n'
                'assert RUN is True\n'
                'OUT = pathlib.Path(DRIVE_JOB_DIR)\n'
                'assert (OUT / "inputs.zip").read_bytes() == b"zip"\n'
                '(OUT / "a.wav").write_bytes(b"RIFF")\n'
                'try:\n    userdata.get("NOPE_TOKEN")\nexcept Exception as e:\n    MISSING = type(e).__name__\n'
                '(OUT / "manifest.json").write_text(json.dumps({"status": "COMPLETE", "outputs": '
                '{"a.wav": hashlib.sha256(b"RIFF").hexdigest()}}))\n')
        nb = self.d / "job.ipynb"
        nb.write_text(json.dumps(_nb(["RUN = False", "JOB_ID = 'j-1'\nDRIVE_JOB_DIR = "
                                      "'/content/drive/MyDrive/earnalism-audiovisual/t/j-1'\n", cell])))
        out, g = modal_app.run_notebook(nb, inputs, on_unassign=lambda: None, drive_root=self.d / "drive")
        self.assertEqual(out, self.d / "drive" / "MyDrive" / "earnalism-audiovisual" / "t" / "j-1")
        self.assertEqual(g["MISSING"], "SecretNotFoundError")
        sha, size, names, status = modal_app.outputs_tar(out, self.d / "outputs.tar")
        self.assertEqual((names, status), (["manifest.json", "a.wav"], "COMPLETE"))
        self.assertEqual(sha, hashlib.sha256((self.d / "outputs.tar").read_bytes()).hexdigest())
        self.assertNotIn("google.colab", __import__("sys").modules)  # the shim is removed afterwards

    def test_runner_unassign_calls_the_hard_stop_hook(self):
        hit = []
        nb = self.d / "job.ipynb"
        nb.write_text(json.dumps(_nb(["RUN = False", "DRIVE_JOB_DIR = "
                                      "'/content/drive/MyDrive/earnalism-audiovisual/t/j-1'\n",
                                      "from google.colab import runtime\nruntime.unassign()\n"])))
        (self.d / "inputs.zip").write_bytes(b"z")
        modal_app.run_notebook(nb, self.d / "inputs.zip", on_unassign=lambda: hit.append(1),
                               drive_root=self.d / "drive")
        self.assertEqual(hit, [1])

    def test_runner_refuses_a_notebook_that_is_not_a_built_job(self):
        nb = self.d / "job.ipynb"
        nb.write_text(json.dumps(_nb(["RUN = True", "DRIVE_JOB_DIR = '/tmp/x'"])))
        (self.d / "inputs.zip").write_bytes(b"z")
        with self.assertRaisesRegex(ValueError, "RUN = False"):
            modal_app.run_notebook(nb, self.d / "inputs.zip", on_unassign=None, drive_root=self.d / "drive")

    def test_real_built_notebook_runs_its_own_cells_without_an_exchange(self):
        """The built Colab notebook is the code Modal runs: first code cell RUN = False, the config sets
        DRIVE_JOB_DIR under the Drive root, and the manifest cell uploads only when exchange.json exists."""
        root = self.d / "titles" / "selfish-giant"
        src = self.d / "selfish-giant.json"
        src.write_text(json.dumps(SOURCE), encoding="utf-8")
        rates = self.d / "rates.json"
        rates.write_text(json.dumps(RATES_M), encoding="utf-8")
        self.assertEqual(run("init", src, "--root", root)[0], 0)
        self.assertEqual(run("plan", "--root", root)[0], 0)
        self.assertEqual(run("job", "narration", "--root", root, "--rates", rates, "--job-id", "n-1",
                             "--via", "modal")[0], 0)
        cells = modal_app.code_cells(json.loads((root / "jobs" / "n-1" / "narration.ipynb").read_text()))
        self.assertEqual(cells[0].strip(), "RUN = False")
        self.assertIn("DRIVE_JOB_DIR = '/content/drive/MyDrive/earnalism-audiovisual/selfish-giant/n-1'", cells[1])
        self.assertIn('if globals().get("EXCHANGE") is not None:', cells[-1])

    def test_run_job_runs_once_records_usage_and_never_reruns_after_a_restart(self):
        spawned = []
        code, _ = modal_app.handle_submit("Bearer k", "j-1", self.submission(), self.jobs, "k",
                                          lambda fn, jid: spawned.append(fn) or "fc-1")
        self.assertEqual(code, 202)
        nb = self.jobs / "j-1" / "job.ipynb"
        cells = [c["source"] for c in json.loads(nb.read_text())["cells"]]
        cells.append('import hashlib, json, pathlib\nOUT = pathlib.Path(DRIVE_JOB_DIR)\n'
                     '(OUT / "a.wav").write_bytes(b"RIFF")\n(OUT / "manifest.json").write_text(json.dumps('
                     '{"status": "COMPLETE", "outputs": {"a.wav": hashlib.sha256(b"RIFF").hexdigest()}}))\n')
        nb.write_text(json.dumps(_nb(cells)))
        stops = []
        modal_app.run_job("j-1", self.jobs, stop=stops.append, smi=lambda: ("NVIDIA L4", 22.5),
                          drive_root=self.d / "drive")
        state = json.loads((self.jobs / "j-1" / "state.json").read_text())
        self.assertEqual(state["state"], "finished", state)
        self.assertEqual((state["usage"]["gpu"], state["usage"]["cpu_cores"]), ("L4", modal_app.CPU_CORES))
        self.assertEqual(state["manifest_status"], "COMPLETE")
        self.assertEqual(state["outputs_sha256"],
                         hashlib.sha256((self.jobs / "j-1" / "outputs.tar").read_bytes()).hexdigest())
        self.assertEqual(stops, [])
        modal_app.run_job("j-1", self.jobs, stop=stops.append, smi=lambda: ("NVIDIA L4", 22.5),
                          drive_root=self.d / "drive")        # a second input for a finished job does nothing
        self.assertEqual(json.loads((self.jobs / "j-1" / "state.json").read_text())["state"], "finished")
        (self.jobs / "j-1" / "state.json").write_text(json.dumps({**state, "state": "running"}))
        modal_app.run_job("j-1", self.jobs, stop=stops.append, smi=lambda: ("NVIDIA L4", 22.5),
                          drive_root=self.d / "drive")        # a restart after the job started
        self.assertEqual(json.loads((self.jobs / "j-1" / "state.json").read_text())["state"], "restarted")

    def test_gpu_name_maps_to_the_rate_table(self):
        self.assertEqual(modal_app.gpu_name("NVIDIA L4", 22.5), "L4")
        self.assertEqual(modal_app.gpu_name("NVIDIA A100-SXM4-40GB", 39.4), "A100-40GB")
        self.assertEqual(modal_app.gpu_name("NVIDIA A100-SXM4-80GB", 79.2), "A100-80GB")
        self.assertEqual(modal_app.gpu_name("NVIDIA H100", 80), "H100")


class DeployWorkflowTests(unittest.TestCase):
    def test_manual_deploy_with_the_two_repo_secrets(self):
        text = (REPO / ".github" / "workflows" / "modal-deploy.yml").read_text(encoding="utf-8")
        on = text.split("on:", 1)[1].split("permissions:", 1)[0]
        self.assertIn("workflow_dispatch", on)
        for event in ("push", "pull_request", "schedule"):
            self.assertNotIn(event, on)
        self.assertIn("${{ secrets.MODAL_TOKEN_ID }}", text)
        self.assertIn("${{ secrets.MODAL_TOKEN_SECRET }}", text)
        self.assertIn("modal deploy skills/earnalism-audiovisual/software/eav/modal_app.py", text)
        self.assertNotRegex(text, r"(?i)\b(ak|as)-[A-Za-z0-9]{10,}")     # no token literal

    def test_app_file_declares_gpu_fallback_secret_and_web_endpoint(self):
        text = (SKILL / "software" / "eav" / "modal_app.py").read_text(encoding="utf-8")
        for phrase in ('["A100-40GB", "L4"]', "modal.Secret.from_name(SECRET_NAME)", "@modal.asgi_app(",
                       "retries=0", "timeout=FUNCTION_TIMEOUT_S"):
            self.assertIn(phrase, text, phrase)


class ModalDocsTests(unittest.TestCase):
    def test_modal_route_reference_says_what_the_code_does(self):
        text = " ".join((SKILL / "references" / "modal-route.md").read_text(encoding="utf-8").split())
        for phrase in ("--via modal", "modal-run", "modal-status", "US$100", "MODAL_TOKEN_ID",
                       "MODAL_TOKEN_SECRET", "*.modal.run", "workflow_dispatch", "EAV_MODAL_URL", "EAV_MODAL_KEY",
                       "secure credential form", "modal_usd_per_hour", "A100-40GB", "L4", "close", "--usd",
                       "-r1 means a fix", "HTTP/1.1", "gRPC", "inputs.zip", "outputs.tar", "manifest"):
            self.assertIn(phrase, text, phrase)
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/modal-route.md", skill)
        self.assertIn("modal-run", skill)
        runbook = (SKILL / "references" / "new-title-runbook.md").read_text(encoding="utf-8")
        self.assertIn("modal-run", runbook)
        self.assertIn("--via modal", runbook)


if __name__ == "__main__":
    unittest.main()
