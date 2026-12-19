import contextlib
import io
import json
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from eav import budget, cli
from eav.budget import (USD_PER_CU, BudgetExceeded, Ledger,
                        cost_summary, title_cap, fit_reel_job, forecast, forecast_seconds)

# the Modal caps come from rates.json (modal_caps); these tests pass the figures explicitly
MODAL_MONTH_CAP_USD, MODAL_TITLE_CAP_USD = 30.0, 6.0
CAPS = {"month": MODAL_MONTH_CAP_USD, "title": MODAL_TITLE_CAP_USD}

# scene 14 entries copied from the live ledger; the forecast_units of the later jobs were added by hand (the live
# entries written before reserve kept a forecast have none)
FIXTURE = Path(__file__).parent / "fixtures" / "ledger-f01s014.json"

RATES = {"reel": {"s_per_step": 1.0, "units_per_hour": 10.0}}


def job(**kw):
    base = {"kind": "reel", "steps": 10, "items": 10, "takes": 2,
            "decode_s": 0, "export_s": 0}
    base.update(kw)
    return base


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ledger = Ledger(Path(self.tmp.name) / "ledger.json")

    def test_forecast_includes_15_percent_margin(self):
        j = job(steps=100, items=1, takes=1, decode_s=30, export_s=20)
        # (100 + 30 + 20) * 1.15 = 172.5 s -> /3600 * 10
        self.assertAlmostEqual(forecast(j, RATES), 172.5 / 3600 * 10)

    def test_title_cap_60(self):
        with self.assertRaises(BudgetExceeded):
            self.ledger.reserve("a", "2026-11", 61, "j1")
        self.ledger.reserve("a", "2026-11", 60, "j2")

    def _caps(self, content):
        (Path(self.tmp.name) / "title-caps.json").write_text(
            content if isinstance(content, str) else json.dumps(content), encoding="utf-8")

    def test_title_cap_override_allows_up_to_100(self):
        self._caps({"bicharak": 100})
        self.assertEqual(title_cap(self.ledger.path, "bicharak"), 100.0)
        self.ledger.reserve("bicharak", "2026-11", 95, "j1")
        with self.assertRaises(BudgetExceeded):
            self.ledger.reserve("bicharak", "2026-12", 101, "j2")

    def test_title_cap_default_60_without_file(self):
        self.assertEqual(title_cap(self.ledger.path, "bicharak"), 60.0)
        with self.assertRaises(BudgetExceeded):
            self.ledger.reserve("bicharak", "2026-11", 61, "j1")

    def test_scratch_ledger_reads_the_real_caps_above_it(self):
        """G11: a scratch or test ledger inside a title's tree takes the real title-caps.json above it, never 60."""
        self._caps({"bicharak": 100})
        scratch = Ledger(Path(self.tmp.name) / "bicharak" / "pilot" / "v5" / "allowance-ledger.json")
        self.assertEqual(title_cap(scratch.path, "bicharak"), 100.0)
        scratch.reserve("bicharak", "2026-11", 95, "j1")
        pinned = Path(self.tmp.name) / "owner" / "title-caps.json"
        pinned.parent.mkdir()
        pinned.write_text(json.dumps({"bicharak": 80}), encoding="utf-8")
        self.assertEqual(title_cap(scratch.path, "bicharak", pinned), 80.0)   # a pinned file wins
        with self.assertRaises(ValueError):                                     # a pinned file is never assumed
            title_cap(scratch.path, "bicharak", Path(self.tmp.name) / "gone.json")

    def test_title_caps_file_rejects_non_numbers(self):
        for bad in ({"bicharak": "100"}, {"bicharak": True}, {"bicharak": -1}):
            self._caps(bad)
            with self.assertRaises(ValueError):
                title_cap(self.ledger.path, "bicharak")
        self._caps({"bicharak": "100"})
        with self.assertRaises(ValueError):
            self.ledger.reserve("bicharak", "2026-11", 1, "j1")

    def test_title_cap_is_lifetime_across_months(self):
        """R11: 60 CU per title over its whole life; the month cap is lifted (owner, 14 Dec 2026)."""
        self.ledger.reserve("A", "2026-10", 40, "j1")
        with self.assertRaises(BudgetExceeded):
            self.ledger.reserve("A", "2026-11", 25, "j2")
        self.assertEqual(self.ledger.spent("A", None), 40)
        self.ledger.reserve("B", "2026-11", 25, "j3")  # another title is unaffected

    def test_month_cap_is_lifted_but_still_enforced_at_its_ceiling(self):
        """Owner, 14 Dec 2026: "Remove all per month cap on the resource usage." Two titles may now pass the old
        100 CU month cap together; the check itself stays, at the code ceiling MONTH_CAP."""
        self.assertEqual(budget.MONTH_CAP, 100000.0)
        self.ledger.reserve("A", "2026-11", 55, "j1")
        self.ledger.reserve("B", "2026-11", 50, "j2")
        self.assertEqual(self.ledger.spent(None, "2026-11"), 105)
        with mock.patch.object(budget, "MONTH_CAP", 120.0):
            with self.assertRaises(BudgetExceeded):
                self.ledger.reserve("C", "2026-11", 20, "j3")

    def test_previous_month_not_counted(self):
        self.ledger.reserve("A", "2026-10", 55, "j1")
        self.ledger.reserve("B", "2026-10", 35, "j2")
        self.ledger.reserve("C", "2026-11", 60, "j3")
        self.ledger.reserve("D", "2026-11", 40, "j4")
        self.assertEqual(self.ledger.spent(None, "2026-11"), 100)

    def test_two_reservations_cannot_jointly_exceed(self):
        self.ledger.reserve("A", "2026-11", 40, "j1")
        with self.assertRaises(BudgetExceeded):
            self.ledger.reserve("A", "2026-11", 25, "j2")
        # persisted: a fresh Ledger sees the first reservation
        again = Ledger(self.ledger.path)
        with self.assertRaises(BudgetExceeded):
            again.reserve("A", "2026-11", 25, "j3")
        self.ledger.settle("j1", 10)
        self.assertEqual(self.ledger.spent("A", "2026-11"), 10)
        with self.assertRaises(ValueError):
            self.ledger.reserve("A", "2026-11", 1, "j1")

    def test_fit_cuts_takes_before_shots(self):
        j = job(takes=3, items=10)
        one_take = forecast(job(takes=1, items=10), RATES)
        out = fit_reel_job(j, RATES, one_take + 0.01)
        self.assertEqual((out["takes"], out["items"]), (1, 10))
        self.assertEqual(j["takes"], 3)
        tight = forecast(job(takes=1, items=9), RATES)
        out = fit_reel_job(j, RATES, tight + 0.001)
        self.assertEqual((out["takes"], out["items"]), (1, 9))

    def test_fit_cuts_shots_down_to_one_then_none(self):
        one = forecast(job(takes=1, items=1), RATES)
        out = fit_reel_job(job(), RATES, one + 1e-9)
        self.assertEqual((out["takes"], out["items"]), (1, 1))
        self.assertIsNone(fit_reel_job(job(), RATES, one - 1e-9))

    def test_reel_clips_forecast_uses_measured_seconds_per_clip(self):
        """R20: Wan clips are forecast at the measured end-to-end seconds per finished clip."""
        rates = {"reel_clips": {"clip_s": 500.0, "units_per_hour": 1.94}}
        j = {"kind": "reel_clips", "steps": 24, "items": 5, "takes": 1}
        self.assertAlmostEqual(forecast_seconds(j, rates), 5 * 500 * 1.15)
        self.assertAlmostEqual(forecast(j, rates), 5 * 500 * 1.15 / 3600 * 1.94)
        # the Wan contract's minimum allocation is 600 s, so a tiny batch reserves at least that
        self.assertAlmostEqual(forecast_seconds({**j, "items": 1}, rates), 600)

    def test_reserve_rejects_nan_inf_negative(self):
        for bad in (float("nan"), float("inf"), -1, -0.5, "5", True):
            with self.assertRaises(ValueError):
                self.ledger.reserve("a", "2026-11", bad, "jx")
        self.assertEqual(self.ledger.spent(None, "2026-11"), 0)

    def test_settle_rejects_nan_inf_negative(self):
        self.ledger.reserve("a", "2026-11", 10, "j1")
        for bad in (float("nan"), float("inf"), -1, "5"):
            with self.assertRaises(ValueError):
                self.ledger.settle("j1", bad)
        self.assertEqual(self.ledger.spent("a", "2026-11"), 10)

    def test_settle_twice_rejected(self):
        self.ledger.reserve("a", "2026-11", 10, "j1")
        self.ledger.settle("j1", 4)
        with self.assertRaises(ValueError):
            self.ledger.settle("j1", 9)
        self.assertEqual(self.ledger.spent("a", "2026-11"), 4)


class EditionRootsTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.ledger = Ledger(self.d / "allowance-ledger.json")
        self.ledger.reserve("giant", "2026-12", 1.0, "j1", edition_id="e-1", root="old")

    def _rule(self, roots):
        (self.d / "edition-roots.json").write_text(json.dumps({"schema": "eav.edition-roots/1", "editions": {
            "e-1": {"roots": roots, "ruled_by": "owner", "ruled_on": "2026-12-14", "ruling": "r"}}}))

    def test_reserve_refuses_an_unruled_second_root(self):
        with self.assertRaises(ValueError):
            self.ledger.reserve("giant", "2026-12", 1.0, "j2", edition_id="e-1", root="new")

    def test_reserve_allows_a_ruled_sibling_root_within_the_shared_cap(self):
        self._rule(["old", "new"])
        self.ledger.reserve("giant-ref", "2026-12", 1.0, "j2", edition_id="e-1", root="new")
        self.assertEqual(self.ledger.spent("giant-ref", None, "e-1"), 2.0)
        with self.assertRaises(BudgetExceeded):   # the lifetime cap is the edition's, not restarted
            self.ledger.reserve("giant-ref", "2026-12", budget.title_cap(self.ledger.path, "giant-ref"),
                                "j3", edition_id="e-1", root="new")

    def test_a_ruling_does_not_admit_a_third_root(self):
        self._rule(["old", "new"])
        with self.assertRaises(ValueError):
            self.ledger.reserve("giant", "2026-12", 1.0, "j2", edition_id="e-1", root="third")

    def test_allowed_roots_refuses_a_malformed_file(self):
        (self.d / "edition-roots.json").write_text(json.dumps({"editions": {"e-1": {"roots": "old"}}}))
        with self.assertRaises(ValueError):
            budget.allowed_roots(self.ledger.path, "e-1")


class ModalSpendTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "ledger.json"
        self.ledger = Ledger(self.path)

    def test_old_ledger_without_modal_spend_loads(self):
        self.path.write_text(json.dumps([{"job_id": "j", "title": "t", "month": "2026-11",
                                          "units": 3.0, "state": "reserved"}]))
        self.assertEqual(self.ledger.modal_month_usd("2026-11"), 0.0)
        self.assertEqual(self.ledger.spent(None, "2026-11"), 3.0)
        self.ledger.check_modal_month("2026-11", MODAL_MONTH_CAP_USD, cap=MODAL_MONTH_CAP_USD)  # exactly the cap is fine

    def test_rows_append_per_month_and_do_not_disturb_reservations(self):
        self.ledger.reserve("t", "2026-11", 5, "j1")
        self.ledger.record_modal_spend("2026-11", "j1", 0.25, 10.0, "failed", "a")
        self.ledger.record_modal_spend("2026-11", "j1", 0.50, 20.0, "ok", "b")
        self.ledger.record_modal_spend("2026-12", "j2", 1.0, 30.0, "hard_stopped", "c")
        self.ledger.settle("j1", 0.5)  # a Modal job: its Colab portion (0.5 CU) plus its USD
        self.ledger.reserve("t", "2026-12", 1, "j2")
        self.assertEqual(self.ledger.modal_month_usd("2026-11"), 0.75)
        self.assertEqual(self.ledger.modal_job_usd("j1"), (0.75, 2))
        self.assertEqual(self.ledger.modal_units("j1"), 7.5)
        self.assertIsNone(self.ledger.modal_units("nope"))
        self.assertEqual(self.ledger.spent("t", None), 1.5)  # Modal spend is not Colab CU
        j1 = next(e for e in json.loads(self.path.read_text()) if e.get("job_id") == "j1")
        self.assertEqual((j1["state"], j1["units"], j1["usd"], j1["cu_equivalent"],
                          j1["runner"], j1["reserved_units"]),
                         ("settled", 0.5, 0.75, 7.5, "modal", 5))
        self.assertEqual(self.ledger.modal_title_usd("t"), 1.75)
        with self.assertRaises(ValueError):
            self.ledger.record_modal_spend("2026-11", "j1", 1, 1, "weird", "d")

    @mock.patch.object(budget, "MONTH_CAP", 100.0)   # the release arithmetic, checked at the old 100 CU month cap
    def test_move_to_modal_releases_the_cu_reservation_once(self):
        self.ledger.reserve("t", "2026-11", 40, "j1")
        self.ledger.reserve("u", "2026-11", 60, "j2")
        with self.assertRaises(BudgetExceeded):
            self.ledger.reserve("v", "2026-11", 1, "j3")  # 100 CU month full
        self.assertEqual(self.ledger.move_to_modal("j1", "at", 4), 36)  # 4 CU already used in Colab
        self.assertEqual(self.ledger.move_to_modal("j1", "later", 4), 0.0)  # idempotent (resume)
        with self.assertRaises(ValueError):
            self.ledger.move_to_modal("j1", "later", 3)  # never lowered
        self.assertEqual(self.ledger.spent(None, "2026-11"), 64)
        self.assertEqual(self.ledger.spent("t", None), 4)
        with self.assertRaises(BudgetExceeded):
            self.ledger.reserve("v", "2026-11", 37, "j3")
        self.ledger.reserve("v", "2026-11", 36, "j3")  # only the released 36 CU are Colab's again
        j1 = next(e for e in json.loads(self.path.read_text()) if e.get("job_id") == "j1")
        self.assertEqual((j1["runner"], j1["units"], j1["colab_units"], j1["reserved_units"],
                          j1["state"], j1["moved_to_modal_at"]), ("modal", 4, 4, 40, "reserved", "at"))
        self.assertEqual(self.ledger.move_to_modal("j1", "again", 4.5), 0.0)  # Colab ran again
        self.assertEqual(self.ledger.spent("t", None), 4.5)
        self.assertEqual(self.ledger.colab_units_before_modal("j1"), 4.5)
        self.assertTrue(self.ledger.is_modal_job("j1"))
        self.assertFalse(self.ledger.is_modal_job("j2"))
        self.ledger.settle("j2", 3)
        with self.assertRaises(ValueError):
            self.ledger.move_to_modal("j2", "at", 0)  # settled: never moves
        with self.assertRaises(KeyError):
            self.ledger.move_to_modal("nope", "at", 0)
        with self.assertRaises(ValueError):
            self.ledger.move_to_modal("j3", "at", -1)

    def test_title_cap_6_usd_boundary_and_month_cap(self):
        self.assertEqual(MODAL_TITLE_CAP_USD, 6.0)
        self.ledger.reserve("t", "2026-10", 1, "j1")
        self.ledger.reserve("t", "2026-11", 1, "j2")
        self.ledger.reserve("big", "2026-11", 1, "k1")
        self.ledger.record_modal_spend("2026-10", "j1", 3.00, 1.0, "ok", "a")  # lifetime: all months
        self.ledger.record_modal_spend("2026-11", "j2", 2.50, 1.0, "pending", "b")  # pending counts
        self.ledger.record_modal_spend("2026-11", "k1", 20.0, 1.0, "ok", "c")  # another title
        self.assertEqual(self.ledger.modal_title_usd("t"), 5.50)
        with self.assertRaises(BudgetExceeded) as cm:
            self.ledger.check_modal("2026-11", "t", 0.60, caps=CAPS)
        for word in ("title cap", "5.50", "0.60", "0.50"):
            self.assertIn(word, str(cm.exception))
        self.ledger.check_modal("2026-11", "t", 0.50, caps=CAPS)  # exactly the cap is fine
        self.ledger.check_modal("2026-11", "other", 0.60, caps=CAPS)
        with self.assertRaises(BudgetExceeded) as cm:  # month: 22.50 + 8 > 30 though title room
            self.ledger.check_modal("2026-11", "fresh", 8.0, caps=CAPS)
        self.assertIn("month cap", str(cm.exception))

    def test_title_cap_keyed_by_edition(self):
        self.ledger.reserve("slug-a", "2026-11", 1, "j1", edition_id="ed-1", root="a")
        self.ledger.record_modal_spend("2026-11", "j1", 5.30, 1.0, "ok", "a")
        self.ledger.check_modal("2026-11", "slug-b", 0.60, edition_id="ed-1", caps=CAPS)  # 5.90 allowed
        self.ledger.record_modal_spend("2026-11", "j1", 0.20, 1.0, "ok", "b")
        with self.assertRaises(BudgetExceeded):
            self.ledger.check_modal("2026-11", "slug-b", 0.60, edition_id="ed-1", caps=CAPS)
        self.ledger.check_modal("2026-11", "slug-a", 0.60, edition_id="ed-2", caps=CAPS)

    def test_check_modal_month_boundary(self):
        self.ledger.record_modal_spend("2026-11", "j", 29.50, 1.0, "ok", "a")
        with self.assertRaises(BudgetExceeded) as cm:
            self.ledger.check_modal_month("2026-11", 0.60, cap=MODAL_MONTH_CAP_USD)
        self.assertIn("29.50", str(cm.exception))
        self.ledger.check_modal_month("2026-11", 0.50, cap=MODAL_MONTH_CAP_USD)

    def test_replay_job_makes_the_jobs_rows_exactly_the_saved_ones(self):
        self.ledger.reserve("t", "2026-11", 1.0, "a")
        self.ledger.reserve("t", "2026-11", 1.0, "b")
        run_a = self.ledger.record_modal_spend("2026-11", "a", 2.0, 0.0, "pending", "t")
        base = json.loads(self.ledger.path.read_text())
        self.ledger.release_pending_modal(run_a)  # the runner refused job a
        saved = json.loads(self.ledger.path.read_text())
        self.ledger._write(base)  # the fresh head still has a's pending row ...
        self.ledger.record_modal_spend("2026-11", "b", 1.5, 0.0, "pending", "t")  # ... and b's new row
        stray = self.ledger._raw()   # a stray a row (written directly: a second pending row is refused)
        self.ledger._put_row(stray, "2026-12", {"run_id": "a#9", "job_id": "a", "usd": 0.7, "seconds": 0.0,
                                                "at": "t", "status": "pending"})
        self.ledger._write(stray)
        self.ledger.replay_job("a", saved)
        self.assertEqual(self.ledger.modal_rows(job_id="a"), [])
        self.assertEqual([(r["job_id"], r["usd"]) for r in self.ledger.modal_rows()], [("b", 1.5)])
        self.assertEqual({e["job_id"] for e in self.ledger._load()}, {"a", "b"})
        # a saved finished row replaces the head's pending row with the same run_id
        self.ledger.record_modal_spend("2026-11", "a", 2.0, 0.0, "pending", "t")
        head = json.loads(self.ledger.path.read_text())
        (row,) = self.ledger.modal_rows(job_id="a")
        self.ledger.finish_modal_spend(row["run_id"], 0.3, 9.0, "ok")
        saved = json.loads(self.ledger.path.read_text())
        self.ledger._write(head)
        self.ledger.replay_job("a", saved)
        self.assertEqual([(r["run_id"], r["usd"], r["status"]) for r in self.ledger.modal_rows(job_id="a")],
                         [(row["run_id"], 0.3, "ok")])
        self.assertEqual([r["usd"] for r in self.ledger.modal_rows(job_id="b")], [1.5])


class ModalFixWaveTests(unittest.TestCase):
    """F1: run_ids never reused (I3), billed reconciliation (I1), undoing a move (I4)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "ledger.json"
        self.ledger = Ledger(self.path)

    def entry(self, job_id):
        return next(e for e in json.loads(self.path.read_text()) if e.get("job_id") == job_id)

    def test_run_id_is_never_reused_after_a_release(self):
        """The review's scratch case: K#1 pending, J#2 failed; release K#1; J's next is never J#2."""
        for j in ("K", "J"):
            self.ledger.reserve("t", "2026-11", 1.0, j)
        k1 = self.ledger.record_modal_spend("2026-11", "K", 0.5, 0.0, "pending", "a")
        j1 = self.ledger.record_modal_spend("2026-11", "J", 0.4, 1.0, "failed", "b")
        self.assertEqual((k1, j1), ("K#1", "J#1"))  # numbered per job
        self.ledger.release_pending_modal(k1)
        self.assertEqual(self.ledger.record_modal_spend("2026-11", "K", 0.5, 0.0, "pending", "c"), "K#2")
        j2 = self.ledger.record_modal_spend("2026-11", "J", 0.9, 0.0, "pending", "d")
        self.assertEqual(j2, "J#2")
        self.ledger.release_pending_modal(j2)  # released: the entry remembers it was issued
        self.assertEqual(self.entry("J")["modal_runs_issued"], 2)
        j3 = self.ledger.record_modal_spend("2026-11", "J", 0.9, 0.0, "pending", "e")
        self.assertEqual(j3, "J#3")
        self.ledger.finish_modal_spend(j3, 0.10, 5.0, "ok")
        self.assertEqual([(r["run_id"], r["usd"], r["status"]) for r in self.ledger.modal_rows(job_id="J")],
                         [("J#1", 0.4, "failed"), ("J#3", 0.10, "ok")])

    def test_run_id_without_an_entry_counts_rows_and_refuses_a_duplicate(self):
        self.ledger.record_modal_spend("2026-10", "x", 0.1, 1.0, "ok", "a")
        self.assertEqual(self.ledger.record_modal_spend("2026-11", "x", 0.1, 1.0, "ok", "b"), "x#2")
        everything = json.loads(self.path.read_text())
        everything[-1]["rows"].append({"run_id": "x#3", "job_id": "other", "usd": 0, "seconds": 0,
                                       "at": "c", "status": "ok"})  # a hand-made clash
        self.path.write_text(json.dumps(everything))
        with self.assertRaises(ValueError):
            self.ledger.record_modal_spend("2026-11", "x", 0.1, 1.0, "ok", "d")
        self.assertEqual(Ledger.run_number("narration-film-01-r3-c1of2#12"), 12)
        self.assertEqual(Ledger.run_number("no-suffix"), 0)

    def test_bill_a_finished_row_keeps_the_estimate(self):
        self.ledger.reserve("t", "2026-11", 1.0, "j")
        r1 = self.ledger.record_modal_spend("2026-11", "j", 0.0227, 102.0, "failed", "a")
        self.assertEqual([r["run_id"] for r in self.ledger.unbilled_modal_runs("j")], [r1])
        self.assertEqual(self.ledger.bill_modal_run("j", 0.0), [r1])  # the only unbilled row
        (row,) = self.ledger.modal_rows(job_id="j")
        self.assertEqual((row["usd"], row["estimated_usd"], row["billed"], row["status"]),
                         (0.0, 0.0227, True, "failed"))
        self.assertEqual(self.ledger.modal_month_usd("2026-11"), 0.0)  # the caps read the billed figure
        with self.assertRaises(KeyError):
            self.ledger.bill_modal_run("j", 0.1)  # nothing unbilled left: name the row
        self.ledger.bill_modal_run("j", 0.01, run_id=r1)  # a second correction keeps the first estimate
        (row,) = self.ledger.modal_rows(job_id="j")
        self.assertEqual((row["usd"], row["estimated_usd"]), (0.01, 0.0227))
        r2 = self.ledger.record_modal_spend("2026-11", "j", 0.5, 9.0, "ok", "b")
        r3 = self.ledger.record_modal_spend("2026-11", "j", 0.6, 9.0, "hard_stopped", "c")
        with self.assertRaises(ValueError):
            self.ledger.bill_modal_run("j", 0.4)  # two unbilled rows: ambiguous
        self.assertEqual(self.ledger.bill_modal_run("j", 0.4, run_id=r3), [r3])
        with self.assertRaises(ValueError):
            self.ledger.bill_modal_run("other", 0.4, run_id=r2)  # not that job's row
        with self.assertRaises(ValueError):
            self.ledger.bill_modal_run("j", -1, run_id=r2)
        r4 = self.ledger.record_modal_spend("2026-11", "j", 0.9, 0.0, "pending", "d")
        self.assertEqual(self.ledger.bill_modal_run("j", 0.2), [r4])  # pending rows first
        row = next(r for r in self.ledger.modal_rows(job_id="j") if r["run_id"] == r4)
        self.assertEqual((row["status"], row["usd"], row["estimated_usd"], row["billed"]),
                         ("settled", 0.2, 0.9, True))

    def test_colab_units_never_exceed_the_reservation(self):
        self.ledger.reserve("t", "2026-11", 2.0, "j")
        with self.assertRaises(ValueError) as cm:
            self.ledger.move_to_modal("j", "at", 2.5)
        self.assertIn("cannot exceed the reservation", str(cm.exception))
        self.assertNotIn("runner", self.entry("j"))
        self.ledger.move_to_modal("j", "at", 1.0)
        with self.assertRaises(ValueError):
            self.ledger.move_to_modal("j", "later", 2.1)  # still bounded by reserved_units
        self.ledger.move_to_modal("j", "later", 2.0)

    def test_undo_move_restores_the_reservation_only_if_modal_never_ran(self):
        self.ledger.reserve("t", "2026-11", 3.0, "j")
        self.ledger.move_to_modal("j", "at", 0.5)
        run = self.ledger.record_modal_spend("2026-11", "j", 0.8, 0.0, "pending", "a")
        self.ledger.release_pending_modal(run)
        self.assertTrue(self.ledger.undo_move_to_modal("j"))
        e = self.entry("j")
        self.assertEqual((e["units"], e["state"], e["modal_runs_issued"]), (3.0, "reserved", 1))
        for key in ("runner", "colab_units", "reserved_units", "moved_to_modal_at"):
            self.assertNotIn(key, e)
        self.assertFalse(self.ledger.is_modal_job("j"))
        self.assertEqual(self.ledger.spent("t", None), 3.0)
        self.assertFalse(self.ledger.undo_move_to_modal("j"))  # not moved: nothing to undo
        self.ledger.move_to_modal("j", "again", 0.0)
        self.ledger.record_modal_spend("2026-11", "j", 0.1, 3.0, "failed", "b")  # Modal ran once
        self.assertFalse(self.ledger.undo_move_to_modal("j"))
        self.assertEqual(self.entry("j")["runner"], "modal")
        self.assertFalse(self.ledger.undo_move_to_modal("nope"))

    # --- M1: deferred minors ----------------------------------------------------------------
    def test_the_recorded_estimate_never_exceeds_the_worst_case_checked(self):
        """B2 M1: wall seconds include image build and GPU queue (unbounded by the timeout): the
        pending row's worst case caps the recorded figure; the wall estimate is kept on the row."""
        self.ledger.reserve("t", "2026-11", 1.0, "a")
        r1 = self.ledger.record_modal_spend("2026-11", "a", 1.0, 0.0, "pending", "t")
        self.assertEqual(self.ledger.finish_modal_spend(r1, 1.3, 5000.0, "ok"), 1.0)
        (row,) = self.ledger.modal_rows(job_id="a")
        self.assertEqual((row["usd"], row["wall_estimate_usd"], row["status"]), (1.0, 1.3, "ok"))
        r2 = self.ledger.record_modal_spend("2026-11", "a", 1.0, 0.0, "pending", "t")
        self.assertEqual(self.ledger.finish_modal_spend(r2, 0.4, 900.0, "failed"), 0.4)
        self.assertNotIn("wall_estimate_usd", self.ledger.modal_rows(job_id="a")[1])
        self.assertLessEqual(self.ledger.modal_month_usd("2026-11"), 2.0)

    def test_replay_keeps_a_row_billed_on_the_branch_meanwhile(self):
        """Final review M4: root reconciled an older row of the job while a run was in flight;
        the run's push-back replay never reverts it to the estimate."""
        self.ledger.reserve("t", "2026-11", 1.0, "a")
        old = self.ledger.record_modal_spend("2026-11", "a", 0.0227, 102.0, "failed", "t")
        new = self.ledger.record_modal_spend("2026-11", "a", 1.0, 0.0, "pending", "t")
        self.ledger.finish_modal_spend(new, 0.2, 700.0, "ok")
        saved = json.loads(self.path.read_text())  # the runner's copy: old row still an estimate
        self.ledger.bill_modal_run("a", 0.0, old)  # root: billed 0 on the branch
        self.ledger.replay_job("a", saved)
        rows = {r["run_id"]: r for r in self.ledger.modal_rows(job_id="a")}
        self.assertEqual((rows[old]["usd"], rows[old].get("billed")), (0.0, True))
        self.assertEqual((rows[new]["usd"], rows[new]["status"]), (0.2, "ok"))
        self.assertEqual(len(rows), 2)

    def test_replay_drops_only_the_month_records_it_emptied(self):
        """B5 re-review 2: a month record that was already empty on the head is left as it is."""
        self.ledger.reserve("t", "2026-11", 1.0, "a")
        saved = json.loads(self.path.read_text())
        self.ledger.record_modal_spend("2026-10", "a", 0.5, 0.0, "pending", "t")
        head = json.loads(self.path.read_text()) + [{"modal_spend": "2026-09", "rows": []}]
        self.ledger._write(head)
        self.ledger.replay_job("a", saved)
        months = [e["modal_spend"] for e in json.loads(self.path.read_text()) if "modal_spend" in e]
        self.assertEqual(months, ["2026-09"])

    def test_cap_overrun_names_the_cap_a_restored_reservation_exceeds(self):
        """F1 concern 3: another job took the released CU; the restore says which cap is over."""
        self.ledger.reserve("t", "2026-11", 40.0, "a")
        self.ledger.move_to_modal("a", "now", 0.0)
        self.ledger.reserve("t", "2026-11", 50.0, "b")  # fits only because a's CU were released
        self.assertIsNone(self.ledger.cap_overrun("b"))
        self.assertTrue(self.ledger.undo_move_to_modal("a"))
        msg = self.ledger.cap_overrun("a")
        self.assertIn("title cap (90.00 of 60 CU)", msg)
        self.assertIn("hold this job for the owner", msg)
        self.assertIsNone(self.ledger.cap_overrun("nope"))

    def test_a_released_row_billed_after_all_is_written_again(self):
        self.ledger.reserve("t", "2026-11", 1.0, "a")
        r1 = self.ledger.record_modal_spend("2026-11", "a", 1.0, 0.0, "pending", "t")
        self.ledger.release_pending_modal(r1)
        self.assertEqual(self.ledger.bill_modal_run("a", 0.31, r1, month="2026-12", at="x"), [r1])
        (row,) = self.ledger.modal_rows(job_id="a")
        self.assertEqual((row["run_id"], row["usd"], row["status"], row["billed"]),
                         (r1, 0.31, "settled", True))
        # M1 Minor 2: it counts in the month it was released from, not the month of the settle
        self.assertEqual((self.ledger.modal_month_usd("2026-11"),
                          self.ledger.modal_month_usd("2026-12")), (0.31, 0.0))
        with self.assertRaises(ValueError):  # never issued for this job
            self.ledger.bill_modal_run("a", 0.1, "a#9", month="2026-12", at="x")
        with self.assertRaises(ValueError):
            self.ledger.bill_modal_run("a", 0.1, "b#1", month="2026-12", at="x")

    def test_a_released_row_without_a_recorded_month_goes_into_the_month_given(self):
        """An older ledger (no released_runs): the caller's month (the request's) is used."""
        self.ledger.reserve("t", "2026-11", 1.0, "a")
        r1 = self.ledger.record_modal_spend("2026-11", "a", 1.0, 0.0, "pending", "t")
        self.ledger.release_pending_modal(r1)
        raw = json.loads(self.path.read_text())
        for e in raw:
            e.pop("released_runs", None)
        self.ledger._write(raw)
        self.ledger.bill_modal_run("a", 0.2, r1, month="2026-10", at="x")
        self.assertEqual(self.ledger.modal_month_usd("2026-10"), 0.2)

    def test_a_settled_entrys_usd_follows_a_row_billed_after_the_settle(self):
        """M1 Minor 2: the entry's usd stays the sum of its Modal rows."""
        self.ledger.reserve("t", "2026-11", 1.0, "a")
        self.ledger.move_to_modal("a", "t", 0.0)
        r1 = self.ledger.record_modal_spend("2026-11", "a", 1.0, 0.0, "pending", "t")
        self.ledger.finish_modal_spend(r1, 0.4, 10.0, "failed")
        r2 = self.ledger.record_modal_spend("2026-11", "a", 1.0, 0.0, "pending", "t")
        self.ledger.release_pending_modal(r2)
        self.ledger.settle("a", 0.0)

        def entry():
            return next(e for e in self.ledger._load() if e["job_id"] == "a")
        self.assertEqual(entry()["usd"], 0.4)
        self.ledger.bill_modal_run("a", 0.25, r2, month="2026-12", at="x")
        self.assertEqual((entry()["usd"], entry()["cu_equivalent"]),
                         (0.65, round(0.65 / USD_PER_CU, 2)))
        self.ledger.bill_modal_run("a", 0.3, r1)
        self.assertEqual(entry()["usd"], 0.55)


if __name__ == "__main__":
    unittest.main()


def test_settle_refuses_an_overrun_past_the_caps_and_settles_resumes_with_their_job(tmp_path):
    """I5: actual units over the reservation may not take the title or month past its cap (the owner holds);
    a resume's linked reservation settles at 0 with its job, so all sessions count once, at the actual CU."""
    import pytest
    from eav.budget import BudgetExceeded, Ledger
    led = Ledger(tmp_path / "ledger.json")
    led.reserve("t", "2026-12", 55.0, "other")
    led.reserve("t", "2026-12", 3.0, "job")
    with pytest.raises(BudgetExceeded):
        led.settle("job", 6.0)                       # 55 + 6 > 60 lifetime
    assert next(e for e in led._load() if e["job_id"] == "job")["state"] == "reserved"
    led.settle("job", 2.0)                           # under the reservation: always fine
    led.reserve("t", "2026-12", 1.0, "job2")
    led.reserve("t", "2026-12", 1.5, "job2-resume-1", resume_of="job2")
    led.settle("job2", 2.4)                          # within job2 + its resume: allowed
    rows = {e["job_id"]: e for e in led._load()}
    # each session takes up to its reservation, in order (N2), so the total counts once
    assert (rows["job2"]["units"], rows["job2-resume-1"]["units"], rows["job2-resume-1"]["state"]) == (1.0, 1.4, "settled")
    assert abs(led.spent("t", None) - (55.0 + 2.0 + 2.4)) < 1e-9


def test_a_resume_reserved_in_a_later_month_is_booked_to_that_month(tmp_path):
    """N2 (final re-review): settle booked every session's units to the job's first month."""
    from eav.budget import Ledger
    led = Ledger(tmp_path / "ledger.json")
    led.reserve("t", "2026-11", 2.0, "clips-a")
    led.reserve("t", "2026-12", 1.5, "clips-a-resume-1", resume_of="clips-a")
    led.settle("clips-a", 3.0)                       # the first session used its 2.0, the resume the rest
    assert (led.spent(None, "2026-11"), led.spent(None, "2026-12")) == (2.0, 1.0)
    assert led.spent("t", None) == 3.0
    led.reserve("t", "2026-11", 1.0, "clips-b")
    led.reserve("t", "2026-12", 1.0, "clips-b-resume-1", resume_of="clips-b")
    led.settle("clips-b", 2.5)                       # an overrun goes to the last session, inside the caps
    assert (led.spent(None, "2026-11"), led.spent(None, "2026-12")) == (3.0, 2.5)


class ModalCapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ledger = Ledger(Path(tmp.name) / "ledger.json")
        for j in "abc":
            self.ledger.reserve("t", "2026-11", 1.0, j)

    def test_modal_month_cap_reads_rates(self):
        self.assertEqual(budget.modal_month_cap({"modal_month_cap_usd": 42.5}), 42.5)

    def test_modal_month_cap_missing_refuses(self):
        with self.assertRaisesRegex(ValueError, "modal_month_cap_usd"):
            budget.modal_month_cap({})

    def test_modal_month_cap_bad_values_refuse(self):
        # just past the code ceiling: US$100000 since the owner's 9 Dec 2026 "Consider no cap on modal." (bfd3dc2)
        for bad in ("42.5", True, 0, -1, float("nan"), float("inf"), 100000.01):
            with self.assertRaisesRegex(ValueError, "modal_month_cap_usd", msg=repr(bad)):
                budget.modal_month_cap({"modal_month_cap_usd": bad})
        self.assertEqual(budget.modal_month_cap({"modal_month_cap_usd": 100.0}), 100.0)
        self.assertEqual(budget.modal_month_cap({"modal_month_cap_usd": 100000}), 100000.0)

    def test_no_module_level_cap_constant(self):
        # 29 Nov 2026: one route, one cap source: the workflow route's $30 constant is gone; every Modal cap is read
        # from rates.json and never defaulted.
        self.assertFalse(hasattr(budget, "MODAL_MONTH_CAP_USD"))
        with self.assertRaisesRegex(ValueError, "modal_month_cap_usd"):
            budget.modal_month_cap({})
        self.assertEqual(budget.MODAL_APPROVED_CEILING_USD, 100000.0)

    def test_mark_modal_requires_cap(self):
        with self.assertRaises(TypeError):
            self.ledger.mark_modal("a", "2026-11", 1.0, {})

    def test_mark_modal_enforces_the_given_cap(self):
        self.ledger.mark_modal("a", "2026-11", 40.0, {}, cap=42.5)
        self.ledger.mark_modal("b", "2026-11", 2.50, {}, cap=42.5)   # 42.50 is not above the cap
        with self.assertRaisesRegex(BudgetExceeded, r"US\$42\.50 exceeded"):
            self.ledger.mark_modal("c", "2026-11", 0.01, {}, cap=42.5)
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 42.5)


class CostSummaryTests(unittest.TestCase):
    def setUp(self):
        self.entries = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_cost_summary_counts_settled_fixes_and_zero_cost_retirements(self):
        out = cost_summary(self.entries, "bicharak")
        clips = out["kinds"]["clips"]
        # door-r2 settled at 0 (never ran), door-r3 resumed once, fix-r1 on forecast, fix-r2 3.43 against 2.13.
        # Owner 29 Nov: -rN is a fix only when an earlier job of its base exists; door-r2 and fix-r1 have none.
        self.assertEqual((clips["jobs"], clips["zero_cost"], clips["resumes"], clips["fixes"],
                          clips["legacy_first"]), (4, 1, 1, 2, 2))
        self.assertNotIn("reruns", clips)
        self.assertAlmostEqual(clips["settled_cu"], 0 + 1.6 + 0.4 + 3.43)
        self.assertAlmostEqual(clips["forecast_cu"], 0.4 + 2.13)
        self.assertAlmostEqual(clips["overrun_cu"], 3.43 - 2.13)
        self.assertEqual(clips["no_forecast"], 2)   # the two entries that predate the recorded forecast
        # the re-run keeps its settled figure, never its forecast; the open reservation and the other title are out
        self.assertEqual(out["open_reservations"], 1)
        self.assertEqual(out["scenes"], [{"scene": "f01s014", "settled_cu": 6.65}])
        self.assertNotIn("other-title", json.dumps(out))
        self.assertAlmostEqual(out["settled_total_cu"], 6.65)

    def test_cost_summary_marks_a_legacy_rn_first_attempt_not_a_fix(self):
        """Owner 29 Nov: -r1 means a fix. A historical -rN id whose base never existed in the ledger before it
        (stills-f01s014-scene-r1) is a legacy first attempt; -rN after an earlier job of its base is a fix."""
        stills = cost_summary(self.entries, "bicharak")["kinds"]["stills"]
        # scene-r1 and fix-r1 are first attempts (no earlier stills-f01s014-scene / -fix); fix-r2, fix-r3 are fixes
        self.assertEqual((stills["jobs"], stills["fixes"], stills["legacy_first"]), (4, 2, 2))
        self.assertEqual(stills["legacy_first_ids"], ["stills-f01s014-fix-r1", "stills-f01s014-scene-r1"])
        e = lambda jid: {"job_id": jid, "title": "t", "month": "2026-11", "units": 1.0, "state": "settled",
                         "forecast_units": 1.0}
        k = cost_summary([e("stills-f01s001"), e("stills-f01s001-r1"), e("stills-f01s002-r1")], "t")["kinds"]["stills"]
        self.assertEqual((k["jobs"], k["fixes"], k["legacy_first"], k["legacy_first_ids"]),
                         (3, 1, 1, ["stills-f01s002-r1"]))
        code, text = self.cost_report([e("stills-f01s001"), e("stills-f01s001-r1"), e("stills-f01s002-r1")])
        self.assertEqual(code, 0, text)
        row = next(line for line in text.splitlines() if line.startswith("stills"))
        self.assertEqual(row.split()[5:7], ["1", "1"])                        # fixes, legacy first attempts
        self.assertIn("stills-f01s002-r1: legacy -r1 first attempt (no earlier job of its base), not a fix", text)

    def test_a_tailed_fix_follows_its_tailed_first_attempt(self):
        """Fix round 1, I1: x-r1-house was refused after its first attempt x-house existed, and the refusal said to
        build x-house. The tail is part of the lineage in first_attempt_id and earlier_attempt alike."""
        from eav.budget import earlier_attempt, first_attempt_id
        self.assertEqual(first_attempt_id("x-r1-house"), "x-house")
        self.assertEqual(earlier_attempt("x-r1-house", ["x-house"]), "x-house")
        self.assertEqual(earlier_attempt("x-r2-house", ["x-r1-house"]), "x-r1-house")
        self.assertIsNone(earlier_attempt("x-r2-house", ["x-r1-judge"]))      # another lineage's fix
        self.assertEqual(earlier_attempt("x-r8-house", ["x"]), "x")           # the bare base still counts
        self.assertIsNone(earlier_attempt("x-r1-house", ["y-house"]))

    def test_only_a_real_split_counts_as_an_earlier_session(self):
        """Fix round 1, M4: base-K matched unrelated ids (stills-film-01 for stills-film-r1, a-7 for a-r1). A split
        job always leaves base-1 and base-2, so only those make the sessions an earlier job."""
        from eav.budget import earlier_attempt
        self.assertIsNone(earlier_attempt("stills-film-r1", ["stills-film-01"]))
        self.assertIsNone(earlier_attempt("a-r1", ["a-7"]))
        self.assertEqual(earlier_attempt("clips-x-r1", ["clips-x-1", "clips-x-2"]), "clips-x-1")
        self.assertEqual(earlier_attempt("clips-x-r1-house", ["clips-x-house-2", "clips-x-house-1"]), "clips-x-house-2")

    def test_reserve_keeps_its_forecast_through_settle(self):
        with tempfile.TemporaryDirectory() as t:
            led = Ledger(Path(t) / "l.json")
            led.reserve("a", "2026-11", 2.0, "clips-f01s001-r1")
            led.settle("clips-f01s001-r1", 1.5)
            e = led._load()[0]
            self.assertEqual((e["units"], e["forecast_units"]), (1.5, 2.0))

    def test_cost_report_estimate_says_how_many_scenes_it_rests_on(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["cost-report", "--ledger", str(FIXTURE), "--title", "bicharak", "--scenes", "10"])
        text = out.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("Estimate for 10 scene(s): 10 x 6.65 CU", text)
        self.assertIn("based on 1 scene(s) (f01s014)", text)
        self.assertIn("An estimate, not a forecast", text)

    def cost_report(self, entries, *extra):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "report-ledger.json"
        path.write_text(json.dumps(entries), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["cost-report", "--ledger", str(path), "--title", "t", *extra])
        return code, out.getvalue()

    def test_cost_report_estimate_is_the_median_of_several_scenes(self):
        """Task 4 minor: the median was exercised on one scene only."""
        e = lambda jid, units: {"job_id": jid, "title": "t", "month": "2026-11", "units": units, "state": "settled",
                                "forecast_units": units}
        code, text = self.cost_report([e("stills-f01s001", 1.0), e("stills-f01s002", 5.0), e("clips-f01s002", 1.0),
                                       e("stills-f01s003", 2.0)], "--scenes", "4")
        self.assertEqual(code, 0, text)
        self.assertIn("Estimate for 4 scene(s): 4 x 2.00 CU", text)          # median of 1, 6, 2
        code, text = self.cost_report([e("stills-f01s001", 1.0), e("stills-f01s002", 4.0)], "--scenes", "2")
        self.assertIn("2 x 2.50 CU", text)                                   # even count: the mean of the middle two

    def test_cost_report_refuses_fewer_than_one_scene(self):
        """Task 4 minor: --scenes 0 or below was accepted."""
        for n in ("0", "-3"):
            code, text = self.cost_report([], "--scenes", n)
            self.assertEqual(code, 2, text)
            self.assertIn("at least one scene", text)

    def test_cost_report_shows_n_a_without_a_recorded_forecast(self):
        """Task 4 minor: the n/a forecast display and the partial no_forecast note were untested."""
        old = {"job_id": "stills-f01s001", "title": "t", "month": "2026-11", "units": 1.0, "state": "settled"}
        code, text = self.cost_report([old])
        row = next(line for line in text.splitlines() if line.startswith("stills"))
        self.assertEqual(row.split()[3:5], ["n/a", "n/a"])
        self.assertIn("(1 of 1 without a recorded forecast)", row)
        code, text = self.cost_report([old, {**old, "job_id": "stills-f01s002", "forecast_units": 0.5}])
        row = next(line for line in text.splitlines() if line.startswith("stills"))
        self.assertEqual(row.split()[3:5], ["0.50", "0.50"])                  # the recorded one, its overrun
        self.assertIn("(1 of 2 without a recorded forecast)", row)

    def test_cost_summary_counts_a_resume_chain_forecast_and_overrun_together(self):
        """Final review Important 1: settle books the job's entry at most its reservation and the excess on the
        last resume, so a per-entry overrun hid the chain's. Job 2.8 + resume 2.8 settled at 7.0: forecast 5.6,
        overrun 1.4."""
        with tempfile.TemporaryDirectory() as t:
            led = Ledger(Path(t) / "l.json")
            led.reserve("t", "2026-11", 2.8, "clips-f01s001")
            led.reserve("t", "2026-11", 2.8, "clips-f01s001-resume-1", resume_of="clips-f01s001")
            led.settle("clips-f01s001", 7.0)
            entries = led._load()
        clips = cost_summary(entries, "t")["kinds"]["clips"]
        self.assertEqual((clips["jobs"], clips["resumes"], clips["no_forecast"]), (1, 1, 0))
        self.assertEqual((clips["settled_cu"], clips["forecast_cu"], clips["overrun_cu"]), (7.0, 5.6, 1.4))
        code, text = self.cost_report(entries)
        row = next(line for line in text.splitlines() if line.startswith("clips"))
        self.assertEqual(row.split()[1:5], ["1", "7.00", "5.60", "1.40"])

    def test_cost_report_shows_n_a_for_a_chain_without_a_recorded_forecast(self):
        """A chain whose job recorded no forecast is n/a, never 0.00, even when its resume recorded one."""
        e = lambda jid, units, **kw: {"job_id": jid, "title": "t", "month": "2026-11", "units": units,
                                      "state": "settled", **kw}
        for resume in (e("clips-f01s001-resume-1", 2.0, resume_of="clips-f01s001"),
                       e("clips-f01s001-resume-1", 2.0, resume_of="clips-f01s001", forecast_units=1.0)):
            entries = [e("clips-f01s001", 1.0), resume]
            clips = cost_summary(entries, "t")["kinds"]["clips"]
            self.assertEqual((clips["no_forecast"], clips["forecast_cu"], clips["overrun_cu"]), (1, 0.0, 0.0))
            code, text = self.cost_report(entries)
            row = next(line for line in text.splitlines() if line.startswith("clips"))
            self.assertEqual(row.split()[3:5], ["n/a", "n/a"])
            self.assertIn("(1 of 1 without a recorded forecast)", row)

    def test_cost_report_stops_on_a_title_with_nothing_settled(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["cost-report", "--ledger", str(FIXTURE), "--title", "nobody"])
        self.assertEqual(code, 2)


# ---- the ledger lock is re-entrant for the thread that holds it, and for no other ----

def _row(led, job_id):
    return next(e for e in led._load() if e["job_id"] == job_id)


def test_ledger_lock_nests_in_the_holding_thread(tmp_path):
    led = Ledger(tmp_path / "ledger.json")
    lock = str((tmp_path / "ledger.json").resolve()) + ".lock"
    with led.locked():
        with led.locked():
            led.reserve("t", "2026-12", 1.0, "job")          # a third level, through the decorated method
            assert budget._HELD[lock][1] == 2
        assert budget._HELD[lock][1] == 1
    assert lock not in budget._HELD
    assert _row(led, "job")["state"] == "reserved"


def test_another_thread_cannot_settle_or_reserve_inside_a_held_ledger_lock(tmp_path):
    """Known answer, failing case first: with the lock held in this thread, a second thread's settle and reserve on
    the same ledger file must wait. (Before the fix the depth was counted per process, so the second thread went
    straight through and the row was settled while the lock was still held.)"""
    import threading
    path = tmp_path / "ledger.json"
    led = Ledger(path)
    led.reserve("t", "2026-12", 1.0, "job")
    done = {"settle": threading.Event(), "reserve": threading.Event()}
    errors = []

    def other(name, call):
        try:
            call(Ledger(path))
        except Exception as e:      # noqa: BLE001 - reported below
            errors.append((name, repr(e)))
        finally:
            done[name].set()

    with led.locked():
        threads = [threading.Thread(target=other, args=("settle", lambda l: l.settle("job", 0.25))),
                   threading.Thread(target=other, args=("reserve", lambda l: l.reserve("t", "2026-12", 1.0, "job2")))]
        for t in threads:
            t.start()
        assert not done["settle"].wait(0.6), "a second thread settled inside the held lock"
        assert not done["reserve"].wait(0.2), "a second thread reserved inside the held lock"
        rows = {e["job_id"]: e for e in led._load()}
        assert rows["job"]["state"] == "reserved" and "job2" not in rows      # nothing changed under the lock
    for t in threads:
        t.join(10)
    assert done["settle"].is_set() and done["reserve"].is_set() and not errors, errors
    rows = {e["job_id"]: e for e in led._load()}
    assert rows["job"]["state"] == "settled" and rows["job2"]["state"] == "reserved"   # passing case: after release


def test_ledger_lock_is_released_when_the_body_raises(tmp_path):
    import threading
    path = tmp_path / "ledger.json"
    led = Ledger(path)
    lock = str(path.resolve()) + ".lock"
    try:
        with led.locked():
            with led.locked():
                raise RuntimeError("boom")
    except RuntimeError:
        pass
    assert lock not in budget._HELD
    ok = threading.Event()
    t = threading.Thread(target=lambda: (Ledger(path).reserve("t", "2026-12", 1.0, "job"), ok.set()))
    t.start(); t.join(10)
    assert ok.is_set()


def test_another_process_waits_for_the_ledger_lock(tmp_path):
    import subprocess, sys, time
    path = tmp_path / "ledger.json"
    led = Ledger(path)
    led.reserve("t", "2026-12", 1.0, "job")
    code = ("import sys; from eav.budget import Ledger; Ledger(sys.argv[1]).settle('job', 0.25); print('settled')")
    with led.locked():
        p = subprocess.Popen([sys.executable, "-B", "-c", code, str(path)], stdout=subprocess.PIPE, text=True,
                             cwd=str(Path(__file__).resolve().parents[1]))
        time.sleep(1.0)
        assert p.poll() is None, "another process settled inside the held lock"
        assert _row(led, "job")["state"] == "reserved"
    assert p.communicate(timeout=20)[0].strip() == "settled" and p.returncode == 0
    assert _row(led, "job")["state"] == "settled"


def test_a_forked_child_waits_for_the_ledger_lock_its_parent_holds(tmp_path):
    """fork without exec: the child inherits the hold table and the thread id, and must still wait on the file lock."""
    import os, select
    path = tmp_path / "ledger.json"
    led = Ledger(path)
    led.reserve("t", "2026-12", 1.0, "job")
    r, w = os.pipe()
    with led.locked():
        pid = os.fork()
        if pid == 0:                                   # the child: settle through its own Ledger, then report and leave
            code = 1
            try:
                os.close(r)
                Ledger(path).settle("job", 0.25)
                os.write(w, b"settled")
                code = 0
            finally:
                os._exit(code)
        os.close(w)
        try:
            ready, _, _ = select.select([r], [], [], 1.0)
            assert not ready, "the forked child settled inside its parent's held lock"
            assert _row(led, "job")["state"] == "reserved"
        except BaseException:
            os.kill(pid, 9); os.waitpid(pid, 0); os.close(r)
            raise
    ready, _, _ = select.select([r], [], [], 20.0)
    got = os.read(r, 16) if ready else b""
    os.close(r)
    if not ready:
        os.kill(pid, 9)
    _, status = os.waitpid(pid, 0)
    assert got == b"settled" and os.waitstatus_to_exitcode(status) == 0
    assert _row(led, "job")["state"] == "settled"


# --- authority tag on a reservation (root's extension for a one-time authority's register) ---

_TAG = {"kind": "section_s", "authority_sha256": "0" * 63 + "a", "contract_sha256": "b" * 64}


def test_an_untagged_reserve_writes_the_same_bytes_as_before_the_tag_existed(tmp_path):
    a, b = Ledger(tmp_path / "a" / "ledger.json"), Ledger(tmp_path / "b" / "ledger.json")
    a.reserve("t", "2026-12", 1.5, "t-stills-1")
    b.reserve("t", "2026-12", 1.5, "t-stills-1", authority=None)
    assert a.path.read_bytes() == b.path.read_bytes()
    row = json.loads(a.path.read_text())[0]
    assert "authority" not in row
    assert list(row) == ["job_id", "title", "month", "units", "state", "forecast_units"]
    assert a.authority_entries() == []


def test_a_tagged_reserve_keeps_the_tag_through_settle_and_is_found_by_kind(tmp_path):
    led = Ledger(tmp_path / "ledger.json")
    led.reserve("t", "2026-12", 1.0, "t-stills-1")
    led.reserve("t", "2026-12", 2.0, "t-edit-1", authority=dict(_TAG))
    rows = led.authority_entries("section_s")
    assert [r["job_id"] for r in rows] == ["t-edit-1"] and rows[0]["authority"] == _TAG
    assert rows[0]["state"] == "reserved" and rows[0]["units"] == 2.0
    led.settle("t-edit-1", 0)
    rows = led.authority_entries()
    assert rows[0]["state"] == "settled" and rows[0]["units"] == 0 and rows[0]["authority"] == _TAG
    rows[0]["authority"]["kind"] = "changed"            # a copy: the ledger is not touched through it
    assert led.authority_entries()[0]["authority"] == _TAG


def test_the_tag_is_keyword_only_and_changes_no_cap(tmp_path):
    led = Ledger(tmp_path / "ledger.json")
    with unittest.TestCase().assertRaises(TypeError):
        led.reserve("t", "2026-12", 1.0, "t-edit-0", None, None, None, None, dict(_TAG))
    cap = budget.title_cap(led.path, "t", None)
    led.reserve("t", "2026-12", cap, "t-edit-1", authority=dict(_TAG))
    with unittest.TestCase().assertRaises(BudgetExceeded):
        led.reserve("t", "2026-12", 0.01, "t-edit-2", authority=dict(_TAG))
    with unittest.TestCase().assertRaises(BudgetExceeded):
        led.reserve("t", "2026-12", 0.01, "t-edit-3")
    assert led.spent("t", None) == cap
    with unittest.TestCase().assertRaises(ValueError):   # a tag does not excuse a duplicate job id
        led.reserve("t", "2026-12", 0, "t-edit-1", authority=dict(_TAG))


def test_a_malformed_tag_is_refused_before_anything_is_written(tmp_path):
    led = Ledger(tmp_path / "ledger.json")
    bad = [{}, "section_s", {**_TAG, "note": "x"}, {k: v for k, v in _TAG.items() if k != "contract_sha256"},
           {**_TAG, "kind": "other"}, {**_TAG, "kind": ["section_s"]}, {**_TAG, "authority_sha256": "A" * 64},
           {**_TAG, "contract_sha256": "b" * 63}, {**_TAG, "contract_sha256": None},
           {**_TAG, "authority_sha256": "0" * 64 + "\n"}]
    for tag in bad:
        with unittest.TestCase().assertRaises(ValueError):
            led.reserve("t", "2026-12", 1.0, "t-edit-1", authority=tag)
    assert not led.path.exists()


def test_a_hand_edited_tag_on_the_ledger_is_not_read_as_no_tag(tmp_path):
    led = Ledger(tmp_path / "ledger.json")
    led.reserve("t", "2026-12", 1.0, "t-edit-1", authority=dict(_TAG))
    rows = json.loads(led.path.read_text())
    rows[0]["authority"] = {"kind": "section_s"}
    led.path.write_text(json.dumps(rows))
    with unittest.TestCase().assertRaises(ValueError):
        led.authority_entries()
