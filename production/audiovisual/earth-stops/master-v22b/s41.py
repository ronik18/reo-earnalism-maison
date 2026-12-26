#!/usr/bin/env python3
"""V22 second pass, shot 41 (P30, M1): the same drawn Venus and Mercury with stronger limb darkening and relief, and the
note larger (44 -> 52 px).  Words and cue frames are those of shot41.py; the ground is the black star field.

    s41.py --stills DIR FRAME... | --out DIR | --check       (python -B)
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib as L          # noqa: E402
import run2              # noqa: E402
import shot41 as S       # noqa: E402


@lru_cache(maxsize=1)
def venus_relief():
    """A height field of the cloud tops (from the same tone map), so the deck has shape under a low Sun."""
    m = S.venus_map().mean(-1) / 255.0
    k = np.ones(9, np.float32) / 9
    for axis in (0, 1):
        m = sum(np.roll(m, s, axis) for s in range(-4, 5)) / 9.0
    lon, lat, x, y, z = S.xyz()
    h = 0.010 * m + 0.0022 * S.fbm(x, y * 3.0, z, 9.0, 4, 141)
    se = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * 2 * math.pi / S.TW) / np.maximum(np.cos(lat), 0.15)
    sn = np.zeros_like(h)
    sn[1:-1] = (h[:-2] - h[2:]) / (2 * math.pi / S.TH)
    return np.stack([se, sn], -1).astype(np.float32)


def bumped(up, lat, lon, slope, strength):
    east = np.stack([np.cos(lon), np.zeros_like(lon), -np.sin(lon)], -1)
    north = np.stack([-np.sin(lat) * np.sin(lon), np.cos(lat), -np.sin(lat) * np.cos(lon)], -1)
    tilt = math.radians(8)
    rot = np.array(((1, 0, 0), (0, math.cos(tilt), -math.sin(tilt)), (0, math.sin(tilt), math.cos(tilt))), np.float32)
    n = up - strength * (slope[..., :1] * (east @ rot.T) + slope[..., 1:] * (north @ rot.T))
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def venus(c, turn, alpha):
    box, cov, up, lat, lon = S.view(S.XV)
    normal = bumped(up, lat, lon, L.sample(venus_relief(), lon + turn, lat), 2.2)
    ndl = normal @ S.LIGHT
    mu = np.clip(up[..., 2], 0, 1)
    light = np.clip((ndl + 0.12) / 1.12, 0, 1) ** 1.45 * (0.22 + 0.78 * mu ** 0.75)        # a darker limb
    albedo = (L.sample(S.venus_map(), lon + turn, lat) / 255.0) ** 2.45                    # a little more tone contrast
    lin = albedo * (1.75 * light + 0.003)[..., None]
    rim = (1 - mu) ** 3.0 * np.clip(up @ S.LIGHT * 0.9 + 0.1, 0, 1)
    lin = lin + np.array((0.34, 0.26, 0.13), np.float32) * rim[..., None]
    n = 40
    x0, x1, y0, y1 = int(S.XV - S.R - n), int(S.XV + S.R + n), int(S.CY - S.R - n), int(S.CY + S.R + n)
    y, x = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = (x + 0.5 - S.XV) / S.R, -(y + 0.5 - S.CY) / S.R
    r = np.hypot(dx, dy)
    side = np.clip((dx * S.LIGHT[0] + dy * S.LIGHT[1]) / np.maximum(r, 1e-6) * 0.8 + 0.15, 0, 1)
    halo = np.exp(-np.clip(r - 1, 0, None) * S.R / 9.0) * side * 0.45 * L.ss(0.995, 1.0, r)
    L.put(c, (slice(y0, y1), slice(x0, x1)), np.array((226, 196, 140), np.float32), halo.astype(np.float32) * alpha)
    S.put_linear(c, box, lin, cov * alpha)


def mercury(c, turn, alpha):
    box, cov, up, lat, lon = S.view(S.XM)
    colour, slope = S.mercury_maps()
    albedo = (L.sample(colour, lon + turn, lat) / 255.0) ** 2.35
    normal = bumped(up, lat, lon, L.sample(slope, lon + turn, lat), 2.6)                   # deeper crater relief
    mu0 = np.clip(normal @ S.LIGHT, 0, 1)
    mu = np.clip(up[..., 2], 0.08, 1)
    light = (0.40 * 2 * mu0 / (mu0 + mu) + 0.60 * mu0) * L.ss(-0.015, 0.09, up @ S.LIGHT) * (0.45 + 0.55 * mu ** 0.5)
    S.put_linear(c, box, albedo * (2.25 * light + 0.008)[..., None], cov * alpha)


def draw(c, f, boxes):
    t = f / (S.FRAMES - 1)
    venus(c, math.radians(8.0 * t), 1.0)
    mercury(c, math.radians(-8.0 * 243 / 59 * t), 0.55 + 0.45 * L.fade(f, 145, 14))
    L.case_tag(c, "Case 3: no spin left")
    L.stroke(c, [(960, 210), (960, 940)], (52, 62, 80), 2, 1.0)

    def line(cx, y, parts, at, name):
        L.text(c, cx, y, parts, L.fade(f, at, 10), "c", boxes=boxes, name=name)

    XV, XM = S.XV, S.XM
    line(XV, 710, [L.one("Venus", "Bold", 82, L.INK, True)], 5, "venus")
    line(XV, 770, [L.one("turns once in", "Regular", 48, L.INK2)], 18, "turnsl")
    line(XV, 877, [L.one("243", "Bold", 118, L.INK, True), L.one(" Earth days", "Medium", 58)], 43, "d243")
    line(XV, 950, [L.one("no field of its own", "Medium", 58)], 104, "nofield")
    line(XM, 710, [L.one("Mercury", "Bold", 82, L.INK, True)], 145, "mercury")
    line(XM, 770, [L.one("turns once in", "Regular", 48, L.INK2)], 160, "turnsr")
    line(XM, 877, [L.one("59", "Bold", 118, L.INK, True), L.one(" Earth days", "Medium", 58)], 182, "d59")
    L.text(c, XM, 950, [L.one("a field, ", "Medium", 58), L.one("weaker than ours", "Medium", 58)],
           L.fade(f, 225, 10), "c", boxes=boxes, name="afield")
    L.text(c, 960, 1008, [L.one("drawings, not photographs  ·  sizes not to scale", "Regular", 52, L.NOTE)], 1.0, "c",
           boxes=boxes, name="note")


if __name__ == "__main__":
    sys.exit(run2.main(41, S.FRAMES, draw, sys.argv[1:], extra_code=(HERE / "shot41.py",)))
