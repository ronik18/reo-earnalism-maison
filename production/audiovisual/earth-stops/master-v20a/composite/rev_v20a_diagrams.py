#!/usr/bin/env python3
"""V20 lane a, diagram shots, re-rendered from the vector source.  Maker's state: nothing here accepts a clip.

Every shot is built by the chain that built its accepted predecessor (rev_v10, globes_v15, rev_v17, rev_v18), with:
  * one size (46 px) and one grey (#C8CFDA) for every source, `schematic` and status note (readability on a phone);
  * per-shot layout and shading changes (CHANGES below).

    rev_v20a_diagrams.py SHOT --dump F | --check | --stills DIR --frame F.. | --out DIR     (python -B)
"""
import contextlib
import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parents[1]
ROOT = EARTH.parents[2]
VEC = ROOT / "docs/media-studio/render/vector"
sys.path[:0] = [str(HERE), str(EARTH / "master-v18/composite"), str(EARTH / "master-v15/composite"), str(VEC)]

NOTE_PX = 48.0                      # font size of every source / schematic / status note on the 1920 frame
NOTE_GREY = "#C8CFDA"


MAPS = HERE.parents[1] / "media/diagram-master-v20a/inputs"
# Rights rows derived-day-8192-jun-ice-v2 and nasa-cloud-2048 (both from NASA hosts), reduced here: a wrap-aware Lanczos
# downscale to 3840 x 1920, and the documented cover curve (gamma 1, 0.03 to 0.85); water_mask is row derived-water-mask.
NASA_MAPS = {"map": (MAPS / "day-3840-from-derived-day-8192-jun-ice-v2.png",
                     "d12a3da7ba3e310a4059820fe864e9c8a37d1f58258be197754b0309d54bd7f0"),
             "clouds": (MAPS / "cover-2048-from-nasa-cloud-2048.png",
                        "67f95cb1850b2e4e66f5f619cdaa10b939b2f90dbd50be798a226c883c92294c"),
             "water_mask": (Path(os.environ['EAV_SCRATCH'] + "/moving/data/water_mask.png"),
                            "8e7cfac92322")}


def _nasa_maps(V):
    """No Commons input anywhere: every globe texture in the parameters is replaced by the NASA-derived files above."""
    for path, want in NASA_MAPS.values():
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        if not got.startswith(want):
            raise SystemExit(f"REFUSED: {path.name} is not the recorded file")
    under = V.params_v10

    def params_v10():
        params = under()
        for block, keys in (("insets", ("earth_pole", "earth_v2")), ("cutaway", (None,))):
            for k in keys:
                p = dict(params[block][k] if k else params[block])
                for key, (path, _) in NASA_MAPS.items():
                    if key in p:
                        p[key], p[key + "_sha256"] = str(path), hashlib.sha256(path.read_bytes()).hexdigest()
                if k:
                    params[block] = dict(params[block], **{k: p})
                else:
                    params[block] = p
        text = json.dumps([params["insets"], params["cutaway"]])
        if any(x in text for x in ("land_shallow_topo", "clouds_map", "data/night_lights.jpg")):
            raise SystemExit("REFUSED: a Commons input is still named in the parameters")
        return params
    V.params_v10 = params_v10


def _keep(mod, name):
    """A globe with the same arguments is computed once per process (speed only: the same array, copied)."""
    fn, held = getattr(mod, name), {}

    def kept(*a, **k):
        key = repr((a, sorted(k.items())))
        if key not in held:
            if len(held) >= 6:
                held.pop(next(iter(held)))
            held[key] = fn(*a, **k)
        return held[key].copy()
    setattr(mod, name, kept)


def build(n):
    """Imports the accepted chain for shot n and returns (V, P) with V.recipe patched."""
    import rev_v18_labels_diagrams as D
    import rev_v17_diagrams as V17
    import globes_v15 as GV
    import rollout as RO
    import pictures as P
    import rev_v10 as V
    V17.ST.install()
    import insets as I
    _keep(I, "earth_pole")
    _keep(RO, "earth_side")
    if n in (6, 9):
        import rev_v18_style as S18
        S18.install()
        import props
        props.install(RO)
    if n == 9:
        RO.EAST09 = V17.EAST09
    if n == 17:
        import rev_v10_17
        rev_v10_17.LINES = (("cont17", "continents shown as today", (1020.0, 898.0)),)
    elif n == 28:
        import rev_v11_28          # noqa: F401
    elif n in (60, 62):
        import rev_v11_vec         # noqa: F401
    P.FACE["small"] = P.FACE["credit"]
    P.CAP["small"] = NOTE_PX * _cap_ratio(P)

    if True:                        # night lights from NASA's own file, never the Commons copy (and shot 10's source line)
        base_params = V.params_v10

        def params_v10():
            params = base_params()
            ins = dict(params["insets"]["earth_v2"], night=str(GV.NIGHT), night_sha256=GV.sha(GV.NIGHT))
            params["insets"] = dict(params["insets"], earth_v2=ins)
            return params
        V.params_v10 = params_v10

    _nasa_maps(V)

    import changes as C
    under = V.recipe

    @contextlib.contextmanager
    def recipe(m):
        with under(m) as spec:
            if m == 10:
                base = RO.SCENES[10]
                spec["strings"]["source"] = GV.SOURCE
                spec["plan_text"] = list(spec.get("plan_text", [])) + [GV.SOURCE]

                def scene(s, t):
                    pr, st = base(s, t)
                    a = RO.fade(t, RO.cue_t(s, "bar", 1) - RO.LEAD, 0.35)
                    return pr + [P.T(s, "source", "credit", (1284.0, RO.Y10W + 108 + 60 * j), RO.INK2, a, shown=ln)
                                 for j, ln in enumerate(GV.SPLIT)], st
                RO.SCENES[10] = scene
            if m in (6, 9, 12, 30, 35, 48, 51, 52, 60):
                V17.change(m, spec)
            if m in D.SHOTS:
                D.change(m, spec)
            C.change(m, spec, RO, P)
            plain = P.scene
            P.scene = C.note_wrapper(m, plain, NOTE_GREY)
            try:
                yield spec
            finally:
                P.scene = plain
    V.recipe = recipe
    V.SHOTS = tuple(range(1, 66))
    return V, P


def _cap_ratio(P):
    from PIL import ImageFont
    probe = ImageFont.truetype(str(P.FONT_DIR / P.FACE["credit"]), 1000, layout_engine=ImageFont.Layout.RAQM)
    x0, y0, x1, y1 = probe.getbbox("H")
    return (y1 - y0) / 1000.0


_JOB = {}


def _one(i):
    V = _JOB["V"]
    return V.frame(_JOB["spec"], _JOB["params"], i, _JOB["vig"]).tobytes()


def render(n, V, P, out_dir):
    import multiprocessing
    import subprocess
    params = V.params_v10()
    t0 = time.time()
    F = V.F
    with V.recipe(n) as spec:
        errs = P.check(spec, params)
        if errs:
            print("LAYOUT CHECK:", errs[:12])
        nf, enc = int(spec["frames"]), params["encode"]
        _JOB.update(V=V, spec=spec, params=params, vig=F.vignette_mask(float(params["vignette"]["strength"])))
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"shot-{n:02d}-finished.mp4"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{P.W}x{P.H}", "-r",
                               str(P.FPS), "-i", "-", "-frames:v", str(nf), "-c:v", enc["codec"], "-preset", enc["preset"], "-crf",
                               str(enc["crf"]), *F.ENC_TAGS, "-pix_fmt", enc["pix_fmt"], "-r", str(P.FPS), "-movflags",
                               "+faststart", str(path)], stdin=subprocess.PIPE)
        with multiprocessing.get_context("fork").Pool(int(os.environ.get("REV_WORKERS", "4"))) as pool:
            for b in pool.imap(_one, range(nf), chunksize=1):
                ff.stdin.write(b)
        ff.stdin.close()
        if ff.wait() != 0:
            raise F.FinishError("ffmpeg failed")
    code = {str(Path(m.__file__).resolve().relative_to(ROOT)): V.sha(m.__file__) for m in list(sys.modules.values())
            if getattr(m, "__file__", None) and Path(m.__file__).resolve().is_relative_to(ROOT)}
    man = {"shot": n, "clip": path.name, "clip_sha256": V.sha(path), "bytes": path.stat().st_size, "frames": nf, "fps": P.FPS,
           "size": [P.W, P.H], "encode": enc, "layout_check": errs, "code": dict(sorted(code.items())),
           "wall_seconds": round(time.time() - t0), "state": "maker's build; not accepted"}
    (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(path, man["clip_sha256"], nf, man["wall_seconds"], "s")


def main(argv):
    n = int(argv[0])
    V, P = build(n)
    params = V.params_v10()
    if argv[1] == "--out":
        render(n, V, P, Path(argv[2]).resolve())
        return 0
    with V.recipe(n) as spec:
        if argv[1] == "--check":
            print(P.check(spec, params)[:20] or "ok")
        elif argv[1] == "--dump":
            import rollout as RO
            for f in argv[2:]:
                for p in P.scene(spec, int(f) / P.FPS)[0]:
                    if p["k"] == "text" and p["alpha"] > 0.01:
                        print(f, p["key"], p["role"], [round(v) for v in p["xy"]], p.get("align"), round(p["alpha"], 2), p["colour"], p["shown"])
            print("frames", spec["frames"])
        else:
            from PIL import Image
            vig = V.F.vignette_mask(float(params["vignette"]["strength"]))
            d = Path(argv[2])
            d.mkdir(parents=True, exist_ok=True)
            for i in argv[argv.index("--frame") + 1:]:
                t = time.time()
                Image.fromarray(V.frame(spec, params, int(i), vig)).save(d / f"shot-{n:02d}-f{int(i):04d}.png")
                print(n, i, round(time.time() - t, 2), "s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
