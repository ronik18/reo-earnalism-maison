#!/usr/bin/env python3
"""Two vertical (9:16) Shorts of the Earth film, cut locally from private master V13. No network, no paid call.

Each Short is re-laid for a tall screen, not letterboxed: the picture area of each shot is cropped from the master
(side notes and corner tags of the 16:9 frame are left out and written again in the tall layout), with the film's own
narration and mix for the same time range, burned captions from the film's caption file, the small emblem, and the
9:16 end sequence of references/bookends.md (short 2 also shows a 2 s glimpse of the next film).

    python3 -I production/audiovisual/earth-stops/release/make_shorts.py [--only s1|s2] [--stills]

Writes release/media/earth-short-<n>.mp4 and a .json record beside it. --stills writes one PNG per shot for a look.
These are a maker's cuts: nothing here is reviewed or accepted, and nothing is published.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
TITLE = HERE.parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "skills/earnalism-audiovisual/software/scripts"))
import watermark  # noqa: E402

MASTER = TITLE / "master-v13/media/private-master-v13.mp4"
MASTER_SHA = "b3065a0dca32c5748b5f4e5d3d9b0dfd968a8602b61cc869701a4ca8b2d12a59"
SRT = TITLE / "captions/earth-stops-v7.6.en.srt"
INTRO = REPO / "skills/earnalism-video/software/assets/standard-intro/v1/portrait.mp4"
SCORE = TITLE / "media/sound-mix3-stems/mix3-music-at-master-level.wav"
STILL = REPO / "production/audiovisual/ocean-turned-fresh/stills/ocean-first-image-v1.png"
FONTS = TITLE / "rights/fonts"
OUT = HERE / "media"
W, H, FPS = 1080, 1920, 24
BG = (3, 5, 10)
CREAM, GOLD, GREY, RED = (255, 247, 234), (230, 194, 122), (176, 184, 198), (200, 16, 46)
AREA_TOP, AREA_BOTTOM = 455, 1305          # the picture area of the tall layout
CAPTION_Y, NOTE_Y = 1325, 1540            # kept above the bottom strip the apps draw over

# shot -> (first frame, end frame, crop box in the 1920x1080 master, circle (cx, cy, r) or None, erase boxes, tag)
SHOTS = {
    20: (4161, 4365, (90, 60, 1850, 960), None, [(1740, 30, 1900, 180)], ""),
    21: (4365, 4628, (270, 172, 1860, 970), None, [(270, 172, 560, 250)], "Today"),
    22: (4628, 4930, (800, 165, 1840, 960), None, [], "Case 3: no spin left"),
    61: (11959, 12113, (446, 16, 1494, 1064), (970, 540, 524), [], "Today's real Earth"),
    62: (12113, 12253, (520, 170, 1830, 900), None, [(0, 140, 800, 250)], "Today's real Earth"),
    63: (12253, 12491, (90, 170, 1720, 950), None, [], "Today's real Earth"),
    64: (12491, 12687, (446, 16, 1494, 1064), (970, 540, 524), [], "Today's real Earth"),
}
SHORTS = {
    "s1": {"file": "earth-short-1.mp4", "frames": (4198, 4930), "shots": [20, 21, 22],
           "head": ["IF EARTH HAD NO SPIN,", "WHERE WOULD THE SUN GO?"], "glimpse": False,
           "cta": "The full film answers it",
           "note": "Thought experiment. Drawn diagrams, not to scale. Synthetic voice, AI music."},
    "s2": {"file": "earth-short-2.mp4", "frames": (11962, 12670), "shots": [61, 62, 63, 64],
           "head": ["IS EARTH SLOWING", "TO A STOP?"], "glimpse": True,
           "cta": "More Earth questions soon",
           "note": "Computer renders from NASA data and drawn charts. Synthetic voice, AI music."},
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def font(name: str, size: int):
    return ImageFont.truetype(str(FONTS / name), size)


def bold(size):
    return font("InterDisplay-Bold.otf", size)


def semi(size):
    return font("Inter-SemiBold.otf", size)


def regular(size):
    return font("Inter-Regular.otf", size)


def cues():
    out = []
    for block in SRT.read_text(encoding="utf-8").strip().split("\n\n"):
        lines = block.split("\n")
        a, b = [sum(float(x) * m for x, m in zip(re.split("[:]", t.replace(",", ".")), (3600, 60, 1)))
                for t in lines[1].split(" --> ")]
        out.append((a, b, " ".join(lines[2:])))
    return out


def wrap(draw, text, fnt, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def centred(draw, y, text, fnt, fill):
    draw.text((W / 2, y), text, font=fnt, fill=fill, anchor="ma")


def mark():
    lw, lh, x, y, _ = watermark.layout(W, H)
    return watermark.emblem(watermark.LOCKUP, (lw, lh)), (x, y)


def compose(spec, shot, frame, caption, emblem):
    _, _, box, circle, erase, tag = SHOTS[shot]
    if circle:
        cx, cy, r = circle
        mask = Image.new("L", (frame.width * 2, frame.height * 2), 0)
        ImageDraw.Draw(mask).ellipse((2 * (cx - r), 2 * (cy - r), 2 * (cx + r), 2 * (cy + r)), fill=255)
        frame = Image.composite(frame, Image.new("RGB", frame.size, frame.getpixel((4, frame.height - 4))),
                                mask.resize(frame.size, Image.LANCZOS))
    if erase:
        frame = frame.copy()
        d = ImageDraw.Draw(frame)
        for e in erase:
            d.rectangle(e, fill=frame.getpixel((max(e[0] - 4, 0), e[1] + 4)))
    part = frame.crop(box)
    scale = min(W / part.width, (AREA_BOTTOM - AREA_TOP) / part.height)
    part = part.resize((round(part.width * scale), round(part.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), part.getpixel((2, 2)))
    fade = Image.new("L", part.size, 255)                 # soft top and bottom edges, so a crop shows no hard line
    fd = ImageDraw.Draw(fade)
    for i in range(28):
        level = round(255 * i / 28)
        fd.line((0, i, part.width, i), fill=level)
        fd.line((0, part.height - 1 - i, part.width, part.height - 1 - i), fill=level)
    canvas.paste(part, ((W - part.width) // 2, AREA_TOP + (AREA_BOTTOM - AREA_TOP - part.height) // 2), fade)
    d = ImageDraw.Draw(canvas)
    y = 210
    for line in spec["head"]:
        size = 76
        while d.textlength(line, font=bold(size)) > 1000:
            size -= 2
        centred(d, y, line, bold(size), CREAM)
        y += 92
    centred(d, 410, tag, semi(40), GOLD)
    if caption:
        lines = wrap(d, caption, semi(52), 940)
        y = CAPTION_Y
        for line in lines:
            centred(d, y, line, semi(52), CREAM)
            y += 66
    for i, line in enumerate(wrap(d, spec["note"], regular(32), 900)):
        centred(d, NOTE_Y + 42 * i, line, regular(32), GREY)
    canvas.paste(emblem[0], emblem[1], emblem[0])
    return canvas


def glimpse_frame(emblem):
    still = Image.open(STILL).convert("RGB").crop((230, 0, 1770, 1080))
    still = still.resize((W, round(1080 * W / still.width)), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), BG)
    canvas.paste(still, (0, 380))
    d = ImageDraw.Draw(canvas)
    y = 380 + still.height + 60
    centred(d, y, "Coming next", semi(48), GOLD)
    centred(d, y + 90, "What If the Ocean", bold(80), CREAM)
    centred(d, y + 190, "Turned Fresh Overnight?", bold(72), CREAM)
    centred(d, y + 310, "AI-generated image", regular(36), GREY)
    canvas.paste(emblem[0], emblem[1], emblem[0])
    return canvas


def cta_frame(spec, last_logo):
    canvas = last_logo.copy()
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((170, 1270, 520, 1390), radius=60, fill=(122, 10, 10))
    d.rounded_rectangle((560, 1270, 910, 1390), radius=60, fill=RED)
    d.text((345, 1330), "Like", font=semi(56), fill=CREAM, anchor="mm")
    d.text((735, 1330), "Follow", font=semi(56), fill=CREAM, anchor="mm")
    centred(d, 1460, spec["cta"], semi(48), (122, 10, 10))
    return canvas


def decode(path, start, count, fps=None, size=(1920, 1080)):
    """`count` RGB frames of `path` from frame `start` (at `fps`, default the source's 24)."""
    vf = [f"fps={fps}"] if fps else []
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start / FPS:.6f}", "-i", str(path), "-frames:v", str(count)]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = size[0] * size[1] * 3
    for _ in range(count):
        raw = proc.stdout.read(n)
        if len(raw) < n:
            break
        yield Image.frombytes("RGB", size, raw)
    proc.stdout.close()
    proc.wait()


def audio_graph(spec, film_frames, glimpse, logo, cta):
    """ffmpeg inputs and filter for the sound: the film's own mix, then (glimpse) the score, the logo video's own
    sound, and the score again under the Like and Follow card."""
    start = spec["frames"][0] / FPS
    parts, inputs = [], []

    def add(path, ss, seconds, gain=None):
        i = len(inputs)
        inputs.append(["-ss", f"{ss:.6f}", "-t", f"{seconds:.6f}", "-i", str(path)])
        f = f"[{i + 1}:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={seconds:.6f},atrim=0:{seconds:.6f}"
        if gain is not None:
            f += f",volume={gain}dB"
        f += f",afade=t=in:d=0.06,afade=t=out:st={seconds - 0.15:.6f}:d=0.15[a{i}]"
        parts.append(f)

    add(MASTER, start, film_frames / FPS)
    if glimpse:
        add(SCORE, 500.0, glimpse / FPS, gain=7.4)
    add(INTRO, 0.0, logo / FPS)
    add(SCORE, 503.0, cta / FPS, gain=7.4)
    parts.append("".join(f"[a{i}]" for i in range(len(inputs))) + f"concat=n={len(inputs)}:v=0:a=1[aout]")
    return [x for group in inputs for x in group], ";".join(parts)


def build(key, stills=False):
    spec = SHORTS[key]
    emblem = mark()
    captions = cues()
    first, end = spec["frames"]
    glimpse, logo, cta = (48 if spec["glimpse"] else 0), 72, 72
    OUT.mkdir(exist_ok=True)

    def shot_of(f):
        return next(s for s in spec["shots"] if SHOTS[s][0] <= f < SHOTS[s][1])

    def caption_at(f):
        t = (f + 0.5) / FPS
        return next((c for a, b, c in captions if a <= t < b), "")

    if stills:
        for shot in spec["shots"]:
            f = (max(SHOTS[shot][0], first) + min(SHOTS[shot][1], end)) // 2
            frame = next(decode(MASTER, f, 1))
            compose(spec, shot, frame, caption_at(f), emblem).save(OUT / f"still-{key}-{shot}.png")
        return

    total = end - first + glimpse + logo + cta
    a_inputs, a_filter = audio_graph(spec, end - first, glimpse, logo, cta)
    out = OUT / spec["file"]
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", *a_inputs, "-filter_complex", a_filter, "-map", "0:v", "-map", "[aout]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
         "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE)
    written = 0

    def put(img):
        nonlocal written
        enc.stdin.write(img.tobytes())
        written += 1

    for f, frame in zip(range(first, end), decode(MASTER, first, end - first)):
        put(compose(spec, shot_of(f), frame, caption_at(f), emblem))
    if glimpse:
        g = glimpse_frame(emblem)
        for _ in range(glimpse):
            put(g)
    last = None
    for img in decode(INTRO, 0, logo, fps=FPS, size=(W, H)):
        last = img
        put(img)
    card = cta_frame(spec, last)
    for _ in range(cta):
        put(card)
    enc.stdin.close()
    if enc.wait() != 0 or written != total:
        raise SystemExit(f"{key}: encode failed or {written} of {total} frames written")
    record = {
        "schema": "earth-stops.short/1", "status": "maker's cut, not reviewed, not published",
        "file": f"release/media/{spec['file']}", "sha256": sha(out), "bytes": out.stat().st_size,
        "width": W, "height": H, "fps": FPS, "frames": total, "seconds": round(total / FPS, 3),
        "master": {"sha256": MASTER_SHA, "frames": [first, end - 1]},
        "parts": {"film": end - first, "glimpse": glimpse, "logo": logo, "like_and_follow": cta},
        "inputs": {str(p.relative_to(REPO)): sha(p) for p in (SRT, INTRO, SCORE, *([STILL] if glimpse else []))},
        "made_by": "release/make_shorts.py", "made_by_sha256": sha(Path(__file__)),
    }
    (OUT / spec["file"].replace(".mp4", ".json")).write_text(json.dumps(record, indent=1) + "\n")
    print(key, record["seconds"], "s", record["bytes"], "bytes", record["sha256"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=sorted(SHORTS))
    ap.add_argument("--stills", action="store_true")
    a = ap.parse_args()
    if sha(MASTER) != MASTER_SHA:
        raise SystemExit("the master is not private master V13")
    for key in ([a.only] if a.only else sorted(SHORTS)):
        build(key, stills=a.stills)


if __name__ == "__main__":
    main()
