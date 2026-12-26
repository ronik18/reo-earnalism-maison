#!/usr/bin/env python3
"""Shot 24 on the NASA photograph (owner approval of 18 December 2026; amendment 7 revision 2, item 2).

  photo.py 24 --check                     spec, source hash, crop and resample only, caption, inset, record, clearance; exits 1 on any problem
  photo.py 24 --out DIR                   DIR/shot-24.mov (ProRes 422 HQ, bits_per_mb 8000, 1920 x 1080, 24 fps, timing-v5 frame count),
                                          the lossless PNG frames and their hashes, a 390 px copy, manifest, integrity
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


# The encode of shots 24 (revision 4) and 34 (revision 2b): the lane's ProRes 422 HQ entry with -bits_per_mb 8000, the setting that
# closed the encode defect beside text on shots 23 and 56 (root, 18 December 2026; review R24-01). Same profile, pixel format and tags.
ENCODER_PHOTO = "prores-hq-bpm8000"


def code_read(extra=()) -> dict:
    """sha256 of every file under the repository that this process has loaded as code (each module of the lane, the vector lane and
    the rules), and of `extra` data files: named in a build's manifest so the build can be re-derived from exactly what it read."""
    files = set()
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None)
        if f:
            fp = Path(f).resolve()
            if ROOT in fp.parents:
                files.add(fp)
    files |= {Path(e).resolve() for e in extra if Path(e).exists()}
    return {"git_head": C.code_revision()["git_head"], "note": "sha256 of each file as read by this build; nothing was edited between the build and the hand-back",
            "files": {str(f.relative_to(ROOT)): C.sha256(f) for f in sorted(files)}}


def write_390(pattern: str, out: Path) -> Path:
    """The 390 px wide review copy of a shot, from its lossless PNG frames (Lanczos, BT.709, H.264 crf 16)."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "1", "-framerate", str(FPS), "-i", pattern,
                    "-vf", "scale=390:-2:flags=lanczos,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int",
                    *C.BT709, "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart",
                    str(out)], check=True)
    return out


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
    for k in ("tag_xy", "corner_tag"):
        if k in raw:
            s[k] = raw[k]
    return s


def cue(spec, action) -> float:
    return C.cue_time(spec, action)


# ------------------------------------------------------------------ the photograph layer: crop and resample only

def window_box(spec: dict, i: int, nf: int | None = None) -> tuple:
    """The crop box (x0, y0, x1, y1) in source pixels for frame i: a 16:9 window of constant size moved at a constant rate (right for a
    positive drift_px, left for a negative one)."""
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


def globe_box(spec: dict) -> tuple:
    """The globe's tile (the disc is centred in a (diameter + 4) square), in 1080 px."""
    g = spec["inset"]["globe"]
    x, y = g["xy"]
    return (x, y, x + g["diameter"] + 4, y + g["diameter"] + 4)


def tag_prim(spec: dict) -> dict:
    """The corner tag with its plate, at the lane's corner or, for a spec that names "tag_xy", with its box's top-left there."""
    t = {"strings": {}, "case_tag": spec["case_tag"]}
    p, box = dict(P.tag(t)), P.tag_box(t)
    x, y = spec.get("tag_xy", P.TAG_XY)
    dx, dy = x - P.TAG_XY[0], y - P.TAG_XY[1]
    p["xy"] = (p["xy"][0] + dx, p["xy"][1] + dy)
    p["plate"] = (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)
    return p


def static_prims(spec: dict) -> list:
    """Text primitives that stand on every frame from frame 0: the tag, the caption and the inset's heading. Revision 2 (review S24-01):
    the inset holds only its heading, a latitude-band glyph with no text, 'sets in the east' and the year clock labelled 'a year'; no
    leader, bracket or polar note."""
    ins, cap = spec["inset"], spec["caption"]
    out = []
    if spec.get("corner_tag", True):           # contract v7 draft: shot 24 carries no corner tag
        out.append(tag_prim(spec))
    for ln, y in zip(cap["lines"], cap["baselines"]):
        out.append(_prim("caption", ln, cap["role"], (cap["x"], y), K.INK, 1.0, part="caption"))
    out.append(_prim("heading", ins["heading"], "credit", (ins["box"][0] + 20, ins["heading_baseline"]), K.INK, 1.0, part="inset"))
    return out


def dynamic_prims(spec: dict, t: float) -> list:
    """'sets in the east' is whole from frame 0 (revision 3: no fade); 'a year' arrives with
    the clock."""
    ins = spec["inset"]
    out = []
    out.append(_prim("sets", ins["sets_label"], "credit", ins["sets_xy"], K.INK, 1.0, part="inset"))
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
        g = ins["globe"]
        tl = Image.fromarray(LP.lat_globe(int(g["diameter"]) * S2, 1.0, float(g["tilt_deg"])), "RGBA")     # drawn at 2x, not enlarged from 1x
        cv.alpha_composite(tl, dest=(int(g["xy"][0] * S2), int(g["xy"][1] * S2)))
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
    if not _inside(globe_box(spec), box):
        out.append("the globe is outside the inset")
    if ins["globe"]["diameter"] < 150 or ins["globe"]["diameter"] > 190:
        out.append("the globe's diameter is 150 to 190 px (it must read at 390 px wide)")
    shown = sorted(p["shown"] for p in frame_prims(spec, int(spec["frames"]) - 1) if p["k"] == "text" and p.get("part") == "inset")
    if shown != sorted([ins["heading"], "sets in the east", "a year"]):
        out.append(f"the inset's text is {shown}: only the heading, 'sets in the east' and 'a year' (revision 2)")
    if any(p["k"] != "text" and p.get("part") == "inset" for p in frame_prims(spec, 0)):
        out.append("the inset carries a line, bracket or leader: only the heading, the glyph, the label and the clock")
    f0 = {p["key"]: p["alpha"] for p in frame_prims(spec, 0) if p["k"] == "text"}
    if f0.get("case_tag", 1.0) < 0.999 or f0.get("caption", 0) < 0.999 or f0.get("heading", 0) < 0.999:
        out.append("the tag, the caption and the heading are not at full strength on frame 0")
    if f0.get("sets", 0) < 0.999:
        out.append("'sets in the east' is not whole on frame 0 (revision 3: no fade)")
    ink = {p["key"]: p["colour"] for p in frame_prims(spec, 0) if p["k"] == "text"}
    if C.rel_lum(np.array(P.hexrgb(ink["heading"]), np.float32)[None] / 255.0)[0] < C.rel_lum(np.array(P.hexrgb(ink["sets"]), np.float32)[None] / 255.0)[0] - 1e-9:
        out.append("the heading is dimmer than 'sets in the east'")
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
    if spec.get("corner_tag", True) and spec["case_tag"] != "Today":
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
    tagged = spec.get("corner_tag", True)
    tb = tag_prim(spec)["plate"] if tagged else None
    if tagged and _overlap(box, tb):
        out.append("the inset covers the case tag")
    moved = tagged and "tag_xy" in spec
    if moved:
        if not _inside(tb, P.SAFE):
            out.append(f"the case tag {tb} is outside title-safe {P.SAFE}")
        if any(_overlap((b[0] - P.TAG_CLEAR, b[1] - P.TAG_CLEAR, b[2] + P.TAG_CLEAR, b[3] + P.TAG_CLEAR), tb) for b in cap_boxes):
            out.append(f"the caption is within {P.TAG_CLEAR} px of the corner tag")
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
        if moved:
            ttop, tbot = band_extent(ph, int(tb[0]), int(math.ceil(tb[2])))
            if tb[1] < tbot + CLEAR and tb[3] > ttop - CLEAR:
                out.append(f"frame {i}: the case tag {tb} is within {CLEAR} px of the band (rows {ttop} to {tbot})")
                break
    return out


def label_contrast(colour: str, under_lum: np.ndarray) -> float:
    """WCAG contrast of a label colour (hex, 0..255 channels) against the brightest 1 per cent of the relative luminance (0..1) behind it.
    The colour is scaled to 0..1 before rel_lum (it was passed unscaled, so the contrast gates of shots 24 and 34 could never fail). Same
    arithmetic as limbshots.label_contrast, which this module cannot import (limbshots imports this module)."""
    fg = float(C.rel_lum(np.array(P.hexrgb(colour), np.float32)[None] / 255.0)[0])
    bg = float(np.percentile(under_lum, 99))
    return (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)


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
            ratio = label_contrast(p["colour"], lum[max(0, y0):y1, max(0, x0):x1])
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
    import limbshots as L                      # the lane's legal-range rule; imported here, it imports this module
    records, lines = [], []
    fdir = out_dir / "frames"                  # revision 4: the lossless frames are kept, so pixel identity can be re-derived
    fdir.mkdir(parents=True, exist_ok=True)
    for i in range(nf):
        fr, a, _ = render_frame(spec, i, True)
        rebuilt = photo_layer(spec, i)
        free = a <= 0.0
        bad = L.pre_encode_black_problems(fr, ~free)
        if bad:
            raise PhotoError(f"frame {i}: {bad[0]}")
        d = np.abs(fr.astype(np.int16) - rebuilt.astype(np.int16)).max(axis=2)
        pth = fdir / f"shot-24-f{i:04d}.png"
        Image.fromarray(fr).save(pth, compress_level=3)
        if not np.array_equal(np.asarray(Image.open(pth).convert("RGB")), fr):
            raise PhotoError(f"frame {i}: the PNG does not read back equal")
        fsha = C.sha256(pth)
        lines.append(f"{fsha}  {pth.name}")
        records.append({"frame": i, "png": pth.name, "png_sha256": fsha, "composite_sha256": hashlib.sha256(fr.tobytes()).hexdigest(),
                        "crop_box": list(window_box(spec, i)),
                        "photograph_region_sha256": hashlib.sha256(rebuilt[free].tobytes()).hexdigest(),
                        "composite_region_sha256": hashlib.sha256(fr[free].tobytes()).hexdigest(),
                        "free_pixels": int(free.sum()), "differing_pixels": int(((d > 0) & free).sum())})
    (out_dir / "shot-24.frames.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def frames():
        for i in range(nf):
            yield np.asarray(Image.open(fdir / f"shot-24-f{i:04d}.png").convert("RGB"))
    C.encode_frames(frames(), nf, path, ENCODER_PHOTO)
    tag = C.tag_colr_range(path)
    small = write_390(str(fdir / "shot-24-f%04d.png"), out_dir / "shot-24-390.mp4")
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
         "encoder": {"name": ENCODER_PHOTO, "ffmpeg_args": C.ENCODERS[ENCODER_PHOTO]["args"], "colour_atom": tag, "colour_probe": C.probe_colour(path)},
         "clip_390": str(small), "clip_390_sha256": C.sha256(small),
         "frames_dir": str(fdir), "frame_hashes": {"path": str(out_dir / "shot-24.frames.sha256"), "sha256": C.sha256(out_dir / "shot-24.frames.sha256")},
         "code": C.code_revision(),
         "code_read": code_read([SPEC_PATH, C.TIMING, CR.RIGHTS_ASSETS])}
    m["frame_records"] = {"count": len(records), "all_equal_away_from_overlays": all(r["differing_pixels"] == 0 for r in records),
                          "differing_pixels_total": sum(r["differing_pixels"] for r in records),
                          "words_on_screen": words_on_screen(spec), "rows": row_report(spec)}
    (out_dir / "shot-24.frame-records.json").write_text(json.dumps(records, indent=1) + "\n", encoding="utf-8")
    (out_dir / "shot-24.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return m


# ================================================================== shot 34: NASA's 2012 composite of satellite observations
# Contract v4 rows R-E8, R-E5, R-ref-R04 and scene es08; plan direction-manifest-v4-amendment-8.md (adopted). Nothing above this line
# is changed by this section: shot 24 renders byte for byte as before (tests/test_photo.py).
#
# The picture is NASA's composite of Suomi NPP VIIRS swaths of 4 January 2012 projected on a globe (not a photograph). The picture
# layer is the source cut by the amendment's window (x 0, y 936, 3328 x 1872 source px) moved right 128 source px over the shot at a
# constant rate, and resampled with Lanczos to 1920 x 1080: a reduction on every frame (1.733 source px per output px), never an
# enlargement. The struck-through textbook lower third sits in the marked inset 'textbook picture' (the textbook cell of shot 33)
# in the black space beyond the limb glow; the caption names the picture for what it is, on every frame. Revision 2: the caption
# is one unit with no panel, also on the black space beyond the glow (measured as the inset is, on every frame), so nothing lies
# over the planet; to make room for it the window sits 96 source px higher than revision 1's (y 840 in place of 936).

SHOT34 = 34
SPEC34_PATH = HERE / "shots" / "shot-34.json"
RIGHTS_PATH = ROOT / "production/audiovisual/earth-stops/rights/assets.json"
RIGHTS_ID34 = "nasa-bm2012-west-8000"
CAPTION34 = "NASA composite of satellite observations, 4 January 2012 \u2014 today's rotating Earth."
HEADING34 = "textbook picture"
STATEMENTS34 = ("a picture of a planet heated as ours is today", "a day that lasts a year: not that picture")
FRAMES34 = 156                    # timing v5, shot 34 (S40)
MIN_REDUCTION = 1.0               # source px per output px on every frame: never an enlargement
PHOTO34_FIELDS = {"source", "sha256", "bytes", "size", "ops", "resample", "window"}
WINDOW34_FIELDS = {"w", "x0", "y0", "drift_px", "law"}
# strings that may not appear on this shot: the plate credits (amendment 8 items 6), and anything that calls the composite a
# photograph, a live view or the stopped Earth (R-E8)
FORBIDDEN34 = (CR.BASIS_CREDIT, CR.STARS, CR.CLOUDS, CR.COMPOSITE, CR.LIGHTS, CR.NIGHT, "rendered from satellite data",
               "photograph", "live", "stopped", "no spin", "case 3")
TAG_CLEAR = P.TAG_CLEAR
CAPTION34_KEEP = ("4 January 2012", "today's rotating Earth.")   # each stays on one line when the caption is re-stacked


def load34(timing_path: Path = C.TIMING) -> dict:
    raw = json.loads(SPEC34_PATH.read_text(encoding="utf-8"))
    if Path(timing_path) == C.TIMING and C.sha256(timing_path) != C.TIMING_SHA256:
        raise PhotoError("timing-v5.json does not match its pinned hash")
    timing = C.RT.load_timing(timing_path)
    s = RU.retime_spec(raw, timing, C.sha256(timing_path), Path(timing_path).name)
    for k in ("photo", "caption", "inset", "kind", "notes"):
        s[k] = raw[k]
    s["rulings"] = raw.get("rulings", {})
    return s


def source_path34(spec: dict) -> Path:
    """The source file: $SHOT34_SOURCE if set (another host's copy), else the repository path of the private media. Whichever is
    used, its sha256 must equal the spec's (spec_problems34)."""
    import os
    env = os.environ.get("SHOT34_SOURCE")
    return Path(env) if env else ROOT / spec["photo"]["source"]


def photo_layer34(spec: dict, i: int, size=(W, H)) -> np.ndarray:
    """The picture for frame i: Lanczos resampling of the window of frame i, nothing else."""
    return np.asarray(_source(str(source_path34(spec))).resize(size, Image.LANCZOS, box=window_box(spec, i)), dtype=np.uint8)


def reduction34(spec: dict, i: int) -> float:
    b = window_box(spec, i)
    return min((b[2] - b[0]) / W, (b[3] - b[1]) / H)


def rights_on_screen34() -> list:
    rows = json.loads(RIGHTS_PATH.read_text(encoding="utf-8"))
    rows = rows if isinstance(rows, list) else rows.get("assets", rows.get("rows", []))
    row = next((r for r in rows if isinstance(r, dict) and r.get("id") == RIGHTS_ID34), None)
    if row is None:
        return []
    return [c["text"] for c in row.get("required_credits", []) if c.get("placement") == "on_screen"]


# ------------------------------------------------------------------ shot 34 overlays

def caption34_prims(spec: dict) -> list:
    cap = spec["caption"]
    return [_prim("caption", ln, cap["role"], (cap["x"], y), K.INK, 1.0, part="caption") for ln, y in zip(cap["lines"], cap["baselines"])]


def caption_unit34(spec: dict) -> tuple:
    """The caption as one unit: the box around all its lines (and its panel, when it has one). Clearance, overlap and the subtitle
    zone are measured on this box."""
    bs = [P.text_box(p) for p in caption34_prims(spec)]
    b = (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
    pn = spec["caption"].get("panel")
    if not pn:
        return b
    return (b[0] - pn["pad_x"], b[1] - pn["pad_top"], b[2] + pn["pad_x"], b[3] + pn["pad_bottom"])


caption_panel34 = caption_unit34   # revision 1's name


def statement_prims34(spec: dict, k: int, alpha: float, colours=None) -> list:
    st = spec["inset"]["statements"][k]
    role = spec["inset"]["role"]
    out = []
    for j, (ln, y) in enumerate(zip(st["lines"], st["baselines"])):
        col = colours[j] if colours else K.INK
        out.append(_prim(st["key"], ln, role, (st["x"], y), col, alpha, part="inset", line=j))
    return out


def static34_prims(spec: dict) -> list:
    """On every frame from frame 0 (the cut): the tag, the caption, the inset's mark and the first line of the textbook statement."""
    ins = spec["inset"]
    out = [dict(P.tag({"strings": {}, "case_tag": spec["case_tag"]}), plate=P.tag_box({"strings": {}, "case_tag": spec["case_tag"]}))]
    out += caption34_prims(spec)
    out.append(_prim("heading", ins["heading"], ins["role"], ins["heading_xy"], K.INK, 1.0, part="inset"))
    out.append(statement_prims34(spec, 0, 1.0)[0])
    return out


def progress34(spec: dict, t: float, action: str) -> float:
    """0 before the cue's entrance, 1 after it: the lane's entrance (starts LEAD before the cue, RUN long, eased)."""
    return ease_in(t, cue(spec, action))


def strike_prims34(spec: dict, t: float) -> list:
    """A line through each line of the struck statement, wiped left to right over the entrance of the 'strike' cue."""
    sk = spec["inset"]["strike"]
    p = progress34(spec, t, sk["cue"])
    if p <= 0.0:
        return []
    out = []
    for q in statement_prims34(spec, sk["statement"], 1.0):
        b = P.text_box(q)
        y = q["xy"][1] - sk["rise"]
        x0, x1 = b[0] - 4, b[2] + 4
        out.append(P.L([(x0, y), (x0 + (x1 - x0) * p, y)], getattr(K, sk["colour"]), sk["width"], 1.0, part="inset", key="strike"))
    return out


def dynamic34_prims(spec: dict, t: float) -> list:
    hl = spec["inset"]["highlight"]
    k = progress34(spec, t, hl["cue"])
    first = statement_prims34(spec, 0, 1.0, colours=[K.INK, P.mix_hex(K.INK, getattr(K, "TAKEAWAY" if hl["colour"] == "AMBER" else hl["colour"]), k)])
    out = [first[1]]
    out += strike_prims34(spec, t)
    out += statement_prims34(spec, 1, progress34(spec, t, spec["inset"]["statements"][1]["cue"]))
    return out


def frame34_prims(spec: dict, i: int) -> list:
    return static34_prims(spec) + dynamic34_prims(spec, i / FPS)


def cell_glyph(size: int, scale: int = S2) -> Image.Image:
    """The textbook cell of shot 33 as a small mark, drawn at `scale` (no text): a quarter of a plain planet and the one loop, up at
    the equator end, poleward aloft, down at the pole end, back along the surface. templates.t3_cell's layout (ends at 4.5 and 85.5
    degrees, arcs 15 to 75 degrees) with the loop set a little further off the surface (R 4.4, loop radii R + 1.0 and R + 0.45 against
    the shot's 4.6, + 0.85, + 0.3) so the loop and the planet's edge stay apart at 72 px."""
    from PIL import ImageDraw
    n = size * scale
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    m = 2.0 * scale
    u = (n - 2 * m) / 5.75
    cx, cy = m, n - m

    def pt(r, deg):
        a = math.radians(deg)
        return (cx + r * u * math.cos(a), cy - r * u * math.sin(a))

    R, r_hi, r_lo = 4.4, 4.4 + 1.0, 4.4 + 0.45
    d.pieslice([cx - R * u, cy - R * u, cx + R * u, cy + R * u], 270, 360, fill=P.hexrgb("#16314A") + (255,),
               outline=P.hexrgb(K.EARTH_EDGE) + (255,), width=max(1, int(round(1.5 * scale))))
    sky = P.hexrgb(K.SKY) + (255,)
    wl = max(1, int(round(2.2 * scale)))
    d.arc([cx - r_hi * u, cy - r_hi * u, cx + r_hi * u, cy + r_hi * u], 360 - 72, 360 - 15, fill=sky, width=wl)
    d.arc([cx - r_lo * u, cy - r_lo * u, cx + r_lo * u, cy + r_lo * u], 360 - 72, 360 - 18, fill=sky, width=wl)
    d.line([pt(r_lo, 4.5), pt(r_hi - 0.25, 4.5)], fill=sky, width=wl)
    d.line([pt(r_hi, 85.5), pt(r_lo + 0.25, 85.5)], fill=sky, width=wl)
    tip = 0.62 * u

    def head(xy, ang):
        x, y = xy
        a, b = ang + 2.6, ang - 2.6
        d.polygon([(x + math.cos(ang) * tip * 0.6, y + math.sin(ang) * tip * 0.6), (x + math.cos(a) * tip * 0.7, y + math.sin(a) * tip * 0.7),
                   (x + math.cos(b) * tip * 0.7, y + math.sin(b) * tip * 0.7)], fill=sky)

    # image-space direction of travel: counter-clockwise on screen at angle a is (-sin a, -cos a)
    a = math.radians(75)
    head(pt(r_hi, 75), math.atan2(-math.cos(a), -math.sin(a)))                 # poleward aloft
    a = math.radians(15)
    head(pt(r_lo, 15), math.atan2(math.cos(a), math.sin(a)))                   # back along the surface, toward the equator end
    head(pt(r_hi - 0.1, 4.5), math.atan2(-math.sin(math.radians(4.5)), math.cos(math.radians(4.5))))   # up at the equator end
    head(pt(r_lo + 0.1, 85.5), math.atan2(math.sin(math.radians(85.5)), -math.cos(math.radians(85.5))))  # down at the pole end
    return im


@lru_cache(maxsize=2)
def _static_canvas34(key: str):
    spec = _SPEC[key]
    return _canvas34(spec, static34_prims(spec), True), _canvas34(spec, [], False)


def _canvas34(spec: dict, prims: list, with_glyph: bool) -> Image.Image:
    """The static overlay of shot 34 at 2x: the caption's panel, the inset's panel and outline, the cell mark, then the text."""
    from PIL import ImageDraw
    cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
    d = ImageDraw.Draw(cv, "RGBA")
    pn = spec["caption"].get("panel")
    if pn:                                     # revision 2 has none: the caption stands on the black space beyond the glow
        x0, y0, x1, y1 = [v * S2 for v in caption_unit34(spec)]
        d.rounded_rectangle([x0, y0, x1, y1], radius=pn["radius"] * S2, fill=P.hexrgb(getattr(K, pn["colour"])) + (int(round(255 * pn["alpha"])),))
    x0, y0, x1, y1 = [v * S2 for v in spec["inset"]["box"]]
    d.rounded_rectangle([x0, y0, x1, y1], radius=12 * S2, fill=P.hexrgb(K.PANEL) + (int(255 * INSET_FILL),),
                        outline=P.hexrgb(K.LINE) + (255,), width=3 * S2)
    if with_glyph:
        g = spec["inset"]["glyph"]
        cv.alpha_composite(cell_glyph(int(g["size"])), dest=(int(g["xy"][0] * S2), int(g["xy"][1] * S2)))
    if prims:
        lay = P.Layer()
        for p in prims:
            lay.draw(p)
        cv.alpha_composite(lay.marks)
        cv.alpha_composite(lay.hud)
    return cv


def overlay_canvas34(spec: dict, i: int) -> Image.Image:
    key = "34"
    _SPEC[key] = spec
    base, _ = _static_canvas34(key)
    cv = base.copy()
    lay = P.Layer()
    for p in dynamic34_prims(spec, i / FPS):
        lay.draw(p)
    cv.alpha_composite(lay.marks)
    cv.alpha_composite(lay.hud)
    return cv


def render_frame34(spec: dict, i: int, want_alpha: bool = False):
    ph = photo_layer34(spec, i)
    fr, a = composite_over(ph, overlay_canvas34(spec, i), 2)
    return (fr, a, ph) if want_alpha else fr


# ------------------------------------------------------------------ shot 34 rules

def spec_problems34(spec: dict) -> list:
    out = []
    ph = spec["photo"]
    if list(ph.get("ops", [])) != ALLOWED_OPS:
        out.append(f"photo ops are {ph.get('ops')}: only {ALLOWED_OPS} may touch the picture")
    if ph.get("resample") != "lanczos":
        out.append(f"photo resample is {ph.get('resample')!r}: Lanczos only")
    if set(ph) - PHOTO34_FIELDS:
        out.append(f"photo has unknown fields {sorted(set(ph) - PHOTO34_FIELDS)}: a field that could process the picture is refused")
    w = ph["window"]
    if set(w) - WINDOW34_FIELDS:
        out.append(f"window has unknown fields {sorted(set(w) - WINDOW34_FIELDS)}")
    if w.get("law") != "linear":
        out.append(f"window law {w.get('law')!r}: the recorded law is 'linear' (window_box)")
    src = source_path34(spec)
    if not src.exists():
        return out + [f"source {src} is missing"]
    sha = C.sha256(src)
    if sha != ph["sha256"]:
        out.append(f"source sha256 is {sha}, the spec has {ph['sha256']}")
    if src.stat().st_size != ph["bytes"]:
        out.append(f"source is {src.stat().st_size} bytes, the spec has {ph['bytes']}")
    if Image.open(src).size != tuple(ph["size"]):
        out.append(f"source size is {Image.open(src).size}, the spec has {ph['size']}")
    if abs(w["w"] * 9 / 16 - round(w["w"] * 9 / 16)) > 1e-9:
        out.append("the window is not 16:9 on whole source pixels")
    nf = int(spec["frames"])
    sw, sh = ph["size"]
    for i in range(nf):
        b = window_box(spec, i, nf)
        if b[0] < 0 or b[1] < 0 or b[2] > sw or b[3] > sh:
            out.append(f"frame {i}: the window {b} leaves the source ({sw} x {sh})")
            break
        if reduction34(spec, i) < MIN_REDUCTION:
            out.append(f"frame {i}: {reduction34(spec, i):.3f} source px per output px: the picture would be enlarged")
            break
    if window_box(spec, nf - 1, nf)[1] != window_box(spec, 0, nf)[1] or abs((window_box(spec, nf - 1, nf)[0] - window_box(spec, 0, nf)[0]) - w["drift_px"]) > 1e-6:
        out.append("the window must move right by drift_px and not down (amendment 8 item 2)")
    return out


def caption_problems34(spec: dict) -> list:
    out = []
    cap = spec["caption"]
    if cap["text"] != CAPTION34:
        out.append(f"caption text is {cap['text']!r}, not amendment 8's string {CAPTION34!r}")
    if cap["text"] not in rights_on_screen34():
        out.append(f"caption text is not the on-screen required credit of rights row {RIGHTS_ID34} {rights_on_screen34()}")
    if " ".join(cap["lines"]) != cap["text"]:
        out.append(f"caption lines join to {' '.join(cap['lines'])!r}, not the caption")
    for need in ("composite", "satellite observations", "4 January 2012", "today's rotating Earth"):
        if need not in cap["text"]:
            out.append(f"the caption does not say {need!r} (R-E8)")
    if cap.get("role") != "credit" or P.cap_px(cap["role"]) < PHONE_CAP_MIN:
        out.append("the caption is set in the credit role, cap height 6 px or more at 390 px wide (R-E8)")
    for p in caption34_prims(spec):
        b = P.text_box(p)
        if not _inside(b, P.SAFE):
            out.append(f"caption line {p['shown']!r} {tuple(round(v) for v in b)} is outside title-safe {P.SAFE}")
    for keep in CAPTION34_KEEP:
        if not any(keep in ln for ln in cap["lines"]):
            out.append(f"{keep!r} is broken across lines: it stays on one line")
    pb = caption_unit34(spec)
    if pb[3] > C.CAPTION_TOP - CLEAR or pb[0] < 0 or pb[2] > W:
        out.append(f"the caption unit {tuple(round(v) for v in pb)} is within {CLEAR} px of the subtitle zone (row {C.CAPTION_TOP}) or off frame")
    if not _inside(pb, P.SAFE):
        out.append(f"the caption unit {tuple(round(v) for v in pb)} is outside title-safe {P.SAFE}")
    if cap.get("panel") and cap["panel"]["alpha"] < 1.0:
        out.append("a caption panel, where there is one, must be opaque (alpha 1)")
    tbx = P.tag_box({"strings": {}, "case_tag": spec["case_tag"]})
    if _overlap(pb, (tbx[0] - TAG_CLEAR, tbx[1] - TAG_CLEAR, tbx[2] + TAG_CLEAR, tbx[3] + TAG_CLEAR)):
        out.append(f"the caption is within {TAG_CLEAR} px of the corner tag")
    for k in ("margin", "black_code_max"):
        if k not in cap:
            out.append(f"the caption has no {k!r}: it is measured on the black space as the inset is")
    return out


def inset_problems34(spec: dict, frames=None) -> list:
    out = []
    ins = spec["inset"]
    box = tuple(ins["box"])
    if ins["heading"] != HEADING34:
        out.append(f"the inset's mark is {ins['heading']!r}, not {HEADING34!r} (amendment 8 item 4)")
    for st, want in zip(ins["statements"], STATEMENTS34):
        if st["text"] != want or " ".join(st["lines"]) != want:
            out.append(f"statement {st['key']!r} is {st['text']!r} / {st['lines']}, not {want!r}")
    if len(ins["statements"]) != 2 or ins["strike"]["statement"] != 0 or ins["highlight"]["statement"] != 0:
        out.append("the inset holds two statements; the first is highlighted and struck")
    hl = ins["highlight"]
    if ins["statements"][0]["lines"][hl["line"]] != hl["words"]:
        out.append(f"the highlighted line is not {hl['words']!r}")
    g = ins["glyph"]
    gb = (g["xy"][0], g["xy"][1], g["xy"][0] + g["size"], g["xy"][1] + g["size"])
    if not _inside(gb, box):
        out.append("the cell mark is outside the inset")
    n = int(spec["frames"])
    for i in (frames if frames is not None else range(n)):
        prims = [p for p in frame34_prims(spec, i) if p.get("part") == "inset"]
        tb = []
        for p in prims:
            b = P.prim_box(p)
            if p["alpha"] >= RU.VISIBLE and not _inside(b, box):
                out.append(f"frame {i}: {p.get('shown', p.get('key'))!r} {tuple(round(v) for v in b)} is outside the inset {box}")
            if p["k"] == "text":
                if p["role"] != ins["role"]:
                    out.append(f"inset text {p['shown']!r} is not in role {ins['role']!r}")
                tb.append(P.text_box(p))
        for a_ in range(len(tb)):
            for b_ in range(a_ + 1, len(tb)):
                if _overlap(tb[a_], tb[b_]):
                    out.append(f"frame {i}: two inset texts overlap")
        if any(_overlap(b, gb) for b in tb):
            out.append(f"frame {i}: an inset text overlaps the cell mark")
        if out:
            break
    tbx = P.tag_box({"strings": {}, "case_tag": spec["case_tag"]})
    if _overlap(box, (tbx[0] - TAG_CLEAR, tbx[1] - TAG_CLEAR, tbx[2] + TAG_CLEAR, tbx[3] + TAG_CLEAR)):
        out.append(f"the inset is within {TAG_CLEAR} px of the corner tag")
    cb = caption_unit34(spec)
    if _overlap(box, (cb[0] - CLEAR, cb[1] - CLEAR, cb[2] + CLEAR, cb[3] + CLEAR)):
        out.append(f"the inset is within {CLEAR} px of the caption")
    if not _inside(box, (0, 0, W, C.CAPTION_TOP - CLEAR)):
        out.append("the inset leaves the frame or reaches the subtitle zone")
    return out


def wording_problems34(spec: dict) -> list:
    out = []
    if spec["case_tag"] != "Today":
        out.append(f"the corner tag is {spec['case_tag']!r}: shot 34 is tagged 'Today' (es08)")
    texts = [p["shown"] for p in frame34_prims(spec, int(spec["frames"]) - 1) if p["k"] == "text" and p.get("key") != "case_tag"]
    for s in texts + [spec["caption"]["text"]]:
        if ENDORSE.search(s):
            out.append(f"{s!r} suggests an agency's endorsement or shows an insignia")
        for bad in FORBIDDEN34:
            if bad.lower() in s.lower():
                out.append(f"{s!r} is not allowed on this shot ({bad!r})")
    for s in texts:
        if s not in spec["caption"]["lines"] and re.search(r"\b(NASA|NOAA)\b", s):
            out.append(f"{s!r} names an agency outside the caption (R-E5)")
    return out


def black_under(ph: np.ndarray, box, margin: int) -> int:
    """The largest code value (any channel, 0 to 255) of the picture under box grown by margin px."""
    x0, y0, x1, y1 = [int(v) for v in (math.floor(box[0] - margin), math.floor(box[1] - margin), math.ceil(box[2] + margin), math.ceil(box[3] + margin))]
    return int(ph[max(0, y0):min(H, y1), max(0, x0):min(W, x1)].max())


def clearance_problems34(spec: dict, frames=None, report: dict | None = None) -> list:
    """The inset and the caption unit, each with a margin around it, lie on the black space beyond the limb glow on every frame:
    no code value above black_code_max (of 255, any channel) of the picture under the box grown by `margin` px. `report` gets the
    worst code and its frame for each (and, as before, for the inset under worst_code / worst_frame)."""
    out = []
    units = {"inset": (spec["inset"]["box"], spec["inset"]["margin"], spec["inset"]["black_code_max"]),
             "caption": (caption_unit34(spec), spec["caption"].get("margin", CLEAR), spec["caption"].get("black_code_max", spec["inset"]["black_code_max"]))}
    worst = {k: (-1, None) for k in units}
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        ph = photo_layer34(spec, i)
        for k, (box, m, top) in units.items():
            v = black_under(ph, box, m)
            if v > worst[k][0]:
                worst[k] = (v, i)
            if v > top:
                out.append(f"frame {i}: the picture under the {k} and its {m} px margin reaches code {v} (> {top}): the limb glow reaches the {k}")
        if out:
            break
    if report is not None:
        report.update({"worst_code": worst["inset"][0], "worst_frame": worst["inset"][1],
                       "caption_worst_code": worst["caption"][0], "caption_worst_frame": worst["caption"][1]})
    return out


def contrast_problems34(spec: dict, frames=(0, 155)) -> list:
    out = []
    key = "34"
    _SPEC[key] = spec
    _, notext = _static_canvas34(key)
    for i in frames:
        i = min(i, int(spec["frames"]) - 1)
        under, _ = composite_over(photo_layer34(spec, i), notext, 2)
        lum = luminance(under)
        for p in frame34_prims(spec, i):
            if p["k"] != "text" or p["alpha"] < 0.999 or p.get("key") == "case_tag":
                continue
            b = P.text_box(p)
            x0, y0, x1, y1 = [int(v) for v in (b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6)]
            ratio = label_contrast(p["colour"], lum[max(0, y0):y1, max(0, x0):x1])
            if ratio < C.CONTRAST_MIN:
                out.append(f"frame {i}: {p['shown']!r} contrast {ratio:.2f} is under {C.CONTRAST_MIN}")
    return out


def timing_problems34(spec: dict) -> list:
    out = []
    if int(spec["frames"]) != FRAMES34:
        out.append(f"{spec['frames']} frames, timing v5 gives {FRAMES34}")
    ts = [float(c["t"]) for c in spec["cues"]]
    if [c["action"] for c in spec["cues"]] != ["lower", "highlight", "strike", "day"]:
        out.append("cues are lower, highlight, strike, day in that order")
    if any(b - a < RU.EVENT_GAP - 1e-9 for a, b in zip(ts, ts[1:])):
        out.append("two arrivals closer than 0.4 s")
    if cue(spec, "lower") != 0.0:
        out.append("the textbook statement is on screen from the cut")
    out += RU.cue_problems(spec)
    return out


def words_on_screen34(spec: dict, i: int | None = None) -> int:
    i = int(spec["frames"]) - 1 if i is None else i
    n = 0
    for p in frame34_prims(spec, i):
        if p["k"] == "text" and p["alpha"] >= RU.VISIBLE:
            txt = spec["case_tag"] if p.get("key") == "case_tag" else p["shown"]
            n += sum(1 for w in txt.split() if re.search(r"\w", w))
    return n


def row_report34(spec: dict) -> dict:
    ys = sorted({round(float(p["xy"][1]), 1) for p in frame34_prims(spec, int(spec["frames"]) - 1) if p["k"] == "text" and p["key"] != "case_tag"})
    return {"baselines": len(ys), "convention": len(spec["caption"]["baselines"]) + 3}


def check34(spec: dict, frames=None) -> list:
    out = spec_problems34(spec)
    if any("missing" in p for p in out):
        return out
    out += caption_problems34(spec) + inset_problems34(spec, frames) + wording_problems34(spec) + timing_problems34(spec)
    out += clearance_problems34(spec, frames) + contrast_problems34(spec)
    nf = int(spec["frames"])
    out += CR.photo_credit_problems(spec["photo"]["sha256"], {"first": window_box(spec, 0, nf), "last": window_box(spec, nf - 1, nf)},
                                    spec["caption"]["text"])
    if row_report34(spec)["convention"] > RU.MAX_LINES and "rows" not in spec.get("rulings", {}):
        out.append(f"{row_report34(spec)['convention']} text rows (at most {RU.MAX_LINES})")
    return out


def ruled34(spec: dict) -> list:
    """Rules this shot does not meet and that are held open by a recorded instruction (spec 'rulings'), not passed: printed by
    --check and written to the manifest, so the gap stays visible until root rules on it."""
    out = []
    if row_report34(spec)["convention"] > RU.MAX_LINES and "rows" in spec.get("rulings", {}):
        out.append(f"NOT MET, held open: {row_report34(spec)['convention']} text rows by the lane convention (at most {RU.MAX_LINES}); "
                   f"{spec['rulings']['rows']}")
    return out


def integrity34(spec: dict, frames=None) -> dict:
    bad = maxd = npx = 0
    fl = list(frames) if frames is not None else list(range(int(spec["frames"])))
    for i in fl:
        fr, a, _ = render_frame34(spec, i, True)
        rebuilt = photo_layer34(spec, i)
        free = a <= 0.0
        d = np.abs(fr.astype(np.int16) - rebuilt.astype(np.int16)).max(axis=2)
        bad += int(((d > 0) & free).sum())
        maxd = max(maxd, int(d[free].max()) if free.any() else 0)
        npx += int(free.sum())
    return {"frames": len(fl), "free_pixels": npx, "differing_pixels": bad, "max_diff": maxd}


def build34(spec: dict, out_dir: Path, png_level: int = 3, reuse: Path | None = None) -> dict:
    """156 lossless PNG frames, their hashes, per-frame records, the ProRes 422 HQ review encode (ENCODER_PHOTO, BT.709) and a 390 px
    wide copy. The encode is made from the PNG frames as written. With `reuse` (an earlier build's frames folder) no frame is written:
    each frame is rendered and must equal that folder's PNG pixel for pixel, and the encode is made from those PNGs."""
    import hashlib
    errs = check34(spec)
    if errs:
        raise PhotoError("; ".join(errs[:6]))
    nf = int(spec["frames"])
    out_dir.mkdir(parents=True, exist_ok=True)
    fdir = Path(reuse) if reuse else out_dir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    records, lines = [], []
    import limbshots as L                      # the lane's legal-range rule (root, 18 December 2026); imported here, it imports this module
    for i in range(nf):
        fr, a, _ = render_frame34(spec, i, True)
        rebuilt = photo_layer34(spec, i)
        free = a <= 0.0
        bad = L.pre_encode_black_problems(fr, ~free)
        if bad:
            raise PhotoError(f"frame {i}: {bad[0]}")
        d = np.abs(fr.astype(np.int16) - rebuilt.astype(np.int16)).max(axis=2)
        pth = fdir / f"shot-34-f{i:04d}.png"
        if not reuse:
            Image.fromarray(fr).save(pth, compress_level=png_level)
        back = np.asarray(Image.open(pth).convert("RGB"))
        if not np.array_equal(back, fr):
            raise PhotoError(f"frame {i}: the PNG {'of ' + str(fdir) + ' ' if reuse else ''}is not the frame this code renders")
        fsha = C.sha256(pth)
        lines.append(f"{fsha}  {pth.name}")
        records.append({"frame": i, "png": pth.name, "png_sha256": fsha, "rgb_sha256": hashlib.sha256(fr.tobytes()).hexdigest(),
                        "crop_box": list(window_box(spec, i)), "source_px_per_output_px": round(reduction34(spec, i), 6),
                        "overlay_pixels": int((~free).sum()), "free_pixels": int(free.sum()),
                        "picture_region_sha256": hashlib.sha256(rebuilt[free].tobytes()).hexdigest(),
                        "composite_region_sha256": hashlib.sha256(fr[free].tobytes()).hexdigest(),
                        "differing_pixels": int(((d > 0) & free).sum())})
    (out_dir / "shot-34.frames.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / "shot-34.frame-records.json").write_text(json.dumps(records, indent=1) + "\n", encoding="utf-8")
    path = out_dir / "shot-34.mov"

    def frames():
        for i in range(nf):
            yield np.asarray(Image.open(fdir / f"shot-34-f{i:04d}.png").convert("RGB"))
    C.encode_frames(frames(), nf, path, ENCODER_PHOTO)
    tag = C.tag_colr_range(path)
    small = write_390(str(fdir / "shot-34-f%04d.png"), out_dir / "shot-34-390.mp4")
    wall = time.time() - t0
    m = {"shot": 34, "clip": str(path), "clip_sha256": C.sha256(path), "clip_390": str(small), "clip_390_sha256": C.sha256(small),
         "frames": nf, "fps": FPS, "size": [W, H], "wall_seconds": round(wall, 1),
         "frames_dir": str(fdir), "frame_hashes": {"path": str(out_dir / "shot-34.frames.sha256"), "sha256": C.sha256(out_dir / "shot-34.frames.sha256")},
         "source": {"path": str(source_path34(spec)), "sha256": spec["photo"]["sha256"], "size": spec["photo"]["size"], "bytes": spec["photo"]["bytes"]},
         "crop": {"first": window_box(spec, 0), "last": window_box(spec, nf - 1), "law": "x0(i) = x0 + drift_px * i / (frames - 1); y, size fixed",
                  "source_px_per_output_px": round(reduction34(spec, 0), 6)},
         "photo_ops": spec["photo"]["ops"], "resample": spec["photo"]["resample"],
         "spec": {"path": str(SPEC34_PATH.relative_to(ROOT)), "sha256": C.sha256(SPEC34_PATH)},
         "timing": {"path": str(Path(C.TIMING).relative_to(ROOT)), "sha256": C.sha256(C.TIMING)},
         "cues": [{"action": c["action"], "t": c["t"], "word_t": c.get("word_t")} for c in spec["cues"]], "retime_log": spec.get("retime_log"),
         "caption": spec["caption"]["text"],
         "encoder": {"name": ENCODER_PHOTO, "ffmpeg_args": C.ENCODERS[ENCODER_PHOTO]["args"], "colour_atom": tag, "colour_probe": C.probe_colour(path)},
         "frames_reused_from": str(reuse) if reuse else None,
         "code": C.code_revision(),
         "code_read": code_read([SPEC34_PATH, C.TIMING, CR.RIGHTS_ASSETS])}
    m["frame_records"] = {"count": len(records), "all_equal_away_from_overlays": all(r["differing_pixels"] == 0 for r in records),
                          "differing_pixels_total": sum(r["differing_pixels"] for r in records),
                          "words_on_screen": words_on_screen34(spec), "rows": row_report34(spec), "held_open": ruled34(spec)}
    m["credit_record"] = {k: CR.PHOTO_RECORD[spec["photo"]["sha256"]][k] for k in ("id", "rights_row", "boxes")}
    m["layout"] = {"tag": list(P.tag_box({"strings": {}, "case_tag": spec["case_tag"]})), "caption_unit": list(caption_unit34(spec)),
                   "inset": list(spec["inset"]["box"])}
    (out_dir / "shot-34.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return m


def main34(a) -> int:
    spec = load34()
    if a.check:
        errs = check34(spec)
        for e in errs:
            print("photo check:", e)
        for e in ruled34(spec):
            print("photo check (held open):", e)
        print(f"shot 34: {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    if a.integrity:
        print(json.dumps(integrity34(spec)))
        return 0
    if a.still4k:
        print("shot 34 is not delivered from a 3840 window (amendment 8 item 8): its 3328 px window would be enlarged at 3840")
        return 2
    if a.out:
        print(json.dumps(build34(spec, a.out, reuse=a.reuse_frames)))
        return 0
    return 2


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--still4k", type=Path)
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--integrity", action="store_true")
    ap.add_argument("--reuse-frames", type=Path, help="shot 34: encode an earlier build's frames after checking each equals this code's render")
    a = ap.parse_args(argv)
    if a.shot == SHOT34:
        return main34(a)
    if a.shot != SHOT:
        print("photo.py builds shots 24 and 34 only")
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
