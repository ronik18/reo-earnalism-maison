#!/usr/bin/env python3
"""Shot 65, version 6 (lane v21c): the V17 card with the Moon-map credit added and the estimated-cloud credit taken off.
Maker's state: nothing here accepts a clip.

The card of master-v15/composite/rev_v17_65.py (same face, collage, panel and sizes) with two changes to the words:
  added    MOON, the credit of the Moon maps first used in version 6 (shot 30);
  removed  the string 'clouds' of vector/shots-v7/shot-65.json (review 199c8c2a65e0, finding F01): no clip that the version 6
           edit list reads uses the estimated cloud map (trace in docs/media-studio/direction/earth/v21c-handoff-20261225.md).
Every other line is word for word. Contract v14 scene es15 lists the removed line word for word, so it needs a new contract
version before this card can pass that row.

    rev_v21c_65.py --check | --still DIR FRAME... | --out DIR      (render venv python, -B)
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parents[1]
sys.path.insert(0, str(EARTH / "master-v15/composite"))
import rev_v17_65 as V17      # noqa: E402

V16, C, R = V17.V16, V17.C, V17.R
MOON = "Moon maps: NASA's Scientific Visualization Studio, CGI Moon Kit (Lunar Reconnaissance Orbiter data)."
REMOVED_KEY = "clouds"
C.GROUPS = (("maps", "night", "moon", "views"), ("courtesy", "composite"))


def layout() -> list:
    """rev_v17_65.layout with the string 'moon' beside 'night'; the groups above leave the key 'clouds' out."""
    s = dict(json.loads(R.SPEC.read_text(encoding="utf-8"))["strings"], night=V17.NIGHT, moon=MOON)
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


def words_check() -> list:
    """Every string of the V17 card is on this card word for word, except the removed one; the Moon line is."""
    s = dict(json.loads(R.SPEC.read_text(encoding="utf-8"))["strings"], night=V17.NIGHT)
    text = " ".join(line for line, *_ in layout())
    errs = [f"missing word for word: {k}" for k in ("earnalism", "maps", "night", "views", "courtesy", "composite")
            if s[k] not in text]
    if MOON not in text:
        errs.append("missing the Moon line")
    if "estimated" in text:
        errs.append("the estimated-cloud line is still on the card")
    return errs


def main():
    errs = R.check() + words_check()
    low = round(max(b[3] for b in R.boxes()))
    worst = V16.contrast()
    if worst < 7.0:
        errs.append(f"a line's contrast over the backing is {worst:.2f} (at least 7)")
    if errs or sys.argv[1] == "--check":
        print("shot 65:", errs or "ok", "| lines:", len(layout()), "| lowest", low, "| worst contrast", round(worst, 2))
        for line, size, y, _ in layout():
            print(f"  {size} px  y {y}  {line}")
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
    clip = out / "shot-65-finished.mp4"
    if clip.exists():
        sys.exit(f"{clip} exists: not overwritten")
    raw = m.yuv(frame(i) for i in range(m.N65))
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r", "24",
                    "-i", "-", "-c:v", "libx264", "-preset", "medium", "-qp", "0", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-color_range", "tv", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(clip)],
                   input=raw, check=True)
    plates = sorted({n for _, _, ns in V16.ROWS for n in ns})
    drivers = [Path(__file__).resolve(), Path(V17.__file__).resolve(), Path(V16.__file__).resolve(), Path(C.__file__).resolve()]
    note = {"shot": 65, "state": "maker's state, not accepted", "findings": ["F01"],
            "change": "V17 card: the Moon-map credit added, the estimated-cloud credit removed; every other line word for word",
            "credit_added": MOON,
            "credit_removed": json.loads(R.SPEC.read_text(encoding="utf-8"))["strings"][REMOVED_KEY],
            "contract_note": "contract v14 scene es15 lists the removed line word for word; a new contract version is needed",
            "lines": [line for line, *_ in layout()], "worst_contrast": round(worst, 2), "lowest_px": low, "frames": m.N65,
            "clip": clip.name, "clip_sha256": C.sha(clip), "bytes": clip.stat().st_size,
            "background": {"dim": V16.DIM, "backing_alpha": V17.BACK_ALPHA,
                           "plates": [{"path": str((V16.M / n).relative_to(V16.ROOT)), "sha256": C.sha(V16.M / n)} for n in plates]},
            "drivers": [{"path": str(p.relative_to(V16.ROOT)), "sha256": C.sha(p)} for p in drivers]}
    (out / "shot-65.labels.json").write_text(json.dumps(note, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(clip, C.sha(clip))
    return 0


if __name__ == "__main__":
    sys.exit(main())
