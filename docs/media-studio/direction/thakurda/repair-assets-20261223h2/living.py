#!/usr/bin/env python3
"""Batch h2: second versions of the batch h clips. Deterministic, from accepted stills; no generator, GPU or network.

Each still is enlarged with its lines kept, the figure is cut out along its own drawn outline, and the camera, the figure
and small signs of life (breath, a blink, lamp flicker, a run made of travel and step) move separately. No face is warped:
a figure is moved, turned or scaled as one piece, and a blink is a lid drawn over the eye.

    python3 living.py <id> [<id> ...] --out <folder> [--frames 0,40,90 --png <file>]
"""
import argparse, subprocess, sys
from pathlib import Path
import cv2
import numpy as np
from layers import *

HERE = Path(__file__).resolve().parent
T = HERE.parents[4] / 'production/audiovisual/thakurda'
INK = (24, 20, 22)


def load(p): return cv2.imread(str(T / p))
def noise(i, seed, f=1.0):
    r = np.random.RandomState(seed); ph = r.rand(4) * 6.283
    return float(sum(np.sin(6.283 * f * k * i / FPS + p) / k for k, p in zip((1.7, 3.1, 4.9, 7.3), ph))) / 1.1
def breath(i, period=3.4): return .5 - .5 * np.cos(6.283 * i / FPS / period)


def inpaint(im, mask, r=3): return cv2.inpaint(im, (mask > .3).astype(np.uint8) * 255, r, cv2.INPAINT_TELEA)
def line_mask(im, pts, w):
    m = np.zeros(im.shape[:2], np.uint8); cv2.polylines(m, [np.round(np.array(pts, np.float32) * 8).astype(np.int32)], False, 255, w, cv2.LINE_AA, 3)
    return m / 255.


def blink(layer, eyes, b, lid, lids=()):
    """layer: S x figure. eyes: rough (cx, cy, rx, ry, tilt) in still pixels; the opening itself is read from the drawing (white
    and iris inside the lids). b: 0 open .. 1 shut. The lid comes down column by column to the lower lid."""
    if b < .08: return layer
    o = layer.copy(); lid = np.array(lid, np.float32)
    for n, (cx, cy, rx, ry, _) in enumerate(eyes):
        x0, x1, y0, y1 = [int(v * S) for v in (cx - rx * 1.6, cx + rx * 1.6, cy - ry * 1.5, cy + ry * 1.6)]
        p = o[y0:y1, x0:x1]; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) / S
        mx, mn = p.max(-1), p.min(-1); white = ((mn > 150) & (mx - mn < 45)).astype(np.uint8)
        near = (((xx - cx) / (rx * 1.45)) ** 2 + ((yy - cy) / (ry * 1.25)) ** 2 < 1); pts = np.argwhere((white > 0) & near)
        if len(pts) < 20 and not lids: continue
        hull = np.zeros(white.shape, np.uint8)
        if lids: cv2.fillPoly(hull, [np.round(np.array(lids[n]) * S - (x0, y0)).astype(np.int32)], 1)
        else: cv2.fillConvexPoly(hull, cv2.convexHull(pts[:, ::-1].astype(np.int32)), 1); hull = cv2.dilate(hull, np.ones((3, 3), np.uint8))
        cols = np.nonzero(hull.any(0))[0]; top = np.full(hull.shape[1], 1e6, np.float32); bot = np.full(hull.shape[1], -1e6, np.float32)
        top[cols] = hull[:, cols].argmax(0); bot[cols] = hull.shape[0] - 1 - hull[::-1][:, cols].argmax(0)
        k = np.ones(9, np.float32) / 9; pad = lambda v: np.convolve(np.pad(v[cols], 4, 'edge'), k, 'valid'); top[cols] = pad(top); bot[cols] = pad(bot)
        edge = np.where(top < 1e5, top + b * (bot - top), -1e6)[None]; r_ = np.arange(hull.shape[0], dtype=np.float32)[:, None]
        cover = cv2.GaussianBlur(cv2.dilate(hull, np.ones((3, 3), np.uint8)).astype(np.float32) * (r_ <= edge), (0, 0), .8)[..., None]
        shade = lid * (1.04 - .16 * np.clip((r_ - top[None]) / np.maximum(4, bot - top)[None], 0, 1))[..., None]     # a lid is round: darker toward the lash
        rim = np.clip(1.9 - np.abs(r_ - edge) / 1.3, 0, 1)[..., None] * cv2.GaussianBlur((top < 1e5).astype(np.float32)[None], (0, 0), 1)[..., None]
        p[:] = p * (1 - cover) + shade * cover; p[:] = p * (1 - rim) + np.array(INK, np.float32) * rim
    return o


class Scene:
    """plate, figure, alpha at S x; frame(i) returns one 1920x1080 float picture"""
    def __init__(s, still, mask, plate=None, reach=24, fringe=2):
        if fringe: mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * fringe + 1,) * 2))   # keep the whole ink line
        s.fig = enlarge(still); s.a = soft(mask)
        s.plate = enlarge(ring_plate(still, mask, grow=5, reach=reach) if plate is None else plate)
    def comp(s, M, F, fig=None, plate=None):
        fig = s.fig if fig is None else fig
        bg = warp(s.plate if plate is None else plate, M)
        f, a = warp(fig, M @ F), np.clip(warp(s.a, M @ F, cv2.BORDER_CONSTANT), 0, 1)[..., None]
        return bg * (1 - a) + f * a


class Glide:
    """For moves of a few pixels: the figure moves as one rigid piece (weight 1 all over it) and the wall around it gives way
    over `fall` pixels, so there is no cut edge, no plate and no double line."""
    def __init__(s, still, mask, fall=60):
        s.fig = enlarge(still); m = cv2.dilate(mask, np.ones((9, 9), np.uint8))
        d = np.clip(cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) / fall, 0, 1); w = 1 - d * d * (3 - 2 * d)
        s.w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 3); s.w[m > 0] = 1; s.g = np.mgrid[0:H, 0:W].astype(np.float32)
    def comp(s, M, F, fig=None):
        Mi, Fi = np.linalg.inv(M), np.linalg.inv(F); yy, xx = s.g
        qx, qy = (xx + .5) * Mi[0, 0] + Mi[0, 2] - .5, (yy + .5) * Mi[1, 1] + Mi[1, 2] - .5
        w = cv2.remap(s.w, qx.astype(np.float32), qy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        sx, sy = Fi[0, 0] * qx + Fi[0, 1] * qy + Fi[0, 2], Fi[1, 0] * qx + Fi[1, 1] * qy + Fi[1, 2]
        qx, qy = qx + w * (sx - qx), qy + w * (sy - qy)
        return cv2.remap(s.fig if fig is None else fig, (qx * S + (S - 1) / 2).astype(np.float32), (qy * S + (S - 1) / 2).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def cloth_white(im, mask, gain, sat=75, top=246):
    """lifts and cools pale cloth only: pixels of low colour inside the figure; ink stays ink"""
    h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); m = ((h[..., 1] < sat) & (h[..., 2] > 70) & (mask > 0)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .9)[..., None]
    f = im.astype(np.float32); g = f * np.array(gain, np.float32); g = np.where(g > 225, 225 + (top - 225) * (1 - np.exp(-(g - 225) / (top - 225))), g)
    return np.clip(f * (1 - w) + g * w, 0, 255).astype(np.uint8)


def brown_iris(im, eyes):
    h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
    for cx, cy, rx, ry, _ in eyes:
        m = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1) & (h[..., 0] > 40) & (h[..., 0] < 125) & (h[..., 1] > 35)
        h[..., 0][m] = 10; h[..., 1][m] = np.minimum(255, h[..., 1][m].astype(int) + 60)
    return cv2.cvtColor(h, cv2.COLOR_HSV2BGR)


# ---------------------------------------------------------------- the clips
def s9():
    im = load('stills/adopt-f01s020-stills-7293920326/f01s020-9--c1.png')
    a = cut(im, [(400,767),(395,730),(445,640),(475,500),(610,425),(620,370),(585,320),(535,285),(530,230),(512,180),(530,90),(650,38),(770,80),(808,170),(800,300),(760,310),(725,380),(780,405),(890,455),(940,620),(1000,740),(996,767)],
            [[(420,760),(500,510),(640,420),(720,420),(870,470),(975,745)],[(560,170),(650,60),(780,140),(740,330),(690,385),(650,385),(600,330)]])
    near = line_mask(im, [(744,457),(766,456),(796,473),(826,503),(854,503),(878,518)], 11) > 0
    blue = near & (im[..., 0].astype(int) > im[..., 2].astype(int) + 2) & (im[..., 0] > 70)
    im = inpaint(im, cv2.dilate(blue.astype(np.uint8), np.ones((3, 3), np.uint8)), 3)                              # the blue line on the shoulder
    im = cloth_white(im, a, (1.46, 1.31, 1.235))
    sc = Glide(im, a); eyes = [(627,234.5,21.5,15.5,0),(711.5,233,20.5,15.5,0)]; lid = im[262, 616].tolist()
    n = 156
    def fr(i):
        e = smoother(i / (n - 1)); b = breath(i)
        return sc.comp(cam(lerp(box(0,6,1344), box(110,16,1144), e)), move(scale=1 + .006 * b, about=(690, 800)), blink(sc.fig, eyes, blink_at(i, (40, 122)), lid))
    return n, fr


def s10():
    im = load('stills/retouch/f01s020-10--c1-1.png'); o3 = lambda *p: [(560 + x / 3, 60 + y / 3) for x, y in p]
    w = poly(im.shape, [(982,446),(1030,446),(1030,512),(982,512)], feather=2.5)[..., None]
    im = np.clip(im * (1 - w) + np.roll(im, 74, 0) * w, 0, 255).astype(np.uint8)                                   # lever handle: the door above it
    im = inpaint(im, line_mask(im, o3((222,558),(252,574)), 7), 3)                                                 # ear fleck
    o8 = lambda *p: [(620 + x / 8, 185 + y / 8) for x, y in p]
    sp = [o8((345,300),(380,360),(430,450),(500,520),(580,565),(680,580),(780,565),(860,535),(920,490),(970,430),(1020,380),(1080,368),(1140,376),(1160,405),(1166,450)),
          o8((1172,455),(1190,490),(1215,525),(1270,548),(1330,552),(1390,530),(1425,490),(1450,440),(1480,400),(1530,310))]
    im = inpaint(im, np.clip(sum(line_mask(im, p, 6) for p in sp), 0, 1), 3)                     # spectacles: none of his other pictures has them
    lids = [o8((605,195),(700,150),(800,155),(880,200),(915,280),(912,370),(830,388),(720,355),(650,290)), o8((1175,370),(1215,290),(1300,255),(1370,280),(1425,370),(1390,450),(1310,478),(1220,440))]
    eyes = [(715,219,19.5,15.5,.10),(782.5,231,15.5,14.5,.12)]
    im = brown_iris(im, eyes)
    h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32); bw = poly(im.shape, o3((385,405),(385,370),(480,295),(600,310),(600,375),(480,350)), o3((645,345),(740,350),(775,450),(755,465),(720,400),(650,395)), feather=.8)
    dark = np.clip((95 - h[..., 2]) / 40, 0, 1) * bw                                                               # brows: near black to grey
    g = im.astype(np.float32); im = np.clip(g * (1 - dark[..., None]) + (cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)[..., None] * 1.5 + np.array([44, 50, 50])) * dark[..., None], 0, 255).astype(np.uint8)
    a = cut(im, [(505,720),(480,590),(515,510),(482,495),(545,335),(635,308),(655,290),(650,250),(605,235),(603,185),(630,180),(620,80),(735,42),(845,105),(845,170),(828,200),(828,250),(800,285),(790,320),(755,365),(795,410),(822,560),(800,600),(830,720)],
            [[(520,715),(500,590),(560,350),(700,370),(780,420),(800,560),(790,715)],[(640,100),(740,60),(825,110),(800,250),(770,340),(720,365),(670,300),(650,180)]])
    im[722:] = im[720]; im[:46] = im[47]; a[722:] = a[720]
    sc = Glide(im, a); lid = im[250, 690].tolist(); n = 207
    def fr(i):
        e = smoother(i / (n - 1)); b = breath(i, 3.8)
        return sc.comp(cam(lerp(box(278,50,984), box(326,52,914), e)), move(scale=1 + .006 * b, about=(660, 780)), blink(sc.fig, eyes, blink_at(i, (34, 118, 176)), lid, lids))
    return n, fr


def s12(onset=130):
    """held and trembling, then he runs: the figure crosses the room, the camera travels with him to the open door"""
    im = load('clip-sources/f01s020-12.png')
    im = inpaint(im, line_mask(im, [(886,322),(888,326)], 7), 3)
    o8 = lambda *p: [(860 + x / 8, 270 + y / 8) for x, y in p]                                    # the loose white triangle on his cheek: skin again
    w = poly(im.shape, o8((966,40),(900,160),(757,312),(765,395),(790,412),(850,452),(930,468),(941,468),(952,200)), feather=.45)[..., None]
    im = np.clip(im * (1 - w) + im[296, 962].astype(np.float32) * w, 0, 255); k = line_mask(im, o8((715,366),(790,424),(850,466),(925,490)), 1)[..., None]
    im = np.clip(im * (1 - k) + np.array(INK, np.float32) * k, 0, 255).astype(np.uint8)
    a = cut(im, [(812,767),(805,710),(860,450),(920,370),(870,365),(870,340),(835,342),(850,300),(850,250),(848,170),(880,105),(950,105),(1040,170),(1052,215),(1040,290),(1005,305),(1015,345),(1100,415),(1145,620),(1132,767)],
            [[(845,760),(870,480),(985,350),(1085,430),(1130,620),(1115,760)],[(870,170),(900,120),(1000,150),(1035,230),(1000,290),(980,340),(910,360),(880,350)]])
    # clean room behind him: the wall is refitted as one smooth tone from the wall around him
    big = cv2.dilate(a, np.ones((17, 17), np.uint8)); pl = im.astype(np.float32); yy, xx = np.mgrid[0:768, 0:1344].astype(np.float32); X, Y = (xx - 960) / 380, (yy - 280) / 280
    reg = (xx > 600) & (yy < 558); fit = reg & (big == 0); A = np.stack([np.ones_like(X), X, Y, X*X, X*Y, Y*Y, X**3, X*X*Y, X*Y*Y, Y**3], -1)
    q = np.random.RandomState(0).permutation(int(fit.sum()))[:40000]
    grain = cv2.GaussianBlur(np.random.RandomState(1).randn(768, 1344).astype(np.float32), (0, 0), .8) * 1.6
    w = cv2.GaussianBlur((big > 0).astype(np.float32), (0, 0), 3)
    for c in range(3):
        k, *_ = np.linalg.lstsq(A[fit][q], pl[..., c][fit][q], rcond=None); f = A @ k + grain
        pl[..., c] = np.where(reg, pl[..., c] * (1 - w) + f * w, pl[..., c])
    pl = np.clip(pl, 0, 255).astype(np.uint8)
    im = cloth_white(im, a, (1.45, 1.30, 1.24), sat=70)
    sc = Scene(im, a, pl, fringe=1); eyes = [(880,246,10.5,16.5,0),(926.5,243.5,15.5,16.5,0)]; lid = im[272, 952].tolist(); n = 228; D = 408.
    def go(i):                                     # 0..1: sets off, runs, slows at the door
        t = min(1., max(0., (i - onset) / (n - 14 - onset))); return t * t * (3 - 2 * t) if t < 1 else 1.
    def fr(i):
        t = i / FPS; run = min(1., max(0., (go(i + .5) - go(i - .5)) * D / 6))
        still = 1 - min(1., max(0., (i - onset) / 6)); pant = .5 - .5 * np.cos(6.283 * 1.35 * t)
        x = go(i) * D; step = abs(np.sin(np.pi * 3.1 * (i - onset) / FPS)) if i > onset else 0
        F = move(dx=-x + still * .55 * noise(i, 3, 2.6), dy=still * .35 * noise(i, 5, 2.9) - run * 7 * step, scale=1 + (.011 * pant) * (still + .4 * (1 - still)), rot=run * 3.2 + run * .7 * np.sin(np.pi * 3.1 * (i - onset) / FPS), about=(970, 800))
        cx = lerp([406, 24, 938], [396, 28, 920], smoother(i / max(1, onset)))
        lag = 16 * run                             # he leads the camera a little
        f = blink(sc.fig, eyes, blink_at(i, (30, 92, 214)), lid); M = lambda j: cam(box(cx[0] - go(j) * (D - 14) + lag, cx[1], cx[2]))
        if run < .1: return sc.comp(M(i), F, f)
        bg = sum(warp(sc.plate, M(i + d)) for d in (-.2, -.1, 0, .1, .2)) / 5
        fg, al = warp(f, M(i) @ F), np.clip(warp(sc.a, M(i) @ F, cv2.BORDER_CONSTANT), 0, 1)[..., None]
        return bg * (1 - al) + fg * al
    return n, fr


def s13():
    im = load('stills/adopt-f01s020-stills-4e44e5212e/f01s020-13--c1.png'); eyes = [(648,253.5,19.5,13.5,.03),(736,268.5,17.5,12.5,.03)]
    im = brown_iris(im, eyes)
    a = cut(im, [(470,755),(480,715),(418,660),(445,500),(445,370),(575,295),(530,260),(528,205),(545,190),(525,150),(535,95),(700,25),(830,90),(848,150),(835,230),(808,250),(805,290),(780,330),(830,380),(850,560),(875,630),(790,735),(790,755)],
            [[(500,750),(440,650),(465,380),(590,310),(700,410),(815,390),(845,600),(780,700)],[(550,100),(700,40),(820,100),(790,240),(750,350),(690,410),(610,350),(570,200)]])
    f = im.astype(np.float32); bg = 1 - cv2.GaussianBlur(cv2.dilate(a, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.2)[..., None]
    pl = inpaint(im, line_mask(im, [(915,432),(915,522)], 34) + line_mask(im, [(880,466),(905,466)], 26), 5)        # lever handle (below the crop in most frames)
    # the lane wall: ochre to the pale plaster of the room he has just left
    h = cv2.cvtColor(pl, cv2.COLOR_BGR2HSV); q = pl.astype(np.float32); v = h[..., 2].astype(np.float32) / 255
    w = cv2.GaussianBlur((np.clip((h[..., 1].astype(np.float32) - 120) / 60, 0, 1) * np.clip((v - .12) / .1, 0, 1)), (0, 0), 1.0)[..., None]
    wall = (np.clip(v, 0, 1) ** .42)[..., None] * np.array([158, 194, 228], np.float32)
    q = np.clip(q * 1.35 + 6, 0, 255) * (1 - w) + wall * w
    im = np.clip(f * (1 - bg) + q * bg, 0, 255).astype(np.uint8)
    im = cloth_white(im, a, (1.62, 1.44, 1.34), sat=140)
    g = im.astype(np.float32); skin = ((cv2.cvtColor(im, cv2.COLOR_BGR2HSV)[..., 1] >= 140) & (a > 0)).astype(np.float32)[..., None]; im = np.clip(g * (1 + .14 * skin), 0, 255).astype(np.uint8)
    im[:16] = im[17]
    sc = Glide(im, a, 80); lid = im[283, 632].tolist(); n = 118
    def bow(i):
        s = 0.
        for c in (32, 82):
            t = (i - c) / 23.
            if abs(t) < 1: s += (.5 + .5 * np.cos(np.pi * t))
        return s
    def fr(i):
        b = bow(i); e = smoother(i / (n - 1))
        return sc.comp(cam(lerp(box(304,16,744), box(312,18,730), e)), move(dy=15 * b, scale=1 + .022 * b, about=(680, 420)), blink(sc.fig, eyes, min(1, 1.15 * b ** 2), lid))
    return n, fr


def s21():
    im = load('stills/stills-thakurda-defects/f01s021-11--c2.png')
    head = cut(im, [(240,140),(260,60),(360,30),(510,34),(585,75),(612,170),(605,215),(592,250),(594,300),(588,362),(555,400),(548,440),(470,450),(360,410),(352,385),(302,350),(302,285),(244,225)], [[(262,150),(350,62),(500,52),(588,130),(592,210),(540,262),(520,420),(400,375),(330,340),(320,290),(270,230)]])
    body = cut(im, [(150,741),(165,600),(200,520),(300,470),(370,400),(540,450),(570,500),(640,495),(680,600),(675,660),(742,730),(742,741)], [[(170,738),(200,540),(380,425),(500,475),(610,540),(640,640),(720,735)],[(585,508),(625,503),(660,560),(668,640)]])
    a = np.maximum(head, body)
    h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); z = poly(im.shape, [(562,256),(570,240),(588,244),(594,268),(584,262)], feather=.6)      # his brow: white, as on the sheet
    d = np.clip((130 - h[..., 2].astype(np.float32)) / 50, 0, 1) * np.clip((150 - h[..., 1].astype(np.float32)) / 40, 0, 1) * z
    im = np.clip(im * (1 - d[..., None]) + np.array([188, 196, 200]) * d[..., None], 0, 255).astype(np.uint8)
    im[:28] = im[29]; im[740:] = im[738]; a[740:] = a[738]
    sc = Glide(im, a, 90); n = 203
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); lamps = [(863,318,190,.10,11),(1143,522,70,.10,12),(108,592,110,.10,13)]
    def fr(i):
        e = smoother(i / (n - 1)); M = cam(lerp(box(384,48,960), box(56,32,1250), e)); b = breath(i, 3.9)
        o = sc.comp(M, move(dx=5 * (1 - e) - 2, dy=1.2 * (1 - b), scale=1 + .007 * b, about=(430, 800)))
        for cx, cy, r, k, sd in lamps:
            p = M @ np.array([cx, cy, 1.]); R2 = (r * M[0, 0]) ** 2; g = 1 + k * noise(i, sd) * np.exp(-((xx - p[0]) ** 2 + (yy - p[1]) ** 2) / R2 * 2)
            o = o * g[..., None]
        return o
    return n, fr


def title():
    import tempfile
    sys.path.insert(0, str(HERE.parents[4] / 'skills/earnalism-audiovisual/software/scripts')); import bookend_collage as bc
    tiles = {'elder': ('stills/adopt-f01s019-stills-107c4d9f2b/f01s019-16--c1.png', (0,6,1344)), 'narrator': ('stills/stills-ed96d9b7-c2of4/f01s011-19--c1.png', (60,64,1140)),
             'friend': ('stills/stills-ed96d9b7-c3of4/f01s022-3--c1.png', (0,6,1344)), 'hall': ('stills/stills-d1178c77/f01s001-3--c1.png', (0,6,1344)),
             'lamp': ('stills/stills-c6f3e085/f01s002-3--c1.png', (0,6,1344)), 'village': ('stills/stills-ed96d9b7-c2of4/f01s015-3--c1.png', (566,268,778))}
    def tile(k):
        p, (x, y, w) = tiles[k]; b = box(x, y, w); im = load(p)[int(b[1]):int(b[3]), int(b[0]):int(b[2])]
        if w < 960: im = np.clip(enlarge(im), 0, 255).astype(np.uint8)
        return cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA if w >= 960 else cv2.INTER_AREA)
    def row(ks):
        r = np.full((540, 970 * len(ks), 3), (220, 238, 247), np.float32)
        for j, k in enumerate(ks): r[:, j * 970:j * 970 + 960] = tile(k)
        return r
    r1, r2 = row(['elder', 'narrator', 'friend']), row(['hall', 'lamp', 'village'])
    with tempfile.TemporaryDirectory(dir=str(HERE)) as t:
        bc.overlay(Path(t) / 'x.png', 'ঠাকুর্দ্দা', 'রবীন্দ্রনাথ ঠাকুর'); tx = cv2.imread(str(Path(t) / 'x.png'), -1).astype(np.float32)
    rows = np.arange(H, dtype=np.float32); tx[..., 3] *= np.clip(np.minimum((rows - 300) / 70, (780 - rows) / 70), 0, 1)[:, None] ** 1.5   # the text panel fades out above and below
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vg = 1 - .22 * np.clip(((xx - 960) / 1100) ** 2 + ((yy - 540) / 620) ** 2, 0, 1.6)
    lx = 970 + 960 * .55; n = 111
    def fr(i):
        d = i / FPS * 60; o = np.empty((H, W, 3), np.float32); f = lambda r, x: cv2.warpAffine(r, np.float32([[1, 0, -x], [0, 1, 0]]), (W, 540), flags=cv2.INTER_LINEAR)
        x2 = r2.shape[1] - 1920 - d; o[:540] = f(r1, d); o[540:] = f(r2, x2)
        o = o * (1 + .07 * noise(i, 21) * np.exp(-((xx - (lx - x2)) ** 2 + (yy - 540 - 220) ** 2) / 210. ** 2))[..., None]
        o = np.clip(o * .80 - 6, 0, 255) * vg[..., None]
        a = tx[..., 3:] / 255 * min(1., max(0., (i / FPS - .3) / .7)); return o * (1 - a) + tx[..., :3] * a
    return n, fr


CLIPS = {'THK-F4-S9-canon-v2': s9, 'THK-F4-S10-ganesh-v2': s10, 'THK-F4-S12-run-v2': s12, 'THK-F4-S13-bow-v2': s13, 'THK-F4-S21-10-guest-v2': s21, 'THK-F1-title-collage-v2': title}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('ids', nargs='+'); ap.add_argument('--out', required=True); ap.add_argument('--frames'); ap.add_argument('--onset', type=int, default=130)
    a = ap.parse_args()
    for c in a.ids:
        n, fr = CLIPS[c](a.onset) if c.endswith('run-v2') else CLIPS[c]()
        if a.frames:
            fs = [fr(min(n - 1, int(x))) for x in a.frames.split(',')]
            cv2.imwrite(f'{a.out}/{c}.png', np.vstack([np.hstack([np.clip(f + .5, 0, 255).astype(np.uint8) for f in fs[j:j + 2]]) for j in range(0, len(fs) // 2 * 2, 2)])); continue
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '24', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-r', '24', f'{a.out}/{c}.mp4'], stdin=subprocess.PIPE)
        for i in range(n): p.stdin.write(np.clip(fr(i) + .5, 0, 255).astype(np.uint8).tobytes())
        p.stdin.close(); assert p.wait() == 0; print(c, n, flush=True)


if __name__ == '__main__': main()
