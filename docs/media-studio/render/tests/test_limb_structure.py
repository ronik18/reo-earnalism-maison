"""Limb structure proof (17 December 2026, README "Earth scene, round 8: limb structure"): the optional thin decks, the forward
phase peak and the cloud-top heightfield of limb_atmosphere.py / limb_spec.py. All three are OFF unless a shot sets them (no shot
file sets them yet: the R03 proof did not converge); off, the model is the committed one bit for bit. numpy only, small tables."""
import copy
import importlib.util
import math
import os
import subprocess
import sys

import pytest

np = pytest.importorskip("numpy")
HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.dirname(HERE)
sys.path.insert(0, RENDER)
sys.path.insert(0, HERE)
import earth_spec as ES  # noqa: E402
import limb_atmosphere as LA  # noqa: E402
from test_limb_round8 import SHOTS, raw, small_spec  # noqa: E402

DECKS = [{"centre_km": 22.0, "sigma_km": 0.6, "tau_550": 0.004, "angstrom": 1.5, "ssa": 1.0, "g": 0.7},
         {"centre_km": 12.0, "sigma_km": 0.4, "tau_550": 0.03, "angstrom": 0.0, "ssa": 1.0, "g": 0.75}]
PEAK = {"aerosol": {"weight": 0.1, "g_peak": 0.9}, "decks": {"weight": 0.3, "g_peak": 0.95}}
CLOUD_TOPS = {"base_km": 1.0, "top_max_km": 12.0, "cover_min": 0.15, "cover_power": 1.5, "albedo": 0.8, "step_km": 2.0,
              "max_steps": 500, "normal_dx_km": 20.0, "shadow_steps": 8, "shadow_step_km": 5.0, "edge_km": 0.5}


def atm_with(**la):
    v = small_spec("ref-r03", **la)
    return LA.LimbAtmosphere(v["atmosphere_pass"], v["limb_atmosphere"])


def test_no_shot_file_sets_the_structure_keys():
    for f in os.listdir(SHOTS):
        if f.endswith(".json"):
            la = raw(f[:-5]).get("limb_atmosphere") or {}
            assert not {"decks", "forward_peak", "cloud_tops"} & set(la), f


def test_structure_keys_are_validated():
    for bad in ({"decks": []}, {"decks": [{**DECKS[0], "sigma_km": 0.0}]}, {"decks": [{**DECKS[0], "extra": 1}]},
                {"decks": [{**DECKS[0], "centre_km": 41.0}]},
                {"forward_peak": {"rayleigh": {"weight": 0.1, "g_peak": 0.9}}},
                {"forward_peak": {"decks": {"weight": 1.5, "g_peak": 0.9}}},
                {"cloud_tops": {**CLOUD_TOPS, "top_max_km": 0.5}}):
        r = raw("ref-r03"); r["limb_atmosphere"].update(copy.deepcopy(bad))
        with pytest.raises(ES.SpecError):
            ES.validate(r, require_files=False)
    r = raw("ref-r03"); r["limb_atmosphere"]["cloud_tops"] = dict(CLOUD_TOPS)      # the shell must be off with cloud tops
    assert r["atmosphere_pass"]["clouds_in_pass"]
    with pytest.raises(ES.SpecError):
        ES.validate(r, require_files=False)


def test_decks_integrate_to_their_stated_optical_depth():
    a0, a1 = atm_with(), atm_with(decks=DECKS)
    extra = a1.vertical_optical_depth(n=40000) - a0.vertical_optical_depth(n=40000)
    want = sum(d["tau_550"] * (550.0 / a1.lam) ** d["angstrom"] for d in DECKS)
    assert np.allclose(extra, want, rtol=1e-3)


def test_forward_peak_phase_is_normalised_and_peaked():
    a = atm_with(forward_peak=PEAK)
    th = np.linspace(0.0, math.pi, 400001)
    for comp, g in (("aerosol", a.g), ("decks", 0.75), ("strat", a.gS)):
        p = a.phase_a(np.cos(th), g, comp)
        integral = 2.0 * math.pi * np.trapezoid(p * np.sin(th), th)
        assert abs(integral - 1.0) < 2e-3, (comp, integral)
    nu1 = np.cos(math.radians(1.0))
    assert a.phase_a(nu1, 0.75, "decks") > 5.0 * a.phase_m(nu1, 0.75)       # a narrow forward lobe
    assert a.phase_a(nu1, a.gS, "strat") == a.phase_m(nu1, a.gS)            # not named: unchanged


def _head_module():
    """limb_atmosphere.py as committed at git HEAD, loaded under another name."""
    try:
        src = subprocess.check_output(["git", "-C", RENDER, "show", "HEAD:./limb_atmosphere.py"], stderr=subprocess.DEVNULL)
    except Exception:
        pytest.skip("git HEAD not available")
    spec = importlib.util.spec_from_loader("limb_atmosphere_head", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__file__ = os.path.join(RENDER, "limb_atmosphere.py")
    exec(compile(src, "limb_atmosphere_head", "exec"), mod.__dict__)
    return mod


def test_mechanisms_off_reproduce_the_committed_model_bit_for_bit():
    head = _head_module()
    v = small_spec("ref-r03")
    a_new = LA.LimbAtmosphere(v["atmosphere_pass"], v["limb_atmosphere"])
    a_old = head.LimbAtmosphere(v["atmosphere_pass"], v["limb_atmosphere"])
    assert a_new.cache_key() == a_old.cache_key()
    rng = np.random.default_rng(3)
    o = np.array([0.0, 1.06, 0.0])
    d = np.array([0.0, -1.0, 0.0])[None, :] + 0.25 * rng.standard_normal((64, 3)) * [1.0, 0.0, 1.0]
    s = np.array([0.0, -0.3, 0.95]); s /= np.linalg.norm(s)
    for rg in (1.0, 1.0015):
        new = a_new.integrate_ch(o, d, s, 5.0, 16, ms=True, r_ground=rg)
        old = a_old.integrate_ch(o, d, s, 5.0, 16, ms=True, r_ground=rg)
        for x, y in zip(new, old):
            assert np.array_equal(x, y, equal_nan=True)


class _Cover:
    """Stand-in cover: one tall cloud column (cover 1) inside a cap around +z, clear elsewhere."""
    def alpha(self, q):
        qn = q / np.linalg.norm(q, axis=1, keepdims=True)
        return np.where(qn[:, 2] > math.cos(math.radians(0.5)), 1.0, 0.0)


def test_cloud_tops_follow_the_documented_curve_and_end_rays_opaquely():
    a = atm_with(cloud_tops=CLOUD_TOPS)
    a.attach_clouds(_Cover(), np.eye(3))
    z = a.top_height(np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0]]))
    assert z[0] == pytest.approx(CLOUD_TOPS["top_max_km"]) and z[1] == -np.inf
    o = np.array([0.0, -0.01, 1.0 + 20.0 / a.R])                  # 64 km from the column's axis, 20 km up
    d = np.array([[0.0, 1.0, -0.22], [0.0, 1.0, 0.02]])           # the first descends into the cloud, the second climbs away
    t = a.cloud_hit(o, d)
    assert np.isfinite(t[0]) and np.isinf(t[1])
    p = o + t[0] * d[0]
    h = (np.linalg.norm(p) - 1.0) * a.R
    assert h == pytest.approx(CLOUD_TOPS["top_max_km"], abs=0.5)
    s = np.array([0.0, 0.0, 1.0])
    T, S, Ts, hit, _ = a.integrate_ch(o, d, s, 5.0, 16)
    assert hit[0] and np.all(T[0] == 0.0) and np.all(S[0] > 0.0)  # opaque, lit top
    assert np.all(T[1] > 0.0)
