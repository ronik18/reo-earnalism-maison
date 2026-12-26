#!/usr/bin/env python3
"""Revision 3 label pass on composite clips (review of b8f9d20d: N09, N10, N11, N12, D09, D19).  Maker's builds.

Each clip is the accepted or current v17 clip with lettering changed in its own YUV planes: outside the listed boxes and
labels every decoded sample goes to the encoder unchanged.  No picture is re-rendered.

    rev_v18_labels.py SHOT [SHOT ...]                     build into media/composite-master-v18/
    rev_v18_labels.py SHOT --stills DIR FRAME [FRAME ...] composed frames as PNG, nothing built
(run with python -B)
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
V18 = HERE.parent
EARTH = V18.parent
ROOT = EARTH.parents[2]
MEDIA = EARTH / "media"
OUT = MEDIA / "composite-master-v18"
FONTS = Path("/usr/share/fonts/opentype/inter")
W, H = 1920, 1080
INK, NOTE = "#F3EFE6", "#D6DEE8"          # NOTE: the brighter colour of source and credit lines (N12)
NOTE_FS = 43                              # Inter: cap height 31 px at 1080p, 6.4 px at 390 px wide (N12)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def font(fs, weight="Regular"):
    return ImageFont.truetype(str(FONTS / f"Inter-{weight}.otf"), fs)


def current_source(shot):
    """The clip master v17 holds for this shot."""
    edl = json.loads((EARTH / "master-v17/edl/edl-v17-master.json").read_text())
    row = next(s for s in edl["shots"] if s["shot"] == shot)
    p = Path(row["source"]["path"])
    p = p if p.is_absolute() else MEDIA.parent / p
    if not p.is_file():
        p = MEDIA / Path(row["source"]["path"]).parent.name / Path(row["source"]["path"]).name
    if sha(p) != row["source"]["sha256"]:
        raise SystemExit(f"REFUSED: shot {shot}: {p.name} is not the file master v17 names")
    return p, row["source"]["sha256"]


def probe(p):
    s = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                        "stream=pix_fmt,nb_read_packets", "-of", "json", str(p)], capture_output=True, text=True, check=True)
    st = json.loads(s.stdout)["streams"][0]
    return st["pix_fmt"], int(st["nb_read_packets"])


class Clip:
    def __init__(self, p):
        self.path = Path(p)
        self.pix, self.n = probe(p)
        assert self.pix in ("yuv420p10le", "yuv422p10le", "yuv444p10le"), self.pix
        self.cw = W if self.pix == "yuv444p10le" else W // 2
        self.ch = H // 2 if self.pix == "yuv420p10le" else H
        self.size = (W * H + 2 * self.cw * self.ch) * 2

    def frames(self, select=None):
        vf = [] if select is None else ["-vf", "select=" + "+".join(f"eq(n\\,{i})" for i in select), "-fps_mode", "passthrough"]
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-i", str(self.path), *vf, "-f", "rawvideo", "-pix_fmt", self.pix, "-"],
                             stdout=subprocess.PIPE)
        try:
            while len(buf := p.stdout.read(self.size)) == self.size:
                a = np.frombuffer(buf, np.uint16).copy()
                y = a[:W * H].reshape(H, W)
                u = a[W * H:W * H + self.cw * self.ch].reshape(self.ch, self.cw)
                v = a[W * H + self.cw * self.ch:].reshape(self.ch, self.cw)
                yield [y, u, v]
        finally:
            p.kill()
            p.wait()


def yuv(rgb):
    """10-bit limited-range BT.709 from an RGB float array in 0..1 (..., 3)."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return 64 + 876 * y, 512 + 896 * (b - y) / 1.8556, 512 + 896 * (r - y) / 1.5748


def steps(planes):
    """(horizontal, vertical) chroma subsampling of these planes."""
    return W // planes[1].shape[1], H // planes[1].shape[0]


def paint(planes, layer, alpha=1.0):
    """Composite an RGBA PIL layer of the frame's size over the planes."""
    box = layer.getbbox()
    if box is None or alpha <= 0.002:
        return
    x0, y0, x1, y1 = box
    x0, x1 = x0 & ~1, min(W, (x1 + 1) & ~1)
    y0, y1 = y0 & ~1, min(H, (y1 + 1) & ~1)
    a = np.asarray(layer.crop((x0, y0, x1, y1)), np.float32) / 255.0
    al = a[..., 3] * float(alpha)
    cy, cu, cv = yuv(a[..., :3])
    reg = planes[0][y0:y1, x0:x1]
    reg[:] = np.clip(np.rint(reg * (1 - al) + cy * al), 0, 1023)
    sx, sy = steps(planes)
    for plane, col in ((planes[1], cu), (planes[2], cv)):
        pre, am = col * al, al
        if sx == 2:
            pre = (pre[:, 0::2] + pre[:, 1::2]) / 2
            am = (am[:, 0::2] + am[:, 1::2]) / 2
        if sy == 2:
            pre = (pre[0::2] + pre[1::2]) / 2
            am = (am[0::2] + am[1::2]) / 2
        reg = plane[y0 // sy:y1 // sy, x0 // sx:x1 // sx]
        reg[:] = np.clip(np.rint(reg * (1 - am) + pre), 0, 1023)


def erase(planes, box):
    x0, y0, x1, y1 = box
    planes[0][y0:y1, x0:x1] = 64
    sx, sy = steps(planes)
    for p in planes[1:]:
        p[y0 // sy:y1 // sy, x0 // sx:x1 // sx] = 512


def peak(planes, box):
    x0, y0, x1, y1 = box
    return int(planes[0][y0:y1, x0:x1].max())


def layer_text(lines, fs, colour, weight="Regular", halo=0, plate=False):
    """RGBA layer; lines = [(text, x, baseline, 'left'|'centre'|'right')]."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font(fs, weight)
    anchors = {"left": "ls", "centre": "ms", "right": "rs"}
    if plate:
        bb = [d.textbbox((x, y), s, font=f, anchor=anchors[al]) for s, x, y, al in lines]
        d.rounded_rectangle((min(b[0] for b in bb) - 18, min(b[1] for b in bb) - 12, max(b[2] for b in bb) + 18,
                             max(b[3] for b in bb) + 12), radius=12, fill=(11, 15, 23, 205))
    for s, x, y, al in lines:
        if halo:
            d.text((x, y), s, font=f, fill=colour, anchor=anchors[al], stroke_width=halo, stroke_fill=(4, 7, 13, 200))
        d.text((x, y), s, font=f, fill=colour, anchor=anchors[al])
    return im


# ------------------------------------------------------------------ the operations
# ref: the luma peak of `box` in a frame, over its peak in the whole clip, is the fade of that lettering.

def retype(box, lines, fs=NOTE_FS, colour=NOTE):
    return {"op": "retype", "box": box, "lines": lines, "fs": fs, "colour": colour}


def follow(box, lines, fs, colour=INK, weight="Medium", delay=0, ramp=1, start=0):
    """A new label that comes and goes with what is in `box` (from frame `start` on)."""
    return {"op": "follow", "box": box, "lines": lines, "fs": fs, "colour": colour, "weight": weight, "delay": delay,
            "ramp": ramp, "start": start}


def timed(lines, first, ramp, fs, colour=INK, weight="Medium", halo=0, plate=False):
    return {"op": "timed", "lines": lines, "first": first, "ramp": ramp, "fs": fs, "colour": colour, "weight": weight,
            "halo": halo, "plate": plate}


def lend(box, from_frame, until_frame, ref):
    """`box` of the clip's own frame `from_frame`, shown earlier with the fade of what is in `ref`."""
    return {"op": "lend", "box": box, "from": from_frame, "until": until_frame, "ref": ref}


SPIN = [("spin", 1472, 266, "right")]
DIAL = (1480, 180, 1640, 326)
SOURCE4 = ("rendered from", "satellite data,", "not a live view", "or a photograph")

SHOTS = {
    1: [retype((1470, 310, 1840, 530), [(s, 1823, 352 + 52 * k, "right") for k, s in enumerate(SOURCE4)])],
    5: [timed([("only the ground", 960, 728, "centre")], 68, 8, 46, halo=2, plate=True)],
    15: [follow(DIAL, SPIN, 44)],
    18: [retype((1370, 866, 1750, 938), [("night side lightened", 1557, 912, "centre")]),
         follow(DIAL, SPIN, 44)],
    19: [retype((1290, 368, 1830, 536), [("faster than rock can flow", 1559, 412, "centre"),
                                         ("(schematic, not to scale,", 1559, 464, "centre"),
                                         ("not a prediction)", 1559, 516, "centre")]),
         follow(DIAL, SPIN, 44)],
    29: [retype((84, 208, 860, 372), [("composite built from satellite data,", 96, 248, "left"),
                                      ("not a live view", 96, 298, "left"),
                                      ("today's lights, for place only", 96, 358, "left")], fs=42)],
    31: [retype((84, 832, 624, 944), [(s, 99, 766 + 52 * k, "left") for k, s in enumerate(SOURCE4)])],
    50: [follow((96, 196, 420, 268), [("sweeping past", 100, 322, "left")], 50, weight="SemiBold", delay=14, ramp=10,
                start=318)],
    61: [retype((96, 682, 480, 892), [(s, 111, 724 + 52 * k, "left") for k, s in enumerate(SOURCE4)]),
         lend((1436, 750, 1840, 888), 135, 135, (1500, 642, 1780, 710))],
}


def build_ops(clip, ops):
    """Reads what the fades need from the source; returns paint(planes, i)."""
    boxes = sorted({o[k] for o in ops for k in ("box", "ref") if k in o and o["op"] in ("retype", "follow", "lend")})
    peaks = {b: [] for b in boxes}
    lent = {}
    want = {o["from"] for o in ops if o["op"] == "lend"}
    for i, pl in enumerate(clip.frames()):
        for b in boxes:
            peaks[b].append(peak(pl, b))
        if i in want:
            for o in ops:
                if o["op"] == "lend" and o["from"] == i:
                    x0, y0, x1, y1 = o["box"]
                    sx, sy = steps(pl)
                    lent[o["box"]] = [pl[0][y0:y1, x0:x1].copy()] + [p[y0 // sy:y1 // sy, x0 // sx:x1 // sx].copy() for p in pl[1:]]

    def fade(box, i):
        top = max(peaks[box])
        return float(np.clip((peaks[box][i] - 72) / max(1, top - 72), 0, 1))

    layers = {}
    for k, o in enumerate(ops):
        if o["op"] in ("retype", "follow", "timed"):
            layers[k] = layer_text(o["lines"], o["fs"], o["colour"], o.get("weight", "Regular"), o.get("halo", 0), o.get("plate", False))

    def apply(planes, i):
        for k, o in enumerate(ops):
            if o["op"] == "retype":
                a = fade(o["box"], i)
                erase(planes, o["box"])
                paint(planes, layers[k], a)
            elif o["op"] == "follow":
                if i < o["start"]:
                    continue
                a = fade(o["box"], max(0, i - o["delay"])) if o["delay"] else fade(o["box"], i)
                if o["delay"]:
                    a = min(a, max(0.0, (i - o["start"] - o["delay"]) / o["ramp"]))
                paint(planes, layers[k], a)
            elif o["op"] == "timed":
                paint(planes, layers[k], float(np.clip((i - o["first"]) / o["ramp"], 0, 1)))
            elif o["op"] == "lend":
                x0, y0, x1, y1 = o["box"]
                a = max(fade(o["ref"], j) for j in range(i + 1))      # once shown it stays: no drop, no second fade-in
                if i < o["until"] and a > 0.01:                       # until the clip's own box is full
                    sx, sy = steps(planes)
                    regs = [planes[0][y0:y1, x0:x1]] + [p[y0 // sy:y1 // sy, x0 // sx:x1 // sx] for p in planes[1:]]
                    for reg, src in zip(regs, lent[o["box"]]):
                        reg[:] = np.rint(reg * (1 - a) + src * a)
    return apply


def encoder(pix, out, n):
    profile = {"yuv420p10le": "high10", "yuv422p10le": "high422", "yuv444p10le": "high444"}[pix]
    return subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{W}x{H}", "-r", "24",
                             "-i", "-", "-frames:v", str(n), "-vf", "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "8", "-profile:v", profile, "-pix_fmt", pix,
                             "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                             "-r", "24", "-movflags", "+faststart", "-f", "mp4", str(out)], stdin=subprocess.PIPE)


def write_clip(shot, clip, src_sha, apply, note, stills=None, extra_driver=()):
    if stills:
        d, idx = stills
        d.mkdir(parents=True, exist_ok=True)
        for i, pl in zip(sorted(idx), clip.frames(sorted(idx))):
            apply(pl, i)
            p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", clip.pix, "-s", f"{W}x{H}", "-i", "-",
                                "-vf", "scale=in_color_matrix=bt709:in_range=tv,format=rgb24", "-frames:v", "1",
                                str(d / f"shot-{shot:02d}-f{i:04d}.png")], input=b"".join(x.tobytes() for x in pl))
            assert p.returncode == 0
        return None
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"shot-{shot:02d}.mov"
    ff = encoder(clip.pix, out, clip.n)
    count = 0
    for i, pl in enumerate(clip.frames()):
        apply(pl, i)
        for x in pl:
            ff.stdin.write(x.tobytes())
        count += 1
    ff.stdin.close()
    if ff.wait() or count != clip.n:
        raise SystemExit(f"shot {shot}: encode failed")
    drivers = [Path(__file__).resolve(), *[Path(x).resolve() for x in extra_driver]]
    man = {"shot": shot, "clip": out.name, "clip_sha256": sha(out), "bytes": out.stat().st_size, "frames": count,
           "source": {"file": str(clip.path.relative_to(EARTH)), "sha256": src_sha}, "change": note,
           "encode": {"codec": "libx264", "crf": 8, "pix_fmt": clip.pix},
           "drivers": [{"path": str(p.relative_to(ROOT)), "sha256": sha(p)} for p in drivers], "state": "maker's build; not accepted"}
    (OUT / f"shot-{shot:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"shot {shot:02d}: {man['clip_sha256']} {man['bytes']} bytes {count} frames", flush=True)
    return out


def main():
    args = sys.argv[1:]
    stills = None
    if "--stills" in args:
        k = args.index("--stills")
        stills = (Path(args[k + 1]), [int(x) for x in args[k + 2:]])
        args = args[:k]
    for shot in map(int, args):
        src, src_sha = current_source(shot)
        clip = Clip(src)
        ops = SHOTS[shot]
        write_clip(shot, clip, src_sha, build_ops(clip, ops),
                   [{k: v for k, v in o.items()} for o in ops], stills)


if __name__ == "__main__":
    main()
