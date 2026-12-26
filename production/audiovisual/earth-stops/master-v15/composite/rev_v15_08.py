#!/usr/bin/env python3
"""V15 shot 8 (review finding V14-01): 'cosine of latitude' stands inside the plot, under the curve, in two lines, tied to the curve
by a short leader, so it reads as the curve's label and no longer as the horizontal axis title. Layout only; no figure or narration
changes. The reviewer's suggested axis title 'latitude' is not added: it would be a sixth text item (the lane's limit is five);
the axis keeps 'equator', '45°', 'pole'. V15-01 (v15 shot review): the leader now starts with its dot on the curve (it
stopped 10 px short of it, with the dot at the label end). Maker's state, not accepted.
Bound to rev_v11_08.py (which draws the upright axis title); nothing under docs/media-studio/render is written.

    rev_v15_08.py --check | --still DIR --frame F | --out DIR      (run with python -B)
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "docs/media-studio/render/composite"))
import rev_v11_08 as R  # noqa: E402

SPEC = HERE / "specs" / "shot-08.json"


def make_spec():
    s = json.loads(R.SPEC.read_text(encoding="utf-8"))
    els = {e["id"]: e for e in s["elements"]}
    els["tcos"].update(lines=["cosine of", "latitude"], xy=[1390, 512], align="centre")       # under the curve, left of the 45 degree guide
    s["elements"].append({"type": "leader", "id": "lcos", "cue": els["tcos"]["cue"], "from": [1390, 372], "to": [1390, 462], "with": "tcos"})
    s["notes"] = s["notes"] + ["V15 (V14-01): 'cosine of latitude' in two lines under the curve with a leader to it, as the curve's label."]
    SPEC.parent.mkdir(parents=True, exist_ok=True)
    SPEC.write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8")


_prims = R.E.text_prims


def text_prims(spec, t):
    """A two-baseline statement with a leader counts as one item (rules.row_report, exception b): mark the curve label as one."""
    return [dict(p, statement="cos", attached="leader") if p.get("eid") == "tcos" else p for p in _prims(spec, t)]


R.E.text_prims = text_prims
make_spec()
R.E.B.spec_path = R.E.spec_path = lambda n: SPEC

if __name__ == "__main__":
    raise SystemExit(R.E.main(["8"] + sys.argv[1:]))
