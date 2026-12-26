#!/usr/bin/env python3
"""Shared steps of batch h2: line-keeping enlargement, cut-outs, plates and a layered renderer. OpenCV and numpy only."""
import cv2
import numpy as np

W, H, FPS, S = 1920, 1080, 24, 2          # S: enlargement of a 1344x768 still before any camera


def enlarge(im, it=6):
    """2x Lanczos, then a shock filter: steepens the slope of an edge where it stands, moves nothing by more than half a pixel."""
    u = cv2.resize(im, None, fx=S, fy=S, interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    for _ in range(it):
        g = cv2.GaussianBlur(cv2.cvtColor(u, cv2.COLOR_BGR2GRAY), (0, 0), 1.3)
        gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(g, cv2.CV_32F, 0, 1, scale=.125)
        gxx, gyy, gxy = cv2.Sobel(gx, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(gy, cv2.CV_32F, 0, 1, scale=.125), cv2.Sobel(gx, cv2.CV_32F, 0, 1, scale=.125)
        s = -np.tanh((gx * gx * gxx + 2 * gx * gy * gxy + gy * gy * gyy) / (gx * gx + gy * gy + 1e-3) * 1.5)
        k = np.ones((3, 3), np.uint8)
        up, dn = cv2.dilate(u, k) - u, u - cv2.erode(u, k)
        s = s[..., None]
        u += .18 * np.where(s > 0, s * up, s * dn)
    return np.clip(u, 0, 255)


def cut(im, outer, inner=(), it=6, keep_holes=3000):
    """Figure mask by GrabCut inside a hand-placed outline."""
    m = np.full(im.shape[:2], cv2.GC_BGD, np.uint8)
    cv2.fillPoly(m, [np.array(outer, np.int32)], cv2.GC_PR_FGD)
    for p in inner:
        k = np.zeros_like(m); cv2.fillPoly(k, [np.array(p, np.int32)], 1); m[k > 0] = cv2.GC_FGD
    b, f = np.zeros((1, 65)), np.zeros((1, 65)); cv2.setRNGSeed(1)
    cv2.grabCut(im, m, None, b, f, it, cv2.GC_INIT_WITH_MASK)
    a = ((m == 1) | (m == 3)).astype(np.uint8)
    n, l, s, _ = cv2.connectedComponentsWithStats(a); a = (l == 1 + np.argmax(s[1:, 4])).astype(np.uint8)
    n, l, s, _ = cv2.connectedComponentsWithStats(1 - a, connectivity=4)
    for i in range(1, n):
        if s[i, 4] < keep_holes: a[l == i] = 1
    return a


def poly(shape, *ps, feather=0):
    m = np.zeros(shape[:2], np.uint8)
    for p in ps: cv2.fillPoly(m, [np.round(np.array(p, np.float32) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
    m = m.astype(np.float32) / 255
    return cv2.GaussianBlur(m, (0, 0), feather) if feather else m


def ring_plate(im, mask, grow=3, reach=24):
    """The still with a band just inside the figure's edge replaced by its surroundings, for moves of a few pixels."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1,) * 2)
    big = cv2.dilate(mask, k)
    k2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * reach + 1,) * 2)
    band = big & (1 - cv2.erode(mask, k2))
    src = im.copy(); src[(big > 0) & (band == 0)] = 0
    return cv2.inpaint(im, (big).astype(np.uint8) * 255, 5, cv2.INPAINT_TELEA) if reach >= 999 else _band(im, big, band)


def _band(im, big, band):
    """Fill the band outward-in from the nearest background pixel, then soften along it."""
    d, lab = cv2.distanceTransformWithLabels(big, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(big == 0); lut = np.zeros((lab.max() + 1, 2), np.int32); lut[lab[ys, xs]] = np.stack([ys, xs], 1)
    p = lut[lab]; f = im[p[..., 0], p[..., 1]]
    fs = cv2.GaussianBlur(f, (0, 0), 3)
    o = im.copy(); o[big > 0] = fs[big > 0]
    return o


def cam(box):
    """still pixels -> output pixels"""
    x0, y0, x1, y1 = box; k = W / (x1 - x0)
    return np.array([[k, 0, -x0 * k], [0, k, -y0 * k], [0, 0, 1]], np.float64)


def move(dx=0, dy=0, scale=1, rot=0, about=(0, 0)):
    c, s = np.cos(np.radians(rot)) * scale, np.sin(np.radians(rot)) * scale; ax, ay = about
    return np.array([[c, s, ax - c * ax - s * ay + dx], [-s, c, ay + s * ax - c * ay + dy], [0, 0, 1]], np.float64)


_UP = np.array([[S, 0, (S - 1) / 2], [0, S, (S - 1) / 2], [0, 0, 1]], np.float64)


def warp(img, M, border=cv2.BORDER_REFLECT):
    """img at S x still size, M in still pixels"""
    A = (np.array([[1, 0, -.5], [0, 1, -.5], [0, 0, 1.]]) @ M @ np.array([[1, 0, .5], [0, 1, .5], [0, 0, 1.]]) @ np.linalg.inv(_UP))[:2]
    return cv2.warpAffine(img, A, (W, H), flags=cv2.INTER_CUBIC, borderMode=border)


def soft(mask):
    a = cv2.resize(mask.astype(np.float32), None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
    return np.clip((cv2.GaussianBlur(a, (0, 0), 1.6) - .5) * 1.6 + .5, 0, 1)


def smoother(t):
    t = min(1., max(0., t)); return t * t * t * (t * (6 * t - 15) + 10)


def lerp(a, b, e): return [x + (y - x) * e for x, y in zip(a, b)]


def box(x, y, w): return [x, y, x + w, y + w * 9 / 16]


def blink_at(i, frames, length=7):
    """0 open .. 1 shut"""
    for f in frames:
        t = (i - f) / length
        if 0 <= t <= 1: return float(np.sin(np.pi * min(1, t * 1.0)) ** .7)
    return 0.
