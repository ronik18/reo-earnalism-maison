#!/usr/bin/env python3
"""V22, from master-v21b/shot30.py: the Moon and title stand from frame 0 (G09), and a note says the Moon is rendered, not
photographed (G05).  Nothing else changes.

Shot 30: a large textured Moon (LRO colour map and LOLA heights from NASA SVS 4720) with its day and temperatures.

The Sun direction turns slowly, so the shadow line crosses the near side: the long day is seen, not only named.
Words and figures are those of the shot it replaces.    shot30.py --out | --stills DIR FRAME...   (python -B)
"""
import math
import sys
from functools import lru_cache

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
import lib as L  # noqa: E402

FRAMES = 381
C, R = (500.0, 612.0), 324.0
MW, MH = 2048, 1024
X0, X1 = 975.0, 1820.0
NOTE_X = 1824.0                                                  # title-safe right edge


@lru_cache(maxsize=1)
def maps():
    col = Image.open(L.input_path("input-moon-colour-4k.tif")).convert("RGB").resize((MW, MH), Image.LANCZOS)
    col = (np.asarray(col, np.float32) / 255.0) ** 2.2
    hgt = Image.open(L.input_path("input-moon-height-4ppd.tif")).resize((MW, MH), Image.BILINEAR)
    h = np.asarray(hgt, np.float32) / 1737.4                      # radii
    lat = (0.5 - (np.arange(MH, dtype=np.float32) + 0.5) / MH) * math.pi
    se = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * 2 * math.pi / MW) / np.maximum(np.cos(lat), 0.15)[:, None]
    sn = np.zeros_like(h)
    sn[1:-1] = (h[:-2] - h[2:]) / (2 * math.pi / MH)
    return col, np.stack([se, sn], -1).astype(np.float32)


def centre(f):
    """The Moon opens in the middle of the frame and moves left as the day bar arrives."""
    return round(960.0 + (C[0] - 960.0) * L.ease((f - 102) / 36.0), 1)


@lru_cache(maxsize=2)
def body(cx):
    col, slope = maps()
    box, cov, nx, ny, nz = L.disc(cx, C[1], R)
    lat, lon = L.geo(nx, ny, nz, 0.0, 0.0)
    albedo = L.sample(col, lon, lat)
    sl = L.sample(slope, lon, lat)
    up = np.stack([nx, ny, nz], -1)
    east = np.stack([np.cos(lon), np.zeros_like(lon), -np.sin(lon)], -1)
    north = np.stack([-np.sin(lat) * np.sin(lon), np.cos(lat), -np.sin(lat) * np.cos(lon)], -1)
    n = up - 1.6 * (sl[..., :1] * east + sl[..., 1:] * north)        # relief shading, exaggerated 1.6 times
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return box, cov, up.astype(np.float32), n.astype(np.float32), albedo


def moon(canvas, f, alpha):
    box, cov, up, n, albedo = body(centre(f))
    phi = math.radians(-52 - 46 * f / (FRAMES - 1))               # lit from the left; the shadow line moves left
    s = np.array((math.sin(phi), 0.10, math.cos(phi)), np.float32)
    s /= np.linalg.norm(s)
    mu0 = np.clip(n @ s, 0, 1)
    mu = np.clip(up[..., 2], 0.08, 1)
    light = (0.55 * 2 * mu0 / (mu0 + mu) + 0.45 * mu0) * L.ss(-0.015, 0.09, up @ s)
    lin = albedo * (1.55 * light + 0.012)[..., None]
    rgb = 255.0 * np.clip(lin, 0, 1) ** (1 / 2.2)
    L.put(canvas, box, rgb, cov * alpha)


def draw(c, f, boxes):
    moon(c, f, 1.0)
    L.case_tag(c, "Case 3: no spin left")
    L.text(c, 113, 232, [L.one("A REAL EXAMPLE OF A LONG DAY", "SemiBold", 46, L.INK2)], 1.0,
           spacing=6.5, boxes=boxes, name="title")

    # G05: bottom right, clear of the Moon in both its places and of `almost no air`
    for y, words, name in ((960, "rendered from NASA lunar data,", "note1"), (1012, "not a photograph", "note2")):
        L.text(c, NOTE_X, y, [L.one(words, "Regular", 44, L.NOTE)], 1.0, "r", boxes=boxes, name=name)

    a = L.fade(f, 94, 12)
    cx = centre(f)
    L.stroke(c, [(cx, C[1] + R + 6), (cx, C[1] + R + 24)], L.INK2, 3, a)
    L.text(c, cx, 1012, [L.one("almost no air", "Medium", 58)], a, "c", boxes=boxes, name="air")

    # the day: one cell for each Earth day, filling in turn
    a = L.fade(f, 136, 10)
    if a > 0:
        n_days, gap, y = 29.5, 5.0, 494
        cw = (X1 - X0 - gap * 29) / n_days
        lit = L.ease((f - 136) / 80.0) * n_days
        x = X0
        for i in range(30):
            w = cw * (0.5 if i == 29 else 1.0)
            L.stroke(c, [(x, y), (x + w, y)], (44, 62, 84), 34, a)
            k = min(max(lit - i, 0.0), 1.0 if i < 29 else 0.5) * cw
            if k > 0.5:
                L.stroke(c, [(x, y), (x + k, y)], L.CYAN, 34, a)
            x += cw + gap
    L.text(c, X0, 446, [L.one("about ", "Medium", 62), L.one("29.5", "Bold", 156, L.INK, True),
                        L.one(" Earth days", "Medium", 62)], L.fade(f, 163, 10), boxes=boxes, name="day")

    # the temperatures at the Moon's equator
    a = L.fade(f, 241, 12)
    L.text(c, X0, 660, [L.one("at the Moon's equator", "Medium", 58)], a, boxes=boxes, name="equator")
    if a > 0:
        y = 718
        L.stroke(c, [(X0, y), (X0 + (X1 - X0) * L.ease((f - 241) / 22.0), y)], (214, 220, 230), 12, a)
        for x, at in ((X0, 264), (X1, 312)):
            L.stroke(c, [(x, y - 30), (x, y + 30)], L.INK if x == X0 else L.AMBER, 10, L.fade(f, at, 8))
    L.text(c, X0 - 4, 862, [L.one("−178 °C", "Bold", 112, L.INK, True)], L.fade(f, 264, 10),
           boxes=boxes, name="min")
    L.text(c, X1 + 4, 862, [L.one("+117 °C", "Bold", 112, L.AMBER, True)], L.fade(f, 312, 10),
           "r", boxes=boxes, name="max")


if __name__ == "__main__":
    sys.exit(L.run(30, FRAMES, draw, ["input-moon-colour-4k.tif", "input-moon-height-4ppd.tif"], sys.argv[1:]))
