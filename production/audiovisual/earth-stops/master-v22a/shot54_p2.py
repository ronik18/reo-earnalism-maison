#!/usr/bin/env python3
"""Version 7 second pass (shot54_p2.py): shaded glyphs (P07); 'back to the rock' waits for the word 'back' and 'ground: stopped'
for 'ground' (LR-064); the arrow still grows from 13.05 s.

Shot 54, version 7 (lane A, contract row R-D4): the recap of case 1 on a globe large enough to count (radius 490 px, was 392),
on the left; the glyph strip, labels and arrows on the right.  Map, clouds, light, rim, strings, cues and 358 frames are those of
master-v21a/shots_recap.py, which is imported read only.

    shot54_p2.py --stills DIR F ...      (python -B)
    shot54_p2.py
"""
import math
import multiprocessing
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(HERE))
import lib as L                      # noqa: E402
import glyphs                        # noqa: E402
glyphs.patch(L)
sys.path.append(str(E / "master-v21a"))
import shots_recap as S              # noqa: E402  (read only)

NF, FPS = 358, L.FPS
CX, CY, R = 545, 572, 490
K = R / 392.0
X0 = 1092


@lru_cache(maxsize=1)
def sky():
    """The composite shots' near-black sky with the same faint stars, in place of the navy wash: against navy the R-D4 tool
    finds no limb at all."""
    yy, xx = np.mgrid[0:1080, 0:1920].astype(np.float32)
    d = np.sqrt(((xx - 900) / 1300) ** 2 + ((yy - 620) / 850) ** 2)
    base = np.array([0, 1, 3], np.float32) * np.clip(1 - d, 0, 1)[..., None] + np.array([1, 2, 5], np.float32)
    rng = np.random.default_rng(54)
    for _ in range(240):
        x, y, b = rng.integers(2, 1918), rng.integers(2, 1078), rng.uniform(25, 110)
        base[y:y + 2, x:x + 2] += b
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


@lru_cache(maxsize=1)
def geometry(pitch=14.0, lon0=12.0, ss=2):
    """Everything of S.globe that does not change with the cloud's drift."""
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
    day, _ = S.maps()
    base = S.sample(day, lon, lat) ** 2.2
    base = base * np.array([1.12, 1.12, 1.18], np.float32) + np.array([0.002, 0.004, 0.012], np.float32)
    r = np.sqrt(r2)
    glow = np.exp(-np.clip(r - 1.0, 0, None) / 0.012) * (r > 1.0)
    side = np.clip((x * S.SUN[0] + y * S.SUN[1]) / np.maximum(r, 1e-6) * 0.9 + 0.55, 0.08, 1)
    out = np.zeros((N, N, 4), np.float32)
    out[..., :3] = np.array([0.20, 0.44, 0.86], np.float32)
    out[..., 3] = glow * side * 0.75
    out[m, 3] = 1.0
    return n, out, m, nv, lon, lat, base


def globe(cloud_shift):
    n, out, m, nv, lon, lat, base = geometry()
    _, cov = S.maps()
    c = S.sample(cov, lon - cloud_shift, lat)[..., None] * 0.92
    col = S.haze(S.shade(base * (1 - c) + 0.74 * c, nv), nv)
    out = out.copy()
    out[m, :3] = S.to_srgb(col)
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA").resize((n, n), Image.LANCZOS)


def shot54(f):
    t = f / FPS
    im = sky().copy()
    g = globe(0.9 * t)                                      # clouds drift east over the stopped ground
    im.alpha_composite(g, (CX - g.width // 2, CY - g.height // 2))
    L.case_tag(im)

    a_fly = L.fade(t, 2.2, 0.5)                             # the air and sea still moving east, over the globe
    for dy, dlon in ((-232, -50), (-96, -8)):
        u = dlon + 4.5 * (t - 2.2)
        if a_fly > 0.003:
            pts = [(CX + R * 0.86 * math.sin(math.radians(u + i)),
                    CY + dy * K + 70 * K * math.cos(math.radians(u + i)) * 0.55) for i in range(0, 25, 3)]
            L.path_arrow(im, pts, L.BRIGHT, 10, 34, a_fly)

    L.text(im, (X0, 258), "ground: stopped", 72, "SemiBold", alpha=L.fade(t, 0.95, 0.3))
    a_i = L.fade(t, 2.0, 0.5)
    slide = 9.0 * max(0.0, t - 2.0)                         # one speed for all three
    base = 516
    if a_i > 0.003:
        L.ground_line(im, X0, 1832, base, a_i)
        L.car(im, X0 + 116 + slide, base - 3, 0.92, a_i, 5)
        L.boulder(im, X0 + 352 + slide, base - 3, 0.82, a_i, 5)
        L.person(im, X0 + 556 + slide, base - 3, 0.84, a_i, 5)
        a_ar = L.fade(t, 3.6, 0.4)
        for x in (116, 352, 556):
            L.arrow(im, (X0 + x - 58 + slide, 296), (X0 + x + 58 + slide, 296), L.SKY, 8, 27, a_ar)
    L.text(im, (X0, 672), "1,674 km/h", 128, "Bold", L.BRIGHT, alpha=L.fade(t, 5.5, 0.5))

    for word, y, col, t0 in (("air", 758, L.SKY, 11.15), ("sea", 838, L.GREY, 11.8), ("core", 918, L.AMBER, 12.3)):
        a = L.fade(t, t0, 0.35)
        if a > 0.003:
            L.arrow(im, (X0 + 4, y), (X0 + 424, y), col, 9, 30, a)
            L.text(im, (X0 + 450, y + 18), word, 56, "SemiBold", col, alpha=a)

    a = L.fade(t, 13.05, 0.3)                               # some of it passes back to the rock
    if a > 0.003:
        u = L.ramp((t - 13.05) / 1.4)
        pts = [S.equator_pt(CX, CY, R, -46 + (8 + 72 * u) * i / 40.0) for i in range(41)]
        L.path_arrow(im, pts, L.INK, 14, 50, a, halo=1.0)
        aw = L.fade(t, 13.6, 0.25)
        L.scrim(im, (CX - 250, CY + 190, CX + 250, CY + 274), 0.55 * aw, 40)
        L.text(im, (CX, CY + 252), "back to the rock", 60, "SemiBold", alpha=aw, anchor="ms")
    return im


def _rgb(f):
    return shot54(f).convert("RGB")


def main(argv):
    if argv[:1] == ["--stills"]:
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        for f in map(int, argv[2:]):
            _rgb(f).save(out / f"shot-54-f{f:04d}-new.png")
        return
    geometry()                                              # built once, shared by the forked workers
    sky()
    with multiprocessing.get_context("fork").Pool(3) as pool:
        L.encode(54, NF, pool.imap(_rgb, range(NF), chunksize=2), [HERE / "shot54_p2.py", HERE / "lib.py", HERE / "glyphs.py", E / "master-v21a/shots_recap.py"],
                 {"source": "day map (NASA-derived) and NASA cloud cover, the v20a diagram inputs; marks code-made",
                  "maps": {S.DAY[0].name: S.DAY[1], S.COVER[0].name: S.COVER[1]}, "globe_radius_px": R})


if __name__ == "__main__":
    main(sys.argv[1:])
