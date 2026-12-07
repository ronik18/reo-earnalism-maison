#!/usr/bin/env python3
"""Measure whether the face gate's detection is unchanged between an older commit and the current source.

Used when a recorded calibration pins older gate code and its labelled files are gone: `eav calibrate --gate face
--carry-over <this script's --out file>` then carries the record over, only when every compared verdict is identical.

    python3 scripts/gate_equivalence.py --old-commit <sha> --out measured.json MEDIA...

For each clip or still it runs the old module (git show <sha>:...facegate.py, run from a temporary folder) and the
current `eav.facegate.check` in default mode and with `expect_face`, and compares `findings`, `pass`, `needs_review`,
`flagged_frames` and `notes`. Nothing in the repository is written; media are only read. Run it from software/.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOFTWARE = HERE.parent
REPO = next(p for p in HERE.parents if (p / "AGENTS.md").is_file())
KEYS = ("findings", "pass", "needs_review", "flagged_frames", "notes")
MODES = ("default", "expect_face")


def load_old(commit: str, tmp: Path):
    rel = (SOFTWARE / "eav" / "facegate.py").relative_to(REPO).as_posix()
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{rel}"], capture_output=True, text=True, check=True).stdout
    src = src.replace("from . import calibrate", "from eav import calibrate", 1)
    path = tmp / "oldfacegate.py"
    path.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("oldfacegate", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--old-commit", required=True, help="the commit whose eav/facegate.py the record pins")
    ap.add_argument("--out", required=True, help="the measurement file `calibrate --carry-over` reads")
    ap.add_argument("media", nargs="+", help="clips and stills to compare on (read only)")
    a = ap.parse_args(argv)
    sys.path.insert(0, str(SOFTWARE))
    from eav import calibrate, facegate as new
    with tempfile.TemporaryDirectory() as t:
        old = load_old(a.old_commit, Path(t))
        old.THRESHOLDS_RECORD = new.THRESHOLDS_RECORD   # it looks its note up beside its own file
        pairs = identical = 0
        diffs, errors = [], []
        for m in a.media:
            for mode in MODES:
                ef = mode == "expect_face"
                try:
                    o, n = old.check(m, expect_face=ef), new.check(m, expect_face=ef)
                except Exception as e:   # a file the gate cannot read is not a comparison
                    errors.append(f"{Path(m).name} {mode}: {type(e).__name__}")
                    continue
                pairs += 1
                bad = [k for k in KEYS if o.get(k) != n.get(k)]
                if bad:
                    diffs.append({"media": Path(m).name, "mode": mode, "differs": bad})
                else:
                    identical += 1
                print(("SAME" if not bad else "DIFF"), Path(m).name, mode, flush=True)
    doc = {"gate": "face", "old_commit": a.old_commit, "old_code_sha256": old_sha(a.old_commit),
           "new_code_sha256": calibrate.code_sha256("face"), "pairs": pairs, "identical": identical,
           "media": [Path(m).name for m in a.media], "modes": list(MODES), "compared_keys": list(KEYS),
           "differences": diffs, "errors": errors,
           "basis": (f"old facegate.py at {a.old_commit} against the current one on {len(a.media)} media file(s), "
                     f"default and expect_face modes: {identical} of {pairs} verdicts identical on {', '.join(KEYS)}")}
    Path(a.out).write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(doc["basis"])
    return 0 if pairs and identical == pairs else 1


def old_sha(commit: str) -> str:
    import hashlib
    rel = (SOFTWARE / "eav" / "facegate.py").relative_to(REPO).as_posix()
    raw = subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{rel}"], capture_output=True, check=True).stdout
    return hashlib.sha256(raw).hexdigest()


if __name__ == "__main__":
    sys.exit(main())
