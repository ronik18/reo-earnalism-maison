"""Scene 23 shot 14: a truthful reaction shot painted from the from-behind still d3ba000d (the K2a source).

Kusum from behind, the end of her sari drawn over her bowed head and held at her face, shoulders shaking. No generator.
Works at twice the source size so painted lines stay clean.
"""
import cv2
import numpy as np

S = 2                                   # working scale
SS = 3                                  # supersampling of painted shapes
SRC_REL = "clip-sources/f01s023-10.png"
SRC_SHA = "d3ba000de71e643b954e3f67722abe7587f8f31c3d7f0566cb504d81205f0375"

# colours, B G R, sampled from the still (skin, outline, gold) and from the adopted teal sari of this scene
TEAL = (68, 52, 24)
TEAL_LIT = (82, 66, 31)
TEAL_SHADE = (52, 39, 17)
GOLD = (60, 103, 135)
BLOUSE = (70, 50, 30)
SKIN = (44, 66, 118)
SKIN_LIT = (56, 85, 150)
INK = (16, 16, 17)


def spline(pts, closed=True, n=24):
    """Catmull-Rom through pts (source coordinates); returns working-scale points."""
    p = np.array(pts, np.float64)
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        p0, p1, p2, p3 = (p[(i - 1) % m] if closed or i else p[0]), p[i], p[(i + 1) % m], \
            (p[(i + 2) % m] if closed or i + 2 < m else p[-1])
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(p[-1:])
    return np.concatenate(out) * S


def cover(shape, pts, smooth=True):
    """Anti-aliased coverage 0..1 of a polygon given in source coordinates."""
    h, w = shape[:2]
    q = spline(pts) if smooth else np.array(pts, np.float64) * S
    m = np.zeros((h * SS, w * SS), np.uint8)
    cv2.fillPoly(m, [np.round(q * SS).astype(np.int32)], 255)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def line(shape, pts, width, taper=False):
    """Coverage of an open spline stroke; width in source pixels."""
    h, w = shape[:2]
    q = spline(pts, closed=False) * SS
    m = np.zeros((h * SS, w * SS), np.uint8)
    n = len(q) - 1
    for i in range(n):
        f = np.sin(np.pi * (i + 0.5) / n) ** 0.5 if taper else 1.0
        cv2.line(m, tuple(np.round(q[i]).astype(int)), tuple(np.round(q[i + 1]).astype(int)), 255,
                 max(1, int(round(width * S * SS * f))), cv2.LINE_AA)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def over(img, colour, alpha):
    a = np.clip(alpha, 0, 1)[..., None]
    return img * (1 - a) + np.array(colour, np.float32) * a


def shape(img, al, pts, fill, ink=2.6, lit=None, lit_colour=None, shade=None, shade_colour=None):
    """Paint a cel: flat fill, optional lit and shaded areas inside it, an ink edge. Adds to the figure alpha al."""
    c = cover(img.shape, pts)
    img = over(img, fill, c)
    if lit is not None:
        img = over(img, lit_colour, cv2.GaussianBlur(cover(img.shape, lit), (0, 0), 3.0) * c)
    if shade is not None:
        img = over(img, shade_colour, cv2.GaussianBlur(cover(img.shape, shade), (0, 0), 3.0) * c)
    edge = line(img.shape, list(pts) + [pts[0]], ink)
    img = over(img, INK, edge)
    al = np.maximum(al, np.maximum(c, edge))
    return img, al


def build(src):
    """Returns (plate, figure, alpha) at twice the source size. plate has no people; figure is her, alpha its cover."""
    f = src.astype(np.float32)
    big = np.clip(cv2.resize(f, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC), 0, 255)
    shp = big.shape
    h, w = shp[:2]

    # ---- the plate
    plate = big.copy()
    # the young man out of the doorway: the dark of the room beyond above, its floor below
    inner = [(1066, 90), (1141, 68), (1140, 694), (1066, 640)]
    c = cover(shp, inner, smooth=False)
    yy = np.mgrid[0:h, 0:w][0].astype(np.float32) / S
    col = np.empty((h, w, 3), np.float32)
    dark = np.array([11, 17, 21], np.float32)
    floor = np.array([17, 28, 40], np.float32)
    t = np.clip((yy - 560) / 40.0, 0, 1)[..., None]
    col[:] = dark * (1 - t) + floor * t
    col += cv2.GaussianBlur(np.random.default_rng(3).normal(0, 2.0, (h, w)).astype(np.float32), (0, 0), 1.2)[..., None]
    plate = over(plate, (0, 0, 0), np.zeros(shp[:2]))
    plate = plate * (1 - c[..., None]) + col * c[..., None]
    # the door edge and handle: the door's own strip is redrawn as one plain strip (the hand on it goes)
    strip = [(1037, 100), (1067, 90), (1067, 640), (1037, 620)]
    plate = over(plate, (15, 27, 41), cover(shp, strip, smooth=False))
    plate = over(plate, INK, line(shp, [(1066, 90), (1066, 300), (1066, 640)], 2.0))
    # her left lower arm out of the bed: each row carried across from the bed beside it
    arm = cover(shp, [(766, 540), (840, 536), (856, 600), (862, 700), (866, 768), (784, 768), (790, 660), (776, 600)])
    xx_ = np.arange(w)
    axis = 770 * S
    mirrored = np.where(xx_ > axis, 2 * axis - xx_, xx_)
    shifted = plate[:, mirrored]                                  # mirrored at the arm's left edge: no seam
    a = cv2.GaussianBlur(cv2.dilate(arm, np.ones((7, 7), np.uint8)), (0, 0), 1.5)[..., None]
    plate = plate * (1 - a) + shifted * a
    # her head, hair and upper body out of the wall (only a rim of this can ever show)
    fig_poly = [(748, 196), (766, 140), (826, 92), (880, 76), (945, 82), (1000, 118), (1024, 180), (1028, 250),
                (1006, 320), (978, 370), (1004, 420), (1040, 446), (1058, 500), (1060, 610), (1046, 660),
                (1052, 768), (792, 768), (796, 640), (776, 600), (764, 540), (768, 470), (786, 430), (846, 408),
                (822, 360), (792, 322), (776, 270), (770, 248), (746, 262)]
    hole = cv2.dilate((cover(shp, fig_poly) > 0.02).astype(np.uint8), np.ones((11, 11), np.uint8))
    hole &= (np.mgrid[0:h, 0:w][0] < 540 * S).astype(np.uint8)
    hole &= (np.mgrid[0:h, 0:w][1] < 1037 * S).astype(np.uint8)
    small = cv2.resize(np.clip(plate, 0, 255).astype(np.uint8), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    filled = cv2.inpaint(small, cv2.resize(hole, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_NEAREST), 9, cv2.INPAINT_NS)
    filled = cv2.resize(filled, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    plate = plate * (1 - hole[..., None]) + filled * hole[..., None]
    plate = over(plate, (14, 24, 36), line(shp, [(1020, 70), (1019, 200), (1017, 330), (1016, 440)], 1.8))   # the door frame

    # ---- the figure: what stays of the still (back, right arm, plait end)
    keep = cover(shp, [(806, 470), (1045, 470), (1058, 505), (1060, 610), (1046, 660), (1040, 700), (1050, 768),
                       (861, 768), (856, 668), (852, 590), (856, 540), (826, 520)], smooth=False)
    keep = np.maximum(keep, line(shp, [(857, 545), (853, 592), (857, 668), (862, 768)], 2.4))
    fig = over(big.copy(), INK, line(shp, [(857, 545), (853, 592), (857, 668), (862, 768)], 2.4))
    al = keep.copy()

    # ---- her raised left arm: upper arm down to the elbow, forearm back up to the cloth at her face
    arm = [(846, 432), (806, 478), (762, 540), (738, 556), (744, 480), (758, 420), (768, 370), (800, 368),
           (796, 420), (782, 478), (806, 456), (846, 432)][:-1]
    arm = [(852, 440), (826, 486), (786, 560), (756, 612), (726, 626), (706, 604), (710, 560), (726, 480),
           (748, 400), (760, 356), (796, 354), (798, 390), (780, 462), (764, 540), (796, 480), (822, 434)]
    fig, al = shape(fig, al, arm, SKIN, lit=[(710, 560), (748, 400), (764, 356), (772, 360), (750, 450), (728, 570),
                                             (722, 610)], lit_colour=SKIN_LIT)
    fig = over(fig, INK, line(shp, [(758, 548), (748, 590), (728, 606)], 2.0, taper=True))        # the crook of the elbow
    for y0, x0 in ((398, 752), (408, 750)):           # two thin gold bangles
        fig = over(fig, (70, 130, 170), line(shp, [(x0 - 4, y0 - 4), (x0 + 18, y0 + 6), (x0 + 42, y0 + 3)], 3.0))
    sleeve = [(806, 462), (840, 424), (872, 446), (846, 500), (818, 548), (796, 556), (768, 540), (776, 514)]
    fig, al = shape(fig, al, sleeve, BLOUSE, lit=[(776, 514), (840, 424), (852, 432), (800, 512), (780, 540)],
                    lit_colour=(86, 64, 40))
    cuff = [(782, 518), (828, 546), (818, 562), (808, 564), (768, 542), (772, 532)]
    fig, al = shape(fig, al, cuff, GOLD, ink=2.2)

    # ---- the end of the sari drawn over her bowed head
    veil = [(884, 118), (938, 122), (984, 150), (1014, 196), (1024, 256), (1018, 316), (1012, 370), (1030, 420),
            (1056, 478), (1060, 536), (1050, 572), (1006, 560), (960, 582), (905, 566), (858, 584), (818, 560),
            (806, 500), (796, 444), (780, 408), (750, 384), (738, 350), (756, 318), (748, 280), (752, 236),
            (772, 188), (808, 148), (842, 126)]
    fig, al = shape(fig, al, veil, TEAL, ink=3.0,
                    lit=[(752, 236), (790, 164), (842, 128), (884, 120), (850, 160), (806, 214), (786, 290),
                         (762, 320), (750, 280)], lit_colour=TEAL_LIT,
                    shade=[(1012, 200), (1024, 260), (1012, 370), (1056, 480), (1050, 568), (1006, 556), (990, 480),
                           (962, 390), (986, 300), (990, 220)], shade_colour=TEAL_SHADE)
    c = cover(shp, veil)
    # gold border along the hem and down the front edge
    hem = [(1046, 556), (1006, 544), (960, 566), (905, 550), (858, 566), (824, 544), (814, 500), (804, 446),
           (788, 410), (760, 386), (750, 352), (768, 318), (760, 280), (766, 236), (784, 196), (816, 160), (848, 140)]
    g_cov = line(shp, hem, 9.0) * c
    fig = over(fig, GOLD, g_cov)
    fig = over(fig, INK, np.clip(line(shp, hem, 12.0) * c - line(shp, hem, 8.6), 0, 1) * 0.8)
    # folds: from the crown, round the head, gathering where she holds the cloth to her face
    for pts, wd, col_ in (
            ([(878, 130), (932, 190), (956, 270), (942, 350), (964, 420), (1008, 500), (1014, 540)], 3.2, INK),
            ([(852, 140), (830, 210), (842, 286), (822, 330), (786, 346)], 2.8, INK),
            ([(900, 134), (976, 210), (988, 300), (978, 372)], 2.2, INK),
            ([(876, 250), (864, 320), (828, 366), (786, 372)], 2.4, INK),
            ([(880, 372), (872, 440), (884, 520), (878, 556)], 2.4, INK),
            ([(940, 448), (952, 500), (950, 556)], 2.0, INK),
            ([(890, 134), (944, 196), (968, 272), (956, 346)], 5.0, TEAL_LIT)):
        fig = over(fig, col_, line(shp, pts, wd, taper=True) * c)
    # the bunch of cloth held to her mouth and eyes, over the wrist
    bunch = [(746, 318), (780, 306), (812, 322), (818, 356), (800, 386), (772, 392), (748, 378), (736, 350)]
    fig, al = shape(fig, al, bunch, TEAL, ink=2.6,
                    lit=[(748, 320), (780, 308), (796, 318), (762, 332), (742, 352)], lit_colour=TEAL_LIT)
    for pts in ([(752, 326), (772, 344), (776, 374)], [(786, 312), (792, 336), (810, 354)]):
        fig = over(fig, INK, line(shp, pts, 2.2, taper=True))
    # her hand closed on the cloth: the back of the hand and four curled fingers
    palm = [(752, 362), (766, 346), (792, 344), (804, 360), (800, 384), (780, 394), (760, 388)]
    fig, al = shape(fig, al, palm, SKIN, ink=2.4, lit=[(754, 362), (766, 348), (772, 372), (762, 386)], lit_colour=SKIN_LIT)
    for i in range(4):
        y = 338 + i * 11.5
        fin = [(742 + i, y), (752 + i, y - 4), (772, y - 1), (776, y + 6), (766, y + 9), (748 + i, y + 8)]
        fig, al = shape(fig, al, fin, SKIN_LIT if i < 2 else SKIN, ink=2.0)
    flap = [(736, 318), (770, 300), (806, 308), (796, 332), (768, 336), (744, 344)]
    fig, al = shape(fig, al, flap, TEAL, ink=2.4, lit=[(740, 320), (770, 304), (786, 312), (752, 334)], lit_colour=TEAL_LIT)
    return plate, np.clip(fig, 0, 255), al


def sob(k):
    """Lift of her shoulders, 0 to 1, at frame k of the shot: uneven sobs, a quick catch and a slower fall."""
    beats = (8, 33, 55, 88, 112, 134)
    size = (1.0, 0.7, 0.9, 0.6, 0.8, 0.5)
    v = 0.0
    for b, s in zip(beats, size):
        t = k - b
        if -5 <= t <= 0:
            v = max(v, s * (t + 5) / 5.0)
        elif 0 < t < 20:
            v = max(v, s * (1 - t / 20.0) ** 1.6 + (0.16 * s if 8 <= t <= 10 else 0.0))
    return float(min(1.0, v))


def state(layers, k):
    """The picture (twice source size) at shot frame k: her figure lifted by the sob, more at the head than below."""
    plate, fig, al = layers
    h, w = al.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    weight = np.clip((720 * S - yy) / (300.0 * S), 0, 1)
    lift = sob(k) * 7.0 * S * weight
    my = yy + lift
    fg = cv2.remap(fig, xx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    a = cv2.remap(al, xx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)[..., None]
    out = plate * (1 - a) + fg * a
    # the candle's light wavering
    n = 0.5 * np.sin(k * 0.83) + 0.3 * np.sin(k * 1.91 + 1.3) + 0.2 * np.sin(k * 3.37 + 0.4)
    gain = 1 + 0.06 * n * np.exp(-(((xx / S - 292) / 170) ** 2 + ((yy / S - 420) / 150) ** 2))
    return out * (0.95 * gain)[..., None]
