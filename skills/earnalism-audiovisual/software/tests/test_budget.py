import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eav import budget, cli
from eav.budget import BudgetExceeded, Ledger, cost_summary, title_cap, fit_reel_job, forecast, forecast_seconds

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
        for bad in ("42.5", True, 0, -1, float("nan"), float("inf"), 100.01):
            with self.assertRaisesRegex(ValueError, "modal_month_cap_usd", msg=repr(bad)):
                budget.modal_month_cap({"modal_month_cap_usd": bad})
        self.assertEqual(budget.modal_month_cap({"modal_month_cap_usd": 100.0}), 100.0)

    def test_no_module_level_cap_constant(self):
        self.assertFalse(hasattr(budget, "MODAL_MONTH_CAP_USD"))
        self.assertEqual(budget.MODAL_APPROVED_CEILING_USD, 100.0)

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
