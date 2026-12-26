#!/usr/bin/env python3
"""Shot 65, revision fv1: the master's end card (openend.py, review variant: dissolve from shot 64, no tag, fade out) drawn with the vector
revision's card, which adds the credit line for the estimated cloud map of shot 07. openend.py and its specs are not changed.

    rev8_card.py --still DIR --frames 96 185
    rev8_card.py --out DIR
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
VEC = HERE.parent / "vector"
ROOT = HERE.parents[3]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frames", type=int, nargs="+", default=[96])
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(HERE))
    import openend as O
    sys.path.insert(1, str(VEC))
    m = importlib.util.spec_from_file_location("vrev8", VEC / "rev8.py")
    V = importlib.util.module_from_spec(m)
    m.loader.exec_module(V)
    V.install()
    spec = O.load(65)
    if a.still:
        a.still.mkdir(parents=True, exist_ok=True)
        for i in a.frames:
            fr, _ = O.frame_65(spec, i, "review")
            Image.fromarray(fr).save(a.still / f"shot-65-f{i:04d}.png")
        return 0
    res = O.build(spec, {"review": a.out})
    clip = a.out / O.out_name(65)
    vs = VEC / "shots-v7" / "shot-65.json"
    man = a.out / "shot-65.manifest.json"
    d = json.loads(man.read_text(encoding="utf-8"))
    d["card"]["vector_spec_sha256"] = sha(vs)
    d["card"]["vector_spec"] = str(vs.relative_to(ROOT))
    man.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    rec = {"shot": 65, "state": "maker's state, not accepted", "file": clip.name, "bytes": clip.stat().st_size, "sha256": sha(clip),
           "spec": {"path": str(vs.relative_to(ROOT)), "sha256": sha(vs)}, "driver_sha256": sha(__file__),
           "vector_driver_sha256": sha(VEC / "rev8.py"), "variant": "review (no corner tag, as contract v5 es15)"}
    (a.out / "shot-65.record.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(clip, res["review"]["clip_sha256"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
