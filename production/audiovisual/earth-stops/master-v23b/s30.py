#!/usr/bin/env python3
"""V23 (maker b), shot 30 (V22-10): the navy ground between two black shots is made black.  The picture, words and cue
times are those of master-v22b/shot30.py (not edited); only the star ground's two colours change, in memory.

    s30.py --stills DIR FRAME... | --out | --check            (python -B)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V22 = HERE.parent / "master-v22b"
sys.path.insert(0, str(V22))
import lib as L          # noqa: E402
import shot30 as S       # noqa: E402

_G, PARAMS = L._grounds()                        # cached: every later frame reads these same params
PARAMS["grounds"]["G-space"].update(top="#000000", bottom="#000000")
L.MEDIA = HERE.parent / "media/diagram-master-v23b"

if __name__ == "__main__":
    sys.exit(L.run(30, S.FRAMES, S.draw, ["input-moon-colour-4k.tif", "input-moon-height-4ppd.tif"], sys.argv[1:]))
