#!/usr/bin/env python3
"""Earth version 6, lane C: shots 48 to 52, drawn again as one continuous picture.  Maker's state: nothing is accepted here.

One large globe from the NASA-host day map, kept in place across the cuts 48|49|50, grown for 51|52.  Code-drawn star field,
orbit, Moon disc and satellite mark; Inter type.  Cue times are those of the accepted builds (timing-v5 cues, pkgc specs 49/50).
Deterministic: no clock, no unseeded random.  No generator, no new figure; the only added words are "not to scale" (49, 50).

    rev_v21c.py SHOT --out DIR | --stills DIR FRAME...          (python -B)
"""
import hashlib
import json
import math
import multiprocessing
import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
cv2.setNumThreads(1)
HERE = Path(__file__).resolve().parent
EARTH = HERE.parents[1]
ROOT = EARTH.parents[2]
W, H, FPS = 1920, 1080, 24
MAPS = {"day": (EARTH / "media/diagram-master-v20b/input-day-3840.png", "derived-day-8192-jun-ice-v2 (d3438d27), 3840 px"),
        "water": (EARTH / "media/diagram-master-v20b/input-water-mask.png", "derived-water-mask (8e7cfac9)")}
FRAMES = {48: 306, 49: 234, 50: 362, 51: 382, 52: 238}
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-pix_fmt", "yuv420p"]


def rgb(s):
    return tuple(int(s[i:i + 2], 16) / 255.0 for i in (1, 3, 5))


INK, NOTE, SKY, AMBER = rgb("#F3EFE6"), rgb("#C8CFDA"), rgb("#5BB8F0"), rgb("#F0A830")


def clamp(x, a=0.0, b=1.0):
    return min(max(x, a), b)


def ease(t, t0, t1):
    u = clamp((t - t0) / (t1 - t0))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def smooth(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def unit(v):
    v = np.asarray(v, np.float64)
    return v / np.linalg.norm(v)


# ------------------------------------------------------------------ ground: black to deep navy, fixed invented stars
def _stars():
    rng = np.random.default_rng(304)
    n = 190
    return np.stack([rng.uniform(0, W, n), rng.uniform(0, H, n), rng.uniform(0, 1, n) ** 2.2, rng.uniform(0.7, 1.7, n)], 1)


STARS = _stars()


@lru_cache(maxsize=1)
def _ground():
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    top, bot = np.array(rgb("#02040A"), np.float32), np.array(rgb("#071022"), np.float32)
    g = top * (1 - y) + bot * y
    return np.repeat(g, W, axis=1)


@lru_cache(maxsize=1)
def _vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
    return (1.0 - 0.12 * np.clip((r - 0.45) / 0.55, 0, 1) ** 2)[..., None]


def ground(drift=0.0):
    img = _ground().copy()
    tint = np.array(rgb("#DDE6F5"), np.float32)
    for x, y, b, r in STARS:
        cx = (x + drift) % W
        x0, y0 = int(cx) - 3, int(y) - 3
        if x0 < 0 or y0 < 0 or x0 + 7 > W or y0 + 7 > H:
            continue
        yy, xx = np.mgrid[y0:y0 + 7, x0:x0 + 7].astype(np.float32)
        a = np.exp(-((xx - cx) ** 2 + (yy - y) ** 2) / (r * r * 0.55))[..., None] * (0.10 + 0.55 * b)
        img[y0:y0 + 7, x0:x0 + 7] = img[y0:y0 + 7, x0:x0 + 7] * (1 - a) + tint * a
    return img


# ------------------------------------------------------------------ the globe
@lru_cache(maxsize=1)
def _maps():
    Image.MAX_IMAGE_PIXELS = None
    day = np.asarray(Image.open(MAPS["day"][0]).convert("RGB"), np.float32) / 255.0
    water = np.asarray(Image.open(MAPS["water"][0]).convert("L").resize((day.shape[1], day.shape[0]), Image.BOX), np.float32) / 255.0
    rgba = np.dstack([day, water]).astype(np.float32)
    return np.concatenate([rgba, rgba[:, :1]], axis=1)


@lru_cache(maxsize=4)
def _map_level(width):
    m = _maps()
    if width >= m.shape[1] - 1:
        return m
    small = cv2.resize(m[:, :-1], (width, width // 2), interpolation=cv2.INTER_AREA)
    return np.concatenate([small, small[:, :1]], axis=1)


def globe(img, cx, cy, R, lat0, lon0, spin, light):
    """Orthographic NASA-mapped globe. lat0/lon0: the point facing the viewer (deg); spin: the Earth turned east (deg)."""
    ss = 2
    ext = R * 1.09 + 3
    x0, x1 = max(0, int(cx - ext)), min(W, int(cx + ext) + 2)
    y0, y1 = max(0, int(cy - ext)), min(H, int(cy + ext) + 2)
    xs = (x0 + (np.arange((x1 - x0) * ss, dtype=np.float32) + 0.5) / ss - cx) / R
    ys = -(y0 + (np.arange((y1 - y0) * ss, dtype=np.float32) + 0.5) / ss - cy) / R
    X, Y = np.meshgrid(xs, ys)
    r = np.sqrt(X * X + Y * Y)
    Z = np.sqrt(np.clip(1 - r * r, 0, 1))
    la, lo = math.radians(lat0), math.radians(lon0)
    f = (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))
    u = (-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la))
    rt = (-math.sin(lo), math.cos(lo), 0.0)
    ex = X * rt[0] + Y * u[0] + Z * f[0]
    ey = X * rt[1] + Y * u[1] + Z * f[1]
    ez = X * rt[2] + Y * u[2] + Z * f[2]
    lat = np.arcsin(np.clip(ez, -1, 1))
    lon = np.arctan2(ey, ex) - math.radians(spin)
    width = int(min(3840, max(1536, (2 * math.pi * R * 1.25) // 256 * 256)))
    m = _map_level(width)
    mh, mw = m.shape[0], m.shape[1] - 1
    mx = np.mod((lon / (2 * math.pi) + 0.5) * mw - 0.5, mw).astype(np.float32)
    my = np.clip((0.5 - lat / math.pi) * mh - 0.5, 0, mh - 1.001).astype(np.float32)
    tex = cv2.remap(m, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    day, water = tex[..., :3], tex[..., 3]
    day = np.clip(day, 0, 1) ** 0.88 * 1.10
    day = day + water[..., None] * np.array((0.000, 0.020, 0.055), np.float32)
    s = unit(light).astype(np.float32)
    ndl = X * s[0] + Y * s[1] + Z * s[2]
    lit = smooth(-0.16, 0.30, ndl) * (0.30 + 0.78 * np.clip(ndl, 0, 1) ** 0.8)
    col = day * lit[..., None] + day * np.array((0.035, 0.050, 0.085), np.float32) + np.array((0.006, 0.010, 0.022), np.float32)
    hv = unit(s + np.array((0, 0, 1.0), np.float32)).astype(np.float32)
    spec = np.clip(X * hv[0] + Y * hv[1] + Z * hv[2], 0, 1) ** 40 * water * smooth(0.0, 0.3, ndl)
    col = col + spec[..., None] * np.array((0.20, 0.24, 0.26), np.float32)
    day_side = smooth(-0.25, 0.45, ndl)
    haze = ((1 - Z) ** 2.4 * (0.10 + 0.80 * day_side))[..., None]
    col = col * (1 - haze) + np.array((0.36, 0.60, 0.98), np.float32) * haze
    edge = np.clip((1.0 - r) * R * ss + 0.5, 0, 1)
    halo = np.exp(-np.clip(r - 1, 0, None) / 0.018) * (0.06 + 0.60 * smooth(-0.3, 0.5, ndl / np.maximum(r, 1e-6)))
    halo = np.where(r >= 1, halo, 0)
    a = edge + halo * (1 - edge)
    pm = np.clip(col, 0, 1) * edge[..., None] + np.array((0.30, 0.55, 0.95), np.float32) * (halo * (1 - edge))[..., None]
    both = np.dstack([pm, a]).astype(np.float32)
    both = cv2.resize(both, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - both[..., 3:]) + both[..., :3]


def ball(img, cx, cy, R, base, light, alpha=1.0):
    """A plain lit disc (the Moon): no surface detail."""
    if alpha <= 0.003:
        return
    x0, x1, y0, y1 = int(cx - R - 3), int(cx + R + 4), int(cy - R - 3), int(cy + R + 4)
    x0, x1, y0, y1 = max(0, x0), min(W, x1), max(0, y0), min(H, y1)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X, Y = (xx + 0.5 - cx) / R, -(yy + 0.5 - cy) / R
    r = np.sqrt(X * X + Y * Y)
    Z = np.sqrt(np.clip(1 - r * r, 0, 1))
    s = unit(light).astype(np.float32)
    ndl = X * s[0] + Y * s[1] + Z * s[2]
    lit = smooth(-0.2, 0.5, ndl) * (0.3 + 0.7 * np.clip(ndl, 0, 1))
    col = np.clip(np.array(base, np.float32) * ((0.09 + 0.98 * lit) * (0.82 + 0.18 * Z))[..., None], 0, 1)
    a = (np.clip((1 - r) * R + 0.5, 0, 1) * alpha)[..., None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + col * a


# ------------------------------------------------------------------ lines
def _mask_box(pts, pad):
    pts = np.asarray(pts, np.float64)
    x0, y0 = np.floor(pts.min(0) - pad).astype(int)
    x1, y1 = np.ceil(pts.max(0) + pad).astype(int) + 1
    return max(0, x0), max(0, y0), min(W, x1), min(H, y1)


def composite(img, mask, box, colour, alpha):
    x0, y0, x1, y1 = box
    a = (mask.astype(np.float32) / 255.0 * alpha)[..., None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + np.array(colour, np.float32) * a


def stroke(img, runs, width, colour, alpha=1.0, glow=0.0):
    """Anti-aliased polylines; `runs` is a list of point lists. Drawn at 4x in their own box, then reduced."""
    runs = [r for r in runs if len(r) > 1]
    if not runs or alpha <= 0.003:
        return
    allp = np.concatenate([np.asarray(r, np.float64) for r in runs])
    pad = width + (22 if glow else 4)
    box = _mask_box(allp, pad)
    x0, y0, x1, y1 = box
    if x1 <= x0 or y1 <= y0:
        return
    k = 4
    big = np.zeros(((y1 - y0) * k, (x1 - x0) * k), np.uint8)
    for r in runs:
        p = np.round((np.asarray(r, np.float64) - (x0, y0)) * k * 16).astype(np.int32)
        cv2.polylines(big, [p], False, 255, max(1, int(round(width * k))), cv2.LINE_AA, 4)
    m = cv2.resize(big, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    if glow:
        composite(img, cv2.GaussianBlur(m, (0, 0), 6), box, colour, alpha * glow)
    composite(img, m, box, colour, alpha)


def fill(img, pts, colour, alpha=1.0, holes=()):
    if alpha <= 0.003:
        return
    box = _mask_box(pts, 2)
    x0, y0, x1, y1 = box
    k = 4
    big = np.zeros(((y1 - y0) * k, (x1 - x0) * k), np.uint8)
    cv2.fillPoly(big, [np.round((np.asarray(pts) - (x0, y0)) * k * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    for hc, hr in holes:
        cv2.circle(big, (int(round((hc[0] - x0) * k)), int(round((hc[1] - y0) * k))), int(round(hr * k)), 0, -1, cv2.LINE_AA)
    composite(img, cv2.resize(big, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA), box, colour, alpha)


def arrow(img, pts, width, colour, alpha=1.0, head=None, glow=0.35):
    if len(pts) < 2 or alpha <= 0.003:
        return
    head = head or width * 3.4
    p = np.asarray(pts, np.float64)
    d = unit(p[-1] - p[-2])
    n = np.array((-d[1], d[0]))
    tip = p[-1] + d * head * 0.75
    stroke(img, [p], width, colour, alpha, glow)
    fill(img, [tip, p[-1] - d * head * 0.35 + n * head * 0.55, p[-1] - d * head * 0.35 - n * head * 0.55], colour, alpha)


def disc(img, c, r, colour, alpha=1.0, glow=0.0):
    if alpha <= 0.003:
        return
    if glow:
        x0, y0, x1, y1 = _mask_box([c], r * 4)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.sqrt((xx + 0.5 - c[0]) ** 2 + (yy + 0.5 - c[1]) ** 2)
        a = (np.exp(-np.clip(d - r, 0, None) / (r * 0.9)) * glow * alpha)[..., None]
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + np.array(colour, np.float32) * a
    pts = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
    fill(img, pts, colour, alpha)


def dashes(pts, on, off, phase=0.0):
    """Cut a polyline into dashes of `on` px with `off` px gaps."""
    p = np.asarray(pts, np.float64)
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    total, step, out = s[-1], on + off, []
    a = -step + (phase % step)
    while a < total:
        lo, hi = max(a, 0), min(a + on, total)
        if hi - lo > 1.0:
            t = np.linspace(lo, hi, max(3, int((hi - lo) / 4)))
            out.append(np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1))
        a += step
    return out


# ------------------------------------------------------------------ type
FONTS = {"r": "Inter-Regular.otf", "m": "Inter-Medium.otf", "s": "Inter-SemiBold.otf", "b": "InterDisplay-Bold.otf"}


@lru_cache(maxsize=32)
def font(face, px):
    return ImageFont.truetype("/usr/share/fonts/opentype/inter/" + FONTS[face], px)


def width_of(s, face, px):
    return font(face, px).getlength(s)


@lru_cache(maxsize=512)
def _sprite(s, face, px):
    f = font(face, px)
    l, t, r, b = f.getbbox(s, anchor="ls")
    pad = 8
    im = Image.new("L", (int(r - l) + 2 * pad, int(b - t) + 2 * pad), 0)
    ImageDraw.Draw(im).text((pad - l, pad - t), s, font=f, fill=255, anchor="ls")
    return np.asarray(im, np.float32) / 255.0, int(l) - pad, int(t) - pad


def text(img, s, x, y, px, colour=INK, alpha=1.0, face="m", align="left", shadow=0.85):
    """Text with its left (or right / centre) baseline at (x, y); a soft dark shadow keeps it readable over a picture."""
    if alpha <= 0.003:
        return
    m, dx, dy = _sprite(s, face, px)
    if align != "left":
        w = width_of(s, face, px)
        x -= w if align == "right" else w / 2
    x0, y0 = int(round(x)) + dx, int(round(y)) + dy
    h, w = m.shape
    if x0 < 0 or y0 < 0 or x0 + w > W or y0 + h > H:
        raise SystemExit(f"REFUSED: text off the frame: {s!r} {x0},{y0},{w},{h}")
    if x0 + w > 1752 and y0 < 168 and x0 < 1880:
        raise SystemExit(f"REFUSED: text under the emblem: {s!r}")
    roi = img[y0:y0 + h, x0:x0 + w]
    if shadow:
        sh = np.clip(cv2.GaussianBlur(m, (0, 0), 5) * 1.6, 0, 1)[..., None] * shadow * alpha
        roi *= 1 - sh
    a = (m * alpha)[..., None]
    roi *= 1 - a
    roi += np.array(colour, np.float32) * a


def tag(img, s):
    f = font("m", 56 if len(s) < 8 else 52)
    right = 136 + f.getlength(s) + 30
    box = (110, 67, int(right), 150)
    k = 3
    big = Image.new("RGBA", ((box[2] - box[0]) * k, (box[3] - box[1]) * k), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle([1, 1, big.width - 2, big.height - 2], 14 * k, fill=(16, 24, 34, 255),
                                          outline=(106, 115, 131, 255), width=2 * k)
    a = np.asarray(big.resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS), np.float32) / 255.0
    roi = img[box[1]:box[3], box[0]:box[2]]
    roi[:] = roi * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]
    text(img, s, 136, 128 if len(s) < 8 else 127, 56 if len(s) < 8 else 52, INK, shadow=0)


def words(img, s, x, y, px, t, t0, step=0.13, colour=INK, face="m", alpha=1.0, amber=None):
    """The line word by word from t0. amber=(word, time) turns that word amber."""
    cur = x
    for i, w in enumerate(s.split(" ")):
        a = ease(t, t0 + i * step, t0 + i * step + 0.3) * alpha
        c = colour
        if amber and w == amber[0]:
            u = ease(t, amber[1], amber[1] + 0.3)
            c = tuple(lerp(np.array(colour), np.array(AMBER), u))
        text(img, w, cur, y, px, c, a, face)
        cur += width_of(w + " ", face, px)
    return cur


# ------------------------------------------------------------------ the shared framing
C, R = (1130.0, 562.0), 232.0              # the globe of 48, 49 and 50
LAT_EQ = 24.0                              # view latitude of 49 and 50
LON0 = 5.0                                 # meridian facing the viewer (the marked spot)
L48 = unit((-0.22, 0.42, 0.88))
L50 = unit((-0.74, 0.40, 0.56))
ORBIT = 640.0 / R                          # satellite ring radius in Earth radii (compressed: "not to scale")


def proj(lon, rad, lat0, c=C, Rg=R):
    """Screen point and depth of a point of the equatorial plane at longitude `lon`, `rad` Earth radii from the centre."""
    d, la = math.radians(lon - LON0), math.radians(lat0)
    x, y, z = rad * math.sin(d), -rad * math.sin(la) * math.cos(d), rad * math.cos(la) * math.cos(d)
    return (c[0] + Rg * x, c[1] - Rg * y), z, math.hypot(x, y)


def visible_runs(samples):
    """samples: [(point, depth, radial)] -> runs not hidden behind the globe."""
    runs, cur = [], []
    for p, z, r in samples:
        if z < 0 and r < 1.0:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1:
        runs.append(cur)
    return runs


# ------------------------------------------------------------------ shot 48: the Moon and the reversed tides
def shot48(i):
    t = i / FPS
    img = ground()
    u = ease(t, 0.0, 1.5)                                  # from shot 47's Earth (left, larger) to this framing
    cx, cy = lerp(570.0, C[0], u), lerp(540.0, C[1], u)
    Rg = lerp(250.0, R - 14.0, u) + 14.0 * clamp((t - 1.5) / ((FRAMES[48] - 1) / FPS - 1.5))   # a slow approach
    moon_r0, moon_r1 = 340.0, 300.0
    theta = 125.0 + 15.0 * (t - 3.23)                      # degrees, counterclockwise (eastward seen from the north)
    step = ease(t, 9.11, 10.6)
    rm = lerp(moon_r0, moon_r1, step)
    orbit_a = ease(t, 0.3, 1.5)

    def pol(r, ang, c=(cx, cy)):
        a = math.radians(ang)
        return (c[0] + r * math.cos(a), c[1] - r * math.sin(a))

    ring = [pol(moon_r0, a) for a in np.linspace(0, 360, 361)]
    stroke(img, dashes(ring, 16, 14, phase=34 * t), 3.0, NOTE, 0.62 * orbit_a)     # the dashes run the Moon's way
    if step > 0:
        ring1 = [pol(rm, a) for a in np.linspace(0, 360, 361)]
        stroke(img, [ring1], 2.0, INK, 0.30 * step)
    bul = ease(t, 6.5, 7.6)
    lag = 30.0                                             # the lag, exaggerated and labelled so
    axis = theta - lag
    if bul > 0:
        A, B = Rg * (1 + 0.14 * bul), Rg * (1 + 0.012 * bul)
        ca, sa = math.cos(math.radians(axis)), math.sin(math.radians(axis))
        ell = []
        for a in np.linspace(0, 2 * math.pi, 241):
            ex, ey = A * math.cos(a), B * math.sin(a)
            ell.append((cx + ex * ca - ey * sa, cy - (ex * sa + ey * ca)))
        fill(img, ell, (0.16, 0.44, 0.74), 0.78 * bul, holes=[((cx, cy), Rg)])
        stroke(img, [ell], 3.4, (0.62, 0.82, 0.98), 0.95 * bul)
    globe(img, cx, cy, Rg, 90.0, LON0, 0.0, L48)
    if bul > 0:                                            # the angle between the Moon's direction and the bulge axis
        arc = [pol(Rg * 1.0, a) for a in np.linspace(axis, theta, 30)]
        out = [pol(Rg * 1.30, a) for a in np.linspace(theta, axis, 30)]
        fill(img, arc + out, AMBER, 0.20 * bul)
        for ang in (axis, theta):
            stroke(img, dashes([pol(Rg * 0.12, ang), pol(Rg * 1.30, ang)], 12, 8), 3.2, AMBER, 0.95 * bul)
        stroke(img, [out], 3.2, AMBER, 0.9 * bul)
        a_l = ease(t, 6.5, 7.0)
        text(img, "exaggerated", 722, 580, 56, AMBER, a_l, align="right")
    m_a = ease(t, 3.23, 3.7)
    mx, my = pol(rm, theta)
    if m_a > 0:
        fast = ease(t, 4.27, 4.8)
        if fast > 0:                                       # the Moon's motion, ahead of it
            arrow(img, [pol(rm, a) for a in np.linspace(theta + 8, theta + 8 + 24 * fast, 30)], 6.0, SKY, fast)
        ball(img, mx, my, 32.0, (0.76, 0.74, 0.71), L48, m_a)
    spin = ease(t, 10.67, 12.6)
    if spin > 0:                                           # Earth's spin starting to grow, eastward; no end state
        arrow(img, [pol(Rg * 1.215, a) for a in np.linspace(315, 315 + 16 + 62 * spin, 50)], 8.0, SKY, ease(t, 10.67, 11.1))
    tag(img, "Case 3: no spin left")
    text(img, "direction only, not to scale, no timescale", 136, 214, 48, NOTE)
    text(img, "runs backwards", 136, 336, 66, INK, ease(t, 1.71, 2.1))
    return img


# ------------------------------------------------------------------ 49 and 50: the satellite
def orbit_ring(img, lat0, a_ring, draw=1.0, alpha=1.0, front=None):
    lons = np.linspace(LON0, LON0 + 360 * draw, int(361 * draw) + 2)
    pts = [proj(l, a_ring, lat0) for l in lons]
    far, near = [], []
    for p in pts:
        (far if p[1] < 0 else near).append(p)
    for run in visible_runs(pts):
        stroke(img, [run], 2.6, NOTE, 0.45 * alpha)
    near_runs, cur = [], []
    for p, z, r in pts:
        if z >= 0:
            cur.append(p)
        elif cur:
            near_runs.append(cur)
            cur = []
    near_runs.append(cur)
    stroke(img, near_runs, 4.6, NOTE, 0.80 * alpha)


def sat_icon(img, c, alpha=1.0):
    """A generic thin-line satellite mark: body, two panels, a cyan light. No real craft, no branding."""
    if alpha <= 0.003:
        return
    x, y = c
    disc(img, c, 20, SKY, 0.30 * alpha, glow=0.55)
    for s in (-1, 1):
        px0, px1 = x + s * 17, x + s * 52
        stroke(img, [[(px0, y - 11), (px1, y - 11), (px1, y + 11), (px0, y + 11), (px0, y - 11)]], 3.0, INK, alpha)
        stroke(img, [[((px0 + px1) / 2, y - 11), ((px0 + px1) / 2, y + 11)]], 2.0, INK, alpha)
        stroke(img, [[(x + s * 11, y), (px0, y)]], 3.0, INK, alpha)
    fill(img, [(x - 12, y - 14), (x + 12, y - 14), (x + 12, y + 14), (x - 12, y + 14)], (0.05, 0.09, 0.16), alpha)
    stroke(img, [[(x - 12, y - 14), (x + 12, y - 14), (x + 12, y + 14), (x - 12, y + 14), (x - 12, y - 14)]], 3.0, INK, alpha)
    disc(img, c, 6.5, SKY, alpha)


def tether(img, lon, lat0, alpha, phase=0.0, pulse=None):
    a = [proj(lon, k, lat0) for k in np.linspace(ORBIT - 0.09, 1.0, 80)]
    for run in visible_runs(a):
        stroke(img, dashes(run, 13, 9, phase), 3.0, INK, 0.9 * alpha)
    if pulse is not None:                                  # a signal running down to the spot
        p, z, r = proj(lon, lerp(ORBIT - 0.09, 1.0, pulse), lat0)
        if not (z < 0 and r < 1):
            disc(img, p, 7, SKY, alpha * math.sin(math.pi * pulse) ** 0.5, glow=0.6)


def spot_mark(img, lon, lat0, alpha, lit=1.0):
    p, z, _ = proj(lon, 1.0, lat0)
    if z <= 0:
        return
    stroke(img, [[(p[0] + 15 * math.cos(a), p[1] + 15 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 50)]], 7.0,
           (0.02, 0.04, 0.08), alpha * 0.9)
    stroke(img, [[(p[0] + 15 * math.cos(a), p[1] + 15 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 50)]], 3.6, INK, alpha)
    disc(img, p, 5.5, SKY, alpha * lit)


def not_to_scale(img, alpha):
    text(img, "not to scale", 1800, 918, 48, NOTE, alpha, align="right")


def shot49(i):
    t = i / FPS
    n = FRAMES[49]
    img = ground(drift=34.0 * t)                           # the view turns with the ground: only the stars go by
    u = ease(t, 0.0, 1.7)
    lat0 = lerp(90.0, LAT_EQ, u)                           # from shot 48's view over the pole down to the equator
    light = unit((1 - i / (n - 1)) * L48 + (i / (n - 1)) * L50)
    globe(img, C[0], C[1], R, lat0, LON0, 0.0, light)
    d = ease(t, 1.2, 2.6)
    if d > 0:
        orbit_ring(img, lat0, lerp(1.75, ORBIT, ease(t, 1.2, 2.4)), draw=d)
    sat_a = ease(t, 4.0, 4.5)
    if sat_a > 0:
        spot_mark(img, LON0, lat0, sat_a)
        hov = ease(t, 4.4, 5.2)
        if hov > 0:
            tether(img, LON0, lat0, hov, phase=26 * t, pulse=((t - 4.4) / 1.5) % 1.0)
        sat_icon(img, proj(LON0, ORBIT, lat0)[0], sat_a)
    tag(img, "Today")
    text(img, "The satellites", 136, 252, 66, INK, ease(t, 0.15, 0.55))
    text(img, "altitude 35,786 km", C[0], 246, 56, INK, ease(t, 2.4, 2.8), align="centre")
    a = ease(t, 5.6, 6.0)
    text(img, "hovers over", 136, 826, 60, INK, a)
    text(img, "one spot", 136, 902, 60, INK, a)
    not_to_scale(img, ease(t, 2.0, 2.5))
    return img


def shot50(i):
    t = i / FPS
    n = FRAMES[50]
    img = ground(drift=34.0 * FRAMES[49] / FPS)            # ground not turning: the stars hold where 49 left them
    globe(img, C[0], C[1], R, LAT_EQ, LON0, 0.0, L50)
    orbit_ring(img, LAT_EQ, ORBIT)
    gone = 360.0 * i / (n - 1)                             # one lap, one rate, back over the start on the last frame
    lon = LON0 + gone
    for plon in (-75.0, -45.0, -15.0):                     # the marked places light as the satellite passes over them
        a = ease(t, 10.4, 10.9)
        if a > 0:
            want = (plon - LON0) % 360
            lit = ease(gone, want - 8, want + 2)
            p, z, _ = proj(plon, 1.0, LAT_EQ)
            disc(img, p, 11 + 2 * lit, (0.02, 0.04, 0.08), a)
            disc(img, p, 8 + 2 * lit, tuple(lerp(np.array(NOTE), np.array(SKY), lit)), a, glow=0.75 * lit)
    spot_mark(img, LON0, LAT_EQ, 1.0, lit=1.0)
    tether(img, lon, LAT_EQ, 0.9)
    span = min(48.0, gone)
    if span > 2:
        for k in range(6):                                 # trail behind the satellite
            seg = [proj(l, ORBIT, LAT_EQ)[0] for l in np.linspace(lon - span * (6 - k) / 6, lon - span * (5 - k) / 6, 12)]
            stroke(img, [seg], 4.0 + k * 0.9, SKY, 0.16 + 0.15 * k, glow=0.3)
    sat = proj(lon, ORBIT, LAT_EQ)[0]
    head = [proj(l, ORBIT, LAT_EQ)[0] for l in np.linspace(lon + 7, lon + 12, 8)]
    arrow(img, head, 5.0, SKY, 1.0, head=26, glow=0.0)
    sat_icon(img, sat)
    tag(img, "Case 3: no spin left")
    a = ease(t, 0.0, 0.4) * (1 - ease(t, 7.3, 7.7))
    text(img, "Kepler's third law", 136, 252, 66, INK, a)
    text(img, "period depends on size", 136, 326, 52, NOTE, ease(t, 2.4, 2.8) * (1 - ease(t, 7.3, 7.7)))
    g = ease(t, 5.2, 5.6)
    text(img, "ground:", 136, 826, 60, INK, g)
    text(img, "not turning", 136, 902, 60, INK, g)
    c = ease(t, 8.8, 9.2)
    if c > 0:                                              # the lap clock: the dial fills as the lap is made
        label = "23 h 56 min"
        text(img, label, 1800, 262, 84, INK, c, face="b", align="right")
        gx = 1800 - width_of(label, "b", 84) - 58
        ringpts = lambda a0, a1: [(gx + 27 * math.sin(a), 232 - 27 * math.cos(a)) for a in np.linspace(a0, a1, 90)]
        stroke(img, [ringpts(0, 2 * math.pi)], 5.0, NOTE, 0.35 * c)
        if gone > 2:
            stroke(img, [ringpts(0, math.radians(gone))], 7.0, SKY, c)
    h = ease(t, 14.0, 14.25)
    if h > 0:
        text(img, "hovering", 136, 262, 76, INK, h)
        w = width_of("hovering", "m", 76)
        s = ease(t, 14.0, 14.45)
        stroke(img, [[(128, 236), (128 + (w + 16) * s, 236)]], 9.0, AMBER, h)
    not_to_scale(img, 1.0)
    return img


# ------------------------------------------------------------------ 51 and 52: the large globe
BIG_C, BIG_R, BIG_LAT = (1392.0, 602.0), 486.0, 16.0
LBIG = unit((0.93, 0.24, 0.27))
SPIN_RATE = 8.0                                            # degrees a second on screen (today), eastward
STOP0, STOP1 = 0.4, 4.6                                    # shot 52: the spin is taken away over these seconds


def spin51(t):
    """Degrees turned by time t of shot 51: the rate rises over the first two seconds."""
    if t < 2.0:
        u = t / 2.0
        return SPIN_RATE * 2.0 * (u ** 3 - u ** 4 / 2)
    return SPIN_RATE * (1.0 + (t - 2.0))


def spin52(t):
    """(angle added after shot 51, rate as a share of today's): constant, then eased to nothing."""
    if t <= STOP0:
        return SPIN_RATE * t, 1.0
    D = STOP1 - STOP0
    u = clamp((t - STOP0) / D)
    return SPIN_RATE * (STOP0 + D * (u - u ** 3 + u ** 4 / 2)), 1 - u * u * (3 - 2 * u)


def scrim(img, alpha=0.55):
    x = np.linspace(0, W - 1, W, dtype=np.float32)
    a = (alpha * (1 - smooth(820.0, 1240.0, x)))[None, :, None]
    img *= 1 - a


def spin_arrow(img, cx, cy, Rg, lat0, amount, alpha, phase):
    """An eastward arrow round the equator, in front of the globe; `amount` shortens it as the spin goes."""
    if alpha <= 0.003 or amount <= 0.02:
        return
    lons = np.linspace(-31, -31 + 86 * amount, 80)
    pts = [proj(LON0 + l, 1.075, lat0, (cx, cy), Rg)[0] for l in lons]
    stroke(img, [pts], 9.0, SKY, 0.45 * alpha, glow=0.4)
    stroke(img, dashes(pts, 34, 26, phase), 9.0, SKY, alpha)
    arrow(img, pts[-6:], 9.0, SKY, alpha, head=36, glow=0.0)


def big_scene(img, spin, lat0, cx, cy, Rg, light):
    globe(img, cx, cy, Rg, lat0, LON0, spin, light)
    return img


def shot51(i):
    t = i / FPS
    img = ground(drift=34.0 * FRAMES[49] / FPS)
    u = ease(t, 0.0, 2.0)
    cx, cy, Rg = lerp(C[0], BIG_C[0], u), lerp(C[1], BIG_C[1], u), lerp(R, BIG_R, u)
    lat0 = lerp(LAT_EQ, BIG_LAT, u)
    light = unit((1 - u) * L50 + u * LBIG)
    big_scene(img, spin51(t), lat0, cx, cy, Rg, light)
    gone = 1 - ease(t, 0.0, 0.5)                           # shot 50's ring leaves as the globe comes forward
    if gone > 0:
        orbit_ring(img, lat0, ORBIT, alpha=gone)
        sat_icon(img, proj(LON0, ORBIT, lat0)[0], gone)
    a = ease(t, 3.1, 3.7)
    spin_arrow(img, cx, cy, Rg, lat0, ease(t, 3.1, 4.6), a, 60 * t)
    scrim(img, 0.55 * u)
    tag(img, "Today")
    words(img, "Could anything really do this?", 136, 262, 64, t, 0.0, 0.16)
    words(img, "the energy in Earth's spin", 136, 366, 56, t, 3.08, 0.2, NOTE)
    e = ease(t, 5.16, 5.6)
    if e > 0:
        x = 136
        text(img, "2.14 \u00d7 10", x, 545, 138, INK, e, face="b")
        x += width_of("2.14 \u00d7 10", "b", 138) + 6
        text(img, "29", x, 484, 74, INK, e, face="b")
        x += width_of("29", "b", 74) + 16
        text(img, "J", x, 545, 76, INK, e)
        x += width_of("J", "m", 76) + 32
        text(img, "=", x, 545, 120, AMBER, ease(t, 8.76, 9.1), face="b")
    y = ease(t, 9.76, 10.2)
    if y > 0:
        x = 136
        text(img, "roughly", x, 708, 62, AMBER, y)
        x += width_of("roughly ", "m", 62)
        text(img, "360", x, 708, 150, AMBER, y, face="b")
        x += width_of("360", "b", 150) + 18
        text(img, "million years", x, 708, 62, AMBER, y)
    words(img, "of the world's total energy supply", 136, 808, 56, t, 12.36, 0.12)
    words(img, "at the 2024 rate", 136, 884, 56, t, 13.72, 0.12, NOTE)
    return img


def shot52(i):
    t = i / FPS
    img = ground(drift=34.0 * FRAMES[49] / FPS + 3.0 * t)
    base = spin51((FRAMES[51] - 1) / FPS) + SPIN_RATE / FPS
    add, rate = spin52(t)
    k = 1.0 + 0.035 * i / (FRAMES[52] - 1)                 # a slow push, so the picture still lives once it is still
    Rg = BIG_R * k
    big_scene(img, base + add, BIG_LAT, BIG_C[0], BIG_C[1], Rg, LBIG)
    spin_arrow(img, BIG_C[0], BIG_C[1], Rg, BIG_LAT, rate, clamp(rate * 1.6), 60 * (add + base) / SPIN_RATE)
    scrim(img, 0.55)
    tag(img, "Case 3: no spin left")
    one = 1 - ease(t, 5.4, 5.65)
    if one > 0:
        words(img, "To stop the whole planet", 136, 430, 62, t, 0.2, 0.14, alpha=one)
        words(img, "something outside Earth", 136, 536, 62, t, 1.96, 0.18, alpha=one)
        words(img, "would have to take that spin away", 136, 642, 62, t, 3.88, 0.14, alpha=one)
    if t > 5.6:
        words(img, "This film does not claim", 136, 488, 70, t, 5.68, 0.22, amber=("claim", 6.88))
        words(img, "any way to make it happen", 136, 596, 70, t, 6.95, 0.17)
    return img


SHOTS = {48: shot48, 49: shot49, 50: shot50, 51: shot51, 52: shot52}


# ------------------------------------------------------------------ output
def frame(n, i):
    img = SHOTS[n](i) * _vignette()
    rng = np.random.default_rng([2126, n, i])              # one level of dither, so the dark gradients do not band
    return np.clip(img * 255.0 + rng.random((H, W, 1), dtype=np.float32) - 0.5 + 0.5, 0, 255).astype(np.uint8)


def _one(job):
    return frame(*job).tobytes()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv):
    n, mode, out = int(argv[0]), argv[1], Path(argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    _maps()
    if mode == "--stills":
        for i in map(int, argv[3:]):
            Image.fromarray(frame(n, i)).save(out / f"shot-{n:02d}-f{i:04d}.png")
        return 0
    nf = FRAMES[n]
    path = out / f"shot-{n:02d}-finished.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
                           str(FPS), "-i", "-", "-frames:v", str(nf), *ENC, "-r", str(FPS), "-movflags", "+faststart",
                           str(path)], stdin=subprocess.PIPE)
    with multiprocessing.get_context("fork").Pool(int(os.environ.get("REV_V21_WORKERS", "2"))) as pool:
        for b in pool.imap(_one, [(n, i) for i in range(nf)], chunksize=2):
            ff.stdin.write(b)
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ffmpeg failed")
    man = {"shot": n, "clip": path.name, "clip_sha256": sha(path), "bytes": path.stat().st_size, "frames": nf, "fps": FPS,
           "size": [W, H], "maps": {k: {"file": str(p.relative_to(ROOT)), "sha256": sha(p), "row": why} for k, (p, why) in MAPS.items()},
           "code": {str(Path(__file__).resolve().relative_to(ROOT)): sha(__file__)}, "state": "maker's build; not accepted"}
    (out / f"shot-{n:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(n, man["clip_sha256"], nf, man["bytes"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
