"""Shots 26, 27 and 29 (contract es06, es07): the film's one globe with a day and night side (today's lights, for place
only), the night lightened so the land stays readable (P20); shaded schematic tiles, larger (P19); the provenance notes
come first and alone, then one rule at a time (H5); the whole "Not modelled" panel from the first frames (H6)."""
import math

import numpy as np

import cues_v23c as Q
from look_v23c import *  # noqa: F401,F403

C, R = (1392.0, 550.0), 492.0
LAT0, LON0 = 20.0, 22.0
L26 = unit((-0.74, 0.26, 0.62))                  # day on the left
TEAL = c8(40, 214, 160)
SUNC = c8(255, 214, 92)


def earth(img, u):
    """u 0: lit from the left; u 1: the night half of the year, lightened so land and sea stay readable.
    On a stopped Earth the Sun moves EASTWARD (it rises in the west): half a turn through the front to the back
    right, so the day side leaves eastward and night comes in from the west (LR-055)."""
    az = math.atan2(L26[0], L26[2]) + math.pi * u
    h = math.hypot(L26[0], L26[2])
    s = unit((h * math.sin(az), L26[1], h * math.cos(az)))
    globe(img, C[0], C[1], R, LAT0, LON0, 0.0, sun=s, night=(1.35, 0.34))


def provenance(img, x=136, y=842):
    lines(img, ["satellite composite, not live", "today's lights, for place only", "night side lightened"],
          x, y, 44, 54, colour=NOTE)


def inset(img, a):
    """The latitude inset: a shaded, lit ball in equal-area latitude (height = sine of latitude), no coastlines."""
    if a <= 0:
        return
    box = (106, 172, 470, 570)
    inside("latitude inset", *box)
    rrect(img, box, 14, alpha=a)
    text(img, "schematic", 288, 232, 48, INK, a, align="centre")
    cx, cy, r = 288.0, 406.0, 142.0
    n = int(2 * r + 4)
    x0, y0 = int(cx - n / 2), int(cy - n / 2)
    X = (x0 + np.arange(n, dtype=np.float32) + 0.5 - cx) / r
    Y = -(y0 + np.arange(n, dtype=np.float32) + 0.5 - cy) / r
    X, Y = np.meshgrid(X, Y)
    rr = np.sqrt(X * X + Y * Y)
    Z = np.sqrt(np.clip(1 - rr * rr, 0, 1))
    s = unit((-0.5, 0.45, 0.74))
    lam = np.clip(X * s[0] + Y * s[1] + Z * s[2], 0, 1)
    edge_lat = math.sin(math.radians(66.56))
    cap = np.clip((np.abs(Y) - edge_lat) * r + 0.5, 0, 1)[..., None]
    col = np.array(c8(108, 142, 178), np.float32) * (1 - cap) + np.array(TEAL, np.float32) * cap
    col = col * np.where(cap > 0.5, (0.86 + 0.22 * lam)[..., None], (0.34 + 0.80 * lam)[..., None]) + (lam ** 24)[..., None] * 0.14
    m = (np.clip((1 - rr) * r + 0.5, 0, 1) * a)[..., None]
    img[y0:y0 + n, x0:x0 + n] = img[y0:y0 + n, x0:x0 + n] * (1 - m) + np.clip(col, 0, 1) * m
    stroke(img, dashes([(cx - r, cy), (cx + r, cy)], 18, 12), 3.0, INK, 0.9 * a)
    half = r * math.sqrt(1 - edge_lat ** 2)
    for y in (cy - r * edge_lat, cy + r * edge_lat):          # where the caps begin (66.56 degrees)
        stroke(img, [[(cx - half - 16, y), (cx + half + 16, y)]], 3.0, TEAL, a)


def year_clock(img, c, r, first, second, a):
    """The year as a shaded dial: it lights for about half the year, then shows the other half dark."""
    if a <= 0:
        return
    lit_disc(img, c, r + 9, c8(70, 82, 104), c8(20, 26, 40), a)
    lit_disc(img, c, r, c8(30, 38, 58), c8(10, 14, 26), a)
    for f, top, bottom, start in ((first, SUNC, c8(170, 116, 30), 180.0), (second, c8(96, 122, 164), c8(36, 50, 80), 0.0)):
        if f <= 0.01:
            continue
        pts = [c] + arc(c, r, start, start - 180.0 * f, 60)
        grad_fill(img, pts, top, bottom, (c[0] - r * 0.6, c[1] - r * 0.8), (c[0] + r * 0.5, c[1] + r * 0.8), a)
    stroke(img, [arc(c, r + 8, 0, 360, 90)], 2.0, c8(150, 164, 190), a)


def rules(img, i26, a_clock):
    """The inset's two rules, one at a time.  i26 is the frame counted from the start of shot 26."""
    a = fr(i26, Q.at(26, "stood") - 4)
    inset(img, a)
    if a > 0:
        text(img, "rises in the", 500, 248, 46, INK, a)
        text(img, "western sky", 500, 304, 46, INK, a)
        leader(img, (340, 330), (488, 262), a)
    b = fr(i26, Q.at(26, "about") - 6)
    if b > 0:
        rrect(img, (108, 612, 140, 648), 4, fill_col=TEAL, edge=None, alpha=b)
        text(img, "some longitudes: depends", 158, 644, 46, INK, b)
        text(img, "how it stopped", 158, 700, 46, INK, b)
    s = fr(i26, Q.at(26, "Sun") - 6)
    if s > 0:
        disc(img, (560.0, 446.0), 30, c8(255, 176, 40), s, glow=0.75)
        lit_ball(img, (560.0, 446.0), 30, c8(255, 236, 150), sun=(0.15, 0.2, 0.97), alpha=s)
        arrow(img, [(612, 446), (672, 446)], 9.0, SUNC, s, head=30)
    year_clock(img, (794.0, 446.0), 66.0, a_clock[0], a_clock[1], a)
    if a > 0:       # V22-06: the dial is named as long as it is up, as in shot 24 (where the narrator says "a year")
        text(img, "a year", 794, 580, 50, INK, a, align="centre")


def shot26(i):
    img = sky()
    earth(img, 0.0)
    tag(img, "Case 3: no spin left")
    rules(img, i, (ease(i, Q.at(26, "Sun"), Q.at(26, "year") + 4), 0.0))
    provenance(img)
    return img


def shot27(i):
    n = Q.frames(27)
    img = sky()
    earth(img, ease(i, 0, Q.at(27, "half") - 2))
    tag(img, "Case 3: no spin left")
    rules(img, Q.frames(26) + i, (1.0, ease(i, Q.at(27, "down") - 6, Q.at(27, "half") + 4)))
    provenance(img)
    return img


def shot29(i):
    img = sky()
    earth(img, ease(i, Q.at(29, "how"), Q.frames(29) - 8))
    tag(img, "Case 3: no spin left")
    provenance(img, 136, 232)
    panel_build(img, i, [[("Not modelled:", 0)], [("its temperatures", Q.on(29, "how"))]], 106, 790, 58, 74)
    return img


SHOTS = {26: shot26, 27: shot27, 29: shot29}
