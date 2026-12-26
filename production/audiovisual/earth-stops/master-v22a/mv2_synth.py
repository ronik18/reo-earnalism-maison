#!/usr/bin/env python3
"""The MV-2 view (case 1, locked camera, ground stopped) at any cloud phase.  Maker's code; nothing here accepts a picture.

The MV-2 render holds ground, Sun and camera fixed; only the cloud shell turns (6 deg/s = 0.25 deg a frame, NASA cloud map).
So each pixel is fitted, over MV-2's own frames, to  G + D1*a + D2*a^2 + E*s*(1-a)  where a is the NASA cloud cover seen through
that pixel and s the cover that shades it, both from the render's own geometry (docs/media-studio/render/earth_spec.py, read
only).  The fitted picture at phase p (MV-2 file number, may lie outside 1-226) is that expression at p.  Deterministic.

    mv2_synth.py fit            writes <cache>/mv2fit.npz and prints the error on frames the fit did not use
(run with python -B)
"""
import io
import json
import math
import os
import re
import sys
import tarfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
E = HERE.parent
ROOT = E.parents[2]
sys.path.insert(0, str(ROOT / "docs/media-studio/render"))
import earth_spec as ES      # noqa: E402

SCRATCH = Path(os.environ["EAV_SCRATCH"])
CACHE = SCRATCH / "v6a"
MV2 = E / "media/moving-mv2-second-host"
W, H = 2560, 1440
SPEC = json.loads((ROOT / "docs/media-studio/render/shots/mv-2.json").read_text())
CLOUD = SCRATCH / "moving/data/cloud_combined_2048.tif"
DAY = SCRATCH / "moving/data/day_8192_june_ice.png"
DEG_PER_FRAME = 6.0 / 24.0

_idx = {}


def index():
    if not _idx:
        for tp in sorted(MV2.glob("mv-2-frames-*.tar")) + sorted(MV2.glob("mv-2-admission*.tar")):
            with tarfile.open(tp) as tf:
                for m in tf.getmembers():
                    g = re.search(r"mv-2_(\d{4})\.png$", m.name)
                    if g:
                        _idx.setdefault(int(g.group(1)), (tp, m.name))
    return _idx


_tars = {}


def frame(n):
    tp, name = index()[n]
    if tp not in _tars:
        _tars[tp] = tarfile.open(tp)
    return np.asarray(Image.open(io.BytesIO(_tars[tp].extractfile(name).read())).convert("RGB"), np.float32)


def rays():
    cam = SPEC["camera"]
    B = np.array(ES.camera_basis(cam))
    th = 18.0 / cam["lens_mm"]
    i = (np.arange(W) + 0.5 - W / 2) / (W / 2) * th
    j = (H / 2 - np.arange(H) - 0.5) / (W / 2) * th
    x, y = np.meshgrid(i, j)
    d = x[..., None] * B[:, 0] + y[..., None] * B[:, 1] - B[:, 2]
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return np.array(cam["position"]), d


def hit(o, d, R):
    b = (d * o).sum(-1)
    c = (o * o).sum(-1) - R * R
    disc = b * b - c
    t = -b - np.sqrt(np.maximum(disc, 0))
    return disc > 0, t


def geometry():
    """lon/lat (deg) of the cloud-shell point seen by each pixel at phase 1, the same for the point shading it, and the two
    cosines (to the Sun, to the camera)."""
    v = {"camera": SPEC["camera"], "axis": SPEC["axis"], "start_lon_deg": SPEC["start_lon_deg"], "spin": SPEC["spin"]}
    M = np.array(ES.cloud_matrix(v, 0.0))
    flat = ES.wgs84_scale_z(SPEC.get("flattening", ES.WGS84_FLATTENING))
    S = np.diag([1.0, 1.0, 1.0 / flat]) @ M.T
    o, d = rays()
    o = S @ o
    d = d @ S.T
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    R = SPEC["clouds"]["shell_radius"]
    ok, t = hit(o, d, R)
    P = o + d * t[..., None]
    sun = S @ np.array(SPEC["sun"]["direction"])
    sun /= np.linalg.norm(sun)
    ground = P / np.linalg.norm(P, axis=-1, keepdims=True)
    b = ground @ sun
    ts = -b + np.sqrt(np.maximum(b * b - (1.0 - R * R), 0))
    Q = ground + sun * ts[..., None]

    def ll(p):
        n = p / np.linalg.norm(p, axis=-1, keepdims=True)
        return (np.degrees(np.arctan2(n[..., 1], n[..., 0])).astype(np.float32),
                np.degrees(np.arcsin(np.clip(n[..., 2], -1, 1))).astype(np.float32))
    N = P / np.linalg.norm(P, axis=-1, keepdims=True)
    return ok, ll(P), ll(Q), (N @ sun).astype(np.float32), (-(N * d).sum(-1)).astype(np.float32)


def cover_map():
    g = np.asarray(Image.open(CLOUD).convert("L"), np.float32) / 255.0
    big = Image.fromarray(g, "F").resize((g.shape[1] * 4, g.shape[0] * 4), Image.BICUBIC)
    a = np.clip((np.asarray(big, np.float32) - 0.03) / (0.85 - 0.03), 0, 1)
    return a.astype(np.float32)


def sample(a, lon, lat):
    h, w = a.shape
    x = ((lon + 180.0) / 360.0 * w - 0.5) % w
    y = np.clip((90.0 - lat) / 180.0 * h - 0.5, 0, h - 1.001)
    x0 = x.astype(np.int32)
    y0 = y.astype(np.int32)
    fx, fy = x - x0, y - y0
    x1 = (x0 + 1) % w
    y1 = y0 + 1
    x0 %= w
    top = a[y0, x0] * (1 - fx) + a[y0, x1] * fx
    bot = a[y1, x0] * (1 - fx) + a[y1, x1] * fx
    return top * (1 - fy) + bot * fy


class View:
    def __init__(self):
        ok, (lon, lat), (slon, slat), mu, mv = geometry()
        self.ok = ok
        self.idx = np.flatnonzero(ok.ravel())
        f = lambda x: x.ravel()[self.idx]
        self.lon, self.lat, self.slon, self.slat, self.mu, self.mv = map(f, (lon, lat, slon, slat, mu, mv))
        self.cov = cover_map()

    def regressors(self, phase):
        th = DEG_PER_FRAME * (phase - 1.0)
        a = sample(self.cov, self.lon - th, self.lat)
        s = sample(self.cov, self.slon - th, self.slat)
        return (np.ones_like(a), a, a * a, s * (1 - a))


PAIRS = [(i, j) for i in range(4) for j in range(i, 4)]


def fit():
    V = View()
    n = len(V.idx)
    A = np.zeros((len(PAIRS), n), np.float32)
    B = np.zeros((4, n, 3), np.float32)
    amin = np.full(n, 9.0, np.float32)
    amax = np.zeros(n, np.float32)
    train = list(range(1, 227, 2)) + [226]
    base = None
    for k in train:
        img = frame(k)
        if k == 1:
            base = img.copy()
        px = img.reshape(-1, 3)[V.idx]
        x = V.regressors(k)
        for p, (i, j) in enumerate(PAIRS):
            A[p] += x[i] * x[j]
        for i in range(4):
            B[i] += x[i][:, None] * px
        np.minimum(amin, x[1], out=amin)
        np.maximum(amax, x[1], out=amax)

    def solve(prior, lam, pseudo=None):
        beta = np.zeros((n, 4, 3), np.float32)
        for s in range(0, n, 200000):
            sl = slice(s, s + 200000)
            m = np.zeros((len(amin[sl]), 4, 4), np.float64)
            for p, (i, j) in enumerate(PAIRS):
                m[:, i, j] = m[:, j, i] = A[p, sl]
            m += np.diag(lam)
            r = np.stack([B[i, sl] for i in range(4)], 1).astype(np.float64)
            r += np.asarray(lam)[None, :, None] * prior[sl]
            if pseudo is not None:          # weak observations at no, half and full cover: extrapolation stays between them
                G_, C_ = pseudo
                for a_, w_ in ((0.0, 0.6), (0.5, 0.6), (1.0, 1.0)):
                    x_ = np.array([1.0, a_, a_ * a_, 0.0])
                    m += w_ * np.outer(x_, x_)
                    r += w_ * x_[None, :, None] * (G_[sl] + a_ * (C_[sl] - G_[sl]))[:, None, :]
            beta[sl] = np.linalg.solve(m, r)
        return beta

    zero = np.zeros((n, 4, 3), np.float32)
    first = solve(zero, [1e-3, 0.05, 0.05, 0.5])
    # prior: ground from the day map and the two cosines; opaque cloud from the two cosines (both fitted on good pixels)
    day = Image.open(DAY).convert("RGB")
    Image.MAX_IMAGE_PIXELS = None
    day = np.asarray(day.resize((4096, 2048), Image.LANCZOS), np.float32) / 255.0
    col = np.stack([sample(day[..., c], V.lon, V.lat) for c in range(3)], 1)
    mu = np.clip(V.mu, -0.2, 1)[:, None]
    mv = np.clip(V.mv, 0, 1)[:, None]
    one = np.ones_like(mu)
    Xg = np.concatenate([one, col, col * col, col * mu, col * mv, mu, mu * mu, mv, mv * mv, (1 - mv) ** 3], 1).astype(np.float32)
    Xc = np.concatenate([one, mu, mu * mu, mu ** 3, mv, mv * mv, (1 - mv) ** 3, mu * mv], 1).astype(np.float32)

    def reg(X, y, sel):
        s = np.flatnonzero(sel)[::7]
        w = np.linalg.lstsq(X[s], y[s], rcond=None)[0]
        return X @ w

    G = reg(Xg, first[:, 0], (amin < 0.02) & (amax > 0.3))
    C = reg(Xc, first[:, 0] + first[:, 1] + first[:, 2], amax > 0.95)
    prior = np.zeros((n, 4, 3), np.float32)
    prior[:, 0] = G
    prior[:, 1] = C - G
    beta = solve(prior, [0.2, 0.3, 0.8, 1.5], (G, C))
    np.savez(CACHE / "mv2fit.npz", beta=beta.astype(np.float16), base=base.astype(np.uint8), idx=V.idx)
    for k in (2, 58, 118, 170, 224):
        got = render_full(V, beta, base, k)
        real = frame(k)
        err = np.abs(got - real)
        print("held-out frame", k, "mean abs", round(float(err.mean()), 3), "on globe", round(float(err.reshape(-1, 3)[V.idx].mean()), 3),
              "p99", round(float(np.percentile(err.reshape(-1, 3)[V.idx], 99)), 2))


def render_full(V, beta, base, phase):
    out = base.reshape(-1, 3).astype(np.float32).copy()
    x = V.regressors(phase)
    y = x[0][:, None] * beta[:, 0]
    for i in (1, 2, 3):
        y += x[i][:, None] * beta[:, i]
    out[V.idx] = np.clip(y, 0, 255)
    return out.reshape(H, W, 3)


class Globe:
    """globe(phase, zoom, origin) -> 1920 x 1080 RGB image; window in MV-2's 2560 x 1440 pixels."""

    def __init__(self):
        z = np.load(CACHE / "mv2fit.npz")
        self.V = View()
        self.beta = z["beta"].astype(np.float32)
        self.base = z["base"].astype(np.float32)

    def __call__(self, phase, zoom=1.0, origin=(0.0, 0.0)):
        full = render_full(self.V, self.beta, self.base, phase)
        im = Image.fromarray((full + 0.5).astype(np.uint8), "RGB")
        box = (origin[0], origin[1], min(W, origin[0] + W / zoom), min(H, origin[1] + H / zoom))
        return im.resize((1920, 1080), Image.LANCZOS, box=box)


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    fit()
