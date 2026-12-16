"""bench-plan: a deterministic arithmetic and statistics check of the model-benchmark plan (package D2).

The plan is a JSON file (`eav.benchmark-plan/1`): per-provider pool caps, offers with a quoted price, and stages whose
arms either run a fixed list of offers on every fixture or compare whichever offers survived the stage before on paired
fixtures. `check` does the arithmetic by Decimal, never by hand or by float: each stage's worst case against its share
of its caps (per pool), whether a paired arm can fund its minimum number of paired fixtures at all, whether the
confirmation stage could ever report a clear difference, and which evidence gates still stand. `verdict` is where a
clear difference is declared: held-out fixtures, enough non-tied pairs and an exact two-sided sign test below alpha.
The same conditions apply to a human and to a model-assisted arm, but every verdict carries a `claim` that says which
it is ("human preference" or "AI-assessed preference (not human preference)"), and the two arms' counts are never added.

It runs nothing, reserves nothing, reads no credential, calls no provider and makes no network request: a plan with no
errors is arithmetically sound, not authorised. Spending still needs the owner's authorisation, a funded balance read
and the provider ledger (`provider-spend`). It is not a controller and keeps no state. The only file it reads is the plan.

ERRORS (exit 1: the plan is wrong): E1 shape, E2 pools, E3 unit quote, E4 fixed-arm worst case, E5 paired cells,
E6 confirmation could never report a clear difference, E7 model-assisted rating without an authoriser.
GATES (exit 0, `runnable: no`): G1 not frozen, G2 a price not first-hand or an offer not documented, G3 a candidate no
admissible set contains, G4 a confirmation set that funds fewer than the clear-result pairs.
A compared set never holds two offers of one candidate (a model is not compared with itself); compare 1 is allowed
(an integration run of one chosen candidate: a set is a single offer).
"""
import json
import math
from decimal import ROUND_CEILING, Decimal
from fractions import Fraction
from itertools import combinations
from math import comb
from pathlib import Path

SCHEMA = "eav.benchmark-plan/1"
STATUSES = ("draft", "frozen")
PURPOSES = ("screening", "selection", "confirmation", "integration")
BASES = ("first-hand", "draft", "unknown")
SUPPORTED = ("yes", "no", "unknown")
RATERS = ("human", "model-assisted")
CLAIMS = {"human": "human preference", "model-assisted": "AI-assessed preference (not human preference)"}
RULE_KEYS = ("plan_share", "hard_stop_share", "max_unit_quote", "alpha", "min_pairs_clear")
TOP_KEYS = ("schema", "status", "pools", "total_cap", "rules", "offers", "stages", "model_assisted")
OFFER_KEYS = ("id", "candidate", "pool", "usd", "basis", "supported", "source")
STAGE_KEYS = ("id", "purpose", "caps", "arms")
FIXED_KEYS = ("id", "kind", "fixtures", "offers", "rerolls")
PAIRED_KEYS = ("id", "kind", "fixtures_available", "min_paired_fixtures", "compare", "compare_min", "eligible",
               "rerolls", "held_out")
MODEL_KEYS = ("enabled", "authorised_by", "note")
MAX_SETS = 5000          # subsets enumerated per paired arm
Z90 = 1.6448536269514722  # two-sided 90% interval
CENT = Decimal("0.01")
MICRO = Decimal("0.000001")


# ---------------------------------------------------------------- small helpers

def _money(x):
    """A non-negative finite number as an exact Decimal, or None."""
    if isinstance(x, bool) or not isinstance(x, (int, float, Decimal)):
        return None
    if isinstance(x, float) and not math.isfinite(x):
        return None
    d = Decimal(str(x))
    return d if d.is_finite() and d >= 0 else None


def _count(x, low=0):
    return isinstance(x, int) and not isinstance(x, bool) and x >= low


def _fmt(d: Decimal) -> str:
    d = d.normalize()
    if d.as_tuple().exponent > -2:
        d = d.quantize(CENT)
    return format(d, "f")


def _keys(node, allowed, where, errors):
    for k in sorted(set(node) - set(allowed), key=str):
        errors.append(f"E1: {where}: unknown key '{k}'")
    for k in allowed:
        if k not in node:
            errors.append(f"E1: {where}: missing key '{k}'")


# ---------------------------------------------------------------- shape (E1)

def _shape(plan) -> list:
    e = []
    if not isinstance(plan, dict):
        return ["E1: the plan must be a JSON object"]
    _keys(plan, TOP_KEYS, "plan", e)
    if plan.get("schema") != SCHEMA:
        e.append(f"E1: schema must be {SCHEMA}")
    if plan.get("status") not in STATUSES:
        e.append(f"E1: status must be one of {', '.join(STATUSES)}")
    pools = plan.get("pools")
    if not isinstance(pools, dict) or not pools:
        e.append("E1: pools must be a non-empty object of pool -> cap")
        pools = {}
    for k, v in sorted(pools.items(), key=str):
        if _money(v) is None:
            e.append(f"E1: pool '{k}': cap must be a non-negative number")
    if _money(plan.get("total_cap")) is None:
        e.append("E1: total_cap must be a non-negative number")
    rules = plan.get("rules")
    if not isinstance(rules, dict):
        e.append("E1: rules must be an object")
    else:
        _keys(rules, RULE_KEYS, "rules", e)
        r = {k: _money(rules.get(k)) for k in RULE_KEYS}
        for k in RULE_KEYS:
            if k in rules and r[k] is None:
                e.append(f"E1: rules.{k} must be a non-negative number")
        ps, hs, al = r["plan_share"], r["hard_stop_share"], r["alpha"]
        if ps is not None and not 0 < ps <= 1:
            e.append("E1: rules.plan_share must be above 0 and at most 1")
        if hs is not None and ps is not None and not ps < hs <= 1:
            e.append("E1: rules.hard_stop_share must be above plan_share and at most 1")
        if al is not None and not 0 < al < 1:
            e.append("E1: rules.alpha must be between 0 and 1")
        if "min_pairs_clear" in rules and not _count(rules["min_pairs_clear"], 1):
            e.append("E1: rules.min_pairs_clear must be an integer of at least 1")
    ma = plan.get("model_assisted")
    if not isinstance(ma, dict):
        e.append("E1: model_assisted must be an object")
    else:
        _keys(ma, MODEL_KEYS, "model_assisted", e)
        if not isinstance(ma.get("enabled"), bool):
            e.append("E1: model_assisted.enabled must be true or false")
    offers = plan.get("offers")
    ids = {}
    if not isinstance(offers, list):
        e.append("E1: offers must be a list")
        offers = []
    for i, o in enumerate(offers):
        if not isinstance(o, dict):
            e.append(f"E1: offers[{i}] must be an object")
            continue
        oid = o.get("id")
        _keys(o, OFFER_KEYS, f"offer '{oid}'", e)
        if not isinstance(oid, str) or not oid:
            e.append(f"E1: offers[{i}]: id must be a non-empty string")
        elif oid in ids:
            e.append(f"E1: offer '{oid}': duplicate id")
        else:
            ids[oid] = o
        if o.get("pool") not in pools:
            e.append(f"E1: offer '{oid}': pool '{o.get('pool')}' is not in pools")
        if _money(o.get("usd")) is None:
            e.append(f"E1: offer '{oid}': usd must be a non-negative number")
        if not isinstance(o.get("candidate"), str) or not o.get("candidate"):
            e.append(f"E1: offer '{oid}': candidate must be a non-empty string")
        if o.get("basis") not in BASES:
            e.append(f"E1: offer '{oid}': basis must be one of {', '.join(BASES)}")
        if o.get("supported") not in SUPPORTED:
            e.append(f"E1: offer '{oid}': supported must be one of {', '.join(SUPPORTED)}")
        if not isinstance(o.get("source"), str):
            e.append(f"E1: offer '{oid}': source must be text")
    stages = plan.get("stages")
    if not isinstance(stages, list):
        e.append("E1: stages must be a list")
        stages = []
    seen = set()
    for i, st in enumerate(stages):
        if not isinstance(st, dict):
            e.append(f"E1: stages[{i}] must be an object")
            continue
        sid = st.get("id")
        _keys(st, STAGE_KEYS, f"stage '{sid}'", e)
        if not isinstance(sid, str) or not sid:
            e.append(f"E1: stages[{i}]: id must be a non-empty string")
        elif sid in seen:
            e.append(f"E1: stage '{sid}': duplicate id")
        seen.add(sid)
        if st.get("purpose") not in PURPOSES:
            e.append(f"E1: stage '{sid}': purpose must be one of {', '.join(PURPOSES)}")
        caps = st.get("caps")
        if not isinstance(caps, dict):
            e.append(f"E1: stage '{sid}': caps must be an object")
            caps = {}
        for k, v in sorted(caps.items(), key=str):
            if k not in pools:
                e.append(f"E1: stage '{sid}': cap for pool '{k}' which is not in pools")
            if _money(v) is None:
                e.append(f"E1: stage '{sid}': cap '{k}' must be a non-negative number")
        arms = st.get("arms")
        if not isinstance(arms, list):
            e.append(f"E1: stage '{sid}': arms must be a list")
            arms = []
        aseen = set()
        for j, a in enumerate(arms):
            if not isinstance(a, dict):
                e.append(f"E1: stage '{sid}': arms[{j}] must be an object")
                continue
            aid = a.get("id")
            where = f"stage '{sid}' arm '{aid}'"
            if not isinstance(aid, str) or not aid:
                e.append(f"E1: {where}: id must be a non-empty string")
            elif aid in aseen:
                e.append(f"E1: {where}: duplicate id in the stage")
            aseen.add(aid)
            kind = a.get("kind")
            if kind == "fixed":
                _keys(a, FIXED_KEYS, where, e)
                if not _count(a.get("fixtures")):
                    e.append(f"E1: {where}: fixtures must be a whole number")
                if not _count(a.get("rerolls")):
                    e.append(f"E1: {where}: rerolls must be a whole number")
                lst = a.get("offers")
                if not isinstance(lst, list) or not lst or len(set(map(str, lst))) != len(lst):
                    e.append(f"E1: {where}: offers must be a non-empty list without repeats")
                    lst = []
                for x in lst:
                    if x not in ids:
                        e.append(f"E1: {where}: offer '{x}' does not exist")
            elif kind == "paired":
                _keys(a, PAIRED_KEYS, where, e)
                for k in ("fixtures_available", "rerolls"):
                    if not _count(a.get(k)):
                        e.append(f"E1: {where}: {k} must be a whole number")
                if not _count(a.get("min_paired_fixtures"), 1):
                    e.append(f"E1: {where}: min_paired_fixtures must be a whole number of at least 1")
                if not isinstance(a.get("held_out"), bool):
                    e.append(f"E1: {where}: held_out must be true or false")
                lst = a.get("eligible")
                if not isinstance(lst, list) or not lst or len(set(map(str, lst))) != len(lst):
                    e.append(f"E1: {where}: eligible must be a non-empty list without repeats")
                    lst = []
                for x in lst:
                    if x not in ids:
                        e.append(f"E1: {where}: offer '{x}' does not exist")
                c, cm = a.get("compare"), a.get("compare_min")
                if not (_count(c, 1) and _count(cm, 1)):
                    e.append(f"E1: {where}: compare and compare_min must be whole numbers of at least 1")
                elif not cm <= c <= len(lst):
                    e.append(f"E1: {where}: needs compare_min <= compare <= number of eligible offers "
                             f"({cm}, {c}, {len(lst)})")
                elif sum(comb(len(lst), k) for k in range(cm, c + 1)) > MAX_SETS:
                    e.append(f"E1: {where}: more than {MAX_SETS} compared sets to enumerate; shorten eligible")
            else:
                e.append(f"E1: {where}: kind must be 'fixed' or 'paired'")
    return e


# ---------------------------------------------------------------- the check

def check(plan: dict) -> dict:
    """Errors, gates and per-stage figures of a plan. Pure: the plan is not changed."""
    errors = _shape(plan)
    if errors:
        return {"errors": sorted(errors), "gates": [], "stages": [], "runnable": False, "arithmetic": "wrong"}
    gates = []
    pools = {k: _money(v) for k, v in plan["pools"].items()}
    rules = plan["rules"]
    ps, hs = _money(rules["plan_share"]), _money(rules["hard_stop_share"])
    max_quote, min_clear = _money(rules["max_unit_quote"]), rules["min_pairs_clear"]
    offers = {o["id"]: o for o in plan["offers"]}
    usd = {k: _money(o["usd"]) for k, o in offers.items()}

    if sum(pools.values()) != _money(plan["total_cap"]):
        errors.append(f"E2: the pool caps add up to {_fmt(sum(pools.values()))}, total_cap is "
                      f"{_fmt(_money(plan['total_cap']))}")
    stages = sorted(plan["stages"], key=lambda s: s["id"])
    for pool in sorted(pools):
        total = sum((_money(s["caps"].get(pool, 0)) for s in stages), Decimal(0))
        if total > pools[pool]:
            errors.append(f"E2: pool '{pool}': the stage caps add up to {_fmt(total)}, above the pool cap "
                          f"{_fmt(pools[pool])}")

    used = set()
    out_stages = []
    for st in stages:
        sid = st["id"]
        caps = {p: _money(st["caps"].get(p, 0)) for p in sorted(pools)}
        arms = sorted(st["arms"], key=lambda a: a["id"])
        worst = {p: Decimal(0) for p in pools}
        for a in arms:
            if a["kind"] == "fixed":
                used.update(a["offers"])
                for x in a["offers"]:
                    worst[offers[x]["pool"]] += a["fixtures"] * usd[x] * (1 + a["rerolls"])
        pool_rows = {}
        for p in sorted(pools):
            line = ps * caps[p]
            if worst[p] > line:
                errors.append(f"E4: stage '{sid}' pool '{p}': fixed-arm worst case {_fmt(worst[p])} is above "
                              f"{_fmt(line)} ({_fmt(ps)} x cap {_fmt(caps[p])})")
            if caps[p] or worst[p]:
                pool_rows[p] = {"worst": _fmt(worst[p]), "line": _fmt(line), "hard_stop": _fmt(hs * caps[p]),
                                "cap": _fmt(caps[p])}
        arm_rows, paired_pools = [], {}
        for a in arms:
            if a["kind"] == "fixed":
                arm_rows.append({"id": a["id"], "kind": "fixed", "fixtures": a["fixtures"],
                                 "offers": sorted(a["offers"]), "rerolls": a["rerolls"]})
                continue
            used.update(a["eligible"])
            arm_rows.append(_paired(st, a, offers, usd, caps, worst, ps, min_clear, errors, gates, paired_pools))
        if st["purpose"] == "confirmation" and not any(a["kind"] == "paired" for a in arms):
            errors.append(f"E6: stage '{sid}' is a confirmation stage with no paired arm, so it can never "
                          "report a clear difference")
        out_stages.append({"id": sid, "purpose": st["purpose"], "pools": pool_rows, "arms": arm_rows})

    for x in sorted(used):
        if usd[x] > max_quote:
            errors.append(f"E3: offer '{x}' is quoted {_fmt(usd[x])}, above the maximum unit quote "
                          f"{_fmt(max_quote)}")
    ma = plan["model_assisted"]
    if ma["enabled"] and not str(ma.get("authorised_by") or "").strip():
        errors.append("E7: model_assisted is enabled with no authorised_by")

    if plan["status"] != "frozen":
        gates.append(f"G1: status is '{plan['status']}', not 'frozen'")
    for x in sorted(used):
        o = offers[x]
        why = []
        if o["basis"] != "first-hand":
            why.append(f"basis '{o['basis']}' (not first-hand)")
        if o["supported"] != "yes":
            why.append(f"supported '{o['supported']}' (not documented as an offer)")
        if why:
            gates.append(f"G2: offer '{x}': " + ", ".join(why))
    errors, gates = sorted(set(errors)), sorted(set(gates))
    return {"errors": errors, "gates": gates, "stages": out_stages, "runnable": not errors and not gates,
            "arithmetic": "wrong" if errors else "ok"}


def _paired(st, a, offers, usd, caps, worst, ps, min_clear, errors, gates, paired_pools):
    sid, aid = st["id"], a["id"]
    where = f"stage '{sid}' arm '{aid}'"
    row = {"id": aid, "kind": "paired", "held_out": a["held_out"], "fixtures_available": a["fixtures_available"],
           "min_paired_fixtures": a["min_paired_fixtures"], "sizes": {}, "sets": [], "never_admissible": [],
           "cheapest": None, "dearest": None, "direction_only": [], "budget": None, "pool": None}
    elig = sorted(a["eligible"])
    pool_names = sorted({offers[x]["pool"] for x in elig})
    if len(pool_names) != 1:
        errors.append(f"E5: {where}: the eligible offers are in more than one pool ({', '.join(pool_names)})")
        return row
    pool = pool_names[0]
    row["pool"] = pool
    if pool in paired_pools:
        errors.append(f"E5: {where}: stage '{sid}' has two paired arms in pool '{pool}'; the same budget would be "
                      f"counted twice (also arm '{paired_pools[pool]}')")
    paired_pools[pool] = aid
    budget = max(ps * caps[pool] - worst[pool], Decimal(0))
    row["budget"] = _fmt(budget)
    avail, need = a["fixtures_available"], a["min_paired_fixtures"]
    for k in range(a["compare"], a["compare_min"] - 1, -1):
        sets = []
        for s in combinations(elig, k):
            if len({offers[x]["candidate"] for x in s}) < len(s):
                continue            # a model is never compared with itself
            cell = sum((usd[x] for x in s), Decimal(0)) * (1 + a["rerolls"])
            cells = avail if cell == 0 else min(avail, int(budget // cell))
            sets.append({"offers": list(s), "size": k, "cell": _fmt(cell), "cells": cells,
                         "admissible": cells >= need, "_cell": cell})
        row["sizes"][str(k)] = {"admissible": sum(s["admissible"] for s in sets), "total": len(sets)}
        row["sets"].extend(sets)
    adm = [s for s in row["sets"] if s["admissible"]]
    if not adm:
        if not row["sets"]:
            errors.append(f"E5: {where}: no compared set exists (every set would hold two offers of one candidate)")
        else:
            best = max(row["sets"], key=lambda s: (s["cells"], -s["_cell"]))
            errors.append(f"E5: {where}: no compared set is admissible; budget {_fmt(budget)}, the best set "
                          f"{'+'.join(best['offers'])} costs {best['cell']} a cell and funds {best['cells']} of "
                          f"{need} paired fixtures needed")
    else:
        order = sorted(adm, key=lambda s: (s["_cell"], s["offers"]))
        for key, s in (("cheapest", order[0]), ("dearest", order[-1])):
            row[key] = {"cell": s["cell"], "cells": s["cells"], "offers": s["offers"]}
        covered = {offers[x]["candidate"] for s in adm for x in s["offers"]}
        row["never_admissible"] = sorted({offers[x]["candidate"] for x in elig} - covered)
        if row["never_admissible"]:
            gates.append(f"G3: {where}: cannot be compared inside this budget: " +
                         ", ".join(f"'{c}'" for c in row["never_admissible"]) +
                         ": report INSUFFICIENT EVIDENCE, never a rank")
    if st["purpose"] == "confirmation":
        if not a["held_out"]:
            errors.append(f"E6: {where}: a confirmation arm must be held_out: true, otherwise a clear difference "
                          "could never be reported from it")
        if avail < min_clear:
            errors.append(f"E6: {where}: {avail} fixtures available, a clear difference needs at least "
                          f"{min_clear} non-tied pairs, so it could never be reported from it")
        weak = [s for s in adm if s["cells"] < min_clear]
        row["direction_only"] = [{"offers": s["offers"], "cells": s["cells"]} for s in weak]
        if weak:
            gates.append(f"G4: {where}: direction only (fewer than {min_clear} cells): " +
                         "; ".join(f"{'+'.join(s['offers'])} funds {s['cells']}" for s in weak))
    for s in row["sets"]:
        del s["_cell"]
    return row


def render(result: dict) -> str:
    L = []
    for st in result["stages"]:
        L.append(f"stage {st['id']} ({st['purpose']})")
        for p, r in st["pools"].items():
            L.append(f"  {p}: fixed worst case {r['worst']}, line {r['line']}, hard stop {r['hard_stop']}, "
                     f"cap {r['cap']}")
        for a in st["arms"]:
            if a["kind"] == "fixed":
                L.append(f"  arm {a['id']} (fixed): {a['fixtures']} fixtures x {', '.join(a['offers'])}, "
                         f"{a['rerolls']} re-rolls")
                continue
            L.append(f"  arm {a['id']} (paired, pool {a['pool']}): budget {a['budget']}, "
                     f"{a['fixtures_available']} fixtures available, {a['min_paired_fixtures']} needed"
                     f"{', held out' if a['held_out'] else ''}")
            for k in sorted(a["sizes"], key=int, reverse=True):
                z = a["sizes"][k]
                L.append(f"    sets of {k}: {z['admissible']} admissible, {z['total'] - z['admissible']} not")
            for key in ("cheapest", "dearest"):
                if a[key]:
                    L.append(f"    {key} admissible: {'+'.join(a[key]['offers'])} cell {a[key]['cell']}, "
                             f"{a[key]['cells']} cells")
            if a["never_admissible"]:
                L.append("    never admissible: " + ", ".join(a["never_admissible"]))
    for e in result["errors"]:
        L.append(f"ERROR {e}")
    for g in result["gates"]:
        L.append(f"GATE {g}")
    L.append(f"arithmetic: {result['arithmetic']}")
    L.append(f"runnable: {'yes' if result['runnable'] else 'no'}")
    return "\n".join(L)


# ---------------------------------------------------------------- statistics

def sign_test_p(wins: int, losses: int) -> Fraction:
    """Exact two-sided sign test, ties already excluded: min(1, 2 x P(X >= max) under a fair coin)."""
    if not (_count(wins) and _count(losses)):
        raise ValueError("wins and losses must be whole numbers of at least 0")
    n = wins + losses
    if n == 0:
        return Fraction(1)
    top = max(wins, losses)
    return min(Fraction(1), Fraction(2 * sum(comb(n, k) for k in range(top, n + 1)), 2 ** n))


def _alpha(alpha) -> Fraction:
    """alpha as an exact fraction: a finite real number strictly between 0 and 1 (a bool is refused)."""
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float, Decimal, Fraction)):
        raise ValueError("alpha must be a number strictly between 0 and 1")
    if isinstance(alpha, (float, Decimal)) and not math.isfinite(alpha):
        raise ValueError("alpha must be a finite number strictly between 0 and 1")
    a = alpha if isinstance(alpha, Fraction) else Fraction(str(alpha))
    if not 0 < a < 1:
        raise ValueError("alpha must be strictly between 0 and 1")
    return a


def min_wins(n: int, alpha=0.05):
    """The fewest wins of n non-tied pairs whose two-sided sign-test p is below alpha, or None."""
    if not _count(n):
        raise ValueError("n must be a whole number of at least 0")
    a = _alpha(alpha)
    for w in range((n + 1) // 2, n + 1):
        if sign_test_p(w, n - w) < a:
            return w
    return None


def wilson(k: int, n: int, z: float):
    """Wilson score interval for k of n at the normal quantile z; n = 0 gives (0, 1)."""
    if not (_count(k) and _count(n)) or k > n:
        raise ValueError("k and n must be whole numbers with 0 <= k <= n")
    if isinstance(z, bool) or not isinstance(z, (int, float)) or not math.isfinite(z) or z <= 0:
        raise ValueError("z must be a finite number above 0")
    if n == 0:
        return (0.0, 1.0)
    p, d = k / n, 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (0.0 if k == 0 else max(0.0, centre - half), 1.0 if k == n else min(1.0, centre + half))


def verdict(wins, losses, ties, *, held_out, rater, alpha=0.05, min_pairs=8) -> dict:
    """clear_difference only on held-out data, at least min_pairs non-tied pairs and p below alpha, for either rater;
    `claim` always says whose preference it is."""
    if rater not in RATERS:
        raise ValueError(f"rater must be one of {', '.join(RATERS)}")
    if not (_count(wins) and _count(losses) and _count(ties)):
        raise ValueError("wins, losses and ties must be whole numbers of at least 0")
    if not isinstance(held_out, bool):
        raise ValueError("held_out must be true or false")
    if not _count(min_pairs, 1):
        raise ValueError("min_pairs must be a whole number of at least 1")
    a = _alpha(alpha)
    n = wins + losses
    p = sign_test_p(wins, losses)
    why = []
    if not held_out:
        why.append("not held-out data: exploratory only")
    if n < min_pairs:
        why.append(f"too few non-tied pairs ({n}, at least {min_pairs} needed)")
    if p >= a:
        why.append(f"p {float(p):.6g} is not below alpha {alpha}")
    leader = "a" if wins > losses else "b" if losses > wins else None
    if leader is None and not why:      # cannot happen with a valid alpha; kept so no input can name a tie clear
        why.append("wins and losses are equal")
    lo, hi = wilson(wins, n, Z90)
    return {"verdict": "no_clear_difference" if why else "clear_difference",
            "reason": "; ".join(why) or "held-out data, enough non-tied pairs, p below alpha",
            "claim": CLAIMS[rater], "leader": leader, "wins": wins, "losses": losses, "n": n, "ties": ties,
            "p": float(p), "alpha": alpha, "rater": rater, "held_out": held_out, "wilson90": [lo, hi]}


def combine(human, model_assisted) -> dict:
    """Two arms, never pooled. Opposite leaders with either one clear: no clear difference. Otherwise the human
    verdict stands with the AI-assessed one attached; with no human verdict the AI-assessed one is returned as it is."""
    for name, arm in (("human", human), ("model_assisted", model_assisted)):
        if arm is None:
            continue
        if (not isinstance(arm, dict) or arm.get("verdict") not in ("clear_difference", "no_clear_difference")
                or arm.get("leader") not in ("a", "b", None)
                or (arm["verdict"] == "clear_difference" and arm["leader"] is None)):
            raise ValueError(f"{name} must be a result of verdict(): a verdict, and a leader of a, b or none "
                             "(a clear difference needs a leader)")
    if human is None and model_assisted is None:
        return {"verdict": "no_clear_difference", "reason": "no ratings", "leader": None, "claim": None,
                "human": None, "model_assisted": None}
    if human is None:
        out = dict(model_assisted)
        out["claim"] = CLAIMS["model-assisted"]
        out["human_ratings"] = "none"
        return out
    out = dict(human)
    out["model_assisted"] = model_assisted
    hl, ml = human["leader"], (model_assisted or {}).get("leader")
    if (model_assisted is not None and hl is not None and ml is not None and hl != ml and
            "clear_difference" in (human["verdict"], model_assisted["verdict"])):
        out["verdict"] = "no_clear_difference"
        out["reason"] = "the human and the AI-assessed arms point in opposite directions"
        out["leader"] = None
    return out


def holm(pvalues: dict) -> dict:
    """Holm step-down adjusted p-values (never above 1, never below an earlier step)."""
    if not isinstance(pvalues, dict):
        raise ValueError("p-values must be given as a mapping of name to p")
    for k, v in pvalues.items():
        if (isinstance(v, bool) or not isinstance(v, (int, float, Decimal, Fraction))
                or (isinstance(v, (float, Decimal)) and not math.isfinite(v)) or not 0 <= v <= 1):
            raise ValueError(f"p-value for {k!r} must be a number from 0 to 1")
    order = sorted(pvalues, key=lambda k: (pvalues[k], str(k)))
    m, out, run = len(order), {}, 0
    for i, k in enumerate(order):
        run = max(run, min(1, (m - i) * pvalues[k]))
        out[k] = run
    return out


def cost_per_accepted_second(generation_usd, correction_usd, accepted_seconds):
    """Dollars (rounded up to the micro-dollar) per accepted second; None when nothing was accepted."""
    g, c, s = (_money(x) for x in (generation_usd, correction_usd, accepted_seconds))
    if g is None or c is None or s is None:
        raise ValueError("generation, correction and accepted seconds must be finite numbers of at least 0")
    if s == 0:
        return None
    return ((g + c) / s).quantize(MICRO, rounding=ROUND_CEILING)


# ---------------------------------------------------------------- CLI

def add_parsers(sub) -> None:
    b = sub.add_parser("bench-plan", help="check the model-benchmark plan's arithmetic and evidence gates, or "
                                          "declare a paired verdict (pure; runs and spends nothing)")
    bs = b.add_subparsers(dest="bench_plan_command", required=True)
    c = bs.add_parser("check", help="plan file -> errors (exit 1), gates and 'runnable: yes|no'")
    c.add_argument("--plan", required=True, help="an eav.benchmark-plan/1 JSON file")
    c.add_argument("--json", action="store_true", help="one JSON document, keys sorted")
    v = bs.add_parser("verdict", help="paired counts -> clear_difference or no_clear_difference, with the reason")
    for f in ("wins", "losses"):
        v.add_argument(f"--{f}", type=int, required=True)
    v.add_argument("--ties", type=int, default=0)
    v.add_argument("--rater", choices=RATERS, required=True)
    v.add_argument("--held-out", action="store_true")
    v.add_argument("--alpha", type=float, default=0.05)
    v.add_argument("--min-pairs", type=int, default=8)
    from . import benchfixtures
    benchfixtures.add_parsers(bs)
    from . import benchrate
    benchrate.add_parsers(bs)


def cmd(args) -> int:
    if args.bench_plan_command in ("fixtures-check", "fixtures-seal"):
        from . import benchfixtures
        return benchfixtures.cmd(args)
    if args.bench_plan_command in ("order-seed", "order", "anonymise", "ratings-check", "ratings-summary"):
        from . import benchrate
        return benchrate.cmd(args)
    if args.bench_plan_command == "verdict":
        try:
            r = verdict(args.wins, args.losses, args.ties, held_out=args.held_out, rater=args.rater,
                        alpha=args.alpha, min_pairs=args.min_pairs)
        except ValueError as e:
            print(f"FAIL: {e}")
            return 1
        for k in ("verdict", "claim", "reason", "leader", "wins", "losses", "n", "ties", "p", "alpha", "rater",
                  "held_out"):
            print(f"{k}: {r[k]}")
        print("wilson90: %.4f to %.4f" % tuple(r["wilson90"]))
        print("Next: " + ("a proposal for the owner's own review; this is not an approval"
                          if r["verdict"] == "clear_difference" else
                          "report no clear difference or insufficient evidence, never a rank"))
        return 0
    try:
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"FAIL: cannot read the plan: {e}")
        return 1
    r = check(plan)
    if args.json:
        print(json.dumps(r, sort_keys=True, indent=2))
        return 1 if r["errors"] else 0
    print(render(r))
    print("Next: " + ("fix the errors, then check again" if r["errors"] else
                      "close the gates (a frozen plan, first-hand prices and documented offers), then check again"
                      if r["gates"] else
                      "arithmetic holds; spending still needs the owner's authorisation, a funded balance read "
                      "and the provider-spend ledger"))
    return 1 if r["errors"] else 0
