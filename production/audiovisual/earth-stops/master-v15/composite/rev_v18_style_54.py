#!/usr/bin/env python3
"""V18 style, shot 54 (finding D03): the panel of "ground: stopped".  Maker's state: nothing here accepts a clip.

The v17 panel (rev_v17_54.py, its spec unchanged) with two changes to how it is drawn: the flat strip of soil is a window on the lit
landscape of shots 6 and 9 (rev_v18_style_plates.py), and the four arrows are shaded as round rods lit from above.  Words, cues,
positions, motion, plate and camera are unchanged.

    rev_v18_style_54.py OUTDIR | --check | --stills DIR FRAME...      (python -B)
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
COMP = ROOT / "docs/media-studio/render/composite"
sys.path[:0] = [str(HERE), str(COMP), str(COMP.parent / "vector")]
import rev_v17_54 as V17      # noqa: E402

PLATES = HERE.parents[1] / "media/diagram-master-v18-style/plates"
WIN = (1252, 270, 1788, 428)            # the window inside the card, output px
CROP = (610, 1490)                      # plate columns shown; the floor row 720 lands on the glyphs' feet
FLOOR = 406.0


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def plate_sha() -> str:
    rec = json.loads((PLATES / "plates.record.json").read_text(encoding="utf-8"))["plates"]["land"]
    if sha(PLATES / rec["file"]) != rec["sha256"]:
        raise RuntimeError("the land plate does not match its record")
    return rec["sha256"]


def install() -> None:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    import pkgc as L
    import pictures as P
    S2 = L.S2
    plate_sha()
    w, h = (WIN[2] - WIN[0]) * S2, (WIN[3] - WIN[1]) * S2
    scale = (WIN[2] - WIN[0]) / (CROP[1] - CROP[0])               # output px per plate px
    top = 720.0 - (FLOOR - WIN[1]) / scale
    box = (CROP[0], top, CROP[1], top + (WIN[3] - WIN[1]) / scale)
    land = Image.open(PLATES / "stage-land.png").convert("RGB").resize((w, h), Image.LANCZOS, box=box)
    view = np.asarray(land, np.float32) * 1.12
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    view *= (1.0 - 0.35 * np.clip((yy - 0.82) / 0.18, 0, 1))[..., None]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=16 * S2, fill=255)
    m = np.asarray(mask, np.float32) / 255.0
    inner = Image.new("L", (w, h), 0)
    ImageDraw.Draw(inner).rounded_rectangle([3, 3, w - 4, h - 4], radius=16 * S2 - 3, fill=255)
    rim = np.clip(m - np.asarray(inner, np.float32) / 255.0, 0, 1)

    def draw_bar(cv, spec, e, t):
        a = L.alpha_of(spec, e, t)
        if a <= 0.003:
            return
        L.put(cv, WIN, view, m * a)
        L.put(cv, WIN, np.ones((h, w, 3), np.float32) * np.array([104, 146, 204], np.float32), rim * (0.75 - 0.45 * yy) * a)
        L.poly(cv, [(e["x0"], e["y"]), (e["x1"], e["y"])], e.get("colour", L.K.STOPPED), a * 0.85, 7)

    def rod(cv, x0, x1, y, width, alpha):
        """Light on the upper side and shade on the lower side of an arrow's shaft: it reads as a round rod."""
        if x1 - x0 < 8 or alpha <= 0.003:
            return
        bx = (int(x0), int(y - 14), int(x1) + 1, int(y + 14))
        W_, H_ = (bx[2] - bx[0]) * S2, (bx[3] - bx[1]) * S2
        for off, col, k in ((-width * 0.22, (255, 255, 255), 0.55), (width * 0.30, (0, 8, 20), 0.45)):
            lay = Image.new("L", (W_, H_), 0)
            ImageDraw.Draw(lay).line([(2 * S2, (14 + off) * S2), (W_ - 4 * S2, (14 + off) * S2)], fill=255,
                                     width=max(2, int(width * 0.30 * S2)))
            al = np.asarray(lay.filter(ImageFilter.GaussianBlur(0.7 * S2)), np.float32) / 255.0
            L.put(cv, bx, np.ones((H_, W_, 3), np.float32) * np.array(col, np.float32), al * k * alpha)

    base_layers, base_load = L.DRAWERS["layers"], L.load

    def layers(cv, spec, e, t):
        base_layers(cv, spec, e, t)
        a = L.alpha_of(spec, e, t)
        g = P.ease((t - L.cue(spec, e["cue"])) / 0.8)
        for ar in e["arrows"]:
            rod(cv, ar["x0"], ar["x0"] + (ar["x1"] - ar["x0"]) * g - 20, ar["y"], 9, a * min(1.0, g * 2))

    def load(n):
        nonlocal base_layers
        base_layers = L.DRAWERS["layers"]                          # the v17 panel's own, installed by now
        L.draw_bar, L.draw_layers = draw_bar, layers
        L.DRAWERS.update(bar=draw_bar, layers=layers)
        return base_load(n)
    L.load = load


def main(argv) -> int:
    if argv[0] == "--core":                      # run by labels_v15 (argv: --core OUT), with its text filter installed
        install()
        rc = V17.core([argv[-1]])
        out = Path(argv[-1]).resolve()
        p = out / "shot-54.record.json"
        rec = json.loads(p.read_text(encoding="utf-8"))
        rec.update({"driver_sha256": sha(__file__), "driver": str(Path(__file__).resolve().relative_to(ROOT)),
                    "v17_driver_sha256": sha(V17.__file__), "land_plate_sha256": plate_sha(), "findings": ["D03"]})
        p.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
        return rc
    if argv[0] in ("--check", "--stills"):
        install()
        return V17.core(argv)
    import labels_v15 as LV
    LV.DRIVER[54] = (Path(__file__).resolve(), ["--core"])
    sys.argv = ["labels_v15.py", "54", argv[0]]
    LV.main()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
