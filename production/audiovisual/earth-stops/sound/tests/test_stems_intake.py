"""Synthetic controls for the measures of stems_intake.py (numpy only, no stem file, no ffmpeg)."""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import make_intake_report as mr  # noqa: E402
import stems_intake as si  # noqa: E402

SR = si.SR
RNG = np.random.default_rng(1)
N = SR * 20
T = np.arange(N) / SR


def _noise(scale=0.05):
    return RNG.standard_normal(N) * scale


def test_pulse_metronome_is_high_and_noise_is_low():
    met = _noise()
    for k in np.arange(0, 20, 0.5):
        i = int(k * SR)
        met[i:i + 2400] += RNG.standard_normal(2400) * 0.5 * np.exp(-np.arange(2400) / 400)
    p = si.pulse(met)
    assert p["peak"] > 0.8 and abs(p["bpm"] - 120) < 3
    assert si.pulse(_noise())["peak"] < 0.25


def test_tonal_finds_d_drone_with_zero_tuning_error():
    d = 0.3 * np.sin(2 * np.pi * 73.416 * T) + 0.15 * np.sin(2 * np.pi * 146.83 * T) + 0.1 * np.sin(2 * np.pi * 220.25 * T)
    t = si.tonal(d)
    assert t["strongest_class"] == "D" and t["rank_of_D"] == 1 and abs(t["tuning_cents_vs_A440"]) < 3
    assert t["lowest_strong_peak"]["pitch_class"] == "D"


def test_speech_measure_separates_syllabic_band_noise_from_steady_noise():
    band = np.convolve(RNG.standard_normal(N), np.ones(8) / 8, "same") * 0.1
    share_am, depth_am, bs = si.speech_modulation(((1 + 0.9 * np.sin(2 * np.pi * 4 * T)) * band)[:SR * 10])
    share_st, depth_st, _ = si.speech_modulation(band[:SR * 10])
    assert share_am > 0.9 and depth_am > 0.5 and bs > 0.3
    assert share_st < 0.4 and depth_st < 0.2


def test_click_is_found_and_a_steady_tone_has_none():
    d = 0.3 * np.sin(2 * np.pi * 73.416 * T)
    c = d.copy()
    c[100000] += 0.5
    assert si.hard_clicks(c)[1] == 1 and si.hard_clicks(d)[1] == 0


def test_hum_line_at_50_hz_is_seen():
    d = 0.3 * np.sin(2 * np.pi * 431.0 * T) + _noise(0.01)
    h = d + 0.02 * np.sin(2 * np.pi * 50 * T) + 0.01 * np.sin(2 * np.pi * 100 * T) + 0.01 * np.sin(2 * np.pi * 150 * T) + 0.01 * np.sin(2 * np.pi * 200 * T)
    assert si.hum(h)["harmonics_over_10db_of_first_8_at_50"] >= 4 and si.hum(d)["harmonics_over_10db_of_first_8_at_50"] == 0


def _row(**kw):
    base = {"sha256_equals_media_json": True, "clipped_samples_ge_0.999": 0, "longest_exact_zero_run_inside_s": 0.0, "longest_below_m90dbfs_inside_s": 0.0,
            "hard_clicks": {"count": 0}, "speech_likeness": {"band_300_3400_energy_share": 0.1, "envelope_depth": 0.3},
            "hum_peak_to_neighbour_db": {"harmonics_over_10db_of_first_8_at_50": 0, "harmonics_over_10db_of_first_8_at_60": 0},
            "seconds": 50.0, "spec_seconds": 50.0, "trailing_silence_s_below_m60dbfs": 0.0, "leading_silence_s_below_m60dbfs": 0.0, "true_peak_dbtp": -1.0,
            "role": "drone", "pulse": {"peak": 0.1, "bpm": 100}, "tonal": {"rank_of_D": 1, "strongest_class": "D"}}
    base.update(kw)
    return base


def test_verdict_rules():
    assert mr.verdict(_row())[0] == "USABLE"
    assert mr.verdict(_row(**{"clipped_samples_ge_0.999": 3}))[0] == "NOT USABLE"
    assert mr.verdict(_row(sha256_equals_media_json=False))[0] == "NOT USABLE"
    assert mr.verdict(_row(speech_likeness={"band_300_3400_energy_share": 0.5, "envelope_depth": 1.2}))[0] == "NOT USABLE"
    v, why = mr.verdict(_row(trailing_silence_s_below_m60dbfs=8.6))
    assert v == "USABLE WITH LIMIT" and "use only 0 to 41.4 s" in why[0]
    assert mr.verdict(_row(pulse={"peak": 0.55, "bpm": 90}))[0] == "USABLE WITH LIMIT"
    assert mr.verdict(_row(role="solo", pulse={"peak": 0.55, "bpm": 90}))[0] == "USABLE"


def test_master_length_snaps_rounded_seconds_to_whole_frames():
    import arrange_mix as am
    for frames in (12738, 12854):
        assert am.s(round(round(frames / 24, 4) * 24) / 24) == frames * 2000
