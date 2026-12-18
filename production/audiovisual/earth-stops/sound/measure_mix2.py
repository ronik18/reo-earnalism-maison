#!/usr/bin/env python3
"""Measure a mix made by arrange_mix2.py: the contract's rows R-C2 and R-C3 from the stems at master level, the margin's distribution, what the bed did in every
narration gap of 0.8 s or more, whether the bed still moves in the short gaps, the 43/86 Hz lines, the low end, the tail.

  nice -n 10 python3 -B -I measure_mix2.py --dir DIR --tag mix2- --timing ../timing/timing-v5.json --contract ../prove/contract-v3.json --record mix2-record.json
        --mix1-dir DIR1 --out measure.json [--figure lines.png]

The meters here are the skill's (ebur128 through ffmpeg); nothing in this file is a threshold of the contract except what `audiocheck.thresholds_from_contract` reads.
A measurement is not an acceptance: what needs ears is named NEEDS A LISTENER in the record.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arrange_mix as am  # noqa: E402
import arrange_mix2 as m2  # noqa: E402
import measure_mix as mm  # noqa: E402

SR = am.SR
DB = lambda v: 20 * np.log10(np.maximum(v, 1e-12))  # noqa: E731


def momentary_series(path):
    """[(t, M)] ebur128 momentary (400 ms) loudness at 100 ms steps."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"], check=True, capture_output=True, text=True)
    out = []
    for m in re.finditer(r"t:\s*([\d.]+)\s+TARGET:\S+\s+LUFS\s+M:\s*(\S+)\s+S:", r.stderr):
        try:
            out.append((float(m.group(1)), float(m.group(2))))
        except ValueError:
            pass
    return out


def pctl(v, q):
    return round(float(np.percentile(v, q)), 2)


def band_fraction_below(x, hz, n=1 << 18):
    """Share of power (dB re total) below hz in a mono signal, averaged 262,144-point spectra of up to 40 evenly spaced blocks."""
    starts = np.linspace(0, max(0, len(x) - n), 40).astype(int)
    P = np.zeros(n // 2 + 1)
    for s0 in starts:
        P += np.abs(np.fft.rfft(x[s0:s0 + n] * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1 / SR)
    return float(10 * np.log10(P[f < hz].sum() / P.sum() + 1e-30))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--tag", default="mix2-")
    ap.add_argument("--timing", required=True)
    ap.add_argument("--contract", required=True)
    ap.add_argument("--record", required=True)
    ap.add_argument("--mix1-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--figure", default=None)
    ap.add_argument("--stems", default=None, help="the stem folder (for the before side of the notch figure)")
    a = ap.parse_args(argv)
    from eav import audiocheck, mix  # noqa: E402
    d, d1 = Path(a.dir), Path(a.mix1_dir)
    P = lambda name: d / f"{a.tag}{name}.wav"  # noqa: E731
    M, N, B, MU, FX = P("master-24bit"), P("narration-at-master-level"), P("bed-at-master-level"), P("music-at-master-level"), P("fx-at-master-level")
    rec = json.loads(Path(a.record).read_text())
    R, T = am.retime_rows(a.timing)
    total_s = round(T.master_s * 24) / 24
    g = np.load(d / f"{a.tag}gain-curve-db.npy")
    out = {"files": {p.name: {"sha256": am.sha(p), "bytes": p.stat().st_size} for p in (M, N, B, MU, FX)}}
    out["loudness"] = {k: mix.measure(p) for k, p in (("master", M), ("narration", N), ("bed_with_effects", B), ("music_only", MU), ("effects_only", FX))}
    th = audiocheck.thresholds_from_contract(a.contract)
    out["contract_thresholds_read"] = th
    sn, sb, sm, sf = (audiocheck.short_term_series(p) for p in (N, B, MU, FX))
    spans = audiocheck.speech_spans(N)
    win = audiocheck.speech_windows(sn, spans, 0.5)
    bmap, mmap = {round(t * 10): s for t, s in sb}, {round(t * 10): s for t, s in sm}
    marg = [(t, s - bmap[round(t * 10)]) for t, s in win if round(t * 10) in bmap]
    margm = [(t, s - mmap[round(t * 10)]) for t, s in win if round(t * 10) in mmap]
    gv = np.array([v for _, v in marg])
    out["narration_short_term"] = {"floor": th["min_short_term"], "windows": len(win), "min_lufs": round(min(s for _, s in win), 2),
                                   "quietest_moments": [{"window_end_s": round(t, 1), "lufs": round(s, 2)} for t, s in mm.dedup(win, lambda p: p[1], 10.0, 5, False)]}
    out["margin"] = {"threshold_lu": th["min_margin"], "windows": len(marg), "min_lu": round(float(gv.min()), 2), "median_lu": pctl(gv, 50), "p10_lu": pctl(gv, 10), "p90_lu": pctl(gv, 90),
                     "max_lu": round(float(gv.max()), 2), "share_in_14_to_18_band": round(float(((gv >= 14) & (gv <= 18)).mean()), 3),
                     "share_below_14": round(float((gv < 14).mean()), 3), "share_above_18": round(float((gv > 18).mean()), 3),
                     "windows_below_12_5": int((gv < 12.5).sum()), "windows_below_contract_threshold": int((gv < th["min_margin"]).sum()),
                     "worst_10_moments_3s_window_end_s": [{"t_s": round(t, 1), "margin_lu": round(v, 2)} for t, v in mm.dedup(marg, lambda p: p[1], 10.0, 10, False)],
                     "music_only_min_lu": round(min(v for _, v in margm), 2), "music_only_median_lu": pctl([v for _, v in margm], 50)}
    ts = np.array([t for t, _ in marg])
    m10 = []
    for t0 in np.arange(ts.min(), ts.max() - 10, 5.0):
        sel = (ts >= t0) & (ts < t0 + 10)
        if sel.sum() >= 50:
            m10.append((float(t0), float(gv[sel].mean())))
    out["margin"]["worst_10s_windows_mean_lu"] = [{"from_s": round(t, 1), "to_s": round(t + 10, 1), "mean_margin_lu": round(v, 2)} for t, v in mm.dedup(m10, lambda p: p[1], 10.0, 10, False)]
    # the effects' own margin against R-C3 (their ST series is only defined where they sound; windows with no effect read -inf and are skipped)
    fmap = {round(t * 10): s for t, s in sf}
    margf = [(t, s - fmap[round(t * 10)]) for t, s in win if round(t * 10) in fmap and fmap[round(t * 10)] > -70]
    out["margin"]["effects_only_min_lu"] = round(min(v for _, v in margf), 2) if margf else None
    out["margin"]["effects_only_windows"] = len(margf)
    # gaps of 0.8 s or more
    mom = momentary_series(B)
    mt, mv = np.array([t for t, _ in mom]), np.array([v for _, v in mom])
    stt, stv = np.array([t for t, _ in sb]), np.array([v for _, v in sb])
    gaps = m2.find_gaps(T.ws, T.we, total_s)
    rows = []
    lev = np.full(len(g), -120.0)
    cues = rec["bed_build"]["cues"]
    for c in cues.values():
        lev[int(c["in_s"] / 0.05):int(c["out_s"] / 0.05)] = 0
    for (a0, b0) in gaps:
        fa, fb = int(a0 / 0.05), min(len(g) - 1, int(b0 / 0.05))
        pres = (lev[fa:max(fb, fa + 1)] > -100).sum() >= 6
        row = {"from_s": round(a0, 3), "to_s": round(b0, 3), "length_s": round(b0 - a0, 3), "bed_present": bool(pres)}
        if pres:
            sel = (mt >= a0) & (mt <= b0)
            before = (mt >= a0 - 1.0) & (mt < a0)
            after = (mt > b0) & (mt <= b0 + 0.6)
            gb, gp = float(g[max(0, fa - 1)]), float(g[fa:fb + 1].max())
            rise = gp - gb
            tpk = fa + int(np.argmax(g[fa:fb + 1]))
            up_t = down_t = None
            if rise > 0.3:
                for i in range(fa, tpk + 1):
                    if g[i] >= gb + 0.1 * rise:
                        i10 = i
                        break
                for i in range(fa, tpk + 1):
                    if g[i] >= gb + 0.9 * rise:
                        i90 = i
                        break
                up_t = (i90 - i10 + 1) * 0.05
                ga_ = float(g[min(len(g) - 1, fb + 1)])
                hi = [i for i in range(tpk, fb + 1) if g[i] >= gp - 0.1 * (gp - ga_)]
                lo = [i for i in range(tpk, min(len(g), fb + 4)) if g[i] <= ga_ + 0.1 * (gp - ga_)]
                if hi and lo:
                    down_t = (lo[0] - hi[-1] + 1) * 0.05
                    row["down_ramp_finished_s_before_next_word"] = round(float(b0 - (lo[0] + 1) * 0.05), 3)
            row.update({"bed_momentary_before_gap_lufs": round(float(np.max(mv[before])), 1) if before.any() else None,
                        "bed_momentary_peak_in_gap_lufs": round(float(np.max(mv[sel])), 1) if sel.any() else None,
                        "bed_short_term_at_gap_end_lufs": round(float(stv[np.argmin(abs(stt - b0))]), 1),
                        "bed_momentary_after_gap_lufs": round(float(np.max(mv[after])), 1) if after.any() else None,
                        "gain_rise_db": round(rise, 2), "ramp_up_10_to_90_s": up_t, "ramp_down_10_to_90_s": down_t})
        rows.append(row)
    out["gaps_0_8_s_or_more"] = {"count_total": len(rows), "count_with_bed": sum(1 for r in rows if r["bed_present"]), "rows": rows}
    # the bed's gain in the short gaps (0.15 to 0.8 s between words): it must stay ducked, no rise-and-fall
    # windows wholly inside a cue (the music present for all of the 3 s)
    inside = np.array([lev[max(0, int((t - 3.0) / 0.05)):int(t / 0.05)].min() > -100 for t, _ in marg])
    gi = gv[inside]
    out["margin"]["inside_cues_only"] = {"windows": int(inside.sum()), "median_lu": pctl(gi, 50), "p10_lu": pctl(gi, 10), "p90_lu": pctl(gi, 90), "min_lu": round(float(gi.min()), 2), "max_lu": round(float(gi.max()), 2),
                                         "share_in_14_to_18_band": round(float(((gi >= 14) & (gi <= 18)).mean()), 3), "share_below_14": round(float((gi < 14).mean()), 3), "share_above_18": round(float((gi > 18).mean()), 3)}
    short = []
    ws, we = np.asarray(T.ws), np.asarray(T.we)
    for i in range(len(ws) - 1):
        a0, b0 = we[i], ws[i + 1]
        if 0.15 <= b0 - a0 < 0.8:
            fa, fb = int(a0 / 0.05), int((b0 + 0.1) / 0.05) + 1
            if lev[min(fa, len(lev) - 1)] > -100:
                short.append((float(a0), float(g[fa:fb + 1].max() - g[fa - 1])))
    sv = np.array([v for _, v in short])
    out["short_gaps"] = {"count": len(short), "max_gain_rise_db_inside_the_gap_plus_0_1s": round(float(sv.max()), 2), "p99_db": pctl(sv, 99), "median_db": pctl(sv, 50),
                         "count_over_1_5_db": int((sv > 1.5).sum()), "worst": [{"gap_start_s": round(t, 2), "rise_db": round(v, 2)} for t, v in sorted(short, key=lambda p: -p[1])[:5]],
                         "gain_rise_db_around_mix1_exit_ramp_spots_within_1_5s": {f"{c}": round(float(g[int(c / 0.05):int((c + 1.5) / 0.05)].max() - g[int(c / 0.05) - 1]), 2) for c in (183.55, 261.3)}}
    # gain steps
    st = np.abs(np.diff(g))
    out["gain_steps"] = {"max_db_per_50ms": round(float(st.max()), 3), "frames_over_1db": int((st > 1.0).sum()), "gain_min_db": round(float(g.min()), 1), "gain_max_db": round(float(g.max()), 1)}
    # masking 2-5 kHz
    nar, bed, mas = am.load(N, 2), am.load(B, 2), am.load(M, 2)
    nm, bm_ = nar.mean(axis=1), bed.mean(axis=1)
    nb, bb = mm.band_power(nm, 2000, 5000), mm.band_power(bm_, 2000, 5000)
    ndb = 10 * np.log10(np.maximum(nb, 1e-20))
    act = ndb > (np.percentile(ndb, 95) - 30)
    tt = (np.arange(len(ndb)) + 0.5) * 4800 / SR
    k5 = np.ones(5) / 5
    ns, bs = np.convolve(nb, k5, "same"), np.convolve(bb, k5, "same")
    diff = 10 * np.log10(np.maximum(bs, 1e-20)) - 10 * np.log10(np.maximum(ns, 1e-20))
    cand = [(float(tt[i]), float(diff[i])) for i in range(len(diff)) if act[i] and ndb[i] > -85]
    wm = mm.dedup(cand, lambda p: p[1], 5.0, 10, True)
    out["masking_2_5khz"] = {"method": "0.5 s power mean of 2-5 kHz band power, bed (music and effects) minus narration, both at master level, frames where the narration band is within 30 dB of its 95th percentile",
                             "frames_considered": len(cand), "median_bed_minus_narration_db": round(float(np.median([v for _, v in cand])), 1),
                             "worst_10_moments": [{"t_s": round(t, 1), "bed_minus_narration_db": round(v, 1)} for t, v in wm],
                             "reading": "no contract threshold; a bed within about 12 dB of the narration in this band at a moment is where consonants may be masked: NEEDS A LISTENER"}
    # silence, clipping, tail
    mono = mas.mean(axis=1)
    fdb = mm.frame_db(mono, 4800)
    low = fdb < -70
    runs, s0 = [], None
    for i, v in enumerate(list(low) + [False]):
        if v and s0 is None:
            s0 = i
        elif not v and s0 is not None:
            if (i - s0) * 0.1 >= 0.3:
                runs.append({"from_s": round(s0 * 0.1, 2), "to_s": round(i * 0.1, 2), "length_s": round((i - s0) * 0.1, 2), "min_frame_dbfs": round(float(fdb[s0:i].min()), 1)})
            s0 = None
    out["silence"] = {"frames_100ms_below_minus70dbfs_runs_of_0.3s_or_more": runs, "digital_zero_samples_runs_over_0.1s": int(mm._zero_runs(mas))}
    out["clipping"] = {"samples_abs_ge_0.9999": int((np.abs(mas) >= 0.9999).sum()), "peak_dbfs": round(float(DB(np.abs(mas).max())), 2), "true_peak_dbtp": out["loudness"]["master"]["true_peak"]}
    n1 = int(1.0 * SR)
    tails = {}
    for nm_, arr in (("master", mas), ("narration", nar), ("bed", bed)):
        tails[nm_] = {"last_sample_abs": float(np.abs(arr[-1]).max()), "abs_at_minus_1_0s": round(float(np.abs(arr[-n1:-n1 + 480]).max()), 5), "abs_at_minus_0_5s": round(float(np.abs(arr[-n1 // 2:-n1 // 2 + 480]).max()), 5),
                      "peak_in_last_10ms": round(float(np.abs(arr[-480:]).max()), 7)}
    mus = am.load(MU, 2)
    fx = am.load(FX, 2)
    tails["music"] = {"last_sample_abs": float(np.abs(mus[-1]).max())}
    tails["effects"] = {"last_sample_abs": float(np.abs(fx[-1]).max())}
    out["tail"] = {"master_seconds": round(len(mas) / SR, 4), "samples": len(mas), "stems": tails, "last_second_rms_dbfs_per_second_final_10_s": [round(float(10 * np.log10(max(1e-20, np.mean(mono[int(t * SR):int((t + 1) * SR)] ** 2)))), 1) for t in range(int(total_s) - 10, int(total_s))]}
    # loudest bed moments, quietest narration
    out["moments"] = {"three_loudest_music_only_3s_windows": [{"window_end_s": round(t, 1), "lufs": round(s, 2)} for t, s in mm.dedup(sm, lambda p: p[1], 20.0, 3, True)],
                      "quietest_narration_window_end_s": out["narration_short_term"]["quietest_moments"][0]["window_end_s"]}
    # the tide-phrase end: the layer must be there until the cue ends
    ex = rec["stems"]["tide-phrase"]["extension"]
    stage = d / "stems-stage"
    tp = am.load(next(stage.glob("tide-phrase-*.wav")), 1)
    per_s = [round(float(10 * np.log10(max(1e-20, np.mean(tp[int(t * SR):int((t + 1) * SR)] ** 2)))), 1) for t in range(int(len(tp) / SR))]
    fr = mm.frame_db(tp, 4800)
    out["tide_phrase"] = {**ex, "stem_rms_dbfs_per_second_from_20s": per_s[20:], "min_stem_second_after_10s_dbfs": min(per_s[10:]),
                          "frames_100ms_range_across_join_db": round(float(fr[int((ex["leave_body_at_s"] - 1) * 10):int((ex["leave_body_at_s"] + 2.5) * 10)].max() - fr[int((ex["leave_body_at_s"] - 1) * 10):int((ex["leave_body_at_s"] + 2.5) * 10)].min()), 2)}
    # the low end: share of the music's power under 25 Hz, mix 1 against mix 2
    m1 = am.load(d1 / "mix1-music-at-master-level.wav", 1)
    mus_mono = mus.mean(axis=1)
    out["low_end"] = {"music_power_below_25hz_db_re_total_mix1": round(band_fraction_below(m1[:len(mus_mono)], 25), 1), "music_power_below_25hz_db_re_total_mix2": round(band_fraction_below(mus_mono, 25), 1),
                      "music_power_below_30hz_db_re_total_mix1": round(band_fraction_below(m1[:len(mus_mono)], 30), 1), "music_power_below_30hz_db_re_total_mix2": round(band_fraction_below(mus_mono, 30), 1)}
    Path(a.out).write_text(json.dumps(out, indent=1, default=float) + "\n")
    if a.figure:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(1, 2, figsize=(12, 4))
            n = 1 << 18
            f = np.fft.rfftfreq(n, 1 / SR)

            def spec(x):
                starts = np.linspace(0, max(0, len(x) - n), 30).astype(int)
                S = np.zeros(n // 2 + 1)
                for s1 in starts:
                    S += np.abs(np.fft.rfft(x[s1:s1 + n] * np.hanning(n))) ** 2
                return 10 * np.log10(S / len(starts) + 1e-30)
            for name, col in (("warm-drone", "C0"), ("deep-drone", "C1")):
                src = next(Path(a.stems).glob(f"{name}-*.wav")) if a.stems else None
                if src is None:
                    continue
                x0, x1 = am.load(src, 1), am.load(next(stage.glob(f"{name}-*.wav")), 1)
                sel = (f > 70) & (f < 105)
                ax[0].plot(f[sel], spec(x0)[sel], col, lw=0.8, label=f"{name} before")
                ax[0].plot(f[sel], spec(x1)[sel], col + "--", lw=0.8, label=f"{name} after notch")
            ax[0].set_title("86.1 Hz line, 262,144-point spectrum"); ax[0].set_xlabel("Hz"); ax[0].set_ylabel("dB"); ax[0].legend(fontsize=7)
            sel = (f > 8) & (f < 70)
            ax[1].plot(f[sel], spec(m1[:len(mus_mono)])[sel], "C2", lw=0.8, label="mix 1 music")
            ax[1].plot(f[sel], spec(mus_mono)[sel], "C3", lw=0.8, label="mix 2 music (25 Hz high-pass)")
            ax[1].set_title("low end of the music"); ax[1].set_xlabel("Hz"); ax[1].legend(fontsize=7)
            fig.tight_layout(); fig.savefig(a.figure, dpi=110)
        except Exception as e:  # a figure is a convenience
            out["figure_error"] = str(e)
    print(json.dumps({k: out[k] for k in ("loudness", "margin", "gain_steps", "short_gaps", "tail", "low_end")}, indent=1, default=float)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
