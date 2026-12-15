#!/usr/bin/env python3
"""Turn a line drawing into a "being hand-drawn" video: ink grows along each stroke, a pencil nib rides the front.

usage: python3 scripts/sketch_reveal.py LINEART.png OUT.mp4 [--seconds 5] [--fps 24] [--size 1280x720]
                                         [--label "TEXT"] [--paper aged|plain] [--seed N]
Input: dark ink on a light or transparent background. The stroke mask is split into connected components; the big
ones (the outline) are drawn first, the small ones (details) after, top to bottom. Inside a component a breadth-first
distance from its top pixel (written here with numpy, 8-connected) says when each pixel appears, so the line grows
along the stroke instead of wiping. Paper, grain and ink texture depend only on --seed. The drawing is held about one
second at the end and the optional label fades in under it. Numpy, Pillow, cv2 and ffmpeg only; no network.
"""
import argparse, hashlib, os, subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

INK = np.array([34, 42, 72], np.float32) / 255      # ink-blue
FONTS = ["/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
         "/usr/share/fonts/truetype/freefont/FreeSerif.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"]
HOLD, FADE, LIFT = 1.2, 0.4, 14.0     # seconds after the last stroke, label fade seconds, pen-lift cost in pixels


def load_ink(path, size, label=False, cx=0.5):
    """Ink strength 0..1 of the drawing, cropped to its box and fitted into a size[1] x size[0] frame."""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im, np.float32) / 255
    dark = 1 - a[..., :3].mean(-1)
    s = a[..., 3] * dark if a[..., 3].min() < 0.99 else dark   # transparent: ink is the alpha; opaque: darkness
    s = np.clip((s - 0.04) * 1.5, 0, 1)
    ys, xs = np.nonzero(s > 0.05)
    if len(ys) == 0:
        raise SystemExit("no ink found in " + path)
    s = s[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    w, h = size
    box_w, box_h = int(w * 0.8), int(h * (0.82 if label else 0.9))
    k = min(box_w / s.shape[1], box_h / s.shape[0])
    s = cv2.resize(s, (max(1, round(s.shape[1] * k)), max(1, round(s.shape[0] * k))), interpolation=cv2.INTER_AREA)
    out = np.zeros((h, w), np.float32)
    top = int(h * 0.02) if label else (h - s.shape[0]) // 2
    left = min(max(0, int(w * cx - s.shape[1] / 2)), w - s.shape[1])
    out[top:top + s.shape[0], left:left + s.shape[1]] = s
    out[out <= 0.05] = 0                                 # fringe below the ink threshold is paper, so the last frame is exact
    return out


def geodesic(mask):
    """Order components and give every ink pixel a time tau (pixels of pen travel). Returns tau, paths, total."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    h, w = mask.shape
    area = stats[:, cv2.CC_STAT_AREA]
    if n < 2:                                           # nothing to draw in this layer
        return np.full((h, w), np.inf, np.float32), [(0.0, 0.0, (0, 0), (0, 0))], 0.0
    big = area[1:].max() * 0.15
    order = sorted(range(1, n), key=lambda i: (0, -area[i], i) if area[i] >= big
                   else (1, stats[i, cv2.CC_STAT_TOP], stats[i, cv2.CC_STAT_LEFT], i))
    pw = w + 2                                          # padded by one pixel so neighbours never wrap
    ink = np.zeros((h + 2, pw), bool)
    ink[1:-1, 1:-1] = mask
    ink, seen = ink.ravel(), np.zeros((h + 2) * pw, bool)
    nbr = np.array([-pw - 1, -pw, -pw + 1, -1, 1, pw - 1, pw, pw + 1], np.int64)
    tau = np.full((h + 2) * pw, np.inf, np.float32)
    dt = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3)
    t0, paths = 0.0, []
    for i in order:
        sel = lab == i
        ys, xs = np.nonzero(sel)                        # raster order: topmost pixel, then leftmost, starts the pen
        px = (ys + 1) * pw + xs + 1
        front, d, last = px[:1], 0, px[0]
        seen[front] = True
        tau[front] = t0
        while True:
            cand = (front[:, None] + nbr[None, :]).ravel()
            cand = np.unique(cand[ink[cand] & ~seen[cand]])
            if cand.size == 0:
                break
            d += 1
            seen[cand] = True
            tau[cand] = t0 + d
            front, last = cand, cand[len(cand) // 2]
        length = max(d + 1.0, len(px) / max(1.0, 2.0 * float(dt[sel].mean())))   # branchy components take longer
        tau[px] = t0 + (tau[px] - t0) * (length / (d + 1.0))
        paths.append((t0, t0 + length, (int(xs[0]), int(ys[0])), divmod(int(last), pw)[::-1]))
        t0 += length + LIFT
    paths = [(a, b, p0, (p1[0] - 1, p1[1] - 1)) for a, b, p0, p1 in paths]
    return tau.reshape(h + 2, pw)[1:-1, 1:-1].copy(), paths, t0 - LIFT


def paper(size, kind, rng):
    w, h = size
    if kind == "plain":
        base, edge, blot = np.array([232, 229, 220.]), np.array([212, 209, 200.]), 3.0
    else:
        base, edge, blot = np.array([236, 224, 198.]), np.array([206, 176, 128.]), 5.0   # warm ochre toned
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / 1.41
    vig = np.clip(r, 0, 1)[..., None] ** 2.2
    low = cv2.resize(rng.normal(0, 1, (6, 8)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    fine = rng.normal(0, 1, (h, w)).astype(np.float32)
    grain = cv2.GaussianBlur(fine, (0, 0), 0.8) * 3.2
    fibre = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 6) * 40
    img = base * (1 - vig) + edge * vig + (low * blot + grain + fibre)[..., None]
    return np.clip(img, 0, 255).astype(np.float32)


def label_layer(text, size, top, cx=0.5):
    """Name in tracked capitals; "A|b" puts a smaller second line (for example "illustration") under it."""
    w, h = size
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    path = next((f for f in FONTS if os.path.exists(f)), None)
    maxw = 2 * min(cx, 1 - cx) * w * 0.94
    y = top
    for k, line in enumerate(text.upper().split("|")):
        size_px = int(h * (0.05 if k == 0 else 0.03))
        while True:
            font = ImageFont.truetype(path, size_px) if path else ImageFont.load_default()
            track = font.size * 0.22
            widths = [d.textlength(c, font=font) + track for c in line]
            if sum(widths) - track <= maxw or size_px <= 10:
                break
            size_px -= 2
        x = w * cx - (sum(widths) - track) / 2
        for c, cw in zip(line, widths):
            d.text((x, y), c, fill=255, font=font)
            x += cw
        y += int(font.size * 1.35)
    d.line([(w * cx - w * 0.05, top - h * 0.02), (w * cx + w * 0.05, top - h * 0.02)], fill=190, width=max(1, h // 360))
    return np.asarray(img, np.float32) / 255


def nib(img, x, y, scale, alpha):
    """A small pencil, tip at (x, y), leaning up and to the right."""
    ang = np.deg2rad(-58)
    ux, uy = np.cos(ang), np.sin(ang)
    px, py = -uy, ux
    def pt(l, o):
        return [int((x + ux * l + px * o) * 16), int((y + uy * l + py * o) * 16)]
    L, W = 58 * scale, 4.6 * scale
    ov = img.copy()
    for pts, col in ([[pt(0, 0), pt(14 * scale, -W * .5), pt(14 * scale, W * .5)], (60, 56, 64)],
                     [[pt(14 * scale, -W * .5), pt(L, -W), pt(L, W), pt(14 * scale, W * .5)], (150, 110, 50)],
                     [[pt(L, -W), pt(L + 8 * scale, -W), pt(L + 8 * scale, W), pt(L, W)], (120, 120, 126)]):
        cv2.fillPoly(ov, [np.array(pts, np.int32)], col, cv2.LINE_AA, 4)
    return img * (1 - alpha) + ov * alpha


def lic(noise, ang, length=16):
    """Line integral convolution: average the noise along the flow (direction angle ang), both ways, so it streaks along form."""
    h, w = noise.shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    fx, fy = np.cos(ang).astype(np.float32), np.sin(ang).astype(np.float32)
    acc, cnt = noise.copy(), 1.0
    for sgn in (1.0, -1.0):
        px, py = gx.copy(), gy.copy()
        dx, dy = fx * sgn, fy * sgn
        for _ in range(length):
            vx = cv2.remap(fx, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            vy = cv2.remap(fy, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            flip = np.where(vx * dx + vy * dy < 0, -1.0, 1.0).astype(np.float32)   # keep the direction continuous
            dx, dy = vx * flip, vy * flip
            px, py = px + dx, py + dy
            acc += cv2.remap(noise, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            cnt += 1
    return acc / cnt


def rank01(a):
    """Rank-normalise to a uniform 0..1 (so a darkness d inks a fraction d of the pixels)."""
    o = np.argsort(a.ravel(), kind="stable")
    r = np.empty(o.size, np.float32)
    r[o] = np.linspace(0, 1, o.size, dtype=np.float32)
    return r.reshape(a.shape)


def subject_weight(g8):
    """Soft 0..1 weight of the subject against the background (GrabCut on a small copy), so the backdrop is left nearly blank."""
    h, w = g8.shape
    k = 240.0 / w
    sm = cv2.resize(g8, (240, max(8, round(h * k))), interpolation=cv2.INTER_AREA)
    sh, sw = sm.shape
    tex = cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.GaussianBlur(sm, (0, 0), 1), cv2.CV_32F)), (0, 0), 3)
    tex = np.clip(tex / max(np.percentile(tex, 99), 1e-3) * 255, 0, 255).astype(np.uint8)
    img = cv2.merge([sm, cv2.GaussianBlur(sm, (0, 0), 4), tex])
    m = np.full((sh, sw), cv2.GC_PR_BGD, np.uint8)
    m[int(.1 * sh):int(.98 * sh), int(.1 * sw):int(.9 * sw)] = cv2.GC_PR_FGD
    m[int(.35 * sh):int(.9 * sh), int(.3 * sw):int(.75 * sw)] = cv2.GC_FGD
    m[:int(.04 * sh)] = cv2.GC_BGD
    m[:, :int(.03 * sw)] = cv2.GC_BGD
    try:
        cv2.setRNGSeed(0)
        cv2.grabCut(img, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return np.ones((h, w), np.float32)
    s = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.float32)
    return cv2.GaussianBlur(cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR), (0, 0), 5)


def despeckle(a, thr, min_area):
    """Zero the isolated specks of a map: keep only connected parts of (a > thr) that cover at least min_area pixels."""
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > thr).astype(np.uint8), connectivity=8)
    keep = np.zeros(n, bool)
    keep[1:] = st[1:, cv2.CC_STAT_AREA] >= min_area
    return a * cv2.dilate(keep[lab].astype(np.uint8), np.ones((3, 3), np.uint8))


def photo_maps(g, rng):
    """From a grey photo (0..1, one head-and-shoulders crop) build the pencil layers: darkness maps and edge masks."""
    h, w = g.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w * 0.5) / (w * 0.52)) ** 2 + ((yy - h * 0.42) / (h * 0.66)) ** 2)
    M = np.clip((1.12 - r) / 0.5, 0, 1) ** 1.2                      # the vignette: the pencil fades out toward the edges
    M *= np.clip((h - yy) / (h * 0.2), 0, 1) * np.clip(np.minimum(xx, w - xx) / (w * 0.14), 0, 1)
    M *= 0.1 + 0.9 * subject_weight((g * 255).astype(np.uint8))
    g = 0.5 * g + 0.5 * cv2.createCLAHE(1.4, (3, 3)).apply((g * 255).astype(np.uint8)).astype(np.float32) / 255
    tone = cv2.GaussianBlur(g, (0, 0), 1.8)
    dk = 1 - tone
    lo, hi = np.percentile(dk[M > 0.5], [3, 99])
    dk = np.clip((dk - lo) / (hi - lo), 0, 1) ** 1.4 * M
    # flow along form: structure tensor of the smoothed tone, doubled-angle averaging, biased to a default diagonal
    sm = cv2.GaussianBlur(g, (0, 0), 2.0)
    gx, gy = cv2.Sobel(sm, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(sm, cv2.CV_32F, 0, 1, ksize=3)
    c2 = cv2.GaussianBlur(gx * gx - gy * gy, (0, 0), 7)
    s2 = cv2.GaussianBlur(2 * gx * gy, (0, 0), 7)
    mag = np.hypot(c2, s2)
    k = np.percentile(mag, 60)
    c2, s2 = c2 + k * np.cos(2 * np.deg2rad(-35)), s2 + k * np.sin(2 * np.deg2rad(-35))
    ang = 0.5 * np.arctan2(s2, c2) + np.pi / 2                       # strokes run along the isophotes
    noise = rng.random((h, w)).astype(np.float32)
    layers = {}
    for name, rot, gain, off, ln, amp in (("h1", 0.0, 1.5, 0.06, 18, 0.5), ("h2", np.deg2rad(58), 1.5, 0.42, 14, 0.42),
                                         ("h3", np.deg2rad(-24), 1.6, 0.66, 11, 0.45)):
        u = rank01(lic(rng.random((h, w)).astype(np.float32), ang + rot, ln))
        d = np.clip((dk - off) * gain, 0, 1)
        layers[name] = cv2.GaussianBlur(amp * np.clip((d - u) / 0.12 + 0.5, 0, 1) * (d > 0), (0, 0), 0.55)
    smudge = cv2.GaussianBlur(dk, (0, 0), 2.6)
    layers["base"] = 0.6 * np.clip((smudge - 0.04) * 1.25, 0, 1) ** 1.2 * (0.75 + 0.25 * cv2.GaussianBlur(noise, (0, 0), 0.9) * 3)
    dog = cv2.GaussianBlur(g, (0, 0), 1.6) - cv2.GaussianBlur(g, (0, 0), 3.4)
    e = np.clip(-dog / np.percentile(-dog[M > 0.5], 97), 0, 1) * np.clip(M * 1.6, 0, 1)
    layers["line"] = 0.62 * despeckle(np.clip((e - 0.38) / 0.35, 0, 1), 0.3, 40)
    layers["dark"] = 0.55 * despeckle(np.clip((e - 0.70) / 0.3, 0, 1), 0.3, 60)
    hl = np.clip((tone - np.percentile(tone[M > 0.5], 88)) / 0.1, 0, 1) * M
    layers["lift"] = cv2.GaussianBlur(hl, (0, 0), 3.0)
    return layers, M


def geo_nib(paths, ts, ti, width, u):
    """Where the nib tip is: at the growing front, or travelling between strokes while the pen is lifted."""
    for k, (a, b, p0, p1) in enumerate(paths):
        if u < a:
            q = paths[k - 1][3] if k else p0
            f = min(1.0, max(0.0, (u - a + LIFT) / LIFT))
            return q[0] + (p0[0] - q[0]) * f, q[1] + (p0[1] - q[1]) * f
        if u <= b:
            lo, hi = np.searchsorted(ts, [u - 2, u], side="right")
            if hi > lo:
                y, x = divmod(int(ti[lo + (hi - lo) // 2]), width)
                return x, y
            return p0
    return paths[-1][3]


def sorted_tau(tau):
    v = np.flatnonzero(np.isfinite(tau.ravel()))
    o = np.argsort(tau.ravel()[v], kind="stable")
    return v[o], tau.ravel()[v][o]


class Sketch:
    """Line-art mode: the ink of a drawing grows along each stroke."""
    ink = INK

    def _common(self, size, seconds, fps, label, kind, seed):
        self.size, self.fps, self.label, self.seed = size, fps, label, seed
        self.n = max(2, round(seconds * fps))
        self.draw_end = max(seconds * 0.5, seconds - HOLD)
        self.rng = np.random.default_rng(seed)
        self.paper = paper(size, kind, self.rng)
        w, h = size
        self.tex = 0.86 + 0.14 * cv2.GaussianBlur(self.rng.random((h, w)).astype(np.float32), (0, 0), 1.2) * 3.5

    def __init__(self, path, size=(1280, 720), seconds=5.0, fps=24, label=None, kind="aged", seed=0, cx=0.5):
        self._common(size, seconds, fps, label, kind, seed)
        self.s = load_ink(path, size, bool(label), cx)
        self.tau, self.paths, self.total = geodesic(self.s > 0.05)
        h = size[1]
        ys, xs = np.nonzero(self.s > 0.05)
        self.bottom = int(ys.max())
        self.lab = label_layer(label, size, min(h - int(h * 0.08), self.bottom + int(h * 0.055)), cx) if label else None
        self._ti, self._ts = sorted_tau(self.tau)

    def progress(self, i):
        x = min(1.0, i / self.fps / self.draw_end)
        return (0.35 * x + 0.65 * (0.5 - 0.5 * np.cos(np.pi * x))) * (self.total + 1.5)

    def ink_alpha(self, i):
        u = self.progress(i)
        return self.s * np.clip(u - self.tau + 1, 0, 1)

    def nib_pos(self, u):
        return geo_nib(self.paths, self._ts, self._ti, self.s.shape[1], u)

    def nib_state(self, i):
        na = min(1.0, max(0.0, (self.draw_end + 0.2 - i / self.fps) / 0.2))
        return (*self.nib_pos(self.progress(i)), na)

    def frame(self, i):
        a = self.ink_alpha(i)[..., None] * self.tex[..., None]
        img = self.paper * (1 - a) + self.paper * self.ink * a
        if self.lab is not None:
            f = np.clip((i / self.fps - self.draw_end) / FADE, 0, 1)
            la = (self.lab * f)[..., None]
            img = img * (1 - la) + img * self.ink * 1.15 * la
        x, y, na = self.nib_state(i)
        if na > 0:
            img = nib(img, x, y, self.size[1] / 480, 0.95 * na)
        return np.clip(img, 0, 255).astype(np.uint8)

    def frames(self):
        for i in range(self.n):
            yield self.frame(i)


# photo mode: when each layer is drawn, as fractions of the drawing time (contours, mid-tones, deep shadows, highlight lift)
STAGES = {"line": (0.0, 0.30), "base": (0.26, 0.58), "h1": (0.28, 0.62), "h2": (0.44, 0.72), "h3": (0.66, 0.88),
          "dark": (0.70, 0.93), "lift": (0.90, 1.0)}
GRAPHITE = np.array([62, 64, 74], np.float32) / 255


def load_photo(path, size, crop, label, cx):
    """Grey crop of a photograph (transparent areas count as white), fitted into the left part of the frame."""
    a = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255
    rgb = a[..., :3] * a[..., 3:] + (1 - a[..., 3:])
    g = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    h, w = g.shape
    x0, y0, x1, y1 = crop
    g = g[int(y0 * h):max(int(y1 * h), int(y0 * h) + 8), int(x0 * w):max(int(x1 * w), int(x0 * w) + 8)]
    fw, fh = size
    k = min(fw * 0.5 / g.shape[1], fh * (0.76 if label else 0.9) / g.shape[0])
    g = cv2.resize(g, (max(8, round(g.shape[1] * k)), max(8, round(g.shape[0] * k))), interpolation=cv2.INTER_AREA)
    top, left = int(fh * 0.02), min(max(0, int(fw * cx - g.shape[1] / 2)), fw - g.shape[1])
    return g, top, left


class PhotoSketch(Sketch):
    """Photo mode: a graphite portrait drawn the way a draughtsman works (contour, mid-tones, darks, highlight lift)."""
    ink = GRAPHITE

    def __init__(self, path, size=(1280, 720), seconds=7.0, fps=24, label=None, kind="aged", seed=0, cx=0.3,
                 crop=(0, 0, 1, 1)):
        self._common(size, seconds, fps, label, kind, seed)
        g, self.top, self.left = load_photo(path, size, crop, bool(label), cx)
        self.bh, self.bw = g.shape
        self.L, _ = photo_maps(g, np.random.default_rng(seed + 1))
        yy, xx = np.mgrid[0:self.bh, 0:self.bw].astype(np.float32)
        noise = lambda r, c: cv2.resize(self.rng.random((r, c)).astype(np.float32), (self.bw, self.bh), interpolation=cv2.INTER_CUBIC)
        sweeps = {"base": (0.3 * yy / self.bh + 0.7 * noise(7, 6), 3.0)}          # shading builds up in soft patches
        for name in ("h1", "h2", "h3"):                                            # hatching is laid down in sweeps
            raw = 0.55 * yy / self.bh + 0.2 * xx / self.bw + 0.25 * noise(8, 7)
            sweeps[name] = (raw, 8.0)
        self.sweep = {}
        for name, (raw, S) in sweeps.items():
            self.sweep[name] = ((raw - raw.min()) / (raw.max() - raw.min()), S)
        self.geo = {}
        for name in ("line", "dark"):
            tau, paths, total = geodesic(self.L[name] > 0.05)
            ti, ts = sorted_tau(tau)
            self.geo[name] = (tau / max(total, 1.0), paths, total, ti, ts)
        self.s = self._alpha(1.0)
        self._inked = {n: sorted_tau(np.where(self.s > 0.1, tn, np.inf)) for n, (tn, _) in self.sweep.items()}
        self.bottom = self.top + self.bh
        self.lab = label_layer(label, size, self.bottom + int(size[1] * 0.05), cx) if label else None
        self.tex = self.tex[self.top:self.top + self.bh, self.left:self.left + self.bw]

    def _local(self, name, p):
        a, b = STAGES[name]
        return float(np.clip((p - a) / (b - a), 0, 1))

    def _alpha(self, p):
        """Ink alpha (box-sized) at overall drawing progress p in 0..1."""
        rest, lift = np.ones((self.bh, self.bw), np.float32), 0.0
        for name, a in self.L.items():
            loc = self._local(name, p)
            if name == "lift":
                lift = loc * a
                continue
            if name in self.geo:
                tn, S = self.geo[name][0], max(self.geo[name][2], 1.0)
            else:
                tn, S = self.sweep[name]
            r = np.clip((loc * (1 + 2 / S) - tn) * S, 0, 1)
            rest *= 1 - np.clip(a, 0, 1) * r
        return ((1 - rest) * (1 - 0.55 * lift)).astype(np.float32)

    def _p(self, i):
        x = min(1.0, i / self.fps / self.draw_end)
        return 0.3 * x + 0.7 * (0.5 - 0.5 * np.cos(np.pi * x))

    def ink_alpha(self, i):
        out = np.zeros((self.size[1], self.size[0]), np.float32)
        out[self.top:self.top + self.bh, self.left:self.left + self.bw] = self._alpha(self._p(i))
        return out

    def nib_state(self, i):
        p = self._p(i)
        live = [n for n in STAGES if n != "lift" and STAGES[n][0] <= p < STAGES[n][1]]
        na = float(np.clip((0.97 - p) / 0.04, 0, 1)) if p > 0 else 1.0
        if not live:
            live = ["line"] if p < 0.5 else ["h3"]
        name = max(live, key=lambda n: STAGES[n][0])
        loc = self._local(name, p)
        if name in self.geo:
            _, paths, total, ti, ts = self.geo[name]
            x, y = geo_nib(paths, ts, ti, self.bw, loc * total)
        else:
            ti, ts = self._inked[name]
            lo, hi = np.searchsorted(ts, [loc - 0.015, loc + 0.015])
            if hi <= lo:
                lo, hi = max(0, min(lo, len(ts) - 1)), max(1, min(len(ts), lo + 1))
            xs = ti[lo:hi] % self.bw
            want = (0.5 + 0.5 * np.sin(loc * 2 * np.pi * 14)) * self.bw
            k = lo + int(np.argmin(np.abs(xs - want)))
            y, x = divmod(int(ti[k]), self.bw)
        return self.left + x, self.top + y, na

    def frame(self, i):
        a = np.zeros((self.size[1], self.size[0]), np.float32)
        box = (slice(self.top, self.top + self.bh), slice(self.left, self.left + self.bw))
        a[box] = self._alpha(self._p(i)) * self.tex
        img = self.paper * (1 - a[..., None]) + self.paper * self.ink * a[..., None]
        if self.lab is not None:
            f = np.clip((i / self.fps - self.draw_end) / FADE, 0, 1)
            la = (self.lab * f)[..., None]
            img = img * (1 - la) + img * self.ink * 1.15 * la
        x, y, na = self.nib_state(i)
        if na > 0:
            img = nib(img, x, y, self.size[1] / 480, 0.95 * na)
        return np.clip(img, 0, 255).astype(np.uint8)


def encode(frames, out, size, fps):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % size,
           "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
           "-threads", "1", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-movflags",
           "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = 0
    for f in frames:
        p.stdin.write(np.ascontiguousarray(f).tobytes())
        n += 1
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description="Reveal a line drawing as if hand-drawn.")
    ap.add_argument("lineart"), ap.add_argument("out")
    ap.add_argument("--seconds", type=float, default=None, help="default 5 (7 with --photo)"), ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--size", default="1280x720"), ap.add_argument("--label", default=None)
    ap.add_argument("--paper", choices=["aged", "plain"], default="aged"), ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--cx", type=float, default=None, help="horizontal centre of the figure and label as a fraction of the width (default 0.5; 0.3 with --photo)")
    ap.add_argument("--photo", action="store_true", help="the input is a photograph: draw it as a graphite portrait")
    ap.add_argument("--crop", default="0,0,1,1", help="with --photo: x0,y0,x1,y1 as fractions of the photograph")
    a = ap.parse_args(argv)
    a.seconds = a.seconds or (7.0 if a.photo else 5.0)
    size = tuple(int(v) // 2 * 2 for v in a.size.lower().split("x"))
    if a.photo:
        sk = PhotoSketch(a.lineart, size, a.seconds, a.fps, a.label, a.paper, a.seed, 0.3 if a.cx is None else a.cx,
                         tuple(float(v) for v in a.crop.split(",")))
    else:
        sk = Sketch(a.lineart, size, a.seconds, a.fps, a.label, a.paper, a.seed, 0.5 if a.cx is None else a.cx)
    n = encode(sk.frames(), a.out, size, a.fps)
    print(os.path.abspath(a.out), n, "frames", hashlib.sha256(open(a.out, "rb").read()).hexdigest())


if __name__ == "__main__":
    main()
