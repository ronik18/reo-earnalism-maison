"""Shots 36, 42, 43, 45, 46 and 57 (contract es09, es10, es13): one pole-on view (one orientation, one sun, the film's
globe; P16), the Moon drawn from the NASA lunar maps (P15), labels timed to their words (L7).  Cloud cover only on shot
36, with its required caption (es09); the other stopped-Earth views are cloudless, so no weather is claimed for them."""
import math

import numpy as np

import cues_v24c as Q
from look_v24c import *  # noqa: F401,F403
from s_moon import LON0, MARK_LAT, SUN, coast, pol, sea

BIG_C, BIG_R = (1286.0, 548.0), 492.0           # the large pole-on framing
NOTE_PX = 55
SIDE_PX = 56        # "near side" and "far side": one size, small enough for the second to clear the sea's outline                                     # 40 px capital height (M1, W8-12)
ORB_C, ORB_R = (1240.0, 545.0), 390.0           # the framing that shows the Moon's whole ring
CLOUD = 0.78
# version 9 (P16): shots 42 and 43 use BIG_C and BIG_R too, so 36, 42, 43, the end of 46 and 57 are one framing


def pole(img, c, r, clouds=0.0):
    globe(img, c[0], c[1], r, 90.0, LON0, 0.0, sun=SUN, clouds=clouds)


def moon_ring(img, c, rm, a=1.0, phase=0.0, clear=None, gone=0.0):
    """The Moon's ring.  clear = (x0, y0) leaves no dash in the corner beyond that point, by `gone` (0..1): lettering there."""
    parts = dashes(ellipse(c, rm, rm, 361), 16, 14, phase=phase)
    if clear and gone > 0:
        inside_corner = [any(x > clear[0] and y > clear[1] for x, y in p) for p in parts]
        stroke(img, [p for p, n in zip(parts, inside_corner) if n], 2.4, NOTE, 0.55 * a * (1 - gone))
        parts = [p for p, n in zip(parts, inside_corner) if not n]
    stroke(img, parts, 2.4, NOTE, 0.55 * a)


def moon_at(img, c, rm, theta, r=34.0, alpha=1.0):
    if alpha <= 0.003:
        return
    x, y = pol(c, rm, theta)
    body("Moon", x - r, y - r, x + r, y + r)
    moon(img, x, y, r, sun=SUN, alpha=alpha)


def shot36(i):
    img = sky()
    pole(img, BIG_C, BIG_R, clouds=CLOUD)
    tag(img, "Case 3: no spin left")
    text(img, "The magnetic field", 136, 252, 72, INK, fr(i, Q.at(36, "magnetic") - 6), face="s")
    build(img, i, [("Without spin,", Q.on(36, "without"))], 136, 356, 56)
    build(img, i, [("does the field vanish?", Q.on(36, "magnetic", 2))], 136, 428, 56)
    d = fr(i, Q.at(36, "spin") - 6)
    dial(img, (224.0, 600.0), 72.0, 0.0, d, label="")
    text(img, "spin: none", 344, 622, 66, INK, d, face="s")
    text(img, "schematic", 136, 760, NOTE_PX, NOTE, d)
    text(img, "today's clouds, for place only", 136, 996, NOTE_PX, NOTE)
    return img


def shot42(i):
    n = Q.frames(42)
    img = sky()
    k = 1.025 - 0.025 * i / (n - 1)
    pole(img, BIG_C, BIG_R * k)
    tag(img, "Case 3: no spin left")
    panel_grow(img, i, [[("Not answered:", 6)], [("a core with no spin", Q.on(42, "core"))]],
                110, 760, 58, 76)
    text(img, "no answer", 136, 312, 76, INK, fr(i, Q.at(42, "answer") - 6), face="s")
    return img


MOON43 = 160.0


def shot43(i):
    t = i / FPS
    img = sky()
    c, r = BIG_C, BIG_R
    out = 600.0
    ring_a = fr(i, Q.at(43, "Moon") - 14, 12)
    b = ease(i, Q.at(43, "two") - 6, Q.at(43, "bulges") + 14)
    axis = MOON43
    if ring_a > 0:
        moon_ring(img, c, out, ring_a, phase=8 * t, clear=(1596, 952), gone=fr(i, 166, 6))
    ell = sea(img, c, r, axis, b, alpha=fr(i, Q.at(43, "two") - 6), kA=0.135)
    pole(img, c, r)
    theta = MOON43 + 0.6 * (t - 4.0)
    moon_at(img, c, out, theta, 36.0, ring_a)
    for side, word in ((0.0, "near"), (180.0, "far")):       # each bulge lights as it is named
        hit = fr(i, Q.at(43, word) - 6)
        if hit > 0 and b > 0.5:
            pts = [np.array(ellipse(c, r * 1.135, r * 1.012, 721, rot=axis))[k] for k in
                   (np.arange(-70, 71) + int(side * 2)) % 720]
            stroke(img, [np.array(pts)], 5.0, c8(214, 236, 255), 0.85 * hit, glow=0.35)
    tag(img, "Case 3: no spin left")
    panel_grow(img, i, [[("The sea", Q.on(43, "sea"))], [("and the Moon", Q.on(43, "and"))]], 110, 172, 54, 66)
    m = pol(c, out, theta)
    if ring_a > 0:
        text(img, "not to scale", 136, 424, NOTE_PX, NOTE, ring_a)
        leader(img, (m[0] - 44, m[1] - 6), (136 + width_of("not to scale", "m", NOTE_PX) + 16, 405), ring_a)
    nr = fr(i, Q.at(43, "near") - 6)
    if nr > 0:
        text(img, "near side", 136, 600, SIDE_PX, INK, nr, face="s")
        leader(img, pol(c, r * 1.135, axis + 20), (136 + width_of("near side", "s", SIDE_PX) + 18, 580), nr)
    e = fr(i, Q.at(43, "bulges") - 6)
    if e > 0:
        text(img, "exaggerated", 136, 692, NOTE_PX, INK, e)
        leader(img, pol(c, r * 1.06, axis + 26), (136 + width_of("exaggerated", "m", NOTE_PX) + 18, 674), e)
    fa = fr(i, 166, 6)   # 6.93 s: the onset of its own phrase, "and one on the far side" (proof review)
    if fa > 0:
        text(img, "far side", 1824, 1020, SIDE_PX, INK, fa, face="s", align="right")
        leader(img, pol(c, r * 1.135, axis + 180 + 14), (1772, 962), fa)
    return img


def shot45(i):
    n = Q.frames(45)
    t = i / FPS
    img = sky()
    c, r, rm = ORB_C, ORB_R, 488.0
    theta = 520.0 * i / (n - 1)                              # from where shot 44 has the Moon, round and on to 160
    moon_ring(img, c, rm, ease(t, 0.3, 1.2), phase=34 * t)
    sea(img, c, r, theta, ease(i, Q.at(45, "bulges") - 8, Q.at(45, "Moon") + 8))
    pole(img, c, r)
    mk = pol(c, r * math.cos(math.radians(MARK_LAT)), 180.0)
    # high tide when a bulge passes the coast
    near = abs((theta - 180.0 + 90.0) % 180.0 - 90.0)
    coast(img, mk, flash=max(0.0, 1 - near / 26.0) * fr(i, Q.at(45, "meet") - 6))
    moon_at(img, c, rm, theta, 38.0)
    if fr(i, Q.at(45, "coast") - 6) > 0:
        a = fr(i, Q.at(45, "coast") - 6)
        text(img, "coast", 136, 560, 66, INK, a, face="s")
        text(img, "schematic", 136, 630, NOTE_PX, NOTE, a)
        leader(img, (mk[0] - 20, mk[1]), (136 + width_of("coast", "s", 66) + 18, 540), a)
    tag(img, "Case 3: no spin left")
    a = fr(i, Q.at(45, "sky") - 6)
    panel(img, ["today:", "every 12 h 25 min"], 110, 186, 50, 64, alpha=a)
    first = Q.on(45, "about")                                 # L7
    panel_grow(img, i, [[("stopped Earth:", first)], [("about every", first), ("13.7 days", Q.on(45, "13.7"))]],
                110, 832, 52, 68)
    return img


def sun_marker(img, c, r, alpha):
    """The Sun, set aside: a small shaded Sun inside a dashed ring, struck through (its tides are left out)."""
    if alpha <= 0.003:
        return
    disc(img, c, r, c8(255, 176, 40), 0.9 * alpha, glow=0.6)
    lit_ball(img, c, r, c8(255, 232, 140), sun=(0.15, 0.2, 0.97), alpha=alpha)
    stroke(img, dashes(ellipse(c, r + 24, r + 24, 120), 14, 12), 4.0, c8(255, 214, 120), alpha)
    d = r + 36
    stroke(img, [[(c[0] - d * 0.72, c[1] + d * 0.72), (c[0] + d * 0.72, c[1] - d * 0.72)]], 14.0, c8(6, 10, 18), alpha)
    stroke(img, [[(c[0] - d * 0.72, c[1] + d * 0.72), (c[0] + d * 0.72, c[1] - d * 0.72)]], 8.0, INK, alpha)


def shot46(i):
    t = i / FPS
    img = sky()
    u = ease(t, 0.0, 1.3)                                    # in from shot 45's framing
    c = (lerp(ORB_C[0], BIG_C[0], u), lerp(ORB_C[1], BIG_C[1], u))
    r, rm = lerp(ORB_R, BIG_R, u), lerp(488.0, 600.0, u)
    theta = 160.0 + 4.0 * t
    moon_ring(img, c, rm, 1.0, phase=34 * t)
    sea(img, c, r, theta, 1.0, kA=0.13)
    pole(img, c, r)
    moon_at(img, c, rm, theta, lerp(38.0, 36.0, u))
    sun_marker(img, (330.0, 470.0), 50.0, fr(i, Q.at(46, "Sun's") - 6))
    tag(img, "Case 3: no spin left")
    panel_grow(img, i, [[("assumes the water", Q.on(46, "assumes"))],
                         [("follows the Moon,", Q.on(46, "follows"))]], 110, 650, 50, 64)
    panel_build(img, i, [[("ignores the Sun's tides", Q.on(46, "ignores"))]], 110, 846, 50, 64)
    text(img, "schematic", 136, 1002, NOTE_PX, NOTE, 1.0)
    return img


def shot57(i):
    t = i / FPS
    n = Q.frames(57)
    img = sky()
    c, r, rm = BIG_C, BIG_R, 600.0
    theta = 4.0 + 9.0 * t
    axis = theta - 28.0                                       # the bulge trails the Moon
    moon_ring(img, c, rm, 1.0, phase=34 * t)
    sea(img, c, r, axis, 1.0, kA=0.13)
    pole(img, c, r)
    moon_at(img, c, rm, theta, 36.0, 0.35 + 0.65 * fr(i, 0, Q.at(57, "Moon's") + 6))
    g = ease(i, Q.at(57, "spin") - 6, n - 6)
    a = fr(i, Q.at(57, "spin") - 6)
    if a > 0:                                                 # the spin starting to grow, eastward; no end state
        pts = arc(c, 190.0, 95.0, 95.0 + 40.0 + 230.0 * g, 100)
        stroke(img, [pts], 22.0, c8(4, 16, 30), 0.7 * a)
        arrow(img, pts, 13.0, SKY, a, head=46)
    tag(img, "Case 3: no spin left")
    e = fr(i, Q.at(57, "tides") - 6)
    if e > 0:
        text(img, "exaggerated", 136, 330, 56, INK, e)
        leader(img, pol(c, r * 1.07, 156), (136 + width_of("exaggerated", "m", 56) + 18, 312), e)
    if a > 0:
        text(img, "direction only", 136, 640, 56, INK, a)
        leader(img, pol(c, 190.0, 180), (136 + width_of("direction only", "m", 56) + 18, 622), a)
    return img


SHOTS = {36: shot36, 42: shot42, 43: shot43, 45: shot45, 46: shot46, 57: shot57}
