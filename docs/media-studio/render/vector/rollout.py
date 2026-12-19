#!/usr/bin/env python3
"""Look roll-out (17 December 2026): the fifteen remaining diagram shots drawn as pictures, with the facts on them.

Same pipeline as the proof shots (pictures.py): every shot is scene_NN(spec, t) -> (marks and labels as primitives, state) and
picture_NN(spec, state, i, n, params) -> the lit base picture of the subject (float RGB, H x W x 3), then `pictures.render_frame`
adds the marks, the finishing pass and the HUD. Registered in `SCENES` / `PICTURES`, which `pictures.scene` / `pictures.picture`
consult. All text comes from the spec by key; no string, figure or cue time is in this file.

Builders (one serves several shots; look spec 11):
  planet_pole   the Earth seen from above the North Pole, lit (insets.earth_pole)       62 25 10 12 32 60
  moon          a plain lit sphere (no surface detail is invented)                       30 32 62
  planet_side   the Earth seen from the equator, north up, lit, optionally oblate        17 33 35 51
  cutaway       the cut-away planet of shot 14 (cutaway.py)                               20 39
  stage         the lit ground-air-sea section with shaded objects on it                  06 09
"""
from __future__ import annotations
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import pictures as P
import insets as I
import grounds as G
import tokens as K

W, H, FPS = P.W, P.H, P.FPS
L, T, D = P.L, P.T, P.D
fade, ease = P.fade, P.ease
INK, INK2, SKY, DATA, AMBER, STOPPED = K.INK, K.INK2, K.SKY, K.DATA, K.TAKEAWAY, K.STOPPED
LEAD = 0.15                       # labels start to fade in this long before their word, so they are full by its end (v6, V44)
SCENES: dict = {}
PICTURES: dict = {}
GROUND: dict = {}                 # shot -> ground name


def register(n, ground="G-space"):
    def deco(fn):
        return fn
    return deco


def cue_t(spec, action, k=0) -> float:
    return P._cue(spec, action, k)


def cue_end(spec, action, k=0) -> float:
    c = [c for c in spec["cues"] if c["action"] == action][k]
    return float(c["t"]) + float(c.get("dur") or 0.0)


def fig_runs(s: str, role: str = "hero"):
    return P._figure_runs(s, role)


def hs(x):
    """Smooth 0..1 clamp."""
    return ease(x)


# ------------------------------------------------------------------ small drawing helpers

def seg(a, b, colour, width, alpha, name, glow=0.0, **kw):
    return L([a, b], colour, width, alpha, glow=glow, name=name, **kw)


def arrow_h(x0, x1, y, colour, width, alpha, name, head=30.0, glow=0.8, grow=1.0):
    """Horizontal arrow from x0 toward x1, grown by `grow`; its head grows with its shaft (no full-size head alone, V40)."""
    xe = x0 + (x1 - x0) * grow
    n = abs(xe - x0)
    if n < 2:
        return None
    return L([(x0, y), (xe, y)], colour, width, alpha, glow=glow, head=head * ease(min(1.0, n / 70.0)), name=name)


def bracket(x0, x1, y, up, colour, width, alpha, name):
    """A dimension bracket under (up=-1: above) a span: a line with two end ticks. Returns the primitives."""
    out = [L([(x0, y), (x1, y)], colour, width, alpha, caps=False, name=name)]
    for xx in (x0, x1):
        out.append(L([(xx, y), (xx, y + 12 * up)], colour, width, alpha, caps=False, name=name + "-tick"))
    return out


def block(a, b, y, colour, alpha, width, name, glow=0.9):
    return P._block(a, b, y, colour, alpha, width, name, glow=glow)


def ring_arrows(C, R, alpha, n=11, span_px=54.0, colour=SKY, skip_below=285.0, name="ring-unit", gap=14.0, width=6, glow=0.5):
    """Short counter-clockwise (east) arrows along the limb: the ground moves like this all round the equator."""
    out = []
    ang = span_px / (R + gap) * 180.0 / math.pi
    for k in range(n):
        a0 = -90.0 + 360.0 * (k + 1) / (n + 1)
        if C[1] - (R + gap) * math.sin(math.radians(a0)) < skip_below:
            continue
        out.append(L(P.arc_pts(C, R + gap, a0 - ang / 2, a0 + ang / 2, n=6), colour, width, alpha, glow=glow, head=17, name=name))
    return out


# ------------------------------------------------------------------ bodies (RGBA straight alpha, float32)

def _sphere_light(sun_deg, elev_deg=0.0):
    a, e = math.radians(sun_deg), math.radians(elev_deg)
    return np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)], np.float32)


@lru_cache(maxsize=16)
def moon_img(R: int, sun_deg: float, gain: float = 1.0, elev: float = 28.0):
    """A plain lit sphere seen from the front (the Moon of 30, 32, 62): Lambert light from sun_deg (screen angle, counter-clockwise
    from east, y up), a soft terminator, no surface detail and no atmosphere (look spec 3: nothing is invented for the Moon)."""
    ss = 2
    n = int(2 * R + 8)
    N = n * ss
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x = (xx - c) / (R * ss)
    y = -(yy - c) / (R * ss)
    r2 = x * x + y * y
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    s = _sphere_light(sun_deg, elev)
    ndl = x * s[0] + y * s[1] + z * s[2]
    soft = np.clip((ndl + 0.08) / 0.36, 0, 1)
    lit = np.clip(ndl, 0, 1) ** 0.8 * soft
    alb = np.array([0.74, 0.72, 0.69], np.float32)
    col = alb * (0.012 + lit * 1.05 * gain)[..., None]
    rgb = np.clip(col, 0, 1) ** (1 / 2.2)
    edge = np.clip((1.0 - np.sqrt(r2)) * R * ss + 0.5, 0, 1)
    rgba = np.concatenate([rgb, edge[..., None]], -1)
    pm = rgba.copy(); pm[..., :3] *= pm[..., 3:4]
    pm = pm.reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-6, pm[..., :3] / np.maximum(al, 1e-6), 0)
    return pm.astype(np.float32)


def earth_side(R: float, lon_rad: float, light, p: dict, ry: float = 1.0, halo_on=True) -> np.ndarray:
    """The Earth seen from the equator, north up (orthographic), lit from `light` (unit vector: x right, y up, z to the viewer).
    Same maps, same light model and same atmosphere as insets.earth_pole; east is to the right (a longitude lam sits at screen
    angle lam + lon_rad). ry < 1 flattens the disc (a schematic oblateness, shot 17). RGBA straight alpha, side 2 * (R + halo)."""
    halo = float(p["halo_px"])
    n = int(math.ceil(2 * (R + halo))) + 2
    ss = 2
    N = n * ss
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x = (xx - c) / (R * ss)
    y = -(yy - c) / (R * ss * ry)
    r2 = x * x + y * y
    inside = r2 < 1.0
    z = np.sqrt(np.clip(1.0 - r2, 0, 1))
    m, cl = I._maps(p["map"], p["clouds"])
    lat = np.arcsin(np.clip(y, -1, 1))
    lam = np.arctan2(x, z) - lon_rad
    u = ((lam + math.pi) / (2 * math.pi)) % 1.0
    v = (math.pi / 2 - lat) / math.pi
    col = I._bilinear(m, u, v)
    cc = I._bilinear(cl, u, v)[..., None] * float(p["cloud_gain"])
    col = col * (1 - cc) + 0.85 * cc
    s = np.asarray(light, np.float32)
    ndl = x * s[0] + y * s[1] + z * s[2]
    ts = float(p.get("term_soft", 0.0))
    x_ = np.clip((ndl + ts * 0.5) / ts, 0, 1)
    soft = x_ * x_ * (3 - 2 * x_)
    lit_ = np.clip(ndl + ts * 0.18, 0, 1) ** float(p.get("light_pow", 0.9))
    lit = col * (float(p["ambient"]) + lit_ * soft)[..., None]
    atm = I._hex(p["atmosphere"]) ** 2.2
    if p.get("night"):
        lights = I._bilinear(I._night(p["night"]), u, v)[..., None] * (1 - 0.7 * cc / max(float(p["cloud_gain"]), 1e-6))
        lit = lit + I._hex(p.get("night_tint", "#FFC27A")) * lights * float(p["night_gain"]) * (1 - soft)[..., None]
    rim = (1 - z) ** 3 * np.clip(ndl * 0.8 + float(p.get("rim_floor", 0.0)), 0, 1)
    lit = lit + atm * (rim * float(p["rim_gain"]))[..., None]
    lit = lit * float(p["exposure"])
    rgb = np.clip(lit, 0, 1) ** (1 / 2.2)
    rr = np.sqrt(r2)
    outer = np.exp(-np.clip(rr - 1.0, 0, None) * R / (halo * 0.35)) * np.clip(ndl / np.maximum(rr, 1e-6) * 0.8 + float(p.get("halo_floor", 0.0)), 0, 1)
    edge = np.clip((1.0 - rr) * R * ss + 0.5, 0, 1)
    halo_a = np.where(rr >= 1.0, outer * 0.55, 0.0) if halo_on else np.zeros_like(rr)
    a = np.clip(edge + halo_a * (1 - edge), 0, 1)
    halo_rgb = np.clip(atm ** (1 / 2.2) * 1.15, 0, 1)
    out_rgb = np.where(inside[..., None], rgb, halo_rgb)
    rgba = np.concatenate([out_rgb, a[..., None]], axis=2).astype(np.float32)
    pm = rgba.copy(); pm[..., :3] *= pm[..., 3:4]
    pm = pm.reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-6, pm[..., :3] / np.maximum(al, 1e-6), 0)
    return pm


def paste(pic, img, cx, cy):
    P.paste_rgba(pic, img, cx, cy)


def earth_params(params):
    return params["insets"]["earth_v2"]


def check_inputs(spec, params):
    ip = earth_params(params)
    return [(ip["map"], ip["map_sha256"]), (ip["clouds"], ip["clouds_sha256"]), (ip["night"], ip["night_sha256"])]


def post_marks(spec, state, out, cam):
    """Light added after the marks (shot-specific); none by default."""
    return out


# ================================================================== shot 62: tides, the main brake (planet_pole + moon)
# The Earth from above the North Pole, turning counter-clockwise (east). The Moon stands upper right, whole and inside the frame,
# drawn at its true size ratio to the Earth (0.2725); its distance is not to scale, and `not to scale` stands under it (fix pass 1,
# V58). Tide flow: arrows just outside the limb run toward the Moon axis on both sides (water is drawn toward the near and the
# far bulge). The blue spin arrow turns counter-clockwise; the amber brake arrow opposes it (clockwise), on the same side.
E62 = (960.0, 532.0)                    # V108: 110 px right and 12 px lower: the title ends at about x 845; the limb there is now about 65 px below its baseline (was 26)
R62 = 262.0
MOON62 = (1690.0, 372.0)
MOONR62 = 0.2725 * R62 * 1.0 + 0.0        # true ratio of the Moon's radius to the Earth's
ROT62 = 8.0                               # degrees a second the picture turns (a drawing choice)
SUN62 = 150.0


def moon_dir62() -> float:
    """Screen direction (degrees, counter-clockwise, y up) of the Moon from the Earth's centre."""
    return math.degrees(math.atan2(-(MOON62[1] - E62[1]), MOON62[0] - E62[0]))


def scene_62(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec), P.eyebrow(spec, "title", fade(t, c["label"] - 0.2, 0.4))]
    th = moon_dir62()
    Rr = R62 + 36.0
    # the Moon axis: a thin dashed line from the Earth toward the Moon, with the tide arrows converging on it at both ends
    a_t = fade(t, c["tide_arrows"] - 0.1, 0.4)
    g_t = hs((t - c["tide_arrows"]) / 0.9)
    if a_t > 0:
        mx = [(E62[0] + (R62 + 70) * math.cos(math.radians(th)), E62[1] - (R62 + 70) * math.sin(math.radians(th))),
              (MOON62[0] - MOONR62 - 24.0, E62[1] - (MOON62[0] - MOONR62 - 24.0 - E62[0]) * math.tan(math.radians(th)))]
        pr.append(L(mx, DATA, 2.2, 0.55 * a_t, dash=(10, 12), name="moon-axis"))
        for end, sgn in ((th, 1), (th + 180.0, 1)):
            for side in (-1, 1):
                a_from, a_to = end + side * 62.0, end + side * 16.0
                pts = P.arc_pts(E62, Rr, a_from, a_from + (a_to - a_from) * g_t, n=14)
                if g_t > 0.02:
                    pr.append(L(pts, SKY, 6.5, 0.95 * a_t, glow=0.55, head=26 * ease(min(1.0, g_t * 2)), name="tide-arrow"))
    # the spin arrow (blue, counter-clockwise, at the bottom) is there from the start; the brake (amber) opposes it from `brake`
    spin = P.arc_pts(E62, R62 + 52, 250.0, 292.0, n=10)
    pr.append(L(spin, SKY, 7, 0.95 * fade(t, c["earth"] + 0.5, 0.8), glow=0.55, head=28, name="spin-arrow"))
    g_b = hs((t - c["brake"]) / 0.7)
    if g_b > 0.02:
        brake = P.arc_pts(E62, R62 + 82, 292.0, 292.0 - 42.0 * g_b, n=10)
        pr.append(L(brake, AMBER, 7.5, 0.97, glow=0.7, head=30 * ease(min(1.0, g_b * 2)), name="brake-arrow"))
    # 'biggest influence' with a leader to the Moon
    a_m = fade(t, c["moon"] - LEAD, 0.35)
    pr.append(T(spec, "moon", "note", (1590.0, 172.0), INK, a_m, align="right"))   # V108: the Earth moved right, the label sits above the arrows
    lead_a, lead_b = (1602.0, 160.0), (MOON62[0] - MOONR62 * 0.74, MOON62[1] - MOONR62 * 0.72)
    pr.append(L([lead_a, lead_b], "#0A0F18", 5.0, 0.55 * a_m, name="leader-halo-moon", caps=False))
    pr.append(L([lead_a, lead_b], INK2, 2.5, 0.9 * a_m, name="leader-moon"))
    # fix pass 1 (V58): the Moon's size is true but its distance is not; `not to scale` by the Moon for the whole shot
    pr.append(T(spec, "notscale", "credit", (MOON62[0], MOON62[1] + MOONR62 + 52.0), INK2, fade(t, 0.0, 0.4), align="centre"))
    return pr, {"rot": ROT62 * t}


def picture_62(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    img = I.earth_pole(R62, math.radians(st["rot"]), math.radians(SUN62), earth_params(params))
    paste(pic, img, E62[0], E62[1])
    paste(pic, moon_img(int(round(MOONR62)), SUN62 + 0.0), MOON62[0], MOON62[1])
    return pic


SCENES[62] = scene_62
PICTURES[62] = picture_62


# ------------------------------------------------------------------ shared: a lit planet seen from the pole, with a ring of spin
def picture_pole(spec, st, i, n, params, C, R, sun_deg, rot_key="rot", extras=None):
    pic = G.view("G-space", params, i, n)
    img = I.earth_pole(R, math.radians(st[rot_key]), math.radians(sun_deg), earth_params(params))
    paste(pic, img, C[0], C[1])
    for fn in extras or []:
        fn(pic)
    return pic


def check_mark(x, y, size, colour, alpha, g=1.0, name="check"):
    """A check mark drawn as two strokes, the long one growing after the short one."""
    a = (x - 0.5 * size, y + 0.05 * size)
    b = (x - 0.12 * size, y + 0.42 * size)
    c = (x + 0.62 * size, y - 0.46 * size)
    out = []
    g1 = min(1.0, g * 2.0)
    out.append(L([a, (a[0] + (b[0] - a[0]) * g1, a[1] + (b[1] - a[1]) * g1)], colour, 9, alpha, glow=0.7, name=name))
    if g > 0.5:
        g2 = (g - 0.5) * 2.0
        out.append(L([b, (b[0] + (c[0] - b[0]) * g2, b[1] + (c[1] - b[1]) * g2)], colour, 9, alpha, glow=0.7, name=name))
    return out


# ================================================================== shot 25: the drift and the spin add to the day (planet_pole)
# A plain true-scale sum of time: the day 24 h = 86,400 s is X25 px; the turn of 23 h 56 min 4 s is 86,164.1 s and the Sun's drift
# (the extra turn to face the Sun again) 235.9 s, a 3.8 px piece at this scale: drawn true, not enlarged (look spec 8), made
# readable by its glow and a leader. The sum bar below is the same two pieces end to end.
X0_25, LEN25, Y25A, Y25B = 650.0, 1150.0, 390.0, 700.0
SPIN_S, DAY_S = 86164.0905, 86400.0
C25, R25 = (370.0, 520.0), 235.0
ROT25 = 9.0


DRIFT25 = 72.0      # fix pass 1 (V56, amendment 1 rule 2): the drift (3.1 px at true scale) is drawn enlarged, with `not to scale`


def limb25(y):
    """The point on the globe's limb level with row y (right side): the bars lead out of the planet from here (V57)."""
    dy = y - C25[1]
    return (C25[0] + math.sqrt(max(R25 * R25 - dy * dy, 0.0)), y)


def scene_25(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    drift_px = DRIFT25
    spin_px = LEN25 - drift_px
    xd, xs = X0_25, X0_25 + drift_px
    a_d = fade(t, c["bar_drift"], 0.45)
    pr.append(block(xd, xd + drift_px, Y25A, INK, a_d, 15, "drift-bar", glow=1.2))
    pr.append(L([(xd + 2.0, Y25A - 56), (xd + 2.0, Y25A - 16)], INK2, 2.5, 0.9 * a_d, name="leader-drift", caps=False))
    pr.append(T(spec, "drift", "note", (xd, Y25A - 72), INK, a_d))
    # V56: the drift piece is enlarged, and says so beside it in both rows; V57: each row leads out of the planet's limb
    pr.append(T(spec, "notscale", "credit", (xd, Y25A + 52), INK2, a_d))
    for yy, a_ in ((Y25A, a_d), (Y25B, fade(t, c["sum_bar"] - LEAD, 0.35))):
        l0 = limb25(yy)
        pr.append(L([(l0[0] + 6, yy), (xd - 8, yy)], INK2, 2.2, 0.6 * a_, dash=(8, 8), caps=False, name="limb-lead"))
    g_s = hs((t - c["bar_spin"]) / 1.0)
    a_s = fade(t, c["bar_spin"] - LEAD, 0.3)
    if g_s > 0.001:
        pr.append(block(xs, xs + spin_px * g_s, Y25A, SKY, 0.97, 15, "spin-bar", glow=0.55))
    pr.append(T(spec, "spin", "note", (X0_25 + LEN25, Y25A - 36), INK, a_s, align="right"))
    # the sum: the same two pieces end to end below, growing as one bar; its label is the one amber figure
    g_u = hs((t - c["sum_bar"]) / 1.0)
    if g_u > 0.001:
        x_end = X0_25 + LEN25 * g_u
        pr.append(block(xd, min(xd + drift_px, x_end), Y25B, INK, 1.0, 15, "sum-drift", glow=1.2))
        if x_end > xs:
            pr.append(block(xs, x_end, Y25B, SKY, 0.97, 15, "sum-bar", glow=0.55))
    a_u = fade(t, c["sum_bar"] - LEAD, 0.35)
    pr.append(T(spec, "notscale", "credit", (xd, Y25B + 52), INK2, a_u))
    pr.append(T(spec, "sum", "hero", (X0_25 + LEN25, Y25B - 52), AMBER, a_u, align="right", runs=[("24", "hero"), ("-hour day", "unit")]))
    g_c = hs((t - c["check"]) / 0.45)
    if g_c > 0.01:
        pr.extend(check_mark(X0_25 + LEN25 - 40, Y25B + 84, 62, INK, 1.0, g_c))
    return pr, {"rot": ROT25 * t}


def picture_25(spec, st, i, n, params, prev=None):
    return picture_pole(spec, st, i, n, params, C25, R25, 165.0)


SCENES[25] = scene_25
PICTURES[25] = picture_25


# ================================================================== shot 10: the equator's speed against the fastest wind (planet_pole)
# Both speeds are bars from one zero rule, in the true ratio 465 : 100 (2.688 px per m/s). The equator bar leaves the planet where
# the ground moves east (6 o'clock of the pole view), with the unit arrows of the ground riding the limb; at `bracket` the bar is
# divided into pieces the length of the wind bar (the wind bar itself is drawn on `wind`), so `more than 4x` is what is drawn: four
# whole pieces and a part.
X0_10, PX10 = 480.0, 2.688
C10, R10 = (480.0, 372.0), 168.0
Y10E, Y10W = 606.0, 742.0
ROT10 = 6.0


def scene_10(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    ve, vw = float(spec["chart"]["bars"][0]["value"]), float(spec["chart"]["bars"][1]["value"])
    Le, Lw = ve * PX10, vw * PX10
    t_ax = cue_t(spec, "axis")
    t_e, t_w = cue_t(spec, "bar", 0), cue_t(spec, "bar", 1)
    # the ground's speed all round the equator (unit arrows on the limb), brightening as the equator bar's label arrives
    eq = 0.45 + 0.4 * math.exp(-((t - t_e - 0.3) / 0.5) ** 2)
    pr.extend(ring_arrows(C10, R10, eq, skip_below=250.0))
    # the zero rule and its labels
    a_ax = fade(t, t_ax - LEAD, 0.35)
    pr.append(L([(X0_10, Y10E - 30), (X0_10, Y10W + 24)], INK2, 3, 0.8 * a_ax, caps=False, name="zero-rule"))
    pr.append(T(spec, "zero", "note", (X0_10 - 22, Y10E + 15), INK, a_ax, align="right"))
    pr.append(T(spec, "unit", "note", (X0_10 - 86, Y10E + 15), INK, a_ax, align="right"))   # V64: `m/s` 24 px clear of the rule's 0 (was 3 px: read `m/s0`)
    # the equator bar
    g_e = hs((t - t_e) / 1.1)
    x_e = X0_10 + Le * g_e
    t_b = c["bracket"]
    a_br = fade(t, t_b - LEAD, 0.35)
    k_div = hs((t - t_b + 0.3) / 0.5)                     # the notches that divide it into wind-length pieces
    if g_e > 0.001:
        pieces = int(Le // Lw)
        edges = [X0_10 + Lw * k for k in range(pieces + 1)] + [X0_10 + Le]
        for a_, b_ in zip(edges, edges[1:]):
            gap = 4.0 * k_div
            if min(b_, x_e) - a_ - gap > 1:
                pr.append(block(a_, min(b_ - gap, x_e), Y10E, SKY, 0.97, 22, "eq-piece", glow=1.0))
    pr.append(T(spec, "equator", "note", (X0_10 + Le, Y10E - 56), INK, fade(t, t_e - LEAD, 0.35), align="right"))   # V64: 18 px higher
    # bracket over the whole bar (it is `more than 4x` the wind), the figure hangs from it; the card replaces it
    a_card0 = fade(t, c["card"] - LEAD, 0.35)
    yb = Y10E + 44.0
    pr.extend(bracket(X0_10 + 2, X0_10 + Le - 2, yb, -1, INK, 3.5, 0.9 * a_br * (1 - a_card0), "bracket"))
    XR = 1560.0
    pr.append(L([(XR, yb), (XR, yb + 20)], INK, 3.5, 0.9 * a_br * (1 - a_card0), caps=False, name="bracket-notch"))
    a_card = a_card0
    a_ratio = fade(t, t_b - LEAD, 0.35)
    rs = spec["strings"]["ratio"]
    pr.append(T(spec, "ratio", "hero", (XR, yb + 20 + 12 + P.CAP["hero"]), INK, a_ratio * (1 - a_card), align="centre",
                runs=[("more than ", "key"), ("4", "hero"), ("\u2009x", "unit")] if rs == "more than 4x" else None))
    # the wind bar and its mark (the length the wind bar will have is dashed from `bracket`)
    g_w = hs((t - t_w) / 0.8)
    pr.append(L([(X0_10 + Lw, Y10W - 26), (X0_10 + Lw, Y10W + 26)], INK2, 2.5, 0.7 * a_br * (1 - g_w), dash=(6, 6), caps=False, name="wind-mark"))
    if g_w > 0.001:
        pr.append(block(X0_10, X0_10 + Lw * g_w, Y10W, SKY, 0.97, 22, "wind-bar", glow=1.0))
    a_wl = fade(t, t_w - LEAD, 0.35)
    s_ = spec["strings"]["wind"]
    cut = s_.index(" for ")
    for j, part in enumerate((s_[:cut], s_[cut + 1:])):
        pr.append(T(spec, "wind", "note", (X0_10 + 12, Y10W + 84 + 76 * j), INK, a_wl, shown=part))
    # the card replaces the bracket; its last word is emphasised (a rule under it, no strike)
    pr.append(T(spec, "card", "key", (1210.0, 330.0), AMBER, a_card, align="centre"))
    a_em = hs((t - c["emphasis"]) / 0.5)
    cs = spec["strings"]["card"]
    w_all = P._advance(cs, "key")
    w_last = P._advance(cs.split(" ")[-1], "key")
    xr = 1210.0 + w_all / 2
    pr.append(L([(xr - w_last, 352.0), (xr - w_last + w_last * a_em, 352.0)], AMBER, 4, 0.95 * a_card, glow=0.5, caps=False, name="forecast-rule"))
    return pr, {"rot": ROT10 * t}


def picture_10(spec, st, i, n, params, prev=None):
    return picture_pole(spec, st, i, n, params, C10, R10, 158.0)


SCENES[10] = scene_10
PICTURES[10] = picture_10


# ================================================================== shot 12: the weight of a person held still on the stopped ground (planet_pole)
# Weight at the equator is the full bar (100 per cent, 10 px per cent). The rise, 0.3333 per cent, is 3.3 px at that scale, so it is
# shown on a zoom panel fed by the bar's tip: a ruler 0 to 0.5 per cent (the panel's own scale, labelled `zoomed: 0 to 0.5 per cent`)
# and the rise as a bar on it, two thirds of the way along. The planet turns until `ground` and then stands still (the ground is
# stopped): its turn eases to zero as the label arrives.
C12, R12 = (400.0, 470.0), 205.0
X12, Y12, LEN12 = 640.0, 470.0, 1000.0
ROT12 = 8.0
PZ12 = (930.0, 600.0, 1800.0, 880.0)         # the zoom panel (x0, y0, x1, y1)


def rot12(spec, t) -> float:
    tg = cue_t(spec, "ground_label")
    n = 200
    ts = np.linspace(0.0, t, n + 1)
    v = ROT12 * (1.0 - np.array([ease((x - tg) / 0.7) for x in ts]))
    return float(np.trapezoid(v, ts)) if t > 0 else 0.0


def scene_12(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    rise = float(spec["params"]["rise_percent"])
    axis = float(spec["params"]["zoom_axis_percent"])
    # the person's place (a dot on the limb where the weight acts) and the full weight bar leaving it
    g_f = hs((t - c["full_bar"]) / 0.9)
    pr.append(D((C12[0] + R12 + 12, Y12), 8, INK, fade(t, c["full_bar"], 0.4), glow=0.9, name="person"))
    if g_f > 0.001:
        pr.append(block(X12, X12 + LEN12 * g_f, Y12, SKY, 0.97, 22, "weight-bar", glow=1.0))
    pr.append(T(spec, "weight", "note", (X12 + LEN12, Y12 - 38), INK, fade(t, c["weight_label"] - LEAD, 0.35), align="right"))
    # `ground held still` under the planet, with a leader to the ground at the person
    a_g = fade(t, c["ground_label"] - LEAD, 0.35)
    pr.append(T(spec, "ground", "note", (C12[0], C12[1] + R12 + 92), INK, a_g, align="centre"))
    p0 = (C12[0] + 40, C12[1] + R12 + 30)
    p1 = (C12[0] + R12 + 6.0, Y12 + 16.0)          # fix pass 1 (V65): the leader ends at the person's dot
    pr.append(L([p0, p1], "#0A0F18", 5.0, 0.55 * a_g, caps=False, name="leader-halo-ground"))
    pr.append(L([p0, p1], INK2, 2.5, 0.9 * a_g, name="leader-ground"))
    # the zoom: lines from the bar's tip to a panel with its own ruler
    a_z = fade(t, c["zoom"] - LEAD, 0.4)
    x0, y0, x1, y1 = PZ12
    tip = (X12 + LEN12, Y12)
    pr.append(L([(tip[0] + 2, tip[1] + 14), (x1, y0)], INK2, 2.2, 0.6 * a_z, dash=(8, 8), caps=False, name="zoom-line"))
    pr.append(L([(tip[0] - 2, tip[1] + 14), (x0, y0)], INK2, 2.2, 0.6 * a_z, dash=(8, 8), caps=False, name="zoom-line"))
    pr.append(L([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], INK2, 2.5, 0.8 * a_z, caps=False, name="zoom-frame"))
    pr.append(T(spec, "zoom", "note", (x0 + 24, y0 + 62), INK, a_z))
    ru_y = y1 - 60
    xa, xb = x0 + 50, x1 - 50
    pr.append(L([(xa, ru_y), (xb, ru_y)], INK2, 3, 0.9 * a_z, caps=False, name="zoom-ruler"))
    for xx in (xa, xb):
        pr.append(L([(xx, ru_y - 12), (xx, ru_y + 12)], INK2, 3, 0.9 * a_z, caps=False, name="zoom-tick"))
    # the rise on the zoomed ruler: from the 100 per cent mark (the bar's tip) a third of a percent, amber
    g_r = hs((t - c["rise_label"]) / 0.7)
    L_r = (xb - xa) * rise / axis
    if g_r > 0.001:
        pr.append(block(xa, xa + L_r * g_r, ru_y - 34, AMBER, 0.97, 22, "rise-bar", glow=1.0))
    pr.append(T(spec, "third", "note", (xa, ru_y - 74), AMBER, fade(t, c["rise_label"] - LEAD, 0.35)))
    return pr, {"rot": rot12(spec, t)}


def picture_12(spec, st, i, n, params, prev=None):
    return picture_pole(spec, st, i, n, params, C12, R12, 160.0)


SCENES[12] = scene_12
PICTURES[12] = picture_12


# ================================================================== shot 32: a day twelve times the Moon's (moon + planet_pole)
# The Moon (plain lit sphere) and the Earth drawn at their true size ratio (0.2725), each with a bar from its own side: the Moon's
# day, 29.5 Earth days, and the Earth's with no spin, a year. Bars in true proportion (365.25 : 29.53 = 12.37). At `bracket` the
# Earth bar is laid out in Moon-day pieces (twelve whole ones and the part), and `about 12 x` hangs from the bracket.
X32 = 520.0
LEN32 = 1280.0
MOONLEN32 = LEN32 * 29.53 / 365.25
C32E, R32E = (292.0, 600.0), 150.0
C32M, R32M = (292.0, 282.0), 41.0
YM32, YE32 = 282.0, 600.0
ROT32 = 0.0                               # fix pass 1 (V52): `Case 3: no spin left`, so the planet is held still


def scene_32(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    g_m = hs((t - c["bar_moon"]) / 0.6)
    g_e = hs((t - c["bar_earth"]) / 1.1)
    dim = 1.0                                              # fix pass 1 (V59): nothing dims at `take the Moon only`; the takeaway stays full
    if g_m > 0.001:
        pr.append(block(X32, X32 + MOONLEN32 * g_m, YM32, "#DCE3EC", 0.97, 20, "moon-bar", glow=0.8))
    pr.append(T(spec, "moon", "note", (X32 + MOONLEN32 + 30, YM32 + 16), INK, fade(t, c["bar_moon"] - LEAD, 0.35)))
    t_b = c["bracket"]
    k_div = hs((t - t_b + 0.2) / 0.5)
    if g_e > 0.001:
        x_end = X32 + LEN32 * g_e
        pieces = int(LEN32 // MOONLEN32)
        edges = [X32 + MOONLEN32 * k for k in range(pieces + 1)] + [X32 + LEN32]
        for a_, b_ in zip(edges, edges[1:]):
            gap = 4.0 * k_div
            if min(b_, x_end) - a_ - gap > 1:
                pr.append(block(a_, min(b_ - gap, x_end), YE32, SKY, 0.97 * dim, 20, "earth-piece", glow=0.9 * dim))
    pr.append(T(spec, "earth", "note", (X32 + LEN32, YE32 - 36), INK, fade(t, c["bar_earth"] - LEAD, 0.35) * dim, align="right"))
    a_br = fade(t, t_b - LEAD, 0.35)
    yb = YE32 + 42.0
    pr.extend(bracket(X32 + 2, X32 + LEN32 - 2, yb, -1, INK, 3.5, 0.9 * a_br * dim, "bracket"))
    XR = X32 + LEN32 / 2
    pr.append(L([(XR, yb), (XR, yb + 20)], INK, 3.5, 0.9 * a_br * dim, caps=False, name="bracket-notch"))
    rs = spec["strings"]["ratio"]
    pr.append(T(spec, "ratio", "hero", (XR, yb + 20 + 12 + P.CAP["hero"]), AMBER, a_br * dim, align="centre",
                runs=[("about ", "key"), ("12", "hero"), ("\u2009x", "unit")] if rs == "about 12 x" else None))
    pr.append(T(spec, "take", "label", (X32 + MOONLEN32 + 30, YM32 + 96), INK, fade(t, c["text"] - LEAD, 0.4)))
    pr.append(T(spec, "sense", "credit", (P.SAFE[2] - 40, P.SAFE[3] - 22), INK2, fade(t, c["caption"] - LEAD, 0.4), align="right"))
    return pr, {"rot": ROT32 * t}


def picture_32(spec, st, i, n, params, prev=None):
    def moon(pic):
        paste(pic, moon_img(int(R32M), 150.0), C32M[0], C32M[1])
    return picture_pole(spec, st, i, n, params, C32E, R32E, 150.0, extras=[moon])


SCENES[32] = scene_32
PICTURES[32] = picture_32


# ================================================================== shot 60: two milliseconds on a day of 86,400 s (planet_pole + zoomed chart)
# The planet's day is a ring round it (one turn, 86,400 s); the excess, about 2 ms, is 2.3e-8 of that ring and cannot be seen on it:
# a seam on the ring at the point where the turn closes feeds the zoomed vertical axis 0 to 3 ms, on which the excess is the amber
# bar. The note says so. The timeline below runs 1820 to 2015 in proportion.
C60, R60 = (360.0, 520.0), 165.0
AX60 = 720.0                      # x of the vertical axis
Y60_0, Y60_3 = 720.0, 230.0       # axis rows for 0 and 3 ms (fix pass 1: raised 80 px so the timeline has its own row, V53)
TL60 = (900.0, 1705.0, 820.0)     # timeline x0, x1, y: starts right of the bar, 100 px under the 0 tick (V53: was on the axis line)
BAR60 = (AX60 + 40.0, 48.0)       # the bar's left edge and width: a block clear of the axis and ticks (V55: was an 84 px stroke)
ROT60 = 6.0


def scene_60(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    ch = spec["chart"]
    v_max = float(ch["axis_max"])
    val = float(ch["bars"][0]["value"])
    a_ax = fade(t, c["axis_and_note"], 0.5)
    pr.append(L([(AX60, Y60_0), (AX60, Y60_3)], INK2, 3, 0.9 * a_ax, caps=False, name="axis"))
    for k in range(4):
        yy = Y60_0 + (Y60_3 - Y60_0) * k / v_max
        pr.append(L([(AX60 - 14, yy), (AX60, yy)], INK2, 3, 0.9 * a_ax, caps=False, name="tick"))
        pr.append(T(spec, f"tick_{k}", "note", (AX60 - 30, yy + 15), INK, a_ax, align="right"))
    pr.append(T(spec, "axis_title", "note", (AX60 + 20, Y60_3 - 40), INK, a_ax))
    # the day ring and its seam, with the dashed line that feeds the zoomed axis
    ring_a = 0.55 * a_ax
    pr.append(L(P.arc_pts(C60, R60 + 30, 0, 360, n=90), DATA, 2.2, ring_a, dash=(8, 10), caps=False, name="day-ring"))
    seam = (C60[0] + R60 + 30, C60[1])
    pr.append(D(seam, 7, INK, a_ax, glow=1.0, name="seam"))
    pr.append(L([(seam[0] + 14, seam[1] + 6), (AX60, Y60_0)], INK2, 2.2, 0.6 * a_ax, dash=(8, 9), caps=False, name="feed"))   # V55: ends on the axis at 0
    # the bar (amber, one colour), growing from zero, the label at its top
    t0, dur = cue_t(spec, "bar_grow"), float(_cue_dur(spec, "bar_grow"))
    g = hs((t - t0) / dur)
    y_top = Y60_0 + (Y60_3 - Y60_0) * (val * g) / v_max
    bx, bw = BAR60
    if g > 0.001:   # V55: a block like the other bars (square ends, a glow scaled to a 22 px bar, so no flat halo covers the axis)
        pr.append(L([(bx + bw / 2, Y60_0), (bx + bw / 2, y_top)], AMBER, bw, 0.95, glow=0.7, glow_w=bw + 14.0, caps=False, name="bar"))
    pr.append(T(spec, "bar_label", "label", (bx, Y60_0 + (Y60_3 - Y60_0) * val / v_max - 52), AMBER, fade(t, c["bar_label"] - LEAD, 0.35)))
    # the zoom note (two lines); `86,400 s` turns amber on the note_pulse cue and stays
    s_ = spec["strings"]["zoom_note"]
    words = s_.split(" ")
    lines = [" ".join(words[:2]), " ".join(words[2:6]), " ".join(words[6:9]), " ".join(words[9:])]
    assert " ".join(lines) == s_
    sub = "86,400 s"
    x_n, y_n = 1200.0, 290.0
    gap2 = 26.0                   # V66: a paragraph gap after `plotted,` so the note reads as its two clauses
    ys_ = [y_n, y_n + 78, y_n + 156 + gap2, y_n + 234 + gap2]
    for j, ln in enumerate(lines[:3]):
        pr.append(T(spec, "zoom_note", "note", (x_n, ys_[j]), INK, a_ax, shown=ln))
    l4 = lines[3]
    i_sub = l4.index(sub)
    k_am = hs((t - cue_t(spec, "note_pulse")) / 0.5)
    pr.append(T(spec, "zoom_note", "note", (x_n, ys_[3]), INK, a_ax, shown=l4[:i_sub]))
    pr.append(T(spec, "zoom_note", "note", (x_n + P._advance(l4[:i_sub], "note"), ys_[3]), P.mix_hex(INK, AMBER, k_am), a_ax, shown=sub))
    pr.append(T(spec, "not_exact", "note", (x_n, ys_[3] + 120), INK, fade(t, c["note"] - LEAD, 0.4)))
    # the timeline: 1820 to 2015 in proportion; the marker `2015` and the mark `since around 1820`
    x0, x1, yt = TL60
    a_t = fade(t, c["timeline"] - LEAD, 0.35)
    y0_, y1_ = [float(v) for v in spec["params"]["timeline_years"]]
    pr.append(L([(x0, yt), (x1, yt)], INK2, 3, 0.9 * a_t, caps=False, name="timeline"))
    pr.append(L([(x0, yt - 10), (x0, yt + 10)], INK2, 3, 0.9 * a_t, caps=False, name="timeline-start"))   # V53: its own end ticks
    pr.append(L([(x1, yt - 14), (x1, yt + 14)], INK, 4, a_t, caps=False, name="mark-2015"))
    pr.append(T(spec, "year", "note", (x1, yt + 64), INK, a_t, align="right"))
    g_m = hs((t - c["mark"]) / 0.7)
    a_m = fade(t, c["mark"] - LEAD, 0.4)
    if g_m > 0.001:
        pr.append(L([(x0, yt - 14), (x0, yt + 14)], INK, 4, a_m, caps=False, name="mark-1820"))
        pr.append(L([(x0, yt), (x0 + (x1 - x0) * g_m, yt)], AMBER, 6, 0.95 * a_m, glow=0.5, caps=False, name="since-bar"))
    pr.append(T(spec, "since", "note", (x0, yt + 64), INK, a_m))
    return pr, {"rot": ROT60 * t}


def _cue_dur(spec, action):
    return next(float(c["dur"]) for c in spec["cues"] if c["action"] == action)


def picture_60(spec, st, i, n, params, prev=None):
    return picture_pole(spec, st, i, n, params, C60, R60, 160.0)


SCENES[60] = scene_60
PICTURES[60] = picture_60


# ================================================================== shot 30: a long day on the Moon (moon)
# The Moon seen from above its pole, lit from the left by a fixed Sun (the lit half is the day side). A dot on the equator is the
# ground: it goes once round during the day bar, from the lit side into the dark and back to the lit side, so the picture is one
# lunar day. The day bar grows to the right with it. Below, the temperature bar spans the equator's range; the ends are labelled.
C30, R30 = (430.0, 560.0), 215.0
SUN30 = 180.0
X30, LEN30, YD30, YT30 = 800.0, 960.0, 470.0, 760.0


def scene_30(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec), P.eyebrow(spec, "title", fade(t, c["title"] + 0.2, 0.4))]
    a_m = fade(t, c["moon"] - 0.2, 0.5)
    t0, t1 = c["day_bar"], c["temp_frame"] - 0.3
    g = hs((t - t0) / (t1 - t0))
    # the ground dot: starts on the lit side (west limb in this picture) and goes once round counter-clockwise, the way every
    # pole view of the film turns (fix pass 1, V51: was clockwise); it fades in over 0.3 s from `day_bar` (V61: was a 1-frame pop)
    ang = 180.0 + 360.0 * g
    dot = (C30[0] + (R30 + 10) * math.cos(math.radians(ang)), C30[1] - (R30 + 10) * math.sin(math.radians(ang)))
    if g > 0.001:
        pr.append(D(dot, 10, AMBER, fade(t, t0, 0.3), glow=1.0, name="ground-dot"))
    pr.append(L(P.arc_pts(C30, R30 + 34, 0, 360, n=90), DATA, 2.0, 0.35 * a_m, dash=(8, 12), caps=False, name="orbit-ring"))
    # `almost no air`: a note under the Moon with a leader to its limb
    a_a = fade(t, c["caption"] - LEAD, 0.35)
    pr.append(T(spec, "air", "note", (C30[0], C30[1] + R30 + 102), INK, a_a, align="centre"))
    # V62: the leader runs from just above the label's top edge straight up to the limb (it touched neither before)
    lx = C30[0] - 60.0
    p0 = (lx, C30[1] + R30 + 102 - P.CAP["note"] - 9.0)
    p1 = (lx, C30[1] + math.sqrt(R30 * R30 - (lx - C30[0]) ** 2) + 3.0)
    pr.append(L([p0, p1], "#0A0F18", 5.0, 0.55 * a_a, caps=False, name="leader-halo-air"))
    pr.append(L([p0, p1], INK2, 2.5, 0.9 * a_a, name="leader-air"))
    # the day bar (true to nothing but itself: its end is the day) with its label above
    if g > 0.001:
        pr.append(block(X30, X30 + LEN30 * g, YD30, SKY, 0.97, 22, "day-bar", glow=0.9))
    pr.append(T(spec, "day", "label", (X30 + LEN30, YD30 - 40), INK, fade(t, c["day_label"] - LEAD, 0.35), align="right"))
    # the temperature bar: one colour, the whole span of the equator's range, with its frame label above
    g_t = hs((t - c["temp_frame"]) / 0.9)
    if g_t > 0.001:
        pr.append(block(X30, X30 + LEN30 * g_t, YT30, DATA, 0.97, 22, "temp-bar", glow=0.8))
    pr.append(T(spec, "equator", "note", (X30, YT30 - 40), INK, fade(t, c["temp_frame"] - LEAD, 0.35)))
    mn = spec["strings"]["min"]   # V63: typeset with a true minus sign (U+2212); the string itself is the plan's
    pr.append(T(spec, "min", "label", (X30, YT30 + 94), INK, fade(t, c["label_min"] - LEAD, 0.35), shown=mn.replace("-", "\u2212", 1)))
    pr.append(T(spec, "max", "label", (X30 + LEN30, YT30 + 94), AMBER, fade(t, c["label_max"] - LEAD, 0.35), align="right"))
    return pr, {"g": g, "a": a_m}


def picture_30(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    paste(pic, moon_img(int(C30[1] * 0 + R30), SUN30, 1.0, 0.0), C30[0], C30[1])
    return pic


SCENES[30] = scene_30
PICTURES[30] = picture_30


# ------------------------------------------------------------------ shared: a side view of the Earth, a banded plain disc, paths
LIGHT_SIDE = np.array([-0.70, 0.30, 0.65], np.float32)
LIGHT_SIDE = LIGHT_SIDE / np.linalg.norm(LIGHT_SIDE)


@lru_cache(maxsize=8)
def _side_cached(R: int, lon_q: int, ry_q: int, clouds: int, key: str):
    return None


def side_img(params, R, lon, ry=1.0, clouds=True):
    p = dict(earth_params(params))
    if not clouds:
        p["cloud_gain"] = 0.0
    return earth_side(R, lon, LIGHT_SIDE, p, ry)


def grow_path(pts, g):
    """The first fraction g of a polyline (by length)."""
    if g >= 0.999:
        return list(pts)
    tot = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    goal, out, acc = tot * g, [pts[0]], 0.0
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        if acc + d >= goal:
            f = (goal - acc) / d if d else 0.0
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            return out
        out.append(b)
        acc += d
    return out


def path_arrow(pts, g, colour, width, alpha, name, head=26.0, glow=0.55):
    q = grow_path(pts, g)
    if len(q) < 2 or g < 0.02:
        return None
    n = sum(math.dist(a, b) for a, b in zip(q, q[1:]))
    return L(q, colour, width, alpha, glow=glow, head=head * ease(min(1.0, n / 70.0)), name=name)


def ellipse_arrow(C, rx, ry, a0, a1, colour, width, alpha, name, g=1.0, head=26.0):
    """An arrow along the near half of an ellipse round the polar axis (angles as arc_pts, y up on screen)."""
    pts = P.arc_pts(C, rx, a0, a1, n=24, ry=ry)
    return path_arrow(pts, g, colour, width, alpha, name, head=head)


def words_in(spec, key, role, xy, colour, t, t0, t1, lead=LEAD, dur=0.22):
    """One text primitive per word, each fading in as its word is reached between t0 and t1 (the string itself stays the plan's)."""
    s = spec["strings"][key]
    ws = s.split(" ")
    n = len(ws)
    out = []
    pre = ""
    for k, w in enumerate(ws):
        x = xy[0] + (P._advance(pre, role) if pre else 0.0)
        tk = t0 + (t1 - t0) * k / max(1, n)
        out.append(T(spec, key, role, (x, xy[1]), colour, fade(t, tk - lead, dur), shown=w))
        pre += w + " "
    return out


# ================================================================== shot 17: a slower spin, a rounder world (planet_side, oblate)
# The Earth from the equator at the true WGS 84 flattening (F-09; R-B1, V105): polar / equatorial = 0.99664718933, no exaggeration and no
# factor on screen. The arrows are what is 'schematic, not to scale'.
# Centrifugal arrows leave the equator both ways; a spin arrow turns round the axis; a timeline carries the estimate.
C17, R17 = (559.0, 590.0), 308.0       # package 5 item A (V99/V119): `schematic` moved to the right column, so the planet grows (was R 280)
X17 = 1027.0                        # V106: the centrifugal arrows are 60 px long (were 92); the right one ends at x 946, the timeline column starts 74 px clear of its head


def scene_17(spec, t):
    c = P.cues(spec)
    ry = float(spec["params"]["oblateness_schematic"])
    pr = [P.tag(spec)]
    a_s = fade(t, c["section"] + 0.1, 0.5)
    pr.append(T(spec, "schematic", "note", (X17, 470.0 + 180.0), INK2, a_s))      # package 5 item A: in the right column, not under the planet
    # the axis
    pr.append(L([(C17[0], C17[1] - R17 * ry - 50), (C17[0], C17[1] + R17 * ry + 2)], INK2, 2.2, 0.55 * a_s, dash=(10, 10), caps=False, name="axis"))
    g_c = hs((t - c["arrow_centrifugal"]) / 0.8)
    a_c = fade(t, c["arrow_centrifugal"] - 0.1, 0.3)
    for sgn in (1, -1):
        x0 = C17[0] + sgn * (R17 + 26)
        a = arrow_h(x0, x0 + sgn * 60, C17[1], SKY, 9, a_c, "centrifugal", head=32, glow=0.7, grow=g_c)
        if a:
            pr.append(a)
    g_sp = hs((t - c["arrow_spin"]) / 0.9)
    a = ellipse_arrow((C17[0], C17[1] - R17 * ry - 40), 120, 6, 205, 335, DATA, 7, fade(t, c["arrow_spin"] - 0.1, 0.3), "spin-arrow", g=g_sp, head=18.0)   # V121: 18 px higher so its glow clears the top limb
    if a:
        pr.append(a)
    # the timeline: from `600 million years ago` (left, the marker) to the present (right, unlabelled end)
    xa, xb, yt = X17, 1770.0, 470.0
    g_t = hs((t - c["timeline"]) / 0.8)
    a_t = fade(t, c["timeline"], 0.4)
    pr.append(L([(xa, yt), (xa + (xb - xa) * g_t, yt)], INK2, 4, 0.9 * a_t, caps=False, name="timeline"))
    pr.append(L([(xb, yt - 16), (xb, yt + 16)], INK2, 4, 0.9 * a_t * g_t, caps=False, name="tick-now"))
    a_m = fade(t, c["marker"] - LEAD, 0.35)
    pr.append(D((xa, yt), 12, INK, a_m, glow=0.8, name="marker"))      # V103: the dot in ink; amber only on the figure
    pr.append(T(spec, "ago", "label", (xa, yt - 44), INK, a_m))
    pr.append(T(spec, "estimate", "note", (xa, yt + 96), INK2, fade(t, c["tag"] - LEAD, 0.35)))
    a_d = fade(t, c["label"] - LEAD, 0.35)
    pr.append(T(spec, "day", "hero", (xa, yt + 350), AMBER, a_d, runs=[("about ", "key"), ("22", "hero"), ("-hour day", "unit")]
                if spec["strings"]["day"] == "about 22-hour day" else None))
    return pr, {"rot": 0.5 * t}


def picture_17(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    ry = float(spec["params"]["oblateness_schematic"])
    paste(pic, side_img(params, R17, math.radians(st["rot"] * 10.0), ry), C17[0], C17[1])
    return pic


SCENES[17] = scene_17
PICTURES[17] = picture_17


# ================================================================== shot 33: the textbook cell with no rotation (planet_side)
# A plain (cloudless), unturning planet seen from the equator. The one cell stands on its limb, a meridian seen edge on: up at the
# equator end, poleward aloft, down at the pole end, back along the surface. Beads run round it; rings mark the two ends.
C33, R33 = (560.0, 630.0), 270.0       # fix pass 1 (V99): larger planet, centred near x 560 (was R 240 at x 480)
RLO33, RHI33 = R33 + 14.0, R33 + 84.0
X33 = 960.0
RING33 = 30.0                            # V97: the end rings sit outside the loop, this far beyond it


def cell_paths(C, rlo, rhi, n=20):
    up = [(C[0] + rlo, C[1]), (C[0] + rhi, C[1])]
    aloft = P.arc_pts(C, rhi, 0, 90, n=n)
    down = [(C[0], C[1] - rhi), (C[0], C[1] - rlo)]
    back = P.arc_pts(C, rlo, 90, 0, n=n)
    return [up, aloft, down, back]


def loop33(C, rlo, rhi, n=20):
    """V97: the cell as one closed loop with rounded corners (Chaikin corner cutting of the four legs), starting at the equator end."""
    up, aloft, down, back = cell_paths(C, rlo, rhi, n)
    pts = up + aloft[1:] + down[1:] + back[1:]
    for _ in range(3):
        q = []
        for a, b in zip(pts, pts[1:]):
            q += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        pts = q + [q[0]]
    return pts


def loop_heads33(C, rlo, rhi):
    """V97: the loop's two heads, mid-aloft (toward the pole) and mid-surface (toward the equator): (polyline, loop fraction)."""
    def arc(r, a0, a1):
        return P.arc_pts(C, r, a0, a1, n=6)
    lu, la, ld, lb = rhi - rlo, rhi * math.pi / 2, rhi - rlo, rlo * math.pi / 2
    tot = lu + la + ld + lb
    return [(arc(rhi, 38.0, 50.0), (lu + la * 50 / 90) / tot), (arc(rlo, 52.0, 40.0), (lu + la + ld + lb * 50 / 90) / tot)]


def path_point(paths, s):
    """Point at loop position s in [0, 4) along the four segments in turn (each by fraction of its own length)."""
    k = int(s) % 4
    f = s - int(s)
    pts = paths[k]
    lens = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    goal, acc = f * sum(lens), 0.0
    for a, b, d in zip(pts, pts[1:], lens):
        if acc + d >= goal:
            u = (goal - acc) / d if d else 0.0
            return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        acc += d
    return pts[-1]


def scene_33(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec), P.eyebrow(spec, "title", fade(t, c["title"], 0.4))]
    a_tb = fade(t, c["textbook_label"] - LEAD, 0.4)
    k_am = hs((t - c["rotation_off"]) / 0.5)
    s = spec["strings"]["textbook"]
    i_nr = s.index("no rotation")
    pr.append(T(spec, "textbook", "note", (X33, 470.0), INK, a_tb, shown=s[:i_nr]))
    pr.append(T(spec, "textbook", "note", (X33 + P._advance(s[:i_nr], "note"), 470.0), P.mix_hex(INK, AMBER, k_am), a_tb, shown=s[i_nr:]))
    paths = cell_paths(C33, RLO33, RHI33)
    g = hs((t - c["loop"]) / 1.4)
    if g > 0.02:      # V97: one closed loop drawn round, no corner heads; two heads mid-aloft and mid-surface
        pr.append(L(grow_path(loop33(C33, RLO33, RHI33), g), SKY, 7, 0.95, glow=0.55, name="cell-arrow", caps=True))
        for hp, f in loop_heads33(C33, RLO33, RHI33):
            k = min(1.0, max(0.0, (g - f) / 0.08))
            if k > 0.02:
                pr.append(L(hp, SKY, 7, 0.95 * k, glow=0.55, head=26.0, name="cell-arrow"))
    if g > 0.999:
        a_b = hs((t - c["loop"] - 1.4) / 0.5)
        for kk in range(3):
            q = path_point(paths, ((t - c["loop"] - 1.4) * 0.45 + kk * 4.0 / 3.0) % 4.0)
            pr.append(D(q, 9, INK, a_b, glow=0.9, name="bead"))
    pr.append(T(spec, "end", "label", (X33, 760.0), INK, fade(t, c["end_label"] - 0.3, 0.3)))     # V98: full before its word ends
    pr.append(D((C33[0] + RHI33 + RING33, C33[1]), 24, INK, fade(t, c["equator_end"], 0.2), name="ring-equator", ring=3.2))
    pr.append(D((C33[0] - RING33 - 10.0, C33[1] - RHI33 + 30.0), 24, INK, fade(t, c["pole_end"], 0.2), name="ring-pole", ring=3.2))
    return pr, {}


def picture_33(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    paste(pic, side_img(params, R33, 0.4, 1.0, clouds=False), C33[0], C33[1])
    return pic


SCENES[33] = scene_33
PICTURES[33] = picture_33


# ================================================================== shot 35: today's wind belts, nine bands on a plain disc (planet_side)
# A plain lit disc with nine equal latitude bands, a turn arrow round its axis; the bands dim at `dim` but stay visible.
C35, R35 = (490.0, 607.0), 315.0       # package 5 item A (V99/V119): the planet grows (was R 215); `schematic` and the takeaway moved to the right column


@lru_cache(maxsize=64)
def banded_img(R: int, dim_q: int):
    """A plain lit sphere seen from the equator with nine equal-height latitude bands (alternating tone), contrast scaled by dim."""
    dim = dim_q / 20.0
    ss = 2
    n = int(2 * R + 8)
    N = n * ss
    cc = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x = (xx - cc) / (R * ss)
    y = -(yy - cc) / (R * ss)
    r2 = x * x + y * y
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    band = np.floor((np.clip(y, -0.9999, 0.9999) + 1.0) / 2.0 * 9.0).astype(np.int32)
    tone = np.where(band % 2 == 0, 0.80, 0.52)
    tone = 0.66 + (tone - 0.66) * dim
    s = LIGHT_SIDE
    ndl = x * s[0] + y * s[1] + z * s[2]
    soft = np.clip((ndl + 0.08) / 0.36, 0, 1)
    lit = np.clip(ndl, 0, 1) ** 0.8 * soft
    base = np.array([0.55, 0.66, 0.84], np.float32)
    col = base * (tone * (0.02 + lit * 1.1))[..., None]
    rgb = np.clip(col, 0, 1) ** (1 / 2.2)
    edge = np.clip((1.0 - np.sqrt(r2)) * R * ss + 0.5, 0, 1)
    rgba = np.concatenate([rgb, edge[..., None]], -1)
    pm = rgba.copy(); pm[..., :3] *= pm[..., 3:4]
    pm = pm.reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-6, pm[..., :3] / np.maximum(al, 1e-6), 0)
    return pm.astype(np.float32)


def scene_35(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec), P.eyebrow(spec, "heading", fade(t, c["heading"], 0.4))]
    # package 5 item A (V99/V119): `schematic` and the amber takeaway stand in the right column, so the disc can grow
    pr.append(T(spec, "schematic", "note", (X35, SCH_Y35), INK2, fade(t, c["disc"] - LEAD, 0.4)))
    pr.append(L([(C35[0], C35[1] - R35 - 34), (C35[0], C35[1] + R35 - 10)], INK2, 2.2, 0.5 * fade(t, c["turn"], 0.5), dash=(10, 10), caps=False, name="axis"))
    g = hs((t - c["turn"]) / 0.9)
    a = ellipse_arrow((C35[0], C35[1] - R35 - 28), 120, 28, 205, 335, DATA, 7, fade(t, c["turn"] - 0.1, 0.3), "turn-arrow", g=g)
    if a:
        pr.append(a)
    a_t = fade(t, c["turn"] - LEAD, 0.4)
    pr.append(T(spec, "turning", "label", (X35, TURN_Y35), INK, a_t))
    p0, p1 = (X35 - 20, TURN_Y35 - 12.0), (C35[0] + 128, C35[1] - R35 - 18)
    pr.append(L([p0, p1], "#0A0F18", 5.0, 0.55 * a_t, caps=False, name="leader-halo-turning"))
    pr.append(L([p0, p1], INK2, 2.5, 0.9 * a_t, name="leader-turning"))
    pr += lines_text2(spec, "line", "note", X35, LINE_Y35, 76.0, ("change the rotation", "and the pattern changes"), AMBER, fade(t, c["line"] - LEAD, 0.35))
    return pr, {"dim": 1.0 - 0.55 * hs((t - c["dim"]) / 0.9)}


def lines_text2(spec, key, role, x, y0, lead, lines, colour, alpha):
    """One string set on several lines (the same string, wrapped), each line its own primitive with shown=line."""
    return [T(spec, key, role, (x, y0 + lead * j), colour, alpha, shown=ln) for j, ln in enumerate(lines)]


SCH_Y35, TURN_Y35, LINE_Y35 = 520.0, 400.0, 740.0


X35 = 945.0


def banded_earth(params, R: int, dim: float, lon: float = 0.4) -> np.ndarray:
    """V100: the lit side Earth (land, sea, cloud) with nine translucent band tints over it: equal-height latitude bands, the even
    ones lifted and the odd ones darkened and cooled a little, their strength scaled by `dim` (amendment 2: dimmed, never gone)."""
    img = side_img(params, R, lon, 1.0).copy()
    n = img.shape[0]
    c = (n - 1) / 2.0
    y = -(np.arange(n, dtype=np.float32) - c) / R
    band = np.floor((np.clip(y, -0.9999, 0.9999) + 1.0) / 2.0 * 9.0).astype(np.int32)
    sgn = np.where(band % 2 == 0, 1.0, -1.0)[:, None, None]
    k = BAND_TINT35 * dim
    tint = np.where(sgn > 0, np.array([1.0, 1.0, 1.0], np.float32), np.array([0.78, 0.84, 1.0], np.float32))
    img[..., :3] = np.clip(img[..., :3] * (1 + k * sgn * 0.55) * (1 - k * (1 - tint)) + (sgn > 0) * k * 0.06, 0, 1)
    return img


BAND_TINT35 = 0.55


def picture_35(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    paste(pic, banded_earth(params, int(R35), round(st["dim"] * 20) / 20.0), C35[0], C35[1])
    return pic


SCENES[35] = scene_35
PICTURES[35] = picture_35


# ================================================================== shot 51: the energy in Earth's spin (planet_side, turning)
# A lit Earth turning east, the sentence built word by word beside it over rows. No bars; `10^29` is a raised exponent.
C51, R51 = (390.0, 560.0), 300.0       # fix pass 1 (V99, partly): larger (was R 200); the text column needs 1075 px, so x 390
X51 = 730.0


def scene_51(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    pr.extend(words_in(spec, "question", "label", (X51, 255.0), INK, t, c["question"], c["lead"] - 0.3))
    pr.extend(words_in(spec, "lead", "label", (X51, 350.0), INK, t, c["lead"], c["energy"] - 0.2))
    # the figure: 2.14 x 10^29 J, the exponent raised
    s = spec["strings"]["energy"]
    base, rest = s.split("^")
    expo, unit = rest.split(" ")
    a_e = fade(t, c["energy"] - LEAD, 0.4)
    y_e = 520.0
    x = X51
    pr.append(T(spec, "energy", "hero", (x, y_e), INK, a_e, shown=base))
    x += P._advance(base, "hero")
    pr.append(T(spec, "energy", "unit", (x + 4, y_e - 44), INK, a_e, shown=expo))
    x += 4 + P._advance(expo, "unit")
    pr.append(T(spec, "energy", "unit", (x + 14, y_e), INK, a_e, shown=unit))
    x += 14 + P._advance(unit, "unit")
    pr.append(T(spec, "equals", "hero", (x + 40, y_e), INK2, fade(t, c["equals"] - LEAD, 0.35)))
    # roughly 360 million years: the one amber figure
    a_y = fade(t, c["years"] - LEAD, 0.4)
    pr.append(T(spec, "years", "hero", (X51, 660.0), AMBER, a_y,
                runs=[("roughly ", "key"), ("360", "hero"), ("\u2009million years", "unit")] if spec["strings"]["years"] == "roughly 360 million years" else None))
    pr.extend(words_in(spec, "world", "note", (X51, 750.0), INK, t, c["world"], c["rate"] - 0.2))
    pr.append(T(spec, "rate", "note", (X51, 825.0), INK2, fade(t, c["rate"] - LEAD, 0.4)))
    return pr, {"rot": 14.0 * t}


def picture_51(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    paste(pic, side_img(params, R51, math.radians(st["rot"]), 1.0), C51[0], C51[1])
    return pic


SCENES[51] = scene_51
PICTURES[51] = picture_51


# ------------------------------------------------------------------ stage: a lit floor with shaded objects standing on it (06, 09)
# A side view: the floor (the ground) is a dark-brown slab with a lit top edge; light comes from the upper left, so every object has
# a lit top-left, a shaded lower-right and a soft contact shadow on the floor. Objects are drawn at 3x and reduced.
SS_ST = 3


def _hexf(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255.0


def shape_layer(w, h, shapes):
    """shapes: list of (kind, args, rgb, shade). kinds: 'rect' (x0,y0,x1,y1,r), 'ell' (x0,y0,x1,y1), 'poly' (pts). Straight-alpha RGBA."""
    img = np.zeros((h * SS_ST, w * SS_ST, 4), np.float32)
    for kind, a, rgb, shade in shapes:
        m = Image.new("L", (w * SS_ST, h * SS_ST), 0)
        d = ImageDraw.Draw(m)
        if kind == "rect":
            x0, y0, x1, y1, r = a
            d.rounded_rectangle([x0 * SS_ST, y0 * SS_ST, x1 * SS_ST, y1 * SS_ST], radius=r * SS_ST, fill=255)
            bx = (x0, y0, x1, y1)
        elif kind == "ell":
            x0, y0, x1, y1 = a
            d.ellipse([x0 * SS_ST, y0 * SS_ST, x1 * SS_ST, y1 * SS_ST], fill=255)
            bx = a
        else:
            d.polygon([(x * SS_ST, y * SS_ST) for x, y in a], fill=255)
            xs = [p[0] for p in a]; ys = [p[1] for p in a]
            bx = (min(xs), min(ys), max(xs), max(ys))
        mk = np.asarray(m, np.float32)[..., None] / 255.0
        yy, xx = np.mgrid[0:h * SS_ST, 0:w * SS_ST].astype(np.float32)
        u = np.clip((xx / SS_ST - bx[0]) / max(1e-6, bx[2] - bx[0]), 0, 1)
        v = np.clip((yy / SS_ST - bx[1]) / max(1e-6, bx[3] - bx[1]), 0, 1)
        if kind == "ell":
            nx, ny = (u - 0.5) * 2, (v - 0.5) * 2
            nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
            lam = np.clip(nx * -0.55 + ny * -0.6 + nz * 0.58, 0, 1)
            k = 0.30 + 0.85 * lam
        else:
            k = shade * (1.18 - 0.42 * v - 0.18 * u)
        col = _hexf(rgb) * k[..., None] if k.ndim == 2 else _hexf(rgb) * k
        col = np.clip(col, 0, 1)
        a_ = mk
        img[..., :3] = img[..., :3] * (1 - a_) + col * a_
        img[..., 3:4] = np.maximum(img[..., 3:4], a_)
    pm = img.copy(); pm[..., :3] *= pm[..., 3:4]
    pm = pm.reshape(h, SS_ST, w, SS_ST, 4).mean(axis=(1, 3))
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-6, pm[..., :3] / np.maximum(al, 1e-6), 0)
    return pm.astype(np.float32)


SHORE06 = 620.0             # V82: the sea of shot 06 lies right of this shore; the air and sea arrows start right of it
X06_ARROW = (660.0, 1640.0)


def stage_base(pic, y_floor, wash=0.0, wash_top=540.0):
    """A horizon section (look spec 2, G-horizon; fix pass 1, V82): a sky that deepens upward from a hazy horizon over the stars of
    the ground (the stars thin out toward the horizon and none show below it), the ground cut open below the floor line in soft
    strata down to the frame's foot, and for shot 06 a sea under a lit surface line: `wash` (0..1) brings the sea in."""
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    xx = np.arange(W, dtype=np.float32)[None, :, None]
    # sky: navy overhead to a grey-blue haze at the horizon; the stars fade out as the haze thickens
    k = np.clip(1.0 - (y_floor - yy) / max(y_floor, 1.0), 0, 1) ** 1.6 * (yy < y_floor)
    sky = _hexf("#0C1626")[None, None, :] * (1 - k) + _hexf("#27405C")[None, None, :] * k
    pic[:] = pic * (1 - 0.35 - 0.6 * k) + sky * (0.35 + 0.6 * k)
    haze = np.exp(-np.clip(y_floor - yy, 0, None) / 120.0) * (yy < y_floor) * 0.10
    pic[:] = pic + haze * _hexf("#6E8FB0")[None, None, :]
    if wash > 0.001:
        # the sea: a band of deep water between its surface and the sea floor, darker with depth, a lit surface line on top
        band = ((yy >= wash_top) & (yy < y_floor)).astype(np.float32)
        dep = np.clip((yy - wash_top) / max(y_floor - wash_top, 1.0), 0, 1)
        sea = _hexf("#1F4F73")[None, None, :] * (1 - dep) + _hexf("#0E2638")[None, None, :] * dep
        ripple = 0.03 * np.sin(xx / 37.0 + yy / 9.0) * (1 - dep)
        shore = np.clip((xx - SHORE06) / 30.0, 0, 1)      # the sea lies right of a shore; the bus drives in on the land left of it
        a = 0.9 * wash * band * shore
        pic[:] = pic * (1 - a) + (sea + ripple) * a
        surf = np.exp(-np.abs(yy - wash_top) / 2.2) * 0.30 * wash * shore
        pic[:] = pic + surf * _hexf("#7FA8C8")[None, None, :]
    # the ground in section: topsoil at the floor line, darker strata below, opaque to the foot of the frame
    below = (yy >= y_floor).astype(np.float32)
    v = np.clip((yy - y_floor) / max(H - y_floor, 1.0), 0, 1)
    col = _hexf("#4A4036")[None, None, :] * (1 - v) ** 1.5 + _hexf("#120E0B")[None, None, :] * (1 - (1 - v) ** 1.5)
    strata = 1.0 + 0.07 * np.sin((yy - y_floor) / 11.0 + 0.6 * np.sin(xx / 210.0)) * (v < 0.85)
    pic[:] = pic * (1 - below) + col * strata * below
    edge = np.exp(-np.abs(yy - y_floor) / 2.0) * 0.20
    pic[:] = pic + edge * _hexf("#9A8A74")[None, None, :]


def contact_shadow(pic, cx, y_floor, w, alpha=0.55):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((xx - cx) / (w * 0.55)) ** 2 + ((yy - (y_floor + 4)) / 9.0) ** 2)) * alpha
    pic[:] = pic * (1 - g[..., None])


def put(pic, layer, x0, y0, alpha=1.0):
    """Paste a layer with its top-left at (x0, y0)."""
    if alpha <= 0.001:
        return
    lay = layer.copy()
    lay[..., 3] *= alpha
    paste(pic, lay, x0 + lay.shape[1] / 2.0, y0 + lay.shape[0] / 2.0)


@lru_cache(maxsize=8)
def cube_layer(w, h, d):
    """A block seen from the front, lit from the upper left: front, top and right faces."""
    dx, dy = int(d * 0.55), int(d * 0.40)
    W_, H_ = w + dx + 2, h + dy + 2
    front = ("rect", (0, dy, w, dy + h, 3), "#8E9BAD", 1.0)
    top = ("poly", [(0, dy), (dx, 0), (w + dx, 0), (w, dy)], "#B8C4D3", 1.05)
    side = ("poly", [(w, dy), (w + dx, 0), (w + dx, h), (w, dy + h)], "#566275", 0.9)
    return shape_layer(W_, H_, [front, side, top])


@lru_cache(maxsize=8)
def car_layer():
    w, h = 250, 112
    sh = [("rect", (0, 40, 250, 92, 16), "#9AA8B8", 1.0),
          ("rect", (52, 0, 190, 52, 20), "#8B99AB", 1.0),
          ("rect", (66, 10, 120, 44, 8), "#2A4560", 1.0), ("rect", (126, 10, 178, 44, 8), "#2A4560", 1.0),
          ("ell", (34, 68, 94, 128), "#1C2229", 1.0), ("ell", (160, 68, 220, 128), "#1C2229", 1.0),
          ("ell", (50, 84, 78, 112), "#6F7B8D", 1.0), ("ell", (176, 84, 204, 112), "#6F7B8D", 1.0)]
    return shape_layer(w + 4, 132, sh)


@lru_cache(maxsize=8)
def boulder_layer():
    return shape_layer(170, 140, [("ell", (4, 4, 166, 136), "#8A7F72", 1.0), ("ell", (28, 20, 78, 56), "#A89C8D", 1.0)])


@lru_cache(maxsize=8)
def person_layer():
    # a plain figure: a head, a body and legs, no face
    return shape_layer(80, 200, [("ell", (22, 4, 58, 40), "#D6B79A", 1.0), ("rect", (14, 44, 66, 130, 18), "#4F7FA8", 1.0),
                                  ("rect", (18, 124, 38, 196, 6), "#3A4656", 1.0), ("rect", (42, 124, 62, 196, 6), "#2F3A49", 1.0)])


@lru_cache(maxsize=4)
def bus_layer(k=1.0):
    w, h = 420, 150
    sh = [("rect", (0, 10, 420, 128, 18), "#B9A25A", 1.0)]
    for j in range(5):
        sh.append(("rect", (24 + 76 * j, 26, 84 + 76 * j, 74, 6), "#294A66", 1.0))
    sh += [("rect", (0, 88, 420, 96, 2), "#8E7A3C", 1.0), ("ell", (50, 98, 114, 162), "#1C2229", 1.0), ("ell", (300, 98, 364, 162), "#1C2229", 1.0),
           ("ell", (68, 116, 96, 144), "#6F7B8D", 1.0), ("ell", (318, 116, 346, 144), "#6F7B8D", 1.0)]
    if k != 1.0:
        sh = [(kind, tuple(v * k for v in box), col, al) for kind, box, col, al in sh]          # every length incl. a corner radius scales
    return shape_layer(int(round(w * k)), int(round((h + 20) * k)), sh)


def sphere_dot(r, rgb):
    return shape_layer(int(2 * r + 4), int(2 * r + 4), [("ell", (2, 2, 2 * r + 2, 2 * r + 2), rgb, 1.0)])


# ================================================================== shot 06: Newton's first law (stage)
YF06 = 720.0
V06 = 235.0
BW06 = 120
TAU06 = 0.9                 # the force brings the block to rest over this long
BLOCK_OUT06 = (5.2, 0.5)    # fix pass 1 (V80): the block leaves (fade start, length) before the ground bar arrives (air cue - 0.4 s)
HOLD06 = 7.9                # fix pass 6 (V84, L06-1): air, sea and ground hold to here and are gone (0.35 s) before the bus comes in
BRAKE_LEAD06 = 0.20         # V84 (root's ruling): the bus brakes 0.20 s before `brakes`, on the start of the word `bus`, not earlier
BUS_TAU06 = 0.6             # the bus stops over this long, so the passenger's drift shows early
BUS_IN06 = HOLD06 + 0.35    # fix pass 6 (L06-1): the bus begins to appear when air and sea have finished fading
XB0_06 = 130.0              # the bus's left edge when it appears (inside title-safe)
KB06 = 1.45                 # fix pass 6 (V84): the bus is drawn 1.45 times larger, so the passenger's lurch reads at 390 px
D06 = 140.0                 # the passenger's forward displacement inside the bus (px at 1920: 28 px at 390)
TOFF06 = 0.6                # it slides forward over this long
PR06 = 26                   # the passenger dot's radius (10 px across at 390)
PX06, PY06 = 130.0, 50.0    # its starting place in the bus layer at scale 1 (window 2's centre)


def block_x06(spec, t):
    """Left edge of the block: constant speed from the left edge, then eased to rest by the force."""
    c = P.cues(spec)
    tf, tau = c["force"], TAU06
    x0 = -150.0
    if t <= tf:
        return x0 + V06 * t
    u = min(1.0, (t - tf) / tau)
    return x0 + V06 * tf + V06 * tau * (u - u * u / 2.0)


def brake06(spec) -> float:
    return P.cues(spec)["brake"] - BRAKE_LEAD06


def bus_state06(spec, t):
    """(left edge of the bus, the passenger's forward displacement in the bus). The bus runs at the block's speed from the moment it
    appears, still relative to its passenger, then brakes (on the brake cue less BRAKE_LEAD06) and the passenger slides forward by D06."""
    tbr = brake06(spec)
    tau = BUS_TAU06
    if t <= tbr:
        return XB0_06 + V06 * (t - BUS_IN06), 0.0
    u = min(1.0, (t - tbr) / tau)
    xb = XB0_06 + V06 * (tbr - BUS_IN06) + V06 * tau * (u - u * u / 2.0)
    w = min(1.0, (t - tbr) / TOFF06)
    return xb, D06 * (1.0 - (1.0 - w) ** 2)          # fastest at the first instant of the brake, easing to rest


def scene_06(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec), P.eyebrow(spec, "title", 1.0 if c["title"] <= 1e-6 else fade(t, c["title"] + 0.1, 0.4))]   # fix pass 4: whatever stands at t = 0 is the base picture
    bx = block_x06(spec, t)
    a_blk = 1.0 - fade(t, *BLOCK_OUT06)          # V86: opaque from off frame; V80: gone before the ground bar arrives
    # the block's arrow and its label `east` (constant speed, so the arrow keeps its length until the force)
    a_e = fade(t, c["block"] - LEAD, 0.35)
    if bx + BW06 > 0:
        a_f = 1.0 - hs((t - c["force"]) / 0.5)
        g = hs((t - c["block"]) / 0.5)
        ar = arrow_h(bx + 10, bx + 10 + 190, 540.0, SKY, 9, a_blk * a_e * a_f, "block-arrow", head=30, glow=0.7, grow=g)
        if ar:
            pr.append(ar)
        pr.append(T(spec, "east", "note", (bx + 10, 500.0), INK, a_blk * a_e * a_f))
    # the small force on the block: west, at the block's front face (the one arrow that points west)
    g_f = hs((t - c["force"]) / 0.5)
    a_fo = a_blk * (1.0 - fade(t, c["force"] + TAU06 - 0.4, 0.4))     # V83: fades as the block's speed reaches 0
    fx = bx + BW06 + 70.0
    # V85: the force is drawn in ink, not amber (amber is the takeaway)
    ar = arrow_h(fx + 110, fx, 640.0, INK, 9, a_fo, "force-arrow", head=28, glow=0.6, grow=g_f) if g_f > 0.02 and a_fo > 0.003 else None
    if ar:
        pr.append(ar)
    # the stopped ground bar with the air and the sea carrying on east
    a_g = fade(t, c["air"] - 0.4, 0.4) * (1.0 - fade(t, HOLD06, 0.35))
    pr.append(L([(250, YF06 + 40), (1650, YF06 + 40)], STOPPED, 14, 0.95 * a_g, caps=True, name="ground-bar"))
    for key, y, ck in (("air", 440.0, "air"), ("sea", 650.0, "sea")):          # fix pass 4 (VC1): the sea arrow and label 30 px lower, clear of the sea surface line
        g = hs((t - c[ck]) / 0.8)
        a_k = fade(t, c[ck] - LEAD, 0.35) * (1.0 - fade(t, HOLD06, 0.35))
        ar = arrow_h(X06_ARROW[0], X06_ARROW[1], y, SKY, 9, a_k, key + "-arrow", head=30, glow=0.7, grow=g)
        if ar:
            pr.append(ar)
        pr.append(T(spec, key, "label", (X06_ARROW[0], y - 40), INK, a_k))
    # the bus and its passenger
    xb, off = bus_state06(spec, t)
    a_bus = fade(t, BUS_IN06, 0.35)
    a_b = fade(t, c["bus"] - LEAD, 0.35) * (1.0 - hs((t - brake06(spec)) / 0.5))
    ar = arrow_h(xb + 120, xb + 120 + 190, 440.0, SKY, 9, a_b, "bus-arrow", head=30, glow=0.7) if a_b > 0.003 else None
    if ar:
        pr.append(ar)
        pr.append(T(spec, "east", "note", (xb + 120, 400.0), INK, a_b))
    # fix pass 6 (V84, changed method): a ghost ring where the passenger sat (it moves with the bus and stays where the bus stops) and a
    # trail with its arrowhead from the ghost to the passenger; both hold to the last frame
    gx, gy = xb + PX06 * KB06, YF06 - 150.0 * KB06 + 6.0 + PY06 * KB06
    if off > 0.5 and a_bus > 0.01:
        k_g = hs(off / 12.0) * a_bus
        pr.append(L(P.arc_pts((gx, gy), PR06 + 12.0, 0, 360, n=36), INK2, 3.2, 0.9 * k_g, dash=(7, 8), caps=False, name="passenger-ghost"))
        if off > 40.0:
            pr.append(L([(gx + PR06 + 14.0, gy), (gx + off - PR06 - 8.0, gy)], INK, 4.0, 0.9 * k_g, caps=False, name="passenger-trail", head=18.0))
    return pr, {"bx": bx, "a_blk": a_blk, "wash": fade(t, c["sea"] - 0.2, 0.6) * (1.0 - fade(t, HOLD06, 0.35)),
                "xb": xb, "off": off, "a_bus": a_bus}


def picture_06(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    stage_base(pic, YF06, st["wash"], 540.0)
    if st["a_blk"] > 0.01:
        contact_shadow(pic, st["bx"] + 80, YF06, 150, 0.55 * st["a_blk"])
        put(pic, cube_layer(BW06, 120, 70), st["bx"], YF06 - 120 - 28, st["a_blk"])
    if st["a_bus"] > 0.01:
        contact_shadow(pic, st["xb"] + 210 * KB06, YF06, 420 * KB06, 0.55 * st["a_bus"])
        put(pic, bus_layer(KB06), st["xb"], YF06 - 150 * KB06 + 6, st["a_bus"])
        put(pic, sphere_dot(PR06, "#E8D6B8"), st["xb"] + PX06 * KB06 - PR06 - 2 + st["off"], YF06 - 150 * KB06 + 6 + PY06 * KB06 - PR06 - 2, st["a_bus"])
    return pic


SCENES[6] = scene_06
PICTURES[6] = picture_06


# ================================================================== shot 09: the same starting speed (stage)
YF09 = 700.0
XS09 = (210.0, 610.0, 1010.0)           # glyph left edges (car, boulder, person) at the start
SLIDE09 = 380.0                          # how far they slide east


def scene_09(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    a_g = fade(t, c["ground_bar"], 0.5)
    # fix pass 1 (V81): the stopped ground is a headless, dim bar; `east` is a direction marker of its own, apart from the ground
    pr.append(L([(260, YF09 + 44), (1490, YF09 + 44)], STOPPED, 14, 0.6 * a_g, caps=True, name="ground-bar"))
    a_e = fade(t, c["ground_bar"] - LEAD, 0.4)
    ar = arrow_h(EAST09[0], EAST09[1], EAST09[2], DATA, 6, 0.9 * a_e, "east-arrow", head=22, glow=0.3)
    if ar:
        pr.append(ar)
    pr.append(T(spec, "east", "note", (EAST09[1] + 26, EAST09[2] + 15), INK, a_e))
    t0 = cue_t(spec, "slide_all")
    s = slide09(spec, t)
    ins = [cue_t(spec, "glyph_in", k) for k in range(3)]
    a_k = [fade(t, ins[k], 0.45) for k in range(3)]
    for k in range(3):
        x = XS09[k] + SLIDE09 * s
        top = YF09 - (130, 130, 200)[k] - 40
        L_ = float(spec["params"]["arrow_len"]) * 170.0
        ar = arrow_h(x + 20, x + 20 + L_, YF09 - 240.0, SKY, 9, a_k[k] * fade(t, ins[k] + 0.2, 0.4), f"arrow-{k}", head=28, glow=0.7)
        if ar:
            pr.append(ar)
    pr.append(T(spec, "same_speed", "label", (960.0, 330.0), INK, fade(t, c["label"] - LEAD, 0.4), align="centre"))
    return pr, {"s": s, "a": a_k}


EAST09 = (1500.0, 1640.0, 190.0)        # V81: the `east` marker's arrow (x0, x1, y), upper right, far from the ground


def slide09(spec, t) -> float:
    """V88: a constant-speed slide from `start` to the last frame (they start out moving at that speed; no ease in or out)."""
    t0 = cue_t(spec, "slide_all")
    t1 = (int(spec["frames"]) - 1) / FPS
    return float(min(1.0, max(0.0, (t - t0) / (t1 - t0))))


def cue_dur09(spec):
    return float(next(c for c in spec["cues"] if c["action"] == "slide_all")["dur"])


def picture_09(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    stage_base(pic, YF09)
    sl = SLIDE09 * st["s"]
    car, bo, pe = car_layer(), boulder_layer(), person_layer()
    items = [(car, XS09[0] + sl, YF09 - car.shape[0] + 20, 250, st["a"][0]),
             (bo, XS09[1] + sl, YF09 - bo.shape[0] + 8, 170, st["a"][1]),
             (pe, XS09[2] + sl, YF09 - pe.shape[0] + 4, 80, st["a"][2])]
    for lay, x, y, w, a in items:
        if a > 0.01:
            contact_shadow(pic, x + w / 2, YF09, w * 1.1, 0.5 * a)
            put(pic, lay, x, y, a)
    return pic


SCENES[9] = scene_09
PICTURES[9] = picture_09


# ------------------------------------------------------------------ cutaway builder (20, 39): the cut-away planet of shot 14
def _cw():
    import cutaway as CW
    return CW


def cut_flow(rates, stop_at, t, stop_dur=0.8, keys=None):
    """Angle (radians) each layer has turned east by t: rate (deg/s) until its stop time, then eased to rest."""
    n = max(1, int(t * 96))
    ts = np.linspace(0.0, t, n + 1)
    out = {}
    for k, r in rates.items():
        st = stop_at.get(k)
        f = np.ones_like(ts) if st is None else 1.0 - np.array([ease((x - st) / stop_dur) for x in ts])
        out[k] = math.radians(float(np.trapezoid(r * f, ts)) if t > 0 else 0.0)
    out["ground"] = 0.0
    return out


def picture_cut(spec, st, i, n, params, C, RS):
    CW = _cw()
    pic = G.view("G-space", params, i, n)
    cp = dict(params["cutaway"])
    img, (x0, y0) = CW.render(C, RS, cp, st["flow"], glow_band=0.0)
    hh, ww = img.shape[:2]
    ya, xa = max(0, y0), max(0, x0)
    yb, xb = min(H, y0 + hh), min(W, x0 + ww)
    sub = img[ya - y0:yb - y0, xa - x0:xb - x0]
    a = sub[..., 3:4]
    pic[ya:yb, xa:xb] = pic[ya:yb, xa:xb] * (1 - a) + sub[..., :3] * a
    return pic


def cut_arrow(C, RS, key, a0, a1, colour, width, alpha, name, glow=0.5):
    CW = _cw()
    n = max(3, int(abs(a1 - a0) / 2))
    pts = [CW.floor_to_screen(C, RS, CW.LAYER_MID[key], a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    return L(pts, colour, width, alpha, glow=glow, head=(26 + 0.5 * width) * ease(min(1.0, math.dist(pts[0], pts[-1]) / 73.0)), name=name)


# ================================================================== shot 20: the layers' spin, none left (cutaway)
# The case card stands on the left over the lit cut-away (core, sea, air named with leaders as in shot 14, each layer turning east);
# at `final_label` every layer comes to rest (the flow eases to nothing, the arrows fade) and `spin: none` stands; at `settle` the
# card dissolves in place while the corner tag (the same string) fades in.
C20 = (1400.0, 480.0)       # fix pass 4 (V89): 140 px further right, so the card's last letters clear the globe and its glow
R20 = 420.0
RATE20 = {"air": 9.0, "sea": 7.0, "core": 8.0}
LX20 = 640.0
EDGE20 = -45.0


def scene_20(spec, t):
    CW = _cw()
    c = P.cues(spec)
    RS = CW.solid_radius(R20)
    set_t, set_d = cue_t(spec, "settle"), float(spec["params"]["settle_s"])
    k_set = hs((t - set_t) / set_d)
    a_card = fade(t, c["card"], 0.5) * (1.0 - k_set)
    pr = [T(spec, "case_tag", "tag", (P.TAG_XY[0] + P.TAG_PAD[0], P.TAG_XY[1] + P.TAG_PAD[1] + P.CAP["tag"]), P.K.INK, k_set, hud=True)]
    card = spec["strings"]["card"]
    l1, l2 = card.split(": ")[0] + ":", card.split(": ")[1]
    pr.append(T(spec, "card", "hero", (150.0, 312.0), INK, a_card, shown=l1))
    pr.append(T(spec, "card", "hero", (150.0, 312.0 + 140.0), INK, a_card, shown=l2))
    # the outline pulse: a ring round the globe (a highlight, not a change)
    tp = c["pulse"]
    pa = math.sin(math.pi * min(1.0, max(0.0, (t - tp) / 0.9))) if tp <= t <= tp + 0.9 else 0.0
    if pa > 0.01:
        pr.append(L(P.arc_pts(C20, R20 - 30, -50, 80, n=50), INK, 3.5, 0.55 * pa, caps=False, name="pulse"))   # clear of the scale label
    t_stop = c["final_label"]
    a_stop = 1.0 - hs((t - t_stop) / 0.6)
    rows = [("core", "core", 600.0, 0), ("sea", "sea", 720.0, 1), ("air", "air", 795.0, 2)]
    for key, str_key, base, k in rows:
        cue = cue_t(spec, "layer", k)
        a = fade(t, cue - LEAD, 0.35)
        grow = hs((t - cue) / 0.6)
        a0, a1 = -38.0, -38.0 + 76.0 * grow
        if a > 0 and a1 - a0 > 1:
            wd = 6.0 + 3.0 * (a1 - a0) / 76.0
            pr.append(cut_arrow(C20, RS, key, a0, a1, SKY, wd, a * a_stop, "arrow-" + key, glow=0.22 if key == "core" else 0.5))   # V94
        end = CW.floor_to_screen(C20, RS, CW.LAYER_MID[key], EDGE20)
        pr.append(T(spec, str_key, "note", (LX20, base), INK, a, align="right"))
        pr.append(L([(LX20 + 14, base - P.CAP["note"] / 2), end], "#0A0F18", 5.0, 0.55 * a, name="leader-halo-" + key, caps=False))
        pr.append(L([(LX20 + 14, base - P.CAP["note"] / 2), end], INK2, 2.5, 0.9 * a, name="leader-" + key))
    pr.append(T(spec, "none", "label", (LX20, 885.0), AMBER, fade(t, t_stop - LEAD, 0.4), align="right"))
    # V90: the shells' thicknesses stand for no figure (amendment 1 rule 2), next to the globe for the whole shot
    pr.append(T(spec, "schematic", "credit", SCHEM20, INK2, 1.0, align="right"))
    stop = {k: t_stop for k in RATE20}
    return pr, {"flow": cut_flow(RATE20, stop, t, 0.9)}


SCHEM20 = (1770.0, 884.0)


def picture_20(spec, st, i, n, params, prev=None):
    return picture_cut(spec, st, i, n, params, C20, _cw().solid_radius(R20))


SCENES[20] = scene_20
PICTURES[20] = picture_20


# ================================================================== shot 39: the core's motion, the limiting case (cutaway + a timescale)
# The same cut-away, smaller, at the right. The core turns east like the other layers until `words` (no motion in the core), when
# its flow eases to nothing. Below, the timescale bar from `0` (the end marker) to `30,000 years` (the word `end`) only fills.
C39 = (1430.0, 440.0)
R39 = 290.0
BX0_39, BX1_39, BY_39 = 170.0, 1000.0, 790.0


def scene_39(spec, t):
    CW = _cw()
    c = P.cues(spec)
    RS = CW.solid_radius(R39)
    pr = [P.tag(spec)]
    s = spec["strings"]["limiting"]
    k = s.index(": ")
    ey = P.eyebrow(spec, "limiting", 1.0)
    # the label is one title role, set on two lines (wrapped, same string)
    y0 = ey["xy"][1]
    for j, ln in enumerate((s[:k + 1].upper(), s[k + 2:].upper())):
        pr.append(T(spec, "limiting", "eyebrow", (ey["xy"][0], y0 + 62.0 * j), INK2, 1.0, shown=ln, hud=True))
    # the timescale: on from the first frame, the `0` end marker with it; only fills
    pr.append(L([(BX0_39, BY_39), (BX1_39, BY_39)], STOPPED, 4, 0.9, caps=False, name="timescale"))
    pr.append(L([(BX0_39, BY_39 - 14), (BX0_39, BY_39 + 14)], INK2, 4, 0.9, caps=False, name="tick-0"))
    pr.append(T(spec, "zero", "label", (BX0_39, BY_39 + 80), INK, 1.0))
    t0 = c["fill"]
    g = hs((t - t0) / (c["marker"] - 0.25 - t0))
    if g > 0.001:
        pr.append(block(BX0_39, BX0_39 + (BX1_39 - BX0_39) * g, BY_39, DATA, 0.97, 20, "fill-bar", glow=0.25))   # V96: less bloom
    a_m = fade(t, c["marker"] - LEAD, 0.35)
    pr.append(L([(BX1_39, BY_39 - 14), (BX1_39, BY_39 + 14)], INK2, 4, 0.9 * a_m, caps=False, name="tick-end"))
    pr.append(T(spec, "end", "label", (BX1_39, BY_39 + 80), AMBER, a_m, align="right"))
    pr.append(T(spec, "source", "credit", (P.SAFE[2] - 40, P.SAFE[3] - 22), INK2, fade(t, c["source"] - LEAD, 0.4), align="right"))
    # `no motion in the core`: a label left of the globe with a leader to the core
    a_w = fade(t, c["words"] - LEAD, 0.4)
    end = CW.floor_to_screen(C39, RS, CW.LAYER_MID["core"], EDGE20)
    pr.append(T(spec, "words", "note", (1010.0, 600.0), INK, a_w, align="right"))
    pr.append(L([(1024.0, 600.0 - P.CAP["note"] / 2), end], "#0A0F18", 5.0, 0.55 * a_w, name="leader-halo-words", caps=False))
    pr.append(L([(1024.0, 600.0 - P.CAP["note"] / 2), end], INK2, 2.5, 0.9 * a_w, name="leader-words"))
    # V90: next to the cut-away for the whole shot
    pr.append(T(spec, "schematic", "credit", (C39[0], C39[1] + R39 + 60.0), INK2, fade(t, 0.0, 0.4), align="centre"))
    return pr, {"flow": cut_flow(RATE39, {"core": c["words"]}, t, 0.8)}


RATE39 = {"air": 0.0, "sea": 0.0, "core": 8.0}    # fix pass 1 (V91): Case 3, so air and sea are still; only the core moves, and stops


def picture_39(spec, st, i, n, params, prev=None):
    return picture_cut(spec, st, i, n, params, C39, _cw().solid_radius(R39))


SCENES[39] = scene_39
PICTURES[39] = picture_39


# roll-out 2 (18 December 2026): shots 22 28 38 44 47 48 55 63 and cards 41 52 58 65 register themselves here
import rollout2  # noqa: E402,F401
