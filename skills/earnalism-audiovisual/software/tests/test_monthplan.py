"""eav plan-month: the month's Modal and ElevenLabs headroom and the film-tier pause (report only; the ledger reserve
stays the only enforcer)."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from eav import budget, cli, monthplan

RATES = {"modal_month_cap_usd": 42.5, "modal_title_cap_usd": 6.0, "elevenlabs_monthly_credits": 441650}
MONTH = "2026-12"


class Fixture(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.dir = Path(self.td.name)
        self.ledger = budget.Ledger(self.dir / "allowance-ledger.json")

    def bill(self, usd):
        self.ledger.record_modal_bill(MONTH, usd, "test")

    def build(self, today=date(2026, 12, 12), status=None, **kw):
        return monthplan.build(RATES, self.ledger, status if status is not None else {"last_usage": 1000.0},
                               MONTH, today, **kw)


class MonthPlanTests(Fixture):
    def test_empty_month_reports_zero(self):
        r = self.build()
        self.assertEqual(r["modal_spent"], 0.0)
        self.assertEqual(r["modal_cap"], 42.5)
        self.assertEqual(r["modal_fraction"], 0.0)
        self.assertIs(r["tier2_paused"], False)
        self.assertEqual(r["films"], [])

    def test_pauses_film_tier_at_eighty_percent_before_day_twenty(self):
        self.bill(34.0)
        r = self.build(today=date(2026, 12, 12))
        self.assertIs(r["tier2_paused"], True)
        text = " ".join(r["reasons"])
        self.assertIn("80%", text)
        self.assertIn("34.00", text)

    def test_paused_month_refuses_a_film_that_would_otherwise_fit(self):
        self.bill(34.0)
        r = self.build(today=date(2026, 12, 12), picks=("t-1",), forecasts={"t-1": 3.0})
        film = r["films"][0]
        self.assertIs(film["fits"], False)
        self.assertTrue(any("t-1" in line and "paused" in line for line in r["reasons"]))

    def test_not_paused_after_day_twenty(self):
        self.bill(34.0)
        r = self.build(today=date(2026, 12, 21))
        self.assertIs(r["tier2_paused"], False)
        self.assertEqual(r["modal_spent"], 34.0)
        self.assertIn("34.00", " ".join(r["reasons"]))

    def test_below_eighty_percent_is_not_paused(self):
        self.bill(33.9)
        self.assertIs(self.build()["tier2_paused"], False)

    def test_demand_qualified_title_listed_with_fit(self):
        demand = {"titles": [{"title": "t-1", "qualifies": True}, {"title": "t-2", "qualifies": False}]}
        r = self.build(demand=demand, forecasts={"t-1": 5.0})
        self.assertEqual(r["films"], [{"slug": "t-1", "forecast_usd": 5.0, "title_cap_usd": 6.0, "fits": True}])

    def test_demand_title_is_keyed_by_slug_so_its_override_cap_applies(self):
        # demand_gate emits the edition UUID as "title" and the title folder as "slug"; the cap overrides key slugs.
        rates = dict(RATES, modal_title_cap_usd_overrides={"atithi": 7.0})
        demand = {"titles": [{"title": "2f6c1c9e-0000-4000-8000-000000000001", "slug": "atithi", "qualifies": True}]}
        r = monthplan.build(rates, self.ledger, {"last_usage": 1.0}, MONTH, date(2026, 12, 12), demand=demand,
                            forecasts={"atithi": 6.5}, known_slugs=frozenset({"atithi"}))
        self.assertEqual(r["films"], [{"slug": "atithi", "forecast_usd": 6.5, "title_cap_usd": 7.0, "fits": True}])

    def test_past_month_is_not_paused_by_todays_day(self):
        self.bill(36.0)  # 85% of the cap, but December is over when "today" is in January
        r = self.build(today=date(2027, 1, 5))
        self.assertIs(r["tier2_paused"], False)

    def test_future_month_uses_its_first_day_not_todays(self):
        self.ledger.record_modal_bill("2027-01", 36.0, "test")
        r = monthplan.build(RATES, self.ledger, {"last_usage": 1.0}, "2027-01", date(2026, 12, 25))
        self.assertIs(r["tier2_paused"], True)

    def test_title_forecast_above_title_cap_does_not_fit(self):
        r = self.build(picks=("a",), forecasts={"a": 6.5})
        self.assertIs(r["films"][0]["fits"], False)
        self.assertIn("title cap", " ".join(r["reasons"]))

    def test_forecast_beyond_month_room_does_not_fit(self):
        self.bill(40.0)
        r = self.build(today=date(2026, 12, 25), picks=("a",), forecasts={"a": 5.0})
        self.assertIs(r["films"][0]["fits"], False)

    def test_no_estimate_is_null_and_does_not_fit(self):
        r = self.build(picks=("a",))
        self.assertEqual(r["films"][0]["forecast_usd"], None)
        self.assertIs(r["films"][0]["fits"], False)
        self.assertIn("no film estimate", " ".join(r["reasons"]))

    def test_eleven_free_is_allowance_less_used(self):
        r = self.build(status={"last_usage": 31718.0})
        self.assertEqual((r["eleven_allowance"], r["eleven_used"], r["eleven_free"]), (441650, 31718.0, 409932.0))

    def test_eleven_without_usage_is_unknown_not_zero(self):
        r = self.build(status={"last_usage": None})
        self.assertIsNone(r["eleven_used"])
        self.assertIsNone(r["eleven_free"])
        self.assertIn("no ElevenLabs usage", " ".join(r["reasons"]))

    def test_demand_json_without_titles_is_refused(self):
        with self.assertRaises(ValueError):
            self.build(demand={"nope": 1})


class PlanMonthCliTests(Fixture):
    def test_cli_json_exit_zero(self):
        rates = self.dir / "rates.json"
        rates.write_text(json.dumps(RATES), encoding="utf-8")
        self.bill(34.0)
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli.main(["plan-month", "--month", MONTH, "--rates", str(rates), "--today", "2026-12-12",
                           "--pick", "a", "--forecast", "a=2.5", "--json"])
        self.assertEqual(rc, 0)
        d = json.loads(out.getvalue())
        self.assertTrue(d["tier2_paused"])
        self.assertEqual(d["films"][0]["forecast_usd"], 2.5)

    def test_cli_bad_rates_reports_and_exits_zero_or_two_never_traceback(self):
        rates = self.dir / "rates.json"
        rates.write_text("{}", encoding="utf-8")
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli.main(["plan-month", "--month", MONTH, "--rates", str(rates)])
        self.assertEqual(rc, 2)
        self.assertIn("STOP", out.getvalue())


if __name__ == "__main__":
    unittest.main()
