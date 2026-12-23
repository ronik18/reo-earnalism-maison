#!/usr/bin/env python3
"""Thakurda scene 23, Kusum, batch g6 (23 December 2026): the wide of shots 4 to 6 with its figure drawn again.
Deterministic; no generation.

    python3 make.py stills     # paints stills/
    python3 make.py clips      # renders clips/ and writes results.json
    python3 make.py checks     # decodes every clip and writes checks.json

Builds on ../repair-assets-20261223g5/make.py: its emptied room, camera push, sob clock, grade and frames are
used unchanged. Only the drawn girl is new (retest N-01 to N-03 and the director's ruling):
  - she is covered from shoulders to ankles by the sari's end drawn over her back; no skin at the waist;
  - her back lies level along the bed, no raised hip, no body contour inside the cloth;
  - she lies face down: both shoulders square to the bed, her forehead on her far forearm, soles up;
  - the near arm is one closed shape to an open hand on the bed's edge; no lines radiate from it;
  - soft contact shadows under head, arms and body; the window's light touches her shoulders;
  - the sob lifts her shoulders by 13 still pixels (about 20 to 28 of 1080 in the frame).
Earlier batches' files and clips are not touched.
Needs numpy, opencv-python-headless and ffmpeg. Run from this folder; writes only here.
"""
import importlib.util
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("make_g5", HERE.parent / "repair-assets-20261223g5" / "make.py")
m5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m5)
m5.HERE = HERE                                   # its save() and write_clip() then write here, not into batch g5
m4, g = m5.m4, m5.g
W, H, HEAD, TAIL = m5.W, m5.H, m5.HEAD, m5.TAIL
path, smooth, lin, u8, sha256 = m5.path, m5.smooth, m5.lin, m5.u8, m5.sha256
SARI, SARI_SHADE, SARI_LIGHT, BLOUSE, TRIM = m5.SARI, m5.SARI_SHADE, m5.SARI_LIGHT, m5.BLOUSE, m5.TRIM
SKIN, SKIN_SHADE, SOLE, HAIR, HAIR_LIGHT, INK, TIE = m5.SKIN, m5.SKIN_SHADE, m5.SOLE, m5.HAIR, m5.HAIR_LIGHT, m5.INK, m5.TIE
SHADOW = np.array(m5.CREAM_SHADE, np.float32) * 0.86
BANGLE = np.array([150.0, 190.0, 214.0], np.float32)
FIG_ROI = m5.FIG_ROI
PIVOT_X = 790.0                                  # what lies left of here rises when she starts to push herself up
SOB_PX, SOB_X, SOB_W = 13.0, 668.0, 64.0         # her shoulders' lift in still pixels, where, and how far it spreads
LW = 1.5                                         # ink line, still pixels: the room's own lines are about this


class Pen(m5.Pen):
    def pose(self, pts, top=1.0, upper=1.0):
        """Her sob and her rising, applied to points of her upper body. top: 1 on the far (upper) contour of her
        back, less toward the mat; upper: 0 for what stays on the bed (her hands, her far forearm)."""
        p = np.array(pts, np.float32).reshape(-1, 2).copy()
        amp = SOB_PX * np.exp(-((p[:, 0] - SOB_X) / SOB_W) ** 2)
        p[:, 1] -= self.h * amp * top * upper
        rise = np.tan(np.radians(7.0 * self.lift)) * np.clip(PIVOT_X - p[:, 0], 0, None) * upper
        p[:, 1] -= rise
        p[:, 0] += 0.12 * rise
        return p

    def shape(self, pts, col, lw=LW, curve=True):
        """A closed shape with its ink outline: one piece, so no joint can open."""
        ring = path(list(pts) + [pts[0]], 40 * len(pts))[0] if curve else np.array(pts, np.float32)
        al = self._alpha([ring])
        d = int(2 * lw * self.k) | 1
        grow = cv2.dilate(al[..., 0], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d)))[..., None]
        self.c[:] = self.c * (1 - grow) + INK * grow
        self.c[:] = self.c * (1 - al) + col * al
        return al

    def shadow(self, pts, a=0.6, blur=3.0):
        self.fill(pts, SHADOW, a=a, blur=blur)


# her cloth, still pixels: the far edge from nape to ankles, then the near edge back to the nape. Broadest and square at
# the shoulders, level along the back, tapering evenly to the ankles.
CLOTH_TOP = [(637, 503), (644, 491), (660, 484), (700, 482), (750, 483), (800, 485), (850, 489), (900, 494), (945, 499), (980, 504), (994, 509)]
CLOTH_NEAR = [(1003, 533), (988, 542), (960, 539), (920, 541), (860, 546), (800, 552), (740, 557), (684, 557), (654, 551), (641, 540), (637, 522)]


def figure(canvas, k, ox, oy, heave=0.0, lift=0.0):
    """The girl lying face down along the bed, head to the left: her face buried on her far arm, which reaches out
    past her head along the bed; both shoulders square on the bed; the sari's end drawn over her whole back to the
    ankles, its bordered edge spilling onto the mat; soles up; her near arm out to the bed's edge, the hand open on
    it, the plait fallen forward beside that arm onto the hand (the hand and plait of the close shot). heave lifts
    her shoulders as she sobs; lift raises head and shoulders as she starts to get up. Flat colour and thin dark
    line, as the still is drawn."""
    p = Pen(canvas, k, ox, oy, heave, lift)
    edge = lambda x: 596.0 + (x - 480.0) * (28.0 / 470.0)                  # the bed's front edge
    # ---- shadows on the cloth: under her body, her head and far arm, and her near arm
    p.shadow([(630, 552), (700, 566), (800, 566), (900, 555), (1000, 548), (1022, 532), (980, 524), (700, 540), (630, 536)], 0.75, 3.0)
    p.shadow([(516, 520), (560, 534), (610, 546), (646, 548), (640, 528), (590, 522), (530, 512)], 0.7, 2.5)
    p.shadow([(626, 566), (660, 572), (660, 598), (628, 600)], 0.5, 2.5)
    # ---- far arm: out past her head along the mat, her forehead on it; the hand flat, fingers to the left
    fa = [(596, 512), (566, 510.5), (548, 512), (536, 510), (524, 510.5), (517, 515), (518, 521.5), (527, 526), (538, 526.5), (549, 525), (566, 526), (596, 528)]
    p.shape(fa, SKIN)
    p.fill([(596, 517), (570, 519), (548, 520), (549, 525), (566, 526), (596, 528)], SKIN_SHADE, a=0.7, blur=0.8)
    for dy in (-3.6, 0.2, 4.0):                                            # fingers
        p.line([(530, 518.3 + dy), (524.5, 518.3 + dy * 1.02), (519.5, 518.4 + dy * 1.05)], 0.9, INK, a=0.8)
    p.line([(538, 510.5), (534, 506.5), (528, 506.5)], (3.6, 3.4, 2.6), INK)                       # thumb
    p.line([(538, 510.8), (534, 507.3), (528.6, 507.2)], (2.2, 2.0, 1.4), SKIN)
    for dx in (0.0, 3.6):                                                  # bangles
        p.line([(551 + dx, 511.2), (552.2 + dx, 518.5), (551.2 + dx, 525.6)], 1.5, BANGLE)
    # ---- feet: soles up, toes on the mat
    for (ax, ay), (tx, ty) in (((990, 513), (1020, 518)), ((996, 526), (1028, 533))):
        ft = [(ax, ay), ((ax + tx) / 2, (ay + ty) / 2 - 1.2), (tx, ty)]
        p.line(ft, (12 + 2 * LW, 13.5 + 2 * LW, 10 + 2 * LW), INK)
        p.line(ft, (12, 13.5, 10), SOLE)
        p.line([(tx - 4, ty - 4.5), (tx - 2.6, ty), (tx - 4, ty + 4.5)], 0.9, INK, a=0.6)
    # ---- the cloth over her: one long level shape
    top = p.pose(CLOTH_TOP, top=1.0)
    near = p.pose(CLOTH_NEAR, top=0.15)
    body = np.concatenate([top, near])
    al = p.shape(body, SARI)

    def inside(pts, col, a=1.0, blur=0.0, curve=True):
        m = p._alpha([path(list(pts) + [pts[0]], 300)[0] if curve else np.array(pts, np.float32)]) * a
        if blur:
            m = cv2.GaussianBlur(m[..., 0], (0, 0), blur * k)[..., None]
        m = m * al
        canvas[:] = canvas * (1 - m) + col * m

    # shade along the mat; the window's light on her shoulders and along the top of her back, fading toward her feet
    inside(np.concatenate([near, p.pose([(642, 530), (690, 541), (760, 542), (840, 537), (920, 530), (995, 524)], top=0.25)]), SARI_SHADE, 0.8, 2.0)
    inside(np.concatenate([top[:5], p.pose([(750, 492), (700, 494), (668, 499), (650, 508), (640, 516)], top=0.85)]), SARI_LIGHT, 0.9, 1.6)
    inside(np.concatenate([top[4:10], p.pose([(975, 510), (945, 505), (900, 500), (850, 495), (800, 492), (750, 492)], top=0.85)]), SARI_LIGHT, 0.4, 1.6)
    # the sari's white border: where the end crosses her shoulders, along the edge on the mat, and round the hem at her ankles
    p.line(p.pose([(652, 489.5), (658, 510), (656, 532), (661, 551)], top=0.6), 2.0, TRIM, a=0.9)
    p.line(p.pose([(700, 553.5), (760, 552), (800, 548.5), (860, 542.5), (920, 537.5), (960, 535.5), (984, 537.5)], top=0.15), (1.0, 2.2, 2.2), TRIM, a=0.9)
    p.line(p.pose([(981, 507), (989, 520), (995, 532)], top=0.3), 2.2, TRIM, a=0.9)
    # a few long folds running the length of her, none across her
    for pts, wd, a in (([(672, 513), (740, 508), (830, 510), (920, 516), (975, 521)], (0.5, 1.2, 0.5), 0.55),
                       ([(700, 535), (780, 536), (860, 531), (950, 526)], (0.5, 1.1, 0.5), 0.5),
                       ([(672, 494), (684, 514), (682, 538)], (0.5, 1.1, 0.5), 0.5)):
        p.line(p.pose(pts, top=0.6), wd, INK, a=a)
    # ---- near arm: sleeve at the shoulder, then one closed shape to the open hand on the bed's edge
    sh = p.pose([(660, 549)], top=0.5)[0]
    hx = 634.0
    e = edge(hx)
    el = np.array([641.0, 576.0]) + np.array([0.0, -4.0 * lift])
    arm = [sh + (-9, -7), sh + (9, 0), el + (10, 0), (hx + 9, e - 14), (hx + 12.5, e - 5), (hx + 12, e + 5), (hx + 7, e + 12.5), (hx - 6, e + 12.5),
           (hx - 12, e + 5), (hx - 11.5, e - 5), (hx - 8.5, e - 14), el + (-10, 1), sh + (-19, 2)]
    p.shape(arm, SKIN)
    for dx in (-5.6, -0.2, 5.4):                                           # fingers over the edge
        p.line([(hx + dx, e + 1.5), (hx + dx - 0.2, e + 7), (hx + dx - 0.5, e + 11.5)], 0.9, INK, a=0.8)
    for dy in (0.0, 3.6):                                                  # bangles at the wrist
        p.line([(hx - 9.5, e - 15.5 + dy), (hx, e - 14.5 + dy), (hx + 10, e - 15 + dy)], 1.6, BANGLE)
    sl = [sh + (-11, -9), sh + (11, -1), (sh + el) / 2 + (12.5, -3), (sh + el) / 2 + (-14, -1), sh + (-21, 1)]
    p.shape(sl, BLOUSE)
    c0, c1 = np.array(sl[3], np.float32), np.array(sl[2], np.float32)
    p.line([c0 + (1, 0), (c0 + c1) / 2 + (0, 1.0), c1 - (1, 0)], 2.6, TRIM)
    # ---- the nape, and her head face down: the back of it, the hair drawn to the plait at the nape
    neck = p.pose([(622, 501), (640, 502), (645, 513), (640, 525), (622, 524)], top=0.5)
    p.fill(neck, SKIN_SHADE)
    hc = p.pose([(598, 513)], top=0.3)[0] + np.array([0.0, 1.6 * heave])   # it presses into her arm as her shoulders lift
    p.ellipse(hc, 31 + LW, 25.5 + LW, INK, ang=-6)
    p.ellipse(hc, 31, 25.5, HAIR, ang=-6)
    for dy, wd in ((-14, 1.3), (-5, 1.5), (5, 1.3), (13, 1.0)):
        p.line([(hc[0] - 23, hc[1] + dy * 0.95), (hc[0] + 3, hc[1] + dy * 0.8 - 1.5), (hc[0] + 29, hc[1] + dy * 0.25 - 2)], (0.4, wd, 0.4), HAIR_LIGHT, a=0.7)
    # ---- the plait: from the nape, over her near shoulder, down beside the arm and across the hand
    pl = [p.pose([(628, 513)], top=0.5)[0], p.pose([(645, 531)], top=0.35)[0], p.pose([(657, 556)], top=0.15)[0], np.array([654.0, 582.0]), np.array([643.0, e - 2.0])]
    q, dd = path(pl, 200)
    p.line(pl, (12 + 2 * LW, 11 + 2 * LW, 8.5 + 2 * LW), INK)
    p.line(pl, (12, 11, 8.5), HAIR)
    for u in np.arange(0.07, 0.9, 0.09):                                   # the turns of the braid
        i = int(np.searchsorted(dd, u))
        c, t = q[i], q[min(i + 3, len(q) - 1)] - q[max(i - 3, 0)]
        t = t / max(np.hypot(*t), 1e-6)
        nrm = np.array([-t[1], t[0]])
        wdt = 5.6 - 1.8 * u
        p.line([c - nrm * wdt * 0.8 - t * 3.0, c + t * 1.0, c + nrm * wdt * 0.8 - t * 3.0], (0.4, 1.4, 0.4), HAIR_LIGHT, a=0.85)
    tie = q[int(np.searchsorted(dd, 0.93))]
    p.line([tie + (-5, -0.5), tie, tie + (5, 0.5)], 3.4, TIE)
    p.fill([(639, e - 1), (647, e - 1), (647, e + 9), (643, e + 19), (640, e + 9)], HAIR)          # the tuft over the edge
    return canvas


CREASE_BOX = (575, 705, 705)                     # x0, x1, y1: the still's own creases in the bed's drop, under her hand


def plate():
    """Batch g5's emptied room, with the still's own creases in the cloth below her hand smoothed away (they read
    as lines radiating from the hand; the close shot shows a smooth edge there). Returns the picture and the mask."""
    P = m5.s4_plate()[0].copy()
    x0, x1, y1 = CREASE_BOX
    y0 = int(596 + (x0 - 480) * 28.0 / 470.0)
    reg = P[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    below = yy > 596.0 + (xx - 480.0) * (28.0 / 470.0) + 3.0               # the drop, under the bed's front edge
    med = np.median(reg[below], axis=0)
    odd = (np.abs(reg - med).max(axis=2) > 4.0) & below
    odd = cv2.dilate(odd.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
    odd &= below
    ok = (below & ~odd).astype(np.float32)
    num = cv2.GaussianBlur(reg * ok[..., None], (0, 0), 14)
    den = cv2.GaussianBlur(ok, (0, 0), 14)[..., None]
    fill = np.where(den > 1e-3, num / np.maximum(den, 1e-3), med)
    a = m5.soft(odd, 1.0)[..., None] * below[..., None]
    P[y0:y1, x0:x1] = reg * (1 - a) + fill * a
    m = np.zeros(P.shape[:2], bool)
    m[y0:y1, x0:x1] = odd
    return P, m


def wide_big():
    """The room enlarged twice, once."""
    return m5.g2.enlarge(plate()[0], 2, crisp=3)


def wide_at(big, j, k=2, heave=None, lift=None):
    """Batch g5's wide at cut-j frame j, with this batch's figure: same room, push, sob clock and grade."""
    x0, y0, x1, y1 = FIG_ROI
    roi = big[y0 * k:y1 * k, x0 * k:x1 * k].copy()
    figure(roi, k, x0, y0, heave=m5.sob5(j) if heave is None else heave, lift=smooth(lin(j, *m5.LIFT_T)) if lift is None else lift)
    keep = big[y0 * k:y1 * k, x0 * k:x1 * k].copy()
    big[y0 * k:y1 * k, x0 * k:x1 * k] = roi
    b = m5.wide_box(j) * k
    sx, sy = (b[2] - b[0]) / W, (b[3] - b[1]) / H
    M = np.array([[sx, 0, b[0] + (sx - 1) / 2], [0, sy, b[1] + (sy - 1) / 2]], np.float32)
    out = cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    big[y0 * k:y1 * k, x0 * k:x1 * k] = keep
    return out * m5.WIDE_GAIN


def wide_frames(big, j_in, j_out):
    for j in range(j_in - HEAD, j_out + TAIL + 1):
        yield u8(wide_at(big, j))


WORDS = {"THK-F5-S4-kusum-wide-v2": "হঠাৎ দেখি, একটি বালিকা",
         "THK-F5-S5a-kusum-wide-v2": "তক্তপোষের উপর উপুড় হইয়া পড়িয়া",
         "THK-F5-S6-kusum-wide-v2": "আমাকে হঠাৎ ঘরে প্রবেশ করিয়া হাসিতে দেখিয়া সে"}
SLOTS = {"THK-F5-S4-kusum-wide-v2": (m5.S4_IN, m5.S4_OUT), "THK-F5-S5a-kusum-wide-v2": (m5.S5_IN, m5.S5_CUT - 1),
         "THK-F5-S6-kusum-wide-v2": (m5.S6_IN, m5.S6_OUT)}


def build(name):
    rb = lambda b: [round(float(v), 2) for v in b]
    a, b = SLOTS[name]
    r = m5.write_clip(name, wide_frames(wide_big(), a, b))
    r.update({"j_in": a, "j_out": b, "enlargement": round(W / float(m5.wide_box(b + TAIL)[2] - m5.wide_box(b + TAIL)[0]), 3),
              "box_first": rb(m5.wide_box(a - HEAD)), "box_last": rb(m5.wide_box(b + TAIL)), "slot_frames": b - a + 1, "words": WORDS[name]})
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
    res.sort(key=lambda r: list(WORDS).index(r["id"]))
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
                    "mean_luma_first_slot_frame": round(float(m[HEAD]), 2), "mean_luma_last_slot_frame": round(float(m[-TAIL - 1]), 2),
                    "max_luma_step": round(float(np.abs(np.diff(m)).max()), 3)})
        print(json.dumps(res[-1]))
    (HERE / "checks.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


def still_at(heave, lift, k=2):
    big = cv2.resize(plate()[0], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    x0, y0, x1, y1 = FIG_ROI
    roi = big[y0 * k:y1 * k, x0 * k:x1 * k].copy()
    figure(roi, k, x0, y0, heave, lift)
    big[y0 * k:y1 * k, x0 * k:x1 * k] = roi
    return big


def cmd_stills():
    for nm, h, lf in (("rest", 0.0, 0.0), ("sob", 1.0, 0.0), ("rising", 0.2, 1.0)):
        m5.save(f"f01s023-4-face-down-covered-{nm}", cv2.resize(still_at(h, lf), (1344, 768), interpolation=cv2.INTER_AREA) * m5.WIDE_GAIN)
    rec = {"room": m5.S4_REL, "sha256": m5.S4_SHA, "figure_drawn_in": FIG_ROI, "cloth_far_edge": CLOTH_TOP, "cloth_near_edge": CLOTH_NEAR,
           "sob_lift_still_px": SOB_PX, "sob_centre_x": SOB_X, "sob_spread": SOB_W, "ink_line_still_px": LW, "rise_pivot_x": PIVOT_X, "rise_degrees": 7.0,
           "unchanged_from_batch_g5": {"grade_bgr": [float(v) for v in m5.WIDE_GAIN], "box_first": m5.WIDE_A, "box_last": m5.WIDE_C,
                                       "sobs_before_g4_clock": m5.PRE_SOBS, "g4_sobs": m4.SOBS, "rise_frames": m5.LIFT_T}}
    (HERE / "recipes.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    for q in sorted((HERE / "stills").glob("*.png")):
        print(q.name, sha256(q))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "stills":
        cmd_stills()
    elif cmd == "clips":
        cmd_clips(set(sys.argv[2:]))
    elif cmd == "checks":
        cmd_checks()
    else:
        raise SystemExit(__doc__)
