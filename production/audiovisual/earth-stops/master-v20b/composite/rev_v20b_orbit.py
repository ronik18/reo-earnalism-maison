#!/usr/bin/env python3
"""V20 (maker b), composite shots 49 and 50 (review 9609f033, finding W04: everything thumbnail-sized).  Maker's state.

Built by the accepted chain (master-v15/composite/labels_v15.py -> rev_v11_wm.py / rev_v14.py) from the same plate PL-12; no
earlier module or spec is edited.  Changes only:
  camera zoom 0.50-0.53 -> about 0.58 (planet and ring about 1.15 times larger; the ring keeps the true altitude ratio and
  stays title-safe, which is what limits the zoom); ring about twice as heavy; satellite, marked spot and marked places larger;
  labels re-broken or moved clear of the larger ring.  No word, figure, cue or motion changes.

    rev_v20b_orbit.py SHOT --check | --still DIR FRAME... | --out DIR          (python -B)
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parents[1]
ROOT = EARTH.parents[2]
V15 = EARTH / "master-v15/composite"
COMP = ROOT / "docs/media-studio/render/composite"
sys.path[:0] = [str(V15), str(COMP), str(COMP.parent / "vector")]


def layout(n, s, el):
    # 50 holds exactly where 49 ends, so that the hard cut between them does not jump (clip review v20b)
    zooms, cy = ((0.58, 0.59), 0.8235) if n == 49 else ((0.59, 0.59), 0.8235)
    for k, z in zip(s["plate"]["move"]["keys"], zooms):
        k["zoom"], k["centre"] = z, [0.5, cy]
    el(s, "ring")["far"] = {"w_near": 9, "w_far": 4.5, "a_far": 0.55}
    el(s, "sat").update(r_near=28, r_floor=18)
    # labels_v15 never draws these lines; their box only has to pass the checks, clear of the larger ring
    s["unit"]["xy"] = [1820, 100]        # labels_v15 never draws these lines; their box only has to pass the checks
    if n == 49:
        el(s, "title").update(lines=["The satellites"], xy=[96, 222])
        el(s, "alt").update(lines=["altitude 35,786 km"], xy=[1824, 880], align="right")
    else:
        # every 50 label sits inside the ring, under the globe.  The dashed tether sweeps the right half at the start
        # and the left half at the end, so the opening labels sit left of it and the closing labels right of it.
        el(s, "kep").update(lines=["Kepler's third law"], xy=[96, 880])
        el(s, "per").update(lines=["period depends on size"], xy=[624, 722], align="left")
        el(s, "clk").update(xy=[1078, 478], align="left")
        el(s, "gnd").update(lines=["ground:", "not turning"], xy=[1070, 540])
        el(s, "hov").update(xy=[1070, 680])


def main(argv):
    n, mode = int(argv[0]), argv[1]
    if n not in (49, 50):
        sys.exit("rev_v20b_orbit: shots 49 and 50")
    import pkgc as K
    import rev_v11 as R11
    import labels_v15 as L
    keep_write = R11.write_spec

    def write_spec(m, orig, base):                    # both chains write their moved spec through here; ours is applied last
        p = keep_write(m, orig, base)
        if m in (49, 50):
            s = json.loads(Path(p).read_text(encoding="utf-8"))
            layout(m, s, R11.el)
            Path(p).write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8")
        return p
    R11.write_spec = write_spec
    spot, places, disc = K.draw_spot, K.draw_places, K.disc

    def bigger(fn, k):
        def draw(cv, spec, e, t):
            K.disc = lambda c, xy, r, *a, **kw: disc(c, xy, r * k, *a, **dict(kw, **({"ow": kw["ow"] * 1.4} if "ow" in kw else {})))
            try:
                fn(cv, spec, e, t)
            finally:
                K.disc = disc
        return draw
    K.DRAWERS["spot"], K.DRAWERS["places"] = bigger(spot, 1.8), bigger(places, 1.7)
    K.ENCODER = "x264-10bit"
    if n == 50:                                       # the case tag on two lines, so that the orbit passes clear of it
        one = K.text_prims

        def two(spec, t):
            out = []
            for p in one(spec, t):
                if p.get("part") != "tag":
                    out.append(p)
                    continue
                head, tail = p["shown"].split(": ", 1)
                lead, (x, y), (x0, y0, _, y1) = 62, p["xy"], p["plate"]
                low = dict(p, shown=tail, xy=(x, y + lead), plate=None)
                right = K.P.text_box(dict(low, plate=None))[2]
                out += [dict(p, shown=head + ":", plate=(x0, y0, right + K.P.TAG_PAD[0], y1 + lead)), low]
            return out
        K.text_prims = two
    L.SPECS = HERE / "specs"
    driver = L.DRIVER[n][0]
    if mode == "--check":
        args, out = [str(n)], ["--check"]
    elif mode == "--still":
        out = [argv[2]]
        args = [str(n), "--frame", *argv[3:], "--still"]
    else:
        args, out = [str(n), "--out"], [argv[2]]
    L.DRIVER[n] = (driver, args)
    if mode == "--check":                             # labels_v15 appends a folder as the last argument: give the flag there
        import os
        out = ["--check"]
        real = L.Path

        class Flag(type(real())):
            def resolve(self, *a, **k):
                return self if self.name == "--check" else super().resolve(*a, **k)

            def mkdir(self, *a, **k):
                if self.name != "--check":
                    super().mkdir(*a, **k)

            def __truediv__(self, x):
                return real("/dev/null") if self.name == "--check" else super().__truediv__(x)
        L.Path = Flag
    sys.argv = ["labels_v15", str(n), out[0]]
    if mode in ("--check", "--still"):
        # labels_v15 ends with its removed-lines note, which belongs to a build only
        try:
            L.main()
        except SystemExit as e:
            if e.code not in (0, None) and "never drawn" not in str(e.code):
                raise
        return 0
    L.main()
    dst = Path(argv[2]).resolve()
    p = dst / f"shot-{n:02d}.manifest.json"
    man = json.loads(p.read_text(encoding="utf-8"))
    clip = dst / f"shot-{n:02d}.mov"
    man.update({"clip": clip.name, "clip_sha256": hashlib.sha256(clip.read_bytes()).hexdigest(), "frames": man["frames"],
                "v20b_driver": {"path": str(Path(__file__).resolve().relative_to(ROOT)),
                                "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
                "state": "maker's build; not accepted"})
    p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
