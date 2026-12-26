#!/usr/bin/env python3
"""V22 shot 41 (G02, G09): Venus and Mercury as lit spheres over the two-column card, drawn entirely by this code.

No photograph, map or third-party image: the surfaces are seeded noise on the sphere (and, for Mercury, a height field of
craters), lit by the film's Sun direction with a real terminator and limb, so they stand with the Moon and the Earth of
the film.  Venus is an unbroken cream cloud deck with faint soft bands and a thin halo; Mercury a grey cratered ball with
no air.  The note reads `drawings, not photographs · sizes not to scale` (v7b proof review: the
worlds could pass as photographs).  Each turns in its own direction, Mercury 243/59 times as fast as
Venus.  Venus, the note and both globes are there from frame 0.  Words and cue frames are those of v21b.
    shot41.py --out | --stills DIR FRAME...   (python -B)
"""
import math
import sys
from functools import lru_cache

import numpy as np

sys.dont_write_bytecode = True
import lib as L  # noqa: E402

FRAMES = 295
R, CY = 236.0, 400.0
XV, XM = 500.0, 1420.0
TW, TH = 2048, 1024
LIGHT = np.array((-0.70, 0.30, 0.65), np.float32)
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def grid():
    lon = (np.arange(TW, dtype=np.float32) + 0.5) / TW * 2 * math.pi - math.pi
    lat = (0.5 - (np.arange(TH, dtype=np.float32) + 0.5) / TH) * math.pi
    return np.meshgrid(lon, lat)


def vnoise(x, y, z, seed):
    """Value noise in three dimensions, -1..1, so that a map made on the sphere has no seam and no pinched pole."""
    table = np.random.default_rng(seed).uniform(-1, 1, 1 << 16).astype(np.float32)
    ix, iy, iz = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)

    def at(i, j, k):
        return table[((i * 73856093) ^ (j * 19349663) ^ (k * 83492791)) & 0xFFFF]
    out = 0.0
    for dk, wz in ((0, 1 - fz), (1, fz)):
        for dj, wy in ((0, 1 - fy), (1, fy)):
            a = at(ix, iy + dj, iz + dk)
            b = at(ix + 1, iy + dj, iz + dk)
            out = out + (a + (b - a) * fx) * wy * wz
    return out.astype(np.float32)


def fbm(x, y, z, f, octaves, seed, gain=0.55):
    out, amp, total = 0.0, 1.0, 0.0
    for o in range(octaves):
        k = f * 2.03 ** o
        out = out + amp * vnoise(x * k + 11.7 * o, y * k + 3.1 * o, z * k + 7.9 * o, seed + o)
        total += amp
        amp *= gain
    return out / total


def xyz():
    lon, lat = grid()
    return lon, lat, np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)


@lru_cache(maxsize=1)
def venus_map():
    """Cloud tones drawn out along latitude: soft bands, gentle swirls, paler polar hoods."""
    lon, lat, x, y, z = xyz()
    w1 = fbm(x, y, z, 1.8, 3, 101)
    w2 = fbm(x, y, z, 3.6, 3, 111)
    bend = 0.20 * x * x * np.tanh(6.0 * y)                        # the bands bend like a shallow sideways V, with no seam
    band = fbm(x + 0.2 * w2, (y + bend + 0.07 * w1) * 4.6, z + 0.2 * w2, 1.6, 4, 121, gain=0.45)
    fine = fbm(x, (y + bend + 0.03 * w2) * 3.5, z, 7.0, 3, 131, gain=0.45)
    t = 0.62 * band + 0.13 * fine + 0.12 * w1                     # low contrast: an unbroken deck
    stops = np.array([-0.75, -0.3, 0.0, 0.3, 0.75], np.float32)
    cols = np.array([(160, 124, 80), (196, 164, 114), (219, 193, 142), (234, 214, 170), (248, 236, 204)], np.float32)
    m = np.stack([np.interp(t * 1.45, stops, cols[:, k]) for k in range(3)], -1).astype(np.float32)
    hood = L.ss(0.62, 0.92, np.abs(y) + 0.05 * w2)[..., None]
    return (m * (1 - 0.55 * hood) + np.array((236, 224, 192), np.float32) * 0.55 * hood).astype(np.float32)


@lru_cache(maxsize=1)
def mercury_maps():
    """Albedo mottling and a crater height field (heights in radii); a few young craters are bright, with rays."""
    lon, lat, x, y, z = xyz()
    broad = fbm(x, y, z, 2.4, 5, 201)
    fine = fbm(x, y, z, 17.0, 4, 211)
    albedo = 1.0 + 0.26 * broad + 0.16 * fine
    height = 0.0024 * fbm(x, y, z, 9.0, 5, 221, gain=0.6)
    rng = np.random.default_rng(59)
    lats = (0.5 - (np.arange(TH) + 0.5) / TH) * math.pi

    def patch(p0, l0, reach):
        """Rows, columns, angle from (p0, l0) and bearing over a window that holds every point within `reach` radians."""
        r0 = max(0, int((0.5 - (p0 + reach) / math.pi) * TH))
        r1 = min(TH, int((0.5 - (p0 - reach) / math.pi) * TH) + 2)
        far = min(abs(p0) + reach, math.pi / 2)
        half = math.pi if math.cos(far) < math.sin(min(reach, 1.5)) else math.asin(math.sin(reach) / math.cos(p0)) * 1.15
        n = min(TW, int(half / math.pi * TW) + 3)
        cols = (np.arange(2 * n) - n + int((l0 + math.pi) / (2 * math.pi) * TW)) % TW
        cols = np.unique(cols)
        ix = np.ix_(np.arange(r0, r1), cols)
        la, lo = lat[ix], lon[ix]
        dl = lo - l0
        cosd = np.sin(la) * math.sin(p0) + np.cos(la) * math.cos(p0) * np.cos(dl)
        bearing = np.arctan2(np.sin(dl) * np.cos(la), math.cos(p0) * np.sin(la) - math.sin(p0) * np.cos(la) * np.cos(dl))
        return ix, np.arccos(np.clip(cosd, -1, 1)).astype(np.float32), bearing.astype(np.float32)

    for radius, count in ((13.0, 4), (8.0, 14), (4.6, 60), (2.6, 230), (1.4, 700), (0.8, 1400)):
        for _ in range(count):
            p0, l0 = math.asin(rng.uniform(-0.97, 0.97)), rng.uniform(-math.pi, math.pi)
            r = math.radians(radius * rng.uniform(0.7, 1.3))
            ix, d, _b = patch(p0, l0, 1.9 * r)
            u = d / r
            depth = 0.11 * r * rng.uniform(0.5, 1.1)
            floor = -depth * np.clip((1 - u * u) * (1.7 if radius > 4 else 1.0), 0, 1)
            rim = 0.34 * depth * np.exp(-((u - 1.03) / 0.2) ** 2)
            height[ix] += floor + rim
            young = rng.uniform()
            albedo[ix] *= 1.0 + (0.22 if young > 0.9 else 0.05) * np.exp(-((u - 1.05) / 0.28) ** 2) - 0.05 * np.clip(1 - u, 0, 1)
    for p0, l0, r_deg in ((0.62, 0.95, 3.2), (-0.50, 2.35, 2.6), (-0.15, -0.9, 2.0)):
        r = math.radians(r_deg)
        ix, d, bearing = patch(p0, l0, 13 * r)
        u = d / r
        spokes = np.clip(fbm(np.cos(bearing), np.sin(bearing), d * 0.6, 9.0, 3, 231) * 2.6, 0, 1)
        albedo[ix] *= 1.0 + 0.55 * spokes * np.exp(-u / 5.0) * L.ss(0.9, 1.4, u) + 0.45 * np.exp(-(u / 1.25) ** 4)
    base = np.array((142, 134, 125), np.float32)
    colour = np.clip(base * albedo[..., None], 0, 255).astype(np.float32)
    se = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * 2 * math.pi / TW) / np.maximum(np.cos(lats), 0.15)[:, None]
    sn = np.zeros_like(height)
    sn[1:-1] = (height[:-2] - height[2:]) / (2 * math.pi / TH)
    return colour, np.stack([se, sn], -1).astype(np.float32)


@lru_cache(maxsize=2)
def view(cx):
    box, cov, nx, ny, nz = L.disc(cx, CY, R)
    lat, lon = L.geo(nx, ny, nz, 0.0, math.radians(8))
    up = np.stack([nx, ny, nz], -1).astype(np.float32)
    return box, cov, up, lat, lon


def put_linear(c, box, lin, alpha):
    L.put(c, box, 255.0 * np.clip(lin, 0, 1) ** (1 / 2.2), alpha)


def venus(c, turn, alpha):
    box, cov, up, lat, lon = view(XV)
    ndl = up @ LIGHT
    mu = np.clip(up[..., 2], 0, 1)
    # a deep atmosphere: light wraps a little past the terminator and the limb dims
    light = np.clip((ndl + 0.16) / 1.16, 0, 1) ** 1.35 * (0.62 + 0.38 * mu ** 0.5)
    albedo = (L.sample(venus_map(), lon + turn, lat) / 255.0) ** 2.2
    lin = albedo * (1.45 * light + 0.004)[..., None]
    rim = (1 - mu) ** 2.6 * np.clip(ndl * 0.9 + 0.15, 0, 1)
    lin = lin + np.array((0.55, 0.42, 0.20), np.float32) * rim[..., None]
    # thin halo outside the limb, on the sunward side
    n = 40
    x0, x1, y0, y1 = int(XV - R - n), int(XV + R + n), int(CY - R - n), int(CY + R + n)
    y, x = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = (x + 0.5 - XV) / R, -(y + 0.5 - CY) / R
    r = np.hypot(dx, dy)
    side = np.clip((dx * LIGHT[0] + dy * LIGHT[1]) / np.maximum(r, 1e-6) * 0.8 + 0.15, 0, 1)
    halo = np.exp(-np.clip(r - 1, 0, None) * R / 9.0) * side * 0.55 * L.ss(0.995, 1.0, r)
    L.put(c, (slice(y0, y1), slice(x0, x1)), np.array((226, 196, 140), np.float32), halo.astype(np.float32) * alpha)
    put_linear(c, box, lin, cov * alpha)


def mercury(c, turn, alpha):
    box, cov, up, lat, lon = view(XM)
    colour, slope = mercury_maps()
    albedo = (L.sample(colour, lon + turn, lat) / 255.0) ** 2.2
    sl = L.sample(slope, lon + turn, lat)
    east = np.stack([np.cos(lon), np.zeros_like(lon), -np.sin(lon)], -1)
    north = np.stack([-np.sin(lat) * np.sin(lon), np.cos(lat), -np.sin(lat) * np.cos(lon)], -1)
    tilt = math.radians(8)                                   # the same tip of the pole as `view`
    rot = np.array(((1, 0, 0), (0, math.cos(tilt), -math.sin(tilt)), (0, math.sin(tilt), math.cos(tilt))), np.float32)
    normal = up - 1.5 * (sl[..., :1] * (east @ rot.T) + sl[..., 1:] * (north @ rot.T))
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    mu0 = np.clip(normal @ LIGHT, 0, 1)
    mu = np.clip(up[..., 2], 0.08, 1)
    light = (0.55 * 2 * mu0 / (mu0 + mu) + 0.45 * mu0) * L.ss(-0.015, 0.09, up @ LIGHT)     # the Moon's light law (shot 30)
    put_linear(c, box, albedo * (1.55 * light + 0.010)[..., None], cov * alpha)


def draw(c, f, boxes):
    t = f / (FRAMES - 1)
    # Venus turns backwards (its surface moves left on screen), Mercury forwards, at the ratio of the two periods
    venus(c, math.radians(8.0 * t), 1.0)
    # Mercury is dimmed until its name
    mercury(c, math.radians(-8.0 * 243 / 59 * t), 0.55 + 0.45 * L.fade(f, 145, 14))
    L.case_tag(c, "Case 3: no spin left")
    L.stroke(c, [(960, 210), (960, 955)], (52, 62, 80), 2, 1.0)

    def line(cx, y, parts, at, name):
        L.text(c, cx, y, parts, L.fade(f, at, 10), "c", boxes=boxes, name=name)

    line(XV, 710, [L.one("Venus", "Bold", 82, L.INK, True)], 5, "venus")
    line(XV, 770, [L.one("turns once in", "Regular", 48, L.INK2)], 18, "turnsl")
    line(XV, 877, [L.one("243", "Bold", 118, L.INK, True), L.one(" Earth days", "Medium", 58)], 43, "d243")
    line(XV, 950, [L.one("no field of its own", "Medium", 58)], 104, "nofield")
    line(XM, 710, [L.one("Mercury", "Bold", 82, L.INK, True)], 145, "mercury")
    line(XM, 770, [L.one("turns once in", "Regular", 48, L.INK2)], 160, "turnsr")
    line(XM, 877, [L.one("59", "Bold", 118, L.INK, True), L.one(" Earth days", "Medium", 58)], 182, "d59")
    # one line so that both columns end on the same baseline
    L.text(c, XM, 950, [L.one("a field, ", "Medium", 58), L.one("weaker than ours", "Medium", 58)],
           L.fade(f, 225, 10), "c", boxes=boxes, name="afield")
    L.text(c, 960, 1012, [L.one("drawings, not photographs  ·  sizes not to scale", "Regular", 44, L.NOTE)], 1.0, "c", boxes=boxes, name="note")


if __name__ == "__main__":
    sys.exit(L.run(41, FRAMES, draw, [], sys.argv[1:]))
