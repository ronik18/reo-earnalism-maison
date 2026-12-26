"""Round 12 (README "Earth scene, round 12"), PL-7 after the round 11 attribute review: three optional keys, each absent or false in
every other shot and bit for bit the round 11 behaviour when absent.
- limb_atmosphere.glare_halo_colour_from_disc (M1): the glare halo and the column under the Sun take the whole disc's colour.
- limb_atmosphere.sun_cloud_occlusion (M2): the Sun's own rays are dimmed by the cloud shell where they cross it.
- atmosphere_pass.dither_blue_noise (L2): a blue-noise 8-bit threshold in place of the ordered Bayer one.
numpy only, small frames, a stand-in cloud cover (no data directory, no Blender)."""
import copy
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
from test_limb_round8 import SHOTS, raw  # noqa: E402

HALO, OCCL = LS.GLARE_HALO_DISC_KEY, LS.SUN_CLOUD_KEY


def shot_names():
    return sorted(f[:-5] for f in os.listdir(SHOTS) if f.endswith(".json"))


def test_only_pl07_sets_the_round12_keys():
    for n in shot_names():
        r = raw(n)
        la = r.get("limb_atmosphere") or {}
        ap = r.get("atmosphere_pass") or {}
        mine = n == "pl-07"
        assert (la.get(HALO) is True) == mine, n
        assert (la.get(OCCL) is True) == mine, n
        assert (ap.get("dither_blue_noise") is True) == mine, n
        if not mine and r.get("atmosphere_pass") is not None:
            assert ES.validate(copy.deepcopy(r), require_files=False)["atmosphere_pass"]["dither_blue_noise"] is False, n


def test_keys_are_validated():
    r = raw("pl-07")
    v = ES.validate(copy.deepcopy(r), require_files=False)
    assert v["limb_atmosphere"][HALO] and v["limb_atmosphere"][OCCL] and v["atmosphere_pass"]["dither_blue_noise"]
    for key in (HALO, OCCL):
        r2 = copy.deepcopy(r); r2["limb_atmosphere"][key] = "yes"
        with pytest.raises(ES.SpecError):
            ES.validate(r2, require_files=False)
        r2 = copy.deepcopy(r); r2["limb_atmosphere"][key] = False         # false is the same as absent
        assert key not in ES.validate(r2, require_files=False)["limb_atmosphere"]
    r2 = copy.deepcopy(r); r2["limb_atmosphere"]["glare_core_colour_from_disc"] = False
    with pytest.raises(ES.SpecError, match=HALO):
        ES.validate(r2, require_files=False)
    r2 = copy.deepcopy(r); r2["atmosphere_pass"]["clouds_in_pass"] = False
    with pytest.raises(ES.SpecError, match=OCCL):
        ES.validate(r2, require_files=False)
    r2 = copy.deepcopy(r); r2["atmosphere_pass"]["dither_8bit"] = False
    with pytest.raises(ES.SpecError, match="dither_blue_noise"):
        ES.validate(r2, require_files=False)


def small(name="pl-07", drop=(), W=192, H=108):
    r = raw(name)
    for k in drop:
        r["limb_atmosphere"].pop(k, None)
    v = ES.validate(r, require_files=False)
    return {**v, "render": {**v["render"], "width": W, "height": H}}


def fake_sun(H=108, W=192):
    """A small reddened disc: the lowest rows deep red, the top pale, as the refracted Sun."""
    img = np.zeros((H, W, 3))
    for y in range(50, 58):
        f = (y - 50) / 7.0
        img[y, 120:126] = [1.0, 0.9 - 0.85 * f, 0.8 - 0.8 * f]
    return img * 1000.0


def test_halo_key_absent_is_bit_identical_and_present_uses_the_disc_colour():
    sun = fake_sun()
    v0 = small(drop=(HALO,))
    vf = small()
    vf = {**vf, "limb_atmosphere": {**vf["limb_atmosphere"], HALO: False}}
    a, b = LA.sun_and_glare(v0, sun), LA.sun_and_glare(vf, sun)
    assert np.array_equal(a, b)
    c = LA.sun_and_glare(small(), sun)
    assert not np.array_equal(a, c)
    assert (c @ LA.W709).sum() == pytest.approx((a @ LA.W709).sum(), rel=1e-9)          # recolouring keeps luminance
    # far from the disc everything is glare (halo and column): its chromaticity is the whole disc's
    dc = LA.disc_chromaticity(sun)
    far = c[5:20, 20:60].reshape(-1, 3).sum(0)
    far = far / (far @ LA.W709)
    assert np.allclose(far, dc, rtol=1e-2)          # the core and bloom tails leave a trace of the other colour
    bc = LA.base_chromaticity(sun)
    far0 = a[5:20, 20:60].reshape(-1, 3).sum(0)
    # round 13 put the Sun at the frame centre, so this region is nearer the disc: its core leaves up to 2 per cent of the disc's colour
    assert not np.allclose(far0 / (far0 @ LA.W709), dc, rtol=0.1) and np.allclose(far0 / (far0 @ LA.W709), bc, rtol=2.5e-2)


def test_column_follows_the_halo_key():
    sun = fake_sun()
    v = small()
    col0 = LA.sun_column(sun, small(drop=(HALO,)))
    col1 = LA.sun_column(sun, v)
    assert np.allclose(col0 @ LA.W709, col1 @ LA.W709, rtol=1e-12, atol=0)
    s = col1.reshape(-1, 3).sum(0)
    assert np.allclose(s / (s @ LA.W709), LA.disc_chromaticity(sun), rtol=1e-9)


def test_cache_key_ignores_the_display_only_keys():
    v0 = small(drop=(HALO, OCCL))
    v1 = small()
    ap0 = {**v0["atmosphere_pass"], "dither_blue_noise": False}
    k0 = LA.LimbAtmosphere(ap0, v0["limb_atmosphere"]).cache_key()
    k1 = LA.LimbAtmosphere(v1["atmosphere_pass"], v1["limb_atmosphere"]).cache_key()
    assert k0 == k1


class HalfCover:
    """Stand-in for atmosphere_pass.CloudCover: alpha 0.5 everywhere."""
    def __init__(self, v, base):
        pass

    def alpha(self, q):
        return np.full(q.shape[0], 0.5)


def test_sun_cloud_occluder(monkeypatch, tmp_path):
    monkeypatch.setenv("EARTH_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(AP, "CloudCover", HalfCover)
    v = small()
    rc = float(v["clouds"]["shell_radius"])
    f = LA.sun_cloud_occluder(v)
    o = np.array([0.0, 0.0, 1.0 + 400.0 / 6378.137])
    ro = float(np.linalg.norm(o))
    out = []
    for rt in (rc - 0.0005, rc + 0.0005):
        c = rt / ro                                           # tangent point pt with (pt - o) perpendicular to pt
        pt = rt * np.array([np.sqrt(1.0 - c * c), 0.0, c])
        d = (pt - o)[None, :]
        dn = d[0] / np.linalg.norm(d[0])
        out.append((np.linalg.norm(o + (-(dn @ o)) * dn), f(o, d, None)[0]))
    (r_lo, t_lo), (r_hi, t_hi) = out
    assert r_lo < rc < r_hi
    assert t_lo == pytest.approx(0.25) and t_hi == 1.0         # two crossings at alpha 0.5; above the shell untouched
    monkeypatch.delenv("EARTH_DATA_DIR")
    with pytest.raises(ValueError):
        LA.sun_cloud_occluder(v)


def test_blue_noise_matrix():
    m = AP.blue_noise_matrix()
    assert m.shape == (64, 64)
    assert np.array_equal(np.sort(m.ravel()), (np.arange(4096) + 0.5) / 4096.0)      # every rank once
    assert np.array_equal(m, AP.blue_noise_matrix())
    AP._BLUE_NOISE.clear()
    assert np.array_equal(m, AP.blue_noise_matrix())                                 # deterministic from the seed
    F = np.abs(np.fft.fft2(m - m.mean())) ** 2
    f = np.fft.fftfreq(64); r = np.hypot(f[:, None], f[None, :])
    assert F[(r > 0) & (r < 0.15)].mean() < 0.01 * F[r > 0.35].mean()                 # blue: little low-frequency energy
    assert F[r > 0].max() < 100.0 * F[r > 0].mean()                                   # no periodic peak (Bayer: thousands)


def test_blue_noise_dither_keeps_the_mean_and_the_bayer_path_is_unchanged():
    x = np.full((128, 128, 3), 0.3 / 255.0)
    q = AP.dither_to_8bit_blue(x).astype(float)
    assert q.mean() == pytest.approx(0.3, abs=1e-3)
    assert set(np.unique(q)) == {0.0, 1.0}
    g = np.linspace(0, 1, 300)[None, :, None] * np.ones((40, 1, 3))
    b = AP.dither_to_8bit(g)
    t = np.tile(AP.bayer_matrix(8), (40 // 8 + 1, 300 // 8 + 1))[:40, :300, None]
    assert np.array_equal(b, np.clip(np.floor(g * 255.0 + t), 0, 255).astype(np.uint8))
