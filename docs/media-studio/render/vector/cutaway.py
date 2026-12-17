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
from PIL import Image, ImageFilter

import insets as I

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
    air_c = _hex("#8CC4F0") * (0.55 + 0.35 * fa) + fa * 0.35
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
