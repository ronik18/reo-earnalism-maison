"""Overlay parts for limb shots 23, 24, 56 (fix pass 2)."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import limbparts as LP  # noqa: E402


def test_strings_are_the_plans():
    assert LP.STR_BAND == "western half of the horizon"
    assert LP.STR_POLAR == "at some longitudes, depends on how Earth stopped"
    assert LP.STR_SETS == "sets in the east" and LP.STR_WEST == "west"
    assert not hasattr(LP, "STR_EAST")                       # shots 23 and 56 look west: no 'east' label exists
    with pytest.raises(ValueError):
        LP.limb_label("east")


def test_band_edge_is_on_the_sine_scale():
    assert LP.POLAR_S == pytest.approx(math.sin(math.radians(66.56)))
    L = LP.lat_layout(280)
    x0, y0, x1, y1 = L["box"]
    frac = L["strip"] / (y1 - y0)
    assert frac == pytest.approx((1 - LP.POLAR_S) / 2)         # equal-area: the strip's share of the height is the polar cap's share of the area
    assert L["band"][0] - y0 == pytest.approx(L["strip"]) and y1 - L["band"][1] == pytest.approx(L["strip"])


def test_lat_inset_has_shaded_band_hatched_strips_and_labels():
    a = LP.lat_inset(280)
    L = LP.lat_layout(280)
    assert a.shape == (L["h"], L["w"], 4)
    x0, y0, x1, y1 = [int(v) for v in L["box"]]
    mid = a[int(L["band_mid"]) + 40, x0 + 10:x1 - 10]
    assert mid[..., 3].min() > 100                              # the band is filled
    assert mid[..., :3].std(axis=0).mean() < 40
    ys = int(y0 + L["strip"] / 2)
    strip = a[ys, x0 + 6:x1 - 6, :3].astype(int).sum(axis=1)
    assert strip.std() > 40                                    # hatching alternates along the strip
    b = LP.lat_inset(280, band_label=0.0, polar_label=0.0)
    assert (a != b).any()
    # the polar label sits right of the box; the band label inside it
    assert (a[:, int(L["label_x"]):, 3] > 100).sum() > 500
    assert (a[:, :x1, 3] != b[:, :x1, 3]).any()
    # a smooth band: not a flat fill
    col = a[int(L["band"][0]) + 6:int(L["band"][1]) - 6, x0 + 8, :3].astype(int).sum(axis=1)
    assert col.max() - col.min() > 6


def test_lat_inset_reveal_and_determinism():
    assert LP.lat_inset(200, reveal=0.0, band_label=0.0, polar_label=0.0)[..., 3].max() == 0
    assert LP.lat_inset(200).tobytes() == LP.lat_inset(200).tobytes()


def test_year_clock_makes_one_lap():
    z = LP.year_clock(150, 0.0)
    h = LP.year_clock(150, 0.5)
    f = LP.year_clock(150, 1.0)
    blue = lambda a: int(((a[..., 2] > 200) & (a[..., 0] < 130) & (a[..., 3] > 200)).sum())  # noqa: E731
    assert blue(z) < 20 and blue(h) > 300 and blue(f) > blue(h) * 1.6
    # the full lap closes the circle: bright arc pixels in all four quadrants
    c = 75
    for sl in ((slice(0, c), slice(0, c)), (slice(0, c), slice(c, 150)), (slice(c, 150), slice(0, c)), (slice(c, 150), slice(c, 150))):
        assert blue(f[sl]) > 40
    # the hand starts at the top and moves clockwise
    assert blue(LP.year_clock(150, 0.25)[0:c, c:150]) > 50 and blue(LP.year_clock(150, 0.25)[0:c, 0:c]) < 30


def test_sun_arrow_has_a_filled_head_and_rises():
    a, info = LP.sun_arrow(300, 62, 1.0)
    assert a.shape[:2] == (info["h"], info["w"])
    tx, ty = info["tip"]
    sx, sy = info["tail"]
    assert ty < sy and tx > sx                                 # rises toward the right (east)
    # head wider than shaft: width of the opaque mass across the arrow just behind the tip vs mid-shaft
    al = a[..., 3] > 200
    def across(p):
        x = sx + (tx - sx) * p; y = sy + (ty - sy) * p
        ux, uy = (tx - sx), (ty - sy); n = math.hypot(ux, uy); nx, ny = -uy / n, ux / n
        return sum(al[int(round(y + ny * s)), int(round(x + nx * s))] for s in range(-40, 41))
    assert across(0.885) > 2.0 * across(0.5)
    shaft_only, _ = LP.sun_arrow(300, 62, 0.5)
    assert (shaft_only[..., 3] > 200).sum() < (a[..., 3] > 200).sum() * 0.6
    z, _ = LP.sun_arrow(300, 62, 0.0)
    assert (z[..., 3] > 200).sum() == 0
    # the glow never reaches the tile's edge (no clipped halo)
    assert a[0].max(axis=0)[3] <= 3 and a[-1].max(axis=0)[3] <= 3 and a[:, 0, 3].max() <= 3 and a[:, -1, 3].max() <= 3


def test_west_label_and_sets_label():
    w0, i0 = LP.horizon_label(0.0)
    w1, i1 = LP.horizon_label(1.0)
    assert (w1[..., 3] > 0).sum() > 0 and ((w1[..., 2] > 200) & (w1[..., 0] < 130) & (w1[..., 3] > 200)).sum() > 100   # the highlight bar
    assert ((w0[..., 2] > 200) & (w0[..., 0] < 130) & (w0[..., 3] > 200)).sum() == 0
    assert i1["tick_foot"][1] <= i1["h"]
    s, i = LP.limb_label()
    assert (s[..., 3] > 200).sum() > 300 and i["dot"][1] < i["h"]


def test_spin_dial_at_zero():
    z = LP.spin_dial(130, 0.0)
    h = LP.spin_dial(130, 0.6)
    sky = lambda a: int(((a[..., 2] > 200) & (a[..., 0] < 130) & (a[..., 3] > 200)).sum())  # noqa: E731
    assert sky(z) == 0 and sky(h) > 200                          # nothing filled at zero
    # the needle rests at the left-hand end: bright pixels in the lower left, none in the lower right
    br = lambda a: int(((a[..., :3].min(axis=2) > 220) & (a[..., 3] > 200)).sum())  # noqa: E731
    assert br(z[65:, :65]) > br(z[65:, 65:]) + 20
