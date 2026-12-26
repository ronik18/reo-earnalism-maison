#!/usr/bin/env python3
"""Earth version 7 second pass, lane C: the one look (globe, black star field, type) for every lane C shot.

The globe follows shots 59 and 61 (composite-master-v19): the film's day map, its cleared cloud map, muted saturation, a
thin blue rim, no clipped white cap, one sun direction, black sky with faint invented stars.  Type, boxes and lines are
copied from rev_v22c.py (master-v22c, first pass) and keep its title-safe and emblem refusal.  Maker's code: nothing is
accepted here.  Run with python -B.
"""
import hashlib
import math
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
MEDIA = EARTH / "media"
W, H, FPS = 1920, 1080, 24
sys.path.insert(0, str(ROOT / "skills/earnalism-audiovisual/software/eav"))
import rightsintake  # noqa: E402

FILES = {"day": MEDIA / "diagram-master-v20b/input-day-3840.png",
         "water": MEDIA / "diagram-master-v20b/input-water-mask.png",
         "cloud": MEDIA / "diagram-master-v20b/input-cloud-cover-2048.png",
         "night": MEDIA / "nasa-night-lights-2012/night_3840-v15.png",
         "moon": MEDIA / "diagram-master-v21b/input-moon-colour-4k.tif",
         "moonh": MEDIA / "diagram-master-v21b/input-moon-height-4ppd.tif"}
FONTS = {"r": "Inter-Regular.otf", "m": "Inter-Medium.otf", "s": "Inter-SemiBold.otf", "b": "InterDisplay-Bold.otf"}
USED = set()


def need(*keys):
    """Rights first (LR-052): every third-party file is cleared in rights/assets.json before it is read."""
    files = [FILES[k] if k in FILES else EARTH / "rights/fonts" / FONTS[k] for k in keys]
    rightsintake.require(EARTH / "rights/assets.json", files)
    USED.update(files)
    return files[0] if len(files) == 1 else files


def rgb(s):
    return tuple(int(s[i:i + 2], 16) / 255.0 for i in (1, 3, 5))


def c8(r, g, b):
    return (r / 255.0, g / 255.0, b / 255.0)


INK, NOTE, SKY, AMBER = rgb("#F3EFE6"), rgb("#C8CFDA"), rgb("#5BB8F0"), rgb("#F0A830")
PANEL, EDGE = c8(16, 24, 34), c8(106, 115, 131)


def clamp(x, a=0.0, b=1.0):
    return min(max(x, a), b)


def ease(t, t0, t1):
    u = clamp((t - t0) / (t1 - t0))
    return u * u * (3 - 2 * u)


def fr(i, f0, n=8):
    """0..1 over n frames from frame f0."""
    u = clamp((i - f0) / n)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def smooth(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def unit(v):
    v = np.asarray(v, np.float64)
    return v / np.linalg.norm(v)


# ------------------------------------------------------------------ the sky: black, faint invented stars (no constellation)
def _stars():
    rng = np.random.default_rng(304)
    n = 210
    return np.stack([rng.uniform(0, W, n), rng.uniform(0, H, n), rng.uniform(0, 1, n) ** 2.6, rng.uniform(0.7, 1.5, n)], 1)


STARS = _stars()


@lru_cache(maxsize=1)
def _sky():
    img = np.zeros((H, W, 3), np.float32)
    tint = np.array(rgb("#DDE6F5"), np.float32)
    for x, y, b, r in STARS:
        x0, y0 = int(x) - 3, int(y) - 3
        if x0 < 0 or y0 < 0 or x0 + 7 > W or y0 + 7 > H:
            continue
        yy, xx = np.mgrid[y0:y0 + 7, x0:x0 + 7].astype(np.float32)
        a = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (r * r * 0.5))[..., None] * (0.07 + 0.42 * b)
        img[y0:y0 + 7, x0:x0 + 7] = img[y0:y0 + 7, x0:x0 + 7] * (1 - a) + tint * a
    return img


def sky(drift=0.0):
    """The star field; drift in px moves it sideways, wrapping (a view that turns with the ground)."""
    s = _sky()
    if not drift:
        return s.copy()
    k = int(math.floor(drift))
    f = np.float32(drift - k)
    return np.roll(s, -k, axis=1) * (1 - f) + np.roll(s, -k - 1, axis=1) * f


# ------------------------------------------------------------------ maps
def _png(key, mode="RGB"):
    Image.MAX_IMAGE_PIXELS = None
    return np.asarray(Image.open(need(key)).convert(mode), np.float32) / 255.0


@lru_cache(maxsize=1)
def _maps():
    day = _png("day")
    size = (day.shape[1], day.shape[0])
    water = np.asarray(Image.open(need("water")).convert("L").resize(size, Image.BOX), np.float32) / 255.0
    cloud = np.asarray(Image.open(need("cloud")).convert("L").resize(size, Image.BICUBIC), np.float32) / 255.0
    night = np.asarray(Image.open(need("night")).convert("RGB").resize(size, Image.LANCZOS), np.float32) / 255.0
    return [day, water, cloud, night]


@lru_cache(maxsize=8)
def _level(width):
    """The maps at about `width` px, seam column appended."""
    out = []
    for m in _maps():
        s = m if width >= m.shape[1] - 1 else cv2.resize(m, (width, width // 2), interpolation=cv2.INTER_AREA)
        out.append(np.concatenate([s, s[:, :1]], axis=1).astype(np.float32))
    return out


def _sample(width, lon, lat, which):
    m = _level(width)[which]
    mh, mw = m.shape[0], m.shape[1] - 1
    mx = np.mod((lon / (2 * math.pi) + 0.5) * mw - 0.5, mw).astype(np.float32)
    my = np.clip((0.5 - lat / math.pi) * mh - 0.5, 0, mh - 1.001).astype(np.float32)
    return cv2.remap(m, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def surface(day, water, cloud):
    """Map colours graded to the look of shots 59 and 61: muted land, very dark sea, grey-white cloud (never clipped)."""
    lum = day @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    land = lum[..., None] + (day - lum[..., None]) * 0.80
    land = np.clip(land, 0, 1) ** 1.08 * np.array((0.93, 0.87, 0.82), np.float32)
    sea = np.array(c8(12, 20, 34), np.float32) + (day - np.array(c8(10, 30, 62), np.float32)) * 0.22
    col = land * (1 - water[..., None]) + np.clip(sea, 0, 1) * water[..., None]
    ice = np.clip((lum - 0.30) / 0.45, 0, 1) * water            # sea ice (bright, over water): kept apart from land ice
    col = col * (1 - ice[..., None]) + day * np.array((0.56, 0.63, 0.71), np.float32) * ice[..., None]
    if cloud is not None:
        a = np.clip(cloud, 0, 1)[..., None] ** 0.85 * 0.95
        white = np.array(c8(186, 188, 191), np.float32) + (cloud[..., None] - 0.6) * 0.10
        col = col * (1 - a) + white * a
    return col


def globe(img, cx, cy, R, lat0, lon0, spin=0.0, sun=(0.45, 0.28, 0.85), clouds=1.0, flat=1.0, roll=0.0, night=None,
          gain=1.06, lift=0.0, alpha=1.0):
    """Orthographic NASA-mapped globe.  lat0/lon0: the point facing the viewer (deg); spin: the Earth turned east (deg);
    sun: in view axes (x right, y up, z to the viewer); roll: the north pole tipped clockwise (deg); clouds: opacity of the
    cloud map, which turns with the ground; night: (lights gain, night floor) for the day-night composite; lift: extra
    light everywhere (a plate "lightened", said on screen)."""
    got = _globe_patch(float(cx), float(cy), float(R), float(lat0), float(lon0), float(spin), tuple(float(v) for v in sun),
                       float(clouds), float(flat), float(roll), None if night is None else tuple(night), float(gain),
                       float(lift))
    if got is None:
        return
    x0, y0, x1, y1, both = got
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - both[..., 3:] * alpha) + both[..., :3] * alpha


@lru_cache(maxsize=2)                                   # a globe that does not move is computed once per worker
def _globe_patch(cx, cy, R, lat0, lon0, spin, sun, clouds, flat, roll, night, gain, lift):
    ss = 2 if R < 800 else 1
    ext = R * 1.035 + 4
    x0, x1 = max(0, int(cx - ext)), min(W, int(cx + ext) + 2)
    y0, y1 = max(0, int(cy - ext)), min(H, int(cy + ext) + 2)
    if x1 <= x0 or y1 <= y0:
        return None
    xs = (x0 + (np.arange((x1 - x0) * ss, dtype=np.float32) + 0.5) / ss - cx) / R
    ys = -(y0 + (np.arange((y1 - y0) * ss, dtype=np.float32) + 0.5) / ss - cy) / (R * flat)
    X, Y = np.meshgrid(xs, ys)
    r = np.sqrt(X * X + Y * Y)
    Z = np.sqrt(np.clip(1 - r * r, 0, 1))
    k = math.radians(roll)
    Xr, Yr = X * math.cos(k) - Y * math.sin(k), X * math.sin(k) + Y * math.cos(k)
    la, lo = math.radians(lat0), math.radians(lon0)
    f = (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))
    u = (-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la))
    rt = (-math.sin(lo), math.cos(lo), 0.0)
    ex = Xr * rt[0] + Yr * u[0] + Z * f[0]
    ey = Xr * rt[1] + Yr * u[1] + Z * f[1]
    ez = Xr * rt[2] + Yr * u[2] + Z * f[2]
    lat = np.arcsin(np.clip(ez, -1, 1))
    lon = np.arctan2(ey, ex) - math.radians(spin)
    width = int(min(3840, max(1024, (2 * math.pi * R * 1.15) // 256 * 256)))
    day = _sample(width, lon, lat, 0)
    water = _sample(width, lon, lat, 1)
    cl = _sample(width, lon, lat, 2) * clouds if clouds > 0 else None
    col = surface(day, water, cl)
    s = unit(sun).astype(np.float32)
    ndl = X * s[0] + Y * s[1] + Z * s[2]
    lit = smooth(-0.14, 0.34, ndl) * (0.46 + 0.74 * np.clip(ndl, 0, 1) ** 0.70) * gain
    out = col * (lit + lift)[..., None]
    out = out + col * np.array((0.018, 0.026, 0.045), np.float32) + np.array(c8(1, 2, 5), np.float32)
    if night is not None:
        lights_gain, floor = night
        dark = 1 - smooth(-0.12, 0.22, ndl)
        nl = _sample(width, lon, lat, 3)
        # "night side lightened": the land stays readable in the dark half, the sea a little darker
        base = surface(day, water, cl * 0.35 if cl is not None else None)
        out = out + dark[..., None] * floor * base * np.array((0.90, 0.94, 1.02), np.float32)
        lamp = np.clip(nl - 0.10, 0, 1) * np.array((1.0, 0.86, 0.60), np.float32)
        veil = 1 - (0.55 * cl[..., None] if cl is not None else 0.0)
        out = out + dark[..., None] * lamp * lights_gain * veil
    hv = unit(s + np.array((0, 0, 1.0), np.float32)).astype(np.float32)
    spec = np.clip(X * hv[0] + Y * hv[1] + Z * hv[2], 0, 1) ** 36 * water * smooth(0.0, 0.3, ndl)
    if cl is not None:
        spec = spec * (1 - cl)
    out = out + spec[..., None] * np.array((0.040, 0.050, 0.060), np.float32)
    day_side = smooth(-0.25, 0.45, ndl)
    haze = ((1 - Z) ** 3.2 * (0.06 + 0.50 * day_side))[..., None]
    out = out * (1 - haze) + np.array(c8(92, 126, 176), np.float32) * haze
    over = np.clip(out - 0.58, 0, None)                      # a soft shoulder: ice and cloud keep their texture
    out = np.minimum(out, 0.58) + 0.19 * (1 - np.exp(-over / 0.24))
    edge = np.clip((1.0 - r) * R * ss + 0.5, 0, 1)
    # the thin rim: a narrow blue line at the limb and a very short fall-off, brighter on the day side
    rimk = 0.16 + 0.84 * smooth(-0.35, 0.45, ndl / np.maximum(r, 1e-6))
    px = (r - 1) * R
    ring = np.exp(-((px + 0.6) / 1.4) ** 2) * 0.62 * rimk
    out = out * (1 - ring[..., None]) + np.array(c8(84, 128, 190), np.float32) * ring[..., None]
    halo = np.where(r >= 1, np.exp(-np.clip(px, 0, None) / max(2.6, R * 0.0055)) * 0.34 * rimk, 0)
    a = edge + halo * (1 - edge)
    pm = np.clip(out, 0, 0.80) * edge[..., None] + np.array(c8(78, 120, 190), np.float32) * (halo * (1 - edge))[..., None]
    both = np.dstack([pm, a]).astype(np.float32)
    if ss > 1:
        both = cv2.resize(both, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    return x0, y0, x1, y1, both


# ------------------------------------------------------------------ the Moon marker, from the NASA lunar data
@lru_cache(maxsize=1)
def _moon_maps():
    Image.MAX_IMAGE_PIXELS = None
    col = np.asarray(Image.open(need("moon")).convert("RGB"), np.float32) / 255.0
    col = cv2.resize(col, (2048, 1024), interpolation=cv2.INTER_AREA)
    h = cv2.imread(str(need("moonh")), cv2.IMREAD_UNCHANGED).astype(np.float32)
    h = cv2.GaussianBlur(cv2.resize(h, (1440, 720), interpolation=cv2.INTER_AREA), (0, 0), 0.8)
    gy, gx = np.gradient(h)
    scale = 1.0 / (np.percentile(np.abs(gx), 99) + 1e-6)
    return col, (gx * scale).astype(np.float32), (gy * scale).astype(np.float32)


@lru_cache(maxsize=16)
def _moon_sprite(R, sun):
    col, gx, gy = _moon_maps()
    ss = 3
    n = int(2 * (R + 2))
    xs = ((np.arange(n * ss, dtype=np.float32) + 0.5) / ss - n / 2) / R
    X, Y = np.meshgrid(xs, -xs)
    r = np.sqrt(X * X + Y * Y)
    Z = np.sqrt(np.clip(1 - r * r, 0, 1))
    lat = np.arcsin(np.clip(Y, -1, 1))
    lon = np.arctan2(X, np.maximum(Z, 1e-4))

    def samp(m):
        mh, mw = m.shape[0], m.shape[1]
        mx = np.mod((lon / (2 * math.pi) + 0.5) * mw - 0.5, mw).astype(np.float32)
        my = np.clip((0.5 - lat / math.pi) * mh - 0.5, 0, mh - 1.001).astype(np.float32)
        return cv2.remap(m, mx, my, cv2.INTER_AREA if m.ndim == 3 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    c = samp(col)
    bx, by = samp(gx), samp(gy)
    s = unit(sun).astype(np.float32)
    nx, ny, nz = X - 0.35 * bx, Y + 0.35 * by, Z
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    ndl = (nx * s[0] + ny * s[1] + nz * s[2]) / norm
    lit = smooth(-0.10, 0.25, X * s[0] + Y * s[1] + Z * s[2]) * (0.30 + 0.85 * np.clip(ndl, 0, 1))
    out = np.clip(c ** 0.85 * 1.35 * (lit[..., None] + 0.075), 0, 0.85)
    a = np.clip((1 - r) * R * ss + 0.5, 0, 1)
    both = np.dstack([out * a[..., None], a]).astype(np.float32)
    return cv2.resize(both, (n, n), interpolation=cv2.INTER_AREA)


def moon(img, cx, cy, R, sun=(0.75, 0.30, 0.60), alpha=1.0, glow=0.0):
    """The Moon marker: a small render of the NASA LRO colour and height maps, lit from one side (schematic size)."""
    if alpha <= 0.003:
        return
    sp = _moon_sprite(int(round(R)), tuple(round(float(v), 3) for v in sun))
    n = sp.shape[0]
    fx, fy = cx - n / 2, cy - n / 2
    ix, iy = int(math.floor(fx)), int(math.floor(fy))
    mat = np.float32([[1, 0, fx - ix], [0, 1, fy - iy]])
    sp = cv2.warpAffine(sp, mat, (n + 1, n + 1), flags=cv2.INTER_LINEAR)
    x0, y0, x1, y1 = max(0, ix), max(0, iy), min(W, ix + n + 1), min(H, iy + n + 1)
    if x1 <= x0 or y1 <= y0:
        return
    s = sp[y0 - iy:y1 - iy, x0 - ix:x1 - ix]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - s[..., 3:] * alpha) + s[..., :3] * alpha


# ------------------------------------------------------------------ lines and shapes (from rev_v22c.py)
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
    if x1 <= x0 or y1 <= y0:
        return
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


def ellipse(c, a, b, n=241, rot=0.0):
    q = np.linspace(0, 2 * math.pi, n)
    x, y = a * np.cos(q), -b * np.sin(q)
    k = math.radians(rot)
    return np.stack([c[0] + x * math.cos(k) + y * math.sin(k), c[1] - x * math.sin(k) + y * math.cos(k)], 1)


def arc(c, r, a0, a1, n=120):
    """Points of an arc; degrees counterclockwise from screen right."""
    return [(c[0] + r * math.cos(math.radians(a)), c[1] - r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


def disc(img, c, r, colour, alpha=1.0, glow=0.0):
    if alpha <= 0.003:
        return
    if glow:
        x0, y0, x1, y1 = _mask_box([c], r * 4)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.sqrt((xx + 0.5 - c[0]) ** 2 + (yy + 0.5 - c[1]) ** 2)
        fade = np.clip((3.9 * r - d) / (2.4 * r), 0, 1) ** 1.5             # to nothing before the box's edge
        a = (np.exp(-np.clip(d - r, 0, None) / (r * 0.9)) * fade * glow * alpha)[..., None]
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + np.array(colour, np.float32) * a
    pts = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
    fill(img, pts, colour, alpha)


def dashes(pts, on, off, phase=0.0):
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


# ------------------------------------------------------------------ type, with the title-safe and emblem refusal
SAFE = (96, 54, 1824, 1026)
EMBLEM_AREA = (1752, 168)
BOXES, BODIES, BREACH = [], [], []
CTX = {"shot": 0, "frame": 0}


def refuse(msg):
    BREACH.append((CTX["shot"], CTX["frame"], msg))


def inside(what, x0, y0, x1, y1):
    BOXES.append((what, x0, y0, x1, y1))
    why = []
    if x0 < SAFE[0] or y0 < SAFE[1] or x1 > SAFE[2] or y1 > SAFE[3]:
        why.append("leaves title-safe")
    if x1 > EMBLEM_AREA[0] and y0 < EMBLEM_AREA[1]:
        why.append("enters the emblem area")
    if why:
        refuse(f"{what!r} {' and '.join(why)}: ({x0:.0f},{y0:.0f})-({x1:.0f},{y1:.0f})")


def body(what, x0, y0, x1, y1):
    """A moving body (Moon, satellite) that may never cross lettering (LR-064)."""
    BODIES.append((what, x0, y0, x1, y1))


def uncrossed():
    for b, a0, b0, a1, b1 in BODIES:
        for what, x0, y0, x1, y1 in BOXES:
            if a0 < x1 and a1 > x0 and b0 < y1 and b1 > y0:
                refuse(f"the {b} crosses {what!r}")


@lru_cache(maxsize=64)
def font(face, px):
    return ImageFont.truetype(str(need(face)), px)


def width_of(s, face, px):
    return font(face, px).getlength(s)


@lru_cache(maxsize=1024)
def _sprite(s, face, px):
    f = font(face, px)
    l, t, r, b = f.getbbox(s, anchor="ls")
    pad = 10
    im = Image.new("L", (int(r - l) + 2 * pad, int(b - t) + 2 * pad), 0)
    ImageDraw.Draw(im).text((pad - l, pad - t), s, font=f, fill=255, anchor="ls")
    return np.asarray(im, np.float32) / 255.0, int(l) - pad, int(t) - pad


def text(img, s, x, y, px, colour=INK, alpha=1.0, face="m", align="left", shadow=0.85):
    """Text with its left (or right / centre) baseline at (x, y) and a soft dark shadow."""
    if alpha <= 0.003:
        return
    m, dx, dy = _sprite(s, face, px)
    if align != "left":
        w = width_of(s, face, px)
        x -= w if align == "right" else w / 2
    x0, y0 = int(round(x)) + dx, int(round(y)) + dy
    h, w = m.shape
    inside(s, x0 + 10, y0 + 10, x0 + w - 10, y0 + h - 10)
    if x0 < 0 or y0 < 0 or x0 + w > W or y0 + h > H:
        return
    roi = img[y0:y0 + h, x0:x0 + w]
    if shadow:
        sh = np.clip(cv2.GaussianBlur(m, (0, 0), 5) * 1.7, 0, 1)[..., None] * shadow * alpha
        roi *= 1 - sh
    a = (m * alpha)[..., None]
    roi *= 1 - a
    roi += np.array(colour, np.float32) * a


def lines(img, rows, x, y, px, pitch, **kw):
    for k, s in enumerate(rows):
        text(img, s, x, y + k * pitch, px, **kw)


def build(img, i, segs, x, y, px, colour=INK, face="m", align="left", alpha=1.0, shadow=0.85, ramp=6):
    """One line of text that builds phrase by phrase: segs is [(text, onset frame)].  The line's place is fixed."""
    gap = width_of(" ", face, px)
    total = sum(width_of(s, face, px) for s, _ in segs) + gap * (len(segs) - 1)
    x -= total if align == "right" else (total / 2 if align == "centre" else 0)
    for s, onset in segs:
        text(img, s, x, y, px, colour, fr(i, onset, ramp) * alpha, face, shadow=shadow)
        x += width_of(s, face, px) + gap


def panel_build(img, i, rows, x0, y0, px, pitch, face="s", colour=INK, padx=28, ramp=6):
    """A bordered note box whose words come in as they are spoken: rows is [[(text, onset), ...], ...]."""
    a = fr(i, rows[0][0][1], ramp)
    if a <= 0.003:
        return
    w = max(width_of(" ".join(s for s, _ in r), face, px) for r in rows)
    box = (x0, y0, int(x0 + w + 2 * padx), int(y0 + pitch * (len(rows) - 1) + px * 1.62))
    inside("panel", *box)
    rrect(img, box, 12, alpha=a)
    for k, r in enumerate(rows):
        build(img, i, r, x0 + padx, y0 + px * 1.10 + k * pitch, px, colour, face, shadow=0, ramp=ramp)


def panel_grow(img, i, rows, x0, y0, px, pitch, face="s", colour=INK, padx=28, ramp=6):
    """panel_build whose box is only ever as large as the words in it (W8-07): it arrives with its first phrase and
    widens or deepens as each later phrase fades in.  rows is [[(text, onset), ...], ...]; onsets are unchanged."""
    a = fr(i, rows[0][0][1], ramp)
    if a <= 0.003:
        return
    gap, w, h = width_of(" ", face, px), 0.0, 0.0
    for k, r in enumerate(rows):
        wr, run = 0.0, -gap
        for j, (s, onset) in enumerate(r):
            step = gap + width_of(s, face, px)
            g = 1.0 if (k, j) == (0, 0) else fr(i, onset, 1)            # the box steps out on the first frame of the letters
            run += step
            wr += g * (step if j else run)
        w = max(w, wr)
        if k:
            h += pitch * fr(i, r[0][1], 1)
    box = (x0, y0, int(round(x0 + w + 2 * padx)), int(round(y0 + h + px * 1.62)))
    inside("panel", *box)
    rrect(img, box, 12, alpha=a)
    for k, r in enumerate(rows):
        build(img, i, r, x0 + padx, y0 + px * 1.10 + k * pitch, px, colour, face, shadow=0, ramp=ramp)


def rrect(img, box, radius, fill_col=PANEL, fill_a=1.0, edge=EDGE, edge_w=2.0, alpha=1.0):
    if alpha <= 0.003:
        return
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    k = 3
    big = Image.new("RGBA", ((x1 - x0) * k, (y1 - y0) * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle([1, 1, big.width - 2, big.height - 2], radius * k,
                        fill=tuple(int(round(v * 255)) for v in fill_col) + (int(255 * fill_a),),
                        outline=None if edge is None else tuple(int(round(v * 255)) for v in edge) + (255,),
                        width=int(edge_w * k))
    a = np.asarray(big.resize((x1 - x0, y1 - y0), Image.LANCZOS), np.float32) / 255.0
    roi = img[y0:y1, x0:x1]
    roi[:] = roi * (1 - a[..., 3:] * alpha) + a[..., :3] * a[..., 3:] * alpha


def tag(img, s, alpha=1.0, right=None):
    """The case tag, as the film's composites draw it (57 px, box 67-150 px high at the top left)."""
    px = 56
    f = font("m", px)
    right = right or int(136 + f.getlength(s) + 27)
    box = (110, 67, right, 150)
    inside(s + " (tag)", *box)
    rrect(img, box, 14, alpha=alpha)
    text(img, s, (110 + right) / 2, 128, px, INK, alpha, align="centre", shadow=0)


def panel(img, rows, x0, y0, px, pitch, alpha=1.0, padx=28, colour=INK, width=None, face="m"):
    """A bordered note box; returns its (x0, y0, x1, y1)."""
    w = width or max(width_of(s, face, px) for s in rows)
    box = (x0, y0, int(x0 + w + 2 * padx), int(y0 + pitch * (len(rows) - 1) + px * 1.62))
    if alpha > 0.003:
        inside("panel", *box)
        rrect(img, box, 12, alpha=alpha)
        for k, s in enumerate(rows):
            text(img, s, x0 + padx, y0 + px * 1.10 + k * pitch, px, colour, alpha, face, shadow=0)
    return box


def leader(img, a, b, alpha=1.0, colour=INK, width=2.4):
    stroke(img, [[a, b]], width, colour, alpha * 0.85)
    disc(img, a, 5, colour, alpha)


# ------------------------------------------------------------------ output
def to_u8(img, n, i, grain=True):
    rng = np.random.default_rng([2126, n, i])
    v = np.clip(img, 0, 1) * 255.0
    d = np.where(v >= 1.0, rng.random((H, W, 1), dtype=np.float32) + rng.random((H, W, 1), dtype=np.float32) - 1.0, 0.0)
    return np.clip(np.floor(v + (d if grain else 0.0) + 0.5), 0, 255).astype(np.uint8)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ------------------------------------------------------------------ small shaded objects
def lit_ball(img, c, R, base, sun=(0.55, 0.35, 0.76), alpha=1.0, glow=0.0, glow_col=None):
    """A shaded sphere for a marker: lit from one side, never a flat disc."""
    if alpha <= 0.003 or R < 1:
        return
    x0, y0, x1, y1 = _mask_box([c], R * (3.0 if glow else 1.0) + 3)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X, Y = (xx + 0.5 - c[0]) / R, -(yy + 0.5 - c[1]) / R
    r = np.sqrt(X * X + Y * Y)
    Z = np.sqrt(np.clip(1 - r * r, 0, 1))
    if glow:
        a = (np.exp(-np.clip(r - 1, 0, None) / 0.45) * glow * alpha * (r >= 0.98))[..., None]
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + np.array(glow_col or base, np.float32) * a
    s = unit(sun)
    ndl = X * s[0] + Y * s[1] + Z * s[2]
    lit = 0.16 + 0.88 * np.clip(ndl, 0, 1) ** 0.8
    col = np.clip(np.array(base, np.float32) * lit[..., None], 0, 1)
    a = (np.clip((1 - r) * R + 0.5, 0, 1) * alpha)[..., None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + col * a


def grad_fill(img, pts, c0, c1, p0, p1, alpha=1.0):
    """A polygon shaded from colour c0 at point p0 to c1 at point p1."""
    if alpha <= 0.003:
        return
    x0, y0, x1, y1 = _mask_box(pts, 2)
    if x1 <= x0 or y1 <= y0:
        return
    k = 4
    big = np.zeros(((y1 - y0) * k, (x1 - x0) * k), np.uint8)
    cv2.fillPoly(big, [np.round((np.asarray(pts) - (x0, y0)) * k * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    m = cv2.resize(big, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255.0 * alpha
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.array((p1[0] - p0[0], p1[1] - p0[1]), np.float32)
    u = np.clip(((xx - p0[0]) * d[0] + (yy - p0[1]) * d[1]) / max(float(d @ d), 1e-6), 0, 1)[..., None]
    col = np.array(c0, np.float32) * (1 - u) + np.array(c1, np.float32) * u
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + col * m


def arc_stroke(img, c, r, a0, a1, width, colour, alpha=1.0, glow=0.0):
    stroke(img, [arc(c, r, a0, a1)], width, colour, alpha, glow)


def dial(img, c, r, v, alpha=1.0, label="spin", label_px=56):
    """The spin dial, drawn as a shaded instrument face (P29): no numbers; the needle stands at v (0 none, 1 today)."""
    if alpha <= 0.003:
        return
    lit_disc(img, c, r + 24, c8(46, 56, 74), c8(10, 14, 24), alpha)
    stroke(img, [arc(c, r + 23, 0, 360, 200)], 3.0, c8(126, 140, 166), alpha)
    arc_stroke(img, c, r, 215, -35, 10.0, c8(78, 88, 108), alpha)
    end = 215 - 250 * clamp(v)
    if v > 0.005:
        arc_stroke(img, c, r, 215, end, 10.0, SKY, alpha, glow=0.4)
    for k in range(11):
        a = math.radians(215 - 25 * k)
        stroke(img, [[(c[0] + (r - 16) * math.cos(a), c[1] - (r - 16) * math.sin(a)),
                      (c[0] + (r - 28) * math.cos(a), c[1] - (r - 28) * math.sin(a))]], 3.0, NOTE, 0.6 * alpha)
    a = math.radians(end)
    n = (math.sin(a), math.cos(a))
    tip = (c[0] + (r - 14) * math.cos(a), c[1] - (r - 14) * math.sin(a))
    needle = [tip, (c[0] + 9 * n[0], c[1] + 9 * n[1]), (c[0] - 9 * n[0], c[1] - 9 * n[1])]
    fill(img, [(x + 4, y + 6) for x, y in needle], (0.0, 0.0, 0.0), 0.45 * alpha)
    fill(img, needle, INK, alpha)
    lit_ball(img, c, 15, c8(214, 220, 232), alpha=alpha)
    if label:
        text(img, label, c[0], c[1] + r + 24 + label_px * 1.05, label_px, INK, alpha, align="centre")


def lit_disc(img, c, r, top, bottom, alpha=1.0):
    pts = ellipse(c, r, r, 90)
    grad_fill(img, pts, top, bottom, (c[0] - r * 0.6, c[1] - r * 0.8), (c[0] + r * 0.5, c[1] + r * 0.8), alpha)
