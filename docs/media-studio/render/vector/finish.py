#!/usr/bin/env python3
"""One deterministic compositor for every vector shot (look spec v1 section 6). numpy, Pillow and ffmpeg only.

  finish.py N                 $VECTOR_OUT/shot-NN-alpha.mov (+ shot-NN-tracks.json) -> $VECTOR_OUT/shot-NN-finished.mp4
  finish.py N --check         validate the spec's finish block, the inputs, their sha256 and the layer's frame count
  finish.py N --stills 0 100  write finished PNG frames (frame indices) instead of the video

Per frame, in this order (parameters: finish-params.json, one set for all shots):
  1 ground plate (grounds.py), moving: its own drift plus the camera at the ground's parallax rate;
  2 soft shadow of the object layer (diagram + insets) on the ground;
  3 the object layer: raster insets (insets.py) under the transparent diagram layer, both through the camera;
  4 bloom from the bright strokes (two blurs added);
  5 corner vignette, then grain that changes every frame from a fixed seed (same input, same decoded frames).
Output: 1920 x 1080, 24 fps, H.264 yuv420p, exactly the spec's frame count.

The spec's "finish" block names the ground, the camera keys (scale and the point looked at, in Manim units, keyed to a
cue index or a time) and the insets. The camera always moves: a small linear push (camera_base_push) is added under the
keys, and keys are joined by smooth eases.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import grounds as G          # noqa: E402

OUT = Path(os.environ.get("VECTOR_OUT", "/tmp/claude-0/s/225564268549/scratchpad/render/vector_out"))
W, H = G.W, G.H
PX = 135.0                   # px per Manim unit at 1080p


class FinishError(RuntimeError):
    pass



# 18 December 2026: every clip is encoded RGB -> YUV with the BT.709 matrix, limited range, and tagged as such (earlier clips
# were converted with the converter's default BT.601 limited range and carry no colour tags).
ENC_TAGS = ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-color_range", "tv"]

def u2px(x, y):
    return W / 2 + x * PX, H / 2 - y * PX


def smoothstep(a):
    a = min(max(a, 0.0), 1.0)
    return a * a * (3 - 2 * a)


def camera_keys(spec: dict) -> list:
    fin = spec.get("finish", {})
    dur = float(spec["duration"])
    keys = []
    for k in fin.get("camera", []):
        if "cue" in k:
            t = float(spec["cues"][int(k["cue"])]["t"])
        elif k.get("t") == "end":
            t = dur
        else:
            t = float(k.get("t", 0.0))
        t += float(k.get("delay", 0.0))
        cx, cy = u2px(*k.get("look", [0.0, 0.0]))
        keys.append((t, float(k.get("scale", 1.0)), cx, cy))
    if not keys:
        keys = [(0.0, 1.0, W / 2, H / 2)]
    keys.sort(key=lambda k: k[0])
    return keys


def camera_at(keys: list, t: float, dur: float, base_push: float):
    if t <= keys[0][0]:
        s, cx, cy = keys[0][1:]
    elif t >= keys[-1][0]:
        s, cx, cy = keys[-1][1:]
    else:
        for (t0, s0, x0, y0), (t1, s1, x1, y1) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                a = smoothstep((t - t0) / max(t1 - t0, 1e-6))
                s, cx, cy = s0 + (s1 - s0) * a, x0 + (x1 - x0) * a, y0 + (y1 - y0) * a
                break
    s *= 1.0 + base_push * (t / max(dur, 1e-6))
    return s, cx, cy


def warp(img: np.ndarray, cam) -> np.ndarray:
    """Camera view of a float32 H x W x C image (premultiplied when it has alpha): output q <- input (q - C) / s + c."""
    s, cx, cy = cam
    a = 1.0 / s
    c = cx - (W / 2) * a
    f = cy - (H / 2) * a
    if abs(s - 1) < 1e-9 and abs(c) < 1e-9 and abs(f) < 1e-9:
        return img
    out = np.empty_like(img)
    for ch in range(img.shape[2]):
        out[..., ch] = np.asarray(Image.fromarray(img[..., ch], "F").transform((W, H), Image.AFFINE, (a, 0, c, 0, a, f),
                                                                               Image.BICUBIC), dtype=np.float32)
    return np.clip(out, 0, None)


def blur(a: np.ndarray, px: float) -> np.ndarray:
    """Gaussian blur of a float 0..1 image (H x W or H x W x 3) through 16-bit-safe 8-bit channels."""
    if a.ndim == 2:
        im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "L")
        return np.asarray(im.filter(ImageFilter.GaussianBlur(px)), dtype=np.float32) / 255.0
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
    return np.asarray(im.filter(ImageFilter.GaussianBlur(px)), dtype=np.float32) / 255.0


def vignette_mask(strength: float) -> np.ndarray:
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2) / math.sqrt(2)   # 1 at the corners
    return (1.0 - strength * np.clip((r - 0.45) / 0.55, 0, 1) ** 2)[..., None]


def grain(params: dict, i: int) -> np.ndarray:
    g = params["grain"]
    rng = np.random.default_rng([int(g["seed"]), int(i)])
    return (rng.standard_normal((H, W), dtype=np.float32) * float(g["luma_sigma"]))[..., None]


def finish_frame(params: dict, ground: np.ndarray, obj: np.ndarray) -> np.ndarray:
    """ground: H x W x 3 float; obj: H x W x 4 premultiplied float (already through the camera). Returns float RGB
    before vignette and grain."""
    sh = params["shadow"]
    A = obj[..., 3]
    s = blur(A, sh["blur_px"])
    dx, dy = sh["offset_px"]
    s = np.roll(np.roll(s, int(dy), axis=0), int(dx), axis=1)
    out = ground * (1 - float(sh["opacity"]) * s)[..., None]
    out = out * (1 - A[..., None]) + obj[..., :3]
    b = params["bloom"]
    lum = obj[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    thr = float(b["threshold"])
    bright = obj[..., :3] * np.clip((lum - thr * A) / (1 - thr), 0, 1)[..., None]
    for px, gain in zip(b["blurs_px"], b["gains"]):
        out = out + float(gain) * blur(bright, px)
    return out


def post(params: dict, rgb: np.ndarray, i: int, vig: np.ndarray) -> np.ndarray:
    out = rgb * vig + grain(params, i)
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


# ------------------------------------------------------------------ inputs

def load_spec(n: int) -> dict:
    import spec as S
    return S.load_valid(n)


def layer_frames(path: Path) -> int:
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_frames,width,height", "-of", "json", str(path)], capture_output=True, text=True,
                       check=True)
    s = json.loads(r.stdout)["streams"][0]
    return int(s["nb_read_frames"]), int(s["width"]), int(s["height"])


def read_layer(path: Path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                         stdout=subprocess.PIPE)
    size = W * H * 4
    while True:
        b = p.stdout.read(size)
        if len(b) < size:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 4)
    p.wait()


def check(spec: dict, params: dict, layer: Path, tracks: Path) -> list[str]:
    errs = []
    fin = spec.get("finish")
    if not fin:
        return ["spec has no finish block"]
    if fin.get("ground") not in G.NAMES:
        errs.append(f"unknown ground {fin.get('ground')!r}")
    else:
        gp = params["grounds"][fin["ground"]]
        if "limb_still" in gp:
            if not Path(gp["limb_still"]).exists():
                errs.append(f"limb still missing: {gp['limb_still']}")
            elif G.sha256(gp["limb_still"]) != gp["limb_sha256"]:
                errs.append("limb still sha256 differs from finish-params.json")
    for k in fin.get("camera", []):
        if not 0.97 <= float(k.get("scale", 1)) <= 1.08:
            errs.append(f"camera scale {k.get('scale')} outside 0.97 to 1.08")
        if "cue" in k and not 0 <= int(k["cue"]) < len(spec["cues"]):
            errs.append(f"camera key names cue {k['cue']} that does not exist")
    for ins in fin.get("insets", []):
        ip = params["insets"].get(ins.get("kind"))
        if ip is None:
            errs.append(f"unknown inset {ins.get('kind')!r}")
            continue
        for key in ("map", "clouds"):
            if not Path(ip[key]).exists():
                errs.append(f"inset input missing: {ip[key]}")
            elif G.sha256(ip[key]) != ip[key + "_sha256"]:
                errs.append(f"inset input {key} sha256 differs from finish-params.json")
        if ins.get("track"):
            if not tracks.exists():
                errs.append(f"tracks file missing: {tracks}")
            else:
                tr = json.loads(tracks.read_text())
                if len(tr.get(ins["track"], [])) != int(spec["frames"]):
                    errs.append(f"track {ins['track']} has {len(tr.get(ins['track'], []))} values, shot has {spec['frames']} frames")
    if not layer.exists():
        errs.append(f"diagram layer missing: {layer}")
    else:
        nf, w, h = layer_frames(layer)
        if (w, h) != (W, H):
            errs.append(f"layer is {w}x{h}, not {W}x{H}")
        if nf != int(spec["frames"]):
            errs.append(f"layer has {nf} frames, shot has {spec['frames']}")
    return errs


def object_layer(spec, params, i, diagram_u8, tracks):
    """Insets under the diagram, premultiplied float RGBA, before the camera."""
    d = diagram_u8.astype(np.float32) / 255.0
    obj = np.concatenate([d[..., :3] * d[..., 3:4], d[..., 3:4]], axis=2)
    for ins in spec.get("finish", {}).get("insets", []):
        if ins["kind"] == "earth_pole":
            import insets as I
            rot = float(tracks[ins["track"]][i]) if ins.get("track") else 0.0
            R = float(ins["radius"]) * PX
            img = I.earth_pole(R, rot, math.radians(float(ins["sun_deg"])), params["insets"]["earth_pole"])
            pm = img.copy(); pm[..., :3] *= pm[..., 3:4]
            cx, cy = u2px(*ins["centre"])
            n = img.shape[0]
            x0, y0 = int(round(cx - n / 2)), int(round(cy - n / 2))
            base = np.zeros_like(obj)
            base[y0:y0 + n, x0:x0 + n] = pm
            obj = obj + base * (1 - obj[..., 3:4])          # diagram over inset
    return obj


def run(n: int, layer_dir: Path, out_dir: Path, stills=None, params_path=None) -> Path | list:
    params = G.load_params(params_path or G.PARAMS)
    spec = load_spec(n)
    if spec.get("finish", {}).get("picture"):           # look proof v2: the whole shot is drawn by pictures.py
        import pictures as P
        return P.run(n, out_dir, stills=stills)
    layer = layer_dir / f"shot-{n:02d}-alpha.mov"
    tracks_p = layer_dir / f"shot-{n:02d}-tracks.json"
    errs = check(spec, params, layer, tracks_p)
    if errs:
        raise FinishError("; ".join(errs))
    tracks = json.loads(tracks_p.read_text()) if tracks_p.exists() else {}
    return compose(spec, params, read_layer(layer), int(spec["frames"]), tracks, out_dir / f"shot-{n:02d}-finished.mp4",
                   stills=stills)


def compose(spec, params, frames_iter, nframes, tracks, out_path: Path, stills=None):
    fin = spec["finish"]
    keys = camera_keys(spec)
    dur = float(spec["duration"])
    vig = vignette_mask(float(params["vignette"]["strength"]))
    par = float(params["ground_parallax"])
    fps = int(params["fps"])
    enc = params["encode"]
    ff = None
    written = []
    if stills is None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(fps), "-i", "-", "-frames:v", str(nframes), "-c:v", enc["codec"], "-preset",
                               enc["preset"], "-crf", str(enc["crf"]), *ENC_TAGS, "-pix_fmt", enc["pix_fmt"], "-r", str(fps),
                               "-movflags", "+faststart", str(out_path)], stdin=subprocess.PIPE)
    want = set(stills or [])
    count = 0
    for i, d in enumerate(frames_iter):
        if i >= nframes:
            break
        count += 1
        if stills is not None and i not in want:
            continue
        t = i / fps
        s, cx, cy = camera_at(keys, t, dur, float(params["camera_base_push"]))
        gcam = (1 + (s - 1) * par, W / 2 + (cx - W / 2) * par, H / 2 + (cy - H / 2) * par)
        ground = G.view(fin["ground"], params, i, nframes, gcam)
        full = object_layer(spec, params, i, d, tracks)
        hud = np.zeros_like(full)
        for x0, y0, x1, y1 in tracks.get("_hud", []):       # the corner tag stays put while the camera moves
            hud[y0:y1, x0:x1] = full[y0:y1, x0:x1]
            full[y0:y1, x0:x1] = 0
        obj = warp(full, (s, cx, cy))
        obj = hud + obj * (1 - hud[..., 3:4])
        frame = post(params, finish_frame(params, ground, obj), i, vig)
        if ff is not None:
            ff.stdin.write(frame.tobytes())
        else:
            p = out_path.parent / f"{out_path.stem}-f{i:04d}.png"
            Image.fromarray(frame).save(p)
            written.append(p)
        if stills is not None and len(written) == len(want):
            break
    if ff is not None:
        ff.stdin.close()
        if ff.wait() != 0:
            raise FinishError("ffmpeg failed")
        if count != nframes:
            raise FinishError(f"layer gave {count} frames, shot needs {nframes}")
        return out_path
    return written


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--layers", type=Path, default=OUT, help="folder with shot-NN-alpha.mov and shot-NN-tracks.json")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stills", type=int, nargs="+", metavar="FRAME")
    a = ap.parse_args(argv)
    if a.check:
        spec = load_spec(a.shot)
        if spec.get("finish", {}).get("picture"):
            import pictures as P
            return P.main([str(a.shot), "--check"])
        errs = check(spec, G.load_params(), a.layers / f"shot-{a.shot:02d}-alpha.mov", a.layers / f"shot-{a.shot:02d}-tracks.json")
        for e in errs:
            print("finish check:", e)
        print(f"shot {a.shot:02d}: finish check {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    r = run(a.shot, a.layers, a.out, stills=a.stills)
    print(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
