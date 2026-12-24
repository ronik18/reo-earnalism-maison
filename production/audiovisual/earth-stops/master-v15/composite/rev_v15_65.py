#!/usr/bin/env python3
"""V15 shot 65: the credits card set larger and in three groups, because the V11 card (24 px) could not be read on a phone
(390 px wide).  Every credit line is complete and word for word from vector/shots-v7/shot-65.json; only the size, the line
breaks and the spacing change.  Still far smaller than the first card (owner, 23 December: smaller type).  Maker's state.

    rev_v15_65.py --check | --still DIR FRAME... | --out DIR      (run with the render venv's python, -B)
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

V15 = Path(__file__).resolve().parents[1]
EARTH = V15.parent
ROOT = EARTH.parents[2]
RENDER = ROOT / "docs/media-studio/render"
sys.path.insert(0, str(RENDER / "composite"))
import rev_v11_65 as R          # noqa: E402

SIZE_HERO, SIZE_CREDIT, LEAD, GAP, WIDEST = 60, 44, 58, 34, 1500
HERO_Y, RULE_Y, FIRST_Y = 118, 170, 232
GROUPS = (("maps", "views"), ("courtesy", "composite"), ("clouds",))


def wrap(text):
    """Greedy lines no wider than WIDEST; the words are unchanged."""
    f = R.face(SIZE_CREDIT)
    lines = [""]
    for word in text.split(" "):
        t = f"{lines[-1]} {word}".strip()
        if lines[-1] and f.getlength(t) / 2 > WIDEST:
            lines.append(word)
        else:
            lines[-1] = t
    assert " ".join(lines) == text
    return lines


def layout():
    s = json.loads(R.SPEC.read_text(encoding="utf-8"))["strings"]
    out, y = [(s["earnalism"], SIZE_HERO, HERO_Y, R.GOLD)], FIRST_Y
    for keys in GROUPS:
        for key in keys:
            # the sentence about the narration starts on its own line, so no sentence is split across the narrow end
            parts = s[key].split(". Synthetic") if key == "views" else [s[key]]
            if len(parts) == 2:
                parts = [parts[0] + ".", "Synthetic" + parts[1]]
            for part in parts:
                for line in wrap(part):
                    out.append((line, SIZE_CREDIT, y, R.GREY))
                    y += LEAD
        y += GAP
    return out


R.layout = layout
R.RULE = (880, RULE_Y, 1040, RULE_Y)
R.MARK = (1747, 0, 1920, 173)          # the small emblem's clear zone (the end-sequence record), not the old wide lockup


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def card():
    spec = importlib.util.spec_from_file_location("rev_v14", V15.parent / "master-v14/composite/rev_v14.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    frame, _ = m.card65()
    return m, frame


def main():
    errs = R.check()
    if errs or sys.argv[1] == "--check":
        print("shot 65:", errs or "ok", "| lines:", len(layout()), "| lowest", round(max(b[3] for b in R.boxes())))
        return 1 if errs else 0
    m, frame = card()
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
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r", "24",
                    "-i", "-", "-c:v", "libx264", "-preset", "medium", "-qp", "0", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-color_range", "tv", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(clip)],
                   input=raw, check=True)
    note = {"shot": 65, "change": "credits set larger (44 px) in three groups; words unchanged",
            "lines": [line for line, *_ in layout()],
            "driver": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha(__file__)}}
    (out / "shot-65.labels.json").write_text(json.dumps(note, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(clip, sha(clip))
    return 0


if __name__ == "__main__":
    sys.exit(main())
