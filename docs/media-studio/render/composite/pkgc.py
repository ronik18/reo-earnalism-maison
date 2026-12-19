#!/usr/bin/env python3
"""Package C: plate-and-overlay shots 15, 16 and 19 on PL-4 and PL-5 at 4K (contract v4; amendments 1, 3, 6, 7).

  pkgc.py N --check | --out DIR | --integrity | --report | --still DIR --frame F      (N = 15, 16 or 19; run with python -I)

Built exactly as package B builds (pkgb.py, read only): the 3840 x 2160 plate is cut by a window (zoom 1.0 to 1.1 and a centre) and resampled
with Lanczos to 1920 x 1080, and nothing else: no grading, no sharpening, no painting, no finish, no dither. One difference from the lane's own
window: a window may reach past the plate's edge, and the part past the edge is the plate's own black (the border of every 4K plate is
level 0), so a plate can drift left in a move that keeps its zoom at 1.0 (the plan's "drifts slowly left"). Where an overlay's alpha is
zero the frame is that resampled plate pixel exactly (`integrity`). Overlays are drawn on a 2x canvas with straight alpha and reduced 2x.

The cross-section insets of shots 16 and 19 are flat 2D sections drawn here: the vector kit's 3D ball has one flattening for all its shells,
so it cannot show a sea that moves while the rock stays (shot 19). They carry the caption 'schematic, not to scale'; the exaggerated outline
exists only inside them; the plate carries the true flattening. Maker's state: engineering clips, not accepted shots.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vector"))
sys.path.insert(0, str(HERE))
import limbshots as L      # noqa: E402  (this lane, read only: window, clearance floor, legal-black rules, encoder name)
import photo as X          # noqa: E402
import composite as C      # noqa: E402
import credits as CR       # noqa: E402
import pictures as P       # noqa: E402
import rules as RU         # noqa: E402
import tokens as K         # noqa: E402
import pkgb as B           # noqa: E402  (this lane, read only: the drawing helpers tile, poly, disc, arrow, fade, sweep)
import cutaway as CW       # noqa: E402  (the vector kit, read only: its spin dial)
import rollout as RO       # noqa: E402  (the vector kit, read only: the car, boulder and person glyphs of shot 09)
import geo as G            # noqa: E402  (this lane, read only: the plate cameras)

ROOT = C.ROOT
W, H, FPS = C.W, C.H, C.FPS
S2 = 2
CLEAR = 24
SHOTS = (8, 15, 16, 19, 49, 50, 54)
SHRINK_S = 0.55            # shot 15: the tile shrinks to the corner tag in this long, from its cue
PADX, PADY = 800, 300      # the plate's own black, kept past its edge so a window may drift beyond it
SEA_DARK, SEA_LIGHT = "#0F3A63", "#2A6FA8"
ROCK_DARK, ROCK_LIGHT = "#4D3A2B", "#A07A57"
LIGHT = np.array([-0.45, -0.5, 0.74], np.float32)
LIGHT /= np.linalg.norm(LIGHT)


def spec_path(n):
    return HERE / "shots" / f"shot-{n:02d}.json"


def load(n: int) -> dict:
    L.register_roles()
    raw = json.loads(spec_path(n).read_text(encoding="utf-8"))
    stub = [{"type": "text", "cue": e["cue"]} for e in raw["elements"] if e.get("text_cue") and e.get("cue")]
    r2 = dict(raw, elements=stub)
    timing = C.RT.load_timing(C.TIMING)
    s = RU.retime_spec(r2, timing, C.sha256(C.TIMING), Path(C.TIMING).name)
    row = next(r for r in timing["shots"] if r["shot"] == s["shot"])
    w0 = row["first_word"] - 1
    s["shot_words"] = [[timing["words"]["text"][w0 + j], round(timing["words"]["start_s"][w0 + j] - row["start_frame"] / FPS, 4)] for j in range(row["words"])]
    for k, v in raw.items():
        if k not in s or k in ("plate", "unit", "elements", "notes", "kind", "plates", "plan_text", "strings", "plan_row", "inset", "tag_from"):
            s[k] = v
    return s


cue = B.cue
word_t = B.word_t
fade = B.fade
sweep = B.sweep
col = B.col
poly = B.poly
disc = B.disc
tile = B.tile


def alpha_of(spec, e, t):
    if e.get("dissolve"):                    # a cross-dissolve that ends on a cue: 'dur' seconds before it, in (or out when e['out'])
        d = float(e.get("dur", 0.4))
        k = P.ease((t - (cue(spec, e["dissolve"]) - d)) / d)
        a = 1.0 - k if e.get("out") else k
        if e.get("retire"):
            a *= 1.0 - fade(spec, e["retire"], t)
        return a
    a = fade(spec, e.get("cue"), t)
    if e.get("retire"):
        a *= 1.0 - fade(spec, e["retire"], t)
    return a


# ------------------------------------------------------------------ the picture layer (crop and Lanczos only; the plate's own black past its edge)
_PAD = {}


def pad_of(spec):
    px, py = spec["plate"].get("pad", (PADX, PADY))
    return int(px), int(py)


def plate_pad(spec):
    path = (ROOT / spec["plate"]["path"], pad_of(spec))
    if path not in _PAD:
        _PAD.clear()
        im = L.plate_array(spec)
        px, py = pad_of(spec)
        pad = Image.new("RGB", (im.width + 2 * px, im.height + 2 * py), (0, 0, 0))
        pad.paste(im, (px, py))
        _PAD[path] = pad
    return _PAD[path]


DITHER_MODE = "tpdf-1-level"


def dither_declared(spec) -> bool:
    return spec["plate"].get("dither") == DITHER_MODE


def plate_layer(spec: dict, i: int, plain: bool = False) -> np.ndarray:
    """The plate window (Lanczos). A spec that declares plate 'dither': 'tpdf-1-level' (R15-01) gets the lane's triangular dither of plus and minus
    one level (composite.dither_noise, per frame index) on every non-black pixel, so the 8-bit picture does not band; black stays 0. plain=True is
    the undithered resample the integrity record is measured against."""
    b = L.window_box(spec, i)
    px, py = pad_of(spec)
    box = (b[0] + px, b[1] + py, b[2] + px, b[3] + py)
    ph = np.asarray(plate_pad(spec).resize((W, H), Image.LANCZOS, box=box), dtype=np.uint8)
    if plain or not dither_declared(spec):
        return ph
    v = ph.astype(np.float32)
    d = np.where(v >= 1.0, C.dither_noise(i, v.shape), 0.0)
    return np.clip(np.floor(v + d + 0.5), 0, 255).astype(np.uint8)


def extended_black_px(spec, i: int) -> int:
    """Output pixels of frame i whose source lies beyond the plate's edge (the plate's own flat black, continued; no picture content added)."""
    bx0, by0, bx1, by1 = L.window_box(spec, i)
    k = W / (bx1 - bx0)
    cols = (max(0.0, -bx0) + max(0.0, bx1 - 3840)) * k
    rws = (max(0.0, -by0) + max(0.0, by1 - 2160)) * k
    return int(round(cols * H + rws * W - cols * rws))


def border_max(spec) -> int:
    a = np.asarray(L.plate_array(spec))
    return int(max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()))


# ------------------------------------------------------------------ pixel-array drawing on the 2x canvas
def hexf(c):
    return np.array(P.hexrgb(c), np.float32)


def grid(box):
    """Output-px coordinates of every 2x canvas pixel centre in box (x0, y0, x1, y1), as (xs, ys) 1-D arrays."""
    x0, y0, x1, y1 = box
    return x0 + (np.arange(S2 * (x1 - x0)) + 0.5) / S2, y0 + (np.arange(S2 * (y1 - y0)) + 0.5) / S2


def put(cv, box, rgb, alpha):
    """Alpha-composite float rgb (h, w, 3, 0..255) with straight alpha (h, w, 0..1) onto the canvas at box."""
    if float(alpha.max()) <= 0.003:
        return
    arr = np.concatenate([np.clip(rgb, 0, 255), 255.0 * np.clip(alpha, 0, 1)[..., None]], axis=2)
    tl = Image.fromarray((arr + 0.5).astype(np.uint8), "RGBA")
    cv.alpha_composite(tl, dest=(S2 * box[0], S2 * box[1]))


def cov(d_out):
    """Coverage of a pixel whose centre is d_out output px inside an edge (negative: outside), at 2x canvas pixels."""
    return np.clip(d_out * S2 + 0.5, 0.0, 1.0)


def lam(nx, ny, nz):
    return np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0.0, 1.0)


def ell_dist(dx, dy, a, b):
    """Approximate signed distance (output px, positive inside) of points (dx, dy) from the edge of an ellipse with semi-axes a, b."""
    g = np.sqrt((dx / a) ** 2 + (dy / b) ** 2)
    gr = np.sqrt((dx / a ** 2) ** 2 + (dy / b ** 2) ** 2) / np.maximum(g, 1e-6)
    return np.where(g < 1e-4, min(a, b), (1.0 - g) / np.maximum(gr, 1e-6))


def ellipse_pts(c, a, b, n=240):
    return [(c[0] + a * math.cos(2 * math.pi * k / n), c[1] + b * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]


def body_box(spec):
    c, a, b = spec["inset"]["c"], spec["inset"]["a"], spec["inset"]["b"]
    return (int(c[0] - a - 8), int(c[1] - b - 8), int(c[0] + a + 9), int(c[1] + b + 9))


def draw_body(cv, spec, a):
    """Shot 16's inset: the shaded exaggerated oblate section, its outline, and the circle of the same polar radius (dashed)."""
    ins = spec["inset"]
    cx, cy = ins["c"]
    ea, eb = ins["a"], ins["b"]
    box = body_box(spec)
    xs, ys = grid(box)
    dx, dy = xs[None, :] - cx, ys[:, None] - cy
    c_e = cov(ell_dist(dx, dy, ea, eb))
    u, v = dx / ea, dy / eb
    nz = np.sqrt(np.clip(1.0 - u * u - v * v, 0, 1))
    k = lam(u, v, nz)[..., None]
    rgb = hexf(SEA_DARK) + (hexf(SEA_LIGHT) - hexf(SEA_DARK)) * (0.25 + 0.75 * k)
    put(cv, box, rgb, c_e * 0.96 * a)
    poly(cv, ellipse_pts((cx, cy), ea, eb), K.INK, a, 3.5)
    poly(cv, ellipse_pts((cx, cy), eb, eb, 180), K.INK2, a, 2.5, dash=(14, 10))


def draw_crescents(cv, spec, a):
    """The bulge, shaded: the part of the oblate section outside the circle of the polar radius."""
    ins = spec["inset"]
    cx, cy = ins["c"]
    ea, eb = ins["a"], ins["b"]
    box = body_box(spec)
    xs, ys = grid(box)
    dx, dy = xs[None, :] - cx, ys[:, None] - cy
    c_e = cov(ell_dist(dx, dy, ea, eb))
    c_c = cov(eb - np.hypot(dx, dy))
    w = c_e * (1.0 - c_c)
    rgb = np.broadcast_to(hexf("#BFE4FF"), w.shape + (3,))
    put(cv, box, rgb, w * 0.62 * a)
    poly(cv, ellipse_pts((cx, cy), ea, eb), K.INK, a, 3.5)


def draw_radius(cv, spec, e, t):
    ins = spec["inset"]
    cx, cy = ins["c"]
    end = (cx + ins["a"], cy) if e["which"] == "eq" else (cx, cy - ins["b"])
    g = sweep(spec, e["cue"], e["done"], t)
    if g <= 0.003:
        return
    tip = (cx + (end[0] - cx) * g, cy + (end[1] - cy) * g)
    poly(cv, [(cx, cy), tip], K.INK, 1.0, 4.5)
    disc(cv, (cx, cy), 6, K.INK, 1.0)
    disc(cv, tip, 6, K.INK, 1.0)


def draw_leader(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    poly(cv, [tuple(e["from"]), tuple(e["to"])], K.INK, a, 3)
    disc(cv, tuple(e["from"]), 5, K.INK, a)


# ------------------------------------------------------------------ shot 19: the rock and the sea in section
def sea_extent(ins) -> float:
    return ins["a"] + ins["h0"] * (1 + ins["m"]) + 8


def sigma(spec, t: float) -> float:
    """How far the sea is heaped at the equator (+1) or has slid to the poles (-1). Round 3 (R19-01): the sea stands over the rock's bulge from the
    first frame and its depth does NOT change at 'heaped' (sigma stays 0 until 'then'); only the poleward slide moves it. The rock is never moved."""
    t_then, t_tend, t_poles = (cue(spec, k) for k in ("then", "tend", "poles"))
    end = int(spec["frames"]) / FPS
    ks = [(0.0, 0.0), (t_then, 0.0), (t_tend, -0.35), (t_poles, -0.8), (t_poles + 1.0, -1.0), (max(end, t_poles + 1.1), -1.0)]
    xs, ys = zip(*ks)

    def raw(x):
        return float(np.interp(x, xs, ys))
    return float(np.mean([raw(t + d) for d in np.linspace(-0.25, 0.25, 11)]))


def sea_fields(spec, t):
    ins = spec["inset"]
    cx, cy = ins["c"]
    R = sea_extent(ins)
    box = (int(cx - R), int(cy - R), int(cx + R) + 1, int(cy + R) + 1)
    xs, ys = grid(box)
    dx, dy = xs[None, :] - cx, ys[:, None] - cy
    r = np.hypot(dx, dy)
    c2 = dx * dx / np.maximum(r * r, 1e-9)                       # cos^2 of the angle from the equator
    ea, eb = ins["a"], ins["b"]
    rr = ea * eb / np.sqrt(eb * eb * c2 + ea * ea * (1 - c2))
    hh = ins["h0"] * (1 + ins["m"] * sigma(spec, t) * (3 * c2 - 1) / 2)
    return box, dx, dy, r, rr, rr + hh


def draw_sea(cv, spec, t, a=1.0):
    if a <= 0.003:
        return
    box, dx, dy, r, rr, ro = sea_fields(spec, t)
    c_rock, c_sea = cov(rr - r), cov(ro - r)
    nzs = np.sqrt(np.clip(1.0 - (r / ro) ** 2, 0, 1))
    ks = lam(dx / ro, dy / ro, nzs)[..., None]
    sea = hexf(SEA_DARK) + (hexf(SEA_LIGHT) - hexf(SEA_DARK)) * (0.25 + 0.75 * ks)
    nzr = np.sqrt(np.clip(1.0 - (r / rr) ** 2, 0, 1))
    kr = lam(dx / rr, dy / rr, nzr)[..., None]
    rock = hexf(ROCK_DARK) + (hexf(ROCK_LIGHT) - hexf(ROCK_DARK)) * (0.25 + 0.75 * kr)
    wr = c_rock[..., None]
    ws = (c_sea - c_rock)[..., None]
    tot = np.maximum(c_sea[..., None], 1e-6)
    rgb = (rock * wr + sea * ws) / tot
    edge = np.clip(1.25 * S2 - np.abs(ro - r) * S2 + 0.5, 0, 1)
    rgb = rgb + (hexf(K.INK) - rgb) * (edge[..., None] * 0.92)
    put(cv, box, rgb, np.maximum(c_sea * 0.97, edge * 0.92) * a)


def draw_rockbulge(cv, spec, t, a):
    """'the rock bulge stays': the rock's own bulge outside the circle of its polar radius, tinted, and that circle (dashed)."""
    if a <= 0.003:
        return
    ins = spec["inset"]
    box, dx, dy, r, rr, ro = sea_fields(spec, t)
    cxy = ins["c"]
    w = cov(rr - r) * (1.0 - cov(ins["b"] - r))
    rgb = np.broadcast_to(hexf("#E8C9A0"), w.shape + (3,))
    put(cv, box, rgb, w * 0.6 * a)
    poly(cv, ellipse_pts(tuple(cxy), ins["b"], ins["b"], 180), K.INK2, a, 2.5, dash=(14, 10))


def draw_seaheap(cv, spec, e, t):
    """R19-01: marks the heap the sea ALREADY has over the rock's bulge: the part of the sea's shell outside the circle of its polar outer radius,
    tinted, with that circle dashed. Nothing flows; the depth is unchanged."""
    a = alpha_of(spec, e, t)
    if a <= 0.003:
        return
    ins = spec["inset"]
    box, dx, dy, r, rr, ro = sea_fields(spec, t)
    w = cov(ro - r) * (1.0 - cov(rr - r)) * (1.0 - cov(ins["b"] + ins["h0"] - r))
    rgb = np.broadcast_to(hexf("#BFE4FF"), w.shape + (3,))
    put(cv, box, rgb, w * 0.7 * a)
    poly(cv, ellipse_pts(tuple(ins["c"]), ins["b"] + ins["h0"], ins["b"] + ins["h0"], 180), K.INK2, a, 2.5, dash=(14, 10))


@lru_cache(maxsize=4)
def hold_image(clip, sha, frame, cx, cy, radius, feather):
    """R19-02: the inset of accepted shot 18, cropped from that clip's own frame (verified by its sha256), as an RGBA disc at 2x canvas size."""
    import subprocess
    path = ROOT / clip
    if C.sha256(path) != sha:
        raise RuntimeError(f"{clip}: sha256 is not the accepted clip's")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-i", str(path), "-vf", f"select=eq(n\\,{int(frame)})", "-vframes", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
    x0, y0, x1, y1 = int(cx - radius), int(cy - radius), int(cx + radius) + 1, int(cy + radius) + 1
    crop = Image.fromarray(fr[y0:y1, x0:x1].copy(), "RGB").resize((S2 * (x1 - x0), S2 * (y1 - y0)), Image.LANCZOS)
    yy, xx = np.mgrid[0:crop.height, 0:crop.width]
    d = np.hypot((xx + 0.5) / S2 - (cx - x0), (yy + 0.5) / S2 - (cy - y0))
    al = np.clip((radius - d) / feather, 0.0, 1.0)
    out = crop.convert("RGBA")
    out.putalpha(Image.fromarray((al * 255 + 0.5).astype(np.uint8), "L"))
    return out, (x0, y0)


def draw_hold(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    if a <= 0.003:
        return
    im, (x0, y0) = hold_image(e["clip"], e["clip_sha256"], e["frame"], e["c"][0], e["c"][1], e["radius"], e.get("feather", 10))
    if a < 0.999:
        im = im.copy()
        im.putalpha(Image.fromarray((np.asarray(im.getchannel("A"), np.float32) * a + 0.5).astype(np.uint8), "L"))
    cv.alpha_composite(im, dest=(S2 * x0, S2 * y0))


def dial18_prims(c, r, val, alpha, name, fill=None, needle=None):
    """The film's open-arc spin dial exactly as composite.py draws it for shots 18, 02 and 03: an arc over the top from 210 to -30 degrees,
    a glowing fill to the value, a needle and a hub. No figures."""
    cx, cy = c
    a0, a1 = 210.0, -30.0
    ang = a0 + (a1 - a0) * val
    return [P.L(P.arc_pts((cx, cy), r, a0, a1), K.LINE, 5, alpha, 0.0, name=name + "-arc"),
            P.L(P.arc_pts((cx, cy), r, a0, a0 + (a1 - a0) * val), fill or K.SKY, 7, alpha, 0.6, name=name + "-fill"),
            P.L([(cx, cy), (cx + 0.86 * r * math.cos(math.radians(ang)), cy - 0.86 * r * math.sin(math.radians(ang)))], needle or K.INK, 6, alpha, 0.3,
                name=name + "-needle", dial_value=float(val)),
            P.D((cx, cy), 7, K.INK, alpha, 0.0, name=name + "-hub")]


def glow_rgba(glow: Image.Image, gain: float = 1.5) -> Image.Image:
    """The layer's glow (RGB, 1x) as additive light on the 2x canvas: Gaussian sigma 7.5 px and gain 1.5, the pair that matches shot 18's own bloom
    round its dial to within 20 code values on all but about 130 of the 38,400 pixels of the dial's window."""
    from PIL import ImageFilter
    g = np.asarray(glow.filter(ImageFilter.GaussianBlur(7.5)), np.float32) * gain
    m = np.clip(g.max(axis=2), 0, 255)
    a = m / 255.0
    rgb = np.where(a[..., None] > 0, g * (255.0 / np.maximum(m, 1e-6))[..., None], 0)
    rgba = np.dstack([np.clip(rgb, 0, 255), m]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA").resize((S2 * W, S2 * H), Image.BILINEAR)


def dial18_box(e):
    r = e["r"]
    return (e["c"][0] - r - 8, e["c"][1] - r - 8, e["c"][0] + r + 8, e["c"][1] + 10)


def arc_arrow(cv, c, r, th0, th1, colour, a, grow, width=7, head=30):
    if a <= 0.003 or grow <= 0.003:
        return
    th = th0 + (th1 - th0) * grow
    n = max(2, int(48 * grow))
    pts = [(c[0] + r * math.cos(math.radians(th0 + (th - th0) * k / n)), c[1] - r * math.sin(math.radians(th0 + (th - th0) * k / n))) for k in range(n + 1)]
    sgn = 1.0 if th1 > th0 else -1.0
    tx, ty = -math.sin(math.radians(th)) * sgn, -math.cos(math.radians(th)) * sgn            # tangent in screen coordinates
    px, py = math.cos(math.radians(th)), -math.sin(math.radians(th))                          # outward
    tip = (pts[-1][0] + tx * 6, pts[-1][1] + ty * 6)
    base = (tip[0] - tx * head, tip[1] - ty * head)
    wing = head * 0.62
    tri = [tip, (base[0] + px * wing, base[1] + py * wing), (base[0] - px * wing, base[1] - py * wing)]
    poly(cv, pts[:-1] + [base], K.BG, a * 0.9, width + 6)
    poly(cv, pts[:-1] + [base], colour, a, width)
    tile(cv, (min(p[0] for p in tri), min(p[1] for p in tri), max(p[0] for p in tri), max(p[1] for p in tri)),
         lambda d, q, tri=tri: d.polygon([q(p) for p in tri], fill=col(colour, a)))


POLEWARD = ((15, 48), (-15, -48), (165, 132), (-165, -132))
ARROW_R = 256


def draw_poleward(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    g = P.ease((t - cue(spec, e["cue"])) / 0.8)
    for th0, th1 in POLEWARD:
        arc_arrow(cv, tuple(spec["inset"]["c"]), ARROW_R, th0, th1, K.SKY, a, g)


# ------------------------------------------------------------------ the spin dial (the vector kit's own, drawn at 2x)
@lru_cache(maxsize=96)
def dial_image(r_canvas: int, q: int) -> Image.Image:
    w = int(round(r_canvas / 0.115))
    lay = CW.section_layout(w)
    im = CW._dial_rgba(w, q / 40.0)
    cx, cy = lay["dial"]
    r = lay["dial_r"]
    box = (int(cx - r - 4), int(cy - r - 4), int(cx + r + 5), int(cy + r + 5))
    return im.crop(box)


def dial_value(spec, e, t):
    if e.get("track"):          # a track of (cue + dt, value) knots, eased between: before the first it holds the first, after the last the last
        ks = [(cue(spec, k["at"]) + k.get("dt", 0.0), float(k["v"])) for k in e["track"]]
        if t <= ks[0][0]:
            return ks[0][1]
        for (ta, va), (tb, vb) in zip(ks, ks[1:]):
            if t < tb:
                return va + (vb - va) * P.ease((t - ta) / (tb - ta))
        return ks[-1][1]
    t0 = cue(spec, e["fall"])
    if "rate" in e:
        return max(0.0, e["v0"] - e["rate"] * max(0.0, t - t0))
    return e["v0"] - e["drop"] * P.ease((t - t0) / e["over"])


def dial_box(e):
    r = e["r"]
    return (e["c"][0] - r - 3, e["c"][1] - r - 3, e["c"][0] + r + 3, e["c"][1] + r + 3)


def draw_dial(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    if a <= 0.003:
        return
    q = int(round(min(max(dial_value(spec, e, t), 0.0), 1.0) * 40))
    im = dial_image(int(round(e["r"] * S2)), q)
    if a < 0.999:
        im = im.copy()
        al = np.asarray(im.getchannel("A"), np.float32) * a
        im.putalpha(Image.fromarray(al.astype(np.uint8), "L"))
    cx, cy = e["c"]
    cv.alpha_composite(im, dest=(int(round(S2 * cx - im.width / 2)), int(round(S2 * cy - im.height / 2))))


# ------------------------------------------------------------------ shot 15: the tile that shrinks to the corner tag
def tag_end_box(spec):
    return P.tag_box({"strings": {}, "case_tag": spec["case_tag"]})


def tile_state(spec, e, t):
    """(progress 0..1, alpha) of the title tile: it arrives on its cue and shrinks to the kit's corner tag from the `shrink` cue."""
    a = 1.0                  # a standing case tile is a tag, not a cue-timed label: on screen from frame 0 (root's ruling, group 1 hand-back (c))
    p = P.ease((t - cue(spec, e["shrink"])) / SHRINK_S)
    return p, a


def draw_tile(cv, spec, e, t):
    p, a = tile_state(spec, e, t)
    if a <= 0.003 or p >= 1.0 - 1e-9:
        return
    x0, y0, x1, y1 = tag_end_box(spec)
    wd, ht = x1 - x0, y1 - y0
    s = e["s0"] + (1.0 - e["s0"]) * p
    c0 = e["c0"]
    ce = ((x0 + x1) / 2, (y0 + y1) / 2)
    cx, cy = c0[0] + (ce[0] - c0[0]) * p, c0[1] + (ce[1] - c0[1]) * p
    px0, py0, px1, py1 = cx - wd * s / 2, cy - ht * s / 2, cx + wd * s / 2, cy + ht * s / 2
    bx = (int(px0) - 4, int(py0) - 4, int(px1) + 5, int(py1) + 5)

    def fn(d, q):
        qa, qb = q((px0, py0)), q((px1, py1))
        d.rounded_rectangle([qa[0], qa[1], qb[0], qb[1]], radius=14 * S2 * s, fill=P.hexrgb(K.PANEL) + (int(255 * a * 0.92),),
                            outline=P.hexrgb(K.LINE) + (int(255 * a),), width=max(1, int(round(2.5 * S2 * s))))
        f0 = P.font("tag", 2)
        f = f0.font_variant(size=max(4, int(round(f0.size * s))))
        bx_, by_ = q((px0 + 26 * s, py0 + (P.TAG_PAD[1] + P.CAP["tag"]) * s))
        d.text((bx_, by_), spec["case_tag"], font=f, fill=P.hexrgb(K.INK) + (int(255 * a),), anchor="ls", features=["tnum"])
    tile(cv, bx, fn, pad=0)


# ------------------------------------------------------------------ the text of one frame
def text_prims(spec: dict, t: float) -> list:
    out = []
    show_tag = True
    if spec.get("tag_from"):
        show_tag = t >= cue(spec, spec["tag_from"]) + SHRINK_S - 1e-9
    if show_tag:
        tg = dict(P.tag({"strings": {}, "case_tag": spec["case_tag"]}), plate=P.tag_box({"strings": {}, "case_tag": spec["case_tag"]}))
        out.append(dict(tg, part="tag"))
    u = spec["unit"]
    lead = P.CAP[u["role"]] / 0.727 * u.get("lead_k", 1.15)
    for j, ln in enumerate(u["lines"]):
        kw = {"align": u["align"]} if u.get("align") else {}
        gap = float(u.get("gap3", 0)) if j == 2 else (float(u.get("gap4", 0)) if j == 3 else 0.0)                      # the third statement set a little apart, as shot 18 sets it
        out.append(dict(X._prim("unit", ln, u["role"], (u["xy"][0], u["xy"][1] + j * lead + gap), K.INK2, 1.0, unit=True, **kw), part="unit"))
    for e in spec["elements"]:
        if e["type"] != "text":
            continue
        a = alpha_of(spec, e, t)
        lead = P.CAP[e["role"]] / 0.727 * e.get("lead_k", 1.2)
        kw = {"align": e["align"]} if e.get("align") else {}
        for j, ln in enumerate(e["lines"]):
            out.append(dict(X._prim(f"{e['id']}{j}", ln, e["role"], (e["xy"][0], e["xy"][1] + j * lead), e.get("colour", K.INK), a, **kw), part="text", eid=e["id"]))
    return out


def canvas(spec: dict, i: int, text: bool = True, skip: tuple = ()) -> Image.Image:
    t = i / FPS
    cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
    for e in spec["elements"]:
        ty = e["type"]
        if ty in skip:
            continue
        a = alpha_of(spec, e, t)
        if ty == "body2d":
            draw_body(cv, spec, a)
        elif ty == "crescent":
            draw_crescents(cv, spec, a)
        elif ty == "radius":
            draw_radius(cv, spec, e, t)
        elif ty == "leader":
            draw_leader(cv, spec, e, t)
        elif ty == "seamodel":
            draw_sea(cv, spec, t, a)
        elif ty == "rockbulge":
            draw_rockbulge(cv, spec, t, a)
        elif ty == "poleward":
            draw_poleward(cv, spec, e, t)
        elif ty == "dial":
            draw_dial(cv, spec, e, t)
        elif ty == "seaheap":
            draw_seaheap(cv, spec, e, t)
        elif ty == "hold":
            draw_hold(cv, spec, e, t)
        elif ty == "tile":
            draw_tile(cv, spec, e, t)
        elif ty in DRAWERS:
            DRAWERS[ty](cv, spec, e, t)
    lay = P.Layer()
    for e in spec["elements"]:
        if e["type"] == "dial18" and alpha_of(spec, e, t) > 0.003:
            for p in dial18_prims(tuple(e["c"]), e["r"], min(max(dial_value(spec, e, t), 0.0), 1.0), alpha_of(spec, e, t), e["id"], e.get("fill"), e.get("needle")):
                lay.draw(p)
    if text:
        for p in text_prims(spec, t):
            lay.draw(p)
    cv.alpha_composite(lay.marks)
    cv.alpha_composite(lay.hud)
    if any(e["type"] == "dial18" for e in spec["elements"]) and lay.glow.getbbox() is not None:
        cv.alpha_composite(glow_rgba(lay.glow, next((e.get("glow_gain", 1.5) for e in spec["elements"] if e["type"] == "dial18"), 1.5)))                 # the film's bloom round the open-arc dial (shot 18 draws it in its finishing pass)
    return cv


def render_frame(spec, i, want=False):
    ph = plate_layer(spec, i)
    fr, a = X.composite_over(ph, canvas(spec, i), 2)
    return (fr, a, ph) if want else fr


# ------------------------------------------------------------------ groups 2 and 3: geometry from the plate's own camera (geo.py, read only)
def cam(spec):
    return _cam(spec["plate"]["geo"])


@lru_cache(maxsize=4)
def _cam(name):
    return G.PlateCamera.from_file(name)


def pxy(spec, t, u, v):
    """Plate-normalised (u, v) to output px at time t, through the same window the picture layer uses."""
    bx0, by0, bx1, by1 = L.window_box(spec, t * FPS)
    k = W / (bx1 - bx0)
    return ((u * 3840 - bx0) * k, (v * 2160 - by0) * k)


def at_geo(spec, t, lat, lon, h=0.0):
    c = cam(spec)
    Pw = c.world_of_geo(lat, lon, h)
    u, v, _ = c.project(Pw)
    return pxy(spec, t, u, v), Pw


def hidden_by_planet(spec, Pw) -> bool:
    c = cam(spec)
    o = c.pos
    d = Pw - o
    ln = float(np.linalg.norm(d))
    d = d / ln
    b = float(o @ d)
    disc_ = b * b - float(o @ o - 1.0)
    if disc_ < 0:
        return False
    tt = -b - math.sqrt(disc_)
    return 0 < tt < ln


def lat_segments(spec, t, lat, lon0):
    """The visible parts of the circle of latitude `lat` as polylines in output px."""
    c = cam(spec)
    segs, cur = [], []
    for k in range(0, 361, 2):
        lon = lon0 - 180 + k
        (x, y), Pw = at_geo(spec, t, lat, lon)
        if c.visible(Pw):
            cur.append((x, y))
        elif cur:
            segs.append(cur)
            cur = []
    if cur:
        segs.append(cur)
    return segs


def draw_latlines(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    for lat in e["lats"]:
        for seg in lat_segments(spec, t, lat, e["lon"]):
            poly(cv, seg, K.BG, a * 0.35, 8)
            poly(cv, seg, K.DATA, a * 0.9, 3.5)


def draw_hilite(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    for seg in lat_segments(spec, t, e["lat"], e["lon"]):
        poly(cv, seg, K.BG, a * 0.45, 12)
        poly(cv, seg, K.AMBER, a, 6.5)


def east_start(spec, t, e):
    (x0, y0), _ = at_geo(spec, t, e["lat"], e["lon"])
    (x1, y1), _ = at_geo(spec, t, e["lat"], e["lon"] + 2.0)
    n = math.hypot(x1 - x0, y1 - y0)
    return (x0, y0), ((x1 - x0) / n, (y1 - y0) / n)


def eastarrow_len(e):
    return e["len"] * math.cos(math.radians(e["lat"]))


def draw_eastarrow(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    g = P.ease((t - cue(spec, e["cue"])) / 0.5)
    if a <= 0.003 or g <= 0.003:
        return
    p0, d = east_start(spec, t, e)
    ln = eastarrow_len(e) * g
    p1 = (p0[0] + d[0] * ln, p0[1] + d[1] * ln)
    B.arrow(cv, p0, p1, K.BG, a * 0.6, width=17, head=36)
    B.arrow(cv, p0, p1, K.SKY, a, width=9, head=28)
    disc(cv, p0, 8, K.INK, a, outline=K.BG, ow=2)


def draw_polemark(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    (x, y), _ = at_geo(spec, t, 89.99, e["lon"])
    disc(cv, (x, y), 12, K.BG, a * 0.9, outline=K.INK, ow=4)


def chart_xy(e, lat):
    c = e["plot"]
    return (c["x0"] + (c["x1"] - c["x0"]) * lat / 90.0, c["base"] - (c["base"] - c["top"]) * math.cos(math.radians(lat)))


def draw_chart(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    c = e["plot"]
    poly(cv, [(c["x0"], c["base"]), (c["x1"] + 14, c["base"])], K.INK2, a, 3)
    poly(cv, [(c["x0"], c["base"]), (c["x0"], c["top"] - 18)], K.INK2, a, 3)
    g = sweep(spec, e["curve"], e["curve_done"], t)
    if g > 0.003:
        n = max(2, int(90 * g))
        pts = [chart_xy(e, 90.0 * g * k / n) for k in range(n + 1)]
        poly(cv, pts, K.INK, a, 5)
    for m in e["markers"]:
        am = fade(spec, m["cue"], t)
        if am > 0.003:
            x, y = chart_xy(e, m["lat"])
            disc(cv, (x, y), 10, K.SKY, am, outline=K.INK, ow=3)
    if e.get("guide"):
        ag = fade(spec, e["guide"]["cue"], t)
        x, y = chart_xy(e, e["guide"]["lat"])
        poly(cv, [(x, y), (x, c["base"])], K.AMBER, ag * 0.9, 3, dash=(10, 8))


def chart_box(e):
    c = e["plot"]
    return (c["x0"] - 14, c["top"] - 28, c["x1"] + 26, c["base"] + 14)


# ---- shot 54: the panel, the glyphs sliding east, the layer arrows
def draw_card(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    x0, y0, x1, y1 = e["box"]

    def fn(d, q):
        d.rounded_rectangle([q((x0, y0)), q((x1, y1))], radius=26 * S2, fill=col(K.PANEL, a * 0.94), outline=col(K.LINE, a * 0.8), width=3)
    tile(cv, e["box"], fn)


@lru_cache(maxsize=16)
def sprite_img(kind, scale):
    arr = {"car": RO.car_layer, "boulder": RO.boulder_layer, "person": RO.person_layer}[kind]()
    im = Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    return im.resize((int(round(im.width * scale * S2)), int(round(im.height * scale * S2))), Image.LANCZOS)


def sprite_size(kind, scale):
    arr = {"car": (254, 132), "boulder": (170, 140), "person": (80, 200)}[kind]
    return arr[0] * scale, arr[1] * scale


def slide_px(spec, e, t):
    """Constant speed east from the `slide` cue, eased in over 0.4 s (they start out already moving; no ease out)."""
    s = t - cue(spec, e["slide"])
    if s <= 0:
        return 0.0
    ramp = 0.4
    return e["speed"] * (s * s / (2 * ramp) if s < ramp else s - ramp / 2)


def draw_glyphs(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    if a <= 0.003:
        return
    sl = slide_px(spec, e, t)
    for g in e["items"]:
        im = sprite_img(g["k"], e["scale"])
        if a < 0.999:
            im = im.copy()
            al = np.asarray(im.getchannel("A"), np.float32) * a
            im.putalpha(Image.fromarray(al.astype(np.uint8), "L"))
        w, h = sprite_size(g["k"], e["scale"])
        cv.alpha_composite(im, dest=(int(round(S2 * (g["x"] + sl))), int(round(S2 * (e["bottom"] - h)))))


def glyph_box(e, t=None, spec=None):
    xs = [g["x"] for g in e["items"]]
    ends = [g["x"] + sprite_size(g["k"], e["scale"])[0] for g in e["items"]]
    return (min(xs), e["bottom"] - max(sprite_size(g["k"], e["scale"])[1] for g in e["items"]), max(ends), e["bottom"])


def draw_bar(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    poly(cv, [(e["x0"], e["y"]), (e["x1"], e["y"])], e.get("colour", K.STOPPED), a * e.get("alpha", 0.6), e.get("width", 14))


def draw_hline_arrow(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    g = P.ease((t - cue(spec, e["cue"])) / 0.6)
    if a <= 0.003 or g <= 0.003:
        return
    p0 = (e["x0"], e["y"])
    p1 = (e["x0"] + (e["x1"] - e["x0"]) * g, e["y"])
    B.arrow(cv, p0, p1, K.BG, a * 0.6, width=e.get("width", 9) + 8, head=e.get("head", 28) + 6)
    B.arrow(cv, p0, p1, e.get("colour", K.SKY), a, width=e.get("width", 9), head=e.get("head", 28))


def word_after(spec, word, after=None) -> float:
    """Time of the first narration word `word` that starts after the word `after` (the first match of `word` when `after` is None): the film says 'would' twice."""
    t0 = word_t(spec, "w:" + after) if after else -1.0
    return float(next(t for w, t in spec["shot_words"] if RU.RT.norm(w) == RU.RT.norm(word) and t > t0))


def draw_layers(cv, spec, e, t):
    """Shot 54: the layers' arrows (air, sea, core) with their tail dots; the first is stressed on its own cue (width 9 to 15)."""
    a = alpha_of(spec, e, t)
    g = P.ease((t - cue(spec, e["cue"])) / 0.8)
    if a <= 0.003 or g <= 0.003:
        return
    em = e["emph"] if isinstance(e["emph"], list) else [e["emph"]]            # one stress, or one per arrow on its own word (R54-02): up on its cue, back at its 'off' cue
    for k, ar in enumerate(e["arrows"]):
        st = 0.0
        for m in em:
            if m["idx"] == k:
                on = X.ease_in(t, word_t(spec, "w:" + m["word"])) if m.get("word") else fade(spec, m["cue"], t)
                off = X.ease_in(t, word_after(spec, m["off_word"], m.get("off_after"))) if m.get("off_word") else (fade(spec, m["off"], t) if m.get("off") else 0.0)
                st = max(st, on * (1.0 - off))
        w = 9 + 6 * st
        p0 = (ar["x0"], ar["y"])
        p1 = (ar["x0"] + (ar["x1"] - ar["x0"]) * g, ar["y"])
        B.arrow(cv, p0, p1, K.BG, a * 0.6, width=w + 8, head=36)
        B.arrow(cv, p0, p1, ar["colour"], a, width=w, head=28)
        disc(cv, p0, 9, ar["colour"], a)


def draw_rule(cv, spec, e, t):
    """A hairline (R4-16-01): x0 to x1 at y, in the credit grey at e['alpha'], arriving with the element's cue."""
    a = alpha_of(spec, e, t)
    if a > 0.003:
        poly(cv, [(e["x0"], e["y"]), (e["x1"], e["y"])], K.INK2, a * e.get("alpha", 0.5), e.get("width", 1.5))


def draw_dots(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    for d_ in e["items"]:
        disc(cv, tuple(d_["c"]), 9, d_["colour"], a)


# ---- shots 49 and 50: the ring, the satellite, the marked places
RING_H = 35786.0 / 6378.137


def ring_points(spec, t, n=360):
    out = []
    for k in range(n + 1):
        (x, y), Pw = at_geo(spec, t, 0.0, 360.0 * k / n, RING_H)
        out.append((x, y, hidden_by_planet(spec, Pw)))
    return out


def ring_box(spec, t):
    pts = ring_points(spec, t, 120)
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


_RANGE = {}


def mix_hex(c0, c1, k):
    """c1 at k=0, c0 at k=1 (hex strings)."""
    a, b = P.hexrgb(c0), P.hexrgb(c1)
    return "#%02X%02X%02X" % tuple(int(round(b[i] + (a[i] - b[i]) * min(max(k, 0.0), 1.0))) for i in range(3))


def ring_range(spec):
    """(nearest, farthest) camera distance of the ring in Earth radii: the true spread the far half is drawn smaller and dimmer by."""
    key = spec["plate"]["geo"]
    if key not in _RANGE:
        c = cam(spec)
        ds = [float(np.linalg.norm(c.world_of_geo(0.0, k * 5.0, RING_H) - c.pos)) for k in range(72)]
        _RANGE[key] = (min(ds), max(ds))
    return _RANGE[key]


def ring_far(spec, Pw) -> float:
    """0 at the ring's nearest point, 1 at its farthest (linear in the true distance)."""
    d0, d1 = ring_range(spec)
    return min(max((float(np.linalg.norm(Pw - cam(spec).pos)) - d0) / (d1 - d0), 0.0), 1.0)


def draw_ring(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    if a <= 0.003:
        return
    far = e.get("far")
    cur = []
    segs = []
    for k in range(361):
        (x, y), Pw = at_geo(spec, t, 0.0, float(k), RING_H)
        if not hidden_by_planet(spec, Pw):
            cur.append((x, y, ring_far(spec, Pw) if far else 0.0))
        elif cur:
            segs.append(cur)
            cur = []
    if cur:
        segs.append(cur)
    for sg in segs:
        if not far:
            pts = [(x, y) for x, y, _ in sg]
            poly(cv, pts, K.BG, a * 0.45, 9)
            poly(cv, pts, K.INK2, a, 4)
            continue
        pts_all = [(x, y) for x, y, _ in sg]
        poly(cv, pts_all, K.BG, a * 0.45, far["w_near"] + 4)
        for k0 in range(0, len(sg) - 1, 6):                    # short runs, each at its own distance: far half thinner and dimmer
            run = sg[k0:k0 + 7]
            f = sum(r[2] for r in run) / len(run)
            w = far["w_near"] + (far["w_far"] - far["w_near"]) * f
            al = a * (1.0 - (1.0 - far["a_far"]) * f)
            poly(cv, [(x, y) for x, y, _ in run], mix_hex(K.INK2, K.BG, al), 1.0, w)        # opaque, dimmed by colour: no beads where runs meet


def ring_text_distance(spec, t, box) -> float:
    """Smallest distance from a text box to the drawn ring (its visible points, every half degree)."""
    best = 1e9
    for k in range(721):
        (x, y), Pw = at_geo(spec, t, 0.0, k * 0.5, RING_H)
        if hidden_by_planet(spec, Pw):
            continue
        dx = max(box[0] - x, 0.0, x - box[2])
        dy = max(box[1] - y, 0.0, y - box[3])
        best = min(best, math.hypot(dx, dy))
    return best


def span_s(spec) -> float:
    """Seconds from the first frame to the last: the time one constant-rate lap takes in shot 50 (the dot is back over its start on the last frame)."""
    return (int(spec["frames"]) - 1) / FPS


def sat_lon(spec, e, t):
    """The satellite's longitude. 'lap': 'span' is one lap at ONE angular rate from the first frame to the last (no clamp, no ease, no stop)."""
    if e.get("lap") == "span":
        return float(e["lon"]) + 360.0 * t / span_s(spec)
    return float(e["lon"])


def sat_frac(spec, e, t) -> float:
    return (sat_lon(spec, e, t) - float(e["lon"])) / 360.0


def places_lit_t(spec, e, lon):
    """The time the dot, and with it the tether's foot, is over `lon`."""
    s = next(x for x in spec["elements"] if x["type"] == "sat")
    return span_s(spec) * (((lon - s["lon"]) % 360.0) / 360.0)


def dot_radius(spec, e, Pw) -> float:
    """The dot scales with distance toward the true ratio (nearest/farthest), never below the declared floor that keeps it seen at 390 px."""
    if not e.get("r_near"):
        return 11.0
    d0, _ = ring_range(spec)
    d = float(np.linalg.norm(Pw - cam(spec).pos))
    return max(float(e["r_floor"]), float(e["r_near"]) * d0 / d)


def draw_sat(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    if a <= 0.003:
        return
    lon = sat_lon(spec, e, t)
    (x, y), Pw = at_geo(spec, t, 0.0, lon, RING_H)
    r = dot_radius(spec, e, Pw)
    if e.get("tether"):
        gt = 1.0 if e["tether"] == "start" else P.ease((t - cue(spec, e["tether"])) / 0.6)
        (sx, sy), Pg = at_geo(spec, t, 0.0, lon)
        if gt > 0.003 and cam(spec).visible(Pg):                # the foot is on the near hemisphere only
            ex, ey = sx + (x - sx) * gt, sy + (y - sy) * gt
            poly(cv, [(sx, sy), (ex, ey)], K.BG, a * 0.4, 7, dash=(12, 10))
            poly(cv, [(sx, sy), (ex, ey)], K.INK, a * 0.9, 3, dash=(12, 10))
    if e.get("r_near") and hidden_by_planet(spec, Pw):          # behind the globe: drawn faint, not removed (it keeps moving)
        a *= 0.4
    disc(cv, (x, y), r + 4, K.BG, a * 0.6)
    disc(cv, (x, y), r, K.SKY, a, outline=K.INK, ow=3)


def draw_spot(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    if a <= 0.003:
        return
    (x, y), _ = at_geo(spec, t, 0.0, e["lon"])
    disc(cv, (x, y), 12, None, a * 0.9, outline=K.BG, ow=7)
    disc(cv, (x, y), 10, None, a, outline=K.INK, ow=3)
    disc(cv, (x, y), 3.5, K.INK, a)


def draw_places(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    if a <= 0.003:
        return
    for lon in e["lons"]:
        (x, y), Pw = at_geo(spec, t, 0.0, lon)
        lit = P.ease((t - (places_lit_t(spec, e, lon) - 0.125)) / 0.25)        # brightens as the tether's foot passes
        disc(cv, (x, y), 7, K.DATA, a * (1 - lit) * 0.9, outline=K.BG, ow=2)
        if lit > 0.003:
            disc(cv, (x, y), 11, K.SKY, a * lit * 0.35)
            disc(cv, (x, y), 6.5, K.INK, a * lit, outline=K.SKY, ow=2.5)


def arc3d_points(spec, e, t, g=1.0, n=40):
    """The arrow's path: points of the equator (on='ground') or of the ring (on='ring') from lon0 to lon1, or relative to the dot ('follow')."""
    if e.get("follow"):
        s = next(x for x in spec["elements"] if x["id"] == e["follow"])
        l0, l1 = sat_lon(spec, s, t) + e["d0"], sat_lon(spec, s, t) + e["d1"]
    else:
        l0, l1 = float(e["lon0"]), float(e["lon1"])
    h = RING_H if e["on"] == "ring" else 0.0
    return [at_geo(spec, t, 0.0, l0 + (l1 - l0) * g * k / n, h)[0] for k in range(n + 1)]


def curve_arrow(cv, pts, colour, a, width, head):
    if a <= 0.003 or len(pts) < 3:
        return
    (x1, y1), (x0, y0) = pts[-1], pts[-4]
    n = math.hypot(x1 - x0, y1 - y0) or 1.0
    tx, ty = (x1 - x0) / n, (y1 - y0) / n
    px, py = -ty, tx
    tip = (x1 + tx * 4, y1 + ty * 4)
    base = (tip[0] - tx * head, tip[1] - ty * head)
    wing = head * 0.62
    tri = [tip, (base[0] + px * wing, base[1] + py * wing), (base[0] - px * wing, base[1] - py * wing)]
    body = pts[:-1] + [base]
    poly(cv, body, K.BG, a * 0.8, width + 6)
    poly(cv, body, colour, a, width)
    tile(cv, (min(q[0] for q in tri) - 2, min(q[1] for q in tri) - 2, max(q[0] for q in tri) + 2, max(q[1] for q in tri) + 2),
         lambda d, q, tri=tri: d.polygon([q(v) for v in tri], fill=col(colour, a)))


def draw_arc3d(cv, spec, e, t):
    a = alpha_of(spec, e, t)
    g = P.ease((t - cue(spec, e["cue"])) / 0.6) if e.get("cue") else 1.0
    if a <= 0.003 or g <= 0.003:
        return
    curve_arrow(cv, arc3d_points(spec, e, t, g), K.SKY, a, e.get("width", 6), e.get("head", 26))


def gauge_geom(spec, e, t):
    """Centre and radius of the ring gauge: left of its label, on the label's middle line, as one item with it."""
    pr = [p for p in text_prims(spec, t) if p.get("eid") == e["of"]][0]
    b = P.text_box(pr)
    r = float(e["r"])
    return (b[0] - float(e.get("gap", 16)) - r, (b[1] + b[3]) / 2.0), r


def draw_gauge(cv, spec, e, t):
    a = alpha_of(spec, next(x for x in spec["elements"] if x["id"] == e["of"]), t)
    if a <= 0.003:
        return
    s = next(x for x in spec["elements"] if x["id"] == e["sat"])
    f = min(max(sat_frac(spec, s, t), 0.0), 1.0)
    (cx, cy), r = gauge_geom(spec, e, t)
    n = 96
    full = [(cx + r * math.cos(2 * math.pi * k / n - math.pi / 2), cy + r * math.sin(2 * math.pi * k / n - math.pi / 2)) for k in range(n + 1)]
    poly(cv, full, K.BG, a * 0.5, 9)
    poly(cv, full, K.INK2, a * 0.45, 4)
    m = max(2, int(round(n * f)))
    arc = [(cx + r * math.cos(2 * math.pi * f * k / m - math.pi / 2), cy + r * math.sin(2 * math.pi * f * k / m - math.pi / 2)) for k in range(m + 1)]
    if f > 0.004:
        poly(cv, arc, K.INK, a, 6)
    hx, hy = arc[-1]
    disc(cv, (hx, hy), 5.5, K.SKY, a, outline=K.INK, ow=2)


def draw_strike(cv, spec, e, t):
    g = P.ease((t - (cue(spec, e["cue"]) + e.get("delay", 0.4))) / 0.5)
    if g <= 0.003:
        return
    tx = next(x for x in spec["elements"] if x["id"] == e["of"])
    pr = [p for p in text_prims(spec, t) if p.get("eid") == tx["id"]][0]
    b = P.text_box(pr)
    y = (b[1] + (pr["xy"][1])) / 2 + 2
    x0, x1 = b[0] - 8, b[2] + 8
    poly(cv, [(x0, y), (x0 + (x1 - x0) * g, y)], K.INK, 1.0, 5)


DRAWERS = {"latlines": draw_latlines, "hilite": draw_hilite, "eastarrow": draw_eastarrow, "polemark": draw_polemark, "chart": draw_chart,
           "card": draw_card, "glyphs": draw_glyphs, "bar": draw_bar, "harrow": draw_hline_arrow, "dots": draw_dots, "ring": draw_ring,
           "sat": draw_sat, "layers": draw_layers, "spot": draw_spot, "places": draw_places, "strike": draw_strike,
           "arc3d": draw_arc3d, "gauge": draw_gauge, "rule": draw_rule}


# ------------------------------------------------------------------ the boxes of the drawn shapes (for clearance)
def shape_boxes(spec, t) -> dict:
    """Name -> box (x0, y0, x1, y1) of each drawn shape that is visible at t (alpha 0.02 or more); the title tile is the tag in formation."""
    out = {}
    for e in spec["elements"]:
        a = alpha_of(spec, e, t)
        if a < 0.02:
            continue
        ty = e["type"]
        if ty in ("body2d", "crescent"):
            ins = spec["inset"]
            out[e["id"]] = (ins["c"][0] - ins["a"] - 2, ins["c"][1] - ins["b"] - 2, ins["c"][0] + ins["a"] + 2, ins["c"][1] + ins["b"] + 2)
        elif ty == "seamodel":
            _, dx, dy, r, rr, ro = sea_fields(spec, t)
            ins = spec["inset"]
            sg = sigma(spec, t)
            rx = ins["a"] + ins["h0"] * (1 + ins["m"] * sg)
            ry = ins["b"] + ins["h0"] * (1 - 0.5 * ins["m"] * sg)
            out[e["id"]] = (ins["c"][0] - rx - 2, ins["c"][1] - ry - 2, ins["c"][0] + rx + 2, ins["c"][1] + ry + 2)
        elif ty == "dial":
            out[e["id"]] = dial_box(e)
        elif ty == "dial18":
            out[e["id"]] = dial18_box(e)
        elif ty == "seaheap":
            pass
        elif ty == "poleward":
            c = spec["inset"]["c"]
            out[e["id"]] = (c[0] - ARROW_R * math.cos(math.radians(15)) - 8, c[1] - ARROW_R * math.sin(math.radians(48)) - 12,
                            c[0] + ARROW_R * math.cos(math.radians(15)) + 8, c[1] + ARROW_R * math.sin(math.radians(48)) + 12)
        elif ty == "chart":
            out[e["id"]] = chart_box(e)
        elif ty == "card":
            out[e["id"]] = tuple(e["box"])
        elif ty == "gauge":
            (cx, cy), r = gauge_geom(spec, e, t)
            out[e["id"]] = (cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6)
        elif ty == "leader":
            f, to = e["from"], e["to"]
            out[e["id"]] = (min(f[0], to[0]) - 3, min(f[1], to[1]) - 3, max(f[0], to[0]) + 3, max(f[1], to[1]) + 3)
    return out


# ------------------------------------------------------------------ rules
def frames_to_check(spec):
    nf = int(spec["frames"])
    cf = [int(round(c["t"] * FPS)) for c in spec["cues"]]
    return sorted(set(list(range(0, nf, max(1, nf // 24))) + [nf - 1] + [min(nf - 1, c) for c in cf] + [min(nf - 1, c + 6) for c in cf]))


def element_texts(spec):
    """Every string a text element or the tile sets: element id -> its lines joined by one space."""
    out = {e["id"]: " ".join(e["lines"]) for e in spec["elements"] if e["type"] == "text"}
    for e in spec["elements"]:
        if e["type"] == "tile":
            out[e["id"]] = spec["case_tag"]
    return out


def spec_problems(spec: dict) -> list:
    out = []
    pl = spec["plate"]
    path = ROOT / pl["path"]
    if not path.exists():
        return [f"plate {pl['path']} is missing"]
    if C.sha256(path) != pl["sha256"]:
        out.append("the plate's sha256 is not the one the spec names")
    if Image.open(path).size != (3840, 2160):
        out.append("the plate is not 3840 x 2160")
    if border_max(spec) > 2:
        out.append("the plate's border is not black (level above 2): a window may not reach past its edge")
    for i in range(int(spec["frames"])):
        z, cu, cv = L.window(spec, i)
        b = L.window_box(spec, i)
        zmin = float(spec["plate"].get("min_zoom", 1.0))
        if z < zmin - 1e-9 or z > L.PUSH_MAX or z > spec["plate"]["max_zoom"] + 1e-9:
            out.append(f"frame {i}: zoom {z:.3f} is outside {zmin:.2f} to {min(L.PUSH_MAX, spec['plate']['max_zoom']):.2f} (the review's window limit for this plate)")
            break
        px_, py_ = pad_of(spec)
        if b[0] < -px_ + 1e-6 or b[1] < -py_ + 1e-6 or b[2] > 3840 + px_ - 1e-6 or b[3] > 2160 + py_ - 1e-6:
            out.append(f"frame {i}: the window leaves the plate by more than the black kept past its edge")
            break
    lines = " ".join(" ".join(spec["unit"]["lines"]).split())
    for r in CR.required_lines({"shot": spec["shot"], "plates": [{"id": spec["plate"]["id"], "sha256": spec["plate"]["sha1080_sha256"]}]}):
        if r not in lines:
            out.append(f"credit line {r!r} is required and is not in the unit")
    if spec["unit"]["role"] not in (CR.UNIT_ROLE, "credit"):
        out.append("the unit is set at the credit floor or one step above it")
    texts = element_texts(spec)
    joined = list(texts.values())
    for c in spec["cues"]:
        if c.get("text") and c["text"] not in joined:
            out.append(f"cue {c['action']!r}: the plan's string {c['text']!r} is not on screen word for word (strings on screen: {joined})")
    for k, v in texts.items():
        if any(w in v.lower() for w in ("live", "observed", "photograph", "nasa", "noaa", "estimate", "prediction")) and k != "cap":
            out.append(f"text {v!r} must not present the picture as an observation, name an agency or add a claim")
    if spec["shot"] in (16, 19):
        if not any("schematic, not to scale" in v for v in joined):
            out.append("a cross-section inset is captioned 'schematic, not to scale'")
    return out


def legibility_problems(spec: dict) -> list:
    out = []
    for p in text_prims(spec, int(spec["frames"]) / FPS):
        if p["k"] != "text" or p.get("part") in ("tag",):
            continue
        cap = P.cap_px(p["role"])
        need = X.PHONE_CAP_MIN if p["role"] in ("credit", "inset") else C.PHONE_LABEL_CAP_MIN
        if cap < need:
            out.append(f"{p['key']}: cap height {cap:.1f} px is under {need} (6 or 8 px at 390 px wide)")
    return out


def rows(spec: dict) -> dict:
    r = RU.row_report(text_prims(spec, int(spec["frames"]) / FPS))
    return {"rows": r["items"], "baselines_plain": r["baselines_plain"], "words": r["words"], "exception_b_statements": r["exception_b"],
            "uses_exception_b": bool(r["exception_b"])}


def densest(spec: dict) -> dict:
    """The most words on screen over every frame: its frame, the item count and the plain baselines; also the most items at any frame."""
    best, mx = None, (0, 0)
    for i in range(int(spec["frames"])):
        r = RU.row_report(text_prims(spec, i / FPS))
        key = (r["words"], r["baselines_plain"])
        if best is None or key > best[0]:
            best = (key, i, r)
        if r["items"] > mx[0]:
            mx = (r["items"], i)
    r = best[2]
    return {"frame": best[1], "words": r["words"] + len(spec["case_tag"].split()), "words_include_tag": True, "baselines_plain": r["baselines_plain"],
            "items": r["items"], "baselines_y": [round(y, 1) for y in r["rows"]], "most_items_at_any_frame": mx[0], "most_items_frame": mx[1]}


def plan_for(n: int) -> Path:
    """rules.plan_row_cues looks a row up as '| 8 | T'; the plan writes shots 1 to 9 as '| 08 | T'. For those shots a copy of the plan with the
    row's number written the way the lookup reads it is made in the temp folder (the plan itself is not touched; no rule is changed)."""
    if n >= 10:
        return RU.PLAN
    import re
    import tempfile
    txt = re.sub(rf"^\| 0{n} \| T", f"| {n} | T", RU.PLAN.read_text(encoding="utf-8"), flags=re.M)
    out = Path(tempfile.gettempdir()) / f"pkgc-plan-row-{n}.md"
    out.write_text(txt, encoding="utf-8")
    return out


def timing_problems(spec: dict) -> list:
    out = []
    timing = C.RT.load_timing(C.TIMING)
    out += RU.anchor_problems(spec, timing, plan_for(int(spec["shot"])))
    out += RU.tail_problems(spec) + RU.event_problems(spec) + RU.cue_problems(spec)
    for c in spec["cues"]:
        if c.get("word_t") is not None and c["t"] > c["word_t"] + RU.FRAME_TOL:
            out.append(f"cue {c['action']} is later than its word")
    d = densest(spec)
    if d["most_items_at_any_frame"] > RU.MAX_LINES:
        out.append(f"frame {d['most_items_frame']}: {d['most_items_at_any_frame']} text items (at most {RU.MAX_LINES})")
    return out


def text_distances(spec: dict, frames=None) -> dict:
    """Exact distance from each text element's box to the nearest visible plate pixel (8-bit luma at VISIBLE_LUMA_8BIT), worst frame."""
    nf = int(spec["frames"])
    frames = frames if frames is not None else range(nf)
    worst = {}
    for i in frames:
        i = min(max(i, 0), nf - 1)
        t = i / FPS
        vis = L.visible_mask(plate_layer(spec, i))
        for p in text_prims(spec, t):
            if p["alpha"] < 0.02 or p.get("part") == "tag":
                continue
            d = L.box_distance(vis, P.text_box(p))
            k = p.get("eid") or (p["part"] + ":" + p["shown"])
            if k not in worst or d < worst[k][0]:
                worst[k] = (round(d, 1), i)
    return {k: {"worst_distance_px": v[0], "frame": v[1]} for k, v in worst.items()}


def shape_distances(spec: dict, frames=None, floor: int = None) -> dict:
    """Nearest approach of each drawn shape's box to the visible plate (luma8 at `floor`, default 6), worst frame."""
    nf = int(spec["frames"])
    frames = frames if frames is not None else sorted(set(range(0, nf, max(1, nf // 24))) | {nf - 1})
    res = {}
    for i in frames:
        ph = plate_layer(spec, i)
        vis = L.visible_mask(ph) if floor is None else (L.luma8(ph) >= floor)
        for k, b in shape_boxes(spec, i / FPS).items():
            d = L.box_distance(vis, b)
            if k not in res or d < res[k][0]:
                res[k] = (round(d, 1), i)
    return {k: {"worst_distance_px": v[0], "frame": v[1]} for k, v in res.items()}


def planet_fill(spec, frames=None) -> dict:
    """R-D4: the planet disc's share of the frame (at least a third) and the share of it the overlays cover (under a half)."""
    nf = int(spec["frames"])
    frames = frames if frames is not None else sorted(set(range(0, nf, max(1, nf // 8))) | {nf - 1})
    lo, hi = 1.0, 0.0
    for i in frames:
        fr, a, ph = render_frame(spec, i, True)
        vis = L.visible_mask(ph)
        ys = np.nonzero(vis.any(axis=1))[0]
        h = float(ys.max() - ys.min() + 1) if len(ys) else 0.0
        lo = min(lo, min(math.pi * (h / 2) ** 2, float(W * H)) / (W * H))      # the disc's own area from its limb-to-limb height (a half-lit disc is a whole planet)
        hi = max(hi, float(((a > 0) & vis).sum() / max(vis.sum(), 1)))
    return {"min_disc_share_of_frame": round(lo, 3), "max_overlay_share_of_visible": round(hi, 3)}


def label_contrast(colour: str, under_lum: np.ndarray) -> float:
    """WCAG contrast of a label colour (hex, 0..255 channels) against the brightest 1 per cent of the relative luminance (0..1) behind it.
    The colour is scaled to 0..1 before rel_lum (round 3: it was passed unscaled, so the gate could never fail)."""
    fg = float(C.rel_lum(np.array(P.hexrgb(colour), np.float32)[None] / 255.0)[0])
    bg = float(np.percentile(under_lum, 99))
    return (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)


def placement_problems(spec: dict, frames=None) -> list:
    out = []
    nf = int(spec["frames"])
    frames = frames if frames is not None else frames_to_check(spec)
    for i in frames:
        i = min(max(i, 0), nf - 1)
        t = i / FPS
        ph = plate_layer(spec, i)
        vis = L.visible_mask(ph)
        fr_nt, _ = X.composite_over(ph, canvas(spec, i, text=False, skip=("strike",)), 2)       # the picture under the text: plate and every drawn shape (a strike is the label's own mark, not a background)
        lum = X.luminance(fr_nt)
        prims = [p for p in text_prims(spec, t) if p["alpha"] >= 0.02]
        for p in prims:
            if p.get("part") == "tag":
                continue
            b = P.text_box(p)
            if not X._inside(b, P.SAFE):
                out.append(f"frame {i}: {p['key']} {tuple(round(v) for v in b)} is outside title-safe {P.SAFE}")
            if b[3] > 905 + 1e-6:
                out.append(f"frame {i}: {p['key']} bottom {b[3]:.0f} is below y 905 (the caption zone starts at 929)")
            if L.box_distance(vis, b) < CLEAR:
                out.append(f"frame {i}: {p['key']} {tuple(round(v) for v in b)} is within {CLEAR} px of the plate's visible content (8-bit luma {L.VISIBLE_LUMA_8BIT})")
            if p["alpha"] > 0.999:
                x0, y0, x1, y1 = [int(round(v)) for v in b]
                under = lum[max(0, y0 - 6):y1 + 6, max(0, x0 - 6):x1 + 6]
                ratio = label_contrast(p["colour"], under)
                if ratio < C.CONTRAST_MIN:
                    out.append(f"frame {i}: {p['key']} contrast {ratio:.2f} under {C.CONTRAST_MIN}")
        items = [(p["key"], P.text_box(p)) for p in prims]
        for a_i in range(len(items)):
            for b_i in range(a_i + 1, len(items)):
                if X._overlap((items[a_i][1][0] - 1, items[a_i][1][1] - 1, items[a_i][1][2] + 1, items[a_i][1][3] + 1), items[b_i][1]):
                    out.append(f"frame {i}: {items[a_i][0]} overlaps {items[b_i][0]}")
        for e_ in spec["elements"]:
            if e_["type"] == "arc3d" and alpha_of(spec, e_, t) > 0.02:                 # an arrow lives on the globe or the ring: safe box and clear of every text
                pts = arc3d_points(spec, e_, t)
                ab = (min(q[0] for q in pts) - 14, min(q[1] for q in pts) - 14, max(q[0] for q in pts) + 14, max(q[1] for q in pts) + 14)
                if not X._inside(ab, P.SAFE) or ab[3] > 905:
                    out.append(f"frame {i}: arrow {e_['id']} {tuple(round(v) for v in ab)} leaves the safe box {P.SAFE}")
                for pk, pb in items:                                                    # the path itself (not its bounding box) keeps 10 px off every text
                    near = min(math.hypot(max(pb[0] - q[0], 0.0, q[0] - pb[2]), max(pb[1] - q[1], 0.0, q[1] - pb[3])) for q in pts)
                    if near < 10:
                        out.append(f"frame {i}: text {pk} is {near:.0f} px from arrow {e_['id']} (under 10)")
            if e_["type"] == "ring" and alpha_of(spec, e_, t) > 0.02:
                for pk, pb in items:                                                    # R50-07: no text closer than CLEAR px to the ring's line
                    if pk.startswith("unit"):
                        continue
                    d = ring_text_distance(spec, t, pb)
                    if d < CLEAR:
                        out.append(f"frame {i}: text {pk} is {d:.0f} px from the ring (under {CLEAR})")
                rb = ring_box(spec, t)
                if rb[0] < P.SAFE[0] or rb[2] > P.SAFE[2] or rb[1] < P.SAFE[1] or rb[3] > 905:
                    out.append(f"frame {i}: the ring {tuple(round(v) for v in rb)} leaves the safe box {P.SAFE} (or runs below y 905)")
        for k, sb in shape_boxes(spec, t).items():
            if not X._inside(sb, (0, 0, W, H)) or sb[2] > P.SAFE[2] + 1e-6:
                out.append(f"frame {i}: shape {k} {tuple(round(v) for v in sb)} leaves title-safe on the right")
            if L.box_distance(vis, sb) < CLEAR:
                out.append(f"frame {i}: shape {k} {tuple(round(v) for v in sb)} is within {CLEAR} px of the plate's visible content")
            if k in ("dial", "dial18", "poleward"):
                for pk, pb in items:
                    if X._overlap(sb, pb):
                        out.append(f"frame {i}: text {pk} overlaps shape {k}")
        if out:
            break
    return out


def check(spec: dict, frames=None) -> list:
    out = spec_problems(spec)
    if any("missing" in p for p in out):
        return out
    out = out + legibility_problems(spec) + timing_problems(spec) + placement_problems(spec, frames)
    f = planet_fill(spec)
    if spec["plate"].get("fill_exempt"):
        f = {"min_disc_share_of_frame": 1.0, "max_overlay_share_of_visible": 0.0}      # the plan: the globe is small here and does not count toward the plate share
    if f["min_disc_share_of_frame"] < 1 / 3 - 1e-9:
        out.append(f"the visible planet is {f['min_disc_share_of_frame']:.3f} of the frame (R-D4 asks for a third)")
    if f["max_overlay_share_of_visible"] >= 0.5:
        out.append("overlays cover half of the visible planet or more (R-D4)")
    return out


# ------------------------------------------------------------------ integrity and build
def integrity(spec: dict, frames=None) -> dict:
    bad, mx, n = 0, 0, 0
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        fr, a, ph = render_frame(spec, i, True)
        free = a <= 0.0
        d = np.abs(fr.astype(np.int16) - ph.astype(np.int16)).max(axis=2)
        bad += int(((d > 0) & free).sum())
        mx = max(mx, int(d[free].max()) if free.any() else 0)
        n += int(free.sum())
    out = {"free_pixels": n, "differing_pixels": bad, "max_diff": mx}
    if dither_declared(spec):
        out.update(integrity_mode(spec, frames))
    return out


def integrity_mode(spec: dict, frames=None) -> dict:
    """Declared dither mode: the picture away from overlays is the undithered plate within one level (and no more)."""
    mx, n, off = 0, 0, 0
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        fr, a, _ = render_frame(spec, i, True)
        d = np.abs(fr.astype(np.int16) - plate_layer(spec, i, plain=True).astype(np.int16)).max(axis=2)
        free = a <= 0.0
        mx = max(mx, int(d[free].max()) if free.any() else 0)
        off += int(((d > 1) & free).sum())
        n += int(free.sum())
    return {"integrity_mode": "within one level", "dither": DITHER_MODE, "free_pixels_vs_undithered_plate": n, "max_diff_vs_undithered_plate": mx,
            "pixels_more_than_one_level_off": off}


def build(spec: dict, out_dir: Path) -> dict:
    errs = check(spec)
    if errs:
        raise RuntimeError("; ".join(errs[:6]))
    out_dir.mkdir(parents=True, exist_ok=True)
    n = int(spec["shot"])
    nf = int(spec["frames"])
    path = out_dir / f"shot-{n:02d}.mov"
    t0 = time.time()
    records = []
    dense = densest(spec)

    def frames():
        for i in range(nf):
            fr, a, ph = render_frame(spec, i, True)
            free = a <= 0.0
            bad = L.pre_encode_black_problems(fr, ~free)
            if bad:
                raise RuntimeError(f"frame {i}: {bad[0]}")
            d = np.abs(fr.astype(np.int16) - ph.astype(np.int16)).max(axis=2)
            fh = hashlib.sha256(fr.tobytes()).hexdigest()
            records.append({"frame": i, "pre_encode_frame_sha256": fh, "composite_sha256": fh,
                            "plate_region_sha256": hashlib.sha256(ph[free].tobytes()).hexdigest(),
                            "composite_region_sha256": hashlib.sha256(fr[free].tobytes()).hexdigest(),
                            "window": [round(v, 3) for v in L.window_box(spec, i)], "free_pixels": int(free.sum()),
                            "differing_pixels": int(((d > 0) & free).sum())})
            if dither_declared(spec):
                d1 = np.abs(fr.astype(np.int16) - plate_layer(spec, i, plain=True).astype(np.int16)).max(axis=2)
                records[-1]["max_diff_vs_undithered_plate"] = int(d1[free].max()) if free.any() else 0
                records[-1]["pixels_more_than_one_level_off"] = int(((d1 > 1) & free).sum())
            if i in (0, dense["frame"], nf - 1):
                Image.fromarray(fr).save(out_dir / f"shot-{n:02d}-f{i:04d}.png")
            yield fr
    C.encode_frames(frames(), nf, path, L.ENCODER)
    tag = C.tag_colr_range(path)
    spec_file = spec_path(n)
    m = {"shot": n, "state": "maker's state, not accepted", "clip": str(path), "clip_sha256": C.sha256(path), "frames": nf, "fps": FPS, "size": [W, H],
         "wall_seconds": round(time.time() - t0, 1),
         "plate": {k: spec["plate"][k] for k in ("id", "path", "sha256", "size", "sha1080_file", "sha1080_sha256", "max_zoom")},
         "windows": {"first": L.window_box(spec, 0), "last": L.window_box(spec, nf - 1), "zoom": [L.window(spec, 0)[0], L.window(spec, nf - 1)[0]],
                     "black_kept_past_the_edge_px": list(pad_of(spec)),
                     "extended_black_output_pixels_worst_frame": max(extended_black_px(spec, i) for i in range(nf)),
                     "extended_black_note": "output pixels of the frame, at the worst frame, that lie beyond the plate's edge: the plate's own flat black (border level 0) continued, no picture content added"},
         "spec": {"path": str(spec_file.relative_to(ROOT)), "sha256": C.sha256(spec_file)},
         "timing": {"path": str(Path(C.TIMING).relative_to(ROOT)), "sha256": C.sha256(C.TIMING)},
         "cues": [{"action": c["action"], "t": c["t"], "word_t": c.get("word_t")} for c in spec["cues"]],
         "credit_lines": spec["unit"]["lines"],
         "encoder": {"name": L.ENCODER, "extra": "-bits_per_mb 8000", "colour_atom": tag, "colour_probe": C.probe_colour(path)},
         "declared": {"rule": "24 px at VISIBLE_LUMA_8BIT applies to text and to the inset's ink; the corner tag and the shot-15 tile are the kit's own pill (measured, not failed)",
                      "text_worst_distance_px_floor_6": text_distances(spec),
                      "shapes_worst_distance_px_floor_6": shape_distances(spec),
                      "planet_fill": planet_fill(spec)},
         "code": C.code_revision(), "code_files_read_by_the_build": L.modules_read()}
    m["frame_records"] = {"count": len(records), "all_equal_away_from_overlays": all(r["differing_pixels"] == 0 for r in records),
                          "differing_pixels_total": sum(r["differing_pixels"] for r in records), "rows": rows(spec), "densest_frame": dense}
    if dither_declared(spec):
        m["frame_records"].update({"integrity_mode": "within one level", "dither": DITHER_MODE,
                                   "max_diff_vs_undithered_plate": max(r["max_diff_vs_undithered_plate"] for r in records),
                                   "pixels_more_than_one_level_off_total": sum(r["pixels_more_than_one_level_off"] for r in records),
                                   "note": "the plate carries the lane's plus-or-minus-one-level dither (R15-01); away from overlays the frame is the undithered plate within one level"})
    (out_dir / f"shot-{n:02d}.frame-records.json").write_text(json.dumps(records, indent=1) + "\n", encoding="utf-8")
    m["frame_records"]["file_sha256"] = C.sha256(out_dir / f"shot-{n:02d}.frame-records.json")
    (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--integrity", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, default=0)
    a = ap.parse_args(argv)
    spec = load(a.shot)
    if a.check:
        errs = check(spec)
        for e in errs:
            print("pkgc check:", e)
        print(f"shot {a.shot}: {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    if a.report:
        print(json.dumps({"text": text_distances(spec), "shapes": shape_distances(spec), "rows": rows(spec), "densest": densest(spec),
                          "planet_fill": planet_fill(spec), "cues": [(c["action"], c["t"], c.get("word_t")) for c in spec["cues"]]}, indent=1))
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
