#!/usr/bin/env python3
"""Look proof v2: shots 21, 11 and 14 drawn as pictures with the facts on them (look spec v1 section 11).

  pictures.py N                 -> $VECTOR_OUT/shot-NN-finished.mp4 (1920 x 1080, 24 fps, the spec's frame count)
  pictures.py N --stills 0 100  -> finished PNG frames
  pictures.py N --check         framing check on every frame, inputs and their sha256

Every frame is: a rendered, lit picture of the subject (insets.py, cutaway.py, the G-space star field) -> the marks and
labels (strokes with real glow, drawn at 2x and reduced) -> the finishing pass of finish.py (shadow, bloom, vignette,
grain) -> a light spill from the Sun over everything near it (21). The corner tag and the eyebrow title (the one title role
of every shot) sit outside the camera. All text is looked up in the shot spec by key; no string or figure lives here.

Each shot is two functions: scene_NN(spec, t) returns the marks and labels at time t as primitives plus a state dict
(angles, positions) that the picture uses, so the framing check and the geometry tests run without drawing a picture;
picture_NN(spec, state, i, n, params) draws the picture itself.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import subprocess
import sys
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import finish as F           # noqa: E402
import grounds as G          # noqa: E402
import insets as I           # noqa: E402
import tokens as K           # noqa: E402

W, H, FPS = 1920, 1080, 24
OUT = F.OUT
FONT_DIR = Path("/usr/share/fonts/opentype/inter")

# ---- framing (look spec 11.5; review L15, L23): measured in output pixels after the camera
SAFE = (96, 54, 1824, 929)          # 90 per cent title-safe box; y 929 down is the caption zone
TAG_CLEAR = 40                      # nothing within 40 px of the corner tag
LEADING_MIN_EM = 0.25               # stacked lines: gap at least 0.25 em of the larger line

# ---- type: one set of roles for all three shots (cap height in px at 1080p)
FACE = {"hero": "InterDisplay-Bold.otf", "unit": "Inter-Medium.otf", "label": "Inter-Medium.otf",
        "note": "Inter-Medium.otf", "eyebrow": "Inter-SemiBold.otf", "tag": "Inter-Medium.otf",
        "credit": "Inter-Regular.otf", "key": "Inter-SemiBold.otf"}
CAP = {"hero": 104, "unit": 57, "label": 49, "key": 49, "note": 44, "eyebrow": 35, "tag": 42, "credit": 32}
EYEBROW_TRACK = 0.16                # letter spacing of the eyebrow, em

TAG_XY = (110, 67)                  # top-left of the corner tag (kit: safe box corner)
TAG_PAD = (26, 20)


def hexrgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


@lru_cache(maxsize=64)
def font(role: str, scale: int = 1) -> ImageFont.FreeTypeFont:
    path = str(FONT_DIR / FACE[role])
    probe = ImageFont.truetype(path, 1000, layout_engine=ImageFont.Layout.RAQM)
    x0, y0, x1, y1 = probe.getbbox("H")
    ratio = (y1 - y0) / 1000.0
    return ImageFont.truetype(path, max(1, int(round(CAP[role] / ratio * scale))), layout_engine=ImageFont.Layout.RAQM)


def cap_px(role: str) -> float:
    f = font(role)
    x0, y0, x1, y1 = f.getbbox("H")
    return float(y1 - y0)


def text_runs(prim) -> list:
    """[(text, role)] of a text primitive: a hero figure is set as figure + thin space + unit (look spec 4)."""
    return prim.get("runs") or [(prim["shown"], prim["role"])]


def text_box(prim) -> tuple:
    """Box of a text primitive in layout px: (x0, y0, x1, y1), the ink of capitals and figures (baseline anchored)."""
    x, y = prim["xy"]                 # x: left, y: baseline
    width = 0.0
    top = 0.0
    desc = 0.0
    for txt, role in text_runs(prim):
        f = font(role)
        width += _advance(txt, role)
        top = max(top, cap_px(role))
        desc = max(desc, f.getbbox("g")[3] - f.getbbox("H")[3] if any(ch in txt for ch in "gjpqy,") else 0)
    if prim.get("align") == "right":
        x -= width
    elif prim.get("align") == "centre":
        x -= width / 2
    return (x, y - top, x + width, y + desc)


_PLAIN_HYPHEN = False        # off by default: every existing spec draws and measures as before (tabular figures widen the hyphen)


def set_plain_hyphen(on: bool) -> bool:
    """Switch the plain-hyphen layout on or off; returns the previous setting. On: a hyphen between two letters is set without tnum."""
    global _PLAIN_HYPHEN
    prev, _PLAIN_HYPHEN = _PLAIN_HYPHEN, bool(on)
    return prev


@contextmanager
def plain_hyphen(on: bool = True):
    """`with pictures.plain_hyphen(): ...` for a shot whose spec carries "plain_hyphen": true (a builder turns it on for that shot only)."""
    prev = set_plain_hyphen(on)
    try:
        yield
    finally:
        set_plain_hyphen(prev)


def _pieces(txt: str) -> list:
    """[(piece, tabular)]: with the switch on, a hyphen between two letters is its own piece set without tnum; otherwise one tabular piece."""
    if not _PLAIN_HYPHEN or "-" not in txt:
        return [(txt, True)]
    out, cur = [], ""
    for i, ch in enumerate(txt):
        if ch == "-" and 0 < i < len(txt) - 1 and txt[i - 1].isalpha() and txt[i + 1].isalpha():
            if cur:
                out.append((cur, True))
            out.append(("-", False))
            cur = ""
        else:
            cur += ch
    if cur:
        out.append((cur, True))
    return out


def _piece_len(f, piece: str, tab: bool) -> float:
    return f.getlength(piece, features=["tnum"]) if tab else f.getlength(piece, features=["-tnum"])


def _advance(txt: str, role: str) -> float:
    f = font(role)
    if role == "eyebrow":
        return sum(f.getlength(ch, features=["tnum"]) for ch in txt) + EYEBROW_TRACK * CAP[role] / 0.727 * (len(txt) - 1)
    if not _PLAIN_HYPHEN:
        return f.getlength(txt, features=["tnum"])
    return sum(_piece_len(f, pc, tab) for pc, tab in _pieces(txt))


# ------------------------------------------------------------------ primitives
# text:  {"k": "text", "key", "shown", "role", "xy" (left, baseline), "colour", "alpha", "runs"?, "align"?, "hud"?}
# line:  {"k": "line", "pts", "colour", "width", "alpha", "glow", "dash"?, "head"?}
# disc:  {"k": "disc", "c", "r", "colour", "alpha", "glow"}


def T(spec, key, role, xy, colour=K.INK, alpha=1.0, shown=None, **kw):
    s = spec["strings"][key] if (key in spec["strings"] or key != "case_tag") else spec["case_tag"]   # shot 20: the card is the tag
    return {"k": "text", "key": key, "text": s, "shown": shown if shown is not None else s, "role": role, "xy": xy,
            "colour": colour, "alpha": float(alpha), **kw}


def L(pts, colour, width, alpha=1.0, glow=0.0, **kw):
    return {"k": "line", "pts": [tuple(map(float, p)) for p in pts], "colour": colour, "width": float(width),
            "alpha": float(alpha), "glow": float(glow), **kw}


def D(c, r, colour, alpha=1.0, glow=0.0, **kw):
    return {"k": "disc", "c": tuple(map(float, c)), "r": float(r), "colour": colour, "alpha": float(alpha), "glow": float(glow), **kw}


def prim_box(p) -> tuple:
    if p["k"] == "text":
        return text_box(p)
    if p["k"] == "disc":
        x, y = p["c"]; r = p["r"]
        return (x - r, y - r, x + r, y + r)
    xs = [q[0] for q in p["pts"]]; ys = [q[1] for q in p["pts"]]
    w = p["width"] / 2 + (p.get("head") or 0)
    return (min(xs) - w, min(ys) - w, max(xs) + w, max(ys) + w)


def ease(a):
    a = min(max(a, 0.0), 1.0)
    return a * a * (3 - 2 * a)


def fade(t, t0, run=0.5):
    return ease((t - t0) / run)


def tag(spec) -> dict:
    return T(spec, "case_tag", "tag", (TAG_XY[0] + TAG_PAD[0], TAG_XY[1] + TAG_PAD[1] + CAP["tag"]), hud=True)


def tag_box(spec) -> tuple:
    x0, y0, x1, y1 = text_box(tag(spec))
    return (TAG_XY[0], TAG_XY[1], x1 + TAG_PAD[0], TAG_XY[1] + 2 * TAG_PAD[1] + CAP["tag"])


def eyebrow(spec, key, alpha) -> dict:
    """The one title role of every shot: letter-spaced capitals, top-left under the tag, 40 px clear of it."""
    tb = tag_box(spec)
    return T(spec, key, "eyebrow", (TAG_XY[0], tb[3] + TAG_CLEAR + 8 + CAP["eyebrow"]), K.INK2, alpha,
             shown=spec["strings"][key].upper(), hud=True)


# ------------------------------------------------------------------ drawing

class Layer:
    """Marks at 2x (RGBA, reduced to 1x), glow at 1x (RGB, the brightest of the overlapping primitives), the HUD (RGBA, 2x)."""

    def __init__(self):
        self.marks = Image.new("RGBA", (2 * W, 2 * H), (0, 0, 0, 0))
        self.glow = Image.new("RGB", (W, H), (0, 0, 0))
        self.hud = Image.new("RGBA", (2 * W, 2 * H), (0, 0, 0, 0))
        self.amber = Image.new("L", (W, H), 0)     # fix pass 1 (V54): where amber marks and their glow lie (hue-preserving roll-off)

    def draw(self, p):
        """Draw one primitive. v6 (V41): the primitive is drawn on its own transparent tile and then composited OVER what is
        already there (marks, HUD) and added by maximum to the glow. v2 to v5 drew straight onto the shared RGBA image, where
        PIL replaces pixels instead of blending them: a copy of the unit laid at alpha near 0 over the unit block or the arrow
        head wiped them to transparent for a few frames (review V41)."""
        if p["alpha"] <= 0.003:
            return
        pad = 40
        bx = prim_box(p)
        if p["k"] == "text" and p.get("plate"):
            px0, py0, px1, py1 = p["plate"]
            bx = (min(bx[0], px0), min(bx[1], py0), max(bx[2], px1), max(bx[3], py1))
        x0 = max(0, int(math.floor(bx[0])) - pad)
        y0 = max(0, int(math.floor(bx[1])) - pad)
        x1 = min(W, int(math.ceil(bx[2])) + pad)
        y1 = min(H, int(math.ceil(bx[3])) + pad)
        if x1 <= x0 or y1 <= y0:
            return
        hud = p.get("hud")
        if not hud and str(p["colour"]).upper() == K.TAKEAWAY.upper():
            self._mask_amber(p, bx)
        tile = Image.new("RGBA", (2 * (x1 - x0), 2 * (y1 - y0)), (0, 0, 0, 0))
        gtile = Image.new("RGB", (x1 - x0, y1 - y0), (0, 0, 0))
        d = ImageDraw.Draw(tile, "RGBA")
        dg = ImageDraw.Draw(gtile)
        self._paint(p, d, dg, x0, y0)
        target = self.hud if hud else self.marks
        target.alpha_composite(tile, dest=(2 * x0, 2 * y0))
        if not hud and gtile.getbbox():
            box = (x0, y0, x1, y1)
            self.glow.paste(ImageChops.lighter(self.glow.crop(box), gtile), box)

    def _mask_amber(self, p, bx):
        """Mark the area an amber primitive and its glow and bloom can light (V54), generously: its box grown by the glow width
        and the widest bloom blur."""
        grow = AMBER_MASK_PAD + (1.1 * float(p.get("glow_w") or p.get("width", 0.0) * 2.2) if p["k"] == "line" else 0.0)
        if p["k"] == "disc":
            grow += 0.6 * p["r"]
        ImageDraw.Draw(self.amber).rectangle([bx[0] - grow, bx[1] - grow, bx[2] + grow, bx[3] + grow], fill=255)

    def _paint(self, p, d, dg, ox, oy):
        """Paint p on the tile (d: RGBA at 2x, dg: glow RGB at 1x) whose top-left is (ox, oy) in layout px."""
        col = hexrgb(p["colour"])
        a = int(round(255 * min(p["alpha"], 1.0)))

        def X(x):
            return 2 * (x - ox)

        def Y(y):
            return 2 * (y - oy)

        if p["k"] == "text":
            x0, y0, x1, y1 = text_box(p)
            x, base = x0, p["xy"][1]
            if p.get("plate"):                               # the tag's pill
                px0, py0, px1, py1 = p["plate"]
                d.rounded_rectangle([X(px0), Y(py0), X(px1), Y(py1)], radius=2 * 14,
                                    fill=hexrgb(K.PANEL) + (int(a * 0.92),), outline=hexrgb(K.LINE) + (a,), width=5)
            for txt, role in text_runs(p):
                f = font(role, 2)
                if role == "eyebrow":
                    sp = EYEBROW_TRACK * CAP[role] / 0.727
                    for ch in txt:
                        d.text((X(x), Y(base)), ch, font=f, fill=col + (a,), anchor="ls", features=["tnum"])
                        x += font(role).getlength(ch) + sp
                elif not _PLAIN_HYPHEN:
                    d.text((X(x), Y(base)), txt, font=f, fill=col + (a,), anchor="ls", features=["tnum"])
                    x += _advance(txt, role)
                else:
                    for pc, tab in _pieces(txt):
                        d.text((X(x), Y(base)), pc, font=f, fill=col + (a,), anchor="ls", features=["tnum"] if tab else ["-tnum"])
                        x += _piece_len(font(role), pc, tab)
            return
        if p["k"] == "disc":
            (x, y), r = p["c"], p["r"]
            if p.get("ring"):
                d.ellipse([X(x - r), Y(y - r), X(x + r), Y(y + r)], outline=col + (a,), width=int(2 * p["ring"]))
            else:
                d.ellipse([X(x - r), Y(y - r), X(x + r), Y(y + r)], fill=col + (a,))
            if p["glow"] > 0:
                g = tuple(int(c * p["glow"] * p["alpha"]) for c in col)
                dg.ellipse([x - r * 1.6 - ox, y - r * 1.6 - oy, x + r * 1.6 - ox, y + r * 1.6 - oy], fill=g)
            return
        pts = p["pts"]
        if p.get("fill"):                                    # fix pass 8: a closed polyline may be filled (a translucent wedge); fill_only draws no edge
            d.polygon([(X(x), Y(y)) for x, y in pts], fill=col + (int(round(a * float(p["fill"]))),))
            if p.get("fill_only"):
                return
        segs = visible_segments(p)
        wpx = max(1, int(round(2 * p["width"])))
        for s in segs:
            if len(s) >= 2:
                d.line([(X(x), Y(y)) for x, y in s], fill=col + (a,), width=wpx, joint="curve")
                if p.get("caps", True) and not p.get("dash"):
                    for (x, y) in (s[0], s[-1]):
                        d.ellipse([X(x) - wpx / 2, Y(y) - wpx / 2, X(x) + wpx / 2, Y(y) + wpx / 2], fill=col + (a,))
            if p["glow"] > 0:
                g = tuple(int(c * p["glow"] * p["alpha"]) for c in col)
                dg.line([(x - ox, y - oy) for x, y in s], fill=g, width=max(1, int(round(p.get("glow_w") or p["width"] * 2.2))))
        if p.get("head"):
            (xa, ya), (xb, yb) = pts[-2], pts[-1]
            ang = math.atan2(yb - ya, xb - xa)
            hl = p["head"]
            tip = (xb + math.cos(ang) * hl * 0.55, yb + math.sin(ang) * hl * 0.55)
            l_ = (xb + math.cos(ang + 2.5) * hl * 0.75, yb + math.sin(ang + 2.5) * hl * 0.75)
            r_ = (xb + math.cos(ang - 2.5) * hl * 0.75, yb + math.sin(ang - 2.5) * hl * 0.75)
            d.polygon([(X(tip[0]), Y(tip[1])), (X(l_[0]), Y(l_[1])), (X(r_[0]), Y(r_[1]))], fill=col + (a,))
            if p["glow"] > 0:
                g = tuple(int(c * p["glow"] * p["alpha"]) for c in col)
                dg.polygon([(tip[0] - ox, tip[1] - oy), (l_[0] - ox, l_[1] - oy), (r_[0] - ox, r_[1] - oy)], fill=g)

    def amber_mask(self) -> np.ndarray:
        return np.asarray(self.amber, dtype=np.float32)[..., None] / 255.0

    def arrays(self, params):
        m = np.asarray(self.marks.reduce(2), dtype=np.float32) / 255.0
        obj = np.concatenate([m[..., :3] * m[..., 3:4], m[..., 3:4]], axis=2)
        g = np.asarray(self.glow, dtype=np.float32) / 255.0
        glow = 0.55 * F.blur(g, 5) + 0.45 * F.blur(g, 16)
        h = np.asarray(self.hud.reduce(2), dtype=np.float32) / 255.0
        hud = np.concatenate([h[..., :3] * h[..., 3:4], h[..., 3:4]], axis=2)
        return obj, glow * 1.6, hud


def _clip_out(segs, c, r):
    """Pieces of the polylines in segs that lie at least r from c (a line is not drawn through a disc, but its dash pattern
    is laid on the whole line first, so the dashes stay where they are as the disc moves)."""
    out = []
    for s_ in segs:
        for (x0, y0), (x1, y1) in zip(s_, s_[1:]):
            dx, dy = x1 - x0, y1 - y0
            a = dx * dx + dy * dy
            if a < 1e-12:
                continue
            fx, fy = x0 - c[0], y0 - c[1]
            b = 2 * (fx * dx + fy * dy)
            cc = fx * fx + fy * fy - r * r
            disc = b * b - 4 * a * cc
            cuts = [0.0, 1.0]
            if disc > 0:
                sq = math.sqrt(disc)
                cuts += [t for t in ((-b - sq) / (2 * a), (-b + sq) / (2 * a)) if 0 < t < 1]
            cuts.sort()
            for t0, t1 in zip(cuts, cuts[1:]):
                tm = (t0 + t1) / 2
                if math.hypot(fx + dx * tm, fy + dy * tm) >= r - 1e-9 and t1 - t0 > 1e-9:
                    out.append([(x0 + dx * t0, y0 + dy * t0), (x0 + dx * t1, y0 + dy * t1)])
    return out


def visible_segments(p) -> list:
    """The polylines a line primitive really draws: its dashes, with the part inside its clip_out disc left out."""
    pts = p["pts"]
    segs = _dashed(pts, p["dash"]) if p.get("dash") else [pts]
    if p.get("clip_out"):
        (cx, cy), r = p["clip_out"]
        segs = _clip_out(segs, (cx, cy), r)
    return segs


def _dashed(pts, dash):
    on, off = dash
    out, cur, acc, draw = [], [pts[0]], 0.0, True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        pos = 0.0
        while pos < seg:
            lim = on if draw else off
            step = min(lim - acc, seg - pos)
            pos += step; acc += step
            px, py = x0 + (x1 - x0) * pos / max(seg, 1e-9), y0 + (y1 - y0) * pos / max(seg, 1e-9)
            if draw:
                cur.append((px, py))
            if acc >= lim - 1e-9:
                if draw:
                    out.append(cur)
                draw = not draw; acc = 0.0; cur = [(px, py)]
    if draw and len(cur) > 1:
        out.append(cur)
    return out


def arc_pts(c, r, a0, a1, n=None, ry=None):
    """Points of an arc in screen px; angles in degrees, counter-clockwise on screen (math convention, y up)."""
    n = n or max(4, int(abs(a1 - a0) * r / 180 * math.pi / 6))
    ry = r if ry is None else ry
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), c[1] - ry * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
            for k in range(n + 1)]


def paste_rgba(dst: np.ndarray, img: np.ndarray, cx: float, cy: float):
    """Composite a straight-alpha float RGBA image centred at (cx, cy) onto float RGB dst (in place)."""
    n_y, n_x = img.shape[:2]
    x0, y0 = int(round(cx - n_x / 2)), int(round(cy - n_y / 2))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + n_x), min(H, y0 + n_y)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sub = img[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
    a = sub[..., 3:4]
    dst[dy0:dy1, dx0:dx1] = dst[dy0:dy1, dx0:dx1] * (1 - a) + sub[..., :3] * a


def gauss_spot(shape_hw, c, sigma):
    h, w = shape_hw
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return np.exp(-((x - c[0]) ** 2 + (y - c[1]) ** 2) / (2 * sigma * sigma))


def cues(spec) -> dict:
    return {c["action"]: float(c["t"]) for c in spec["cues"]}


# ================================================================== shot 21: the sky (G-space, the Earth on its orbit)
# Geometry (amendment 1, third clarification), Earth-centred angles in degrees, counter-clockwise seen from above the
# North Pole (math convention on screen, y up), so east is counter-clockwise and right is east at the bottom of a disc:
#   star direction  STAR_DEG = 0, fixed for the whole shot;
#   Sun fixed in the frame; the Earth moves along its orbit (circle of radius D about the Sun), counter-clockwise;
#   the Sun's direction from the Earth phi = theta * rot / (360 + theta): it turns in the direction of spin, by the
#   labelled exaggerated angle theta when the Earth has turned 360 + theta (one solar day);
#   the mark's direction = rot, 0 at the start: mark, star and Sun on one line.

S21_SUN = (1300.0, 380.0)
S21_D = 740.0
S21_R = 190.0
STAR_DEG = 0.0
SHUTTER = 0.25                      # v3: shutter length in frames for the spin and the orbital move (90 degrees; v2 had 0.5)
STAR_END = 1694.0                   # v4: the star lines run off frame (arrowheads at the safe edge); no glyph at a finite place
STAR_MARK_X = 1750.0                # v5 (V32): a still star mark beyond each arrowhead (the lines point at one fixed star)
PATH_DX = 270.0                     # v5 (V26): the travelled path is drawn this far left of the orbit, beside the Earth's limb
PATH_STUB = 44.0                    # v6 (V42): the path's upper extension is only this long, so star line 1 visibly starts at the start dot
LEAD = 0.15                         # v6 (V44): labels and the bracket start to fade in this long before their word, so they are full by its end
ARC_R21 = 470.0                     # radius of the angle arc
HERO21_DX, HERO21_DY = 96.0, 178.0  # v5 (V37): '24 h' above the Sun line, off the first star line


def rot21(spec, t) -> float:
    c = cues(spec)
    theta = float(spec["params"]["sun_offset_deg"])
    t1 = c["label_star"]
    t0 = min(c["turn"], t1 - float(_cue_dur(spec, "turn")))      # V03: the planned 2.0 s, ending as '23 h 56 min' lands
    ramp = 0.2
    if t <= t0:
        return 0.0
    if t < t1:                                          # trapezoid: one turn of 360 degrees, ending as '23 h 56 min' lands
        T_ = t1 - t0
        vmax = 360.0 / (T_ - ramp)
        u = t - t0
        if u < ramp:
            return 0.5 * vmax / ramp * u * u
        if u > T_ - ramp:
            v = T_ - u
            return 360.0 - 0.5 * vmax / ramp * v * v
        return 0.5 * vmax * ramp + vmax * (u - ramp)
    s0, s1 = c["sun_line"] + 0.12, c["label_sun"]      # the extra turn after the Sun line appears, ending as '24 h' lands
    return 360.0 + theta * ease((t - s0) / (s1 - s0))


def _cue_dur(spec, action) -> float:
    return next(float(c["dur"]) for c in spec["cues"] if c["action"] == action)


def geom21(spec, t) -> dict:
    theta = float(spec["params"]["sun_offset_deg"])
    rot = rot21(spec, t)
    phi = theta * rot / (360.0 + theta)
    psi = math.radians(180.0 + phi)
    E = (S21_SUN[0] + S21_D * math.cos(psi), S21_SUN[1] - S21_D * math.sin(psi))
    return {"rot": rot, "mark_deg": rot % 360.0, "sun_deg": phi, "star_deg": STAR_DEG, "earth": E, "theta": theta}


def u(deg, r=1.0):
    return (r * math.cos(math.radians(deg)), -r * math.sin(math.radians(deg)))


def scene_21(spec, t):
    c = cues(spec)
    g = geom21(spec, t)
    E, R, th = g["earth"], S21_R, g["theta"]
    pr = [tag(spec), eyebrow(spec, "title", fade(t, c["title"]))]
    # 'not to scale' qualifies the whole diagram (V07): a credit, lower right, a beat after the title
    pr.append(T(spec, "notscale", "credit", (SAFE[2], SAFE[3] - 22), K.INK2, fade(t, c["title"] + 0.45), align="right", hud=True))
    # orbit: faint arc of the Earth's orbit about the Sun
    E0 = (S21_SUN[0] - S21_D, S21_SUN[1])
    for orb in runs_outside(arc_pts(S21_SUN, S21_D, 160, 214, n=140), E, R + 10):
        pr.append(L(orb, K.DATA, 2.0, 0.42, dash=(10, 12), name="orbit"))
    a_now = 180.0 + g["sun_deg"]
    # v5 (V26, V06): the step the Earth has taken along its orbit is a path BESIDE the Earth, the orbit shifted left by
    # PATH_DX, from the level of the start dot down to the level of the Earth's centre; its one head points the way the
    # Earth travels (down the orbit) and is level with the centre, so it never points at the disc. Two thin extension lines
    # tie its ends to the start dot and to the Earth's limb, as a dimension does.
    gone = min(1.0, max(0.0, (math.hypot(E[0] - E0[0], E[1] - E0[1]) - (R + 4)) / 30.0))
    if g["sun_deg"] > 0.15:
        path = arc_pts(S21_SUN, S21_D, 180.0, a_now, n=80)
        path = [(x - PATH_DX, y) for x, y in path]
        # v6 (V40): the path and its head come in together (no head at full size on the first frame it exists)
        hs = ease(min(1.0, S21_D * math.radians(g["sun_deg"]) / 65.0))      # the head grows with the path: 26 px once the path is 65 px long
        pr.append(L(path, K.SKY, 5, 0.95 * ease(min(1.0, g["sun_deg"] / 1.0)), glow=0.6, head=26 * hs, name="orbit-step"))
        # v6 (V42): the extension that tied the path's start to the start dot lay on star line 1's own row and made that line seem to
        # start 270 px left of the dot; it is now a short stub at the path's start only (the start dot still has its own line)
        pr.append(L([(path[0][0] - 8, E0[1]), (path[0][0] - 8 + PATH_STUB, E0[1])], K.DATA, 2.0, 0.55 * gone, dash=(6, 7), name="path-ext-start"))
        pr.append(L([(path[-1][0] + 14, E[1]), (E[0] - R - 14, E[1])], K.DATA, 2.0, 0.55, dash=(6, 7), name="path-ext-head"))
        # V28: the start dot is drawn only once the Earth has left it (no dot over the disc)
        pr.append(D(E0, 6, K.STOPPED, 0.7 * gone, name="earth-start-dot"))
    # the fixed star: its direction is two parallel dashed lines running off frame (a star at infinity has no place in
    # the frame). v5 (V32): the first starts AT the start dot (hidden only where the Earth's disc is), the second where the
    # Earth stood as the turn ends; each ends in an arrowhead and, beyond it, a still star mark: both lines point at one
    # fixed star, so neither mark ever moves. Both stay still on screen for the whole shot (V25, V27).
    a_m = fade(t, c["earth_and_stars"])
    E_end = geom21(spec, c["label_star"])["earth"]            # where the Earth stands as the mark meets the star direction
    a_2 = fade(t, c["turn"] + 0.3, 1.0)
    if a_m > 0:
        for nm, ex, ey, al in (("star-line-start", E0[0], E0[1], 0.85 * a_m), ("star-line", E_end[0], E_end[1], 0.85 * a_2)):
            pr.append(L([(ex, ey), (STAR_END, ey)], K.INK, 3, al, dash=(14, 10), clip_out=(E, R + 14), name=nm))
            pr.append(L([(STAR_END - 6, ey), (STAR_END, ey)], "#DCE8FF", 3, al, glow=0.7, head=30, name=nm + "-head"))
            pr.append(D((STAR_MARK_X, ey), 6, "#DCE8FF", al, glow=1.1, name=nm.replace("line", "mark")))
            pr.append(L([(STAR_MARK_X - 14, ey), (STAR_MARK_X + 14, ey)], "#DCE8FF", 2, 0.8 * al, name=nm.replace("line", "mark") + "-ray"))
            pr.append(L([(STAR_MARK_X, ey - 14), (STAR_MARK_X, ey + 14)], "#DCE8FF", 2, 0.8 * al, name=nm.replace("line", "mark") + "-ray"))
    if a_m > 0:
        # the mark: a radial pointer through a bright point on the equator (the limb of a pole view); motion blurred
        prev = rot21(spec, max(0.0, t - SHUTTER / FPS))
        cur = g["rot"]
        n_s = max(1, min(10, int(abs(cur - prev) * math.pi / 180 * (R + 34) / 3)))
        for k in range(n_s):
            a = prev + (cur - prev) * (k + 1) / n_s
            tip = (E[0] + u(a, R + 34)[0], E[1] + u(a, R + 34)[1])
            pr.append(L([(E[0] + u(a, R * 0.15)[0], E[1] + u(a, R * 0.15)[1]), tip], K.INK, 5, a_m / n_s ** 0.6,
                        glow=0.5, name="mark"))
            pr.append(D((E[0] + u(a, R)[0], E[1] + u(a, R)[1]), 9, K.INK, a_m / n_s ** 0.6, glow=0.8, name="mark-dot"))
    # '23 h 56 min' as the mark meets the star direction: below the second star line, clear of it and of the angle arc (V31)
    a_s = fade(t, c["label_star"])
    pr.append(T(spec, "sidereal", "label", (E_end[0] + R + 70, E_end[1] + 84), K.INK, a_s,
                runs=_figure_runs(spec["strings"]["sidereal"], "label")))
    # Sun line, the angle and its label at the plan's cue. v7 (V48): in this order and not together: the Sun line first (full as the
    # word `Sun` starts), then the arc that hangs from it, then the label (full by the end of the word); never an arc on one line
    a_line = fade(t, c["sun_line"] - 0.30, 0.25)
    a_arc = fade(t, c["sun_line"] - 0.15, 0.25)
    if a_line > 0:
        sd = g["sun_deg"]
        p0 = (E[0] + u(sd, R + 20)[0], E[1] + u(sd, R + 20)[1])
        p1 = (S21_SUN[0] - u(sd, 58)[0], S21_SUN[1] - u(sd, 58)[1])
        pr.append(L([p0, p1], "#FFF4D6", 3, 0.85 * a_line, glow=0.25, dash=(18, 9), name="sun-line"))   # V05: not the amber of the takeaway
        # v5 (V31): the angle's vertex is where the Sun line meets the second star line (inside the disc, hidden), so the arc
        # starts exactly on the star line and ends exactly on the Sun line: it overshoots neither
        X = arc_vertex21(E, sd, E_end[1])
        pr.append(L(arc_pts(X, ARC_R21, 0.0, sd, n=30), K.INK, 3, a_arc, name="angle-arc"))
    # v6 (V44): `angle exaggerated` is full by the end of the word `Sun`; v7 (V48): it starts after the arc has started
    a_x = fade(t, c["sun_line"] - 0.05, 0.3)
    if a_x > 0:
        X = arc_vertex21(E, g["sun_deg"], E_end[1])
        pr.append(T(spec, "exaggerated", "note", (X[0] + ARC_R21 + 26, E_end[1] - 58), K.INK, a_x))
    # '24 h' (the takeaway, amber) as the mark meets the Sun direction again: above the Sun line, near the Earth
    a_h = fade(t, c["label_sun"])
    pr.append(T(spec, "solar", "hero", (E[0] + HERO21_DX, E[1] - HERO21_DY), K.TAKEAWAY, a_h,
                runs=_figure_runs(spec["strings"]["solar"], "hero")))
    return pr, g


def arc_vertex21(E, sd_deg, y_line):
    """The point where the Sun line (through E at sd_deg above the horizontal) meets the horizontal line at y_line."""
    sd = math.radians(sd_deg)
    if sd < 1e-6:
        return (E[0], E[1])
    s_ = (E[1] - y_line) / math.sin(sd)
    return (E[0] + s_ * math.cos(sd), y_line)


def _figure_runs(s: str, role: str):
    """'23 h 56 min' -> figures in the role, units in the unit size after a thin space (look spec 4)."""
    unit_role = "unit" if role == "hero" else "note"
    runs = []
    for tok in s.split(" "):
        if tok.isdigit():
            if runs:
                runs.append(("\u2009", role))
            runs.append((tok, role))
        else:
            runs.append(("\u2009" + tok, unit_role))
    return runs


def picture_21(spec, g, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    # the Sun: a light source with a hot core; its wide spill is added after the marks (sun_spill)
    sun = np.zeros((H, W, 3), np.float32)
    core = gauss_spot((H, W), S21_SUN, 16.0)
    corona = gauss_spot((H, W), S21_SUN, 46.0)
    hot = np.array([1.0, 0.98, 0.92], np.float32); warm = np.array([1.0, 0.80, 0.42], np.float32)
    sun += np.clip(core * 2.2, 0, 1)[..., None] * hot + (corona * 0.85)[..., None] * warm
    pic = pic + sun
    # the Earth, lit from the Sun's direction, turned by rot, moved along its orbit; a 180-degree shutter (prev is the
    # state half a frame earlier) blurs both the turn and the orbital move when either exceeds a few px a frame
    ip = params["insets"]["earth_v2"]
    p0 = prev or g
    rot, r0 = g["rot"], p0["rot"]
    E, E0 = g["earth"], p0["earth"]
    dpx = max(abs(math.radians(rot - r0)) * S21_R, math.hypot(E[0] - E0[0], E[1] - E0[1]))
    ns = max(1, min(8, int(math.ceil(dpx / 3.0))))
    acc = np.zeros((H, W, 4), np.float32)
    for k in range(ns):
        f = (k + 0.5) / ns if ns > 1 else 1.0
        img = I.earth_pole(S21_R, math.radians(r0 + (rot - r0) * f), math.radians(g["sun_deg"]), ip)
        pm = np.concatenate([img[..., :3] * img[..., 3:4], img[..., 3:4]], -1) / ns
        _add_at(acc, pm, E0[0] + (E[0] - E0[0]) * f, E0[1] + (E[1] - E0[1]) * f)
    return pic * (1 - acc[..., 3:4]) + acc[..., :3]


def _add_at(acc, pm, cx, cy):
    n_y, n_x = pm.shape[:2]
    x0, y0 = int(round(cx - n_x / 2)), int(round(cy - n_y / 2))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0, dx1, dy1 = max(0, x0), max(0, y0), min(W, x0 + n_x), min(H, y0 + n_y)
    if dx1 > dx0 and dy1 > dy0:
        acc[dy0:dy1, dx0:dx1] += pm[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]


def sun_spill(cam):
    s = gauss_spot((H, W), S21_SUN, 170.0) * 0.22 + gauss_spot((H, W), S21_SUN, 420.0) * 0.06
    return F.warp((s[..., None] * np.array([1.0, 0.82, 0.5], np.float32)).astype(np.float32), cam)


# ================================================================== shot 11: escape speed against the ground's speed
# The Earth from above the North Pole; its limb is the equator. At the bottom of the disc the ground moves to the right
# (east, the turn is counter-clockwise). The ground's speed at the equator is a short luminous streak along the ground
# there (the unit, present from frame 0); escape speed is a long streak leaving the planet from the same point, 24 units
# long (drawn in the true ratio); on 'twenty-four' 24 copies of the unit have been laid along it, the last landing as
# '24 x' does. No passing count is shown (amendment 1 clarification 2 allows one; it would flicker at this pace, L17).

E11 = (448.0, 498.0)
R11 = 244.0
UNIT11 = 54.0                      # px: the ground's speed at the equator (one block of the long arrow)
Y11 = E11[1] + R11 + 4.0           # the long arrow leaves the planet tangent to the limb at 6 o'clock (the eastward point)
X11 = E11[0]                       # shared origin (both start at zero on the same point)
ROT11 = 6.0                        # degrees a second the picture turns (a drawing choice, no figure)
RING11 = 11                        # unit arrows around the equator besides the one that leaves (the ground moves like this everywhere)


def lay11(spec, t) -> int:
    """Number of copies of the unit laid along the long streak at time t (the count drawn). v5 (V36): the long arrow is
    made of the copies: its head advances at a steady pace from the `escape` cue to the `twenty-four` cue (about 1.1 s),
    each copy laid as the head passes its middle, the 24th as '24 x' lands."""
    c = cues(spec)
    t0, t1 = _cue(spec, "bar", 0), c["bracket"]
    ratio = int(spec["params"]["scale_ratio"])
    if t < t0:
        return 0
    if t >= t1:
        return ratio
    return min(ratio - 1, int((t - t0) / (t1 - t0) * ratio + 0.5))


def head11(spec, t) -> float:
    """Fraction of the long arrow drawn at time t (steady: one copy per 1/24 of the laying time)."""
    c = cues(spec)
    t0, t1 = _cue(spec, "bar", 0), c["bracket"]
    return min(1.0, max(0.0, (t - t0) / (t1 - t0)))


def lay_time11(spec, k) -> float:
    """Time at which copy k (0-based) is laid (the head is half way along it); the 24th is laid as '24 x' lands."""
    c = cues(spec)
    t0, t1 = _cue(spec, "bar", 0), c["bracket"]
    ratio = int(spec["params"]["scale_ratio"])
    return t1 if k >= ratio - 1 else t0 + (k + 0.5) / ratio * (t1 - t0)


def _block(a, b, y, colour, alpha, width, name, glow=0.9):
    """A crisp block of exactly the length b - a (V12): one stroke with square ends."""
    return L([(a, y), (b, y)], colour, width, alpha, glow=glow, caps=False, name=name)


YB11 = Y11 + 22.0                  # v5 (V09): the bracket under the long arrow (all 24 copies), the unit's mark is its first piece
HEAD11 = 34.0                      # v5: a smaller head, so the bracket under the arrow clears it
XH11 = 1230.0                      # v5: the figure hangs from the bracket here, right of the unit's two-line label
BLOCK_H11 = 16.0                   # v4 (V29): blocks twice as tall as v3 so 24 separate pieces survive a phone-sized frame


def scene_11(spec, t):
    c = cues(spec)
    ratio = int(spec["params"]["scale_ratio"])
    pr = [tag(spec), eyebrow(spec, "title", fade(t, c["title"] + 0.2))]
    long_len = ratio * UNIT11
    t_bar0, t_bar1 = _cue(spec, "bar", 0), _cue(spec, "bar", 1)
    hi = 1.0 + 0.35 * math.exp(-((t - t_bar1 - 0.3) / 0.3) ** 2)
    # the ground moves at the same speed all round the equator: unit arrows along the limb, counter-clockwise (east),
    # present from frame 0; they brighten as 'equator' is spoken (no ring, no pulse beyond that)
    eq = 0.45 + 0.45 * math.exp(-((t - c["align_zero"] - 0.3) / 0.45) ** 2)
    ang_u = UNIT11 / (R11 + 14.0) * 180.0 / math.pi
    for k in range(RING11):
        a0 = -90.0 + 360.0 * (k + 1) / (RING11 + 1)                  # the one at -90 (6 o'clock) is the unit below
        if E11[1] - (R11 + 14.0) * math.sin(math.radians(a0)) < 285.0:
            continue                                                  # none under the eyebrow
        pts = arc_pts(E11, R11 + 14.0, a0 - ang_u / 2, a0 + ang_u / 2, n=6)
        pr.append(L(pts, K.SKY, 6, eq, glow=0.5, head=17, name="ring-unit"))
    # the unit at 6 o'clock: a crisp block on the limb, the same block that is laid along the long arrow
    pr.append(_block(X11 + 3.5, X11 + UNIT11 - 3.5, Y11, K.SKY, 1.0, (BLOCK_H11 + 5) * hi, "unit", glow=1.3 * hi))
    # escape speed: the long arrow leaves the planet from the same point, its label above its head
    g = head11(spec, t)
    n = lay11(spec, t)
    a_br = fade(t, c["bracket"], 0.35)                 # the figure
    a_bk = fade(t, c["bracket"] - LEAD, 0.3)           # v6 (V44): the bracket is full before `24 x` starts to arrive, so it hangs from a drawn notch
    if g > 0:
        x_end = X11 + long_len * g
        a_e = fade(t, t_bar0, 0.2)
        # the thin shaft shows only ahead of the last copy laid (no line shows through the gaps between copies, V29)
        x_a = min(x_end, X11 + n * UNIT11)
        pr.append(L([(x_a, Y11), (x_end, Y11)], K.INK, 3, (0.55 * a_e) if x_end - x_a > 1 else 0.0, glow=0.3, caps=False, name="escape"))
        # V30: the label travels in from the right of the planet's limb (and its unit arrows), never from behind them
        pr.append(T(spec, "escape", "note", (max(x_end, X11 + 640), Y11 - 40), K.INK, fade(t, t_bar0, 0.4), align="right"))
    # the copies of the unit laid along it, end to end, each exactly one block, all of one lightness (V35); each fades in
    # over 0.06 s as the head passes its middle
    for k in range(n):
        a = X11 + k * UNIT11
        te = t_bar1 + 0.05 + 0.03 * k                      # on 'ground' the copies light up one after another: same unit
        echo = 0.5 * math.exp(-((t - te) / 0.12) ** 2)
        fin = ease((t - lay_time11(spec, k)) / 0.06)
        pr.append(_block(a + 3.5, a + UNIT11 - 3.5, Y11, K.SKY, 0.95 * fin, BLOCK_H11 * (1 + 0.5 * echo), "copy",
                         glow=(0.8 + echo) * fin))
    if g > 0:
        # v6 (V41): the head is drawn after the copies, so a copy laid at the head's position never covers any of it
        pr.append(L([(X11 + long_len * g - 8, Y11), (X11 + long_len * g, Y11)], K.INK, 3, fade(t, t_bar0, 0.2), head=HEAD11, name="escape-head"))
    # the figure: '24 x' when the 24th copy lands, on 'twenty-four'. v5 (V09): the plan's bracket spans the whole long arrow
    # (all 24 copies) under it, a notch drops from it to the figure. The planet is in the way above the arrow, so it hangs below.
    pr.append(L([(X11 + 3.5, YB11), (X11 + long_len - 3.5, YB11)], K.INK, 3.5, 0.9 * a_bk, caps=False, name="bracket"))
    for xx in (X11 + 3.5, X11 + long_len - 3.5):
        pr.append(L([(xx, YB11 - 6), (xx, YB11)], K.INK, 3.5, 0.9 * a_bk, caps=False, name="bracket-tick"))
    pr.append(L([(XH11, YB11), (XH11, YB11 + 14)], K.INK, 3.5, 0.9 * a_bk, caps=False, name="bracket-notch"))
    pr.append(T(spec, "ratio", "hero", (XH11, YB11 + 14 + 12 + CAP["hero"]), K.TAKEAWAY, a_br,
                align="centre", runs=[("24", "hero"), ("\u2009x", "unit")] if spec["strings"]["ratio"] == "24 x" else None))
    # the unit's label (V08): the first copy's length is picked out on the bracket's own line by a mark of exactly that
    # length (end tick), and the label hangs from it, two lines, clear of the figure
    a_g = fade(t, t_bar1)
    pr.append(L([(X11 + 3.5, YB11), (X11 + UNIT11 - 3.5, YB11)], K.SKY, 4.5, a_g, caps=False, name="unit-leader"))
    for xx in (X11 + 3.5, X11 + UNIT11 - 3.5):
        pr.append(L([(xx, YB11 - 6), (xx, YB11)], K.SKY, 4.5, a_g, caps=False, name="unit-tick"))
    lines = _wrap11(spec["strings"]["ground"])
    for j, ln in enumerate(lines):
        pr.append(T(spec, "ground", "note", (X11 - 6, YB11 + 56 + 73 * j), K.INK, a_g, shown=ln))
    return pr, {"rot": ROT11 * t, "long_len": long_len, "unit_len": UNIT11, "copies": n,
                "ratio_shown": fade(t, c["bracket"], 0.35) > 0.02}


def _wrap11(s: str) -> list:
    """The unit's label in two lines, broken after 'ground' ('speed of the ground' / 'at the equator')."""
    i = s.find(" at ")
    return [s[:i], s[i + 1:]] if i > 0 else [s]


def _cue(spec, action, k):
    """Time of the k-th cue with this action (0-based)."""
    return [float(c["t"]) for c in spec["cues"] if c["action"] == action][k]


def picture_11(spec, st, i, n, params):
    pic = G.view("G-space", params, i, n)
    img = I.earth_pole(R11, math.radians(st["rot"]), math.radians(-12.0), params["insets"]["earth_v2"])
    paste_rgba(pic, img, E11[0], E11[1])
    return pic


# ================================================================== shot 14: spin cannot vanish (a cut-away of the planet)
# Rates are drawing choices (no figure): degrees a second each material turns east; on 'hand' each of air, sea and core
# gives the same share (SHARE of its rate) and the ground starts to turn. The narration says the three "would hand some of
# it back to the ground": the ground gains some spin, the three keep most of theirs; nothing more is drawn.

C14 = (1150.0, 480.0)        # the planet's centre = the wedge's apex = the centre of every shell
R14 = 420.0                  # the disc: the air shell's outer edge (the solid sphere is R14 / AIR)
RATE14 = {"air": 9.0, "sea": 7.0, "core": 8.0}
SHARE14 = 0.2
GROUND_RATE14 = 6.0          # v4 (V22): degrees a second the ground's material turns once its arrow is full length (drawn in
                             # proportion to the arrow's growth: nothing before the hand-off); a drawing choice, no figure
LX14 = 640.0                 # right edge of the layer labels
ARROW_SPAN = 38.0            # half span of a layer's arrow, degrees on the floor
GIVE_DEG = 12.0              # v6 (V39): each of the three arrows gives this much of its length (v5: 22); the ground arrow gets the
                             # sum, so it ends at 36 of 76 degrees while each giver keeps 64: the ground's arrow is the smallest
HAND_S = 2.0                 # seconds the hand-off takes
LEADER_IN14 = 0.15           # fix pass 1 (V60): the name's own leader fades in over this long once `stopped` is gone
STOPPED_FADE = 0.3           # v6 (V38): from `hand` the word `stopped` (with its colon) fades out over this long, and only then
                             # does the ground's arrow begin to grow: `stopped` is never on screen while the arrow has length
HAND_GLOW14 = "#E4F2FF"       # v5 (V33): the hand-off's line of light is paler than the arrows' sky blue
EDGE_DEG = -45.0             # the wedge's left cut end on the floor (the wedge spans +-45 degrees about the viewer)


def rs14() -> float:
    import cutaway as CW
    return CW.solid_radius(R14)


def _hand(spec, t):
    """Share of the hand-off done at time t: it begins once `stopped` has faded (V38) and ends HAND_S after `hand`."""
    c = cues(spec)
    return ease((t - c["ground_arrow_start"] - STOPPED_FADE) / (HAND_S - STOPPED_FADE))


def mix_hex(a, b, k):
    """Colour a moved a share k of the way to colour b (hex strings)."""
    ra, rb = hexrgb(a), hexrgb(b)
    return "#%02X%02X%02X" % tuple(int(round(x + (y - x) * min(max(k, 0.0), 1.0))) for x, y in zip(ra, rb))


def flow14(spec, t) -> dict:
    """Angle (radians) each material has turned east by time t (integral of its rate)."""
    n = max(1, int(t * 96))
    ts = np.linspace(0.0, t, n + 1)
    h = np.array([_hand(spec, x) for x in ts])
    out = {}
    for k, r in RATE14.items():
        out[k] = math.radians(float(np.trapezoid(r * (1 - SHARE14 * h), ts)) if t > 0 else 0.0)
    out["ground"] = math.radians(float(np.trapezoid(GROUND_RATE14 * h, ts)) if t > 0 else 0.0)
    return out


def _arc_arrow(rho, a0, a1, colour, width, alpha, name, glow=0.7, head_scale=1.0):
    import cutaway as CW
    n = max(3, int(abs(a1 - a0) / 2))
    pts = [CW.floor_to_screen(C14, rs14(), rho, a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    return L(pts, colour, width, alpha, glow=glow, head=(26 + 0.5 * width) * head_scale, name=name)


def arrows14(spec, t) -> dict:
    """Drawn length (degrees on the floor) of each arrow. The three layers start at 2 x ARROW_SPAN and each gives
    GIVE_DEG of it; the ground's arrow is the sum of what they gave (conservation drawn as length)."""
    give = GIVE_DEG * _hand(spec, t)
    return {"give": give, "layer": 2 * ARROW_SPAN - give, "ground": 3 * give}


def scene_14(spec, t):
    import cutaway as CW
    c = cues(spec)
    RS = rs14()
    pr = [tag(spec)]
    # V19: `not final` is copy of the stop (plan row 14), set as the first line of one statement with `spin cannot vanish`
    # and the conclusion, all in the label role and the same ink: not the grey capitals of a title (which read as a draft stamp)
    y1 = tag_box(spec)[3] + TAG_CLEAR + 8 + CAP["label"]
    pr.append(T(spec, "final", "label", (TAG_XY[0], y1), K.INK, fade(t, c["not_final"]), hud=True))
    pr.append(T(spec, "spin", "label", (TAG_XY[0], y1 + 84), K.INK, fade(t, c["spin_label"]), hud=True))
    pr.append(T(spec, "schematic", "credit", (SAFE[2], SAFE[3] - 22), K.INK2, 1.0, align="right", hud=True))
    t_hand = c["ground_arrow_start"]
    ar = arrows14(spec, t)
    give = ar["give"]
    a_c = fade(t, c["ground_arrow_label"])                   # the conclusion lands: all four arrows light together (V20)
    # the hand-off runs along the layer boundaries (V15, V23): a glow runs east along the air-sea, sea-ground and
    # core-ground interfaces (drag at the boundary), three passes each, staggered. v5 (V33): a thin, pale line of light riding on
    # the interface (4.5 px, not the sky blue of the arrows), drawn BEFORE the arrows so their heads stay above it
    for k, (key, rho_b) in enumerate((("air", 1.0), ("sea", CW.ROCK), ("core", CW.CORE))):
        for j in range(3):
            s0 = t_hand + 0.14 * k + 0.5 * j
            life = 1.5
            if s0 <= t <= s0 + life:
                q = ease((t - s0) / life)
                head = EDGE_DEG + (-EDGE_DEG * 2) * q
                tail = max(EDGE_DEG, head - 34.0)
                n = 12
                pts = [CW.floor_to_screen(C14, RS, rho_b, tail + (head - tail) * m / n) for m in range(n + 1)]
                pr.append(L(pts, HAND_GLOW14, 4.5, 0.8 * math.sin(math.pi * (t - s0) / life) ** 0.7, glow=0.4, name="packet-" + key))
    rows = [("air", "arrow_air", 770), ("sea", "arrow_sea", 700), ("core", "arrow_core", 540)]
    for key, act, base in rows:
        a = fade(t, c[act] - LEAD, 0.35)                 # v6 (V44): the label and its leader are full by the end of their word (core: 0.2 s long)
        grow = ease((t - c[act]) / 0.6)
        rho = CW.LAYER_MID[key]
        if a > 0:
            a0 = -ARROW_SPAN + give                      # the tail is the part that has been given to the ground
            a1 = a0 + (ARROW_SPAN - a0) * grow if give == 0 else ARROW_SPAN
            if a1 - a0 > 1:
                wd = 6.0 + 3.0 * (a1 - a0) / (2 * ARROW_SPAN)
                # v6 (V45): the conclusion lights the arrows by brightening the stroke itself (its colour moves toward white,
                # the glow hardly changes), so they do not widen into soft bands
                pr.append(_arc_arrow(rho, a0, a1, mix_hex(K.SKY, "#EAF6FF", 0.7 * a_c), wd, a, "arrow-" + key,
                                     glow=0.45 + 0.1 * a_c))
        end = CW.floor_to_screen(C14, RS, rho, EDGE_DEG)          # leader: from the label, outside the globe, to the cut end
        pr.append(T(spec, key, "note", (LX14, base), K.INK, a, align="right"))
        if a > 0:
            pr.append(L([(LX14 + 14, base - CAP["note"] / 2), end], "#0A0F18", 5.0, 0.55 * a, name="leader-halo-" + key, caps=False))
            pr.append(L([(LX14 + 14, base - CAP["note"] / 2), end], K.INK2, 2.5, 0.9 * a, name="leader-" + key))
    # the ground row. v6 (V38, root's decision): the label reads `ground: stopped` until `hand`; from `hand` the word `stopped`
    # with its colon fades out over STOPPED_FADE and the name `ground` stays where it is to the last frame; its leader to the
    # ground's band stays too (and moves in to the name once `stopped` is gone). The ground's own east arrow starts to grow
    # only after `stopped` has faded (arrows14), so `stopped` is never on screen while that arrow has length.
    gy = 625
    gend = CW.floor_to_screen(C14, RS, CW.LAYER_MID["ground"], EDGE_DEG)
    full = spec["strings"]["ground"]
    cut = full.index(":")
    name_s, tail_s = full[:cut], full[cut:]
    x_name = LX14 - _advance(full, "note")                  # the name keeps the place it has inside the whole string
    a_tail = 1.0 - fade(t, t_hand, STOPPED_FADE)
    pr.append(T(spec, "ground", "note", (x_name, gy), K.INK2, 1.0, shown=name_s))
    pr.append(T(spec, "ground", "note", (x_name + _advance(name_s, "note"), gy), K.INK2, a_tail, shown=tail_s))
    # v7 (V47): the leader's start reels in with the fade (same 0.3 s), so it is attached to the name or to the end of the visible
    # word on every frame; before, it hung unattached for 0.5 s and then slid 286 px to the name. (It glides over the word while that
    # word fades out: the one pair the line-through-label check exempts, and a defect listed in the README.)
    # fix pass 1 (V60, root's ruling): the leader no longer slides across the fading word. It cross-fades: the old leader (from the
    # end of `stopped`) fades out with the word, at the word's own level, and the new leader (from the name's edge) fades in only
    # once the word is gone, so no line is ever drawn over a visible letter. Neither moves.
    x_old, x_new = LX14 + 14, x_name + _advance(name_s, "note") + 14
    a_new = fade(t, t_hand + STOPPED_FADE, LEADER_IN14) if t_hand > 0 else 0.0
    for xl, al, part_ in ((x_old, a_tail, "old"), (x_new, a_new, "new")):
        if al > 0.003:
            pr.append(L([(xl, gy - CAP["note"] / 2), gend], "#0A0F18", 5.0, 0.55 * al, name="leader-halo-ground", caps=False, part=part_))
            pr.append(L([(xl, gy - CAP["note"] / 2), gend], K.INK2, 2.5, 0.9 * al, name="leader-ground", part=part_))
    span = ar["ground"]
    if span > 0.5:
        # v6 (V40): the arrow and its head come in together with the shaft (no head at full size on the first frame)
        # (the head grows with the shaft: its size follows the arrow's length in px, so the head is never longer than the shaft)
        gx0 = CW.floor_to_screen(C14, RS, CW.LAYER_MID["ground"], -span / 2)
        gx1 = CW.floor_to_screen(C14, RS, CW.LAYER_MID["ground"], span / 2)
        hs = ease(min(1.0, math.hypot(gx1[0] - gx0[0], gx1[1] - gx0[1]) / 73.0))
        pr.append(_arc_arrow(CW.LAYER_MID["ground"], -span / 2, span / 2, mix_hex(K.SKY, "#EAF6FF", 0.7 * a_c),
                             4.5 + 2.5 * span / (3 * GIVE_DEG), min(1.0, hs * 3.0), "arrow-ground", glow=0.45 + 0.1 * a_c, head_scale=hs))
    # the conclusion: the third line of the statement (what is conserved is the total carried by all four arrows)
    pr.append(T(spec, "conserved", "label", (TAG_XY[0], y1 + 168), K.TAKEAWAY, a_c, hud=True))
    state = {"flow": flow14(spec, t), "band": ease((t - t_hand - 0.4) / 1.0), "give": give, "span": span,
             "arrows": ar}
    return pr, state


def picture_14(spec, st, i, n, params, prev=None):
    import cutaway as CW
    pic = G.view("G-space", params, i, n)
    cp = dict(params["cutaway"])
    img, (x0, y0) = CW.render(C14, rs14(), cp, st["flow"], glow_band=st["band"])
    cp_ = np.zeros((H, W, 4), np.float32)
    hh, ww = img.shape[:2]
    ya, xa = max(0, y0), max(0, x0)
    yb, xb = min(H, y0 + hh), min(W, x0 + ww)
    sub = img[ya - y0:yb - y0, xa - x0:xb - x0]
    a = sub[..., 3:4]
    pic[ya:yb, xa:xb] = pic[ya:yb, xa:xb] * (1 - a) + sub[..., :3] * a
    return pic


# ================================================================== registry

def scene(spec, t):
    n = int(spec["shot"])
    if n not in (21, 11, 14):
        import rollout as RO                       # look roll-out: the other fifteen diagram shots
        return RO.SCENES[n](spec, t)
    return {21: scene_21, 11: scene_11, 14: scene_14}[n](spec, t)


def picture(spec, state, i, n, params, prev_state=None):
    s = int(spec["shot"])
    if s not in (21, 11, 14):
        import rollout as RO
        return RO.PICTURES[s](spec, state, i, n, params, prev_state)
    if s == 21:
        return picture_21(spec, state, i, n, params, prev=prev_state if i else None)
    if s == 11:
        return picture_11(spec, state, i, n, params)
    return picture_14(spec, state, i, n, params, prev_state)






# ================================================================== camera, framing, rendering

def camera(spec, params, t):
    """The spec's camera, its centre clamped so the view never leaves the picture (the pictures have no margin, so a
    look off centre at scale 1 would show an empty edge)."""
    keys = F.camera_keys(spec)
    s, cx, cy = F.camera_at(keys, t, float(spec["duration"]), float(params["camera_base_push"]))
    hx, hy = W / (2 * s), H / (2 * s)
    return s, min(max(cx, hx), W - hx), min(max(cy, hy), H - hy)


def runs_outside(pts, c, r):
    """Contiguous runs of points farther than r from c (so a line hidden by a disc is not joined across it)."""
    out, cur = [], []
    for p in pts:
        if math.hypot(p[0] - c[0], p[1] - c[1]) > r:
            cur.append(p)
        elif cur:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return [o for o in out if len(o) >= 2]


def to_screen(box, cam):
    s, cx, cy = cam
    x0, y0, x1, y1 = box
    return ((x0 - cx) * s + W / 2, (y0 - cy) * s + H / 2, (x1 - cx) * s + W / 2, (y1 - cy) * s + H / 2)


def framing_problems(spec, t, params=None) -> list:
    """Look spec 11.5 / review section 5 point 4: every visible mark and label at least TAG_CLEAR px outside the tag
    box, inside 90 per cent title-safe (which keeps the caption zone below y 929 clear); stacked text lines at least
    0.25 em apart. Picture elements (Earth, Sun, cut-away, stars) are not marks and may bleed."""
    params = params or G.load_params()
    cam = camera(spec, params, t)
    prims, _ = scene(spec, t)
    tb = tag_box(spec)
    out = []
    boxes = []
    for p in prims:
        if p["alpha"] < 0.02 or (p["k"] == "text" and p["key"] == "case_tag") or p.get("picture"):
            continue
        b = prim_box(p) if p.get("hud") else to_screen(prim_box(p), cam)
        name = p.get("key") or p.get("name") or p["k"]
        if b[0] < SAFE[0] - 0.5 or b[1] < SAFE[1] - 0.5 or b[2] > SAFE[2] + 0.5 or b[3] > SAFE[3] + 0.5:
            out.append(f"t={t:.2f} {name} outside title-safe {tuple(round(v) for v in b)}")
        if b[0] < tb[2] + TAG_CLEAR and b[2] > tb[0] - TAG_CLEAR and b[1] < tb[3] + TAG_CLEAR and b[3] > tb[1] - TAG_CLEAR:
            out.append(f"t={t:.2f} {name} within {TAG_CLEAR} px of the tag")
        if p["k"] == "text":
            boxes.append((b, p))
    for k, (b, p) in enumerate(boxes):
        for b2, p2 in boxes[k + 1:]:
            if p.get("replaces") == p2.get("key") or p2.get("replaces") == p.get("key"):
                continue                                   # one label turning into the next in the same place
            ox = min(b[2], b2[2]) - max(b[0], b2[0])
            if ox <= 0:
                continue
            em = max(CAP[text_runs(p)[0][1]], CAP[text_runs(p2)[0][1]]) / 0.727
            gap = max(b2[1] - b[3], b[1] - b2[3])
            if gap < LEADING_MIN_EM * em:
                out.append(f"t={t:.2f} {p['key']} and {p2['key']} stacked {gap:.0f} px apart (< 0.25 em)")
    return out


def _seg_dist(p, q, r, s_):
    """Distance between segments pq and rs."""
    def inter(a, b, c, d):
        def o(u_, v_, w_):
            return (v_[0] - u_[0]) * (w_[1] - u_[1]) - (v_[1] - u_[1]) * (w_[0] - u_[0])
        return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0
    if inter(p, q, r, s_):
        return 0.0
    def pt(a, b, c):
        dx, dy = c[0] - b[0], c[1] - b[1]
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 < 1e-12 else max(0.0, min(1.0, ((a[0] - b[0]) * dx + (a[1] - b[1]) * dy) / l2))
        return math.hypot(a[0] - b[0] - t * dx, a[1] - b[1] - t * dy)
    return min(pt(p, r, s_), pt(q, r, s_), pt(r, p, q), pt(s_, p, q))


def seg_box_gap(a, b, box) -> float:
    """Distance from segment ab to the rectangle box (x0, y0, x1, y1); 0 when they touch or cross."""
    x0, y0, x1, y1 = box
    if min(a[0], b[0]) > x1 or max(a[0], b[0]) < x0 or min(a[1], b[1]) > y1 or max(a[1], b[1]) < y0:
        pass
    else:
        for q in (a, b):
            if x0 <= q[0] <= x1 and y0 <= q[1] <= y1:
                return 0.0
    cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return min(_seg_dist(a, b, cs[k], cs[(k + 1) % 4]) for k in range(4))


def line_label_gaps(spec, t, params=None) -> list:
    """Review fix 5 / V31: every (gap px, label key, line name) between a visible text box and the drawn pieces of a visible
    line (dashes and clipped runs as drawn, half the stroke width counted as part of the line), in output pixels after the
    camera. A gap of 0 or less is a line striking a label (look spec 7). The leader of a label ends beside it by design
    and is not a strike: its own gap is reported like any other."""
    params = params or G.load_params()
    cam = camera(spec, params, t)
    prims, _ = scene(spec, t)
    texts = [(prim_box(p) if p.get("hud") else to_screen(prim_box(p), cam), p) for p in prims
             if p["k"] == "text" and p["alpha"] > 0.02 and p["key"] != "case_tag"]
    out = []
    for p in prims:
        if p["k"] != "line" or p["alpha"] <= 0.02:
            continue
        hw = p["width"] * cam[0] / 2
        for seg in visible_segments(p):
            for a, b in zip(seg, seg[1:]):
                a_s = to_screen((a[0], a[1], a[0], a[1]), cam)[:2]
                b_s = to_screen((b[0], b[1], b[0], b[1]), cam)[:2]
                for box, tp in texts:
                    out.append((seg_box_gap(a_s, b_s, box) - hw, tp["key"], p.get("name", "line")))
    return out


def strings_shown(spec, t) -> set:
    prims, _ = scene(spec, t)
    return {p["text"] for p in prims if p["k"] == "text" and p["alpha"] > 0.02}


AMBER_MASK_PAD = 48.0      # fix pass 1 (V54): px around an amber mark that its bloom (blur up to 16 px) can reach
AMBER_KNEE, AMBER_CEIL = 0.85, 0.935   # the roll-off starts at the knee and never reaches the ceiling (grain and vignette stay below 255)


def amber_rolloff(out: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Hue-preserving roll-off of amber marks (V54). The additive glow and bloom pushed the red channel of an amber stroke past
    1.0 and the clip then turned the stroke lemon yellow (cores near (255, 250, 90) beside amber text at (242, 175, 62)). Inside the
    amber mask only, and only for warm saturated pixels (blue under half of red, green under 0.9 of red), a pixel whose brightest
    channel m passes the knee is scaled as a whole, R, G and B by the same factor, to K + (C - K)(1 - exp(-(m - K)/(C - K))):
    the ratio of the channels (the hue) is kept and no channel reaches the ceiling. Every pixel outside the mask, and every
    cool or neutral pixel inside it, is returned unchanged, bit for bit."""
    m = out.max(axis=2, keepdims=True)
    r = np.maximum(out[..., :1], 1e-6)
    warm = (out[..., 2:3] < 0.5 * r) & (out[..., 1:2] < 0.9 * r)
    sel = (mask > 0.5) & warm & (m > AMBER_KNEE)
    if not sel.any():
        return out
    K_, C_ = AMBER_KNEE, AMBER_CEIL
    m2 = K_ + (C_ - K_) * (1.0 - np.exp(-(np.maximum(m, K_) - K_) / (C_ - K_)))
    return np.where(sel, out * (m2 / np.maximum(m, 1e-6)), out)


def render_frame(spec, params, i, n, vig, prev_state=None):
    t = i / FPS
    prims, state = scene(spec, t)
    cam = camera(spec, params, t)
    pic = picture(spec, state, i, n, params, prev_state)
    lay = Layer()
    for p in prims:
        if p["k"] == "text" and p["key"] == "case_tag":
            p = dict(p, plate=tag_box(spec))
        lay.draw(p)
    obj, glow, hud = lay.arrays(params)
    pic_w = F.warp(pic, cam)
    obj_w = F.warp(obj, cam)
    out = F.finish_frame(params, pic_w, obj_w) + F.warp(glow, cam)
    out = amber_rolloff(out, F.warp(lay.amber_mask(), cam))
    if int(spec["shot"]) == 21:
        out = out + sun_spill(cam)
    elif int(spec["shot"]) not in (11, 14):
        import rollout as RO
        out = RO.post_marks(spec, state, out, cam)
    out = out * (1 - hud[..., 3:4]) + hud[..., :3]
    return F.post(params, out, i, vig), state


def inputs(spec, params) -> list:
    """(path, sha256 wanted) of every file a shot's picture reads."""
    ip = params["insets"]["earth_v2"]
    lst = [(ip["map"], ip["map_sha256"]), (ip["clouds"], ip["clouds_sha256"]), (ip["night"], ip["night_sha256"])]
    if int(spec["shot"]) not in (21, 11, 14):
        return lst
    if int(spec["shot"]) in (14, 20, 39):
        cp = params["cutaway"]
        lst.append((cp["water_mask"], cp["water_mask_sha256"]))
    return lst


def check(spec, params) -> list:
    errs = []
    for path, want in inputs(spec, params):
        if not Path(path).exists():
            errs.append(f"input missing: {path}")
        elif G.sha256(path) != want:
            errs.append(f"input sha256 differs: {path}")
    for i in range(int(spec["frames"])):
        errs += framing_problems(spec, i / FPS, params)
    return errs


def run(n: int, out_dir: Path, stills=None):
    import spec as S
    spec = S.load_valid(n)
    params = G.load_params()
    errs = check(spec, params)
    if errs:
        raise F.FinishError("; ".join(errs[:8]))
    nf = int(spec["frames"])
    vig = F.vignette_mask(float(params["vignette"]["strength"]))
    enc = params["encode"]
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"shot-{n:02d}-finished.mp4"
    ff = None
    if stills is None:
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
                               str(FPS), "-i", "-", "-frames:v", str(nf), "-c:v", enc["codec"], "-preset", enc["preset"],
                               "-crf", str(enc["crf"]), *F.ENC_TAGS, "-pix_fmt", enc["pix_fmt"], "-r", str(FPS), "-movflags",
                               "+faststart", str(path)], stdin=subprocess.PIPE)
    want = sorted(stills or range(nf))
    written = []
    for i in want:
        prev = scene(spec, max(0, i - SHUTTER) / FPS)[1] if i else None
        frame, _ = render_frame(spec, params, i, nf, vig, prev)
        if ff:
            ff.stdin.write(frame.tobytes())
        else:
            p = out_dir / f"shot-{n:02d}-v2-f{i:04d}.png"
            Image.fromarray(frame).save(p)
            written.append(p)
    if ff:
        ff.stdin.close()
        if ff.wait() != 0:
            raise F.FinishError("ffmpeg failed")
        return path
    return written


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stills", type=int, nargs="+", metavar="FRAME")
    a = ap.parse_args(argv)
    if a.check:
        import spec as S
        errs = check(S.load_valid(a.shot), G.load_params())
        for e in errs:
            print("picture check:", e)
        print(f"shot {a.shot:02d}: picture check {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    print(run(a.shot, a.out, a.stills))
    return 0


if __name__ == "__main__":
    sys.exit(main())
