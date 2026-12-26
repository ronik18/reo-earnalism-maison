#!/usr/bin/env python3
"""Version 9, lane B, shot 29. The chain of master-v22c (not edited); what changes is here.

W8-07  the box arrives with all its words (the second row no longer waits for the word `how`; the box stands 36 frames
       less empty and reads whole from frame 5). Also: the three-line source note goes from 44 to 50 px, clear of the globe.

    s29.py --stills DIR FRAME... | --out | --check            (python -B)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C                                                  # noqa: E402
sys.path.insert(0, str(HERE.parent / "master-v22c/scripts"))
import rev2_v22c as R                                               # noqa: E402
import s_night as S                                                 # noqa: E402

NOTE_PX, NOTE_PITCH = 50, 62


def shot29(i):
    img = S.sky()
    S.earth(img, S.ease(i, S.Q.at(29, "how"), S.Q.frames(29) - 8))
    S.tag(img, "Case 3: no spin left")
    S.lines(img, ["satellite composite, not live", "today's lights, for place only", "night side lightened"],
            136, 232, NOTE_PX, NOTE_PITCH, colour=S.NOTE)
    S.panel_build(img, i, [[("Not modelled:", 0)], [("its temperatures", 0)]], 106, 790, 58, 74)
    return img


S.SHOTS[29] = shot29


def main(argv):
    if argv[0] == "--check":
        return R.check([29])
    if argv[0] == "--stills":
        return R.main(["--stills", argv[1], "29:" + ",".join(argv[2:])])
    rc = R.render(29, C.MEDIA)
    C.stamp(C.MEDIA / "shot-29.manifest.json", __file__, "W8-07: the box arrives with all its words; source note 50 px")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
