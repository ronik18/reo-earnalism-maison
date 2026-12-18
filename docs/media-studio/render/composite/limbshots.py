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

def alpha_at(spec, action, t, shift=0.0):
    return X.ease_in(t, cue(spec, action) + shift)


def geom(spec):
    ins = spec["inset"]
    L = LP.lat_layout(int(ins["lat_width"]), True)
    lx, ly = ins["lat_xy"]
    box = (lx + L["box"][0], ly + L["box"][1], lx + L["box"][2], ly + L["box"][3])
    return {"L": L, "box": box, "n_y": box[1] + L["strip"] / 2, "s_y": box[3] - L["strip"] / 2, "mid": (box[1] + box[3]) / 2, "k": L["k"]}


def text_prims(spec: dict, t: float) -> list:
    """Every text of the frame at time t: dict(prim, part). part: tag | unit | cap | inset | west."""
    out = []
    tg = dict(P.tag({"strings": {}, "case_tag": spec["case_tag"]}), plate=P.tag_box({"strings": {}, "case_tag": spec["case_tag"]}))
    out.append(dict(tg, part="tag"))
    vc = spec["viewcap"]
    out.append(dict(X._prim("viewcap", vc["text"], vc["role"], vc["xy"], K.INK, 1.0), part="cap"))
    u = spec["unit"]
    lead = P.CAP[u["role"]] / 0.727 * 1.3
    for j, ln in enumerate(u["lines"]):
        out.append(dict(X._prim("unit", ln, u["role"], (u["xy"][0], u["xy"][1] + j * lead + (14 if j == 2 else 0)), K.INK2, 1.0, unit=True), part="unit"))
    g = geom(spec)
    ia = alpha_at(spec, spec["inset"]["cue"], t)
    ins = spec["inset"]
    for j, ln in enumerate(ins["polar_label"]):
        out.append(dict(X._prim(f"polar{j}", ln, "credit", (ins["box"][0] + 20, g["n_y"] + 36 + 48 * j), K.INK, ia), part="inset"))
    for j, ln in enumerate(ins["band_label"]):
        out.append(dict(X._prim(f"band{j}", ln, "credit", (g["box"][2] + 28, g["mid"] - 6 - 24 * (len(ins["band_label"]) - 2) + 44 * j), K.INK, ia), part="inset"))
    w = spec["west"]
    wa = alpha_at(spec, w["cue"], t)
    hl = alpha_at(spec, w["highlight"], t)
    col = K.INK if hl > 0.5 else K.INK2
    out.append(dict(X._prim("west", w["text"], "label", w["xy"], col, wa, align="centre"), part="west"))
    return out


def line_prims(spec: dict, t: float) -> list:
    out = []
    g = geom(spec)
    ins = spec["inset"]
    ia = alpha_at(spec, ins["cue"], t)
    pol_r = max(P.text_box(p)[2] for p in text_prims(spec, t) if str(p.get("key", "")).startswith("polar"))
    bxl = g["box"][0] - 18 * g["k"]
    xil, xir = g["box"][0] + 4, g["box"][2] - 4
    tx_band = g["box"][2] + 28
    for pts in (((xil, g["n_y"]), (bxl, g["n_y"])), ((xil, g["s_y"]), (bxl, g["s_y"])), ((bxl, g["n_y"]), (bxl, g["s_y"])),
                ((bxl, g["n_y"]), (pol_r + 8, g["n_y"])), ((xir, g["mid"]), (tx_band - 10, g["mid"]))):
        out.append(dict(P.L(pts, K.INK, 2.6, ia, 0.0), part="inset", key="bracket"))
    w = spec["west"]
    wa = alpha_at(spec, w["cue"], t)
    hl = alpha_at(spec, w["highlight"], t)
    x, y = w["xy"]
    out.append(dict(P.L([(x, y + 14), (x, y + 40)], K.INK if hl > 0.5 else K.INK2, 3.0, wa, 0.0), part="west", key="tick"))
    return out


def canvas(spec: dict, i: int) -> Image.Image:
    t = i / FPS
    cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
    d = ImageDraw.Draw(cv, "RGBA")
    ins = spec["inset"]
    ia = alpha_at(spec, ins["cue"], t)
    if ia > 0.003:
        x0, y0, x1, y1 = [v * S2 for v in ins["box"]]
        d.rounded_rectangle([x0, y0, x1, y1], radius=12 * S2, fill=P.hexrgb(K.PANEL) + (int(255 * X.INSET_FILL * ia),),
                            outline=P.hexrgb(K.LINE) + (int(255 * ia),), width=3 * S2)
        tl = Image.fromarray(LP.lat_inset(int(ins["lat_width"]), ia, 0.0, 0.0, True), "RGBA")
        tl = tl.resize((tl.width * S2, tl.height * S2), Image.LANCZOS)
        cv.alpha_composite(tl, dest=(int(ins["lat_xy"][0] * S2), int(ins["lat_xy"][1] * S2)))
    sa = spec["sun_arrow"]
    grow = P.ease((t - cue(spec, sa["cue"])) / 0.6)
    if grow > 0.003:
        im, info = LP.sun_arrow(int(sa["length"]), float(sa["angle"]), grow, 1.0, 10)
        im = Image.fromarray(im, "RGBA") if not isinstance(im, Image.Image) else im
        im = im.resize((im.width * S2, im.height * S2), Image.LANCZOS)
        cv.alpha_composite(im, dest=(int((sa["tail"][0] - info["tail"][0]) * S2), int((sa["tail"][1] - info["tail"][1]) * S2)))
    for key, fn in (("dial", None), ("clock", None)):
        if key in spec:
            e = spec[key]
            a = alpha_at(spec, e["cue"], t)
            if a > 0.003:
                if key == "dial":
                    arr = LP.spin_dial(int(e["size"]), 0.0, a)
                else:
                    a0, a1 = cue(spec, e["cue"]), cue(spec, e["done"])
                    arr = LP.year_clock(int(e["size"]), min(max((t - a0) / (a1 - a0), 0.0), 1.0), a)
                im = Image.fromarray(arr, "RGBA").resize((arr.shape[1] * S2, arr.shape[0] * S2), Image.LANCZOS)
                cv.alpha_composite(im, dest=(int(e["xy"][0] * S2), int(e["xy"][1] * S2)))
    lay = P.Layer()
    for p in text_prims(spec, t) + line_prims(spec, t):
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
    key = (ph.tobytes().__hash__(), grow)
    if key not in _ZONES:
        if len(_ZONES) > 8:
            _ZONES.clear()
        _ZONES[key] = _forbidden_zone(ph, grow)
    return _ZONES[key]


_ZONES: dict = {}


def _forbidden_zone(ph: np.ndarray, grow: int = CLEAR) -> np.ndarray:
    """Pixels within `grow` px of the plate's visible content (relative luminance at or above the visible floor)."""
    m = (X.luminance(ph) >= VISIBLE_FLOOR).astype(np.uint8) * 255
    im = Image.fromarray(m, "L")
    for _ in range(max(1, grow // 12)):
        im = im.filter(ImageFilter.MaxFilter(25))          # 12 px a pass
    return np.asarray(im) > 0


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
    # credit: the plate's record decides the unit (credits.RENDER_RECORD, keyed to this file's sha256)
    req = CR.required_lines({"shot": spec["shot"], "plates": [{"id": "PL-7", "sha256": pl["sha256"]}]})
    for r in req:
        if r not in spec["unit"]["lines"] and r != CR.BASIS_CREDIT:
            out.append(f"credit line {r!r} is required and is not in the unit")
    if CR.BASIS_CREDIT.split(",")[0] not in spec["unit"]["lines"][0] or " ".join(spec["unit"]["lines"][:2]) != CR.BASIS_CREDIT:
        out.append("the Basis credit is not whole in the unit")
    if any("stars" in ln for ln in spec["unit"]["lines"]):
        out.append("'stars invented' is withdrawn for PL-7 (amendment 7 item 4): the plate has no generated stars")
    if spec["viewcap"]["text"] != VIEW_CAPTION:
        out.append(f"the viewpoint caption is {spec['viewcap']['text']!r}")
    if spec["unit"]["role"] != CR.UNIT_ROLE:
        out.append("the unit is set at the credit floor")
    texts = [spec["west"]["text"]] + spec["inset"]["polar_label"] + spec["inset"]["band_label"]
    if any("east" in s.lower() for s in texts):
        out.append("no 'east' label on shots 23 and 56 (amendment 7 item 3: a view looking west cannot show the eastern horizon)")
    if " ".join(spec["inset"]["polar_label"]) != "at some longitudes, depends on how Earth stopped" or " ".join(spec["inset"]["band_label"]) != "western half of the horizon":
        out.append("the inset's two plan labels are not the plan's words")
    return out


def placement_problems(spec: dict, frames=None) -> list:
    """Every overlay ink keeps CLEAR px from the plate's visible content and lies in title-safe above the subtitle zone; contrast 4.5."""
    out = []
    nf = int(spec["frames"])
    frames = frames if frames is not None else sorted(set(list(range(0, nf, max(1, nf // 24))) + [nf - 1]
                                                          + [int(round(c["t"] * FPS)) for c in spec["cues"]]
                                                          + [min(nf - 1, int(round(c["t"] * FPS)) + 6) for c in spec["cues"]]))
    for i in frames:
        i = min(max(i, 0), nf - 1)
        t = i / FPS
        ph = plate_layer(spec, i)
        zone = forbidden_zone(ph)
        lum = X.luminance(ph)
        for p in text_prims(spec, t) + line_prims(spec, t):
            if p["alpha"] < 0.02 or p.get("part") == "tag":
                continue
            b = P.text_box(p) if p["k"] == "text" else P.prim_box(p)
            x0, y0, x1, y1 = [int(round(v)) for v in b]
            if not X._inside(b, P.SAFE):
                out.append(f"frame {i}: {p.get('key')} {tuple(round(v) for v in b)} is outside title-safe {P.SAFE}")
            if b[3] > C.CAPTION_TOP - 24 and p["k"] == "text":
                out.append(f"frame {i}: {p.get('key')} is within 24 px of the subtitle zone")
            reg = zone[max(0, y0):y1 + 1, max(0, x0):x1 + 1]
            if reg.size and reg.any():
                out.append(f"frame {i}: {p.get('key')} {tuple(round(v) for v in b)} lies within {CLEAR} px of the plate's visible content")
            if p["k"] == "text" and p["alpha"] > 0.999:
                under = lum[max(0, y0 - 6):y1 + 6, max(0, x0 - 6):x1 + 6]
                bg = float(np.percentile(under, 99))
                fg = float(C.rel_lum(np.array(P.hexrgb(p["colour"]), np.float32)[None])[0])
                ratio = (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)
                if ratio < C.CONTRAST_MIN:
                    out.append(f"frame {i}: {p.get('key')} contrast {ratio:.2f}")
        if out:
            break
    # nothing overlaps: every pair of texts, and the Sun arrow's tile against the texts and the inset panel
    t_end = nf / FPS
    tb = [(p["key"], P.text_box(p)) for p in text_prims(spec, t_end) if p["k"] == "text" and p["alpha"] > 0.02]
    sa = spec["sun_arrow"]
    L = int(sa["length"])
    arrow = (sa["tail"][0] - 40, sa["tail"][1] - L - 40, sa["tail"][0] + 40, sa["tail"][1] + 4)
    tick = (spec["west"]["xy"][0] - 6, spec["west"]["xy"][1] + 8, spec["west"]["xy"][0] + 6, spec["west"]["xy"][1] + 44)
    items = tb + [("sun_arrow", arrow), ("west_tick", tick)]
    ib0 = tuple(spec["inset"]["box"])
    for a_i in range(len(items)):
        for b_i in range(a_i + 1, len(items)):
            ka, a = items[a_i]
            kb, b = items[b_i]
            if {ka, kb} == {"west", "west_tick"} or {ka, kb} == {"sun_arrow", "west_tick"}:
                continue
            if X._overlap((a[0] - 4, a[1] - 4, a[2] + 4, a[3] + 4), b):
                out.append(f"{ka} overlaps {kb}")
    for k, b in items:
        if k not in ("polar0", "polar1", "polar2", "polar3", "band0", "band1", "band2") and X._overlap(b, ib0) and k != "heading":
            out.append(f"{k} {tuple(round(v) for v in b)} overlaps the inset panel")
    # the inset panel itself keeps clear of the plate's content
    ib = spec["inset"]["box"]
    for i in frames:
        i = min(max(i, 0), nf - 1)
        zone = forbidden_zone(plate_layer(spec, i))
        if zone[int(ib[1]):int(ib[3]) + 1, int(ib[0]):int(ib[2]) + 1].any():
            out.append(f"frame {i}: the inset panel is within {CLEAR} px of the plate's visible content")
            break
    return out


def legibility_problems(spec: dict) -> list:
    out = []
    t = int(spec["frames"]) / FPS
    for p in text_prims(spec, t):
        if p["k"] != "text" or p.get("part") in ("tag", "unit"):
            continue
        cap = P.cap_px(p["role"])
        need = X.PHONE_CAP_MIN if p["role"] == "credit" else C.PHONE_LABEL_CAP_MIN
        if cap < need:
            out.append(f"{p['key']}: cap height {cap:.1f} px is under {need} (6 or 8 px at 390 px wide)")
    return out


def rows(spec: dict) -> dict:
    """Rows on screen at the end of the shot: the viewpoint caption 1, the unit 1 (counts as one item), 'west' 1, the inset's two labels 2."""
    return {"rows": 1 + 1 + 1 + INSET_LABEL_ROWS}


def timing_problems(spec: dict) -> list:
    out = []
    ts = [float(c["t"]) for c in spec["cues"]]
    if any(b - a < RU.EVENT_GAP - 1e-9 for a, b in zip(ts, ts[1:])):
        out.append("two arrivals closer than 0.4 s (look spec 7)")
    for c in spec["cues"]:
        if c.get("word_t") is not None and c["t"] > c["word_t"] + RU.FRAME_TOL:
            out.append(f"cue {c['action']} is later than its word")
    if rows(spec)["rows"] > RU.MAX_LINES:
        out.append(f"{rows(spec)['rows']} text rows (at most {RU.MAX_LINES})")
    return out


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
            d = np.abs(fr.astype(np.int16) - ph.astype(np.int16)).max(axis=2)
            records.append({"frame": i, "composite_sha256": hashlib.sha256(fr.tobytes()).hexdigest(),
                            "plate_region_sha256": hashlib.sha256(ph[free].tobytes()).hexdigest(),
                            "composite_region_sha256": hashlib.sha256(fr[free].tobytes()).hexdigest(),
                            "window": [round(v, 3) for v in window_box(spec, i)], "free_pixels": int(free.sum()),
                            "differing_pixels": int(((d > 0) & free).sum())})
            yield fr
    C.encode_frames(frames(), nf, path, C.DEFAULT_ENCODER)
    tag = C.tag_colr_range(path)
    m = {"shot": n, "clip": str(path), "clip_sha256": C.sha256(path), "frames": nf, "fps": FPS, "size": [W, H],
         "wall_seconds": round(time.time() - t0, 1),
         "plate": {"id": "PL-7", "path": spec["plate"]["path"], "sha256": spec["plate"]["sha256"], "size": [3840, 2160]},
         "windows": {"first": window_box(spec, 0), "last": window_box(spec, nf - 1), "zoom": [window(spec, 0)[0], window(spec, nf - 1)[0]]},
         "spec": {"path": str(spec_path(n).relative_to(ROOT)), "sha256": C.sha256(spec_path(n))},
         "timing": {"path": str(Path(C.TIMING).relative_to(ROOT)), "sha256": C.sha256(C.TIMING)},
         "cues": [{"action": c["action"], "t": c["t"], "word_t": c.get("word_t")} for c in spec["cues"]],
         "credit_lines": spec["unit"]["lines"], "viewpoint_caption": spec["viewcap"]["text"],
         "encoder": {"name": C.DEFAULT_ENCODER, "colour_atom": tag, "colour_probe": C.probe_colour(path)},
         "code": C.code_revision()}
    m["frame_records"] = {"count": len(records), "all_equal_away_from_overlays": all(r["differing_pixels"] == 0 for r in records),
                          "differing_pixels_total": sum(r["differing_pixels"] for r in records), "rows": rows(spec)}
    (out_dir / f"shot-{n:02d}.frame-records.json").write_text(json.dumps(records, indent=1) + "\n", encoding="utf-8")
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
