#!/usr/bin/env python3
"""The end sequence every film closes with (references/bookends.md, "End sequence").

Hold (the film's last frame), a glimpse of the next video of the same line, the approved logo video, then Like and Subscribe (9:16: Follow).
Real footage and browser-drawn text only: nothing is generated, no network, no paid call. The logo video is used
as it is (re-timed to the film's frame rate and scaled). The golden logo watermark is NOT drawn here: the film's
overlay lays it, so the top-right 43% x 26% of the hold, glimpse and Like/Subscribe steps is left clear, and it must
not be laid over the logo video step (the record gives that step's frames). Writes OUT and OUT with a .json suffix:
the record with every source's sha256, to go in the master's sidecar.

    python3 end_sequence.py --language en --format 16:9 --line earth \
        --next-title 'What If the Ocean Turned Fresh Overnight?' --glimpse clip.mov --glimpse-of this \
        --glimpse-crop 1110:1080:442:0 --score music.wav --score-in 500 --hold master.mp4 --hold-back 1 \
        --fps 24 --size 1920x1080 --out end.mp4

The next video must be listed for the film's line in assets/subscribe-pointer/next-videos.json: an Earth film never
previews a story, or the reverse. The card is "Coming next". The picture is the next video's own opening still under a slow push
(--glimpse-of next), or moving footage of the film just
shown (never presented as the next one's); with --glimpse-crop the picture, cut free of its labels, sits above the card.

A film that fades to black at its end is cut at the held frame by the assembler, or the fade shows before the hold.
"""
import argparse
import datetime
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
REPO = next(p for p in Path(__file__).resolve().parents if (p / "contracts" / "public-site.json").is_file())
INTRO = REPO / "skills/earnalism-video/software/assets/standard-intro/v1"
POINTER = SKILL / "assets/subscribe-pointer"
FONTS = REPO / "static/maison/fonts"
NEXT_VIDEOS = POINTER / "next-videos.json"

RATE = 48000
SECONDS = {"16:9": {"hold": 2, "glimpse": 6, "logo": 3, "cta": 8},
           "9:16": {"hold": 2, "glimpse": 2, "logo": 3, "cta": 3}}
TAPS = {"16:9": {"like": 1.8, "sub": 3.4}, "9:16": {"like": 1.0, "sub": 1.8}}
# the lockup of watermark.py at WIDTH_FRAC 0.40 with its margin: x 1104-1872, y 48-278 of 1920x1080
WATERMARK_CLEAR = {"top_right_width": 0.43, "top_right_height": 0.26}
SCORE_LUFS, SCORE_PEAK_DB = -22.0, -3.0
TEXT = {
    "en": {"kicker": "Coming next", "picture": "Picture from this film", "like": "Like", "liked": "Liked",
           "16:9": {"sub": "Subscribe", "subbed": "Subscribed", "appeal": "If you enjoyed this film, like it and subscribe."},
           "9:16": {"sub": "Follow", "subbed": "Following", "appeal": "If you enjoyed this, like and follow."}},
    "bn": {"kicker": "এরপর আসছে", "picture": "ছবি এই চলচ্চিত্র থেকে", "like": "লাইক", "liked": "লাইক হয়েছে",
           "16:9": {"sub": "সাবস্ক্রাইব", "subbed": "সাবস্ক্রাইব হয়েছে", "appeal": "ভালো লাগলে লাইক ও সাবস্ক্রাইব করুন"},
           "9:16": {"sub": "ফলো", "subbed": "ফলো করছেন", "appeal": "ভালো লাগলে লাইক ও ফলো করুন"}},
}
VIDEO = {".mp4", ".mov", ".mkv", ".webm"}


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def plan(fmt: str, fps: int, hold: bool) -> list:
    """The steps in order with exact frame counts. Without a hold source the film's own last beat is the hold."""
    steps, at = [], 0
    for name, seconds in SECONDS[fmt].items():
        if name == "hold" and not hold:
            continue
        frames = round(seconds * fps)
        steps.append({"step": name, "start_frame": at, "frames": frames,
                      "start_s": round(at / fps, 4), "seconds": round(frames / fps, 4)})
        at += frames
    return steps


def parse_size(size: str, fmt: str) -> tuple:
    w, h = (int(v) for v in size.lower().split("x"))
    a, b = (int(v) for v in fmt.split(":"))
    if w * b != h * a or w % 2 or h % 2:
        raise ValueError(f"size {size} is not an even {fmt} frame")
    return w, h


def mark_off(out, steps) -> list:
    """Frame ranges of the finished, unwatermarked ending that take no watermark: the logo video, and wherever
    film-check's detector finds text or lettering under the mark (a held credits card: the whole hold). LR-038."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from eav import filmcheck          # needs cv2 (requirements-touchup)
    span = {s["step"]: (s["start_frame"], s["start_frame"] + s["frames"] - 1) for s in steps}
    hits = filmcheck._text_frames(out, [span["logo"]])[1]
    off = [span["logo"]] + [tuple(r) for r in filmcheck._runs([f for f in hits if f > span["hold"][1]])]
    if any(f <= span["hold"][1] for f in hits):
        off.append(span["hold"])
    return [f"{a}-{b}" for a, b in sorted(off)]


def check_line(line: str, title: str):
    """Owner, 23 December 2026: each line previews its own next video."""
    lines = json.loads(NEXT_VIDEOS.read_text(encoding="utf-8"))
    if title not in lines[line]:
        raise ValueError(f"{title!r} is not a next video of the {line} line ({', '.join(lines[line])}): "
                         "a film never previews another line")


def run(*cmd) -> str:
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"{Path(str(cmd[0])).name} failed: {p.stderr[-1500:]}")
    return p.stderr


def ffmpeg(*args) -> str:
    return run("ffmpeg", "-y", "-hide_banner", "-v", "error", "-nostdin", *args)


def duration(path) -> float:
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return float(p.stdout)


def fit(w, h, fps) -> str:
    return (f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos:out_color_matrix=bt709:"
            f"out_range=tv,crop={w}:{h},setsar=1")


def encode(out, frames, fps, inputs, graph):
    ffmpeg(*inputs, "-filter_complex", graph, "-map", "[v]", "-an", "-frames:v", frames, "-r", fps,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-threads", "2", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", out)


def last_frame(src, out, back: float = 0.0):
    """The last frame of a video (or a still); `back` > 0 takes the frame that long before the end."""
    if Path(src).suffix.lower() not in VIDEO:
        ffmpeg("-i", src, "-frames:v", "1", out)
    elif back:
        ffmpeg("-sseof", f"-{back}", "-i", src, "-frames:v", "1", "-update", "1", out)
    else:
        ffmpeg("-sseof", "-1", "-i", src, "-update", "1", out)     # every frame overwrites: the last one stays


def overlays(work: Path, name: str, cfg: dict) -> Path:
    out = work / name
    out.mkdir()
    (out / "cfg.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    run("node", POINTER / "shot3.js", out / "cfg.json", out)
    return out


def sfx(path: Path, seconds: float, taps: dict):
    """Original synthesis: a soft wooden tap and a tick on each press, and a two-partial bell."""
    buf = [0.0] * int(seconds * RATE)

    def tone(at, freq, length, amp, decay):
        start = int(at * RATE)
        for i in range(int(length * RATE)):
            if start + i < len(buf):
                t = i / RATE
                buf[start + i] += amp * min(1.0, t / 0.002) * math.exp(-t * decay) * math.sin(2 * math.pi * freq * t)

    for at in taps.values():
        tone(at, 210, 0.12, 0.22, 45)
        tone(at + 0.01, 1900, 0.04, 0.06, 120)
    tone(taps["sub"] + 0.2, 1320, 1.2, 0.09, 4)
    tone(taps["sub"] + 0.2, 1980, 0.9, 0.04, 6)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32767)) for v in buf))


def score_gain(score, at: float, seconds: float) -> dict:
    log = run("ffmpeg", "-hide_banner", "-nostats", "-ss", at, "-t", seconds, "-i", score,
              "-af", "ebur128=peak=true", "-f", "null", "-")
    loud = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", log)[-1])
    if loud <= -69:
        raise ValueError(f"the score passage from {at} s is silent")
    return {"passage_lufs": loud, "passage_peak_dbfs": peak,
            "gain_db": round(min(SCORE_LUFS - loud, SCORE_PEAK_DB - peak), 2)}


def audio(out, total, steps, score, score_in, gain_db, logo_video, sfx_wav):
    """Score under the glimpse, the logo video's own sound, then the score again with the button sounds."""
    at = {s["step"]: s for s in steps}
    inputs, parts, labels = [], [], []

    def add(src, start, length, extra="", pre=()):
        i = len(labels)
        inputs.extend([*pre, "-i", src])
        parts.append(f"[{i}:a]atrim=0:{length:.4f},aresample={RATE},aformat=channel_layouts=stereo{extra},"
                     f"adelay={round(start * 1000)}:all=1[a{i}]")
        labels.append(f"[a{i}]")

    if score:
        for name in ("glimpse", "cta"):
            s = at[name]
            offset = score_in + s["start_s"] - at["glimpse"]["start_s"]
            fade = f",volume={gain_db}dB,afade=t=in:d=0.5,afade=t=out:st={max(0, s['seconds'] - 0.8):.3f}:d=0.8"
            add(score, s["start_s"], s["seconds"], fade, ("-ss", f"{offset:.4f}"))
    add(logo_video, at["logo"]["start_s"], at["logo"]["seconds"])
    add(sfx_wav, at["cta"]["start_s"], at["cta"]["seconds"])
    graph = ";".join(parts) + (f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=longest,"
                               f"alimiter=limit=0.84:level=disabled,apad,atrim=0:{total:.4f}[a]")
    ffmpeg(*inputs, "-filter_complex", graph, "-map", "[a]", "-ar", RATE, "-c:a", "pcm_s16le", out)


def build(a) -> dict:
    w, h = parse_size(a.size, a.format)
    fps = a.fps
    check_line(a.line, a.next_title)
    glimpse = Path(a.glimpse)
    score = None if not a.score or a.score.lower() == "none" else Path(a.score)
    hold = Path(a.hold) if a.hold else None
    logo = INTRO / ("landscape.mp4" if a.format == "16:9" else "portrait.mp4")
    if sha256(logo) != json.loads((INTRO / "manifest.json").read_text())["files"][logo.name]:
        raise ValueError(f"{logo.name} differs from the approved standard intro")
    for f in (glimpse, score, hold):
        if f and not f.is_file():
            raise ValueError(f"missing source {f}")
    crop = a.glimpse_crop
    if crop and not re.fullmatch(r"\d+:\d+:\d+:\d+", crop):
        raise ValueError("--glimpse-crop is W:H:X:Y")
    subtitle = a.next_subtitle or (TEXT[a.language]["picture"] if a.glimpse_of == "this" else None)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    steps = plan(a.format, fps, bool(hold))
    at = {s["step"]: s for s in steps}
    words = TEXT[a.language]
    base = {"format": a.format, "width": w}
    taps = TAPS[a.format]
    gain, held_s = None, 0.0
    with tempfile.TemporaryDirectory(prefix="endseq-") as td:
        work = Path(td)
        seg = {s["step"]: work / f"{s['step']}.mp4" for s in steps}
        if hold:
            last_frame(hold, work / "hold.png", a.hold_back)
            log = run("ffmpeg", "-hide_banner", "-i", work / "hold.png", "-vf", "signalstats,metadata=print",
                      "-f", "null", "-")
            if float(re.findall(r"YMAX=([\d.]+)", log)[-1]) < 40:
                raise ValueError("the hold frame is black (the film fades out): set --hold-back to before the fade")
            encode(seg["hold"], at["hold"]["frames"], fps,
                   ["-loop", "1", "-framerate", fps, "-i", work / "hold.png"], f"[0:v]{fit(w, h, fps)}[v]")

        n, secs = at["glimpse"]["frames"], at["glimpse"]["seconds"]
        card = overlays(work, "card", {**base, "mode": "glimpse", "centre": bool(crop), "text": {
            "kicker": words["kicker"], "title": a.next_title, "line": subtitle}}) / "card.png"
        still = glimpse.suffix.lower() in (".png", ".jpg", ".jpeg")
        held_s = 0.0 if still else round(max(0.0, secs - (duration(glimpse) - a.glimpse_in)), 3)
        if crop:     # the picture above, the card below it, on the picture's own black
            box_h = round(h * (0.72 if a.format == "16:9" else 0.62)) // 2 * 2
            top = round(h * (0.0 if a.format == "16:9" else 0.02)) // 2 * 2
            picture = (f"crop={crop},fps={fps},scale={w}:{box_h}:force_original_aspect_ratio=decrease:flags=lanczos:"
                       f"out_color_matrix=bt709:out_range=tv,pad={w}:{h}:(ow-iw)/2:{top}+({box_h}-ih)/2:black,setsar=1")
        else:
            picture = fit(w, h, fps)
        if still:      # the next video's own opening still under a slow push
            picture = (f"scale={w * 4}:{h * 4}:force_original_aspect_ratio=increase:flags=lanczos,crop={w * 4}:{h * 4},"
                       f"zoompan=z='1+0.06*on/{n - 1}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={n}:s={w}x{h}:fps={fps},"
                       + fit(w, h, fps))
        encode(seg["glimpse"], n, fps,
               [*([] if still else ["-ss", a.glimpse_in]), "-i", glimpse, "-loop", "1", "-framerate", fps, "-i", card],
               f"[0:v]{picture},tpad=stop_mode=clone:stop_duration={secs},format=yuv420p[bg];"
               "[1:v]format=rgba,fade=t=in:st=0.3:d=0.7:alpha=1[t];[bg][t]overlay=0:0:shortest=1,format=yuv420p[v]")

        encode(seg["logo"], at["logo"]["frames"], fps, ["-i", logo],
               f"[0:v]{fit(w, h, fps)},tpad=stop_mode=clone:stop_duration=1[v]")

        n = at["cta"]["frames"]
        moving = min(n, round((taps["sub"] + 1.3) * fps))     # after this the overlay is still
        frames = overlays(work, "cta", {**base, "mode": "cta", "taps": taps, "times": [i / fps for i in range(moving)],
                                        "text": {**{k: words[k] for k in ("like", "liked")}, **words[a.format]}})
        last_frame(logo, work / "logo-last.png")
        encode(seg["cta"], n, fps,
               ["-loop", "1", "-framerate", fps, "-i", work / "logo-last.png", "-framerate", fps, "-i", frames / "f%04d.png"],
               f"[0:v]{fit(w, h, fps)}[bg];[bg][1:v]overlay=0:0:eof_action=repeat,format=yuv420p[v]")

        total = sum(s["frames"] for s in steps) / fps
        if score:
            gain = score_gain(score, a.score_in, at["cta"]["start_s"] + at["cta"]["seconds"] - at["glimpse"]["start_s"])
        sfx(work / "sfx.wav", at["cta"]["seconds"], taps)
        audio(work / "audio.wav", total, steps, score, a.score_in, gain and gain["gain_db"], logo, work / "sfx.wav")
        (work / "list.txt").write_text("".join(f"file '{seg[s['step']]}'\n" for s in steps))
        ffmpeg("-f", "concat", "-safe", "0", "-i", work / "list.txt", "-i", work / "audio.wav", "-map", "0:v",
               "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out)

    def source(role, path, **extra):
        p = Path(path).resolve()
        name = str(p.relative_to(REPO)) if p.is_relative_to(REPO) else p.name
        return {"role": role, "path": name, "sha256": sha256(p), **extra}

    sources = [source("logo_video", logo)]
    if hold:
        sources.append(source("hold_frame_of", hold, seconds_before_end=a.hold_back))
    sources.append(source("glimpse", glimpse, in_s=a.glimpse_in, last_frame_held_s=held_s,
                          picture_of="this_film" if a.glimpse_of == "this" else "next_film", crop=crop))
    if score:
        sources.append(source("score", score, in_s=a.score_in, **gain))
    sources += [source("template", POINTER / "anim3.html"), source("template", POINTER / "shot3.js"),
                source("script", Path(__file__)), source("contract", REPO / "contracts/public-site.json"),
                source("next_videos", NEXT_VIDEOS), source("font", FONTS / "cormorant-garamond-latin-wght-normal.woff2"),
                source("font", FONTS / "dm-sans-latin-standard-normal.woff2"),
                source("font", FONTS / "noto-serif-bengali-bengali-500-normal.woff2")]
    site = json.loads((REPO / "contracts/public-site.json").read_text())
    record = {"schema": "eav.end-sequence/1",
              "built_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "language": a.language, "format": a.format, "size": [w, h], "fps": fps,
              "next": {"line": a.line, "title": a.next_title, "subtitle": subtitle,
                       "card": "coming_next"},
              "website_shown": site["website_public"], "steps": steps, "hold_included": bool(hold),
              "logo_watermark": {"drawn": False, "clear_zone": WATERMARK_CLEAR, "off_frames": mark_off(out, steps),
                                 "lay_on": [s["step"] for s in steps if s["step"] != "logo"]},
              "button_sounds": "synthesised by end_sequence.py", "sources": sources,
              "output": {"file": out.name, "sha256": sha256(out), "bytes": out.stat().st_size,
                         "frames": sum(s["frames"] for s in steps), "seconds": round(total, 4)}}
    out.with_suffix(".json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return record


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--language", choices=tuple(TEXT), required=True)
    ap.add_argument("--format", choices=tuple(SECONDS), default="16:9")
    ap.add_argument("--line", choices=("earth", "story"), required=True, help="this film's line")
    ap.add_argument("--next-title", required=True, help="listed for that line in next-videos.json")
    ap.add_argument("--next-subtitle", help="a second line under the title")
    ap.add_argument("--glimpse", required=True, help="a moving clip, or the next video's opening still (slow push), with no open defect")
    ap.add_argument("--glimpse-of", choices=("next", "this"), required=True,
                    help="whose footage it is: the next video's, or the film just shown (card: Coming next)")
    ap.add_argument("--glimpse-crop", help="W:H:X:Y cut from the clip, placed above the card")
    ap.add_argument("--glimpse-in", type=float, default=0.0)
    ap.add_argument("--score", default="none", help="a passage of this film's own score (music, not the full mix)")
    ap.add_argument("--score-in", type=float, default=0.0)
    ap.add_argument("--hold", help="the film (or a still): its last frame is held 2 s before the glimpse")
    ap.add_argument("--hold-back", type=float, default=0.0,
                    help="take the held frame this many seconds before the end, past a closing fade")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        rec = build(a)
    except (ValueError, RuntimeError) as e:
        sys.exit(f"end_sequence: {e}")
    print(f"{a.out}: {rec['output']['seconds']} s, {rec['output']['frames']} frames, {rec['output']['sha256'][:12]}")


if __name__ == "__main__":
    main()
