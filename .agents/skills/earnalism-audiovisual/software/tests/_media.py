"""Shared ffmpeg fixture helpers for mix/film tests."""
import functools
import platform
import subprocess
from pathlib import Path

import numpy as np
import pytest


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True)


def sine_wav(path: Path, seconds: float, freq=220, amp=0.3, rate=48000):
    ff("-f", "lavfi", "-i", f"aevalsrc={amp}*sin(2*PI*{freq}*t):s={rate}:d={seconds}",
       "-ac", "1", str(path))


def speech_gap_wav(path: Path, total: float, start: float, end: float):
    expr = f"0.3*sin(2*PI*220*t)*between(t\\,{start}\\,{end})"
    ff("-f", "lavfi", "-i", f"aevalsrc={expr}:s=48000:d={total}", "-ac", "1", str(path))


def noise_wav(path: Path, seconds: float, colour: str = "pink"):
    # A fixed seed: anoisesrc otherwise seeds from the clock, and pink noise's level over a short window
    # varies by about 1 dB from seed to seed (it made level-difference tests flaky).
    ff("-f", "lavfi", "-i", f"anoisesrc=d={seconds}:c={colour}:r=48000:a=0.3:seed=1", "-ac", "1", str(path))


def samples(path: Path) -> np.ndarray:
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
                          "-ac", "1", "-ar", "48000", "-"], check=True,
                         capture_output=True).stdout
    return np.frombuffer(out, dtype=np.float32)


def rms_db(x: np.ndarray) -> float:
    return 20 * np.log10(max(float(np.sqrt(np.mean(x ** 2))), 1e-9))


@functools.lru_cache(maxsize=None)
def toolchain_fingerprint() -> dict:
    """What the bytes of generated audio depend on: numpy, the ffmpeg build (its first version line) and Python
    major.minor. A byte pin of generated audio is recorded with this and applies only where it is equal."""
    first = subprocess.run(["ffmpeg", "-version"], check=True, capture_output=True,
                           text=True).stdout.splitlines()[0]
    return {"numpy": np.__version__, "ffmpeg": first,
            "python": ".".join(platform.python_version_tuple()[:2])}


def on_recorded_toolchain(recorded: dict) -> bool:
    """True when this run's toolchain is the one that recorded a pin. A pin of figures measured on generated media
    compares them exactly only then; on another build it compares the structure around them (and their determinism)."""
    return toolchain_fingerprint() == dict(recorded)


def skip_unless_recorded_toolchain(recorded: dict):
    """Skip (never silently pass) a byte pin of audio computed on another toolchain than the one that froze it."""
    now = toolchain_fingerprint()
    if now != recorded:
        pytest.skip(f"byte pin recorded on toolchain {recorded}; this run is on {now}: the audio bytes of another "
                    "numpy/ffmpeg build legitimately differ (determinism and structure are still asserted)")
