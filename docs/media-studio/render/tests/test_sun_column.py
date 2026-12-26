"""R02 light under the Sun (round 8f, README "Earth scene, round 8f"): the optional `limb_atmosphere.sun_column`, the sunlight scattered
forward in the air along the line of sight below the tangent point. OFF unless a shot sets it (no shot file sets it: the round 8f R02
variants did not meet every target); off, the Sun composite is the committed one bit for bit. numpy only, synthetic Sun images, no tables."""
import copy
import hashlib
import os
import sys

import pytest

np = pytest.importorskip("numpy")
HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.dirname(HERE)
sys.path.insert(0, RENDER)
sys.path.insert(0, HERE)
import earth_spec as ES  # noqa: E402
import limb_atmosphere as LA  # noqa: E402
import limb_spec as LS  # noqa: E402
from test_glare_disc_colour import OFF_DIGEST_BASELINE, r02, reddened_sun, small  # noqa: E402
from test_limb_round8 import SHOTS, raw  # noqa: E402

KEY = LS.SUN_COLUMN_KEY
COL = {"strength": 0.002, "across_sigma_sun_radii": 1.5, "length_sun_radii": 5.0}


def big_sun(H=240, W=320):
    return reddened_sun(H=H, W=W, cx=160.3, cy=60.6)


def test_no_shot_file_sets_the_column():
    for f in os.listdir(SHOTS):
        if f.endswith(".json"):
            # round 9 (README): PL-7 is the one shot that sets it (the round 8c to 8f Sun layer, ruling 3); every other shot leaves it off
            assert (KEY in (raw(f[:-5]).get("limb_atmosphere") or {})) == (f[:-5] in ("pl-07",)), f


def test_column_is_validated():
    assert r02(**{KEY: dict(COL)})["limb_atmosphere"][KEY] == COL
    bad = [{**COL, "strength": -0.1}, {**COL, "strength": 0.2}, {**COL, "across_sigma_sun_radii": 0.0},
           {**COL, "length_sun_radii": 50.0}, {k: x for k, x in COL.items() if k != "strength"}, {**COL, "extra": 1.0},
           {**COL, "strength": True}, "on"]
    for b in bad:
        with pytest.raises(ES.SpecError):
            r02(**{KEY: copy.deepcopy(b)})
    for other in ({"glare_colour_from_base": False}, {"draw_sun": False}):
        with pytest.raises(ES.SpecError):
            r02(**{KEY: dict(COL)}, **other)
    r = raw("ref-r03"); r["limb_atmosphere"][KEY] = dict(COL)          # R03 draws no Sun
    with pytest.raises(ES.SpecError):
        ES.validate(r, require_files=False)


def test_off_is_the_committed_composite_bit_for_bit():
    sun = reddened_sun()
    v = small(r02(), sun)
    out = np.ascontiguousarray(LA.sun_and_glare(v, sun), dtype=np.float64)
    assert hashlib.sha256(out.tobytes()).hexdigest() == OFF_DIGEST_BASELINE
    assert not LA.sun_column(sun, v).any()


def test_tables_do_not_depend_on_the_column():
    v0, v1 = r02(), r02(**{KEY: dict(COL)})
    assert (LA.LimbAtmosphere(v0["atmosphere_pass"], v0["limb_atmosphere"]).cache_key()
            == LA.LimbAtmosphere(v1["atmosphere_pass"], v1["limb_atmosphere"]).cache_key())


def test_on_adds_exactly_the_column_in_the_base_colour():
    sun = big_sun()
    v_on = small(r02(**{KEY: dict(COL)}), sun)
    v_off = small(r02(), sun)
    col = LA.sun_column(sun, v_on)
    assert np.array_equal(LA.sun_and_glare(v_on, sun), LA.sun_and_glare(v_off, sun) + col)
    lum = col @ LA.W709
    m = lum > 1e-9 * lum.max()
    assert np.allclose(col[m] / lum[m][:, None], LA.base_chromaticity(sun)[None, :], rtol=1e-9, atol=1e-12)
    # energy: strength x the Sun's luminance (the kernel is normalised; the frame is large enough to hold nearly all of it)
    assert col.sum() > 0 and (lum.sum() / (sun @ LA.W709).sum()) == pytest.approx(COL["strength"], rel=0.05)


def test_column_runs_down_the_local_vertical_narrow_across():
    """The kernel's mass lies below its origin along the normal to the limb tangent (toward the planet), with the stated sigma
    across and e-folding length down."""
    H, W, r = 200, 260, 6.0
    for t in (np.array([1.0, 0.0]), np.array([np.cos(0.3), np.sin(0.3)])):
        col = {"strength": 1.0, "across_sigma_sun_radii": 1.5, "length_sun_radii": 4.0}
        k = np.fft.irfft2(LA.sun_column_kernel_fft(H, W, r, col, t), s=(2 * H, 2 * W))
        assert k.sum() == pytest.approx(1.0, rel=1e-9)
        yy = (np.fft.fftfreq(2 * H) * 2 * H)[:, None]; xx = (np.fft.fftfreq(2 * W) * 2 * W)[None, :]
        u = xx * t[0] + yy * t[1]; w = -xx * t[1] + yy * t[0]
        # downward (y down, toward the planet): the exponential's mass L against the upward half Gaussian's r sqrt(pi / 2)
        assert k[w > 0].sum() == pytest.approx(4.0 / (4.0 + np.sqrt(np.pi / 2.0)), abs=0.02)
        su = np.sqrt((k * u * u).sum() - (k * u).sum() ** 2)
        assert su == pytest.approx(1.5 * r, rel=0.02)                       # across: the Gaussian sigma
        kd = np.where(w > 0, k, 0.0); md = (kd * w).sum() / kd.sum()
        assert md == pytest.approx(4.0 * r, rel=0.05)                       # down: mean of the exponential = its length
        assert su < 0.5 * md                                                # narrow across, long down


def test_column_follows_the_limb_tangent_at_the_sun():
    """On the R02 frame the column's axis is the normal to limb_tangent_at at the Sun (1.35 degrees from the image vertical)."""
    sun = big_sun()
    v = small(r02(**{KEY: {"strength": 0.002, "across_sigma_sun_radii": 0.5, "length_sun_radii": 6.0}}), sun)
    col = LA.sun_column(sun, v) @ LA.W709
    lum = sun @ LA.W709
    yy, xx = np.nonzero(lum > 0); wt = lum[yy, xx]
    cx, cy = (xx * wt).sum() / wt.sum() + 0.5, (yy * wt).sum() / wt.sum() + 0.5
    t = LA.limb_tangent_at(v, cx, cy)
    # luminance-weighted centroid of the column at least 3 Sun radii below lies on the normal through the Sun
    sun_r = LA.SUN_RADIUS_RAD / LA.AP_pixel_angle(v)
    Y, X = np.mgrid[:col.shape[0], :col.shape[1]] + 0.5
    w = -(X - cx) * t[1] + (Y - cy) * t[0]
    sel = w > 3 * sun_r
    u = (X - cx) * t[0] + (Y - cy) * t[1]
    assert abs((col[sel] * u[sel]).sum() / col[sel].sum()) < 0.5 + 0.05 * sun_r
