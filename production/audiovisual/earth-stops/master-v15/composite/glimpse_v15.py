#!/usr/bin/env python3
"""V15 next-film preview picture: this film's own shot 64 (today's Earth, the Atlantic) with everything outside the globe's disc
made black, which removes its corner tag and labels. The globe's pixels are shot 64's own; nothing is generated. The end sequence
shows it under 'Coming next' and the next title with the line 'Picture from this film' (end_sequence.py --glimpse-of this).

    glimpse_v15.py OUT.mp4        (run with python -B; needs numpy and ffmpeg)"""
import subprocess
import sys
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parents[2] / "media/composite-master-v11-emblem/shot-64.mov"
N, W, H = 144, 1920, 1080                     # 6 s at 24 fps
CX, CY, R = 968, 540, 537                     # the disc runs x 438-1499 on frame 0 and shrinks; every label lies outside r=537

dec = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-i", str(SRC), "-frames:v", str(N), "-vf",
                        "scale=in_color_matrix=bt709:in_range=tv:out_range=pc", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24",
                        "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium",
                        "-crf", "12", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc",
                        "bt709", "-color_range", "tv", "-movflags", "+faststart", sys.argv[1]], stdin=subprocess.PIPE)
yy, xx = np.mgrid[0:H, 0:W]
keep = np.clip(R + 0.5 - np.hypot(xx - CX, yy - CY), 0, 1)[..., None].astype(np.float32)
count = 0
while len(buf := dec.stdout.read(W * H * 3)) == W * H * 3:
    frame = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    enc.stdin.write(np.rint(frame * keep).astype(np.uint8).tobytes())
    count += 1
enc.stdin.close()
if dec.wait() or enc.wait() or count != N:
    sys.exit(f"glimpse_v15: {count} of {N} frames")
