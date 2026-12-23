#!/usr/bin/env python3
"""Thakurda scene 23, Kusum, batch g4 (23 December 2026): the retest of batch g3. Deterministic; no generation.

    python3 make.py stills     # paints stills/
    python3 make.py clips      # renders clips/ and writes results.json
    python3 make.py checks     # decodes every clip and writes checks.json

Builds on ../repair-assets-20261223g3/make.py (and through it on batches g2 and g). New here:
  - shots 5 and 6 are one continuous close shot of the shot 5 candidate 428f3de2, framed below her head: her hand
    gripping the mat, the plait lying over it and the cloth of her shoulder and back, which heaves with her sobs.
    No head is drawn (L-01). Both clips are functions of the cut-j frame number, so the cut between them is a
    frame of the same shot;
  - shot 10's tears take the blue and the breadth of cd61f22a's, four tracks as in S9 and K1 (L-04);
  - K2a's young man wears S9's cream (L-06);
  - shot 7 is framed on her head and shoulders, with narrowed eyes, a set mouth, a longer tear and a running drop (L-02).
Earlier batches' files and clips are not touched.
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
_spec = importlib.util.spec_from_file_location("make_g3", HERE.parent / "repair-assets-20261223g3" / "make.py")
m3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m3)
g2, g = m3.g2, m3.g
T, W, H, FPS = g.T, g.W, g.H, g.FPS
frame_at, check_box, ease, sha256, smooth, load = g.frame_at, g.check_box, g.ease, g.sha256, g.smooth, g.load
lin, SS = g2.lin, g2.SS
luma, soft, stroke, path, tears, candle = m3.luma, m3.soft, m3.stroke, m3.path, m3.tears, m3.candle
HEAD = TAIL = 12
GAIN = m3.GAIN


def save(name, a):
    (HERE / "stills").mkdir(exist_ok=True)
    cv2.imwrite(str(HERE / "stills" / f"{name}.png"), np.clip(np.asarray(a, np.float32) + 0.5, 0, 255).astype(np.uint8))


# ------------------------------------------------------- shots 5 and 6: her hand, the plait, her heaving back
S5_IN, S6_IN, S6_OUT = 32389, 32510, 32598
S56_DIM = 0.83                                   # under S7's grade again: the lit mat fills this framing
CREST = [(985, 292), (1030, 312), (1066, 338), (1110, 360), (1180, 382), (1260, 400), (1344, 414)]      # the line of her shoulder and back
FOLDS = [([(1010, 330), (1030, 376), (1016, 436)], (0.6, 2.4, 0.6)), ([(1058, 356), (1092, 404), (1150, 436)], (0.6, 2.8, 0.6)),
         ([(1140, 384), (1210, 420), (1300, 446)], (0.6, 2.4, 0.6))]
SOBS = [(4, 1.0, 18), (25, 0.85, 17), (40, 0.6, 12), (63, 1.0, 19), (86, 0.9, 17), (103, 0.7, 14), (128, 1.0, 18), (148, 0.8, 16)]


def sob(j):
    """How far her back is lifted at cut-j frame j, 0 to 1. Six sobs under shot 5's words and two into shot 6, each
    a quick catch and a slower fall with a hitch; then she hears him and holds her breath."""
    k = j - S5_IN
    v = 0.0
    for k0, a, n in SOBS:
        p = (k - k0) / float(n)
        if 0 <= p <= 1:
            up = smooth(min(1.0, p / 0.24))
            v += a * (up * max(0.0, 1 - max(0.0, p - 0.24) / 0.76) ** 1.5 + 0.2 * np.exp(-((p - 0.56) / 0.07) ** 2))
    held = 0.42 * smooth(lin(k, 166, 172)) * (1 - 0.45 * smooth(lin(k, 180, 215)))          # the breath she holds
    shake = 0.06 * (0.5 + 0.5 * np.sin(k / 3.3)) * (1 - 0.8 * smooth(lin(k, 166, 172)))     # the quick shallow breath between sobs
    return float(min(1.0, v + held + shake))


def s56_layers():
    """The room behind her, the cloth of her back (picture and cover), what lies still in front (hand, mat, plait)
    and the upper plait, which gives a little with her head. Still pixels of the 1344x768 picture."""
    P = load(m3.S5_REL, m3.S5_SHA).astype(np.float32)
    h, w = P.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    lum = luma(P)
    pl = np.interp(yy, [r for r, _ in m3.PLAIT_L], [x for _, x in m3.PLAIT_L])
    pr = np.interp(yy, [r for r, _ in m3.PLAIT_R], [x for _, x in m3.PLAIT_R])
    e = np.zeros(h, np.float32)                  # the plait's right edge as drawn, row by row
    for y in range(h):
        x = 945
        while x < 1000 and lum[y, x + 1] < 52:
            x += 1
        e[y] = x
    e = cv2.medianBlur(e[None].astype(np.float32), 5)[0]
    med = np.array([np.median(e[max(0, y - 9):y + 10]) for y in range(h)], np.float32)
    e = np.minimum(e, med + 1.5)                 # a line that runs off from it is not the plait
    pr = np.where((yy >= 316) & (yy < 446), e[yy] + 1, pr)
    lab = cv2.cvtColor((P / 255).astype(np.float32), cv2.COLOR_BGR2Lab)
    grey = (xx > 985) & (yy > 386) & (yy < 500) & (np.abs(lab[..., 1]) < 9) & (np.abs(lab[..., 2]) < 12) & (lab[..., 0] > 18) & (lab[..., 0] < 60)
    grey = cv2.morphologyEx(grey.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    gm = soft(cv2.dilate(grey.astype(np.uint8), np.ones((3, 3), np.uint8)), 1.0)
    lab[..., 1] = lab[..., 1] * (1 - gm) + (-13.0) * gm          # the grey cloth becomes the sari's faded blue
    lab[..., 2] = lab[..., 2] * (1 - gm) + (-9.0) * gm
    P = cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_Lab2BGR) * 255
    rep = g.poly(P.shape, [(735, 20), (1135, 20), (1135, 392), (992, 392), (992, 328), (880, 322),
                           (840, 330), (800, 345), (775, 380), (735, 400)])
    rep |= (xx >= pr) & (xx < 993) & (yy >= 316) & (yy < 400)
    wall = P.copy()
    for y in range(20, 401):                     # the wall carried across where her head was, row by row
        l, r = wall[y, 722:730].mean(axis=0), wall[y, 1138:1146].mean(axis=0)
        t = ((np.arange(730, 1138) - 730) / 408.0)[:, None]
        wall[y, 730:1138] = l * (1 - t) + r * t
    sr = soft(rep, 1.0)[..., None]
    wall = sr * cv2.GaussianBlur(wall, (0, 0), 1.2) + (1 - sr) * P
    # the cloth: the picture's own strip of it, carried up to the line of her shoulder and back
    cols = np.arange(w)
    top = np.full(w, 400.0)
    bot = np.full(w, 470.0)
    for x in range(1008, w):
        ys = np.where(grey[:, x])[0]
        if len(ys) > 8:
            top[x], bot[x] = ys.min(), ys.max()
    top[:1008], bot[:1008] = top[1008], bot[1008]
    top = cv2.GaussianBlur(top[None].astype(np.float32), (0, 0), 4.0, borderType=cv2.BORDER_REPLICATE)[0]
    bot = cv2.GaussianBlur(bot[None].astype(np.float32), (0, 0), 4.0, borderType=cv2.BORDER_REPLICATE)[0]
    xs = np.maximum(xx, 1008)
    ysrc = np.clip(yy, (top[xs] + 6).astype(np.int32), (bot[xs] - 3).astype(np.int32))
    CL = P[ysrc, xs]
    crest = np.interp(cols, [x for x, _ in CREST], [y for _, y in CREST])
    crest = cv2.GaussianBlur(crest[None].astype(np.float32), (0, 0), 10.0, borderType=cv2.BORDER_REPLICATE)[0]
    depth = yy - crest[xx]                       # how far below the crest
    shade = 1 - 0.20 * np.exp(-np.clip(depth, 0, None) / 26.0)                 # it turns from the light at the top
    CL = CL * shade[..., None]
    rim = np.exp(-((depth - 1.6) / 1.4) ** 2)[..., None] * np.clip((1260.0 - xx) / 200.0, 0.25, 1)[..., None]
    CL = CL + rim * np.array([6, 13, 22], np.float32)                           # the window's light along the edge
    for pts, wd in FOLDS:
        f = cv2.GaussianBlur(stroke(P.shape, pts, wd)[..., 0], (0, 0), 0.8)[..., None]
        CL = CL * (1 - 0.34 * f)
        f2 = cv2.GaussianBlur(stroke(P.shape, [(x - 3.0, y + 2.4) for x, y in pts], wd)[..., 0], (0, 0), 1.6)[..., None]
        CL = CL + f2 * np.array([7, 6, 4], np.float32)
    CA = np.clip(depth / 1.2 + 0.5, 0, 1) * np.clip((xx - (pr - 2)) / 1.5, 0, 1)
    warm = (lum > 60) & ((P[..., 2] - P[..., 0]) > 55)
    knuckle = 402 + 26 * np.clip((xx - 962) / 32.0, 0, 1) ** 1.6                # her hand ends in a round, not a step
    slot = (yy >= 392) & (yy < knuckle) & (xx >= pr) & (xx < 996)
    ln = cv2.GaussianBlur(((np.abs(yy - knuckle) < 1.3) & (xx >= pr) & (xx < 996)).astype(np.float32), (0, 0), 0.6)[..., None]
    P = P * (1 - 0.8 * ln) + np.array([14, 22, 52], np.float32) * 0.8 * ln
    dom = (cv2.dilate(grey.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~warm
    dom |= slot | ((xx >= 992) & (yy >= 280) & (yy < top[xx] + 4))
    band = (yy >= 150) & (yy < 400) & (xx >= pl - 4) & (xx <= pr + 4)
    deep = np.percentile(P[band & (lum < 50) & (yy > 220)].reshape(-1, 3), 25, axis=0)
    low_plait = (yy >= 322) & band & (lum < np.where(xx > (pl + pr) / 2, 56, 78))
    edge = (yy >= 300) & (yy < 446) & (xx > 940) & (xx < pr)                    # the plait out to its own edge
    still = (~rep & ~(band & ((yy < 328) | (xx > (pl + pr) / 2))) & ~dom) | low_plait | edge
    off = (xx >= pr) & (xx < 993) & (yy >= 316) & (yy < 400)                    # nothing of her throat stays beside it
    still &= ~off
    rim_r = (xx >= pr - 9) & (xx <= pr + 3) & (yy >= 316) & (yy < 400) & ((P[..., 2] - P[..., 0]) > 26) & (lum < 95)
    P = np.where(rim_r[..., None], deep, P)      # the line of her throat that ran beside the plait
    up = soft(cv2.erode((band & (lum < 60) & (yy >= 300) & ~off).astype(np.uint8), np.ones((3, 3), np.uint8)), 0.7)
    Pp = np.where(((P[..., 2] - P[..., 0]) > 26)[..., None], deep, P)
    gn = GAIN * S56_DIM
    return {"wall": wall * gn, "cloth": CL * gn, "cover": CA.astype(np.float32), "P": P * gn,
            "front": soft(still, 0.7), "plait": Pp * gn, "plait_cover": up}


def s56_at(L, j, k=1.0, x0=0.0, y0=0.0):
    """The picture at cut-j frame j. L may be the layers enlarged k times and cut at (x0, y0) of the still."""
    h, w = L["P"].shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    sx, sy = xx / k + x0, yy / k + y0            # where each pixel lies in the still
    v = sob(j)
    dyc = (8.0 * v * k * (0.72 + 0.28 * np.clip((sx - 985) / 160.0, 0, 1))).astype(np.float32)
    Cw = cv2.remap(L["cloth"], xx, yy + dyc, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    cw = cv2.remap(L["cover"], xx, yy + dyc, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[..., None]
    out = L["wall"] * (1 - cw) + Cw * cw
    f = L["front"][..., None]
    out = out * (1 - f) + L["P"] * f
    dyp = (3.0 * v * k * np.clip((400.0 - sy) / 70.0, 0, 1) ** 1.4).astype(np.float32)
    Pw = cv2.remap(L["plait"], xx, yy + dyp, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    pw = cv2.remap(L["plait_cover"], xx, yy + dyp, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[..., None]
    return out * (1 - pw) + Pw * pw


S56_A, S56_C = [576.0, 333.0, 1344.0, 765.0], [596.0, 344.25, 1344.0, 765.0]     # one slow push through both shots
S56_O = (556, 316)                               # the corner of the part of the still that is enlarged


def s56_box(j):
    t = (j - (S5_IN - HEAD)) / float(S6_OUT + TAIL - (S5_IN - HEAD))
    a, c = np.array(S56_A), np.array(S56_C)
    return a + (c - a) * ease("both", min(1.0, max(0.0, t)))


def s56_big(L):
    """The layers enlarged once, so that each frame is only a shift of the cloth and the plait."""
    k = W / (S56_C[2] - S56_C[0])
    ox, oy = S56_O
    big = {}
    for name in ("wall", "cloth", "P", "plait"):
        big[name] = g2.enlarge(L[name][oy:, ox:], k, 5)
    for name in ("cover", "front", "plait_cover"):
        big[name] = np.clip(cv2.resize(L[name][oy:, ox:], (big["P"].shape[1], big["P"].shape[0]), interpolation=cv2.INTER_CUBIC), 0, 1)
    return big, k


def write_clip(name, frames):
    """frames yields 1920x1080 uint8 pictures; returns the file's facts."""
    out = HERE / "clips" / f"{name}.mp4"
    out.parent.mkdir(exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-threads", "2",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), str(out)], stdin=subprocess.PIPE)
    raw = hashlib.sha256()
    n = 0
    try:
        for f in frames:
            raw.update(f.tobytes())
            p.stdin.write(f.tobytes())
            n += 1
    finally:
        p.stdin.close()
        rc = p.wait()
    if rc:
        raise SystemExit(f"{name}: ffmpeg exit {rc}")
    return {"id": name, "file": out.name, "frames": n, "head": HEAD, "tail": TAIL, "bytes": out.stat().st_size,
            "sha256": sha256(out), "raw_frames_sha256": raw.hexdigest()}


def u8(a):
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def s56_frames(big, k, j_in, j_out):
    ox, oy = S56_O
    for j in range(j_in - HEAD, j_out + TAIL + 1):
        pic = s56_at(big, j, k, ox, oy)
        yield frame_at(u8(pic), (s56_box(j) - np.array([ox, oy, ox, oy])) * k)


# ------------------------------------------------------------------ K2a: the young man's kurta in S9's cream
KURTA_BOX = (1052, 262, 1124, 486)               # x0, y0, x1, y1 round the garment in d3ba000d
S9_KURTA_BOX = (822, 272, 934, 470)              # the same garment in cd61f22a, for its colour


def k2_base():
    """Batch g3's picture with the olive kurta turned to the cream he wears in S9. Only the garment: the mask is
    the olive itself inside the box, so his skin, the door and the trousers keep their colour. Hue and chroma are
    S9's; the shading is the picture's own, lifted by the ratio of the two garments' lightness under one light."""
    f = m3.k2_base()
    ref = load("clip-sources/f01s023-10-r2.png", g.S9_SHA).astype(np.float32)
    x0, y0, x1, y1 = S9_KURTA_BOX
    rl = cv2.cvtColor((ref[y0:y1, x0:x1] / 255).astype(np.float32), cv2.COLOR_BGR2Lab)
    pale = (rl[..., 0] > 52) & (np.abs(rl[..., 1]) < 10) & (rl[..., 2] > 4) & (rl[..., 2] < 34)       # the cream itself, not skin or door
    ca, cb = float(np.median(rl[..., 1][pale])), float(np.median(rl[..., 2][pale]))
    x0, y0, x1, y1 = KURTA_BOX
    lab = cv2.cvtColor((f[y0:y1, x0:x1] / 255).astype(np.float32), cv2.COLOR_BGR2Lab)
    olive = (lab[..., 1] < 8.0) & (lab[..., 2] > 8) & (lab[..., 0] > 22) & (lab[..., 0] < 72)
    olive = cv2.morphologyEx(olive.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(olive)
    olive = np.isin(lbl, [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 120])              # the garment's pieces, not specks
    olive = cv2.morphologyEx(olive.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    m = soft(olive, 0.8)
    lab[..., 0] = lab[..., 0] * (1 - m) + np.clip(lab[..., 0] * 1.30 + 2.0, 0, 100) * m
    lab[..., 1] = lab[..., 1] * (1 - m) + ca * m
    lab[..., 2] = lab[..., 2] * (1 - m) + (cb * 0.85) * m
    f[y0:y1, x0:x1] = cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_Lab2BGR) * 255
    return f, {"cream_lab_a": round(ca, 2), "cream_lab_b": round(cb, 2), "garment_pixels": int(olive.sum())}


# ---------------------------------------------------------- water in cd61f22a's own blue, still drawn by hand
BLUE = np.array([190.0, 170.0, 136.0], np.float32)       # B, G, R: between the middle (166, 153, 127) and the light (198, 181, 158) of S9's and K1's tears, measured


def water4(img, shapes, roi, tone=1.0, seed=7, tint=BLUE, cover=0.86, scale=1.0):
    """Batch g3's painter with two changes (L-04): the body of the water takes the blue of the adopted drawing's
    tears instead of a grey veil, and the light on a tear is two or three uneven lengths, not a regular dash.
    shapes as in batch g3: ("tear", points, width at lid, width of thread, drop radius, part, strength),
    ("pool", points, depth, strength), ("drop", (x, y), radius, strength). scale: SS is divided by it for big pictures."""
    x0, y0, x1, y1 = roi
    h, w = y1 - y0, x1 - x0
    ss = max(1, int(round(SS / scale)))
    rng = np.random.RandomState(seed)
    body = np.zeros((h * ss, w * ss), np.float32)
    glint = np.zeros((h * ss, w * ss), np.float32)
    thread = np.zeros((h * ss, w * ss), np.float32)

    def blob(layer, c, rx, ry, v):
        px, py = int(round((c[0] - x0) * ss)), int(round((c[1] - y0) * ss))
        ax, ay = max(1, int(round(rx * ss))), max(1, int(round(ry * ss)))
        xa, ya = max(px - ax - 3, 0), max(py - ay - 3, 0)
        xb, yb = min(px + ax + 4, w * ss), min(py + ay + 4, h * ss)
        if xb <= xa or yb <= ya:
            return
        t = np.zeros((yb - ya, xb - xa), np.uint8)
        cv2.ellipse(t, (px - xa, py - ya), (ax, ay), 0, 0, 360, 255, -1, cv2.LINE_AA)
        sub = layer[ya:yb, xa:xb]
        np.maximum(sub, t.astype(np.float32) / 255 * v, out=sub)

    def drop(c, r, k):
        blob(body, c, r * 0.8, r * 1.12, k)
        blob(body, (c[0], c[1] - r * 0.95), r * 0.46, r * 0.75, k * 0.9)
        blob(glint, (c[0] - r * 0.26, c[1] - r * 0.3), r * 0.24, r * 0.34, k)

    for sh in shapes:
        if sh[0] == "tear":
            _, pts, w_lid, w_thr, r, part, k = sh
            if part <= 0:
                continue
            q, d = path(pts)
            ph = rng.uniform(0, 6.28, 3)
            a0, a1, a2 = rng.uniform(0.05, 0.09), rng.uniform(0.34, 0.42), rng.uniform(0.60, 0.68)
            lights = [(a0, a0 + rng.uniform(0.17, 0.24)), (a1, a1 + rng.uniform(0.07, 0.12)), (a2, a2 + rng.uniform(0.13, 0.2))]
            n = max(2, int(np.searchsorted(d, min(1.0, part))))
            for i in range(n):
                u = d[i] / max(part, 1e-6)
                wd = w_thr + (w_lid - w_thr) * np.exp(-u / 0.16)
                wd *= 1 + 0.09 * np.sin(d[i] * 23 + ph[0]) + 0.05 * np.sin(d[i] * 61 + ph[1])
                wd *= np.clip((1.02 - u) / 0.10, 0.5, 1)
                gap = 1 - 0.5 * np.exp(-((d[i] - (0.55 + 0.06 * np.sin(ph[2]))) / 0.03) ** 2) * (part > 0.75)
                blob(body, q[i], wd / 2, wd / 2, k * (0.7 + 0.3 * np.exp(-u / 0.3)) * gap)
                if any(lo < u < hi for lo, hi in lights):
                    t = min(min(abs(u - lo), abs(u - hi)) for lo, hi in lights if lo < u < hi)     # each light tapers at its ends
                    wl = max(0.3, wd * 0.15 * min(1.0, t / 0.03 + 0.35))
                    blob(thread, (q[i][0] - wd * 0.17, q[i][1]), wl, wl, k * gap)
            drop(q[n - 1], r * min(1.0, 0.5 + 0.7 * part), k)
        elif sh[0] == "pool":
            _, pts, depth, k = sh
            q, d = path(pts, 120)
            for i in range(len(q)):
                dd = depth * np.sin(np.pi * d[i]) ** 0.7
                blob(body, (q[i][0], q[i][1] - dd / 2), max(0.6, dd * 0.6), max(0.5, dd / 2), k * 0.8)
                if 0.15 < d[i] < 0.42 or 0.58 < d[i] < 0.7:
                    blob(thread, (q[i][0], q[i][1] - dd), 0.5, 0.42, k * 0.8)
        else:
            drop(sh[1], sh[2], sh[3])
    a = cv2.resize(body, (w, h), interpolation=cv2.INTER_AREA)
    gl = cv2.resize(glint, (w, h), interpolation=cv2.INTER_AREA)[..., None]
    th = cv2.resize(thread, (w, h), interpolation=cv2.INTER_AREA)[..., None]
    inner = cv2.GaussianBlur(a, (0, 0), 1.0 * scale)
    edge = np.clip(a - inner, 0, 1)[..., None]
    lo = np.clip(a - cv2.warpAffine(a, np.float32([[1, 0, -1.1 * scale], [0, 1, -1.1 * scale]]), (w, h)), 0, 1)[..., None]
    al = a[..., None]
    reg = img[y0:y1, x0:x1]
    wet = reg * 0.30 + tint * tone * 0.74                                       # the blue, with a little of the skin through it
    out = reg * (1 - cover * al) + wet * cover * al
    out = out * (1 - 0.5 * lo) + (tint * tone * 0.62) * 0.5 * lo                # the deeper blue of its lower right side
    out = out + edge * np.array([20, 18, 14], np.float32) * tone
    out = out * (1 - 0.7 * th) + np.array([226, 216, 198], np.float32) * tone * 0.7 * th
    out = out * (1 - 0.9 * gl) + 244.0 * tone * 0.9 * gl
    img[y0:y1, x0:x1] = out
    return img


# -------------------------------------------------------------------- shot 10: four tears, as in S9 and K1
S10_TEARS = [([(706, 397), (701, 430), (693, 470), (690, 515), (697, 560), (707, 592)], 17.0, 8.5, 10.0),      # her right eye
             ([(1032, 484), (1029, 520), (1034, 560), (1043, 600), (1049, 640)], 16.0, 8.0, 9.5),              # her left eye
             ([(772, 398), (775, 432), (781, 470), (789, 506), (795, 532)], 12.0, 6.0, 8.0),                   # her right eye, by the nose
             ([(966, 458), (961, 494), (955, 530), (951, 562)], 10.0, 5.0, 7.0)]                               # her left eye, by the nose


def s10_state(base, j):
    shapes = [("pool", p, 6.5, 0.92 + 0.08 * np.sin(j / 7.0 + i)) for i, p in enumerate(m3.S10_POOL)]
    shapes += [("tear", t[0], t[1], t[2], t[3], 1.0, 1.0) for t in S10_TEARS]
    for i, t0, t1 in m3.S10_FALLS:
        if t0 < j < t1:
            u = lin(j, t0, t1)
            q, d = path(S10_TEARS[i][0])
            pt = q[int(np.searchsorted(d, min(0.97, 0.03 + 0.94 * u * u * (3 - 2 * u))))]
            shapes.append(("drop", tuple(pt), S10_TEARS[i][3] * 0.8, min(1.0, u / 0.15, (1 - u) / 0.12 + 0.4)))
    return water4(base.copy(), shapes, (600, 340, 1140, 680), tone=0.96, seed=10)


# ------------------------------------------------------- shot 7: nearer, eyes narrowed, mouth set, a longer tear
S7_IN, S7_OUT = 32599, 32665
S7_DIM = 1.0                                     # measured: the nearer framing keeps the level of S7-v3 without a trim
S7_A, S7_C = [0.0, 60.0, 1034.0, 641.625], [16.0, 66.75, 1024.0, 633.75]      # 1.3 times nearer, the dark door kept at the left
SPECKS = [[(619, 233), (634, 236), (634, 241), (619, 239)], [(610, 225.5), (642, 225.5), (642, 229.5), (610, 229.5)],
          [(712, 202), (725, 202), (725, 208), (712, 208)], [(698, 213.5), (724, 211.5), (726, 221), (700, 223)]]
LIDS7 = [  # the old upper edge of the eye (as a polygon's upper side), the new lid line, where to take the lid's tone
    ([(617, 265), (622, 254), (632, 248.5), (642, 247.5), (654, 252), (664, 262), (665, 272)], [(618.5, 266.5), (643.0, 259.5), (663.5, 272.5)], (630, 243, 650, 246)),
    ([(696, 263), (700, 250), (710, 240), (722, 234.5), (735, 237), (745, 246), (749, 257)], [(697.5, 264.5), (719.0, 246.0), (747.5, 258.5)], (708, 229, 730, 232))]
S7_TEAR = [(652.5, 288.0), (653.0, 295.0), (653.6, 302.0), (653.2, 309.0)]
S7_POOLS = [[(633.0, 285.5), (643.0, 288.2), (653.0, 287.0)], [(712.0, 271.0), (724.0, 273.2), (737.0, 270.0)]]


def paint_s7v4():
    """Batch g3's picture of shot 7 (already graded), strengthened in the face only: the marks left round the
    brows are filled and the brows drawn again; both upper lids come down, lower at the nose, so the wide eyes
    narrow; the mouth line is firmer and turned down at its ends. Water is laid afterwards, on the enlarged picture."""
    f = m3.paint_s7v3()
    skin = ((f[..., 2] - f[..., 0]) > 60) & (luma(f) > 70)
    for pts in SPECKS:
        f = m3.fill_from(f, g.poly(f.shape, pts), skin, 4.0)
    for pts, wd in m3.S7_BROWS:
        m = stroke(f.shape, pts, wd)
        f = f * (1 - m) + np.array([8, 7, 9], np.float32) * m
    for old, new, box in LIDS7:
        x0, y0, x1, y1 = box
        tone = np.median(f[y0:y1, x0:x1].reshape(-1, 3), axis=0) * 0.94
        q = m3.bez(new, 40)
        ring = np.concatenate([np.array(old, np.float32), q[::-1]])
        m = np.zeros((f.shape[0] * SS, f.shape[1] * SS), np.uint8)
        cv2.fillPoly(m, [np.round(ring * SS).astype(np.int32)], 255, cv2.LINE_AA)
        m = cv2.resize(m, (f.shape[1], f.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
        f = f * (1 - m) + tone * m
        ln = stroke(f.shape, new, (2.4, 3.6, 2.6))
        f = f * (1 - ln) + np.array([8, 7, 9], np.float32) * ln
    mouth = stroke(f.shape, [(679.0, 338.6), (694.5, 333.4), (712.0, 339.4)], (1.5, 2.3, 1.5))
    f = f * (1 - mouth) + np.array([10, 12, 30], np.float32) * mouth
    for a, b in (((679.0, 338.4), (677.0, 341.6)), ((712.0, 339.2), (714.2, 342.6))):
        t = stroke(f.shape, [a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b], (1.5, 1.2, 0.5))
        f = f * (1 - t) + np.array([10, 12, 30], np.float32) * t
    return f * S7_DIM


def s7_big(pic):
    k = W / (S7_C[2] - S7_C[0])
    return g2.enlarge(pic[54:650, 0:1046], k, 4), k, (0, 54)


def s7_box(j):
    t = (j - (S7_IN - HEAD)) / float(S7_OUT + TAIL - (S7_IN - HEAD))
    a, c = np.array(S7_A), np.array(S7_C)
    return a + (c - a) * ease("both", t)


def s7_at(big, k, o, j):
    """Water on the enlarged picture: standing in both lower lids, one tear under her right eye that a drop runs
    down and lengthens during the shot."""
    def E(pt):
        return ((pt[0] - o[0]) * k, (pt[1] - o[1]) * k)
    u = smooth(lin(j, S7_IN + 8, S7_IN + 50))
    shapes = [("pool", [E(p) for p in pts], 2.3 * k, 0.9) for pts in S7_POOLS]
    shapes.append(("tear", [E(p) for p in S7_TEAR], 4.4 * k, 2.3 * k, 3.0 * k, 0.68 + 0.32 * u, 1.0))
    if 0.02 < u < 0.98:
        q, d = path([E(p) for p in S7_TEAR])
        pt = q[int(np.searchsorted(d, 0.05 + 0.9 * u))]
        shapes.append(("drop", tuple(pt), 2.6 * k, min(1.0, u / 0.12, (1 - u) / 0.1 + 0.3)))
    x0, y0 = E((618, 274))
    x1, y1 = E((750, 322))
    return water4(big.copy(), shapes, (int(x0), int(y0), int(x1), int(y1)), tone=1.0, seed=3, scale=k)


def s7_frames(big, k, o):
    for j in range(S7_IN - HEAD, S7_OUT + TAIL + 1):
        yield frame_at(u8(s7_at(big, k, o, j)), (s7_box(j) - np.array([o[0], o[1], o[0], o[1]])) * k)


# -------------------------------------------------------------------------------------------------------- clips
S10_IN, S10_OUT, S10_A, S10_C = 32828, 32917, [0.0, 76.0, 1344.0, 832.0], [32.0, 100.0, 1312.0, 820.0]      # batch g3's own
K2_IN, K2_OUT, K2_A, K2_C = 32995, 33057, [200.0, 0.0, 1344.0, 643.5], [420.0, 50.0, 1340.0, 567.5]           # batch g3's own
WORDS = {"THK-F5-S5-kusum-v1": "তক্তপোষের উপর উপুড় হইয়া পড়িয়া ফুলিয়া ফুলিয়া কাঁদিতেছে।",
         "THK-F5-S6-kusum-v2": "আমাকে হঠাৎ ঘরে প্রবেশ করিয়া হাসিতে দেখিয়া সে",
         "THK-F5-S7-kusum-v4": "তৎক্ষণাৎ তক্তা ছাড়িয়া দাঁড়াইল—",
         "THK-F5-S10-kusum-eyes-v7": "সুতীক্ষ্ণ বিদ্যুৎ বর্ষণ করিয়া কহিল—",
         "THK-F5-K2a-kusum-over-v6": "কেন তোমরা তাঁকে ঠকাতে এসেচ—"}


def glide(a, c, j, j_in, j_out):
    t = (j - (j_in - HEAD)) / float(j_out + TAIL - (j_in - HEAD))
    a, c = np.array(a, np.float64), np.array(c, np.float64)
    return a + (c - a) * ease("both", t)


def s10_frames():
    base = m3.s10_base()
    for b in (S10_A, S10_C):
        check_box(np.array(b), (1344, m3.S10_H), (0, m3.S10_H - 1), "S10")
    for j in range(S10_IN - HEAD, S10_OUT + TAIL + 1):
        yield frame_at(u8(s10_state(base, j)), glide(S10_A, S10_C, j, S10_IN, S10_OUT))


def k2_frames():
    """Batch g3's shot (same glide, same candle) from the picture with the cream kurta. The picture is enlarged
    once; the candle's breathing is a smooth field laid over it."""
    base, _ = k2_base()
    k = W / (K2_C[2] - K2_C[0])
    ox, oy, ex, ey = 194, 0, 1344, 650
    big = g2.enlarge(base[oy:ey, ox:ex] * 0.93, k, 3)
    yy, xx = np.mgrid[oy:ey, ox:ex].astype(np.float32)
    for j in range(K2_IN - HEAD, K2_OUT + TAIL + 1):
        fld = candle(xx, yy, j, (292.0, 420.0), (170.0, 150.0), 0.06)
        if fld.ndim == 3:
            fld = fld[..., 0]
        fld = cv2.resize(fld, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_LINEAR)[..., None]
        yield frame_at(u8(big * fld), (glide(K2_A, K2_C, j, K2_IN, K2_OUT) - np.array([ox, oy, ox, oy])) * k)


def build(name):
    if name in ("THK-F5-S5-kusum-v1", "THK-F5-S6-kusum-v2"):
        big, k = s56_big(s56_layers())
        a, b = (S5_IN, S6_IN - 1) if "S5" in name else (S6_IN, S6_OUT)
        r = write_clip(name, s56_frames(big, k, a, b))
        r.update({"j_in": a, "j_out": b, "enlargement": round(k, 3), "box_first": [round(float(v), 2) for v in s56_box(a - HEAD)],
                  "box_last": [round(float(v), 2) for v in s56_box(b + TAIL)]})
    elif name == "THK-F5-S7-kusum-v4":
        big, k, o = s7_big(paint_s7v4())
        r = write_clip(name, s7_frames(big, k, o))
        r.update({"j_in": S7_IN, "j_out": S7_OUT, "enlargement": round(k, 3), "box_first": S7_A, "box_last": S7_C})
    elif name == "THK-F5-S10-kusum-eyes-v7":
        r = write_clip(name, s10_frames())
        r.update({"j_in": S10_IN, "j_out": S10_OUT, "enlargement": 1.5, "box_first": S10_A, "box_last": S10_C})
    elif name == "THK-F5-K2a-kusum-over-v6":
        r = write_clip(name, k2_frames())
        r.update({"j_in": K2_IN, "j_out": K2_OUT, "enlargement": round(W / (K2_C[2] - K2_C[0]), 3), "box_first": K2_A, "box_last": K2_C})
    else:
        raise SystemExit(f"unknown clip {name}")
    r["slot_frames"] = r["j_out"] - r["j_in"] + 1
    r["words"] = WORDS[name]
    return r


def cmd_clips(only):
    res = []
    for name in WORDS:
        if only and name not in only:
            continue
        res.append(build(name))
        print(json.dumps(res[-1], ensure_ascii=False), flush=True)
    rp = HERE / "results.json"
    if only and rp.exists():
        new = {r["id"]: r for r in res}
        old = json.loads(rp.read_text(encoding="utf-8"))
        res = [new.pop(r["id"], r) for r in old] + list(new.values())
    rp.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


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
        res.append({"id": r["id"], "decoded_frames": len(means), "expected_frames": r["frames"], "repeated_frames": repeats,
                    "mean_luma_first_slot_frame": round(float(m[HEAD]), 2),
                    "mean_luma_last_slot_frame": round(float(m[-TAIL - 1]), 2),
                    "max_luma_step": round(float(np.abs(np.diff(m)).max()), 3)})
        print(json.dumps(res[-1]))
    (HERE / "checks.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


def cmd_stills():
    """The painted pictures at source size, for the reviewer, and the numbers the clips are made from."""
    L = s56_layers()
    save("f01s023-5-6-hand-plait-back-rest", s56_at(L, S5_IN - 12))
    save("f01s023-5-6-hand-plait-back-sob", s56_at(L, S5_IN + 8))
    pic = paint_s7v4()
    big, k, o = s7_big(pic)
    save("f01s023-7-anger-tears-v4", s7_at(big, k, o, S7_OUT))
    save("f01s023-10-tears-v7", s10_state(m3.s10_base(), 32900))
    kb, info = k2_base()
    save("f01s023-k2a-cream-kurta", kb)
    rec = {"shots_5_6": {"picture": m3.S5_REL, "sha256": m3.S5_SHA, "box_first": S56_A, "box_last": S56_C, "ease_over_frames": [S5_IN - HEAD, S6_OUT + TAIL],
                         "grade": [round(float(v) * S56_DIM, 4) for v in GAIN], "dim": S56_DIM, "sobs_onset_amplitude_length": SOBS,
                         "cloth_lift_source_px": 8.0, "plait_lift_source_px": 3.0, "crest": CREST, "folds": FOLDS, "shock_filter": 5},
           "shot_7": {"box_first": S7_A, "box_last": S7_C, "dim": S7_DIM, "specks": SPECKS, "lids": [{"old_edge": a, "new_line": b} for a, b, _ in LIDS7],
                      "tear": S7_TEAR, "pools": S7_POOLS, "tear_runs_frames": [S7_IN + 8, S7_IN + 50], "shock_filter": 4},
           "shot_10": {"box_first": S10_A, "box_last": S10_C, "rows": m3.S10_H, "tears": [{"points": t[0], "width_lid": t[1], "width_thread": t[2], "drop": t[3]} for t in S10_TEARS],
                       "pools": m3.S10_POOL, "falls": m3.S10_FALLS, "tone": 0.96},
           "k2a": {"box_first": K2_A, "box_last": K2_C, "garment_box": KURTA_BOX, "s9_garment_box": S9_KURTA_BOX, **info, "lightness": "L*1.30+2", "b_scale": 0.85, "shock_filter": 3},
           "water_bgr": [float(v) for v in BLUE]}
    (HERE / "recipes.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")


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
