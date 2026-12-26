#!/usr/bin/env python3
"""Version 8, lane A (master folder v23): composite shot 13.  A copy of the shot 13 part of master-v22a/comp.py (the chain
that built the clip in use runs unchanged, read only; its spec is written to master-v23a/specs).  Words, label place and
timing, inputs and frame count stay.  Maker's code.

13 (V22-04)  the jump from shot 12's small globe to this close one is softened inside the first 1.5 s: the picture starts
   smaller and left of centre, toward the outgoing globe, and lifts from 40 per cent while it pushes in and slides to the
   centre.  From frame 36 the picture is the plain plate, as in the clip in use.
   The start cannot be much smaller: the planet is cut by the top of the frame, and contract R-D4 counts a frame only when
   the planet still covers a third of it.  0.737 is the smallest start that keeps every frame counting with a margin.

    comp13.py --stills DIR F ...      (python -B, EAV_SCRATCH set)
    comp13.py                          the clip, into media/composite-master-v23a/
"""
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
ROOT = E.parents[2]
COMP = ROOT / "docs/media-studio/render/composite"
V15 = E / "master-v15/composite"
SPECS = HERE / "specs/comp"
OUT = E / "media/composite-master-v23a"
FRAMES = 142
sys.path[:0] = [str(COMP), str(COMP.parent / "vector"), str(V15)]

S0 = 0.737                  # scale of the plate at frame 0 (the clip in use: about 0.76)
X0 = 640.0                  # where the planet's centre stands at frame 0 (frame centre 960)
XC = 959.4                  # the planet's centre in the plate
LIFT0 = 0.40                # brightness of the picture at frame 0 (shot 20 lifts from 0.35)
PUSH_N, LIFT_N = 36, 10     # frames
PAD = 960                   # black round the plate while it is shrunk

CUE13 = {"nm1": 1.80, "nm2": 2.18}
LINE13 = (("nm1", "Not modelled:"), ("nm2", "friction and coastline effects"))
Y13 = 774


def load_by_path(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def drop_credits():
    """The voluntary credit lines the clip in use leaves out (labels_v15's table, read only)."""
    L15 = load_by_path("labels_v15_ro", V15 / "labels_v15.py")
    drop = set(L15.DROP.get(13, []))
    import pictures as P
    draw = P.Layer.draw

    def filtered(self, p):
        if p.get("k") == "text" and p.get("unit") and p.get("shown") in drop:
            return None
        return draw(self, p)
    P.Layer.draw = filtered
    import composite as C
    plate_path = C.plate_path

    def held(q):
        f = plate_path(q)
        if not f.exists() and q.get("sha256"):
            for g in sorted((E / "media").glob("plates*/" + f.name)):
                if L15.sha(g) == q["sha256"]:
                    return g
        return f
    C.plate_path = held
    import moving as V
    panels = V.panels

    def no_empty(spec, t):
        rows = panels(spec, t)
        lines = (spec.get("unit") or {}).get("lines") or []
        if lines and all(x in drop for x in lines):
            rows = [r for r in rows if r[0] != "unit"]
        return rows
    V.panels = no_empty
    import rev_v11 as R11
    R11.OUTSPECS = SPECS


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def push():
    """Scales and slides the picture layer (never the lettering) for the first frames; its top edge stays on the frame's."""
    import moving as V
    layer = V.plate_layer

    def pushed(spec, i):
        ph = layer(spec, i)
        if i >= PUSH_N:
            return ph
        u = smooth(i / PUSH_N)
        s = S0 + (1.0 - S0) * u
        cx = X0 + (960.0 - X0) * u                     # where the planet's centre stands
        dx = cx - XC * s - (960.0 - XC) * u            # at u = 1 the plate is back on the frame exactly
        big = Image.new("RGB", (1920 + 2 * PAD, 1080 + 2 * PAD), (0, 0, 0))
        big.paste(Image.fromarray(ph), (PAD, PAD))
        box = (PAD - dx / s, PAD, PAD + (1920 - dx) / s, PAD + 1080 / s)      # an antialiased, sub-pixel resample
        out = np.asarray(big.resize((1920, 1080), Image.LANCZOS, box=box), np.uint8)
        k = LIFT0 + (1.0 - LIFT0) * smooth(i / LIFT_N)
        return out if k >= 1 else np.rint(out.astype(np.float32) * k).astype(np.uint8)
    V.plate_layer = pushed


def patch13():
    F = load_by_path("rev_v17_fix_ro", V15 / "rev_v17_fix.py")
    F.SPECS = SPECS
    F.patch_shot13()
    import moving as V
    base = SPECS / "shot-13-base.json"
    spec = json.loads(base.read_text(encoding="utf-8"))
    V.L.register_roles()
    font = V.C.P.font("inset", 1)
    gap = font.getlength(" ")
    widths = [font.getlength(t) for _, t in LINE13]
    x = round(960 - (sum(widths) + gap) / 2)
    els = {e.get("id"): e for e in spec["elements"]}
    for (key, text), w in zip(LINE13, widths):
        els[key].update(lines=[text], xy=[round(x) + 218, Y13])   # rev_v14 takes 218 px off nm1, nm2
        x += w + gap
    spec["elements"] = [e for e in spec["elements"] if e.get("id") not in ("nm3", "nm4")]
    spec["unit"]["xy"] = [spec["unit"]["xy"][0], 300]      # the credit unit is not drawn (drop_credits)
    spec["cues"] = [dict(c, t=CUE13.get(c["action"], c["t"])) for c in spec["cues"] if c["action"] not in ("nm3", "nm4")]
    spec["notes"] = list(spec.get("notes") or []) + [
        "V22a (second pass, H2): 'Not modelled: friction and coastline effects', one centred line; contract v17's label-wording note.",
        "V23a (V22-04): the opening push starts smaller and left of centre with a short lift; words and places unchanged."]
    base.write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
    cue = V.cue
    V.cue = lambda sp, name: CUE13[name] if int(sp.get("shot", 0)) == 13 and name in CUE13 else cue(sp, name)
    return F


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def nframes(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_frames", "-show_entries", "stream=nb_read_frames",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return int(r.stdout.strip().strip(","))


def main(argv):
    SPECS.mkdir(parents=True, exist_ok=True)
    drop_credits()
    F = patch13()
    push()
    if argv:
        assert argv[0] == "--stills"
        out = Path(argv[1]).resolve()
        out.mkdir(parents=True, exist_ok=True)
        F.v14_driver(13).main(["13", "--still", str(out), "--frame", *argv[2:]])
        return
    free = shutil.disk_usage(OUT.parent).free / 2**30
    if free < 2.5:
        raise SystemExit(f"STOP: {free:.2f} GiB free, under 2.5")
    OUT.mkdir(parents=True, exist_ok=True)
    F.v14_driver(13).main(["13", "--out", str(OUT)])
    out = OUT / "shot-13.mov"
    got = nframes(out)
    if got != FRAMES:
        raise SystemExit(f"shot 13: {got} frames, not {FRAMES}")
    p = OUT / "shot-13.manifest.json"
    man = json.loads(p.read_text(encoding="utf-8"))
    man["v23a_wrapper"] = {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha(__file__),
                           "push": {"s0": S0, "x0": X0, "frames": PUSH_N, "lift0": LIFT0, "lift_frames": LIFT_N},
                           "state": "maker's build; not accepted"}
    p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"shot 13: {sha(out)} {out.stat().st_size} bytes {got} frames", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
