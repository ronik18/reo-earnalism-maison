#!/usr/bin/env python3
"""Shot 24 on the NASA photograph (owner approval of 18 December 2026; amendment 7 revision 2, item 2).

  photo.py 24 --check                     spec, source hash, crop and resample only, caption, inset, record, clearance; exits 1 on any problem
  photo.py 24 --out DIR                   DIR/shot-24.mov (ProRes 422 HQ, 1920 x 1080, 24 fps, timing-v5 frame count), manifest, integrity
  photo.py 24 --still4k DIR [--frame 0]   one 3840 x 2160 still (photograph layer at its own 0.75 scale, overlays drawn at 2x)
  photo.py 24 --integrity                 the composited frames against the photograph rebuilt from the source (exact away from overlays)

A photograph is not a plate: it has no atmosphere model, no finish and no credit unit of the plate shots. The picture layer is the
source file cut by a window (a crop box in source pixels, moved from frame to frame for the slow drift) and resampled with Lanczos,
and nothing else: no grade, gain, sharpening, denoising, deblocking, dither, grain, shadow, bloom or generated pixel is applied to
it. Overlays (the caption, the tag, the schematic inset) are composited over it with straight alpha; where the overlay's alpha is
zero the frame is the photograph's own resampled pixel exactly (`integrity`). The source is an untrusted download: it is only opened
here, with Pillow, and the module is run with `python -I`.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vector"))
sys.path.insert(0, str(HERE))
import composite as C   # noqa: E402  (this lane)
import credits as CR    # noqa: E402
import limbparts as LP  # noqa: E402  (vector lane, read only)
import pictures as P    # noqa: E402
import rules as RU      # noqa: E402
import tokens as K      # noqa: E402

Image.MAX_IMAGE_PIXELS = None
ROOT = C.ROOT
W, H, FPS = C.W, C.H, C.FPS
SHOT = 24
SPEC_PATH = HERE / "shots" / "shot-24.json"
ALLOWED_OPS = ["crop", "resample"]
MIN_WINDOW = 3840                 # a window narrower than this would enlarge a source pixel at 3840 delivery
PHONE_CAP_MIN = C.PHONE_CAP_MIN   # 6 px at 390 px wide, credit role
CLEAR = 24                        # px: the inset and the caption keep this far from the photograph's visible band
INSET_FILL = 1.0                  # alpha of the inset's panel: an opaque dark ground, so it reads as a separate drawn panel (revision 2)
VISIBLE_FLOOR = C.VISIBLE_FLOOR   # relative luminance 6/255: the visible edge, as the plate rules
ENDORSE = re.compile(r"endorse|approved by nasa|sponsored by|in partnership with|official nasa|nasa logo|meatball|nasa worm|insignia|logotype", re.I)
COMPASS = re.compile(r"\b(north|south|east|west|eastern|western)\b", re.I)


class PhotoError(RuntimeError):
    pass


# ------------------------------------------------------------------ spec

def load_raw() -> dict:
    return json.loads(SPEC_PATH.read_text(encoding="utf-8"))


def load(timing_path: Path = C.TIMING) -> dict:
    raw = load_raw()
    if Path(timing_path) == C.TIMING and C.sha256(timing_path) != C.TIMING_SHA256:
        raise PhotoError("timing-v5.json does not match its pinned hash")
    timing = C.RT.load_timing(timing_path)
    s = RU.retime_spec(raw, timing, C.sha256(timing_path), Path(timing_path).name)
    for k in ("photo", "caption", "inset", "kind", "notes"):
        s[k] = raw[k]
    return s


def cue(spec, action) -> float:
    return C.cue_time(spec, action)


# ------------------------------------------------------------------ the photograph layer: crop and resample only

def window_box(spec: dict, i: int, nf: int | None = None) -> tuple:
    """The crop box (x0, y0, x1, y1) in source pixels for frame i: a 16:9 window of constant size moved right at a constant rate."""
    ph = spec["photo"]["window"]
    nf = nf or int(spec["frames"])
    w = float(ph["w"])
    x0 = ph["x0"] + ph["drift_px"] * (i / max(nf - 1, 1))
    return (round(x0, 6), float(ph["y0"]), round(x0 + w, 6), float(ph["y0"]) + w * 9 / 16)


@lru_cache(maxsize=2)
def _source(path: str):
    im = Image.open(path)
    im.load()
    return im


def source_image(spec: dict):
    return _source(str(ROOT / spec["photo"]["source"]))


def photo_layer(spec: dict, i: int, size=(W, H)) -> np.ndarray:
    """The photograph for frame i, at `size`: Lanczos resampling of the window, nothing else."""
    return np.asarray(source_image(spec).resize(size, Image.LANCZOS, box=window_box(spec, i)), dtype=np.uint8)


# ------------------------------------------------------------------ overlays

S2 = 2                      # overlays are drawn at 2x (3840 x 2160); the 1080 frame reduces them, the 4K still uses them as drawn


def _prim(key, text, role, xy, colour, alpha=1.0, **kw):
    return {"k": "text", "key": key, "text": text, "shown": text, "role": role, "xy": tuple(map(float, xy)), "colour": colour,
            "alpha": float(alpha), **kw}


def ease_in(t: float, tc: float) -> float:
    return P.ease((t - (tc - RU.LEAD)) / RU.RUN)


def clock_progress(spec: dict, t: float) -> float:
    a, b = cue(spec, "come"), cue(spec, "year")
    return min(max((t - a) / (b - a), 0.0), 1.0)


def geometry(spec: dict) -> dict:
    """Every placed thing of the shot, in 1080 px: the text prims of one frame time are made from this."""
    ins = spec["inset"]
    lx, ly = ins["lat_xy"]
    L = LP.lat_layout(int(ins["lat_width"]), True)
    box = (lx + L["box"][0], ly + L["box"][1], lx + L["box"][2], ly + L["box"][3])
    n_y = box[1] + L["strip"] / 2
    s_y = box[3] - L["strip"] / 2
    return {"layout": L, "latbox": box, "n_y": n_y, "s_y": s_y, "bx": box[2] + 18 * L["k"],
            "mid": (box[1] + box[3]) / 2}


def static_prims(spec: dict) -> list:
    """Text primitives that stand on every frame from frame 0: the tag, the caption and the inset's heading. Revision 2 (review S24-01):
    the inset holds only its heading, a latitude-band glyph with no text, 'sets in the east' and the year clock labelled 'a year'; no
    leader, bracket or polar note."""
    ins, cap = spec["inset"], spec["caption"]
    out = []
    tagp = dict(P.tag({"strings": {}, "case_tag": spec["case_tag"]}), plate=P.tag_box({"strings": {}, "case_tag": spec["case_tag"]}))
    out.append(tagp)
    for ln, y in zip(cap["lines"], cap["baselines"]):
        out.append(_prim("caption", ln, cap["role"], (cap["x"], y), K.INK, 1.0, part="caption"))
    out.append(_prim("heading", ins["heading"], "credit", (ins["box"][0] + 20, ins["heading_baseline"]), K.INK2, 1.0, part="inset"))
    return out


def dynamic_prims(spec: dict, t: float) -> list:
    """'sets in the east' starts its fade at frame 0 and is whole after sets_fade_s (before the word 'east' ends); 'a year' arrives with
    the clock."""
    ins = spec["inset"]
    out = []
    a = P.ease(t / float(ins["sets_fade_s"]))
    out.append(_prim("sets", ins["sets_label"], "credit", ins["sets_xy"], K.INK, a, part="inset"))
    out.append(_prim("year", ins["year_label"], "credit", ins["year_xy"], K.INK, ease_in(t, cue(spec, "come")), part="inset"))
    return out


def clock_state(spec: dict, t: float) -> dict:
    return {"alpha": ease_in(t, cue(spec, "come")), "progress": clock_progress(spec, t), "size": int(spec["inset"]["clock"]["size"]),
            "xy": tuple(spec["inset"]["clock"]["xy"])}


def frame_prims(spec: dict, i: int) -> list:
    t = i / FPS
    return static_prims(spec) + dynamic_prims(spec, t)


@lru_cache(maxsize=4)
def _static_canvas(spec_key: str):
    spec = _SPEC[spec_key]
    return _canvas(spec, static_prims(spec), with_text=True, tile=True), _canvas(spec, [], with_text=False, tile=True)


_SPEC: dict = {}


def _canvas(spec: dict, prims: list, with_text: bool, tile: bool) -> Image.Image:
    """The static overlay at 2x (straight-alpha RGBA): the inset's panel, the latitude box, then the marks of `prims`."""
    cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
    ins = spec["inset"]
    from PIL import ImageDraw
    d = ImageDraw.Draw(cv, "RGBA")
    x0, y0, x1, y1 = [v * S2 for v in ins["box"]]
    d.rounded_rectangle([x0, y0, x1, y1], radius=12 * S2, fill=P.hexrgb(K.PANEL) + (int(255 * INSET_FILL),),
                        outline=P.hexrgb(K.LINE) + (255,), width=3 * S2)
    if tile:
        tl = Image.fromarray(LP.lat_inset(int(ins["lat_width"]), 1.0, 0.0, 0.0, True), "RGBA")
        tl = tl.resize((tl.width * S2, tl.height * S2), Image.LANCZOS)
        cv.alpha_composite(tl, dest=(int(ins["lat_xy"][0] * S2), int(ins["lat_xy"][1] * S2)))
    if prims:
        lay = P.Layer()
        for p in prims:
            lay.draw(p)
        cv.alpha_composite(lay.marks)
        cv.alpha_composite(lay.hud)
    return cv


def overlay_canvas(spec: dict, i: int) -> Image.Image:
    """The whole overlay of frame i at 2x, straight alpha."""
    key = "24"
    _SPEC[key] = spec
    base, _ = _static_canvas(key)
    cv = base.copy()
    t = i / FPS
    lay = P.Layer()
    for p in dynamic_prims(spec, t):
        lay.draw(p)
    cv.alpha_composite(lay.marks)
    cs = clock_state(spec, t)
    if cs["alpha"] > 0.003:
        ck = Image.fromarray(LP.year_clock(cs["size"], cs["progress"], cs["alpha"]), "RGBA")
        ck = ck.resize((ck.width * S2, ck.height * S2), Image.LANCZOS)
        cv.alpha_composite(ck, dest=(int(cs["xy"][0] * S2), int(cs["xy"][1] * S2)))
    return cv


def premult(cv: Image.Image) -> tuple:
    a = np.asarray(cv, dtype=np.float32) / 255.0
    return a[..., :3] * a[..., 3:4], a[..., 3]


def composite_over(photo: np.ndarray, cv: Image.Image, reduce: int) -> tuple:
    """photo (uint8) under the overlay: (frame uint8, alpha float at the frame's size). reduce=2 averages the 2x overlay down."""
    pm, a = premult(cv)
    if reduce == 2:
        pm = pm.reshape(H, 2, W, 2, 3).mean(axis=(1, 3))
        a = a.reshape(H, 2, W, 2).mean(axis=(1, 3))
    out = photo.astype(np.float32) * (1.0 - a[..., None]) + pm * 255.0
    return np.clip(np.rint(out), 0, 255).astype(np.uint8), a


def render_frame(spec: dict, i: int, want_alpha: bool = False):
    ph = photo_layer(spec, i)
    fr, a = composite_over(ph, overlay_canvas(spec, i), 2)
    return (fr, a, ph) if want_alpha else fr


def render_still_4k(spec: dict, i: int = 0) -> np.ndarray:
    ph = photo_layer(spec, i, (2 * W, 2 * H))
    fr, _ = composite_over(ph, overlay_canvas(spec, i), 1)
    return fr


# ------------------------------------------------------------------ rules

def _lin(a: np.ndarray) -> np.ndarray:
    a = a.astype(np.float32) / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def luminance(rgb: np.ndarray) -> np.ndarray:
    return _lin(rgb) @ C.LUMA


def band_extent(photo: np.ndarray, x0: int, x1: int) -> tuple:
    """(top, bottom) rows of the photograph's visible band (relative luminance at or above the visible floor) over columns x0..x1."""
    vis = luminance(photo[:, x0:x1]) >= VISIBLE_FLOOR
    rows = np.where(vis.any(axis=1))[0]
    return (int(rows.min()), int(rows.max())) if len(rows) else (H, 0)


def _inside(b, box, tol=0.0) -> bool:
    return b[0] >= box[0] - tol and b[1] >= box[1] - tol and b[2] <= box[2] + tol and b[3] <= box[3] + tol


def _overlap(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def spec_problems(spec: dict) -> list:
    out = []
    ph = spec["photo"]
    if list(ph.get("ops", [])) != ALLOWED_OPS:
        out.append(f"photo ops are {ph.get('ops')}: only {ALLOWED_OPS} may touch the photograph (no grade, gain, sharpening, denoise, "
                   "deblock, dither, grain, shadow, bloom or generated pixel)")
    if ph.get("resample") != "lanczos":
        out.append(f"photo resample is {ph.get('resample')!r}: Lanczos only")
    extra = set(ph) - {"source", "sha256", "size", "ops", "resample", "window"}
    if extra:
        out.append(f"photo has unknown fields {sorted(extra)}: a field that could process the picture is refused")
    src = ROOT / ph["source"]
    if not src.exists():
        return out + [f"source {ph['source']} is missing"]
    sha = C.sha256(src)
    if sha != ph["sha256"]:
        out.append(f"source sha256 is {sha}, the spec has {ph['sha256']}")
    w = ph["window"]
    nf = int(spec["frames"])
    boxes = [window_box(spec, i, nf) for i in range(nf)]
    sw, sh = ph["size"]
    for i in (0, nf - 1):
        b = boxes[i]
        if b[0] < 0 or b[1] < 0 or b[2] > sw or b[3] > sh:
            out.append(f"frame {i}: the window {b} leaves the source ({sw} x {sh})")
    if w["w"] < MIN_WINDOW:
        out.append(f"window {w['w']} px is narrower than {MIN_WINDOW}: a source pixel would be enlarged at 3840 delivery "
                   f"(scale {3840 / w['w']:.3f})")
    if abs(w["w"] * 9 / 16 - round(w["w"] * 9 / 16)) > 1e-9:
        out.append("the window is not 16:9 on whole source pixels")
    if Image.open(src).size != tuple(ph["size"]):
        out.append(f"source size is {Image.open(src).size}, the spec has {ph['size']}")
    # the credit record, keyed to the source and the crop boxes
    out += CR.photo_credit_problems(ph["sha256"], {"first": boxes[0], "last": boxes[-1]}, spec["caption"]["text"])
    return out


def caption_problems(spec: dict, frames=None) -> list:
    out = []
    cap = spec["caption"]
    if cap["text"] != CR.PHOTO_CAPTION:
        out.append(f"caption text is {cap['text']!r}, not the owner's wording")
    if " ".join(cap["lines"]) != cap["text"]:
        out.append(f"caption lines join to {' '.join(cap['lines'])!r}, not the caption")
    if cap.get("role") != "credit" or P.CAP[cap["role"]] < P.CAP["credit"]:
        out.append("the caption is set at least at the look spec's source and credit size (role credit, 32 px cap)")
    if P.cap_px(cap["role"]) < PHONE_CAP_MIN:
        out.append(f"caption cap height {P.cap_px(cap['role']):.1f} px is under {PHONE_CAP_MIN}: it would be under 6 px at 390 px wide")
    n = int(spec["frames"])
    for i in (frames if frames is not None else range(n)):
        pr = [p for p in frame_prims(spec, i) if p.get("part") == "caption"]
        if [p["shown"] for p in pr] != cap["lines"] or any(p["alpha"] < 0.999 for p in pr):
            out.append(f"frame {i}: the caption is not whole at full alpha")
            break
        for p in pr:
            b = P.text_box(p)
            if not _inside(b, (P.SAFE[0], P.SAFE[1], P.SAFE[2], P.SAFE[3])):
                out.append(f"frame {i}: caption line {p['shown']!r} {tuple(round(v) for v in b)} is outside title-safe {P.SAFE}")
            if b[3] > C.CAPTION_TOP - CLEAR:
                out.append(f"frame {i}: caption line bottom {b[3]:.0f} is within {CLEAR} px of the subtitle zone (row {C.CAPTION_TOP})")
        if i > 0:
            break                                  # the caption is static: frames 0 and 1 stand for all, the all-frame test is in the tests
    return out


def inset_problems(spec: dict, frames=None) -> list:
    """Everything hypothetical is inside the inset; nothing points into the photograph; nothing inside crosses the box edge."""
    out = []
    ins = spec["inset"]
    box = tuple(ins["box"])
    if ins["heading"] != "schematic: a stopped Earth":
        out.append(f"the inset's mark is {ins['heading']!r}, not 'schematic: a stopped Earth'")
    n = int(spec["frames"])
    for i in (frames if frames is not None else range(n)):
        for p in frame_prims(spec, i):
            if p.get("part") == "caption" or p.get("key") == "case_tag":
                continue
            if p["k"] == "text":
                b = P.text_box(p)
                if p["alpha"] >= RU.VISIBLE and not _inside(b, box):
                    out.append(f"frame {i}: label {p['shown']!r} {tuple(round(v) for v in b)} is outside the inset {box}")
            else:
                b = P.prim_box(p)
                if not _inside(b, box):
                    out.append(f"frame {i}: line/leader {tuple(round(v) for v in b)} leaves the inset {box} (nothing points into the photograph)")
        cs = clock_state(spec, i / FPS)
        cb = (cs["xy"][0], cs["xy"][1], cs["xy"][0] + cs["size"], cs["xy"][1] + cs["size"])
        if not _inside(cb, box):
            out.append(f"frame {i}: the year clock {cb} is outside the inset {box}")
        if out:
            break
    cb = (ins["lat_xy"][0], ins["lat_xy"][1], ins["lat_xy"][0] + 2 + 0, ins["lat_xy"][1])
    g = geometry(spec)
    if not _inside(g["latbox"], box):
        out.append("the latitude box is outside the inset")
    shown = sorted(p["shown"] for p in frame_prims(spec, int(spec["frames"]) - 1) if p["k"] == "text" and p.get("part") == "inset")
    if shown != sorted([ins["heading"], "sets in the east", "a year"]):
        out.append(f"the inset's text is {shown}: only the heading, 'sets in the east' and 'a year' (revision 2)")
    if any(p["k"] != "text" and p.get("part") == "inset" for p in frame_prims(spec, 0)):
        out.append("the inset carries a line, bracket or leader: only the heading, the glyph, the label and the clock")
    f0 = {p["key"]: p["alpha"] for p in frame_prims(spec, 0) if p["k"] == "text"}
    if f0.get("case_tag", 1.0) < 0.999 or f0.get("caption", 0) < 0.999 or f0.get("heading", 0) < 0.999:
        out.append("the tag, the caption and the heading are not at full strength on frame 0")
    if frame_prims(spec, 1) and {p["key"]: p["alpha"] for p in frame_prims(spec, 1) if p["k"] == "text"}["sets"] <= 0.0:
        out.append("'sets in the east' has not started to fade by frame 1 (it starts at frame 0)")
    if {p["key"]: p["alpha"] for p in frame_prims(spec, 12) if p["k"] == "text"}["sets"] < 0.999:
        out.append("'sets in the east' is not whole by frame 12, before the word 'east' ends")
    for p in static_prims(spec):
        if p["k"] == "text" and p.get("part") == "inset" and p["role"] != "credit":
            out.append(f"inset text {p['shown']!r} is not in the credit role")
    # compass words and forbidden wording: only inside the inset, and never the two strings of the old plate shot
    texts = [p["shown"] for p in static_prims(spec) + dynamic_prims(spec, 0.0) if p["k"] == "text"]
    for p in static_prims(spec) + dynamic_prims(spec, 0.0):
        if p["k"] == "text" and p.get("part") != "inset" and COMPASS.search(p["shown"]) and p.get("key") != "case_tag":
            out.append(f"{p['shown']!r} names a compass direction outside the inset (nothing on the photograph names one)")
    for s in texts + [spec["caption"]["text"]]:
        if ENDORSE.search(s):
            out.append(f"{s!r} suggests NASA's endorsement or shows an insignia")
        for bad in CR.PHOTO_RECORD[spec["photo"]["sha256"]]["forbidden_on_shot"]:
            if bad.lower() in s.lower():
                out.append(f"{s!r} is not allowed on this shot ({bad!r})")
    return out


def tag_problems(spec: dict) -> list:
    """The corner tag names the subject of the picture: a photograph of today's rotating Earth is tagged 'Today'. The case is carried
    inside the inset by its mark. Nothing outside the inset box says 'Case 3', 'stopped', 'sets in the east' or 'a year'."""
    out = []
    if spec["case_tag"] != "Today":
        out.append(f"the corner tag is {spec['case_tag']!r}: a photograph of today's rotating Earth is tagged 'Today'")
    box = tuple(spec["inset"]["box"])
    words = ("case 3", "stopped", "sets in the east", "a year")
    for i in (0, int(spec["frames"]) - 1):
        for p in frame_prims(spec, i):
            if p["k"] != "text":
                continue
            txt = (p["shown"] + " " + spec["case_tag"] if p.get("key") == "case_tag" else p["shown"]).lower()
            if p.get("key") == "case_tag":
                txt = spec["case_tag"].lower()
            if any(w in txt for w in words) and not _inside(P.text_box(p), box):
                out.append(f"frame {i}: {p['shown']!r} lies outside the inset and names the stopped Earth")
    return out


def clearance_problems(spec: dict, frames=None) -> list:
    """The inset and the caption keep CLEAR px from the photograph's visible band on every frame; the inset covers neither the band
    nor the caption; the clock lap completes on the 'year' cue."""
    out = []
    ins = spec["inset"]
    box = tuple(ins["box"])
    cap_boxes = [P.text_box(p) for p in static_prims(spec) if p.get("part") == "caption"]
    if any(_overlap(box, b) for b in cap_boxes):
        out.append("the inset covers the caption")
    tb = P.tag_box({"strings": {}, "case_tag": spec["case_tag"]})
    if _overlap(box, tb):
        out.append("the inset covers the case tag")
    n = int(spec["frames"])
    for i in (frames if frames is not None else range(n)):
        ph = photo_layer(spec, i)
        top, bot = band_extent(ph, int(box[0]), int(box[2]))
        if box[3] > top - CLEAR:
            out.append(f"frame {i}: the inset's lower edge {box[3]:.0f} is {top - box[3]:.0f} px from the band's top ({top}); {CLEAR} required")
            break
        ctop, cbot = band_extent(ph, int(min(b[0] for b in cap_boxes)), int(max(b[2] for b in cap_boxes)))
        if min(b[1] for b in cap_boxes) < cbot + CLEAR:
            out.append(f"frame {i}: the caption is {min(b[1] for b in cap_boxes) - cbot:.0f} px under the band; {CLEAR} required")
            break
    return out


def contrast_problems(spec: dict, frames=(0, 40, 87)) -> list:
    """WCAG contrast of each text against the brightest 1 per cent of what lies under it (the photograph and the inset's panel,
    without the text), 4.5 or more."""
    out = []
    for i in frames:
        i = min(i, int(spec["frames"]) - 1)
        ph = photo_layer(spec, i)
        _SPEC["24"] = spec
        _, notext = _static_canvas("24")
        under, _ = composite_over(ph, notext, 2)
        lum = luminance(under)
        for p in frame_prims(spec, i):
            if p["k"] != "text" or p["alpha"] < 0.999 or p.get("key") == "case_tag":
                continue
            b = P.text_box(p)
            x0, y0, x1, y1 = [int(v) for v in (b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6)]
            bg = float(np.percentile(lum[max(0, y0):y1, max(0, x0):x1], 99))
            fg = float(C.rel_lum(np.array(P.hexrgb(p["colour"]), np.float32)[None])[0])
            ratio = (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)
            if ratio < C.CONTRAST_MIN:
                out.append(f"frame {i}: {p['shown']!r} contrast {ratio:.2f} is under {C.CONTRAST_MIN}")
    return out


def timing_problems(spec: dict) -> list:
    out = []
    ts = [float(c["t"]) for c in spec["cues"]]
    if int(spec["frames"]) != 88:
        out.append(f"{spec['frames']} frames, timing v5 gives 88")
    if any(b - a < RU.EVENT_GAP - 1e-9 for a, b in zip(ts, ts[1:])):
        out.append("two arrivals closer than 0.4 s")
    if cue(spec, "year") <= cue(spec, "come"):
        out.append("the year clock completes before it appears")
    cs = clock_state(spec, cue(spec, "year"))
    if abs(cs["progress"] - 1.0) > 1e-9 or abs(clock_state(spec, cue(spec, "come"))["progress"]) > 1e-9:
        out.append("the year clock does not run one whole lap from 'come' to 'year'")
    for c in spec["cues"]:
        if c.get("word_t") is not None and c["t"] > c["word_t"] + RU.FRAME_TOL:
            out.append(f"cue {c['action']} is later than its word")
    return out


def words_on_screen(spec: dict, i: int | None = None) -> int:
    """Words of every text on screen at its fullest (frame i, default the last), counting each space-separated token that has a letter or
    a digit (the dash is not a word)."""
    i = int(spec["frames"]) - 1 if i is None else i
    n = 0
    for p in frame_prims(spec, i):
        if p["k"] == "text" and p["alpha"] >= RU.VISIBLE:
            txt = spec["case_tag"] if p.get("key") == "case_tag" else p["shown"]
            n += sum(1 for w in txt.split() if re.search(r"\w", w))
    return n


WORD_CEILING = 28          # revision 2: about 26 words on screen (the review found 38 too many for 3.67 s)


def row_report(spec: dict) -> dict:
    """Text rows on screen. By baseline (every baseline counts) and by the lane's convention (the inset counts as the three rows of
    the cut-away inset: heading and its labels are one bounded unit)."""
    ys = sorted({round(float(p["xy"][1]), 1) for p in frame_prims(spec, int(spec["frames"]) - 1) if p["k"] == "text" and p["key"] != "case_tag"})
    caption_rows = len(spec["caption"]["baselines"])
    return {"baselines": len(ys), "convention": caption_rows + 3}


def check(spec: dict, frames=None) -> list:
    out = spec_problems(spec)
    if out and any("missing" in p for p in out):
        return out
    out += caption_problems(spec, frames) + inset_problems(spec, frames) + clearance_problems(spec, frames) + tag_problems(spec) + contrast_problems(spec) \
        + timing_problems(spec)
    if words_on_screen(spec) > WORD_CEILING:
        out.append(f"{words_on_screen(spec)} words on screen (at most {WORD_CEILING})")
    if row_report(spec)["convention"] > RU.MAX_LINES:
        out.append(f"{row_report(spec)['convention']} text rows (at most {RU.MAX_LINES})")
    return out


# ------------------------------------------------------------------ integrity and measures

def integrity(spec: dict, frames=None, dilate: int = 0) -> dict:
    """Composited frames (before encoding) against the photograph rebuilt from the source by the recorded crop and resample: the
    number of pixels that differ where the overlay's alpha is zero, and the largest difference."""
    bad = 0
    maxd = 0
    npx = 0
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        fr, a, ph = render_frame(spec, i, True)
        rebuilt = photo_layer(spec, i)
        free = a <= 0.0
        d = np.abs(fr.astype(np.int16) - rebuilt.astype(np.int16)).max(axis=2)
        bad += int(((d > 0) & free).sum())
        maxd = max(maxd, int(d[free].max()) if free.any() else 0)
        npx += int(free.sum())
    return {"frames": len(list(frames)) if frames is not None else int(spec["frames"]), "free_pixels": npx, "differing_pixels": bad, "max_diff": maxd}


def decode(path: Path) -> np.ndarray:
    """All frames of the encoded clip as RGB 8-bit (limited range bt709 to full range)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf",
                        "scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 3)


def build(spec: dict, out_dir: Path) -> dict:
    errs = check(spec)
    if errs:
        raise PhotoError("; ".join(errs[:6]))
    out_dir.mkdir(parents=True, exist_ok=True)
    nf = int(spec["frames"])
    path = out_dir / "shot-24.mov"
    t0 = time.time()
    import hashlib
    records = []

    def frames():
        for i in range(nf):
            fr, a, _ = render_frame(spec, i, True)
            rebuilt = photo_layer(spec, i)
            free = a <= 0.0
            d = np.abs(fr.astype(np.int16) - rebuilt.astype(np.int16)).max(axis=2)
            records.append({"frame": i, "composite_sha256": hashlib.sha256(fr.tobytes()).hexdigest(),
                            "photograph_region_sha256": hashlib.sha256(rebuilt[free].tobytes()).hexdigest(),
                            "composite_region_sha256": hashlib.sha256(fr[free].tobytes()).hexdigest(),
                            "free_pixels": int(free.sum()), "differing_pixels": int(((d > 0) & free).sum())})
            yield fr
    C.encode_frames(frames(), nf, path, C.DEFAULT_ENCODER)
    tag = C.tag_colr_range(path)
    wall = time.time() - t0
    m = {"shot": 24, "clip": str(path), "clip_sha256": C.sha256(path), "frames": nf, "fps": FPS, "size": [W, H],
         "wall_seconds": round(wall, 1),
         "source": {"path": spec["photo"]["source"], "sha256": spec["photo"]["sha256"], "size": spec["photo"]["size"]},
         "crop_boxes": {"first": window_box(spec, 0), "last": window_box(spec, nf - 1)},
         "photo_ops": spec["photo"]["ops"], "resample": spec["photo"]["resample"],
         "spec": {"path": str(SPEC_PATH.relative_to(ROOT)), "sha256": C.sha256(SPEC_PATH)},
         "timing": {"path": str(Path(C.TIMING).relative_to(ROOT)), "sha256": C.sha256(C.TIMING)},
         "cues": [{"action": c["action"], "t": c["t"], "word_t": c.get("word_t")} for c in spec["cues"]],
         "caption": spec["caption"]["text"],
         "credit_record": {"id": CR.PHOTO_RECORD[spec["photo"]["sha256"]]["id"],
                           "credits_and_description": CR.PHOTO_RECORD[spec["photo"]["sha256"]]["credits_and_description"]},
         "encoder": {"name": C.DEFAULT_ENCODER, "colour_atom": tag, "colour_probe": C.probe_colour(path)},
         "code": C.code_revision()}
    m["frame_records"] = {"count": len(records), "all_equal_away_from_overlays": all(r["differing_pixels"] == 0 for r in records),
                          "differing_pixels_total": sum(r["differing_pixels"] for r in records),
                          "words_on_screen": words_on_screen(spec), "rows": row_report(spec)}
    (out_dir / "shot-24.frame-records.json").write_text(json.dumps(records, indent=1) + "\n", encoding="utf-8")
    (out_dir / "shot-24.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--still4k", type=Path)
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--integrity", action="store_true")
    a = ap.parse_args(argv)
    if a.shot != SHOT:
        print("photo.py builds shot 24 only")
        return 2
    spec = load()
    if a.check:
        errs = check(spec)
        for e in errs:
            print("photo check:", e)
        print(f"shot 24: {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    if a.integrity:
        print(json.dumps(integrity(spec)))
        return 0
    if a.still4k:
        a.still4k.mkdir(parents=True, exist_ok=True)
        p = a.still4k / f"shot-24-f{a.frame:04d}-3840.png"
        Image.fromarray(render_still_4k(spec, a.frame)).save(p)
        print(p)
        return 0
    if a.out:
        print(json.dumps(build(spec, a.out)))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
