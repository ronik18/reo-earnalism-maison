#!/usr/bin/env python3
"""V22 second pass, shot 65 (H1, P32): the closing references/credits card on two pages inside the same 192 frames.

The card of master-v21c/scripts/rev_v21c_65.py (same face, same collage, every line word for word), with
  H1   two pages, left-aligned groups with space between them, set so a capital is at least 44 px high (was about 37):
       page A maps, night lights, Moon maps, views rendered; page B ISS photograph, 2012 composite, narration and
       endorsement line.  Page B also stands in the end sequence's 2 s hold, which takes frame 179.
  P32  the globes behind are brighter (collage 0.48 of full, was 0.34; backing 0.74, was 0.80).
The card cannot be read at 3 words a second in this length: about 8 s of credits carry about 110 words.  The same lines
belong in the description.  The closing fade (frames 180 to 191) is unchanged and is cut by the assembly.

    s65.py --check | --still DIR FRAME.. | --out DIR      (python -B)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
sys.path.insert(0, str(EARTH / "master-v21c/scripts"))
import rev_v21c_65 as B       # noqa: E402

V17, V16, C, R = B.V17, B.V16, B.C, B.R
SIZE, LEAD, GAP, WIDEST, LEFT = 62, 74, 40, 1600, 160
HERO, HERO_Y, RULE_Y, FIRST_Y = 68, 106, 156, 250
DIM, BACK_ALPHA = 0.48, 0.74
A_OUT, B_IN, RAMP = 108, 116, 8               # page A fades out from 108, page B fades in from 116
INK = (232, 234, 240)
STRINGS = dict(json.loads(R.SPEC.read_text(encoding="utf-8"))["strings"], night=V17.NIGHT, moon=B.MOON)
VIEWS, NARRATION = STRINGS["views"].split(". Synthetic")
VIEWS, NARRATION = VIEWS + ".", "Synthetic" + NARRATION
PAGES = ([STRINGS["maps"], V17.NIGHT, B.MOON, VIEWS], [STRINGS["courtesy"], STRINGS["composite"], NARRATION])


def wrap(text):
    f = R.face(SIZE)
    lines = [""]
    for word in text.split(" "):
        t = f"{lines[-1]} {word}".strip()
        if lines[-1] and f.getlength(t) / 2 > WIDEST:
            lines.append(word)
        else:
            lines[-1] = t
    assert " ".join(lines) == text
    return lines


def page_lines(k):
    out, y = [], FIRST_Y
    for group in PAGES[k]:
        for line in wrap(group):
            out.append((line, y))
            y += LEAD
        y += GAP
    return out


def boxes(k):
    res = []
    for text, y in page_lines(k):
        x0, y0, x1, y1 = R.face(SIZE).getbbox(text, anchor="lm")
        res.append((LEFT + x0 / 2 - 1, y + y0 / 2 - 1, LEFT + x1 / 2 + 1, y + y1 / 2 + 1, text))
    return res


def panel():
    b = boxes(0) + boxes(1)
    return (LEFT - 56, 188, max(x[2] for x in b) + 56, max(x[3] for x in b) + 30)


_CACHE = {}


def mask(kind):
    if kind not in _CACHE:
        m = Image.new("L", (3840, 2160), 0)
        d = ImageDraw.Draw(m)
        if kind == "hero":
            d.text((LEFT * 2, HERO_Y * 2), STRINGS["earnalism"], font=R.face(HERO), fill=255, anchor="lm", stroke_width=2,
                   stroke_fill=255)
        elif kind == "rule":
            d.line((LEFT * 2, RULE_Y * 2, (LEFT + 160) * 2, RULE_Y * 2), fill=255, width=4)
        elif kind == "panel":
            d.rounded_rectangle([v * 2 for v in panel()], radius=36, fill=255)
        else:
            for text, y in page_lines(kind):
                d.text((LEFT * 2, y * 2), text, font=R.face(SIZE), fill=255, anchor="lm", stroke_width=2, stroke_fill=255)
        _CACHE[kind] = np.asarray(m.resize((1920, 1080), Image.LANCZOS), dtype=np.float32)[..., None] / 255.0
    return _CACHE[kind]


def step(i, start):
    return min(max((i - start + 1) / float(RAMP), 0.0), 1.0)


def card_frame(spec, i):
    V16.DIM = DIM
    ground = V17._collage(spec, i).astype(np.float32)
    a = mask("panel") * BACK_ALPHA
    ground = ground * (1.0 - a) + V17.BACK_INK * a
    shown = step(i, 12)
    for kind, ink, alpha in (("hero", R.GOLD, shown), ("rule", R.RULE_INK, shown),
                             (0, INK, shown * (1.0 - step(i, A_OUT))), (1, INK, step(i, B_IN))):
        if alpha > 0:
            k = mask(kind) * alpha
            ground = ground * (1.0 - k) + np.array(ink, np.float32) * k
    return np.clip(np.rint(ground), 0, 255).astype(np.uint8)


def lum(c):
    c = np.asarray(c, np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c @ np.array([0.2126, 0.7152, 0.0722])


def contrast(spec):
    """Lowest contrast of the credit ink over the brightest 1 per cent of the ground under any line, every sixth frame."""
    V16.DIM = DIM
    a = mask("panel") * BACK_ALPHA
    worst = 99.0
    for i in range(0, 192, 6):
        g = V17._collage(spec, i).astype(np.float32) * (1 - a) + V17.BACK_INK * a
        for k in (0, 1):
            for x0, y0, x1, y1, _ in boxes(k):
                bg = float(np.percentile(lum(g[int(y0):int(y1), int(x0):int(x1)]), 99))
                worst = min(worst, (float(lum(INK)) + 0.05) / (bg + 0.05))
    return worst


def check(spec):
    errs = []
    text = " ".join(line for k in (0, 1) for line, _ in page_lines(k))
    for key in ("maps", "courtesy", "composite", "night", "moon"):
        if STRINGS[key] not in text:
            errs.append(f"missing word for word: {key}")
    for part in (VIEWS, NARRATION):
        if part not in text:
            errs.append(f"missing word for word: {part}")
    if "estimated" in text:
        errs.append("the estimated-cloud line is on the card")
    x0, y0, x1, y1 = R.face(SIZE).getbbox("H", anchor="ls", stroke_width=2)
    cap = (y1 - y0) / 2
    if cap < 44:
        errs.append(f"capital height {cap:.1f} px is under 44")
    for k in (0, 1):
        for bx0, by0, bx1, by1, t in boxes(k):
            if bx0 < 96 or bx1 > 1824 or by0 < 54 or by1 > 1026:
                errs.append(f"outside title-safe: {t!r} {(round(bx0), round(by0), round(bx1), round(by1))}")
            if bx1 > 1700 and by0 < 210:
                errs.append(f"in the emblem's area: {t!r}")
    worst = contrast(spec)
    if worst < 7.0:
        errs.append(f"contrast {worst:.2f} is under 7")
    return errs, cap, worst


def main(argv):
    m, frame = C.card()                          # installs the dissolve from shot 64 and the closing fade, then:
    R.O.card_frame = card_frame
    spec = R.O.load(65)
    errs, cap, worst = check(spec)
    info = f"cap {cap:.1f} px, worst contrast {worst:.2f}, lines {len(page_lines(0))} + {len(page_lines(1))}, panel {tuple(round(v) for v in panel())}"
    if errs or argv[0] == "--check":
        print("shot 65:", errs or "ok", "|", info)
        return 1 if errs else 0
    if argv[0] == "--still":
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        for i in map(int, argv[2:]):
            Image.fromarray(frame(i)).save(out / f"shot-65-f{i:04d}.png")
        print(info)
        return 0
    out = Path(argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    clip = out / "shot-65-finished.mp4"
    raw = m.yuv(frame(i) for i in range(m.N65))
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r",
                    "24", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-qp", "0", "-colorspace", "bt709",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(clip)], input=raw, check=True)
    drivers = [Path(__file__).resolve(), Path(B.__file__).resolve(), Path(V17.__file__).resolve(), Path(V16.__file__).resolve()]
    note = {"shot": 65, "state": "maker's state, not accepted", "findings": ["H1", "P32"], "frames": m.N65, "clip": clip.name,
            "clip_sha256": C.sha(clip), "pages": [[line for line, _ in page_lines(k)] for k in (0, 1)],
            "page_frames": {"a": [12, A_OUT + RAMP - 1], "b": [B_IN, 179]}, "cap_px": cap, "worst_contrast": round(worst, 2),
            "background": {"dim": DIM, "backing_alpha": BACK_ALPHA,
                           "plates": [{"path": str((V16.M / n).relative_to(V16.ROOT)), "sha256": C.sha(V16.M / n)}
                                      for n in sorted({n for _, _, ns in V16.ROWS for n in ns})]},
            "drivers": [{"path": str(p.relative_to(V16.ROOT)), "sha256": C.sha(p)} for p in drivers]}
    (out / "shot-65.manifest.json").write_text(json.dumps(note, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(clip, C.sha(clip))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
