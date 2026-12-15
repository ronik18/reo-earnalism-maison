"""Instrumental bed for the brand trailer, composed from the cleared VCSL piano and harp one-shots (CC0-1.0).

An original, simple progression in D that changes chord on every shot cut, with short harp answers placed
in the gaps after each spoken line, ducked under the voice and resolving on the end card. Only the sample
library in skills/earnalism-video/software/assets/music/vcsl-piano-harp-v1 is used; no imported composition.
"""
import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np

RATE = 48000
NAMES = {"C": 0, "Csharp": 1, "D": 2, "Dsharp": 3, "E": 4, "F": 5, "Fsharp": 6, "G": 7, "Gsharp": 8,
         "A": 9, "Asharp": 10, "B": 11}

# (shot start s, chord midi notes, harp answer (time s, midi) or None)
PLAN = [
    (0.0, [38, 45, 52], (2.85, 62)),        # D add9: the tagline
    (4.0, [35, 42, 50, 57], (8.05, 69)),    # B minor 7
    (8.0, [43, 50, 54, 59], (13.6, 66)),    # G major 7: the classics
    (14.0, [45, 52, 57, 62], (17.1, 64)),   # A sus: free to read
    (19.0, [38, 45, 52, 57], (22.0, 69)),   # D add9: listen
    (24.0, [35, 42, 47, 54], (28.0, 66)),   # B minor: side by side
    (29.0, [43, 50, 57, 62], (33.45, 62)),  # G add9: learn
    (34.0, [45, 52, 55, 62], None),         # A7 sus colour: the library (voice runs to the cut)
    (38.0, [38, 45, 52, 57, 62], (41.25, 74)),  # D: resolution on the end card
]


def _read(path):
    with wave.open(str(path)) as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    dtype = {2: np.int16, 4: np.int32}[sw]
    a = np.frombuffer(raw, dtype=dtype).astype(np.float64) / float(np.iinfo(dtype).max)
    a = a.reshape(-1, ch)
    if ch == 1:
        a = np.repeat(a, 2, axis=1)
    if sr != RATE:
        x = np.arange(0, len(a), sr / RATE)
        a = np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in range(2)], axis=1)
    return a


def _midi(key: str) -> int:
    name, octave = key[:-1], int(key[-1])
    return 12 * (octave + 1) + NAMES[name]


class Bank:
    def __init__(self, root: Path):
        self.samples = {"piano": {}, "harp": {}}
        for f in sorted(root.glob("*.wav")):
            inst, key = f.stem.split("-", 1)
            a = _read(f)
            # VCSL one-shots are recorded at very different levels: normalise each to peak 1.
            self.samples[inst][_midi(key)] = a / (np.max(np.abs(a)) or 1.0)

    def note(self, inst, midi, seconds):
        base = min(self.samples[inst], key=lambda m: abs(m - midi))
        src = self.samples[inst][base]
        ratio = 2 ** ((midi - base) / 12)
        n = int(seconds * RATE)
        idx = np.arange(n) * ratio
        idx = idx[idx < len(src) - 1]
        out = np.stack([np.interp(idx, np.arange(len(src)), src[:, c]) for c in range(2)], axis=1)
        rel = min(len(out), int(1.6 * RATE))  # gentle release
        env = np.ones(len(out))
        env[-rel:] = np.cos(np.linspace(0, math.pi / 2, rel)) ** 2
        env[: int(0.012 * RATE)] = np.linspace(0, 1, int(0.012 * RATE))
        return out * env[:, None]


def _reverb(x, seconds=2.2, wet=0.28, seed=7):
    """A light hall: convolution with decaying stereo noise, so notes ring into one another."""
    rng = np.random.default_rng(seed)
    n = int(seconds * RATE)
    decay = np.exp(-6.9 * np.arange(n) / n)  # -60 dB over `seconds`
    out = x * (1 - wet)
    size = 1 << int(np.ceil(np.log2(len(x) + n)))
    for c in range(2):
        ir = rng.standard_normal(n) * decay
        ir[: int(0.02 * RATE)] = 0  # 20 ms pre-delay
        ir /= np.sqrt((ir ** 2).sum())
        y = np.fft.irfft(np.fft.rfft(x[:, c], size) * np.fft.rfft(ir, size), size)[: len(x)]
        out[:, c] += y * wet
    return out


def compose(narration_json: Path, voice_dir: Path, bank_root: Path, out: Path, seconds: float = 42.0):
    bank = Bank(bank_root)
    total = int(seconds * RATE)
    mix = np.zeros((total, 2))

    def place(sig, t, gain, pan=0.0):
        i = int(t * RATE)
        j = min(total, i + len(sig))
        if i >= total:
            return
        l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
        mix[i:j, 0] += sig[: j - i, 0] * gain * l * 1.41
        mix[i:j, 1] += sig[: j - i, 1] * gain * r * 1.41

    for k, (start, chord, harp) in enumerate(PLAN):
        end = PLAN[k + 1][0] if k + 1 < len(PLAN) else seconds
        span = end - start + 1.2
        for j, m in enumerate(chord):  # softly rolled chord
            place(bank.note("piano", m, span), start + 0.07 * j, 0.20 * (1 - 0.08 * j), pan=-0.15 + 0.08 * j)
        if end - start > 4.5:  # a quieter re-voicing halfway keeps long shots alive
            place(bank.note("piano", chord[-1] + 12, span / 2), start + (end - start) / 2, 0.08, pan=0.2)
        # A soft, slow arpeggio through the chord (one note about every 0.9 s) keeps the bed continuous
        # under the voice instead of a single strike that decays.
        tones = chord[1:] + [chord[1] + 12]
        t, step = start + 0.9, 0
        while t < end - 0.3:
            m = tones[step % len(tones)]
            place(bank.note("piano", m, 2.4), t, 0.075, pan=0.3 * (1 if step % 2 else -1))
            t, step = t + 0.9, step + 1
        if harp:
            t, m = harp
            place(bank.note("harp", m, 3.2), t, 0.16, pan=0.25)

    mix = _reverb(mix)

    # Duck under the voice: -6 dB while a line is spoken, with 250 ms ramps.
    spec = json.loads(Path(narration_json).read_text())
    gain = np.ones(total)
    ramp = int(0.25 * RATE)
    duck = 10 ** (-6 / 20)
    for n, line in enumerate(spec["lines"], 1):
        with wave.open(str(Path(voice_dir) / f"line-{n:02d}.wav")) as w:
            dur = w.getnframes() / w.getframerate()
        a, b = int(line["start_s"] * RATE), int((line["start_s"] + dur) * RATE)
        gain[a:b] = np.minimum(gain[a:b], duck)
        for i in range(ramp):
            f = duck + (1 - duck) * (i / ramp)
            if a - ramp + i >= 0:
                gain[a - ramp + i] = min(gain[a - ramp + i], 1 - (1 - duck) * (i / ramp))
            if b + i < total:
                gain[b + i] = min(gain[b + i], f)
    mix *= gain[:, None]
    # Fade in over 0.6 s and out over the last 1.5 s with the picture.
    fi, fo = int(0.6 * RATE), int(1.5 * RATE)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    peak = np.max(np.abs(mix)) or 1.0
    mix = mix / peak * 0.7
    pcm = (mix * 32767).astype(np.int16)
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    return out


def mix_with_voice(bed: Path, voice: Path, out: Path, bed_lufs: float = -27.0):
    """Bed levelled to bed_lufs under the voice track, then the whole mix to -14 LUFS / -1.5 dBTP."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(bed), "-i", str(voice), "-filter_complex",
                    f"[0:a]loudnorm=I={bed_lufs}:TP=-6:LRA=11,aresample=48000[b];"
                    "[1:a]aresample=48000[v];[b][v]amix=inputs=2:normalize=0,"
                    "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,apad=whole_dur=42,atrim=0:42[o]",
                    "-map", "[o]", "-c:a", "pcm_s16le", str(out)], check=True)
    return out
