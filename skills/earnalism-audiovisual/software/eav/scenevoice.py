"""Scene voices for cinematic films, cut from the owner-approved Parler narration (owner decision C, 30 Nov 2026).

The whole film track is rendered once by the same function Listen's bundle-audio uses (cli._measured_track), so
levelling, tidy and the pauses between units are identical to Listen. Each scene is sliced from its first unit's
start to its last unit's end, every sample inside kept unchanged, with passages.LEAD_IN_S of room tone before and
passages.TAIL_S after (narration_join.room_tone, seeded per scene with expressive.gap_seed). The text is never
re-cut or re-spoken. Pure functions, no I/O.
"""
import numpy as np

from . import expressive, narration_join, passages, shotplan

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
