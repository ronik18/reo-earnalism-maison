"""Per-title Modal cap overrides (owner decision of 29 Nov 2026: "Allow up to US$7" for atithi, samapti and
megh-o-roudra only). rates.json `modal_title_cap_usd_overrides` maps a title slug to its lifetime cap; every other
title keeps `modal_title_cap_usd`. An overrides value that cannot be trusted refuses every request (fail closed)."""
import json
from pathlib import Path
import tempfile
import unittest

from eav import budget, cli
from tests import test_modal_requests as _requests
from tests import test_modal_guards as _guards   # module import: its TestCases are not re-collected here

REPO = _requests.REPO
KNOWN = frozenset({"atithi", "samapti", "megh-o-roudra", "apad"})
OVERRIDES = {"atithi": 7, "samapti": 7, "megh-o-roudra": 7}
GOOD = {"modal_month_cap_usd": 42.5, "modal_title_cap_usd": 6, "modal_title_cap_usd_overrides": OVERRIDES}


class OverrideCapTests(unittest.TestCase):
    def test_atithi_gets_7_and_apad_gets_6(self):
        self.assertEqual(budget.modal_title_cap(GOOD, "atithi", KNOWN), 7.0)
        self.assertEqual(budget.modal_title_cap(GOOD, "apad", KNOWN), 6.0)
        self.assertEqual(budget.modal_caps(GOOD, "samapti", KNOWN), {"month": 42.5, "title": 7.0})
        self.assertEqual(budget.modal_caps(GOOD, "apad", KNOWN), {"month": 42.5, "title": 6.0})

    def test_the_production_rates_json_carries_the_owner_override_for_existing_titles(self):
        av = REPO / "production" / "audiovisual"
        rates = json.loads((av / "rates.json").read_text(encoding="utf-8"))
        # owner, 4 Dec 2026: title cap set to US$10; the three overrides were raised to equal it (an override
        # below the title cap refuses every request)
        # owner, 7 Dec 2026: thakurda's title cap is US$39.70 (owner 7 Dec 2026: US$20, US$26, US$34, US$35.20, US$35.80; owner 8 Dec 2026: US$39.70; owner 8 Dec 2026 "choose the quicker approach even if it needs cap raise": US$42.00; owner 8 Dec 2026 "unblock take3-2": US$48.00; the owner later raised it to US$52.00), month cap lifted to US$100 -- was inside the US$42.50 month cap
        # owner, 9 Dec 2026: "Consider no cap on modal.": every ceiling is the US$100000 code ceiling
        self.assertEqual(rates["modal_title_cap_usd_overrides"], {**{slug: 100000 for slug in OVERRIDES}, "thakurda": 100000})
        known = budget.known_title_slugs(av)
        for slug in OVERRIDES:
            self.assertEqual(budget.modal_title_cap(rates, slug, known), 100000.0)
        self.assertEqual(budget.modal_title_cap(rates, "thakurda", known), 100000.0)
        self.assertEqual(budget.modal_title_cap(rates, "apad", known), 100000.0)
        self.assertNotIn("modal-requests", known)   # a folder without record.json is not a title

    def test_no_overrides_key_leaves_the_cap_unchanged(self):
        plain = {"modal_month_cap_usd": 42.5, "modal_title_cap_usd": 6}
        self.assertEqual(budget.modal_title_cap(plain, "atithi"), 6.0)
        self.assertEqual(budget.modal_title_cap(plain, "atithi", KNOWN), 6.0)

    def refused(self, overrides, known=KNOWN):
        rates = {**GOOD, "modal_title_cap_usd_overrides": overrides}
        for slug in ("atithi", "apad"):   # every request is refused, not only the overridden title's
            with self.assertRaises(ValueError, msg=(overrides, slug)) as e:
                budget.modal_title_cap(rates, slug, known)
            self.assertIn("modal_title_cap_usd_overrides", str(e.exception))
            with self.assertRaises(ValueError):
                budget.modal_caps(rates, slug, known)

    def test_refuses_overrides_that_are_not_a_dict(self):
        for bad in ([["atithi", 7]], "atithi=7", 7, None):
            self.refused(bad)

    def test_refuses_an_unknown_slug(self):
        self.refused({"atithi": 7, "no-such-title": 7})

    def test_refuses_overrides_when_the_title_folders_cannot_be_checked(self):
        self.refused(OVERRIDES, known=None)

    def test_refuses_a_bool_value(self):
        self.refused({"atithi": True})

    def test_refuses_a_value_that_is_not_a_number(self):
        for bad in ("7", None, [7], float("nan"), float("inf")):
            self.refused({"atithi": bad})

    def test_refuses_a_value_of_zero_or_less(self):
        for bad in (0, -7):
            self.refused({"atithi": bad})

    def test_refuses_a_value_below_the_default_cap(self):
        self.refused({"atithi": 5.99})

    def test_refuses_a_value_above_the_month_cap(self):
        self.refused({"atithi": 50})

    def test_known_title_slugs_are_folders_with_a_record(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "atithi").mkdir()
            (d / "atithi" / "record.json").write_text("{}")
            (d / "modal-requests").mkdir()
            (d / "rates.json").write_text("{}")
            self.assertEqual(budget.known_title_slugs(d), frozenset({"atithi"}))


class OverrideLedgerTests(unittest.TestCase):
    """The ledger check modal-request runs (Ledger.check_modal with modal_caps of the title)."""
    MONTH = "2026-11"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ledger = budget.Ledger(Path(tmp.name) / "ledger.json")
        for slug in ("atithi", "apad"):
            self.ledger.reserve(slug, self.MONTH, 0.1, f"{slug}-old")
            self.ledger.record_modal_spend(self.MONTH, f"{slug}-old", 5.5, 1.0, "ok", "t")

    def check(self, slug, worst):
        self.ledger.check_modal(self.MONTH, slug, worst, caps=budget.modal_caps(GOOD, slug, KNOWN))

    def test_atithi_may_pass_6_but_not_7(self):
        self.check("atithi", 1.0)          # 6.50 lifetime: past 6, within 7
        self.check("atithi", 1.5)          # exactly 7.00
        with self.assertRaises(budget.BudgetExceeded) as e:
            self.check("atithi", 1.6)      # 7.10
        self.assertIn("title cap 7.00", str(e.exception))
        with self.assertRaises(budget.BudgetExceeded) as e:
            self.check("apad", 1.0)        # 6.50 is past apad's 6
        self.assertIn("title cap 6.00", str(e.exception))


class OverrideWorkflowTests(unittest.TestCase):
    """modal-request itself, with the fixture title overridden in the rates.json beside the ledger."""
    MONTH = _guards.WorkflowGuardTests.MONTH
    TITLES = _guards.WorkflowGuardTests.TITLES
    setUp = _guards.WorkflowGuardTests.setUp
    modal_patch, ledger_bytes = _guards.WorkflowGuardTests.modal_patch, _guards.WorkflowGuardTests.ledger_bytes
    rate, request, req = _guards.WorkflowGuardTests.rate, _guards.WorkflowGuardTests.request, _guards.WorkflowGuardTests.req
    rates_path, set_rates, seed = _guards.WorkflowGuardTests.rates_path, _guards.WorkflowGuardTests.set_rates, _guards.WorkflowGuardTests.seed

    def title_folder(self):
        """The fixture's root folder is not named after its slug; give the slug its own title folder."""
        (self.titles / self.slug).mkdir(exist_ok=True)
        (self.titles / self.slug / "record.json").write_text("{}")

    def test_an_override_lets_the_title_pass_6_but_not_7(self):
        self.title_folder()
        self.seed(5.5, title_job=True)
        with self.rate(1.6):
            self.assertEqual(self.request()[0], 3)      # 7.10 > 6 without the override
        self.set_rates(modal_title_cap_usd_overrides={self.slug: 7})
        with self.rate(1.6):
            code, out = self.request()
        self.assertEqual(code, 3, out)                  # 7.10 > 7
        self.assertIn("title cap 7.00", out)
        with self.rate(1.0):
            code, out = self.request()
        self.assertEqual(code, 0, out)                  # 6.50 within 7

    def test_an_unknown_override_slug_refuses_every_request(self):
        self.title_folder()
        before = self.ledger_bytes()
        self.set_rates(modal_title_cap_usd_overrides={self.slug: 7, "no-such-title": 7})
        with self.rate(0.5):
            code, out = self.request()
        self.assertEqual(code, 3, out)
        self.assertIn("modal_title_cap_usd_overrides", out)
        self.assertEqual(self.ledger_bytes(), before)
        self.assertFalse(self.req_path.exists())


if __name__ == "__main__":
    unittest.main()
