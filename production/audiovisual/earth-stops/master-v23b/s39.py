#!/usr/bin/env python3
"""V23 (maker b), shot 39 (V22-10): the navy ground between two black shots is made black.  The picture, words and cue
times are those of master-v20b/composite/rev_v20b.py (not edited); only the star ground's two colours change, in memory.

    s39.py --stills DIR FRAME... | --out | --check            (python -B)
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "master-v20b/composite"))
import rev_v20b as R     # noqa: E402

OUT = HERE.parent / "media/diagram-master-v23b"
_build = R.build


def build(n):
    V, P, recipe = _build(n)
    base = V.params_v10

    def black():
        params = base()
        params["grounds"]["G-space"].update(top="#000000", bottom="#000000")
        return params
    V.params_v10 = black
    return V, P, recipe


R.build = build

if __name__ == "__main__":
    a = sys.argv[1:]
    out = a == ["--out"]
    code = R.main(["39", "--out", str(OUT)] if out else ["39", *a])
    if out and not code:
        p = OUT / "shot-39.manifest.json"
        man = json.loads(p.read_text(encoding="utf-8"))
        man["v23b_driver"] = {"path": str(Path(__file__).resolve().relative_to(R.ROOT)), "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                              "change": "ground black (V22-10)"}
        p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    sys.exit(code)
