"""Version 7 second pass, lane A: the contract's glyphs as shaded, lit solid shapes with no faces (finding P07), drawn in code.
Same names, anchors (x, y = middle of the foot) and sizes as the line icons in lib.py, so `patch(lib)` swaps them in.
Light comes from the upper right, as on the film's globe.  Maker's code."""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 3                                                   # supersampling of a glyph
LIGHT = np.array((0.55, 0.62, 0.56), np.float32) / np.linalg.norm((0.55, 0.62, 0.56))
BODY = (206, 214, 228)
METAL = (150, 164, 188)
GLASS = (46, 70, 112)
TYRE = (48, 56, 74)
ROCK = (150, 140, 128)
PASS = (91, 184, 240)


def _mask(size, draw):
    m = Image.new("L", size, 0)
    draw(ImageDraw.Draw(m))
    return m


def solid(layer, origin, draw, colour, bevel=10.0, gloss=0.25, grain=0.0, seed=3, ambient=0.34):
    """One rounded solid: draw(d) paints its outline (white) in layer pixels; its edge falls away over `bevel` screen px."""
    m = _mask(layer.size, draw)
    a = np.asarray(m, np.float32) / 255.0
    h = cv2.GaussianBlur(a, (0, 0), bevel * S * 0.55)     # in floating point: an 8-bit blur bands the shading
    h = np.clip((h - 0.5) * 2.0, 0, 1)                  # 0 at the outline, 1 well inside
    h = np.sqrt(h) * bevel * S * 0.9
    gy, gx = np.gradient(h)
    n = np.dstack([-gx, gy, np.ones_like(h)]).astype(np.float32)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ndl = n @ LIGHT
    hv = LIGHT + np.array((0, 0, 1), np.float32)
    hv /= np.linalg.norm(hv)
    spec = np.clip(n @ hv, 0, 1) ** 24 * gloss
    yy = np.mgrid[0:a.shape[0], 0:a.shape[1]][0].astype(np.float32)
    ys = np.flatnonzero(a.max(1) > 0)
    fall = 1.0 - 0.22 * np.clip((yy - ys[0]) / max(ys[-1] - ys[0], 1), 0, 1) if len(ys) else 1.0   # darker toward the ground
    lit = (ambient + (1 - ambient) * np.clip(ndl, 0, 1) * 1.18) * fall
    rgb = np.array(colour, np.float32)[None, None, :] * lit[..., None] + 255.0 * spec[..., None]
    if grain:
        rng = np.random.default_rng(seed)
        noise = rng.standard_normal((a.shape[0] // 6 + 2, a.shape[1] // 6 + 2)).astype(np.float32)
        noise = np.asarray(Image.fromarray(noise, "F").resize((a.shape[1] + 12, a.shape[0] + 12), Image.BICUBIC))[:a.shape[0], :a.shape[1]]
        rgb = rgb * (1 + grain * noise[..., None])
    part = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8), "RGBA")
    layer.alpha_composite(part)


def place(canvas, box, paint, alpha):
    """paint(layer, P) on a supersampled layer of `box` (screen px); P maps screen points into it.  A soft shadow lies under."""
    if alpha <= 0.003:
        return
    ox, oy = int(np.floor(box[0])) - 14, int(np.floor(box[1])) - 14
    fx, fy = box[0] - ox - 14, box[1] - oy - 14
    w, h = int(np.ceil(box[2] - box[0])) + 30, int(np.ceil(box[3] - box[1])) + 30
    lay = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))

    def P(x, y):
        return ((x - ox) * S, (y - oy) * S)
    paint(lay, P)
    small = lay.resize((w, h), Image.LANCZOS)
    sh = Image.new("RGBA", (w, h), (3, 6, 12, 0))
    sh.putalpha(small.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.75)))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(sh)
    out.alpha_composite(small)
    if alpha < 0.999:
        out.putalpha(out.getchannel("A").point(lambda v: int(round(v * alpha))))
    canvas.alpha_composite(out, (ox, oy))


def _poly(P, pts):
    return lambda d: d.polygon([P(*p) for p in pts], fill=255)


def _ell(P, cx, cy, rx, ry=None):
    ry = rx if ry is None else ry
    return lambda d: d.ellipse([*P(cx - rx, cy - ry), *P(cx + rx, cy + ry)], fill=255)


def _rrect(P, x0, y0, x1, y1, r):
    return lambda d: d.rounded_rectangle([*P(x0, y0), *P(x1, y1)], radius=r * S, fill=255)


def _cap(P, pts, width):
    def draw(d):
        xy = [P(*p) for p in pts]
        d.line(xy, fill=255, width=int(width * S), joint="curve")
        r = width * S / 2
        for x, y in xy:
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return draw


def person(canvas, x, y, k=1.0, alpha=1.0, w=6):
    def paint(lay, P):
        X = lambda a, b: (x + k * a, y + k * b)
        for pts, wd in (([X(-9, -78), X(-13, -42), X(-15, -8)], 17), ([X(9, -78), X(13, -42), X(16, -8)], 17)):
            solid(lay, None, _cap(P, pts, wd * k), METAL, bevel=8 * k)
        for pts, wd in (([X(-24, -122), X(-33, -96), X(-33, -68)], 12),):
            solid(lay, None, _cap(P, pts, wd * k), METAL, bevel=6 * k)
        solid(lay, None, _poly(P, [X(-23, -127), X(-14, -135), X(14, -135), X(23, -127), X(21, -96), X(16, -72), X(-16, -72), X(-21, -96)]),
              BODY, bevel=15 * k)
        solid(lay, None, _cap(P, [X(24, -122), X(33, -96), X(34, -68)], 12 * k), BODY, bevel=6 * k)
        solid(lay, None, _ell(P, x, y - 160 * k, 21 * k), BODY, bevel=20 * k, gloss=0.3)
    place(canvas, (x - 46 * k, y - 184 * k, x + 46 * k, y + 2), paint, alpha)


def _wheel(lay, P, cx, cy, r):
    solid(lay, None, _ell(P, cx, cy, r), TYRE, bevel=r * 0.55, gloss=0.12)
    solid(lay, None, _ell(P, cx, cy, r * 0.52), METAL, bevel=r * 0.4, gloss=0.35)
    solid(lay, None, _ell(P, cx, cy, r * 0.16), BODY, bevel=r * 0.12)


def car(canvas, x, y, k=1.0, alpha=1.0, w=6):
    def paint(lay, P):
        X = lambda a, b: (x + k * a, y + k * b)
        solid(lay, None, _poly(P, [X(-78, -60), X(-52, -99), X(-40, -104), X(26, -104), X(42, -98), X(74, -62)]), BODY, bevel=16 * k)
        solid(lay, None, _poly(P, [X(-46, -92), X(-9, -92), X(-9, -66), X(-62, -66)]), GLASS, bevel=4 * k, gloss=0.5)
        solid(lay, None, _poly(P, [X(3, -92), X(30, -92), X(52, -66), X(3, -66)]), GLASS, bevel=4 * k, gloss=0.5)
        body = [X(-114, -28), X(-116, -52), X(-104, -63), X(-72, -68), X(66, -68), X(108, -60), X(119, -46), X(118, -28),
                X(108, -20), X(-106, -20)]
        solid(lay, None, _poly(P, body), BODY, bevel=20 * k, gloss=0.28)
        solid(lay, None, _rrect(P, *X(106, -52), *X(118, -42), 3 * k), (255, 226, 160), bevel=3 * k)
        for wx in (-69, 72):
            solid(lay, None, _ell(P, x + wx * k, y - 22 * k, 25 * k), (24, 30, 44), bevel=6 * k, gloss=0.0)
            _wheel(lay, P, x + wx * k, y - 21 * k, 21 * k)
    place(canvas, (x - 122 * k, y - 108 * k, x + 122 * k, y + 2), paint, alpha)


def boulder(canvas, x, y, k=1.0, alpha=1.0, w=6):
    def paint(lay, P):
        X = lambda a, b: (x + k * a, y + k * b)
        hull = [X(-66, -2), X(-90, -36), X(-68, -88), X(-22, -116), X(32, -106), X(76, -76), X(90, -32), X(68, -2)]
        solid(lay, None, _poly(P, hull), ROCK, bevel=26 * k, gloss=0.08, grain=0.10)
        for pts, c in (([X(-68, -86), X(-22, -115), X(-8, -68), X(-46, -46)], (158, 148, 136)),
                       ([X(-22, -115), X(32, -105), X(40, -54), X(-8, -68)], (182, 172, 158)),
                       ([X(32, -105), X(75, -76), X(40, -54)], (170, 158, 142)),
                       ([X(75, -76), X(89, -33), X(67, -4), X(40, -54)], (122, 112, 102)),
                       ([X(-68, -86), X(-46, -46), X(-64, -4), X(-88, -36)], (104, 96, 90))):
            solid(lay, None, _poly(P, pts), c, bevel=6 * k, gloss=0.06, grain=0.09, seed=int(c[0]), ambient=0.55)
    place(canvas, (x - 94 * k, y - 120 * k, x + 94 * k, y + 2), paint, alpha)


def box_body(canvas, x, y, k=1.0, alpha=1.0, w=6):
    """A solid crate seen a little from the right: front, side and top."""
    def paint(lay, P):
        X = lambda a, b: (x + k * a, y + k * b)
        solid(lay, None, _poly(P, [X(-55, -94), X(-38, -112), X(68, -112), X(51, -94)]), (226, 232, 242), bevel=3 * k, ambient=0.6)
        solid(lay, None, _poly(P, [X(51, -94), X(68, -112), X(68, -18), X(51, 0)]), (124, 138, 164), bevel=3 * k, ambient=0.55)
        solid(lay, None, _rrect(P, *X(-55, -94), *X(51, 0), 6 * k), BODY, bevel=12 * k)
        solid(lay, None, _rrect(P, *X(-40, -79), *X(36, -15), 5 * k), (176, 187, 208), bevel=7 * k)
        solid(lay, None, _ell(P, x - 2 * k, y - 47 * k, 14 * k), (104, 196, 255), bevel=14 * k, gloss=0.55)   # the passenger dot
    place(canvas, (x - 58 * k, y - 116 * k, x + 72 * k, y + 2), paint, alpha)


def bus(canvas, x, y, alpha=1.0, w=6):
    """460 x 200, front to the right (east); the passenger is the blue ball in the second window (no face)."""
    def paint(lay, P):
        solid(lay, None, _rrect(P, x - 240, y - 206, x + 240, y - 36, 34), BODY, bevel=30, gloss=0.3)
        solid(lay, None, _rrect(P, x - 240, y - 72, x + 240, y - 60, 3), (96, 120, 164), bevel=3, ambient=0.6)
        for x0, x1 in ((-214, -146), (-134, -72), (-60, 2), (14, 76), (88, 156)):
            solid(lay, None, _rrect(P, x + x0, y - 182, x + x1, y - 98, 10), GLASS, bevel=8, gloss=0.55)
        solid(lay, None, _rrect(P, x + 172, y - 182, x + 222, y - 98, 14), GLASS, bevel=10, gloss=0.6)
        solid(lay, None, _ell(P, x + 228, y - 60, 8), (255, 226, 160), bevel=5)
        for wx in (-150, 150):
            solid(lay, None, _ell(P, x + wx, y - 34, 40), (24, 30, 44), bevel=8, gloss=0.0)
            _wheel(lay, P, x + wx, y - 30, 30)
    place(canvas, (x - 244, y - 208, x + 244, y + 2), paint, alpha)


def patch(lib):
    lib.person, lib.car, lib.boulder, lib.box_body, lib.bus = person, car, boulder, box_body, bus
