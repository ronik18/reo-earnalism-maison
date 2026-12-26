#!/usr/bin/env python3
"""Revision 3, shot 37 (review of b8f9d20d: N02; contract v11 scene es09).  Maker's build.

A large cut-away of the core becomes the main picture, over the rendered globe of the v17 clip: the liquid outer core moves
from the first frame, the electric currents are drawn in it only after that, and the field is named after the currents, each
at its words.  No field line is drawn.  The line the contract requires stays, word for word, but comes in as three phrases
with the three steps of the picture instead of standing as one typed paragraph.  Outside the drawn areas every decoded sample
goes to the encoder unchanged.

    rev_v18_labels_shot37.py                          build media/composite-master-v18/shot-37.mov
    rev_v18_labels_shot37.py --stills DIR FRAME ...   composed frames as PNG, nothing built
(run with python -B)
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import rev_v18_labels as R

CX, CY = 1046, 546                  # the globe of the v17 clip: centre and radius (px) as seen on its frames
GLOBE_R = 473
CUT_R = 320                         # the cut-away: under half of the disc stays covered (contract R-D4: (320/473)^2 = 0.46)
OUT_R, IN_R = 214, 76               # outer and inner core, drawn larger than true ("schematic, not to scale")
PARAGRAPH = (0, 190, 566, 520)      # the v17 typed paragraph (sky only)
THUMB = (1400, 380, 1920, 960)      # the v17 thumbnail inset and its labels: cleared where it is sky, outside the globe
TEAL = "#5FE3D0"
FPS = 24
CURRENTS, FIELD = 81, 164           # first frames: "electric" 3.38 s and "magnetic" 6.82 s after the shot's start
THOSE = 116                         # "and those currents", 4.82 s
PHRASES = (                         # (first frame, lines): the contract's line, in order
    (0, ("Liquid iron flowing", "in Earth's outer core")),
    (CURRENTS, ("drives electric", "currents,")),
    (THOSE, ("and those currents", "make most of our")),
    (FIELD, ("magnetic field",)),
)
assert " ".join(x for _, ls in PHRASES for x in ls) == ("Liquid iron flowing in Earth's outer core drives electric currents, "
                                                         "and those currents make most of our magnetic field")


def ramp(i, first, n=8):
    return float(np.clip((i - first + 1) / n, 0, 1))


def noise(shape, seed, cells):
    """Smooth noise that wraps left to right (the polar tables are read round the whole circle)."""
    rng = np.random.default_rng(seed)
    a = rng.random((cells, cells))
    a = np.concatenate([a[:, -3:], a, a[:, :3]], 1)
    h, w = shape
    big = Image.fromarray((a * 255).astype(np.uint8)).resize((round(w * (cells + 6) / cells), h), Image.BICUBIC)
    x = round(w * 3 / cells)
    return np.asarray(big.crop((x, 0, x + w, h)), np.float32) / 255.0


N = 2 * CUT_R + 60
C0 = N / 2.0
YY, XX = np.mgrid[0:N, 0:N].astype(np.float32) - C0 + 0.5
RAD = np.hypot(XX, YY)
ANG = np.arctan2(-YY, XX)
ROCK = 0.6 * noise((N, N), 11, 40) + 0.4 * noise((N, N), 12, 130)
POLAR = [0.65 * noise((256, 1024), 21 + k, 22) + 0.35 * noise((256, 1024), 31 + k, 80) for k in range(2)]


def edge(r):
    return np.clip(r - RAD + 0.5, 0, 1)[..., None]


def body(i):
    """RGBA of the cut-away itself (mantle, moving liquid outer core, inner core), N x N, floats."""
    t = i / FPS
    mantle = np.stack([0.36 + 0.34 * ROCK, 0.14 + 0.17 * ROCK, 0.08 + 0.07 * ROCK], -1)
    heat = np.clip(1 - (RAD - OUT_R) / (CUT_R - OUT_R), 0, 1)[..., None] ** 2
    mantle = mantle * (0.8 + 0.5 * heat)
    crust = np.stack([0.22 + 0.2 * ROCK, 0.19 + 0.16 * ROCK, 0.15 + 0.13 * ROCK], -1)
    col = crust
    col = col * (1 - edge(CUT_R - 9)) + mantle * edge(CUT_R - 9)
    # the liquid: two bands of noise carried round the axis in opposite senses, warped, so the motion shows in any frame pair
    u = (ANG / (2 * math.pi)) % 1.0
    v = np.clip((RAD - IN_R) / (OUT_R - IN_R), 0, 1)
    warp = 0.035 * np.sin(ANG * 6 + v * 7 + t * 2.4)
    a = POLAR[0][(v * 255).astype(int), (((u + warp + t * 0.055) % 1.0) * 1023).astype(int)]
    b = POLAR[1][(((v + warp) * 0.999).clip(0, 1) * 255).astype(int), (((u - t * 0.040) % 1.0) * 1023).astype(int)]
    q = np.clip((0.55 * a + 0.45 * b - 0.5) * 1.9 + 0.5, 0, 1)
    liquid = np.stack([0.78 + 0.22 * q, 0.30 + 0.46 * q, 0.04 + 0.20 * q], -1)
    col = col * (1 - edge(OUT_R)) + liquid * edge(OUT_R)
    inner = np.stack([0.90 + 0.08 * ROCK, 0.84 + 0.10 * ROCK, 0.66 + 0.14 * ROCK], -1)
    col = col * (1 - edge(IN_R)) + inner * edge(IN_R)
    for r, w in ((OUT_R, 3.5), (IN_R, 3.0), (CUT_R - 9, 2.5)):
        col = col * (1 - 0.75 * np.exp(-((RAD - r) / w) ** 2))[..., None]
    light = (1.0 + 0.16 * (-0.6 * XX - 0.8 * YY) / CUT_R - 0.22 * np.clip(RAD / CUT_R, 0, 1) ** 3)[..., None]
    col = np.clip(col * light, 0, 1)
    alpha = edge(CUT_R)[..., 0]
    shadow = np.clip((CUT_R + 26 - RAD) / 26, 0, 1) * 0.6                    # sets the cut-away apart from the globe
    out_a = alpha + shadow * (1 - alpha)
    rgb = col * (alpha / np.maximum(out_a, 1e-6))[..., None]
    return np.dstack([rgb, out_a])


def arrow(d, pts, colour, width, head, halo=(40, 12, 0, 210)):
    """A polyline with an arrow head at its end, with a dark edge."""
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    a = math.atan2(y1 - y0, x1 - x0)
    tip = (x1 + head * 0.7 * math.cos(a), y1 + head * 0.7 * math.sin(a))
    wing = [(x1 + head * 0.75 * math.cos(a + s), y1 + head * 0.75 * math.sin(a + s)) for s in (2.2, -2.2)]
    d.line(pts, fill=halo, width=width + 6, joint="curve")
    d.polygon([tip, *wing], fill=colour, outline=halo, width=3)
    d.line(pts, fill=colour, width=width, joint="curve")


def marks(i):
    """RGBA of the flow arrows (from frame 0) and the current ring (after them), N x N, drawn at twice the size."""
    t = i / FPS
    s = 2
    im = Image.new("RGBA", (N * s, N * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    mid = (OUT_R + IN_R) / 2.0
    loop = (OUT_R - IN_R) * 0.33
    for k in range(6):                                  # six convection rolls, neighbours turning opposite ways
        th = math.radians(60 * k + 30)
        cx, cy, sense = C0 + mid * math.cos(th), C0 - mid * math.sin(th), 1 if k % 2 == 0 else -1
        for half in (0.0, math.pi):
            a1 = sense * (t * 2.6) + half + k
            pts = [((cx + loop * math.cos(a1 - sense * 2.1 * (1 - j / 14))) * s,
                    (cy + loop * math.sin(a1 - sense * 2.1 * (1 - j / 14))) * s) for j in range(15)]
            arrow(d, pts, (255, 246, 214, 255), 7 * s, 20 * s)
    k_c = ramp(i, CURRENTS)
    if k_c > 0:
        ring = Image.new("RGBA", im.size, (0, 0, 0, 0))
        g = ImageDraw.Draw(ring)
        a_, b_ = (OUT_R - 46), 66
        def pt(th):
            return ((C0 + a_ * math.cos(th)) * s, (C0 + 4 + b_ * math.sin(th)) * s)
        pts = [pt(2 * math.pi * j / 160) for j in range(161)]
        g.line(pts, fill=(4, 30, 34, 235), width=26 * s, joint="curve")
        g.line(pts, fill=(95, 227, 208, 255), width=16 * s, joint="curve")
        for k in range(6):
            th = 2 * math.pi * k / 6 + t * 2.2
            arrow(g, [pt(th - 0.10), pt(th - 0.05), pt(th)], (232, 255, 251, 255), 5 * s, 24 * s, halo=(4, 30, 34, 235))
        ring.putalpha(ring.getchannel("A").point(lambda v: int(v * k_c)))
        im.alpha_composite(ring)
    return im.resize((N, N), Image.LANCZOS)


def over(planes, i):
    x0, y0 = int(CX - C0), int(CY - C0)
    im = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 0))
    core = Image.fromarray((body(i) * 255).astype(np.uint8), "RGBA")
    core.alpha_composite(marks(i))
    im.paste(core, (x0, y0))
    R.paint(planes, im)


def text(lines, fs, colour, weight="Regular"):
    return R.layer_text(lines, fs, colour, weight)


def leader(colour, a, b):
    im = Image.new("RGBA", (R.W * 2, R.H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pa, pb = (a[0] * 2, a[1] * 2), (b[0] * 2, b[1] * 2)
    d.line([pa, pb], fill=(4, 8, 14, 220), width=16)
    d.ellipse((pb[0] - 15, pb[1] - 15, pb[0] + 15, pb[1] + 15), fill=(4, 8, 14, 220))
    d.line([pa, pb], fill=colour, width=6)
    d.ellipse((pb[0] - 10, pb[1] - 10, pb[0] + 10, pb[1] + 10), fill=colour)
    return im.resize((R.W, R.H), Image.LANCZOS)


def build_layers():
    layers = []                                                     # (first frame, RGBA)
    y = 252
    for first, lines in PHRASES:
        rows = []
        for ln in lines:
            rows.append((ln, 100, y, "left"))
            y += 60
        layers.append((first, text(rows, 48, R.INK, "Medium")))
        y += 0 if first == THOSE else 10
    liquid = (CX + 180 * math.cos(math.radians(48)), CY - 180 * math.sin(math.radians(48)))
    for first, colour, at, to, rows in (
            (0, R.INK, (1548, 420), liquid, [("liquid iron", 1562, 434, "left")]),
            (CURRENTS, TEAL, (1548, 560), (CX + OUT_R - 50, CY + 4), [("electric", 1562, 574, "left"),
                                                                      ("currents", 1562, 632, "left")])):
        im = leader(colour, at, to)
        im.alpha_composite(text(rows, 50, colour, "SemiBold"))
        layers.append((first, im))
    im = text([("magnetic", 1562, 746, "left"), ("field", 1562, 804, "left")], 50, R.INK, "SemiBold")
    d = ImageDraw.Draw(im)
    d.line([(1644, 650), (1644, 680)], fill=R.INK, width=7)
    d.polygon([(1628, 676), (1660, 676), (1644, 698)], fill=R.INK)
    layers.append((FIELD, im))
    layers.append((0, text([("schematic,", 1546, 884, "left"), ("not to scale", 1546, 936, "left")], R.NOTE_FS, R.NOTE)))
    return layers


def main():
    src, src_sha = R.current_source(37)
    clip = R.Clip(src)
    layers = build_layers()

    yy, xx = np.mgrid[0:R.H, 0:R.W]
    sky = np.hypot(xx - CX, yy - CY) > GLOBE_R + 8
    x0, y0, x1, y1 = THUMB
    gone = np.zeros_like(sky)
    gone[y0:y1, x0:x1] = sky[y0:y1, x0:x1]

    def apply(planes, i):
        R.erase(planes, PARAGRAPH)
        planes[0][gone] = 64
        sx, sy = R.steps(planes)
        for plane in planes[1:]:
            plane[gone[::sy, ::sx]] = 512
        over(planes, i)
        for first, layer in layers:
            if i >= first:
                R.paint(planes, layer, ramp(i, first) if first else 1.0)

    args = sys.argv[1:]
    stills = (Path(args[1]), [int(x) for x in args[2:]]) if args[:1] == ["--stills"] else None
    R.write_clip(37, clip, src_sha, apply,
                 {"N02": "large core cut-away as the main picture; the contract's line as three phrases with the three steps",
                  "first_frames": {"flow": 0, "electric currents": CURRENTS, "magnetic field": FIELD}}, stills,
                 extra_driver=[__file__])


if __name__ == "__main__":
    main()
