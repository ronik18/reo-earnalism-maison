#!/usr/bin/env python3
"""V17 (review finding D03): the look of the flat diagram shots 6, 9 and 35 brought to the globes' light, depth and palette.  A library
for rev_v17_diagrams.py and rev_v17_54.py.  It changes pictures only: every primitive, word, cue, position and motion of the accepted
shots is what the accepted builder draws.

  stage      shots 6 and 9: a perspective ground under a thin blue horizon glow (the colour of the globes' limb) and the star field, in
             place of the flat brown slab; the sea of shot 6 is a water plane beyond a shore.  Schematic scenery, procedural, not a place.
  props      the block, car, boulder, figure and bus are the lit models of rev_v17_sprites.py, on the same canvases and extents.
  wind belts shot 35: the same nine evenly spaced, unlabelled belts, bowed and lit so the plain disc reads as a ball.

Maker's state: nothing here accepts a picture."""
import hashlib
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
SPRITES = HERE.parents[1] / "media/diagram-master-v17/sprites"
sys.path.insert(0, str(ROOT / "docs/media-studio/render/vector"))
import pictures as P        # noqa: E402
import rollout as RO        # noqa: E402
import rev8 as R8           # noqa: E402

W, H = P.W, P.H
INK_BOX = {"block": (160, 150), "car": (254, 132), "boulder": (170, 140), "person": (80, 200), "bus": (420, 170)}
HORIZON_UP = 148.0            # the horizon stands this far above the line the objects stand on
ROLL_R = 9000.0               # its curve: the ends lie about 50 px lower than the middle
FOC = 1100.0                  # the ground camera's focal length in px


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ props
def sprite_record() -> dict:
    rec = json.loads((SPRITES / "sprites.record.json").read_text(encoding="utf-8"))
    for name, s in rec["sprites"].items():
        if sha(SPRITES / s["file"]) != s["sha256"]:
            raise RuntimeError(f"sprite {name} does not match its record")
    return rec


@lru_cache(maxsize=32)
def sprite(name: str, w: int, h: int) -> np.ndarray:
    """The model's render reduced (premultiplied, Lanczos) to w x h, straight-alpha float RGBA."""
    a = np.asarray(Image.open(SPRITES / f"{name}.png").convert("RGBA"), np.float32) / 255.0
    pm = a.copy()
    pm[..., :3] *= pm[..., 3:4]
    ch = [np.asarray(Image.fromarray(pm[..., c], "F").resize((w, h), Image.LANCZOS), np.float32) for c in range(4)]
    out = np.clip(np.stack(ch, axis=2), 0, 1)
    al = out[..., 3:4]
    out[..., :3] = np.where(al > 1e-3, np.clip(out[..., :3] / np.maximum(al, 1e-3), 0, 1), 0)
    return out.astype(np.float32)


def car_layer():
    return sprite("car", 254, 132)


def boulder_layer():
    return sprite("boulder", 170, 140)


def person_layer():
    return sprite("person", 80, 200)


CUBE_DROP = 15


def cube_layer(w, h, d):
    dx, dy = int(d * 0.55), int(d * 0.40)
    # rollout.picture_06 pastes this by its top left corner: the empty rows put the model's base down on its contact shadow
    return np.pad(sprite("block", w + dx + 2, h + dy + 2), ((CUBE_DROP, 0), (0, 0), (0, 0)))


def bus_layer(k=1.0):
    return sprite("bus", int(round(420 * k)), int(round(170 * k)))


# ------------------------------------------------------------------ the stage
def _noise(seed: int, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Periodic value noise in [0, 1], smooth, at the given lattice coordinates."""
    g = _lattice(seed)
    n = g.shape[0]
    xi, yi = np.floor(x), np.floor(y)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    i0, j0 = np.mod(xi.astype(np.int64), n), np.mod(yi.astype(np.int64), n)
    i1, j1 = (i0 + 1) % n, (j0 + 1) % n
    return ((g[j0, i0] * (1 - fx) + g[j0, i1] * fx) * (1 - fy) + (g[j1, i0] * (1 - fx) + g[j1, i1] * fx) * fy).astype(np.float32)


@lru_cache(maxsize=16)
def _lattice(seed: int) -> np.ndarray:
    return np.random.default_rng(seed).random((257, 257)).astype(np.float32)


def _smooth(e0, e1, x):
    k = np.clip((x - e0) / (e1 - e0), 0, 1)
    return k * k * (3 - 2 * k)


def _rgb(r, g, b):
    return np.array([r, g, b], np.float32) / 255.0


@lru_cache(maxsize=4)
def _stage(y_floor: float):
    """The fixed scenery for one floor line: (sky glow to add, star keep, ground colour, ground mask, world X, world Z, horizon row)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yh = (y_floor - HORIZON_UP) + (xx - W / 2) ** 2 / (2 * ROLL_R)
    above = yh - yy                                   # > 0 in the sky
    up = np.clip(above, 0, None)
    sun = 1.0 - 0.34 * np.clip(xx / W, 0, 1)          # the light comes from the left, as on the props
    glow = (np.exp(-up / 7.0)[..., None] * _rgb(120, 176, 244) * 0.62
            + np.exp(-up / 46.0)[..., None] * _rgb(54, 108, 196) * 0.42
            + np.exp(-up / 210.0)[..., None] * _rgb(22, 46, 92) * 0.55) * sun[..., None]
    stars = 1.0 - np.exp(-up / 120.0)
    # a low far ridge, pale with distance
    ridge_h = 5.0 + 26.0 * _smooth(0.35, 0.85, _noise(31, xx[0] / 150.0, np.zeros(W))) + 6.0 * _noise(32, xx[0] / 37.0, np.zeros(W)) \
        + 2.0 * _noise(33, xx[0] / 11.0, np.zeros(W))
    ridge = np.clip(ridge_h[None, :] - above + 0.5, 0, 1) * (above > -1)
    # the ground in perspective: a low pinhole camera (height 1, focal length FOC px) over a flat plain
    below = np.clip(yy - yh, 0.7, None)
    Z = FOC / below
    X = (xx - W / 2) / below
    tex = np.zeros((H, W), np.float32)
    lit = np.zeros((H, W), np.float32)
    total = 0.0
    for k, (freq, amp) in enumerate(((0.32, 0.9), (0.75, 0.8), (1.7, 0.65), (3.9, 0.55), (8.8, 0.45), (20.0, 0.34))):
        keep = np.clip(np.minimum(below / freq / 3.5, below * below / (FOC * freq) / 1.6), 0, 1)
        ox, oz = 7.3 * k + 11.0, 1.9 * k + 3.0
        n0 = _noise(41 + k, X * freq + ox, Z * freq + oz)
        nl = _noise(41 + k, X * freq + ox - 0.28, Z * freq + oz - 0.20)         # the same ground a little toward the light
        tex += amp * keep * (n0 - 0.5)
        lit += amp * keep * np.clip(n0 - nl, -0.5, 0.5)
        total += amp
    tex /= total * 0.42
    lit /= total * 0.42
    soil = _rgb(70, 52, 37) * (1 - _smooth(-0.35, 0.55, tex))[..., None] + _rgb(122, 96, 66) * _smooth(-0.35, 0.55, tex)[..., None]
    moss = _smooth(0.12, 0.5, _noise(55, X * 0.6, Z * 0.6) - 0.5 + 0.35 * tex)
    soil = soil * (1 - 0.45 * moss[..., None]) + _rgb(70, 76, 52) * 0.45 * moss[..., None]
    shade = np.clip(1.0 + 1.25 * lit, 0.5, 1.65)
    ground = soil * shade[..., None] * (0.82 * sun + 0.12)[..., None]
    fog = 1.0 - np.exp(-np.clip(Z - 6.5, 0, None) / 30.0)
    haze = _rgb(48, 80, 128) * sun[..., None]
    ground = ground * (1 - fog[..., None]) + haze * fog[..., None]
    near = np.clip((yy - y_floor) / (H - y_floor), 0, 1)
    ground *= (1.0 - 0.66 * _smooth(0.0, 1.0, near))[..., None]
    gmask = np.clip(yy - yh + 0.5, 0, 1)
    ridge_col = _rgb(24, 40, 68) * sun[..., None] + _rgb(20, 36, 66) * np.clip(1 - above / 30.0, 0, 1)[..., None]
    return glow.astype(np.float32), stars.astype(np.float32), (ridge * (1 - gmask)).astype(np.float32), ridge_col.astype(np.float32), \
        ground.astype(np.float32), gmask.astype(np.float32), X.astype(np.float32), Z.astype(np.float32), yh.astype(np.float32)


def stage_base(pic, y_floor, wash=0.0, wash_top=540.0):
    glow, stars, ridge, ridge_col, ground, gmask, X, Z, yh = _stage(float(y_floor))
    pic[:] = pic * stars[..., None]
    pic[:] = 1.0 - (1.0 - pic) * (1.0 - glow * (1.0 - gmask)[..., None])
    pic[:] = pic * (1 - ridge[..., None] * 0.94) + ridge_col * ridge[..., None] * 0.94
    pic[:] = pic * (1 - gmask[..., None]) + ground * gmask[..., None]
    if wash > 0.001:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        bend = (_noise(61, xx / 170.0, yy / 34.0) - 0.5) * 120.0 + (_noise(65, xx / 40.0, yy / 12.0) - 0.5) * 30.0
        shore_x = RO.SHORE06 - 30.0 + np.clip(y_floor - yy, -40, 200) * 0.55 + bend
        coast_y = y_floor - 17.0 + 16.0 * (_noise(62, xx / 190.0, np.zeros_like(xx)) - 0.5) + 6.0 * (_noise(66, xx / 34.0, np.zeros_like(xx)) - 0.5)
        sea = np.clip((xx - shore_x) / 9.0, 0, 1) * np.clip((coast_y - yy) / 3.0, 0, 1) * gmask
        depth = np.clip((yy - yh) / (y_floor - yh), 0, 1)
        water = _rgb(56, 104, 170) * (1 - _smooth(0.0, 0.9, depth))[..., None] + _rgb(10, 34, 62) * _smooth(0.0, 0.9, depth)[..., None]
        ripple = (_noise(63, X * 1.6, Z * 2.6) - 0.5) * np.clip(depth * 2.2, 0, 1) + (_noise(64, X * 4.5, Z * 7.0) - 0.5) * 0.8 * np.clip(depth * 1.8 - 0.3, 0, 1)
        water = water * (1.0 + 0.85 * ripple[..., None])
        glint = (_smooth(0.12, 0.45, ripple) * 0.8 + 0.2) * np.exp(-((xx - 1150) / 300.0) ** 2) * (1.0 - 0.6 * depth)
        water = water + glint[..., None] * _rgb(150, 196, 240) * 0.42
        foam = np.clip(1.0 - np.abs(coast_y - yy - 2.5) / 3.5, 0, 1) * np.clip((xx - shore_x) / 20.0, 0, 1)
        foam = np.maximum(foam, np.clip(1.0 - np.abs(xx - shore_x - 9.0) / 9.0, 0, 1) * np.clip((coast_y - yy) / 3.0, 0, 1) * gmask)
        water = water + (foam * (0.6 + 0.8 * _noise(67, xx / 9.0, yy / 5.0)))[..., None] * _rgb(196, 214, 236) * 0.22
        a = (sea * wash)[..., None]
        pic[:] = pic * (1 - a) + np.clip(water, 0, 1) * a
    np.clip(pic, 0, 1, out=pic)


def contact_shadow(pic, cx, y_floor, w, alpha=0.55):
    """A tight dark contact where the object meets the ground and a longer soft shadow thrown to the lower right."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    k = min(1.0, alpha / 0.55)
    tight = np.exp(-(((xx - cx) / (w * 0.44)) ** 4 + ((yy - (y_floor + 8)) / 7.5) ** 2)) * 0.62
    cast = np.exp(-(((xx - (cx + 0.34 * w) - 1.4 * (yy - y_floor - 14)) / (w * 0.62)) ** 2 + ((yy - (y_floor + 16)) / 17.0) ** 2)) * 0.50
    pic[:] = pic * (1 - k * np.clip(tight + cast * (1 - tight), 0, 0.85))[..., None]


# ------------------------------------------------------------------ shot 35: the wind belts on a lit ball
BOW35 = 0.24                 # how far the belts sag at the middle: a ball seen a little from above
N35 = 9


@lru_cache(maxsize=32)
def belts(R: int, dim_q: int):
    """(ball RGBA straight, halo RGB to add), both (2R+104) square: nine belts of equal height on screen (a schematic, as the accepted
    disc: no belt is a measured latitude), bowed and lit so the disc reads as a ball."""
    dim = dim_q / 20.0
    ss = 3
    pad = 52
    n = 2 * (R + pad)
    N = n * ss
    cc = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x, y = (xx - cc) / (R * ss), -(yy - cc) / (R * ss)
    r = np.sqrt(x * x + y * y)
    z = np.sqrt(np.clip(1 - r * r, 0, 1))
    v = y + BOW35 * (np.sqrt(np.clip(1 - x * x, 0, 1)) - 0.62)                   # constant along one belt edge
    u = (v + 1.0) * N35 / 2.0
    a, b = np.array([0.43, 0.62, 0.84], np.float32), np.array([0.13, 0.24, 0.42], np.float32)
    mid = (a + b) / 2
    near = np.clip(np.round(u), 1, N35 - 1)
    du = (u - near) * (2.0 / N35) * R                                              # px above the nearest edge
    edge = np.clip(du / 4.0 + 0.5, 0, 1)
    above = (near.astype(np.int32) % 2 == 0).astype(np.float32)
    mix = above * edge + (1 - above) * (1 - edge)
    col = mid + (b + (a - b) * mix[..., None] - mid) * (0.34 + 0.66 * dim)
    lat = v
    grain = (_noise(71, lat * 34.0, np.zeros_like(lat)) - 0.5) * 0.10 + (_noise(72, lat * 80.0, x * 3.0) - 0.5) * 0.05
    col = col * (1.0 + grain)[..., None]
    L = np.array([-0.56, 0.42, 0.71], np.float32)
    L /= np.linalg.norm(L)
    nl = x * L[0] + y * L[1] + z * L[2]
    day = _smooth(-0.22, 0.75, nl)
    col = col * (0.09 + 0.93 * day)[..., None]
    Hh = L + np.array([0, 0, 1.0], np.float32)
    Hh /= np.linalg.norm(Hh)
    spec = np.clip(x * Hh[0] + y * Hh[1] + z * Hh[2], 0, 1) ** 26
    col = col + spec[..., None] * np.array([0.55, 0.68, 0.86], np.float32) * 0.16
    fres = (1 - z) ** 3.2
    col = col + (fres * (0.16 + 0.84 * day))[..., None] * np.array([0.30, 0.56, 1.0], np.float32) * 0.62
    al = np.clip((1.0 - r) * R + 0.5, 0, 1)
    pm = np.concatenate([np.clip(col, 0, 1) * al[..., None], al[..., None]], -1).reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
    pm[..., :3] = np.where(pm[..., 3:] > 1e-6, pm[..., :3] / np.maximum(pm[..., 3:], 1e-6), 0)
    out_px = np.clip((r - 1.0) * R, 0, None)
    facing = _smooth(-0.55, 0.65, (x * L[0] + y * L[1]) / np.maximum(r, 1e-3))
    halo = (np.exp(-out_px / 4.5) * 0.62 + np.exp(-out_px / 17.0) * 0.22) * (0.12 + 0.88 * facing) * (r > 1.0)
    halo = halo.reshape(n, ss, n, ss).mean(axis=(1, 3))[..., None] * np.array([0.36, 0.62, 1.0], np.float32)
    return pm.astype(np.float32), halo.astype(np.float32)


def picture_35(spec, st, i, n, params, prev=None):
    pic = RO.G.view("G-space", params, i, n)
    ball, halo = belts(int(RO.R35), round(st["dim"] * 20))
    s = ball.shape[0]
    x0, y0 = int(round(RO.C35[0] - s / 2)), int(round(RO.C35[1] - s / 2))
    x1, y1 = min(W, x0 + s), min(H, y0 + s)
    reg = pic[y0:y1, x0:x1]
    hl = halo[: y1 - y0, : x1 - x0]
    reg[:] = 1.0 - (1.0 - reg) * (1.0 - hl)
    RO.paste(pic, ball, RO.C35[0], RO.C35[1])
    return pic


def install():
    """Point the accepted builders at this look.  Call before rev_v10.recipe (which saves and restores the scene tables itself)."""
    sprite_record()
    RO.stage_base = stage_base
    RO.contact_shadow = contact_shadow
    RO.cube_layer, RO.car_layer, RO.boulder_layer = cube_layer, car_layer, boulder_layer
    RO.person_layer, RO.bus_layer = person_layer, bus_layer
    R8.picture_35 = picture_35
