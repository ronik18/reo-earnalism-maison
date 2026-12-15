"""Cueing a stem of a shared mood-bank music job into one scene, deliberately.

A bank job (several moods x drone/solo/phrase, not bound to a scene) is not a scene's own score, so `cue` refused it. A
bank cue is allowed only when the cue says so explicitly (`--bank <mood>`, the three stem keys, `--window START END`)
and every guard below passes; one failed guard refuses the whole cue and the message names it. Nothing here mixes audio:
the gate decides, `cue.scene_mix` mixes the windowed stems.

Guards (owner-approved "Option A", 10 Dec 2026, to keep a single-motif or wrong-key score from shipping):
  key        the bank mood's tonic and mode equal the scene's declared palette in make/inputs/score-arc.json (the tune
             slot's, when the scene has a tune); a scene with a tune slot is refused unless the cue is a bed, because a
             bank never plays a quoted tune; a scene with no declared key is refused (fail closed)
  variation  none of the three stem keys was cued into the scene before or after this one in the film
  coverage   each stem window covers what the mix reads of it (stem_reach); it loops only when the job item records a
             loop point and the window ends on it
  objective  cue.stem_features of each stem, whole and within the window: the tonic must be in the chroma top two (the
             bank's key adherence is soft: 5 of 12 stems of music-18a2d4ad miss it) unless the cue is marked --bed, a bed
             with no tonal claim; a drone or phrase stem must not be pulsed (the prompts asked for none)
"""
import re
import subprocess
from pathlib import Path

from . import cue

ROLES = cue.ROLES
PULSE_MAX = 0.6              # a drone/phrase pulse above this is rhythm the prompt forbade (0.69 was rejected, 0.19 kept)
PULSE_ROLES = ("drone", "phrase")
LOOP_TOL_S = 0.05
_KEY_RE = re.compile(r"\b(?:key of|in)\s+([A-G][#b]?)\s+(ionian|dorian|phrygian|lydian|mixolydian|aeolian|locrian|major|minor)\b", re.I)
_BANK_KEY = re.compile(r"([a-z][a-z0-9]*)-(drone|solo|phrase)-\d+")
_ALIAS = {"major": "ionian", "minor": "aeolian"}


class BankRefused(ValueError):
    """The bank cue is refused; the message lists every guard that failed."""


def _mode(m) -> str:
    m = str(m or "").strip().lower()
    return _ALIAS.get(m, m)


def key_name(k: dict) -> str:
    return f"{k['tonic']} {k['mode']}"


def same_key(a: dict, b: dict) -> bool:
    return cue._tonic_pc(a["tonic"]) == cue._tonic_pc(b["tonic"]) and _mode(a["mode"]) == _mode(b["mode"])


def _item_mood(it: dict):
    if isinstance(it.get("bank"), str) and it["bank"].strip():
        return it["bank"].strip(), "item bank field"
    m = _BANK_KEY.fullmatch(str(it.get("key", "")))
    return (m.group(1), "item keys <mood>-<role>-<seed>") if m else (None, None)


def mood_banks(job_json: dict):
    """{mood: {role: item}} when the job declares itself a mood bank, else None. A bank is declared by "mood_bank":
    true in job.json, an item "bank": "<mood>", or (the layout of music-18a2d4ad, requested from a spec that names
    no bank field) every item keyed <mood>-<role>-<seed>. A job bound to a scene ("scene"/"scenes") is never one."""
    if not isinstance(job_json, dict) or job_json.get("scene") or job_json.get("scenes"):
        return None
    items = [i for i in job_json.get("items") or [] if isinstance(i, dict)]
    if not items:
        return None
    explicit = job_json.get("mood_bank") is True or any(isinstance(i.get("bank"), str) for i in items)
    banks = {}
    for it in items:
        mood, _ = _item_mood(it)
        if mood is None:
            return None   # an item that names no mood: not a bank (a scene's own job, or a hand-labelled folder)
        role = it.get("role") or (_BANK_KEY.fullmatch(str(it.get("key", ""))) or [None, None, None])[2]
        if role not in ROLES or role in banks.setdefault(mood, {}):
            return None
        banks[mood][role] = it
    if not banks or not all(set(b) == set(ROLES) for b in banks.values()):
        return None
    return {"moods": banks, "declared_by": "job.json mood_bank" if job_json.get("mood_bank") is True
            else ("item bank field" if explicit else "item keys <mood>-<role>-<seed>")}


def bank_key(items: dict) -> dict:
    """The tonic and mode a mood bank's three items agree on: their "tonic" and "mode" fields, else the "key of D
    dorian" in their prompts. Raises BankRefused when an item states no key or two items disagree."""
    keys = []
    for role in ROLES:
        it = items[role]
        if it.get("tonic") and it.get("mode"):
            keys.append({"tonic": str(it["tonic"]), "mode": _mode(it["mode"])})
            continue
        m = _KEY_RE.search(str(it.get("prompt") or ""))
        if not m:
            raise BankRefused(f"the {role} stem {it.get('key')} states no key (an item tonic and mode, or \"key of D "
                              "dorian\" in its prompt), so its key cannot be checked against the scene")
        keys.append({"tonic": m.group(1), "mode": _mode(m.group(2))})
    if not all(same_key(keys[0], k) for k in keys[1:]):
        raise BankRefused("the mood bank's stems state different keys: " + ", ".join(key_name(k) for k in keys))
    return keys[0]


def scene_key(arc: dict, scene: str) -> dict:
    """The key a scene declares in the score arc: its tune slot's when it has one, else its palette's."""
    sc = (arc.get("scenes") or {}).get(scene) if isinstance(arc, dict) else None
    if not isinstance(sc, dict):
        raise BankRefused(f"scene {scene} is not in the score arc, so it has no declared key to check the bank against")
    pal = sc.get("palette") if isinstance(sc.get("palette"), dict) else {}
    tune = sc.get("tune") if isinstance(sc.get("tune"), dict) else None
    src = tune if tune else pal
    if not src.get("tonic") or not src.get("mode"):
        raise BankRefused(f"scene {scene} declares no tonic and mode in the score arc")
    return {"tonic": str(src["tonic"]), "mode": _mode(src["mode"]), "source": "tune slot" if tune else "palette",
            "tune": (tune or {}).get("id")}


def stem_reach(cuts: list, peak_at: float, total: float, carry: float) -> dict:
    """Seconds of each stem `cue.music_bus` reads (its start offset plus the length it places), so a window shorter
    than this would loop. Mirrors music_bus: drone from 0 and 10 s, solo from 2 and 30 s, phrase from 1 s."""
    scene_total, total = total, total + carry
    cuts = sorted(float(c) for c in cuts) or [0.0]
    pre, resume = min(float(peak_at), total), float(peak_at) + cue.SILENCE_S
    reach = {"drone": max(0.0, pre), "solo": 0.0, "phrase": 0.0}
    c0 = cuts[0]
    open_end = min(cuts[min(2, len(cuts) - 1)], pre)
    if open_end - c0 < 1.0:
        open_end = min(pre, c0 + 6.0)
    if open_end > c0 + 0.5:
        reach["solo"] = 2.0 + (open_end - c0 - 0.5)
    start = max([c for c in cuts if c < peak_at - 0.5], default=0.0)
    if pre - start > 0.1:
        reach["phrase"] = 1.0 + (pre - start)
    if resume < scene_total:
        reach["drone"] = max(reach["drone"], 10.0 + (total - resume))
        reach["solo"] = max(reach["solo"], 30.0 + (total - resume))
    return {r: round(v, 3) for r, v in reach.items()}


def adjacent(order: list, scene: str) -> list:
    """The scene ids next to `scene` in the film's scene order (before and after)."""
    if scene not in order:
        raise BankRefused(f"scene {scene} is not in the film's scene plan, so its neighbours are unknown")
    i = order.index(scene)
    return [order[j] for j in (i - 1, i + 1) if 0 <= j < len(order)]


def stem_seconds(path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def extract_window(src, start: float, end: float, dst) -> Path:
    """The [start, end) seconds of a stem as float32 wav, so scene_mix's own offsets count from the window start."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", str(src),
                    "-c:a", "pcm_f32le", str(dst)], check=True, capture_output=True)
    return Path(dst)


def objective_problems(role: str, feats: dict, bed: bool) -> list:
    out = []
    if not feats["tonic_in_top2"] and not bed:
        out.append("the tonic is not in its chroma top two (weak key adherence: ineligible for a tonal cue unless the "
                   "cue is marked --bed, a bed with no tonal claim)")
    if role in PULSE_ROLES and feats["pulse"] > PULSE_MAX:
        out.append(f"pulse {feats['pulse']:.2f} is above {PULSE_MAX} (the prompt asked for no rhythmic pulse)")
    return out


def gate(*, job_id: str, banks: dict, mood: str, roles: dict, window, scene: str, order: list, arc: dict,
         mixes: list, reach: dict, stems_dir, tmp_dir, bed: bool) -> dict:
    """Every guard for one bank cue. `roles` {role: stem key}, `window` (start_s, end_s) inside each stem, `mixes` the
    film's mix.json documents. Returns the record cue writes into mix.json; raises BankRefused listing each failure.
    The windowed stems are written to `tmp_dir` as <role>.wav (what cue mixes)."""
    problems = []
    if mood not in banks["moods"]:
        raise BankRefused(f"{job_id} has no mood bank {mood!r} (banks: {', '.join(sorted(banks['moods']))})")
    items = banks["moods"][mood]
    for r, k in roles.items():
        if k != items[r]["key"]:
            raise BankRefused(f"stem {k} is not the {r} of the {mood} bank of {job_id} (it is {items[r]['key']})")
    key = bank_key(items)
    try:
        want = scene_key(arc, scene)
    except BankRefused as e:
        want = None
        problems.append(str(e))
    if want:
        if not same_key(key, want):
            problems.append(f"the {mood} bank is {key_name(key)} but scene {scene} declares {key_name(want)} "
                            f"({want['source']}): a wrong-key score is refused")
        if want["tune"] and not bed:
            problems.append(f"scene {scene} has the tune slot {want['tune']!r}, which a bank stem never plays; "
                            "mark the cue --bed (a bed with no tonal claim) or compose the tune")
    try:
        near = adjacent(order, scene)
    except BankRefused as e:
        near = []
        problems.append(str(e))
    for doc in mixes:
        if doc.get("scene") in near and doc.get("stems_job") == job_id:
            shared = sorted(set((doc.get("stems") or {}).values()) & set(roles.values()))
            if shared:
                problems.append(f"{', '.join(shared)} already scores the adjacent scene {doc['scene']}: a stem is "
                                "never reused in neighbouring scenes (variation guard)")
    start, end = window
    full = {r: cue.stem_path(stems_dir, k) for r, k in roles.items()}
    length = {r: stem_seconds(p) for r, p in full.items()}
    if not 0 <= start < end:
        problems.append(f"window {start}-{end} s is not a positive span")
    else:
        short = {r: n for r, n in length.items() if end > n + 0.01}
        if short:
            problems.append("window ends at " + f"{end:g} s, past the stem(s) " +
                            ", ".join(f"{roles[r]} ({n:.1f} s)" for r, n in short.items()))
    looped = False
    if 0 <= start < end:
        for r in ROLES:
            if end - start + 0.01 >= reach[r]:
                continue
            lp = items[r].get("loop_point_s")
            if isinstance(lp, (int, float)) and not isinstance(lp, bool) and abs(end - lp) <= LOOP_TOL_S:
                looped = True   # the job recorded where this stem loops, and the window ends on it
            else:
                problems.append(f"the {r} stem window is {end - start:.1f} s but the mix reads {reach[r]:.1f} s of it: "
                                "it would loop, and the job records " +
                                (f"its loop point at {lp} s, not at the window end {end:g} s" if lp is not None
                                 else "no loop point for this stem"))
    feats = {}
    pc = cue._tonic_pc(key["tonic"])
    for r, p in full.items():   # measure everything so one refusal lists every failure
        whole = cue.stem_features(p, pc)
        win = None
        if 0 <= start < end <= length[r] + 0.01:
            win = cue.stem_features(extract_window(p, start, end, Path(tmp_dir) / f"{r}.wav"), pc)
        feats[r] = {"whole": whole, "window": win}
        for label, f in (("stem", whole), ("window", win)):
            if f is not None:
                for why in objective_problems(r, f, bed):
                    problems.append(f"{roles[r]} ({r}, {label}): {why}")
    if problems:
        raise BankRefused("; ".join(dict.fromkeys(problems)))
    return {"job": job_id, "mood": mood, "declared_by": banks["declared_by"], "key": key, "scene_key": want,
            "window_s": [start, end], "stems": roles, "looped": looped, "bed": bed, "tonal_claim": not bed,
            "objective": {r: {"stem": f["whole"], "window": f["window"]} for r, f in feats.items()},
            "allowed": f"{mood} bank of {job_id} ({key_name(key)}) is the declared key of scene {scene}; stems "
                       f"{', '.join(roles.values())} are not reused in the adjacent scene(s) {', '.join(near)}; window "
                       f"{start:g}-{end:g} s covers the mix" + (" with the recorded loop point" if looped else "") +
                       ("; bed with no tonal claim" if bed else "; every stem passed the objective checks")}
