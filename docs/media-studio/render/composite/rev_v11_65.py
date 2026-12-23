#!/usr/bin/env python3
"""V11 shot 65: the closing references/credits card in Marcellus at a much smaller size (owner, 23 December 2026). Maker's state.

As rev8_card.py (dissolve from shot 64, no tag, fade to black), but the card's words are set here over the vector card's own ground. The
words are read from vector/shots-v7/shot-65.json and are not changed; no spec is edited.

    rev_v11_65.py --check | --still DIR --frames 96 | --out DIR
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
VEC = HERE.parent / "vector"
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import openend as O                 # noqa: E402

SPEC = VEC / "shots-v7" / "shot-65.json"
FONT = ROOT / "production/audiovisual/earth-stops/rights/fonts/Marcellus-Regular-latin.woff"
LICENCE = FONT.with_name("Marcellus-OFL.txt")
GOLD, GREY, RULE_INK = (232, 196, 120), (206, 208, 214), (150, 120, 70)
MARK = (1104, 48, 1872, 278)        # the lockup rectangle of the watermark at 40 per cent width (watermark.py)
SIZE_HERO, SIZE_CREDIT = 46, 24     # type sizes at 1920 x 1080: the sample the owner picked (amendment BH), far below the earlier card
HERO_Y, RULE_Y, FIRST_Y, LEAD = 590, 632, 674, 46       # line middles
RULE = (880, RULE_Y, 1040, RULE_Y)
SAFE = (96, 54, 1824, 929)


def face(size: int, scale: int = 2) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT), size * scale)


def layout() -> list:
    """[(text, size, middle y, ink)] of the card; the joined lines are the spec's own strings, unchanged."""
    s = json.loads(SPEC.read_text(encoding="utf-8"))["strings"]
    cut = s["clouds"].index("Reto")
    out = [(s["earnalism"], SIZE_HERO, HERO_Y, GOLD)]
    y = FIRST_Y
    for key in ("maps", "views", "courtesy", "composite", "clouds"):
        lines = [s[key][:cut].strip(), s[key][cut:]] if key == "clouds" else [s[key]]
        assert " ".join(lines) == s[key], key
        for ln in lines:
            out.append((ln, SIZE_CREDIT, y, GREY))
            y += LEAD
    return out


def boxes() -> list:
    res = []
    for text, size, y, _ in layout():
        x0, y0, x1, y1 = face(size).getbbox(text, anchor="mm")
        res.append((960 + x0 / 2, y + y0 / 2, 960 + x1 / 2, y + y1 / 2, text))
    return res


def check() -> list:
    errs = []
    for x0, y0, x1, y1, t in boxes():
        if x0 < SAFE[0] or x1 > SAFE[2] or y0 < SAFE[1] or y1 > SAFE[3]:
            errs.append(f"outside title-safe: {t!r} {(x0, y0, x1, y1)}")
        if x1 > MARK[0] and y0 < MARK[3] and x0 < MARK[2]:
            errs.append(f"under the mark's lockup: {t!r} {(x0, y0, x1, y1)}")
    return errs


_LAYER = []


def layers() -> list:
    """[(ink, alpha)] at 1920 x 1080, one per ink, drawn at twice the size."""
    if not _LAYER:
        masks = {ink: Image.new("L", (3840, 2160), 0) for ink in (GOLD, GREY, RULE_INK)}
        for text, size, y, ink in layout():
            ImageDraw.Draw(masks[ink]).text((1920, y * 2), text, font=face(size), fill=255, anchor="mm")
        ImageDraw.Draw(masks[RULE_INK]).line(tuple(v * 2 for v in RULE), fill=255, width=4)
        for ink, m in masks.items():
            _LAYER.append((ink, np.asarray(m.resize((1920, 1080), Image.LANCZOS), dtype=np.float32)[..., None] / 255.0))
    return _LAYER


_card = O.card_frame


def card_frame(spec, i: int) -> np.ndarray:
    c = O.card_setup(spec)
    ro = c["RO"]
    keep = ro.SCENES[65]
    ro.SCENES[65] = lambda sp, t: ([], {})
    try:
        ground = _card(spec, i).astype(np.float32)
    finally:
        ro.SCENES[65] = keep
    for ink, alpha in layers():
        ground = ground * (1.0 - alpha) + np.array(ink, np.float32) * alpha
    return np.clip(np.rint(ground), 0, 255).astype(np.uint8)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frames", type=int, nargs="+", default=[96])
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    errs = check()
    if errs or a.check:
        print("shot 65:", errs or "ok")
        return 1 if errs else 0
    sys.path.insert(1, str(VEC))
    m = importlib.util.spec_from_file_location("vrev8", VEC / "rev8.py")
    v = importlib.util.module_from_spec(m)
    m.loader.exec_module(v)
    v.install()
    O.card_frame = card_frame
    spec = O.load(65)
    if a.still:
        a.still.mkdir(parents=True, exist_ok=True)
        for i in a.frames:
            fr, _ = O.frame_65(spec, i, "review")
            Image.fromarray(fr).save(a.still / f"shot-65-f{i:04d}.png")
        return 0
    res = O.build(spec, {"review": a.out})
    man = a.out / "shot-65.manifest.json"
    d = json.loads(man.read_text(encoding="utf-8"))
    d["card"].update(vector_spec=str(SPEC.relative_to(ROOT)), vector_spec_sha256=O.C.sha256(SPEC),
                     words="from the vector spec, unchanged", driver="docs/media-studio/render/composite/rev_v11_65.py",
                     driver_sha256=O.C.sha256(Path(__file__).resolve()),
                     font={"family": "Marcellus", "weight": 400, "file": str(FONT.relative_to(ROOT)), "sha256": O.C.sha256(FONT),
                           "source": "@fontsource/marcellus 5.3.1", "licence": "SIL OFL 1.1, " + str(LICENCE.relative_to(ROOT))},
                     type_px={"hero": SIZE_HERO, "credit": SIZE_CREDIT})
    d["declared_rule_departures"] = list(d.get("declared_rule_departures", [])) + [
        "look-spec-v1 section 4 floor for source and credit (cap height 2.4 per cent of the frame): the credits are about "
        "1.6 per cent, by the owner's instruction of 23 December 2026 (amendment BH); they do not read on an upright phone, "
        "so the full references also go in the video description"]
    man.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    print(res["review"]["clip_sha256"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
