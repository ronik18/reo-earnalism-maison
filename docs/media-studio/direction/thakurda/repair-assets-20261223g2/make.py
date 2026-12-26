#!/usr/bin/env python3
"""Thakurda scene 23, Kusum, batch g2 (23 December 2026): the conditions of the independent review of batch g.
Deterministic; no generation.

    python3 make.py stills     # paints stills/
    python3 make.py clips      # renders clips/ and writes results.json
    python3 make.py checks     # decodes every clip and writes checks.json

Builds on ../repair-assets-20261223g/make.py (the tear layers of the adopted shot 9 still cd61f22a and the painted
shot 7 still). New here:
  - the brows of cd61f22a are lifted off and drawn again as two strokes whose shape runs from the drawing's own
    sorrow to anger (inner ends low and drawn together), so S8 can ease into anger and S9 and K1 hold it;
  - S8's water is a waterline: a bright line at the lid, then the pool spilling down from the lid; the first tear
    gathers and falls before the cut to S9;
  - overlapping tear layers take the stronger one instead of adding (no flare where a drop crosses a track);
  - the drawing of shot 10 (64e2de60, graded as in batch 20261222e) gets broad blue tears with a pool at the lid,
    in the pattern of S9, with beads that run; it carries S10-v5 and K2a-v4;
  - that drawing's canvas is carried 64 rows down below the chin (drawn here), so the frame can sit lower and
    her mouth stands clear of the caption;
  - shot 7's tunic is recoloured into a sari end over a sleeved blouse and the plate is graded to S8's night
    level with the gain the grade test of batch g found, the flame left out;
  - S8 and K1 are enlarged with a shock filter, which steepens the lines without overshoot;
  - shot 13 is the continuity candidate c2 painted toward the sheet.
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
_spec = importlib.util.spec_from_file_location("make_g", HERE.parent / "repair-assets-20261223g" / "make.py")
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)
T, W, H, FPS = g.T, g.W, g.H, g.FPS
frame_at, check_box, ease, sha256, smooth, load = g.frame_at, g.check_box, g.ease, g.sha256, g.smooth, g.load
HEAD = TAIL = 12
SS = 4
S10_REL, S10_SHA = ("stills/adopt-f01s023-stills-bfc148277a/f01s023-9--c1.png",
                    "64e2de60a2d2f0550adaa048caa1fd4491cf6593b3910eb14b8cea4803e215ec")
S13_REL, S13_SHA = ("stills/stills-thakurda-continuity/f01s023-13--c2.png",
                    "0b38c166d56986ebe5edcc5a8ab7bf2e55cd94262cc4f9087139144c996f79c0")


def save(name, a):
    (HERE / "stills").mkdir(exist_ok=True)
    cv2.imwrite(str(HERE / "stills" / f"{name}.png"), np.clip(np.asarray(a, np.float32) + 0.5, 0, 255).astype(np.uint8))


def lin(j, t0, t1):
    return min(1.0, max(0.0, (j - t0) / float(t1 - t0)))


def bez(p, n=48):
    p = np.array(p, np.float64)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * p[0] + 2 * (1 - t) * t * p[1] + t ** 2 * p[2]


# ------------------------------------------------------------------------------------- the face of cd61f22a, v2
# cut-j frames: S8 slot 32666-32762, S9 slot 32763-32827, K1 slot 32918-32994
LINE_T = (32640, 32700)          # the bright line at the lid (a quarter there before the shot opens)
SPILL_T = (32696, 32738)         # the pool spills down from the lid
ANGER_T = (32684, 32744)         # the brows come down
TIMES = {"LI": (32734, 32776), "RL": (32768, 32798), "LO": (32780, 32808), "RS": (32786, 32814),
         "RD": (32798, 32810), "LD": (32806, 32823)}
RUNS = {"LI": (32922, 32962), "RL": (32950, 32990)}      # in K1 a fresh bead runs down two tracks
# brow strokes, still pixels: outer tip, control, inner end; sorrow and anger
BROWS = {
    "L": {"sad": [(427.5, 204.5), (449.0, 191.5), (478.0, 182.5)], "angry": [(429.0, 187.5), (456.0, 187.5), (486.0, 202.5)]},
    "R": {"sad": [(548.5, 198.5), (531.0, 189.5), (517.0, 181.5)], "angry": [(548.0, 186.0), (527.0, 186.5), (509.5, 202.0)]},
}
BROW_W = (1.1, 5.2, 8.2)         # stroke width at the outer tip, the middle and the inner end


class Face(g.Tears):
    def __init__(self):
        super().__init__()
        F, D = self.F, self.D
        yy, xx = np.mgrid[0:F.shape[0], 0:F.shape[1]]
        lum = 0.114 * F[..., 0] + 0.587 * F[..., 1] + 0.299 * F[..., 2]
        # lift the brows off
        zone = g.poly(F.shape, [(423, 209), (425, 196), (450, 183), (476, 173), (487, 175), (487, 191), (466, 199), (441, 204), (431, 211)])
        zone |= g.poly(F.shape, [(510, 175), (522, 174), (538, 184), (553, 195), (553, 204), (543, 203), (528, 195), (511, 190)])
        brow = cv2.dilate((zone & (lum < 80)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
        edge = np.interp(yy, [170, 182.5, 195, 207.5, 215], [543.75, 550.0, 553.0, 553.75, 554.0])   # her hair at the face's edge
        inface = xx < edge - 1.0
        brow &= inface
        skin = ((F[..., 2] - F[..., 0]) > 60) & (F[..., 2] > 95) & (lum > 75) & ~brow
        w = skin.astype(np.float32)
        field = cv2.GaussianBlur(F * w[..., None], (0, 0), 4) / np.maximum(cv2.GaussianBlur(w, (0, 0), 4), 1e-3)[..., None]
        a = (np.clip(cv2.GaussianBlur(brow.astype(np.float32), (0, 0), 0.7) * 1.5, 0, 1) * inface)[..., None]
        self.Dn = D * (1 - a) + field * a
        # the lid line under each eye, for the waterline
        lid = np.full(F.shape[1], np.nan)
        dl = 0.114 * D[..., 0] + 0.587 * D[..., 1] + 0.299 * D[..., 2]
        for x0, x1, y0, y1 in ((428, 477, 222, 240), (510, 548, 219, 237)):
            for x in range(x0, x1 + 1):
                rows = np.nonzero(dl[y0:y1, x] < 60)[0]
                if len(rows):
                    lid[x] = y0 + rows.max() + 0.5
            seg = lid[x0:x1 + 1]
            ok = ~np.isnan(seg)
            seg = np.interp(np.arange(len(seg)), np.nonzero(ok)[0], seg[ok])
            lid[x0:x1 + 1] = cv2.GaussianBlur(seg.reshape(1, -1).astype(np.float32), (0, 0), 2.0, borderType=cv2.BORDER_REPLICATE)[0]
        self.below = (yy - np.nan_to_num(lid, nan=230.0)[None, :]).astype(np.float32)     # rows below the lid line
        self.pool_px = self.lab == 1

    def brows(self, img, anger):
        x0, y0, x1, y1 = 418, 168, 558, 214
        m = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS), np.uint8)
        for side in BROWS.values():
            p = (1 - anger) * np.array(side["sad"]) + anger * np.array(side["angry"])
            q = bez(p, 40)
            d = np.gradient(q, axis=0)
            nrm = np.stack([-d[:, 1], d[:, 0]], axis=1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
            t = np.linspace(0, 1, len(q))
            wd = np.interp(t, [0, 0.12, 0.5, 0.86, 1.0], [0.4, BROW_W[0] + 1.0, BROW_W[1], BROW_W[2], BROW_W[2] * 0.82])
            ring = np.concatenate([q + nrm * wd[:, None] / 2, (q - nrm * wd[:, None] / 2)[::-1]])
            cv2.fillPoly(m, [np.round((ring - (x0, y0)) * SS).astype(np.int32)], 255, cv2.LINE_AA)
        m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + np.array([7, 6, 8], np.float32) * m
        return img

    def state(self, j, anger=None, doorway=1.0):
        x0, y0, x1, y1 = g.FACE
        out = self.Dn.copy()
        Tl, lab = self.Tl[y0:y1, x0:x1], self.lab[y0:y1, x0:x1]
        yy = np.mgrid[y0:y1, x0:x1][0].astype(np.float32)
        below = self.below[y0:y1, x0:x1]
        # the waterline: a line at the lid, then the pool down to its own edge
        level = 0.3 + 1.2 * smooth(lin(j, *LINE_T)) + 13.5 * smooth(lin(j, *SPILL_T)) + (40.0 if j >= SPILL_T[1] else 0.0)
        show = np.clip(level - below + 0.5, 0, 1) * (lab == 1)
        add = Tl * show[..., None]
        if 2.0 < level < 15:                                          # a meniscus where the water stands
            edge = np.clip(1 - np.abs(level - below - 0.3), 0, 1) * (lab == 1) * (np.abs(Tl).sum(axis=2) > 12)
            tgt = np.array([214, 205, 190], np.float32) - self.D[y0:y1, x0:x1]
            add = add * (1 - 0.6 * edge[..., None]) + tgt * (0.6 * edge[..., None])

        def over(base, lay):
            stronger = np.abs(lay).sum(axis=2, keepdims=True) > np.abs(base).sum(axis=2, keepdims=True)
            return np.where(stronger, lay, base)

        def bead_at(name, tip, strength=1.0):
            tx0, tx1, ty0, ty1, hb = g.TRACKS[name]
            mine = (lab == self.ids[name])[..., None]
            bead = Tl * mine * np.clip(yy - (ty1 - hb) + 0.5, 0, 1)[..., None]
            rows, c = self.cx[name]
            dx = float(np.interp(tip - hb / 2, rows, c) - np.interp(ty1 - hb / 2, rows, c))
            dy = tip - ty1
            if abs(dx) > 1e-6 or abs(dy) > 1e-6:
                bead = cv2.warpAffine(bead, np.float32([[1, 0, dx], [0, 1, dy]]), (x1 - x0, y1 - y0),
                                      flags=cv2.INTER_LINEAR, borderValue=0)
            return bead * strength

        for name, (tx0, tx1, ty0, ty1, hb) in g.TRACKS.items():
            p = smooth(lin(j, *TIMES[name]))
            if p <= 0:
                continue
            mine = (lab == self.ids[name])[..., None]
            tip = ty0 + hb + p * (ty1 - ty0 - hb)
            add = over(add, Tl * mine * np.clip(tip - hb - yy + 0.5, 0, 1)[..., None])
            add = over(add, bead_at(name, tip, min(1.0, p / 0.12)))
            if name in RUNS and RUNS[name][0] < j < RUNS[name][1]:
                q = lin(j, *RUNS[name])
                add = over(add, bead_at(name, ty0 + hb + smooth(q) * (ty1 - ty0 - hb), min(1.0, q / 0.15, (1 - q) / 0.1 + 0.4)))
        for name, (dx0, dx1, dy0, dy1, fall) in g.DROPS.items():
            q = smooth(lin(j, *TIMES[name]))
            if q <= 0:
                continue
            drop = Tl * (lab == self.ids[name])[..., None]
            if q < 1:
                drop = cv2.warpAffine(drop, np.float32([[1, 0, 0], [0, 1, -(1 - q) * fall]]), (x1 - x0, y1 - y0),
                                      flags=cv2.INTER_LINEAR, borderValue=0) * min(1.0, q / 0.15)
            add = over(add, drop)
        out[y0:y1, x0:x1] += add
        out = self.brows(out, smooth(lin(j, *ANGER_T)) if anger is None else anger)
        if doorway < 1.0:
            out = out * (1 - (1 - doorway) * self.door())
        return out

    def door(self):
        if not hasattr(self, "_door"):
            F = self.F
            m = ((F[..., 2] - F[..., 0]) > 105) & (F[..., 2] > 150) & (F[..., 1] > 70)
            m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            self._door = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)[..., None]
        return self._door


# ------------------------------------------------------------------------------------------ painted water
def water(img, shapes, roi, dim=1.0):
    """Broad blue tears in the manner of cd61f22a: a body, a lit upper-left rim, a darker lower-right rim, a glint
    on each bead. shapes: ("poly", pts) | ("track", three bezier points, w0, w1, part 0..1, bead radius) |
    ("bead", (x, y), r, strength)."""
    x0, y0, x1, y1 = roi
    h, w = y1 - y0, x1 - x0
    m = np.zeros((h * SS, w * SS), np.float32)
    spec = np.zeros((h * SS, w * SS), np.uint8)

    def P(pt):
        return (int(round((pt[0] - x0) * SS)), int(round((pt[1] - y0) * SS)))

    def bead(c, r, k=1.0):
        t = np.zeros((h * SS, w * SS), np.uint8)
        cv2.ellipse(t, P(c), (int(r * SS), int(r * 1.35 * SS)), 0, 0, 360, 255, -1, cv2.LINE_AA)
        np.maximum(m, t.astype(np.float32) / 255 * k, out=m)
        if k > 0.6:
            cv2.circle(spec, P((c[0] - r * 0.3, c[1] - r * 0.45)), max(1, int(r * 0.26 * SS)), int(255 * k), -1, cv2.LINE_AA)

    for sh in shapes:
        if sh[0] == "poly":
            t = np.zeros((h * SS, w * SS), np.uint8)
            cv2.fillPoly(t, [np.array([P(p) for p in sh[1]], np.int32)], 255, cv2.LINE_AA)
            np.maximum(m, t.astype(np.float32) / 255, out=m)
        elif sh[0] == "track":
            _, pts, w0, w1, part, r = sh
            if part <= 0:
                continue
            q = bez(pts, 60)
            n = max(2, int(round(part * 59)) + 1)
            t = np.zeros((h * SS, w * SS), np.uint8)
            for i in range(n - 1):
                cv2.line(t, P(q[i]), P(q[i + 1]), 255, max(1, int(round((w0 + (w1 - w0) * i / 59) * SS))), cv2.LINE_AA)
            np.maximum(m, t.astype(np.float32) / 255, out=m)
            bead(q[n - 1], r * min(1.0, 0.55 + part))
        else:
            bead(sh[1], sh[2], sh[3])
    a = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)
    sp = cv2.resize(spec, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255

    def shift(v, dx, dy):
        return cv2.warpAffine(v, np.float32([[1, 0, dx], [0, 1, dy]]), (w, h))

    k = 1.7
    hi = np.clip(a - shift(a, k, k), 0, 1)[..., None]
    lo = np.clip(a - shift(a, -k, -k), 0, 1)[..., None]
    body = np.array([176, 160, 136], np.float32) * dim
    col = body + (np.array([234, 224, 208], np.float32) * dim - body) * hi + (np.array([112, 104, 92], np.float32) * dim - body) * 0.75 * lo
    reg = img[y0:y1, x0:x1]
    shadow = np.clip(shift(a, 1.6, 2.4) - a, 0, 1)[..., None]
    reg = reg * (1 - 0.22 * shadow)
    reg = reg * (1 - 0.92 * a[..., None]) + col * 0.92 * a[..., None]
    reg = reg * (1 - sp) + 246 * dim * sp
    img[y0:y1, x0:x1] = reg
    return img


# ------------------------------------------------------------------- the drawing of shot 10 (64e2de60), in tears
def s10_base():
    """The grade of batch 20261222e (dim room, darker skin, no lit-wall rim) and the bindi, without its thin tears."""
    im = load(S10_REL, S10_SHA).astype(np.float32)
    figure = [(548, 0), (1215, 0), (1268, 90), (1284, 260), (1260, 420), (1215, 535), (1184, 560), (1180, 470), (1150, 560),
              (1095, 615), (1070, 690), (1075, 768), (432, 768), (405, 700), (404, 470), (420, 330), (432, 230), (500, 80)]
    pl = g.poly(im.shape, figure).astype(np.uint8)
    k = np.ones((45, 45), np.uint8)
    gc = np.full(pl.shape, cv2.GC_BGD, np.uint8)
    gc[cv2.dilate(pl, k) > 0] = cv2.GC_PR_BGD
    gc[pl > 0] = cv2.GC_PR_FGD
    gc[cv2.erode(pl, k) > 0] = cv2.GC_FGD
    cv2.setRNGSeed(0)
    cv2.grabCut(im.astype(np.uint8), gc, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    fm = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8) * 255
    inner = np.zeros(fm.shape, np.uint8)
    for pts in ([(540, 300), (620, 170), (900, 120), (1125, 330), (1160, 450), (1055, 655), (940, 768), (625, 768), (568, 650), (536, 500)],
                [(440, 290), (472, 245), (505, 300), (516, 440), (512, 476), (470, 470), (440, 390)]):
        cv2.fillPoly(inner, [np.array(pts, np.int32)], 255)
    cv2.circle(inner, (484, 466), 20, 255, -1)
    skinlike = ((im[..., 2] > 170) & (im[..., 0] >= 85) & (im[..., 1] < 0.70 * im[..., 2])).astype(np.uint8) * 255
    fm = np.maximum(np.minimum(fm, skinlike), inner)
    fm = cv2.GaussianBlur(fm, (0, 0), 0.9).astype(np.float32)[..., None] / 255
    yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32)
    glow = np.exp(-(((xx - 45) / 190) ** 2 + ((yy - 560) / 210) ** 2))[..., None]
    room = im * (np.array([0.20, 0.17, 0.19], np.float32) + glow * np.array([0.10, 0.22, 0.33], np.float32))
    skin = im * np.array([0.56, 0.55, 0.54], np.float32)
    light = 1 - 0.18 * np.clip((xx - 850) / 450, 0, 1)[..., None]
    out = skin * light * fm + room * (1 - fm)
    return s10_extend(g.disc(out, 924, 205, 17, (8, 9, 14)))


S10_H = 832


def s10_extend(im):
    """64 more rows under the picture, so that the frame can sit lower and her mouth clears the caption: the last
    row carried down, the two jaw lines closed into a chin, the neck under it in the shadow tone already there."""
    h, w = im.shape[:2]
    out = cv2.copyMakeBorder(im, 0, S10_H - h, 0, 0, cv2.BORDER_REPLICATE)
    yy, xx = np.mgrid[0:S10_H, 0:w]
    chin = bez([(677.5, 766.0), (763.0, 858.0), (920.0, 766.0)], 80)
    inside = np.zeros((S10_H, w), np.uint8)
    cv2.fillPoly(inside, [np.round(chin).astype(np.int32)], 255)
    low = yy >= h
    span = (xx >= 640) & (xx <= 943) & low
    a_in = cv2.GaussianBlur(((inside > 0) & low).astype(np.float32), (0, 0), 0.7)[..., None]
    a_sp = cv2.GaussianBlur(span.astype(np.float32), (0, 0), 0.7)[..., None] * (yy >= h)[..., None]
    skin = np.repeat(out[h - 1:h], S10_H, axis=0)                       # each column of skin carried down, lines left out
    skin[:, 668:692] = skin[:, 694:695]
    skin[:, 903:930] = skin[:, 901:902]
    shade = out[h - 8, 642:668].mean(axis=0)
    out = out * (1 - a_sp) + shade * a_sp
    out = out * (1 - a_in) + skin * a_in
    ln = np.zeros((S10_H * SS, w * SS), np.uint8)
    cv2.polylines(ln, [np.round(chin * SS).astype(np.int32)], False, 255, int(5.5 * SS), cv2.LINE_AA)
    ln = cv2.resize(ln, (w, S10_H), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255 * (yy >= h - 2)[..., None]
    return out * (1 - ln) + out[h - 4, 677] * ln


S10_POOLS = [[(648, 375), (668, 387), (712, 396), (756, 396), (772, 399), (762, 407), (716, 410), (672, 402), (650, 386)],
             [(983, 469), (1002, 481), (1045, 486), (1073, 478), (1085, 473), (1081, 485), (1047, 498), (1003, 493), (985, 479)]]
S10_TRACKS = [([(664, 399), (640, 452), (652, 548)], 11, 9, 9.5),      # left eye, outer
              ([(738, 407), (743, 452), (734, 506)], 9, 8, 8.0),       # left eye, inner
              ([(1010, 491), (993, 548), (1003, 630)], 11, 9, 9.5),    # right eye, inner
              ([(1067, 489), (1084, 522), (1078, 574)], 9, 8, 8.0)]    # right eye, outer
S10_RUNS = [(1, 32842, 32892), (2, 32866, 32912), (2, 33000, 33040), (0, 33016, 33056)]   # track, from, to


def s10_state(base, j):
    shapes = [("poly", p) for p in S10_POOLS] + [("track", t[0], t[1], t[2], 1.0, t[3]) for t in S10_TRACKS]
    shapes.append(("bead", (655, 604), 7.5, 1.0))
    for i, t0, t1 in S10_RUNS:
        if t0 < j < t1:
            q = lin(j, t0, t1)
            pt = bez(S10_TRACKS[i][0], 200)[int(round(smooth(q) * 199))]
            shapes.append(("bead", pt, S10_TRACKS[i][3] * 0.85, min(1.0, q / 0.15, (1 - q) / 0.12 + 0.5)))
    return water(base.copy(), shapes, (600, 350, 1130, 660), dim=0.9)


# ------------------------------------------------------------------------ shot 7: a sari over a sleeved blouse
S7_GAIN = (0.84, 0.76, 0.75)     # B, G, R: the gain the grade test of batch g found for the night level of S8


def paint_s7v2(graded=True):
    out = g.paint_s7()
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    f = out.astype(np.float32)
    lum = 0.114 * f[..., 0] + 0.587 * f[..., 1] + 0.299 * f[..., 2]

    def field_fill(mask, like, sigma=5):
        wgt = (like & ~(cv2.dilate(mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)).astype(np.float32)
        fld = cv2.GaussianBlur(f * wgt[..., None], (0, 0), sigma) / np.maximum(cv2.GaussianBlur(wgt, (0, 0), sigma), 1e-3)[..., None]
        a = np.maximum(cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 0.7), mask.astype(np.float32))[..., None]
        return f * (1 - a) + fld * a

    wall = (f[..., 2] - f[..., 0] > 80) & (lum > 55) & (lum < 150) & (f[..., 1] < 0.75 * f[..., 2])
    # G-02: the jaw line where the hoop met it: the wall side cleaned, the line drawn again
    for seg in ([(628.5, 315.0), (631.0, 324.0), (635.0, 331.0)], [(650.0, 344.5), (663.5, 352.5), (673.0, 357.5)]):
        q = bez(seg, 20)
        d = q[-1] - q[0]
        nrm = np.array([-d[1], d[0]]) / np.hypot(*d)
        side = np.zeros((h, w), np.uint8)
        cv2.polylines(side, [np.round(q + nrm * 4.6).astype(np.int32)], False, 255, 7, cv2.LINE_AA)
        f = field_fill(side > 60, wall)
        ln = np.zeros((h * SS, w * SS), np.uint8)
        cv2.polylines(ln, [np.round(q * SS).astype(np.int32)], False, 255, int(2.5 * SS), cv2.LINE_AA)
        ln = cv2.resize(ln, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
        f = f * (1 - ln) + np.array([14, 14, 22], np.float32) * ln
    # G-02: the pale strip between the pillow and her side
    lab = cv2.cvtColor(np.clip(f, 0, 255) / 255, cv2.COLOR_BGR2Lab)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    strip = (xx >= 702) & (xx <= 728) & (yy >= 468) & (yy <= 602) & (L > 62) & (np.abs(A) < 9) & (B < 16)
    pillow = (f[..., 2] - f[..., 0] > 60) & (lum > 135) & (xx < 722)
    f = field_fill(cv2.dilate(strip.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, pillow, 6)
    lab = cv2.cvtColor(np.clip(f, 0, 255) / 255, cv2.COLOR_BGR2Lab)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    # G-01: the tunic becomes a sari end thrown over her left shoulder, with the blouse showing at her right
    # shoulder and on her left sleeve; the diagonal pale band is the sari's border
    body = g.poly(f.shape, [(712, 372), (812, 352), (872, 420), (906, 600), (902, 662), (812, 700), (812, 768), (530, 768),
                            (540, 700), (640, 660), (742, 640), (722, 560), (640, 600), (620, 470), (622, 392), (650, 384)])
    blue = body & (B < -6) & (A < 8)
    light = blue & (L > 30)
    sleeve = g.poly(f.shape, [(806, 468), (892, 508), (912, 600), (884, 656), (846, 604), (838, 580), (824, 530)])
    wedge = g.poly(f.shape, [(708, 390), (733, 386), (739, 420), (743, 452), (738, 467), (724, 492), (708, 494)])
    band_l = wedge & (L > 45) & (np.abs(A) < 10) & (B > -6) & (B < 22)                         # her right collar band
    front = g.poly(f.shape, [(731, 407), (742, 421), (758, 425), (776, 415), (741, 457), (736, 461)])
    front &= (A > 8) & (L > 30)                                                               # skin in the V becomes blouse
    pallu = light & ~sleeve & ~wedge
    dark = blue & ~light
    khaki = g.poly(f.shape, [(756, 696), (806, 696), (806, 768), (756, 768)]) & (B > 8) & (A < 14) & (L > 25) & (L < 70)
    pm = cv2.GaussianBlur((pallu | khaki).astype(np.float32), (0, 0), 0.8)
    dm = cv2.GaussianBlur(dark.astype(np.float32), (0, 0), 0.8)
    bm = cv2.GaussianBlur(((light & (sleeve | wedge)) | band_l | front).astype(np.float32), (0, 0), 0.8)
    lab2 = lab.copy()
    teal_a, teal_b = -13.0, -9.0                                           # the hue of the sari in cd61f22a
    lab2[..., 0] = L * (1 - pm) + np.clip(L * 0.60, 0, 100) * pm
    lab2[..., 1] = lab2[..., 1] * (1 - pm) + teal_a * pm
    lab2[..., 2] = lab2[..., 2] * (1 - pm) + teal_b * pm
    lab2[..., 1] = lab2[..., 1] * (1 - dm) + (teal_a * 0.7) * dm
    lab2[..., 2] = lab2[..., 2] * (1 - dm) + (teal_b * 0.9) * dm
    lab2[..., 0] = lab2[..., 0] * (1 - bm) + np.where(band_l | front, 41.0, np.clip(L * 0.86, 0, 100)) * bm   # the blouse: slate blue
    lab2[..., 1] = lab2[..., 1] * (1 - bm) + (-3.0) * bm
    lab2[..., 2] = lab2[..., 2] * (1 - bm) + (-17.0) * bm
    f = cv2.cvtColor(lab2, cv2.COLOR_Lab2BGR) * 255
    # the sari's lower edge across her upper arm, with its pale border
    m = np.zeros((h * SS, w * SS), np.uint8)
    e = np.zeros((h * SS, w * SS), np.uint8)
    q = bez([(805, 466), (848, 480), (893, 508)], 30)
    cv2.polylines(m, [np.round(q * SS).astype(np.int32)], False, 255, int(4.6 * SS), cv2.LINE_AA)
    cv2.polylines(e, [np.round((q + (0, 3.4)) * SS).astype(np.int32)], False, 255, int(1.6 * SS), cv2.LINE_AA)
    n_ = np.zeros((h * SS, w * SS), np.uint8)
    cv2.polylines(n_, [np.round(bez([(731, 407), (748, 428), (776, 415)], 24) * SS).astype(np.int32)], False, 255, int(1.5 * SS), cv2.LINE_AA)
    n_ = cv2.resize(n_, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    arm = cv2.GaussianBlur((light & sleeve | pallu).astype(np.float32), (0, 0), 0.6)[..., None]
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255 * arm
    e = cv2.resize(e, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255 * arm
    f = f * (1 - m) + np.array([150, 176, 186], np.float32) * m
    f = f * (1 - e) + np.array([34, 26, 18], np.float32) * e
    f = f * (1 - n_) + np.array([34, 26, 18], np.float32) * n_
    if graded:
        fl = ((lum > 150) & (xx >= 424) & (xx <= 452) & (yy >= 358) & (yy <= 414)).astype(np.uint8)   # the candle flame
        fl = cv2.GaussianBlur(cv2.dilate(fl, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 2.0)[..., None]
        f = f * (np.array(S7_GAIN, np.float32) * (1 - fl) + 0.9 * fl)
    return np.clip(f, 0, 255)


# ----------------------------------------------------------------- shot 13: the continuity candidate c2, on model
S13_GAIN = (0.75, 0.69, 0.65)
S13_POOLS = [[(655, 286), (700, 292), (742, 281), (766, 266), (764, 276), (742, 291), (700, 301), (660, 296)],
             [(486, 318), (512, 314), (538, 302), (540, 310), (514, 323), (490, 326)]]
S13_TRACKS = [([(672, 298), (690, 380), (708, 455)], 9, 8, 8.0),     # inner corner of the near eye, down by the nose
              ([(748, 290), (770, 360), (752, 440)], 9, 7, 7.5),     # outer corner of the near eye
              ([(512, 322), (500, 370), (512, 420)], 8, 7, 7.0)]     # the far eye
S13_SLIDE = ([(708, 455), (717, 505), (690, 554)], 33103, 33156)     # one tear goes on to her chin


def s13_base():
    im = load(S13_REL, S13_SHA).astype(np.float32)
    h, w = im.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    lum = 0.114 * im[..., 0] + 0.587 * im[..., 1] + 0.299 * im[..., 2]
    # the big disc earring goes; a small stud stays on the lobe
    ear = (np.hypot(xx - 940, yy - 384) < 46) | ((xx >= 914) & (xx <= 944) & (yy >= 322) & (yy <= 356) & (lum > 40) &
                                                 (im[..., 2] - im[..., 0] < 70))
    away = ~(cv2.dilate(ear.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    flds, wts = [], []
    for like in (lum < 34, (im[..., 2] - im[..., 0] > 50) & (lum > 70)):          # hair, then skin
        wgt = (like & away).astype(np.float32)
        wb = cv2.GaussianBlur(wgt, (0, 0), 22)
        flds.append(cv2.GaussianBlur(im * wgt[..., None], (0, 0), 22) / np.maximum(wb, 1e-4)[..., None])
        wts.append(wb)
    pick = cv2.GaussianBlur((xx < 951 - 0.54 * (yy - 337)).astype(np.float32), (0, 0), 1.2)[..., None]
    fld = flds[0] * (1 - pick) + flds[1] * pick
    a = np.maximum(cv2.GaussianBlur(ear.astype(np.float32), (0, 0), 0.8), ear.astype(np.float32))[..., None]
    im = im * (1 - a) + fld * a
    im = g.disc(im, 540.0, 132.0, 9.0, (8, 9, 14))                  # the bindi, above the inner ends of the brows
    im = g.disc(im, 950.0, 343.0, 4.5, (52, 60, 30))                # the small stud of the sheet
    return im


def s13_state(base, j):
    q = smooth(lin(j, S13_SLIDE[1], S13_SLIDE[2]))
    shapes = [("poly", p) for p in S13_POOLS] + [("track", t[0], t[1], t[2], 1.0, t[3]) for t in S13_TRACKS]
    shapes.append(("track", S13_SLIDE[0], 7, 6, 0.02 + 0.98 * q, 8.0))
    out = water(base.copy(), shapes, (470, 250, 800, 610), dim=1.0)
    return out * np.array(S13_GAIN, np.float32)


# -------------------------------------------------------------------------------------------------------- clips
FULL = g.FULL
RECIPES = [
    {"id": "THK-F5-S7-kusum-v2", "kind": "s7", "j_in": 32599, "j_out": 32665, "ease": "both",
     "box0": FULL, "box1": [38.57, 19.52, 1305.43, 732.13], "words": "তৎক্ষণাৎ তক্তা ছাড়িয়া দাঁড়াইল—"},
    {"id": "THK-F5-S8-kusum-v2", "kind": "face", "j_in": 32666, "j_out": 32762, "ease": "both", "crisp": 4,
     "box0": [0.0, 34.0, 812.0, 490.75], "box1": [20.0, 44.0, 800.0, 482.75], "words": "এবং অশ্রুরুদ্ধ কণ্ঠে রোষের গর্জ্জন আনিয়া"},
    {"id": "THK-F5-S9-kusum-tears-v3", "kind": "face-wide", "j_in": 32763, "j_out": 32827, "ease": "both",
     "box0": [0, 6, 1344, 762], "box1": [100, 30, 1250, 676.875], "words": "আমার মুখের উপর সজল বিপুল কৃষ্ণচক্ষের"},
    {"id": "THK-F5-S10-kusum-eyes-v5", "kind": "s10", "j_in": 32828, "j_out": 32917, "ease": "both",
     "box0": [0.0, 76.0, 1344.0, 832.0], "box1": [32.0, 100.0, 1312.0, 820.0], "words": "সুতীক্ষ্ণ বিদ্যুৎ বর্ষণ করিয়া কহিল—"},
    {"id": "THK-F5-K1-kusum-v4", "kind": "face", "j_in": 32918, "j_out": 32994, "ease": "both", "doorway": 0.67, "crisp": 5,
     "box0": [97.0, 60.0, 783.0, 445.875], "box1": [109.0, 66.75, 771.0, 439.125], "words": "“আমার দাদামশায় তোমাদের কি করেছেন—"},
    {"id": "THK-F5-K2a-kusum-close-v4", "kind": "s10", "j_in": 32995, "j_out": 33057, "ease": "both",
     "box0": [224.0, 157.0, 1344.0, 787.0], "box1": [196.0, 158.0, 1304.0, 781.25], "words": "কেন তোমরা তাঁকে ঠকাতে এসেচ—"},
    {"id": "THK-F5-S13-kusum-v1", "kind": "s13", "j_in": 33103, "j_out": 33160, "ease": "both",
     "box0": [30.0, 11.01, 1334.86, 744.99], "box1": [0.0, 22.0, 1280.0, 742.0], "words": "অবশেষে আর কোন কথা জুটিল না— বাক্‌রুদ্ধ হইয়া"},
]


def enlarge(img, s, crisp=0):
    """Bicubic enlargement by s. crisp 0: one unsharp pass held inside the local minimum and maximum (batch g).
    crisp n: n passes of a shock filter (each pixel moves toward its local maximum where the smoothed picture is
    convex-down and toward its local minimum where it is convex-up), which steepens edges without overshoot."""
    if not crisp:
        return g.enlarge(img, s)
    u = cv2.resize(np.clip(img, 0, 255).astype(np.float32), None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    for _ in range(crisp):
        sm = cv2.GaussianBlur(cv2.cvtColor(u, cv2.COLOR_BGR2GRAY), (0, 0), s * 0.45)
        lap = cv2.Laplacian(sm, cv2.CV_32F, ksize=3)
        wgt = np.clip(np.abs(lap) / 0.6, 0, 1)[..., None] * 0.55
        u = u + wgt * (np.where((lap < 0)[..., None], cv2.dilate(u, k), cv2.erode(u, k)) - u)
    return np.clip(cv2.GaussianBlur(u, (0, 0), 0.6), 0, 255)


def render(r, src):
    b0, b1 = np.array(r["box0"], np.float64), np.array(r["box1"], np.float64)
    for b, nm in ((b0, "box0"), (b1, "box1")):
        check_box(b, (1344, S10_H if r["kind"] == "s10" else 768), (0, (S10_H if r["kind"] == "s10" else 768) - 1), f"{r['id']} {nm}")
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
    ex, ey = min(int(np.ceil(max(b0[2], b1[2]))) + 6, 1344), min(int(np.ceil(max(b0[3], b1[3]))) + 6, S10_H if r["kind"] == "s10" else 768)
    try:
        for i in range(n):
            j = r["j_in"] - HEAD + i
            box = b0 + (b1 - b0) * ease(r["ease"], i / max(1, n - 1))
            if r["kind"] == "s7":
                pic = src["s7"]
            elif r["kind"] in ("face", "face-wide"):
                pic = src["face"].state(j, doorway=r.get("doorway", 1.0))
            elif r["kind"] == "s10":
                pic = s10_state(src["s10"], j)
            else:
                pic = s13_state(src["s13"], j)
            if close:
                big = enlarge(pic[oy:ey, ox:ex], s, r.get("crisp", 0))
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


def sources():
    return {"s7": paint_s7v2(), "face": Face(), "s10": s10_base(), "s13": s13_base()}


def cmd_stills():
    src = sources()
    save("f01s023-7-sari", src["s7"])
    save("f01s023-9-anger-dry", src["face"].state(32600, anger=1.0))
    save("f01s023-9-anger-tears", src["face"].state(32900))
    save("f01s023-10-tears", s10_state(src["s10"], 32830))
    save("f01s023-13-onmodel", s13_state(src["s13"], 33160))
    for p in sorted((HERE / "stills").glob("*.png")):
        print(p.name, sha256(p))


def cmd_clips(only):
    src = sources()
    res = []
    for r in RECIPES:
        if only and r["id"] not in only:
            continue
        res.append(render(r, src))
        print(json.dumps(res[-1]), flush=True)
    if only:                                   # a single clip made again takes its place in the list
        new = {r["id"]: r for r in res}
        res = [new.get(r["id"], r) for r in json.loads((HERE / "results.json").read_text(encoding="utf-8"))]
    (HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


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
