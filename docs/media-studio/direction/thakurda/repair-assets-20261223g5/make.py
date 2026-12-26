#!/usr/bin/env python3
"""Thakurda scene 23, Kusum, batch g5 (23 December 2026): the retest of batch g4. Deterministic; no generation.

    python3 make.py stills     # paints stills/
    python3 make.py clips      # renders clips/ and writes results.json
    python3 make.py checks     # decodes every clip and writes checks.json

Builds on ../repair-assets-20261223g4/make.py (and through it on batches g3, g2 and g). Changed methods here:
  - shots 4 to 6 are an establishing wide and then the detail: the room of shot 4's picked still 50a77cd4 with
    its figure painted out and a small girl drawn lying face down on the bed, her back heaving; batch g4's close
    framing follows as the detail (M-01, M-02);
  - shot 7 is made from the adopted standing drawing cd61f22a (S8's and S9's own), not from the seated still (M-03);
  - shot 14's still with the electric cable and its switch painted out, nothing else;
  - shot 10's tears in S9's opaque blue with one long light each (M-04);
  - the young man's trousers in K2a take S9's cream (M-05).
Earlier batches' files and clips are not touched.
Needs numpy, opencv-python-headless and ffmpeg. Run from this folder; writes only here.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("make_g4", HERE.parent / "repair-assets-20261223g4" / "make.py")
m4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m4)
m3, g2, g = m4.m3, m4.g2, m4.g
T, W, H, FPS = g.T, g.W, g.H, g.FPS
frame_at, check_box, ease, sha256, smooth, load = g.frame_at, g.check_box, g.ease, g.sha256, g.smooth, g.load
lin, SS = g2.lin, g2.SS
luma, soft, stroke, path, candle = m3.luma, m3.soft, m3.stroke, m3.path, m3.candle
u8, glide = m4.u8, m4.glide
HEAD = TAIL = 12
GAIN = m3.GAIN


def save(name, a):
    (HERE / "stills").mkdir(exist_ok=True)
    cv2.imwrite(str(HERE / "stills" / f"{name}.png"), np.clip(np.asarray(a, np.float32) + 0.5, 0, 255).astype(np.uint8))


def write_clip(name, frames):
    """frames yields 1920x1080 uint8 pictures; returns the file's facts."""
    out = HERE / "clips" / f"{name}.mp4"
    out.parent.mkdir(exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-threads", "2",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), str(out)], stdin=subprocess.PIPE)
    raw = hashlib.sha256()
    n = 0
    try:
        for f in frames:
            raw.update(f.tobytes())
            p.stdin.write(f.tobytes())
            n += 1
    finally:
        p.stdin.close()
        rc = p.wait()
    if rc:
        raise SystemExit(f"{name}: ffmpeg exit {rc}")
    return {"id": name, "file": out.name, "frames": n, "head": HEAD, "tail": TAIL, "bytes": out.stat().st_size,
            "sha256": sha256(out), "raw_frames_sha256": raw.hexdigest()}


# ------------------------------------------------------------------ water as cd61f22a draws it: opaque pale blue
WATER = np.array([160.0, 147.0, 127.0], np.float32)      # B, G, R: the body of S9-v3's tears as decoded (R 126, G 144, B 156)
LIGHT = np.array([204.0, 190.0, 168.0], np.float32)      # their light side (R 164, G 183, B 197)


def water5(img, shapes, roi, seed=7, scale=1.0):
    """Tears in the manner of the adopted drawing (M-04): an opaque pale-blue body, broad where it leaves the lid,
    one long light down one side that tapers at both ends, a round drop with one glint, a slightly deeper edge.
    No show-through of skin and no broken light. shapes as in batch g3:
    ("tear", points, width at lid, width of thread, drop radius, part, strength), ("pool", points, depth, strength),
    ("drop", (x, y), radius, strength)."""
    x0, y0, x1, y1 = roi
    h, w = y1 - y0, x1 - x0
    ss = max(1, int(round(SS / scale)))
    rng = np.random.RandomState(seed)
    body = np.zeros((h * ss, w * ss), np.float32)
    glint = np.zeros((h * ss, w * ss), np.float32)
    light = np.zeros((h * ss, w * ss), np.float32)

    def blob(layer, c, rx, ry, v):
        px, py = int(round((c[0] - x0) * ss)), int(round((c[1] - y0) * ss))
        ax, ay = max(1, int(round(rx * ss))), max(1, int(round(ry * ss)))
        xa, ya = max(px - ax - 3, 0), max(py - ay - 3, 0)
        xb, yb = min(px + ax + 4, w * ss), min(py + ay + 4, h * ss)
        if xb <= xa or yb <= ya:
            return
        t = np.zeros((yb - ya, xb - xa), np.uint8)
        cv2.ellipse(t, (px - xa, py - ya), (ax, ay), 0, 0, 360, 255, -1, cv2.LINE_AA)
        sub = layer[ya:yb, xa:xb]
        np.maximum(sub, t.astype(np.float32) / 255 * v, out=sub)

    def drop(c, r, k):
        blob(body, c, r * 0.82, r * 1.1, k)
        blob(body, (c[0], c[1] - r * 0.95), r * 0.5, r * 0.8, k)
        blob(light, (c[0] - r * 0.2, c[1] + r * 0.05), r * 0.38, r * 0.6, k * 0.8)
        blob(glint, (c[0] - r * 0.28, c[1] - r * 0.25), r * 0.2, r * 0.28, k)

    for sh in shapes:
        if sh[0] == "tear":
            _, pts, w_lid, w_thr, r, part, k = sh
            if part <= 0:
                continue
            q, d = path(pts)
            ph = rng.uniform(0, 6.28, 2)
            n = max(2, int(np.searchsorted(d, min(1.0, part))))
            for i in range(n):
                u = d[i] / max(part, 1e-6)
                wd = w_thr + (w_lid - w_thr) * np.exp(-u / 0.2)
                wd *= 1 + 0.06 * np.sin(d[i] * 17 + ph[0])
                wd *= np.clip((1.03 - u) / 0.08, 0.6, 1)
                blob(body, q[i], wd / 2, wd / 2, k)
                if 0.04 < u < 0.86:                                             # one long light, tapered at both ends
                    t = min(u - 0.04, 0.86 - u)
                    wl = wd * 0.17 * min(1.0, t / 0.12 + 0.25)
                    blob(light, (q[i][0] - wd * 0.2, q[i][1]), wl, wl, k)
            drop(q[n - 1], r * min(1.0, 0.5 + 0.7 * part), k)
        elif sh[0] == "pool":
            _, pts, depth, k = sh
            q, d = path(pts, 120)
            for i in range(len(q)):
                dd = depth * np.sin(np.pi * d[i]) ** 0.6
                blob(body, (q[i][0], q[i][1] - dd / 2 + depth * 0.25), max(0.6, dd * 0.7), max(0.5, dd / 2), k)
                if 0.2 < d[i] < 0.62:
                    blob(light, (q[i][0], q[i][1] - dd * 0.45 + depth * 0.25), 0.7, max(0.4, dd * 0.13), k * 0.9)
        else:
            drop(sh[1], sh[2], sh[3])
    area = lambda v: cv2.resize(v, (w, h), interpolation=cv2.INTER_AREA)
    a, gl, li = area(body), area(glint)[..., None], area(light)[..., None]
    li = cv2.GaussianBlur(li[..., 0], (0, 0), 0.6 * scale)[..., None]
    inner = cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), iterations=max(1, int(round(scale))))
    rim = np.clip(a - cv2.GaussianBlur(inner, (0, 0), 0.8 * scale), 0, 1)[..., None]       # the deeper blue edge
    al = a[..., None]
    reg = img[y0:y1, x0:x1]
    out = reg * (1 - 0.96 * al) + WATER * 0.96 * al
    out = out * (1 - 0.34 * rim) + (WATER * 0.72) * 0.34 * rim
    out = out * (1 - 0.85 * li) + LIGHT * 0.85 * li
    out = out * (1 - 0.92 * gl) + 240.0 * 0.92 * gl
    img[y0:y1, x0:x1] = out
    return img


# ------------------------------------------------------------- shot 10: batch g4's four tears in that manner
S10_TEARS = [([(706, 399), (701, 430), (693, 470), (690, 515), (697, 560), (707, 592)], 26.0, 12.0, 11.5),      # her right eye
             ([(1032, 486), (1029, 520), (1034, 560), (1043, 600), (1049, 640)], 24.0, 11.5, 11.0),             # her left eye
             ([(772, 400), (775, 432), (781, 470), (789, 506), (795, 532)], 18.0, 9.0, 9.5),                    # her right eye, by the nose
             ([(966, 460), (961, 494), (955, 530), (951, 562)], 16.0, 8.0, 8.5)]                                # her left eye, by the nose


def s10_state(base, j):
    shapes = [("pool", p, 10.0, 1.0) for p in m3.S10_POOL]
    shapes += [("tear", t[0], t[1], t[2], t[3], 1.0, 1.0) for t in S10_TEARS]
    for i, t0, t1 in m3.S10_FALLS:
        if t0 < j < t1:
            u = lin(j, t0, t1)
            q, d = path(S10_TEARS[i][0])
            pt = q[int(np.searchsorted(d, min(0.97, 0.03 + 0.94 * u * u * (3 - 2 * u))))]
            shapes.append(("drop", tuple(pt), S10_TEARS[i][3] * 0.85, min(1.0, u / 0.15, (1 - u) / 0.12 + 0.4)))
    return water5(base.copy(), shapes, (600, 340, 1140, 690), seed=10)


# ---------------------------------------------------------- K2a: the young man's trousers in S9's cream as well
LEGS_BOX = (1052, 466, 1122, 618)                # x0, y0, x1, y1 round his trousers in d3ba000d


def k2_base():
    """Batch g4's picture (cream kurta) with the dark green trousers turned to the same cream, in shade (M-05).
    Only the cloth: the mask is the green itself inside the box, so the outlines, his shoes, the door and the dark
    behind him keep their tone. The folds are the picture's own shading, spread over a lighter range."""
    f, info = m4.k2_base()
    x0, y0, x1, y1 = LEGS_BOX
    lab = cv2.cvtColor((f[y0:y1, x0:x1] / 255).astype(np.float32), cv2.COLOR_BGR2Lab)
    L, a = lab[..., 0], cv2.GaussianBlur(lab[..., 1], (0, 0), 0.5)
    green = (a < -1.5) & (L > 1.5) & (L < 16)                      # the cloth is green (a -2 to -6); all round it a is 0 or more
    green = cv2.morphologyEx(green.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(green)
    green = np.isin(lbl, [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 150])
    green = cv2.morphologyEx(green.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    green = cv2.GaussianBlur(green.astype(np.float32), (0, 0), 1.2) > 0.5          # an even edge
    m = soft(green, 0.7)
    lab[..., 0] = L * (1 - m) + np.clip(25.0 + (L - 5.5) * 2.4, 12, 40) * m
    lab[..., 1] = lab[..., 1] * (1 - m) + info["cream_lab_a"] * m
    lab[..., 2] = lab[..., 2] * (1 - m) + info["cream_lab_b"] * 0.8 * m
    f[y0:y1, x0:x1] = cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_Lab2BGR) * 255
    info = dict(info, trouser_pixels=int(green.sum()))
    return f, info


# ------------------------------------------------------------- shot 14: the electric cable and its switch, out
S14_REL, S14_SHA = "stills/stills-ed96d9b7-c4of4/f01s023-14--c1.png", "5c0e50e43de4f2f93db12db4f06342de1c631a1c1916b0bf25506790f92a5ce4"
CABLE_ROWS = [(20, 134, 818, 842), (222, 300, 820, 837), (300, 440, 814, 842)]      # y0, y1, x0, x1: where the cable shows (behind her hair between)
SWITCH = (810, 436, 844, 492)                    # x0, y0, x1, y1


def s14_mask(P):
    """The cable (a grey line on brown wood: low chroma, middling light) and the switch box, and nothing else.
    Her hair is black, the wood is strongly coloured, so neither is taken. Rows 134 to 221 are left alone: the
    cable is behind her hair there."""
    lab = cv2.cvtColor((P / 255).astype(np.float32), cv2.COLOR_BGR2Lab)
    L, ch = lab[..., 0], np.hypot(lab[..., 1], lab[..., 2])
    grey = (ch < 15) & (L > 9) & (L < 45)
    m = np.zeros(P.shape[:2], bool)
    for y0, y1, x0, x1 in CABLE_ROWS:
        m[y0:y1, x0:x1] = grey[y0:y1, x0:x1]
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(lbl, [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 25])
    grow = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    ok = np.zeros_like(m)
    for y0, y1, x0, x1 in CABLE_ROWS:
        ok[y0:y1, x0 - 3:x1 + 2] = True
    m = grow & ok & (L > 5)                                   # its dark edge too, but never black hair
    x0, y0, x1, y1 = SWITCH
    box = np.zeros_like(m)
    box[y0:y1, x0:x1] = (ch[y0:y1, x0:x1] < 16)
    box = cv2.dilate(cv2.morphologyEx(box.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), np.ones((5, 5), np.uint8)) > 0
    return m | box


PIC_Y0, PIC_Y1 = 24, 730                                   # the drawing inside its white border
STRIPS = [(22, 116, 813, 817), (290, 308, 813, 817), (308, 497, 802, 806)]      # y0, y1 and the clear wood columns left of the cable there
STRIP_X1 = 857                                             # the upright's edge line is at 858


def _shift_fill(P, out, y0, y1, c0, c1):
    """Rows y0..y1: the wood from just left of the cable is carried to the upright along the slats. The slats
    are not level, so the left column's profile slides down or up by the offset that lines its slat edges up with
    the ones at the upright; the slow difference of light between the two ends is kept."""
    pad = 24
    rows = np.clip(np.arange(y0 - pad, y1 + pad), PIC_Y0, PIC_Y1)                    # never the white border
    Lp = P[rows, c0:c1].astype(np.float32).mean(axis=1)                              # left profile
    Rp = P[rows, STRIP_X1 - 4:STRIP_X1 - 1].astype(np.float32).mean(axis=1)
    gl, gr = np.gradient(Lp.mean(axis=1)), np.gradient(Rp.mean(axis=1))
    n = len(gl)
    D = np.zeros(n, np.float32)
    for i in range(n):
        a, b = max(0, i - 16), min(n, i + 17)
        best, arg = -1e9, 0
        for d in range(-7, 8):
            if a + d < 0 or b + d > n:
                continue
            sc = float((gl[a:b] * gr[a + d:b + d]).sum()) - 0.02 * abs(d)
            if sc > best:
                best, arg = sc, d
        D[i] = arg
    D = cv2.GaussianBlur(D.reshape(-1, 1), (1, 0), sigmaX=0.01, sigmaY=9).ravel()
    ys = np.arange(n, dtype=np.float32)
    span = float(STRIP_X1 - 2 - c1)
    low = lambda v: cv2.GaussianBlur(v.reshape(-1, 1, 3), (1, 0), sigmaX=0.01, sigmaY=14).reshape(-1, 3)
    for x in range(c1, STRIP_X1):
        t = min(1.0, (x - c1) / span)
        src = ys - D * t                                       # row of the left profile that reaches (y, x)
        col = np.stack([np.interp(src, ys, Lp[:, k]) for k in range(3)], axis=1)
        end = np.stack([np.interp(ys - D, ys, Lp[:, k]) for k in range(3)], axis=1)
        col = col + t * (low(Rp) - low(end))
        out[y0:y1, x] = col[pad:pad + y1 - y0]


def s14_painted():
    """Shot 14's picked still with the electric cable, its switch and the shadow they throw painted out. Where the
    wood is clear on both sides (above her hair and below her chin) the strip from the cable to the upright is
    redrawn from the wood beside it; between, where the cable runs between her face and her hair, only the cable's
    own pixels are filled from their neighbours. Returns the picture and the mask of what changed."""
    P = load(S14_REL, S14_SHA)
    out = P.astype(np.float32).copy()
    m = s14_mask(P)
    for y0, y1, c0, c1 in STRIPS:
        _shift_fill(P, out, y0, y1, c0, c1)
        m[y0:y1] = False
    if m.any():                                                # the short lengths by her hair and face
        lab = cv2.cvtColor((P / 255).astype(np.float32), cv2.COLOR_BGR2Lab)
        wood = (np.hypot(lab[..., 1], lab[..., 2]) > 20) & (lab[..., 0] > 10) & (lab[..., 0] < 50) & ~m
        fill = out.copy()
        for y in np.where(m.any(axis=1))[0]:
            xs = np.where(m[y])[0]
            far = P[y, STRIP_X1 - 4:STRIP_X1 - 1].astype(np.float32).mean(axis=0)      # the same slat, at the upright
            for run in np.split(xs, np.where(np.diff(xs) > 1)[0] + 1):
                rt, lf = np.arange(run[-1] + 3, run[-1] + 6), np.arange(run[0] - 5, run[0] - 2)
                r_ok, l_ok = wood[y, rt].all(), wood[y, lf].all()
                if r_ok and l_ok:
                    t = ((run - run[0] + 1) / float(len(run) + 1))[:, None]
                    fill[y, run] = out[y, lf].mean(axis=0) * (1 - t) + out[y, rt].mean(axis=0) * t
                else:
                    fill[y, run] = out[y, rt].mean(axis=0) if r_ok else out[y, lf].mean(axis=0) if l_ok else far
        sm = cv2.GaussianBlur(fill, (0, 0), sigmaX=0.7, sigmaY=1.0)
        a = soft(m, 1.0)[..., None]
        out = out * (1 - a) + sm * a
    # the picture's fine grain, so the redrawn wood is not smoother than the wood beside it
    rng = np.random.RandomState(14)
    grain = cv2.GaussianBlur(rng.normal(0, 1.0, P.shape[:2]).astype(np.float32), (0, 0), 0.7)[..., None]
    changed = np.abs(out - P).max(axis=2) > 0.5
    out = np.where(changed[..., None], out + grain * 0.6, P.astype(np.float32))
    return out, changed


S14_IN, S14_OUT = 33161, 33298                   # the plan's slot (46.282 to 52.024 s of the scene)
S14_Z0, S14_ZOOM, S14_BASE = 1.17, -0.05, 1.03   # the plan's camera: pull_out, zoom0 1.17, zoom -0.05, ease both; overscan 1.03


def s14_cover(pic):
    """The film's own framing of a still: scaled to cover 1920x1080 and cropped about the centre."""
    s = max(W / pic.shape[1], H / pic.shape[0])
    r = cv2.resize(np.clip(pic, 0, 255).astype(np.float32), (round(pic.shape[1] * s), round(pic.shape[0] * s)), interpolation=cv2.INTER_LANCZOS4)
    y0, x0 = (r.shape[0] - H) // 2, (r.shape[1] - W) // 2
    return r[y0:y0 + H, x0:x0 + W]


def s14_frame(cov, j):
    """Frame j of the plan's pull-out as one flat layer (the far layer's scale). The film's clip moved the near
    layer 1.2 times as much from a depth map that is not on this machine; that parallax is not reproduced."""
    n = S14_OUT - S14_IN + 1
    e = ease("both", float(np.clip((j - S14_IN) / (n - 1), 0, 1)))
    z = S14_BASE * S14_Z0 * (1 + S14_ZOOM * e)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return cv2.remap(cov, (xx - W / 2) / z + W / 2, (yy - H / 2) / z + H / 2, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)


def s14_frames():
    cov = s14_cover(s14_painted()[0])
    for j in range(S14_IN - HEAD, S14_OUT + TAIL + 1):
        yield u8(s14_frame(cov, j))


# ------------------------------------------------- shots 4 to 6: the room, the bed, and a girl lying face down on it
S4_REL, S4_SHA = "stills/stills-ed96d9b7-c4of4/f01s023-4--c1.png", "50a77cd4b4157393c5af3038645f6fabb43b27c1b759bc7d875e7779691eac0f"
S4_BOX = (486, 398, 950, 614)                    # x0, y0, x1, y1 round the figure that lies on her back in the still
WALL, BOARD, RAIL = (50.0, 90.0, 125.0), (23.0, 40.0, 57.0), (60.0, 120.0, 190.0)      # B, G, R as the still has them
CREAM_LIT, CREAM_SHADE, CREAM_DROP = (134.0, 200.0, 235.0), (84.0, 130.0, 164.0), (86.0, 126.0, 158.0)


def s4_plate():
    """Shot 4's picked still with its figure taken out: the wall, the head rail, the dark board and the bed's
    cloth are continued across where she lay, in the still's own flat colours. Returns the picture and the mask."""
    P = load(S4_REL, S4_SHA).astype(np.float32)
    x0, y0, x1, y1 = S4_BOX
    reg = P[y0:y1, x0:x1]
    lab = cv2.cvtColor((reg / 255).astype(np.float32), cv2.COLOR_BGR2Lab)
    refs = np.array([cv2.cvtColor(np.array([[c]], np.float32) / 255, cv2.COLOR_BGR2Lab)[0, 0]
                     for c in (WALL, BOARD, CREAM_LIT, CREAM_SHADE, CREAM_DROP)])
    dist = np.min(np.linalg.norm(lab[:, :, None, :] - refs[None, None], axis=3), axis=2)
    fig = dist > 9.0
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    y_r = 436.0 - (xx - 482.0) * (9.0 / 463.0)                       # the rail's lit top edge
    fig &= ~((yy > y_r - 6) & (yy < y_r + 6) & (xx < 742))             # the rail itself, where it shows
    fig &= ~((xx > 938) & (yy < 500))                                  # the right-hand post
    fig = cv2.dilate(fig.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(fig.astype(np.uint8))
    fig = lbl == (1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA])))     # the figure is the one large piece
    fig = cv2.dilate(fig.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    y_m = 499.0                                                        # where the cloth meets the board
    y_s = 530.0 + (xx - 500.0) * (18.0 / 450.0)                        # the shaded strip by the board ends here
    y_f = 596.0 + (xx - 480.0) * (28.0 / 470.0)                        # the bed's front edge
    new = np.empty_like(reg)
    new[:] = WALL
    step = lambda edge, w=0.8: np.clip((yy - edge) / w + 0.5, 0, 1)[..., None]
    for edge, col in ((y_r - 2.5, RAIL), (y_r + 3.5, BOARD), (y_m + 1.0, CREAM_SHADE), (y_s, CREAM_LIT), (y_f, CREAM_DROP)):
        a = step(edge, 2.5 if col is CREAM_LIT else 0.8)
        new = new * (1 - a) + np.array(col, np.float32) * a
    line = np.exp(-((yy - (y_m - 1.0)) / 1.6) ** 2)[..., None]         # the dark line under the board
    new = new * (1 - 0.75 * line) + np.array((12.0, 20.0, 26.0), np.float32) * 0.75 * line
    a = soft(fig, 1.2)[..., None]
    out = P.copy()
    out[y0:y1, x0:x1] = reg * (1 - a) + new * a
    m = np.zeros(P.shape[:2], bool)
    m[y0:y1, x0:x1] = fig
    return out, m


def _rgb(r, g, b):
    return np.array([b, g, r], np.float32)


SARI, SARI_SHADE, SARI_LIGHT = _rgb(24, 78, 106), _rgb(13, 52, 76), _rgb(40, 102, 130)
BLOUSE, TRIM = _rgb(18, 64, 92), _rgb(196, 184, 150)
SKIN, SKIN_SHADE, SOLE = _rgb(146, 82, 54), _rgb(112, 60, 40), _rgb(168, 104, 80)
HAIR, HAIR_LIGHT, INK, TIE = _rgb(12, 13, 16), _rgb(44, 50, 62), _rgb(14, 16, 18), _rgb(72, 36, 18)
FIG_ROI = (480, 440, 1064, 640)                  # the part of the still the figure is drawn in
PIVOT_X = 780.0                                  # her waist: what is left of it rises when she pushes herself up


class Pen:
    """Draws flat antialiased shapes on a part of the still enlarged k times. Points are given in still pixels."""

    def __init__(self, canvas, k, ox, oy, heave=0.0, lift=0.0):
        self.c, self.k, self.ox, self.oy, self.h, self.lift = canvas, float(k), ox, oy, heave, lift
        self.ss = 2

    def pose(self, pts, top=1.0, upper=1.0):
        """Her breath and her rising, applied to points of her upper body. top: 1 on the far (upper) contour of her
        back, less nearer the mat; upper: 0 for what stays on the bed (her hand on the edge, her far arm)."""
        p = np.array(pts, np.float32).reshape(-1, 2).copy()
        amp = 7.5 * np.exp(-((p[:, 0] - 690.0) / 75.0) ** 2) + 2.0 * np.exp(-((p[:, 0] - 610.0) / 40.0) ** 2)
        p[:, 1] -= self.h * amp * top * upper
        p[:, 1] -= np.tan(np.radians(7.0 * self.lift)) * np.clip(PIVOT_X - p[:, 0], 0, None) * upper
        p[:, 0] += 0.12 * np.tan(np.radians(7.0 * self.lift)) * np.clip(PIVOT_X - p[:, 0], 0, None) * upper
        return p

    def _alpha(self, rings):
        h, w = self.c.shape[:2]
        s = self.ss
        m = np.zeros((h * s, w * s), np.uint8)
        for r in rings:
            q = (np.asarray(r, np.float32) - (self.ox, self.oy)) * self.k * s
            cv2.fillPoly(m, [np.round(q * 16).astype(np.int32)], 255, cv2.LINE_AA, shift=4)
        return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255

    def fill(self, pts, col, a=1.0, closed_curve=True, blur=0.0):
        ring = path(list(pts) + [pts[0]], 40 * len(pts))[0] if closed_curve else np.array(pts, np.float32)
        al = self._alpha([ring]) * a
        if blur:
            al = cv2.GaussianBlur(al[..., 0], (0, 0), blur * self.k)[..., None]
        self.c[:] = self.c * (1 - al) + col * al
        return al

    def line(self, pts, width, col, a=1.0, n=None):
        """A stroke through the points; width is one number or (start, middle, end)."""
        q, d = path(pts, n or 30 * len(pts))
        wd = np.interp(d, [0, 0.5, 1.0], width) if isinstance(width, (tuple, list)) else np.full(len(q), float(width))
        g_ = np.gradient(q, axis=0)
        nrm = np.stack([-g_[:, 1], g_[:, 0]], axis=1) / np.maximum(np.hypot(g_[:, 0], g_[:, 1]), 1e-6)[:, None]
        ring = np.concatenate([q + nrm * wd[:, None] / 2, (q - nrm * wd[:, None] / 2)[::-1]])
        al = self._alpha([ring]) * a
        self.c[:] = self.c * (1 - al) + col * al

    def ellipse(self, c, rx, ry, col, ang=0.0, a=1.0):
        t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        ring = np.stack([c[0] + rx * np.cos(t) * ca - ry * np.sin(t) * sa, c[1] + rx * np.cos(t) * sa + ry * np.sin(t) * ca], axis=1)
        al = self._alpha([ring]) * a
        self.c[:] = self.c * (1 - al) + col * al


BACK_TOP = [(630, 506), (662, 481), (702, 484), (760, 499), (838, 470), (896, 484), (946, 497), (986, 504), (1016, 512)]    # nape to hem, far side
BACK_NEAR = [(1019, 538), (986, 546), (940, 553), (890, 563), (840, 569), (766, 556), (714, 561), (670, 557), (644, 541), (626, 522)]   # hem to nape, near side


def s4_figure(canvas, k, ox, oy, heave=0.0, lift=0.0):
    """The girl lying face down along the bed, her head to the left and turned from us into her far arm, her near
    arm out to the bed's edge with the plait fallen forward beside it onto the hand (the hand and plait of the
    close shot), in the blouse and sari of the adopted drawings, her waist bare between them. heave lifts her back
    as she sobs; lift raises her head and shoulders as she starts to get up. Flat colour and dark line, as the
    still is drawn."""
    p = Pen(canvas, k, ox, oy, heave, lift)
    lw = 2.2
    # her shadow on the cloth, thrown toward us and to the right by the window's light
    p.fill([(606, 562), (700, 574), (860, 584), (1016, 562), (1040, 546), (1000, 530), (700, 535), (610, 535)], CREAM_SHADE_BGR, a=0.7, blur=3.0)
    # far arm: the forearm her forehead lies on, beyond her head
    far = p.pose([(580, 500), (548, 497), (526, 504), (520, 515), (538, 523), (580, 524)], upper=0.0)
    p.fill((far - far.mean(axis=0)) * 1.12 + far.mean(axis=0), INK)
    p.fill(far, SKIN_SHADE)
    # her feet, soles up, toes on the mat
    for (ax, ay), (tx, ty) in (((1012, 520), (1044, 524)), ((1016, 533), (1050, 540))):
        p.line([(ax, ay), ((ax + tx) / 2, (ay + ty) / 2 - 1.5), (tx, ty)], (13 + 2 * lw, 15 + 2 * lw, 11 + 2 * lw), INK)
        p.line([(ax, ay), ((ax + tx) / 2, (ay + ty) / 2 - 1.5), (tx, ty)], (13, 15, 11), SOLE)
        p.line([(tx - 4, ty - 5), (tx - 2.5, ty), (tx - 4, ty + 5)], 1.1, INK, a=0.7)
    # the body: one long shape, shoulders, waist, hip, legs
    top = p.pose(BACK_TOP, top=1.0)
    near = p.pose(BACK_NEAR, top=0.2)
    body = np.concatenate([top, near])
    al = p._alpha([path(list(body) + [body[0]], 500)[0]])
    d = int(2 * lw * k) | 1
    grow = cv2.dilate(al[..., 0], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d)))[..., None]
    canvas[:] = canvas * (1 - grow) + INK * grow
    canvas[:] = canvas * (1 - al) + SARI * al

    def inside(pts, col, a=1.0, blur=0.0, curve=True):
        m = p._alpha([path(list(pts) + [pts[0]], 300)[0] if curve else np.array(pts, np.float32)]) * a
        if blur:
            m = cv2.GaussianBlur(m[..., 0], (0, 0), blur * k)[..., None]
        m = m * al
        canvas[:] = canvas * (1 - m) + col * m

    # shade on the side that lies on the mat, light on the top of her hip and shoulders
    inside(np.concatenate([near[:-1], p.pose([(650, 545), (714, 549), (766, 545), (840, 556), (890, 551), (940, 542), (1000, 534)], top=0.3)[::-1]]), SARI_SHADE, 0.85, 1.2)
    inside(np.concatenate([top[3:8], p.pose([(984, 509), (946, 503), (896, 491), (838, 479), (775, 500)], top=0.9)]), SARI_LIGHT, 0.7, 1.0)
    # the blouse on her shoulders and the bare waist below it
    bl = np.concatenate([p.pose([(630, 506), (662, 481), (702, 484), (742, 494)], top=1.0), p.pose([(748, 520), (744, 558), (714, 561), (670, 557), (644, 541), (626, 522)], top=0.3)])
    inside(bl, BLOUSE, 1.0, curve=False)
    inside(np.concatenate([p.pose([(666, 483), (702, 486), (736, 494)], top=1.0), p.pose([(738, 500), (702, 493), (668, 491)], top=0.95)]), SARI_LIGHT, 0.55, 0.8, curve=False)
    waist = np.concatenate([p.pose([(742, 494), (780, 494)], top=1.0), p.pose([(790, 522), (784, 558), (744, 558), (749, 522)], top=0.3)])
    inside(waist, SKIN, 1.0, curve=False)
    inside(np.concatenate([p.pose([(749, 528)], top=0.3), p.pose([(784, 558), (744, 558)], top=0.2)]), SKIN_SHADE, 0.8, 1.0, curve=False)
    p.line(p.pose([(742, 493), (750, 522), (744, 559)], top=0.5), 1.6, INK, a=0.9)
    p.line(p.pose([(781, 493), (791, 522), (785, 559)], top=0.5), 1.8, INK, a=0.9)
    # the pallu: the sari's end brought up across her back to the far shoulder
    pal = np.concatenate([p.pose([(672, 482), (700, 484)], top=1.0), p.pose([(742, 512), (786, 558), (742, 559), (700, 520)], top=0.4)])
    inside(pal, SARI, 1.0, curve=False)
    p.line(p.pose([(700, 484), (742, 512), (786, 558)], top=0.5), 1.6, INK, a=0.9)
    p.line(p.pose([(672, 482), (700, 520), (742, 559)], top=0.5), 1.6, INK, a=0.9)
    p.line(p.pose([(686, 492), (716, 524), (758, 556)], top=0.5), (0.5, 1.1, 0.5), INK, a=0.6)
    # folds of the sari over her hip and down her legs, and the line between her legs
    for pts, wd in (([(800, 488), (812, 524), (802, 560)], (0.8, 1.7, 0.8)),
                    ([(848, 474), (872, 512), (866, 564)], (0.8, 1.7, 0.8)),
                    ([(868, 520), (940, 524), (1012, 524)], (1.4, 1.5, 0.8)),          # between her legs
                    ([(908, 489), (930, 506), (932, 521)], (0.6, 1.3, 0.6)),
                    ([(956, 500), (972, 512), (972, 524)], (0.6, 1.2, 0.6)),
                    ([(926, 530), (944, 540), (942, 552)], (0.6, 1.2, 0.6)),
                    ([(1004, 512), (1010, 526), (1008, 540)], (1.0, 1.6, 1.0))):       # the hem
        p.line(p.pose(pts, top=0.6), wd, INK, a=0.85)
    # the nape of her neck
    neck = p.pose([(620, 500), (636, 499), (643, 514), (634, 527), (620, 523)], top=0.6)
    p.fill(neck, SKIN_SHADE)
    p.line([neck[1], neck[2], neck[3]], 1.4, INK, a=0.8)
    # her head, turned away: the back of it, the hair drawn to the plait at the nape
    hc = p.pose([(590, 514)], top=0.3)[0] + np.array([0.0, 1.2 * heave])               # it presses down as her back lifts
    p.ellipse(hc, 36 + lw, 29 + lw, INK, ang=-8)
    p.ellipse(hc, 36, 29, HAIR, ang=-8)
    for dy, wd in ((-16, 1.5), (-6, 1.7), (5, 1.5), (15, 1.2)):
        p.line([(hc[0] - 25, hc[1] + dy * 0.95), (hc[0] + 4, hc[1] + dy * 0.8 - 2), (hc[0] + 33, hc[1] + dy * 0.25 - 3)], (0.4, wd, 0.4), HAIR_LIGHT, a=0.75)
    # near arm: sleeve, bare arm bent with the elbow out to the left, forearm to the hand on the bed's edge
    sh0 = p.pose([(660, 546)], top=0.5)[0]
    sl = p.pose([(630, 561)], top=0.3)[0]
    el = p.pose([(600, 574)], top=0.1)[0] + np.array([0.0, -6.0 * lift])
    hand = np.array([634.0, 601.0])
    edge = 596.0 + (hand[0] - 480.0) * (28.0 / 470.0)
    fore = [el, (el + hand) / 2 + (-1.5, 1.0), hand + (-1, -4)]
    upper_arm = [sh0, (sh0 + el) / 2 + (0, 1.5), el]
    p.line(fore, (15 + 2 * lw, 13 + 2 * lw, 11 + 2 * lw), INK)
    p.line(upper_arm, (19 + 2 * lw, 17 + 2 * lw, 15 + 2 * lw), INK)
    p.line(fore, (15, 13, 11), SKIN)
    p.line(upper_arm, (19, 17, 15), SKIN)
    p.line([sh0, (sh0 + sl) / 2 + (0, 1.0), sl], (20, 19.5, 19), BLOUSE)
    tdir = (sl - sh0) / max(np.hypot(*(sl - sh0)), 1e-6)
    tn = np.array([-tdir[1], tdir[0]])
    p.line([sl - tn * 9.5, sl, sl + tn * 9.5], 3.0, TRIM)
    p.line([sl - tn * 9.5 + tdir * 2.2, sl + tdir * 2.2, sl + tn * 9.5 + tdir * 2.2], 1.1, INK, a=0.8)
    # the hand: knuckles on the edge, fingers over it, the cloth pulled into creases
    hx = hand[0]
    p.fill([(hx - 11, edge - 9), (hx + 8, edge - 10), (hx + 13, edge + 1), (hx + 10, edge + 12), (hx - 9, edge + 13), (hx - 14, edge + 2)], INK)
    p.fill([(hx - 9, edge - 7), (hx + 7, edge - 8), (hx + 11, edge + 1), (hx + 8, edge + 10), (hx - 8, edge + 11), (hx - 12, edge + 2)], SKIN)
    for fx in (hx - 5.5, hx, hx + 5.5):
        p.line([(fx, edge + 1), (fx - 0.3, edge + 6), (fx - 0.6, edge + 10.5)], 1.1, INK, a=0.8)
    for pts in ([(hx - 15, edge + 6), (hx - 32, edge + 17), (hx - 44, edge + 32)], [(hx + 14, edge + 6), (hx + 32, edge + 19), (hx + 40, edge + 34)], [(hx, edge + 15), (hx + 1, edge + 27), (hx - 2, edge + 40)]):
        p.line(pts, (1.6, 1.3, 0.4), INK, a=0.55)
    # the plait: from the nape, over her shoulder, down onto the mat and across her wrist to the hand
    pl = [p.pose([(631, 512)], top=0.6)[0], p.pose([(647, 532)], top=0.4)[0], p.pose([(654, 556)], top=0.15)[0], np.array([649.0, 580.0]), np.array([641.0, edge - 3.0])]
    q, dd = path(pl, 200)
    p.line(pl, (13 + 2 * lw, 12 + 2 * lw, 9 + 2 * lw), INK)
    p.line(pl, (13, 12, 9), HAIR)
    for u in np.arange(0.07, 0.9, 0.09):                                               # the turns of the braid
        i = int(np.searchsorted(dd, u))
        c, t = q[i], q[min(i + 3, len(q) - 1)] - q[max(i - 3, 0)]
        t = t / max(np.hypot(*t), 1e-6)
        nrm = np.array([-t[1], t[0]])
        wdt = 6.2 - 2.0 * u
        p.line([c - nrm * wdt * 0.8 - t * 3.0, c + t * 1.0, c + nrm * wdt * 0.8 - t * 3.0], (0.4, 1.5, 0.4), HAIR_LIGHT, a=0.85)
    tie = q[int(np.searchsorted(dd, 0.93))]
    p.line([tie + (-5.5, -0.5), tie, tie + (5.5, 0.5)], 3.8, TIE)
    p.fill([(637, edge - 2), (646, edge - 2), (646, edge + 9), (641, edge + 20), (638, edge + 9)], HAIR)        # the tuft over the edge
    return canvas


CREAM_SHADE_BGR = np.array(CREAM_SHADE, np.float32)
S4_IN, S4_OUT = 32325, 32388                     # shot 4's slot in cut j (plan 11.465 to 14.138 s of the scene)
S5_IN, S5_CUT, S6_IN, S6_OUT = 32389, 32449, 32511, 32598      # shot 5's slot opens; the detail opens; shot 6 as the cut has it
WIDE_GAIN = np.array([0.47, 0.58, 0.61], np.float32)           # B, G, R: the still is far brighter than the shots it now sits between
WIDE_A, WIDE_C = [96.0, 54.0, 1248.0, 702.0], [370.0, 284.0, 1210.0, 756.5]      # from the doorway, to the bed
PRE_SOBS = [(-72, 0.9, 18), (-50, 1.0, 18), (-31, 0.7, 13), (-14, 0.95, 17)]     # under shot 4, before batch g4's clock starts
LIFT_T = (32574, 32602)                          # she starts to push herself up; the cut to her standing comes on the move


def sob5(j):
    """Batch g4's sob clock (so the wide and the close shot breathe together), with four sobs before it."""
    k = j - S5_IN
    v = 0.0
    for k0, a, n in PRE_SOBS:
        q = (k - k0) / float(n)
        if 0 <= q <= 1:
            up = smooth(min(1.0, q / 0.24))
            v += a * (up * max(0.0, 1 - max(0.0, q - 0.24) / 0.76) ** 1.5 + 0.2 * np.exp(-((q - 0.56) / 0.07) ** 2))
    return float(min(1.0, v + m4.sob(j)))


def wide_box(j):
    t = (j - (S4_IN - HEAD)) / float(S6_OUT + TAIL - (S4_IN - HEAD))
    a, c = np.array(WIDE_A), np.array(WIDE_C)
    return a + (c - a) * ease("both", min(1.0, max(0.0, t)))


def wide_big():
    """The emptied room enlarged twice, once."""
    return g2.enlarge(s4_plate()[0], 2, crisp=3)


def wide_at(big, j, k=2):
    """The wide at cut-j frame j: the figure drawn on the enlarged room, then the frame cut out of it."""
    x0, y0, x1, y1 = FIG_ROI
    roi = big[y0 * k:y1 * k, x0 * k:x1 * k].copy()
    s4_figure(roi, k, x0, y0, heave=sob5(j), lift=smooth(lin(j, *LIFT_T)))
    keep = big[y0 * k:y1 * k, x0 * k:x1 * k].copy()
    big[y0 * k:y1 * k, x0 * k:x1 * k] = roi
    b = wide_box(j) * k
    sx, sy = (b[2] - b[0]) / W, (b[3] - b[1]) / H
    M = np.array([[sx, 0, b[0] + (sx - 1) / 2], [0, sy, b[1] + (sy - 1) / 2]], np.float32)
    out = cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    big[y0 * k:y1 * k, x0 * k:x1 * k] = keep
    return out * WIDE_GAIN


def wide_frames(big, j_in, j_out):
    for j in range(j_in - HEAD, j_out + TAIL + 1):
        yield u8(wide_at(big, j))


DETAIL_DIM = 0.90                                # the close shot a little under batch g4's level, to sit with the wide


def detail_frames(j_in, j_out):
    """Batch g4's close framing (her hand on the mat's edge, the plait over it, her heaving back), on its own
    clock and glide, as the detail after the wide."""
    big, k = m4.s56_big(m4.s56_layers())
    ox, oy = m4.S56_O
    for j in range(j_in - HEAD, j_out + TAIL + 1):
        pic = m4.s56_at(big, j, k, ox, oy) * DETAIL_DIM
        yield frame_at(u8(pic), (m4.s56_box(j) - np.array([ox, oy, ox, oy])) * k)


# ------------------------------------------------------------- shot 7: on her feet, from the standing drawing
S7_IN, S7_OUT = 32599, 32665
S7_A, S7_C = [110.0, 60.0, 1234.0, 692.25], [40.0, 22.5, 1304.0, 733.5]
S7_RISE = 40                                     # frames in which the camera comes up with her and settles


def s7_box(j):
    """The camera rises with her as she stands (fast, then settling), and widens to the doorway behind her."""
    t = min(1.0, max(0.0, (j - S7_IN) / float(S7_RISE)))
    e = 0.94 * (1 - (1 - t) ** 3) + 0.06 * lin(j, S7_IN, S7_OUT + TAIL)
    a, c = np.array(S7_A), np.array(S7_C)
    return a + (c - a) * e


def s7_frames():
    """The adopted standing drawing cd61f22a (shot 8's and shot 9's own) in the state batch g3 gave shot 8's first
    frame: brows down, water standing at both lids, one short tear. No part of the seated still is used."""
    face = m3.Face3()
    for b in (S7_A, S7_C):
        check_box(np.array(b), (1344, 768), (0, 767), "S7")
    for j in range(S7_IN - HEAD, S7_OUT + TAIL + 1):
        yield frame_at(u8(face.s8(j)), s7_box(j))


def s10_frames():
    base = m3.s10_base()
    for j in range(m4.S10_IN - HEAD, m4.S10_OUT + TAIL + 1):
        yield frame_at(u8(s10_state(base, j)), glide(m4.S10_A, m4.S10_C, j, m4.S10_IN, m4.S10_OUT))


def k2_frames():
    """Batch g4's shot (same glide, same candle) from the picture with the cream trousers as well."""
    base, _ = k2_base()
    k = W / (m4.K2_C[2] - m4.K2_C[0])
    ox, oy, ex, ey = 194, 0, 1344, 650
    big = g2.enlarge(base[oy:ey, ox:ex] * 0.93, k, 3)
    yy, xx = np.mgrid[oy:ey, ox:ex].astype(np.float32)
    for j in range(m4.K2_IN - HEAD, m4.K2_OUT + TAIL + 1):
        fld = candle(xx, yy, j, (292.0, 420.0), (170.0, 150.0), 0.06)
        if fld.ndim == 3:
            fld = fld[..., 0]
        fld = cv2.resize(fld, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_LINEAR)[..., None]
        yield frame_at(u8(big * fld), (glide(m4.K2_A, m4.K2_C, j, m4.K2_IN, m4.K2_OUT) - np.array([ox, oy, ox, oy])) * k)


WORDS = {"THK-F5-S4-kusum-wide-v1": "হঠাৎ দেখি, একটি বালিকা",
         "THK-F5-S5a-kusum-wide-v1": "তক্তপোষের উপর উপুড় হইয়া পড়িয়া",
         "THK-F5-S5b-kusum-detail-v2": "ফুলিয়া ফুলিয়া কাঁদিতেছে।",
         "THK-F5-S6-kusum-wide-v1": "আমাকে হঠাৎ ঘরে প্রবেশ করিয়া হাসিতে দেখিয়া সে",
         "THK-F5-S7-kusum-v5": "তৎক্ষণাৎ তক্তা ছাড়িয়া দাঁড়াইল—",
         "THK-F5-S10-kusum-eyes-v8": "সুতীক্ষ্ণ বিদ্যুৎ বর্ষণ করিয়া কহিল—",
         "THK-F5-K2a-kusum-over-v7": "কেন তোমরা তাঁকে ঠকাতে এসেচ—",
         "THK-F5-S14-kusum-nocable-v1": "কাপড় দিয়া কঁদিয়া উঠিল।"}
WIDE_SLOTS = {"THK-F5-S4-kusum-wide-v1": (S4_IN, S4_OUT), "THK-F5-S5a-kusum-wide-v1": (S5_IN, S5_CUT - 1),
              "THK-F5-S6-kusum-wide-v1": (S6_IN, S6_OUT)}


def build(name):
    rb = lambda b: [round(float(v), 2) for v in b]
    if name in WIDE_SLOTS:
        a, b = WIDE_SLOTS[name]
        r = write_clip(name, wide_frames(wide_big(), a, b))
        r.update({"j_in": a, "j_out": b, "enlargement": round(W / float(wide_box(b + TAIL)[2] - wide_box(b + TAIL)[0]), 3),
                  "box_first": rb(wide_box(a - HEAD)), "box_last": rb(wide_box(b + TAIL))})
    elif name == "THK-F5-S5b-kusum-detail-v2":
        a, b = S5_CUT, S6_IN - 1
        r = write_clip(name, detail_frames(a, b))
        r.update({"j_in": a, "j_out": b, "enlargement": 2.567, "box_first": rb(m4.s56_box(a - HEAD)), "box_last": rb(m4.s56_box(b + TAIL))})
    elif name == "THK-F5-S7-kusum-v5":
        r = write_clip(name, s7_frames())
        r.update({"j_in": S7_IN, "j_out": S7_OUT, "enlargement": round(W / (S7_A[2] - S7_A[0]), 3), "box_first": S7_A, "box_last": rb(s7_box(S7_OUT + TAIL))})
    elif name == "THK-F5-S10-kusum-eyes-v8":
        r = write_clip(name, s10_frames())
        r.update({"j_in": m4.S10_IN, "j_out": m4.S10_OUT, "enlargement": 1.5, "box_first": m4.S10_A, "box_last": m4.S10_C})
    elif name == "THK-F5-K2a-kusum-over-v7":
        r = write_clip(name, k2_frames())
        r.update({"j_in": m4.K2_IN, "j_out": m4.K2_OUT, "enlargement": round(W / (m4.K2_C[2] - m4.K2_C[0]), 3), "box_first": m4.K2_A, "box_last": m4.K2_C})
    elif name == "THK-F5-S14-kusum-nocable-v1":
        r = write_clip(name, s14_frames())
        r.update({"j_in": S14_IN, "j_out": S14_OUT, "enlargement": round(S14_BASE * S14_Z0 * W / 1344.0, 3), "camera": {"move": "pull_out", "zoom0": S14_Z0, "zoom": S14_ZOOM, "base": S14_BASE, "ease": "both", "layers": 1}})
    else:
        raise SystemExit(f"unknown clip {name}")
    r["slot_frames"] = r["j_out"] - r["j_in"] + 1
    r["words"] = WORDS[name]
    return r


def cmd_clips(only):
    res = []
    for name in WORDS:
        if only and name not in only:
            continue
        res.append(build(name))
        print(json.dumps(res[-1], ensure_ascii=False), flush=True)
    rp = HERE / "results.json"
    if only and rp.exists():
        new = {r["id"]: r for r in res}
        old = json.loads(rp.read_text(encoding="utf-8"))
        res = [new.pop(r["id"], r) for r in old] + list(new.values())
    order = list(WORDS)
    res.sort(key=lambda r: order.index(r["id"]))
    rp.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def cmd_checks():
    res = []
    for r in json.loads((HERE / "results.json").read_text(encoding="utf-8")):
        means, prev, repeats = [], None, 0
        for f in g.decode(HERE / "clips" / r["file"]):
            means.append(g.luma(f))
            small = f[::8, ::8].astype(np.int16)
            if prev is not None and np.abs(small - prev).max() == 0:
                repeats += 1
            prev = small
        m = np.array(means)
        res.append({"id": r["id"], "decoded_frames": len(means), "expected_frames": r["frames"], "repeated_frames": repeats,
                    "mean_luma_first_slot_frame": round(float(m[HEAD]), 2),
                    "mean_luma_last_slot_frame": round(float(m[-TAIL - 1]), 2),
                    "max_luma_step": round(float(np.abs(np.diff(m)).max()), 3)})
        print(json.dumps(res[-1]))
    (HERE / "checks.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


def cmd_stills():
    """The painted pictures at source size, for the reviewer, and the numbers the clips are made from."""
    plate, pm = s4_plate()
    save("f01s023-4-room-empty", plate)
    for nm, h, lf in (("rest", 0.0, 0.0), ("sob", 1.0, 0.0), ("rising", 0.2, 1.0)):
        k = 2
        big = cv2.resize(plate, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        x0, y0, x1, y1 = FIG_ROI
        roi = big[y0 * k:y1 * k, x0 * k:x1 * k].copy()
        s4_figure(roi, k, x0, y0, h, lf)
        big[y0 * k:y1 * k, x0 * k:x1 * k] = roi
        save(f"f01s023-4-face-down-wide-{nm}", cv2.resize(big, (1344, 768), interpolation=cv2.INTER_AREA) * WIDE_GAIN)
    face = m3.Face3()
    save("f01s023-7-standing-first-frame", face.s8(S7_IN))
    save("f01s023-10-tears-v8", s10_state(m3.s10_base(), 32900))
    kb, info = k2_base()
    save("f01s023-k2a-cream-kurta-trousers", kb)
    pic, cm = s14_painted()
    save("f01s023-14-no-cable", pic)
    src = load(S14_REL, S14_SHA)
    out8 = cv2.imread(str(HERE / "stills" / "f01s023-14-no-cable.png"))
    diff = np.abs(out8.astype(np.int16) - src.astype(np.int16)).max(axis=2)
    ys, xs = np.where(diff > 0)
    rec = {"shots_4_to_6": {"room": S4_REL, "sha256": S4_SHA, "figure_box_removed": S4_BOX, "removed_pixels": int(pm.sum()), "figure_drawn_in": FIG_ROI,
                            "grade_bgr": [float(v) for v in WIDE_GAIN], "box_first": WIDE_A, "box_last": WIDE_C, "ease_over_frames": [S4_IN - HEAD, S6_OUT + TAIL],
                            "sobs_before_g4_clock": PRE_SOBS, "g4_sobs": m4.SOBS, "back_lift_source_px": 7.5, "rise_frames": LIFT_T, "rise_degrees": 7.0,
                            "detail": {"picture": m3.S5_REL, "sha256": m3.S5_SHA, "dim": DETAIL_DIM, "clock_and_glide": "batch g4's, unchanged"},
                            "back_top": BACK_TOP, "back_near": BACK_NEAR, "shock_filter": 3},
           "shot_7": {"picture": "clip-sources/f01s023-10-r2.png", "sha256": g.S9_SHA, "state": "batch g3 Face3.s8(j)", "box_first": S7_A, "box_last": S7_C, "rise_frames": S7_RISE},
           "shot_10": {"tears": [{"points": t[0], "width_lid": t[1], "width_thread": t[2], "drop": t[3]} for t in S10_TEARS], "pool_depth": 10.0,
                       "water_bgr": [float(v) for v in WATER], "light_bgr": [float(v) for v in LIGHT], "box_first": m4.S10_A, "box_last": m4.S10_C},
           "k2a": {"trousers_box": LEGS_BOX, **info},
           "shot_14": {"picture": S14_REL, "sha256": S14_SHA, "strips_rows_and_reference_columns": STRIPS, "strip_right_edge": STRIP_X1, "cable_rows_between": CABLE_ROWS[1],
                       "changed_pixels": int((diff > 0).sum()), "changed_box": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                       "pixels_changed_outside_box_806_21_857_497": int((diff[:, :806] > 0).sum() + (diff[:, 857:] > 0).sum() + (diff[:21] > 0).sum() + (diff[497:] > 0).sum()),
                       "camera": {"move": "pull_out", "zoom0": S14_Z0, "zoom": S14_ZOOM, "base": S14_BASE, "ease": "both", "layers": 1}}}
    (HERE / "recipes.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    for q in sorted((HERE / "stills").glob("*.png")):
        print(q.name, sha256(q))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "stills":
        cmd_stills()
    elif cmd == "clips":
        cmd_clips(set(sys.argv[2:]))
    elif cmd == "checks":
        cmd_checks()
    else:
        raise SystemExit(__doc__)
