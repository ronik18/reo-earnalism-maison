"""Stage 1 of the second pass, lane c: proof stills (first frame, key moments, last frame at 1920x1080, and 390 px
copies where the lettering is heavy).  Renders no clip.  Usage: proofs2_v22c.py OUT [shot ...]"""
import multiprocessing
import sys
from pathlib import Path

from PIL import Image

import rev2_v22c as R

FRAMES = {15: (0, 40, 140, 168), 16: (0, 150, 240, 361), 18: (0, 100, 230, 287), 19: (0, 60, 140, 240, 278),
          26: (0, 50, 90), 27: (0, 20, 40), 29: (0, 50, 100), 36: (0, 100, 158), 37: (0, 100, 170, 190),
          38: (0, 60, 130), 42: (0, 40, 145), 43: (0, 110, 172, 210), 44: (0, 100, 195), 45: (0, 120, 200, 266),
          46: (0, 80, 114), 47: (0, 100, 155), 48: (0, 150, 240, 305), 49: (0, 100, 200, 233),
          50: (0, 140, 260, 340, 361), 51: (0, 140, 300, 381), 52: (0, 110, 170, 237), 53: (0, 45, 90),
          57: (0, 40, 81), 64: (0, 100, 133, 195)}
SMALL = {16: (361,), 19: (140, 278), 26: (90,), 27: (40,), 29: (100,), 36: (158,), 37: (190,), 43: (210,),
         44: (195,), 45: (266,), 46: (114,), 49: (233,), 50: (340,), 51: (381,), 52: (237,), 53: (90,), 64: (195,)}


def one(job):
    out, n, i = job
    im = Image.fromarray(R.frame(n, i))
    im.save(out / f"shot-{n:02d}-f{i:04d}.jpg", quality=92, subsampling=0)
    if i in SMALL.get(n, ()):
        im.resize((390, 219), Image.LANCZOS).save(out / "390" / f"shot-{n:02d}-f{i:04d}-390.jpg", quality=92,
                                                  subsampling=0)
    return n, i


def main(argv):
    out = Path(argv[0]).resolve()
    (out / "390").mkdir(parents=True, exist_ok=True)
    jobs = [(out, n, i) for n in ([int(a) for a in argv[1:]] or sorted(FRAMES)) for i in FRAMES[n]]
    with multiprocessing.get_context("fork").Pool(3) as pool:
        for n, i in pool.imap_unordered(one, jobs):
            print(n, i, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
