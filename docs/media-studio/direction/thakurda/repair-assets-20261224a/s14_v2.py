"""Scene 23 shot 14, v2 (review 20261224a findings 1-3): the hand with a thumb and a visible wrist, a tapered
forearm, a sleeve that sits under the sari, sari (not blouse and plait) below the hem, the young man kept in the
doorway. Otherwise v1: a truthful reaction shot painted from the from-behind still d3ba000d (the K2a source).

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
    # v2: the young man stays in the doorway (the still's own pixels); nothing in him is repainted
    door = plate.copy()
    door[:430 * S, 1037 * S:] = big[:430 * S, 1037 * S:]
    door[430 * S:, 1057 * S:] = big[430 * S:, 1057 * S:]
    door[430 * S:668 * S, 1037 * S:1057 * S] = big[428 * S:428 * S + 1, 1037 * S:1057 * S]    # the door goes on down behind her
    plate = door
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
    keep = cover(shp, [(960, 470), (1045, 470), (1058, 505), (1060, 610), (1046, 660), (1040, 700), (1050, 768),
                       (960, 768)], smooth=False)
    fig = big.copy()
    al = keep.copy()

    # ---- below the hem: the sari wrapped round her, with folds that run across, so nothing reads as two legs
    wrap = [(808, 470), (1040, 470), (1036, 560), (1026, 640), (1030, 700), (1040, 780), (812, 780), (806, 690),
            (800, 600), (806, 540)]
    fig, al = shape(fig, al, wrap, (60, 46, 22), ink=2.6,
                    lit=[(808, 540), (850, 560), (846, 660), (860, 780), (812, 780), (800, 600)], lit_colour=TEAL,
                    shade=[(990, 560), (1036, 560), (1030, 700), (1040, 780), (980, 780), (1000, 660)],
                    shade_colour=(42, 31, 14))
    for pts, wd in (([(806, 606), (880, 640), (960, 650), (1028, 628)], 2.4), ([(808, 668), (870, 706), (950, 724), (1034, 704)], 2.0),
                    ([(812, 724), (880, 756), (950, 776)], 2.0), ([(960, 596), (1000, 604), (1030, 590)], 1.6)):
        fig = over(fig, INK, line(shp, pts, wd, taper=True))
    band = [(800, 624), (870, 668), (955, 684), (1032, 662)]
    fig = over(fig, INK, line(shp, band, 15.0))
    fig = over(fig, GOLD, line(shp, band, 10.0))

    # ---- upper arm and sleeve first, so the sari's end lies over the shoulder and nothing floats
    upper = [(850, 430), (880, 470), (836, 520), (796, 570), (764, 618), (740, 634), (716, 624), (712, 600),
             (744, 552), (780, 500), (812, 452)]
    fig, al = shape(fig, al, upper, SKIN, shade=[(880, 470), (836, 520), (764, 618), (740, 634), (770, 580), (840, 490)],
                    shade_colour=(34, 50, 94))
    sleeve = [(852, 420), (888, 464), (842, 522), (806, 562), (756, 540), (790, 494), (820, 450)]
    fig, al = shape(fig, al, sleeve, BLOUSE, lit=[(756, 540), (790, 494), (822, 450), (830, 460), (796, 510), (772, 546)],
                    lit_colour=(90, 68, 43))
    fig = over(fig, INK, line(shp, [(758, 538), (782, 556), (806, 563)], 13.0))
    fig = over(fig, GOLD, line(shp, [(758, 538), (782, 556), (806, 563)], 8.5))

    # ---- the end of the sari drawn over her bowed head
    veil = [(884, 118), (938, 122), (984, 150), (1014, 196), (1024, 256), (1018, 316), (1012, 370), (1030, 420),
            (1052, 478), (1056, 536), (1048, 574), (1006, 562), (960, 588), (905, 570), (858, 590), (822, 566),
            (806, 500), (796, 444), (784, 400), (766, 360), (750, 320), (746, 278), (752, 236),
            (772, 188), (808, 148), (842, 126)]
    fig, al = shape(fig, al, veil, TEAL, ink=3.0,
                    lit=[(752, 236), (790, 164), (842, 128), (884, 120), (850, 160), (806, 214), (786, 290),
                         (762, 320), (750, 280)], lit_colour=TEAL_LIT,
                    shade=[(1012, 200), (1024, 260), (1012, 370), (1056, 480), (1050, 568), (1006, 556), (990, 480),
                           (962, 390), (986, 300), (990, 220)], shade_colour=TEAL_SHADE)
    c = cover(shp, veil)
    # a painted roundness: the far side falls into shadow, and the candle catches the near edge
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / S
    fall = np.clip((xx - 860) / 190.0, 0, 1) * 0.22 + np.clip((yy - 330) / 260.0, 0, 1) * 0.14
    fig = fig * (1 - (fall * c)[..., None])
    rim = np.clip(c - np.roll(c, 9 * S, axis=1), 0, 1)
    fig = over(fig, (44, 82, 124), cv2.GaussianBlur(rim, (0, 0), 5.0) * c * 0.55)
    hem = [(1044, 558), (1006, 546), (960, 572), (905, 554), (858, 572), (828, 550), (818, 500), (808, 444),
           (796, 402), (778, 362), (764, 320), (760, 278), (766, 236), (784, 196), (816, 160), (848, 140)]
    g_cov = line(shp, hem, 9.0) * c
    fig = over(fig, GOLD, g_cov)
    fig = over(fig, INK, np.clip(line(shp, hem, 12.0) * c - line(shp, hem, 8.6), 0, 1) * 0.8)
    for pts, wd, col_ in (
            ([(878, 130), (932, 190), (956, 270), (942, 350), (964, 420), (1008, 500), (1014, 544)], 3.2, INK),
            ([(852, 140), (830, 210), (842, 286), (822, 330), (790, 340)], 2.8, INK),
            ([(900, 134), (976, 210), (988, 300), (978, 372)], 2.2, INK),
            ([(876, 250), (864, 320), (834, 362), (792, 368)], 2.4, INK),
            ([(880, 372), (872, 440), (884, 520), (878, 560)], 2.4, INK),
            ([(940, 448), (952, 500), (950, 560)], 2.0, INK),
            ([(890, 134), (944, 196), (968, 272), (956, 346)], 5.0, TEAL_LIT)):
        fig = over(fig, col_, line(shp, pts, wd, taper=True) * c)

    # ---- the cloth she holds: the gathered end above her fist, and its loose tip below it
    gather = [(752, 300), (778, 292), (806, 300), (826, 322), (820, 350), (796, 356), (770, 344), (756, 326)]
    fig, al = shape(fig, al, gather, TEAL, ink=2.6,
                    lit=[(756, 300), (778, 294), (794, 304), (772, 322), (758, 320)], lit_colour=TEAL_LIT)
    for pts in ([(770, 300), (784, 320), (782, 344)], [(796, 302), (802, 324), (814, 344)]):
        fig = over(fig, INK, line(shp, pts, 2.0, taper=True))
    tail = [(794, 386), (816, 390), (830, 436), (822, 470), (810, 458), (798, 472), (796, 430)]
    fig, al = shape(fig, al, tail, TEAL, ink=2.4, shade=[(810, 390), (830, 436), (822, 470), (812, 440)], shade_colour=TEAL_SHADE)

    # ---- the forearm, tapering from the elbow to a narrow wrist, in front of the sari
    fore = [(712, 606), (708, 580), (718, 530), (738, 468), (750, 420), (753, 392), (752, 376), (778, 378),
            (777, 398), (778, 430), (772, 490), (764, 546), (756, 596), (742, 630), (722, 630)]
    fig, al = shape(fig, al, fore, SKIN, ink=2.6,
                    lit=[(710, 590), (720, 530), (750, 420), (753, 380), (761, 382), (758, 430), (738, 510), (722, 590)],
                    lit_colour=SKIN_LIT,
                    shade=[(778, 400), (772, 490), (756, 596), (742, 628), (750, 560), (766, 470)], shade_colour=(34, 50, 94))
    fig = over(fig, INK, line(shp, [(728, 620), (738, 606), (750, 598)], 1.8, taper=True))       # the elbow
    for y0 in (396, 405):                                                                          # two bangles
        fig = over(fig, INK, line(shp, [(749, y0 - 2), (763, y0 + 5), (779, y0 + 1)], 5.0))
        fig = over(fig, (70, 140, 185), line(shp, [(749, y0 - 2), (763, y0 + 5), (779, y0 + 1)], 3.0))

    # ---- her fist on the cloth: palm, four curled fingers and the thumb laid over the gathered end
    palm = [(753, 380), (748, 366), (750, 348), (762, 338), (784, 338), (798, 350), (796, 370), (786, 382), (772, 386)]
    fig, al = shape(fig, al, palm, SKIN, ink=2.4, lit=[(752, 376), (749, 352), (762, 340), (766, 356), (762, 374)],
                    lit_colour=SKIN_LIT)
    for i, (y, x0, x1) in enumerate(((338, 772, 809), (349, 774, 812), (360, 774, 810), (371, 772, 803))):
        fin = [(x0, y), (x0 + 12, y - 3), (x1 - 6, y - 1), (x1, y + 5), (x1 - 5, y + 11), (x0 + 10, y + 10), (x0, y + 9)]
        fig, al = shape(fig, al, fin, SKIN, ink=1.9,
                        lit=[(x0, y), (x0 + 12, y - 3), (x1 - 6, y - 1), (x0 + 14, y + 3), (x0, y + 4)], lit_colour=SKIN_LIT)
    thumb = [(752, 372), (750, 352), (755, 336), (764, 322), (773, 316), (780, 321), (777, 332), (771, 346),
             (770, 362), (766, 376)]
    fig, al = shape(fig, al, thumb, SKIN, ink=2.2, lit=[(752, 368), (751, 350), (758, 332), (772, 318), (764, 340), (760, 366)],
                    lit_colour=SKIN_LIT)
    fig = over(fig, (120, 150, 196), line(shp, [(771, 319), (775, 323), (773, 329)], 2.4))        # the thumbnail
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
