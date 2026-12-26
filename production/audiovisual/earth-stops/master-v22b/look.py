"""V22 second pass, lane b: the one globe look for lane b's shots (direction v7-second-pass-20261225.md).

The film's day map and cleared cloud cover (media/diagram-master-v20a/inputs, rights rows derived-day-8192-jun-ice-v2 and
nasa-cloud-2048), muted saturation, soft terminator, thin blue rim, a soft shoulder so cloud tops never clip.  Moon markers are
drawn from NASA LRO colour data; the Sun marker is a shaded disc with limb darkening.  Every input is checked against the
title's rights record before the first pixel.  numpy and Pillow only; no third-party art, no generator.
"""
import hashlib
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = EARTH.parents[2]
sys.path.insert(0, str(ROOT / "skills/earnalism-audiovisual/software"))
from eav import rightsintake            # noqa: E402

Image.MAX_IMAGE_PIXELS = None
DAY = EARTH / "media/diagram-master-v20a/inputs/day-3840-from-derived-day-8192-jun-ice-v2.png"
COVER = EARTH / "media/diagram-master-v20a/inputs/cover-2048-from-nasa-cloud-2048.png"
MOON = EARTH / "media/diagram-master-v21b/input-moon-colour-4k.tif"
RIGHTS = EARTH / "rights/assets.json"
rightsintake.require(RIGHTS, [DAY, COVER, MOON])
RIM = np.array([0.36, 0.60, 0.94], np.float32)            # display colour of the thin limb line


def inputs() -> dict:
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in (DAY, COVER, MOON)}


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


@lru_cache(maxsize=8)
def _tex(which: str, width: int) -> np.ndarray:
    """A linear-light copy of a map at the given width (box filtered, so small globes do not shimmer)."""
    path = {"day": DAY, "cover": COVER, "moon": MOON}[which]
    im = Image.open(path).convert("L" if which == "cover" else "RGB")
    if im.width > width:
        im = im.resize((width, width // 2), Image.BOX)
    a = np.asarray(im, np.float32) / 255.0
    if which == "cover":
        return np.clip((a - 0.03) / 0.82, 0.0, 1.0)
    return a ** 2.2


def _width(R: float, full: int) -> int:
    want = 2 * math.pi * R * 1.5
    w = full
    while w / 2 >= want and w > 512:
        w //= 2
    return w


def sample(tex, lon, lat):
    h, w = tex.shape[:2]
    u = (lon / (2 * math.pi) + 0.5) * w - 0.5
    v = (0.5 - lat / math.pi) * h - 0.5
    u0, v0 = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    fu, fv = (u - u0).astype(np.float32), (v - v0).astype(np.float32)
    if tex.ndim == 3:
        fu, fv = fu[..., None], fv[..., None]
    u1, u0 = (u0 + 1) % w, u0 % w
    v1, v0 = np.clip(v0 + 1, 0, h - 1), np.clip(v0, 0, h - 1)
    a = tex[v0, u0] * (1 - fu) + tex[v0, u1] * fu
    b = tex[v1, u0] * (1 - fu) + tex[v1, u1] * fu
    return a * (1 - fv) + b * fv


def grid(R: float, pad: float, centre_frac=(0.0, 0.0)):
    """Normals of a square patch around a disc of radius R (px), and its side length."""
    n = int(math.ceil(2 * (R + pad))) + 2
    c = (n - 1) / 2.0
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    nx = (x - c - centre_frac[0]) / R
    ny = -(y - c - centre_frac[1]) / R
    r = np.hypot(nx, ny)
    return n, nx, ny, r


def geo(nx, ny, nz, lon0, lat0):
    cl, sl = math.cos(lat0), math.sin(lat0)
    y = ny * cl + nz * sl
    z = nz * cl - ny * sl
    return np.arcsin(np.clip(y, -1, 1)), lon0 + np.arctan2(nx, z)


def unit(v):
    v = np.asarray(v, np.float64)
    return v / np.linalg.norm(v)


FRONT = unit((0.42, 0.22, 0.88))                           # the film's usual Sun for a globe seen face on


def globe(R: float, lon0: float, lat0: float, sun=FRONT, clouds=True, night=0.028, rim=1.0, halo=1.0,
          exposure=1.0, cloud_lon=None, frac=(0.0, 0.0)) -> np.ndarray:
    """RGBA float32 (straight alpha, 0..1, display colour) of the Earth: orthographic, view centre (lat0, lon0), north up.
    sun is a direction in view space (x right, y up, z to the viewer).  `night` is the fill that keeps the dark side a sphere."""
    R = float(R)
    pad = max(6.0, R * 0.035)
    n, nx, ny, r = grid(R, pad, frac)
    k = np.where(r > 0.9995, 0.9995 / np.maximum(r, 1e-6), 1.0)
    ux, uy = nx * k, ny * k
    nz = np.sqrt(np.clip(1 - ux * ux - uy * uy, 0, 1))
    lat, lon = geo(ux, uy, nz, lon0, lat0)
    col = sample(_tex("day", _width(R, 3840)), lon, lat)
    luma = (col * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    col = luma + (col - luma) * 0.90                       # muted, as the shot 59 globe
    col = col + np.array([0.0035, 0.0065, 0.015], np.float32)          # a little air over the dark ocean
    if clouds:
        c = sample(_tex("cover", _width(R, 2048)), lon if cloud_lon is None else lon - lon0 + cloud_lon, lat)[..., None]
        c = np.clip(c * 0.93, 0, 1)
        col = col * (1 - c) + 0.74 * c
    s = unit(sun)
    ndl = ux * s[0] + uy * s[1] + nz * s[2]
    day = smooth(-0.10, 0.30, ndl)
    light = np.clip(ndl * 0.86 + 0.14, 0, 1) ** 0.95
    lit = col * (night + (1.30 * light * day))[..., None] * exposure
    air = (1 - nz) ** 2.4                                   # blue air toward the limb, on the day side
    lit = lit + np.array([0.040, 0.105, 0.27], np.float32) * (air * np.clip(ndl * 0.9 + 0.25, 0, 1))[..., None]
    knee = 0.55                                             # soft shoulder: nothing reaches clipped white
    lit = np.where(lit > knee, knee + (0.80 - knee) * (1 - np.exp(-(lit - knee) / (0.80 - knee))), lit)
    rgb = np.clip(lit, 0, 1) ** (1 / 2.2)
    line = np.exp(-((r - (1 - 1.6 / R)) * R / 1.5) ** 2) * np.where(r <= 1.0, 1.0, 0.0)      # thin rim
    side = 0.30 + 0.70 * np.clip((nx * s[0] + ny * s[1]) / np.maximum(r, 1e-6) * 0.7 + s[2] * 0.55 + 0.2, 0, 1)
    la = (line * side * 0.62 * rim)[..., None]
    rgb = rgb * (1 - la) + RIM * la
    edge = np.clip((1.0 - r) * R + 0.5, 0, 1)
    hw = max(2.0, R * 0.012)
    ha = np.where(r >= 1.0, np.exp(-np.clip(r - 1.0, 0, None) * R / hw), np.exp(0.0) * (r >= 1.0)) * 0.42 * halo * side
    a = np.clip(edge + ha * (1 - edge), 0, 1)
    out = np.where((edge >= 0.5)[..., None], rgb, RIM * 0.92)
    return np.concatenate([out, a[..., None]], -1).astype(np.float32)


def moon(R: float, sun=FRONT, lon0=0.0, frac=(0.0, 0.0), earthshine=0.010) -> np.ndarray:
    """RGBA of the near side from the LRO colour data, lit by one Sun (Lommel-Seeliger like falloff), no glow."""
    R = float(R)
    n, nx, ny, r = grid(R, 3.0, frac)
    k = np.where(r > 0.9995, 0.9995 / np.maximum(r, 1e-6), 1.0)
    ux, uy = nx * k, ny * k
    nz = np.sqrt(np.clip(1 - ux * ux - uy * uy, 0, 1))
    lat, lon = geo(ux, uy, nz, lon0, 0.0)
    col = sample(_tex("moon", _width(R, 4096)), lon, lat)
    s = unit(sun)
    ndl = ux * s[0] + uy * s[1] + nz * s[2]
    mu0 = np.clip(ndl, 0, 1)
    ls = 2 * mu0 / (mu0 + nz + 1e-4)
    light = (0.55 * ls + 0.45 * mu0) * smooth(-0.02, 0.10, ndl)
    lit = col * (earthshine + 1.9 * light)[..., None]
    rgb = np.clip(lit, 0, 0.92) ** (1 / 2.2)
    a = np.clip((1.0 - r) * R + 0.5, 0, 1)
    return np.concatenate([rgb, a[..., None]], -1).astype(np.float32)


def sun_disc(R: float, glow: float = 1.0) -> np.ndarray:
    """RGBA of the Sun marker: a shaded disc (limb darkening, soft granulation) in a warm corona.  A marker, not a photograph."""
    R = float(R)
    n, nx, ny, r = grid(R, R * 2.2)
    mu = np.sqrt(np.clip(1 - r * r, 0, 1))[..., None]
    edge = np.clip((1.0 - r) * R + 0.5, 0, 1)
    hot, cool = np.array([1.0, 0.95, 0.78], np.float32), np.array([0.95, 0.55, 0.14], np.float32)
    body = cool + (hot - cool) * mu ** 0.7
    rng = np.random.default_rng(1409)
    g = Image.fromarray((rng.random((48, 48)) * 255).astype(np.uint8), "L").resize((n, n), Image.BICUBIC)
    body = body * (1 + (np.asarray(g, np.float32)[..., None] / 255.0 - 0.5) * 0.10 * mu)
    halo = np.where(r > 1.0, np.exp(-np.clip(r - 1, 0, None) / 0.55), 1.0) * 0.55 * glow * smooth(3.1, 2.0, r)
    a = np.clip(edge + halo * (1 - edge), 0, 1)
    rgb = np.where((edge >= 0.5)[..., None], np.clip(body, 0, 1), np.array([1.0, 0.72, 0.30], np.float32))
    return np.concatenate([rgb, a[..., None]], -1).astype(np.float32)


def put(canvas, rgba, cx, cy, alpha=1.0):
    """Lay an RGBA patch (0..1) centred at (cx, cy) on a float canvas of 0..1 RGB."""
    ny, nx = rgba.shape[:2]
    x0, y0 = int(math.floor(cx - (nx - 1) / 2.0 + 0.5)), int(math.floor(cy - (ny - 1) / 2.0 + 0.5))
    H, W = canvas.shape[:2]
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0, dx1, dy1 = max(0, x0), max(0, y0), min(W, x0 + nx), min(H, y0 + ny)
    if dx1 <= dx0 or dy1 <= dy0:
        return canvas
    s = rgba[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
    a = s[..., 3:4] * alpha
    canvas[dy0:dy1, dx0:dx1] = canvas[dy0:dy1, dx0:dx1] * (1 - a) + s[..., :3] * a
    return canvas
