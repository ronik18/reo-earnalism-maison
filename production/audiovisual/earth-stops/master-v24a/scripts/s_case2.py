"""Version 9, lane A (master folder v24): copy of master-v23c/scripts/s_case2.py; shot 19 changed.

Shots 15, 16, 18 and 19 (contract es04): the film's one muted globe with today's clouds turning with the ground (P03),
a shaded, textured cross-section for the radii (P04), a lifted background and a textured, lit egg and inset sphere (P13,
P06), softer shaded dial (P29), sentences held long enough (L5).  Every schematic keeps "not to scale"."""
import math
from functools import lru_cache

import cv2
import numpy as np

import cues_v23c as Q
import s_core
from look_v23c import *  # noqa: F401,F403

SUN = unit((0.46, 0.30, 0.84))                  # one sun for the whole of the slow case
C2, R2 = (722.0, 602.0), 478.0                  # 956 px tall; over a third of the frame
FLAT = 6356.752 / 6378.137                      # WGS 84
LAT0, LON0 = 8.0, 62.0
W0, W1 = 8.0, 1.6                               # screen rate, degrees a second: it falls, never to nought
CLOUD_NOTE = "today's clouds, for place only"


def total():
    return (Q.frames(15) + Q.frames(16)) / FPS


def slow_spin(T):
    return W0 * T - (W0 - W1) * T * T / (2 * total())


def rate(T):
    return (W0 - (W0 - W1) * T / total()) / W0


def slow_globe(img, T):
    globe(img, C2[0], C2[1], R2, LAT0, LON0, slow_spin(T), sun=SUN, flat=FLAT)


def shot15(i):
    t = i / FPS
    img = sky()
    slow_globe(img, t)
    s = ease(t, 0.8, 1.7)                                    # the tile shrinks into the corner tag
    name = "Case 2: a slow fade"
    if s < 1:
        px = int(round(lerp(76, 56, s)))
        w = width_of(name, "m", px)
        x0, y0 = lerp(C2[0] - w / 2 - 34, 110, s), lerp(C2[1] - 70, 67, s)
        x1, y1 = x0 + w + lerp(68, int(136 + width_of(name, "m", 56) + 27) - 110 - width_of(name, "m", 56), s), y0 + lerp(140, 83, s)
        inside(name + " (tile)", x0 - 1, y0 - 1, x1 + 1, y1 + 1)
        rrect(img, (x0, y0, x1, y1), 14, fill_a=0.94)
        text(img, name, (x0 + x1) / 2, (y0 + y1) / 2 + px * 0.35, px, INK, align="centre", shadow=0)
    else:
        tag(img, name)
    dial(img, (1530.0, 430.0), 150.0, rate(t), ease(t, 1.1, 1.5))
    build(img, i, [("depends", Q.on(15, "depends"))], 1530, 752, 72, align="centre")
    build(img, i, [("how slowly", Q.on(15, "how"))], 1530, 844, 72, align="centre")
    text(img, CLOUD_NOTE, 1800, 996, 46, NOTE, align="right")
    return img


def section(img, c, A, B, bulge, alpha):
    """The meridian cut of the Earth, much flattened on purpose: a solid, shaded slab showing crust, rock and core; the
    part that stands outside the polar radius is lit amber as the bulge is named."""
    if alpha <= 0.003:
        return
    x0, y0, x1, y1, pm = _section_patch(tuple(c), A, B, float(bulge))
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - pm[..., 3:] * alpha) + pm[..., :3] * alpha


@lru_cache(maxsize=2)                                   # the cut is still for most of the shot: computed once per worker
def _section_patch(c, A, B, bulge):
    ss = 2
    x0, y0, x1, y1 = int(c[0] - A - 30), int(c[1] - B - 30), int(c[0] + A + 40), int(c[1] + B + 44)
    xs = x0 + (np.arange((x1 - x0) * ss, dtype=np.float32) + 0.5) / ss - c[0]
    ys = y0 + (np.arange((y1 - y0) * ss, dtype=np.float32) + 0.5) / ss - c[1]
    X, Y = np.meshgrid(xs, ys)
    q = np.sqrt((X / A) ** 2 + (Y / B) ** 2)
    out = np.zeros(X.shape + (4,), np.float32)

    def put(mask_alpha, colour):
        a = mask_alpha[..., None]
        out[..., :3] = out[..., :3] * (1 - a) + colour * a
        out[..., 3:] = out[..., 3:] * (1 - a) + a

    aa = lambda d: np.clip(0.5 - d * ss, 0, 1)
    for k in range(18, 0, -1):                               # the slab's thickness, seen a little from the upper left
        qk = np.sqrt(((X - k * 1.0) / A) ** 2 + ((Y - k * 1.25) / B) ** 2)
        put(aa((qk - 1) * min(A, B)), np.array(c8(14, 30, 52), np.float32) * (1.1 - 0.02 * k))
    u, v = X / A, Y / B
    rock = s_core.tex(u * 0.55 + 0.2, v * 0.55 + 0.6)
    fine = s_core.tex(u * 1.7, v * 1.7 + 0.4)
    col = np.array(c8(118, 80, 56), np.float32) + (rock[..., None] - 0.5) * np.array(c8(150, 104, 70), np.float32)
    col = col + (fine[..., None] - 0.5) * 0.14
    col = col * (1.14 - 0.30 * q[..., None])
    liq = np.array(c8(206, 108, 30), np.float32) + (s_core.tex(u * 1.2, v * 3.0) - 0.5)[..., None] * np.array(c8(110, 90, 40), np.float32)
    col = np.where((q < s_core.ROC)[..., None], liq, col)
    col = np.where((q < s_core.RIC)[..., None], np.array(c8(244, 206, 124), np.float32), col)
    edge = np.exp(-((q - s_core.ROC) * min(A, B) / 2.4) ** 2)[..., None]
    col = col * (1 - edge) + np.array(c8(255, 198, 112), np.float32) * edge
    sea = smooth(0.945, 0.952, q)[..., None]
    seacol = np.array(c8(36, 92, 148), np.float32) + (fine[..., None] - 0.5) * 0.14
    col = col * (1 - sea) + seacol * sea
    # light from the upper left on the face and along its rim
    face = 1.0 + 0.18 * np.clip((-u * 0.7 - v * 0.7), -1, 1)
    col = np.clip(col * face[..., None], 0, 1)
    rim = np.exp(-((q - 1) * min(A, B) / 3.0) ** 2) * np.clip(0.55 - u * 0.6 - v * 0.6, 0, 1)
    col = col + rim[..., None] * np.array(c8(120, 170, 220), np.float32)
    if bulge > 0:                                            # what stands outside the polar radius
        outer = aa((q - 1) * min(A, B)) * np.clip(0.5 + (np.hypot(X, Y) - B) * ss, 0, 1)
        col = col * (1 - (outer * bulge)[..., None]) + np.array(c8(250, 184, 72), np.float32) * (outer * bulge)[..., None]
    put(aa((q - 1) * min(A, B)), col)
    out[..., :3] *= (out[..., 3:] > 0)
    pm = np.dstack([out[..., :3] * out[..., 3:], out[..., 3:]]).astype(np.float32)
    pm = cv2.resize(pm, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    return x0, y0, x1, y1, pm


def shot16(i):
    t = i / FPS
    T = Q.frames(15) / FPS + t
    img = sky()
    slow_globe(img, T)
    cx, cy = C2
    lat = math.radians(LAT0)
    eq = ease(t, 2.69, 3.6)
    if eq > 0:                                               # the equator on the globe, as its radius is named
        pts = [(cx + R2 * math.sin(q), cy + R2 * FLAT * math.sin(lat) * math.cos(q))
               for q in np.linspace(-math.pi / 2, -math.pi / 2 + math.pi * eq, 160)]
        bul = ease(t, 11.6, 12.4) * (0.65 + 0.35 * math.cos((t - 8.0) * 2.6))
        stroke(img, [pts], 5.0 + 6.0 * bul, AMBER, 0.95, glow=0.35 + 0.5 * bul)
    po = ease(t, 7.57, 8.3)
    if po > 0:                                               # the pole-to-pole axis, as the polar radius is named
        top = cy - R2 * FLAT * math.cos(lat)
        stroke(img, dashes([(cx, cy), (cx, cy - (cy - top) * po)], 18, 12), 4.0, INK, 0.9)
        lit_ball(img, (cx, cy - (cy - top) * po), 10, INK, alpha=po)
    tag(img, "Case 2: a slow fade")
    dial(img, (1530.0, 430.0), 150.0, rate(T), 1 - ease(t, 0.9, 1.5))
    gone = 1 - ease(t, 0.3, 0.9)
    text(img, "depends", 1530, 752, 72, INK, gone, align="centre")
    text(img, "how slowly", 1530, 844, 72, INK, gone, align="centre")
    c, A, B = (1520.0, 560.0), 272.0, 233.6                  # the inset: the oblateness, much exaggerated
    a = ease(t, 1.6, 2.2)
    if a <= 0:
        return img
    grow = ease(t, 8.0, 9.4)                                 # a circle becomes the flattened shape
    A1, B1 = lerp(253.0, A, grow), lerp(253.0, B, grow)
    section(img, c, A1, B1, 0.92 * ease(t, 11.6, 12.4) * grow, a)
    stroke(img, dashes(ellipse(c, B1, B1), 12, 10), 2.6, INK, 0.75 * a * grow)
    text(img, "schematic, not to scale", c[0], 934, 48, NOTE, a, align="centre")
    e = ease(t, 2.69, 3.4)
    if e > 0:
        stroke(img, [[c, (c[0] + A1 * e, c[1])]], 9.0, c8(20, 12, 4), 0.6 * a)
        stroke(img, [[c, (c[0] + A1 * e, c[1])]], 5.0, AMBER, a)
        lit_ball(img, c, 9, INK, alpha=a)
        lit_ball(img, (c[0] + A1 * e, c[1]), 9, AMBER, alpha=a)
    text(img, "6,378 km", c[0] + 188, c[1] - 24, 50, INK, ease(t, 4.13, 4.5), face="s", align="centre")
    q = ease(t, 7.57, 8.1)
    if q > 0:
        stroke(img, [[c, (c[0], c[1] - B1 * q)]], 9.0, c8(20, 12, 4), 0.6 * a)
        stroke(img, [[c, (c[0], c[1] - B1 * q)]], 5.0, INK, a)
        lit_ball(img, (c[0], c[1] - B1 * q), 9, INK, alpha=a)
    text(img, "6,357 km", c[0], 262, 56, INK, ease(t, 8.61, 9.0), face="s", align="centre")
    d = ease(t, 13.1, 13.45)
    if d > 0:
        stroke(img, [[(c[0] + (A1 + B1) / 2, c[1]), (c[0] + (A1 + B1) / 2, 814)]], 2.6, INK, d)
        lit_ball(img, (c[0] + (A1 + B1) / 2, c[1]), 7, INK, alpha=d)
        text(img, "about 21 km", 1800, 858, 56, INK, d, face="s", align="right")
    return img


# ------------------------------------------------------------------ 18 and 19: rock keeps pace, then does not
BG_C, BG_R = (760.0, 560.0), 560.0              # the planet behind the insets, readable (P06, P13)
EGG_C, EGG_R = (540.0, 560.0), 344.0


def background(img, T):
    globe(img, BG_C[0] + 150.0, BG_C[1], BG_R, LAT0, LON0 + 40, 0.55 * T, sun=SUN, flat=FLAT, gain=0.60, lift=0.06)


def shade_behind(img, c, r, amount=0.72):
    """A soft shadow round an inset, so that it stands clear of the planet behind it."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot(xx - c[0], yy - c[1])
    img *= (1 - amount * (1 - smooth(r, r * 1.32, d)))[..., None]


def shell(img, c, a, b, alpha=1.0, pale=0.0, inner=None):
    """The sea as a translucent shell round the body: outline a x b, drawn only outside the solid."""
    ell = ellipse(c, a, b)
    fill(img, ell, tuple(lerp(np.array(c8(34, 100, 170)), np.array(c8(110, 170, 224)), pale)), 0.80 * alpha,
         holes=[(c, inner)] if inner else [])
    stroke(img, [ell], 3.2, c8(176, 214, 250), 0.95 * alpha)


def egg(img, T, f, alpha=1.0, spin_deg=0.0):
    """The planet as an inset, much flattened (ratio f), cut open: a textured, lit globe with today's sea and land."""
    c, R = EGG_C, EGG_R
    base = img.copy()
    shade_behind(base, c, R * 1.10)
    A, B = R / math.sqrt(f) , R * math.sqrt(f)
    sea_a, sea_b = R * (1.055 + 0.62 * (1 - f) * 0.5), R * (1.055 - 0.62 * (1 - f) * 0.5)
    glow = ellipse(c, sea_a, sea_b)
    grad_fill(base, glow, c8(74, 148, 214), c8(12, 40, 88), (c[0] - sea_a * 0.7, c[1] - sea_b * 0.7),
              (c[0] + sea_a * 0.6, c[1] + sea_b * 0.7), 0.92)
    globe(base, c[0], c[1], A, LAT0, LON0 - 62, spin_deg, sun=SUN, clouds=0.0, flat=B / A, gain=1.34)
    stroke(base, [glow], 3.0, c8(166, 208, 248), 0.9)
    wedge_flat(base, T, c, A, B / A)
    img[:] = img * (1 - alpha) + base * alpha


def wedge_flat(img, T, c, R, flat):
    """shot 14's cutaway on a flattened body: draw the cut on a round copy and squash it."""
    pad = int(R + 8)
    x0, y0 = int(c[0]) - pad, int(c[1]) - pad
    canvas = np.zeros((H, W, 3), np.float32)
    mask = np.zeros((H, W, 3), np.float32) + 1.0
    s_core.wedge(canvas, T, c=(c[0], c[1]), r=R)
    s_core.wedge(mask, T, c=(c[0], c[1]), r=R)
    cover = 1.0 - np.clip(mask - canvas, 0, 1)[..., :1]                    # alpha of the cut, recovered
    M = np.float32([[1, 0, 0], [0, flat, c[1] * (1 - flat)]])
    canvas = cv2.warpAffine(canvas, M, (W, H), flags=cv2.INTER_LINEAR)
    cover = cv2.warpAffine(cover[..., 0], M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    img[:] = img * (1 - cover) + canvas


def pace(i):
    return ease(i / FPS, 1.8, 11.4)


def egg_flat(i):
    return lerp(0.80, 0.965, pace(i))


def rate18(i):
    return lerp(rate(total()), 0.12, pace(i))


def scene18(i, T):
    img = sky()
    background(img, T)
    f = egg_flat(i)
    stroke(img, dashes(ellipse(EGG_C, EGG_R / math.sqrt(0.80) * 1.07, EGG_R * math.sqrt(0.80) * 1.07), 12, 10), 3.0, INK,
           0.7 * ease(i / FPS, 0.3, 0.9))
    egg(img, T, f, spin_deg=16.0 * T)
    return img


def shot18(i):
    t = i / FPS
    img = scene18(i, t)
    a = fr(i, Q.at(18, "flow") - 6) * (1 - fr(i, Q.at(18, "slowly") - 14))
    if a > 0:
        leader(img, (EGG_C[0] + 96, EGG_C[1] + 120), (1366, 640), a)
        text(img, "rock can flow", 1382, 658, 60, INK, a, face="s")
    for k, (s, w) in enumerate((("slowly enough", "slowly"), ("for the rock", "for"), ("to keep pace", "to"))):
        build(img, i, [(s, Q.on(18, w))], 1560, 600 + 74 * k, 60, face="s", align="centre")
    tag(img, "Case 2: a slow fade")
    dial(img, (1560.0, 300.0), 112.0, rate18(i), 1.0)
    text(img, "schematic, not to scale", EGG_C[0], 1000, 48, NOTE, align="centre")
    text(img, "night side lightened", 1800, 996, 46, NOTE, align="right")
    return img


CAP19 = ["faster than rock can flow", "(schematic, not to scale,", "not a prediction)"]
BOX19 = (216, 196, 904, 884)                     # the inset's panel
IN_C, IN_R = (560.0, 540.0), 236.0


def shade_behind_ring(layer, c, a, b):
    """The solid's shadow on the water just outside it."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = math.sqrt(a * b)
    d = r * np.hypot((xx - c[0] - 7) / a, (yy - c[1] - 9) / b)
    layer *= (1 - 0.55 * (1 - smooth(r - 2, r + 22, d)))[..., None]


ROCK_A, ROCK_B = IN_R + 10, IN_R - 10          # wider than tall: the bulge the solid keeps, exaggerated


# V9, lane A (W8-15): the solid is drawn as the film's own cut-away, seen face on: the cut face of the whole body, with the
# mantle, liquid outer core and inner core in the colours and grain of s_core.wedge, which shot 18's egg shows just before.
# No surface and no map (es04).  It is still: the outer core's streaks are held as they stand when shot 18 ends.
@lru_cache(maxsize=1)
def _rock_patch():
    """The solid of the inset: an oblate cross-section, its layers concentric."""
    ss = 2
    x0, y0 = int(IN_C[0] - ROCK_A - 4), int(IN_C[1] - ROCK_B - 4)
    x1, y1 = int(IN_C[0] + ROCK_A + 5), int(IN_C[1] + ROCK_B + 5)
    X, Y = np.meshgrid(x0 + (np.arange((x1 - x0) * ss, dtype=np.float32) + 0.5) / ss - IN_C[0],
                       y0 + (np.arange((y1 - y0) * ss, dtype=np.float32) + 0.5) / ss - IN_C[1])
    u, v = (X / ROCK_A).astype(np.float32), (-Y / ROCK_B).astype(np.float32)
    rho = np.sqrt(u * u + v * v)
    ric, roc, t = s_core.RIC, s_core.ROC, Q.frames(18) / FPS
    rock, fine = s_core.tex(u * 0.9 + 0.13, v * 0.9 + 0.31), s_core.tex(u * 2.6, v * 2.6 + 0.5)
    col = np.array(c8(62, 38, 28), np.float32) + (rock[..., None] - 0.45) * np.array(c8(150, 96, 60), np.float32)
    col = col + (fine[..., None] - 0.5) * 0.16
    col = np.where((rho > 0.80)[..., None], col * np.array((0.86, 0.90, 0.92), np.float32), col)
    th = np.arctan2(v, u)
    def streak(a):
        sw = a / math.pi * 1.6 + 0.055 * np.sin(rho * 34 - t * 2.4 + a * 6) + t * 0.085
        return s_core.tex(sw.astype(np.float32), (rho * 2.2 + 0.05 * np.sin(a * 9 + t * 1.9)).astype(np.float32))

    k = smooth(math.pi / 3, 2 * math.pi / 3, np.abs(th))              # a whole turn has no seam in it
    flow = streak(th) * (1 - k) + streak(np.mod(th, 2 * math.pi)) * k
    hot = 1 - smooth(ric, roc, rho)
    liq = np.array(c8(168, 62, 10), np.float32) + np.array(c8(70, 70, 24), np.float32) * hot[..., None]
    liq = liq + smooth(0.42, 0.72, flow)[..., None] * np.array(c8(86, 96, 46), np.float32)
    col = np.where((rho < roc)[..., None], liq, col)
    edge = np.exp(-((rho - roc) * ROCK_B / 2.6) ** 2)[..., None]
    col = col * (1 - edge) + np.array(c8(255, 196, 108), np.float32) * edge
    face = 0.42 + 0.62 * float(np.array(s_core.LIGHT)[2])              # the shade of a face turned to the viewer
    shade = np.where(rho < roc, 0.55 + 0.45 * face, face * (1.06 - 0.16 * rho * rho))
    out = col * shade[..., None]
    zb = np.sqrt(np.clip(ric * ric - rho * rho, 0, None))             # the inner core, a solid sphere
    lam = np.clip(np.stack([u, v, zb], -1) / ric @ np.array(s_core.LIGHT, np.float32), 0, 1)
    ball = np.array(c8(255, 224, 140), np.float32) * (0.42 + 0.66 * lam)[..., None] + (lam ** 18)[..., None] * 0.20
    out = np.where((rho < ric)[..., None], ball, out)
    crust = smooth(0.968, 0.976, rho)[..., None]                       # the cut-away's thin skin
    out = out * (1 - crust) + np.array(c8(46, 92, 140), np.float32) * crust
    lip = smooth(0.988, 0.994, rho)[..., None]                         # and the cut edge catching the light
    out = out * (1 - lip) + np.array(c8(214, 224, 236), np.float32) * lip
    out = np.clip(out, 0, 1)
    a = np.clip(0.5 - (rho - 1) * ROCK_B * ss, 0, 1)
    pm = np.dstack([out * a[..., None], a]).astype(np.float32)
    return x0, y0, x1, y1, cv2.resize(pm, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)


def rock19(layer):
    x0, y0, x1, y1, pm = _rock_patch()
    layer[y0:y1, x0:x1] = layer[y0:y1, x0:x1] * (1 - pm[..., 3:]) + pm[..., :3]


def inset19(i, T):
    """The inset of the sudden-enough case: the solid keeps its shape; the sea heaped at the equator slides poleward."""
    t = i / FPS
    layer = np.zeros((H, W, 3), np.float32)
    heap = 1.0 - ease(i, Q.at(19, "move") - 6, Q.at(19, "poles") + 30)
    up = ease(t, 0.9, 3.4)                                    # the heap forms as "left ... heaped" is said
    pale = ease(i, Q.at(19, "heaped") - 8, Q.at(19, "heaped") + 14) * heap
    a = IN_R + 34 + 42 * up * heap
    b = IN_R + 34 - 10 * up * heap + 22 * (1 - heap)
    lit = tuple(lerp(np.array(c8(92, 168, 232)), np.array(c8(158, 208, 250)), pale))
    grad_fill(layer, ellipse(IN_C, a, b), lit, c8(10, 36, 84), (IN_C[0] - a * 0.75, IN_C[1] - b * 0.75),
              (IN_C[0] + a * 0.62, IN_C[1] + b * 0.72), 1.0)
    for k, (w, al) in enumerate(((10.0, 0.16), (4.0, 0.55))):        # light caught on the water's near side
        stroke(layer, [np.array(ellipse(IN_C, a - 12, b - 12))[70:120]], w, INK, al, glow=0.3)
    stroke(layer, [ellipse(IN_C, a, b)], 2.6, c8(176, 214, 250), 0.9)
    shade_behind_ring(layer, IN_C, ROCK_A, ROCK_B)
    rock19(layer)
    return layer


def shot19(i):
    t = i / FPS
    n18 = Q.frames(18)
    T = n18 / FPS + t
    u = ease(t, 0.15, 1.0)
    img = sky()
    background(img, T)
    if u < 1:                                                # the egg of shot 18 gives way to the inset
        old = img.copy()
        egg(old, T, egg_flat(n18 - 1), spin_deg=16.0 * T)
        img[:] = old * (1 - u) + img * u
    if u > 0:
        x0, y0, x1, y1 = BOX19
        rrect(img, BOX19, 20, fill_col=c8(8, 14, 24), fill_a=0.92, alpha=u)
        lay = inset19(i, T)
        m = (lay.max(axis=2) > 0.004)
        mask = cv2.GaussianBlur(m.astype(np.float32), (3, 3), 0)[..., None] * u
        img[:] = img * (1 - mask) + lay * u
    mv = fr(i, Q.at(19, "move") - 6, 10)
    if mv > 0:                                               # poleward, both ways from the equator
        r = IN_R + 84
        go = ease(i, Q.at(19, "move") - 4, Q.at(19, "poles") + 8)
        for a0, a1 in ((14, 62), (-14, -62), (166, 118), (194, 242)):
            arrow(img, arc(IN_C, r, a0, a0 + (a1 - a0) * max(0.15, go)), 9.0, SKY, mv)
    tag(img, "Case 2: a slow fade")
    dial(img, (1560.0, 300.0), 112.0, lerp(rate18(n18 - 1), 0.07, ease(t, 0.0, 2.0)), 1.0)
    first = Q.on(19, "faster")                        # the caption's words are fixed; it builds as it is spoken
    build(img, i, [(CAP19[0], first)], 1470, 590, 52, face="s", align="centre")     # W8-07: each card whole as it starts
    for k, s in enumerate(CAP19[1:], 1):
        build(img, i, [(s, first)], 1470, 590 + 66 * k, 52, face="s", align="centre")
    land = Q.at(19, "relative") - 6
    less = fr(i, Q.at(19, "less") - 6) * (1 - fr(i, land - 8, 8))        # L5: held until the next label
    if less > 0:
        leader(img, (IN_C[0] + IN_R + 40, IN_C[1] + 30), (978, 848), less)
        build(img, i, [("less to hold it there", Q.on(19, "less"))], 996, 866, 56, face="s", alpha=1 - fr(i, land - 8, 8))
    build(img, i, [("relative to the land", land)], IN_C[0], 958, 60, face="s", align="centre")
    text(img, "night side lightened", 1800, 996, 46, NOTE, align="right")
    # es04: shot 18's cutaway fades out here, so its caption stays, same place and size, until the full caption is up
    text(img, "schematic, not to scale", EGG_C[0], 1000, 48, NOTE, 1 - fr(i, first + 6, 6), align="centre")
    return img


SHOTS = {15: shot15, 16: shot16, 18: shot18, 19: shot19}
