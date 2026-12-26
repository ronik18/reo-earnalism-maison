#!/usr/bin/env python3
"""Shots 54 and 55, version 6: the recap on a real globe (NASA-derived day map and NASA cloud cover), line icons, and a
schematic cut-away for rock and sea.

    shots_recap.py N [--stills DIR F ...]          (python -B)
"""
import hashlib
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.dont_write_bytecode = True
import lib as L                                  # noqa: E402

E = L.E
MAPS = E / "media/diagram-master-v20a/inputs"      # read only: the two NASA-host derived files the v20a diagrams use
DAY = (MAPS / "day-3840-from-derived-day-8192-jun-ice-v2.png", "d12a3da7ba3e310a4059820fe864e9c8a37d1f58258be197754b0309d54bd7f0")
COVER = (MAPS / "cover-2048-from-nasa-cloud-2048.png", "67f95cb1850b2e4e66f5f619cdaa10b939b2f90dbd50be798a226c883c92294c")
W, H, FPS = L.W, L.H, L.FPS
FRAMES = {54: 358, 55: 216}
SUN = np.array([-0.55, 0.32, 0.77]) / np.linalg.norm([-0.55, 0.32, 0.77])


def _load(path, want, mode):
    if not hashlib.sha256(path.read_bytes()).hexdigest().startswith(want):
        raise SystemExit(f"REFUSED: {path.name} is not the recorded file")
    return np.asarray(Image.open(path).convert(mode), np.float32) / 255.0


@lru_cache(maxsize=1)
def maps():
    return _load(*DAY, "RGB"), _load(*COVER, "L")


def sample(a, lon, lat):
    h, w = a.shape[:2]
    x = ((lon + 180.0) / 360.0 * w - 0.5) % w
    y = np.clip((90.0 - lat) / 180.0 * h - 0.5, 0, h - 1.001)
    x0, y0 = x.astype(np.int32) % w, y.astype(np.int32)
    fx, fy = x - np.floor(x), y - y0
    x1, y1 = (x0 + 1) % w, y0 + 1
    if a.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy


@lru_cache(maxsize=1)
def backdrop():
    """Black to deep navy with a few faint points, as the diagram clips stand on."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - 900) / 1300) ** 2 + ((yy - 620) / 850) ** 2)
    base = np.array([9, 15, 30], np.float32) * np.clip(1 - d, 0, 1)[..., None] + np.array([2, 4, 9], np.float32)
    rng = np.random.default_rng(54)
    for _ in range(240):
        x, y, b = rng.integers(2, W - 2), rng.integers(2, H - 2), rng.uniform(25, 110)
        base[y:y + 2, x:x + 2] += b
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def shade(rgb_lin, n):
    ndl = n @ SUN
    k = np.clip((ndl + 0.20) / 1.15, 0, 1)
    light = 0.035 + 1.20 * k ** 1.35
    return rgb_lin * light[..., None]


def haze(col, n):
    """A thin blue air at the limb, brighter on the day side."""
    edge = np.clip(1 - np.abs(n[..., 2]), 0, 1) ** 2.6
    day = np.clip(n @ SUN + 0.35, 0, 1)
    a = (edge * (0.25 + 0.75 * day) * 0.9)[..., None]
    return col * (1 - a) + np.array([0.11, 0.27, 0.62], np.float32) * a


def to_srgb(lin):
    return np.clip(lin, 0, 1) ** (1 / 2.2)


def ground(lon, lat, cloud_shift):
    """Linear colour of the stopped ground with the cloud layer moved east by cloud_shift degrees."""
    day, cov = maps()
    base = sample(day, lon, lat) ** 2.2
    base = base * np.array([1.12, 1.12, 1.18], np.float32) + np.array([0.002, 0.004, 0.012], np.float32)
    c = sample(cov, lon - cloud_shift, lat)[..., None] * 0.92
    return base * (1 - c) + 0.74 * c


def globe(R, cloud_shift, lon0=12.0, pitch=14.0, ss=2):
    """RGBA of the whole lit globe of radius R px (with its air rim), centred in a square tile."""
    n = int(2 * R * 1.05)
    N = n * ss
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x, y = (xx - c) / (R * ss), -(yy - c) / (R * ss)
    r2 = x * x + y * y
    m = r2 <= 1.0
    z = np.sqrt(np.clip(1 - r2[m], 0, 1))
    nv = np.stack([x[m], y[m], z], 1)
    p = math.radians(pitch)
    gy = nv[:, 1] * math.cos(p) + nv[:, 2] * math.sin(p)
    gz = -nv[:, 1] * math.sin(p) + nv[:, 2] * math.cos(p)
    lat = np.degrees(np.arcsin(np.clip(gy, -1, 1)))
    lon = lon0 + np.degrees(np.arctan2(nv[:, 0], gz))
    col = haze(shade(ground(lon, lat, cloud_shift), nv), nv)
    out = np.zeros((N, N, 4), np.float32)
    r = np.sqrt(r2)
    glow = np.exp(-np.clip(r - 1.0, 0, None) / 0.012) * (r > 1.0)
    side = np.clip((x * SUN[0] + y * SUN[1]) / np.maximum(r, 1e-6) * 0.9 + 0.55, 0.08, 1)
    out[..., :3] = np.array([0.20, 0.44, 0.86], np.float32) ** 1.0
    out[..., 3] = glow * side * 0.75
    out[m, :3] = to_srgb(col)
    out[m, 3] = 1.0
    im = Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")
    return im.resize((n, n), Image.LANCZOS)


def equator_pt(cx, cy, R, dlon, pitch=14.0):
    """Screen place of the equator point dlon degrees east of the globe's middle meridian."""
    p, a = math.radians(pitch), math.radians(dlon)
    X, Z = math.sin(a), math.cos(a)
    return (cx + R * X, cy + R * Z * math.sin(p))


# ------------------------------------------------------------------ shot 54: case 1 again
def shot54(f):
    t = f / FPS
    im = backdrop().copy()
    cx, cy, R = 530, 612, 392
    g = globe(R, 0.9 * t)                                   # clouds drift east over the stopped ground
    im.alpha_composite(g, (cx - g.width // 2, cy - g.height // 2))
    L.case_tag(im)

    # the air and sea still moving east, over the globe
    a_fly = L.fade(t, 2.2, 0.5)
    for k, (dy, dlon) in enumerate(((-232, -50), (-96, -8))):
        u = dlon + 4.5 * (t - 2.2)
        if a_fly > 0.003:
            pts = [(cx + R * 0.86 * math.sin(math.radians(u + i)), cy + dy + 70 * math.cos(math.radians(u + i)) * 0.55)
                   for i in range(0, 25, 3)]
            L.path_arrow(im, pts, L.BRIGHT, 9, 30, a_fly)

    x0 = 1042
    L.text(im, (x0, 258), "ground: stopped", 72, "SemiBold", alpha=L.fade(t, 0.5, 0.4))
    a_i = L.fade(t, 2.0, 0.5)
    slide = 9.0 * max(0.0, t - 2.0)                         # one speed for all three
    base = 516
    if a_i > 0.003:
        L.ground_line(im, x0, 1808, base, a_i)
        L.car(im, x0 + 122 + slide, base - 3, 0.92, a_i, 5)
        L.boulder(im, x0 + 364 + slide, base - 3, 0.82, a_i, 5)
        L.person(im, x0 + 556 + slide, base - 3, 0.84, a_i, 5)
        a_ar = L.fade(t, 3.6, 0.4)
        for x in (122, 364, 556):
            L.arrow(im, (x0 + x - 58 + slide, 296), (x0 + x + 58 + slide, 296), L.SKY, 8, 27, a_ar)
    L.text(im, (x0, 672), "1,674 km/h", 128, "Bold", L.BRIGHT, alpha=L.fade(t, 5.5, 0.5))

    for word, y, col, t0 in (("air", 758, L.SKY, 11.15), ("sea", 838, L.GREY, 11.8), ("core", 918, L.AMBER, 12.3)):
        a = L.fade(t, t0, 0.35)
        if a > 0.003:
            grow = 1.0
            L.arrow(im, (x0 + 4, y), (x0 + 4 + 420 * grow, y), col, 9, 30, a)
            L.text(im, (x0 + 450, y + 18), word, 56, "SemiBold", col, alpha=a)

    # some of it passes back to the rock: an east arrow grows along the stopped ground
    a = L.fade(t, 13.05, 0.3)
    if a > 0.003:
        u = L.ramp((t - 13.05) / 1.4)
        pts = [equator_pt(cx, cy, R, -46 + (8 + 72 * u) * i / 40.0) for i in range(41)]
        L.path_arrow(im, pts, L.INK, 13, 46, a, halo=1.0)
        L.scrim(im, (cx - 230, cy + 152, cx + 230, cy + 232), 0.55 * a, 40)
        L.text(im, (cx, cy + 212), "back to the rock", 56, "SemiBold", alpha=a, anchor="ms")
    return im


# ------------------------------------------------------------------ shot 55: case 2 again, a cut-away of a real globe
CUT = (math.radians(-38.0), math.radians(52.0))
PITCH55 = math.radians(20.0)


def noise(x, y, seed):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - xi, y - yi

    def h(a, b):
        v = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453
        return (v - np.floor(v)).astype(np.float32)
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return (h(xi, yi) * (1 - fx) + h(xi + 1, yi) * fx) * (1 - fy) + (h(xi, yi + 1) * (1 - fx) + h(xi + 1, yi + 1) * fx) * fy


def cutaway(R, ra, rc, sa, sc, dim, ss=2):
    """Orthographic view of a globe with a wedge removed.  ra, rc: rock equatorial and polar radius; sa, sc: sea's outer
    radius; all in units of R.  The outer face carries today's map (dimmed by `dim`); the two cut faces are schematic."""
    n = int(2 * R * 1.18)
    N = n * ss
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    vx, vy = ((xx - c) / (R * ss)).ravel(), (-(yy - c) / (R * ss)).ravel()
    cp, sp = math.cos(PITCH55), math.sin(PITCH55)
    # globe frame: ray origin at view depth 4, direction -z (view), both turned by the pitch
    o = np.stack([vx, vy * cp + 4 * sp, -vy * sp + 4 * cp], 1).astype(np.float32)
    d = np.array([0.0, -sp, -cp], np.float32)
    S = np.array([1 / sa, 1 / sc, 1 / sa], np.float32)
    oo, dd = o * S, d * S
    A, B = float(dd @ dd), oo @ dd
    C = (oo * oo).sum(1) - 1.0
    disc = B * B - A * C
    hit = disc > 0
    t_in = (-B - np.sqrt(np.maximum(disc, 0))) / A
    out = np.zeros((N * N, 4), np.float32)

    def wedge(p):
        phi = np.arctan2(p[:, 0], p[:, 2])
        return (phi > CUT[0]) & (phi < CUT[1])

    p = o + d * t_in[:, None]
    outer = hit & ~wedge(p)
    idx = np.flatnonzero(outer)
    q = p[idx]
    nrm = q * (S * S)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    view_n = np.stack([nrm[:, 0], nrm[:, 1] * cp - nrm[:, 2] * sp, nrm[:, 1] * sp + nrm[:, 2] * cp], 1)
    u = q * S
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    lat = np.degrees(np.arcsin(np.clip(u[:, 1], -1, 1)))
    lon = 20.0 + np.degrees(np.arctan2(u[:, 0], u[:, 2]))
    col = haze(shade(ground(lon, lat, 0.0), view_n), view_n) * dim
    out[idx, :3] = to_srgb(col)
    out[idx, 3] = 1.0

    best = np.full(N * N, np.inf, np.float32)
    face_col = np.zeros((N * N, 3), np.float32)
    inside_wedge = hit & wedge(p)
    for phi, sign in ((CUT[0], 1.0), (CUT[1], -1.0)):
        nrm = np.array([math.cos(phi), 0.0, -math.sin(phi)], np.float32) * sign     # out of the solid, into the wedge
        den = float(nrm @ d)
        if abs(den) < 1e-6:
            continue
        t = -(o @ nrm) / den
        q = o + d * t[:, None]
        r = q[:, 0] * math.sin(phi) + q[:, 2] * math.cos(phi)                       # distance from the axis
        h = q[:, 1]
        e = np.sqrt((r / sa) ** 2 + (h / sc) ** 2)
        ok = inside_wedge & (r >= 0) & (e <= 1.0) & (t < best)
        i = np.flatnonzero(ok)
        rr, hh = r[i], h[i]
        rock = np.sqrt((rr / ra) ** 2 + (hh / rc) ** 2)
        rad = np.sqrt(rr * rr + hh * hh)
        ang = np.arctan2(hh, rr)
        grain = noise(rr * 26, hh * 26, 3) * 0.6 + noise(rr * 70, hh * 70, 9) * 0.4
        flow = noise(rock * 17 + noise(ang * 4, rock * 3, 5) * 2.2, ang * 5, 11)
        mantle = np.array([124, 72, 50], np.float32) * (1.12 - 0.42 * (1 - rock))[:, None]
        mantle = mantle * (0.84 + 0.20 * grain + 0.14 * flow)[:, None]
        core = np.array([222, 130, 44], np.float32) * (0.92 + 0.22 * flow)[:, None]
        inner = np.array([250, 205, 108], np.float32) * (0.96 + 0.08 * grain)[:, None]
        colr = np.where((rad < 0.55)[:, None], core, mantle)
        colr = np.where((rad < 0.20)[:, None], inner, colr)
        depth = np.clip((1.0 - e[i]) / np.maximum(1.0 - e[i] + rock - 1.0, 1e-4), 0, 1)
        sea = (np.array([120, 204, 252], np.float32) * (1 - depth)[:, None] + np.array([30, 106, 196], np.float32) * depth[:, None])
        sea = sea * (0.93 + 0.14 * noise(rr * 14, hh * 44, 21))[:, None]
        k = np.clip((rock - 1.0) * R * ss * 0.5 + 0.5, 0, 1)[:, None]
        colr = colr * (1 - k) + sea * k
        shade_face = 0.80 if phi == CUT[0] else 1.0
        seam = np.clip(0.55 + rr / 0.14, 0.74, 1.0)
        face_col[i] = colr / 255.0 * (shade_face * seam)[:, None]
        best[i] = t[i]
    i = np.flatnonzero(np.isfinite(best))
    out[i, :3] = face_col[i]
    out[i, 3] = 1.0
    im = Image.fromarray((np.clip(out.reshape(N, N, 4), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    return im.resize((n, n), Image.LANCZOS)


def face_pt(cx, cy, R, r, h, phi=CUT[1]):
    """Screen place of the point at axis distance r and height h on a cut face."""
    x, y, z = r * math.sin(phi), h, r * math.cos(phi)
    return (cx + R * x, cy - R * (y * math.cos(PITCH55) - z * math.sin(PITCH55)))


def dial(im, cx, cy, value, alpha):
    def draw(d):
        S2 = L.S
        box = [(cx - 62) * S2, (cy - 62) * S2, (cx + 62) * S2, (cy + 62) * S2]
        d.arc(box, 135, 405, fill=(70, 84, 106, 255), width=12 * S2)
        d.arc(box, 135, 135 + 270 * value, fill=L.SKY + (255,), width=12 * S2)
        a = math.radians(135 + 270 * value)
        L._line(d, [(cx, cy), (cx + 44 * math.cos(a), cy + 44 * math.sin(a))], L.INK + (255,), 6)
        L._dot(d, (cx, cy), 9, L.INK + (255,))
    L.put(im, draw, alpha, halo=0)
    L.text(im, (cx, cy + 112), "spin", 52, "Medium", alpha=alpha, anchor="ms")


def shot55(f):
    t = f / FPS
    im = backdrop().copy()
    cx, cy, R = 880, 622, 368
    # A: slow enough for the rock to keep pace: rock and sea round out together
    u = L.ramp((t - 1.2) / 4.0)
    ra_a, rc_a = 1.02 - 0.065 * u, 0.86 + 0.095 * u
    A_state = (ra_a, rc_a, ra_a * 1.11, rc_a * 1.11)
    # B: a faster collapse: the rock keeps its bulge, the water goes toward the poles
    v = L.ramp((t - 6.3) / 2.2)
    ra, rc = 1.02, 0.86
    B_state = (ra, rc, ra + 0.112 - 0.092 * v, rc + 0.095 + 0.085 * v)     # ends round: never higher at the poles
    swap = L.ramp((t - 5.55) / 0.6)
    # the second case is a new case: a dissolve between the two pictures, so the round rock is never seen to bulge again
    if swap <= 0.0 or swap >= 1.0:
        state = B_state if swap >= 1.0 else A_state
        g = cutaway(R, *state, dim=0.48 if swap >= 1.0 else 0.78)
    else:
        state = B_state if swap >= 0.5 else A_state
        g = Image.blend(cutaway(R, *A_state, dim=0.78), cutaway(R, *B_state, dim=0.48), swap)
    im.alpha_composite(g, (cx - g.width // 2, cy - g.height // 2))
    ra, rc, sa, sc = state
    words = "Case 2: a slow fade"                    # lib.case_tag's box, sized to these words
    face = L.font("Medium", 62 * L.S)

    def tag(d):
        S2 = L.S
        d.rounded_rectangle([111 * S2, 68 * S2, 137 * S2 + face.getlength(words) + 26 * S2, 149 * S2], radius=12 * S2,
                            fill=(26, 31, 43, 219), outline=(110, 122, 140, 255), width=2 * S2)
        d.text((137 * S2, 130 * S2), words, font=face, fill=L.INK + (255,), anchor="ls")
    L.put(im, tag, 1.0, halo=0)

    if swap < 1.0:
        dial(im, 250, 800, 1.0 - 0.92 * L.ramp(t / 5.1), 1.0 - swap)
    if swap > 0.0:
        dial(im, 250, 800, 1.0 - 0.95 * L.ramp((t - 6.2) / 0.9), swap)

    L.text(im, face_pt(cx, cy, R, ra * 0.75, -0.30), "rock", 58, "SemiBold", anchor="mm")
    # "sea": a leader to the band on the right-hand cut face
    ang = math.radians(8.0)
    rr = 0.5 * (1.0 / math.hypot(math.cos(ang) / ra, math.sin(ang) / rc) + 1.0 / math.hypot(math.cos(ang) / sa, math.sin(ang) / sc))
    end = face_pt(cx, cy, R, rr * math.cos(ang), rr * math.sin(ang))
    L.put(im, lambda d: (L._line(d, [end, (1372, 648)], L.INK + (255,), 3), L._dot(d, end, 7, L.INK + (255,))), 1.0, halo=0.6)
    L.text(im, (1388, 668), "sea", 60, "SemiBold")

    a1 = L.fade(t, 1.3, 0.4) * (1 - L.fade(t, 5.3, 0.35))
    L.text(im, (1340, 410), "the rock keeps pace", 56, "Medium", alpha=a1)
    a2 = L.fade(t, 5.95, 0.4)
    L.text(im, (1340, 410), "a faster collapse", 56, "Medium", alpha=a2)

    # water moving from the equator toward both poles, inside the cut face only
    a3 = L.fade(t, 6.45, 0.4)
    if a3 > 0.003:
        for sgn in (1, -1):
            d0 = 16 + 9 * L.ramp((t - 6.45) / 2.4)
            pts = []
            for i in range(17):
                th = math.radians(sgn * (d0 + 40 * i / 16.0))
                m = 0.5 * (1.0 / math.hypot(math.cos(th) / ra, math.sin(th) / rc)
                           + 1.0 / math.hypot(math.cos(th) / sa, math.sin(th) / sc))
                pts.append(face_pt(cx, cy, R, m * math.cos(th), m * math.sin(th)))
            L.path_arrow(im, pts, L.INK, 9, 30, a3)
    a4 = L.fade(t, 7.6, 0.4)
    top, bot = face_pt(cx, cy, R, 0.04, sc), face_pt(cx, cy, R, 0.04, -sc)
    for (px, py), ty in ((top, max(top[1] - 16, 196)), (bot, min(bot[1] + 62, 1006))):
        L.text(im, (px + 96, ty), "poles", 56, "SemiBold", alpha=a4)
        L.put(im, lambda d, px=px, py=py, ty=ty: L._line(d, [(px + 6, py), (px + 84, ty - 18)], L.INK + (255,), 3), a4, halo=0.6)

    L.text(im, (1388, 900), "schematic,", 48, "Regular", L.NOTE)
    L.text(im, (1388, 958), "not to scale", 48, "Regular", L.NOTE)
    return im


SHOTS = {54: shot54, 55: shot55}


def main(argv):
    n = int(argv[0])
    fn = SHOTS[n]
    if argv[1:2] == ["--stills"]:
        out = Path(argv[2])
        out.mkdir(parents=True, exist_ok=True)
        for f in map(int, argv[3:]):
            fn(f).convert("RGB").save(out / f"s{n:02d}-{f:04d}.png")
        return
    here = Path(__file__).resolve().parent
    L.encode(n, FRAMES[n], (fn(f) for f in range(FRAMES[n])), [here / "shots_recap.py", here / "lib.py"],
             {"source": "day map (NASA-derived) and NASA cloud cover, the v20a diagram inputs; interior and sea schematic, code-made",
              "maps": {DAY[0].name: DAY[1], COVER[0].name: COVER[1]}})


if __name__ == "__main__":
    main(sys.argv[1:])
