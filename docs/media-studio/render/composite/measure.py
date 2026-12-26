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
        elif p["k"] == "cutaway":
            x0, y0, x1, y1 = p["box"]
            m |= (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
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




# ------------------------------------------------------------------ fix pass 1 measures: cues, events, rows, encode pulse, banding

def detail_energy(a: np.ndarray) -> float:
    """Mean absolute Laplacian of a grey patch (float or uint8): the review's 'detail energy'."""
    a = a.astype(np.float32)
    lap = 4 * a[1:-1, 1:-1] - a[:-2, 1:-1] - a[2:, 1:-1] - a[1:-1, :-2] - a[1:-1, 2:]
    return float(np.abs(lap).mean())


def pulse_percent(series, period: int = 4, window: int = 8) -> float:
    """The encode's frame-type pulse in per cent: the series divided by its own centred moving average (so a push, which moves
    the trend slowly, is not counted), then the spread (largest minus smallest) of the mean by frame phase modulo `period`."""
    x = np.asarray(series, np.float64)
    pad = np.pad(x, window // 2, mode="reflect")
    trend = np.convolve(pad, np.ones(window + 1) / (window + 1), mode="valid")[: len(x)]
    r = x / trend - 1.0
    ph = [r[k::period].mean() for k in range(period)]
    return float((max(ph) - min(ph)) * 100.0)


def plateau_run(luma: np.ndarray) -> float:
    """Mean length, in pixels, of runs of equal 8-bit values along rows: contour banding is long runs of one value, dither or
    a true texture breaks them. Counted over the whole array."""
    a = np.asarray(luma)
    change = a[:, 1:] != a[:, :-1]
    runs = a.shape[0] * (1 + 0) + int(change.sum())
    return float(a.size / max(runs, 1))


def lowpass_error(decoded_luma: np.ndarray, ref_luma_float: np.ndarray, k: int = 9) -> float:
    """RMS, in 8-bit levels, of the box-filtered (k x k) difference between a decoded luma and its float reference: dither noise
    averages out, a banding staircase does not."""
    d = decoded_luma.astype(np.float32) - ref_luma_float.astype(np.float32)
    c = np.cumsum(np.cumsum(np.pad(d, ((1, 0), (1, 0))), axis=0), axis=1)
    box = (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
    return float(np.sqrt((box ** 2).mean()))


def decode_gray(path: Path, crop: tuple | None = None, frames: int | None = None) -> np.ndarray:
    """Luma frames of a clip as uint8 (n, h, w), optionally a crop (x, y, w, h) in output px. Full-range luma of the decoded
    stream, which is what a viewer's pipeline sees before its own conversion."""
    vf = (f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else "") + "format=gray"
    w, h = (crop[2], crop[3]) if crop else (C.W, C.H)
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", vf]
    if frames:
        cmd += ["-frames:v", str(frames)]
    raw = subprocess.run(cmd + ["-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w)


def pick_patches(frame_rgb: np.ndarray, planet: np.ndarray, ink: np.ndarray, n: int = 3, size: int = 256) -> list:
    """The n most textured size x size patches fully inside the planet and clear of overlay ink, non-overlapping: where an
    encode's pulse would show (clouds)."""
    g = frame_rgb.astype(np.float32) @ LUMA
    cands = []
    for y in range(0, C.H - size, 64):
        for x in range(0, C.W - size, 64):
            if planet[y:y + size, x:x + size].all() and not ink[y:y + size, x:x + size].any():
                cands.append((detail_energy(g[y:y + size, x:x + size]), x, y))
    cands.sort(reverse=True)
    out = []
    for _, x, y in cands:
        if all(abs(x - a) >= size or abs(y - b) >= size for a, b in out):
            out.append((x, y))
        if len(out) == n:
            break
    return out


def clip_pulse(path: Path, patches: list, size: int = 256) -> dict:
    """The 4-frame pulse of a clip on each patch, in per cent, and its mean."""
    per = []
    for (x, y) in patches:
        g = decode_gray(path, (x, y, size, size))
        per.append(round(pulse_percent([detail_energy(f) for f in g]), 3))
    return {"patches": [list(p) for p in patches], "pulse_percent": per, "pulse_mean": round(float(np.mean(per)), 3)}


# ------------------------------------------------------------------ the encode comparison (review R3)

def _decode_rgb(path: Path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    n = C.W * C.H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(C.H, C.W, 3)
    p.wait()


def encode_compare(n: int, out_dir: Path, candidates=("x264-8bit-crf16", "x264-10bit", "prores-hq")) -> dict:
    """Render shot n once to a lossless file, encode it with each candidate, and measure on the same three cloud patches the
    4-frame detail-energy pulse (the review's measure) and the file size."""
    out_dir.mkdir(parents=True, exist_ok=True)
    spec = C.load(n)
    params = C.G.load_params()
    cams = C.cameras(spec)
    nf = int(spec["frames"])
    lossless = out_dir / f"shot-{n:02d}.lossless.mkv"
    C.encode_frames((C.render_frame(spec, params, i, cams) for i in range(nf)), nf, lossless, "ffv1")
    mid = nf // 2
    frame, dbg = C.render_frame(spec, params, mid, cams, want_debug=True)
    patches = pick_patches(frame, planet_mask(dbg["view"], dbg["cam"]), dbg["ink"] > 1 / 255)
    res = {"shot": n, "frames": nf, "patches": patches,
           "lossless": {"bytes": lossless.stat().st_size, **clip_pulse(lossless, patches)}}
    for name in candidates:
        e = C.ENCODERS[name]
        pth = out_dir / f"shot-{n:02d}.{name}.{e['ext']}"
        C.encode_frames(_decode_rgb(lossless), nf, pth, name)
        res[name] = {"bytes": pth.stat().st_size, "path": str(pth), **clip_pulse(pth, patches)}
    return res


def banding_compare(out_dir: Path, frames: int = 12) -> dict:
    """The review's contour banding on a terminator gradient: shot 18's plate (PL-5, half lit with a vertical terminator) as a
    test picture with the same gentle push, no overlay, through the old path (no dither, crf 16 8-bit) and the new one (dither
    and each intermediate). Measured on a window across the terminator, against the float reference of the moved plate:
    the low-pass error (levels) and the mean run length of equal values along a row (pixels)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    plate = {"id": "PL-5", "source": "plates1/pl-05_0001.png", "shot_file": "pl-05.json", "from": None,
             "move": {"ease": "none", "keys": [{"t": 0.0, "zoom": 0.96, "centre": [0.5, 0.5]},
                                               {"t": "end", "zoom": 1.0, "centre": [0.5, 0.5]}]}}
    spec = {"shot": 99, "template": "T1", "case_tag": C.K.CASE_TAGS[0], "plan_row": "", "frames": frames,
            "duration": frames / C.FPS, "plan_text": [], "strings": {}, "cues": [{"action": "x", "t": 0.0}],
            "plates": [plate], "elements": [], "notes": [], "questions": [], "ref": ""}
    params = C.G.load_params()
    cams = C.cameras(spec)
    win = (860, 300, 1100, 780)               # x0, y0, x1, y1: across the terminator, away from the tag
    out = {"window": win, "frames": frames}
    plain_w = np.array([0.299, 0.587, 0.114], np.float32)     # swscale's default matrix when none is given
    bt709_w = LUMA
    keep = C.DITHER_ON
    try:
        for dith in (False, True):
            C.DITHER_ON = dith
            rendered, refs = [], []
            for i in range(frames):
                fr, dbg = C.render_frame(spec, params, i, cams, want_debug=True)
                rendered.append(fr)
                refs.append(dbg["plate"])
            for name in ("x264-8bit-crf16", "x264-10bit", "prores-hq"):
                if not dith and name == "prores-hq":
                    continue
                e = C.ENCODERS[name]
                pth = out_dir / f"banding-{'dither' if dith else 'plain'}-{name}.{e['ext']}"
                C.encode_frames(iter(rendered), frames, pth, name)
                k = frames // 2
                g = decode_gray(pth)[k][win[1]:win[3], win[0]:win[2]]
                w = plain_w if e.get("plain") else bt709_w
                ref = (refs[k][win[1]:win[3], win[0]:win[2]] @ w) * 255.0
                out[f"{'dither' if dith else 'plain'}:{name}"] = {
                    "lowpass_error_levels": round(lowpass_error(g, ref), 4), "plateau_px": round(plateau_run(g), 2),
                    "bytes": pth.stat().st_size}
    finally:
        C.DITHER_ON = keep
    return out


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
         "cues": [(c["action"], c["t"], int(round(c["t"] * C.FPS))) for c in spec["cues"]],
         "cue_word_error_s": C.RU.cue_word_errors(spec),
         "forced_moves": spec.get("forced_moves", []),
         "events": [(round(t, 3), a) for t, a in C.RU.events(spec)],
         "min_gap_between_events_s": (round(min(b[0] - a[0] for a, b in zip(C.RU.events(spec), C.RU.events(spec)[1:])), 3)
                                      if len(C.RU.events(spec)) > 1 else None),
         "max_text_rows": C.max_rows(spec),
         "credit_lines_required": C.CR.required_lines(spec)}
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
    ap.add_argument("--encode-compare", type=Path, help="render the shot once and compare the encoders into this folder")
    ap.add_argument("--banding-compare", type=Path, help="the terminator-gradient banding test into this folder")
    a = ap.parse_args(argv)
    if a.banding_compare:
        res = banding_compare(a.banding_compare)
        if a.report:
            a.report.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(res, indent=1))
        return 0
    if a.encode_compare:
        res = encode_compare(a.shot, a.encode_compare)
        if a.report:
            a.report.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(res, indent=1))
        return 0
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
