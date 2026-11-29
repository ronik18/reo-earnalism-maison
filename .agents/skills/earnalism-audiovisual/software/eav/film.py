"""Narration track, SRT subtitles and illustrated film assembly (ffmpeg subprocess)."""
import json
import subprocess
import tempfile
from pathlib import Path

from .voice import voice_units

RATE = 48000
FPS = 25
FADE_S = 0.8
END_CARD_S = 3.0
VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv")


def _has_audio(path) -> bool:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                          "stream=index", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return bool(out.stdout.strip())
ZOOM_END = 0.06  # 1.00 -> 1.06
LOGO_WIDTH_FRAC = 0.09
LOGO_MARGIN_FRAC = 0.03
STILL_EXTS = (".png", ".jpg", ".jpeg", ".webp")


def _duration(path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "json", str(path)], check=True, capture_output=True, text=True)
    return float(json.loads(r.stdout)["format"]["duration"])


def _ffmpeg(args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *args], check=True)


def _dirs(dirs) -> list:
    """One folder, or the folders of a chunk group in chunk order."""
    return [Path(d) for d in dirs] if isinstance(dirs, (list, tuple)) else [Path(dirs)]


class Takes:
    """A narration job's folders (one, or a chunk group's) plus the units whose redone take
    (job narration --redo-units, accepted at import) replaces the job's own: unit_key -> WAV."""

    def __init__(self, dirs, replaced: dict):
        self.dirs = _dirs(dirs)
        self.replaced = {k: Path(p) for k, p in replaced.items()}


def unit_wav(wav_dir, key: str) -> Path:
    """<key>.wav in the one folder (of a chunk group) that holds it; never in two. With Takes, a
    replaced unit's redone take instead."""
    if isinstance(wav_dir, Takes):
        if key in wav_dir.replaced:
            if not wav_dir.replaced[key].is_file():
                raise ValueError(f"missing redone narration WAV for unit {key!r}: "
                                 f"{wav_dir.replaced[key]}")
            return wav_dir.replaced[key]
        wav_dir = wav_dir.dirs
    found = [d / f"{key}.wav" for d in _dirs(wav_dir) if (d / f"{key}.wav").is_file()]
    if not found:
        raise ValueError(f"missing narration WAV for unit {key!r}")
    if len(found) > 1:
        raise ValueError(f"narration WAV for unit {key!r} is in more than one chunk")
    return found[0]


def _decode_mono(path, n: int):
    """The WAV as RATE mono float32 samples, padded or trimmed to exactly n samples."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1",
                        "-ar", str(RATE), "-"], check=True, capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.float32)
    return np.pad(a, (0, max(0, n - len(a))))[:n]


def _room_track(units, paths, out: Path, room: dict, tidied=None) -> list:
    """narration_track for an expressive title: every pause is room tone (eav.narration_join.
    room_tone, seeded per gap by eav.expressive.gap_seed) instead of digital silence, each take's
    silent padding is cut (narration_join.tidy) and each line (each voice segment of a joined unit,
    from its unit's segment_seconds/segment_gaps_ms) is levelled toward the story's median speech
    level (narration_join.level_gain_db). Two passes: measure every take, then stream unit by
    unit into one mono 16-bit WAV; timing is computed from the takes as written."""
    import numpy as np
    from .expressive import gap_seed
    from .narration_join import level_gain_db, room_tone, segment_spans, speech_level_db, tidy

    def raw(u):
        p = paths[u["unit_key"]]
        return _decode_mono(p, int(round(_duration(p) * RATE)))

    def parts(u, x):
        """[(a, b)] sample spans to level on their own: each voice segment of a joined unit whose
        recorded segment seconds (plus gaps) match the take, else the whole take."""
        spans = segment_spans(u.get("segment_seconds"), u.get("segment_gaps_ms"), len(x), RATE)
        return spans or [(0, len(x))]

    levels = {}
    for u in units:
        x = raw(u)
        levels[u["unit_key"]] = [(speech_level_db(x[a:b], RATE), float(np.abs(x[a:b]).max()) if b > a else 0.0)
                                 for a, b in parts(u, x)]
    known = [lv for row in levels.values() for lv, _ in row if lv is not None]
    target = float(np.median(known)) if known else None
    w = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1",
                          "-i", "-", "-ar", str(RATE), "-c:a", "pcm_s16le", str(out)],
                         stdin=subprocess.PIPE)
    timing, t = [], 0.0
    try:
        for i, u in enumerate(units):
            x = raw(u).copy()
            gains = []
            for (a, b), (level, peak) in zip(parts(u, x), levels[u["unit_key"]]):
                g = level_gain_db(level, target, peak)
                gains.append(g)
                if g:
                    x[a:b] *= 10 ** (g / 20)
            x, report = tidy(x, RATE)  # the composed pause replaces the take's own padding
            gain = gains[0] if len(gains) == 1 else gains
            dur = len(x) / RATE
            timing.append({"unit_key": u["unit_key"], "start": round(t, 3), "end": round(t + dur, 3)})
            if tidied is not None:
                tidied[u["unit_key"]] = dict(report, gain_db=gain)
            pause = 0.0 if i == len(units) - 1 else u.get("pause_after_ms", 0) / 1000
            w.stdin.write(x.tobytes())
            if pause > 0:
                w.stdin.write(room_tone(int(round(pause * RATE)), RATE, room["dbfs"],
                                        gap_seed(u["unit_key"]), room["fade_ms"],
                                        room["smooth_ms"]).tobytes())
            t += dur + pause
    finally:
        w.stdin.close()
        if w.wait() != 0:
            raise RuntimeError("ffmpeg failed writing the narration track")
    if tidied is not None:
        tidied["_target_level_db"] = round(target, 2) if target is not None else None
    return timing


def narration_track(units: list, wav_dir, out: Path, room=None, tidied=None) -> list:
    """Concatenate <unit_key>.wav files with each unit's pause; no pause after the last.
    wav_dir is a folder or the list of a chunk group's folders. room: room-tone settings
    {"dbfs", "fade_ms", "smooth_ms"} of an expressive title (eav.expressive): the pauses are then
    soft room tone instead of digital silence, and each take's silent padding is cut first
    (eav.narration_join.tidy; tidied, a dict, receives unit_key -> what was cut); None (every other
    title): silence and untouched takes, as always.

    Returns [{"unit_key", "start", "end"}] measured from the real WAV durations.
    """
    seen, paths = set(), {}
    for u in units:
        k = u["unit_key"]
        if k in seen:
            raise ValueError(f"duplicate unit_key {k!r}")
        seen.add(k)
        paths[k] = unit_wav(wav_dir, k)
    if not units:
        raise ValueError("no units")
    if room:
        return _room_track(units, paths, out, room, tidied)
    timing, t = [], 0.0
    parts, args = [], []
    for i, u in enumerate(units):
        path = paths[u["unit_key"]]
        dur = _duration(path)
        timing.append({"unit_key": u["unit_key"], "start": round(t, 3), "end": round(t + dur, 3)})
        pause = 0.0 if i == len(units) - 1 else u.get("pause_after_ms", 0) / 1000
        args += ["-i", str(path)]
        parts.append(f"[{i}:a]aresample={RATE},aformat=channel_layouts=mono,"
                     f"apad=pad_dur={pause:.3f}[a{i}]")
        t += dur + pause
    graph = ";".join(parts) + ";" + "".join(f"[a{i}]" for i in range(len(units))) + \
        f"concat=n={len(units)}:v=0:a=1[o]"
    with tempfile.TemporaryDirectory() as td:
        script = Path(td) / "graph.txt"
        script.write_text(graph)
        _ffmpeg([*args, "-filter_complex_script", str(script), "-map", "[o]",
                 "-ar", str(RATE), "-c:a", "pcm_s16le", str(out)])
    return timing


def _ts(s: float) -> str:
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    sec, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"


def subtitles(timing: list, units: list) -> str:
    text = {u["unit_key"]: u["text"] for u in units}
    cues = []
    for i, t in enumerate(timing, 1):
        if t["unit_key"] not in text:
            raise ValueError(f"no unit text for {t['unit_key']!r}")
        cues.append(f"{i}\n{_ts(t['start'])} --> {_ts(t['end'])}\n{text[t['unit_key']]}\n")
    return "\n".join(cues)


def _scenes(plan: dict, film=None) -> list:
    """Scenes of exactly one film: a film dict, or a plan plus a film index."""
    if "scenes" in plan:
        if film not in (None, 0):
            raise ValueError("film index given for a single-film dict")
        return plan["scenes"]
    films = plan["films"]
    if film is None:
        if len(films) != 1:
            raise ValueError("series plan has several films: pass film=<index>")
        film = 0
    if not isinstance(film, int) or not 0 <= film < len(films):
        raise ValueError(f"film index {film!r} out of range")
    return films[film]["scenes"]


def _check_timing(scenes: list, timing: list, language: str):
    """Timing must be unique and cover exactly the units the plan's scenes produce."""
    keys = [t["unit_key"] for t in timing]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate unit_key in timing")
    expected = []
    for sc in scenes:
        expected += [u["unit_key"] for u in voice_units(sc, {"description": ""}, None, language)]
    if set(keys) != set(expected):
        missing, extra = set(expected) - set(keys), set(keys) - set(expected)
        raise ValueError(f"timing does not match plan units: missing {sorted(missing)}, "
                         f"unexpected {sorted(extra)}")


def _stills(stills_dir, scene_id: str) -> list:
    """The scene's stills in name order, from one folder, across a chunk group's folders, or from a
    map key -> file (the per-key rule: each key's still from the newest imported job holding it)."""
    mine = lambda stem: stem == scene_id or stem.startswith(scene_id + "-") or stem.startswith(scene_id + "_")
    if isinstance(stills_dir, dict):
        # ordered by key: a retouched still's file is <key>-<n>.png
        found = [Path(p) for k, p in sorted(stills_dir.items()) if mine(k)]
        if not found:
            raise ValueError(f"no still for scene {scene_id!r} in the stills map")
        return found
    found = sorted((p for d in _dirs(stills_dir) for p in d.iterdir()
                    if p.suffix.lower() in STILL_EXTS and mine(p.stem)), key=lambda p: p.name)
    if len({p.name for p in found}) != len(found):
        raise ValueError(f"a still of scene {scene_id!r} is in more than one chunk")
    if not found:
        raise ValueError(f"no still for scene {scene_id!r} in {stills_dir}")
    return found


def assemble(plan, timing, stills_dir, mixed_audio, logo: Path, end_card: Path,
             out: Path, size=(1920, 1080), film=None, language: str = "en") -> dict:
    """Zoompan-pushed stills joined by xfade on narration boundaries, logo top-right,
    END card appended once; exactly one film per call (film=index for a series plan);
    timing must match the plan's voice units exactly; audio is the mixed track (padded under the end card)."""
    W, H = size
    scenes = _scenes(plan, film)
    if not scenes:
        raise ValueError("plan has no scenes")
    _check_timing(scenes, timing, language)
    narr_end = timing[-1]["end"] if timing else 0.0
    total = max(narr_end, _duration(mixed_audio))

    starts = []
    for sc in scenes:
        sid = sc["scene_id"]
        mine = [t for t in timing if t["unit_key"].startswith(sid + "-")]
        if not mine:
            raise ValueError(f"no narration timing for scene {sid!r}")
        starts.append(mine[0]["start"])
    stills = [_stills(stills_dir, sc["scene_id"]) for sc in scenes]
    starts[0] = 0.0
    ends = starts[1:] + [total]

    clips = []  # (path, duration)
    for i, files in enumerate(stills):
        span = (ends[i] - starts[i]) / len(files)
        clips += [(f, span) for f in files]
    if any(d <= 0 for _, d in clips):
        raise ValueError("non-positive scene duration")
    n = len(clips)
    fades = [min(FADE_S, clips[k][1], clips[k + 1][1]) for k in range(n - 1)]
    lens = [clips[k][1] + (fades[k - 1] if k else 0.0) for k in range(n)]
    bounds, acc = [], 0.0
    for _, d in clips[:-1]:
        acc += d
        bounds.append(acc)

    args, graph = [], []
    for k, (path, _) in enumerate(clips):
        frames = max(2, int(round(lens[k] * FPS)))
        args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{lens[k]:.3f}", "-i", str(path)]
        graph.append(
            f"[{k}:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,"
            f"crop={W * 2}:{H * 2},"
            f"zoompan=z='1+{ZOOM_END}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d=1:s={W}x{H}:fps={FPS},format=yuv420p,setsar=1[v{k}]")
    cur = "v0"
    for k in range(n - 1):
        nxt = f"x{k}"
        graph.append(f"[{cur}][v{k + 1}]xfade=transition=fade:duration={fades[k]:.3f}"
                     f":offset={bounds[k] - fades[k]:.3f}[{nxt}]")
        cur = nxt
    lw = int(W * LOGO_WIDTH_FRAC)
    mg = int(W * LOGO_MARGIN_FRAC)
    base = n  # input indices after clips
    # The approved END is a short video with its own sound (earnalism-video outro); a still image
    # is looped silently. Either way it lasts END_CARD_S.
    end_is_video = Path(end_card).suffix.lower() in VIDEO_EXTS
    end_in = (["-t", f"{END_CARD_S:.3f}", "-i", str(end_card)] if end_is_video else
              ["-loop", "1", "-framerate", str(FPS), "-t", f"{END_CARD_S:.3f}", "-i", str(end_card)])
    args += ["-i", str(logo), *end_in, "-i", str(mixed_audio)]
    graph.append(f"[{base}:v]scale={lw}:-1[lg]")
    graph.append(f"[{cur}][lg]overlay=x=W-w-{mg}:y={mg}:format=auto,fps={FPS},"
                 f"trim=0:{total:.3f},setpts=PTS-STARTPTS[main]")
    graph.append(f"[{base + 1}:v]trim=0:{END_CARD_S:.3f},setpts=PTS-STARTPTS,"
                 f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
                 f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps={FPS},format=yuv420p,setsar=1[end]")
    graph.append("[main]format=yuv420p[mainf]")
    graph.append("[mainf][end]concat=n=2:v=1:a=0[v]")
    full = total + END_CARD_S
    if end_is_video and _has_audio(end_card):
        graph.append(f"[{base + 2}:a]aresample={RATE},aformat=channel_layouts=stereo,"
                     f"atrim=0:{total:.3f},apad=whole_dur={total:.3f},asetpts=PTS-STARTPTS[na]")
        graph.append(f"[{base + 1}:a]aresample={RATE},aformat=channel_layouts=stereo,"
                     f"atrim=0:{END_CARD_S:.3f},apad=whole_dur={END_CARD_S:.3f},asetpts=PTS-STARTPTS[ea]")
        graph.append("[na][ea]concat=n=2:v=0:a=1[a]")
    else:
        graph.append(f"[{base + 2}:a]aresample={RATE},aformat=channel_layouts=stereo,"
                     f"atrim=0:{total:.3f},apad=whole_dur={full:.3f}[a]")
    with tempfile.TemporaryDirectory() as td:
        script = Path(td) / "graph.txt"
        script.write_text(";".join(graph))
        _ffmpeg([*args, "-filter_complex_script", str(script), "-map", "[v]", "-map", "[a]",
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                 "-c:a", "aac", "-b:a", "192k", "-t", f"{full:.3f}",
                 "-movflags", "+faststart", str(out)])
    return {"duration": full, "narration_end": narr_end, "scenes": len(scenes),
            "clips": n, "size": list(size), "path": str(out)}
