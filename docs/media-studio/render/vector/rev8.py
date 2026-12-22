#!/usr/bin/env python3
"""FV-1 whole-film fixes for diagram shots 33, 35, 39 and 41 (review fv1-full-master-review-b74621fb40b5.md). Maker's state.
The earlier builds, their specs and rollout.py are not edited: this module replaces the scene or picture of one shot in process.

  rev8.py N --out DIR | N --stills DIR --frame F [F ...] | N --check
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pictures as P      # noqa: E402
import rollout as RO      # noqa: E402
import rollout2 as R2     # noqa: E402
import spec as S          # noqa: E402
import grounds as G       # noqa: E402

T, L, D, fade, fadet, hs = RO.T, RO.L, RO.D, RO.fade, R2.fadet, RO.hs
INK, INK2 = RO.INK, RO.INK2


# 33: the single cell is drawn when the textbook picture is named (was: at `flow`), so the planet is not bare for 6 s
def scene_33(spec, t):
    c = P.cues(spec)
    early = copy.deepcopy(spec)
    for q in early["cues"]:
        if q["action"] == "loop":
            q["t"] = c["textbook_label"]
    pr, st = _orig[33](early, t)
    pr = [p for p in pr if p.get("name") != "bead"]
    paths = RO.cell_paths(RO.C33, RO.RLO33, RO.RHI33)
    a_b = hs((t - c["loop"]) / 0.5)                       # the movement still starts on `flow`
    if a_b > 0:
        for kk in range(3):
            q = RO.path_point(paths, ((t - c["loop"]) * 0.45 + kk * 4.0 / 3.0) % 4.0)
            pr.append(D(q, 9, INK, a_b, glow=0.9, name="bead"))
    return pr, st


# 35: the contract's `plain disc` of nine unlabelled equal bands, in place of tints over the textured Earth (read as a fault)
@lru_cache(maxsize=32)
def plain_banded(R: int, dim_q: int) -> np.ndarray:
    dim = dim_q / 20.0
    ss = 3
    n = 2 * R + 8
    N = n * ss
    cc = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x, y = (xx - cc) / (R * ss), -(yy - cc) / (R * ss)
    r = np.sqrt(x * x + y * y)
    z = np.sqrt(np.clip(1 - r * r, 0, 1))
    u = (np.clip(y, -0.9999, 0.9999) + 1.0) * 4.5
    even = (np.floor(u).astype(np.int32) % 2 == 0)[..., None]
    a, b = np.array([0.40, 0.56, 0.74], np.float32), np.array([0.19, 0.29, 0.43], np.float32)
    mid = (a + b) / 2
    col = mid + (np.where(even, a, b) - mid) * (0.35 + 0.65 * dim)
    shade = 0.55 + 0.45 * np.clip(x * -0.35 + y * 0.30 + z * 0.89, 0, 1)          # soft form light, no terminator
    col = col * shade[..., None]
    du = np.abs(u - np.round(u)) / 4.5 * R                                          # px to the nearest band edge
    line = np.clip(1.6 - du, 0, 1) * ((np.round(u) > 0) & (np.round(u) < 9))
    col = col + (np.array([0.80, 0.87, 0.95], np.float32) - col) * (line * (0.35 + 0.35 * dim))[..., None]
    rim = np.clip(1 - (1 - r) * R / 2.5, 0, 1)
    col = col + (np.array([0.62, 0.72, 0.86], np.float32) - col) * (rim * 0.8)[..., None]
    al = np.clip((1.0 - r) * R * ss / ss + 0.5, 0, 1)
    pm = np.concatenate([col * al[..., None], al[..., None]], -1).reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
    pm[..., :3] = np.where(pm[..., 3:] > 1e-6, pm[..., :3] / np.maximum(pm[..., 3:], 1e-6), 0)
    return pm.astype(np.float32)


def picture_35(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    RO.paste(pic, plain_banded(int(RO.R35), round(st["dim"] * 20)), RO.C35[0], RO.C35[1])
    return pic


# 39: a time ruler with a pointer that travels along it, in place of a bar that fills while the field is said to fade
def scene_39(spec, t):
    c = P.cues(spec)
    pr, st = _orig[39](spec, t)
    pr = [p for p in pr if p.get("name") != "fill-bar"]
    x0, x1, y = RO.BX0_39, RO.BX1_39, RO.BY_39
    draw = hs(t / 1.6)
    for k in range(1, 10):                                # ten equal steps of time, unlabelled
        if k / 10 <= draw:
            x = x0 + (x1 - x0) * k / 10
            pr.append(L([(x, y - 8), (x, y)], INK2, 3, 0.7, caps=False, name=f"tick-{k}"))
    g = hs((t - c["fill"]) / (c["marker"] - 0.25 - c["fill"]))
    a = fade(t, c["fill"] - 0.3, 0.3)
    if a > 0.001:
        x = x0 + (x1 - x0) * g
        pr.append(L([(x, y - 34), (x, y + 14)], INK, 3, a, caps=False, name="time-pointer"))
        pr.append(D((x, y - 40), 9, INK, a, glow=0.5, name="time-pointer-head"))
    return pr, st


# 41: the two planets as plain discs over their columns
XL, XR = 480.0, 1440.0
DISC_Y, RV = 352.0, 66.0
RM = RV * 4879.0 / 12104.0


@lru_cache(maxsize=4)
def ball(R10: int, rgb: tuple) -> np.ndarray:
    R = R10 / 10.0
    ss = 3
    n = int(2 * R) + 8
    N = n * ss
    cc = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x, y = (xx - cc) / (R * ss), -(yy - cc) / (R * ss)
    r = np.sqrt(x * x + y * y)
    z = np.sqrt(np.clip(1 - r * r, 0, 1))
    lam = np.clip(x * -0.55 + y * 0.40 + z * 0.73, 0, 1)
    col = np.array(rgb, np.float32) * (0.22 + 0.82 * lam)[..., None]
    al = np.clip((1.0 - r) * R + 0.5, 0, 1)
    pm = np.concatenate([col * al[..., None], al[..., None]], -1).reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
    pm[..., :3] = np.where(pm[..., 3:] > 1e-6, pm[..., :3] / np.maximum(pm[..., 3:], 1e-6), 0)
    return pm.astype(np.float32)


def scene_41(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    pr.append(L([(960.0, 180.0), (960.0, 900.0)], RO.STOPPED, 2.5, 0.6 * fade(t, 0.0, 0.8), caps=False, name="divider"))
    for X, kh, kt, kn, k1 in ((XL, "venus", "turnsl", "d243", "nofield"), (XR, "mercury", "turnsr", "d59", "afield")):
        pr.append(T(spec, kh, "hero", (X, 420.0), INK, fadet(t, c[kh]), align="centre"))
        pr.append(T(spec, kt, "note", (X, 530.0), INK2, fadet(t, c[kt]), align="centre"))
        num, unit = spec["strings"][kn].split(" ", 1)
        pr.append(T(spec, kn, "hero", (X, 690.0), INK, fadet(t, c[kn]), align="centre", runs=[(num, "hero"), ("\u2009" + unit, "unit")]))
        pr.append(T(spec, k1, "label", (X, 815.0), INK, fadet(t, c[k1]), align="centre"))
    pr.append(T(spec, "weaker", "label", (XR, 904.0), INK, fadet(t, c["weaker"]), align="centre"))
    pr.append(T(spec, "schematic", "credit", (XL, 904.0), INK2, fade(t, c["venus"], 0.4), align="centre"))
    return pr, {"a_v": fadet(t, c["venus"]), "a_m": fadet(t, c["mercury"])}


def picture_41(spec, st, i, n, params, prev=None):
    pic = G.view("G-space", params, i, n)
    for X, R, rgb, a in ((160.0, RV, (0.86, 0.76, 0.55), st["a_v"]), (1070.0, RM, (0.64, 0.62, 0.60), st["a_m"])):
        if a > 0.001:
            img = ball(int(round(R * 10)), rgb).copy()
            img[..., 3] *= a
            RO.paste(pic, img, X, DISC_Y)
    return pic


# 65: the end card with one added credit line for the estimated cloud map of shot 07; every other line unchanged, set closer
def scene_65(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]

    def block(key, lines, y, role="note", lead=73.0):
        return R2.lines_text(spec, key, role, 960.0, y, lead, lines, INK, fadet(t, c[key]), align="centre")

    pr.append(T(spec, "earnalism", "hero", (960.0, 184.0), INK, fadet(t, c["earnalism"]), align="centre"))
    pr.append(T(spec, "maps", "note", (960.0, 270.0), INK, fadet(t, c["maps"]), align="centre"))
    y = 343.0
    for key, lines in (("views", ("Views rendered by Earnalism. Synthetic narration.", "No NASA endorsement implied.")),
                       ("courtesy", R2.wrap2(spec["strings"]["courtesy"], "note", 1700.0)),
                       ("composite", R2.wrap2(spec["strings"]["composite"], "note", 1700.0))):
        pr += block(key, lines, y)
        y += 73.0 * len(lines) + 4.0
    pr += block("clouds", R2.wrap2(spec["strings"]["clouds"], "credit", 1700.0), y - 8.0, "credit", 56.0)
    return pr, {}


_orig = {n: RO.SCENES[n] for n in (33, 39)}


def install():
    RO.SCENES[33] = scene_33
    RO.PICTURES[35] = picture_35
    RO.SCENES[39] = scene_39
    RO.SCENES[41], RO.PICTURES[41] = scene_41, picture_41
    RO.SCENES[65] = scene_65
    S.ACTIONS["T9:end"] = S.ACTIONS["T9:end"] | {"clouds"}
    old = S.spec_path
    S.spec_path = lambda n, root=None: HERE / "shots-v7" / f"shot-{n}.json" if n in (41, 65) else old(n, root)


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int, choices=(33, 35, 39, 41, 65))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--stills", type=Path)
    ap.add_argument("--frame", type=int, nargs="+")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    install()
    if a.check:
        errs = P.check(S.load_valid(a.shot), G.load_params())
        print(f"shot {a.shot}:", errs[:8] or "ok")
        return 1 if errs else 0
    if a.stills:
        P.run(a.shot, a.stills, a.frame)
        return 0
    path = Path(P.run(a.shot, a.out))
    spec_file = S.spec_path(a.shot)
    record = {"shot": a.shot, "state": "maker's state, not accepted", "file": path.name, "bytes": path.stat().st_size, "sha256": sha(path),
              "spec": {"path": str(spec_file.relative_to(HERE.parents[3])), "sha256": sha(spec_file)},
              "code": {f: sha(HERE / f) for f in ("rev8.py", "rollout.py", "rollout2.py", "pictures.py")},
              "review": "docs/media-studio/direction/earth/fv1-full-master-review-b74621fb40b5.md"}
    (path.parent / f"shot-{a.shot:02d}.record.json").write_text(json.dumps(record, indent=1) + "\n")
    print(path, record["sha256"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
