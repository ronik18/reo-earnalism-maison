#!/usr/bin/env python3
"""V17 diagram shots (findings of full-master-review-4f2313eebf14-20261224.md).  Maker's state: nothing here accepts a clip.

  6, 9, 35  D03  lit props, a perspective ground and a lit sphere (rev_v17_stage.py); words, cues, positions and motion unchanged
  12        D16  'per cent' on both labels of the screen
  30        D07  the degree sign on the two temperatures
  48        D18  the lone wedge glyph before 'exaggerated' taken out of the reading line; the word keeps the wedge's colour
  51        D08  the globe a little smaller and 30 px right, inside title-safe on the left
  52        D08  a turning Earth under the two sentences, coming to rest
  60        D15  a signed scale through -0.25 ms on the chart

    rev_v17_diagrams.py SHOT --check | --stills DIR --frame F.. | --out DIR     (python -B)
"""
import contextlib
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(ROOT / "docs/media-studio/render/vector")]
import rev_v17_stage as ST      # noqa: E402
import rollout as RO            # noqa: E402
import pictures as P            # noqa: E402
import rev_v10 as V             # noqa: E402

SHOTS = (6, 9, 12, 30, 35, 48, 51, 52, 60)
FINDINGS = {6: ["D03"], 9: ["D03"], 12: ["D16"], 30: ["D07"], 35: ["D03"], 48: ["D18"], 51: ["D08"], 52: ["D08"], 60: ["D15"]}
EAST09 = (1500.0, 1640.0, 240.0)          # as the accepted V16 clip of shot 9 (rev_v16_09.py)


def reword(spec, key, text):
    spec["strings"][key] = text
    spec["plan_text"] = list(spec.get("plan_text", [])) + [text]


def change(n: int, spec) -> None:
    """Changes to the loaded spec or scene tables of shot n, inside the accepted recipe."""
    if n == 12:
        reword(spec, "third", "about a third of a per cent")
    elif n == 30:
        reword(spec, "min", "-178 °C")
        reword(spec, "max", "+117 °C")
    elif n == 48:
        without_key_swatch()
    elif n == 51:
        RO.C51, RO.R51 = C51, R51
    elif n == 52:
        turning_earth(spec)
    elif n == 60:
        scale_below_zero(spec)


C51, R51 = (420.0, 560.0), 270.0          # accepted: (390, 560), 300 - its left limb stood 90 px from the frame edge, under title-safe
EARTH52 = (960.0, 1385.0, 640.0)          # centre and radius: the planet rises into the frame under the two sentences
RATE52 = 5.0                              # degrees a second, eastward
REST52 = 1.0                              # s before the end by which the turn has stopped


def without_key_swatch() -> None:
    """D18: the small wedge before 'exaggerated' read as a stray mark.  The word keeps the wedge's amber, which is its key."""
    scene = RO.SCENES[48]

    def cleaned(s, t):
        pr, st = scene(s, t)
        return [p for p in pr if not str(p.get("name", "")).startswith("key-")], st
    RO.SCENES[48] = cleaned


def turning_earth(spec) -> None:
    """D08: the planet the two sentences speak of.  It turns eastward (the spin that would have to be taken away) and comes to rest
    from the word 'take' on, so that it stands still under the corner tag 'Case 3: no spin left' at the end.  No agent is drawn."""
    base = RO.PICTURES[52]
    start = P.cues(spec)["take"]

    def angle(t: float, end: float) -> float:
        run = max(end - REST52 - start, 0.5)
        u = min(max((t - start) / run, 0.0), 1.0)
        # rate falls linearly from RATE52 to 0 over `run`
        return RATE52 * (min(t, start) + run * (u - u * u / 2.0))

    def picture(s, st, i, n, params, prev=None):
        pic = base(s, st, i, n, params, prev)
        deg = -40.0 + angle(i / P.FPS, n / P.FPS)
        cx, cy, r = EARTH52
        RO.paste(pic, RO.side_img(params, r, math.radians(deg)), cx, cy)
        return pic
    RO.PICTURES[52] = picture


YEAR_DX = 58.0                            # the mark '2015' stands that much further right, still under its bar, clear of '-0.25'


def scale_below_zero(spec) -> None:
    """D15: a signed scale.  The axis goes on below zero to a tick at -0.25 ms (the deepest of the F-44 means, arithmetic A2.22, is
    -0.248), and a faint dotted line at that height comes in under the 2020 to 2025 group with its bars, so that they can be read
    against it.  The bars stay at the axis's own scale.  The corner tag 'In 2015' stays: contract v11 es14 asks for it on every
    frame of the shot."""
    import rev7 as R7
    scene = RO.SCENES[60]
    reword(spec, "tick_below", "\u22120.25")
    v_max = float(spec["chart"]["axis_max"])
    y = RO.Y60_0 + (RO.Y60_3 - RO.Y60_0) * -0.25 / v_max

    def extended(s, t):
        pr, st = scene(s, t)
        a = RO.fade(t, P.cues(s)["axis_and_note"], 0.5)
        more = [RO.L([(RO.AX60, RO.Y60_0), (RO.AX60, y)], RO.INK2, 3, 0.9 * a, caps=False, name="axis"),
                RO.L([(RO.AX60 - 14, y), (RO.AX60, y)], RO.INK2, 3, 0.9 * a, caps=False, name="tick"),
                RO.T(s, "tick_below", "note", (RO.AX60 - 30, y + 35), RO.INK, a, align="right")]
        bars = R7.later_bars(s)
        ab = RO.fade(t, float(R7.later_cue(s, 1)["t"]) - RO.LEAD, 0.35)
        if ab > 0.001:
            ends = bars[0]["x"] - R7.LATER_W / 2 - R7.ROW_PAD, bars[-1]["x"] + R7.LATER_W / 2 + R7.ROW_PAD
            more.append(RO.L([(ends[0], y), (ends[1], y)], RO.INK2, 2.0, 0.7 * ab, dash=(3, 8), caps=False, name="minus-quarter"))
        pr = [dict(p, xy=(p["xy"][0] + YEAR_DX, p["xy"][1])) if p.get("key") == "year" else p for p in pr]
        return pr + [V.raised(p, V.RAISE60) for p in more], st
    RO.SCENES[60] = extended


def main(argv):
    n = int(argv[0])
    if n not in SHOTS:
        sys.exit(f"rev_v17_diagrams: no change for shot {n}")
    ST.install()
    if n == 9:
        RO.EAST09 = EAST09
    base_recipe = V.recipe

    @contextlib.contextmanager
    def recipe(m):
        with base_recipe(m) as spec:
            change(m, spec)
            yield spec
    V.recipe = recipe
    V.SHOTS = tuple(sorted(set(V.SHOTS) | set(SHOTS)))
    if n in (12, 48, 51, 52, 60):
        import globes_v15 as GV          # NASA's own night lights for the small globe, as the accepted V15 builds (52's globe too)
        GV.SHOTS = tuple(sorted(set(GV.SHOTS) | {52}))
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
        m["v17_driver"] = {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": V.sha(__file__),
                           "stage_sha256": V.sha(ST.__file__), "sprites": ST.sprite_record()["sprites"] if n in (6, 9) else {}}
        p.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
