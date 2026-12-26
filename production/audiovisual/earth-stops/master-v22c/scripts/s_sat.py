"""Shots 49 to 52 (contract es11, es12).  Changed from rev_v22c.py: the film's one muted globe on black with stars
(P01), a small shaded satellite and a thin ring (P27), labels timed to their words (L12, M11, L8)."""
import math

import numpy as np

import cues_v22c as Q
from look_v22c import *  # noqa: F401,F403
import look_v22c as L

C48_LIGHT = unit((0.48, 0.30, 0.82))       # the sun of shots 36 to 48 (one direction); 49 starts from it
L50 = unit((-0.52, 0.34, 0.78))
LBIG = unit((0.48, 0.30, 0.82))
C, R = (960.0, 600.0), 330.0               # 660 px: 61 per cent of the frame height
LAT_EQ, LON0 = 30.0, 5.0
ORBIT = 720.0 / R                          # ring radius in Earth radii (compressed: "not to scale")
DRIFT = 34.0 * 234 / FPS                   # where shot 49 leaves the stars


def proj(lon, rad, lat0, c=C, Rg=R):
    d, la = math.radians(lon - LON0), math.radians(lat0)
    x, y, z = rad * math.sin(d), -rad * math.sin(la) * math.cos(d), rad * math.cos(la) * math.cos(d)
    return (c[0] + Rg * x, c[1] - Rg * y), z, math.hypot(x, y)


def visible_runs(samples):
    runs, cur = [], []
    for p, z, r in samples:
        if z < 0 and r < 1.0:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1:
        runs.append(cur)
    return runs


def orbit_ring(img, lat0, a_ring, draw=1.0, alpha=1.0):
    lons = np.linspace(LON0, LON0 + 360 * draw, int(361 * draw) + 2)
    pts = [proj(l, a_ring, lat0) for l in lons]
    for run in visible_runs(pts):
        stroke(img, [run], 1.4, NOTE, 0.40 * alpha)
    near, cur = [], []
    for p, z, r in pts:
        if z >= 0:
            cur.append(p)
        elif cur:
            near.append(cur)
            cur = []
    near.append(cur)
    stroke(img, near, 2.4, NOTE, 0.66 * alpha)


def satellite(img, c, alpha=1.0, k=1.0, sun=(-0.6, -0.5)):
    """A small generic satellite drawn with shaded faces: foil body, two cell panels, a dish.  No real craft."""
    if alpha <= 0.003:
        return
    x, y = c
    if alpha > 0.05:
        L.body("satellite", x - 82 * k, y - 34 * k, x + 82 * k, y + 34 * k)
    q = lambda dx, dy: (x + dx * k, y + dy * k)
    stroke(img, [[q(-24, 2), q(24, 2)]], 4.0 * k, c8(150, 156, 168), alpha)
    for s in (-1, 1):                                              # the two panels, seen slightly from above
        a, b = (24, 78) if s > 0 else (-78, -24)
        face = [q(a + 5, -20), q(b + 5, -20), q(b - 5, 22), q(a - 5, 22)]
        grad_fill(img, face, c8(84, 128, 196), c8(16, 34, 78), q(a, -22), q(b, 26), alpha)
        for j in range(1, 4):
            xx = a + (b - a) * j / 4
            stroke(img, [[q(xx + 5, -20), q(xx - 5, 22)]], 1.3 * k, c8(150, 178, 224), 0.75 * alpha)
        stroke(img, [[q(a, 1), q(b, 1)]], 1.3 * k, c8(150, 178, 224), 0.75 * alpha)
        stroke(img, [face + [face[0]]], 2.0 * k, c8(196, 204, 218), alpha)
    top = [q(-19, -19), q(-7, -29), q(25, -29), q(13, -19)]
    side = [q(13, -19), q(25, -29), q(25, 13), q(13, 23)]
    front = [q(-19, -19), q(13, -19), q(13, 23), q(-19, 23)]
    grad_fill(img, front, c8(236, 196, 118), c8(128, 92, 40), q(-19, -19), q(13, 23), alpha)
    grad_fill(img, top, c8(252, 226, 164), c8(196, 160, 96), q(-19, -29), q(25, -19), alpha)
    grad_fill(img, side, c8(120, 90, 46), c8(62, 46, 24), q(13, -29), q(25, 23), alpha)
    for face in (front, top, side):
        stroke(img, [face + [face[0]]], 1.2 * k, c8(84, 62, 30), 0.8 * alpha)
    stroke(img, [[q(-3, 23), q(-3, 33)]], 2.4 * k, c8(170, 176, 188), alpha)
    grad_fill(img, ellipse(q(-3, 37), 15 * k, 8 * k), c8(226, 230, 238), c8(96, 102, 116), q(-16, 32), q(10, 44), alpha)
    lit_ball(img, q(-3, 36), 3.4 * k, c8(150, 210, 250), alpha=alpha)


def chip(img, s, cx, cy, px, alpha, strike=0.0):
    if alpha <= 0.003:
        return
    w = width_of(s, "m", px)
    box = (cx - w / 2 - 22, cy - px * 0.72, cx + w / 2 + 22, cy + px * 0.72)
    inside(s + " (chip)", box[0] - 1, box[1] - 1, box[2] + 1, box[3] + 1)
    rrect(img, box, 12, alpha=alpha)
    text(img, s, cx - w / 2, cy + px * 0.34, px, INK, alpha, shadow=0)
    if strike > 0:
        stroke(img, [[(cx - w / 2 - 8, cy + px * 0.06), (cx - w / 2 - 8 + (w + 16) * strike, cy + px * 0.06)]], 6.0, AMBER, alpha)


def tether(img, lon, lat0, alpha, phase=0.0):
    a = [proj(lon, k, lat0) for k in np.linspace(ORBIT - 0.09, 1.0, 80)]
    for run in visible_runs(a):
        stroke(img, dashes(run, 13, 9, phase), 2.6, INK, 0.9 * alpha)


def spot_mark(img, lon, lat0, alpha, lit=1.0):
    p, z, _ = proj(lon, 1.0, lat0)
    if z <= 0:
        return
    ring = ellipse(p, 15, 15, 50)
    stroke(img, [ring], 7.0, c8(5, 10, 20), alpha * 0.9)
    stroke(img, [ring], 3.6, INK, alpha)
    disc(img, p, 5.5, SKY, alpha * lit)


def shot49(i):
    t = i / FPS
    n = Q.frames(49)
    img = sky(drift=34.0 * t)                              # the view turns with the ground: the stars and the Sun go by
    u = ease(t, 0.0, 1.7)
    lat0 = lerp(90.0, LAT_EQ, u)
    cx, cy, Rg = lerp(1190.0, C[0], u), lerp(560.0, C[1], u), lerp(330.0, R, u)    # from shot 48's last framing
    v = ease(t, 1.0, (n - 1) / FPS)
    light = unit((1 - v) * C48_LIGHT + v * L50)
    globe(img, cx, cy, Rg, lat0, LON0 + (-40.0 - LON0) * (1 - u), 0.0, sun=light,
          clouds=ease(t, 0.2, 1.6))                             # shot 48 ends cloudless: today's clouds come in
    d = ease(t, 1.2, 2.6)
    if d > 0:
        orbit_ring(img, lat0, lerp(1.55, ORBIT, ease(t, 1.2, 2.4)), draw=d)
    sat_a = ease(t, 4.0, 4.5)
    if sat_a > 0:
        p = proj(LON0, 1.0, lat0)[0]
        ring_a = sat_a * ease(t, 5.6, 6.0)
        for k in range(3):
            f = (t / 1.6 + k / 3.0) % 1.0
            stroke(img, [ellipse(p, 16 + 52 * f, (16 + 52 * f) * 0.62, 60)], 2.4, SKY, ring_a * (1 - f))
        spot_mark(img, LON0, lat0, sat_a)
        hov = ease(t, 4.4, 5.2)
        if hov > 0:
            tether(img, LON0, lat0, hov, phase=26 * t)
        satellite(img, proj(LON0, ORBIT, lat0)[0], sat_a)
    tag(img, "Today")
    text(img, "The satellites", 136, 252, 66, INK, ease(t, 0.25, 0.65))
    text(img, "altitude", 1800, 252, 56, INK, ease(t, 3.35, 3.75), align="right")
    text(img, "35,786 km", 1800, 320, 56, INK, ease(t, 3.35, 3.75), align="right")
    text(img, "not to scale", 1092, 130, 48, NOTE, ease(t, 2.0, 2.5), align="right")    # as in shot 50
    build(img, i, [("hovers", Q.on(49, "hovers")), ("over", Q.on(49, "over"))], 136, 920, 60)      # L12
    build(img, i, [("one spot", Q.on(49, "one"))], 136, 996, 60)
    return img


PLACES = [LON0 + 30.0 * k for k in range(1, 13)]


def shot50(i):
    t = i / FPS
    n = Q.frames(50)
    img = sky(drift=DRIFT)                                  # ground not turning: stars, Sun, clouds and land all hold
    globe(img, C[0], C[1], R, LAT_EQ, LON0, 0.0, sun=L50)
    orbit_ring(img, LAT_EQ, ORBIT)
    gone = 360.0 * i / (n - 1)                              # one lap, one rate, back over the start on the last frame
    lon = LON0 + gone
    eq_a = ease(t, 5.2, 5.6)
    if eq_a > 0:
        ring = [proj(l, 1.0, LAT_EQ) for l in np.linspace(LON0, LON0 + 360, 361)]
        stroke(img, visible_runs(ring), 1.8, NOTE, 0.55 * eq_a)
        swept = [proj(l, 1.0, LAT_EQ) for l in np.linspace(LON0, lon, max(3, int(gone) + 2))]
        stroke(img, visible_runs(swept), 6.0, SKY, eq_a, glow=0.45)
        for plon in PLACES:
            p, z, _ = proj(plon, 1.0, LAT_EQ)
            if z <= 0.05:
                continue
            want = plon - LON0
            lit = ease(gone, want - 6, want + 1)
            lit_ball(img, p, 9 + 3 * lit, tuple(lerp(np.array(NOTE), np.array(SKY), lit)), alpha=eq_a, glow=0.7 * lit)
            f = (gone - want) / 36.0
            if 0 <= f < 1:
                stroke(img, [ellipse(p, 14 + 46 * f, 14 + 46 * f, 60)], 3.0, INK, 1 - f)
    spot_mark(img, LON0, LAT_EQ, 1.0)
    tether(img, lon, LAT_EQ, 0.9)
    span = min(48.0, gone)
    if span > 2:
        for k in range(6):
            seg = [proj(l, ORBIT, LAT_EQ)[0] for l in np.linspace(lon - span * (6 - k) / 6, lon - span * (5 - k) / 6, 12)]
            stroke(img, [seg], 2.4 + k * 0.6, SKY, 0.16 + 0.15 * k, glow=0.25)
    sat = proj(lon, ORBIT, LAT_EQ)[0]
    head = [proj(l, ORBIT, LAT_EQ)[0] for l in np.linspace(lon + 14, lon + 19, 8)]
    arrow(img, head, 4.0, SKY, 1.0, head=22, glow=0.0)
    satellite(img, sat)
    p, z, _ = proj(lon, 1.0, LAT_EQ)
    lab = fr(i, Q.on(50, "sweeping"), 12) * (clamp(z / 0.2) if z > 0 else 0.0)
    if lab > 0:
        chip(img, "passing place after place", 920, 190, 48, lab)
    tag(img, "Case 3: no spin left")
    a = ease(t, 0.0, 0.4) * (1 - ease(t, 7.3, 7.7))
    build(img, i, [("Kepler's", 0), ("third law", Q.on(50, "third"))], 136, 252, 66, alpha=a)
    b = ease(t, 2.4, 2.8) * (1 - ease(t, 7.3, 7.7))
    text(img, "period depends", 136, 326, 48, NOTE, b)
    build(img, i, [("on size", Q.on(50, "size"))], 136, 386, 48, NOTE, alpha=1 - ease(t, 7.3, 7.7))
    g = ease(t, 5.2, 5.6)
    text(img, "ground:", 1800, 934, 60, INK, g, align="right")
    text(img, "not turning", 1800, 1010, 60, INK, g, align="right")
    c = ease(t, 8.8, 9.2)
    if c > 0:
        label = "23 h 56 min"
        text(img, label, 1800, 254, 84, INK, c, face="b", align="right")
        gx = 1800 - width_of(label, "b", 84) - 52
        ringpts = lambda a0, a1: [(gx + 27 * math.sin(q), 224 - 27 * math.cos(q)) for q in np.linspace(a0, a1, 90)]
        stroke(img, [ringpts(0, 2 * math.pi)], 5.0, NOTE, 0.35 * c)
        if gone > 2:
            stroke(img, [ringpts(0, math.radians(gone))], 7.0, SKY, c)
    h = fr(i, Q.on(50, "hovering"), 6)
    if h > 0:
        hx, hy = max(312.0, sat[0] - 320.0), min(978.0, sat[1] + 160.0)
        chip(img, "hovering", hx, hy, 56, h, strike=ease(t, 13.95, 14.25))
    text(img, "not to scale", 1092, 130, 48, NOTE, 1.0, align="right")
    return img


# ------------------------------------------------------------------ 51 and 52: the large globe
BIG_C, BIG_R, BIG_LAT = (1440.0, 596.0), 440.0, 16.0
SPIN_RATE = 8.0


def spin51(t):
    if t < 2.0:
        u = t / 2.0
        return SPIN_RATE * 2.0 * (u ** 3 - u ** 4 / 2)
    return SPIN_RATE * (1.0 + (t - 2.0))


def scrim(img, alpha=0.3):
    x = np.linspace(0, W - 1, W, dtype=np.float32)
    a = (alpha * (1 - smooth(880.0, 1180.0, x)))[None, :, None]
    img *= 1 - a


def spin_arrow(img, cx, cy, Rg, lat0, amount, alpha, phase):
    if alpha <= 0.003 or amount <= 0.02:
        return
    lons = np.linspace(-31, -31 + 86 * amount, 80)
    pts = [proj(LON0 + l, 1.075, lat0, (cx, cy), Rg)[0] for l in lons]
    stroke(img, [pts], 9.0, SKY, 0.45 * alpha, glow=0.4)
    stroke(img, dashes(pts, 34, 26, phase), 9.0, SKY, alpha)
    arrow(img, pts[-6:], 9.0, SKY, alpha, head=36, glow=0.0)


def shot51(i):
    t = i / FPS
    img = sky(drift=DRIFT)
    u = ease(t, 0.0, 2.0)
    cx, cy, Rg = lerp(C[0], BIG_C[0], u), lerp(C[1], BIG_C[1], u), lerp(R, BIG_R, u)
    lat0 = lerp(LAT_EQ, BIG_LAT, u)
    light = unit((1 - u) * L50 + u * LBIG)
    globe(img, cx, cy, Rg, lat0, LON0, spin51(t), sun=light)
    gone = 1 - ease(t, 0.0, 0.5)
    if gone > 0:
        orbit_ring(img, lat0, ORBIT, alpha=gone)
        eq = [proj(l, 1.0, lat0, (cx, cy), Rg) for l in np.linspace(LON0, LON0 + 360, 361)]
        stroke(img, visible_runs(eq), 6.0, SKY, gone, glow=0.45)
        spot_mark(img, LON0, lat0, gone)
        tether(img, LON0, lat0, 0.9 * gone)
        satellite(img, proj(LON0, ORBIT, lat0)[0], gone)
    a = ease(t, 3.1, 3.7)
    spin_arrow(img, cx, cy, Rg, lat0, ease(t, 3.1, 4.6), a, 60 * t)
    scrim(img, 0.3 * u)
    tag(img, "Today")
    at51 = Q.onsets(51)
    build(img, i, list(zip("Could anything really do this?".split(), at51)), 136, 262, 64)
    build(img, i, [(w, Q.on(51, w)) for w in ("the", "energy", "in", "Earth's", "spin")], 136, 366, 56, NOTE)
    e = ease(t, 5.16, 5.6)
    if e > 0:
        x = 136
        text(img, "2.14 \u00d7 10", x, 545, 138, INK, e, face="b")
        x += width_of("2.14 \u00d7 10", "b", 138) + 6
        text(img, "29", x, 484, 74, INK, e, face="b")
        x += width_of("29", "b", 74) + 16
        text(img, "J", x, 545, 76, INK, e)
        x += width_of("J", "m", 76) + 32
        text(img, "=", x, 545, 120, AMBER, ease(t, 8.76, 9.1), face="b")
    y = ease(t, 9.76, 10.2)
    if y > 0:
        x = 136
        text(img, "roughly", x, 708, 62, AMBER, y)
        x += width_of("roughly ", "m", 62)
        text(img, "360", x, 708, 150, AMBER, y, face="b")
        x += width_of("360", "b", 150) + 18
        text(img, "million years", x, 708, 62, AMBER, y)
    build(img, i, [("of world", Q.on(51, "of")), ("total energy supply", Q.on(51, "total"))], 136, 808, 56)    # M11
    build(img, i, [("at", Q.on(51, "at")), ("2024 rate", Q.on(51, "2024"))], 136, 884, 56, NOTE)
    return img


def shot52(i):
    t = i / FPS
    img = sky(drift=DRIFT)
    base = spin51((Q.frames(51) - 1) / FPS) + SPIN_RATE / FPS
    k = 1.0 + 0.06 * i / (Q.frames(52) - 1)                 # no spin left: the globe is held; only the camera pushes in
    globe(img, BIG_C[0], BIG_C[1], BIG_R * k, BIG_LAT, LON0, base, sun=LBIG)
    scrim(img, 0.3)
    tag(img, "Case 3: no spin left")
    w = Q.onsets(52)                                        # L8: the first sentence stays; the second goes under it
    one = "To|stop|the|whole|planet|something|outside|Earth|would|have|to|take|that|spin|away".split("|")
    two = "This film does not claim any way to make it happen".split()
    words52 = one + two
    rows = ((0, 5, 300, 58), (5, 8, 384, 58), (8, 12, 468, 58), (12, 15, 552, 58), (15, 20, 724, 56),
            (20, 26, 806, 56))
    for k0, k1, y, px in rows:
        x = 136
        for k in range(k0, k1):
            colour = INK
            if words52[k] == "claim":
                colour = tuple(lerp(np.array(INK), np.array(AMBER), fr(i, w[k] + 6, 8)))
            text(img, words52[k], x, y, px, colour, fr(i, w[k], 6), "m")
            x += width_of(words52[k] + " ", "m", px)
    return img


SHOTS = {49: shot49, 50: shot50, 51: shot51, 52: shot52}
