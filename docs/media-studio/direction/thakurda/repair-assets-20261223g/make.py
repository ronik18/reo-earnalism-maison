#!/usr/bin/env python3
"""Thakurda scene 23, Kusum on the frozen reference (ruling A of 23 December 2026). Deterministic; no generation.

    python3 make.py stills     # paints stills/ from two stills the title already has
    python3 make.py clips      # renders clips/ and writes results.json
    python3 make.py checks     # decodes every clip and writes checks.json

Two source pictures only:
  cd61f22a  clip-sources/f01s023-10-r2.png, the still the title's adoption gives scene 23 shot 9: Kusum as the frozen
            sheet has her (bindi, plait, sleeved blouse, blue sari), in tears. Its tears are lifted off into layers
            (two lid pools, four tracks, two loose drops), so one drawing can be shown dry-eyed with the lids filling
            (S8), with the tears arriving (S9) and in tears (K1, K2a).
  e08530fa  stills/adopt-f01s023-stills-1872101014/f01s023-7--c1.png, the still adopted for shot 7. It is painted
            toward the sheet: a bindi, the hoop earrings out and a small stud in, the grey cloth turned faded blue with
            a pale border.
The tear state is a function of the cut-j frame number, so S8 and S9 agree wherever the cut is trimmed inside the
handles. Close framings are enlarged once (bicubic, one unsharp pass held inside the local minimum and maximum, so no
edge overshoots) and then resampled per frame; S7 and S9 use the plain bicubic of repair-tools/render_repairs.py.
Needs numpy, opencv-python-headless and ffmpeg. Run from this folder; writes only here.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
T = HERE.parents[4] / "production/audiovisual/thakurda"
sys.path.insert(0, str(HERE.parent / "repair-tools"))
from render_repairs import FPS, H, W, check_box, ease, frame_at, sha256  # noqa: E402

S9_REL, S9_SHA = "clip-sources/f01s023-10-r2.png", "cd61f22aab58c6e7c12d387b162db2d23d041aafcbec779840f483a31533c366"
S7_REL, S7_SHA = ("stills/adopt-f01s023-stills-1872101014/f01s023-7--c1.png",
                  "e08530fa6cca63c9b59c26942960ef6198aaf4a383059bad890267d963ee3e44")
SS = 4  # supersampling of painted marks


def load(rel, sha):
    p = T / rel
    got = hashlib.sha256(p.read_bytes()).hexdigest()
    if got != sha:
        raise SystemExit(f"{rel}: {got[:16]} is not {sha[:16]}")
    return cv2.imread(str(p))


def save(name, a):
    (HERE / "stills").mkdir(exist_ok=True)
    cv2.imwrite(str(HERE / "stills" / f"{name}.png"), np.clip(np.asarray(a, np.float32) + 0.5, 0, 255).astype(np.uint8))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------- tears of cd61f22a
# Face area of the still and, inside it, where each tear layer lies (still pixels). Rows above `top` are the eye.
FACE = (420, 212, 560, 300)                                  # x0, y0, x1, y1 of the working window
TRACKS = {                                                   # name: x0, x1, y_top, y_bot, bead rows
    "LI": (464, 478, 238.5, 276.5, 10),
    "RL": (529, 547, 237.5, 267.5, 8),
    "LO": (430, 447, 241.5, 272.5, 9),
    "RS": (514, 526, 236.5, 268.5, 13),
}
DROPS = {"LD": (433, 446, 273, 296, 30.0), "RD": (531, 543, 272, 285, 6.0)}   # x0, x1, y0, y1, fall in px
# When each layer arrives, in cut-j frames (S8 slot 32666-32762, S9 slot 32763-32827, S10 from 32828).
POOL_T = (32654, 32750, 0.25)                                # lids fill from a quarter to full across S8
TIMES = {"LD": (32806, 32823), "LI": (32769, 32798), "RL": (32774, 32802), "LO": (32783, 32810),
         "RD": (32800, 32811), "RS": (32788, 32815)}


class Tears:
    def __init__(self):
        F = load(S9_REL, S9_SHA).astype(np.float32)
        b, g, r = F[..., 0], F[..., 1], F[..., 2]
        lum = 0.114 * b + 0.587 * g + 0.299 * r
        yy, xx = np.mgrid[0:F.shape[0], 0:F.shape[1]]
        left = (xx >= 427) & (xx <= 477) & (yy <= 296) & np.where(xx < 456, yy >= 231, yy >= 228)
        right = (xx >= 510) & (xx <= 548) & (yy <= 285) & np.where(xx < 519, yy >= 224, yy >= 228)
        zone = left | right
        core = ((r - b) < 40) & (lum > 70) & zone
        skin = ((r - b) > 60) & (r > 95) & ~(cv2.dilate(core.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0)
        w = skin.astype(np.float32)
        S = cv2.GaussianBlur(F * w[..., None], (0, 0), 5) / np.maximum(cv2.GaussianBlur(w, (0, 0), 5), 1e-3)[..., None]
        line = (xx >= 518) & (xx <= 523) & (yy >= 236) & (yy <= 254) & (np.abs(F - S).max(axis=2) > 6)   # RS's thread
        core = core | line
        grown = cv2.dilate(core.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
        grown &= (lum > 45) & (xx >= 425) & (xx <= 550) & (yy >= 222) & (yy <= 298)      # never the black outlines
        a = np.clip(cv2.GaussianBlur(grown.astype(np.float32), (0, 0), 0.6) * 1.6, 0, 1)
        a[lum <= 45] = 0
        self.F = F
        D = F * (1 - a[..., None]) + S * a[..., None]                                    # the dry face
        for x0, y0, x1, y1 in ((426, 224, 478, 242), (508, 220, 550, 238)):              # a clean lower lid under it
            win = D[y0:y1, x0:x1]
            wl = 0.114 * win[..., 0] + 0.587 * win[..., 1] + 0.299 * win[..., 2]
            dark = cv2.medianBlur((wl < 60).astype(np.uint8) * 255, 5)
            k = cv2.GaussianBlur(dark.astype(np.float32) / 255, (0, 0), 0.6)[..., None]
            lid = np.array([14, 12, 14], np.float32) * k + S[y0:y1, x0:x1] * (1 - k)
            was = cv2.dilate((a[y0:y1, x0:x1] > 0.05).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            win[was] = lid[was]
        self.D = D
        self.Tl = self.F - self.D                                                        # every tear, as a difference
        lab = np.zeros(F.shape[:2], np.uint8)                                            # 1 pools, then tracks, drops
        self.ids = {}
        for i, (name, (x0, x1, y0, y1, _)) in enumerate(list(TRACKS.items()) + list(DROPS.items()), start=2):
            lab[(xx >= x0) & (xx <= x1) & (yy > y0) & (yy <= y1) & (lab == 0)] = i
            self.ids[name] = i
        lab[(lab == 0) & (yy <= 242)] = 1
        self.lab = lab
        self.cx = {}
        for name, (x0, x1, y0, y1, _) in TRACKS.items():
            m = np.abs(self.Tl).sum(axis=2) * (lab == self.ids[name])
            rows = np.arange(int(y0), int(y1) + 2)
            c = np.array([(m[y, x0:x1 + 1] * np.arange(x0, x1 + 1)).sum() / max(m[y, x0:x1 + 1].sum(), 1e-6) for y in rows])
            c[c == 0] = np.nan
            ok = ~np.isnan(c)
            c = np.interp(rows, rows[ok], c[ok])
            self.cx[name] = (rows, np.convolve(np.pad(c, 1, mode="edge"), np.ones(3) / 3, mode="valid"))
        left_over = np.abs(self.Tl).sum(axis=2) * (lab == 0)
        if left_over.max() > 1.0:
            raise SystemExit(f"tear pixels outside every layer: {int((left_over > 1).sum())}")

    def pool(self, j):
        t0, t1, low = POOL_T
        return low + (1 - low) * smooth((j - t0) / (t1 - t0))

    def brim(self, level=1.0):
        return self.D + self.Tl * ((self.lab == 1) * level)[..., None]

    def state(self, j):
        """The still as it stands at cut-j frame j."""
        x0, y0, x1, y1 = FACE
        out = self.brim(self.pool(j))
        Tl, lab = self.Tl[y0:y1, x0:x1], self.lab[y0:y1, x0:x1]
        add = np.zeros_like(Tl)
        yy = np.mgrid[y0:y1, x0:x1][0].astype(np.float32)
        for name, (tx0, tx1, ty0, ty1, hb) in TRACKS.items():
            p = smooth((j - TIMES[name][0]) / (TIMES[name][1] - TIMES[name][0]))
            if p <= 0:
                continue
            mine = (lab == self.ids[name])[..., None]
            tip = ty0 + hb + p * (ty1 - ty0 - hb)                    # the bead's lower edge
            cut = tip - hb
            add += Tl * mine * np.clip(cut - yy + 0.5, 0, 1)[..., None]                    # the wet track behind
            bead = Tl * mine * np.clip(yy - (ty1 - hb) + 0.5, 0, 1)[..., None]             # the drop at its end
            rows, c = self.cx[name]
            dx = float(np.interp(tip - hb / 2, rows, c) - np.interp(ty1 - hb / 2, rows, c))
            dy = tip - ty1
            if abs(dx) > 1e-6 or abs(dy) > 1e-6:
                bead = cv2.warpAffine(bead, np.float32([[1, 0, dx], [0, 1, dy]]), (x1 - x0, y1 - y0),
                                      flags=cv2.INTER_LINEAR, borderValue=0)
            add += bead * min(1.0, p / 0.12)
        for name, (dx0, dx1, dy0, dy1, fall) in DROPS.items():
            q = smooth((j - TIMES[name][0]) / (TIMES[name][1] - TIMES[name][0]))
            if q <= 0:
                continue
            drop = Tl * (lab == self.ids[name])[..., None]
            if q < 1:
                drop = cv2.warpAffine(drop, np.float32([[1, 0, 0], [0, 1, -(1 - q) * fall]]), (x1 - x0, y1 - y0),
                                      flags=cv2.INTER_LINEAR, borderValue=0) * min(1.0, q / 0.15)
            add += drop
        out[y0:y1, x0:x1] += add
        return out


# ------------------------------------------------------------------------------------------------ shot 7, on model
def disc(img, x, y, r, colour):
    m = np.zeros((img.shape[0] * SS, img.shape[1] * SS), np.uint8)
    cv2.circle(m, (int(round(x * SS)), int(round(y * SS))), int(round(r * SS)), 255, -1, cv2.LINE_AA)
    m = cv2.resize(m, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    return img * (1 - m) + np.array(colour, np.float32) * m


def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 255)
    return m > 0


def paint_s7():
    im = load(S7_REL, S7_SHA)
    yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
    b, g, r = (im[..., k].astype(np.int32) for k in range(3))
    # the hoop on the wall side of the jaw: a ring of known place, filled from the wall around it
    f = im.astype(np.float32)
    lum = 0.114 * b + 0.587 * g + 0.299 * r
    d = np.hypot(xx - 638, yy - 351)
    wall_side = ((xx - 627) * 39 - (yy - 318) * 41) / 56.6 < -3.0
    ring = (d > 26.0) & (d < 38.5) & wall_side
    ring |= (xx >= 621) & (xx <= 626) & (yy >= 315) & (yy <= 320)                 # the two stubs left at the jaw line
    ring |= poly(im.shape, [(663, 356), (667, 357), (671, 360), (671, 364), (663, 364)])

    def fill(mask, like):
        w = (like & ~(cv2.dilate(mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)).astype(np.float32)
        field = cv2.GaussianBlur(f * w[..., None], (0, 0), 5) / np.maximum(cv2.GaussianBlur(w, (0, 0), 5), 1e-3)[..., None]
        a = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 0.7)[..., None]
        a = np.maximum(a, mask[..., None].astype(np.float32))
        return f * (1 - a) + field * a

    f = fill(ring, (r - b > 80) & (lum > 55) & (lum < 150) & (g < 0.75 * r))
    # the hanging earring: ring and bead lie on the black hair, the hook on the ear lobe
    on_hair = (np.hypot(xx - 783.5, yy - 324.5) < 16.5) | (np.hypot(xx - 784.5, yy - 305.5) < 8.5) | \
              ((xx >= 779) & (xx <= 789) & (yy >= 289) & (yy <= 300))
    f = fill(on_hair, lum < 40)
    hook = (xx >= 779) & (xx <= 787) & (yy >= 279) & (yy <= 288) & ((b < 50) | (r < 150))
    f = fill(hook, (b >= 50) & (r > 150) & (lum > 60) & (g < 0.62 * r))
    out = np.clip(f, 0, 255)
    # the grey cloth becomes the faded blue of the sheet; its gold edge becomes a pale border
    lab = cv2.cvtColor(out / 255, cv2.COLOR_BGR2Lab)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    body = poly(im.shape, [(712, 372), (812, 352), (872, 420), (902, 600), (900, 660), (760, 700), (760, 768), (530, 768),
                           (540, 700), (640, 660), (742, 640), (722, 560), (708, 470)])
    cloth = body & (A < 10) & (B > 6) & (B < 26) & (L > 12) & (L < 60)
    trim = body & (B >= 26) & (A < 22) & (L > 38) & ~(cv2.dilate((A > 22).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    cm = cv2.GaussianBlur(cloth.astype(np.float32), (0, 0), 0.7)
    tm = cv2.GaussianBlur(trim.astype(np.float32), (0, 0), 0.7)
    lab2 = lab.copy()
    lab2[..., 1] = A - 10.0 * cm
    lab2[..., 2] = B - 31.0 * cm
    lab2[..., 0] = L * (1 - 0.04 * cm)
    lab2[..., 1] = lab2[..., 1] * (1 - tm) + 2.0 * tm
    lab2[..., 2] = lab2[..., 2] * (1 - tm) + 9.0 * tm
    lab2[..., 0] = lab2[..., 0] * (1 - tm) + np.minimum(L * 1.12, 78) * tm
    out = cv2.cvtColor(lab2, cv2.COLOR_Lab2BGR) * 255
    out = disc(out, 653.0, 197.5, 6.3, (8, 9, 14))                      # the bindi, clear of both brows
    out = disc(out, 783.0, 284.0, 2.6, (38, 62, 36))                    # the small stud of the sheet
    return out


def cmd_stills():
    t = Tears()
    save("f01s023-9-dry", t.D)
    save("f01s023-9-brim", t.brim())
    save("f01s023-7-onmodel", paint_s7())
    for p in sorted((HERE / "stills").glob("*.png")):
        print(p.name, sha256(p))


# -------------------------------------------------------------------------------------------------------- clips
FULL = [19.57, 11.01, 1324.43, 744.99]          # the film's full frame of a 1344x768 still (glide's 1.03 overscan)
RECIPES = [
    {"id": "THK-F5-S7-kusum-v1", "kind": "s7", "j_in": 32599, "j_out": 32665, "ease": "both",
     "box0": FULL, "box1": [38.57, 19.52, 1305.43, 732.13],
     "words": "তৎক্ষণাৎ তক্তা ছাড়িয়া দাঁড়াইল—"},
    {"id": "THK-F5-S8-kusum-v1", "kind": "tears-close", "j_in": 32666, "j_out": 32762, "ease": "both",
     "box0": [10.0, 40.0, 810.0, 490.0], "box1": [36.0, 52.0, 796.0, 479.5],
     "words": "এবং অশ্রুরুদ্ধ কণ্ঠে রোষের গর্জ্জন আনিয়া"},
    {"id": "THK-F5-S9-kusum-tears-v2", "kind": "tears-wide", "j_in": 32763, "j_out": 32827, "ease": "both",
     "box0": [0, 6, 1344, 762], "box1": [100, 30, 1250, 676.875],
     "words": "আমার মুখের উপর সজল বিপুল কৃষ্ণচক্ষের"},
    {"id": "THK-F5-K1-kusum-v3", "kind": "tears-close", "j_in": 32918, "j_out": 32994, "ease": "hold_then",
     "hold_frames": 24, "box0": [215.0, 88.0, 775.0, 403.0], "box1": [220.6, 91.15, 769.4, 399.85],
     "words": "“আমার দাদামশায় তোমাদের কি করেছেন—"},
    {"id": "THK-F5-K2a-kusum-close-v3", "kind": "tears-close", "j_in": 32995, "j_out": 33057, "ease": "both",
     "box0": [272.0, 103.0, 692.0, 339.25], "box1": [277.0, 105.8, 687.0, 336.43],
     "words": "কেন তোমরা তাঁকে ঠকাতে এসেচ—"},
]
HEAD = TAIL = 12


def enlarge(img, s):
    """Bicubic enlargement by s with one unsharp pass, each pixel held inside its local minimum and maximum."""
    u = cv2.resize(np.clip(img, 0, 255).astype(np.float32), None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    u = cv2.GaussianBlur(u, (0, 0), s * 0.25)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    sharp = u + 1.0 * (u - cv2.GaussianBlur(u, (0, 0), s * 0.66))
    return np.clip(np.clip(sharp, cv2.erode(u, k), cv2.dilate(u, k)), 0, 255)


def progress(r, i, n, n_slot):
    if r["ease"] == "hold_then":
        t = min(1.0, max(0.0, (i - HEAD) / max(1, n_slot + TAIL - 1)))
        return ease("hold_then", t, r["hold_frames"] / max(1, n_slot + TAIL - 1))
    return ease(r["ease"], i / max(1, n - 1))


def render(r, tears, s7):
    b0, b1 = np.array(r["box0"], np.float64), np.array(r["box1"], np.float64)
    for b, nm in ((b0, "box0"), (b1, "box1")):
        check_box(b, (1344, 768), (0, 767), f"{r['id']} {nm}")
    n_slot = r["j_out"] - r["j_in"] + 1
    n = HEAD + n_slot + TAIL
    out = HERE / "clips" / f"{r['id']}.mp4"
    out.parent.mkdir(exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), str(out)], stdin=subprocess.PIPE)
    raw = hashlib.sha256()
    if r["kind"] == "tears-close":
        s = W / float(min(b0[2] - b0[0], b1[2] - b1[0]))
        ox = int(np.floor(min(b0[0], b1[0]))) - 6
        oy = int(np.floor(min(b0[1], b1[1]))) - 6
        ex = int(np.ceil(max(b0[2], b1[2]))) + 6
        ey = int(np.ceil(max(b0[3], b1[3]))) + 6
        ox, oy, ex, ey = max(ox, 0), max(oy, 0), min(ex, 1344), min(ey, 768)
        dry = enlarge(tears.D[oy:ey, ox:ex], s)
        wet = enlarge(tears.brim()[oy:ey, ox:ex], s) if r["j_out"] < 32763 else enlarge(tears.F[oy:ey, ox:ex], s)
    try:
        for i in range(n):
            j = r["j_in"] - HEAD + i
            box = b0 + (b1 - b0) * progress(r, i, n, n_slot)
            if r["kind"] == "s7":
                f = frame_at(s7, box)
            elif r["kind"] == "tears-wide":
                f = frame_at(np.clip(tears.state(j) + 0.5, 0, 255).astype(np.uint8), box)
            else:
                lvl = tears.pool(j) if r["j_out"] < 32763 else 1.0
                src = np.clip(dry + (wet - dry) * lvl + 0.5, 0, 255).astype(np.uint8)
                f = frame_at(src, (box - np.array([ox, oy, ox, oy])) * s)
            raw.update(f.tobytes())
            p.stdin.write(f.tobytes())
    finally:
        p.stdin.close()
        rc = p.wait()
    if rc:
        raise SystemExit(f"{r['id']}: ffmpeg exit {rc}")
    return {"id": r["id"], "file": out.name, "frames": n, "head": HEAD, "slot_frames": n_slot, "tail": TAIL,
            "j_in": r["j_in"], "j_out": r["j_out"], "bytes": out.stat().st_size, "sha256": sha256(out),
            "raw_frames_sha256": raw.hexdigest(),
            "enlargement": round(W / float(min(b0[2] - b0[0], b1[2] - b1[0])), 3)}


def cmd_clips(only):
    tears = Tears()
    s7 = np.clip(paint_s7() + 0.5, 0, 255).astype(np.uint8)
    res = []
    for r in RECIPES:
        if only and r["id"] not in only:
            continue
        res.append(render(r, tears, s7))
        print(json.dumps(res[-1]))
    if not only:
        (HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


def decode(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-pix_fmt", "bgr24", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    size = W * H * 3
    while True:
        raw = p.stdout.read(size)
        if len(raw) < size:
            break
        yield np.frombuffer(raw, np.uint8).reshape(H, W, 3)
    if p.wait():
        raise SystemExit(f"{path}: decode failed")


def luma(f):
    return float((f[::4, ::4].astype(np.float32) * np.array([0.114, 0.587, 0.299], np.float32)).sum(axis=2).mean())


def cmd_checks():
    res = []
    for r in json.loads((HERE / "results.json").read_text(encoding="utf-8")):
        means, prev, repeats = [], None, 0
        for f in decode(HERE / "clips" / r["file"]):
            means.append(luma(f))
            small = f[::8, ::8].astype(np.int16)
            if prev is not None and r["id"] != "THK-F5-K1-kusum-v3" and np.abs(small - prev).max() == 0:
                repeats += 1
            prev = small
        m = np.array(means)
        res.append({"id": r["id"], "decoded_frames": len(means), "repeated_frames": repeats,
                    "mean_luma_first_slot_frame": round(float(m[HEAD]), 2),
                    "mean_luma_last_slot_frame": round(float(m[-TAIL - 1]), 2),
                    "max_luma_step": round(float(np.abs(np.diff(m)).max()), 3)})
        print(json.dumps(res[-1]))
    (HERE / "checks.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "stills":
        cmd_stills()
    elif cmd == "clips":
        cmd_clips(sys.argv[2:])
    elif cmd == "checks":
        cmd_checks()
    else:
        raise SystemExit(__doc__)
