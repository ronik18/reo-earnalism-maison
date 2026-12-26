"""V22 second pass, lane b: the runner of the raster-drawn shots (35, 41, 55, 58, 65 and the coming-next card).

A shot gives `draw(canvas, frame, boxes)` on a float canvas (0..255).  The ground is the film's star field made black
(direction: black behind a globe).  Text boxes are checked on every frame (title-safe, emblem area, no overlap).

    <shot>.py --stills DIR FRAME... | --out DIR | --check
"""
import hashlib
import json
import os
import subprocess
import sys
from functools import lru_cache
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import lib as L     # noqa: E402

_JOB = {}


@lru_cache(maxsize=1)
def _ground_params():
    G, params = L._grounds()
    g = dict(params["grounds"]["G-space"], top="#000000", bottom="#010206")
    return G, dict(params, grounds=dict(params["grounds"], **{"G-space": g}))


def black(i=0, n=1) -> np.ndarray:
    G, params = _ground_params()
    return (np.clip(G.view("G-space", params, i, n), 0, 1) * 255.0).astype(np.float32)


def frame(f):
    canvas = black(f, _JOB["n"]).copy()
    boxes = {}
    _JOB["draw"](canvas, f, boxes)
    errs = set()
    L.check_boxes(boxes, f, errs)
    return np.clip(canvas + 0.5, 0, 255).astype(np.uint8), errs


def _one(f):
    img, errs = frame(f)
    return img.tobytes(), errs


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(shot, frames, draw, argv, maps=None, extra_code=()):
    _JOB.update(draw=draw, n=frames)
    mode = argv[0]
    if mode == "--stills":
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        for f in map(int, argv[2:]):
            img, errs = frame(f)
            Image.fromarray(img).save(out / f"shot-{shot:02d}-f{f:04d}.png")
            if errs:
                print(shot, sorted(errs))
        return 0
    frame(0)                                                   # load maps before the workers fork
    ctx = get_context("fork")
    if mode == "--check":
        errs = set()
        with ctx.Pool(3) as pool:
            for _d, e in pool.imap(_one, range(frames), chunksize=4):
                errs |= e
        print(shot, frames, sorted({f"{k}: {n}" for _, k, n in errs}) or "ok")
        return 1 if errs else 0
    if mode != "--out":
        raise SystemExit("--stills DIR FRAME... | --out DIR | --check")
    out_dir = Path(argv[1]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    path, part = out_dir / f"shot-{shot:02d}-finished.mp4", out_dir / f"shot-{shot:02d}-part.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r",
                           "24", "-i", "-", *L.ENC, str(part)], stdin=subprocess.PIPE)
    errs = set()
    with ctx.Pool(3) as pool:
        for data, e in pool.imap(_one, range(frames), chunksize=4):
            ff.stdin.write(data)
            errs |= e
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    L.refuse(errs)
    os.replace(part, path)
    code = [Path(__file__), HERE / "lib.py", Path(sys.argv[0]).resolve(), *extra_code]
    man = {"shot": shot, "clip": path.name, "clip_sha256": sha(path), "bytes": path.stat().st_size, "frames": frames,
           "fps": 24, "size": [1920, 1080], "maps": maps or {},
           "layout_check": sorted({f"{k}: {n}" for _, k, n in errs}),
           "code": {str(Path(p).resolve().relative_to(ROOT)): sha(p) for p in code}, "state": "maker's build; not accepted"}
    (out_dir / f"shot-{shot:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: man[k] for k in ("shot", "clip_sha256", "frames", "layout_check")}))
    return 0
