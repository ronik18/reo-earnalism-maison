#!/usr/bin/env python3
"""V11 shot 65: the closing references/credits card in Cormorant Garamond at a smaller size (owner, 23 December 2026). Maker's state.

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
FONT = ROOT / "static/maison/fonts/cormorant-garamond-latin-wght-normal.woff2"
INK = (243, 239, 230)
MARK = (1104, 48, 1872, 278)        # the lockup rectangle of the watermark at 40 per cent width (watermark.py)
CAP_HERO, CAP_CREDIT = 60, 32       # cap heights at 1920 x 1080; the credit size is 2.96 per cent of the frame, 6.5 px at 390 wide
HERO_BASE, FIRST_BASE, LEAD, GAP, MAX_W = 350, 422, 47, 15, 1460


def face(cap: int, weight: str, scale: int = 2) -> ImageFont.FreeTypeFont:
    probe = ImageFont.truetype(str(FONT), 1000, layout_engine=ImageFont.Layout.RAQM)
    probe.set_variation_by_name(weight)
    x0, y0, x1, y1 = probe.getbbox("H")
    f = ImageFont.truetype(str(FONT), int(round(cap * scale * 1000 / (y1 - y0))), layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_name(weight)
    return f


def wrap(text: str, f, max_w: int) -> list:
    """The fewest lines no wider than max_w, the widest line as short as that count allows."""
    words = text.split(" ")
    import itertools
    for k in range(1, 5):
        best = None
        for cuts in itertools.combinations(range(1, len(words)), k - 1):
            b = (0,) + cuts + (len(words),)
            lines = [" ".join(words[b[j]:b[j + 1]]) for j in range(k)]
            w = max(f.getlength(x, features=["lnum"]) for x in lines) / 2
            if w <= max_w and (best is None or w < best[0]):
                best = (w, lines)
        if best:
            return best[1]
    raise ValueError(text)


def layout() -> list:
    """[(text, font, baseline)] of the card, and the words checked against the spec's own strings."""
    s = json.loads(SPEC.read_text(encoding="utf-8"))["strings"]
    hero, cred = face(CAP_HERO, "SemiBold"), face(CAP_CREDIT, "SemiBold")
    out = [(s["earnalism"], hero, HERO_BASE)]
    y = FIRST_BASE
    for key in ("maps", "views", "courtesy", "composite", "clouds"):
        if key == "views":
            lines = ["Views rendered by Earnalism. Synthetic narration.", "No NASA endorsement implied."]
        else:
            lines = wrap(s[key], cred, MAX_W)
        assert " ".join(lines) == s[key], key
        for ln in lines:
            out.append((ln, cred, y))
            y += LEAD
        y += GAP
    return out


def boxes() -> list:
    res = []
    for text, f, base in layout():
        x0, y0, x1, y1 = f.getbbox(text, anchor="ms", features=["lnum"])
        res.append((960 + x0 / 2, base + y0 / 2, 960 + x1 / 2, base + y1 / 2, text))
    return res


def check() -> list:
    errs = []
    for x0, y0, x1, y1, t in boxes():
        if x0 < 96 or x1 > 1824 or y0 < 54 or y1 > 929:
            errs.append(f"outside title-safe: {t!r} {(x0, y0, x1, y1)}")
        if x1 > MARK[0] and y0 < MARK[3] and x0 < MARK[2]:
            errs.append(f"under the mark's lockup: {t!r} {(x0, y0, x1, y1)}")
    return errs


_LAYER = {}


def layer():
    if "l" not in _LAYER:
        im = Image.new("L", (3840, 2160), 0)
        d = ImageDraw.Draw(im)
        for text, f, base in layout():
            d.text((1920, base * 2), text, font=f, fill=255, anchor="ms", features=["lnum"])
        _LAYER["l"] = np.asarray(im.resize((1920, 1080), Image.LANCZOS), dtype=np.float32)[..., None] / 255.0
    return _LAYER["l"]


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
    a = layer()
    return np.clip(np.rint(ground * (1.0 - a) + np.array(INK, np.float32) * a), 0, 255).astype(np.uint8)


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
                     font={"family": "Cormorant Garamond", "weight": 600, "file": str(FONT.relative_to(ROOT)), "sha256": O.C.sha256(FONT),
                           "licence": "SIL OFL 1.1, static/maison/fonts/fontsource-variable-cormorant-garamond-5.3.0-OFL.txt"},
                     cap_px={"hero": CAP_HERO, "credit": CAP_CREDIT})
    man.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    print(res["review"]["clip_sha256"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
