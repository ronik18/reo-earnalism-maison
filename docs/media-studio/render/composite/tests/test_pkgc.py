"""Package C: shots 15, 16 and 19 on the round-8g plates PL-4 and PL-5 at 4K. Crop and Lanczos only (a window may drift past the plate's own black
edge); the unit carries the required strings; every text 24 px from the visible edge at 8-bit luma 6; cap height at 390 px at least 6 px; at
most five items; the insets are captioned 'schematic, not to scale'; the rock never moves in shot 19; numbers on screen are the plan's."""
import copy
import re
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import pkgc as Q        # noqa: E402
import limbshots as L   # noqa: E402

PLATES = Q.ROOT / "production/audiovisual/earth-stops/media/plates-4k-second-host-20261218"
pytestmark = pytest.mark.skipif(not (PLATES / "pl-04.png").exists(), reason="the 4K plates are not in this checkout")
EXPECT = {15: ("PL-4", 169), 16: ("PL-4", 362), 19: ("PL-5", 279)}
PLAN_NUMBERS = {"6,378 km", "6,357 km", "about 21 km"}


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()


@pytest.fixture(scope="module", params=sorted(EXPECT))
def spec(request):
    return Q.load(request.param)


def clone(s):
    return copy.deepcopy(s)


def test_plate_frames_and_zoom_limit_follow_the_review(spec):
    pid, nf = EXPECT[spec["shot"]]
    assert spec["plate"]["id"] == pid and int(spec["frames"]) == nf and spec["plate"]["max_zoom"] == 1.1
    assert Q.spec_problems(spec) == []
    bad = clone(spec)
    bad["plate"]["move"]["keys"][1]["zoom"] = 1.3
    assert any("zoom" in p for p in Q.spec_problems(bad))
    bad = clone(spec)
    bad["plate"]["sha256"] = "0" * 64
    assert any("sha256" in p for p in Q.spec_problems(bad))
    bad = clone(spec)
    bad["plate"]["move"]["keys"][1]["centre"][0] = 0.9              # the window would reach far past the kept black
    assert any("leaves the plate" in p for p in Q.spec_problems(bad))


def test_unit_has_the_required_credit_strings_and_refuses_a_missing_one(spec):
    lines = " ".join(spec["unit"]["lines"])
    assert "rendered from satellite data, not a live view or a photograph" in " ".join(lines.split())
    assert ("night side lightened" in lines) == (spec["plate"]["id"] == "PL-5")
    bad = clone(spec)
    bad["unit"]["lines"] = [ln for ln in bad["unit"]["lines"] if "photograph" not in ln]
    assert any("required" in p for p in Q.spec_problems(bad))


def test_cues_sit_on_the_plan_row_and_timing_legibility_and_rows_pass(spec):
    assert Q.timing_problems(spec) == [] and Q.legibility_problems(spec) == []
    d = Q.densest(spec)
    assert d["most_items_at_any_frame"] <= 5 and d["items"] <= 5 and d["words"] >= 5
    nf = int(spec["frames"])
    assert max(c["t"] for c in spec["cues"] if c.get("text")) <= int(spec["frames"]) / 24 - 1.75 + 1e-6     # a text cue keeps its reading tail


def test_placement_passes_on_sampled_frames_and_refuses_a_text_over_the_limb(spec):
    nf = int(spec["frames"])
    frames = [0, nf // 2, nf - 1]
    assert Q.placement_problems(spec, frames) == []
    bad = clone(spec)
    bad["unit"]["xy"] = [700, 500]                                  # on the globe
    bad["unit"]["align"] = "centre"
    assert any("within 24 px" in p for p in Q.placement_problems(bad, frames))


def test_overlay_free_pixels_are_the_plate_resample_exactly(spec):
    nf = int(spec["frames"])
    r = Q.integrity(spec, [0, nf // 3, 2 * nf // 3, nf - 1])
    assert r["differing_pixels"] == 0 and r["max_diff"] == 0 and r["free_pixels"] > 0


def test_a_window_inside_the_plate_equals_the_lanes_own_picture_layer(spec):
    s = clone(spec)
    s["plate"]["move"]["keys"] = [{"t": 0.0, "zoom": 1.04, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 1.04, "centre": [0.5, 0.5]}]
    a, b = Q.plate_layer(s, 3).astype(int), L.plate_layer(s, 3).astype(int)
    d = np.abs(a - b)
    assert d.max() <= 1 and (d > 0).sum() < 2000                    # the same Lanczos call; a float box shifted by the black kept past the edge moves a few rounding steps by one level


def test_the_plate_border_is_black_so_the_kept_black_is_the_plates_own(spec):
    assert Q.border_max(spec) == 0


def test_no_text_calls_the_picture_an_observation_and_plan_strings_are_on_screen_word_for_word(spec):
    texts = Q.element_texts(spec)
    for k, v in texts.items():
        if k != "cap":
            assert not any(w in v.lower() for w in ("live", "observed", "photograph", "nasa", "noaa"))
    for c in spec["cues"]:
        if c.get("text"):
            assert c["text"] in texts.values()
    bad = clone(spec)
    next(e for e in bad["elements"] if e["type"] == "text")["lines"] = ["a live view"]
    assert Q.spec_problems(bad)


def test_numbers_on_screen_are_only_the_plans(spec):
    nums = {v for v in Q.element_texts(spec).values() if re.search(r"\d", v) and v != spec["case_tag"]}      # the case tag's own "2" is the plan's
    assert nums <= PLAN_NUMBERS


def test_the_insets_are_captioned_schematic_and_the_plate_carries_the_true_flattening():
    for n in (16, 19):
        s = Q.load(n)
        assert any("schematic, not to scale" in v for v in Q.element_texts(s).values())
        bad = clone(s)
        for e in bad["elements"]:
            if e["type"] == "text":
                e["lines"] = [ln.replace("schematic, not to scale", "to scale") for ln in e["lines"]]
        assert any("schematic" in p for p in Q.spec_problems(bad))
    s = Q.load(16)
    ins = s["inset"]
    assert ins["a"] > ins["b"] and (ins["a"] - ins["b"]) / ins["a"] > 0.05          # exaggerated, only inside the captioned inset


def test_shot_19_the_rock_never_moves_and_the_sea_goes_equator_then_poles():
    s = Q.load(19)
    nf = int(s["frames"])
    rr0 = Q.sea_fields(s, 0.0)[4]
    for t in (2.0, 5.0, 8.0, nf / 24 - 0.1):
        assert np.array_equal(Q.sea_fields(s, t)[4], rr0)                            # the rock's radius at every angle, at every time
    assert Q.sigma(s, 0.0) == 0.0
    assert Q.sigma(s, Q.cue(s, "then") - 0.05) > 0.9                                  # heaped at the equator before it starts to move
    assert Q.sigma(s, nf / 24 - 0.05) < -0.9                                          # slid toward the poles at the end
    ts = [Q.cue(s, k) for k in ("heap", "less", "then", "tend", "poles", "land")]
    assert ts == sorted(ts)


def test_shot_19_dial_drops_quickly_and_the_labels_come_on_their_cues_and_the_first_retires():
    s = Q.load(19)
    dial = next(e for e in s["elements"] if e["type"] == "dial")
    assert Q.dial_value(s, dial, Q.cue(s, "faster") - 0.1) == 1.0
    assert Q.dial_value(s, dial, Q.cue(s, "faster") + 1.0) < 0.2
    names = {p["key"]: p["alpha"] for p in Q.text_prims(s, int(s["frames"]) / 24 - 0.05)}
    assert names["land0"] > 0.99 and names["less0"] < 0.05


def test_shot_15_the_tile_shrinks_into_the_kit_tag_then_the_tag_stands():
    s = Q.load(15)
    t_spin = Q.cue(s, "spin")
    assert not any(p.get("part") == "tag" for p in Q.text_prims(s, t_spin + 0.2))
    assert any(p.get("part") == "tag" for p in Q.text_prims(s, t_spin + Q.SHRINK_S + 0.01))
    e = next(e for e in s["elements"] if e["type"] == "tile")
    assert Q.tile_state(s, e, t_spin + Q.SHRINK_S + 0.01)[0] >= 0.999
    dial = next(e for e in s["elements"] if e["type"] == "dial")
    assert Q.dial_value(s, dial, Q.cue(s, "slowly") - 0.1) == 1.0
    assert 0.4 < Q.dial_value(s, dial, int(s["frames"]) / 24) < 0.8                    # falls slowly, no figures on it


def test_the_case_label_is_on_screen_on_every_frame(spec):
    nf = int(spec["frames"])
    tile = next((e for e in spec["elements"] if e["type"] == "tile"), None)
    for i in range(nf):
        t = i / 24
        tag = any(p.get("part") == "tag" and p["alpha"] > 0.999 for p in Q.text_prims(spec, t))
        in_tile = tile is not None and Q.tile_state(spec, tile, t)[1] > 0.999 and Q.tile_state(spec, tile, t)[0] < 0.999
        shrinking = tile is not None and 0.001 < Q.tile_state(spec, tile, t)[0] < 0.999
        assert tag or in_tile or shrinking, i


def test_extended_black_is_counted_and_only_beyond_the_plate(spec):
    assert Q.extended_black_px(spec, 0) > 0
    s = clone(spec)
    s["plate"]["move"]["keys"] = [{"t": 0.0, "zoom": 1.04, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 1.04, "centre": [0.5, 0.5]}]
    assert Q.extended_black_px(s, 3) == 0
