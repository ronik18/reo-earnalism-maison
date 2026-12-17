#!/usr/bin/env python3
"""Self-check of a composited shot by measurement (not a review; an independent reviewer judges the clips).

  measure.py N [--clip PATH] [--every K] [--report out.json]

Per frame (every K-th frame and every cue frame) it re-renders the frame in memory and measures:
  strings   every text on screen is a plan string of the shot (a wrapped label or a panel's pieces join to it exactly);
  framing   every overlay mark inside title-safe, clear of the tag (composite.framing_problems);
  caption   overlay ink and glow in the caption zone (rows 929 to 1079): the largest value, which must be 0;
  cover     R-D4: share of the visible planet (the plate camera's own ray test through the move) under overlay PANELS
            (panel boxes and the inset disc), and, as a stricter extra, under any overlay ink with alpha over 0.5;
  fill      share of the frame filled by the visible planet;
  plate     the finished frame against the moved plate alone: the largest difference per channel outside the overlay
            footprint grown by 64 px (shadow and bloom reach), which must be at most 2 levels;
  contrast  WCAG contrast ratio of each label's colour against the brightest 5 per cent of what lies behind it (the frame
            rendered without any text), the minimum over the frames sampled.
On the encoded clip: frame count (ffprobe) and the R-D1 aid of assembly/check_master.py (160x90 grey, step 0.10, window
12 frames 0.50): the longest run of non-changing frames.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import composite as C          # noqa: E402

sys.path.insert(0, str(C.ROOT / "production/audiovisual/earth-stops/assembly"))
import check_master as CM      # noqa: E402  (read only: the assembly lane's R-D1 aid)

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
REACH = 64


def lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rel_lum(rgb):
    return lin(rgb) @ LUMA


def grow(mask: np.ndarray, px: int) -> np.ndarray:
    """Binary dilation by about px pixels (8 x 8 blocks, then a max filter), conservative (never smaller)."""
    b = 8
    h, w = mask.shape
    small = mask.reshape(h // b, b, w // b, b).any(axis=(1, 3))
    k = 2 * (px // b + 1) + 1
    im = Image.fromarray(small.astype(np.uint8) * 255, "L").filter(ImageFilter.MaxFilter(k))
    big = np.asarray(im, dtype=np.uint8) > 0
    return np.repeat(np.repeat(big, b, axis=0), b, axis=1)


def planet_mask(view, cam):
    ys, xs = np.mgrid[0:C.H, 0:C.W].astype(np.float64) + 0.5
    u, v = view.to_plate(xs, ys)
    return cam.hit(u, v)


def panel_mask(prims):
    m = np.zeros((C.H, C.W), bool)
    ys, xs = np.mgrid[0:C.H, 0:C.W]
    for p in prims:
        if p["alpha"] < 0.5:
            continue
        if p["k"] == "panel":
            x0, y0, x1, y1 = p["box"]
            m |= (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
        elif p["k"] == "inset":
            (cx, cy), r = p["c"], p["r"]
            m |= (xs - cx) ** 2 + (ys - cy) ** 2 <= r * r
    return m


def strings_ok(spec, prims) -> list:
    allowed = set(spec["plan_text"]) | {spec["case_tag"]}
    bad = []
    for p in prims:
        if p["k"] != "text" or p["alpha"] <= 0.02:
            continue
        if p["text"] not in allowed:
            bad.append(p["text"])
        if p["key"] == "case_tag":
            continue
        if not (p["shown"] in p["text"]):
            bad.append(f"piece {p['shown']!r} not inside {p['text']!r}")
    return bad


def frames_to_measure(spec, every):
    nf = int(spec["frames"])
    fr = set(range(0, nf, every)) | {nf - 1}
    for c in spec["cues"]:
        for d in (0.0, 0.25, 1.0):
            fr.add(min(nf - 1, int(round((float(c["t"]) + d) * C.FPS))))
    return sorted(fr)


def measure_frames(spec, every=6, frames=None):
    params = C.G.load_params()
    cams = C.cameras(spec)
    rows = []
    for i in (frames if frames is not None else frames_to_measure(spec, every)):
        frame, dbg = C.render_frame(spec, params, i, cams, want_debug=True)
        prims, view, cam = dbg["prims"], dbg["view"], dbg["cam"]
        plate_u8 = C.to_u8(dbg["plate"])
        planet = planet_mask(view, cam)
        npl = max(int(planet.sum()), 1)
        panels = panel_mask(prims)
        ink = dbg["ink"]
        glow = dbg["glow"].max(axis=2)
        foot = (ink > 1 / 255) | (glow > 1 / 255)
        outside = ~grow(foot, REACH)
        diff = np.abs(frame.astype(np.int16) - plate_u8.astype(np.int16)).max(axis=2)
        cap = float(max(ink[C.CAPTION_TOP:].max(), glow[C.CAPTION_TOP:].max()))
        # contrast: the frame without any text behind each label
        no_text = [p for p in prims if p["k"] != "text" or p["key"] == "case_tag"]
        bg, _, _ = C.finish_frame(spec, params, dbg["plate"], no_text, i)
        contrasts = {}
        for p in prims:
            if p["k"] != "text" or p["key"] == "case_tag" or p["alpha"] < 0.98:
                continue
            x0, y0, x1, y1 = (int(v) for v in C.text_box(p))
            reg = bg[max(0, y0):min(C.H, y1), max(0, x0):min(C.W, x1)].reshape(-1, 3)
            if not len(reg):
                continue
            lb = float(np.percentile(rel_lum(reg), 95))
            lt = float(rel_lum(np.array(C.P.hexrgb(p["colour"]), np.float32) / 255))
            hi, lo = max(lt, lb), min(lt, lb)
            r = (hi + 0.05) / (lo + 0.05)
            k = p["shown"]
            contrasts[k] = min(contrasts.get(k, 99.0), round(r, 2))
        rows.append({"frame": i, "t": round(i / C.FPS, 3), "plate": spec["plates"][dbg["plate_index"]]["id"],
                     "scale": round(view.scale, 4), "fill": round(float(planet.mean()), 4),
                     "cover_panels": round(float((planet & panels).sum()) / npl, 4),
                     "cover_ink": round(float((planet & (ink > 0.5)).sum()) / npl, 4),
                     "caption_zone_max": round(cap, 4),
                     "plate_diff_outside_max": int(diff[outside].max()) if outside.any() else 0,
                     "plate_pixels_changed_share": round(float((diff > 2).mean()), 4),
                     "strings_bad": strings_ok(spec, prims),
                     "framing": C.framing_problems(spec, i / C.FPS, cams),
                     "contrast": contrasts})
    return rows


def clip_measures(path: Path) -> dict:
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                      "stream=nb_read_frames,width,height,r_frame_rate,codec_name,pix_fmt,profile",
                                      "-of", "json", str(path)], capture_output=True, text=True).stdout)["streams"][0]
    small = CM.decode_small(path)
    step, win = CM.diffs(small, 12)
    flags = CM.change_flags(step, win, 0.10, 0.50)
    runs = CM.static_runs(flags)
    longest = max((r[1] for r in runs), default=0)
    return {"ffprobe": info, "frames": int(info["nb_read_frames"]), "rd1_longest_static_frames": longest,
            "rd1_longest_static_s": round(longest / C.FPS, 3), "rd1_static_runs": runs[:10],
            "rd1_median_step": round(float(np.median(step[1:])), 3), "rd1_median_win": round(float(np.median(win[12:])), 3)}


def summary(spec, rows, clip=None) -> dict:
    cons = {}
    for r in rows:
        for k, v in r["contrast"].items():
            cons[k] = min(cons.get(k, 99.0), v)
    s = {"shot": spec["shot"], "frames_measured": len(rows), "frames": int(spec["frames"]),
         "fill_min": min(r["fill"] for r in rows),
         "cover_panels_max": max(r["cover_panels"] for r in rows),
         "cover_ink_max": max(r["cover_ink"] for r in rows),
         "caption_zone_max": max(r["caption_zone_max"] for r in rows),
         "plate_diff_outside_max": max(r["plate_diff_outside_max"] for r in rows),
         "scale_max": max(r["scale"] for r in rows),
         "strings_bad": sorted({b for r in rows for b in r["strings_bad"]}),
         "framing_problems": sum(len(r["framing"]) for r in rows),
         "contrast_min_by_label": cons, "contrast_min": min(cons.values()) if cons else None,
         "cues": [(c["action"], c["t"], int(round(c["t"] * C.FPS))) for c in spec["cues"]]}
    if clip:
        s["clip"] = clip_measures(clip)
    return s


def contact_sheet(clip: Path, frames: list, out: Path, cols: int = 3, w: int = 480) -> Path:
    """A small JPEG of chosen frames of the encoded clip (decoded by ffmpeg), frame numbers under each, for the README."""
    from PIL import ImageDraw
    h = w * 9 // 16
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 22)), (12, 12, 12))
    d = ImageDraw.Draw(sheet)
    for k, f in enumerate(frames):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), "-vf", f"select=eq(n\\,{f}),scale={w}:{h}:flags=lanczos",
                              "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        im = Image.frombytes("RGB", (w, h), raw)
        x, y = (k % cols) * w, (k // cols) * (h + 22)
        sheet.paste(im, (x, y))
        d.text((x + 6, y + h + 5), f"frame {f}", fill=(220, 220, 220))
    sheet.save(out, "JPEG", quality=82, optimize=True)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--clip", type=Path)
    ap.add_argument("--every", type=int, default=6)
    ap.add_argument("--report", type=Path)
    ap.add_argument("--sheet", type=Path, help="write a contact sheet of the clip's frames given with --frames")
    ap.add_argument("--frames", type=int, nargs="*")
    a = ap.parse_args(argv)
    if a.sheet:
        contact_sheet(a.clip, a.frames, a.sheet)
        return 0
    spec = C.load(a.shot)
    rows = measure_frames(spec, a.every)
    s = summary(spec, rows, a.clip)
    out = {"summary": s, "rows": rows}
    if a.report:
        a.report.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(s, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
