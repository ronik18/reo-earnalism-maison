"""Bounded tuning of the pick-judge policy from the learning ledger (spec, Phase B "Learning").

    propose(ledger_rows, policy) -> [{field, old, new, why}]       nothing is written, nothing is applied
    accept(change, policy, backtest_before, backtest_after) -> policy   the new policy, `version` + 1; the caller persists it
    tooling_row(change, old_policy, new_policy, before, after) -> dict  a `decide.py --kind tooling` row for the caller to log

The hard limits live here, in code, and a policy file can neither widen nor lower them: margin 0.2 to 1.0, min_dimension 2 to 3,
each weight 0.05 to 0.40, and at least MIN_REVIEWERS_FLOOR reviewers. The file's own `bounds` may only narrow them; a proposed
or accepted value is clamped to the intersection, and the policy `accept` returns carries that intersection as its `bounds`. A
policy whose `min_reviewers` is under the floor is refused outright (it is not tuned around).

Evidence, from the ledger rows (`learn_ledger`'s row shape; only the newest line of each decision counts; superseded decisions,
rows whose status is "pending" and rows whose `policy_version` is not the version of the policy being tuned, or is missing or
not a whole number, are not judged: a row decided under an older policy is history, so one overrule cannot keep raising a
threshold after every accepted version):
  - an owner overrule is strong evidence and only ever tightens: one overruled pick raises `margin` by MARGIN_STEP, two or more
    raise `min_dimension` by one. Nothing here lowers `margin` or `min_dimension` below the policy it starts from.
  - with at least MIN_ROWS judged rows and a rework rate of REWORK_RATE or more, `margin` is raised the same way.
  - with at least MIN_ROWS judged rows, weight moves WEIGHT_STEP from the least to the most predictive dimension
    (`learn_ledger.dimension_predictiveness`) when the gap is at least PREDICT_GAP, keeping every weight inside its bounds
    and the sum at 1.

Each change is one step: `accept` refuses a margin raise of more than MARGIN_STEP, a min_dimension raise of more than 1 and a weights
change that is not WEIGHT_STEP (or less) moved from one dimension to another. `accept` refuses (TuningRefused) a backtest that got worse or is not a number, a stale change (`old` is not the policy's current
value), a change that lowers `margin` or `min_dimension`, a field other than margin, min_dimension and weights, and a value
outside the bounds. Nothing here reads or writes a file, calls a model, a provider or the network."""
import copy
import datetime
import math

from eav import choose_policy, learn_ledger

HARD_BOUNDS = {"margin": (0.2, 1.0), "min_dimension": (2, 3), "weight": (0.05, 0.40)}
MIN_REVIEWERS_FLOOR = 2
TUNABLE = ("margin", "min_dimension", "weights")
DIMENSIONS = choose_policy.DIMENSIONS
MARGIN_STEP = 0.1       # one change raises margin by at most this, min_dimension by at most 1, a weight pair by at most WEIGHT_STEP
MIN_DIMENSION_STEP = 1
WEIGHT_STEP = 0.05
MIN_ROWS = 5            # judged rows needed before rework or predictiveness moves anything
REWORK_RATE = 0.4
PREDICT_GAP = 0.25
_SUM_TOL = 1e-6
_EPS = 1e-9
AUTHORITY = "standing delegation, owner, 5 Dec 2026"


class TuningRefused(Exception):
    """The proposal or the change is refused; the message names why."""


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _eff_bounds(policy: dict) -> dict:
    """The pinned bounds narrowed by the policy's own `bounds` (never widened by them)."""
    own = policy.get("bounds") if isinstance(policy.get("bounds"), dict) else {}
    out = {}
    for key, (hlo, hhi) in HARD_BOUNDS.items():
        rng = own.get(key)
        lo, hi = hlo, hhi
        if isinstance(rng, (list, tuple)) and len(rng) == 2 and all(_num(x) for x in rng):
            lo, hi = max(hlo, rng[0]), min(hhi, rng[1])
        if lo > hi:
            raise TuningRefused(f"bounds.{key}: the policy's bounds {rng} leave no room inside the pinned [{hlo}, {hhi}]")
        out[key] = (lo, hi)
    return out


def _check_policy(policy) -> dict:
    if not isinstance(policy, dict):
        raise TuningRefused("the policy must be a JSON object")
    v = policy.get("version")
    if not isinstance(v, int) or isinstance(v, bool) or v < 1:
        raise TuningRefused(f"version: must be a positive whole number, not {v!r}")
    mr = policy.get("min_reviewers")
    if not _num(mr) or mr < MIN_REVIEWERS_FLOOR:
        raise TuningRefused(f"min_reviewers: {mr!r} is under the floor of {MIN_REVIEWERS_FLOOR} that no tuning or file may lower")
    for key in ("margin", "min_dimension"):
        if not _num(policy.get(key)):
            raise TuningRefused(f"{key}: must be a number")
    w = policy.get("weights")
    if not isinstance(w, dict) or set(w) != set(DIMENSIONS) or not all(_num(v) for v in w.values()):
        raise TuningRefused(f"weights: must be numbers for exactly {', '.join(DIMENSIONS)}")
    if abs(sum(w.values()) - 1.0) > _SUM_TOL:
        raise TuningRefused(f"weights: must sum to 1.0, not {sum(w.values())}")
    return _eff_bounds(policy)


def _judged(rows, version) -> list:
    """The newest line of each decision, minus superseded decisions, pending rows and rows decided under another policy version."""
    newest = {}
    for r in rows if isinstance(rows, (list, tuple)) else []:
        if isinstance(r, dict) and all(k in r for k in ("scope", "key", "decided_at")):
            newest[(r["scope"], r["key"], r["decided_at"])] = r
    return [r for r in newest.values() if not r.get("superseded") and r.get("status") != "pending"
            and isinstance(r.get("policy_version"), int) and not isinstance(r.get("policy_version"), bool)
            and r["policy_version"] == version]


def _clamp(v, lo, hi):
    return min(max(v, lo), hi)


def propose(ledger_rows: list, policy: dict) -> list:
    """Changes the ledger supports, each `{field, old, new, why}` and inside the bounds; [] when the evidence does not."""
    eff = _check_policy(policy)
    rows = _judged(ledger_rows, policy["version"])
    n = len(rows)
    over = [r for r in rows if r.get("overruled")]
    rework = [r for r in rows if r.get("rework")]
    changes = []

    mlo, mhi = eff["margin"]
    old_m = policy["margin"]
    new_m = round(_clamp(old_m + MARGIN_STEP, mlo, mhi), 4)
    if over:
        why = f"{len(over)} of {n} judged pick(s) overruled by the owner: raise the winning margin"
    elif n >= MIN_ROWS and len(rework) / n >= REWORK_RATE:
        why = f"{len(rework)} of {n} judged picks needed rework: raise the winning margin"
    else:
        why = None
    if why and new_m > old_m + _EPS:
        changes.append({"field": "margin", "old": old_m, "new": new_m, "why": why})

    dlo, dhi = eff["min_dimension"]
    old_d = policy["min_dimension"]
    new_d = int(_clamp(old_d + MIN_DIMENSION_STEP, dlo, dhi))
    if len(over) >= learn_ledger.MIN_PATTERN and new_d > old_d:
        changes.append({"field": "min_dimension", "old": old_d, "new": new_d,
                        "why": f"{len(over)} of {n} judged picks overruled by the owner: raise the per-dimension floor"})

    if n >= MIN_ROWS:
        wch = _weight_change(rows, policy["weights"], eff["weight"])
        if wch:
            changes.append(wch)
    return changes


def _weight_change(rows, weights, bounds):
    lo, hi = bounds
    pred = learn_ledger.dimension_predictiveness(rows)
    up = [d for d in DIMENSIONS if weights[d] + WEIGHT_STEP <= hi + _EPS]
    if not up:
        return None
    top = sorted(up, key=lambda d: (-pred.get(d, 0.0), d))[0]
    down = [d for d in DIMENSIONS if d != top and weights[d] - WEIGHT_STEP >= lo - _EPS]
    if not down:
        return None
    bottom = sorted(down, key=lambda d: (pred.get(d, 0.0), -weights[d], d))[0]
    gap = pred.get(top, 0.0) - pred.get(bottom, 0.0)
    if pred.get(top, 0.0) <= 0 or gap < PREDICT_GAP:
        return None
    new = dict(weights)
    new[top] = weights[top] + WEIGHT_STEP
    new[bottom] = weights[bottom] - WEIGHT_STEP
    tidy = {**new, top: round(new[top], 4), bottom: round(new[bottom], 4)}
    if abs(sum(tidy.values()) - 1.0) <= _SUM_TOL:        # round only when that keeps the sum
        new = tidy
    if not all(lo - _EPS <= v <= hi + _EPS for v in new.values()) or abs(sum(new.values()) - 1.0) > _SUM_TOL:
        return None
    return {"field": "weights", "old": dict(weights), "new": new,
            "why": f"a low {top} score predicted rework or an overrule (+{pred[top]:.2f}, gap {gap:.2f} over {bottom}): "
                   f"move {WEIGHT_STEP} of weight from {bottom} to {top}"}


def accept(change: dict, policy: dict, backtest_before: float, backtest_after: float) -> dict:
    """The new policy (a copy, `version` + 1, `bounds` pinned) when `change` is allowed and the backtest did not get worse."""
    eff = _check_policy(policy)
    if not isinstance(change, dict) or not all(k in change for k in ("field", "old", "new")) or not change.get("why"):
        raise TuningRefused("a change is {field, old, new, why}, all present")
    for name, v in (("backtest_before", backtest_before), ("backtest_after", backtest_after)):
        if not _num(v):
            raise TuningRefused(f"{name}: must be a finite number, not {v!r}")
    if backtest_after < backtest_before:
        raise TuningRefused(f"the backtest got worse ({backtest_before} -> {backtest_after}); the change is not accepted")
    field, old, new = change["field"], change["old"], change["new"]
    if field not in TUNABLE:
        raise TuningRefused(f"{field!r} is not tunable (only {', '.join(TUNABLE)})")
    if field == "weights":
        _check_weights(old, new, policy["weights"], eff["weight"])
    else:
        lo, hi = eff[field]
        if not _num(old) or abs(old - policy[field]) > _EPS:
            raise TuningRefused(f"{field}: the change starts from {old!r} but the policy has {policy[field]!r}")
        if not _num(new):
            raise TuningRefused(f"{field}: {new!r} is not a number")
        if field == "min_dimension" and new != int(new):
            raise TuningRefused("min_dimension: must be a whole number")
        if not lo - _EPS <= new <= hi + _EPS:
            raise TuningRefused(f"{field}: {new} is outside its bounds [{lo}, {hi}]")
        if new < old - _EPS:
            raise TuningRefused(f"{field}: {old} -> {new} would loosen it; tuning only tightens")
        if abs(new - old) <= _EPS:
            raise TuningRefused(f"{field}: {new} changes nothing")
        step = MARGIN_STEP if field == "margin" else MIN_DIMENSION_STEP
        if new - old > step + _EPS:
            raise TuningRefused(f"{field}: {old} -> {new} is more than one step ({step}); change it one step at a time")
        new = int(new) if field == "min_dimension" else new
    out = copy.deepcopy(policy)
    out[field] = copy.deepcopy(new)
    out["version"] = policy["version"] + 1
    out["bounds"] = {k: [eff[k][0], eff[k][1]] for k in ("margin", "min_dimension", "weight")}
    try:
        choose_policy._validate(out, "tuned policy")
    except ValueError as e:
        raise TuningRefused(str(e)) from e
    return out


def _check_weights(old, new, current, bounds):
    lo, hi = bounds
    for name, w in (("old", old), ("new", new)):
        if not isinstance(w, dict) or set(w) != set(DIMENSIONS) or not all(_num(v) for v in w.values()):
            raise TuningRefused(f"weights: {name} must be numbers for exactly {', '.join(DIMENSIONS)}")
    if any(abs(old[d] - current[d]) > _EPS for d in DIMENSIONS):
        raise TuningRefused("weights: the change starts from weights the policy does not have")
    bad = [d for d, v in new.items() if not lo - _EPS <= v <= hi + _EPS]
    if bad:
        raise TuningRefused(f"weights.{bad[0]}: {new[bad[0]]} is outside its bounds [{lo}, {hi}]")
    if abs(sum(new.values()) - 1.0) > _SUM_TOL:
        raise TuningRefused(f"weights: must sum to 1.0, not {sum(new.values())}")
    moved = {d: new[d] - old[d] for d in DIMENSIONS if abs(new[d] - old[d]) > _EPS}
    if not moved:
        raise TuningRefused("weights: the change changes nothing")
    ups, downs = [d for d, v in moved.items() if v > 0], [d for d, v in moved.items() if v < 0]
    if len(ups) != 1 or len(downs) != 1 or max(abs(v) for v in moved.values()) > WEIGHT_STEP + _EPS:
        raise TuningRefused(f"weights: one step moves at most {WEIGHT_STEP} of weight from one dimension to one other")


def tooling_row(change: dict, old_policy: dict, new_policy: dict, backtest_before: float, backtest_after: float,
                at: str | None = None) -> dict:
    """A `scripts/decide.py --kind tooling` row for an accepted change; the caller appends it to decisions.jsonl."""
    at = at or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    return {"at": at, "kind": "tooling",
            "what": f"pick-judge policy version {old_policy['version']} -> version {new_policy['version']}: "
                    f"{change['field']} {change['old']} -> {change['new']}",
            "evidence": f"{change['why']}; backtest {backtest_before} -> {backtest_after} (not worse)",
            "authority": AUTHORITY}


def not_applied_row(tooling: dict, error: BaseException, at: str | None = None) -> dict:
    """The `outcome` row that follows a `tooling_row` whose policy save failed: the log is append-only, so the earlier row
    stays and this one says the change did not happen (so "a change without a row" and "a row without a change" are both
    on record)."""
    at = at or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    return {"at": at, "kind": "outcome",
            "what": f"NOT applied: {tooling['what']}",
            "evidence": f"the policy save failed ({type(error).__name__}: {str(error)[:160]}); the policy file is unchanged "
                        "and still at its earlier version",
            "outcome": "not_applied", "authority": AUTHORITY}
