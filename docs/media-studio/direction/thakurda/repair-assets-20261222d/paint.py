#!/usr/bin/env python3
"""Deterministic paint-outs for repair-assets-20261222d (review c: C-01, C-03). Run from this folder."""
import hashlib
from pathlib import Path

import cv2
import numpy as np

T = Path(__file__).resolve().parents[5] / "production/audiovisual/thakurda"


def load(rel, sha):
    p = T / rel
    assert hashlib.sha256(p.read_bytes()).hexdigest().startswith(sha), rel
    return cv2.imread(str(p))


def mask(shape, pts, blur):
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 255, cv2.LINE_AA)
    return (cv2.GaussianBlur(m, (0, 0), blur) if blur else m).astype(np.float32)[..., None] / 255


# C-01: S10's still gets S9's bindi, tear tracks, dim room and darker skin
im = load("stills/adopt-f01s023-stills-bfc148277a/f01s023-9--c1.png", "64e2de60").astype(np.float32)
figure = [(548, 0), (1215, 0), (1268, 90), (1284, 260), (1260, 420), (1215, 535), (1184, 560), (1180, 470), (1150, 560),
          (1095, 615), (1070, 690), (1075, 768), (432, 768), (405, 700), (404, 470), (420, 330), (432, 230), (500, 80)]
poly = (mask(im.shape, figure, 0)[..., 0] > 0.5).astype(np.uint8)
k = np.ones((45, 45), np.uint8)
gc = np.full(poly.shape, cv2.GC_BGD, np.uint8)
gc[cv2.dilate(poly, k) > 0] = cv2.GC_PR_BGD
gc[poly > 0] = cv2.GC_PR_FGD
gc[cv2.erode(poly, k) > 0] = cv2.GC_FGD
cv2.setRNGSeed(0)
cv2.grabCut(im.astype(np.uint8), gc, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
fm = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8) * 255
wall = (im[..., 2] > 150) & (im[..., 1] > 100) & (im[..., 0] < 80)        # lit wall seen between the strands
fm[wall & (np.mgrid[0:768, 0:1344][1] < 600)] = 0
fm = cv2.GaussianBlur(fm, (0, 0), 0.9).astype(np.float32)[..., None] / 255
yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32)
glow = np.exp(-(((xx - 45) / 190) ** 2 + ((yy - 560) / 210) ** 2))[..., None]    # the candle already in the picture
room = im * (np.array([0.20, 0.17, 0.19], np.float32) + glow * np.array([0.10, 0.22, 0.33], np.float32))   # BGR
skin = im * np.array([0.56, 0.55, 0.54], np.float32)
light = 1 - 0.18 * np.clip((xx - 850) / 450, 0, 1)[..., None]                    # the doorway light falls off
out = skin * light * fm + room * (1 - fm)

S = 4
layer = np.zeros((768 * S, 1344 * S), np.uint8)


def track(pts, w0, w1, drop):
    p = np.array(pts, np.float64)
    t = np.linspace(0, 1, 60)[:, None]
    q = (1 - t) ** 2 * p[0] + 2 * (1 - t) * t * p[1] + t ** 2 * p[2]
    for i in range(len(q) - 1):
        cv2.line(layer, (q[i] * S).astype(int), (q[i + 1] * S).astype(int), 255,
                 int(round((w0 + (w1 - w0) * i / 59) * S)), cv2.LINE_AA)
    cv2.ellipse(layer, (q[-1] * S).astype(int), (int(drop * S), int(drop * 1.35 * S)), 0, 0, 360, 255, -1, cv2.LINE_AA)


track([(668, 381), (648, 440), (662, 512)], 6, 9, 9)          # her right eye, outer
track([(737, 393), (738, 430), (728, 462)], 7, 7, 7)          # her right eye, inner
track([(1012, 479), (998, 535), (1006, 604)], 6, 9, 9)        # her left eye, inner
track([(1066, 478), (1080, 508), (1073, 546)], 7, 7, 7)       # her left eye, outer
cv2.polylines(layer, [np.array([(640, 368), (668, 383), (712, 394), (760, 393)]) * S], False, 255, 6 * S, cv2.LINE_AA)
cv2.polylines(layer, [np.array([(975, 462), (1002, 478), (1045, 484), (1076, 474)]) * S], False, 255, 6 * S, cv2.LINE_AA)
a = cv2.resize(layer, (1344, 768), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
out = out * (1 - 0.72 * a) + np.array([200, 178, 150], np.float32) * 0.72 * a     # tear blue, dim as S9's
hl = np.zeros((768 * S, 1344 * S), np.uint8)
for x, y in ((659, 508), (727, 458), (1003, 600), (1071, 542)):
    cv2.circle(hl, ((x - 3) * S, (y - 3) * S), int(2.6 * S), 255, -1, cv2.LINE_AA)
h = cv2.resize(hl, (1344, 768), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
out = out * (1 - h) + 235 * h
base = out
for name, y in (("f01s023-s10-graded", 240), ("f01s023-s10-graded-v3", 205)):     # C-06: bindi clear of the brow tip
    b = np.zeros((768 * S, 1344 * S), np.uint8)
    cv2.circle(b, (924 * S, y * S), 17 * S, 255, -1, cv2.LINE_AA)                # bindi between the brows
    b = cv2.resize(b, (1344, 768), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    out = base * (1 - b) + np.array([8, 9, 14], np.float32) * b
    cv2.imwrite(f"stills/{name}.png", np.clip(out + 0.5, 0, 255).astype(np.uint8))

# C-03: the glazed door, its frame, handle and lock are covered with the room's own curtain, mirrored
im = load("stills/stills-ed96d9b7-c1of4/f01s008-6--c1.png", "3784b573")
x0, x1, yb = 392, 748, 462
patch = im.copy()
patch[:yb, x0:x1] = im[:yb, x0 - (x1 - x0):x0][:, ::-1]
door = mask(im.shape, [(x0 - 4, -20), (x1 + 4, -20), (x1 + 4, 438), (690, 447), (600, 456), (540, 468), (x0 - 4, 468)], 2.0)
lid = [(258, 415), (262, 378), (276, 343), (305, 318), (345, 302), (390, 297), (430, 300), (472, 314), (505, 338),
       (530, 370), (545, 405), (548, 440), (538, 468), (515, 488), (500, 497), (560, 488), (640, 490), (672, 505),
       (672, 640), (330, 660), (300, 500)]
keep = mask(im.shape, lid, 0.8)
w = door * (1 - keep)
cv2.imwrite("stills/f01s008-6-nodoor.png", np.clip(patch * w + im * (1 - w) + 0.5, 0, 255).astype(np.uint8))
