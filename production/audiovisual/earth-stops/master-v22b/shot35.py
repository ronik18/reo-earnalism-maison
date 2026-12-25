#!/usr/bin/env python3
"""V22 shot 35 (G03): today's wind belts as a diagram layer on the film's own Earth light.  A schematic.

The globe is featureless (contract es08: no land, sea or other geography): one ocean tone, lit by the film's Sun direction
with the soft terminator, blue atmosphere rim and halo of the film's diagram globes (vector lane `earth_v2` values).  On it
lie the same nine evenly spaced, unlabelled latitude bands as before (edges at sin(latitude) = +-1/9, 1/3, 5/9, 7/9), five
of them marked: a flat tint, thin edge lines and evenly spaced rounded dashes, so they read as marks drawn on a planet and
not as its clouds.  The dashes are carried round by the globe only: no arrowhead, no drift of their own.  After the last
line the marks dim; no second pattern is drawn.  Words and cue frames are those of v21b.    shot35.py --out | --stills DIR F...
"""
import math
import sys
from functools import lru_cache

import numpy as np

sys.dont_write_bytecode = True
import lib as L  # noqa: E402

FRAMES = 208
C, R = (548.0, 648.0), 345.0
LAT0 = math.radians(19)
BELTS = ((-1.0, -7 / 9), (-5 / 9, -1 / 3), (-1 / 9, 1 / 9), (1 / 3, 5 / 9), (7 / 9, 1.0))
LIGHT = np.array((-0.70, 0.30, 0.65), np.float32)          # the diagram globes' LIGHT_SIDE
LIGHT = LIGHT / np.linalg.norm(LIGHT)
OCEAN = (30, 68, 116)                                      # one tone everywhere
ATMOSPHERE = (0x5E, 0x9B, 0xE8)
HALO = 22.0
MARK = np.array((140, 214, 255), np.float32)


def linear(rgb):
    return (np.array(rgb, np.float32) / 255.0) ** 2.2


@lru_cache(maxsize=1)
def sphere():
    """Fixed for the shot: the lit featureless globe with its rim, and the halo outside it (orthographic, the pole tipped)."""
    box, cov, nx, ny, nz = L.disc(C[0], C[1], R)
    lat, lon = L.geo(nx, ny, nz, 0.0, LAT0)
    ndl = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
    soft = L.ss(-0.15, 0.15, ndl)
    lit = np.clip(ndl + 0.3 * 0.18, 0, 1) ** 1.5
    col = linear(OCEAN) * (0.03 + 1.15 * lit * soft)[..., None]
    rim = (1 - nz) ** 3 * np.clip(ndl * 0.8 + 0.1, 0, 1)
    col = col + linear(ATMOSPHERE) * (rim * 1.1)[..., None]
    rgb = 255.0 * np.clip(col * 1.4, 0, 1) ** (1 / 2.2)
    # halo box
    x0, x1 = int(C[0] - R - 4 * HALO), int(C[0] + R + 4 * HALO)
    y0, y1 = int(C[1] - R - 4 * HALO), min(L.H, int(C[1] + R + 4 * HALO))
    y, x = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = (x + 0.5 - C[0]) / R, -(y + 0.5 - C[1]) / R
    r = np.hypot(dx, dy)
    side = np.clip((dx * LIGHT[0] + dy * LIGHT[1]) / np.maximum(r, 1e-6) * 0.8 + 0.12, 0, 1)
    halo = np.exp(-np.clip(r - 1, 0, None) * R / (HALO * 0.45)) * side * 0.6 * L.ss(0.995, 1.0, r)
    return box, cov, rgb.astype(np.float32), lat, lon, (0.42 + 0.58 * soft * np.clip(ndl * 1.4, 0, 1)), \
        (slice(y0, y1), slice(x0, x1)), halo.astype(np.float32)


def marks(lat, lon):
    """Alpha of the diagram layer at each visible point: (tint, edge lines, dashes).  Widths are in pixels on the globe."""
    tint = np.zeros_like(lat)
    edge = np.zeros_like(lat)
    dash = np.zeros_like(lat)
    s = np.sin(lat)
    for lo, hi in BELTS:
        a, b = math.asin(lo), math.asin(hi)
        inside = L.ss(lo - 0.006, lo + 0.006, s) * (1 - L.ss(hi - 0.006, hi + 0.006, s))
        if lo <= -1.0:
            inside = 1 - L.ss(hi - 0.006, hi + 0.006, s)
        if hi >= 1.0:
            inside = L.ss(lo - 0.006, lo + 0.006, s)
        tint = np.maximum(tint, inside)
        for e, v in ((lo, a), (hi, b)):
            if abs(e) < 0.99:
                edge = np.maximum(edge, np.clip(2.1 - np.abs(lat - v) * R, 0, 1))
        cap = lo <= -1.0 or hi >= 1.0
        rows = 1 if cap else 2
        for k in range(rows):
            centre = (a + b) / 2 if cap else a + (b - a) * (k + 1) / (rows + 1)
            if cap:
                centre = math.copysign(math.radians(64), (a + b) / 2)
            count = max(6, int(round(20 * math.cos(centre))))
            step = 2 * math.pi / count
            u = ((lon + (0.5 * step if k else 0.0)) % step) - step / 2          # longitude from the dash centre
            along = np.clip(np.abs(u) - step * 0.24, 0, None) * np.cos(lat) * R
            across = np.abs(lat - centre) * R
            dash = np.maximum(dash, np.clip(3.6 - np.hypot(along, across), 0, 1))
    return tint, edge, dash


def globe(c, f):
    box, cov, rgb, lat, lon, light, hbox, halo = sphere()
    L.put(c, hbox, np.array(ATMOSPHERE, np.float32), halo)
    lon = lon + math.radians(-8 - 30.0 * f / (FRAMES - 1))            # the surface moves eastward
    tint, edge, dash = marks(lat, lon)
    show = 1.0 - 0.55 * L.ease((f - 126) / 20.0)
    out = rgb.copy()
    for alpha in (tint * 0.20, edge * 0.55, dash * 0.95):
        a = (alpha * light * show)[..., None]
        out = out * (1 - a) + MARK * a
    grain = np.random.default_rng(3500).uniform(-0.8, 0.8, out.shape[:2]).astype(np.float32)[..., None]   # fixed, against banding
    L.put(c, box, np.clip(out + grain, 0, 255), cov)


def draw(c, f, boxes):
    globe(c, f)
    L.case_tag(c, "Today")
    L.text(c, 113, 232, [L.one("TODAY'S WIND BELTS", "SemiBold", 46, L.INK2)], 1.0, spacing=6.5,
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
    sys.exit(L.run(35, FRAMES, draw, [], sys.argv[1:]))
