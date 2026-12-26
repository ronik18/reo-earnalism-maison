"""Limb structure proof (17 December 2026, README "Earth scene, round 8: limb structure"): the optional thin decks, the forward
phase peak and the cloud-top heightfield of limb_atmosphere.py / limb_spec.py. All three are OFF unless a shot sets them (no shot
file sets them yet: the R03 proof did not converge); off, the model is the committed one bit for bit. numpy only, small tables."""
import copy
import json
import math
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
            # round 9 (README): PL-7 and PL-8 set the forward-scattering peak; no shot sets decks or cloud tops
            assert {"decks", "forward_peak", "cloud_tops"} & set(la) == ({"forward_peak"} if f[:-5] in ("pl-07", "pl-08") else set()), f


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


FIXTURE = os.path.join(HERE, "fixtures", "limb_off_baseline_4ebcabf4.npz")
NAMES = ("T", "S", "Ts", "hit", "mus")


def test_mechanisms_off_reproduce_the_committed_model_bit_for_bit():
    """Durable baseline (review P2, round 8e): the seeded-ray arrays and the table cache key made by limb_atmosphere.py AS IT WAS
    at commit 4ebcabf4 (before decks, forward peak and cloud tops), stored in tests/fixtures/ with the spec they were made from and
    a provenance line (commit, platform, numpy). The current module with the structure keys off must give them exactly. The
    exact check is the supported x86-64 runtime's (the provenance line names it); another CPU architecture may differ at about
    1e-11, and no tolerance is added for that."""
    fx = np.load(FIXTURE)
    prov = str(fx["provenance"])
    assert "4ebcabf438d3a7ea9bdb21c20df850b97e5fe8bf" in prov and "numpy" in prov and "x86_64" in prov
    spec = json.loads(str(fx["spec_json"]))
    a_new = LA.LimbAtmosphere(spec["atmosphere_pass"], spec["limb_atmosphere"])
    assert a_new.cache_key() == str(fx["cache_key"])
    v = small_spec("ref-r03")                                        # the shot file still gives the stored spec
    assert LA.LimbAtmosphere(v["atmosphere_pass"], v["limb_atmosphere"]).cache_key() == str(fx["cache_key"])
    o, d, s = fx["o"], fx["d"], fx["s"]
    for i, rg in enumerate((1.0, 1.0015)):
        new = a_new.integrate_ch(o, d, s, 5.0, 16, ms=True, r_ground=rg)
        assert len(new) == len(NAMES)
        for n, x in zip(NAMES, new):
            assert np.array_equal(np.asarray(x), fx[f"rg{i}_{n}"], equal_nan=True), (rg, n)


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
