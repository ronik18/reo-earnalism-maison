"""Raster insets that sit under a shot's diagram layer (finish.py composites them).

earth_pole: the Earth seen from above the North Pole (orthographic), drawn per frame from the same inputs the Earth lane
renders from (its Blue Marble colour map and its cloud map, paths and sha256 in finish-params.json), lit from the Sun's
direction in the shot with a soft terminator and a thin blue atmosphere rim, so it belongs to the plate shots' lighting
family. It is NOT a crop of a rendered still: the Earth lane has no pole-on still, and turning an equator-on still in
the picture plane would show the wrong spin axis. East is counter-clockwise (seen from the north); a longitude lam sits at
picture angle lam + rot. No surface detail is added: map, clouds, light and rim only.
"""
from __future__ import annotations
import math
from functools import lru_cache

import numpy as np
from PIL import Image


def _hex(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


@lru_cache(maxsize=2)
def _night(path: str):
    return (np.asarray(Image.open(path).convert("L"), dtype=np.float32) / 255.0) ** 2.0


@lru_cache(maxsize=2)
def _maps(map_path: str, clouds_path: str):
    m = np.asarray(Image.open(map_path).convert("RGB"), dtype=np.float32) / 255.0
    m = m ** 2.2                                       # sRGB-ish to linear
    c = np.asarray(Image.open(clouds_path).convert("L"), dtype=np.float32) / 255.0
    return m, c


def _bilinear(img, u, v):
    h, w = img.shape[:2]
    x = u * w - 0.5
    y = np.clip(v * h - 0.5, 0, h - 1.001)
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64)
    fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32)
    x0 %= w; x1 = (x0 + 1) % w; y1 = np.minimum(y0 + 1, h - 1)
    if img.ndim == 3:
        fx = fx[..., None]; fy = fy[..., None]
    a = img[y0, x0] * (1 - fx) + img[y0, x1] * fx
    b = img[y1, x0] * (1 - fx) + img[y1, x1] * fx
    return a * (1 - fy) + b * fy


def earth_pole(radius_px: float, rot_rad: float, sun_rad: float, p: dict) -> np.ndarray:
    """RGBA float32 (straight alpha) image of side 2 * (radius + halo), the planet centred."""
    halo = float(p["halo_px"])
    R = float(radius_px)
    n = int(math.ceil(2 * (R + halo))) + 2
    ss = 2                                              # 2 x 2 supersampling
    N = n * ss
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x = (xx - c) / (R * ss)
    y = -(yy - c) / (R * ss)
    r2 = x * x + y * y
    inside = r2 < 1.0
    z = np.sqrt(np.clip(1.0 - r2, 0, 1))
    m, cl = _maps(p["map"], p["clouds"])
    lat = np.arcsin(np.clip(z, -1, 1))
    lam = np.arctan2(y, x) - rot_rad
    u = ((lam + math.pi) / (2 * math.pi)) % 1.0
    v = (math.pi / 2 - lat) / math.pi
    col = _bilinear(m, u, v)
    cc = _bilinear(cl, u, v)[..., None] * float(p["cloud_gain"])
    col = col * (1 - cc) + 0.85 * cc
    s = np.array([math.cos(sun_rad), math.sin(sun_rad), 0.0], np.float32)
    ndl = x * s[0] + y * s[1]                            # sun in the equatorial plane
    light = np.clip(ndl, 0, 1) ** 0.85
    ts = float(p.get("term_soft", 0.0))
    if ts > 0:                                           # v3 (R06): a wide, smooth, slightly reddened terminator
        x_ = np.clip((ndl + ts * 0.5) / ts, 0, 1)
        soft = x_ * x_ * (3 - 2 * x_)
        light = np.clip(ndl + ts * 0.18, 0, 1) ** float(p.get("light_pow", 0.9))   # v6 (V43): a longer, softer fall-off than the 0.9 of v3
    else:
        soft = np.clip((ndl + 0.06) / 0.18, 0, 1)
    lit = col * (float(p["ambient"]) + light * soft)[..., None]
    if ts > 0:                                           # a reddish band where the light thins (R06)
        tw = np.exp(-((ndl - ts * 0.10) / (ts * 0.32)) ** 2) * np.clip(soft * 1.4, 0, 1)
        lit = lit + tw[..., None] * (_hex(p.get("term_tint", "#E8744A")) ** 2.2) * float(p.get("term_tint_gain", 0.2)) \
            * (0.4 + col.mean(axis=2)[..., None])
    atm = _hex(p["atmosphere"]) ** 2.2
    day = soft if ts > 0 else np.clip((ndl + 0.06) / 0.18, 0, 1)
    if p.get("night"):                                   # look proof v2: the night side is a readable surface
        lights = _bilinear(_night(p["night"]), u, v)[..., None] * (1 - 0.7 * cc / max(float(p["cloud_gain"]), 1e-6))
        lit = lit + _hex(p.get("night_tint", "#FFC27A")) * lights * float(p["night_gain"]) * (1 - day)[..., None]
    floor = float(p.get("rim_floor", 0.35))              # v2: 0, no lit rim on the night limb
    rim = (1 - z) ** 3 * np.clip(ndl * 0.8 + floor, 0, 1)
    lit = lit + atm * (rim * float(p["rim_gain"]))[..., None]
    lit = lit * float(p["exposure"])
    rgb = np.clip(lit, 0, 1) ** (1 / 2.2)
    # outer glow: a thin atmosphere halo just beyond the limb, brighter on the day side
    rr = np.sqrt(r2)
    outer = np.exp(-np.clip(rr - 1.0, 0, None) * R / (halo * 0.35)) * np.clip(ndl / np.maximum(rr, 1e-6) * 0.8 + float(p.get("halo_floor", 0.3)), 0, 1)
    edge = np.clip((1.0 - rr) * R * ss + 0.5, 0, 1)        # antialiased disc edge
    halo_a = np.where(rr >= 1.0, outer * 0.55, 0.0)
    a = np.clip(edge + halo_a * (1 - edge), 0, 1)
    halo_rgb = np.clip(atm ** (1 / 2.2) * 1.15, 0, 1)
    out_rgb = np.where(inside[..., None], rgb, halo_rgb)
    rgba = np.concatenate([out_rgb, a[..., None]], axis=2).astype(np.float32)
    # downsample 2 x 2 with premultiplied averaging
    pm = rgba.copy(); pm[..., :3] *= pm[..., 3:4]
    pm = pm.reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-6, pm[..., :3] / np.maximum(al, 1e-6), 0)
    return pm
