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


def take_track(units: list, rows: dict, wav_dir, out: Path, room: dict) -> list:
    """The film/Listen track of an ElevenLabs v2 job (review I1): its unit WAVs in order, one continuous take.
    Inside a take the units abut sample for sample (the take's own pauses). Where a unit edge is a take edge
    (row `edges`), the take's edge silence is cut back to passages.EDGE_KEEP_S of the audible speech with room
    tone laid under it, so no raw edge or digital zero remains; after the unit come row `gap_after` ms of room
    tone (a §7 punctuation seam between two takes, TAKE_SCENE_PAUSE_MS after a scene). Room tone is
    narration_join.room_tone at `room` (dbfs, fade_ms, smooth_ms), seeded per unit (expressive.gap_seed).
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
    retime.write(Path(out), np.concatenate(parts))
    return timing
