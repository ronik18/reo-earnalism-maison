#!/usr/bin/env python3
"""Shot 41: Venus and Mercury as large drawn worlds over the two-column card.

Both are drawn by this code: no photograph, map or third-party image (the NASA maps of the first build did not clear for
commercial use, v6-rights-20261225.md).  Flat tones and an outline mark them as drawings, and the note says so.  Venus is
a pale, cloud-covered globe with faint bands; Mercury a plain grey globe with craters.  Each turns in its own direction,
Mercury 243/59 times as fast as Venus.    shot41.py --out | --stills DIR FRAME...   (python -B)
"""
import math
import sys
from functools import lru_cache

import numpy as np

sys.dont_write_bytecode = True
import lib as L  # noqa: E402

FRAMES = 295
R, CY = 236.0, 394.0
XV, XM = 500.0, 1420.0


TW, TH = 1536, 768


def angles():
    lon = (np.arange(TW, dtype=np.float32) + 0.5) / TW * 2 * math.pi - math.pi
    lat = (0.5 - (np.arange(TH, dtype=np.float32) + 0.5) / TH) * math.pi
    return np.meshgrid(lon, lat)


def mix(base, colour, weight):
    w = weight[..., None]
    return base * (1 - w) + np.array(colour, np.float32) * w


@lru_cache(maxsize=1)
def venus_map():
    """Three flat cloud tones in soft, wavy bands.  Whole-number frequencies in longitude, so the map wraps."""
    lon, lat = angles()
    warp = 0.55 * np.sin(2 * lon + 3 * lat + 1.0) + 0.30 * np.sin(3 * lon - 5 * lat + 4.0) + 0.14 * np.sin(7 * lon + 9 * lat)
    v = np.sin(8.0 * lat + 1.7 * warp * np.cos(lat)) + 0.45 * np.sin(15.0 * lat - 1.3 * warp + 2.0)
    m = np.zeros((TH, TW, 3), np.float32) + np.array((226, 207, 166), np.float32)
    m = mix(m, (238, 224, 191), L.ss(0.42, 0.62, v))
    m = mix(m, (210, 187, 143), L.ss(0.42, 0.62, -v))
    return m.astype(np.float32)


@lru_cache(maxsize=1)
def mercury_map():
    """Plain grey with drawn craters: a flat floor, a light rim and shade inside the sunward wall."""
    lon, lat = angles()
    m = np.zeros((TH, TW, 3), np.float32) + np.array((150, 147, 143), np.float32)
    patch = np.sin(2 * lon + 2.5 * lat) + np.sin(3 * lon - 4 * lat + 2.0) + 0.6 * np.sin(5 * lon + 6 * lat + 5.0)
    m = mix(m, (136, 133, 130), L.ss(0.7, 1.0, patch * np.cos(lat)))
    rng = np.random.default_rng(59)
    placed = []
    for radius, count in ((13.0, 6), (8.0, 16), (5.0, 45), (2.8, 60)):
        done = 0
        while done < count:
            z = rng.uniform(-0.96, 0.96)
            p0, l0 = math.asin(z), rng.uniform(-math.pi, math.pi)
            r = math.radians(radius * rng.uniform(0.8, 1.2))
            here = np.array((math.cos(p0) * math.sin(l0), math.sin(p0), math.cos(p0) * math.cos(l0)))
            if any(math.acos(float(np.clip(here @ q, -1, 1))) < 1.15 * (r + s) for q, s in placed):
                continue
            placed.append((here, r))
            done += 1
            dl = (lon - l0 + math.pi) % (2 * math.pi) - math.pi
            cos_d = np.sin(lat) * math.sin(p0) + np.cos(lat) * math.cos(p0) * np.cos(dl)
            d = np.arccos(np.clip(cos_d, -1, 1)) / r                     # 1 at the rim
            if d.min() > 1.4:
                continue
            east = dl * np.cos(lat) / r
            edge = 0.10
            floor = 1 - L.ss(1 - edge, 1 + edge, d)
            rim = L.ss(0.86, 0.98, d) * (1 - L.ss(1.10, 1.24, d))
            m = mix(m, (139, 136, 133), floor)
            off = np.sqrt(np.clip(d * d - east * east, 0, None) + (east - 0.34) ** 2)
            m = mix(m, (108, 105, 102), floor * L.ss(0.90, 1.04, off))     # one smooth crescent of shade on the west wall
            m = mix(m, (176, 172, 167), rim * 0.85)
    return m.astype(np.float32)


@lru_cache(maxsize=2)
def view(cx):
    box, cov, nx, ny, nz = L.disc(cx, CY, R)
    lat, lon = L.geo(nx, ny, nz, 0.0, 0.0)
    s = np.array((-0.66, 0.30, 0.69), np.float32)
    s /= np.linalg.norm(s)
    ndl = nx * s[0] + ny * s[1] + nz * s[2]
    shade = 0.20 + 0.80 * (0.72 * L.ss(-0.06, 0.16, ndl) + 0.28 * L.ss(0.42, 0.62, ndl))   # flat, stepped light
    return box, cov, shade[..., None], lat, lon


def globe(c, tex, cx, lon0, alpha):
    ring_box, outer = L.disc(cx, CY, R + 3.5)[:2]
    inner = np.zeros(c.shape[:2], np.float32)
    box, cov, shade, lat, lon = view(cx)
    inner[box] = cov
    L.put(c, ring_box, np.array((168, 178, 196), np.float32), np.clip(outer - inner[ring_box], 0, 1) * alpha)
    L.put(c, box, L.sample(tex, lon + lon0, lat) * shade, cov * alpha)


def draw(c, f, boxes):
    t = f / (FRAMES - 1)
    # Venus turns backwards (its surface moves left on screen), Mercury forwards, at the ratio of the two periods
    globe(c, venus_map(), XV, math.radians(148 + 8.0 * t), L.fade(f, 0, 8))
    # Mercury is faintly there from the start and comes up at its name
    m = L.fade(f, 0, 8) * (0.30 + 0.70 * L.fade(f, 145, 14))
    globe(c, mercury_map(), XM, math.radians(95 - 8.0 * 243 / 59 * t), m)
    L.case_tag(c, "Case 3: no spin left")
    L.stroke(c, [(960, 210), (960, 975)], (52, 62, 80), 2, 1.0)

    def line(cx, y, parts, at, name):
        L.text(c, cx, y, parts, L.fade(f, at, 10), "c", boxes=boxes, name=name)

    line(XV, 712, [L.one("Venus", "Bold", 82, L.INK, True)], 5, "venus")
    line(XV, 778, [L.one("turns once in", "Regular", 48, L.INK2)], 18, "turnsl")
    line(XV, 880, [L.one("243", "Bold", 118, L.INK, True), L.one(" Earth days", "Medium", 58)], 43, "d243")
    line(XV, 954, [L.one("no field of its own", "Medium", 58)], 104, "nofield")
    line(XM, 712, [L.one("Mercury", "Bold", 82, L.INK, True)], 145, "mercury")
    line(XM, 778, [L.one("turns once in", "Regular", 48, L.INK2)], 160, "turnsr")
    line(XM, 880, [L.one("59", "Bold", 118, L.INK, True), L.one(" Earth days", "Medium", 58)], 182, "d59")
    # one line so that both columns end on the same baseline
    L.text(c, XM, 954, [L.one("a field, ", "Medium", 58), L.one("weaker than ours", "Medium", 58)],
           L.fade(f, 225, 10), "c", boxes=boxes, name="afield")
    L.text(c, 960, 1025, [L.one("drawings  ·  sizes not to scale", "Regular", 44, L.NOTE)],
           L.fade(f, 5, 14), "c", boxes=boxes, name="note")


if __name__ == "__main__":
    sys.exit(L.run(41, FRAMES, draw, [], sys.argv[1:]))
