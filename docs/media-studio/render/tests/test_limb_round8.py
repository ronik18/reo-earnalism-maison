"""Round 8 (17 December 2026): the spectral multiple-scattering limb model (limb_atmosphere.py, limb_spec.py) for R02, R03,
PL-7 and PL-8 only. numpy only, no Blender, no data directory; small tables so the file runs in well under a minute.
Physical sanity on small inputs (energy bounds, transmittance monotonic with path, a flat spectrum is neutral, the
twilight colour order with height, ozone and aerosol columns, refraction and the soft shadow edge, the refracted Sun behind
the air), the art-directed kernels, determinism and the table cache, and that the disc views are unchanged."""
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
import earth_spec as ES  # noqa: E402
import atmosphere_pass as A  # noqa: E402
import limb_atmosphere as LA  # noqa: E402
import limb_spec as LS  # noqa: E402

SHOTS = os.path.join(RENDER, "shots")
LIMB_SHOTS = {"ref-r02", "ref-r03", "pl-07", "pl-08"}
SMALL_AP = {"lut_r": 32, "lut_mu": 128, "lut_samples": 64, "ms_lut_r": 8, "ms_lut_mu": 16, "ms_dirs": 16, "view_samples": 16}


def raw(name):
    with open(os.path.join(SHOTS, name + ".json"), encoding="utf-8") as fh:
        return json.load(fh)


def small_spec(name, **la):
    r = raw(name)
    r["atmosphere_pass"] = {**r["atmosphere_pass"], **SMALL_AP, "clouds_in_pass": False}
    # small specs are cloud-free (clouds_in_pass off), so the round 12 Sun-behind-the-cloud-shell key goes with the shell
    base = {k: x for k, x in r["limb_atmosphere"].items() if k != "sun_cloud_occlusion"}
    r["limb_atmosphere"] = {**base, "n_wavelengths": 8, "table_cache": False, **la}
    return ES.validate(r, require_files=False)


def make_atm(**la):
    v = small_spec("ref-r03", **la)
    return LA.LimbAtmosphere(v["atmosphere_pass"], v["limb_atmosphere"])


@pytest.fixture(scope="module")
def atm():
    return make_atm()


# ---------------- selection and the disc views ----------------
def test_only_the_four_limb_views_select_the_limb_model():
    seen = set()
    for f in sorted(os.listdir(SHOTS)):
        if not f.endswith(".json"):
            continue
        v = ES.load(os.path.join(SHOTS, f), require_files=False)
        if v["limb_atmosphere"] is not None:
            seen.add(v["name"])
            assert v["limb_atmosphere"]["model"] == "spectral_ms_v8"
    assert seen == LIMB_SHOTS


def test_limb_block_requires_every_key_and_refuses_bad_values():
    r = raw("ref-r03")
    for k in LS.LIMB_KEYS:
        r2 = copy.deepcopy(r); r2["limb_atmosphere"].pop(k)
        with pytest.raises(ES.SpecError):
            ES.validate(r2, require_files=False)
    for k, bad in (("model", "other"), ("n_wavelengths", 4), ("aerosol_tau_550", -0.1), ("refraction_bending_rad", 0.5),
                   ("draw_sun", 1), ("star_air_lum_hi", 0.0), ("extra", 1)):
        r2 = copy.deepcopy(r); r2["limb_atmosphere"][k] = bad
        with pytest.raises(ES.SpecError):
            ES.validate(r2, require_files=False)
    r2 = copy.deepcopy(r); r2["atmosphere_pass"]["multiple_scattering"] = False
    with pytest.raises(ES.SpecError):
        ES.validate(r2, require_files=False)


def test_disc_views_atmosphere_is_unchanged_from_round_seven():
    """The fixture was computed with the round-7 atmosphere_pass.py and earth_spec.py (git HEAD before round 8) at 48 x 27 on
    R01 and PL-3, clouds out of the pass; the round-8 code must give the same arrays exactly."""
    ref = np.load(os.path.join(HERE, "data", "disc_views_round7_48x27.npz"))
    for name in ("ref-r01", "pl-03"):
        v = ES.load(os.path.join(SHOTS, name + ".json"), require_files=False)
        assert v["limb_atmosphere"] is None
        v["render"]["width"], v["render"]["height"] = 48, 27
        v["atmosphere_pass"] = {**v["atmosphere_pass"], "clouds_in_pass": False}
        r = A.compute(v)
        for k in ("T", "S", "Ts", "sky", "coverage"):
            assert np.array_equal(r[k], ref[f"{name}_{k}"]), (name, k)


# ---------------- spectral ----------------
def test_flat_spectrum_is_neutral_and_spectral_sampling_is_stated(atm):
    assert atm.lam.size == 8 and atm.lam[0] == 380.0 and atm.lam[-1] == 700.0
    for c in (0.05, 0.37, 1.0):
        rgb = atm.to_rgb_t(np.full(atm.lam.size, c))
        assert np.allclose(rgb, c, atol=1e-12)
    assert np.allclose(atm.W.sum(0), 1.0)
    for name in LIMB_SHOTS:
        assert ES.validate(raw(name), require_files=False)["limb_atmosphere"]["n_wavelengths"] >= 8


def test_ozone_column_is_the_stated_dobson_units(atm):
    """Ozone-only vertical optical depth equals column x cross-section (300 DU, 2.6867e20 molecules per m2 per DU)."""
    e = np.linspace(0.0, atm.top, 20001); h = 0.5 * (e[1:] + e[:-1])
    _, _, rO = atm.densities(h)
    tau = (rO[:, None] * atm.bO).sum(0) * (atm.top / 20000)
    want = 300.0 * LA.DU_MOLECULES_M2 * A.ozone_cross_section(atm.lam)
    assert np.allclose(tau, want, rtol=2e-3)
    i = int(np.argmin(np.abs(atm.lam - 600.0)))
    assert 0.025 < tau[i] < 0.045                              # Chappuis band: about 0.03 at 600 nm for 300 DU


def test_aerosol_optical_depth_and_angstrom_law(atm):
    e = np.linspace(0.0, atm.top, 20001); h = 0.5 * (e[1:] + e[:-1])
    _, rM, _ = atm.densities(h)
    tau = (rM[:, None] * atm.bMe).sum(0) * (atm.top / 20000)
    tau550 = np.interp(550.0, atm.lam, tau)
    assert tau550 == pytest.approx(0.10, rel=0.01)
    assert tau[0] / tau[-1] == pytest.approx((700.0 / 380.0) ** 1.3, rel=1e-6)
    assert np.allclose(atm.bMs, 0.95 * atm.bMe)


# ---------------- energy and transmittance ----------------
def test_energy_bounds_on_rays_and_sky_light(atm):
    o = np.array([0.0, 0.0, 1.063])
    a = np.radians(np.linspace(0.0, 40.0, 41))
    d = np.stack([np.cos(a), np.zeros_like(a), -np.sin(a)], -1)
    s = np.array([math.cos(math.radians(20.5)), 0.0, -math.sin(math.radians(20.5))])
    T, S, Ts, hit, _ = atm.integrate_ch(o, d, s, 1.0, 16)
    assert (T >= 0).all() and (T <= 1).all() and (S >= 0).all() and (Ts >= 0).all() and (Ts <= 1).all()
    alb = atm.ap["ms_ground_albedo"]
    for mu in (0.1, 0.3, 0.6, 1.0):
        sky = atm.sky_irradiance(np.array([mu]))[0]
        tdir = atm.to_rgb_t(atm.sun_transmittance(np.array([atm.R]), np.array([mu]))[0])
        assert (sky > 0).all()
        assert (sky <= mu * (1.0 - tdir) / (1.0 - alb) + 1e-12).all(), (mu, sky, tdir)


def test_sunlight_transmittance_falls_with_path_length(atm):
    mus = np.linspace(1.0, -0.05, 300)
    for h in (0.5, 5.0, 20.0):
        t = atm.sun_transmittance(np.full(mus.size, atm.R + h), mus)
        assert (np.diff(t, axis=0) <= 1e-12).all(), h          # longer (lower) paths never transmit more, at any wavelength
        assert (t[-1] < t[0]).all()
    o = np.array([0.0, 0.0, 1.063])
    hs = np.array([40.0, 30.0, 20.0, 10.0, 5.0, 1.0])
    a = np.arccos((1.0 + hs / atm.R) / 1.063)
    d = np.stack([np.cos(a), np.zeros_like(a), -np.sin(a)], -1)
    T, _, _, _, _ = atm.integrate_ch(o, d, np.array([1.0, 0, 0]), 1.0, 16)
    assert (np.diff(T, axis=0) < 0).all()                     # lower tangent = longer, denser path = less light through


def test_twilight_colour_order_with_height_at_a_fixed_sun_depression(atm):
    """Sun 0.4 deg below the limb, straight ahead: the limb runs red (low) to blue (high)."""
    o = np.array([0.0, 0.0, 1.063])
    a0 = math.acos(1.0 / 1.063)
    s = np.array([math.cos(a0 + math.radians(0.4)), 0.0, -math.sin(a0 + math.radians(0.4))])
    hs = np.array([4.0, 8.0, 14.0, 20.0, 30.0, 40.0])
    a = np.arccos((1.0 + hs / atm.R) / 1.063)
    d = np.stack([np.cos(a), np.zeros_like(a), -np.sin(a)], -1)
    _, S, _, _, _ = atm.integrate(o, d, s, 5.0, 16)
    ci = (S[:, 0] - S[:, 2]) / (S[:, 0] + S[:, 2])
    assert (np.diff(ci[:5]) < 0).all(), ci                    # 4 to 30 km: red to blue (above 30 km the blue no longer deepens)
    assert ci[0] > 0.5 and ci[-2] < -0.3 and ci[-1] < -0.3


def test_multiple_scattering_adds_light_most_in_the_shadowed_lower_air(atm):
    o = np.array([0.0, 0.0, 1.063])
    a0 = math.acos(1.0 / 1.063)
    s = np.array([math.cos(a0 + math.radians(6.0)), 0.0, -math.sin(a0 + math.radians(6.0))])
    hs = np.array([2.0, 30.0])
    a = np.arccos((1.0 + hs / atm.R) / 1.063)
    d = np.stack([np.cos(a), np.zeros_like(a), -np.sin(a)], -1)
    _, Sm, _, _, _ = atm.integrate_ch(o, d, s, 1.0, 16)
    _, S1, _, _, _ = atm.integrate_ch(o, d, s, 1.0, 16, ms=False)
    assert (Sm >= S1 - 1e-15).all()
    gain = Sm.sum(1) / np.maximum(S1.sum(1), 1e-30)
    assert gain[0] > gain[1] >= 1.0


# ---------------- refraction, the Sun's size, the Sun ----------------
def test_refraction_lights_the_geometric_shadow_with_a_soft_edge():
    on = make_atm()
    off = make_atm(refraction_bending_rad=0.0)
    r = np.array([on.R + 5.0])
    mh = on._mu_h(r)[0]
    def mu_at(elev_deg):
        return np.array([math.sin(math.asin(mh) + math.radians(elev_deg))])
    red = -1
    assert on.sun_transmittance(r, mu_at(-0.35))[0, red] > 0.0         # lit by refraction below the geometric horizon
    assert off.sun_transmittance(r, mu_at(-0.35))[0, red] == 0.0        # (the disc's lower limb is 0.27 deg below its centre)
    assert on.sun_transmittance(r, mu_at(-3.0))[0, red] == 0.0
    el = np.linspace(-0.5, 0.5, 41)
    t = np.array([off.sun_transmittance(r, mu_at(e))[0, red] for e in el])
    assert (np.diff(t) >= -1e-12).all()
    assert ((t > 0) & (t < 0.9 * t.max())).sum() >= 5                    # the Sun's angular size gives a soft edge, not a step


def test_sun_is_behind_the_air_reddened_at_its_base_and_flattened():
    v = small_spec("ref-r02")
    atm = LA.LimbAtmosphere(v["atmosphere_pass"], v["limb_atmosphere"])
    img, n = LA.sun_layer(v, atm, ss=2)
    assert n > 50
    ys, xs = np.nonzero(img.sum(-1) > 0)
    th, ground, _, _ = LA.sun_geometry(v, atm, xs + 0.5, ys + 0.5)
    assert not ground.any()                                             # no Sun where the ray ends on the planet
    height, width = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
    assert height < 0.9 * width                                         # refraction flattens the low Sun
    top = img[ys.min():ys.min() + 3].reshape(-1, 3); bot = img[ys.max() - 2:ys.max() + 1].reshape(-1, 3)
    top = top[top.sum(1) > 0].mean(0); bot = bot[bot.sum(1) > 0].mean(0)
    assert bot[0] * top[1] > top[0] * bot[1] and bot.sum() < top.sum()   # the base is redder (R/G) and dimmer, by the air alone


# Changed in kind in round 8 part 2: R02's halo is now wider (r0 3 Sun radii, beta 1.1, for the red glow's reach), so about
# 17 per cent of its energy lands outside the frame. The conservation check (more than 95 per cent kept) now runs on the
# round 8a halo shape (r0 1, beta 1.6, weight 0.95); R02's own halo is checked to keep at least 80 per cent and to fall off.
@pytest.mark.parametrize("halo, keep", [({"glare_halo_r0_sun_radii": 1.0, "glare_halo_beta": 1.6, "glare_halo_weight": 0.95}, 0.95),
                                        ({}, 0.80)])
def test_glare_kernel_conserves_its_stated_energy_and_falls_off(halo, keep):
    v = small_spec("ref-r02", **halo)
    v["render"]["width"], v["render"]["height"] = 192, 108
    sun = np.zeros((108, 192, 3)); sun[54, 96] = (1000.0, 500.0, 100.0)
    g = LA.glare(sun, v)
    k = LA.glare_kernel_fft(108, 192, 5.0, v["limb_atmosphere"])
    assert k[0, 0].real == pytest.approx(v["limb_atmosphere"]["glare_strength"], rel=1e-9)      # kernel sum = the stated strength
    frac = g.sum((0, 1)) / (v["limb_atmosphere"]["glare_strength"] * sun.sum((0, 1)))
    assert np.all(frac <= 1.0 + 1e-9) and np.all(frac > keep)          # what leaves the frame is the halo's far tail only
    row = g[54, 96:, 0]
    assert (np.diff(row[:40]) <= 1e-9).all()


def test_star_visibility_hides_stars_where_the_air_is_brighter():
    la = small_spec("pl-08")["limb_atmosphere"]
    lum = np.array([0.0, la["star_air_lum_lo"], 0.5 * (la["star_air_lum_lo"] + la["star_air_lum_hi"]), la["star_air_lum_hi"], 1.0])
    vis = LA.star_visibility(np.repeat(lum[:, None], 3, 1), la)
    assert vis[0] == 1.0 and vis[1] == pytest.approx(1.0) and vis[-1] == 0.0 and vis[-2] == pytest.approx(0.0)
    assert (np.diff(vis) <= 0).all()


# ---------------- determinism and the cache ----------------
def test_two_builds_are_bit_identical_and_the_disk_cache_returns_the_same_tables(tmp_path):
    v = small_spec("ref-r03", table_cache=True)
    a1 = LA.LimbAtmosphere(v["atmosphere_pass"], v["limb_atmosphere"])
    p1, hit1 = a1.load_or_build(str(tmp_path))
    a2 = LA.LimbAtmosphere(v["atmosphere_pass"], v["limb_atmosphere"])
    p2, hit2 = a2.load_or_build(str(tmp_path))
    assert p1 == p2 and not hit1 and hit2
    a3 = LA.LimbAtmosphere(v["atmosphere_pass"], v["limb_atmosphere"]); a3.load_or_build(None)
    for x in (a1, a2):
        assert np.array_equal(x.lut(), a3.lut()) and np.array_equal(x.ms_table()[2], a3.ms_table()[2])
        assert np.array_equal(x._sky[1], a3._sky[1])
    o = np.array([0.0, 0.0, 1.063]); s = np.array([1.0, 0.0, -0.33]); s /= np.linalg.norm(s)
    a = np.radians(np.linspace(18.0, 22.0, 9))
    d = np.stack([np.cos(a), np.zeros_like(a), -np.sin(a)], -1)
    outs = [x.integrate(o, d, s, 5.0, 16) for x in (a1, a2, a3)]
    for k in range(3):
        assert np.array_equal(outs[0][k], outs[1][k]) and np.array_equal(outs[0][k], outs[2][k])
    other = small_spec("ref-r03", table_cache=True, aerosol_tau_550=0.2)
    assert LA.LimbAtmosphere(other["atmosphere_pass"], other["limb_atmosphere"]).cache_key() != a1.cache_key()
