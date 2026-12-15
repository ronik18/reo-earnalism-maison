"""A smooth score under the narration (Bharat Ch1 film 1, 12 Dec 2026: film-score heard "the score swells and drops in
283 short pauses between words" and "the score/ambience steps +8.3 dB across the scene join at 1215.6 s"; qc margin
failed in 23 of 26 scenes at 13.2-14.9 dB of voice over everything else).

Measured cause, not the duck (the duck held its full depth through every one of those pauses):
1. the scene master's peak limiter ran on the whole mix, so every loud syllable pulled the score and the ambience down
   with it (6-7 dB) and let them back up in the pause after it; the same limiter changed the voice over 65 ms around
   each peak, which every voice-fitted measure (qc margin, film-score's mix residual) counts as score;
2. the ACE-Step solo and phrase stems swell and fall by 5-10 dB within 100 ms (their own note shapes), so the bed
   rose in many short pauses under the speech.
The fix: the voice alone takes its peak control (a 4x oversampled clip of only the over-ceiling part, applied before
the bed is added), and the score is levelled while it sits under speech (`level_bed`)."""
import wave

import numpy as np

from eav import cue, film_quality, qc

SR = cue.SR


def _wav(path, x):
    x = np.asarray(x, np.float32)
    st = np.stack([x, x], axis=1) if x.ndim == 1 else x
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype("<i2").tobytes())


def _t(s):
    return np.arange(int(round(s * SR))) / SR


def _swelling(s, seed=5):
    """A stem whose level swells by about 9 dB for ~120 ms at irregular moments, as the ACE-Step solos do."""
    rng = np.random.default_rng(seed)
    t = _t(s)
    env = np.ones(len(t))
    for b in np.cumsum(rng.uniform(0.25, 0.6, 200)):
        if b >= s:
            break
        i, m = int(b * SR), int(0.12 * SR)
        env[i:i + m] += 1.8 * np.sin(np.linspace(0, np.pi, len(env[i:i + m])))
    return 0.12 * env * np.sin(2 * np.pi * 392 * t)


def _words(s, word=0.32, gap=0.09, start=0.85, end_pad=2.0, amp=0.2, peaks=False):
    """Narration: syllables `word` long separated by `gap` pauses (a stop's closure), silent lead-in and tail. With
    `peaks`, every syllable opens on a near full-scale click, as loud stressed syllables do."""
    t = _t(s)
    v = np.zeros(len(t))
    b = start
    while b + word < s - end_pad:
        i, j = int(b * SR), int((b + word) * SR)
        v[i:j] = amp * np.sin(2 * np.pi * 180 * t[:j - i]) * np.sin(np.linspace(0, np.pi, j - i)) ** 0.3
        if peaks:
            v[i + 400:i + 408] = 0.9 * np.sin(np.linspace(0, np.pi, 8))
        b += word + gap
    return v


def _stems(d, s, solo=None):
    d.mkdir(parents=True, exist_ok=True)
    t = _t(s)
    _wav(d / "drone.wav", 0.15 * np.sin(2 * np.pi * 146.83 * t))
    _wav(d / "solo.wav", _swelling(s) if solo is None else solo)
    _wav(d / "phrase.wav", 0.1 * np.sin(2 * np.pi * 293.66 * t))
    return {r: d / f"{r}.wav" for r in ("drone", "solo", "phrase")}


def _residual_power(mix_path, voice_path):
    """film-score's own reading of a mix: 16 kHz mono, the voice fitted with one lag and one gain, the rest is score."""
    narr, mix = film_quality._pcm(voice_path), film_quality._pcm(mix_path)
    n = min(len(narr), len(mix))
    narr, mix = narr[:n], mix[:n]
    lag, _ = film_quality.mix_lag(narr, mix)
    x, y = (narr[:n - lag], mix[lag:]) if lag >= 0 else (narr[-lag:], mix[:n + lag])
    m = min(len(x), len(y))
    x, y = x[:m], y[:m]
    g = float(np.dot(y, x) / np.dot(x, x))
    return film_quality._frame_power(y - g * x), film_quality._frame_power(x)


def test_level_bed_flattens_swells_under_speech_and_leaves_the_rest_alone():
    s = 12.0
    music = np.stack([_swelling(s)] * 2, axis=1)
    music[int(7.0 * SR):int(7.4 * SR)] = 0.0                  # the dramatic peak's silence stays exactly silent
    held = np.zeros(int(s * 100), bool)
    held[200:900] = True                                      # speech 2-9 s
    out = cue.level_bed(music, held)
    lvl = lambda x: film_quality._db(np.convolve(film_quality._frame_power(x.mean(axis=1)[::3]), np.ones(10) / 10, "same"))
    a, b = lvl(music), lvl(out)
    inner = slice(300, 650)                                   # well inside the speech, away from the silence
    assert np.std(b[inner]) < 0.35 * np.std(a[inner])         # the 100 ms swells are levelled
    assert np.array_equal(out[:int(1.0 * SR)], music[:int(1.0 * SR)])        # no speech: untouched
    assert np.array_equal(out[int(10.5 * SR):], music[int(10.5 * SR):])
    assert not np.any(out[int(7.0 * SR):int(7.4 * SR)])       # exact zeros stay zeros


def test_scene_mix_score_does_not_swell_in_the_short_pauses_between_words(tmp_path):
    s = 14.0
    stems = _stems(tmp_path / "stems", s)
    voice = tmp_path / "voice.wav"
    _wav(voice, _words(s))
    out = tmp_path / "scene.mix.wav"
    cue.scene_mix(voice, [0.0, 4.0, 8.0], 12.5, stems, [], [], out, s)
    music_p, narr_p = _residual_power(out, voice)
    assert film_quality.pumping_events(music_p, narr_p) == []


def test_loud_syllables_take_their_peak_control_on_the_voice_alone(tmp_path):
    """The score must not dip under each loud syllable and recover after it (the whole-mix limiter's pumping), and the
    voice must stay the voice: qc's voice-over-everything-else margin holds."""
    s = 14.0
    stems = _stems(tmp_path / "stems", s, solo=0.12 * np.sin(2 * np.pi * 392 * _t(s)))   # a steady score
    voice = tmp_path / "voice.wav"
    _wav(voice, _words(s, amp=0.12, peaks=True))
    out = tmp_path / "scene.mix.wav"
    r = cue.scene_mix(voice, [0.0, 4.0, 8.0], 12.5, stems, [], [], out, s)
    assert r["peak_limited_db"] > 3.0, r                      # the clicks really needed taming
    assert abs(r["lufs"] + 16) <= 1.0 and r["true_peak"] <= cue.TRUE_PEAK_MAX, r
    assert qc.residual_margin(out, voice) >= qc.RESIDUAL_MARGIN_MIN
    music_p, narr_p = _residual_power(out, voice)
    voiced = film_quality._db(narr_p) > film_quality.VOICED_DB
    lv = film_quality._db(music_p[200:1100][voiced[200:1100]])
    assert np.percentile(lv, 90) - np.percentile(lv, 10) < 8.0      # no deep dips with every syllable


def test_voice_peaks_touch_only_the_over_ceiling_moments():
    rng = np.random.default_rng(2)
    s = 6.0
    v = 0.05 * rng.standard_normal(int(s * SR))
    v[int(2.0 * SR):int(2.0 * SR) + 30] = 0.9                 # one tall peak
    bed = np.zeros((len(v), 2))
    out, cut = cue.voice_peaks(v, bed, -16.0)
    assert cut > 0.0
    far = np.r_[0:int(1.9 * SR), int(2.1 * SR):len(v)]
    assert np.max(np.abs(out[far] - v[far])) < 1e-3           # the rest of the voice is the voice
    quiet = 0.01 * rng.standard_normal(int(s * SR))
    same, none = cue.voice_peaks(quiet, bed, -16.0)
    assert none == 0.0 and np.array_equal(same, quiet)
