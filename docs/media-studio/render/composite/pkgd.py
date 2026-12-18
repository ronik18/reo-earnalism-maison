#!/usr/bin/env python3
"""Package D: shot 02 (MV-1 file numbers 252-358, the ground stops) and the PL-2 still-plate shots 03, 04 and 53 (contract v4; amendments 1, 6, 7).

  pkgd.py N --check | --out DIR | --integrity | --report | --cut | --still DIR --frame F      (run with python -I)

Shot 02 is a moving shot built on the machinery of moving.py (read only, imported): the picture layer is the rendered MV-1 frame taken whole
(1920 x 1080 used 1:1, no resampling, no grade); the overlays are drawn on a 2x canvas and composited with straight alpha, so that where an
overlay's alpha is zero the frame is the render's own pixel exactly (`integrity`). The stop is in the render itself (spin 6 deg/s to 11.76 s,
linear to rest at 11.96 s; the cloud shell keeps 6 deg/s): nothing drawn here moves the plate. The overlay elements this module adds to the
kit of moving.py are the cloud-following leader (its end is fixed on the cloud shell, in the shell's own frame, and slides east with it) and
the 'stake' inset (a figure on a ground bar, drawn on the panel; the bar stops dead with the ground, the figure keeps moving east).
Maker's state: engineering clips, not accepted shots. Nothing here decides a rule: the row rule, the clearance rule, the type roles and the
encoder are those of rules.py, limbshots.py and moving.py, read only.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vector"))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import moving as V         # noqa: E402  (this lane, read only: the moving-shot engine)
import limbshots as L      # noqa: E402
import photo as X          # noqa: E402
import pkgb as B           # noqa: E402
import composite as C      # noqa: E402
import pictures as P       # noqa: E402
import rules as RU         # noqa: E402
import tokens as K         # noqa: E402
import earth_spec as ES    # noqa: E402

ROOT = C.ROOT
W, H, FPS = C.W, C.H, C.FPS
S2 = 2
CLEAR = 24
MOVING = (2,)
STILLS = (3, 4, 53)
SHOTS = (2, 3, 4, 53)
CARRY_IDS = ('air', 'airleader', 'sea1', 'sea2', 'sea3', 'sealeader', 'sea')
PL2_FILE = 358
PAD = 100
AGENCIES = ("NASA", "NOAA", "ESA", "ISS")


def spec_path(n):
    return HERE / "shots" / f"shot-{n:02d}.json"


def load(n: int) -> dict:
    spec = V.load(n)
    if n == 2:
        raw1 = json.loads(spec_path(1).read_text(encoding="utf-8"))
        for e in raw1["elements"]:
            if e["id"] in CARRY_IDS:
                c = copy.deepcopy(e)
                c["id"] = "c01_" + e["id"]
                for k in ("cue", "out", "done", "text_cue"):
                    c.pop(k, None)
                c["carry_frames"] = 10
                spec["elements"].append(c)
        spec["carry_source"] = {"shot_01_spec_sha256": C.sha256(spec_path(1)), "ids": list(CARRY_IDS), "fade_frames": 10}
    return spec


# ------------------------------------------------------------------ the still plate PL-2 (MV-1 file 358) and its move
_PL2 = {}
_ORIG_INPUT_FRAME = V.input_frame


def pl2():
    if "a" not in _PL2:
        tmp = {"source": {"clip": "MV-1", "file_first": PL2_FILE, "size": [1920, 1080]}}
        _PL2["a"], _PL2["rec"] = _ORIG_INPUT_FRAME(tmp, 0)
        _PL2["a"] = _PL2["a"].copy()
        _PL2["pad"] = np.pad(_PL2["a"], ((PAD, PAD), (PAD, PAD), (0, 0)))
    return _PL2["a"], _PL2["rec"]


def still_box(spec, i: int) -> tuple:
    """Window of the plate at output frame i: zoom (never above 1.0) and the content shift in px, both linear over the shot (zoom geometric)."""
    m = spec["move"]
    nf = int(spec["frames"])
    p = i / max(nf - 1, 1)
    z = m["from"]["zoom"] * (m["to"]["zoom"] / m["from"]["zoom"]) ** p
    dx = m["from"]["shift"][0] + (m["to"]["shift"][0] - m["from"]["shift"][0]) * p
    dy = m["from"]["shift"][1] + (m["to"]["shift"][1] - m["from"]["shift"][1]) * p
    w, h = W / z, H / z
    cx, cy = W / 2 - dx, H / 2 - dy
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def still_layer(spec, i: int) -> np.ndarray:
    arr, _ = pl2()
    b = still_box(spec, i)
    if all(abs(u - v) < 1e-9 for u, v in zip(b, (0.0, 0.0, float(W), float(H)))):
        return arr
    box = (b[0] + PAD, b[1] + PAD, b[2] + PAD, b[3] + PAD)
    return np.asarray(Image.fromarray(_PL2["pad"]).resize((W, H), Image.LANCZOS, box=box), dtype=np.uint8)


def border_black_problems() -> list:
    a, _ = pl2()
    edge = np.concatenate([a[0].ravel(), a[-1].ravel(), a[:, 0].ravel(), a[:, -1].ravel()])
    return [] if int(edge.max()) <= 2 else [f"the plate's border is not black (max {int(edge.max())}): a move that leaves the plate is refused"]


def window_of(spec, i):
    return still_box(spec, i) if spec.get("kind") == "pkgd-still" else V.window_box(spec, i)


def one_layer(cv, a, draw):
    """Draw with `draw(layer)` at full opacity on a clear layer, then apply the alpha once as the layer's own: a half-transparent shape never shows
    its own shaft through its head."""
    layer = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    draw(layer)
    bb = layer.getbbox()
    if bb is None or a <= 0.003:
        return
    part = layer.crop(bb)
    if a < 0.999:
        al = part.getchannel("A").point(lambda v: int(round(v * a)))
        part.putalpha(al)
    cv.alpha_composite(part, dest=(bb[0], bb[1]))



def geo_arrow(cv, spec, e, t, i):
    """moving.geo_arrow with a head that never turns: no head until the shaft is one head long, the head's direction is the chord of the last head-length of the shaft
    (the final direction), and the arrow's alpha ramps up over the next head length so that nothing pops."""
    a = V.alpha_of(spec, e, t)
    if a <= 0.003:
        return
    pts = V.path_points(spec, e, i)
    g = V.sweep(spec, e["cue"], e["done"], t) if e.get("done") else 1.0
    a = V.fade_out(spec, e.get("out"), t) if e.get("done") else a
    xy = [p for p, ok in pts if ok]
    if len(xy) < 2 or g <= 0.003 or a <= 0.003:
        return
    seg = [0.0]
    for p0, p1 in zip(xy, xy[1:]):
        seg.append(seg[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    hl, w = e.get("head", 30), e.get("width", 8)
    tot = seg[-1] * g
    if tot < hl:
        return
    a *= min(1.0, (tot - hl) / hl) if e.get("done") else 1.0
    if a <= 0.003:
        return

    def at(d):
        for k in range(1, len(xy)):
            if seg[k] >= d or k == len(xy) - 1:
                f = (d - seg[k - 1]) / max(seg[k] - seg[k - 1], 1e-9)
                return (xy[k - 1][0] + (xy[k][0] - xy[k - 1][0]) * f, xy[k - 1][1] + (xy[k][1] - xy[k - 1][1]) * f)
    tip = at(tot)
    tail = at(tot - hl)
    ang = math.atan2(tip[1] - tail[1], tip[0] - tail[0])
    base = (tip[0] - hl * math.cos(ang), tip[1] - hl * math.sin(ang))
    body = [xy[0]] + [p for k, p in enumerate(xy[1:], 1) if seg[k] <= tot - hl] + [base]
    colour = e.get("colour", K.SKY)
    wing = hl * 0.62
    pa = (base[0] + wing * math.sin(ang), base[1] - wing * math.cos(ang))
    pb = (base[0] - wing * math.sin(ang), base[1] + wing * math.cos(ang))
    def draw(lay):
        if len(body) >= 2:
            B.poly(lay, body, colour, 1.0, w)
        B.tile(lay, (min(tip[0], pa[0], pb[0]) - 2, min(tip[1], pa[1], pb[1]) - 2, max(tip[0], pa[0], pb[0]) + 2, max(tip[1], pa[1], pb[1]) + 2),
               lambda d, q: d.polygon([q(tip), q(pa), q(pb)], fill=B.col(colour, 1.0)))
    one_layer(cv, a, draw)


def arrow_head_state(spec, e, i):
    """(tip, direction in degrees, shaft length) of a geoarrow at frame i as geo_arrow draws it, or None while nothing is drawn."""
    t = i / FPS
    pts = V.path_points(spec, e, i)
    xy = [p for p, ok in pts if ok]
    g = V.sweep(spec, e["cue"], e["done"], t) if e.get("done") else 1.0
    seg = [0.0]
    for p0, p1 in zip(xy, xy[1:]):
        seg.append(seg[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    hl = e.get("head", 30)
    tot = seg[-1] * g
    if len(xy) < 2 or tot < hl:
        return None

    def at(d):
        for k in range(1, len(xy)):
            if seg[k] >= d or k == len(xy) - 1:
                f = (d - seg[k - 1]) / max(seg[k] - seg[k - 1], 1e-9)
                return (xy[k - 1][0] + (xy[k][0] - xy[k - 1][0]) * f, xy[k - 1][1] + (xy[k][1] - xy[k - 1][1]) * f)
    tip, tail = at(tot), at(tot - hl)
    return tip, math.degrees(math.atan2(tip[1] - tail[1], tip[0] - tail[0])), tot


@contextlib.contextmanager
def ctx(spec):
    """Inside this block moving.py's own functions see this module's still plate (shots 03, 04, 53) and the carried overlays' eased fade (shot 02)."""
    saved = (V.plate_layer, V.input_file, V.input_frame, V.alpha_of, V.geo_arrow)
    orig_alpha = V.alpha_of
    hy = P.plain_hyphen(True) if spec.get("plain_hyphen") else contextlib.nullcontext()
    hy.__enter__()
    try:
        if spec.get("kind") == "pkgd-still":
            V.plate_layer = lambda sp, i: still_layer(sp, i)
            V.input_file = lambda sp, i: PL2_FILE
            V.input_frame = lambda sp, i: pl2()

        def alpha(sp, e, t):
            if e.get("carry_frames"):
                return 1.0 - P.ease(t * FPS / float(e["carry_frames"]))
            if e.get("start_t") is not None:           # arrives at an explicit time (the arrows' first ink), not on a word's cue
                return X.ease_in(t, float(e["start_t"])) * V.fade_out(sp, e.get("out"), t)
            return orig_alpha(sp, e, t)
        V.alpha_of = alpha
        V.geo_arrow = geo_arrow
        yield
    finally:
        V.plate_layer, V.input_file, V.input_frame, V.alpha_of, V.geo_arrow = saved
        hy.__exit__(None, None, None)


def _w(f):
    def g(spec, *a, **k):
        with ctx(spec):
            return f(spec, *a, **k)
    g.__name__ = f.__name__
    return g


text_distances = _w(lambda spec, frames=None: V.text_distances(spec, frames))
v_rows = _w(lambda spec: V.rows(spec))
v_densest = _w(lambda spec: V.densest(spec))


# ------------------------------------------------------------------ the render's own camera: a pixel to the ground or to the cloud shell
def _cam(spec):
    v, Bm, cam = V.geo(spec)
    return v, Bm, cam


def shell_radius(spec) -> float:
    v, _, _ = _cam(spec)
    return float(v["clouds"]["shell_radius"])


def pixel_to_world(spec, px, py, radius):
    """World point where the camera ray through delivery pixel (px, py) first meets the sphere of this radius (None if it misses)."""
    v, Bm, cam = _cam(spec)
    sw, sh = spec["source"]["size"]
    f = cam["lens_mm"] / cam.get("sensor_mm", 36.0) * sw
    cx, cy = (px - sw / 2) / f, (sh / 2 - py) / f
    d = [cx * Bm[k][0] + cy * Bm[k][1] - Bm[k][2] for k in range(3)]
    n = math.sqrt(sum(c * c for c in d))
    d = [c / n for c in d]
    o = cam["position"]
    b = sum(o[k] * d[k] for k in range(3))
    c0 = sum(o[k] * o[k] for k in range(3)) - radius * radius
    disc = b * b - c0
    if disc < 0:
        return None
    s = -b - math.sqrt(disc)
    return [o[k] + s * d[k] for k in range(3)]


def world_to_lonlat(M, p, radius):
    loc = [sum(M[j][i] * p[j] for j in range(3)) / radius for i in range(3)]
    return math.degrees(math.atan2(loc[1], loc[0])), math.degrees(math.asin(max(-1.0, min(1.0, loc[2]))))


def ground_lonlat(spec, n, px, py):
    """(lon, lat) of the ground under a delivery pixel of input file n (the sphere of radius 1, as moving.screen takes it)."""
    v, _, _ = _cam(spec)
    p = pixel_to_world(spec, px, py, 1.0)
    return None if p is None else world_to_lonlat(ES.planet_matrix(v, ES.frame_time_s(v, n)), p, 1.0)


def cloud_lonlat(spec, n, px, py):
    """(lon, lat) in the cloud shell's own frame of the shell point under a delivery pixel of input file n."""
    v, _, _ = _cam(spec)
    r = shell_radius(spec)
    p = pixel_to_world(spec, px, py, r)
    return None if p is None else world_to_lonlat(ES.cloud_matrix(v, ES.frame_time_s(v, n)), p, r)


def cloud_screen(spec, i: int, lon: float, lat: float):
    """Delivery position at output frame i of a point fixed on the cloud shell, and whether it faces the camera."""
    v, Bm, cam = _cam(spec)
    n = V.input_file(spec, i)
    r = shell_radius(spec)
    pw = ES._mv(ES.cloud_matrix(v, ES.frame_time_s(v, n)), ES.geo_to_local(lon, lat, r))
    d = [pw[k] - cam["position"][k] for k in range(3)]
    Xc = sum(d[k] * Bm[k][0] for k in range(3))
    Yc = sum(d[k] * Bm[k][1] for k in range(3))
    Zc = sum(d[k] * Bm[k][2] for k in range(3))
    sw, sh = spec["source"]["size"]
    f = cam["lens_mm"] / cam.get("sensor_mm", 36.0) * sw
    sx, sy = sw / 2 + f * Xc / (-Zc), sh / 2 - f * Yc / (-Zc)
    bx0, by0, bx1, by1 = V.window_box(spec, i)
    facing = sum(pw[k] * cam["position"][k] for k in range(3)) > r * r
    return ((sx - bx0) * W / (bx1 - bx0), (sy - by0) * H / (by1 - by0)), facing


_CLOUD = {}


def cloud_anchor(spec, e):
    """The shell-frame (lon, lat) of the cloud a leader names by a pixel of one input file (computed once from the render's camera)."""
    key = (spec["shot"], e["id"])
    if key not in _CLOUD:
        c = e["cloud"]
        ll = cloud_lonlat(spec, int(c["file"]), c["px"][0], c["px"][1])
        if ll is None:
            raise RuntimeError(f"{e['id']}: pixel {c['px']} is not on the planet")
        _CLOUD[key] = ll
    return _CLOUD[key]


def cloud_end(spec, e, i):
    lon, lat = cloud_anchor(spec, e)
    return cloud_screen(spec, i, lon, lat)


# ------------------------------------------------------------------ the stake inset
def stake_state(spec, e, t):
    """(tick offset px, figure x px) at time t: the bar moves east with the ground at the figure's speed until the stop word, brakes linearly
    over the render's own 0.2 s, and is then still; the figure goes on at its speed."""
    v = float(e["figure"]["speed_px_s"])
    ts = V.cue(spec, e["stop"])
    b = float(e.get("brake_s", 0.2))
    if t <= ts:
        off = v * t
    elif t < ts + b:
        u = t - ts
        off = v * (ts + u - u * u / (2 * b))
    else:
        off = v * (ts + b / 2)
    t0 = V.cue(spec, e["cue"])
    return off, float(e["figure"]["x0"]) + v * (t - t0)


def draw_stake(cv, spec, e, t):
    a = V.alpha_of(spec, e, t)
    if a <= 0.003:
        return
    x0, y0, x1, y1 = e["box"]
    B.tile(cv, (x0, y0, x1, y1), lambda d, q: d.rounded_rectangle([q((x0, y0)), q((x1, y1))], radius=14 * S2, fill=B.col(K.PANEL, 0.94 * a),
                                                                  outline=B.col(K.LINE, a), width=2 * S2), pad=4)
    bx0, by0, bx1, by1 = e["bar"]
    B.tile(cv, (bx0, by0, bx1, by1), lambda d, q: d.rounded_rectangle([q((bx0, by0)), q((bx1, by1))], radius=5 * S2, fill=B.col(e["colour_bar"], a)), pad=4)
    off, fx = stake_state(spec, e, t)
    span = bx1 - bx0 - 16
    nk = max(1, int(span // float(e["tick_px"])))
    for k in range(nk):
        x = bx0 + 8 + ((k * span / nk + off) % span)
        B.poly(cv, [(x, by0 + 5), (x, by1 - 5)], e["colour_tick"], a, 3)
    fig = e["figure"]
    fy = float(fig["feet_y"])
    hgt = float(fig["height"])
    hr = hgt * 0.14
    head = (fx, fy - hgt + hr)
    neck = (fx, fy - hgt + 2 * hr + 2)
    hip = (fx, fy - hgt * 0.40)
    B.disc(cv, head, hr, None, a, K.INK, 4)
    B.poly(cv, [neck, hip], K.INK, a, 4)
    B.poly(cv, [hip, (fx - 9, fy)], K.INK, a, 4)
    B.poly(cv, [hip, (fx + 9, fy)], K.INK, a, 4)
    sh = (fx, fy - hgt * 0.72)
    B.poly(cv, [sh, (fx - 13, fy - hgt * 0.50)], K.INK, a, 4)
    B.poly(cv, [sh, (fx + 13, fy - hgt * 0.50)], K.INK, a, 4)
    aa = V.fade_in(spec, e["stop"], t) * a
    if aa > 0.003:
        ay = fy - hgt * 0.55
        B.arrow(cv, (fx + 24, ay), (fx + 24 + float(e["arrow_px"]), ay), K.SKY, aa, 6, 18)


def stake_figure_extent(spec, e, t):
    off, fx = stake_state(spec, e, t)
    return fx - 13, fx + 24 + float(e["arrow_px"])


# ------------------------------------------------------------------ the dial and the Sun icon (shot 03)
def _pol(c, r, deg):
    return (c[0] + r * math.cos(math.radians(deg)), c[1] - r * math.sin(math.radians(deg)))    # counter-clockwise on screen from +x


def dial_arc(e):
    """The rotation arrow's path: a counter-clockwise arc of fixed extent; its head sits on the tangent at the end."""
    c, r = tuple(e["c"]), float(e["r"])
    a0, span, rr = float(e.get("a0", 100.0)), float(e.get("span", 270.0)), r * 0.58
    pts = [_pol(c, rr, a0 + span * k / 60) for k in range(61)]
    ang = math.radians(a0 + span)
    t_ = (-math.sin(ang), -math.cos(ang))            # d/dtheta of (cos, -sin): the counter-clockwise direction on screen
    return pts, t_


def draw_dial(cv, spec, e, t):
    a = V.alpha_of(spec, e, t)
    if a <= 0.003:
        return
    c, r = tuple(e["c"]), float(e["r"])
    B.disc(cv, c, r, K.BG, 0.88 * a, K.LINE, 3)
    B.disc(cv, c, r * 0.26, K.EARTH, a, K.EARTH_EDGE, 2)
    pts, (tx, ty) = dial_arc(e)
    hl, wing = 20.0, 12.0
    tip = (pts[-1][0] + tx * 6, pts[-1][1] + ty * 6)
    nx, ny = -ty, tx
    base = (tip[0] - tx * hl, tip[1] - ty * hl)
    tri = [tip, (base[0] + nx * wing, base[1] + ny * wing), (base[0] - nx * wing, base[1] - ny * wing)]

    def draw(lay):
        B.poly(lay, pts[:-1] + [base], K.SKY, 1.0, 5)
        B.tile(lay, (min(q[0] for q in tri), min(q[1] for q in tri), max(q[0] for q in tri), max(q[1] for q in tri)),
               lambda d, q: d.polygon([q(u) for u in tri], fill=B.col(K.SKY, 1.0)))
    one_layer(cv, a, draw)
    ad = V.fade_in(spec, e["dots_cue"], t) * a
    if ad > 0.003:
        for ang, rf, rad in e["dots"]:
            B.disc(cv, _pol(c, r * rf, ang), rad, K.INK, ad)


def sun_geom(e):
    c, r = tuple(e["c"]), float(e["r"])
    return (c[0] - r - 22, c[1] - r - 22, c[0] + r + 22, c[1] + r + 22)


def draw_sun(cv, spec, e, t):
    a = V.alpha_of(spec, e, t)
    if a <= 0.003:
        return
    c, r = tuple(e["c"]), float(e["r"])
    B.disc(cv, c, r, K.SUN, a, None)
    for k in range(8):
        ang = 2 * math.pi * k / 8
        B.poly(cv, [(c[0] + (r + 7) * math.cos(ang), c[1] + (r + 7) * math.sin(ang)), (c[0] + (r + 17) * math.cos(ang), c[1] + (r + 17) * math.sin(ang))], K.SUN, a, 4)
    s = P.ease((t - V.cue(spec, e["cue"])) / 0.4)
    if s > 0.003:
        q = r + 14
        B.poly(cv, [(c[0] - q, c[1] + q), (c[0] - q + 2 * q * s, c[1] + q - 2 * q * s)], K.INK, a, 6)


SHAPES = {"stake": draw_stake, "dial": draw_dial, "sunicon": draw_sun}


def shape_boxes(spec, t):
    out = []
    for e in spec["elements"]:
        a = V.alpha_of(spec, e, t)
        if a < 0.02:
            continue
        if e["type"] == "stake":
            out.append((e["id"], tuple(e["box"]), e))
        elif e["type"] == "dial":
            c, r = e["c"], e["r"]
            out.append((e["id"], (c[0] - r - 4, c[1] - r - 4, c[0] + r + 4, c[1] + r + 4), e))
        elif e["type"] == "sunicon":
            out.append((e["id"], sun_geom(e), e))
    return out


# ------------------------------------------------------------------ one frame
@_w
def mine(spec: dict, i: int) -> Image.Image:
    """The overlay shapes this module adds (the stake inset, the cloud leader, the dial and the Sun icon): under the text layer of moving.canvas."""
    t = i / FPS
    cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
    for e in spec["elements"]:
        if e["type"] in SHAPES:
            SHAPES[e["type"]](cv, spec, e, t)
        elif e["type"] == "cloudleader":
            a = V.alpha_of(spec, e, t)
            if a > 0.003:
                end, ok = cloud_end(spec, e, i)
                if ok:
                    B.poly(cv, [tuple(e["from"]), end], K.INK, a, 3)
                    B.disc(cv, end, 5, K.INK, a)
    return cv


@_w
def canvas(spec: dict, i: int) -> Image.Image:
    cv = mine(spec, i)
    cv.alpha_composite(V.canvas(spec, i))
    return cv


@_w
def render_frame(spec, i, want=False):
    ph = V.plate_layer(spec, i)
    fr, a = X.composite_over(ph, canvas(spec, i), 2)
    return (fr, a, ph) if want else fr


# ------------------------------------------------------------------ rules (those of moving.py, plus the elements this module adds)
def stakes(spec):
    return [e for e in spec["elements"] if e["type"] == "stake"]


@_w
def own_problems(spec: dict, frames=None) -> list:
    out = []
    nf = int(spec["frames"])
    frames = frames if frames is not None else V.frames_to_check(spec)
    allt = [ln for e in V.text_elements(spec) for ln in (e.get("lines") or e["from"]["lines"])] + list(spec["unit"]["lines"]) + [spec["case_tag"]]
    for ln in allt:
        if re.search(r"\d", ln.replace("Case 1:", "").replace("Case 2:", "").replace("Case 3:", "")):
            out.append(f"text {ln!r}: no number on screen (R-A2): the plan row and the contract give none for this shot")
        if any(a in ln for a in AGENCIES):
            out.append(f"text {ln!r}: no agency named")
    for e in spec["elements"]:
        if e["type"] == "geoarrow" and not e["lon1"] > e["lon0"]:
            out.append(f"{e['id']}: an ocean arrow points east (contract es01 must_not_show: west relative to the ground)")
    if spec.get("kind") == "pkgd-still":
        out += border_black_problems()
        z = min(spec["move"]["from"]["zoom"], spec["move"]["to"]["zoom"])
        if z < 0.95 - 1e-9 or max(spec["move"]["from"]["zoom"], spec["move"]["to"]["zoom"]) > 1.0 + 1e-9:
            out.append(f"zoom {z} is outside 0.95 to 1.0 (a rendered pixel is never enlarged; the planet keeps a third of the frame)")
            return out
    tb = P.tag_box({"strings": {}, "case_tag": spec["case_tag"]})
    for i in frames:
        i = min(max(i, 0), nf - 1)
        t = i / FPS
        vis = L.visible_mask(V.plate_layer(spec, i))
        texts = [(p["key"], P.text_box(p)) for p in V.text_prims(spec, t) if p["alpha"] >= 0.02 and p.get("part") != "tag"]
        panels = [("panel:" + eid, b) for eid, b, a in V.panels(spec, t) if a >= 0.02]
        for sid, b, e in shape_boxes(spec, t):
            if not X._inside(b, P.SAFE):
                out.append(f"frame {i}: {sid} {tuple(round(v) for v in b)} is outside title-safe {P.SAFE}")
            if b[3] > 905 and e["type"] == "stake":
                out.append(f"frame {i}: the stake inset reaches {b[3]}, the panel limit is 905")
            if L.box_distance(vis, b) < CLEAR:
                out.append(f"frame {i}: {sid} is within {CLEAR} px of the visible planet")
            for k, tb_ in texts + panels:
                inside = b[0] <= tb_[0] and b[1] <= tb_[1] and tb_[2] <= b[2] and tb_[3] <= b[3]
                if k.startswith("schem") and inside:
                    continue
                if X._overlap((b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1), tb_):
                    out.append(f"frame {i}: {k} overlaps {sid}")
            if b[1] < tb[3] + 1 and b[0] < tb[2]:
                out.append(f"frame {i}: {sid} overlaps the case tag")
            if e["type"] == "stake":
                fl, fr_ = stake_figure_extent(spec, e, t)
                if fl < e["bar"][0] or fr_ > e["bar"][2]:
                    out.append(f"frame {i}: the figure ({fl:.0f}-{fr_:.0f}) leaves the ground bar {e['bar'][0]}-{e['bar'][2]}")
            if e["type"] == "dial":
                c = e["c"]
                for ang, rf, rad in e["dots"]:
                    p_ = _pol(c, e["r"] * rf, ang)
                    if not (b[0] <= p_[0] <= b[2] and b[1] <= p_[1] <= b[3]):
                        out.append(f"{sid}: a star dot lies off the dial")
        for e in spec["elements"]:
            if e["type"] == "cloudleader" and V.alpha_of(spec, e, t) >= 0.02:
                end, ok = cloud_end(spec, e, i)
                if not ok:
                    out.append(f"frame {i}: {e['id']} ends on the far side")
                elif not vis[int(min(max(end[1], 0), H - 1)), int(min(max(end[0], 0), W - 1))]:
                    out.append(f"frame {i}: {e['id']} ends off the visible planet")
                for k, tb_ in texts:
                    if X._overlap((end[0] - 6, end[1] - 6, end[0] + 6, end[1] + 6), tb_):
                        out.append(f"frame {i}: {e['id']}'s end lies on text {k}")
    return out


@_w
def check(spec: dict, frames=None) -> list:
    nf = int(spec["frames"])
    fr = sorted(set(frames if frames is not None else V.frames_to_check(spec)) | (set(range(0, 12)) if spec["shot"] == 2 else set()))
    if spec.get("kind") == "pkgd-still":
        base = V.spec_problems(spec)
        if any(s.startswith("input frame") for s in base):
            return base
        base += V.legibility_problems(spec) + V.timing_problems(spec) + V.placement_problems(spec, fr)
    else:
        base = V.check(spec, fr)
        if any(s.startswith("input frame") for s in base):
            return base
    return base + own_problems(spec, fr)


# ------------------------------------------------------------------ measures
@_w
def shape_nearest(spec: dict, frames=None) -> dict:
    """Nearest approach to the visible edge (floors 6, 10 and 20) of the ground arrows, the leader ends, the cloud leader's end and the drawn shapes."""
    out = {}
    nf = int(spec["frames"])
    fr = frames if frames is not None else sorted(set(range(0, nf, max(1, nf // 12))) | {nf - 1})
    for floor in (6, 10, 20):
        res = V.shape_distances(spec, frames, floor)
        for i in fr:
            vis = L.luma8(V.plate_layer(spec, i)) >= floor
            for sid, b, e in shape_boxes(spec, i / FPS):
                res[sid] = round(min(res.get(sid, 1e9), L.box_distance(vis, b)), 1)
            for e in spec["elements"]:
                if e["type"] == "cloudleader" and V.alpha_of(spec, e, i / FPS) >= 0.02:
                    end, ok = cloud_end(spec, e, i)
                    if ok:
                        res[e["id"]] = round(min(res.get(e["id"], 1e9), L.box_distance(vis, (end[0], end[1], end[0], end[1]))), 1)
        out[f"floor_{floor}"] = res
    return out


@_w
def integrity(spec: dict, frames=None) -> dict:
    bad, mx, n = 0, 0, 0
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        fr, a, ph = render_frame(spec, i, True)
        free = a <= 0.0
        d = np.abs(fr.astype(np.int16) - ph.astype(np.int16)).max(axis=2)
        bad += int(((d > 0) & free).sum())
        mx = max(mx, int(d[free].max()) if free.any() else 0)
        n += int(free.sum())
    return {"free_pixels": n, "differing_pixels": bad, "max_diff": mx}


def disc_box(rgb) -> dict:
    v = L.visible_mask(rgb)
    ys, xs = np.where(v)
    return {"x0": int(xs.min()), "x1": int(xs.max()), "y0": int(ys.min()), "y1": int(ys.max()), "visible_px": int(v.sum())}


def plate_of(spec, i):
    with ctx(spec):
        return np.asarray(V.plate_layer(spec, i)).copy()


def prims_of(spec, i):
    with ctx(spec):
        return [p for p in V.text_prims(spec, i / FPS)]


def cut_report(spec_next: dict, spec_prev: dict) -> dict:
    """The cut from the last frame of spec_prev to the first frame of spec_next: the plate (disc place and scale at the visible floor, the pixel
    difference of the two delivery pictures), the credit unit, the standing labels and the drawn marks."""
    ip, i0 = int(spec_prev["frames"]) - 1, 0
    a_, b_ = plate_of(spec_prev, ip), plate_of(spec_next, i0)
    da, db = disc_box(a_), disc_box(b_)
    d = np.abs(a_.astype(np.int16) - b_.astype(np.int16))

    def texts(spec, i):
        return [(p["key"], p.get("shown"), [round(v) for v in P.text_box(p)], round(p["alpha"], 3)) for p in prims_of(spec, i)
                if p["alpha"] >= 0.05 and p.get("part") != "tag"]

    def drawn(spec, i):
        with ctx(spec):
            return [f"{e['type']}:{e['id']}" for e in spec["elements"] if e["type"] not in ("text", "morph") and V.alpha_of(spec, e, i / FPS) >= 0.05]
    ta, tb = texts(spec_prev, ip), texts(spec_next, i0)
    ua = [x for x in ta if x[0].startswith("unit")]
    ub = [x for x in tb if x[0].startswith("unit")]
    n = min(len(ua), len(ub))
    return {"last_of_previous": {"shot": spec_prev["shot"], "disc_at_floor_6": da, "window": [round(v, 3) for v in window_of(spec_prev, ip)]},
            "first_of_next": {"shot": spec_next["shot"], "disc_at_floor_6": db, "window": [round(v, 3) for v in window_of(spec_next, i0)]},
            "disc_edge_shift_px": {k: db[k] - da[k] for k in ("x0", "x1", "y0", "y1")},
            "plate_pixel_difference": {"mean_abs": round(float(d.mean()), 4), "max": int(d.max()), "pixels_over_12": int((d.max(axis=2) > 12).sum())},
            "credit_unit": {"previous_lines": [x[1] for x in ua], "next_lines": [x[1] for x in ub],
                            "same_lines_same_boxes": sum(1 for p_, q_ in zip(ua, ub) if p_[1] == q_[1] and p_[2] == q_[2]),
                            "first_boxes_same_place": [x[2][:2] for x in ua][:n] == [x[2][:2] for x in ub][:n]},
            "case_tag": {"previous": spec_prev["case_tag"], "next": spec_next["case_tag"]},
            "standing_texts_previous": [(x[0], x[1], x[2]) for x in ta if not x[0].startswith("unit")],
            "standing_texts_next": [(x[0], x[1], x[2]) for x in tb if not x[0].startswith("unit")],
            "drawn_marks_previous": drawn(spec_prev, ip), "drawn_marks_next": drawn(spec_next, i0)}


# ------------------------------------------------------------------ build
@_w
def build(spec: dict, out_dir: Path) -> dict:
    errs = check(spec)
    if errs:
        raise RuntimeError("; ".join(errs[:6]))
    out_dir.mkdir(parents=True, exist_ok=True)
    n = int(spec["shot"])
    nf = int(spec["frames"])
    still = spec.get("kind") == "pkgd-still"
    path = out_dir / f"shot-{n:02d}.mov"
    t0 = time.time()
    records = []
    dense = V.densest(spec)["frame"]

    def frames():
        for i in range(nf):
            fr, a, ph = render_frame(spec, i, True)
            free = a <= 0.0
            bad = L.pre_encode_black_problems(fr, ~free)
            if bad:
                raise RuntimeError(f"frame {i}: {bad[0]}")
            d = np.abs(fr.astype(np.int16) - ph.astype(np.int16)).max(axis=2)
            fh = hashlib.sha256(fr.tobytes()).hexdigest()
            _, rec = V.input_frame(spec, i)
            records.append({"frame": i, "input_file": rec["file"], "input_number": rec["number"], "input_png_sha256": rec["png_sha256"],
                            "input_rgb_sha256": rec["rgb_sha256"], "pre_encode_frame_sha256": fh,
                            "plate_region_sha256": hashlib.sha256(ph[free].tobytes()).hexdigest(),
                            "composite_region_sha256": hashlib.sha256(fr[free].tobytes()).hexdigest(),
                            "window": [round(v, 3) for v in window_of(spec, i)], "free_pixels": int(free.sum()),
                            "differing_pixels": int(((d > 0) & free).sum())})
            if i in (0, nf - 1, dense):
                Image.fromarray(fr).save(out_dir / f"shot-{n:02d}-f{i:04d}.png")
            yield fr
    C.encode_frames(frames(), nf, path, L.ENCODER)
    tag = C.tag_colr_range(path)
    numbers = [r["input_number"] for r in records]
    sfile = ROOT / spec["source"]["shot_file"]
    wb0, wb1 = window_of(spec, 0), window_of(spec, nf - 1)
    m = {"shot": n, "state": "maker's state, not accepted", "clip": str(path), "clip_sha256": C.sha256(path), "frames": nf, "fps": FPS, "size": [W, H],
         "wall_seconds": round(time.time() - t0, 1),
         "source": {"clip": spec["source"]["clip"], "size": spec["source"]["size"], "plate": "PL-2 = MV-1 file 358 (still)" if still else None,
                    "window_first_frame": [round(v, 3) for v in wb0], "window_last_frame": [round(v, 3) for v in wb1],
                    "move": spec.get("move"),
                    "resampling": ("none where the window is the whole frame, else Lanczos (PIL), one pass, window box over the plate padded with its own black"
                                   if still else "none (1:1)"),
                    "scale_source_to_delivery_first_last": [round(W / (wb0[2] - wb0[0]), 5), round(W / (wb1[2] - wb1[0]), 5)],
                    "render_shot_file": {"path": str(sfile.relative_to(ROOT)), "sha256": C.sha256(sfile)},
                    "admission": spec["source"].get("admission"), "first_input": numbers[0], "last_input": numbers[-1],
                    "input_numbers_consecutive": (numbers == list(range(numbers[0], numbers[0] + nf))) if not still else None,
                    "inputs_distinct": (len(set(numbers)) == nf) if not still else None, "still_plate_sha256": pl2()[1]["png_sha256"] if still else None,
                    "input_frame_sha256_in": "the frame-records file (one input per output frame)"},
         "spec": {"path": str(spec_path(n).relative_to(ROOT)), "sha256": C.sha256(spec_path(n))},
         "carry_source": spec.get("carry_source"),
         "timing": {"path": str(Path(C.TIMING).relative_to(ROOT)), "sha256": C.sha256(C.TIMING)},
         "cues": [{"action": c["action"], "t": c["t"], "word_t": c.get("word_t"), "frame": int(round(c["t"] * FPS))} for c in spec["cues"]],
         "forced_moves": spec.get("forced_moves", []), "retime_log": spec.get("retime_log", []),
         "credit_lines": spec["unit"]["lines"], "required_lines": spec["required_lines"],
         "strings_on_screen": sorted({ln for e in V.text_elements(spec) for ln in e["lines"]} | set(spec["unit"]["lines"]) | {spec["case_tag"]}),
         "encoder": {"name": L.ENCODER, "extra": "-bits_per_mb 8000", "colour_atom": tag, "colour_probe": C.probe_colour(path)},
         "declared": {"rule": "24 px at VISIBLE_LUMA_8BIT applies to opaque panels and text standing in the sky; an element inside the halo or on the planet's ground is measured and declared here (no pass or fail)",
                      "text_worst_distance_px_floor_6": V.text_distances(spec),
                      "shapes_nearest_px": shape_nearest(spec)},
         "code": C.code_revision(), "code_files_read_by_the_build": L.modules_read()}
    m["frame_records"] = {"count": len(records), "all_equal_away_from_overlays": all(r["differing_pixels"] == 0 for r in records),
                          "differing_pixels_total": sum(r["differing_pixels"] for r in records), "rows": V.rows(spec), "densest_frame": V.densest(spec)}
    (out_dir / f"shot-{n:02d}.frame-records.json").write_text(json.dumps(records, indent=1) + "\n", encoding="utf-8")
    m["frame_records"]["file_sha256"] = C.sha256(out_dir / f"shot-{n:02d}.frame-records.json")
    (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return m


densest = v_densest
rows = v_rows


@_w
def v_rows_at(spec, i):
    r = V.RU.row_report(V.text_prims(spec, i / FPS))
    return {"items": r["items"], "baselines_plain": r["baselines_plain"], "words": r["words"], "exception_b": r["exception_b"]}


@_w
def drawn_at(spec, i):
    return {f"{e['type']}:{e['id']}" for e in spec["elements"] if e["type"] not in ("text", "morph") and V.alpha_of(spec, e, i / FPS) >= 0.05}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--integrity", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--cut", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, default=0)
    a = ap.parse_args(argv)
    spec = load(a.shot)
    if a.check:
        errs = check(spec)
        for e in errs:
            print("pkgd check:", e)
        print(f"shot {a.shot}: {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    if a.report:
        print(json.dumps({"text": text_distances(spec), "shapes": shape_nearest(spec), "rows": rows(spec), "densest": densest(spec),
                          "cues": [(c["action"], c["t"], c.get("word_t")) for c in spec["cues"]], "forced_moves": spec.get("forced_moves", [])}, indent=1))
        return 0
    if a.cut:
        print(json.dumps(cut_report(spec, load({2: 1, 3: 2, 4: 3, 53: 4}[a.shot])), indent=1))
        return 0
    if a.integrity:
        print(json.dumps(integrity(spec)))
        return 0
    if a.still:
        a.still.mkdir(parents=True, exist_ok=True)
        p = a.still / f"shot-{a.shot:02d}-f{a.frame:04d}.png"
        Image.fromarray(render_frame(spec, a.frame)).save(p)
        print(p)
        return 0
    if a.out:
        print(json.dumps(build(spec, a.out)))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
