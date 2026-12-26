#!/usr/bin/env python3
"""Three film thumbnails (1280x720) and two Short covers (1080x1920), from frames of private master V14. No network.

    python3 -I production/audiovisual/earth-stops/release/make_thumbnails.py

Writes release/media/thumb-*.jpg, cover-short-*.jpg, release/web/poster.jpg and thumbnails.json (frame numbers and hashes). Each shows only a
rendered or drawn picture that is in the film; no photograph, no agency mark, at most four words. A maker's draft.
"""
from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
TITLE = HERE.parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "skills/earnalism-audiovisual/software/scripts"))
import watermark  # noqa: E402

MASTER = TITLE / "master-v14/media/private-master-v14.mp4"
# Every image's words: the site's heading serif (owner, 24 December 2026).
SERIF = TITLE / "rights/fonts/cormorant-garamond-latin-wght-normal.woff2"
OUT = HERE / "media"
CREAM = (255, 247, 234)


def frame(n: int) -> Image.Image:
    png = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{n / 24:.6f}", "-i", str(MASTER), "-frames:v", "1",
                          "-f", "image2pipe", "-vcodec", "png", "-"], check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")


def globe(n: int, cx: int = 970, cy: int = 540, r: int = 524) -> Image.Image:
    """The globe of frame n alone, on black: side notes and tags fall outside the circle."""
    f = frame(n)
    mask = Image.new("L", (3840, 2160), 0)
    ImageDraw.Draw(mask).ellipse((2 * (cx - r), 2 * (cy - r), 2 * (cx + r), 2 * (cy + r)), fill=255)
    cut = Image.composite(f, Image.new("RGB", f.size, (0, 0, 0)), mask.resize(f.size, Image.LANCZOS))
    return cut.crop((cx - r, cy - r, cx + r, cy + r))


def serif_words(canvas: Image.Image, lines, x, baselines, size, track, centred=False):
    """Capitals in the serif at weight 600, tracked letter by letter, each line on its baseline; x is the left
    edge, or the middle of each line when centred."""
    d = ImageDraw.Draw(canvas)
    f = ImageFont.truetype(str(SERIF), size)
    f.set_variation_by_axes([600])
    for line, baseline in zip(lines, baselines):
        at = x - (sum(d.textlength(ch, font=f) + track for ch in line) - track) / 2 if centred else x
        for ch in line:
            d.text((at, baseline), ch, font=f, fill=CREAM, anchor="ls", stroke_width=2, stroke_fill=(0, 0, 0))
            at += d.textlength(ch, font=f) + track


def emblem(canvas: Image.Image):
    lw, lh, x, y, _ = watermark.layout(*canvas.size)
    mark = watermark.emblem(watermark.LOCKUP, (lw, lh))
    canvas.paste(mark, (x, y), mark)


def thumb_stopped():
    c = Image.new("RGB", (1280, 720), (0, 0, 0))
    c.paste(globe(12504).resize((760, 760), Image.LANCZOS), (590, 60))
    serif_words(c, ["IF EARTH", "STOPPED?"], 68, (325, 470), 140, 6)
    emblem(c)
    return c, 12504


def thumb_no_spin():
    """The drawn no-turning diagram. Never the orbital photograph of shot 24: a real picture of today's Earth must not
    stand for the stopped one (owner amendments, sections I and N)."""
    part = frame(4730).crop((800, 170, 1760, 960)).resize((875, 720), Image.LANCZOS)
    c = Image.new("RGB", (1280, 720), part.getpixel((2, 2)))
    fade = Image.new("L", part.size, 255)
    fd = ImageDraw.Draw(fade)
    for i in range(60):
        fd.line((i, 0, i, part.height), fill=round(255 * i / 60))
    c.paste(part, (405, 0), fade)
    serif_words(c, ["NO SPIN", "LEFT?"], 60, (330, 465), 124, 6)
    emblem(c)
    return c, 4730


def thumb_three():
    band = frame(720).crop((150, 185, 1765, 735))
    band = band.resize((1280, round(550 * 1280 / 1615)), Image.LANCZOS)
    c = Image.new("RGB", (1280, 720), (0, 0, 0))
    c.paste(band, (0, 250))
    serif_words(c, ["THREE WAYS", "TO STOP"], 68, (125, 228), 112, 5)
    emblem(c)
    return c, 720


def cover_sun():
    part = frame(4730).crop((800, 170, 1760, 960)).resize((1080, round(790 * 1080 / 960)), Image.LANCZOS)
    c = Image.new("RGB", (1080, 1920), part.getpixel((2, 2)))
    fade = Image.new("L", part.size, 255)
    fd = ImageDraw.Draw(fade)
    for i in range(40):
        fd.line((0, i, part.width, i), fill=round(255 * i / 40))
        fd.line((0, part.height - 1 - i, part.width, part.height - 1 - i), fill=round(255 * i / 40))
    c.paste(part, (0, 700), fade)
    serif_words(c, ["WHERE'S", "THE SUN?"], 540, (440, 620), 165, 7, centred=True)
    emblem(c)
    return c, 4730


def cover_slowing():
    c = Image.new("RGB", (1080, 1920), (0, 0, 0))
    c.paste(globe(12504).resize((1000, 1000), Image.LANCZOS), (40, 700))
    serif_words(c, ["IS EARTH'S SPIN", "SLOWING DOWN?"], 540, (440, 590), 112, 5, centred=True)
    emblem(c)
    return c, 12504


def poster():
    """The site poster: thumbnail 1's picture and words at 1920x1080."""
    c = Image.new("RGB", (1920, 1080), (0, 0, 0))
    c.paste(globe(12504).resize((1048, 1048), Image.LANCZOS), (860, 16))
    serif_words(c, ["IF EARTH", "STOPPED?"], 100, (480, 680), 190, 8)
    emblem(c)
    return c, 12504


def main():
    global MASTER, OUT
    import argparse
    ap = argparse.ArgumentParser(description="Thumbnails, covers and poster from a master's frames.")
    ap.add_argument("--master", type=Path, default=MASTER, help="the master whose frames are used (default V14)")
    ap.add_argument("--out", type=Path, default=OUT, help="output folder; the poster goes to its sibling web/")
    args = ap.parse_args()
    MASTER, OUT = args.master.resolve(), args.out.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT.parent / "web").mkdir(exist_ok=True)
    made = []
    for name, build in (("thumb-1-if-earth-stopped", thumb_stopped), ("thumb-2-no-spin-left", thumb_no_spin),
                        ("thumb-3-three-ways", thumb_three), ("cover-short-1", cover_sun),
                        ("cover-short-2", cover_slowing), ("../web/poster", poster)):
        img, n = build()
        path = OUT / f"{name}.jpg"
        img.save(path, quality=92)
        real = path.resolve()
        made.append({"file": f"release/{real.relative_to(HERE).as_posix()}" if real.is_relative_to(HERE) else real.name, "size": list(img.size), "master_frame": n,
                     "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    (OUT / "thumbnails.json").write_text(json.dumps(
        {"schema": "earth-stops.thumbnails/1", "status": "maker's drafts, not reviewed",
         "master_sha256": hashlib.sha256(MASTER.read_bytes()).hexdigest(), "images": made}, indent=1) + "\n")
    for m in made:
        print(m["file"], m["sha256"])


if __name__ == "__main__":
    main()
