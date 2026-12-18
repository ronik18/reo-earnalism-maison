#!/usr/bin/env python3
"""Package B: shots 26, 27, 46 and 57 on the round-8g plates (PL-9, PL-10, PL-6) at 4K (contract v3; amendments 1, 3, 6, 7).

  pkgb.py N --check | --out DIR | --integrity | --report | --still DIR --frame F      (N = 26, 27, 46 or 57; run with python -I)

The picture layer is the 3840 x 2160 plate cut by a window (zoom 1.0 to 1.1 and a centre, so a plate pixel is never enlarged at 1080
delivery) and resampled with Lanczos to 1920 x 1080, and nothing else: no finish, no shadow, no bloom, no grain, no dither. The overlays
(corner tag, the credit unit, captions, labels, markers, arrows, the year clock, the sky ring with the Moon marker and the tidal-bulge
outlines) are drawn on a 2x canvas and composited with straight alpha; where an overlay's alpha is zero the frame is the plate's own
resampled pixel exactly (`integrity`). This module reuses the picture-layer, clearance and legal-black functions of limbshots.py (read
only) and the lane's encoder entry; no code of the other lanes is changed. Maker's state: engineering clips, not accepted shots.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vector"))
sys.path.insert(0, str(HERE))
import limbparts as LP     # noqa: E402  (vector lane, read only: the labelled latitude glyph)
import limbshots as L      # noqa: E402  (this lane, read only: picture layer, clearance floor, legal-black rules, encoder name)
import photo as X          # noqa: E402
import composite as C      # noqa: E402
import credits as CR       # noqa: E402
import pictures as P       # noqa: E402
import rules as RU         # noqa: E402
import tokens as K         # noqa: E402

ROOT = C.ROOT
W, H, FPS = C.W, C.H, C.FPS
S2 = 2
CLEAR = 24
SHOTS = (26, 27, 46, 57)
PLATES = {"PL-9": "9", "PL-10": "10", "PL-6": "6"}
CAP_390 = 390 / 1920
RING_Y = (200, 929)       # the sky ring is drawn only between the corner tag's rows and the caption zone


def spec_path(n, variant=None):
    return HERE / "shots" / (f"shot-{n:02d}.json" if not variant else f"shot-{n:02d}-{variant}.json")


def spec_file(spec: dict) -> Path:
    return spec_path(int(spec["shot"]), spec.get("variant"))


def out_name(spec: dict) -> str:
    return f"shot-{int(spec['shot']):02d}" + (f"-{spec['variant']}" if spec.get("variant") else "")


def load(n: int, variant=None) -> dict:
    L.register_roles()
    raw = json.loads(spec_path(n, variant).read_text(encoding="utf-8"))
    stub = [{"type": "text", "cue": e["cue"]} for e in raw["elements"] if e.get("text_cue") and e.get("cue")]
    r2 = dict(raw, elements=stub)
    timing = C.RT.load_timing(C.TIMING)
    s = RU.retime_spec(r2, timing, C.sha256(C.TIMING), Path(C.TIMING).name)
    row = next(r for r in timing["shots"] if r["shot"] == s["shot"])
    w0 = row["first_word"] - 1
    s["shot_words"] = [[timing["words"]["text"][w0 + j], round(timing["words"]["start_s"][w0 + j] - row["start_frame"] / FPS, 4)] for j in range(row["words"])]
    for k, v in raw.items():
        if k not in s or k in ("plate", "unit", "elements", "notes", "kind", "plates", "plan_text", "strings", "ring", "plan_row"):
            s[k] = v
    return s


def cue(spec, a):
    return None if a is None else C.cue_time(spec, a)


def word_t(spec, action) -> float:
    if action.startswith("w:"):                     # a word of the shot's narration, by its text (first match), from timing v5
        return float(next(t for w, t in spec["shot_words"] if RU.RT.norm(w) == RU.RT.norm(action[2:])))
    c = next(c for c in spec["cues"] if c["action"] == action)
    return float(c.get("word_t") if c.get("word_t") is not None else c["t"])


def retire_factor(spec, e, t) -> float:
    """1 until the element's retire cue (less its lead), then a fade out over dur seconds; an element without 'retire' is 1."""
    r = e.get("retire")
    if not r:
        return 1.0
    t1 = cue(spec, r["cue"]) - float(r.get("lead", 0.6))
    return 1.0 - P.ease((t - t1) / float(r.get("dur", 0.35)))


def fade(spec, action, t):
    return 1.0 if action is None else X.ease_in(t, cue(spec, action))


def sweep(spec, a0, a1, t):
    """0 to 1 from cue a0's time to the word of cue a1 (or the shot's end when a1 is 'end')."""
    t0 = cue(spec, a0)
    t1 = int(spec["frames"]) / FPS if a1 == "end" else word_t(spec, a1)
    return P.ease((t - t0) / max(t1 - t0, 1e-6))


# ------------------------------------------------------------------ geometry
def _pol(c, r, deg):
    return (c[0] + r * math.cos(math.radians(deg)), c[1] - r * math.sin(math.radians(deg)))   # deg: counter-clockwise on screen from +x


# ------------------------------------------------------------------ the picture layer with a declared black extension (shots 26 and 27)
# Root's ruling of 18 December 2026 (package B review R26-01): the globe may sit off-centre, at the SAME place on 26 and 27, to make room for the
# labelled latitude inset. Where the window then runs past the plate's edge, the plate's own sky is extended as constant black, and ONLY if the
# plate's own sky along that edge measures exactly constant (every pixel equal) - extension_report() measures it and spec_problems() refuses
# the shot if it does not; the manifest carries the declaration and the measurement. No blending, no invented sky.
_PADS = {}

# Package E hooks (additive: a spec without 'segments' and an element type not listed here behave exactly as before).
EXTRA_DRAW = {}     # element type -> fn(cv, e, spec, t, a, off, i): drawn in element order on the 2x canvas
EXTRA_TEXT = {}     # element type -> fn(spec, e, t, a) -> list of text prims (same shape as the ones text_prims builds)


def segment(spec: dict, i: int):
    """(spec, i) to use for the plate of frame i: a spec with 'segments' (plate dicts with from_frame) plays them one after another as hard
    cuts, each with its own plate, window keys and frame count; any other spec is returned unchanged."""
    segs = spec.get("segments")
    if not segs:
        return spec, i
    k = max(j for j, sg in enumerate(segs) if i >= int(sg["from_frame"]))
    end = int(segs[k + 1]["from_frame"]) if k + 1 < len(segs) else int(spec["frames"])
    sub = dict(spec, plate=segs[k]["plate"], frames=end - int(segs[k]["from_frame"]))
    sub.pop("segments")
    return sub, i - int(segs[k]["from_frame"])


def _smooth(u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def window_params(spec: dict, i: int) -> tuple:
    """(zoom, cu, cv) of frame i. A spec with an 'ease' block (shot 46) holds the window the block names (the last window of shot 45) until
    ease['start'] seconds, then eases to the shot's own key over ease['dur'] seconds (smooth-step; zoom geometric); a spec without it is
    limbshots.window."""
    spec, i = segment(spec, i)
    z, cu, cv = L.window(spec, i)
    ez = spec.get("ease")
    if ez:
        t0, d = float(ez.get("start", 0.0)), float(ez["dur"])
        if i / FPS < t0 + d:
            u = _smooth((i / FPS - t0) / d)
            z0, c0 = float(ez["zoom"]), ez["centre"]
            return z0 * (z / z0) ** u, c0[0] + (cu - c0[0]) * u, c0[1] + (cv - c0[1]) * u
    return z, cu, cv


GLOBE_R1 = 491.0          # the globe's on-screen radius at zoom 1.0 on the PL-6 plate (px at 1920 x 1080); R = GLOBE_R1 x zoom


def globe_R(spec: dict, i: int) -> float:
    return float(spec["tide"].get("R1", GLOBE_R1)) * window_params(spec, i)[0]


def morph(spec: dict, t: float) -> dict:
    """The spec as it stands at time t. A spec with a 'tide' block draws one schematic at every scale (root's ruling after the package E review):
    with R the globe's on-screen radius in that frame, the Moon's ring is ring_k x R (1.23), the water outline has semi-axes a_k x R (1.11) and
    b_k x R (1.005). Any other spec is returned unchanged."""
    td = spec.get("tide")
    if not td:
        return spec
    i = min(max(int(round(t * FPS)), 0), int(spec["frames"]) - 1)
    R = globe_R(spec, i)
    els = []
    for e in spec["elements"]:
        if e["type"] == "ring":
            e = dict(e, r=td["ring_k"] * R)
        elif e["type"] == "bulge":
            e = dict(e, a=td["a_k"] * R, b=td["b_k"] * R)
        els.append(e)
    return dict(spec, elements=els, ring=dict(spec["ring"], r=td["ring_k"] * R), tide_R=R)


def offset_params(spec: dict, i: int):
    """The plate's screen offset (px) at frame i: the spec's offset_px, eased from ease['offset_px'] when the ease block names one."""
    spec, i = segment(spec, i)
    off = spec["plate"].get("offset_px")
    ez = spec.get("ease")
    if ez and ez.get("offset_px") and off and i / FPS < float(ez.get("start", 0.0)) + float(ez["dur"]):
        u = _smooth((i / FPS - float(ez.get("start", 0.0))) / float(ez["dur"]))
        return [ez["offset_px"][0] + (off[0] - ez["offset_px"][0]) * u, ez["offset_px"][1] + (off[1] - ez["offset_px"][1]) * u]
    return off


def window_box(spec: dict, i: int) -> tuple:
    spec, i = segment(spec, i)
    if spec.get("ease"):
        z, cu, cv = window_params(spec, i)
        bw, bh = 3840 / z, 2160 / z
        b = (cu * 3840 - bw / 2, cv * 2160 - bh / 2, cu * 3840 + bw / 2, cv * 2160 + bh / 2)
    else:
        b = L.window_box(spec, i)
    off = offset_params(spec, i)
    if not off:
        return b
    k = W / (b[2] - b[0])
    return (b[0] - off[0] / k, b[1] - off[1] / k, b[2] - off[0] / k, b[3] - off[1] / k)


def _overflow(spec: dict, ease: bool = True) -> tuple:
    """Padding (plate px at 4K) the windows of the shot need. With ease=False an 'ease' block is ignored: a frame past the ease uses the pad the
    shot would have had without it, so its pixels stay exactly what they were (the resize of a different-sized source differs in the last bits)."""
    sp = spec if ease or not spec.get("ease") else {k: v for k, v in spec.items() if k != "ease"}
    bs = [window_box(sp, i) for i in range(int(sp["frames"]))]
    return (max(0, int(math.ceil(-min(b[0] for b in bs)))), max(0, int(math.ceil(-min(b[1] for b in bs)))),
            max(0, int(math.ceil(max(b[2] for b in bs) - 3840))), max(0, int(math.ceil(max(b[3] for b in bs) - 2160))))


def plate_layer(spec: dict, i: int) -> np.ndarray:
    spec, i = segment(spec, i)
    if not spec["plate"].get("offset_px"):
        return L.plate_layer(spec, i)
    sky = tuple(spec["plate"]["extend"]["sky_rgb"])
    ez = spec.get("ease")
    pl, pt, pr, pb = _overflow(spec, ease=bool(ez) and i / FPS < float(ez.get("start", 0.0)) + float(ez["dur"]))
    key = (spec["plate"]["sha256"], pl, pt, pr, pb)
    if key not in _PADS:
        _PADS.clear()
        src = L.plate_array(spec)
        im = Image.new("RGB", (src.size[0] + pl + pr, src.size[1] + pt + pb), sky)
        im.paste(src, (pl, pt))
        _PADS[key] = im
    b = window_box(spec, i)
    return np.asarray(_PADS[key].resize((W, H), Image.LANCZOS, box=(b[0] + pl, b[1] + pt, b[2] + pl, b[3] + pt)), dtype=np.uint8)


def extension_report(spec: dict) -> dict:
    """The declared extension and its measurement: for each side the window crosses, the overflow (plate px at 4K) and whether every pixel of the
    plate's outermost 64 columns or rows on that side equals the declared sky exactly."""
    ext = spec["plate"].get("extend")
    if not ext:
        return {}
    sky = tuple(ext["sky_rgb"])
    a = np.asarray(L.plate_array(spec))
    pl, pt, pr, pb = _overflow(spec)
    strips = {"left": a[:, :64], "top": a[:64], "right": a[:, -64:], "bottom": a[-64:]}
    out = {"declared": ext.get("declared"), "sky_rgb": list(sky), "overflow_px_at_4k": {"left": pl, "top": pt, "right": pr, "bottom": pb}, "sides": {}}
    for side, ov in (("left", pl), ("top", pt), ("right", pr), ("bottom", pb)):
        if ov > 0:
            st = strips[side].reshape(-1, 3)
            out["sides"][side] = {"pixels_checked": int(st.shape[0]), "pixels_not_equal_to_sky": int((st != np.array(sky)).any(axis=1).sum())}
    out["exactly_constant"] = all(v["pixels_not_equal_to_sky"] == 0 for v in out["sides"].values())
    return out


_CONT = {}


def _continue(spec: dict) -> tuple:
    """(a0, v0): shot 46's Moon takes up where shot 45's ends. a0 is 45's last-frame angle one frame step on, v0 its rate (degrees per second) at its end,
    both from 45's own moon_angle (never typed)."""
    c = spec["ring"]["continue"]
    key = (int(c["shot"]),)
    if key not in _CONT:
        s0 = load(int(c["shot"]))
        t1 = (int(s0["frames"]) - 1) / FPS
        v = (moon_angle(s0, t1) - moon_angle(s0, t1 - 0.02)) / 0.02
        _CONT[key] = (moon_angle(s0, t1) + v / FPS, v)
    return _CONT[key]


def moon_angle(spec, t) -> float:
    m = spec["ring"]
    if m.get("continue"):                           # counter-clockwise from the other shot's last state, slowing from its rate to final_rate over decel_s
        a0, v0 = _continue(spec)
        T, vf = float(m["continue"]["decel_s"]), float(m["continue"]["final_rate"])
        tau = max(t, 0.0)
        return a0 + (v0 * tau - (v0 - vf) * tau * tau / (2.0 * T) if tau < T else v0 * T - (v0 - vf) * T / 2.0 + vf * (tau - T))
    if m.get("linear") and m.get("cue"):            # package E: a constant angular rate from the cue to the shot's end (a0 at the cue)
        t0 = cue(spec, m["cue"])
        if m.get("ramp_s"):                       # constant acceleration for ramp_s seconds from rest, then a constant rate (no pop into motion)
            T = float(m["ramp_s"])
            L_ = max(int(spec["frames"]) / FPS - t0, 1e-6)
            v = (m["a1"] - m["a0"]) / max(L_ - T / 2.0, 1e-6)
            tau = min(max(t - t0, 0.0), L_)
            return m["a0"] + v * (tau * tau / (2.0 * T) if tau < T else tau - T / 2.0)
        return m["a0"] + (m["a1"] - m["a0"]) * min(max((t - t0) / max(int(spec["frames"]) / FPS - t0, 1e-6), 0.0), 1.0)
    return m["a0"] + (m["a1"] - m["a0"]) * sweep(spec, m["cue"], "end", t) if m.get("cue") else m["a0"]


def plate_off(spec, i: int) -> tuple:
    """Screen offset of the globe's centre (plate pixel 1920, 1080 at 4K: the pole of the pole-on plate) from its place at zoom 1 (960, 540)."""
    bx0, by0, bx1, by1 = window_box(spec, i)
    k = W / (bx1 - bx0)
    return ((1920 - bx0) * k - 960.0, (1080 - by0) * k - 540.0)


def ring_points(spec, a0=0, a1=360, n=720, off=(0.0, 0.0)):
    r = spec["ring"]
    c = (r["c"][0] + off[0], r["c"][1] + off[1])
    return [_pol(c, r["r"], a0 + (a1 - a0) * k / n) for k in range(n + 1)]


def inside_band(p) -> bool:
    return RING_Y[0] <= p[1] <= RING_Y[1]


def runs(pts, keep):
    cur, out = [], []
    for p in pts:
        if keep(p):
            cur.append(p)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def _plen(pts) -> float:
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def kept_runs(spec: dict, pts, keep) -> list:
    """The pieces of an outline that a stroke clip (band, keep-out) leaves, in order. A spec with 'min_run_px' (package B round 4, shot 46: the
    12 px left-over piece that blinked on frames 95 to 100) drops every piece shorter than that, so an outline ends once and stays ended."""
    rs = runs(pts, keep)
    m = float(spec.get("min_run_px", 0))
    return [r for r in rs if _plen(r) >= m] if m else rs


# ------------------------------------------------------------------ drawing helpers (2x canvas, each primitive on its own tile)
def tile(cv, box, fn, pad=16):
    x0, y0 = max(0, int(math.floor(box[0])) - pad), max(0, int(math.floor(box[1])) - pad)
    x1, y1 = min(W, int(math.ceil(box[2])) + pad), min(H, int(math.ceil(box[3])) + pad)
    if x1 <= x0 or y1 <= y0:
        return
    tl = Image.new("RGBA", (S2 * (x1 - x0), S2 * (y1 - y0)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tl, "RGBA")

    def q(p):
        return ((p[0] - x0) * S2, (p[1] - y0) * S2)
    fn(d, q)
    cv.alpha_composite(tl, dest=(S2 * x0, S2 * y0))


def col(c, a):
    return P.hexrgb(c) + (int(round(255 * min(max(a, 0.0), 1.0))),)


def poly(cv, pts, colour, a, width, dash=None, closed=False):
    if a <= 0.003 or len(pts) < 2:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    box = (min(xs) - width, min(ys) - width, max(xs) + width, max(ys) + width)

    def fn(d, q):
        c = col(colour, a)
        seg = list(pts) + ([pts[0]] if closed else [])
        if not dash:
            d.line([q(p) for p in seg], fill=c, width=int(width * S2), joint="curve")
            for p in (seg[0], seg[-1]):
                x, y = q(p)
                d.ellipse([x - width * S2 / 2, y - width * S2 / 2, x + width * S2 / 2, y + width * S2 / 2], fill=c)
            return
        on, off = dash
        acc, draw = 0.0, True
        cur = [seg[0]]
        for p0, p1 in zip(seg, seg[1:]):
            ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            pos = 0.0
            while pos < ln:
                step = min((on if draw else off) - acc, ln - pos)
                pos += step
                acc += step
                f = pos / max(ln, 1e-9)
                pt = (p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f)
                if draw:
                    cur.append(pt)
                if acc >= (on if draw else off) - 1e-9:
                    if draw and len(cur) > 1:
                        d.line([q(u) for u in cur], fill=c, width=int(width * S2))
                    cur = [pt]
                    draw = not draw
                    acc = 0.0
        if draw and len(cur) > 1:
            d.line([q(u) for u in cur], fill=c, width=int(width * S2))
    tile(cv, box, fn)


def disc(cv, c, r, fill, a, outline=None, ow=3):
    if a <= 0.003:
        return

    def fn(d, q):
        x, y = q(c)
        if fill:
            d.ellipse([x - r * S2, y - r * S2, x + r * S2, y + r * S2], fill=col(fill, a))
        if outline:
            d.ellipse([x - r * S2, y - r * S2, x + r * S2, y + r * S2], outline=col(outline, a), width=int(ow * S2))
    tile(cv, (c[0] - r, c[1] - r, c[0] + r, c[1] + r), fn)


def arrow(cv, p0, p1, colour, a, width=10, head=34, grow=1.0):
    if a <= 0.003 or grow <= 0.003:
        return
    tip = (p0[0] + (p1[0] - p0[0]) * grow, p0[1] + (p1[1] - p0[1]) * grow)
    ang = math.atan2(tip[1] - p0[1], tip[0] - p0[0])
    hl = min(head, math.hypot(tip[0] - p0[0], tip[1] - p0[1]))
    base = (tip[0] - hl * math.cos(ang), tip[1] - hl * math.sin(ang))
    wing = hl * 0.62
    pa = (base[0] + wing * math.sin(ang), base[1] - wing * math.cos(ang))
    pb = (base[0] - wing * math.sin(ang), base[1] + wing * math.cos(ang))
    poly(cv, [p0, base], colour, a, width)

    def fn(d, q):
        d.polygon([q(tip), q(pa), q(pb)], fill=col(colour, a))
    tile(cv, (min(tip[0], pa[0], pb[0], p0[0]) - 2, min(tip[1], pa[1], pb[1], p0[1]) - 2, max(tip[0], pa[0], pb[0], p0[0]) + 2, max(tip[1], pa[1], pb[1], p0[1]) + 2), fn)


def clock(cv, e, spec, t):
    """A year clock: one disc, the upper half and the lower half each filled by its own sweep (left tip round to the right tip)."""
    c = e["c"]
    r = e["r"]
    a = fade(spec, e.get("cue"), t)
    if a <= 0.003:
        return
    disc(cv, c, r + 6, K.BG, a * 0.92, K.LINE, 3)
    for half in ("upper", "lower"):
        h = e.get(half)
        if not h:
            continue
        s = h["const"] if "const" in h else sweep(spec, h["cue"], h["done"], t)
        if s <= 0.003:
            continue
        sgn = 1 if half == "upper" else -1
        n = max(2, int(120 * s))
        pts = [(c[0] - r * math.cos(math.radians(180 * s * k / n)), c[1] - sgn * r * math.sin(math.radians(180 * s * k / n))) for k in range(n + 1)]
        # a pie from the left tip: the wedge between the horizontal diameter's left half and the sweeping radius
        wedge = [tuple(c)] + pts
        xs = [p[0] for p in wedge]
        ys = [p[1] for p in wedge]

        def fn(d, q, wedge=wedge, hc=h["colour"], aa=a * h.get("alpha", 1.0)):
            d.polygon([q(p) for p in wedge], fill=col(hc, aa))
        tile(cv, (min(xs), min(ys), max(xs), max(ys)), fn)
    poly(cv, [(c[0] - r, c[1]), (c[0] + r, c[1])], K.LINE, a, 2)


def ellipse_pts(c, a_, b_, rot_deg, n=240):
    out = []
    cr, sr = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    for k in range(n + 1):
        th = 2 * math.pi * k / n
        x, y = a_ * math.cos(th), b_ * math.sin(th)
        out.append((c[0] + x * cr + y * sr, c[1] - x * sr + y * cr))
    return out


# ------------------------------------------------------------------ the overlay of one frame
RETIRED_LEVEL = 0.55      # the kit's retired level is 0.28 (kit.Dim), but ink at 0.28 on black is 2.1:1, under the lane's 4.5:1 (composite.CONTRAST_MIN):
                          # 0.55 is the smallest round level that passes (5.6:1), so a stepped-down statement is dimmed and still readable
RETIRE_RUN_S = 0.6


def inset_level(spec: dict, e: dict, s, t: float) -> float:
    """Strength of the labelled inset's statement s at time t (package B round 4). e['stage'][s] may carry: 'cue' (the statement arrives on that
    cue), 'dim' (it steps down to the retired level from that cue over RETIRE_RUN_S) or 'const' (it stands at that level from the first frame).
    An inset without 'stage' is at full strength throughout, exactly as before."""
    st = (e.get("stage") or {}).get(s)
    if not st:
        return 1.0
    lv = 1.0
    if "cue" in st:
        lv *= fade(spec, st["cue"], t)
    if "const" in st:
        lv *= float(st["const"])
    if "dim" in st and "dim_colour" not in st:
        u = _smooth((t - (cue(spec, st["dim"]) - RU.LEAD)) / RETIRE_RUN_S)      # it starts as the arriving statement starts to fade in
        lv *= 1.0 - (1.0 - RETIRED_LEVEL) * u
    return lv


def inset_colour(spec: dict, e: dict, s, t: float) -> str:
    """Ink colour of statement s (round 5): a statement that steps down by 'dim_colour' goes from the kit's ink to that kit colour (the credit lines'
    own colour, K.INK2) instead of fading its alpha, so it is never dimmer than the credits; 'colour_const' stands at that colour from the first frame."""
    st = (e.get("stage") or {}).get(s) or {}
    if "colour_const" in st:
        return getattr(K, st["colour_const"])
    if "dim_colour" in st:
        u = _smooth((t - (cue(spec, st["dim"]) - RU.LEAD)) / RETIRE_RUN_S)
        a, b = P.hexrgb(K.INK), P.hexrgb(getattr(K, st["dim_colour"]))
        return "#%02X%02X%02X" % tuple(int(round(x + (y - x) * u)) for x, y in zip(a, b))
    return K.INK


def text_prims(spec: dict, t: float) -> list:
    out = []
    tg = dict(P.tag({"strings": {}, "case_tag": spec["case_tag"]}), plate=P.tag_box({"strings": {}, "case_tag": spec["case_tag"]}))
    out.append(dict(tg, part="tag"))
    u = spec["unit"]
    lead = P.CAP[u["role"]] / 0.727 * u.get("lead_k", 1.15)
    gaps = list(u.get("gap_after", []))
    for j, ln in enumerate(u["lines"]):
        extra = u.get("gap_px", 18) * sum(1 for g in gaps if g < j)
        out.append(dict(X._prim("unit", ln, u["role"], (u["xy"][0], u["xy"][1] + j * lead + extra), K.INK2, 1.0, unit=True), part="unit"))
    for e in spec["elements"]:
        if e["type"] == "latinset":
            a = fade(spec, e.get("cue"), t)
            out.append(dict(X._prim("heading", e["heading"], "inset", (e["box"][0] + 20, e["heading_baseline"]), K.INK, a), part="inset", tag_label=True, eid=e["id"]))
            for j, ln in enumerate(e["labels"]):
                out.append(dict(X._prim(f"label{j}", ln["text"], "inset", ln["xy"], inset_colour(spec, e, ln.get("s"), t), a * inset_level(spec, e, ln.get("s"), t)), part="inset_free", statement=ln.get("s"), attached="leader", eid=e["id"]))
            continue
        if e["type"] in EXTRA_TEXT:
            out += EXTRA_TEXT[e["type"]](spec, e, t, fade(spec, e.get("cue"), t))
            continue
        if e["type"] != "text":
            continue
        a = fade(spec, e.get("cue"), t)
        lead = P.CAP[e["role"]] / 0.727 * e.get("lead_k", 1.2)
        for j, ln in enumerate(e["lines"]):
            out.append(dict(X._prim(f"{e['id']}{j}", ln, e["role"], (e["xy"][0], e["xy"][1] + j * lead), e.get("colour", K.INK), a, **({"align": e["align"]} if e.get("align") else {})),
                            part="text", eid=e["id"]))
    return out


def marker_c(spec, e, i):
    """Screen centre of a marker: fixed (c), or anchored to a plate pixel (plate_xy, 4K plate coordinates) so it moves with the drift."""
    if "plate_xy" not in e:
        return tuple(e["c"])
    bx0, by0, bx1, by1 = window_box(spec, i)
    k = W / (bx1 - bx0)
    return ((e["plate_xy"][0] - bx0) * k, (e["plate_xy"][1] - by0) * k)


CAP_HATCH_PITCH_PX = 15.0      # delivery pixels along the row; the shared element's own hatch (20 px at diameter 150) is coarser than a side view's cap is tall
CAP_HATCH_WIDTH_PX = 5.0


def cap_hatch(diameter_ss: int, a: float, colour=None, style: str = "hatch") -> Image.Image:
    """A finer hatch over the two polar caps of the plain side view (tilt 0), drawn here and not in the shared element, whose caps at this
    view are slivers only 0.0825 of the radius tall: the shared element's hatch pitch lets one stroke show, this lets about ten. The caps are the
    masks of limbparts.globe_regions (the same regions the element shades), never widened; strokes run at 45 degrees (x + y modulo the pitch)."""
    reg = LP.globe_regions(diameter_ss, 0.0, 1)
    m = reg["north"] | reg["south"]
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w]
    pitch = CAP_HATCH_PITCH_PX * S2
    stroke = ((xx + yy) % pitch) < CAP_HATCH_WIDTH_PX * S2 * 1.414
    al = (m & (stroke if style == "hatch" else True)).astype(np.float32)      # style 'solid' (round 6): the caps filled, no hatch
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = P.hexrgb(colour or K.INK)
    out[..., 3] = (al * 255 * a).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def hatch_swatch(w: int, h: int, a: float, fill, colour=None, style: str = "hatch") -> Image.Image:
    """The legend key of the polar-cap statement (round 5): a w x h swatch in the caps' own hatch (same pitch, stroke width, ink and 45 degree
    direction as cap_hatch) on the globe's own shade, with the globe outline's colour as its outline."""
    W_, H_ = w * S2, h * S2
    yy, xx = np.mgrid[0:H_, 0:W_]
    pitch = CAP_HATCH_PITCH_PX * S2
    stroke = ((xx + yy) % pitch) < CAP_HATCH_WIDTH_PX * S2 * 1.414
    out = np.zeros((H_, W_, 4), np.uint8)
    out[..., :3] = fill
    out[..., 3] = 255
    out[(stroke if style == "hatch" else np.ones_like(stroke)), :3] = P.hexrgb(colour or K.INK)
    im = Image.fromarray(out, "RGBA")
    ImageDraw.Draw(im).rectangle([0, 0, W_ - 1, H_ - 1], outline=P.hexrgb(K.LINE) + (255,), width=3 * S2)
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def draw_latinset(cv, e, a, spec=None, t=0.0):
    """The labelled latitude inset of shot 56's kit form: a panel headed 'schematic', the tilted latitude globe (band shaded, caps hatched), and
    one leader from the part each label names to that label (polylines allowed)."""
    d = ImageDraw.Draw(cv, "RGBA")
    x0, y0, x1, y1 = [v * S2 for v in e["box"]]
    d.rounded_rectangle([x0, y0, x1, y1], radius=12 * S2, fill=P.hexrgb(K.PANEL) + (int(255 * a),), outline=P.hexrgb(K.LINE) + (int(255 * a),), width=3 * S2)
    g = e["globe"]
    tl = Image.fromarray(LP.lat_globe(int(g["diameter"]) * S2, a, float(g["tilt_deg"])), "RGBA")
    cv.alpha_composite(tl, dest=(int(g["xy"][0] * S2), int(g["xy"][1] * S2)))
    if abs(float(g["tilt_deg"])) < 1e-9:
        cv.alpha_composite(cap_hatch(int(g["diameter"]) * S2, a, e.get("cap_colour"), e.get("cap_style", "hatch")), dest=(int(g["xy"][0] * S2), int(g["xy"][1] * S2)))
    for lb in e.get("labels", []):
        sw = lb.get("swatch")
        if sw:
            g_ = e["globe"]
            base = LP.lat_globe(int(g_["diameter"]) * S2, 1.0, float(g_["tilt_deg"]))
            fill = tuple(int(v) for v in base[int(g_["diameter"] * S2 * 0.2), int(g_["diameter"] * S2 * 0.5), :3])
            sa = a * (fade(spec, e["stage"][lb["s"]]["cue"], t) if spec is not None and "cue" in (e.get("stage", {}).get(lb["s"]) or {}) else 1.0)
            cv.alpha_composite(hatch_swatch(int(sw["w"]), int(sw["h"]), sa, fill, e.get("cap_colour"), e.get("cap_style", "hatch")), dest=(int(sw["x"] * S2), int((lb["xy"][1] - sw["h"]) * S2)))
    for ld in e.get("leaders", []):
        la = a * (inset_level(spec, e, ld.get("s"), t) if spec is not None else 1.0)
        if la <= 0.003:
            continue
        lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))       # drawn on its own layer and composited, so a stepped-down leader blends over the panel
        dl = ImageDraw.Draw(lay, "RGBA")
        colr = P.hexrgb(inset_colour(spec, e, ld.get("s"), t) if spec is not None else K.INK) + (int(255 * la),)
        pts = [tuple(q) for q in ld["pts"]]
        dl.line([(q[0] * S2, q[1] * S2) for q in pts], fill=colr, width=3 * S2, joint="curve")
        if not ld.get("fork"):                               # a branch of the one leader of its statement: no second start dot
            ax, ay = pts[0]
            dl.ellipse([ax * S2 - 5 * S2, ay * S2 - 5 * S2, ax * S2 + 5 * S2, ay * S2 + 5 * S2], fill=colr)
        cv.alpha_composite(lay)


def bulge_axis_deg(spec: dict, t: float) -> float:
    """Screen angle (counter-clockwise from +x) of the bulge's long axis: the Moon's angle minus the lag, so a lag of 24 puts the bulge 24 degrees
    CLOCKWISE of the Moon, behind it as the Moon travels counter-clockwise (vector shot 48: lag = Moon angle minus LAG48)."""
    b = next(e for e in spec["elements"] if e["type"] == "bulge")
    return moon_angle(spec, t) - b.get("lag_deg", 0.0)


def bulge_end(spec: dict, e: dict, t: float, off) -> tuple:
    """The point of a leader that ends on the bulge outline: the tip of the long axis, e['to_bulge']['end'] = 'moon_side' or 'far_side'."""
    b = next(x for x in spec["elements"] if x["type"] == "bulge")
    c = (spec["ring"]["c"][0] + off[0], spec["ring"]["c"][1] + off[1])
    ang = bulge_axis_deg(spec, t) + (180.0 if e["to_bulge"]["end"] == "far_side" else 0.0)
    return _pol(c, b["a"], ang)


def fill_lobes(cv, c, a_, b_, rot, R, alpha, colour):
    """The water, as a light translucent fill between the limb and the outline on both lobes: the outline's ellipse filled at `alpha`, the globe's
    disc (radius R) cut out of it, so no land or ice detail is covered (tide rule, root's ruling after the package E review)."""
    pts = ellipse_pts(c, a_, b_, rot, 360)
    box = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))

    def fn(d, q):
        d.polygon([q(p) for p in pts], fill=col(colour, alpha))
        x, y = q(c)
        d.ellipse([x - R * S2, y - R * S2, x + R * S2, y + R * S2], fill=(0, 0, 0, 0))
    tile(cv, box, fn, pad=4)


def keep_pred(spec: dict, t: float):
    """Where a ring or bulge stroke may be drawn: inside the band and, when the spec sets 'keepout' (px), not within that many px of any text
    item of the unit (package B re-review R46-r2-01: the far-side bulge swung into the credit block). A stroke is clipped there, never moved."""
    km = spec.get("keepout")
    if not km:
        return inside_band
    boxes = [P.text_box(p) for p in text_prims(spec, t) if p["k"] == "text" and p.get("unit") and p["alpha"] >= RU.VISIBLE]
    return lambda q: inside_band(q) and all(_pt_box(q, b) >= km for b in boxes)


def canvas(spec: dict, i: int) -> Image.Image:
    t = i / FPS
    spec = morph(spec, t)
    cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
    off = plate_off(spec, i) if spec.get("ring") else (0.0, 0.0)
    moon_draw = None
    for e in spec["elements"]:
        ty = e["type"]
        a = fade(spec, e.get("cue"), t)
        if ty == "clock":
            clock(cv, e, spec, t)
        elif ty == "latinset":
            draw_latinset(cv, e, a, spec, t)
        elif ty == "marker":
            a = a * retire_factor(spec, e, t)
            c = marker_c(spec, e, i)
            disc(cv, c, e["r"] + 4, K.BG, a * 0.9)
            disc(cv, c, e["r"], None, a, K.INK, 4)
            disc(cv, c, e["r"] * 0.38, K.INK, a)
        elif ty == "arrow":
            g = sweep(spec, e["cue"], e["done"], t) if e.get("done") else 1.0
            arrow(cv, tuple(e["from"]), tuple(e["to"]), e["colour"], 1.0 if e.get("done") else a, e.get("width", 10), e.get("head", 34), g if e.get("done") else 1.0)
        elif ty == "ring":
            pts = ring_points(spec, 0, 360, 900, off)
            for run in kept_runs(spec, pts, keep_pred(spec, t)):
                poly(cv, run, K.LINE, a * 0.9, 3, dash=(18, 12))
            moon_draw = (e, a)                      # the Moon marker is drawn after every other shape, above the bulge line
        elif ty == "bulge":
            m = bulge_axis_deg(spec, t)
            pts = ellipse_pts((spec["ring"]["c"][0] + off[0], spec["ring"]["c"][1] + off[1]), e["a"], e["b"], m)
            if spec.get("tide") and spec["tide"].get("fill"):
                fill_lobes(cv, (spec["ring"]["c"][0] + off[0], spec["ring"]["c"][1] + off[1]), e["a"], e["b"], m, spec["tide_R"],
                           a * float(spec["tide"]["fill"]), e.get("colour", K.SKY))
            for run in kept_runs(spec, pts, keep_pred(spec, t)):
                poly(cv, run, e.get("colour", K.SKY), a * 0.95, 4, dash=e.get("dash"))
        elif ty == "sunmark":
            c = tuple(e["c"])
            poly(cv, [(c[0] + e["r"] * math.cos(2 * math.pi * k / 120), c[1] + e["r"] * math.sin(2 * math.pi * k / 120)) for k in range(121)],
                 K.SUN, a, 4, dash=(12, 9))
            for k in range(8):
                ang = 2 * math.pi * k / 8
                poly(cv, [(c[0] + (e["r"] + 7) * math.cos(ang), c[1] + (e["r"] + 7) * math.sin(ang)), (c[0] + (e["r"] + 19) * math.cos(ang), c[1] + (e["r"] + 19) * math.sin(ang))], K.SUN, a, 4)
            s = sweep(spec, e["cue"], e["done"], t) if e.get("done") else a
            poly(cv, [(c[0] - e["r"] - 14, c[1] + e["r"] + 14), (c[0] - e["r"] - 14 + 2 * (e["r"] + 14) * min(max(s, 0), 1), c[1] + e["r"] + 14 - 2 * (e["r"] + 14) * min(max(s, 0), 1))], K.INK, a, 6)
        elif ty == "spin":
            s = sweep(spec, e["cue"], e["done"], t)
            if s > 0.003:
                c, r = (e["c"][0] + off[0], e["c"][1] + off[1]), e["r"]
                a0 = e.get("a0", 90.0)
                span = e["span"] * s
                pts = [_pol(c, r, a0 + span * k / 80) for k in range(81)]
                poly(cv, pts, K.BG, 0.9 * min(1, s * 4), 16)
                poly(cv, pts, K.SKY, min(1, s * 4), 10)
                tp = pts[-1]
                ang = math.radians(a0 + span)
                tx, ty_ = -math.sin(ang), -math.cos(ang)         # counter-clockwise tangent in screen coordinates
                px, py = math.cos(ang), math.sin(ang)
                hl, wing = 38, 24
                tipx, tipy = tp[0] + tx * 8, tp[1] + ty_ * 8
                tri = [(tipx, tipy), (tipx - tx * hl + px * wing, tipy - ty_ * hl - py * wing), (tipx - tx * hl - px * wing, tipy - ty_ * hl + py * wing)]
                tile(cv, (min(p[0] for p in tri), min(p[1] for p in tri), max(p[0] for p in tri), max(p[1] for p in tri)),
                     lambda d, q, tri=tri, aa=min(1, s * 4): d.polygon([q(p) for p in tri], fill=col(K.SKY, aa)))
        elif ty == "sunglyph":                      # a plain Sun (filled disc and eight rays): the tail of a sunlight arrow, so it cannot read as a label's leader
            c = tuple(e["c"])
            disc(cv, c, e["r"], K.SUN, a)
            for k in range(8):
                ang = 2 * math.pi * k / 8
                poly(cv, [(c[0] + (e["r"] + 6) * math.cos(ang), c[1] + (e["r"] + 6) * math.sin(ang)), (c[0] + (e["r"] + 15) * math.cos(ang), c[1] + (e["r"] + 15) * math.sin(ang))], K.SUN, a, 4)
        elif ty in EXTRA_DRAW:
            EXTRA_DRAW[ty](cv, e, spec, t, a, off, i)
        elif ty == "leader":
            dx, dy = off if e.get("follows_plate") else (0.0, 0.0)
            to = bulge_end(spec, e, t, off) if e.get("to_bulge") else (e["to"][0] + dx, e["to"][1] + dy)
            poly(cv, [tuple(e["from"]), to], K.INK, a, 3)
            disc(cv, to, 5, K.INK, a)
    if moon_draw:
        e, a = moon_draw
        mp = _pol((e["c"][0] + off[0], e["c"][1] + off[1]), e["r"], moon_angle(spec, t))
        disc(cv, mp, 24, K.BG, a * 0.9)
        disc(cv, mp, 19, K.INK2, a, K.INK, 2)
    lay = P.Layer()
    for p in text_prims(spec, t):
        lay.draw(p)
    cv.alpha_composite(lay.marks)
    cv.alpha_composite(lay.hud)
    return cv


def render_frame(spec, i, want=False):
    ph = plate_layer(spec, i)
    fr, a = X.composite_over(ph, canvas(spec, i), 2)
    return (fr, a, ph) if want else fr


# ------------------------------------------------------------------ rules
def frames_to_check(spec):
    nf = int(spec["frames"])
    cf = [int(round(c["t"] * FPS)) for c in spec["cues"]]
    return sorted(set(list(range(0, nf, max(1, nf // 24))) + [nf - 1] + [min(nf - 1, c) for c in cf] + [min(nf - 1, c + 6) for c in cf]))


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
    for i in range(int(spec["frames"])):
        z, cu, cv = window_params(spec, i)
        zmin = float(spec["plate"].get("min_zoom", 1.0))      # a declared downscale (shot 45's wide orbit view) is a plate field, never a default
        if z < zmin - 1e-9 or z > L.PUSH_MAX or z > spec["plate"]["max_zoom"] + 1e-9:
            out.append(f"frame {i}: zoom {z:.3f} is outside {zmin:.2f} to {min(L.PUSH_MAX, spec['plate']['max_zoom']):.2f} (the review's window limit for this plate)")
            break
        bb = window_box(spec, i)
        if bb[0] < -1e-6 or bb[1] < -1e-6 or bb[2] > 3840 + 1e-6 or bb[3] > 2160 + 1e-6:
            if not spec["plate"].get("extend"):
                out.append(f"frame {i}: the window leaves the plate")
                break
            if (bb[2] - bb[0]) < 2560 - 1e-6:
                out.append(f"frame {i}: the window is under 2560 px wide")
                break
    er = extension_report(spec)
    if er and not er["exactly_constant"]:
        out.append(f"the plate's own sky is not exactly constant along the edge the window crosses ({er['sides']}): the extension is refused")
    lines = " ".join(" ".join(spec["unit"]["lines"]).split())
    for r in CR.required_lines({"shot": spec["shot"], "plates": [{"id": spec["plate"]["id"], "sha256": spec["plate"]["sha1080_sha256"]}]}):
        if r not in lines:
            out.append(f"credit line {r!r} is required and is not in the unit")
    if spec["unit"]["role"] not in (CR.UNIT_ROLE, "credit"):
        out.append("the unit is set at the credit floor or one step above it")
    texts = [ln for e in spec["elements"] if e["type"] == "text" for ln in e["lines"]]
    for ln in texts:
        if any(w in ln.lower() for w in ("live", "observed", "photograph")) and spec["shot"] in (46, 57):
            out.append(f"text {ln!r} must not present the model as an observation")
    return out


def _steady_levels(e: dict) -> dict:
    """The level each statement of the inset settles at (const and the dim target), for the contrast check."""
    out = {}
    for k, st in (e.get("stage") or {}).items():
        lv = float(st.get("const", 1.0)) * (RETIRED_LEVEL if "dim" in st and "dim_colour" not in st else 1.0)
        out[k] = lv
    return out


def legibility_problems(spec: dict) -> list:
    out = []
    for e in spec["elements"]:
        if e["type"] == "latinset":
            for k, lv in _steady_levels(e).items():                 # a stepped-down statement stands on black: its ink at that level keeps 4.5:1
                st = e["stage"][k]
                ink = getattr(K, st.get("dim_colour") or st.get("colour_const") or "INK")
                c = np.array(P.hexrgb(ink), np.float32)[None] / 255.0 * lv
                if (float(C.rel_lum(c)[0]) + 0.05) / 0.05 < C.CONTRAST_MIN:
                    out.append(f"statement {k} settles at level {lv:.2f}: its contrast on black is under {C.CONTRAST_MIN}")
    for p in text_prims(spec, int(spec["frames"]) / FPS):
        if p["k"] != "text" or p.get("part") in ("tag",):
            continue
        cap = P.cap_px(p["role"])
        need = X.PHONE_CAP_MIN if p["role"] in ("credit", "inset") else C.PHONE_LABEL_CAP_MIN
        if cap < need:
            out.append(f"{p['key']}: cap height {cap:.1f} px is under {need} (6 or 8 px at 390 px wide)")
    return out


def rows(spec: dict) -> dict:
    """Items by rules.row_report (R7, the one implementation) at the end of the shot: the tag is not counted, the unit is one item.
    Package B uses plain baselines only (no wrapped statement), so items equal baselines plus the unit."""
    r = RU.row_report(text_prims(spec, int(spec["frames"]) / FPS))
    return {"rows": r["items"], "baselines_plain": r["baselines_plain"], "words": r["words"], "exception_b_statements": r["exception_b"],
            "uses_exception_b": bool(r["exception_b"])}


def densest(spec: dict) -> dict:
    """The plain baseline count and the word count at the densest frame (the most words on screen), over every frame."""
    best = None
    for i in range(int(spec["frames"])):
        r = RU.row_report(text_prims(spec, i / FPS))
        key = (r["words"], r["baselines_plain"])
        if best is None or key > best[0]:
            best = (key, i, r)
    return {"frame": best[1], "words": best[2]["words"] + len(spec["case_tag"].split()), "words_include_tag": True, "baselines_plain": best[2]["baselines_plain"], "items": best[2]["items"]}


def timing_problems(spec: dict) -> list:
    out = []
    ts = sorted(float(c["t"]) for c in spec["cues"])
    if any(b - a < RU.EVENT_GAP - 1e-9 for a, b in zip(ts, ts[1:])):
        out.append("two arrivals closer than 0.4 s (look spec 7)")
    for c in spec["cues"]:
        if c.get("word_t") is not None and c["t"] > c["word_t"] + RU.FRAME_TOL:
            out.append(f"cue {c['action']} is later than its word")
    d = densest(spec)
    if d["items"] > RU.MAX_LINES:
        out.append(f"frame {d['frame']}: {d['items']} text items (at most {RU.MAX_LINES}; {d['baselines_plain']} plain baselines, {d['words']} words)")
    return out


def text_distances(spec: dict, frames=None) -> dict:
    """Exact Euclidean distance from each text element's box to the nearest visible plate pixel (8-bit luma at VISIBLE_LUMA_8BIT), worst frame."""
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


def shape_distances(spec_in: dict, frames=None, floor: int = None) -> dict:
    """For the drawn shapes (ring, Moon, bulge outlines, arrows, clock, markers): the nearest approach of sampled points to the visible edge."""
    spec = spec_in
    nf = int(spec["frames"])
    frames = frames if frames is not None else sorted(set(range(0, nf, max(1, nf // 12))) | {nf - 1})
    res = {}
    for i in frames:
        t = i / FPS
        spec = morph(spec_in, t)
        ph_ = plate_layer(spec, i)
        vis = L.visible_mask(ph_) if floor is None else (L.luma8(ph_) >= floor)
        off = plate_off(spec, i) if spec.get("ring") else (0.0, 0.0)
        for e in spec["elements"]:
            pts = []
            if e["type"] == "ring":
                pts = [p for p in ring_points(spec, 0, 360, 360, off) if inside_band(p)]
                m = _pol((e["c"][0] + off[0], e["c"][1] + off[1]), e["r"], moon_angle(spec, t))
                for nm, ps in (("moon", [m]),):
                    d = min(L.box_distance(vis, (p[0] - 24, p[1] - 24, p[0] + 24, p[1] + 24)) for p in ps)
                    res.setdefault("moon", []).append(d)
            elif e["type"] == "bulge":
                pts = ellipse_pts((spec["ring"]["c"][0] + off[0], spec["ring"]["c"][1] + off[1]), e["a"], e["b"], moon_angle(spec, t) - e.get("lag_deg", 0.0), 120)
                pts = [p for p in pts if inside_band(p)]
            elif e["type"] in ("arrow", "sunmark", "clock", "marker"):
                c = marker_c(spec, e, i) if e["type"] == "marker" else (e.get("c") or e.get("from"))
                r = e.get("r", 0)
                pts = [tuple(e["from"]), tuple(e["to"])] if e["type"] == "arrow" else [(c[0] - r - 6, c[1] - r - 6), (c[0] + r + 6, c[1] + r + 6)]
            if pts:
                d = min(L.box_distance(vis, (p[0], p[1], p[0], p[1])) for p in pts[::2])
                res.setdefault(e["id"], []).append(d)
    return {k: round(min(v), 1) for k, v in res.items()}


def placement_problems(spec: dict, frames=None) -> list:
    out = []
    nf = int(spec["frames"])
    frames = frames if frames is not None else frames_to_check(spec)
    for i in frames:
        i = min(max(i, 0), nf - 1)
        t = i / FPS
        ph = plate_layer(spec, i)
        vis = L.visible_mask(ph)
        lum = X.luminance(ph)
        prims = [p for p in text_prims(spec, t) if p["alpha"] >= 0.02]
        for p in prims:
            if p.get("part") == "tag":
                continue
            b = P.text_box(p)
            if not X._inside(b, P.SAFE):
                out.append(f"frame {i}: {p['key']} {tuple(round(v) for v in b)} is outside title-safe {P.SAFE}")
            if L.box_distance(vis, b) < CLEAR:
                out.append(f"frame {i}: {p['key']} {tuple(round(v) for v in b)} is within {CLEAR} px of the plate's visible content (8-bit luma {L.VISIBLE_LUMA_8BIT})")
            if p["alpha"] > 0.999:
                x0, y0, x1, y1 = [int(round(v)) for v in b]
                under = lum[max(0, y0 - 6):y1 + 6, max(0, x0 - 6):x1 + 6]
                bg = float(np.percentile(under, 99))
                fg = float(C.rel_lum(np.array(P.hexrgb(p["colour"]), np.float32)[None])[0])
                if (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05) < C.CONTRAST_MIN:
                    out.append(f"frame {i}: {p['key']} contrast under {C.CONTRAST_MIN}")
        items = [(p["key"], P.text_box(p)) for p in prims]
        for a_i in range(len(items)):
            for b_i in range(a_i + 1, len(items)):
                if X._overlap((items[a_i][1][0] - 1, items[a_i][1][1] - 1, items[a_i][1][2] + 1, items[a_i][1][3] + 1), items[b_i][1]):
                    out.append(f"frame {i}: {items[a_i][0]} overlaps {items[b_i][0]}")
        if out:
            break
    return out


def _pt_box(p, b) -> float:
    dx = max(b[0] - p[0], 0.0, p[0] - b[2])
    dy = max(b[1] - p[1], 0.0, p[1] - b[3])
    return math.hypot(dx, dy)


def drawn_lines(spec: dict, i: int) -> dict:
    """The moving drawn lines of frame i as point lists: the dashed ring and the bulge outline (inside the band they are drawn in), the Moon
    marker (a ring of points at its knock-out radius), the year clock's outline and the arrows. Leaders are not here: each ends on its label."""
    t = i / FPS
    spec = morph(spec, t)
    off = plate_off(spec, i) if spec.get("ring") else (0.0, 0.0)
    out = {}
    for e in spec["elements"]:
        if fade(spec, e.get("cue"), t) < RU.VISIBLE:
            continue
        if e["type"] == "ring":
            kp = keep_pred(spec, t)
            out["ring"] = [p for r_ in kept_runs(spec, ring_points(spec, 0, 360, 720, off), kp) for p in r_] if spec.get("min_run_px") else [p for p in ring_points(spec, 0, 360, 720, off) if kp(p)]
            mc = _pol((e["c"][0] + off[0], e["c"][1] + off[1]), e["r"], moon_angle(spec, t))
            out["moon"] = [(mc[0] + 24 * math.cos(2 * math.pi * k / 24), mc[1] + 24 * math.sin(2 * math.pi * k / 24)) for k in range(24)]
        elif e["type"] == "bulge":
            c = (spec["ring"]["c"][0] + off[0], spec["ring"]["c"][1] + off[1])
            kp = keep_pred(spec, t)
            pb_ = ellipse_pts(c, e["a"], e["b"], bulge_axis_deg(spec, t), 480)
            out["bulge"] = [p for r_ in kept_runs(spec, pb_, kp) for p in r_] if spec.get("min_run_px") else [p for p in pb_ if kp(p)]
        elif e["type"] == "clock":
            r = e["r"] + 6
            out["clock"] = [(e["c"][0] + r * math.cos(2 * math.pi * k / 48), e["c"][1] + r * math.sin(2 * math.pi * k / 48)) for k in range(48)]
        elif e["type"] == "sunglyph":
            r = e["r"] + 17                                  # the rays reach r + 15 and are 4 px wide
            out["sun:" + e["id"]] = [(e["c"][0] + r * math.cos(2 * math.pi * k / 32), e["c"][1] + r * math.sin(2 * math.pi * k / 32)) for k in range(32)]
        elif e["type"] == "arrow":
            n = 12
            out["arrow:" + e["id"]] = [(e["from"][0] + (e["to"][0] - e["from"][0]) * k / n, e["from"][1] + (e["to"][1] - e["from"][1]) * k / n) for k in range(n + 1)]
    return out


def drawn_problems(spec: dict, frames=None, margin: float = CLEAR) -> list:
    """Root cause of package B's re-review findings R26-r2-01 and R46-r2-01: the old measure looked at the limb, never at the lines that move.
    Refuses, on EVERY frame (or the frames given): (a) any drawn line (ring, bulge outline, Moon marker, year clock, arrow) closer than `margin`
    to the box of a visible text item (the credit unit included; a leader ends on its label and is not a line here); (b) the year clock closer
    than `margin` to the plate's visible content. Returns the worst case per pair as a message."""
    out = []
    nf = int(spec["frames"])
    for i in (frames if frames is not None else range(nf)):
        t = i / FPS
        lines = drawn_lines(spec, i)
        if not lines:
            continue
        boxes = [(p["key"], P.text_box(p)) for p in text_prims(spec, t) if p["k"] == "text" and p["alpha"] >= RU.VISIBLE and p.get("part") != "tag"]
        for ln, pts in lines.items():
            for key, b in boxes:
                if ln.startswith("arrow:") and key.startswith(ln.split(":")[1]):
                    continue
                d = min(_pt_box(p, b) for p in pts)
                if d < margin:
                    out.append(f"frame {i}: drawn line {ln} is {d:.1f} px from text {key} (at least {margin} px on every frame)")
        if "clock" in lines and (frames is not None or i % 2 == 0 or i == nf - 1):
            vis = L.visible_mask(plate_layer(spec, i))
            d = min(L.box_distance(vis, (p[0], p[1], p[0], p[1])) for p in lines["clock"])
            if d < margin:
                out.append(f"frame {i}: the year clock is {d:.1f} px from the plate's visible content (at least {margin} px on every frame)")
        if len(out) >= 6:
            break
    return out


MOON_HALO = 24.0           # the Moon marker's dark halo (its knock-out radius)
EDGE_MARGIN = 48.0         # the marker and its halo stay this far inside every frame edge


def tide_state(spec: dict, i: int) -> dict:
    """Frame i of a tide shot: globe radius, the Moon's centre, the nearest approach of the Moon's centre to the water outline (and the gap from the
    marker's halo to the outline), and the marker's room to each frame edge."""
    t = i / FPS
    sp = morph(spec, t)
    off = plate_off(sp, i)
    rg = next(e for e in sp["elements"] if e["type"] == "ring")
    c = (sp["ring"]["c"][0] + off[0], sp["ring"]["c"][1] + off[1])
    m = _pol(c, rg["r"], moon_angle(sp, t))
    bu = next(e for e in sp["elements"] if e["type"] == "bulge")
    pts = ellipse_pts(c, bu["a"], bu["b"], bulge_axis_deg(sp, t), 720)
    d = min(math.hypot(p[0] - m[0], p[1] - m[1]) for p in pts)
    inside = _in_ellipse(m, c, bu["a"], bu["b"], bulge_axis_deg(sp, t))
    return {"R": sp["tide_R"], "moon": m, "centre": c, "gap_px": (-d if inside else d) - MOON_HALO,
            "edge_px": min(m[0], m[1], W - m[0], H - m[1]) - MOON_HALO}


def _in_ellipse(p, c, a_, b_, rot_deg) -> bool:
    cr, sr = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    dx, dy = p[0] - c[0], p[1] - c[1]
    x, y = dx * cr - dy * sr, -(dx * sr + dy * cr)
    return (x / a_) ** 2 + (y / b_) ** 2 <= 1.0


def tide_report(spec: dict) -> dict:
    """Worst case over every frame: the smallest gap from the Moon's halo to the outline, the smallest room to a frame edge, and the nearest
    approach to an edge (frame and Moon position)."""
    g = e_ = None
    for i in range(int(spec["frames"])):
        s_ = tide_state(spec, i)
        if g is None or s_["gap_px"] < g[0]:
            g = (round(s_["gap_px"], 1), i)
        if e_ is None or s_["edge_px"] < e_[0]:
            e_ = (round(s_["edge_px"], 1), i, [round(v, 1) for v in s_["moon"]])
    return {"min_gap_halo_to_outline_px": {"px": g[0], "frame": g[1]}, "min_edge_room_px": {"px": e_[0], "frame": e_[1], "moon_xy": e_[2]}}


def tide_problems(spec: dict) -> list:
    """The tide rule on EVERY frame: the Moon (marker and halo) is outside the water outline by tide['min_gap'] px or more and EDGE_MARGIN px inside
    every frame edge; the ring's arc around the Moon and the outline's tip nearest the Moon are never clipped by the band or a keep-out."""
    td = spec.get("tide")
    out = []
    if not td:
        return out
    for i in range(int(spec["frames"])):
        t = i / FPS
        st = tide_state(spec, i)
        if st["gap_px"] < float(td["min_gap"]) - 1e-6:
            out.append(f"frame {i}: the Moon's halo is {st['gap_px']:.1f} px from the water outline (at least {td['min_gap']})")
        if st["edge_px"] < EDGE_MARGIN - 1e-6:
            out.append(f"frame {i}: the Moon marker is {st['edge_px']:.1f} px from a frame edge (at least {EDGE_MARGIN:.0f})")
        sp = morph(spec, t)
        kp = keep_pred(sp, t)
        mang = moon_angle(sp, t)
        rg = next(e for e in sp["elements"] if e["type"] == "ring")
        c = st["centre"]
        if not all(kp(_pol(c, rg["r"], mang + d_)) for d_ in (-6, -3, 0, 3, 6)):
            out.append(f"frame {i}: the ring is clipped at the Moon's own place")
        bu = next(e for e in sp["elements"] if e["type"] == "bulge")
        ax = bulge_axis_deg(sp, t)
        if not kp(_pol(c, bu["a"], ax)):
            out.append(f"frame {i}: the outline's tip nearest the Moon is clipped")
        if len(out) >= 6:
            break
    return out


LEADER_START_CLEAR = 13.0     # px from the start's centre to its text: the 5 px dot stands 8 px clear (package B round 4, R26-r3-02)
LEADER_RUN_CLEAR = 24.0       # px from a leader's run to the inset's heading (R26-r3-03)


def _seg_box(a, b, box) -> float:
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 2))
    return min(_pt_box((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n), box) for k in range(n + 1))


def inset_leader_problems(spec: dict) -> list:
    """The labelled inset's leaders: one start (dot) for each statement, at least LEADER_START_CLEAR px from every text of the shot; no run
    closer than LEADER_RUN_CLEAR px to the heading; a fork's branch starts on a point of its statement's own leader (never a second dot)."""
    out = []
    ins = [e for e in spec["elements"] if e["type"] == "latinset"]
    if not ins:
        return out
    e = ins[0]
    prims = [p for p in text_prims(spec, int(spec["frames"]) / FPS) if p["k"] == "text" and p.get("part") != "tag"]
    heading = next(P.text_box(p) for p in prims if p.get("part") == "inset")
    starts = {}
    for ld in e["leaders"]:
        if not ld.get("fork"):
            starts.setdefault(ld["s"], []).append(tuple(ld["pts"][0]))
            d0 = min(_pt_box(tuple(ld["pts"][0]), P.text_box(p)) for p in prims)
            need = float(ld.get("start_clear", LEADER_START_CLEAR))      # the horizon leader keeps the 8 px its round-3 review passed
            if d0 < need:
                out.append(f"leader of statement {ld['s']} starts {d0:.1f} px from a text (at least {need:.0f} px)")
        else:
            on = any(_seg_box(a, b, (ld['pts'][0][0], ld['pts'][0][1], ld['pts'][0][0], ld['pts'][0][1])) < 0.5
                     for o in e["leaders"] if o is not ld and o["s"] == ld["s"] and not o.get("fork") for a, b in zip(o["pts"], o["pts"][1:]))
            if not on:
                out.append(f"a fork of statement {ld['s']} does not start on that statement's own leader")
        for a, b in zip(ld["pts"], ld["pts"][1:]):
            d = _seg_box(a, b, heading)
            if d < LEADER_RUN_CLEAR:
                out.append(f"a leader of statement {ld['s']} runs {d:.1f} px from the heading (at least {LEADER_RUN_CLEAR:.0f} px)")
                break
    for s_, v in starts.items():
        if len(v) != 1:
            out.append(f"statement {s_} has {len(v)} leader starts (one, forked)")
    return out


def check(spec: dict, frames=None) -> list:
    out = spec_problems(spec)
    if any("missing" in p for p in out):
        return out
    return out + inset_leader_problems(spec) + tide_problems(spec) + legibility_problems(spec) + timing_problems(spec) + placement_problems(spec, frames) + drawn_problems(spec)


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
    return {"free_pixels": n, "differing_pixels": bad, "max_diff": mx}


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
                            "window": [round(v, 3) for v in window_box(spec, i)], "free_pixels": int(free.sum()),
                            "differing_pixels": int(((d > 0) & free).sum())})
            yield fr
    C.encode_frames(frames(), nf, path, L.ENCODER)
    tag = C.tag_colr_range(path)
    m = {"shot": n, "clip": str(path), "clip_sha256": C.sha256(path), "frames": nf, "fps": FPS, "size": [W, H],
         "wall_seconds": round(time.time() - t0, 1),
         "plate": {k: spec["plate"][k] for k in ("id", "path", "sha256", "size", "sha1080_file", "sha1080_sha256", "max_zoom")},
         "windows": {"first": window_box(spec, 0), "last": window_box(spec, nf - 1), "zoom": [window_params(spec, 0)[0], window_params(spec, nf - 1)[0]]},
         "spec": {"path": str(spec_path(n).relative_to(ROOT)), "sha256": C.sha256(spec_path(n))},
         "timing": {"path": str(Path(C.TIMING).relative_to(ROOT)), "sha256": C.sha256(C.TIMING)},
         "cues": [{"action": c["action"], "t": c["t"], "word_t": c.get("word_t")} for c in spec["cues"]],
         "credit_lines": spec["unit"]["lines"],
         "encoder": {"name": L.ENCODER, "extra": "-bits_per_mb 8000", "colour_atom": tag, "colour_probe": C.probe_colour(path)},
         "declared": {"rule": "24 px at VISIBLE_LUMA_8BIT applies to opaque panels and text standing in the sky; an element inside the halo or on the planet's ground is measured and declared here (no pass or fail)",
                      "text_worst_distance_px_floor_6": text_distances(spec),
                      "shapes_nearest_px": {f"floor_{f}": shape_distances(spec, None, f) for f in (6, 10, 20)}},
         "code": C.code_revision(), "code_files_read_by_the_build": L.modules_read()}
    if spec["plate"].get("extend"):
        m["plate_extension"] = extension_report(spec)
    m["frame_records"] = {"count": len(records), "all_equal_away_from_overlays": all(r["differing_pixels"] == 0 for r in records),
                          "differing_pixels_total": sum(r["differing_pixels"] for r in records), "rows": rows(spec), "densest_frame": densest(spec)}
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
            print("pkgb check:", e)
        print(f"shot {a.shot}: {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    if a.report:
        print(json.dumps({"text": text_distances(spec), "shapes": shape_distances(spec), "rows": rows(spec), "densest": densest(spec),
                          "cues": [(c["action"], c["t"], c.get("word_t")) for c in spec["cues"]]}, indent=1))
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
