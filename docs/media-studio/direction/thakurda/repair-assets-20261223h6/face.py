"""Hand-painted face corrections of batch h6: one old man in S9, S12a and S13. All points are in still pixels (1344x768);
the painting is done on the 2x enlargement, so the drawn lines are as fine as the still's own."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'repair-assets-20261223h3'))
import recut as h3
from recut import *

WHITE, IRIS, PUPIL, STRAND = (243, 243, 244), (30, 54, 102), (10, 12, 18), (176, 168, 170)


# the face and neck of each still: nothing outside these outlines is changed by the face functions
FACE = {'s12': [(845,170),(1030,170),(1030,310),(1000,330),(996,345),(940,388),(930,430),(924,430),(918,372),(872,372),(810,352),(810,290)],
        's9': [(590,200),(752,200),(752,352),(590,352)], 's13': [(525,130),(810,130),(812,320),(790,360),(790,768),(560,768),(560,300),(525,290)]}


def P(pts): return [(x * S, y * S) for x, y in pts]


def curve(pts, closed=True, n=10):
    """Catmull-Rom points, so a painted shape has drawn curves and no corners but the ones doubled in `pts`"""
    p = np.array(pts, np.float32); m = len(p); o = []
    for i in range(m if closed else m - 1):
        a, b, c, d = (p[(i + k) % m] for k in (-1, 0, 1, 2)) if closed else (p[max(0, i - 1)], p[i], p[i + 1], p[min(m - 1, i + 2)])
        for f in np.arange(n) / n: o.append(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return [tuple(q) for q in o] + ([] if closed else [tuple(p[-1])])


def only(new, old, k): w = poly(old.shape, P(FACE[k]), feather=.1); w = w[..., None] if old.ndim == 3 else w; return old * (1 - w) + new * w
def shape(im, pts, col, feather=.9): return fill(im, P(pts), col, feather)
def line(im, pts, w=1.5, col=INK, strength=1.): return ink(im, P(pts), w * S, col, strength)
def disc(cx, cy, rx, ry=None, n=40): ry = ry or rx; return [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in np.linspace(0, 6.283, n, endpoint=False)]


def eye(im, opening, iris, r, squash=1., upper=None, w=2.2):
    """an almond opening, a brown iris under the upper lid, a pupil and one light"""
    im = shape(im, opening, WHITE); m = poly(im.shape, P(opening), feather=.6)[..., None]; e = im
    for k, c in ((1., (16, 28, 52)), (.86, IRIS), (.46, PUPIL)): e = shape(e, disc(iris[0], iris[1], r * k * squash, r * k), c, .5)
    e = shape(e, disc(iris[0] - .32 * r, iris[1] - .36 * r, .2 * r), (250, 250, 250)); im = im * (1 - m) + e * m
    im = line(im, opening + opening[:1], 1.0)
    return line(im, upper, w) if upper else im


def skin_to(im, ratio, a=None, hue=(2, 21), sat=110):
    """one skin: a gain per channel on skin pixels only, so shading and lines stay as drawn"""
    h = cv2.cvtColor(np.clip(im, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV); m = ((h[..., 0] >= hue[0]) & (h[..., 0] <= hue[1]) & (h[..., 1] > sat) & (h[..., 2] > 60)).astype(np.float32)
    if a is not None: m = m * (a > .5)
    m = cv2.GaussianBlur(m, (0, 0), .8)[..., None]
    return np.clip(im * (1 + (np.array(ratio, np.float32) - 1) * m), 0, 255).astype(np.float32)


def s12_face(fig, a):
    """S12a: shorter nose, almond brown eyes, the sheet's moustache; returns figure and alpha"""
    fig = fig.astype(np.float32).copy(); a = a.copy(); f0, a0 = fig.copy(), a.copy()
    skin = np.median(fig[240 * S:262 * S, 946 * S:951 * S].reshape(-1, 3), 0); dark = np.median(fig[285 * S:300 * S, 963 * S:972 * S].reshape(-1, 3), 0); lidc = skin * .5 + dark * .5
    # the nose drawn in towards its root
    yy, xx = np.mgrid[0:fig.shape[0], 0:fig.shape[1]].astype(np.float32) / S; st = lambda v: smoother_np(v); k = 1 / .80 - 1
    w = st((yy - 262) / 20) * (1 - st((yy - 314) / 10)) * (1 - st((xx - 903) / 24)) * st((xx - 835) / 12)
    sx, sy = xx + (xx - 905) * k * w, yy + (yy - 268) * k * w; mp = [(v * S).astype(np.float32) for v in (sx, sy)]
    fig = cv2.remap(fig, *mp, cv2.INTER_CUBIC); a = cv2.remap(a, *mp, cv2.INTER_LINEAR); nose = fig.copy()
    # the old moustache goes: skin inside the face, nothing outside it
    face = [(874,297),(916,284),(930,288),(945,303),(957,314),(964,338),(950,344.5),(934,339.5),(925,337),(905,331.5),(876,332),(873,328)]
    cheek = [(951,309),(962,315),(979,326),(979.5,330),(976,333),(963,338.8),(950,345),(934,352),(928,352),(938,340),(951,333),(954,325)]
    fig = shape(fig, face, skin); fig = shape(fig, cheek, dark); fig = line(fig, [(874.8,336),(874.2,326),(873.6,314),(874,303)], 1.7)
    fig = line(fig, [(981.6,292),(980.6,312),(979.5,325),(975,332),(963,338.5),(950,344.7),(940,349),(932,354)], 1.7)
    out = 1 - poly(a.shape, P([(812,292),(865,296),(867.6,301.2),(872.6,305),(872.6,330),(874,346),(812,350)]), feather=.8); a = a * out
    fig = shape(fig, [(876,318),(905,318),(930,321),(948,319),(956,314),(953,322),(940,326.5),(920,327),(900,325),(884,326),(876,325)], skin * .86, .9)   # its shade on lip and jaw
    # new moustache
    m = curve([(854,305.5),(854,305.5),(858,310.3),(863.5,311),(868.5,307.5),(872.5,301),(882,297),(900,289),(911,288.5),(922,292),(932,299.5),(941,307),(949,309.3),(955.5,306),(958.5,300),(958.5,300),(960,309),(955.5,316.5),(945,320.5),(931,321.8),(916,321),(904,319),(894,315.5),(889.5,316.5),(882,320),(873,321.3),(863.5,319.2),(857,313.5)])
    fig = shape(fig, m, WHITE); mm = poly(a.shape, P(m), feather=.9)
    low = shape(fig, curve([(852,310),(861,315),(872,316),(884,312.5),(894,310.5),(908,315),(928,317.5),(946,315.5),(957,308),(970,300),(970,335),(850,335)]), (226, 219, 220), .9) ; fig = fig * (1 - mm[..., None]) + low * mm[..., None]
    for q in ([(883,307),(877,313),(868,317)],[(887,309),(882,314.5),(876,318)],[(899,303),(905,310.5),(915,316)],[(911,299),(918,307),(930,314)],[(922,300),(931,308.5),(942,314)],[(895,309),(900,314),(907,317)],[(937,309),(944,313),(952,311.5)]): fig = line(fig, q, .9, STRAND)
    fig = line(fig, m + m[:1], 1.5); a = np.maximum(a, poly(a.shape, P(m), feather=.9)); ring = np.zeros(a.shape + (1,), np.float32)
    ring = ink(ring, P(m + m[:1]), 1.9 * S, (1.,)); a = np.maximum(a, ring[..., 0])
    n = poly(a.shape, P([(890,268),(880,268),(866.5,283),(865.6,291),(866.8,297),(869.6,300.3),(875.4,303.1),(881,304.2),(887.4,303),(893.2,298.6),(898.6,294.4),(905,293),(910.5,292),(915.5,286),(913,278),(908,272)]), feather=.7)[..., None]; fig = fig * (1 - n) + nose * n
    # eyes: the round balls go under lids
    fig = shape(fig, [(870.4,247),(871.4,238),(877,232),(882,231),(887,235.5),(889,243),(888.6,250),(885.5,257),(881,261.5),(876.5,260.5),(871.8,256)], lidc)
    fig = shape(fig, disc(927, 243.7, 16.8, 18.2), lidc); fig = shape(fig, [(909.5,247),(912,254),(918,260.6),(927,262.6),(936,260.4),(943,254),(945,247),(936,251),(918,251)], skin * .93)
    fig = line(fig, [(867.5,236),(870,243),(870.8,252),(871.6,262),(873,269)], 1.6)
    near = curve([(911.5,249),(911.5,249),(917,239.5),(926,236),(935,238.5),(943,248.5),(943,248.5),(937,254),(927,256.5),(917,254.5)]); far = curve([(872.6,249),(872.6,249),(875.5,241.5),(880.5,238.5),(885,241.5),(888.3,250),(888.3,250),(884.5,254.5),(880,256),(875.5,254)])
    fig = eye(fig, near, (926,246.2), 8.4, upper=curve([(910,250.5),(916.5,239.5),(926,235.6),(935.5,238),(944.5,249.5)], False), w=1.8)
    fig = eye(fig, far, (879.6,247.2), 7.6, .78, upper=curve([(871.6,250),(875,241),(880.5,237.9),(885.3,241),(889,251)], False), w=1.7)
    fig = line(fig, curve([(914,233.5),(922,229.5),(931,229.5),(939,234),(943,239)], False), .9, tuple(dark * .6)); fig = line(fig, curve([(874.5,236),(880,232.5),(885.5,236)], False), .8, tuple(dark * .6))
    # the black stub under the ear
    fig = shape(fig, [(981,297.5),(984.6,299.5),(985.6,310),(986.8,318),(983.5,318),(981.4,310)], dark * .93); fig = line(fig, [(984.4,298.5),(985.2,308),(986.6,319),(988.2,329)], 1.5)
    a = a * (1 - poly(a.shape, P([(986.2,300),(992,304),(992,322),(988.4,322),(987,312)]), feather=.6))
    return only(skin_to(fig, (1.25, 1.15, 1.05), a), f0, 's12'), only(a, a0, 's12')


def smoother_np(v): v = np.clip(v, 0, 1); return v * v * v * (v * (6 * v - 15) + 10)


def s12_collar(fig):
    """S12a: the folded shirt collar becomes the standing band of the sheet (costume, outside the face mask)"""
    grey, white, shade = np.median(fig[388 * S:398 * S, 950 * S:962 * S].reshape(-1, 3), 0), (240, 241, 242), (222, 215, 217)
    fig = shape(fig, [(933,387),(936,386),(960,376),(990,352),(1003,340),(1007,352),(1012,361),(1010,366),(996,383),(981,404),(966,424),(956,434),(946,432),(936,428),(931,429)], white)
    fig = shape(fig, [(990,384),(1010,364),(1013,365),(1010,380),(985,418),(975,418),(966,425)], grey)
    fig = shape(fig, [(911,396),(913,386),(921,370),(926,371),(930,390),(933,404),(933,430),(925,430),(919,424),(912,420)], shade)
    fig = shape(fig, [(927.5,371),(934.5,385),(932.5,392),(931,398)], (45, 74, 128))
    fig = shape(fig, curve([(934.5,386.5),(934.5,386.5),(960,376),(988,353),(1001,337),(1001,337),(1006.5,350),(1010,361),(1010,361),(986,384),(962,399.5),(935,409),(935,409)]), (228, 228, 230))
    fig = line(fig, [(935,386.5),(960,376),(988,353),(998.5,338)], 1.5); fig = line(fig, [(935,409),(962,399.5),(986,384),(1010,361)], 1.5); fig = line(fig, [(934.5,386.5),(934.2,398),(935,409),(933,420),(929,430)], 1.5)
    fig = line(fig, [(911,398),(920,406),(931.5,409.5)], 1.2); fig = line(fig, [(926.5,369),(931,384),(934,398)], 1.3); fig = line(fig, [(909.5,386),(910.5,397)], 1.5)
    return line(fig, [(991,381),(980,403),(966,425),(956,438)], 1.2)


def s9_face(fig):
    """S9: brown eyes as in the sheet, and the heavy bar of a moustache redrawn tapering to turned-up points"""
    fig = fig.astype(np.float32).copy(); skin = np.median(fig[262 * S:275 * S, 605 * S:630 * S].reshape(-1, 3), 0)
    for (cx, cy), r in (((626.3,237.4), 9.2), ((710.8,233.4), 9.4)):
        for k, c in ((1., (16, 28, 52)), (.87, IRIS), (.46, PUPIL)): fig = shape(fig, disc(cx, cy, r * k), c, .5)
        fig = shape(fig, disc(cx - .32 * r, cy - .36 * r, .2 * r), (250, 250, 250), .5)
    old = [(655,305.5),(645,302.5),(634,304),(624,310),(615,321),(609,326),(605,322),(606,313),(607,309.5),(603,309.5),(597,317),(596.5,330),(601,340),(611,346.5),(624,346),(634,341),(641,337),(655,336.5),(665,336),(671,336),(678,336),(690,336),(704,336.5),(712,341),(724,345),(736,344),(744,337),(746,326),(743,315),(737,308),(735.5,310),(738,317),(736,325),(732,326),(726,320),(716,310),(708,303),(697,300),(686,303),(678,310.5),(671,314),(664,311)]
    fig = shape(fig, old, skin)
    for q in (old[1:13], old[-8:-1], old[13:30]): fig = line(fig, q, 3.4, tuple(skin))                                   # the outer edge of the old outline
    L = [(671,313.3),(664,310.5),(656,305),(646,303.6),(636,307),(627,314),(618,319.5),(610,320),(604,316),(600.5,309.5),(600.5,309.5),(600.5,318),(605,326),(614,330.5),(626,331),(638,328.5),(650,327.5),(662,326),(671,322.5)]
    R = [(1342 - x, y) for x, y in L[::-1]]; R = [(x + (1.5 if y < 312 and x > 735 else 0), y) for x, y in R]
    m = curve(L + R[1:-1]); fig = shape(fig, m, WHITE); mm = poly(fig.shape, P(m), feather=.9)[..., None]
    low = shape(fig, curve([(598,316),(612,325.5),(630,325.5),(650,322),(671,317.5),(692,322),(712,325.5),(730,325.5),(744,316),(746,340),(596,340)]), (226, 219, 220), .9); fig = fig * (1 - mm) + low * mm
    for q in ([(655,310),(645,317),(633,323)],[(643,309),(633,317),(620,323)],[(631,315),(621,321),(610,322.5)],[(663,315),(655,320),(645,324)]):
        for s in (q, [(1342 - x, y) for x, y in q]): fig = line(fig, s, .9, STRAND)
    fig = shape(fig, curve([(612,333),(640,331),(671,326),(702,331),(730,333),(716,337),(690,335),(671,331),(650,335),(626,337)]), skin * .84, .9)      # its shade
    return line(fig, m + m[:1], 1.5)


def s13_face(fig, a):
    """S13 is nearest to the sheet: the stray strokes of the brows go, and the skin comes to that of S9"""
    fig = fig.astype(np.float32).copy(); f0 = fig.copy(); skin = np.median(fig[180 * S:190 * S, 640 * S:670 * S].reshape(-1, 3), 0); ik = (12, 28, 62)
    fig = shape(fig, [(643,192),(650,192),(649.5,196.5),(644,196.5)], skin); fig = shape(fig, [(677,195),(687,195),(692,212),(692,220),(686,221),(680,206)], skin); fig = shape(fig, [(612,214),(620,206),(624,203),(622,211),(616,219),(612,219)], skin)
    b = curve([(610.5,232),(610.5,232),(617,217),(628,204),(643,196.3),(655,195.6),(668,199),(679,204.5),(686.5,212.5),(687.5,218.5),(684,221),(672,218.5),(655,216.8),(636,219.5),(622,226)])
    fig = shape(fig, b, (244, 244, 245)); fig = line(fig, b + b[:1], 1.3, ik); fig = line(fig, [(738,216),(746,214.2),(753,216.2),(761,220.5)], 1.3, ik)
    return only(skin_to(fig, (1.45, 1.23, 1.03), a, hue=(2, 15), sat=150), f0, 's13')


def tone(im, w, g=1., gain=(1., 1., 1.)):
    """brightness curve by luma only (hue kept), then a colour gain, inside weight w"""
    Y = np.clip(im @ np.array([.114, .587, .299], np.float32), 4, 255) / 255; o = im * (Y ** (g - 1))[..., None] * np.array(gain, np.float32)
    w = w[..., None] if np.ndim(w) == 2 else w
    return im * (1 - w) + np.clip(o, 0, 255) * w
