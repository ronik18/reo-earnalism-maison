"""A cut-away of the planet for shot 14 (look proof v2; look spec 11.3), ray-cast in numpy, orthographic, no Blender.

Look proof v3 (review V13 to V18). The sphere is seen from well above the equator (elevation ELEV degrees), north up,
so its near face moves left to right as it turns west to east (right is east) and the floor of the cut is nearly a
circle. The octant facing the viewer above the equator is removed. Its apex is the centre of the planet, which projects
to C; the floor (the equatorial plane) and the wall behind it show the shells as bands concentric about that centre:
core, ground (rock), sea and the air shell. The disc (radius R_DISC) is the air shell's outer edge: the solid sphere is
R_DISC / AIR, and every cut end lies inside the disc. `shell_centres` is the one place the centre of every shell is
defined (a test compares it with the disc centre). Thicknesses are schematic ('schematic, not to scale').

Motion lives in the material: on the floor the air, the sea and the core flow east (counter-clockwise seen from above) as
streak textures advected at their own rate; the ground's rock texture is still until the spec's 'hand' cue and then turns
slowly; on the outer surface the clouds move east over still land and the sea glints drift east. Inputs are the Earth
lane's own maps (colour, clouds, water mask); paths and sha256 in finish-params.json ("cutaway").
"""
from __future__ import annotations
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import insets as I
import tokens as K

ELEV = 50.0                 # v4 (V18): lower viewpoint, so the cut walls show depth (v3: 78)
SS = 2
LIGHT = np.array([-0.45, 0.62, 0.64], np.float32)
LIGHT /= np.linalg.norm(LIGHT)
# shell radii as a share of the solid sphere's radius (schematic)
CORE, ROCK, SEA, AIR = 0.33, 0.80, 1.0, 1.12
LAYER_MID = {"core": 0.165, "ground": 0.565, "sea": 0.90, "air": 1.06}


def solid_radius(r_disc: float) -> float:
    """The disc includes the air shell, so the solid sphere is r_disc / AIR."""
    return r_disc / AIR


def shell_centres(C) -> dict:
    """Screen centre of every shell and of the disc: all the planet's centre (the wedge's apex)."""
    return {k: (float(C[0]), float(C[1])) for k in ("core", "ground", "sea", "air", "disc", "apex")}


def _hex(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def floor_to_screen(C, R, rho, alpha_deg):
    """Screen px of the floor (equatorial plane) point at radius rho (share of R) and angle alpha (0 facing the viewer,
    positive toward east = right)."""
    se = math.sin(math.radians(ELEV))
    a = math.radians(alpha_deg)
    return (C[0] + R * rho * math.sin(a), C[1] + R * rho * math.cos(a) * se)


def _wrap_blur(a: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian blur along the last axis with wrap-around (the angle axis is periodic: no seam where it closes, V21)."""
    n = a.shape[-1]
    k = np.fft.fftfreq(n)
    g = np.exp(-2.0 * (np.pi * k * sigma) ** 2)
    return np.fft.ifft(np.fft.fft(a, axis=-1) * g, axis=-1).real.astype(np.float32)


@lru_cache(maxsize=2)
def _streaks(seed: int, n_r=192, n_a=1440):
    """Streak texture in (radius, angle): long along the angle, so it reads as flow when advected. Periodic in the angle
    (V21: the v3 texture jumped where the angle closes, a seam down the centre line on the first frames)."""
    rng = np.random.default_rng(seed)
    a = rng.random((n_r, n_a), dtype=np.float32)
    a = (a > 0.82).astype(np.float32) * rng.random((n_r, n_a), dtype=np.float32)
    s = _wrap_blur(a, 6.0)
    # a light blur across the radius (reflect), none along the angle beyond the periodic one
    pad = np.pad(s, ((1, 1), (0, 0)), mode="edge")
    s = 0.25 * pad[:-2] + 0.5 * pad[1:-1] + 0.25 * pad[2:]
    s = s / (s.max() + 1e-6)
    return s


@lru_cache(maxsize=2)
def _rock_polar(seed: int, n_r=192, n_a=1440):
    """Rock grain in (radius, angle), periodic in the angle: it turns with the ground once the ground moves (V22). Zero mean."""
    rng = np.random.default_rng(seed)
    a = rng.random((n_r, n_a), dtype=np.float32)
    f = _wrap_blur(a, 2.0)
    c = _wrap_blur(a, 9.0)
    f = (f - f.mean()) / (f.std() + 1e-6)
    c = (c - c.mean()) / (c.std() + 1e-6)
    return np.clip(0.6 * f + 0.8 * c, -3, 3) / 3.0


@lru_cache(maxsize=2)
def _rock_noise(seed: int, n=1024):
    rng = np.random.default_rng(seed)
    a = rng.random((n, n), dtype=np.float32)
    im = Image.fromarray((a * 255).astype(np.uint8), "L")
    f = np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255.0
    c = np.asarray(im.filter(ImageFilter.GaussianBlur(6.0)), np.float32) / 255.0
    f = (f - f.mean()) / (f.std() + 1e-6); c = (c - c.mean()) / (c.std() + 1e-6)
    return np.clip(0.6 * f + 0.8 * c, -3, 3) / 3.0


@lru_cache(maxsize=1)
def geometry(C: tuple, R: float):
    """Static per-pixel geometry at SS x supersampling over the box around the sphere and its air shell."""
    half = R * AIR * 1.06
    x0, y0 = int(math.floor(C[0] - half)), int(math.floor(C[1] - half))
    n = int(math.ceil(2 * half)) + 1
    N = n * SS
    jj, ii = np.mgrid[0:N, 0:N].astype(np.float32)
    px = x0 + (ii + 0.5) / SS
    py = y0 + (jj + 0.5) / SS
    sx = (px - C[0]) / R
    sy = -(py - C[1]) / R
    e = math.radians(ELEV)
    se, ce = math.sin(e), math.cos(e)
    # ray origin and direction (orthographic, toward -v)
    P0 = np.stack([sx, sy * ce + 5 * se, -sy * se + 5 * ce], -1)
    d = np.array([0.0, -se, -ce], np.float32)
    b = P0 @ d
    cc = (P0 * P0).sum(-1) - 1.0
    disc = b * b - cc
    hit = disc > 0
    sq = np.sqrt(np.clip(disc, 0, None))
    t_in, t_out = -b - sq, -b + sq
    Pin = P0 + t_in[..., None] * d
    inW = hit & (Pin[..., 1] > 0) & (Pin[..., 2] > np.abs(Pin[..., 0]))
    ty = -P0[..., 1] / d[1]
    t1 = -(P0[..., 2] - P0[..., 0]) / (d[2] - d[0])
    t2 = -(P0[..., 2] + P0[..., 0]) / (d[2] + d[0])
    T3 = np.stack([ty, t1, t2], -1)
    face = np.argmin(T3, -1)
    t_ex = np.min(T3, -1)
    cut = inW & (t_ex < t_out)
    surf = hit & ~inW
    Q = P0 + np.where(cut, t_ex, t_in)[..., None] * d
    rho = np.sqrt((Q * Q).sum(-1))
    # floor plane for the air band in the cut (and in front of anything solid)
    Qf = P0 + ty[..., None] * d
    rf = np.sqrt((Qf * Qf).sum(-1))
    t_hit = np.where(cut, t_ex, np.where(surf, t_in, np.inf))
    airfloor = (rf >= SEA) & (rf < AIR) & (Qf[..., 2] > np.abs(Qf[..., 0])) & (ty < t_hit)
    # chord through the air shell outside the solid (halo)
    dmin = np.sqrt(np.clip((P0 * P0).sum(-1) - b * b, 0, None))
    chord = np.where(dmin < AIR, 2 * np.sqrt(np.clip(AIR ** 2 - dmin ** 2, 0, None)), 0.0)
    chord = np.where(hit, 0.0, chord)
    # normals and light
    nrm = np.where(cut[..., None], np.select([face[..., None] == 0, face[..., None] == 1],
                                             [np.array([0, 1, 0], np.float32),
                                              np.array([-1, 0, 1], np.float32) / math.sqrt(2)],
                                             np.array([1, 0, 1], np.float32) / math.sqrt(2)), Pin)
    ndl = np.clip(nrm @ LIGHT, 0, 1)
    lat = np.arcsin(np.clip(Pin[..., 1], -1, 1))
    lon = np.arctan2(Pin[..., 0], Pin[..., 2])
    alpha = np.arctan2(Q[..., 0], Q[..., 2])
    alpha_f = np.arctan2(Qf[..., 0], Qf[..., 2])
    # face coordinates for the static rock texture
    fu = np.where(face == 0, Q[..., 0], np.where(face == 1, (Q[..., 0] + Q[..., 2]) / math.sqrt(2), (Q[..., 2] - Q[..., 0]) / math.sqrt(2)))
    fv = np.where(face == 0, Q[..., 2], Q[..., 1])
    return dict(Qc=Q, x0=x0, y0=y0, n=n, hit=hit, cut=cut, surf=surf, face=face, rho=rho, ndl=ndl, lat=lat, lon=lon,
                alpha=alpha, alpha_f=alpha_f, rf=rf, airfloor=airfloor, chord=chord, fu=fu, fv=fv, Pin=Pin)


def render(C, R, p: dict, t_flow: dict, glow_band=None) -> tuple:
    """RGBA (straight alpha) float image of the cut-away and its (x0, y0) in frame px.
    t_flow: angle (radians) each material has turned east so far: {"air", "sea", "core", "ground"}."""
    g = geometry(tuple(C), float(R))
    N = g["n"] * SS
    rgb = np.zeros((N, N, 3), np.float32)
    a = np.zeros((N, N), np.float32)
    m, cl = I._maps(p["map"], p["clouds"])
    wm = _water(p["water_mask"])
    # ---- outer surface: land and sea turn with the ground; clouds with the air; sea glints with the sea
    s = g["surf"]
    lat, lon = g["lat"][s], g["lon"][s]
    v = (math.pi / 2 - lat) / math.pi
    ug = ((lon - t_flow["ground"] + p["lon0"] + math.pi) / (2 * math.pi)) % 1.0
    ua = ((lon - t_flow["air"] + p["lon0"] + math.pi) / (2 * math.pi)) % 1.0
    us = ((lon - t_flow["sea"] + p["lon0"] + math.pi) / (2 * math.pi)) % 1.0
    col = I._bilinear(m, ug, v)
    pw = _pole_weight(lat)[..., None]                   # V16: no texture pinch where the meridians meet
    col = col * (1 - pw) + _polar_mean(m) * pw
    water = I._bilinear(wm, ug, v)[..., None] * (1 - pw)
    st = _streaks(11)
    gl = _sample_streak(st, (lat / math.pi + 0.5), us)[..., None]
    col = col + water * gl * np.array([0.10, 0.16, 0.22], np.float32)
    cc = I._bilinear(cl, ua, v)[..., None] * float(p["cloud_gain"]) * (1 - 0.6 * pw)
    col = col * (1 - cc) + 0.85 * cc
    ndl = g["ndl"][s][..., None]
    lit = col * (float(p["ambient"]) + ndl ** 0.9) * float(p["exposure"])
    z = np.clip(g["Pin"][s][:, 2] * math.cos(math.radians(ELEV)) + g["Pin"][s][:, 1] * math.sin(math.radians(ELEV)), 0, 1)
    rim = ((1 - z) ** 3)[..., None] * _hex("#5E9BE8") ** 2.2 * 0.7
    pin = g["Pin"][s]
    gap = pin[:, 2] - np.abs(pin[:, 0])                  # distance of a surface point from the cut's rim (V18: the lip)
    lip = (np.exp(-(gap / 0.018) ** 2) * (pin[:, 1] > 0))[..., None]
    lit = lit * (1 - 0.35 * np.exp(-((gap + 0.02) / 0.07) ** 2)[..., None] * (pin[:, 1] > 0)[..., None])
    rgb[s] = np.clip(lit + rim + lip * 0.35 * _hex("#FFF2DC"), 0, 1) ** (1 / 2.2)
    a[s] = 1.0
    # ---- cut faces
    c = g["cut"]
    rho, al, face = g["rho"][c], g["alpha"][c], g["face"][c]
    nd = g["ndl"][c][..., None]
    rn = _rock_noise(5)
    ni = ((g["fu"][c] * 0.5 + 0.5) * 1023).astype(np.int32).clip(0, 1023)
    nj = ((g["fv"][c] * 0.5 + 0.5) * 1023).astype(np.int32).clip(0, 1023)
    tex = rn[nj, ni][..., None]
    out = np.zeros((rho.shape[0], 3), np.float32)
    floor = (face == 0)[..., None]
    # core: hot, self-lit, flowing on the floor
    kc = np.clip(rho / CORE, 0, 1)[..., None]
    core_col = _hex("#FFE6A8") * (1 - kc) ** 1.5 + _hex("#F08A2C") * (1 - (1 - kc) ** 1.5)
    core_col = core_col * (0.82 + 0.18 * (1 - kc))
    fc = _sample_streak(st, rho / AIR, (al - t_flow["core"]) / (2 * math.pi) % 1.0)[..., None]
    core_c = core_col * (0.78 + 0.12 * tex) + np.where(floor, fc * 0.85, 0) * _hex("#FFF2CC")
    # rock (the ground): lit, textured strata, flowing only after the hand-off (its own slow turn)
    strata = np.where(face == 0, 0.06, 0.13)[..., None] * np.sin(rho * 60.0)[..., None]   # v5 (V18): clearer strata on the walls
    rock_col = _hex("#7A6551") * (1 - (rho[..., None] - CORE) / (ROCK - CORE) * 0.35)
    fr = _sample_streak(_streaks(29), rho / AIR, (al - t_flow["ground"]) / (2 * math.pi) % 1.0)[..., None]
    # V22: on the floor the rock's grain is drawn in (radius, angle) and carried round by the ground's own turn, so the
    # ground's material moves exactly when its arrow grows (and not before); on the walls it stays the face texture
    tex_g = _sample_streak(_rock_polar(5), rho / AIR, (al - t_flow["ground"]) / (2 * math.pi) % 1.0)[..., None]
    tex_r = np.where(floor, tex_g, tex)
    rock_c = rock_col * (0.30 + 0.85 * nd) * (1 + 0.45 * tex_r + strata) + np.where(floor, fr * p.get("ground_glint", 0.0), 0) * _hex("#C89A68")
    # sea: deep blue, lit, flowing on the floor
    fs = _sample_streak(st, rho / AIR, (al - t_flow["sea"]) / (2 * math.pi) % 1.0)[..., None]
    sea_col = _hex("#1E5D8F") * (0.45 + 0.75 * nd) * (1 + 0.15 * tex)
    sea_c = sea_col + np.where(floor, fs * 0.75, 0) * _hex("#9CD3F7")
    out = np.where((rho < CORE)[..., None], core_c, np.where((rho < ROCK)[..., None], rock_c, sea_c))
    # thin lit edges between shells
    for r0 in (CORE, ROCK):
        out = out + (np.exp(-((rho - r0) / 0.006) ** 2) * 0.35)[..., None] * _hex("#F3EFE6")
    # walls darker than the floor, so the floor (where the flow is drawn) leads
    out = np.where(floor, out, out * 0.92)      # v5 (V18): the walls a little less dark than v4's 0.78, so the section reads as material
    # V18 depth: occlusion in the creases (the seam where the walls meet, and the wall's foot on the floor), a darker
    # edge along each cut end, and a faint fall-off toward the rim so the cut reads as a section with thickness
    qy = _crease(g, c)
    ao = 1.0 - 0.5 * np.exp(-qy / 0.10)
    out = out * ao[..., None]
    out = out * (1.0 - 0.25 * np.clip((rho - ROCK) / (SEA - ROCK), 0, 1))[..., None]
    if glow_band is not None:                            # the ground band lights up as spin passes into it
        k = glow_band * np.exp(-((rho - LAYER_MID["ground"]) / 0.16) ** 2)[..., None] * floor
        out = out + k * _hex("#E0A060") * 0.20             # warm: the crust stays brown (V14)
    rgb[c] = np.clip(out, 0, 1)
    a[c] = 1.0
    # ---- air: translucent shell on the floor (flowing) and a halo around the sphere
    af = g["airfloor"]
    fa = _sample_streak(st, g["rf"][af] / AIR, (g["alpha_f"][af] - t_flow["air"]) / (2 * math.pi) % 1.0)[..., None]
    air_c = _hex("#8CC4F0") * (0.55 + 0.35 * fa) + fa * 0.55
    aa = 0.55 + 0.3 * fa[..., 0]
    rgb[af] = rgb[af] * (1 - aa[..., None]) + air_c * aa[..., None]
    a[af] = np.maximum(a[af], aa)
    hal = g["chord"] > 0
    ha = 0.10 + 0.50 * np.clip(g["chord"][hal] / 0.7, 0, 1) ** 1.2   # the air shell: a soft ring, the disc's outer edge
    rgb[hal] = rgb[hal] * (1 - ha[..., None]) * (a[hal][..., None]) + _hex("#7FB6EA") * ha[..., None]
    a[hal] = np.maximum(a[hal], ha)
    # supersample down (premultiplied)
    n = g["n"]
    pm = np.concatenate([rgb * a[..., None], a[..., None]], -1).reshape(n, SS, n, SS, 4).mean(axis=(1, 3))
    al_ = pm[..., 3:4]
    pm[..., :3] = np.where(al_ > 1e-6, pm[..., :3] / np.maximum(al_, 1e-6), 0)
    return pm, (g["x0"], g["y0"])


def _crease(g, c):
    """Distance (share of R) of each cut-face pixel from the nearest crease: the seam between the walls and the foot of
    a wall on the floor (floor pixels: from the wall lines z = |x|; wall pixels: height above the floor, and distance
    from the seam)."""
    Q = g["Qc"][c]
    face = g["face"][c]
    d_floor = np.maximum((Q[:, 2] - np.abs(Q[:, 0])) / math.sqrt(2), 0.0)
    d_wall = np.minimum(Q[:, 1], math.sqrt(2) * np.abs(Q[:, 0]))
    return np.where(face == 0, d_floor, d_wall)


def _pole_weight(lat):
    """0 below 70 degrees north, 1 above 86 (smoothstep)."""
    x = np.clip((lat - math.radians(70.0)) / math.radians(16.0), 0, 1)
    return x * x * (3 - 2 * x)


def _polar_mean(m):
    h = m.shape[0]
    return m[int(0.11 * h)].mean(axis=0).astype(np.float32)


def _sample_streak(st, r, a):
    h, w = st.shape
    i = np.clip((r * (h - 1)).astype(np.int32), 0, h - 1)
    j = (a * w).astype(np.int32) % w
    return st[i, j]


@lru_cache(maxsize=1)
def _water(path):
    return np.asarray(Image.open(path).convert("L"), dtype=np.float32) / 255.0


# =====================================================================================================================
# Shot 18's inset (fix pass 2, 18 December 2026): a shaded, curved cut-away with motion in the material, as an RGBA part.
#
# Look spec 11.3 (a sectional subject is a curved, textured cut-away with motion in the material), amendment 6 readings 7
# (the caption sits with the inset), 8 (shaded, curved, readable at phone size; the bulge is drawn only from its cue) and
# 10 (at most five text lines on screen; this part carries three: 'rock can flow', 'slow spin-down',
# 'schematic, not to scale').
#
# The planet is two nested oblate spheroids (the sea on top, the rock below it) round a small core, ray-cast in numpy with
# the same octant removed as the shot 14 cut-away. The flattening is a DRAWING factor, never a number on screen: the
# caption 'schematic, not to scale' carries the exaggeration. Nothing is shown that the plan row does not name: layers,
# a spin dial (no figures), the bulges and their shrinking.
#
# Material motion: the rock's grain swirls slowly (a convection-like roll on each cut wall, a slow turn on the floor), the
# sea turns a little faster, the core glows. On the outside the sea's glints drift east.
# =====================================================================================================================
SEC_ELEV = 30.0                       # viewpoint above the equator, degrees
SEC_F0 = 0.28                         # drawing flattening of the bulge once drawn (an exaggeration, labelled by the caption)
SEC_R = {"sea": 0.97, "rock": 0.82, "core": 0.27}     # shell radii (share of the ball radius; the equal-volume spheres)
SEC_FLOW = {"rock": 0.11, "sea": 0.42, "core": 0.30}   # radians per second of the material's own turn
CUE = {"section": 0.0, "mantle": 1.2, "spin": 3.6, "bulge": 4.8, "eased": 6.0, "if": 7.2, "slowly": 8.8, "keep": 11.2,
       "round": 12.8}                                  # plan row 18, seconds from the shot's start
STR_RING = "slow spin-down"
STR_SCALE = "schematic, not to scale"
STR_ROCK = "rock can flow"


def _sstep(t, a, b):
    """Smoothstep of t over [a, b]."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)


def section_schedule(t: float) -> dict:
    """What the plan row has on screen at time t (seconds from the shot's start): visibility of the section, the rock label,
    the 'slow spin-down' caption, the lit bulge tint, the flattening (drawing factor) and the dial's value.

    Physics (18-H2): the equatorial bulge belongs to today's spinning Earth, so the body is oblate from the first frame (both
    layers, the same flattening, equal volume) and the 'bulge' cue only REVEALS it (the lighter tint on the bulge regions);
    nothing changes shape at that cue. From 'eased' the rock body, its cut faces and the sea shell round off TOGETHER, in step
    with the falling dial, to a sphere at 'round' + 1.6 s."""
    vis = _sstep(t, 0.0, 0.4)
    reveal = _sstep(t, CUE["bulge"], CUE["bulge"] + 0.8)                       # 4.8 'both bulges drawn': tint only
    shrink1 = _sstep(t, CUE["eased"], CUE["eased"] + 1.2)                      # 6.0 'bulges shrink a little'
    drift = _sstep(t, CUE["if"], CUE["round"])                                 # follows the dial while it falls slowly
    rnd = _sstep(t, CUE["round"], CUE["round"] + 1.6)                          # 12.8 'both bulges shrink together'
    f = SEC_F0 * (1.0 - 0.30 * shrink1 - 0.10 * drift) * (1.0 - rnd)
    d1 = _sstep(t, CUE["spin"], CUE["slowly"])                                 # 3.6 the dial starts to fall ...
    d2 = _sstep(t, CUE["slowly"], CUE["round"] + 1.6)                          # ... 8.8 falls slowly
    dial = 1.0 - 0.28 * d1 - 0.54 * d2
    return {"vis": vis, "rock_label": vis * _sstep(t, CUE["mantle"], CUE["mantle"] + 0.5),
            "slow_caption": _sstep(t, CUE["if"], CUE["if"] + 0.4), "bulge": vis,
            "f": f, "dial": dial, "tint": reveal * f / SEC_F0}


def section_layout(width: int = 520) -> dict:
    """Pixel rectangles of the part's pieces in a tile of `width` px (height about 1.57 x the width)."""
    w = int(width)
    R = 0.455 * w                                     # ball radius: the widest drawn shell is 1.1 x the sea's radius
    dial_r = 0.115 * w
    cx = w / 2.0
    cy = 2 * dial_r + 0.04 * w + R * 1.0              # ball centre
    k = w / 520.0
    base = cy + R + 0.02 * w                          # below the ball (and the reference ring)
    h = int(math.ceil(base + 170 * k + 24 * k))        # the scale caption's descenders end inside the tile
    import pictures as P
    fnt = P.font("note", scale=k)
    lw = float(fnt.getlength(STR_ROCK))
    bb = fnt.getbbox(STR_ROCK, anchor="ls")
    ly = base + 52 * k
    rock_label_box = (cx - lw / 2, ly + bb[1], cx + lw / 2, ly + bb[3])         # the label's ink box (x0, y0, x1, y1), tile px
    return {"w": w, "h": h, "R": R, "c": (cx, cy), "dial": (w - dial_r - 0.01 * w, dial_r + 0.005 * w), "dial_r": dial_r,
            "rock_label_y": base + 52 * k, "ring_y": base + 118 * k, "scale_y": base + 170 * k, "k": k,
            "rock_label_box": rock_label_box, "ball_top": cy - SEC_R["sea"] * R}


@lru_cache(maxsize=6)
def _sec_geometry(w: int, f: float):
    """Ray-cast geometry of the oblate cut-away at f (quantised by the caller), supersampled SS x. Returns per-pixel arrays."""
    L = section_layout(w)
    R, (cx, cy) = L["R"], L["c"]
    N = w * SS
    NH = L["h"] * SS
    jj, ii = np.mgrid[0:NH, 0:N].astype(np.float32)
    sx = ((ii + 0.5) / SS - cx) / R
    sy = -((jj + 0.5) / SS - cy) / R
    e = math.radians(SEC_ELEV)
    se, ce = math.sin(e), math.cos(e)
    P0 = np.stack([sx, sy * ce + 5 * se, -sy * se + 5 * ce], -1).astype(np.float32)
    d = np.array([0.0, -se, -ce], np.float32)

    def axes(r):
        return r * (1 - f) ** (-1.0 / 3.0), r * (1 - f) ** (2.0 / 3.0)       # flattening 1 - c/a = f, volume kept exactly: a^2 c = r^3

    a_s, c_s = axes(SEC_R["sea"])
    ps = P0 / np.array([a_s, c_s, a_s], np.float32)
    ds = d / np.array([a_s, c_s, a_s], np.float32)
    A = float((ds * ds).sum())
    B = ps @ ds
    C = (ps * ps).sum(-1) - 1.0
    disc = B * B - A * C
    hit = disc > 0
    sq = np.sqrt(np.clip(disc, 0, None))
    t_in, t_out = (-B - sq) / A, (-B + sq) / A
    Pin = P0 + t_in[..., None] * d
    inW = hit & (Pin[..., 1] > 0) & (Pin[..., 2] > np.abs(Pin[..., 0]))
    ty = -P0[..., 1] / d[1]
    t1 = -(P0[..., 2] - P0[..., 0]) / (d[2] - d[0])
    t2 = -(P0[..., 2] + P0[..., 0]) / (d[2] + d[0])
    T3 = np.stack([ty, t1, t2], -1)
    face = np.argmin(T3, -1)
    t_ex = np.min(T3, -1)
    cut = inW & (t_ex < t_out)
    surf = hit & ~inW
    Q = P0 + np.where(cut, t_ex, t_in)[..., None] * d
    # which shell holds the cut point
    a_r, c_r = axes(SEC_R["rock"])
    a_c, c_c = axes(SEC_R["core"])
    rho_r = np.sqrt((Q[..., 0] / a_r) ** 2 + (Q[..., 1] / c_r) ** 2 + (Q[..., 2] / a_r) ** 2)
    rho_c = np.sqrt((Q[..., 0] / a_c) ** 2 + (Q[..., 1] / c_c) ** 2 + (Q[..., 2] / a_c) ** 2)
    rho_s = np.sqrt((Q[..., 0] / a_s) ** 2 + (Q[..., 1] / c_s) ** 2 + (Q[..., 2] / a_s) ** 2)
    rad = np.sqrt((Q * Q).sum(-1))                              # distance from the centre, for the bulge zone
    nrm_surf = Pin / np.array([a_s ** 2, c_s ** 2, a_s ** 2], np.float32)
    nrm_surf = nrm_surf / (np.linalg.norm(nrm_surf, axis=-1, keepdims=True) + 1e-9)
    nrm = np.where(cut[..., None],
                   np.select([face[..., None] == 0, face[..., None] == 1],
                             [np.array([0, 1, 0], np.float32), np.array([-1, 0, 1], np.float32) / math.sqrt(2)],
                             np.array([1, 0, 1], np.float32) / math.sqrt(2)), nrm_surf)
    ndl = np.clip(nrm @ LIGHT, 0, 1)
    return dict(L=L, cut=cut, surf=surf, face=face, Q=Q, Pin=Pin, rho_r=rho_r, rho_c=rho_c, rho_s=rho_s, rad=rad,
                ndl=ndl, nrm=nrm, axes=(a_s, c_s, a_r, c_r, a_c, c_c), hit=hit)


def _fbm(u, v, seed=5, tex=None):
    """Bilinear lookup of the periodic rock noise at (u, v) given in unit-ish coordinates."""
    rn = _rock_noise(seed) if tex is None else tex
    n = rn.shape[0]
    x = (u * 0.5 + 0.5) * (n - 1)
    y = (v * 0.5 + 0.5) * (n - 1)
    x0 = np.floor(x).astype(np.int32); y0 = np.floor(y).astype(np.int32)
    fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32)
    x0 %= n; y0 %= n; x1 = (x0 + 1) % n; y1 = (y0 + 1) % n
    return (rn[y0, x0] * (1 - fx) + rn[y0, x1] * fx) * (1 - fy) + (rn[y1, x0] * (1 - fx) + rn[y1, x1] * fx) * fy


def _section_ball(w: int, t: float, f: float, tint: float, bulge: float):
    """Premultiplied-free RGBA float (h, w, 4) of the cut-away ball (supersampled down), straight alpha."""
    g = _sec_geometry(w, round(float(f), 4))
    L = g["L"]
    NH, N = g["cut"].shape
    rgb = np.zeros((NH, N, 3), np.float32)
    al = np.zeros((NH, N), np.float32)
    ndl = g["ndl"]
    Q, face = g["Q"], g["face"]
    st = _streaks(11)
    # ---------------- outer surface: the sea, lit, with glints drifting east and a lit band where the bulge is
    s = g["surf"]
    P = g["Pin"][s]
    a_s, c_s = g["axes"][0], g["axes"][1]
    lat = np.arcsin(np.clip(P[:, 1] / c_s, -1, 1))
    lon = np.arctan2(P[:, 0], P[:, 2])
    u = ((lon - SEC_FLOW["sea"] * t) / (2 * math.pi)) % 1.0
    gl = _sample_streak(st, (lat / math.pi + 0.5), u)[..., None]
    fine = _fbm(np.cos(lon) * 0.55 + lat * 0.25, np.sin(lon) * 0.55 - lat * 0.25, 7)[..., None]
    base = _hex("#1F6AA8") * (0.86 + 0.12 * fine) + gl * np.array([0.05, 0.10, 0.14], np.float32) * 1.6
    nd = ndl[s][..., None]
    lit = base * (0.22 + 1.05 * nd ** 0.9)
    spec = (np.clip(g["nrm"][s] @ np.array([-0.2, 0.55, 0.81], np.float32), 0, 1) ** 40)[..., None] * 0.55
    zf = np.clip(P[:, 2] * math.cos(math.radians(SEC_ELEV)) + P[:, 1] * math.sin(math.radians(SEC_ELEV)), 0, 1)
    rim = ((1 - zf) ** 3)[..., None] * _hex("#7DB8F0") * 0.55
    band = np.exp(-(lat / 0.38) ** 2)[..., None] * tint * 0.22 * _hex("#BFE4FF")      # the bulge: a lit band along the equator
    lip = np.exp(-(((P[:, 2] - np.abs(P[:, 0])) / 0.02)) ** 2)[..., None] * (P[:, 1:2] > 0) * 0.30 * _hex("#FFF2DC")
    rgb[s] = np.clip(lit + spec + rim + band + lip, 0, 1)
    al[s] = 1.0
    # ---------------- cut faces
    c = g["cut"]
    Qc = Q[c]
    fc = face[c]
    floor = (fc == 0)[..., None]
    rr, rc, rs, rad = g["rho_r"][c], g["rho_c"][c], g["rho_s"][c], g["rad"][c]
    ndc = ndl[c][..., None]
    # polar coordinates on the floor about the planet's axis; the wall's own coordinates for the swirl
    ph = np.arctan2(Qc[:, 0], Qc[:, 2])
    rxz = np.sqrt(Qc[:, 0] ** 2 + Qc[:, 2] ** 2)
    ws = (Qc[:, 0] + Qc[:, 2]) / math.sqrt(2)               # along the wall, away from the axis
    wsg = np.where(fc == 1, (Qc[:, 2] + Qc[:, 0]) / math.sqrt(2), (Qc[:, 2] - Qc[:, 0]) / math.sqrt(2))
    wy = Qc[:, 1]
    sgn = np.where(fc == 1, 1.0, -1.0)
    # rock grain: floor, advected along the angle (inner faster: differential turn); walls: a convection-like roll
    w_r = SEC_FLOW["rock"]
    adv = w_r * t * (1.3 - 0.6 * np.clip(rxz / 0.9, 0, 1))
    tex_f = _sample_streak(_rock_polar(5), np.clip(rxz / 1.1, 0, 1), (ph - adv) / (2 * math.pi) % 1.0)
    cu, cv = 0.40, 0.36                                      # roll centre in the wall (mantle's middle, share of R)
    dx, dy = wsg - cu, wy - cv
    dist = np.sqrt(dx * dx + dy * dy)
    ang = w_r * t * 2.2 * np.exp(-(dist / 0.34) ** 2) + 0.35 * w_r * t
    ca, sa = np.cos(-ang), np.sin(-ang)
    ru, rv = cu + dx * ca - dy * sa, cv + dx * sa + dy * ca
    tex_w = _fbm(ru * 1.15, rv * 1.15, 5)
    tex_w2 = _fbm(ru * 3.1 + 0.3, rv * 3.1 - 0.2, 5)
    tex = np.where(floor[..., 0], tex_f, 0.6 * tex_w + 0.55 * tex_w2)[..., None]
    # the mantle ("rock"): warm brown, strata that follow the shells, grain, lit; lighter where the bulge lies
    strata = (0.07 * np.sin(rr * 46.0 + 1.8 * tex[..., 0]))[..., None]
    k = np.clip((rr - SEC_R["core"] / SEC_R["rock"]) / (1 - SEC_R["core"] / SEC_R["rock"]), 0, 1)[..., None]
    rock_col = _hex("#8A6A50") * (1.0 - 0.30 * k) + _hex("#B8825A") * 0.22 * (1 - k) ** 2
    rock_c = rock_col * (0.26 + 0.95 * ndc) * (1 + 0.55 * tex + strata)
    rock_bulge = (rad > SEC_R["rock"]) & (rr < 1.0)
    rock_c = rock_c + (rock_bulge[..., None] * tint * 0.30) * _hex("#E2B98E") * (0.5 + 0.5 * ndc)
    # the sea layer, on top: lit blue, bands of flow
    kk = np.clip((rs - rr * 0 - 0.0), 0, 1)
    fs = _sample_streak(st, np.clip(rxz / 1.1, 0, 1), (ph - SEC_FLOW["sea"] * t) / (2 * math.pi) % 1.0)[..., None]
    sea_wave = (0.5 + 0.5 * np.sin(rs * 70.0 - 2.4 * t + 2.0 * tex[..., 0]))[..., None]
    sea_c = _hex("#1B5F9C") * (0.30 + 0.95 * ndc) * (1 + 0.20 * tex + 0.10 * sea_wave) + np.where(floor, fs * 0.55, 0.12 * sea_wave) * _hex("#A8DAF8")
    sea_bulge = (rad > SEC_R["sea"]) & (rs < 1.0)
    sea_c = sea_c + (sea_bulge[..., None] * tint * 0.28) * _hex("#CDEBFF")
    # core: hot and self-lit, a slow shimmer
    kc = np.clip(rc, 0, 1)[..., None]
    core_c = _hex("#FFE9B0") * (1 - kc) ** 1.4 + _hex("#F2892C") * (1 - (1 - kc) ** 1.4)
    core_c = core_c * (0.86 + 0.14 * tex) * 1.05
    out = np.where((rc < 1.0)[..., None], core_c, np.where((rr < 1.0)[..., None], rock_c, sea_c))
    # thin lit edges between the shells (the interface lines the labels refer to)
    out = out + (np.exp(-((rc - 1.0) / 0.020) ** 2) * 0.35)[..., None] * _hex("#F3EFE6")
    out = out + (np.exp(-((rr - 1.0) / 0.016) ** 2) * 0.40)[..., None] * _hex("#F3EFE6")
    out = np.where(floor, out, out * 0.94)
    # depth: occlusion in the creases, a faint fall-off toward the rim of the cut
    qy = _crease({"Qc": Q, "face": face}, c)
    out = out * (1.0 - 0.50 * np.exp(-qy / 0.10))[..., None]
    out = out * (1.0 - 0.22 * np.clip((rs - 0.80) / 0.20, 0, 1))[..., None]
    rgb[c] = np.clip(out, 0, 1)
    al[c] = 1.0
    # down to 1x (premultiplied average)
    h, w_ = L["h"], L["w"]
    pm = np.concatenate([rgb * al[..., None], al[..., None]], -1).reshape(h, SS, w_, SS, 4).mean(axis=(1, 3))
    a = pm[..., 3:4]
    pm[..., :3] = np.where(a > 1e-6, pm[..., :3] / np.maximum(a, 1e-6), 0)
    return pm


def _dial_rgba(w: int, value: float, dial_alpha: float = 1.0) -> Image.Image:
    """The spin dial as an RGBA image of the tile's size: an open ring, ticks, a filled arc to `value`, a needle. No figures
    (the plan gives the dial no string). value 1 is the right-hand end of the arc, 0 the left-hand end."""
    L = section_layout(w)
    S4 = 4
    im = Image.new("RGBA", (w * S4, L["h"] * S4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy = L["dial"]
    r = L["dial_r"]
    cx4, cy4, r4 = cx * S4, cy * S4, r * S4
    A0, A1 = 215.0, -35.0                                   # degrees, counter-clockwise from east; 215 = lower left, -35 = lower right
    panel = (14, 20, 30, int(215 * dial_alpha))
    d.ellipse([cx4 - r4, cy4 - r4, cx4 + r4, cy4 + r4], fill=panel)
    lw = max(2, int(round(0.016 * w * S4)))
    d.ellipse([cx4 - r4, cy4 - r4, cx4 + r4, cy4 + r4], outline=(111, 123, 141, int(255 * dial_alpha)), width=max(2, lw // 2))
    ra = r4 * 0.74                                          # the arc's radius
    ang = lambda v: A0 + (A1 - A0) * v                      # noqa: E731  (value to degrees)
    # the track and the filled arc (PIL's arc runs clockwise from east in image coordinates, so negate)
    def arc(v0, v1, col, width):
        a0, a1 = -ang(v0), -ang(v1)
        d.arc([cx4 - ra, cy4 - ra, cx4 + ra, cy4 + ra], start=min(a0, a1), end=max(a0, a1), fill=col, width=width)
    arc(0.0, 1.0, (111, 123, 141, int(150 * dial_alpha)), lw)
    if value > 0.004:
        arc(0.0, value, (91, 184, 240, int(255 * dial_alpha)), lw + max(1, lw // 4))
    for k in range(0, 11):                                  # ticks
        a = math.radians(ang(k / 10.0))
        r0, r1 = r4 * (0.90 if k % 5 else 0.96), r4 * 0.84
        d.line([cx4 + r0 * math.cos(a), cy4 - r0 * math.sin(a), cx4 + r1 * math.cos(a), cy4 - r1 * math.sin(a)],
               fill=(174, 184, 198, int(210 * dial_alpha)), width=max(2, lw // 2))
    a = math.radians(ang(min(max(value, 0.0), 1.0)))
    nx, ny = cx4 + r4 * 0.62 * math.cos(a), cy4 - r4 * 0.62 * math.sin(a)
    d.line([cx4, cy4, nx, ny], fill=(243, 239, 230, int(255 * dial_alpha)), width=lw + max(1, lw // 3))
    hub = r4 * 0.085
    d.ellipse([cx4 - hub, cy4 - hub, cx4 + hub, cy4 + hub], fill=(243, 239, 230, int(255 * dial_alpha)))
    return im.resize((w, L["h"]), Image.LANCZOS)


def _text_rgba(w: int, text: str, role: str, xy, colour, alpha: float, align: str = "centre", shadow: bool = True) -> Image.Image:
    """One text line as an RGBA image of the tile's size: Inter in the kit's role size scaled to the tile width (480 px is
    the reference), drawn at 2x, a soft dark shadow under it so it reads over the plate."""
    import pictures as P
    L = section_layout(w)
    k = w / 520.0
    S2 = 2
    f = P.font(role, scale=S2 * k)
    im = Image.new("RGBA", (w * S2, L["h"] * S2), (0, 0, 0, 0))
    if alpha <= 0.003:
        return im.resize((w, L["h"]), Image.LANCZOS)
    x, y = xy[0] * S2, xy[1] * S2
    adv = f.getlength(text)
    x0 = x - adv / 2 if align == "centre" else (x - adv if align == "right" else x)
    col = P.hexrgb(colour)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x0, y), text, font=f, fill=(0, 0, 0, int(190 * alpha)), anchor="ls")
        sh = sh.filter(ImageFilter.GaussianBlur(5 * S2 * k))
        im.alpha_composite(sh)
    ImageDraw.Draw(im).text((x0, y), text, font=f, fill=col + (int(255 * alpha),), anchor="ls")
    return im.resize((w, L["h"]), Image.LANCZOS)


def section_text_widths(width: int = 520) -> dict:
    """Ink widths (px) of the three strings at this tile width, for the compositor's clearance checks."""
    import pictures as P
    out = {}
    for key, txt, role in (("rock", STR_ROCK, "note"), ("ring", STR_RING, "note"), ("scale", STR_SCALE, "credit")):
        out[key] = float(P.font(role, scale=1).getlength(txt)) * width / 520.0
    return out


def section_inset(width: int = 520, t: float = 0.0, *, captions: bool = True, dial: bool = True,
                  schedule: dict | None = None, rock_label: bool | None = None, head: bool = False) -> np.ndarray:
    """RGBA uint8 (height, width, 4), straight alpha, of shot 18's cut-away inset with its dial and its captions, at `t`
    seconds from the shot's start (the cue times of plan row 18; `schedule` overrides the schedule for tests, with the keys
    of `section_schedule`). `width` is the tile width in px; the height is `section_layout(width)["h"]` (about 1.57 x the width). Place
    the tile with its top-left at (x0, y0); the ball's centre is `section_layout(width)["c"]` inside it. The tile's alpha
    carries the fade-in; nothing is drawn before t = 0. Deterministic.
    Options: captions (the scale caption and, unless rock_label says otherwise, the rock label), dial, rock_label (None: follows
    captions; True: draw ONLY this label and its leader even when captions is off; False: leave it out), head (the 'slow spin-down'
    caption above the scale caption; off by default since root's ruling of 18 December: the statement and the dial carry it)."""
    sch = section_schedule(t) if schedule is None else schedule
    L = section_layout(width)
    w, h = L["w"], L["h"]
    if sch["vis"] <= 0.003:
        return np.zeros((h, w, 4), np.uint8)
    ball = _section_ball(w, t, sch["f"], sch["tint"], sch["bulge"])
    # the dashed outline: today's (oblate) silhouette at the full drawn flattening, held from frame 0 to the end, shown outside the ball
    S4 = 4
    ring = Image.new("RGBA", (w * S4, h * S4), (0, 0, 0, 0))
    if sch["bulge"] > 0.02:
        rd = ImageDraw.Draw(ring)
        cx, cy = L["c"]
        a_s = SEC_R["sea"] * (1 - SEC_F0) ** (-1.0 / 3.0) * L["R"] * S4
        c_s = SEC_R["sea"] * (1 - SEC_F0) ** (2.0 / 3.0) * L["R"] * S4
        se_, ce_ = math.sin(math.radians(SEC_ELEV)), math.cos(math.radians(SEC_ELEV))
        ry = math.sqrt((c_s * ce_) ** 2 + (a_s * se_) ** 2)       # the spheroid's projected outline
        n = 120
        al = int(215 * min(1.0, sch["bulge"]))
        for k in range(0, n, 2):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            rd.line([cx * S4 + a_s * math.cos(a0), cy * S4 - ry * math.sin(a0), cx * S4 + a_s * math.cos(a1), cy * S4 - ry * math.sin(a1)],
                    fill=(243, 239, 230, al), width=max(3, int(0.0075 * w * S4)))
    ring = ring.resize((w, h), Image.LANCZOS)
    ring_a = np.asarray(ring, np.float32) / 255.0
    # show the ring only outside the ball (over the plate's dark), so it never cuts across the material
    ring_a[..., 3] *= (1.0 - ball[..., 3])
    col = ball[..., :3] * ball[..., 3:4]
    a = ball[..., 3:4]
    rr_ = ring_a[..., 3:4]
    col = col + ring_a[..., :3] * rr_ * (1 - a)
    a = a + rr_ * (1 - a)
    base = np.concatenate([np.where(a > 1e-6, col / np.maximum(a, 1e-6), 0), a], axis=2)
    img = Image.fromarray((np.clip(base, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    # the ball's thin outline against the dark, then the dial, the label with its leader, the captions
    if dial:
        img.alpha_composite(_dial_rgba(w, sch["dial"]))
    want_label = captions if rock_label is None else bool(rock_label)
    if want_label and sch["rock_label"] > 0.003:
        img.alpha_composite(_rock_label(w, sch["rock_label"]))
    if captions:
        if head:
            img.alpha_composite(_text_rgba(w, STR_RING, "note", (w / 2, L["ring_y"]), K.INK, sch["slow_caption"]))
        img.alpha_composite(_text_rgba(w, STR_SCALE, "credit", (w / 2, L["scale_y"]), K.INK2, 1.0))
    arr = np.asarray(img, np.float32) / 255.0
    arr[..., 3] *= sch["vis"]
    # a fixed, tiny dither (the same on every frame, so it does not shimmer) keeps the shaded gradients from banding
    rng = np.random.default_rng(1802)
    dn = (rng.random((h, w, 1), dtype=np.float32) - 0.5) / 255.0
    arr[..., :3] = np.clip(arr[..., :3] + dn * (arr[..., 3:4] > 0), 0, 1)
    return (np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)


def _rock_label(w: int, alpha: float) -> Image.Image:
    """'rock can flow': set under the ball, its leader running up to a point in the rock on the floor of the cut."""
    L = section_layout(w)
    cx, cy = L["c"]
    R = L["R"]
    se = math.sin(math.radians(SEC_ELEV))
    ty = L["rock_label_y"]
    # the leader's target: front-left of the floor, in the rock band (between the core and the rock's edge)
    rho = 0.55
    ang = math.radians(-26.0)
    tx, tyy = cx + R * rho * math.sin(ang), cy + R * rho * math.cos(ang) * se
    S4 = 4
    im = Image.new("RGBA", (w * S4, L["h"] * S4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    a = int(255 * alpha)
    lw = max(3, int(0.0075 * w * S4))
    pts = [(w * 0.40 * S4, (ty - L["k"] * 50) * S4), (tx * S4, tyy * S4)]
    # a dark under-stroke, so the leader reads over the sea and the rock alike
    d.line(pts, fill=(0, 0, 0, int(170 * alpha)), width=lw + max(4, lw // 2))
    d.line(pts, fill=(243, 239, 230, a), width=lw)
    rr = 0.011 * w * S4
    d.ellipse([tx * S4 - rr, tyy * S4 - rr, tx * S4 + rr, tyy * S4 + rr], fill=(243, 239, 230, a), outline=(0, 0, 0, int(170 * alpha)), width=max(2, lw // 2))
    im = im.resize((w, L["h"]), Image.LANCZOS)
    im.alpha_composite(_text_rgba(w, STR_ROCK, "note", (w / 2, ty), K.INK, alpha, align="centre"))
    return im
