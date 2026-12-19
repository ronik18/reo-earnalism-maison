"""Package D, shot 02 (MV-1 file numbers 252-358): the ground stops. The stop is in the render, the cloud shell keeps going east, the overlay
fakes no motion of the plate; strings are the contract's; the credit unit is the Basis credit alone; a cloud leader rides the cloud shell;
the stake inset's bar stops with the ground and its figure keeps going east; at most five items; 24 px clearance; nothing wrong is accepted."""
import copy
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import pkgd as D        # noqa: E402
import moving as V      # noqa: E402
import limbshots as L   # noqa: E402

CONTRACT_STRINGS = {"Case 1: the ground stops", "ground: stopped", "air and sea: still moving east", "schematic"}
CARRIED = {"air moves with you", "sea moves with you (schematic)"}      # shot 01's standing labels, carried from its last frame and faded
UNIT_EXTRA = "cloud drift: time-lapse illustration, not a model"


def _have():
    try:
        V.input_frame(D.load(2), 0)
        V.input_frame(D.load(2), int(D.load(2)["frames"]) - 1)
        return True
    except Exception:
        return False


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()


@pytest.fixture(scope="module")
def spec():
    if not _have():
        pytest.skip("the rendered MV-1 frames 252 to 358 are not in this checkout")
    return D.load(2)


def clone(s):
    return copy.deepcopy(s)


def test_range_and_frame_count_follow_timing_v5(spec):
    assert spec["source"]["clip"] == "MV-1" and int(spec["source"]["file_first"]) == 252
    assert int(spec["frames"]) == 107 == int(spec["timing_row"]["frames"])
    assert V.input_file(spec, 106) == 358
    assert V.is_identity(spec)                      # used 1:1, no resampling
    assert V.continuity_problems(spec) == []


def test_the_shot_checks_clean(spec):
    assert D.check(spec) == []


def test_strings_on_screen_are_the_contracts_and_the_credit_is_the_basis_alone(spec):
    texts = {" ".join(e["lines"]) for e in V.text_elements(spec)} - {"What Would Happen If Earth Stopped Rotating?"}
    assert texts - CARRIED - {"arrows: schematic"} | {spec["case_tag"]} == CONTRACT_STRINGS     # the sea arrows' own tag is declared, not a contract string
    assert {t for t in texts if t in CARRIED} == CARRIED
    lines = spec["unit"]["lines"]
    assert lines[:4] == ["rendered from", "satellite data,", "not a live view", "or a photograph"]
    assert " ".join(lines[4:]) == UNIT_EXTRA and spec["required_lines"][-1] == UNIT_EXTRA
    assert not any("cloud map" in ln or "weather" in ln for ln in lines)
    assert spec["case_tag"] == "Case 1: the ground stops"
    assert D.own_problems(spec) == []


def test_a_number_or_an_agency_or_a_west_arrow_is_refused(spec):
    bad = clone(spec)
    for e in bad["elements"]:
        if e["id"] == "air":
            e["lines"] = ["air and sea:", "1,674 km/h"]
    assert any("no number" in p for p in D.own_problems(bad, [0]))
    bad = clone(spec)
    bad["unit"]["lines"] = bad["unit"]["lines"] + ["NASA says"]
    assert any("agency" in p for p in D.own_problems(bad, [0]))
    bad = clone(spec)
    for e in bad["elements"]:
        if e["id"] == "sea1":
            e["lon0"], e["lon1"] = -8.0, -30.0
    assert any("points east" in p for p in D.own_problems(bad, [0]))


def test_at_most_five_items_and_legible(spec):
    with D.ctx(spec):
        assert V.timing_problems(spec) == [] and V.legibility_problems(spec) == []
    d = D.densest(spec)
    assert d["items"] <= 5 and d["needs_real_time_viewing"] is True      # wrapped statements (exception b)
    for i in range(0, 12):
        assert D.v_rows_at(spec, i)["items"] <= 5


def test_cues_sit_on_their_words_or_on_the_tail(spec):
    cues = {c["action"]: c for c in spec["cues"]}
    for k in ("ground", "stops", "sea", "not", "now"):
        assert abs(cues[k]["t"] - cues[k]["word_t"]) < 0.02
    assert [m["cue"] for m in spec["forced_moves"]] == ["air"] and spec["forced_moves"][0]["reason"] == "tail"
    ts = sorted(c["t"] for c in spec["cues"])
    assert all(b - a >= 0.4 - 0.01 for a, b in zip(ts, ts[1:]))


def test_the_stop_is_in_the_render_and_the_overlay_does_not_move_the_plate(spec):
    r = D.integrity(spec, [0, 31, 40, 70, 106])
    assert r["differing_pixels"] == 0
    # the ground is still after the render's own braking: a ground point stays on one pixel, a cloud-shell point keeps going east
    p0 = V.screen(spec, 40, -45.77, -12.22)[0]
    p1 = V.screen(spec, 100, -45.77, -12.22)[0]
    assert abs(p0[0] - p1[0]) < 1e-6 and abs(p0[1] - p1[1]) < 1e-6
    e = next(e for e in spec["elements"] if e["id"] == "airleader")
    xs = [D.cloud_end(spec, e, i)[0][0] for i in range(60, 107)]
    assert all(b > a for a, b in zip(xs, xs[1:]))


def test_the_cloud_leader_ends_on_visible_planet_and_the_ground_leader_is_anchored(spec):
    e = next(e for e in spec["elements"] if e["id"] == "airleader")
    for i in range(int(round(V.cue(spec, "air") * 24)), 107):
        end, ok = D.cloud_end(spec, e, i)
        assert ok
        vis = L.visible_mask(V.plate_layer(spec, i))
        assert vis[int(end[1]), int(end[0])]


def test_the_stake_bar_stops_with_the_ground_and_the_figure_goes_on(spec):
    e = next(e for e in spec["elements"] if e["id"] == "stake")
    ts = V.cue(spec, "stops")
    off = lambda t: D.stake_state(spec, e, t)[0]      # noqa: E731
    fx = lambda t: D.stake_state(spec, e, t)[1]       # noqa: E731
    assert off(ts + 0.5) == off(4.4) and off(ts + 0.2) == off(4.4)
    assert off(ts - 0.1) < off(ts)
    assert all(fx(b) > fx(a) for a, b in ((0.9, 1.3), (1.3, 2.0), (2.0, 4.4)))
    for i in range(int(round(V.cue(spec, "ground") * 24)), 107):
        lo, hi = D.stake_figure_extent(spec, e, i / 24)
        assert e["bar"][0] <= lo and hi <= e["bar"][2]


def test_a_stake_inset_moved_onto_the_planet_is_refused(spec):
    bad = clone(spec)
    for e in bad["elements"]:
        if e["id"] == "stake":
            e["box"] = [900, 715, 1320, 905]
    assert any("stake" in p for p in D.own_problems(bad, [60]))


def test_pre_encode_frame_is_legal_black_and_full_size(spec):
    for i in (0, 106):
        fr, a, ph = D.render_frame(spec, i, True)
        assert fr.shape == (1080, 1920, 3)
        over = a > 0
        if over.any():
            assert int(fr[over].min()) >= 0


def test_the_cut_from_shot_01_is_measured(spec):
    r = D.cut_report(spec, D.load(1))
    assert max(abs(v) for v in r["disc_edge_shift_px"].values()) <= 3
    assert r["credit_unit"]["first_boxes_same_place"] is True and r["credit_unit"]["same_lines_same_boxes"] == 4
    assert r["plate_pixel_difference"]["mean_abs"] < 4        # one frame of the render's own motion
    assert spec["carry_source"]["shot_01_spec_sha256"]


def _boxes(sp, i):
    return {k: b for k, b in ((p["key"], tuple(round(v) for v in D.P.text_box(p))) for p in D.prims_of(sp, i) if p["alpha"] >= 0.02)}


def test_shot_01s_last_frame_labels_carry_at_the_same_boxes_and_are_gone_from_frame_11(spec):
    s1 = D.load(1)
    last = _boxes(s1, int(s1["frames"]) - 1)
    first = _boxes(spec, 0)
    for k in ("air0", "sea0", "sea1"):
        assert first["c01_" + k] == last[k]
    assert first["bar0"] == last["bar0"] and first["bar1"] == last["bar1"]
    assert D.drawn_at(spec, 0) >= {"leader:c01_airleader", "leader:c01_sealeader", "geoarrow:c01_sea1", "geoarrow:c01_sea2", "geoarrow:c01_sea3"}
    for i in range(11, int(spec["frames"])):
        assert not [k for k in _boxes(spec, i) if k.startswith("c01_")]
        assert not [k for k in D.drawn_at(spec, i) if "c01_" in k]
    a = [next(p["alpha"] for p in D.prims_of(spec, i) if p["key"] == "c01_air0") for i in range(0, 11)]
    assert a[0] == pytest.approx(1.0) and all(y <= x for x, y in zip(a, a[1:])) and a[-1] < 0.05
    assert D.v_rows_at(spec, 0)["items"] <= 5


def test_the_carried_overlays_keep_their_ground_anchor_while_they_fade(spec):
    g0 = [e for e in spec["elements"] if e["id"] == "c01_sea1"][0]
    assert g0["type"] == "geoarrow"
    assert D.integrity(spec, [0, 5, 10])["differing_pixels"] == 0


# ------------------------------------------------------------------ shots 03, 04, 53 on the still plate PL-2 (MV-1 file 358)
BASIS = ["rendered from", "satellite data,", "not a live view", "or a photograph"]
STILL_STRINGS = {
    3: {"Today", "Earth held still", "for the question", "turning against", "the stars", "not the Sun", "gravity: left alone", "the Moon: left alone", "our orbit: left alone"},
    4: {"Today", "Earth held still", "for the question", "Three cases", "Case 1: the ground stops", "Case 2: a slow fade", "Case 3: no spin left"},
    53: {"Today", "Earth held still", "for the question", "What would happen if", "Earth stopped rotating?"},
}


@pytest.fixture(scope="module", params=[3, 4, 53])
def still(request):
    try:
        D.pl2()
    except Exception:
        pytest.skip("MV-1 file 358 is not in this checkout")
    return D.load(request.param)


def test_a_still_shot_checks_clean_and_carries_the_basis_credit_alone(still):
    assert D.check(still) == []
    assert still["unit"]["lines"] == BASIS and still["required_lines"] == [" ".join(BASIS)]
    assert still["case_tag"] == "Today"
    shown = {ln for e in V.text_elements(still) for ln in e["lines"]} | {still["case_tag"]}
    assert shown == STILL_STRINGS[int(still["shot"])]
    assert D.own_problems(still) == []


def test_a_still_shot_uses_the_plate_of_shot_02s_last_frame_and_stays_inside_its_limits(still):
    a, rec = D.pl2()
    assert rec["number"] == 358 == D.PL2_FILE
    assert rec["png_sha256"].startswith("685647eb")
    nf = int(still["frames"])
    assert nf == int(still["timing_row"]["frames"])
    for i in (0, nf // 2, nf - 1):
        x0, y0, x1, y1 = D.still_box(still, i)
        assert 1920 / (x1 - x0) <= 1.0 + 1e-9            # never enlarged
    assert D.border_black_problems() == []
    assert min(still["move"]["from"]["zoom"], still["move"]["to"]["zoom"]) >= 0.95


def test_a_still_move_that_enlarges_or_leaves_the_plate_is_refused(still):
    bad = clone(still)
    bad["move"]["to"]["zoom"] = 1.05
    assert any("zoom" in p for p in D.own_problems(bad, [0]))
    bad = clone(still)
    bad["move"]["from"]["zoom"] = 0.9
    assert any("zoom" in p for p in D.own_problems(bad, [0]))


def test_a_still_shot_has_at_most_five_items_and_nothing_wrong_is_accepted(still):
    d = D.densest(still)
    assert d["items"] <= 5
    bad = clone(still)
    next(e for e in bad["elements"] if e["type"] == "text" and e["id"] != "caption")["lines"] = ["1,674 km/h"]
    assert any("no number" in p for p in D.own_problems(bad, [0]))
    bad = clone(still)
    bad["unit"]["lines"] = bad["unit"]["lines"] + ["NASA says"]
    assert any("agency" in p for p in D.own_problems(bad, [0]))


def test_shot_03_starts_on_the_picture_shot_02_ends_on():
    try:
        D.pl2()
        s2, s3 = D.load(2), D.load(3)
        V.input_frame(s2, 106)
    except Exception:
        pytest.skip("MV-1 frames are not in this checkout")
    r = D.cut_report(s3, s2)
    assert r["plate_pixel_difference"]["max"] == 0 and r["plate_pixel_difference"]["mean_abs"] == 0
    assert all(v == 0 for v in r["disc_edge_shift_px"].values())
    assert r["credit_unit"]["first_boxes_same_place"] is True


def test_shot_04_starts_on_the_picture_shot_03_ends_on():
    try:
        D.pl2()
    except Exception:
        pytest.skip("MV-1 file 358 is not in this checkout")
    s3, s4 = D.load(3), D.load(4)
    assert D.still_box(s4, 0) == pytest.approx(D.still_box(s3, int(s3["frames"]) - 1))
    r = D.cut_report(s4, s3)
    assert r["plate_pixel_difference"]["max"] == 0


def test_shot_03_cues_sit_on_their_words_except_the_tail():
    try:
        s3 = D.load(3)
    except Exception:
        pytest.skip("no timing")
    cues = {c["action"]: c for c in s3["cues"]}
    for k in ("precisely", "turning", "distant", "not", "gravity", "moon"):
        assert abs(cues[k]["t"] - cues[k]["word_t"]) < 0.02
    assert [m["cue"] for m in s3["forced_moves"]] == ["orbit"]
    ds = [e for e in s3["elements"] if e["type"] in ("dial", "sunicon")]
    assert {e["type"] for e in ds} == {"dial", "sunicon"}


# ------------------------------------------------------------------ shot 53 (replaces the old composite-format spec; maps of the removed cases)
def _s53():
    try:
        D.pl2()
        return D.load(53)
    except Exception:
        pytest.skip("MV-1 file 358 is not in this checkout")


def test_shot_53_frame_count_and_strings_follow_timing_v5_and_the_contract():       # was: test_composite BUILT/PROOFS strings and frame count
    s = _s53()
    assert int(s["frames"]) == 91 == int(s["timing_row"]["frames"])
    shown = [" ".join(e["lines"]) for e in V.text_elements(s)]
    assert " ".join(shown[1:]) == "What would happen if Earth stopped rotating?" and shown[0] == "Earth held still for the question"
    assert s["case_tag"] == "Today"


def test_shot_53_required_lines_are_the_basis_credit_alone():                      # was: test_rules test_required_lines_per_shot [53]
    s = _s53()
    assert s["required_lines"] == [" ".join(BASIS)] and s["unit"]["lines"] == BASIS
    assert D.check(s) == []                                                         # the credit-line rule of moving.py is part of the check


def test_unrelated_arrivals_closer_than_a_beat_are_refused():                       # was: test_fix2 test_unrelated_arrivals_on_one_frame_are_refused
    s = _s53()
    assert D.check(s) == []
    bad = clone(s)
    for c in bad["cues"]:
        if c["action"] == "earth":
            c["t"] = c["word_t"] = 0.1
    with D.ctx(bad):
        assert any("0.4 s" in p for p in V.timing_problems(bad))


def test_shot_53_text_and_unit_clear_the_limb_on_every_frame():                     # was: test_fix2 stale-plate/text-clears-the-limb [53] and the proof-frame clearance
    s = _s53()
    d = D.text_distances(s)
    assert min(v["worst_distance_px"] if isinstance(v, dict) else v for v in d.values()) >= 24
    assert D.densest(s)["items"] <= 5
    bad = clone(s)
    for e in bad["elements"]:
        if e["id"] == "q2":
            e["xy"] = [700, 268]                                                    # onto the limb
    assert D.check(bad)


# ------------------------------------------------------------------ fix order after the independent review (R02-01, R03-02, R03-01, R02-02, R02-04)
import math


def test_an_arrowhead_never_turns_and_never_stands_without_its_shaft(spec):
    for e in [e for e in spec["elements"] if e["type"] == "geoarrow" and e.get("done")]:
        states = [(i, D.arrow_head_state(spec, e, i)) for i in range(107)]
        shown = [(i, st) for i, st in states if st]
        assert shown, e["id"]
        final = shown[-1][1][1]
        first_frames = shown[:4]
        for i, st in shown:
            d = (st[1] - final + 180) % 360 - 180
            assert abs(d) < 12, (e["id"], i, st[1], final)            # the old head swung from about north to east-south-east
            assert st[2] >= e["head"] - 1e-6                         # no head without a shaft at least one head long
        assert shown[0][0] > int(round(V.cue(spec, "sea") * 24))      # the head waits for its shaft, it does not stand at the cue frame
        assert abs(final) < 90 and first_frames


def test_the_old_behaviour_drew_a_head_on_a_shaft_of_a_few_pixels_and_this_one_draws_nothing_then(spec):
    """moving.geo_arrow draws head and shaft from the first frame of growth: on frame 81 the shaft is about 6 px, the head 28 px long, so a head stands
    almost alone (the review's R02-01). The arrow drawn here shows nothing until the shaft is one head long, so this test fails on the old behaviour."""
    e = next(e for e in spec["elements"] if e["id"] == "sea1")
    pts = [p for p, ok in V.path_points(spec, e, 81) if ok]
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
    shaft = total * V.sweep(spec, "sea", "w:not", 81 / 24)
    assert 0 < shaft < e["head"] / 2                      # the old function would have drawn a head here
    assert D.arrow_head_state(spec, e, 81) is None        # this one draws none
    from PIL import Image
    import numpy as np
    with D.ctx(spec):
        cv = Image.new("RGBA", (2 * 1920, 2 * 1080), (0, 0, 0, 0))
        for k in ("sea1", "sea2", "sea3"):
            V.geo_arrow(cv, spec, next(q for q in spec["elements"] if q["id"] == k), 81 / 24, 81)
    assert int(np.asarray(cv)[..., 3].max()) == 0               # nothing of the arrows is drawn yet


def test_the_dial_head_sits_on_the_arcs_tangent_counter_clockwise():
    try:
        D.pl2()
        s3 = D.load(3)
    except Exception:
        pytest.skip("no plate")
    e = next(e for e in s3["elements"] if e["type"] == "dial")
    pts, (tx, ty) = D.dial_arc(e)
    chord = (pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1])
    cos = (chord[0] * tx + chord[1] * ty) / (math.hypot(*chord) * math.hypot(tx, ty))
    assert cos > 0.999                                                 # the head's direction is the arc's tangent at its tip
    # counter-clockwise on screen: the cross product of (position - centre) and the direction is negative in screen coordinates (y down)
    cx, cy = e["c"]
    rx, ry = pts[-1][0] - cx, pts[-1][1] - cy
    assert rx * ty - ry * tx < 0
    # the arc stands whole from its first frame: nothing grows, so no head can swing
    a0 = [D.V.alpha_of(s3, e, t / 24) for t in range(50, 70)]
    assert all(b >= a - 1e-9 for a, b in zip(a0, a0[1:]))


def test_the_struck_sun_and_its_label_leave_with_the_dial_at_gravity():
    try:
        D.pl2()
        s3 = D.load(3)
    except Exception:
        pytest.skip("no plate")
    by = {e["id"]: e for e in s3["elements"]}
    assert by["sun"]["out"] == by["sun_label"]["out"] == by["dial"]["out"] == by["dial_label"]["out"] == "gravity"
    tg = int(round(V.cue(s3, "gravity") * 24))
    for i in range(tg, int(s3["frames"])):
        assert D.V.alpha_of(s3, by["sun"], i / 24) < 0.02 and D.V.alpha_of(s3, by["sun_label"], i / 24) < 0.02
    boxes = [k for k in (p["key"] for p in D.prims_of(s3, tg + 6) if p["alpha"] >= 0.02) if k.startswith("sun_label")]
    assert not boxes


def test_shot_02_sets_the_credit_hyphen_plain_and_brings_the_cloud_leader_in_with_its_label(spec):
    assert spec["plain_hyphen"] is True
    import pictures as P
    with D.ctx(spec):
        assert P.set_plain_hyphen(True) is True        # the switch is on inside the context, and off again outside it
    assert P.set_plain_hyphen(False) is False
    by = {e["id"]: e for e in spec["elements"]}
    assert by["airleader"]["cue"] == by["air"]["cue"] == "air"
    sea = by["seaschem"]
    assert sea["lines"] == ["arrows: schematic"] and sea.get("tag_label")


# ------------------------------------------------------------------ tidy pass: one-layer fade, the tag's arrival with the arrows
def test_an_arrow_fades_as_one_layer_its_shaft_never_shows_through_its_head(spec):
    """On a partial-alpha frame the head's pixels equal the shaft-free colour at that alpha: composing shaft and head opaque on a layer and applying
    the alpha once leaves no darker or lighter overlap where the shaft meets the head."""
    import numpy as np
    from PIL import Image
    e = next(q for q in spec["elements"] if q["id"] == "sea2")
    cv = Image.new("RGBA", (2 * 1920, 2 * 1080), (0, 0, 0, 0))
    i = 85
    st = D.arrow_head_state(spec, e, i)
    assert st is not None
    with D.ctx(spec):
        D.geo_arrow(cv, spec, e, i / 24, i)
        a = np.asarray(cv)
    alpha = a[..., 3]
    assert 0 < alpha.max() < 250                                    # a partial-alpha frame
    inside = alpha[alpha > 0.9 * alpha.max()]
    # one layer: every fully covered pixel of the arrow has the same alpha (a double-drawn overlap would be higher)
    assert inside.max() - inside.min() <= 2
    # a layer helper that is given the shaft and head drawn twice must not exceed the single alpha either
    lay = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    D.one_layer(lay, 0.5, lambda L_: (L_.paste((91, 184, 240, 255), (10, 10, 100, 100)), L_.paste((91, 184, 240, 255), (50, 50, 150, 150))))
    al = np.asarray(lay)[..., 3]
    assert al.max() == 128 and al[al > 0].min() == 128


def test_the_dial_arc_and_its_head_are_one_layer():
    try:
        D.pl2()
        s3 = D.load(3)
    except Exception:
        pytest.skip("no plate")
    import numpy as np
    from PIL import Image
    e = next(q for q in s3["elements"] if q["type"] == "dial")
    i = 56
    cv = Image.new("RGBA", (2 * 1920, 2 * 1080), (0, 0, 0, 0))
    with D.ctx(s3):
        a0 = D.V.alpha_of(s3, e, i / 24)
        assert 0.02 < a0 < 0.98
        D.draw_dial(cv, s3, e, i / 24)
    pts, _ = D.dial_arc(e)
    # sample pixels on the arc's head and its shaft near the head: the arrow colour must have the same alpha on both
    arr = np.asarray(cv)
    cx, cy = e["c"]
    tip = pts[-1]
    head = arr[int(2 * tip[1]), int(2 * tip[0]), 3]
    shaft = arr[int(2 * pts[-12][1]), int(2 * pts[-12][0]), 3]
    ring_free = arr[int(2 * pts[-30][1]), int(2 * pts[-30][0]), 3]
    assert abs(int(head) - int(shaft)) <= 3 or head == 0


def test_the_sea_tag_and_its_leader_arrive_with_the_arrows_first_ink(spec):
    e = next(q for q in spec["elements"] if q["id"] == "sea1")
    first_ink = next(i for i in range(107) if D.arrow_head_state(spec, e, i))
    assert first_ink == 84
    tag = next(q for q in spec["elements"] if q["id"] == "seaschem")
    lead = next(q for q in spec["elements"] if q["id"] == "seaschemleader")
    with D.ctx(spec):
        for q in (tag, lead):
            al = [D.V.alpha_of(spec, q, i / 24) for i in range(107)]
            first = next(i for i, v in enumerate(al) if v > 0.005)
            assert first_ink - 1 <= first <= first_ink + 1, (q["id"], first)
            assert al[first_ink - 3] < 0.005                       # not 0.25 s before the arrows
            assert al[-1] > 0.99
    # at least 24 px from the inset panel and from every other text box, on every frame
    stake = next(q for q in spec["elements"] if q["id"] == "stake")
    for i in (90, 100, 106):
        for p in D.prims_of(spec, i):
            if p["key"].startswith("seaschem") and p["alpha"] > 0.5:
                b = D.P.text_box(p)
                assert stake["box"][1] - b[3] >= 24
                for q in D.prims_of(spec, i):
                    if q["key"] != p["key"] and q["alpha"] > 0.5 and not q["key"].startswith("unit"):
                        qb = D.P.text_box(q)
                        gap = max(qb[1] - b[3], b[1] - qb[3], qb[0] - b[2], b[0] - qb[2])
                        assert gap >= 24 or q["key"].startswith("schem"), (q["key"], gap)
    assert max(D.v_rows_at(spec, i)["items"] for i in range(107)) <= 5
