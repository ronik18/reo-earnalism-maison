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
RAH = S.format("redo-20261215-l1of5", "anchor-rahamat-default--c2")
AFTER = "review/backdrop-20261224/anchor-rahamat-after--bd6.png"  # the owner-approved older Rahamat
NARR = S.format("redo2-20261216-l2of4", "anchor-narrator-default--c1")
BODIES = S.format("redo2-20261216-l2of4", "anchor-constables-default--c3")
HEADS = S.format("redo-20261215-l2of5", "anchor-constables-default--c3")
BRIDE = S.format("redo-20261215-l1of5", "anchor-mini-bride--c1")
SOURCES = {"anchor-rahamat-default": [RAH, AFTER], "anchor-narrator-default": [NARR],
           "anchor-narrator-later": [NARR], "anchor-constables-default": [BODIES, HEADS],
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
    img = load(root, RAH)[:, ::-1].copy()  # mirrored: the strap goes over his left shoulder, as canon says
    a = matte(img, model)
    # the cut-out lost the left sandal against the paving: traced
    foot = at((250, 1440), 3, [(482, 95), (605, 95), (612, 150), (645, 240), (652, 272), (678, 300), (675, 325),
                               (645, 345), (570, 362), (480, 397), (420, 427), (340, 447), (250, 442), (185, 408),
                               (170, 385), (172, 362), (205, 345), (205, 318), (225, 295), (262, 280), (300, 255),
                               (365, 225), (378, 208), (440, 190), (470, 165), (482, 130)])
    cuff = at((250, 1440), 3, [(362, 0), (700, 0), (645, 62), (582, 108), (522, 112), (470, 90), (402, 36)])
    for shape in (foot, cuff):
        cover = alpha(img.shape, polys=[shape])
        a = np.maximum(a, cv2.erode(cover, np.ones((2, 2), np.uint8)))
    for pts in ([(322, 1545), (330, 1548), (336, 1553)], [(326, 1539), (335, 1542), (342, 1546)]):
        img = line(img, pts, 1.3, (92, 45, 30))  # the two smallest toes of the side-on foot
    # canon: shoulder-length black hair, on both sides
    black = (13, 10, 9)
    for lock in ([(402, 440), (383, 462), (374, 486), (381, 499), (370, 514), (377, 527), (372, 543), (385, 540),
                  (386, 556), (396, 543), (404, 552), (410, 500)],
                 [(530, 455), (555, 480), (566, 500), (563, 512), (575, 528), (568, 535), (578, 549), (564, 548),
                  (562, 562), (550, 552), (538, 562), (520, 500)]):
        img, a = under(img, a, lock, black)
    # ochre, not orange, stripes
    bag = alpha(img.shape, polys=[[(520, 826), (600, 838), (720, 820), (790, 870), (790, 1105), (520, 1105)]])
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    orange = ((r > 185) & (g > 80) & (g < 175) & (b < 92) & (r - g > 55)).astype(np.float32)
    orange = cv2.GaussianBlur(cv2.dilate(orange, np.ones((3, 3), np.uint8)), (0, 0), 0.7) * bag
    orange *= ((r - b) > 90) * (r > 150)
    img = recolour(img, orange, (232, 124, 52), (199, 143, 50))
    # the free hand was half behind the shirt: the approved older sheet's hand, in this sheet's skin
    donor = load(root, AFTER)
    shape = at((250, 940), 5, [(170, 0), (335, 0), (358, 90), (420, 170), (485, 250), (497, 330), (512, 420),
                               (502, 470), (518, 542), (480, 556), (438, 522), (418, 450), (412, 385), (402, 430),
                               (400, 598), (457, 660), (452, 716), (418, 716), (378, 683), (330, 686), (282, 668),
                               (252, 632), (202, 592), (143, 458), (139, 390), (163, 250), (178, 120)])
    hand_a = alpha(donor.shape, polys=[shape])
    hand = (donor * (np.float32([205, 132, 94]) / np.float32([185, 135, 112]))).clip(0, 255)
    outline = luma(donor) < 95
    hand[outline] = donor[outline]
    move = np.float32([[1.0, 0, 297 - 301], [0, 1.0, 968 - 940]])
    size = (img.shape[1], img.shape[0])
    hand = cv2.warpAffine(hand, move, size, flags=cv2.INTER_LINEAR)
    hand_a = cv2.warpAffine(hand_a, move, size, flags=cv2.INTER_LINEAR)
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]].astype(np.float32)
    below_cuff = yy > np.interp(xx, [262, 300, 332], [956, 977, 989])
    old = ((img[..., 0] - img[..., 2] > 45) & (luma(img) < 185) & below_cuff & (xx > 262) & (xx < 326)
           & (yy < 1125))
    old = cv2.dilate(old.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & below_cuff
    shirt = old & (xx > np.interp(yy, [975, 1120], [318, 312]))
    img[shirt] = (234, 226, 217)
    a[old & ~shirt] = 0
    img, a = over(img, a, hand, hand_a * below_cuff)
    # the side-on foot's toes would not read as five: the good foot, mirrored, stands under that cuff instead
    for pts in ([(625, 1596), (635, 1598)], [(640, 1595), (652, 1595)]):  # stray ring and dash on its toes
        mask = (alpha(img.shape, lines=[(pts, 9)]) > 0.2).astype(np.uint8) * 255
        img = cv2.inpaint(img.clip(0, 255).astype(np.uint8), mask, 3, cv2.INPAINT_TELEA).astype(np.float32)
    foot_zone = alpha(img.shape, polys=[[(560, 1487), (575, 1491), (597, 1496), (620, 1492), (636, 1484),
                                         (678, 1500), (678, 1645), (560, 1645)]])
    move = np.float32([[-1, 0, 1030], [0, 1, -16]])
    size = (img.shape[1], img.shape[0])
    foot_img = cv2.warpAffine(img, move, size, flags=cv2.INTER_LINEAR)
    foot_a = cv2.warpAffine(a * foot_zone, move, size, flags=cv2.INTER_LINEAR)
    old_foot = alpha(img.shape, polys=[[(296, 1398), (340, 1400), (353, 1419), (382, 1454), (413, 1477),
                                        (432, 1481), (452, 1473), (476, 1453), (496, 1431), (496, 1640),
                                        (296, 1640)]])
    a = a * (1 - old_foot)
    ankle = alpha(img.shape, polys=[[(413, 1462), (451, 1458), (452, 1492), (413, 1492)]])
    img, a = under(img, a, [(413, 1462), (451, 1458), (452, 1492), (413, 1492)],
                   tuple(np.median(foot_img[1492:1500, 424:440].reshape(-1, 3), axis=0)))
    img, a = over(img, a, foot_img, foot_a * old_foot)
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


def thin_moustache(img, box, inside, centre):
    """Blend the heavy moustache into the face around it, then draw a thin one. `inside` is the face within its
    outline; its colour stands in for everything outside it while the hole is filled."""
    cx, cy = centre
    face = alpha(img.shape, polys=[inside]) > 0.5
    x0, y0, x1, y1 = box
    dark = np.zeros(face.shape, np.uint8)
    dark[y0:y1, x0:x1] = (luma(img[y0:y1, x0:x1]) < 72).astype(np.uint8)
    hole = cv2.dilate(dark & face.astype(np.uint8), np.ones((9, 9), np.uint8)) & face.astype(np.uint8)
    skin = np.median(img[int(cy) - 34:int(cy) - 26, int(cx) - 30:int(cx) - 20].reshape(-1, 3), axis=0)
    flat = img.copy()
    flat[~face] = skin
    filled = cv2.inpaint(flat.clip(0, 255).astype(np.uint8), hole * 255, 7, cv2.INPAINT_TELEA).astype(np.float32)
    soft = cv2.GaussianBlur(filled, (0, 0), 3.0)
    img[hole > 0] = soft[hole > 0]
    img = line(img, [(cx - 8, cy + 14), (cx, cy + 15.5), (cx + 8, cy + 14)], 2.0, (96, 52, 38))
    return poly(img, [(cx - 20, cy + 7), (cx - 13, cy - 0.5), (cx, cy - 1), (cx + 13, cy - 0.5),
                      (cx + 20, cy + 7), (cx + 10, cy + 4), (cx, cy + 5), (cx - 10, cy + 4)], (18, 13, 11),
                curve=True)


def plain(img, rgb):
    return np.broadcast_to(np.float32(rgb), img.shape).copy()


def constables(root, model):
    body = load(root, BODIES)
    body_a = matte(body, model)
    heads = load(root, HEADS)
    heads_a = matte(heads, model)
    size = (body.shape[1], body.shape[0])
    heads = thin_moustache(heads, (312, 297, 424, 332), [(326, 280), (424, 280), (422, 320), (408, 342),
                                                          (385, 355), (362, 355), (342, 340), (333, 328), (326, 310), (325, 298)], (370, 314))
    heads = thin_moustache(heads, (782, 299, 882, 336), [(784, 283), (878, 283), (876, 325), (860, 348),
                                                          (840, 359), (815, 359), (794, 343), (785, 322)], (835, 319))
    stray = alpha(heads.shape, polys=[[(310, 306), (324.5, 306), (331.5, 332), (310, 332)]])
    heads_a = heads_a * (1 - stray)
    heads = line(heads, [(324.5, 297), (326, 310), (329, 321), (334, 331)], 2.4, (56, 30, 23))
    heads_a = np.maximum(heads_a, alpha(heads.shape, lines=[([(325, 297), (326.5, 310), (329.5, 321), (334, 331)], 2.4)]))
    # old heads off the bodies, down to the top edge of each collar
    for cut in ([(250, 40), (470, 40), (470, 318), (408, 318), (405, 297), (398, 292), (394, 298), (386, 301),
                 (377, 302), (367, 300), (355, 297), (344, 292), (331, 286), (323.5, 280.5), (319, 281),
                 (312, 312), (250, 312)],
                [(690, 55), (905, 55), (905, 344), (842, 344), (841, 326), (838, 322.5), (834, 323), (832, 328),
                 (825, 330), (815, 330), (800, 328), (786, 325), (771, 319), (758, 312), (754, 312), (749, 342),
                 (690, 342)]):
        body_a = body_a * (1 - alpha(body.shape, polys=[cut]))
    out_img, out_a = np.zeros_like(body), np.zeros_like(body_a)
    yy, xx = np.mgrid[0:heads.shape[0], 0:heads.shape[1]]
    for box, src, dst, neck in (((270, 508), (381, 362), (365, 296), (333, 397, 262, 306)),
                                ((724, 935), (831, 370), (799, 323), (767, 829, 290, 334))):
        shade = np.median(heads[src[1] - 24:src[1] - 14, src[0] - 26:src[0] - 14].reshape(-1, 3), axis=0) * 0.92
        x0, x1, y0, y1 = neck
        out_img, out_a = over(out_img, out_a, plain(body, shade),
                              alpha(body.shape, polys=[[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]))
        for side in (x0, x1):
            out_img, out_a = over(out_img, out_a, plain(body, (72, 40, 30)),
                                  alpha(body.shape, lines=[([(side, y0), (side, y1)], 2.2)]))
        navy = (heads[..., 2] > heads[..., 0] + 14) & (yy > 300)
        collar = (luma(heads) > 205) & (yy > src[1] - 12)
        keep = heads_a * ((xx >= box[0]) & (xx <= box[1]) & (yy <= src[1] + 4)) * ~navy * ~collar
        k = 0.93
        move = np.float32([[k, 0, dst[0] - k * src[0]], [0, k, dst[1] - k * src[1]]])
        moved = cv2.warpAffine(heads, move, size, flags=cv2.INTER_CUBIC).clip(0, 255)
        moved_a = cv2.warpAffine(keep.astype(np.float32), move, size, flags=cv2.INTER_LINEAR)
        out_img, out_a = over(out_img, out_a, moved, moved_a)
    # the first man's jaw line: one clean edge from the ear to the chin
    jaw = [(312.5, 245), (314.5, 252), (317.5, 261), (321.5, 271), (327, 279), (334, 286), (343, 292)]
    out_a = out_a * (1 - alpha(body.shape, polys=[[(290, 245)] + jaw + [(343, 297), (290, 297)]]))
    out_img, out_a = over(out_img, out_a, plain(body, (62, 33, 25)),
                          alpha(body.shape, lines=[(smooth(jaw, closed=False), 2.2)]))
    # short batons: cut below the hand, then what the staff hid is drawn again
    cut_y = 1012
    legs = [[(232, 800), (385, 815), (371, 900), (357, 950), (345, 1005), (337, 1050), (332, 1100), (325, 1150),
             (319, 1200), (313, 1245), (305, 1295), (300, 1332), (285, 1334), (262, 1322), (224, 1312), (224, 1250),
             (230, 1100), (233, 950)],
            [(360, 850), (470, 820), (462, 1000), (445, 1125), (431, 1222), (426, 1250), (437, 1288), (420, 1297),
             (380, 1309), (337, 1304), (336, 1200), (343, 1100), (355, 1000)],
            at((580, 780), 2, [(200, 80), (470, 80), (458, 140), (430, 330), (398, 470), (376, 600), (356, 730),
                               (338, 860), (324, 980), (312, 1090), (300, 1112), (260, 1095), (215, 1072),
                               (160, 1082), (158, 900), (163, 700), (168, 500), (171, 300), (175, 140)]),
            at((580, 780), 2, [(455, 135), (660, 130), (662, 200), (627, 370), (592, 560), (547, 860), (535, 940),
                               (550, 1000), (557, 1022), (492, 1026), (440, 1042), (385, 1067), (344, 1057),
                               (344, 1000), (358, 850), (370, 700), (390, 560), (396, 470), (428, 330)])]
    legs_a = np.zeros_like(body_a)
    for pts in legs:
        legs_a = np.maximum(legs_a, alpha(body.shape, polys=[pts]))
    mirrored = {}
    for axis in (243, 672):
        move = np.float32([[-1, 0, 2 * axis], [0, 1, 0]])
        mirrored[axis] = (cv2.warpAffine(body, move, size, flags=cv2.INTER_LINEAR),
                          cv2.warpAffine(body_a, move, size, flags=cv2.INTER_LINEAR))
    for staff, edge, axis in (
            ([(188, cut_y), (242, cut_y), (242, 1330), (240, 1400), (186, 1400), (184, 1250)],
             [(234, cut_y - 4), (229, 1120), (226, 1220), (224.5, 1308)], 243),
            ([(628, cut_y), (676, cut_y), (674, 1150), (668, 1330), (664, 1400), (612, 1400), (616, 1250)],
             [(663, cut_y - 4), (659, 1150), (655, 1250), (653.5, 1308)], 672)):
        gone = alpha(body.shape, polys=[staff])
        hidden = gone * legs_a
        body = fill(body, hidden, (241, 234, 229))
        body_a = np.maximum(body_a * (1 - gone), legs_a)
        flip, flip_a = mirrored[axis]
        shoe = ((xx >= axis - 62) & (xx < axis) & (yy >= 1308) & (yy <= 1420) & (legs_a < 0.5)
                & (flip_a > 0) & (luma(flip) < 130))
        body[shoe] = flip[shoe]
        body_a[shoe] = np.maximum(body_a[shoe], flip_a[shoe])
        body, body_a = over(body, body_a, plain(body, (112, 104, 100)), alpha(body.shape, lines=[(edge, 2.4)]))
        cx = 652 if axis == 672 else 215
        rim = [(cx + 17 * np.cos(t), cut_y + 6.5 * np.sin(t)) for t in np.linspace(0, 6.283, 40)]
        tip = [(cx + 13 * np.cos(t), cut_y + 0.5 + 4.2 * np.sin(t)) for t in np.linspace(0, 6.283, 40)]
        for shape, colour in ((rim, (52, 40, 22)), (tip, (192, 169, 102))):
            body, body_a = over(body, body_a, plain(body, colour), alpha(body.shape, polys=[shape]))
    body_a = np.maximum(body_a, legs_a)
    # pale wall caught inside the leg outlines: trousers are cream, the wall behind is blue-grey
    zone = alpha(body.shape, polys=[[(190, 870), (480, 870), (480, 1300), (190, 1300)],
                                    [(610, 870), (900, 870), (900, 1300), (610, 1300)]]) > 0.5
    wall = zone & (body[..., 2] >= body[..., 0] - 1) & (luma(body) > 150)
    inner = [(347, 1002), (337, 1050), (332, 1100), (325, 1150), (319, 1200), (313, 1245), (305, 1297)]
    outer = [(355, 1002), (342.5, 1125), (338.5, 1180), (336.5, 1230), (336.5, 1298)]
    gap = alpha(body.shape, polys=[outer + inner[::-1]])
    body_a = np.where(wall, 0, body_a) * (1 - gap)
    for edge in (inner, outer):
        body, body_a = over(body, body_a, plain(body, (112, 104, 100)), alpha(body.shape, lines=[(edge, 2.2)]))
    notch = alpha(body.shape, polys=[[(222, 1314), (250, 1316), (250, 1330), (224, 1330)]])
    body, body_a = over(body, body_a, plain(body, (11, 9, 9)), notch * (1 - np.clip(body_a, 0, 1)))
    # the first man's front shoe was half under the staff: the second man's, which came out whole, stands in for it
    dx = 436
    spot = (xx >= 172) & (xx < 304) & (yy >= 1306) & (yy <= 1430) & (legs_a < 0.5)
    src_y, src_x = yy[spot], xx[spot] + dx
    donor_a = np.where(legs_a[src_y, src_x] < 0.5, body_a[src_y, src_x], 0)
    donor = body[src_y, src_x].copy()
    body_a[spot] = donor_a
    body[spot] = donor
    # trousers: one clean shape and outline for each man, keeping the batons, hands, jackets and shoes
    r, g, b = body[..., 0], body[..., 1], body[..., 2]
    jacket, hand, shoe = (b > r + 14) & (yy < 905), (r - b > 38) & (yy < 1052), (luma(body) < 46) & (yy > 1270)
    held = jacket | hand | shoe
    held = cv2.dilate((held & (body_a > 0.5)).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    shapes = [
        [(238, 846), (476, 846), (485, 862), (450, 1090), (428, 1245), (428, 1258), (437, 1276), (437, 1298),
         (338, 1306), (336.5, 1230), (338.5, 1180), (343, 1125), (353, 1000), (337, 1050), (332, 1100),
         (325, 1150), (319, 1200), (313, 1245), (305, 1297), (301, 1322), (226, 1313), (226, 1295), (232, 1008)],
        [(668, 846), (912, 846), (912, 872), (870, 1120), (849, 1255), (855, 1282), (857, 1298), (752, 1308),
         (752, 1280), (760, 1215), (766, 1135), (779, 1050), (761, 1150), (743, 1255), (735, 1324), (661, 1318),
         (656, 1285), (663, 1015)]]
    trousers = np.zeros_like(body_a)
    for pts in shapes:
        trousers = np.maximum(trousers, alpha(body.shape, polys=[pts]))
    band = alpha(body.shape, polys=[[(150, 1016), (520, 1016), (520, 1345), (150, 1345)],
                                    [(600, 1016), (950, 1016), (950, 1345), (600, 1345)]]) > 0.5
    body_a = np.where(band & ~held, 0, body_a)
    cover = trousers * ~held
    body = fill(body, cover, (241, 234, 229))
    body_a = np.maximum(body_a, cover)
    strokes = [(pts[1:] + pts[:1], 2.4) for pts in shapes]
    strokes += [([(380, 868), (366, 935), (353, 1000)], 2.0), ([(809, 858), (795, 950), (779, 1050)], 2.0)]
    ink = alpha(body.shape, lines=strokes) * ~held
    body, body_a = over(body, body_a, plain(body, (112, 104, 100)), ink)
    out_img, out_a = over(out_img, out_a, body, body_a)
    return backdrop(out_img, out_a, 1225, bricks=True)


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
