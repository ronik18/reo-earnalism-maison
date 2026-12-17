"""Shared readers for the Earth-stops assembly tools: timing version 4 and the shot plan (direction manifest v4).

Pure functions, standard library only.  Nothing here writes anything.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = HERE.parents[3]
TIMING = EARTH / "timing" / "timing-v4.json"
MANIFEST = ROOT / "docs/media-studio/flagship/earth-stops/direction-manifest-v4.md"
FPS = 24


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def load_timing(path=TIMING):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if d.get("fps") != FPS:
        raise ValueError("timing is not 24 fps")
    shots = d["shots"]
    pos = 0
    for s in shots:
        if s["start_frame"] != pos or s["end_frame"] - s["start_frame"] != s["frames"]:
            raise ValueError(f"shot {s['shot']}: frames do not follow on from the shot before")
        pos = s["end_frame"]
    if pos != d["totals"]["master_frames"]:
        raise ValueError("shot frames do not add up to the master's frame count")
    return d


def parse_table1(text):
    """{shot: {mode, kind, plate, fill, cover, counts, lane, line}} from 'table 1: timing and plate conditions'."""
    out = {}
    part = text.split("## Shot plan (65 shots), table 1", 1)[1].split("\n## ", 1)[0]
    for ln in part.splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) == 17 and c[0].isdigit():
            out[int(c[0])] = {"span": c[1], "line": c[2], "mode": c[10], "kind": c[11], "plate": c[12],
                              "fill": c[13], "cover": c[14], "counts": c[15], "lane": c[16]}
    return out


def parse_table2_templates(text):
    out = {}
    part = text.split("## Shot plan, table 2: content", 1)[1].split("\n## ", 1)[0]
    for ln in part.splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) >= 6 and c[0].isdigit():
            out[int(c[0])] = c[1]
    return out


def load_plan(path=MANIFEST):
    text = Path(path).read_text(encoding="utf-8")
    t1, t2 = parse_table1(text), parse_table2_templates(text)
    for k, v in t1.items():
        v["template"] = t2.get(k, "")
    return t1


def counted_shots(plan):
    """Shots the plan counts toward R-D4: a rendered plate (mode P) whose 'Counts' column says yes."""
    return sorted(k for k, v in plan.items() if v["mode"] == "P" and v["counts"].lower() == "yes")


def plate_share(timing, plan, exclude=()):
    """(counted_frames, master_frames, share, counted_shot_list); `exclude` drops shots from the count."""
    shots = [k for k in counted_shots(plan) if k not in set(exclude)]
    frames = {s["shot"]: s["frames"] for s in timing["shots"]}
    cf = sum(frames[k] for k in shots)
    mf = timing["totals"]["master_frames"]
    return cf, mf, cf / mf, shots
