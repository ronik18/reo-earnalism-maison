"""Audition AD insert proofs. No job submission, title writes, mix replacement or adoption.

python3 audition.py <private input folder> A | ffplay -nodisp -autoexit -f s16le -ar 48000 -ch_layout mono -i pipe:0
Choices: A, B, baseA, baseB. Folder supplies the two pinned pickups and, if absent
from the title, the original hash-matched scene05-join-u6-008.wav. The U6 file may instead be passed as the last argument. Use check for
an offline integrity test. Never redirect the private audio into the repository.
"""

from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys
import numpy as np


def require(value):
    if not value:
        raise ValueError("Source, shape, protected audio or audition hash mismatch")


job = Path(__file__).resolve().parent
title = job.parents[1]
proof = json.loads((job / "splice-proof.json").read_bytes())
if len(sys.argv) not in (3, 4) or sys.argv[2] not in {
    "A",
    "B",
    "baseA",
    "baseB",
    "check",
}:
    raise SystemExit("Pass the private input folder and A, B, baseA, baseB or check")
inbox = Path(sys.argv[1])
verified = proof["pickups"]


def sha(b):
    return hashlib.sha256(b).hexdigest()


rate = 48000


def N(sec):
    return round(sec * rate)


def read(p, h):
    require(hashlib.sha256(p.read_bytes()).hexdigest() == h)
    return np.frombuffer(
        sp.check_output(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-xerror",
                "-threads",
                "1",
                "-i",
                str(p),
                "-map",
                "0:a:0",
                "-ac",
                "1",
                "-ar",
                "48000",
                "-f",
                "f32le",
                "-",
            ]
        ),
        "<f4",
    ).astype("float64")


src = []


def unit(s, k):
    path = title / f"film/film-01/voice/f01s{s:03}.scene-voice.json"
    row = json.loads(path.read_bytes())["units"][k - 1]
    name = f"f01s{s:03}-{k:03}"
    require(row["unit_key"] == name)
    file = title / "narration" / row["source_job_id"] / (name + ".wav")
    if (s, k) == (5, 8) and not file.exists():
        file = (
            Path(sys.argv[3])
            if len(sys.argv) == 4
            else inbox / "scene05-join-u6-008.wav"
        )
    src.append([name, row["source_job_id"], row["wav_sha256"]])
    return read(file, row["wav_sha256"])


def pickup(i):
    n, h, b = verified[i]
    require((inbox / n).stat().st_size == b)
    return read(inbox / n, h)


def db(x):
    return float(10 * np.log10(max(1e-20, np.mean(x**2))))


def pcm(x):
    require(np.isfinite(x).all() and max(abs(x)) < 1)
    return np.rint(x * 32768).clip(-32768, 32767).astype("<i2").tobytes()


def id_(x):
    return dict(
        samples=len(x),
        sha256=sha(pcm(x)),
        seconds=len(x) / rate,
        peak=round(float(np.max(abs(x))), 6),
    )


def blend(a, b, n):
    u = np.linspace(0, 1, n)
    w = 0.5 - 0.5 * np.cos(np.pi * u)
    return a * (1 - w) + b * w


observed = []


def quiet_cut(x, start, end):
    n = N(0.012)
    a = N(start)
    b = N(end)
    floor = db(x[a - n : b])
    peak = float(np.max(np.abs(x[a - n : b])))
    require(floor < -48 and peak < 0.007)
    observed.append((a, b, n, floor, peak))
    return np.r_[x[: a - n], blend(x[a - n : a], x[b - n : b], n), x[b:]]


pre = unit(5, 6)
a = unit(5, 7)
b = unit(5, 8)
aa = pickup(0)
require(len(a) == 699601 and len(b) == 434112 and len(aa) == 706560)
require(db(b[N(1.13) : N(1.65)]) < -45 and db(b[N(0.22) : N(0.88)]) > -41)
# Preserve preceding breath gap and following pause. Keep 24 ms of pickup lead.
k = N(1.12)
fade = N(0.002)
x = aa[N(0.095) :] * 10 ** (-0.6 / 20)
x[: N(0.005)] *= np.sin(np.linspace(0, np.pi / 2, N(0.005))) ** 2
x[-fade:] = blend(x[-fade:], b[k : k + fade], fade)
one = np.r_[pre, a[: N(0.270)], x, b[k + fade :]]
orig1 = np.r_[pre, a, b]
tail = b[k + fade :]
require(
    np.array_equal(one[: len(pre)], pre) and np.array_equal(one[-len(tail) :], tail)
)
cut = unit(28, 3)
after = unit(28, 4)
bb = pickup(1)
require(len(cut) == N(18.426) and len(bb) == N(11.12))
start = N(8.906)
pad = N(1.345)
fit = len(cut) + pad
# Only reduce the two measured near-silent mid-pauses. No speech-rate change.
z = quiet_cut(bb, 6.24, 6.72)
z = quiet_cut(z, 1.24, 1.77)
z = z[N(0.1) :] * 10 ** (-0.3 / 20)
f = N(0.040)
require(db(cut[start : start + f]) < -48 and db(z[:f]) < -48)
z[:f] = blend(cut[start : start + f], z[:f], f)
z[-N(0.01) :] *= np.cos(np.linspace(0, np.pi / 2, N(0.01))) ** 2
left = fit - start - len(z)
require(left >= N(0.78))
two = np.r_[cut[:start], z, np.zeros(left), after]
orig2 = np.r_[cut, np.zeros(pad), after]
require(
    np.array_equal(two[:start], orig2[:start])
    and np.array_equal(two[fit:], orig2[fit:])
    and len(two) == len(orig2)
)
ranges = {"A": one, "B": two, "baseA": orig1, "baseB": orig2}

require(src == proof["sources"])
require({k: id_(x) for k, x in ranges.items()} == proof["cuts"])
if sys.argv[2] == "check":
    print(
        "Four private PCM hashes match. Manual review and source integration remain open."
    )
else:
    if sys.stdout.isatty():
        raise SystemExit("Pipe audio to an authorized private player")
    sys.stdout.buffer.write(pcm(ranges[sys.argv[2]]))
