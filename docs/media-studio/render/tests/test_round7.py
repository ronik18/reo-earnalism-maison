"""Round 7 (17 December 2026): the new switches and the data repairs. numpy and Pillow only, no Blender, no data directory.
Every new key's default leaves the round-6 behaviour unchanged (checked), and each art-directed key is bounded."""
import copy
import json
import os
import sys

import pytest

np = pytest.importorskip("numpy")
HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.dirname(HERE)
sys.path.insert(0, RENDER)
import earth_spec as ES  # noqa: E402
import atmosphere_pass as A  # noqa: E402

SHOTS = os.path.join(RENDER, "shots")


def small(name, w=96, h=54, **ap):
    v = ES.load(os.path.join(SHOTS, name + ".json"), require_files=False)
    v["render"]["width"], v["render"]["height"] = w, h
    v["atmosphere_pass"] = {**v["atmosphere_pass"], "clouds_in_pass": False, **ap}
    return v


def test_new_keys_have_defaults_and_bounds():
    raw = json.load(open(os.path.join(SHOTS, "ref-r01.json")))
    for k in ("disc_inscatter_limb_cos", "star_ray_extinction_power", "night_side_cloud_floor_scale"):
        raw2 = copy.deepcopy(raw); raw2["atmosphere_pass"].pop(k, None)
        out = ES.validate(raw2, require_files=False)["atmosphere_pass"]
        assert out[k] == ES.ATMOSPHERE_PASS_DEFAULTS[k]
    assert ES.ATMOSPHERE_PASS_DEFAULTS["disc_inscatter_limb_cos"] == 0.0           # 0 = the round-6 cos^power law
    assert ES.ATMOSPHERE_PASS_DEFAULTS["star_ray_extinction_power"] == 1.0         # 1 = stars see T, as before
    assert ES.ATMOSPHERE_PASS_DEFAULTS["night_side_cloud_floor_scale"] == 1.0
    for k, bad in (("disc_inscatter_limb_cos", 0.95), ("star_ray_extinction_power", 0.5), ("night_side_cloud_floor_scale", 1.5)):
        raw2 = copy.deepcopy(raw); raw2["atmosphere_pass"][k] = bad
        with pytest.raises(ES.SpecError):
            ES.validate(raw2, require_files=False)


def test_sun_disc_keys_are_bounded_and_default_to_the_round_six_disc():
    raw = json.load(open(os.path.join(SHOTS, "ref-r02.json")))
    # changed in kind in round 8: R02 no longer uses the Cycles disc (the limb model draws the Sun), so the round-7 R02 values
    # (radiance scale 2e-5, flatten 0.8) are checked on a copy; the bounds and defaults below are unchanged
    assert not ES.validate(raw, require_files=False)["sun_disc"]["enabled"] and raw["limb_atmosphere"]["draw_sun"]
    r7 = {**raw, "sun_disc": {"enabled": True, "radiance_scale": 2e-5, "flatten": 0.8}}
    assert ES.validate(r7, require_files=False)["sun_disc"]["radiance_scale"] == 2e-5 < 1e-3
    assert 0.3 <= ES.validate(r7, require_files=False)["sun_disc"]["flatten"] < 1.0
    d = ES.validate({**raw, "sun_disc": {"enabled": True}}, require_files=False)["sun_disc"]
    assert d["radiance_scale"] == 1.0 and d["flatten"] == 1.0
    for k, bad in (("radiance_scale", 0.0), ("radiance_scale", 2.0), ("flatten", 0.1), ("flatten", 1.2)):
        with pytest.raises(ES.SpecError):
            ES.validate({**raw, "sun_disc": {"enabled": True, k: bad}}, require_files=False)


def test_limb_cos_gives_a_flat_disc_scale_with_no_ring_and_leaves_the_limb():
    """A pale ring inside the limb came from the cos^2 weight (the scale vanished toward the limb). With limb_cos the scale holds up to
    cos(view, normal) = limb_cos and only the last sliver blends back to 1; rays that miss the planet are untouched."""
    base = A.compute(small("ref-r01", disc_inscatter_scale=1.0, disc_inscatter_limb_cos=0.0))
    flat = A.compute(small("ref-r01", disc_inscatter_scale=0.2, disc_inscatter_limb_cos=0.12))
    assert np.array_equal(base["T"], flat["T"]) and (flat["S"] <= base["S"] + 1e-15).all()
    hit = base["coverage"] >= 1.0
    ys, xs = np.nonzero(hit)
    cy, cx = ys.mean(), xs.mean()
    r = np.sqrt(hit.sum() / np.pi)
    ratio = flat["S"].sum(-1) / np.maximum(base["S"].sum(-1), 1e-30)
    rr = np.hypot(ys - cy, xs - cx) / r
    ring = ratio[ys, xs][(rr > 0.5) & (rr < 0.9)]
    assert ring.max() < 0.2 * 1.001 + 0.02 and ring.min() > 0.2 - 0.02             # flat at the scale between 0.5 and 0.9 of the radius
    miss = base["coverage"] <= 0.0
    assert np.array_equal(base["S"][miss], flat["S"][miss])


def test_star_extinction_power_hides_background_behind_the_air_and_leaves_the_ground():
    v = small("pl-08", 64, 36, clouds_in_pass=False)
    res = A.compute(v)
    comb = np.full((36, 64, 3), 2.0); emit = np.zeros((36, 64, 3))
    a = A.composite(comb, emit, res, None, 1.0)
    b = A.composite(comb, emit, res, None, 6.0)
    hit = res["coverage"] >= 1.0
    bg = (res["coverage"] <= 0.0) & (res["T"].max(-1) < 0.9)
    assert bg.any() and hit.any()
    assert np.array_equal(a[hit], b[hit])                              # ground pixels unchanged
    assert (b[bg] < a[bg]).all()                                        # background seen through air is dimmer
    assert np.allclose(A.composite(comb, emit, res, None, 1.0), A.composite(comb, emit, res), atol=0)   # power 1 = the old composite


def test_night_cloud_floor_scale_dims_only_the_cloud_floor(tmp_path):
    from PIL import Image
    v = small("ref-r05", clouds_in_pass=True, night_side_cloud_floor_scale=1.0)
    v["layers"]["clouds"] = True
    Image.fromarray(np.full((8, 16), 255, dtype=np.uint8)).save(tmp_path / ES.DATA_FILES[v["maps"]["clouds"]], format="TIFF")
    full = A.compute(v, data_dir=str(tmp_path))
    v2 = copy.deepcopy(v); v2["atmosphere_pass"]["night_side_cloud_floor_scale"] = 0.25
    dim = A.compute(v2, data_dir=str(tmp_path))
    cl = full["cloud_alpha"] > 0.99
    assert cl.any() and full["sky"][cl].max() > 0
    floor_only = cl & np.isclose(full["sky"].max(-1), 0.02, rtol=1e-3)          # pure floor pixels (no lit sky scatter on top)
    drop = (full["sky"] - dim["sky"])[floor_only]
    assert floor_only.any() and drop.max() == pytest.approx(0.75 * 0.02, abs=1e-9) and drop.min() > 0.01   # the 0.02 floor falls to 0.005 (a few edge pixels blend)
    assert (dim["sky"][cl] <= full["sky"][cl] + 1e-15).all()                   # never brighter; lit scatter is kept
    assert np.array_equal(full["T"], dim["T"]) and np.array_equal(full["S"], dim["S"])


def test_table_cache_is_bit_identical_and_off_by_default():
    assert A.CACHE_TABLES is False or os.environ.get("EARTH_ATMOSPHERE_CACHE") == "1"
    v = small("pl-03", 48, 27)
    ref = A.compute(v, cache_tables=False)
    first = A.compute(v, cache_tables=True)
    second = A.compute(v, cache_tables=True)
    for k in ("T", "S", "Ts", "sky", "coverage"):
        assert np.array_equal(ref[k], first[k]) and np.array_equal(ref[k], second[k]), k
    assert len(A._ATM_CACHE) >= 1
    key = json.dumps(v["atmosphere_pass"], sort_keys=True)
    assert A._ATM_CACHE[key]._lut is not None and A._ATM_CACHE[key]._ms is not None


def test_derive_day_repair_removes_the_polar_wedge_and_the_edge_step():
    from PIL import Image
    import derive_day_8k as D
    h, w = 1200, 2000
    a = np.zeros((h, w, 3), dtype=np.uint8); a[:] = (2, 5, 20)
    a[:35, 1500:, :] = 120                                            # grey wedge in the top right, over dark ocean
    a[600:700, :100] = (30, 60, 20); a[600:700, 100:] = (2, 5, 20)    # a coast that reaches the left edge only
    a[600:700, -3:] = (2, 5, 20)
    im = D.repair_seam(Image.fromarray(a), wedge_rows=382, blend=40)
    b = np.asarray(im).astype(float)
    lum = b @ np.array([0.2126, 0.7152, 0.0722])
    assert lum[:42].max() < 40                                         # wedge gone (figures scale with the image size)
    step_before = np.abs(a[600:700, 0].astype(float) - a[600:700, -1]).mean()
    step_after = np.abs(b[600:700, 0] - b[600:700, -1]).mean()
    assert step_after < 0.35 * step_before + 1                           # the two edges now meet near their mean
    assert np.array_equal(np.asarray(im)[600:700, 500:900], a[600:700, 500:900])    # nothing changed away from the seam
