#!/usr/bin/env python3
"""Mix 6 of the Earth-stops film (owner, 24 December 2026, section BU): the same narration and the same licensed stems as mix 5,
re-arranged and re-automated by arc-earth-v1.json, with accents synthesised by eav/scoreaccents.py. No model call, no new sample.

    PY -B build_mix6.py --repro DIR --out DIR [--record mix6-record.json]

DIR (--repro) is a bit-exact reproduction of mix 5 made with master-v7/mix5.py (arrange_mix, then arrange_mix3 with
--fast-gap-at 416.46 into DIR/mix5), holding DIR/mix5/{mix5-narration,mix5-fx}-at-master-level.wav and DIR/mix5/stems-stage.
The narration and effects stems are used as they are and refused if their sha256 differs from mix 5's record."""
import argparse, copy, json, sys, time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SOUND, EARTH = HERE.parent, HERE.parents[1]
REPO = EARTH.parents[2]
sys.path[:0] = [str(SOUND), str(REPO / "skills/earnalism-audiovisual/software")]
import arrange_mix as am          # noqa: E402
import arrange_mix3 as m3         # noqa: E402
from wavio import write_wav24     # noqa: E402
from eav import audiocheck, mix, scoreaccents as sa   # noqa: E402

TIMING = EARTH / "timing/timing-v7.json"
CONTRACT = EARTH / "prove/contract-v7.json"
ARC = HERE / "arc-earth-v1.json"


def rows():
    """The cue rows mix 5 used (master-v7/mix5.py's shot 60 tick override)."""
    path = EARTH / "master-v7/mix5.py"
    scope = {"__file__": str(path), "__name__": "mix5_rows"}
    exec(compile(path.read_text().split('tool, args = ')[0], str(path), "exec"), scope)
    return am.retime_rows(str(TIMING))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repro", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--record", default=str(HERE / "mix6-record.json"))
    a = ap.parse_args()
    t0 = time.time()
    repro, out = Path(a.repro) / "mix5", Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    m5 = json.loads((EARTH / "master-v7/records/mix5-record.json").read_text())["outputs"]
    paths = {k: repro / f"mix5-{k}-at-master-level.wav" for k in ("narration", "fx")}
    for k, p in paths.items():
        if am.sha(p) != m5[p.name]["sha256"]:
            raise SystemExit(f"REFUSED: {p.name} is not mix 5's {k} stem")
    R, T = rows()
    total_s = round(T.master_s * 24) / 24
    n = am.s(total_s)
    plan = json.loads(am.PLAN.read_text())
    spec = sa.resolve(json.loads(ARC.read_text()), T.ws, T.we)
    layers = json.loads(ARC.read_text())["layers"]
    stage = repro / "stems-stage"
    # ------------------------------------------------ bed: mix 5's cues and windows, with the arc's extra layers
    base = copy.deepcopy(plan)
    for x in layers:
        if x.get("replaces_base"):
            base["cues"][x["cue"]]["roles_db"][x["role"]] = x["db"]
    music, _, info = am.build_bed(R, T, base, stage, EARTH / "media/sfx", total_s, -32.0, -14.0, False, flat=True)
    extra = copy.deepcopy(plan)
    for c in extra["cues"].values():
        c["roles_db"] = {}
    gate = np.zeros(n, np.float32)
    for x in layers:
        if x.get("replaces_base"):
            continue
        if x["role"] in plan["cues"][x["cue"]]["roles_db"]:
            raise SystemExit(f"layer {x['cue']} {x['role']} is already in the cue")
        extra["cues"][x["cue"]]["roles_db"][x["role"]] = x["db"]
        cue = info["cues"][x["cue"]]
        i, j, f = am.s(sa.resolve_time(x["from"], T.ws, T.we)), cue["out_sample"], am.s(2.0)
        i = max(i, cue["in_sample"])
        g = np.ones(j - i, np.float32)
        g[:f] = (0.5 - 0.5 * np.cos(np.pi * np.arange(f) / f))[:len(g)]
        gate[i:j] = g
    added, _, info2 = am.build_bed(R, T, extra, stage, EARTH / "media/sfx", total_s, -32.0, -14.0, False, flat=True)
    music += added * gate[:, None]
    del added, gate
    music = m3.highpass(music, 25.0)
    # ------------------------------------------------ narration as it is, mix 5's effects, the code-made accents
    nar, fx = am.load(paths["narration"], 2), am.load(paths["fx"], 2)
    if not len(nar) == len(fx) == len(music) == n:
        raise SystemExit(f"length: narration {len(nar)}, effects {len(fx)}, music {len(music)}, expected {n}")
    Pn, Pfx, Pm = sa.frame_power(nar), sa.frame_power(fx), sa.frame_power(music)
    probe = out / "narration-probe.wav"
    am.write_f32(probe, nar, 2)
    speech = sa.speech_windows(audiocheck.speech_spans(probe), len(Pn))
    probe.unlink()
    accents, accent_rows, trims = sa.fit_accents(spec, n, Pfx, Pn, speech, min_margin=13.6)
    Pf = sa.frame_power(fx + accents)
    g, ginfo = sa.bed_gain(spec, Pm, Pf, Pn, speech, T.ws, T.we, total_s, min_margin=13.0)
    gs = np.interp(np.arange(n), (np.arange(len(g)) + 0.5) * sa.FRAME, g)
    music *= (10 ** (gs / 20)).astype(np.float32)[:, None]
    del gs
    # silent after the last word, as mix 5 (contract es15), and no click at the end
    end = am.s(float(T.we[-1]) + 0.05)
    f = am.s(1.2)
    fall = np.ones(n, np.float32)
    fall[end - f:end] = (0.5 + 0.5 * np.cos(np.pi * np.arange(f) / f)).astype(np.float32)
    fall[end:] = 0
    music *= fall[:, None]
    fxa = m3.tail_fade(fx + accents, am.SR)
    master = out / "mix6-master-24bit.wav"
    write_wav24(master, nar.astype(np.float64) + music + fxa, am.SR)
    first = mix.measure(master)
    if first["true_peak"] > -1.2 or not -14.6 <= first["lufs"] <= -13.4:
        raise SystemExit(f"REFUSED: {first}; the narration's level is not changed to meet it, change the arc")
    files = {}
    for name, arr in (("music", music), ("fx", fxa), ("accents", accents), ("bed", music + fxa)):
        p = out / f"mix6-{name}-at-master-level.wav"
        write_wav24(p, arr, am.SR)
        files[p.name] = p
    files[master.name] = master
    rep = out / "mix6-audio-check.json"
    rep.unlink(missing_ok=True)
    r = am.eav("audio-check", "--master", str(master), "--narration", str(paths["narration"]), "--music",
               str(files["mix6-bed-at-master-level.wav"]), "--contract", str(CONTRACT), "--out", str(rep), "--allow-missing")
    check = json.loads(rep.read_text())
    rec = {"schema": "earth-stops.mix6-record/1",
           "owner_words": "Make the background instrumental very attractive to grab and retain user's interest.",
           "nobody_has_listened": True, "seconds": round(n / am.SR, 3),
           "inputs": {"timing": am.sha(TIMING), "contract": am.sha(CONTRACT), "arc": am.sha(ARC), "build_script": am.sha(__file__),
                      "scoreaccents_module": am.sha(sa.__file__), "narration_stem": am.sha(paths["narration"]),
                      "mix5_effects_stem": am.sha(paths["fx"]), "stems": {**info["stems"], **info2["stems"]}},
           "accents": accent_rows, "accent_trims_db": trims, "bed": ginfo, "master_measure": first,
           "audio_check": {"exit_code": r.returncode, "stdout": r.stdout.strip().splitlines(), "checks": check["checks"]},
           "outputs": {k: {"sha256": am.sha(p), "bytes": p.stat().st_size} for k, p in files.items()},
           "wall_s": round(time.time() - t0, 1)}
    Path(a.record).write_text(json.dumps(rec, indent=1, default=float) + "\n")
    print(json.dumps({"measure": first, "bed": {k: v for k, v in ginfo.items() if k != "gaps_lifted"}, "gaps": len(ginfo["gaps_lifted"]),
                      "trims": trims, "checks": check["checks"], "wall_s": rec["wall_s"]}, default=float))


if __name__ == "__main__":
    main()
