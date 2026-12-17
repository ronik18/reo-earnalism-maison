"""Tests for the analytic atmosphere pass (round 4). numpy only, no Blender. Run with the other render tests:
  python -m pytest -p no:cacheprovider --basetemp=<scratch dir> docs/media-studio/render/tests
"""
import copy
import json
import math
import os
import sys

import pytest

np = pytest.importorskip("numpy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import earth_spec as ES  # noqa: E402
import atmosphere_pass as A  # noqa: E402

SHOTS = sorted(os.path.join(os.path.dirname(HERE), "shots", f"ref-r0{i}.json") for i in range(1, 7))
R_KM = 6378.137


def ap():
    return json.load(open(SHOTS[0]))["atmosphere_pass"]


@pytest.fixture(scope="module")
def atm():
    a = A.Atmosphere(ES.validate_atmosphere_pass(ap()))
    a.lut()
    return a


def ray(atm, h_km, sun, dist=10.0):
    """A ray parallel to +y whose tangent point is h_km above the surface at the top of the planet (x = 0, z > 0)."""
    o = np.array([0.0, -dist, 1.0 + h_km / R_KM])
    T, S, Ts, hit, _ = atm.integrate(o, np.array([[0.0, 1.0, 0.0]]), np.array(sun) / np.linalg.norm(sun), 5.0, 32)
    return T[0], S[0], Ts[0], hit[0]


LUM = np.array([0.2126, 0.7152, 0.0722])


# ---- geometry ----
def test_ray_that_misses_the_atmosphere_is_untouched(atm):
    T, S, Ts, hit = ray(atm, 150.0, [0, -1, 0])            # tangent 150 km up, above the 100 km top
    assert np.array_equal(T, np.ones(3)) and np.array_equal(S, np.zeros(3)) and not hit
    T, S, _, hit, _ = atm.integrate(np.array([0, -10.0, 0]), np.array([[0, -1.0, 0]]), np.array([1.0, 0, 0]), 5.0, 32)
    assert np.array_equal(T[0], np.ones(3)) and np.array_equal(S[0], np.zeros(3)) and not hit[0]   # looking away


def test_ray_to_the_ground_is_reddened_and_hits(atm):
    T, S, Ts, hit, _ = atm.integrate(np.array([0, -10.0, 0]), np.array([[0, 1.0, 0]]), np.array([0, -1.0, 0]), 5.0, 32)
    assert hit[0] and 0.5 < T[0][2] < T[0][1] < T[0][0] < 1.0     # blue lost most on the way out of the atmosphere
    assert S[0][2] > S[0][0]                                    # sky light over the surface is blue


def test_vertical_transmittance_matches_the_coefficients(atm):
    # optical depth straight up from sea level: Rayleigh beta*H + Mie 1.1*beta*H + ozone peak*half width
    a = atm
    tau = a.bR * a.HR + a.bMe * a.HM + a.bO * a.Ow
    T = a.sun_transmittance(np.array([R_KM]), np.array([1.0]))[0]
    assert T == pytest.approx(np.exp(-tau), rel=0.01)


def test_planet_shadow_gives_no_direct_light(atm):
    # Sun straight behind the planet as seen from the tangent point at the top: the whole ray is in shadow
    T, S, _, _ = ray(atm, 10.0, [0, 0, -1])
    assert np.array_equal(S, np.zeros(3)) and T[2] < 0.5


def test_limb_band_half_maximum_thickness_is_real_scale(atm):
    """Sun behind the camera, rays parallel; luminance of the in-scatter against tangent height. Single scattering
    in an 8 km Rayleigh / 1.2 km Mie atmosphere puts the half-maximum of the bright limb within the lowest
    about 20 to 30 km. The round-3 volume measured about 200 km (review round 3). Accepted range: 10 to 40 km."""
    hs = np.arange(0.0, 100.0, 0.5)
    L = np.array([ray(atm, h, [0, -1, 0])[1] @ LUM for h in hs])
    above = hs[L >= L.max() / 2]
    assert above.min() < 5.0
    assert 10.0 <= above.max() <= 40.0, above.max()


def test_no_hard_top(atm):
    hs = np.arange(60.0, 101.0, 1.0)
    L = np.array([ray(atm, h, [0, -1, 0])[1] @ LUM for h in hs])
    peak = max(ray(atm, h, [0, -1, 0])[1] @ LUM for h in np.arange(0, 10, 1.0))
    assert L[-1] == 0.0                                       # nothing at the top
    assert np.all(np.diff(L) <= 1e-12)                        # falls monotonically to it
    assert np.max(np.abs(np.diff(L))) < 0.01 * peak           # no step anywhere above 60 km


def test_sun_side_horizon_is_redder_than_the_top_of_the_band(atm):
    # camera at 400 km looking along +y at the horizon, Sun ahead and 1 deg above the local horizontal of the tangent point
    sun = [0.0, math.cos(math.radians(1.0)), math.sin(math.radians(1.0))]
    lo = ray(atm, 5.0, sun, dist=1.2)[1]
    hi = ray(atm, 45.0, sun, dist=1.2)[1]
    assert lo[0] / lo[2] > 2.0 * (hi[0] / hi[2]), (lo, hi)
    assert hi[2] > hi[0]                                      # the top of the band is blue


def test_result_is_identical_on_two_runs():
    v = ES.load(SHOTS[1], require_files=False)
    v["render"]["width"], v["render"]["height"] = 96, 54
    a = A.compute(v); b = A.compute(v)
    for k in a:
        assert np.array_equal(a[k], b[k]), k
    assert np.isfinite(a["S"]).all() and (a["S"] >= 0).all() and (a["T"] <= 1).all() and (a["T"] >= 0).all()


def test_composite_formula():
    res = {"T": np.full((1, 2, 3), 0.5), "S": np.full((1, 2, 3), 0.1), "Ts": np.full((1, 2, 3), 0.8)}
    comb = np.array([[[1.0, 1.0, 1.0], [0.2, 0.2, 0.2]]]); emit = np.array([[[0.0, 0.0, 0.0], [0.2, 0.2, 0.2]]])
    out = A.composite(comb, emit, res)
    assert out[0, 0] == pytest.approx([0.5, 0.5, 0.5])        # (1 * 0.8) * 0.5 + 0.1
    assert out[0, 1] == pytest.approx([0.2, 0.2, 0.2])        # emission is not dimmed by the Sun path: 0.2 * 0.5 + 0.1


def test_camera_rays_match_the_spec_target():
    v = ES.load(SHOTS[0], require_files=False)
    W, H = v["render"]["width"], v["render"]["height"]
    d = A.pixel_dirs(v, np.array([W / 2.0]), np.array([H / 2.0]))[0]
    c = v["camera"]; f = np.subtract(c["target"], c["position"]); f /= np.linalg.norm(f)
    assert d == pytest.approx(f, abs=1e-9)


# ---- spec ----
@pytest.mark.parametrize("key", sorted(ES.ATMOSPHERE_PASS_KEYS))
def test_spec_refuses_a_missing_parameter(key):
    raw = json.load(open(SHOTS[0]))
    del raw["atmosphere_pass"][key]
    with pytest.raises(ES.SpecError, match="missing required"):
        ES.validate(raw, require_files=False)


@pytest.mark.parametrize("mut", [
    lambda s: s["atmosphere_pass"].update(rayleigh_scale_height_km=-8.0),
    lambda s: s["atmosphere_pass"].update(rayleigh_scattering_per_m=[5.8e-6, 13.5e-6]),
    lambda s: s["atmosphere_pass"].update(ozone_absorption_per_m=[1e-6, -1e-6, 0.0]),
    lambda s: s["atmosphere_pass"].update(view_samples=4.5),
    lambda s: s["atmosphere_pass"].update(taper_km=100.0),
    lambda s: s["atmosphere_pass"].update(extra=1),
    lambda s: s["layers"].update(atmosphere=True),               # never the volume and the pass together
    lambda s: s.update(view_transform="Standard"),               # one view transform, AgX
])
def test_spec_refuses_bad_atmosphere_pass(mut):
    raw = json.load(open(SHOTS[0]))
    mut(raw)
    with pytest.raises(ES.SpecError):
        ES.validate(raw, require_files=False)


def test_every_view_uses_the_real_scale_pass():
    for p in SHOTS:
        v = ES.load(p, require_files=False)
        a = v["atmosphere_pass"]
        assert not v["layers"]["atmosphere"] and v["view_transform"] == "AgX"
        assert a["rayleigh_scale_height_km"] == 8.0 and a["mie_scale_height_km"] == 1.2 and a["top_km"] == 100.0
        assert a["rayleigh_scattering_per_m"] == [5.8e-6, 13.5e-6, 33.1e-6] and a["mie_g"] == 0.76
        assert a["ozone_centre_km"] == 25.0
    exps = [ES.load(p, require_files=False)["exposure"] for p in SHOTS]
    assert len(exps) == 6


def test_clouds_low_and_without_grain_where_shown():
    for p in SHOTS:
        v = ES.load(p, require_files=False)
        if v["layers"]["clouds"]:
            c = v["clouds"]
            assert c["shell_radius"] <= 1.002 and c["density"] > 0 and c["detail_strength"] == 0.0


def test_sky_light_is_blue_and_fades_after_sunset(atm):
    e = atm.sky_irradiance(np.array([1.0, 0.0, -0.4]))
    assert e[0][2] > e[0][1] > e[0][0] > 0                     # first-order skylight is blue
    direct = atm.sun_transmittance(np.array([R_KM]), np.array([1.0]))[0]
    assert np.all(e[0] < 0.2 * direct)                         # a correction to the direct Sun, not a second Sun
    assert np.all(e[1] > 0) and np.array_equal(e[2], np.zeros(3))   # twilight at sunset, nothing 23 deg below


def test_composite_adds_sky_light_through_albedo():
    res = {"T": np.full((1, 1, 3), 0.5), "S": np.zeros((1, 1, 3)), "Ts": np.ones((1, 1, 3)), "sky": np.full((1, 1, 3), 0.2)}
    out = A.composite(np.zeros((1, 1, 3)), np.zeros((1, 1, 3)), res, albedo=np.full((1, 1, 3), 0.5))
    assert out[0, 0] == pytest.approx([0.05, 0.05, 0.05])       # 0.5 albedo x 0.2 sky x 0.5 view transmittance


def test_look_needs_agx():
    raw = json.load(open(SHOTS[0]))
    raw["look"] = "Punchy-ish"
    with pytest.raises(ES.SpecError):
        ES.validate(raw, require_files=False)
