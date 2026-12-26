#!/usr/bin/env python3
"""Opening and ending revisions (22 December 2026): shots 01, 02, 03, 04 and 65, built as NEW, isolated revisions. Shot 64 is not
revised: its accepted build stands, and shot 65's dissolve continues that build's own picture.

Maker's state: nothing here is accepted. The accepted builds, their specs (shots/shot-NN.json) and the lane's modules are read, never
written. This module reads revision specs `shots/shot-NN-<REV>.json` and writes new clips only.

What it answers (first-viewer review of 22 December 2026): E4 (shots 03-04: 18 s on one frozen Earth), E12 (shots 01-02: a crowded
hook, a tiny figure, 'you' too short), E16 (shots 64-65: a hard cut to the credits and an abrupt stop).

How each shot is made:
  01, 02      the lane's own engines (moving.py, pkgd.py) on the revision spec, with four small additions made inside a context that is
              undone afterwards: the credit unit may arrive on a cue (`unit_cue`) and be set flush right (`unit.align`), an element may
              leave at an explicit time (`out` = "@cue+offset:duration"), the corner tag is laid on afterwards by this module (so one
              render gives both tag variants), and the figure inset of shot 02 is drawn larger (`stake.scale`).
  03          the still plate PL-2 (MV-1 file 358, 1:1, no move) over an INVENTED star field: dots on a sphere at infinity, seen through
              the render's own camera, turning about the Earth's axis at the render's 6 deg/s and braking to rest as the narration defines
              the stop. The planet's geometric disc hides the stars behind it. The unit says 'stars invented'.
  04          three small Earths, each a reduction (crop and one Lanczos pass) of MV-1 frames: one whose ground stops dead while its cloud
              shell drifts on (files up to 358), one whose turning fades (files sampled at a falling rate), one that does not turn
              (one file held). A fractional file position is a linear mix of the two neighbouring rendered frames.
  65          the vector lane's end card (scene 65, every credit present from the first frame), reached by a 12-frame dissolve from the
              last picture of shot 64 continued (MV-3 files 420 to 430) and left by a 12-frame fade to black.

Tag variants: the frozen contract v4 fixes the corner tags (es01, es02, es15); the review asks for other tags. Both are built from one
render: variant `review` and variant `contract`. Which one may be used is not the maker's decision.

Usage:
  openend.py SHOT --check
  openend.py SHOT --still DIR --frames 0 40 120 [--variant review]
  openend.py SHOT --out-review DIR [--out-contract DIR]
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vector"))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import limbshots as L      # noqa: E402
import photo as X          # noqa: E402
import pkgb as B           # noqa: E402
import composite as C      # noqa: E402
import credits as CR       # noqa: E402
import pictures as P       # noqa: E402
import rules as RU         # noqa: E402
import tokens as K         # noqa: E402
import earth_spec as ES    # noqa: E402
import moving as V         # noqa: E402
import pkgd as D           # noqa: E402

ROOT = C.ROOT
W, H, FPS = C.W, C.H, C.FPS
S2 = 2
CLEAR = 24
REV = "oe1"
SHOTS = (1, 2, 3, 4, 65)
VARIANTS = ("review", "contract")
MV1_SPEC = {"source": {"clip": "MV-1", "file_first": 1, "size": [1920, 1080], "shot_file": "docs/media-studio/render/shots/mv-1.json",
                       "window": {"zoom": 1.0, "origin": [0, 0]}}, "frames": 358}
MV1_LAST_TURNING = 283        # the last file before the render's brake (spin 6 deg/s to 11.76 s = file 283.2)
MV1_STOPPED = 288             # the ground is at rest from this file on (11.96 s = file 288.0); the cloud shell keeps 6 deg/s
MV1_LAST = 358
MV3_LAST = 430
MAX_BLOCKS = 3                # the review's test for the hook: at most three text blocks at once (the corner tag is counted apart)
BLOCK_JOIN = 46               # px: text boxes nearer than this, edge to edge, read as one block


def rev_path(n):
    return HERE / "shots" / f"shot-{int(n):02d}-{REV}.json"


# ------------------------------------------------------------------ the context: the engines read the revision specs
def explicit_out(spec, action, t):
    """`out` written as "@cue+offset:duration": the element begins to leave `offset` seconds after the cue and is gone `duration` later."""
    name, rest = action[1:].split("+")
    off, dur = (float(x) for x in rest.split(":"))
    t0 = V.cue(spec, name) + off
    return 1.0 - P.ease((t - t0) / dur)


def draw_stake_scaled(cv, spec, e, t):
    """pkgd.draw_stake with the figure, its strokes and its arrow scaled by `scale` (shot 02's inset, enlarged)."""
    a = V.alpha_of(spec, e, t)
    if a <= 0.003:
        return
    k = float(e.get("scale", 1.0))
    x0, y0, x1, y1 = e["box"]
    B.tile(cv, (x0, y0, x1, y1), lambda d, q: d.rounded_rectangle([q((x0, y0)), q((x1, y1))], radius=14 * S2, fill=B.col(K.PANEL, 0.94 * a),
                                                                  outline=B.col(K.LINE, a), width=2 * S2), pad=4)
    bx0, by0, bx1, by1 = e["bar"]
    B.tile(cv, (bx0, by0, bx1, by1), lambda d, q: d.rounded_rectangle([q((bx0, by0)), q((bx1, by1))], radius=5 * S2, fill=B.col(e["colour_bar"], a)), pad=4)
    off, fx = D.stake_state(spec, e, t)
    span = bx1 - bx0 - 16
    nk = max(1, int(span // float(e["tick_px"])))
    for j in range(nk):
        x = bx0 + 8 + ((j * span / nk + off) % span)
        B.poly(cv, [(x, by0 + 6), (x, by1 - 6)], e["colour_tick"], a, 4)
    fig = e["figure"]
    fy, hgt = float(fig["feet_y"]), float(fig["height"])
    hr = hgt * 0.14
    w = max(4.0, 4.0 * k * 0.8)
    head = (fx, fy - hgt + hr)
    neck = (fx, fy - hgt + 2 * hr + 2)
    hip = (fx, fy - hgt * 0.40)
    sh = (fx, fy - hgt * 0.72)
    B.disc(cv, head, hr, None, a, K.INK, w)
    B.poly(cv, [neck, hip], K.INK, a, w)
    B.poly(cv, [hip, (fx - 9 * k, fy)], K.INK, a, w)
    B.poly(cv, [hip, (fx + 9 * k, fy)], K.INK, a, w)
    B.poly(cv, [sh, (fx - 13 * k, fy - hgt * 0.50)], K.INK, a, w)
    B.poly(cv, [sh, (fx + 13 * k, fy - hgt * 0.50)], K.INK, a, w)
    aa = V.fade_in(spec, e["stop"], t) * a
    if aa > 0.003:
        ay = fy - hgt * 0.55
        B.arrow(cv, (fx + 24 * k, ay), (fx + 24 * k + float(e["arrow_px"]), ay), K.SKY, aa, 6 * max(1.0, k * 0.6), 18 * max(1.0, k * 0.6))


def stake_extent_scaled(spec, e, t):
    k = float(e.get("scale", 1.0))
    _, fx = D.stake_state(spec, e, t)
    return fx - 13 * k, fx + 24 * k + float(e["arrow_px"])


@contextlib.contextmanager
def revision():
    """Inside this block the lane's engines read `shots/shot-NN-<REV>.json` and know the four additions named in the module's heading.
    Everything is put back on leaving: outside it the lane behaves exactly as before."""
    saved = (V.spec_path, D.spec_path, V.text_prims, V.fade_out, D.SHAPES["stake"], D.stake_figure_extent, D.draw_stake)
    orig_tp, orig_fo = V.text_prims, V.fade_out

    def text_prims(spec, t):
        out = []
        u = spec["unit"]
        for p in orig_tp(spec, t):
            if p.get("part") == "tag":
                continue                                   # the tag is laid on by tag_over (one render, two tag variants)
            if p.get("part") == "unit":
                if spec.get("unit_cue"):
                    p = dict(p, alpha=V.fade_in(spec, spec["unit_cue"], t))
                if u.get("align"):
                    p = dict(p, align=u["align"])
            out.append(p)
        return out

    def fade_out(spec, action, t):
        if isinstance(action, str) and action.startswith("@"):
            return explicit_out(spec, action, t)
        return orig_fo(spec, action, t)

    V.spec_path = rev_path
    D.spec_path = rev_path
    V.text_prims = text_prims
    V.fade_out = fade_out
    D.SHAPES["stake"] = draw_stake_scaled
    D.draw_stake = draw_stake_scaled
    D.stake_figure_extent = stake_extent_scaled
    try:
        yield
    finally:
        V.spec_path, D.spec_path, V.text_prims, V.fade_out, D.SHAPES["stake"], D.stake_figure_extent, D.draw_stake = saved


def load(n: int) -> dict:
    if n == 65:                                        # no narration and no cue of this lane: the card's own cues are the vector lane's
        spec = json.loads(rev_path(65).read_text(encoding="utf-8"))
        timing = json.loads(Path(C.TIMING).read_text(encoding="utf-8"))
        spec["timing_row"] = next(r for r in timing["shots"] if r["shot"] == 65)
        return spec
    with revision():
        spec = D.load(n) if n == 2 else V.load(n)
    spec["revision"] = REV
    return spec


# ------------------------------------------------------------------ the corner tag, laid on last (two variants from one render)
_TAG = {}


def tag_tile(text: str):
    """(box, premultiplied RGB 0..1, alpha) of the corner tag at full strength, at the frame's size."""
    if text not in _TAG:
        sp = {"strings": {}, "case_tag": text}
        lay = P.Layer()
        lay.draw(dict(P.tag(sp), plate=P.tag_box(sp)))
        cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
        cv.alpha_composite(lay.marks)
        cv.alpha_composite(lay.hud)
        pm, a = X.premult(cv)
        pm = pm.reshape(H, 2, W, 2, 3).mean(axis=(1, 3))
        a = a.reshape(H, 2, W, 2).mean(axis=(1, 3))
        ys, xs = np.nonzero(a > 0)
        box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        _TAG[text] = (box, pm[box[1]:box[3], box[0]:box[2]].copy(), a[box[1]:box[3], box[0]:box[2]].copy())
    return _TAG[text]


def _when(spec, v):
    """A time in seconds: a number, or "cue:NAME+offset"."""
    if isinstance(v, (int, float)):
        return float(v)
    name, _, off = v[4:].partition("+")
    return V.cue(spec, name) + (float(off) if off else 0.0)


def tag_states(spec, variant: str, t: float) -> list:
    """[(text, strength 0..1)] of the corner tag(s) of this variant at time t."""
    out = []
    for it in spec["tags"][variant]:
        a = 1.0
        fd = float(it.get("fade_s", 0.3))
        if it.get("in") is not None:
            a *= P.ease((t - _when(spec, it["in"])) / fd)
        if it.get("out") is not None:
            a *= 1.0 - P.ease((t - _when(spec, it["out"])) / fd)
        if a > 0.003:
            out.append((it["text"], a))
    return out


def tag_over(frame: np.ndarray, alpha, states) -> tuple:
    """The frame with the tag(s) laid over it, and the overlay alpha with the tag's own added."""
    if not states:
        return frame, alpha
    out = frame.astype(np.float32)
    al = None if alpha is None else alpha.copy()
    for text, s in states:
        (x0, y0, x1, y1), pm, a = tag_tile(text)
        reg = out[y0:y1, x0:x1]
        out[y0:y1, x0:x1] = reg * (1.0 - s * a[..., None]) + s * pm * 255.0
        if al is not None:
            al[y0:y1, x0:x1] = np.maximum(al[y0:y1, x0:x1], s * a)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8), al


# ------------------------------------------------------------------ MV-1 frames and the render's camera
_MV1 = {}


def mv1(n: int):
    """(RGB uint8, record) of MV-1 file n, through the lane's own reader (sha256 computed there)."""
    if n not in _MV1:
        if len(_MV1) > 6:
            _MV1.pop(next(iter(_MV1)))
        arr, rec = V.input_frame(dict(MV1_SPEC, source=dict(MV1_SPEC["source"], file_first=n)), 0)
        _MV1[n] = (arr.copy(), dict(rec))
    return _MV1[n]


def camera_np():
    v, Bm, cam = V.geo(MV1_SPEC)
    f = cam["lens_mm"] / cam.get("sensor_mm", 36.0) * 1920
    return v, np.array(Bm, dtype=np.float64), np.array(cam["position"], dtype=np.float64), f


# ------------------------------------------------------------------ shot 03: the invented sky behind the still plate
def sky_theta(spec, t: float) -> float:
    """Degrees the sky has turned by time t: the render's own rate until the brake word, then a cosine fall to rest at `rest_t`."""
    s = spec["sky"]
    w0 = float(s["rate_deg_per_s"])
    ta = V.word_t(spec, s["brake_from"])
    tb = float(s["rest_t"])
    if t <= ta:
        return w0 * t
    u = min((t - ta) / (tb - ta), 1.0)
    return w0 * ta + w0 * 0.5 * (tb - ta) * (u + math.sin(math.pi * u) / math.pi)


def sky_rate(spec, t: float) -> float:
    s = spec["sky"]
    ta, tb = V.word_t(spec, s["brake_from"]), float(s["rest_t"])
    if t <= ta:
        return float(s["rate_deg_per_s"])
    return 0.0 if t >= tb else float(s["rate_deg_per_s"]) * 0.5 * (1.0 + math.cos(math.pi * (t - ta) / (tb - ta)))


_STARS = {}


def stars(spec):
    """The invented stars: longitude and latitude on a sphere at infinity (degrees, in the Earth's own frame at the plate's instant),
    a dot radius and a strength. Random, from the spec's seed: no chart, no constellation."""
    s = spec["sky"]
    key = json.dumps(s, sort_keys=True)
    if key not in _STARS:
        rng = np.random.default_rng(int(s["seed"]))
        n = int(s["count"])
        lon = rng.uniform(-180.0, 180.0, n)
        lat = np.degrees(np.arcsin(rng.uniform(-1.0, 1.0, n)))
        mag = rng.power(float(s["faint_bias"]), n)                 # below 1: most are faint
        r0, r1 = s["radius_px"]
        a0, a1 = s["strength"]
        rad = r0 + (r1 - r0) * mag
        amp = a0 + (a1 - a0) * mag
        big = rng.uniform(0.0, 1.0, n) < float(s["bright_share"])  # a few large ones: what a small screen still shows moving
        b0, b1 = s["bright_radius_px"]
        rad = np.where(big, rng.uniform(b0, b1, n), rad)
        amp = np.where(big, 1.0, amp)
        tint = rng.uniform(-1.0, 1.0, n)
        _STARS[key] = (lon, lat, rad, amp, tint)
    return _STARS[key]


def sky_points(spec, theta_deg: float):
    """Frame positions of the stars when the sky has turned theta degrees (seen from the Earth's own frame the sky turns westward, so a
    star's longitude falls), and which of them lie in front of the camera."""
    v, Bm, cam, f = camera_np()
    lon, lat, rad, amp, tint = stars(spec)
    M = np.array(ES.planet_matrix(v, ES.frame_time_s(v, MV1_LAST)), dtype=np.float64)
    lo, la = np.radians(lon - theta_deg), np.radians(lat)
    loc = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], axis=1) * 1.0e6
    d = loc @ M.T - cam[None, :]
    xc, yc, zc = d @ Bm[:, 0], d @ Bm[:, 1], d @ Bm[:, 2]
    ok = zc < 0
    with np.errstate(divide="ignore", invalid="ignore"):
        sx = W / 2 + f * xc / (-zc)
        sy = H / 2 - f * yc / (-zc)
    return sx, sy, ok


def clear_boxes(spec, t: float) -> list:
    """[(box, strength)]: where no star is shown at time t. Text that stands on the sky without a panel, the dial and the Sun icon each
    clear the sky under them for as long as they are on screen (the sky turns, so a fixed list of stars would not do)."""
    out = []
    with revision(), D.ctx(spec):
        for e in V.text_elements(spec):
            if e.get("panel") or e.get("panel_group"):
                continue
            a = V.alpha_of(spec, e, t)
            if a > 0.003:
                out.append((V.panel_box(V.element_prims(spec, e, t), 16), a))
        out.append((V.panel_box([p for p in V.text_prims(spec, t) if p.get("part") == "unit"], 16), 1.0))
        for e in spec["elements"]:
            if e["type"] in ("sunicon", "dial"):
                a = V.alpha_of(spec, e, t)
                if a > 0.003:
                    c, r = e["c"], e["r"] + 18
                    out.append(((c[0] - r, c[1] - r, c[0] + r, c[1] + r), a))
    return out


def clear_mask(spec, t: float) -> np.ndarray:
    """1 where the sky shows, falling to 0 under the cleared boxes over an 8 px edge."""
    m = np.ones((H, W), np.float32)
    for (x0, y0, x1, y1), a in clear_boxes(spec, t):
        xs = np.arange(W, dtype=np.float32)
        ys = np.arange(H, dtype=np.float32)
        fx = np.clip(np.minimum(xs - x0, x1 - xs) / 8.0 + 1.0, 0.0, 1.0)
        fy = np.clip(np.minimum(ys - y0, y1 - ys) / 8.0 + 1.0, 0.0, 1.0)
        m = np.minimum(m, 1.0 - a * fy[:, None] * fx[None, :])
    return m


_SKY = {}


def sky_layer(spec, i: int) -> np.ndarray:
    """The star layer of frame i (float RGB 0..1, H x W x 3). While the sky moves each star is drawn at five instants of a half-frame
    shutter and averaged, so a moving star is a short streak, not a row of dots."""
    if "hide" not in _SKY:
        cx, cy, r = V.disc_geometry(MV1_SPEC, 0)
        yy, xx = np.mgrid[0:H, 0:W]
        dist = np.hypot(xx - cx, yy - cy)
        _SKY["hide"] = np.clip((dist - (r + 1.0)) / 3.0, 0.0, 1.0).astype(np.float32)       # the planet's disc hides what lies behind it
    lon, lat, rad, amp, tint = stars(spec)
    t = i / FPS
    moving = sky_rate(spec, t) > 0.05
    ts = [t + (k / 4.0 - 0.5) * 0.5 / FPS for k in range(5)] if moving else [t]
    acc = np.zeros((H, W), np.float32)
    col = np.zeros((H, W), np.float32)
    for tt in ts:
        sx, sy, ok = sky_points(spec, sky_theta(spec, max(tt, 0.0)))
        sel = np.nonzero(ok & (sx > -4) & (sx < W + 4) & (sy > -4) & (sy < H + 4))[0]
        for j in sel:
            x, y, rr = float(sx[j]), float(sy[j]), float(rad[j])
            x0, x1 = max(0, int(x - 3 * rr - 1)), min(W, int(x + 3 * rr + 2))
            y0, y1 = max(0, int(y - 3 * rr - 1)), min(H, int(y + 3 * rr + 2))
            if x1 <= x0 or y1 <= y0:
                continue
            gy, gx = np.mgrid[y0:y1, x0:x1]
            g = np.exp(-((gx - x) ** 2 + (gy - y) ** 2) / (2.0 * (0.55 * rr) ** 2)).astype(np.float32) * float(amp[j]) / len(ts)
            acc[y0:y1, x0:x1] += g
            col[y0:y1, x0:x1] += g * float(tint[j])
    fade = P.ease((i + 1) / float(spec["sky"].get("fade_in_frames", 10)))
    acc = np.clip(acc, 0.0, 1.0) * _SKY["hide"] * clear_mask(spec, t) * fade
    tn = np.where(acc > 1e-4, np.clip(col / np.maximum(acc, 1e-4), -1.0, 1.0), 0.0) * 0.12
    return np.stack([acc * (1.0 + tn), acc, acc * (1.0 - tn)], axis=2)


def frame_03(spec, i: int):
    """(frame, overlay alpha, plate with its sky, [input records]) of shot 03's frame i, without the corner tag."""
    arr, rec = D.pl2()
    sky = sky_layer(spec, i)
    base = arr.astype(np.float32) / 255.0
    ph = np.clip(np.rint((1.0 - (1.0 - base) * (1.0 - sky)) * 255.0), 0, 255).astype(np.uint8)      # screen: the stars add light, the plate is never darkened
    with revision():
        cv = D.canvas(spec, i)
    fr, a = X.composite_over(ph, cv, 2)
    return fr, a, ph, [dict(rec, weight=1.0)]


# ------------------------------------------------------------------ shot 04: three small Earths
def tile_geometry(spec):
    cx, cy, r = V.disc_geometry(MV1_SPEC, 0)
    half = int(spec["earths"]["crop_half_px"])
    n = int(round(2 * half * float(spec["earths"]["radius_px"]) / r))
    return (cx, cy, r), half, n, n / (2.0 * half)


_TILE = {}


def tile(spec, n: int) -> np.ndarray:
    """MV-1 file n reduced to the small Earth's size: a square crop about the disc's centre, one Lanczos pass (float 0..255)."""
    if n not in _TILE:
        if len(_TILE) > 12:
            _TILE.pop(next(iter(_TILE)))
        (cx, cy, r), half, size, _ = tile_geometry(spec)
        arr, _rec = mv1(n)
        box = (cx - half, cy - half, cx + half, cy + half)
        _TILE[n] = np.asarray(Image.fromarray(arr).resize((size, size), Image.LANCZOS, box=box), dtype=np.float32)
    return _TILE[n]


def earth_position(spec, e, j: int) -> float:
    """The MV-1 file position (fractional) the Earth `e` shows at output frame j."""
    nf = int(spec["frames"])
    if e["mode"] == "still":
        return float(e["file"])
    if e["mode"] == "stop":
        fe = int(round(V.word_t(spec, e["stop_word"]) * FPS)) + int(e.get("stop_after_frames", 1))     # the output frame on which the ground is at rest
        if j <= fe:
            return float(MV1_STOPPED - (fe - j))
        return MV1_STOPPED + (j - fe) * (MV1_LAST - MV1_STOPPED) / float(nf - 1 - fe)
    if e["mode"] == "fade":
        return float(e["end_file"]) - sum(fade_rate(spec, e, q) for q in range(j + 1, nf))
    raise ValueError(e["mode"])


def fade_rate(spec, e, j: int) -> float:
    """Files per output frame of the fading Earth: 1 (the render's 6 deg/s) until the fade word, then an exponential fall."""
    f0 = V.word_t(spec, e["fade_word"]) * FPS
    return 1.0 if j <= f0 else math.exp(-(j - f0) / float(e["tau_frames"]))


def earth_rate(spec, e, j: int) -> float:
    """The turning of the ground of Earth `e` at output frame j, as a share of the render's own rate (1 = 6 deg/s)."""
    if e["mode"] == "still":
        return 0.0
    if e["mode"] == "fade":
        return fade_rate(spec, e, j)
    p = earth_position(spec, e, j)
    return 1.0 if p <= MV1_LAST_TURNING else max(0.0, (MV1_STOPPED - p) / (MV1_STOPPED - MV1_LAST_TURNING)) if p < MV1_STOPPED else 0.0


def earth_alpha(spec, e, t: float) -> float:
    return V.fade_in(spec, e["cue"], t)


def earth_tile(spec, e, j: int):
    """(tile float 0..255, [(file, weight)]) of Earth `e` at output frame j."""
    p = earth_position(spec, e, j)
    n0 = int(math.floor(p + 1e-9))
    w = p - n0
    if w < 1e-6 or n0 >= MV1_LAST:
        return tile(spec, min(n0, MV1_LAST)), [(min(n0, MV1_LAST), 1.0)]
    return tile(spec, n0) * (1.0 - w) + tile(spec, n0 + 1) * w, [(n0, round(1.0 - w, 6)), (n0 + 1, round(w, 6))]


def to_tile(spec, e, p):
    (cx, cy, r), half, size, k = tile_geometry(spec)
    return (e["centre"][0] + (p[0] - cx) * k, e["centre"][1] + (p[1] - cy) * k)


_EQ = {}


def equator_path(spec, e):
    """Frame points of the equator's visible arc across the small Earth `e`, west to east (left to right): the spin arrow's path."""
    key = e["id"]
    if key not in _EQ:
        pts = []
        for lon in np.arange(-180.0, 180.0, 1.0):
            p, ok = V.screen(MV1_SPEC, 0, float(lon), 0.0)
            if ok:
                pts.append(p)
        pts.sort()
        (cx, cy, r), *_ = tile_geometry(spec)
        a0, a1 = (float(x) for x in spec["earths"]["arrow_span"])          # in disc radii from the centre: the arrow stays on the lit side
        pts = [p for p in pts if cx + a0 * r <= p[0] <= cx + a1 * r]
        _EQ[key] = [to_tile(spec, e, p) for p in pts]
    return _EQ[key]


def arrow_on(cv, pts, colour, a, width, head, grow=1.0):
    """An arrow along the polyline `pts`, drawn to the share `grow` of its length, with a dark casing so that it reads over cloud."""
    if a <= 0.003 or len(pts) < 2:
        return
    seg = [0.0]
    for p0, p1 in zip(pts, pts[1:]):
        seg.append(seg[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    tot = seg[-1] * grow
    if tot < head * 1.15:
        return

    def at(d):
        for k in range(1, len(pts)):
            if seg[k] >= d or k == len(pts) - 1:
                f = (d - seg[k - 1]) / max(seg[k] - seg[k - 1], 1e-9)
                return (pts[k - 1][0] + (pts[k][0] - pts[k - 1][0]) * f, pts[k - 1][1] + (pts[k][1] - pts[k - 1][1]) * f)
    tip, tail = at(tot), at(tot - head)
    ang = math.atan2(tip[1] - tail[1], tip[0] - tail[0])
    base = (tip[0] - head * math.cos(ang), tip[1] - head * math.sin(ang))
    body = [pts[0]] + [p for k, p in enumerate(pts[1:], 1) if seg[k] <= tot - head] + [base]
    wing = head * 0.62

    def shape(lay, colour_, grow_px):
        pa = (base[0] + (wing + grow_px) * math.sin(ang), base[1] - (wing + grow_px) * math.cos(ang))
        pb = (base[0] - (wing + grow_px) * math.sin(ang), base[1] + (wing + grow_px) * math.cos(ang))
        tp = (tip[0] + grow_px * 1.6 * math.cos(ang), tip[1] + grow_px * 1.6 * math.sin(ang))
        B.poly(lay, body, colour_, 1.0, width + 2 * grow_px)
        B.tile(lay, (min(tp[0], pa[0], pb[0]) - 2, min(tp[1], pa[1], pb[1]) - 2, max(tp[0], pa[0], pb[0]) + 2, max(tp[1], pa[1], pb[1]) + 2),
               lambda d, q: d.polygon([q(tp), q(pa), q(pb)], fill=B.col(colour_, 1.0)))
    D.one_layer(cv, a * 0.55, lambda lay: shape(lay, K.BG, 3.0))
    D.one_layer(cv, a, lambda lay: shape(lay, colour, 0.0))


def flow_paths(spec, e):
    """The three short ocean arrows of shot 02 (same latitudes and longitudes), on the stopped ground of the small Earth."""
    out = []
    for fa in e["flow_arrows"]:
        pts = []
        for lon in np.linspace(fa["lon0"], fa["lon1"], 24):
            p, ok = V.screen(MV1_SPEC, MV1_LAST - 1, float(lon), float(fa["lat"]))
            if ok:
                pts.append(to_tile(spec, e, p))
        out.append(pts)
    return out


def plate_04(spec, j: int):
    """The picture of shot 04's frame j (uint8) and its input records: black, with each small Earth at its own strength."""
    t = j / FPS
    (cx, cy, r), half, size, k = tile_geometry(spec)
    ph = np.zeros((H, W, 3), np.float32)
    recs = []
    for e in spec["earths"]["items"]:
        a = earth_alpha(spec, e, t)
        if a <= 0.003:
            continue
        tl, files = earth_tile(spec, e, j)
        x0, y0 = int(round(e["centre"][0] - size / 2.0)), int(round(e["centre"][1] - size / 2.0))
        sx0, sy0 = max(0, -x0), max(0, -y0)
        x1, y1 = min(W, x0 + size), min(H, y0 + size)
        reg = ph[y0 + sy0:y1, x0 + sx0:x1]                      # the lighter of the two: neighbouring crops share a few px of black margin
        ph[y0 + sy0:y1, x0 + sx0:x1] = np.maximum(reg, tl[sy0:sy0 + (y1 - y0 - sy0), sx0:sx0 + (x1 - x0 - sx0)] * a)
        for n, w in files:
            recs.append({"earth": e["id"], "file": f"mv-1_{n:04d}.png", "number": n, "png_sha256": mv1(n)[1]["png_sha256"], "weight": w,
                         "strength": round(a, 4)})
    return np.clip(np.rint(ph), 0, 255).astype(np.uint8), recs


def chip_boxes(spec, t: float) -> list:
    """(box, strength) of the three case tiles' panels: one height for all three (a string without a descender would otherwise get a lower panel)."""
    out = []
    with revision():
        for e in V.text_elements(spec):
            if not e.get("chip"):
                continue
            a = V.alpha_of(spec, e, t)
            if a < 0.003:
                continue
            x0, y0, x1, y1 = V.panel_box(V.element_prims(spec, e, t), 0)
            pad = float(e.get("pad", 12))
            base = float(e["xy"][1])
            out.append(((x0 - pad, base - P.cap_px(e["role"]) - pad, x1 + pad, base + float(spec["earths"]["chip_descent_px"]) + pad), a))
    return out


def shapes_04(spec, j: int) -> Image.Image:
    """The drawn marks of shot 04 under its text: the three waiting rings, the spin arrows and the stopped Earth's flow arrows."""
    t = j / FPS
    cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
    er = spec["earths"]
    ring_a = V.fade_in(spec, er["rings_cue"], t)
    for b, a in chip_boxes(spec, t):
        B.tile(cv, b, lambda d, q, b=b, a=a: d.rounded_rectangle([q((b[0], b[1])), q((b[2], b[3]))], radius=10 * S2, fill=B.col(K.PANEL, 0.92 * a),
                                                                  outline=B.col(K.LINE, a), width=2 * S2), pad=4)
    for e in er["items"]:
        a = earth_alpha(spec, e, t)
        ra = ring_a * (1.0 - a)
        if ra > 0.003:
            B.disc(cv, tuple(e["centre"]), float(er["radius_px"]), None, ra * 0.8, K.STOPPED, 3)
        if a <= 0.003:
            continue
        rate = earth_rate(spec, e, j)
        if e["mode"] != "still":
            arrow_on(cv, equator_path(spec, e), K.SKY, a, float(er["arrow_width"]), float(er["arrow_head"]), rate)
        if e["mode"] == "stop":
            fe = int(round(V.word_t(spec, e["stop_word"]) * FPS)) + int(e.get("stop_after_frames", 1))
            fa = P.ease((j - (fe + 2)) / 8.0) * a
            for pts in flow_paths(spec, e):
                arrow_on(cv, pts, K.SKY, fa, float(er["flow_width"]), float(er["flow_head"]))
    return cv


def frame_04(spec, j: int):
    ph, recs = plate_04(spec, j)
    cv = shapes_04(spec, j)
    with revision():
        cv.alpha_composite(V.canvas(spec, j))
    fr, a = X.composite_over(ph, cv, 2)
    return fr, a, ph, recs


# ------------------------------------------------------------------ shot 65: the end card, reached by a dissolve and left by a fade
_CARD = {}


def card_setup(spec):
    if "spec" not in _CARD:
        import rollout as RO      # noqa: F401  (registers the scenes; rollout2 is imported by it)
        import spec as S
        import grounds as G
        import finish as F
        cs = S.load_valid(65)
        for c in cs["cues"]:
            c["t"] = -1.0                      # every credit is on the card from its first frame: the dissolve brings the whole card
        _CARD.update(spec=cs, params=G.load_params(), vig=F.vignette_mask(float(G.load_params()["vignette"]["strength"])), RO=RO)
    return _CARD


def card_frame(spec, i: int) -> np.ndarray:
    """The vector lane's end card at frame i, finished by that lane's own compositor, without the corner tag."""
    c = card_setup(spec)
    if c.get("last", (None,))[0] == i:                 # both tag variants take the same card frame
        return c["last"][1]
    RO = c["RO"]
    orig = RO.SCENES[65]

    def scene(sp, t):
        pr, st = orig(sp, t)
        return [p for p in pr if p.get("key") != "case_tag"], st
    RO.SCENES[65] = scene
    try:
        prev = P.scene(c["spec"], max(0, i - P.SHUTTER) / FPS)[1] if i else None
        fr, _ = P.render_frame(c["spec"], c["params"], i, int(spec["frames"]), c["vig"], prev)
    finally:
        RO.SCENES[65] = orig
    c["last"] = (i, fr)
    return fr


_S64 = {}


def earth_tail(spec, k: int, variant: str):
    """The picture of shot 64 continued by k + 1 frames past its last one (its own overlays in their last state), WITH that variant's tag
    of shot 64: what the dissolve of shot 65 leaves behind. (frame, record)."""
    src = spec["dissolve"]["from"]
    if "spec" not in _S64:
        if src.get("revision"):
            _S64["spec"] = load(64)
        else:
            _S64["spec"] = V.load(64)
    s64 = _S64["spec"]
    i = int(s64["frames"]) + k
    if src.get("revision"):
        with revision():
            fr = V.render_frame(s64, i)
        states = tag_states(s64, variant, i / FPS)
    else:
        fr = V.render_frame(s64, i)                 # the accepted spec draws its own tag
        states = []
    fr, _ = tag_over(fr, None, states)
    _, rec = V.input_frame(s64, i)
    return fr, rec


def dissolve_weight(spec, i: int) -> float:
    """The card's share of frame i: (i + 1) / n over the first n frames, 1 afterwards."""
    n = int(spec["dissolve"]["frames"])
    return min(1.0, (i + 1) / float(n))


def fade_weight(spec, i: int) -> float:
    """The picture's strength at frame i: 1 until the last n frames, then falling in equal steps to 0 on the last frame."""
    n = int(spec["fade_out"]["frames"])
    nf = int(spec["frames"])
    return 1.0 if i < nf - n else (nf - 1 - i) / float(n)


def frame_65(spec, i: int, variant: str):
    """The finished frame i of shot 65 for a tag variant, and its input records."""
    card = card_frame(spec, i)
    card, _ = tag_over(card, None, tag_states(spec, variant, i / FPS))
    w = dissolve_weight(spec, i)
    recs = [{"source": "vector lane scene 65", "weight": round(w, 6)}]
    out = card.astype(np.float32)
    if w < 1.0:
        ef, rec = earth_tail(spec, i, variant)
        out = ef.astype(np.float32) * (1.0 - w) + out * w
        recs.append({"source": "shot 64 continued", "file": rec["file"], "number": rec["number"], "png_sha256": rec["png_sha256"], "weight": round(1.0 - w, 6)})
    out = out * fade_weight(spec, i)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8), recs


# ------------------------------------------------------------------ one frame of any shot, without the tag
def core_frame(spec, i: int):
    """(frame, overlay alpha or None, plate or None, [input records]) without the corner tag (shot 65 is made whole by frame_65)."""
    n = int(spec["shot"])
    if n == 3:
        return frame_03(spec, i)
    if n == 4:
        return frame_04(spec, i)
    with revision():
        fr, a, ph = (D.render_frame if n == 2 else V.render_frame)(spec, i, True)
        _, rec = V.input_frame(spec, i)
    return fr, a, ph, [dict(rec, weight=1.0)]


def final_frame(spec, i: int, variant: str):
    if int(spec["shot"]) == 65:
        fr, recs = frame_65(spec, i, variant)
        return fr, None, None, recs
    fr, a, ph, recs = core_frame(spec, i)
    fr, a = tag_over(fr, a, tag_states(spec, variant, i / FPS))
    return fr, a, ph, recs


# ------------------------------------------------------------------ this revision's own rules
def text_blocks(spec, i: int) -> list:
    """The text blocks on screen at frame i, the corner tag apart: text boxes (and the figure inset) nearer than BLOCK_JOIN px are one block."""
    t = i / FPS
    with revision(), D.ctx(spec):
        boxes = [P.text_box(p) for p in V.text_prims(spec, t) if p["alpha"] >= 0.05]
        boxes += [tuple(e["box"]) for e in spec["elements"] if e["type"] == "stake" and V.alpha_of(spec, e, t) >= 0.05]
    groups = []
    for b in boxes:
        hit = [g for g in groups if any(_gap(b, q) < BLOCK_JOIN for q in g)]
        for g in hit:
            groups.remove(g)
        groups.append([b] + [q for g in hit for q in g])
    return groups


def _gap(a, b) -> float:
    dx = max(a[0] - b[2], b[0] - a[2], 0.0)
    dy = max(a[1] - b[3], b[1] - a[3], 0.0)
    return math.hypot(dx, dy)


def block_report(spec) -> dict:
    nf = int(spec["frames"])
    counts = [len(text_blocks(spec, i)) for i in range(nf)]
    mx = max(counts)
    return {"max_blocks": mx, "first_frame_at_max": counts.index(mx), "frames_over_limit": sum(1 for c in counts if c > MAX_BLOCKS), "limit": MAX_BLOCKS,
            "rule": f"text boxes nearer than {BLOCK_JOIN} px are one block; the figure inset with its label is one block; the corner tag is counted apart"}


def full_frames(spec, key_prefix: str, floor: float = 0.93) -> int:
    """The longest run of frames on which the text whose key begins with key_prefix stands at 93 per cent or more of its full strength."""
    best = run = 0
    with revision(), D.ctx(spec):
        for i in range(int(spec["frames"])):
            al = [p["alpha"] for p in V.text_prims(spec, i / FPS) if str(p.get("key", "")).startswith(key_prefix)]
            run = run + 1 if al and min(al) >= floor else 0
            best = max(best, run)
    return best


def lane_problems(spec, frames=None) -> list:
    """The lane's own rule checks on the revision spec (moving.py for 01, pkgd.py for 02 and 03). Shots 04 and 65 have their own."""
    n = int(spec["shot"])
    with revision():
        if n in (2, 3):
            return D.check(spec, frames)
        if n == 1:
            return V.check(spec, frames)
    return []


def placement_04(spec, frames=None) -> list:
    """Shot 04: every text box and panel keeps 24 px from the visible picture, stays in title-safe and off the other texts' panels."""
    out = []
    nf = int(spec["frames"])
    for i in (frames if frames is not None else sorted(set(list(range(0, nf, 6)) + [nf - 1]))):
        t = i / FPS
        ph, _ = plate_04(spec, i)
        vis = L.visible_mask(ph)
        with revision():
            prims = [p for p in V.text_prims(spec, t) if p["alpha"] >= 0.02]
            pans = [(eid, b) for eid, b, a in V.panels(spec, t) if a >= 0.02]
        pans += [(f"chip{k}", b) for k, (b, a) in enumerate(chip_boxes(spec, t)) if a >= 0.02]
        for key, b in [(p["key"], P.text_box(p)) for p in prims] + [("panel:" + k, b) for k, b in pans]:
            if not X._inside(b, P.SAFE):
                out.append(f"frame {i}: {key} {tuple(round(v) for v in b)} is outside title-safe")
            if L.box_distance(vis, b) < CLEAR:
                out.append(f"frame {i}: {key} is within {CLEAR} px of the visible picture")
    return out


def check(spec) -> list:
    n = int(spec["shot"])
    out = []
    nf = int(spec["frames"])
    timing = json.loads(Path(C.TIMING).read_text(encoding="utf-8"))
    row = next(r for r in timing["shots"] if r["shot"] == n)
    if nf != int(row["frames"]):
        out.append(f"the spec has {nf} frames, timing v5 has {row['frames']}")
    if n in (1, 2, 3):
        out += lane_problems(spec)
    if n == 4:
        with revision():
            out += V.legibility_problems(spec) + V.timing_problems(spec)
        out += placement_04(spec)
        for e in spec["earths"]["items"]:
            ps = [earth_position(spec, e, j) for j in range(nf)]
            if min(ps) < 1 or max(ps) > MV1_LAST + 1e-6:
                out.append(f"earth {e['id']}: file position {min(ps):.1f} to {max(ps):.1f} leaves MV-1 (1 to {MV1_LAST})")
            if any(b < a - 1e-6 for a, b in zip(ps, ps[1:])):
                out.append(f"earth {e['id']}: the file position runs backwards")
        (cx, cy, r), half, size, k = tile_geometry(spec)
        if k > 1.0:
            out.append("a rendered pixel would be enlarged")
    if n == 65:
        if int(spec["dissolve"]["frames"]) - 1 > MV3_LAST - 419:
            out.append("the dissolve needs MV-3 files that were not rendered")
    if n in (1, 2):
        br = block_report(spec)
        if br["frames_over_limit"]:
            out.append(f"{br['frames_over_limit']} frames carry more than {MAX_BLOCKS} text blocks (first at frame {br['first_frame_at_max']}: {br['max_blocks']})")
    return out


# ------------------------------------------------------------------ build
class Encoder:
    """One ffmpeg process fed frame by frame: the lane's ProRes entry (composite.ENCODERS, same arguments as composite.encode_frames), or
    the vector lane's own H.264 settings for the card (finish-params `encode` and finish.ENC_TAGS, as the accepted shot 65 was made)."""

    def __init__(self, path: Path, nf: int, kind: str):
        self.path, self.kind = Path(path), kind
        head = ["ffmpeg", "-v", "error", "-y", "-threads", "2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                "-frames:v", str(nf)]
        if kind == "prores":
            e = C.ENCODERS[L.ENCODER]
            cmd = head + ["-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int"] + C.BT709 + e["args"] + ["-r", str(FPS), str(path)]
        else:
            import finish as F
            import grounds as G
            enc = G.load_params()["encode"]
            cmd = head + ["-c:v", enc["codec"], "-preset", enc["preset"], "-crf", str(enc["crf"]), *F.ENC_TAGS, "-pix_fmt", enc["pix_fmt"], "-r", str(FPS),
                          "-movflags", "+faststart", str(path)]
        self.cmd = cmd
        self.ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, fr):
        self.ff.stdin.write(np.ascontiguousarray(fr).tobytes())

    def close(self):
        self.ff.stdin.close()
        if self.ff.wait() != 0:
            raise RuntimeError("ffmpeg failed")
        return C.tag_colr_range(self.path) if self.kind == "prores" else None


def out_name(n: int) -> str:
    return "shot-65-finished.mp4" if n == 65 else f"shot-{n:02d}.mov"


def variants_differ(spec) -> bool:
    return json.dumps(spec["tags"]["review"], sort_keys=True) != json.dumps(spec["tags"]["contract"], sort_keys=True)


def build(spec, outs: dict) -> dict:
    """Render the shot once and write one clip per tag variant in `outs` ({variant: folder}), each with its manifest and frame records."""
    errs = check(spec)
    declared = list(spec.get("declared_rule_departures", []))
    left = [e for e in errs if not any(d["match"] in e for d in declared)]
    if left:
        raise RuntimeError("; ".join(left[:6]))
    n, nf = int(spec["shot"]), int(spec["frames"])
    kind = "h264" if n == 65 else "prores"
    t0 = time.time()
    enc, recs = {}, {}
    for v, d in outs.items():
        Path(d).mkdir(parents=True, exist_ok=True)
        enc[v] = Encoder(Path(d) / out_name(n), nf, kind)
        recs[v] = []
    for i in range(nf):
        if n == 65:
            per = {v: frame_65(spec, i, v) for v in outs}
            base = None
        else:
            base = core_frame(spec, i)
            per = {}
        for v in outs:
            if n == 65:
                fr, inputs = per[v]
                a = ph = None
            else:
                fr0, a0, ph, inputs = base
                fr, a = tag_over(fr0, a0, tag_states(spec, v, i / FPS))
            r = {"frame": i, "inputs": inputs, "pre_encode_frame_sha256": hashlib.sha256(fr.tobytes()).hexdigest(),
                 "tags": [[tx, round(s, 4)] for tx, s in tag_states(spec, v, i / FPS)]}
            if a is not None:
                free = a <= 0.0
                bad = L.pre_encode_black_problems(fr, ~free)
                if bad:
                    raise RuntimeError(f"frame {i}: {bad[0]}")
                dd = np.abs(fr.astype(np.int16) - ph.astype(np.int16)).max(axis=2)
                r.update(plate_region_sha256=hashlib.sha256(ph[free].tobytes()).hexdigest(),
                         composite_region_sha256=hashlib.sha256(fr[free].tobytes()).hexdigest(), free_pixels=int(free.sum()),
                         differing_pixels=int(((dd > 0) & free).sum()))
            recs[v].append(r)
            enc[v].write(fr)
            if i in spec.get("keep_stills", [0, nf // 2, nf - 1]):
                Image.fromarray(fr).save(Path(outs[v]) / f"shot-{n:02d}-f{i:04d}.png")
    res = {}
    for v, d in outs.items():
        colr = enc[v].close()
        path = Path(d) / out_name(n)
        rp = Path(d) / f"shot-{n:02d}.frame-records.json"
        rp.write_text(json.dumps(recs[v], indent=1) + "\n", encoding="utf-8")
        m = {"shot": n, "state": "maker's state, not accepted", "revision": REV, "tag_variant": v, "tags": spec["tags"][v],
             "clip": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name, "clip_sha256": C.sha256(path), "frames": nf, "fps": FPS, "size": [W, H],
             "wall_seconds": round(time.time() - t0, 1),
             "spec": {"path": str(rev_path(n).relative_to(ROOT)), "sha256": C.sha256(rev_path(n))},
             "timing": {"path": str(Path(C.TIMING).relative_to(ROOT)), "sha256": C.sha256(C.TIMING)},
             "cues": [{"action": c["action"], "t": c["t"], "word_t": c.get("word_t"), "frame": int(round(c["t"] * FPS))} for c in spec["cues"]],
             "retime_log": spec.get("retime_log", []), "forced_moves": spec.get("forced_moves", []),
             "source": spec.get("source"), "carry_source": spec.get("carry_source"),
             "findings_addressed": spec.get("findings", []), "contract_departures": spec.get("contract_departures", []),
             "declared_rule_departures": declared, "rule_check_messages": errs,
             "encoder": {"name": L.ENCODER if kind == "prores" else "vector lane finish-params encode", "command": enc[v].cmd[:-1], "colour_atom": colr,
                         "colour_probe": C.probe_colour(path)},
             "frame_records": {"count": len(recs[v]), "file_sha256": C.sha256(rp),
                               "all_equal_away_from_overlays": (all(r.get("differing_pixels", 0) == 0 for r in recs[v]) if n != 65 else None)},
             "code": C.code_revision(), "code_files_read_by_the_build": L.modules_read()}
        if n != 65:
            with revision():
                m["credit_lines"] = spec["unit"]["lines"]
                m["strings_on_screen"] = sorted({ln for e in V.text_elements(spec) for ln in (e.get("lines") or e["from"]["lines"])} | set(spec["unit"]["lines"])
                                                | {it["text"] for it in spec["tags"][v]})
        if n in (1, 2):
            m["text_blocks"] = block_report(spec)
        if n == 1:
            m["you_full_frames"] = full_frames(spec, "youtext")
        if n == 3:
            m["sky"] = dict(spec["sky"], brake_from_s=V.word_t(spec, spec["sky"]["brake_from"]), total_turn_deg=round(sky_theta(spec, nf / FPS), 3))
        if n == 4:
            (cx, cy, r), half, size, k = tile_geometry(spec)
            m["earths"] = {"tile_px": size, "scale": round(k, 5), "disc_radius_px": round(r * k, 2),
                           "three_discs_share_of_frame": round(3 * math.pi * (r * k) ** 2 / (W * H), 4),
                           "items": [{"id": e["id"], "mode": e["mode"], "first_file_position": round(earth_position(spec, e, 0), 3),
                                      "last_file_position": round(earth_position(spec, e, nf - 1), 3)} for e in spec["earths"]["items"]]}
        if n == 65:
            m["dissolve"] = spec["dissolve"]
            m["fade_out"] = spec["fade_out"]
            m["card"] = {"vector_spec_sha256": C.sha256(HERE.parent / "vector" / "shots" / "shot-65.json"),
                         "every_credit_full_frames": [int(spec["dissolve"]["frames"]) - 1, nf - int(spec["fade_out"]["frames"]) - 1]}
        (Path(d) / f"shot-{n:02d}.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
        res[v] = m
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int, choices=SHOTS)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frames", type=int, nargs="+")
    ap.add_argument("--variant", choices=VARIANTS, default="review")
    ap.add_argument("--out-review", type=Path)
    ap.add_argument("--out-contract", type=Path)
    a = ap.parse_args(argv)
    spec = load(a.shot)
    if a.check:
        errs = check(spec)
        for e in errs:
            print("check:", e)
        print(f"shot {a.shot:02d} ({REV}): {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    if a.still:
        a.still.mkdir(parents=True, exist_ok=True)
        for i in a.frames:
            fr, *_ = final_frame(spec, i, a.variant)
            p = a.still / f"shot-{a.shot:02d}-{REV}-{a.variant}-f{i:04d}.png"
            Image.fromarray(fr).save(p)
            print(p)
        return 0
    outs = {}
    if a.out_review:
        outs["review"] = a.out_review
    if a.out_contract:
        outs["contract"] = a.out_contract
    if not outs:
        ap.error("nothing to do")
    res = build(spec, outs)
    for v, m in res.items():
        print(v, m["clip_sha256"], m["frames"], m["wall_seconds"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
