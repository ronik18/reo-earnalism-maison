#!/usr/bin/env python3
"""Shot 34, V16 (finding V15F-03; contract v10, scene es08 and row R-E8). Maker's state: nothing here accepts a clip.

The lower third reads 'textbook picture: assumes today's heating' (not struck through), then 'a day that lasts a year: not that
picture', in the same inset. The builder is docs/media-studio/render/composite/photo.py, not edited: its spec path, the two strings,
the strike drawing and the two checks that name the strike are replaced in memory. The V14 reading tail of the last line stands.

    rev_v16_34.py --check | --still DIR --frame F.. | --out DIR [--frames-dir DIR]     (python -B)

--out writes the clip and its records; the 156 lossless frames go to --frames-dir (scratch; default OUT/frames).
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "docs/media-studio/render/composite"))
import photo as M      # noqa: E402

SPEC = HERE / "specs/v16/shot-34.json"
TAIL34_DAY = 2.25      # as V14 (rev_v14.py): the nine-word last line arrives at 4.25 s
STATEMENTS = ("textbook picture: assumes today's heating", "a day that lasts a year: not that picture")
ACTIONS = ["lower", "highlight", "day"]


def load():
    M.SPEC34_PATH, M.STATEMENTS34, M.HEADING34 = SPEC, STATEMENTS, ""
    M.strike_prims34 = lambda spec, t: []
    static = M.static34_prims
    M.static34_prims = lambda spec: [p for p in static(spec) if not (p.get("key") == "heading" and not spec["inset"]["heading"])]
    inset = M.inset_problems34

    def inset_problems(spec, frames=None):          # the base rule reads a strike entry: give it one in a copy, drawn by nothing
        return inset(dict(spec, inset=dict(spec["inset"], strike={"statement": 0, "cue": "lower"})), frames)

    def timing_problems(spec):
        out = []
        if int(spec["frames"]) != M.FRAMES34:
            out.append(f"{spec['frames']} frames, timing v5 gives {M.FRAMES34}")
        ts = [float(c["t"]) for c in spec["cues"]]
        if [c["action"] for c in spec["cues"]] != ACTIONS:
            out.append(f"cues are {', '.join(ACTIONS)} in that order")
        if any(b - a < M.RU.EVENT_GAP - 1e-9 for a, b in zip(ts, ts[1:])):
            out.append("two arrivals closer than 0.4 s")
        if M.cue(spec, "lower") != 0.0:
            out.append("the textbook statement is on screen from the cut")
        if "strike" in spec["inset"]:
            out.append("contract v10: the lower third is not struck through")
        return out + M.RU.cue_problems(spec)

    M.inset_problems34, M.timing_problems34 = inset_problems, timing_problems
    plain = M.RU.tail_for
    M.RU.tail_for = lambda spec, action: TAIL34_DAY if spec.get("shot") == 34 and action == "day" else plain(spec, action)
    s = M.load34()
    day = next(c for c in s["cues"] if c["action"] == "day")
    assert abs(day["t"] - (s["duration"] - TAIL34_DAY)) < 1e-6
    s["retime_log"] = [x for x in s["retime_log"] if "(day)" not in x] + [
        f"V14: cue (day) at {day['t']} s: its nine-word line gets a {TAIL34_DAY} s reading tail (house rule 1.75 s); word at {day['word_t']}"]
    return s


def relative(out: Path, frames: Path) -> None:
    """The manifest names files by repository path, never by a machine path."""
    p = out / "shot-34.manifest.json"
    text = p.read_text(encoding="utf-8").replace(str(frames), "<scratch frames, not kept>").replace(str(ROOT) + "/", "")
    m = json.loads(text)
    m["frames_dir"] = "not kept: the 156 lossless frames were written to scratch; their sha256 values are in shot-34.frames.sha256"
    m["v16_driver"] = {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": M.C.sha256(__file__), "state": "maker's state, not accepted"}
    p.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    ap.add_argument("--out", type=Path)
    ap.add_argument("--frames-dir", type=Path)
    a = ap.parse_args(argv)
    s = load()
    if a.check:
        errs = M.check34(s)
        print("shot 34:", errs[:8] if errs else "ok")
        return 1 if errs else 0
    if a.still:
        a.still.mkdir(parents=True, exist_ok=True)
        for i in a.frame:
            Image.fromarray(M.render_frame34(s, i)).save(a.still / f"34-f{i:04d}.png")
        return 0
    out = a.out.resolve()
    frames = (a.frames_dir or out / "frames").resolve()
    frames.mkdir(parents=True, exist_ok=True)
    # build34 writes its PNGs under OUT/frames: build in the scratch folder's parent and copy the results, so none is kept in OUT
    work = frames.parent / "build34"
    shutil.rmtree(work, ignore_errors=True)
    M.build34(s, work)
    out.mkdir(parents=True, exist_ok=True)
    for name in ("shot-34.mov", "shot-34.manifest.json", "shot-34.frame-records.json", "shot-34.frames.sha256"):
        shutil.move(str(work / name), str(out / name))
    p = out / "shot-34.manifest.json"
    p.write_text(p.read_text(encoding="utf-8").replace(str(work), str(out.relative_to(ROOT))), encoding="utf-8")
    relative(out, work)
    shutil.rmtree(work, ignore_errors=True)
    print(out / "shot-34.mov", M.C.sha256(out / "shot-34.mov"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
