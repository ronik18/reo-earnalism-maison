#!/usr/bin/env python3
"""Batch h6: one old man in S9, S12a and S13 (face.py), and the finishing items of the J4-h5 context review.

    python3 recut6.py <id> [<id> ...] --out <folder> [--frames 0,40]
"""
from face import *


def held(cls, f, *a):
    """runs an earlier batch's clip function and returns its renderer object, mask, frame count and frame function"""
    d = {}; o = cls.__init__
    def g(s, *x, **k): o(s, *x, **k); d['s'], d['m'] = s, x[1]
    cls.__init__ = g
    try: n, fr = f(*a)
    finally: cls.__init__ = o
    return d['s'], cv2.resize(d['m'].astype(np.float32), None, fx=S, fy=S, interpolation=cv2.INTER_LINEAR), n, fr


def s9(g=1.75):
    sc, m, n, fr = held(v2.Glide, v2.s9); f = s9_face(sc.fig); w = cv2.GaussianBlur(1 - cv2.dilate(m, np.ones((5, 5), np.uint8)), (0, 0), 1.5)
    sc.fig = np.clip(tone(f, w, g), 0, 255).astype(sc.fig.dtype); return n, fr


def s10(g=.8):
    sc, m, n, fr = held(v2.Glide, h3.s10); sc.fig = np.clip(tone(sc.fig.astype(np.float32), np.ones(sc.fig.shape[:2], np.float32), g), 0, 255).astype(sc.fig.dtype); return n, fr


def wall(pl):
    """the wall uncovered by the shorter moustache: a pale trace of the old one goes, by a smooth fit to the clean wall around it"""
    x0, x1, y0, y1 = [v * S for v in (770, 905, 235, 385)]; r = pl[y0:y1, x0:x1].astype(np.float32); yy, xx = np.mgrid[0:1:r.shape[0] * 1j, 0:1:r.shape[1] * 1j].astype(np.float32)
    A = np.stack([np.ones_like(xx), xx, yy, xx * xx, xx * yy, yy * yy], -1); ring = (xx < .16) | (xx > .93) | (yy < .12) | (yy > .9); o = pl.astype(np.float32).copy()
    w = np.clip(np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy)) / .14, 0, 1)[..., None]; w = w * w * (3 - 2 * w); fine = r - cv2.GaussianBlur(r, (0, 0), 6)
    f = np.stack([A @ np.linalg.lstsq(A[ring], r[..., c][ring], rcond=None)[0] for c in range(3)], -1) + np.clip(fine, -3, 3); o[y0:y1, x0:x1] = r * (1 - w) + f * w; return o


def s12a(hear=18):
    """as h3's clip, with the new face and collar, and out of breath from the first second"""
    sc, _, _, _ = held(v2.Scene, v2.s12); f, sc.a = s12_face(sc.fig, sc.a); sc.fig = np.clip(s12_collar(f), 0, 255).astype(np.float32)
    sc.plate = wall(sc.plate)
    eyes = [(880.4,247.2,8.5,9.5,0),(927.2,246.2,16,11,0)]; lid = sc.fig[272 * S, 952 * S].tolist(); n = 12 + 138 + 24
    def fr(i):
        t = i / FPS; k = smoother((i - hear + 12) / 30); g = smoother((i - hear) / 120); pant = .5 - .5 * np.cos(6.283 * (.3 * t if i < hear else .3 * hear / FPS + 1.4 * (i - hear) / FPS))
        F = move(dx=k * (.35 + .2 * g) * noise(i, 3, 1.5), dy=.35 * k * noise(i, 5, 1.5) - .8 * k * pant, scale=1 + (.004 + (.006 + .004 * g) * k) * pant, about=(970, 800))
        return sc.comp(cam(lerp(box(352,14,990), box(420,36,890), smoother(i / (n - 1)))), F, blink(sc.fig, eyes, blink_at(i, (hear + 6, hear + 15, 92, 134), 6), lid))
    return n, fr


def s13(dip=30.):
    sc, m, n, _ = held(v2.Glide, v2.s13); f = s13_face(sc.fig, m); yy, xx = np.mgrid[0:f.shape[0], 0:f.shape[1]].astype(np.float32) / S
    h = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV); c = ((h[..., 1] < 85) & (h[..., 2] > 100) & (m > .5) & (yy > 285)).astype(np.float32)
    c = c * (1 - poly(c.shape, P([(596,285),(780,285),(770,345),(700,420),(640,415),(600,360)]), feather=.5))                       # the garment, not the moustache or teeth
    c = cv2.GaussianBlur(c, (0, 0), .9)[..., None]; q = f * np.array([1.40, 1.235, 1.155], np.float32); q = np.where(q > 225, 225 + 20 * (1 - np.exp(-(q - 225) / 20)), q)
    f = f * (1 - c) + q * c; sc.fig = np.clip(f, 0, 255).astype(sc.fig.dtype); eyes = [(648,253.5,19.5,13.5,.03),(736,268.5,17.5,12.5,.03)]; lid = sc.fig[283 * S, 632 * S].tolist()
    def bow(i): return sum(.5 + .5 * np.cos(np.pi * (i - c) / 23.) for c in (32, 82) if abs(i - c) < 23)
    def fr(i):
        b = bow(i); e = smoother(i / (n - 1))
        return sc.comp(cam(lerp(box(304,16,744), box(312,18,730), e)), move(dy=dip * b, scale=1 + .04 * b, about=(680, 420)), blink(sc.fig, eyes, min(1, 1.15 * b ** 2), lid))
    return n, fr


def guest(g=.72, cool=(1.22, 1.03, .90)):
    """as h3's clip, one frame longer, with a whole far eye, a clean ear, and the light of the shot before it"""
    sc, m, _, _ = held(v2.Glide, h3.guest); f = sc.fig.astype(np.float32); skin = np.median(f[215 * S:222 * S, 728 * S:745 * S].reshape(-1, 3), 0)
    f = shape(f, [(710.6,221.5),(716.6,221.5),(717,232),(712,232)], skin * .9)
    f = eye(f, curve([(706.2,211),(706.2,211),(710,209.2),(715.5,209.8),(717,212.5),(716,217),(712,218.8),(708.5,216.8)]), (712.2,213), 4.4, .85, upper=curve([(704.5,211.5),(709.5,208.6),(716,208.8),(718,212)], False), w=1.6)
    f = shape(f, [(836.5,207.6),(843.6,207.6),(844.5,212),(849,217.4),(845,218),(842.5,221),(838,214)], (13, 12, 11), .5)
    # curve on luma that leaves the black coat black: the lift comes in above the coat's level
    Y = np.clip(f @ np.array([.114, .587, .299], np.float32), 1, 255) / 255; lift = Y ** (g - 1); k = np.clip((Y - .05) / .10, 0, 1)[..., None]
    sat = np.clip((f.max(-1) - f.min(-1)) / np.maximum(f.max(-1), 1) / .45, 0, 1)[..., None]; q = f * lift[..., None] * (1 + (np.array(cool, np.float32) - 1) * (.15 + .85 * sat)); q = np.where(q > 225, 225 + 25 * (1 - np.exp(-(q - 225) / 25)), q); f = f * (1 - k) + q * k; sc.fig = np.clip(f, 0, 255).astype(sc.fig.dtype)
    eyes = [(757,196,14,10,-.1),(712,214,7,6,.1)]; lid = sc.fig[185 * S, 790 * S].tolist(); n = 12 + 124 + 12
    def fr(i):
        e = smoother(i / (n - 1)); b = breath(i, 4.2)
        return sc.comp(cam(lerp(box(236,0,960), box(290,4,880), e)), move(dx=6 - 12 * e, dy=2.2 * abs(np.sin(6.283 * .55 * i / FPS)) * (1 - e), scale=1 + .006 * b, about=(880, 820)), blink(sc.fig, eyes, blink_at(i, (52, 112)), lid))
    return n, fr


h3.CLIPS.clear(); h3.CLIPS.update({'THK-F4-S9-canon-v3': s9, 'THK-F4-S10-ganesh-v4': s10, 'THK-F4-S12a-pant-v4': s12a, 'THK-F4-S13-bow-v3': s13, 'THK-F4-S14-guest-v4': guest})
if __name__ == '__main__': h3.main()
