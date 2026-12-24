#!/usr/bin/env python3
"""Revision 3 changes of the diagram shots, drawn over the revision 2 clip instead of re-rendering its picture.

Only the new marks of rev_v18_labels_diagrams.py are drawn, with the same scene primitives, camera, shadow and glow, onto
each decoded frame of the current clip. Source and credit lines are drawn again in the brighter colour over the old ones.
For shot 32 the old words are first covered with the plain background a few rows below them. Maker's state.

    rev_v18_labels_overlay.py SHOT.. | SHOT --stills DIR FRAME..     (python -B)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rev_v18_labels as B              # noqa: E402  (current_source, sha)
import rev_v18_labels_diagrams as D     # noqa: E402

V, RO, P = D.V, D.RO, D.P
F = V.F
EARTH = HERE.parents[1]
ROOT = HERE.parents[4]
OUT = EARTH / "media/diagram-master-v18"
W, H = P.W, P.H
SHOTS = (22, 32, 33, 47, 48, 55, 60)
KEYS = {22: ("fixedstars",), 32: ("take",), 33: ("equator", "pole"), 47: ("away",), 55: ("spin",)}
NAMES = {47: ("away-arrow",), 60: ("minor-tick", "minus-sign", "group-frame")}
ERASE_DOWN = 100                         # shot 32: the rows the covering background is taken from


def mine(n, p):
    if p.get("alpha", 1.0) <= 0.003:
        return False
    if p["k"] == "text" and (p.get("role") == "credit" or p.get("key") in KEYS.get(n, ())):
        return True
    return p.get("name") in NAMES.get(n, ())


def through(cam, x, y):
    s, cx, cy = cam
    return (x - cx) * s + W / 2, (y - cy) * s + H / 2


def window(img, cam, box):
    """The window `box` of F.warp(img, cam), computed alone."""
    s, cx, cy = cam
    a = 1.0 / s
    x0, y0, x1, y1 = box
    c, f = cx - (W / 2) * a + a * x0, cy - (H / 2) * a + a * y0
    out = np.empty((y1 - y0, x1 - x0, img.shape[2]), dtype=np.float32)
    for ch in range(img.shape[2]):
        out[..., ch] = np.asarray(Image.fromarray(img[..., ch], "F").transform(
            (x1 - x0, y1 - y0), Image.AFFINE, (a, 0, c, 0, a, f), Image.BICUBIC), dtype=np.float32)
    return np.clip(out, 0, None)


def draw(frame, prims, cam, params, cache):
    key = repr(prims)
    if key not in cache:
        cache.clear()
        lay = P.Layer()
        for p in prims:
            lay.draw(p)
        obj, glow, hud = lay.arrays(params)
        amber = lay.amber_mask()
        ys, xs = np.nonzero((obj[..., 3] > 0.002) | (glow.max(axis=2) > 0.002) | (hud[..., 3] > 0.002))
        box = None
        if len(xs):
            m = 60
            box = (max(int(xs.min()) - m, 0), max(int(ys.min()) - m, 0), min(int(xs.max()) + m, W), min(int(ys.max()) + m, H))
        cache[key] = (obj, glow, hud, amber, box)
    obj, glow, hud, amber, box = cache[key]
    if box is None:
        return frame
    (ax, ay), (bx, by) = through(cam, box[0], box[1]), through(cam, box[2], box[3])
    w = (max(int(ax) - 8, 0), max(int(ay) - 8, 0), min(int(bx) + 9, W), min(int(by) + 9, H))
    base = frame[w[1]:w[3], w[0]:w[2]].astype(np.float32) / 255.0
    out = F.finish_frame(params, base, window(obj, cam, w)) + window(glow, cam, w)
    mask = amber[..., None] if amber.ndim == 2 else amber
    out = P.amber_rolloff(out, window(mask.astype(np.float32), cam, w)[..., :mask.shape[2]])
    h = hud[w[1]:w[3], w[0]:w[2]]
    out = out * (1 - h[..., 3:4]) + h[..., :3]
    frame[w[1]:w[3], w[0]:w[2]] = (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)
    return frame


def run(n, stills=None):
    params = V.params_v10()
    src, src_sha = B.current_source(n)
    D.V17.ST.install()
    with V.recipe(n) as spec:
        keep = dict(RO.SCENES)
        try:
            if n in D.V17.SHOTS:
                D.V17.change(n, spec)
            old_scene = RO.SCENES[n]
            nf = int(spec["frames"])
            old_box = None
            if n == 32:                  # the box of the old words, before the string is changed
                for p in old_scene(spec, (nf - 1) / P.FPS)[0]:
                    if p["k"] == "text" and p.get("key") == "take":
                        old_box = P.prim_box(p)
                assert old_box
            D.change(n, spec)
            scene = RO.SCENES[n]

            def apply(frame, i, cache={}):
                t = i / P.FPS
                prims = [p for p in scene(spec, t)[0] if mine(n, p)]
                cam = P.camera(spec, params, t)
                if old_box and any(p.get("key") == "take" for p in prims):
                    (ax, ay), (bx, by) = through(cam, old_box[0], old_box[1]), through(cam, old_box[2], old_box[3])
                    x0, y0, x1, y1 = int(ax) - 14, int(ay) - 12, int(bx) + 15, int(by) + 14
                    frame[y0:y1, x0:x1] = frame[y0 + ERASE_DOWN:y1 + ERASE_DOWN, x0:x1].copy()
                return draw(frame, prims, cam, params, cache)

            dec = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(src)]
            vf = "scale=in_color_matrix=bt709:in_range=tv,format=rgb24"
            size = W * H * 3
            if stills:
                out_dir, idx = stills
                out_dir.mkdir(parents=True, exist_ok=True)
                for i in idx:
                    raw = subprocess.run([*dec, "-vf", f"select=eq(n\\,{i}),{vf}", "-frames:v", "1", "-f", "rawvideo", "-"],
                                         capture_output=True, check=True).stdout
                    fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
                    Image.fromarray(apply(fr, i)).save(out_dir / f"shot-{n:02d}-f{i:04d}.png")
                return
            enc = params["encode"]
            OUT.mkdir(parents=True, exist_ok=True)
            path = OUT / f"shot-{n:02d}-finished.mp4"
            r = subprocess.Popen([*dec, "-vf", vf, "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
            w = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                  "-r", str(P.FPS), "-i", "-", "-frames:v", str(nf), "-c:v", enc["codec"], "-preset", enc["preset"],
                                  "-crf", str(enc["crf"]), *F.ENC_TAGS, "-pix_fmt", enc["pix_fmt"], "-r", str(P.FPS), "-movflags",
                                  "+faststart", str(path)], stdin=subprocess.PIPE)
            count = 0
            while True:
                raw = r.stdout.read(size)
                if len(raw) < size:
                    break
                fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
                w.stdin.write(apply(fr, count).tobytes())
                count += 1
            w.stdin.close()
            if w.wait() or r.wait() or count != nf:
                raise SystemExit(f"shot {n}: failed, {count} of {nf} frames")
        finally:
            RO.SCENES.update(keep)
    man = {"shot": n, "clip": path.name, "clip_sha256": B.sha(path), "bytes": path.stat().st_size, "frames": nf, "fps": P.FPS,
           "source": {"file": str(src.relative_to(EARTH)), "sha256": src_sha}, "findings": D.FINDINGS[n], "encode": enc,
           "drivers": [{"path": str(p.relative_to(ROOT)), "sha256": B.sha(p)} for p in
                       (Path(__file__).resolve(), HERE / "rev_v18_labels_diagrams.py")], "state": "maker's build; not accepted"}
    (OUT / f"shot-{n:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"shot {n:02d}: {man['clip_sha256']} {man['bytes']} bytes {nf} frames", flush=True)


def main():
    args = sys.argv[1:]
    stills = None
    if "--stills" in args:
        k = args.index("--stills")
        stills = (Path(args[k + 1]), [int(a) for a in args[k + 2:]])
        args = args[:k]
    for a in args:
        assert int(a) in SHOTS, a
        run(int(a), stills)


if __name__ == "__main__":
    main()
