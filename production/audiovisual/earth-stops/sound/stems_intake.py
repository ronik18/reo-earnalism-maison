#!/usr/bin/env python3
"""Measure the generated stems (21 files) before they are mixed. No ears: every judgement that needs a listener is marked as such.

  nice -n 10 python3 -B -I stems_intake.py --stems DIR --out stems-intake-v1.json

numpy only. Per stem: sha256 against DIR/.media.json, duration against music-spec-v1.json, sample rate, channels, peak, true peak, integrated loudness, DC
offset, leading and trailing silence, clipped samples, longest digital silence inside, a speech-likeness measure (band 300-3400 Hz energy envelope
modulated at 2-8 Hz, with the narration master as the positive control), hard clicks, mains hum lines, the noise floor, the tonal centre, and pulse.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "skills/earnalism-audiovisual/software"))
SR = 48000
DB = lambda x: 20 * np.log10(np.maximum(x, 1e-12))  # noqa: E731


def load(path, ch=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, "<f4").astype(np.float64)
    return x.reshape(-1, ch) if ch > 1 else x


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def stft_power(x, n=2048, hop=512):
    w = np.hanning(n)
    m = 1 + (len(x) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(m)[:, None]
    return np.abs(np.fft.rfft(x[idx] * w, axis=1)) ** 2, hop


def speech_modulation(x):
    """Share of the 300-3400 Hz band-energy envelope's variance that lies at 2-8 Hz (syllable rate), plus the band's share of all energy.
    Returned as (mod_share, depth) where depth = envelope standard deviation / mean (in power, 25 ms frames): speech is deep and syllabic."""
    P, hop = stft_power(x, 1200, 600)                       # 25 ms frames at 12.5 ms hop (80 frames/s)
    f = np.fft.rfftfreq(1200, 1 / SR)
    band = P[:, (f >= 300) & (f <= 3400)].sum(axis=1)
    e = np.sqrt(band + 1e-18)
    fs = SR / hop
    e = e - e.mean()
    spec = np.abs(np.fft.rfft(e * np.hanning(len(e)))) ** 2
    fr = np.fft.rfftfreq(len(e), 1 / fs)
    tot = spec[(fr >= 1) & (fr <= 20)].sum() + 1e-30
    share = spec[(fr >= 2.5) & (fr <= 8)].sum() / tot
    depth = float(np.std(np.sqrt(band + 1e-18)) / (np.mean(np.sqrt(band + 1e-18)) + 1e-18))
    bshare = float(band.sum() / (P.sum() + 1e-30))
    return float(share), depth, bshare


def speech_score_windows(x, win_s=10.0):
    """Speech-likeness per 10 s window: syllable-rate share and envelope depth; returns the max over windows."""
    n = int(win_s * SR)
    out = []
    for a in range(0, max(1, len(x) - n + 1), n // 2):
        seg = x[a:a + n]
        if len(seg) < n // 2 or np.sqrt(np.mean(seg ** 2)) < 1e-4:
            continue
        out.append((a / SR,) + speech_modulation(seg))
    return out


def hard_clicks(x):
    """Isolated broadband spikes: a second difference above 0.02 and above 12 times the 99th percentile of its own 100 ms block and the two blocks
    beside it (a click is one or two samples wide; a note onset or a plucked sound is not). Returns (first hits, count)."""
    d2 = np.abs(np.diff(x, 2))
    k = 4800
    m = len(d2) // k
    blk = d2[:m * k].reshape(m, k)
    p99 = np.percentile(blk, 99, axis=1)
    ref = np.maximum.reduce([p99, np.r_[p99[1:], p99[-1]], np.r_[p99[0], p99[:-1]]]) + 1e-6
    hits = []
    for bi in np.where(blk.max(axis=1) > np.maximum(0.02, 12 * ref))[0]:
        j = int(np.argmax(blk[bi]))
        hits.append((bi * k + j, float(blk[bi, j] / ref[bi]), float(blk[bi, j])))
    return [{"t_s": round(h[0] / SR, 3), "ratio": round(h[1], 1), "d2": round(h[2], 4)} for h in hits[:20]], len(hits)


def hum(x):
    """Peak-to-neighbour ratio (dB) of narrow lines at 50/60 Hz and harmonics up to 600 Hz, from a 1 Hz Welch average."""
    n = SR
    seg = x[: len(x) // n * n].reshape(-1, n) * np.hanning(n)
    P = (np.abs(np.fft.rfft(seg, axis=1)) ** 2).mean(axis=0)
    res = {}
    for base in (50, 60):
        r = []
        for h in range(1, 13):
            f = base * h
            if f > 600:
                break
            c = P[f - 1:f + 2].max()
            nb = np.r_[P[f - 8:f - 3], P[f + 4:f + 9]]
            r.append(round(float(10 * np.log10(c / (np.median(nb) + 1e-30))), 1))
        res[str(base)] = r
    f43 = 44100 / 1024                                      # 43.07 Hz: a vocoder frame-rate line of a 44.1 kHz model, seen in several stems
    k = int(round(f43))
    nb = np.r_[P[k - 9:k - 3], P[k + 4:k + 10]]
    res["line_43_07hz_peak_to_neighbour_db"] = round(float(10 * np.log10(P[k - 1:k + 2].max() / (np.median(nb) + 1e-30))), 1)
    res["line_43_07hz_level_below_total_db"] = round(float(10 * np.log10(P[k - 1:k + 2].sum() / (P.sum() + 1e-30))), 1)
    res["harmonics_over_10db_of_first_8_at_50"] = sum(1 for v in res["50"][:8] if v >= 10)
    res["harmonics_over_10db_of_first_8_at_60"] = sum(1 for v in res["60"][:8] if v >= 10)
    return res


def tonal(x):
    """Pitch-class profile from spectral peaks (40 Hz-4 kHz, 0.73 Hz bins, parabolic interpolation) of a long average; tuning offset against A440;
    strongest class and its share; share of D; the strongest peak below 200 Hz and its pitch class; Krumhansl-Schmuckler best key."""
    n = 65536
    m = (len(x) - n) // (n // 2) + 1
    if m < 1:
        x = np.r_[x, np.zeros(n - len(x))]
        m = 1
    P = np.zeros(n // 2 + 1)
    for i in range(m):
        seg = x[i * (n // 2): i * (n // 2) + n]
        P += np.abs(np.fft.rfft(seg * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1 / SR)
    sel = (f >= 40) & (f <= 4000)
    med = np.median(P[sel])
    pk = np.where(sel & (P > np.r_[0, P[:-1]]) & (P >= np.r_[P[1:], 0]) & (P > med * 30))[0]
    if not len(pk):
        return None
    lp = np.log(P[pk - 1] + 1e-30), np.log(P[pk] + 1e-30), np.log(P[pk + 1] + 1e-30)
    delta = 0.5 * (lp[0] - lp[2]) / (lp[0] - 2 * lp[1] + lp[2] - 1e-30)
    fk = (pk + np.clip(delta, -1, 1)) * (SR / n)
    w = P[pk] ** 0.5
    midi = 69 + 12 * np.log2(fk / 440.0)
    dev = midi - np.round(midi)
    tune = float(np.angle(np.sum(w * np.exp(2j * np.pi * dev))) / (2 * np.pi) * 100)    # cents
    pc = (np.round(midi - tune / 100).astype(int)) % 12
    chroma = np.zeros(12)
    for p_, wi in zip(pc, w):
        chroma[p_] += wi
    chroma /= chroma.sum() + 1e-30
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    order = np.argsort(chroma)[::-1]
    low = np.where(fk < 200)[0]
    lowpeak = None
    if len(low):
        j = low[np.argmax(P[pk][low])]
        mj = float(midi[j])
        lowpeak = {"hz": round(float(fk[j]), 2), "pitch_class": names[int(round(mj - tune / 100)) % 12], "cents_off_12tet": round(float((mj - np.round(mj)) * 100), 0)}
    maj = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    mnr = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    best = max(((np.corrcoef(np.roll(pr, k), chroma)[0, 1], names[k] + (" major" if pr is maj else " minor")) for pr in (maj, mnr) for k in range(12)))
    rank_D = int(list(order).index(2)) + 1
    st = min((order[0] - 2) % 12, (2 - order[0]) % 12)
    return {"tuning_cents_vs_A440": round(tune, 1), "strongest_class": names[order[0]], "second_class": names[order[1]], "share_strongest": round(float(chroma[order[0]]), 3),
            "share_D": round(float(chroma[2]), 3), "rank_of_D": rank_D, "semitones_strongest_from_D": int(st),
            "chroma": {names[i]: round(float(chroma[i]), 3) for i in range(12)}, "ks_best": best[1], "ks_r": round(float(best[0]), 3), "lowest_strong_peak": lowpeak}


def pulse(x):
    """Onset-flux autocorrelation (50 frames/s) after removing the 1 s moving mean, lags 0.3-1.5 s (40-200 BPM): height of the highest local maximum
    (0 to 1; white noise is about 0.1, a metronome about 0.8 and over) and its tempo."""
    x = x[SR:-SR] if len(x) > 4 * SR else x
    P, hop = stft_power(x, 1920, 960)
    f = np.fft.rfftfreq(1920, 1 / SR)
    L = np.log1p(1000 * P[:, (f >= 40) & (f <= 8000)])
    flux = np.maximum(0, np.diff(L, axis=0)).sum(axis=1)
    flux = flux - np.convolve(flux, np.ones(50) / 50, mode="same")
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    ac = ac / (ac[0] + 1e-30)
    a, b = int(0.3 * 50), int(1.5 * 50)
    seg = ac[a - 1:b + 1]
    loc = np.where((seg[1:-1] > seg[:-2]) & (seg[1:-1] >= seg[2:]))[0] + a
    if not len(loc):
        return {"peak": 0.0, "bpm": None}
    k = int(loc[np.argmax(ac[loc])])
    return {"peak": round(float(ac[k]), 3), "bpm": round(60 * 50 / k, 1)}


def lufs_tp(path):
    from eav import mix
    return mix.measure(path)


def run_lengths(mask):
    if not mask.any():
        return 0
    d = np.diff(np.r_[0, mask.astype(np.int8), 0])
    s, e = np.where(d == 1)[0], np.where(d == -1)[0]
    return int((e - s).max())


def intake_one(path, spec_item, media):
    x = load(path, 2)
    n = len(x)
    mono = x.mean(axis=1)
    ab = np.abs(x).max(axis=1)
    thr = 10 ** (-60 / 20)
    nz = np.where(ab > thr)[0]
    lead = float(nz[0] / SR) if len(nz) else n / SR
    trail = float((n - 1 - nz[-1]) / SR) if len(nz) else n / SR
    inner = ab[nz[0]:nz[-1] + 1] if len(nz) else ab
    exact0 = run_lengths(inner == 0)
    below90 = run_lengths(inner < 10 ** (-90 / 20))
    m = lufs_tp(path)
    body = mono[int(lead * SR): n - int(trail * SR)] if trail > 1.5 else mono         # the speech measure reads the music only, never a silent tail
    ms = speech_score_windows(body)
    mod = max(ms, key=lambda r: r[1]) if ms else None
    ck, nck = hard_clicks(mono)
    fr = 4800
    nfr = len(mono) // fr
    rms_fr = np.sqrt((mono[:nfr * fr].reshape(nfr, fr) ** 2).mean(axis=1))
    quiet = np.argsort(rms_fr)[:max(1, nfr // 10)]
    Pn = stft_power(mono, 2048, 2048)[0]
    f = np.fft.rfftfreq(2048, 1 / SR)
    hf = float(DB(np.sqrt(Pn[:, f >= 16000].mean() / 2048 ** 2 * 2)))
    L, R = x[:, 0], x[:, 1]
    corr = float(np.corrcoef(L, R)[0, 1]) if L.std() > 0 and R.std() > 0 else 1.0
    sideE = float(np.mean((L - R) ** 2) / (np.mean((L + R) ** 2) + 1e-30))
    t = tonal(mono)
    pl = pulse(mono)
    ok_sha = media["sha256"] == sha(path)
    return {"file": path.name, "sha256": sha(path), "sha256_equals_media_json": ok_sha, "bytes": path.stat().st_size,
            "role": spec_item["role"], "seed": spec_item["seed"], "samples": n, "seconds": round(n / SR, 3), "spec_seconds": spec_item["duration_s"],
            "seconds_short_of_spec": round(spec_item["duration_s"] - n / SR, 3), "channels": 2, "sample_rate": SR,
            "peak_dbfs": round(float(DB(np.abs(x).max())), 2), "true_peak_dbtp": m["true_peak"], "integrated_lufs": m["lufs"], "lra": m["lra"],
            "rms_dbfs": round(float(DB(np.sqrt(np.mean(mono ** 2)))), 2),
            "dc_offset": [round(float(L.mean()), 7), round(float(R.mean()), 7)],
            "leading_silence_s_below_m60dbfs": round(lead, 3), "trailing_silence_s_below_m60dbfs": round(trail, 3),
            "clipped_samples_ge_0.999": int((np.abs(x) >= 0.999).sum()),
            "longest_exact_zero_run_inside_s": round(exact0 / SR, 4), "longest_below_m90dbfs_inside_s": round(below90 / SR, 4),
            "speech_likeness": {"worst_window_start_s": None if mod is None else round(mod[0], 1), "syllable_rate_share_2_8hz": None if mod is None else round(mod[1], 3),
                                "envelope_depth": None if mod is None else round(mod[2], 3), "band_300_3400_energy_share": None if mod is None else round(mod[3], 3)},
            "hard_clicks": {"count": nck, "first": ck[:5]}, "hum_peak_to_neighbour_db": hum(mono),
            "noise": {"quietest_10pct_frames_rms_dbfs": round(float(DB(np.sqrt(np.mean(rms_fr[quiet] ** 2)))), 1), "level_above_16khz_dbfs": round(hf, 1)},
            "stereo": {"lr_correlation": round(corr, 3), "side_to_mid_energy": round(sideE, 4)},
            "tonal": t, "pulse": pl}


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--stems", required=True)
    ap.add_argument("--spec", default=str(HERE / "music-spec-v1.json"))
    ap.add_argument("--narration", default=None, help="narration master: positive control for the speech measure")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    d = Path(a.stems)
    media = json.loads((d / ".media.json").read_text())["files"]
    spec = {}
    for it in json.loads(Path(a.spec).read_text())["items"]:
        mood, role, seed = it["key"].rsplit("-", 2)
        spec[(mood, role)] = it
    rows = {}
    for p in sorted(d.glob("*.wav")):
        mood, role, seed = re.match(r"(.+)-(drone|solo|phrase)-(\d+)\.wav$", p.name).groups()
        it = dict(spec[(mood, role)])
        it["seed"] = int(seed)
        rows[f"{mood}-{role}"] = {"mood": mood, **intake_one(p, it, media[p.name])}
        print(p.name, "done", flush=True)
    ctl = None
    if a.narration:
        nar = load(a.narration, 1)
        w = speech_score_windows(nar[: 60 * SR])
        sel = [r for r in w if r[1] > 0]
        ctl = {"window_s": 10, "median_syllable_share": round(float(np.median([r[1] for r in sel])), 3), "median_depth": round(float(np.median([r[2] for r in sel])), 3),
               "min_syllable_share": round(float(min(r[1] for r in sel)), 3), "min_depth": round(float(min(r[2] for r in sel)), 3)}
    Path(a.out).write_text(json.dumps({"schema": "earth-stops.stems-intake/1", "stems": rows, "narration_control_first_60s": ctl}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
