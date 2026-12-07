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
    w, h = size
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    font = next((ImageFont.truetype(f, int(h * 0.05)) for f in FONTS if os.path.exists(f)), ImageFont.load_default())
    text = text.upper()
    track = font.size * 0.22
    widths = [d.textlength(c, font=font) + track for c in text]
    x, y = w * cx - (sum(widths) - track) / 2, top
    for c, cw in zip(text, widths):
        d.text((x, y), c, fill=255, font=font)
        x += cw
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


class Sketch:
    def __init__(self, path, size=(1280, 720), seconds=5.0, fps=24, label=None, kind="aged", seed=0, cx=0.5):
        self.size, self.fps, self.label, self.seed = size, fps, label, seed
        self.n = max(2, round(seconds * fps))
        self.draw_end = max(seconds * 0.5, seconds - HOLD)
        self.s = load_ink(path, size, bool(label), cx)
        self.tau, self.paths, self.total = geodesic(self.s > 0.05)
        self.rng = np.random.default_rng(seed)
        self.paper = paper(size, kind, self.rng)
        h, w = self.s.shape
        self.tex = 0.86 + 0.14 * cv2.GaussianBlur(self.rng.random((h, w)).astype(np.float32), (0, 0), 1.2) * 3.5
        ys, xs = np.nonzero(self.s > 0.05)
        self.bottom = int(ys.max())
        self.lab = label_layer(label, size, min(h - int(h * 0.08), self.bottom + int(h * 0.055)), cx) if label else None
        self.prepare()

    def progress(self, i):
        x = min(1.0, i / self.fps / self.draw_end)
        return (0.35 * x + 0.65 * (0.5 - 0.5 * np.cos(np.pi * x))) * (self.total + 1.5)

    def ink_alpha(self, i):
        u = self.progress(i)
        return self.s * np.clip(u - self.tau + 1, 0, 1)

    def nib_pos(self, u):
        """Where the nib tip is: at the growing front, or travelling between strokes while the pen is lifted."""
        for k, (a, b, p0, p1) in enumerate(self.paths):
            if u < a:
                q = self.paths[k - 1][3] if k else p0
                f = min(1.0, max(0.0, (u - a + LIFT) / LIFT))
                return q[0] + (p0[0] - q[0]) * f, q[1] + (p0[1] - q[1]) * f
            if u <= b:
                lo, hi = np.searchsorted(self._ts, [u - 2, u], side="right")
                if hi > lo:
                    y, x = divmod(int(self._ti[lo + (hi - lo) // 2]), self.s.shape[1])
                    return x, y
                return p0
        return self.paths[-1][3]

    def frame(self, i):
        a = self.ink_alpha(i)[..., None] * self.tex[..., None]
        img = self.paper * (1 - a) + self.paper * INK * a
        if self.lab is not None:
            f = np.clip((i / self.fps - self.draw_end) / FADE, 0, 1)
            la = (self.lab * f)[..., None]
            img = img * (1 - la) + img * INK * 1.15 * la
        u = self.progress(i)
        na = min(1.0, max(0.0, (self.draw_end + 0.2 - i / self.fps) / 0.2))
        if na > 0:
            x, y = self.nib_pos(u)
            img = nib(img, x, y, self.size[1] / 480, 0.95 * na)
        return np.clip(img, 0, 255).astype(np.uint8)

    def prepare(self):
        v = np.flatnonzero(np.isfinite(self.tau.ravel()))
        o = np.argsort(self.tau.ravel()[v], kind="stable")
        self._ti, self._ts = v[o], self.tau.ravel()[v][o]
        return self

    def frames(self):
        for i in range(self.n):
            yield self.frame(i)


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
    ap.add_argument("--seconds", type=float, default=5.0), ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--size", default="1280x720"), ap.add_argument("--label", default=None)
    ap.add_argument("--paper", choices=["aged", "plain"], default="aged"), ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--cx", type=float, default=0.5, help="horizontal centre of the figure and label as a fraction of the width")
    a = ap.parse_args(argv)
    size = tuple(int(v) // 2 * 2 for v in a.size.lower().split("x"))
    sk = Sketch(a.lineart, size, a.seconds, a.fps, a.label, a.paper, a.seed, a.cx)
    n = encode(sk.frames(), a.out, size, a.fps)
    print(os.path.abspath(a.out), n, "frames", hashlib.sha256(open(a.out, "rb").read()).hexdigest())


if __name__ == "__main__":
    main()
