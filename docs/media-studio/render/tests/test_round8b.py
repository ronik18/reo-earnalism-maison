"""Round 8 part 2 (disc views and limb views): hue-limited surface grade, PL-6 sea ice from the 2002 ice file, ordered
dither, PL-13 cloud fade, timing-v3 frame counts, the trace cache, and the limb tone map / Sun keys."""
import copy
import hashlib
import json
import os
import re
import sys

import numpy as np
import pytest

RENDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RENDER)
import atmosphere_pass as AP  # noqa: E402
import derive_sea_ice as DSI  # noqa: E402
import earth_spec as ES  # noqa: E402
import limb_atmosphere as LA  # noqa: E402

SHOTS = os.path.join(RENDER, "shots")
DATA = os.environ.get("EARTH_DATA_DIR", "")
needs_data = pytest.mark.skipif(not (DATA and os.path.isdir(DATA)), reason="EARTH_DATA_DIR not set: the NASA files are not in the repository")
LIMB = ("ref-r02", "ref-r03", "pl-07", "pl-08")


def raw(name):
    return json.load(open(os.path.join(SHOTS, name + ".json"), encoding="utf-8"))


def shot(name):
    return ES.validate(raw(name), require_files=False)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_scene_spec import base  # noqa: E402  (the minimal valid spec)


# ---- item 1: hue-limited surface grade ----
def test_hue_keys_need_hue_limited_and_are_bounded():
    v = base(); v["surface"] = {"desert_saturation": 0.9}
    with pytest.raises(ES.SpecError):
        ES.validate(v, require_files=False)
    v["surface"] = {"hue_limited": True, "water_value": 20.0}
    with pytest.raises(ES.SpecError):
        ES.validate(v, require_files=False)
    v["surface"] = {"hue_limited": True, "water_value": 3.5}
    assert ES.validate(v, require_files=False)["surface"]["water_value"] == 3.5


def test_hue_grade_acts_on_its_own_band_only():
    sf = shot("ref-r01")["surface"]
    h = np.array([0.084, 0.25, 0.60, 0.084]); s = np.full(4, 0.6); val = np.full(4, 0.2); w = np.array([0, 0, 0, 1.0])
    a, g = ES.hue_band_weights(h)
    assert a[0] == 1.0 and g[0] == 0.0 and g[1] == 1.0 and a[1] == 0.0 and a[2] == g[2] == 0.0
    h2, s2, v2 = ES.hue_grade_hsv(h, s, val, w, sf)
    assert s2[0] == pytest.approx(0.6 * sf["desert_saturation"]) and v2[0] == pytest.approx(0.2 * sf["desert_value"])   # desert: less chroma
    assert v2[1] == pytest.approx(0.2 * sf["vegetation_value"]) and h2[1] == pytest.approx(0.25 + sf["vegetation_hue_shift"])
    assert s2[2] == pytest.approx(min(1.0, 0.6 * sf["saturation"])) and v2[2] == pytest.approx(0.2 * sf["value"])     # other hues: the base grade
    assert v2[3] == pytest.approx(v2[0] * sf["water_value"]) and s2[3] == pytest.approx(s2[0] * sf["water_saturation"])   # water mask only


def test_disc_views_use_the_hue_limited_grade_and_limb_views_do_not():
    for f in sorted(os.listdir(SHOTS)):
        n = f[:-5]
        if not n.startswith(("mv-", "pl-", "ref-")):          # measure-flattening and move-r01 are older test shots
            continue
        v = shot(n)
        if n in LIMB or n in ("ref-r05", "ref-r06"):           # R05 and R06 pass and keep their round 7 grade
            assert not v["surface"]["hue_limited"], n
        elif n == "pl-10":                                     # round 8e (S7): the water lift is off on PL-10 only (the mask marks snow)
            sf = v["surface"]
            assert sf["hue_limited"] and sf["water_value"] == 1.0 and sf["water_saturation"] == 1.0, n
        else:
            assert v["surface"]["hue_limited"] and v["surface"]["water_value"] > 1.0, n
    assert "water_mask" in ES.required_files(shot("ref-r01"))


# ---- item 2: PL-6 sea ice ----
def test_ice_record_is_pinned_in_the_script_and_assets_md():
    text = open(os.path.join(RENDER, "assets.md"), encoding="utf-8").read()
    for s in (DSI.ICE_URL, DSI.ICE_SHA256, f"{DSI.ICE_BYTES:,}", "2048 x 1024"):
        assert s in text, s
    assert DSI.ICE_URL.startswith("https://assets.science.nasa.gov/") and DSI.ICE_SIZE == (2048, 1024)
    assert (DSI.ICE_MIN_CHANNEL, DSI.ICE_MAX_SPREAD, DSI.ICE_MIN_LAT_N) == (200, 40, 50.0)
    assert "not a measured June extent" in text


def test_ice_rule_bright_neutral_and_poleward_only_and_over_water_only():
    H, W = 32, 64                                      # rows 0..7 are poleward of 45 N... row centres at 90 - (i + 0.5) * 5.625
    ice = np.zeros((H, W, 3), dtype=np.uint8); ice[:] = (0, 10, 66)        # open ocean navy
    ice[:6, :] = (250, 250, 250)                       # white, 87 to 59 N
    ice[6, :] = (250, 250, 250)                        # white at 53.4 N: still poleward of 50 N
    ice[7, :] = (250, 250, 250)                        # white at 47.8 N: equatorward, not ice
    ice[2, :8] = (250, 200, 150)                       # bright but not neutral (tan): not ice
    m = DSI.ice_pixels(ice)
    assert m[:7, 8:].all() and not m[7:].any() and not m[2, :8].any()
    day = np.full((H * 2, W * 2, 3), 40, dtype=np.uint8)
    water = np.zeros((H * 2, W * 2), dtype=np.uint8); water[:, W:] = 255         # right half water
    out, c = DSI.composite(day, ice, water)
    assert (c[:, :W] == 0).all() and (out[:, :W] == 40).all()                     # land untouched
    assert c[0, W + 20] == pytest.approx(1.0) and out[0, W + 20, 0] == 250


@needs_data
def test_ice_file_and_derived_map_match_the_record():
    p = os.path.join(DATA, "ice2002", DSI.ICE_FILE)
    b = open(p, "rb").read()
    assert len(b) == DSI.ICE_BYTES and hashlib.sha256(b).hexdigest() == DSI.ICE_SHA256
    assert os.path.isfile(os.path.join(DATA, ES.DATA_FILES["day_8k_june_ice"]))


def test_pl6_uses_the_ice_composite_and_the_dither():
    v = shot("pl-06")
    assert v["maps"]["day"] == "day_8k_june_ice" and v["atmosphere_pass"]["dither_8bit"]
    assert "not a measured June extent" in v["notes"]


def test_ordered_dither_keeps_the_mean_and_breaks_a_flat_step():
    t = AP.bayer_matrix(8)
    assert sorted(((t * 64) - 0.5).astype(int).ravel().tolist()) == list(range(64))
    x = np.full((64, 64, 3), 20.5 / 255.0)
    d = AP.dither_to_8bit(x)
    assert set(np.unique(d).tolist()) == {20, 21} and abs(d.mean() - 20.5) < 0.01
    ramp = np.linspace(20 / 255, 22 / 255, 256)[None, :, None].repeat(16, 0).repeat(3, 2)
    dr = AP.dither_to_8bit(ramp).astype(float)
    assert np.abs(dr - ramp * 255).max() <= 1.0 and abs(dr.mean() - (ramp * 255).mean()) < 0.05


# ---- item 3: PL-13 cloud fade ----
def test_pl13_cloud_cover_ramps_to_zero_between_68_and_72_north_only_there():
    v = shot("pl-13")
    assert v["clouds"]["fade_north_deg"] == [68.0, 72.0]
    f = ES.cloud_fade_north(np.array([60.0, 68.0, 70.0, 72.0, 80.0]), v["clouds"])
    assert f.tolist() == pytest.approx([1.0, 1.0, 0.5, 0.0, 0.0])
    for n in sorted(os.listdir(SHOTS)):
        if n != "pl-13.json" and shot(n[:-5])["layers"]["clouds"]:
            assert not shot(n[:-5])["clouds"].get("fade_north_deg"), n
    c = base(); c["clouds"] = {"fade_north_deg": [72, 68]}
    with pytest.raises(ES.SpecError):
        ES.validate(c, require_files=False)


# ---- item 4: frame counts from the timing file (round 9: timing-v4 plus a 12-frame tail handle) ----
def test_clips_carry_the_timing_v4_frame_counts_and_handle():
    t = json.load(open(os.path.join(RENDER, "..", "..", "..", "production", "audiovisual", "earth-stops", "timing", "timing-v4.json"),
                       encoding="utf-8"))["moving_clips"]
    for mv, n in (("MV-1", 358), ("MV-2", 226), ("MV-3", 418)):
        v = shot(mv.lower())
        assert v["frames"]["end"] - v["frames"]["start"] + 1 == n + 12 and n == t[mv]["frames"], mv
    src = open(os.path.join(RENDER, "author_shots.py"), encoding="utf-8").read()
    assert "timing-v2" not in re.sub(r"#.*", "", src)


# ---- item 5: trace cache ----
def small_clip(name):
    v = shot(name)
    v["render"] = {**v["render"], "width": 96, "height": 54}
    return v


def test_trace_cache_is_off_by_default_and_on_for_the_clips_only():
    assert ES.ATMOSPHERE_PASS_DEFAULTS["trace_cache"] is False and ES.ATMOSPHERE_PASS_DEFAULTS["dither_8bit"] is False
    for n in sorted(os.listdir(SHOTS)):
        ap = shot(n[:-5])["atmosphere_pass"]
        if ap is not None:
            assert ap["trace_cache"] == n.startswith("mv-"), n


@needs_data
@pytest.mark.parametrize("name, f1, f2", [("mv-1", 100, 101), ("mv-2", 50, 51)])
def test_trace_cache_is_bit_identical_on_a_frame_pair(name, f1, f2):
    v = small_clip(name)
    assert v["atmosphere_pass"]["trace_cache"]
    AP._TRACE_CACHE.clear()
    AP.compute(v, f1, data_dir=DATA)
    key = AP._TRACE_CACHE["key"]
    hit = AP.compute(v, f2, data_dir=DATA)
    assert AP._TRACE_CACHE["key"] == key                          # the second frame reused the first frame's traces
    AP._TRACE_CACHE.clear()
    fresh = AP.compute(v, f2, data_dir=DATA)
    for k in hit:
        assert np.array_equal(hit[k], fresh[k]), k                 # bit-identical
    v0 = copy.deepcopy(v); v0["atmosphere_pass"]["trace_cache"] = False
    old = AP.compute(v0, f2, data_dir=DATA)                        # the round 7 path (spin in the trace frame)
    for k in hit:
        assert np.max(np.abs(hit[k] - old[k])) < 1e-9, k           # the spin-free frame differs by rounding only
    AP._TRACE_CACHE.clear()


@needs_data
def test_trace_cache_misses_when_the_sun_moves():
    v = small_clip("mv-1")
    AP._TRACE_CACHE.clear()
    AP.compute(v, 10, data_dir=DATA); k1 = AP._TRACE_CACHE["key"]
    v2 = copy.deepcopy(v); v2["sun"]["direction"] = [0.0, 1.0, 0.0]
    AP.compute(v2, 11, data_dir=DATA)
    assert AP._TRACE_CACHE["key"] != k1
    AP._TRACE_CACHE.clear()


# ---- item 7: limb views ----
def test_max_rgb_shoulder_keeps_hue_and_never_clips():
    la = shot("ref-r03")["limb_atmosphere"]
    assert la["tone_map"] == "max_rgb_shoulder"
    img = np.array([[[0.1, 0.05, 0.01], [10.0, 5.0, 1.0], [1e3, 5e2, 1e2], [0.01, 0.05, 0.2]]])
    y = LA.max_rgb_shoulder(img, 0.0, la)
    assert y.max() <= la["tone_white"] + 1e-12 and (y >= 0).all()
    for i in range(3):                                            # warm pixels keep their channel ratios (no hue shift)
        assert y[0, i, 1] / y[0, i, 0] == pytest.approx(img[0, i, 1] / img[0, i, 0], rel=1e-9)
    assert y[0, 0].max() < y[0, 1].max() < y[0, 2].max()          # monotone in brightness
    assert (LA.srgb_8bit(y) < 250).all()


def test_r02_sun_core_scaled_glare_from_the_unscaled_sun_and_red_base():
    la = shot("ref-r02")["limb_atmosphere"]
    assert la["sun_radiance_scale"] < 0.01 and la["glare_colour_from_base"] and la["sun_bloom_weight"] > 0
    assert la["tone_map"] == "agx"
    pl7 = shot("pl-07")["limb_atmosphere"]
    assert pl7["night_floor_neutral"] and shot("pl-07")["atmosphere_pass"]["night_side_floor"] < 0.02
