#!/usr/bin/env python3
"""The package checks of check_package.py, reading description-youtube-v7.md and contract v7.

One difference in what the description must say: "script AI assistance" is no longer demanded (owner instruction of 24 December
2026: keep to what law, platform rules, licences, the contract and earlier owner conditions require; no platform page on file
asks for script help to be disclosed, and no row of contract v7 does)."""
import importlib.util, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("check_package_v1", HERE / "check_package.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
_read = C.read_text
del C.DISCLOSURE["script AI assistance"]


def paste_block(release, problems):
    text = _read(release / "description-youtube-v7.md", problems, "description")
    if text is None:
        return None
    found = C.PASTE_RE.findall(text)
    if len(found) != 1:
        problems.add("description", f"expected exactly one PASTE-BEGIN/PASTE-END block, found {len(found)}")
        return None
    return found[0]


C.paste_block = paste_block

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--contract" not in args:
        args += ["--contract", str(C.TITLE_ROOT / "prove" / "contract-v7.json")]
    sys.exit(C.main(args))
