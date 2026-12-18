"""R02 Sun shape (round 8d, README "Earth scene, round 8d: R02 Sun shape"): the optional limb-aligned Sun roll-off
`limb_atmosphere.sun_bloom_across_limb_sigma_sun_radii`. OFF unless a shot sets it (no shot file sets it: the proof did not pass);
off, the Sun composite is the committed one bit for bit. numpy only, synthetic Sun images, no tables."""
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
from test_limb_round8 import SHOTS, raw  # noqa: E402
import hashlib  # noqa: E402

KEY = LS.SUN_ACROSS_KEY


def r02(**la):
    r = raw("ref-r02")
    r["limb_atmosphere"].update(la)
    return ES.validate(r, require_files=False)


def synthetic_sun(H=120, W=200, cx=100.3, cy=60.7, a=9.0, b=2.5):
    """A flattened, reddening disc like the refracted Sun layer (semi-axes a, b px), RGB."""
    y, x = np.mgrid[:H, :W] + 0.5
    q = ((x - cx) / a) ** 2 + ((y - cy) / b) ** 2
    lum = np.where(q < 1.0, 1.0 - 0.6 * (1.0 - np.sqrt(np.maximum(1.0 - q, 0.0))), 0.0) * 1e3
    return lum[..., None] * np.array([1.0, 0.6, 0.35])[None, None, :]


def test_no_shot_file_sets_the_sun_shape_key():
    for f in os.listdir(SHOTS):
        if f.endswith(".json"):
            # round 9 (README): PL-7 is the one shot that sets it (the round 8c to 8f Sun layer, ruling 3); every other shot leaves it off
            assert (KEY in (raw(f[:-5]).get("limb_atmosphere") or {})) == (f[:-5] in ("pl-07",)), f


def test_sun_shape_key_is_validated():
    assert r02(**{KEY: 0.3})["limb_atmosphere"][KEY] == 0.3
    for bad in ({KEY: 0.0}, {KEY: 2.5}, {KEY: "0.3"}, {KEY: True},
                {KEY: 0.6},                                            # more than the along-limb sigma (0.5 in the shot)
                {KEY: 0.3, "sun_bloom_weight": 0.0}, {KEY: 0.3, "draw_sun": False}):
        with pytest.raises(ES.SpecError):
            r02(**copy.deepcopy(bad))
    r = raw("ref-r03"); r["limb_atmosphere"][KEY] = 0.3                 # R03 draws no Sun
    with pytest.raises(ES.SpecError):
        ES.validate(r, require_files=False)


# Durable baseline (round 8e; was git HEAD, which after a commit is the code under test): sha256 of the float64 bytes that
# limb_atmosphere.py AS IT WAS at commit 4ebcabf4 (before this key) gives on the synthetic Sun below, and its table cache key; made on
# x86_64 Linux, Python 3.13.18, numpy 2.5.3. The exact check is the supported x86-64 runtime's; another CPU architecture may differ in
# the last bits (about 1e-11), and no tolerance is added for that.
BASE_4EBCABF4 = {"sun_bloom": "194a8749bf9a15cdf433fa1aeedee2356615216c0e05ebaba46e5527058048dd",
                 "sun_and_glare": "e0ffd7e694ff779fbf8a3ec465a8f000361fb700c6600f6c3d0f21838dd6e1c8", "cache_key": "eb62c3e5f3b9b6b7f616"}


def _digest(a):
    return hashlib.sha256(np.ascontiguousarray(a, dtype=np.float64).tobytes()).hexdigest()


def test_off_is_the_committed_sun_composite_bit_for_bit():
    v = r02()
    sun = synthetic_sun()
    v_small = {**v, "render": {**v["render"], "width": sun.shape[1], "height": sun.shape[0]}}
    assert _digest(LA.sun_bloom(sun, v_small)) == BASE_4EBCABF4["sun_bloom"]
    assert _digest(LA.sun_and_glare(v_small, sun)) == BASE_4EBCABF4["sun_and_glare"]


def test_tables_do_not_depend_on_the_sun_shape_key():
    v0, v1 = r02(), r02(**{KEY: 0.25})
    k0 = LA.LimbAtmosphere(v0["atmosphere_pass"], v0["limb_atmosphere"]).cache_key()
    k1 = LA.LimbAtmosphere(v1["atmosphere_pass"], v1["limb_atmosphere"]).cache_key()
    assert k0 == k1 == BASE_4EBCABF4["cache_key"]


def test_anisotropic_blur_keeps_energy_and_has_its_stated_widths():
    H, W = 160, 240
    img = np.zeros((H, W, 3)); img[80, 120] = [1.0, 2.0, 3.0]
    ang = math.radians(20.0); t = np.array([math.cos(ang), math.sin(ang)])
    out = LA.anisotropic_blur_fft(img, 12.0, 3.0, t)
    assert np.allclose(out.sum((0, 1)), [1.0, 2.0, 3.0], rtol=1e-9)
    y, x = np.mgrid[:H, :W]
    w = out[..., 0] / out[..., 0].sum()
    dx, dy = x - (w * x).sum(), y - (w * y).sum()
    along = dx * t[0] + dy * t[1]; across = -dx * t[1] + dy * t[0]
    assert abs(math.sqrt((w * along ** 2).sum()) - 12.0) < 0.05
    assert abs(math.sqrt((w * across ** 2).sum()) - 3.0) < 0.05
    # equal sigmas = the isotropic blur
    sun = synthetic_sun()
    assert np.allclose(LA.anisotropic_blur_fft(sun, 7.0, 7.0, t), LA.gaussian_blur_fft(sun, 7.0), rtol=0, atol=1e-9 * sun.max())


def test_limb_tangent_follows_the_planet_edge_in_the_r02_frame():
    """The tangent from the closest-approach gradient against the edge found by bisection on the ground test at two columns."""
    v = r02()
    t = ES.frame_time_s(v, 1)
    M = AP.scaled_frame(v, t)
    o = M @ np.array(v["camera"]["position"], dtype=np.float64)

    def rt(x, y):
        d = AP.pixel_dirs(v, np.array([x]), np.array([y])).reshape(-1, 3) @ M.T
        tc = -(d @ o) / np.einsum('ij,ij->i', d, d)
        return float(np.linalg.norm(o + tc[0] * d[0]))

    def edge_row(x, lo=400.0, hi=900.0):
        assert rt(x, lo) > 1.0 > rt(x, hi)
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if rt(x, mid) > 1.0 else (lo, mid)
        return 0.5 * (lo + hi)

    x0, y0 = 1258.5, 660.3
    tv = LA.limb_tangent_at(v, x0, y0)
    slope = (edge_row(x0 + 60) - edge_row(x0 - 60)) / 120.0
    assert abs(math.degrees(math.atan2(tv[1], tv[0]) - math.atan(slope))) < 0.1
    assert abs(np.linalg.norm(tv) - 1.0) < 1e-12


def test_limb_aligned_roll_off_flattens_along_the_tangent():
    v = r02(**{KEY: 0.25, "sun_bloom_sigma_sun_radii": 0.8, "sun_bloom_weight": 0.8})
    # a small round source on a crop at the shot's pixel scale (22.5 px per Sun radius): any flattening comes from the kernel
    sun = synthetic_sun(H=240, W=320, cx=160.3, cy=120.7, a=3.0, b=3.0)
    iso = {**v, "limb_atmosphere": {k: x for k, x in v["limb_atmosphere"].items() if k != KEY}}
    a, b = LA.sun_bloom(sun, v), LA.sun_bloom(sun, iso)
    assert np.allclose(a.sum((0, 1)), sun.sum((0, 1)), rtol=1e-6)          # energy kept
    lum = sun @ LA.W709; yy, xx = np.nonzero(lum > 0); w = lum[yy, xx]
    t = LA.limb_tangent_at(v, (xx * w).sum() / w.sum() + 0.5, (yy * w).sum() / w.sum() + 0.5)
    y, x = np.mgrid[:sun.shape[0], :sun.shape[1]] + 0.5

    def spread(img):
        w = img[..., 0] / img[..., 0].sum()
        dx, dy = x - (w * x).sum(), y - (w * y).sum()
        return (math.sqrt((w * (dx * t[0] + dy * t[1]) ** 2).sum()), math.sqrt((w * (-dx * t[1] + dy * t[0]) ** 2).sum()))

    sa, sc = spread(a)
    ia, ic = spread(b)
    assert abs(ia - ic) < 0.05 * ia                                      # isotropic stays round
    assert sa > 2.0 * sc and abs(sa - ia) < 0.05 * ia                    # along unchanged, across narrowed
