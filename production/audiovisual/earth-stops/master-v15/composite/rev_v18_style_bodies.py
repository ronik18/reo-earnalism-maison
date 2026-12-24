#!/usr/bin/env python3
"""V18 (review findings D03, N05): the two flat spheres as lit, textured globes, drawn by this code alone.  A library for
rev_v18_style.py.  Pictures only: every word, cue, position and motion of the accepted shots is what the accepted builder draws.

  moon_picture   shot 30: the Moon from above its north pole, as the accepted scene says, with cratered highlands, maria and ray
                 craters at their published places and sizes (approximate), relief lit from the fixed Sun on the left with cast
                 shadows, turning once during the day bar together with the ground dot.  A drawing, not a photograph.
  belts_picture  shot 35: the same nine unlabelled belts (edges at sin(latitude) = +-1/9, 1/3, 5/9, 7/9; none at 30 or 60 degrees),
                 on a sphere lit by the globes' own light model, with soft streaks that turn eastward.  A schematic.

No texture file is read and nothing is downloaded or AI-made."""
import math
from functools import lru_cache

import cv2
import numpy as np

import rollout as RO        # noqa: E402

TURN_DEG_S = 5.0            # shot 35: eastward
TILT35 = math.radians(15.0)


def _smooth(e0, e1, x):
    k = np.clip((x - e0) / (e1 - e0), 0, 1)
    return k * k * (3 - 2 * k)


@lru_cache(maxsize=16)
def _lat3(seed):
    return np.random.default_rng(seed).random((64, 64, 64)).astype(np.float32)


def noise3(seed, x, y, z):
    """Smooth value noise in [-0.5, 0.5] at 3-D points."""
    g = _lat3(seed)
    xi, yi, zi = np.floor(x), np.floor(y), np.floor(z)
    fx, fy, fz = (x - xi).astype(np.float32), (y - yi).astype(np.float32), (z - zi).astype(np.float32)
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    i, j, k = [np.mod(v.astype(np.int32), 64) for v in (xi, yi, zi)]
    i1, j1, k1 = (i + 1) % 64, (j + 1) % 64, (k + 1) % 64
    a = (g[k, j, i] * (1 - fx) + g[k, j, i1] * fx) * (1 - fy) + (g[k, j1, i] * (1 - fx) + g[k, j1, i1] * fx) * fy
    b = (g[k1, j, i] * (1 - fx) + g[k1, j, i1] * fx) * (1 - fy) + (g[k1, j1, i] * (1 - fx) + g[k1, j1, i1] * fx) * fy
    return a * (1 - fz) + b * fz - 0.5


def fbm3(seed, x, y, z, octaves, freq, gain=0.55):
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        f = freq * 2.03 ** o
        out = out + amp * noise3(seed + o, x * f + 5.1 * o, y * f + 1.7 * o, z * f + 9.3 * o)
        tot += amp
        amp *= gain
    return out / tot


# ------------------------------------------------------------------ the Moon
# (latitude, longitude east, radius) in degrees: published places and sizes of the large features, rounded
MARIA = [(34, -16, 18.5), (28, 18, 11.5), (10, 31, 13.5), (17, 59, 8.8), (-6, 52, 13), (20, -57, 19), (36, -60, 12), (6, -48, 13),
         (7, -29, 9), (13, 4, 4.0), (13, 86, 5.5), (-1, 88, 5.5), (57, 81, 4.6), (27, 148, 4.4), (56, -38, 5.5), (59, -20, 4.6),
         (57, -4, 4.4), (57, 14, 4.6), (54, 30, 5.0), (44, -31, 6), (38, 32, 5), (-10, -20, 11), (-4, -44, 9)]
NAMED = [  # lat, lon, radius, depth factor, rays (0 none .. 1 bright)
    (9.6, -20.1, 1.55, 1.0, 1.0), (8.1, -38.0, 0.62, 1.0, 0.7), (23.7, -47.4, 0.70, 1.1, 1.0), (51.6, -9.4, 1.70, 0.45, 0.0),
    (50.2, 17.4, 1.45, 1.0, 0.25), (44.3, 16.3, 1.12, 1.0, 0.0), (73.4, -10.1, 0.85, 1.0, 0.9), (72.1, -32.4, 1.17, 1.0, 0.0),
    (31.8, 29.9, 1.57, 0.5, 0.0), (46.7, 44.4, 1.44, 0.9, 0.0), (46.7, 39.1, 1.14, 0.9, 0.0), (16.1, 46.8, 0.46, 1.1, 0.8),
    (35.7, 79.0, 2.9, 0.6, 0.0), (55.3, 103.8, 2.7, 0.8, 0.0), (51.3, 164.0, 4.1, 0.55, 0.0), (58.7, -146.1, 5.7, 0.45, 0.0),
    (70.1, 121.2, 3.5, 0.55, 0.0), (57.4, -162.5, 2.8, 0.7, 0.0), (45.3, 153.4, 3.6, 0.55, 0.0), (5.7, 141.0, 5.1, 0.5, 0.0),
    (22.4, -163.6, 1.2, 1.0, 0.9), (88.6, 33.0, 1.2, 0.9, 0.0), (33.5, -115.0, 3.9, 0.55, 0.0), (41.0, -75.0, 2.4, 0.6, 0.0)]
RELIEF = 2.3                # relief is exaggerated so that it reads on a 430 px disc


def _vec(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([math.cos(la) * math.sin(lo), -math.cos(la) * math.cos(lo), math.sin(la)], np.float32)


@lru_cache(maxsize=2)
def moon_maps(R: int, ss: int):
    """(albedo, height in radii) in the body frame, seen from above the north pole, on a square of side 2 R ss + 16."""
    n = 2 * R * ss + 16
    c = (n - 1) / 2.0
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = (xx - c) / (R * ss), -(yy - c) / (R * ss)
    r = np.sqrt(x * x + y * y)
    k = np.where(r > 0.9995, 0.9995 / np.maximum(r, 1e-6), 1.0).astype(np.float32)   # the limb row carries past the edge
    px, py = x * k, y * k
    pz = np.sqrt(np.clip(1 - px * px - py * py, 0, 1))

    # maria: flooded basins with ragged shores
    wx = fbm3(3, px, py, pz, 4, 5.0) * 0.16
    wy = fbm3(9, px, py, pz, 4, 5.0) * 0.16
    wz = fbm3(15, px, py, pz, 4, 5.0) * 0.16
    wx += fbm3(5, px, py, pz, 4, 17.0) * 0.065
    wy += fbm3(11, px, py, pz, 4, 17.0) * 0.065
    wz += fbm3(17, px, py, pz, 4, 17.0) * 0.065
    mare = np.zeros_like(px)
    for lat, lon, rad in MARIA:
        v = _vec(lat, lon)
        d = np.sqrt((px + wx - v[0]) ** 2 + (py + wy - v[1]) ** 2 + (pz + wz - v[2]) ** 2)
        a = math.radians(rad)
        mare = np.maximum(mare, 1.0 - _smooth(a * 0.80, a * 1.12, d))

    height = np.zeros_like(px)
    bright = np.zeros_like(px)
    dark = np.zeros_like(px)
    rng = np.random.default_rng(1969)

    def patch(v, reach):
        cx, cy = c + v[0] * R * ss, c - v[1] * R * ss
        m = int(reach * R * ss) + 3
        x0, x1 = max(0, int(cx) - m), min(n, int(cx) + m + 1)
        y0, y1 = max(0, int(cy) - m), min(n, int(cy) + m + 1)
        if x1 <= x0 or y1 <= y0:
            return None
        s = (slice(y0, y1), slice(x0, x1))
        dx, dy, dz = px[s] - v[0], py[s] - v[1], pz[s] - v[2]
        return s, np.sqrt(dx * dx + dy * dy + dz * dz), dx, dy, dz

    def crater(v, a, depth_k, flat, soften, fresh):
        got = patch(v, a * 2.3)
        if got is None:
            return
        s, d, _, _, _ = got
        q = d / a
        if a > 0.012:
            q = q * (1.0 + 0.22 * noise3(41, px[s] * 38, py[s] * 38, pz[s] * 38))      # no crater is a perfect circle
        diam_km = 2 * a * 1737.0
        depth = min(0.19 * diam_km, 1.05 * diam_km ** 0.34) / 1737.0 * depth_k * RELIEF
        bowl = np.where(q < 1.0, -(1.0 - np.clip((q * q - flat) / (1 - flat), 0, 1)), 0.0)
        rim = np.exp(-((q - 1.02) / 0.20) ** 2) * 0.30 + np.where(q > 1.02, 0.11 * np.exp(-(q - 1.02) / 0.45), 0.0)
        floor_peak = np.where(a > 0.03, 0.22 * np.exp(-(q / 0.17) ** 2), 0.0)
        keep = 1.0 - soften * mare[s]
        height[s] += (depth * (bowl + rim + floor_peak) * keep).astype(np.float32)
        if fresh > 0:
            bright[s] += (fresh * np.exp(-((q - 0.9) / 0.55) ** 2)).astype(np.float32)

    def scatter(count, r0, r1, soften, depth_k, fresh_p):
        for _ in range(count):
            z = rng.random()
            ph = rng.random() * 2 * math.pi
            rr = math.sqrt(1 - z * z)
            v = (rr * math.cos(ph), rr * math.sin(ph), z)
            u = rng.random()
            a = math.radians((r0 ** -2 + u * (r1 ** -2 - r0 ** -2)) ** -0.5)        # power law, small ones far more common
            crater(v, a, depth_k * (0.45 + 0.75 * rng.random()), 0.12 + 0.5 * (a > 0.02) * rng.random(), soften,
                   0.35 * rng.random() if rng.random() < fresh_p else 0.0)

    scatter(120, 2.2, 8.0, 0.92, 0.62, 0.0)
    scatter(900, 0.75, 2.6, 0.86, 0.85, 0.02)
    scatter(5200, 0.28, 0.85, 0.66, 1.0, 0.035)
    for lat, lon, rad, dk, rays in NAMED:
        v = _vec(lat, lon)
        a = math.radians(rad)
        crater(v, a, dk, 0.45 if rad > 1 else 0.1, 0.15, rays * 0.8)
        if lat == 51.6:                                                               # Plato's dark floor
            got = patch(v, a)
            if got:
                s, d, *_ = got
                dark[s] = np.maximum(dark[s], 1.0 - _smooth(a * 0.7, a * 0.95, d))
        if rays > 0:
            got = patch(v, a * 13)
            if got:
                s, d, dx, dy, dz = got
                e1 = np.cross(v, (0.0, 0.0, 1.0))
                e1 = e1 / np.linalg.norm(e1)
                e2 = np.cross(v, e1)
                th = np.arctan2(dx * e2[0] + dy * e2[1] + dz * e2[2], dx * e1[0] + dy * e1[1] + dz * e1[2])
                spokes = np.clip(noise3(23, np.cos(th) * 9 + lat, np.sin(th) * 9 + lon, d * 2.0) * 3.2, 0, 1)
                bright[s] += (rays * (spokes * np.exp(-d / (a * 5.0)) * _smooth(a * 0.9, a * 1.6, d) * 0.9
                                      + 0.35 * np.exp(-((d - a * 1.4) / (a * 0.8)) ** 2))).astype(np.float32)

    height += (fbm3(31, px, py, pz, 5, 9.0) * 0.0105 * (1 - 0.8 * mare) + fbm3(37, px, py, pz, 3, 70.0) * 0.0022 * (1 - 0.6 * mare)
               - 0.0035 * mare + fbm3(33, px, py * 0.45, pz, 4, 16.0) * 0.0045 * mare).astype(np.float32)
    grain = fbm3(51, px, py, pz, 6, 6.0)
    fine = fbm3(57, px, py, pz, 4, 40.0)
    high = 0.36 * (1.0 + 0.42 * grain + 0.30 * fine)
    low = 0.118 * (1.0 + 1.25 * fbm3(61, px, py, pz, 5, 6.0) + 0.45 * fine + 0.35 * fbm3(63, px, py, pz, 4, 17.0))
    alb = high * (1 - mare) + low * mare
    alb = alb + np.clip(bright, 0, 1) * (0.62 - alb) * 0.85
    alb = alb * (1 - dark) + 0.10 * dark
    tint = np.stack([1.0 + 0.035 * (1 - mare), np.ones_like(px), 0.955 + 0.075 * mare], -1).astype(np.float32)
    return (np.clip(alb, 0.04, 0.75)[..., None] * tint).astype(np.float32), height.astype(np.float32)


def moon_disc(R: int, turn_deg: float) -> np.ndarray:
    """RGBA straight alpha of the Moon turned counter-clockwise by turn_deg under a Sun fixed on the left."""
    ss = 2
    alb, h = moon_maps(R, ss)
    n = h.shape[0]
    c = (n - 1) / 2.0
    M = cv2.getRotationMatrix2D((c, c), float(turn_deg), 1.0)
    alb = cv2.warpAffine(alb, M, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    h = cv2.warpAffine(h, M, (n, n), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = (xx - c) / (R * ss), -(yy - c) / (R * ss)
    r = np.sqrt(x * x + y * y)
    z = np.sqrt(np.clip(1 - r * r, 0, 1))
    S = np.array([-1.0, 0.04, 0.10], np.float32)
    S /= np.linalg.norm(S)
    px_r = 1.0 / (R * ss)
    gy, gx = np.gradient(cv2.GaussianBlur(h, (0, 0), 0.7))
    k = np.clip(z, 0.3, 1.0)
    nx = x - gx / px_r * k
    ny = y + gy / px_r * k
    nz = z
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    mu0 = (nx * S[0] + ny * S[1] + nz * S[2]) / ln
    mu0s = x * S[0] + y * S[1] + z * S[2]                                  # the smooth ball's own
    mu0 = np.clip(mu0, 0, None)
    lit = 0.45 * mu0 + 0.55 * 2.0 * mu0 / (mu0 + np.clip(z, 0.05, 1) + 1e-4) * np.clip(mu0 * 3.0, 0, 1)
    # cast shadows: walk toward the Sun (to the left)
    tan_e = np.clip(mu0s, -0.05, 0.99) / np.sqrt(1 - np.clip(mu0s, -0.05, 0.99) ** 2)
    occ = np.zeros_like(h)
    step = 1.0
    d = 0.0
    for _ in range(34):
        d += step
        step *= 1.07
        m = np.float32([[1, 0, d], [0, 1, 0]])
        toward = cv2.warpAffine(h, m, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        occ = np.maximum(occ, toward - h - d * px_r * tan_e)
    shadow = 1.0 - np.clip(occ / 0.0014, 0, 1)
    lit = lit * shadow * _smooth(-0.035, 0.07, mu0s)
    earthshine = (0.014 + 0.022 * z)[..., None] * np.array([0.72, 0.86, 1.15], np.float32) * alb
    col = alb * (lit * 1.55)[..., None] + earthshine
    rgb = np.clip(col, 0, 1) ** (1 / 2.2)
    edge = np.clip((1.0 - r) * R * ss + 0.5, 0, 1)
    pm = np.concatenate([rgb * edge[..., None], edge[..., None]], -1).astype(np.float32)
    pm = cv2.resize(pm, (n // ss, n // ss), interpolation=cv2.INTER_AREA)
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-5, pm[..., :3] / np.maximum(al, 1e-5), 0)
    return np.clip(pm, 0, 1)


def moon_picture(spec, st, i, n, params, prev=None):
    pic = RO.G.view("G-space", params, i, n)
    RO.paste(pic, moon_disc(int(RO.R30), 360.0 * float(st["g"])), RO.C30[0], RO.C30[1])
    return pic


# ------------------------------------------------------------------ the wind belts
EDGES = [(2 * k / 9.0) - 1.0 for k in range(1, 9)]      # in sin(latitude)


@lru_cache(maxsize=2)
def belt_texture():
    """(tone in 0..1 where 1 is a pale belt, wisps) over (longitude, sin latitude); periodic in longitude."""
    W, H = 2048, 1024
    lon = (np.arange(W, dtype=np.float32) / W) * 2 * math.pi
    s = 1.0 - (np.arange(H, dtype=np.float32) + 0.5) / H * 2
    L, S = np.meshgrid(lon, s)
    cx, cz = np.cos(L), np.sin(L)
    warp = fbm3(101, cx, cz, S * 3.0, 5, 3.2) * 0.075 + fbm3(111, cx, cz, S * 6.0, 4, 8.0) * 0.022
    v = S + warp
    tone = np.zeros_like(S)
    near = np.zeros_like(S) + 9.0
    for k, e in enumerate(EDGES):                       # belts alternate, the pole cap (above the last edge) pale, as accepted
        step = _smooth(e - 0.011, e + 0.011, v)
        tone = tone + (step if k % 2 == 0 else -step)
    tone = 1.0 - tone
    wisps = fbm3(121, cx * 1.0, cz * 1.0, (S + warp * 2.0) * 9.0, 5, 2.6)
    fine = fbm3(131, cx, cz, (S + warp) * 26.0, 4, 5.0)
    calm = 1.0 - _smooth(0.82, 0.97, np.abs(S))          # no streak detail where the map pinches at the pole
    wisps = wisps * calm + 0.04 * (1 - calm)
    fine = fine * calm
    return np.clip(tone, 0, 1).astype(np.float32), wisps.astype(np.float32), fine.astype(np.float32)


@lru_cache(maxsize=2)
def belt_geometry(R: int, halo: float):
    n = int(math.ceil(2 * (R + halo))) + 2
    ss = 2
    N = n * ss
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x = (xx - c) / (R * ss)
    y = -(yy - c) / (R * ss)
    r = np.sqrt(x * x + y * y)
    z = np.sqrt(np.clip(1 - r * r, 0, 1))
    yb = y * math.cos(TILT35) + z * math.sin(TILT35)          # the north pole leans toward the viewer
    zb = -y * math.sin(TILT35) + z * math.cos(TILT35)
    lon = np.arctan2(x, zb)
    mapx = ((lon / (2 * math.pi)) % 1.0 * 2048).astype(np.float32)
    mapy = ((1.0 - np.clip(yb, -1, 1)) / 2 * 1024 - 0.5).astype(np.float32)
    return n, ss, x, y, z, r, mapx, mapy


def belts_disc(params, R: int, turn_deg: float, dim: float) -> np.ndarray:
    p = RO.earth_params(params)
    halo = float(p["halo_px"])
    n, ss, x, y, z, r, mapx, mapy = belt_geometry(R, halo)
    tone, wisps, fine = belt_texture()
    mx = np.mod(mapx - turn_deg / 360.0 * 2048, 2048).astype(np.float32)          # features move east: to the right
    t = cv2.remap(tone, mx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    w = cv2.remap(wisps, mx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    f = cv2.remap(fine, mx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    pale = np.array([0.36, 0.52, 0.72], np.float32) + np.clip(w * 2.6, -0.3, 1)[..., None] * np.array([0.30, 0.27, 0.22], np.float32)
    deep = np.array([0.012, 0.042, 0.115], np.float32) + np.clip(w * 2.0, -0.06, 1)[..., None] * np.array([0.045, 0.085, 0.13], np.float32)
    pale = pale * (1.0 + 0.55 * f)[..., None]
    deep = deep * (1.0 + 0.55 * f)[..., None]
    mid = np.array([0.12, 0.20, 0.32], np.float32)
    col = deep + (pale - deep) * t[..., None]
    col = mid + (col - mid) * (0.34 + 0.66 * dim)
    s = RO.LIGHT_SIDE
    ndl = x * s[0] + y * s[1] + z * s[2]
    ts = float(p.get("term_soft", 0.0)) or 0.2
    x_ = np.clip((ndl + ts * 0.5) / ts, 0, 1)
    soft = x_ * x_ * (3 - 2 * x_)
    lit_ = np.clip(ndl + ts * 0.18, 0, 1) ** float(p.get("light_pow", 0.9))
    lit = col * (float(p["ambient"]) + 0.012 + lit_ * soft)[..., None]
    atm = RO.I._hex(p["atmosphere"]) ** 2.2
    rim = (1 - z) ** 2.6 * np.clip(ndl * 0.8 + float(p.get("rim_floor", 0.0)), 0, 1)
    lit = lit + atm * (rim * float(p["rim_gain"]))[..., None]
    lit = lit * float(p["exposure"])
    rgb = np.clip(lit, 0, 1) ** (1 / 2.2)
    outer = np.exp(-np.clip(r - 1.0, 0, None) * R / (halo * 0.35)) * np.clip(ndl / np.maximum(r, 1e-6) * 0.8
                                                                            + float(p.get("halo_floor", 0.0)), 0, 1)
    edge = np.clip((1.0 - r) * R * ss + 0.5, 0, 1)
    halo_a = np.where(r >= 1.0, outer * 0.55, 0.0)
    a = np.clip(edge + halo_a * (1 - edge), 0, 1).astype(np.float32)
    halo_rgb = np.clip(atm ** (1 / 2.2) * 1.15, 0, 1)
    out_rgb = np.where((r < 1.0)[..., None], rgb, halo_rgb).astype(np.float32)
    pm = np.concatenate([out_rgb * a[..., None], a[..., None]], -1).astype(np.float32)
    pm = cv2.resize(pm, (n, n), interpolation=cv2.INTER_AREA)
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-5, pm[..., :3] / np.maximum(al, 1e-5), 0)
    return np.clip(pm, 0, 1)


def belts_picture(spec, st, i, n, params, prev=None):
    pic = RO.G.view("G-space", params, i, n)
    RO.paste(pic, belts_disc(params, int(RO.R35), TURN_DEG_S * i / RO.P.FPS, float(st["dim"])), RO.C35[0], RO.C35[1])
    return pic
