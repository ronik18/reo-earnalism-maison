#!/usr/bin/env python3
"""Per-section report of mix 6 against mix 5 (meters only; nobody has listened).

    PY -B measure_mix6.py --repro DIR --mix6 DIR [--out mix6-sections.json]

DIR (--repro) is build_mix6.py's mix 5 reproduction, DIR (--mix6) its output folder. Music plus effects is read as
master minus narration stem, the same way for both mixes. A margin is narration minus music-plus-effects on 3 s
K-weighted windows that are at least half speech (the R-C3 window)."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_mix6 as b6                                  # noqa: E402  (sets sys.path for am, sa, mix, audiocheck)
from build_mix6 import am, audiocheck, mix, sa           # noqa: E402

SECTIONS = (("hook", 0.0), ("question", 15.11), ("case one", 33.39), ("case two", 116.25), ("case three, the sky", 173.57),
            ("weather", 259.87), ("magnetic field", 284.78), ("sea and Moon", 340.51), ("satellites", 392.63),
            ("could anything do this", 417.46), ("the answer", 443.28), ("the real Earth", 482.88), ("closing hold", 526.68))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repro", required=True)
    ap.add_argument("--mix6", required=True)
    ap.add_argument("--out", default=str(HERE / "mix6-sections.json"))
    a = ap.parse_args()
    repro, out6 = Path(a.repro) / "mix5", Path(a.mix6)
    rec = json.loads((HERE / "mix6-record.json").read_text())
    _, T = b6.rows()
    spec = sa.resolve(json.loads(b6.ARC.read_text()), T.ws, T.we)
    narration = repro / "mix5-narration-at-master-level.wav"
    nar = am.load(narration, 2)
    n = len(nar)
    Pn = sa.frame_power(nar)
    Sn = sa.st_series(Pn)
    speech = sa.speech_windows(audiocheck.speech_spans(narration), len(Pn))
    masters = {"mix5": repro / "mix5-master-24bit.wav", "mix6": out6 / "mix6-master-24bit.wav"}
    P, beds, whole = {}, {}, {}
    for k, p in masters.items():
        x = am.load(p, 2)
        beds[k] = x - nar
        P[k] = sa.frame_power(beds[k])
        m = mix.measure(p)
        whole[k] = {"sha256": am.sha(p), "integrated_lufs": m["lufs"], "true_peak_dbtp": m["true_peak"], "lra_lu": m["lra"]}
        del x
    margin = {k: Sn - sa.st_series(P[k]) for k in P}
    moment = {k: sa.loudness(np.convolve(P[k], np.ones(8) / 8, mode="full")[:len(P[k])]) for k in P}
    stats = lambda v: {"min": round(float(v.min()), 1), "median": round(float(np.median(v)), 1)} if len(v) else None
    gaps = sa.find_gaps(T.ws, T.we, n / am.SR)
    ends = [s for _, s in SECTIONS[1:]] + [n / am.SR]
    rows = []
    for (name, lo), hi in zip(SECTIONS, ends):
        i, j = int(lo * 20), min(int(hi * 20), len(Pn))
        row = {"section": name, "from_s": lo, "to_s": round(hi, 3)}
        for k in P:
            ok = speech[i:j] & ~np.isnan(Sn[i:j])
            v = margin[k][i:j][ok]
            v = v[np.isfinite(v) & (v < 100)]
            pauses = [round(float(moment[k][int(x * 20) + 8:int(y * 20)].max()), 1)
                      for x, y in gaps if lo - 1.6 <= x < hi - 1.6 and int(y * 20) > int(x * 20) + 8]
            pauses = [v_ if v_ > -70 else "silent" for v_ in pauses]
            row[k] = {"voice_margin_lu": stats(v), "music_and_effects_lufs": round(float(sa.loudness(P[k][i:j].mean())), 1),
                      "pause_peaks_momentary_lufs": pauses}
        row["accents"] = [{"id": r["id"], "from_s": r["from_s"], "level_lufs_momentary": r["level_lufs_momentary"],
                           "turned_down_db": rec["accent_trims_db"].get(r["id"], 0.0)}
                          for r in rec["accents"] if lo - 4 <= r["from_s"] < hi - 4 or (name == "hook" and r["from_s"] < hi - 4)]
        rows.append(row)
    silences = []
    for x, y in spec["silences"]:
        i, j = am.s(x), min(am.s(y), n)
        rms = lambda z: None if not z[i:j].any() else round(float(20 * np.log10(np.sqrt((z[i:j] ** 2).mean()))), 1)
        silences.append({"from_s": round(x, 3), "to_s": round(min(y, n / am.SR), 3),
                         "music_and_effects_rms_dbfs": {k: rms(beds[k]) for k in P}})
    # places where mix 6's music and effects sit well under mix 5's while the voice speaks
    s5, s6 = sa.st_series(P["mix5"]), sa.st_series(P["mix6"])
    d = s6 - s5
    with np.errstate(invalid="ignore"):
        low = np.where(speech & (d < -3.0) & (s5 > -60))[0]      # where both are near silence a difference means nothing
    spans = []
    for f in low:
        if spans and f - spans[-1][1] <= 20:
            spans[-1][1] = int(f)
        else:
            spans.append([int(f), int(f)])
    dips = [{"window_end_from_s": x / 20, "window_end_to_s": y / 20, "lowest_vs_mix5_db": round(float(d[x:y + 1].min()), 1)}
            for x, y in spans]
    stems = {k: out6 / f"mix6-{k}-at-master-level.wav" for k in ("music", "fx", "accents")}
    identity = None
    if all(p.is_file() for p in stems.values()):
        rest = beds["mix6"] - am.load(stems["music"], 2) - am.load(stems["fx"], 2)
        acc = am.load(stems["accents"], 2)
        identity = {"master_minus_music_effects_narration_peak_dbfs": round(float(20 * np.log10(np.abs(rest).max() + 1e-12)), 1),
                    "accents_nonzero_inside_a_silence": any(acc[am.s(x):min(am.s(y), n)].any() for x, y in spec["silences"])}
    res = {"schema": "earth-stops.mix6-sections/1", "nobody_has_listened": True, "seconds": round(n / am.SR, 3),
           "word_check": "not run: no speech recogniser model is in this container", "whole": whole,
           "speech_windows": int((speech & ~np.isnan(Sn)).sum()), "narration_identity": identity, "sections": rows,
           "silences": silences, "under_mix5_by_over_3db": dips,
           "inputs": {"measure_script": am.sha(__file__), "record": am.sha(HERE / "mix6-record.json")}}
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({"whole": whole, "identity": identity, "windows": res["speech_windows"], "silences": silences,
                      "dips": dips}))
    for r in rows:
        print(r["section"], {k: (r[k]["voice_margin_lu"], r[k]["music_and_effects_lufs"], r[k]["pause_peaks_momentary_lufs"])
                             for k in P})


if __name__ == "__main__":
    main()
