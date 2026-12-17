"""Timing arithmetic and the envelope of arrange_mix.py (numpy only, no audio file, no ffmpeg)."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import arrange_mix as am  # noqa: E402

LV = {"1": -10.0, "2": -5.0, "3": 0.0}
SR = am.SR


def test_sample_index_is_round_half_up_and_exact_for_frames():
    assert am.s(0.0) == 0 and am.s(1.0) == 48000
    for frame in (0, 1, 251, 12738):
        assert am.s(frame / 24) == frame * 2000                                       # 24 fps divides 48 kHz: 2000 samples a frame
    assert am.s(1.5 / SR) == 2 and am.s(0.5 / SR) == 1                                # half rounds up


def test_looped_has_period_len_minus_crossfade_and_no_gap_or_click():
    xf = 100
    stem = np.arange(1000, dtype=np.float32)
    y = am.looped(stem, 0, 5000, xf)
    P = 900
    assert len(y) == 5000
    assert np.allclose(y[xf:P], stem[xf:P])                                        # first copy untouched past its own fade-in zone
    # the crossfade zone of copy 1: equal power mix of copy 0's tail and copy 1's head
    m = np.arange(xf)
    th = (np.pi / 2) * m / xf
    assert np.allclose(y[P:P + xf], stem[m] * np.sin(th) + stem[m + P] * np.cos(th), atol=1e-4)
    assert np.allclose(y[P + xf:2 * P], stem[xf:P])
    # a window that starts mid-stem is the same signal shifted
    z = am.looped(stem, 1234, 800, xf)
    assert np.allclose(z, am.looped(stem, 0, 5000, xf)[1234:2034])


def test_looped_equal_power_when_both_copies_equal():
    stem = np.ones(1000, np.float32)
    y = am.looped(stem, 0, 4000, 100)
    assert y.min() >= 0.99 and y.max() <= 1.42                                      # sin+cos peaks at sqrt(2) for fully correlated copies; never a hole


def test_looped_refuses_a_stem_too_short_to_loop():
    with pytest.raises(ValueError):
        am.looped(np.zeros(150, np.float32), 0, 1000, 100)


def test_assign_windows_takes_successive_windows_per_mood():
    cues = [("A", [("cold", 10.0, 70.0)]), ("B", [("cold", 80.0, 100.0)]), ("C", [("dry", 100.0, 110.0), ("cold", 110.0, 120.0)])]
    w = am.assign_windows(cues, {"cold": 120.0, "dry": 80.0}, 1.0)
    assert w["A"] == [("cold", 10.0, 70.0, 0.0)]
    assert w["B"][0][3] == 61.0                      # 60 s + 1 s crossfade
    assert w["C"][0][3] == 0.0 and w["C"][1][3] == 61.0 + 21.0   # dry starts at 0; cold continues after A and B


def test_level_breakpoints_steps_ramps_and_falling():
    ev = [{"level": "2", "from": 10.0}, {"level": "3", "from": 13.0}, {"level": "2", "from": 40.0}, {"level": "thinning to 0", "from": 50.0}]
    pts = am.level_breakpoints(ev, 10.0, 60.0, LV, -60.0, 1.5)
    t = [p[0] for p in pts]
    assert t == sorted(t) and pts[0] == (10.0, -5.0)
    db = am.envelope_db(pts, 10.0, 60.0, am.s(10.0), am.s(50.0))
    at = lambda x: db[am.s(x) - am.s(10.0)]
    assert at(12.99) == -5.0 and at(13.75) == pytest.approx(-2.5, abs=0.01) and at(14.6) == 0.0     # a 1.5 s ramp from the anchor
    assert at(45.0) == -5.0 and at(55.0) == pytest.approx(-32.5, abs=0.05) and at(59.99) == pytest.approx(-60.0, abs=0.1)
    fall = am.level_breakpoints([{"level": "2", "from": 0.0}, {"level": "falling to 1 (no anchor in v1)", "from": None}], 0.0, 20.0, LV, -60.0, 1.5)
    d2 = am.envelope_db(fall, 0.0, 20.0, 0, am.s(20.0))
    assert d2[0] == -5.0 and d2[am.s(10.0)] == pytest.approx(-7.5, abs=0.01) and d2[-1] == pytest.approx(-10.0, abs=0.01)


def test_level_breakpoints_refuses_an_unreadable_label():
    with pytest.raises(ValueError):
        am.level_breakpoints([{"level": "loud", "from": 0.0}], 0.0, 1.0, LV, -60.0, 1.5)


def test_floor_pull_is_full_inside_none_far_away_and_never_raises_a_low_level():
    db = np.full(am.s(10.0), -5.0)
    out = am.floor_pull(db, 0, [(4.0, 5.0)], -10.0, 0.4)
    assert out[am.s(4.5)] == -10.0 and out[am.s(3.0)] == -5.0 and out[am.s(6.0)] == -5.0
    assert out[am.s(3.8)] == pytest.approx(-7.5, abs=0.01)                          # halfway through the 0.4 s ramp
    low = am.floor_pull(np.full(am.s(10.0), -20.0), 0, [(4.0, 5.0)], -10.0, 0.4)
    assert (low == -20.0).all()


def test_edge_gain_is_silent_outside_exact_inside_and_symmetric():
    g = am.edge_gain(1000, 100, 900, 100, 100)
    assert g[:100].max() == 0 and g[900:].max() == 0
    assert g[100] > 0 and g[450] == 1.0 and g[899] > 0
    assert g[100:200] == pytest.approx(g[800:900][::-1])                            # same shape in and out
    assert (np.diff(g[100:200]) > 0).all()


def test_find_stem_reads_the_spec_key_with_or_without_a_prefix(tmp_path):
    for n in ("placeholder-still-drone-2026121700.wav", "still-solo-2026121701.flac", "cold-drone-2026121730.wav"):
        (tmp_path / n).write_bytes(b"")
    assert am.find_stem(tmp_path, "still", "drone").name == "placeholder-still-drone-2026121700.wav"
    assert am.find_stem(tmp_path, "still", "solo").name == "still-solo-2026121701.flac"
    with pytest.raises(SystemExit):
        am.find_stem(tmp_path, "warm", "drone")


def test_rider_raises_a_quiet_stretch_lowers_a_loud_one_within_limits_and_leaves_silence_alone():
    rng = np.random.default_rng(1)
    sr = SR
    loud = rng.standard_normal(sr * 20) * 0.1
    quiet = rng.standard_normal(sr * 20) * 0.05                                   # 6 dB down
    gap = np.zeros(sr * 10)
    x = np.concatenate([loud, gap, quiet, gap, loud]).astype(np.float32)
    g, fl, info = am.rider_gain_db(x)
    t = lambda sec: int(sec * 10)                                                 # 100 ms frames
    assert g[t(30 + 10)] > 3.0 and g[t(30 + 10)] <= 4.0 + 1e-9                    # middle of the quiet stretch: +4 dB at most
    assert g[t(10)] < 1.0 and g[t(10)] >= -2.0 - 1e-9
    assert info["gain_db_max"] <= 4.0 + 1e-9 and info["gain_db_min"] >= -2.0 - 1e-9
    y = am.apply_gain_db(x, g, fl)
    assert len(y) == len(x) and y.dtype == np.float32
    assert np.abs(y[sr * 20 + 1000:sr * 29]).max() == 0.0                         # a silent gap stays digital silence in, silence out


def test_apply_gain_db_is_unity_for_zero_gain_and_exact_for_constant_gain():
    x = np.random.default_rng(2).standard_normal(48000).astype(np.float32)
    assert np.allclose(am.apply_gain_db(x, np.zeros(10), 4800), x)
    assert np.allclose(am.apply_gain_db(x, np.full(10, 6.0), 4800), x * 10 ** (6 / 20), rtol=1e-5)


def test_lift_gain_is_flat_inside_ramps_outside_and_zero_far_away():
    g = am.lift_gain_db(am.s(20.0), [(5.0, 8.0, 2.0)], ramp_s=0.4)
    at = lambda x: g[am.s(x)]
    assert at(6.0) == 2.0 and at(5.0) == pytest.approx(2.0) and at(4.8) == pytest.approx(1.0, abs=0.01) and at(4.5) == 0.0 and at(10.0) == 0.0
    assert at(8.2) == pytest.approx(1.0, abs=0.01)


def test_merge_lifts_adds_on_overlap_and_caps():
    a = am.merge_lifts([], [(10.0, 13.0, 1.0)], 3.0)
    b = am.merge_lifts(a, [(12.0, 15.0, 1.5), (30.0, 33.0, 0.5)], 3.0)
    assert b[0] == (10.0, 15.0, 2.5) and b[1] == (30.0, 33.0, 0.5)
    assert am.merge_lifts(b, [(11.0, 12.0, 2.0)], 3.0)[0][2] == 3.0
