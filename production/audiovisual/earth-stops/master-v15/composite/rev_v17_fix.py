#!/usr/bin/env python3
"""V17 composite fixes for the review of master 4f2313eebf14 (docs/media-studio/direction/earth/full-master-review-4f2313eebf14-20261224.md).
Each shot is built by the driver that built the clip in use, with one change patched in this process.  Maker's state: nothing
here accepts a clip.  No engine, spec or credit rule under docs/ is edited; specs are written to specs/v17.

    rev_v17_fix.py N --out DIR                      N in 1 2 4 13 26 29 37 43      (python -B)
    rev_v17_fix.py N --still DIR --frame F..        the same patch, stills only (credit lines are not filtered in stills)
    rev_v17_fix.py N --check

  1, 2, 4  D05  a faint dashed parallel of latitude under every eastward arrow on a globe.  The arrows already followed their
                latitude (the camera is rolled by Earth's tilt); the parallel is now drawn so that this can be seen.
  4        D04  the three small Earths stand dimmed from the first frame and each lights on its cue.
  13, 29   D17  a text panel that grows to take more words grows over a third of a second instead of one step, before the new
                words begin to fade in.
  26       D18  the credit block 45 px lower, clear of the Sun arrow.
  37       D18  the 'electric currents' leader 12 px further from 'schematic, not to scale' (both its ends move right).
  43       D12  the heading on a panel like the case tag's: the bulge band passes behind the panel, not through the words.
           D18  the 'far side' leader ends on the upper part of the far-side arc instead of crossing the globe.
"""
import importlib.util
import json
import math
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
COMP = ROOT / "docs/media-studio/render/composite"
sys.path[:0] = [str(COMP), str(COMP.parent / "vector"), str(HERE)]
SPECS = HERE / "specs/v17"
SHOTS = (1, 2, 4, 13, 26, 29, 37, 43)
PARALLEL_ALPHA = 0.55
DIM_EARTH = 0.42
LEAD_DEG, TAIL_DEG = 24, 14        # how far the parallel runs behind an arrow's tail and past its head (never the whole circle: the night side is black and text stands on it)
GROW_S = 0.33


def write_json(path: Path, value) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, indent=1, ensure_ascii=False) + "\n"
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")
    return path


def load_by_path(name: str, path: Path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ D05, D04
def dashed(B, cv, pts, colour, a, width=2.0, dash=10.0, gap=9.0):
    """A dashed line along the polyline `pts` (delivery pixels), the dash phase carried across its corners."""
    phase = 0.0
    for p0, p1 in zip(pts, pts[1:]):
        length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        d = 0.0
        while d < length - 1e-6:
            on = phase < dash
            step = min((dash if on else dash + gap) - phase, length - d)
            if on:
                q = [(p0[0] + (p1[0] - p0[0]) * u / length, p0[1] + (p1[1] - p0[1]) * u / length) for u in (d, d + step)]
                B.poly(cv, q, colour, a, width)
            d += step
            phase = (phase + step) % (dash + gap)


def facing_runs(points):
    run = []
    for p, ok in points:
        if ok:
            run.append(p)
        else:
            if len(run) > 1:
                yield run
            run = []
    if len(run) > 1:
        yield run


def span(lon0, lon1):
    a, b = float(lon0) - LEAD_DEG, float(lon1) + TAIL_DEG
    n = max(2, int((b - a) / 2.0))
    return [a + (b - a) * k / n for k in range(n + 1)]


def patch_parallels_moving():
    """Shots 1 and 2: the parallel of an arrow's latitude, faint and dashed, from behind its tail to past its head, drawn under it.
    moving.py draws the arrows of shot 1; shot 2's are drawn by pkgd.geo_arrow, put in place by pkgd.ctx, so both are wrapped."""
    import moving as V
    import pkgd as D

    def wrap(draw):
        def with_parallel(cv, spec, e, t, i):
            a = V.alpha_of(spec, e, t)
            if a > 0.003 and "lat" in e and not e.get("headless"):
                if e.get("done"):
                    a = V.fade_out(spec, e.get("out"), t)
                fi = (int(round(V.cue(spec, e["cue"]) * V.FPS)) if e.get("cue") else 0) if e.get("locked") else i
                fi = min(max(fi, 0), int(spec["frames"]) - 1)
                for run in facing_runs([V.screen(spec, fi, lon, e["lat"]) for lon in span(e["lon0"], e["lon1"])]):
                    dashed(V.B, cv, run, V.K.INK, PARALLEL_ALPHA * a, 2.5, 12.0, 8.0)
            draw(cv, spec, e, t, i)
        return with_parallel

    V.geo_arrow = wrap(V.geo_arrow)
    D.geo_arrow = wrap(D.geo_arrow)


def patch_shot4():
    """D04: the pictures of the three Earths are never below DIM_EARTH.  D05: parallels under the arrows of the small Earths."""
    import openend as O
    from PIL import Image
    alpha, plate, shapes = O.earth_alpha, O.plate_04, O.shapes_04

    def dim(spec, e, t):
        return DIM_EARTH + (1.0 - DIM_EARTH) * alpha(spec, e, t)

    def plate_dim(spec, j):
        O.earth_alpha = dim
        try:
            return plate(spec, j)
        finally:
            O.earth_alpha = alpha

    def shapes_lines(spec, j):
        t = j / O.FPS
        under = Image.new("RGBA", (O.S2 * O.W, O.S2 * O.H), (0, 0, 0, 0))
        er = spec["earths"]
        for e in er["items"]:
            a = alpha(spec, e, t)
            if a <= 0.003 or e["mode"] == "still":
                continue
            (cx, _, r), *_ = O.tile_geometry(spec)
            x0, x1 = (O.to_tile(spec, e, (cx + float(v) * r, 0))[0] for v in er["arrow_span"])
            reach = 0.3 * float(er["radius_px"])
            runs = []
            eq = [p for run in facing_runs([O.V.screen(O.MV1_SPEC, 0, float(lon), 0.0) for lon in range(-180, 181, 2)]) for p in run]
            eq = sorted(q for q in (O.to_tile(spec, e, p) for p in eq) if x0 - reach <= q[0] <= x1 + 0.4 * reach)
            la = a * min(1.0, 2.0 * O.earth_rate(spec, e, j))
            if len(eq) > 1:
                runs.append((eq, la))
            if e["mode"] == "stop":
                fe = int(round(O.V.word_t(spec, e["stop_word"]) * O.FPS)) + int(e.get("stop_after_frames", 1))
                fa = O.P.ease((j - (fe + 2)) / 8.0) * a
                for f in e["flow_arrows"]:
                    pts = [O.V.screen(O.MV1_SPEC, O.MV1_LAST - 1, lon, float(f["lat"])) for lon in span(f["lon0"], f["lon1"])]
                    runs += [([O.to_tile(spec, e, p) for p in run], fa) for run in facing_runs(pts)]
            for pts, alpha_ in runs:
                if alpha_ > 0.003:
                    dashed(O.B, under, pts, O.K.INK, PARALLEL_ALPHA * alpha_, 2.0, 7.0, 5.0)
        under.alpha_composite(shapes(spec, j))
        return under

    O.plate_04, O.shapes_04 = plate_dim, shapes_lines


# ------------------------------------------------------------------ D17
def patch_shot13():
    """The shared panel of 'Not modelled: ...' takes each later piece over GROW_S (moving.group_box, panel_grow_s)."""
    import moving as V
    source = V.spec_path
    spec = json.loads(source(13).read_text(encoding="utf-8"))
    for e in spec["elements"]:
        if e["id"] in ("nm2", "nm3", "nm4"):
            e["panel_grow_s"] = GROW_S
    spec["notes"] = list(spec.get("notes") or []) + ["V17 (D17): the panel grows to each later piece over 0.33 s; words and places unchanged."]
    mine = write_json(SPECS / "shot-13-base.json", spec)
    V.spec_path = lambda k: mine if int(k) == 13 else source(k)
    eased = V.group_box

    def ahead(spec, live, t):
        """The growth to a later piece is finished before the piece's first word begins to fade in (cue minus LEAD), so no word ever
        stands past the panel's edge.  The words themselves and their timing are unchanged."""
        members = [e for e in spec["elements"] if live and e.get("panel_group") == live[0][0].get("panel_group")]
        if not any(e.get("panel_grow_s") for e in members):
            return eased(spec, live, t)
        pad = max(e.get("pad", 16) for e in members)
        held, box = [], None
        for e in sorted(members, key=lambda e: V.cue(spec, e.get("cue")) if e.get("cue") else -1.0):
            begins = V.cue(spec, e["cue"]) - V.RU.LEAD if e.get("cue") else -1.0
            held = held + V.element_prims(spec, e, begins + 2.0)
            full = V.panel_box(held, pad)
            if box is None:
                box = full
                continue
            grow = float(e["panel_grow_s"])
            g = V.P.ease((t - (begins - grow - 1.0 / V.FPS)) / grow)
            box = tuple(b0 + (b1 - b0) * g for b0, b1 in zip(box, full))
        return box

    V.group_box = ahead


def patch_shot29():
    """The panel's height takes a new line over GROW_S, starting 0.17 s before the line's first word begins to fade in."""
    import composite as C
    geometry = C.panel_geometry

    def eased(spec, e, t):
        g = geometry(spec, e, t)
        x0, y0, x1, _ = g["box"]
        n = 1.0 + sum(C.P.ease((t - (C.cue_time(spec, ln[0][1]) - C.LEAD - 0.17)) / GROW_S) for ln in g["lines"][1:])
        return dict(g, box=(x0, y0, x1, y0 + 2 * g["pad"][1] + g["cap"] + (n - 1.0) * g["lead"]))

    C.panel_geometry = eased


# ------------------------------------------------------------------ D18, D12
def night_driver():
    import rev_v15_night as N
    N.SPECS = SPECS
    write = N.write_spec

    def moved(n):
        write(n)
        if n == 26:
            p = SPECS / "shot-26.json"
            s = json.loads(p.read_text(encoding="utf-8"))
            s["unit"]["xy"] = [s["unit"]["xy"][0], s["unit"]["xy"][1] + 45]
            write_json(p, s)

    N.write_spec = moved
    return N


def v14_driver(n: int):
    """rev_v14 as labels_v15 runs it, writing its specs to specs/v17 (and, for shot 43, the V17 places)."""
    import rev_v11 as R11
    M = load_by_path("rev_v14", ROOT / "production/audiovisual/earth-stops/master-v14/composite/rev_v14.py")
    M.SPECS = R11.OUTSPECS = SPECS
    if n == 43:
        base = M.moves

        def moves(k, s):
            notes = base(k, s)
            if k != 43:
                return notes
            title = M.el(s, "title")
            x, y = title["xy"]
            s["elements"].append({"id": "titlebg", "type": "panel", "box": [x - 24, y - 62, x + 740, y + 26], "cue": title["cue"],
                                  "retire": title["retire"]})
            M.el(s, "farl")["near"] = [1668, 300]
            return notes + ["V17 (D12, D18): the heading stands on its own panel, so the bulge band passes behind the panel and not "
                            "through the words; the 'far side' leader ends on the upper part of the arc"]

        M.moves = moves
    return M


def shot37_driver():
    R = load_by_path("rev_v16_37", HERE / "rev_v16_37.py")
    V14 = R.V14
    V14.SPECS = V14.R11.OUTSPECS = SPECS
    moves37 = V14.moves37

    def further(s):
        moves37(s)
        V14.el(s, "curleader").update({"from": [1824, 798], "to": [1702, 566]})

    V14.moves37 = further
    return R


# ------------------------------------------------------------------ dispatch
def apply(n: int):
    if n in (1, 2):
        patch_parallels_moving()
    elif n == 4:
        patch_shot4()
    elif n == 13:
        patch_shot13()
    elif n == 29:
        patch_shot29()


def run(n: int, args: list) -> int:
    """Run the shot's own driver with `args` (the flags after the shot number)."""
    apply(n)
    if n in (26, 29):
        N = night_driver()
        sys.argv = [str(HERE / "rev_v15_night.py"), str(n), *args]
        return N.main() or 0
    if n in (13, 43):
        return v14_driver(n).main([str(n), *args]) or 0
    if n == 37:
        return shot37_driver().main(args) or 0
    script = COMP / {1: "rev_v11_wm.py", 2: "openend2.py", 4: "openend2.py"}[n]
    if args[0] == "--out" and n in (2, 4):
        args = ["--out-review", *args[1:]]
    if args[0] == "--still" and n in (2, 4):
        args = ["--still", args[1], *(["--frames", *args[3:]] if len(args) > 2 else [])]
    sys.argv = [str(script), str(n), *args]
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as e:
        return e.code or 0
    return 0


def main(argv) -> int:
    if argv[0] == "core":                                   # called back by labels_v15 with the voluntary credit lines filtered out
        return run(int(argv[1]), argv[2:])
    n, args = int(argv[0]), argv[1:]
    assert n in SHOTS, f"rev_v17_fix: no V17 change for shot {n}"
    SPECS.mkdir(parents=True, exist_ok=True)
    if args[0] == "--out" and n != 37:
        import labels_v15 as LV
        LV.SPECS = SPECS
        LV.DRIVER[n] = (Path(__file__).resolve(), ["core", str(n), "--out"])
        sys.argv = [str(HERE / "labels_v15.py"), str(n), args[1]]
        LV.main()
        return 0
    if args[0] == "--out":
        args = ["--out", str(Path(args[1]).resolve())]
    return run(n, args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
