"""Speech-ducked score mastering (ffmpeg subprocess + numpy envelope)."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from . import retime

RATE = 48000
TRUE_PEAK_LIMIT = -2.0   # loudnorm ceiling: AAC encoding adds to the peaks, so this keeps the encoded film under the -1.0 dBTP gate; # calibration: references/calibration/provenance.json "mix.TRUE_PEAK_LIMIT"
SCORE_GAIN_DB = -12.0    # score sits this far under speech before ducking
CROSSFADE_S = 1.0


def _run(args, **kw):
    return subprocess.run(["ffmpeg", "-y", "-hide_banner", *args], check=True,
                          capture_output=True, text=kw.pop("text", True), **kw)


def loudnorm_stats(stderr: str) -> dict:
    """Parse the print_format=json block emitted by ffmpeg's loudnorm filter on stderr.

    Locates the last "[Parsed_loudnorm" marker, then the first "{" after it, and decodes one
    JSON object, ignoring any trailing text (ffmpeg 8 appends an output summary)."""
    i = stderr.rfind("[Parsed_loudnorm")
    j = stderr.find("{", i) if i >= 0 else -1
    if j < 0:
        raise ValueError("no loudnorm JSON block found in ffmpeg stderr")
    try:
        return json.JSONDecoder().raw_decode(stderr[j:])[0]
    except json.JSONDecodeError as e:
        raise ValueError(f"unparseable loudnorm JSON block: {e}") from e


def measure(path) -> dict:
    """Integrated loudness and true peak via ebur128."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
                        "ebur128=peak=true", "-f", "null", "-"],
                       check=True, capture_output=True, text=True)
    summary = r.stderr.rsplit("Summary:", 1)[-1]
    lufs = re.search(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", summary)
    peak = re.search(r"True peak:\s+Peak:\s+(-?[\d.]+|-inf)\s+dBFS", summary)
    if not lufs or not peak:
        raise RuntimeError("could not parse ebur128 output")
    lra = re.search(r"LRA:\s+(-?[\d.]+)\s+LU", summary)
    return {"lufs": float(lufs.group(1)), "true_peak": float(peak.group(1)),
            "lra": float(lra.group(1)) if lra else None}


FRAME = RATE // 100          # 10 ms analysis frames
CHUNK_FRAMES = 3000          # 30 s of audio per chunk (stereo float32 ~ 11 MB)


def _stream(path, chunk_samples: int):
    """Yield (n, 2) float32 chunks decoded by ffmpeg; memory stays bounded."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
                          "-ac", "2", "-ar", str(RATE), "-"],
                         stdout=subprocess.PIPE)
    try:
        while True:
            buf = p.stdout.read(chunk_samples * 8)
            if not buf:
                break
            yield np.frombuffer(buf, dtype=np.float32).reshape(-1, 2)
    finally:
        p.stdout.close()
        if p.wait() != 0:
            raise RuntimeError(f"ffmpeg failed decoding {path}")


def _writer(path):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE),
                             "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", str(path)],
                            stdin=subprocess.PIPE)


def _close(w):
    w.stdin.close()
    if w.wait() != 0:
        raise RuntimeError("ffmpeg failed writing audio")


def _frame_gain_db(speech: Path, duck_db: float) -> np.ndarray:
    """Per-10ms-frame gain in dB (0 in pauses, -duck_db while speech plays), float32."""
    levels = []
    for chunk in _stream(speech, CHUNK_FRAMES * FRAME):
        frames = len(chunk) // FRAME
        if frames:
            x = np.abs(chunk[:frames * FRAME]).max(axis=1).reshape(frames, FRAME)
            levels.append(np.sqrt((x * x).mean(axis=1)))
    rms = np.concatenate(levels) if levels else np.zeros(0, dtype=np.float32)
    active = (rms > 10 ** (-50 / 20)).astype(np.float32)
    # close (dilate 300 ms, erode 150 ms): bridges gaps under 300 ms, holds 150 ms
    dil = np.convolve(active, np.ones(30, dtype=np.float32), mode="same") > 0
    held = np.convolve(dil.astype(np.float32), np.ones(15, dtype=np.float32),
                       mode="same") >= 15
    held = held | (active > 0)
    target = np.where(held, -duck_db, 0.0).astype(np.float32)
    k = 15  # 150 ms ramps
    pad = np.pad(target, (k // 2, k - k // 2 - 1), mode="edge")
    smooth = np.convolve(pad, np.ones(k, dtype=np.float32) / k, mode="valid")
    smooth = np.where(held, np.minimum(smooth, target), smooth)
    return smooth.astype(np.float32)


def _gain_for(start: int, n: int, frame_db: np.ndarray) -> np.ndarray:
    """Linear float32 gain for samples [start, start+n), interpolated from frame gains.

    The sample index and frame centres are float64: float32 holds integers exactly only up to
    2**24 (~350 s at 48 kHz), past which np.arange(start, ..., dtype=float32) stops advancing and
    a whole 30 s chunk took the gain of its first sample (un-ducked spans in a long film)."""
    # calibration: references/calibration/provenance.json "mix._gain_for"
    if not len(frame_db):
        return np.ones(n, dtype=np.float32)
    centers = np.arange(len(frame_db), dtype=np.float64) * FRAME + FRAME / 2
    idx = np.arange(start, start + n, dtype=np.float64)
    db = np.interp(idx, centers, frame_db).astype(np.float32)
    return (10 ** (db / 20)).astype(np.float32)


def duck_and_master(speech: Path, score: Path, out: Path, target_lufs: float,
                    duck_db=19) -> dict:
    if not 18 <= duck_db <= 20:
        raise ValueError("duck_db must be within 18-20 dB")
    speech, score, out = Path(speech), Path(score), Path(out)
    frame_db = _frame_gain_db(speech, duck_db)
    score_gain = np.float32(10 ** (SCORE_GAIN_DB / 20))
    chunk = CHUNK_FRAMES * FRAME
    stem = out.with_name(out.stem + ".score-ducked.wav")

    def pad(a, n):
        return a if a is None else np.pad(a, ((0, n - len(a)), (0, 0)))

    with tempfile.TemporaryDirectory() as td:
        pre = Path(td) / "pre.wav"
        w_stem, w_pre = _writer(stem), _writer(pre)
        try:
            gs, gc, pos = _stream(speech, chunk), _stream(score, chunk), 0
            while True:
                a, b = next(gs, None), next(gc, None)
                if a is None and b is None:
                    break
                n = max(len(a) if a is not None else 0, len(b) if b is not None else 0)
                a = np.zeros((n, 2), np.float32) if a is None else pad(a, n)
                b = np.zeros((n, 2), np.float32) if b is None else pad(b, n)
                b = b * score_gain * _gain_for(pos, n, frame_db)[:, None]
                w_stem.stdin.write(b.astype(np.float32).tobytes())
                w_pre.stdin.write((a + b).astype(np.float32).tobytes())
                pos += n
        finally:
            _close(w_stem)
            _close(w_pre)
        res = _loudnorm_gated(pre, out, target_lufs)
    res.update({"score_stem": str(stem), "duck_db": duck_db, "target_lufs": target_lufs})
    return res


def _loudnorm_gated(pre: Path, out: Path, target_lufs: float, tp: float = TRUE_PEAK_LIMIT,
                    tp_max: float = -1.0, channels: int = 2) -> dict:
    """Two-pass linear loudnorm to target_lufs; raises ValueError unless the result meets
    target +-1 LU and true peak <= tp_max (-1.0 dBTP by default)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(pre), "-af",
                        f"loudnorm=I={target_lufs}:TP={tp}:LRA=11:print_format=json",
                        "-f", "null", "-"], check=True, capture_output=True, text=True)
    stats = loudnorm_stats(r.stderr)
    if any(str(stats[k]).strip("-+").lower() in ("inf", "nan") for k in ("input_i", "input_tp")):
        raise ValueError("master misses gate: input is silent or unmeasurable")
    f = (f"loudnorm=I={target_lufs}:TP={tp}:LRA=11:"
         f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
         f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
         f"offset={stats['target_offset']}:linear=true")
    _run(["-i", str(pre), "-af", f, "-ar", str(RATE), "-ac", str(channels),
          "-c:a", "pcm_s16le", str(out)])
    res = measure(out)
    if res["true_peak"] > tp_max or abs(res["lufs"] - target_lufs) > 1:
        raise ValueError(f"master misses gate: {res} (target {target_lufs} LUFS, TP <= {tp_max})")
    return res


def _limit_peaks_for_linear_gain(pre: Path, target_lufs: float, tp_ceiling: float, margin_db: float = 0.5) -> float:
    """A narration whose peaks sit high for its loudness cannot reach target_lufs by one linear gain under tp_ceiling;
    ffmpeg's two-pass loudnorm then leaves linear mode and its dynamic mode can undershoot (an English edition, 12 Dec
    2026: a chapter at -19.4 LUFS against -18 +-1). A brief peak limiter takes only the overshoot off `pre`, in place,
    so the loudnorm that follows is one linear gain. Returns the dB the loudest peak was reduced by (0.0 when nothing
    was needed); speech loudness moves by well under 0.1 dB because only the few samples over the ceiling are touched.
    The film route does the same in cue._limit_peaks_for_one_gain."""
    m = measure(pre)
    if m["lufs"] == float("-inf") or m["true_peak"] == float("-inf"):
        return 0.0
    first, limit_db = m["true_peak"], None
    for _ in range(3):   # the limiter holds sample peaks; an inter-sample overshoot gets one more, lower pass
        ceiling = tp_ceiling - margin_db - (target_lufs - m["lufs"])   # dBFS the peaks may reach before the gain
        over = m["true_peak"] - ceiling
        if over <= 0:
            break
        limit_db = (ceiling if limit_db is None else limit_db) - (0.0 if limit_db is None else over)
        lim = max(0.0625, min(1.0, 10 ** (limit_db / 20)))
        tmp = pre.with_name(pre.stem + "-limited.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pre), "-af",
                        f"alimiter=limit={lim:.5f}:attack=5:release=60:level=disabled", "-c:a", "pcm_f32le",
                        str(tmp)], check=True)
        tmp.replace(pre)
        m = measure(pre)
    return float(max(0.0, first - m["true_peak"]))


def linear_gain_gated(pre: Path, out: Path, target_lufs: float, tp_max: float = -1.0, channels: int = 2) -> dict:
    """One measured gain to target_lufs, with the same gate as _loudnorm_gated (target +-1 LU, true peak <= tp_max).
    Two-pass loudnorm with linear=true promises this, but ffmpeg (6.1) leaves linear mode for its dynamic compressor
    whenever the measured LRA is over its LRA target (11 LU), whatever the peaks, so a scene that runs from a hush to full
    voice came back compressed and its music margin unverifiable. The true-peak ceiling is the caller's to meet before
    this (cue._limit_peaks_for_one_gain); the gate refuses it otherwise."""
    m = measure(pre)
    if m["lufs"] == float("-inf") or m["true_peak"] == float("-inf"):
        raise ValueError("master misses gate: input is silent or unmeasurable")
    _run(["-i", str(pre), "-af", f"volume={target_lufs - m['lufs']:.4f}dB", "-ar", str(RATE), "-ac", str(channels),
          "-c:a", "pcm_s16le", str(out)])
    res = measure(out)
    if res["true_peak"] > tp_max or abs(res["lufs"] - target_lufs) > 1:
        raise ValueError(f"master misses gate: {res} (target {target_lufs} LUFS, TP <= {tp_max})")
    return res


def master(speech: Path, out: Path, target_lufs: float) -> dict:
    """Narration-only master with the same gate as duck_and_master (no score)."""
    res = _loudnorm_gated(Path(speech), Path(out), target_lufs)
    res["target_lufs"] = target_lufs
    return res


def arrange_cues(cues: list, boundaries_s: list, total_s: float, out: Path):
    """Place cue i at boundaries_s[i], crossfading into the next; loop short cues."""
    if not cues or len(cues) != len(boundaries_s):
        raise ValueError("cues and boundaries_s must be non-empty and the same length")
    b = [float(x) for x in boundaries_s]
    if b[0] < 0 or any(y <= x for x, y in zip(b, b[1:])) or b[-1] >= total_s:
        raise ValueError("boundaries must be increasing, >= 0 and before total_s")
    args, parts, labels = [], [], []
    for i, cue in enumerate(cues):
        end = b[i + 1] if i + 1 < len(b) else total_s
        xf = min(CROSSFADE_S, (end - b[i]) / 2)
        last = i == len(cues) - 1
        length = end - b[i] + (0 if last else xf)
        args += ["-stream_loop", "-1", "-i", str(cue)]
        f = (f"[{i}:a]aformat=sample_rates={RATE}:channel_layouts=stereo,"
             f"atrim=0:{length:.3f},asetpts=PTS-STARTPTS")
        if i > 0:
            f += f",afade=t=in:d={min(CROSSFADE_S, (b[i] - b[i - 1]) / 2):.3f}"
        if not last:
            f += f",afade=t=out:st={length - xf:.3f}:d={xf:.3f}"
        f += f",adelay={int(round(b[i] * 1000))}:all=1[a{i}]"
        parts.append(f)
        labels.append(f"[a{i}]")
    parts.append("".join(labels) + f"amix=inputs={len(cues)}:normalize=0:duration=longest,"
                 f"apad=whole_dur={total_s:.3f},atrim=0:{total_s:.3f}[o]")
    _run([*args, "-filter_complex", ";".join(parts), "-map", "[o]", "-ar", str(RATE),
          "-ac", "2", "-c:a", "pcm_s16le", str(out)])
    return Path(out)


# ---- audiobook master (Listen, spec section 9) -------------------------------------------------
AUDIOBOOK_LUFS = -18.0          # +-1 LU
AUDIOBOOK_TP_MAX = -2.0         # dBTP, measured on the encoded file
AUDIOBOOK_PRE_TP = -3.0         # loudnorm ceiling before the lossy encode (mp3 overshoots a little)
MASTER_PASSES = 6               # encode passes of the audiobook master (each re-encoded from the PCM)
MASTER_DIP_PASSES = 3           # passes that may dip the voice where the encode overshoots the true-peak ceiling
MASTER_DIP_MAX_SHARE = 0.01     # dips may touch at most this share of the 10 ms frames (more is a limiter's job)
MASTER_DIP_SPREAD = 2           # frames either side of an overshooting 10 ms frame that dip with it
MASTER_GUARD_LU = 0.1           # the trim keeps this far inside -18 +-1 LUFS
MASTER_TP_GUARD = 0.1           # and this far under the -2 dBTP ceiling
LRA_LU = (4.0, 8.0)             # loudness range gate on the encoded file
AUDIOBOOK_KBPS = 64             # mono, encoded once from PCM
BED_UNDER_VOICE_LU = 24.0       # an unducked bed sits at least this far under the voice
BED_DUCK_DB, BED_ATTACK_S, BED_HOLD_S, BED_RELEASE_S = 6.0, 0.05, 2.0, 1.5
BED_FADE_IN_S = 0.5
BED_ACTIVE_DB = -50.0           # voice frames above this duck the bed (room tone is far below)
OPEN_LEAD_S, OPEN_GAP_S, BODY_LEAD_S = 1.0, 0.8, 1.5   # room tone before/between title+author, before the body
CLOSE_GAP_S, TAIL_S, PART_TAIL_S = 3.0, 1.5, 0.5       # room tone before the closing word, after it (book end), after a part
INTRO_BED_AFTER_S, PART_BED_AFTER_S, OUTRO_BED_BEFORE_S = 4.0, 6.0, 2.0
# The outro bed is the bed played from its head, OUTRO_BED_BEFORE_S before the closing word: the opening motif returns
# quietly under the closing word, a deliberate bookend of the opening (root, 2 Dec 2026), not a replay defect.


def _bed_gain_db(active: np.ndarray, frame_s: float = 0.01) -> np.ndarray:
    """Per-frame bed gain: ducks BED_DUCK_DB within BED_ATTACK_S of speech, holds BED_HOLD_S after it, then
    recovers linearly over BED_RELEASE_S. The hold bridges every pause up to 2.0 s (the longest sentence,
    turn and heading-after pauses), so the bed does not move at all in them."""
    attack = BED_DUCK_DB / (BED_ATTACK_S / frame_s)
    release = BED_DUCK_DB / (BED_RELEASE_S / frame_s)
    hold, g, quiet = int(BED_HOLD_S / frame_s), 0.0, 10 ** 9
    out = np.empty(len(active), np.float32)
    for i, a in enumerate(active):
        if a:
            quiet, g = 0, max(g - attack, -BED_DUCK_DB)
        else:
            quiet += 1
            if quiet > hold:
                g = min(g + release, 0.0)
        out[i] = g
    return out


def _bed_window(bed: Path, n: int, fade_out_s: float) -> np.ndarray:
    """n mono samples of the bed (looped when short), faded in over BED_FADE_IN_S and out over the release."""
    y = retime.read(bed)
    if not len(y):
        raise ValueError(f"empty score bed {bed}")
    y = np.tile(y, n // len(y) + 1)[:n].astype(np.float32)
    fi, fo = min(int(BED_FADE_IN_S * RATE), n // 2), min(int(fade_out_s * RATE), n // 2)
    y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    if fo:
        y[n - fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    return y


def _lufs(y: np.ndarray, td: Path, name: str) -> float:
    path = Path(td) / name
    retime.write(path, y)
    return measure(path)["lufs"]


def _mono_writer(path):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1",
                             "-i", "-", str(path)], stdin=subprocess.PIPE)


MASTER_CHUNK = 10 * RATE  # samples per step of the audiobook master (a multiple of the 10 ms frame)


def _mono_chunks(path):
    """MASTER_CHUNK float32 mono chunks of path, decoded as mono. Reading channel 0 of ffmpeg's -ac 2 upmix put a mono
    file 3 dB low (the upmix spreads a centre channel at -3 dB): the master's first encode pass measured -21.4 LUFS
    for a -18.0 LUFS voice (an English edition, 12 Dec 2026), and the title, author and closing frames, read at their
    true level by retime.read, sat 3 dB louder against the body than their files are."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"],
                         stdout=subprocess.PIPE)
    try:
        while True:
            buf = p.stdout.read(MASTER_CHUNK * 4)
            if not buf:
                break
            yield np.frombuffer(buf[:len(buf) // 4 * 4], dtype=np.float32).copy()
    finally:
        p.stdout.close()
        if p.wait() != 0:
            raise RuntimeError(f"ffmpeg failed decoding {path}")


def _encode_overshoots(encoded: Path, ceiling_db: float) -> dict:
    """{10 ms frame index: dB over ceiling_db} for each frame of the decoded encode whose 4x-oversampled peak (the
    true-peak measure's oversampling) is over ceiling_db. Streamed, so memory does not grow with the part."""
    thr, frame4 = 10 ** (ceiling_db / 20), FRAME * 4
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(encoded), "-af", f"aresample={RATE * 4}", "-f", "f32le",
                          "-ac", "1", "-"], stdout=subprocess.PIPE)
    over, base, rest = {}, 0, np.zeros(0, np.float32)
    try:
        while True:
            buf = p.stdout.read(MASTER_CHUNK * 4 * 4)
            if not buf:
                break
            y = np.concatenate([rest, np.frombuffer(buf[:len(buf) // 4 * 4], dtype=np.float32)])
            k = len(y) // frame4
            peaks = np.abs(y[:k * frame4]).reshape(k, frame4).max(axis=1)
            for i in np.flatnonzero(peaks > thr):
                over[base + int(i)] = float(20 * np.log10(peaks[i] / thr))
            rest, base = y[k * frame4:], base + k
        if len(rest) and np.abs(rest).max() > thr:
            over[base] = float(20 * np.log10(np.abs(rest).max() / thr))
    finally:
        p.stdout.close()
        if p.wait() != 0:
            raise RuntimeError(f"ffmpeg failed decoding {encoded}")
    return over


def _dip_voice(voice: Path, over: dict) -> float:
    """Lower the voice, in place, by each overshoot (plus MASTER_TP_GUARD) over its frame and MASTER_DIP_SPREAD
    frames either side, ramped linearly between 10 ms frame centres (_gain_for): only the few syllables the encoder
    pushed over the ceiling move, so the loudness and its range stay. Returns the deepest dip in dB."""
    n = max(over) + MASTER_DIP_SPREAD + 2
    dip = np.zeros(n, np.float32)
    for f, db in over.items():
        lo, hi = max(0, f - MASTER_DIP_SPREAD), f + MASTER_DIP_SPREAD + 1
        dip[lo:hi] = np.minimum(dip[lo:hi], -(db + MASTER_TP_GUARD))
    tmp, pos = voice.with_name(voice.stem + "-dip.wav"), 0
    w = _mono_writer(tmp)
    try:
        for c in _mono_chunks(voice):
            g = _gain_for(pos, len(c), dip) if pos < n * FRAME else np.ones(len(c), np.float32)
            w.stdin.write((c * g).astype(np.float32).tobytes())
            pos += len(c)
    finally:
        _close(w)
    tmp.replace(voice)
    return float(-dip.min())


def _encode_trim(res: dict, target_lufs: float = AUDIOBOOK_LUFS, tp_max: float = AUDIOBOOK_TP_MAX):
    """The dB to add to the master's gain after an encode measured `res` ({"lufs", "true_peak"}): toward
    target_lufs, never past what the true peak allows (MASTER_TP_GUARD under tp_max), and kept MASTER_GUARD_LU
    inside target +-1 LU. None when the true peak needs the loudness below that window: a gain cannot fix it,
    the peaks must come down."""
    lo = target_lufs - 1 + MASTER_GUARD_LU - res["lufs"]
    hi = target_lufs + 1 - MASTER_GUARD_LU - res["lufs"]
    room = tp_max - MASTER_TP_GUARD - res["true_peak"]
    step = min(target_lufs - res["lufs"], room)
    if step < lo:
        return None
    return min(step, hi)


def _quiet_seed(path) -> np.ndarray:
    """The take's quietest 0.25 s (on a 50 ms grid), found chunk by chunk, level-matched as room_tone does."""
    hop, k = int(0.05 * RATE), 5
    best, best_e = None, None
    for c in _mono_chunks(path):
        if len(c) < hop * k:
            c = np.pad(c, (0, hop * k - len(c)))
        nb = len(c) // hop
        blocks = np.square(c[:nb * hop].reshape(nb, hop), dtype=np.float32).sum(axis=1, dtype=np.float64)
        win = np.convolve(blocks, np.ones(k), mode="valid")
        i = int(np.argmin(win))
        if best_e is None or win[i] < best_e:
            best_e, best = win[i], c[i * hop:i * hop + hop * k].copy()
    return retime._tone_seed(best if best is not None else np.zeros(hop * k, np.float32))


class _Chain:
    """Writes pieces one after another to a mono sink with 40 ms equal-power joins, holding back only
    the last join-length of samples; add() returns where the piece starts."""

    def __init__(self, writer):
        self.w, self.xf, self.tail, self.written = writer, int(retime.XF_S * RATE), None, 0

    def _emit(self, a):
        self.w.stdin.write(np.ascontiguousarray(a, dtype=np.float32).tobytes())
        self.written += len(a)

    def add(self, chunks) -> int:
        start, cur, pending = self.written, np.zeros(0, np.float32), self.tail is not None
        for c in chunks:
            cur = np.concatenate([cur, np.asarray(c, np.float32)])
            if pending and len(cur) >= self.xf:
                cur = np.concatenate([retime._crossfade(self.tail, cur[:self.xf], self.xf), cur[self.xf:]])
                pending = False
            if not pending and len(cur) > self.xf:
                self._emit(cur[:-self.xf])
                cur = cur[-self.xf:]
        if pending:
            cur = retime._crossfade(self.tail, cur, self.xf)
        self.tail = cur
        return start

    def finish(self) -> int:
        if self.tail is not None and len(self.tail):
            self._emit(self.tail)
        self.tail = None
        return self.written


class _LoopBed:
    """The continuous bed under the voice (owner Q1 = b, 30 Nov 2026), made on demand: samples [lo, hi) of a window
    that starts at sample a0 and is n samples long, read from the bed's sample `start` on (the master's own sample
    a0 when the bed goes on from the intro/part bed, so the opening is never played twice), faded in and out, at
    `gain`. master_audiobook never lets it wrap (a bed too short is refused). Nothing the length of the chapter is ever held in memory (only the bed itself)."""

    def __init__(self, y, a0: int, n: int, gain: float, fade_in_s: float, fade_out_s: float, start: int = 0):
        self.y, self.a0, self.n, self.gain, self.start = y, a0, n, np.float32(gain), start
        self.fi, self.fo = min(int(fade_in_s * RATE), n // 2), min(int(fade_out_s * RATE), n // 2)

    def slice(self, lo: int, hi: int):
        """(offset into [lo, hi), samples) of the part of the window inside it, or None."""
        a, b = max(lo, self.a0), min(hi, self.a0 + self.n)
        if b <= a:
            return None
        i = np.arange(a - self.a0, b - self.a0)
        x = self.y[(i + self.start) % len(self.y)] * self.gain
        if self.fi and i[0] < self.fi:
            x = x * np.minimum(i / self.fi, 1.0).astype(np.float32)
        if self.fo and i[-1] >= self.n - self.fo:
            x = x * np.minimum((self.n - i) / self.fo, 1.0).astype(np.float32)
        return a - lo, x.astype(np.float32)


def _looped_lufs(bed: Path, seconds: float) -> float:
    """Integrated loudness of `bed` looped to `seconds` (ffmpeg streams it: no array of that length is built)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-stream_loop", "-1", "-i", str(bed),
                        "-t", f"{seconds:.3f}", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       check=True, capture_output=True, text=True)
    m = re.search(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", r.stderr.rsplit("Summary:", 1)[-1])
    if not m or m.group(1) == "-inf":
        raise ValueError(f"empty score bed {bed}")
    return float(m.group(1))


def master_audiobook(narration: Path, cues: dict, out: Path) -> dict:
    """The audiobook master of one part: mono 64 kbps MP3 encoded once from PCM at -18 LUFS +-1, true peak
    <= -2 dBTP and LRA 4-8 LU, all measured on the encoded file (ValueError when a gate is missed).

    narration is the part's narration track (mono WAV). cues, all optional:
      opening   [title.wav, author.wav]  spoken before the body (room tone between)
      closing   the closing word's WAV: CLOSE_GAP_S of room tone, the word, then TAIL_S of room tone
      intro / part / outro   score bed WAVs: music at the opening, at the part start, at the closing
      under     a score bed WAV that plays quietly THROUGHOUT the narration (owner Q1 = b, 30 Nov 2026), looped to
                fit, from the first spoken word of the body to its end: never under the title or author, and
                handed over to the intro/part/outro beds where they overlap.
                With an intro or part bed it CONTINUES that bed (the same file, from where the intro window ends, never
                from its first sample again: the opening chord plays once), so it must be at least intro window +
                narration long (a shorter bed is refused naming that length). The outro bed is the one deliberate
                return: a quiet BOOKEND, the bed's head again under the closing word (see OUTRO_BED_BEFORE_S)
    Beds are loudness-matched BED_UNDER_VOICE_LU under the voice, ducked BED_DUCK_DB under speech with a
    BED_RELEASE_S release. Everything runs in 10 s chunks, so memory does not grow with the part's length.
    Returns the measured numbers, where the narration starts in the master (voice_offset_s, to be added to
    every narration timestamp) and the bed stem (<out>.bed.wav)."""
    from .film import disclosure_metadata   # the AI disclosure, in the MP3's ID3 tags (R9, 28 Nov 2026)
    narration, out, cues = Path(narration), Path(out), dict(cues or {})
    seed = _quiet_seed(narration)
    tone = lambda seconds: _loop_tone(seed, seconds)
    opening = [Path(p) for p in cues.get("opening") or []]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        pre, voice = td / "pre.wav", td / "voice.wav"
        w = _mono_writer(pre)
        try:
            chain = _Chain(w)
            if opening:
                chain.add([tone(OPEN_LEAD_S)])
                for p in opening:
                    chain.add([retime.read(p)])
                    chain.add([tone(OPEN_GAP_S)])
                chain.add([tone(BODY_LEAD_S - OPEN_GAP_S)])
            elif cues.get("part") or cues.get("intro"):
                chain.add([tone(BODY_LEAD_S)])
            voice_start = chain.add(_mono_chunks(narration))
            voice_end = chain.written + (len(chain.tail) if chain.tail is not None else 0)
            closing_start = None
            if cues.get("closing"):
                chain.add([tone(CLOSE_GAP_S)])
                closing_start = chain.add([retime.read(Path(cues["closing"]))])
                chain.add([tone(TAIL_S)])
            else:
                chain.add([tone(PART_TAIL_S)])
            total = chain.finish()
        finally:
            _close(w)
        limited_db = _limit_peaks_for_linear_gain(pre, AUDIOBOOK_LUFS, AUDIOBOOK_PRE_TP)
        _loudnorm_gated(pre, voice, AUDIOBOOK_LUFS, tp=AUDIOBOOK_PRE_TP, tp_max=AUDIOBOOK_TP_MAX, channels=1)
        voice_lufs = measure(voice)["lufs"]
        frame = RATE // 100
        levels = []
        for c in _mono_chunks(voice):
            k = len(c) // frame
            levels.append(np.sqrt((c[:k * frame].reshape(k, frame) ** 2).mean(axis=1)) if k else np.zeros(0))
        rms = np.concatenate(levels) if levels else np.zeros(0)
        frame_db = _bed_gain_db(rms > 10 ** (BED_ACTIVE_DB / 20))
        n = total
        windows = []  # (start sample, bed samples): only short head and tail windows are ever held in memory
        head = cues.get("intro") or cues.get("part")
        spans = []
        if head:
            spans.append((head, 0, voice_start + int((INTRO_BED_AFTER_S if cues.get("intro") else PART_BED_AFTER_S) * RATE)))
        if cues.get("outro") and closing_start is not None:
            spans.append((cues["outro"], max(closing_start - int(OUTRO_BED_BEFORE_S * RATE), voice_end), n))
        nominal = []
        head_end = outro_a = None   # where the head bed ends / the outro bed starts (the under bed hands over)
        for path, a, b in spans:
            b = min(b, n)
            if b - a < 3 * RATE:
                continue
            head_end, outro_a = (b, outro_a) if a == 0 else (head_end, a)
            win = _bed_window(path, b - a, BED_RELEASE_S)
            win *= np.float32(10 ** ((voice_lufs - BED_UNDER_VOICE_LU - _lufs(win, td, "bed.wav")) / 20))
            nominal.append(_lufs(win, td, "bednom.wav"))
            windows.append((a, win))
        lazy, under_span = [], None
        if cues.get("under"):
            a = voice_start if head_end is None else max(voice_start, head_end - int(BED_RELEASE_S * RATE))
            b = voice_end if outro_a is None else outro_a + int(BED_FADE_IN_S * RATE)   # hand over to the outro bed
            if b - a >= 3 * RATE:
                y = retime.read(Path(cues["under"]))
                if not len(y):
                    raise ValueError(f"empty score bed {cues['under']}")
                # With an intro/part bed the under bed CONTINUES it (bed sample = master sample: the opening chord
                # plays once, never again at the narration), so it must reach the end of the span; without one it
                # starts at its own sample 0 where the narration starts. A bed that is too short would loop with a
                # hard seam: refused, never crossfaded (root, 1 Dec 2026).
                cont = head_end is not None
                need = b if cont else b - a
                if len(y) < need:
                    if cont:
                        raise ValueError(
                            f"score bed {Path(cues['under']).name} is {len(y) / RATE:.1f} s: with the opening bed it "
                            f"continues from, it must be at least {need / RATE:.1f} s (the {head_end / RATE:.1f} s "
                            f"intro window + {(need - head_end) / RATE:.1f} s of narration after it); give this "
                            "chapter a score at least that long")
                    raise ValueError(
                        f"score bed {Path(cues['under']).name} is {len(y) / RATE:.1f} s, shorter than the "
                        f"{(b - a) / RATE:.1f} s of narration it runs under: it would loop with a hard seam; "
                        "give this chapter a score at least that long")
                level = _looped_lufs(Path(cues["under"]), (b - a) / RATE)
                lazy.append(_LoopBed(y, a, b - a, 10 ** ((voice_lufs - BED_UNDER_VOICE_LU - level) / 20),
                                     BED_RELEASE_S if head_end is not None and a < head_end else BED_FADE_IN_S,
                                     BED_FADE_IN_S if outro_a is not None else BED_RELEASE_S,
                                     start=a if cont else 0))
                nominal.append(voice_lufs - BED_UNDER_VOICE_LU)
                under_span = (a, b)
        bed_under = round(voice_lufs - max(nominal), 2) if nominal else None
        if nominal and bed_under < BED_UNDER_VOICE_LU - 0.05:
            raise ValueError(f"master misses gate: bed only {bed_under} LU under the voice")

        def mix_pass(gain_db, mixed, stem):
            g = np.float32(10 ** (gain_db / 20))
            wm, ws, pos = _mono_writer(mixed), _mono_writer(stem), 0
            try:
                for c in _mono_chunks(voice):
                    c = c[:max(0, n - pos)]
                    b = np.zeros(len(c), np.float32)
                    for a0, win in windows:
                        lo, hi = max(a0, pos), min(a0 + len(win), pos + len(c))
                        if hi > lo:
                            b[lo - pos:hi - pos] += win[lo - a0:hi - a0]
                    for lb in lazy:
                        got = lb.slice(pos, pos + len(c))
                        if got is not None:
                            b[got[0]:got[0] + len(got[1])] += got[1]
                    b *= _gain_for(pos, len(c), frame_db)
                    wm.stdin.write(np.clip((c + b) * g, -1.0, 1.0).astype(np.float32).tobytes())
                    ws.stdin.write((b * g).astype(np.float32).tobytes())
                    pos += len(c)
            finally:
                _close(wm)
                _close(ws)

        gain_db, res, overshoot, dips, dip_db, dipped = 0.0, {}, None, 0, 0.0, set()
        stem = out.with_name(out.stem + ".bed.wav")
        mixed = td / "mixed.wav"
        n_frames = max(1, total // FRAME)
        for _ in range(MASTER_PASSES):
            # A lossy encode lifts the true peak over the PCM's (64 kbps mp3: from nothing to 2 dB, chaotically, on a
            # few syllables; an English edition, 12 Dec 2026: 2.1 dB). Where the decoded encode is over the ceiling, dip the
            # voice by the measured overshoot at those 10 ms frames only, and re-encode from the PCM; a loudness off
            # target is trimmed inside -18 +-1 LUFS. No limiter runs here, so the loudness range stays.
            mix_pass(gain_db, mixed, stem)
            _run(["-i", str(mixed), "-ac", "1", "-ar", str(RATE), "-c:a", "libmp3lame",
                  "-b:a", f"{AUDIOBOOK_KBPS}k", *disclosure_metadata(), str(out)])
            res = measure(out)
            if res["true_peak"] <= AUDIOBOOK_TP_MAX and abs(res["lufs"] - AUDIOBOOK_LUFS) <= 1:
                break
            if res["true_peak"] > AUDIOBOOK_TP_MAX:
                if overshoot is None:   # what the encode added over this pass's PCM, measured
                    overshoot = res["true_peak"] - measure(mixed)["true_peak"]
                over = _encode_overshoots(out, AUDIOBOOK_TP_MAX - MASTER_TP_GUARD)
                if over and dips < MASTER_DIP_PASSES and len(over) <= MASTER_DIP_MAX_SHARE * n_frames:
                    dip_db = max(dip_db, _dip_voice(voice, over))   # voice.wav runs on the master's own timeline
                    dipped |= set(over)
                    dips += 1
                    continue
            step = _encode_trim(res)
            if step is None:
                break
            gain_db += step
        if res["true_peak"] > AUDIOBOOK_TP_MAX or abs(res["lufs"] - AUDIOBOOK_LUFS) > 1:
            raise ValueError(f"master misses gate: {res} (target {AUDIOBOOK_LUFS} LUFS, TP <= {AUDIOBOOK_TP_MAX})")
        if res["lra"] is None or not LRA_LU[0] <= res["lra"] <= LRA_LU[1]:
            raise ValueError(f"master misses gate: LRA {res['lra']} LU outside {LRA_LU[0]}-{LRA_LU[1]} LU")
    res.update({"voice_lufs": round(voice_lufs + gain_db, 2), "bed_under_voice_lu": bed_under,
                "peak_limited_db": round(limited_db, 2),
                "encode_overshoot_db": None if overshoot is None else round(overshoot, 2),
                "encode_dip_passes": dips, "encode_dip_max_db": round(dip_db, 2), "encode_dip_frames": len(dipped),
                "duck_db": BED_DUCK_DB, "release_s": BED_RELEASE_S, "bed_stem": str(stem),
                "voice_offset_s": round(voice_start / RATE, 3),
                "bed_throughout": under_span is not None,
                "under_bed_s": None if under_span is None else [round(under_span[0] / RATE, 3),
                                                                round(under_span[1] / RATE, 3)],
                "closing_start_s": None if closing_start is None else round(closing_start / RATE, 3),
                "duration_s": round(total / RATE, 3), "encoder": f"libmp3lame {AUDIOBOOK_KBPS} kbps CBR mono"})
    return res


def _loop_tone(seed: np.ndarray, seconds: float) -> np.ndarray:
    return retime._loop(seed, int(round(seconds * RATE)))
