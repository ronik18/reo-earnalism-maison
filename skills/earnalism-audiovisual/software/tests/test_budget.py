import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eav import cli
from eav.budget import BudgetExceeded, Ledger, cost_summary, title_cap, fit_reel_job, forecast, forecast_seconds

FIXTURE = Path(__file__).parent / "fixtures" / "ledger-f01s014.json"   # scene 14 entries copied from the live ledger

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
        """R11: 60 CU per title over its whole life; only the 100 CU cap resets monthly."""
        self.ledger.reserve("A", "2026-10", 40, "j1")
        with self.assertRaises(BudgetExceeded):
            self.ledger.reserve("A", "2026-11", 25, "j2")
        self.assertEqual(self.ledger.spent("A", None), 40)
        self.ledger.reserve("B", "2026-11", 25, "j3")  # another title is unaffected

    def test_month_cap_100_across_titles(self):
        self.ledger.reserve("A", "2026-11", 55, "j1")
        with self.assertRaises(BudgetExceeded):
            self.ledger.reserve("B", "2026-11", 50, "j2")
        self.assertEqual(self.ledger.spent(None, "2026-11"), 55)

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
    assert (rows["job2"]["units"], rows["job2-resume-1"]["units"], rows["job2-resume-1"]["state"]) == (2.4, 0, "settled")
    assert led.spent("t", None) == 55.0 + 2.0 + 2.4


class CostSummaryTests(unittest.TestCase):
    def setUp(self):
        self.entries = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_cost_summary_counts_settled_reruns_and_zero_cost_retirements(self):
        out = cost_summary(self.entries, "bicharak")
        clips = out["kinds"]["clips"]
        # door-r2 settled at 0 (never ran), door-r3 resumed once, fix-r1 on forecast, fix-r2 3.43 against 2.13
        self.assertEqual((clips["jobs"], clips["zero_cost"], clips["resumes"], clips["reruns"]), (4, 1, 1, 4))
        self.assertAlmostEqual(clips["settled_cu"], 0 + 1.6 + 0.4 + 3.43)
        self.assertAlmostEqual(clips["forecast_cu"], 0.4 + 2.13)
        self.assertAlmostEqual(clips["overrun_cu"], 3.43 - 2.13)
        self.assertEqual(clips["no_forecast"], 2)   # the two entries that predate the recorded forecast
        # the re-run keeps its settled figure, never its forecast; the open reservation and the other title are out
        self.assertEqual(out["open_reservations"], 1)
        self.assertEqual(out["scenes"], [{"scene": "f01s014", "settled_cu": 6.65}])
        self.assertNotIn("other-title", json.dumps(out))
        self.assertAlmostEqual(out["settled_total_cu"], 6.65)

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

    def test_cost_report_stops_on_a_title_with_nothing_settled(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["cost-report", "--ledger", str(FIXTURE), "--title", "nobody"])
        self.assertEqual(code, 2)
