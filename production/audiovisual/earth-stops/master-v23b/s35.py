#!/usr/bin/env python3
"""V23 (maker b), shot 35 (V22-01, V22-02): the featureless wind-belt globe in the film's own globe craft.

The words, cue frames, globe place and radius, the nine unlabelled bands, the turn of the surface and the fade-up are
those of master-v22b/s35.py --plain.  Changed: the globe is shaded as the film's lane globes are (look.py: soft
terminator, night fill, blue air toward the limb, soft shoulder, thin rim line and halo) with one muted ocean tone and no
land, sea or cloud; the bands are fainter, muted marks on that surface; `schematic` stands from the first frame.

    s35.py --stills DIR FRAME... | --out DIR | --check       (python -B)
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V22 = HERE.parent / "master-v22b"
sys.path.insert(0, str(V22))
import lib as L          # noqa: E402
import look as LK        # noqa: E402
import run2              # noqa: E402
import shot35 as S       # noqa: E402

SUN = LK.unit((-0.74, 0.30, 0.60))           # the Sun from the left, so the day-night line shows on the right
NIGHT = 0.06
AMBER_AT, AMBER2_AT = 126, 162
TONE = np.array((0.0170, 0.0490, 0.1180), np.float32)          # one muted ocean tone, linear light, everywhere
MARK = np.array((0.62, 0.72, 0.84), np.float32)                # muted, pale: a mark on the surface, not a light


@lru_cache(maxsize=1)
def sphere():
    """Fixed for the shot: the geometry, light, air and rim of look.globe, without its maps."""
    R = float(S.R)
    pad = max(6.0, R * 0.035)
    n, nx, ny, r = LK.grid(R, pad, (0.0, 0.0))
    k = np.where(r > 0.9995, 0.9995 / np.maximum(r, 1e-6), 1.0)
    ux, uy = nx * k, ny * k
    nz = np.sqrt(np.clip(1 - ux * ux - uy * uy, 0, 1))
    lat, lon = LK.geo(ux, uy, nz, 0.0, S.LAT0)
    s = SUN
    ndl = ux * s[0] + uy * s[1] + nz * s[2]
    day = LK.smooth(-0.10, 0.30, ndl)
    light = np.clip(ndl * 0.86 + 0.14, 0, 1) ** 0.95
    lum = NIGHT + 1.40 * light * day
    air = ((1 - nz) ** 2.4 * np.clip(ndl * 0.9 + 0.25, 0, 1))[..., None]
    air = np.array([0.050, 0.130, 0.33], np.float32) * air
    line = np.exp(-((r - (1 - 1.6 / R)) * R / 1.5) ** 2) * np.where(r <= 1.0, 1.0, 0.0)
    side = 0.30 + 0.70 * np.clip((nx * s[0] + ny * s[1]) / np.maximum(r, 1e-6) * 0.7 + s[2] * 0.55 + 0.2, 0, 1)
    rimline = (line * side * 0.85)[..., None]
    edge = np.clip((1.0 - r) * R + 0.5, 0, 1)
    hw = max(2.0, R * 0.016)
    ha = np.where(r >= 1.0, np.exp(-np.clip(r - 1.0, 0, None) * R / hw), 0.0) * 0.42 * side
    a = np.clip(edge + ha * (1 - edge), 0, 1)
    toward_limb = 1.0 - 0.55 * (1 - nz) ** 2.4
    lat, lon = lat.astype(np.float32), lon.astype(np.float32)
    return (lat, lon, lum[..., None].astype(np.float32), air.astype(np.float32), rimline.astype(np.float32),
            edge.astype(np.float32), a.astype(np.float32),
            (np.clip(0.10 + 0.90 * light * day, 0, 1) * toward_limb).astype(np.float32))


def rgba(f):
    lat, lon, lum, air, rimline, edge, a, paint = sphere()
    lon = lon + math.radians(-8 - 30.0 * f / (S.FRAMES - 1))           # the surface moves eastward
    tint, lines, dash = S.marks(lat, lon)
    show = 1.0 - 0.40 * L.ease((f - AMBER_AT) / 20.0)                   # after the last line: dimmed, still visible
    base = np.broadcast_to(TONE, lat.shape + (3,))
    m = np.clip(tint * 0.09 + lines * 0.24 + dash * 0.50, 0, 1)
    m = (m * show)[..., None]
    col = base * (1 - m) + MARK * 0.42 * m
    lit = col * lum + air
    knee = 0.55
    lit = np.where(lit > knee, knee + (0.80 - knee) * (1 - np.exp(-(lit - knee) / (0.80 - knee))), lit)
    rgb = np.clip(lit, 0, 1) ** (1 / 2.2)
    # the marks keep a little of themselves on the dim side, so the bands read right round
    k = (m[..., 0] * paint * 0.10)[..., None]
    rgb = rgb * (1 - k) + MARK * k
    rgb = rgb * (1 - rimline) + LK.RIM * rimline
    glow = (a - edge)[..., None]                                       # the halo's share of a pixel on the edge
    out = (rgb * edge[..., None] + LK.RIM * 0.92 * glow) / np.maximum(a[..., None], 1e-6)
    return np.concatenate([out, a[..., None]], -1).astype(np.float32)


def globe(c, f):
    big = c / 255.0
    LK.put(big, rgba(f), S.C[0], S.C[1])
    grain = np.random.default_rng(3500).uniform(-0.8, 0.8, c.shape[:2]).astype(np.float32)[..., None]   # fixed, against banding
    lit = (big.max(-1, keepdims=True) > 0.03)
    c[...] = np.clip(big * 255.0 + grain * lit, 0, 255)


def draw(c, f, boxes):
    globe(c, f)
    k = 0.28 + 0.72 * L.ease(f / 8.0)                                      # P10: up from dim, never empty
    L.case_tag(c, "Today")
    L.text(c, 113, 232, [L.one("TODAY'S WIND BELTS", "SemiBold", 46, L.INK2)], 1.0, spacing=6.5, boxes=boxes, name="heading")
    L.text(c, 1030, 500, [L.one("schematic", "Regular", 48, L.NOTE)], 1.0, boxes=boxes, name="schematic")   # V22-02
    a = L.fade(f, 94, 6)
    if a > 0:
        pole = S.C[1] - S.R * math.cos(S.LAT0)
        L.stroke(c, [(S.C[0], pole), (S.C[0], pole - 62)], L.INK2, 4, a)
        cy, rx, ry = pole - 40, 150.0, 32.0
        sweep = L.ease((f - 94) / 26.0)
        th = [math.radians(178 - 156 * sweep * i / 40) for i in range(41)]
        pts = [(S.C[0] + rx * math.cos(t), cy + ry * math.sin(t)) for t in th]
        if sweep > 0:
            L.stroke(c, pts, L.CYAN, 9, a, head=30 * float(L.ss(0.35, 0.75, sweep)))
        b = L.fade(f, 100, 10)
        L.stroke(c, [(S.C[0] + rx + 24, cy + 6), (1000, 338)], L.INK2, 3, b)
        L.text(c, 1030, 360, [L.one("the planet's turning", "Medium", 68)], b, boxes=boxes, name="turning")
    a = L.fade(f, AMBER_AT, 10)
    L.text(c, 1030, 718, [L.one("change the rotation,", "Medium", 64, L.AMBER)], a, boxes=boxes, name="line1")
    L.text(c, 1030, 808, [L.one("pattern changes", "Medium", 64, L.AMBER)], L.fade(f, AMBER2_AT, 8), boxes=boxes,
           name="line2")
    if k < 1.0:
        c *= k


if __name__ == "__main__":
    sys.exit(run2.main(35, S.FRAMES, draw, sys.argv[1:], maps={},
                       extra_code=(V22 / "shot35.py", V22 / "look.py", V22 / "run2.py", V22 / "lib.py")))
