"""Scene voices for cinematic films, cut from the owner-approved Parler narration (owner decision C, 30 Nov 2026).

The whole film track is rendered once by the same function Listen's bundle-audio uses (cli._measured_track), so
levelling, tidy and the pauses between units are identical to Listen. Each scene is sliced from its first unit's
start to its last unit's end, every sample inside kept unchanged, with passages.LEAD_IN_S of room tone before and
passages.TAIL_S after (narration_join.room_tone, seeded per scene with expressive.gap_seed). The text is never
re-cut or re-spoken. Pure functions, no I/O.

Inside a unit (unit_rows) a clause boundary is a timing boundary only when retime.match_pauses matches it to a
measured pause; an unmatched boundary merges its clauses. Every other measured pause of at least
shotplan.BREATH_MIN_S is a breath: its audio edges are measured and its text split is the word boundary nearest its
position by the local characters per second ("split": "position", for plan review of the vo column).
"""
import numpy as np

from . import expressive, narration_join, passages, retime, shotplan

LEAD = passages.LEAD_IN_S
TAIL = passages.TAIL_S


def scene_units(scene: dict, units: list) -> list:
    """The scene's voice units in order (unit keys are scene-scoped: `<scene_id>-NNN`). Raises ValueError when the
    units joined do not spell the scene text (spacing aside): then a scene boundary falls inside a unit."""
    sid = scene["scene_id"]
    mine = [u for u in units if u["unit_key"].startswith(sid + "-")]
    if shotplan._words("".join(u["text"] for u in mine)) != shotplan._words(scene["text"]):
        raise ValueError(f"scene {sid}: its units do not spell its text")
    return mine


def _tone(n: int, rate: int, room: dict, seed_key: str) -> np.ndarray:
    return np.asarray(narration_join.room_tone(n, rate, room["dbfs"], expressive.gap_seed(seed_key),
                                               room["fade_ms"], room["smooth_ms"]), dtype=np.float32)


def slice_scene(track: np.ndarray, rate: int, timing: list, keys: list, room: dict, sid: str) -> tuple:
    """(scene wav samples, [{unit_key, start, end}] in scene-wav seconds): LEAD s of room tone, then
    track[start(keys[0]):end(keys[-1])] sample for sample, then TAIL s of room tone. `timing` is the track's
    [{unit_key, start, end}] (film.narration_track); `room` the title's expressive room_tone settings."""
    at = {t["unit_key"]: t for t in timing}
    missing = [k for k in keys if k not in at]
    if not keys or missing:
        raise ValueError(f"scene {sid}: the track has no timing for unit(s) {', '.join(missing) or '(none)'}")
    t0 = float(at[keys[0]]["start"])
    a, b = int(round(t0 * rate)), int(round(float(at[keys[-1]]["end"]) * rate))
    if not 0 <= a < b <= len(track):
        raise ValueError(f"scene {sid}: its units ({a}-{b}) lie outside the track ({len(track)} samples)")
    n_lead, n_tail = int(round(LEAD * rate)), int(round(TAIL * rate))
    out = np.concatenate([_tone(n_lead, rate, room, f"{sid}:lead"),
                          np.asarray(track[a:b], dtype=np.float32),
                          _tone(n_tail, rate, room, f"{sid}:tail")])
    lead_s = n_lead / rate
    offs = [{"unit_key": k, "start": round(float(at[k]["start"]) - t0 + lead_s, 6),
             "end": round(float(at[k]["end"]) - t0 + lead_s, 6)} for k in keys]
    return out, offs


def _long(pauses: list, bounds: tuple) -> list:
    """The measured pauses of at least BREATH_MIN_S that lie inside bounds, in order."""
    t0, t1 = bounds
    return sorted((float(a), float(b)) for a, b in pauses
                  if b - a >= shotplan.BREATH_MIN_S - 1e-9 and a >= t0 - 1e-9 and b <= t1 + 1e-9)


def split_unit_at(text: str, char_pos: int, pauses: list, bounds: tuple) -> float:
    """The time (seconds, on the pauses' timeline) of a boundary at character char_pos inside a unit whose speech
    runs bounds = (start, end): the midpoint of the measured pause of at least BREATH_MIN_S that
    retime.match_pauses places at that position (by position, within its local tol_s). The boundary is matched as a
    clause mark; a mark already ending text[:char_pos] is that mark. Raises ValueError when no such pause exists:
    the text is never re-cut or re-spoken."""
    head, tail = text[:char_pos].rstrip(), text[char_pos:].lstrip()
    head = head if head.rstrip(shotplan._CLOSERS).endswith(tuple(retime._MARK)) else head + ","
    marked = head + " " + tail
    cl = retime.clauses(marked)
    want, k, acc = shotplan._words(head), None, ""
    for i, (c, _) in enumerate(cl[:-1]):
        acc += c
        if shotplan._words(acc) == want:
            k = i
            break
    inner = _long(pauses, bounds)
    row = None if k is None else retime.match_pauses(marked, inner, bounds)[k]
    if row is None or row["pause"] is None:
        raise ValueError(f"boundary inside unit at character {char_pos} has no measured pause of at least "
                         f"{shotplan.BREATH_MIN_S} s within tolerance of its text position")
    a, b = inner[row["pause"]]
    return round((a + b) / 2, 6)


def _split_by_position(row: dict, pause: tuple):
    """Cut `row` at a breath: (left, right) rows, the text split at the space nearest the breath's position by the
    row's characters per second; None when the row's text has no word boundary to split at."""
    txt = row["text"]
    dur = row["end"] - row["start"]
    mid = (pause[0] + pause[1]) / 2
    at = (mid - row["start"]) * len(txt) / dur if dur > 0 else 0
    spaces = [i for i, c in enumerate(txt) if c == " " and txt[:i].strip() and txt[i:].strip()]
    if not spaces:
        return None
    i = min(spaces, key=lambda j: (abs(j - at), j))
    left = dict(row, end=round(pause[0], 6), text=txt[:i].strip())
    right = {"start": round(pause[1], 6), "end": row["end"], "text": txt[i:].strip(), "split": "position"}
    return left, right


def unit_rows(text: str, start: float, end: float, pauses: list) -> tuple:
    """(rows, breaths) for one unit spoken start..end: rows [{start, end, text, split}] in order, spelling `text`.
    Pauses are measured pauses on the same timeline; only those of at least BREATH_MIN_S inside the unit count.
    A clause mark that match_pauses matches to a pause ends a row at that pause ("split": "pause"); an unmatched
    mark merges its clauses. Every remaining pause cuts a row at the word boundary nearest its position ("split":
    "position" on the row after it); `breaths` lists those pauses."""
    inner = _long(pauses, (start, end))
    cl = retime.clauses(text)
    match = retime.match_pauses(text, inner, (start, end)) if inner else []
    rows, used, cur, t = [], set(), [], float(start)
    for i, (c, _) in enumerate(cl):
        cur.append(c)
        j = match[i]["pause"] if i < len(match) else None
        if j is not None:
            rows.append({"start": round(t, 6), "end": round(inner[j][0], 6), "text": " ".join(cur), "split": "pause"})
            used.add(j)
            cur, t = [], inner[j][1]
    rows.append({"start": round(t, 6), "end": round(float(end), 6), "text": " ".join(cur), "split": "pause"})
    breaths = []
    for j, p in enumerate(inner):
        if j in used:
            continue
        n = next((i for i, r in enumerate(rows) if r["start"] < p[0] and p[1] < r["end"]), None)
        cut = None if n is None else _split_by_position(rows[n], p)
        if cut:
            rows[n:n + 1] = list(cut)
            breaths.append(p)
    return rows, breaths
