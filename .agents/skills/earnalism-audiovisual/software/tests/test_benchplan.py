"""benchplan: the deterministic arithmetic and statistics check of the model-benchmark plan (package D2).

Offline and pure: plans are built in memory or in a temporary folder; nothing is run, reserved or sent."""
import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from fractions import Fraction
from itertools import combinations
from math import comb
from pathlib import Path

from eav import benchplan as bp
from eav import cli


def offer(oid, usd, cand=None, pool="runway", basis="first-hand", supported="yes"):
    return {"id": oid, "candidate": cand or oid, "pool": pool, "usd": usd, "basis": basis,
            "supported": supported, "source": "test"}


def plan(offers, stages, status="frozen", pools=None, total=75.0, rules=None):
    r = {"plan_share": 0.85, "hard_stop_share": 0.95, "max_unit_quote": 2.50, "alpha": 0.05, "min_pairs_clear": 8}
    r.update(rules or {})
    return {"schema": "eav.benchmark-plan/1", "status": status,
            "pools": pools or {"runway": 50.0, "gemini": 10.0, "gpu": 15.0}, "total_cap": total, "rules": r,
            "offers": offers, "stages": stages,
            "model_assisted": {"enabled": False, "authorised_by": None, "note": "test"}}


def fixed(aid, fixtures, offers, rerolls=0):
    return {"id": aid, "kind": "fixed", "fixtures": fixtures, "offers": offers, "rerolls": rerolls}


def paired(aid, offers, available=12, minimum=8, compare=2, compare_min=2, rerolls=0, held_out=False):
    return {"id": aid, "kind": "paired", "fixtures_available": available, "min_paired_fixtures": minimum,
            "compare": compare, "compare_min": compare_min, "eligible": offers, "rerolls": rerolls,
            "held_out": held_out}


def stage(sid, purpose, runway, arms, gemini=0.0, gpu=0.0):
    return {"id": sid, "purpose": purpose, "caps": {"runway": runway, "gemini": gemini, "gpu": gpu}, "arms": arms}


def codes(result, key="errors"):
    return [x.split(":")[0] for x in result[key]]


def good():
    """A small plan with nothing wrong with its arithmetic or its evidence."""
    return plan([offer("a", 0.60), offer("b", 0.70)],
                [stage("s1", "screening", 20.0, [fixed("v", 4, ["a", "b"])])])


class FixedStageRules(unittest.TestCase):
    def test_reviewed_draft_fixed_stage_is_over_its_cap(self):
        offers = [offer("o1", 1.00), offer("o2", 0.72), offer("o3", 0.60),
                  offer("i1", 0.19), offer("i2", 0.19), offer("i3", 0.19), offer("i4", 0.19), offer("e1", 0.56)]
        arms = [fixed("video", 6, ["o1", "o2", "o3"]), fixed("image", 4, ["i1", "i2", "i3", "i4"]),
                fixed("edit", 1, ["e1"])]
        r = bp.check(plan(offers, [stage("stage1", "screening", 17.0, arms)]))
        self.assertIn("E4", codes(r))
        runway = r["stages"][0]["pools"]["runway"]
        self.assertEqual((runway["worst"], runway["line"], runway["cap"]), ("17.52", "14.45", "17.00"))
        text = bp.render(r)
        self.assertIn("17.52", text)
        self.assertIn("14.45", text)
        self.assertIn("arithmetic: wrong", text)
        self.assertIn("runnable: no", text)

    def test_rerolls_multiply_the_worst_case_exactly(self):
        ok = bp.check(plan([offer("a", 1.00)], [stage("s", "screening", 20.0, [fixed("v", 5, ["a"], rerolls=2)])]))
        self.assertEqual(ok["stages"][0]["pools"]["runway"]["worst"], "15.00")
        self.assertNotIn("E4", codes(ok))
        bad = bp.check(plan([offer("a", 1.00)], [stage("s", "screening", 17.0, [fixed("v", 5, ["a"], rerolls=2)])]))
        self.assertIn("E4", codes(bad))

    def test_worst_case_equal_to_the_line_to_the_cent_passes_one_cent_more_fails(self):
        # 0.1 + 0.2 + 8.2 is not exactly 8.5 in binary floats; in decimals it is, and the line is 0.85 x 10 = 8.5
        offers = [offer("a", 0.1), offer("b", 0.2), offer("c", 8.2)]
        rules = {"max_unit_quote": 10.0}
        at = bp.check(plan(offers, [stage("s", "screening", 10.0, [fixed("v", 1, ["a", "b", "c"])])], rules=rules))
        self.assertNotIn("E4", codes(at))
        self.assertEqual(at["stages"][0]["pools"]["runway"]["worst"], "8.50")
        over = [offer("a", 0.1), offer("b", 0.2), offer("c", 8.21)]
        bad = bp.check(plan(over, [stage("s", "screening", 10.0, [fixed("v", 1, ["a", "b", "c"])])], rules=rules))
        self.assertIn("E4", codes(bad))

    def test_fixed_cost_goes_to_each_offers_own_pool(self):
        offers = [offer("a", 1.0), offer("g", 0.5, pool="gemini")]
        r = bp.check(plan(offers, [stage("s", "screening", 10.0, [fixed("v", 2, ["a", "g"])], gemini=1.0)]))
        pools = r["stages"][0]["pools"]
        self.assertEqual(pools["runway"]["worst"], "2.00")
        self.assertEqual(pools["gemini"]["worst"], "1.00")
        self.assertIn("E4", codes(r))            # 1.00 > 0.85 x 1.00

    def test_good_plan_is_runnable(self):
        r = bp.check(good())
        self.assertEqual((r["errors"], r["gates"], r["runnable"]), ([], [], True))
        self.assertIn("arithmetic: ok", bp.render(r))
        self.assertIn("runnable: yes", bp.render(r))


class PairedStageRules(unittest.TestCase):
    def _paired(self, usd, cap=15.0, **kw):
        offers = [offer("a", usd), offer("b", usd)]
        return bp.check(plan(offers, [stage("s2", "selection", cap, [paired("v", ["a", "b"], **kw)])]))

    def test_two_offers_at_two_dollars_fund_three_cells_not_eight(self):
        r = self._paired(2.00)
        self.assertIn("E5", codes(r))
        arm = r["stages"][0]["arms"][0]
        self.assertEqual(arm["budget"], "12.75")
        self.assertEqual(arm["sets"][0]["cell"], "4.00")
        self.assertEqual(arm["sets"][0]["cells"], 3)
        self.assertFalse(arm["sets"][0]["admissible"])

    def test_cheaper_offers_fund_eight_cells(self):
        r = self._paired(0.785)
        self.assertNotIn("E5", codes(r))
        arm = r["stages"][0]["arms"][0]
        self.assertEqual(arm["sets"][0]["cell"], "1.57")
        self.assertEqual(arm["sets"][0]["cells"], 8)
        self.assertTrue(arm["sets"][0]["admissible"])

    def test_cells_are_capped_by_the_fixtures_available(self):
        r = self._paired(0.10, available=9)
        self.assertEqual(r["stages"][0]["arms"][0]["sets"][0]["cells"], 9)

    def test_rerolls_enter_the_cell(self):
        r = self._paired(0.785, rerolls=1)       # cell 3.14, 12.75 / 3.14 = 4.06 -> 4 cells
        self.assertEqual(r["stages"][0]["arms"][0]["sets"][0]["cells"], 4)
        self.assertIn("E5", codes(r))

    def test_fixed_arms_of_the_stage_come_off_the_budget_first(self):
        offers = [offer("a", 0.785), offer("b", 0.785), offer("f", 1.0)]
        arms = [fixed("f", 2, ["f"]), paired("v", ["a", "b"])]       # fixed 2.00 -> budget 10.75 -> 6 cells
        r = bp.check(plan(offers, [stage("s", "selection", 15.0, arms)]))
        arm = [x for x in r["stages"][0]["arms"] if x["id"] == "v"][0]
        self.assertEqual((arm["budget"], arm["sets"][0]["cells"]), ("10.75", 6))
        self.assertIn("E5", codes(r))

    def test_a_smaller_set_can_be_admissible_when_the_full_set_is_not(self):
        offers = [offer("a", 0.5), offer("b", 0.5), offer("c", 2.0)]
        arms = [paired("v", ["a", "b", "c"], compare=3, compare_min=2)]
        r = bp.check(plan(offers, [stage("s", "selection", 15.0, arms)]))
        self.assertNotIn("E5", codes(r))
        arm = r["stages"][0]["arms"][0]
        self.assertEqual(arm["sizes"]["3"], {"admissible": 0, "total": 1})
        self.assertEqual(arm["sizes"]["2"], {"admissible": 1, "total": 3})
        self.assertEqual(arm["never_admissible"], ["c"])
        self.assertTrue(any(g.startswith("G3") and "c" in g and "INSUFFICIENT EVIDENCE" in g for g in r["gates"]))
        self.assertEqual((arm["cheapest"]["cell"], arm["dearest"]["cell"]), ("1.00", "1.00"))

    def test_paired_arm_offers_must_share_one_pool(self):
        offers = [offer("a", 0.5), offer("g", 0.5, pool="gemini")]
        r = bp.check(plan(offers, [stage("s", "selection", 15.0, [paired("v", ["a", "g"])], gemini=5.0)]))
        self.assertIn("E5", codes(r))

    def test_two_paired_arms_in_one_pool_would_count_the_budget_twice(self):
        offers = [offer("a", 0.1), offer("b", 0.1)]
        arms = [paired("v1", ["a", "b"]), paired("v2", ["a", "b"])]
        r = bp.check(plan(offers, [stage("s", "selection", 15.0, arms)]))
        self.assertIn("E5", codes(r))

    def test_too_many_eligible_offers_to_enumerate_is_an_error(self):
        offers = [offer(f"o{i}", 0.01) for i in range(25)]
        arms = [paired("v", [o["id"] for o in offers], compare=12, compare_min=2)]
        r = bp.check(plan(offers, [stage("s", "selection", 15.0, arms)]))
        self.assertIn("E1", codes(r))

    def test_enumeration_matches_itertools(self):
        offers = [offer(f"o{i}", 0.3 + i / 10) for i in range(5)]
        arms = [paired("v", [o["id"] for o in offers], compare=3, compare_min=2, minimum=2, available=12)]
        r = bp.check(plan(offers, [stage("s", "selection", 15.0, arms)]))
        arm = r["stages"][0]["arms"][0]
        self.assertEqual(len(arm["sets"]), len(list(combinations(range(5), 3))) + len(list(combinations(range(5), 2))))
        self.assertEqual(arm["sizes"]["3"]["total"], 10)
        self.assertEqual(arm["sizes"]["2"]["total"], 10)


class SetRules(unittest.TestCase):
    def test_compare_one_is_a_single_offer_with_its_rerolls(self):
        arms = [paired("v", ["a"], available=4, minimum=2, compare=1, compare_min=1, rerolls=1)]
        r = bp.check(plan([offer("a", 1.50)], [stage("s", "integration", 10.0, arms)]))
        arm = r["stages"][0]["arms"][0]
        self.assertEqual((arm["sets"][0]["offers"], arm["sets"][0]["cell"], arm["sets"][0]["cells"]), (["a"], "3.00", 2))
        self.assertEqual(codes(r), [])

    def test_two_offers_of_one_candidate_are_never_one_set(self):
        offers = [offer("a5", 0.5, cand="a"), offer("a10", 1.0, cand="a"), offer("b5", 0.5, cand="b")]
        arms = [paired("v", ["a5", "a10", "b5"], compare=2, compare_min=2)]
        r = bp.check(plan(offers, [stage("s", "selection", 15.0, arms)]))
        arm = r["stages"][0]["arms"][0]
        self.assertEqual(sorted(tuple(x["offers"]) for x in arm["sets"]), [("a10", "b5"), ("a5", "b5")])
        self.assertEqual(arm["sizes"]["2"], {"admissible": 2, "total": 2})

    def test_only_one_candidate_leaves_no_set_to_compare(self):
        offers = [offer("a5", 0.5, cand="a"), offer("a10", 1.0, cand="a")]
        r = bp.check(plan(offers, [stage("s", "selection", 15.0, [paired("v", ["a5", "a10"])])]))
        self.assertIn("E5", codes(r))

    def test_gpu_fixed_arm_is_checked_against_its_own_line_without_a_paired_arm(self):
        offers = [offer("g1", 1.0, pool="gpu")]
        st = stage("s", "screening", 1.0, [fixed("v", 3, ["g1"])], gpu=2.0)
        r = bp.check(plan(offers, [st]))
        self.assertEqual(r["stages"][0]["pools"]["gpu"], {"worst": "3.00", "line": "1.70", "hard_stop": "1.90", "cap": "2.00"})
        self.assertIn("E4", codes(r))
        self.assertIn("gpu: fixed worst case 3.00, line 1.70", bp.render(r))


class ConfirmationRules(unittest.TestCase):
    def _conf(self, available, held_out=True, cap=11.0, usd=1.50, minimum=3):
        offers = [offer("a", usd), offer("b", usd)]
        arms = [paired("v", ["a", "b"], available=available, minimum=minimum, held_out=held_out)]
        return bp.check(plan(offers, [stage("s3", "confirmation", cap, arms)]))

    def test_six_held_out_fixtures_cannot_report_a_clear_difference(self):
        r = self._conf(6)
        self.assertIn("E6", codes(r))
        msg = [e for e in r["errors"] if e.startswith("E6")][0]
        self.assertIn("6", msg)
        self.assertIn("8", msg)

    def test_cap_eleven_with_three_dollar_cells_funds_three_cells(self):
        r = self._conf(6)
        arm = r["stages"][0]["arms"][0]
        self.assertEqual((arm["budget"], arm["sets"][0]["cell"], arm["sets"][0]["cells"]), ("9.35", "3.00", 3))

    def test_confirmation_must_be_held_out(self):
        r = self._conf(12, held_out=False, cap=40.0, usd=0.5, minimum=8)
        self.assertIn("E6", codes(r))

    def test_confirmation_that_funds_fewer_than_min_pairs_is_direction_only(self):
        r = self._conf(12, cap=11.0, usd=1.50, minimum=3)        # 3 cells admissible, 8 needed for a clear result
        self.assertNotIn("E6", codes(r))
        self.assertTrue(any(g.startswith("G4") and "direction only" in g for g in r["gates"]))
        self.assertFalse(r["runnable"])

    def test_confirmation_that_funds_enough_pairs_has_no_g4(self):
        r = self._conf(12, cap=40.0, usd=0.5, minimum=8)
        self.assertEqual([g for g in r["gates"] if g.startswith("G4")], [])
        self.assertEqual(r["errors"], [])

    def test_confirmation_without_a_paired_arm_is_an_error(self):
        r = bp.check(plan([offer("a", 0.5)], [stage("s3", "confirmation", 11.0, [fixed("v", 2, ["a"])])]))
        self.assertIn("E6", codes(r))


class StructureRules(unittest.TestCase):
    def test_unknown_key_in_each_place_is_refused(self):
        for path in (("extra",), ("rules", "x"), ("offers", 0, "x"), ("stages", 0, "x"), ("stages", 0, "arms", 0, "x"),
                     ("model_assisted", "x"), ("stages", 0, "caps", "x")):
            p = good()
            node = p
            for k in path[:-1]:
                node = node[k]
            node[path[-1]] = 1
            self.assertIn("E1", codes(bp.check(p)), path)

    def test_schema_and_status_values(self):
        p = good()
        p["schema"] = "other"
        self.assertIn("E1", codes(bp.check(p)))
        p = good()
        p["status"] = "maybe"
        self.assertIn("E1", codes(bp.check(p)))
        self.assertIn("E1", codes(bp.check([])))

    def test_duplicate_ids(self):
        p = good()
        p["offers"].append(offer("a", 0.1))
        self.assertIn("E1", codes(bp.check(p)))
        p = good()
        p["stages"].append(copy.deepcopy(p["stages"][0]))
        self.assertIn("E1", codes(bp.check(p)))
        p = good()
        p["stages"][0]["arms"].append(fixed("v", 1, ["a"]))
        self.assertIn("E1", codes(bp.check(p)))

    def test_an_arm_naming_a_missing_offer_and_an_offer_in_a_missing_pool(self):
        p = good()
        p["stages"][0]["arms"][0]["offers"].append("zzz")
        self.assertIn("E1", codes(bp.check(p)))
        p = good()
        p["offers"][0]["pool"] = "elsewhere"
        self.assertIn("E1", codes(bp.check(p)))
        p = good()
        p["stages"][0]["caps"]["elsewhere"] = 1.0
        self.assertIn("E1", codes(bp.check(p)))

    def test_rule_values(self):
        for k, v in (("hard_stop_share", 0.80), ("hard_stop_share", 1.01), ("plan_share", 0.0), ("plan_share", 1.5),
                     ("alpha", 0), ("alpha", 1), ("min_pairs_clear", 0), ("max_unit_quote", -1)):
            p = good()
            p["rules"][k] = v
            self.assertIn("E1", codes(bp.check(p)), (k, v))
        p = good()
        del p["rules"]["alpha"]
        self.assertIn("E1", codes(bp.check(p)))

    def test_bad_numbers_and_booleans_are_refused(self):
        for bad in (-1.0, "1.0", True, None, float("nan"), float("inf")):
            p = good()
            p["offers"][0]["usd"] = bad
            self.assertIn("E1", codes(bp.check(p)), bad)
        p = good()
        p["stages"][0]["arms"][0]["fixtures"] = 2.5
        self.assertIn("E1", codes(bp.check(p)))
        p = good()
        p["stages"][0]["arms"][0]["rerolls"] = True
        self.assertIn("E1", codes(bp.check(p)))

    def test_paired_bounds(self):
        offers = [offer("a", 0.1), offer("b", 0.1)]
        for kw in ({"compare": 3}, {"compare_min": 3}, {"compare_min": 0}, {"minimum": 0}):
            arms = [paired("v", ["a", "b"], **kw)]
            r = bp.check(plan(offers, [stage("s", "selection", 15.0, arms)]))
            self.assertIn("E1", codes(r), kw)

    def test_pools_must_add_up_to_the_total_cap(self):
        p = good()
        p["total_cap"] = 74.99
        self.assertIn("E2", codes(bp.check(p)))

    def test_stage_caps_may_not_exceed_a_pool(self):
        p = plan([offer("a", 0.1)], [stage("s1", "screening", 30.0, [fixed("v", 1, ["a"])]),
                                     stage("s2", "selection", 20.01, [fixed("v", 1, ["a"])])])
        self.assertIn("E2", codes(bp.check(p)))
        p["stages"][1]["caps"]["runway"] = 20.0
        self.assertNotIn("E2", codes(bp.check(p)))

    def test_unit_quote_above_the_maximum(self):
        p = plan([offer("a", 2.51), offer("b", 2.50)],
                 [stage("s", "screening", 40.0, [fixed("v", 1, ["a", "b"])])])
        r = bp.check(p)
        self.assertTrue(any(e.startswith("E3") and "'a'" in e for e in r["errors"]))
        self.assertFalse(any(e.startswith("E3") and "'b'" in e for e in r["errors"]))

    def test_unit_quote_above_the_maximum_only_matters_if_an_arm_uses_it(self):
        p = plan([offer("a", 0.5), offer("big", 9.0)], [stage("s", "screening", 20.0, [fixed("v", 1, ["a"])])])
        self.assertNotIn("E3", codes(bp.check(p)))

    def test_model_assisted_needs_an_authoriser(self):
        p = good()
        p["model_assisted"] = {"enabled": True, "authorised_by": None, "note": "x"}
        self.assertIn("E7", codes(bp.check(p)))
        p["model_assisted"]["authorised_by"] = ""
        self.assertIn("E7", codes(bp.check(p)))
        p["model_assisted"]["authorised_by"] = "owner, 17 Dec 2026"
        self.assertNotIn("E7", codes(bp.check(p)))


class GateRules(unittest.TestCase):
    def test_draft_status_is_a_gate_not_an_error(self):
        r = bp.check(plan([offer("a", 0.6)], [stage("s", "screening", 20.0, [fixed("v", 2, ["a"])])], status="draft"))
        self.assertEqual(r["errors"], [])
        self.assertTrue(any(g.startswith("G1") for g in r["gates"]))
        self.assertFalse(r["runnable"])
        self.assertIn("arithmetic: ok", bp.render(r))
        self.assertIn("runnable: no", bp.render(r))

    def test_unverified_basis_and_unsupported_offers_are_listed_only_if_used(self):
        offers = [offer("a", 0.6, basis="draft"), offer("b", 0.6, supported="unknown"),
                  offer("c", 0.6, basis="unknown", supported="no"), offer("unused", 0.6, basis="draft")]
        r = bp.check(plan(offers, [stage("s", "screening", 20.0, [fixed("v", 1, ["a", "b", "c"])])]))
        g2 = [g for g in r["gates"] if g.startswith("G2")]
        self.assertEqual(len(g2), 3)
        joined = " ".join(g2)
        self.assertNotIn("unused", joined)
        self.assertEqual(r["errors"], [])
        self.assertFalse(r["runnable"])

    def test_offers_used_by_paired_arms_count_as_used(self):
        offers = [offer("a", 0.2, basis="draft"), offer("b", 0.2)]
        r = bp.check(plan(offers, [stage("s", "selection", 15.0, [paired("v", ["a", "b"])])]))
        self.assertTrue(any(g.startswith("G2") and "'a'" in g for g in r["gates"]))


class Determinism(unittest.TestCase):
    def test_same_plan_same_output_and_key_order_does_not_matter(self):
        offers = [offer("o1", 1.0), offer("o2", 0.72), offer("a", 0.785), offer("b", 0.785)]
        arms = [fixed("video", 3, ["o1", "o2"]), paired("pv", ["a", "b"])]
        p = plan(offers, [stage("stage1", "screening", 17.0, arms), stage("stage0", "selection", 15.0, [])])
        first = bp.render(bp.check(p))
        self.assertEqual(first, bp.render(bp.check(p)))
        shuffled = json.loads(json.dumps(p, sort_keys=True))
        shuffled["offers"] = list(reversed(shuffled["offers"]))
        shuffled["stages"] = list(reversed(shuffled["stages"]))
        self.assertEqual(first, bp.render(bp.check(shuffled)))
        self.assertEqual(json.dumps(bp.check(p), sort_keys=True), json.dumps(bp.check(shuffled), sort_keys=True))

    def test_check_does_not_change_its_input(self):
        p = good()
        before = copy.deepcopy(p)
        bp.check(p)
        self.assertEqual(p, before)


class SignTest(unittest.TestCase):
    KNOWN = ((6, 0, "0.03125"), (8, 0, "0.0078125"), (8, 1, "0.0390625"), (9, 1, "0.021484375"),
             (10, 2, "0.03857421875"), (12, 4, "0.076812744140625"), (13, 3, "0.021270751953125"))

    def test_known_values(self):
        for w, l, p in self.KNOWN:
            self.assertEqual(bp.sign_test_p(w, l), Fraction(p), (w, l))
            self.assertEqual(float(bp.sign_test_p(w, l)), float(p))

    def test_symmetric_one_at_equal_counts_never_above_one(self):
        for n in range(0, 41):
            for w in range(0, n + 1):
                p = bp.sign_test_p(w, n - w)
                self.assertEqual(p, bp.sign_test_p(n - w, w))
                self.assertLessEqual(p, 1)
                self.assertGreater(p, 0)
                if 2 * w == n:
                    self.assertEqual(p, 1)

    def test_no_pairs_gives_one(self):
        self.assertEqual(bp.sign_test_p(0, 0), 1)

    def test_monotone_in_the_margin(self):
        for n in range(1, 31):
            ps = [bp.sign_test_p(w, n - w) for w in range((n + 1) // 2, n + 1)]
            self.assertEqual(ps, sorted(ps, reverse=True))

    def test_negative_counts_are_refused(self):
        with self.assertRaises(ValueError):
            bp.sign_test_p(-1, 3)

    def test_min_wins_known_values(self):
        for n, w in ((0, None), (1, None), (5, None), (6, 6), (8, 8), (9, 8), (10, 9), (12, 10), (16, 13)):
            self.assertEqual(bp.min_wins(n), w, n)

    def test_min_wins_agrees_with_a_brute_force_scan(self):
        for alpha in (0.05, 0.01, 0.10):
            a = Fraction(str(alpha))
            for n in range(0, 41):
                brute = None
                for w in range(n + 1):
                    if w < n - w:
                        continue              # a side with fewer wins is the loser of the pair, not the leader
                    p = min(Fraction(1), Fraction(2 * sum(comb(n, k) for k in range(w, n + 1)), 2 ** n))
                    if p < a:
                        brute = w
                        break
                self.assertEqual(bp.min_wins(n, alpha), brute, (n, alpha))


class WilsonHolmCost(unittest.TestCase):
    def test_wilson_known_value(self):
        lo, hi = bp.wilson(8, 8, 1.6448536269514722)
        self.assertAlmostEqual(lo, 0.74728, places=4)       # hand-computed Wilson lower bound for 8 of 8
        self.assertAlmostEqual(hi, 1.0, places=9)
        lo, hi = bp.wilson(5, 10, 1.959963984540054)
        self.assertAlmostEqual(lo, 0.2366, places=3)
        self.assertAlmostEqual(hi, 0.7634, places=3)

    def test_wilson_without_pairs_is_everything(self):
        self.assertEqual(bp.wilson(0, 0, 1.64), (0.0, 1.0))

    def test_wilson_stays_inside_zero_one_and_contains_the_share(self):
        for n in range(1, 30):
            for k in range(n + 1):
                lo, hi = bp.wilson(k, n, 1.6448536269514722)
                self.assertTrue(0.0 <= lo <= k / n <= hi <= 1.0, (k, n))

    def test_holm_adjusts_step_down(self):
        out = bp.holm({"x": 0.01, "y": 0.04, "z": 0.03})
        self.assertAlmostEqual(out["x"], 0.03)
        self.assertAlmostEqual(out["z"], 0.06)
        self.assertAlmostEqual(out["y"], 0.06)       # 1 x 0.04, held up to the step before it

    def test_holm_is_monotone_and_never_above_one(self):
        out = bp.holm({"a": 0.5, "b": 0.6, "c": 0.9})
        self.assertTrue(all(0 <= v <= 1 for v in out.values()))
        self.assertLessEqual(out["a"], out["b"])
        self.assertLessEqual(out["b"], out["c"])
        self.assertEqual(bp.holm({}), {})

    def test_cost_per_accepted_second(self):
        self.assertEqual(bp.cost_per_accepted_second(1.20, 0.30, 3), Decimal("0.5"))
        self.assertEqual(bp.cost_per_accepted_second(Decimal("0.1"), Decimal("0.2"), 3), Decimal("0.1"))
        self.assertEqual(bp.cost_per_accepted_second(1, 0, Decimal("0.3")), Decimal("3.333334"))   # rounded up

    def test_nothing_accepted_is_none_never_zero_or_infinity(self):
        self.assertIsNone(bp.cost_per_accepted_second(5.0, 1.0, 0))
        self.assertIsNone(bp.cost_per_accepted_second(0, 0, 0))

    def test_negative_inputs_raise(self):
        for args in ((-0.1, 0, 1), (0, -0.1, 1), (1, 1, -1)):
            with self.assertRaises(ValueError):
                bp.cost_per_accepted_second(*args)


class Verdicts(unittest.TestCase):
    def v(self, w, l, t=0, **kw):
        kw.setdefault("held_out", True)
        kw.setdefault("rater", "human")
        return bp.verdict(w, l, t, **kw)

    def test_clear_difference_needs_human_held_out_enough_pairs_and_small_p(self):
        r = self.v(8, 0)
        self.assertEqual((r["verdict"], r["leader"], r["n"], r["ties"]), ("clear_difference", "a", 8, 0))
        self.assertEqual(r["p"], 0.0078125)
        self.assertEqual(self.v(0, 8)["leader"], "b")
        self.assertEqual(self.v(0, 8)["verdict"], "clear_difference")

    def test_six_of_six_has_a_small_p_but_is_too_few_pairs(self):
        r = self.v(6, 0)
        self.assertEqual(r["p"], 0.03125)
        self.assertEqual(r["verdict"], "no_clear_difference")
        self.assertIn("too few", r["reason"])

    def test_p_not_below_alpha(self):
        r = self.v(6, 3)
        self.assertEqual(r["verdict"], "no_clear_difference")
        self.assertIn("not below", r["reason"])

    def test_not_held_out_is_exploratory_only(self):
        r = self.v(16, 0, held_out=False)
        self.assertEqual(r["verdict"], "no_clear_difference")
        self.assertIn("exploratory", r["reason"])

    def test_model_assisted_can_be_clear_but_is_always_labelled(self):
        r = self.v(16, 0, rater="model-assisted")
        self.assertEqual(r["verdict"], "clear_difference")
        self.assertEqual(r["claim"], "AI-assessed preference (not human preference)")
        self.assertEqual(self.v(8, 0)["claim"], "human preference")
        self.assertNotIn("never establish", r["reason"])
        r = self.v(16, 0, rater="model-assisted", held_out=False)
        self.assertEqual(r["verdict"], "no_clear_difference")
        self.assertIn("exploratory", r["reason"])
        self.assertEqual(self.v(6, 0, rater="model-assisted")["verdict"], "no_clear_difference")

    def test_ties_are_reported_and_excluded_from_n(self):
        r = self.v(8, 0, 5)
        self.assertEqual((r["n"], r["ties"], r["verdict"]), (8, 5, "clear_difference"))

    def test_equal_counts_have_no_leader(self):
        r = self.v(5, 5)
        self.assertIsNone(r["leader"])
        self.assertEqual(r["p"], 1.0)

    def test_no_pairs_at_all(self):
        r = self.v(0, 0, 4)
        self.assertEqual((r["verdict"], r["n"], r["ties"]), ("no_clear_difference", 0, 4))
        self.assertEqual(r["wilson90"], [0.0, 1.0])

    def test_interval_is_the_90_percent_wilson_for_the_win_share(self):
        r = self.v(8, 0)
        self.assertEqual(r["wilson90"], list(bp.wilson(8, 8, bp.Z90)))
        self.assertAlmostEqual(bp.Z90, 1.6448536269514722, places=12)

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            self.v(1, 1, rater="robot")
        with self.assertRaises(ValueError):
            self.v(-1, 1)

    def test_threshold_arguments_are_honoured(self):
        self.assertEqual(self.v(6, 0, min_pairs=6)["verdict"], "clear_difference")
        self.assertEqual(self.v(8, 0, alpha=0.001)["verdict"], "no_clear_difference")

    def test_combine_human_stands_with_the_ai_arm_attached_not_pooled(self):
        h, m = self.v(9, 1), self.v(7, 1, rater="model-assisted")
        c = bp.combine(h, m)
        self.assertEqual((c["verdict"], c["leader"], c["claim"]), ("clear_difference", "a", "human preference"))
        self.assertEqual(c["model_assisted"], m)
        self.assertEqual(c["n"], 10)             # the human arm's own n, not 10 + 8

    def test_combine_opposite_leaders_with_either_clear_cancel(self):
        for h, m in ((self.v(9, 1), self.v(1, 7, rater="model-assisted")),     # human clear
                     (self.v(4, 3), self.v(0, 9, rater="model-assisted")),     # only the AI arm clear
                     (self.v(9, 1), self.v(0, 12, rater="model-assisted"))):   # both clear
            c = bp.combine(h, m)
            self.assertEqual(c["verdict"], "no_clear_difference")
            self.assertEqual(c["reason"], "the human and the AI-assessed arms point in opposite directions")

    def test_combine_opposite_leaders_neither_clear_stays_as_the_human_verdict(self):
        c = bp.combine(self.v(3, 2), self.v(1, 2, rater="model-assisted"))
        self.assertEqual(c["verdict"], "no_clear_difference")
        self.assertNotIn("opposite", c["reason"])

    def test_combine_without_a_human_verdict_returns_the_ai_one_labelled(self):
        m = self.v(8, 0, rater="model-assisted")
        c = bp.combine(None, m)
        self.assertEqual((c["verdict"], c["human_ratings"], c["claim"]),
                         ("clear_difference", "none", "AI-assessed preference (not human preference)"))

    def test_combine_with_neither(self):
        c = bp.combine(None, None)
        self.assertEqual((c["verdict"], c["reason"]), ("no_clear_difference", "no ratings"))

    def test_combine_never_adds_the_counts(self):
        c = bp.combine(self.v(4, 4), self.v(8, 0, rater="model-assisted"))
        self.assertEqual(c["verdict"], "no_clear_difference")
        self.assertEqual(c["n"], 8)
        self.assertEqual(c["model_assisted"]["n"], 8)

    def test_the_two_rules_of_the_reviewed_draft_no_longer_conflict(self):
        # six wins in six: p = 0.03125 < 0.05, yet the plan's own minimum of eight non-tied pairs refuses it
        self.assertLess(bp.sign_test_p(6, 0), Fraction(5, 100))
        self.assertEqual(self.v(6, 0)["verdict"], "no_clear_difference")
        self.assertEqual(bp.min_wins(8), 8)


class InputDomains(unittest.TestCase):
    """Malformed caller input must be refused, never turned into a verdict or a figure (supervisor finding C-031)."""

    def test_the_reported_case_is_refused(self):
        # verdict(0, 0, 0, held_out=True, alpha=2, min_pairs=-1) once returned clear_difference with no leader
        with self.assertRaises(ValueError):
            bp.verdict(0, 0, 0, held_out=True, rater="human", alpha=2, min_pairs=-1)

    def test_verdict_refuses_alpha_outside_the_open_interval(self):
        for bad in (0, 1, 2, -0.05, 1.0, 0.0, float("nan"), float("inf"), True, False, "0.05", None,
                    Decimal("NaN"), Fraction(3, 2)):
            with self.subTest(alpha=bad), self.assertRaises(ValueError):
                bp.verdict(10, 0, 0, held_out=True, rater="human", alpha=bad)

    def test_verdict_refuses_min_pairs_below_one_or_not_whole(self):
        for bad in (0, -1, True, False, 8.0, "8", None):
            with self.subTest(min_pairs=bad), self.assertRaises(ValueError):
                bp.verdict(10, 0, 0, held_out=True, rater="human", min_pairs=bad)

    def test_verdict_refuses_held_out_that_is_not_a_bool(self):
        for bad in (1, 0, "yes", "no", None, [True]):
            with self.subTest(held_out=bad), self.assertRaises(ValueError):
                bp.verdict(10, 0, 0, held_out=bad, rater="human")

    def test_no_valid_input_names_a_tie_or_an_empty_table_clear(self):
        for alpha in (0.05, 0.5, 0.999999, Fraction(999, 1000)):
            for n in range(0, 13):
                for w in range(0, n + 1):
                    r = bp.verdict(w, n - w, 0, held_out=True, rater="human", alpha=alpha, min_pairs=1)
                    if r["verdict"] == "clear_difference":
                        self.assertIsNotNone(r["leader"], (alpha, w, n))
                        self.assertGreaterEqual(r["n"], 1)
                        self.assertLess(r["p"], float(alpha))

    def test_reviewed_defaults_are_unchanged(self):
        import inspect
        sig = inspect.signature(bp.verdict)
        self.assertEqual(sig.parameters["alpha"].default, 0.05)
        self.assertEqual(sig.parameters["min_pairs"].default, 8)
        self.assertEqual(bp.verdict(8, 0, 0, held_out=True, rater="human")["verdict"], "clear_difference")
        self.assertEqual(bp.verdict(7, 0, 0, held_out=True, rater="human")["verdict"], "no_clear_difference")

    def test_accepted_alpha_types_agree(self):
        ref = bp.verdict(9, 1, 0, held_out=True, rater="human", alpha=0.05)["verdict"]
        for a in (Decimal("0.05"), Fraction(1, 20)):
            self.assertEqual(bp.verdict(9, 1, 0, held_out=True, rater="human", alpha=a)["verdict"], ref)
        self.assertEqual(bp.min_wins(10, Fraction(1, 20)), bp.min_wins(10, 0.05))

    def test_min_wins_refuses_bad_input(self):
        for n, alpha in ((-1, 0.05), (True, 0.05), (8.0, 0.05), (8, 0), (8, 1), (8, 2), (8, float("nan")), (8, True)):
            with self.subTest(n=n, alpha=alpha), self.assertRaises(ValueError):
                bp.min_wins(n, alpha)

    def test_wilson_refuses_bad_input(self):
        for k, n, z in ((5, 4, 1.6), (-1, 4, 1.6), (1, -4, 1.6), (True, 4, 1.6), (1.0, 4, 1.6), (1, 4, 0), (1, 4, -1.6),
                        (1, 4, float("nan")), (1, 4, float("inf")), (1, 4, True), (1, 4, "1.6")):
            with self.subTest(k=k, n=n, z=z), self.assertRaises(ValueError):
                bp.wilson(k, n, z)

    def test_holm_refuses_bad_p_values(self):
        for bad in ({"a": -0.1}, {"a": 1.1}, {"a": float("nan")}, {"a": True}, {"a": "0.01"}, {"a": None}, [0.01, 0.02]):
            with self.subTest(p=bad), self.assertRaises(ValueError):
                bp.holm(bad)
        self.assertEqual(bp.holm({}), {})
        self.assertEqual(bp.holm({"a": 0, "b": 1}), {"a": 0, "b": 1})

    def test_cost_refuses_bad_input(self):
        for g, c, s in ((-1, 0, 10), (1, -1, 10), (1, 0, -10), (float("nan"), 0, 10), (1, 0, float("inf")),
                        (True, 0, 10), ("1", 0, 10), (1, None, 10), (Decimal("Infinity"), 0, 10)):
            with self.subTest(g=g, c=c, s=s), self.assertRaises(ValueError):
                bp.cost_per_accepted_second(g, c, s)
        self.assertIsNone(bp.cost_per_accepted_second(1, 0, 0))

    def test_combine_refuses_a_hand_made_clear_verdict_without_a_leader(self):
        ok = bp.verdict(10, 0, 0, held_out=True, rater="human")
        for bad in ({"verdict": "clear_difference", "leader": None}, {"verdict": "win", "leader": "a"},
                    {"verdict": "clear_difference", "leader": "c"}, {"leader": "a"}, "clear_difference", 1):
            with self.subTest(arm=bad), self.assertRaises(ValueError):
                bp.combine(bad, None)
            with self.subTest(arm=bad, side="model"), self.assertRaises(ValueError):
                bp.combine(ok, bad)

    def test_cli_refuses_the_reported_flags_and_prints_no_verdict(self):
        cases = (("--alpha", "2", "--min-pairs", "-1"), ("--alpha", "2"), ("--min-pairs", "0"), ("--alpha", "nan"),
                 ("--alpha", "0"), ("--alpha", "1"))
        for extra in cases:
            buf = io.StringIO()
            with self.subTest(extra=extra), redirect_stdout(buf):
                rc = cli.main(["bench-plan", "verdict", "--wins", "0", "--losses", "0", "--rater", "human",
                               "--held-out", *extra])
            self.assertEqual(rc, 1, extra)
            self.assertIn("FAIL", buf.getvalue())
            self.assertNotIn("clear_difference", buf.getvalue())


class Cli(unittest.TestCase):
    def run_cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(list(argv))
        return rc, buf.getvalue()

    def write(self, p):
        d = tempfile.mkdtemp()
        f = Path(d) / "plan.json"
        f.write_text(json.dumps(p), encoding="utf-8")
        return str(f)

    def test_check_exit_codes(self):
        rc, out = self.run_cli("bench-plan", "check", "--plan", self.write(good()))
        self.assertEqual(rc, 0)
        self.assertIn("runnable: yes", out)
        draft = good()
        draft["status"] = "draft"
        rc, out = self.run_cli("bench-plan", "check", "--plan", self.write(draft))
        self.assertEqual(rc, 0)
        self.assertIn("runnable: no", out)
        bad = plan([offer("a", 5.0)], [stage("s", "screening", 2.0, [fixed("v", 1, ["a"])])])
        rc, out = self.run_cli("bench-plan", "check", "--plan", self.write(bad))
        self.assertEqual(rc, 1)
        self.assertIn("arithmetic: wrong", out)

    def test_check_json_parses_and_is_sorted(self):
        rc, out = self.run_cli("bench-plan", "check", "--plan", self.write(good()), "--json")
        self.assertEqual(rc, 0)
        doc = json.loads(out)
        self.assertEqual(sorted(doc), ["arithmetic", "errors", "gates", "runnable", "stages"])
        self.assertEqual(out.strip(), json.dumps(doc, sort_keys=True, indent=2))

    def test_unreadable_plan_is_exit_one(self):
        d = tempfile.mkdtemp()
        rc, out = self.run_cli("bench-plan", "check", "--plan", str(Path(d) / "missing.json"))
        self.assertEqual(rc, 1)
        bad = Path(d) / "bad.json"
        bad.write_text("{", encoding="utf-8")
        rc, out = self.run_cli("bench-plan", "check", "--plan", str(bad))
        self.assertEqual(rc, 1)

    def test_verdict_prints(self):
        rc, out = self.run_cli("bench-plan", "verdict", "--wins", "8", "--losses", "0", "--ties", "2",
                               "--rater", "human", "--held-out")
        self.assertEqual(rc, 0)
        self.assertIn("clear_difference", out)
        self.assertIn("leader: a", out)
        rc, out = self.run_cli("bench-plan", "verdict", "--wins", "8", "--losses", "0", "--rater", "human")
        self.assertIn("no_clear_difference", out)
        self.assertIn("exploratory", out)

    def test_commands_make_no_network_or_provider_call(self):
        import socket
        real = socket.socket.connect

        def refuse(*a, **k):
            raise AssertionError("bench-plan opened a connection")
        socket.socket.connect = refuse
        try:
            self.run_cli("bench-plan", "check", "--plan", self.write(good()))
            self.run_cli("bench-plan", "verdict", "--wins", "1", "--losses", "1", "--rater", "human")
        finally:
            socket.socket.connect = real


class RealPlan(unittest.TestCase):
    def find(self):
        for p in Path(__file__).resolve().parents:
            if (p / "docs" / "media-studio").is_dir():
                return p / "docs" / "media-studio" / "stack" / "benchmark-plan.json"
        return None

    def test_the_principals_plan_has_no_errors(self):
        path = self.find()
        if path is None or not path.is_file():
            self.skipTest("docs/media-studio/stack/benchmark-plan.json does not exist yet (the principal adds it)")
        r = bp.check(json.loads(path.read_text(encoding="utf-8")))
        self.assertEqual(r["errors"], [], "\n".join(r["errors"]))


if __name__ == "__main__":
    unittest.main()
