#!/usr/bin/env python3
"""Revision v4 picture fixes over the clips master v18 names (review of 3b5e337f: V01-V08, N12).  Maker's builds.

Lettering is taken from the clip's own pixels: the difference of a note from its background (interpolated between the rows
above and below its box) is scaled, brightened and laid back, so words, figures and fades are unchanged.  Nothing else is
re-rendered.  Shots 7 and 37 are built by their revision 3 drivers with the changes named here.

    rev_v19.py SHOT [SHOT ...]                     build into media/composite-master-v19/ or media/diagram-master-v19/
    rev_v19.py SHOT --stills DIR FRAME [FRAME ...] composed frames as PNG, nothing built
(run with python -B)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parents[1]
ROOT = EARTH.parents[2]
MEDIA = EARTH / "media"
sys.path.insert(0, str(EARTH / "master-v18/composite"))
import rev_v18_labels as R      # noqa: E402

W, H = 1920, 1080
TARGET = 815                    # luma of the one note brightness (about #D6DEE8, 10-bit limited range)


def sheet(shot, x0, y0, x1, y1):
    """Box given on a six-up half-size contact sheet, as full-frame pixels."""
    i = (shot - 1) % 6
    ox, oy = (i % 2) * 960, (i // 2) * 540
    return (2 * (x0 - ox), 2 * (y0 - oy), min(W, 2 * (x1 - ox)), min(H, 2 * (y1 - oy)))


def note(shot, box, s=1.10, a=(0.0, 0.5), d=(0, 0), gain=True):
    """Grow the lettering in `box` by s about the point a (fractions of the box), shifted by d px."""
    return {"box": sheet(shot, *box), "s": s, "a": a, "d": d, "gain": gain}


L, C, Rr = (0.0, 0.5), (0.5, 0.5), (1.0, 0.5)
OPS = {
    1: [note(1, (745, 152, 915, 262), 1.12, Rr, (30, 0))],
    2: [note(2, (1694, 92, 1868, 192), 1.12, Rr, (30, 0)), note(2, (1012, 236, 1224, 262), 1.0, L)],
    3: [note(3, (50, 978, 208, 1006), 1.10, L)],
    10: [note(10, (1602, 944, 1860, 1002), 1.08, (0.0, 0.0))],
    14: [note(14, (1628, 432, 1876, 460), 1.10, Rr)],
    17: [{**note(17, (508, 1507, 918, 1545), 1.0, L, (0, 50), gain=False), "flat": True, "out": True, "glyph": True, "box": (1016, 848, 1836, 930)}],           # V02 one line lower
    18: [note(18, (1100, 1515, 1346, 1543), 1.10, C), note(18, (1636, 1515, 1844, 1543), 1.12, C)],
    19: [note(19, (648, 184, 912, 264), 1.10, (0.5, 0.0))],
    21: [note(21, (786, 973, 916, 999), 1.10, Rr)],
    22: [{**o, "out": True} for o in ({**note(22, (1024, 826, 1258, 857), 1.08, L), "flat": True},)],
    23: [note(23, (50, 1482, 546, 1532), 1.10, (0.0, 0.3))],
    26: [note(26, (1004, 337, 1302, 387), 1.10, L), note(26, (1004, 432, 1302, 458), 1.10, L)],
    27: [note(27, (46, 853, 342, 905), 1.10, L), note(27, (46, 913, 256, 941), 1.10, L), note(27, (46, 949, 344, 977), 1.10, L)],
    29: [note(29, (46, 1183, 394, 1235), 1.12, (0.0, 1.0)), note(29, (46, 1238, 332, 1266), 1.12, (0.0, 0.0))],
    31: [note(31, (46, 364, 218, 468), 1.10, L)],
    32: [{**note(32, (1628, 434, 1860, 461), 1.08, Rr), "out": True}],
    36: [note(36, (1012, 1363, 1136, 1391), 1.10, L)],
    38: [{**note(38, (1307, 419, 1560, 450), 1.10, (0.5, 0.0)), "out": True}],
    39: [note(39, (596, 917, 848, 945), 1.10, (0.5, 1.0)), note(39, (526, 977, 906, 1006), 1.08, (0.5, 0.0))],
    40: [note(40, (1004, 854, 1302, 904), 1.10, L), note(40, (1004, 950, 1304, 977), 1.10, L)],
    41: [{**note(41, (168, 1509, 292, 1536), 1.10, C), "flat": True}],
    43: [note(43, (50, 144, 190, 170), 1.10, Rr), note(43, (50, 184, 201, 214), 1.10, Rr), note(43, (50, 224, 163, 250), 1.10, Rr)],
    44: [{**note(44, (1192, 389, 1474, 422), 1.08, C), "flat": True}],
    45: [note(45, (50, 835, 177, 863), 1.10, L)],
    46: [note(46, (1012, 835, 1136, 863), 1.10, L)],
    47: [{**note(47, (542, 1290, 674, 1317), 1.10, L), "box": (1084, 420, 1348, 472), "rise": 0, "out": True}],   # foot clear of the Moon's glow
    48: [{**o, "out": True} for o in ({**note(48, (1024, 1177, 1464, 1205), 1.08, L), "flat": True},)],
    53: [note(53, (742, 1333, 916, 1434), 1.12, L)],
    55: [{**note(55, (346, 412, 600, 439), 1.10, Rr), "out": True}],
    56: [note(56, (1012, 402, 1504, 451), 1.10, (0.0, 0.3))],
    59: [note(59, (50, 1382, 238, 1456), 1.10, L)],
    60: [{**note(60, (1012, 1448, 1632, 1503), 1.08, (0.0, 0.0), (0, 24)), "out": True},
         {"box": (634, 676, 698, 702), "s": 0, "a": C, "d": (0, 0), "gain": False, "to": 100},    # V04 the lone minus sign
         {"box": (634, 676, 684, 702), "s": 0, "a": C, "d": (0, 0), "gain": False, "from": 101}],  # narrower once the axis foot tick is drawn
    61: [note(61, (50, 342, 224, 453), 1.10, L)],
    62: [{**note(62, (1744, 221, 1874, 246), 1.10, Rr), "flat": True}],
    64: [note(64, (1012, 885, 1184, 985), 1.10, L)],
}
EXTRA = {7: "V01 V06", 37: "V05 N12", 54: "V07", 56: "V03 N12"}
SHOTS = sorted(set(OPS) | set(EXTRA))


def current(shot):
    edl = json.loads((EARTH / "master-v18/edl/edl-v18-master.json").read_text())
    row = next(s for s in edl["shots"] if s["shot"] == shot)
    p = MEDIA / Path(row["source"]["path"]).parent.name / Path(row["source"]["path"]).name
    if R.sha(p) != row["source"]["sha256"]:
        raise SystemExit(f"REFUSED: shot {shot}: {p.name} is not the file master v18 names")
    return p, row["source"]["sha256"]


class Clip(R.Clip):
    """Any clip, read as 10-bit planes of its own chroma layout."""
    def __init__(self, p):
        self.path = Path(p)
        self.native, self.n = R.probe(p)
        self.pix = self.native if "10" in self.native else self.native + "10le"
        assert self.pix in ("yuv420p10le", "yuv422p10le", "yuv444p10le"), self.pix
        self.cw = W if "444" in self.pix else W // 2
        self.ch = H // 2 if "420" in self.pix else H
        self.size = (W * H + 2 * self.cw * self.ch) * 2


def resize(a, w, h):
    return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((w, h), Image.BICUBIC), np.float32)


def even(box):
    x0, y0, x1, y1 = box
    return (x0 & ~1, y0 & ~1, (x1 + 1) & ~1, (y1 + 1) & ~1)


def background(plane, x0, y0, x1, y1):
    """The box's background: interpolated between the rows just above and below it, smoothed along x (median)."""
    rows = []
    for yy in (max(0, y0 - 2), min(plane.shape[0] - 1, y1 + 1)):
        r = plane[yy, x0:x1].astype(np.float32)
        k = 15
        p = np.pad(r, k, mode="edge")
        rows.append(np.median(np.lib.stride_tricks.sliding_window_view(p, 2 * k + 1), axis=1))
    t = np.linspace(0, 1, y1 - y0, dtype=np.float32)[:, None]
    return rows[0][None, :] * (1 - t) + rows[1][None, :] * t


def gains(clip, ops, idx=None):
    peak = [0.0] * len(ops)
    for i, pl in enumerate(clip.frames()):
        if i % 6 and i != clip.n - 1:
            continue
        for k, o in enumerate(ops):
            if o["gain"]:
                x0, y0, x1, y1 = even(o["box"])
                reg = pl[0][y0:y1, x0:x1].astype(np.float32)
                d = reg - (np.percentile(reg, 25, axis=1, keepdims=True) if o.get("flat") else background(pl[0], x0, y0, x1, y1))
                peak[k] = max(peak[k], float(np.percentile(d, 99.3)))
    return [float(np.clip((TARGET - 70) / p, 1.0, 1.7)) if o["gain"] and p > 120 else 1.0 for o, p in zip(ops, peak)]


def grow(planes, o, g):
    x0, y0, x1, y1 = even(o["box"])
    s = o["s"]
    ax, ay = x0 + o["a"][0] * (x1 - x0), y0 + o["a"][1] * (y1 - y0)
    deltas, sub = [], []
    for c, p in enumerate(planes):
        sx, sy = (1, 1) if c == 0 else R.steps(planes)
        bx = (x0 // sx, y0 // sy, x1 // sx, y1 // sy)
        reg = p[bx[1]:bx[3], bx[0]:bx[2]]
        bg = np.percentile(reg, 25, axis=1, keepdims=True).astype(np.float32) if o.get("flat") else background(p, *bx)
        if o.get("out"):                                  # ground from the plain pixels beside the old note
            pad = 24 // sx
            side = np.concatenate([p[bx[1]:bx[3], bx[0] - pad:bx[0]], p[bx[1]:bx[3], bx[2]:bx[2] + pad]], axis=1)
            bg = np.median(side, axis=1, keepdims=True).astype(np.float32)
        d = reg.astype(np.float32) - bg
        d[np.abs(d) < (10 if c == 0 else 4) - (7 if c == 0 and s == 1.0 else 0)] = 0          # grain stays where it is
        if c == 0 and o.get("flat"):
            d = np.maximum(d, 0)                          # lettering is lighter than its ground: no dark patch is moved
        if o.get("glyph"):                                # only the letters and their soft glow move: no box edge
            if c == 0:
                d = reg.astype(np.float32) - bg
                mask = d > 24
                for _ in range(14):
                    m = mask.copy()
                    m[1:] |= mask[:-1]; m[:-1] |= mask[1:]; m[:, 1:] |= mask[:, :-1]; m[:, :-1] |= mask[:, 1:]
                    mask = m
                d = np.where(mask, np.maximum(d, 0), 0)
            else:
                d = np.where(mask[::sy, ::sx], reg.astype(np.float32) - bg, 0)
        deltas.append(d)
        sub.append((sx, sy))
        reg[:] = np.clip(np.rint(reg - d), 0, 1023)
    if not s:
        return
    nx0 = int(round(ax + (x0 - ax) * s + o["d"][0])) & ~1
    ny0 = int(round(ay + (y0 - ay) * s + o["d"][1])) & ~1
    nw = int(round((x1 - x0) * s)) & ~1
    nh = int(round((y1 - y0) * s)) & ~1
    nx0, ny0 = max(0, min(nx0, W - nw)), max(0, min(ny0, H - nh))
    for c, (p, d, (sx, sy)) in enumerate(zip(planes, deltas, sub)):
        w, h = nw // sx, nh // sy
        e = d if s == 1.0 else resize(d, w, h)
        if c == 0:
            e = (np.maximum(e, 0) if o.get("flat") else e) * g      # bicubic undershoot would ring the letters dark
        reg = p[ny0 // sy:ny0 // sy + h, nx0 // sx:nx0 // sx + w]
        reg[:] = np.clip(np.rint(reg + e), 0, 840 if c == 0 else 1023)


# ------------------------------------------------------------------ shot 56: V03
DIALS = (((1750, 330), "spin"), ((1750, 460), "a year"))
DR, DS = 50, 1.34


def dials_op(clip):
    peaks = [[], []]
    for pl in clip.frames():
        for k, ((cx, cy), _) in enumerate(DIALS):
            peaks[k].append(int(np.percentile(pl[0][cy - DR:cy + DR, cx - DR:cx + DR], 99)))
    layers = [R.layer_text([(word, 1750 - int(DR * DS) - 22, cy + 17, "right")], 48, R.INK, "Medium") for (cx, cy), word in DIALS]

    def apply(planes, i):
        for k, ((cx, cy), _) in enumerate(DIALS):
            grow(planes, {"box": (cx - DR, cy - DR, cx + DR, cy + DR), "s": DS, "a": (0.5, 0.5), "d": (0, 0)}, 1.0)
            lo, hi = min(peaks[k]), max(peaks[k])
            a = float(np.clip((peaks[k][i] - lo - 20) / max(1, hi - lo - 20), 0, 1))
            R.paint(planes, layers[k], a)
    return apply


# ------------------------------------------------------------------ shot 54: V07
PANEL = (1224, 170, 1816, 806)          # search window of the panel
CAP = 32                                # the whole corner arc


def panel_op(clip):
    """The panel's foot follows its content: it grows ahead of each new element and never shrinks."""
    x0, y0, x1, y1 = PANEL
    low, present, foot = [], [], 0
    for pl in clip.frames():
        y = pl[0][y0:y1, x0 + 44:x1 - 44]          # inside the rounded corners
        present.append(np.where((y > 330).sum(1) >= 3)[0] + y0)
        border = np.where((np.abs(np.diff(pl[0][600:y1, 1400:1650].astype(np.int32), axis=0)) > 25).mean(1) > 0.9)[0]
        if len(border):
            foot = max(foot, int(border.max()) + 601)
    assert foot > 700, foot
    low = [int(r[r < foot - 8].max()) if len(r[r < foot - 8]) else 0 for r in present]
    final = max(low)
    assert final < foot - 4, (final, foot)
    cur = 0
    edge = []
    for i in range(clip.n):
        seen = max(low[:min(clip.n, i + 14)])
        want = min(foot, seen + 38) if seen else 0
        cur = want if cur == 0 else max(cur, min(want, cur + 24))
        assert not cur or cur >= min(foot, low[i] + 34), (i, cur, low[i])     # the foot's top row stays under the content
        edge.append(cur)

    def apply(planes, i):
        b = edge[i] & ~1
        if not edge[i] or b >= foot - 4:
            return
        for c, p in enumerate(planes):
            sx, sy = (1, 1) if c == 0 else R.steps(planes)
            xa, xb = x0 // sx, x1 // sx
            cap = p[(foot + 4 - CAP) // sy:(foot + 4) // sy, xa:xb].copy()
            reg = p[(b + 4 - CAP) // sy:(b + 4) // sy, xa:xb]
            # the foot's own shape (border, arcs, black outside) with the panel's colour at this height carried into it
            if c == 0:
                inside = cap > 72
            delta = reg[0].astype(np.float32) - cap[0]
            reg[:] = np.clip(np.rint(cap + delta * inside[::sy, ::sx]), 0, 1023)
            p[(b + 4) // sy:(foot + 8) // sy, xa:xb] = 64 if c == 0 else 512
    return apply, {"foot": foot, "content_low": final, "first_edge": next((e for e in edge if e), 0), "last_edge": edge[-1]}


# ------------------------------------------------------------------ encode, manifest
def encode(shot, clip, src, src_sha, apply, stills, out_dir, change):
    if stills:
        d, idx = stills
        d.mkdir(parents=True, exist_ok=True)
        want = set(idx)
        for i, pl in enumerate(clip.frames()):
            if i > max(want):
                break
            apply(pl, i)
            if i in want:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", clip.pix, "-s", f"{W}x{H}", "-i", "-",
                                "-vf", "scale=in_color_matrix=bt709:in_range=tv,format=rgb24", "-frames:v", "1",
                                str(d / f"shot-{shot:02d}-f{i:04d}.png")], input=b"".join(x.tobytes() for x in pl), check=True)
        return
    diagram = src.suffix == ".mp4"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / (f"shot-{shot:02d}-finished.mp4" if diagram else f"shot-{shot:02d}.mov")
    out_pix = clip.native
    profile = {"yuv420p10le": "high10", "yuv422p10le": "high422", "yuv444p10le": "high444", "yuv420p": "high",
               "yuv444p": "high444"}[out_pix]
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", clip.pix, "-s", f"{W}x{H}",
                           "-r", "24", "-i", "-", "-frames:v", str(clip.n), "-vf",
                           f"format={out_pix},setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                           "-c:v", "libx264", "-preset", "faster", "-crf", "12" if diagram else "10", "-profile:v", profile,
                           "-pix_fmt", out_pix, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                           "-color_range", "tv", "-r", "24", "-movflags", "+faststart", "-f", "mp4", str(out)], stdin=subprocess.PIPE)
    count = 0
    for i, pl in enumerate(clip.frames()):
        apply(pl, i)
        for x in pl:
            ff.stdin.write(x.tobytes())
        count += 1
    ff.stdin.close()
    if ff.wait() or count != clip.n:
        raise SystemExit(f"shot {shot}: encode failed")
    dec = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_frames", "-show_entries", "stream=nb_read_frames",
                          "-of", "csv=p=0", str(out)], capture_output=True, text=True, check=True)
    if dec.stderr.strip() or int(dec.stdout.strip().strip(",")) != clip.n:
        raise SystemExit(f"shot {shot}: decode check failed: {dec.stderr[:200]} {dec.stdout}")
    man = {"shot": shot, "clip": out.name, "clip_sha256": R.sha(out), "bytes": out.stat().st_size, "frames": count,
           "source": {"file": str(src.relative_to(EARTH)), "sha256": src_sha}, "change": change,
           "driver": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": R.sha(__file__)},
           "decode_check": "every frame decoded, no error", "state": "maker's build; not accepted"}
    (out_dir / f"shot-{shot:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"shot {shot:02d}: {man['clip_sha256']} {man['bytes']} bytes {count} frames", flush=True)


def shot07(stills):
    """V01: the note at v2's type size (56), the rate on a third line.  V06: the arrow stays on top of the equator line."""
    import rev_v18_labels_shot07 as S
    from PIL import ImageDraw
    S.NOTE = (92, 736, 1702, 938)

    def layer(extra):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle(S.NOTE, radius=14, fill=(6, 14, 24, 255))
        f = R.font(56)
        d.text((108, 790), S.LINE1, font=f, fill=R.INK, anchor="ls")
        d.text((108, 854), S.LINE2, font=f, fill=R.INK, anchor="ls")
        if extra:
            d.text((108, 918), S.RATE.lstrip("; "), font=f, fill=R.INK, anchor="ls")
        assert 108 + d.textlength(S.LINE1, font=f) < S.NOTE[2] - 12
        return im
    base_layer, rate_layer = layer(False), layer(True)
    src, src_sha = R.current_source(7)
    clip, sister = R.Clip(src), R.Clip(S.SISTER)
    diffs = [S.recovered(a, b)[1] for a, b in zip(clip.frames(), sister.frames())]
    floor, top = max(diffs[:110]), max(diffs)
    assert top > 6 * floor
    fade = [float(np.clip((d - floor * 1.5) / (top * 0.97 - floor * 1.5), 0, 1)) for d in diffs]
    first = next(i for i, a in enumerate(fade) if a > 0)
    x0, y0, x1, y1 = S.CARD
    yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0].astype(np.float32)
    edge = np.clip(np.minimum.reduce([xx, x1 - x0 - 1 - xx, yy, y1 - y0 - 1 - yy]) / 5.0, 0, 1)
    ref = next(iter(clip.frames([190])))
    blue = (ref[1].astype(int) - 512 > 90) & (ref[2].astype(int) - 512 < -110)
    band = np.zeros_like(blue)
    band[540:725, 340:1540] = True
    mask = Image.fromarray(((blue & band) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))
    mask = np.asarray(mask.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
    assert 5000 < (mask > 0.5).sum() < 60000, (mask > 0.5).sum()
    others = sister.frames()
    state = {"i": -1, "f": None}

    def apply(planes, i):
        while state["i"] < i:
            state["f"] = next(others)
            state["i"] += 1
        if i >= first:
            got, _ = S.recovered(planes, state["f"])
            for plane, g in zip(planes, got):
                reg = plane[y0:y1, x0:x1]
                reg[:] = np.clip(np.rint(reg * (1 - edge) + g * edge), 0, 1023)
        if i > 190:
            for p, r in zip(planes, ref):
                p[:] = np.rint(p * (1 - mask) + r * mask)
        R.paint(planes, base_layer)
        if fade[i] > 0:
            box = (92, 868, S.NOTE[2], 936)
            part = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            part.paste(rate_layer.crop(box), box)
            R.paint(planes, part, fade[i])
    clip.native = clip.pix
    encode(7, clip, src, src_sha, apply, stills, MEDIA / "composite-master-v19",
           {"V01": "merged note at 56 px (v2's size), rate on its own line", "V06": "arrow kept above the equator line after frame 190"})


def shot37(stills):
    """V05: `magnetic field` keeps its cue (frame 164) with a 3-frame fade.  R-D4: the core's soft shadow ends at 334 px (was
    346).  N12: notes at 48."""
    import rev_v18_labels_shot37 as S
    old_ramp, old_body = S.ramp, S.body
    S.ramp = lambda i, first, n=8: old_ramp(i, first, 3 if first == S.FIELD else n)

    def body(i):
        out = old_body(i)
        core = S.edge(S.CUT_R)[..., 0]
        a = core + np.clip((S.CUT_R + 14 - S.RAD) / 14, 0, 1) * 0.6 * (1 - core)
        return np.dstack([out[..., :3] * (out[..., 3] / np.maximum(a, 1e-6))[..., None], a])
    S.body = body
    R.NOTE_FS = 48
    R.OUT = MEDIA / "composite-master-v19"
    src, src_sha = R.current_source(37)
    clip = Clip(src)
    layers = S.build_layers()
    yy, xx = np.mgrid[0:H, 0:W]
    sky = np.hypot(xx - S.CX, yy - S.CY) > S.GLOBE_R + 8
    gx0, gy0, gx1, gy1 = S.THUMB
    gone = np.zeros_like(sky)
    gone[gy0:gy1, gx0:gx1] = sky[gy0:gy1, gx0:gx1]
    ops = [note(37, (50, 343, 226, 444), 1.10, L)]

    def base(planes, i):
        R.erase(planes, S.PARAGRAPH)
        planes[0][gone] = 64
        sx, sy = R.steps(planes)
        for plane in planes[1:]:
            plane[gone[::sy, ::sx]] = 512
        S.over(planes, i)
        for first, layer in layers:
            if i >= first:
                R.paint(planes, layer, S.ramp(i, first) if first else 1.0)

    class Based(Clip):
        def frames(self, select=None):
            for i, pl in enumerate(super().frames()):
                base(pl, i)
                yield pl
    g = gains(Based(src), ops)

    def apply(planes, i):
        base(planes, i)
        for o, k in zip(ops, g):
            grow(planes, o, k)
    encode(37, clip, src, src_sha, apply, stills, MEDIA / "composite-master-v19",
           {"V05": "magnetic field at frame 164 as before, 3-frame fade (was 8)", "R-D4": "core shadow ends at 334 px (was 346)",
            "N12": "notes at 48 px"})


def main():
    args = sys.argv[1:]
    stills = None
    if "--stills" in args:
        k = args.index("--stills")
        stills = (Path(args[k + 1]), [int(x) for x in args[k + 2:]])
        args = args[:k]
    for shot in map(int, args):
        if shot == 7:
            shot07(stills)
            continue
        if shot == 37:
            shot37(stills)
            continue
        src, src_sha = current(shot)
        clip = Clip(src)
        ops = OPS.get(shot, [])
        if src.suffix == ".mp4":          # diagram labels rise about 14 px as they come in: the box takes the whole rise
            ops = [{**o, "flat": True, "box": (*o["box"][:3], o["box"][3] + o.get("rise", 16))} if o["s"] else o for o in ops]
        g = gains(clip, ops) if ops else []
        extra, info = None, {}
        if shot == 56:
            extra = dials_op(clip)
        if shot == 54:
            extra, info = panel_op(clip)

        def apply(planes, i):
            for o, k in zip(ops, g):
                if o.get("from", 0) <= i <= o.get("to", i):
                    grow(planes, o, k)
            if extra:
                extra(planes, i)
        folder = "diagram-master-v19" if src.suffix == ".mp4" else "composite-master-v19"
        encode(shot, clip, src, src_sha, apply, stills, MEDIA / folder,
               {"findings": EXTRA.get(shot, "") or "N12/layout", "notes": [{**o, "gain": round(k, 3)} for o, k in zip(ops, g)], **info})


if __name__ == "__main__":
    main()
