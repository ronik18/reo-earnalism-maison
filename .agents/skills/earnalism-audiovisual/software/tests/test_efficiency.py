"""Offline negative and routing controls. No fixtures below grant live model authority."""
import unittest
from unittest.mock import patch
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from eav import efficiency as e

H = "a" * 64
J = "b" * 64
PINS = dict(contract=H, source=J, media=J, procedure=H, captions=H, mix=J, rubric=H)


def job(task="inventory", **kwargs):
    return e.packet("example", kwargs.pop("profile", "earth-flagship"), "review",
                    task, "maker", kwargs.pop("inputs", PINS), **kwargs)


def fixture(j, name="economical", tier="mid_model", cost=1):
    r = dict(status="qualified", id=name, model=name + "-version", tier=tier,
             task=j["task"], profile=j["profile"], language=j["language"], units_per_accept=cost,
             procedure=H, rubric=H, plan=H, blind_results=J, noninferiority="c"*64, review="d"*64, noninferior=True,
             held_out="e"*64, held_out_cases=8, ledger="f"*64, served_model=name + "-version",
             provider="fixture", effort="medium", unit="compute", hard_failures=0, material_misses=0,
             capabilities=sorted(e.MEDIA.get(j["task"], ())), capability_test=H)
    runtime = dict(model=r["model"], effort=r["effort"], provider=r["provider"], actor="critic",
                   opened_sha256=J, opened_mix=J, opened_captions=H, packet=j["dedupe_key"], included_only=True, available=True,
                   cash_fallback=False, paid_api=False, capabilities=list(r["capabilities"]),
                   regression=False, capability_test=H)
    return r, runtime


def simulate(j, *pairs, **kw):
    pins = frozenset(e.digest(r) for r, _ in pairs)
    return e.select(j, [r for r, _ in pairs], {r["id"]: live for r, live in pairs}, verified=pins, **kw)


class EfficiencyTests(unittest.TestCase):
    def test_six_profiles_are_isolated(self):
        packets = [job("encode", profile=p) for p in e.intelligence.PROFILES]
        self.assertEqual(6, len({j["dedupe_key"] for j in packets}))
        self.assertTrue(all(r["action"] == "SCRIPT" for r in e.plan(packets, {})))

    def test_no_publication_or_acceptance(self):
        for task in ("publish", "final_acceptance", "release", "spend", "unknown"):
            with self.assertRaises(ValueError):
                job(task)

    def test_cached_script_requires_actual_output(self):
        j = job()
        k = j["work_key"]
        with TemporaryDirectory() as root:
            file = Path(root) / "index"
            file.write_bytes(b"first")
            cache = {k: dict(work_key=k, path=file, sha256=e.file_pin(file), result="passed")}
            self.assertEqual(["REUSE", "DEFER"], [x["action"] for x in e.plan([j, j], cache)])
            self.assertEqual("DEFER", e.plan([j], cache, [k])[0]["action"])
            for field in ("source", "procedure", "contract", "media", "captions", "mix", "rubric"):
                fresh = job(inputs={**PINS, field: "c" * 64})
                self.assertEqual("SCRIPT", e.plan([fresh], cache)[0]["action"])
            file.write_bytes(b"changed")
            self.assertEqual("SCRIPT", e.plan([j], cache)[0]["action"])
            file.unlink()
            self.assertEqual("SCRIPT", e.plan([j], cache)[0]["action"])

    def test_cli_never_trusts_self_attested_cache(self):
        j = job("test")
        spec = {k: j[k] for k in ("title", "profile", "task", "stage", "maker", "inputs")}
        with TemporaryDirectory() as directory:
            out = Path(directory) / "failed"
            out.write_text("FAILED 3 tests")
            key = j["work_key"]
            cache = {key: dict(work_key=key, path=str(out), sha256=e.file_pin(out), result="passed")}
            request = dict(action="plan", jobs=[spec], cache=cache)
            run = subprocess.run([sys.executable, "-B", "-m", "eav.efficiency"],
                                 input=json.dumps(request), cwd=Path(__file__).resolve().parents[1],
                                 capture_output=True, text=True)
            self.assertEqual(2, run.returncode)
            self.assertEqual("HOLD", json.loads(run.stdout)["action"])

    def test_live_state_cannot_be_cached(self):
        for name in ("monitor", "source_fetch_and_hash"):
            j = job(name)
            k = j["work_key"]
            cache = {k: dict(work_key=k, path=__file__, sha256=e.file_pin(__file__), result="passed")}
            self.assertEqual("SCRIPT", e.plan([j], cache)[0]["action"])

    def test_two_makers_one_assignment(self):
        first = job()
        other = e.packet("example", first["profile"], "review", "inventory", "second", PINS)
        self.assertNotEqual(first["dedupe_key"], other["dedupe_key"])
        k = first["work_key"]
        self.assertEqual(k, other["work_key"])
        self.assertEqual("DEFER", e.plan([first, other], {})[1]["action"])
        self.assertEqual("DEFER", e.select(other, busy=[k])["action"])
        cache = {k: dict(work_key=k, path=__file__, sha256=e.file_pin(__file__), result="passed")}
        self.assertEqual("REUSE", e.plan([other], cache)[0]["action"])

    def test_no_cached_acceptance(self):
        j = job("whole_film_review")
        self.assertEqual("HOLD", e.plan([j], {j["work_key"]: {"result": "passed"}})[0]["action"])
        with self.assertRaises(ValueError):
            job("whole_film_review", inputs={k: v for k, v in PINS.items() if k != "mix"})

    def test_lesson_is_not_a_default_or_a_blind_answer(self):
        with self.assertRaises(ValueError):
            job(lessons=["PI-0014"])
        j = job()
        j["instructions"] = [{"id": "PI-0014", "statement": "fabricated promotion"}]
        j["dedupe_key"] = e.digest({k: v for k, v in j.items() if k != "dedupe_key"})
        with self.assertRaises(ValueError):
            e.select(j)
        with self.assertRaises(ValueError):
            job(lessons=list(range(7)))

    def test_nomination_does_not_qualify(self):
        j = job("implementation")
        r, runtime = fixture(j)
        self.assertEqual("HOLD", e.select(j, [r], {r["id"]: runtime})["action"])
        self.assertEqual("HOLD", simulate(j, (dict(r, material_misses=1), runtime))["action"])
        self.assertEqual("HOLD", simulate(j, (dict(r, hard_failures=1), runtime))["action"])
        self.assertEqual("HOLD", simulate(j, (dict(r, noninferior=False), runtime))["action"])
        self.assertEqual("HOLD", simulate(j, (dict(r, blind_results=""), runtime))["action"])

    def test_price_order_and_failover(self):
        j = job("classification")
        low = fixture(j, "first", "cheap_model", 1)
        second = fixture(j, "second", "mid_model", 2)
        self.assertEqual("first", simulate(j, second, low)["reason"])
        low[1]["available"] = False
        self.assertEqual("second", simulate(j, second, low)["reason"])
        second[1]["available"] = False
        self.assertEqual("HOLD", simulate(j, second, low)["action"])

    def test_no_silent_payment_or_unavailable_runtime(self):
        j = job("classification")
        r, live = fixture(j)
        for k, value in (("cash_fallback", True), ("included_only", False), ("paid_api", True),
                         ("actor", "maker"), ("available", False), ("regression", True),
                         ("effort", "max"), ("model", "other-version"), ("packet", H)):
            self.assertEqual("HOLD", simulate(j, (r, {**live, k: value}))["action"], k)

    def test_no_incomparable_or_unmeasured_result(self):
        j = job("classification")
        r, live = fixture(j)
        other = fixture(j, "other")
        self.assertEqual("HOLD", simulate(j, (dict(r, unit="gpu-s"), live), other)["action"])
        self.assertEqual("HOLD", simulate(j, (dict(r, hard_failures=False), live))["action"])

    def test_thin_qualification(self):
        j = job("classification")
        r, live = fixture(j)
        for k, value in (("review", H), ("held_out_cases", 0), ("held_out_cases", True),
                         ("held_out", J), ("served_model", "other"), ("ledger", None),
                         ("units_per_accept", 0), ("unit", "currency")):
            self.assertEqual("HOLD", simulate(j, (dict(r, **{k: value}), live))["action"], k)

    def test_no_lessons_does_not_force_premium(self):
        for task in ("adversarial_code_review", "fact_verification", "shot_spec_authoring", "independent_still_review"):
            j = job(task)
            self.assertEqual("RECOMMEND", simulate(j, fixture(j))["action"])
            r, live = fixture(j)
            prior = dict(r, status="incumbent")
            prior.pop("blind_results")
            result = simulate(j, (prior, live))
            self.assertEqual("INCUMBENT", result["action"])
            self.assertTrue(result["independent_check_required"])
            self.assertTrue(e.result_matches(j, result, dict(live, output_sha256=H), prior,
                                             verified={e.digest(prior)}))
            self.assertEqual("HOLD", simulate(j, (prior, dict(live, paid_api=True)))["action"])
            self.assertEqual("RECOMMEND", simulate(j, (prior, live), fixture(j, "qualified"))["action"])
        self.assertEqual("HOLD", simulate(j, (prior, dict(live, capabilities=[])))["action"])

    def test_incumbent_is_fallback_only_even_when_premium(self):
        for task in ("implementation", "classification", "evidence_collection"):
            j = job(task)
            premium, live = fixture(j, "existing", "premium_model")
            self.assertEqual("HOLD", simulate(j, (premium, live))["action"])
            prior = dict(premium, status="incumbent")
            self.assertEqual("INCUMBENT", simulate(j, (prior, live))["action"])
            self.assertEqual("RECOMMEND", simulate(j, (prior, live), fixture(j, "mid", cost=2))["action"])
            self.assertEqual("HOLD", simulate(j, (prior, dict(live, cash_fallback=True)))["action"])

    def test_lowest_fallback_tier_must_be_unambiguous(self):
        for task in ("implementation", "classification"):
            j = job(task)
            a, b, c = fixture(j, "a"), fixture(j, "b", "premium_model"), fixture(j, "c")
            for r, _ in (a, b, c):
                r["status"] = "incumbent"
            self.assertEqual("a", simulate(j, b, a)["reason"])
            self.assertEqual("HOLD", simulate(j, a, c, b)["action"])
            c[0]["tier"] = "premium_model"
            self.assertEqual("a", simulate(j, a, b, c)["reason"])

    def test_failed_worker_alias_cannot_be_a_fallback(self):
        j = job("implementation")
        r, live = fixture(j, "old")
        prior = dict(r, id="alias", status="incumbent")
        prior.pop("noninferior")
        self.assertEqual("HOLD", simulate(j, (dict(prior, noninferior=False), live))["action"])
        for update in (dict(demoted_by="defect"), dict(hard_failures=1), dict(status="disqualified"),
                       dict(noninferior=False)):
            bad = dict(r, **update)
            self.assertEqual("HOLD", simulate(j, (bad, live), (prior, live))["action"])
        self.assertEqual("HOLD", simulate(j, (r, live), (prior, live), failures=["old"])["action"])
        unrelated = dict(r, task="classification", demoted_by="other")
        self.assertEqual("INCUMBENT", simulate(j, (unrelated, live), (prior, live))["action"])
        self.assertEqual("INCUMBENT", simulate(j, (r, live), (dict(prior, effort="low"),
                         dict(live, effort="low")), failures=["old"])["action"])

    def test_incumbent_identity_is_checked_without_promotion(self):
        j = job("implementation")
        r, live = fixture(j)
        prior = dict(r, status="incumbent")
        decision = simulate(j, (prior, live))
        served = dict(live, output_sha256=H)
        def matches(d, s):
            return e.result_matches(j, d, s, prior, verified={e.digest(prior)})
        self.assertTrue(matches(decision, served))
        for k, wrong in (("model", "other"), ("effort", "max"), ("packet", H), ("paid_api", True),
                         ("provider", "other"), ("actor", "maker"), ("output_sha256", None)):
            self.assertFalse(matches(decision, {**served, k: wrong}), k)
        self.assertFalse(matches(dict(decision, action="RECOMMEND"), served))
        self.assertFalse(matches(dict(decision, independent_check_required=False), served))
        self.assertFalse(e.result_matches(j, decision, served, prior))

    def test_incumbents_can_be_unmeasured_but_known_failures_block(self):
        j = job("classification")
        r, live = fixture(j)
        for field in ("material_misses", "hard_failures"):
            missing = dict(r)
            del missing[field]
            self.assertEqual("HOLD", simulate(j, (missing, live))["action"])
            missing["status"] = "incumbent"
            self.assertEqual("INCUMBENT", simulate(j, (missing, live))["action"])
            for value in (1, -1, False, "0"):
                self.assertEqual("HOLD", simulate(j, ({**missing, field: value}, live))["action"])
        self.assertEqual("INCUMBENT", simulate(j, (dict(r, status="incumbent", material_misses=None,
                                                         hard_failures=None), live))["action"])

    def test_reserved_tasks_stay_reserved_even_with_valid_lessons(self):
        with patch.object(e.intelligence, "load", return_value=[]), patch.object(
                e.intelligence, "query", return_value=[dict(id="fixture")]):
            for task in e.JUDGEMENT:
                j = job(task, lessons=["fixture"])
                mid, live = fixture(j)
                for status in ("qualified", "incumbent"):
                    self.assertEqual("HOLD", simulate(j, (dict(mid, status=status), live))["action"], task)
                self.assertEqual("RECOMMEND", simulate(j, fixture(j, tier="premium_model"))["action"])

    def test_history_follows_the_work_and_counts_by_tier(self):
        j = job("implementation")
        pairs = [fixture(j, key) for key in ("a", "b", "c")] + [fixture(j, "hard", "premium_model", 4)]
        routes = [r for r, live in pairs]
        runtime = {r["id"]: live for r, live in pairs}
        for record in (dict(failures=["a", "b"]), dict(disagreement=True)):
            result = e.plan([j], {}, routes=routes, runtime=runtime, verified=set(map(e.digest, routes)),
                            history={j["work_key"]: record})
            self.assertEqual("hard", result[0]["reason"])

    def test_review_requires_the_opened_mix_and_captions(self):
        j = job("whole_film_review")
        r, live = fixture(j, tier="premium_model")
        for k in ("opened_mix", "opened_captions"):
            self.assertEqual("HOLD", simulate(j, (r, {**live, k: None}))["action"])

    def test_separate_occurrences_of_one_defect(self):
        truth = {"case": dict(input=J, required=["mask", "mask"])}
        resp = {"case": dict(input=J, detected=["mask"], hard_failure=False)}
        self.assertEqual(["case"], e.screen(truth, resp)["misses"])

    def test_escalation_never_authorizes_a_retry(self):
        j = job("implementation")
        normal = fixture(j)
        premium = fixture(j, "specialist", "premium_model", 9)
        self.assertEqual("HOLD", simulate(j, premium)["action"])
        self.assertEqual("specialist", simulate(j, normal, premium, disagreement=True)["reason"])
        self.assertEqual("specialist", simulate(j, normal, premium, failures=["economical"] * 2)["reason"])
        self.assertEqual("HOLD", simulate(j, normal, failures=["economical"] * 2)["action"])

    def test_media_access_and_capabilities(self):
        for task in e.MEDIA:
            j = job(task)
            r, live = fixture(j, tier="premium_model")
            self.assertEqual("RECOMMEND", simulate(j, (r, live))["action"])
            for k, value in (("opened_sha256", H), ("capabilities", []), ("capability_test", None),
                             ("actor", j["maker"])):
                self.assertEqual("HOLD", simulate(j, (r, {**live, k: value}))["action"], k)
            self.assertEqual("HOLD", simulate(j, (dict(r, language="bn"), live))["action"])
            self.assertEqual("HOLD", simulate(j, (dict(r, task="classification"), live))["action"])
            self.assertEqual("HOLD", simulate(j, (dict(r, profile="forgotten-worlds"), live))["action"])

    def test_served_identity_and_effort(self):
        j = job("implementation")
        r, live = fixture(j)
        selected = simulate(j, (r, live))
        actual = {**live, "output_sha256": H}
        pins = {e.digest(r)}
        self.assertTrue(e.result_matches(j, selected, actual, r, verified=pins))
        for k in ("model", "effort", "packet", "provider", "actor"):
            altered = {**actual, k: "maker" if k == "actor" else "wrong"}
            self.assertFalse(e.result_matches(j, selected, altered, r, verified=pins))

    def test_negative_replay_never_qualifies_a_model(self):
        reference = {"blind": dict(input=H, required=["bad-hand", "lost-contact"])}
        response = {"blind": dict(input=H, detected=["bad-hand"], hard_failure=False)}
        self.assertEqual("DISQUALIFIED", e.screen(reference, response)["status"])
        response["blind"]["detected"].append("lost-contact")
        self.assertEqual("INSUFFICIENT_EVIDENCE", e.screen(reference, response)["status"])
        response["blind"]["hard_failure"] = True
        self.assertEqual("DISQUALIFIED", e.screen(reference, response)["status"])
        response["blind"]["input"] = J
        with self.assertRaises(ValueError):
            e.screen(reference, response)
        with self.assertRaises(ValueError):
            e.screen(reference, {})

    def test_yield_includes_rework_and_excludes_superseded_work(self):
        a = dict(title="film", shot="07", attempt_id="1", attempt=1, media=H, result="rejected",
                 tokens_in=11, tokens_out=12, elapsed_s=7, unit="cpu-s", workers=0, tool_calls=1, compute_units=.1, ledger_sha256=J)
        b = dict(a, attempt_id="2", attempt=2, media=J, reviewed=J, result="accepted", reviewer="critic",
                 evidence=H, maker="maker", seconds=30, escaped=False, compute_units=.2)
        d = e.meter([b, a, deepcopy(a)])
        self.assertEqual((1, 1, 0, .3, .6, 22, 0), tuple(d[k] for k in
                         ("accepted_shots", "rework", "first_pass", "units_per_shot",
                          "units_per_minute", "tokens_in", "escape_rate")))
        c = dict(a, attempt_id="3", attempt=3, result="reopened", tokens_in=None)
        reopened = e.meter([a, b, c])
        self.assertEqual(0, reopened["accepted_seconds"])
        self.assertEqual(1, reopened["escape_rate"])
        self.assertEqual(0.5, e.meter([a, b, c, dict(b, attempt_id="4", attempt=4)])["escape_rate"])
        with self.assertRaises(ValueError):
            e.meter([a, b, dict(b, attempt_id="5", attempt=1, shot="08")])
        with self.assertRaises(ValueError):
            e.meter([dict(a, unit="session-usd")])
        self.assertIsNone(reopened["units_per_minute"])
        self.assertIsNone(reopened["tokens_in"])
        for bad in (dict(b, reviewer="maker"), dict(b, reviewed=H), dict(b, tokens_in=True),
                    dict(b, ledger_sha256=""), dict(b, compute_units=-1), dict(b, attempt=3), dict(b, unit="gpu-s")):
            with self.assertRaises(ValueError):
                e.meter([a, bad])
        with self.assertRaises(ValueError):
            e.meter([a, dict(a, result="held")])
