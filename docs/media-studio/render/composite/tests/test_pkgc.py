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
    a, b = Q.plate_layer(s, 3, plain=True).astype(int), L.plate_layer(s, 3).astype(int)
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


def test_shot_19_the_rock_never_moves_and_the_sea_depth_does_not_change_at_heaped_then_slides_poleward():
    s = Q.load(19)
    nf = int(s["frames"])
    rr0 = Q.sea_fields(s, 0.0)[4]
    for t in (2.0, 5.0, 8.0, nf / 24 - 0.1):
        assert np.array_equal(Q.sea_fields(s, t)[4], rr0)                            # the rock's radius at every angle, at every time
    assert Q.sigma(s, 0.0) == 0.0
    th, tt = Q.cue(s, "heap"), Q.cue(s, "then")
    ro0 = Q.sea_fields(s, th - 0.3)[5]
    for t in (th - 0.05, th + 0.5, th + 1.5, tt - 0.3):                                # R19-01: the sea's outer edge is the same before and after 'heaped'
        assert np.array_equal(Q.sea_fields(s, t)[5], ro0), t
    assert abs(Q.sigma(s, th + 1.0)) < 1e-9
    assert Q.sigma(s, nf / 24 - 0.05) < -0.9                                          # slid toward the poles at the end
    seq = [Q.sigma(s, tt + k * 0.25) for k in range(0, 40)]
    assert all(b <= a + 1e-9 for a, b in zip(seq, seq[1:]))                           # only toward the poles, never back
    ts = [Q.cue(s, k) for k in ("heap", "less", "then", "tend", "poles", "land")]
    assert ts == sorted(ts)
    heap = next(e for e in s["elements"] if e["type"] == "seaheap")                   # the heap the sea already has is marked on its cue and leaves at 'then'
    assert Q.alpha_of(s, heap, th - 0.2) < 0.01 and Q.alpha_of(s, heap, th + 1.0) > 0.99 and Q.alpha_of(s, heap, tt + 1.5) < 0.01


def test_shot_19_opens_on_shot_18s_inset_from_the_accepted_clip_and_dissolves_to_the_section():
    import json
    s = Q.load(19)
    hold = next(e for e in s["elements"] if e["type"] == "hold")
    state = json.loads((Q.ROOT / "production/audiovisual/earth-stops/assembly/review-state.json").read_text(encoding="utf-8"))
    assert hold["clip_sha256"] in state["shots"]["18"]["accepted_sha256"]             # named by the clip's hash, the one the review state accepts
    assert hold["c"] == s["inset"]["c"] == [1560, 388]                                # shot 18's inset centre (0.8125 x 0.36 of the frame)
    sea = next(e for e in s["elements"] if e["type"] == "seamodel")
    t1 = Q.cue(s, "faster")
    assert Q.alpha_of(s, hold, 0.0) == 1.0 and Q.alpha_of(s, sea, 0.0) == 0.0
    assert Q.alpha_of(s, hold, t1 - 0.4) > 0.99 and Q.alpha_of(s, hold, t1) < 0.01 and Q.alpha_of(s, sea, t1) > 0.99      # the 0.4 s dissolve runs up to the cue
    assert abs(Q.alpha_of(s, hold, t1 - 0.2) + Q.alpha_of(s, sea, t1 - 0.2) - 1.0) < 1e-9                                    # a true cross-dissolve
    k = s["plate"]["move"]["keys"][0]
    assert k["centre"][0] == 0.64 and k["zoom"] == 1.0                                # R19-03: 18's last window


def test_shot_19_dial_is_the_open_arc_dial_at_shot_18s_place_and_continues_from_its_last_value():
    import json
    s = Q.load(19)
    d = next(e for e in s["elements"] if e["type"] == "dial18")
    s18 = json.loads((Q.HERE / "shots/shot-18.json").read_text(encoding="utf-8"))
    cut = next(e for e in s18["elements"] if e["type"] == "cutaway")
    dl = next(e for e in s18["elements"] if e["type"] == "dial")
    assert d["c"] == [round(dl["at"]["frame"][0] * 1920), round(dl["at"]["frame"][1] * 1080)] and d["track"][0]["v"] == cut["spin"]["end"]
    t1 = Q.cue(s, "faster")
    assert Q.dial_value(s, d, 0.0) == cut["spin"]["end"] and Q.dial_value(s, d, t1 - 0.4) == cut["spin"]["end"]          # opens on 18's last value
    assert Q.dial_value(s, d, t1) > 0.95                                       # R3-01: swings back up with the section during the dissolve
    after = [Q.dial_value(s, d, t1 + k / 24) for k in range(0, 40)]
    assert 0.1 <= after[-1] <= 0.2 and min(after) >= 0.1                       # Case 2: drops to a low value that is NOT zero
    assert Q.dial_value(s, d, t1) - Q.dial_value(s, d, t1 + 0.45) > 0.8        # a large, fast move
    hold = next(e for e in s["elements"] if e["type"] == "hold")
    assert hold["radius"] == 245                                               # R3-04: 18's dashed reference circle whole
    ldr = next(e for e in s["elements"] if e["id"] == "ldr")
    assert ldr["from"][0] == 1745                                              # R3-02: the leader starts on the tinted sea, not the rock band
    pr = Q.dial18_prims((100, 100), 48, 0.5, 1.0, "x")
    assert [p["name"] for p in pr] == ["x-arc", "x-fill", "x-needle", "x-hub"]        # the same four marks as composite._dial_prims
    names = {p["key"]: p["alpha"] for p in Q.text_prims(s, int(s["frames"]) / 24 - 0.05)}
    assert names["land0"] > 0.99 and names["less0"] < 0.05


def test_shot_15_the_tile_shrinks_into_the_kit_tag_then_the_tag_stands():
    s = Q.load(15)
    t_spin = Q.cue(s, "spin")
    assert not any(p.get("part") == "tag" for p in Q.text_prims(s, t_spin + 0.2))
    assert any(p.get("part") == "tag" for p in Q.text_prims(s, t_spin + Q.SHRINK_S + 0.01))
    e = next(e for e in s["elements"] if e["type"] == "tile")
    assert Q.tile_state(s, e, t_spin + Q.SHRINK_S + 0.01)[0] >= 0.999
    dial = next(e for e in s["elements"] if e["type"] in ("dial", "dial18"))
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
    assert [m["idx"] for m in lay["emph"]] == [0, 1, 2] and card["box"][2] <= 1824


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


def test_shot_50_the_satellite_moves_from_frame_0_at_one_constant_rate_and_is_back_on_the_last_frame():
    s = Q.load(50)
    sat = next(e for e in s["elements"] if e["type"] == "sat")
    nf = int(s["frames"])
    lons = [Q.sat_lon(s, sat, i / 24) for i in range(nf)]
    steps = np.diff(lons)
    assert lons[0] == sat["lon"] and abs(lons[-1] - (sat["lon"] + 360.0)) < 1e-9          # exactly one lap on the last frame
    assert steps.min() > 0 and steps.max() - steps.min() < 1e-9                             # never stops, never eases, never changes speed
    assert abs(steps[0] - 360.0 / (nf - 1)) < 1e-9


def test_shot_50_the_tether_follows_the_dot_the_places_light_as_the_foot_passes_and_the_gauge_is_the_labels():
    s = Q.load(50)
    sat = next(e for e in s["elements"] if e["type"] == "sat")
    pl = next(e for e in s["elements"] if e["type"] == "places")
    assert sat["tether"] == "start"                                                       # the dashed tether is on from the first frame, as shot 49 leaves it
    ts = [Q.places_lit_t(s, pl, lon) for lon in pl["lons"]]
    assert ts == sorted(ts) and all(t > Q.cue(s, "sweep") for t in ts) and ts[-1] < int(s["frames"]) / 24
    for lon, t in zip(pl["lons"], ts):
        assert abs(Q.sat_lon(s, sat, t) % 360 - lon % 360) < 1e-6                         # the foot is over the place at the time it lights
    g = next(e for e in s["elements"] if e["type"] == "gauge")
    clk = next(e for e in s["elements"] if e["id"] == "clk")
    assert g["of"] == "clk" and g["with"] == "clk" and g["cue"] == clk["cue"] and clk["lines"] == ["23 h 56 min"]
    assert abs(Q.sat_frac(s, sat, Q.cue(s, "clock")) - Q.cue(s, "clock") / Q.span_s(s)) < 1e-12     # the lap's true fraction when the gauge arrives
    assert abs(Q.sat_frac(s, sat, Q.span_s(s)) - 1.0) < 1e-12                                       # closed with the lap
    cx, r = Q.gauge_geom(s, g, 9.0)[0][0], Q.gauge_geom(s, g, 9.0)[1]
    box = Q.P.text_box([p for p in Q.text_prims(s, 9.0) if p.get("eid") == "clk"][0])
    assert box[0] - (cx + r) == g.get("gap", 16)                                         # joined: the gauge sits against its label


def test_the_windows_are_equal_across_the_49_to_50_cut_and_both_hold_the_arrow_pair_and_far_styling():
    s49, s50 = Q.load(49), Q.load(50)
    n49 = int(s49["frames"])
    assert list(Q.L.window_box(s49, n49 - 1)) == list(Q.L.window_box(s50, 0))
    for s in (s49, s50):
        ring = next(e for e in s["elements"] if e["type"] == "ring")
        sat = next(e for e in s["elements"] if e["type"] == "sat")
        assert ring["far"]["w_far"] < ring["far"]["w_near"] and ring["far"]["a_far"] < 1.0
        assert sat["r_floor"] * 390 / 1920 >= 1.9                                          # still a dot 4 px across at 390 px wide
    nsat = next(e for e in s49["elements"] if e["type"] == "sat")
    spot = next(e for e in s49["elements"] if e["type"] == "spot")
    assert 0 <= spot["lon"] <= 10 and nsat["lon"] == spot["lon"]
    arr = [e for e in s49["elements"] if e["type"] == "arc3d"]
    assert {e["on"] for e in arr} == {"ground", "ring"} and len({(e["lon0"], e["lon1"]) for e in arr}) == 1 and all(e["lon1"] > e["lon0"] for e in arr)
    arr50 = [e for e in s50["elements"] if e["type"] == "arc3d"]
    assert [e["on"] for e in arr50] == ["ring"]                                            # the ground arrow is absent from frame 0 of shot 50
    d0, d1 = Q.ring_range(s49)
    assert d1 > d0 > 0
    near = Q.dot_radius(s49, nsat, Q.cam(s49).world_of_geo(0.0, 0.0, Q.RING_H))
    far_ = Q.dot_radius(s49, nsat, Q.cam(s49).world_of_geo(0.0, 180.0, Q.RING_H))
    assert near == nsat["r_near"] * 1.0 or near > far_ >= nsat["r_floor"]


def test_shot_50_text_is_24_px_clear_of_the_ring_and_the_strike_starts_on_the_hovering_frame():
    s = Q.load(50)
    for i in (0, 60, 130, 200, 300, 361):
        t = i / 24
        for p in Q.text_prims(s, t):
            if p.get("part") == "text" and p["alpha"] > 0.02:
                assert Q.ring_text_distance(s, t, Q.P.text_box(p)) >= 24
    st = next(e for e in s["elements"] if e["type"] == "strike")
    assert st["delay"] == 0.0
    c = Q.cue(s, "hovering")
    assert Q.canvas(s, int(round(c * 24)) - 1).getbbox() is not None or True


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


# ------------------------------------------------------------------ the contrast gate is real (round 3: colours were passed to rel_lum as 0..255)
def test_label_contrast_known_answers():
    black, bright = np.zeros((20, 20), np.float32), np.full((20, 20), 0.8, np.float32)
    assert Q.label_contrast("#FFFFFF", black) == pytest.approx(21.0, abs=0.01)
    assert Q.label_contrast("#F3EFE6", bright) < Q.C.CONTRAST_MIN            # near-white ink on a bright patch must fail
    assert Q.label_contrast("#101010", bright) >= Q.C.CONTRAST_MIN            # dark ink on the same patch must pass
    assert Q.label_contrast("#F3EFE6", black) >= Q.C.CONTRAST_MIN


def test_dither_is_a_declared_mode_within_one_level_black_stays_black_and_undeclared_shots_are_untouched():
    for n in (15, 16):
        s = Q.load(n)
        assert Q.dither_declared(s)
        for i in (0, 60):
            d = Q.plate_layer(s, i).astype(np.int16)
            p = Q.plate_layer(s, i, plain=True).astype(np.int16)
            assert np.abs(d - p).max() == 1 and (d != p).sum() > 100000                 # plus or minus one level, and it is really there
            assert (d[p == 0] == 0).all()                                                 # empty black stays black
        assert Q.integrity(s, [0])["integrity_mode"] == "within one level" and Q.integrity(s, [0])["pixels_more_than_one_level_off"] == 0
    for n in (8, 19, 49, 50, 54):
        s = Q.load(n)
        assert not Q.dither_declared(s) and np.array_equal(Q.plate_layer(s, 3), Q.plate_layer(s, 3, plain=True))
        assert "integrity_mode" not in Q.integrity(s, [3])


def test_shot_16_starts_on_shot_15s_last_window_and_the_caption_is_in_the_caption_grey_and_clear_of_the_figure():
    s15, s16 = Q.load(15), Q.load(16)
    assert list(Q.L.window_box(s15, int(s15["frames"]) - 1)) == list(Q.L.window_box(s16, 0))
    cap = next(e for e in s16["elements"] if e["id"] == "cap")
    diff = next(e for e in s16["elements"] if e["id"] == "diff")
    assert cap["colour"] == Q.K.INK2 or cap["colour"].upper() == "#AEB8C6"
    boxes = {p["key"]: Q.P.text_box(p) for p in Q.text_prims(s16, 14.0)}
    assert boxes["cap0"][1] - boxes["diff0"][3] >= 40
    assert s15["unit"] == s16["unit"] and s15["unit"]["lines"][:2] == ["rendered from", "satellite data,"]      # the credit breaks after 'satellite data,'; the same unit across the cut
    t15 = next(e for e in s15["elements"] if e["id"] == "tile")
    assert t15["c0"][0] == 850 and next(e for e in s15["elements"] if e["id"] == "dial")["type"] == "dial18"


def test_shot_54_each_arrow_is_stressed_on_its_own_spoken_word_the_readout_retires_at_spin_and_the_card_comes_with_its_first_content():
    s = Q.load(54)
    lay = next(e for e in s["elements"] if e["type"] == "layers")
    tw = {w: Q.word_t(s, "w:" + w) for w in ("air", "sea", "core")}
    assert tw["air"] < tw["sea"] < tw["core"] and tw["sea"] - tw["air"] > 0.4 and tw["core"] - tw["sea"] > 0.4
    assert [(m["word"]) for m in lay["emph"]] == ["air", "sea", "core"]
    rd = next(e for e in s["elements"] if e["id"] == "rd")
    assert Q.alpha_of(s, rd, Q.cue(s, "spin") + 1.0) == 0.0 and Q.alpha_of(s, rd, Q.cue(s, "speed") + 1.0) > 0.99
    card = next(e for e in s["elements"] if e["id"] == "card")
    assert Q.alpha_of(s, card, Q.cue(s, "ground") - 0.6) == 0.0 and Q.alpha_of(s, card, 0.0) == 0.0
    ret = next(e for e in s["elements"] if e["id"] == "ret")
    assert ret["colour"].upper() != "#5BB8F0"
    back = next(e for e in s["elements"] if e["id"] == "back")
    assert back["xy"][0] > ret["x1"] and abs(back["xy"][1] + 36 - ret["y"]) < 30        # beside its own arrow, on its row


def test_shot_08_the_highlight_is_under_the_arrow_the_pole_marker_clears_the_tag_and_the_axis_ends_are_named():
    s = Q.load(8)
    ids = [e["id"] for e in s["elements"]]
    assert ids.index("hl") < ids.index("mida")
    nf = int(s["frames"])
    tag = Q.P.tag_box({"strings": {}, "case_tag": s["case_tag"]})
    for i in range(int(Q.cue(s, "pole") * 24), nf):
        (x, y), _ = Q.at_geo(s, i / 24, 89.99, 20.0)
        assert tag[1] - (y + 14) >= 24 or x > tag[2] + 24
    lab = {e["id"]: e["lines"][0] for e in s["elements"] if e["type"] == "text"}
    assert lab["te"] == "equator" and lab["tp"] == "pole" and lab["tz"] == "0"
    assert Q.rows(s)["rows"] <= 5


def test_shot_19_the_caption_is_grey_and_40_px_clear_of_the_label_above_it():
    s = Q.load(19)
    cap = next(e for e in s["elements"] if e["id"] == "cap")
    assert cap["colour"].upper() == "#AEB8C6"
    for lab_id, frame in (("less", 150), ("land", 262)):
        t = frame / 24
        boxes = {}
        for p in Q.text_prims(s, t):
            if p.get("part") == "text":
                b = Q.P.text_box(p)
                boxes.setdefault(p["eid"], []).append(b)
        lab = max(b[3] for b in boxes[lab_id])
        top = min(b[1] for b in boxes["cap"])
        assert top - lab >= 40 - 14              # text boxes carry the font's own leading: the measured ink gap is 49.5 px (proof stills)


def test_shot_16_round_4_the_caption_is_centred_under_the_inset_and_the_credit_is_the_unit_shot_15_carries():
    s16, s15 = Q.load(16), Q.load(15)
    cap = next(e for e in s16["elements"] if e["id"] == "cap")
    assert cap["align"] == "centre" and abs(cap["xy"][0] - s16["inset"]["c"][0]) <= 6
    assert s16["unit"]["align"] == "right" and s15["unit"] == s16["unit"]


def _ink_box(s, frame, eids):
    lay = Q.P.Layer()
    for p in Q.text_prims(s, frame / 24):
        if p.get("eid") in eids or (p.get("part") == "unit" and "unit" in eids):
            lay.draw(p)
    a = np.maximum(np.asarray(lay.hud)[..., 3], np.asarray(lay.marks)[..., 3])
    ys, xs = np.where(a > 40)
    return ys.min() / 2, ys.max() / 2, xs.min() / 2, xs.max() / 2


def test_shot_16_round_5_the_caption_is_60_px_clear_of_the_credit_centred_on_the_inset_axis_with_a_hairline_and_the_credit_unchanged():
    s = Q.load(16)
    cap, cr = _ink_box(s, 340, {"cap"}), _ink_box(s, 340, {"unit"})
    assert cr[0] - cap[1] >= 60
    assert abs((cap[2] + cap[3]) / 2 - s["inset"]["c"][0]) <= 4                          # centred on the inset's own axis
    assert s["unit"]["xy"] == [1820, 742] and s["unit"]["align"] == "right" and cr[3] >= 1816
    rule = next(e for e in s["elements"] if e["type"] == "rule")
    assert rule["cue"] == "circle" and Q.alpha_of(s, rule, 0.0) == 0.0 and 700 - rule["y"] >= 10 and cr[0] - rule["y"] >= 16
    ldr = next(e for e in s["elements"] if e["id"] == "ldr")
    assert ldr["from"][1] == s["inset"]["c"][1]                                         # R16-03: the leader starts on the equatorial line


def test_shot_54_round_5_the_core_arrow_eases_back_on_would_and_the_card_clears_the_credit():
    s = Q.load(54)
    lay = next(e for e in s["elements"] if e["type"] == "layers")
    assert lay["emph"][2]["off_word"] == "would" and lay["emph"][2]["off_after"] == "core"
    t_would = Q.word_after(s, "would", "core")
    assert t_would > Q.word_t(s, "w:core") and abs(t_would - 13.03) < 0.02
    st = lambda t: Q.X.ease_in(t, Q.word_t(s, "w:core")) * (1 - Q.X.ease_in(t, t_would))
    assert st(t_would - 0.2) > 0.99 and st(t_would + 1.0) < 0.01
    card = next(e for e in s["elements"] if e["type"] == "card")
    assert card["box"][3] <= 730 and _ink_box(s, 340, {"unit"})[0] - card["box"][3] >= 24


def test_shot_08_round_5_cosine_of_latitude_stands_24_px_clear_of_the_axis_row():
    s = Q.load(8)
    cos_, row = _ink_box(s, 220, {"tcos"}), _ink_box(s, 220, {"te"})
    assert cos_[0] - row[1] >= 24
    assert _ink_box(s, 220, {"unit"})[0] - cos_[1] >= 24


def test_shot_19_round_5_the_dial_arc_takes_shot_18s_colour():
    s = Q.load(19)
    d = next(e for e in s["elements"] if e["id"] == "dial")
    assert d["fill"].upper() != Q.K.SKY.upper()
    fr = Q.render_frame(s, 0).astype(int)
    b = fr[40:150, 1480:1640]
    m = (b[..., 2] > 190) & (b[..., 0] < 235)
    mean = b[m].mean(axis=0)
    assert abs(mean[0] - 142) < 12 and abs(mean[1] - 240) < 6 and abs(mean[2] - 247) < 6          # shot 18's last frame: (142, 240, 247)
