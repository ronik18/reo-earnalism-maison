#!/usr/bin/env python3
"""Plate-and-overlay compositor: the plan's "T1 Plate + ..." shots (a rendered Earth plate with labels, arrows, insets or a
small diagram over it), proof on shots 31, 29 and 18.

  composite.py N --check            spec, inputs and sha256, strings, framing on every frame; exits 1 on any problem
  composite.py N --stills 0 40      finished PNG frames into the scratch folder
  composite.py N                    -> $COMPOSITE_OUT/shot-NN.mp4 (exact timing-v4 frame count, 1920x1080, 24 fps, H.264
                                       yuv420p) and shot-NN.manifest.json (inputs with sha256, spec, code revision, frames,
                                       wall seconds)

One frame is: the plate, moved (push, drift, pull) by resampling the largest plate available through a continuous
sub-pixel crop box with a Lanczos filter -> the overlay layer, drawn in output pixels with the vector lane's own kit
(`vector/pictures.py` Layer, type roles, tag; `vector/finish.py` shadow and bloom; `vector/tokens.py` colours) -> the
finish, restricted so that it never changes the plate: shadow and bloom come only from overlay marks, grain is applied only
where overlay ink is, and no vignette or grade touches the plate. Outside overlay pixels and their glow and shadow the
finished frame equals the moved plate (tests/test_composite.py and measure.py check it within 2 levels per channel).

Positions in a shot spec never depend on the plate's pixel size: margin elements are in output-frame fractions ("frame":
[x / 1920, baseline y / 1080]); a place on the globe is a latitude and longitude ("geo": [lat, lon]) or a limb position
angle ("limb": degrees clockwise from screen up), taken through the plate's camera in its Earth lane shot file (geo.py), then
through the move. The move is in plate-normalised units (centre u, v as fractions of the plate, zoom relative to the plate
fitted to the frame). Cue times come from timing-v4 through the vector lane's `retime.retime`, applied when the spec loads.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
VECTOR = HERE.parent / "vector"
sys.path.insert(0, str(VECTOR))
sys.path.insert(0, str(HERE))
import finish as F            # noqa: E402  (vector lane, read only)
import grounds as G           # noqa: E402
import pictures as P          # noqa: E402
import retime as RT           # noqa: E402
import tokens as K            # noqa: E402
import geo                    # noqa: E402
import rules as RU            # noqa: E402
import credits as CR          # noqa: E402

W, H, FPS = 1920, 1080, 24
SHOTS = HERE / "shots"
SCRATCH = Path("/tmp/claude-0/s/225564268549/scratchpad")
PLATE_ROOT = Path(os.environ.get("COMPOSITE_PLATES", str(SCRATCH / "render")))
OUT = Path(os.environ.get("COMPOSITE_OUT", str(SCRATCH / "composite")))
TIMING = RT.TIMING

LEAD = RU.LEAD         # a label starts to fade in this long before its cue ...
RUN = RU.RUN           # ... and takes this long, so it is full 0.25 s after the cue (brief; vector lane LEAD)
CAPTION_TOP = RU.CAPTION_TOP   # look spec 2: rows 929 to 1079 are the viewer caption zone
SAFE = P.SAFE
MAX_STATIC_S = 5.6     # plan table 2: longest gap between counted changes
NATIVE_LIMIT = 1.0     # never above 1.0 native scale on a plate of 3840 px or more
FINAL_PLATE_W = 3840
COLOURS = {"INK": K.INK, "INK2": K.INK2, "SKY": K.SKY, "DATA": K.DATA, "AMBER": K.TAKEAWAY, "STOPPED": K.STOPPED,
           "SUN": K.SUN, "LINE": K.LINE, "PANEL": K.PANEL}
SPEC_KEYS = {"shot", "template", "case_tag", "plan_row", "plan_text", "strings", "duration", "cues", "plates", "elements",
             "notes", "questions", "ref", "status", "hold_reasons", "waits_for"}


class CompositeError(RuntimeError):
    pass


# ------------------------------------------------------------------ spec

def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_raw(n: int) -> dict:
    return json.loads((SHOTS / f"shot-{n:02d}.json").read_text(encoding="utf-8"))


def load(n: int, timing_path: Path = TIMING) -> dict:
    """The shot spec re-timed to the measured narration in memory (the file keeps the plan's 150-wpm offsets)."""
    raw = load_raw(n)
    problems = validate(raw)
    if problems:
        raise CompositeError(f"shot {n}: " + "; ".join(problems))
    timing = RT.load_timing(timing_path)
    # the compositor's own reading tail (entrance + 1.5 s), not the diagram kit's 2.2 s: rules.retime_spec
    return RU.retime_spec(raw, timing, sha256(timing_path), Path(timing_path).name)


def validate(spec: dict) -> list:
    out = []
    extra = set(spec) - SPEC_KEYS
    if extra:
        out.append(f"unknown keys {sorted(extra)}")
    if spec.get("case_tag") not in K.CASE_TAGS:
        out.append(f"case tag {spec.get('case_tag')!r} is not one of the four")
    allowed = set(spec.get("plan_text", []))
    for k, s in spec.get("strings", {}).items():
        if s not in allowed:
            out.append(f"string {k!r} = {s!r} is not in plan_text")
    actions = {c["action"] for c in spec.get("cues", [])}
    for e in spec.get("elements", []):
        for ck in ("cue", "out", "until"):
            if e.get(ck) and e[ck] not in actions:
                out.append(f"element {e.get('id') or e.get('key')}: cue {e[ck]!r} is not a cue of the spec")
        if e.get("dim") and (e["dim"].get("cue") not in actions or not 0.0 <= float(e["dim"].get("alpha", -1)) < 1.0):
            out.append(f"element {e.get('id') or e.get('key')}: dim needs a cue of the spec and an alpha in [0, 1)")
        if e.get("key") and e["key"] not in spec.get("strings", {}):
            out.append(f"element {e.get('id')}: key {e['key']!r} has no string")
        if e.get("lines"):
            joined = " ".join(e["lines"])
            if joined != spec["strings"].get(e["key"]):
                out.append(f"element {e['key']}: lines {e['lines']!r} do not join to the plan string")
        for pc in e.get("pieces", []):
            if pc.get("cue") and pc["cue"] not in actions:
                out.append(f"panel piece {pc['text']!r}: cue {pc['cue']!r} is not a cue of the spec")
        if e.get("type") == "panel":
            joined = "".join(pc["text"] for pc in e["pieces"])
            if joined.replace("\n", " ") != spec["strings"][e["key"]]:
                out.append(f"panel {e['key']}: pieces join to {joined!r}, not the plan string")
    for p in spec.get("plates", []):
        if p.get("from") and p["from"] not in actions:
            out.append(f"plate {p['id']}: cut cue {p['from']!r} is not a cue")
        for k in p["move"]["keys"]:
            if set(k) - {"t", "zoom", "centre"}:
                out.append(f"plate {p['id']}: move key has unknown fields (positions are plate-normalised only)")
            c = k.get("centre", [0.5, 0.5])
            if not all(-0.5 <= x <= 1.5 for x in c):
                out.append(f"plate {p['id']}: move centre {c} is not plate-normalised")
    return out


def cue_time(spec: dict, action) -> float | None:
    if action is None:
        return None
    for c in spec["cues"]:
        if c["action"] == action:
            return float(c["t"])
    raise CompositeError(f"no cue {action!r}")


def key_time(spec, k) -> float:
    """A time key: seconds, "end", a cue action, or "action+seconds" (an offset after a measured cue)."""
    if isinstance(k, (int, float)):
        return float(k)
    if k == "end":
        return float(spec["duration"])
    if "+" in k:
        a, off = k.split("+", 1)
        return cue_time(spec, a) + float(off)
    return cue_time(spec, k)


def appear(spec, action, t) -> float:
    tc = cue_time(spec, action)
    if tc is None:
        return 1.0
    return P.ease((t - (tc - LEAD)) / RUN)


def visible_alpha(spec, e, t) -> float:
    """Fade in on its cue; leave on its `out` cue; or dim to a lower alpha on `dim: {"cue", "alpha"}` (an earlier statement
    that stays on screen but steps back while the next one is read; amendment 6 reading 10)."""
    a = appear(spec, e.get("cue"), t)
    if e.get("out"):
        a *= 1.0 - appear(spec, e["out"], t)
    if e.get("dim"):
        a *= 1.0 - (1.0 - float(e["dim"]["alpha"])) * appear(spec, e["dim"]["cue"], t)
    return a


# ------------------------------------------------------------------ plates and the move

def plate_path(p: dict) -> Path:
    src = Path(p["source"])
    return src if src.is_absolute() else PLATE_ROOT / src


def plate_frame_path(p: dict, i: int) -> Path:
    """A still (one file) or a numbered sequence: "sequence": {"pattern": "dir/mv-03_%04d.png", "first": 102}."""
    if "sequence" in p:
        sq = p["sequence"]
        pat = Path(sq["pattern"])
        pat = pat if pat.is_absolute() else PLATE_ROOT / pat
        return Path(str(pat) % (int(sq["first"]) + i))
    return plate_path(p)


@lru_cache(maxsize=4)
def _plate_arrays(path: str):
    """Float32 planes of a plate, padded with its own border colour (only allowed when the border is space: every border
    pixel within 2 levels of black), so a pull or drift past the plate's edge shows the plate's own empty space."""
    im = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0
    border = np.concatenate([im[0], im[-1], im[:, 0], im[:, -1]])
    black = float(border.max()) <= 2.0 / 255.0
    ph, pw = im.shape[:2]
    pad = int(round(0.25 * pw)) if black else 0
    if pad:
        im = np.pad(im, ((pad, pad), (pad, pad), (0, 0)))
    planes = [Image.fromarray(np.ascontiguousarray(im[..., c]), "F") for c in range(3)]
    return planes, pw, ph, pad, black


def plate_info(p: dict, i: int = 0) -> dict:
    _, pw, ph, pad, black = _plate_arrays(str(plate_frame_path(p, i)))
    return {"w": pw, "h": ph, "pad": pad, "black_border": black}


def move_at(p: dict, spec: dict, t: float):
    """(zoom, cu, cv) of the plate's move at shot time t. Keys: t in seconds of the shot or "end" or a cue action name;
    zoom relative to the plate fitted to the frame; centre plate-normalised. Between keys the move is linear in time
    (constant speed) unless the plate says "ease": "ends" (eased in and out) for the key pairs the plan names."""
    dur = float(spec["duration"])
    keys = []
    for k in p["move"]["keys"]:
        tt = key_time(spec, k["t"])
        keys.append((tt, float(k.get("zoom", 1.0)), *map(float, k.get("centre", [0.5, 0.5]))))
    keys.sort()
    ease = p["move"].get("ease", "none")
    if t <= keys[0][0]:
        return keys[0][1:]
    if t >= keys[-1][0]:
        return keys[-1][1:]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            s = (t - a[0]) / max(b[0] - a[0], 1e-9)
            if ease == "ends":
                s = s * s * (3 - 2 * s)
            # zoom interpolated geometrically, so a push has a constant rate of scale change
            z = a[1] * (b[1] / a[1]) ** s
            return z, a[2] + (b[2] - a[2]) * s, a[3] + (b[3] - a[3]) * s
    return keys[-1][1:]


class View:
    """The crop box of the plate at one frame, and the mapping from plate-normalised (u, v) to output pixels."""

    def __init__(self, pw, ph, zoom, cu, cv):
        self.pw, self.ph, self.zoom, self.cu, self.cv = pw, ph, zoom, cu, cv
        fit = W / pw                                    # plate fitted to the frame (16:9 to 16:9)
        self.scale = fit * zoom                         # output px per plate px; > 1 means the plate is upsampled
        self.bw, self.bh = W / self.scale, H / self.scale
        self.x0 = cu * pw - self.bw / 2
        self.y0 = cv * ph - self.bh / 2

    def to_out(self, u, v):
        return (u * self.pw - self.x0) * self.scale, (v * self.ph - self.y0) * self.scale

    def to_plate(self, x, y):
        return (x / self.scale + self.x0) / self.pw, (y / self.scale + self.y0) / self.ph


def plate_view(p: dict, spec: dict, t: float, i: int):
    """(moved plate as float32 H x W x 3, View). Lanczos with a fractional box: continuous, sub-pixel, filtered."""
    planes, pw, ph, pad, black = _plate_arrays(str(plate_frame_path(p, i)))
    if abs(pw / ph - W / H) > 1e-3:
        raise CompositeError(f"plate {p['id']} is {pw}x{ph}, not 16:9")
    zoom, cu, cv = move_at(p, spec, t)
    v = View(pw, ph, zoom, cu, cv)
    if pw >= FINAL_PLATE_W and v.scale > NATIVE_LIMIT + 1e-9:
        raise CompositeError(f"plate {p['id']}: scale {v.scale:.3f} is above native on a {pw} px plate")
    box = (v.x0 + pad, v.y0 + pad, v.x0 + pad + v.bw, v.y0 + pad + v.bh)
    lim_w, lim_h = pw + 2 * pad, ph + 2 * pad
    if box[0] < -1e-6 or box[1] < -1e-6 or box[2] > lim_w + 1e-6 or box[3] > lim_h + 1e-6:
        raise CompositeError(f"plate {p['id']}: the move leaves the plate (box {tuple(round(b, 1) for b in box)}, "
                             f"padding {'allowed' if black else 'refused: the plate border is not empty space'})")
    out = np.stack([np.asarray(pl.resize((W, H), Image.LANCZOS, box=box), dtype=np.float32) for pl in planes], axis=2)
    return np.clip(out, 0.0, 1.0), v


def active_plate(spec: dict, t: float):
    """The plate on screen at t: the last plate whose cut cue ("from") has been reached, on whole frames."""
    cur = 0
    for k, p in enumerate(spec["plates"]):
        if p.get("from") is None:
            continue
        cf = int(round(cue_time(spec, p["from"]) * FPS))
        if int(round(t * FPS)) >= cf:
            cur = k
    return cur


def cameras(spec: dict) -> list:
    return [geo.PlateCamera.from_file(p["shot_file"]) for p in spec["plates"]]


# ------------------------------------------------------------------ overlay scene

def _xy(e_at, view, cam, band_px=0.0):
    """Output px of a position: {"frame": [fx, fy]} | {"geo": [lat, lon]} | {"limb": deg, "out": px, "band": f}. A limb position
    may name the atmosphere band instead of a distance: "band": 0.5 is half way across the band whose thickness (plate px,
    measured on the plate by `atmosphere_band`) the caller passes as band_px, at the view's scale."""
    if "frame" in e_at:
        return e_at["frame"][0] * W, e_at["frame"][1] * H
    if "geo" in e_at:
        u, v_, vis = cam.geo(*e_at["geo"])
        if not vis:
            raise CompositeError(f"place {e_at['geo']} is on the far side of the plate")
        return view.to_out(u, v_)
    if "limb" in e_at:
        u, v_ = cam.limb(float(e_at["limb"]))
        x, y = view.to_out(u, v_)
        cu, cv = view.to_out(*cam.centre())
        d = math.hypot(x - cu, y - cv)
        k = float(e_at.get("out", 0.0))
        if "band" in e_at:
            k += float(e_at["band"]) * band_px * view.scale
        return x + (x - cu) / d * k, y + (y - cv) / d * k
    raise CompositeError(f"unknown position basis {e_at}")


@lru_cache(maxsize=8)
def _plate_rgb(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0


def atmosphere_band(rgb: np.ndarray, cam, angle_deg: float, reach: float = 40.0, step: float = 0.25, frac: float = 0.10) -> float:
    """Thickness, in plate pixels, of the lit atmosphere band outside the limb at a position angle: from the geometric limb
    outward to where the luminance, after its peak at the rim, falls below `frac` of that peak. Measured on the plate itself
    (bilinear samples along the radial ray), so a thicker band on a larger render is found, not assumed."""
    h, w = rgb.shape[:2]
    cu, cv = cam.centre()
    lu, lv = cam.limb(angle_deg)
    x0, y0 = lu * w, lv * h
    d = np.array([x0 - cu * w, y0 - cv * h])
    d /= np.linalg.norm(d)
    s = np.arange(-3.0, reach, step)
    xs, ys = x0 + d[0] * s, y0 + d[1] * s
    xi, yi = np.clip(np.floor(xs).astype(int), 0, w - 2), np.clip(np.floor(ys).astype(int), 0, h - 2)
    fx, fy = (xs - xi)[:, None], (ys - yi)[:, None]
    px = (rgb[yi, xi] * (1 - fx) * (1 - fy) + rgb[yi, xi + 1] * fx * (1 - fy) + rgb[yi + 1, xi] * (1 - fx) * fy
          + rgb[yi + 1, xi + 1] * fx * fy)
    lum = px @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    near = (s >= -1.0) & (s <= 8.0)
    k_pk = int(np.argmax(np.where(near, lum, -1.0)))
    peak = float(lum[k_pk])
    below = np.where((s > s[k_pk]) & (lum < frac * peak))[0]
    return float(s[below[0]]) if len(below) else float(reach)


def plate_band(spec: dict, p: dict, cam, angle_deg: float, i: int = 0) -> float:
    return atmosphere_band(_plate_rgb(str(plate_frame_path(p, i))), cam, float(angle_deg))


def _text_prims(spec, e, alpha, view, cam):
    role = e.get("role", "label")
    col = COLOURS[e.get("colour", "INK")]
    x, y = _xy(e["at"], view, cam)
    lines = e.get("lines") or [spec["strings"][e["key"]]]
    lead = P.CAP[role] / 0.727 * float(e.get("leading", 1.25))
    out = []
    for k, s in enumerate(lines):
        out.append({"k": "text", "key": e["key"], "text": spec["strings"][e["key"]], "shown": s, "role": role,
                    "xy": (x, y + k * lead), "colour": col, "alpha": float(alpha), "align": e.get("align", "left"),
                    "line_of": len(lines), "panel": e.get("panel", False)})
    return out


def panel_lines(e) -> list:
    """The words of a panel as lines of (text, cue) parts, from its pieces ("\n" starts a new line)."""
    lines = [[]]
    for pc in e["pieces"]:
        for j, part in enumerate(pc["text"].split("\n")):
            if j:
                lines.append([])
            if part:
                lines[-1].append((part, pc.get("cue")))
    return lines


def panel_geometry(spec, e, t) -> dict:
    """A panel grows with its words: top-left fixed at e["at"]["frame"], width = the widest line of the words that have
    arrived (each counted by how far its fade has come, so the box and the words move together), height = the lines that have
    started. No box exists before its first word and none waits empty (29-M1; amendment 6 reading 3)."""
    role = e.get("role", "note")
    cap = P.CAP[role]
    lead = cap / 0.727 * 1.22
    pad_x = float(e.get("pad", 0.024)) * W
    pad_y = float(e.get("pad_y", 34))
    x0, y0 = e["at"]["frame"][0] * W, e["at"]["frame"][1] * H
    lines = panel_lines(e)
    widths, vis = [], []
    for ln in lines:
        w = 0.0
        last = None
        for part, cue in ln:
            a = appear(spec, cue, t)
            w += P._advance(part, role) * a
            if a > 0.003:
                last = (part, a)
        if last:
            w -= (P._advance(last[0], role) - P._advance(last[0].rstrip(), role)) * last[1]
        widths.append(w)
        vis.append(max((appear(spec, cue, t) for _, cue in ln), default=0.0))
    first = vis[0] if vis else 0.0
    n_vis = max(sum(vis), 1e-9)
    h = 2 * pad_y + cap + max(n_vis - 1.0, 0.0) * lead
    w = 2 * pad_x + max(widths)
    full_w = 2 * pad_x + max(sum(P._advance(part, role) for part, _ in ln) - (P._advance(ln[-1][0], role) - P._advance(ln[-1][0].rstrip(), role)) for ln in lines if ln)
    full_h = 2 * pad_y + cap + (len(lines) - 1) * lead
    return {"box": (x0, y0, x0 + w, y0 + h), "final": (x0, y0, x0 + full_w, y0 + full_h), "lines": lines, "lead": lead,
            "pad": (pad_x, pad_y), "first": first, "cap": cap}


def _panel_prims(spec, e, t, alpha):
    """Lower-third panel: a dark rounded plate that grows with its words, which arrive piece by piece on their cues."""
    g = panel_geometry(spec, e, t)
    role = e.get("role", "note")
    x0, y0, x1, y1 = g["box"]
    a0 = float(alpha) * g["first"]
    out = [{"k": "panel", "name": e["key"] + "-panel", "box": g["box"], "final_box": g["final"], "colour": K.PANEL,
            "alpha": a0 * float(e.get("opacity", 0.86)), "edge": K.LINE, "picture": False}]
    for li, ln in enumerate(g["lines"]):
        x = x0 + g["pad"][0]
        base = y0 + g["pad"][1] + g["cap"] + li * g["lead"]
        for part, cue in ln:
            a = alpha * appear(spec, cue, t)
            out.append({"k": "text", "key": e["key"], "text": spec["strings"][e["key"]], "shown": part,
                        "role": role, "xy": (x, base), "colour": COLOURS[e.get("colour", "INK")], "alpha": float(a),
                        "align": "left", "panel": True, "piece": True})
            x += P._advance(part, role)
    return out


def _dial_prims(spec, e, t, alpha):
    """A spin dial with no numbers: a quarter-to-three-quarter arc and a needle whose position follows the schedule."""
    cx, cy = e["at"]["frame"][0] * W, e["at"]["frame"][1] * H
    r = float(e["r"]) * H
    val = schedule(spec, e["value"], t)
    a0, a1 = 210.0, -30.0                          # degrees, counter-clockwise from +x: the arc runs over the top
    ang = a0 + (a1 - a0) * val
    out = [P.L(P.arc_pts((cx, cy), r, a0, a1), K.LINE, 5, alpha, 0.0, name=e["id"] + "-arc"),
           P.L(P.arc_pts((cx, cy), r, a0, a0 + (a1 - a0) * val), K.SKY, 7, alpha, 0.6, name=e["id"] + "-fill"),
           P.L([(cx, cy), (cx + 0.86 * r * math.cos(math.radians(ang)), cy - 0.86 * r * math.sin(math.radians(ang)))],
               K.INK, 6, alpha, 0.3, name=e["id"] + "-needle"),
           P.D((cx, cy), 7, K.INK, alpha, 0.0, name=e["id"] + "-hub")]
    return out


def schedule(spec, keys, t) -> float:
    """Piecewise value over cue times: [[cue or seconds, value], ...], eased between keys."""
    pts = []
    for k, v in keys:
        pts.append((key_time(spec, k), float(v)))
    pts.sort()
    if t <= pts[0][0]:
        return pts[0][1]
    for (ta, va), (tb, vb) in zip(pts, pts[1:]):
        if ta <= t <= tb:
            return va + (vb - va) * P.ease((t - ta) / max(tb - ta, 1e-6))
    return pts[-1][1]


def _section_prims(spec, e, t, alpha):
    """Shot 18's cross-section inset: a disc in the margin with the rock body and the sea layer drawn as exaggerated oblate
    outlines whose flattening follows the spec schedule (a drawing factor, never shown as a number), a dashed reference
    circle, and the bulges shaded once drawn."""
    cx, cy = e["at"]["frame"][0] * W, e["at"]["frame"][1] * H
    R = float(e["r"]) * H
    f = schedule(spec, e["flattening"], t)
    bulge_a = appear(spec, e.get("bulge_cue"), t)
    rock = float(e.get("rock", 0.80)) * R
    sea = float(e.get("sea", 0.90)) * R
    out = [{"k": "inset", "name": e["id"], "c": (cx, cy), "r": R, "alpha": float(alpha),
            "rock": rock, "sea": sea, "f": f, "bulge": float(bulge_a) * alpha, "picture": False}]
    return out


def leader_prims(spec, e, alpha, view, cam, band_px=0.0):
    """One leader: a single continuous stroke of one colour and width from the named feature to the label. A feature on the
    limb is reached at its atmosphere band (`"band": 0.5` is the middle of the band measured on the plate), so the stroke
    starts on the band it names and runs straight out; no tick, no gap, no second line."""
    a = _xy(e["from"], view, cam, band_px)
    b = _xy(e["to"], view, cam, band_px)
    return [P.L([a, b], COLOURS[e.get("colour", "INK")], float(e.get("width", 3)), alpha, 0.35, name=e["id"], caps=True)]


def scene(spec: dict, t: float, view: View, cam, plate=None, i: int = 0) -> list:
    prims = [P.tag(dict(spec, strings=spec["strings"]))]
    for e in spec["elements"]:
        if e.get("plate") is not None and e["plate"] != active_plate(spec, t):
            continue
        a = visible_alpha(spec, e, t)
        typ = e["type"]
        if typ == "text":
            prims += _text_prims(spec, e, a, view, cam)
        elif typ == "panel":
            prims += _panel_prims(spec, e, t, a)
        elif typ == "geo_marker":
            prims.append(P.D(_xy({"geo": e["geo"]}, view, cam), float(e.get("r", 6)), COLOURS[e.get("colour", "INK")], a,
                             0.4, name=e["id"]))
        elif typ == "leader":
            band = 0.0
            if "band" in e["from"] and plate is not None and a > 0.003:
                band = plate_band(spec, plate, cam, e["from"]["limb"], i)
            prims += leader_prims(spec, e, a, view, cam, band)
        elif typ == "dial":
            prims += _dial_prims(spec, e, t, a)
        elif typ == "section":
            prims += _section_prims(spec, e, t, a)
        else:
            raise CompositeError(f"unknown element type {typ}")
    return prims


# ------------------------------------------------------------------ drawing

def _ellipse_pts(c, rx, ry, n=180):
    return [(c[0] + rx * math.cos(2 * math.pi * k / n), c[1] - ry * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]


def draw_special(lay: P.Layer, p: dict):
    """Panels and the section inset, drawn as their own transparent tiles composited over the marks (the kit's Layer.draw
    rule: never replace pixels already drawn)."""
    from PIL import ImageDraw
    if p["alpha"] <= 0.003:
        return
    if p["k"] == "panel":
        x0, y0, x1, y1 = p["box"]
        tile = Image.new("RGBA", (2 * W, 2 * H), (0, 0, 0, 0))
        d = ImageDraw.Draw(tile, "RGBA")
        a = int(round(255 * min(p["alpha"], 1.0)))
        d.rounded_rectangle([2 * x0, 2 * y0, 2 * x1, 2 * y1], radius=28, fill=P.hexrgb(p["colour"]) + (a,),
                            outline=P.hexrgb(p["edge"]) + (int(a * 0.7),), width=4)
        lay.marks.alpha_composite(tile)
        return
    if p["k"] == "inset":
        tile, (x0, y0) = section_tile(p)
        lay.marks.alpha_composite(tile, dest=(2 * x0, 2 * y0))


SEC_PANEL = np.array(P.hexrgb(K.PANEL), np.float32) / 255
SEC_SEA = np.array(P.hexrgb("#2F79B8"), np.float32) / 255
SEC_SEA_BULGE = np.array(P.hexrgb("#7CC3F2"), np.float32) / 255
SEC_ROCK = np.array(P.hexrgb("#7A5E46"), np.float32) / 255
SEC_ROCK_BULGE = np.array(P.hexrgb("#B48D66"), np.float32) / 255
SEC_CORE = np.array(P.hexrgb("#4A3A2E"), np.float32) / 255
SEC_EDGE = np.array(P.hexrgb(K.LINE), np.float32) / 255


def section_tile(p):
    """The section inset as an RGBA tile at 2x (anti-aliased by area): a dark disc; the sea layer and the rock body as
    equal-volume oblate outlines (equatorial radius r(1 + f/3), polar r(1 - 2f/3): a drawing of the bulge, not to scale);
    once drawn, the bulges (oblate minus the sphere of the same volume) in a lighter tint; a small core; a top-to-bottom
    shade of 8 per cent so the inset reads as an object (look spec 6.3). The drawing is cached on its shape, so frames where
    the schedule holds still cost nothing; the element's fade is applied after."""
    (cx, cy), R = p["c"], p["r"]
    col, a, (x0, y0) = _section_rgba(float(cx), float(cy), float(R), float(p["rock"]), float(p["sea"]),
                                     round(float(p["f"]), 5), round(float(p["bulge"]), 4))
    a = a * min(p["alpha"], 1.0)
    tile = Image.fromarray((np.concatenate([col, a], axis=2) * 255 + 0.5).astype(np.uint8), "RGBA")
    return tile, (x0, y0)


@lru_cache(maxsize=8)
def _section_rgba(cx, cy, R, rock_r, sea_r, f, b):
    x0, y0 = int(math.floor(cx - R - 4)), int(math.floor(cy - R - 4))
    x1, y1 = int(math.ceil(cx + R + 4)), int(math.ceil(cy + R + 4))
    ss = 2                                                   # 2 x 2 samples per 2x pixel: 4 x 4 per output pixel
    nx, ny = 2 * (x1 - x0), 2 * (y1 - y0)
    xs = (x0 + (np.arange(nx * ss, dtype=np.float32) + 0.5) / (2 * ss) - cx).astype(np.float32)
    ys = (y0 + (np.arange(ny * ss, dtype=np.float32) + 0.5) / (2 * ss) - cy).astype(np.float32)
    X, Y = np.meshgrid(xs, ys)

    def inside_oblate(rad):
        rx, ry = rad * (1 + f / 3), rad * (1 - 2 * f / 3)
        return (X / rx) ** 2 + (Y / ry) ** 2 <= 1.0

    rr = X * X + Y * Y
    disc = rr <= R * R
    rgb = np.empty(X.shape + (3,), np.float32)
    rgb[:] = SEC_PANEL
    sea, rock = inside_oblate(sea_r), inside_oblate(rock_r)
    rgb[sea] = SEC_SEA
    if b > 0.003:
        sb = sea & (rr > sea_r ** 2)
        rgb[sb] = SEC_SEA * (1 - b) + SEC_SEA_BULGE * b
    rgb[rock] = SEC_ROCK
    if b > 0.003:
        rb = rock & (rr > rock_r ** 2)
        rgb[rb] = SEC_ROCK * (1 - b) + SEC_ROCK_BULGE * b
    rgb[rr <= (0.30 * rock_r) ** 2] = SEC_CORE
    ring = disc & (rr >= (R - 3.0) ** 2)
    rgb[ring] = SEC_EDGE
    rgb *= (1.04 - 0.08 * (Y + R) / (2 * R))[..., None]
    np.clip(rgb, 0, 1, out=rgb)
    alpha = disc.astype(np.float32) * np.where(sea | ring, np.float32(1.0), np.float32(0.92))
    # reduce the supersamples (premultiplied average)
    pm = np.concatenate([rgb * alpha[..., None], alpha[..., None]], axis=2)
    pm = pm.reshape(ny, ss, nx, ss, 4).mean(axis=(1, 3))
    a = pm[..., 3:4]
    col = np.where(a > 1e-6, pm[..., :3] / np.maximum(a, 1e-6), 0)
    return col, a, (x0, y0)


def _dashed_circle(c, r, n=96):
    pts = []
    for k in range(0, n, 2):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        pts += [(c[0] + r * math.cos(a0), c[1] - r * math.sin(a0)), (c[0] + r * math.cos(a1), c[1] - r * math.sin(a1))]
    return pts


def overlay_layers(spec, prims, params):
    lay = P.Layer()
    order = sorted(prims, key=lambda p: 0 if p["k"] in ("panel", "inset") else 1)
    for p in order:
        if p["k"] in ("panel", "inset"):
            draw_special(lay, p)
            continue
        if p["k"] == "text" and p["key"] == "case_tag":
            p = dict(p, plate=P.tag_box(spec))
        lay.draw(p)
    obj, glow, hud = lay.arrays(params)
    return lay, obj, glow, hud


def finish_frame(spec, params, plate, prims, i):
    """Finished float RGB frame and the overlay footprint (ink alpha, glow) for the measures."""
    lay, obj, glow, hud = overlay_layers(spec, prims, params)
    out = F.finish_frame(params, plate, obj) + glow           # shadow and bloom from the overlay marks only
    out = P.amber_rolloff(out, lay.amber_mask())
    out = out * (1 - hud[..., 3:4]) + hud[..., :3]
    ink = np.clip(obj[..., 3] + hud[..., 3], 0.0, 1.0)
    out = out + F.grain(params, i) * ink[..., None]            # grain on the overlay ink only; no vignette on a plate shot
    return np.clip(out, 0.0, 1.0), ink, glow


DITHER_SEED = 20261217
DITHER_ON = True      # the experiments in measure.py switch it off to reproduce the review's undithered output


def dither_noise(i: int, shape) -> np.ndarray:
    """Triangular (TPDF) dither of plus and minus one level, deterministic per frame index and pixel, so a frame and its own
    plate are dithered alike and the 8-bit conversion no longer strips the plate's own dither into contour bands (review R3)."""
    rng = np.random.default_rng([DITHER_SEED, int(i)])
    return rng.random(shape, dtype=np.float32) + rng.random(shape, dtype=np.float32) - 1.0


def to_u8(a: np.ndarray, i: int | None = None) -> np.ndarray:
    """Float 0..1 to 8 bit. With a frame index the conversion is dithered; without one it only rounds."""
    v = np.clip(a, 0, 1) * 255
    if i is None or not DITHER_ON:
        return (v + 0.5).astype(np.uint8)
    d = np.where(v >= 1.0, dither_noise(i, v.shape), 0.0)      # empty black stays black
    return np.clip(np.floor(v + d + 0.5), 0, 255).astype(np.uint8)


def render_frame(spec, params, i, cams=None, want_debug=False):
    t = i / FPS
    k = active_plate(spec, t)
    p = spec["plates"][k]
    cams = cams or cameras(spec)
    plate, view = plate_view(p, spec, t, i)
    prims = scene(spec, t, view, cams[k], p, i)
    out, ink, glow = finish_frame(spec, params, plate, prims, i)
    if want_debug:
        return to_u8(out, i), {"plate": plate, "view": view, "prims": prims, "ink": ink, "glow": glow, "plate_index": k,
                            "cam": cams[k]}
    return to_u8(out, i)


# ------------------------------------------------------------------ checks shared with measure.py and the tests

def text_box(p):
    return P.text_box(dict(p, runs=None))


def framing_problems(spec, t, cams=None) -> list:
    """Every visible overlay mark and label inside title-safe (x 96 to 1824, y 54 to 929, so nothing in the caption
    zone) and 40 px clear of the corner tag; stacked lines at least 0.25 em apart."""
    cams = cams or cameras(spec)
    k = active_plate(spec, t)
    p = spec["plates"][k]
    info = plate_info(p, int(round(t * FPS)))
    zoom, cu, cv = move_at(p, spec, t)
    view = View(info["w"], info["h"], zoom, cu, cv)
    prims = scene(spec, t, view, cams[k], p, int(round(t * FPS)))
    tb = P.tag_box(spec)
    out = []
    texts = []
    for q in prims:
        if q["alpha"] < 0.02 or (q["k"] == "text" and q["key"] == "case_tag"):
            continue
        if q["k"] == "panel":
            b = q["box"]
        elif q["k"] == "inset":
            (x, y), r = q["c"], q["r"]
            b = (x - r, y - r, x + r, y + r)
        elif q["k"] == "text":
            b = text_box(q)
            texts.append((b, q))
        else:
            b = P.prim_box(q)
        name = q.get("shown") or q.get("name") or q["k"]
        if q["k"] == "panel":
            fb = q.get("final_box", b)
            if fb[3] > CAPTION_TOP - RU.CLEAR_ABOVE_CAPTION + 0.5:
                out.append(f"t={t:.2f} panel {name!r} ends at y {fb[3]:.0f}: less than {RU.CLEAR_ABOVE_CAPTION} px clear of the "
                           f"caption zone (rows {CAPTION_TOP} and below)")
            if fb[2] > SAFE[2] + 0.5:
                out.append(f"t={t:.2f} panel {name!r} grows to x {fb[2]:.0f}, outside title-safe")
        if b[0] < SAFE[0] - 0.5 or b[1] < SAFE[1] - 0.5 or b[2] > SAFE[2] + 0.5 or b[3] > SAFE[3] + 0.5:
            out.append(f"t={t:.2f} {name!r} outside title-safe {tuple(round(v) for v in b)}")
        if b[0] < tb[2] + P.TAG_CLEAR and b[2] > tb[0] - P.TAG_CLEAR and b[1] < tb[3] + P.TAG_CLEAR and b[3] > tb[1] - P.TAG_CLEAR:
            out.append(f"t={t:.2f} {name!r} within {P.TAG_CLEAR} px of the tag")
    for a_i, (b, q) in enumerate(texts):
        for b2, q2 in texts[a_i + 1:]:
            if q.get("piece") and q2.get("piece") and abs(b[3] - b2[3]) < 1:
                continue                                        # words of one panel line side by side
            if min(b[2], b2[2]) - max(b[0], b2[0]) <= 0:
                continue
            em = max(P.CAP[q["role"]], P.CAP[q2["role"]]) / 0.727
            gap = max(b2[1] - b[3], b[1] - b2[3])
            if gap < P.LEADING_MIN_EM * em:
                out.append(f"t={t:.2f} {q['shown']!r} and {q2['shown']!r} stacked {gap:.0f} px apart")
    return out


def line_problems(spec, cams=None) -> list:
    """R7 on every frame: at most five rows of text on screen at once, credit included (rules.row_problems)."""
    cams = cams or cameras(spec)
    out = []
    for i in range(int(spec["frames"])):
        t = i / FPS
        k = active_plate(spec, t)
        p = spec["plates"][k]
        info = plate_info(p, i)
        view = View(info["w"], info["h"], *move_at(p, spec, t))
        out += RU.row_problems(scene(spec, t, view, cams[k], p, i), t)
    return out


def max_rows(spec, cams=None) -> int:
    cams = cams or cameras(spec)
    best = 0
    for i in range(int(spec["frames"])):
        t = i / FPS
        k = active_plate(spec, t)
        p = spec["plates"][k]
        info = plate_info(p, i)
        view = View(info["w"], info["h"], *move_at(p, spec, t))
        best = max(best, len(RU.text_rows(scene(spec, t, view, cams[k], p, i))))
    return best


def shown_strings(spec, t, cams=None) -> set:
    """Plan strings on screen at t (a wrapped label or a panel counts once its first line or piece is visible)."""
    cams = cams or cameras(spec)
    k = active_plate(spec, t)
    p = spec["plates"][k]
    info = plate_info(p, int(round(t * FPS)))
    view = View(info["w"], info["h"], *move_at(p, spec, t))
    return {q["text"] for q in scene(spec, t, view, cams[k], p, int(round(t * FPS))) if q["k"] == "text" and q["alpha"] > 0.02}


def rule_problems(spec) -> list:
    """The reading rules that need no plate: R2 (events, cuts, early cues) and R5 (credits)."""
    return RU.event_problems(spec) + RU.cut_problems(spec) + RU.cue_problems(spec) + CR.credit_problems(spec)


def check(spec) -> list:
    if spec.get("status") == "HOLD":
        return ["HOLD: " + "; ".join(spec.get("hold_reasons", ["no reason given"])) + " (not built, not rebuilt)"]
    errs = rule_problems(spec)
    missing = []
    for p in spec["plates"]:
        path = plate_frame_path(p, 0)
        if not path.exists():
            missing.append(f"plate missing: {path}")
        elif "sha256" in p and sha256(path) != p["sha256"]:
            missing.append(f"plate sha256 differs: {path}")
        sf = geo.SHOTS_DIR / p["shot_file"]
        if not sf.exists():
            missing.append(f"shot file missing: {sf}")
    if missing:
        return errs + missing
    cams = cameras(spec)
    for i in range(int(spec["frames"])):
        errs += framing_problems(spec, i / FPS, cams)
    errs += line_problems(spec, cams)
    return errs


# ------------------------------------------------------------------ render

def code_revision() -> dict:
    files = sorted(HERE.glob("*.py")) + [VECTOR / n for n in ("pictures.py", "finish.py", "tokens.py", "retime.py", "grounds.py")]
    try:
        head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    except OSError:
        head = ""
    return {"git_head": head, "note": "files may be uncommitted: their sha256 is the revision",
            "files": {str(f.relative_to(ROOT)): sha256(f) for f in files}}


def manifest(spec, path, wall, nf) -> dict:
    ins = []
    for p in spec["plates"]:
        fp = plate_frame_path(p, 0)
        info = plate_info(p)
        ins.append({"plate": p["id"], "path": str(fp), "sha256": sha256(fp), "size": [info["w"], info["h"]],
                    "shot_file": str((geo.SHOTS_DIR / p["shot_file"]).relative_to(ROOT)),
                    "shot_file_sha256": sha256(geo.SHOTS_DIR / p["shot_file"])})
    fonts = sorted({P.FACE[r] for r in P.FACE})
    return {"shot": spec["shot"], "clip": str(path), "clip_sha256": sha256(path), "frames": nf, "fps": FPS, "size": [W, H],
            "wall_seconds": round(wall, 1), "inputs": ins,
            "spec": {"path": str((SHOTS / f"shot-{spec['shot']:02d}.json").relative_to(ROOT)),
                     "sha256": sha256(SHOTS / f"shot-{spec['shot']:02d}.json")},
            "timing": {"path": str(Path(TIMING).relative_to(ROOT)), "sha256": sha256(TIMING)},
            "finish_params": {"path": str(G.PARAMS.relative_to(ROOT)), "sha256": sha256(G.PARAMS)},
            "fonts": {f: sha256(P.FONT_DIR / f) for f in fonts},
            "code": code_revision(),
            "cues": [{"action": c["action"], "t": c["t"], "anchor": c["anchor"], "word_t": c.get("word_t"),
                      "error_s": RU.cue_word_errors(spec).get(c["action"])} for c in spec["cues"]],
            "reading_tail_s": RU.TAIL_TEXT, "forced_moves": spec.get("forced_moves", []),
            "events": [{"t": t, "cues": a} for t, a in RU.events(spec)],
            "credit_lines_required": CR.required_lines(spec), "max_text_rows": max_rows(spec),
            "atmosphere_band_px": {e["id"]: round(plate_band(spec, spec["plates"][0], geo.PlateCamera.from_file(
                spec["plates"][0]["shot_file"]), e["from"]["limb"]), 2)
                for e in spec["elements"] if e["type"] == "leader" and "band" in e["from"]},
            "retime_log": spec.get("retime_log", [])}


ENCODERS = {
    # a near-lossless intermediate per shot (review R3): no B-frames, so no I/P/B pulse; 10-bit, so the conversion to YUV adds
    # no banding; tagged bt709 with the matrix applied explicitly.
    "x264-10bit": {"ext": "mov", "args": ["-c:v", "libx264", "-preset", "slow", "-crf", "8", "-x264-params",
                                           "bframes=0:pbratio=1.0:ref=3:keyint=12:scenecut=0", "-pix_fmt", "yuv420p10le"]},
    "prores-hq": {"ext": "mov", "args": ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", "-vendor", "apl0"]},
    # what the first three proofs used (the vector lane's finish params: crf 16, preset medium, default B-frames)
    "x264-8bit-crf16": {"ext": "mp4", "args": ["-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "16",
                                                "-pix_fmt", "yuv420p", "-movflags", "+faststart"], "plain": True},
    "ffv1": {"ext": "mkv", "args": ["-c:v", "ffv1", "-level", "3", "-pix_fmt", "bgr0"], "plain": True},
}
# Chosen on the numbers measured on shot 31 (measure.py --encode-compare; README "The encode"): the 4-frame detail pulse is
# 0.045 per cent on ProRes 422 HQ against 0.058 on the lossless render, 0.72 on x264 10-bit crf 8 without B-frames and 2.4 on
# the first proofs' x264 8-bit crf 16.
DEFAULT_ENCODER = "prores-hq"
BT709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def encode_frames(frames, nf: int, path: Path, encoder: str = DEFAULT_ENCODER):
    """Pipe 8-bit RGB frames (an iterable of H x W x 3 uint8 arrays) to ffmpeg with one of ENCODERS; exactly nf frames."""
    e = ENCODERS[encoder]
    vf = [] if e.get("plain") else ["-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int"] + BT709
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-threads", "2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                           f"{W}x{H}", "-r", str(FPS), "-i", "-", "-frames:v", str(nf), *vf, *e["args"], "-r", str(FPS),
                           str(path)], stdin=subprocess.PIPE)
    for fr in frames:
        ff.stdin.write(np.ascontiguousarray(fr).tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise CompositeError("ffmpeg failed")
    return path


def run(n: int, out_dir: Path = OUT, stills=None, encoder: str = DEFAULT_ENCODER) -> Path | list:
    spec = load(n)
    errs = check(spec)
    if errs:
        raise CompositeError("; ".join(errs[:8]))
    params = G.load_params()
    nf = int(spec["frames"])
    out_dir.mkdir(parents=True, exist_ok=True)
    cams = cameras(spec)
    t0 = time.time()
    if stills is not None:
        written = []
        for i in stills:
            pth = out_dir / f"shot-{n:02d}-f{i:04d}.png"
            Image.fromarray(render_frame(spec, params, i, cams)).save(pth)
            written.append(pth)
        return written
    path = out_dir / f"shot-{n:02d}.{ENCODERS[encoder]['ext']}"
    encode_frames((render_frame(spec, params, i, cams) for i in range(nf)), nf, path, encoder)
    wall = time.time() - t0
    m = manifest(spec, path, wall, nf)
    m["encoder"] = {"name": encoder, "ffmpeg_args": ENCODERS[encoder]["args"], "dither": "TPDF +-1 level on the 8-bit conversion (to_u8)"}
    (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stills", type=int, nargs="+")
    ap.add_argument("--encoder", choices=sorted(ENCODERS), default=DEFAULT_ENCODER)
    a = ap.parse_args(argv)
    if a.check:
        errs = check(load(a.shot))
        for e in errs:
            print("composite check:", e)
        print(f"shot {a.shot:02d}: {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    print(run(a.shot, a.out, a.stills, a.encoder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
