#!/usr/bin/env python3
"""Arrange the music-and-effects bed of the Earth-stops film from a stems folder by the cue sheet, duck it under the narration and
master it to the contract (R-C2: -14 LUFS +/- 1, true peak at most -1 dBTP), then measure with `eav audio-check`.

  nice -n 10 python3 -I arrange_mix.py --stems DIR --sfx DIR --narration WAV --out DIR [--timing ../timing/timing-v4.json]
        [--bed-lufs -9] [--fx-db 0] [--duck-db 19] [--target -14] [--end-card-tone] [--no-master] [--record FILE]

Stems: DIR holds one wav, flac or mp3 per spec item whose name contains `<mood>-<role>-<digits>` (the keys of music-spec-v1.json; a prefix such as
`placeholder-` is allowed and is carried into every output name). The cue times, silences, pauses and effect times are the cue sheet's, read at
run time from `retime_cues.py` for the given timing file; the design data (which mood and roles per cue, level dB, ramps) is
arrangement-plan-v1.json.

Why the bed is built here and not by `mix.arrange_cues`: that function fades every cue in over 1 s, fills the gap between two cues by looping
the first (the sheet's silences need true silence) and has no envelope for energy levels or the pauses that hold the music at its floor. This
script builds the bed in numpy (exact sample times, envelope, loops with 1 s equal-power crossfades, cues of one mood take successive windows of
the same stem) and uses the skill for what it does well: `mix.duck_and_master` (ducker and mastering gate) and `eav audio-check` (R-C2 and R-C3).

Envelope per cue: each stem is brought to the bed reference level (`--bed-lufs`, RMS per stem), the cue's roles are summed at their dB, the
energy level steps of the sheet (1, 2, 3 = -10, -5, 0 dB; 1.5 s ramps from the anchor; a 'falling' or 'thinning' step ramps to the cue's end),
the pauses that say 'music at floor' pull the bed to level 1 (0.4 s ramps) and the cue's own 0.3 s raised-cosine edges make the silences.
Effects: the 31 ticks and the 4 whooshes at their times, sample-exact. `--fx-mode in-bed` adds them to the bed before the ducker (one stem, as
R-C3 measures them; the ducker then lowers them by its full 19 dB under every spoken number, where the sheet puts them); `--fx-mode after-duck`
(default) leaves them out of the ducker and adds them to the ducked bed before the final gain, then masters once with `mix.linear_gain_gated`.
Narration: the raw narration cannot meet R-C2 by one gain (its short-term level varies more than the contract's 4 LU between integrated and floor,
and its peaks sit 23 dB over its loudness against the 13 dB a -14 LUFS / -1 dBTP master leaves). Unless `--no-level`, a slow gain rider (by default at most
+6 / -3 dB, 4 s local level, 1 s smoothing) and the skill's own peak limiter (`mix._limit_peaks_for_linear_gain`) make the mix narration;
a local lift (at most --floor-cap-db, listed in the record) is added where a 3 s window of the contract's own measure is under the R-C2 floor; narration-master-v4.wav itself is never changed, and every figure of what they did goes in the record.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = HERE.parents[3]
SKILL = ROOT / "skills/earnalism-audiovisual/software"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SKILL))
from wavio import write_wav24  # noqa: E402

SR = 48000
PLAN = HERE / "arrangement-plan-v1.json"


def s(t):
    """Seconds to a sample index (round half up, so the same time is the same sample everywhere)."""
    return int(np.floor(t * SR + 0.5))


# ------------------------------------------------------------------ audio io
def load(path, ch=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, "<f4").copy()
    return x.reshape(-1, ch) if ch > 1 else x


def write_f32(path, x, ch):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(ch), "-i", "-", "-c:a", "pcm_f32le", str(path)],
                   input=np.ascontiguousarray(x, dtype="<f4").tobytes(), check=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rms_dbfs(x):
    return 10 * np.log10(max(float(np.mean(np.asarray(x, np.float64) ** 2)), 1e-20))


# ------------------------------------------------------------------ pure arithmetic (tested)
def looped(stem, win0, n, xf):
    """n samples of `stem` looped endlessly, starting win0 samples in. Copies overlap by xf samples with an equal-power crossfade, so a
    cue longer than its stem has no click and no gap. The loop period is len(stem) - xf."""
    L = len(stem)
    P = L - xf
    if xf <= 0 or P <= xf:
        raise ValueError("a stem must be longer than twice the crossfade to loop")
    k = win0 + np.arange(n, dtype=np.int64)
    j, m = k // P, k % P
    y = stem[m].astype(np.float32).copy()
    sel = (m < xf) & (j > 0)
    if sel.any():
        th = (np.pi / 2) * (m[sel] / xf)
        w_in, w_out = np.sin(th).astype(np.float32), np.cos(th).astype(np.float32)
        shape = (-1,) + (1,) * (stem.ndim - 1)
        y[sel] = stem[m[sel]] * w_in.reshape(shape) + stem[m[sel] + P] * w_out.reshape(shape)
    return y


def assign_windows(cues, stem_len_s, xf_s):
    """cues: list of (cue id, [(mood, t0, t1)]) in film order. Every segment takes the next unused window of its mood's stem
    (win0 in seconds); the window start advances by the segment's length plus one crossfade. Returns {cue id: [(mood, t0, t1, win0_s)]}."""
    pos = {}
    out = {}
    for cid, segs in cues:
        rows = []
        for mood, t0, t1 in segs:
            w = pos.get(mood, 0.0)
            rows.append((mood, t0, t1, w))
            pos[mood] = w + (t1 - t0) + xf_s
        out[cid] = rows
    return out


def level_breakpoints(energy, a, b, level_db, zero_db, ramp_s):
    """Breakpoints (time s, dB) of a cue's energy levels. energy: [{"level": label, "from": t or None}] as retime_cues gives.
    A number step holds its level and ramps to it over ramp_s from its anchor; 'falling to N' ramps from its anchor (the cue start if
    None) to level N at the cue's end; 'thinning to 0' and 'fading to 0' ramp to zero_db at the end."""
    pts = []
    cur = None
    steps = []
    for e in energy:
        lab = e["level"]
        t = a if e["from"] is None else e["from"]
        m = re.match(r"^(\d)\b", lab)
        if m:
            steps.append(("hold", t, level_db[m.group(1)]))
            if re.search(r"(fading|thinning) to 0", lab):
                steps.append(("ramp", t, zero_db))
            continue
        m = re.match(r"^falling to (\d)", lab)
        if m:
            steps.append(("ramp", t, level_db[m.group(1)]))
            continue
        if re.match(r"^thinning to 0", lab):
            steps.append(("ramp", t, zero_db))
            continue
        raise ValueError(f"unreadable energy label {lab!r}")
    for i, (kind, t, db) in enumerate(steps):
        nxt = steps[i + 1][1] if i + 1 < len(steps) else b
        if kind == "hold":
            if cur is None:
                pts.append((t, db))
            else:
                r = min(ramp_s, max(nxt - t, 0.0))
                pts += [(t, cur), (t + r, db)]
            cur = db
        else:
            pts += [(t, cur if cur is not None else db), (b, db)]
            cur = db
    pts.sort(key=lambda p: p[0])
    clean = []
    for t, db in pts:                        # strictly increasing times for np.interp (a zero-length ramp becomes a step of one sample)
        if clean and t <= clean[-1][0]:
            t = clean[-1][0] + 1.0 / SR
        clean.append((t, db))
    return clean


def envelope_db(pts, a, b, n_start, n):
    """dB at each of n samples from sample n_start, interpolated between the breakpoints, held flat outside them."""
    t = (n_start + np.arange(n)) / SR
    return np.interp(t, [p[0] for p in pts], [p[1] for p in pts])


def floor_pull(db, n_start, floors, floor_db, ramp_s):
    """Pull the dB curve down to floor_db inside each (start, end) in seconds: a full pull inside, none ramp_s away from it, linear between
    (only where the curve is above the floor)."""
    n = len(db)
    t = (n_start + np.arange(n)) / SR
    dist = np.full(n, np.inf)
    for fa, fb in floors:
        dist = np.minimum(dist, np.where(t < fa, fa - t, np.where(t > fb, t - fb, 0.0)))
    w = np.clip(dist / ramp_s, 0.0, 1.0)         # 0 = fully on the floor, 1 = untouched
    return db - np.maximum(db - floor_db, 0.0) * (1.0 - w)


def edge_gain(n, i_in, i_out, n_in, n_out):
    """Linear gain of n samples: 0 before i_in, a raised-cosine rise over n_in, 1, a raised-cosine fall over n_out ending at i_out, 0 after."""
    g = np.zeros(n)
    lo, hi = max(i_in, 0), min(i_out, n)
    g[lo:hi] = 1.0
    if n_in > 0:
        r = np.arange(max(0, min(n_in, hi - lo)))
        g[lo:lo + len(r)] *= 0.5 - 0.5 * np.cos(np.pi * (r + 0.5) / n_in)
    if n_out > 0:
        r = np.arange(max(0, min(n_out, hi - lo)))
        g[hi - len(r):hi] *= (0.5 - 0.5 * np.cos(np.pi * (r[::-1] + 0.5) / n_out))
    return g


# ------------------------------------------------------------------ the bed
def find_stem(stems_dir, mood, role):
    pat = re.compile(rf"(^|[-_]){mood}-{role}-\d+\.(wav|flac|mp3)$")
    hit = sorted(p for p in Path(stems_dir).iterdir() if pat.search(p.name))
    if len(hit) != 1:
        raise SystemExit(f"stems: expected exactly one file for {mood}-{role}-<seed>, found {[p.name for p in hit]}")
    return hit[0]


def retime_rows(timing):
    spec = importlib.util.spec_from_file_location("retime_cues", HERE / "retime_cues.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    T = m.Timing(timing)
    return m.compute(T), T


def cue_segments(R, T, plan):
    """[(cue id, [(mood, t0, t1)])] from the cue sheet's cue times; M12 is cut at the first words of its segments' shots."""
    out = []
    for c in R["music"]:
        use = plan["cues"][c["id"]]
        if "segments" not in use:
            out.append((c["id"], [(use["mood"], c["start"], c["end"])]))
            continue
        cuts = [c["start"]] + [T.shot(sg["first_shot"])["first_word_start_s"] for sg in use["segments"][1:]] + [c["end"]]
        out.append((c["id"], [(sg["mood"], cuts[i], cuts[i + 1]) for i, sg in enumerate(use["segments"])]))
    return out


def build_bed(R, T, plan, stems_dir, sfx_dir, total_s, bed_lufs, fx_db, end_card_tone, log=print, flat=False, level_out=None):
    """Returns (music float32 (n,2), fx float32 (n,2), info dict).
    flat=True leaves the plan's energy levels and floor pulls OUT of the music (only the cue's own 0.3 s edges remain) and, when level_out is a float32
    array of the master's length, writes the plan's level in dB there (-120 outside cues): mix 2 automates the bed level itself and uses that as a hint."""
    n_total = s(total_s)
    music = np.zeros((n_total, 2), np.float32)
    fx = np.zeros((n_total, 2), np.float32)
    xf = s(plan["crossfade_s"])
    cuts = cue_segments(R, T, plan)
    cache, info = {}, {"cues": {}, "stems": {}}

    def stem(mood, role):
        k = (mood, role)
        if k not in cache:
            p = find_stem(stems_dir, mood, role)
            x = load(p)
            g = 10 ** ((bed_lufs - rms_dbfs(x)) / 20)
            cache[k] = (x * np.float32(g), p)
            info["stems"][f"{mood}-{role}"] = {"file": p.name, "sha256": sha(p), "seconds": round(len(x) / SR, 3), "gain_to_reference_db": round(20 * np.log10(g), 2)}
        return cache[k][0]

    stem_len = {m: len(stem(m, "drone")) / SR for m in plan["moods"]}
    wins = assign_windows([(cid, sg) for cid, sg in cuts if not (cid == "M14" and not end_card_tone)], stem_len, plan["crossfade_s"])
    floors = [(p["start"], p["end"]) for p in R["pauses"] if p["treatment"].startswith("music at floor") and p["length"] >= 0.3]
    skipped = [p["id"] for p in R["pauses"] if p["treatment"].startswith("music at floor") and p["length"] < 0.3]
    info["floor_pauses"] = [p["id"] for p in R["pauses"] if p["treatment"].startswith("music at floor") and p["length"] >= 0.3]
    info["floor_pauses_skipped_too_short"] = skipped
    cues = {c["id"]: c for c in R["music"]}
    for cid, rows in wins.items():
        c, use = cues[cid], plan["cues"][cid]
        a, b = c["start"], c["end"]
        ia, ib = s(a), s(b)
        n = ib - ia
        acc = np.zeros((n, 2), np.float32)
        for i, (mood, t0, t1, win0) in enumerate(rows):
            last = i == len(rows) - 1
            j0, j1 = s(t0) - ia, (n if last else s(t1) - ia + xf)
            j1 = min(j1, n)
            seg = np.zeros((j1 - j0, 2), np.float32)
            for role, rdb in use["roles_db"].items():
                st = stem(mood, role)
                seg += looped(st, s(win0), j1 - j0, xf) * np.float32(10 ** (rdb / 20))
            if i > 0:
                f = min(xf, len(seg))
                seg[:f] *= np.sin((np.pi / 2) * np.arange(f) / f).astype(np.float32)[:, None]
            if not last:
                f = min(xf, len(seg))
                seg[-f:] *= np.cos((np.pi / 2) * np.arange(f) / f).astype(np.float32)[:, None]
            acc[j0:j1] += seg
        pts = level_breakpoints(c["energy"], a, b, {k: v for k, v in plan["level_db"].items()}, plan["zero_db"], plan["level_ramp_s"])
        db = envelope_db(pts, a, b, ia, n)
        db = floor_pull(db, ia, floors, plan["level_db"]["1"], plan["floor_ramp_s"])
        e_in, e_out = use.get("in", plan["edge_in_s"]), use.get("out", plan["edge_out_s"])
        g = (1.0 if flat else (10 ** (db / 20))) * edge_gain(n, 0, n, s(e_in), s(e_out))
        if level_out is not None:
            level_out[ia:ib] = db
        music[ia:ib] += (acc * g.astype(np.float32)[:, None]).astype(np.float32)
        info["cues"][cid] = {"in_s": round(a, 3), "out_s": round(b, 3), "in_sample": ia, "out_sample": ib,
                             "segments": [{"mood": m, "from_s": round(t0, 3), "to_s": round(t1, 3), "window_start_s": round(w, 3)} for m, t0, t1, w in rows],
                             "roles_db": use["roles_db"], "min_db": round(float(db.min()), 1), "max_db": round(float(db.max()), 1)}
    # effects
    def fxfile(name):
        return load(Path(sfx_dir) / name, 2)
    e1, e2 = fxfile(plan["effects"]["E1"]["file"]), fxfile(plan["effects"]["E2"]["file"])
    placed = []
    for kind, wav, g_db, times in (("E1", e1, plan["effects"]["E1"]["gain_db"], [t["time"] for t in R["ticks"]]),
                                   ("E2", e2, plan["effects"]["E2"]["gain_db"], [w["time"] for w in R["whoosh"]])):
        gain = np.float32(10 ** ((g_db + fx_db) / 20))
        for t in times:
            i0 = s(t)
            seg = wav[:max(0, min(len(wav), n_total - i0))]
            fx[i0:i0 + len(seg)] += seg * gain
            placed.append((kind, round(t, 3), i0))
    info["effects"] = {"E1_ticks": sum(1 for p in placed if p[0] == "E1"), "E2_whooshes": sum(1 for p in placed if p[0] == "E2"),
                       "fx_db_added": fx_db, "E3_used": False}
    return music, fx, info


# ------------------------------------------------------------------ narration rider
def rider_gain_db(x, sr=SR, frame_s=0.1, local_s=6.0, smooth_s=1.0, gate_db=-50.0, up_db=4.0, down_db=2.0):
    """Per-frame gain (dB) that moves each stretch of speech toward the median local speech level: local level = mean power of the active
    frames (RMS above gate_db) within +-local_s/2, gain = median - local level limited to [-down_db, +up_db], then smoothed over smooth_s.
    Returns (gain_db per frame, frame length in samples, info)."""
    fl = int(round(frame_s * sr))
    n = len(x) // fl
    pw = np.mean(np.asarray(x[:n * fl], np.float64).reshape(n, fl) ** 2, axis=1)
    db = 10 * np.log10(np.maximum(pw, 1e-20))
    act = (db > gate_db).astype(np.float64)
    k = int(round(local_s / frame_s)) | 1
    ker = np.ones(k)
    num = np.convolve(pw * act, ker, mode="same")
    den = np.convolve(act, ker, mode="same")
    local = 10 * np.log10(np.maximum(num / np.maximum(den, 1.0), 1e-20))
    ref = float(np.median(local[act > 0]))
    g = np.where(den > 0, np.clip(ref - local, -down_db, up_db), 0.0)
    m = int(round(smooth_s / frame_s)) | 1
    g = np.convolve(np.pad(g, (m // 2, m // 2), mode="edge"), np.ones(m) / m, mode="valid")
    return g, fl, {"reference_local_level_db": round(ref, 2), "gain_db_min": round(float(g.min()), 2), "gain_db_max": round(float(g.max()), 2),
                   "frames_raised_over_1db": int((g > 1).sum()), "frames_lowered_over_1db": int((g < -1).sum()), "frames": n}


def apply_gain_db(x, g, fl):
    """Linear gain interpolated between frame centres, applied to x (any trailing channels)."""
    centres = np.arange(len(g)) * fl + fl / 2
    gs = np.interp(np.arange(len(x)), centres, g)
    return (x * (10 ** (gs / 20)).astype(np.float32).reshape((-1,) + (1,) * (x.ndim - 1))).astype(np.float32)


def frame_peak_db(x, fl=4800):
    n = len(x) // fl
    return 20 * np.log10(np.maximum(np.abs(x[:n * fl]).reshape(n, fl).max(axis=1), 1e-9))


def lift_gain_db(n, lifts, ramp_s=0.4, sr=SR):
    """dB gain curve of n samples: each lift (t0, t1, db) holds +db between t0 and t1 seconds with linear ramps of ramp_s outside them;
    overlapping lifts take the larger one."""
    t = np.arange(n) / sr
    g = np.zeros(n)
    for t0, t1, db in lifts:
        w = np.clip(1.0 - np.maximum(t0 - t, t - t1) / ramp_s, 0.0, 1.0)
        g = np.maximum(g, db * w)
    return g


def merge_lifts(lifts, new, cap_db):
    """Add the lifts in `new` to `lifts` (both lists of (t0, t1, db)); a new lift over an old one adds to it (so a repeat pass lifts further),
    capped at cap_db. Returns the new list."""
    out = [list(x) for x in lifts]
    for t0, t1, db in new:
        for o in out:
            if o[0] <= t1 and t0 <= o[1]:
                o[0], o[1], o[2] = min(o[0], t0), max(o[1], t1), min(cap_db, o[2] + db)
                break
        else:
            out.append([t0, t1, min(cap_db, db)])
    return [tuple(x) for x in out]


# ------------------------------------------------------------------ the chain
def check_lengths(expected, **stems):
    """[problem] for every stem whose sample count is not exactly the timing's. No stem is ever cut or padded to fit: a difference is a
    refusal (the tool has no pad route; a wrong-length narration or score is a wrong input, not something to hide)."""
    return [f"{name} has {n} samples, the timing's duration is {expected} ({(n - expected) / SR:+.4f} s, {n - expected:+d} samples)"
            for name, n in stems.items() if n != expected]


def audio_check_verdict(returncode, report):
    """('pass'|'incomplete'|'fail', [names of checks not run], [reasons]) from `eav audio-check`'s exit code and its report.
    A readable report of this run is needed for every verdict, exit 0 included: no report is 'fail' whatever the exit code.
    Only exits 0 and 1 are the checker's own verdicts; any other exit code (a refusal, a crash) is 'fail' before anything
    else is read. 'incomplete' only when the word error rate alone was not run and the checker said so with its exit 1 (no
    script or transcript supplied, a stated gap, not a failure, and never a pass); a failed check, any other unmeasured
    check, an exit 0 beside an unmeasured check, or an exit 1 beside a passing report is 'fail'."""
    if not isinstance(report, dict) or "checks" not in report:
        return "fail", [], [f"audio-check exit {returncode} and no readable report"]
    if returncode not in (0, 1):
        return "fail", [], [f"audio-check exit {returncode}: not one of the checker's own verdict codes"]
    st = {k: (c or {}).get("status") for k, c in report["checks"].items()}
    failed = [k for k, v in st.items() if v == "fail"]
    not_run = [k for k, v in st.items() if v == "not_run"]
    other = [k for k in not_run if k != "word_error_rate"]
    if report.get("overall") == "fail" or failed:
        return "fail", [], [f"check failed: {k}" for k in failed] or ["report overall is fail"]
    if other:
        return "fail", [], [f"check not run: {k}" for k in other]
    if not_run:
        if returncode != 1:
            return "fail", [], [f"audio-check exit {returncode} beside a check that was not run: {', '.join(not_run)}"]
        return "incomplete", not_run, []
    if returncode:
        return "fail", [], [f"audio-check exit {returncode} with a passing report"]
    return "pass", [], []


def eav(*args):
    env = dict(os.environ, PYTHONPATH=str(SKILL), PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, "-B", "-m", "eav.cli", *args], capture_output=True, text=True, env=env)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--stems", required=True)
    ap.add_argument("--sfx", required=True)
    ap.add_argument("--narration", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--timing", default=str(EARTH / "timing/timing-v4.json"))
    ap.add_argument("--bed-lufs", type=float, default=-30.0, help="per-stem reference level before the cue's roles and energy dB, RMS dBFS")
    ap.add_argument("--fx-db", type=float, default=-14.0, help="effects level against their files (tick peak -10 dBFS, whoosh -12 dBFS)")
    ap.add_argument("--fx-mode", choices=("after-duck", "in-bed"), default="after-duck")
    ap.add_argument("--duck-db", type=float, default=19.0)
    ap.add_argument("--target", type=float, default=-14.0)
    ap.add_argument("--contract", default=str(EARTH / "prove/contract-v2.json"))
    ap.add_argument("--end-card-tone", action="store_true")
    ap.add_argument("--no-level", action="store_true", help="use the raw narration (no rider, no limiter)")
    ap.add_argument("--rider-up", type=float, default=6.0, help="most the rider may raise a quiet stretch, dB")
    ap.add_argument("--rider-down", type=float, default=3.0, help="most the rider may lower a loud stretch, dB")
    ap.add_argument("--floor-passes", type=int, default=4, help="repair passes: lift the narration locally where a 3 s window is under the contract's floor")
    ap.add_argument("--floor-cap-db", type=float, default=4.5, help="most any local lift may add, dB")
    ap.add_argument("--rider-local", type=float, default=4.0, help="seconds over which the rider reads the local speech level")
    ap.add_argument("--no-master", action="store_true", help="build the bed only")
    ap.add_argument("--tag", default="", help="prefix of the output names, e.g. placeholder-")
    ap.add_argument("--record", default=None)
    a = ap.parse_args(argv)
    from eav import mix  # noqa: E402  (read-only import of the skill)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    wall = {}
    rc = 0
    t0 = time.time()
    R, T = retime_rows(a.timing)
    total_s = round(T.master_s * 24) / 24                   # the timing file rounds master_s to 4 places (535.5833); the master is whole frames at 24 fps = 2000 samples each
    fxdb = a.fx_db
    music, fx, info = build_bed(R, T, plan, a.stems, a.sfx, total_s, a.bed_lufs, fxdb, a.end_card_tone)
    wall["build_bed_s"] = round(time.time() - t0, 1)
    t1 = time.time()
    bed_in = music + fx if a.fx_mode == "in-bed" else music
    bed_path = out / f"{a.tag}bed-for-ducker.wav"
    write_wav24(bed_path, np.clip(bed_in, -1.0, 1.0), SR)
    clipped = int((np.abs(bed_in) > 1.0).sum())
    wall["write_bed_s"] = round(time.time() - t1, 1)
    rec = {"schema": "earth-stops.arrange-mix-record/1", "tag": a.tag.strip("-") or None, "timing_file": Path(a.timing).name,
           "timing_sha256": T.sha, "plan_sha256": sha(PLAN), "narration_sha256": sha(a.narration), "bed_reference_rms_dbfs": a.bed_lufs,
           "fx_mode": a.fx_mode, "fx_db": fxdb, "duck_db": a.duck_db, "target_lufs": a.target,
           "bed": {"file": bed_path.name, "sha256": sha(bed_path), "seconds": round(len(bed_in) / SR, 4), "samples_clipped_at_write": clipped,
                   "peak_dbfs": round(20 * np.log10(max(1e-9, float(np.abs(bed_in).max()))), 2),
                   "music_peak_dbfs": round(20 * np.log10(max(1e-9, float(np.abs(music).max()))), 2)},
           "build": info}
    if a.no_master:
        rec["wall_s"] = wall
    else:
        t2 = time.time()
        nar_path = Path(a.narration)
        if not a.no_level:
            from eav import audiocheck  # noqa: E402
            raw = load(a.narration, 1)
            g, fl, ginfo = rider_gain_db(raw, local_s=a.rider_local, up_db=a.rider_up, down_db=a.rider_down)
            ridden = apply_gain_db(raw, g, fl)
            nar_path = out / f"{a.tag}narration-leveled.wav"
            before = mix.measure(a.narration)
            th = audiocheck.thresholds_from_contract(a.contract)
            floor = th["min_short_term"]
            lifts, passes = [], []
            for it in range(a.floor_passes + 1):
                lev = ridden * np.float32(1.0)
                if lifts:
                    lev = (ridden * (10 ** (lift_gain_db(len(ridden), lifts) / 20)).astype(np.float32)).astype(np.float32)
                write_f32(nar_path, lev, 1)
                lim_db = mix._limit_peaks_for_linear_gain(nar_path, a.target, mix.TRUE_PEAK_LIMIT)
                after = mix.measure(nar_path)
                gain = a.target - after["lufs"]
                probe = out / f"{a.tag}floor-probe.wav"
                write_f32(probe, load(nar_path, 1) * np.float32(10 ** (gain / 20)), 1)
                ser = audiocheck.short_term_series(probe)
                win = audiocheck.speech_windows(ser, audiocheck.speech_spans(probe), 0.5)
                probe.unlink()
                bad = [(t, v) for t, v in win if v < floor]
                passes.append({"pass": it, "lifts_in_use": len(lifts), "windows_below_floor": len(bad), "lowest_window_lufs": round(min(v for _, v in win), 2),
                               "limiter_loudest_peak_reduced_db": round(lim_db, 2), "loudness_after_limiter": after["lufs"]})
                if not bad or it == a.floor_passes:
                    break
                lifts = merge_lifts(lifts, [(t - 3.0, t, min(a.floor_cap_db, floor - v + 0.4)) for t, v in bad], a.floor_cap_db)
            lim = load(nar_path, 1)
            d = frame_peak_db(lev[:len(lim)]) - frame_peak_db(lim)
            rec["narration_levelling"] = {"rider": ginfo, "before": before, "after": after, "passes": passes,
                                          "local_lifts_db": [{"from_s": round(x, 2), "to_s": round(y, 2), "db": round(z, 2)} for x, y, z in lifts],
                                          "limiter_loudest_peak_reduced_db": round(lim_db, 2),
                                          "frames_100ms_peak_reduced_over_1db": int((d > 1).sum()), "frames_100ms_peak_reduced_over_3db": int((d > 3).sum()),
                                          "frames_100ms_peak_reduced_over_6db": int((d > 6).sum()), "frames_100ms": int(len(d)),
                                          "narration_peak_to_loudness_db_before": round(before["true_peak"] - before["lufs"], 1),
                                          "narration_peak_to_loudness_db_after": round(after["true_peak"] - after["lufs"], 1),
                                          "leveled_file": nar_path.name, "leveled_sha256": sha(nar_path)}
        wall["narration_levelling_s"] = round(time.time() - t2, 1)
        t2 = time.time()
        master = out / f"{a.tag}master.wav"
        score_stem = None
        try:
            res = mix.duck_and_master(nar_path, bed_path, master, a.target, duck_db=a.duck_db)
            score_stem = Path(res["score_stem"])
            rec["duck_and_master"] = {"ok": True, **{k: v for k, v in res.items() if k != "score_stem"}}
        except ValueError as e:
            res = None
            rec["duck_and_master"] = {"ok": False, "refused": str(e)}
        wall["duck_and_master_s"] = round(time.time() - t2, 1)
        if res is None:
            rc = 1                                          # the mastering gate refused: nothing was mastered, the caller must see it
        else:
            t3 = time.time()
            expected = s(total_s)
            nar = load(nar_path, 2)
            sc = load(score_stem, 2)
            problems = check_lengths(expected, bed=len(bed_in), narration=len(nar), score=len(sc))
            if not problems:
                n = expected
                if a.fx_mode == "after-duck":
                    fxs = fx[:n]                            # effects join the ducked bed at their own level (fx_db is their level)
                    sc = sc[:n] + fxs
                    pre = nar[:n].astype(np.float64) + sc
                    pre_p = out / f"{a.tag}pre-master-sum.wav"
                    write_f32(pre_p, pre, 2)
                    master2 = out / f"{a.tag}master.wav"
                    res2 = mix.linear_gain_gated(pre_p, master2, a.target)
                    rec["linear_gain_gated"] = {"ok": True, **res2}
                    pre_p.unlink()
                ms = load(master, 2)
                problems = check_lengths(expected, master=len(ms))
            rec["length_check"] = {"ok": not problems, "expected_samples": expected, "problems": problems}
            if problems:
                rc = 1                                      # no silent truncation: nothing past this point is measured on cut stems
            else:
                pre = nar.astype(np.float64) + sc
                G = float(np.dot(ms.ravel(), pre.ravel()) / np.dot(pre.ravel(), pre.ravel()))
                resid = float(np.sqrt(np.mean((ms - G * pre) ** 2)) / np.sqrt(np.mean(ms.astype(np.float64) ** 2)))
                rec["master_gain"] = {"linear_gain_db": round(20 * np.log10(G), 3), "relative_residual_rms": round(resid, 5),
                                      "reading": "a residual near 0 means the mastering was one linear gain, so narration and bed stems at master level are exact"}
                nar_m, bed_m = out / f"{a.tag}narration-at-master-level.wav", out / f"{a.tag}bed-at-master-level.wav"
                write_f32(nar_m, nar * np.float32(G), 2)
                write_f32(bed_m, sc * np.float32(G), 2)
                wall["stems_at_master_level_s"] = round(time.time() - t3, 1)
                t4 = time.time()
                rep = out / f"{a.tag}audio-check.json"
                rep.unlink(missing_ok=True)                 # only a report written by this call counts, never an older one (E3-09b)
                r = eav("audio-check", "--master", str(master), "--narration", str(nar_m), "--music", str(bed_m), "--contract", a.contract, "--out", str(rep))
                wall["audio_check_s"] = round(time.time() - t4, 1)
                rec["audio_check"] = {"command": "python3 -m eav.cli audio-check --master M --narration N --music MU --contract prove/contract-v2.json --out R",
                                      "exit_code": r.returncode, "stdout": r.stdout.strip().splitlines(), "report_file": rep.name}
                report = None
                if rep.is_file():
                    try:
                        report = json.loads(rep.read_text(encoding="utf-8"))
                        rec["audio_check"]["report"] = report
                    except ValueError:
                        report = None
                verdict, incomplete, reasons = audio_check_verdict(r.returncode, report)
                rec["audio_check"].update({"verdict": verdict, "incomplete_checks": incomplete, "fail_reasons": reasons})
                if verdict == "fail":
                    rc = 1                                  # a failed technical check; 'incomplete' (no WER input) is stated, not a failure
                rec["outputs"] = {p.name: {"sha256": sha(p), "bytes": p.stat().st_size} for p in (master, nar_m, bed_m)}
        rec["wall_s"] = wall
    rec["wall_s"]["total_s"] = round(time.time() - t0, 1)
    if a.record:
        Path(a.record).write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    brief = {k: rec[k] for k in rec if k not in ("build",)}
    if "audio_check" in brief:
        brief["audio_check"] = {k: v for k, v in rec["audio_check"].items() if k != "report"}
    print(json.dumps(brief, indent=1, ensure_ascii=False)[:5000])
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
