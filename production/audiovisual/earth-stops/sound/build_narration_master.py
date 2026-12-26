#!/usr/bin/env python3
"""Build the narration master from the twelve selected takes, placed by timing version 4.

  nice -n 10 python3 -I build_narration_master.py [--out DIR] [--timing FILE] [--takes FILE] [--version 4|5]

Reads (never writes): timing/timing-v4.json, voice/takes-20261217/takes-v4.json and the twelve mp3 files it selects (private media,
not in git). Writes: DIR/narration-master-v4.wav (48 kHz, 24-bit, mono, exactly master_frames/24 s) and sound/narration-master-v4.json.

Each take is decoded once (mp3 to 48 kHz float, the skill's `retime.read`; the only conversion after the mp3 itself is the resample and the
24-bit write, no second lossy codec) and set at its passage's `start_ms`, with its `tail_trim_ms` cut off the end exactly as timing version 4
did; nothing inside a take is cut. The master is filled everywhere else with room tone (`retime.room_tone`: the take's own quietest 0.25 s,
level-matched to -62 to -68 dBFS, never digital zero) joined to each take edge by a short equal-power crossfade that lies wholly inside
the take's own measured edge silence. The narration is NOT normalised: what is written is the take level as generated.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):   # one thread: threaded BLAS made a 1.5 s dot product take minutes here
    os.environ.setdefault(_v, "1")
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "skills/earnalism-audiovisual/software"))
from eav import mix, retime  # noqa: E402  (read-only import of the skill)

SR = 48000
FADE_MS = 5.0          # edge crossfade, never longer than the take's own edge silence
SCRATCH = Path("/tmp/claude-0/s/225564268549/scratchpad/sound")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write_wav24(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s24le", str(path)],
                   input=x.astype("<f4").tobytes(), check=True)


def read_wav24(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").copy()


def place(timing, takes_dir, selected):
    """Return (master float32 array, per-passage records)."""
    n_master = int(timing["totals"]["master_frames"]) * SR // int(timing["fps"])
    if n_master * int(timing["fps"]) != int(timing["totals"]["master_frames"]) * SR:
        raise SystemExit("master length is not a whole number of samples")
    master = np.zeros(n_master, np.float32)
    covered = np.zeros(n_master, bool)
    recs = []
    prev_end = 0
    tone_src = None
    for p in timing["passages"]:
        f = takes_dir / f"{p['id']}-{selected[p['id']]}.mp3"
        x = retime.read(f)
        head, tail = round(p["head_trim_ms"] * SR / 1000), round(p["tail_trim_ms"] * SR / 1000)
        x = x[head:len(x) - tail if tail else len(x)]
        a = round(p["start_ms"] * SR / 1000)
        if abs(len(x) - round(p["kept_ms"] * SR / 1000)) > 48:        # 1 ms: the decode and timing's own rounding
            raise SystemExit(f"{p['id']}: decoded length {len(x)} differs from timing's kept_ms {p['kept_ms']}")
        b = a + len(x)
        if b > n_master:
            x = x[:n_master - a]
            b = n_master
        # the gap before this take is filled with room tone made from this take
        if a > prev_end:
            master[prev_end:a] = retime.room_tone(x, a - prev_end)
        # edge silence this take carries: the crossfade may not reach into speech
        lead_s = max(0, round((p["lead_silence_ms"] - p["head_trim_ms"]) * SR / 1000))
        tail_s = max(0, round((p["tail_silence_ms"] - p["tail_trim_ms"]) * SR / 1000))
        fade = round(FADE_MS * SR / 1000)
        fi, fo = min(fade, lead_s // 2), min(fade, tail_s // 2)
        seg = x.copy()
        tone_in = retime.room_tone(x, max(fi, 1))
        tone_out = retime.room_tone(x, max(fo, 1))
        if fi:
            th = np.linspace(0, np.pi / 2, fi, dtype=np.float32)
            seg[:fi] = seg[:fi] * np.sin(th) + tone_in[:fi] * np.cos(th)
        if fo:
            th = np.linspace(0, np.pi / 2, fo, dtype=np.float32)
            seg[-fo:] = seg[-fo:] * np.cos(th) + tone_out[:fo] * np.sin(th)
        master[a:b] = seg
        covered[a:b] = True
        recs.append({"id": p["id"], "take": f"{p['id']}-{selected[p['id']]}", "file": f.name, "mp3_sha256": sha(f), "start_sample": a,
                     "end_sample": b, "start_ms_timing": p["start_ms"], "samples": int(b - a), "edge_fade_in_samples": fi,
                     "edge_fade_out_samples": fo, "_x": x})
        prev_end = b
    if prev_end < n_master:                                   # closing hold and end card
        master[prev_end:] = retime.room_tone(recs[-1]["_x"], n_master - prev_end)
    return master, recs


def lag_check(master, recs, window_s=1.5, max_ms=10):
    """Independent placement check: the take's own first samples against the master near its timing start; best lag must be 0."""
    out = []
    w = int(window_s * SR)
    r = int(max_ms * SR / 1000)
    for q in recs:
        x = q["_x"]
        a = q["start_sample"]
        # a few seconds in, where there is speech (the leading edge can be silence)
        lo = min(len(x) // 3, 3 * SR)
        ref = x[lo:lo + w].astype(np.float64)
        best = None
        for lag in range(-r, r + 1, 1):
            s = a + lo + lag
            if s < 0 or s + len(ref) > len(master):
                continue
            seg = master[s:s + len(ref)].astype(np.float64)
            c = float(np.dot(ref, seg) / (np.linalg.norm(ref) * np.linalg.norm(seg) + 1e-12))
            if best is None or c > best[0]:
                best = (c, lag)
        out.append({"id": q["id"], "best_lag_samples": best[1], "best_lag_ms": round(best[1] * 1000 / SR, 3), "correlation": round(best[0], 6)})
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--version", choices=("4", "5"), default="4", help="4: timing v4 and takes-v4 (script v7.4); 5: timing v5 and takes-v5 (script v7.5)")
    ap.add_argument("--out", default=str(SCRATCH))
    ap.add_argument("--timing")
    ap.add_argument("--takes")
    ap.add_argument("--record")
    a = ap.parse_args(argv)
    V = a.version
    a.timing = a.timing or str(EARTH / f"timing/timing-v{V}.json")
    a.takes = a.takes or str(EARTH / f"voice/takes-20261217/takes-v{V}.json")
    a.record = a.record or str(HERE / f"narration-master-v{V}.json")
    t0 = time.time()
    timing = json.loads(Path(a.timing).read_bytes())
    takes_doc = json.loads(Path(a.takes).read_bytes())
    selected = takes_doc["selected"]
    takes_dir = Path(a.takes).parent
    master, recs = place(timing, takes_dir, selected)
    t_place = time.time() - t0
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    wav = out / f"narration-master-v{V}.wav"
    write_wav24(wav, master)
    t_write = time.time() - t0 - t_place
    back = read_wav24(wav)
    n = len(back)
    frames = n * int(timing["fps"]) / SR
    lags = lag_check(back, recs)
    peak = float(np.max(np.abs(back)))
    clipped = int(np.sum(np.abs(back) >= 0.9999))
    t_m = time.time()
    m = mix.measure(wav)
    t_measure = time.time() - t_m
    # digital zero: runs of exact zeros over 50 ms
    z = (back == 0)
    runs, longest, cur = 0, 0, 0
    d = np.diff(np.concatenate([[0], z.astype(np.int8), [0]]))
    st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
    longest = int((en - st).max()) if len(st) else 0
    quiet = float(20 * np.log10(max(1e-9, np.sqrt(np.mean(back[:int(0.01 * SR)] ** 2)))))
    rec_takes = [{k: v for k, v in q.items() if k != "_x"} | {"lag_check": next(l for l in lags if l["id"] == q["id"])} for q in recs]
    worst_lag = max(abs(l["best_lag_ms"]) for l in lags)
    checks = {
        "length_samples": n, "length_s": round(n / SR, 6), "length_frames_at_24": round(frames, 4), "master_frames_timing": timing["totals"]["master_frames"],
        "length_within_one_frame": bool(abs(frames - timing["totals"]["master_frames"]) <= 1.0),
        "worst_passage_start_error_ms": worst_lag, "starts_within_10_ms": bool(worst_lag <= 10.0),
        "samples_at_or_above_0.9999_fs": clipped, "no_clipped_sample": clipped == 0, "sample_peak_dbfs": round(20 * np.log10(peak), 2),
        "digital_zero_longest_run_ms": round(longest * 1000 / SR, 2), "no_digital_zero_over_50_ms": bool(longest * 1000 / SR <= 50.0),
        "integrated_lufs": m["lufs"], "true_peak_dbtp": m["true_peak"], "loudness_range_lu": m["lra"],
    }
    doc = {"schema": "earth-stops.narration-master/1", "file": f"narration-master-v{V}.wav (private media, outside git)",
           "sha256": sha(wav), "bytes": wav.stat().st_size, "sample_rate_hz": SR, "bit_depth": 24, "channels": 1,
           "timing_file": f"timing/timing-v{V}.json", "timing_sha256": hashlib.sha256(Path(a.timing).read_bytes()).hexdigest(),
           "takes_file": f"voice/takes-20261217/takes-v{V}.json", "takes_sha256": hashlib.sha256(Path(a.takes).read_bytes()).hexdigest(),
           "script": builtin_script(timing), "method": __doc__.split("\n\n")[1].strip() if False else
           f"decode each selected mp3 once to 48 kHz float; set at timing-v{V} start_ms (tail_trim_ms cut as timing did); room tone (skill retime.room_tone) "
           "in every other span; 5 ms (at most half the take's own edge silence) equal-power edge crossfades; 24-bit mono wav; narration not normalised",
           "takes": rec_takes, "checks": checks,
           "wall_s": {"decode_and_place": round(t_place, 1), "write": round(t_write, 1), "measure": round(t_measure, 1), "total": round(time.time() - t0, 1)},
           "not_shown": "the generator's own word times are the placement basis (not an independent hearing); a listening verdict (X-C5) is the owner's"}
    Path(a.record).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"sha256": doc["sha256"], **checks, "wall_s": doc["wall_s"]}, indent=1))
    ok = all(checks[k] for k in ("length_within_one_frame", "starts_within_10_ms", "no_clipped_sample", "no_digital_zero_over_50_ms"))
    return 0 if ok else 1


def builtin_script(timing):
    return {"words": timing["words"]["count"], "passages": len(timing["passages"])}


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
