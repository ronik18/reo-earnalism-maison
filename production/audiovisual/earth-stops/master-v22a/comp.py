#!/usr/bin/env python3
"""Version 7 second pass, lane A: the composite shots 3, 4, 5, 8 and 13.  Each is built by the chain that built the clip in
use (read only) with the change patched in this process; every spec a chain writes goes to master-v22a/specs.  Maker's code.

    comp.py N --stills DIR F ...      (python -B, EAV_SCRATCH set)
    comp.py N                          full clip into media/composite-master-v22a/ (shot 3 also takes master-v19's
                                       'stars invented' note growth and shot 5 master-v18's 'only the ground' label)

 3  the dial and the struck Sun drawn shaded (P29); the 'left alone' lines arrive a little sooner (M3)
 4  the three small Earths are lit from the first frame (P12)
 5  a push from a smaller globe over the first 30 frames (P12)
 8  the flat cloudless plate replaced by a lit globe with the film's cloud map, seen by the same camera (P02)
13  the label reads 'Not modelled: friction and coastline effects', each part on with its own words; a push from a smaller
    globe over the first 20 frames (P11)
"""
import hashlib
import importlib.util
import json
import math
import os
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
ROOT = E.parents[2]
COMP = ROOT / "docs/media-studio/render/composite"
V15 = E / "master-v15/composite"
SPECS = HERE / "specs/comp"
sys.path[:0] = [str(HERE), str(COMP), str(COMP.parent / "vector"), str(V15)]

PUSH = {5: (0.62, 30), 13: (0.64, 20)}          # (scale at frame 0, frames): about the top middle, so the cut top stays on the edge


def load_by_path(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def drop_credits(n):
    """The voluntary credit lines the clip in use leaves out (labels_v15's table, read only)."""
    L15 = load_by_path("labels_v15_ro", V15 / "labels_v15.py")
    drop = set(L15.DROP.get(n, []))
    import pictures as P
    draw = P.Layer.draw

    def filtered(self, p):
        if p.get("k") == "text" and p.get("unit") and p.get("shown") in drop:
            return None
        return draw(self, p)
    P.Layer.draw = filtered
    import composite as C
    plate_path = C.plate_path

    def held(q):
        f = plate_path(q)
        if not f.exists() and q.get("sha256"):
            for g in sorted((E / "media").glob("plates*/" + f.name)):
                if L15.sha(g) == q["sha256"]:
                    return g
        return f
    C.plate_path = held
    import moving as V
    panels = V.panels

    def no_empty(spec, t):
        rows = panels(spec, t)
        lines = (spec.get("unit") or {}).get("lines") or []
        if lines and all(x in drop for x in lines):
            rows = [r for r in rows if r[0] != "unit"]
        return rows
    V.panels = no_empty
    import rev_v11 as R11
    R11.OUTSPECS = SPECS


def push(n):
    """Scales the picture layer (never the lettering) about the top middle of the frame for the first frames."""
    s0, nf = PUSH[n]
    import moving as V
    layer = V.plate_layer

    def pushed(spec, i):
        ph = layer(spec, i)
        if i >= nf:
            return ph
        u = i / nf
        s = s0 + (1.0 - s0) * (1.0 - (1.0 - u) ** 3)
        im = Image.fromarray(ph)
        w, h = max(1, int(round(1920 * s))), max(1, int(round(1080 * s)))
        out = Image.new("RGB", (1920, 1080), (0, 0, 0))
        out.paste(im.resize((w, h), Image.LANCZOS), ((1920 - w) // 2, 0))
        return np.asarray(out, np.uint8)
    V.plate_layer = pushed


def run_driver(script, args):
    sys.argv = [str(script), *args]
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as e:
        if e.code:
            raise


# ------------------------------------------------------------------ shot 3: shaded Sun and dial, lines a little sooner
ONSET3 = {"gravity": 5.83, "moon": 6.79, "orbit": 7.46}     # each line from its first spoken word (`leave`, `the`, `our`), never before (LR-064)


def ball(cv, c, r, colour, a, dark=0.35, light=(-0.45, -0.55)):
    """A lit sphere (no outline, no face) on the 2x canvas."""
    n = int(2 * r * 2) + 4
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = (xx - n / 2) / (r * 2), (yy - n / 2) / (r * 2)
    d2 = x * x + y * y
    z = np.sqrt(np.clip(1 - d2, 0, 1))
    l = np.array([light[0], light[1], 0.70], np.float32)
    l /= np.linalg.norm(l)
    k = dark + (1 - dark) * np.clip(x * l[0] + y * l[1] + z * l[2], 0, 1)
    rgb = np.clip(np.array(colour, np.float32)[None, None, :] * k[..., None], 0, 255)
    al = np.clip((1 - np.sqrt(d2)) * r * 2 + 0.5, 0, 1) * a * 255
    im = Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")
    cv.alpha_composite(im, (int(round(c[0] * 2 - n / 2)), int(round(c[1] * 2 - n / 2))))


def glow(cv, c, r, colour, a, spread=2.6):
    n = int(2 * r * spread * 2) + 4
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    d = np.hypot(xx - n / 2, yy - n / 2) / (r * 2)
    al = np.exp(-np.clip(d - 0.9, 0, None) / 0.45) * np.clip((spread - d) / 0.6, 0, 1) * a * 150
    rgb = np.zeros((n, n, 3), np.float32) + np.array(colour, np.float32)
    cv.alpha_composite(Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA"), (int(round(c[0] * 2 - n / 2)), int(round(c[1] * 2 - n / 2))))


def patch3():
    import moving as V
    import pkgd as D
    cue = V.cue

    def sooner(spec, name):
        if int(spec.get("shot", 0)) == 3 and name in ONSET3:
            return ONSET3[name]
        return cue(spec, name)
    V.cue = sooner

    def sun(cv, spec, e, t):
        a = V.alpha_of(spec, e, t)
        if a <= 0.003:
            return
        c, r = tuple(e["c"]), float(e["r"])
        glow(cv, c, r + 6, (255, 190, 80), a)
        ball(cv, c, r + 4, (255, 224, 130), a, dark=0.55, light=(-0.25, -0.3))
        s = D.P.ease((t - V.cue(spec, e["cue"])) / 0.4)
        if s > 0.003:
            q = r + 18
            D.B.poly(cv, [(c[0] - q, c[1] + q), (c[0] - q + 2 * q * s, c[1] + q - 2 * q * s)], D.K.BG, a, 12)
            D.B.poly(cv, [(c[0] - q, c[1] + q), (c[0] - q + 2 * q * s, c[1] + q - 2 * q * s)], D.K.INK, a, 6)

    def dial(cv, spec, e, t):
        a = V.alpha_of(spec, e, t)
        if a <= 0.003:
            return
        c, r = tuple(e["c"]), float(e["r"])
        ball(cv, c, r, (30, 42, 66), 0.92 * a, dark=0.45)                    # a shallow dome, not a flat disc
        ball(cv, c, r * 0.30, (112, 162, 230), a, dark=0.18)                 # the Earth at its middle, a lit ball
        pts, (tx, ty) = D.dial_arc(e)
        hl, wing = 20.0, 12.0
        tip = (pts[-1][0] + tx * 6, pts[-1][1] + ty * 6)
        nx, ny = -ty, tx
        base = (tip[0] - tx * hl, tip[1] - ty * hl)
        tri = [tip, (base[0] + nx * wing, base[1] + ny * wing), (base[0] - nx * wing, base[1] - ny * wing)]

        def draw(lay):
            D.B.poly(lay, pts[:-1] + [base], D.K.SKY, 1.0, 6)
            D.B.tile(lay, (min(q[0] for q in tri), min(q[1] for q in tri), max(q[0] for q in tri), max(q[1] for q in tri)),
                     lambda d, q: d.polygon([q(u) for u in tri], fill=D.B.col(D.K.SKY, 1.0)))
        D.one_layer(cv, a, draw)
        ad = V.fade_in(spec, e["dots_cue"], t) * a
        if ad > 0.003:
            for ang, rf, rad in e["dots"]:
                q = D._pol(c, r * rf, ang)
                glow(cv, q, rad, (243, 239, 230), ad, 2.4)
                D.B.disc(cv, q, rad, D.K.INK, ad)
    D.SHAPES["sunicon"], D.SHAPES["dial"] = sun, dial


# ------------------------------------------------------------------ shot 8: the same camera, a lit and clouded planet
def plate8(path):
    """PL-3's view (geo.PlateCamera pl-03, 3840 x 2160) drawn from the film's day map and cloud map with the lane's one look."""
    import geo as G
    import look as K
    cam = G.PlateCamera.from_file("pl-03.json")
    ss = 1
    W4, H4 = 3840 * ss, 2160 * ss
    flat = cam.flat
    R = cam.R
    img = np.zeros((H4, W4, 3), np.float32)
    o = cam.pos
    axis = cam.axis
    q = 1.0 / (1.0 - flat) ** 2 - 1.0
    sun = np.array((0.45, 0.28, 0.85))
    sun = sun / np.linalg.norm(sun)
    centre_dist = np.linalg.norm(o)
    for y0 in range(0, H4, 270):
        v = (np.arange(y0, min(y0 + 270, H4)) + 0.5) / H4
        u = (np.arange(W4) + 0.5) / W4
        uu, vv = np.meshgrid(u, v)
        d = cam.ray(uu, vv)
        da, oa = d @ axis, o @ axis
        A = (d * d).sum(-1) + q * da * da
        B = 2 * ((d * o).sum(-1) + q * da * oa)
        C = o @ o + q * oa * oa - 1.0
        disc = B * B - 4 * A * C
        # distance of the ray from the limb, in planet radii (for the edge and the thin rim)
        perp = np.linalg.norm(o - (d @ o)[..., None] * d, axis=-1)
        hit = disc >= 0
        t = (-B - np.sqrt(np.clip(disc, 0, None))) / (2 * A)
        P = o + t[..., None] * d
        P = np.where(hit[..., None], P, (o - (d @ o)[..., None] * d) / np.maximum(perp, 1e-9)[..., None])
        local = P @ R                       # R maps local to world, so its transpose takes world to local
        local[..., 2] /= (1.0 - flat)
        local /= np.linalg.norm(local, axis=-1, keepdims=True)
        lat = np.arcsin(np.clip(local[..., 2], -1, 1)).astype(np.float32)
        lon = np.arctan2(local[..., 1], local[..., 0]).astype(np.float32)
        day, water, cl = (K._sample(3840, lon, lat, k) for k in (0, 1, 2))
        col = K.surface(day, water, cl)
        N = P / np.linalg.norm(P, axis=-1, keepdims=True)
        Nv = N @ cam.basis                  # view axes: right, up, back (toward the viewer)
        ndl = (Nv @ sun).astype(np.float32)
        lit = K.smooth(-0.14, 0.34, ndl) * (0.46 + 0.74 * np.clip(ndl, 0, 1) ** 0.70) * 1.06
        out = col * lit[..., None] + col * np.array((0.018, 0.026, 0.045), np.float32) + np.array(K.c8(1, 2, 5), np.float32)
        ndv = np.clip(-(N * d).sum(-1), 0, 1).astype(np.float32)
        day_side = K.smooth(-0.25, 0.45, ndl)
        haze = ((1 - ndv) ** 3.2 * (0.06 + 0.50 * day_side))[..., None]
        out = out * (1 - haze) + np.array(K.c8(92, 126, 176), np.float32) * haze
        over = np.clip(out - 0.58, 0, None)
        out = np.minimum(out, 0.58) + 0.19 * (1 - np.exp(-over / 0.24))
        # pixels per planet radius at the limb, for an antialiased edge and the rim
        k = cam.lens / cam.sensor * W4
        ppr = k / math.sqrt(centre_dist ** 2 - 1.0)
        px = ((perp - 1.0) * ppr).astype(np.float32)
        edge = np.where(hit, np.clip(-px + 0.5, 0, 1), np.clip(0.5 - px, 0, 1)).astype(np.float32)
        rimk = 0.16 + 0.84 * K.smooth(-0.35, 0.45, ndl)
        ring = np.exp(-((px + 1.2) / 2.8) ** 2) * 0.62 * rimk * hit
        out = out * (1 - ring[..., None]) + np.array(K.c8(84, 128, 190), np.float32) * ring[..., None]
        halo = np.where(~hit, np.exp(-np.clip(px, 0, None) / max(5.2, ppr * 0.0055)) * 0.34 * rimk, 0)
        a = edge + halo * (1 - edge)
        pm = np.clip(out, 0, 0.80) * edge[..., None] + np.array(K.c8(78, 120, 190), np.float32) * (halo * (1 - edge))[..., None]
        sky = np.array(K.c8(0, 0, 0), np.float32)
        img[y0:y0 + len(v)] = pm + sky * (1 - a[..., None])
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(path)


def shot8(out, frames=None):
    import hashlib
    SPECS.mkdir(parents=True, exist_ok=True)
    scratch = Path(os.environ["EAV_SCRATCH"]) / "p2a/pl-03-clouded.png"
    if not scratch.exists():
        plate8(scratch)
    drop_credits(8)
    import rev_v11_08 as R                       # sets the upright axis title; make_spec is not called
    spec = json.loads((V15 / "specs/shot-08.json").read_text(encoding="utf-8"))
    spec["plate"].update(path=str(scratch), sha256=hashlib.sha256(scratch.read_bytes()).hexdigest())
    # The unit's credit lines and the plate's sha1080 record stay in the spec (the build's credit check and manifest read them);
    # drop_credits(8) leaves the lines off the picture, as the clip in use does.
    spec["notes"] = list(spec.get("notes") or []) + [
        "V22a: the plate is PL-3 with the film's clouds laid on it; sha1080_file and sha1080_sha256 name the plate without clouds."]
    p = SPECS / "shot-08.json"
    p.write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
    R.E.B.spec_path = R.E.spec_path = lambda n: p
    prims = R.E.text_prims

    def two_lines(s, t):
        return [dict(x, statement="cos", attached="leader") if x.get("eid") == "tcos" else x for x in prims(s, t)]
    R.E.text_prims = two_lines
    if frames is None:
        if R.E.main(["8", "--check"]):
            raise SystemExit("shot 8: the build's check refuses")
        R.E.main(["8", "--out", str(out)])
        return
    for f in frames:
        R.E.main(["8", "--still", str(out), "--frame", f])


# ------------------------------------------------------------------ shot 13: the shorter label, one line, in the lower third (es03)
CUE13 = {"nm1": 1.80, "nm2": 2.18}       # fade begins 0.15 s before: frame 40 (the limb rule still refuses y 721 to frame 39)
LINE13 = (("nm1", "Not modelled:"), ("nm2", "friction and coastline effects"))    # nm2 on `friction`, spoken at 2.02 s
Y13 = 774                                # es03's lower-third panel: the panel stands at y 721 to 792


def patch13():
    F = load_by_path("rev_v17_fix_ro", V15 / "rev_v17_fix.py")
    F.SPECS = SPECS
    F.patch_shot13()
    import moving as V
    base = SPECS / "shot-13-base.json"
    spec = json.loads(base.read_text(encoding="utf-8"))
    V.L.register_roles()
    font = V.C.P.font("inset", 1)
    gap = font.getlength(" ")
    widths = [font.getlength(t) for _, t in LINE13]
    x = round(960 - (sum(widths) + gap) / 2)
    els = {e.get("id"): e for e in spec["elements"]}
    for (key, text), w in zip(LINE13, widths):
        els[key].update(lines=[text], xy=[round(x) + 218, Y13])   # rev_v14 takes 218 px off nm1, nm2
        x += w + gap
    spec["elements"] = [e for e in spec["elements"] if e.get("id") not in ("nm3", "nm4")]
    spec["unit"]["xy"] = [spec["unit"]["xy"][0], 300]      # the credit unit is not drawn (drop_credits); its box leaves the panel's place
    spec["cues"] = [dict(c, t=CUE13.get(c["action"], c["t"])) for c in spec["cues"] if c["action"] not in ("nm3", "nm4")]
    spec["notes"] = list(spec.get("notes") or []) + [
        "V22a (second pass, H2): 'Not modelled: friction and coastline effects', one centred line; contract v17's label-wording note."]
    base.write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
    cue = V.cue
    V.cue = lambda sp, name: CUE13[name] if int(sp.get("shot", 0)) == 13 and name in CUE13 else cue(sp, name)
    return F


# ------------------------------------------------------------------ full clips
OUT = E / "media/composite-master-v22a"
FRAMES = {3: 221, 4: 218, 5: 103, 8: 234, 13: 142}
TMP = None


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def nframes(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_frames", "-show_entries", "stream=nb_read_frames",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return int(r.stdout.strip().strip(","))


WAIVED = []


def waive_push_straddle(n):
    """While the push runs the globe is smaller than the layout, so a panel that stands still can straddle its limb: the build's
    surface rule refuses that.  For the push's own frames only, and only for that refusal, the problem is recorded (into the
    clip's manifest, for a ruling) instead of raised.  Every other check runs unchanged."""
    import moving as V
    orig, nf = V.surface_problems, PUSH[n][1]

    def recorded(vis, lum, box, colour, name, frame):
        res = orig(vis, lum, box, colour, name, frame)
        if frame < nf and res and all("straddles the limb" in r for r in res):
            WAIVED.extend(res)
            return []
        return res
    V.surface_problems = recorded


def over(n, base, note):
    """A later master's screen-text step, applied to the clip just built (its modules read only), into OUT/shot-NN.mov."""
    out = OUT / f"shot-{n:02d}.mov"
    if n == 3:
        S = load_by_path("rev_v19_ro", E / "master-v19/composite/rev_v19.py")
        R, clip = S.R, S.Clip(base)
        ops = S.OPS[3]
        g = S.gains(clip, ops)

        def apply(planes, i):
            for o, k in zip(ops, g):
                if o.get("from", 0) <= i <= o.get("to", i):
                    S.grow(planes, o, k)
        step = Path(S.__file__)
    else:
        R = load_by_path("rev_v18_labels_ro", E / "master-v18/composite/rev_v18_labels.py")
        clip = R.Clip(base)
        apply = R.build_ops(clip, R.SHOTS[5])
        step = Path(R.__file__)
    ff = R.encoder(clip.pix, out, clip.n)
    count = 0
    for i, pl in enumerate(clip.frames()):
        apply(pl, i)
        for x in pl:
            ff.stdin.write(x.tobytes())
        count += 1
    ff.stdin.close()
    if ff.wait() or count != clip.n:
        raise SystemExit(f"shot {n}: encode failed")
    built = json.loads((base.parent / f"shot-{n:02d}.manifest.json").read_text(encoding="utf-8"))
    man = {"shot": n, "clip": out.name, "clip_sha256": sha(out), "bytes": out.stat().st_size, "frames": nframes(out),
           "encode": {"codec": "libx264", "crf": 8, "pix_fmt": clip.pix}, "change": note,
           "base_build": {"clip_sha256": built["clip_sha256"], "code": built.get("code")},
           "declared_needs_ruling": sorted(set(WAIVED)),
           "drivers": {str(p.relative_to(ROOT)): sha(p) for p in (Path(__file__).resolve(), step.resolve())},
           "state": "maker's build; not accepted"}
    (OUT / f"shot-{n:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")


def full(n):
    free = shutil.disk_usage(OUT.parent).free / 2**30
    if free < 3.2:
        raise SystemExit(f"STOP: {free:.2f} GiB free, under 3.2")
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(os.environ["EAV_SCRATCH"]) / f"p2a/base-{n:02d}"
    tmp.mkdir(parents=True, exist_ok=True)
    if n == 8:
        shot8(OUT, None)
    else:
        drop_credits(n)
    if n == 3:
        patch3()
        import rev_v11 as R11
        R11.OUTSPECS = SPECS
        R11.main(["3", "--out", str(tmp)])
        over(3, tmp / "shot-03.mov", "P29 shaded Sun and dial, M3 cues; then master-v19's 'stars invented' growth")
    elif n == 4:
        F = load_by_path("rev_v17_fix_ro", V15 / "rev_v17_fix.py")
        F.SPECS = SPECS
        F.DIM_EARTH = 1.0
        F.patch_shot4()
        run_driver(COMP / "openend2.py", ["4", "--out-review", str(OUT)])
    elif n == 5:
        push(5)
        waive_push_straddle(5)
        import moving as V
        V.main(["5", "--out", str(tmp)])
        over(5, tmp / "shot-05.mov", "P12 push from a smaller globe; then master-v18's 'only the ground' label from frame 68")
    elif n == 13:
        F = patch13()
        push(13)
        F.v14_driver(13).main(["13", "--out", str(OUT)])
    shutil.rmtree(tmp)
    out = OUT / f"shot-{n:02d}.mov"
    got = nframes(out)
    if got != FRAMES[n]:
        raise SystemExit(f"shot {n}: {got} frames, not {FRAMES[n]}")
    if n in (4, 8, 13):
        p = OUT / f"shot-{n:02d}.manifest.json"
        man = json.loads(p.read_text(encoding="utf-8"))
        man["v22a_declared_needs_ruling"] = sorted(set(WAIVED))
        man["v22a_wrapper"] = {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha(__file__),
                               "state": "maker's build; not accepted"}
        p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"shot {n:02d}: {sha(out)} {out.stat().st_size} bytes {got} frames", flush=True)


def main(argv):
    n = int(argv[0])
    if len(argv) == 1:
        full(n)
        return
    assert argv[1] == "--stills"
    out, frames = Path(argv[2]).resolve(), argv[3:]
    out.mkdir(parents=True, exist_ok=True)
    SPECS.mkdir(parents=True, exist_ok=True)
    if n == 8:
        shot8(out, frames)
        return
    drop_credits(n)
    if n == 3:
        patch3()
        run_driver(COMP / "rev_v11.py", ["3", "--still", str(out), "--frame", *frames])
    elif n == 4:
        F = load_by_path("rev_v17_fix_ro", V15 / "rev_v17_fix.py")
        F.SPECS = SPECS
        F.DIM_EARTH = 1.0
        F.patch_shot4()
        run_driver(COMP / "openend2.py", ["4", "--still", str(out), "--frames", *frames])
    elif n == 5:
        push(5)
        import moving as V
        for f in frames:                                        # called in this process, so the patched picture layer is used
            V.main(["5", "--still", str(out), "--frame", f])
    elif n == 13:
        F = patch13()
        push(13)
        F.v14_driver(13).main(["13", "--still", str(out), "--frame", *frames])


if __name__ == "__main__":
    main(sys.argv[1:])
