#!/usr/bin/env python3
"""Free hand composites of the five unfrozen Kabuliwala character sheets (plan: ../five-anchors-plan-20261224.md).

Usage: fix_five.py <title root> [key ...]. Reads each source candidate (hash-checked), writes <key>--v1.png beside this
file and record-v1.json. No model, no network: colour shifts, inpainting of small areas and drawn flat shapes."""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
SHEETS = "sheets/sheets-kabuliwala-redo{}/{}.png"
SOURCES = {
    "anchor-narrator-default": SHEETS.format("2-20261216-l2of4", "anchor-narrator-default--c3"),
    "anchor-narrator-later": SHEETS.format("2-20261216-l2of4", "anchor-narrator-default--c3"),
    "anchor-constables-default": SHEETS.format("-20261215-l2of5", "anchor-constables-default--c2"),
    "anchor-mini-bride": SHEETS.format("2-20261216-l1of4", "anchor-mini-bride--c1"),
    "anchor-rahamat-default": SHEETS.format("2-20261216-l1of4", "anchor-rahamat-default--c1"),
}
S = 4  # supersampling of drawn shapes


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def alpha(shape, polys=(), lines=()):
    """Antialiased coverage (0..1) of polygons and (points, width) lines given in picture pixels."""
    h, w = shape[:2]
    m = np.zeros((h * S, w * S), np.uint8)
    for p in polys:
        cv2.fillPoly(m, [np.round(np.array(p, float) * S).astype(np.int32)], 255, cv2.LINE_8)
    for pts, width in lines:
        cv2.polylines(m, [np.round(np.array(pts, float) * S).astype(np.int32)], False, 255,
                      max(1, int(round(width * S))), cv2.LINE_8)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def paint(img, a, rgb):
    bgr = np.array(rgb[::-1], np.float32)
    return np.round(img * (1 - a[..., None]) + bgr * a[..., None]).clip(0, 255).astype(np.uint8)


def smooth(pts, n=12, closed=True):
    """Catmull-Rom through the points."""
    p = np.array(pts, float)
    out = []
    count = len(p) if closed else len(p) - 1
    for i in range(count):
        p0, p1, p2, p3 = (p[(i + k - 1) % len(p)] if closed else p[min(max(i + k - 1, 0), len(p) - 1)]
                          for k in range(4))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(p[-1])
    return out


def narrator(img):
    """Remove the grey stubble cast from the lower face; replace the heavy moustache with a thin one."""
    b, g, r = (img[..., i].astype(np.float32) for i in range(3))
    face = alpha(img.shape, polys=[[(424, 290), (470, 285), (520, 310), (575, 290), (590, 350), (560, 400),
                                   (500, 410), (450, 390), (424, 350)]])
    skin = ((r - g) > 15) & ((r + g + b) / 3 > 60)
    w = np.clip((b / np.maximum(r, 1) - 0.54) / (0.66 - 0.54), 0, 1) * skin * face
    w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 0.8) * skin
    out = img.astype(np.float32) + w[..., None] * np.array([-13.0, -3.0, 18.0], np.float32)  # B, G, R
    out = np.round(out).clip(0, 255).astype(np.uint8)

    def pt(x, y):  # points measured on a 4x crop whose origin is (390, 130)
        return (390 + x / 4, 130 + y / 4)

    dark = (cv2.cvtColor(out, cv2.COLOR_BGR2GRAY) < 75).astype(np.uint8)
    box = np.zeros_like(dark)
    box[int(130 + 748 / 4):int(130 + 866 / 4), int(390 + 340 / 4):int(390 + 668 / 4)] = 1
    _, labels = cv2.connectedComponents(dark * box)
    main = np.bincount(labels[labels > 0]).argmax()
    old = cv2.dilate((labels == main).astype(np.uint8), np.ones((5, 5), np.uint8))
    soft = cv2.GaussianBlur(cv2.dilate(old, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0)
    out = paint(out, np.maximum(soft, old.astype(np.float32)), (186, 126, 101))  # flat skin; inpainting smeared the nostril
    thin = [pt(*p) for p in ((420, 842), (448, 808), (490, 792), (520, 801), (550, 792), (584, 808), (608, 840),
                             (578, 836), (548, 826), (520, 824), (488, 830), (452, 843))]
    return paint(out, alpha(out.shape, polys=[smooth(thin)]), (19, 15, 14))


def narrator_later(img):
    """The same man eight years on: the fixed narrator, with grey temples and a few fine age lines. `img` is the
    narrator-default source, so the two sheets share one face."""
    out = narrator(img)

    def pts(*p):  # 4x crop coordinates, origin (390, 130)
        return [(390 + x / 4, 130 + y / 4) for x, y in p]

    hair = cv2.GaussianBlur((cv2.cvtColor(out, cv2.COLOR_BGR2GRAY) < 55).astype(np.float32), (0, 0), 0.6)
    temples = alpha(out.shape, polys=[
        smooth(pts((-40, 500), (20, 455), (110, 448), (180, 436), (236, 440), (228, 530), (196, 625), (176, 704),
                   (146, 634), (80, 600), (-30, 596)), n=8),
        smooth(pts((640, 318), (704, 330), (752, 388), (776, 460), (760, 522), (718, 520), (696, 578), (682, 480),
                   (668, 392)), n=8)])
    temples = cv2.GaussianBlur(temples, (0, 0), 0.9)
    out = paint(out, hair * temples, (112, 108, 104))
    strands = [(smooth(pts(*line), closed=False), width) for line, width in (
        (((232, 448), (150, 456), (62, 520)), 1.6), (((228, 492), (160, 512), (92, 584)), 1.4),
        (((218, 540), (188, 572), (150, 626)), 1.3), (((205, 462), (118, 480), (22, 556)), 1.2),
        (((230, 438), (176, 420), (96, 436)), 1.0), (((652, 330), (706, 378), (724, 452)), 1.4),
        (((668, 318), (738, 376), (756, 468)), 1.2), (((646, 372), (680, 424), (692, 500)), 1.3),
        (((702, 432), (712, 482), (704, 540)), 1.0))]
    out = paint(out, alpha(out.shape, lines=strands) * hair, (158, 153, 147))
    lines = [(smooth(pts(*line), closed=False), width) for line, width in (
        (((478, 388), (535, 378), (592, 392)), 1.0), (((462, 416), (520, 406), (578, 416)), 0.9),
        (((312, 660), (352, 672), (398, 656)), 0.9), (((586, 660), (618, 670), (648, 652)), 0.9),
        (((424, 742), (402, 776), (392, 818)), 1.0), (((628, 736), (648, 766), (654, 806)), 1.0))]
    return paint(out, alpha(out.shape, lines=lines) * 0.75, (104, 64, 52))


def rahamat(img):
    """Mirrored, so the bag strap is on the canon shoulder; the chequered bag striped brown and ochre; wide off-white
    trousers over the bare shins."""
    out = cv2.flip(img, 1)
    hsv_b, hsv_g, hsv_r = (out[..., i].astype(np.int32) for i in range(3))
    cloth = ((hsv_b < 90) & (hsv_r > 72) & (hsv_r - hsv_b > 38)).astype(np.uint8)
    region = np.zeros(cloth.shape, np.uint8)
    region[828:1150, 120:445] = 1
    cloth = cv2.morphologyEx(cloth * region, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(cloth)
    main = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    contours, _ = cv2.findContours((labels == main).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    bag = np.zeros(cloth.shape, np.uint8)
    cv2.drawContours(bag, contours, -1, 1, cv2.FILLED)
    skin = ((hsv_b > 92) & (hsv_r - hsv_b > 60)).astype(np.uint8)
    pale = ((hsv_b > 150) & (hsv_g > 160)).astype(np.uint8)
    bag = bag & (1 - cv2.dilate(skin | pale, np.ones((3, 3), np.uint8)))

    h, w = out.shape[:2]  # the stripes are computed at S times the size and averaged down, so their edges are smooth
    yy, xx = (np.mgrid[0:h * S, 0:w * S].astype(np.float32) + 0.5) / S - 0.5
    across = np.clip((xx - 275) / 140, -1.2, 1.2)
    v = yy - 26 * (1 - across ** 2)  # bands sag with the belly of the bag
    band = np.floor(v / 27).astype(np.int32) % 2
    brown_bgr, ochre_bgr = np.array([34, 62, 118], np.float32), np.array([50, 140, 196], np.float32)
    fill = np.where(band[..., None] == 0, brown_bgr, ochre_bgr)
    edge = np.minimum(np.mod(v, 27), 27 - np.mod(v, 27))
    fill = np.where((edge < 1.2)[..., None], np.array([22, 38, 72], np.float32), fill)
    fine = np.abs(np.mod(v, 27) - 13.5) < 0.9
    fill = np.where((fine & (band == 1))[..., None], brown_bgr, fill)
    shade = 1 - 0.20 * np.clip((across - 0.45) / 0.55, 0, 1) - 0.14 * np.clip((yy - 1060) / 70, 0, 1)
    fill = cv2.resize((fill * shade[..., None]).astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
    a = cv2.GaussianBlur(bag.astype(np.float32), (0, 0), 0.6)[..., None]
    out = np.round(out * (1 - a) + fill * a).clip(0, 255).astype(np.uint8)
    near = cv2.dilate(bag, np.ones((9, 9), np.uint8)).astype(bool) & ~skin.astype(bool) & ~bag.astype(bool)
    b, g, r = (out[..., i].astype(np.int32) for i in range(3))
    out[near & (r > 150) & (g < 135) & (b < 85)] = (34, 62, 118)  # chequer colour left along the edges
    rim, _ = cv2.findContours(bag, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    line = alpha(out.shape, lines=[(list(c[:, 0].astype(float)) + [c[0, 0].astype(float)], 2.0) for c in rim])
    line *= 1 - cv2.dilate(skin | pale, np.ones((3, 3), np.uint8)).astype(np.float32)
    out = paint(out, line, (58, 30, 18))

    def pts(*q):  # 2x crop coordinates, origin (220, 1240), of the mirrored picture
        return [(220 + x / 2, 1240 + y / 2) for x, y in q]

    brown = (out[..., 2].astype(np.int32) - out[..., 0].astype(np.int32) > 25) & (out[..., 0] < 75) & (
        out[..., 2] < 190)
    keep = cv2.dilate(brown.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    keep[:1455, :] = 0  # sandal straps only
    hem = smooth(pts((222, 266), (270, 285), (320, 298), (365, 310), (430, 322), (500, 328), (560, 327), (608, 325),
                     (650, 319), (697, 312), (750, 295), (810, 264)), n=6, closed=False)  # measured on the picture
    below_hem = alpha(out.shape, polys=[hem + pts((810, 560), (222, 560))])
    legs = [smooth(pts(*leg), n=8) for leg in (
        ((250, 262), (398, 262), (404, 350), (404, 440), (340, 452), (260, 444), (254, 350)),
        ((580, 262), (722, 262), (728, 350), (738, 440), (666, 453), (584, 444), (580, 350)))]
    under = below_hem
    mask = alpha(out.shape, polys=legs) * under * (1 - keep)
    out = paint(out, mask, (222, 212, 200))
    lower = [(x, y + 14) for x, y in hem]
    out = paint(out, mask * alpha(out.shape, polys=[hem + lower[::-1]]), (188, 174, 162))
    edges = [(leg + leg[:1], 1.5) for leg in legs]
    folds = [(smooth(pts(*f), closed=False), 1.0) for f in (((318, 345), (312, 400), (322, 444)),
                                                            ((662, 350), (668, 402), (654, 446)))]
    out = paint(out, alpha(out.shape, lines=edges + folds) * under * (1 - keep), (138, 122, 108))
    out = paint(out, alpha(out.shape, lines=[(hem, 1.6)]) * cv2.dilate(mask.astype(np.float32), np.ones((3, 3))),
                (150, 136, 122))
    toes = [(smooth(line, closed=False), 1.3) for line in (
        ((308.2, 1509.5), (303.4, 1516.5), (299.4, 1525.0)), ((632.4, 1511.6), (636.6, 1519.0), (639.0, 1527.2)))]
    return paint(out, alpha(out.shape, lines=toes), (92, 44, 26))  # the fifth toe on each foot


def constables(img):
    """Both long staffs cut to a forearm-length baton (wall and paving rebuilt behind), the grey chin cast removed and
    both handlebar moustaches replaced with thin ones."""
    out = img.copy()
    h, w = out.shape[:2]
    staffs = (((108, 250), (117, 410), (128, 560), (135, 680), (150, 840), (157, 990), (167, 1140), (178, 1290),
               (183, 1362)),
              ((597, 250), (600, 345), (601, 430), (603, 500), (604, 575), (608, 660), (613, 815), (622, 985),
               (630, 1140), (638, 1300), (642, 1370)))
    for line, top, bottom in zip(staffs, (466, 466), (670, 664)):
        ys, xs = np.array([p[1] for p in line], float), np.array([p[0] for p in line], float)
        cx = lambda y: int(round(float(np.interp(y, ys, xs))))
        cap = [(y, x, img[y, x].copy()) for y in range(240, 270) for x in range(cx(y) - 22, cx(y) + 23)
               if np.abs(img[y, x].astype(int) - img[y, cx(y) - 24].astype(int)).sum() > 45]
        ground = np.zeros((h, w), np.uint8)
        for y in list(range(232, top)) + list(range(bottom, 1378)):
            c = cx(y)
            a, b = c - 23, c + 23
            if y < 1242:  # wall and its ledge run across: carry each row over
                t = np.linspace(0, 1, b - a + 1)[:, None]
                out[y, a:b + 1] = np.round((1 - t) * img[y, a - 1].astype(float) + t * img[y, b + 1]).astype(np.uint8)
            if y >= 1236:  # the blend keeps its edge pixels, so it starts inside the rows already cleared
                ground[y, c - 26:c + 27] = 1
        # paving: the same courses from beside the staff (so the joints still line up), seamlessly blended
        shoe = ((cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) < 45) & (np.arange(w)[None, :] > 658)
                & (np.arange(h)[:, None] > 1290))
        ground[cv2.dilate(shoe.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)] = 0
        base = out.copy()
        base[shoe] = np.roll(img, 72, axis=1)[shoe]  # or the shoe's black would bleed into the blend
        ys_, xs_ = np.nonzero(ground)
        centre = (int((xs_.min() + xs_.max() + 1) // 2), int((ys_.min() + ys_.max() + 1) // 2))
        blended = cv2.seamlessClone(np.roll(img, 72, axis=1), base, ground * 255, centre, cv2.NORMAL_CLONE)
        out[ground.astype(bool)] = blended[ground.astype(bool)]
        for y, x, pixel in cap:  # the staff's own cut end, moved down to the new top
            yy = y - 244 + top - 6
            out[yy, x - cx(y) + cx(yy + 4)] = pixel
        out = paint(out, alpha(out.shape, lines=[(smooth([(cx(bottom) - 15, bottom - 3), (cx(bottom), bottom + 2),
                                                          (cx(bottom) + 15, bottom - 3)], closed=False), 1.8)]),
                    (58, 52, 30))

    for face in (
        {"box": (268, 252, 396, 306), "outline": ((297, 262), (298.5, 276), (301, 290), (306.5, 302), (307.5, 312)),
         "lower": [(298, 272), (318, 267), (345, 266), (368, 263), (390, 258), (398, 270), (394, 292), (378, 307),
                   (355, 319), (332, 327), (315, 322), (307, 308), (301, 290)],
         "chin_line": ((325.5, 301), (331, 300.2), (337, 301)),
         "cheek": (383, 262), "mouth": ((317, 291.5), (329, 289.5), (344, 291)),
         "thin": ((309, 290), (317, 281.5), (327, 277), (333, 279), (340, 276.5), (350, 281), (357, 290.5),
                  (349, 288), (340, 285), (331, 284), (321, 287))},
        {"box": (704, 292, 822, 342), "outline": ((728.5, 296), (729, 312), (732, 326), (737, 340), (740, 350)),
         "lower": [(729, 306), (750, 303), (775, 304), (800, 296), (822, 288), (827, 306), (817, 332), (798, 349),
                   (772, 362), (750, 366), (740, 352), (733, 334), (729, 318)],
         "chin_line": ((755, 341.5), (762, 343), (769, 340.5)),
         "cheek": (805, 300), "mouth": ((744, 330), (757, 327.5), (773, 329)),
         "thin": ((739, 329), (747, 320), (756, 315.5), (762, 317.5), (769, 314.5), (779, 319.5), (787, 329),
                  (778, 326.5), (769, 323.5), (760, 322.5), (750, 325.5))},
    ):
        def mean(at):
            x, y = at
            return out[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3).astype(np.float32).mean(0)

        clean = mean(face["cheek"])
        gray = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY)
        dark = (gray < 60).astype(np.uint8)
        x0, y0, x1, y1 = face["box"]
        box = np.zeros_like(dark)
        box[y0:y1, x0:x1] = 1
        _, labels = cv2.connectedComponents(dark * box)
        main = np.bincount(labels[labels > 0]).argmax()
        old = cv2.dilate((labels == main).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        edge = list(face["outline"])
        (x_top, y_top), (x_end, y_end) = edge[0], edge[-1]
        inside = alpha(out.shape, polys=[[(x_top, y_top - 30)] + edge + [(x_end + 4, y_end + 9), (x_end + 22, y_end + 24),
                                          (x_end + 130, y_end + 24), (x_top + 130, y_top - 30)]]) > 0.5
        wall = out[int(edge[2][1]), 262 if x0 < 500 else 690].copy()
        out[old & ~inside] = wall
        # one smooth skin tone over the lower face (no chin cast, no patch), a little darker towards the jaw
        lines = cv2.dilate(((cv2.cvtColor(out, cv2.COLOR_BGR2GRAY) < 108) & ~old).astype(np.uint8),
                           np.ones((3, 3), np.uint8)).astype(bool)
        mask = alpha(out.shape, polys=[smooth(face["lower"], n=8)])
        mask = cv2.GaussianBlur(mask, (0, 0), 2.2)
        mask = np.maximum(mask, (old & inside).astype(np.float32)) * (~lines) * inside
        ys = np.arange(out.shape[0], dtype=np.float32)
        top, bottom = face["lower"][2][1], max(p[1] for p in face["lower"])
        down = np.clip((ys - top) / (bottom - top), 0, 1)[:, None, None]
        tone = clean[None, None, :] * (1 - 0.07 * down) * np.ones((1, out.shape[1], 1), np.float32)
        out = np.round(out * (1 - mask[..., None]) + tone * mask[..., None]).clip(0, 255).astype(np.uint8)
        out = paint(out, alpha(out.shape, lines=[(smooth(face["chin_line"], closed=False), 1.8)]), (112, 74, 58))
        out = paint(out, alpha(out.shape, lines=[(smooth(edge, closed=False), 1.7)]), (102, 66, 50))
        out = paint(out, alpha(out.shape, lines=[(smooth(face["mouth"], closed=False), 1.6)]), (96, 40, 38))
        out = paint(out, alpha(out.shape, polys=[smooth(face["thin"])]), (19, 15, 14))
    return out


def bride(img):
    """Dressed as the brief and the film's decorous framing ask: the blouse meets the sari at the waist, sleeves reach
    the bangles; the hairline pearls, two forehead dots and red dot become one row of tiny dots above the eyebrows."""
    out = img.copy()

    def mean(x, y):
        return out[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3).astype(np.float32).mean(0)

    def bgr(c):
        return (int(c[2]), int(c[1]), int(c[0]))

    band = alpha(out.shape, polys=[[(490, 226), (515, 172), (578, 122), (655, 106), (734, 122), (790, 170), (808, 208),
                                    (788, 216), (732, 152), (655, 138), (580, 152), (528, 196), (508, 226)]]) > 0.5
    pearls = ((out[..., 0] > 130) & (out[..., 2] > 160) & band).astype(np.uint8)
    out = cv2.inpaint(out, cv2.dilate(pearls, np.ones((7, 7), np.uint8)), 4, cv2.INPAINT_TELEA)
    for x, y, r, at in ((655, 178, 12, (655, 199)), (655, 221, 13, (633, 222)), (654, 250, 11, (633, 251))):
        skin = bgr(mean(*at))
        out = paint(out, cv2.GaussianBlur(alpha(out.shape, lines=[([(x, y), (x + 0.1, y)], 2 * r)]), (0, 0), 0.8), skin)
    row = smooth([(540, 270), (566, 254), (594, 244), (622, 233), (655, 226), (688, 233), (714, 244), (740, 253),
                  (763, 269)], n=40, closed=False)
    step, last, dots = 12.5, None, []
    for point in row:
        if last is None or np.hypot(*(point - last)) >= step:
            dots.append(([tuple(point), (point[0] + 0.1, point[1])], 6.2))
            last = point
    out = paint(out, alpha(out.shape, lines=dots), (250, 245, 236))

    def zoom(origin, *p):  # points measured on a 4x crop with this origin
        return [(origin[0] + x / 4, origin[1] + y / 4) for x, y in p]

    def lum(a):
        return cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32)

    def cloth(poly, rgb, light_at, keep_gold=True):
        """Paint the skin inside `poly` as red cloth, keeping the skin's own light and shade."""
        nonlocal out
        base = lum(out)
        light = float(np.median(base[light_at[1] - 3:light_at[1] + 4, light_at[0] - 3:light_at[0] + 4]))
        factor = cv2.GaussianBlur(np.clip(base / light, 0.72, 1.02), (0, 0), 1.5)
        b, g, r = (out[..., i].astype(np.int32) for i in range(3))
        skin_tone = np.where((g > 85) & (r > 130), factor, np.nan)  # lines take the tone around them
        known = np.nan_to_num(skin_tone, nan=0.0).astype(np.float32)
        weight = (~np.isnan(skin_tone)).astype(np.float32)
        factor = cv2.GaussianBlur(known, (0, 0), 4) / np.maximum(cv2.GaussianBlur(weight, (0, 0), 4), 1e-4)
        factor = np.clip(factor, 0.72, 1.02) ** 1.25
        a = alpha(out.shape, polys=[poly])
        if keep_gold:
            a = a * ~cv2.dilate(((g > 120) & (b < 95) & (r > 170)).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        fill = np.array(rgb[::-1], np.float32)[None, None, :] * factor[..., None]
        out = np.round(out * (1 - a[..., None]) + fill * a[..., None]).clip(0, 255).astype(np.uint8)

    waist = (640, 780)
    top = zoom(waist, (366, 262), (430, 252), (480, 232), (532, 206))
    fold = zoom(waist, (262, 578), (340, 560), (430, 520), (500, 478), (550, 436))
    low = zoom(waist, (164, 816), (250, 782), (360, 722), (470, 648), (566, 578), (598, 536), (606, 500))
    side = zoom(waist, (598, 430), (582, 392), (552, 366), (538, 360))
    edge_left = zoom(waist, (164, 816), (262, 578), (322, 418), (366, 262))
    blouse = tuple(int(c) for c in out[800, 765][::-1])
    sari = tuple(int(c) for c in out[1003, 700][::-1])
    cloth(top + side + fold[::-1] + edge_left[2:], blouse, (728, 860))
    cloth(fold + side[::-1][:0] + zoom(waist, (598, 430), (606, 500)) + low[::-1], sari, (728, 860))
    cloth(zoom(waist, (536, 340), (568, 348), (600, 378), (614, 440), (560, 446), (520, 430), (522, 366)), blouse, (728, 860))
    out = paint(out, alpha(out.shape, lines=[(smooth(fold + zoom(waist, (584, 420)), closed=False), 1.8)]),
                (112, 26, 32))
    out = paint(out, alpha(out.shape, lines=[(smooth(low[:5], closed=False), 1.3)]), (140, 34, 40))

    for origin, poly, edges, cuff, light_at in (
        ((390, 920),
         ((162, 362), (196, 262), (258, 180), (345, 126), (420, 102), (466, 104), (504, 228), (564, 418), (618, 590),
          (558, 603), (505, 641), (474, 692), (460, 748), (352, 614), (240, 462)),
         (((466, 104), (504, 228), (564, 418), (618, 590)), ((162, 362), (240, 462), (352, 614), (460, 748))),
         ((460, 748), (474, 692), (505, 641), (558, 603), (618, 590)), (502, 1010)),
        ((690, 940),
         ((384, 78), (446, 68), (526, 80), (606, 122), (668, 194), (710, 268), (716, 326), (644, 424), (504, 584),
          (404, 684), (336, 740), (310, 680), (272, 608), (226, 556), (192, 536), (250, 418), (310, 278)),
         (((716, 326), (644, 424), (504, 584), (404, 684), (326, 742)), ((384, 78), (310, 278), (250, 418), (188, 542))),
         ((192, 536), (226, 556), (272, 608), (310, 680), (336, 740)), (800, 1000)),
    ):
        tone = tuple(int(c) for c in img[930, 470][::-1]) if origin[0] == 390 else tuple(int(c) for c in img[945, 830][::-1])
        cloth(zoom(origin, *poly), tone, light_at)
        out = paint(out, alpha(out.shape, lines=[(zoom(origin, *e), 2.0) for e in edges]), (96, 18, 28))
        out = paint(out, alpha(out.shape, lines=[(smooth(zoom(origin, *cuff), closed=False), 2.0)]), (96, 18, 28))
    return out


FIXES = {"anchor-mini-bride": bride, "anchor-constables-default": constables, "anchor-rahamat-default": rahamat, "anchor-narrator-default": narrator, "anchor-narrator-later": narrator_later}


def main():
    root = Path(sys.argv[1]).resolve()
    keys = sys.argv[2:] or list(FIXES)
    record_path = HERE / "record-v1.json"
    record = json.loads(record_path.read_text()) if record_path.is_file() else {}
    for key in keys:
        src = root / SOURCES[key]
        img = cv2.imread(str(src), cv2.IMREAD_COLOR)
        out = FIXES[key](img)
        dst = HERE / f"{key}--v1.png"
        cv2.imwrite(str(dst), out)
        record[key] = {"source": SOURCES[key], "source_sha256": sha(src), "file": f"review/five-20261224/{dst.name}",
                       "sha256": sha(dst), "size": [out.shape[1], out.shape[0]]}
        print(key, record[key]["sha256"][:12])
    record_path.write_text(json.dumps(record, indent=1) + "\n")


if __name__ == "__main__":
    main()
