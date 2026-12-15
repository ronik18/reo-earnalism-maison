#!/usr/bin/env python3
"""Residual lettering scan for map/chart stills (film recipe 13.2).

    python3 scripts/lettering_scan.py --out DIR [--min-w 45] still1.png still2.png ...

Finds dark text-like clusters (black-hat + character grouping, saturated red/blue line colour
skipped), then writes DIR/sheetNN.png (two stills per sheet, 800 px wide, numbered boxes, a
100 px coordinate grid in full-image pixels) and DIR/boxes.json ({file: [[x, y, w, h], ...]}).
Look at every sheet; fine print, printed props and labels on route lines stay. Feed the labels
you want removed to `retouch ... --region x,y,w,h:text` (use :rect with a tight box for a
rotated or red word that :text leaves). Needs OpenCV and numpy; $0, no model.
"""
import argparse
import json
import os

import cv2
import numpy as np


def detect(path, max_region=0.028, max_total=0.058):
    img = cv2.imread(path)
    h, w = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (13, 13)))
    _, bw = cv2.threshold(bh, 20, 255, cv2.THRESH_BINARY)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bw, 8)
    chars = np.zeros_like(bw)
    for i in range(1, n):
        x, y, cw, ch, a = st[i]
        if 7 <= ch <= 36 and 2 <= cw <= 300 and a >= 30 and a / (cw * ch) > 0.2:
            m = lab[y:y + ch, x:x + cw] == i
            sat = hsv[y:y + ch, x:x + cw, 1][m].mean()
            hue = hsv[y:y + ch, x:x + cw, 0][m].mean()
            if sat > 150 and (85 < hue < 135 or hue < 8 or hue > 170):
                continue
            chars[y:y + ch, x:x + cw][m] = 255
    grp = cv2.dilate(chars, cv2.getStructuringElement(cv2.MORPH_RECT, (16, 6)))
    n2, _, st2, _ = cv2.connectedComponentsWithStats(grp, 8)
    boxes = []
    for i in range(1, n2):
        x, y, cw, ch, a = st2[i]
        sub = chars[y:y + ch, x:x + cw]
        if cv2.connectedComponentsWithStats(sub, 8)[0] - 1 >= 1 and 24 <= cw <= 340 and 10 <= ch <= 48 \
                and cw / ch >= 1.6 and (sub > 0).mean() > 0.05:
            ys, xs = np.nonzero(sub)
            x0, x1, y0, y1 = x + xs.min() - 9, x + xs.max() + 10, y + ys.min() - 6, y + ys.max() + 7
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
            boxes.append((int(x0), int(y0), int(x1 - x0), int(y1 - y0)))
    boxes.sort(key=lambda b: -b[2] * b[3])
    keep, tot = [], 0
    for b in boxes:
        a = b[2] * b[3]
        if a <= max_region * w * h and tot + a <= max_total * w * h:
            keep.append(b)
            tot += a
    return keep


def tile(path, boxes):
    im = cv2.imread(path)
    for i, (x, y, w, h) in enumerate(boxes):
        cv2.rectangle(im, (x, y), (x + w, y + h), (0, 0, 255), 2)
        cv2.putText(im, str(i), (x, max(14, y - 3)), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2, cv2.LINE_AA)
    H, W = im.shape[:2]
    for gx in range(0, W, 100):
        cv2.putText(im, str(gx), (gx + 2, H - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 140, 0), 2)
    for gy in range(100, H, 100):
        cv2.putText(im, str(gy), (2, gy), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 140, 0), 2)
    cv2.putText(im, os.path.basename(path), (W - 340, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 3)
    return cv2.resize(im, (800, round(800 * H / W)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("images", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-w", type=int, default=45, help="only number boxes at least this wide")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    found = {}
    for p in a.images:
        found[p] = [b for b in detect(p) if b[2] >= a.min_w and b[3] >= 12]
    for n in range(0, len(a.images), 2):
        cv2.imwrite(os.path.join(a.out, f"sheet{n // 2:02d}.png"),
                    np.vstack([tile(p, found[p]) for p in a.images[n:n + 2]]))
    with open(os.path.join(a.out, "boxes.json"), "w") as f:
        json.dump(found, f)
    print(f"{sum(len(v) for v in found.values())} boxes on {len(found)} stills -> {a.out}")


if __name__ == "__main__":
    main()
