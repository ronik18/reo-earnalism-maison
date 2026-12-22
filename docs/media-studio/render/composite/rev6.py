#!/usr/bin/env python3
"""Revisions of moving shots for timing v6 (22 December 2026): shot 37, revision shot-37-v6r2 (its first revision, shot-37-v6r1, is kept
and still drawn by this file from its own spec). Maker's state, nothing here is accepted.

  rev6.py 37 --check | --report | --cues | --integrity | --out DIR | --still DIR --frame F   [--spec FILE  another file of shots-v6/]
                                                                                             (run with python -I)

The accepted builds stand by hash and their specs (shots/) and code (moving.py) are not edited: this module reads the revision's own spec
from shots-v6/, binds timing-v6.json and the plain-text line of contract-v5.json (a DRAFT, read only), and calls moving.py's own loader,
checks and build inside `v6()`, which swaps those bindings in and puts them back. Two things are drawn here that moving.py does not draw:

  the card   an inset with a `dynamo` key: one panel that holds the caption and shot 38's own cut-away picture (rollout2.interior38, read
             only), whose outer core turns liquid at the [liquid] cue, carries moving marks along the axis from [flow] and a ring of
             current (teal, no direction drawn) from [currents];
  the chain  a short arrow between two labels (type `chain`).

Every rule is moving.py's (row rule, clearances, legibility, reading tail). One declared difference: a text with `in_card` lies inside the
card's panel, so its overlap with that panel is not a fault; `card_problems` checks instead that it is wholly inside the panel and clear
of the disc.

Revision 2 (independent review of 22 December 2026, findings RV-01 and RV-02) changes the picture through the spec's `dynamo` block and
nothing else, so the first revision's spec still draws the first revision: `cols` (chords and their directions), `dash`, `mark_w`,
`mark_key` (fewer, thicker marks: RV-01), `ring`, `ring_w` and `far_behind` (the ring's far arc is drawn first and the inner core is laid
back over it, the marks pass through the ring, the near arc is drawn last: RV-02). A key that is absent takes the first revision's value.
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
import moving as M      # noqa: E402  (this lane; its accepted behaviour is unchanged outside v6())

C, P, K, B, X, RU = M.C, M.P, M.K, M.B, M.X, M.RU
W, H, FPS, S2 = M.W, M.H, M.FPS, M.S2
ROOT = M.ROOT
TIMING6 = ROOT / "production/audiovisual/earth-stops/timing/timing-v6.json"
TIMING6_SHA256 = "5319d4d1967738514a8c0c6f633de3493b3ff3bb6d25981728beaa1f21aa0152"
CONTRACT5 = ROOT / "production/audiovisual/earth-stops/prove/contract-v5.json"      # DRAFT (not frozen), read only
SPECS = HERE / "shots-v6"
REVISIONS = {37: "shot-37-v6r2"}
SPEC_FILES = {37: "shot-37-r2.json"}
KEPT = {"shot-37.json": "shot-37-v6r1"}      # the first revision: reviewed FIX FIRST (RV-01, RV-02), kept as built, not for the cut
_USE: dict = {}                              # shot -> the file of shots-v6/ bound for the current v6() block
TEAL = K.TEAL
FLOW_RATE = 0.45          # the streaks' speed in the inset, shares of the radius a second (shot 38 runs its own at 0.30)
DASH = (0.16, 0.22)       # a moving mark and the gap after it, shares of the radius
DASH_SPEED = 0.38         # shares of the radius a second
COLS = (-0.40, -0.26, 0.26, 0.40)      # the marks run along four chords parallel to the axis, alternately up and down (shot 38's picture)
RING = (0.47, 0.13)       # the ring of current: half-axes, shares of the radius (a circle round the axis seen from just above its plane)
RING_DRAW_S = 0.7
MARK_W, MARK_KEY = 4.0, 2.0     # first revision: a mark's width and the dark keyline round it, delivery px
RING_W, RING_KEY = 5.5, 2.25    # first revision: the ring's stroke and its keyline, delivery px
CORE_RIM = 0.012                # the inner core's dark seam, shares of the radius: laid back over the far arc with the core


def spec_path6(n):
    return SPECS / _USE.get(n, SPEC_FILES[n])


def revision_of(n: int, name=None) -> str:
    return KEPT.get(name, REVISIONS[n]) if name else REVISIONS[n]


def dyn(e) -> dict:
    """The card's drawing values: the spec's `dynamo` block over the first revision's constants."""
    d = e["dynamo"]
    cols = d.get("cols") or [[x, 1 if j % 2 == 0 else -1] for j, x in enumerate(COLS)]
    return {"cols": [(float(x), float(s)) for x, s in cols], "dash": tuple(d.get("dash", DASH)), "dash_speed": float(d.get("dash_speed", DASH_SPEED)),
            "mark_w": float(d.get("mark_w", MARK_W)), "mark_key": float(d.get("mark_key", MARK_KEY)), "ring": tuple(d.get("ring", RING)),
            "ring_w": float(d.get("ring_w", RING_W)), "ring_key": float(d.get("ring_key", RING_KEY)), "far_behind": bool(d.get("far_behind", False))}


def _phase(spec, action, t):
    """Seconds of motion since the cue's fade-in began, with the speed rising over the entrance (no jump of speed)."""
    s = t - (M.cue(spec, action) - RU.LEAD)
    if s <= 0:
        return 0.0
    return s * s / (2 * RU.RUN) if s < RU.RUN else s - RU.RUN / 2


def dynamo_state(spec, e, t) -> dict:
    d = e["dynamo"]
    return {"fill": P.ease((t - (M.cue(spec, d["liquid"]) - RU.LEAD)) / 0.5),
            "flow": M.fade_in(spec, d["flow"], t), "phase": _phase(spec, d["flow"], t),
            "ring": P.ease((t - (M.cue(spec, d["currents"]) - RU.LEAD)) / RING_DRAW_S)}


def core_tile(r: float, fill: float, phase: float) -> Image.Image:
    """Shot 38's cut-away picture (rollout2.interior38, read only) at the given fill and streak offset, as a 2x RGBA tile of radius r."""
    import rollout2 as R38      # noqa: E402  (vector lane, read only)
    off = FLOW_RATE * phase                       # interior38 moves its streaks by flow * 0.30 * t
    col, alpha, _ = R38.interior38(off / 0.30, float(fill), 1.0 if off > 0 else 0.0)
    rgba = np.dstack([np.clip(col * 255.0 + 0.5, 0, 255).astype(np.uint8), np.clip(alpha * 255.0 + 0.5, 0, 255).astype(np.uint8)])
    size = int(round(rgba.shape[0] * (r * S2) / R38.R38))
    return Image.fromarray(rgba, "RGBA").resize((size, size), Image.LANCZOS)


def core_shares():
    import rollout2 as R38      # noqa: E402
    return R38.CORE_OUT, R38.CORE_IN


def flow_marks(e, st) -> list:
    """The moving marks as polylines in delivery px: short strokes on four chords of the outer core, parallel to the axis."""
    (cx, cy), r = e["c"], float(e["r"])
    out_, _ = core_shares()
    v = dyn(e)
    dash, gap = v["dash"]
    per = dash + gap
    short = max(0.03, 0.5 * v["mark_w"] / r)          # a mark clipped shorter than this by the end of its chord is not drawn
    marks = []
    for j, (xs, sgn) in enumerate(v["cols"]):
        half = math.sqrt(out_ * out_ - xs * xs) * 0.90 - (0.5 * v["mark_w"] / r if v["mark_w"] > MARK_W else 0.0)   # round caps stay inside
        s0 = (sgn * v["dash_speed"] * st["phase"] + 0.37 * j * per) % per
        k = -3
        while True:
            a = -half + s0 + k * per
            k += 1
            if a > half:
                break
            lo, hi = max(a, -half), min(a + dash, half)
            if hi - lo < short:
                continue
            marks.append([(cx + xs * r, cy - lo * r), (cx + xs * r, cy - hi * r)])
    return marks


def ring_points(e, g: float, n: int = 72) -> list:
    """The ring of current as two polylines grown from the far side round both ways to the near side (g 0..1): no direction is implied."""
    (cx, cy), r = e["c"], float(e["r"])
    ra, rb = dyn(e)["ring"]
    a, b = ra * r, rb * r
    m = max(2, int(round(n / 2 * g)) + 1)
    half = [(-math.pi / 2 + math.pi * g * k / (m - 1)) for k in range(m)]            # from the far side (top of the ellipse) ...
    right = [(cx + a * math.cos(th), cy + b * math.sin(th)) for th in half]
    left = [(cx - a * math.cos(th), cy + b * math.sin(th)) for th in half]
    return [right, left]


def ring_arcs(e, g: float, n: int = 72):
    """The ring split at the plane of the picture: (far arcs, near arcs). The far half lies behind the axis (above the centre line on
    screen, the ring being seen from just above its plane), the near half in front of it."""
    cy = e["c"][1]
    far, near = [], []
    for seg in ring_points(e, g, n):
        f = [p for p in seg if p[1] <= cy + 1e-9]
        nr = [p for p in seg if p[1] >= cy - 1e-9]
        if len(f) >= 2:
            far.append(f)
        if len(nr) >= 2:
            near.append(nr)
    return far, near


def inner_core_patch(tl: Image.Image, r: float) -> Image.Image:
    """The tile's inner core with its dark seam, everything else clear: laid back over what was drawn behind the core."""
    from PIL import ImageDraw
    _, in_ = core_shares()
    rr = (in_ + CORE_RIM) * r * S2
    c = tl.width / 2.0
    big = Image.new("L", (tl.width * 2, tl.height * 2), 0)
    ImageDraw.Draw(big).ellipse([2 * (c - rr), 2 * (c - rr), 2 * (c + rr), 2 * (c + rr)], fill=255)
    mask = big.resize(tl.size, Image.LANCZOS)
    out = tl.copy()
    out.putalpha(Image.fromarray((np.asarray(tl.getchannel("A"), dtype=np.float32) * np.asarray(mask, dtype=np.float32) / 255.0 + 0.5).astype(np.uint8)))
    return out


def draw_card(cv, spec, e, t, a):
    x0, y0, x1, y1 = e["box"]
    B.tile(cv, (x0, y0, x1, y1), lambda d, q: d.rounded_rectangle([q((x0, y0)), q((x1, y1))], radius=14 * S2, fill=B.col(K.PANEL, 0.94 * a),
                                                                  outline=B.col(K.LINE, a), width=2 * S2), pad=4)
    st = dynamo_state(spec, e, t)
    tl = core_tile(e["r"], st["fill"], st["phase"])
    if a < 0.999:
        al = np.asarray(tl.getchannel("A"), dtype=np.float32) * a
        tl.putalpha(Image.fromarray(np.clip(al + 0.5, 0, 255).astype(np.uint8)))
    c = e["c"]
    dest = (int(round(S2 * c[0] - tl.width / 2.0)), int(round(S2 * c[1] - tl.height / 2.0)))
    cv.alpha_composite(tl, dest=dest)
    v = dyn(e)
    mw, mk, rw, rk = v["mark_w"], v["mark_w"] + 2 * v["mark_key"], v["ring_w"], v["ring_w"] + 2 * v["ring_key"]

    def marks():
        if st["flow"] > 0.003:
            segs = flow_marks(e, st)
            for seg in segs:
                B.poly(cv, seg, K.BG, 0.75 * st["flow"] * a, mk)
            for seg in segs:
                B.poly(cv, seg, K.INK, st["flow"] * a, mw)

    def ring(segs):
        for seg in segs:
            B.poly(cv, seg, K.BG, 0.8 * a, rk)
        for seg in segs:
            B.poly(cv, seg, TEAL, a, rw)
    if not v["far_behind"]:                      # the first revision: marks, then the whole ring in front of everything
        marks()
        if st["ring"] > 0.003:
            ring(ring_points(e, st["ring"]))
        return
    far, near = ring_arcs(e, st["ring"]) if st["ring"] > 0.003 else ([], [])
    ring(far)                                    # behind the axis: the inner core hides its middle
    if far:
        cv.alpha_composite(inner_core_patch(tl, e["r"]), dest=dest)
    marks()                                      # the flow passes through the ring: in front of its far arc, behind its near arc
    ring(near)


def draw_chain(cv, e, a):
    if a <= 0.003:
        return
    p0, p1 = tuple(e["from"]), tuple(e["to"])
    hl = float(e.get("head", 12.0))
    B.poly(cv, [p0, (p1[0], p1[1] - hl * 0.6)], K.INK, a, float(e.get("w", 3)))
    B.tile(cv, (p1[0] - hl, p1[1] - hl - 2, p1[0] + hl, p1[1] + 2),
           lambda d, q: d.polygon([q(p1), q((p1[0] - hl * 0.7, p1[1] - hl)), q((p1[0] + hl * 0.7, p1[1] - hl))], fill=B.col(K.INK, a)))


@M.plain_hyphen_for
def canvas6(spec: dict, i: int) -> Image.Image:
    """moving.canvas with the card and the chain added; every other element is drawn by moving.py's own calls, in its order."""
    t = i / FPS
    cv = Image.new("RGBA", (S2 * W, S2 * H), (0, 0, 0, 0))
    M.draw_tile(cv, spec, t)
    for _, b, a in M.panels(spec, t):
        B.tile(cv, b, lambda d, q, b=b, a=a: d.rounded_rectangle([q((b[0], b[1])), q((b[2], b[3]))], radius=10 * S2, fill=B.col(K.PANEL, 0.92 * a),
                                                                  outline=B.col(K.LINE, a), width=2 * S2), pad=4)
    for e in spec["elements"]:
        ty = e["type"]
        a = M.alpha_of(spec, e, t)
        if ty == "marker":
            c, ok = M.screen(spec, i, e["lon"], e["lat"])
            if ok:
                B.disc(cv, c, e["r"] + 4, K.BG, a * 0.9)
                B.disc(cv, c, e["r"], None, a, K.INK, 4)
                B.disc(cv, c, e["r"] * 0.38, K.INK, a)
        elif ty == "geoarrow":
            M.geo_arrow(cv, spec, e, t, i)
        elif ty == "leader":
            p0, p1 = M.leader_ends(spec, e, i)
            B.poly(cv, [p0, p1], K.BG, 0.7 * a, 7)                 # a dark keyline: this leader crosses the cut-away picture
            B.poly(cv, [p0, p1], K.INK, a, 3)
            if e.get("dot_key"):                                   # the end dot lies on the ring: a dark edge keeps it a dot, not a gap
                B.disc(cv, p1, 5 + float(e["dot_key"]), K.BG, 0.8 * a)
            B.disc(cv, p1, 5, K.INK, a)
        elif ty == "inset":
            if e.get("dynamo"):
                draw_card(cv, spec, e, t, a)
            else:
                M.draw_inset(cv, e, a)
        elif ty == "chain":
            draw_chain(cv, e, a)
        elif ty == "marks":
            ma, pts = M.marks_state(spec, e, t)
            for q in pts:
                B.disc(cv, q, e["r"], e.get("colour", K.INK), ma)
    lay = P.Layer()
    for p in M.text_prims(spec, t):
        lay.draw(p)
    cv.alpha_composite(lay.marks)
    cv.alpha_composite(lay.hud)
    return cv


_GEOM0 = M.inset_geom


def inset_geom6(e):
    return tuple(float(v) for v in e["box"]) if "box" in e else _GEOM0(e)


def card_problems(spec) -> list:
    """A text declared `in_card` is wholly inside its card's panel (8 px) and clear of the disc's square (6 px), on the last frame."""
    out = []
    t = int(spec["frames"]) / FPS - 1e-6
    for card in spec["elements"]:
        if card.get("dynamo"):
            x0, y0, x1, y1 = card["box"]
            (cx, cy), r = card["c"], float(card["r"])
            if cx - r < x0 + 8 or cx + r > x1 - 8 or cy - r < y0 + 8 or cy + r > y1 - 8:
                out.append("the cut-away picture is not inside its card")
    for e in spec["elements"]:
        if not e.get("in_card"):
            continue
        card = next(q for q in spec["elements"] if q["id"] == e["in_card"])
        x0, y0, x1, y1 = card["box"]
        (cx, cy), r = card["c"], float(card["r"])
        for p in M.element_prims(spec, e, t):
            b = P.text_box(p)
            if b[0] < x0 + 8 or b[1] < y0 + 8 or b[2] > x1 - 8 or b[3] > y1 - 8:
                out.append(f"{p['key']} {tuple(round(v) for v in b)} is not wholly inside its card {tuple(card['box'])}")
            if b[3] > cy - r - 6 and b[1] < cy + r + 6 and b[2] > cx - r - 6 and b[0] < cx + r + 6:
                out.append(f"{p['key']} stands on the cut-away picture")
        if cx - r < x0 + 8 or cx + r > x1 - 8 or cy + r > y1 - 8:
            out.append("the cut-away picture is not inside its card")
    return out


@contextlib.contextmanager
def v6(name=None):
    """moving.py bound to timing v6, the revision specs and contract v5's plain-text line; everything is put back on exit.
    `name` binds a kept revision's file of shots-v6/ (see KEPT) in place of the current one."""
    if C.sha256(TIMING6) != TIMING6_SHA256:
        raise RuntimeError(f"{TIMING6.name} is not the file this revision was made for (sha256 differs)")
    keep = (M.spec_path, C.TIMING, M.CONTRACT, M.canvas, M.inset_geom, X._overlap)
    overlap0 = X._overlap

    def overlap6(a, b):
        for big, small in ((a, b), (b, a)):
            if small[0] >= big[0] and small[1] >= big[1] and small[2] <= big[2] and small[3] <= big[3] and _is_card(big):
                return False                       # a text inside a card's panel (card_problems checks its place)
        return overlap0(a, b)
    M.spec_path, C.TIMING, M.CONTRACT, M.canvas, M.inset_geom, X._overlap = spec_path6, TIMING6, CONTRACT5, canvas6, inset_geom6, overlap6
    M._SENT.clear()
    use0 = dict(_USE)
    if name:
        _USE.update({n: name for n in SPEC_FILES})
    try:
        yield M
    finally:
        M.spec_path, C.TIMING, M.CONTRACT, M.canvas, M.inset_geom, X._overlap = keep
        _USE.clear()
        _USE.update(use0)
        M._SENT.clear()
        M._FRAME.clear()


_CARDS: set = set()


def _is_card(box) -> bool:
    """The box is a card's panel (moving.placement_problems grows the first box of a pair by 1 px before it compares)."""
    return any(all(abs(float(u) - v) <= 1.0 + 1e-6 for u, v in zip(box, c)) for c in _CARDS)


def load(n: int) -> dict:
    """Call inside v6()."""
    spec = M.load(n)
    want = revision_of(n, _USE.get(n))
    if spec.get("revision") != want:
        raise RuntimeError(f"shots-v6/{spec_path6(n).name} is not revision {want}")
    _CARDS.clear()
    _CARDS.update(tuple(float(v) for v in e["box"]) for e in spec["elements"] if e.get("box"))
    return spec


def check(spec) -> list:
    return M.check(spec) + card_problems(spec)


def cue_table(spec) -> list:
    """For every element that arrives on a cue: the first frame it shows (alpha 0.05 or more), the first frame it is whole, its cue frame
    and the frame its anchor word starts on (timing v6), and the whole frames left to the cut."""
    nf = int(spec["frames"])
    rows = []

    def first(fn, lim):
        return next((i for i in range(nf) if fn(i / FPS) >= lim), None)
    things = []
    for e in spec["elements"]:
        if e.get("dynamo"):
            d = e["dynamo"]
            things += [("outer core drawn as liquid", d["liquid"], lambda t, e=e: dynamo_state(spec, e, t)["fill"]),
                       ("marks moving in the outer core", d["flow"], lambda t, e=e: dynamo_state(spec, e, t)["flow"]),
                       ("ring of current", d["currents"], lambda t, e=e: dynamo_state(spec, e, t)["ring"])]
        elif e.get("cue"):
            name = " ".join(e["lines"]) if e.get("lines") else e["id"]
            things.append((f"{e['type']} '{name}'", e["cue"], lambda t, e=e: M.alpha_of(spec, e, t)))
    for name, action, fn in things:
        c = next(c for c in spec["cues"] if c["action"] == action)
        full = first(fn, 0.999)
        rows.append({"element": name, "cue": action, "anchor": c["anchor"], "first_shown_frame": first(fn, 0.05), "whole_from_frame": full,
                     "cue_frame": round(c["t"] * FPS, 1), "word_frame": None if c.get("word_t") is None else round(c["word_t"] * FPS, 1),
                     "whole_frames_to_the_cut": None if full is None else nf - full})
    return rows


def build(n: int, out_dir: Path, name=None) -> dict:
    with v6(name):
        spec = load(n)
        errs = card_problems(spec)
        if errs:
            raise RuntimeError("; ".join(errs))
        m = M.build(spec, out_dir)
        m["revision"] = revision_of(n, name)
        m["supersedes_nothing"] = "the accepted build stands by hash; this is a new revision for timing v6"
        m["contract_line_from"] = {"path": str(CONTRACT5.relative_to(ROOT)), "sha256": C.sha256(CONTRACT5), "state": "draft, not frozen"}
        m["cue_table"] = cue_table(spec)
        m["clip"] = Path(m["clip"]).name
        (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
        return m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int, choices=sorted(REVISIONS))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--cues", action="store_true")
    ap.add_argument("--integrity", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    ap.add_argument("--spec", help="a file name in shots-v6/ other than the shot's current revision (a kept revision)")
    a = ap.parse_args(argv)
    rev = revision_of(a.shot, a.spec)
    if a.out:
        print(json.dumps({k: v for k, v in build(a.shot, a.out, a.spec).items() if k in ("revision", "clip", "clip_sha256", "frames", "wall_seconds")}))
        return 0
    with v6(a.spec):
        spec = load(a.shot)
        if a.check:
            errs = check(spec)
            for e in errs:
                print("rev6 check:", e)
            print(f"shot {a.shot} ({rev}): {'FAILED' if errs else 'ok'}")
            return 1 if errs else 0
        if a.cues:
            print(json.dumps({"cue_table": cue_table(spec), "retime_log": spec.get("retime_log", []), "forced_moves": spec.get("forced_moves", [])}, indent=1))
            return 0
        if a.report:
            print(json.dumps({"text": M.text_distances(spec, M.frames_to_check(spec)), "rows": M.rows(spec), "densest": M.densest(spec),
                              "cues": [(c["action"], c["t"], c.get("word_t")) for c in spec["cues"]]}, indent=1))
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
