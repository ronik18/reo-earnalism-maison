"""The "Logo watermark" rule of references/bookends.md: the official emblem alone, small, top-right, at 85% opacity, for
the whole video. No words, no glow, no backing box (owner, 23 December: the logo-and-text mark is not liked; "Use small
emblem"). It is 112 px high on a 1080 px short side, 48 px from the top and right.

The emblem is the lockup's own pixels, cut out of the approved file and resampled once, never redrawn or recoloured.

  python3 watermark.py --size 1920x1080 --out DIR                      # asset + filtergraph to splice in
  python3 watermark.py --size 1920x1080 --out DIR --until 519.6        # off from 519.6 s (the end logo video)
  python3 watermark.py --size 1920x1080 --out DIR --off-frames 72-198,450-470   # off where text is under it
  python3 watermark.py --size 1920x1080 --out DIR --apply in.mp4 preview.mp4 [--ss S --seconds T]

Mandatory: the mark never covers on-screen text. Run `eav film-check --stage master --picture PICTURE` on the
unwatermarked picture; move the text, or pass the ranges it prints as --off-frames (source frames, inclusive).

To apply in the assembly's own encode: add the printed -i input after the assembly's inputs, append the printed
graph to its filtergraph with the assembly's last video label as --in-label, and map the --out-label.
The picture must be BT.709 limited range yuv420p (every film master is). Stills, offline, nothing generated.
"""
import argparse
import subprocess
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[4]
LOCKUP = REPO / "production/audiovisual/thakurda/thumbnail/lockup.png"
EMBLEM = (124, 91, 693, 658)          # the emblem in the lockup's own 2400x720 pixels, the lettering excluded
HEIGHT_FRAC, MARGIN_FRAC = 112 / 1080, 48 / 1080      # of the frame's shorter side
OPACITY = 0.85


def even(v):
    return int(round(v / 2)) * 2


def layout(W, H):
    """(mark width, mark height, x, y, (x, y, w, h) of what it touches), all even for 4:2:0."""
    short = min(W, H)
    lh = even(short * HEIGHT_FRAC)
    lw = even(lh * (EMBLEM[2] - EMBLEM[0]) / (EMBLEM[3] - EMBLEM[1]))
    mg = even(short * MARGIN_FRAC)
    x, y = W - mg - lw, mg
    return lw, lh, x, y, (x, y, lw, lh)


def emblem(lockup, size):
    """The emblem at `size`: the lockup's pixels, resampled; only its alpha is scaled to OPACITY."""
    mark = Image.open(lockup).convert("RGBA").crop(EMBLEM).resize(size, Image.LANCZOS)
    mark.putalpha(mark.getchannel("A").point(lambda v: round(v * OPACITY)))
    return mark


def assets(W, H, out, lockup=LOCKUP):
    """Writes emblem.png for a W x H frame into `out`; returns its path and the layout."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lay = layout(W, H)
    path = out / "emblem.png"
    emblem(lockup, lay[:2]).save(path)
    return {"emblem": path}, lay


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
    """The filtergraph; input first_input is emblem.png (no -loop needed)."""
    _, _, x, y, _ = layout(W, H)
    when = [] if until is None else [f"lt(t,{until:.3f})"]
    when += [f"not(between(n,{a - shift},{b - shift}))" for a, b in off if b >= shift]
    on = f":enable='{'*'.join(when)}'" if when else ""
    rnd = "flags=accurate_rnd+full_chroma_int"
    return ";".join([
        f"[{first_input}:v]scale=out_color_matrix=bt709:out_range=tv:{rnd},format=yuva420p[wm_l]",
        f"[{in_label}][wm_l]overlay=x={x}:y={y}{on}[{out_label}]",
    ])


def inputs(paths):
    return ["-i", str(paths["emblem"])]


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
    ap.add_argument("--out", required=True, help="folder for the overlay PNG")
    ap.add_argument("--in-label", default="0:v")
    ap.add_argument("--first-input", type=int, default=1, help="input index of emblem.png in the assembly command")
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
