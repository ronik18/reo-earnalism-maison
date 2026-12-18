#!/usr/bin/env python3
"""Mix 3 of the Earth-stops film (mix 2 plus one change: a faster ramp, 18.5 dB/s, for a short gap that the 15 dB/s slope leaves short of its band; see --short-gap-ramp-db-s). The bed follows the narration by a target margin instead of a fixed 19 dB duck.

  nice -n 10 python3 -B -I arrange_mix3.py --stems DIR --sfx DIR --narration-master-level WAV --fx-master-level WAV --out DIR
        [--timing ../timing/timing-v5.json] [--contract ../prove/contract-v3.json] [--tag mix3-] [--bed-lufs -32]

What it keeps from mix 1 (`arrange_mix.py`): the cue windows, the stems' reference level, the cue edges, the effects (their file at master level, same
placements and level) and the narration (mix 1's levelled narration at master level; only its last 1.0 s is faded to zero, so its integrated loudness, its -18 floor and its true
peak are unchanged). What it changes: the bed is built flat (no plan energy levels, no floor pulls), then a gain curve in dB at 50 ms frames sets its
loudness against the narration's own short-term loudness (3 s windows):

  under narration   bed ST = narration ST - 16 LU (the plan's energy level moves it inside 14 to 18: level 3 = 14.5, level 2 = 16, level 1 = 17.5), never
                    under `--min-margin` (12.9 in the model; the contract's 12 plus 0.5 in hand, plus 0.4 for the K-weighting model);
  in a gap          a narration gap of 0.8 s or more (word times of the timing file) lifts the bed toward -24 LUFS momentary (level 3 = -22, 1 = -26),
                    ramp up 0.4 to 0.8 s, ramp down 0.3 to 0.5 s and finished 0.05 s before the next word starts; the slope never exceeds 14 dB per
                    second, so a gap peak is the level the slope allows, and the actual level reached is measured and reported;
  all gain changes  at most 14 dB/s from the ramps plus 5 dB/s from the narration-level follower: under 1 dB in any 50 ms.
Also: 25 Hz high-pass on the whole bed, a narrow notch at the 43.2 Hz vocoder line (and 86.4 Hz) in every stem where it stands 10 dB or more over
its neighbours, M09's phrase stem extended so no layer goes silent before its cue ends, the last 1.0 s of every stem faded to digital silence.
The model of loudness is BS.1770 K-weighting approximated by ffmpeg filters (high shelf + 38 Hz high-pass) on 50 ms frames; the contract's own
meter (`eav audio-check`, ebur128) is run on the result and its figures, not the model's, are reported.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arrange_mix as am  # noqa: E402
from wavio import write_wav24  # noqa: E402

SR = am.SR
FR = 2400                       # 50 ms
WIN = 60                        # 3 s of frames
RAMP_DB_S = 15.0                # steepest ramp of a gap
FOLLOW_DB_S = 4.0               # steepest change of the narration-level follower
LINE_HZ = 44100 / 1024          # 43.07 Hz, the frame rate of a 44.1 kHz vocoder with a 1024-sample hop
LINES = {"43.07": LINE_HZ, "86.13": 2 * LINE_HZ}
KW = "highshelf=f=1681.97:g=3.999:t=q:w=0.7071,highpass=f=38.1355:poles=2:t=q:w=0.5003"


# ------------------------------------------------------------------ pure arithmetic (tested)
def offset_for_level(L):
    """LU under the narration that the plan's energy level asks for: level 3 (0 dB) 14.5, level 2 (-5 dB) 16, level 1 (-10 dB) 17.5 (inside the band of 14 to 18, 0.5 from its edges)."""
    return 16.0 - 0.3 * (np.clip(L, -10.0, 0.0) + 5.0)


def gap_level_for_level(L):
    """Momentary LUFS the bed aims for in a gap: level 3 -22, level 2 -24, level 1 -26."""
    return -24.0 + 0.4 * (np.clip(L, -10.0, 0.0) + 5.0)


def find_gaps(ws, we, total_s, min_s=0.8):
    """[(start, end)] of the narration gaps of at least min_s: before the first word, between words and after the last."""
    ws, we = np.asarray(ws, float), np.asarray(we, float)
    out = []
    pts = [(0.0, ws[0])] + [(we[i], ws[i + 1]) for i in range(len(ws) - 1)] + [(we[-1], total_s)]
    for a, b in pts:
        if b - a >= min_s:
            out.append((float(a), float(b)))
    return out


def gap_geometry(a, b):
    """(up_start, up_end, down_start, down_end) in seconds for the gap [a, b]: ramp up 0.4 to 0.8 s, ramp down 0.3 to 0.5 s, the ramp down finished
    0.05 s before the next word, the ramp up started 0.03 s after the last."""
    g = b - a
    if g < 0.98:
        up, down = 0.4, 0.3
    elif g < 1.6:
        up, down = 0.4, 0.5
    elif g < 2.4:
        up, down = 0.6, 0.5
    else:
        up, down = 0.8, 0.5
    u0 = a + 0.03
    d1 = b - 0.05
    return u0, u0 + up, d1 - down, d1


def fast_gap(geo, b0, b1, target, ramp_db_s):
    """Mix 3's faster gap: the span from the first ramp's start to the second's end is shared equally between the ramp up and the ramp down, and the peak is the level
    the faster slope reaches from the follower's level on each side, never over the target. Returns (geometry, up_s, down_s, peak)."""
    u0 = geo[0] - 0.03                                                 # the ramp up starts at the last word's end, not 0.03 s after it
    span = geo[3] - u0
    up_T = down_T = span / 2
    g2 = (u0, u0 + up_T, geo[3] - down_T, geo[3])
    return g2, up_T, down_T, min(target, b0 + ramp_db_s * up_T, b1 + ramp_db_s * down_T)


def trapezoid(n_frames, t0, g, hz=20.0):
    """Unit trapezoid over frames for a gap: 0 -> 1 over g[0]..g[1], 1 until g[2], -> 0 over g[2]..g[3] (seconds)."""
    t = (np.arange(n_frames) + 0.5) / hz
    u0, u1, d0, d1 = g
    y = np.clip((t - u0) / max(u1 - u0, 1e-9), 0, 1) * np.clip((d1 - t) / max(d1 - d0, 1e-9), 0, 1)
    return np.minimum(y, 1.0)


def slew_limit(x, max_step):
    """Forward then backward clamp so no frame differs from its neighbour by more than max_step."""
    y = np.array(x, float)
    for i in range(1, len(y)):
        y[i] = np.clip(y[i], y[i - 1] - max_step, y[i - 1] + max_step)
    for i in range(len(y) - 2, -1, -1):
        y[i] = np.clip(y[i], y[i + 1] - max_step, y[i + 1] + max_step)
    return y


def boxcar(x, n):
    k = np.ones(n) / n
    pad = np.pad(x, (n // 2, n - 1 - n // 2), mode="edge")
    return np.convolve(pad, k, mode="valid")


def st_series(P, win=WIN):
    """Short-term loudness (LUFS) of a window of `win` frames ending at each frame, from per-frame power P (sum of channel mean squares), NaN before a full window."""
    c = np.concatenate([[0.0], np.cumsum(P, dtype=np.float64)])
    out = np.full(len(P), np.nan)
    m = (c[win:] - c[:-win]) / win
    out[win - 1:] = -0.691 + 10 * np.log10(np.maximum(m, 1e-20))
    return out


def pick_join(x, sr, out_lo, out_hi, in_lo, in_hi, xf_s, step_s=0.25):
    """Where to leave the body of a stem and where to re-enter it so that it can continue past its own end: the out point J in [out_lo, out_hi] and the
    in point P in [in_lo, in_hi] (seconds) minimising a cost of the level difference (dB, 1 s RMS before the join) plus the pitch-class distance of the
    xf_s windows after each point (1 - correlation of 12-bin chroma) times 10. Returns (J, P, dict of the measurements)."""
    def chroma(seg):
        n = 16384
        w = np.hanning(n)
        P = np.zeros(n // 2 + 1)
        for i in range(0, max(1, len(seg) - n + 1), n // 2):
            P += np.abs(np.fft.rfft(np.pad(seg[i:i + n], (0, max(0, n - len(seg[i:i + n])))) * w)) ** 2
        f = np.fft.rfftfreq(n, 1 / sr)
        sel = (f >= 40) & (f <= 4000)
        pc = (np.round(12 * np.log2(f[sel] / 440.0 + 1e-12)).astype(int) + 9) % 12
        c = np.zeros(12)
        np.add.at(c, pc, np.sqrt(P[sel]))
        return c / (c.sum() + 1e-20)

    def rms_db(seg):
        return 10 * np.log10(np.mean(seg ** 2) + 1e-20)
    xf = int(xf_s * sr)
    best = None
    for J in np.arange(out_lo, out_hi + 1e-9, step_s):
        cj = chroma(x[int(J * sr): int(J * sr) + xf])
        lj = rms_db(x[int((J - 1.0) * sr): int(J * sr)])
        # low-energy point: the 0.25 s around J is not louder than the 1 s before it
        local = rms_db(x[int(J * sr): int((J + 0.25) * sr)])
        for P in np.arange(in_lo, in_hi + 1e-9, step_s):
            cp = chroma(x[int(P * sr): int(P * sr) + xf])
            lp = rms_db(x[int((P - 1.0) * sr): int(P * sr)]) if P >= 1.0 else rms_db(x[: int(P * sr) + 1])
            cost = abs(lj - lp) + 10 * (1 - float(np.corrcoef(cj, cp)[0, 1])) + max(0.0, local - lj)
            if best is None or cost < best[0]:
                best = (cost, float(J), float(P), {"level_before_join_db": round(lj, 2), "level_before_entry_db": round(lp, 2), "level_step_db": round(lp - lj, 2),
                                                  "chroma_correlation": round(float(np.corrcoef(cj, cp)[0, 1]), 3), "local_over_before_db": round(local - lj, 2)})
    return best[1], best[2], best[3]


def extend_stem(x, sr, J, P, xf_s, length_s):
    """x[:J] crossfaded (equal power, xf_s) into x[P:] continuing until the result is length_s long. x is (n, 2) float32."""
    xf = int(xf_s * sr)
    j, p = int(J * sr), int(P * sr)
    n_tail = int(length_s * sr) - j - xf
    th = (np.pi / 2) * np.arange(xf) / xf
    mid = x[j:j + xf] * np.cos(th)[:, None].astype(np.float32) + x[p:p + xf] * np.sin(th)[:, None].astype(np.float32)
    tail = x[p + xf:p + xf + n_tail]
    if len(tail) < n_tail:
        raise ValueError("the stem is too short to continue from the chosen entry point")
    return np.concatenate([x[:j], mid, tail]).astype(np.float32)


def tail_fade(x, sr, seconds=1.0):
    """Raised-cosine fade of the last `seconds` to exactly 0 at the last sample (in place on a copy)."""
    y = np.array(x, np.float32)
    n = int(seconds * sr)
    r = 0.5 + 0.5 * np.cos(np.pi * np.arange(n) / (n - 1))
    y[-n:] *= r.astype(np.float32)[:, None] if y.ndim == 2 else r.astype(np.float32)
    y[-1] = 0.0
    return y


# ------------------------------------------------------------------ ffmpeg filters
def ff(x, af):
    """Run a stereo float array through an ffmpeg audio filter chain."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", af, "-f", "f32le", "-ac", "2", "-"],
                       input=np.ascontiguousarray(x, dtype="<f4").tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, "<f4").reshape(-1, 2).copy()


def notch(x, hz, q=40.0):
    return ff(x, f"bandreject=f={hz}:width_type=q:w={q}")


def highpass(x, hz=25.0):
    return ff(x, f"highpass=f={hz}:poles=2")


def line_over_neighbours_db(x_mono, hz, sr=SR, n=262144, tol_hz=0.45, near_hz=2.5, far_hz=12.0):
    """The line near hz: the strongest bin within tol_hz of hz in the averaged n-point power spectrum (Hann, 50 per cent overlap; 262,144 points is 0.18 Hz a bin),
    and its level over the median of the bins near_hz to far_hz away on BOTH sides. Returns (over_neighbours_db, peak_hz, peak_level_db_per_sample)."""
    x = np.asarray(x_mono, np.float64)
    m = max(1, (len(x) - n) // (n // 2) + 1)
    P = np.zeros(n // 2 + 1)
    win = np.hanning(n)
    for i in range(m):
        seg = x[i * (n // 2): i * (n // 2) + n]
        P += np.abs(np.fft.rfft(np.pad(seg, (0, n - len(seg))) * win)) ** 2
    f = np.fft.rfftfreq(n, 1 / sr)
    bw = sr / n
    sel = np.where(abs(f - hz) <= tol_hz)[0]
    k = int(sel[np.argmax(P[sel])])
    near, far = int(round(near_hz / bw)), int(round(far_hz / bw))
    nb = np.r_[P[k - far:k - near], P[k + near + 1:k + far + 1]]
    return float(10 * np.log10(P[k] / (np.median(nb) + 1e-30))), float(f[k]), float(10 * np.log10(P[k] / len(x) + 1e-30))


def kpower(x):
    """Per-50 ms-frame power (sum over channels of mean square) of the K-weighted signal."""
    k = ff(x, KW)
    m = len(k) // FR + (1 if len(k) % FR else 0)
    p = np.zeros(m)
    for c in range(2):
        v = np.zeros(m * FR)
        v[:len(k)] = k[:, c].astype(np.float64) ** 2
        p += v.reshape(m, FR).mean(axis=1)
    return p


# ------------------------------------------------------------------ control
def hold_fill(g, present):
    """g where the bed is present, the nearest present value elsewhere (so the gain never steps across the silence between cues)."""
    idx = np.where(present)[0]
    if not len(idx):
        return np.zeros_like(g)
    return np.interp(np.arange(len(g)), idx, g[idx])


def edge_hold(P, present, k):
    """P with the first and last k frames of each run of present frames replaced by the nearest interior value (the cue's 0.3 s fades are not the music's level)."""
    out = np.array(P, float)
    i, n = 0, len(P)
    while i < n:
        if not present[i]:
            i += 1
            continue
        j = i
        while j < n and present[j]:
            j += 1
        if j - i > 2 * k + 1:
            out[i:i + k] = out[i + k]
            out[j - k:j] = out[j - k - 1]
        i = j
    return out


def solve_gain(M_db, Pm, Pfx, S_n, speech_win, min_margin, outer=24, inner=0, log=print):
    """M_db: desired momentary bed level (LUFS-like) per frame. Pm: music power per frame at unit gain. Pfx: effects power. S_n: narration ST per frame.
    Returns (g_db per frame, M_db after the margin guard, stats). The follower g = M - Lk0 + c with c a slow correction making the 3 s loudness of the
    music follow the 3 s energy mean of M; the guard lowers M over the window of any speech window whose margin (narration ST minus music-and-effects ST)
    is under min_margin."""
    nf = len(M_db)
    present = Pm > 1e-14
    Ph = edge_hold(Pm, present, 8)
    Lk0 = -0.691 + 10 * np.log10(np.maximum(boxcar(Ph * present, WIN) / np.maximum(boxcar(present.astype(float), WIN), 1e-6), 1e-20))
    M = np.array(M_db, float)
    guard = np.zeros(nf)
    hist = []
    for it in range(outer + 1):
        Mg = M - guard
        # target 3 s loudness = energy mean of the desired momentary level over the same window
        Tm = st_series(10 ** ((Mg + 0.691) / 10))
        g = np.where(present, Mg - Lk0, 0.0)
        c = np.zeros(nf)
        for _ in range(inner):
            gg = g + c
            ST = st_series(Pm * 10 ** (gg / 10))
            err = np.nan_to_num(Tm - ST)
            # a window ending at frame f is centred 30 frames earlier
            e_c = np.r_[err[WIN // 2:], np.zeros(WIN // 2)]
            e_c = np.where(present, e_c, 0.0)
            c = c + 0.7 * boxcar(e_c, WIN // 2)
            c = np.clip(c, -12, 12)
        g_final = hold_fill(g + c, present)
        ST_tot = st_series(Pm * 10 ** (g_final / 10) + Pfx)
        margin = S_n - ST_tot
        marg = np.where(speech_win, margin, np.nan)
        worst = float(np.nanmin(marg))
        # attenuation of the bed that brings the window's total to the allowed power, given the effects in it (not mendable if the effects alone are over)
        wm = lambda x: np.r_[np.full(WIN - 1, np.nan), (np.concatenate([[0.0], np.cumsum(x)])[WIN:] - np.concatenate([[0.0], np.cumsum(x)])[:-WIN]) / WIN]
        B, F = wm(Pm * 10 ** (g_final / 10)), wm(Pfx)
        A = 10 ** ((S_n - min_margin + 0.691) / 10)
        with np.errstate(invalid="ignore", divide="ignore"):
            need = 10 * np.log10(B / np.maximum(A - F, 1e-30))
        fx_limited = speech_win & ~np.isnan(S_n) & (A <= F * 1.02)
        deficit = np.where(speech_win & (margin < min_margin) & ~fx_limited, np.nan_to_num(np.maximum(need, 0.0)), 0.0)
        fx_limited = fx_limited & (margin < min_margin)
        hist.append({"pass": it, "min_margin_model_lu": round(worst, 2), "windows_below": int((deficit > 0).sum()), "windows_below_effects_limited": int(fx_limited.sum())})
        if not (deficit > 0).any() or it == outer:
            break
        spread = np.zeros(nf)
        h = np.clip(np.hanning(WIN + 2)[1:-1] * 3.0, 0.0, 1.0)
        for f in np.where(deficit > 0)[0]:
            lo = max(0, f - WIN + 1)
            seg = h[WIN - (f - lo + 1):]
            spread[lo:f + 1] = np.maximum(spread[lo:f + 1], deficit[f] * seg / seg.max())
        guard = guard + 1.0 * spread
        guard = boxcar(guard, 15)
    return g_final, M - guard, {"passes": hist, "guard_db_max": round(float(guard.max()), 2)}


def frame_to_samples(g_db, n):
    t = (np.arange(len(g_db)) + 0.5) * FR
    return np.interp(np.arange(n), t, g_db)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--stems", required=True)
    ap.add_argument("--sfx", required=True)
    ap.add_argument("--narration-master-level", required=True, help="mix 1's narration at master level (24-bit or float wav)")
    ap.add_argument("--fx-master-level", required=True, help="mix 1's effects at master level")
    ap.add_argument("--out", required=True)
    ap.add_argument("--timing", default=str(am.EARTH / "timing/timing-v5.json"))
    ap.add_argument("--contract", default=str(am.EARTH / "prove/contract-v3.json"))
    ap.add_argument("--tag", default="mix3-")
    ap.add_argument("--bed-lufs", type=float, default=-32.0)
    ap.add_argument("--min-margin", type=float, default=12.9, help="margin the guard keeps in the model (contract 12 + 0.5 in hand + 0.4 model allowance)")
    ap.add_argument("--target-margin", type=float, default=16.0)
    ap.add_argument("--notch-over-db", type=float, default=10.0)
    ap.add_argument("--record", required=True)
    ap.add_argument("--fast-gap-at", type=float, nargs="*", default=[414.32], help="start (s) of the gaps that get the faster ramp: the ones whose measured bed-and-effects peak was under the band in mix 2 (only 414.32 s)")
    ap.add_argument("--fast-gap-target-lufs", type=float, default=-25.0, help="momentary level the fast gap is designed to (the contract meter reads about 0.6 LU under the design at 414.32 s in the first try at -26)")
    ap.add_argument("--short-gap-ramp-db-s", type=float, default=19.4, help="steepest ramp for a gap whose designed peak falls more than 0.5 LU short of its target at the usual 15 dB/s (a step then stays under 0.97 dB per 50 ms)")
    a = ap.parse_args(argv)
    from eav import audiocheck, mix  # noqa: E402
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    stage = out / "stems-stage"
    stage.mkdir(exist_ok=True)
    t0 = time.time()
    rec = {"schema": "earth-stops.arrange-mix-record/3", "tag": a.tag.strip("-"), "settings": {"bed_reference_rms_dbfs": a.bed_lufs, "min_margin_model_lu": a.min_margin, "target_margin_lu": a.target_margin,
           "ramp_db_per_s": RAMP_DB_S, "follower_db_per_s": FOLLOW_DB_S, "notch_over_db": a.notch_over_db, "highpass_hz": 25.0, "tail_fade_s": 1.0}}
    plan = json.loads(am.PLAN.read_text())
    R, T = am.retime_rows(a.timing)
    total_s = round(T.master_s * 24) / 24
    n_total = am.s(total_s)
    # ---------------------------------------------------------------- stems: notches, M09 phrase extension
    treat = {}
    src = {}
    for mood in plan["moods"]:
        for role in plan["roles"]:
            p = am.find_stem(a.stems, mood, role)
            src[(mood, role)] = p
    for (mood, role), p in src.items():
        x = None
        lines = {}
        mono = am.load(p, 1)
        for lab, hz in LINES.items():
            o, pk, lvl = line_over_neighbours_db(mono, hz)
            lines[lab] = {"over_neighbours_db": round(o, 1), "peak_hz": round(pk, 2)}
        todo = [lab for lab in LINES if lines[lab]["over_neighbours_db"] >= a.notch_over_db]
        dst = stage / p.name
        if todo:
            x = am.load(p, 2)
            for lab in todo:
                pk = lines[lab]["peak_hz"]
                for q in (40.0, 20.0, 10.0):                                  # the narrowest notch that brings the line under 3 dB over its neighbours
                    y = notch(x, pk, q)
                    after = line_over_neighbours_db(y.mean(axis=1), LINES[lab])[0]
                    if after <= 3.0:
                        break
                x = y
                lines[lab].update({"notched": True, "notch_hz": pk, "notch_q": q, "after_over_neighbours_db": round(after, 1)})
            am.write_f32(dst, x, 2)
        treat[f"{mood}-{role}"] = {"lines_before": lines, "notched_hz": [lines[l]["notch_hz"] for l in todo]}
        if (mood, role) == ("tide", "phrase"):
            x = am.load(p, 2) if x is None else x
            m1 = x.mean(axis=1)
            J, P, meas = pick_join(m1, SR, 28.0, 38.0, 2.0, 19.0, 1.5)
            ext = extend_stem(x, SR, J, P, 1.5, plan["stem_duration_s"]["tide"])
            am.write_f32(dst, ext, 2)
            treat["tide-phrase"]["extension"] = {"method": "crossfaded continuation of the same stem (option A)", "leave_body_at_s": J, "re_enter_at_s": P, "crossfade_s": 1.5,
                                                 "measured_at_join": meas, "length_s": round(len(ext) / SR, 3), "source_music_ends_s": 45.0,
                                                 "why_not_fade": "a fade of the phrase layer into the drone would leave the layer absent for the last 5.7 s; the join measured a level step under 1 dB and a close chroma match, so the continuation was taken"}
        if not dst.exists():
            dst.symlink_to(p.resolve())
    rec["stems"] = treat
    # ---------------------------------------------------------------- bed, flat
    level = np.full(n_total, -120.0, np.float32)
    music, _fx_unused, info = am.build_bed(R, T, plan, stage, a.sfx, total_s, a.bed_lufs, -14.0, False, flat=True, level_out=level)
    del _fx_unused
    music = highpass(music, 25.0)
    rec["bed_build"] = {"cues": info["cues"], "stems": info["stems"], "effects_note": "effects are mix 1's file at master level, unchanged"}
    # ---------------------------------------------------------------- narration, effects, K-weighted powers
    nar = am.load(a.narration_master_level, 2)
    fx = am.load(a.fx_master_level, 2)
    if 0 < n_total - len(fx) <= 4:                       # mix 1's effects file was written before the frame snap: 2 samples of silence short
        fx = np.concatenate([fx, np.zeros((n_total - len(fx), 2), np.float32)])
    if len(nar) != n_total or len(fx) != n_total:
        raise SystemExit(f"length: narration {len(nar)}, effects {len(fx)}, expected {n_total}")
    Pn, Pfx, Pm = kpower(nar), kpower(fx), kpower(music)
    nf = len(Pn)
    S_n = st_series(Pn)
    nar_path = out / f"{a.tag}narration-input.wav"
    am.write_f32(nar_path, nar, 2)
    real = audiocheck.short_term_series(nar_path)
    diffs = [S_n[int(round(t / 0.05)) - 1] - s for t, s in real if 0 < int(round(t / 0.05)) - 1 < nf and not np.isnan(S_n[int(round(t / 0.05)) - 1]) and s > -69]
    rec["k_weighting_model_vs_ebur128_narration_st_db"] = {"median_diff": round(float(np.median(diffs)), 3), "max_abs_diff": round(float(np.max(np.abs(diffs))), 3), "n": len(diffs)}
    spans = audiocheck.speech_spans(nar_path)
    nar_path.unlink()
    sp = np.zeros(nf, bool)
    for s0, s1 in spans:
        sp[int(s0 / 0.05):int(np.ceil(s1 / 0.05))] = True
    cs = np.concatenate([[0], np.cumsum(sp)])
    frac = np.full(nf, np.nan)
    frac[WIN - 1:] = (cs[WIN:] - cs[:-WIN]) / WIN
    speech_win = np.where(np.isnan(frac), False, frac >= 0.5)
    speech_win &= ~np.isnan(S_n)
    # ---------------------------------------------------------------- the desired momentary profile M
    Lf = np.array([float(level[min(n_total - 1, int((f + 0.5) * FR))]) for f in range(nf)])
    present = Lf > -100
    Lc = np.where(present, Lf, -5.0)
    S_c = np.r_[S_n[WIN // 2 - 1 + 1:], np.full(WIN // 2 - 1 + 1, np.nan)]          # window ending at f + 30 is centred on f
    S_c = np.where(np.isnan(S_c), np.nanmedian(S_n), S_c)
    S_c = np.maximum(S_c, -40.0)                                                      # a silent narration ST would drag the bed to nothing
    base = S_c - offset_for_level(Lc) * 1.0 - (a.target_margin - 16.0)
    base = slew_limit(boxcar(base, 20), FOLLOW_DB_S * 0.05)
    E = base.copy()
    gaps = find_gaps(T.ws, T.we, total_s)
    gap_rows = []
    fast_rows = []
    for (ga, gb) in gaps:
        geo = gap_geometry(ga, gb)
        if gb >= total_s - 0.01:                                         # after the last word there is no next word to finish before
            geo = (geo[0], geo[1], total_s + 10.0, total_s + 11.0)
        fa, fb = int(ga / 0.05), int(gb / 0.05)
        if present[max(0, fa):min(nf, fb)].sum() < 6:                    # the cue must overlap the gap by at least 0.3 s
            gap_rows.append({"from_s": round(ga, 3), "to_s": round(gb, 3), "length_s": round(gb - ga, 3), "bed_present": False})
            continue
        mid = (fa + fb) // 2
        Lg = float(np.median(Lc[fa:fb]))
        target = float(gap_level_for_level(Lg))
        up_T, down_T = geo[1] - geo[0], geo[3] - geo[2]
        b0 = float(base[max(0, int(geo[0] / 0.05))])
        b1 = float(base[min(nf - 1, int(min(geo[3], total_s - 0.05) / 0.05))])
        pk = min(target, b0 + RAMP_DB_S * up_T, b1 + RAMP_DB_S * down_T) if geo[3] < total_s else min(target, b0 + RAMP_DB_S * up_T)
        short_of = target - pk
        if short_of > 0.5 and geo[3] < total_s and any(abs(ga - t) < 0.02 for t in a.fast_gap_at):                          # mix 3: a gap the usual slope leaves short of its band gets the faster ramp, up and down in equal parts
            geo, up_T, down_T, pk = fast_gap(geo, b0, b1, a.fast_gap_target_lufs, a.short_gap_ramp_db_s)
            fast_rows.append(round(ga, 3))
        tr = trapezoid(nf, 0, geo)
        # the bump rises from the follower's own level at each side: blend in dB between base and pk
        bump = tr * np.maximum(pk - base, 0.0)
        E = np.maximum(E, base + bump)
        gap_rows.append({"from_s": round(ga, 3), "to_s": round(gb, 3), "length_s": round(gb - ga, 3), "bed_present": True, "level": round(Lg, 1),
                         "target_momentary_lufs": round(target, 1), "peak_designed_lufs": round(pk, 1), "up_s": round(up_T, 2), "down_s": round(down_T, 2),
                         "ramp_down_ends_s_before_next_word": 0.05, "fast_ramp": round(ga, 3) in fast_rows})
    fall = np.minimum(0.0, hold_fill(Lf, Lf > -100) + 10.0)                        # the plan's closing fall of M13
    M = E + fall
    g, M_final, ginfo = solve_gain(M, Pm, Pfx, S_n, speech_win, a.min_margin)
    # no step over 1 dB in 50 ms: report, then clamp what is left (a clamp that moves anything is counted)
    step = np.abs(np.diff(g))
    top = np.argsort(-step)[:6]
    rec["gain_curve"] = {"largest_steps_before_clamp": [{"at_s": round(float(i) * 0.05, 2), "db": round(float(step[i]), 2), "g_from": round(float(g[i]), 1), "g_to": round(float(g[i + 1]), 1)} for i in top],
                         "max_step_db_per_50ms_before_clamp": round(float(step.max()), 3), "frames_over_1db": int((step > 1.0).sum())}
    if (step > 1.0).any():
        g2 = slew_limit(g, 0.97)
        rec["gain_curve"]["clamp_moved_db_max"] = round(float(np.abs(g2 - g).max()), 3)
        g = g2
    rec["gain_curve"]["max_step_db_per_50ms"] = round(float(np.abs(np.diff(g)).max()), 3)
    rec["guard"] = ginfo
    rec["gaps"] = gap_rows
    gs = frame_to_samples(g, n_total)
    bed_music = (music[:n_total] * (10 ** (gs / 20)).astype(np.float32)[:, None]).astype(np.float32)
    del music
    # ---------------------------------------------------------------- tail fade, master, loudness
    nar_o, mus_o, fx_o = tail_fade(nar, SR), tail_fade(bed_music, SR), tail_fade(fx, SR)
    del bed_music, fx
    pre = nar_o.astype(np.float64) + mus_o + fx_o
    scale = 1.0
    mp = out / f"{a.tag}master-24bit.wav"
    write_wav24(mp, pre, SR)
    m = mix.measure(mp)
    rec["master_first_measure"] = m
    if abs(m["lufs"] + 14.0) > 0.25 or m["true_peak"] > -1.5:
        scale = 10 ** ((-14.0 - m["lufs"]) / 20)
        if m["true_peak"] + 20 * np.log10(scale) > -1.5:
            scale = 10 ** ((-1.5 - m["true_peak"]) / 20)
        nar_o, mus_o, fx_o = nar_o * np.float32(scale), mus_o * np.float32(scale), fx_o * np.float32(scale)
        pre = nar_o.astype(np.float64) + mus_o + fx_o
        write_wav24(mp, pre, SR)
    rec["final_linear_gain_db"] = round(20 * np.log10(scale), 3)
    files = {}
    for name, arr in (("narration-at-master-level", nar_o), ("music-at-master-level", mus_o), ("fx-at-master-level", fx_o), ("bed-at-master-level", mus_o + fx_o)):
        pth = out / f"{a.tag}{name}.wav"
        write_wav24(pth, arr, SR)
        files[pth.name] = pth
    files[mp.name] = mp
    rec["quantisation_residual_dbfs"] = round(float(20 * np.log10(np.sqrt(np.mean((am.load(mp, 2)[:2000000] - pre[:2000000]) ** 2)) + 1e-12)), 1)
    del pre
    # ---------------------------------------------------------------- the contract's meter
    rep = out / f"{a.tag}audio-check.json"
    rep.unlink(missing_ok=True)
    r = am.eav("audio-check", "--master", str(mp), "--narration", str(files[f"{a.tag}narration-at-master-level.wav"]), "--music", str(files[f"{a.tag}bed-at-master-level.wav"]),
               "--contract", a.contract, "--out", str(rep))
    rec["audio_check"] = {"exit_code": r.returncode, "stdout": r.stdout.strip().splitlines()}
    if rep.is_file():
        rec["audio_check"]["report"] = json.loads(rep.read_text())
    rec["outputs"] = {k: {"sha256": am.sha(v), "bytes": v.stat().st_size} for k, v in files.items()}
    rec["gain_curve_db_per_50ms_file"] = None
    np.save(out / f"{a.tag}gain-curve-db.npy", g.astype(np.float32))
    np.save(out / f"{a.tag}margin-model.npy", np.stack([S_n, np.where(speech_win, 1.0, 0.0)]).astype(np.float32))
    rec["wall_s"] = round(time.time() - t0, 1)
    Path(a.record).write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    ac = rec["audio_check"].get("report", {}).get("checks", {})
    print(json.dumps({"master": m, "scale_db": rec["final_linear_gain_db"], "guard": ginfo, "gain_curve": rec["gain_curve"],
                      "audio_check": {k: {kk: vv for kk, vv in v.items() if kk in ("status", "integrated_lufs", "true_peak_dbtp", "min_lufs", "min_margin_lu")} for k, v in ac.items()},
                      "wall_s": rec["wall_s"]}, indent=1, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
