#!/usr/bin/env python3
"""Plate-and-overlay compositor: the plan's "T1 Plate + ..." shots (a rendered Earth plate with labels, arrows, insets or a
small diagram over it), proof on shots 31, 29 and 18.

  composite.py N --check            spec, inputs and sha256, strings, framing on every frame; exits 1 on any problem
  composite.py N --stills 0 40      finished PNG frames into the scratch folder
  composite.py N                    -> $COMPOSITE_OUT/shot-NN.mp4 (exact timing-v5 frame count, 1920x1080, 24 fps, H.264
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
fitted to the frame). Cue times come from timing-v5 through the vector lane's `retime.retime`, applied when the spec loads.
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
TIMING = ROOT / "production/audiovisual/earth-stops/timing/timing-v5.json"      # timing v5 (the vector lane still pins v4)
TIMING_SHA256 = "66f22aa0e15904a34c0125cf386bcc464cc7e38fcc01ebc0a3ae5d345b1bb533"

LEAD = RU.LEAD         # a label starts to fade in this long before its cue ...
RUN = RU.RUN           # ... and takes this long, so it is full 0.25 s after the cue (brief; vector lane LEAD)
CAPTION_TOP = RU.CAPTION_TOP   # look spec 2: rows 929 to 1079 are the viewer caption zone
SAFE = P.SAFE
# The look spec's credit floor (section 4): 2.4 per cent of the frame height, 26 px cap, Inter Regular. The kit's `credit` role is
# larger (32 px); the disclosure unit is set at the floor, so the role is added to the kit's tables here (this process only; the
# vector lane's file is not touched). tests/test_composite.py pins the kit's own eight roles and this ninth.
FLOOR_CAP = 26
P.FACE.setdefault("floor", "Inter-Regular.otf")
P.CAP.setdefault("floor", FLOOR_CAP)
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
    if Path(timing_path) == TIMING and sha256(timing_path) != TIMING_SHA256:
        raise CompositeError("timing-v5.json does not match its pinned hash")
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
        if e.get("lines") and e.get("type") != "disclosure":
            joined = " ".join(e["lines"])
            if joined != spec["strings"].get(e["key"]):
                out.append(f"element {e['key']}: lines {e['lines']!r} do not join to the plan string")
        for pc in e.get("pieces", []):
            if pc.get("cue") and pc["cue"] not in actions:
                out.append(f"panel piece {pc['text']!r}: cue {pc['cue']!r} is not a cue of the spec")
        if e.get("type") == "disclosure":
            for ln in e.get("lines", []):
                if ln.get("key") not in spec.get("strings", {}) or ln["shown"] not in spec["strings"][ln["key"]]:
                    out.append(f"disclosure line {ln.get('shown')!r}: not part of string {ln.get('key')!r}")
            for k in {ln["key"] for ln in e.get("lines", [])}:
                joined = " ".join(ln["shown"] for ln in e["lines"] if ln["key"] == k)
                if joined != spec["strings"].get(k):
                    out.append(f"disclosure lines of {k!r} join to {joined!r}, not the plan string")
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


def appear(spec, action, t, offset: float = 0.0) -> float:
    tc = cue_time(spec, action)
    if tc is None:
        return 1.0
    return P.ease((t - (tc + offset - LEAD)) / RUN)


def visible_alpha(spec, e, t) -> float:
    """Fade in on its cue; leave on its `out` cue; or dim to a lower alpha on `dim: {"cue", "alpha"}` (an earlier statement
    that stays on screen but steps back while the next one is read; amendment 6 reading 10)."""
    a = appear(spec, e.get("cue"), t)
    if e.get("out"):
        a *= 1.0 - appear(spec, e["out"], t, float(e.get("out_offset", 0.0)))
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


def atmosphere_band(rgb: np.ndarray, cam, angle_deg: float, reach: float = 40.0, step: float = 0.25, frac: float = 0.10,
                    floor: float | None = None) -> float:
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
    below = np.where((s > s[k_pk]) & (lum < (frac * peak if floor is None else floor)))[0]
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


WIPE_PX = 24.0     # a word shows only once the box edge is past its end, and fades in over this much more box travel


def _groups(ln, spec) -> list:
    """Consecutive parts of one line that arrive on one cue, or on cues that fall on one frame (after a forced move two cues
    can share a frame): [(cue, [parts])]. They wipe in as one."""
    out = []
    key = lambda c: None if c is None else round(cue_time(spec, c) * FPS)
    for part, cue in ln:
        if out and key(out[-1][0]) == key(cue):
            out[-1][1].append(part)
        else:
            out.append((cue, [part]))
    return out


def _group_width(parts, role, last_in_line) -> float:
    w = sum(P._advance(p_, role) for p_ in parts)
    if last_in_line:
        w -= P._advance(parts[-1], role) - P._advance(parts[-1].rstrip(), role)
    return w


FORCED_ENTRANCE = 0.3     # share of a forced arrival's 0.25 s entrance in which its box (and the room for every line) opens; the words then fade in together

FORCED_TEXT_END = 0.9      # the words are fully there at this share of the entrance


def cue_forced(spec, action) -> bool:
    """A cue the reading tail moved ahead of its spoken word (the retimed cue is more than half a frame before the word)."""
    if action is None:
        return False
    for c in spec["cues"]:
        if c["action"] == action:
            return c.get("word_t") is not None and float(c["t"]) < float(c["word_t"]) - RU.FRAME_TOL
    return False


def _forced_line(e, spec, cue) -> bool:
    return cue_forced(spec, cue) and e.get("forced_arrival", "line") != "wipe"


def _travel(spec, lines, role, t, e=None) -> dict:
    """Edge travel of every group, in READING ORDER across lines: groups that arrive on one cue (or on one frame, after a forced
    move) wipe in one after the other, line by line, so a later word is never more visible than an earlier one. {(line, group): px}."""
    seq = []
    for li, ln in enumerate(lines):
        gs = _groups(ln, spec)
        for gi, (cue, parts) in enumerate(gs):
            if e is not None and _forced_line(e, spec, cue):
                continue                                  # a forced arrival is whole lines in one entrance, not a wipe
            seq.append((li, gi, cue, _group_width(parts, role, gi == len(gs) - 1)))
    out, i = {}, 0
    while i < len(seq):
        key = None if seq[i][2] is None else round(cue_time(spec, seq[i][2]) * FPS)
        j = i
        while j < len(seq) and (None if seq[j][2] is None else round(cue_time(spec, seq[j][2]) * FPS)) == key:
            j += 1
        a = appear(spec, seq[i][2], t)
        total = sum(g[3] + WIPE_PX for g in seq[i:j])
        done = 0.0
        for li, gi, cue, gw in seq[i:j]:
            out[(li, gi)] = min(gw + WIPE_PX, max(0.0, a * total - done)) if a < 1.0 else gw + WIPE_PX
            done += gw + WIPE_PX
        i = j
    return out


def panel_geometry(spec, e, t) -> dict:
    """A panel grows with its words: top-left fixed at e["at"]["frame"]; per line the box is as wide as the words that have
    arrived. With a box (opacity above 0) the box LEADS the words (29-N3): a group of pieces that arrive on one cue wipes in
    with the box edge, the box edge travelling the group's width plus WIPE_PX while each word shows only once the edge has
    passed its end, so every visible glyph lies inside the box on every frame and no box edge cuts a word. Without a box the
    group simply fades in. No box exists before its first word and none waits empty (29-M1; amendment 6 reading 3)."""
    role = e.get("role", "note")
    cap = P.CAP[role]
    lead = cap / 0.727 * 1.22
    pad_x = float(e.get("pad", 0.024)) * W
    pad_y = float(e.get("pad_y", 34))
    wipe = float(e.get("opacity", 0.86)) > 0
    x0, y0 = e["at"]["frame"][0] * W, e["at"]["frame"][1] * H
    lines = panel_lines(e)
    widths, vis, full = [], [], []
    trav = _travel(spec, lines, role, t, e)
    for li, ln in enumerate(lines):
        w, fw = 0.0, 0.0
        gs = _groups(ln, spec)
        for gi, (cue, parts) in enumerate(gs):
            gw = _group_width(parts, role, gi == len(gs) - 1)
            a = appear(spec, cue, t)
            if wipe and _forced_line(e, spec, cue):
                if a > 0.003:
                    w = max(w, fw + gw * min(1.0, a / FORCED_ENTRANCE))
            elif (trav[(li, gi)] > 0.003) if wipe else (a > 0.003):
                w = max(w, fw + (min(gw, trav[(li, gi)]) if wipe else gw * a))     # the group sits after the FULL widths before it
            fw += gw
        widths.append(w)
        full.append(fw)
        if wipe:     # the line's height is complete before its first word can show (a word shows once the edge is past its end)
            vis.append(max((min(1.0, (appear(spec, gs[gi][0], t) / FORCED_ENTRANCE) if _forced_line(e, spec, gs[gi][0])
                                else trav[(li, gi)] / (2 * WIPE_PX)) for gi in range(len(gs))), default=0.0))
        else:
            vis.append(max((appear(spec, cue, t) for _, cue in ln), default=0.0))
    first = vis[0] if vis else 0.0
    n_vis = max(sum(vis), 1e-9)
    h = 2 * pad_y + cap + max(n_vis - 1.0, 0.0) * lead
    w = 2 * pad_x + max(widths)
    full_w = 2 * pad_x + max(full)
    full_h = 2 * pad_y + cap + (len(lines) - 1) * lead
    return {"box": (x0, y0, x0 + w, y0 + h), "final": (x0, y0, x0 + full_w, y0 + full_h), "lines": lines, "lead": lead,
            "pad": (pad_x, pad_y), "first": first, "cap": cap, "wipe": wipe}


def _panel_prims(spec, e, t, alpha):
    """Lower-third panel: a dark rounded plate that grows with its words, which arrive group by group on their cues, each group
    word by word behind the box edge (or fading in, where there is no box)."""
    g = panel_geometry(spec, e, t)
    role = e.get("role", "note")
    x0, y0, x1, y1 = g["box"]
    a0 = float(alpha) * g["first"]
    out = [{"k": "panel", "name": e["key"] + "-panel", "box": g["box"], "final_box": g["final"], "colour": K.PANEL,
            "alpha": a0 * float(e.get("opacity", 0.86)), "edge": K.LINE, "picture": False}]
    _tr = _travel(spec, g["lines"], role, t, e)
    for li, ln in enumerate(g["lines"]):
        x = x0 + g["pad"][0]
        base = y0 + g["pad"][1] + g["cap"] + li * g["lead"]
        gs = _groups(ln, spec)
        for gi, (cue, parts) in enumerate(gs):
            a = appear(spec, cue, t)
            gw = _group_width(parts, role, gi == len(gs) - 1)
            text = "".join(parts)
            forced = g["wipe"] and _forced_line(e, spec, cue)
            tr = None if forced else _tr[(li, gi)]
            if not g["wipe"]:
                for part in parts:
                    out.append({"k": "text", "key": e["key"], "text": spec["strings"][e["key"]], "shown": part, "role": role,
                                "xy": (x, base), "colour": COLOURS[e.get("colour", "INK")], "alpha": float(alpha * a),
                                "align": "left", "panel": True, "piece": True, "unboxed": float(e.get("opacity", 0.86)) <= 0.0})
                    x += P._advance(part, role)
                continue
            edge = tr if tr is not None else 0.0
            pos = 0
            for word in text.split(" "):
                if word:
                    wx = P._advance(text[:pos], role)
                    wend = P._advance(text[:pos + len(word)], role)
                    k = min(1.0, max(0.0, (a - FORCED_ENTRANCE) / (FORCED_TEXT_END - FORCED_ENTRANCE))) if forced else min(1.0, max(0.0, (edge - wend) / WIPE_PX))
                    out.append({"k": "text", "key": e["key"], "text": spec["strings"][e["key"]], "shown": word, "role": role,
                                "xy": (x + wx, base), "colour": COLOURS[e.get("colour", "INK")], "alpha": float(alpha * k),
                                "align": "left", "panel": True, "piece": True, "wipe_end": x + wend,
                                "forced": cue_forced(spec, cue), "burst": round(cue_time(spec, cue) * FPS) if cue else None,
                                "unboxed": float(e.get("opacity", 0.86)) <= 0.0})
                pos += len(word) + 1
            x += P._advance(text, role)
    return out


def _unit_prims(spec, e, alpha):
    """The standing disclosure unit: every line at one role (the credit floor), one alignment, one block. Lines of different
    strings are set apart by a small gap so the block reads as a few statements, not one run of text."""
    role = e.get("role", "floor")
    col = COLOURS[e.get("colour", "INK2")]
    x, y = e["at"]["frame"][0] * W, e["at"]["frame"][1] * H
    lead = P.CAP[role] / 0.727 * float(e.get("leading", 1.3))
    gap = float(e.get("group_gap", 14))
    out, last = [], None
    for k, ln in enumerate(e["lines"]):
        if last is not None and ln["key"] != last:
            y += gap
        last = ln["key"]
        out.append({"k": "text", "key": ln["key"], "text": spec["strings"][ln["key"]], "shown": ln["shown"], "role": role,
                    "xy": (x, y + k * lead), "colour": col, "alpha": float(alpha), "align": e.get("align", "left"),
                    "line_of": len(e["lines"]), "panel": False, "unit": True})
    return out


def _dial_prims(spec, e, t, alpha):
    """A spin dial with no numbers: a quarter-to-three-quarter arc and a needle whose position follows the schedule."""
    cx, cy = e["at"]["frame"][0] * W, e["at"]["frame"][1] * H
    r = float(e["r"]) * H
    if e.get("spin_of"):                                   # one schedule with the inset's shape (review 4, 18-N1)
        val = spin_at(spec, next(x for x in spec["elements"] if x.get("id") == e["spin_of"]), t)
        if val is None:
            raise CompositeError(f"dial {e['id']!r} follows {e['spin_of']!r}, which has no spin schedule")
    else:
        val = schedule(spec, e["value"], t)
    a0, a1 = 210.0, -30.0                          # degrees, counter-clockwise from +x: the arc runs over the top
    ang = a0 + (a1 - a0) * val
    out = [P.L(P.arc_pts((cx, cy), r, a0, a1), K.LINE, 5, alpha, 0.0, name=e["id"] + "-arc"),
           P.L(P.arc_pts((cx, cy), r, a0, a0 + (a1 - a0) * val), K.SKY, 7, alpha, 0.6, name=e["id"] + "-fill"),
           P.L([(cx, cy), (cx + 0.86 * r * math.cos(math.radians(ang)), cy - 0.86 * r * math.sin(math.radians(ang)))],
               K.INK, 6, alpha, 0.3, name=e["id"] + "-needle", dial_value=float(val)),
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


CUTAWAY_PLAN = {"section": "section", "rock": "mantle", "dial": "spin", "bulge": "bulge", "shrink": "eased", "slow": "if",
                "fall": "slowly", "pace": "keep", "round": "round"}      # the spec's cue action -> the kit's plan-row anchor
CUTAWAY_FADE = 1.6                                                       # the kit's last move, 'round' + 1.6 s


def cutaway_plan_time(spec, t: float) -> float:
    """The cut-away kit runs on plan-row seconds; the compositor's cues are re-timed to the words. A piecewise-linear map
    sends each re-timed cue time to its plan time, so every change in the inset starts on its own cue and no sooner."""
    import numpy as np
    import cutaway as CW
    xs, ys = [0.0], [0.0]
    for act, anchor in CUTAWAY_PLAN.items():
        ct = cue_time(spec, act)
        if ct is None or anchor not in CW.CUE or act == "section":
            continue
        if ct > xs[-1] + 1e-6 and CW.CUE[anchor] > ys[-1]:
            xs.append(float(ct))
            ys.append(float(CW.CUE[anchor]))
    xs.append(xs[-1] + CUTAWAY_FADE)                 # the last move's own length, at the plan's rate
    ys.append(ys[-1] + CUTAWAY_FADE)
    xs.append(xs[-1] + 60.0)
    ys.append(ys[-1] + 60.0)
    return float(np.interp(t, xs, ys))


def cutaway_box(e) -> tuple:
    """Ink box of the inset (px): the ball and the widest caption, the dial at the top, the last caption's descenders."""
    import cutaway as CW
    w = int(e["width"])
    L = CW.section_layout(w)
    cx, cy = e["at"]["frame"][0] * W, e["at"]["frame"][1] * H
    x0, y0 = cx - L["c"][0], cy - L["c"][1]
    half = 0.4615 * w
    return (cx - half, y0, cx + half, y0 + L["h"])


def spin_at(spec, e, t: float) -> float | None:
    """One schedule for the cut-away's dial and its shape (review 4, 18-N1): the spin s(t) is 1.0 until the cue `spin.from`, falls
    at ONE steady rate (no ease, no key between) to `spin.end` at the cue `spin.to`, and holds. The drawn flattening is f0 * s^2
    (hydrostatic: the flattening of a rotating fluid body goes with the square of its spin), so the shape follows the dial on every
    frame and the dial never falls faster later than it does earlier."""
    sp = e.get("spin")
    if not sp:
        return None
    ta, tb = cue_time(spec, sp["from"]), cue_time(spec, sp["to"])
    k = min(1.0, max(0.0, (t - ta) / max(tb - ta, 1e-6)))
    return float(sp.get("start", 1.0)) + (float(sp["end"]) - float(sp.get("start", 1.0))) * k


def kit_label_box(e, alpha_rock: float):
    """Ink box (px) of the rock label the kit draws inside the inset, and its font scale, from the kit's own layout."""
    import cutaway as CW
    L = CW.section_layout(int(e["width"]))
    cx, cy = e["at"]["frame"][0] * W, e["at"]["frame"][1] * H
    x0, y0 = cx - L["c"][0], cy - L["c"][1]
    b = L["rock_label_box"]
    return (x0 + b[0], y0 + b[1], x0 + b[2], y0 + b[3]), L["k"], y0 + L["rock_label_y"]


def _cutaway_prims(spec, e, t, alpha):
    cx, cy = e["at"]["frame"][0] * W, e["at"]["frame"][1] * H
    ro = e.get("rock_out")                                  # the rock label leaves on a cue (a row for the next statement)
    rock = 1.0 - (appear(spec, ro["cue"], t, float(ro.get("offset", 0.0))) if ro else 0.0)
    rock_on = appear(spec, next((a for a in e.get("cue_text", {}) if e["cue_text"][a] == "rock"), None), t) * rock
    kit = e.get("kit", {})
    n = 3 if kit.get("captions", True) else ((1 if rock_on >= RU.VISIBLE else 0) if kit.get("rock_label") else 0)
    s = spin_at(spec, e, t)
    f0 = float(e.get("spin", {}).get("f0", 0.28))
    out = {"k": "cutaway", "name": e["id"], "c": (cx, cy), "width": int(e["width"]), "t_plan": cutaway_plan_time(spec, t),
           "alpha": float(alpha), "box": cutaway_box(e), "kit": dict(e.get("kit", {})), "rock_keep": float(rock), "rows": n,
           "label_alpha": float(rock_on) * float(alpha)}
    if s is not None:
        out.update({"spin": s, "f0": f0, "f": f0 * s * s})
    return [out]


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
        elif typ == "disclosure":
            prims += _unit_prims(spec, e, a)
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
        elif typ == "cutaway":
            prims += _cutaway_prims(spec, e, t, a)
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
        return
    if p["k"] == "cutaway":
        import cutaway as CW
        w = p["width"]
        L = CW.section_layout(w)
        import inspect
        ok = inspect.signature(CW.section_inset).parameters
        kw = {k: v for k, v in p.get("kit", {}).items() if k in ok}            # only what the kit offers (captions, dial, ...)
        sch = CW.section_schedule(p["t_plan"])
        sch["rock_label"] = sch["rock_label"] * p.get("rock_keep", 1.0)
        sch["vis"] = 1.0                                  # the ball is there from frame 0 (18-L3); the caption, dial and ball fade together on the cue
        sch["bulge"] = 1.0
        if "spin" in p:                                   # one schedule: the drawn flattening is f0 * s^2 (18-N1)
            reveal = CW._sstep(p["t_plan"], CW.CUE["bulge"], CW.CUE["bulge"] + 0.8)
            sch["f"] = p["f"]
            sch["tint"] = reveal * p["spin"] ** 2
            sch["dial"] = p["spin"]
        if "schedule" in ok:
            kw["schedule"] = sch
        rgba = CW.section_inset(width=w, t=p["t_plan"], **kw)              # straight RGBA, uint8
        a = rgba[..., 3:4].astype(np.float32) / 255 * min(p["alpha"], 1.0)
        pm = np.concatenate([rgba[..., :3].astype(np.float32) / 255 * a, a], axis=2)
        pm2 = np.stack([np.array(Image.fromarray(pm[..., c], "F").resize((2 * pm.shape[1], 2 * pm.shape[0]), Image.BICUBIC))
                        for c in range(4)], axis=2)
        a2 = np.clip(pm2[..., 3:4], 0, 1)
        col = np.where(a2 > 1e-6, pm2[..., :3] / np.maximum(a2, 1e-6), 0)
        tile = Image.fromarray((np.concatenate([np.clip(col, 0, 1), a2], axis=2) * 255 + 0.5).astype(np.uint8), "RGBA")
        x0, y0 = int(round(p["c"][0] - L["c"][0])), int(round(p["c"][1] - L["c"][1]))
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
    order = sorted(prims, key=lambda p: 0 if p["k"] in ("panel", "inset", "cutaway") else 1)
    for p in order:
        if p["k"] in ("panel", "inset", "cutaway"):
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
    if p.get("box"):                      # a label drawn by the cut-away kit: its own ink box
        return tuple(p["box"])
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
        elif q["k"] == "cutaway":
            b = q["box"]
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


# ------------------------------------------------------------------ the disclosure unit: what lies under it (fix pass 2)

CLEAR_PX = 24             # a credit line keeps this far from the planet (its limb, lit face, city lights, crescent)
CONTRAST_MIN = 4.5        # WCAG, against the brightest 1 per cent of what lies under the line and its clearance
GRID = 3                  # px between samples of the plate under a line
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def _lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rel_lum(rgb):
    return _lin(rgb) @ LUMA


def plate_under(p: dict, i: int, view: View, box):
    """The moved plate under a screen box, sampled every GRID px (bilinear on the plate itself, black beyond its edge):
    (rgb float samples, plate-normalised u, v of each sample)."""
    rgb = _plate_rgb(str(plate_frame_path(p, i)))
    ph, pw = rgb.shape[:2]
    x0, y0 = max(0, int(math.floor(box[0]))), max(0, int(math.floor(box[1])))
    x1, y1 = min(W, int(math.ceil(box[2]))), min(H, int(math.ceil(box[3])))
    X, Y = np.meshgrid(np.arange(x0, x1 + 1, GRID) + 0.5, np.arange(y0, y1 + 1, GRID) + 0.5)
    u, v = view.to_plate(X, Y)
    px, py = u * pw - 0.5, v * ph - 0.5
    ok = (px >= 0) & (px <= pw - 1) & (py >= 0) & (py <= ph - 1)
    ix, iy = np.clip(np.floor(px).astype(int), 0, pw - 2), np.clip(np.floor(py).astype(int), 0, ph - 2)
    fx, fy = (px - ix)[..., None], (py - iy)[..., None]
    out = (rgb[iy, ix] * (1 - fx) * (1 - fy) + rgb[iy, ix + 1] * fx * (1 - fy) + rgb[iy + 1, ix] * (1 - fx) * fy
           + rgb[iy + 1, ix + 1] * fx * fy)
    out[~ok] = 0.0
    return out, u, v


_BAND_CACHE: dict = {}
VISIBLE_FLOOR = 6.0 / 255.0     # the glow is visible out to where the plate's luminance falls to 6 levels of 255 (the contour the independent reviews measured)


def atmosphere_px(p: dict, cam, i: int = 0) -> float:
    """Thickness (plate px) of the visible atmosphere glow beyond the solid limb: the median of the bands measured at 12 position
    angles (angles on the dark side never fall below the cut and are left out). The limb of the text-clearance rules is the
    OUTER edge of this band, where the glow meets the sky (amendment 6 revision 4, reading 10)."""
    key = (str(plate_frame_path(p, i)), p.get("sha256"))
    if key not in _BAND_CACHE:
        rgb = _plate_rgb(str(plate_frame_path(p, i)))
        vals = [atmosphere_band(rgb, cam, a, floor=VISIBLE_FLOOR) for a in range(0, 360, 30)]
        vals = [v for v in vals if 0.2 < v < 20.0]
        _BAND_CACHE[key] = float(np.median(vals)) if vals else 0.0
    return _BAND_CACHE[key]


def visible_hit(cam, p: dict, view, i: int, u, v):
    """Where the planet's VISIBLE disc is: the solid ellipsoid grown by the atmosphere band (plate px times the view's scale),
    on the sample grid of `plate_under` (square growth, so it errs on the side of the planet)."""
    hit = cam.hit(u, v)
    rpx = atmosphere_px(p, cam, i) * view.scale
    r = int(math.floor(rpx / GRID))
    if rpx <= 0 or not hit.any():
        return hit
    out = hit.copy()
    n0, n1 = hit.shape
    for dy in range(-r - 1, r + 2):
        for dx in range(-r - 1, r + 2):
            if (dx or dy) and math.hypot(dx, dy) * GRID <= rpx + 1e-9:
                sy0, sy1 = max(0, dy), n0 + min(0, dy)
                sx0, sx1 = max(0, dx), n1 + min(0, dx)
                out[sy0:sy1, sx0:sx1] |= hit[sy0 - dy:sy1 - dy, sx0 - dx:sx1 - dx]
    return out


def unit_frame_report(spec: dict, i: int, cams=None) -> dict:
    """What lies under the disclosure unit at frame i: planet pixels (within CLEAR_PX of any unit line), and the contrast of the
    unit's ink against the plate there."""
    cams = cams or cameras(spec)
    t = i / FPS
    k = active_plate(spec, t)
    p = spec["plates"][k]
    info = plate_info(p, i)
    view = View(info["w"], info["h"], *move_at(p, spec, t))
    prims = [q for q in scene(spec, t, view, cams[k], p, i) if q["k"] == "text" and q.get("unit")]
    if not prims:
        return {"frame": i, "plate": p["id"], "lines": 0, "alpha_min": 0.0, "planet_px": 0, "contrast": None}
    boxes = [text_box(q) for q in prims]
    planet, lb_max = 0, 0.0
    for b in boxes:
        g = (b[0] - CLEAR_PX, b[1] - CLEAR_PX, b[2] + CLEAR_PX, b[3] + CLEAR_PX)
        rgb, u, v = plate_under(p, i, view, g)
        gx, gy = np.meshgrid(np.arange(max(0, int(math.floor(g[0]))), min(W, int(math.ceil(g[2]))) + 1, GRID) + 0.5,
                             np.arange(max(0, int(math.floor(g[1]))), min(H, int(math.ceil(g[3]))) + 1, GRID) + 0.5)
        dist = np.hypot(np.maximum(np.maximum(b[0] - gx, gx - b[2]), 0), np.maximum(np.maximum(b[1] - gy, gy - b[3]), 0))
        planet += int((visible_hit(cams[k], p, view, i, u, v) & (dist < CLEAR_PX)).sum())
        lb_max = max(lb_max, float(np.percentile(rel_lum(rgb).ravel(), 99)))
    lt = float(rel_lum(np.array(P.hexrgb(prims[0]["colour"]), np.float32) / 255))
    hi, lo = max(lt, lb_max), min(lt, lb_max)
    return {"frame": i, "plate": p["id"], "lines": len(prims), "alpha_min": min(q["alpha"] for q in prims),
            "planet_px": planet, "contrast": round((hi + 0.05) / (lo + 0.05), 2),
            "box": tuple(round(v) for v in (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes),
                                            max(b[3] for b in boxes)))}


def disclosure_problems(spec: dict, cams=None, frames=None) -> list:
    """R5 and the disclosure-layout rule, measured on every frame of every plate of the shot: every required credit line is
    on screen at full alpha, with contrast of 4.5 or more, and nothing of the planet (its limb, lit face, city lights or
    crescent) lies within CLEAR_PX of any line of the unit."""
    cams = cams or cameras(spec)
    req = CR.required_lines(spec)
    out = []
    flagged: set = set()
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        t = i / FPS
        k = active_plate(spec, t)
        p = spec["plates"][k]
        info = plate_info(p, i)
        view = View(info["w"], info["h"], *move_at(p, spec, t))
        shown = {}
        for q in scene(spec, t, view, cams[k], p, i):
            if q["k"] == "text" and q.get("unit"):
                shown.setdefault(q["text"], []).append(q["alpha"])
        for need in req:
            a = shown.get(need)
            if not a or min(a) < 0.98:
                if (need, "alpha") not in flagged:
                    flagged.add((need, "alpha"))
                    out.append(f"t={t:.2f} (frame {i}, {p['id']}) credit line {need!r} is "
                               f"{'missing' if not a else f'dimmed to alpha {min(a):.2f}'}: every required line is fully "
                               "visible on every plate for the whole shot")
        r = unit_frame_report(spec, i, cams)
        if r["planet_px"] and ("planet", p["id"]) not in flagged:
            flagged.add(("planet", p["id"]))
            out.append(f"t={t:.2f} (frame {i}, {p['id']}) the disclosure unit {r['box']} has {r['planet_px']} sample points of the "
                       f"planet within {CLEAR_PX} px: it must lie in empty sky or beyond the limb, clear of the lit face, "
                       "city lights and the crescent")
        if r["contrast"] is not None and r["contrast"] < CONTRAST_MIN and ("contrast", p["id"]) not in flagged:
            flagged.add(("contrast", p["id"]))
            out.append(f"t={t:.2f} (frame {i}, {p['id']}) the disclosure unit has contrast {r['contrast']} (at least {CONTRAST_MIN})")
    return out


_DESC = set("gjpqy,;()")


def glyph_boxes(q) -> list:
    """Ink boxes of the characters of a text prim: each character's advance wide, cap height above the baseline, and a descender
    below it for the letters that have one (the line box is generous at its corners, and the limb must clear glyphs, not boxes)."""
    if q.get("glyphs"):
        return list(q["glyphs"])
    b = text_box(q)
    s, role = q["shown"], q["role"]
    tot = max(P._advance(s, role), 1e-6)
    sc = (b[2] - b[0]) / tot
    base, cap = float(q["xy"][1]), P.CAP[role]
    out = []
    for j, ch in enumerate(s):
        if ch == " ":
            continue
        x0 = b[0] + P._advance(s[:j], role) * sc
        x1 = b[0] + P._advance(s[:j + 1], role) * sc
        out.append((x0, base - cap, x1, base + (0.3 * cap if ch in _DESC else 0.0)))
    return out


def _box_dist(boxes, gx, gy):
    d = np.full(gx.shape, 1e9, np.float32)
    for b in boxes:
        d = np.minimum(d, np.hypot(np.maximum(np.maximum(b[0] - gx, gx - b[2]), 0), np.maximum(np.maximum(b[1] - gy, gy - b[3]), 0)))
    return d


NIGHT_LUM_MAX = 0.004       # 'night side or dark ocean': the 99th percentile of the plate's relative luminance under (and within 24 px of) text over the planet
PHONE_CAP_MIN = 29.5        # credit-role captions: cap height at 1080 p, 6 px at 390 px wide (the floor-role unit is exempt: it has its own rule)
PHONE_LABEL_CAP_MIN = 39.5  # statements and labels (every other role): 8 px at 390 px wide, so the kit's own rock label (cap 37, 7.6 px) is refused
INSET_LABEL_GAP = 40.0      # an inset's label and its caption are at least this far apart (one cap height plus leading of the label role)


def kit_text_prims(prims: list) -> list:
    """The labels the cut-away kit draws INSIDE its tile ('rock can flow'), as text prims for the checks only (they are never drawn
    twice): their ink box, a glyph box and the cap height at the kit's size, so they are held to the clearance, contrast and phone
    rules like every other text (review 4, roll-out item 4)."""
    import cutaway as CW
    out = []
    for q in prims:
        if q["k"] != "cutaway" or q.get("label_alpha", 0.0) < 0.02 or not q.get("kit", {}).get("rock_label"):
            continue
        L = CW.section_layout(q["width"])
        x0, y0 = q["c"][0] - L["c"][0], q["c"][1] - L["c"][1]
        b = L["rock_label_box"]
        box = (x0 + b[0], y0 + b[1], x0 + b[2], y0 + b[3])
        out.append({"k": "text", "key": "rock_label", "text": CW.STR_ROCK, "shown": CW.STR_ROCK, "role": "note",
                    "xy": ((box[0] + box[2]) / 2, y0 + L["rock_label_y"]), "colour": K.INK, "alpha": q["label_alpha"],
                    "align": "centre", "box": box, "glyphs": [box], "cap_px": P.CAP["note"] * L["k"], "kit": True})
    return out


def inset_ink_regions(width: int, c: tuple) -> dict:
    """The inset's actual ink, from the kit's own drawing: the ball with its dashed outline (an ellipse, today's flattening, the
    outline's stroke included), the leader's column under it, and the dial's disc. Centre c is the ball's centre (px)."""
    import cutaway as CW
    L = CW.section_layout(width)
    a_s = CW.SEC_R["sea"] * (1 - CW.SEC_F0) ** (-1.0 / 3.0) * L["R"]
    c_s = CW.SEC_R["sea"] * (1 - CW.SEC_F0) ** (2.0 / 3.0) * L["R"]
    se, ce = math.sin(math.radians(CW.SEC_ELEV)), math.cos(math.radians(CW.SEC_ELEV))
    ry = math.sqrt((c_s * ce) ** 2 + (a_s * se) ** 2)
    stroke = max(3.0, 0.0075 * width) / 2 + 1.0
    b = L["rock_label_box"]
    r0 = CW.SEC_R["sea"] * L["R"] + 1.5                 # the round ball (the end of the fall) is taller than today's oblate outline
    return {"ellipse": (c[0], c[1], a_s + stroke, ry + stroke), "circle": (c[0], c[1], r0 + stroke),
            "column": (c[0] - 0.12 * width, c[1] + ry, c[0] + 0.12 * width, c[1] - L["c"][1] + b[1])}


def inset_planet_problems(spec: dict, cams=None, frames=None) -> list:
    """The cut-away's ball (with its dashed outline), the leader's column and its dial keep CLEAR_PX from the planet's VISIBLE disc on
    every frame, measured from the inset's actual ink (its outline ellipse and column), not a circle of its width."""
    els = [e for e in spec["elements"] if e["type"] in ("cutaway", "dial")]
    if not els:
        return []
    cams = cams or cameras(spec)
    out, flagged = [], set()
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        t = i / FPS
        k = active_plate(spec, t)
        p = spec["plates"][k]
        info = plate_info(p, i)
        view = View(info["w"], info["h"], *move_at(p, spec, t))
        for e in els:
            cx, cy = e["at"]["frame"][0] * W, e["at"]["frame"][1] * H
            if e["type"] == "cutaway":
                reg = inset_ink_regions(int(e["width"]), (cx, cy))
                ex, ey, ea, eb = reg["ellipse"]
                cr = reg["circle"][2]
                col = reg["column"]
                box = (min(ex - ea, col[0]) - CLEAR_PX, ey - max(eb, cr) - CLEAR_PX, max(ex + ea, col[2]) + CLEAR_PX,
                       max(ey + max(eb, cr), col[3]) + CLEAR_PX)
            else:
                r = float(e["r"]) * H
                ex, ey, ea, eb = cx, cy, r, r
                cr = 0.0
                col = None
                box = (cx - r - CLEAR_PX, cy - r - CLEAR_PX, cx + r + CLEAR_PX, cy + r + CLEAR_PX)
            rgb, u, v = plate_under(p, i, view, box)
            gx, gy = np.meshgrid(np.arange(max(0, int(math.floor(box[0]))), min(W, int(math.ceil(box[2]))) + 1, GRID) + 0.5,
                                 np.arange(max(0, int(math.floor(box[1]))), min(H, int(math.ceil(box[3]))) + 1, GRID) + 0.5)
            near = ((gx - ex) / (ea + CLEAR_PX)) ** 2 + ((gy - ey) / (eb + CLEAR_PX)) ** 2 < 1.0
            if cr:
                near |= (gx - ex) ** 2 + (gy - ey) ** 2 < (cr + CLEAR_PX) ** 2
            if col is not None:
                near |= (gx > col[0] - CLEAR_PX) & (gx < col[2] + CLEAR_PX) & (gy > col[1] - CLEAR_PX) & (gy < col[3] + CLEAR_PX)
            on = int((visible_hit(cams[k], p, view, i, u, v) & near).sum())
            if on and (e.get("id"), p["id"]) not in flagged:
                flagged.add((e.get("id"), p["id"]))
                out.append(f"t={t:.2f} (frame {i}, {p['id']}) the {e['type']} {e.get('id')!r} lies within {CLEAR_PX} px of the planet "
                           f"({on} planet sample points): move the inset or the plate")
    return out


def inset_label_problems(spec: dict, frames=None) -> list:
    """18-N2: an inset's label and its caption are separated by at least INSET_LABEL_GAP px and differ in role, so they cannot read as
    one two-line phrase. The label is the kit's ('rock can flow'); the caption is the compositor's text tied to the inset by `with`."""
    ins = [e for e in spec["elements"] if e["type"] == "cutaway"]
    if not ins:
        return []
    cams = None
    out, flagged = [], set()
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        t = i / FPS
        k = active_plate(spec, t)
        p = spec["plates"][k]
        info = plate_info(p, i)
        view = View(info["w"], info["h"], *move_at(p, spec, t))
        cams = cams or cameras(spec)
        pr = scene(spec, t, view, cams[k], p, i)
        own = {x["key"] for x in spec["elements"] if x["type"] == "text" and x.get("inset_label")}
        labs = kit_text_prims(pr) + [dict(q, box=(q["xy"][0] - P._advance(q["shown"], q["role"]) / 2, q["xy"][1] - P.CAP[q["role"]],
                                                  q["xy"][0] + P._advance(q["shown"], q["role"]) / 2, q["xy"][1]))
                                     for q in pr if q["k"] == "text" and q["key"] in own and q["alpha"] >= 0.3]
        for lab in labs:
            for e in ins:
                keys = {x["key"] for x in spec["elements"] if x.get("with") == e["id"] and x["type"] == "text" and not x.get("inset_label")}
                for q in pr:
                    if q["k"] == "text" and q["key"] in keys and q["alpha"] >= 0.3:
                        gap = (q["xy"][1] - P.CAP[q["role"]]) - lab["box"][3]
                        if q["role"] == lab["role"] and ("role", q["key"]) not in flagged:
                            flagged.add(("role", q["key"]))
                            out.append(f"t={t:.2f} the inset's label and its caption {q['shown']!r} are both of the {q['role']!r} role")
                        if gap < INSET_LABEL_GAP and (q["key"], "gap") not in flagged:
                            flagged.add((q["key"], "gap"))
                            out.append(f"t={t:.2f} (frame {i}) the inset's label {lab['shown']!r} and its caption {q['shown']!r} are "
                                       f"{gap:.0f} px apart (at least {INSET_LABEL_GAP:.0f}): they would read as one phrase")
    return out


def phone_problems(spec: dict, cams=None, frames=None) -> list:
    """Phone-size legibility (review 4, roll-out item 4): every text that is not the disclosure unit or the case tag, the kit's labels
    included, has a cap height of at least PHONE_CAP_MIN px at 1080 p (6 px at 390 px wide) while it is on screen."""
    cams = cams or cameras(spec)
    out, flagged = [], set()
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        t = i / FPS
        k = active_plate(spec, t)
        p = spec["plates"][k]
        info = plate_info(p, i)
        view = View(info["w"], info["h"], *move_at(p, spec, t))
        pr = scene(spec, t, view, cams[k], p, i)
        for q in pr + kit_text_prims(pr):
            if q["k"] != "text" or q.get("unit") or q["key"] == "case_tag" or q["alpha"] < 0.3:
                continue
            cap = q.get("cap_px", P.CAP[q["role"]])
            floor = PHONE_CAP_MIN if q["role"] == "credit" else PHONE_LABEL_CAP_MIN
            if cap < floor and q["key"] not in flagged:
                flagged.add(q["key"])
                out.append(f"t={t:.2f} text {q['shown']!r} has a cap height of {cap:.1f} px at 1080 p ({cap * 390 / W:.1f} px at 390 px wide): "
                           f"at least {floor} ({floor * 390 / W:.1f}) for a {q['role']} text")
    return out


def spin_problems(spec: dict, cams=None, frames=None, tol: float = 0.002) -> list:
    """18-N1: one schedule drives the dial and the inset's shape. On every frame the drawn flattening equals f0 * s^2 (s: the dial's
    drawn value) within `tol`, the dial's drawn value equals the inset's spin, and the dial's rate of fall never increases."""
    ins = [e for e in spec["elements"] if e["type"] == "cutaway"]
    if not ins:
        return []
    cams = cams or cameras(spec)
    out = []
    prev, prev_d, nfall = None, None, 0
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        t = i / FPS
        k = active_plate(spec, t)
        p = spec["plates"][k]
        info = plate_info(p, i)
        view = View(info["w"], info["h"], *move_at(p, spec, t))
        pr = scene(spec, t, view, cams[k], p, i)
        cut = next((q for q in pr if q["k"] == "cutaway"), None)
        dial = next((q for q in pr if q.get("dial_value") is not None), None)
        if cut is None or "spin" not in cut:
            if cut is not None and not out:
                out.append("the cut-away has no spin schedule: its shape must be driven by the dial's (one schedule, f = f0 * s^2)")
            continue
        s = float(dial["dial_value"]) if dial is not None else cut["spin"]
        if abs(s - cut["spin"]) > 0.02 and (i, "dial") not in out:
            out.append(f"t={t:.2f} (frame {i}) the dial shows {s:.3f} but the inset's spin is {cut['spin']:.3f}")
        want = cut["f0"] * s * s
        if abs(cut["f"] - want) > tol:
            out.append(f"t={t:.2f} (frame {i}) the drawn flattening {cut['f']:.4f} is not f0*s^2 = {want:.4f} (spin {s:.3f}): the shape is out of step with the dial")
        if prev is not None:
            d = prev - s
            if d < -1e-6:
                out.append(f"t={t:.2f} (frame {i}) the dial rises ({prev:.4f} to {s:.4f})")
            if nfall >= 2 and prev_d is not None and d > prev_d + 1e-4:      # the first falling frame is partial (the fall starts inside it)
                out.append(f"t={t:.2f} (frame {i}) the dial falls faster ({d:.5f} a frame) than a frame earlier ({prev_d:.5f}): "
                           "the fall never speeds up after 'slowly'")
            if d > 1e-6:
                nfall += 1
            prev_d = d
        prev = s
    return out[:12]


def reveal_order_problems(spec: dict, cams=None, frames=None, eps: float = 0.02) -> list:
    """Reveal order (root, 18 December): on every frame the words of a word-revealed text (a panel) that are visible or fading in
    form a PREFIX of the text in reading order (line by line, left to right): no later word is more visible than an earlier one."""
    cams = cams or cameras(spec)
    out, flagged = [], set()
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        t = i / FPS
        k = active_plate(spec, t)
        p = spec["plates"][k]
        info = plate_info(p, i)
        view = View(info["w"], info["h"], *move_at(p, spec, t))
        words = {}
        for q in scene(spec, t, view, cams[k], p, i):
            if q["k"] == "text" and q.get("piece"):
                words.setdefault(q["key"], []).append(q)
        for key, ws in words.items():
            burst = {}
            for q in ws:
                if q.get("forced"):
                    burst.setdefault(q["burst"], []).append(q)
            for bf, qs in burst.items():
                al = [q["alpha"] for q in qs]
                if max(al) - min(al) > eps and (key, "forced", bf) not in flagged:
                    flagged.add((key, "forced", bf))
                    out.append(f"t={t:.2f} (frame {i}) {key!r}: words the reading tail moved ahead of the voice (cue frame {bf}) do not "
                               f"arrive together (alpha {min(al):.2f} to {max(al):.2f}): a forced arrival is whole lines in one entrance, "
                               "never a word-by-word wipe")
            ws = sorted(ws, key=lambda q: (round(q["xy"][1]), q["xy"][0]))          # reading order
            for a, b in zip(ws, ws[1:]):
                if b["alpha"] > a["alpha"] + eps and (key, a["shown"], b["shown"]) not in flagged:
                    flagged.add((key, a["shown"], b["shown"]))
                    out.append(f"t={t:.2f} (frame {i}) {key!r}: the word {b['shown']!r} (alpha {b['alpha']:.2f}) is more visible than "
                               f"the word {a['shown']!r} before it (alpha {a['alpha']:.2f}); words must arrive in reading order")
    return out


def text_clearance_problems(spec: dict, cams=None, frames=None) -> list:
    """Reading 10 (revision 3): no glyph of any statement, label or caption (the disclosure unit has its own rule and the case tag is exempt; the words of a panel are NOT: its opaque box does not hide
    the limb from this rule, root's ruling of 18 December) lies on the limb or within CLEAR_PX of it on any frame. Text over the planet
    lies wholly on the planet, more than CLEAR_PX from its edge (night side or dark ocean), at contrast CONTRAST_MIN or more
    against the brightest 1 per cent of what is under it; text off the planet lies wholly off it. Measured on every frame of
    every plate, like the unit; a text counts once it is at alpha 0.3 or more."""
    cams = cams or cameras(spec)
    out = []
    flagged: set = set()
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        t = i / FPS
        k = active_plate(spec, t)
        p = spec["plates"][k]
        info = plate_info(p, i)
        view = View(info["w"], info["h"], *move_at(p, spec, t))
        pr = scene(spec, t, view, cams[k], p, i)
        for q in pr + kit_text_prims(pr):
            if q["k"] != "text" or q.get("unit") or q["key"] == "case_tag" or q["alpha"] < 0.3:
                continue
            b = text_box(q)
            g = (b[0] - CLEAR_PX, b[1] - CLEAR_PX, b[2] + CLEAR_PX, b[3] + CLEAR_PX)
            rgb, u, v = plate_under(p, i, view, g)
            gx, gy = np.meshgrid(np.arange(max(0, int(math.floor(g[0]))), min(W, int(math.ceil(g[2]))) + 1, GRID) + 0.5,
                                 np.arange(max(0, int(math.floor(g[1]))), min(H, int(math.ceil(g[3]))) + 1, GRID) + 0.5)
            near = _box_dist(glyph_boxes(q), gx, gy) < CLEAR_PX
            hit = visible_hit(cams[k], p, view, i, u, v)
            on, off = int((hit & near).sum()), int((~hit & near).sum())
            key = (q.get("shown") or q["key"], p["id"])
            if on and off:
                if key not in flagged:
                    flagged.add(key)
                    out.append(f"t={t:.2f} (frame {i}, {p['id']}) text {q.get('shown')!r} lies on the limb or within {CLEAR_PX} px of it "
                               f"({on} planet and {off} sky sample points near its box): put it wholly on the night side or "
                               "dark ocean, or wholly in empty sky")
            elif on:
                lt = float(rel_lum(np.array(P.hexrgb(q["colour"]), np.float32) / 255))
                lb = float(np.percentile(rel_lum(rgb[near]).ravel(), 99))
                c = (max(lt, lb) + 0.05) / (min(lt, lb) + 0.05)
                if lb > NIGHT_LUM_MAX and (key, "lit") not in flagged:
                    flagged.add((key, "lit"))
                    out.append(f"t={t:.2f} (frame {i}, {p['id']}) text {q.get('shown')!r} lies over the lit face of the planet (the plate under "
                               f"it has a luminance of {lb:.3f}, above {NIGHT_LUM_MAX}): it belongs on the night side or dark ocean")
                if c < CONTRAST_MIN and (key, "c") not in flagged:
                    flagged.add((key, "c"))
                    out.append(f"t={t:.2f} (frame {i}, {p['id']}) text {q.get('shown')!r} over the planet has contrast {c:.2f} "
                               f"(at least {CONTRAST_MIN})")
    return out


def leader_attach_problems(spec: dict, cams=None, every: int = 6) -> list:
    """R6: the leader ends at its label (within 30 px of one of the label's lines) on the frames where it is visible."""
    cams = cams or cameras(spec)
    out = []
    for i in list(range(0, int(spec["frames"]), every)) + [int(spec["frames"]) - 1]:
        t = i / FPS
        k = active_plate(spec, t)
        p = spec["plates"][k]
        info = plate_info(p, i)
        view = View(info["w"], info["h"], *move_at(p, spec, t))
        prims = scene(spec, t, view, cams[k], p, i)
        for e in spec["elements"]:
            if e["type"] != "leader":
                continue
            ld = next((q for q in prims if q.get("name") == e["id"]), None)
            if ld is None or ld["alpha"] < 0.5:
                continue
            lab = [text_box(q) for q in prims if q["k"] == "text" and q["key"] == e["label"] and q["alpha"] > 0.5]
            ex, ey = ld["pts"][-1]
            d = min((max(b[0] - ex, 0, ex - b[2]) ** 2 + max(b[1] - ey, 0, ey - b[3]) ** 2) ** 0.5 for b in lab) if lab else 1e9
            if d > 30:
                out.append(f"t={t:.2f} leader {e['id']!r} ends {d:.0f} px from its label {e['label']!r} (at most 30)")
                break
    return out


def rule_problems(spec) -> list:
    """The reading rules that need no plate: R2 (events, cuts, early and late cues, the plan row's own anchors), R5 (credits) and R6."""
    return (RU.event_problems(spec) + RU.cut_problems(spec) + RU.cue_problems(spec) + RU.late_problems(spec)
            + RU.tail_problems(spec) + RU.bound_text_problems(spec)
            + RU.anchor_problems(spec, RT.load_timing(TIMING)) + CR.credit_problems(spec) + RU.leader_problems(spec))


def check(spec) -> list:
    if spec.get("status") == "HOLD":
        return ["HOLD: " + "; ".join(spec.get("hold_reasons", ["no reason given"])) + " (not built, not rebuilt)"]
    errs = rule_problems(spec)
    for p in spec["plates"]:
        if p.get("stale"):
            errs.append(f"plate {p['id']} is STALE ({p['stale']}): the shot is not built until the final plate is in place")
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
    errs += reveal_order_problems(spec, cams)
    if not [e for e in errs if "disclosure unit" in e and "exactly one" in e]:
        errs += disclosure_problems(spec, cams) + leader_attach_problems(spec, cams) + text_clearance_problems(spec, cams) + inset_planet_problems(spec, cams)
        errs += inset_label_problems(spec) + phone_problems(spec, cams) + spin_problems(spec, cams)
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
    # the same profile, pixel format and tags with a finer quantiser: less ringing beside text (shots 23 and 56, root's ruling 18 December 2026)
    "prores-hq-bpm8000": {"ext": "mov", "args": ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", "-vendor", "apl0",
                                                  "-bits_per_mb", "8000"]},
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


_BOX_CONTAINERS = {b"moov", b"trak", b"mdia", b"minf", b"stbl"}


def _atoms(data, start, end):
    pos = start
    while pos + 8 <= end:
        size = int.from_bytes(data[pos:pos + 4], "big")
        typ = bytes(data[pos + 4:pos + 8])
        if size < 8:
            return
        yield pos, size, typ
        pos += size


def _find_colr(data, start, end, ancestors, parent=None):
    for pos, size, typ in _atoms(data, start, end):
        if typ == b"colr":
            return ancestors + [(pos, size, typ)]
        sub = None
        if typ in _BOX_CONTAINERS:
            sub = _find_colr(data, pos + 8, pos + size, ancestors + [(pos, size, typ)], typ)
        elif typ == b"stsd":
            sub = _find_colr(data, pos + 16, pos + size, ancestors + [(pos, size, typ)], typ)
        elif parent == b"stsd":                       # a video sample entry: 78 bytes of its own header, then its atoms
            sub = _find_colr(data, pos + 8 + 78, pos + size, ancestors + [(pos, size, typ)], b"entry")
        if sub:
            return sub
    return None


def tag_colr_range(path: Path, full_range: bool = False) -> dict:
    """ffmpeg's mov muxer writes the QuickTime `nclc` colour atom, which names primaries, transfer and matrix but has no range
    (ffprobe: color_range unknown). Rewrite it as the `nclx` atom with the range flag set to limited ('tv') range, and grow
    the atoms around it by the one extra byte. Only done where the movie box follows the media data (no chunk offset moves)."""
    data = bytearray(Path(path).read_bytes())
    chain = _find_colr(data, 0, len(data), [])
    if not chain:
        raise CompositeError(f"{path}: no colr atom to tag")
    pos, size, _ = chain[-1]
    if bytes(data[pos + 8:pos + 12]) != b"nclc":
        return {"colr": bytes(data[pos + 8:pos + 12]).decode(), "changed": False}
    mdat = [q for q, _, t in _atoms(data, 0, len(data)) if t == b"mdat"]
    if not mdat or mdat[0] > chain[0][0]:
        raise CompositeError(f"{path}: the movie box comes before the media data; refusing to move the chunk offsets")
    prim, trc, mat = data[pos + 12:pos + 14], data[pos + 14:pos + 16], data[pos + 16:pos + 18]
    new = (19).to_bytes(4, "big") + b"colr" + b"nclx" + bytes(prim) + bytes(trc) + bytes(mat) + bytes([0x80 if full_range else 0x00])
    data[pos:pos + size] = new
    for apos, asize, _ in chain[:-1]:
        data[apos:apos + 4] = (asize + 1).to_bytes(4, "big")
    Path(path).write_bytes(bytes(data))
    return {"colr": "nclx", "range": "pc" if full_range else "tv", "changed": True}


def probe_colour(path: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=pix_fmt,color_range,color_space,color_transfer,color_primaries", "-of", "json", str(path)],
                       capture_output=True, text=True).stdout
    return json.loads(r)["streams"][0]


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
    tagged = tag_colr_range(path) if ENCODERS[encoder]["ext"] == "mov" else None
    wall = time.time() - t0
    m = manifest(spec, path, wall, nf)
    m["encoder"] = {"name": encoder, "ffmpeg_args": ENCODERS[encoder]["args"], "dither": "TPDF +-1 level on the 8-bit conversion (to_u8)",
                    "colour_atom": tagged, "colour_probe": probe_colour(path)}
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
