#!/usr/bin/env python3
"""Deterministic paint-outs for repair-assets-20261222d (C-08, B-05, B-09, B-10). Run from this folder."""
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
inner = np.zeros(fm.shape, np.uint8)    # face and ear: all figure, so no pinholes where shaded skin looks like wall
for pts in ([(540, 300), (620, 170), (900, 120), (1125, 330), (1160, 450), (1055, 655), (940, 768), (625, 768), (568, 650), (536, 500)],
            [(440, 290), (472, 245), (505, 300), (516, 440), (512, 476), (470, 470), (440, 390)]):
    cv2.fillPoly(inner, [np.array(pts, np.int32)], 255)
cv2.circle(inner, (484, 466), 20, 255, -1)    # the earring
skinlike = ((im[..., 2] > 170) & (im[..., 0] >= 85) & (im[..., 1] < 0.70 * im[..., 2])).astype(np.uint8) * 255
fm = np.maximum(np.minimum(fm, skinlike), inner)    # C-08: outside the face only skin keeps the skin grade, so no lit-wall rim
fm = cv2.GaussianBlur(fm, (0, 0), 0.9).astype(np.float32)[..., None] / 255
yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32)
glow = np.exp(-(((xx - 45) / 190) ** 2 + ((yy - 560) / 210) ** 2))[..., None]    # the candle already in the picture
room = im * (np.array([0.20, 0.17, 0.19], np.float32) + glow * np.array([0.10, 0.22, 0.33], np.float32))   # BGR
skin = im * np.array([0.56, 0.55, 0.54], np.float32)
light = 1 - 0.18 * np.clip((xx - 850) / 450, 0, 1)[..., None]                    # the doorway light falls off
out = skin * light * fm + room * (1 - fm)

S = 4


def tears(out, tracks, lids, scale=1.0, tint=1.0):
    """Shaded tear tracks: thin translucent water (skin shows through), a dark rim on the shadow side, a soft
    cast shadow, a lighter core toward the light and a rounded, brighter drop."""
    h, w = out.shape[:2]
    body, drop = np.zeros((h * S, w * S), np.uint8), np.zeros((h * S, w * S), np.uint8)
    spec = np.zeros_like(body)
    for p, w0, w1, r in tracks:
        p = np.array(p, np.float64)
        t = np.linspace(0, 1, 60)[:, None]
        q = (1 - t) ** 2 * p[0] + 2 * (1 - t) * t * p[1] + t ** 2 * p[2]
        for i in range(len(q) - 1):
            cv2.line(body, (q[i] * S).astype(int), (q[i + 1] * S).astype(int), int(90 + 165 * i / 59),
                     max(1, int(round((w0 + (w1 - w0) * i / 59) * S))), cv2.LINE_AA)
        c = (q[-1] * S).astype(int)
        cv2.ellipse(drop, c, (int(r * S), int(r * 1.4 * S)), 0, 0, 360, 255, -1, cv2.LINE_AA)
        cv2.circle(spec, c - int(r * 0.35 * S), max(1, int(r * 0.3 * S)), 255, -1, cv2.LINE_AA)
    for line in lids:
        cv2.polylines(body, [np.array(line) * S], False, 200, max(1, int(5 * scale * S)), cv2.LINE_AA)

    def small(m):
        return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255

    bm, dm = small(body), small(drop)
    a = np.maximum(bm, dm)
    k = max(1.0, 2.2 * scale)

    def shift(m, dx, dy):
        return cv2.warpAffine(m, np.float32([[1, 0, dx], [0, 1, dy]]), (w, h))[..., None]

    shadow = np.clip(shift(a[..., 0], k, k * 1.4) - a, 0, 1)
    out = out * (1 - 0.30 * shadow)
    out = out * (1 - 0.34 * bm) + np.array([196, 176, 158], np.float32) * tint * 0.34 * bm     # water over skin
    out = out * (1 - 0.30 * dm) + np.array([205, 188, 172], np.float32) * tint * 0.30 * dm
    rim = np.clip(a - shift(a[..., 0], -k, -k * 0.6), 0, 1)
    out = out * (1 - 0.38 * rim)
    core = np.clip(a - shift(a[..., 0], k, k * 0.6), 0, 1)
    out = out + (np.array([235, 222, 205], np.float32) * tint - out) * 0.62 * core
    sm = small(spec)
    return out * (1 - sm) + 245 * tint * sm


out = tears(out, [([(668, 385), (646, 442), (662, 510)], 4, 8, 8), ([(737, 395), (739, 428), (729, 458)], 4, 6, 6),
                  ([(1012, 483), (996, 536), (1006, 600)], 4, 8, 8), ([(1066, 481), (1081, 508), (1074, 542)], 4, 6, 6)],
            [[(645, 373), (668, 385), (712, 394), (755, 394)], [(980, 466), (1002, 479), (1045, 484), (1072, 476)]])

base = out
for name, y in (("f01s023-s10-v4", 205),):
    b = np.zeros((768 * S, 1344 * S), np.uint8)
    cv2.circle(b, (924 * S, y * S), 17 * S, 255, -1, cv2.LINE_AA)                # bindi between the brows
    b = cv2.resize(b, (1344, 768), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    out = base * (1 - b) + np.array([8, 9, 14], np.float32) * b
    cv2.imwrite(f"stills/{name}.png", np.clip(out + 0.5, 0, 255).astype(np.uint8))



def disc(img, x, y, r, colour=(8, 9, 14)):
    m = np.zeros((img.shape[0] * S, img.shape[1] * S), np.uint8)
    cv2.circle(m, (x * S, y * S), int(r * S), 255, -1, cv2.LINE_AA)
    m = cv2.resize(m, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    return img * (1 - m) + np.array(colour, np.float32) * m


def save(name, a):
    cv2.imwrite(f"stills/{name}.png", np.clip(a + 0.5, 0, 255).astype(np.uint8))


# B-05: K1/K2a's still graded down to S10's dim room, with the bindi and short tear tracks
im = load("stills/stills-ed96d9b7-c4of4/f01s023-8--c1.png", "6aedb86f").astype(np.float32)
im = disc(im * np.array([0.74, 0.73, 0.75], np.float32), 678, 147, 7.5)
im = tears(im, [([(592, 272), (585, 290), (590, 312)], 2, 4, 4), ([(752, 272), (759, 290), (754, 312)], 2, 4, 4)],
           [[(578, 264), (600, 273), (624, 270)], [(722, 270), (746, 273), (766, 263)]], scale=0.55, tint=0.85)
save("f01s023-8-graded", im)


def lift(rel, sha, rois, thresh, ksize, out_name, spots=()):
    """Paint out thin dark fittings (wires) inside the given wall regions, and small listed boxes."""
    im = load(rel, sha)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize)))
    m = np.zeros(g.shape, np.uint8)
    for poly in rois:
        cv2.fillPoly(m, [np.array(poly, np.int32)], 255)
    m[bh < thresh] = 0
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    for x0, y0, x1, y1 in spots:
        m[y0:y1, x0:x1] = 255
    save(out_name, cv2.inpaint(im, m, 5, cv2.INPAINT_TELEA).astype(np.float32))


# B-09: wires, wall lamp, meter box
lift("stills/stills-d1178c77/f01s001-15--c1.png", "fcf13722",
     [[(404, 0), (448, 0), (448, 185), (404, 185)], [(505, 0), (628, 0), (628, 250), (560, 262), (505, 90)],
      [(425, 180), (480, 190), (575, 245), (625, 318), (622, 345), (585, 345), (578, 285), (540, 262), (425, 232)],
      [(578, 225), (700, 228), (800, 215), (880, 185), (898, 196), (810, 238), (700, 262), (578, 264)],
      [(940, 165), (1064, 108), (1064, 132), (945, 184)]],
     9, 9, "f01s001-15-nowire")
lift("stills/stills-a5edeb91/f01s003-5--c2.png", "ea6cdf53",
     [[(783, 270), (948, 278), (948, 305), (783, 300)], [(1150, 45), (1188, 45), (1188, 290), (1150, 290)],
      [(1078, 425), (1344, 278), (1344, 318), (1078, 462)], [(786, 474), (1078, 474), (1078, 502), (786, 502)]],
     10, 11, "f01s003-5-nofittings", spots=[(1158, 283, 1217, 318), (1200, 310, 1216, 372), (1158, 606, 1184, 654)])

# B-10: the single drop on the forehead
d = load("stills/adopt-f01s028-stills-209f6874da/f01s028-8--c1.png", "1ed96d23")
m = np.zeros(d.shape[:2], np.uint8)
cv2.ellipse(m, (618, 81), (8, 11), 0, 0, 360, 255, -1)
save("f01s028-8-nodrop", cv2.inpaint(d, m, 4, cv2.INPAINT_TELEA).astype(np.float32))
