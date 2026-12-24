#!/usr/bin/env python3
"""Shot 65, V17 (review D11: credits thin and small over the collage).  Maker's state: nothing here accepts a clip.

The V16 card (rev_v16_65.py) with the same Marcellus face and the same drifting collage; every V16 line is kept word for word.
Changed: the credit lines stand on one plain dark backing, their strokes are one pixel heavier on each side, they are set at 48 px
in a lighter ink, under a 68 px heading, and one credit is added after the maps line: the published credit of the night-light file behind the
two night plates of the collage (PL-9, PL-10), as printed on NASA's own record page of that file (CREDIT_SOURCE).

    rev_v17_65.py --check | --still DIR FRAME... | --out DIR      (run with the render venv's python, -B)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rev_v16_65 as V16      # noqa: E402

C, R = V16.C, V16.R
C.SIZE_HERO, C.SIZE_CREDIT, C.LEAD, C.GAP, C.WIDEST = 68, 48, 52, 16, 1680
C.HERO_Y, C.RULE_Y, C.FIRST_Y = 98, 146, 222
R.RULE = (880, C.RULE_Y, 1040, C.RULE_Y)
NIGHT = ("Night lights: NASA Earth Observatory image by Robert Simmon, using Suomi NPP VIIRS data provided courtesy of Chris Elvidge "
         "(NOAA National Geophysical Data Center).")
CREDIT_SOURCE = {
    "page": "https://science.nasa.gov/earth/earth-observatory/night-lights-2012-map-79765/",
    "file_it_links": "https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/79000/79765/"
                     "dnb_land_ocean_ice.2012.13500x6750.jpg",
    "capture": "production/audiovisual/compliance/.local/snapshots/sha256/"
               "bbccf37dc5d4b1191d52c89ee11b4975d304ec5ebba7228b244ac94cd66824f1",
    "capture_sha256": "bbccf37dc5d4b1191d52c89ee11b4975d304ec5ebba7228b244ac94cd66824f1"}
C.GROUPS = (("maps", "night", "views"), ("courtesy", "composite"), ("clouds",))


def layout() -> list:
    """rev_v15_65.layout with the added night-light credit (key 'night', not a string of the vector spec)."""
    s = dict(json.loads(R.SPEC.read_text(encoding="utf-8"))["strings"], night=NIGHT)
    out, y = [(s["earnalism"], C.SIZE_HERO, C.HERO_Y, R.GOLD)], C.FIRST_Y
    for keys in C.GROUPS:
        for key in keys:
            parts = s[key].split(". Synthetic") if key == "views" else [s[key]]
            if len(parts) == 2:
                parts = [parts[0] + ".", "Synthetic" + parts[1]]
            for part in parts:
                for line in C.wrap(part):
                    out.append((line, C.SIZE_CREDIT, y, R.GREY))
                    y += C.LEAD
        y += C.GAP
    return out


C.layout = R.layout = layout
R.GREY = (228, 230, 236)
STROKE = 2                         # px at twice the delivery size: one delivery pixel on each side of every stroke
BACK_INK = np.array([6, 9, 14], np.float32)
BACK_ALPHA = 0.80                  # translucent: the drifting collage is seen through the panel, the ink stays far above it
BACK_PAD = (44, 34)                # round the widest line and below the last one


def heavy_layers() -> list:
    """rev_v11_65.layers with a stroke of the ink's own colour round every glyph."""
    if not R._LAYER:
        masks = {ink: Image.new("L", (3840, 2160), 0) for ink in (R.GOLD, R.GREY, R.RULE_INK)}
        for text, size, y, ink in R.layout():
            ImageDraw.Draw(masks[ink]).text((1920, y * 2), text, font=R.face(size), fill=255, anchor="mm", stroke_width=STROKE, stroke_fill=255)
        ImageDraw.Draw(masks[R.RULE_INK]).line(tuple(v * 2 for v in R.RULE), fill=255, width=4)
        for ink, m in masks.items():
            R._LAYER.append((ink, np.asarray(m.resize((1920, 1080), Image.LANCZOS), dtype=np.float32)[..., None] / 255.0))
    return R._LAYER


def backing_box() -> tuple:
    """One panel under the credit lines, below the emblem's clear zone; the wordmark and its rule stand above it."""
    b = R.boxes()[1:]
    x0 = max(40.0, min(x[0] for x in b) - BACK_PAD[0])
    return (x0, 178.0, 1920.0 - x0, max(x[3] for x in b) + BACK_PAD[1])


_MASK = []


def backing_mask() -> np.ndarray:
    if not _MASK:
        m = Image.new("L", (3840, 2160), 0)
        ImageDraw.Draw(m).rounded_rectangle([v * 2 for v in backing_box()], radius=36, fill=255)
        _MASK.append(np.asarray(m.resize((1920, 1080), Image.LANCZOS), dtype=np.float32)[..., None] / 255.0 * BACK_ALPHA)
    return _MASK[0]


_collage = V16.collage


def backed(spec, i: int) -> np.ndarray:
    g = _collage(spec, i).astype(np.float32)
    a = backing_mask()
    return np.clip(np.rint(g * (1.0 - a) + BACK_INK * a), 0, 255).astype(np.uint8)


R.layers = heavy_layers
R._card = backed
V16.collage = backed


def main():
    errs = R.check()
    low = round(max(b[3] for b in R.boxes()))
    worst = V16.contrast()
    if worst < 7.0:
        errs.append(f"a line's contrast over the backing is {worst:.2f} (at least 7)")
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
    plates = sorted({n for _, _, ns in V16.ROWS for n in ns})
    note = {"shot": 65, "state": "maker's state, not accepted", "findings": ["D11"],
            "change": "every earlier line kept word for word; the night-light credit added; translucent dark backing, heavier strokes, 48 px under a 68 px heading, lighter ink",
            "credit_added": {"text": NIGHT, "source": CREDIT_SOURCE},
            "lines": [line for line, *_ in C.layout()], "worst_contrast": round(worst, 2), "frames": m.N65, "clip_sha256": C.sha(clip),
            "background": {"dim": V16.DIM, "backing_alpha": BACK_ALPHA,
                           "plates": [{"path": str((V16.M / n).relative_to(V16.ROOT)), "sha256": C.sha(V16.M / n)} for n in plates]},
            "driver": {"path": str(Path(__file__).resolve().relative_to(V16.ROOT)), "sha256": C.sha(__file__),
                       "base_sha256": C.sha(V16.__file__)}}
    (out / "shot-65.labels.json").write_text(json.dumps(note, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(clip, C.sha(clip))
    return 0


if __name__ == "__main__":
    sys.exit(main())
