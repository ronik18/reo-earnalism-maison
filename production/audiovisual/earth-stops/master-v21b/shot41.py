#!/usr/bin/env python3
"""Shot 41: Venus and Mercury as large textured worlds over the two-column card.

Venus: Magellan radar maps of the surface (PIA00255 and PIA00256; the eye sees only cloud, so the note says radar).
Mercury: MESSENGER global mosaic (PIA15063).  Each turns in its own direction, Mercury 243/59 times as fast as Venus.
The two are drawn the same size, and the note says so.    shot41.py --out | --stills DIR FRAME...   (python -B)
"""
import math
import sys
from functools import lru_cache

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
import lib as L  # noqa: E402

FRAMES = 295
R, CY = 236.0, 394.0
XV, XM = 500.0, 1420.0


@lru_cache(maxsize=1)
def venus_map():
    """West half: 240 to 67.5 degrees east; east half: 52.5 to 240 degrees east; both 90 N to 90 S."""
    W, H = 2048, 1024
    tot = np.zeros((H, W, 3), np.float32)
    wt = np.zeros((H, W, 1), np.float32)
    lon = (np.arange(W, dtype=np.float32) + 0.5) / W * 360.0       # degrees east, 0..360
    for name, left in (("input-venus-radar-west-PIA00255.jpg", 240.0), ("input-venus-radar-east-PIA00256.jpg", 52.5)):
        half = Image.open(L.input_path(name)).convert("RGB").resize((int(W * 187.5 / 360), H), Image.LANCZOS)
        a = np.asarray(half, np.float32)
        x = np.mod(lon - left, 360.0) / 187.5 * a.shape[1]
        inside = x < a.shape[1] - 1
        xi = np.clip(np.floor(x).astype(int), 0, a.shape[1] - 2)
        fr = (x - xi)[None, :, None]
        col = a[:, xi] * (1 - fr) + a[:, xi + 1] * fr
        w = np.where(inside, np.clip(np.minimum(x, a.shape[1] - 1 - x) / (a.shape[1] * 12 / 187.5), 0.001, 1), 0)
        w = np.repeat(w[None, :], H, 0)[..., None].astype(np.float32)
        dark = (col.sum(-1, keepdims=True) < 60)                    # the maps' blank corners
        w = np.where(dark, w * 1e-4, w)
        tot += col * w
        wt += w
    m = tot / np.maximum(wt, 1e-6)
    dark = m.sum(-1, keepdims=True) < 90
    m = np.where(dark, np.array((162, 88, 18), np.float32), m)
    # the sampler wants longitude 0 in the middle column
    return (np.roll(m, W // 2, axis=1) / 255.0) ** 2.2


@lru_cache(maxsize=1)
def mercury_map():
    a = Image.open(L.input_path("input-mercury-mosaic-PIA15063.jpg")).convert("L").resize((2048, 1024), Image.LANCZOS)
    g = np.asarray(a, np.float32) / 255.0
    g = np.where(g < 0.03, float(np.median(g)), g)                  # the mosaic's unmapped strip at the north edge
    g = np.clip(g * 2.1 + 0.03, 0, 1) ** 1.05                       # tonal stretch of the dark mosaic
    rgb = g[..., None] * np.array((1.0, 0.965, 0.93), np.float32)
    return rgb.astype(np.float32) ** 2.2


@lru_cache(maxsize=2)
def view(cx):
    box, cov, nx, ny, nz = L.disc(cx, CY, R)
    lat, lon = L.geo(nx, ny, nz, 0.0, 0.0)
    s = np.array((-0.66, 0.30, 0.69), np.float32)
    s /= np.linalg.norm(s)
    return box, cov, np.stack([nx, ny, nz], -1), lat, lon, s


def globe(c, tex, cx, lon0, alpha, gain):
    box, cov, n, lat, lon, s = view(cx)
    base = L.sample(tex, lon + lon0, lat)
    mu0 = np.clip(n @ s, 0, 1)
    mu = np.clip(n[..., 2], 0.08, 1)
    light = (0.4 * 2 * mu0 / (mu0 + mu) + 0.6 * mu0) * L.ss(-0.05, 0.2, n @ s)
    rgb = 255.0 * np.clip(base * (gain * light + 0.018)[..., None], 0, 1) ** (1 / 2.2)
    L.put(c, box, rgb, cov * alpha)


def draw(c, f, boxes):
    t = f / (FRAMES - 1)
    # Venus turns backwards (its surface moves left on screen), Mercury forwards, at the ratio of the two periods
    globe(c, venus_map(), XV, math.radians(148 + 8.0 * t), L.fade(f, 0, 8), 1.35)
    # Mercury is faintly there from the start and comes up at its name
    m = L.fade(f, 0, 8) * (0.30 + 0.70 * L.fade(f, 145, 14))
    globe(c, mercury_map(), XM, math.radians(95 - 8.0 * 243 / 59 * t), m, 1.45)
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
    L.text(c, 960, 1025, [L.one("Venus: radar map of the surface, simulated colour  ·  sizes not to scale", "Regular", 44, L.NOTE)],
           L.fade(f, 5, 14), "c", boxes=boxes, name="note")


if __name__ == "__main__":
    sys.exit(L.run(41, FRAMES, draw, ["input-venus-radar-west-PIA00255.jpg", "input-venus-radar-east-PIA00256.jpg",
                                      "input-mercury-mosaic-PIA15063.jpg"], sys.argv[1:]))
