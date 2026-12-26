#!/usr/bin/env python3
"""V24 (maker, lane D), shot 65: the card of master-v23d/shot65_v23d.py (not edited) with

  W8-13  the tiled wall of repeated Earth plates and the panel over it are gone: the ground is the film's plain star
         ground with one dim Earth, slowly turning, drawn from the film's own maps where shot 64 leaves its Earth
         (same place and size), so the dissolve reads as that Earth going down behind the credits;
  join   the opening dissolve leaves from shot 64 as master-v24d/s24d.py draws it.
Every credit line, its size, place and page time, the dissolve and the closing fade are unchanged.  The end sequence's
hold is frame 179 of this clip (end_v13.py).  Maker's code.

    shot65_v24d.py --stills DIR FRAME... | --out DIR | --check       (python -B)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
sys.path[:0] = [str(HERE), str(EARTH / "master-v23d")]
import s24d as N              # noqa: E402  (shot 64 with its inset; patches master-v22c/scripts/s_end.py)
import shot65_v23d as S       # noqa: E402

B, L = S.B, S.L
GLOBE = (961.4, 540.3, 500.4)          # shot 64's last Earth: centre and radius
VIEW = (15.0, -55.0)                   # lat0, lon0: the face shot 64 ends on
SUN = (0.35, 0.20, 0.90)
DIM65, TURN65 = 0.30, 2.0              # share of the globe's light; degrees a second, eastward


def ground(spec, i):
    L.BODIES.clear()
    img = L.sky()
    L.globe(img, *GLOBE, VIEW[0], VIEW[1], TURN65 * i / L.FPS, sun=SUN, alpha=DIM65)
    L.BODIES.clear()                   # the credits stand over this globe on purpose; their contrast is checked
    return L.to_u8(img, 65, i).copy()


B.V17._collage = ground
B.BACK_ALPHA = 0.0


def main(argv):
    m, frame, spec = S.build()
    errs, cap, worst = B.check(spec)
    info = f"cap {cap:.1f} px, worst contrast {worst:.2f}"
    if errs or argv[0] == "--check":
        print("shot 65:", errs or "ok", "|", info)
        return 1 if errs else 0
    if argv[0] == "--stills":
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        for i in map(int, argv[2:]):
            Image.fromarray(frame(i)).save(out / f"shot-65-f{i:04d}.png")
        print(info)
        return 0
    out = Path(argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    clip = out / "shot-65-finished.mp4"
    raw = m.yuv(frame(i) for i in range(m.N65))
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r",
                    "24", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-qp", "0", "-colorspace", "bt709",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(clip)], input=raw, check=True)
    drivers = [Path(__file__).resolve(), Path(N.__file__).resolve(), Path(S.__file__).resolve(), Path(B.__file__).resolve(),
               Path(B.B.__file__).resolve(), Path(B.V17.__file__).resolve(), Path(B.V16.__file__).resolve(),
               Path(N.E.__file__).resolve(), Path(L.__file__).resolve()]
    note = {"shot": 65, "state": "maker's state, not accepted", "findings": ["W8-13", "join from shot 64"], "frames": m.N65,
            "clip": clip.name, "clip_sha256": L.sha(clip), "bytes": clip.stat().st_size,
            "pages": [[line for line, _ in B.page_lines(k)] for k in (0, 1)], "cap_px": cap, "worst_contrast": round(worst, 2),
            "background": {"ground": "plain star ground, one Earth", "globe": GLOBE, "view": VIEW, "dim": DIM65,
                           "turn_deg_per_s": TURN65, "panel_alpha": B.BACK_ALPHA},
            "inputs": {str(p.relative_to(L.ROOT)): L.sha(p) for p in sorted(L.USED)},
            "drivers": [{"path": str(p.relative_to(L.ROOT)), "sha256": L.sha(p)} for p in drivers]}
    (out / "shot-65.manifest.json").write_text(json.dumps(note, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(clip, note["clip_sha256"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
