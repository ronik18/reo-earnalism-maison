#!/usr/bin/env python3
"""V22 (maker b), diagram shots 33, 60 and 63, on the V20 recipe.  Proof-round build; nothing here accepts a clip.

  33  G09/"small dim loop": globe 22% larger (R 270 -> 330), loop, arrow heads and beads heavier; text column and labels follow.
      The globe stays cloudless (contract es08: today's clouds are never shown as the weather of a planet with no spin).
  60  G09: axis, ticks, axis title, day ring, zoom note and `2015` stand from frame 0; the globe larger (R 165 -> 212); the ring's bright
      seam dot removed so that nothing reads as a data point beside the axis.
  63  G08: the second figure and its bar arrive 1.5 s (36 frames) earlier.  Nothing else.

No word, number or bar length changes.  No earlier module or spec is edited.

    rev_v22b.py SHOT --out DIR | --stills DIR FRAME... | --check        (python -B)
"""
import contextlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V20 = HERE.parent / "master-v20b/composite"
sys.path.insert(0, str(V20))
import rev_v20b as M            # noqa: E402
import rev_v20b_more            # noqa: E402,F401  (adds shots 33 and 63 to M.SHOTS)

SHOTS = (33, 60, 63)
EARLIER_63 = 1.5                # s
C33, R33, X33 = (520.0, 690.0), 330.0, 984.0
C60, R60 = (380.0, 560.0), 212.0
STATIC60 = {"axis", "tick", "minor-tick", "day-ring", "seam", "feed"}
STATIC60_TEXT = {"tick_0", "tick_1", "tick_2", "tick_3", "axis_title", "zoom_note", "year"}


def change33(RO, spec):
    base = RO.SCENES[33]

    def scene(s, t):
        pr, st = base(s, t)
        out = []
        for p in pr:
            if p["k"] == "text" and p["key"] == "textbook":
                p = dict(p, xy=(p["xy"][0], 510.0))
            elif p["k"] == "text" and p["key"] == "end":
                p = dict(p, xy=(p["xy"][0], 830.0))
            elif p.get("name") == "cell-arrow":
                p = dict(p, width=10.0, **({"head": 36.0} if p.get("head") else {}))
            elif p.get("name") == "bead":
                p = dict(p, r=11.0)
            out.append(p)
        return out, st
    RO.SCENES[33] = scene


def change60(RO, P):
    base = RO.SCENES[60]

    def static(p):
        return p["key"] in STATIC60_TEXT if p["k"] == "text" else p.get("name") in STATIC60

    def scene(s, t):
        pr, st = base(s, t)
        early = 1.0                                   # by now the chart's frame is complete and the bar has not started
        if t < early:
            full, _ = base(s, early)
            pr = [p for p in pr if not static(p)] + [p for p in full if static(p)]
        # v7b proof review: the bright seam dot read as a chart point at 1 ms.  It goes; the dashed feed starts on the ring.
        out = []
        for p in pr:
            if p.get("name") == "seam":
                continue
            if p.get("name") == "feed":
                (x0, y0), end = p["pts"]
                p = dict(p, pts=[(x0 - 14.0, y0 - 6.0), end])
            out.append(p)
        return out, st
    RO.SCENES[60] = scene


def text_gate(n, P, params, spec):
    """Raise if any text box of any frame falls outside 5 % title-safe or into the emblem area (top right)."""
    tag = P.tag_box(spec)
    bad = []
    for i in range(int(spec["frames"])):
        t = i / P.FPS
        cam = P.camera(spec, params, t)
        for p in P.scene(spec, t)[0]:
            if p["k"] != "text" or p["alpha"] < 0.02:
                continue
            if p["key"] == "case_tag":
                b = tag
            else:
                b = P.prim_box(p) if p.get("hud") else P.to_screen(P.prim_box(p), cam)
            if b[0] < 95.5 or b[1] < 53.5 or b[2] > 1824.5 or b[3] > 1026.5:
                bad.append((i, p["key"], "outside title-safe"))
            if b[2] > 1700 and b[1] < 210:
                bad.append((i, p["key"], "emblem area"))
    if bad:
        raise RuntimeError(f"shot {n}: {len(bad)} layout breach(es), first: {bad[:4]}")


def patch():
    build20 = M.build

    def build(n):
        V, P, _ = build20(n)
        under = V.recipe

        @contextlib.contextmanager
        def recipe(m):
            with under(m) as spec:
                import rollout as RO
                mods, keep = [(RO, ("C33", "R33", "RLO33", "RHI33", "X33", "C60", "R60"))], []
                if m == 60:
                    import rev6
                    mods.append((rev6, ("C60", "R60")))
                for mod, names in mods:
                    keep += [(mod, k, getattr(mod, k)) for k in names]
                scenes = dict(RO.SCENES)
                try:
                    if m == 33:
                        RO.C33, RO.R33, RO.X33 = C33, R33, X33
                        RO.RLO33, RO.RHI33 = R33 + 14.0, R33 + 84.0
                        change33(RO, spec)
                    elif m == 60:
                        for mod, _names in mods:
                            mod.C60, mod.R60 = C60, R60
                        change60(RO, P)
                    elif m == 63:
                        for q in spec["cues"]:
                            if q["action"] == "shorter" and not q.get("v22"):
                                q["t"], q["v22"] = float(q["t"]) - EARLIER_63, True
                    text_gate(m, P, V.params_v10(), spec)
                    yield spec
                finally:
                    for mod, k, v in keep:
                        setattr(mod, k, v)
                    RO.SCENES.update(scenes)
        V.recipe = recipe
        return V, P, recipe
    M.build = build


def main(argv):
    n = int(argv[0])
    if n not in SHOTS:
        sys.exit(f"rev_v22b: no change for shot {n}")
    patch()
    rc = M.main(argv)
    if not rc and argv[1] == "--out":
        p = Path(argv[2]).resolve() / f"shot-{n:02d}.manifest.json"
        man = json.loads(p.read_text(encoding="utf-8"))
        import rev_v10 as V
        for f in (Path(__file__), V20 / "rev_v20b_more.py"):
            man["code"][str(f.resolve().relative_to(M.ROOT))] = V.sha(f.resolve())
        p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
