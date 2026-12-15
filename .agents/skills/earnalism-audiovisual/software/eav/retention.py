"""retention: the per-film retention plan, made before shot planning is judged (growth engine design, "Retention plan" and
"Watched findings": the sagging middle, loop repetition and no listener hook or ending were the gaps seen in the closest
reference).

Input (`eav.retention-input/1`, written by the planner like any planner input; nothing here writes a line of script):
  {"schema", "film": "film-NN", "language",
   "cold_open": {"at_s", "line"},            the strongest line, in the first COLD_OPEN_MAX_S seconds
   "promise":   {"at_s", "line"},            optional: the stated promise (read by the benchmark)
   "beats":     [{"at_s", "kind": rehook|reveal|question, "line"}],
   "chapters":  [{"at_s", "title"}],         chapter cards (episode markers count as cards)
   "concepts":  [{"name", "device": analogy|number|none}],   optional (benchmark)
   "end_line":  {"line", "next"},            the closing line; it must name `next` (the next episode)
   "duration_s"}                             only when no shot plans are given
The film timeline comes from the scene shot plans (`film/film-NN/shots/<scene>.json`, scene by scene in order): each
shot's span and its motion asset (`asset` when the plan names one, else a Wan shot's subject).

`plan` returns `eav.retention-plan/1` with its findings; `check` is the pure rule check the rubric calls. Rules:
cold_open (<= 30 s), rehook_spacing (no stretch over 180 s without a new beat; cold open, beats, chapter cards and the end
line are beats), chapter_cards (every 3-6 min when the film runs past 6 min), loop_reuse (one motion asset on screen at
most LOOP_REUSE_MAX times), end_line (names the next episode). These are house targets from the design, not proven causes.
"""
import json
from pathlib import Path

SCHEMA = "eav.retention-plan/1"
INPUT_SCHEMA = "eav.retention-input/1"
DIR = Path("make") / "retention"
COLD_OPEN_MAX_S = 30.0
HOOK_WINDOW_S = 10.0   # advice: the strongest line lands inside the opening seconds a scrolling viewer decides in
REHOOK_MAX_S = 180.0
CHAPTER_S = (180.0, 360.0)
LOOP_REUSE_MAX = 2
BEAT_KINDS = ("rehook", "reveal", "question")
DEVICES = ("analogy", "number", "none")
RULES = ("cold_open", "rehook_spacing", "chapter_cards", "loop_reuse", "end_line")


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0


def _norm(t) -> str:
    return " ".join(str(t or "").split())


def timeline(shot_plans) -> list:
    """[{scene, n, start, end, motion, asset}] on the film's narrative timeline (scenes laid end to end)."""
    out, t0 = [], 0.0
    for sp in shot_plans:
        for s in sp.get("shots") or []:
            asset = s.get("asset") or (f"{s['motion']}:{_norm(s.get('subject')).casefold()}"
                                       if s.get("motion") in ("wan", "hosted", "sketch") else None)   # a clip shot (shotplan.CLIP_MOTIONS)
            out.append({"scene": sp["scene_id"], "n": s["n"], "start": round(t0 + s["start"], 3),
                        "end": round(t0 + s["end"], 3), "motion": s.get("motion"), "asset": asset})
        t0 += float(sp["seconds"])
    return out


def load_shot_plans(shots_dir) -> list:
    """The scene shot plans of one film (`<scene>.json`, not the planner inputs), in scene-id order."""
    d = Path(shots_dir)
    files = sorted(p for p in d.glob("*.json") if not p.name.endswith((".input.json", ".timing.json"))) if d.is_dir() else []
    return [json.loads(p.read_text(encoding="utf-8")) for p in files]


def _validate(inp) -> None:
    if not isinstance(inp, dict) or inp.get("schema") != INPUT_SCHEMA:
        raise ValueError(f"the retention input must be {INPUT_SCHEMA}")
    co = inp.get("cold_open")
    if not isinstance(co, dict) or not _num(co.get("at_s")) or not _norm(co.get("line")):
        raise ValueError("cold_open needs at_s and line")
    for i, b in enumerate(inp.get("beats") or []):
        if not isinstance(b, dict) or not _num(b.get("at_s")) or b.get("kind") not in BEAT_KINDS or not _norm(b.get("line")):
            raise ValueError(f"beats[{i}] needs at_s, kind ({'|'.join(BEAT_KINDS)}) and line")
    for i, c in enumerate(inp.get("chapters") or []):
        if not isinstance(c, dict) or not _num(c.get("at_s")) or not _norm(c.get("title")):
            raise ValueError(f"chapters[{i}] needs at_s and title")
    for i, c in enumerate(inp.get("concepts") or []):
        if not isinstance(c, dict) or not _norm(c.get("name")) or c.get("device") not in DEVICES:
            raise ValueError(f"concepts[{i}] needs name and device ({'|'.join(DEVICES)})")
    if not isinstance(inp.get("end_line"), dict):
        raise ValueError("end_line needs line and next")


def plan(inp, shot_plans=(), *, loop_reuse_max=LOOP_REUSE_MAX) -> dict:
    """The eav.retention-plan/1 document with its findings (no clock, deterministic)."""
    _validate(inp)
    shots = timeline(shot_plans)
    duration = shots[-1]["end"] if shots else inp.get("duration_s")
    if not _num(duration) or duration <= 0:
        raise ValueError("the film's length is unknown: give the shot plans or duration_s")
    beats = [{"at_s": float(inp["cold_open"]["at_s"]), "kind": "cold_open", "line": _norm(inp["cold_open"]["line"])}]
    beats += [{"at_s": float(b["at_s"]), "kind": b["kind"], "line": _norm(b["line"])} for b in inp.get("beats") or []]
    beats += [{"at_s": float(c["at_s"]), "kind": "chapter", "line": _norm(c["title"])} for c in inp.get("chapters") or []]
    end = inp["end_line"]
    beats.append({"at_s": float(duration), "kind": "end_line", "line": _norm(end.get("line"))})
    beats.sort(key=lambda b: (b["at_s"], b["kind"]))
    pr = inp.get("promise")
    doc = {"schema": SCHEMA, "film": inp.get("film"), "language": inp.get("language"), "duration_s": round(float(duration), 3),
           "beats": beats, "chapters": sorted(float(c["at_s"]) for c in inp.get("chapters") or []),
           "promise": {"at_s": float(pr["at_s"]), "line": _norm(pr.get("line"))} if isinstance(pr, dict) and _num(pr.get("at_s")) else None,
           "concepts": [{"name": _norm(c["name"]), "device": c["device"]} for c in inp.get("concepts") or []],
           "end_line": {"line": _norm(end.get("line")), "next": _norm(end.get("next"))},
           "shots": shots, "loop_reuse_max": loop_reuse_max}
    doc["findings"] = check(doc)
    return doc


def _f(rule, ok, detail) -> dict:
    return {"rule": rule, "status": "pass" if ok else "fail", "detail": detail}


def stretches(doc, rehook_max_s=REHOOK_MAX_S) -> list:
    """[(from_s, to_s)] longer than rehook_max_s with no new beat (film start and end count as edges)."""
    times = [0.0] + [b["at_s"] for b in doc["beats"]] + [doc["duration_s"]]
    return [(a, b) for a, b in zip(times, times[1:]) if b - a > rehook_max_s + 1e-9]


def longest_gap(doc) -> float:
    times = [0.0] + [b["at_s"] for b in doc["beats"]] + [doc["duration_s"]]
    return round(max(b - a for a, b in zip(times, times[1:])), 3)


def chapter_gaps(doc) -> list:
    c = doc["chapters"]
    return [round(b - a, 3) for a, b in zip(c, c[1:])]


def check(doc, *, rehook_max_s=REHOOK_MAX_S, chapter_s=CHAPTER_S, cold_open_max_s=COLD_OPEN_MAX_S) -> list:
    """The findings of a retention plan: one {rule, status: pass|fail, detail} per rule in RULES. Pure."""
    dur = doc["duration_s"]
    co = next((b for b in doc["beats"] if b["kind"] == "cold_open"), None)
    out = [_f("cold_open", co is not None and co["at_s"] <= cold_open_max_s,
              f"cold open at {co['at_s']:g} s (by {cold_open_max_s:g} s)" if co else "no cold open")]
    long_ = stretches(doc, rehook_max_s)
    out.append(_f("rehook_spacing", not long_, f"longest stretch without a new beat {longest_gap(doc):g} s (at most {rehook_max_s:g} s)"
                  + ("; flagged " + ", ".join(f"{a:g}-{b:g} s" for a, b in long_) if long_ else "")))
    lo, hi = chapter_s
    cards = doc["chapters"]
    if dur <= hi:
        out.append(_f("chapter_cards", True, f"a {dur:g} s film needs no chapter card"))
    else:
        edges = [0.0] + cards + [dur]
        bad = [f"{g:g} s between cards" for g in chapter_gaps(doc) if not lo <= g <= hi]
        bad += [f"{b - a:g} s without a card at the {side}" for side, (a, b) in (("start", edges[:2]), ("end", edges[-2:]))
                if b - a > hi + 1e-9] if cards else [f"no chapter card in {dur:g} s"]
        out.append(_f("chapter_cards", not bad, f"{len(cards)} card(s), every {lo / 60:g}-{hi / 60:g} min"
                      + (": " + "; ".join(bad) if bad else "")))
    uses = {}
    for s in doc["shots"]:
        if s["asset"]:
            uses[s["asset"]] = uses.get(s["asset"], 0) + 1
    over = sorted((a, n) for a, n in uses.items() if n > doc["loop_reuse_max"])
    out.append(_f("loop_reuse", not over, f"each motion asset at most {doc['loop_reuse_max']} time(s)"
                  + (": " + ", ".join(f"{a} x{n}" for a, n in over) if over else "")))
    end = doc["end_line"]
    named = bool(end["line"] and end["next"] and end["next"].casefold() in end["line"].casefold())
    out.append(_f("end_line", named, f"end line names the next episode ({end['next'] or 'none given'})"))
    return out


def path(root, target) -> Path:
    return Path(root) / DIR / f"{target}.json"


def write(root, doc) -> Path:
    p = path(root, doc["film"])
    data = (json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    if not (p.is_file() and p.read_bytes() == data):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return p


def read(root, target):
    try:
        doc = json.loads(path(root, target).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and doc.get("schema") == SCHEMA else None


PARALLAX_MIN_SHARE = 0.6   # house target (reference benchmark SoRVrgoNmwM moves every still): a warning, not a gate


def parallax_share(shot_plans) -> dict:
    """How much of the picture moves in depth. Over the film's still shots (motion glide or static; Wan clips move on
    their own, hosted and sketch clips likewise: none counts here): `layered` are glides with a depth map (camera.flat not set), `flat` are single-layer glides (faces,
    close-ups) and `static` do not move. `share` is layered / still shots; `ok` when it reaches PARALLAX_MIN_SHARE."""
    layered = flat = static = 0
    for sp in shot_plans:
        for s in sp.get("shots") or []:
            m = s.get("motion")
            if m == "glide":
                if (s.get("camera") or {}).get("flat"):
                    flat += 1
                else:
                    layered += 1
            elif m == "static":
                static += 1
    n = layered + flat + static
    share = round(layered / n, 3) if n else None
    return {"still_shots": n, "layered": layered, "flat": flat, "static": static, "share": share,
            "ok": share is None or share >= PARALLAX_MIN_SHARE}


def motif_chain(shot_plans) -> dict:
    """R8 across the film: every scene after the first should reuse a motif an earlier scene declared (case and spacing
    ignored). `unchained` lists the scene ids that declare motifs none of which an earlier scene declared; `undeclared`
    those that declare none. The first scene only seeds the set. Advice only: whether a motif is *changed* is the
    reviewer's call, this checks only that the thread is there."""
    seen, unchained, undeclared, n = set(), [], [], 0
    for i, sp in enumerate(shot_plans):
        mine = {" ".join(str(m).lower().split()) for m in (sp.get("motifs") or []) if str(m).strip()}
        sid = sp.get("scene_id") or str(i + 1)
        if i:
            n += 1
            if not mine:
                undeclared.append(sid)
            elif not mine & seen:
                unchained.append(sid)
        seen |= mine
    return {"scenes_checked": n, "unchained": unchained, "undeclared": undeclared,
            "ok": not unchained and not undeclared}


def hook_window(doc, window_s=HOOK_WINDOW_S) -> dict:
    """Advice stricter than the cold_open rule (30 s): is the cold-open line inside the first `window_s` seconds?
    {at_s, line, window_s, ok}; at_s None when the plan has no cold open. A house target, observed and unproven."""
    co = next((b for b in doc.get("beats", []) if b.get("kind") == "cold_open"), None)
    at = None if co is None else float(co["at_s"])
    return {"at_s": at, "line": None if co is None else co.get("line"), "window_s": window_s,
            "ok": at is not None and at <= window_s + 1e-9}


def cmd_retention(args):
    from .packaging import film_id
    target = film_id(args.film)
    inp = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if inp.get("film") not in (None, target):
        raise ValueError(f"the input is for {inp.get('film')}, not {target}")
    inp["film"] = target
    shots_dir = Path(args.shots_dir) if args.shots_dir else Path(args.root) / "film" / target / "shots"
    plans = load_shot_plans(shots_dir)
    doc = plan(inp, plans, loop_reuse_max=args.loop_reuse_max)
    p = write(args.root, doc)
    px = parallax_share(plans)
    if not px["ok"]:   # advice only: the depth move is a house target, not a fail
        print(f"warn  parallax: {px['layered']} of {px['still_shots']} still shots move in depth "
              f"({px['share']:.0%}; target {PARALLAX_MIN_SHARE:.0%}): add layered glides with depth maps")
    hw = hook_window(doc)
    if not hw["ok"] and hw["at_s"] is not None:   # advice only: the 30 s cold_open rule above is the gate
        print(f"warn  hook: the cold-open line lands at {hw['at_s']:g} s (house target: inside the first "
              f"{hw['window_s']:g} s): open on the strongest line or move it forward")
    mc = motif_chain(plans)
    if not mc["ok"]:   # advice only: the reviewer judges whether a reused motif is changed
        print(f"warn  motifs (R8): {len(mc['unchained'])} scene(s) declare no motif an earlier scene had"
              f"{' (' + ', '.join(map(str, mc['unchained'])) + ')' if mc['unchained'] else ''}, "
              f"{len(mc['undeclared'])} declare none{' (' + ', '.join(map(str, mc['undeclared'])) + ')' if mc['undeclared'] else ''}")
    for f in doc["findings"]:
        print(f"{f['status']:4}  {f['rule']}: {f['detail']}")
    print(f"Wrote {p} ({len(doc['beats'])} beats over {doc['duration_s']:g} s).")
    fails = [f["rule"] for f in doc["findings"] if f["status"] == "fail"]
    print(f"Next: {'revise the retention input for ' + ', '.join(fails) + ' and rerun' if fails else 'plan the shots against it'}")
    return 0
