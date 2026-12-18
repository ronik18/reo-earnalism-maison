#!/usr/bin/env python3
"""Roll-out 2 (18 December 2026): shots 22, 28, 38, 44, 47, 48, 55, 63 and cards 41, 52, 58, 65.

Same pipeline and kit as rollout.py (scene_NN(spec, t) -> (marks, state); picture_NN(...) -> the lit base picture); imported at the end of
rollout.py, which registers these into the same SCENES / PICTURES tables. All text comes from the spec by key; cue times come from the spec
(timing v5). Plan rows: direction-manifest-v4.md table 2 (shots 22 28 38 41 44 47 48 52 55 58 63 65) with amendments 2 (shot 48 loses its
Phobos inset) and 5 (card 65, draft). No string, figure or cue time is invented here.

  stars_ring   22 28   the Earth seen from above the north pole, a ring of fixed star dots, the Sun marker creeping eastward
  tide_ring    44 47 48 the turning (or stopped) Earth from above, the Moon marker, the tide bulge
  section      38 55   a polar cross-section drawn flat, with its caption
  chart        63      two teal bars from zero (horizontal), an axis marker
  cards        41 52 58 65  words on the slow star ground
"""
from __future__ import annotations
import math

import numpy as np

import pictures as P
import insets as I
import grounds as G
import tokens as K
import rollout as RO

W, H = P.W, P.H
L, T, D = P.L, P.T, P.D
fade, ease = P.fade, P.ease
INK, INK2, SKY, DATA, AMBER, STOPPED, SUN, TEAL = K.INK, K.INK2, K.SKY, K.DATA, K.TAKEAWAY, K.STOPPED, K.SUN, K.TEAL
LEAD = RO.LEAD
hs = RO.hs
cue_t = RO.cue_t
paste, earth_params = RO.paste, RO.earth_params


def fadet(t, tc, dur=0.35):
    """A label that a cue names: starts LEAD before its word, is full 0.25 s after it."""
    return fade(t, tc - LEAD, dur)


def f0(t, tc=0.0, dur=0.35):
    """Fix pass 4: whatever the cue puts at t = 0 is the base picture and is complete at frame 0 (no build over the first frames)."""
    return 1.0 if tc <= 1e-6 else fadet(t, tc, dur)


def _add(pr, x):
    if x is not None:
        pr.append(x)


def leader(a, b, alpha, name):
    return [L([a, b], "#0A0F18", 5.0, 0.55 * alpha, name="leader-halo-" + name, caps=False),
            L([a, b], INK2, 2.5, 0.9 * alpha, name="leader-" + name, caps=False)]


def lines_text(spec, key, role, x, y0, lead, lines, colour, alpha, align="left"):
    """One string set on several lines (the same string, wrapped): each line is its own primitive with shown=line."""
    return [T(spec, key, role, (x, y0 + lead * j), colour, alpha, shown=ln, align=align) for j, ln in enumerate(lines)]


def ring_stars(seed, n, force=()):
    rng = np.random.default_rng(seed)
    a = list(rng.uniform(0.0, 360.0, n)) + list(force)
    r = list(rng.uniform(-9.0, 9.0, len(a)))
    sz = list(rng.uniform(2.6, 4.6, len(a)))
    return list(zip(a, r, sz))


def ring_pt(C, r, deg):
    return (C[0] + r * math.cos(math.radians(deg)), C[1] - r * math.sin(math.radians(deg)))


def draw_stars(C, ring, stars, alpha, lock):
    out = []
    for k, (a, dr, s) in enumerate(stars):
        p = ring_pt(C, ring + dr, a)
        out.append(D(p, s * (1.0 + 0.5 * lock), INK, alpha, glow=0.5 + 0.5 * lock, name="star"))
    return out


def ellipse_pts(C, a, b, rot_deg, n=72):
    ca, sa = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    pts = []
    for k in range(n + 1):
        th = 2 * math.pi * k / n
        x, y = a * math.cos(th), b * math.sin(th)
        pts.append((C[0] + x * ca - y * sa, C[1] - (x * sa + y * ca)))
    return pts


def arc_arrow(C, r, a0, a1, colour, width, alpha, name, g=1.0, head=26.0):
    """Arc along a circle (angles as arc_pts), grown to the share g of its length, with its head."""
    if g <= 0.02 or alpha <= 0.003:
        return []
    pts = P.arc_pts(C, r, a0, a0 + (a1 - a0) * min(1.0, g), n=max(6, int(abs(a1 - a0) / 3)))
    return [L(pts, colour, width, alpha, glow=0.55, head=head * ease(min(1.0, g * 2)), name=name)]


# ================================================================== shot 22: no turning, the Sun still creeps (stars_ring)
# Seen from above the north pole: the stopped Earth at the centre, a dashed ring of fixed star dots, the Sun marker creeping east (counter-
# clockwise from above) along it, so the lit side of the Earth turns once a year. The Sun's screen speed is a drawing choice (the label gives
# the true rate in words); it starts at the `sun` cue.
E22, R22, RING22 = (1170.0, 500.0), 118.0, 300.0
SUN22_0, SUN22_RATE = 60.0, 17.0
INS22_C, INS22_R, INS22_RATE = (270.0, 836.0), 66.0, 110.0           # fix pass 6: the inset's Sun-centred orbit (seen from above), Earth's screen rate in degrees a second
INS22_BOX = (150.0, 690.0, 800.0, 914.0)
STARS22 = ring_stars(2201, 26, force=(270.0, 150.0))


def sun_deg22(spec, t):
    return SUN22_0 + SUN22_RATE * max(0.0, t - cue_t(spec, "sun"))


def scene_22(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    pr.append(L(P.arc_pts(E22, RING22, 0, 360, n=120), DATA, 2.2, 0.55, dash=(10, 14), caps=False, name="ecliptic"))
    lock = ease((t - c["stars"]) / 0.6)
    pr += draw_stars(E22, RING22, STARS22, (0.35 + 0.65 * lock), lock)
    pr.append(T(spec, "noturn", "note", (E22[0], E22[1] + R22 + 70.0), INK, 1.0, align="centre"))
    pr.append(T(spec, "stop", "label", (170.0, 330.0), INK, fadet(t, c["stop"])))
    sd = sun_deg22(spec, t)
    # the trail the Sun has made since `little` (it advances along the ecliptic)
    s_l = sun_deg22(spec, c["little"])
    if t > c["little"] and sd > s_l + 1.0:
        pr.append(L(P.arc_pts(E22, RING22, s_l, sd, n=max(6, int((sd - s_l) / 3))), SUN, 4.0, 0.8 * fade(t, c["little"], 0.4), glow=0.35, name="sun-trail"))
    sp = ring_pt(E22, RING22, sd)
    pr.append(D(sp, 21, "#04070D", 0.9, glow=0.0, name="sun-ground"))       # fix pass 6 (Low): the Sun hides the star dots under it, it does not blend with them
    pr.append(D(sp, 15, SUN, 1.0, glow=1.0, name="sun"))
    # fix pass 6 (M22-2, changed method): at the plan's [circle] cue a small marked inset, seen from above the Sun: the Sun fixed at its
    # centre, an orbit ring, Earth as a dot going counter-clockwise round it with an arrowhead on its path, one label of four words.
    # It stands in its own panel with the tag `schematic`, below the text column, clear of the star ring and the other labels.
    a_i = fadet(t, c["circle"])
    if a_i > 0.003:
        pr.append(L([(INS22_BOX[0], INS22_BOX[1]), (INS22_BOX[2], INS22_BOX[1]), (INS22_BOX[2], INS22_BOX[3]), (INS22_BOX[0], INS22_BOX[3]), (INS22_BOX[0], INS22_BOX[1])],
                    INK2, 2.5, 0.55 * a_i, caps=False, name="inset-panel"))
        pr.append(T(spec, "inset_tag", "credit", (INS22_BOX[0] + 20.0, INS22_BOX[1] + 42.0), INK2, a_i))
        ang = 90.0 + INS22_RATE * max(0.0, t - c["circle"])
        pr.append(L(P.arc_pts(INS22_C, INS22_R, 0, 360, n=72), DATA, 2.4, 0.75 * a_i, dash=(8, 9), caps=False, name="inset-orbit"))
        pr.append(D(INS22_C, 15, SUN, a_i, glow=0.9, name="inset-sun"))
        pr += arc_arrow(INS22_C, INS22_R, ang + 14.0, ang + 52.0, SKY, 4.5, 0.95 * a_i, "inset-arrow", g=1.0, head=18.0)
        pr.append(D(ring_pt(INS22_C, INS22_R, ang), 11, SKY, a_i, glow=0.6, name="inset-earth"))
        pr += lines_text(spec, "inset", "note", INS22_C[0] + INS22_R + 86.0, INS22_C[1] - 26.0, 74.0, ("Earth circles", "the Sun"), INK, a_i)
    # fix pass 4 (M22-1): the sweep is sped up; the note stands from the frame it starts
    pr.append(T(spec, "sped", "credit", (170.0, 626.0), INK2, fadet(t, c["sun"])))
    a_d = fadet(t, c["degree"])
    pr += lines_text(spec, "degree", "note", 170.0, 480.0, 76.0, ("a little less than", "one degree a day"), INK, a_d)
    # `east`: a fixed arrow on the right of the ring, pointing the way the Sun goes (counter-clockwise from above)
    a_e = fadet(t, c["eastward"])
    pr += arc_arrow(E22, RING22 + 52.0, -26.0, 26.0, SKY, 6.0, 0.95 * a_e, "east-arrow", g=hs((t - c["eastward"]) / 0.7), head=26)
    pr.append(T(spec, "east", "note", (E22[0] + RING22 + 52.0 + 8.0, E22[1] + 15.0), INK, a_e))
    a_f = fadet(t, c["fixed"])
    pr.append(T(spec, "fixed", "note", (E22[0], 893.0), INK, a_f, align="centre"))
    pr += leader((E22[0], 843.0), (E22[0], 812.0), a_f, "fixed")
    return pr, {"sun": sd}


def picture_22(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    paste(pic, I.earth_pole(R22, 0.0, math.radians(st["sun"]), earth_params(params)), E22[0], E22[1])
    return pic


RO.SCENES[22] = scene_22
RO.PICTURES[22] = picture_22


# ================================================================== shot 28: the Moon laps the sky (stars_ring)
# The Moon marker leaves the Sun marker and goes once round the sky ring while the Sun creeps on by the true share of a lap
# (360 / 27.32 days = 13.2 laps of the Sun's own motion: the Sun advances 26.9 degrees while the Moon makes one lap).
E28, R28, RING28 = (960.0, 540.0), 58.0, 320.0
STARS28 = ring_stars(2801, 28, force=(270.0,))
MOON28_T0, MOON28_T1 = 1.05, 4.9
SUN28_PER_LAP = 360.0 / 13.37          # the Sun's drift during one lap of the Moon (degrees); sidereal month 27.32 d against 365.25 d a year
START28 = 90.0


def lap28(t):
    x = min(max((t - MOON28_T0) / (MOON28_T1 - MOON28_T0), 0.0), 1.0)
    return 0.5 * x + 0.5 * hs(x)          # a quick start, then a steady run


def scene_28(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    a0 = fade(t, 0.0, 0.5)
    pr.append(L(P.arc_pts(E28, RING28, 0, 360, n=120), DATA, 2.2, 0.55 * a0, dash=(10, 14), caps=False, name="sky-ring"))
    pr += draw_stars(E28, RING28, STARS28, 0.85 * a0, 1.0)
    lp = lap28(t)
    sun_d = START28 + SUN28_PER_LAP * lp
    moon_d = START28 + 360.0 * lp
    a_m = fade(t, c["moon"] - 0.05, 0.3)
    if moon_d > START28 + 2.0:
        pr.append(L(P.arc_pts(E28, RING28 - 26.0, START28, moon_d, n=max(6, int((moon_d - START28) / 3))), SKY, 4.0, 0.7 * a_m, glow=0.3, name="moon-trail"))
    if t >= c["round"] - 0.05:
        a_h = fade(t, c["round"] - 0.05, 0.4)
        p0, p1 = ring_pt(E28, RING28 - 14.0, START28 + 180.0), ring_pt(E28, RING28 + 14.0, START28 + 180.0)
        pr.append(L([p0, p1], INK2, 4.0, 0.9 * a_h, caps=False, name="half-way"))
    pr.append(D(ring_pt(E28, RING28, sun_d), 15, SUN, a0, glow=1.0, name="sun"))
    pr.append(D(ring_pt(E28, RING28, moon_d), 16, INK, a_m, glow=0.7, name="moon"))
    pr.append(T(spec, "days", "note", (E28[0], E28[1] + R28 + 100.0), INK, fadet(t, c["days"]), align="centre"))
    return pr, {}


def picture_28(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    paste(pic, I.earth_pole(R28, 0.0, math.radians(180.0), earth_params(params)), E28[0], E28[1])
    return pic


RO.SCENES[28] = scene_28
RO.PICTURES[28] = picture_28


# ================================================================== shot 38 and 55: polar cross-sections drawn flat (section)
def _disc_layer(pic, C, a, b, colour, alpha, shade=0.0, box=None):
    """Composite a filled ellipse (semi-axes a, b), soft edge, into the float RGB picture."""
    x0, x1 = int(C[0] - a - 4), int(C[0] + a + 4)
    y0, y1 = int(C[1] - b - 4), int(C[1] + b + 4)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = (xx - C[0]) / a, (yy - C[1]) / b
    rr = np.sqrt(dx * dx + dy * dy)
    edge = np.clip((1.0 - rr) * min(a, b) + 0.5, 0.0, 1.0) * alpha
    rgb = np.array(P.hexrgb(colour), np.float32) / 255.0
    lit = 1.0 + shade * (-0.35 * dx - 0.45 * dy)
    col = np.clip(rgb[None, None, :] * lit[..., None], 0, 1)
    pic[y0:y1, x0:x1] = pic[y0:y1, x0:x1] * (1 - edge[..., None]) + col * edge[..., None]


C38, R38 = (960.0, 500.0), 290.0
CORE_OUT, CORE_IN = 0.546, 0.19          # outer core and inner core radii as shares of Earth's radius (3480 km and 1220 km of 6371 km)
COL38 = (0.26, 0.36, 0.46)               # x offsets of the six columns, shares of the radius


COLX38 = sorted([sgn * v for v in COL38 for sgn in (-1, 1)])            # the six columns left to right, in shares of the radius
COLDIR38 = [1 if j % 2 == 0 else -1 for j in range(6)]                  # arrows alternate up (+1) and down (-1) from left to right


def _column38(k, g):
    """Column k (0..5, left to right): a vertical chord of the outer core at x = COLX38[k] R, grown to the share g; alternate arrows run up and down."""
    x = COLX38[k] * R38
    half = math.sqrt((CORE_OUT * R38) ** 2 - x * x) * 0.86
    ys = (C38[1] + half, C38[1] - half) if COLDIR38[k] > 0 else (C38[1] - half, C38[1] + half)
    return (C38[0] + x, ys[0]), (C38[0] + x, ys[0] + (ys[1] - ys[0]) * g)


X38 = {"liquid": (250.0, 430.0), "columns": (1330.0, 330.0)}
AXL38 = (985.0, 826.0)                   # the `axis` label, under the foot of the axis line


def scene_38(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    pr.append(T(spec, "caption", "credit", (C38[0], C38[1] + R38 + 92.0), INK2, 1.0, align="centre"))
    _add(pr, RO.ellipse_arrow((C38[0], C38[1] - R38 - 52.0), 130, 14, 200, 340, SKY, 7.0, 0.95 * fade(t, c["section"] + 0.4, 0.6), "spin-arrow", g=hs((t - c["section"] - 0.4) / 0.8), head=24.0))
    for k in range(6):
        gk = hs(((t - c["columns"]) - 0.12 * k) / 1.0)
        if gk > 0.02:
            p0, p1 = _column38(k, gk)
            pr.append(L([p0, p1], SKY, 6.0, 0.95, glow=0.5, head=22.0 * ease(min(1.0, gk * 2)), name=f"column-{k}"))
    g_x = hs((t - c["axis"]) / 0.7)
    if g_x > 0.02:
        y_a, y_b = C38[1] - R38 - 64.0, C38[1] + R38 + 14.0
        pr.append(L([(C38[0], y_a), (C38[0], y_a + (y_b - y_a) * g_x)], INK, 3.0, 0.9 * min(1.0, g_x * 3), dash=(14, 12), caps=False, name="axis"))
    # fix pass 4 (M38-1): the words the narration says, nothing more (script passage 8: 'liquid iron', 'columns along the axis')
    a_l = fadet(t, c["liquid"])
    pr.append(T(spec, "liquid", "label", X38["liquid"], INK, a_l))
    pr += leader((X38["liquid"][0] + P._advance("liquid iron", "label") + 14.0, X38["liquid"][1] - 14.0), (C38[0] - 132.0, C38[1] - 48.0), a_l, "liquid")
    a_c = fadet(t, c["columns"])
    pr.append(T(spec, "columns", "label", X38["columns"], INK, a_c))
    xc = COLX38[5] * R38
    pr += leader((X38["columns"][0] - 14.0, X38["columns"][1] - 14.0), (C38[0] + xc + 8.0, C38[1] - 70.0), a_c, "columns")
    pr.append(T(spec, "axis", "note", AXL38, INK, fadet(t, c["axis"])))
    return pr, {"fill": hs((t - c["liquid"]) / 1.0), "flow": hs((t - c["columns"]) / 1.3), "t": t}


LINE_ = K.LINE


def interior38(t, fill, flow):
    """Fix pass 4 (H38-1): a lit, textured cut-away of Earth's interior (look spec 11 items 1 and 3), numpy, one frame. The cut face
    shows crust, mantle (warm rock, a slow shimmer), the outer core (liquid iron: streaks that run along the axis and, once the columns
    are drawn, up on one side of each column and down on the next) and the solid inner core. Shell radii are the true shares
    (CORE_OUT, CORE_IN); the colours are schematic."""
    import cutaway as CA
    n = int(2 * R38 + 24)
    c0 = n / 2.0
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = (xx - c0 + 0.5) / R38, (yy - c0 + 0.5) / R38
    r = np.sqrt(x * x + y * y)
    tex = CA._rock_noise(11)
    big = CA._fbm(x * 0.9 + 0.3, y * 0.9 + 0.1 + 0.015 * t, 11, tex)
    mid = CA._fbm(x * 2.6 - 0.2 + 0.02 * t, y * 2.6 + 0.4, 11, tex)
    fine = CA._fbm(x * 7.0, y * 7.0 + 0.5, 11, tex)
    mantle_t = 0.55 * big + 0.3 * mid + 0.15 * fine
    mantle = np.stack([0.50 + 0.55 * mantle_t, 0.20 + 0.28 * mantle_t, 0.10 + 0.10 * mantle_t], -1) * (0.62 + 0.38 * np.clip((r - CORE_OUT) / (0.97 - CORE_OUT), 0, 1))[..., None] ** 0.0
    heat = np.clip(1.0 - (r - CORE_OUT) / (0.97 - CORE_OUT), 0, 1) ** 1.6                      # hotter next to the core
    mantle = mantle * (0.55 + 0.75 * heat)[..., None] + np.array([0.20, 0.05, 0.0]) * heat[..., None]
    crust = np.stack([0.20 + 0.25 * fine, 0.17 + 0.18 * fine, 0.14 + 0.14 * fine], -1)
    # the outer core: streaks along the axis, columns alternate their direction
    nearest = np.abs(x[..., None] - np.array(COLX38, np.float32)[None, None, :]).argmin(-1)
    sgn = np.array(COLDIR38, np.float32)[nearest]                                   # the direction of the nearest column's arrow
    fl = flow * 0.30 * t
    st = CA._fbm(x * 9.0, y * 1.1 + fl * sgn, 17, CA._rock_noise(17))
    st2 = CA._fbm(x * 15.0 + 0.3, y * 1.6 + 1.4 * fl * sgn, 23, CA._rock_noise(23))
    liq_t = 0.6 * st + 0.4 * st2
    liquid = np.stack([0.72 + 0.28 * liq_t, 0.36 + 0.34 * liq_t, 0.10 + 0.14 * liq_t], -1)
    dull = np.stack([0.30 + 0.12 * mid, 0.17 + 0.07 * mid, 0.10 + 0.05 * mid], -1)               # before it is filled: solid-looking rock-brown
    outer = dull * (1 - fill) + liquid * fill
    inner_t = CA._fbm(x * 12.0 + 0.1, y * 12.0, 29, CA._rock_noise(29))
    inner = np.stack([0.86 + 0.12 * inner_t, 0.80 + 0.14 * inner_t, 0.62 + 0.18 * inner_t], -1)
    col = mantle
    col = np.where((r > 0.955)[..., None], crust, col)
    col = np.where((r <= CORE_OUT)[..., None], outer, col)
    col = np.where((r <= CORE_IN)[..., None], inner, col)
    # soft boundary seams and a lit sphere's shading on the cut face (light from the upper left; edges fall off)
    for rb, wd, dk in ((CORE_OUT, 0.010, 0.55), (CORE_IN, 0.010, 0.55), (0.955, 0.010, 0.6)):
        seam = np.exp(-((r - rb) / wd) ** 2)
        col = col * (1 - dk * seam)[..., None]
    light = 1.0 + 0.22 * (-0.6 * x - 0.8 * y) - 0.38 * np.clip(r, 0, 1) ** 3
    glow = (1.0 + 0.5 * fill * np.exp(-((r / CORE_OUT) ** 2) * 2.5))[..., None]
    col = np.clip(col * light[..., None] * glow, 0, 1)
    alpha = np.clip((1.0 - r) * R38 + 0.5, 0, 1)
    return col, alpha, c0


def picture_38(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    col, alpha, c0 = interior38(st["t"], st["fill"], st["flow"])
    h = col.shape[0]
    x0, y0 = int(round(C38[0] - c0)), int(round(C38[1] - c0))
    # a soft shadow of the cut-away on the ground
    sh = np.clip((1.0 - np.sqrt(((np.mgrid[0:h, 0:h][1] - c0) / R38) ** 2 + ((np.mgrid[0:h, 0:h][0] - c0 - 14) / R38) ** 2)) * 6 + 0.5, 0, 1) * 0.35
    reg = pic[y0:y0 + h, x0:x0 + h]
    reg *= (1 - sh[..., None])
    reg[:] = reg * (1 - alpha[..., None]) + col * alpha[..., None]
    return pic


RO.SCENES[38] = scene_38
RO.PICTURES[38] = picture_38


# ---- shot 55
C55, R55 = (960.0, 510.0), 268.0
F55 = 0.20                       # drawing flattening of the bulge (an exaggeration; the caption says so)
ROCK55 = 0.84                    # the rock's share of the sea's radius


def dial55(spec, t):
    c = P.cues(spec)
    slow = 1.0 - 0.45 * hs((t - c["faded"]) / (c["faster"] - c["faded"]))
    fast = hs((t - c["faster"]) / 1.5)
    return slow - 0.45 * fast


def flat55(spec, t):
    """(rock flattening, sea flattening) of the drawing: together while the fade is slow, then the sea alone collapses."""
    c = P.cues(spec)
    both = F55 * (1.0 - 0.5 * hs((t - c["round"]) / (c["faster"] - c["round"])))
    sea = both * (1.0 - hs((t - c["send"]) / (c["poles"] - c["send"])))
    return both, sea


def axes55(f, r):
    return r * (1.0 - f) ** (-1.0 / 3.0), r * (1.0 - f) ** (2.0 / 3.0)


def scene_55(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    fr, fs = flat55(spec, t)
    a0 = 1.0                                   # fix pass 4: the base picture is complete at frame 0
    a_s, b_s = axes55(fs, R55)
    a_r, b_r = axes55(fr, R55 * ROCK55)
    pr.append(L(ellipse_pts(C55, a_s, b_s, 0.0, n=96), INK2, 3.0, 0.9 * a0, caps=False, name="sea-edge"))
    pr.append(L(ellipse_pts(C55, a_r, b_r, 0.0, n=96), LINE_, 2.4, 0.9 * a0, caps=False, name="rock-edge"))
    pr.append(T(spec, "caption", "credit", (C55[0], C55[1] + R55 * 1.08 + 70.0), INK2, 1.0, align="centre"))
    # fix pass 4 (M55-1): the shapes are named. `rock` stands in the rock; `sea` is joined to the sea ring by a leader; the poles are named
    # at the thickening of the sea (words of the narration: rock, sea, poles)
    pr.append(T(spec, "rock", "label", (C55[0], C55[1] + 17.0), INK, fadet(t, c["faded"]), align="centre"))
    a_sea = fadet(t, c["round"])
    pr.append(T(spec, "sea", "label", (1350.0, 620.0), INK, a_sea))
    ps = (C55[0] + a_s * math.cos(math.radians(-14.0)), C55[1] - b_s * math.sin(math.radians(-14.0)))
    pr += leader((1336.0, 596.0), (ps[0] + 6.0, ps[1] + 2.0), a_sea, "sea")
    a_p = fadet(t, c["faster"])
    pr.append(T(spec, "poles", "label", (C55[0] + 170.0, C55[1] - 0.86 * b_s - 22.0), INK, a_p))
    pr.append(T(spec, "poles", "label", (1240.0, 826.0), INK, a_p))
    pr += leader((1226.0, 800.0), (C55[0] + 54.0, C55[1] + b_s + 6.0), a_p, "poles")
    # `the rock keeps pace` is joined to the rock and leaves the screen before the rock stops keeping pace (the collapse begins at `faster`)
    a_k = fadet(t, c["keep"]) * (1.0 - fade(t, c["faster"] - 0.9, 0.4))
    pr += lines_text(spec, "keep", "note", 170.0, 400.0, 76.0, ("the rock", "keeps pace"), INK, a_k)
    pk = (C55[0] - a_r * math.cos(math.radians(24.0)), C55[1] - b_r * math.sin(math.radians(24.0)))
    pr += leader((550.0, 452.0), (pk[0] - 4.0, pk[1] + 2.0), a_k, "keep")
    pr += lines_text(spec, "only", "note", 1350.0, 400.0, 76.0, ("a faster", "collapse"), INK, fadet(t, c["faster"]))
    # the spin arrow keeps its place; the dial (a part drawn into the picture) carries the falling spin
    _add(pr, RO.ellipse_arrow((C55[0], C55[1] - R55 * 1.08 - 46.0), 120, 13, 200, 340, SKY, 7.0, 0.95 * a0, "spin-arrow", g=1.0, head=24.0))
    return pr, {"dial": max(0.0, dial55(spec, t)), "fr": fr, "fs": fs}


def picture_55(spec, st, i, n, params, prev=None):
    import limbparts as LP
    pic = G.view("G-space", params, i, n)
    a_s, b_s = axes55(st["fs"], R55)
    a_r, b_r = axes55(st["fr"], R55 * ROCK55)
    _disc_layer(pic, C55, a_s, b_s, "#3F5F86", 0.92, shade=0.3)                         # the sea
    _disc_layer(pic, C55, a_r, b_r, "#2A3341", 0.98, shade=0.35)                        # the rock
    d = LP.spin_dial(190, st["dial"], 1.0).astype(np.float32) / 255.0
    paste(pic, d, 330.0, 690.0)
    return pic


RO.SCENES[55] = scene_55
RO.PICTURES[55] = picture_55


# ================================================================== shots 44, 47, 48: the Moon and the tide bulge (tide_ring)
E44, R44, MOON44 = (760.0, 540.0), 185.0, (1480.0, 540.0)
ROT44, PHI44 = 64.3, -100.0               # the Earth turns 64.3 deg/s (a drawing choice); the coast marker starts at -100 deg


def phi44(t):
    return PHI44 + ROT44 * t


def scene_44(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    a0 = 1.0                                   # fix pass 4: the base picture is complete at frame 0
    pr.append(L(ellipse_pts(E44, R44 + 40.0, R44 - 4.0, 0.0), DATA, 4.0, 0.9 * a0, caps=False, name="bulges"))
    # fix pass 4 (M44-1, amendment 1 rule 2): the bulge drawing is exaggerated, and the picture says so, next to the ellipse
    pr.append(T(spec, "notscale", "credit", (E44[0], E44[1] + R44 + 40.0 + 62.0), INK2, a0, align="centre"))
    pr.append(L([(E44[0] + R44 + 52.0, E44[1]), (MOON44[0] - 40.0, MOON44[1])], DATA, 2.2, 0.55 * a0, dash=(10, 12), caps=False, name="moon-axis"))
    pr.append(D(MOON44, 17, INK, a0, glow=0.7, name="moon"))
    ph = phi44(t)
    g = max(0.0, math.cos(math.radians(2 * ph))) ** 6 * fade(t, c["high"] - 0.1, 0.4)
    q = 0.92 * R44
    pr.append(L(P.arc_pts(E44, q, ph - 26.0, ph, n=8), SKY, 4.0, 0.6 * a0, glow=0.3, name="coast-trail"))
    pr.append(D(ring_pt(E44, q, ph), 9.0 + 7.0 * g, INK, a0, glow=0.6 + 0.8 * g, name="coast"))
    pr.append(T(spec, "high", "note", (1130.0, 270.0), INK, fadet(t, c["high"])))
    pr.append(T(spec, "every", "label", (1130.0, 350.0), INK, fadet(t, c["twelve"]), runs=[("every ", "note"), ("12", "label"), ("\u2009h ", "note"), ("25", "label"), ("\u2009min", "note")]))
    return pr, {"rot": math.radians(ROT44 * t)}


def picture_44(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    paste(pic, I.earth_pole(R44, st["rot"], math.radians(90.0), earth_params(params)), E44[0], E44[1])
    return pic


RO.SCENES[44] = scene_44
RO.PICTURES[44] = picture_44

E47, R47 = (640.0, 540.0), 170.0
MOON47_0, MOON47_1 = (1100.0, 540.0), (1200.0, 540.0)
ROT47 = 40.0


def moon_x47(spec, t):
    return MOON47_0[0] + (MOON47_1[0] - MOON47_0[0]) * hs((t - cue_t(spec, "drifts")) / 2.6)


def scene_47(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    a0 = 1.0                                   # fix pass 4: the base picture is complete at frame 0
    pr += arc_arrow(E47, R47 + 36.0, 250.0, 292.0, SKY, 7.0, 0.95 * a0, "spin-arrow", g=1.0, head=28.0)
    g_b = hs((t - c["brakes"]) / 0.7)
    pr += arc_arrow(E47, R47 + 70.0, 292.0, 250.0, AMBER, 7.5, 0.97, "brake-arrow", g=g_b, head=30.0)
    if t >= c["drifts"] - 0.1:
        pr.append(L(P.arc_pts(MOON47_0, 24.0, 0, 360, n=24), INK2, 2.2, 0.55 * fade(t, c["drifts"] - 0.1, 0.4), dash=(6, 7), caps=False, name="moon-start"))
    pr.append(D((moon_x47(spec, t), MOON47_0[1]), 17, INK, a0, glow=0.7, name="moon"))
    pr.append(T(spec, "rate", "label", (1100.0, 400.0), INK, fadet(t, c["rate"]), runs=[("3.8", "label"), ("\u2009cm a year", "note")]))
    # fix pass 4 (M47-1, amendment 1 rule 3): the Moon's drift is drawn hugely larger than it is; the note stands under the figure
    pr.append(T(spec, "notscale", "credit", (1100.0, 400.0 + 76.0), INK2, fadet(t, c["rate"])))
    return pr, {"rot": math.radians(ROT47 * t)}


def picture_47(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    paste(pic, I.earth_pole(R47, st["rot"], math.radians(90.0), earth_params(params)), E47[0], E47[1])
    return pic


RO.SCENES[47] = scene_47
RO.PICTURES[47] = picture_47

# ---- shot 48: a stopped Earth, the Moon circling, the lagging bulge, one small inward step, the spin arrow starting to grow
E48, R48, RM48 = (1190.0, 585.0), 150.0, 280.0
MOON48_FINAL = 25.0            # screen angle at which the Moon is held for the lag drawing
STEP48 = 44.0                 # fix pass 4 (M48-1): the inward step, 9 px at 390 px wide (was 16 px); the tag line already says "direction only, not to scale"
LAG48 = 36.0                   # the bulge trails the Moon by this angle: an exaggeration, labelled
# fix pass 8 (M48-4, M48-5): the lag angle is a translucent amber wedge (no leader); `exaggerated` is its key: a small swatch of the same
# wedge beside the word, fixed at the left of the orbit
WEDGE_R0, WEDGE_RB, WEDGE_R1 = 64.0, 186.0, 160.0   # inner radius; outer radius on the bulge axis (the bulge's tip); outer radius on the Earth-Moon line
MOON_GLOW48 = 28.0                                  # the Moon's disc and glow, from its centre
KEY48_RIGHT, KEY48_BASE = 836.0, 600.0              # the key's right edge and its baseline (level with the planet's centre)
KEY48_SW = 70.0                                     # the swatch's length


def wedge_pts48(r0, r_b, r_1, a0, a1, n=24):
    """A sector's outline: along the radius at a0 out to r_b, along an outer edge whose radius eases to r_1 at a1, back along the radius at a1."""
    out = [ring_pt(E48, r0, a0), ring_pt(E48, r_b, a0)]
    out += [ring_pt(E48, r_b + (r_1 - r_b) * j / n, a0 + (a1 - a0) * j / n) for j in range(1, n + 1)]
    out += [ring_pt(E48, r0, a1)]
    return out


def moon_theta48(spec, t):
    c = P.cues(spec)
    t0, t_hold = c["moon"], c["tides"] + 0.6
    n = 400
    ts = np.linspace(t0, t0 + 20.0, n + 1)
    # fix pass 4 (H48-1): the Moon slows while the lag is explained but keeps circling to the last frame (it never parks)
    w = 30.0 - 16.0 * np.array([hs((x - (c["tides"] - 0.5)) / 1.4) for x in ts])
    th = np.concatenate([[0.0], np.cumsum((w[1:] + w[:-1]) / 2 * (ts[1] - ts[0]))])
    total = float(th[-1])
    x = min(max(t, t0), t0 + 20.0)
    return MOON48_FINAL - total + float(np.interp(x, ts, th))


def scene_48(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    tb = P.tag_box(spec)
    pr.append(T(spec, "tagline", "credit", (170.0, tb[3] + P.TAG_CLEAR + 70.0), INK2, 1.0))
    a0 = 1.0                                   # fix pass 4: the base picture is complete at frame 0
    pr.append(T(spec, "run", "label", (170.0, 420.0), INK, fadet(t, c["run"])))
    pr.append(L(P.arc_pts(E48, RM48, 0, 360, n=120), DATA, 2.2, 0.55 * a0, dash=(10, 14), caps=False, name="orbit"))
    a_m = fade(t, c["moon"] - 0.05, 0.3)
    th = moon_theta48(spec, t)
    rm = RM48 - STEP48 * hs((t - c["drag"]) / 0.9)
    pr.append(D(ring_pt(E48, rm, th), 17, INK, a_m, glow=0.7, name="moon"))
    pr += arc_arrow(E48, RM48 - 28.0, th + 8.0, th + 38.0, SKY, 6.0, 0.95 * fade(t, c["faster"] - 0.1, 0.4), "moon-arrow", g=hs((t - c["faster"]) / 0.7), head=26.0)
    g_t = hs((t - c["tides"]) / 0.9)
    a_x = fadet(t, c["tides"])
    # fix pass 8: the lag is the wedge between the bulge axis and the Earth-Moon line (amber, used once in this shot); the word is its key
    lag = th - LAG48
    if g_t > 0.01:
        pr.append(L(ellipse_pts(E48, R48 + 38.0 * g_t, R48 - 4.0, lag), DATA, 4.0, 0.9 * g_t, caps=False, name="bulges"))
        a1 = lag + LAG48 * g_t
        w_pts = wedge_pts48(WEDGE_R0, WEDGE_RB, WEDGE_R1, lag, a1)
        pr.append(L(w_pts + [w_pts[0]], AMBER, 0.5, 0.95 * a_x, fill=0.30, fill_only=True, name="lag-wedge"))
        pr.append(L([w_pts[0], w_pts[1]], AMBER, 4.0, 0.95 * a_x, caps=False, name="lag-edge-bulge"))
        pr.append(L([ring_pt(E48, WEDGE_R0, a1), ring_pt(E48, WEDGE_R1, a1)], AMBER, 4.0, 0.95 * a_x, caps=False, name="lag-edge-moon"))
    # the key, fixed at the left of the orbit, level with the planet's centre: a swatch of the same wedge, then the word in the same colour
    w_l = P._advance(spec["strings"]["lagnote"], "note")
    xw = KEY48_RIGHT - w_l
    sv = (xw - 14.0, KEY48_BASE - 15.0)                    # the swatch's vertex (its narrow end points right, to the word, as the wedge's points to the planet)
    ka = lambda r_, a_: (sv[0] + r_ * math.cos(math.radians(a_)), sv[1] - r_ * math.sin(math.radians(a_)))
    k_pts = [ka(14.0, 198.0), ka(KEY48_SW, 198.0), ka(KEY48_SW - 6.0, 162.0), ka(14.0, 162.0)]
    pr.append(L(k_pts + [k_pts[0]], AMBER, 0.5, 0.95 * a_x, fill=0.30, fill_only=True, name="key-wedge"))
    pr.append(L([k_pts[0], k_pts[1]], AMBER, 4.0, 0.95 * a_x, caps=False, name="key-edge-a"))
    pr.append(L([k_pts[3], k_pts[2]], AMBER, 4.0, 0.95 * a_x, caps=False, name="key-edge-b"))
    pr.append(T(spec, "lagnote", "note", (xw, KEY48_BASE), AMBER, a_x))
    g_s = hs((t - c["spin"]) / 4.0)
    pr += arc_arrow(E48, R48 + 14.0, 250.0, 310.0, SKY, 7.0, 0.95, "spin-arrow", g=g_s, head=26.0)
    return pr, {}


def picture_48(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    paste(pic, I.earth_pole(R48, 0.0, math.radians(180.0), earth_params(params)), E48[0], E48[1])
    return pic


RO.SCENES[48] = scene_48
RO.PICTURES[48] = picture_48


# ================================================================== shot 63: the day grows, two teal bars (chart)
AX63 = (200.0, 1700.0)
Y63 = 796.0
MAX63 = 2.3
VAL63 = {"a": 1.78, "b": 1.09}
MARK63 = 2.0
THICK63 = 40.0


def x63(v):
    return AX63[0] + (AX63[1] - AX63[0]) * v / MAX63


def scene_63(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    a_ax = 1.0                                 # fix pass 4: the base picture is complete at frame 0
    pr.append(L([(AX63[0], Y63), (AX63[1], Y63)], INK2, 3.0, 0.9 * a_ax, caps=False, name="axis"))
    pr.append(L([(AX63[0], Y63 - 10), (AX63[0], Y63 + 10)], INK2, 3.0, 0.9 * a_ax, caps=False, name="axis-zero"))
    pr.append(T(spec, "axis", "note", (AX63[0], 915.0), INK, a_ax))
    # fix pass 6 (M63-3): the tick values stand in a row of their own, above the axis title: `0` at the origin, `2` at the dashed line
    pr.append(T(spec, "zero", "note", (AX63[0], 854.0), INK, a_ax, align="centre"))
    # fix pass 4 (M63-2): each label stands nearer its own bar than the other bar (gap above label B is at least twice the gap below it)
    for key, yc, y0 in (("a", 468.0, 264.0), ("b", 760.0, 577.0)):
        cue = c["ancient"] if key == "a" else c["shorter"]
        g = hs((t - cue) / 1.0)
        if g > 0.001:
            pr.append(L([(AX63[0], yc), (AX63[0] + (x63(VAL63[key]) - AX63[0]) * g, yc)], TEAL, THICK63, 0.95, glow=0.5, glow_w=THICK63 + 14.0, caps=False, name=f"bar-{key}"))
        pr += _bar_label(spec, key, fadet(t, cue), y0)
    a_k = fadet(t, c["two"])
    g_k = hs((t - c["grown"]) / 0.8)
    xk = x63(MARK63)
    if g_k > 0.01:
        pr.append(L([(xk, 232.0), (xk, 232.0 + (Y63 + 12.0 - 232.0) * g_k)], INK, 3.0, 0.9 * min(1.0, g_k * 2), dash=(10, 10), caps=False, name="marker-2"))
    # fix pass 4 (M63-1): the numeral `2` at the foot of the dashed line, and `a little under 2` at the end of bar A, joined to it by a leader
    pr.append(T(spec, "two", "note", (xk, 854.0), INK, fadet(t, c["grown"]), align="centre"))
    xe = x63(VAL63["a"])
    w = P._advance(spec["strings"]["marker"], "note")
    pr.append(T(spec, "marker", "note", (xk - 34.0 - w, 606.0), INK, a_k))
    pr += leader((xe, 546.0), (xe, 514.0), a_k, "marker")
    return pr, {}


def _bar_label(spec, key, alpha, y0):
    """'1.78 ms per century, ancient eclipses to modern records, 720 BC to AD 2015' on three lines, the figure larger (the same string)."""
    s = spec["strings"]["bar_" + key]
    head, rest = s.split(", ", 1)
    mid, tail = rest.rsplit(", ", 1)
    num, unit = head.split(" ", 1)
    return [T(spec, "bar_" + key, "note", (AX63[0], y0), INK, alpha, shown=head + ",", runs=[(num, "label"), ("\u2009" + unit + ",", "note")]),
            T(spec, "bar_" + key, "note", (AX63[0], y0 + 74.0), INK, alpha, shown=mid + ","),
            T(spec, "bar_" + key, "note", (AX63[0], y0 + 148.0), INK, alpha, shown=tail)]


def picture_63(spec, st, i, n, params, prev=None):
    return G.view("G-space", params, i, n)


RO.SCENES[63] = scene_63
RO.PICTURES[63] = picture_63


# ================================================================== cards 41, 52, 58, 65 (cards): words on the slow star ground
def scene_41(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    XL, XR = 480.0, 1440.0
    pr.append(L([(960.0, 250.0), (960.0, 820.0)], STOPPED, 2.5, 0.6 * fade(t, 0.0, 0.8), caps=False, name="divider"))
    for X, kh, kt, kn, k1, k2, ch, ct, c1 in ((XL, "venus", "turnsl", "d243", "nofield", None, c["venus"], c["turnsl"], c["d243"]),
                                               (XR, "mercury", "turnsr", "d59", "afield", "weaker", c["mercury"], c["turnsr"], c["d59"])):
        pr.append(T(spec, kh, "hero", (X, 330.0), INK, fadet(t, ch), align="centre"))
        pr.append(T(spec, kt, "note", (X, 440.0), INK2, fadet(t, ct), align="centre"))
        num, unit = spec["strings"][kn].split(" ", 1)
        pr.append(T(spec, kn, "hero", (X, 600.0), INK, fadet(t, c1), align="centre", runs=[(num, "hero"), ("\u2009" + unit, "unit")]))
    pr.append(T(spec, "nofield", "label", (XL, 730.0), INK, fadet(t, c["nofield"]), align="centre"))
    pr.append(T(spec, "afield", "label", (XR, 730.0), INK, fadet(t, c["afield"]), align="centre"))
    pr.append(T(spec, "weaker", "label", (XR, 825.0), INK, fadet(t, c["weaker"]), align="centre"))
    return pr, {}


def picture_card(spec, st, i, n, params, prev=None):
    return G.view("G-space", params, i, n)


RO.SCENES[41] = scene_41
RO.PICTURES[41] = picture_card


def scene_52(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    s = spec["strings"]
    # fix pass 6 (M52-2): the key line `would have to take that spin away` is at full brightness for at least 1.5 s: it begins its fade-in
    # 0.38 s before its cue word (the lane's 0.4 s rule) and the card leaves late, finishing just before the second card's first word
    out_a = 1.0 - fade(t, c["this"] - 0.33, 0.25)     # the first card leaves as the second begins
    for key, y, cue in (("s1", 400.0, c["to"]), ("s2", 520.0, c["something"]), ("s3", 640.0, c["take"])):
        a_in = fade(t, cue - 0.38, 0.3) if key == "s3" else fadet(t, cue)
        pr.append(T(spec, key, "label", (960.0, y), INK, a_in * out_a, align="centre"))
    # the second card: one string, set on two lines, each word entering in its turn from `this` to `make`
    words = s["s4"].split(" ")
    lines = (" ".join(words[:5]), " ".join(words[5:]))
    k_claim = hs((t - c["claim"]) / 0.4)
    n_w = len(words)
    idx = 0
    for j, ln in enumerate(lines):
        wl = ln.split(" ")
        x = 960.0 - P._advance(ln, "label") / 2
        pre = ""
        for w in wl:
            tk = c["this"] + (c["make"] - c["this"]) * idx / max(1, n_w - 1)
            col = P.mix_hex(INK, AMBER, k_claim) if w == "claim" else INK
            pr.append(T(spec, "s4", "label", (x + (P._advance(pre, "label") if pre else 0.0), 470.0 + 100.0 * j), col, fadet(t, tk, 0.3), shown=w))
            pre += w + " "
            idx += 1
    return pr, {}


RO.SCENES[52] = scene_52
RO.PICTURES[52] = picture_card


def scene_58(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    k = hs((t - c["forecast"]) / 0.3)
    a = fade(t, 0.0, 0.35)
    pr.append(T(spec, "none", "hero", (960.0, 450.0), INK, a, align="centre", shown="None of this"))
    pr.append(T(spec, "none", "hero", (960.0, 620.0), INK, a, align="centre", shown="is a forecast"))
    return pr, {}


RO.SCENES[58] = scene_58
RO.PICTURES[58] = picture_card



# ---- card 65: the credit of the 2012 satellite composite, read from the rights row at build time (never typed here) ------------
_REPO = __import__("pathlib").Path(__file__).resolve().parents[4]
COMPOSITE_ROW_ID = "nasa-bm2012-west-8000"
COMPOSITE_PREFIX = "Satellite composite, 4 January 2012: "           # the wording of rights/disclosure.json on_screen_credits entry 6


def composite_credit() -> str:
    """The end-card credit line: the disclosure prefix plus the `attribution` field of the rights row `nasa-bm2012-west-8000`."""
    import json
    rows = json.load(open(_REPO / "production/audiovisual/earth-stops/rights/assets.json"))
    rows = rows if isinstance(rows, list) else rows.get("assets", list(rows.values()))
    row = [r for r in rows if isinstance(r, dict) and r.get("id") == COMPOSITE_ROW_ID]
    if len(row) != 1 or not row[0].get("attribution"):
        raise ValueError("rights row %s or its attribution is missing" % COMPOSITE_ROW_ID)
    attr = row[0]["attribution"]
    text = attr if attr.startswith(COMPOSITE_PREFIX) else COMPOSITE_PREFIX + attr          # the row already carries the prefix: never doubled
    disc = json.load(open(_REPO / "production/audiovisual/earth-stops/rights/disclosure.json"))["on_screen_credits"]
    if not any(c.rstrip(".").endswith(text.rstrip(".")) for c in disc):   # the disclosure sentence ends with a full stop of its own
        raise ValueError("disclosure.json no longer words the composite credit as the rights row does")
    return text


def wrap2(text: str, role: str = "note", max_w: float = 1560.0) -> list:
    """Break `text` at word boundaries into the fewest lines no wider than max_w, balanced (greedy over the fewest line count)."""
    words = text.split(" ")
    for k in range(1, 5):
        best = None
        if k == 1:
            cand = [[" ".join(words)]]
        else:
            import itertools
            cand = []
            for cuts in itertools.combinations(range(1, len(words)), k - 1):
                idx = (0,) + cuts + (len(words),)
                cand.append([" ".join(words[idx[i]:idx[i + 1]]) for i in range(k)])
        ok = [c for c in cand if max(P._advance(x, role) for x in c) <= max_w]
        if ok:
            return min(ok, key=lambda c: max(P._advance(x, role) for x in c))
    raise ValueError("cannot wrap")


ISS_ROW_ID = "nasa-iss071e067117"


def iss_credit() -> str:
    """The end-card courtesy line: the `attribution` field of the rights row `nasa-iss071e067117`, word for word (contract v4 row R-E7)."""
    import json
    rows = json.load(open(_REPO / "production/audiovisual/earth-stops/rights/assets.json"))
    rows = rows if isinstance(rows, list) else rows.get("assets", list(rows.values()))
    row = [r for r in rows if isinstance(r, dict) and r.get("id") == ISS_ROW_ID]
    if len(row) != 1 or not row[0].get("attribution"):
        raise ValueError("rights row %s or its attribution is missing" % ISS_ROW_ID)
    return row[0]["attribution"]


def scene_65(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    pr.append(T(spec, "earnalism", "hero", (960.0, 230.0), INK, fadet(t, c["earnalism"]), align="centre"))
    pr.append(T(spec, "maps", "note", (960.0, 320.0), INK, fadet(t, c["maps"]), align="centre"))
    pr += lines_text(spec, "views", "note", 960.0, 404.0, 74.0, ("Views rendered by Earnalism. Synthetic narration.", "No NASA endorsement implied."), INK, fadet(t, c["views"]), align="centre")
    pr += lines_text(spec, "courtesy", "note", 960.0, 562.0, 74.0, wrap2(spec["strings"]["courtesy"], "note", 1650.0), INK, fadet(t, c["courtesy"]), align="centre")
    pr += lines_text(spec, "composite", "note", 960.0, 794.0, 74.0, wrap2(spec["strings"]["composite"]), INK, fadet(t, c["composite"]), align="centre")
    return pr, {}


RO.SCENES[65] = scene_65
RO.PICTURES[65] = picture_card
