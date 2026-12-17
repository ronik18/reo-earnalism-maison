#!/usr/bin/env python3
"""Write a ready template of the owner's `eav.source-rights/1` file for the Earth-stops script (format: skills/earnalism-audiovisual/references/sources.md).

  python3 -I make_rights_template.py [INPUT] [--out FILE]

INPUT defaults to docs/media-studio/flagship/earth-stops/script-v7.4-reading.md; its sha256 is filled into `input_sha256`. Basis is `owned_original`; the six
regions come from contracts/publication-policy.json `whitelist` (read, never typed here), each with status `owned`. `by`, `quote` and `at` are EMPTY: they are
the owner's name, the owner's own words and the owner's time, and the reader (sourcerights) refuses the file until the owner fills them. `evidence` is one empty
entry the owner replaces with the evidence files (path, sha256, ref). Nothing here is a sign-off, nothing is filled for the owner, and this script is not `init`.
If the adapter is to read another file (the sources.md Markdown subset refuses tables and inline code, and the reading copy's second line has backticks), pass
that file: the sha must be that of the exact input the adapter reads.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DEFAULT_INPUT = ROOT / "docs/media-studio/flagship/earth-stops/script-v7.4-reading.md"


def main(argv):
    out = HERE / "owner-rights-template.json"
    args = list(argv)
    if "--out" in args:
        i = args.index("--out")
        out = Path(args[i + 1])
        del args[i:i + 2]
    src = Path(args[0]) if args else DEFAULT_INPUT
    wl = json.loads((ROOT / "contracts/publication-policy.json").read_text(encoding="utf-8"))["whitelist"]
    doc = {"schema": "eav.source-rights/1", "basis": "owned_original", "by": "", "quote": "", "at": "",
           "input_sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
           "regions": {c: {"status": "owned"} for c in wl},
           "evidence": [{"path": "", "sha256": "", "ref": ""}]}
    out.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out} for {src.name} (sha256 {doc['input_sha256'][:16]}); by, quote, at and evidence are the owner's to fill")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
