#!/usr/bin/env python3
"""Collage background for the title and credits cards of a film (never a plain dark card).

Owner rule, 10 Dec 2026: a film does not open or close on a plain black or dark card. The title and the
credits sit over a slowly moving collage of the film's own stills: the important characters on one row, the
important places on the other, the rows drifting in opposite directions, dimmed under a soft dark panel so
the text reads. Nothing is generated: the tiles are the film's approved stills.

    python3 bookend_collage.py --stills film/film-01/stills --out title-collage.mp4 \
        --row1 f01s008-5,f01s022-3,f01s011-19,f01s023-3 --row2 f01s001-3,f01s015-3,f01s002-3,f01s017-4 \
        --title "ঠাকুর্দ্দা" --author "রবীন্দ্রনাথ ঠাকুর" --seconds 4.0 --direction L [--audio film.mp4 --audio-ss 0]

--direction L: row 1 drifts left, row 2 right; R: the opposite. Use L for the title and R for the credits so the
two cards do not repeat. Credits take only --title (the author line) and leave --author empty.
Output: 1920x1080, 24 fps, h264 High yuv420p, aac 48 kHz stereo, the same settings as the other bookend
segments so the segments join with a stream copy (ffmpeg concat demuxer).
Bengali text is shaped with Pillow's raqm layout (a plain ffmpeg drawtext breaks vowel signs).
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FONT = os.environ.get("EAV_BN_FONT", "")  # a .ttf/.otf; Pillow cannot read the .woff2 Maison fonts
FALLBACK = "/usr/share/fonts/truetype/freefont/FreeSerif.ttf"
GOLD, CREAM = (230, 194, 122, 255), (255, 247, 234, 255)


def _font(size):
    for f in (FONT, FALLBACK):
        if f and Path(f).exists():
            return ImageFont.truetype(f, size)
    raise SystemExit("no Bengali-capable font found")


def strip(stills: Path, names, out: Path, tw=960, th=540, gap=10):
    im = Image.new("RGB", (len(names) * (tw + gap), th), (247, 238, 220))
    for i, n in enumerate(names):
        t = Image.open(stills / f"{n}.png").convert("RGB").resize((tw, th), Image.LANCZOS)
        im.paste(t, (i * (tw + gap), 0))
    im.save(out)


def overlay(out: Path, title: str, author: str, line3: str = ""):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x in range(W):  # soft dark panel, fading at both sides
        edge = min(x, W - 1 - x) / (W * 0.18)
        a = int(184 * min(1.0, edge))
        d.line([(x, 300), (x, 780)], fill=(28, 10, 12, a))
    big, small = _font(int(os.environ.get("EAV_TITLE_SIZE", 170 if author else 104))), _font(58)

    def centred(text, y, font, fill):
        w = d.textlength(text, font=font, language="bn")
        for dx, dy in ((0, 3), (0, 5)):  # shadow
            d.text(((W - w) / 2 + dx, y + dy), text, font=font, fill=(0, 0, 0, 150), language="bn")
        d.text(((W - w) / 2, y), text, font=font, fill=fill, language="bn")

    centred(title, 380 if author else 420, big, CREAM)
    d.rectangle([760, 575 if author else 600, 1160, 578 if author else 603], fill=GOLD)
    if author:
        centred(author, 610, small, GOLD)
    if line3:
        centred(line3, 700, _font(46), CREAM)
    im.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--row1", required=True, help="comma list of still names, characters")
    ap.add_argument("--row2", required=True, help="comma list of still names, places")
    ap.add_argument("--title", required=True)
    ap.add_argument("--author", default="")
    ap.add_argument("--line3", default="", help="optional third line (cream, below the author line)")
    ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--direction", choices=("L", "R"), default="L")
    ap.add_argument("--speed", type=float, default=60.0, help="pixels per second")
    ap.add_argument("--audio", help="film whose audio under this card is kept (the score of those seconds)")
    ap.add_argument("--audio-ss", type=float, default=0.0)
    a = ap.parse_args()
    out = Path(a.out).resolve()
    work = out.parent / (out.stem + "-work")
    work.mkdir(exist_ok=True)
    stills = Path(a.stills)
    strip(stills, a.row1.split(","), work / "row1.png")
    strip(stills, a.row2.split(","), work / "row2.png")
    overlay(work / "text.png", a.title, a.author, a.line3)
    v, d = a.speed, a.seconds
    x1, x2 = ("t*%s" % v, "in_w-1920-t*%s" % v) if a.direction == "L" else ("in_w-1920-t*%s" % v, "t*%s" % v)
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for n in ("row1", "row2", "text"):
        cmd += ["-loop", "1", "-framerate", "24", "-t", str(d), "-i", str(work / f"{n}.png")]
    if a.audio:
        cmd += ["-ss", str(a.audio_ss), "-t", str(d), "-i", a.audio]
    else:
        cmd += ["-f", "lavfi", "-t", str(d), "-i", "anullsrc=r=48000:cl=stereo"]
    fc = (f"[0]crop=1920:540:x='{x1}':y=0[a];[1]crop=1920:540:x='{x2}':y=0[b];"
          "[a][b]vstack,eq=brightness=-0.16:saturation=0.92,vignette=PI/5,format=yuv420p[bg];"
          "[2]format=rgba,fade=in:st=0.3:d=0.7:alpha=1[tx];[bg][tx]overlay=0:0:format=auto,format=yuv420p[v]")
    cmd += ["-filter_complex", fc, "-map", "[v]", "-map", "3:a", "-t", str(d), "-c:v", "libx264", "-crf", "18",
            "-preset", "medium", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "24", "-c:a", "aac",
            "-b:a", "192k", "-ar", "48000", "-ac", "2", str(out)]
    subprocess.run(cmd, check=True)
    print(out, f"{d}s")


if __name__ == "__main__":
    sys.exit(main())
