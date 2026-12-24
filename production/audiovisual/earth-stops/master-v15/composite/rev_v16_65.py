#!/usr/bin/env python3
"""Shot 65, V16 (findings V15F-02 and V15F-06). Maker's state: nothing here accepts a clip.

The closing references/credits card stood on a near-black starfield. Here the same card stands over a slow collage of this film's own
rendered Earth plates (the stills its accepted shots are built on), in two rows drifting against each other and dimmed so that every
line stays legible. No generated picture, no photograph and no composite of shot 34 is used. The words are those of the V15 card
(rev_v15_65.py), unchanged, set a little larger. The dissolve from shot 64, the word fade-in and the end fade are V14's.

    rev_v16_65.py --check | --still DIR FRAME... | --out DIR      (run with the render venv's python, -B)
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parents[1]
ROOT = EARTH.parents[2]
sys.path.insert(0, str(HERE))
import rev_v15_65 as C      # noqa: E402

C.SIZE_HERO, C.SIZE_CREDIT, C.LEAD, C.GAP, C.WIDEST = 66, 48, 62, 30, 1660
C.HERO_Y, C.RULE_Y, C.FIRST_Y = 112, 168, 228
R = C.R
R.RULE = (880, C.RULE_Y, 1040, C.RULE_Y)

M = EARTH / "media"
P4 = "plates-4k-second-host-20261218/pl-%s.png"
P11 = "plates-4k-v11/pl-%s.png"
NN = "plates-v15-nasa-night/pl-%s_0001.png"
ROWS = [  # (centre y, pixels per frame, plates); only plates that shots of master V15 are built on
    (282, -0.9, [P4 % "03", P11 % "15", NN % "09", P11 % "06b", P4 % "04", P11 % "16"]),
    (812, +0.9, [P4 % "04", P11 % "17", NN % "10", P11 % "15", P4 % "03", P11 % "06b"]),
]
SIZE, STEP, DIM = 540, 600, 0.34
_ROW = []


def strips():
    """Each row once: the plates' central squares (the globe), side by side on black."""
    if not _ROW:
        for _, _, names in ROWS:
            strip = np.zeros((SIZE, STEP * len(names), 3), np.float32)
            for k, name in enumerate(names):
                im = Image.open(M / name).convert("RGB")
                w, h = im.size
                sq = im.crop(((w - h) // 2, 0, (w + h) // 2, h)).resize((SIZE, SIZE), Image.LANCZOS)
                strip[:, k * STEP:k * STEP + SIZE] = np.asarray(sq, np.float32)
            _ROW.append(strip)
    return _ROW


def collage(spec, i: int) -> np.ndarray:
    out = np.zeros((1080, 1920, 3), np.float32)
    for (cy, speed, _), strip in zip(ROWS, strips()):
        w = strip.shape[1]
        x0 = (w - 1920) / 2 - speed * (i - 96)          # the row's middle is in the frame's middle at the middle frame
        move = np.float32([[1, 0, -x0], [0, 1, cy - SIZE / 2]])
        row = cv2.warpAffine(strip, move, (1920, 1080), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        out = np.maximum(out, row)
    return np.clip(np.rint(out * DIM), 0, 255).astype(np.uint8)


R._card = collage


def contrast() -> float:
    """The lowest contrast of a credit line's ink against the brightest ground under its box, over every third frame."""
    def lum(c):
        c = np.asarray(c, np.float64) / 255.0
        c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return c @ np.array([0.2126, 0.7152, 0.0722])

    worst = 99.0
    inks = [ink for *_, ink in C.layout()]
    for i in range(0, 192, 3):
        g = lum(collage(None, i))
        for (x0, y0, x1, y1, _), ink in zip(R.boxes(), inks):
            under = g[int(y0):int(y1) + 1, int(x0):int(x1) + 1].max()
            worst = min(worst, float((lum(ink) + 0.05) / (under + 0.05)))
    return worst


def main():
    errs = R.check()
    low = round(max(b[3] for b in R.boxes()))
    worst = contrast()
    if worst < 4.5:
        errs.append(f"a line's contrast over the collage is {worst:.2f} (at least 4.5)")
    if errs or sys.argv[1] == "--check":
        print("shot 65:", errs or "ok", "| lines:", len(C.layout()), "| lowest", low, "| worst contrast", round(worst, 2))
        return 1 if errs else 0
    m, frame = C.card()
    if sys.argv[1] == "--still":
        out = Path(sys.argv[2])
        out.mkdir(parents=True, exist_ok=True)
        for i in map(int, sys.argv[3:]):
            Image.fromarray(frame(i)).save(out / f"shot-65-f{i:04d}.png")
        return 0
    out = Path(sys.argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    raw = m.yuv(frame(i) for i in range(m.N65))
    clip = out / "shot-65-finished.mp4"
    if clip.exists():
        sys.exit(f"{clip} exists: not overwritten")
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r", "24",
                    "-i", "-", "-c:v", "libx264", "-preset", "medium", "-qp", "0", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-color_range", "tv", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(clip)],
                   input=raw, check=True)
    note = {"shot": 65, "state": "maker's state, not accepted", "findings": ["V15F-02", "V15F-06"],
            "change": "the card's words unchanged, set at 48 px (hero 66) over a dimmed, slowly drifting collage of this film's own plates",
            "lines": [line for line, *_ in C.layout()], "worst_contrast": round(worst, 2), "frames": m.N65, "clip_sha256": C.sha(clip),
            "background": {"dim": DIM, "plates": [{"path": str((M / n).relative_to(ROOT)), "sha256": C.sha(M / n)}
                                                  for n in sorted({n for _, _, ns in ROWS for n in ns})]},
            "driver": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": C.sha(__file__)}}
    (out / "shot-65.labels.json").write_text(json.dumps(note, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(clip, C.sha(clip))
    return 0


if __name__ == "__main__":
    sys.exit(main())
