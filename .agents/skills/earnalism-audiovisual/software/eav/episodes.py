"""Episodes of a film: the partition on scene ends, the cue list in the contract's shape and its validator.

A film plays as numbered 3-5 minute episodes on one MP4 (episodic films design 7.1 and 7.4). `partition` cuts the
film's scenes into runs of whole scenes, `plan_film` does it for a title and writes `episodes.plan.json`,
`cue_list` turns the plan and the frame-aligned scene starts into `film.episodes.json`
(contracts/film-episodes.schema.json, `earnalism.audiovisual-film-episodes.v1`) and `validate` implements every
rule of the contract (E-SHAPE first, then E-NUMBERING, E-CONTIGUOUS, E-LENGTH, E-ACTS, E-RECAP, E-TITLE).

Everything is on the FILM timeline: the 4 s title card sits before episode 1 and the credits and END card after the
last episode, so the episode bounds count them (D7). Nothing here calls a provider.
"""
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
            raise ValueError(f"scene {sc['scene_id']} has a chapter heading that is not its first line: a heading must "
                             f"open a scene (an act starts at a scene start); re-scene the title at that heading")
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
