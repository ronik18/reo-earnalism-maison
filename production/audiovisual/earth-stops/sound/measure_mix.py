#!/usr/bin/env python3
"""Measure a mix made by arrange_mix.py against what the contract rows R-C2 and R-C3 and the lane's own checks ask, from the three stems at master level.

  nice -n 10 python3 -B -I measure_mix.py --dir DIR --tag mix1- --timing ../timing/timing-v5.json --out measure.json [--sfx DIR --plan ...]

Reads DIR/<tag>master.wav, <tag>narration-at-master-level.wav, <tag>bed-at-master-level.wav (music plus effects, as arrange_mix.py writes it) and writes
<tag>fx-at-master-level.wav (effects only, rebuilt by build_bed and scaled by the run's master gain) and <tag>music-at-master-level.wav (bed minus effects).
Measured here, never assumed: ducking depth and release at every narration entry and exit where the music is playing, music-to-narration margin (the
contract's own 3 s measure and 10 s means), spectral overlap of bed and narration in 2-5 kHz, silent runs, clipping, the tail, the three loudest bed moments
and the quietest narration moment. No threshold in this file is the contract's except those read through `audiocheck.thresholds_from_contract`.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arrange_mix as am  # noqa: E402

SR = am.SR
DB = lambda v: 20 * np.log10(np.maximum(v, 1e-12))  # noqa: E731


def dedup(points, key, sep, n, reverse):
    """Best n (time, value) points at least `sep` seconds apart; key picks the value; reverse True = largest first."""
    out = []
    for t, v in sorted(points, key=lambda p: key(p), reverse=reverse):
        if all(abs(t - u) >= sep for u, _ in out):
            out.append((t, v))
        if len(out) == n:
            break
    return out


def frame_db(x, fl):
    m = len(x) // fl
    return 10 * np.log10(np.maximum((x[:m * fl].astype(np.float64) ** 2).reshape(m, fl).mean(axis=1), 1e-20))


def band_power(x, lo, hi, n=4800):
    """Power in a band per n-sample frame (mono x), by FFT of each frame (rectangular edges are fine for a level comparison)."""
    m = len(x) // n
    F = np.fft.rfft(x[:m * n].reshape(m, n) * np.hanning(n), axis=1)
    f = np.fft.rfftfreq(n, 1 / SR)
    sel = (f >= lo) & (f <= hi)
    return (np.abs(F[:, sel]) ** 2).sum(axis=1) / (n * n / 4)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--timing", required=True)
    ap.add_argument("--stems", required=True)
    ap.add_argument("--sfx", required=True)
    ap.add_argument("--bed-lufs", type=float, required=True)
    ap.add_argument("--fx-db", type=float, default=-14.0)
    ap.add_argument("--contract", required=True)
    ap.add_argument("--record", required=True, help="the record arrange_mix.py wrote (master_gain)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from eav import audiocheck, mix  # noqa: E402
    d = Path(a.dir)
    M, N, B = d / f"{a.tag}master.wav", d / f"{a.tag}narration-at-master-level.wav", d / f"{a.tag}bed-at-master-level.wav"
    rec = json.loads(Path(a.record).read_text())
    G = 10 ** (rec["master_gain"]["linear_gain_db"] / 20)
    plan = json.loads(am.PLAN.read_text())
    R, T = am.retime_rows(a.timing)
    total_s = T.master_s
    # effects only, at master level, then music only
    _music, fx, _info = am.build_bed(R, T, plan, a.stems, a.sfx, total_s, a.bed_lufs, a.fx_db, False, log=lambda *x: None)
    FXp, MUp = d / f"{a.tag}fx-at-master-level.wav", d / f"{a.tag}music-at-master-level.wav"
    fxm = (fx * np.float32(G))
    am.write_f32(FXp, fxm, 2)
    bed = am.load(B, 2)
    n = min(len(bed), len(fxm))
    mus = (bed[:n] - fxm[:n]).astype(np.float32)
    am.write_f32(MUp, mus, 2)
    nar = am.load(N, 2)
    mas16 = am.load(M, 2)
    # the skill's gated master is 16-bit; the film's master is the same sum kept at 24 bit (narration plus bed, both at master level)
    mas = (nar[:len(mas16)].astype(np.float64) + bed[:len(mas16)]).astype(np.float32)
    M24 = d / f"{a.tag}master-24bit.wav"
    from wavio import write_wav24  # noqa: E402
    write_wav24(M24, mas, SR)
    master24_vs_16bit_rms_db = float(DB(np.sqrt(np.mean((mas - mas16) ** 2))))
    M16 = M
    M = M24
    out = {"master_24bit_vs_16bit_difference_rms_dbfs": round(master24_vs_16bit_rms_db, 1), "files": {p.name: {"sha256": am.sha(p), "bytes": p.stat().st_size} for p in (M16, M24, N, B, FXp, MUp)}}
    # loudness of each stem
    out["loudness"] = {k: mix.measure(p) for k, p in (("master", M), ("master_16bit_gated", M16), ("narration", N), ("bed_with_effects", B), ("music_only", MUp), ("effects_only", FXp))}
    # the contract's own series
    th = audiocheck.thresholds_from_contract(a.contract)
    out["contract_thresholds_read"] = th
    sn, sb, sm = audiocheck.short_term_series(N), audiocheck.short_term_series(B), audiocheck.short_term_series(MUp)
    spans = audiocheck.speech_spans(N)
    win = audiocheck.speech_windows(sn, spans, 0.5)
    bmap = {round(t * 10): s for t, s in sb}
    mmap = {round(t * 10): s for t, s in sm}
    marg = [(t, s - bmap[round(t * 10)]) for t, s in win if round(t * 10) in bmap]
    margm = [(t, s - mmap[round(t * 10)]) for t, s in win if round(t * 10) in mmap]
    worst = dedup(marg, lambda p: p[1], 10.0, 10, False)
    out["narration_short_term"] = {"floor": th["min_short_term"], "windows": len(win), "min_lufs": round(min(s for _, s in win), 2),
                                   "quietest_moments": [{"window_end_s": round(t, 1), "lufs": round(s, 2)} for t, s in dedup(win, lambda p: p[1], 10.0, 5, False)]}
    out["margin"] = {"threshold_lu": th["min_margin"], "windows": len(marg), "min_lu": round(min(g for _, g in marg), 2), "windows_below": sum(1 for _, g in marg if g < th["min_margin"]),
                     "worst_10_moments_3s_window_end_s": [{"t_s": round(t, 1), "margin_lu": round(g, 2)} for t, g in worst],
                     "music_only_min_lu": round(min(g for _, g in margm), 2) if margm else None}
    # 10 s means of the margin (energy-free mean of LU differences over windows inside a 10 s span)
    ts = np.array([t for t, _ in marg])
    gv = np.array([g for _, g in marg])
    m10 = []
    for t0 in np.arange(ts.min(), ts.max() - 10, 5.0):
        sel = (ts >= t0) & (ts < t0 + 10)
        if sel.sum() >= 50:
            m10.append((float(t0), float(gv[sel].mean())))
    out["margin"]["worst_10s_windows_mean_lu"] = [{"from_s": round(t, 1), "to_s": round(t + 10, 1), "mean_margin_lu": round(g, 2)} for t, g in dedup(m10, lambda p: p[1], 10.0, 10, False)]
    # ducking: the gain the ducker actually applied = ducked score / bed for the ducker, per 50 ms frame, where the bed is present (above -85 dBFS)
    bd = am.load(d / f"{a.tag}bed-for-ducker.wav", 2).mean(axis=1)
    sd = am.load(d / f"{a.tag}master.score-ducked.wav", 2).mean(axis=1)
    k = min(len(bd), len(sd))
    fl = 2400
    mfr = k // fl
    br = np.sqrt((bd[:mfr * fl].reshape(mfr, fl) ** 2).mean(axis=1))
    sr_ = np.sqrt((sd[:mfr * fl].reshape(mfr, fl) ** 2).mean(axis=1))
    present = br > 10 ** (-85 / 20)
    g = np.where(present, DB(sr_) - DB(br) + 12.0, np.nan)          # + 12: the score's own gain (mix.SCORE_GAIN_DB) is not ducking
    del bd, sd
    ducked = np.where(np.isnan(g), False, g < -10)
    events = []
    w = int(1.5 * SR / fl)
    for i in range(1, mfr):
        if np.isnan(g[i]) or np.isnan(g[i - 1]):
            continue
        lo, hi = max(0, i - w), min(mfr, i + w)
        seg = g[lo:hi]
        if g[i - 1] >= -10 > g[i]:                                  # entry: 10 % to 90 % of the 19 dB
            a_ = np.where(seg <= -1.9)[0]
            b_ = np.where(seg <= -17.1)[0]
            if len(a_) and len(b_):
                events.append(("entry", i * fl / SR, (b_[0] - a_[0]) * fl / SR, float(np.nanmin(g[i:min(mfr, i + 2 * w)]))))
        if g[i - 1] < -10 <= g[i]:                                  # exit: 90 % to 10 %
            a_ = np.where(seg >= -17.1)[0]
            b_ = np.where(seg >= -1.9)[0]
            if len(a_) and len(b_):
                events.append(("exit", i * fl / SR, (b_[0] - a_[0]) * fl / SR, float(np.nanmin(g[max(0, i - 2 * w):i + 1]))))
    ent = [e for e in events if e[0] == "entry"]
    ext = [e for e in events if e[0] == "exit"]

    def st(v):
        v = np.array(v)
        return None if not len(v) else {"n": int(len(v)), "min": round(float(v.min()), 2), "median": round(float(np.median(v)), 2), "max": round(float(v.max()), 2)}
    dpt = g[ducked]
    out["ducking"] = {"method": "ducking gain of mix.duck_and_master = ducked score over the bed given to it, plus 12 dB (its fixed score gain), 50 ms RMS frames, only where the bed is above -85 dBFS; entry = gain falling through -10 dB, exit = rising through -10 dB",
                      "design": "19 dB, 150 ms ramps, 300 ms bridge, 150 ms hold",
                      "frames_with_bed": int(present.sum()), "frames_ducked_over_10db": int(ducked.sum()), "share_of_bed_time_ducked": round(float(ducked.sum() / max(1, present.sum())), 3),
                      "steady_depth_db_median_of_ducked_frames": round(float(np.median(dpt)), 2), "deepest_db": round(float(np.nanmin(g)), 2),
                      "entries": len(ent), "exits": len(ext),
                      "entry_depth_db_deepest_within_3s": st([e[3] for e in ent]), "entry_ramp_s_10_to_90_percent": st([e[2] for e in ent]),
                      "exit_depth_db_before": st([e[3] for e in ext]), "exit_ramp_s_90_to_10_percent": st([e[2] for e in ext]),
                      "shallowest_entries": [{"t_s": round(e[1], 2), "depth_db": round(e[3], 1)} for e in sorted(ent, key=lambda e: -e[3])[:5]],
                      "slowest_exit_ramps": [{"t_s": round(e[1], 2), "ramp_s": round(e[2], 2)} for e in sorted(ext, key=lambda e: -e[2])[:5]],
                      "narration_speech_spans_by_audiocheck": len(spans)}
    mm = None
    # masking in 2-5 kHz while narration is active (100 ms frames)
    nm, bm_ = nar.mean(axis=1), bed.mean(axis=1)
    nb, bb = band_power(nm, 2000, 5000), band_power(bm_, 2000, 5000)
    ndb = 10 * np.log10(np.maximum(nb, 1e-20))
    bdb = 10 * np.log10(np.maximum(bb, 1e-20))
    act = ndb > (np.percentile(ndb, 95) - 30)                 # narration frames with real 2-5 kHz content (within 30 dB of the 95th percentile)
    tt = (np.arange(len(ndb)) + 0.5) * 4800 / SR
    # 0.5 s smoothing by power mean over five frames
    k5 = np.ones(5) / 5
    ns, bs = np.convolve(nb, k5, "same"), np.convolve(bb, k5, "same")
    diff = 10 * np.log10(np.maximum(bs, 1e-20)) - 10 * np.log10(np.maximum(ns, 1e-20))
    cand = [(float(tt[i]), float(diff[i])) for i in range(len(diff)) if act[i] and ndb[i] > -85]
    wm = dedup(cand, lambda p: p[1], 5.0, 10, True)
    out["masking_2_5khz"] = {"method": "0.5 s power mean of 2-5 kHz band power, bed (music and effects) minus narration, both at master level, frames where the narration band is within 30 dB of its 95th percentile",
                             "frames_considered": int(sum(1 for _ in cand)), "median_bed_minus_narration_db": round(float(np.median([v for _, v in cand])), 1),
                             "worst_10_moments": [{"t_s": round(t, 1), "bed_minus_narration_db": round(v, 1),
                                                   "narration_band_dbfs": round(float(10 * np.log10(max(1e-20, ns[int(t * SR / 4800)]))), 1),
                                                   "bed_band_dbfs": round(float(10 * np.log10(max(1e-20, bs[int(t * SR / 4800)]))), 1)} for t, v in wm],
                             "reading": "no contract threshold; a bed within about 12 dB of the narration in this band at a moment is where consonants may be masked: NEEDS A LISTENER"}
    # silence, clipping, tail
    mono = mas.mean(axis=1)
    fdb = frame_db(mono, 4800)
    low = fdb < -70
    runs, st = [], None
    for i, v in enumerate(list(low) + [False]):
        if v and st is None:
            st = i
        elif not v and st is not None:
            if (i - st) * 0.1 >= 0.3:
                runs.append({"from_s": round(st * 0.1, 2), "to_s": round(i * 0.1, 2), "length_s": round((i - st) * 0.1, 2), "min_frame_dbfs": round(float(fdb[st:i].min()), 1)})
            st = None
    out["silence"] = {"frames_100ms_below_minus70dbfs_runs_of_0.3s_or_more": runs, "digital_zero_samples_runs_over_0.1s": int(_zero_runs(mas))}
    out["clipping"] = {"samples_abs_ge_0.9999": int((np.abs(mas) >= 0.9999).sum()), "peak_dbfs": round(float(DB(np.abs(mas).max())), 2), "true_peak_dbtp": out["loudness"]["master"]["true_peak"]}
    last = np.where(np.abs(mas).max(axis=1) > 10 ** (-70 / 20))[0]
    tail_rms = [round(float(10 * np.log10(max(1e-20, np.mean(mono[int(t * SR):int((t + 1) * SR)] ** 2)))), 1) for t in range(int(total_s) - 10, int(total_s))]
    nlast = np.where(np.abs(nar).max(axis=1) > 10 ** (-60 / 20))[0]
    mlast = np.where(np.abs(mus).max(axis=1) > 10 ** (-70 / 20))[0]
    out["tail"] = {"master_seconds": round(len(mas) / SR, 4), "last_sample_above_minus70dbfs_s": round(float(last[-1] / SR), 3), "last_narration_sample_above_minus60dbfs_s": round(float(nlast[-1] / SR), 3),
                   "last_music_sample_above_minus70dbfs_s": round(float(mlast[-1] / SR), 3), "last_second_rms_dbfs_per_second_final_10_s": tail_rms,
                   "last_sample_abs": float(np.abs(mas[-1]).max()), "first_sample_abs": float(np.abs(mas[0]).max())}
    # loudest bed moments and quietest narration moment
    loud = dedup([(t, s) for t, s in sm], lambda p: p[1], 20.0, 3, True)
    out["moments"] = {"three_loudest_music_only_3s_windows": [{"window_end_s": round(t, 1), "lufs": round(s, 2)} for t, s in loud],
                      "quietest_narration_window_end_s": out["narration_short_term"]["quietest_moments"][0]["window_end_s"]}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("loudness", "narration_short_term", "margin", "clipping", "tail", "moments")}, indent=1)[:4000])
    return 0


def _zero_runs(x):
    z = (np.abs(x).max(axis=1) == 0)
    if not z.any():
        return 0
    dd = np.diff(np.r_[0, z.astype(np.int8), 0])
    s, e = np.where(dd == 1)[0], np.where(dd == -1)[0]
    return int(((e - s) > 4800).sum())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
