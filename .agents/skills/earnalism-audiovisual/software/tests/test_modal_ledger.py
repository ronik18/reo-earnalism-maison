"""Guard tests kept from the retired HTTPS route's suite (tests/test_modal_route.py, deleted 29 Nov 2026), adapted to
the one workflow route: the Modal rate table and the build-manifest GPU and forecast logic (now modal_run), and the
shared ledger's Modal bill, mark and lock rules (budget). Legacy ledger entries an HTTPS submit could have left
("modal" on the entry) are still read and counted, so their budget rules stay tested."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from eav import budget, cli, modal_requests, modal_run
from eav.record import Record
from tests.test_cli import RATES
from tests import test_modal_requests as _requests
from tests.test_modal_run import run

REPO = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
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
        got = modal_run.usd_rates(rates)
        self.assertEqual({k: got[k] for k in ("L4", "A100-40GB", "A100-80GB", "cpu_core")},
                         {"L4": 0.80, "A100-40GB": 2.10, "A100-80GB": 2.50, "cpu_core": 0.047})
        self.assertGreater(got["memory_gib_hour"], 0)
        self.assertGreaterEqual(got["start_overhead_s"], 300)
        self.assertGreaterEqual(modal_run.MARGIN, 1.25)

    def test_missing_or_bad_modal_rates_are_refused(self):
        with self.assertRaisesRegex(ValueError, "modal_usd_per_hour"):
            modal_run.usd_rates(RATES)
        bad = {**RATES, "modal_usd_per_hour": {**MODAL_RATES, "L4": {"usd_per_hour": -1, "source": "x"}}}
        with self.assertRaisesRegex(ValueError, "L4"):
            modal_run.usd_rates(bad)

    def test_gpu_follows_the_build_manifest_with_the_l4_fallback(self):
        g = modal_run.gpu_choice
        self.assertEqual(g({"min_vram_gib": 0, "gpu": {"preferred": "l4", "fallback": None}}),
                         {"preferred": "L4", "fallback": None, "function": "L4"})
        self.assertEqual(g({"min_vram_gib": 30, "gpu": {"preferred": "a100", "fallback": "l4"}}),
                         {"preferred": "A100-40GB", "fallback": "L4", "function": "A100-40GB+L4"})
        self.assertEqual(g({"min_vram_gib": 70, "gpu": {"preferred": "a100", "fallback": None}}),
                         {"preferred": "A100-80GB", "fallback": None, "function": "A100-80GB"})
        self.assertEqual(g({"min_vram_gib": 70, "gpu": {"preferred": "a100", "fallback": "l4"}})["function"],
                         "A100-80GB+L4")
        with self.assertRaisesRegex(ValueError, "GPU"):
            g({"min_vram_gib": 0, "gpu": {"preferred": "cpu", "fallback": None}})

    def test_dollar_forecast_is_the_watchdog_at_the_dearest_gpu_plus_cpu(self):
        build = {"deadline_seconds": 1800, "min_vram_gib": 30,
                 "gpu": {"preferred": "a100", "fallback": "l4", "l4_settings": {"deadline_seconds": 3600}}}
        self.assertEqual(modal_run.watchdog_seconds(build), 3600 + modal_run.SETUP_S)
        self.assertAlmostEqual(modal_run.usd_forecast(build, RATES_M),
                               est(3600 + modal_run.SETUP_S, gpu=2.10), places=6)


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

    @mock.patch.object(budget, "MONTH_CAP", 100.0)   # the routing rule, checked at the old 100 CU month cap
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


class WorkflowRouteGuardTests(unittest.TestCase):
    """The HTTPS route's CLI guard tests, on the workflow route (modal-request / modal-run --request)."""
    MONTH = _requests.ModalRequestTests.MONTH
    TITLES = _requests.ModalRequestTests.TITLES
    setUp = _requests.ModalRequestTests.setUp
    ledger_bytes, request, req = (_requests.ModalRequestTests.ledger_bytes, _requests.ModalRequestTests.request,
                                  _requests.ModalRequestTests.req)

    def test_a_request_needs_the_open_reservation(self):
        raw = [e for e in json.loads(self.ledger_bytes()) if e.get("job_id") != self.job_id]
        self.ledger._write(raw)
        code, out = self.request()
        self.assertNotEqual(code, 0, out)
        self.assertIn("no reservation", out)
        self.assertFalse(self.req_path.exists())

    def test_a_fix_id_without_its_first_attempt_is_refused_at_build(self):
        code, out = run("job", "narration", "--root", self.root, "--rates", self.d / "rates.json",
                        "--job-id", "narration-m9-r1")
        self.assertEqual(code, 2, out)
        self.assertIn("-r1 means a fix", out)

    def test_modal_reconcile_records_the_bill_and_the_cap_uses_it(self):
        code, out = run("modal-reconcile", "--root", self.root, "--usd", 29.9, "--month", self.MONTH)
        self.assertEqual(code, 0, out)
        self.assertIn("US$29.90", out)
        self.assertIn("of US$30.00", out)   # the cap of the rates.json beside the ledger (fixture: 30)
        code, out = self.request()
        self.assertEqual(code, 3, out)       # 29.90 billed + the worst case > 30
        self.assertFalse(self.req_path.exists())
        code, out = run("modal-reconcile", "--root", self.root, "--usd", 1, "--month", "2026-13")
        self.assertEqual(code, 2, out)

    def test_supersede_and_exchange_refuse_a_job_with_a_modal_request(self):
        self.assertEqual(self.request()[0], 0)
        code, out = run("supersede", self.job_id, "--root", self.root, "--reason", "x")
        self.assertEqual(code, 2, out)
        self.assertIn("Modal", out)
        with mock.patch.dict(os.environ, {"CLOUDFLARE_API_TOKEN": "placeholder"}):
            code, out = run("exchange-stage", self.job_id, "--root", self.root,
                            "--account", "0123456789abcdef0123456789abcdef", "--bucket", "maison-private")
        self.assertEqual(code, 2, out)
        self.assertIn("Modal", out)
        self.assertIn("could run it twice", out)

    def test_a_job_on_the_colab_exchange_is_never_requested(self):
        Record.load(self.root).event("job", "exchange_uploaded", {"job_id": self.job_id, "key": "k",
                                                                   "sha256": "s", "bytes": 1})
        code, out = self.request()
        self.assertEqual(code, 2, out)
        self.assertIn("Colab exchange", out)
        self.assertFalse(self.req_path.exists())

    def test_status_next_action_names_the_workflow_route(self):
        self.assertEqual(self.request()[0], 0)
        code, out = run("status", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn(f"modal-fetch {self.job_id}", out)
        self.assertNotIn("modal-https-run", out)


if __name__ == "__main__":
    unittest.main()
