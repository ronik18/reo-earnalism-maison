"""V21 (maker b): shared drawing code for shots 30, 35 and 41.  Deterministic: numpy, Pillow, ffmpeg only.

Globes are orthographic views of equirectangular maps (NASA-hosted files only, hashes checked), lit by one Sun
direction.  Stars are generated, type is Inter.  No image generator, no third-party art.
"""
import hashlib
import json
import math
import subprocess
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

Image.MAX_IMAGE_PIXELS = None
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
MEDIA = HERE.parent / "media" / "diagram-master-v21b"
W, H, FPS = 1920, 1080, 24
INK, INK2, NOTE = (243, 239, 230), (174, 184, 198), (200, 207, 218)
CYAN, AMBER = (124, 208, 255), (240, 168, 48)

INPUTS = {
    "input-moon-colour-4k.tif": "918649a7f8ed2f1329b2cd95bb0d25483befdcb60ae1a66db681a637cc21344f",
    "input-moon-height-4ppd.tif": "330afa2556a86fd05ac6ba2f912f246600fdade35de2a0d90593d50d07b01b65",
    "input-venus-radar-west-PIA00255.jpg": "d510b1904a0b1ff0615e93065affaab89be375f573c7ce6b10968167600a2306",
    "input-venus-radar-east-PIA00256.jpg": "7472afb833e027f3baf89d17712e427adc9e30d53d4d1578c846b7adc90cf60a",
    "input-mercury-mosaic-PIA15063.jpg": "f633fe2fc51656a9c5198cd34eaaf1fa5e5ae77c05461e012e19f4e14faa9f1f",
    "input-earth-day-3840.png": "ab458361b136ddce7b87cf318907a34e1da3ed995f436971983d1ab9731221fc",
}


def sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def input_path(name: str) -> Path:
    p = MEDIA / name
    if sha(p) != INPUTS[name]:
        raise SystemExit(f"REFUSED: {name} is not the recorded file")
    return p


def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def fade(frame, start, n=10):
    return ease((frame - start + 1) / n)


# ------------------------------------------------------------------ ground

@lru_cache(maxsize=1)
def ground() -> np.ndarray:
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = (y / H)[..., None]
    img = np.array((1.2, 2.6, 8.5), np.float32) * (1 - v) + np.array((4.0, 8.0, 18.0), np.float32) * v
    r = np.hypot((x - W * 0.45) / W, (y - H * 0.55) / H)[..., None]
    img = img + np.array((2.0, 4.0, 9.0), np.float32) * np.exp(-(r / 0.45) ** 2)
    rng = np.random.default_rng(2101)
    lay = Image.new("F", (W * 2, H * 2), 0.0)
    d = ImageDraw.Draw(lay)
    for _ in range(620):
        sx, sy = rng.uniform(0, W * 2), rng.uniform(0, H * 2)
        rad = float(rng.choice([0.9, 1.2, 1.6, 2.2], p=[0.5, 0.3, 0.16, 0.04]))
        d.ellipse((sx - rad, sy - rad, sx + rad, sy + rad), fill=float(rng.uniform(25, 150)))
    stars = np.asarray(lay.resize((W, H), Image.LANCZOS), np.float32)
    img = img + np.clip(stars, 0, None)[..., None] * np.array((0.86, 0.91, 1.0), np.float32)
    img = img + rng.normal(0, 0.55, (H, W, 1)).astype(np.float32)
    return np.clip(img, 0, 255).astype(np.float32)


# ------------------------------------------------------------------ spheres

def sample(tex: np.ndarray, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Bilinear sample of an equirectangular array (centre column = longitude 0, top row = north)."""
    h, w = tex.shape[:2]
    u = (lon / (2 * math.pi) + 0.5) * w - 0.5
    v = (0.5 - lat / math.pi) * h - 0.5
    u0, v0 = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    fu, fv = (u - u0).astype(np.float32), (v - v0).astype(np.float32)
    if tex.ndim == 3:
        fu, fv = fu[..., None], fv[..., None]
    u1, u0 = (u0 + 1) % w, u0 % w
    v1, v0 = np.clip(v0 + 1, 0, h - 1), np.clip(v0, 0, h - 1)
    a = tex[v0, u0] * (1 - fu) + tex[v0, u1] * fu
    b = tex[v1, u0] * (1 - fu) + tex[v1, u1] * fu
    return a * (1 - fv) + b * fv


@lru_cache(maxsize=8)
def disc(cx, cy, R):
    """Pixel patch, coverage (anti-aliased edge) and view-space normals of a disc of radius R at (cx, cy)."""
    x0, x1 = max(0, int(cx - R - 3)), min(W, int(cx + R + 4))
    y0, y1 = max(0, int(cy - R - 3)), min(H, int(cy + R + 4))
    y, x = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    nx, ny = (x + 0.5 - cx) / R, -(y + 0.5 - cy) / R
    r = np.hypot(nx, ny)
    cov = np.clip((1.0 - r) * R + 0.5, 0, 1)
    k = np.where(r > 0.9995, 0.9995 / np.maximum(r, 1e-6), 1.0)
    nx, ny = nx * k, ny * k
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    return (slice(y0, y1), slice(x0, x1)), cov.astype(np.float32), nx.astype(np.float32), ny.astype(np.float32), nz.astype(np.float32)


def geo(nx, ny, nz, lon0, lat0):
    """Latitude and longitude seen at each view normal, the view centred on (lat0, lon0), north up."""
    cl, sl = math.cos(lat0), math.sin(lat0)
    y = ny * cl + nz * sl
    z = nz * cl - ny * sl
    return np.arcsin(np.clip(y, -1, 1)), lon0 + np.arctan2(nx, z)


def put(canvas, box, rgb, alpha):
    a = alpha[..., None]
    canvas[box] = canvas[box] * (1 - a) + rgb * a


# ------------------------------------------------------------------ type

FONTDIR = Path("/usr/share/fonts/opentype/inter")


@lru_cache(maxsize=None)
def font(weight: str, size: int, display: bool = False):
    return ImageFont.truetype(str(FONTDIR / f"Inter{'Display' if display else ''}-{weight}.otf"), size)


@lru_cache(maxsize=None)
def text_sprite(parts, spacing=0.0):
    """parts: tuple of (string, weight, size, display, colour) set on one baseline.  Returns (RGBA, ascent, width)."""
    fonts = [font(p[1], p[2], p[3]) for p in parts]
    asc = max(f.getmetrics()[0] for f in fonts)
    desc = max(f.getmetrics()[1] for f in fonts)
    width = 0.0
    for p, f in zip(parts, fonts):
        width += f.getlength(p[0]) + spacing * len(p[0])
    pad = 16
    im = Image.new("RGBA", (int(width) + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = float(pad)
    for p, f in zip(parts, fonts):
        if spacing:
            for ch in p[0]:
                d.text((x, pad + asc), ch, font=f, fill=p[4] + (255,), anchor="ls")
                x += f.getlength(ch) + spacing
        else:
            d.text((x, pad + asc), p[0], font=f, fill=p[4] + (255,), anchor="ls")
            x += f.getlength(p[0])
    return np.asarray(im, np.float32), asc + pad, width - (spacing if spacing else 0)


def blit(canvas, rgba: np.ndarray, x: int, y: int, alpha: float):
    if alpha <= 0:
        return
    h, w = rgba.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    s = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:] / 255.0 * alpha
    canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - a) + s[..., :3] * a


def text(canvas, x, baseline, parts, alpha=1.0, anchor="l", spacing=0.0, boxes=None, name=None):
    """Draw at a baseline; anchor l, c or r.  Returns the box (x0, y0, x1, y1) of the line."""
    sprite, asc, width = text_sprite(tuple(parts), spacing)
    left = x - (width / 2 if anchor == "c" else width if anchor == "r" else 0)
    blit(canvas, sprite, int(round(left)) - 16, int(round(baseline)) - asc, alpha)
    size = max(p[2] for p in parts)
    box = (left, baseline - size * 0.76, left + width, baseline + size * 0.22)
    if boxes is not None and alpha > 0.02:
        boxes[name or parts[0][0]] = box
    return box


def one(s, weight, size, colour=INK, display=False):
    return (s, weight, size, display, colour)


@lru_cache(maxsize=4)
def _tag(label):
    """The film's corner case tag: box from (111, 68), 81 px high, Inter Medium 57 (matched on the v20 frames)."""
    f = font("Medium", 57)
    w = int(round(f.getlength(label))) + 52
    s = 4
    im = Image.new("RGBA", (w * s, 82 * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((s, s, w * s - s, 82 * s - s), radius=14 * s, fill=(19, 25, 36, 255),
                                         outline=(108, 118, 134, 255), width=2 * s)
    im = im.resize((w, 82), Image.LANCZOS)
    ImageDraw.Draw(im).text((26, 61), label, font=f, fill=(235, 230, 220, 255), anchor="ls")
    return np.asarray(im, np.float32)


def case_tag(canvas, label):
    blit(canvas, _tag(label), 111, 68, 1.0)


def stroke(canvas, pts, colour, width, alpha, head=0.0, dash=None):
    """Anti-aliased polyline (supersampled), with an optional arrow head at the last point."""
    if alpha <= 0 or len(pts) < 2:
        return
    s = 3
    P = np.array(pts, np.float64)
    pad = max(width, head) + 4
    x0, y0 = np.floor(P.min(0) - pad).astype(int)
    x1, y1 = np.ceil(P.max(0) + pad).astype(int)
    im = Image.new("L", ((x1 - x0) * s, (y1 - y0) * s), 0)
    d = ImageDraw.Draw(im)
    Q = [tuple((p - (x0, y0)) * s) for p in P]
    d.line(Q, fill=255, width=int(round(width * s)), joint="curve")
    if head:
        a, b = np.array(Q[-2]), np.array(Q[-1])
        u = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        n = np.array((-u[1], u[0]))
        tip = b + u * head * s * 0.6
        back = tip - u * head * s * 1.25
        d.polygon([tuple(tip), tuple(back + n * head * s * 0.62), tuple(back - n * head * s * 0.62)], fill=255)
    m = np.asarray(im.resize((x1 - x0, y1 - y0), Image.LANCZOS), np.float32) / 255.0
    rgba = np.zeros(m.shape + (4,), np.float32)
    rgba[..., :3] = colour
    rgba[..., 3] = m * 255
    blit(canvas, rgba, int(x0), int(y0), alpha)


# ------------------------------------------------------------------ run

def check_boxes(boxes, frame, errs):
    """No text under the top-right emblem area, none off frame, none over another text."""
    keys = sorted(boxes)
    for i, k in enumerate(keys):
        a = boxes[k]
        if a[0] < 40 or a[2] > W - 40 or a[3] > H - 8:
            errs.add((frame, "off the safe area", k))
        if a[2] > 1700 and a[1] < 210:
            errs.add((frame, "emblem area", k))
        for j in keys[i + 1:]:
            b = boxes[j]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                errs.add((frame, "text over text", k + " / " + j))


_DRAW = None


def _one(f):
    canvas = ground().copy()
    boxes = {}
    _DRAW(canvas, f, boxes)
    errs = set()
    check_boxes(boxes, f, errs)
    return np.clip(canvas + 0.5, 0, 255).astype(np.uint8).tobytes(), errs


ENC = ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
       "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709",
       "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart"]


def run(shot: int, frames: int, draw, inputs, argv):
    """argv: --stills DIR F... | --out"""
    global _DRAW
    _DRAW = draw
    if argv and argv[0] == "--stills":
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        for f in map(int, argv[2:]):
            data, errs = _one(f)
            Image.frombytes("RGB", (W, H), data).save(out / f"s{shot}-{f:04d}.png")
            if errs:
                print(sorted(errs))
        return 0
    if not argv or argv[0] != "--out":
        raise SystemExit("--stills DIR FRAME... | --out")
    MEDIA.mkdir(parents=True, exist_ok=True)
    clip = MEDIA / f"shot-{shot:02d}-finished.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", *ENC, str(clip)], stdin=subprocess.PIPE)
    errs = set()
    ground()
    draw(ground().copy(), 0, {})                     # load maps once, before the workers fork
    with Pool(3) as pool:
        for data, e in pool.imap(_one, range(frames), chunksize=4):
            ff.stdin.write(data)
            errs |= e
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    got = int(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
                                       "stream=nb_read_frames", "-of", "csv=p=0", str(clip)]).decode().strip())
    if got != frames:
        raise SystemExit(f"frame count {got} is not {frames}")
    code = [HERE / "lib.py", HERE / f"shot{shot:02d}.py"]
    man = {"shot": shot, "maps": {n: INPUTS[n] for n in inputs}, "clip": clip.name, "clip_sha256": sha(clip),
           "bytes": clip.stat().st_size, "frames": frames, "fps": FPS, "size": [W, H],
           "encode": {"codec": "libx264", "crf": 16, "preset": "medium", "pix_fmt": "yuv420p"},
           "layout_check": sorted({f"{k}: {n}" for _, k, n in errs}),
           "code": {str(p.relative_to(ROOT)): sha(p) for p in code}, "state": "maker's build; not accepted"}
    (MEDIA / f"shot-{shot:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: man[k] for k in ("clip_sha256", "bytes", "frames", "layout_check")}))
    return 0
