#!/usr/bin/env python3
"""Measure the repair assets: frame count, full decode, flicker, sharpness and the grade step at each new cut.

    python3 verify_assets.py --recipes ../repair-assets-20261222.json --neighbours neighbours.json --root <title root>
        --assets <folder of rendered clips> --out <folder>

flicker: the largest change of mean luma (8-bit levels) between consecutive frames of the clip.
sharpness: variance of the Laplacian of the luma of the middle frame (higher is crisper), comparable only between
pictures of the same drawing style.
grade step: Delta E (CIE76) between the mean L*a*b* of the two frames on either side of a cut. Neighbour frames are
rendered from the neighbour's still at the film's framing; a neighbour that is an animated clip is represented by
its start still and marked "proxy". Reads only; writes --out.
"""
import argparse
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np

from render_repairs import frame_at, sha256

W, H = 1920, 1080


def read_clip(path, picks):
    """One decode of the clip: the mean luma of every frame, and the frames named in picks at full size."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-pix_fmt", "bgr24", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    means, kept, i, size = [], {}, 0, W * H * 3
    while True:
        raw = p.stdout.read(size)
        if len(raw) < size:
            break
        f = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        means.append(float((f[::4, ::4].astype(np.float32) * np.array([0.114, 0.587, 0.299], np.float32)).sum(axis=2).mean()))
        if i in picks:
            kept[i] = f.copy()
        i += 1
    if p.wait():
        raise SystemExit(f"{path}: decode failed")
    return np.array(means), kept


def lab_mean(bgr):
    lab = cv2.cvtColor(bgr.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
    return [float(lab[..., k].mean()) for k in range(3)]


def de(a, b):
    return float(np.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))))


def sharp(bgr):
    return float(cv2.Laplacian(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())


def main():
    ap = argparse.ArgumentParser()
    for k in ("recipes", "neighbours", "root", "assets", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recipes = {r["id"]: r for r in json.loads(Path(a.recipes).read_text(encoding="utf-8"))["assets"]}
    neigh = json.loads(Path(a.neighbours).read_text(encoding="utf-8"))
    frames = {}

    def neighbour_frame(spec):
        img = cv2.imread(str(Path(a.root) / spec["source"]))
        return frame_at(img, spec["box"])

    report = []
    for rid, r in recipes.items():
        p = Path(a.assets) / f"{rid}.mp4"
        if not p.is_file():
            continue
        head, slot = r.get("head", 12), r["j_out"] - r["j_in"] + 1
        means, kept = read_clip(p, {head, head + slot // 2, head + slot - 1})
        n = len(means)
        first, mid, last = kept[head], kept[head + slot // 2], kept[head + slot - 1]
        frames[rid] = {"first": first, "mid": mid, "last": last}
        cv2.imwrite(str(out / f"{rid}.strip.jpg"), cv2.resize(np.hstack([first, mid, last]), (1920, 360),
                                                               interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
        report.append({"id": rid, "sha256": sha256(p), "bytes": p.stat().st_size, "frames_decoded": int(n),
                       "frames_expected": head + slot + r.get("tail", 12),
                       "flicker_max_luma_step": round(float(np.abs(np.diff(means)).max()), 3),
                       "sharpness_mid": round(sharp(mid), 1), "lab_first": [round(v, 2) for v in lab_mean(first)],
                       "lab_last": [round(v, 2) for v in lab_mean(last)]})
    cuts = []
    for c in neigh["cuts"]:
        def side(s, which):
            if "asset" in s:
                return frames[s["asset"]][which] if s["asset"] in frames else None
            return neighbour_frame(s)
        A, B = side(c["a"], "last"), side(c["b"], "first")
        if A is None or B is None:
            continue
        row = {"cut": c["name"], "a": c["a"].get("asset") or c["a"]["label"], "b": c["b"].get("asset") or c["b"]["label"],
               "delta_e": round(de(lab_mean(A), lab_mean(B)), 2), "delta_L": round(lab_mean(B)[0] - lab_mean(A)[0], 2),
               "sharpness_a": round(sharp(A), 1), "sharpness_b": round(sharp(B), 1),
               "proxy": bool(c["a"].get("proxy") or c["b"].get("proxy")), "kind": c.get("kind", "new")}
        cuts.append(row)
        cv2.imwrite(str(out / ("cut-" + c["name"] + ".jpg")), cv2.resize(np.hstack([A, B]), (1920, 540),
                                                                           interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
    (out / "verify.json").write_text(json.dumps({"assets": report, "cuts": cuts}, indent=1) + "\n", encoding="utf-8")
    for r in report:
        print(json.dumps(r))
    for c in cuts:
        print(json.dumps(c))


if __name__ == "__main__":
    main()
