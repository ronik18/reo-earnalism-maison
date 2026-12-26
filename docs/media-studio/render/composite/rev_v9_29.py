#!/usr/bin/env python3
"""V9 direction, section 5 (E19): shot 29's one-frame change from PL-9 to PL-10 becomes a 12-frame linear cross-dissolve of the two
plates, shot frames 53 to 64, overlays untouched, each plate keeping its own push.  Maker's state.

  rev_v9_29.py --check | --out DIR | --stills DIR I...          (run with python -B)

The spec shots/shot-29.json and the engine composite.py are not edited.  In this process only, the plates are read from the stored
1080 renders (media/plates-1080-round8g, matched by the spec's sha256) and a plate's move is carried linearly past its key at the cut."""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import composite as C     # noqa: E402

FIRST, LAST = 53, 64
PLATES = C.ROOT / "production/audiovisual/earth-stops/media/plates-1080-round8g"
spec = C.load(29)
for p in spec["plates"]:
    p["source"] = str(PLATES / Path(p["source"]).name)

_move_at, _active = C.move_at, C.active_plate


def move_at(p, s, t):
    """The plate's linear move, extrapolated beyond its first and last key (only dissolve frames reach there)."""
    keys = sorted((C.key_time(s, k["t"]), float(k["zoom"]), *map(float, k["centre"])) for k in p["move"]["keys"])
    a, b = keys[0], keys[-1]
    if a[0] <= t <= b[0]:
        return _move_at(p, s, t)
    u = (t - a[0]) / (b[0] - a[0])
    return a[1] * (b[1] / a[1]) ** u, a[2] + (b[2] - a[2]) * u, a[3] + (b[3] - a[3]) * u


C.move_at = move_at


def layer(params, cams, i, k):
    C.active_plate = lambda s, t: k
    try:
        t = i / C.FPS
        p = spec["plates"][k]
        plate, view = C.plate_view(p, spec, t, i)
        return C.finish_frame(spec, params, plate, C.scene(spec, t, view, cams[k], p, i), i)[0]
    finally:
        C.active_plate = _active


def frame(params, cams, i):
    if not FIRST <= i <= LAST:
        return C.render_frame(spec, params, i, cams)
    w = (i - FIRST + 1) / (LAST - FIRST + 2)
    return C.to_u8((1.0 - w) * layer(params, cams, i, 0) + w * layer(params, cams, i, 1), i)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--stills", nargs="+")
    a = ap.parse_args()
    errs = C.check(spec)
    if errs or a.check:
        print(errs or "ok")
        return 1 if errs else 0
    params, cams, nf = C.G.load_params(), C.cameras(spec), int(spec["frames"])
    if a.stills:
        from PIL import Image
        out = Path(a.stills[0])
        out.mkdir(parents=True, exist_ok=True)
        for i in map(int, a.stills[1:]):
            Image.fromarray(frame(params, cams, i)).save(out / f"s29-f{i:03d}.png")
        return 0
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / "shot-29.mov"
    t0 = time.time()
    C.encode_frames((frame(params, cams, i) for i in range(nf)), nf, path, C.DEFAULT_ENCODER)
    tagged = C.tag_colr_range(path)
    m = C.manifest(spec, path, time.time() - t0, nf)
    m["revision"] = {"script": str(Path(__file__).resolve().relative_to(C.ROOT)), "script_sha256": C.sha256(__file__),
                     "cross_dissolve_frames": [FIRST, LAST], "colour_atom": tagged, "colour_probe": C.probe_colour(path)}
    (a.out / "shot-29.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    print(path, C.sha256(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
