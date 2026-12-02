"""voicecheck for ElevenLabs takes (2 Dec 2026 ruling, design §9 intent).

The Parler limits (pitch 1.5 st, brightness 2 dB, join 1.5 LU, jumps 1.5x ...) are Parler's: ElevenLabs v3 emotion tags
move pitch and brightness on purpose. For `engine="elevenlabs"` only what no listener forgives blocks (a wrong voice,
clipping, a dropout, truncation, corrupt or silent audio, a duration far from the characters'); everything else is a
FLAG with a timestamp (`flags`: [{code, t_s, value}]) for the owner's listen. The default engine keeps Parler's limits
exactly (tests/test_voicecheck.py)."""
import numpy as np
import pytest

from eav import retime, voicecheck
from eav.retime import SR

EL = "elevenlabs"


def _voice(contour_st, amp=0.3):
    f = 180.0 * 2 ** (np.asarray(contour_st) / 12)
    return (amp * np.sin(2 * np.pi * np.cumsum(f) / SR)).astype(np.float32)


def _floor(n, seed=1):
    return (np.random.default_rng(seed).standard_normal(n) * 10 ** (-62 / 20)).astype(np.float32)


def _take(offset_st=0.0, n=4, burst=2.4, gap=0.4, amp=0.3, fade=True):
    """Expressive 'speech': vibrato bursts `offset_st` semitones about 180 Hz, room-tone gaps, a faded end."""
    t = np.arange(int(burst * SR)) / SR
    parts = []
    for i in range(n):
        b = _voice(offset_st + 4.0 * np.sin(2 * np.pi * t / 1.5), amp)
        ramp = np.linspace(0, 1, int(0.03 * SR)).astype(np.float32)
        b[:len(ramp)] *= ramp
        b[-len(ramp):] *= ramp[::-1]
        parts += [b, _floor(int(gap * SR), i)]
    y = np.concatenate(parts)
    if fade:
        y[-int(0.5 * SR):] *= np.linspace(1, 0, int(0.5 * SR)).astype(np.float32)
        y[-int(0.1 * SR):] = _floor(int(0.1 * SR), 9)
    return y


def _write(path, y):
    retime.write(path, y)
    return path


@pytest.fixture
def ref(tmp_path):
    """The voice's profile, measured from an unmarked take (as the importer measures it from the voice's takes)."""
    p = _write(tmp_path / "ref.wav", _take())
    return voicecheck.profile([p]), len(_take()) / SR


def _check(tmp_path, y, prof, expected, name="t.wav", **kw):
    return voicecheck.check(_write(tmp_path / name, y), expected, prof, engine=EL, **kw)


def test_strong_emotion_tag_is_a_flag_not_a_block(tmp_path, ref):
    """3 st above the voice's usual register (a [excited] line): Parler's 1.5 st limit fails it, ElevenLabs flags it."""
    prof, dur = ref
    y = _take(3.0)
    p = _write(tmp_path / "emo.wav", y)
    assert "pitch_median" in voicecheck.check(p, dur, prof)["failures"]     # Parler: unchanged, still a redo
    r = voicecheck.check(p, dur, prof, engine=EL)
    assert r["failures"] == [] and r["pass"] is not False
    flags = [f for f in r["flags"] if f["code"] == "pitch_median"]
    assert len(flags) == 1 and set(flags[0]) == {"code", "t_s", "value"}
    assert 2.5 < flags[0]["value"] < 3.5 and 0 <= flags[0]["t_s"] <= len(y) / SR


def test_brightness_and_jump_and_join_are_flags_with_a_timestamp(tmp_path, ref):
    prof, dur = ref
    p = _write(tmp_path / "t.wav", _take())
    m = voicecheck.measure(p)
    prof = {**prof, "brightness_db": m["brightness_db"] - 5.0, "jump_rate": 0.0}   # 5 dB brighter than the voice's usual
    prev = _write(tmp_path / "prev.wav", _take(amp=0.03))                           # the take before is 20 dB quieter
    r = voicecheck.check(p, dur, prof, prev, engine=EL)
    assert r["failures"] == [], r
    by = {f["code"]: f for f in r["flags"]}
    assert 4.0 < by["brightness"]["value"] < 6.0 and 0 <= by["brightness"]["t_s"] <= dur
    assert abs(by["join"]["value"]) > voicecheck.LIMITS["join_lu"] and by["join"]["t_s"] == 0.0
    assert all(set(f) == {"code", "t_s", "value"} for f in r["flags"])
    # Parler: the same take with the same profile fails brightness and join, as before
    rp = voicecheck.check(p, dur, prof, prev)
    assert {"brightness", "join"} <= set(rp["failures"]) and "flags" not in rp


def test_jump_flag_is_timed_and_never_blocks(tmp_path, ref, monkeypatch):
    prof, dur = ref
    p = _write(tmp_path / "t.wav", _take())
    real = voicecheck.measure

    def fake(path, detail=False):
        m = real(path, detail)
        m["jump_rate"] = 0.9
        if detail:
            m["_series"]["jumps_s"] = [1.25, 3.5]
        return m
    monkeypatch.setattr(voicecheck, "measure", fake)
    r = voicecheck.check(p, dur, {**prof, "jump_rate": 0.1}, engine=EL)
    assert r["failures"] == []
    f = next(f for f in r["flags"] if f["code"] == "jumps")
    assert f["t_s"] == 1.25 and f["value"] == pytest.approx(0.9)


def test_clean_take_has_no_flags(tmp_path, ref):
    prof, dur = ref
    r = _check(tmp_path, _take(), prof, dur)
    assert r["failures"] == [] and r["flags"] == []


def test_gross_pitch_outlier_blocks(tmp_path, ref):
    """A wrong voice (an octave-class miss), far above anything the 77 real takes do, is a redo."""
    prof, dur = ref
    y = _take(voicecheck.ELEVEN_LIMITS["pitch_gross_st"] + 1.5)
    r = _check(tmp_path, y, prof, len(y) / SR)
    assert r["failures"] == ["pitch_median"] and r["pass"] is False
    inside = _check(tmp_path, _take(voicecheck.ELEVEN_LIMITS["pitch_gross_st"] - 1.5), prof, dur)
    assert inside["failures"] == []


def test_dropout_blocks(tmp_path, ref):
    prof, dur = ref
    y = _take()
    k = len(y) // 2
    y[k:k + int(0.3 * SR)] = 0.0
    r = _check(tmp_path, y, prof, dur)
    assert "digital_zero" in r["failures"] and r["pass"] is False


def test_clipped_take_blocks(tmp_path, ref):
    prof, dur = ref
    r = _check(tmp_path, np.clip(_take(amp=0.9) * 3.0, -1.0, 1.0), prof, dur)
    assert "clipping" in r["failures"] and r["pass"] is False
    assert _check(tmp_path, _take(amp=0.9), prof, dur, name="ok.wav")["failures"] == []   # loud, not clipped


def test_truncated_take_blocks_on_duration(tmp_path, ref):
    prof, dur = ref
    y = _take()
    cut = y[:len(y) // 3]                                  # a third of what its characters need
    r = _check(tmp_path, cut, prof, dur)
    assert "duration" in r["failures"]


def test_duration_is_only_blocked_when_far_from_expected(tmp_path, ref):
    """Parler blocks 12 percent; ElevenLabs paces differently take to take (tag pauses): 30 percent is fine."""
    prof, dur = ref
    p = _write(tmp_path / "t.wav", _take())
    assert "duration" in voicecheck.check(p, dur * 0.7, prof)["failures"]
    assert "duration" not in voicecheck.check(p, dur * 0.7, prof, engine=EL)["failures"]
    assert "duration" not in voicecheck.check(p, dur / 0.8, prof, engine=EL)["failures"]
    assert "duration" in voicecheck.check(p, dur * 6, prof, engine=EL)["failures"]      # far too short for 6x the text
    assert "duration" in voicecheck.check(p, dur / 4, prof, engine=EL)["failures"]      # far too long for a quarter


def test_a_few_characters_with_a_long_tail_are_not_far(tmp_path, ref):
    """Real takes: 8 characters taking 2.4 s (3.5x its expected 0.7 s) is a short line's lead-in, not a runaway."""
    prof, _ = ref
    y = _take(n=1)
    r = _check(tmp_path, y, prof, len(y) / SR / 3.0)
    assert "duration" not in r["failures"]


def test_silent_take_blocks(tmp_path, ref):
    prof, dur = ref
    r = _check(tmp_path, _floor(int(dur * SR)), prof, dur)
    assert "silent" in r["failures"] and r["pass"] is False


def test_corrupt_audio_blocks_instead_of_crashing(tmp_path, ref):
    prof, dur = ref
    bad = tmp_path / "bad.mp3"
    bad.write_bytes(b"this is not audio at all")
    r = voicecheck.check(bad, dur, prof, engine=EL)
    assert r["failures"] == ["corrupt"] and r["pass"] is False


def test_unvoiced_loud_take_is_listened_to_not_blocked(tmp_path, ref):
    """A [whispers] line has no pitch to track: a flag the owner listens to, never a redo."""
    prof, dur = ref
    rng = np.random.default_rng(5)
    y = (rng.standard_normal(int(dur * SR)) * 0.05).astype(np.float32)
    r = _check(tmp_path, y, prof, dur)
    assert "pitch_median" not in r["failures"] and "silent" not in r["failures"]
    assert any(f["code"] == "pitch_median" and f["value"] is None for f in r["flags"])


def test_limits_are_the_documented_ones():
    L = voicecheck.ELEVEN_LIMITS
    assert L["pitch_gross_st"] > 4.5 and L["pitch_gross_st"] <= 12      # above every real take (max 4.45 st), under an octave
    assert voicecheck.LIMITS["pitch_median_st"] == 1.5 and voicecheck.LIMITS["brightness_db"] == 2.0   # Parler's, untouched
    assert voicecheck.LIMITS["join_lu"] == 1.5 and voicecheck.LIMITS["jump_ratio"] == 1.5
