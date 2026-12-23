#!/usr/bin/env python3
"""V10 revision of shot 37 (review finding V8-05: the white shapes in the core inset jump about once a second and read as broken bars).
Maker's state, nothing here is accepted.

  rev_v10_37.py --check | --cues | --out DIR | --still DIR --frame F ... | --proof DIR      (run with python -B)

The accepted and the kept builds stand by hash; rev6.py, moving.py and their specs are not edited. This module reads its own spec
(shots-v7/v10/shot-37.json), binds timing v7 (the cut's timing; shot 37's row and words are the same in v6 and v7) and the plain-text line
of the frozen contract v6, and calls rev6.py's loader, checks and canvas inside `v10()`, which swaps those bindings in and puts them back.

One thing is drawn differently: the flow in the outer core. Revision 2 drew it as hard-edged bars cut off at the ends of their chords, so a
bar appeared at one end and vanished at the other in one frame, about once a second (V8-05). Here each chord carries a file of chevrons that
point the way the liquid moves and travel along the chord. A chevron's strength is a smooth function of where its point is on the chord
(nothing at the chord's two ends, whole inside: `end_fade`), nothing is clipped, and its place is a smooth function of time, so there is no
frame in which a shape appears, vanishes or wraps. The chords, their directions (left side up, right side down: shot 38's columns), the
speed, the cues, the ring of current and its order of drawing are revision 2's. (A first try, a pale band with brighter pulses, measured
as smooth but read as cutlery beside a plate in stills; it was dropped before any build.)
`--proof` draws the card alone, revision 2 beside this one, and measures the frame-to-frame change (see proof()).
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rev6 as R6       # noqa: E402  (read only; its bindings are swapped inside v10() and put back)

M, C, P, K, B = R6.M, R6.C, R6.P, R6.K, R6.B
W, H, FPS, S2, ROOT = R6.W, R6.H, R6.FPS, R6.S2, R6.ROOT
SPECS10 = HERE / "shots-v7" / "v10"
REVISION = "shot-37-v10"
TIMING7 = ROOT / "production/audiovisual/earth-stops/timing/timing-v7.json"
TIMING7_SHA256 = "0eaf4895c05f99fde979d00dae9a10a0752f3e6be2ff549326805ebdf0cc6207"
CONTRACT6 = ROOT / "production/audiovisual/earth-stops/prove/contract-v6.json"      # frozen, read only


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def stream_values(e) -> dict:
    s = e["dynamo"]["stream"]
    return {k: float(s[k]) for k in ("half_w", "rise", "stroke", "period", "speed", "end_fade", "key", "key_a")}


def _seg_dist(px, py, ax, ay, bx, by):
    """Distance of every pixel centre from the segment a-b (delivery px)."""
    vx, vy = bx - ax, by - ay
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy), 0.0, 1.0)
    return np.hypot(px - (ax + t * vx), py - (ay + t * vy))


def stream_tile(e, st, a):
    """The flow of every chord as one 2x RGBA tile and its place on the 2x canvas: a file of chevrons that point the way the liquid moves
    and travel along the chord. A chevron's strength is a smooth function of where its point is on the chord (nothing at the two ends,
    whole inside) and its place a smooth function of time; nothing is clipped, so nothing appears, vanishes or wraps in one frame."""
    (cx, cy), r = e["c"], float(e["r"])
    out_, _ = R6.core_shares()
    v = R6.dyn(e)
    s = stream_values(e)
    x0, y0 = int(math.floor((cx - 0.6 * r) * S2)), int(math.floor((cy - 0.6 * r) * S2))
    n = int(math.ceil(1.2 * r * S2))
    py, px = np.meshgrid((np.arange(n, dtype=np.float64) + y0 + 0.5) / S2, (np.arange(n, dtype=np.float64) + x0 + 0.5) / S2, indexing="ij")
    ink = np.zeros((n, n))
    key = np.zeros((n, n))
    for j, (xc, sgn) in enumerate(v["cols"]):
        half = math.sqrt(out_ * out_ - xc * xc) * 0.90
        x = cx + xc * r
        first = (s["speed"] * st["phase"] + 0.37 * j * s["period"]) % s["period"] - half - s["period"]
        k = 0
        while True:
            along = first + k * s["period"]                           # the chevron's point, shares of the radius, rising with the flow
            k += 1
            if along > half:
                break
            al = float(_smooth(np.float64((half - abs(along)) / s["end_fade"])))
            if al <= 0.0:
                continue
            ty = cy - sgn * along * r                                # the point, delivery px (screen y falls as the flow rises)
            by = ty + sgn * s["rise"]                                # the two feet lie behind the point
            d = np.minimum(_seg_dist(px, py, x, ty, x - s["half_w"], by), _seg_dist(px, py, x, ty, x + s["half_w"], by))
            cov = np.clip((0.5 * s["stroke"] - d) * S2 + 0.5, 0.0, 1.0)
            covk = np.clip((0.5 * s["stroke"] + s["key"] - d) * S2 + 0.5, 0.0, 1.0)
            ink = np.maximum(ink, cov * al)
            key = np.maximum(key, covk * al * s["key_a"])
    g = st["flow"] * a
    ai, ak = ink * g, key * g
    oa = ai + ak * (1.0 - ai)
    ci, ck = np.array(P.hexrgb(K.INK), dtype=np.float64), np.array(P.hexrgb(K.BG), dtype=np.float64)
    rgb = (ci[None, None, :] * ai[..., None] + ck[None, None, :] * (ak * (1.0 - ai))[..., None]) / np.maximum(oa, 1e-6)[..., None]
    tl = np.dstack([np.clip(rgb + 0.5, 0, 255), np.clip(oa * 255.0 + 0.5, 0, 255)]).astype(np.uint8)
    return Image.fromarray(tl, "RGBA"), (x0, y0)


def draw_card10(cv, spec, e, t, a):
    """rev6.draw_card with the marks drawn as streams; the panel, the cut-away tile, the ring and the order of drawing are rev6's."""
    x0, y0, x1, y1 = e["box"]
    B.tile(cv, (x0, y0, x1, y1), lambda d, q: d.rounded_rectangle([q((x0, y0)), q((x1, y1))], radius=14 * S2, fill=B.col(K.PANEL, 0.94 * a),
                                                                  outline=B.col(K.LINE, a), width=2 * S2), pad=4)
    st = R6.dynamo_state(spec, e, t)
    tl = R6.core_tile(e["r"], st["fill"], st["phase"])
    if a < 0.999:
        al = np.asarray(tl.getchannel("A"), dtype=np.float32) * a
        tl.putalpha(Image.fromarray(np.clip(al + 0.5, 0, 255).astype(np.uint8)))
    c = e["c"]
    dest = (int(round(S2 * c[0] - tl.width / 2.0)), int(round(S2 * c[1] - tl.height / 2.0)))
    cv.alpha_composite(tl, dest=dest)
    v = R6.dyn(e)
    rw, rk = v["ring_w"], v["ring_w"] + 2 * v["ring_key"]

    def ring(segs):
        for seg in segs:
            B.poly(cv, seg, K.BG, 0.8 * a, rk)
        for seg in segs:
            B.poly(cv, seg, R6.TEAL, a, rw)
    far, near = R6.ring_arcs(e, st["ring"]) if st["ring"] > 0.003 else ([], [])
    ring(far)
    if far:
        cv.alpha_composite(R6.inner_core_patch(tl, e["r"]), dest=dest)
    if st["flow"] > 0.003:
        stl, sdest = stream_tile(e, st, a)
        cv.alpha_composite(stl, dest=sdest)
    ring(near)


@contextlib.contextmanager
def v10():
    """rev6 bound to this revision's spec, timing v7 and the frozen contract v6, with the stream drawing; everything is put back on exit."""
    if C.sha256(TIMING7) != TIMING7_SHA256:
        raise RuntimeError(f"{TIMING7.name} is not the file this revision was made for (sha256 differs)")
    keep = (R6.SPECS, R6.SPEC_FILES, R6.REVISIONS, R6.TIMING6, R6.TIMING6_SHA256, R6.CONTRACT5, R6.draw_card)
    R6.SPECS, R6.SPEC_FILES, R6.REVISIONS = SPECS10, {37: "shot-37.json"}, {37: REVISION}
    R6.TIMING6, R6.TIMING6_SHA256, R6.CONTRACT5, R6.draw_card = TIMING7, TIMING7_SHA256, CONTRACT6, draw_card10
    try:
        with R6.v6():
            yield
    finally:
        R6.SPECS, R6.SPEC_FILES, R6.REVISIONS, R6.TIMING6, R6.TIMING6_SHA256, R6.CONTRACT5, R6.draw_card = keep


def build(out_dir: Path) -> dict:
    with v10():
        spec = R6.load(37)
        errs = R6.card_problems(spec)
        if errs:
            raise RuntimeError("; ".join(errs))
        m = M.build(spec, out_dir)
        m["revision"] = REVISION
        m["state"] = "maker's state: not accepted; an independent review and retest are owed"
        m["supersedes_nothing"] = "the builds before it stand by hash; this is a new revision for review finding V8-05"
        m["finding"] = "V8-05"
        m["contract_line_from"] = {"path": str(CONTRACT6.relative_to(ROOT)), "sha256": C.sha256(CONTRACT6), "state": "frozen (version 6)"}
        m["cue_table"] = R6.cue_table(spec)
        m["flow_drawing"] = {"kind": "stream", "values": stream_values(next(e for e in spec["elements"] if e.get("dynamo"))),
                             "code": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": C.sha256(Path(__file__).resolve())}}
        m["clip"] = Path(m["clip"]).name
        (out_dir / "shot-37.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
        return m


def _card_frames(frames, new: bool):
    """The card alone (no footage, no text), cropped to its panel, as float arrays in delivery px."""
    out = []
    ctx = v10() if new else R6.v6()
    with ctx:
        spec = R6.load(37)
        e = next(q for q in spec["elements"] if q.get("dynamo"))
        x0, y0, x1, y1 = [int(v) for v in e["box"]]
        for i in frames:
            cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
            (draw_card10 if new else R6.draw_card)(cv, spec, e, i / FPS, 1.0)
            crop = cv.crop((S2 * x0, S2 * y0, S2 * x1, S2 * y1)).resize((x1 - x0, y1 - y0), Image.LANCZOS)
            bg = Image.new("RGBA", crop.size, P.hexrgb(K.BG) + (255,))
            bg.alpha_composite(crop)
            out.append(np.asarray(bg.convert("RGB"), dtype=np.float32))
    return out


def proof(out_dir: Path, f0: int, f1: int) -> dict:
    """Revision 2 beside this revision on the frames f0..f1 (the flow is whole and the ring is not yet drawn when f1 is before the
    [currents] cue). For each: the mean absolute change of the card from one frame to the next, and how uneven that series is. A shape that
    appears or vanishes in one frame shows as a spike (the largest change of any one pixel-area in a frame: `worst_block`, the largest
    mean change over any 12 x 12 px block between two frames, 8-bit levels)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = list(range(f0, f1 + 1))
    res = {}
    for name, new in (("revision-2", False), ("v10", True)):
        fr = _card_frames(frames, new)
        series, worst = [], []
        for a, b in zip(fr[:-1], fr[1:]):
            d = np.abs(b - a).mean(axis=2)
            series.append(float(d.mean()))
            h, w = d.shape
            blk = d[:h // 12 * 12, :w // 12 * 12].reshape(h // 12, 12, w // 12, 12).mean(axis=(1, 3))
            worst.append(float(blk.max()))
        s, wv = np.array(series), np.array(worst)
        res[name] = {"frames": [f0, f1], "mean_change": round(float(s.mean()), 4), "change_min": round(float(s.min()), 4),
                     "change_max": round(float(s.max()), 4), "change_max_over_median": round(float(s.max() / max(np.median(s), 1e-9)), 3),
                     "worst_block_median": round(float(np.median(wv)), 2), "worst_block_max": round(float(wv.max()), 2),
                     "worst_block_max_over_median": round(float(wv.max() / max(np.median(wv), 1e-9)), 3)}
        pick = [fr[k] for k in range(0, len(fr), max(1, len(fr) // 8))][:8]
        sheet = np.concatenate(pick, axis=1).astype(np.uint8)
        Image.fromarray(sheet).save(out_dir / f"card-{name}.png")
    (out_dir / "shot-37-flow-proof.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--cues", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    ap.add_argument("--proof", type=Path)
    ap.add_argument("--range", type=int, nargs=2, default=[60, 110])
    a = ap.parse_args(argv)
    if a.proof:
        print(json.dumps(proof(a.proof, *a.range), indent=1))
        return 0
    if a.out:
        print(json.dumps({k: v for k, v in build(a.out).items() if k in ("revision", "clip", "clip_sha256", "frames", "wall_seconds")}))
        return 0
    with v10():
        spec = R6.load(37)
        if a.check:
            errs = R6.check(spec)
            for e in errs:
                print("check:", e)
            print(f"shot 37 ({REVISION}): {'FAILED' if errs else 'ok'}")
            return 1 if errs else 0
        if a.cues:
            print(json.dumps({"cue_table": R6.cue_table(spec), "forced_moves": spec.get("forced_moves", [])}, indent=1))
            return 0
        if a.still:
            a.still.mkdir(parents=True, exist_ok=True)
            for f in a.frame:
                p = a.still / f"{REVISION}-f{f:04d}.png"
                Image.fromarray(M.render_frame(spec, f)).save(p)
                print(p)
            return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
