#!/usr/bin/env python3
"""Revisions of moving shots for timing v7 (22 December 2026): shot 07, revision shot-07-r2. Maker's state, nothing here is accepted.

  rev7.py 7 --check | --table | --integrity | --out DIR | --measure CLIP | --still DIR --frame F ...      (run with python -I)

Revision 1 of shot 07 (shots/shot-07.json, built 19 December) was sent back by the independent clip review of 22 December
(docs/media-studio/render/evidence/clip-review-shot07-r1-20261222.md): the overlay's timing broke look spec 7 in three places. Revision 2
changes the overlay's timing and nothing else; no plate frame is rendered again. Its spec is a new file, shots-v7/shot-07-r2.json, so
revision 1's spec, clip and records stand as they were built.

This module binds moving.py to that spec, to timing-v7.json and to the frozen contract-v5.json inside `v7()`, and puts the bindings back.
The drawing and every rule are moving.py's. Revision 2 uses four spec keys, three of them added to moving.py for it (absent, each leaves
a shot exactly as it was):

  out            (already there) the cue a label leaves on. 'ground: stopped' now leaves on [ground's], 'air: drifting east, illustrative'
                 on [1,674], and the east arrow before [equator], so the equator line is not drawn over the arrow's head.
  delay_s        an element enters this long after its cue (moving.arrival_delay): the time-lapse label, which has no word of its own,
                 follows the readout by half a second instead of arriving in the same frame.
  panel_grow_s   a shared panel moves to its larger box over this long (moving.group_box) instead of in one frame.
  sweep_s        a drawn path takes this long from its cue (moving.sweep): the equator line, cued on the shot's last word, is whole
                 before the cut.

`whole_table` is the review's own measure, from the builder's values: for each element the first frame it shows, the first and the last
frame it is whole, the seconds whole, and the frames between its entry and its word. `measure` writes the measure record a moving build
carries (moving_measure.py's, run on this revision) with the same table read back from the encoded clip's pixels.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import moving as M      # noqa: E402  (this lane)

C, P, K, X, RU = M.C, M.P, M.K, M.X, M.RU
W, H, FPS = M.W, M.H, M.FPS
ROOT = M.ROOT
TIMING7 = ROOT / "production/audiovisual/earth-stops/timing/timing-v7.json"
TIMING7_SHA256 = "0eaf4895c05f99fde979d00dae9a10a0752f3e6be2ff549326805ebdf0cc6207"
CONTRACT5 = ROOT / "production/audiovisual/earth-stops/prove/contract-v5.json"      # frozen, read only
REVIEW = "docs/media-studio/render/evidence/clip-review-shot07-r1-20261222.md"
SPECS = HERE / "shots-v7"
REVISIONS = {7: "shot-07-r2"}
SPEC_FILES = {7: "shot-07-r2.json"}
WHOLE = 0.96            # an element is whole at this strength or more: the level that gives the review's own counts on revision 1 (23 to 28, 41 to 71)
SHOWN = RU.VISIBLE      # 0.05: the lane's own level for "on screen"
DRAWN = 0.003           # a drawn path shows from its first drawn piece (moving.geo_arrow draws nothing under this)
READ_S = RU.READ_S      # look spec 7: 1.5 s fully visible


def spec_path7(n):
    return SPECS / SPEC_FILES[n]


@contextlib.contextmanager
def v7():
    """moving.py bound to timing v7, the revision's spec and contract v5; everything is put back on exit."""
    if C.sha256(TIMING7) != TIMING7_SHA256:
        raise RuntimeError(f"{TIMING7.name} is not the file this revision was made for (sha256 differs)")
    keep = (M.spec_path, C.TIMING, M.CONTRACT)
    M.spec_path, C.TIMING, M.CONTRACT = spec_path7, TIMING7, CONTRACT5
    M._SENT.clear()
    try:
        yield M
    finally:
        M.spec_path, C.TIMING, M.CONTRACT = keep
        M._SENT.clear()
        M._FRAME.clear()


def load(n: int) -> dict:
    """Call inside v7()."""
    spec = M.load(n)
    if spec.get("revision") != REVISIONS[n]:
        raise RuntimeError(f"shots-v7/{spec_path7(n).name} is not revision {REVISIONS[n]}")
    return spec


# ------------------------------------------------------------------ the review's measure, from the builder's own values
def strength(spec, e, t) -> float:
    """0..1: how much of the element is on screen at t. A text: its alpha. A drawn path: the drawn share of its length times its alpha."""
    if e["type"] == "geoarrow" and e.get("done"):
        return M.sweep(spec, e["cue"], e["done"], t, e.get("sweep_s")) * M.fade_out(spec, e.get("out"), t)
    return M.alpha_of(spec, e, t)


def name_of(e) -> str:
    return " ".join(e["lines"]) if e.get("lines") else {"east": "east arrow on the equator", "equator": "equator line"}.get(e["id"], e["id"])


def runs(flags) -> list:
    out, a = [], None
    for i, f in enumerate(list(flags) + [False]):
        if f and a is None:
            a = i
        if not f and a is not None:
            out.append((a, i - 1))
            a = None
    return out


def row_from(name, e, spec, s, drawn=DRAWN) -> dict:
    """One row of the table from the element's strength on every frame (`drawn`: the level a drawn path counts as shown from)."""
    nf = len(s)
    c = next(c for c in spec["cues"] if c["action"] == e["cue"])
    word = None if c.get("word_t") is None else float(c["word_t"])
    whole = max(runs([v >= WHOLE for v in s]), key=lambda r: r[1] - r[0], default=None)
    shown = [i for i in range(nf) if s[i] >= (SHOWN if e.get("lines") else drawn)]
    entry_s = float(c["t"]) + M.arrival_delay(e)
    return {"element": name, "id": e["id"], "kind": "text" if e.get("lines") else "shape", "cue": c["action"], "anchor": c["anchor"],
            "word_s": word, "word_frame": None if word is None else round(word * FPS, 1),
            "entry_s": round(entry_s, 4), "entry_frame": round(entry_s * FPS, 1), "delay_after_cue_s": M.arrival_delay(e),
            "cue_minus_word_frames": None if word is None else round((float(c["t"]) - word) * FPS, 2),
            "first_shown_frame": shown[0] if shown else None, "last_shown_frame": shown[-1] if shown else None,
            "first_whole_frame": None if whole is None else whole[0], "last_whole_frame": None if whole is None else whole[1],
            "frames_whole": 0 if whole is None else whole[1] - whole[0] + 1,
            "seconds_whole": 0.0 if whole is None else round((whole[1] - whole[0] + 1) / FPS, 3),
            "whole_to_the_cut": whole is not None and whole[1] == nf - 1}


def whole_table(spec) -> list:
    nf = int(spec["frames"])
    return [row_from(name_of(e), e, spec, [strength(spec, e, i / FPS) for i in range(nf)]) for e in spec["elements"] if e.get("cue")]


def first_frames(table) -> list:
    """(first shown frame, [elements]) in order: the frames on which something new comes on screen."""
    by = {}
    for r in table:
        if r["first_shown_frame"] is not None:
            by.setdefault(r["first_shown_frame"], []).append(r["id"])
    return sorted(by.items())


def panel_steps(spec) -> dict:
    """The largest move of any edge of each panel between two frames while it is on screen (px): a panel that takes a second line in one
    frame moves its lower edge by a whole line."""
    nf = int(spec["frames"])
    prev, worst = {}, {}
    for i in range(nf):
        now = {eid: b for eid, b, a in M.panels(spec, i / FPS) if a >= 0.02}
        for eid, b in now.items():
            if eid in prev:
                d = max(abs(u - v) for u, v in zip(b, prev[eid]))
                if d > worst.get(eid, (0.0, 0))[0]:
                    worst[eid] = (round(d, 2), i)
            worst.setdefault(eid, (0.0, i))
        prev = now
    return {k: {"largest_edge_move_px": v[0], "frame": v[1]} for k, v in worst.items()}


def timing_findings(spec) -> list:
    """What the review found against look spec 7, as tests of this revision: empty when none of it is left."""
    out = []
    tab = whole_table(spec)
    for r in tab:
        if r["kind"] == "text" and r["seconds_whole"] < READ_S - 1e-9:
            out.append(f"'{r['element']}' is whole for {r['seconds_whole']} s, under {READ_S} s")
        if r["word_s"] is not None and abs(r["cue_minus_word_frames"]) > 2.0:
            out.append(f"cue {r['cue']} is {r['cue_minus_word_frames']} frames from its word")
    ff = first_frames(tab)
    for (f0, a), (f1, b) in zip(ff, ff[1:]):
        if (f1 - f0) / FPS < RU.EVENT_GAP - 1e-9:
            out.append(f"{a} and {b} first show {f1 - f0} frames apart (under {RU.EVENT_GAP} s)")
    for f0, ids in ff:
        if len(ids) > 1:
            out.append(f"{ids} first show on the same frame ({f0})")
    for eid, v in panel_steps(spec).items():
        if v["largest_edge_move_px"] > 24.0:
            out.append(f"panel {eid} moves an edge {v['largest_edge_move_px']} px in one frame (frame {v['frame']})")
    return out


def check(spec) -> list:
    return M.check(spec) + timing_findings(spec)


# ------------------------------------------------------------------ the same table read from pixels
def core_masks(spec) -> dict:
    """element id -> (boolean mask (1080p) of the pixels its text or line covers when whole, less the pixels a text also covers; the frame it
    was drawn at)."""
    nf = int(spec["frames"])
    masks = {}
    for e in spec["elements"]:
        if not e.get("cue"):
            continue
        s = [strength(spec, e, i / FPS) for i in range(nf)]
        i = max(range(nf), key=lambda k: (s[k], k))
        if e.get("lines"):
            lay = P.Layer()
            with P.plain_hyphen(bool(spec.get("plain_hyphen"))):
                for p in M.element_prims(spec, e, i / FPS):
                    lay.draw(dict(p, alpha=1.0))
            a = np.maximum(np.asarray(lay.marks)[..., 3], np.asarray(lay.hud)[..., 3]).astype(np.float32) / 255.0
        else:
            cv = Image.new("RGBA", (M.S2 * W, M.S2 * H), (0, 0, 0, 0))
            with P.plain_hyphen(bool(spec.get("plain_hyphen"))):
                M.geo_arrow(cv, spec, dict(e, keyline=None), i / FPS, i)
            a = np.asarray(cv)[..., 3].astype(np.float32) / 255.0
        masks[e["id"]] = (a.reshape(H, 2, W, 2).mean(axis=(1, 3)) >= 0.97, i, bool(e.get("lines")))
    out = {}
    for k, (m, i, is_text) in masks.items():
        others = np.zeros_like(m)
        for k2, (m2, _, text2) in masks.items():
            if k2 != k and (is_text or text2):       # two drawn paths may share a path (the arrow and the equator line): they are not on screen whole together
                others |= m2
        out[k] = (m & ~_grow(others, 3), i)
    return out


def _grow(m, n):
    out = m.copy()
    for _ in range(n):
        out[1:] |= out[:-1].copy()
        out[:-1] |= out[1:].copy()
        out[:, 1:] |= out[:, :-1].copy()
        out[:, :-1] |= out[:, 1:].copy()
    return out


def _luma(a):
    a = a.astype(np.float32)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def pixel_table(spec, frames) -> list:
    """whole_table measured on pictures (1080p RGB frames, one per frame of the shot, taken in order: an array, a list or a generator): on
    the pixels an element covers, how far the picture has moved from the plate toward the element's own colour, as a share (the plate is
    the input frame at that time)."""
    nf = int(spec["frames"])
    masks = core_masks(spec)
    els = [e for e in spec["elements"] if e.get("cue")]
    cols = {e["id"]: float(_luma(np.array(P.hexrgb(e.get("colour", K.INK)), np.float32)[None])[0]) for e in els}
    s = {e["id"]: [] for e in els}
    for i, fr in zip(range(nf), frames):
        plate = _luma(M.plate_layer(spec, i))
        got = _luma(np.asarray(fr))
        for e in els:
            m = masks[e["id"]][0]
            pl, col = plate[m], cols[e["id"]]
            den = float(np.abs(col - pl).mean())
            s[e["id"]].append(0.0 if den < 1.0 else float(((got[m] - pl) * np.sign(col - pl)).mean()) / den)
    rows = []
    for e in els:
        r = row_from(name_of(e), e, spec, s[e["id"]], SHOWN)
        r["pixels_measured"] = int(masks[e["id"]][0].sum())
        if not e.get("lines"):          # two drawn paths share the equator: the first drawn piece of one is not told from the other by its pixels
            r["first_shown_frame"] = r["last_shown_frame"] = None
        rows.append(r)
    return rows


# ------------------------------------------------------------------ build and measure
def brief(tab) -> list:
    keys = ("element", "cue", "word_frame", "entry_frame", "cue_minus_word_frames", "first_shown_frame", "first_whole_frame", "last_whole_frame",
            "frames_whole", "seconds_whole", "whole_to_the_cut")
    return [{k: r[k] for k in keys} for r in tab]


def build(n: int, out_dir: Path) -> dict:
    with v7():
        spec = load(n)
        errs = timing_findings(spec)
        if errs:
            raise RuntimeError("; ".join(errs))
        m = M.build(spec, out_dir)
        m["revision"] = REVISIONS[n]
        m["revision_of"] = {"revision": "shot-07-r1", "spec": "docs/media-studio/render/composite/shots/shot-07.json",
                            "sent_back_by": REVIEW, "findings_answered": ["C07-01", "C07-02", "C07-03", "C07-04", "C07-07"],
                            "note": "revision 1's spec, clip and records are unchanged; this is a new revision, maker's state, not accepted"}
        m["contract_read"] = {"path": str(CONTRACT5.relative_to(ROOT)), "sha256": C.sha256(CONTRACT5)}
        m["whole_table"] = whole_table(spec)
        m["first_shown_frames"] = first_frames(m["whole_table"])
        m["panel_steps"] = panel_steps(spec)
        (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
        return m


def measure(n: int, clip: Path) -> dict:
    """The measure record: moving_measure.py's measures of the encoded clip for this revision, and the whole-frames table read from the
    encoded clip's pixels beside the builder's own."""
    import moving_measure as MM      # noqa: E402  (this lane)
    with v7():
        spec = load(n)
        enc = X.decode(clip)
        keep, argv = X.decode, sys.argv
        X.decode = lambda p: enc
        buf = io.StringIO()
        try:
            sys.argv = ["moving_measure.py", str(n), str(clip)]
            with contextlib.redirect_stdout(buf):
                MM.main()
        finally:
            X.decode, sys.argv = keep, argv
        out = json.loads(buf.getvalue())
        out["revision"] = REVISIONS[n]
        out["clip"] = M.clip_record_path(clip)
        out["clip_sha256"] = C.sha256(clip)
        out["whole_rule"] = (f"an element is whole on a frame when its strength is {WHOLE} or more; shown at {SHOWN} or more. Builder: its alpha "
                             "(a drawn path: the drawn share times its alpha). Pixels: on the pixels the element covers, the share of the way "
                             "from the plate to the element's colour, on the decoded clip.")
        out["whole_table_builder"] = brief(whole_table(spec))
        out["whole_table_pixels_of_the_encoded_clip"] = brief(pixel_table(spec, enc))
        out["first_shown_frames_builder"] = first_frames(whole_table(spec))
        out["panel_steps"] = panel_steps(spec)
        out["look_spec_7_findings_left"] = timing_findings(spec)
        return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int, choices=sorted(REVISIONS))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--table", action="store_true")
    ap.add_argument("--integrity", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--measure", type=Path)
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    a = ap.parse_args(argv)
    rev = REVISIONS[a.shot]
    if a.out:
        m = build(a.shot, a.out)
        print(json.dumps({k: m[k] for k in ("revision", "clip", "clip_sha256", "frames", "wall_seconds")}))
        return 0
    if a.measure:
        out = measure(a.shot, a.measure)
        a.measure.with_name(f"shot-{a.shot:02d}.measure.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({"whole_table_pixels": out["whole_table_pixels_of_the_encoded_clip"], "integrity": out["integrity_after_encoding"]}))
        return 0
    with v7():
        spec = load(a.shot)
        if a.check:
            errs = check(spec)
            for e in errs:
                print("rev7 check:", e)
            print(f"shot {a.shot} ({rev}): {'FAILED' if errs else 'ok'}")
            return 1 if errs else 0
        if a.table:
            tab = whole_table(spec)
            print(json.dumps({"whole_table": brief(tab), "first_shown_frames": first_frames(tab), "panel_steps": panel_steps(spec),
                              "retime_log": spec.get("retime_log", []), "forced_moves": spec.get("forced_moves", []),
                              "densest": M.densest(spec)}, indent=1))
            return 0
        if a.integrity:
            print(json.dumps(M.integrity(spec, M.frames_to_check(spec))))
            return 0
        if a.still:
            a.still.mkdir(parents=True, exist_ok=True)
            for f in a.frame:
                p = a.still / f"{rev}-f{f:04d}.png"
                Image.fromarray(M.render_frame(spec, f)).save(p)
                print(p)
            return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
