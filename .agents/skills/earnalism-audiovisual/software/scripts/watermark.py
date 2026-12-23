#!/usr/bin/env python3
"""The "Logo watermark" rule of references/bookends.md: the approved lockup top-right for the whole video,
19% of the frame width, 2.5% margin (of the width, top and right), a soft golden glow behind it, no backing box. The gold tagline
has little light behind it and a soft dark edge of its own (owner, 23 December: "softer", and the tagline clearly
readable).

The lockup file is only resampled to size, once, never redrawn or recoloured. The glow is a screen blend of gold
on the picture, and luma is then taken as max(original, glowed), so the glow can never darken the picture; only the tagline's edge does, under its own letters. The small dark-red
line has a cream edge of its own letters' shape, so all three lines read (owner, 23 December).

  python3 watermark.py --size 1920x1080 --out DIR                      # assets + filtergraph to splice in
  python3 watermark.py --size 1920x1080 --out DIR --until 519.6        # off from 519.6 s (the end logo video)
  python3 watermark.py --size 1920x1080 --out DIR --off-frames 72-198,450-470   # off where text is under it
  python3 watermark.py --size 1920x1080 --out DIR --apply in.mp4 preview.mp4 [--ss S --seconds T]

Mandatory: the mark never covers on-screen text. Run `eav film-check --stage master --picture PICTURE` on the
unwatermarked picture; move the text, or pass the ranges it prints as --off-frames (source frames, inclusive).

To apply in the assembly's own encode: add the printed -i inputs after the assembly's inputs, append the printed
graph to its filtergraph with the assembly's last video label as --in-label, and map the --out-label.
The picture must be BT.709 limited range yuv420p (every film master is). Stills, offline, nothing generated.
"""
import argparse
import subprocess
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

REPO = Path(__file__).resolve().parents[4]
LOCKUP = REPO / "production/audiovisual/thakurda/thumbnail/lockup.png"
WIDTH_FRAC, MARGIN_FRAC = 0.19, 0.025
GOLD = (255, 203, 104)   # the light's colour; screened, so it only adds
HALO = 0.55              # strength of the halo that follows the lockup's shapes
AURA = 0.09              # strength of the wide faint light around it
# The gold tagline cannot read on a gold light. In the lockup's own 2400x720 units: the row "Where Learning Becomes
# Earning" gets little light behind it and a soft dark edge that follows its letters; the rest keeps the glow.
TAGLINE = (870, 400, 2300, 515)
SMALL_LINE = (870, 535, 2000, 605)   # the dark-red REO line: small, so it gets a light of its own
SMALL_GLOW = 0.48
TAGLINE_GLOW = 0.25      # share of the glow left behind the tagline
SHADE = (20, 10, 6)      # colour of the tagline's edge and shadow
EDGE, SHADOW = 0.80, 0.35
CREAM = (255, 240, 205)   # the light edge of the small dark-red line
LIGHT_EDGE, LIGHT_SOFT = 0.92, 0.55
NAME_LINE = (870, 150, 2000, 345)    # "Earnalism": large dark-red letters, a fainter cream surround
NAME_EDGE, NAME_SOFT = 0.50, 0.30


def even(v):
    return int(round(v / 2)) * 2


def layout(W, H):
    """(lockup width, lockup height, lockup x, lockup y, glow box (x, y, w, h)), all even for 4:2:0."""
    lw = even(W * WIDTH_FRAC)
    lh = even(lw * 720 / 2400)
    mg = even(W * MARGIN_FRAC)
    x, y = W - mg - lw, mg
    pad = even(lh * 0.6)
    bx, by = max(0, x - pad), max(0, y - pad)
    return lw, lh, x, y, (bx, by, min(W, x + lw + pad) - bx, min(H, y + lh + pad) - by)


def _backing(mark, lockup, line, colour, edge, soft):
    """A tight edge and soft surround shaped by the letters of one line only, the size of the resampled lockup."""
    lw, lh = mark.size
    k = 4                                                 # drawn large, then reduced, so the edge is smooth
    big = Image.open(lockup).convert("RGBA").getchannel("A").resize((lw * k, lh * k), Image.LANCZOS)
    box = tuple(round(v * lw * k / 2400) for v in line)
    row = Image.new("L", big.size, 0)
    row.paste(big.crop(box), box[:2])
    u = lw * k / 364                                      # one pixel of a 1920-wide frame at 19%

    def layer(grow, blur, strength):
        a = row.filter(ImageFilter.MaxFilter(round(2 * grow * u) | 1)).filter(ImageFilter.GaussianBlur(blur * u))
        return a.point(lambda v: round(v * strength))

    alpha = ImageChops.screen(layer(*edge), layer(*soft)).resize((lw, lh), Image.LANCZOS)
    out = Image.new("RGBA", (lw, lh), colour + (0,))
    out.putalpha(alpha)
    return out


def tagline_shade(mark, lockup=LOCKUP):
    """The dark edge and shadow of the gold tagline."""
    return _backing(mark, lockup, TAGLINE, SHADE, (1.3, 0.7, EDGE), (1.8, 2.0, SHADOW))


def small_line_light(mark, lockup=LOCKUP):
    """The cream edge and light of the dark-red "A REO ENTERPRISE VENTURE" line."""
    return _backing(mark, lockup, SMALL_LINE, CREAM, (1.3, 0.6, LIGHT_EDGE), (2.0, 2.0, LIGHT_SOFT))


def name_light(mark, lockup=LOCKUP):
    return _backing(mark, lockup, NAME_LINE, CREAM, (1.3, 0.8, NAME_EDGE), (2.5, 2.5, NAME_SOFT))


def line_backings(mark, lockup=LOCKUP):
    lit = Image.alpha_composite(name_light(mark, lockup), tagline_shade(mark, lockup))
    return Image.alpha_composite(lit, small_line_light(mark, lockup))


def assets(W, H, out, lockup=LOCKUP):
    """Writes lockup.png (the resampled lockup over its tagline edge), glow.png (gold x strength, black elsewhere) and mask.png (where the glow
    acts) for a W x H frame into `out`; returns their paths and the layout."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lw, lh, x, y, box = layout(W, H)
    mark = Image.open(lockup).convert("RGBA").resize((lw, lh), Image.LANCZOS)
    bx, by, bw, bh = box
    s = lw / 2400
    tl = tuple(round(v * s) for v in TAGLINE)            # the tagline row, in lockup pixels
    letters = mark.getchannel("A")
    rest = letters.copy()
    rest.paste(0, tl)
    ink = Image.new("L", (bw, bh), 0)
    ink.paste(rest, (x - bx, y - by))

    def soft(grow, sigma, peak):
        a = ink.filter(ImageFilter.MaxFilter(grow | 1)).filter(ImageFilter.GaussianBlur(sigma))
        top = max(1, a.getextrema()[1])
        return a.point(lambda v: round(min(1.0, 1.25 * v / top) * peak * 255))

    strength = ImageChops.screen(soft(round(lh * 0.11), lh * 0.13, HALO), soft(round(lh * 0.25), lh * 0.29, AURA))
    band = Image.new("L", (bw, bh), 255)
    band.paste(round(255 * TAGLINE_GLOW), (x - bx + tl[0], y - by + tl[1], x - bx + tl[2], y - by + tl[3]))
    strength = ImageChops.multiply(strength, band.filter(ImageFilter.GaussianBlur(lh * 0.025)))
    sl = tuple(round(v * s) for v in SMALL_LINE)
    small = Image.new("L", (bw, bh), 0)
    small.paste(letters.crop(sl), (x - bx + sl[0], y - by + sl[1]))
    small = small.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(lh * 0.04))
    top = max(1, small.getextrema()[1])
    strength = ImageChops.screen(strength, small.point(lambda v: round(min(1.0, 1.4 * v / top) * SMALL_GLOW * 255)))
    # feather to exactly zero at the box edges that are inside the frame
    f = max(2, lh // 5)
    px = strength.load()
    for j in range(bh):
        for i in range(bw):
            d = min(i if bx else f, j if by else f, bw - 1 - i if bx + bw < W else f,
                    bh - 1 - j if by + bh < H else f)
            if d < f:
                px[i, j] = px[i, j] * d // f
    glow = Image.merge("RGB", [strength.point(lambda v, c=c: round(v * c / 255)) for c in GOLD])
    paths = {n: out / f"watermark-{n}-{W}x{H}.png" for n in ("glow", "mask", "lockup")}
    glow.save(paths["glow"])
    strength.point(lambda v: min(255, v * 16)).save(paths["mask"])
    # the lockup drawn over the backings of its two small lines: where the lockup is opaque its pixels are exactly the resample's
    Image.alpha_composite(line_backings(mark, lockup), mark).save(paths["lockup"])
    return paths, (lw, lh, x, y, box)


def parse_ranges(text):
    """"72-198,450" -> [(72, 198), (450, 450)]: frame numbers, both ends included."""
    out = []
    for part in filter(None, (p.strip() for p in (text or "").split(","))):
        a, _, b = part.partition("-")
        a, b = int(a), int(b or a)
        if a < 0 or b < a:
            raise ValueError(f"frame range {part!r} is not first-last")
        out.append((a, b))
    return out


def filtergraph(W, H, in_label="0:v", first_input=1, out_label="wm", until=None, off=(), shift=0):
    """The filtergraph; inputs first_input, +1, +2 are glow.png, mask.png, lockup.png (no -loop needed)."""
    _, _, x, y, (bx, by, bw, bh) = layout(W, H)
    g, m, l = first_input, first_input + 1, first_input + 2
    when = [] if until is None else [f"lt(t,{until:.3f})"]
    when += [f"not(between(n,{a - shift},{b - shift}))" for a, b in off if b >= shift]
    on = f":enable='{'*'.join(when)}'" if when else ""
    rnd = "flags=accurate_rnd+full_chroma_int"
    return ";".join([
        f"[{in_label}]split=2[wm_main][wm_cut]",
        f"[wm_cut]crop={bw}:{bh}:{bx}:{by},split=3[wm_o1][wm_o2][wm_o3]",
        f"[{g}:v]format=gbrp[wm_g]",
        f"[wm_o1]scale=in_color_matrix=bt709:in_range=tv:{rnd},format=gbrp[wm_rgb]",
        f"[wm_rgb][wm_g]blend=all_mode=screen,scale=out_color_matrix=bt709:out_range=tv:{rnd},"
        "format=yuv420p[wm_lit]",
        "[wm_lit][wm_o2]blend=c0_mode=lighten:c1_mode=normal:c2_mode=normal[wm_safe]",
        # the mask's samples are weights, kept 0..255 and tagged like the video (see film._logo_glow_graph)
        f"[{m}:v]scale=in_range=full:out_range=full,format=yuv420p,setparams=range=tv[wm_k]",
        "[wm_o3][wm_safe][wm_k]maskedmerge[wm_box]",
        f"[wm_main][wm_box]overlay=x={bx}:y={by}{on}[wm_glowed]",
        f"[{l}:v]scale=out_color_matrix=bt709:out_range=tv:{rnd},format=yuva420p[wm_l]",
        f"[wm_glowed][wm_l]overlay=x={x}:y={y}{on}[{out_label}]",
    ])


def inputs(paths):
    return [a for n in ("glow", "mask", "lockup") for a in ("-i", str(paths[n]))]


def _fps(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                        "-of", "csv=p=0", str(path)], check=True, capture_output=True, text=True)
    num, _, den = r.stdout.strip().strip(",").partition("/")
    return int(num) / int(den or 1)


def apply(src, dst, paths, W, H, ss=None, seconds=None, until=None, crf=16, off=()):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
    cmd += [] if ss is None else ["-ss", str(ss)]
    cmd += [] if seconds is None else ["-t", str(seconds)]
    if until is not None:
        until -= ss or 0
    shift = round(ss * _fps(src)) if ss and off else 0
    cmd += ["-i", str(src), *inputs(paths), "-filter_complex", filtergraph(W, H, until=until, off=off, shift=shift),
            "-map", "[wm]", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-c:a", "copy", "-movflags", "+faststart", str(dst)]
    subprocess.run(cmd, check=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--size", required=True, help="frame size, e.g. 1920x1080")
    ap.add_argument("--out", required=True, help="folder for the three overlay PNGs")
    ap.add_argument("--in-label", default="0:v")
    ap.add_argument("--first-input", type=int, default=1, help="input index of glow.png in the assembly command")
    ap.add_argument("--out-label", default="wm")
    ap.add_argument("--until", type=float, help="seconds; the mark is off from here (the end logo video)")
    ap.add_argument("--off-frames", type=parse_ranges, default=[], help="frame ranges with no mark, e.g. 72-198,450-470")
    ap.add_argument("--apply", nargs=2, metavar=("IN", "OUT"))
    ap.add_argument("--ss", type=float)
    ap.add_argument("--seconds", type=float)
    a = ap.parse_args(argv)
    W, H = (int(v) for v in a.size.lower().split("x"))
    paths, _ = assets(W, H, a.out)
    if a.apply:
        apply(*a.apply, paths, W, H, ss=a.ss, seconds=a.seconds, until=a.until, off=a.off_frames)
        return
    print("inputs:", " ".join(inputs(paths)))
    print("filtergraph:", filtergraph(W, H, a.in_label, a.first_input, a.out_label, a.until, a.off_frames))


if __name__ == "__main__":
    main()
