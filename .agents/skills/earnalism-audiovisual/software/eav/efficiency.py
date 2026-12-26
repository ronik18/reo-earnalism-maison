"""Offline planning and metering per references/model-routing.md. No dispatch or gate authority."""
import hashlib
import json
import math
from decimal import Decimal
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import benchplan, intelligence

# docs/media-studio/stack/model-independence-spec.md. No publication or film acceptance task.
SCRIPT = frozenset("script_run inventory source_fetch_and_hash caption_alignment monitor hash render encode test".split())
LIVE = frozenset(("monitor", "source_fetch_and_hash"))
SIMPLE = frozenset(("classification",))
ROUTINE = frozenset(("implementation diagram_build composite_build caption_and_metadata maker_self_check "
                     "source_comparison evidence_collection rights_row_fill").split())
SPECIAL = frozenset(("brief_writing shot_spec_authoring mix_arrangement script_drafting fact_verification "
                     "independent_still_review independent_motion_review independent_audio_review "
                     "adversarial_code_review rights_adversarial_review plan_approval contract_drafting "
                     "contract_freeze_read whole_film_review defect_diagnosis architecture_decision").split())
MEDIA = {"independent_still_review": {"picture"}, "independent_motion_review": {"motion", "realtime"},
         "independent_audio_review": {"audio", "listening"},
         "whole_film_review": {"picture", "motion", "audio", "listening", "captions", "realtime", "complete"}}
LEVELS = ("cheap_model", "mid_model", "premium_model")
JUDGEMENT = frozenset(("architecture_decision defect_diagnosis whole_film_review plan_approval "
                       "contract_drafting contract_freeze_read").split())
UNITS = frozenset(("tokens", "cpu-s", "gpu-s", "compute", "workers", "tool_calls", "elapsed_s"))
# Only the integration-side verifier can supply exact, independently approved evidence pins.
# Never load qualification, capacity or authority from the packet or from a command-line flag.


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _pin(x):
    return isinstance(x, str) and bool(re.fullmatch("[0-9a-f]{64}", x))


def _text(x):
    return isinstance(x, str) and bool(x.strip()) and len(x) <= 160


def _number(x):
    return type(x) in (float, int) and 0 <= x <= 1e18 and math.isfinite(x)


def _need(ok, msg):
    if not ok:
        raise ValueError(msg)


def file_pin(path):
    """Hash actual inputs in bounded memory, rejecting changes during read."""
    path = Path(path)
    before = path.stat()
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    after = path.stat()
    _need((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) ==
          (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns), "input changed")
    return h.hexdigest()


def packet(title, profile, stage, task, maker, inputs, *, lessons=(), language="und", novel=False):
    """inputs are logical roles -> digests from the existing verified manifest, never signed URLs."""
    _need(profile in intelligence.PROFILES and stage in intelligence.STAGES, "profile or stage")
    _need(all(_text(s) for s in (title, maker, task, language)) and type(novel) is bool, "identity")
    _need(task in SCRIPT | SIMPLE | ROUTINE | SPECIAL, "unknown or reserved task")
    _need(isinstance(inputs, dict) and {"contract", "source", "procedure"} <= inputs.keys()
          and len(inputs) <= 48 and all(re.fullmatch("[a-zA-Z0-9_-]{1,64}", k) and _pin(v)
                                      for k, v in inputs.items()), "input pins")
    if task in MEDIA:
        _need("media" in inputs and "rubric" in inputs, "media and rubric required")
    if task == "whole_film_review":
        _need({"captions", "mix"} <= inputs.keys(), "master soundtrack and captions required")
    ids = set(lessons)
    _need(len(ids) <= 6, "context limit")
    selected = []
    if ids:
        ledger = intelligence.load(intelligence.DEFAULT_LEDGER)
        allowed = intelligence.query(ledger, stage=stage, profile=profile, defaults_only=True)
        selected = sorted((r for r in allowed if r["id"] in ids), key=lambda r: r["id"])
        _need(len(selected) == len(ids), "unverified, inapplicable or missing instruction")
    body = dict(title=title, profile=profile, stage=stage, task=task, maker=maker,
                language=language, inputs=dict(inputs), novel=novel, instructions=selected)
    _need(len(json.dumps(body).encode()) <= 8192, "bounded context exceeded")
    return dict(body, dedupe_key=digest(body),
                work_key=digest({k: v for k, v in body.items() if k != "maker"}))


def _bound(job):
    _need(isinstance(job, dict) and job.get("dedupe_key") ==
          digest({k: v for k, v in job.items() if k not in ("dedupe_key", "work_key")}), "changed packet")
    rebuilt = packet(*(job[k] for k in ("title", "profile", "stage", "task", "maker", "inputs")),
                     lessons=[v["id"] for v in job["instructions"]], language=job["language"], novel=job["novel"])
    _need(rebuilt == job, "stale lesson, invalid fields or incompatible task")


def _identity(route):
    return tuple(route.get(k) for k in ("provider", "model", "effort"))


def _failed(route):
    return (bool(route.get("demoted_by")) or route.get("status") == "disqualified"
            or (route.get("noninferior") is not None and route["noninferior"] is not True)
            or any(v is not None and (type(v) is not int or v != 0)
                   for v in (route.get("material_misses"), route.get("hard_failures"))))


def _eligible(job, route, live, verified):
    """Evidence hashes are maintained separately by integration. A prompt cannot assert its own eligibility."""
    task = job["task"]
    if digest(route) not in verified or route.get("status") not in ("qualified", "incumbent"):
        return False
    if (any(route.get(k) != job[k] for k in ("task", "profile", "language"))
            or route.get("procedure") != job["inputs"]["procedure"]
            or route.get("rubric") != job["inputs"].get("rubric")):
        return False
    if (_failed(route) or route.get("tier") not in LEVELS
            or (task in JUDGEMENT and route["tier"] != "premium_model")):
        return False
    if route["status"] == "qualified":
        if any(route.get(field) is None for field in ("material_misses", "hard_failures")):
            return False
        evidence = [route.get(k) for k in ("plan", "blind_results", "noninferiority", "review", "held_out", "ledger")]
        if (not all(_pin(v) for v in evidence) or len(set(evidence)) != len(evidence)
                or route.get("noninferior") is not True or route.get("served_model") != route.get("model")
                or type(route.get("held_out_cases")) is not int or route["held_out_cases"] < 1
                or route.get("unit") not in UNITS or not _number(route.get("units_per_accept"))
                or not route["units_per_accept"]):
            return False
    if not all(_text(route.get(k)) for k in ("model", "effort", "provider", "id")):
        return False
    if not isinstance(live, dict) or live.get("available") is not True or live.get("included_only") is not True:
        return False
    if live.get("cash_fallback") is not False or live.get("paid_api") is not False:
        return False
    if any(route[k] != live.get(k) for k in ("model", "provider", "effort")):
        return False
    if not _text(live.get("actor")) or live["actor"].strip().casefold() == job["maker"].strip().casefold():
        return False
    if live.get("packet") != job["dedupe_key"] or live.get("regression") is not False:
        return False
    needs = MEDIA.get(task, set())
    if needs:
        if live.get("capability_test") != route.get("capability_test"):
            return False
        if live.get("opened_sha256") != job["inputs"]["media"] or not _pin(live.get("capability_test")):
            return False
        if task == "whole_film_review" and any(live.get("opened_" + k) != job["inputs"][k]
                                               for k in ("mix", "captions")):
            return False
        if not all(isinstance(x.get("capabilities"), list) and needs.issubset(x["capabilities"]) for x in (route, live)):
            return False
    return True


def select(job, routes=(), runtime=None, *, verified=frozenset(), failures=(), disagreement=False, busy=()):
    """Return one offline recommendation. No capability to launch jobs or clear gates."""
    _bound(job)
    task, key = job["task"], job["dedupe_key"]
    def answer(action, reason):
        return dict(action=action, reason=reason, packet=key)
    if key in busy or job["work_key"] in busy:
        return answer("DEFER", "already assigned")
    if task in SCRIPT:
        return answer("HOLD", "diagnose failed script") if failures or disagreement else answer("SCRIPT", task)
    if not isinstance(runtime, dict):
        return answer("HOLD", "no verified runtime")
    floor = 0 if task in SIMPLE else 1
    if disagreement or job["novel"] or (task in JUDGEMENT and not job["instructions"]):
        floor += 1
    if task in JUDGEMENT:
        floor = max(floor, 2)
    routes = list(routes)
    if any(not isinstance(r, dict) or not _text(r.get("id")) for r in routes):
        return answer("HOLD", "invalid registry")
    if len({r["id"] for r in routes}) != len(routes):
        return answer("HOLD", "ambiguous route")
    tiers = Counter()
    for rid in failures:
        prior = next((r for r in routes if r["id"] == rid), None)
        if (not prior or prior.get("tier") not in LEVELS or prior.get("task") != task
                or digest(prior) not in verified):
            return answer("HOLD", "unknown failure history")
        tiers[prior["tier"]] += 1
        if tiers[prior["tier"]] >= 2:
            floor = max(floor, LEVELS.index(prior["tier"]) + 1)
    # An alias cannot rehabilitate a failed provider, model and effort for the same task.
    blocked = {_identity(r) for r in routes if r.get("task") == task and digest(r) in verified
               and (r["id"] in failures or _failed(r)) and all(_text(x) for x in _identity(r))}
    eligible = [r for r in routes if _eligible(job, r, runtime.get(r["id"]), verified)
                and LEVELS.index(r["tier"]) >= floor and _identity(r) not in blocked
                and (r["status"] == "incumbent" or task in SPECIAL or floor == 2 or r["tier"] != "premium_model")]
    incumbents = [r for r in eligible if r["status"] == "incumbent"]
    eligible = [r for r in eligible if r["status"] == "qualified"]
    if not eligible and incumbents:
        lowest = min(LEVELS.index(r["tier"]) for r in incumbents)
        pool = [r for r in incumbents if LEVELS.index(r["tier"]) == lowest]
        if len(pool) != 1:
            return answer("HOLD", "ambiguous lowest incumbent tier")
        current = pool[0]
        return dict(answer("INCUMBENT", current["id"]), route_sha256=digest(current), model=current["model"],
                    provider=current["provider"], effort=current["effort"], independent_check_required=True)
    if not eligible:
        return answer("HOLD", "no qualified available route within authority")
    if len({r["unit"] for r in eligible}) != 1:
        return answer("HOLD", "incomparable unit basis")
    best = min(eligible, key=lambda r: (r["units_per_accept"], LEVELS.index(r["tier"]),
                                         r["effort"] not in ("medium", "low", "light"), r["id"]))
    return dict(answer("RECOMMEND", best["id"]), route_sha256=digest(best), model=best["model"],
                provider=best["provider"], effort=best["effort"])


def result_matches(job, decision, served, route, *, verified=frozenset()):
    """Identity check only. Even an exact match is not an independent verdict."""
    _bound(job)
    matched = ((decision.get("action") == "RECOMMEND" and route.get("status") == "qualified")
               or (decision.get("action") == "INCUMBENT" and route.get("status") == "incumbent"
                   and decision.get("independent_check_required") is True))
    return (matched
            and decision.get("route_sha256") == digest(route)
            and digest(route) in verified and decision.get("reason") == route["id"]
            and _eligible(job, route, served, verified)
            and all(route[k] == job[k] for k in ("task", "profile", "language"))
            and decision.get("packet") == served.get("packet") == job["dedupe_key"]
            and all(_text(decision.get(k)) and decision[k] == served.get(k) == route[k]
                    for k in ("provider", "model", "effort"))
            and _pin(served.get("output_sha256")))


def plan(jobs, cache, busy=(), routes=(), runtime=None, *, verified=frozenset(), history=None):
    """Read-through for successful deterministic results from the trusted local receipt index only."""
    seen = set(busy)
    out = []
    routes = tuple(routes)
    for job in jobs:
        key = job["work_key"]
        prior = (history or {}).get(key, {})
        action = select(job, routes, runtime, busy=seen, verified=verified,
                        failures=prior.get("failures", ()), disagreement=prior.get("disagreement", False))
        seen.add(key)
        cached = cache.get(key)
        if action["action"] == "SCRIPT" and job["task"] not in LIVE and cached and cached.get("result") == "passed":
            if cached.get("work_key") == key and _pin(cached.get("sha256")):
                try:
                    if file_pin(cached["path"]) == cached["sha256"]:
                        action.update(action="REUSE", reason="unchanged verified script output")
                except OSError:
                    pass
        out.append(action)
    return out


def screen(reference, observed):
    """Private development negatives only. Keep expected labels out of reviewer input."""
    _need(bool(reference) and set(reference) == set(observed), "incomplete or unrelated benchmark")
    misses, regressions = [], []
    for uid, truth in reference.items():
        response = observed[uid]
        _need(_pin(truth.get("input")) and truth["input"] == response.get("input"), "wrong revision")
        _need(isinstance(truth.get("required"), list) and truth["required"]
              and all(_text(t) for t in truth["required"]), "missing reference")
        _need(isinstance(response.get("detected"), list) and all(_text(t) for t in response["detected"]),
              "invalid observations")
        if Counter(truth["required"]) - Counter(response["detected"]):
            misses.append(uid)
        if response.get("hard_failure") is not False:
            regressions.append(uid)
    return dict(cases=len(reference), misses=sorted(misses), failures=sorted(regressions),
                status="DISQUALIFIED" if misses or regressions else "INSUFFICIENT_EVIDENCE")


def meter(events):
    """One title, one closed event per attempt. Units must have the same basis. No account or price data."""
    seen, units, owners = {}, defaultdict(list), {}
    for row in events:
        _need(all(_text(row.get(k)) for k in ("title", "shot", "attempt_id")), "event identity")
        key = row["attempt_id"]
        if key in seen:
            _need(row == seen[key], "conflicting duplicate")
            continue
        _need(row.get("result") in ("rejected", "held", "accepted", "reopened"), "result")
        _need(type(row.get("attempt")) is int and row["attempt"] > 0, "attempt number")
        _need(all(row.get(k) is None or _number(row[k]) for k in
                  ("tokens_in", "tokens_out", "elapsed_s", "compute_units", "seconds", "workers", "tool_calls")), "negative or nonfinite")
        _need(all(row.get(k) is None or type(row[k]) is int for k in ("tokens_in", "tokens_out", "workers", "tool_calls")), "count")
        if row.get("unit") is not None:
            _need(row["unit"] in UNITS, "unrecognized unit")
        if row.get("compute_units") is not None:
            _need(_pin(row.get("ledger_sha256")), "unbound compute units")
        if row["result"] == "accepted":
            _need(_pin(row.get("media")) and row.get("reviewed") == row["media"]
                  and _pin(row.get("evidence")) and _text(row.get("reviewer"))
                  and _text(row.get("maker")) and row["reviewer"].strip().casefold() != row["maker"].strip().casefold()
                  and (row.get("seconds") or 0) > 0, "unverified accepted event")
            _need(owners.setdefault(row["media"], row["shot"]) == row["shot"], "media counted twice")
        seen[key] = row
        units[(row["title"], row["shot"])].append(row)
    _need(len({r["title"] for r in seen.values()}) <= 1, "mixing titles")
    for rows in units.values():
        rows.sort(key=lambda x: x["attempt"])
        _need([x["attempt"] for x in rows] == list(range(1, len(rows)+1)), "ambiguous or gapped attempt history")
    accepted = [r[-1] for r in units.values() if r[-1]["result"] == "accepted"]
    seconds = sum(r["seconds"] for r in accepted)
    def total(field):
        vals = [r.get(field) for r in seen.values()]
        return sum(vals) if vals and None not in vals else None
    bases = {r.get("unit") for r in seen.values() if r.get("compute_units") is not None}
    _need(len(bases) <= 1 and all(_text(x) for x in bases), "unknown or mixed unit basis")
    cost = total("compute_units")
    if cost is not None:
        cost = sum(Decimal(str(r["compute_units"])) for r in seen.values())
    per_minute = benchplan.cost_per_accepted_second(cost, 0, Decimal(str(seconds)) / 60) if seconds and cost is not None else None
    per_shot = benchplan.cost_per_accepted_second(cost, 0, len(accepted)) if accepted and cost is not None else None
    checked = []
    for rows in units.values():
        last = None
        for r in rows:
            if r["result"] == "accepted":
                last = len(checked)
                checked.append(r.get("escaped"))
            elif r["result"] == "reopened" and last is not None:
                checked[last] = True
                last = None
    escape = sum(checked) / len(checked) if checked and all(type(x) is bool for x in checked) else None
    return dict(attempts=len(seen), accepted_shots=len(accepted), accepted_seconds=seconds,
                first_pass=sum(r["attempt"] == 1 for r in accepted)/len(units) if units else None,
                escape_rate=escape, rework=len(seen)-len(units), tokens_in=total("tokens_in"),
                tokens_out=total("tokens_out"), attempt_elapsed_s=total("elapsed_s"),
                workers=total("workers"), tool_calls=total("tool_calls"), unit=next(iter(bases), None),
                compute_units=float(cost) if cost is not None else None,
                units_per_shot=float(per_shot) if per_shot is not None else None,
                units_per_minute=float(per_minute) if per_minute is not None else None)


if __name__ == "__main__":
    # Bounded JSON on stdin. Deliberately no shell execution or provider adapters.
    import sys
    try:
        data = sys.stdin.buffer.read(1_048_577)
        _need(len(data) <= 1_048_576, "request too large")
        request = json.loads(data)
        action = request.pop("action")
        if action == "plan":
            _need(set(request) <= {"jobs", "busy"}, "no cache, runtime or trust override")
            _need(0 < len(request["jobs"]) <= 128, "batch size")
            packets = [packet(**item) for item in request.pop("jobs")]
            result = plan(packets, {}, **request)
        elif action == "meter":
            result = meter(**request)
        elif action == "screen":
            result = screen(**request)
        else:
            raise ValueError("unknown action")
        print(json.dumps(result, allow_nan=False))
    except (KeyError, TypeError, ValueError, OSError, AttributeError, OverflowError, RecursionError):
        print('{"action":"HOLD","reason":"invalid or incomplete input"}')
        sys.exit(2)
