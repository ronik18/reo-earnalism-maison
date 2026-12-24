#!/usr/bin/env python3
"""Revision 3 diagram shots (review of b8f9d20d).  Maker's state: nothing here accepts a clip.

  12  N03  the zoomed weight bar stands upright and grows upward, named `weight rises`
  17  N04  `continents shown as today`
  22  N10  the dot ring is named `fixed stars` from the start
  32  N08  `using the Moon only for scale`
  33  N10  the two hollow rings are named `equator` and `pole`
  38  N01  the outer core carries turning flow arrows from the first frame, until the columns take over
  47  N06  an outward arrow at the Moon and `moving away`
  48  N12  the source line brighter
  55  N09  the dial is named `spin`
  60  D15  the 2020 to 2025 group is bracketed apart from the 2015 bar; unlettered ticks above and below zero, and a minus sign
  On every shot here, source and credit lines are drawn in the brighter note colour (N12).

    rev_v18_labels_diagrams.py SHOT --check | --stills DIR --frame F.. | --out DIR     (python -B)
"""
import contextlib
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
V15C = ROOT / "production/audiovisual/earth-stops/master-v15/composite"
VEC = ROOT / "docs/media-studio/render/vector"
sys.path[:0] = [str(V15C), str(VEC)]
import rev_v17_diagrams as V17      # noqa: E402
import rollout as RO                # noqa: E402
import rollout2 as R2               # noqa: E402
import pictures as P                # noqa: E402
import rev_v10 as V                 # noqa: E402

SHOTS = (12, 17, 22, 32, 33, 38, 47, 48, 55, 60)
FINDINGS = {12: ["N03"], 17: ["N04"], 22: ["N10"], 32: ["N08"], 33: ["N10"], 38: ["N01"], 47: ["N06"], 48: ["N12"],
            55: ["N09"], 60: ["D15", "N12"]}
NOTE = "#D6DEE8"


def reword(spec, key, text):
    V17.reword(spec, key, text)


def brighter(pr):
    return [dict(p, colour=NOTE) if p.get("k") == "text" and p.get("role") == "credit" else p for p in pr]


# ------------------------------------------------------------------ 12: the rise, upward
def scene_12(base):
    def scene(spec, t):
        pr, st = base(spec, t)
        gone = ("rise-bar", "zoom-ruler", "zoom-tick")
        pr = [p for p in pr if p.get("name") not in gone and p.get("key") != "third"]
        c = P.cues(spec)
        rise, axis = float(spec["params"]["rise_percent"]), float(spec["params"]["zoom_axis_percent"])
        x0, y0, x1, y1 = RO.PZ12
        a_z = RO.fade(t, c["zoom"] - RO.LEAD, 0.4)
        x, foot, top = x0 + 74.0, y1 - 26.0, y0 + 96.0
        pr.append(RO.L([(x, foot), (x, top)], RO.INK2, 3, 0.9 * a_z, caps=False, name="zoom-ruler"))
        for yy in (foot, top):
            pr.append(RO.L([(x - 26, yy), (x + 26, yy)], RO.INK2, 3, 0.9 * a_z, caps=False, name="zoom-tick"))
        g = RO.hs((t - c["rise_label"]) / 0.9)
        h = (foot - top) * rise / axis * g
        if h > 1.0:
            pr.append(RO.L([(x, foot), (x, foot - h)], RO.AMBER, 36.0, 0.97, glow=1.0, glow_w=50.0, caps=False, name="rise-bar"))
            if h > 40:
                pr.append(RO.L([(x + 52, foot - 4), (x + 52, foot - h)], RO.AMBER, 8.0, 0.97, head=24.0, name="rise-arrow"))
        a = RO.fade(t, c["rise_label"] - RO.LEAD, 0.35)
        pr.append(P.T(spec, "rise", "label", (x + 106.0, y0 + 150.0), RO.AMBER, a))
        words = spec["strings"]["third"].split(" ")
        for j, ln in enumerate((" ".join(words[:3]), " ".join(words[3:]))):
            pr.append(P.T(spec, "third", "note", (x + 106.0, y0 + 230.0 + 62.0 * j), RO.AMBER, a, shown=ln))
        return pr, st
    return scene


def scene_22(base):
    def scene(spec, t):
        pr, st = base(spec, t)
        c = P.cues(spec)
        a = RO.fade(t, c["stars"], 0.4) * (1.0 - RO.fade(t, c["fixed"] - 0.55, 0.35))
        pr.append(P.T(spec, "fixedstars", "note", (R2.E22[0], R2.E22[1] - R2.RING22 - 34.0), RO.INK, a, align="centre"))
        return pr, st
    return scene


def scene_33(base):
    """The two hollow rings mark the ends of the loop: they are named where they stand."""
    def scene(spec, t):
        pr, st = base(spec, t)
        for p in list(pr):
            if p.get("name") == "ring-equator":
                pr.append(P.T(spec, "equator", "note", (p["c"][0] + 40.0, p["c"][1] + 15.0), RO.INK, p["alpha"]))
            elif p.get("name") == "ring-pole":
                pr.append(P.T(spec, "pole", "note", (p["c"][0] - 40.0, p["c"][1] + 15.0), RO.INK, p["alpha"], align="right"))
        return pr, st
    return scene


def scene_38(base):
    """Flow in the liquid outer core from the first frame: six short arrows turning round small rolls, as on shot 37."""
    def scene(spec, t):
        pr, st = base(spec, t)
        c = P.cues(spec)
        a = 1.0 - RO.fade(t, c["columns"], 0.6)
        if a > 0.003:
            cx, cy = R2.C38
            mid = (R2.CORE_OUT + R2.CORE_IN) / 2.0 * R2.R38
            r = (R2.CORE_OUT - R2.CORE_IN) * R2.R38 * 0.34
            for k in range(6):
                th = math.radians(60 * k + 30)
                o = (cx + mid * math.cos(th), cy - mid * math.sin(th))
                sense = 1 if k % 2 == 0 else -1
                for half in (0.0, 180.0):
                    a1 = sense * 150.0 * t + half + 57.0 * k
                    pts = P.arc_pts(o, r, a1 - sense * 125.0, a1, n=14)
                    pr.append(RO.L(pts, "#FFF6D6", 5.0, 0.97 * a, head=16.0, name="flow-arrow"))
        return pr, st
    return scene


def scene_47(base):
    def scene(spec, t):
        pr, st = base(spec, t)
        c = P.cues(spec)
        a = RO.fade(t, c["drifts"], 0.4)
        if a > 0.003:
            x, y = R2.moon_x47(spec, t), R2.MOON47_0[1]
            pr.append(RO.L([(x + 36, y), (x + 36 + 130 * RO.hs((t - c["drifts"]) / 0.9 + 0.25), y)], RO.AMBER, 9.0, a, head=30.0,
                           glow=0.5, name="away-arrow"))
            pr.append(P.T(spec, "away", "label", (1150.0, R2.MOON47_0[1] + 118.0), RO.AMBER, a))
        return pr, st
    return scene


def scene_55(base):
    def scene(spec, t):
        pr, st = base(spec, t)
        pr.append(P.T(spec, "spin", "note", (330.0, 850.0), RO.INK, 1.0, align="centre"))
        return pr, st
    return scene


def scene_60(base):
    def scene(spec, t):
        import rev7 as R7
        pr, st = base(spec, t)
        a_ax = RO.fade(t, P.cues(spec)["axis_and_note"], 0.5)
        v_max = float(spec["chart"]["axis_max"])
        step = (RO.Y60_3 - RO.Y60_0) / v_max * 0.25       # evenly spaced, unlettered: a quarter of the unit, above and below zero
        more = []
        for k in range(-1, int(v_max * 4) + 1):
            if k % 4:
                yy = RO.Y60_0 + step * k
                more.append(RO.L([(RO.AX60 - 8, yy), (RO.AX60, yy)], RO.INK2, 2.4, 0.9 * a_ax, caps=False, name="minor-tick"))
        pr += [V.raised(p, V.RAISE60) for p in more]
        below = RO.Y60_0 - step - V.RAISE60               # the sign alone says the axis goes on below zero: no new figure
        pr.append(RO.L([(RO.AX60 - 56.0, below + 4.0), (RO.AX60 - 32.0, below + 4.0)], RO.INK, 5, a_ax, caps=False, name="minus-sign"))
        ab = RO.fade(t, float(R7.later_cue(spec, 1)["t"]) - RO.LEAD, 0.35)
        if ab > 0.001:                                    # a bracket that sets the 2020 to 2025 group apart from the 2015 bar
            xa, xb, ya, yb = 1064.0, 1812.0, 606.0, 736.0
            pr.append(RO.L([(xa, yb), (xa, ya), (xb, ya), (xb, yb)], RO.INK, 3.0, 0.85 * ab, caps=False, name="group-frame"))
        return pr, st
    return scene


def change(n: int, spec) -> None:
    if n == 12:
        RO.PZ12 = (930.0, 590.0, 1800.0, 900.0)             # one line more in the zoom panel
        reword(spec, "rise", "weight rises")
        RO.SCENES[12] = scene_12(RO.SCENES[12])
    elif n == 22:
        reword(spec, "fixedstars", "fixed stars")
        RO.SCENES[22] = scene_22(RO.SCENES[22])
    elif n == 32:
        reword(spec, "take", "using the Moon only for scale")
    elif n == 33:
        reword(spec, "equator", "equator")
        reword(spec, "pole", "pole")
        RO.SCENES[33] = scene_33(RO.SCENES[33])
    elif n == 38:
        RO.SCENES[38] = scene_38(RO.SCENES[38])
    elif n == 47:
        reword(spec, "away", "moving away")
        RO.SCENES[47] = scene_47(RO.SCENES[47])
    elif n == 55:
        reword(spec, "spin", "spin")
        RO.SCENES[55] = scene_55(RO.SCENES[55])
    elif n == 60:
        RO.SCENES[60] = scene_60(RO.SCENES[60])
    base = RO.SCENES[n]

    def bright(s, t):
        pr, st = base(s, t)
        return brighter(pr), st
    RO.SCENES[n] = bright


_JOB = {}


def _one(i):
    return V.frame(_JOB["spec"], _JOB["params"], i, _JOB["vig"]).tobytes()


def render(n, out_dir):
    """rev_v10.render with the frames drawn by several forked workers (each frame stands alone) and written in order.
    REV_V18_WORKERS sets how many; the picture does not depend on it."""
    import multiprocessing
    import os
    import subprocess
    import time
    params = V.params_v10()
    t0 = time.time()
    F = V.F
    with V.recipe(n) as spec:
        errs = P.check(spec, params)
        if errs:
            raise F.FinishError("; ".join(errs[:8]))
        nf, enc = int(spec["frames"]), params["encode"]
        _JOB.update(spec=spec, params=params, vig=F.vignette_mask(float(params["vignette"]["strength"])))
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"shot-{n:02d}-finished.mp4"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{P.W}x{P.H}", "-r",
                               str(P.FPS), "-i", "-", "-frames:v", str(nf), "-c:v", enc["codec"], "-preset", enc["preset"], "-crf",
                               str(enc["crf"]), *F.ENC_TAGS, "-pix_fmt", enc["pix_fmt"], "-r", str(P.FPS), "-movflags",
                               "+faststart", str(path)], stdin=subprocess.PIPE)
        with multiprocessing.get_context("fork").Pool(int(os.environ.get("REV_V18_WORKERS", "4"))) as pool:
            for b in pool.imap(_one, range(nf)):
                ff.stdin.write(b)
        ff.stdin.close()
        if ff.wait() != 0:
            raise F.FinishError("ffmpeg failed")
    code = {str(Path(m.__file__).resolve().relative_to(ROOT)): V.sha(m.__file__) for m in list(sys.modules.values())
            if getattr(m, "__file__", None) and Path(m.__file__).resolve().is_relative_to(VEC)}
    code.setdefault(str((VEC / "rev_v10.py").relative_to(ROOT)), V.sha(VEC / "rev_v10.py"))
    man = {"shot": n, "clip": path.name, "clip_sha256": V.sha(path), "bytes": path.stat().st_size, "frames": nf, "fps": P.FPS,
           "size": [P.W, P.H], "spec_frames": nf, "timing_sha256_named_in_spec": spec.get("timing_sha256"),
           "grain_luma_sigma": V.LUMA_SIGMA, "finish_params_sha256": V.sha(VEC / "finish-params.json"), "encode": enc,
           "findings": ["V8-04"] + V.FINDINGS.get(n, []), "code": dict(sorted(code.items())),
           "wall_seconds": round(time.time() - t0), "state": "maker's build; not accepted"}
    (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return path


def main(argv):
    n = int(argv[0])
    if n not in SHOTS:
        sys.exit(f"rev_v18_labels_diagrams: no change for shot {n}")
    V17.ST.install()
    if n == 17:                          # one line under the date's own block, clear of the globe
        import rev_v10_17
        rev_v10_17.LINES = (("cont17", "continents shown as today", (1020.0, 898.0)),)
    under = V.recipe

    @contextlib.contextmanager
    def recipe(m):
        with under(m) as spec:
            keep = dict(RO.SCENES)
            try:
                if m in V17.SHOTS:
                    V17.change(m, spec)
                change(m, spec)
                yield spec
            finally:
                RO.SCENES.update(keep)
    V.recipe = recipe
    V.render = render
    V.SHOTS = tuple(sorted(set(V.SHOTS) | set(SHOTS)))
    import globes_v15 as GV              # NASA's own night lights for the small globe, as the accepted V15 builds
    if n in GV.SHOTS:
        sys.argv = ["globes_v15.py", str(n)] + (["--check"] if "--check" in argv else
                                                 ["--stills", argv[argv.index("--stills") + 1], *argv[argv.index("--frame") + 1:]]
                                                 if "--stills" in argv else [argv[argv.index("--out") + 1]])
        rc = GV.main()
    else:
        rc = V.main(argv)
    if "--out" in argv and not rc:
        out = Path(argv[argv.index("--out") + 1]).resolve()
        p = out / f"shot-{n:02d}.manifest.json"
        m = json.loads(p.read_text(encoding="utf-8"))
        m["findings"] = sorted(set(m["findings"]) | set(FINDINGS[n]))
        m["v18_driver"] = {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": V.sha(__file__),
                           "v17_driver_sha256": V.sha(V17.__file__)}
        p.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
