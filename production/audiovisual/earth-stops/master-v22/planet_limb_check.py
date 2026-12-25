#!/usr/bin/env python3
"""Is the planet's edge where the render code says it is?  A cross-check for shots where measure_rd4.py may fit a drawn
ring or tide outline instead of the planet.

    planet_limb_check.py CLIP CX CY R FRAME [FRAME ...] [--png DIR]

For each frame it walks 180 rays from the code's centre and takes the strongest brightness step within 24 px of R.  It
reports how many rays have a clear step, how many of those lie within 2.5 px of R, their median radius, and the share of
the 1920x1080 frame the code's disc covers inside the frame.  It reads; it accepts nothing.  Needs numpy, Pillow, ffmpeg."""
import argparse
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

W, H = 1920, 1080


def grab(clip, n):
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(clip), "-vf",
           f"select=eq(n\\,{n}),scale={W}:{H}:in_color_matrix=bt709", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    buf = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(buf, np.uint8).reshape(H, W, 3)


def edge(frame, cx, cy, r):
    lum = frame.astype(np.float32) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    radii = np.arange(r - 24, r + 24.5, 0.5)
    found = []
    for a in np.linspace(0, 2 * math.pi, 180, endpoint=False):
        x = np.clip(np.round(cx + radii * math.cos(a)).astype(int), 0, W - 1)
        y = np.clip(np.round(cy + radii * math.sin(a)).astype(int), 0, H - 1)
        v = lum[y, x]
        step = v[:-4] - v[4:]                    # bright inside, dark outside, over 2 px
        k = int(np.argmax(step))
        if step[k] >= 12:
            found.append(float(radii[k + 2]))
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("clip")
    ap.add_argument("cx", type=float)
    ap.add_argument("cy", type=float)
    ap.add_argument("r", type=float)
    ap.add_argument("frames", type=int, nargs="+")
    ap.add_argument("--png")
    a = ap.parse_args()
    yy, xx = np.mgrid[0:H, 0:W]
    share = float(((xx - a.cx) ** 2 + (yy - a.cy) ** 2 <= a.r ** 2).sum()) / (W * H)
    print(f"code disc: centre ({a.cx:g}, {a.cy:g}) radius {a.r:.1f} covers {share:.4f} of the frame (one third is 0.3333)")
    for n in a.frames:
        f = grab(a.clip, n)
        found = edge(f, a.cx, a.cy, a.r)
        near = [v for v in found if abs(v - a.r) <= 2.5]
        med = float(np.median(found)) if found else float("nan")
        print(f"frame {n}: clear step on {len(found)} of 180 rays, {len(near)} within 2.5 px of the radius, median {med:.1f}")
        if a.png:
            im = Image.fromarray(f.copy())
            d = ImageDraw.Draw(im)
            d.ellipse([a.cx - a.r - 4, a.cy - a.r - 4, a.cx + a.r + 4, a.cy + a.r + 4], outline=(255, 0, 0), width=1)
            Path(a.png).mkdir(parents=True, exist_ok=True)
            im.save(Path(a.png) / f"limb-f{n:04d}.png")


if __name__ == "__main__":
    main()
