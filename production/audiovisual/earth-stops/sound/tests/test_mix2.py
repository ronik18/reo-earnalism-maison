"""Synthetic controls for arrange_mix2.py: the margin arithmetic, the gap geometry and slew, the notch and the 25 Hz high-pass on a synthetic tone,
the tail fade, the continuation of a stem. numpy and ffmpeg only; no stem, no narration."""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import arrange_mix2 as m2  # noqa: E402

SR = m2.SR
RNG = np.random.default_rng(7)


def test_offsets_stay_inside_the_band():
    L = np.array([0.0, -5.0, -10.0])
    assert np.allclose(m2.offset_for_level(L), [14.5, 16.0, 17.5])
    assert np.allclose(m2.gap_level_for_level(L), [-22.0, -24.0, -26.0])
    assert m2.offset_for_level(np.array([5.0, -30.0])).tolist() == [14.5, 17.5]            # clipped to the plan's range


def test_gaps_of_0_8_s_or_more_only():
    ws = [1.0, 2.0, 3.5, 4.0]
    we = [1.5, 3.0, 3.8, 4.5]
    gaps = m2.find_gaps(ws, we, 10.0)
    got = {(round(a, 2), round(b, 2)) for a, b in gaps}
    assert got == {(0.0, 1.0), (4.5, 10.0)}                          # 0.5 and 0.2 are short; the opening and the close count


def test_gap_geometry_ramps_and_finish_before_the_next_word():
    for length in (0.8, 1.0, 1.5, 2.0, 3.0, 9.0):
        a, b = 10.0, 10.0 + length
        u0, u1, d0, d1 = m2.gap_geometry(a, b)
        assert 0.4 - 1e-9 <= u1 - u0 <= 0.8 + 1e-9
        assert 0.3 - 1e-9 <= d1 - d0 <= 0.5 + 1e-9
        assert abs((b - d1) - 0.05) < 1e-9                              # the down ramp ends 0.05 s before the next word
        assert u0 >= a + 0.03 - 1e-9 and u1 <= d0 + 1e-9               # up ends before down starts
    # a 0.8 s gap: 0.03 + 0.4 up, 0.3 down, 0.05 before the word: the plateau is 0.02 s, which is all a gap this short has
    u0, u1, d0, d1 = m2.gap_geometry(0.0, 0.8)
    assert d0 - u1 >= 0.0


def test_ramps_never_step_over_one_db_in_50_ms():
    nf = 400
    g = m2.gap_geometry(8.0, 11.0)
    y = m2.trapezoid(nf, 0, g)
    bump = y * (m2.RAMP_DB_S * 0.4)                                     # the largest rise a 0.4 s ramp may carry at the ramp rate
    assert np.abs(np.diff(bump)).max() <= 1.0 - 0.2 + 1e-6            # leaves 0.2 dB per 50 ms for the follower (4 dB/s)
    assert m2.FOLLOW_DB_S * 0.05 + m2.RAMP_DB_S * 0.05 < 1.0
    x = np.zeros(nf)
    x[100:] = 30.0
    lim = m2.slew_limit(x, 0.97)
    assert np.abs(np.diff(lim)).max() <= 0.97 + 1e-9


def test_margin_guard_lowers_a_bed_that_is_too_loud_and_not_one_that_is_fine():
    nf = 600
    S_n = np.full(nf, -14.0)
    S_n[:m2.WIN - 1] = np.nan
    speech = np.zeros(nf, bool)
    speech[m2.WIN - 1:] = True
    Pm = np.full(nf, 10 ** ((-30.0 + 0.691) / 10))                      # music at about -30 LUFS at unit gain
    Pfx = np.zeros(nf)
    # wanted bed 10 LU under the narration: under 12.9, so the guard must lower it to 12.9
    g, M, info = m2.solve_gain(np.full(nf, -24.0), Pm, Pfx, S_n, speech, 12.9)
    ST = m2.st_series(Pm * 10 ** (g / 10) + Pfx)
    assert np.nanmin((S_n - ST)[m2.WIN - 1:]) >= 12.9 - 0.1
    # wanted bed 16 LU under: untouched
    g2, M2, info2 = m2.solve_gain(np.full(nf, -30.0), Pm, Pfx, S_n, speech, 12.9)
    assert info2["guard_db_max"] == 0.0
    assert abs(float(np.median(g2)) - 0.0) < 0.3                       # -30 wanted, -30 present: no gain


def test_effects_that_alone_break_the_margin_are_counted_not_chased():
    nf = 400
    S_n = np.full(nf, -14.0)
    S_n[:m2.WIN - 1] = np.nan
    speech = np.zeros(nf, bool)
    speech[m2.WIN - 1:] = True
    Pm = np.full(nf, 10 ** ((-40.0 + 0.691) / 10))
    Pfx = np.full(nf, 10 ** ((-24.0 + 0.691) / 10))                    # the effects alone are 10 LU under
    g, M, info = m2.solve_gain(np.full(nf, -40.0), Pm, Pfx, S_n, speech, 12.9)
    assert info["guard_db_max"] == 0.0 and info["passes"][-1]["windows_below_effects_limited"] > 0


def _tone_in_noise(line_hz, level_db, seconds=24):
    n = SR * seconds
    t = np.arange(n) / SR
    noise = RNG.standard_normal(n) * 0.02
    x = noise + 10 ** (level_db / 20) * np.sin(2 * np.pi * line_hz * t)
    return np.stack([x, x], axis=1).astype(np.float32)


def test_notch_takes_a_synthetic_line_down_and_leaves_the_neighbours():
    x = _tone_in_noise(m2.LINE_HZ * 2, -64.0)                          # a line about 14 dB over its neighbours, like the measured ones
    before, pk, _ = m2.line_over_neighbours_db(x.mean(axis=1), m2.LINE_HZ * 2)
    assert 10.0 <= before <= 20.0 and abs(pk - m2.LINE_HZ * 2) < 0.4
    y = m2.notch(x, pk, 40.0)
    after = m2.line_over_neighbours_db(y.mean(axis=1), m2.LINE_HZ * 2)[0]
    assert after <= 3.0
    # a 150 Hz tone a few octaves of Q away is not touched (within 0.3 dB)
    z = _tone_in_noise(150.0, -40.0)
    w = m2.notch(z, pk, 40.0)
    d = 10 * np.log10(np.mean(w[SR:-SR] ** 2) / np.mean(z[SR:-SR] ** 2))
    assert abs(d) < 0.3


def test_25_hz_highpass_removes_a_15_hz_tone_and_leaves_100_hz():
    t = np.arange(SR * 12) / SR
    for hz, lo, hi in ((15.0, -30.0, -8.0), (100.0, -0.3, 0.3)):
        x = np.stack([np.sin(2 * np.pi * hz * t)] * 2, axis=1).astype(np.float32)
        y = m2.highpass(x, 25.0)
        d = 10 * np.log10(np.mean(y[SR * 2:-SR] ** 2) / np.mean(x[SR * 2:-SR] ** 2))
        assert (d <= -8.0) if hz == 15.0 else (lo <= d <= hi), (hz, d)   # a 2-pole high-pass at 25 Hz is about -10 dB at 15 Hz


def test_tail_fade_ends_on_exactly_zero_and_takes_one_second():
    x = np.ones((SR * 5, 2), np.float32) * 0.5
    y = m2.tail_fade(x, SR, 1.0)
    assert float(np.abs(y[-1]).max()) == 0.0
    assert np.allclose(y[:-SR], 0.5)
    env = y[-SR:, 0]
    assert np.all(np.diff(env) <= 1e-7) and env[0] > 0.499
    assert 0.24 < float(env[SR // 2]) < 0.26                           # raised cosine: half way at half the time
    assert float(np.abs(x[-1]).max()) == 0.5                           # the input is untouched


def test_extension_is_as_long_as_asked_and_continuous_at_the_join():
    n = SR * 40
    t = np.arange(n) / SR
    x = np.stack([np.sin(2 * np.pi * 220 * t) * 0.3, np.sin(2 * np.pi * 220 * t) * 0.3], axis=1).astype(np.float32)
    x[int(30 * SR):] = 0.0                                              # the stem ends early, as the generated one does
    J, P, meas = m2.pick_join(x[:, 0], SR, 20.0, 28.0, 2.0, 10.0, 1.5)
    y = m2.extend_stem(x, SR, J, P, 1.5, 36.0)
    assert len(y) == int(36.0 * SR)
    assert np.abs(y[int(30.5 * SR):, 0]).max() > 0.2                    # music where the original is silent
    d = np.abs(np.diff(y[:, 0])).max()
    assert d < 0.2                                                      # no click: a 220 Hz tone at 0.3 steps at most about 0.03 a sample
    assert abs(meas["level_step_db"]) < 1.0 and meas["chroma_correlation"] > 0.8
