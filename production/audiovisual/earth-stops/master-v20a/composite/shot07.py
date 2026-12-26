#!/usr/bin/env python3
"""Shot 07 from NASA-host maps only: the MV-2 frames (day map derived from NASA's Blue Marble, clouds NASA's cloud_combined_2048,
input pins in each tar's MANIFEST.json) under the same words, places and frame holds as the current shot 07 (holds and lines
from received-ws-e-shot07-20261222/shot-07.cues.json; places read off stills of the current clip). The picture and every mark
are drawn here from source; no pixel of the current clip is used.

    shot07.py                       build media/composite-master-v20a/shot-07.mov and its manifest
    shot07.py --stills DIR F ...    composed frames as PNG
    shot07.py --cover               footage rule on all 226 frames from the drawn boxes (every box, bordered or not)
(run with python -B)
"""
import hashlib
import io
import json
import math
import subprocess
import sys
import tarfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
ROOT = E.parents[2]
sys.path[:0] = [str(ROOT / "docs/media-studio/render/composite"), str(ROOT / "docs/media-studio/render/vector"),
                str(ROOT / "docs/media-studio/render")]
import moving as M                     # noqa: E402  (read only: the MV-2 tar index and the render's own camera for the two paths)

OUT = E / "media/composite-master-v20a"
CUES = E / "media/received-ws-e-shot07-20261222/shot-07.cues.json"
SPEC = json.loads((ROOT / "docs/media-studio/render/composite/shots-v7/shot-07-r2.json").read_text())
W, H, FPS, N = 1920, 1080, 24, 226
CLOUD_SHA = "cf8624a20779435f70d32372f0ab0c43f2c781e527c1f902c6b3c894d2e0455c"
FONTS = Path("/usr/share/fonts/opentype/inter")
INK, BLUE, FIG = (243, 239, 230), (91, 184, 240), (134, 222, 255)
BORDER = (110, 122, 140)

# name: (box, fill, alpha, border, [(text, x, centre y, width to fill, weight, colour)])
BOXES = {
    "tag": ((111, 68, 857, 149), (26, 31, 43), 0.86, True, [("Case 1: the ground stops", 137, 108, 687, "Medium", INK)]),
    "gnd": ((275, 250, 679, 327), (26, 31, 43), 0.86, True, [("ground: stopped", 291, 286, 370, "Regular", INK)]),
    "air": ((275, 370, 659, 495), (26, 31, 43), 0.86, True, [("air: drifting", 291, 406, 241, "Regular", INK),
                                                            ("east, illustrative", 291, 454, 350, "Regular", INK)]),
    "old": ((93, 182, 773, 258), (11, 17, 27), 0.92, False, [("The ground\u2019s former speed", 114, 219, 593, "Medium", INK)]),
    "fig": ((93, 264, 773, 445), (11, 17, 27), 0.92, False, [("Up to", 114, 297, 117, "Regular", INK),
                                                             ("1,674 km/h", 256, 315, 481, "Bold", FIG),
                                                             ("at the equator", 113, 397, 325, "Regular", INK)]),
    "foot": ((93, 737, 1703, 939), (7, 13, 24), 0.94, False,
             [("rendered from satellite data, not a live view or a photograph", 109, 773, 1575, "Regular", INK),
              ("cloud drift: time-lapse illustration, not a model", 109, 836, 1211, "Regular", INK)]),
    "rate": (None, None, 0.0, False, [("about 1,400\u00d7 real speed", 109, 899, 640, "Regular", INK)]),
}


def ramp(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def alphas(f):
    """Opacity of each part at frame f, from the recorded full holds (first, last): 8 frames in before, 8 out after (read off
    the current clip, as were the two sweeps: east from frame 60, the equator line over 17.5 frames from 209)."""
    holds = json.loads(CUES.read_text())["holds"]
    out = {"tag": 1.0, "foot": 1.0}
    for k, (first, last, _) in holds.items():
        out[k] = ramp((f - (first - 8.5)) / 8.0) * (ramp((last + 8.5 - f) / 8.0) if last < N - 1 else 1.0)
    out["rate"] = out.pop("lapse")
    return out


@lru_cache(maxsize=None)
def fitted(weight, text, width):
    path = str(FONTS / f"Inter-{weight}.otf")
    probe = ImageFont.truetype(path, 200).getbbox(text, anchor="ls")
    return ImageFont.truetype(path, int(round(200 * width / (probe[2] - probe[0]))))


@lru_cache(maxsize=None)
def tile(name):
    box, fill, a, border, lines = BOXES[name]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if box:
        d.rounded_rectangle(box, radius=12, fill=fill + (int(round(a * 255)),), outline=BORDER + (255,) if border else None, width=2)
    for text, x, cy, width, weight, colour in lines:
        font = fitted(weight, text, width)
        cap = font.getbbox("H", anchor="ls")
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((x, cy - cap[1] / 2), text, font=font, fill=colour + (255,), anchor="ls")
        im.alpha_composite(layer)
        d = ImageDraw.Draw(im)
    return im


def path(lon0, lon1, frame):
    pts = [M.screen(SPEC, frame, lon0 + (lon1 - lon0) * k / 96, 0.0) for k in range(97)]
    return [p for p, facing in pts if facing]


def cut(xy, share):
    seg = [0.0]
    for p, q in zip(xy, xy[1:]):
        seg.append(seg[-1] + math.dist(p, q))
    total, use = seg[-1] * share, [xy[0]]
    for k in range(1, len(xy)):
        if seg[k] <= total:
            use.append(xy[k])
        else:
            t = (total - seg[k - 1]) / max(seg[k] - seg[k - 1], 1e-9)
            use.append(tuple(xy[k - 1][j] + (xy[k][j] - xy[k - 1][j]) * t for j in (0, 1)))
            break
    return use


@lru_cache(maxsize=4)
def marks(east, equator):
    """The equator line, then the east arrow above it, drawn at twice the size and reduced."""
    im = Image.new("RGBA", (2 * W, 2 * H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    dbl = lambda xy: [(2 * x, 2 * y) for x, y in xy]

    def line(xy, colour, width):
        d.line(dbl(xy), fill=colour, width=int(2 * width), joint="curve")
        for x, y in (dbl(xy)[0], dbl(xy)[-1]):
            d.ellipse([x - width, y - width, x + width, y + width], fill=colour)

    key = (6, 10, 18, 215)
    if equator > 0:
        xy = cut(path(-72.0, 58.0, 0), equator)
        line(xy, key, 10)
        line(xy, INK + (255,), 5)
    if east > 0:
        xy = cut(path(-40.0, 18.0, 0), east)
        if len(xy) > 1 and math.dist(xy[0], xy[-1]) > 40:
            tip, i = xy[-1], len(xy) - 2
            while i > 0 and math.dist(xy[i], tip) < 30:
                i -= 1
            ux, uy = (tip[0] - xy[i][0]) / math.dist(tip, xy[i]), (tip[1] - xy[i][1]) / math.dist(tip, xy[i])
            base = (tip[0] - 34 * ux, tip[1] - 34 * uy)
            head = [tip, (base[0] - 20 * uy, base[1] + 20 * ux), (base[0] + 20 * uy, base[1] - 20 * ux)]
            shaft = [p for p in xy if math.dist(p, tip) > 28] + [base]
            line(shaft, key, 14)
            d.polygon(dbl(head), fill=BLUE + (255,), outline=key, width=4)
            line(shaft, BLUE + (255,), 9)
    return im.resize((W, H), Image.LANCZOS)


def overlay(f):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    east = round(ramp((f - 60) / 18.0), 3) if f >= 60 else 0.0
    equator = round(ramp((f - 209) / 17.5), 3) if f >= 209 else 0.0
    im.alpha_composite(marks(east, equator))
    a = alphas(f)
    for name in BOXES:
        if a.get(name, 0.0) > 0.003:
            t = tile(name)
            if a[name] < 1.0:
                t = t.copy()
                t.putalpha(t.getchannel("A").point(lambda v, k=a[name]: int(round(v * k))))
            im.alpha_composite(t)
    return im


def picture(f):
    """MV-2 file f+1, checked against its tar's manifest, reduced to the delivery frame."""
    tp, rec = M._mv2_index()[f + 1]
    data = M._mv2_tar(tp).extractfile(f"mv-2_{f + 1:04d}.png").read()
    want = rec.get("PNG_sha256") or rec.get("png_sha256")
    got = hashlib.sha256(data).hexdigest()
    if want and got != want:
        raise SystemExit(f"REFUSED: mv-2 frame {f + 1} is not the manifest's file")
    return Image.open(io.BytesIO(data)).convert("RGB").resize((W, H), Image.LANCZOS), got


def check_inputs():
    """Every tar's manifest names NASA's cloud_combined_2048 by sha256 (the render's cloud input)."""
    for tp in sorted(M.MV2_DIR.glob("mv-2-*frames-*.tar")):
        with tarfile.open(tp) as tf:
            text = tf.extractfile("MANIFEST.json").read().decode()
        if CLOUD_SHA[:12] not in text or "edf908c0" in text:
            raise SystemExit(f"REFUSED: {tp.name} does not name NASA's cloud_combined_2048 alone")


def compose(f):
    base, sha = picture(f)
    base = base.convert("RGBA")
    base.alpha_composite(overlay(f))
    return base.convert("RGB"), sha


def cover():
    """Planet fill (limb circle fitted once: the camera is locked) and the share of the visible disc under any drawn box."""
    img = np.asarray(picture(0)[0]).sum(2) > 24
    pts = []
    for y in range(0, 900, 6):
        xs = np.flatnonzero(img[y])
        if len(xs) > 50:
            pts += [(xs[0], y), (xs[-1], y)]
    p = np.array(pts, float)
    A = np.c_[2 * p[:, 0], 2 * p[:, 1], np.ones(len(p))]
    cx, cy, c = np.linalg.lstsq(A, (p ** 2).sum(1), rcond=None)[0]
    r = math.sqrt(c + cx * cx + cy * cy)
    yy, xx = np.mgrid[0:H, 0:W]
    disc = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    fill, worst = disc.sum() / (W * H), (0.0, 0)
    for f in range(N):
        a = alphas(f)
        m = np.zeros((H, W), bool)
        for name, (box, *_rest) in BOXES.items():
            if box and a.get(name, 0.0) > 0.003:
                m[box[1]:box[3], box[0]:box[2]] = True
        share = (m & disc).sum() / disc.sum()
        worst = max(worst, (float(share), f))
    res = {"frames": N, "centre": [round(float(cx), 1), round(float(cy), 1)], "radius": round(r, 1), "fill": round(float(fill), 4),
           "worst_cover": round(worst[0], 4), "worst_frame": worst[1], "pass": bool(fill >= 1 / 3 and worst[0] < 0.5)}
    print(json.dumps(res))
    return res


def main(argv):
    check_inputs()
    if argv[:1] == ["--cover"]:
        cover()
        return
    if argv[:1] == ["--stills"]:
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        for f in map(int, argv[2:]):
            compose(f)[0].save(out / f"s07-{f:04d}.png")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    clip = OUT / "shot-07.mov"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-frames:v", str(N), "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv444p10le",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "8", "-profile:v", "high444", "-pix_fmt", "yuv444p10le",
                           "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709", "-threads", "2", str(clip)],
                          stdin=subprocess.PIPE)
    inputs = []
    for f in range(N):
        img, sha = compose(f)
        inputs.append(sha)
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ffmpeg failed")
    man = {"shot": 7, "clip": clip.name, "clip_sha256": hashlib.sha256(clip.read_bytes()).hexdigest(), "bytes": clip.stat().st_size,
           "frames": N, "fps": FPS, "size": [W, H],
           "source": {"clip": "MV-2 frames of the second host, 1-226, resampled 2560x1440 to 1920x1080 (Lanczos)",
                      "cloud_map": {"row": "nasa-cloud-2048", "sha256": CLOUD_SHA},
                      "input_png_sha256": inputs,
                      "admission": "the MV-2 manifests record a conditional production admission, not an accepted clip"},
           "cues_sha256": hashlib.sha256(CUES.read_bytes()).hexdigest(), "driver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "footage_rule_from_boxes": cover(), "state": "maker's build; not accepted"}
    (OUT / "shot-07.manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(clip, man["clip_sha256"])


if __name__ == "__main__":
    main(sys.argv[1:])
