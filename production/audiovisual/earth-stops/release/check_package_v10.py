#!/usr/bin/env python3
"""The checks of check_package_v9.py for the version 7 package: description-youtube-v11.md and, unless --contract says
otherwise, contract v17. Two checks are added (nothing is taken out beyond v9): every credit line of the end card, as
contract scene es15 quotes it and as the shot 65 card draws it, is in the description word for word (owner section DC),
and the removed estimated-cloud credit is not there.

It reads text only. It does not read the master, the thumbnails or the captions, and a pass is not a review."""
import importlib.util, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("check_package_v1", HERE / "check_package.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
_read = C.read_text
del C.DISCLOSURE["script AI assistance"]        # owner section BW, as since v7

DESCRIPTION = "description-youtube-v11.md"
CONTRACT = C.TITLE_ROOT / "prove" / "contract-v17.json"
# Drawn on the card and not quoted in es15 (master-v22b/s65.py, night line).
NIGHT_LINE = ("Night lights: NASA Earth Observatory image by Robert Simmon, using Suomi NPP VIIRS data provided courtesy "
              "of Chris Elvidge (NOAA National Geophysical Data Center).")


def paste_block(release, problems):
    text = _read(release / DESCRIPTION, problems, "description")
    if text is None:
        return None
    found = C.PASTE_RE.findall(text)
    if len(found) != 1:
        problems.add("description", f"expected exactly one PASTE-BEGIN/PASTE-END block, found {len(found)}")
        return None
    return found[0]


C.paste_block = paste_block


def end_card_lines(contract):
    """The quoted credit lines of scene es15; an empty answer is a failure, never a skip."""
    for scene in json.loads(Path(contract).read_text(encoding="utf-8"))["scenes"]:
        for item in scene.get("must_show", []):
            if "with these credit lines, word for word" in item:
                return re.findall(r"'(.+?\.)'(?=, '|$)", item.split("word for word:", 1)[1].strip())
    return []


def check_end_card(desc, contract, problems):
    lines = end_card_lines(contract)
    if len(lines) < 5:
        problems.add("end_card", f"expected five credit lines in contract scene es15, read {len(lines)}")
    for line in lines + [NIGHT_LINE]:
        if line not in desc:
            problems.add("end_card", f"end-card credit not in the description, word for word: {line[:60]!r}")
    if re.search(r"(?i)\bestimat", desc):
        problems.add("end_card", "the removed estimated-cloud wording is in the description")


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if "--contract" not in args:
        args += ["--contract", str(CONTRACT)]
    release = Path(args[args.index("--release-dir") + 1]) if "--release-dir" in args else HERE
    problems = C.Problems()
    desc = paste_block(release, problems)
    if desc is not None:
        check_end_card(desc, args[args.index("--contract") + 1], problems)
    for check, message in problems:
        print(f"FAIL {check}: {message}")
    return max(C.main(args), 1 if problems else 0)


if __name__ == "__main__":
    sys.exit(main())
