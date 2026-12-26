#!/usr/bin/env python3
"""Earth version 8, lane C picture fixes (master "v23"): driver for shots 19, 26, 27, 37, 38, 46, 49, 50.  Copied from
master-v22c (no master-v22* file is edited).  Stills, lettering checks and the clips.

    rev2_v23c.py --stills DIR SHOT:F,F,... [...]      PNG stills at 1920x1080
    rev2_v23c.py --check [SHOT ...]                   title-safe, emblem and moving-body check of every frame's lettering
    rev2_v23c.py SHOT --out DIR                       the clip, exactly the EDL's frame count, with its manifest

Maker's code and maker's renders: nothing here is accepted.  Run with python -B."""
import importlib
import json
import multiprocessing
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cues_v23c as Q          # noqa: E402
import look_v23c as L          # noqa: E402

MODULES = {"s_case2": (19,), "s_night": (26, 27), "s_core": (37, 38), "s_pole": (46,), "s_sat": (49, 50)}
OWNER = {n: m for m, ns in MODULES.items() for n in ns}
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
       "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def module(n):
    return importlib.import_module(OWNER[n])


def compose(n, i):
    L.CTX.update(shot=n, frame=i)
    L.BOXES.clear()
    L.BODIES.clear()
    img = module(n).SHOTS[n](i)
    L.uncrossed()
    return img


def frame(n, i):
    before = len(L.BREACH)
    img = compose(n, i)
    if len(L.BREACH) > before:
        raise SystemExit("REFUSED: " + "; ".join(f"shot {a} frame {b}: {c}" for a, b, c in L.BREACH[before:]))
    return L.to_u8(img, n, i)


def _one(job):
    b = frame(*job).tobytes()
    return b, [str(p) for p in L.USED]                # the workers read the inputs, so they report them


def check(shots, step=4):
    """Lettering rules only: the globes, cuts and footage are not drawn, so this is quick."""
    blank = lambda *a, **k: None
    bad = 0
    for n in shots:
        mod = module(n)
        for name in ("globe", "moon", "wedge", "egg", "inset19", "background", "backdrop", "slow_globe"):
            if name in vars(mod):
                setattr(mod, name, (lambda *a, **k: __import__("numpy").zeros((L.H, L.W, 3), "float32"))
                        if name in ("inset19", "backdrop") else blank)
        if "s_core" in vars(mod):
            mod.s_core.wedge = blank
        L.BREACH.clear()
        nf = Q.frames(n)
        for i in sorted(set(range(0, nf, step)) | {nf - 1}):
            compose(n, i)
        seen = {}
        for _, i, msg in L.BREACH:
            seen.setdefault(msg.split(":")[0], [i, i, msg])[1] = i
        for first, last, msg in seen.values():
            print(f"shot {n} frames {first}-{last}: {msg}")
        print(f"shot {n}: {nf} frames, every {step}th checked, {len(seen)} breach(es)")
        bad += len(seen)
    return 1 if bad else 0


def render(n, out):
    out.mkdir(parents=True, exist_ok=True)
    nf = Q.frames(n)
    mod = module(n)
    path = out / f"shot-{n:02d}-finished.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L.W}x{L.H}",
                           "-r", str(L.FPS), "-i", "-", "-frames:v", str(nf), *ENC, "-r", str(L.FPS), "-movflags",
                           "+faststart", str(path)], stdin=subprocess.PIPE)
    workers = int(os.environ.get("REV_V23C_WORKERS", "2"))
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        for b, used in pool.imap(_one, [(n, i) for i in range(nf)], chunksize=2):
            ff.stdin.write(b)
            L.USED.update(Path(p) for p in used)
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ffmpeg failed")
    row = Q.shot_row(n)
    code = sorted({HERE / "rev2_v23c.py"} | {Path(m.__file__) for m in list(sys.modules.values())
                                          if getattr(m, "__file__", None) and Path(m.__file__).parent == HERE})
    man = {"shot": n, "clip": path.name, "clip_sha256": L.sha(path), "bytes": path.stat().st_size, "frames": nf,
           "fps": L.FPS, "size": [L.W, L.H], "replaces": {k: (str(Path(v).relative_to(L.ROOT)) if k == "path" else v) for k, v in row["source"].items()},
           "inputs": {str(p.relative_to(L.ROOT)): L.sha(p) for p in sorted(L.USED)},
           "footage": getattr(mod, "FOOTAGE", {}).get(n),
           "code": {str(p.relative_to(L.ROOT)): L.sha(p) for p in code}, "state": "maker's build; not accepted"}
    (out / f"shot-{n:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(n, man["clip_sha256"], nf, man["bytes"])
    return 0


def main(argv):
    if argv[0] == "--check":
        return check([int(a) for a in argv[1:]] or sorted(OWNER))
    if argv[0] == "--stills":
        out = Path(argv[1]).resolve()
        out.mkdir(parents=True, exist_ok=True)
        for spec in argv[2:]:
            n, fs = spec.split(":")
            for i in map(int, fs.split(",")):
                Image.fromarray(frame(int(n), i)).save(out / f"shot-{int(n):02d}-f{i:04d}.png", compress_level=6)
                print(n, i, flush=True)
        return 0
    return render(int(argv[0]), Path(argv[2]).resolve())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
