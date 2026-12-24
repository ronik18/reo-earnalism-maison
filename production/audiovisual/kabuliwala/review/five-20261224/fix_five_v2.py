#!/usr/bin/env python3
"""Second pass of the five unfrozen Kabuliwala sheets, after the blind review of version 1 (blind-review-v1.json).

Better source candidates, a plain backdrop, and hand composites. No generator: the only model is the figure cut-out
(anime-seg isnetis, the one backdrop-20261224 used). Usage: fix_five_v2.py <title root> <matte model.onnx> [key ...]
Writes <key>--v2.png beside this file and record-v2.json."""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fix_five import alpha, sha, smooth  # noqa: E402

HERE = Path(__file__).resolve().parent
MODEL_SHA = "f15622d853e8260172812b657053460e20806f04b9e05147d49af7bed31a6e99"
WALL, FLOOR = np.float32([242, 239, 233]), np.float32([178, 84, 68])
S = "sheets/sheets-kabuliwala-{}/{}.png"
RAH = S.format("redo2-20261216-l1of4", "anchor-rahamat-default--c2")
NARR = S.format("redo2-20261216-l2of4", "anchor-narrator-default--c1")
CON = S.format("redo-20261215-l2of5", "anchor-constables-default--c3")
BRIDE = S.format("redo-20261215-l1of5", "anchor-mini-bride--c1")
SOURCES = {"anchor-rahamat-default": [RAH], "anchor-narrator-default": [NARR],
           "anchor-narrator-later": [NARR], "anchor-constables-default": [CON],
           "anchor-mini-bride": [BRIDE]}
_session = None


def load(root, rel):
    return np.asarray(Image.open(root / rel).convert("RGB"), np.float32)


def matte(img, model):
    global _session
    if _session is None:
        assert sha(model) == MODEL_SHA, "not the recorded cut-out model"
        _session = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])
    pil = Image.fromarray(img.clip(0, 255).astype(np.uint8))
    x = np.asarray(pil.resize((1024, 1024), Image.LANCZOS), np.float32) / 255.0
    out = _session.run(None, {_session.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    out = (out - out.min()) / (out.max() - out.min() + 1e-8)
    m = np.asarray(Image.fromarray((out * 255).astype(np.uint8)).resize(pil.size, Image.LANCZOS), np.float32) / 255.0
    a = np.clip((m - 0.35) / 0.4, 0, 1)
    n, lab, st, _ = cv2.connectedComponentsWithStats((m > 0.5).astype(np.uint8), 8)
    keep = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 20000]).astype(np.uint8)
    a *= cv2.dilate(keep, np.ones((3, 3), np.uint8))
    return cv2.erode(a, np.ones((2, 2), np.uint8))


def luma(img):
    return img @ np.float32([0.299, 0.587, 0.114])


def fill(img, a, rgb):
    return img * (1 - a[..., None]) + np.float32(rgb) * a[..., None]


def poly(img, pts, rgb, curve=False):
    return fill(img, alpha(img.shape, polys=[smooth(pts) if curve else pts]), rgb)


def line(img, pts, width, rgb, strength=1.0):
    return fill(img, alpha(img.shape, lines=[(pts, width)]) * strength, rgb)


def under(img, a, pts, rgb, curve=True):
    """Paint a shape behind the figure: it shows only where the cut-out is empty."""
    shape = alpha(img.shape, polys=[smooth(pts) if curve else pts])
    behind = shape * (1 - a)
    total = np.clip(a + behind, 1e-6, 1)
    img = (img * a[..., None] + np.float32(rgb) * behind[..., None]) / total[..., None]
    return img, np.clip(a + behind, 0, 1)


def over(img, a, patch_rgb, patch_a):
    """Lay a patch on top of the cut-out figure."""
    out_a = patch_a + a * (1 - patch_a)
    out = (patch_rgb * patch_a[..., None] + img * (a * (1 - patch_a))[..., None]) / np.clip(out_a, 1e-6, 1)[..., None]
    return out, out_a


def recolour(img, where, base, new):
    """Give the pixels in `where` (0..1) the colour `new`, keeping their shading relative to `base`."""
    ratio = (luma(img) / float(np.float32(base) @ np.float32([0.299, 0.587, 0.114])))[..., None]
    return img * (1 - where[..., None]) + (np.float32(new) * ratio).clip(0, 255) * where[..., None]


def at(origin, zoom, pts):
    return [(origin[0] + x / zoom, origin[1] + y / zoom) for x, y in pts]


def backdrop(img, a, floor_y, bricks=False):
    h, w = a.shape
    bg = np.zeros((h, w, 3), np.float32)
    bg[:floor_y], bg[floor_y:] = WALL, FLOOR
    if floor_y < h:
        if bricks:
            rows = [floor_y, floor_y + 24, floor_y + 54, floor_y + 92, floor_y + 138, floor_y + 194, h + 60]
            joints = []
            for i, (top, bottom) in enumerate(zip(rows, rows[1:])):
                joints.append(([(0, top), (w, top)], 3))
                step = 120 + 34 * i
                for x in range(-step, w + step, step):
                    x0 = x + (step // 2) * (i % 2)
                    lean = lambda xx, yy: (w / 2 + (xx - w / 2) * (1 + (yy - floor_y) / 900.0), yy)
                    joints.append(([lean(x0, top), lean(x0, bottom)], 3))
            bg = fill(bg, alpha(bg.shape, lines=joints), (203, 137, 118))
        columns = np.nonzero((a > 0.5).any(axis=0))[0]
        groups = np.split(columns, np.nonzero(np.diff(columns) > 30)[0] + 1)
        shade = np.zeros((h, w), np.float32)
        for g in groups:
            sub = a[:, g] > 0.5
            ys = np.nonzero(sub)[0]
            low = ys.max()
            feet = g[np.nonzero(sub[low - 60:low + 1])[1]]
            cv2.ellipse(shade, (int((feet.min() + feet.max()) / 2), int(low - 8)),
                        (int((feet.max() - feet.min()) / 2) + 22, 22), 0, 0, 360, 1.0, -1)
        bg = bg * (1 - cv2.GaussianBlur(shade, (0, 0), 11)[..., None] * 0.28)
    return (img * a[..., None] + bg * (1 - a[..., None])).clip(0, 255)


def rahamat(root, model):
    """The candidate with the strap across the chest, mirrored: over his left shoulder, the bag at his right hip.
    Only the backdrop changes and the stripes turn from orange to ochre."""
    img = load(root, RAH)[:, ::-1].copy()
    a = matte(img, model)
    bag = alpha(img.shape, polys=[[(95, 780), (410, 780), (410, 1130), (95, 1130)]])
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    orange = ((r > 165) & (g > 70) & (g < 170) & (b < 100) & (r - g > 60)).astype(np.float32)
    orange = cv2.GaussianBlur(cv2.dilate(orange, np.ones((3, 3), np.uint8)), (0, 0), 0.7) * bag
    orange *= ((r - b) > 90) * (r > 140)
    img = recolour(img, orange, (214, 106, 52), (199, 143, 50))
    # the far rim of the bag's mouth, with the dark inside between it and the near one
    far = smooth([(222, 813), (260, 823), (300, 827), (340, 825), (379, 817)], closed=False)
    img = poly(img, far + [(376, 822), (350, 836), (320, 848), (290, 854), (260, 857), (240, 854), (224, 840),
                           (216, 824)], (74, 33, 18))
    img = line(img, far, 8.0, (105, 52, 22))
    img = line(img, far, 5.0, (199, 143, 50))
    # the floor seen through between the legs is cloth: the trousers close there
    seat = [(455, 1381), (472, 1381), (473, 1408), (468, 1412), (460, 1412), (455.5, 1408)]
    img = poly(img, seat, (232, 223, 213))
    a = np.maximum(a, alpha(img.shape, polys=[seat]))
    img = line(img, smooth([(455.5, 1408), (464, 1411.5), (473, 1408)], closed=False), 2.0, (122, 108, 98))
    # the turban's hanging end starts at the turban
    end = smooth([(352, 262), (358, 298), (365, 325), (371, 343)], closed=False)
    join = [(354, 250), (384, 298), (390, 320), (386, 346), (374, 354), (364, 344), (360, 312), (351, 275)]
    img, a = under(img, a, join, (240, 226, 209), curve=False)
    img = line(img, end, 1.6, (152, 136, 122))
    a = np.maximum(a, alpha(img.shape, lines=[(end, 1.6)]))
    # canon: hair to his shoulders on both sides, coming down from under the turban behind its hanging end (painted after it)
    for lock in ([(372, 262), (356, 282), (348, 318), (340, 356), (336, 392), (345, 399), (340, 415), (355, 409),
                  (362, 425), (374, 406), (384, 370), (386, 300)],
                 [(522, 385), (548, 392), (560, 410), (556, 418), (564, 428), (546, 432), (540, 440), (518, 424)]):
        img, a = under(img, a, lock, (20, 17, 15))
    # five toes: the widest small toe on each foot is two
    for crease in ([(294.5, 1550), (289, 1554), (284.5, 1558.5), (282.5, 1564), (282.5, 1571.5)],
                   [(621, 1549), (627, 1553), (632, 1558), (633.5, 1564), (633, 1571.5)]):
        img = line(img, smooth(crease, closed=False), 1.7, (92, 45, 30))
    return backdrop(img, a, 1300)


def narrator_face(img):
    """Calm, facing us: level brows, eyes on the viewer, a thin short moustache, a clean chin."""
    r, g, b = (img[..., i] for i in range(3))
    face = alpha(img.shape, polys=[[(418, 296), (437, 288), (470, 300), (492, 300), (525, 288), (543, 296),
                                    (540, 325), (525, 352), (500, 370), (480, 374), (455, 366), (430, 345),
                                    (420, 320)]])
    skin = ((r - b) > 15) & (luma(img) > 70)
    w = np.clip((b / np.maximum(r, 1) - 0.55) / (0.68 - 0.55), 0, 1) * skin * face
    w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 0.8) * skin
    img = (img + w[..., None] * np.float32([18, -3, -13])).clip(0, 255)
    flesh = (185, 127, 101)
    img = poly(img, [(433, 306), (452, 304.5), (470, 304.5), (478, 308), (487, 304.5), (505, 304.5), (524, 306),
                     (526, 328), (508, 333), (480, 334), (450, 333), (432, 328)], flesh)
    img = line(img, [(464, 331), (471, 333), (479, 334), (487, 333), (494, 331)], 2.2, (112, 62, 46))
    img = poly(img, [(459, 327.5), (466, 318.5), (473, 317), (479, 319.5), (485, 317), (492, 318.5), (499, 327.5),
                     (489, 325), (479, 326.5), (469, 325)], (20, 14, 12), curve=True)
    for brow in ([(421, 252), (423, 240), (432, 232), (448, 226), (466, 225), (468, 236), (452, 241), (436, 247),
                  (424, 254)],
                 [(540, 254), (537, 241), (529, 233), (513, 227), (495, 226), (494, 237), (509, 242), (525, 248),
                  (537, 256)]):
        img = poly(img, brow, (188, 129, 101))
    for brow in ([(425, 243), (436, 236), (451, 233.5), (465, 235.5), (464, 241.5), (450, 240), (437, 242),
                  (428, 246)],
                 [(536, 243), (525, 236), (510, 233.5), (496, 235.5), (497, 241.5), (511, 240), (524, 242),
                  (533, 246)]):
        img = poly(img, brow, (14, 11, 10), curve=True)
    for white, centre in (([(433, 262), (437, 255), (445, 251.5), (453, 254), (458, 262), (451, 269), (441, 270)],
                           (445.5, 261.5)),
                          ([(502, 262), (507, 254), (516, 251.5), (524, 255), (528, 262), (520, 269.5), (509, 269)],
                           (513.5, 261.5))):
        inside = alpha(img.shape, polys=[smooth(white)])
        img = fill(img, inside, (232, 224, 216))
        disc = np.zeros(img.shape[:2], np.float32)
        ellipse = [(centre[0] + 6.6 * np.cos(t), centre[1] + 8.4 * np.sin(t)) for t in np.linspace(0, 6.283, 40)]
        disc = alpha(img.shape, polys=[ellipse]) * cv2.dilate(inside, np.ones((3, 3), np.uint8))
        img = fill(img, disc, (20, 13, 10))
        img = fill(img, alpha(img.shape, polys=[[(centre[0] - 3.4, centre[1] - 4), (centre[0] - 1.6, centre[1] - 5),
                                                  (centre[0] - 0.8, centre[1] - 2.8),
                                                  (centre[0] - 2.8, centre[1] - 2)]]), (228, 220, 214))
    return img


def narrator_base(root, model):
    img = load(root, NARR)
    a = matte(img, model)
    # his left foot had four toes: the other foot, which has five, mirrored onto it
    w = img.shape[1]
    mirror_x = np.float32([[-1, 0, 880], [0, 1, 0]])
    size = (w, img.shape[0])
    flipped = cv2.warpAffine(img, mirror_x, size, flags=cv2.INTER_LINEAR)
    flipped_a = cv2.warpAffine(a, mirror_x, size, flags=cv2.INTER_LINEAR)
    yy, xx = np.mgrid[0:img.shape[0], 0:w].astype(np.float32)
    box = (xx >= 478) & (xx <= 634) & (yy >= 1466) & (yy <= 1590)
    dhoti = (luma(img) > 196) & (a > 0.3) & box
    a = np.where(box & ~dhoti, 0, a)
    source = box & ~dhoti & (luma(flipped) < 196) & (flipped_a > 0)
    img[source] = flipped[source]
    a[source] = flipped_a[source]
    # his left hand was swallowed by the shawl: the clear right hand, mirrored, in front of it
    arm = alpha(img.shape, polys=[[(252, 794), (350, 794), (362, 960), (380, 1010), (372, 1100), (262, 1100),
                                   (250, 960)]])
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    skin = ((r - b > 28) & (luma(img) < 185) & (arm > 0.5)).astype(np.uint8)
    skin = cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    keep = cv2.dilate(skin, np.ones((5, 5), np.uint8)).astype(np.float32) * ((r - b > 28) | (luma(img) < 120))
    keep = np.maximum(keep, skin).astype(np.float32) * a
    move = np.float32([[-1, 0, 961], [0, 1, 0]])
    yy, xx = np.mgrid[0:img.shape[0], 0:w].astype(np.float32)
    under_cuff = yy > np.interp(xx, [636, 646, 682, 700], [829, 827, 804, 792])
    img, a = over(img, a, cv2.warpAffine(img, move, size, flags=cv2.INTER_LINEAR),
                  cv2.warpAffine(keep, move, size, flags=cv2.INTER_LINEAR) * under_cuff)
    return narrator_face(img), a


def narrator(root, model):
    img, a = narrator_base(root, model)
    return backdrop(img, a, 1300)


def narrator_later(root, model):
    """Eight years on: the same face, grey strands at the temples and fine lines."""
    img, a = narrator_base(root, model)
    hair = cv2.erode((luma(img) < 55).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    zone = alpha(img.shape, polys=[[(402, 226), (423, 214), (423, 270), (405, 274)],
                                   [(544, 214), (568, 226), (564, 274), (544, 270)]])
    zone = np.clip(cv2.GaussianBlur(zone, (0, 0), 5) * 1.25, 0, 1) * hair
    img = fill(img, zone * 0.72, (122, 120, 122))
    rng = np.random.default_rng(8)
    strands = []
    for x0, x1, bend in ((406, 422, -1), (546, 562, 1)):
        for _ in range(9):
            x, y = rng.uniform(x0, x1), rng.uniform(222, 256)
            strands.append(([(x, y), (x + bend * 1.5, y + 7), (x + bend * 2, y + 13)], 1.0))
    img = fill(img, alpha(img.shape, lines=strands) * zone * 0.8, (178, 176, 178))
    for pts in ([(468, 213), (484, 210.5), (505, 212)], [(472, 220), (488, 218.5), (502, 220)],
                [(437, 276), (446, 278.5), (456, 276.5)], [(503, 276.5), (512, 278.5), (522, 276)],
                [(458, 307), (453, 316), (451, 327)], [(500, 307), (505, 316), (508, 327)]):
        img = line(img, smooth(pts, closed=False), 1.3, (112, 68, 52), 0.7)
    return backdrop(img, a, 1300)


def plain(img, rgb):
    return np.broadcast_to(np.float32(rgb), img.shape).copy()


def constables(root, model):
    """The candidate where both men face us with their grip, trousers and shoes whole: nothing on the figures is
    repainted, only the backdrop changes. The staffs stay long, as canon's "staffs" allows and the brief does not."""
    img = load(root, CON)
    a = matte(img, model)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    jacket = cv2.dilate((b > r + 14).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    for x0, x1 in ((132, 212), (634, 683)):
        for y_cut, gone in ((478, yy < 478), (708, yy > 708)):
            zone = (xx >= x0) & (xx <= x1) & gone & (yy > 190) & ~jacket
            row = np.where((a[y_cut, x0:x1] > 0.5) & (b[y_cut, x0:x1] <= r[y_cut, x0:x1]))[0]
            left, right = x0 + row.min(), x0 + row.max()
            a = np.where(zone, 0, a)
            cx, half = (left + right) / 2, (right - left) / 2 + 0.8
            for rx, ry, colour in ((half, 6.0, (52, 40, 22)), (half - 3, 3.6, (192, 169, 102))):
                cap = [(cx + rx * np.cos(t), y_cut + ry * np.sin(t)) for t in np.linspace(0, 6.283, 40)]
                img, a = over(img, a, plain(img, colour), alpha(img.shape, polys=[cap]))
            print("  baton end", y_cut, int(left), int(right))
    return backdrop(img, a, 1180, bricks=True)


def bride(root, model):
    img = load(root, BRIDE)
    a = matte(img, model)
    r, g, b = img[..., 0].copy(), img[..., 1].copy(), img[..., 2].copy()
    # the sari end drawn over her head is silk, not a sheer veil
    pink = ((r > 130) & (r - g > 62) & (g > 62) & (np.abs(g - b) < 24)).astype(np.float32)
    veil = alpha(img.shape, polys=[[(737, 150), (905, 150), (985, 1328), (835, 1328), (805, 700), (776, 520),
                                    (780, 380), (758, 300), (737, 222)]])
    pink *= veil
    pink *= 1 - alpha(img.shape, polys=[[(718, 262), (748, 262), (752, 300), (722, 305)]])
    pink = cv2.GaussianBlur(cv2.morphologyEx(pink, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), (0, 0), 0.6)
    img = recolour(img, pink, (196, 96, 96), (163, 34, 42))
    # no bare waist: the blouse reaches down to the sari's lower border
    blouse = tuple(np.median(img[752:766, 712:728].reshape(-1, 3), axis=0))
    shade = tuple(np.median(img[752:766, 683:690].reshape(-1, 3), axis=0))
    img = poly(img, [(676, 770), (740, 768), (736.5, 846), (631, 904), (627, 897)], blouse)
    img = poly(img, [(676, 770), (692, 770), (643, 893), (629, 900)], shade)
    img = line(img, [(734.5, 846.5), (631, 903.5)], 2.0, (112, 22, 30))
    # one curved row of sandal-paste dots, nothing else on the face or in the hair
    brow_area = alpha(img.shape, polys=[[(480, 150), (562, 150), (672, 225), (668, 262), (482, 268)]])
    white = ((luma(img) > 185) & (brow_area > 0.5)).astype(np.uint8)
    white = cv2.dilate(white, np.ones((7, 7), np.uint8))
    img = cv2.inpaint(img.clip(0, 255).astype(np.uint8), white * 255, 3, cv2.INPAINT_TELEA).astype(np.float32)
    dots = [(496, 240), (505, 231), (517, 225), (531, 221), (546, 220), (561, 220), (576, 222), (591, 225),
            (605, 229), (619, 233), (632, 238), (643, 244)]
    for x, y in dots:
        circle = [(x + 3.7 * np.cos(t), y + 3.7 * np.sin(t)) for t in np.linspace(0, 6.283, 24)]
        img = poly(img, circle, (244, 232, 220))
    # no necklace: the neck, the veil's lining beside it and their outlines, each as one smooth shape
    skin_rgb = tuple(np.median(img[476:492, 668:690].reshape(-1, 3), axis=0))
    chin = smooth([(521, 386), (537, 412), (560, 427), (580, 438), (600, 441), (617, 437), (633, 431)],
                  closed=False)
    img = poly(img, chin + [(634.5, 465), (633, 498), (612, 502), (587, 515), (556, 537), (550, 520),
                            (544, 497), (539, 475), (535, 442), (533, 405)], (163, 34, 42))
    img = line(img, smooth([(574, 439), (579, 470), (592, 509)], closed=False), 1.4, (112, 22, 30))
    img = poly(img, [(634, 470), (660, 462), (695, 440), (722, 418), (734, 446), (746, 468), (761, 480),
                     (735, 498), (700, 526), (657, 558), (620, 575), (595, 581), (594, 574), (598, 545),
                     (608, 505), (621, 497), (633, 488)], skin_rgb)
    img = poly(img, [(733, 442), (752, 450), (760, 470), (762, 480), (746, 468), (737, 452)], (33, 15, 11))
    img = line(img, smooth([(633, 431), (635, 464), (633.5, 487), (624, 498), (606, 505)], closed=False), 2.2,
               (96, 45, 33))
    img = line(img, smooth([(729, 428), (734, 446), (746, 468), (762, 480)], closed=False), 2.4, (70, 30, 22))
    # long sleeves, down to the bangles
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    gold = cv2.dilate(((g > 128) & (r > 165) & (b < 140)).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    arms = alpha(img.shape, polys=[[(449, 880), (515, 880), (513, 993), (485, 994), (455, 1003)],
                                   [(689, 905), (756, 985), (682, 1044), (627, 993)]])
    bare = ((r > 100) & (g > 62) & (g < 150) & (r - g > 25) & ~gold).astype(np.float32)
    img = recolour(img, arms * cv2.dilate(bare, np.ones((3, 3), np.uint8)) * ~gold, (192, 118, 92),
                   (158, 27, 37))
    for seam in ([(452, 908), (470, 893), (490, 888), (512, 892)], [(690, 913), (720, 950), (751, 987)]):
        mask = (alpha(img.shape, lines=[(seam, 11)]) > 0.2).astype(np.uint8) * 255
        img = cv2.inpaint(img.clip(0, 255).astype(np.uint8), mask, 3, cv2.INPAINT_TELEA).astype(np.float32)
    before = img.copy()
    for cuff_line in ([(455, 1000.5), (482, 993), (509, 992)], [(629, 994), (655, 1019), (680, 1041)]):
        img = line(img, cuff_line, 2.2, (100, 18, 26))
    img[gold] = before[gold]
    # no earring, and the veil's lining beside the ear is silk (the gold border keeps its own colour)
    lining = alpha(img.shape, polys=[[(746, 244), (772, 256), (786, 295), (784, 352), (760, 352)]])
    img = fill(img, cv2.GaussianBlur(lining * (img[..., 1] < 92), (0, 0), 0.6), (165, 35, 43))
    ring = [(732.5 + 13 * np.cos(t), 338 + 13 * np.sin(t)) for t in np.linspace(0, 6.283, 32)]
    img = poly(img, ring, (33, 15, 11))
    img = poly(img, [(716, 318), (730, 316), (738, 322), (738.5, 332), (730, 341), (719, 340), (713, 333),
                     (712, 324)], (192, 116, 90), curve=True)
    img = line(img, smooth([(737, 321), (738.5, 332), (730, 341), (719, 340), (713, 332)], closed=False), 1.8,
               (92, 40, 30))
    # the hanging end of the sari: one clean fall of cloth with its gold hem
    panel = [(874, 575), (879, 575), (885, 626), (983, 1288), (968, 1328), (874, 1328)]
    cover = alpha(img.shape, polys=[panel])
    img = fill(img, cover, (164, 34, 43))
    a = np.maximum(a, cover)
    img = line(img, smooth([(882, 700), (896, 900), (922, 1150), (934, 1328)], closed=False), 1.8, (122, 22, 32))
    img = line(img, [(879, 577), (885, 626), (983, 1288), (968, 1328)], 2.2, (108, 20, 28))
    img = poly(img, [(875, 1318), (978, 1272), (981, 1288), (893, 1328), (875, 1328)], (212, 154, 82))
    img = line(img, [(875, 1318), (978, 1272)], 1.4, (138, 84, 40))
    return backdrop(img, a, img.shape[0])


FIX = {"anchor-rahamat-default": rahamat, "anchor-narrator-default": narrator,
       "anchor-narrator-later": narrator_later, "anchor-constables-default": constables,
       "anchor-mini-bride": bride}


def main(argv):
    root, model = Path(argv[1]).resolve(), Path(argv[2]).resolve()
    keys = argv[3:] or list(FIX)
    path = HERE / "record-v2.json"
    record = json.loads(path.read_text()) if path.is_file() else {
        "made": "2026-12-24", "generator": None,
        "cut_out_model": {"repo": "skytnt/anime-seg", "file": "isnetis.onnx", "sha256": MODEL_SHA}, "pictures": {}}
    for key in keys:
        out = FIX[key](root, model)
        dest = HERE / f"{key}--v2.png"
        Image.fromarray(np.round(out).astype(np.uint8)).save(dest)
        record["pictures"][key] = {"sources": {rel: sha(root / rel) for rel in SOURCES[key]}, "file": dest.name,
                                   "sha256": sha(dest), "size": [out.shape[1], out.shape[0]]}
        print(key, record["pictures"][key]["sha256"][:12])
    path.write_text(json.dumps(record, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv)
