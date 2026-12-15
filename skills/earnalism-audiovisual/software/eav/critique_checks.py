"""critique_checks: the measurable checks of the critique step (docs/superpowers/specs/2026-12-04-eav-critique-contract.md).

`load_facts` reads only files the pipeline already wrote for one film (shot plans, the retention plan, qc/report.json,
the cue mix records, the WebVTT, the rubric report); a missing or unreadable input leaves its key absent. Every check in
`CHECKS` is a pure function of that facts dict (no clock, no network, nothing written) and returns one `Check`:
  {"id", "dimension", "status": pass|fail|not_run|advisory, "measured", "threshold", "evidence": [relative paths], "note"}.
A check whose input is absent is `not_run`, never a pass. Thresholds are read from the modules that own them
(retention, benchmark, qc, languages, rubric); the one number defined here is BOUNDARY_STEP_DB.
"""
import json
from collections import Counter
from pathlib import Path

from . import benchmark, languages, qc, retention, rubric

Check = dict
PASS, FAIL, NOT_RUN = "pass", "fail", "not_run"
SHOT_TARGET = "shot_length"      # the id of the shot-length band in references/reference-benchmark.json
# Adjacent scenes whose measured residual voice-over-bed margin differs by more than this have an audible bed step at
# their boundary (an abrupt duck or swell). No existing module names such a limit; this is a house default, advisory
# in spirit, set to 3 dB (a just-noticeable level change in a continuous bed).
BOUNDARY_STEP_DB = 3.0
# A digital-zero run (qc's own gate: runs over qc.ZERO_RUN_S) counts as a silence gap at a scene boundary when it starts
# or ends within this many seconds of the boundary.
BOUNDARY_SLACK_S = 0.5


def _json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_facts(root, film) -> dict:
    """{key: value} for what is on disk; an absent or unreadable input leaves its key out. Keys: film, root, paths
    ({key: path relative to root}), shot_plans, retention, qc, mixes, vtt, rubric, rubric_fresh, benchmark, lang."""
    from .packaging import film_id
    target = film_id(film)
    root = Path(root)
    facts = {"film": target, "root": str(root), "paths": {}}

    def rel(p):
        return str(Path(p).relative_to(root))

    shots_dir = root / "film" / target / "shots"
    try:
        plans = retention.load_shot_plans(shots_dir)
        if plans:
            retention.timeline(plans)            # malformed plans leave the key absent
            facts["shot_plans"] = plans
            facts["paths"]["shot_plans"] = rel(shots_dir)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    plan = retention.read(root, target)
    if plan is not None:
        facts["retention"] = plan
        facts["paths"]["retention"] = rel(retention.path(root, target))
    qc_doc = _json(root / "qc" / "report.json")
    item = ((qc_doc or {}).get("items") or {}).get(target) if isinstance(qc_doc, dict) else None
    if isinstance(item, dict) and isinstance(item.get("gates"), dict):
        facts["qc"] = item
        facts["paths"]["qc"] = "qc/report.json"
    mixes = {}
    for p in sorted((root / "film" / target / "audio").glob("*.mix.json")):
        doc = _json(p)
        if isinstance(doc, dict):
            mixes[p.name[: -len(".mix.json")]] = doc
    if mixes:
        facts["mixes"] = mixes
        facts["paths"]["mixes"] = rel(root / "film" / target / "audio")
    vtt = root / "film" / target / f"{target}.vtt"
    try:
        facts["vtt"] = vtt.read_text(encoding="utf-8")
        facts["paths"]["vtt"] = rel(vtt)
    except OSError:
        pass
    cues = {}
    for p in sorted((root / "specs").glob("*.cue.json")):
        doc = _json(p)
        if isinstance(doc, dict) and isinstance(doc.get("tonic"), str):
            cues[p.name[: -len(".cue.json")]] = doc["tonic"]
    if cues:
        facts["cue_tonics"] = cues
        facts["paths"]["cue_tonics"] = "specs"
        arc = _json(root / "make" / "inputs" / "score-arc.json")
        if isinstance(arc, dict) and isinstance(arc.get("scenes"), dict):
            facts["score_arc"] = arc
            facts["paths"]["score_arc"] = "make/inputs/score-arc.json"
    rep, sha, side = rubric.read_report(root, target)
    if rep is not None:
        facts["rubric"] = rep
        facts["rubric_fresh"] = side is not None and side == sha     # the sidecar names these exact bytes
        facts["paths"]["rubric"] = rel(rubric.report_path(root, target))
    lang = (plan or {}).get("language") or (rep or {}).get("lang")
    if lang:
        facts["lang"] = lang
    if plan is not None or "qc" in facts:      # benchmark.measure reads exactly these two files
        facts["benchmark"] = benchmark.report(root, target)
        facts["paths"]["benchmark"] = "references/reference-benchmark.json"
    return facts


def _mk(cid, dim, status, measured, threshold, evidence, note="") -> Check:
    return {"id": cid, "dimension": dim, "status": status, "measured": measured, "threshold": threshold,
            "evidence": [e for e in evidence if e], "note": note}


def _paths(facts, *keys):
    return [facts.get("paths", {}).get(k) for k in keys if k in facts]


def _no(cid, dim, threshold, what) -> Check:
    return _mk(cid, dim, NOT_RUN, "not measured", threshold, [], f"missing input: {what}")


def _spans(facts):
    """[{scene, n, start, end, motion, asset}]: from the shot plans, else the retention plan's recorded shots."""
    if "shot_plans" in facts:
        return retention.timeline(facts["shot_plans"])
    return (facts.get("retention") or {}).get("shots") or []


def _spans_paths(facts):
    return _paths(facts, "shot_plans") if "shot_plans" in facts else _paths(facts, "retention")


# ---------------------------------------------------------------------------------------------- picture
def shot_length_band(facts) -> Check:
    bench = benchmark.load()
    tgt = next(t for t in bench["targets"] if t["id"] == SHOT_TARGET)
    spans = _spans(facts)
    if not spans:
        return _no("shot_length_band", "picture", tgt["band"], "shot plans or retention plan with shots")
    secs = [round(s["end"] - s["start"], 3) for s in spans]
    row = benchmark.compare({"targets": [tgt]}, {tgt["metric"]: secs})[0]
    return _mk("shot_length_band", "picture", row["status"], row["measured"], tgt["band"], _spans_paths(facts),
               "observed in the references, not proven; the benchmark judges the median")


def loop_reuse(facts) -> Check:
    spans = _spans(facts)
    cap = retention.LOOP_REUSE_MAX
    if not spans:
        return _no("loop_reuse", "picture", cap, "shot plans or retention plan with shots")
    uses = Counter(s["asset"] for s in spans if s.get("asset"))
    over = sorted((a, n) for a, n in uses.items() if n > cap)
    measured = ", ".join(f"{a} x{n}" for a, n in over) if over else f"max {max(uses.values(), default=0)} use(s) of any asset"
    return _mk("loop_reuse", "picture", FAIL if over else PASS, measured, cap, _spans_paths(facts),
               "a motion asset may be on screen at most this many times")


# ---------------------------------------------------------------------------------------------- voice
def _margin_rows(facts):
    """{scene: {music_db, residual_db}} from the qc report's margin gate, else from the cue records (no residual)."""
    qm = ((facts.get("qc") or {}).get("gates") or {}).get("margin")
    if isinstance(qm, dict) and qm:
        return {s: {"music_db": r.get("music_db"), "residual_db": r.get("residual_db")} for s, r in sorted(qm.items())}, "qc"
    mixes = facts.get("mixes") or {}
    rows = {s: {"music_db": m.get("voice_over_music_db"), "residual_db": None} for s, m in sorted(mixes.items())
            if m.get("voice_over_music_db") is not None}
    return (rows, "mixes") if rows else ({}, None)


def voice_music_margin(facts) -> Check:
    lo, hi = qc.MARGIN_RANGE
    thr = {"music_db": [lo, hi], "residual_db_min": qc.RESIDUAL_MARGIN_MIN}
    rows, src = _margin_rows(facts)
    if not rows:
        return _no("voice_music_margin", "voice", thr, "qc margin gate or cue mix records")
    bad = [s for s, r in rows.items() if not (isinstance(r["music_db"], (int, float)) and lo <= r["music_db"] <= hi)]
    bad += [s for s, r in rows.items() if s not in bad and src == "qc"
            and not (isinstance(r["residual_db"], (int, float)) and r["residual_db"] >= qc.RESIDUAL_MARGIN_MIN)]
    ev = _paths(facts, "qc" if src == "qc" else "mixes")
    if bad:
        return _mk("voice_music_margin", "voice", FAIL, f"outside the margin in scene(s) {', '.join(sorted(bad))}", thr, ev)
    if src != "qc":
        return _mk("voice_music_margin", "voice", NOT_RUN, f"music margin ok in {len(rows)} scene(s); residual not measured",
                   thr, ev, "the residual margin (voice over bed) comes from the qc report, which is absent")
    return _mk("voice_music_margin", "voice", PASS, f"{len(rows)} scene(s) within the margin", thr, ev)


# ---------------------------------------------------------------------------------------------- transitions
def _boundaries(plans):
    out, t = [], 0.0
    for sp in plans[:-1]:
        t += float(sp["seconds"])
        out.append((sp["scene_id"], round(t, 3)))
    return out


def transition_gaps(facts) -> Check:
    thr = {"silence_run_s_over": qc.ZERO_RUN_S, "slack_s": BOUNDARY_SLACK_S, "residual_step_db_max": BOUNDARY_STEP_DB}
    plans = facts.get("shot_plans")
    zero = ((facts.get("qc") or {}).get("gates") or {}).get("digital_zero")
    if not plans or not isinstance(zero, list):
        return _no("transition_gaps", "transitions", thr, "shot plans and the qc digital_zero gate")
    bounds = _boundaries(plans)
    problems = []
    for scene, at in bounds:
        for a, b in zero:
            if a - BOUNDARY_SLACK_S <= at <= b + BOUNDARY_SLACK_S:
                problems.append(f"silence {a:g}-{b:g} s at the end of {scene} ({at:g} s)")
    qm = ((facts.get("qc") or {}).get("gates") or {}).get("margin")
    stepped = False
    if isinstance(qm, dict):
        order = [sp["scene_id"] for sp in plans]
        res = [(s, (qm.get(s) or {}).get("residual_db")) for s in order]
        for (s1, r1), (s2, r2) in zip(res, res[1:]):
            if isinstance(r1, (int, float)) and isinstance(r2, (int, float)):
                stepped = True
                if abs(r1 - r2) > BOUNDARY_STEP_DB:
                    problems.append(f"bed margin steps {abs(r1 - r2):.1f} dB from {s1} to {s2}")
    ev = _paths(facts, "shot_plans", "qc")
    if problems:
        return _mk("transition_gaps", "transitions", FAIL, "; ".join(problems), thr, ev)
    note = "" if stepped else "silence checked; no per-scene residual margins to check for an abrupt duck"
    return _mk("transition_gaps", "transitions", PASS, f"{len(bounds)} scene boundary(ies) clean", thr, ev, note)


# ---------------------------------------------------------------------------------------------- score
SCORE_MIN_SCENES = 8       # a film shorter than this may keep one key


def score_variety(facts) -> Check:
    """The film's score changes with its scenes: each scene's cue tonic is its arc palette's tonic (so a calm D dorian
    scene and an angry E phrygian one do not sound alike), and, with no arc, a film of SCORE_MIN_SCENES or more scenes
    does not sit in one key throughout. Catches a Bengali pilot's cut (28 scenes, one E phrygian motif, arc palettes
    D/E/C/A never rendered). Reads specs/<scene>.cue.json and make/inputs/score-arc.json."""
    thr = {"min_scenes_for_one_key": SCORE_MIN_SCENES}
    cues = facts.get("cue_tonics")
    if not cues:
        return _no("score_variety", "score", thr, "specs/<scene>.cue.json files")
    arc, ev = facts.get("score_arc"), _paths(facts, "cue_tonics", "score_arc")
    if arc:
        pal = {sid: (v.get("palette") or {}).get("tonic") for sid, v in arc["scenes"].items() if sid in cues}
        bad = sorted(sid for sid, t in pal.items() if t and t != cues[sid])
        want = {t for t in pal.values() if t}
        if bad:
            return _mk("score_variety", "score", FAIL,
                       f"{len(bad)} of {len(pal)} scene(s) are scored in a key other than the arc palette's "
                       f"(cue tonics {sorted(set(cues[s] for s in bad))}, arc {sorted(want)}); first: {', '.join(bad[:4])}",
                       thr, ev, "render each scene in its palette (compose.scene_motif) and rewrite its cue spec")
        return _mk("score_variety", "score", PASS, f"{len(pal)} scene(s) in their arc palette's key ({len(want)} key(s))",
                   thr, ev)
    keys = set(cues.values())
    if len(cues) >= SCORE_MIN_SCENES and len(keys) == 1:
        return _mk("score_variety", "score", FAIL, f"all {len(cues)} scene(s) are in one key ({next(iter(keys))})", thr, ev,
                   "no score arc to compare: vary the key and mode with the scene mood")
    return _mk("score_variety", "score", PASS, f"{len(keys)} key(s) over {len(cues)} scene(s)", thr, ev)


# ---------------------------------------------------------------------------------------------- captions
def caption_cps(facts) -> Check:
    lang = facts.get("lang") or ""
    cap = languages.caption_cps(lang)
    thr = f"at most {cap:g} characters/s ({lang or 'default'})"
    if "vtt" not in facts:
        return _no("caption_cps", "captions", thr, "the film's WebVTT")
    fast = [p for p in qc.check_captions(facts["vtt"], lang) if rubric.CPS_WORDS in p]
    ev = _paths(facts, "vtt")
    if fast:
        return _mk("caption_cps", "captions", FAIL, f"{len(fast)} cue(s) too fast: " + "; ".join(fast[:5]), thr, ev)
    return _mk("caption_cps", "captions", PASS, "every cue within the reading speed", thr, ev)


# ---------------------------------------------------------------------------------------------- retention
def _retention_row(facts, cid, rule, threshold):
    if "retention" not in facts:
        return None, _no(cid, "retention", threshold, "the retention plan (make/retention/<film>.json)")
    row = next((f for f in retention.check(facts["retention"]) if f["rule"] == rule), None)
    if row is None:
        return None, _no(cid, "retention", threshold, f"the retention plan has no rule {rule}")
    return row, None


def hook_first_30s(facts) -> Check:
    thr = f"cold open by {retention.COLD_OPEN_MAX_S:g} s"
    row, miss = _retention_row(facts, "hook_first_30s", "cold_open", thr)
    return miss or _mk("hook_first_30s", "retention", row["status"], row["detail"], thr, _paths(facts, "retention"))


def ending_line(facts) -> Check:
    thr = "the end line names the next episode"
    row, miss = _retention_row(facts, "ending_line", "end_line", thr)
    return miss or _mk("ending_line", "retention", row["status"], row["detail"], thr, _paths(facts, "retention"))


# ---------------------------------------------------------------------------------------------- wrappers
def rubric_report(facts) -> Check:
    thr = "rubric verdict ready_for_owner"
    rep = facts.get("rubric")
    if rep is None:
        return _no("rubric_report", "score", thr, "the rubric report (make/review/rubric-<film>.json)")
    ev = _paths(facts, "rubric")
    if not facts.get("rubric_fresh"):
        return _mk("rubric_report", "score", NOT_RUN, "stale or unsealed report", thr, ev,
                   "the report's sha256 sidecar is missing or does not match; rerun the rubric")
    if rep.get("verdict") == "ready_for_owner":
        return _mk("rubric_report", "score", PASS, "ready_for_owner", thr, ev, "a proposal for the owner's watch, not an approval")
    fails = rep.get("blocking_fails") or []
    return _mk("rubric_report", "score", FAIL, f"blocked: {', '.join(map(str, fails)) or 'no ids recorded'}", thr, ev)


def retention_plan(facts) -> Check:
    thr = f"all {len(retention.RULES)} retention rules pass"
    if "retention" not in facts:
        return _no("retention_plan", "retention", thr, "the retention plan (make/retention/<film>.json)")
    rows = retention.check(facts["retention"])
    bad = [r["rule"] for r in rows if r["status"] != PASS]
    return _mk("retention_plan", "retention", FAIL if bad else PASS,
               f"failing: {', '.join(bad)}" if bad else f"{len(rows)} of {len(rows)} rules pass", thr, _paths(facts, "retention"),
               "house targets from the design, not proven causes")


def benchmark_targets(facts) -> Check:
    thr = "every reference-benchmark target measured and met"
    rep = facts.get("benchmark")
    if rep is None:
        return _no("benchmark_targets", "score", thr, "the retention plan or the qc report")
    rows = rep["targets"]
    bad = [r["id"] for r in rows if r["status"] == FAIL]
    unmeasured = [r["id"] for r in rows if r["status"] == NOT_RUN]
    status = FAIL if bad else NOT_RUN if unmeasured else PASS
    measured = f"{len(rows) - len(unmeasured)} of {len(rows)} measured; off: {', '.join(bad) or 'none'}"
    return _mk("benchmark_targets", "score", status, measured, thr, _paths(facts, "benchmark"),
               "targets observed in the owner's references, proven: false; a pass predicts nothing")


CHECKS = {f.__name__: f for f in (shot_length_band, loop_reuse, voice_music_margin, transition_gaps, score_variety, caption_cps,
                                  hook_first_30s, ending_line, rubric_report, retention_plan, benchmark_targets)}


def run_all(root, film, only=None) -> list:
    """The Checks for one film, in CHECKS order (or just `only`); an unknown id is a ValueError. A check whose input
    is present but malformed is not_run, never a pass."""
    ids = list(CHECKS) if only is None else list(only)
    unknown = [i for i in ids if i not in CHECKS]
    if unknown:
        raise ValueError(f"unknown check id(s): {', '.join(unknown)} (known: {', '.join(CHECKS)})")
    facts = load_facts(root, film)
    out = []
    for cid in (c for c in CHECKS if c in ids):
        try:
            out.append(CHECKS[cid](facts))
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            out.append(_mk(cid, "score", NOT_RUN, "unreadable input", None, [], f"{type(e).__name__}: {e}"))
    return out
