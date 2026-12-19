"""Round 8f (README "Earth scene, round 8f"): the second, brightness-capped water mask (registry `water_mask_capped`; no shot uses it:
the PL-10 proof did not hold the Siberia box), the authoring step reproducing every shot file byte for byte, and the shot files that
match their delivered plates (PL-10 round 8e, PL-13 round 8)."""
import hashlib
import json
import os
import shutil
import sys

import pytest

np = pytest.importorskip("numpy")
HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.dirname(HERE)
sys.path.insert(0, RENDER)
import derive_water_mask as DWM  # noqa: E402
import earth_spec as ES  # noqa: E402

SHOTS = os.path.join(RENDER, "shots")
DATA = os.environ.get("EARTH_DATA_DIR", "")
needs_data = pytest.mark.skipif(not (DATA and os.path.isdir(DATA)), reason="EARTH_DATA_DIR not set: the NASA files are not in the repository")
CAPPED_DECODED_SHA256 = "7a7b54cde8f060a9687c56ed68815fe87fbaf1528c5a3b71c6b5c36b6f2a7f15"   # assets.md 0.7
PINNED_DECODED_SHA256 = "14f0fc7f93fb1fdd6536b1d93e269cc82638d178bdb24f8b53caaeed86526313"   # assets.md 0.6, unchanged


def raw(name):
    return json.load(open(os.path.join(SHOTS, name + ".json"), encoding="utf-8"))


def test_authoring_step_leaves_every_shot_file_byte_identical(tmp_path, monkeypatch):
    import author_shots as A
    out = tmp_path / "shots"
    shutil.copytree(SHOTS, out)
    before = {f: (out / f).read_bytes() for f in os.listdir(out)}
    monkeypatch.setattr(A, "OUT", str(out))
    assert A.main() == 0
    after = {f: (out / f).read_bytes() for f in os.listdir(out)}
    assert sorted(after) == sorted(before)                                 # no new file
    changed = [f for f in before if after[f] != before[f]]
    assert changed == [], changed
    written = {s["name"] + ".json" for s in A.SHOTS + A.PLATES + A.PLATES6 + A.CLIPS}
    assert written <= set(before) and "pl-10.json" in written and "pl-13.json" in written


def test_capped_mask_is_registered_and_selectable_per_shot():
    assert ES.DATA_FILES["water_mask_capped"] == "water_mask_capped.png"
    assert ES.DATA_FILES["water_mask"] == "water_mask.png"                 # the pinned mask keeps its name and file
    r = raw("pl-10"); r["maps"]["water_mask"] = "water_mask_capped"; r["surface"]["water_value"] = 3.5
    v = ES.validate(r, require_files=False)
    assert v["maps"]["water_mask"] == "water_mask_capped"
    assert "water_mask_capped" in ES.required_files(v) and "water_mask" not in ES.required_files(v)
    r["maps"]["water_mask"] = "night"
    with pytest.raises(ES.SpecError):
        ES.validate(r, require_files=False)


def test_no_shot_uses_the_capped_mask_and_default_files_are_unchanged():
    for f in sorted(os.listdir(SHOTS)):
        if f.endswith(".json"):
            v = ES.validate(raw(f[:-5]), require_files=False)
            assert v["maps"]["water_mask"] == "water_mask", f
            assert "water_mask_capped" not in ES.required_files(v), f


def test_mask_rule_without_the_cap_is_unchanged_and_the_cap_only_removes():
    rng = np.random.default_rng(8)
    rgb = rng.integers(0, 256, size=(64, 96, 3), dtype=np.uint8)
    rgb[:8] = (2, 5, 20)                                                   # open water on the BMNG map
    rgb[8:16] = (163, 174, 182)                                            # January snow (passes the colour rule)
    a = rgb.astype(np.int16); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    want = ((b - r) >= 14) & (b >= g - 3) & ((b - r) >= 0.35 * (g - r) + 10)
    assert np.array_equal(DWM.water_mask(rgb), want)
    capped = DWM.water_mask(rgb, 100)
    assert np.array_equal(capped, want & (a.max(-1) <= 100))
    assert capped[:8].all() and want[8:16].all() and not capped[8:16].any()


def test_pl10_and_pl13_match_their_delivered_plates():
    p10, p13 = raw("pl-10"), raw("pl-13")
    assert p10["surface"]["water_value"] == 1.0 and p10["surface"]["water_saturation"] == 1.0   # round 8e plate (plates5)
    assert p13["maps"] == {"day": "day_8k", "clouds": "clouds"}                               # round 8 plate (plates4)
    assert "dither_8bit" not in p13["atmosphere_pass"] and p13["surface"]["water_value"] == 3.5


@needs_data
def test_capped_mask_file_is_the_recorded_derivation():
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    m = np.asarray(Image.open(os.path.join(DATA, ES.DATA_FILES["water_mask_capped"])))
    assert m.shape == (4096, 8192) and hashlib.sha256(m.tobytes()).hexdigest() == CAPPED_DECODED_SHA256
    pinned = np.asarray(Image.open(os.path.join(DATA, ES.DATA_FILES["water_mask"])))
    assert hashlib.sha256(pinned.tobytes()).hexdigest() == PINNED_DECODED_SHA256
