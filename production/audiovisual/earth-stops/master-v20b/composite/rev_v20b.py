#!/usr/bin/env python3
"""V20 (maker b), diagram shots 35 38 39 41 44 47 48 55 60 62: re-rendered from their render source.  Maker's state.

Each shot keeps the recipe of its accepted build (rev_v10 -> rev_v11_vec / rev_v17 / rev_v18 changes, NASA night lights); no
earlier module or spec is edited.  V20 changes, and nothing else:
  all        every source / `schematic` / status note (role `credit`) at one size, Inter 48 px on the 1920 frame, colour #C8CFDA
  35         the V18-style lit, turning belt sphere (same nine unlabelled belts), a little larger; `schematic` as a status note
  39         the cut-away planet larger
  41         Venus and Mercury large lit spheres over their columns (true diameter ratio kept), one soft key light
  44 47 48   the Earth much larger; the Moon a plain shaded disc in place of a glowing white dot
  55         rock and sea shaded by one soft key light (a section drawing), no hard outlines; larger
  62         the Earth and Moon larger (true diameter ratio kept)
  38 60      note size and colour only
No word, figure, cue time or camera key changes.

    rev_v20b.py SHOT --out DIR | --stills DIR FRAME... | --check        (python -B)
"""
import contextlib
import json
import math
import multiprocessing
import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parents[1]
ROOT = EARTH.parents[2]
V18C = EARTH / "master-v18/composite"
V15C = EARTH / "master-v15/composite"
VEC = ROOT / "docs/media-studio/render/vector"
sys.path[:0] = [str(V18C), str(V15C), str(VEC)]

SHOTS = (35, 38, 39, 41, 44, 47, 48, 55, 60, 62)
NOTE = "#C8CFDA"
NOTE_PX = 48                                    # font size of every note, px on the 1920 frame
NIGHT = EARTH / "media/nasa-night-lights-2012/night_3840-v15.png"
import nasa_maps as NM                          # noqa: E402  (NASA-host maps only; no Commons input)


def fast_paths(P):
    """The same camera warp and map sampling through OpenCV (about 2.5 times faster; sub-pixel rounding differs)."""
    import cv2
    import finish as F
    import insets as I
    cv2.setNumThreads(1)

    def warp(img, cam):
        s, cx, cy = cam
        a = 1.0 / s
        c, f = cx - (P.W / 2) * a, cy - (P.H / 2) * a
        if abs(s - 1) < 1e-9 and abs(c) < 1e-9 and abs(f) < 1e-9:
            return img
        M = np.array([[a, 0, c + 0.5 * a - 0.5], [0, a, f + 0.5 * a - 0.5]], np.float64)
        out = cv2.warpAffine(img, M, (P.W, P.H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                             borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        return np.clip(out if out.ndim == img.ndim else out[..., None], 0, None)

    slow = I._bilinear

    def bilinear(img, u, v):
        h, w = img.shape[:2]
        if u.ndim != 2 or max(u.shape) >= 32000 or w >= 32000:
            return slow(img, u, v)
        x = np.mod(u * w - 0.5, w).astype(np.float32)
        y = np.clip(v * h - 0.5, 0, h - 1.001).astype(np.float32)
        ex = _WRAP.get(id(img))
        if ex is None:
            if len(_WRAP) > 6:
                _WRAP.clear()
            ex = _WRAP[id(img)] = (img, np.concatenate([img, img[:, :1]], axis=1))
        return cv2.remap(ex[1], x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    def blur(a, px):                  # finish.blur's Gaussian through OpenCV, on float (no 8-bit round trip)
        x = np.clip(a, 0, 1).astype(np.float32)
        k = 4 if px >= 8 else 1
        if k == 1:
            return cv2.GaussianBlur(x, (0, 0), float(px), borderType=cv2.BORDER_REPLICATE)
        h, w = x.shape[:2]
        low = cv2.resize(x, (w // k, h // k), interpolation=cv2.INTER_AREA)
        low = cv2.GaussianBlur(low, (0, 0), float(px) / k, borderType=cv2.BORDER_REPLICATE)
        return cv2.resize(low, (w, h), interpolation=cv2.INTER_LINEAR)
    F.warp, I._bilinear, F.blur = warp, bilinear, blur


_WRAP = {}


def guard_maps():
    """Fail closed: the renderer may open only the NASA-host maps."""
    import cutaway as CW
    import insets as I
    allowed = {str(v) for v in NM.FILES.values()} | {str(NIGHT)}
    maps, night, water = I._maps, I._night, CW._water

    def only(*paths):
        bad = [p for p in paths if str(p) not in allowed]
        if bad:
            raise SystemExit(f"REFUSED: map not from a NASA-host row: {bad}")
    I._maps = lambda m, c: (only(m, c), maps(m, c))[1]
    I._night = lambda p: (only(p), night(p))[1]
    CW._water = lambda p: (only(p), water(p))[1]


def build(n):
    """(V, P, recipe) with the accepted recipe of shot n and the V20 change on top."""
    import pictures as P
    P.CAP["credit"] = NOTE_PX * 0.727
    import rev_v10 as V
    if n in (60, 62):
        import rev_v11_vec              # noqa: F401  (wraps V.recipe: labels out from under the mark)
    import rev_v18_labels_diagrams as D
    import rev_v18_style_bodies as B
    import rollout as RO
    import rollout2 as R2
    V17 = D.V17
    V17.ST.install()
    import rev8 as R8
    R8.picture_35 = B.belts_picture
    base_params, under = V.params_v10, V.recipe

    def params_v20():
        params = base_params()
        day = {"map": str(NM.FILES["day"]), "map_sha256": V.sha(NM.FILES["day"]),
               "clouds": str(NM.FILES["cloud"]), "clouds_sha256": V.sha(NM.FILES["cloud"])}
        ins = {k: dict(v, **day) for k, v in params["insets"].items()}
        ins["earth_v2"].update(night=str(NIGHT), night_sha256=V.sha(NIGHT))
        params["insets"] = ins
        params["cutaway"] = dict(params["cutaway"], **day, water_mask=str(NM.FILES["water"]),
                                 water_mask_sha256=V.sha(NM.FILES["water"]))
        return params
    V.params_v10 = params_v20
    fast_paths(P)
    guard_maps()

    @contextlib.contextmanager
    def recipe(m):
        with under(m) as spec:
            keep = dict(RO.SCENES), dict(RO.PICTURES)
            try:
                if m in V17.SHOTS and m != 35:
                    V17.change(m, spec)
                if m in D.SHOTS:
                    D.change(m, spec)
                mine(m, spec, P, V, RO, R2, B)
                if m in (44, 47, 48):
                    tides(m, RO, R2)
                base = RO.SCENES[m]

                def scene(s, t):
                    pr, st = base(s, t)
                    out = []
                    for p in pr:
                        if p["k"] == "text" and p["key"] == "schematic" and m == 35:
                            p = dict(p, role="credit")
                        if p["k"] == "text" and p["role"] == "credit":
                            p = dict(p, colour=NOTE)
                        if p.get("name") != "minus-sign":            # V04 (the lone minus sign stays off, as in V19)
                            out.append(p)
                    if m == 60:                  # V04 (9609f033): the unnumbered stub under 0 goes; bars and dotted line stay
                        low = lambda p: max(y for _, y in p["pts"])
                        zero = next(low(p) for p in out if p.get("name") == "axis")
                        out = [p for p in out if not (p.get("name") in ("axis", "tick", "minor-tick") and low(p) > zero + 2)]
                    return out, st
                RO.SCENES[m] = scene
                yield spec
            finally:
                RO.SCENES.update(keep[0])
                RO.PICTURES.update(keep[1])
    V.recipe = recipe
    V.SHOTS = tuple(sorted(set(V.SHOTS) | set(SHOTS)))
    return V, P, recipe


# ------------------------------------------------------------------ one soft key light for every drawn body
def key_light():
    s = np.array([-0.62, 0.45, 0.64], np.float32)
    return s / np.linalg.norm(s)


def smooth(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


@lru_cache(maxsize=8)
def body(R: float, rgb: tuple, halo: tuple = None, halo_px: float = 0.0, seed: int = 0):
    """A plain lit sphere (no surface detail): soft terminator, faint limb darkening, optional soft rim. Straight-alpha RGBA."""
    ss = 3
    n = int(math.ceil(2 * (R + halo_px))) + 4
    N = n * ss
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x, y = (xx - c) / (R * ss), -(yy - c) / (R * ss)
    r = np.sqrt(x * x + y * y)
    z = np.sqrt(np.clip(1 - r * r, 0, 1))
    s = key_light()
    ndl = x * s[0] + y * s[1] + z * s[2]
    lit = smooth(-0.18, 0.55, ndl) * (0.35 + 0.65 * np.clip(ndl, 0, 1))
    col = np.array(rgb, np.float32) * ((0.035 + 1.02 * lit) * (0.80 + 0.20 * z))[..., None]
    edge = np.clip((1.0 - r) * R * ss + 0.5, 0, 1)
    a = edge
    if halo is not None:
        rim = (1 - z) ** 2.2 * smooth(-0.2, 0.6, ndl)
        col = col + np.array(halo, np.float32) * (rim * 0.55)[..., None]
        outer = np.exp(-np.clip(r - 1, 0, None) * R / (halo_px * 0.35)) * smooth(-0.2, 0.8, ndl / np.maximum(r, 1e-6)) * 0.5
        outer = np.where(r >= 1, outer, 0)
        col = np.where((r >= 1)[..., None], np.array(halo, np.float32), col)
        a = np.clip(edge + outer * (1 - edge), 0, 1)
    pm = np.concatenate([np.clip(col, 0, 1) * a[..., None], a[..., None]], -1).astype(np.float32)
    pm = pm.reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
    pm[..., :3] = np.where(pm[..., 3:] > 1e-6, pm[..., :3] / np.maximum(pm[..., 3:], 1e-6), 0)
    return pm


MOON = (0.74, 0.72, 0.69)


def moon_in_place_of_dot(RO, m, params_of, name="moon"):
    """The scene's glowing white dot becomes a shaded plain disc, painted on the picture at the dot's own place and alpha."""
    radius = {44: 46.0, 47: 46.0, 48: 36.0}[m]
    scene, picture = RO.SCENES[m], RO.PICTURES[m]
    seen = {}

    def s2(s, t):
        pr, st = scene(s, t)
        dot = [p for p in pr if p["k"] == "disc" and p.get("name") == name]
        st = dict(st, moon=(dot[0]["c"], dot[0]["alpha"]) if dot else None)
        return [p for p in pr if not (p["k"] == "disc" and p.get("name") == name)], st

    def p2(s, st, i, n, params, prev=None):
        pic = picture(s, st, i, n, params, prev)
        if st.get("moon") and st["moon"][1] > 0.003:
            (x, y), a = st["moon"]
            img = body(radius, MOON).copy()
            img[..., 3] *= a
            RO.paste(pic, img, x, y)
        return pic
    RO.SCENES[m], RO.PICTURES[m] = s2, p2


def tides(m, RO, R2):
    """Shots 44 47 48: the schematic's lines about twice as heavy, and the drawn bulge filled as lit water outside the globe."""
    import cv2
    scene, picture = RO.SCENES[m], RO.PICTURES[m]
    wide = {"bulges": 8.0, "moon-axis": 3.6, "orbit": 3.6, "moon-start": 3.6}

    def s2(s, t):
        pr, st = scene(s, t)
        water = None
        out = []
        for p in pr:
            if p.get("name") in wide:
                if p["name"] == "bulges":
                    water = (p["pts"], p["alpha"])
                p = dict(p, width=wide[p["name"]])
            out.append(p)
        return out, dict(st, water=water)

    def p2(s, st, i, n, params, prev=None):
        pic = picture(s, st, i, n, params, prev)
        if st.get("water") and st["water"][1] > 0.003:
            pts, a = st["water"]
            C, R = {44: (R2.E44, R2.R44), 47: (R2.E47, R2.R47), 48: (R2.E48, R2.R48)}[m]
            pts = np.asarray(pts, np.float64)
            mask = np.zeros(pic.shape[:2], np.uint8)
            cv2.fillPoly(mask, [np.round(pts * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
            x0, y0 = np.maximum(pts.min(0).astype(int) - 2, 0)
            x1, y1 = np.minimum(pts.max(0).astype(int) + 3, (pic.shape[1], pic.shape[0]))
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            dx, dy = (xx - C[0]) / R, -(yy - C[1]) / R
            outside = np.clip((np.sqrt(dx * dx + dy * dy) - 1.0) * R, 0, 1)
            k = key_light()
            lit = smooth(-1.0, 1.0, dx * k[0] + dy * k[1])[..., None]
            col = np.array((0.04, 0.11, 0.25), np.float32) * (1 - lit) + np.array((0.22, 0.52, 0.80), np.float32) * lit
            w = (mask[y0:y1, x0:x1].astype(np.float32) / 255.0 * outside * 0.85 * min(a / 0.9, 1.0))[..., None]
            pic[y0:y1, x0:x1] = pic[y0:y1, x0:x1] * (1 - w) + col * w
        return pic
    RO.SCENES[m], RO.PICTURES[m] = s2, p2


def place(RO, m, where):
    """Move the named texts: {key: (x or None, baseline)}."""
    scene = RO.SCENES[m]

    def moved(s, t):
        pr, st = scene(s, t)
        out = []
        for p in pr:
            if p["k"] == "text" and p["key"] in where:
                x, y = where[p["key"]]
                p = dict(p, xy=(p["xy"][0] if x is None else x, y))
            out.append(p)
        return out, st
    RO.SCENES[m] = moved


def mine(m, spec, P, V, RO, R2, B):
    if m == 35:
        RO.C35, RO.R35 = (500.0, 604.0), 318.0
        RO.PICTURES[35] = B.belts_picture
    elif m == 38:
        place(RO, 38, {"caption": (None, 910.0)})
    elif m == 39:
        RO.C39, RO.R39 = (1428.0, 452.0), 325.0
        RO.BX1_39 = 960.0
        place(RO, 39, {"schematic": (None, 836.0), "source": (None, 904.0)})
    elif m == 41:
        layout41(P, V, RO)
    elif m == 44:
        R2.E44, R2.R44, R2.MOON44 = (720.0, 545.0), 262.0, (1560.0, 545.0)
        place(RO, 44, {"notscale": (R2.E44[0], 918.0), "high": (1130.0, 250.0), "every": (1130.0, 332.0)})
        scene = RO.SCENES[44]

        def s44(s, t):                                   # the coast marker keeps V19's white and flare, a quarter larger
            pr, st = scene(s, t)                         # for the larger globe (clip review v20b: it was lost on a phone)
            return [dict(p, r=p["r"] * 1.25) if p.get("name") == "coast" else p for p in pr], st
        RO.SCENES[44] = s44
        moon_in_place_of_dot(RO, 44, None)
    elif m == 47:
        R2.E47, R2.R47 = (570.0, 540.0), 250.0
        R2.MOON47_0, R2.MOON47_1 = (1070.0, 540.0), (1190.0, 540.0)
        scene = RO.SCENES[47]

        def s47(s, t):
            pr, st = scene(s, t)
            out = []
            for p in pr:
                if p.get("name") == "moon-start":        # the empty ring where the Moon stood: the new disc's size
                    cx, cy = R2.MOON47_0
                    p = dict(p, pts=[(cx + (x - cx) * 2.0, cy + (y - cy) * 2.0) for x, y in p["pts"]])
                elif p.get("name") == "away-arrow":
                    (x0, y0), (x1, y1) = p["pts"]
                    p = dict(p, pts=[(x0 + 28, y0), (x1 + 28, y1)])
                elif p["k"] == "text" and p["key"] in ("rate", "notscale"):
                    p = dict(p, xy=(1100.0, {"rate": 384.0, "notscale": 460.0}[p["key"]]))
                elif p["k"] == "text" and p["key"] == "away":
                    p = dict(p, xy=(1150.0, 678.0))
                out.append(p)
            return out, st
        RO.SCENES[47] = s47
        moon_in_place_of_dot(RO, 47, None)
    elif m == 48:
        R2.E48, R2.R48, R2.RM48 = (1280.0, 575.0), 205.0, 340.0
        R2.WEDGE_R0, R2.WEDGE_RB, R2.WEDGE_R1 = 88.0, 254.0, 218.0
        R2.KEY48_RIGHT, R2.KEY48_BASE = 872.0, 590.0
        moon_in_place_of_dot(RO, 48, None)
    elif m == 55:
        layout55(P, RO, R2)
    elif m == 60:
        scene = RO.SCENES[60]

        def s60(s, t):                                   # the source note sits below the chart at its larger size
            pr, st = scene(s, t)
            low = iter((848.0, 906.0))
            return [dict(p, xy=(p["xy"][0], next(low))) if p["k"] == "text" and p["key"] == "source" else p for p in pr], st
        RO.SCENES[60] = s60
    elif m == 62:
        RO.E62, RO.R62 = (960.0, 525.0), 280.0
        RO.MOONR62 = 0.2725 * RO.R62
        RO.MOON62 = (1672.0, 372.0)


# ------------------------------------------------------------------ 41: two lit spheres over their columns
RV = 92.0
RM = RV * 4879.0 / 12104.0
DISC_Y = 290.0


def layout41(P, V, RO):
    scene = RO.SCENES[41]
    base = {"venus": 496.0, "mercury": 496.0, "turnsl": 610.0, "turnsr": 610.0, "d243": 750.0, "d59": 750.0,
            "nofield": 852.0, "afield": 852.0, "weaker": 922.0, "schematic": 922.0}

    def s41(s, t):
        pr, st = scene(s, t)
        out = []
        for p in pr:
            if p["k"] == "text" and p["key"] in base:
                p = dict(p, xy=(p["xy"][0], base[p["key"]]))
            elif p.get("name") == "divider":
                p = dict(p, pts=[(960.0, 190.0), (960.0, 912.0)])
            out.append(p)
        return out, st

    def p41(s, st, i, n, params, prev=None):
        pic = RO.G.view("G-space", params, i, n)
        for X, R, rgb, halo, a in ((480.0, RV, (0.90, 0.78, 0.55), (0.95, 0.86, 0.66), st["a_v"]),
                                   (1440.0, RM, (0.66, 0.64, 0.62), None, st["a_m"])):
            if a > 0.001:
                img = body(R, rgb, halo, 34.0 if halo else 0.0).copy()
                img[..., 3] *= a
                RO.paste(pic, img, X, DISC_Y)
        return pic
    RO.SCENES[41], RO.PICTURES[41] = s41, p41


# ------------------------------------------------------------------ 55: the section, shaded
def shaded_ellipse(P, pic, C, a, b, base, deep, alpha, rim=None):
    x0, x1 = max(0, int(C[0] - a - 30)), min(P.W, int(C[0] + a + 30))
    y0, y1 = max(0, int(C[1] - b - 30)), min(P.H, int(C[1] + b + 30))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = (xx - C[0]) / a, -(yy - C[1]) / b
    r = np.sqrt(dx * dx + dy * dy)
    z = np.sqrt(np.clip(1 - r * r, 0, 1))
    s = key_light()
    ndl = dx * s[0] + dy * s[1] + z * s[2]
    lit = smooth(-0.25, 0.95, ndl)[..., None]
    col = np.array(deep, np.float32) * (1 - lit) + np.array(base, np.float32) * lit
    edge = np.clip((1.0 - r) * min(a, b) + 0.5, 0.0, 1.0) * alpha
    if rim is not None:
        col = col + np.array(rim, np.float32) * (((1 - z) ** 2.0) * smooth(-0.3, 0.7, ndl) * 0.8)[..., None]
    col = np.clip(col, 0, 1)
    pic[y0:y1, x0:x1] = pic[y0:y1, x0:x1] * (1 - edge[..., None]) + col * edge[..., None]
    if rim is not None:                                    # a soft glow just outside the lit limb
        out = np.where(r >= 1.0, np.exp(-np.clip(r - 1, 0, None) * a / 9.0) * smooth(-0.2, 0.9, ndl / np.maximum(r, 1e-6)) * 0.35, 0)
        pic[y0:y1, x0:x1] = pic[y0:y1, x0:x1] * (1 - out[..., None]) + np.array(rim, np.float32) * out[..., None]


def layout55(P, RO, R2):
    R2.C55, R2.R55 = (960.0, 512.0), 286.0
    scene = RO.SCENES[55]
    cx = R2.C55[0]

    def s55(s, t):
        pr, st = scene(s, t)
        out = []
        for p in pr:
            if p.get("name") in ("sea-edge", "rock-edge"):
                continue
            if p["k"] == "text" and p["key"] == "caption":
                p = dict(p, xy=(cx, 912.0))
            out.append(p)
        return out, st

    def p55(s, st, i, n, params, prev=None):
        import limbparts as LP
        pic = RO.G.view("G-space", params, i, n)
        a_s, b_s = R2.axes55(st["fs"], R2.R55)
        a_r, b_r = R2.axes55(st["fr"], R2.R55 * R2.ROCK55)
        shaded_ellipse(P, pic, R2.C55, a_s, b_s, (0.34, 0.55, 0.78), (0.055, 0.12, 0.22), 1.0, rim=(0.55, 0.75, 0.95))
        shaded_ellipse(P, pic, R2.C55, a_r, b_r, (0.36, 0.34, 0.33), (0.085, 0.085, 0.10), 1.0)
        d = LP.spin_dial(200, st["dial"], 1.0).astype(np.float32) / 255.0
        RO.paste(pic, d, 330.0, 690.0)
        return pic
    RO.SCENES[55], RO.PICTURES[55] = s55, p55


# ------------------------------------------------------------------ rendering
_JOB = {}


def _one(i):
    j = _JOB
    return j["V"].frame(j["spec"], j["params"], i, j["vig"]).tobytes()


def main(argv):
    n = int(argv[0])
    if n not in SHOTS:
        sys.exit(f"rev_v20b: no change for shot {n}")
    V, P, recipe = build(n)
    F = V.F
    params = V.params_v10()
    with recipe(n) as spec:
        nf, enc = int(spec["frames"]), params["encode"]
        vig = F.vignette_mask(float(params["vignette"]["strength"]))
        if argv[1] == "--stills":
            from PIL import Image
            out = Path(argv[2])
            out.mkdir(parents=True, exist_ok=True)
            for i in map(int, argv[3:]):
                Image.fromarray(V.frame(spec, params, i, vig)).save(out / f"shot-{n:02d}-f{i:04d}.png")
            return 0
        errs = P.check(spec, params)
        if argv[1] == "--check":
            print(n, len(errs), errs[:6])
            return 0
        if errs:
            raise F.FinishError("; ".join(errs[:8]))
        out = Path(argv[2]).resolve()
        out.mkdir(parents=True, exist_ok=True)
        path = out / f"shot-{n:02d}-finished.mp4"
        _JOB.update(V=V, spec=spec, params=params, vig=vig)
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{P.W}x{P.H}", "-r",
                               str(P.FPS), "-i", "-", "-frames:v", str(nf), "-c:v", enc["codec"], "-preset", enc["preset"], "-crf",
                               str(enc["crf"]), *F.ENC_TAGS, "-pix_fmt", enc["pix_fmt"], "-r", str(P.FPS), "-movflags",
                               "+faststart", str(path)], stdin=subprocess.PIPE)
        with multiprocessing.get_context("fork").Pool(int(os.environ.get("REV_V20_WORKERS", "4"))) as pool:
            for b in pool.imap(_one, range(nf)):
                ff.stdin.write(b)
        ff.stdin.close()
        if ff.wait() != 0:
            raise F.FinishError("ffmpeg failed")
    code = {str(Path(x.__file__).resolve().relative_to(ROOT)): V.sha(x.__file__) for x in list(sys.modules.values())
            if getattr(x, "__file__", None) and any(Path(x.__file__).resolve().is_relative_to(d) for d in (VEC, V15C, V18C))}
    code[str(Path(__file__).resolve().relative_to(ROOT))] = V.sha(__file__)
    man = {"shot": n, "maps": {k: {"file": v.name, "sha256": V.sha(v), "from_row_sha256": NM.SOURCES[k]} for k, v in NM.FILES.items()},
           "clip": path.name, "clip_sha256": V.sha(path), "bytes": path.stat().st_size, "frames": nf, "fps": P.FPS,
           "size": [P.W, P.H], "encode": enc, "note_font_px": NOTE_PX, "note_colour": NOTE, "code": dict(sorted(code.items())),
           "state": "maker's build; not accepted"}
    (out / f"shot-{n:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(n, man["clip_sha256"], nf)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
