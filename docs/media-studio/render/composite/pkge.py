#!/usr/bin/env python3
"""Package E: shots 36, 40, 42, 43 and 45, the still-plate shots of es09 and es10 on the PL-6 (and, for shot 36's second half, PL-5) 4K plates.

  pkge.py N --check | --out DIR | --integrity | --report | --still DIR --frame F      (N = 36, 40, 42, 43 or 45; run with python -I)

Built on pkgb.py (read-only import; its hooks EXTRA_DRAW, EXTRA_TEXT, segment dispatch and the ring's constant-rate Moon are the only things this
module relies on). The picture layer is the plate cut by a window and resampled with Lanczos, and nothing else; every overlay is drawn on the 2x
canvas with straight alpha. Maker's state: engineering clips, not accepted shots.

What this module adds to package B's forms (same bulge outline, Moon marker and sky ring as shots 46 and 57):
  etext     text with optional per-line cues, a retire (fade out) cue, a statement id (rules exception b) and a one-word tag label (exception c)
  unitx     the credit unit as lines that can each belong to one plate segment (ICE only over PL-6 frames, NIGHT only over PL-5 frames)
  panel     a rounded rectangle behind a statement
  dial      the gauge of shot 36 with its needle at zero (no numeral)
  pulse     a ring that expands from a point (beside a text, or on a marker) and may stay as a highlight
  bleader   a leader that ends on a bulge outline (a lobe, at the outline point nearest to a given place)
  mleader   a leader that ends on a marker or on the Moon marker
  lobehi    one lobe of the bulge outline redrawn brighter at a cue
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
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vector"))
sys.path.insert(0, str(HERE))
import pkgb as B           # noqa: E402
import limbshots as L      # noqa: E402
import photo as X          # noqa: E402
import composite as C      # noqa: E402
import credits as CR       # noqa: E402
import pictures as P       # noqa: E402
import rules as RU         # noqa: E402
import tokens as K         # noqa: E402

ROOT, W, H, FPS, S2, CLEAR = C.ROOT, C.W, C.H, C.FPS, B.S2, B.CLEAR
SHOTS = (36, 40, 42, 43, 45)
FULL_BAND = (0, 1080)          # shot 45: the Moon circles the whole ring, so the ring and the bulges are drawn over the whole frame
ACCENT = "#F7D46A"             # the highlight colour (the lane's yellow)
LOBE_HI = "#BFE6FF"


def spec_path(n, variant=None):
    return B.spec_path(n, variant)


# ------------------------------------------------------------------ loading
def load(n: int, variant=None) -> dict:
    s = B.load(n, variant)
    segs = s.get("segments")
    if segs:
        for k, sg in enumerate(segs):
            sg["from_frame"] = 0 if k == 0 else int(round(B.cue(s, sg["from_cue"]) * FPS))
    return s


def band_for(spec: dict) -> None:
    """The ring's drawing band is pkgb's module constant: set it for this spec (shot 45 draws the whole ring)."""
    B.RING_Y = tuple(spec["band"]) if spec.get("band") else (200, 929)


def seg_index(spec: dict, i: int) -> int:
    segs = spec.get("segments")
    if not segs:
        return 0
    return max(j for j, sg in enumerate(segs) if i >= int(sg["from_frame"]))


# ------------------------------------------------------------------ text elements
def _retire(spec, e, t):
    return B.retire_factor(spec, e, t)


def etext(spec, e, t, a):
    out = []
    lead = P.CAP[e["role"]] / 0.727 * e.get("lead_k", 1.2)
    lcs = e.get("line_cues") or [None] * len(e["lines"])
    rt = _retire(spec, e, t)
    for j, ln in enumerate(e["lines"]):
        aj = (B.fade(spec, lcs[j], t) if lcs[j] else a) * rt
        extra = {}
        if e.get("statement") is not None:
            extra = {"statement": e["statement"], "attached": e.get("attached", "panel")}
        p = dict(X._prim(f"{e['id']}{j}", ln, e["role"], (e["xy"][0], e["xy"][1] + j * lead), e.get("colour", K.INK), aj,
                         **({"align": e["align"]} if e.get("align") else {})), part="text", eid=e["id"], **extra)
        if e.get("tag_label"):
            p["tag_label"] = True
        out.append(p)
    return out


def unitx(spec, e, t, a):
    """The credit unit: each line has a 'seg' (the plate segment index it belongs to, or None for all frames)."""
    i = int(round(t * FPS))
    k = seg_index(spec, min(i, int(spec["frames"]) - 1))
    lead = P.CAP[e["role"]] / 0.727 * e.get("lead_k", 1.05)
    out = []
    for j, ln in enumerate(e["lines"]):
        on = 1.0 if ln.get("seg") is None or ln["seg"] == k else 0.0
        out.append(dict(X._prim("unit", ln["text"], e["role"], (e["xy"][0], e["xy"][1] + ln.get("slot", j) * lead), K.INK2, on, unit=True), part="unit"))
    return out


def _noop(cv, e, spec, t, a, off, i):
    return None


# ------------------------------------------------------------------ shapes
def panel(cv, e, spec, t, a, off, i):
    a = a * _retire(spec, e, t)
    if a <= 0.003:
        return
    from PIL import ImageDraw
    d = ImageDraw.Draw(cv, "RGBA")
    x0, y0, x1, y1 = [v * S2 for v in e["box"]]
    d.rounded_rectangle([x0, y0, x1, y1], radius=12 * S2, fill=P.hexrgb(K.PANEL) + (int(255 * a),), outline=P.hexrgb(K.LINE) + (int(255 * a),), width=3 * S2)


def dial(cv, e, spec, t, a, off, i):
    """A gauge: a circle with a scale of seven ticks over 240 degrees and a needle resting at the first tick (the zero end). No numeral."""
    if a <= 0.003:
        return
    c, r = tuple(e["c"]), e["r"]
    B.disc(cv, c, r, K.PANEL, a * 0.95, K.LINE, 3)
    for k in range(7):
        ang = 210 - 40 * k
        B.poly(cv, [B._pol(c, r - 14, ang), B._pol(c, r - 4, ang)], K.INK2, a, 3)
    B.poly(cv, [c, B._pol(c, r - 18, 210)], K.INK, a, 6)
    B.disc(cv, c, 7, K.INK, a)


def _text_prim(spec, eid, t):
    ps = [p for p in B.text_prims(spec, t) if p.get("eid") == eid]
    return ps[-1] if ps else None


def _pulse_centre(spec, e, t, i):
    if "marker" in e:
        m = next(x for x in spec["elements"] if x["id"] == e["marker"])
        return B.marker_c(spec, m, i)
    if "of" in e:
        b = P.text_box(_text_prim(spec, e["of"], spec["frames"] / FPS))
        return (b[2] + e.get("gap", 24) + e["r1"], (b[1] + b[3]) / 2.0)
    return tuple(e["c"])


def pulse(cv, e, spec, t, a, off, i):
    t0 = B.cue(spec, e["cue"])
    tau = t - t0
    if tau < -1e-9:
        return
    c = _pulse_centre(spec, e, t, i)
    per, cyc = float(e.get("period", 0.9)), int(e.get("cycles", 1))
    col = e.get("colour", ACCENT)
    rt = _retire(spec, e, t)
    if e.get("hold_only"):                       # shot 46: the coast marker's highlight ring carried over from shot 45, fading out as the left column leaves
        if rt > 0.003:
            B.poly(cv, [(c[0] + e["hold"] * math.cos(2 * math.pi * k / 90), c[1] + e["hold"] * math.sin(2 * math.pi * k / 90)) for k in range(91)], col, 0.95 * rt, 5)
        return
    if tau <= per * cyc:
        ph = (tau % per) / per
        r = e["r0"] + (e["r1"] - e["r0"]) * P.ease(ph)
        B.poly(cv, [(c[0] + r * math.cos(2 * math.pi * k / 90), c[1] + r * math.sin(2 * math.pi * k / 90)) for k in range(91)], col, 0.95 * (1.0 - ph), 5)
    if e.get("hold") and tau > 0:
        h = min(1.0, tau / 0.3)
        B.poly(cv, [(c[0] + e["hold"] * math.cos(2 * math.pi * k / 90), c[1] + e["hold"] * math.sin(2 * math.pi * k / 90)) for k in range(91)], col, 0.95 * h, 5)


_PASS = {}


def tip_pass_time(spec: dict, e: dict) -> float:
    """Seconds into the shot when the near ('near') or far ('far') tip of the water outline passes the marker e['marker'] as seen from the globe's
    centre (the first crossing of the tip's direction with the marker's direction, from the Moon's own angle function)."""
    key = (spec["shot"], spec.get("variant"), e["id"])
    if key in _PASS:
        return _PASS[key]
    m = next(x for x in spec["elements"] if x["id"] == e["marker"])
    nf = int(spec["frames"])
    prev = None
    res = None
    for k in range(nf * 10):
        t = k / (FPS * 10.0)
        i = min(int(t * FPS), nf - 1)
        off = B.plate_off(spec, i)
        c = (spec["ring"]["c"][0] + off[0], spec["ring"]["c"][1] + off[1])
        mk = B.marker_c(spec, m, i)
        phi = math.degrees(math.atan2(-(mk[1] - c[1]), mk[0] - c[0])) + (180.0 if e["tip"] == "far" else 0.0)
        diff = ((B.bulge_axis_deg(spec, t) - phi + 180.0) % 360.0) - 180.0
        if prev is not None and prev < 0.0 <= diff and abs(diff - prev) < 90.0:
            res = t
            break
        prev = diff
    _PASS[key] = res if res is not None else 1e9
    return _PASS[key]


def tippulse(cv, e, spec, t, a, off, i):
    """A short pulse on a marker at the moment a tip of the water outline passes it (shot 45, R45-02)."""
    tau = t - tip_pass_time(spec, e)
    per = float(e.get("period", 0.6))
    if tau < 0 or tau > per:
        return
    m = next(x for x in spec["elements"] if x["id"] == e["marker"])
    c = B.marker_c(spec, m, i)
    ph = tau / per
    r = e["r0"] + (e["r1"] - e["r0"]) * P.ease(ph)
    B.poly(cv, [(c[0] + r * math.cos(2 * math.pi * k / 90), c[1] + r * math.sin(2 * math.pi * k / 90)) for k in range(91)], e.get("colour", ACCENT), 0.95 * (1.0 - ph), 5)


def _lobe_axis(spec, t):
    return B.bulge_axis_deg(spec, t)


def lobe_point(spec, t, off, lobe, near):
    """The point of the bulge outline, on the lobe 'moon_side' or 'far_side', nearest to `near` (screen px)."""
    b = next(x for x in spec["elements"] if x["type"] == "bulge")
    c = (spec["ring"]["c"][0] + off[0], spec["ring"]["c"][1] + off[1])
    m = _lobe_axis(spec, t)
    ux, uy = math.cos(math.radians(m)), -math.sin(math.radians(m))
    best = None
    for p in B.ellipse_pts(c, b["a"], b["b"], m, 360):
        sgn = (p[0] - c[0]) * ux + (p[1] - c[1]) * uy
        if (lobe == "moon_side") != (sgn >= 0):
            continue
        d = math.hypot(p[0] - near[0], p[1] - near[1])
        if best is None or d < best[0]:
            best = (d, p)
    return best[1]


def bleader(cv, e, spec, t, a, off, i):
    if a <= 0.003:
        return
    to = lobe_point(spec, t, off, e["lobe"], tuple(e["near"]))
    B.poly(cv, [tuple(e["from"]), to], K.INK, a, 3)
    B.disc(cv, to, 5, K.INK, a)


def mleader(cv, e, spec, t, a, off, i):
    a = a * _retire(spec, e, t)
    if a <= 0.003:
        return
    to, rr = _mleader_end(spec, e, t, i, off)
    B.poly(cv, [tuple(e["from"]), to], K.INK, a, 3)
    B.disc(cv, to, 5, K.INK, a)


def _mleader_end(spec, e, t, i, off):
    if e.get("to_moon"):
        r = spec["ring"]
        c = B._pol((r["c"][0] + off[0], r["c"][1] + off[1]), r["r"], B.moon_angle(spec, t))
        rad = 24 + 5
    else:
        m = next(x for x in spec["elements"] if x["id"] == e["to_marker"])
        c = B.marker_c(spec, m, i)
        rad = m["r"] + 10
    fx, fy = e["from"]
    d = math.hypot(c[0] - fx, c[1] - fy) or 1.0
    return (c[0] - (c[0] - fx) / d * rad, c[1] - (c[1] - fy) / d * rad), rad


def lobehi(cv, e, spec, t, a, off, i):
    if a <= 0.003:
        return
    b = next(x for x in spec["elements"] if x["type"] == "bulge")
    c = (spec["ring"]["c"][0] + off[0], spec["ring"]["c"][1] + off[1])
    m = _lobe_axis(spec, t)
    ux, uy = math.cos(math.radians(m)), -math.sin(math.radians(m))
    pts = [p for p in B.ellipse_pts(c, b["a"], b["b"], m, 240)
           if (((p[0] - c[0]) * ux + (p[1] - c[1]) * uy) >= 0) == (e["lobe"] == "moon_side") and abs((p[0] - c[0]) * ux + (p[1] - c[1]) * uy) > 0.55 * b["a"]]
    kp = B.keep_pred(spec, t)
    for run in B.runs(pts, kp):
        B.poly(cv, run, e.get("colour", LOBE_HI), a, 7)


B.EXTRA_TEXT.update({"etext": etext, "unitx": unitx})
B.EXTRA_DRAW.update({"etext": _noop, "unitx": _noop, "panel": panel, "dial": dial, "pulse": pulse, "tippulse": tippulse, "bleader": bleader, "mleader": mleader, "lobehi": lobehi})


# ------------------------------------------------------------------ checks
def _sub(spec: dict, k: int):
    """The sub-spec of segment k (its own plate, frames and window keys), with the unit lines that segment shows, for pkgb's own checks."""
    segs = spec.get("segments")
    if not segs:
        sub = dict(spec)
        first, last = 0, int(spec["frames"]) - 1
    else:
        first = int(segs[k]["from_frame"])
        last = (int(segs[k + 1]["from_frame"]) if k + 1 < len(segs) else int(spec["frames"])) - 1
        sub, _ = B.segment(spec, first)
    shown = [p["shown"] for p in B.text_prims(spec, last / FPS) if p.get("unit") and p["alpha"] >= 0.5]
    sub = dict(sub, unit=dict(spec["unit"], lines=shown))
    return sub, first, last


def spec_problems(spec: dict) -> list:
    out = []
    n = len(spec["segments"]) if spec.get("segments") else 1
    for k in range(n):
        sub, first, last = _sub(spec, k)
        out += [f"segment {k}: {p}" for p in B.spec_problems(sub)]
    # no digit in any credit line (R-A2: a number on screen needs a register row)
    for e in spec["elements"]:
        if e["type"] == "unitx" and any(ch.isdigit() for ln in e["lines"] for ch in ln["text"]):
            out.append("a credit line carries a digit")
    # the sea-ice line only on frames whose plate record says so, and the night line only where it says so
    for e in spec["elements"]:
        if e["type"] != "unitx":
            continue
        pl_by_seg = [(sg["plate"]["id"]) for sg in spec["segments"]] if spec.get("segments") else [spec["plate"]["id"]]
        for ln in e["lines"]:
            for k, pid in enumerate(pl_by_seg):
                shown = ln.get("seg") is None or ln["seg"] == k
                if shown and ln["text"] == "night side lightened" and not CR.PLATE_RECORD[pid].get("night_lightened"):
                    out.append(f"'night side lightened' is shown over {pid}, whose record does not say so")
                if shown and "sea ice added" in ln["text"] and not CR.PLATE_RECORD[pid].get("sea_ice_line"):
                    out.append(f"the sea-ice line is shown over {pid}, whose record does not say so")
    return out


def extra_shapes(spec: dict, i: int) -> dict:
    """Point lists of the shapes this module draws that are not text: the dial, the pulse ring at its widest, the panels."""
    t = i / FPS
    out = {}
    for e in spec["elements"]:
        if B.fade(spec, e.get("cue"), t) < RU.VISIBLE:
            continue
        if e["type"] == "dial":
            r = e["r"]
            out["dial"] = [(e["c"][0] + r * math.cos(2 * math.pi * k / 48), e["c"][1] + r * math.sin(2 * math.pi * k / 48)) for k in range(48)]
        elif e["type"] == "pulse" and "of" in e:
            c = _pulse_centre(spec, e, t, i)
            out["pulse"] = [(c[0] + e["r1"] * math.cos(2 * math.pi * k / 48), c[1] + e["r1"] * math.sin(2 * math.pi * k / 48)) for k in range(48)]
    return out


def shapes_problems(spec: dict) -> list:
    """The dial and the pulse ring keep CLEAR px from every text item (except the pulse's own text, which it keeps `gap` from), on every frame."""
    out = []
    nf = int(spec["frames"])
    for i in range(nf):
        t = i / FPS
        sh = extra_shapes(spec, i)
        if not sh:
            continue
        boxes = [(p["key"], p.get("eid"), P.text_box(p)) for p in B.text_prims(spec, t) if p["k"] == "text" and p["alpha"] >= RU.VISIBLE and p.get("part") != "tag"]
        for nm, pts in sh.items():
            for key, eid, b in boxes:
                d = min(B._pt_box(q, b) for q in pts)
                if d < CLEAR - 1e-6:
                    out.append(f"frame {i}: {nm} is {d:.1f} px from text {key} (at least {CLEAR})")
        if len(out) >= 4:
            break
    return out


def check(spec: dict, frames=None) -> list:
    band_for(spec)
    out = spec_problems(spec)
    if any("missing" in p for p in out):
        return out
    return (out + B.legibility_problems(spec) + B.timing_problems(spec) + B.placement_problems(spec, frames) + B.drawn_problems(spec)
            + B.tide_problems(spec) + shapes_problems(spec))


def worst_clearances(spec: dict) -> dict:
    """Worst case over EVERY frame: each drawn line (ring, bulge, Moon marker) and the dial and pulse against each text group, and the year-free
    shapes against the visible plate where they are close; px, with the frame."""
    band_for(spec)
    worst = {}
    for i in range(int(spec["frames"])):
        t = i / FPS
        lines = dict(B.drawn_lines(spec, i))
        lines.update(extra_shapes(spec, i))
        boxes = [(p["key"], P.text_box(p)) for p in B.text_prims(spec, t) if p["k"] == "text" and p["alpha"] >= RU.VISIBLE and p.get("part") != "tag"]
        for ln, pts in lines.items():
            for key, b in boxes:
                grp = "unit" if key.startswith("unit") else key.rstrip("0123456789")
                d = min(B._pt_box(q, b) for q in pts)
                if (ln, grp) not in worst or d < worst[(ln, grp)][0]:
                    worst[(ln, grp)] = (round(d, 1), i)
    return {f"{a}~{b}": {"px": v[0], "frame": v[1]} for (a, b), v in sorted(worst.items())}


# ------------------------------------------------------------------ build
def integrity(spec: dict, frames=None) -> dict:
    band_for(spec)
    return B.integrity(spec, frames)


def spec_hash(n):
    return C.sha256(spec_path(n))


def build(spec: dict, out_dir: Path) -> dict:
    band_for(spec)
    errs = check(spec)
    if errs:
        raise RuntimeError("; ".join(errs[:6]))
    out_dir.mkdir(parents=True, exist_ok=True)
    n, nf = int(spec["shot"]), int(spec["frames"])
    nm = B.out_name(spec)
    path = out_dir / f"{nm}.mov"
    t0 = time.time()
    records = []

    def frames():
        for i in range(nf):
            fr, a, ph = B.render_frame(spec, i, True)
            free = a <= 0.0
            bad = L.pre_encode_black_problems(fr, ~free)
            if bad:
                raise RuntimeError(f"frame {i}: {bad[0]}")
            d = np.abs(fr.astype(np.int16) - ph.astype(np.int16)).max(axis=2)
            fh = hashlib.sha256(fr.tobytes()).hexdigest()
            records.append({"frame": i, "segment": seg_index(spec, i), "pre_encode_frame_sha256": fh, "composite_sha256": fh,
                            "plate_region_sha256": hashlib.sha256(ph[free].tobytes()).hexdigest(),
                            "composite_region_sha256": hashlib.sha256(fr[free].tobytes()).hexdigest(),
                            "window": [round(v, 3) for v in B.window_box(spec, i)], "free_pixels": int(free.sum()),
                            "differing_pixels": int(((d > 0) & free).sum())})
            yield fr
    C.encode_frames(frames(), nf, path, L.ENCODER)
    tag = C.tag_colr_range(path)
    segs = spec.get("segments") or [{"from_frame": 0, "plate": spec["plate"]}]
    plates = []
    for k, sg in enumerate(segs):
        sub, first, last = _sub(spec, k)
        plates.append({"from_frame": first, "last_frame": last, **{kk: sg["plate"][kk] for kk in ("id", "path", "sha256", "size", "sha1080_file", "sha1080_sha256", "max_zoom")},
                       "offset_px": sg["plate"].get("offset_px"), "move_keys": sg["plate"]["move"]["keys"],
                       "window_first": B.window_box(spec, first), "window_last": B.window_box(spec, last),
                       "extension": B.extension_report(sub) if sg["plate"].get("extend") else {},
                       "plate_record": CR.PLATE_RECORD[sg["plate"]["id"]]})
    m = {"shot": n, "clip": str(path), "clip_sha256": C.sha256(path), "frames": nf, "fps": FPS, "size": [W, H],
         "wall_seconds": round(time.time() - t0, 1), "plates": plates,
         "spec": {"path": str(B.spec_file(spec).relative_to(ROOT)), "sha256": C.sha256(B.spec_file(spec))},
         "timing": {"path": str(Path(C.TIMING).relative_to(ROOT)), "sha256": C.sha256(C.TIMING)},
         "cues": [{"action": c["action"], "t": c["t"], "word_t": c.get("word_t"), "frame": int(round(c["t"] * FPS))} for c in spec["cues"]],
         "retime_log": spec.get("retime_log"), "forced_moves": spec.get("forced_moves"),
         "credit_lines_by_segment": [[p["shown"] for p in B.text_prims(spec, _sub(spec, k)[2] / FPS) if p.get("unit") and p["alpha"] >= 0.5] for k in range(len(segs))],
         "encoder": {"name": L.ENCODER, "extra": "-bits_per_mb 8000", "colour_atom": tag, "colour_probe": C.probe_colour(path)},
         "declared": {"rule": "24 px at VISIBLE_LUMA_8BIT applies to text standing in the sky; every drawn line is measured against every text item on every frame (worst_clearances)",
                      "text_worst_distance_px_floor_6": B.text_distances(spec),
                      "worst_clearances_all_frames": worst_clearances(spec),
                      "shapes_nearest_px": {f"floor_{f}": B.shape_distances(spec, None, f) for f in (6, 10, 20)}},
         "ring_band": list(B.RING_Y), "code": C.code_revision(), "code_files_read_by_the_build": L.modules_read()}
    m["frame_records"] = {"count": len(records), "all_equal_away_from_overlays": all(r["differing_pixels"] == 0 for r in records),
                          "differing_pixels_total": sum(r["differing_pixels"] for r in records), "rows": B.rows(spec), "densest_frame": B.densest(spec)}
    (out_dir / f"{nm}.frame-records.json").write_text(json.dumps(records, indent=1) + "\n", encoding="utf-8")
    m["frame_records"]["file_sha256"] = C.sha256(out_dir / f"{nm}.frame-records.json")
    if spec.get("tide"):
        m["tide"] = {"rule": spec["tide"], "report": B.tide_report(spec), "fill_visible_plate_percent": fill_percent(spec)}
    (out_dir / f"{nm}.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return m


def fill_percent(spec: dict) -> dict:
    """Share of the 1920 x 1080 frame that shows the plate's visible content (8-bit luma 6 or more), smallest over the frames and the first frame."""
    vals = []
    for i in range(0, int(spec["frames"]), 6):
        vals.append((round(100.0 * float(L.visible_mask(B.plate_layer(spec, i)).mean()), 2), i))
    last = int(spec["frames"]) - 1
    vals.append((round(100.0 * float(L.visible_mask(B.plate_layer(spec, last)).mean()), 2), last))
    return {"min": min(vals), "first": vals[0], "last": vals[-1]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--variant", default=None)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--integrity", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, default=0)
    a = ap.parse_args(argv)
    spec = load(a.shot, a.variant)
    band_for(spec)
    if a.check:
        errs = check(spec)
        for e in errs:
            print("pkge check:", e)
        print(f"shot {a.shot}: {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    if a.report:
        print(json.dumps({"cues": [(c["action"], c["t"], c.get("word_t")) for c in spec["cues"]], "rows": B.rows(spec), "densest": B.densest(spec),
                          "text": B.text_distances(spec), "worst": worst_clearances(spec)}, indent=1))
        return 0
    if a.integrity:
        print(json.dumps(integrity(spec)))
        return 0
    if a.still:
        a.still.mkdir(parents=True, exist_ok=True)
        p = a.still / f"{B.out_name(spec)}-f{a.frame:04d}.png"
        Image.fromarray(B.render_frame(spec, a.frame)).save(p)
        print(p)
        return 0
    if a.out:
        print(json.dumps(build(spec, a.out)))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
