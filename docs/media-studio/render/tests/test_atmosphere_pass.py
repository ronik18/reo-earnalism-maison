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
    # (+ round 5: the stratospheric aerosol layer's own optical depth, tau(550) x (550/lambda)^angstrom)
    a = atm
    tau = a.bR * a.HR + a.bMe * a.HM + a.bO * a.Ow + a.bS * a.Sw * math.sqrt(2 * math.pi)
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
    v["atmosphere_pass"]["clouds_in_pass"] = False             # no data files in the test environment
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
@pytest.mark.parametrize("key", sorted(set(ES.ATMOSPHERE_PASS_KEYS) - set(ES.ATMOSPHERE_PASS_DEFAULTS)))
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
            assert c["shell_radius"] <= 1.002 and c["detail_strength"] == 0.0 and (c["density"] > 0 or c["opacity"] > 0)


def test_sky_light_is_blue_and_fades_after_sunset(atm):
    # Rewritten in round 5 (bound not loosened): the round-4 check "first-order sky light below 0.2 of the direct Sun"
    # is kept on the same quantity, the first-order sky (multiple scattering off); the pass now adds higher orders, so
    # the total is checked separately (blue diffuse fraction of a clear sky at zenith Sun is about a quarter).
    first = A.Atmosphere(ES.validate_atmosphere_pass({**ap(), "multiple_scattering": False}))
    e1 = first.sky_irradiance(np.array([1.0, 0.0, -0.4]))
    e = atm.sky_irradiance(np.array([1.0, 0.0, -0.4]))
    direct = atm.to_rgb_t(atm.sun_transmittance(np.array([R_KM]), np.array([1.0]))[0])
    for x in (e1, e):
        assert x[0][2] > x[0][1] > x[0][0] > 0                 # skylight is blue
        assert np.all(x[1] > 0)                                # twilight at sunset
    assert np.array_equal(e1[2], np.zeros(3))                  # first order: exactly nothing 23 deg below (as in round 4)
    assert np.all(e[2] < 1e-9 * e[0])                          # total: higher orders leave numerically nothing (1e-12)
    assert np.all(e1[0] < 0.2 * direct)                        # first order: a correction to the direct Sun
    assert np.all(e[0] > e1[0]) and np.all(e[0] < 0.3 * direct)   # higher orders add light, still not a second Sun


def test_composite_adds_sky_light_through_albedo():
    res = {"T": np.full((1, 1, 3), 0.5), "S": np.zeros((1, 1, 3)), "Ts": np.ones((1, 1, 3)), "sky": np.full((1, 1, 3), 0.2)}
    out = A.composite(np.zeros((1, 1, 3)), np.zeros((1, 1, 3)), res, albedo=np.full((1, 1, 3), 0.5))
    assert out[0, 0] == pytest.approx([0.05, 0.05, 0.05])       # 0.5 albedo x 0.2 sky x 0.5 view transmittance


def test_look_needs_agx():
    raw = json.load(open(SHOTS[0]))
    raw["look"] = "Punchy-ish"
    with pytest.raises(ES.SpecError):
        ES.validate(raw, require_files=False)


# ---- round 5: spectral integration ----
# CIE 1931 2-degree table values (typed from memory; the standard table at 5 nm steps).
CIE = {450: (0.3362, 0.0380, 1.7721), 500: (0.0049, 0.3230, 0.2720), 550: (0.4334, 0.9950, 0.0087),
       600: (1.0622, 0.6310, 0.0008), 650: (0.2835, 0.1070, 0.0000)}


def xy(xyz):
    return xyz[:2] / xyz.sum()


def test_cmf_fit_matches_cie_table_values():
    for lam, ref in CIE.items():
        assert A.cie1931_cmf(lam) == pytest.approx(ref, abs=0.015), lam


def test_cmf_white_points():
    lam = np.arange(360.0, 831.0, 1.0)
    c = A.cie1931_cmf(lam)
    assert xy(c.sum(0)) == pytest.approx([1 / 3, 1 / 3], abs=0.001)            # equal-energy white E
    assert xy((c * A.planck(lam, 6500.0)[:, None]).sum(0)) == pytest.approx([0.3135, 0.3236], abs=0.0015)  # Planckian 6500 K
    assert xy((c * A.planck(lam, 2856.0)[:, None]).sum(0)) == pytest.approx([0.4476, 0.4074], abs=0.0015)  # CIE illuminant A


def test_rec709_matrix_from_primaries():
    m = A.xyz_to_rec709_matrix()
    iec = [[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]]   # IEC 61966-2-1
    assert m == pytest.approx(np.array(iec), abs=6e-4)
    inv = A.rec709_to_xyz_matrix()
    assert xy(inv @ np.ones(3)) == pytest.approx(list(A.D65_XY), abs=1e-6)
    for i, p in enumerate(A.REC709_PRIMARIES):
        assert xy(inv[:, i]) == pytest.approx(list(p), abs=1e-6)


def test_spec_coefficients_follow_the_spectral_laws():
    a = ap()
    r, g, b = a["rayleigh_scattering_per_m"]
    assert r == pytest.approx(b * (440 / 680) ** 4, rel=0.02) and g == pytest.approx(b * (440 / 550) ** 4, rel=0.02)
    oz = A.ozone_cross_section(list(A.REF_RGB_NM))
    n = a["ozone_absorption_per_m"][1] / oz[1]
    assert oz * n == pytest.approx(a["ozone_absorption_per_m"], rel=0.01)       # table reproduces all three


def test_spectral_weights_white_balance_and_sampling():
    lam16 = np.linspace(400, 700, 16)
    w = A.spectral_weights(lam16, 5772.0)
    assert np.ones(16) @ w == pytest.approx([1, 1, 1])                         # the Sun is white
    # a Rayleigh-blue spectrum: 16 bins against 1 nm integration over 360 to 830 nm, chromaticity within 0.01
    fine = np.arange(360.0, 831.0, 1.0)
    def chrom(lam, f):
        x = (A.cie1931_cmf(lam) * (A.planck(lam, 5772.0) * f(lam))[:, None]).sum(0)
        return xy(x)
    f = lambda l: (440.0 / l) ** 4
    assert chrom(lam16, f) == pytest.approx(chrom(fine, f), abs=0.01)


def test_spectral_mode_needs_fifteen_wavelengths():
    raw = json.load(open(SHOTS[0]))
    raw["atmosphere_pass"]["n_wavelengths"] = 8
    with pytest.raises(ES.SpecError, match="15"):
        ES.validate(raw, require_files=False)
    raw["atmosphere_pass"]["n_wavelengths"] = 16
    raw["atmosphere_pass"]["rayleigh_scattering_per_m"] = [9e-6, 13.5e-6, 33.1e-6]
    with pytest.raises(ES.SpecError, match="lambda"):
        ES.validate(raw, require_files=False)


def test_every_view_is_spectral_with_multiple_scattering():
    for p in SHOTS:
        a = ES.load(p, require_files=False)["atmosphere_pass"]
        assert a["spectral"] and a["n_wavelengths"] >= 15 and a["multiple_scattering"]
        assert a["solar_temperature_k"] == 5772.0


# ---- round 5: multiple scattering ----
def test_multiple_scattering_table_is_finite_non_negative_and_dark_in_deep_shadow(atm):
    hs, mus, psi = atm.ms_table()
    assert np.isfinite(psi).all() and (psi >= 0).all()
    assert np.array_equal(psi[:, 0], np.zeros_like(psi[:, 0]))                   # Sun at the nadir: nothing
    assert (psi[0, -1] > psi[0, len(mus) // 2]).all()                            # more light with the Sun high


def test_multiple_scattering_adds_light_at_the_limb(atm):
    """Sun behind the camera: higher orders add light at every tangent height of the low band. (They do NOT make it
    less blue in this geometry; my first version of this test said so and was wrong: Rayleigh multiple scattering is
    blue too.)"""
    single = A.Atmosphere(ES.validate_atmosphere_pass({**ap(), "multiple_scattering": False}))
    for h in (5.0, 15.0, 25.0):
        o = np.array([0.0, -10.0, 1.0 + h / R_KM]); d = np.array([[0.0, 1.0, 0.0]]); s = np.array([0.0, -1.0, 0.0])
        Sm = atm.integrate(o, d, s, 5.0, 32)[1][0]
        Ss = single.integrate(o, d, s, 5.0, 32)[1][0]
        assert np.all(Sm > Ss)


def test_twilight_ground_gets_more_sky_light_with_higher_orders(atm):
    single = A.Atmosphere(ES.validate_atmosphere_pass({**ap(), "multiple_scattering": False}))
    mu = np.array([-0.08])                                                         # Sun 4.6 deg below the horizon
    assert np.all(atm.sky_irradiance(mu)[0] > 1.15 * single.sky_irradiance(mu)[0])


# ---- round 5: night-side floor, lens softness, clouds in the pass ----
def test_night_mask_is_zero_by_day_and_one_by_night():
    m = A.night_mask(np.array([1.0, 0.05, 0.0, -0.1, -1.0]))
    assert m[0] == 0.0 and m[1] == 0.0 and 0.0 < m[2] < 1.0 and m[3] == 1.0 and m[4] == 1.0


def test_night_side_floor_is_stated_and_only_on_the_dark_side():
    v = ES.load(SHOTS[0], require_files=False)
    v["render"]["width"], v["render"]["height"] = 64, 36
    v["atmosphere_pass"] = {**v["atmosphere_pass"], "night_side_floor": 0.0, "sky_irradiance": False,
                            "clouds_in_pass": False}
    a = A.compute(v)["sky"]
    assert np.array_equal(a, np.zeros_like(a))
    v["atmosphere_pass"]["night_side_floor"] = 0.05
    b = A.compute(v)["sky"]
    assert b.max() <= 0.05 + 1e-12


def test_lens_blur_keeps_energy_and_zero_is_identity():
    img = np.zeros((21, 21, 3)); img[10, 10] = 1.0
    assert np.array_equal(A.lens_blur(img, 0.0), img)
    out = A.lens_blur(img, 0.8)
    assert out.sum() == pytest.approx(3.0) and out[10, 10, 0] < 1.0


def test_cloud_cover_reproduces_the_shader(tmp_path):
    from PIL import Image
    g = np.zeros((8, 16), dtype=np.uint8); g[:, 8:] = 255                         # east half (u > 0.5) fully cloudy
    v = ES.load(SHOTS[0], require_files=False)
    Image.fromarray(g).save(tmp_path / ES.DATA_FILES[v["maps"]["clouds"]], format="TIFF")   # NASA's cloud map is a TIFF
    cc = A.CloudCover(v, str(tmp_path))
    c = v["clouds"]
    q = np.array([[0.0, 1.0, 0.0], [0.0, -1.0, 0.0]])                             # lon +90 (u 0.75), lon -90 (u 0.25)
    al = cc.alpha(q)
    assert al[0] == pytest.approx(ES.cloud_alpha_from_grey(1.0, c)) and al[0] > 0.9 and al[1] == 0.0


def test_clouds_in_the_pass_are_lit_whiter_than_the_ground(atm):
    """Low Sun (10 deg): sunlight reaching the 9.6 km cloud shell has passed through far less air than sunlight
    reaching the ground, so its colour is closer to neutral."""
    mu = np.array([math.sin(math.radians(10.0))])
    g = atm.to_rgb_t(atm.sun_transmittance(np.array([R_KM]), mu)[0])
    c = atm.to_rgb_t(atm.sun_transmittance(np.array([R_KM * 1.0015]), mu)[0])
    assert c[2] / c[0] > g[2] / g[0] and c[2] / c[0] > 0.8


def test_clouds_in_pass_refuses_procedural_detail():
    raw = json.load(open(SHOTS[0]))
    raw["atmosphere_pass"]["clouds_in_pass"] = True
    raw["clouds"]["detail_strength"] = 0.3
    with pytest.raises(ES.SpecError, match="clouds_in_pass"):
        ES.validate(raw, require_files=False)


def test_cloud_cover_matches_a_partial_value(tmp_path):
    """Map value 0.5: alpha follows the documented transfer curve (earth_spec.cloud_alpha_from_grey), as the Cycles shader."""
    from PIL import Image
    v = ES.load(SHOTS[0], require_files=False)
    Image.fromarray(np.full((8, 16), 128, dtype=np.uint8)).save(tmp_path / ES.DATA_FILES[v["maps"]["clouds"]], format="TIFF")
    c = v["clouds"]
    want = ES.cloud_alpha_from_grey(128 / 255, c)
    assert 0.0 < want < 1.0
    assert A.CloudCover(v, str(tmp_path)).alpha(np.array([[1.0, 0.0, 0.0]]))[0] == pytest.approx(want, rel=1e-9)


def test_cloud_transfer_curve_in_both_modes_and_at_its_ends():
    c = {"gamma": 1.0, "contrast_lo": 0.03, "contrast_hi": 0.85, "opacity": 0.5, "density": 0.0}
    f = ES.cloud_alpha_from_grey
    assert f(0.0, c) == 0.0 and f(0.03, c) == 0.0 and f(0.85, c) == pytest.approx(0.5) and f(1.0, c) == pytest.approx(0.5)
    assert f(0.44, c) == pytest.approx(0.25)                                        # linear in between: (0.44 - 0.03) / 0.82 x 0.5
    d = {**c, "density": 2.0}
    assert f(0.85, d) == pytest.approx(1.0 - math.exp(-2.0)) and f(0.0, d) == 0.0   # optical-depth form
    vals = [f(x / 20.0, c) for x in range(21)]
    assert vals == sorted(vals)                                                      # monotonic


def test_stratospheric_aerosol_layer():
    """Round 5: the background stratospheric aerosol layer has the stated optical depth at 550 nm and makes the
    limb's 12 km stratum near-neutral when the Sun is ahead near the horizon (without it the stratum above the warm
    layer is deep blue from Rayleigh scattering and ozone along the tangent path)."""
    a = A.Atmosphere(ES.validate_atmosphere_pass(ap()))
    h = np.linspace(0.0, 100.0, 20001)
    lam550 = np.argmin(np.abs(a.lam - 550.0))
    tau = np.trapezoid(a.strat(h) * a.bS[lam550], h)
    assert tau == pytest.approx(0.005 * (550.0 / a.lam[lam550]) ** 1.5, rel=0.01)
    none = A.Atmosphere(ES.validate_atmosphere_pass({**ap(), "strat_aerosol_optical_depth": 0.0}))
    sun = np.array([0.0, math.cos(math.radians(1.0)), math.sin(math.radians(1.0))])
    o = np.array([0.0, -1.2, 1.0 + 12.0 / R_KM]); d = np.array([[0.0, 1.0, 0.0]])
    S = a.integrate(o, d, sun, 5.0, 32)[1][0]; S0 = none.integrate(o, d, sun, 5.0, 32)[1][0]
    assert 0.8 <= S[2] / S[0] <= 1.2 and S0[2] / S0[0] > 1.4


def test_disc_inscatter_scale_lowers_the_disc_centre_and_leaves_the_limb():
    """Round 6 (art-directed veil control): scale 1 is the round-5 pass exactly; a lower scale removes in-scatter from rays that
    end on the ground in proportion to cos(view-to-normal)^power, so the disc centre loses most and the limb keeps all."""
    v = ES.load(SHOTS[0], require_files=False)
    v["render"]["width"], v["render"]["height"] = 96, 54
    v["atmosphere_pass"] = {**v["atmosphere_pass"], "clouds_in_pass": False, "disc_inscatter_scale": 1.0}
    base = A.compute(v)
    v["atmosphere_pass"] = {**v["atmosphere_pass"], "disc_inscatter_scale": 0.5, "disc_inscatter_power": 2.0}
    lowered = A.compute(v)
    assert np.array_equal(base["T"], lowered["T"]) and np.array_equal(base["coverage"], lowered["coverage"])
    assert (lowered["S"] <= base["S"] + 1e-15).all()
    hit = base["coverage"] >= 1.0
    ys, xs = np.nonzero(hit)
    cy, cx = int(ys.mean()), int(xs.mean())
    ratio_centre = lowered["S"][cy, cx].sum() / base["S"][cy, cx].sum()
    assert 0.45 < ratio_centre < 0.62                                 # about the scale at the sub-camera point
    # rays that miss the ground (the limb band and the sky) are not touched at all
    miss = base["coverage"] <= 0.0
    assert np.array_equal(base["S"][miss], lowered["S"][miss])
    # the nearest-the-edge ground pixel keeps more of its in-scatter than the centre pixel
    d2 = (ys - cy) ** 2 + (xs - cx) ** 2
    ey, ex = ys[np.argmax(d2)], xs[np.argmax(d2)]
    ratio_edge = lowered["S"][ey, ex].sum() / max(base["S"][ey, ex].sum(), 1e-30)
    assert ratio_edge > ratio_centre


def test_cloud_interpolation_catmull_rom_is_sharper_and_stays_inside_the_map_range(tmp_path):
    from PIL import Image
    g = np.zeros((8, 16), dtype=np.uint8); g[:, 8:] = 255
    v = ES.load(SHOTS[0], require_files=False)
    Image.fromarray(g).save(tmp_path / ES.DATA_FILES[v["maps"]["clouds"]], format="TIFF")
    lin = A.CloudCover(v, str(tmp_path))
    v2 = {**v, "clouds": {**v["clouds"], "interpolation": "catmull_rom"}}
    cat = A.CloudCover(v2, str(tmp_path))
    c = v["clouds"]
    lon = np.radians(np.linspace(-6.0, 6.0, 41))                      # across the step at lon 0 (u = 0.5), on the equator
    q = np.stack([np.cos(lon), np.sin(lon), np.zeros_like(lon)], axis=1)
    a_lin, a_cat = lin.alpha(q), cat.alpha(q)
    top = ES.cloud_alpha_from_grey(1.0, c)
    assert a_cat.min() >= -1e-12 and a_cat.max() <= top + 1e-12       # no overshoot past the map's own range
    width = lambda a: ((a > 0.1 * top) & (a < 0.9 * top)).sum()      # samples inside the 10 to 90 per cent rise
    assert width(a_cat) <= width(a_lin)
    with pytest.raises(ES.SpecError, match="interpolation"):
        ES.validate({**json.load(open(SHOTS[0])), "clouds": {**json.load(open(SHOTS[0]))["clouds"], "interpolation": "lanczos"}},
                    require_files=False)


def test_round_six_keys_may_be_left_out_and_then_change_nothing():
    raw = json.load(open(SHOTS[0]))
    for k in ES.ATMOSPHERE_PASS_DEFAULTS:
        raw["atmosphere_pass"].pop(k, None)
    out = ES.validate(raw, require_files=False)["atmosphere_pass"]
    assert out["disc_inscatter_scale"] == 1.0 and out["disc_inscatter_power"] == 2.0
