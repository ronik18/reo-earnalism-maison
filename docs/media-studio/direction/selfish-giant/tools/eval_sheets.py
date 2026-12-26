#!/usr/bin/env python3
"""First-pass measurements of reference-sheet candidates (The Selfish Giant, lift sheets of 22 December 2026).

    eval_sheets.py FOLDER --out OUTDIR [--expect sheet-expectations-v3.json] [--models DIR] [--skill SOFTWARE_DIR]
                   [--size 1328x1328] [--thumb 420]

FOLDER holds candidates named <subject>--c<N>.png (any other picture is measured under its own stem).
OUTDIR gets eval.json, eval.md, contact-<subject>.jpg and contact-all.jpg. It must be empty or absent, must not be
inside FOLDER and must not be inside a git work tree: the contact sheets are private media.

What this is: measurements and flags that tell a reviewer where to look first. A flag is never a defect of record and
no flag is never a pass. The gates of record are the skill's own (`gate-candidates`, `check-candidates`, the still
review), and the verdict is the independent FV-1 reviewer's. This file is a maker's note: it is not shown to that
reviewer before the verdict (pack_fv1.py keeps it sealed).

Measured per picture: size, mode, bytes, sha256; sharpness (variance of the Laplacian, Tenengrad, edge share);
exposure (black and white clipping, mean and percentiles of luma); dark bands and straight frame lines near the edges;
background (colour, uniformity) and the foreground it leaves (share, box, which edges it touches); the foreground
palette (k-means in Lab); a style vector (line density, saturation, flatness, colour spread); faces and hands found by
the skill's sheet gate when its two pinned MediaPipe files are given (--models) and the skill can be imported; and, for
subjects the expectation file marks, the number of deep gaps between digits in the foreground outline (convexity
defects: four gaps for an open, spread, five-digit hand).

Measured across pictures: byte-identical and near-identical candidates; sharpness against the subject's median;
palette distance between subjects; shared-colour checks for the groups the expectation file names (the Giant's skin and
sleeve across his sheets, the boy across his); style outliers.

Needs: Python 3.10+, numpy, Pillow, OpenCV. Optional: mediapipe plus the skill's software folder, for faces and hands.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
import cv2

SCHEMA = "sg.sheet-eval/1"
CAND = re.compile(r"^(?P<subject>.+)--c(?P<n>\d+)$")
EXTS = (".png", ".jpg", ".jpeg", ".webp")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def in_git_tree(path):
    p = Path(path).resolve()
    return any((q / ".git").exists() for q in (p, *p.parents))


def lab_of(rgb):
    return cv2.cvtColor(rgb.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)   # L 0..100, a and b about -127..127


def hexrgb(lab):
    px = cv2.cvtColor(np.array([[lab]], dtype=np.float32), cv2.COLOR_LAB2RGB)[0, 0]
    r, g, b = (int(round(float(min(1.0, max(0.0, v))) * 255)) for v in px)
    return f"#{r:02x}{g:02x}{b:02x}"


def border_ring(h, w, frac):
    m = np.zeros((h, w), bool)
    t = max(2, int(round(min(h, w) * frac)))
    m[:t] = m[-t:] = True
    m[:, :t] = m[:, -t:] = True
    return m


def palette(lab_px, k=6, seed=7):
    """[{lab, hex, share}] of up to k clusters, largest first. lab_px is N x 3 float32."""
    n = len(lab_px)
    if n < 50:
        return []
    rng = np.random.default_rng(seed)
    sample = lab_px[rng.choice(n, size=min(n, 20000), replace=False)].astype(np.float32)
    k = min(k, max(1, len(np.unique(sample.round(0), axis=0))))
    cv2.setRNGSeed(seed)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5)
    _, labels, centres = cv2.kmeans(sample, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.ravel(), minlength=k).astype(float)
    order = np.argsort(-counts)
    return [{"lab": [round(float(v), 1) for v in centres[i]], "hex": hexrgb(centres[i]),
             "share": round(float(counts[i] / counts.sum()), 4)} for i in order if counts[i] > 0]


def palette_distance(pa, pb):
    """Symmetric share-weighted nearest-colour distance (Lab, CIE76). None when either palette is empty."""
    if not pa or not pb:
        return None

    def one(x, y):
        yl = np.array([c["lab"] for c in y])
        return sum(c["share"] * float(np.min(np.linalg.norm(yl - np.array(c["lab"]), axis=1))) for c in x)
    return round((one(pa, pb) + one(pb, pa)) / 2, 2)


def shared_colours(pa, pb, top=3, tol=15.0):
    """For each of A's `top` largest colours, the nearest colour of B and its distance; matched when within tol."""
    rows = []
    if not pa or not pb:
        return rows
    bl = np.array([c["lab"] for c in pb])
    for c in pa[:top]:
        d = np.linalg.norm(bl - np.array(c["lab"]), axis=1)
        j = int(np.argmin(d))
        rows.append({"a": c["hex"], "a_share": c["share"], "b": pb[j]["hex"], "b_share": pb[j]["share"],
                     "delta_e": round(float(d[j]), 1), "matched": bool(d[j] <= tol)})
    return rows


def digit_gaps(fg):
    """Deep gaps between protrusions of the largest foreground shape (convexity defects). An open spread hand with
    five digits shows four. Returns {gaps, hull_solidity} or None when there is no usable shape."""
    cnts, _ = cv2.findContours(fg.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None
    c = max(cnts, key=cv2.contourArea)
    area = cv2.contourArea(c)
    if area < 0.01 * fg.size:
        return None
    eps = 0.004 * cv2.arcLength(c, True)
    c = cv2.approxPolyDP(c, eps, True)
    hull_i = cv2.convexHull(c, returnPoints=False)
    hull_area = cv2.contourArea(cv2.convexHull(c))
    x, y, w, h = cv2.boundingRect(c)
    diag = float(np.hypot(w, h))
    gaps = 0
    try:
        defects = cv2.convexityDefects(c, hull_i)
    except cv2.error:
        defects = None
    if defects is not None:
        pts = c.reshape(-1, 2).astype(float)
        for s, e, f, d in defects.reshape(-1, 4):
            depth = d / 256.0
            a, b, far = pts[s], pts[e], pts[f]
            v1, v2 = a - far, b - far
            cosang = float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-9))
            angle = float(np.degrees(np.arccos(max(-1.0, min(1.0, cosang)))))
            if depth > 0.07 * diag and angle < 95:
                gaps += 1
    return {"gaps": gaps, "hull_solidity": round(float(area / (hull_area + 1e-9)), 3)}


def flood_background(rgb, lab, step=6, diff=3):
    """True where the picture's edges reach without crossing a drawn line: a flood from seeds along the border that
    follows soft gradients (a pale wall shading into a pale ground) and stops at outlines. Seeds are only border pixels
    of a background tone: a colour that holds at least a fifth of the border ring (so a sleeve that enters from one
    edge is not taken for background). On a sheet with a plain background the result is the background; on a scene it
    is whatever smooth areas of the main border tones touch the edges."""
    h, w = rgb.shape[:2]
    ring = border_ring(h, w, 0.03)
    tones = [np.array(c["lab"]) for c in palette(lab[ring], k=3) if c["share"] >= 0.2]
    if not tones:
        tones = [np.median(lab[ring], axis=0)]
    img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    mask = np.zeros((h + 2, w + 2), np.uint8)
    seeds = [(x, y) for x in range(0, w, step) for y in (0, h - 1)] + [(x, y) for y in range(0, h, step) for x in (0, w - 1)]
    flags = 4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY
    for x, y in seeds:
        if not mask[y + 1, x + 1] and min(float(np.linalg.norm(lab[y, x] - t)) for t in tones) < 8:
            cv2.floodFill(img, mask, (x, y), 0, (diff,) * 3, (diff,) * 3, flags)
    return mask[1:-1, 1:-1] > 0


def frame_lines(luma, frac=0.06):
    """Sides on which a long straight edge runs parallel to the picture edge inside the outer `frac` (a drawn frame or
    border). Whole-row and whole-column edge strength against the picture's own median."""
    g = luma.astype(np.float32)
    gy = np.abs(np.diff(g, axis=0))       # strength of horizontal lines, per row
    gx = np.abs(np.diff(g, axis=1))       # strength of vertical lines, per column
    rows = (gy > 18).mean(axis=1)         # share of the row that is an edge
    cols = (gx > 18).mean(axis=0)
    h, w = g.shape
    t_r, t_c = max(3, int(h * frac)), max(3, int(w * frac))
    sides = []
    for name, band in (("top", rows[2:t_r]), ("bottom", rows[-t_r:-2]), ("left", cols[2:t_c]), ("right", cols[-t_c:-2])):
        if band.size and float(band.max()) > 0.7:
            sides.append(name)
    return sides


def measure(path, expect_size):
    im = Image.open(path)
    info = {"file": path.name, "bytes": path.stat().st_size, "sha256": sha256(path), "format": im.format,
            "mode": im.mode, "width": im.width, "height": im.height, "png_text_chunks": sorted(getattr(im, "text", {}) or {})}
    flags = []
    if expect_size and (im.width, im.height) != expect_size:
        flags.append(("size", f"{im.width}x{im.height}, expected {expect_size[0]}x{expect_size[1]}"))
    if im.mode not in ("RGB",):
        flags.append(("mode", f"mode {im.mode}, expected 8-bit RGB"))
    if info["png_text_chunks"]:
        flags.append(("metadata", "PNG text chunks present: " + ", ".join(info["png_text_chunks"])))
    rgb = np.asarray(im.convert("RGB"))
    h, w = rgb.shape[:2]
    luma = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    lap = cv2.Laplacian(luma.astype(np.float32), cv2.CV_32F, ksize=3)
    sx, sy = cv2.Sobel(luma.astype(np.float32), cv2.CV_32F, 1, 0), cv2.Sobel(luma.astype(np.float32), cv2.CV_32F, 0, 1)
    edges = cv2.Canny(luma, 50, 150)
    info["sharpness"] = {"laplacian_var": round(float(lap.var()), 1),
                         "tenengrad": round(float((sx ** 2 + sy ** 2).mean()), 1),
                         "edge_share": round(float((edges > 0).mean()), 4)}
    info["exposure"] = {"luma_mean": round(float(luma.mean()), 1),
                        "luma_p01": int(np.percentile(luma, 1)), "luma_p99": int(np.percentile(luma, 99)),
                        "black_share": round(float((luma <= 4).mean()), 4),
                        "white_share": round(float((luma >= 251).mean()), 4),
                        "any_channel_255_share": round(float((rgb.max(axis=2) == 255).mean()), 4)}
    if info["exposure"]["black_share"] > 0.02:
        flags.append(("clip_black", f"{info['exposure']['black_share']:.1%} of pixels at black"))
    if info["exposure"]["white_share"] > 0.25:
        flags.append(("clip_white", f"{info['exposure']['white_share']:.1%} of pixels at white"))
    t = max(2, int(round(min(h, w) * 0.02)))
    bands = [n for n, s in (("top", luma[:t]), ("bottom", luma[-t:]), ("left", luma[:, :t]), ("right", luma[:, -t:]))
             if float(s.mean()) < 24 and float(s.std()) < 6]
    info["dark_bands"] = bands
    if bands:
        flags.append(("dark_band", "dark strip at the " + ", ".join(bands) + " edge"))
    lines = frame_lines(luma)
    info["frame_lines"] = lines
    if lines:
        flags.append(("frame_line", "a long straight line near the " + ", ".join(lines) + " edge (frame or border?)"))
    lab = lab_of(rgb)
    ring = border_ring(h, w, 0.03)
    bg = np.median(lab[ring], axis=0)
    back = flood_background(rgb, lab)             # what the picture edges reach without crossing a line
    covered = float(back[ring].mean())
    plain = covered > 0.85 and not path.name.startswith("plate-")
    fg = (~back).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    fg = cv2.morphologyEx(cv2.morphologyEx(fg, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
    uniform = covered
    box, touches = None, []
    if fg.any():
        ys, xs = np.nonzero(fg)
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
        box = [x0, y0, x1 + 1, y1 + 1]
        m = 2
        touches = [n for n, c in (("left", x0 <= m), ("right", x1 >= w - 1 - m), ("top", y0 <= m), ("bottom", y1 >= h - 1 - m)) if c]
    info["background"] = {"lab": [round(float(v), 1) for v in bg], "hex": hexrgb(bg), "ring_reached_from_edges": round(uniform, 3),
                          "plain": plain, "foreground_share": round(float(fg.mean()), 4), "foreground_box": box,
                          "foreground_touches": touches}
    fg_px = lab[fg.astype(bool)] if plain and fg.any() else lab.reshape(-1, 3)
    info["palette_of"] = "foreground" if plain and fg.any() else "whole picture"
    info["palette"] = palette(fg_px)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    sat = hsv[..., 1][fg.astype(bool)] if plain and fg.any() else hsv[..., 1].ravel()
    mean = cv2.blur(luma.astype(np.float32), (5, 5))
    sq = cv2.blur(luma.astype(np.float32) ** 2, (5, 5))
    local_std = np.sqrt(np.maximum(sq - mean ** 2, 0))
    region = fg.astype(bool) if plain and fg.any() else np.ones_like(fg, bool)
    q = np.floor((fg_px - np.array([0, -128, -128], np.float32)) / np.array([100 / 16, 16, 16], np.float32)).astype(int)
    bins = np.bincount(np.clip(q[:, 0], 0, 15) * 256 + np.clip(q[:, 1], 0, 15) * 16 + np.clip(q[:, 2], 0, 15), minlength=4096)
    order = np.sort(bins)[::-1].cumsum() / max(1, bins.sum())
    info["style"] = {"edge_share": info["sharpness"]["edge_share"],
                     "sat_mean": round(float(sat.mean()) if sat.size else 0.0, 1),
                     "sat_p95": round(float(np.percentile(sat, 95)) if sat.size else 0.0, 1),
                     "flat_share": round(float((local_std[region] < 3).mean()), 3),
                     "colour_bins_99": int(np.searchsorted(order, 0.99) + 1)}
    info["_fg"] = fg.astype(bool)
    info["_rgb"] = rgb
    info["flags"] = flags
    return info


def load_gate(skill, models):
    """(judge function or None, why not). Reuses the skill's own sheet gate; nothing is downloaded, nothing written."""
    if not models:
        return None, "no --models folder given (face_landmarker.task and hand_landmarker.task, pinned by sha256)"
    try:
        sys.path.insert(0, str(skill))
        from eav import sheetgate
    except Exception as e:   # the skill, or a library it needs, is not importable here
        return None, f"the skill's sheet gate could not be imported from {skill} ({type(e).__name__}: {e})"
    try:
        backend = sheetgate.BACKEND_FACTORY(sheetgate.models_dir(str(models)))
    except Exception as e:
        return None, f"the sheet gate's backend did not start ({type(e).__name__}: {e})"

    def judge(path):
        v = sheetgate.judge(path, backend)
        if v is None:
            why = "; ".join(f"{k}: {w}" for k, w in sorted(backend.unavailable.items()))
            return {"state": "not run", "why": why or "not a reference candidate name (anchor-... or plate-...)"}
        return {"state": sheetgate.word(v), "faces": v.get("faces"), "hands": v.get("hands"), "eyes": v.get("eyes"),
                "checks": v.get("checks"), "notes": v.get("notes")}
    judge.close = getattr(backend, "close", lambda: None)
    return judge, ""


def label(img, text, height=26):
    w = img.width
    bar = Image.new("RGB", (w, height), (24, 24, 24))
    ImageDraw.Draw(bar).text((6, 6), text, fill=(235, 235, 235))
    out = Image.new("RGB", (w, img.height + height), (24, 24, 24))
    out.paste(bar, (0, 0))
    out.paste(img, (0, height))
    return out


def thumb(rgb, side):
    im = Image.fromarray(rgb)
    im.thumbnail((side, side), Image.LANCZOS)
    canvas = Image.new("RGB", (side, side), (60, 60, 60))
    canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    return canvas


def row_sheet(cells, gap=8):
    h = max(c.height for c in cells)
    w = sum(c.width for c in cells) + gap * (len(cells) - 1)
    out = Image.new("RGB", (w, h), (24, 24, 24))
    x = 0
    for c in cells:
        out.paste(c, (x, 0))
        x += c.width + gap
    return out


def stack(rows, gap=8):
    w = max(r.width for r in rows)
    h = sum(r.height for r in rows) + gap * (len(rows) - 1)
    out = Image.new("RGB", (w, h), (24, 24, 24))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height + gap
    return out


def robust_z(values):
    v = np.array(values, float)
    med = np.median(v)
    mad = np.median(np.abs(v - med)) * 1.4826
    return [0.0 if mad < 1e-9 else float((x - med) / mad) for x in v]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("folder")
    ap.add_argument("--out", required=True)
    ap.add_argument("--expect", help="sheet-expectations JSON (subjects, counts, shared-colour groups)")
    ap.add_argument("--models", help="folder holding the two pinned MediaPipe task files")
    ap.add_argument("--skill", default=str(Path(__file__).resolve().parents[5] / "skills/earnalism-audiovisual/software"))
    ap.add_argument("--size", default="1328x1328")
    ap.add_argument("--thumb", type=int, default=420)
    a = ap.parse_args(argv)
    folder, out = Path(a.folder).resolve(), Path(a.out).resolve()
    if not folder.is_dir():
        sys.exit(f"not a folder: {folder}")
    if out == folder or folder in out.parents:
        sys.exit("--out must not be inside the candidates folder (a job's folder is never written to)")
    if in_git_tree(out if out.exists() else out.parent):
        sys.exit("--out is inside a git work tree: contact sheets are private media and stay outside the repository")
    if out.exists() and any(out.iterdir()):
        sys.exit(f"--out exists and is not empty: {out}")
    out.mkdir(parents=True, exist_ok=True)
    expect_size = tuple(int(x) for x in a.size.lower().split("x")) if a.size else None
    expect = json.loads(Path(a.expect).read_text(encoding="utf-8")) if a.expect else {}
    subjects_x = expect.get("subjects", {})
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in EXTS and not p.name.startswith("."))
    if not files:
        sys.exit(f"no pictures in {folder}")
    judge, gate_why = load_gate(Path(a.skill), a.models)
    rows = []
    for p in files:
        m = CAND.match(p.stem)
        subject, cand = (m["subject"], int(m["n"])) if m else (p.stem, None)
        info = measure(p, expect_size)
        info.update(subject=subject, candidate=cand)
        x = subjects_x.get(subject, {})
        info["gate"] = judge(p) if judge else {"state": "not run", "why": gate_why}
        g = info["gate"]
        if g["state"] != "not run":
            for what in ("faces", "hands"):
                want = x.get(what)
                if want is not None and g.get(what) is not None and g.get(what) != want:
                    info["flags"].append((f"{what}_count", f"the sheet gate found {g.get(what)} {what}, the brief shows {want} "
                                          "(a landmark model on a drawing: look, do not count on it)"))
        if x.get("digit_gaps") is not None:
            info["digits"] = digit_gaps(info["_fg"]) if info["background"]["plain"] else None
            if info["digits"] is None:
                info["flags"].append(("digits_unmeasured", "no plain background or no shape: digit gaps not measured"))
            elif info["digits"]["gaps"] != x["digit_gaps"]:
                info["flags"].append(("digit_gaps", f"{info['digits']['gaps']} deep gap(s) in the outline, an open "
                                      f"five-digit hand shows {x['digit_gaps']} (outline heuristic: count the fingers by eye)"))
        if x.get("plain_background") and not info["background"]["plain"]:
            info["flags"].append(("background", "the brief asks a plain pale background; lines or scenery reach the picture edges"))
        if x.get("plain_background") and info["background"]["plain"] and info["background"]["lab"][0] < 70:
            info["flags"].append(("background_dark", f"plain background but not pale (L {info['background']['lab'][0]})"))
        allowed = set(x.get("may_touch", []))
        if "may_touch" in x and info["background"]["plain"]:
            extra = [s for s in info["background"]["foreground_touches"] if s not in allowed]
            if extra:
                info["flags"].append(("cropped", "the subject touches the " + ", ".join(extra) + " edge; the brief keeps it inside the picture"))
        if subjects_x and subject not in subjects_x:
            info["flags"].append(("unknown_subject", "no brief of this name in the expectation file"))
        rows.append(info)

    by_subject = {}
    for r in rows:
        by_subject.setdefault(r["subject"], []).append(r)
    for subject, group in by_subject.items():     # within a subject
        med = float(np.median([r["sharpness"]["laplacian_var"] for r in group]))
        for r in group:
            r["sharpness"]["vs_subject_median"] = round(r["sharpness"]["laplacian_var"] / med, 2) if med else None
            if med and r["sharpness"]["laplacian_var"] < 0.6 * med:
                r["flags"].append(("soft", f"sharpness {r['sharpness']['vs_subject_median']} of the subject's median"))
        want = subjects_x.get(subject, {}).get("candidates")
        if want and len(group) != want:
            for r in group:
                r["flags"].append(("candidate_count", f"{len(group)} candidate(s) of this subject, the job makes {want}"))
        for i, r in enumerate(group):
            for s in group[i + 1:]:
                if r["sha256"] == s["sha256"]:
                    r["flags"].append(("duplicate", f"byte-identical to {s['file']}"))
                    s["flags"].append(("duplicate", f"byte-identical to {r['file']}"))
                else:
                    ta, tb = (cv2.resize(q["_rgb"], (64, 64), interpolation=cv2.INTER_AREA).astype(float) for q in (r, s))
                    if float(np.abs(ta - tb).mean()) < 2.0:
                        r["flags"].append(("near_duplicate", f"nearly the same picture as {s['file']}"))
                        s["flags"].append(("near_duplicate", f"nearly the same picture as {r['file']}"))
    missing = sorted(set(subjects_x) - set(by_subject))

    names = sorted(by_subject)
    pal = {}
    for i, sa in enumerate(names):                # between subjects
        for sb in names[i + 1:]:
            d = [palette_distance(x["palette"], y["palette"]) for x in by_subject[sa] for y in by_subject[sb]]
            d = [v for v in d if v is not None]
            pal[f"{sa} vs {sb}"] = {"median": round(float(np.median(d)), 2), "min": min(d), "max": max(d)} if d else None
    shared = []
    for grp in expect.get("shared_colour_groups", []):
        present = [s for s in grp["subjects"] if s in by_subject]
        for i, sa in enumerate(present):
            for sb in present[i + 1:]:
                for x in by_subject[sa]:
                    for y in by_subject[sb]:
                        m = shared_colours(x["palette"], y["palette"])
                        shared.append({"what": grp["what"], "a": x["file"], "b": y["file"],
                                       "matched": sum(1 for c in m if c["matched"]), "of": len(m), "colours": m})
    plain_rows = [r for r in rows if r["background"]["plain"]]
    for key in ("edge_share", "sat_mean", "flat_share", "colour_bins_99"):
        pool = plain_rows if len(plain_rows) >= 6 else (rows if len(rows) >= 6 else [])   # too few sheets: no outlier call
        for r, z in zip(pool, robust_z([r["style"][key] for r in pool])):
            r["style"].setdefault("robust_z", {})[key] = round(z, 2)
            if abs(z) > 3.5:
                r["flags"].append(("style_outlier", f"{key} {r['style'][key]} is {z:+.1f} robust deviations from the other sheets"))

    side = a.thumb
    all_rows = []
    for subject in names:
        group = sorted(by_subject[subject], key=lambda r: (r["candidate"] is None, r["candidate"], r["file"]))
        big = row_sheet([label(thumb(r["_rgb"], min(900, side * 2)), f"{r['file']}  {r['sha256'][:10]}") for r in group])
        big.save(out / f"contact-{subject}.jpg", quality=90)
        all_rows.append(row_sheet([label(thumb(r["_rgb"], side), f"{r['file'][:44]}") for r in group]))
    stack(all_rows).save(out / "contact-all.jpg", quality=88)

    for r in rows:
        r.pop("_fg"), r.pop("_rgb")
        r["flags"] = [{"code": c, "detail": d} for c, d in r["flags"]]
    doc = {"schema": SCHEMA, "at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "folder_name": folder.name, "pictures": len(rows), "subjects": names, "subjects_missing": missing,
           "expected_size": a.size, "expectations_sha256": sha256(a.expect) if a.expect else None,
           "sheet_gate": "ran" if judge else f"not run: {gate_why}",
           "standing": "first-pass measurements by the maker; flags say where to look; no flag is not a pass; not the "
                       "gate of record and not a review",
           "items": rows, "palette_distance_between_subjects": pal, "shared_colour_checks": shared}
    (out / "eval.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    md = [f"# Sheet candidates, first-pass measurements ({folder.name})", "",
          f"{len(rows)} picture(s), {len(names)} subject(s). Sheet gate: {doc['sheet_gate']}.",
          "Flags say where to look. No flag is not a pass. This table is a maker's note and stays sealed from the "
          "independent reviewer until the verdict.", ""]
    if missing:
        md += ["Subjects of the expectation file with no picture here: " + ", ".join(missing) + ".", ""]
    md += ["| File | sha256 | Size | Sharp (Lap. var) | vs subject | Black / white clip | Background | Fg touches | Faces / hands (gate) | Digit gaps | Flags |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r["file"]):
        g = r["gate"]
        gate = f"{g.get('faces')} / {g.get('hands')} ({g['state']})" if g["state"] != "not run" else "not run"
        dg = r.get("digits")
        md.append("| " + " | ".join([
            r["file"], r["sha256"][:12], f"{r['width']}x{r['height']}", str(r["sharpness"]["laplacian_var"]),
            str(r["sharpness"].get("vs_subject_median")),
            f"{r['exposure']['black_share']:.2%} / {r['exposure']['white_share']:.2%}",
            f"{r['background']['hex']} {'plain' if r['background']['plain'] else 'scene'}",
            ", ".join(r["background"]["foreground_touches"]) or "none", gate,
            "" if "digits" not in r else ("not measured" if dg is None else str(dg["gaps"])),
            "; ".join(f["code"] for f in r["flags"]) or "none"]) + " |")
    md += ["", "## Flags in words", ""]
    for r in sorted(rows, key=lambda r: r["file"]):
        for f in r["flags"]:
            md.append(f"- {r['file']}: {f['detail']}")
    md += ["", "## Palette distance between subjects (Lab, share-weighted nearest colour; median over candidate pairs)", "",
           "| Pair | Median | Min | Max |", "|---|---|---|---|"]
    for k, v in pal.items():
        md.append(f"| {k} | {v['median'] if v else ''} | {v['min'] if v else ''} | {v['max'] if v else ''} |")
    if shared:
        md += ["", "## Shared-colour checks (the three largest foreground colours of A found in B within 15 Lab units)", "",
               "| What | A | B | Matched |", "|---|---|---|---|"]
        for s in shared:
            md.append(f"| {s['what']} | {s['a']} | {s['b']} | {s['matched']} of {s['of']} |")
    md += ["", "Contact sheets: contact-all.jpg and one contact-<subject>.jpg per subject, beside this file.", ""]
    (out / "eval.md").write_text("\n".join(md), encoding="utf-8")
    if judge:
        try:
            judge.close()
        except Exception:
            pass
    flagged = sum(1 for r in rows if r["flags"])
    print(f"eval_sheets: {len(rows)} picture(s), {len(names)} subject(s), {flagged} with at least one flag; "
          f"sheet gate {doc['sheet_gate'].split(':')[0]}; wrote eval.json, eval.md and {len(names) + 1} contact sheet(s) in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
