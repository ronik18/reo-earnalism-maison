#!/usr/bin/env python3
"""Draws the sample ink-sketch figure by code (polylines and Bezier curves, hand wobble, varying stroke width, hatching).

usage: python3 make_figure.py OUT.png [--seed N]
Numpy, Pillow and cv2 only. The figure is costume and posture: an achkan with a high collar, a white cap, a flower in the
buttonhole, one hand behind the back. The face is deliberately a few loose strokes; no eyes, no likeness.
"""
import argparse
import numpy as np, cv2
from PIL import Image

W, H = 1600, 2800
canvas = np.zeros((H, W), np.uint8)
rng = np.random.default_rng(11)


def catmull(P, closed=False):
    """Piecewise cubic Bezier through the points P (Catmull-Rom converted to Bezier control points), sampled densely."""
    P = np.asarray(P, np.float64)
    Q = np.vstack([P[0], P, P[-1]])
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
        c1, c2 = p1 + (p2 - p0) / 6, p2 - (p3 - p1) / 6
        n = max(6, int(np.hypot(*(p2 - p1)) / 5))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append((1 - t) ** 3 * p1 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * p2)
    out.append(P[-1:])
    return np.vstack(out)


def stroke(P, w=11.0, amp=2.5, ink=255, passes=1, ti=0.12, to=0.3, target=None):
    """One pen stroke: wobble along its normal, pressure from thin to full to thin, optional loose second pass."""
    cv = canvas if target is None else target
    P = warp(np.asarray(P, np.float64))
    for k in range(passes):
        pts = catmull(P)
        if k:
            a, b = int(len(pts) * rng.uniform(0.04, 0.15)), int(len(pts) * rng.uniform(0.7, 0.92))
            pts = pts[a:max(b, a + 8)]
        seg = np.hypot(*np.diff(pts, axis=0).T)
        s = np.concatenate([[0], np.cumsum(seg)])
        t = s / max(s[-1], 1)
        tan = np.gradient(pts, axis=0)
        tan /= np.maximum(np.hypot(*tan.T)[:, None], 1e-6)
        nrm = np.stack([-tan[:, 1], tan[:, 0]], 1)
        ph = rng.uniform(0, 6.3, 3)
        d = amp * (0.6 * np.sin(s / 160 + ph[0]) + 0.4 * np.sin(s / 41 + ph[1])) * (1 + 1.2 * k)
        pts = pts + nrm * (d + (k * rng.uniform(-5, 5)))[:, None]
        ramp = np.minimum(1, np.minimum(t / max(ti, 1e-3), (1 - t) / max(to, 1e-3)))
        wd = (w if not k else w * 0.45) * (0.4 + 0.6 * ramp ** 0.6) * (0.92 + 0.08 * np.sin(s / 23 + ph[2]))
        wd = np.maximum(wd, 1.6)
        poly = np.vstack([pts + nrm * wd[:, None] / 2, (pts - nrm * wd[:, None] / 2)[::-1]])
        cv2.fillPoly(cv, [np.round(poly * 16).astype(np.int32)], int(ink if not k else ink * 0.65), cv2.LINE_AA, 4)


def head(P, **kw):
    """Head and collar strokes, enlarged a little about the base of the collar (the cap, profile and ear stay in proportion)."""
    P = np.asarray(P, np.float64)
    stroke((P - (800, 614)) * 1.18 + (800, 614), **kw)


def warp(P):
    """A gentle posture: head forward, hips pushed a touch back (so the standing figure is not a plumb line)."""
    P = P.copy()
    y = P[:, 1]
    P[:, 0] += -78 * np.clip((2650 - y) / 2480, 0, 1) ** 2.2 + 30 * np.sin(np.pi * np.clip((y - 900) / 1500, 0, 1))
    return P


def hatch(poly, angle, gap, w=5.0, ink=210, jitter=6, cover=(0.0, 0.14)):
    """Parallel loose strokes inside a polygon; each one stops short of the polygon edge by a random amount."""
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.array(poly, np.int32)], 1)
    ys, xs = np.nonzero(m)
    cx, cy = xs.mean(), ys.mean()
    a = np.deg2rad(angle)
    u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    R = np.hypot(xs.max() - xs.min(), ys.max() - ys.min())
    for off in np.arange(-R / 2, R / 2, gap):
        off += rng.uniform(-jitter, jitter)
        t = np.arange(-R / 2, R / 2, 4.0)
        pts = np.array([cx, cy]) + v * off + u * t[:, None]
        ok = (pts[:, 0] >= 0) & (pts[:, 0] < W) & (pts[:, 1] >= 0) & (pts[:, 1] < H)
        ok[ok] = m[pts[ok, 1].astype(int), pts[ok, 0].astype(int)] > 0
        if ok.sum() < 6:
            continue
        i0, i1 = np.nonzero(ok)[0][[0, -1]]
        n = i1 - i0
        i0, i1 = i0 + int(n * rng.uniform(*cover)), i1 - int(n * rng.uniform(*cover))
        if i1 - i0 < 4:
            continue
        p0, p1 = pts[i0], pts[i1]
        mid = (p0 + p1) / 2 + v * rng.uniform(-4, 4)
        stroke([p0, mid, p1], w=w * rng.uniform(0.8, 1.2), amp=1.2, ink=ink + int(rng.integers(-25, 25)), ti=0.3, to=0.35)


def circle(c, r, w=5.0, turns=1.0, ink=255, a0=0.0):
    t = np.linspace(a0, a0 + 2 * np.pi * turns, int(14 * turns) + 3)
    stroke(np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t)], 1), w=w, amp=0.6, ink=ink, ti=0.1, to=0.1)


def figure():
    # ---- head: a soft folded cap, a hint of profile turned to the left, an ear, a few hair strokes; no eye, no likeness
    head([(694, 332), (686, 294), (700, 248), (716, 204), (772, 226), (842, 238), (908, 222), (940, 198)], w=13, passes=2)
    head([(940, 198), (960, 250), (958, 304), (946, 344)], w=13)
    head([(696, 309), (772, 299), (862, 305), (956, 313)], w=8)                                          # folded brim
    head([(694, 332), (780, 324), (870, 330), (946, 344)], w=9)
    head([(742, 234), (800, 276), (876, 282), (930, 238)], w=5, ink=165)                                 # crease of the crown
    head([(804, 248), (810, 296)], w=4, ink=150)
    head([(704, 336), (692, 358), (684, 376), (652, 428), (672, 440)], w=9, amp=1.6, ti=0.05, to=0.05)  # brow, nose
    head([(678, 460), (684, 494), (696, 518), (736, 534)], w=8, amp=1.6)                                 # lip, chin
    head([(690, 360), (714, 356)], w=8, amp=1.0)                                                         # brow only
    head([(672, 474), (688, 476)], w=5, amp=0.8)
    head([(732, 424), (746, 480)], w=4, ink=130, amp=1.0)                                                # cheek hint
    head([(772, 526), (812, 496), (836, 460)], w=6, ink=190)                                             # jaw, left unfinished
    head([(812, 400), (840, 394), (850, 422), (838, 454), (822, 452)], w=7, amp=1.0)                     # ear
    head([(946, 344), (942, 410), (904, 480), (860, 534)], w=8, passes=2)                                # back of head, nape
    for y in (362, 384, 406):
        head([(906, y), (924, y + 14)], w=4, ink=190, amp=0.8)
    # ---- high standing collar
    head([(704, 548), (780, 556), (856, 530)], w=9)
    head([(706, 548), (710, 614)], w=9)
    head([(710, 614), (800, 622), (900, 606)], w=9)
    head([(856, 530), (884, 560), (902, 606)], w=9)
    head([(770, 532), (774, 552)], w=5, amp=0.8)
    # ---- coat: heavy outer contours, a sloping shoulder, a long narrow skirt, placket and buttons
    stroke([(694, 616), (664, 664), (640, 760), (632, 880), (644, 1040), (672, 1200), (668, 1360), (642, 1560), (622, 1760), (610, 2000)],
           w=18, passes=2, ti=0.04, to=0.12)
    stroke([(918, 608), (968, 630), (1006, 690), (1016, 810), (1002, 960), (978, 1120), (970, 1300), (984, 1500), (1000, 1750), (1010, 2000)],
           w=18, passes=2, ti=0.04, to=0.12)
    stroke([(694, 618), (748, 628), (800, 656)], w=8, ink=215)                                           # shoulder slope
    stroke([(610, 2000), (730, 2020), (850, 2008), (950, 2022), (1010, 2008)], w=13, passes=2)
    stroke([(630, 1966), (740, 1986), (850, 1972)], w=5, ink=170)
    px = [(694, 620), (692, 700), (684, 900), (678, 1100), (672, 1300), (664, 1500), (658, 1750), (650, 2000)]
    stroke(px, w=7, amp=2.0, ti=0.05, to=0.05)
    ys = [q[1] for q in px]
    for y in range(722, 1760, 140):
        x = np.interp(y, ys, [q[0] for q in px]) + 14
        circle((x, y), 11 + rng.uniform(-1, 1), w=5, turns=1.1, a0=rng.uniform(0, 6))
        circle((x, y), 2, w=3, turns=1.0)
    # ---- flower in the buttonhole (left chest)
    th = np.linspace(0, 4.6 * np.pi, 40)
    r = 3 + 26 * th / th[-1]
    stroke(np.stack([740 + r * np.cos(th), 812 + r * np.sin(th)], 1), w=7, amp=0.6, ti=0.05, to=0.1)
    stroke([(712, 808), (719, 780), (750, 772), (768, 794)], w=6, amp=0.8)
    stroke([(744, 842), (736, 874), (724, 906)], w=6, amp=1.0)
    stroke([(732, 872), (756, 862), (768, 870)], w=5, amp=0.6)
    stroke([(736, 882), (714, 874), (702, 882)], w=5, amp=0.6)
    # ---- near sleeve (light front edge, heavy fold under the arm) and the hand hanging at the side
    stroke([(800, 662), (796, 800), (792, 1000), (796, 1200), (810, 1400), (818, 1500)], w=8, ink=225)
    stroke([(960, 690), (956, 850), (938, 1050), (924, 1250), (910, 1400), (902, 1500)], w=16, passes=2, ti=0.06)
    stroke([(800, 662), (852, 638), (920, 646), (968, 690)], w=11, ink=235)
    stroke([(818, 1502), (862, 1514), (902, 1502)], w=9)
    stroke([(816, 1470), (862, 1482), (906, 1470)], w=4, ink=170)
    stroke([(898, 1504), (910, 1580), (914, 1660), (898, 1714)], w=9)
    stroke([(828, 1504), (824, 1560), (834, 1650), (856, 1714)], w=8)
    stroke([(856, 1714), (880, 1722), (898, 1714)], w=7)
    stroke([(828, 1566), (852, 1624), (846, 1664)], w=6)
    for x in (866, 882):
        stroke([(x, 1640), (x + 2, 1716)], w=4, ink=170, amp=0.8)
    stroke([(866, 1010), (876, 1120), (902, 1230)], w=4, ink=130)                                        # sleeve folds
    stroke([(846, 1100), (832, 1180)], w=4, ink=130)
    # ---- far hand behind the back: a small fist at the lower back, the elbow only just showing
    stroke([(990, 1130), (1020, 1170), (1036, 1230), (1026, 1284), (994, 1318)], w=12, passes=2)
    stroke([(996, 1304), (1026, 1290)], w=6, ink=190)
    stroke([(990, 1324), (1022, 1326), (1044, 1352), (1030, 1386), (992, 1380)], w=9)
    for q in ((1010, 1342, 1036, 1350), (1008, 1362, 1034, 1370)):
        stroke([(q[0], q[1]), (q[2], q[3])], w=4, ink=180, amp=0.7)
    # ---- coat drapes
    for pts in ([(700, 1500), (692, 1700), (688, 1960)], [(765, 1560), (772, 1760), (776, 2008)],
                [(940, 1600), (950, 1800), (966, 2018)], [(655, 1160), (705, 1260), (722, 1330)]):
        stroke(pts, w=4, ink=140)
    stroke([(600, 652), (820, 646), (1050, 640)], w=3, ink=95, amp=3.0, ti=0.4, to=0.4)                  # loose guide lines
    stroke([(612, 1262), (850, 1256)], w=3, ink=90, amp=3.0, ti=0.4, to=0.5)
    # ---- narrow trousers (near knee relaxed and bent forward) and pointed slippers
    stroke([(655, 2012), (626, 2110), (600, 2250), (618, 2380), (650, 2470), (668, 2545)], w=13, passes=2)
    stroke([(790, 2016), (764, 2160), (744, 2300), (746, 2420), (758, 2545)], w=9)
    stroke([(940, 2022), (930, 2200), (915, 2400), (900, 2552)], w=14, passes=2)
    stroke([(826, 2030), (820, 2200), (812, 2400), (808, 2554)], w=6, ink=200)
    stroke([(608, 2205), (648, 2236), (700, 2230)], w=4, ink=150, amp=1.0)                               # knee crease
    for y in (2450, 2490, 2530):
        stroke([(652 + (y - 2450) * 0.2, y), (702, y + 14), (754, y + 6)], w=4, ink=150, amp=1.0)
    stroke([(668, 2545), (655, 2585), (590, 2614), (520, 2634), (468, 2634)], w=11)                      # near shoe
    stroke([(468, 2638), (510, 2668), (620, 2674), (735, 2670), (752, 2640), (758, 2545)], w=11)
    stroke([(808, 2556), (800, 2606), (790, 2636), (778, 2650)], w=9)                                    # far shoe
    stroke([(778, 2652), (810, 2674), (950, 2674), (962, 2640), (900, 2552)], w=9)
    for y, x0, x1 in ((2700, 440, 960), (2716, 540, 1010), (2690, 760, 1040)):
        stroke([(x0, y), ((x0 + x1) / 2, y + 6), (x1, y + 2)], w=5, ink=150, amp=2.0)
    # ---- a few loose hatching strokes on the shadow side
    hatch([(962, 700), (1008, 700), (1000, 1000), (972, 1300), (1000, 1750), (1010, 2000), (950, 2000), (905, 1500), (936, 1100)], -62, 27, w=4.5, cover=(0.02, 0.25))
    hatch([(776, 770), (800, 770), (800, 1420), (782, 1420)], -62, 32, w=4, ink=180)
    hatch([(994, 1150), (1022, 1190), (1026, 1260), (992, 1306)], -62, 15, w=4)
    hatch([(622, 1880), (700, 1880), (700, 1995), (612, 1995)], -62, 30, w=4, ink=170)
    hatch([(850, 2060), (925, 2060), (900, 2540), (846, 2540)], -62, 26, w=4, ink=180)
    hatch([(870, 556), (884, 560), (900, 604), (860, 604)], -62, 14, w=4, ink=190)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args(argv)
    global rng
    rng = np.random.default_rng(a.seed)
    figure()
    ink = np.array([22, 28, 46], np.float32)
    k = canvas.astype(np.float32)[..., None] / 255
    Image.fromarray(np.clip(255 - k * (255 - ink), 0, 255).astype(np.uint8)).save(a.out)
    print(a.out)


if __name__ == "__main__":
    main()
