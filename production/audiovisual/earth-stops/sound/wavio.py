"""Deterministic 24-bit PCM wav writer (standard library `wave`, no encoder tag, so the same samples give the same bytes)."""
import wave

import numpy as np


def write_wav24(path, x, sr=48000):
    """x: float array, shape (n,) mono or (n, 2) stereo, full scale = 1.0. Rounded to 24 bit, clipped at full scale."""
    x = np.asarray(x, dtype=np.float64)
    ch = 1 if x.ndim == 1 else x.shape[1]
    q = np.clip(np.rint(x * 8388608.0), -8388608, 8388607).astype("<i4").reshape(-1)
    b = q.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(3)
        w.setframerate(sr)
        w.writeframes(b)
