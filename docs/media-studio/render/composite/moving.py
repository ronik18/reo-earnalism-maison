#!/usr/bin/env python3
"""Moving-clip shots: 01 (MV-1 file numbers 1-251), 37 (MV-3 70-209), 59 (MV-3 1-69) and 61 (MV-3 70-223), 1920 x 1080 (contract v3/v4; amendments 2, 6, 7).

  moving.py N --check | --out DIR | --integrity | --report | --still DIR --frame F      (N = 1, 37, 59 or 61; run with python -I)

The picture layer is the rendered frame of the clip, taken whole (shot 01: the render is 1920 x 1080 and is used 1:1, no resampling at all) or
cut by a locked window of at most 1.15 times (MV-3 is 2560 x 1440) and resampled with Lanczos to 1920 x 1080, and nothing else: no finish,
no grain, no dither, no enlargement of a rendered pixel. Every output frame names the input file it was cut from (one input per output frame,
in order, none repeated or dropped) and records that file's sha256; MV-3 members are verified against the MANIFEST.json of their batch tar.
The overlays (corner tag, the credit unit, texts, panels, markers, arrows, leaders and the cross-section inset) are drawn on a 2x canvas and
composited with straight alpha; where an overlay's alpha is zero the frame is the resampled input exactly (`integrity`). Ground marks (the
'you' marker, the east arrows, the sea arrows, the leaders' targets) are placed from the render's own camera and spin (earth_spec.py, read
only), frame by frame. Maker's state: engineering clips, not accepted shots. Nothing here decides a rule: the row rule, the clearance rule and
the type roles are those of rules.py, limbshots.py and pkgb.py, read only.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import io
import json
import math
import os
import re
import sys
import tarfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vector"))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import limbshots as L      # noqa: E402  (this lane, read only: clearance floor, legal-black rules, encoder name, module list)
import photo as X          # noqa: E402
import pkgb as B           # noqa: E402  (this lane: drawing tiles, polylines, discs)
import composite as C      # noqa: E402
import credits as CR       # noqa: E402
import pictures as P       # noqa: E402
import rules as RU         # noqa: E402
import tokens as K         # noqa: E402
import earth_spec as ES    # noqa: E402  (the render's own camera and spin model, read only)

ROOT = C.ROOT
W, H, FPS = C.W, C.H, C.FPS
S2 = 2
CLEAR = 24
SHOTS = (1, 5, 7, 13, 37, 59, 61, 64)
OUT_S = 0.2                         # a statement that leaves is gone before the next one begins to arrive
MV1_DIR_ENV = "EAV_MV1_FRAMES"
MV1_DIR_DEFAULT = "/tmp/claude-0/s/225564268549/scratchpad/moving/full/mv-1"
MV3_DIR = ROOT / "production/audiovisual/earth-stops/media/moving-mv3-second-host-batches"
SIDEREAL_DAY_S = 86164.2            # F-02.2 (the direction manifest's time-lapse factor)
CROP_MAX = 1.15 + 1e-9              # the order's limit for MV-3 (no enlargement beyond a 1.15 crop)
MV2_DIR = ROOT / "production/audiovisual/earth-stops/media/moving-mv2-second-host"
CROP_MAX_MV2 = 1.25 + 1e-9          # amendment 7 item 7: a crop of no more than 1.25 on MV-2 (rendered at 2560 x 1440, so the delivery frame never enlarges a pixel)
DRIFT_CLOUD_LINE = "cloud drift: time-lapse illustration, not a model"      # MV-2's cloud shell drifts (6 deg/s): the held-cloud line would be false there (shot 02's credit line)
TIME_LAPSE_LABEL = "time-lapse: about 1,400 times real speed"
HELD_CLOUD_LINE = "cloud map held fixed: weather not animated"
CONTRACT = ROOT / "production/audiovisual/earth-stops/prove/contract-v4.json"      # frozen, read only
CONTRACT_SENTENCE_SCENE = {37: "es09"}         # shot -> the contract scene whose must_show carries the plain-text line for that shot


def plain_hyphen_for(fn):
    """Run fn(spec, ...) with the text layout's plain-hyphen switch (pictures.plain_hyphen, off by default) set from the spec's `plain_hyphen`
    key, for that shot's drawing and measuring only; the previous setting is restored afterwards."""
    @functools.wraps(fn)
    def wrapper(spec, *a, **k):
        with P.plain_hyphen(bool(spec.get("plain_hyphen"))):
            return fn(spec, *a, **k)
    return wrapper


def spec_path(n):
    return HERE / "shots" / f"shot-{n:02d}.json"


# ------------------------------------------------------------------ the frozen contract (read only)
def contract_sentence(shot: int):
    """The plain-text sentence the frozen contract requires for the shot, read from its scene's must_show item ("The plain text line '...',
    not set as a quotation"); None for a shot the contract holds no such line for. The spec's own required_sentence is only a cross-check."""
    sid = CONTRACT_SENTENCE_SCENE.get(int(shot))
    if sid is None:
        return None
    c = json.loads(CONTRACT.read_text(encoding="utf-8"))
    sc = next(x for x in c["scenes"] if x["scene"] == sid)
    item = next(m for m in sc["must_show"] if "plain text line '" in m)
    m = re.search(r"plain text line '(.+?)', not set as a quotation", item)
    if not m:
        raise ValueError(f"contract scene {sid}: the plain text line is not quoted as expected")
    return m.group(1)


def expected_sentence(spec) -> str:
    cs = contract_sentence(spec["shot"])
    return cs if cs is not None else spec.get("required_sentence", "")


# ------------------------------------------------------------------ the spec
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
    s["timing_row"] = {k: row[k] for k in ("shot", "frames", "duration_s", "start_frame")}
    for k, v in raw.items():
        if k not in s or k in ("plate", "unit", "elements", "notes", "kind", "plates", "plan_text", "strings", "source", "plan_row", "required_lines", "required_sentence"):
            s[k] = v
    return s


def cue(spec, a):
    return None if a is None else C.cue_time(spec, a)


def word_t(spec, action) -> float:
    if action.startswith("w:"):
        return float(next(t for w, t in spec["shot_words"] if RU.RT.norm(w) == RU.RT.norm(action[2:])))
    c = next(c for c in spec["cues"] if c["action"] == action)
    return float(c.get("word_t") if c.get("word_t") is not None else c["t"])


def fade_in(spec, action, t):
    return 1.0 if action is None else X.ease_in(t, cue(spec, action))


def fade_out(spec, action, t):
    """1 before the leaving cue's fade-out window, 0 after it. The window ends when the next arrival's fade-in begins (cue minus LEAD)."""
    if action is None:
        return 1.0
    end = cue(spec, action) - RU.LEAD
    return 1.0 - P.ease((t - (end - OUT_S)) / OUT_S)


def alpha_of(spec, e, t):
    if e.get("morph_in"):
        m = next(q for q in spec["elements"] if q["id"] == e["morph_in"])
        return xfade_bar(morph_state(spec, m, t)[1]) * fade_out(spec, e.get("out"), t)
    return fade_in(spec, e.get("cue"), t - arrival_delay(e)) * fade_out(spec, e.get("out"), t)


def arrival_delay(e) -> float:
    """Seconds an element enters after its cue (`delay_s`, 0 unless the spec gives it): two elements of one cue are staggered so that they do
    not arrive in the same frame (look spec 7: at most one new element in any 0.4 s). The cue itself stays on its word."""
    return float(e.get("delay_s") or 0.0)


def arrivals(spec) -> list:
    """The times something new arrives: every cue, and every element that enters `delay_s` after its cue."""
    ts = {round(float(c["t"]), 4) for c in spec["cues"]}
    ts |= {round(cue(spec, e["cue"]) + arrival_delay(e), 4) for e in spec["elements"] if e.get("cue") and arrival_delay(e) > 0}
    return sorted(ts)


def sweep(spec, a0, a1, t, seconds=None):
    """0..1 progress of a drawn path from its cue a0 to a1 (a cue or word, or "end" for the shot's last frame); with `seconds` (a path's
    `sweep_s`) the draw takes that long from the cue instead, so a path cued on the shot's last word is whole before the cut."""
    t0 = cue(spec, a0)
    if seconds:
        return P.ease((t - t0) / max(float(seconds), 1e-6))
    t1 = int(spec["frames"]) / FPS if a1 == "end" else word_t(spec, a1)
    return P.ease((t - t0) / max(t1 - t0, 1e-6))


# ------------------------------------------------------------------ the input frames
class SourceError(RuntimeError):
    pass


def mv1_dir() -> Path:
    return Path(os.environ.get(MV1_DIR_ENV, MV1_DIR_DEFAULT))


_MV3 = {"tars": {}, "man": {}}


def _mv3_tar(n: int):
    lo = ((n - 1) // 54) * 54 + 1
    path = MV3_DIR / f"mv-3-frames-{lo:04d}-{lo + 53:04d}.tar"
    if not path.exists():                    # batches 271-324 were received in two parts (0271-0313, 0314-0324): find the tar that holds n by its name
        for cand in sorted(MV3_DIR.glob("mv-3-frames-*-*.tar")):
            a, b = (int(v) for v in cand.stem.rsplit("-", 2)[1:])
            if a <= n <= b:
                path = cand
                break
    if path not in _MV3["tars"]:
        if not path.exists():
            raise SourceError(f"{path.name} is missing")
        tf = tarfile.open(path)
        man = json.loads(tf.extractfile("MANIFEST.json").read())
        _MV3["tars"][path] = tf
        _MV3["man"][path] = {int(f["frame"]): f for f in man["frames"]}
    return path, _MV3["tars"][path], _MV3["man"][path]


_MV2 = {"idx": None, "tars": {}}


def _mv2_index() -> dict:
    """frame number -> (tar path, MANIFEST.json record) over every MV-2 tar held (the admission tar names frames 1 and 119, the batches the rest)."""
    if _MV2["idx"] is None:
        idx = {}
        for tp in sorted(MV2_DIR.glob("mv-2-*frames-*.tar")):
            with tarfile.open(tp) as tf:
                man = json.loads(tf.extractfile("MANIFEST.json").read())
            for f in man["frames"]:
                idx.setdefault(int(f["frame"]), (tp, f))
        _MV2["idx"] = idx
    return _MV2["idx"]


def _mv2_tar(tp: Path):
    if tp not in _MV2["tars"]:
        _MV2["tars"][tp] = tarfile.open(tp)
    return _MV2["tars"][tp]


def mv2_missing(spec, frames=None) -> list:
    """Input file numbers the shot needs that no held MV-2 tar carries, as (first, last) ranges."""
    a = int(spec["source"]["file_first"])
    n = int(frames if frames is not None else proof_limit(spec))
    held = _mv2_index()
    miss = [k for k in range(a, a + n) if k not in held]
    out = []
    for k in miss:
        if out and out[-1][1] == k - 1:
            out[-1][1] = k
        else:
            out.append([k, k])
    return [tuple(r) for r in out]


def input_file(spec, i: int) -> int:
    return int(spec["source"]["file_first"]) + i


_FRAME = {}


def input_frame(spec, i: int):
    """(RGB uint8 array at the source size, record) for output frame i. MV-3 members are checked against their batch MANIFEST.json."""
    n = input_file(spec, i)
    key = (spec["source"]["clip"], n)
    if key in _FRAME:
        return _FRAME[key]
    clip = spec["source"]["clip"]
    if clip == "MV-1":
        p = mv1_dir() / f"mv-1_{n:04d}.png"
        if not p.exists():
            raise SourceError(f"{p} is missing")
        data = p.read_bytes()
        rec = {"file": f"mv-1_{n:04d}.png", "number": n, "png_sha256": hashlib.sha256(data).hexdigest(),
               "verified_against": "computed only (no batch manifest for this range)"}
    elif clip == "MV-2":
        ent = _mv2_index().get(n)
        if ent is None:
            raise SourceError(f"frames {n} to {n} not held (no MV-2 tar names frame {n})")
        tp, m = ent
        name = m["path"]
        data = _mv2_tar(tp).extractfile(name).read()
        sha = hashlib.sha256(data).hexdigest()
        if m["PNG_sha256"] != sha:
            raise SourceError(f"{name}: sha256 {sha} is not the one in {tp.name} MANIFEST.json")
        rec = {"file": name, "number": n, "png_sha256": sha, "verified_against": f"{tp.name} MANIFEST.json (PNG_sha256)",
               "batch_rgb_sha256": m.get("RGB_sha256")}
    else:
        tp, tf, man = _mv3_tar(n)
        name = f"mv-3_{n:04d}.png"
        data = tf.extractfile(name).read()
        m = man.get(n)
        sha = hashlib.sha256(data).hexdigest()
        if m is None or m["PNG_sha256"] != sha:
            raise SourceError(f"{name}: sha256 {sha} is not the one in {tp.name} MANIFEST.json")
        rec = {"file": name, "number": n, "png_sha256": sha, "verified_against": f"{tp.name} MANIFEST.json (PNG_sha256)",
               "batch_rgb_sha256": m.get("RGB_sha256")}
    arr = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"), dtype=np.uint8)
    rec["rgb_sha256"] = hashlib.sha256(arr.tobytes()).hexdigest()
    if rec.get("batch_rgb_sha256") is not None and rec["batch_rgb_sha256"] != rec["rgb_sha256"]:
        raise SourceError(f"{rec['file']}: decoded RGB sha256 differs from the batch manifest")
    if tuple(arr.shape[1::-1]) != tuple(spec["source"]["size"]):
        raise SourceError(f"{rec['file']}: size {arr.shape[1]} x {arr.shape[0]}, the spec says {spec['source']['size']}")
    if len(_FRAME) > 3:
        _FRAME.clear()
    _FRAME[key] = (arr, rec)
    return _FRAME[key]


PROOF_ENV = "MOVING_PROOF_FRAMES"


def proof_limit(spec) -> int:
    """The number of frames a PROOF covers: all of them unless MOVING_PROOF_FRAMES is set (a shot whose last input files have not arrived). Never set for a clip."""
    nf = int(spec["frames"])
    v = os.environ.get(PROOF_ENV)
    return min(nf, int(v)) if v else nf


def window_box(spec, i=0) -> tuple:
    sw, sh = spec["source"]["size"]
    w = spec["source"].get("window") or {"zoom": 1.0, "origin": [0, 0]}
    z = float(w["zoom"])
    x0, y0 = w["origin"]
    if w.get("zoom_end") is not None:        # a moving window (shot 64's reverse push): the zoom runs from zoom to zoom_end over the shot's frames, eased, the box centred
        n = max(int(spec.get("frames", 2)) - 1, 1)
        p = 0.5 - 0.5 * math.cos(math.pi * min(max(i / n, 0.0), 1.0))
        z = z + (float(w["zoom_end"]) - z) * p
        x0, y0 = (sw - sw / z) / 2.0, (sh - sh / z) / 2.0
        if w.get("origin_end") is not None:  # a push toward a place (shot 05: toward the equator, the box's bottom edge kept on the frame's): the origin runs from `origin` to `origin_end` on the same easing
            ox, oy = w["origin"]
            ex, ey = w["origin_end"]
            x0, y0 = float(ox) + (float(ex) - float(ox)) * p, float(oy) + (float(ey) - float(oy)) * p
    return (float(x0), float(y0), x0 + sw / z, y0 + sh / z)


def is_identity(spec) -> bool:
    sw, sh = spec["source"]["size"]
    return (sw, sh) == (W, H) and window_box(spec) == (0.0, 0.0, float(sw), float(sh))


def plate_layer(spec, i: int) -> np.ndarray:
    arr, _ = input_frame(spec, i)
    if is_identity(spec):
        return arr
    return np.asarray(Image.fromarray(arr).resize((W, H), Image.LANCZOS, box=window_box(spec, i)), dtype=np.uint8)


# ------------------------------------------------------------------ the render's own camera
_GEO = {}


def geo(spec):
    p = ROOT / spec["source"]["shot_file"]
    if p not in _GEO:
        v = ES.load(str(p), require_files=False)
        cam = v["camera"]
        _GEO[p] = (v, ES.camera_basis(cam), cam)
    return _GEO[p]


def spin_seconds_per_turn(spec) -> float:
    v, _, _ = geo(spec)
    rate = float(v["spin"]["rate_deg_per_s"][0][1])
    if rate == 0.0 and spec["source"]["clip"] == "MV-2":      # the ground stands still: the time-lapse is the cloud shell's drift
        rate = float(v["spin"]["cloud_rate_deg_per_s"][0][1])
    return 360.0 / rate


def time_lapse_factor(spec) -> float:
    return SIDEREAL_DAY_S / spin_seconds_per_turn(spec)


def screen(spec, i: int, lon: float, lat: float, radius: float = 1.0):
    """Delivery-frame position of a ground point at output frame i, and whether it faces the camera."""
    v, Bm, cam = geo(spec)
    n = input_file(spec, i)
    pw = ES.world_point(v, lon, lat, radius, ES.frame_time_s(v, n))
    d = [pw[k] - cam["position"][k] for k in range(3)]
    Xc = sum(d[k] * Bm[k][0] for k in range(3))
    Yc = sum(d[k] * Bm[k][1] for k in range(3))
    Zc = sum(d[k] * Bm[k][2] for k in range(3))
    sw, sh = spec["source"]["size"]
    f = cam["lens_mm"] / cam.get("sensor_mm", 36.0) * sw
    sx, sy = sw / 2 + f * Xc / (-Zc), sh / 2 - f * Yc / (-Zc)
    bx0, by0, bx1, by1 = window_box(spec, i)
    facing = sum(pw[k] * cam["position"][k] for k in range(3)) > radius * radius
    return ((sx - bx0) * W / (bx1 - bx0), (sy - by0) * H / (by1 - by0)), facing


def path_points(spec, e, i: int):
    """Screen points of a geo path (a parallel from lon0 to lon1 at lat). 'locked' paths are computed once, at the frame of their cue."""
    fi = (int(round(cue(spec, e["cue"]) * FPS)) if e.get("cue") else 0) if e.get("locked") else i
    fi = min(max(fi, 0), int(spec["frames"]) - 1)
    n = 24
    return [screen(spec, fi, e["lon0"] + (e["lon1"] - e["lon0"]) * k / n, e["lat"]) for k in range(n + 1)]


# ------------------------------------------------------------------ drawing
def geo_arrow(cv, spec, e, t, i):
    a = alpha_of(spec, e, t)
    if a <= 0.003:
        return
    pts = path_points(spec, e, i)
    g = sweep(spec, e["cue"], e["done"], t, e.get("sweep_s")) if e.get("done") else 1.0
    a = fade_out(spec, e.get("out"), t) if e.get("done") else a
    if e.get("shrink"):                      # the arrow stands whole and shortens at its cue (shot 61, [slowing]): a schematic change, no figure
        sh_ = e["shrink"]
        g *= 1.0 - (1.0 - float(sh_["to"])) * P.ease((t - cue(spec, sh_["cue"])) / float(sh_["seconds"]))
    xy = [p for p, ok in pts if ok]
    if len(xy) < 2 or g <= 0.003 or a <= 0.003:
        return
    seg = [0.0]
    for p0, p1 in zip(xy, xy[1:]):
        seg.append(seg[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    tot = seg[-1] * g
    use = [xy[0]]
    for k in range(1, len(xy)):
        if seg[k] <= tot:
            use.append(xy[k])
        else:
            f = (tot - seg[k - 1]) / max(seg[k] - seg[k - 1], 1e-9)
            use.append((xy[k - 1][0] + (xy[k][0] - xy[k - 1][0]) * f, xy[k - 1][1] + (xy[k][1] - xy[k - 1][1]) * f))
            break
    if len(use) < 2:
        return
    if e.get("headless"):                    # an outline, not an arrow (shot 05: the ground's outline along the equator): the drawn part of the path, no head
        colour = e.get("colour", K.INK)
        if e.get("keyline"):
            B.poly(cv, use, e.get("keyline_colour", K.BG), a * 0.85, e.get("width", 8) + 2 * float(e["keyline"]))
        B.poly(cv, use, colour, a, e.get("width", 8))
        return
    tip, prev = use[-1], use[-2]
    ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
    hl, w = e.get("head", 30), e.get("width", 8)
    base = (tip[0] - hl * math.cos(ang), tip[1] - hl * math.sin(ang))
    body = [p for p in use[:-1] if math.hypot(p[0] - tip[0], p[1] - tip[1]) > hl * 0.8] + [base]
    colour = e.get("colour", K.SKY)
    wing = hl * 0.62
    pa = (base[0] + wing * math.sin(ang), base[1] - wing * math.cos(ang))
    pb = (base[0] - wing * math.sin(ang), base[1] + wing * math.cos(ang))
    if e.get("keyline"):
        # a thin dark keyline under the stroke and the head, so a blue arrow reads at 390 px over bright cloud (R37-05); the arrow itself is unchanged
        kl, kc = float(e["keyline"]), e.get("keyline_colour", K.BG)
        if len(body) >= 2:
            B.poly(cv, body, kc, a * 0.85, w + 2 * kl)
        gx, gy = (tip[0] + pa[0] + pb[0]) / 3.0, (tip[1] + pa[1] + pb[1]) / 3.0
        big = [(gx + (q[0] - gx) * (1 + 2.2 * kl / hl), gy + (q[1] - gy) * (1 + 2.2 * kl / hl)) for q in (tip, pa, pb)]
        B.tile(cv, (min(q[0] for q in big) - 2, min(q[1] for q in big) - 2, max(q[0] for q in big) + 2, max(q[1] for q in big) + 2),
               lambda d, q: d.polygon([q(big[0]), q(big[1]), q(big[2])], fill=B.col(kc, a * 0.85)))
    if len(body) >= 2:
        B.poly(cv, body, colour, a, w)
    B.tile(cv, (min(tip[0], pa[0], pb[0]) - 2, min(tip[1], pa[1], pb[1]) - 2, max(tip[0], pa[0], pb[0]) + 2, max(tip[1], pa[1], pb[1]) + 2),
           lambda d, q: d.polygon([q(tip), q(pa), q(pb)], fill=B.col(colour, a)))


def disc_geometry(spec, i: int = 0):
    """(centre x, centre y, radius) of the planet's geometric disc in the delivery frame, from the render's own camera (the planet's centre
    and the apparent radius of a unit sphere at the camera's distance)."""
    v, Bm, cam = geo(spec)
    d = [-cam["position"][k] for k in range(3)]
    Xc = sum(d[k] * Bm[k][0] for k in range(3))
    Yc = sum(d[k] * Bm[k][1] for k in range(3))
    Zc = sum(d[k] * Bm[k][2] for k in range(3))
    sw, sh = spec["source"]["size"]
    f = cam["lens_mm"] / cam.get("sensor_mm", 36.0) * sw
    sx, sy = sw / 2 + f * Xc / (-Zc), sh / 2 - f * Yc / (-Zc)
    dist = math.sqrt(sum(c * c for c in cam["position"]))
    rpx = f * math.tan(math.asin(1.0 / dist))
    bx0, by0, bx1, by1 = window_box(spec, i)
    k = W / (bx1 - bx0)
    return ((sx - bx0) * k, (sy - by0) * k, rpx * k)


def limb_point(spec, i: int, y: float, side: str = "left", inside: float = 2.0):
    """The point of the geometric limb on the row y (the left or right edge of the disc), `inside` px in from the edge, so that a leader
    ends ON the planet it names (rule R6)."""
    cx, cy, r = disc_geometry(spec, i)
    dx = math.sqrt(max((r - inside) ** 2 - (y - cy) ** 2, 0.0))
    return (cx - dx if side == "left" else cx + dx, y)


def leader_ends(spec, e, i):
    if "to_limb" in e:
        lm = e["to_limb"]
        to = limb_point(spec, i, lm["y"], lm.get("side", "left"), lm.get("inside", 2.0))
    else:
        to = tuple(e["to"]) if "to" in e else screen(spec, i, e["to_geo"]["lon"], e["to_geo"]["lat"])[0]
    return tuple(e["from"]), to


MARK_HOLD_S, MARK_MOVE_S = 0.42, 0.18      # a mark keeps its place for 0.42 s, then moves to its next place in 0.18 s (about 4 frames): no strobing


def _mark_value(seg: int, k: int) -> float:
    """A deterministic pseudo-random value in -1..1 for the k-th mark in its seg-th hold (the same on every build)."""
    return ((math.sin(seg * 12.9898 + k * 78.233) * 43758.5453) % 1.0) * 2.0 - 1.0


def marks_state(spec, e, t):
    """(alpha, [(x, y)]) of a row of unlabelled marks: they arrive at e['cue'] and from e['jitter_cue'] each jumps, smoothly, between
    irregular heights (the days vary; their size is not shown: no axis, no number, no label)."""
    a = alpha_of(spec, e, t)
    tj = cue(spec, e["jitter_cue"])
    amp = float(e["amp"]) * P.ease((t - tj) / 0.4)
    pts = []
    for k in range(int(e["n"])):
        u = max(t - tj, 0.0) / (MARK_HOLD_S + MARK_MOVE_S) + 0.37 * k
        seg = int(math.floor(u))
        f = P.ease(((u - seg) * (MARK_HOLD_S + MARK_MOVE_S) - MARK_HOLD_S) / MARK_MOVE_S)
        dy = amp * (_mark_value(seg, k) * (1.0 - f) + _mark_value(seg + 1, k) * f)
        pts.append((float(e["x0"]) + k * float(e["dx"]), float(e["y"]) + dy))
    return a, pts


def inset_geom(e):
    c, r, p = e["c"], e["r"], e.get("pad", 22)
    return (c[0] - r - p, c[1] - r - p, c[0] + r + p, c[1] + r + p)


_INSET = {}


def interior_38():
    """Shot 38's cut-away picture at the state 38 OPENS with (frame 0: t = 0, the outer core not yet filled, no flow), taken from the
    vector lane's own function (rollout2.interior38, read only): crust, textured red-orange mantle, the dull brown outer core, the cream
    inner core, at 38's true shell shares (CORE_OUT, CORE_IN). Returns (rgb float array, alpha, centre offset, radius in that array's px)."""
    import rollout2 as R38      # noqa: E402  (vector lane, read only)
    col, alpha, c0 = R38.interior38(0.0, 0.0, 0.0)
    return col, alpha, c0, R38.R38


def inset_tile(r: float):
    """The inset's disc as a 2x RGBA tile of radius r (delivery px), 38's picture scaled by one Lanczos pass. Cached."""
    if r not in _INSET:
        col, alpha, c0, R = interior_38()
        rgba = np.dstack([np.clip(col * 255.0 + 0.5, 0, 255).astype(np.uint8), np.clip(alpha * 255.0 + 0.5, 0, 255).astype(np.uint8)])
        n = rgba.shape[0]
        size = int(round(n * (r * S2) / R))
        _INSET[r] = Image.fromarray(rgba, "RGBA").resize((size, size), Image.LANCZOS)
    return _INSET[r]


def draw_inset(cv, e, a):
    c, r = tuple(e["c"]), e["r"]
    x0, y0, x1, y1 = inset_geom(e)
    B.tile(cv, (x0, y0, x1, y1), lambda d, q: d.rounded_rectangle([q((x0, y0)), q((x1, y1))], radius=14 * S2, fill=B.col(K.PANEL, 0.94 * a),
                                                                  outline=B.col(K.LINE, a), width=2 * S2), pad=4)
    tl = inset_tile(r).copy()
    if a < 0.999:
        al = np.asarray(tl.getchannel("A"), dtype=np.float32) * a
        tl.putalpha(Image.fromarray(np.clip(al + 0.5, 0, 255).astype(np.uint8)))
    cv.alpha_composite(tl, dest=(int(round(S2 * c[0] - tl.width / 2.0)), int(round(S2 * c[1] - tl.height / 2.0))))


def panel_box(prims, pad=16):
    bs = [P.text_box(p) for p in prims]
    return (min(b[0] for b in bs) - pad, min(b[1] for b in bs) - pad, max(b[2] for b in bs) + pad, max(b[3] for b in bs) + pad)


def text_elements(spec):
    return [e for e in spec["elements"] if e["type"] in ("text", "morph")]


def morph_role(cap: float) -> str:
    """A type role at an interpolated cap height (half-pixel steps), registered on demand in the kit's tables (face of the credit role)."""
    k = int(round(cap * 2))
    name = f"mv{k}"
    P.CAP.setdefault(name, k / 2.0)
    P.FACE.setdefault(name, P.FACE["credit"])
    return name


XFADE_S = 0.125          # the last part of the move, in which the title's lines settle into the bar's two lines
XFADE_OVERLAP = 0.30     # the share of the cross-over in which both blocks show; each is at most about 20 per cent strength there (R01-03)


def xfade_title(x: float) -> float:
    """Strength of the outgoing title block over the cross-over (x: 0 to 1 linear): out by the time the bar has come up to a fifth."""
    return 1.0 - P.ease(x / (0.5 + XFADE_OVERLAP / 2.0))


def xfade_bar(x: float) -> float:
    """Strength of the incoming bar over the cross-over."""
    return P.ease((x - (0.5 - XFADE_OVERLAP / 2.0)) / (0.5 + XFADE_OVERLAP / 2.0))


def morph_elements(spec):
    return [e for e in spec["elements"] if e["type"] == "morph"]


def morph_state(spec, e, t):
    """(s, xfade, cap, x, y0, lead): s is the eased progress of the one continuous move (0 before it starts, 1 at its end);
    xfade is the eased cross-over of the last XFADE_S seconds (0 = the title's block, 1 = the bar's own two lines)."""
    t0, t1 = cue(spec, e["start"]), cue(spec, e["end"])
    s = P.ease((t - t0) / max(t1 - t0, 1e-6))
    xf = min(max((t - (t1 - XFADE_S)) / XFADE_S, 0.0), 1.0)            # linear progress of the cross-over; xfade_title / xfade_bar turn it into strengths
    tgt = next(q for q in spec["elements"] if q["id"] == e["to"])
    fr = e["from"]
    cap1 = P.CAP[tgt["role"]]
    cap = fr["cap"] + (cap1 - fr["cap"]) * s
    lead0 = fr["cap"] / 0.727 * fr.get("lead_k", 1.2)
    lead1 = cap1 / 0.727 * tgt.get("lead_k", 1.2)
    x = fr["xy"][0] + (tgt["xy"][0] - fr["xy"][0]) * s
    y0 = fr["xy"][1] + (tgt["xy"][1] - fr["xy"][1]) * s
    return s, xf, cap, x, y0, lead0 + (lead1 - lead0) * s


@plain_hyphen_for
def morph_prims(spec, e, t):
    s, xf, cap, x, y0, lead = morph_state(spec, e, t)
    a = fade_in(spec, e.get("cue"), t) * xfade_title(xf)
    role = morph_role(cap)
    return [dict(X._prim(f"{e['id']}{j}", ln, role, (x, y0 + j * lead), e.get("colour", K.INK), a), part="text", eid=e["id"])
            for j, ln in enumerate(e["from"]["lines"])]


def _sentence_frames(spec, e):
    return [[dict(p) for p in _raw_prims(spec, e, i / FPS)] for i in range(int(spec["frames"]))]


_SENT = {}


def sentence_problems(spec, e) -> list:
    """Exception (d) of rules.py R7 for the one plain-text sentence the contract requires for the shot (root's ruling, 18 December 2026, shot 37, es09)."""
    key = (spec["shot"], json.dumps(e, sort_keys=True), expected_sentence(spec), int(spec["frames"]))
    if key not in _SENT:
        _SENT[key] = RU.caption_unit_problems(_sentence_frames(spec, e), expected_sentence(spec))
    return _SENT[key]


def _raw_prims(spec, e, t):
    a = alpha_of(spec, e, t)
    lead = P.CAP[e["role"]] / 0.727 * e.get("lead_k", 1.2)
    out = []
    for j, ln in enumerate(e["lines"]):
        kw = {"align": e["align"]} if e.get("align") else {}
        out.append(dict(X._prim(f"{e['id']}{j}", ln, e["role"], (e["xy"][0], e["xy"][1] + j * lead), e.get("colour", K.INK), a, **kw),
                        part="text", eid=e["id"]))
    return out


@plain_hyphen_for
def element_prims(spec, e, t):
    if e["type"] == "morph":
        return morph_prims(spec, e, t)
    if e.get("sentence"):
        ok = not sentence_problems(spec, e)
        return [dict(p, caption_unit_checked=True) if ok else p for p in _raw_prims(spec, e, t)]
    a = alpha_of(spec, e, t)
    lead = P.CAP[e["role"]] / 0.727 * e.get("lead_k", 1.2)
    flags = {}
    if len(e["lines"]) == 2 and e.get("attached"):
        flags = {"statement": e["id"], "attached": e["attached"]}
    out = []
    for j, ln in enumerate(e["lines"]):
        kw = dict(flags)
        if e.get("align"):
            kw["align"] = e["align"]
        if e.get("tag_label"):
            kw["tag_label"] = True
        out.append(dict(X._prim(f"{e['id']}{j}", ln, e["role"], (e["xy"][0], e["xy"][1] + j * lead), e.get("colour", K.INK), a, **kw),
                        part="text", eid=e["id"]))
    return out


@plain_hyphen_for
def text_prims(spec: dict, t: float) -> list:
    out = []
    tg = dict(P.tag({"strings": {}, "case_tag": spec["case_tag"]}), plate=P.tag_box({"strings": {}, "case_tag": spec["case_tag"]}))
    if spec.get("tag_cue"):                  # shot 05: the title tile shrinks to the corner tag, so the tag arrives at the tile's leaving cue (a cross-fade, not a second copy of the string)
        tg = dict(tg, alpha=fade_in(spec, spec["tag_cue"], t))
    tp = tile_progress(spec, t)
    if tp is not None and tp < 1.0 - 1e-9:   # the tile (one element, the tag's own panel, larger) is drawn by draw_tile until it has settled
        tg = dict(tg, alpha=0.0)
    out.append(dict(tg, part="tag"))
    u = spec["unit"]
    lead = P.CAP[u["role"]] / 0.727 * u.get("lead_k", 1.15)
    gaps = list(u.get("gap_after", []))
    for j, ln in enumerate(u["lines"]):
        extra = u.get("gap_px", 18) * sum(1 for g in gaps if g < j)
        out.append(dict(X._prim("unit", ln, u["role"], (u["xy"][0], u["xy"][1] + j * lead + extra), K.INK2, 1.0, unit=True), part="unit"))
    u2 = spec.get("unit2")                   # the second block of the one credit unit (shot 07: the drift line, in the other sky wedge)
    if u2:
        lead2 = P.CAP[u2.get("role", u["role"])] / 0.727 * u2.get("lead_k", 1.15)
        for j, ln in enumerate(u2["lines"]):
            out.append(dict(X._prim("unit", ln, u2.get("role", u["role"]), (u2["xy"][0], u2["xy"][1] + j * lead2), K.INK2, 1.0, unit=True,
                                   **({"align": u2["align"]} if u2.get("align") else {})), part="unit"))
    for e in text_elements(spec):
        out.extend(element_prims(spec, e, t))
    return out


def group_box(spec, live, t):
    """The box of a panel that stands behind several elements. As built so far (no `panel_grow_s`): the box of every member on screen, so it
    takes a later member's lines in one step. With `panel_grow_s` on a member the box moves from the earlier members' box to the larger one
    over that many seconds, eased, starting when that member starts to fade in (cue minus LEAD): nothing grows in one frame (look spec 7)."""
    pad = max(e.get("pad", 16) for e, _ in live)
    if not any(e.get("panel_grow_s") for e, _ in live):
        return panel_box([p for e, _ in live for p in element_prims(spec, e, t)], pad)
    order = sorted((e for e, _ in live), key=lambda e: cue(spec, e.get("cue")) if e.get("cue") else -1.0)
    held = element_prims(spec, order[0], t)
    box = panel_box(held, pad)
    for e in order[1:]:
        held = held + element_prims(spec, e, t)
        full = panel_box(held, pad)
        grow = float(e.get("panel_grow_s") or 0.0)
        g = 1.0 if grow <= 0 or not e.get("cue") else P.ease((t - (cue(spec, e["cue"]) - RU.LEAD)) / grow)
        box = tuple(b0 + (b1 - b0) * g for b0, b1 in zip(box, full))
    return box


def _panel_colour(spec, eid):
    return K.INK2 if eid == "unit" else next((e.get("colour", K.INK) for e in spec["elements"] if e["id"] == eid), K.INK)


@plain_hyphen_for
def panels(spec, t):
    """(element id, box, alpha) of the panels that stand behind a text element."""
    out = []
    groups = {}
    for e in text_elements(spec):
        if e.get("panel_group"):             # one panel behind several elements: its box grows with the words that have arrived
            groups.setdefault(e["panel_group"], []).append(e)
        elif e.get("panel"):
            a = alpha_of(spec, e, t)
            if a >= 0.003:
                out.append((e["id"], panel_box(element_prims(spec, e, t), e.get("pad", 16)), a))
    if spec["unit"].get("panel"):            # the credit unit standing on the planet (shot 13): its own panel, the same standing rule as any other element
        up = [p for p in text_prims(spec, t) if p.get("part") == "unit" and p["xy"][0] == spec["unit"]["xy"][0]]
        out.append(("unit", panel_box(up, spec["unit"].get("pad", 16)), 1.0))
    for g, es in groups.items():
        live = [(e, alpha_of(spec, e, t)) for e in es]
        live = [(e, a) for e, a in live if a >= 0.003]
        if live:
            out.append((g, group_box(spec, live, t), max(a for _, a in live)))
    return out


def tile_progress(spec, t):
    """0..1 progress of the title tile's shrink into the corner tag (shot 05; the match of shot 15's tile: start scale 1.45, 0.55 s, the kit's ease),
    finishing at the `end` cue; None for a spec without a tag_tile."""
    tt = spec.get("tag_tile")
    if not tt:
        return None
    end, d = cue(spec, tt["end"]), float(tt["shrink_s"])
    return P.ease((t - (end - d)) / d)


def tile_box(spec, t):
    """(box, scale) of the tile at t: the corner tag's own panel, larger, travelling to the tag's place."""
    tt = spec["tag_tile"]
    p = tile_progress(spec, t)
    x0, y0, x1, y1 = P.tag_box({"strings": {}, "case_tag": spec["case_tag"]})
    wd, ht = x1 - x0, y1 - y0
    sc = float(tt["s0"]) + (1.0 - float(tt["s0"])) * p
    c0 = tt["c0"]
    ce = ((x0 + x1) / 2, (y0 + y1) / 2)
    cx, cy = c0[0] + (ce[0] - c0[0]) * p, c0[1] + (ce[1] - c0[1]) * p
    return (cx - wd * sc / 2, cy - ht * sc / 2, cx + wd * sc / 2, cy + ht * sc / 2), sc


def draw_tile(cv, spec, t):
    p = tile_progress(spec, t)
    if p is None or p >= 1.0 - 1e-9:
        return
    (px0, py0, px1, py1), sc = tile_box(spec, t)
    bx = (int(px0) - 4, int(py0) - 4, int(px1) + 5, int(py1) + 5)

    def fn(d, q):
        qa, qb = q((px0, py0)), q((px1, py1))
        d.rounded_rectangle([qa[0], qa[1], qb[0], qb[1]], radius=14 * S2 * sc, fill=P.hexrgb(K.PANEL) + (int(255 * 0.92),),
                            outline=P.hexrgb(K.LINE) + (255,), width=max(1, int(round(2.5 * S2 * sc))))
        f0 = P.font("tag", 2)
        f = f0.font_variant(size=max(4, int(round(f0.size * sc))))
        bx_, by_ = q((px0 + P.TAG_PAD[0] * sc, py0 + (P.TAG_PAD[1] + P.CAP["tag"]) * sc))
        d.text((bx_, by_), spec["case_tag"], font=f, fill=P.hexrgb(K.INK) + (255,), anchor="ls", features=["tnum"])
    B.tile(cv, bx, fn, pad=0)


@plain_hyphen_for
def canvas(spec: dict, i: int) -> Image.Image:
    t = i / FPS
    cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
    draw_tile(cv, spec, t)
    for _, b, a in panels(spec, t):
        B.tile(cv, b, lambda d, q, b=b, a=a: d.rounded_rectangle([q((b[0], b[1])), q((b[2], b[3]))], radius=10 * S2, fill=B.col(K.PANEL, 0.92 * a),
                                                                  outline=B.col(K.LINE, a), width=2 * S2), pad=4)
    for e in spec["elements"]:
        ty = e["type"]
        a = alpha_of(spec, e, t)
        if ty == "marker":
            c, ok = screen(spec, i, e["lon"], e["lat"])
            if ok:
                B.disc(cv, c, e["r"] + 4, K.BG, a * 0.9)
                B.disc(cv, c, e["r"], None, a, K.INK, 4)
                B.disc(cv, c, e["r"] * 0.38, K.INK, a)
        elif ty == "geoarrow":
            geo_arrow(cv, spec, e, t, i)
        elif ty == "leader":
            p0, p1 = leader_ends(spec, e, i)
            B.poly(cv, [p0, p1], K.INK, a, 3)
            B.disc(cv, p1, 5, K.INK, a)
        elif ty == "inset":
            draw_inset(cv, e, a)
        elif ty == "marks":
            ma, pts = marks_state(spec, e, t)
            for q in pts:
                B.disc(cv, q, e["r"], e.get("colour", K.INK), ma)
    lay = P.Layer()
    for p in text_prims(spec, t):
        lay.draw(p)
    cv.alpha_composite(lay.marks)
    cv.alpha_composite(lay.hud)
    return cv


@plain_hyphen_for
def render_frame(spec, i, want=False):
    ph = plate_layer(spec, i)
    fr, a = X.composite_over(ph, canvas(spec, i), 2)
    return (fr, a, ph) if want else fr


# ------------------------------------------------------------------ rules
def frames_to_check(spec):
    nf = int(spec["frames"])
    cf = [int(round(c["t"] * FPS)) for c in spec["cues"]]
    mv = []
    for e in morph_elements(spec):
        mv += list(range(int(cue(spec, e["start"]) * FPS), min(nf, int(round(cue(spec, e["end"]) * FPS)) + 2)))
    allf = sorted(set(mv + list(range(0, nf, max(1, nf // 24))) + [nf - 1] + [min(nf - 1, c) for c in cf] + [min(nf - 1, c + 6) for c in cf]
                      + [min(nf - 1, c + 12) for c in cf]))
    pl = proof_limit(spec)
    return allf if pl == nf else [i for i in allf if i < pl] + [pl - 1]


def norm_words(s: str) -> list:
    return "".join(ch if ch.isalnum() or ch in "',-" else " " for ch in s.lower()).split()


def spec_problems(spec: dict) -> list:
    out = []
    src = spec["source"]
    nf = int(spec["frames"])
    if nf != int(spec["timing_row"]["frames"]):
        out.append(f"the spec has {nf} frames, timing v5 has {spec['timing_row']['frames']}")
    sw, sh = src["size"]
    w = src.get("window") or {"zoom": 1.0, "origin": [0, 0]}
    bx0, by0, bx1, by1 = window_box(spec)
    for ib in ((range(nf) if w.get("origin_end") is not None else (0, nf - 1)) if w.get("zoom_end") is not None else (0,)):
        cx0, cy0, cx1, cy1 = window_box(spec, ib)
        if cx0 < -1e-6 or cy0 < -1e-6 or cx1 > sw + 1e-6 or cy1 > sh + 1e-6:
            out.append("the window leaves the source frame")
        if W / (cx1 - cx0) > 1.0 + 1e-9:
            out.append("a rendered pixel would be enlarged")
    for zk in ("zoom", "zoom_end"):
        if w.get(zk) is not None and (float(w[zk]) < 1.0 - 1e-9 or float(w[zk]) > {"MV-3": CROP_MAX, "MV-2": CROP_MAX_MV2}.get(src["clip"], 1.0 + 1e-9)):
            out.append(f"window {zk} {w[zk]} is outside 1.0 to {CROP_MAX:.2f} (MV-3), {CROP_MAX_MV2:.2f} (MV-2) or 1.0 (MV-1: the render is used 1:1)")
    if src["clip"] == "MV-2":
        miss = mv2_missing(spec)
        if miss:
            return out + ["input frame: " + "; ".join(f"frames {a} to {b} not held" for a, b in miss)]
    try:
        for i in (0, proof_limit(spec) - 1):
            input_frame(spec, i)
    except (SourceError, KeyError, OSError) as ex:
        return out + [f"input frame: {ex}"]
    joined = " ".join(norm_words(" ".join(spec["unit"]["lines"] + list((spec.get("unit2") or {}).get("lines", [])))))
    for r in spec["required_lines"]:
        if " ".join(norm_words(r)) not in joined:
            out.append(f"credit line {r!r} is required and is not in the unit")
    if spec["unit"]["role"] not in (CR.UNIT_ROLE, "credit"):
        out.append("the unit is set at the credit floor or one step above it")
    texts = [ln for e in text_elements(spec) for ln in (e.get("lines") or e["from"]["lines"])] + list(spec["unit"]["lines"])
    for ln in texts:
        if any(q in ln for q in ('"', "\u201c", "\u201d")) or any(w_ in ln for w_ in ("NASA", "NOAA")):
            out.append(f"text {ln!r}: no quotation marks and no agency named as a speaker")
    labels = [" ".join(e["lines"]) for e in text_elements(spec) if e.get("lines") and " ".join(e["lines"]).startswith("time-lapse")]
    if spec.get("time_lapse_label"):
        if labels != [TIME_LAPSE_LABEL]:
            out.append(f"the time-lapse label must read exactly {TIME_LAPSE_LABEL!r}")
        if round(time_lapse_factor(spec), -2) != 1400:
            out.append(f"the computed time-lapse factor {time_lapse_factor(spec):.1f} does not round to 1,400")
        need_ = DRIFT_CLOUD_LINE if src["clip"] == "MV-2" else HELD_CLOUD_LINE
        if " ".join(norm_words(need_)) not in joined:
            out.append(f"the unit must carry {need_!r} while the time-lapse label is on screen")
    elif labels:
        out.append("a time-lapse label is on a shot that does not declare one")
    cs = contract_sentence(spec["shot"])
    if cs is not None:
        if spec.get("required_sentence") != cs:
            out.append(f"required_sentence differs from the frozen contract's plain-text line for shot {spec['shot']} ({cs!r})")
        sents = [e for e in spec["elements"] if e.get("sentence")]
        if len(sents) != 1 or " ".join(" ".join(sents[0]["lines"]).split()) != cs:
            out.append(f"the sentence element of shot {spec['shot']} does not read the frozen contract's line word for word")
    for e in spec["elements"]:
        if e.get("sentence"):
            out += [f"sentence {e['id']}: {q}" for q in sentence_problems(spec, e)]
    lit = CR.LITERAL_CREDIT.get(int(spec["shot"]))
    if lit is not None:
        if " ".join(norm_words(lit)) not in joined:
            out.append(f"shot {spec['shot']} carries the contract's literal credit {lit!r}")
        if " ".join(norm_words(CR.BASIS_CREDIT)) in joined:
            out.append(f"shot {spec['shot']} must not carry the Basis credit: its credit is the contract's literal string")
    return out


@plain_hyphen_for
def legibility_problems(spec: dict) -> list:
    out = []
    for p in text_prims(spec, 0.0):
        if p["k"] != "text" or p.get("part") == "tag":
            continue
        cap = P.cap_px(p["role"])
        need = X.PHONE_CAP_MIN if p["role"] in ("credit", "inset") else C.PHONE_LABEL_CAP_MIN
        if cap < need:
            out.append(f"{p['key']}: cap height {cap:.1f} px is under {need} (6 or 8 px at 390 px wide)")
    return out


@plain_hyphen_for
def rows(spec: dict, t=None) -> dict:
    r = RU.row_report(text_prims(spec, int(spec["frames"]) / FPS - 1e-6 if t is None else t))
    return {"rows": r["items"], "baselines_plain": r["baselines_plain"], "words": r["words"], "exception_b_statements": r["exception_b"],
            "uses_exception_b": bool(r["exception_b"])}


@plain_hyphen_for
def densest(spec: dict) -> dict:
    best = None
    for i in range(int(spec["frames"])):
        r = RU.row_report(text_prims(spec, i / FPS))
        key = (r["items"], r["baselines_plain"], r["words"])
        if best is None or key > best[0]:
            best = (key, i, r)
    return {"frame": best[1], "items": best[2]["items"], "words": best[2]["words"] + len(spec["case_tag"].split()), "words_include_tag": True,
            "baselines_plain": best[2]["baselines_plain"], "exception_b": best[2]["exception_b"],
            "needs_real_time_viewing": best[2]["needs_real_time_viewing"]}


@plain_hyphen_for
def timing_problems(spec: dict) -> list:
    out = []
    ts = arrivals(spec) if any(arrival_delay(e) > 0 for e in spec["elements"]) else sorted(float(c["t"]) for c in spec["cues"])
    if any(b - a < RU.EVENT_GAP - 1e-9 for a, b in zip(ts, ts[1:])):
        out.append("two arrivals closer than 0.4 s (look spec 7)")
    for e in text_elements(spec):
        if arrival_delay(e) > 0 and cue(spec, e["cue"]) + arrival_delay(e) > int(spec["frames"]) / FPS - RU.TAIL_TEXT + 1e-9:
            out.append(f"{e['id']} enters {arrival_delay(e)} s after its cue and is not whole for {RU.READ_S} s before the end")
    for c in spec["cues"]:
        if c.get("word_t") is not None and c["t"] > c["word_t"] + RU.FRAME_TOL:
            out.append(f"cue {c['action']} is later than its word")
    lim = max(RU.MAX_LINES, int(spec.get("r7_declared_rows") or 0))     # a declared exception awaiting root's ruling (shot 64): reported by declared_exceptions, never silent
    for i in range(int(spec["frames"])):
        r = RU.row_report(text_prims(spec, i / FPS))
        if r["items"] > lim:
            out.append(f"frame {i}: {r['items']} text items (at most {RU.MAX_LINES}; {r['baselines_plain']} plain baselines, {r['words']} words)")
            break
    return out


@plain_hyphen_for
def declared_exceptions(spec: dict) -> list:
    """Frames where the text rows pass the R7 limit under the spec's r7_declared_rows (empty for every accepted clip): (first frame, last frame, rows, limit)."""
    if not spec.get("r7_declared_rows"):
        return []
    over = [(i, RU.row_report(text_prims(spec, i / FPS))["items"]) for i in range(int(spec["frames"]))]
    over = [(i, k) for i, k in over if k > RU.MAX_LINES]
    return [{"rule": "R7 text rows", "limit": RU.MAX_LINES, "declared": int(spec["r7_declared_rows"]), "max_rows": max(k for _, k in over),
             "first_frame": over[0][0], "last_frame": over[-1][0], "status": "awaiting root's ruling"}] if over else []


@plain_hyphen_for
def text_distances(spec: dict, frames=None) -> dict:
    nf = int(spec["frames"])
    frames = frames if frames is not None else range(proof_limit(spec))
    worst = {}

    def note(k, d, i):
        if k not in worst or d < worst[k][0]:
            worst[k] = (round(d, 1), i)
    for i in frames:
        i = min(max(i, 0), nf - 1)
        t = i / FPS
        vis = L.visible_mask(plate_layer(spec, i))
        for p in text_prims(spec, t):
            if p["alpha"] < 0.02 or p.get("part") == "tag":
                continue
            note(p.get("eid") or (p["part"] + ":" + p["shown"]), L.box_distance(vis, P.text_box(p)), i)
        for eid, b, a in panels(spec, t):
            if a >= 0.02:
                note("panel:" + eid, L.box_distance(vis, b), i)
        for e in spec["elements"]:
            if e["type"] == "inset" and alpha_of(spec, e, t) >= 0.02:
                note("inset", L.box_distance(vis, inset_geom(e)), i)
    return {k: {"worst_distance_px": v[0], "frame": v[1]} for k, v in worst.items()}


@plain_hyphen_for
def shape_distances(spec: dict, frames=None, floor: int = None) -> dict:
    """The drawn ground shapes (markers, arrows, leader ends): the nearest approach of their sampled points to the visible edge."""
    nf = int(spec["frames"])
    frames = frames if frames is not None else sorted(set(range(0, nf, max(1, nf // 12))) | {nf - 1})
    frames = [i for i in frames if i < proof_limit(spec)] or [proof_limit(spec) - 1]
    res = {}
    for i in frames:
        t = i / FPS
        ph_ = plate_layer(spec, i)
        vis = L.visible_mask(ph_) if floor is None else (L.luma8(ph_) >= floor)
        for e in spec["elements"]:
            if alpha_of(spec, e, t) < 0.02:
                continue
            pts = []
            if e["type"] == "marker":
                p, ok = screen(spec, i, e["lon"], e["lat"])
                pts = [p] if ok else []
            elif e["type"] == "geoarrow":
                pts = [p for p, ok in path_points(spec, e, i) if ok]
            elif e["type"] == "leader":
                pts = [leader_ends(spec, e, i)[1]]
            elif e["type"] == "marks":
                pts = marks_state(spec, e, t)[1]
            if pts:
                d = min(L.box_distance(vis, (p[0], p[1], p[0], p[1])) for p in pts[::3] + [pts[-1]])
                res.setdefault(e["id"], []).append(d)
    return {k: round(min(v), 1) for k, v in res.items()}


@plain_hyphen_for
def placement_problems(spec: dict, frames=None) -> list:
    out = []
    nf = int(spec["frames"])
    frames = frames if frames is not None else frames_to_check(spec)
    tb = P.tag_box({"strings": {}, "case_tag": spec["case_tag"]})
    for i in frames:
        i = min(max(i, 0), nf - 1)
        t = i / FPS
        ph = plate_layer(spec, i)
        vis = L.visible_mask(ph)
        lum = X.luminance(ph)
        boxes = []
        panel_ids = {e["id"] for e in spec["elements"] if e.get("panel") or e.get("panel_group")}
        tp = tile_progress(spec, t)
        if tp is not None and tp < 1.0 - 1e-3:
            out += surface_problems(vis, lum, tile_box(spec, t)[0], K.INK, "tile", i)
        for p in [p for p in text_prims(spec, t) if p["alpha"] >= 0.02]:
            if p.get("part") == "tag":
                continue
            b = P.text_box(p)
            if not X._inside(b, P.SAFE):
                out.append(f"frame {i}: {p['key']} {tuple(round(v) for v in b)} is outside title-safe {P.SAFE}")
            if L.box_distance(vis, b) < CLEAR and p.get("eid") not in panel_ids and not (p.get("part") == "unit" and spec["unit"].get("panel")):
                out.append(f"frame {i}: {p['key']} {tuple(round(v) for v in b)} is within {CLEAR} px of the plate's visible content (8-bit luma {L.VISIBLE_LUMA_8BIT})")
            if p["alpha"] > 0.999 and p.get("eid") not in panel_ids and not (p.get("part") == "unit" and spec["unit"].get("panel")):
                x0, y0, x1, y1 = [int(round(v)) for v in b]
                under = lum[max(0, y0 - 6):y1 + 6, max(0, x0 - 6):x1 + 6]
                if L.label_contrast(p["colour"], under) < C.CONTRAST_MIN:         # the lane's one helper (colour 0..255 scaled to 0..1 before rel_lum; was passed unscaled, so this gate could never fail)
                    out.append(f"frame {i}: {p['key']} contrast under {C.CONTRAST_MIN}")
            if p.get("part") == "unit" and b[1] < tb[3] + P.TAG_CLEAR - 1e-6 and b[0] < tb[2]:
                out.append(f"frame {i}: the unit is within {P.TAG_CLEAR} px of the case tag")
            boxes.append((p["key"], b))
        for eid, b, a in panels(spec, t):
            if a >= 0.02:
                if not X._inside(b, P.SAFE):
                    out.append(f"frame {i}: panel {eid} {tuple(round(v) for v in b)} is outside title-safe")
                out += surface_problems(vis, lum, b, _panel_colour(spec, eid), f"panel {eid}", i)
        for e in spec["elements"]:
            if e["type"] == "inset" and alpha_of(spec, e, t) >= 0.02:
                b = inset_geom(e)
                if not X._inside(b, P.SAFE):
                    out.append(f"frame {i}: the inset {tuple(round(v) for v in b)} is outside title-safe")
                if L.box_distance(vis, b) < CLEAR:
                    out.append(f"frame {i}: the inset panel is within {CLEAR} px of the visible content")
                boxes.append(("inset", b))
        for a_i in range(len(boxes)):
            for b_i in range(a_i + 1, len(boxes)):
                ka, kb = boxes[a_i][0], boxes[b_i][0]
                if any((ka.startswith(e["id"]) and kb.startswith(e["morph_in"])) or (kb.startswith(e["id"]) and ka.startswith(e["morph_in"]))
                       for e in spec["elements"] if e.get("morph_in")):
                    continue                                   # the title and the bar are one move: they cross over for XFADE_S, never both whole
                if X._overlap((boxes[a_i][1][0] - 1, boxes[a_i][1][1] - 1, boxes[a_i][1][2] + 1, boxes[a_i][1][3] + 1), boxes[b_i][1]):
                    out.append(f"frame {i}: {boxes[a_i][0]} overlaps {boxes[b_i][0]}")
        if out:
            break
    return out


def surface_problems(vis, lum, box, colour, name, frame) -> list:
    """The standing rule for an element that carries its own panel: EITHER wholly in the sky, CLEAR px from the visible planet, OR wholly on the planet,
    more than CLEAR px inside the limb, at contrast 4.5 or more measured against the panel over the brightest 1 per cent of the plate under it.
    An element that straddles fails (fail closed)."""
    if L.box_distance(vis, box) >= CLEAR:
        return []
    inside = L.box_distance(~vis, box)
    if inside <= CLEAR:
        return [f"frame {frame}: {name} {tuple(round(v) for v in box)} straddles the limb or is not more than {CLEAR} px inside it ({inside:.1f} px)"]
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    under = lum[max(0, y0):y1, max(0, x0):x1]
    pr = float(C.rel_lum(np.array(P.hexrgb(K.PANEL), np.float32)[None] / 255.0)[0])
    bg = 0.92 * pr + 0.08 * float(np.percentile(under, 99))
    fg = float(C.rel_lum(np.array(P.hexrgb(colour), np.float32)[None] / 255.0)[0])
    c = (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)
    return [] if c >= C.CONTRAST_MIN else [f"frame {frame}: {name} on the planet has contrast {c:.2f} under {C.CONTRAST_MIN}"]


def on_planet_report(spec: dict, frames=None) -> dict:
    """For each element that stands on the planet (not CLEAR px from it): the least inside-limb distance and the least contrast over the frames."""
    nf = int(spec["frames"])
    frames = frames if frames is not None else range(proof_limit(spec))
    res = {}
    for i in frames:
        i = min(max(i, 0), nf - 1)
        t = i / FPS
        ph = plate_layer(spec, i)
        vis = L.visible_mask(ph)
        lum = X.luminance(ph)
        items = [(eid, b, _panel_colour(spec, eid)) for eid, b, a in panels(spec, t) if a >= 0.02]
        tp = tile_progress(spec, t)
        if tp is not None and tp < 1.0 - 1e-3:
            items.append(("tile", tile_box(spec, t)[0], K.INK))
        for eid, b, col in items:
            if L.box_distance(vis, b) >= CLEAR:
                continue
            inside = L.box_distance(~vis, b)
            x0, y0, x1, y1 = [int(round(v)) for v in b]
            under = lum[max(0, y0):y1, max(0, x0):x1]
            pr = float(C.rel_lum(np.array(P.hexrgb(K.PANEL), np.float32)[None] / 255.0)[0])
            bg = 0.92 * pr + 0.08 * float(np.percentile(under, 99))
            fg = float(C.rel_lum(np.array(P.hexrgb(col), np.float32)[None] / 255.0)[0])
            c = (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)
            r = res.setdefault(eid, {"min_inside_limb_px": 1e9, "min_contrast": 1e9, "frames": 0})
            r["min_inside_limb_px"] = round(min(r["min_inside_limb_px"], inside), 1)
            r["min_contrast"] = round(min(r["min_contrast"], c), 2)
            r["frames"] += 1
    return res


def continuity_problems(spec: dict) -> list:
    nums = [input_file(spec, i) for i in range(proof_limit(spec))]
    return [] if nums == list(range(nums[0], nums[0] + len(nums))) else ["input files are not consecutive (a frame is repeated or dropped)"]


def check(spec: dict, frames=None) -> list:
    out = spec_problems(spec) + continuity_problems(spec)
    if any(s.startswith("input frame") for s in out):
        return out
    return out + legibility_problems(spec) + timing_problems(spec) + placement_problems(spec, frames)


# ------------------------------------------------------------------ integrity and build
@plain_hyphen_for
def integrity(spec: dict, frames=None) -> dict:
    bad, mx, n = 0, 0, 0
    for i in (frames if frames is not None else range(proof_limit(spec))):
        fr, a, ph = render_frame(spec, i, True)
        free = a <= 0.0
        d = np.abs(fr.astype(np.int16) - ph.astype(np.int16)).max(axis=2)
        bad += int(((d > 0) & free).sum())
        mx = max(mx, int(d[free].max()) if free.any() else 0)
        n += int(free.sum())
    return {"free_pixels": n, "differing_pixels": bad, "max_diff": mx}


def clip_record_path(path: Path) -> str:
    """The clip's path as a record may hold it in a public repository: relative to the repository when the clip is built inside it, the bare file
    name otherwise (a build folder's own path is never written)."""
    p = Path(path).resolve()
    try:
        return p.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return p.name


@plain_hyphen_for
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

    npf = proof_limit(spec)            # a proof covers fewer frames than the shot (inputs not yet received); a clip is always all of them

    def frames():
        for i in range(npf):
            fr, a, ph = render_frame(spec, i, True)
            free = a <= 0.0
            bad = L.pre_encode_black_problems(fr, ~free)
            if bad:
                raise RuntimeError(f"frame {i}: {bad[0]}")
            d = np.abs(fr.astype(np.int16) - ph.astype(np.int16)).max(axis=2)
            fh = hashlib.sha256(fr.tobytes()).hexdigest()
            _, rec = input_frame(spec, i)
            records.append({"frame": i, "input_file": rec["file"], "input_number": rec["number"], "input_png_sha256": rec["png_sha256"],
                            "input_rgb_sha256": rec["rgb_sha256"], "pre_encode_frame_sha256": fh,
                            "plate_region_sha256": hashlib.sha256(ph[free].tobytes()).hexdigest(),
                            "composite_region_sha256": hashlib.sha256(fr[free].tobytes()).hexdigest(),
                            "window": [round(v, 3) for v in window_box(spec, i)], "free_pixels": int(free.sum()),
                            "differing_pixels": int(((d > 0) & free).sum())})
            yield fr
    C.encode_frames(frames(), npf, path, L.ENCODER)
    tag = C.tag_colr_range(path)
    numbers = [r["input_number"] for r in records]
    sfile = ROOT / spec["source"]["shot_file"]
    wb = window_box(spec)
    m = {"shot": n, "clip": clip_record_path(path), "clip_sha256": C.sha256(path), "frames": npf, "fps": FPS, "size": [W, H],
         "wall_seconds": round(time.time() - t0, 1),
         "source": {"clip": spec["source"]["clip"], "size": spec["source"]["size"], "window": spec["source"].get("window") or {"zoom": 1.0, "origin": [0, 0]},
                    "window_box_source_px": [round(v, 3) for v in wb], "resampling": "none (1:1)" if is_identity(spec) else "Lanczos (PIL), one pass, window box",
                    "scale_source_to_delivery": round(W / (wb[2] - wb[0]), 5),
                    "render_shot_file": {"path": str(sfile.relative_to(ROOT)), "sha256": C.sha256(sfile)},
                    "admission": spec["source"].get("admission"), "first_input": numbers[0], "last_input": numbers[-1],
                    "input_numbers_consecutive": numbers == list(range(numbers[0], numbers[0] + npf)), "inputs_distinct": len(set(numbers)) == npf,
                    "input_frame_sha256_in": "the frame-records file (one input per output frame)"},
         "spec": {"path": str(spec_path(n).relative_to(ROOT)), "sha256": C.sha256(spec_path(n))},
         "timing": {"path": str(Path(C.TIMING).relative_to(ROOT)), "sha256": C.sha256(C.TIMING)},
         "cues": [{"action": c["action"], "t": c["t"], "word_t": c.get("word_t")} for c in spec["cues"]],
         **({"declared_exceptions": declared_exceptions(spec)} if spec.get("r7_declared_rows") else {}),
         "forced_moves": spec.get("forced_moves", []), "retime_log": spec.get("retime_log", []),
         "credit_lines": spec["unit"]["lines"], "required_lines": spec["required_lines"],
         "time_lapse": {"label_on_screen": bool(spec.get("time_lapse_label")), "seconds_per_turn_in_clip": spin_seconds_per_turn(spec),
                        "sidereal_day_s": SIDEREAL_DAY_S, "factor": round(time_lapse_factor(spec), 2), "rounds_to": int(round(time_lapse_factor(spec), -2))},
         "encoder": {"name": L.ENCODER, "extra": "-bits_per_mb 8000", "colour_atom": tag, "colour_probe": C.probe_colour(path)},
         "on_planet": on_planet_report(spec),
         "declared": {"rule": "24 px at VISIBLE_LUMA_8BIT applies to opaque panels and text standing in the sky; an element inside the halo or on the planet's ground is measured and declared here (no pass or fail)",
                      "text_worst_distance_px_floor_6": text_distances(spec),
                      "shapes_nearest_px": {f"floor_{f}": shape_distances(spec, None, f) for f in (6, 10, 20)}},
         "code": C.code_revision(), "code_files_read_by_the_build": L.modules_read()}
    if npf != nf:
        m["PROOF_NOT_A_CLIP"] = {"frames_in_proof": npf, "frames_in_shot": nf, "reason": "the last input files of the shot had not been received; this file is a proof and is never an input to the assembly"}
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
            print("moving check:", e)
        for e in declared_exceptions(spec):
            print("moving check: DECLARED (needs ruling):", json.dumps(e))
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
