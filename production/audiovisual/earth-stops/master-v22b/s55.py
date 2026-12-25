#!/usr/bin/env python3
"""V22 second pass, shot 55 (P14, P26, P29): the same two cases, words, cues and ray-cast shapes as master-v21a, painted
with the shot-14 cut-away artwork (docs/media-studio/render/vector/cutaway.py: rock grain and strata, the lit core, the
sea with its flow streaks, lit shell edges, crease shading, the lip of the cut) and the shot-18 spin dial (shaded ring,
no figures), on the film's day map and cloud cover.  Black ground; the first 8 frames come up from dim.

    s55.py --stills DIR FRAME... | --out DIR | --check       (python -B)
"""
import importlib.util
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = EARTH.parents[2]
VECTOR = ROOT / "docs/media-studio/render/vector"
sys.path.insert(0, str(HERE))
sys.path.append(str(VECTOR))
import look as LK        # noqa: E402
import run2              # noqa: E402
import cutaway as CA     # noqa: E402

_spec = importlib.util.spec_from_file_location("lib21a", EARTH / "master-v21a/lib.py")
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

FRAMES, FPS = 216, 24
CUT = (math.radians(-38.0), math.radians(52.0))
PITCH = math.radians(20.0)
SUN = LK.unit((-0.55, 0.32, 0.77))
hx = CA._hex


def haze(col, n):
    edge = np.clip(1 - np.abs(n[..., 2]), 0, 1) ** 2.6
    day = np.clip(n @ SUN + 0.35, 0, 1)
    a = (edge * (0.25 + 0.75 * day) * 0.9)[..., None]
    return col * (1 - a) + np.array([0.11, 0.27, 0.62], np.float32) * a


def surface(lon, lat, nrm):
    """Linear colour of the outer face: today's day map with the cloud cover (the lane globe's inputs)."""
    day, cov = LK._tex("day", 2048), LK._tex("cover", 2048)                   # the day map is already linear light
    base = LK.sample(day, lon, lat) * np.array([1.12, 1.12, 1.18], np.float32) + np.array([0.002, 0.004, 0.012], np.float32)
    c = LK.sample(cov, lon, lat)[..., None] * 0.92
    col = base * (1 - c) + 0.74 * c
    k = np.clip((nrm @ SUN + 0.20) / 1.15, 0, 1)
    return col * (0.035 + 1.20 * k ** 1.35)[..., None]


def cutaway(R, ra, rc, sa, sc, dim, t, ss=2):
    """Orthographic globe with a wedge removed.  ra, rc: rock equatorial and polar radius; sa, sc: the sea's; units of R."""
    n = int(2 * R * 1.18)
    N = n * ss
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    vx, vy = ((xx - c) / (R * ss)).ravel(), (-(yy - c) / (R * ss)).ravel()
    cp, sp = math.cos(PITCH), math.sin(PITCH)
    o = np.stack([vx, vy * cp + 4 * sp, -vy * sp + 4 * cp], 1).astype(np.float32)
    d = np.array([0.0, -sp, -cp], np.float32)
    S = np.array([1 / sa, 1 / sc, 1 / sa], np.float32)
    oo, dd = o * S, d * S
    A, B = float(dd @ dd), oo @ dd
    Cq = (oo * oo).sum(1) - 1.0
    disc = B * B - A * Cq
    hit = disc > 0
    t_in = (-B - np.sqrt(np.maximum(disc, 0))) / A
    out = np.zeros((N * N, 4), np.float32)

    def wedge(p):
        phi = np.arctan2(p[:, 0], p[:, 2])
        return (phi > CUT[0]) & (phi < CUT[1])

    p = o + d * t_in[:, None]
    idx = np.flatnonzero(hit & ~wedge(p))
    q = p[idx]
    nrm = q * (S * S)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    view = np.stack([nrm[:, 0], nrm[:, 1] * cp - nrm[:, 2] * sp, nrm[:, 1] * sp + nrm[:, 2] * cp], 1)
    u = q * S
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    lat = np.arcsin(np.clip(u[:, 1], -1, 1))
    lon = math.radians(20.0) + np.arctan2(u[:, 0], u[:, 2])
    col = np.clip(haze(surface(lon, lat, view), view) * dim, 0, 1) ** (1 / 2.2)
    phi = np.arctan2(q[:, 0], q[:, 2])
    rxz = np.hypot(q[:, 0], q[:, 2])
    gap = np.minimum(np.abs(phi - CUT[0]), np.abs(phi - CUT[1])) * rxz * R       # px from the cut's rim
    col = col + (np.exp(-(gap / 3.0) ** 2) * 0.32)[:, None] * hx("#FFF2DC")
    out[idx, :3] = np.clip(col, 0, 1)
    out[idx, 3] = 1.0

    best = np.full(N * N, np.inf, np.float32)
    face_col = np.zeros((N * N, 3), np.float32)
    inside = hit & wedge(p)
    st, rp = CA._streaks(11), CA._rock_polar(5)
    for phi0, sign in ((CUT[0], 1.0), (CUT[1], -1.0)):
        nf = np.array([math.cos(phi0), 0.0, -math.sin(phi0)], np.float32) * sign
        den = float(nf @ d)
        if abs(den) < 1e-6:
            continue
        tt = -(o @ nf) / den
        q = o + d * tt[:, None]
        r = q[:, 0] * math.sin(phi0) + q[:, 2] * math.cos(phi0)
        h = q[:, 1]
        e = np.sqrt((r / sa) ** 2 + (h / sc) ** 2)
        i = np.flatnonzero(inside & (r >= 0) & (e <= 1.0) & (tt < best))
        rr, hh = r[i], h[i]
        rock = np.sqrt((rr / ra) ** 2 + (hh / rc) ** 2)
        rad = np.hypot(rr, hh)
        ang = np.arctan2(hh, rr)
        side = 0.3 if phi0 == CUT[0] else -0.3
        tex = (0.6 * CA._fbm(rr * 1.15 + side, hh * 1.15, 5) + 0.55 * CA._fbm(rr * 3.1 + side, hh * 3.1, 5))[:, None]
        # core: hot and self-lit
        kc = np.clip(rad / 0.55, 0, 1)[:, None]
        core = hx("#FFE6A8") * (1 - kc) ** 1.5 + hx("#F08A2C") * (1 - (1 - kc) ** 1.5)
        core = core * (0.84 + 0.14 * tex)
        fc = CA._sample_streak(st, np.clip(rad / 0.6, 0, 1), (ang + 0.10 * t) / (2 * math.pi) % 1.0)[:, None]
        core = core + fc * 0.30 * hx("#FFF2CC")
        inner = hx("#FFEFC4") * (0.92 + 0.08 * tex) * (1.0 - 0.18 * np.clip(rad / 0.19, 0, 1) ** 2)[:, None]
        # rock: warm brown, strata that follow the shells, grain
        k = np.clip((rad - 0.55) / 0.42, 0, 1)[:, None]
        grain = CA._sample_streak(rp, np.clip(rock, 0, 1), (ang + 0.06 * t) / (2 * math.pi) % 1.0)[:, None]
        mantle = (hx("#8A6A50") * (1 - 0.30 * k) + hx("#B8825A") * 0.30 * (1 - k) ** 2) \
            * (1.02 if phi0 == CUT[1] else 0.82) * (1 + 0.45 * tex + 0.14 * grain + 0.09 * np.sin(rock * 46.0 + 1.8 * tex[:, 0])[:, None])
        # sea: blue, deeper toward the rock, with slow flow streaks
        depth = np.clip((1.0 - e[i]) / np.maximum(1.0 - e[i] + rock - 1.0, 1e-4), 0, 1)[:, None]
        fs = CA._sample_streak(st, np.clip(e[i], 0, 1), (ang - 0.35 * t) / (2 * math.pi) % 1.0)[:, None]
        sea = (hx("#59B4EE") * (1 - depth) + hx("#1B5F9C") * depth) * (1 + 0.14 * tex) + fs * 0.45 * hx("#A8DAF8")
        colr = np.where((rad < 0.55)[:, None], core, mantle)
        colr = np.where((rad < 0.19)[:, None], inner, colr)
        ks = np.clip((rock - 1.0) * R * ss * 0.5 + 0.5, 0, 1)[:, None]
        colr = colr * (1 - ks) + sea * ks
        for r0, w, a in ((0.19, 0.006, 0.35), (0.55, 0.006, 0.40)):
            colr = colr + (np.exp(-((rad - r0) / w) ** 2) * a)[:, None] * hx("#F3EFE6")
        colr = colr + (np.exp(-((rock - 1.0) * R / 2.2) ** 2) * 0.45)[:, None] * hx("#F3EFE6")
        colr = colr * (1.0 - 0.45 * np.exp(-rr / 0.09))[:, None]                    # the crease where the faces meet
        colr = colr * (1.0 - 0.20 * np.clip((e[i] - 0.80) / 0.20, 0, 1))[:, None]
        colr = colr + (np.exp(-((1.0 - e[i]) * R / 2.6) ** 2) * 0.30)[:, None] * hx("#FFF2DC")     # the lip
        face_col[i] = np.clip(colr * (0.92 if phi0 == CUT[0] else 1.0), 0, 1)
        best[i] = tt[i]
    i = np.flatnonzero(np.isfinite(best))
    out[i, :3] = face_col[i]
    out[i, 3] = 1.0
    out = out.reshape(n, ss, n, ss, 4)
    pm = np.concatenate([out[..., :3] * out[..., 3:], out[..., 3:]], -1).mean(axis=(1, 3))
    pm[..., :3] /= np.maximum(pm[..., 3:], 1e-6)
    return Image.fromarray((np.clip(pm, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def face_pt(cx, cy, R, r, h, phi=CUT[1]):
    x, y, z = r * math.sin(phi), h, r * math.cos(phi)
    return (cx + R * x, cy - R * (y * math.cos(PITCH) - z * math.sin(PITCH)))


def dial(im, cx, cy, value, alpha):
    w = 640
    tile = CA._dial_rgba(w, value, alpha)
    lay = CA.section_layout(w)
    (dx, dy), r = lay["dial"], int(math.ceil(lay["dial_r"])) + 2
    box = (int(dx) - r, int(dy) - r, int(dx) + r, int(dy) + r)
    pad = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    src = (max(box[0], 0), max(box[1], 0), min(box[2], tile.width), min(box[3], tile.height))
    pad.paste(tile.crop(src), (src[0] - box[0], src[1] - box[1]))
    im.alpha_composite(pad, (cx - r, cy - r))
    T.text(im, (cx, cy + 128), "spin", 52, "Medium", alpha=alpha, anchor="ms")


def box_of(boxes, name, xy, s, px, weight="Medium", alpha=1.0, anchor="ls"):
    if alpha <= 0.02:
        return
    b = T.font(weight, px).getbbox(s, anchor=anchor)
    boxes[name] = (xy[0] + b[0], xy[1] + b[1], xy[0] + b[2], xy[1] + b[3])


def draw(canvas, f, boxes):
    t = f / FPS
    im = Image.fromarray(np.clip(canvas + 0.5, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    cx, cy, R = 880, 622, 368
    u = T.ramp((t - 1.2) / 4.0)                       # A: rock and sea round out together
    ra_a, rc_a = 1.02 - 0.065 * u, 0.86 + 0.095 * u
    A_state = (ra_a, rc_a, ra_a * 1.11, rc_a * 1.11)
    v = T.ramp((t - 6.3) / 2.2)                       # B: the rock keeps its bulge, the water goes toward the poles
    ra, rc = 1.02, 0.86
    B_state = (ra, rc, ra + 0.112 - 0.092 * v, rc + 0.095 + 0.085 * v)
    swap = T.ramp((t - 5.55) / 0.6)
    if swap <= 0.0 or swap >= 1.0:
        state = B_state if swap >= 1.0 else A_state
        g = cutaway(R, *state, 0.55 if swap >= 1.0 else 0.82, t)
    else:
        state = B_state if swap >= 0.5 else A_state
        g = Image.blend(cutaway(R, *A_state, 0.82, t), cutaway(R, *B_state, 0.55, t), swap)
    im.alpha_composite(g, (cx - g.width // 2, cy - g.height // 2))
    ra, rc, sa, sc = state
    words = "Case 2: a slow fade"
    face = T.font("Medium", 62 * T.S)

    def tag(d):
        S2 = T.S
        d.rounded_rectangle([111 * S2, 68 * S2, 137 * S2 + face.getlength(words) + 26 * S2, 149 * S2], radius=12 * S2,
                            fill=(26, 31, 43, 219), outline=(110, 122, 140, 255), width=2 * S2)
        d.text((137 * S2, 130 * S2), words, font=face, fill=T.INK + (255,), anchor="ls")
    T.put(im, tag, 1.0, halo=0)
    if swap < 1.0:
        dial(im, 250, 790, 1.0 - 0.92 * T.ramp(t / 5.1), 1.0 - swap)
    if swap > 0.0:
        dial(im, 250, 790, 1.0 - 0.95 * T.ramp((t - 6.2) / 0.9), swap)

    def text(name, xy, s, px, weight="Medium", colour=T.INK, alpha=1.0, anchor="ls"):
        T.text(im, xy, s, px, weight, colour, alpha, anchor)
        box_of(boxes, name, xy, s, px, weight, alpha, anchor)

    text("rock", face_pt(cx, cy, R, ra * 0.75, -0.30), "rock", 58, "SemiBold", anchor="mm")
    ang = math.radians(8.0)
    rr = 0.5 * (1.0 / math.hypot(math.cos(ang) / ra, math.sin(ang) / rc) + 1.0 / math.hypot(math.cos(ang) / sa, math.sin(ang) / sc))
    end = face_pt(cx, cy, R, rr * math.cos(ang), rr * math.sin(ang))
    T.put(im, lambda d: (T._line(d, [end, (1372, 648)], T.INK + (255,), 3), T._dot(d, end, 7, T.INK + (255,))), 1.0, halo=0.6)
    text("sea", (1388, 668), "sea", 60, "SemiBold")
    text("keeps", (1262, 410), "the rock keeps pace", 56, alpha=T.fade(t, 1.3, 0.4) * (1 - T.fade(t, 5.3, 0.35)))
    text("faster", (1262, 410), "a faster collapse", 56, alpha=T.fade(t, 5.95, 0.4))
    a3 = T.fade(t, 6.45, 0.4)
    if a3 > 0.003:
        for sgn in (1, -1):
            d0 = 16 + 9 * T.ramp((t - 6.45) / 2.4)
            pts = []
            for i in range(17):
                th = math.radians(sgn * (d0 + 40 * i / 16.0))
                m = 0.5 * (1.0 / math.hypot(math.cos(th) / ra, math.sin(th) / rc)
                           + 1.0 / math.hypot(math.cos(th) / sa, math.sin(th) / sc))
                pts.append(face_pt(cx, cy, R, m * math.cos(th), m * math.sin(th)))
            T.path_arrow(im, pts, T.INK, 9, 30, a3)
    a4 = T.fade(t, 7.6, 0.4)
    top, bot = face_pt(cx, cy, R, 0.04, sc), face_pt(cx, cy, R, 0.04, -sc)
    for k, ((px, py), ty) in enumerate(((top, max(top[1] - 16, 196)), (bot, min(bot[1] + 62, 1006)))):
        text(f"poles{k}", (px + 96, ty), "poles", 56, "SemiBold", alpha=a4)
        T.put(im, lambda d, px=px, py=py, ty=ty: T._line(d, [(px + 6, py), (px + 84, ty - 18)], T.INK + (255,), 3), a4, halo=0.6)
    text("schem", (1388, 900), "schematic,", 52, "Regular", T.NOTE)
    text("scale", (1388, 964), "not to scale", 52, "Regular", T.NOTE)
    canvas[...] = np.asarray(im.convert("RGB"), np.float32)
    if f < 8:
        canvas *= 0.28 + 0.72 * T.ramp(f / 8.0)


if __name__ == "__main__":
    sys.exit(run2.main(55, FRAMES, draw, sys.argv[1:], maps=LK.inputs(),
                       extra_code=(HERE / "look.py", EARTH / "master-v21a/lib.py", VECTOR / "cutaway.py")))
