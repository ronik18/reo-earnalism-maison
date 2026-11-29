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
               "cpu_core": {"usd_per_hour": 0.047, "source": SOURCE_NOTE},
               "memory_gib_hour": {"usd_per_hour": 0.012, "source": "ESTIMATE (conservative) test"},
               "start_overhead": {"seconds": 600, "source": "ESTIMATE (conservative) test"}}
RATES_M = {**RATES, "modal_usd_per_hour": MODAL_RATES, "modal_month_cap_usd": 42.5, "modal_title_cap_usd": 6.0}


def est(secs, gpu=0.80):
    """The recorded Modal estimate: (container clock + start overhead) x (GPU + 4 cores + 48 GiB) x 1.25."""
    return (secs + 600) / 3600 * (gpu + 4 * 0.047 + 48 * 0.012) * 1.25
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
        self.down, self.submit_error, self.read_fails = False, {"error": "refused"}, False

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
                                             io.BytesIO(json.dumps(self.submit_error).encode()))
            resp = Resp(self.submit_code, json.dumps({"job_id": path.rsplit("/", 1)[1], "state": "queued",
                                                      "call_id": "fc-123"}).encode())
            if self.read_fails:
                resp.read = lambda n=-1: (_ for _ in ()).throw(TimeoutError("The read operation timed out"))
            return resp
        if req.get_method() == "GET" and re.fullmatch(r"/jobs/[a-z0-9-]+", path):
            state = self.states.pop(0) if len(self.states) > 1 else self.states[0]
            if "__http__" in state:
                raise urllib.error.HTTPError(req.full_url, state["__http__"], "x", {}, io.BytesIO(b"{}"))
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
        self.assertEqual({k: v["usd_per_hour"] for k, v in table.items() if k in ("L4", "A100-40GB", "A100-80GB",
                                                                                     "cpu_core")},
                         {"L4": 0.80, "A100-40GB": 2.10, "A100-80GB": 2.50, "cpu_core": 0.047})
        for k in ("L4", "A100-40GB", "A100-80GB", "cpu_core"):
            self.assertEqual(table[k]["source"], SOURCE_NOTE)
        for k in ("memory_gib_hour", "start_overhead"):   # I3: labelled conservative estimates
            self.assertIn("ESTIMATE", table[k]["source"])
            self.assertIn("conservative", table[k]["source"])
        got = modal_route.usd_rates(rates)
        self.assertEqual({k: got[k] for k in ("L4", "A100-40GB", "A100-80GB", "cpu_core")},
                         {"L4": 0.80, "A100-40GB": 2.10, "A100-80GB": 2.50, "cpu_core": 0.047})
        self.assertGreater(got["memory_gib_hour"], 0)
        self.assertGreaterEqual(got["start_overhead_s"], 300)
        self.assertGreaterEqual(modal_route.MARGIN, 1.25)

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
        self.assertAlmostEqual(modal_route.usd_forecast(build, RATES_M),
                               est(3600 + modal_route.SETUP_S, gpu=2.10), places=6)

    def test_usage_converts_to_dollars_and_cu(self):
        usage = {"gpu": "L4", "seconds": 1800.0, "cpu_cores": 4}
        self.assertAlmostEqual(modal_route.usd_of(usage, RATES_M), est(1800), places=6)
        self.assertIn("estimate", modal_route.USD_BASIS)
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
        self.ledger.mark_modal("a", "2026-11", 30.0, {"gpu": "L4"}, cap=100.0)
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 30.0)
        self.ledger.settle("a", 0.5, modal={"usd_estimate": 12.5})
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 12.5)
        self.assertEqual(self.ledger.modal_spent("2026-12"), 0.0)

    def test_mark_refuses_past_the_month_cap_and_is_idempotent(self):
        self.ledger.mark_modal("a", "2026-11", 90.0, {}, cap=100.0)
        self.ledger.mark_modal("a", "2026-11", 90.0, {}, cap=100.0)        # the same job again: not counted twice
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 90.0)
        with self.assertRaisesRegex(budget.BudgetExceeded, "US\\$100"):
            self.ledger.mark_modal("b", "2026-11", 10.01, {}, cap=100.0)
        self.ledger.unmark_modal("a")
        self.assertEqual(self.ledger.modal_spent("2026-11"), 0.0)


    def test_a_recorded_bill_above_the_estimates_is_what_the_cap_uses(self):
        self.ledger.mark_modal("a", "2026-11", 30.0, {}, cap=100.0)
        self.ledger.record_modal_bill("2026-11", 80.0, "test")
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 110.0)   # a is still open: its forecast counts
        with self.assertRaises(budget.BudgetExceeded):
            self.ledger.mark_modal("b", "2026-11", 25.0, {}, cap=100.0)
        self.ledger.record_modal_bill("2026-11", 10.0, "test")      # the latest bill, plus a still open
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 40.0)

    def at(self, when):
        return mock.patch.object(budget, "_utcnow", lambda: when)

    def test_the_cap_is_the_bill_plus_estimates_marked_or_settled_after_it(self):
        """N1/X1: a bill is a snapshot; open jobs count at their forecast and jobs settled after it at their estimate,
        on top of the bill, never max()ed away."""
        with self.at("2026-11-05T00:00:00+00:00"):
            self.ledger.mark_modal("a", "2026-11", 40.0, {}, cap=100.0)
        with self.at("2026-11-10T00:00:00+00:00"):
            self.ledger.record_modal_bill("2026-11", 40.0, "test")
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 80.0)    # bill + a, still open
        with self.at("2026-11-12T00:00:00+00:00"):
            self.ledger.mark_modal("b", "2026-11", 15.0, {}, cap=100.0)
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 95.0)    # 40 + a and b open, not max()
        with self.at("2026-11-13T00:00:00+00:00"):
            self.ledger.settle("a", 0.1, modal={"usd_estimate": 5.0})       # settled after the bill: its estimate
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 60.0)    # 40 + a's 5 + b's 15
        with self.at("2026-11-14T00:00:00+00:00"):
            self.ledger.record_modal_bill("2026-11", 50.0, "test")          # covers a (settled before it)
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 65.0)    # 50 + b, still open

    def test_a_job_marked_before_the_bill_and_still_open_counts_at_its_forecast(self):
        """X1: the bill is a snapshot of usage so far; a job still running at reconcile time costs more after it."""
        with self.at("2026-11-10T00:00:00+00:00"):
            self.ledger.mark_modal("a", "2026-11", 30.0, {}, cap=100.0)              # open, marked before the bill
        with self.at("2026-11-11T00:00:00+00:00"):
            self.ledger.record_modal_bill("2026-11", 50.0, "test")
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 80.0)    # bill + the open forecast
        with self.assertRaises(budget.BudgetExceeded):
            self.ledger.mark_modal("b", "2026-11", 25.0, {}, cap=100.0)
        with self.at("2026-11-12T00:00:00+00:00"):
            self.ledger.settle("a", 0.1, modal={"usd_estimate": 20.0})      # settled after the bill: its estimate
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 70.0)    # once, never forecast and estimate

    def test_without_a_bill_settled_estimates_and_open_forecasts_count_once_each(self):
        self.ledger.mark_modal("a", "2026-11", 30.0, {}, cap=100.0)
        self.ledger.mark_modal("b", "2026-11", 10.0, {}, cap=100.0)
        self.ledger.settle("a", 0.1, modal={"usd_estimate": 12.0})
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 22.0)

    def test_a_job_already_marked_still_checks_the_bills_file(self):
        """X3: a rerun after a crash between mark and submit never skips the bills check."""
        self.ledger.mark_modal("a", "2026-11", 1.0, {}, cap=100.0)
        self.ledger.bills_path.write_text("{broken", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "modal-bills"):
            self.ledger.mark_modal("a", "2026-11", 1.0, {}, cap=100.0)

    def test_an_unreadable_bills_file_raises_and_is_never_overwritten(self):
        """N2: a missing file is no bill; a file that exists but cannot be read stops the check."""
        self.assertIsNone(self.ledger.modal_bill("2026-11"))
        self.ledger.bills_path.write_text("{not json", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "modal-bills"):
            self.ledger.modal_spent("2026-11")
        with self.assertRaisesRegex(ValueError, "modal-bills"):
            self.ledger.mark_modal("a", "2026-11", 1.0, {}, cap=100.0)
        with self.assertRaisesRegex(ValueError, "modal-bills"):
            self.ledger.record_modal_bill("2026-11", 1.0, "test")
        self.assertEqual(self.ledger.bills_path.read_text(encoding="utf-8"), "{not json")
        self.ledger.bills_path.write_text('{"months": []}', encoding="utf-8")   # parses, but not the shape
        with self.assertRaisesRegex(ValueError, "modal-bills"):
            self.ledger.modal_spent("2026-11")

    def test_reserve_and_settle_take_the_same_ledger_lock_as_the_marks(self):
        taken = []
        real = budget.Ledger.locked

        def spy(led):
            taken.append(1)
            return real(led)
        with mock.patch.object(budget.Ledger, "locked", spy):
            self.ledger.reserve("t", "2026-11", 1.0, "c")
            self.ledger.settle("c", 0.5)
            self.ledger.mark_modal("a", "2026-11", 1.0, {}, cap=100.0)
        self.assertEqual(len(taken), 3)
        with self.ledger.locked():                    # re-entrant in one process: no self-deadlock
            self.ledger.reserve("t", "2026-11", 1.0, "d")

    def test_modal_route_entries_are_outside_the_colab_month_cap_but_inside_the_title_cap(self):
        """Controller ruling: Modal jobs count against the title CU cap, the US$ cap and cost-report, not the 100 CU
        Colab month cap."""
        led = budget.Ledger(self.ledger.path.with_name("l2.json"))
        led.reserve("a", "2026-11", 50.0, "a1")
        led.reserve("b", "2026-11", 50.0, "b1")
        led.reserve("c", "2026-11", 40.0, "c1", route="modal")          # the Colab month is full; Modal is not in it
        self.assertEqual(next(e for e in led._load() if e["job_id"] == "c1")["route"], "modal")
        self.assertAlmostEqual(led.spent(None, "2026-11", colab_only=True), 100.0)
        with self.assertRaisesRegex(budget.BudgetExceeded, "month cap"):
            led.reserve("d", "2026-11", 1.0, "d1")
        with self.assertRaisesRegex(budget.BudgetExceeded, "title cap"):
            led.reserve("c", "2026-11", 30.0, "c2", route="modal")      # 70 > 60: the title cap still holds
        led.mark_modal("c1", "2026-11", 1.0, {}, cap=100.0)
        led.settle("c1", 45.0, modal={"usd_estimate": 1.0})              # over its reservation, not a Colab month
        self.assertEqual(budget.cost_summary(led._load(), "c")["settled_total_cu"], 45.0)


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
        return run("modal-https-run", self.job_id, "--root", self.root, "--rates", self.rates,
                   "--poll-seconds", 0, *extra)

    # -------------------------------------------------------- build
    def test_job_via_modal_builds_as_now_and_names_modal_run_next(self):
        out = self.build()
        self.assertTrue((self.job_dir / "narration.ipynb").is_file())
        self.assertEqual(self.entry()["state"], "reserved")           # CU reserved at build, as on Colab
        self.assertIn("Modal forecast US$", out)
        self.assertIn(f"Next: python3 -m eav.cli modal-https-run {self.job_id} --root {self.root}", out)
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
        self.rates.write_text(json.dumps({**RATES, "modal_month_cap_usd": 42.5}), encoding="utf-8")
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
        self.assertAlmostEqual(entry["modal"]["usd_estimate"], est(1800), places=4)
        self.assertEqual(entry["modal"]["usd_basis"], modal_route.USD_BASIS)
        self.assertEqual(entry["route"], "modal")
        self.assertEqual(entry["modal"]["usage"]["gpu"], "L4")
        self.assertTrue(list((self.root / "narration" / self.job_id).glob("*.wav")))
        rec = Record.load(self.root)
        results = [e["result"] for e in rec.data["events"]]
        self.assertIn("modal_submitted", results)
        self.assertEqual(results[-1], "modal_collected")
        self.assertIn(f"US${est(1800):.2f}", out)
        self.assertIn("estimate", out)
        self.assertIn("Next:", out)
        self.assertEqual([p.name for p in self.root.iterdir() if p.name.startswith(".modal")], [])

    def test_modal_run_refuses_past_the_month_dollar_cap_before_any_request(self):
        self.build()
        self.edit_ledger(lambda es: es + [{"job_id": "other", "title": "x", "month": "2026-11", "units": 0,
                                           "state": "settled", "modal": {"month": modal_route.month_now(),
                                                                          "usd_estimate": 99.9}}])
        code, out = self.modal_run()
        self.assertEqual(code, 3, out)
        self.assertIn("US$42.50", out)
        self.assertIn("Next:", out)
        self.assertEqual(self.fake.calls, [])
        self.assertNotIn("modal", self.entry())

    def test_modal_run_refuses_without_cap_before_any_request(self):
        self.build()
        self.rates.write_text(json.dumps({k: v for k, v in RATES_M.items() if k != "modal_month_cap_usd"}),
                              encoding="utf-8")
        before = self.ledger_path().read_bytes()
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertIn("modal_month_cap_usd", out)
        self.assertEqual(self.fake.calls, [])
        self.assertEqual(self.ledger_path().read_bytes(), before)

    def test_job_via_modal_refuses_without_cap_before_anything_is_built(self):
        self.rates.write_text(json.dumps({k: v for k, v in RATES_M.items() if k != "modal_month_cap_usd"}),
                              encoding="utf-8")
        code, out = run("job", "narration", "--root", self.root, "--rates", self.rates,
                        "--job-id", self.job_id, "--via", "modal")
        self.assertEqual(code, 2, out)
        self.assertIn("modal_month_cap_usd", out)
        self.assertFalse(self.job_dir.exists())

    def test_modal_run_refuses_past_42_50(self):
        self.build()
        self.edit_ledger(lambda es: es + [{"job_id": "other", "title": "x", "month": "2026-11", "units": 0,
                                           "state": "reserved", "modal": {"month": modal_route.month_now(),
                                                                          "usd_forecast": 40.0}}])
        with mock.patch.object(modal_route, "usd_forecast", lambda b, r: 3.0):
            code, out = self.modal_run()
        self.assertEqual(code, 3, out)
        self.assertIn("US$42.50", out)
        self.assertEqual(self.fake.of("POST"), [])
        self.assertNotIn("modal", self.entry())

    def test_repo_rates_cap_is_42_5(self):
        rates = json.loads((REPO / "production" / "audiovisual" / "rates.json").read_text(encoding="utf-8"))
        self.assertEqual(rates["modal_month_cap_usd"], 42.5)
        self.assertIn("Starter", rates["modal_month_cap_usd_source"])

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
        self.assertIn(f"modal-https-run {self.job_id}", out)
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
        for status in (400, 413):
            self.fake.submit_code = status
            self.assertEqual(self.modal_run()[0], 2)
            self.assertNotIn("modal", self.entry())

    def test_explicit_spawn_failed_nothing_ran_releases_the_mark(self):
        self.build()
        self.fake.submit_code, self.fake.submit_error = 503, {"error": "spawn failed", "nothing_ran": True}
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertNotIn("modal", self.entry())

    def assert_unconfirmed(self, out):
        self.assertIn("usd_forecast", self.entry()["modal"])
        self.assertIn(f"modal-status {self.job_id}", out)
        rec = Record.load(self.root)
        [ev] = [e for e in rec.data["events"] if e["result"] == "modal_submitted"]
        self.assertFalse(ev["detail"]["confirmed"])

    def test_5xx_and_a_plain_503_are_lost_replies_that_keep_the_mark(self):
        """I2: a gateway 5xx can arrive after the GPU function was spawned: the forecast keeps counting."""
        self.build()
        self.fake.submit_code = 502
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assert_unconfirmed(out)
        self.assertIn("unconfirmed", out)

    def test_a_2xx_reply_that_is_not_json_is_an_unconfirmed_submit(self):
        self.build()
        real = self.fake.__call__

        def html(req, timeout=None):
            if req.get_method() == "POST":
                real(req, timeout)
                return Resp(200, b"<html>gateway</html>", "text/html")
            return real(req, timeout)
        mock.patch.object(modal_route, "_urlopen", html).start()
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assert_unconfirmed(out)

    def test_an_unreadable_bills_file_stops_submits(self):
        self.build()
        led = budget.Ledger(self.ledger_path())
        led.bills_path.write_text("garbage", encoding="utf-8")
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertIn("modal-bills", out)
        self.assertEqual(self.fake.calls, [])
        self.assertNotIn("modal", self.entry())
        code, out = run("modal-reconcile", "--root", self.root, "--usd", 5, "--month", modal_route.month_now())
        self.assertEqual(code, 2, out)
        self.assertEqual(led.bills_path.read_text(encoding="utf-8"), "garbage")

    def test_a_read_timeout_after_the_submit_is_a_lost_reply(self):
        self.build()
        self.fake.read_fails = True
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assert_unconfirmed(out)

    def test_unconfirmed_then_claimed_is_treated_as_submitted_and_never_resubmitted(self):
        self.build()
        self.fake.down = True
        self.assertEqual(self.modal_run()[0], 2)
        self.fake.down = False
        self.fake.states = [{"job_id": self.job_id, "state": "claimed"}, self.finished()]
        code, out = self.modal_run()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.fake.of("POST"), [self.fake.calls[0]])        # only the first, lost, POST
        self.assertEqual(self.entry()["state"], "settled")

    def test_unconfirmed_then_404_never_resubmits_blindly(self):
        self.build()
        self.fake.down = True
        self.assertEqual(self.modal_run()[0], 2)
        self.fake.down = False
        self.fake.states = [{"__http__": 404}]
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertIn("no record", out)
        self.assertIn("--resubmit", out)
        self.assertEqual(len(self.fake.of("POST")), 1)
        code, out = self.modal_run("--resubmit")                  # too soon after the lost submit: still refused
        self.assertEqual(code, 2, out)
        self.assertIn("wait", out)
        self.assertEqual(len(self.fake.of("POST")), 1)
        later = modal_route._now() + modal_route.UNCONFIRMED_WAIT_S + 1
        self.fake.states = [{"__http__": 404}, {"job_id": self.job_id, "state": "running"}]
        with mock.patch.object(modal_route, "_now", lambda: later):
            code, out = self.modal_run("--resubmit", "--wait-minutes", 0)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.fake.of("POST")), 2)
        self.assertEqual(self.entry()["modal"]["usd_forecast"], round(self.entry()["modal"]["usd_forecast"], 6))

    def test_two_modal_runs_never_overlap_on_one_job(self):
        import fcntl
        self.build()
        lock = self.job_dir / ".modal-run.lock"
        with open(lock, "a") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assertIn("another modal-https-run", out)
        self.assertEqual(self.fake.calls, [])
        self.assertNotIn("modal", self.entry())

    def test_modal_reconcile_records_the_bill_and_the_cap_uses_it(self):
        self.build()
        month = modal_route.month_now()
        code, out = run("modal-reconcile", "--root", self.root, "--usd", 99.9, "--month", month)
        self.assertEqual(code, 0, out)
        self.assertIn("US$99.90", out)
        self.assertIn("Next:", out)
        code, out = self.modal_run()
        self.assertEqual(code, 3, out)
        self.assertEqual(self.fake.calls, [])
        code, out = run("modal-reconcile", "--root", self.root, "--usd", 1, "--month", "2026-13")
        self.assertEqual(code, 2, out)

    def test_lost_connection_keeps_the_mark_and_points_to_status(self):
        self.build()
        self.fake.down = True
        code, out = self.modal_run()
        self.assertEqual(code, 2, out)
        self.assert_unconfirmed(out)

    def test_hard_stop_is_held_and_names_close_with_units_and_dollars(self):
        self.build()
        self.fake.states = [{"job_id": self.job_id, "state": "hard_stop",
                             "usage": {"gpu": "L4", "seconds": 3600.0, "cpu_cores": 4}}]
        code, out = self.modal_run()
        self.assertEqual(code, 4, out)
        self.assertIn(f"close {self.job_id}", out)
        self.assertIn("--units 5", out)
        self.assertIn(f"--usd {round(est(3600), 4):g}", out)
        self.assertEqual(self.fake.of("GET", "/outputs"), [])
        code, out = run("close", self.job_id, "--root", self.root, "--units", 5, "--reason", "hard stop")
        self.assertEqual(code, 2, out)
        self.assertIn("--usd", out)
        code, out = run("close", self.job_id, "--root", self.root, "--units", 5, "--usd", round(est(3600), 4),
                        "--reason", "hard stop")
        self.assertEqual(code, 0, out)
        self.assertAlmostEqual(self.entry()["modal"]["usd_estimate"], round(est(3600), 4))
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
        self.assertIn(f"US${est(900):.2f}", out)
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
        self.assertIn(f"modal-https-run {self.job_id}", out)


# ---------------------------------------------------------------- the Modal app's own logic (no Modal SDK)
def _nb(cells):
    return {"nbformat": 4, "nbformat_minor": 5, "metadata": {},
            "cells": [{"cell_type": "code", "source": c, "metadata": {}, "outputs": [], "execution_count": None}
                      for c in cells]}


class Claims:
    """modal.Dict put(skip_if_exists=True) as the app uses it: one atomic claim per key."""

    def __init__(self):
        self.d = {}

    def claim(self, key, value):
        if key in self.d:
            return False
        self.d[key] = value
        return True

    def get(self, key):
        return self.d.get(key)

    def release(self, key):
        self.d.pop(key, None)


class ModalAppTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.jobs = self.d / "jobs"
        self.jobs.mkdir()
        self.claims = Claims()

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
        code, body = modal_app.handle_submit("Bearer k", "j-1", self.submission(), self.jobs, "k", self.claims,
                                             lambda fn, jid: spawned.append((fn, jid)) or "fc-1")
        self.assertEqual(code, 202, body)
        self.assertEqual(spawned, [("L4", "j-1")])
        self.assertEqual(json.loads((self.jobs / "j-1" / "state.json").read_text())["state"], "queued")
        self.assertEqual(json.loads((self.jobs / "j-1" / "call.json").read_text()), {"call_id": "fc-1"})
        code, body = modal_app.handle_submit("Bearer k", "j-1", self.submission(), self.jobs, "k", self.claims,
                                             lambda fn, jid: spawned.append((fn, jid)) or "fc-2")
        self.assertEqual(code, 409, body)
        self.assertEqual(len(spawned), 1)

    def test_the_claim_is_atomic_even_before_the_job_folder_exists(self):
        """I1: two API containers each see no job folder on their own Volume view; only one wins the Dict claim."""
        self.claims.claim("j-1", {"by": "the other container"})
        spawned = []
        code, body = modal_app.handle_submit("Bearer k", "j-1", self.submission(), self.jobs, "k", self.claims,
                                             lambda fn, jid: spawned.append(fn) or "fc-9")
        self.assertEqual(code, 409, body)
        self.assertEqual(spawned, [])
        self.assertFalse((self.jobs / "j-1").exists())
        code, body = modal_app.handle_status("Bearer k", "j-1", self.jobs, "k", self.claims, None)
        self.assertEqual((code, body["state"]), (200, "claimed"))       # claimed, not 404: never resubmit

    def test_a_spawn_modal_definitely_rejected_says_nothing_ran_and_frees_the_id(self):
        def boom(fn, jid):
            raise modal_app.SpawnRejected("InvalidError")
        code, body = modal_app.handle_submit("Bearer k", "j-1", self.submission(), self.jobs, "k", self.claims, boom)
        self.assertEqual(code, 503)
        self.assertTrue(body["nothing_ran"])
        self.assertFalse((self.jobs / "j-1").exists())
        self.assertIsNone(self.claims.get("j-1"))

    def test_any_other_spawn_error_is_unconfirmed_and_keeps_the_claim(self):
        """R1: an exception after Modal may have accepted the call is not proof that nothing ran."""
        def boom(fn, jid):
            raise ConnectionError("reset after send")
        code, body = modal_app.handle_submit("Bearer k", "j-1", self.submission(), self.jobs, "k", self.claims, boom)
        self.assertEqual(code, 500)
        self.assertTrue(body["unconfirmed"])
        self.assertNotIn("nothing_ran", body)
        self.assertTrue((self.jobs / "j-1" / "state.json").is_file())
        self.assertIsNotNone(self.claims.get("j-1"))
        self.assertTrue((self.jobs / "j-1" / "spawn.json").is_file())         # X2: never written into state.json
        self.assertNotIn("spawn_unconfirmed", json.loads((self.jobs / "j-1" / "state.json").read_text()))
        code, st = modal_app.handle_status("Bearer k", "j-1", self.jobs, "k", self.claims, None)
        self.assertTrue(st["spawn_unconfirmed"])
        self.assertFalse(modal_route.nothing_ran(modal_route.ModalHTTPError(500, "x", body)))

    def test_submit_refuses_bad_auth_and_bad_submissions_before_storing(self):
        never = lambda fn, jid: self.fail("spawned")
        self.assertEqual(modal_app.handle_submit("Bearer x", "j-1", self.submission(), self.jobs, "k", self.claims, never)[0],
                         401)
        for over, path in (({"gpu_function": "H100"}, "j-1"), ({"inputs_sha256": "0" * 64}, "j-1"),
                           ({"watchdog_seconds": modal_app.FUNCTION_TIMEOUT_S}, "j-1"),
                           ({"kind": "reel_clips"}, "j-1"), ({}, "j-2")):
            code, body = modal_app.handle_submit("Bearer k", path, self.submission(**over), self.jobs, "k", self.claims, never)
            self.assertEqual(code, 400, (over, body))
        self.assertEqual(list(self.jobs.iterdir()), [])

    def test_status_and_outputs(self):
        self.assertEqual(modal_app.handle_status("Bearer k", "nope", self.jobs, "k", self.claims, None)[0], 404)
        d = self.jobs / "j-1"
        d.mkdir()
        (d / "state.json").write_text(json.dumps({"job_id": "j-1", "state": "running"}))
        (d / "call.json").write_text(json.dumps({"call_id": "fc-1"}))
        seen = []
        code, body = modal_app.handle_status("Bearer k", "j-1", self.jobs, "k", self.claims,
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
                'import os\nos.environ["PATH_TOKEN"] = "x"\n'
                'try:\n    userdata.get("PATH_TOKEN")\nexcept Exception as e:\n    ONLY_HF = type(e).__name__\n'
                '(OUT / "manifest.json").write_text(json.dumps({"status": "COMPLETE", "outputs": '
                '{"a.wav": hashlib.sha256(b"RIFF").hexdigest()}}))\n')
        nb = self.d / "job.ipynb"
        nb.write_text(json.dumps(_nb(["RUN = False", "JOB_ID = 'j-1'\nDRIVE_JOB_DIR = "
                                      "'/content/drive/MyDrive/earnalism-audiovisual/t/j-1'\n", cell])))
        out, g = modal_app.run_notebook(nb, inputs, on_unassign=lambda: None, drive_root=self.d / "drive")
        self.assertEqual(out, self.d / "drive" / "MyDrive" / "earnalism-audiovisual" / "t" / "j-1")
        self.assertEqual(g["MISSING"], "SecretNotFoundError")
        self.assertEqual(g["ONLY_HF"], "SecretNotFoundError")          # M1: the shim serves HF_TOKEN only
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
        code, _ = modal_app.handle_submit("Bearer k", "j-1", self.submission(), self.jobs, "k", self.claims,
                                          lambda fn, jid: spawned.append(fn) or "fc-1")
        self.assertEqual(code, 202)
        nb = self.jobs / "j-1" / "job.ipynb"
        cells = [c["source"] for c in json.loads(nb.read_text())["cells"]]
        cells.append('import hashlib, json, pathlib\nOUT = pathlib.Path(DRIVE_JOB_DIR)\n'
                     '(OUT / "a.wav").write_bytes(b"RIFF")\n(OUT / "manifest.json").write_text(json.dumps('
                     '{"status": "COMPLETE", "outputs": {"a.wav": hashlib.sha256(b"RIFF").hexdigest()}}))\n')
        nb.write_text(json.dumps(_nb(cells)))
        stops = []
        kw = dict(stop=stops.append, smi=lambda: ("NVIDIA L4", 22.5), drive_root=self.d / "drive",
                  claims=self.claims)
        with mock.patch.dict(os.environ, {"EAV_ENDPOINT_KEY": "must-not-reach-cells"}):
            modal_app.run_job("j-1", self.jobs, call_id="fc-1", **kw)
            self.assertNotIn("EAV_ENDPOINT_KEY", os.environ)            # M1: never visible to the notebook
        state = json.loads((self.jobs / "j-1" / "state.json").read_text())
        self.assertEqual(state["state"], "finished", state)
        self.assertEqual((state["usage"]["gpu"], state["usage"]["cpu_cores"]), ("L4", modal_app.CPU_CORES))
        self.assertEqual(state["manifest_status"], "COMPLETE")
        self.assertEqual(state["outputs_sha256"],
                         hashlib.sha256((self.jobs / "j-1" / "outputs.tar").read_bytes()).hexdigest())
        self.assertEqual(stops, [])
        (self.jobs / "j-1" / "state.json").write_text(json.dumps({**state, "state": "queued"}))
        modal_app.run_job("j-1", self.jobs, call_id="fc-2", **kw)   # a second call (duplicate spawn): no run, no write
        self.assertEqual(json.loads((self.jobs / "j-1" / "state.json").read_text())["state"], "queued")
        (self.jobs / "j-1" / "state.json").write_text(json.dumps({**state, "state": "running"}))
        modal_app.run_job("j-1", self.jobs, call_id="fc-1", **kw)   # the same call restarted after it started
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
        self.assertIn("refs/heads/main", text)                         # M4: only these two branches deploy
        self.assertIn("refs/heads/claude/great-gates-tpoz8n", text)
        self.assertRegex(text, r"pip install 'modal==\d+\.\d+\.\d+'")
        self.assertNotRegex(text, r"(?i)\b(ak|as)-[A-Za-z0-9]{10,}")     # no token literal

    def test_app_file_declares_gpu_fallback_secret_and_web_endpoint(self):
        text = (SKILL / "software" / "eav" / "modal_app.py").read_text(encoding="utf-8")
        for phrase in ('["A100-40GB", "L4"]', "modal.Secret.from_name(ENDPOINT_SECRET)",
                       "modal.Secret.from_name(HF_SECRET)", "@modal.asgi_app(", "retries=0",
                       "timeout=FUNCTION_TIMEOUT_S", "skip_if_exists=True", "memory=MEMORY_GIB * 1024"):
            self.assertIn(phrase, text, phrase)
        gpu = text.split("def _gpu_function", 1)[1].split("@_gpu_function", 1)[0]
        self.assertIn("secrets=[hf_secret]", gpu)                       # M1: no endpoint key in GPU containers
        self.assertNotIn("endpoint_secret", gpu)
        sub = text.split('@web.post("/jobs/{job_id}")', 1)[1].split("@web.get", 1)[0]
        self.assertLess(sub.index("authorized("), sub.index("request.body()"))   # M2: auth before the body
        self.assertIn("asyncio.to_thread", sub)                                    # M3: no blocking in the loop
        self.assertEqual(modal_app.MEMORY_GIB, modal_route.MEMORY_GIB)


class ModalDocsTests(unittest.TestCase):
    def test_modal_route_reference_says_what_the_code_does(self):
        text = " ".join((SKILL / "references" / "modal-route.md").read_text(encoding="utf-8").split())
        for phrase in ("--via modal", "modal-https-run", "modal-status", "US$42.50", "MODAL_TOKEN_ID",
                       "MODAL_TOKEN_SECRET", "*.modal.run", "workflow_dispatch", "EAV_MODAL_URL", "EAV_MODAL_KEY",
                       "secure credential form", "modal_usd_per_hour", "A100-40GB", "L4", "close", "--usd",
                       "-r1 means a fix", "HTTP/1.1", "gRPC", "inputs.zip", "outputs.tar", "manifest",
                       "modal-reconcile", "estimate (container clock + overhead + margin)", "1.25",
                       "earnalism-av-endpoint", "earnalism-av-hf", "--resubmit", "claimed"):
            self.assertIn(phrase, text, phrase)
        self.assertNotIn("Every guard cell runs unchanged: the re-run check", text)   # M5
        self.assertNotIn("Modal's usage in US$", text)
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("Modal's usage in US$", skill)
        self.assertIn("modal-reconcile", skill)
        self.assertIn("references/modal-route.md", skill)
        self.assertIn("modal-https-run", skill)
        runbook = (SKILL / "references" / "new-title-runbook.md").read_text(encoding="utf-8")
        self.assertIn("modal-https-run", runbook)
        self.assertIn("--via modal", runbook)


if __name__ == "__main__":
    unittest.main()


class ModalActionMessage(unittest.TestCase):
    def test_unsubmitted_next_line_names_the_job_not_a_placeholder(self):
        from types import SimpleNamespace
        from unittest import mock
        from eav import cli
        rec = SimpleNamespace(root="/r")
        with mock.patch.object(cli, "_exchange_events", return_value=[]):
            text = cli._modal_action(rec, {"job_id": "stills-x"})
        self.assertIn("supersede stills-x", text)
        self.assertNotIn("{jid}", text)
        self.assertNotIn("{PROG}", text)
