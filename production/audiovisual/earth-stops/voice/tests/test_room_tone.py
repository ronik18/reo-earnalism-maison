"""The filled gaps of the narration master must not repeat (audio review of 22 December 2026, section 3).

No media is needed: the take here is made of noise at the level the real takes' silences have, with one small bump in it,
which is what the old fill picked up and played 4.6 times a second."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

VOICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(VOICE.parents[3] / "skills/earnalism-audiovisual/software"))
from eav import retime  # noqa: E402

spec = importlib.util.spec_from_file_location("earth_room_tone", VOICE / "room_tone.py")
rt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rt)
LIMIT = 0.5


def take():
    rng = np.random.default_rng(7)
    speech = rng.standard_normal(2 * rt.SR) * 0.06
    quiet = np.convolve(rng.standard_normal(rt.SR + 7), np.ones(8) / 8, "valid")
    quiet *= 10 ** ((-85 - rt.rms_db(quiet)) / 20)
    return np.concatenate([speech, quiet, speech]).astype(np.float32)


@pytest.mark.parametrize("seconds", [1.0, 1.5, 10.0])
def test_a_filled_gap_does_not_repeat(seconds):
    got, lag = rt.repetition(rt.Tone().fill(take(), int(seconds * rt.SR)))
    assert got < LIMIT, f"repeats every {lag:.3f} s ({got:.2f})"


@pytest.mark.parametrize("seconds", [1.0, 1.5, 10.0])
def test_the_measure_catches_the_old_loop(seconds):
    got, lag = rt.repetition(retime.room_tone(take(), int(seconds * rt.SR)))
    assert got > 0.9
    assert abs(lag / 0.22 - round(lag / 0.22)) < 0.01      # the 0.25 s seed less its 30 ms crossfade, or a multiple


def test_the_fill_has_the_level_of_the_takes_own_silence():
    assert rt.rms_db(rt.Tone().fill(take(), 2 * rt.SR)) == pytest.approx(-85, abs=1.0)


def test_two_gaps_differ_and_a_seed_reproduces_them():
    a, b = rt.Tone(1), rt.Tone(1)
    x = take()
    first, second = a.fill(x, rt.SR), a.fill(x, rt.SR)
    assert not np.array_equal(first, second)
    assert np.array_equal(first, b.fill(x, rt.SR)) and np.array_equal(second, b.fill(x, rt.SR))


def test_a_take_without_silence_still_gets_a_quiet_fill():
    loud = np.random.default_rng(3).standard_normal(rt.SR).astype(np.float32) * 0.1
    assert rt.rms_db(rt.Tone().fill(loud, rt.SR)) == pytest.approx(rt.FALLBACK_DB, abs=0.5)


def test_the_end_fades_to_silence_and_nothing_before_it_changes():
    m = rt.Tone().fill(take(), 5 * rt.SR)
    y = rt.fade_out(m, rt.SR)
    end = rt.SR + int(1.5 * rt.SR)
    assert np.array_equal(y[:rt.SR], m[:rt.SR])
    assert np.all(y[end:] == 0) and np.any(y[end - 4800:end] != 0)
    parts = [rt.rms_db(y[a:a + 14400]) for a in range(rt.SR, end, 14400)]
    assert parts == sorted(parts, reverse=True)
