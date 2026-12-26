"""Episodes of a film: the partition on scene ends, the cue list in the contract's shape and its validator.

A film plays as numbered 3-5 minute episodes on one MP4 (episodic films design 7.1 and 7.4). `partition` cuts the
film's scenes into runs of whole scenes, `plan_film` does it for a title and writes `episodes.plan.json`,
`cue_list` turns the plan and the frame-aligned scene starts into `film.episodes.json`
(contracts/film-episodes.schema.json, `earnalism.audiovisual-film-episodes.v1`) and `validate` implements every
rule of the contract (E-SHAPE first, then E-NUMBERING, E-CONTIGUOUS, E-LENGTH, E-ACTS, E-RECAP, E-TITLE).

Everything is on the FILM timeline: the 4 s title card sits before episode 1 and the credits and END card after the
last episode, so the episode bounds count them (D7). Nothing here calls a provider.
"""
import hashlib
import json
import re
from pathlib import Path

SCHEMA = "earnalism.audiovisual-film-episodes.v1"
PLAN_SCHEMA = "eav.episodes-plan/1"
TARGET_S = (180.0, 300.0)       # full marks for the length score (E4)
HARD_S = (150.0, 360.0)         # a partition outside these bounds is refused
CENTER_S = 240.0                # the partition minimises the summed squared distance from this
PEAK_PENALTY = 2500.0           # an end on a scene whose peak cannot close an episode costs as a 50 s miss
PEAK_BAND = (0.75, 0.85)        # E3: the closing peak lies at 75-85 % of its scene
RECAP_S = (10.0, 15.0)
NIL_UNIT = "00000000-0000-0000-0000-000000000000"   # a film whose plan names no single unit: bundle-film binds it
_EPS = 1e-6

# The episode score (design 7.2.2): E1-E4, per episode out of 100; the film's score is its lowest episode.
GATE = 80
WEIGHTS = {"E1": 25, "E2": 25, "E3": 30, "E4": 20}
SCORE_SCHEMA = "earnalism.audiovisual-episode-score.v1"
REVIEW_SCHEMA = "earnalism.audiovisual-episode-review.v1"
REQUEST_SCHEMA = "earnalism.audiovisual-episode-review-request.v1"
REVIEWER = "claude-root-session"   # adherence.REVIEWER: only root's session writes the turn review
ONSET_MAX_S, HOOK_WINDOW_S, HOOK_SHOTS = 2.0, 10.0, 2
PLACE_FULL, PLACE_ZERO = (0.55, 0.90), (0.30, 1.00)   # E2: peak position as a share of the episode
STRONG, OK_STRONG = 85.0, 75.0                         # E2: the main peak shot's score


# ====================================================================================== the partition
def _acts_of(scenes: list) -> tuple:
    """(act runs [(first, last+1, act)], boundaries b where scene b-1 and scene b are in different acts)."""
    runs, start = [], 0
    for i in range(1, len(scenes) + 1):
        if i == len(scenes) or scenes[i]["act"] != scenes[start]["act"]:
            runs.append((start, i, scenes[start]["act"]))
            start = i
    return runs, [r[0] for r in runs[1:]]


def partition(scenes: list, head_s: float, tail_s: float) -> list:
    """Cut `scenes` ({scene_id, seconds, act, peak_ok}, in film order, seconds frame-aligned) into episodes of whole
    scenes. Returns [{n, act, scenes: [ids], seconds}], `seconds` on the film timeline (episode 1 includes the
    title card `head_s`, the last the credits and END card `tail_s`).

    A dynamic programme over scene ends minimises the sum of (length - 240 s)^2, subject to every episode lying in
    HARD_S. An act boundary (the heading opens a scene) is always an episode boundary, except next to an act shorter
    than HARD_S[0] (counting the title card or credits when it holds them): that act has no episode of its own, so a
    neighbouring episode may cross its heading, at most one heading per episode. An episode that ends on a scene whose
    peak cannot close it (peak_ok false) pays PEAK_PENALTY, except the last, which ends on the story's last line.
    ValueError when no partition meets HARD_S."""
    n = len(scenes)
    if n == 0:
        raise ValueError("a film with no scenes has no episodes")
    sec = [float(s["seconds"]) for s in scenes]
    if any(x <= 0 for x in sec):
        raise ValueError("every scene needs a positive length")
    pre = [0.0]
    for x in sec:
        pre.append(pre[-1] + x)
    runs, bounds = _acts_of(scenes)
    soft = set()
    for k, (a, b, _) in enumerate(runs):
        length = pre[b] - pre[a] + (head_s if a == 0 else 0.0) + (tail_s if b == n else 0.0)
        if length < HARD_S[0] - _EPS and len(runs) > 1:   # too short to stand alone: its edges may be crossed
            if a > 0:
                soft.add(a)
            if b < n:
                soft.add(b)
    forced_at = [0] * (n + 1)   # forced_at[i]: forced boundaries b <= i;  soft_at likewise
    soft_at = [0] * (n + 1)
    for i in range(1, n + 1):
        forced_at[i] = forced_at[i - 1] + (1 if i in bounds and i not in soft else 0)
        soft_at[i] = soft_at[i - 1] + (1 if i in soft else 0)
    inf = float("inf")
    best, back = [inf] * (n + 1), [0] * (n + 1)
    best[0] = 0.0
    for j in range(1, n + 1):
        for i in range(j):
            if best[i] == inf:
                continue
            # boundaries strictly inside the episode scenes[i:j] are i+1 .. j-1
            if forced_at[j - 1] - forced_at[i] > 0 or soft_at[j - 1] - soft_at[i] > 1:
                continue
            length = pre[j] - pre[i] + (head_s if i == 0 else 0.0) + (tail_s if j == n else 0.0)
            if not HARD_S[0] - _EPS <= length <= HARD_S[1] + _EPS:
                continue
            cost = best[i] + (length - CENTER_S) ** 2
            if j < n and not scenes[j - 1].get("peak_ok", True):
                cost += PEAK_PENALTY
            if cost < best[j] - 1e-9:
                best[j], back[j] = cost, i
    if best[n] == inf:
        raise ValueError(_infeasible(scenes, sec, pre, runs, head_s, tail_s))
    cuts, j = [], n
    while j > 0:
        cuts.append((back[j], j))
        j = back[j]
    out = []
    for k, (i, j) in enumerate(reversed(cuts), 1):
        length = pre[j] - pre[i] + (head_s if i == 0 else 0.0) + (tail_s if j == n else 0.0)
        out.append({"n": k, "act": scenes[i]["act"], "scenes": [s["scene_id"] for s in scenes[i:j]],
                    "seconds": round(length, 3)})
    return out


def _infeasible(scenes, sec, pre, runs, head_s, tail_s) -> str:
    n = len(scenes)
    longest = max(range(n), key=lambda i: sec[i])
    parts = [f"no partition of the film's {n} scene(s) into episodes of {HARD_S[0]:g}-{HARD_S[1]:g} s exists "
             f"(film timeline: {head_s:g} s title card first, {tail_s:g} s credits and END card last, "
             f"{pre[n] + head_s + tail_s:.1f} s in all)"]
    for a, b, act in runs:
        length = pre[b] - pre[a] + (head_s if a == 0 else 0.0) + (tail_s if b == n else 0.0)
        if len(runs) > 1 or length < HARD_S[0] or length > HARD_S[1]:
            parts.append(f"act {act if act is not None else '-'} (scenes {scenes[a]['scene_id']}-"
                         f"{scenes[b - 1]['scene_id']}) runs {length:.1f} s")
    parts.append(f"the longest scene is {scenes[longest]['scene_id']} at {sec[longest]:.1f} s")
    return "; ".join(parts) + ". Re-scene the title (free): split a long scene or merge short ones"


# ====================================================================================== plan_film
def plan_path(film_dir) -> Path:
    return Path(film_dir) / "episodes.plan.json"


def read_plan(film_dir):
    """The film's episodes.plan.json, or None when it has none."""
    p = plan_path(film_dir)
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


class HeadingInsideScene(ValueError):
    """A chapter heading that is not the first line of its scene; `.scene_id` names it."""

    def __init__(self, scene_id: str):
        self.scene_id = scene_id
        super().__init__(f"scene {scene_id} has a chapter heading that is not its first line: a heading must open a "
                         f"scene (an act starts at a scene start), so the title has to be re-scened at that heading")


def _heading_title(line: str) -> str:
    return re.sub(r"^\s*#+\s*", "", line).strip().rstrip("।.").strip()


def _scene_heading(sc: dict, film) -> tuple:
    """(title or None, True when a heading line is NOT the scene's first line). A heading opens a scene."""
    lines = [ln for ln in sc["text"].splitlines() if ln.strip()]
    heads = [i for i, ln in enumerate(lines) if film._is_heading(ln)]
    if not heads:
        return None, False
    if heads != [0]:
        return None, True
    return _heading_title(lines[0]), False


def _peak_ok(film_dir, sid: str) -> bool:
    """True when the scene's shot plan (if it has one) puts its peak where E3 wants it, 75-85 % of the scene;
    a scene with no shot plan yet is not judged."""
    from . import shotplan
    p = shotplan.paths(film_dir, sid)["plan"]
    if not p.is_file():
        return True
    sp = json.loads(p.read_text(encoding="utf-8"))
    pk, secs = sp.get("peak"), sp.get("seconds")
    if not isinstance(pk, dict) or not isinstance(pk.get("at"), (int, float)) or not secs:
        return False
    return PEAK_BAND[0] - _EPS <= pk["at"] / secs <= PEAK_BAND[1] + _EPS


def _scene_seconds(film_dir, sid: str):
    from . import shotplan
    p = shotplan.paths(film_dir, sid)["dir"] / f"{sid}.timing.json"
    if p.is_file():
        v = json.loads(p.read_text(encoding="utf-8")).get("length_s")
        if isinstance(v, (int, float)) and v > 0:
            return float(v)
    pl = shotplan.paths(film_dir, sid)["plan"]
    if pl.is_file():
        v = json.loads(pl.read_text(encoding="utf-8")).get("seconds")
        if isinstance(v, (int, float)) and v > 0:
            return float(v)
    return None


def plan_film(root, film_no: int) -> dict:
    """Partition film `film_no` of the title at `root` on its measured scene timing and write
    film/film-NN/episodes.plan.json. ValueError (with what to fix) when a scene has no timing, a heading sits inside
    a scene, or no partition meets HARD_S."""
    from . import film
    root = Path(root)
    plan_json = root / "plan.json"
    if not plan_json.is_file():
        raise ValueError("no scene plan yet: run plan first")
    films = json.loads(plan_json.read_text(encoding="utf-8"))["plan"]["films"]
    if not 1 <= film_no <= len(films):
        raise ValueError(f"film {film_no} is not in the plan ({len(films)} films)")
    scs = films[film_no - 1]["scenes"]
    film_dir = root / "film" / f"film-{film_no:02d}"
    secs = [_scene_seconds(film_dir, sc["scene_id"]) for sc in scs]
    missing = [sc["scene_id"] for sc, s in zip(scs, secs) if s is None]
    if missing:
        raise ValueError(f"no measured timing for scene(s) {', '.join(missing)}: run scene-timing for each "
                         f"(episodes are planned on measured narration, never on estimates)")
    frames = film.scene_frames(secs)
    acts, rows, act_no = [], [], 0
    for sc, fr in zip(scs, frames):
        title, inside = _scene_heading(sc, film)
        if inside:
            raise HeadingInsideScene(sc["scene_id"])
        if title is not None:
            act_no += 1
            acts.append({"n": act_no, "title": title, "scene": sc["scene_id"]})
        rows.append({"scene_id": sc["scene_id"], "seconds": fr / film.SHOT_FPS,
                     "act": act_no if acts else None, "peak_ok": _peak_ok(film_dir, sc["scene_id"])})
    if acts and rows[0]["act"] is None:   # text before the first heading belongs to act 1, which then starts at 0
        for r in rows:
            if r["act"] is None:
                r["act"] = 1
    head_s, tail_s = film.TITLE_S, film.CREDITS_S + film.END_CARD_S
    parts = partition(rows, head_s, tail_s)
    where = {}
    for p in parts:
        for k, sid in enumerate(p["scenes"]):
            where[sid] = {"episode": p["n"], "episode_end": k == len(p["scenes"]) - 1}
    doc = {"schema": PLAN_SCHEMA, "film": film_no, "head_s": head_s, "tail_s": tail_s, "acts": acts,
           "episodes": parts, "scenes": where}
    film_dir.mkdir(parents=True, exist_ok=True)
    plan_path(film_dir).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return doc


# ====================================================================================== the cue list
def _ms(seconds: float) -> int:
    return int(round(seconds * 1000))


def _scene_order(plan: dict) -> list:
    return [sid for e in plan["episodes"] for sid in e["scenes"]]


def acts_for(plan: dict, starts_s: list) -> list:
    """The cue list's acts [{n, title, start_ms}]: an act starts where its first scene does; act 1 starts at 0 (the
    title card), also when text precedes its heading (that text belongs to act 1)."""
    order = _scene_order(plan)
    out = []
    for k, a in enumerate(plan.get("acts") or []):
        i = order.index(a["scene"])
        out.append({"n": a["n"], "title": a["title"],
                    "start_ms": 0 if k == 0 or i == 0 else _ms(plan["head_s"] + starts_s[i])})
    return out


def cue_list(plan: dict, starts_s: list, duration_ms: int, unit_id: str, mp4_sha256: str, names: dict,
             acts: list, recaps: dict) -> dict:
    """film.episodes.json in the contract's shape. `starts_s` are the frame-aligned scene starts in film order,
    WITHOUT the title card (the film's own `starts`); episode 1 starts at 0 ms (the title card), episode k at the
    title card plus its first scene's start, the last ends at `duration_ms`. `names` maps episode number to its
    phrase (missing: the draft placeholder "Episode n", which bundle-film refuses); `recaps` maps episode number to
    (start_ms, end_ms) (episode 1 never has one)."""
    order = _scene_order(plan)
    if len(starts_s) != len(order):
        raise ValueError(f"{len(starts_s)} scene start(s) for the plan's {len(order)} scene(s)")
    first = {}
    for e in plan["episodes"]:
        first[e["n"]] = order.index(e["scenes"][0])
    eps = []
    for k, e in enumerate(plan["episodes"]):
        start = 0 if k == 0 else _ms(plan["head_s"] + starts_s[first[e["n"]]])
        nxt = plan["episodes"][k + 1] if k + 1 < len(plan["episodes"]) else None
        end = _ms(plan["head_s"] + starts_s[first[nxt["n"]]]) if nxt else int(duration_ms)
        r = recaps.get(e["n"]) if k else None
        eps.append({"n": e["n"], "act": e["act"], "title": names.get(e["n"]) or f"Episode {e['n']}",
                    "start_ms": start, "end_ms": end,
                    "recap": {"start_ms": int(r[0]), "end_ms": int(r[1])} if r else None})
    return {"schema": SCHEMA, "unit_id": unit_id, "mp4_sha256": mp4_sha256, "duration_ms": int(duration_ms),
            "acts": [dict(a) for a in acts], "episodes": eps}


def snap_recaps(bounds_ms: list, peaks_ms: list, clauses_ms: list) -> dict:
    """{episode number: (start_ms, end_ms)} for episodes 2..N: a 10-15 s span of the PREVIOUS episode, both ends on
    clause edges, that ends on the first clause end at or after that episode's last peak and starts at or before the
    peak (so it covers the turn). `bounds_ms[k]` is episode k+1's (start, end), `peaks_ms[k]` the film-timeline ms
    of its last peak or None, `clauses_ms` every clause (start, end) of the film. An episode with no fitting span
    gets none (its recap is null)."""
    lo, hi = int(RECAP_S[0] * 1000), int(RECAP_S[1] * 1000)
    out = {}
    for k in range(1, len(bounds_ms)):
        ps, pe = bounds_ms[k - 1]
        peak = peaks_ms[k - 1]
        if peak is None or not ps <= peak <= pe:
            continue
        inside = [(a, b) for a, b in clauses_ms if ps <= a and b <= pe]
        starts = sorted({a for a, _ in inside})
        for end in sorted({b for _, b in inside if b >= peak}):
            fit = [a for a in starts if lo <= end - a <= hi and a <= peak]
            if fit:
                out[k + 1] = (min(fit, key=lambda a: abs((end - a) - (lo + hi) / 2)), end)
                break
    return out


def placeholder_titles(doc: dict) -> list:
    """Episode numbers whose title is still the draft placeholder ("Episode n", or "Episode n · ...": the player
    adds that prefix itself)."""
    bad = []
    for e in doc.get("episodes", []):
        t = str(e.get("title", "")).strip().casefold()
        n = e.get("n")
        if t == f"episode {n}" or t.startswith(f"episode {n} ·") or t.startswith(f"episode {n}:"):
            bad.append(n)
    return bad


# ====================================================================================== validate
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_SHA = re.compile(r"[0-9a-f]{64}")
_TITLE = re.compile(r"\S(?:[^\n\r]*\S)?")


def _int(v, lo=None) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and (lo is None or v >= lo)


def _shape(doc) -> bool:
    """The schema's structure: keys exactly, types, const, patterns and minimums (titles' bounds are E-TITLE)."""
    if not isinstance(doc, dict) or set(doc) != {"schema", "unit_id", "mp4_sha256", "duration_ms", "acts", "episodes"}:
        return False
    if doc["schema"] != SCHEMA:
        return False
    if not (isinstance(doc["unit_id"], str) and _UUID.fullmatch(doc["unit_id"])):
        return False
    if not (isinstance(doc["mp4_sha256"], str) and _SHA.fullmatch(doc["mp4_sha256"])):
        return False
    if not _int(doc["duration_ms"], 1):
        return False
    if not isinstance(doc["acts"], list) or not isinstance(doc["episodes"], list) or not doc["episodes"]:
        return False
    for a in doc["acts"]:
        if not (isinstance(a, dict) and set(a) == {"n", "title", "start_ms"} and _int(a["n"], 1)
                and isinstance(a["title"], str) and _int(a["start_ms"], 0)):
            return False
    for e in doc["episodes"]:
        if not (isinstance(e, dict) and set(e) == {"n", "act", "title", "start_ms", "end_ms", "recap"}
                and _int(e["n"], 1) and (e["act"] is None or _int(e["act"], 1)) and isinstance(e["title"], str)
                and _int(e["start_ms"], 0) and _int(e["end_ms"], 1)):
            return False
        r = e["recap"]
        if r is not None and not (isinstance(r, dict) and set(r) == {"start_ms", "end_ms"}
                                  and _int(r["start_ms"], 0) and _int(r["end_ms"], 1)):
            return False
    return True


def _title_ok(t: str) -> bool:
    return 1 <= len(t) <= 60 and bool(_TITLE.fullmatch(t))


def validate(doc) -> list:
    """Rule codes the document breaks, in contract order; [] when valid. A document that breaks the schema
    anywhere else is ["E-SHAPE"] alone (the cross-field rules cannot run on it)."""
    if not _shape(doc):
        return ["E-SHAPE"]
    acts, eps, dur = doc["acts"], doc["episodes"], doc["duration_ms"]
    found = []
    if (any(e["n"] != i + 1 for i, e in enumerate(eps)) or any(a["n"] != i + 1 for i, a in enumerate(acts))
            or any((e["act"] is not None) if not acts else (e["act"] is None or e["act"] > len(acts)) for e in eps)):
        found.append("E-NUMBERING")
    if (eps[0]["start_ms"] != 0 or eps[-1]["end_ms"] != dur
            or any(eps[k]["end_ms"] != eps[k + 1]["start_ms"] for k in range(len(eps) - 1))):
        found.append("E-CONTIGUOUS")
    if any(not 150000 <= e["end_ms"] - e["start_ms"] <= 360000 for e in eps):
        found.append("E-LENGTH")
    if acts and not _acts_ok(acts, eps):
        found.append("E-ACTS")
    if not _recaps_ok(eps):
        found.append("E-RECAP")
    if not all(_title_ok(x["title"]) for x in (*acts, *eps)):
        found.append("E-TITLE")
    return found


def _acts_ok(acts: list, eps: list) -> bool:
    starts = [a["start_ms"] for a in acts]
    if starts[0] != 0 or any(b <= a for a, b in zip(starts, starts[1:])):
        return False
    edges = {e["start_ms"] for e in eps}
    for s in starts:
        if s in edges:
            continue
        host = [e for e in eps if e["start_ms"] < s < e["end_ms"]]
        if not host:
            return False
        h = host[0]
        if sum(1 for x in starts if h["start_ms"] < x < h["end_ms"]) > 1:   # an episode crosses one heading at most
            return False
    return True


def _recaps_ok(eps: list) -> bool:
    for k, e in enumerate(eps):
        r = e["recap"]
        if r is None:
            continue
        if k == 0 or not 10000 <= r["end_ms"] - r["start_ms"] <= 15000:
            return False
        if not any(p["start_ms"] <= r["start_ms"] and r["end_ms"] <= p["end_ms"] for p in eps[:k]):
            return False
    return True


# ====================================================================================== the episode score
def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _ramp(x: float, zero_lo: float, full_lo: float, full_hi: float, zero_hi: float, points: float) -> float:
    """`points` between full_lo and full_hi, falling linearly to 0 at zero_lo below and at zero_hi above."""
    if x <= zero_lo or x >= zero_hi:
        return 0.0
    if x < full_lo:
        return points * (x - zero_lo) / (full_lo - zero_lo)
    if x > full_hi:
        return points * (zero_hi - x) / (zero_hi - full_hi)
    return float(points)


def _check(points: float, top: float, detail: str) -> dict:
    return {"points": round(float(points), 3), "max": top, "detail": detail}


def _group(checks: dict, top: int) -> dict:
    pts = round(sum(c["points"] for c in checks.values()), 3)
    return {"points": pts, "max": top, "checks": checks}


def _e1(ep, cut, scores, timing, finds) -> dict:
    sid = ep["scenes"][0]
    clauses = [c for c in (timing or {}).get(sid) or [] if isinstance(c, dict) and _num(c.get("start"))]
    onset = min((c["start"] for c in clauses), default=None)   # from the marker: the scene start (episode 1: after the title card)
    if onset is None:
        finds.append(f"E1: the narration timing of {sid} is not measured (run scene-timing), so the onset scores 0")
        c1 = _check(0, 5, "narration timing not measured")
    else:
        ok = onset <= ONSET_MAX_S + _EPS
        c1 = _check(5 if ok else 0, 5, f"narration starts {onset:.2f} s after the marker (within {ONSET_MAX_S:g} s wanted)")
        if not ok:
            finds.append(f"E1: narration starts {onset:.2f} s after the marker, over {ONSET_MAX_S:g} s")
    shots = sorted(((cut.get("scenes") or {}).get(sid) or {}).get("shots") or [], key=lambda x: x["start"])
    n10 = sum(1 for x in shots if x["start"] < HOOK_WINDOW_S - _EPS)
    c2 = _check(10 if n10 >= HOOK_SHOTS else 0, 10, f"{n10} shot(s) in the first {HOOK_WINDOW_S:g} s ({HOOK_SHOTS} wanted)")
    if n10 < HOOK_SHOTS:
        finds.append(f"E1: {n10} shot(s) in the first {HOOK_WINDOW_S:g} s of {sid}; {HOOK_SHOTS} wanted")
    first = shots[0]["n"] if shots else None
    row = scores.get(f"{sid}-{first}") if first is not None else None
    hook = bool(row and row.get("hook") is True)
    why = row.get("unscored") if isinstance(row, dict) else None   # an adopted shot no source score binds (F7)
    c3 = _check(10 if hook else 0, 10, "the opening shot's adherence review marks it a hook" if hook else
                "the opening shot is not marked a hook by the adherence review" if row and not why else
                "the opening shot has no score or review")
    if why:
        finds.append(f"E1: the opening shot {sid}-{first} has no score or review: {why}")
    elif not hook:
        finds.append(f"E1: the opening shot {sid}-{first} is not marked a hook by the adherence review")
    return _group({"onset": c1, "first_cuts": c2, "hook": c3}, WEIGHTS["E1"])


def _main_peak(ep, cut, head_s):
    """(scene id, shot, position in the episode in seconds) of the latest R3 peak inside the episode, or None."""
    sizes = [(sid, ((cut.get("scenes") or {}).get(sid) or {})) for sid in ep["scenes"]]
    offset, spots = (head_s if ep["n"] == 1 else 0.0), []
    for sid, sc in sizes:
        pk = sc.get("peak")
        if isinstance(pk, dict) and _num(pk.get("at")) and pk.get("shot") is not None:
            spots.append((sid, pk["shot"], offset + float(pk["at"])))
        offset += float(sc.get("seconds") or 0.0)
    return spots[-1] if spots else None


def _e2(ep, cut, scores, head_s, finds) -> dict:
    pk = _main_peak(ep, cut, head_s)
    if pk is None:
        finds.append(f"E2: no scene of episode {ep['n']} marks a peak, so its place and strength score 0")
        return _group({"placement": _check(0, 15, "no peak marked"), "strength": _check(0, 10, "no peak marked")},
                      WEIGHTS["E2"])
    sid, shot, pos = pk
    frac = pos / float(ep["seconds"])
    place = _ramp(frac, PLACE_ZERO[0], PLACE_FULL[0], PLACE_FULL[1], PLACE_ZERO[1], 15.0)
    if place < 15.0 - _EPS:
        finds.append(f"E2: the main peak lies at {frac:.0%} of episode {ep['n']} (full marks at "
                     f"{PLACE_FULL[0]:.0%}-{PLACE_FULL[1]:.0%})")
    row = scores.get(f"{sid}-{shot}")
    total = float(row["total"]) if isinstance(row, dict) and _num(row.get("total")) else None
    if total is None:
        why = row.get("unscored") if isinstance(row, dict) else None   # an adopted shot no source score binds (F7)
        finds.append(f"E2: the main peak shot {sid}-{shot} has no shot score, so its strength scores 0"
                     + (f" ({why})" if why else ""))
        strength, why = 0, "the peak shot is not scored"
    else:
        strength = 10 if total >= STRONG else 5 if total >= OK_STRONG else 0
        why = f"the peak shot {sid}-{shot} scores {total:g} (full from {STRONG:g}, half from {OK_STRONG:g})"
        if strength < 10:
            finds.append(f"E2: {why}")
    return _group({"placement": _check(place, 15, f"the main peak lies at {frac:.1%} of the episode"),
                   "strength": _check(strength, 10, why)}, WEIGHTS["E2"])


def _e3(ep, last, plan, cut, reviews, finds) -> dict:
    sid = ep["scenes"][-1]
    sc = (cut.get("scenes") or {}).get(sid) or {}
    rv = ((reviews or {}).get("episodes") or {}).get(ep["n"]) or {}
    ended = bool((plan.get("scenes") or {}).get(sid, {}).get("episode_end"))
    checks = {"episode_end": _check(10 if ended else 0, 10, f"the last scene {sid} " + ("ends the episode" if ended else "does not end it"))}
    if last:   # the title's last episode ends on the story's last line, the credits and END, not on a turn
        credits = bool(cut.get("ends_with_credits")) and float(plan.get("tail_s") or 0.0) > 0.0
        checks["credits_and_end"] = _check(10 if credits else 0, 10, "the last line is followed by the credits and END"
                                           if credits else "the cut does not end on the credits and END")
        ok = rv.get("ends_on_last_line") is True
        checks["ends_on_last_line"] = _check(10 if ok else 0, 10, "root's review: the film ends on the story's last line"
                                             if ok else "root's review of the ending is missing or says it does not")
        for k, c in checks.items():
            if c["points"] < c["max"]:
                finds.append(f"E3: {c['detail']}")
        return _group(checks, WEIGHTS["E3"])
    pk, secs = sc.get("peak"), sc.get("seconds")
    if isinstance(pk, dict) and _num(pk.get("at")) and _num(secs) and secs > 0:
        frac = pk["at"] / secs
        ok = PEAK_BAND[0] - _EPS <= frac <= PEAK_BAND[1] + _EPS
        checks["peak_band"] = _check(10 if ok else 0, 10, f"the peak lies at {frac:.1%} of {sid} (full marks at "
                                     f"{PEAK_BAND[0]:.0%}-{PEAK_BAND[1]:.0%})")
    else:
        checks["peak_band"] = _check(0, 10, f"{sid} marks no peak")
    ok = rv.get("no_shot_after_peak_resolves_turn") is True
    checks["no_resolution_after_peak"] = _check(10 if ok else 0, 10, "root's review: no shot after the peak resolves the turn"
                                                if ok else "root's review that no shot after the peak resolves the turn is "
                                                "missing or says one does")
    for k, c in checks.items():
        if c["points"] < c["max"]:
            finds.append(f"E3: {c['detail']}")
    return _group(checks, WEIGHTS["E3"])


def _e4(ep, finds) -> dict:
    secs = float(ep["seconds"])
    pts = _ramp(secs, HARD_S[0], TARGET_S[0], TARGET_S[1], HARD_S[1], 20.0)
    if pts < 20.0 - _EPS:
        finds.append(f"E4: episode {ep['n']} runs {secs:.1f} s (full marks at {TARGET_S[0]:g}-{TARGET_S[1]:g} s)")
    return _group({"length": _check(pts, 20, f"{secs:.1f} s on the film timeline")}, WEIGHTS["E4"])


def score(plan: dict, cut_meta: dict, shot_scores: dict, reviews: dict, timing: dict, out=None, bind=None) -> dict:
    """The episode score (design 7.2.2) of every episode of `plan` (episodes.plan.json). Pure, and never a refusal: an
    input that is missing scores 0 for its item and says so in `findings`.
    `cut_meta`: {"scenes": {scene id: {"seconds", "shots": [{n, start, end}], "peak": {shot, at} | None}}, "ends_with_credits"}
    from the shot plans of the cut; `shot_scores`: {shot key "<scene>-<n>": {"total", "hook"}} (shot-score);
    `reviews`: {"episodes": {n: {"no_shot_after_peak_resolves_turn", "ends_on_last_line"}}} (root's turn review);
    `timing`: {scene id: [clause {start, end}]} on each scene's own timeline (the marker is the scene start, so the
    title card before episode 1 never counts). Returns {schema, film, gate, episodes: [{n, E1..E4, total, findings}],
    score (the lowest episode), worst_episode, passed}; writes it to `out` and adds `bind` {hash name: value} when given."""
    eps, rows = plan["episodes"], []
    head_s = float(plan.get("head_s") or 0.0)
    for k, ep in enumerate(eps):
        finds = []
        row = {"n": ep["n"], "seconds": ep["seconds"], "scenes": list(ep["scenes"])}
        row["E1"] = _e1(ep, cut_meta or {}, shot_scores or {}, timing or {}, finds)
        row["E2"] = _e2(ep, cut_meta or {}, shot_scores or {}, head_s, finds)
        row["E3"] = _e3(ep, k == len(eps) - 1, plan, cut_meta or {}, reviews or {}, finds)
        row["E4"] = _e4(ep, finds)
        row["total"] = round(sum(row[c]["points"] for c in WEIGHTS), 2)
        row["findings"] = finds
        rows.append(row)
    worst = min(rows, key=lambda r: (r["total"], r["n"]))
    doc = {"schema": SCORE_SCHEMA, "film": plan.get("film"), "gate": GATE, "weights": dict(WEIGHTS), "episodes": rows,
           "score": worst["total"], "worst_episode": worst["n"], "passed": worst["total"] >= GATE - _EPS}
    doc.update(bind or {})
    if out is not None:
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return doc


def passes(doc: dict) -> bool:
    """The film's episode score meets the gate (every episode does: the score is the lowest one)."""
    return _num(doc.get("score")) and doc["score"] >= GATE - _EPS


# ====================================================================================== files, bindings, approval
def score_path(root, film_no: int) -> Path:
    return Path(root) / "quality" / f"episodes-{film_no:02d}.json"


def review_path(root, film_no: int) -> Path:
    return Path(root) / "quality" / f"episode-review-{film_no:02d}.json"


def request_path(root, film_no: int) -> Path:
    return Path(root) / "quality" / f"episode-review-request-{film_no:02d}.json"


def _sha(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def read_review(root, film_no: int) -> dict:
    """root's turn review of film `film_no`: {"episodes": {n: {...}}} from quality/episode-review-NN.json, or {} when it
    is missing, unreadable or not written by root's session (an unmeasured review is never a pass)."""
    try:
        doc = json.loads(review_path(root, film_no).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not (isinstance(doc, dict) and doc.get("schema") == REVIEW_SCHEMA and doc.get("reviewer") == REVIEWER
            and isinstance(doc.get("episodes"), dict)):
        return {}
    out = {}
    for k, v in doc["episodes"].items():
        if str(k).isdigit() and isinstance(v, dict):
            out[int(k)] = v
    return {"episodes": out}


def plan_sha256(film_dir):
    return _sha(plan_path(film_dir))


def shot_report_sha256(root, film_no: int):
    """One digest over the film's quality/shots/<scene>.json files in film order (what the owner approves as the shot
    score report); None when a scene has no file."""
    from . import shotscore
    h = hashlib.sha256()
    ids = shotscore.film_scenes(root, film_no)
    if not ids:
        return None
    for sid in ids:
        d = _sha(shotscore.scene_path(root, sid))
        if d is None:
            return None
        h.update(d.encode())
    return h.hexdigest()


def gather(root, film_no: int, plan: dict) -> tuple:
    """(cut_meta, shot_scores, reviews, timing) of film `film_no` from the files the score reads: each scene's shot plan
    and measured timing, shot-score's files and root's review."""
    from . import shotplan, shotscore
    film_dir = Path(root) / "film" / f"film-{film_no:02d}"
    scenes, timing = {}, {}
    for sid in [s for e in plan["episodes"] for s in e["scenes"]]:
        paths = shotplan.paths(film_dir, sid)
        try:
            sp = json.loads(paths["plan"].read_text(encoding="utf-8"))
        except (OSError, ValueError):
            sp = {}
        scenes[sid] = {"seconds": sp.get("seconds") or _scene_seconds(film_dir, sid),
                       "shots": [{"n": x["n"], "start": x["start"], "end": x["end"]} for x in sp.get("shots") or []
                                 if isinstance(x, dict) and "n" in x and _num(x.get("start")) and _num(x.get("end"))],
                       "peak": sp.get("peak") if isinstance(sp.get("peak"), dict) else None}
        try:
            doc = json.loads((paths["dir"] / f"{sid}.timing.json").read_text(encoding="utf-8"))
            rows = doc.get("timing") if isinstance(doc, dict) else doc
        except (OSError, ValueError):
            rows = None
        timing[sid] = [c for c in rows or [] if isinstance(c, dict)]
    cut = {"scenes": scenes, "ends_with_credits": False}
    rows, _ = adopted_scores(root, film_no)
    return cut, {**rows, **shotscore.read_scores(root, film_no)}, read_review(root, film_no), timing


def _chain_sha(shas: list):
    """The sha256 shot-score binds a Wan take to (shotscore.takes_of_shot): the clip's own, or one over the chain's."""
    if not shas or not all(isinstance(x, str) for x in shas):
        return None
    return shas[0] if len(shas) == 1 else hashlib.sha256("\n".join(shas).encode("utf-8")).hexdigest()


def adopted_scores(root, film_no: int) -> tuple:
    """({shot key: score row}, binding) of the shots a derived language's child root adopted from its source root (F7).
    A derived film makes no shot of its own: each adopted picture (its adoption binding's sha256) takes the source root's
    shot score and hook mark only when the source scored exactly that picture (the score's inputs_sha256.media); any other
    adopted shot gets a row {"unscored": why}, never a borrowed figure. The source root is only read. ({}, {}) for a source
    root, or when the title was not marked by a P6-aware make (`make/p6_aware`): it keeps its unscored derived shots.
    binding {"adopted_shot_scores_sha256"} digests what was read (the source's shot score files, the adopted sha256s)."""
    from . import cli, make, shotscore
    from .record import Record
    try:
        rec = Record.load(root)
        d = (rec.data.get("source") or {}).get("derived_from")
        if not (isinstance(d, dict) and d.get("root")):
            return {}, {}
        src_root = (Path(root) / d["root"]).resolve()
        if not make._p6_applies(Record.load(src_root)):
            return {}, {}
        jobs = sorted((j for j in cli._jobs(rec) if j["adopted"] and not cli._ended(j) and j["kind"] in
                       ("stills", "film_clips") and j["target"] == cli._film_target(film_no)), key=lambda j: j["order"])
        pics = {}
        for j in jobs:
            doc = json.loads(Path(j["adoption"]).read_text(encoding="utf-8"))
            b = doc.get("binding") or {}
            for key, e in (b.get("stills") or {}).items():
                pics[key] = (e.get("source") or {}).get("sha256") if isinstance(e, dict) else None
            for n, e in (b.get("clips") or {}).items():
                takes = (e or {}).get("takes") or [] if isinstance(e, dict) else []
                pics[f"{doc.get('scene')}-{n}"] = _chain_sha([t.get("sha256") for t in takes if isinstance(t, dict)])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}, {}
    src = shotscore.read_scores(src_root, film_no)
    rows, read = {}, {}
    for key, sha in sorted(pics.items()):
        row = src.get(key)
        media = ((row or {}).get("inputs_sha256") or {}).get("media") if isinstance(row, dict) else None
        if sha is None:
            why = "its adoption binds no source picture by sha256 (a hand copy), so no source score applies"
        elif row is None:
            why = f"the source root has no shot score of {key}"
        elif media != sha:
            why = (f"its adopted picture (sha256 {sha[:12]}...) is not the picture the source scored "
                   f"({(media or 'none')[:12]}...)")
        else:
            rows[key] = {**row, "adopted": {"root": d["root"], "sha256": sha}}
            read[key] = sha
            continue
        rows[key] = {"unscored": why}
        read[key] = None
    digest = hashlib.sha256(json.dumps({"source_shot_score_report_sha256": shot_report_sha256(src_root, film_no),
                                        "adopted": read}, sort_keys=True).encode("utf-8")).hexdigest()
    return rows, {"adopted_shot_scores_sha256": digest}


def adopted_binding(root, film_no: int) -> dict:
    """{"adopted_shot_scores_sha256": ...} of a P6-aware derived root (what its episode score is bound to), else {}."""
    return adopted_scores(root, film_no)[1]


def write_request(root, film_no: int, plan: dict, cut: dict) -> Path:
    """quality/episode-review-request-NN.json: what root reviews per episode (the last scene's peak and the shots after
    it), and where it writes the review."""
    rows = []
    for ep in plan["episodes"]:
        sid = ep["scenes"][-1]
        sc = (cut.get("scenes") or {}).get(sid) or {}
        pk = sc.get("peak") if isinstance(sc.get("peak"), dict) else {}
        after = [x["n"] for x in sc.get("shots") or [] if _num(pk.get("at")) and x["start"] >= pk["at"] - _EPS
                 and x["n"] != pk.get("shot")]
        rows.append({"n": ep["n"], "last_scene": sid, "peak": pk or None, "shots_after_the_peak": after,
                     "last_episode": ep is plan["episodes"][-1],
                     "asks": ["no_shot_after_peak_resolves_turn"] + (["ends_on_last_line"] if ep is plan["episodes"][-1] else [])})
    doc = {"schema": REQUEST_SCHEMA, "film": film_no, "reviewer": REVIEWER, "episodes": rows,
           "review_path": review_path(root, film_no).relative_to(Path(root)).as_posix(),
           "review_schema": REVIEW_SCHEMA}
    p = request_path(root, film_no)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def _events(rec, result, target):
    return [(i, e["detail"]) for i, e in enumerate(rec.data["events"]) if e["stage"] == "episodes"
            and e["result"] == result and e["detail"].get("target") == target]


def approval_in_force(rec, target):
    """The latest approval (episodes/review_approved by an independent review, or owner_approved) detail of `target` that
    no later approval_superseded cancelled, else None."""
    ok = sorted(_events(rec, "owner_approved", target) + _events(rec, "review_approved", target), key=lambda x: x[0])
    if not ok:
        return None
    gone = _events(rec, "approval_superseded", target)
    last = ok[-1]
    return None if gone and gone[-1][0] > last[0] else last[1]


def approval_fresh(rec, target, mp4_sha256, episodes_sha256) -> bool:
    """An approval in force binds exactly this cut and cue list (their recorded sha256)."""
    a = approval_in_force(rec, target)
    return bool(a) and a.get("mp4_sha256") == mp4_sha256 and a.get("episodes_sha256") == episodes_sha256


def latest_scored(rec, target):
    ev = _events(rec, "scored", target)
    return ev[-1][1] if ev else None
