"""Opening revisions, second pass (oe2): shots 02 and 04 only, after the independent review of the oe1 builds.

openend.py is not edited: its builds of shots 01, 03 and 65 stand byte for byte and their manifests keep a code hash that is still
true. This module runs openend.py inside a second context that changes three things and puts them back on leaving:

  1. which spec a shot reads: `shots/shot-02-oe2.json` and `shots/shot-04-oe2.json`; every other shot keeps its oe1 spec (shot 02
     carries its first labels from shot 01's oe1 spec, as before);
  2. shot 04, how a small Earth is sampled in time (review finding RV-20: sharp and soft frames alternated, because a pure
     rendered frame stood beside a half-and-half mix of two):
       - `pair`: every frame is the same 75/25 pair of two neighbouring rendered frames, heavier side alternating. The Earth whose
         ground stops is at a quarter-file phase from its first frame; before the stop it steps one file a frame, after it half a
         file a frame, so no frame is a pure rendered frame and none a half mix;
       - `bspline2`: every frame is three neighbouring rendered frames weighted by the quadratic B-spline at the position. Its
         weights have the same second moment (0.25 file squared) at every phase, so a position that slows continuously (the slow
         fade) keeps one sharpness to second order; the weights are never negative, so nothing rings;
       - `single`: one rendered frame (the Earth with no spin);
  3. the revision name written into the manifests.

Shot 02's change (RV-13, RV-16) and shot 04's first frame (RV-21) are spec changes only.

Usage (lane folder):
    python3 openend2.py 4 --check
    python3 openend2.py 2 --still DIR --frames 60 80 106
    python3 openend2.py 4 --out-review DIR
Only the review's tag variant is built (the director's ruling); the frozen contract's wording stays in the spec's `tags` for the record.
"""
from __future__ import annotations

import argparse
import contextlib
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import openend as O        # noqa: E402

REV = "oe2"
FIRST = O.REV               # the first pass, whose specs every other shot keeps
SHOTS = (2, 4)
FPS = O.FPS
KERNELS = ("pair", "bspline2", "single")
BSPLINE2_SECOND_MOMENT = 0.25


def rev_path(n):
    return HERE / "shots" / f"shot-{int(n):02d}-{REV if int(n) in SHOTS else FIRST}.json"


# ------------------------------------------------------------------ shot 04: one sharpness on every frame
def rest_frame(spec, e) -> int:
    """The output frame from which every rendered frame the stopping Earth uses has its ground at rest."""
    return int(round(O.V.word_t(spec, e["stop_word"]) * FPS)) + int(e["stop_after_frames"])


def earth_position(spec, e, j: int) -> float:
    """The MV-1 file position (fractional) Earth `e` shows at output frame j."""
    nf = int(spec["frames"])
    if e["mode"] == "still":
        return float(e["file"])
    if e["mode"] == "stop":
        fe, ph, drift = rest_frame(spec, e), float(e["phase"]), float(e["drift_files_per_frame"])
        return O.MV1_STOPPED + ph + ((j - fe) if j <= fe else drift * (j - fe))
    if e["mode"] == "fade":
        return float(e["end_file"]) - sum(O.fade_rate(spec, e, q) for q in range(j + 1, nf))
    raise ValueError(e["mode"])


def weights(kernel: str, p: float) -> list:
    """[(file, weight)] of file position p under `kernel`: weights are never negative and sum to 1; their mean is p."""
    if kernel == "single":
        if abs(p - round(p)) > 1e-9:
            raise ValueError(f"a single frame cannot show the position {p}")
        return [(int(round(p)), 1.0)]
    if kernel == "pair":
        n = int(math.floor(p + 1e-9))
        w = p - n
        return [(n, 1.0 - w), (n + 1, w)]
    if kernel == "bspline2":
        n = int(math.floor(p + 0.5))
        f = p - n
        return [(n - 1, (0.5 - f) ** 2 / 2.0), (n, 0.75 - f * f), (n + 1, (0.5 + f) ** 2 / 2.0)]
    raise ValueError(kernel)


def second_moment(ws, p: float) -> float:
    return sum(w * (n - p) ** 2 for n, w in ws)


def earth_weights(spec, e, j: int) -> list:
    return [(n, w) for n, w in weights(e["kernel"], earth_position(spec, e, j)) if w > 1e-9]


def earth_tile(spec, e, j: int):
    """(tile float 0..255, [(file, weight)]) of Earth `e` at output frame j."""
    ws = earth_weights(spec, e, j)
    acc = None
    for n, w in ws:
        part = O.tile(spec, n) * w
        acc = part if acc is None else acc + part
    return acc, [(n, round(w, 6)) for n, w in ws]


# ------------------------------------------------------------------ the second context
@contextlib.contextmanager
def second():
    """Inside this block openend.py reads the oe2 specs of shots 02 and 04 and samples shot 04's Earths as above. Everything is put
    back on leaving: outside it openend.py builds its own revision exactly as before."""
    saved = (O.rev_path, O.REV, O.earth_position, O.earth_tile)
    O.rev_path, O.REV, O.earth_position, O.earth_tile = rev_path, REV, earth_position, earth_tile
    O._TILE.clear()
    try:
        yield
    finally:
        O.rev_path, O.REV, O.earth_position, O.earth_tile = saved
        O._TILE.clear()


def load(n: int) -> dict:
    if int(n) not in SHOTS:
        raise ValueError(f"shot {n} has no {REV} revision")
    with second():
        return O.load(n)


# ------------------------------------------------------------------ rules of this pass
def sampling_problems(spec) -> list:
    """Shot 04: every Earth names its kernel; the weights are a true mix; one Earth, one sharpness; no frame of a stopped ground
    uses a rendered frame whose ground still moves; the fading Earth uses only frames of the steady turn."""
    out = []
    nf = int(spec["frames"])
    for e in spec["earths"]["items"]:
        k = e.get("kernel")
        if k not in KERNELS:
            out.append(f"earth {e['id']}: kernel {k!r} is not one of {KERNELS}")
            continue
        rows = [(j, earth_position(spec, e, j), earth_weights(spec, e, j)) for j in range(nf)]
        for j, p, ws in rows:
            if any(w < 0 for _, w in ws) or abs(sum(w for _, w in ws) - 1.0) > 1e-9 or abs(sum(n * w for n, w in ws) - p) > 1e-9:
                out.append(f"earth {e['id']} frame {j}: the weights are not a mix centred on the position")
                break
            if min(n for n, _ in ws) < 1 or max(n for n, _ in ws) > O.MV1_LAST:
                out.append(f"earth {e['id']} frame {j}: needs a file outside MV-1 (1 to {O.MV1_LAST})")
                break
        m2 = [second_moment(ws, p) for _, p, ws in rows]
        if max(m2) - min(m2) > 1e-9:
            out.append(f"earth {e['id']}: the mix's spread changes from frame to frame ({min(m2):.4f} to {max(m2):.4f} file squared)")
        if k == "pair":
            sig = {tuple(sorted(round(w, 6) for _, w in ws)) for _, _, ws in rows}
            if len(sig) != 1:
                out.append(f"earth {e['id']}: the pair's weights are not the same on every frame ({sorted(sig)[:3]})")
        if e["mode"] == "stop":
            fe = rest_frame(spec, e)
            if any(n < O.MV1_STOPPED for j, _, ws in rows if j >= fe for n, _ in ws):
                out.append(f"earth {e['id']}: a frame at or after {fe} uses a rendered frame whose ground still moves")
            steps = {round(b[1] - a[1], 6) for a, b in zip(rows, rows[1:]) if a[0] >= fe}
            if steps != {round(float(e["drift_files_per_frame"]), 6)}:
                out.append(f"earth {e['id']}: the cloud drift after the stop is not one even step ({sorted(steps)})")
        if e["mode"] == "fade" and max(n for _, _, ws in rows for n, _ in ws) > O.MV1_LAST_TURNING:
            out.append(f"earth {e['id']}: uses a rendered frame from the brake (after file {O.MV1_LAST_TURNING})")
        if any(a[2] == b[2] for a, b in zip(rows, rows[1:])) and e["mode"] != "still":
            out.append(f"earth {e['id']}: two frames running are the same picture")
    return out


def first_frame_problems(spec) -> list:
    """Shot 04 (RV-21): the cut lands on the whole slate, not on a frame with the tag alone."""
    out = []
    if O.V.fade_in(spec, spec["earths"]["rings_cue"], 0.0) < 0.999:
        out.append("the three rings are not whole on frame 0")
    with O.revision():
        head = next(e for e in O.V.text_elements(spec) if e["id"] == "three")
        if O.V.alpha_of(spec, head, 0.0) < 0.999:
            out.append("'Three cases' is not whole on frame 0")
    return out


def edge_measure(tile) -> float:
    """Mean |dx| + |dy| of 8-bit luma over the middle 500 px square of a small Earth's tile: the sharpness figure of this pass."""
    g = np.clip(np.rint(np.asarray(tile, dtype=np.float32)), 0, 255) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    c, r = g.shape[0] // 2, 250
    g = g[c - r:c + r, c - r:c + r]
    return float(np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean())


def leader_clearance(spec, text_key: str = "seaschem") -> dict:
    """Shot 02: the least distance (px) between the cloud leader and a text line's box over the frames on which both show."""
    best, at, n = 1e9, None, 0
    with O.revision():
        lead = next(e for e in spec["elements"] if e["type"] == "cloudleader")
        for i in range(int(spec["frames"])):
            t = i / FPS
            if O.V.alpha_of(spec, lead, t) < 0.02:
                continue
            boxes = [O.P.text_box(q) for q in O.V.text_prims(spec, t) if q["key"].startswith(text_key) and q["alpha"] >= 0.02]
            end, ok = O.D.cloud_end(spec, lead, i)
            if not boxes or not ok:
                continue
            n += 1
            a = np.asarray(lead["from"], float)
            pts = a + np.linspace(0.0, 1.0, 400)[:, None] * (np.asarray(end, float) - a)
            for b in boxes:
                dx = np.maximum(np.maximum(b[0] - pts[:, 0], pts[:, 0] - b[2]), 0.0)
                dy = np.maximum(np.maximum(b[1] - pts[:, 1], pts[:, 1] - b[3]), 0.0)
                d = float(np.hypot(dx, dy).min())
                if d < best:
                    best, at = d, i
    return {"least_px": round(best, 1), "frame": at, "frames_together": n}


def check(spec) -> list:
    with second():
        out = O.check(spec)
        if int(spec["shot"]) == 4:
            out += sampling_problems(spec) + first_frame_problems(spec)
        if int(spec["shot"]) == 2:
            for key, least in spec["min_full_frames"].items():
                a = O.full_frames(spec, key)
                if a < int(least):
                    out.append(f"{key} is whole for {a} frames, under {least}")
            lc = leader_clearance(spec)
            if lc["least_px"] < float(spec["leader_clear_px"]):
                out.append(f"the cloud leader comes within {lc['least_px']} px of '(arrows: schematic)' at frame {lc['frame']}")
    return out


def build(spec, out_review: Path) -> dict:
    errs = check(spec)
    if errs:
        raise RuntimeError("; ".join(errs[:6]))
    with second():
        return O.build(spec, {"review": out_review})["review"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int, choices=SHOTS)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frames", type=int, nargs="+")
    ap.add_argument("--out-review", type=Path)
    a = ap.parse_args(argv)
    spec = load(a.shot)
    if a.check:
        errs = check(spec)
        for e in errs:
            print("check:", e)
        print(f"shot {a.shot:02d} ({REV}): {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    if a.still:
        a.still.mkdir(parents=True, exist_ok=True)
        with second():
            for i in a.frames:
                fr, *_ = O.final_frame(spec, i, "review")
                p = a.still / f"shot-{a.shot:02d}-{REV}-review-f{i:04d}.png"
                Image.fromarray(fr).save(p)
                print(p)
        return 0
    if not a.out_review:
        ap.error("nothing to do")
    m = build(spec, a.out_review)
    print("review", m["clip_sha256"], m["frames"], m["wall_seconds"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
