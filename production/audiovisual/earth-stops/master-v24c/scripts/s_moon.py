"""Shots 44, 47 and 48 (contract es10): pole-on Earth of the film's one look with the lunar-data Moon marker (P15, P25,
P01), black sky (P26), schematic sea drawn round the globe."""
import math

import numpy as np

import cues_v24c as Q
from look_v24c import *  # noqa: F401,F403

SUN = unit((0.48, 0.30, 0.82))             # one sun for the pole-on views of shots 36 to 48 and 57
LON0 = -40.0                               # one orientation for those views
SEA, SEA_EDGE = c8(34, 96, 164), c8(150, 200, 244)


def pol(c, r, ang):
    a = math.radians(ang)
    return (c[0] + r * math.cos(a), c[1] - r * math.sin(a))


def sea(img, c, R, axis, amount, alpha=1.0, kA=0.14, kB=0.012):
    """The ocean drawn round the globe, heaped along `axis` (degrees): two bulges, much exaggerated."""
    if alpha <= 0.003:
        return None
    ell = ellipse(c, R * (1 + kA * amount), R * (1 + kB * amount), 241, rot=axis)
    fill(img, ell, SEA, 0.66 * alpha, holes=[(c, R)])
    stroke(img, [ell], 3.0, SEA_EDGE, 0.9 * alpha)
    return ell


def coast(img, p, alpha=1.0, flash=0.0):
    disc(img, p, 17, c8(5, 10, 20), 0.85 * alpha)
    stroke(img, [ellipse(p, 16, 16, 50)], 3.4, c8(248, 214, 110), alpha)
    lit_ball(img, p, 8, INK, alpha=alpha, glow=0.4 + 0.6 * flash, glow_col=c8(248, 214, 110))
    if flash > 0:
        stroke(img, [ellipse(p, 16 + 34 * (1 - flash), 16 + 34 * (1 - flash), 60)], 3.0, c8(248, 214, 110), flash * alpha)


# ------------------------------------------------------------------ 44: today, the spinning Earth under its two bulges
C44, R44 = (710.0, 575.0), 392.0
MARK_LAT = 55.0                                 # 55 N 130 W on the drawn map: the British Columbia coast (28 N was open ocean)


def mark_point(c, R, spin):
    """Screen point of the schematic coast: it ends the shot, and starts shot 45, at the left (180 degrees)."""
    return pol(c, R * math.cos(math.radians(MARK_LAT)), 180.0 + spin)


def shot44(i):
    n = Q.frames(44)
    img = sky()
    spin = -360.0 * (1 - i / (n - 1))                        # one turn, eastward; two high tides pass the coast
    sea(img, C44, R44, 0.0, 1.0)
    globe(img, C44[0], C44[1], R44, 90.0, LON0, spin, sun=SUN, clouds=0.0)
    moon(img, 1560.0, 575.0, 56.0, sun=SUN)
    stroke(img, dashes([(C44[0] + R44 * 1.14 + 14, 575), (1488, 575)], 12, 12), 2.4, NOTE, 0.6)
    phase = (180.0 + spin) % 180.0
    near = min(phase, 180.0 - phase)
    coast(img, mark_point(C44, R44, spin), flash=max(0.0, 1 - near / 28.0))
    tag(img, "Today")
    build(img, i, [("high tide", Q.on(44, "high")), ("about", Q.on(44, "about"))], 1800, 286, 60, align="right")
    b = fr(i, Q.at(44, "every") - 6)
    text(img, "every 12 h 25 min", 1800, 362, 60, INK, b, align="right")
    text(img, "exaggerated, not to scale", 1800, 996, 48, NOTE, align="right")
    return img


# ------------------------------------------------------------------ 47: today, the tides brake the spin and the Moon drifts
C47, R47 = (650.0, 556.0), 366.0


def shot47(i):
    t = i / FPS
    n = Q.frames(47)
    img = sky()
    spin = -9.0 * (n - 1 - i) / FPS                          # it ends where shot 48 starts
    sea(img, C47, R47, 12.0, 1.0, kA=0.10, kB=0.010)
    globe(img, C47[0], C47[1], R47, 90.0, LON0, spin, sun=SUN, clouds=0.0)
    go = ease(t, (Q.at(47, "drifts") - 4) / FPS, (n - 1) / FPS)
    mx = 1270.0 + 170.0 * go
    stroke(img, dashes(ellipse((1270.0, C47[1]), 50, 50, 60), 8, 8), 2.4, NOTE, 0.7 * fr(i, Q.at(47, "drifts") - 6))
    body("Moon", mx - 46, C47[1] - 46, mx + 46, C47[1] + 46)
    moon(img, mx, C47[1], 46.0, sun=SUN)
    arrow(img, [pol(C47, R47 * 1.17, a) for a in np.linspace(252, 292, 40)], 9.0, SKY, 1.0)
    brake = fr(i, Q.at(47, "brakes") - 6)
    if brake > 0:
        arrow(img, [pol(C47, R47 * 1.23, a) for a in np.linspace(292, 256, 40)], 9.0, AMBER, brake)
    away = fr(i, Q.at(47, "drifts") - 6)
    arrow(img, [(mx + 62, C47[1]), (mx + 130, C47[1])], 9.0, AMBER, away)
    build(img, i, [("moving", Q.on(47, "drifts")), ("away", Q.on(47, "away"))], 1440, 738, 60, AMBER, align="centre")
    b = fr(i, Q.at(47, "3.8") - 6)
    text(img, "3.8 cm a year", 1800, 340, 72, INK, b, face="s", align="right")
    text(img, "not to scale", 1800, 416, 55, NOTE, b, align="right")
    tag(img, "Today")
    text(img, "spin", 842, 924, 56, SKY, face="s")                   # W8-10: one-word keys, each with its arrow
    text(img, "brake", 494, 940, 56, AMBER, brake, face="s", align="right")
    return img


# ------------------------------------------------------------------ 48: stopped, the Moon and the reversed tides
C48, R48 = (1190.0, 560.0), 330.0


def shot48(i):
    t = i / FPS
    n = Q.frames(48)
    img = sky()
    u = ease(t, 0.0, 1.5)                                    # from shot 47's Earth to this framing
    c = (lerp(C47[0], C48[0], u), lerp(C47[1], C48[1], u))
    Rg = lerp(R47, R48 - 10.0, u) + 10.0 * clamp((t - 1.5) / ((n - 1) / FPS - 1.5))
    moon_r0, moon_r1 = 446.0, 410.0
    theta = 125.0 + 15.0 * (t - 3.23)                        # counterclockwise (eastward seen from the north)
    step = ease(t, 9.11, 10.6)
    rm = lerp(moon_r0, moon_r1, step)
    orbit_a = ease(t, 0.3, 1.5)
    stroke(img, dashes(ellipse(c, moon_r0, moon_r0, 361), 16, 14, phase=34 * t), 2.6, NOTE, 0.60 * orbit_a)
    if step > 0:
        stroke(img, [ellipse(c, rm, rm, 361)], 2.0, INK, 0.30 * step)
    bul = ease(t, 6.5, 7.6)
    lag = 30.0                                               # the lag, exaggerated and labelled so
    axis = theta - lag
    if bul > 0:
        sea(img, c, Rg, axis, bul)
    globe(img, c[0], c[1], Rg, 90.0, LON0, 0.0, sun=SUN, clouds=0.0)
    if bul > 0:
        arc_in = [pol(c, Rg * 1.0, a) for a in np.linspace(axis, theta, 30)]
        arc_out = [pol(c, Rg * 1.25, a) for a in np.linspace(theta, axis, 30)]
        fill(img, arc_in + arc_out, AMBER, 0.22 * bul)
        for ang in (axis, theta):
            stroke(img, dashes([pol(c, Rg * 0.12, ang), pol(c, Rg * 1.25, ang)], 12, 8), 3.0, AMBER, 0.95 * bul)
        stroke(img, [arc_out], 3.0, AMBER, 0.9 * bul)
        text(img, "exaggerated", 520, 660, 56, AMBER, ease(t, 6.5, 7.0), align="right")
    m_a = ease(t, 3.23, 3.7)
    if m_a > 0:
        mx, my = pol(c, rm, theta)
        fast = ease(t, 4.27, 4.8)
        if fast > 0:
            arrow(img, [pol(c, rm, a) for a in np.linspace(theta + 8, theta + 8 + 20 * fast, 30)], 6.0, SKY, fast)
        if m_a > 0.05:
            body("Moon", mx - 40, my - 40, mx + 40, my + 40)
        moon(img, mx, my, 40.0, sun=SUN, alpha=m_a)
    spin = ease(t, 10.67, 12.6)
    if spin > 0:                                             # the spin starting to grow, eastward; no end state
        arrow(img, [pol(c, Rg * 1.19, a) for a in np.linspace(318, 318 + 16 + 62 * spin, 50)], 8.0, SKY, ease(t, 10.67, 11.1))
    tag(img, "Case 3: no spin left")
    na = ease(t, 1.1, 1.6)                                   # once the globe has left the lettering's place
    text(img, "direction only, not to scale,", 136, 214, 48, NOTE, na)
    text(img, "no timescale", 136, 276, 48, NOTE, na)
    build(img, i, [("runs", Q.on(48, "run")), ("backwards", Q.on(48, "backwards"))], 136, 392, 66)
    return img


SHOTS = {44: shot44, 47: shot47, 48: shot48}
