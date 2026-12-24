#!/usr/bin/env python3
"""Free edits of the six Kabuliwala background plates that needed them (24 Dec 2026).

    python3 review/plates-20261224/fix_plates.py . [plate-key ...]

Run from the title root. Writes <key>--v1.png and record.json beside this file. Every edit is drawn or filled from
the picture's own pixels; no model, no GPU, no paid call. Coordinates are source pixels of the 1328x1328 candidate.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(__file__).resolve().parent
RD = "sheets/sheets-kabuliwala-redo-20261215-l3of5/"
OLD = "sheets/sheets-kabuliwala-20261215-l4of5/"

SOURCES = {
    "plate-street-door-day": [RD + "plate-street-door-day--c1.png"],
    "plate-lane-day": [RD + "plate-lane-day--c2.png"],
    # built from the fixed lane-day picture above; the winter candidate is only the recorded source of the touchup
    "plate-lane-winter": [RD + "plate-lane-day--c2.png"],
    "plate-wedding-courtyard-day": [OLD + "plate-wedding-courtyard-day--c2.png"],
    "plate-gate-platform-dawn": [OLD + "plate-gate-platform-dawn--c2.png"],
}


def load(rel):
    return np.array(Image.open(ROOT / rel).convert("RGB"))


def polys(shape, pts_list):
    m = np.zeros(shape[:2], np.uint8)
    for pts in pts_list:
        cv2.fillPoly(m, [np.int32(pts)], 255, cv2.LINE_8)
    return m


def lines(shape, paths, width):
    m = np.zeros(shape[:2], np.uint8)
    for path in paths:
        cv2.polylines(m, [np.int32(path)], False, 255, width, cv2.LINE_8)
    return m


def dark_lines(img, region, thr=3, size=11):
    """The thin dark strokes (wires) inside `region`."""
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size)))
    m = ((bh > thr) & (region > 0)).astype(np.uint8) * 255
    return cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=1) & region


def fill(img, mask, radius=4):
    return cv2.inpaint(img, mask, radius, cv2.INPAINT_TELEA)


def wires(img, paths, width=12, thr=2, size=9):
    """Lift out the thin strokes found along each traced path with a median filter, which drops a line thinner than
    half its window and keeps the edges of roofs and walls."""
    corridor = lines(img.shape, paths, width)
    seen = dark_lines(img, corridor, thr, 9)
    m = (cv2.dilate(seen, np.ones((3, 3), np.uint8)) > 0) & (cv2.dilate(corridor, np.ones((3, 3), np.uint8)) > 0)
    out = img.copy()
    out[m] = cv2.medianBlur(cv2.medianBlur(img, size), size)[m]
    return out


def street_door():
    img = load(SOURCES["plate-street-door-day"][0])
    img = wires(img, [
        # right sky
        [(1162, 259), (1200, 246), (1250, 224), (1290, 201), (1328, 175)],
        [(1162, 263), (1200, 253), (1250, 233), (1290, 212), (1328, 191)],
        # left sky
        [(80, 591), (100, 593), (130, 605), (172, 609), (202, 603)],
        [(85, 607), (120, 613), (165, 619)],
        [(80, 645), (103, 651), (140, 644), (172, 629)],
        [(50, 671), (80, 670), (108, 662), (150, 640), (195, 615)],
        [(103, 672), (140, 692), (148, 696)],
    ], 12, 1)
    img = wires(img, [
        # across the green house
        [(1150, 262), (1138, 247), (1146, 275)],
        [(1142, 268), (1090, 318), (1035, 365), (1020, 430), (1004, 510)],
        [(1149, 265), (1138, 340), (1121, 410), (1102, 460)],
    ], 10, 1)
    img = wires(img, [
        # on the right-hand house
        [(1272, 418), (1250, 475), (1230, 515), (1200, 555), (1168, 592)],
    ], 12, 2)
    # the light wire across the right-hand house is brighter than its wall: fill the traced line itself
    light = lines(img.shape, [[(1167, 566), (1190, 572), (1215, 577), (1250, 579), (1290, 575), (1328, 567)]], 7) > 0
    img[light] = cv2.medianBlur(cv2.medianBlur(img, 11), 11)[light]
    # a faint shadow of the two right-hand wires: repaint that band from a smooth fit of the clean sky around it
    band = lines(img.shape, [[(1161, 262), (1200, 248), (1250, 227), (1332, 176)],
                             [(1161, 268), (1200, 256), (1250, 236), (1332, 193)]], 23) > 0
    box = np.zeros(band.shape, bool)
    box[168:330, 1161:1328] = True
    sky = box & ~band & (img[..., 2].astype(int) - img[..., 0].astype(int) > 40)
    ys, xs = np.nonzero(sky)
    terms = lambda x, y: np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], 1)
    coef = np.linalg.lstsq(terms((xs - 1244) / 84, (ys - 249) / 81), img[ys, xs].astype(np.float64), rcond=None)[0]
    ys, xs = np.nonzero(band & box)
    img[ys, xs] = np.uint8(np.clip(terms((xs - 1244) / 84, (ys - 249) / 81) @ coef, 0, 255) + 0.5)
    # the hook where the wires met the pillar: the same stretch of pillar edge from just below it
    img[238:280, 1128:1160] = img[282:324, 1128:1160].copy()
    # the bundle on the left wall, and the pair on the right wall of the side lane
    return wires(img, [
        [(0, 530), (7, 550), (13, 573), (22, 597), (37, 627), (41, 645)],
        [(0, 543), (7, 563), (10, 587), (17, 610), (23, 623), (33, 635), (45, 645), (58, 653), (67, 667)],
        [(0, 560), (7, 583), (9, 600), (13, 620), (18, 640), (25, 660), (32, 678), (40, 700)],
        [(0, 607), (5, 627), (10, 647), (20, 667), (28, 687), (36, 705)],
        [(42, 530), (40, 580), (38, 630), (35, 663), (30, 697)],
        [(42, 668), (60, 671), (80, 670)],
        [(47, 668), (63, 695), (73, 713)],
        [(226, 702), (250, 655), (283, 603)],
        [(228, 690), (255, 640), (283, 592)],
    ], 8, 2)


def lane_day():
    img = load(SOURCES["plate-lane-day"][0])
    return wires(img, [
        [(716, 580), (757, 596), (790, 606), (815, 612), (858, 611), (866, 610)],
        [(721, 602), (752, 613), (785, 619), (815, 622), (866, 627)],
        [(745, 659), (780, 652), (815, 639), (848, 622), (866, 613)],
        [(757, 694), (790, 691), (815, 685), (855, 667), (866, 660)],
        [(760, 704), (795, 697), (830, 688), (865, 662), (868, 660)],
        [(767, 709), (800, 706), (830, 695), (852, 677), (866, 668)],
        [(772, 716), (802, 714), (830, 702), (850, 690)],
    ], 11, 1)


def lane_winter():
    """The same lane on a winter morning: a pale sky with a low sun, cooler muted colour and haze down the lane."""
    img = lane_day().astype(np.float32)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    blue = ((b - r > 28) & (b > 185)).astype(np.uint8)
    _, labels = cv2.connectedComponents(blue)
    top = np.unique(labels[0][blue[0] > 0])
    sky = cv2.GaussianBlur(np.isin(labels, top).astype(np.float32), (0, 0), 0.8)[..., None]
    h, w = sky.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # town: less colour, a cool cast, softer contrast
    grey = (img @ np.float32([0.299, 0.587, 0.114]))[..., None]
    town = grey + (img - grey) * 0.62
    town = town * np.float32([0.84, 0.88, 0.97]) + np.float32([10, 14, 22])
    # sky: pale grey-blue above, a faint warmth towards the roofs
    t = np.clip(yy / 760, 0, 1)[..., None]
    air = np.float32([150, 172, 197]) * (1 - t) + np.float32([226, 220, 208]) * t
    out = town * (1 - sky) + air * sky
    # a low, weak sun in the gap above the lane
    d = np.hypot(xx - 792, yy - 505)[..., None]
    out += sky * np.exp(-((d / 110) ** 2)) * np.float32([30, 24, 10])
    disc = np.clip((34 - d) / 3, 0, 1) * sky
    out = out * (1 - disc) + np.float32([250, 236, 201]) * disc
    # haze thickening towards the far end of the lane
    fog = 0.66 * np.exp(-(((xx - 790) / 230) ** 2 + ((yy - 800) / 235) ** 2))[..., None] * (1 - disc)
    out = out * (1 - fog) + np.float32([190, 199, 212]) * fog
    return np.uint8(np.clip(out, 0, 255) + 0.5)


def leaf(img, base, tip, width, rgb):
    """One flat mango leaf from `base` to `tip`, with its own dark outline and midrib, drawn at 4x."""
    base, tip = np.float32(base), np.float32(tip)
    axis = tip - base
    n = np.float32([-axis[1], axis[0]]) / np.linalg.norm(axis)
    t = np.linspace(0, 1, 40)[:, None]
    half = width / 2 * np.sin(np.pi * t ** 0.85) ** 0.9
    mid = base + axis * t + n * (width * 0.14 * np.sin(np.pi * t))
    outline = np.concatenate([mid + n * half, (mid - n * half)[::-1]])
    lo = np.floor(outline.min(0) - 4).astype(int)
    hi = np.ceil(outline.max(0) + 4).astype(int)
    box = img[lo[1]:hi[1], lo[0]:hi[0]]
    big = cv2.resize(box, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    pts = np.int32((outline - lo) * 4)
    cv2.fillPoly(big, [pts], [int(c) for c in rgb], cv2.LINE_AA)
    shade = np.int32((np.concatenate([mid, (mid - n * half)[::-1]]) - lo) * 4)
    cv2.fillPoly(big, [shade], [int(c * 0.82) for c in rgb], cv2.LINE_AA)
    cv2.polylines(big, [pts], True, (30, 32, 18), 8, cv2.LINE_AA)
    cv2.polylines(big, [np.int32((mid[3:-6] - lo) * 4)], False, (44, 52, 24), 4, cv2.LINE_AA)
    img[lo[1]:hi[1], lo[0]:hi[0]] = cv2.resize(big, (box.shape[1], box.shape[0]), interpolation=cv2.INTER_AREA)


def fill_rows(img, mask, split=None):
    """Fill each masked row from the clean pixel beside it; with `split`, each side of that column from its own side,
    so an upright wall edge stays sharp."""
    out = img.copy()
    for y in np.nonzero(mask.any(1))[0]:
        xs = np.nonzero(mask[y])[0]
        left, right = xs.min() - 2, xs.max() + 2
        for x in xs:
            if split is not None and left < split < right:
                out[y, x] = img[y, left if x < split else right]
            else:
                f = (x - left) / max(right - left, 1)
                out[y, x] = np.uint8(img[y, left] * (1 - f) + img[y, right] * f + 0.5)
    return out


def mango_leaves(img, fruit, split=None, colours=((82, 99, 42), (99, 112, 44)), paint=False):
    """Replace hanging mangoes, each (cx, cy, rx, ry), with a pair of leaves from the same stem. With `paint`, what
    is behind them is filled from all around (for wood), not row by row."""
    for cx, cy, rx, ry in fruit:
        m = np.zeros(img.shape[:2], np.uint8)
        cv2.ellipse(m, (cx, cy), (rx + 4, ry + 4), 0, 0, 360, 255, -1)
        img = fill(img, m, 6) if paint else fill_rows(img, m > 0, split)
    for k, (cx, cy, rx, ry) in enumerate(fruit):
        top = (cx, cy - ry - 3)
        leaf(img, top, (cx - rx * 1.1, cy + ry * 0.75), rx * 1.25, colours[k % 2])
        leaf(img, top, (cx + rx * 0.9, cy + ry * 1.0), rx * 1.2, colours[(k + 1) % 2])
        cv2.line(img, (cx, cy - ry - 9), top, (48, 40, 22), 2, cv2.LINE_AA)
    return img


def snuff(img, flames, ry=12, rx=6):
    """Put out each candle flame (x, y = middle of the flame): take off its warm halo, paint the flame out from
    what is around it and leave a wick on the candle."""
    f = img.astype(np.float32)
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]].astype(np.float32)
    lum = f @ np.float32([0.299, 0.587, 0.114])
    glow, floor = np.zeros_like(f), np.full_like(f, 255)
    for x, y in flames:
        d = np.hypot(xx - x, yy - y)
        near, far = (d > 11) & (d < 19) & (lum < 130), (d > 40) & (d < 55) & (lum < 130)
        if near.sum() > 20 and far.sum() > 20:
            base = np.median(f[far], 0)
            amp = np.clip(np.median(f[near], 0) - base, 0, 90)
            glow = np.maximum(glow, amp * np.exp(-((d / 29.0) ** 2))[..., None] * 1.5)
            floor = np.where((d < 60)[..., None], np.minimum(floor, base), floor)
    # never darker than the unlit wall around: no dark ring where the halo was
    img = np.uint8(np.clip(np.maximum(f - glow, np.minimum(f, floor)), 0, 255) + 0.5)
    m = np.zeros(img.shape[:2], np.uint8)
    for x, y in flames:
        cv2.ellipse(m, (x, y), (rx, ry), 0, 0, 360, 255, -1)
    img = fill(img, m, 5)
    for x, y in flames:
        cv2.line(img, (x, y + ry - 4), (x + 1, y + ry), (52, 40, 30), 2, cv2.LINE_AA)
    return img


def wedding():
    img = load(SOURCES["plate-wedding-courtyard-day"][0])
    img = snuff(img, [(460, 571), (478, 581), (522, 586), (542, 576), (718, 595), (736, 611), (756, 584),
                      (803, 585), (835, 598), (962, 618), (977, 623), (1011, 624), (1026, 615)])
    img = mango_leaves(img, [(525, 722, 14, 23), (529, 782, 17, 27), (528, 844, 17, 28)], split=534)
    return mango_leaves(img, [(715, 742, 13, 21), (717, 787, 11, 17), (719, 839, 15, 25)], split=699)


def pillar(img, rows, bottom, xs):
    """Carry a jamb and the wall beside it straight down over `bottom` rows from their own clean stretch `rows`, so
    the upright grain and edges continue and the candle's warm light goes with the candle."""
    y0, y1 = bottom
    strip = np.median(img[rows[0]:rows[1], xs[0]:xs[1]].astype(np.float32), 0)
    side = np.minimum(np.arange(xs[1] - xs[0]), np.arange(xs[1] - xs[0])[::-1])
    for y in range(y0, y1):
        a = (min((y - y0) / 60, 1) * np.clip(side / 14, 0, 1))[:, None]
        img[y, xs[0]:xs[1]] = np.uint8(img[y, xs[0]:xs[1]] * (1 - a) + strip * a + 0.5)


def cover_with_leaves(img, fruit, colours):
    """Cover hanging mangoes, each (cx, cy, rx, ry), with two broad leaves from the same stem. Any orange or yellow
    of the fruit that still shows is filled from beside it."""
    for k, (cx, cy, rx, ry) in enumerate(fruit):
        top = (cx, cy - ry - 4)
        leaf(img, top, (cx - rx * 0.6, cy + ry * 1.38), rx * 1.95, colours[k % 2])
        leaf(img, top, (cx + rx * 0.55, cy + ry * 1.28), rx * 1.85, colours[(k + 1) % 2])
        cv2.line(img, (cx, cy - ry - 11), top, (48, 40, 22), 2, cv2.LINE_AA)
    m = np.zeros(img.shape[:2], np.uint8)
    for cx, cy, rx, ry in fruit:
        cv2.ellipse(m, (cx, cy), (rx + 3, ry + 3), 0, 0, 360, 255, -1)
    r, g, b = [img[..., i].astype(int) for i in range(3)]
    left = ((r > 105) & (b < 85) & (r - b > 55) & (m > 0)).astype(np.uint8) * 255
    return fill(img, cv2.dilate(left, np.ones((3, 3), np.uint8)), 4)


def unwarm(img, xs, ys, rows, foot=1):
    """Take a gone candle's warm cast off a wall: each column is brought back to its own unlit colour from `rows`,
    keeping its grain and drawn lines. The edges of the box are feathered (`foot` rows at the bottom)."""
    x0, x1 = xs
    y0, y1 = ys
    ref = cv2.GaussianBlur(np.median(img[rows[0]:rows[1], x0:x1].astype(np.float32), 0)[None], (1, 1), 0)[0]
    low = cv2.blur(img[y0 - 30:y1 + 30, x0:x1].astype(np.float32), (1, 41))[30:30 + y1 - y0]
    gain = np.clip(ref[None] / np.maximum(low, 1.0), 0.45, 1.5)
    side = np.minimum(np.arange(x1 - x0), np.arange(x1 - x0)[::-1])
    a = np.clip(side / 8, 0, 1)[None, :, None] * (np.clip(np.arange(y1 - y0) / 60, 0, 1)
                                                * np.clip(np.arange(y1 - y0)[::-1] / foot, 0, 1))[:, None, None]
    img[y0:y1, x0:x1] = np.uint8(np.clip(img[y0:y1, x0:x1] * (1 + (gain - 1) * a), 0, 255) + 0.5)


def gate():
    img = load(SOURCES["plate-gate-platform-dawn"][0])
    # the two candles: their halo, then the jamb behind them carried down, then the boards at the foot
    img = snuff(img, [(172, 893), (710, 851)], ry=22, rx=10)
    pillar(img, (722, 750), (750, 973), (96, 220))
    pillar(img, (722, 750), (750, 924), (668, 736))
    foot = polys(img.shape, [[(143, 973), (158, 966), (192, 963), (204, 972), (204, 983), (193, 987), (170, 989),
                              (146, 987)],
                             [(682, 920), (698, 916), (722, 917), (737, 924), (736, 929), (704, 930), (683, 926)]])
    img = fill(img, foot, 6)
    cv2.line(img, (132, 972), (219, 964), (74, 45, 33), 3, cv2.LINE_AA)
    cv2.line(img, (669, 922), (734, 924), (74, 45, 33), 3, cv2.LINE_AA)
    for xs, ys, foot in [((76, 219), (690, 962), 1), ((668, 736), (690, 916), 1), ((728, 850), (690, 935), 60)]:
        unwarm(img, xs, ys, (672, 700), foot)
    # each mango is covered by two broad leaves, so nothing behind it has to be rebuilt
    img = cover_with_leaves(img, [(211, 418, 19, 27), (222, 486, 14, 21), (223, 594, 17, 23)],
                            ((66, 74, 34), (88, 97, 39)))
    return cover_with_leaves(img, [(608, 460, 18, 27), (618, 514, 17, 26), (606, 559, 16, 24)],
                             ((89, 106, 44), (108, 122, 49)))


BUILD = {
    "plate-street-door-day": street_door,
    "plate-lane-day": lane_day,
    "plate-lane-winter": lane_winter,
    "plate-wedding-courtyard-day": wedding,
    "plate-gate-platform-dawn": gate,
}


def main(keys):
    path = OUT / "record.json"
    rec = json.loads(path.read_text()) if path.is_file() else {"pictures": {}}
    for key in keys or BUILD:
        img = BUILD[key]()
        dest = OUT / f"{key}--v1.png"
        Image.fromarray(img).save(dest)
        sha = hashlib.sha256(dest.read_bytes()).hexdigest()
        rec["pictures"][key] = {"sha256": sha, "sources": SOURCES[key], "size": [img.shape[1], img.shape[0]]}
        print(key, sha[:12])
    path.write_text(json.dumps(rec, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[2:])
