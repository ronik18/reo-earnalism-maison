"""R02 glow colour (round 8e, README "Earth scene, round 8e"): the optional `limb_atmosphere.glare_core_colour_from_disc`. OFF unless
a shot sets it (no shot file sets it: the round 8e R02 variants did not meet every target); off, the Sun composite is the committed one
bit for bit. numpy only, synthetic Sun images, no tables."""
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
from test_limb_round8 import SHOTS, raw  # noqa: E402

KEY = LS.GLARE_DISC_KEY


def r02(**la):
    r = raw("ref-r02")
    r["limb_atmosphere"].update(la)
    return ES.validate(r, require_files=False)


def reddened_sun(H=90, W=140, cx=70.3, cy=45.6, a=9.0, b=3.0):
    """A flattened disc whose rows redden downward like the refracted Sun layer (green falls, blue 0), RGB."""
    y, x = np.mgrid[:H, :W] + 0.5
    q = ((x - cx) / a) ** 2 + ((y - cy) / b) ** 2
    lum = np.where(q < 1.0, 1e3, 0.0)
    t = np.clip((y - (cy - b)) / (2 * b), 0.0, 1.0)
    rgb = np.stack([np.ones_like(t), 0.6 - 0.45 * t, np.zeros_like(t)], -1)
    return lum[..., None] * rgb


def small(v, sun):
    return {**v, "render": {**v["render"], "width": sun.shape[1], "height": sun.shape[0]}}


def test_no_shot_file_sets_the_glare_disc_key():
    for f in os.listdir(SHOTS):
        if f.endswith(".json"):
            # round 9 (README): PL-7 is the one shot that sets it (the round 8c to 8f Sun layer, ruling 3); every other shot leaves it off
            assert (KEY in (raw(f[:-5]).get("limb_atmosphere") or {})) == (f[:-5] in ("pl-07",)), f


def test_glare_disc_key_is_validated():
    assert r02(**{KEY: True})["limb_atmosphere"][KEY] is True
    assert KEY not in r02(**{KEY: False})["limb_atmosphere"]             # false = absent
    for bad in ({KEY: 1}, {KEY: "true"}, {KEY: True, "glare_colour_from_base": False},
                {KEY: True, "draw_sun": False}, {KEY: True, "glare_strength": 0.0}):
        with pytest.raises(ES.SpecError):
            r02(**copy.deepcopy(bad))
    r = raw("ref-r03"); r["limb_atmosphere"][KEY] = True                 # R03 draws no Sun
    with pytest.raises(ES.SpecError):
        ES.validate(r, require_files=False)


def test_off_equals_the_one_kernel_glare_bit_for_bit():
    """Off (absent or false): the composite is the bloomed Sun plus one glare() call recoloured with the base chromaticity, the
    round 8 part 2 formula, exactly."""
    sun = reddened_sun()
    for v in (r02(), r02(**{KEY: False})):
        v = small(v, sun)
        la = v["limb_atmosphere"]
        want = LA.sun_bloom(sun * la["sun_radiance_scale"], v) + LA.recolour(LA.glare(sun, v), LA.base_chromaticity(sun))
        assert np.array_equal(LA.sun_and_glare(v, sun), want)


def test_tables_do_not_depend_on_the_glare_disc_key():
    v0, v1 = r02(), r02(**{KEY: True})
    assert (LA.LimbAtmosphere(v0["atmosphere_pass"], v0["limb_atmosphere"]).cache_key()
            == LA.LimbAtmosphere(v1["atmosphere_pass"], v1["limb_atmosphere"]).cache_key())


def test_on_splits_the_kernel_and_colours_core_and_halo():
    sun = reddened_sun()
    v = small(r02(**{KEY: True, "glare_strength": 0.005, "glare_halo_weight": 0.4, "glare_core_sigma_sun_radii": 1.2}), sun)
    la = v["limb_atmosphere"]
    on = LA.sun_and_glare(v, sun) - LA.sun_bloom(sun * la["sun_radiance_scale"], v)
    off = LA.sun_and_glare({**v, "limb_atmosphere": {k: x for k, x in la.items() if k != KEY}}, sun) \
        - LA.sun_bloom(sun * la["sun_radiance_scale"], v)
    # the same light: luminance of core + halo equals that of the one-kernel glare (recolouring keeps luminance)
    assert np.allclose(on @ LA.W709, off @ LA.W709, rtol=1e-9, atol=1e-12 * float((off @ LA.W709).max()))
    # the core alone carries the disc's chromaticity, the halo alone the base rows'
    core = LA.glare(sun, {**v, "limb_atmosphere": {**la, "glare_strength": 0.005 * 0.6, "glare_halo_weight": 0.0}})
    halo = LA.glare(sun, {**v, "limb_atmosphere": {**la, "glare_strength": 0.005 * 0.4, "glare_halo_weight": 1.0}})
    assert np.allclose(on, LA.recolour(core, LA.disc_chromaticity(sun)) + LA.recolour(halo, LA.base_chromaticity(sun)),
                       rtol=0, atol=1e-12 * float(on.max()))
    dc, bc = LA.disc_chromaticity(sun), LA.base_chromaticity(sun)
    assert abs(dc @ LA.W709 - 1.0) < 1e-12 and abs(bc @ LA.W709 - 1.0) < 1e-12
    assert dc[1] / dc[0] > bc[1] / bc[0]                                 # the whole disc is less red than its lowest quarter
    # with no halo weight the whole glare takes the disc colour
    v0 = small(r02(**{KEY: True, "glare_halo_weight": 0.0}), sun)
    g = LA.sun_and_glare(v0, sun) - LA.sun_bloom(sun * v0["limb_atmosphere"]["sun_radiance_scale"], v0)
    lum = g @ LA.W709; m = lum > 1e-9 * lum.max()
    assert np.allclose(g[m] / lum[m][:, None], dc[None, :], rtol=1e-9, atol=1e-12)


def test_disc_chromaticity_is_the_summed_light():
    sun = reddened_sun()
    c = sun.reshape(-1, 3).sum(0)
    assert np.allclose(LA.disc_chromaticity(sun), c / (c @ LA.W709), rtol=1e-12)
    assert np.array_equal(LA.disc_chromaticity(np.zeros((4, 4, 3))), np.ones(3))


def test_off_glare_matches_its_recorded_digest():
    """Durable baseline: sha256 of the off composite's float64 bytes on the synthetic Sun, recorded from commit fa532cab and equal at 4ebcabf4 (the module
    before this key) on the supported x86-64 runtime (x86_64, Python 3.13.18, numpy 2.5.3). Another CPU architecture may differ in the last bits;
    the exact check is this runtime's, no tolerance."""
    sun = reddened_sun()
    v = small(r02(), sun)
    out = np.ascontiguousarray(LA.sun_and_glare(v, sun), dtype=np.float64)
    assert hashlib.sha256(out.tobytes()).hexdigest() == OFF_DIGEST_BASELINE


OFF_DIGEST_BASELINE = "5a34d9e5ae114d799e98399ecb8e04d35560d9285d840a07e775f9d945c42b75"   # fa532cab = 4ebcabf4, x86_64, Python 3.13.18, numpy 2.5.3
