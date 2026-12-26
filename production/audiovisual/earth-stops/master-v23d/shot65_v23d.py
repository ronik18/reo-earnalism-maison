#!/usr/bin/env python3
"""Version 8, shot 65 (P32 and the 64 to 65 join): the two-page card of master-v22b/s65.py, with
  P32   the globes behind brighter (collage 0.66 of full, was 0.48; backing 0.72, was 0.74);
  join  the opening dissolve leaves from shot 64 as the film now draws it (master-v22c/scripts/s_end.py), continued on its
        own footage.  The clip in use still dissolved from an older build of shot 64, so "braking ends when a day matches a
        lengthened month" vanished at the cut and the other labels changed size.
Card words, sizes, page times, the 12-frame dissolve and the 12-frame closing fade are unchanged.
The end sequence's hold is taken from frame 179 of this clip, so it has to be rebuilt on it.  Maker's code.

    shot65_v23d.py --stills DIR FRAME... | --out DIR | --check       (python -B)
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
sys.path[:0] = [str(EARTH / "master-v22b"), str(EARTH / "master-v22c/scripts")]
import s65 as B          # noqa: E402
import look_v22c as L    # noqa: E402
import mv3_v22c as M     # noqa: E402
import cues_v22c as Q    # noqa: E402
import s_end as E        # noqa: E402

B.DIM, B.BACK_ALPHA = 0.66, 0.72
N64 = Q.frames(64)


def footage64(i):
    """s_end.footage64 with its slow pull-back held at its last state on the frames past the end of shot 64."""
    u = min(i / (N64 - 1), 1.0)
    z = E.WIDE + (E.TIGHT - E.WIDE) * (1 - math.cos(math.pi * u)) / 2
    w, h = 2560 / z, 1440 / z
    box = (1280 - w / 2, 720 - h / 2, 1280 + w / 2, 720 + h / 2)
    im = Image.fromarray((np.clip(M.raw(224 + i), 0, 1) * 255 + 0.5).astype(np.uint8))
    return np.asarray(im.resize((L.W, L.H), Image.LANCZOS, box=box), np.float32) / 255.0, z


E.footage64 = footage64


def shot64_frame(i):
    L.CTX.update(shot=64, frame=i)
    L.BOXES.clear()
    L.BODIES.clear()
    img = E.shot64(i)
    if L.BREACH:
        raise SystemExit(f"REFUSED: {L.BREACH[:3]}")
    return L.to_u8(img, 64, i)


def tail(spec, k, variant):
    """Stands in for openend.earth_tail: shot 64 continued by k + 1 frames."""
    n = 224 + N64 + k
    return shot64_frame(N64 + k), {"file": n, "number": n, "png_sha256": M._index()[n][3]}


def build():
    m, frame = B.C.card()                  # installs the dissolve and the closing fade, then:
    B.R.O.card_frame = B.card_frame
    B.R.O.earth_tail = tail
    return m, frame, B.R.O.load(65)


def main(argv):
    m, frame, spec = build()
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
    drivers = [Path(__file__).resolve(), Path(B.__file__).resolve(), Path(B.B.__file__).resolve(), Path(B.V17.__file__).resolve(),
               Path(B.V16.__file__).resolve(), Path(E.__file__).resolve(), Path(L.__file__).resolve()]
    note = {"shot": 65, "state": "maker's state, not accepted", "findings": ["P32", "join from shot 64"], "frames": m.N65,
            "clip": clip.name, "clip_sha256": L.sha(clip), "bytes": clip.stat().st_size,
            "pages": [[line for line, _ in B.page_lines(k)] for k in (0, 1)], "cap_px": cap, "worst_contrast": round(worst, 2),
            "background": {"dim": B.DIM, "backing_alpha": B.BACK_ALPHA},
            "drivers": [{"path": str(p.relative_to(L.ROOT)), "sha256": L.sha(p)} for p in drivers]}
    (out / "shot-65.manifest.json").write_text(json.dumps(note, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(clip, note["clip_sha256"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
