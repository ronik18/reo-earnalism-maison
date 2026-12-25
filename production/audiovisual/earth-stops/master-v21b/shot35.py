#!/usr/bin/env python3
"""Shot 35: today's wind belts as moving streamlines over a real, lit, turning globe.  A schematic.

Belts: the same nine evenly spaced, unlabelled bands as the shot it replaces (edges at sin(latitude) = +-1/9, 1/3, 5/9,
7/9), five of them filled with fine streamlines.  The streamlines are carried round by the globe and swell and fade in
place: no arrowhead and no drift of their own, so no wind direction is claimed.  After the last line they dim; no second
pattern is drawn.    shot35.py --out | --stills DIR FRAME...   (python -B)
"""
import math
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
import lib as L  # noqa: E402

FRAMES = 208
C, R = (548.0, 648.0), 345.0
LAT0 = math.radians(19)
BELTS = ((-1.0, -7 / 9), (-5 / 9, -1 / 3), (-1 / 9, 1 / 9), (1 / 3, 5 / 9), (7 / 9, 1.0))
TW, TH = 2048, 1024
NLAYER = 3


@lru_cache(maxsize=1)
def earth():
    a = Image.open(L.input_path("input-earth-day-3840.png")).convert("RGB").resize((TW, TH), Image.LANCZOS)
    a = np.asarray(a, np.float32)
    lum = (a * np.array((0.2126, 0.7152, 0.0722), np.float32)).sum(-1, keepdims=True)
    a = lum + (a - lum) * 0.85
    sea = L.ss(2.0, 14.0, a[..., 2:3] - a[..., :1]) * (1 - L.ss(50.0, 90.0, lum))
    a = a * 1.22 + sea * np.array((6, 26, 58), np.float32)
    return np.where(a > 165.0, 165.0 + (a - 165.0) * 0.35, a).astype(np.float32)


@lru_cache(maxsize=1)
def belts():
    s = np.sin((0.5 - (np.arange(TH, dtype=np.float32) + 0.5) / TH) * math.pi)
    t = np.zeros(TH, np.float32)
    for lo, hi in BELTS:
        t = np.maximum(t, L.ss(lo - 0.016, lo + 0.016, s) * (1 - L.ss(hi - 0.016, hi + 0.016, s)))
    t[s > 0.97] = 1.0
    t[s < -0.97] = 1.0
    return np.repeat(t[:, None], TW, 1).astype(np.float32)


@lru_cache(maxsize=1)
def lines():
    """NLAYER layers of short tapered streamlines inside the belts, drawn once."""
    rng = np.random.default_rng(35)
    out = []
    k = 2
    for _ in range(NLAYER):
        im = Image.new("L", (TW * k, TH * k), 0)
        d = ImageDraw.Draw(im)
        for lo, hi in BELTS:
            a, b = math.asin(max(lo, -0.992)), math.asin(min(hi, 0.992))
            pad = (b - a) * 0.09
            count = 46
            for i in range(count):
                lat = a + pad + (b - a - 2 * pad) * ((i * 0.618034) % 1.0)
                lon = 360.0 * (i + rng.uniform(0, 0.8)) / count * 7 % 360.0
                span = rng.uniform(16, 38) / max(math.cos(lat), 0.45)
                amp, ph = math.radians(rng.uniform(0.3, 1.1)), rng.uniform(0, 6.3)
                peak = rng.uniform(150, 255)
                width = rng.uniform(2.2, 4.2) * k / max(math.cos(lat), 0.4) ** 0.3
                n = 26
                pts = []
                for j in range(n + 1):
                    lo_deg = lon + span * j / n
                    la = lat + amp * math.sin(math.radians(lo_deg) * 7 + ph)
                    pts.append((lo_deg, la))
                for j in range(n):
                    v = int(peak * math.sin(math.pi * (j + 0.5) / n) ** 0.8)
                    for wrap in (-360.0, 0.0):
                        seg = [((p[0] + wrap) / 360.0 * TW * k, (0.5 - p[1] / math.pi) * TH * k) for p in pts[j:j + 2]]
                        d.line(seg, fill=v, width=max(1, int(round(width))))
        im = im.resize((TW, TH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
        out.append(np.asarray(im, np.float32) / 255.0)
    return np.stack(out, -1)


def globe(c, f):
    box, cov, nx, ny, nz = L.disc(C[0], C[1], R)
    lat, lon = L.geo(nx, ny, nz, 0.0, LAT0)
    lon = lon + math.radians(-8 - 30.0 * f / (FRAMES - 1))            # the surface moves eastward
    base = L.sample(earth(), lon, lat)
    band = L.sample(belts(), lon, lat)
    w = np.array([(0.5 + 0.5 * math.cos(2 * math.pi * (f / 60.0 - i / NLAYER))) for i in range(NLAYER)], np.float32)
    w = 0.12 + 0.88 * w
    fl = np.clip((L.sample(lines(), lon, lat) * w).sum(-1) * 0.95, 0, 1)
    dim = 1.0 - 0.62 * L.ease((f - 126) / 20.0)
    show = (0.35 + 0.65 * L.ease(f / 24.0)) * dim
    s = np.array((-0.55, 0.40, 0.73), np.float32)
    s /= np.linalg.norm(s)
    ndl = nx * s[0] + ny * s[1] + nz * s[2]
    light = 0.10 + 0.90 * np.clip(ndl, 0, 1) ** 0.8
    rgb = base * (0.92 * light)[..., None]
    belt = np.array((150, 196, 236), np.float32) * (0.35 + 0.65 * light)[..., None]
    a = (0.36 * band * show)[..., None]
    rgb = rgb * (1 - a) + belt * a
    a = (fl * show * (0.45 + 0.55 * light))[..., None]
    rgb = rgb * (1 - a) + np.array((244, 250, 255), np.float32) * a
    rim = ((1 - nz) ** 2.4)[..., None]
    rgb = rgb + np.array((60, 130, 230), np.float32) * rim * (0.15 + 0.85 * L.ss(-0.3, 0.7, ndl))[..., None]
    L.put(c, box, np.clip(rgb, 0, 255), cov * L.fade(f, 0, 8))


def draw(c, f, boxes):
    globe(c, f)
    L.case_tag(c, "Today")
    L.text(c, 113, 232, [L.one("TODAY'S WIND BELTS", "SemiBold", 46, L.INK2)], L.fade(f, 5, 14), spacing=6.5,
           boxes=boxes, name="heading")
    L.text(c, 1030, 500, [L.one("schematic", "Regular", 48, L.NOTE)], L.fade(f, 33, 12), boxes=boxes, name="schematic")

    a = L.fade(f, 94, 6)
    if a > 0:
        pole = C[1] - R * math.cos(LAT0)
        L.stroke(c, [(C[0], pole), (C[0], pole - 62)], L.INK2, 4, a)
        cy, rx, ry = pole - 40, 150.0, 32.0
        sweep = L.ease((f - 94) / 26.0)
        th = [math.radians(178 - 156 * sweep * i / 40) for i in range(41)]
        pts = [(C[0] + rx * math.cos(t), cy + ry * math.sin(t)) for t in th]
        if sweep > 0:
            L.stroke(c, pts, L.CYAN, 9, a, head=30 * float(L.ss(0.35, 0.75, sweep)))
        b = L.fade(f, 100, 10)
        L.stroke(c, [(C[0] + rx + 24, cy + 6), (1000, 338)], L.INK2, 3, b)
        L.text(c, 1030, 360, [L.one("the planet's turning", "Medium", 68)], b, boxes=boxes, name="turning")

    a = L.fade(f, 155, 12)
    L.text(c, 1030, 718, [L.one("change the rotation", "Medium", 64, L.AMBER)], a, boxes=boxes, name="line1")
    L.text(c, 1030, 808, [L.one("and the pattern changes", "Medium", 64, L.AMBER)], a, boxes=boxes, name="line2")


if __name__ == "__main__":
    sys.exit(L.run(35, FRAMES, draw, ["input-earth-day-3840.png"], sys.argv[1:]))
