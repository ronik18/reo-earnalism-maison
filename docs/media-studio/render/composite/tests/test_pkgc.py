"""Package C: shots 8, 15, 16, 19, 49, 50 and 54 on the round-8g plates PL-3, PL-4, PL-5 and PL-12 at 4K. Crop and Lanczos only (a window may drift past the plate's own black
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
EXPECT = {8: ("PL-3", 234), 15: ("PL-4", 169), 16: ("PL-4", 362), 19: ("PL-5", 279), 49: ("PL-12", 234), 50: ("PL-12", 362), 54: ("PL-3", 358)}
PLAN_NUMBERS = {"6,378 km", "6,357 km", "about 21 km", "1,674 km/h", "1,184 km/h", "0", "altitude 35,786 km", "23 h 56 min"}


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
    bad["unit"]["xy"] = [960, 390] if spec["plate"]["id"] == "PL-12" else [700, 500]          # on the globe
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
        in_tile = tile is not None and Q.tile_state(spec, tile, t)[1] > 0.999 and Q.tile_state(spec, tile, t)[0] < 1.0 - 1e-9
        shrinking = False
        assert tag or in_tile or shrinking, i


def test_extended_black_is_counted_and_only_beyond_the_plate(spec):
    assert Q.extended_black_px(spec, 0) > 0
    s = clone(spec)
    s["plate"]["move"]["keys"] = [{"t": 0.0, "zoom": 1.04, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 1.04, "centre": [0.5, 0.5]}]
    assert Q.extended_black_px(s, 3) == 0


# ------------------------------------------------------------------ groups 2 and 3
def test_the_plan_lookup_shim_reads_the_zero_padded_row_of_shot_8():
    p = Q.plan_for(8)
    assert "| 8 | T1 Plate" in p.read_text(encoding="utf-8")
    assert Q.plan_for(54) == Q.RU.PLAN


def test_shot_08_arrows_follow_the_cosine_and_the_chart_starts_at_zero():
    s = Q.load(8)
    arr = {e["id"]: e for e in s["elements"] if e["type"] == "eastarrow"}
    assert abs(Q.eastarrow_len(arr["eqa"]) - arr["eqa"]["len"]) < 1e-9
    assert abs(Q.eastarrow_len(arr["mida"]) / Q.eastarrow_len(arr["eqa"]) - np.cos(np.radians(45))) < 1e-9
    ch = next(e for e in s["elements"] if e["type"] == "chart")
    c = ch["plot"]
    assert Q.chart_xy(ch, 0) == (c["x0"], c["top"])                        # 1,674 km/h at the equator
    x90, y90 = Q.chart_xy(ch, 90)
    assert abs(y90 - c["base"]) < 1e-6 and x90 == c["x1"]                   # zero at the pole, the y axis from zero
    x45, y45 = Q.chart_xy(ch, 45)
    assert abs((c["base"] - y45) / (c["base"] - c["top"]) - 1184 / 1674) < 3e-4      # 1,184 km/h is 1,674 x cos 45
    pts = [Q.chart_xy(ch, a) for a in range(0, 91, 5)]
    assert all(b[1] >= a[1] for a, b in zip(pts, pts[1:]))
    assert Q.chart_box(ch)[2] <= 1824 and Q.chart_box(ch)[0] > 1197


def test_shot_08_the_latitude_lines_and_the_arrow_start_sit_on_the_plates_own_geometry():
    s = Q.load(8)
    (x, y), _ = Q.at_geo(s, 0.0, 0.0, 20.0)
    (x45, y45), _ = Q.at_geo(s, 0.0, 45.0, 20.0)
    assert y45 < y and abs(x - x45) < 1.0                                    # the 20 E meridian is vertical on this plate
    segs = Q.lat_segments(s, 0.0, 45, 20)
    assert segs and all(len(g) > 10 for g in segs)
    (xs, ys), d = Q.east_start(s, 0.0, next(e for e in s["elements"] if e["id"] == "eqa"))
    assert d[0] > 0.9                                                        # east is to the right at the equator


def test_shot_08_the_plate_drifts_north_the_features_move_down():
    s = Q.load(8)
    (_, y0), _ = Q.at_geo(s, 0.0, 45.0, 20.0)
    (_, y1), _ = Q.at_geo(s, (int(s["frames"]) - 1) / 24, 45.0, 20.0)
    assert y1 > y0 + 10


def test_shot_54_the_glyphs_sit_still_until_start_then_slide_east_at_a_constant_speed():
    s = Q.load(54)
    g = next(e for e in s["elements"] if e["type"] == "glyphs")
    t0 = Q.cue(s, "start")
    assert Q.slide_px(s, g, t0 - 0.1) == 0.0 and Q.slide_px(s, g, t0) == 0.0
    a, b, c = (Q.slide_px(s, g, t0 + k) for k in (2.0, 3.0, 4.0))
    assert abs((c - b) - (b - a)) < 1e-9 and (c - b) > 0 and abs((c - b) - g["speed"]) < 1e-9
    assert max(Q.glyph_box(g)[2] + Q.slide_px(s, g, int(s["frames"]) / 24), 0) < 1810 - 20          # inside the panel at the end


def test_shot_54_the_panel_stays_clear_of_the_globe_and_the_air_arrow_is_stressed_on_its_cue():
    s = Q.load(54)
    card = next(e for e in s["elements"] if e["type"] == "card")
    nf = int(s["frames"])
    assert all(v["worst_distance_px"] >= 24 for k, v in Q.shape_distances(s, [0, nf // 2, nf - 1]).items() if k == "card")
    lay = next(e for e in s["elements"] if e["type"] == "layers")
    assert Q.fade(s, "air", Q.cue(s, "air") - 1.0) == 0.0 and Q.fade(s, "air", Q.cue(s, "air") + 1.0) == 1.0
    assert lay["emph"]["idx"] == 0 and card["box"][2] <= 1824


def test_zoom_below_one_needs_min_zoom_and_enough_black_and_is_counted():
    for n in (49, 50):
        s = Q.load(n)
        assert s["plate"]["min_zoom"] < 1.0 and Q.spec_problems(s) == []
        assert Q.window_zoom(s) if hasattr(Q, "window_zoom") else True
        bad = clone(s)
        del bad["plate"]["min_zoom"]
        assert any("zoom" in p for p in Q.spec_problems(bad))
        bad = clone(s)
        bad["plate"]["pad"] = [300, 300]
        assert any("leaves the plate" in p for p in Q.spec_problems(bad))
        assert Q.extended_black_px(s, 0) > 1000000                           # most of the frame is the plate's own flat black
        assert s["plate"]["fill_exempt"] is True
    for n in (8, 15, 54):
        assert "fill_exempt" not in Q.load(n)["plate"] and "min_zoom" not in Q.load(n)["plate"]


def test_the_ring_is_at_35786_km_inside_the_safe_box_and_the_globe_is_not_hidden_by_it():
    assert abs(Q.RING_H - 35786.0 / 6378.137) < 1e-9
    for n in (49, 50):
        s = Q.load(n)
        nf = int(s["frames"])
        for i in (0, nf // 2, nf - 1):
            b = Q.ring_box(s, i / 24)
            assert b[0] >= Q.P.SAFE[0] and b[2] <= Q.P.SAFE[2] and b[1] >= Q.P.SAFE[1] and b[3] <= 905
        assert not any(h for _, _, h in Q.ring_points(s, 0.0, 72))          # seen from the plate's camera no part of the ring is behind the globe
    assert Q.placement_problems(Q.load(49), [0, 100, 233]) == []


def test_shot_49_the_satellite_is_fixed_over_the_marked_spot():
    s = Q.load(49)
    sat = next(e for e in s["elements"] if e["type"] == "sat")
    spot = next(e for e in s["elements"] if e["type"] == "spot")
    assert sat["lon"] == spot["lon"] and not sat.get("orbit")
    assert Q.sat_lon(s, sat, 0.0) == Q.sat_lon(s, sat, 9.0) == spot["lon"]
    assert Q.cue(s, "mark") < Q.cue(s, "hover") and sat.get("with") == "spot"


def test_shot_50_the_satellite_circles_once_uniformly_and_lights_the_places_in_turn():
    s = Q.load(50)
    sat = next(e for e in s["elements"] if e["type"] == "sat")
    t0, T = Q.cue(s, "circle"), Q.lap_s(s, sat)
    assert Q.sat_lon(s, sat, t0 - 1) == 30 and abs(Q.sat_lon(s, sat, t0 + T) - 390) < 1e-9 and Q.sat_lon(s, sat, t0 + T + 3) == 390
    assert abs(Q.sat_lon(s, sat, t0 + T / 2) - 210) < 1e-9
    assert abs(Q.sat_lon(s, sat, Q.cue(s, "sweep")) % 360 - 285) < 1e-6      # over the front edge when the places begin to light
    pl = next(e for e in s["elements"] if e["type"] == "places")
    ts = [Q.places_lit_t(s, pl, lon) for lon in pl["lons"]]
    assert ts == sorted(ts) and all(t >= Q.cue(s, "sweep") - 1e-6 for t in ts) and ts[-1] < int(s["frames"]) / 24
    clk = next(e for e in s["elements"] if e["id"] == "clk")
    assert clk["lines"] == ["23 h 56 min"]


def test_shot_50_hovering_is_struck_out_after_its_cue_and_only_then():
    s = Q.load(50)
    st = next(e for e in s["elements"] if e["type"] == "strike")
    c = Q.cue(s, "hovering")
    from PIL import Image
    before = Q.canvas(s, int(round((c - 0.3) * 24)))
    after = Q.canvas(s, int(round((c + 1.2) * 24)))
    pr = [p for p in Q.text_prims(s, c + 1.2) if p.get("eid") == "hov"][0]
    b = [int(round(v * 2)) for v in Q.P.text_box(pr)]
    mid = int((b[1] + (pr["xy"][1] * 2)) / 2) + 4
    row_b = np.asarray(before.getchannel("A"))[mid - 6:mid + 6, b[0]:b[2]].max()
    row_a = np.asarray(after.getchannel("A"))[mid - 8:mid + 8, b[0] + 20:b[2] - 20].max(axis=0).min()
    assert row_b == 0 and row_a > 200
    assert st["of"] == "hov" and next(e for e in s["elements"] if e["id"] == "hov")["lines"] == ["hovering"]


def test_the_case_tags_are_exactly_the_contracts():
    tags = {8: "Case 1: the ground stops", 54: "Case 1: the ground stops", 49: "Today", 50: "Case 3: no spin left"}
    for n, t in tags.items():
        assert Q.load(n)["case_tag"] == t


def test_text_items_never_exceed_five_in_the_new_shots():
    for n in (8, 54, 49, 50):
        d = Q.densest(Q.load(n))
        assert d["most_items_at_any_frame"] <= 5
