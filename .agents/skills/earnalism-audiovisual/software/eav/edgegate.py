"""Outline and edge-integrity gate for clips and stills (owner request 9 Dec 2026: review the character's edge area,
eyes, hands and every noticeable anomaly "very carefully"; earlier: outline loss in motion on Wan takes).

The house style is flat 2-D with a dark outline. Video models soften, drop or shimmer that outline as a figure moves;
nothing measured it. Method: classical OpenCV, no model and no download. Each sampled frame is cut into a 3 x 3 grid;
per cell the fraction of pixels with a strong gradient (the outline density) and the frame's Laplacian sharpness are
recorded. Then, over the clip:

  * outline loss: a cell that has outlines (median density above FLOOR) falls below LOSS_REVIEW x its own median for
    LOSS_REVIEW_RUN consecutive samples (needs_review), or below LOSS_FAIL x for LOSS_FAIL_RUN (fail);
  * flicker: in several cells the density leaps up or down between consecutive samples, repeatedly (a cut, where almost
    every cell leaps together, is not flicker);
  * smear: the frame's sharpness falls below SMEAR x the clip's median for several consecutive samples;
  * fade: the outline density of the last quarter of the clip is far below the first quarter's.

A still is judged on the same cells against the film's own median (give `reference_density`) or only recorded
(`advisory`) when there is none. A clear loss is a fail, a mild one needs_review, an unreadable file is needs_review:
never a pass without a look. Thresholds are first guesses (`thresholds_calibrated` is False until labelled evidence
exists); the verdict is meant to send a person to the enlarged crop sheet, which the gate writes next to the clip
(`<key>.edges.png`: the reference frame and the weakest frame, the lost cell boxed in red).

`gate_clip(path)` writes `<key>.edges.json` and the sheet; sources are never modified.
"""
import json
from pathlib import Path

import numpy as np

from .record import sha256_file

GRID = 3
GRAD_T = 40.0          # gradient magnitude (0-255 scale, after a light blur) that counts as an outline pixel
FLOOR = 0.015          # a cell below this median density has no outline to lose
LOSS_REVIEW, LOSS_REVIEW_RUN = 0.55, 3
LOSS_FAIL, LOSS_FAIL_RUN = 0.35, 4
FLICKER_RATIO, FLICKER_CELLS, FLICKER_EVENTS = 2.5, 2, 3
CUT_CELLS = 7          # this many cells leaping together is a cut, not flicker
SMEAR, SMEAR_RUN = 0.6, 3
FADE = 0.6
THRESHOLDS = {"grad": GRAD_T, "floor": FLOOR, "loss_review": LOSS_REVIEW, "loss_review_run": LOSS_REVIEW_RUN,
              "loss_fail": LOSS_FAIL, "loss_fail_run": LOSS_FAIL_RUN, "flicker_ratio": FLICKER_RATIO,
              "smear": SMEAR, "smear_run": SMEAR_RUN, "fade": FADE}


def available() -> bool:
    try:
        import cv2  # noqa: F401
        return True
    except ImportError:
        return False


def measure_frame(bgr) -> dict:
    """{cells: [GRID*GRID outline densities], sharp: Laplacian variance} of one BGR frame."""
    import cv2
    g = cv2.GaussianBlur(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt(gx * gx + gy * gy) / 4.0
    strong = mag > GRAD_T
    h, w = strong.shape
    cells = []
    for r in range(GRID):
        for c in range(GRID):
            blk = strong[r * h // GRID:(r + 1) * h // GRID, c * w // GRID:(c + 1) * w // GRID]
            cells.append(round(float(blk.mean()), 5))
    return {"cells": cells, "sharp": round(float(cv2.Laplacian(g, cv2.CV_32F).var()), 3)}


def _runs(flags):
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


def judge(samples: list, reference_density=None) -> dict:
    """Verdict from per-sample measurements [{cells, sharp}]. Pure: no files."""
    findings = []
    n = len(samples)
    if n == 0:
        return {"verdict": "needs_review", "pass": True, "needs_review": True, "findings": [
            {"kind": "unreadable", "detail": "no frames were measured"}], "samples": 0}
    cells = np.array([s["cells"] for s in samples], dtype=float)   # n x 9
    sharp = np.array([s["sharp"] for s in samples], dtype=float)
    if n == 1:   # a still: against the film's own density if one is given, else recorded only
        if reference_density is None:
            return {"verdict": "pass", "pass": True, "needs_review": False, "findings": [], "samples": 1,
                    "advisory": "no reference density: recorded only", "median_density": [round(x, 5) for x in cells[0]]}
        ref = np.asarray(reference_density, dtype=float)
        low = [i for i in range(len(ref)) if ref[i] >= FLOOR and cells[0][i] < LOSS_FAIL * ref[i]]
        mild = [i for i in range(len(ref)) if ref[i] >= FLOOR and cells[0][i] < LOSS_REVIEW * ref[i]]
        if low:
            findings.append({"kind": "outline_loss", "cells": low, "detail": "outline density far below the film's"})
        elif mild:
            findings.append({"kind": "outline_loss", "cells": mild, "detail": "outline density below the film's"})
        fail = bool(low)
        return {"verdict": "fail" if fail else ("needs_review" if findings else "pass"), "pass": not fail,
                "needs_review": bool(findings) and not fail, "findings": findings, "samples": 1}
    med = np.median(cells, axis=0)
    live = [i for i in range(cells.shape[1]) if med[i] >= FLOOR]
    fail = False
    for i in live:
        r = cells[:, i] / med[i]
        run_f = _runs(r < LOSS_FAIL)
        run_r = _runs(r < LOSS_REVIEW)
        if run_f >= LOSS_FAIL_RUN:
            fail = True
            findings.append({"kind": "outline_loss", "cell": i, "run": run_f, "severity": "fail",
                             "at_sample": int(np.argmin(r)), "ratio": round(float(r.min()), 3)})
        elif run_r >= LOSS_REVIEW_RUN:
            findings.append({"kind": "outline_loss", "cell": i, "run": run_r, "severity": "review",
                             "at_sample": int(np.argmin(r)), "ratio": round(float(r.min()), 3)})
    # flicker: cells leaping between consecutive samples, repeatedly; a cut moves almost every cell at once
    events = 0
    for k in range(1, n):
        a, b = cells[k - 1], cells[k]
        leap = [i for i in live if (b[i] > FLICKER_RATIO * max(a[i], FLOOR / 2)) or (a[i] > FLICKER_RATIO * max(b[i], FLOOR / 2))]
        if len(leap) >= CUT_CELLS:
            continue
        if len(leap) >= FLICKER_CELLS:
            events += 1
    if events >= FLICKER_EVENTS:
        findings.append({"kind": "flicker", "events": events, "severity": "review"})
    ms = float(np.median(sharp))
    if ms > 0 and _runs(sharp < SMEAR * ms) >= SMEAR_RUN:
        findings.append({"kind": "smear", "severity": "review", "detail": "sharpness fell below the clip's median for several samples"})
    q = max(n // 4, 1)
    first, last = float(cells[:q].mean()), float(cells[-q:].mean())
    if first > FLOOR and last < FADE * first:
        findings.append({"kind": "fade", "severity": "review", "first_quarter": round(first, 5), "last_quarter": round(last, 5)})
    review = bool(findings) and not fail
    return {"verdict": "fail" if fail else ("needs_review" if review else "pass"), "pass": not fail,
            "needs_review": review, "findings": findings, "samples": n,
            "median_density": [round(float(x), 5) for x in med]}


def _frames(path, step):
    import cv2
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return [], 24.0
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    out, i = [], 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if i % step == 0:
            out.append((i, fr))
        i += 1
    cap.release()
    return out, fps


def _sheet(frames, samples, res, out_png):
    import cv2
    if not frames:
        return None
    med = np.array(res.get("median_density") or [0] * 9)
    cells = np.array([s["cells"] for s in samples])
    ratio = cells / np.maximum(med, 1e-6)
    ratio[:, med < FLOOR] = 9.0
    k = int(np.unravel_index(np.argmin(ratio), ratio.shape)[0])
    tiles = []
    for idx, label in ((0, "reference"), (k, "weakest")):
        fr = frames[idx][1].copy()
        h, w = fr.shape[:2]
        if idx == k:
            ci = int(np.argmin(ratio[k]))
            r, c = divmod(ci, GRID)
            cv2.rectangle(fr, (c * w // GRID, r * h // GRID), ((c + 1) * w // GRID - 1, (r + 1) * h // GRID - 1), (0, 0, 255), 4)
        cv2.putText(fr, f"{label} frame {frames[idx][0]}", (12, 32), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
        tiles.append(fr)
    sheet = np.hstack(tiles)
    cv2.imwrite(str(out_png), sheet)
    return str(out_png)


def check_clip(path, step: int = 2, key=None, out_dir=None) -> dict:
    """Judge one clip. Returns the verdict dict (see `judge`) plus sha256, thresholds, calibration state and the sheet."""
    path = Path(path)
    key = key or path.stem
    if not available():
        return {"key": key, "verdict": "needs_review", "pass": True, "needs_review": True, "findings": [
            {"kind": "unreadable", "detail": "OpenCV is not installed"}], "thresholds_calibrated": False}
    frames, fps = _frames(path, max(int(step), 1))
    samples = [measure_frame(f) for _, f in frames]
    res = judge(samples)
    res.update({"key": key, "sha256": sha256_file(path), "fps": fps, "step": step, "thresholds": THRESHOLDS,
                "thresholds_calibrated": False})
    if res["verdict"] != "pass" and frames and len(frames) > 1:
        od = Path(out_dir) if out_dir else path.parent
        res["sheet"] = _sheet(frames, samples, res, od / f"{key}.edges.png")
    return res


def check_image(path, reference_density=None, key=None) -> dict:
    import cv2
    path = Path(path)
    key = key or path.stem
    img = cv2.imread(str(path)) if available() else None
    if img is None:
        return {"key": key, "verdict": "needs_review", "pass": True, "needs_review": True, "findings": [
            {"kind": "unreadable", "detail": "the image could not be read"}], "thresholds_calibrated": False}
    res = judge([measure_frame(img)], reference_density)
    res.update({"key": key, "sha256": sha256_file(path), "thresholds": THRESHOLDS, "thresholds_calibrated": False})
    return res


def gate_clip(path, out_dir=None, step: int = 2, reuse: bool = True) -> dict:
    """check_clip plus `<key>.edges.json` beside the clip; reuses a record that names this file's sha256."""
    path = Path(path)
    out = (Path(out_dir) if out_dir else path.parent) / f"{path.stem}.edges.json"
    if reuse and out.is_file():
        try:
            old = json.loads(out.read_text(encoding="utf-8"))
            if old.get("sha256") == sha256_file(path) and old.get("step") == step:
                return old
        except (OSError, ValueError):
            pass
    res = check_clip(path, step, out_dir=out_dir)
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return res


def state(res) -> str:
    """pass / review / fail for shotscore."""
    if not isinstance(res, dict):
        return "review"
    if res.get("pass") is False:
        return "fail"
    return "review" if res.get("needs_review") else "pass"
