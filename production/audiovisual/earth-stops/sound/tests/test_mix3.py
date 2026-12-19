"""Synthetic controls for arrange_mix3.py's one change: the faster ramp of a short gap that the usual slope leaves under its band."""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import arrange_mix3 as m3  # noqa: E402


def test_usual_slope_falls_short_and_the_fast_slope_reaches_the_target():
    ga, gb = 414.32, 415.32
    geo = m3.gap_geometry(ga, gb)
    b0 = b1 = -34.0
    usual = min(-26.0, b0 + m3.RAMP_DB_S * (geo[1] - geo[0]), b1 + m3.RAMP_DB_S * (geo[3] - geo[2]))
    assert usual < -27.5                                             # the 15 dB/s slope with the 0.4 s ramp up
    g2, up, down, pk = m3.fast_gap(geo, b0, b1, -26.0, 19.4)
    assert pk == -26.0
    assert abs(up - down) < 1e-9 and abs(g2[0] - (geo[0] - 0.03)) < 1e-9 and g2[3] == geo[3]    # same start and the same end, 0.05 s before the next word
    assert abs(gb - g2[3] - 0.05) < 1e-9 and g2[1] <= g2[2]


def test_fast_gap_steps_stay_under_the_clamp():
    geo = m3.gap_geometry(10.0, 11.0)
    g2, _, _, pk = m3.fast_gap(geo, -34.0, -34.0, -25.0, 19.4)
    n = 400
    tr = m3.trapezoid(n, 0, g2)
    curve = -34.0 + tr * (pk + 34.0)
    assert np.abs(np.diff(curve)).max() / 1 < 8.0
    per50 = np.abs(np.diff(curve[::1]))                              # the trapezoid is sampled at 20 Hz = 50 ms
    assert per50.max() <= 0.97 + 1e-6      # 19.4 dB/s is 0.97 dB per 50 ms


def test_peak_never_over_target_when_the_sides_are_high():
    geo = m3.gap_geometry(10.0, 11.0)
    _, _, _, pk = m3.fast_gap(geo, -27.0, -27.0, -26.0, 19.4)
    assert pk == -26.0


def test_default_fast_gap_list_is_the_one_gap():
    import re
    src = (HERE.parent / "arrange_mix3.py").read_text()
    assert re.search(r'"--fast-gap-at".*default=\[414\.32\]', src)
