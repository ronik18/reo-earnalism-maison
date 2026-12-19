"""Round 11 (README "Earth scene, round 11"): the optional two-sided stratospheric aerosol layer `limb_atmosphere.strat_sigma_upper_km`
(the round 10 thin symmetric layer gave the PL-7 and PL-8 bands a near-step top), and the round 11 values of PL-7 and PL-8. Absent, the
layer and everything built on it are the symmetric round 10 layer bit for bit; no new tone mapping code (PL-8 opts into the existing
max_rgb_shoulder key; every other shot keeps its grade). numpy only, small tables, no Blender, no data directory."""
import copy
import math
import os
import sys

import pytest

np = pytest.importorskip("numpy")
HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.dirname(HERE)
sys.path.insert(0, RENDER)
sys.path.insert(0, HERE)
import atmosphere_pass as AP  # noqa: E402
import earth_spec as ES  # noqa: E402
import limb_atmosphere as LA  # noqa: E402
import limb_spec as LS  # noqa: E402
from test_limb_round8 import SHOTS, raw, small_spec  # noqa: E402

KEY = LS.STRAT_UPPER_KEY
ROUND11 = ("pl-07", "pl-08")


def atm_of(name, **la):
    v = small_spec(name, **la)
    return LA.LimbAtmosphere(v["atmosphere_pass"], v["limb_atmosphere"]), v


def without_key(name):
    r = raw(name)
    r["limb_atmosphere"].pop(KEY, None)
    return r


def test_only_the_round11_plates_set_the_two_sided_layer():
    for f in sorted(os.listdir(SHOTS)):
        if f.endswith(".json"):
            la = raw(f[:-5]).get("limb_atmosphere") or {}
            assert (KEY in la) == (f[:-5] in ROUND11), f


def test_key_is_optional_and_validated():
    r = without_key("ref-r03")
    assert KEY not in ES.validate(copy.deepcopy(r), require_files=False)["limb_atmosphere"]
    r["limb_atmosphere"][KEY] = 4.5
    assert ES.validate(copy.deepcopy(r), require_files=False)["limb_atmosphere"][KEY] == 4.5
    for bad in (0.5, 10.5, True, "4.5", [4.5]):
        r2 = copy.deepcopy(r); r2["limb_atmosphere"][KEY] = bad
        with pytest.raises(ES.SpecError):
            ES.validate(r2, require_files=False)
    ap = {"top_km": 60.0, "spectral": True, "multiple_scattering": True}
    la = {**r["limb_atmosphere"], "strat_centre_km": 25.0, KEY: 9.0}          # 25 + 4 x 9 = 61 km: past a 60 km top
    with pytest.raises(LS.LimbSpecError):
        LS.validate_limb_atmosphere(la, ap)
    assert LS.validate_limb_atmosphere({**la, KEY: 8.0}, ap)[KEY] == 8.0


@pytest.mark.parametrize("name", ["ref-r02", "ref-r03", "pl-07", "pl-08"])
def test_absent_key_is_the_symmetric_layer_bit_for_bit(name):
    """Without the key the layer is the pass's own symmetric Gaussian and its coefficient the round 10 expression, exactly; the block
    hashed into the table cache key carries no new key, so the cache key is the pre-round-11 one."""
    r = without_key(name)
    v = ES.validate(r, require_files=False)
    la = v["limb_atmosphere"]
    assert KEY not in la
    a = LA.LimbAtmosphere(v["atmosphere_pass"], la)
    h = np.linspace(-1.0, 99.0, 2001)
    hc = np.maximum(h, 0.0)
    want = np.exp(-0.5 * ((hc - la["strat_centre_km"]) / la["strat_sigma_km"]) ** 2) * a.taper_fn(hc)
    assert np.array_equal(a.strat(h), want)
    assert np.array_equal(a.strat(h), AP.Atmosphere.strat(a, h))
    bS = (la["strat_tau_550"] / (la["strat_sigma_km"] * math.sqrt(2.0 * math.pi))) * (550.0 / a.lam) ** la["strat_angstrom"]
    assert np.array_equal(a.bS, bS)
    blob_la = {k: x for k, x in la.items() if k not in ("cloud_tops", "sun_bloom_across_limb_sigma_sun_radii",
                                                        "glare_core_colour_from_disc", "sun_column")}
    assert KEY not in blob_la


def test_two_sided_layer_keeps_its_optical_depth_and_its_base():
    a0, v0 = atm_of("pl-08", **{KEY: None})
    a1, v1 = atm_of("pl-08", **{KEY: 4.5})
    la = v1["limb_atmosphere"]
    c, sl, su = la["strat_centre_km"], la["strat_sigma_km"], la[KEY]
    e = np.linspace(0.0, 100.0, 200001); h = 0.5 * (e[1:] + e[:-1]); dh = e[1] - e[0]
    tau = lambda a: float(a.strat(h).sum() * dh) * float(a.bS[0] / (550.0 / a.lam[0]) ** la["strat_angstrom"])
    assert tau(a1) == pytest.approx(la["strat_tau_550"], rel=1e-4)
    assert tau(a0) == pytest.approx(la["strat_tau_550"], rel=1e-4)
    below = h < c
    assert np.allclose(a1.strat(h)[below], a0.strat(h)[below])          # the base (tropopause side) is the round 10 layer's
    assert a1.strat(np.array([c + su]))[0] == pytest.approx(math.exp(-0.5) * a1.taper_fn(np.array([c + su]))[0])
    assert a1.strat(np.array([c + 3.0]))[0] > a0.strat(np.array([c + 3.0]))[0]          # it falls off more slowly above
    assert a1.bS[0] < a0.bS[0]                                                     # the same column spread over more height
    assert a1.cache_key() != a0.cache_key()


def test_the_step_top_softens_in_the_extinction_profile():
    """The steepest decrease of ln(strat density) per km over the layer's top is 1/sigma at one sigma; two-sided it follows the upper
    sigma. A proxy for the rendered band's top (README: 3.1 to 3.3 per scale height before, measured 1.5 to 2.0 after)."""
    a0, _ = atm_of("pl-07", **{KEY: None})
    a1, v1 = atm_of("pl-07", **{KEY: 4.5})
    c = v1["limb_atmosphere"]["strat_centre_km"]
    h = np.linspace(c, c + 6.0, 601)
    g = lambda a: np.max(-np.diff(np.log(a.strat(h))) / (h[1] - h[0]))
    assert g(a0) == pytest.approx(6.0 / 1.5 ** 2, rel=0.02)            # 6 km (4 sigma) above the centre the thin layer falls 2.7 per km
    assert g(a1) == pytest.approx(6.0 / 4.5 ** 2, rel=0.02) and g(a1) < g(a0) / 2.0


def test_no_new_tone_map_and_only_r03_and_pl8_take_the_hue_keeping_curve():
    assert LS.TONE_MAPS == ("agx", "max_rgb_shoulder")
    seen = set()
    for f in sorted(os.listdir(SHOTS)):
        if f.endswith(".json"):
            la = raw(f[:-5]).get("limb_atmosphere")
            if la and la["tone_map"] == "max_rgb_shoulder":
                seen.add(f[:-5])
    assert seen == {"ref-r03", "pl-08"}


def test_max_rgb_shoulder_keeps_hue_and_saturation_and_stays_under_white():
    la = {"tone_toe": 1.3, "tone_white": 0.95, "tone_blue_saturation": 1.0}
    img = np.array([[[0.3, 0.12, 0.02], [3.0, 1.2, 0.2], [0.5, 0.6, 0.9], [40.0, 30.0, 20.0]]])
    y = LA.max_rgb_shoulder(img, 1.0, la)
    assert np.allclose(y[..., 1] / y[..., 0], img[..., 1] / img[..., 0]) and np.allclose(y[..., 2] / y[..., 0], img[..., 2] / img[..., 0])
    assert y.max() <= 0.95 + 1e-12
