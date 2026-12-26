#!/usr/bin/env python3
"""Contract row R-D4 measured from the rendered picture, shot by shot (finding V15F-01).

    measure_rd4.py MASTER.mp4 [--edl EDL.json] [--clip NN=FILE ...] [--json OUT.json] [--stride 1]
    measure_rd4.py --clips   [--edl EDL.json] [--clip NN=FILE ...] ...      (no master: the EDL's own clips, one by one)

For every sampled frame of every rendered-plate shot (the earth-scene lane of the EDL, less shot 4's three small globes, the
NASA photograph of shot 24, the NASA composite of shot 34 and the credits card) it reads two things from the pixels:
  fill    a circle fitted to the planet's limb (planet against black sky), as the part of the 1920x1080 frame it covers;
  cover   the part of that visible disc under overlay panels: every bordered box or panel found by its border colour,
          plus the one inset drawn without a box (the 3D ball of shots 18 and 19 and the core cut-away of shot 37; its circle was read from the frames and is counted
          on every frame of those two shots, so their cover is if anything too high).
Six pole-on shots, where drawn rings confuse the fit, use the render code's disc instead (code_disc), and only on
frames whose pixels match the planet there (disc_match, MATCH_MIN).
A frame counts when fill >= 1/3 and cover < 1/2.  Both totals are printed: frame by frame, and whole shot (a shot counts only
if every sampled frame does).  Lettering without a box, lines and dials are not counted as panels.
A sampled frame stands for the --stride frames from it, so a run with a stride above 1
gives no verdict (exit 2): a skipped frame that fails would not be seen.  Needs numpy, Pillow, cv2 and ffmpeg."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

V = Path(__file__).resolve().parent
E = V.parent
W, H = 1920, 1080
MINIMUM, FILL_MIN, COVER_MAX = 0.35, 1 / 3, 0.5
NOT_RENDERED = {4, 24, 34, 65}
NOT_PLATE = {49, 50}                      # orbit diagrams with a thumbnail globe (never large enough; left out of the fit)
BORDER = np.array([110, 122, 140], np.int16)          # the 2 px border of the film's tag, boxes and panels
BALL = {18: (525, 510, 303), 19: (525, 510, 303)}     # the unboxed 3D section: centre and radius as seen on the frames
BALL[37] = (1046, 546, 334)               # shot 37's core cut-away, its soft shadow included
TOTAL_DEFAULT = 13323
WATER_FILL = np.array([18, 36, 47], np.int16)          # the translucent sea of the tide schematic over black
HALO = 2.5      # px the fitted outline stands outside the surface (shot 1: fit 496.4, the render camera's radius 493.95)


def reader(path, start=0, stride=1):
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-vf",
           f"select=gte(n\\,{start})*not(mod(n-{start}\\,{stride})),scale={W}:{H}:in_color_matrix=bt709",
           "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    try:
        while len(buf := p.stdout.read(W * H * 3)) == W * H * 3:
            yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    finally:
        p.kill()
        p.wait()


def panels(frame):
    """Mask of every bordered box: straight runs of the border colour, joined at the rounded corners, filled."""
    m = (np.abs(frame.astype(np.int16) - BORDER).max(axis=2) <= 16).astype(np.uint8)
    hor = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((1, 31), np.uint8))
    ver = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((31, 1), np.uint8))
    lines = hor | ver
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(lines, np.ones((27, 27), np.uint8)))
    out = np.zeros(m.shape, bool)
    boxes = []
    for k in range(1, n):
        part = (lab == k)
        hy, hx = np.nonzero(hor.astype(bool) & part)
        vy, vx = np.nonzero(ver.astype(bool) & part)
        if len(hx) == 0 or len(vy) == 0 or hy.max() - hy.min() < 30 or vx.max() - vx.min() < 60:
            continue
        x0, x1 = min(hx.min(), vx.min()), max(hx.max(), vx.max())
        y0, y1 = min(hy.min(), vy.min()), max(hy.max(), vy.max())
        out[y0:y1 + 1, x0:x1 + 1] = True
        boxes.append([int(x0), int(y0), int(x1), int(y1)])
    return out, boxes


def schematic_water(frame):
    """The tide shots draw a flat translucent sea and its outline round the globe.  That paint is not the planet: without this the fit
    follows the outline and reports a globe larger than the one on screen."""
    f = frame.astype(np.int16)
    fill = (np.abs(f - WATER_FILL).max(axis=2) <= 5).astype(np.uint8)
    fill = cv2.morphologyEx(fill, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    if int(fill.sum()) < 5_000:
        return None
    line = ((f[..., 2] > 180) & (f[..., 1] > 130) & (f[..., 0] < 140)).astype(np.uint8)
    return cv2.dilate(fill | line, np.ones((5, 5), np.uint8)).astype(bool)


def fit_disc(frame, ignore, rng):
    """The planet's limb.  A lit globe shows a long, clear outline against black (level 9); a night side only just above black
    is looked for at lower levels and the best-supported circle is taken.  The faint air outside the surface is taken off."""
    best = fit_at(frame, ignore, rng, 9, 6)
    if not best or best[3] < 300:
        for level, step in ((1, 1), (0, 0)):
            other = fit_at(frame, ignore, rng, level, step)
            if other and (not best or other[3] > best[3]):
                best = other
    if best is None:
        return None
    cx, cy, r, score = best
    return cx, cy, r - HALO, score


def fit_at(frame, ignore, rng, level, step):
    """(cx, cy, r, inliers) of the best circle through the edge between sky (lum <= level) and an inside brighter by `step`."""
    lum = frame.max(axis=2).astype(np.float32)
    water = schematic_water(frame)
    if water is not None:
        lum[water] = 0
    dark = (lum <= level).astype(np.uint8)
    _, lab, _, _ = cv2.connectedComponentsWithStats(dark, 4)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    sky = np.isin(lab, border[border > 0]) & dark.astype(bool)          # black that reaches the frame's edge
    _, lab, st, _ = cv2.connectedComponentsWithStats((~sky).astype(np.uint8), 8)
    big = np.nonzero(st[:, cv2.CC_STAT_AREA] >= 20_000)[0]
    body = np.isin(lab, big[big > 0])                                    # not lettering, stars or lone city lights
    edge = cv2.dilate(sky.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & body     # the outline drawn against it
    edge &= ~cv2.dilate(ignore.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    edge[:2] = edge[-2:] = False
    edge[:, :2] = edge[:, -2:] = False
    n, lab, st, _ = cv2.connectedComponentsWithStats(edge.astype(np.uint8), 8)
    keep = np.nonzero(st[:, cv2.CC_STAT_AREA] >= 40)[0]
    keep = keep[keep > 0]
    ys, xs = np.nonzero(np.isin(lab, keep))          # lettering and stars make only small pieces
    if len(xs) < 80:
        return None
    if len(xs) > 2500:
        pick = rng.choice(len(xs), 2500, replace=False)
        xs, ys = xs[pick], ys[pick]
    pts = np.stack([xs, ys], 1).astype(np.float64)
    idx = rng.integers(0, len(pts), (3000, 3))
    a, b, c = pts[idx[:, 0]], pts[idx[:, 1]], pts[idx[:, 2]]
    d = 2 * (a[:, 0] * (b[:, 1] - c[:, 1]) + b[:, 0] * (c[:, 1] - a[:, 1]) + c[:, 0] * (a[:, 1] - b[:, 1]))
    good = np.abs(d) > 1e3
    a, b, c, d = a[good], b[good], c[good], d[good]
    sq = lambda p: (p ** 2).sum(1)
    ux = (sq(a) * (b[:, 1] - c[:, 1]) + sq(b) * (c[:, 1] - a[:, 1]) + sq(c) * (a[:, 1] - b[:, 1])) / d
    uy = (sq(a) * (c[:, 0] - b[:, 0]) + sq(b) * (a[:, 0] - c[:, 0]) + sq(c) * (b[:, 0] - a[:, 0])) / d
    r = np.hypot(a[:, 0] - ux, a[:, 1] - uy)
    ok = (r > 120) & (r < 30000)
    best = (0, None)
    for cx, cy, rr in zip(ux[ok], uy[ok], r[ok]):
        dx, dy = xs - cx, ys - cy
        dist = np.hypot(dx, dy)
        on = np.abs(dist - rr) < 2.5
        cnt = int(on.sum())
        if cnt <= best[0]:
            continue
        # inside must be brighter than outside (sky), so a ring or orbit line does not win
        ux_, uy_ = dx[on] / dist[on], dy[on] / dist[on]
        ins = lum[np.clip((cy + uy_ * (rr - 6)).astype(int), 0, H - 1), np.clip((cx + ux_ * (rr - 6)).astype(int), 0, W - 1)]
        out = lum[np.clip((cy + uy_ * (rr + 6)).astype(int), 0, H - 1), np.clip((cx + ux_ * (rr + 6)).astype(int), 0, W - 1)]
        score = int(((ins > out + step) & (out <= 40)).sum())
        if score > best[0]:
            best = (score, (cx, cy, rr, on))
    if best[1] is None or best[0] < 60:
        return None
    cx, cy, rr, on = best[1]
    for tol in (2.5, 1.8, 1.5):               # least squares on the inliers (Kasa), re-chosen each pass
        p = pts[np.abs(np.hypot(xs - cx, ys - cy) - rr) < tol]
        if len(p) < 40:
            break
        x, y = p[:, 0], p[:, 1]
        sol = np.linalg.lstsq(np.stack([x, y, np.ones_like(x)], 1), x ** 2 + y ** 2, rcond=None)[0]
        cx, cy = sol[0] / 2, sol[1] / 2
        rr = float(np.sqrt(sol[2] + cx ** 2 + cy ** 2))
    return float(cx), float(cy), float(rr), int(best[0])


def disc_mask(cx, cy, r):
    yy, xx = np.ogrid[0:H, 0:W]
    return (xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2 <= r * r


def _smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def code_disc(shot, i, frames):
    """Pole-on shots of lane c draw the sea's outline and the Moon's ring round the planet, and the pixel fit can take either
    for the limb (25 December 2026: shot 57's fitted centres lay 87 to 102 px from the planet's).  For these shots the disc
    is the render code's own (master-v22c/scripts/s_pole.py), both where it counts and where it does not (shot 45 and the
    start of shot 46 are too small).  measure() counts it only on frames whose pixels match the planet there (disc_match);
    an independent reviewer looks at the pictures as well."""
    if shot in (36, 57):
        return 1286.0, 548.0, 492.0
    if shot == 42:
        return 1150.0, 548.0, 492.0 * (1.0 + 0.025 * i / (frames - 1))
    if shot == 43:
        return 1150.0, 548.0, 492.0
    if shot == 45:
        return 1240.0, 545.0, 390.0
    if shot == 46:
        u = _smooth(i / 24.0 / 1.3)
        return 1240.0 + 46.0 * u, 545.0 + 3.0 * u, 390.0 + 102.0 * u
    return None


MATCH_MIN = 0.93          # 25 December 2026: right discs 0.95 to 0.999; 6 px shifted or 2 per cent scaled at most 0.91
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
_REFS = {}


def reference(shot):
    """The render code's planet alone, drawn once at centre (960, 540), radius 500 (shot 36 with its clouds)."""
    cloudy = shot == 36
    if cloudy not in _REFS:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "master-v22c" / "scripts"))
        import look_v22c as L
        import s_pole
        L.BOXES.clear()
        L.BODIES.clear()
        img = L.sky()
        s_pole.pole(img, (960, 540), 500, clouds=s_pole.CLOUD if cloudy else 0.0)
        lum = L.to_u8(img, 57, 0).astype(np.float32) @ LUMA
        _REFS[cloudy] = Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8))
    return _REFS[cloudy]


def disc_match(frame, ref, disc):
    """Correlation between the frame's pixels inside 0.97 of the coded disc and the reference planet laid on that disc.
    A missing, shifted or wrongly sized planet scores low; rings and outlines outside the disc are not looked at."""
    cx, cy, r = disc
    k = r / 500.0
    laid = ref.transform((1920, 1080), Image.AFFINE, (1 / k, 0, 960 - cx / k, 0, 1 / k, 540 - cy / k), resample=Image.BILINEAR)
    yy, xx = np.ogrid[0:1080, 0:1920]
    inside = (xx - cx) ** 2 + (yy - cy) ** 2 <= (0.97 * r) ** 2
    a = (frame.astype(np.float32) @ LUMA)[inside]
    b = np.asarray(laid, np.float32)[inside]
    if a.std() < 3 or b.std() < 3:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def measure(frame, shot, rng, i=0, frames=1):
    over, boxes = panels(frame)
    ball = BALL.get(shot)
    ball_on = False
    if ball:
        bx, by, br = ball
        big = any((x1 - x0) * (y1 - y0) > 200_000 for x0, y0, x1, y1 in boxes)     # shot 19's panel has replaced the ball
        # the ball is blue ocean: present when most of its ring is blue
        ring = disc_mask(bx, by, br - 12) & ~disc_mask(bx, by, br - 40)
        px = frame[ring].astype(np.int16)
        ball_on = not big and float(((px[:, 2] > px[:, 0] + 30) & (px[:, 2] > 60)).mean()) > 0.5
        # the ball is counted on every frame of these two shots: while it dissolves into the panel neither is solid enough to be
        # found, and a frame must never count as clear for that
        over = over | disc_mask(bx, by, br)
    ignore = over.copy()
    known = code_disc(shot, i, frames)
    fit = (*known, -1) if known else fit_disc(frame, ignore, rng)          # -1 inliers: from the code, not fitted
    if fit is None:
        return {"r": None, "fill": 0.0, "cover": None, "ok": False, "boxes": boxes, "ball": ball_on}
    cx, cy, r, inl = fit
    disc = disc_mask(cx, cy, r)
    area = int(disc.sum())
    fill = area / (W * H)
    cover = float((over & disc).sum()) / max(area, 1)
    out = {"cx": round(cx, 1), "cy": round(cy, 1), "r": round(r, 1), "inliers": inl, "fill": round(fill, 4), "cover": round(cover, 4),
           "ok": bool(fill >= FILL_MIN and cover < COVER_MAX), "boxes": boxes, "ball": ball_on}
    if known:                                                               # the coded disc counts only where the pixels show it
        m = disc_match(frame, reference(shot), known)
        out["match"] = round(m, 4)
        out["ok"] = bool(out["ok"] and m >= MATCH_MIN)
    return out


def mend(samples):
    """A lone failing sample between two passing ones, whose circle is under a quarter of both their radii, is a misfit (the fitter
    locked onto a glow on a horizon view, shot 56), not a change in the picture.  It is counted, and listed as a misfit."""
    found = []
    for (_, a), (i, m), (_, b) in zip(samples, samples[1:], samples[2:]):
        if not m["ok"] and a["ok"] and b["ok"] and m["r"] and 4 * m["r"] < min(a["r"], b["r"]):
            m["ok"] = True
            found.append(i)
    return found


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def no_verdict(only, substituted, master, stride):
    """A run that did not measure every frame of the whole built master can pass nothing."""
    return bool(only) or bool(substituted) or not master or stride != 1


def exit_code(res, partial):
    """0 only for a whole-film measure of a built master where both totals pass; 2 when the run cannot give a verdict."""
    if not (res["pass_by_frame"] and res["pass_whole_shots"]):
        return 1 if not partial else 2
    return 2 if partial else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("master", nargs="?")
    ap.add_argument("--clips", action="store_true", help="read each shot's clip instead of a master")
    ap.add_argument("--edl", default=str(V / "edl/edl-v23-master.json"))
    ap.add_argument("--clip", action="append", default=[], help="NN=FILE: read this shot from FILE (a re-rendered clip)")
    ap.add_argument("--total", type=int, default=TOTAL_DEFAULT, help="picture frames of the master (without a master file)")
    ap.add_argument("--stride", type=int, default=1, help="above 1: a quick look, never a pass")
    ap.add_argument("--only", type=int, nargs="+", help="measure only these shots (no verdict on the film)")
    ap.add_argument("--json")
    a = ap.parse_args()
    if bool(a.master) == a.clips:
        ap.error("give a MASTER or --clips")
    edl = json.loads(Path(a.edl).read_text())["shots"]
    repl = {int(k): v for k, v in (x.split("=", 1) for x in a.clip)}
    rows = [r for r in edl if r["plan_lane"] == "earth-scene" and r["shot"] not in NOT_RENDERED | NOT_PLATE]   # the contract's lane, not the folder
    if a.only:
        rows = [r for r in rows if r["shot"] in a.only]

    def clip_of(r):
        p = repl.get(r["shot"]) or r["source"]["path"]
        q = Path(p)
        if not q.is_file():
            q = E / p[p.find("media/"):]
        return q

    total = a.total
    stream = None
    if a.master:
        total = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                                    "stream=nb_read_packets", "-of", "csv=p=0", a.master], capture_output=True, text=True,
                                   check=True).stdout.strip().strip(","))
        stream = enumerate(reader(a.master))
    out, rng = [], np.random.default_rng(0)
    for r in rows:
        n, start, frames = r["shot"], r["start_frame"], r["frames"]
        samples = []
        if stream is not None and n not in repl:
            for k, fr in stream:
                if k < start:
                    continue
                if (k - start) % a.stride == 0:
                    samples.append((k - start, measure(fr, n, rng, k - start, frames)))
                if k >= start + frames - 1:
                    break
        else:
            for i, fr in enumerate(reader(clip_of(r), 0, a.stride)):
                if i * a.stride >= frames:
                    break
                samples.append((i * a.stride, measure(fr, n, rng, i * a.stride, frames)))
        misfits = mend(samples)
        counted = sum(min(a.stride, frames - i) for i, m in samples if m["ok"])
        fills = [m["fill"] for _, m in samples]
        covers = [m["cover"] for _, m in samples if m["cover"] is not None]
        radii = [m["r"] for _, m in samples if m["r"]]
        row = {"shot": n, "frames": frames, "counted_frames": counted, "whole": counted == frames,
               "r_min": min(radii, default=None), "r_max": max(radii, default=None), "fill_min": min(fills),
               "cover_max": max(covers, default=None),
               "failing_frames": [i for i, m in samples if not m["ok"]], "misfit_frames": misfits, "substituted": n in repl,
               "samples": [dict(m, frame=i) for i, m in samples]}
        out.append(row)
        print(f"shot {n:02d}  {frames:4d} frames  counted {counted:4d}  r {row['r_min']}-{row['r_max']}  "
              f"fill>= {row['fill_min']:.3f}  cover<= {row['cover_max']}", flush=True)
    per_frame = sum(x["counted_frames"] for x in out)
    per_shot = sum(x["frames"] for x in out if x["whole"])
    res = {"row": "R-D4", "source": a.master or "clips of the EDL", "source_sha256": sha256(a.master) if a.master else None,
           "edl_sha256": sha256(a.edl), "substituted": repl, "stride": a.stride,
           "picture_frames": total, "needed_frames": int(np.ceil(MINIMUM * total)),
           "counted_by_frame": per_frame, "share_by_frame": round(per_frame / total, 4),
           "counted_whole_shots": per_shot, "share_whole_shots": round(per_shot / total, 4),
           "pass_by_frame": per_frame >= MINIMUM * total, "pass_whole_shots": per_shot >= MINIMUM * total, "shots": out}
    if not a.only:
        print(f"R-D4: by frame {per_frame}/{total} = {res['share_by_frame'] * 100:.2f} %; whole shots {per_shot}/{total} = "
              f"{res['share_whole_shots'] * 100:.2f} %; at least 35 % ({res['needed_frames']} frames) needed")
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1) + "\n")
    return exit_code(res, partial=no_verdict(a.only, repl, a.master, a.stride))


if __name__ == "__main__":
    sys.exit(main())
