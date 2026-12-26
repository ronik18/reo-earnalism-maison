#!/usr/bin/env python3
"""Thakurda scene 23, Kusum, batch g3 (23 December 2026): the source binds. The narration finds her lying face
down, sobbing, before she rises, so she has been crying from her first frame. Deterministic; no generation.

    python3 make.py stills     # paints stills/
    python3 make.py clips      # renders clips/ and writes results.json
    python3 make.py checks     # decodes every clip and writes checks.json

Builds on ../repair-assets-20261223g2/make.py (and through it on batch g's). New here:
  - shot 6 is built from the shot 5 candidate 428f3de2: the head, face and neck are taken out, the wall behind is
    carried across, and the crown of her head is drawn low on the mat behind her own gripping hand, the plait kept
    where it lay; her shoulders and head heave in three sobs and then go still;
  - shot 7's face is painted again: brows down and together, mouth closed in a line, lids red, water at the lower
    lids and two tracks on each cheek from the first frame, one fresh bead running;
  - shot 8 (the face of cd61f22a) is on its own timetable: brows in anger throughout, water standing in both lids
    and one tear already out at its first frame; the pools fill and the tear creeps, and from frame 32752 the
    picture is batch g2's own, so that its last slot frame is S9-v3's first (K-01). S9-v3 is not made again;
  - water is drawn by a new painter (tears): tapered, broken, see-through, the pool inside the lid (K-02);
  - shot 10's 64 added rows are made again, the jaw as one stroke (K-03); shot 13 is painted again from its
    source still (K-06); K1 breathes, dips her head and blinks (K-04); K2a is a new picture, from behind her
    toward the man in the doorway (K-05).
Batch g2's files and clips are not touched.
Needs numpy, opencv-python-headless and ffmpeg. Run from this folder; writes only here.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("make_g2", HERE.parent / "repair-assets-20261223g2" / "make.py")
g2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g2)
g = g2.g
T, W, H, FPS = g.T, g.W, g.H, g.FPS
frame_at, check_box, ease, sha256, smooth, load = g.frame_at, g.check_box, g.ease, g.sha256, g.smooth, g.load
lin, bez, water, SS = g2.lin, g2.bez, g2.water, g2.SS
HEAD = TAIL = 12
S5_REL, S5_SHA = ("stills/stills-ed96d9b7-c4of4/f01s023-5--c1.png",
                  "428f3de228cf05a495651efe90bad85acc1279efc5bfd988873519b975a41b45")
GAIN = np.array(g2.S7_GAIN, np.float32)          # B, G, R: the night level of S8, as batch g2's S7

def save(name, a):
    (HERE / "stills").mkdir(exist_ok=True)
    cv2.imwrite(str(HERE / "stills" / f"{name}.png"), np.clip(np.asarray(a, np.float32) + 0.5, 0, 255).astype(np.uint8))


def luma(f):
    return 0.114 * f[..., 0] + 0.587 * f[..., 1] + 0.299 * f[..., 2]


def soft(mask, s):
    return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), s)


def stroke(shape, pts, width):
    """An antialiased tapered stroke along a three-point curve; width is (start, middle, end)."""
    h, w = shape[:2]
    m = np.zeros((h * SS, w * SS), np.uint8)
    q = bez(pts, 40)
    d = np.gradient(q, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], axis=1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
    wd = np.interp(np.linspace(0, 1, len(q)), [0, 0.5, 1.0], width)
    ring = np.concatenate([q + nrm * wd[:, None] / 2, (q - nrm * wd[:, None] / 2)[::-1]])
    cv2.fillPoly(m, [np.round(ring * SS).astype(np.int32)], 255, cv2.LINE_AA)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255


# ------------------------------------------------------------------------------------ water drawn by hand
def path(pts, n=240):
    """A smooth curve through the points (Catmull-Rom), n samples, with the distance run along it (0 to 1)."""
    p = np.array(pts, np.float32)
    p = np.concatenate([p[:1] * 2 - p[1:2], p, p[-1:] * 2 - p[-2:-1]])
    out = []
    per = max(2, n // (len(p) - 3))
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, per, endpoint=False)[:, None]
        out.append(0.5 * ((2 * p[i]) + (-p[i - 1] + p[i + 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2
                          + (-p[i - 1] + 3 * p[i] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    q = np.concatenate(out + [p[-2:-1]])
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    return q, d / d[-1]


def tears(img, shapes, roi, tone=1.0, seed=7):
    """Water in the manner of cd61f22a, drawn by hand: every tear is widest where it leaves the lid, thins, breaks
    and ends in a drop; the skin shows through it; the middle is lighter than its edges; one thin light runs down it.
    shapes: ("tear", points, width at the lid, width of the thread, drop radius, part 0..1, strength)
          | ("pool", points along the lower lid, depth, strength)      water standing inside the lid
          | ("drop", (x, y), radius, strength)                          a drop on its own
    roi is (x0, y0, x1, y1); tone scales the light of the water to the grade of the picture."""
    x0, y0, x1, y1 = roi
    h, w = y1 - y0, x1 - x0
    rng = np.random.RandomState(seed)
    body = np.zeros((h * SS, w * SS), np.float32)        # how much water lies here, 0 to 1
    glint = np.zeros((h * SS, w * SS), np.float32)
    thread = np.zeros((h * SS, w * SS), np.float32)

    def P(pt):
        return (int(round((pt[0] - x0) * SS)), int(round((pt[1] - y0) * SS)))

    def blob(layer, c, rx, ry, v):
        (px, py), ax, ay = P(c), max(1, int(round(rx * SS))), max(1, int(round(ry * SS)))
        xa, ya = max(px - ax - 3, 0), max(py - ay - 3, 0)
        xb, yb = min(px + ax + 4, w * SS), min(py + ay + 4, h * SS)
        if xb <= xa or yb <= ya:
            return
        t = np.zeros((yb - ya, xb - xa), np.uint8)
        cv2.ellipse(t, (px - xa, py - ya), (ax, ay), 0, 0, 360, 255, -1, cv2.LINE_AA)
        sub = layer[ya:yb, xa:xb]
        np.maximum(sub, t.astype(np.float32) / 255 * v, out=sub)

    def drop(c, r, k):
        blob(body, c, r * 0.8, r * 1.12, k)
        blob(body, (c[0], c[1] - r * 0.95), r * 0.46, r * 0.75, k * 0.9)       # the neck of the drop
        blob(glint, (c[0] - r * 0.26, c[1] - r * 0.3), r * 0.26, r * 0.36, k)

    for sh in shapes:
        if sh[0] == "tear":
            _, pts, w_lid, w_thr, r, part, k = sh
            if part <= 0:
                continue
            q, d = path(pts)
            ph = rng.uniform(0, 6.28, 3)
            n = max(2, int(np.searchsorted(d, min(1.0, part))))
            for i in range(n):
                u = d[i] / max(part, 1e-6)                                     # 0 at the lid, 1 at the drop
                wd = w_thr + (w_lid - w_thr) * np.exp(-u / 0.16)               # wide at the lid, then a thread
                wd *= 1 + 0.16 * np.sin(d[i] * 31 + ph[0]) + 0.10 * np.sin(d[i] * 73 + ph[1])
                wd *= np.clip((1.02 - u) / 0.10, 0.45, 1)                      # it pinches before the drop
                gap = 1 - 0.62 * np.exp(-((d[i] - (0.5 + 0.08 * np.sin(ph[2]))) / 0.035) ** 2) * (part > 0.75)   # and breaks once
                blob(body, q[i], wd / 2, wd / 2, k * (0.62 + 0.38 * np.exp(-u / 0.3)) * gap)
                if 0.04 < u < 0.9 and np.sin(d[i] * 44 + ph[1]) > -0.25:
                    blob(thread, (q[i][0] - wd * 0.16, q[i][1]), max(0.32, wd * 0.14), max(0.32, wd * 0.14), k * gap)
            drop(q[n - 1], r * min(1.0, 0.5 + 0.7 * part), k)
        elif sh[0] == "pool":
            _, pts, depth, k = sh
            q, d = path(pts, 120)
            for i in range(len(q)):
                dd = depth * np.sin(np.pi * d[i]) ** 0.7                       # deepest in the middle of the lid
                blob(body, (q[i][0], q[i][1] - dd / 2), max(0.6, dd * 0.6), max(0.5, dd / 2), k * 0.8)
                if 0.12 < d[i] < 0.88:
                    blob(thread, (q[i][0], q[i][1] - dd), 0.5, 0.42, k * (0.6 + 0.4 * np.sin(d[i] * 19) ** 2))
        else:
            drop(sh[1], sh[2], sh[3])
    a = cv2.resize(body, (w, h), interpolation=cv2.INTER_AREA)
    gl = cv2.resize(glint, (w, h), interpolation=cv2.INTER_AREA)[..., None]
    th = cv2.resize(thread, (w, h), interpolation=cv2.INTER_AREA)[..., None]

    def shift(v, dx, dy):
        return cv2.warpAffine(v, np.float32([[1, 0, dx], [0, 1, dy]]), (w, h))

    inner = cv2.GaussianBlur(a, (0, 0), 1.0)
    edge = np.clip(a - inner, 0, 1)[..., None]                                 # the rim of the water
    lo = np.clip(a - shift(a, -1.1, -1.1), 0, 1)[..., None]                    # its lower right side
    al = a[..., None]
    reg = img[y0:y1, x0:x1]
    wet = reg * 0.80 + np.array([172, 158, 136], np.float32) * tone * 0.42    # the skin seen through water
    out = reg * (1 - 0.72 * al) + wet * 0.72 * al
    out = out * (1 - 0.30 * lo) + reg * 0.52 * 0.30 * lo
    out = out + edge * np.array([26, 22, 16], np.float32) * tone
    out = out * (1 - 0.62 * th) + np.array([232, 224, 210], np.float32) * tone * 0.62 * th
    out = out * (1 - 0.9 * gl) + 246.0 * tone * 0.9 * gl
    img[y0:y1, x0:x1] = out
    return img


# ----------------------------------------------------------------------------- shot 6: face down on the plank bed
DOME = (940.0, 318.0, 172.0, 136.0)              # centre and radii of the crown of her head, still pixels
PLAIT_L = [(200, 905), (240, 910), (280, 917), (320, 910), (360, 905), (400, 905)]     # row, left edge
PLAIT_R = [(200, 977), (240, 980), (280, 985), (320, 982), (360, 977), (400, 966)]     # row, right edge
SOB = 22                                         # frames from one sob to the next


def s6_layers():
    """Three layers: the room behind her (wall), what heaves (the crown of her head, the upper plait, the shoulder:
    picture, cover and how much of the heave each pixel takes) and what lies still in front (hand, mat, lower plait)."""
    P = load(S5_REL, S5_SHA).astype(np.float32)
    h, w = P.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    lum = luma(P)
    pl = np.interp(yy, [r for r, _ in PLAIT_L], [x for _, x in PLAIT_L])
    pr = np.interp(yy, [r for r, _ in PLAIT_R], [x for _, x in PLAIT_R])
    cx, cy, rx, ry = DOME
    dome = np.zeros((h * SS, w * SS), np.uint8)
    cv2.ellipse(dome, (int(cx * SS), int(cy * SS)), (int(rx * SS), int(ry * SS)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    dome = cv2.resize(dome, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    # the grey cloth on her shoulder becomes the faded blue of the sari, as in batch g2's shot 7
    lab = cv2.cvtColor((P / 255).astype(np.float32), cv2.COLOR_BGR2Lab)
    grey = (xx > 985) & (yy > 386) & (yy < 500) & (np.abs(lab[..., 1]) < 9) & (np.abs(lab[..., 2]) < 12) & (lab[..., 0] > 18) & (lab[..., 0] < 60)
    grey = cv2.morphologyEx(grey.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    gm = soft(grey, 1.0)
    lab[..., 1] = lab[..., 1] * (1 - gm) + (-13.0) * gm
    lab[..., 2] = lab[..., 2] * (1 - gm) + (-9.0) * gm
    P = cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_Lab2BGR) * 255
    # what is rebuilt: her head, face, ear and neck, down to her hand and to the cloth on her shoulder
    rep = g.poly(P.shape, [(735, 20), (1135, 20), (1135, 392), (992, 392), (992, 328), (880, 322),
                           (840, 330), (800, 345), (775, 380), (735, 400)])
    rep |= (xx >= pr - 2) & (xx < 993) & (yy >= 326) & (yy < 400)     # and her throat beside the plait
    wall = P.copy()
    for y in range(20, 401):                     # the wall and the headboard carried across, row by row
        l, r = wall[y, 722:730].mean(axis=0), wall[y, 1138:1146].mean(axis=0)
        t = ((np.arange(730, 1138) - 730) / 408.0)[:, None]
        wall[y, 730:1138] = l * (1 - t) + r * t
    sr = soft(rep, 1.0)[..., None]
    wall = sr * cv2.GaussianBlur(wall, (0, 0), 1.2) + (1 - sr) * P
    # the crown of her head, the hair lying back from her brow to the nape
    band = (yy >= 150) & (yy < 400) & (xx >= pl - 4) & (xx <= pr + 4)
    hair = np.median(P[band & (lum < 50) & (yy > 220)].reshape(-1, 3), axis=0) + 3.0        # the tone of her plait
    H = wall * (1 - dome) + hair * dome
    rng = np.random.RandomState(23)
    tt = np.linspace(0.04, np.pi * 0.86, 60)
    lines = np.zeros((h * SS, w * SS), np.float32)
    for ph in np.deg2rad(np.arange(-78, 79, 6.5)):
        ph = ph + rng.uniform(-0.03, 0.03)
        q = np.stack([cx + rx * 0.99 * np.sin(ph) * np.sin(tt), cy - ry * 0.99 * np.cos(tt)], axis=1)
        t = np.zeros(lines.shape, np.uint8)
        cv2.polylines(t, [np.round(q * SS).astype(np.int32)], False, 255, int(rng.uniform(1.0, 1.8) * SS), cv2.LINE_AA)
        np.maximum(lines, t.astype(np.float32) / 255 * rng.uniform(0.45, 1.0), out=lines)
    lines = cv2.GaussianBlur(cv2.resize(lines, (w, h), interpolation=cv2.INTER_AREA), (0, 0), 0.5)[..., None]
    H = H + lines * dome * 9.0 * np.array([1.0, 1.0, 1.05], np.float32)
    lat = np.exp(-((yy - (cy - ry * 0.52 + 0.00045 * (xx - cx) ** 2)) / 13.0) ** 2)[..., None]            # the sheen across it
    side = (0.55 + 0.45 * np.clip((cx - xx) / rx, -1, 1))[..., None]                                      # more on the window's side
    H = H + lat * side * dome * (0.6 + 0.8 * lines) * np.array([9, 12, 16], np.float32)
    rim = stroke(P.shape, [(cx - rx * 0.99, cy + 6), (cx - rx * 0.86, cy - ry * 0.62), (cx - rx * 0.46, cy - ry * 0.905)], (1, 4.5, 1))
    H = H + cv2.GaussianBlur(rim[..., 0], (0, 0), 1.5)[..., None] * dome * np.array([14, 40, 78], np.float32)     # the window's light
    low = np.clip((yy - (cy + ry * 0.15)) / (ry * 0.85), 0, 1)[..., None] * dome                          # it darkens towards the mat
    H = H * (1 - 0.35 * low)
    cloth = grey | ((yy >= 392) & (xx >= 992) & ~((lum > 60) & ((P[..., 2] - P[..., 0]) > 55)) & (dome[..., 0] > 0.5))
    cl = soft(cloth, 0.8)[..., None]
    H = H * (1 - cl) + P * cl                    # her shoulder in the sari
    slot = (yy >= 392) & (yy < 440) & (xx >= pr - 6) & (xx < 994)     # and on to the plait, where her throat was
    H = np.where(slot[..., None], np.repeat(H[:, 995:996], w, axis=1), H)
    plait = cv2.erode((band & (lum < 60) & (yy < 344)).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    plait &= (yy >= 177 + 26 * (1 - np.sqrt(np.clip(1 - ((xx - 941) / 42.0) ** 2, 0, 1))))               # it comes over the crown from the nape
    up = soft(plait, 0.7)[..., None]
    deep = np.percentile(P[band & (lum < 50) & (yy > 220)].reshape(-1, 3), 25, axis=0)
    Pp = np.where(((P[..., 2] - P[..., 0]) > 26)[..., None], deep, P)                                    # no rim of skin comes with it
    H = H * (1 - up) + Pp * up
    cover = np.clip(np.maximum(np.maximum(np.maximum(dome, cl), up), slot.astype(np.float32)[..., None]), 0, 1)
    take = np.where(band & (lum < 66), np.clip((336.0 - yy) / 90.0, 0, 1), 1.0).astype(np.float32)       # the plait gives along its length
    # what lies still in front: her hand and forearm, the mat, the plait where it lies on them
    low_plait = (yy >= 322) & band & (lum < np.where(xx > (pl + pr) / 2, 56, 78))
    still = (~rep & ~(band & ((yy < 328) | (xx > (pl + pr) / 2))) & ~cloth) | low_plait
    rim_r = (xx >= pr - 9) & (xx <= pr + 7) & (yy >= 322) & (yy < 400) & ((P[..., 2] - P[..., 0]) > 26) & (lum < 95)
    P = np.where(rim_r[..., None], deep, P)      # the line of her throat that ran beside the plait
    return {"P": P, "wall": wall, "H": H, "cover": cover[..., 0], "take": take, "front": soft(still, 0.7)[..., None]}


def sob(j, j0=32498):
    """How far her shoulders are lifted, 0 to 1: three sobs, each a quick catch and a slower fall with a hitch,
    then stillness when she hears him."""
    k = j - j0
    if k < 0 or k >= 3 * SOB + 6:
        return 0.0
    p = (k % SOB) / float(SOB)
    up = smooth(min(1.0, p / 0.22))
    down = max(0.0, 1 - max(0.0, p - 0.22) / 0.78) ** 1.6
    hitch = 0.22 * np.exp(-((p - 0.52) / 0.07) ** 2)
    v = up * down + hitch
    if k >= 3 * SOB:                             # the fourth is cut short
        v = v * (1 - smooth((k - 3 * SOB) / 6.0)) * 0.6
    return float(min(1.0, v))


def s6_state(L, j):
    h, w = L["P"].shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy, rx, ry = DOME
    wgt = np.exp(-(((xx - cx - 50) / 175.0) ** 2 + ((yy - cy) / 95.0) ** 2) / 2)      # most at her crown and shoulder
    dy = (3.4 * sob(j) * wgt * L["take"]).astype(np.float32)
    Hw = cv2.remap(L["H"], xx, yy + dy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    cw = cv2.remap(L["cover"], xx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[..., None]
    out = L["wall"] * (1 - cw) + Hw * cw
    return (out * (1 - L["front"]) + L["P"] * L["front"]) * GAIN


# ------------------------------------------------------------- the drawing of shot 10 (64e2de60): chin and tears
S10_H = 832
JAW = [(637.0, 720), (653.5, 740), (662.0, 750), (671.0, 760), (677.0, 766), (700, 789), (730, 806), (775, 817), (820, 815),
       (860, 800), (890, 784), (921.0, 766), (931.0, 760), (948.5, 750), (965.0, 740), (996.0, 720)]   # measured to 766, then drawn


def s10_base():
    """Batch g2's grade of 64e2de60 with 64 rows added under it, made again (K-03): the jaw is one stroke from row
    738 round the chin, the skin of the face is carried down column by column, and the edges of the neck go on at
    the slope they have in the picture (hair -0.12, the shadow under the jaw +0.65, her left side -1.0 px a row)."""
    keep = g2.s10_extend
    g2.s10_extend = lambda im: im
    try:
        im = g2.s10_base()
    finally:
        g2.s10_extend = keep
    h, w = im.shape[:2]
    out = cv2.copyMakeBorder(im, 0, S10_H - h, 0, 0, cv2.BORDER_REPLICATE)
    yy, xx = np.mgrid[0:S10_H, 0:w].astype(np.float32)
    q, _ = path(JAW, 600)
    # the old line out of rows 738 to 767: each side takes the tone beside it
    for y in range(738, h):
        for cx_ in (np.interp(y, [720, 740, 750, 760, 766], [637.0, 653.5, 662.0, 671.0, 677.0]),
                    np.interp(y, [720, 740, 750, 760, 766], [996.0, 965.0, 948.5, 931.0, 921.0])):
            c = int(round(cx_))
            out[y, c - 6:c] = out[y, c - 9]
            out[y, c:c + 7] = out[y, c + 10]
    lit = np.median(im[755:767, 595:625].reshape(-1, 3), axis=0)
    shade = np.median(im[755:767, 646:668].reshape(-1, 3), axis=0)
    right = np.median(im[762:767, 930:940].reshape(-1, 3), axis=0)
    d = yy - 766.0
    low = yy >= h
    face = np.zeros((S10_H, w), np.uint8)
    cv2.fillPoly(face, [np.round(q).astype(np.int32)], 255)
    b1, b2, b3 = 584 - 0.12 * d, 636 + 0.65 * d, 943 - 1.0 * d
    neck = shade + (right - shade) * np.clip((xx - 700) / 200.0, 0, 1)[..., None]
    fill = np.where((xx < b2)[..., None], lit, neck)
    fill = np.where((xx < b1)[..., None], out, fill)                 # hair: the last row carried down
    fill = np.where((xx > b3)[..., None], cv2.remap(out, np.clip(xx + np.maximum(d, 0), 0, w - 1), np.minimum(yy, 766.0), cv2.INTER_LINEAR), fill)   # her left side: row 766 carried down along its slope
    fill = np.where((face > 0)[..., None], out, fill)                # the face: each column of skin carried down
    fill = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 0.8)
    out = np.where(low[..., None], fill, out)
    ln = np.zeros((S10_H * SS, w * SS), np.uint8)
    cv2.polylines(ln, [np.round(q * SS).astype(np.int32)], False, 255, int(5.6 * SS), cv2.LINE_AA)
    ln = cv2.resize(ln, (w, S10_H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * np.clip((yy - 716) / 6.0, 0, 1)
    return out * (1 - ln[..., None]) + im[764, 677] * ln[..., None]


S10_POOL = [[(652, 375), (688, 385), (730, 390), (774, 393)], [(962, 459), (1000, 474), (1040, 477), (1076, 467), (1100, 450)]]
S10_TEARS = [([(706, 397), (701, 430), (693, 470), (690, 515), (697, 560), (707, 592)], 12.0, 5.0, 8.0),     # her right eye
             ([(1032, 484), (1029, 520), (1034, 560), (1043, 600), (1049, 640)], 11.0, 4.8, 7.6)]            # her left eye
S10_FALLS = [(0, 32846, 32896), (1, 32872, 32916), (1, 33000, 33044), (0, 33012, 33058)]      # a fresh drop down a track


def s10_state(base, j):
    shapes = [("pool", p, 5.0, 0.9 + 0.1 * np.sin(j / 7.0 + i)) for i, p in enumerate(S10_POOL)]
    shapes += [("tear", t[0], t[1], t[2], t[3], 1.0, 1.0) for t in S10_TEARS]
    for i, t0, t1 in S10_FALLS:
        if t0 < j < t1:
            u = lin(j, t0, t1)
            q, d = path(S10_TEARS[i][0])
            pt = q[int(np.searchsorted(d, min(0.97, 0.03 + 0.94 * u * u * (3 - 2 * u))))]
            shapes.append(("drop", tuple(pt), S10_TEARS[i][3] * 0.82, min(1.0, u / 0.15, (1 - u) / 0.12 + 0.4)))
    return tears(base.copy(), shapes, (600, 340, 1140, 680), tone=0.8, seed=10)


# ------------------------------------------------------------------- shot 8: already crying, and ending on S9-v3
S8_END = 32763                                   # S9-v3's first slot frame


class Face3(g2.Face):
    def s8(self, j):
        """Shot 8 from its first frame in anger and in tears. From 32763 it is batch g2's own state of that frame."""
        if j >= S8_END:
            return self.state(j)
        level = 12.0 + 3.0 * smooth(lin(j, 32650, 32716)) + 40.0 * smooth(lin(j, 32712, 32752))
        v = (S8_END - j) / 109.0                 # the one tear: g2's own, on a slowed clock that meets g2's at 32763
        jp = S8_END - 21.0 * (1 - np.exp(-5.16 * v)) / (1 - np.exp(-5.16))
        return self.wet(level, {"LI": smooth(lin(jp, *g2.TIMES["LI"]))})

    def wet(self, level, parts, anger=1.0):
        x0, y0, x1, y1 = g.FACE
        out = self.Dn.copy()
        Tl, lab = self.Tl[y0:y1, x0:x1], self.lab[y0:y1, x0:x1]
        yy = np.mgrid[y0:y1, x0:x1][0].astype(np.float32)
        below = self.below[y0:y1, x0:x1]
        show = np.clip(level - below + 0.5, 0, 1) * (lab == 1)
        add = Tl * show[..., None]
        if 2.0 < level < 15:                     # a meniscus where the water stands
            edge = np.clip(1 - np.abs(level - below - 0.3), 0, 1) * (lab == 1) * (np.abs(Tl).sum(axis=2) > 12)
            tgt = np.array([214, 205, 190], np.float32) - self.D[y0:y1, x0:x1]
            add = add * (1 - 0.6 * edge[..., None]) + tgt * (0.6 * edge[..., None])
        for name, p in parts.items():
            if p <= 0:
                continue
            tx0, tx1, ty0, ty1, hb = g.TRACKS[name]
            mine = (lab == self.ids[name])[..., None]
            tip = ty0 + hb + p * (ty1 - ty0 - hb)
            lay = Tl * mine * np.clip(tip - hb - yy + 0.5, 0, 1)[..., None]
            bead = Tl * mine * np.clip(yy - (ty1 - hb) + 0.5, 0, 1)[..., None]
            rows, c = self.cx[name]
            dx = float(np.interp(tip - hb / 2, rows, c) - np.interp(ty1 - hb / 2, rows, c))
            bead = cv2.warpAffine(bead, np.float32([[1, 0, dx], [0, 1, tip - ty1]]), (x1 - x0, y1 - y0),
                                  flags=cv2.INTER_LINEAR, borderValue=0) * min(1.0, p / 0.12)
            for l in (lay, bead):
                add = np.where(np.abs(l).sum(axis=2, keepdims=True) > np.abs(add).sum(axis=2, keepdims=True), l, add)
        out[y0:y1, x0:x1] += add
        return self.brows(out, anger)


# ------------------------------------------------------------------------- shot 7: risen in anger, already in tears
def fill_from(f, mask, like, sigma=5.0):
    """The masked pixels take the smoothed tone of the pixels of 'like' around them."""
    wgt = (like & ~(cv2.dilate(mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)).astype(np.float32)
    fld = cv2.GaussianBlur(f * wgt[..., None], (0, 0), sigma) / np.maximum(cv2.GaussianBlur(wgt, (0, 0), sigma), 1e-3)[..., None]
    a = np.maximum(cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 0.7), mask.astype(np.float32))[..., None]
    return f * (1 - a) + fld * a


S7_BROWS = [([(612.5, 230.5), (632.0, 228.5), (652.5, 241.0)], (2.5, 6.5, 8.0)),      # outer end to inner end
            ([(667.5, 225.5), (687.0, 208.5), (723.0, 210.0)], (8.0, 6.5, 3.2))]      # inner end to outer end
S7_POOLS = [[(630, 273), (640, 283), (652, 286.5), (663, 281)], [(700, 262), (708, 269), (721, 271), (736, 266)]]
S7_TEAR = ([(653.0, 288.0), (654.0, 294.5), (655.5, 302.5)], 4.0, 2.3, 3.0)


def paint_s7v3():
    f = g2.paint_s7v2(graded=False).astype(np.float32)
    h, w = f.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    lum = luma(f)
    skin = (f[..., 2] - f[..., 0] > 70) & (lum > 95) & (f[..., 2] > 150)
    # the pleading brows out, brows of anger in: low and drawn together at the inner ends
    old = g.poly(f.shape, [(610, 249), (614, 236), (624, 222), (635, 211), (643, 209), (646, 220), (641, 226), (629, 234), (619, 246), (613, 252)]) | \
          g.poly(f.shape, [(665, 204), (674, 199), (700, 200), (716, 204), (727, 212), (723, 217), (700, 212), (681, 216), (667, 218)])
    f = fill_from(f, cv2.dilate(old.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, skin & (lum > 110), 4.0)
    for pts, wd in S7_BROWS:
        m = stroke(f.shape, pts, wd)
        f = f * (1 - m) + np.array([9, 8, 10], np.float32) * m
    m = stroke(f.shape, [(659.5, 228.0), (660.3, 233.0), (659.8, 239.0)], (0.6, 1.3, 0.6))               # the knot between them
    f = f * (1 - 0.7 * m) + np.array([40, 50, 96], np.float32) * 0.7 * m
    # the parted lips become a mouth set hard: one firm line, its corners down, a thin lower lip
    lips = g.poly(f.shape, [(673, 320), (694, 318), (714, 328), (716, 340), (708, 351), (684, 352), (672, 340)])
    lip_u = np.median(f[lips & (yy < 333) & (f[..., 2] < 150) & (f[..., 2] > 80)].reshape(-1, 3), axis=0)
    lip_l = np.median(f[lips & (yy > 335) & (f[..., 2] > 120) & (f[..., 1] < 100)].reshape(-1, 3), axis=0)
    f = fill_from(f, lips, skin & ~lips, 6.0)
    line = [(679.5, 337.5), (694.0, 332.5), (711.5, 338.0)]
    up = stroke(f.shape, [(683.0, 334.0), (694.0, 329.6), (707.0, 334.5)], (0.8, 3.6, 0.8))
    lo = stroke(f.shape, [(684.5, 339.0), (695.0, 339.5), (706.0, 339.6)], (1.0, 5.2, 1.0))
    f = f * (1 - 0.9 * up) + (lip_u * 0.9 + 12) * 0.9 * up
    f = f * (1 - 0.85 * lo) + (lip_l * 0.82) * 0.85 * lo
    ln = stroke(f.shape, line, (1.0, 2.3, 1.2))
    f = f * (1 - ln) + np.array([18, 16, 34], np.float32) * ln
    sh = stroke(f.shape, [(688.0, 346.5), (696.0, 347.6), (704.0, 346.6)], (0.5, 1.4, 0.5))               # the chin pushed up under it
    f = f * (1 - 0.45 * sh) + np.array([52, 74, 138], np.float32) * 0.45 * sh
    # she has been crying: the lower lids red and standing with water, one tear out on her cheek
    for pts in S7_POOLS:
        q, _ = path([(x, y + 2.6) for x, y in pts], 60)
        red = np.zeros((h * SS, w * SS), np.uint8)
        cv2.polylines(red, [np.round(q * SS).astype(np.int32)], False, 255, int(2.6 * SS), cv2.LINE_AA)
        red = cv2.GaussianBlur(cv2.resize(red, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), 0.8)[..., None]
        f = f * (1 - 0.34 * red) + np.array([58, 58, 168], np.float32) * 0.34 * red
    shapes = [("pool", p, 2.4, 1.0) for p in S7_POOLS] + [("tear", S7_TEAR[0], S7_TEAR[1], S7_TEAR[2], S7_TEAR[3], 1.0, 1.0)]
    f = tears(f, shapes, (600, 240, 760, 320), tone=1.0, seed=3)
    fl = ((luma(g2.paint_s7v2(graded=False).astype(np.float32)) > 150) & (xx >= 424) & (xx <= 452) & (yy >= 358) & (yy <= 414)).astype(np.uint8)
    fl = cv2.GaussianBlur(cv2.dilate(fl, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 2.0)[..., None]   # the candle flame
    return np.clip(f * (GAIN * (1 - fl) + 0.9 * fl), 0, 255)


# ----------------------------------------------------------- shot 13 (0b38c166), painted again from its source still
S13_GAIN = np.array(g2.S13_GAIN, np.float32)
S13_POOLS = [[(656, 270), (688, 280), (726, 282), (756, 270)], [(466, 276), (490, 291), (518, 294), (540, 285)]]
S13_TEAR = ([(702, 287), (700, 325), (702, 370), (708, 415), (711, 460), (706, 505), (692, 545)], 7.5, 3.4, 5.2)
S13_LASH = [(676, 290), (712, 293), (742, 286), (486, 299), (512, 301)]


def s13_base():
    """K-06: nothing is painted out of the ear. The large bead, which hung wholly in front of her hair, becomes a
    small one (the rest of it takes the tone of the hair); lips muted; the portrait and the clock sink into the
    wall; the bindi of the sheet."""
    im = g2.load(g2.S13_REL, g2.S13_SHA)
    h, w = im.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    f = im.astype(np.float32)
    # the earring: the top bead dark, the large bead a third of its size
    big = np.hypot(xx - 945, yy - 388) < 34.5
    small = np.hypot(xx - 939.5, yy - 364.5) < 11.5
    hair_t = np.median(f[(np.hypot(xx - 945, yy - 388) < 52) & ~(np.hypot(xx - 945, yy - 388) < 37) & (yy > 372) & (luma(f) < 30)].reshape(-1, 3), axis=0)
    a = cv2.GaussianBlur((big & ~small).astype(np.float32), (0, 0), 0.8)[..., None]
    f = f * (1 - a) + hair_t * a                                     # the bead hung wholly in front of her hair
    bead = cv2.GaussianBlur(small.astype(np.float32), (0, 0), 0.7)[..., None]
    f = f * (1 - bead) + np.array([96, 104, 84], np.float32) * bead               # the dull blue-green of shot 10's drop
    ring = np.clip(cv2.GaussianBlur(small.astype(np.float32), (0, 0), 0.7) - cv2.GaussianBlur((np.hypot(xx - 939.5, yy - 364.5) < 9.3).astype(np.float32), (0, 0), 0.7), 0, 1)[..., None]
    f = f * (1 - 0.8 * ring) + np.array([20, 22, 20], np.float32) * 0.8 * ring
    f = g.disc(f, 936.5, 361.0, 2.2, (190, 200, 196))
    imf = im.astype(np.float32)
    top = cv2.GaussianBlur(((np.hypot(xx - 938, yy - 345) < 13) & (yy < 357) & (imf[..., 1] - imf[..., 0] > 5) & (imf[..., 2] - imf[..., 1] < 32) & (luma(imf) > 24)).astype(np.float32), (0, 0), 0.7)[..., None]
    f = f * (1 - top) + np.array([30, 34, 30], np.float32) * top
    # the lips: the red and the gloss taken down toward the sheet's muted tone
    lips = g.poly(f.shape, [(560, 462), (600, 452), (650, 462), (686, 488), (676, 512), (640, 532), (590, 528), (566, 500)])
    lab = cv2.cvtColor((np.clip(f, 0, 255) / 255).astype(np.float32), cv2.COLOR_BGR2Lab)
    red = cv2.GaussianBlur((lips & (lab[..., 1] > 31) & (lab[..., 0] < 52)).astype(np.float32), (0, 0), 0.8)
    lab[..., 1] = lab[..., 1] * (1 - 0.42 * red)
    lab[..., 2] = lab[..., 2] * (1 - 0.30 * red)
    lab[..., 0] = lab[..., 0] * (1 - 0.06 * red)
    f = cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_Lab2BGR) * 255
    gl = (lips & (luma(f) > 120) & (np.hypot(xx - 592, yy - 502) < 9)).astype(np.uint8)
    f = fill_from(f, cv2.dilate(gl, np.ones((3, 3), np.uint8)) > 0, lips & (luma(f) < 110) & (yy > 490), 4.0)
    # the framed portrait and the clock: dim and without detail
    for (x0, y0, x1, y1), k in (((240, 420, 384, 614), 0.5), ((1254, 196, 1344, 384), 0.45)):
        m = np.zeros((h, w), np.float32)
        m[y0:y1, x0:x1] = 1
        m = cv2.GaussianBlur(m, (0, 0), 9.0)[..., None]
        f = f * (1 - m) + cv2.GaussianBlur(f, (0, 0), 7.0) * k * m
    return g.disc(f, 540.0, 132.0, 9.0, (8, 9, 14))


def s13_state(base, j):
    part = 0.46 + 0.54 * smooth(lin(j, 33103, 33158))                # the one tear goes on to her jaw
    shapes = [("pool", p, 4.0 if i == 0 else 3.4, 1.0) for i, p in enumerate(S13_POOLS)]
    shapes += [("drop", c, 1.5, 0.8) for c in S13_LASH]
    shapes.append(("tear", S13_TEAR[0], S13_TEAR[1], S13_TEAR[2], S13_TEAR[3], part, 1.0))
    return tears(base.copy(), shapes, (440, 250, 800, 580), tone=1.0, seed=13) * S13_GAIN


# -------------------------------------------------------------------- K1: the same face, breathing and blinking
K1_IN = 32918
LIDS = [([(431.0, 224.0), (436.0, 214.0), (446.0, 208.0), (458.0, 207.0), (466.0, 212.0), (470.5, 222.5)],      # upper lid, open
         [(430.0, 225.0), (438.0, 228.6), (450.0, 230.6), (460.0, 229.8), (467.0, 228.0), (471.0, 226.5)]),     # the same lid, shut
        ([(512.0, 224.0), (516.0, 213.0), (524.0, 207.0), (535.0, 207.0), (543.0, 214.0), (546.5, 224.0)],
         [(511.0, 226.0), (518.0, 229.0), (529.0, 230.6), (538.0, 229.6), (543.0, 228.2), (547.0, 226.5)])]


def k1_shut(k):
    """How far her lids are shut at slot frame k: one blink as she draws breath for the second clause."""
    return float(np.interp(k, [41, 42, 43, 44, 45, 46, 47, 48], [0, 0.55, 1.0, 1.0, 0.7, 0.38, 0.12, 0]))


def k1_live(pic, j):
    """pic is the face's state at j with the doorway dimmed. She draws a breath (the figure rises a pixel and
    settles), dips her head on the first stress and brings it back, and blinks once; the candle beside her wavers.
    The face moves as one piece: the head turns about the neck, and only the neck between takes up the difference."""
    k = j - K1_IN
    h, w = pic.shape[:2]
    out = pic.copy()
    c = k1_shut(k)
    if c > 0.05:
        skin = np.median(pic[199:204, 440:462].reshape(-1, 3), axis=0) * 0.93
        for up, dn in LIDS:
            up, dn = np.array(up, np.float32), np.array(dn, np.float32)
            edge = up + (dn - up) * c
            qu, _ = path(up, 60)
            qe, _ = path(edge, 60)
            m = np.zeros((h * SS, w * SS), np.uint8)
            cv2.fillPoly(m, [np.round(np.concatenate([qu, qe[::-1]]) * SS).astype(np.int32)], 255, cv2.LINE_AA)
            ln = np.zeros((h * SS, w * SS), np.uint8)
            cv2.polylines(ln, [np.round(qe * SS).astype(np.int32)], False, 255, int(2.6 * SS), cv2.LINE_AA)
            m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
            ln = cv2.resize(ln, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
            out = out * (1 - m) + skin * m
            out = out * (1 - ln) + np.array([7, 6, 8], np.float32) * ln
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    breath = smooth(lin(k, -8, 9)) * (1 - 0.7 * smooth(lin(k, 12, 66))) + 0.3 * np.exp(-((k - 43.0) / 4.0) ** 2)
    dip = smooth(lin(k, 9, 17)) - smooth(lin(k, 21, 38))
    fig = np.clip(np.maximum(1 - (np.hypot((xx - 475) / 124.0, (yy - 215) / 136.0) - 1) / 0.16,
                             ((yy > 300) & (xx > 330 - (yy - 300) * 0.3) & (xx < 600 + (yy - 300) * 0.4)).astype(np.float32)), 0, 1)
    fig = cv2.GaussianBlur(fig, (0, 0), 6.0)
    head = cv2.GaussianBlur(np.clip(1 - (np.hypot((xx - 475) / 122.0, (yy - 205) / 128.0) - 1) / 0.12, 0, 1) * np.clip((318 - yy) / 26.0, 0, 1), (0, 0), 4.0)
    th = np.deg2rad(0.55) * dip
    px, py = 482.0, 326.0                                             # the turn is about the base of her neck
    rx = (xx - px) * np.cos(th) + (yy - py) * np.sin(th) + px
    ry = -(xx - px) * np.sin(th) + (yy - py) * np.cos(th) + py + 0.5 * dip
    mx = xx + head * (rx - xx)
    my = yy + head * (ry - yy) + fig * 1.15 * breath
    out = cv2.remap(out, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return out * candle(xx, yy, j, (316.0, 368.0), (70.0, 80.0), 0.07)


def candle(xx, yy, j, at, spread, depth):
    """A candle's light wavering: the gain of each pixel at frame j, 1 away from the flame."""
    n = 0.5 * np.sin(j * 0.83) + 0.3 * np.sin(j * 1.91 + 1.3) + 0.2 * np.sin(j * 3.37 + 0.4)
    return (1 + depth * n * np.exp(-(((xx - at[0]) / spread[0]) ** 2 + ((yy - at[1]) / spread[1]) ** 2)))[..., None]


# ------------------------------------------- K2a: from behind her, toward the man in the doorway (d3ba000d)
K2_REL, K2_SHA = "clip-sources/f01s023-10.png", "d3ba000de71e643b"


def k2_base():
    """The reviewed candidate of 12 December (plait, sleeved blouse, the plank bed, the candle, the narrator in the
    doorway), with the white stroke beside her temple painted out with the hair round it."""
    rel = K2_REL
    path_ = g.T / rel
    sha = sha256(path_)
    if not sha.startswith(K2_SHA):
        raise SystemExit(f"{rel}: sha256 {sha}")
    f = cv2.imread(str(path_)).astype(np.float32)
    mark = g.poly(f.shape, [(780, 226), (793, 226), (803, 274), (794, 276), (783, 246)]) & (luma(f) > 26)
    f = fill_from(f, cv2.dilate(mark.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0, luma(f) < 14, 5.0)
    return f


def k2_state(base, j):
    h, w = base.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return base * 0.93 * candle(xx, yy, j, (292.0, 420.0), (170.0, 150.0), 0.06)


# -------------------------------------------------------------------------------------------------------- clips
FULL = g.FULL
RECIPES = [
    {"id": "THK-F5-S6-kusum-v1", "kind": "s6", "j_in": 32510, "j_out": 32598, "ease": "both",
     "box0": [40.0, 34.5, 1344.0, 768.0], "box1": [140.0, 70.0, 1320.0, 733.75], "words": "আমাকে হঠাৎ ঘরে প্রবেশ করিয়া হাসিতে দেখিয়া সে"},
    {"id": "THK-F5-S7-kusum-v3", "kind": "s7", "j_in": 32599, "j_out": 32665, "ease": "both",
     "box0": FULL, "box1": [38.57, 19.52, 1305.43, 732.13], "words": "তৎক্ষণাৎ তক্তা ছাড়িয়া দাঁড়াইল—"},
    {"id": "THK-F5-S8-kusum-v3", "kind": "s8", "j_in": 32666, "j_out": 32762, "ease": "both", "crisp": 4,
     "box0": [0.0, 34.0, 812.0, 490.75], "box1": [20.0, 44.0, 800.0, 482.75], "words": "এবং অশ্রুরুদ্ধ কণ্ঠে রোষের গর্জ্জন আনিয়া"},
    {"id": "THK-F5-S10-kusum-eyes-v6", "kind": "s10", "j_in": 32828, "j_out": 32917, "ease": "both", "rows": S10_H,
     "box0": [0.0, 76.0, 1344.0, 832.0], "box1": [32.0, 100.0, 1312.0, 820.0], "words": "সুতীক্ষ্ণ বিদ্যুৎ বর্ষণ করিয়া কহিল—"},
    {"id": "THK-F5-K1-kusum-v5", "kind": "k1", "j_in": 32918, "j_out": 32994, "ease": "both", "crisp": 5,
     "box0": [97.0, 60.0, 783.0, 445.875], "box1": [109.0, 66.75, 771.0, 439.125], "words": "“আমার দাদামশায় তোমাদের কি করেছেন—"},
    {"id": "THK-F5-K2a-kusum-over-v5", "kind": "k2", "j_in": 32995, "j_out": 33057, "ease": "both", "crisp": 3,
     "box0": [200.0, 0.0, 1344.0, 643.5], "box1": [420.0, 50.0, 1340.0, 567.5], "words": "কেন তোমরা তাঁকে ঠকাতে এসেচ—"},
    {"id": "THK-F5-S13-kusum-v2", "kind": "s13", "j_in": 33103, "j_out": 33160, "ease": "both",
     "box0": [30.0, 11.01, 1334.86, 744.99], "box1": [0.0, 22.0, 1280.0, 742.0], "words": "অবশেষে আর কোন কথা জুটিল না—"},
]


def sources(kinds):
    src = {}
    if "s6" in kinds:
        src["s6"] = s6_layers()
    if "s7" in kinds:
        src["s7"] = paint_s7v3()
    if kinds & {"s8", "k1"}:
        src["face"] = Face3()
    if "s10" in kinds:
        src["s10"] = s10_base()
    if "k2" in kinds:
        src["k2"] = k2_base()
    if "s13" in kinds:
        src["s13"] = s13_base()
    return src


def picture(kind, src, j):
    if kind == "s6":
        return s6_state(src["s6"], j)
    if kind == "s7":
        return src["s7"]
    if kind == "s8":
        return src["face"].s8(j)
    if kind == "s10":
        return s10_state(src["s10"], j)
    if kind == "k1":
        return k1_live(src["face"].state(j, doorway=0.67), j)
    if kind == "k2":
        return k2_state(src["k2"], j)
    return s13_state(src["s13"], j)


def render(r, src):
    rows = r.get("rows", 768)
    b0, b1 = np.array(r["box0"], np.float64), np.array(r["box1"], np.float64)
    for b, nm in ((b0, "box0"), (b1, "box1")):
        check_box(b, (1344, rows), (0, rows - 1), f"{r['id']} {nm}")
    n_slot = r["j_out"] - r["j_in"] + 1
    n = HEAD + n_slot + TAIL
    out = HERE / "clips" / f"{r['id']}.mp4"
    out.parent.mkdir(exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), str(out)], stdin=subprocess.PIPE)
    raw = hashlib.sha256()
    s = W / float(min(b0[2] - b0[0], b1[2] - b1[0]))
    close = s > 1.75
    ox, oy = max(int(np.floor(min(b0[0], b1[0]))) - 6, 0), max(int(np.floor(min(b0[1], b1[1]))) - 6, 0)
    ex, ey = min(int(np.ceil(max(b0[2], b1[2]))) + 6, 1344), min(int(np.ceil(max(b0[3], b1[3]))) + 6, rows)
    try:
        for i in range(n):
            j = r["j_in"] - HEAD + i
            box = b0 + (b1 - b0) * ease(r["ease"], i / max(1, n - 1))
            pic = picture(r["kind"], src, j)
            if close:
                big = g2.enlarge(pic[oy:ey, ox:ex], s, r.get("crisp", 0))
                f = frame_at(np.clip(big + 0.5, 0, 255).astype(np.uint8), (box - np.array([ox, oy, ox, oy])) * s)
            else:
                f = frame_at(np.clip(pic + 0.5, 0, 255).astype(np.uint8), box)
            raw.update(f.tobytes())
            p.stdin.write(f.tobytes())
    finally:
        p.stdin.close()
        rc = p.wait()
    if rc:
        raise SystemExit(f"{r['id']}: ffmpeg exit {rc}")
    return {"id": r["id"], "file": out.name, "frames": n, "head": HEAD, "slot_frames": n_slot, "tail": TAIL,
            "j_in": r["j_in"], "j_out": r["j_out"], "bytes": out.stat().st_size, "sha256": sha256(out),
            "raw_frames_sha256": raw.hexdigest(), "enlargement": round(s, 3)}


def cmd_stills():
    src = sources({r["kind"] for r in RECIPES})
    save("f01s023-6-face-down", picture("s6", src, 32510))
    save("f01s023-7-anger-tears", src["s7"])
    save("f01s023-8-first-frame", picture("s8", src, 32666))
    save("f01s023-8-last-frame", picture("s8", src, 32762))
    save("f01s023-10-tears", picture("s10", src, 32880))
    save("f01s023-k1-blink", picture("k1", src, K1_IN + 43))
    save("f01s023-k2a-over-shoulder", picture("k2", src, 32995))
    save("f01s023-13-onmodel", picture("s13", src, 33160))
    for p in sorted((HERE / "stills").glob("*.png")):
        print(p.name, sha256(p))


def cmd_clips(only):
    todo = [r for r in RECIPES if not only or r["id"] in only]
    src = sources({r["kind"] for r in todo})
    res = []
    for r in todo:
        res.append(render(r, src))
        print(json.dumps(res[-1]), flush=True)
    rp = HERE / "results.json"
    if only and rp.exists():                   # a single clip made again takes its place in the list
        new = {r["id"]: r for r in res}
        old = json.loads(rp.read_text(encoding="utf-8"))
        res = [new.pop(r["id"], r) for r in old] + list(new.values())
    rp.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


def cmd_checks():
    res = []
    for r in json.loads((HERE / "results.json").read_text(encoding="utf-8")):
        means, prev, repeats = [], None, 0
        for f in g.decode(HERE / "clips" / r["file"]):
            means.append(g.luma(f))
            small = f[::8, ::8].astype(np.int16)
            if prev is not None and np.abs(small - prev).max() == 0:
                repeats += 1
            prev = small
        m = np.array(means)
        res.append({"id": r["id"], "decoded_frames": len(means), "repeated_frames": repeats,
                    "mean_luma_first_slot_frame": round(float(m[HEAD]), 2),
                    "mean_luma_last_slot_frame": round(float(m[-TAIL - 1]), 2),
                    "max_luma_step": round(float(np.abs(np.diff(m)).max()), 3)})
        print(json.dumps(res[-1]))
    (HERE / "checks.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "stills":
        cmd_stills()
    elif cmd == "clips":
        cmd_clips(sys.argv[2:])
    elif cmd == "checks":
        cmd_checks()
    else:
        raise SystemExit(__doc__)
