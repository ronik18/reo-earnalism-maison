#!/usr/bin/env python3
"""Check a film's shot plan against references/cinematic-direction.md. Exit 1 on any finding."""
import json
import re
import sys

REAL = {"footage", "photo", "3d"}
SOURCES = REAL | {"data_viz", "2d"}
LICENCES = {"public-domain", "cc0", "cc-by", "stock-commercial", "own", "included-generator"}
PROOF = ("realism", "depth", "motion", "finish", "sound")


def check(plan):
    out, shots, assets = [], plan.get("shots") or [], plan.get("assets") or {}
    if not shots:
        return ["no shots"]
    total = sum(s.get("seconds", 0) for s in shots) or 1
    length = total + plan.get("end_seconds", 19)
    # DQ: the Ocean film only. DT: the Thakurda full-story film only, about 30 minutes.
    cap = {"DQ": 570, "DT": 1980}.get(plan.get("length_exemption"), 540)
    if length > cap:
        out.append(f"film runs {length:.0f} s with the end sequence; at most {cap}")
    share = lambda kinds: sum(s.get("seconds", 0) for s in shots if s.get("source") in kinds) / total
    if plan.get("filmable_world", True):
        if share(REAL) < 0.70:
            out.append(f"footage, photo and 3D are {share(REAL):.0%} of running time; at least 70% wanted")
        if share({"2d"}) > 0.15:
            out.append(f"flat 2D is {share({'2d'}):.0%}; at most 15%")
    run, last = 0, None
    for s in shots:
        n = s.get("id")
        if s.get("source") not in SOURCES:
            out.append(f"shot {n}: unknown source {s.get('source')!r}")
        if s.get("static_seconds", 0) > 6:
            out.append(f"shot {n}: unchanged for more than 6 s")
        layout = s.get("layout", "full")
        run = run + 1 if layout == last else 1
        last = layout
        if layout != "full" and run == 4:
            out.append(f"shot {n}: layout {layout!r} on more than 3 shots in a row")
        for t in s.get("texts") or []:
            need = max(2.0, t.get("words", 0) / 3 + 1)
            if t.get("cap_px", 0) < 30:
                out.append(f"shot {n}: text under 30 px cap height")
            if t.get("seconds", 0) + 1e-9 < need:
                out.append(f"shot {n}: text needs {need:.1f} s, has {t.get('seconds', 0)}")
        if not s.get("assets"):
            out.append(f"shot {n}: no asset recorded")
        out += [f"shot {n}: asset {a!r} is not registered" for a in s.get("assets") or [] if a not in assets]
    for name, a in assets.items():
        if a.get("licence") not in LICENCES:
            out.append(f"asset {name}: licence {a.get('licence')!r} not allowed")
        if a.get("commercial_use") != "yes":
            out.append(f"asset {name}: commercial use not established")
        if a.get("licence") != "own" and not a.get("source_url"):
            out.append(f"asset {name}: no source page")
        if not re.fullmatch(r"[0-9a-f]{64}", str(a.get("sha256", ""))):
            out.append(f"asset {name}: no sha256")
    used = {}
    for s in shots:
        if s.get("source") in ("footage", "photo"):
            for a in set(s.get("assets") or []):
                used[a] = used.get(a, 0) + 1
    out += [f"asset {a}: in {n} shots; at most 2" for a, n in used.items() if n > 2]
    if plan.get("score_asset") not in assets:
        out.append("no registered score")
    cues = plan.get("cue_sheet") or []
    if not any(c.get("kind") == "hook" and c.get("at", 99) <= 15 for c in cues):
        out.append("cue sheet: no hook in the first 15 s")
    if sum(c.get("kind") == "lift" for c in cues) < 3:
        out.append("cue sheet: fewer than 3 lifts")
    proof = plan.get("look_proof") or {}
    if not proof.get("reviewer") or proof.get("reviewer") == proof.get("maker"):
        out.append("look proof: no reviewer independent of the maker")
    out += [f"look proof: {k} not comparable to the benchmark" for k in PROOF
            if (proof.get("verdicts") or {}).get(k) not in ("COMPARABLE", "EXCEEDS")]
    return out


if __name__ == "__main__":
    findings = check(json.load(open(sys.argv[1], encoding="utf-8")))
    print("\n".join(findings) or "direction-check: ok")
    sys.exit(1 if findings else 0)
