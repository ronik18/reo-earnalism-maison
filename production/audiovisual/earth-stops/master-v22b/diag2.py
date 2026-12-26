#!/usr/bin/env python3
"""V22 second pass, lane b: vector diagram shots 21 22 25 28 32 33 60 62 63.

Each shot keeps the chain that built the clip in the cut (21 22 25 28 32: master-v20a; 62: master-v20b; 33 60 63:
rev_v22b.py on master-v20b), so strings, cue times and camera are unchanged unless listed here.  Changes:
  all globes    the one lane globe of look.py (shots 59/61 look), on a black star field
  Sun and Moon  shaded discs (Moon from NASA lunar data) in place of glows and flat dots
  layout        larger Earth per shot; labels moved to suit
No earlier folder is edited.  No figure changes.  Labels that could not be read in time are shortened (contract v17, note
on label text) and each stands on or after its spoken word: 22 `just under 1° a day`, `against fixed stars`; 32
`using the Moon` / `for scale only`; 60 `zoomed: excess only` / `whole day: 86,400 s`.

    diag2.py SHOT --stills DIR FRAME... | --out DIR | --check          (python -B)
"""
import contextlib
import json
import re
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = EARTH.parents[2]
sys.path.insert(0, str(HERE))
import look as LK                                   # noqa: E402

os.environ.setdefault("EAV_SCRATCH", "/nonexistent")   # master-v20a reads it at import; the path is replaced below

A = (21, 22, 25, 28, 32)
B = (33, 60, 62, 63)
GLOBE_SHOTS = (21, 22, 25, 28, 32, 33, 62)
WATER = EARTH / "media/diagram-master-v20b/input-water-mask.png"
PI = math.pi


def pole_earth(radius_px, rot_rad, sun_rad, p):
    """insets.earth_pole's signature, drawn with the lane globe (north pole toward the viewer)."""
    sun = (math.cos(sun_rad), math.sin(sun_rad), 0.42)          # June, as the day map: the pole is lit
    return LK.globe(radius_px, -PI / 2 - rot_rad, PI / 2, sun=sun, night=0.055, halo=0.8)


def side_earth(R, lon_rad, light, p, ry=1.0, halo_on=True):
    """rollout.earth_side's signature.  No clouds (es08: today's clouds are not the weather of a planet with no spin)."""
    s = LK.unit(np.asarray(light, np.float64))
    s = LK.unit(s + np.array((0.0, 0.0, 0.85)))
    return LK.globe(R, -lon_rad, 0.0, sun=s, clouds=False, night=0.06, exposure=1.25)


def moon_marker(R, sun_deg, gain=1.0, elev=28.0):
    a, e = math.radians(sun_deg), math.radians(elev)
    return LK.moon(R, sun=(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)), earthshine=0.02)


def build(n):
    import importlib
    if n in A:
        sys.path.insert(0, str(EARTH / "master-v20a/composite"))
        M = importlib.import_module("rev_v20a_diagrams")
        M.NASA_MAPS["water_mask"] = (WATER, "8e7cfac92322")
        V, P = M.build(n)
    else:
        M = importlib.import_module("rev_v22b")
        M.patch()
        V, P, _ = M.M.build(n)
    import insets as I
    import rollout as RO
    import rollout2 as R2
    I.earth_pole = pole_earth
    RO.earth_side = side_earth
    base_params = V.params_v10

    def params_v10():
        params = base_params()
        if n in GLOBE_SHOTS + (60, 63):                                  # black star field behind the globes
            g = dict(params["grounds"]["G-space"], top="#000000", bottom="#010206")
            params["grounds"] = dict(params["grounds"], **{"G-space": g})
        return params
    V.params_v10 = params_v10

    under = V.recipe

    @contextlib.contextmanager
    def recipe(m):
        with under(m) as spec:
            keep = []

            def set_(mod, **kw):
                for k, v in kw.items():
                    keep.append((mod, k, getattr(mod, k)))
                    setattr(mod, k, v)
            scenes, pictures = dict(RO.SCENES), dict(RO.PICTURES)
            try:
                change(m, spec, P, RO, R2, set_)
                yield spec
            finally:
                for mod, k, v in reversed(keep):
                    setattr(mod, k, v)
                RO.SCENES.update(scenes)
                RO.PICTURES.update(pictures)
    V.recipe = recipe
    return V, P


# ------------------------------------------------------------------ per shot
def change(m, spec, P, RO, R2, set_):
    nf = int(spec["frames"])
    if m == 21:
        set_(P, S21_SUN=(1360.0, 380.0), S21_R=270.0, PATH_DX=345.0, HERO21_DX=604.0, HERO21_DY=366.0)
        base_pic = P.picture_21

        def picture_21(s, g, i, n, params, prev=None):
            pic = base_pic(s, g, i, n, params, prev)
            LK.put(pic, LK.sun_disc(36.0), *P.S21_SUN)
            return pic
        set_(P, picture_21=picture_21)

    elif m == 22:
        set_(R2, E22=(1210.0, 540.0), R22=270.0, RING22=398.0, INS22_BOX=(150.0, 690.0, 815.0, 914.0))
        base, basepic = RO.SCENES[22], RO.PICTURES[22]

        def scene(s, t):
            pr, st = base(s, t)
            c = P.cues(s)
            gone = 1.0 - RO.fade(t, c["degree"] - 0.55, 0.35)          # M6: the inset leaves before the last labels
            out, st = [], dict(st, sp=None, inset=None)
            for p in pr:
                name, key = p.get("name", ""), p.get("key")
                if name == "sun-ground":
                    continue
                if name == "sun":
                    st["sp"] = (p["c"], p["alpha"])
                    continue
                if name in ("inset-sun", "inset-earth"):
                    st.setdefault(name, None)
                    st[name] = (p["c"], p["alpha"] * gone)
                    continue
                if name.startswith("inset-") or key in ("inset", "inset_tag"):
                    p = dict(p, alpha=p["alpha"] * gone)
                if key == "degree":                            # M6: shorter, on the word `one`
                    if p["shown"] != "a little less than":
                        continue
                    p = dict(p, shown="just under 1\u00b0 a day", xy=(170.0, 520.0), alpha=RO.fade(t, 228 / P.FPS, 0.3))
                if key == "east":
                    p = dict(p, xy=(1542.0, 870.0))
                if key == "fixed":                             # clear of the viewer's captions; on the word `against`
                    p = dict(p, shown="against fixed stars", xy=(496.0, 780.0), alpha=RO.fade(t, 266 / P.FPS, 0.3))
                if name in ("leader-fixed", "leader-halo-fixed"):
                    continue                                   # the label now stands in the left column
                if p["k"] == "text" and p.get("shown") == "fixed stars":      # held in title-safe against the slow push
                    z, _, cy = P.camera(s, _JOB["params"], t)
                    top = (p["xy"][1] - 47.5 - cy) * z + P.H / 2          # its letters reach 47.5 px over the baseline
                    if top < 56.0:
                        p = dict(p, xy=(p["xy"][0], p["xy"][1] + (56.0 - top) / z))
                out.append(p)
            return out, st

        def picture(s, st, i, n, params, prev=None):
            pic = basepic(s, st, i, n, params, prev)
            if st.get("sp"):
                LK.put(pic, LK.sun_disc(16.0), *st["sp"][0], alpha=st["sp"][1])   # clear of `fixed stars` (clip review b)
            if st.get("inset-sun") and st["inset-sun"][1] > 0.003:
                LK.put(pic, LK.sun_disc(17.0, glow=0.8), *st["inset-sun"][0], alpha=st["inset-sun"][1])
            if st.get("inset-earth") and st["inset-earth"][1] > 0.003:
                LK.put(pic, LK.globe(15.0, 0.0, PI / 2, sun=(1, 0, 0.4), night=0.12), *st["inset-earth"][0],
                       alpha=st["inset-earth"][1])
            return pic
        RO.SCENES[22], RO.PICTURES[22] = scene, picture

    elif m == 25:
        set_(RO, C25=(362.0, 548.0), R25=272.0)

    elif m == 28:
        set_(R2, E28=(960.0, 540.0), R28=270.0, RING28=388.0)
        base = RO.SCENES[28]

        def scene(s, t):
            pr, st = base(s, t)
            st = dict(st, marks=[])
            out = []
            sun = next((p for p in pr if p.get("name") == "sun"), None)
            if sun is not None:                               # the globe's lit half faces the Sun marker
                st["sun_rad"] = math.atan2(R2.E28[1] - sun["c"][1], sun["c"][0] - R2.E28[0])
            moon = next((p for p in pr if p.get("name") == "moon"), None)
            for p in pr:
                if p.get("name") in ("sun", "moon"):
                    st["marks"].append((p["name"], p["c"], p["alpha"]))
                    continue
                if p.get("key") == "days":
                    p = dict(p, xy=(1590.0, 580.0), alpha=RO.fade(t, 90 / P.FPS, 0.25))   # beside the ring, on `about`
                if p.get("key") == "moonname":                # carried outside the ring beside the marker, frames 41 to 89
                    x, y = moon["c"]
                    ang = math.atan2(R2.E28[1] - y, x - R2.E28[0])
                    f = int(round(t * P.FPS))
                    a = 0.0 if f > 89 else max(0.0, min(1.0, (f - 37) / 4.0))        # whole from 41 to 89
                    s_, c_ = math.sin(ang), math.cos(ang)
                    if s_ >= 0 and c_ < 0:                                           # upper left: level with the marker
                        xy = (x - 186.0, max(306.0, y + 15.0))
                    else:                        # out along the ring's radius until the letters clear the 34 px marker
                        k = 40.0
                        while math.hypot(max(abs(c_) * k - 138.0, 0.0), max(abs(s_) * k - 23.0, 0.0)) < 44.0:
                            k += 1.0
                        z, _, cy = P.camera(s, _JOB["params"], t)
                        xy = (x + c_ * k, min(y - s_ * k + 22.0, cy + (1022.0 - P.H / 2) / z))   # floor: title-safe
                    p = dict(p, xy=xy, align="centre", alpha=a)
                out.append(p)
            return out, st

        def picture(s, st, i, n, params, prev=None):
            pic = R2.G.view("G-space", params, i, n)
            R2.paste(pic, pole_earth(R2.R28, 0.0, st["sun_rad"], None), R2.E28[0], R2.E28[1])
            for name, c, a in st["marks"]:
                if name == "sun":
                    LK.put(pic, LK.sun_disc(30.0), *c, alpha=a)
                else:
                    sr = st["sun_rad"]
                    LK.put(pic, LK.moon(34.0, sun=(math.cos(sr), math.sin(sr), 0.5), earthshine=0.03), *c, alpha=a)
            return pic
        RO.SCENES[28], RO.PICTURES[28] = scene, picture

    elif m == 32:
        x32, len32 = 696.0, 1092.0
        set_(RO, C32E=(372.0, 702.0), R32E=270.0, C32M=(372.0, 270.0), R32M=73.0, YM32=270.0, YE32=650.0,
             X32=x32, LEN32=len32, MOONLEN32=len32 * 29.53 / 365.25, moon_img=moon_marker)
        base = RO.SCENES[32]

        def scene(s, t):
            pr, st = base(s, t)
            out = []
            for p in pr:
                if p.get("key") == "take":                     # L12: `Moon` 105; the scale line from `only` 113
                    p = dict(p, shown="using the Moon", alpha=RO.fade(t, 105 / P.FPS, 0.3))
                elif p.get("key") == "sense":
                    p = dict(p, shown="for scale only", role="note", colour=RO.INK, alpha=RO.fade(t, 113 / P.FPS, 0.25))
                out.append(p)
            return out, st
        RO.SCENES[32] = scene

    elif m == 33:
        pass                                                  # side_earth brightens the globe; the fade is in frame()

    elif m == 60:
        set_(RO, C60=(384.0, 552.0), R60=238.0)
        import rev6
        set_(rev6, C60=(384.0, 552.0), R60=238.0)
        base = RO.SCENES[60]

        def scene(s, t):
            pr, st = base(s, t)
            f = t * P.FPS
            a = max(0.0, min(1.0, (f - 265.0) / 6.0))         # M8: `slightly shorter` as the word is said (frame 268)
            z = [p for p in pr if p.get("key") == "zoom_note"]
            out = [p for p in pr if p.get("key") not in ("later_label", "zoom_note")]
            if z:                                             # M8: the zoom note in fewer words, figure and `zoomed` kept
                x, y = z[0]["xy"]
                third, amber = z[2]["xy"][1], z[-1]["colour"]
                lead = "whole day: "
                out += [dict(z[0], shown="zoomed: excess only"), dict(z[2], shown=lead, xy=(x, third)),
                        dict(z[-1], shown="86,400 s", colour=amber, xy=(x + P._advance(lead, "note"), third))]
            if a > 0.0:
                full, _ = base(s, (nf - 2) / P.FPS)
                out += [dict(p, alpha=p["alpha"] * a) for p in full if p.get("key") == "later_label"]
            return out, st
        RO.SCENES[60] = scene

    elif m == 62:
        set_(RO, E62=(952.0, 562.0), R62=292.0, MOONR62=0.2725 * 292.0, MOON62=(1668.0, 372.0), moon_img=moon_marker)

    elif m == 63:
        base, basepic = RO.SCENES[63], RO.PICTURES[63]

        def scene(s, t):
            pr, st = base(s, t)
            return [dict(p, alpha=max(p["alpha"], 0.8)) if p.get("key") in ("bar_a", "bar_b") and 0.3 < p["alpha"] < 0.8
                    else p for p in pr], st

        def picture(s, st, i, n, params, prev=None):
            pic = basepic(s, st, i, n, params, prev)
            LK.put(pic, LK.globe(330.0, math.radians(30), math.radians(12), night=0.03), 1530.0, 540.0, alpha=0.32)
            return pic
        RO.SCENES[63], RO.PICTURES[63] = scene, picture


# ------------------------------------------------------------------ frames
_JOB = {}


def frame(i):
    V, spec = _JOB["V"], _JOB["spec"]
    out = V.frame(spec, _JOB["params"], i, _JOB["vig"])
    n, nf = _JOB["n"], int(spec["frames"])
    if n == 33 and i >= nf - 8:                               # P10: down into shot 34's black, inside this shot's frames
        u = (i - (nf - 9)) / 8.0
        out = (out * (1.0 - 0.86 * u * u * (3 - 2 * u))).round().astype(np.uint8)
    return out


def _one(i):
    return frame(i).tobytes()


@contextlib.contextmanager
def job(n):
    V, P = build(n)
    params = V.params_v10()
    with V.recipe(n) as spec:
        _JOB.update(V=V, P=P, spec=spec, params=params, n=n,
                    vig=V.F.vignette_mask(float(params["vignette"]["strength"])))
        yield V, P, spec, params


def manifest(n, path, nf, out_dir, extra):
    code = {str(Path(x.__file__).resolve().relative_to(ROOT)): LK.hashlib.sha256(Path(x.__file__).read_bytes()).hexdigest()
            for x in list(sys.modules.values())
            if getattr(x, "__file__", None) and Path(x.__file__).resolve().is_relative_to(ROOT)}
    code[str(Path(__file__).resolve().relative_to(ROOT))] = LK.hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    man = {"shot": n, "clip": path.name, "clip_sha256": LK.hashlib.sha256(path.read_bytes()).hexdigest(),
           "bytes": path.stat().st_size, "frames": nf, "fps": 24, "size": [1920, 1080], "maps": LK.inputs(),
           "code": dict(sorted(code.items())), "state": "maker's build; not accepted", **extra}
    (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: man[k] for k in ("shot", "clip_sha256", "frames")}))


def summary(errs):
    """One example of each different complaint of the layout check, with its count (the drawings of the enlarged globes
    reach past the text-safe box on purpose; no text may)."""
    seen = {}
    for m in errs:
        k = re.sub(r"t=[0-9.]+ |\(.*\)", "", m)
        seen.setdefault(k, [m, 0])
        seen[k][1] += 1
    return [f"{m} x{c}" for m, c in seen.values()]


def main(argv):
    from PIL import Image
    n, mode = int(argv[0]), argv[1]
    with job(n) as (V, P, spec, params):
        nf = int(spec["frames"])
        if mode == "--stills":
            d = Path(argv[2])
            d.mkdir(parents=True, exist_ok=True)
            for i in map(int, argv[3:]):
                Image.fromarray(frame(i)).save(d / f"shot-{n:02d}-f{i:04d}.png")
            return 0
        if mode == "--check":
            errs = P.check(spec, params)
            print(n, summary(errs) or "ok")
            return 0
        if mode != "--out":
            raise SystemExit("--stills DIR FRAME... | --out DIR | --check")
        import multiprocessing
        out_dir = Path(argv[2]).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        enc = params["encode"]
        path, part = out_dir / f"shot-{n:02d}-finished.mp4", out_dir / f"shot-{n:02d}-part.mp4"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r",
                               "24", "-i", "-", "-frames:v", str(nf), "-c:v", enc["codec"], "-preset", enc["preset"], "-crf",
                               str(enc["crf"]), *V.F.ENC_TAGS, "-pix_fmt", enc["pix_fmt"], "-r", "24", "-movflags",
                               "+faststart", str(part)], stdin=subprocess.PIPE)
        with multiprocessing.get_context("fork").Pool(int(os.environ.get("REV_WORKERS", "3"))) as pool:
            for b in pool.imap(_one, range(nf)):
                ff.stdin.write(b)
        ff.stdin.close()
        if ff.wait():
            raise SystemExit("ffmpeg failed")
        os.replace(part, path)
        manifest(n, path, nf, out_dir, {"encode": enc})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
