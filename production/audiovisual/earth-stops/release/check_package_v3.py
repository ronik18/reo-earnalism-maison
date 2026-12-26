#!/usr/bin/env python3
"""check_package.py for the v8 package: the same checks, reading description-youtube-v3.md and contract v6."""
import importlib.util, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("check_package_v1", HERE / "check_package.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
_read = C.read_text


def paste_block(release, problems):
    text = _read(release / "description-youtube-v3.md", problems, "description")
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
        args += ["--contract", str(C.TITLE_ROOT / "prove" / "contract-v6.json")]
    sys.exit(C.main(args))
