"""Scene 23 shot 12: the young man seen from behind. His slight smile and high quiff are painted out, and as her
question lands his head bows and his eyes lower. Painted from the shot's own still. No generator.
"""
import cv2
import numpy as np

from s14 import spline

SRC_REL = "stills/stills-ed96d9b7-c4of4/f01s023-12--c1.png"
SRC_SHA = "085da71f75b1aa6f484fcd2f6c9dc3c6f3abfea521a0918fd1a28f698bfb1632"
S = 2
SS = 3
INK = (10, 14, 26)


def pts_(p):
    return np.array(p, np.float64) * S


def cover(shape, pts, smooth=False):
    h, w = shape[:2]
    m = np.zeros((h * SS, w * SS), np.uint8)
    cv2.fillPoly(m, [np.round((spline(pts) if smooth else pts_(pts)) * SS).astype(np.int32)], 255)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def line(shape, pts, width, smooth=False):
    h, w = shape[:2]
    m = np.zeros((h * SS, w * SS), np.uint8)
    cv2.polylines(m, [np.round((spline(pts, closed=False) if smooth else pts_(pts)) * SS).astype(np.int32)], False, 255, max(1, int(round(width * S * SS))),
                  cv2.LINE_AA)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def over(img, colour, alpha):
    a = np.clip(alpha, 0, 1)[..., None]
    return img * (1 - a) + np.array(colour, np.float32) * a


# the head with the quiff cut down: everything of him above the collar
HAIR_TOP = [(584, 158), (590, 137), (606, 116), (628, 102), (652, 93), (680, 89), (706, 91), (727, 99), (741, 110),
            (744, 122), (736, 131), (724, 129)]
HEAD = [(586, 178)] + HAIR_TOP[:-1] + [(742, 141), (748, 151), (755, 156), (747, 168), (746, 180), (750, 190), (768, 212),
                                  (757, 219), (755, 228), (759, 236), (753, 241), (755, 247), (751, 256), (751, 270),
                                  (742, 283), (722, 283), (706, 270), (704, 286), (706, 300), (623, 300), (625, 282),
                                  (625, 262), (620, 242), (604, 218), (590, 196)]
EVERYTHING_OLD = [(578, 170), (582, 120), (600, 108), (615, 76), (640, 80), (660, 66), (700, 66), (725, 56),
                  (748, 58), (782, 90), (786, 125), (770, 134), (750, 140), (762, 156), (752, 172), (772, 212),
                  (762, 224), (762, 244), (754, 260), (754, 276), (740, 287), (718, 286), (710, 278), (710, 288),
                  (625, 290), (624, 262), (606, 230), (586, 200)]
PIVOT = (668.0, 282.0)
BOW_DEGREES = 11.0


def build(src):
    big = np.clip(cv2.resize(src.astype(np.float32), None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC), 0, 255)
    shp = big.shape
    h, w = shp[:2]
    # the collar and coat, which stay in front of the neck
    coat = cover(shp, [(520, 420), (560, 320), (596, 298), (598, 287), (610, 276), (655, 278), (702, 288), (722, 303),
                       (760, 330), (795, 345), (800, 420)])
    # the room without his head
    hole = cv2.dilate((cover(shp, EVERYTHING_OLD) > 0.02).astype(np.uint8), np.ones((13, 13), np.uint8))
    hole[coat > 0.5] = 0
    half = cv2.resize(np.clip(big, 0, 255).astype(np.uint8), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    mask = cv2.dilate(cv2.resize(hole, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8))
    mask[cv2.resize(coat, None, fx=0.5, fy=0.5) > 0.3] = 255        # so that the coat's colour is not drawn into the wall
    filled = cv2.inpaint(half, mask, 7, cv2.INPAINT_NS)
    filled = cv2.resize(filled, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    plate = big * (1 - hole[..., None]) + filled * hole[..., None]
    # the cupboard behind him: its top mouldings carried across the place where the head was
    band = cover(shp, [(586, 204), (750, 204), (750, 232), (586, 232)]) * hole
    ref = np.tile(plate[:, 520 * S:524 * S].mean(axis=1, keepdims=True), (1, w, 1))
    plate = plate * (1 - band[..., None]) + ref * band[..., None]

    # the head: the smile painted out, the quiff cut to a short crop
    head = big.copy()
    skin = np.median(big[241 * S:247 * S, 736 * S:744 * S].reshape(-1, 3), axis=0)
    patch = cv2.GaussianBlur(cover(shp, [(736, 228), (750, 230), (750, 242), (736, 243)]), (0, 0), 2.0)
    patch[line(shp, [(757, 230), (756, 236), (751, 241)], 3.0) > 0.3] = 0       # keep the lip's own edge
    head = over(head, skin, patch)
    head = over(head, INK, line(shp, [(743, 239.8), (748, 238.4), (755, 238.2)], 1.3, smooth=True))         # a closed, straight mouth
    # old strands inside the new outline become plain hair; the forehead gets its own edge under the short hair
    hair = np.median(big[118 * S:130 * S, 660 * S:690 * S].reshape(-1, 3), axis=0)
    strand = cover(shp, [(578, 190), (580, 120), (640, 86), (690, 84), (736, 100), (730, 112), (690, 100), (650, 104),
                         (612, 126), (600, 150), (598, 190)], smooth=True)
    head = over(head, hair, strand)
    brow = [(718, 126), (732, 130), (741, 141), (747, 152), (736, 154)]
    head = over(head, big[143 * S, 726 * S], cv2.GaussianBlur(cover(shp, [(722, 132), (734, 133), (741, 142), (745, 150), (734, 150)]), (0, 0), 1.0))
    head = over(head, INK, line(shp, brow[1:4], 1.8, smooth=True))
    alpha = cover(shp, HEAD, smooth=True)
    top = line(shp, HAIR_TOP, 2.4, smooth=True)
    head = over(head, INK, top)
    alpha = np.maximum(alpha, top)
    lit = line(shp, [(612, 118), (632, 106), (656, 97), (682, 93), (706, 95), (726, 104), (740, 116)], 1.2, smooth=True)
    head = over(head, (30, 80, 150), lit * alpha * 0.55)
    return big, plate, head, alpha, coat


def lid(head, amount):
    """The upper lid lowered over the eye: amount 0 open, 1 almost shut (looking down)."""
    if amount <= 0:
        return head
    shp = head.shape
    y = 174 + 14 * amount
    crop = np.clip(head[150 * S:210 * S, 700 * S:770 * S], 0, 255).astype(np.uint8)
    c = cover(shp, [(727, 172), (743, 171), (744, y - 1), (736, y + 1.5), (729, y)])
    part = c[150 * S:210 * S, 700 * S:770 * S]
    filled = cv2.inpaint(crop, (part > 0.05).astype(np.uint8), 6, cv2.INPAINT_TELEA).astype(np.float32)
    filled = cv2.GaussianBlur(filled, (0, 0), 1.0)
    out = head.copy()
    a = cv2.GaussianBlur(part, (0, 0), 0.7)[..., None]
    out[150 * S:210 * S, 700 * S:770 * S] = out[150 * S:210 * S, 700 * S:770 * S] * (1 - a) + filled * a
    return over(out, INK, line(shp, [(728, y - 1.0), (732, y + 1.0), (736, y + 1.6), (740, y + 0.8), (743.5, y - 1.2)], 1.5, smooth=True)
                * min(1.0, amount * 3))


def state(layers, bow):
    """The picture (twice source size) with his head bowed by bow (0 upright, 1 bowed)."""
    big, plate, head, alpha, coat = layers
    h, w = alpha.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    weight = np.clip((292.0 * S - yy) / (72.0 * S), 0, 1)        # the neck's foot stays in the collar
    weight = weight * weight * (3 - 2 * weight)
    t = np.radians(BOW_DEGREES * bow) * weight                     # the head tips forward, toward the face
    dx, dy = xx - PIVOT[0] * S - 2.0 * S * bow * weight, yy - PIVOT[1] * S - 3.0 * S * bow * weight
    mx = PIVOT[0] * S + np.cos(t) * dx + np.sin(t) * dy
    my = PIVOT[1] * S - np.sin(t) * dx + np.cos(t) * dy
    hd = cv2.remap(lid(head, bow), mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    a = cv2.remap(alpha, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR)[..., None]
    out = plate * (1 - a) + hd * a
    c = coat[..., None]
    return np.clip(out * (1 - c) + big * c, 0, 255)
