"""The unit rows and cast summary of a narration job, whichever route built it (one adapter, cli._job_units).

Three sources, one shape `(rows {unit_key: row}, summary or None)`:
- a Colab job (Parler): its inputs.zip job.json `units` and `cast` (unchanged);
- an ElevenLabs take job, manifest v1 (earnalism.audiovisual-take-import.v1, one voice, one take per scene): the rows
  of `scenes[].units` (their text from the plan, through `unit_texts`), summary `{"gated": true}`;
- an ElevenLabs take job, manifest v2 (earnalism.audiovisual-take-import.v2, several voices, design §8): `units` as
  rows and `cast` as summary.

Summary keys (lane check, 30 Nov 2026): `expressive` is Parler's expressive layer only (a dict with room_tone,
table_sha256, tone) and is never set for an ElevenLabs job; `gated: true` marks an ElevenLabs job as gated;
`room_tone` (optional) is the title's room tone for scene-voice's lead-in and tail: a dict with `dbfs`, or
`{"file": <path under the title root>}` (optionally with `span_s`), or `{"span_s": [a, b]}` (seconds of the film
track). Without one the DEFAULT_ROOM_TONE is used.
"""
import json
import math
import re
import zipfile
from pathlib import Path

V1 = "earnalism.audiovisual-take-import.v1"
V2 = "earnalism.audiovisual-take-import.v2"
# the expressive table's room tone (references/expressive.json "room_tone"): the default bed when a job names none
DEFAULT_ROOM_TONE = {"method": "eav.narration_join.room_tone", "dbfs": -62.0, "fade_ms": 10, "smooth_ms": 0.5}


def _manifest(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def job_units(job: dict, unit_texts=None) -> tuple:
    """(unit_key -> the job's own unit row, cast summary or None) of a narration job or chunk group; ({}, None)
    when nothing can be read. `unit_texts(target)` -> {unit_key: text} gives a v1 take job's rows their text."""
    rows, summary = {}, None
    for c in job.get("chunks") or [job]:
        if c.get("inputs_zip"):
            try:
                with zipfile.ZipFile(c["inputs_zip"]) as z:
                    data = json.loads(z.read("job.json"))
            except (OSError, KeyError, ValueError, zipfile.BadZipFile):
                continue
            for u in data.get("units") or []:
                rows[u["unit_key"]] = u
            summary = summary or data.get("cast")
            continue
        if c.get("adopted") or not c.get("manifest"):
            continue
        data = _manifest(c["manifest"])
        if data is None:
            continue
        if data.get("schema") == V2:
            for u in data.get("units") or []:
                rows[u["unit_key"]] = u
            summary = summary or data.get("cast")
        elif data.get("schema") == V1:
            texts = {}
            if unit_texts is not None:
                try:
                    texts = unit_texts(data.get("target") or c.get("target")) or {}
                except (OSError, ValueError, KeyError):   # a title without a readable plan: rows without text
                    texts = {}
            for sc in data.get("scenes") or []:
                for u in sc.get("units") or []:
                    row = {"unit_key": u["unit_key"], "scene": sc.get("key"),
                           "start_sample": u.get("start_sample"), "end_sample": u.get("end_sample")}
                    if u["unit_key"] in texts:
                        row["text"] = texts[u["unit_key"]]
                    rows[u["unit_key"]] = row
            summary = summary or {"gated": True}
    return rows, summary


def expressive(summary) -> bool:
    """Parler's expressive layer: a dict, never an ElevenLabs job's flag."""
    return bool(summary) and isinstance(summary.get("expressive"), dict)


def gated(summary) -> bool:
    """The job is held by the quality gate: Parler expressive, or an ElevenLabs job (cast.gated)."""
    return expressive(summary) or bool(summary and summary.get("gated") is True)


def voiced(summary) -> bool:
    """The summary names a cast (Parler multi-voice or ElevenLabs v2), not only v1's bare {"gated": true}."""
    return bool(summary) and any(k != "gated" for k in summary)


def _dbfs(x) -> float:
    import numpy as np
    x = np.asarray(x, dtype=np.float64)
    if not len(x):
        raise ValueError("the room-tone span holds no samples")
    rms = float(np.sqrt(np.mean(x ** 2)))
    if rms <= 0 or not math.isfinite(rms):
        raise ValueError("the room-tone span is digital zero; room tone is never digital silence")
    return round(20 * math.log10(rms), 2)


def _span(x, rate, span):
    a, b = (float(v) for v in span)
    if not 0 <= a < b:
        raise ValueError(f"room_tone span_s {span!r} must be [start, end] seconds with start < end")
    i, j = int(round(a * rate)), int(round(b * rate))
    if j > len(x):
        raise ValueError(f"room_tone span_s {span!r} lies outside its audio ({len(x) / rate:.2f} s)")
    return x[i:j]


def room_tone(summary, root=None, track=None, rate=None) -> dict:
    """The room-tone settings (dbfs, fade_ms, smooth_ms, method) scene-voice lays before and after a scene: Parler's
    expressive room tone; else the summary's `room_tone` (dbfs given, or measured as the RMS of a file or of a span of
    the film track `track` at `rate`); else DEFAULT_ROOM_TONE. ValueError for a room_tone it cannot use."""
    if expressive(summary):
        return summary["expressive"]["room_tone"]
    rt = (summary or {}).get("room_tone")
    if rt is None:
        return dict(DEFAULT_ROOM_TONE, source="default")
    if not isinstance(rt, dict):
        raise ValueError(f"room_tone must be an object, not {rt!r}")
    if "dbfs" in rt:
        out = {**DEFAULT_ROOM_TONE, **{k: v for k, v in rt.items() if k in ("dbfs", "fade_ms", "smooth_ms")}}
        if not isinstance(out["dbfs"], (int, float)) or not math.isfinite(out["dbfs"]) or out["dbfs"] >= 0:
            raise ValueError(f"room_tone dbfs must be a negative number, not {out['dbfs']!r}")
        return dict(out, source="given")
    if rt.get("file"):
        from . import retime
        if root is None:
            raise ValueError("room_tone names a file but no title root was given")
        path = Path(root) / rt["file"]
        if not path.is_file():
            raise ValueError(f"room_tone file {rt['file']} is missing")
        x = retime.read(path)
        if rt.get("span_s") is not None:
            x = _span(x, retime.SR, rt["span_s"])
        return dict(DEFAULT_ROOM_TONE, dbfs=_dbfs(x), source={"file": rt["file"], "span_s": rt.get("span_s")})
    if rt.get("span_s") is not None:
        if track is None or not rate:
            raise ValueError("room_tone names a span of the film track but no track was given")
        return dict(DEFAULT_ROOM_TONE, dbfs=_dbfs(_span(track, rate, rt["span_s"])),
                    source={"track_span_s": list(rt["span_s"])})
    raise ValueError(f"room_tone {rt!r} gives neither dbfs, a file nor a span_s")


# Pause edits (owner, 14 Dec 2026): a silence edit lengthens a too-short sentence-end pause inside a take, with no
# re-voice. narration/pause-edits.json {"schema": PAUSE_EDITS_SCHEMA, "edits": {unit_key: {"add_ms", "reason"}}}: only
# after a unit whose text ends a sentence (SENTENCE_END, closing quotes allowed after it) and whose gap is inside a take;
# take_track lays add_ms of room tone at the unit's cut, at the level of the silence around that cut.
PAUSE_EDITS = "narration/pause-edits.json"
PAUSE_EDITS_SCHEMA = "eav.pause-edits/1"
SENTENCE_END = "।?!॥."
PAUSE_EDIT_MS = (40, 1500)
_CLOSERS = "\"'”’)]»"


def sentence_end(text: str) -> bool:
    """The unit's text ends a sentence: its last mark (after closing quotes and space) is one of SENTENCE_END."""
    t = (text or "").rstrip().rstrip(_CLOSERS).rstrip()
    return bool(t) and t[-1] in SENTENCE_END


def pause_edits(root, rows: dict) -> tuple:
    """({unit_key: add_ms}, record or None) of the title's narration/pause-edits.json, checked against the job's unit
    rows; ({}, None) without the file. ValueError for an edit that is not after a sentence end inside a take."""
    import hashlib
    path = Path(root) / PAUSE_EDITS
    if not path.is_file():
        return {}, None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise ValueError(f"{PAUSE_EDITS} is not JSON: {e}") from None
    if not isinstance(doc, dict) or doc.get("schema") != PAUSE_EDITS_SCHEMA or not isinstance(doc.get("edits"), dict):
        raise ValueError(f"{PAUSE_EDITS} must be {{\"schema\": \"{PAUSE_EDITS_SCHEMA}\", \"edits\": {{...}}}}")
    out = {}
    for k, e in doc["edits"].items():
        row = rows.get(k)
        if row is None:
            raise ValueError(f"pause edit {k}: no such unit in this narration job")
        ms = (e or {}).get("add_ms")
        if not isinstance(ms, int) or isinstance(ms, bool) or not PAUSE_EDIT_MS[0] <= ms <= PAUSE_EDIT_MS[1]:
            raise ValueError(f"pause edit {k}: add_ms must be a whole number of ms in {PAUSE_EDIT_MS}")
        if not str((e or {}).get("reason") or "").strip():
            raise ValueError(f"pause edit {k}: give the reason")
        if (row.get("gap_after") or {}).get("kind") != "take":
            raise ValueError(f"pause edit {k}: only a pause inside a take can be edited (its gap is "
                             f"{(row.get('gap_after') or {}).get('kind')!r}, set at import)")
        if not sentence_end(row.get("text")):
            raise ValueError(f"pause edit {k}: its text does not end a sentence ({SENTENCE_END}); a silence edit "
                             "is never laid inside a sentence")
        out[k] = ms
    return out, {"file": PAUSE_EDITS, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "add_ms": dict(out)}


EDIT_FLOOR_WINDOW_S, EDIT_FLOOR_FRAME_S, EDIT_FLOOR_PCT, EDIT_FLOOR_DB = 0.3, 0.01, 5, (-80.0, -45.0)


def edit_floor_db(piece, nxt, sr: int, default: float) -> float:
    """The room level for a pause edit: the EDIT_FLOOR_PCT percentile of 10 ms frame levels over the last 0.3 s
    of `piece` and the first 0.3 s of `nxt`, clamped to EDIT_FLOOR_DB. Inside a take the unit ends on its own speech
    decay and the silence is the next unit's head, so a plain RMS of the cut sets the tone 15-20 dB over the pause
    (an English title, 14 Dec 2026), and a breath in the pause (-34 to -49 dB) pulled a 20th percentile up to breath level
    beside a -55 to -64 dB silence (f01s016-002, f01s021-002): the quietest frames are the room."""
    import numpy as np
    w, f = int(EDIT_FLOOR_WINDOW_S * sr), max(1, int(EDIT_FLOOR_FRAME_S * sr))
    x = np.concatenate([np.asarray(piece[-w:], dtype=np.float64), np.asarray(nxt[:w], dtype=np.float64)])
    n = len(x) // f
    if n == 0:
        return default
    rms = np.sqrt(np.mean(x[:n * f].reshape(n, f) ** 2, axis=1))
    rms = rms[rms > 0]
    if rms.size == 0:
        return default
    db = float(np.percentile(20 * np.log10(rms), EDIT_FLOOR_PCT))
    return min(EDIT_FLOOR_DB[1], max(EDIT_FLOOR_DB[0], db))


def take_track(units: list, rows: dict, wav_dir, out: Path, room: dict, head_db: float | None = None,
               edits: dict | None = None) -> list:
    """The film/Listen track of an ElevenLabs v2 job (review I1): its unit WAVs in order, one continuous take.
    Inside a take the units abut sample for sample (the take's own pauses). Where a unit edge is a take edge
    (row `edges`), the take's edge silence is cut back to passages.EDGE_KEEP_S of the audible speech with room
    tone laid under it, so no raw edge or digital zero remains; after the unit come row `gap_after` ms of room
    tone (a §7 punctuation seam between two takes, TAKE_SCENE_PAUSE_MS after a scene). Room tone is
    narration_join.room_tone at `room` (dbfs, fade_ms, smooth_ms), seeded per unit (expressive.gap_seed).
    head_db: where a head edge is cut, the first sample above this level counts as the speech (default
    passages.EDGE_DB); a reel passes cli.REEL_HEAD_DB, the level qc.speech_onset measures its hook at, so a quiet
    breath before the first word is laid under room tone instead of delaying the hook.
    edits: {unit_key: add_ms} pause edits (pause_edits): add_ms of room tone after that unit, at the level of the quiet
    frames either side of its cut (edit_floor_db), so the take's own pause grows without a change of floor.
    Writes `out` (mono, retime.SR) and returns [{"unit_key", "start", "end"}] in seconds, as film.narration_track."""
    import numpy as np
    from . import expressive, film, narration_join, passages, retime
    if not units:
        raise ValueError("no units")
    sr, keep = retime.SR, int(round(passages.EDGE_KEEP_S * retime.SR))

    def tone(n, key):   # exactly n samples (room_tone's smoothing kernel can outgrow a very short n)
        return np.asarray(narration_join.room_tone(n, sr, room["dbfs"], expressive.gap_seed(key),
                                                   room.get("fade_ms", 10), room.get("smooth_ms", 0.5)),
                          dtype=np.float32)[:n]
    parts, timing, t = [], [], 0
    for i, u in enumerate(units):
        k = u["unit_key"]
        row = rows.get(k) or {}
        x = retime.read(film.unit_wav(wav_dir, k))
        edges = row.get("edges") or {}
        a, b = passages._bounds(x)
        if head_db is not None and edges.get("head"):
            loud = np.flatnonzero(np.abs(x) > 10 ** (head_db / 20))
            if loud.size:
                a = int(loud[0])
        lo = max(0, a - keep) if edges.get("head") else 0
        hi = min(len(x), b + keep) if edges.get("tail") else len(x)
        piece = x[lo:hi].copy()
        if edges.get("head") and a > lo:
            piece[:a - lo] += tone(a - lo, f"{k}:head")
        if edges.get("tail") and hi > b:
            piece[b - lo:] += tone(hi - b, f"{k}:tail")
        timing.append({"unit_key": k, "start": round(t / sr, 6), "end": round((t + len(piece)) / sr, 6)})
        parts.append(piece)
        t += len(piece)
        if i < len(units) - 1:
            n = int(round((row.get("gap_after") or {}).get("ms", 0) / 1000 * sr))
            if n > 0:
                parts.append(tone(n, f"{k}:gap"))
                t += n
            add = int(round((edits or {}).get(k, 0) / 1000 * sr))
            if add > 0:
                db = edit_floor_db(piece, retime.read(film.unit_wav(wav_dir, units[i + 1]["unit_key"])), sr,
                                   room["dbfs"])
                parts.append(np.asarray(narration_join.room_tone(add, sr, db, expressive.gap_seed(f"{k}:edit"),
                                                                 room.get("fade_ms", 10), room.get("smooth_ms", 0.5)),
                                        dtype=np.float32)[:add])
                t += add
    retime.write(Path(out), np.concatenate(parts))
    return timing


def manifest_data(path):
    """A take manifest's document (v1 or v2), or None when it cannot be read."""
    return _manifest(path)


# ---------------------------------------------------------------- the score gate on an ElevenLabs job (Task 3)
def voicecheck_ok(vc) -> bool:
    """A take's voicecheck as the gate reads it (ruling 30 Nov): it passes when no check failed, or the owner
    accepted it after listening; `pass` None (the words check did not run) with no failure passes. A take with no
    voicecheck record is unchecked: it does not pass."""
    if not isinstance(vc, dict):
        return False
    if vc.get("accepted"):
        return True
    if vc.get("failures") or vc.get("pass") is False:
        return False
    return vc.get("pass") is True or (vc.get("pass") is None and vc.get("passed", True) is not False)


def takes_in_use(manifests: list) -> dict:
    """take_id -> the take (a frame too, marked "frame": its kind) of the v2 manifests oldest first: a redo job's take
    replaces the one of its source with the same take id."""
    out = {}
    for m in manifests:
        for t in m.get("takes") or []:
            out[t["take_id"]] = t
        for f in m.get("frames") or []:
            out[f["take_id"]] = dict(f, frame=f.get("kind"))
    return out


def voicecheck_state(manifests: list) -> dict:
    """{"takes": n checked, "failed": [{"take_id", "failures"}], "ran": the checks that ran on every take,
    "words_not_run": take ids without the words check}: the voicecheck of the takes a v2 job uses now.
    v1 manifests (one take per scene, no voicecheck) and Parler jobs give no takes: nothing to gate."""
    taken = takes_in_use(manifests)
    failed = [{"take_id": tid, "failures": list((t.get("voicecheck") or {}).get("failures") or [])
               or ["not checked"]} for tid, t in taken.items() if not voicecheck_ok(t.get("voicecheck"))]
    ran = [set((t.get("voicecheck") or {}).get("ran") or []) for t in taken.values()]
    return {"takes": len(taken), "failed": failed,
            "ran": sorted(set.intersection(*ran)) if ran else [],
            "words_not_run": sorted(tid for tid, t in taken.items()
                                    if "words" not in ((t.get("voicecheck") or {}).get("ran") or []))}


_PAUSE_TAG = re.compile(r"\[\s*(short pause|long pause|pause)\s*\]", re.I)
_ANY_TAG = re.compile(r"\[[^\[\]\n]*\]")


def _nonspace(text: str) -> int:
    return len("".join((text or "").split()))


def _script_pauses(script: str) -> tuple:
    """([characters of the book's text before each pause tag, ignoring spaces], the book characters in all)."""
    out, n = [], 0
    for part in re.split(r"(\[[^\[\]\n]*\])", script or ""):
        if _PAUSE_TAG.fullmatch(part):
            out.append(n)
        elif not _ANY_TAG.fullmatch(part):
            n += _nonspace(part)
    return out, n


def _inside(script_path, seq) -> set:
    """The unit keys of seq ([(unit_key, text)] in the script's order) that hold a pause tag of the script strictly
    inside their words. A tag between two units is the silence the cut splits at its middle: not an inner one.
    Nothing when the script cannot be read or does not spell seq (the strict limit then applies)."""
    try:
        script = Path(script_path).read_text(encoding="utf-8")
    except OSError:
        return set()
    at, total = _script_pauses(script)
    if total != sum(_nonspace(t) for _, t in seq):
        return set()
    out, lo = set(), 0
    for k, text in seq:
        hi = lo + _nonspace(text)
        if any(lo < p < hi for p in at):
            out.add(k)
        lo = hi
    return out


def pause_units(manifests: list, root, rows: dict, headings=()) -> set:
    """The unit keys that may hold a longer inner silence (design §9: 4.0 s at a tagged pause or heading, else 2.5 s):
    a [pause] / [short pause] / [long pause] tag inside the unit's words in its take script (v2: the takes' scripts,
    a unit's segments in their takes; v1: the scene's script), or a unit that opens with one of the film's headings.
    `rows` gives a v1 unit its text; root is the title root the manifests' paths are under."""
    root, out = Path(root), set()
    for m in manifests:
        if m.get("schema") == V2:
            by_unit = {u["unit_key"]: u for u in m.get("units") or []}
            for t in m.get("takes") or []:
                seq = []
                for sp in t.get("spans") or []:
                    u = by_unit.get(sp.get("unit_key"))
                    segs = (u or {}).get("segments") or []
                    if not (0 <= sp.get("segment", -1) < len(segs)):
                        seq = None
                        break
                    seq.append((sp["unit_key"], segs[sp["segment"]]["text"]))
                if seq:
                    out |= _inside(root / t["script"], seq)
        elif m.get("schema") == V1:
            for sc in m.get("scenes") or []:
                seq = [(u["unit_key"], (rows.get(u["unit_key"]) or {}).get("text")) for u in sc.get("units") or []]
                if sc.get("script") and seq and all(t for _, t in seq):
                    out |= _inside(root / sc["script"], seq)
    heads = ["".join(h.split()) for h in headings or () if h and h.strip()]
    for k, r in (rows or {}).items():
        text = "".join((r.get("text") or "").split())
        if text and any(text.startswith(h) for h in heads):
            out.add(k)
    return out
