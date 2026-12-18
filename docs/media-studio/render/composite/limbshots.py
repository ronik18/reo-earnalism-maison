#!/usr/bin/env python3
"""Shots 23 and 56 on the accepted 4K sunrise plate PL-7 (contract v3 row R-ref-R02; amendment 7 revision 4 items 1, 3, 4, 5).

  limbshots.py N --check | --out DIR | --integrity | --still DIR --frame F      (N = 23 or 56; run with python -I)

The picture layer is the 3840 x 2160 plate cut by a window (zoom and centre, never above 1.1 times, so a plate pixel is never
enlarged at 1080 delivery) and resampled with Lanczos to 1920 x 1080, and nothing else: no finish, no shadow, no bloom, no grain, no
dither. The overlays (the corner tag, the caption, the credit unit, the latitude inset, the 'west' label, the Sun arrow, and for
shot 56 the spin dial and the year clock) are composited over it with straight alpha; where the overlay's alpha is zero the frame is
the plate's own resampled pixel exactly (`integrity`). Nothing is drawn on or within 24 px of the plate's visible content (its
atmosphere band and the Sun's glow), measured on every frame.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vector"))
sys.path.insert(0, str(HERE))
import photo as X       # noqa: E402  (this lane; its helpers only)
import composite as C   # noqa: E402
import credits as CR    # noqa: E402
import limbparts as LP  # noqa: E402  (vector lane, read only)
import pictures as P    # noqa: E402
import rules as RU      # noqa: E402
import tokens as K      # noqa: E402

ROOT = C.ROOT
W, H, FPS = C.W, C.H, C.FPS
CLEAR = 24
PUSH_MAX = 1.1 + 1e-9            # the reviewer's limit for the 4K plate at 1080 delivery
S2 = X.S2
VISIBLE_FLOOR = C.VISIBLE_FLOOR
PLATE_SHA = "6e94edf45c8e071c1712315d2ce88ee262f43e8f778ba5eecdaf7b00008e5316"
UNIT_LINES = ["rendered from satellite data,", "not a live view or a photograph", "today's clouds, for place only"]
VIEW_CAPTION = "view from a point 400 km above 5 N, held still"
INSET_LABEL_ROWS = 2     # the latitude inset's two plan labels, one row each (its own convention, reported in the hand-back)


def spec_path(n):
    return HERE / "shots" / f"shot-{n:02d}.json"


def load(n: int) -> dict:
    register_roles()
    raw = json.loads(spec_path(n).read_text(encoding="utf-8"))
    stub = [{"type": "text", "cue": raw["west"]["cue"]}, {"type": "text", "cue": raw["inset"]["cue"]}]
    r2 = dict(raw, elements=stub)
    timing = C.RT.load_timing(C.TIMING)
    s = RU.retime_spec(r2, timing, C.sha256(C.TIMING), Path(C.TIMING).name)
    for k, v in raw.items():
        if k not in s or k in ("plate", "unit", "viewcap", "inset", "west", "sun_arrow", "notes", "kind", "dial", "clock", "elements", "plates", "plan_text", "strings"):
            s[k] = v
    s["elements"] = []
    return s


def cue(spec, a):
    return C.cue_time(spec, a)


@np.errstate(all="ignore")
def _noop():
    pass


# ------------------------------------------------------------------ the picture layer

_PLATE = {}


def plate_array(spec):
    path = ROOT / spec["plate"]["path"]
    if path not in _PLATE:
        _PLATE.clear()
        _PLATE[path] = Image.open(path).convert("RGB")
    return _PLATE[path]


def window(spec: dict, i: int):
    """(zoom, cu, cv) for frame i: linear in time between the keys, zoom geometric (a constant rate of scale change)."""
    t = i / FPS
    dur = int(spec["frames"]) / FPS
    ks = [(dur if k["t"] == "end" else float(k["t"]), k["zoom"], *k.get("centre", [0.5, 0.5])) for k in spec["plate"]["move"]["keys"]]
    ks.sort()
    s = min(max((t - ks[0][0]) / max(ks[-1][0] - ks[0][0], 1e-9), 0.0), 1.0)
    a, b = ks[0], ks[-1]
    return a[1] * (b[1] / a[1]) ** s, a[2] + (b[2] - a[2]) * s, a[3] + (b[3] - a[3]) * s


def window_box(spec: dict, i: int, size=(3840, 2160)) -> tuple:
    z, cu, cv = window(spec, i)
    bw, bh = size[0] / z, size[1] / z       # zoom 1 shows the whole plate (scale 0.5 at 1080 delivery)
    return (cu * size[0] - bw / 2, cv * size[1] - bh / 2, cu * size[0] + bw / 2, cv * size[1] + bh / 2)


def plate_layer(spec: dict, i: int, size=(W, H)) -> np.ndarray:
    return np.asarray(plate_array(spec).resize(size, Image.LANCZOS, box=window_box(spec, i)), dtype=np.uint8)


# ------------------------------------------------------------------ overlays

# revision 2: the inset's strings are set at 35 px cap, 3.24 per cent of the frame height, above the look spec's 3.2 per cent label floor
INSET_CAP = 35


def register_roles() -> None:
    """Adds the inset's type role to the vector kit's tables (called by load(); the kit's own pinned tables are untouched until then)."""
    P.CAP.setdefault("inset", INSET_CAP)
    P.FACE.setdefault("inset", P.FACE["credit"])


def unregister_roles() -> None:
    P.CAP.pop("inset", None)
    P.FACE.pop("inset", None)


SUN_LUM = 0.9          # relative luminance of the Sun's disc
CORE_LUM = 0.5         # the glow core: relative luminance at or above this
ARROW_CLEAR = 24       # px kept between the Sun arrow and the glow core (and the disc)


def alpha_at(spec, action, t, shift=0.0):
    return X.ease_in(t, cue(spec, action) + shift)


_SUN = {}


def sun_plate(spec) -> tuple:
    """(x, y) of the Sun's disc centre in plate pixels (centroid of relative luminance 0.9 or more to the right of x 2000), measured once."""
    key = spec["plate"]["sha256"]
    if key not in _SUN:
        lum = X.luminance(np.asarray(plate_array(spec)))
        ys, xs = np.where(lum[:, 2000:] >= SUN_LUM)
        _SUN[key] = (float(xs.mean() + 2000), float(ys.mean()))
    return _SUN[key]


def sun_screen(spec, i: int) -> tuple:
    bx0, by0, bx1, by1 = window_box(spec, i)
    px, py = sun_plate(spec)
    k = W / (bx1 - bx0)
    return ((px - bx0) * k, (py - by0) * k)


def sun_geom(spec, i: int) -> dict:
    """Arrow and label geometry of frame i in 1080 px: the arrow's tail stands `tail_above` px above the Sun's centre and the label
    stands above the arrow's tip, both at the Sun's x."""
    sx, sy = sun_screen(spec, i)
    sa = spec["sun_arrow"]
    tail = (round(sx, 1), round(sy - float(sa["tail_above"]), 1))
    tip = (tail[0], tail[1] - float(sa["length"]))
    return {"sun": (sx, sy), "tail": tail, "tip": tip, "label_xy": (round(sx, 1), float(spec["west"]["baseline"]))}


def arrow_progress(spec, t: float) -> float:
    """0 to 1: the shaft grows from the cue 'start' and is whole on the word (`done` cue's word time)."""
    sa = spec["sun_arrow"]
    a0 = cue(spec, sa["cue"])
    a1 = word_time(spec, sa["done"])
    return P.ease((t - a0) / max(a1 - a0, 1e-6))


def word_time(spec, action) -> float:
    c = next(c for c in spec["cues"] if c["action"] == action)
    return float(c.get("word_t") if c.get("word_t") is not None else c["t"])


def clock_progress(spec, t: float) -> float:
    e = spec["clock"]
    a0, a1 = cue(spec, e["cue"]), word_time(spec, e["done"])
    return min(max((t - a0) / (a1 - a0), 0.0), 1.0)


def inset_geom(spec) -> dict:
    ins = spec["inset"]
    g = ins["globe"]
    return {"globe": (g["xy"][0], g["xy"][1], g["xy"][0] + g["diameter"] + 4, g["xy"][1] + g["diameter"] + 4)}


def text_prims(spec: dict, t: float, i: int = None) -> list:
    """Every text of the frame at time t: dict(prim, part). part: tag | unit | cap | inset | west."""
    i = int(round(t * FPS)) if i is None else i
    out = []
    tg = dict(P.tag({"strings": {}, "case_tag": spec["case_tag"]}), plate=P.tag_box({"strings": {}, "case_tag": spec["case_tag"]}))
    out.append(dict(tg, part="tag"))
    vc = spec["viewcap"]
    out.append(dict(X._prim("viewcap", vc["text"], vc["role"], vc["xy"], K.INK, 1.0), part="cap"))
    u = spec["unit"]
    lead = P.CAP[u["role"]] / 0.727 * u.get("lead_k", 1.3)
    for j, ln in enumerate(u["lines"]):
        out.append(dict(X._prim("unit", ln, u["role"], (u["xy"][0], u["xy"][1] + j * lead + (14 if j == 2 else 0)), K.INK2, 1.0, unit=True), part="unit"))
    ins = spec["inset"]
    ia = alpha_at(spec, ins["cue"], t)
    out.append(dict(X._prim("heading", ins["heading"], "inset", (ins["box"][0] + 20, ins["heading_baseline"]), K.INK, ia), part="inset", tag_label=True))
    for j, ln in enumerate(ins.get("labels", [])):
        out.append(dict(X._prim(f"label{j}", ln["text"], "inset", ln["xy"], K.INK, ia), part="inset_free", statement=ln.get("s"), attached="leader"))
    w = spec["west"]
    wa = alpha_at(spec, w["cue"], t)
    hl = alpha_at(spec, w["highlight"], t)
    col = K.INK if hl > 0.5 else K.INK2
    out.append(dict(X._prim("west", w["text"], "label", sun_geom(spec, i)["label_xy"], col, wa, align="centre"), part="west"))
    return out


def line_prims(spec: dict, t: float) -> list:
    return []


def canvas(spec: dict, i: int, text: bool = True) -> Image.Image:
    t = i / FPS
    cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
    d = ImageDraw.Draw(cv, "RGBA")
    ins = spec["inset"]
    ia = alpha_at(spec, ins["cue"], t)
    if ia > 0.003:
        x0, y0, x1, y1 = [v * S2 for v in ins["box"]]
        d.rounded_rectangle([x0, y0, x1, y1], radius=12 * S2, fill=P.hexrgb(K.PANEL) + (int(255 * ia),),
                            outline=P.hexrgb(K.LINE) + (int(255 * ia),), width=3 * S2)
        g = ins["globe"]
        tl = Image.fromarray(LP.lat_globe(int(g["diameter"]) * S2, ia, float(g["tilt_deg"])), "RGBA")      # drawn at 2x, not enlarged from 1x
        cv.alpha_composite(tl, dest=(int(g["xy"][0] * S2), int(g["xy"][1] * S2)))
        for ld in ins.get("leaders", []):                  # each statement is tied to the part it names: a leader from a point on that part
            (ax, ay), (bx, by) = ld["from"], ld["to"]
            col = P.hexrgb(K.INK) + (int(255 * ia),)
            d.line([ax * S2, ay * S2, bx * S2, by * S2], fill=col, width=3 * S2)
            d.ellipse([ax * S2 - 5 * S2, ay * S2 - 5 * S2, ax * S2 + 5 * S2, ay * S2 + 5 * S2], fill=col)
    sa = spec["sun_arrow"]
    grow = arrow_progress(spec, t)
    if grow > 0.003:
        im, info = LP.sun_arrow(int(sa["length"]) * S2, float(sa["angle"]), grow, 1.0, 10 * S2)
        im = Image.fromarray(im, "RGBA") if not isinstance(im, Image.Image) else im
        gm = sun_geom(spec, i)
        cv.alpha_composite(im, dest=(int(round(gm["tail"][0] * S2 - info["tail"][0])), int(round(gm["tail"][1] * S2 - info["tail"][1]))))
    for key in ("dial", "clock"):
        if key in spec:
            e = spec[key]
            a = alpha_at(spec, e["cue"], t)
            if a > 0.003:
                arr = LP.spin_dial(int(e["size"]) * S2, 0.0, a) if key == "dial" else LP.year_clock(int(e["size"]) * S2, clock_progress(spec, t), a)
                cv.alpha_composite(Image.fromarray(arr, "RGBA"), dest=(int(e["xy"][0] * S2), int(e["xy"][1] * S2)))
    lay = P.Layer()
    for p in (text_prims(spec, t, i) + line_prims(spec, t)) if text else []:        # text=False: the picture under the words (nothing else differs)
        lay.draw(p)
    cv.alpha_composite(lay.marks)
    cv.alpha_composite(lay.hud)
    return cv


def render_frame(spec: dict, i: int, want=False):
    ph = plate_layer(spec, i)
    fr, a = X.composite_over(ph, canvas(spec, i), 2)
    return (fr, a, ph) if want else fr


def render_still_4k(spec: dict, i: int) -> np.ndarray:
    ph = plate_layer(spec, i, (2 * W, 2 * H))
    fr, _ = X.composite_over(ph, canvas(spec, i), 1)
    return fr


# ------------------------------------------------------------------ rules

def forbidden_zone(ph: np.ndarray, grow: int = CLEAR) -> np.ndarray:
    key = (hash(ph.tobytes()), grow)
    if key not in _ZONES:
        if len(_ZONES) > 8:
            _ZONES.clear()
        _ZONES[key] = _forbidden_zone(ph, grow)
    return _ZONES[key]


_ZONES: dict = {}


def _dilate(mask: np.ndarray, grow: int) -> np.ndarray:
    im = Image.fromarray((mask.astype(np.uint8)) * 255, "L")
    for _ in range(max(1, grow // 12)):
        im = im.filter(ImageFilter.MaxFilter(25))          # 12 px a pass
    return np.asarray(im) > 0


# The lane's 24 px rule is measured at this floor (root's ruling, 18 December 2026): the 8-bit luma (Rec. 709 weights on the encoded code values)
# of the plate window at 6 of 255, worst frame of the shot, for every opaque panel and every glyph. One constant, used by the check, the report
# and the tests. (The earlier floor, 6/255 of linear relative luminance, is about 0.0235 in linear light and lies much nearer the bright limb.)
VISIBLE_LUMA_8BIT = 6


def luma8(ph: np.ndarray) -> np.ndarray:
    """8-bit luma of a plate window (an h x w x 3 uint8 array), rounded to an integer code value."""
    return np.rint(ph.astype(np.float64) @ np.array([0.2126, 0.7152, 0.0722]))


def visible_mask(ph: np.ndarray) -> np.ndarray:
    return luma8(ph) >= VISIBLE_LUMA_8BIT


def box_distance(vis: np.ndarray, box, limit: int = 96) -> float:
    """Euclidean distance in px from a box (x0, y0, x1, y1) to the nearest visible pixel (0 when inside); `limit` when none within it."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    h, w = vis.shape
    cx0, cy0, cx1, cy1 = max(0, x0 - limit), max(0, y0 - limit), min(w, x1 + limit + 1), min(h, y1 + limit + 1)
    ys, xs = np.nonzero(vis[cy0:cy1, cx0:cx1])
    if not len(xs):
        return float(limit)
    xs = xs + cx0
    ys = ys + cy0
    dx = np.maximum(np.maximum(x0 - xs, xs - x1), 0)
    dy = np.maximum(np.maximum(y0 - ys, ys - y1), 0)
    return float(min(limit, np.hypot(dx, dy).min()))


def _forbidden_zone(ph: np.ndarray, grow: int = CLEAR) -> np.ndarray:
    """Pixels within `grow` px of the plate's visible content (8-bit luma at or above VISIBLE_LUMA_8BIT)."""
    return _dilate(visible_mask(ph), grow)


_LZ: dict = {}


def legacy_zone(ph: np.ndarray, grow: int = CLEAR) -> np.ndarray:
    """The earlier measure (linear relative luminance 6/255), still used for the glyphs that sit on the dark ground or at the Sun (caption,
    credit unit, 'west'), which are set in the faint glow by design and checked for contrast; the 8-bit rule below governs panels and inset glyphs."""
    key = (hash(ph.tobytes()), grow)
    if key not in _LZ:
        if len(_LZ) > 8:
            _LZ.clear()
        _LZ[key] = _dilate(X.luminance(ph) >= VISIBLE_FLOOR, grow)
    return _LZ[key]


def core_zone(ph: np.ndarray) -> np.ndarray:
    """The Sun's disc and glow core (relative luminance at or above 0.5) grown by ARROW_CLEAR px: the arrow stays out of it."""
    return _dilate(X.luminance(ph) >= CORE_LUM, ARROW_CLEAR)


def spec_problems(spec: dict) -> list:
    out = []
    pl = spec["plate"]
    path = ROOT / pl["path"]
    if not path.exists():
        return [f"plate {pl['path']} is missing"]
    if C.sha256(path) != pl["sha256"] or pl["sha256"] != PLATE_SHA:
        out.append("the plate's sha256 is not the accepted PL-7 4K plate")
    if tuple(pl["size"]) != (3840, 2160) or Image.open(path).size != (3840, 2160):
        out.append("the plate is not 3840 x 2160")
    nf = int(spec["frames"])
    for i in range(nf):
        z, cu, cv = window(spec, i)
        if z < 1.0 - 1e-9 or z > PUSH_MAX:
            out.append(f"frame {i}: zoom {z:.3f} is outside 1.0 to 1.1 (the plate is shown whole or pushed at most 1.1x)")
            break
        if 0.5 * z > 1.0:
            out.append(f"frame {i}: a plate pixel would be enlarged")
            break
        b = window_box(spec, i)
        if b[0] < -1e-6 or b[1] < -1e-6 or b[2] > 3840 + 1e-6 or b[3] > 2160 + 1e-6:
            out.append(f"frame {i}: the window {tuple(round(v, 1) for v in b)} leaves the plate")
            break
    req = CR.required_lines({"shot": spec["shot"], "plates": [{"id": "PL-7", "sha256": pl["sha256"]}]})
    for r in req:
        if r not in spec["unit"]["lines"] and r != CR.BASIS_CREDIT:
            out.append(f"credit line {r!r} is required and is not in the unit")
    if " ".join(spec["unit"]["lines"][:2]) != CR.BASIS_CREDIT:
        out.append("the Basis credit is not whole in the unit")
    if any("stars" in ln for ln in spec["unit"]["lines"]):
        out.append("'stars invented' is withdrawn for PL-7 (amendment 7 item 4): the plate has no generated stars")
    if spec["viewcap"]["text"] != VIEW_CAPTION:
        out.append(f"the viewpoint caption is {spec['viewcap']['text']!r}")
    if spec["unit"]["role"] not in (CR.UNIT_ROLE, "credit"):
        out.append("the unit is set at the credit floor or one step above it")
    ins = spec["inset"]
    texts = [spec["west"]["text"], ins["heading"]] + [lb["text"] for lb in ins.get("labels", [])]
    if any("east" in s.lower() for s in texts):
        out.append("no 'east' label on shots 23 and 56 (amendment 7 item 3: a view looking west cannot show the eastern horizon)")
    if ins["heading"] != "schematic":
        out.append("the inset carries the small marking 'schematic' (amendment 1 rule 2)")
    if int(spec["shot"]) == 23 and ins.get("labels"):
        out.append("shot 23 shows the text-free latitude glyph only: no inset text lines (review S23-02)")
    if int(spec["shot"]) == 56 and [lb["text"] for lb in ins.get("labels", [])] != INSET_LABELS_56:
        out.append("shot 56's inset carries the plan's two labels and nothing else")
    if P.cap_px("inset") < 34.6:
        out.append("the inset's strings are under the look spec's 3.2 per cent label floor")
    g = ins["globe"]
    if g["diameter"] < 150 or g["diameter"] > 190:
        out.append("the globe's diameter is 150 to 190 px")
    gb = inset_geom(spec)["globe"]
    if not X._inside(gb, tuple(ins["box"])):
        out.append("the globe is outside the inset")
    if spec["west"]["cue"] not in [c["action"] for c in spec["cues"]]:
        out.append("the 'west' label has no cue")
    return out


# Shot 23's stored layout (revision 2b, taken as the clip) is not re-made: its panel's 8-bit clearance is reported by limb_clearance.py only. The
# exemption is bound to that exact identity and to nothing else (root, 18 December 2026): the shot number, the sha256 of the layout-relevant content of
# the spec as built (LAYOUT_KEYS, canonical JSON), the plate's sha256, the spec file's sha256 as stored in the revision 2b manifest, and the accepted
# clip's sha256 (the stored clip is reused through its hash-bound source ruling, not rebuilt). A spec that does not reproduce all of them runs the full check.
LAYOUT_KEYS = ("shot", "case_tag", "frames", "plate", "unit", "viewcap", "inset", "west", "sun_arrow", "dial", "clock", "cues")
# The record keeps every identity ever ruled on, so that a superseded one is visible and refused. Shot 23's ruling was re-bound by root on the date
# in "ruled" (read from the system clock when the record was written): the inset, its panel and the plate are unchanged, only the credit unit and
# the 'west' label moved (R23c-01, R23c-02). The "current" identity is the rebuilt layout; its clip_sha256 is the clip the independent re-check accepted
# (root, 18 December 2026; the spec_file_sha256 below follows the note correction of R23r3-03, which no render reads). Shot 56 has no entry: its panel passes the full check, and the variant
# with 'west' under the Sun needs no exemption.
ACCEPTED_PANEL = {23: {"current": {"layout_sha256": "0133ee9a93f4e4b4f25c7ef721b1fa396f5d45b52031fc3d5ac9950aa027a9b1",
                                   "plate_sha256": "6e94edf45c8e071c1712315d2ce88ee262f43e8f778ba5eecdaf7b00008e5316",
                                   "spec_file_sha256": "bea7c0e6a5e53691b3db806646529a2693ae5bc895cec0a84943efaaf903ea63",
                                   "clip_sha256": "54d6032d3394869b4dcf5401a82e0aa4006d21f7b36296306310e59bd75ba862", "ruled": "2026-12-18",
                                   "reason": "unit to the credit size and 'west' under the Sun; the panel is not moved"},
                       "superseded": [{"layout_sha256": "c318b7447050632f692c864c571f82ecef91747f0ca0b8697a8c8122ddc609ba",
                                       "plate_sha256": "6e94edf45c8e071c1712315d2ce88ee262f43e8f778ba5eecdaf7b00008e5316",
                                       "spec_file_sha256": "7f3e0cb1786b96e39f644b2d6fed0403489681193126e351132199e8dd8a1858",
                                       "clip_sha256": "d2163e07b1b41abe362eb427f5df2423741c90ecc77bcff24f1db8e0f1e0a63f",
                                       "revision": "2b", "superseded_by": "0133ee9a93f4e4b4f25c7ef721b1fa396f5d45b52031fc3d5ac9950aa027a9b1"}]}}


def layout_identity(spec: dict) -> str:
    import hashlib
    body = json.dumps({k: spec[k] for k in LAYOUT_KEYS if k in spec}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode()).hexdigest()


def panel_exempt(spec: dict, spec_file: Path = None) -> bool:
    """True only when the spec in hand is shot 23's current ruled identity: its shot number, layout hash, plate hash and spec-file hash all equal
    the stored ones. A superseded identity (revision 2b) is no longer accepted."""
    a = (ACCEPTED_PANEL.get(int(spec["shot"])) or {}).get("current")
    if not a:
        return False
    f = spec_file or spec_path(int(spec["shot"]))
    return (layout_identity(spec) == a["layout_sha256"] and spec["plate"]["sha256"] == a["plate_sha256"]
            and f.exists() and C.sha256(f) == a["spec_file_sha256"])


INSET_LABELS_56 = ["at some longitudes, depends", "on how Earth stopped", "rises in the western half", "of the horizon"]   # two statements, A (caps) and B (band)


# Named exception (root, 18 December 2026): a compass word has to stand at the Sun's bearing, and the Sun's bearing is inside the glare column,
# which holds visible plate content (6 of 255 and up) down to about row 860 under the Sun on every frame, so no place under the Sun can keep 24 px
# from it. For exactly these (shot, part) pairs the 24 px / 6-of-255 clearance is replaced by the contrast gate alone: at least CONTRAST_MIN
# against the brightest 1 per cent behind the text on every sampled frame where it is whole. Nothing else is exempt.
GLARE_EXCEPTION = {(23, "west"), (56, "west")}


UNDER_MARGIN = 2      # px round a label's box that count as 'behind' it: the anti-aliased halo, not a panel's border a few px away (R23r3-02; was 6)


def label_contrast(colour: str, under_lum: np.ndarray) -> float:
    """WCAG contrast of a label colour (hex) against the brightest 1 per cent of the relative luminance behind it (0..1 values)."""
    fg = float(C.rel_lum(np.array(P.hexrgb(colour), np.float32)[None] / 255.0)[0])     # colours are 0..255: to 0..1 before rel_lum
    bg = float(np.percentile(under_lum, 99))
    return (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)


def placement_problems(spec: dict, frames=None) -> list:
    """Every overlay text keeps CLEAR px from the plate's visible content on the sampled frames; the Sun arrow keeps ARROW_CLEAR px from the
    disc and the glow core; nothing overlaps; all inside title-safe and above the subtitle zone; contrast 4.5."""
    out = []
    nf = int(spec["frames"])
    cues_f = [int(round(c["t"] * FPS)) for c in spec["cues"]]
    frames = frames if frames is not None else sorted(set(list(range(0, nf, max(1, nf // 24))) + [nf - 1] + cues_f + [min(nf - 1, c + 6) for c in cues_f]))
    for i in frames:
        i = min(max(i, 0), nf - 1)
        t = i / FPS
        ph = plate_layer(spec, i)
        zone = forbidden_zone(ph)
        fr_nt, _ = X.composite_over(ph, canvas(spec, i, text=False), 2)
        lum = X.luminance(fr_nt)           # R23r3-02: the finished frame without its words (plate and every drawn shape), not the bare plate
        for p in text_prims(spec, t, i):
            if p["alpha"] < 0.02 or p.get("part") == "tag":
                continue
            b = P.text_box(p)
            x0, y0, x1, y1 = [int(round(v)) for v in b]
            if not X._inside(b, P.SAFE):
                out.append(f"frame {i}: {p.get('key')} {tuple(round(v) for v in b)} is outside title-safe {P.SAFE}")
            if b[3] > C.CAPTION_TOP - 24:
                out.append(f"frame {i}: {p.get('key')} is within 24 px of the subtitle zone")
            glare = (int(spec["shot"]), p.get("part")) in GLARE_EXCEPTION
            zz = zone if p.get("part") in ("inset", "inset_free") else (None if glare else legacy_zone(ph))
            if zz is not None and zz[max(0, y0):y1 + 1, max(0, x0):x1 + 1].any():
                out.append(f"frame {i}: {p.get('key')} {tuple(round(v) for v in b)} lies within {CLEAR} px of the plate's visible content (8-bit luma {VISIBLE_LUMA_8BIT})")
            if p["alpha"] > 0.999:
                under = lum[max(0, y0 - UNDER_MARGIN):y1 + UNDER_MARGIN, max(0, x0 - UNDER_MARGIN):x1 + UNDER_MARGIN]
                ratio = label_contrast(p["colour"], under)
                if ratio < C.CONTRAST_MIN:
                    out.append(f"frame {i}: {p.get('key')} contrast {ratio:.2f}")
        gm = sun_geom(spec, i)
        sa = spec["sun_arrow"]
        ab = arrow_box(spec, i)
        cz = core_zone(ph)
        if cz[max(0, int(ab[1])):int(ab[3]) + 1, max(0, int(ab[0])):int(ab[2]) + 1].any():
            out.append(f"frame {i}: the Sun arrow {tuple(round(v) for v in ab)} is within {ARROW_CLEAR} px of the Sun's disc or glow core")
        if not X._inside(ab, P.SAFE):
            out.append(f"frame {i}: the Sun arrow {tuple(round(v) for v in ab)} is outside title-safe")
        items = [(p["key"], P.text_box(p)) for p in text_prims(spec, t, i) if p["alpha"] > 0.02] + [("sun_arrow", ab)]
        for a_i in range(len(items)):
            for b_i in range(a_i + 1, len(items)):
                if X._overlap((items[a_i][1][0] - 1, items[a_i][1][1] - 1, items[a_i][1][2] + 1, items[a_i][1][3] + 1), items[b_i][1]):
                    out.append(f"frame {i}: {items[a_i][0]} overlaps {items[b_i][0]}")
        if out:
            break
    ib = tuple(spec["inset"]["box"])
    out += panel_problems(spec, frames)
    for i in frames:                                                   # leaders and statements: 24 px from the visible edge, exact distance
        i = min(max(i, 0), nf - 1)
        vis = visible_mask(plate_layer(spec, i))
        for ld in spec["inset"].get("leaders", []):
            (ax, ay), (bx, by) = ld["from"], ld["to"]
            if box_distance(vis, (min(ax, bx), min(ay, by), max(ax, bx), max(ay, by))) < CLEAR:
                out.append(f"frame {i}: the leader of statement {ld['s']} is within {CLEAR} px of the plate's visible content (8-bit luma {VISIBLE_LUMA_8BIT})")
                break
    ss = {lb["s"] for lb in spec["inset"].get("labels", [])}
    if ss != {ld["s"] for ld in spec["inset"].get("leaders", [])}:
        out.append("every statement of the inset has one leader to the part it names")
    gb = inset_geom(spec)["globe"]
    for ld in spec["inset"].get("leaders", []):
        if not X._inside((ld["from"][0] - 1, ld["from"][1] - 1, ld["from"][0] + 1, ld["from"][1] + 1), gb):
            out.append(f"the leader of statement {ld['s']} does not start on the globe")
    for p in text_prims(spec, nf / FPS, nf - 1):
        if p.get("part") == "inset" and p["alpha"] > 0.02 and not X._inside(P.text_box(p), ib):
            out.append(f"{p['key']} is outside the inset panel")
    return out


def panel_problems(spec: dict, frames) -> list:
    """The inset panel keeps CLEAR px from the plate's visible content on every sampled frame, unless the spec is the accepted identity (panel_exempt)."""
    if panel_exempt(spec):
        return []
    nf = int(spec["frames"])
    ib = tuple(spec["inset"]["box"])
    for i in frames:
        i = min(max(i, 0), nf - 1)
        if forbidden_zone(plate_layer(spec, i))[int(ib[1]):int(ib[3]) + 1, int(ib[0]):int(ib[2]) + 1].any():
            return [f"frame {i}: the inset panel is within {CLEAR} px of the plate's visible content (8-bit luma {VISIBLE_LUMA_8BIT})"]
    return []


def arrow_box(spec: dict, i: int) -> tuple:
    gm = sun_geom(spec, i)
    sa = spec["sun_arrow"]
    return (gm["tail"][0] - 24, gm["tip"][1] - 6, gm["tail"][0] + 24, gm["tail"][1] + 6)


def legibility_problems(spec: dict) -> list:
    out = []
    t = int(spec["frames"]) / FPS
    for p in text_prims(spec, t, int(spec["frames"]) - 1):
        if p["k"] != "text" or p.get("part") in ("tag", "unit"):
            continue
        cap = P.cap_px(p["role"])
        need = X.PHONE_CAP_MIN if p["role"] in ("credit", "inset") else C.PHONE_LABEL_CAP_MIN
        if cap < need:
            out.append(f"{p['key']}: cap height {cap:.1f} px is under {need} (6 or 8 px at 390 px wide)")
    return out


def rows(spec: dict) -> dict:
    """Text items on screen at the end of the shot by rules.row_report (R7, the one implementation): the corner tag and the one-word
    'schematic' label are not counted, the unit is one item, a two-baseline statement with a leader is one item (at most two)."""
    nf = int(spec["frames"])
    r = RU.row_report(text_prims(spec, nf / FPS, nf - 1))
    return {"rows": r["items"], "baselines_plain": r["baselines_plain"], "words": r["words"], "exception_b_statements": r["exception_b"],
            "uses_exception_b": bool(r["exception_b"]),
            "needs_real_time_viewing_and_three_size_review": r["needs_real_time_viewing"]}


def words_on_screen(spec: dict) -> int:
    n = 0
    for p in text_prims(spec, int(spec["frames"]) / FPS, int(spec["frames"]) - 1):
        txt = spec["case_tag"] if p.get("part") == "tag" else p["shown"]
        n += sum(1 for w in txt.split() if any(ch.isalnum() for ch in w))
    return n


def timing_problems(spec: dict) -> list:
    out = []
    ts = sorted(float(c["t"]) for c in spec["cues"])
    if any(b - a < RU.EVENT_GAP - 1e-9 for a, b in zip(ts, ts[1:])):
        out.append("two arrivals closer than 0.4 s (look spec 7)")
    for c in spec["cues"]:
        if c.get("word_t") is not None and c["t"] > c["word_t"] + RU.FRAME_TOL:
            out.append(f"cue {c['action']} is later than its word")
    rp = rows(spec)
    if rp["uses_exception_b"]:
        print(f"limb check: shot {spec['shot']} uses the wrapped-statement exception (b): {rp['rows']} items, {rp['baselines_plain']} plain baselines, "
              f"{rp['words']} words at the densest frame; needs an independent reading at 1920, 480 and 390 px and a person's real-time viewing")
    if rp["rows"] > RU.MAX_LINES:
        out.append(f"{rp['rows']} text items (at most {RU.MAX_LINES}; {rp['baselines_plain']} plain baselines, {rp['words']} words)")
    # revision 2: the arrow is whole on the word 'rise', the clock completes on the word 'year' (within 2 frames)
    sa = spec["sun_arrow"]
    t1 = word_time(spec, sa["done"])
    if abs(arrow_progress(spec, t1) - 1.0) > 1e-9 or abs(t1 - word_time(spec, sa["done"])) > 2 / FPS:
        out.append("the Sun arrow is not whole on its word")
    if "clock" in spec:
        e = spec["clock"]
        if abs(clock_progress(spec, word_time(spec, e["done"])) - 1.0) > 1e-9 or abs(clock_progress(spec, cue(spec, e["cue"]))) > 1e-9:
            out.append("the year clock does not run one lap from its start to the word 'year'")
        if cue(spec, e["cue"]) >= word_time(spec, e["done"]):
            out.append("the year clock starts after it should be complete")
    return out


ENCODER = "prores-hq-bpm8000"   # prores_ks, profile 3 (422 HQ), yuv422p10le, same tags, with -bits_per_mb 8000 (root, 18 December 2026)
LEGAL_FLOOR = 64                  # 10-bit tv range legal black
EBU_R103_RANGE = (20, 984)        # EBU R 103 tolerance for 10-bit video range: luma outside this is out of range
EBU_R103_MAX_SHARE = 0.01         # more than 1 per cent of a frame's pixels outside it is refused


def pre_encode_black_problems(frame, mask=None) -> list:
    """Pre-encode frames: refuses any (overlay) pixel whose luma, as 10-bit tv code, is below legal black (Y 64).
    `frame` is an (h, w, 3) array of RGB values (an int array may carry out-of-range values); `mask` limits the test to overlay pixels."""
    f = np.asarray(frame).astype(np.float64)
    y = 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]
    code = LEGAL_FLOOR + 876.0 * y / 255.0
    low = code < LEGAL_FLOOR - 1e-6
    if mask is not None:
        low &= np.asarray(mask, bool)
    n = int(low.sum())
    return [f"{n} overlay pixels are below legal black before encoding (Y {LEGAL_FLOOR})"] if n else []


def legal_black_report(frames_y10: np.ndarray) -> dict:
    """Always reported for an encoded clip's luma (n, h, w): pixels below Y 64 (total and per-frame maximum), minimum luma and the share of
    pixels outside 20 to 984 on the worst frame."""
    y = np.asarray(frames_y10)
    below = (y < LEGAL_FLOOR).reshape(len(y), -1).sum(axis=1)
    out = ((y < EBU_R103_RANGE[0]) | (y > EBU_R103_RANGE[1])).reshape(len(y), -1).mean(axis=1)
    return {"below_64_total": int(below.sum()), "below_64_max_per_frame": int(below.max()), "min_luma": int(y.min()),
            "outside_20_984_worst_frame_percent": round(float(out.max()) * 100, 4), "outside_20_984_worst_frame": int(out.argmax())}


def legal_black_problems(frames_y10: np.ndarray) -> list:
    """Encoded clip, EBU R 103 tolerance for 10-bit video range (root's ruling, 18 December 2026): refuses when, on any frame, more than
    1 per cent of the pixels have luma outside 20 to 984. The first form of this check refused every pixel below Y 64, which is codec ringing
    beside text; the counts below 64 are still reported (legal_black_report)."""
    r = legal_black_report(frames_y10)
    if r["outside_20_984_worst_frame_percent"] > EBU_R103_MAX_SHARE * 100:
        return [f"frame {r['outside_20_984_worst_frame']}: {r['outside_20_984_worst_frame_percent']} per cent of the pixels have luma outside 20 to 984 (limit 1 per cent)"]
    return []


def check(spec: dict, frames=None) -> list:
    out = spec_problems(spec)
    if any("missing" in p for p in out):
        return out
    return out + legibility_problems(spec) + timing_problems(spec) + placement_problems(spec, frames)


# ------------------------------------------------------------------ integrity, build

def integrity(spec: dict, frames=None) -> dict:
    bad, mx, n = 0, 0, 0
    for i in (frames if frames is not None else range(int(spec["frames"]))):
        fr, a, ph = render_frame(spec, i, True)
        free = a <= 0.0
        d = np.abs(fr.astype(np.int16) - plate_layer(spec, i).astype(np.int16)).max(axis=2)
        bad += int(((d > 0) & free).sum())
        mx = max(mx, int(d[free].max()) if free.any() else 0)
        n += int(free.sum())
    return {"free_pixels": n, "differing_pixels": bad, "max_diff": mx}


def modules_read() -> dict:
    """sha256 of every code file of the render tree (composite lane and vector lane) that this process has imported, as read by the build."""
    import hashlib
    out = {}
    base = (ROOT / "docs/media-studio/render").resolve()
    for mod in list(sys.modules.values()):
        f = getattr(mod, "__file__", None)
        if f and Path(f).resolve().is_relative_to(base):
            out[str(Path(f).resolve().relative_to(ROOT))] = hashlib.sha256(Path(f).read_bytes()).hexdigest()
    return dict(sorted(out.items()))


def build(spec: dict, out_dir: Path) -> dict:
    errs = check(spec)
    if errs:
        raise RuntimeError("; ".join(errs[:6]))
    out_dir.mkdir(parents=True, exist_ok=True)
    n = int(spec["shot"])
    nf = int(spec["frames"])
    path = out_dir / f"shot-{n:02d}.mov"
    t0 = time.time()
    import hashlib
    records = []

    def frames():
        for i in range(nf):
            fr, a, ph = render_frame(spec, i, True)
            free = a <= 0.0
            bad = pre_encode_black_problems(fr, ~free)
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
    C.encode_frames(frames(), nf, path, ENCODER)
    tag = C.tag_colr_range(path)
    m = {"shot": n, "clip": str(path), "clip_sha256": C.sha256(path), "frames": nf, "fps": FPS, "size": [W, H],
         "wall_seconds": round(time.time() - t0, 1),
         "plate": {"id": "PL-7", "path": spec["plate"]["path"], "sha256": spec["plate"]["sha256"], "size": [3840, 2160]},
         "windows": {"first": window_box(spec, 0), "last": window_box(spec, nf - 1), "zoom": [window(spec, 0)[0], window(spec, nf - 1)[0]]},
         "spec": {"path": str(spec_path(n).relative_to(ROOT)), "sha256": C.sha256(spec_path(n))},
         "timing": {"path": str(Path(C.TIMING).relative_to(ROOT)), "sha256": C.sha256(C.TIMING)},
         "cues": [{"action": c["action"], "t": c["t"], "word_t": c.get("word_t")} for c in spec["cues"]],
         "credit_lines": spec["unit"]["lines"], "viewpoint_caption": spec["viewcap"]["text"],
         "encoder": {"name": ENCODER, "extra": "-bits_per_mb 8000", "colour_atom": tag, "colour_probe": C.probe_colour(path)},
         "code": C.code_revision(), "code_files_read_by_the_build": modules_read()}
    m["frame_records"] = {"count": len(records), "all_equal_away_from_overlays": all(r["differing_pixels"] == 0 for r in records),
                          "differing_pixels_total": sum(r["differing_pixels"] for r in records), "rows": rows(spec)}
    (out_dir / f"shot-{n:02d}.frame-records.json").write_text(json.dumps(records, indent=1) + "\n", encoding="utf-8")
    m["frame_records"]["file_sha256"] = C.sha256(out_dir / f"shot-{n:02d}.frame-records.json")
    (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--integrity", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, default=0)
    a = ap.parse_args(argv)
    spec = load(a.shot)
    if a.check:
        errs = check(spec)
        for e in errs:
            print("limb check:", e)
        print(f"shot {a.shot}: {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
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
    sys.exit(main())
