#!/usr/bin/env python3
"""Version 9, lane B, shot 35. Words, globe place, radius, the nine bands (five marked), the turn of the surface and the
turn arrow are those of master-v23b/s35.py (not edited). Changed:

  W8-08  after the last line the bands dim clearly (to 55 per cent of the now stronger bands) and stay visible.
  W8-09  no streaks: the bands alone, so nothing reads as every belt blowing east.
  M9     the second line arrives at frame 132 (was 162).
  v8b    the globe is the film's own Earth (lane globe of master-v22b/look.py: day map and cleared cloud layer, the clouds
         turning with the ground with no drift of their own) under the bands, as contract es08 allows; the tag then reads
         `schematic, band positions are not real` on every frame.

es08 asks an independent reviewer whether a first-time viewer could take the bands as showing where today's winds blow
over particular places; a `yes` fails this globe. `--plain` builds the fallback for that case: the featureless globe of
v23b with the same changes, tagged `schematic`.

    s35.py [--plain] --stills DIR FRAME... | --out DIR | --check          (python -B)
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C                                                  # noqa: E402
V22 = HERE.parent / "master-v22b"
sys.path.insert(0, str(V22))
import importlib.util                                               # noqa: E402
_spec = importlib.util.spec_from_file_location("s35_v23b", HERE.parent / "master-v23b/s35.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)
L, LK, run2, S = B.L, B.LK, B.run2, B.S

PLAIN = "--plain" in sys.argv
AMBER_AT, AMBER2_AT = B.AMBER_AT, 132
DIM = 0.55
BAND = np.array((0.66, 0.84, 1.0), np.float32)


def show_at(f):
    return 1.0 - (1.0 - DIM) * L.ease((f - AMBER_AT) / 16.0)


# ------------------------------------------------------------------ the film's Earth under the bands
@lru_cache(maxsize=1)
def layer():
    """The bands' geometry on the same patch and view as look.globe: (tint, edge lines, visibility with the light)."""
    R = float(S.R)
    n, nx, ny, r = LK.grid(R, max(6.0, R * 0.035), (0.0, 0.0))
    k = np.where(r > 0.9995, 0.9995 / np.maximum(r, 1e-6), 1.0)
    ux, uy = nx * k, ny * k
    nz = np.sqrt(np.clip(1 - ux * ux - uy * uy, 0, 1))
    lat, lon = LK.geo(ux, uy, nz, 0.0, S.LAT0)
    tint, edge, _dash = S.marks(lat.astype(np.float32), lon.astype(np.float32))
    s = B.SUN
    ndl = ux * s[0] + uy * s[1] + nz * s[2]
    light = np.clip(ndl * 0.86 + 0.14, 0, 1) ** 0.95 * LK.smooth(-0.10, 0.30, ndl)
    disc = np.clip((1.0 - r) * R + 0.5, 0, 1)
    seen = (0.45 + 0.55 * light) * (1.0 - 0.45 * (1 - nz) ** 2.4) * disc
    return tint.astype(np.float32), edge.astype(np.float32), seen.astype(np.float32)


def earth(f):
    lon0 = math.radians(-8 - 30.0 * f / (S.FRAMES - 1))        # look.globe's lon0 falls: the ground moves eastward
    g = LK.globe(float(S.R), lon0, S.LAT0, sun=B.SUN, night=0.05, exposure=0.92)
    tint, edge, seen = layer()
    a = np.clip(tint * 0.38 + edge * 0.95, 0, 1) * seen * show_at(f)
    g = g.copy()
    g[..., :3] = g[..., :3] * (1 - a[..., None]) + BAND * a[..., None]
    return g


# ------------------------------------------------------------------ the fallback: the featureless globe of v23b
def plain(f):
    lat, lon, lum, air, rimline, edge_, a, paint = B.sphere()
    tint, lines, _dash = S.marks(lat, lon)
    show = show_at(f)
    base = np.broadcast_to(B.TONE, lat.shape + (3,))
    m = (np.clip(tint * 0.24 + lines * 0.70, 0, 1) * show)[..., None]
    col = base * (1 - m) + B.MARK * 0.42 * m
    lit = col * lum + air
    knee = 0.55
    lit = np.where(lit > knee, knee + (0.80 - knee) * (1 - np.exp(-(lit - knee) / (0.80 - knee))), lit)
    rgb = np.clip(lit, 0, 1) ** (1 / 2.2)
    k = (m[..., 0] * paint * 0.16)[..., None]
    rgb = rgb * (1 - k) + B.MARK * k
    rgb = rgb * (1 - rimline) + LK.RIM * rimline
    glow = (a - edge_)[..., None]
    out = (rgb * edge_[..., None] + LK.RIM * 0.92 * glow) / np.maximum(a[..., None], 1e-6)
    return np.concatenate([out, a[..., None]], -1).astype(np.float32)


def globe(c, f):
    big = c / 255.0
    LK.put(big, plain(f) if PLAIN else earth(f), S.C[0], S.C[1])
    grain = np.random.default_rng(3500).uniform(-0.8, 0.8, c.shape[:2]).astype(np.float32)[..., None]
    lit = (big.max(-1, keepdims=True) > 0.03)
    c[...] = np.clip(big * 255.0 + grain * lit, 0, 255)


def draw(c, f, boxes):
    globe(c, f)
    k = 0.28 + 0.72 * L.ease(f / 8.0)
    L.case_tag(c, "Today")
    L.text(c, 113, 232, [L.one("TODAY'S WIND BELTS", "SemiBold", 46, L.INK2)], 1.0, spacing=6.5, boxes=boxes, name="heading")
    tag = ((500, "schematic"),) if PLAIN else ((476, "schematic,"), (536, "band positions are not real"))
    for i, (y, words) in enumerate(tag):
        L.text(c, 1030, y, [L.one(words, "Regular", 48, L.NOTE)], 1.0, boxes=boxes, name=f"schematic{i}")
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
    L.text(c, 1030, 718, [L.one("change the rotation,", "Medium", 64, L.AMBER)], L.fade(f, AMBER_AT, 10), boxes=boxes,
           name="line1")
    L.text(c, 1030, 808, [L.one("pattern changes", "Medium", 64, L.AMBER)], L.fade(f, AMBER2_AT, 8), boxes=boxes,
           name="line2")
    if k < 1.0:
        c *= k


def main(argv):
    argv = [a for a in argv if a != "--plain"]
    out = None
    if argv[0] == "--out":
        out = Path(argv[1]).resolve()
    rc = run2.main(35, S.FRAMES, draw, argv, maps={} if PLAIN else LK.inputs(),
                   extra_code=(HERE.parent / "master-v23b/s35.py", V22 / "shot35.py", V22 / "look.py", V22 / "run2.py"))
    if out and not rc:
        C.stamp(out / "shot-35.manifest.json", __file__,
                ("fallback, featureless globe: " if PLAIN else "film's own Earth under the bands: ")
                + "W8-08 bands dim to 55 per cent of their stronger first state; W8-09 no streaks; M9 second line at frame 132")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
