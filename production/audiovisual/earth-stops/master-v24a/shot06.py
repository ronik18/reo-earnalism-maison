#!/usr/bin/env python3
"""Version 9, lane A (master folder v24): shot 06, frames 0 to 9 only.  Shot 06 opens with shot 05's label leaving; shot
05 now ends on the larger label (shot05.py), so shot 06 has to open with the same one, at the same place, with the fade it
already had.  The chain that built the clip in use (master-v22a/close_p2.py) runs unchanged, read only; in its first ten
frames the old pill and words are swapped for shot05.py's.  Only a box around the label is taken from that render; every
other pixel of those frames, and frames 10 to 257, are the decoded frames of the clip in use.  Maker's code.

    shot06.py --stills DIR      frames 0..9: new render, render with the old label (to check the inputs), and the clip in use
    shot06.py                   the clip, into media/composite-master-v24a/shot-06-finished.mp4
    (python -B, EAV_SCRATCH set; mv2_synth fit cache in $EAV_SCRATCH/p2a)
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(E / "master-v22a"))
sys.path.insert(0, str(HERE))
import close_p2                    # noqa: E402  (read only)
import comp                        # noqa: E402  (read only)
import shot05                      # noqa: E402

C, L, G2 = close_p2.C, close_p2.L, close_p2.G2
SRC = E / "media/diagram-master-v22a/shot-06-finished.mp4"
SRC_SHA = "a17f326ba2e40429b9f3552ef340d718d8f7b457adca30b82d54ac24cc60a120"
OUT = E / "media/composite-master-v24a"
FRAMES, HEAD, W, H = 258, 10, 1920, 1080
BOX = (680, 650, 1240, 796)        # x0, y0, x1, y1: holds the old and the new pill; even x for 4:2:2
OLD_PILL = [1540, 1364, 2302, 1500]
CRF = "8"                          # the clip in use is crf 10; lower here so the second encode adds little


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def new_label():
    load = shot05.label_module(comp.load_by_path)
    R = load("rev_v18_labels_ro", E / "master-v18/composite/rev_v18_labels.py")
    t = R.SHOTS[5][0]                                   # shot 05's own entry: same words, place, size and weight
    return R.layer_text(t["lines"], t["fs"], t["colour"], t["weight"], plate=t["plate"])


class Rec:
    def __init__(self):
        self.rects = []

    def __getattr__(self, name):
        def call(*a, **k):
            if name == "rounded_rectangle":
                self.rects.append(list(a[0]))
        return call


def relabelled(f, label):
    """close_p2's frame f with the old `only the ground` pill and words replaced by shot 05's, at the same fade."""
    put, text = L.put, L.text
    swapped = []

    def put_(canvas, draw, alpha=1.0, *a, **k):
        code = getattr(draw, "__code__", None)
        if draw.__name__ == "<lambda>" and code and "rounded_rectangle" in code.co_names:
            rec = Rec()
            draw(rec)
            if rec.rects == [OLD_PILL]:
                layer = label.copy()
                layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha + 0.5)))
                canvas.paste(layer, (0, 0), layer)
                swapped.append(alpha)
                return None
        return put(canvas, draw, alpha, *a, **k)

    def text_(canvas, xy, s, *a, **k):
        if s == "only the ground":
            return None
        return text(canvas, xy, s, *a, **k)

    L.put, L.text = put_, text_
    try:
        im = C.SHOTS[6](f)
    finally:
        L.put, L.text = put, text
    if len(swapped) != 1:
        raise SystemExit(f"frame {f}: old label replaced {len(swapped)} times")
    return im.convert("RGB"), swapped[0]


def reader(path, fmt, frames=None):
    vf = [] if fmt == "yuv422p10le" else ["-vf", "scale=in_color_matrix=bt709:in_range=tv,format=rgb24"]
    n = [] if frames is None else ["-frames:v", str(frames)]
    return subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), *vf, *n, "-f", "rawvideo", "-pix_fmt", fmt, "-"],
                            stdout=subprocess.PIPE)


def to_yuv(img):
    """RGB image to 10-bit 4:2:2, with the filter the clip in use was encoded with (lib.encode)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-", "-vf",
                        "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv422p10le",
                        "-f", "rawvideo", "-pix_fmt", "yuv422p10le", "-"], input=img.tobytes(), capture_output=True,
                       check=True)
    return np.frombuffer(r.stdout, "<u2").copy()


def planes(a):
    n = W * H
    return a[:n].reshape(H, W), a[n:n + n // 2].reshape(H, W // 2), a[n + n // 2:].reshape(H, W // 2)


def patch(old, new):
    """old with the box of new in all three planes."""
    out = old.copy()
    x0, y0, x1, y1 = BOX
    for i, (o, s) in enumerate(zip(planes(out), planes(new))):
        a, b = (x0, x1) if i == 0 else (x0 // 2, x1 // 2)
        o[y0:y1, a:b] = s[y0:y1, a:b]
    return out


def main(argv):
    if sha(SRC) != SRC_SHA:
        raise SystemExit("the clip in use has changed")
    G2.CACHE = G2.SCRATCH / "p2a"
    label = new_label()
    if argv[:1] == ["--stills"]:
        from PIL import Image
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        dec = reader(SRC, "rgb24", HEAD)
        for f in range(HEAD):
            clip = np.frombuffer(dec.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3)
            old = np.asarray(C.SHOTS[6](f).convert("RGB"))
            new, a5 = relabelled(f, label)
            d = np.abs(old.astype(int) - clip.astype(int))
            x0, y0, x1, y1 = BOX
            print(f, "alpha", round(a5, 3), "old-code render against clip: mean", round(float(d.mean()), 3),
                  "in box", round(float(d[y0:y1, x0:x1].mean()), 3), "p99.9", float(np.percentile(d, 99.9)))
            new.save(out / f"new-{f}.png")
            Image.fromarray(old).save(out / f"old-{f}.png")
            Image.fromarray(clip).save(out / f"clip-{f}.png")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    clip = OUT / "shot-06-finished.mp4"
    heads = [relabelled(f, label)[0] for f in range(HEAD)]
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv422p10le", "-s", f"{W}x{H}", "-r",
                           "24", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc",
                           "bt709", "-i", "-", "-frames:v", str(FRAMES), "-c:v", "libx264", "-preset", "medium", "-crf", CRF,
                           "-pix_fmt", "yuv422p10le", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
                           "-color_trc", "bt709", "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
                           "-threads", "2", "-r", "24", "-movflags", "+faststart", str(clip)], stdin=subprocess.PIPE)
    dec = reader(SRC, "yuv422p10le")
    size, n = W * H * 4, 0
    while True:
        b = dec.stdout.read(size)
        if len(b) < size:
            break
        a = np.frombuffer(b, "<u2")
        if n < HEAD:
            a = patch(a, to_yuv(heads[n]))
        ff.stdin.write(a.tobytes())
        n += 1
    ff.stdin.close()
    if ff.wait() != 0 or dec.wait() != 0 or n != FRAMES:
        raise SystemExit(f"encode failed: {n} of {FRAMES} frames")
    drivers = [__file__, HERE / "shot05.py"] + [E / "master-v22a" / x for x in
                                                ("close_p2.py", "shots_close.py", "lib.py", "glyphs.py", "mv2_synth.py")]
    man = {"shot": 6, "clip": clip.name, "clip_sha256": sha(clip), "bytes": clip.stat().st_size, "frames": n, "fps": 24,
           "size": [W, H], "encode": {"codec": "libx264", "crf": int(CRF), "preset": "medium", "pix_fmt": "yuv422p10le"},
           "drivers": {Path(p).name: sha(p) for p in drivers},
           "base_clip": {"folder": "diagram-master-v22a", "file": SRC.name, "sha256": SRC_SHA},
           "changed": {"frames": [0, HEAD - 1], "box_xyxy": list(BOX)},
           "inputs": {p.name: sha(p) for p in (G2.DAY, G2.CLOUD)},
           "note": "the day map the first build used is no longer on disk; the mended copy (plates-4k-v10) serves only the "
                   "background inside the box",
           "state": "maker's build; not accepted"}
    (OUT / "shot-06.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(clip, man["clip_sha256"], n, man["bytes"])


if __name__ == "__main__":
    main(sys.argv[1:])
