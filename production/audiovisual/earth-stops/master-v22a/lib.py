"""Lane A of version 7: type, diagram marks, arrows and the encoder (copy of master-v21a/lib.py).  Maker's code."""
import hashlib
import json
import math
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import safe

HERE = Path(__file__).resolve().parent
E = HERE.parent
OUT = E / "media/diagram-master-v22a"
W, H, FPS = 1920, 1080, 24
S = 2                                                   # overlay supersampling
FONTS = Path("/usr/share/fonts/opentype/inter")
INK, NOTE, SKY, BRIGHT = (243, 239, 230), (200, 207, 218), (91, 184, 240), (134, 222, 255)
GREY, AMBER, DARK = (160, 176, 198), (244, 176, 64), (4, 8, 16)


def ramp(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def fade(t, t0, dur=0.35):
    return ramp((t - t0) / dur)


@lru_cache(maxsize=None)
def font(weight, px):
    return ImageFont.truetype(str(FONTS / f"Inter-{weight}.otf"), px)


def _rgba(c, a):
    return c[:3] + (int(round(255 * min(max(a, 0), 1))),)


def layer():
    return Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))


def _scaled(im, a):
    if a < 0.999:
        im.putalpha(im.getchannel("A").point(lambda v, k=a: int(round(v * k))))
    return im


def put(canvas, draw, alpha=1.0, halo=1.0, blur=7, glow=None):
    """draw(d) on an empty 2x layer in 1920 coordinates scaled by S; a soft dark halo under it; composited at alpha."""
    if alpha <= 0.003:
        return
    lay = layer()
    draw(ImageDraw.Draw(lay))
    box = lay.getbbox()
    if not box:
        return
    pad = 6 * blur * S // 2
    box = (max(box[0] - pad, 0) // S * S, max(box[1] - pad, 0) // S * S,
           min(box[2] + pad, W * S) // S * S, min(box[3] + pad, H * S) // S * S)
    crop = lay.crop(box).resize(((box[2] - box[0]) // S, (box[3] - box[1]) // S), Image.LANCZOS)
    out = Image.new("RGBA", crop.size, (0, 0, 0, 0))
    if halo > 0:
        m = crop.getchannel("A").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(blur))
        m = m.point(lambda v, k=halo: min(255, int(v * 1.5 * k)))
        sh = Image.new("RGBA", crop.size, DARK + (0,))
        sh.putalpha(m)
        out.alpha_composite(sh)
    if glow:
        g = crop.getchannel("A").filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.7))
        gl = Image.new("RGBA", crop.size, glow + (0,))
        gl.putalpha(g)
        out.alpha_composite(gl)
    out.alpha_composite(crop)
    canvas.alpha_composite(_scaled(out, alpha), (box[0] // S, box[1] // S))


def text_box(xy, s, px, weight="Medium", anchor="ls"):
    b = safe.ink((xy[0] * S, xy[1] * S), s, font(weight, px * S), anchor)
    return tuple(v / S for v in b)


def text(canvas, xy, s, px, weight="Medium", colour=INK, alpha=1.0, anchor="ls", halo=1.0):
    if alpha > 0.003:
        safe.check(text_box(xy, s, px, weight, anchor), s)
    put(canvas, lambda d: d.text((xy[0] * S, xy[1] * S), s, font=font(weight, px * S), fill=colour + (255,), anchor=anchor),
        alpha, halo)


def width(s, px, weight="Medium"):
    return font(weight, px).getlength(s)


def case_tag(canvas, words="Case 1: the ground stops", alpha=1.0):
    """The corner tag exactly where shots 05 and 07 carry it."""
    def draw(d):
        d.rounded_rectangle([111 * S, 68 * S, 857 * S, 149 * S], radius=12 * S, fill=(26, 31, 43, 219),
                            outline=(110, 122, 140, 255), width=2 * S)
        f = font("Medium", 62 * S)
        size = 62
        while f.getlength(words) > 690 * S:
            size -= 1
            f = font("Medium", size * S)
        if alpha > 0.003:
            safe.check(tuple(v / S for v in safe.ink((137 * S, 130 * S), words, f)), words)
        d.text((137 * S, 130 * S), words, font=f, fill=INK + (255,), anchor="ls")
    put(canvas, draw, alpha, halo=0)


def _line(d, pts, colour, w, closed=False):
    xy = [(x * S, y * S) for x, y in pts]
    if closed:
        xy = xy + xy[:2]
    d.line(xy, fill=colour, width=int(round(w * S)), joint="curve")
    r = w * S / 2.0 - 0.5
    for x, y in (xy[0], xy[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=colour)


def _circle(d, c, r, colour, w, fill=None):
    d.ellipse([(c[0] - r - w / 2) * S, (c[1] - r - w / 2) * S, (c[0] + r + w / 2) * S, (c[1] + r + w / 2) * S],
              outline=colour, width=int(round(w * S)), fill=fill)


def _dot(d, c, r, colour):
    d.ellipse([(c[0] - r) * S, (c[1] - r) * S, (c[0] + r) * S, (c[1] + r) * S], fill=colour)


def arrow(canvas, p0, p1, colour=SKY, w=8, head=28, alpha=1.0, halo=0.8, glow=True):
    def draw(d):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        n = math.hypot(dx, dy)
        ux, uy = dx / n, dy / n
        base = (p1[0] - head * ux, p1[1] - head * uy)
        _line(d, [p0, (base[0] + ux * 3, base[1] + uy * 3)], colour + (255,), w)
        d.polygon([(p1[0] * S, p1[1] * S), ((base[0] - uy * head * 0.55) * S, (base[1] + ux * head * 0.55) * S),
                   ((base[0] + uy * head * 0.55) * S, (base[1] - ux * head * 0.55) * S)], fill=colour + (255,))
    put(canvas, draw, alpha, halo, glow=colour if glow else None)


def path_arrow(canvas, pts, colour=SKY, w=8, head=28, alpha=1.0, halo=0.8):
    """An arrow along a polyline; the head lies on the last points."""
    if len(pts) < 2:
        return

    def draw(d):
        tip = pts[-1]
        i = len(pts) - 2
        while i > 0 and math.dist(pts[i], tip) < head:
            i -= 1
        ux, uy = (tip[0] - pts[i][0]) / math.dist(tip, pts[i]), (tip[1] - pts[i][1]) / math.dist(tip, pts[i])
        base = (tip[0] - head * ux, tip[1] - head * uy)
        _line(d, [p for p in pts if math.dist(p, tip) > head * 0.9] + [base], colour + (255,), w)
        d.polygon([(tip[0] * S, tip[1] * S), ((base[0] - uy * head * 0.55) * S, (base[1] + ux * head * 0.55) * S),
                   ((base[0] + uy * head * 0.55) * S, (base[1] - ux * head * 0.55) * S)], fill=colour + (255,))
    put(canvas, draw, alpha, halo)


# ------------------------------------------------------------------ thin-line editorial icons; (x, y) is the middle of the foot
def person(canvas, x, y, k=1.0, alpha=1.0, w=6):
    def draw(d):
        P = lambda pts: [(x + k * a, y + k * b) for a, b in pts]
        c = INK + (255,)
        _circle(d, (x, y - 164 * k), 21 * k, c, w)
        _line(d, P([(-16, -132), (16, -132), (30, -124), (36, -70), (24, -68), (18, -106), (17, -66), (23, -3), (8, -3),
                    (0, -58), (-8, -3), (-23, -3), (-17, -66), (-18, -106), (-24, -68), (-36, -70), (-30, -124)]), c, w, True)
    put(canvas, draw, alpha)


def car(canvas, x, y, k=1.0, alpha=1.0, w=6):
    def draw(d):
        P = lambda pts: [(x + k * a, y + k * b) for a, b in pts]
        c = INK + (255,)
        _line(d, P([(-92, -24), (-116, -24), (-116, -52), (-102, -60), (-76, -64), (-50, -100), (34, -100), (68, -66),
                    (106, -58), (118, -46), (118, -24), (96, -24)]), c, w)
        _line(d, P([(-46, -24), (48, -24)]), c, w)
        for wx in (-69, 72):
            _circle(d, (x + wx * k, y - 22 * k), 20 * k, c, w)
        _line(d, P([(-44, -89), (-9, -89), (-9, -67), (-60, -67)]), c, w * 0.7, True)
        _line(d, P([(4, -89), (29, -89), (52, -67), (4, -67)]), c, w * 0.7, True)
    put(canvas, draw, alpha)


def boulder(canvas, x, y, k=1.0, alpha=1.0, w=6):
    def draw(d):
        P = lambda pts: [(x + k * a, y + k * b) for a, b in pts]
        c = INK + (255,)
        _line(d, P([(-66, -4), (-90, -36), (-68, -88), (-22, -116), (32, -106), (76, -76), (90, -32), (68, -4)]), c, w, True)
        _line(d, P([(-22, -116), (-8, -68), (-46, -44)]), c, w * 0.6)
        _line(d, P([(-8, -68), (40, -52), (76, -76)]), c, w * 0.6)
    put(canvas, draw, alpha)


def box_body(canvas, x, y, k=1.0, alpha=1.0, w=6):
    def draw(d):
        c = INK + (255,)
        d.rounded_rectangle([(x - 55 * k) * S, (y - 110 * k) * S, (x + 55 * k) * S, y * S], radius=14 * k * S, outline=c,
                            width=int(w * S))
        _dot(d, (x, y - 55 * k), 9 * k, c)
    put(canvas, draw, alpha)


def bus(canvas, x, y, alpha=1.0, w=6):
    """460 x 200, front to the right (east)."""
    def draw(d):
        c = INK + (255,)
        d.rounded_rectangle([(x - 240) * S, (y - 206) * S, (x + 240) * S, (y - 34) * S], radius=30 * S, outline=c, width=w * S)
        d.rounded_rectangle([(x - 214) * S, (y - 182) * S, (x + 156) * S, (y - 98) * S], radius=12 * S, outline=c, width=4 * S)
        for wx in (-140, -66, 8, 82):
            _line(d, [(x + wx, y - 180), (x + wx, y - 100)], c, 4)
        d.rounded_rectangle([(x + 174) * S, (y - 182) * S, (x + 218) * S, (y - 98) * S], radius=10 * S, outline=c, width=4 * S)
        _dot(d, (x + 220, y - 62), 8, c)
        for wx in (-150, 150):
            _circle(d, (x + wx, y - 30), 30, c, w, fill=DARK + (255,))
            _dot(d, (x + wx, y - 30), 7, c)
    put(canvas, draw, alpha)


def ground_line(canvas, x0, x1, y, alpha=1.0):
    """The stopped ground: a fixed line with fixed ticks."""
    def draw(d):
        _line(d, [(x0, y), (x1, y)], GREY + (255,), 5)
        x = x0 + 20
        while x < x1:
            _line(d, [(x, y + 8), (x - 14, y + 24)], GREY + (200,), 3)
            x += 46
    put(canvas, draw, alpha, halo=0.6)


def scrim(canvas, box, alpha=0.6, soft=70):
    """A soft darkened ground for line art over a globe: no edge, no panel."""
    if alpha <= 0.003:
        return
    m = Image.new("L", (W // 4, H // 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([v // 4 for v in box], radius=40, fill=int(255 * alpha))
    m = m.filter(ImageFilter.GaussianBlur(soft // 4)).resize((W, H), Image.BICUBIC)
    sh = Image.new("RGBA", (W, H), DARK + (0,))
    sh.putalpha(m)
    canvas.alpha_composite(sh)


def strip(canvas, box, alpha=1.0, header=None, foot="schematic"):
    """The diagrammatic strip under the globe: its own bordered ground, so no icon stands on the planet."""
    x0, y0, x1, y1 = box

    def draw(d):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=22 * S, fill=(17, 24, 39, 240),
                            outline=(104, 128, 160, 255), width=2 * S)
    put(canvas, draw, alpha, halo=0)
    if header:
        text(canvas, (x0 + 32, y0 + 60), header, 50, "SemiBold", alpha=alpha, halo=0)
    if foot:
        text(canvas, (x0 + 32, y1 - 22), foot, 52, "Regular", NOTE, alpha=alpha, halo=0)


# ------------------------------------------------------------------ encode
def encode(shot, nf, frames, drivers, extra=None, name=None):
    """frames: iterator of 1920 x 1080 RGB images.  Encoded as the earlier diagram clips are."""
    OUT.mkdir(parents=True, exist_ok=True)
    clip = OUT / (name or f"shot-{shot:02d}-finished.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-frames:v", str(nf), "-vf",
                           "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv422p10le",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv422p10le", "-color_range", "tv",
                           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-x264-params",
                           "colorprim=bt709:transfer=bt709:colormatrix=bt709", "-threads", "2", "-r", str(FPS), "-movflags",
                           "+faststart", str(clip)], stdin=subprocess.PIPE)
    n = 0
    for img in frames:
        ff.stdin.write(img.convert("RGB").tobytes())
        n += 1
    ff.stdin.close()
    if ff.wait() != 0 or n != nf:
        raise SystemExit(f"encode failed: {n} of {nf} frames")
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    man = {"shot": shot, "clip": clip.name, "clip_sha256": sha(clip), "bytes": clip.stat().st_size, "frames": nf, "fps": FPS,
           "size": [W, H], "drivers": {Path(p).name: sha(p) for p in drivers}, "state": "maker's build; not accepted", **(extra or {})}
    (OUT / f"shot-{shot:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(clip, man["clip_sha256"], nf, clip.stat().st_size)
