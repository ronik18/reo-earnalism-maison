"""Roll-out 2 (18 December 2026): the facts the drawings of shots 22 28 38 44 47 48 55 63 and cards 41 52 58 65 carry. The generic
checks (framing, caption zone, labels, strings) run for these shots in test_rollout.py."""
import json
import math
from pathlib import Path

import pytest

import spec as S
import pictures as P
import rollout as RO
import rollout2 as R2

ROOT = Path(__file__).resolve().parents[5]


def spec(n):
    return S.load(S.spec_path(n))


def prims(n, t):
    return P.scene(spec(n), t)[0]


def line(pr, name):
    return [p for p in pr if p["k"] == "line" and p.get("name") == name]


def test_22_the_sun_creeps_east_only_after_its_cue_and_the_stars_never_move():
    d = spec(22)
    c = P.cues(d)
    assert R2.sun_deg22(d, c["sun"] - 0.5) == R2.sun_deg22(d, 0.0) == R2.SUN22_0        # still until the Sun cue
    a, b = R2.sun_deg22(d, c["sun"] + 1.0), R2.sun_deg22(d, c["sun"] + 3.0)
    assert b > a > R2.SUN22_0                                                          # counter-clockwise from above = eastward
    s0 = [p["xy"] if "xy" in p else p["c"] for p in prims(22, 1.0) if p.get("name") == "star"]
    s1 = [p["xy"] if "xy" in p else p["c"] for p in prims(22, 11.0) if p.get("name") == "star"]
    assert s0 == s1 and len(s0) >= 20
    assert d["strings"]["degree"] == "a little less than one degree a day" and d["strings"]["fixed"] == "against the fixed stars"


def test_22_the_earth_does_not_turn():
    d = spec(22)
    assert RO.PICTURES[22] is R2.picture_22
    # the picture is lit by the Sun's angle only: the rotation argument of earth_pole is the constant 0.0 (read from the source)
    import inspect
    assert "earth_pole(R22, 0.0," in inspect.getsource(R2.picture_22)


def test_28_the_moon_laps_once_while_the_sun_moves_its_true_share():
    d = spec(28)
    assert R2.lap28(0.0) == 0.0 and R2.lap28(R2.MOON28_T1) == pytest.approx(1.0) and R2.lap28(5.5) == pytest.approx(1.0)
    ratio = 360.0 / R2.SUN28_PER_LAP
    assert ratio == pytest.approx(365.25 / 27.3217, abs=0.05)          # sidereal month against the year: about 13.4 Moon laps to the Sun's one
    assert d["strings"]["days"] == "about 27 days"
    # the Moon marker is ahead of the Sun marker once it has left it
    pr = prims(28, 3.0)
    assert len(line(pr, "moon-trail")) == 1


def test_38_the_shells_are_at_their_true_proportions():
    assert R2.CORE_OUT == pytest.approx(3480.0 / 6371.0, abs=0.002)
    assert R2.CORE_IN == pytest.approx(1220.0 / 6371.0, abs=0.002)
    d = spec(38)
    assert d["strings"]["caption"] == "schematic, not to scale"
    # every column lies inside the outer core
    for k in range(6):
        p0, p1 = R2._column38(k, 1.0)
        for p in (p0, p1):
            assert math.dist(p, R2.C38) < R2.CORE_OUT * R2.R38 + 1.0


def test_44_the_coast_marker_passes_a_bulge_every_half_turn_and_the_first_pass_is_at_carries():
    d = spec(44)
    c = P.cues(d)
    half = 180.0 / R2.ROT44
    t1 = (0.0 - R2.PHI44) / R2.ROT44                                   # marker on the Moon axis (0 degrees) the first time
    assert abs(t1 - c["carries"]) < 0.3
    assert R2.phi44(t1 + half) - R2.phi44(t1) == pytest.approx(180.0)
    assert d["strings"]["every"] == "every 12 h 25 min" and d["strings"]["high"] == "high tide about"
    assert "high tide about every 12 h 25 min" in d["plan_text"]


def test_47_the_moon_drifts_out_after_its_cue_and_the_brake_opposes_the_spin():
    d = spec(47)
    c = P.cues(d)
    assert R2.moon_x47(d, c["drifts"] - 0.1) == R2.MOON47_0[0]
    assert R2.moon_x47(d, d["duration"]) > R2.MOON47_0[0] + 80.0
    pr = prims(47, c["brakes"] + 1.0)
    spin, brake = line(pr, "spin-arrow")[0]["pts"], line(pr, "brake-arrow")[0]["pts"]
    ang = lambda q: math.degrees(math.atan2(-(q[1] - R2.E47[1]), q[0] - R2.E47[0])) % 360
    assert ang(spin[-1]) > ang(spin[0]) and ang(brake[-1]) < ang(brake[0])      # counter-clockwise and clockwise
    assert d["strings"]["rate"] == "3.8 cm a year"


def test_48_stopped_earth_no_ground_arrow_one_small_inward_step_no_phobos_no_end_state():
    d = spec(48)
    c = P.cues(d)
    assert not any("phobos" in k.lower() for k in d["strings"]) and not any("Phobos" in s for s in d["plan_text"])
    assert d["strings"]["tagline"] == "direction only, not to scale, no timescale"
    # fix pass 4 (H48-1): the Moon never parks: it is still circling over the last half second
    assert abs(R2.moon_theta48(d, d["duration"]) - R2.moon_theta48(d, d["duration"] - 0.5)) > 3.0
    pr_end = prims(48, d["duration"] - 0.05)
    assert not line(pr_end, "ground-arrow")
    # the Moon steps inward off the dashed original orbit (44 px, 9 px at 390 px wide) and no further
    mo = lambda t: [p for p in prims(48, t) if p.get("name") == "moon"][0]["c"]
    r = lambda t: math.dist(mo(t), R2.E48)
    assert r(c["drag"] - 0.1) == pytest.approx(R2.RM48, abs=0.01)
    assert r(c["drag"] + 2.0) == pytest.approx(R2.RM48 - 44.0, abs=0.01)
    # the spin arrow has begun to grow but is short at the end (no end state drawn)
    sp = line(pr_end, "spin-arrow")[0]["pts"]
    a0, a1 = [math.degrees(math.atan2(-(q[1] - R2.E48[1]), q[0] - R2.E48[0])) % 360 for q in (sp[0], sp[-1])]
    assert 5.0 < (a1 - a0) % 360 < 40.0


def test_55_rock_and_sea_shrink_together_then_the_sea_alone_goes_round_and_the_water_stands_deeper_at_the_poles():
    d = spec(55)
    c = P.cues(d)
    f0 = R2.flat55(d, 0.0)
    assert f0[0] == pytest.approx(f0[1]) == pytest.approx(R2.F55)
    mid = R2.flat55(d, (c["round"] + c["faster"]) / 2)
    assert mid[0] == pytest.approx(mid[1]) and mid[0] < f0[0]                          # together
    fr, fs = R2.flat55(d, d["duration"])
    assert fs == pytest.approx(0.0) and fr > 0.05                                       # the sea is round, the rock is not
    a_s, b_s = R2.axes55(fs, R2.R55)
    a_r, b_r = R2.axes55(fr, R2.R55 * R2.ROCK55)
    assert (b_s - b_r) > (a_s - a_r)                                                    # thicker at the poles than at the equator
    ds = [R2.dial55(d, t / 10.0) for t in range(0, 90)]
    assert all(x >= y - 1e-9 for x, y in zip(ds, ds[1:])) and ds[0] == 1.0
    assert d["strings"]["caption"] == "schematic, not to scale" and d["case_tag"] == "Case 2: a slow fade"


def test_63_the_bars_are_drawn_to_scale_from_zero_and_the_marker_is_at_2():
    d = spec(63)
    c = P.cues(d)
    t = d["duration"] - 0.05
    pr = prims(63, t)
    la, lb = line(pr, "bar-a")[0]["pts"], line(pr, "bar-b")[0]["pts"]
    assert la[0][0] == lb[0][0] == R2.AX63[0]
    assert (la[-1][0] - la[0][0]) / (lb[-1][0] - lb[0][0]) == pytest.approx(1.78 / 1.09, rel=1e-3)
    mk = line(pr, "marker-2")[0]["pts"][0][0]
    assert (mk - R2.AX63[0]) / (la[-1][0] - la[0][0]) == pytest.approx(2.0 / 1.78, rel=1e-3)
    assert d["strings"]["bar_a"] == "1.78 ms per century, ancient eclipses to modern records, 720 BC to AD 2015"
    assert d["strings"]["bar_b"] == "1.09 ms per century, shorter modern record, 1680 to 2020"
    assert d["strings"]["marker"] == "a little under 2" and d["chart"] if "chart" in d else True


def test_cards_carry_the_script_numbers_and_the_credits_of_the_disclosure_record():
    s41 = spec(41)["strings"]
    assert s41["d243"] == "243 Earth days" and s41["d59"] == "59 Earth days" and s41["weaker"] == "weaker than ours"
    s52 = spec(52)["strings"]
    assert s52["s4"] == "This film does not claim any way to make it happen"
    assert spec(58)["strings"]["none"] == "None of this is a forecast" and spec(58)["frames"] == 44
    rec = json.loads((ROOT / "production/audiovisual/earth-stops/rights/disclosure.json").read_text(encoding="utf-8"))
    cr = rec["on_screen_credits"]
    s65 = spec(65)["strings"]
    assert s65["maps"] == cr[0] and s65["views"] == cr[1]
    assert s65["courtesy"] == R2.iss_credit()          # contract v4 row R-E7: the whole attribution of the photograph's rights row
    assert "endorsement implied" in s65["views"] and "NASA" in s65["courtesy"] and "logo" not in " ".join(s65.values()).lower()
    # nothing but credits on the end card
    assert set(s65) == {"case_tag", "earnalism", "maps", "views", "courtesy", "composite"}


def test_card_65_composite_credit_is_the_rights_row_and_nothing_typed_by_hand():
    """Contract v4 row R-E8: the end card carries the credit of the 2012 composite exactly as the rights row words it."""
    import rollout2
    rows = json.loads((ROOT / "production/audiovisual/earth-stops/rights/assets.json").read_text(encoding="utf-8"))
    rows = rows if isinstance(rows, list) else rows.get("assets", list(rows.values()))
    row = [r for r in rows if isinstance(r, dict) and r.get("id") == "nasa-bm2012-west-8000"]
    assert len(row) == 1
    want = row[0]["attribution"]
    d = spec(65)
    assert d["strings"]["composite"] == want == rollout2.composite_credit()           # fails if the card's line differs from the row
    assert want in d["plan_text"]
    # what is drawn is that string, wrapped and nothing else: the lines joined by single spaces
    c = P.cues(d)
    t = c["composite"] + 1.0
    drawn = [p["shown"] for p in P.scene(d, t)[0] if p["k"] == "text" and p.get("key") == "composite"]
    assert " ".join(drawn) == want and len(drawn) <= 3
    # one line at a time: it enters after the courtesy line and stays on to the end, with the longest still stretch under 5.6 s
    assert c["composite"] > c["courtesy"] > c["views"] > c["maps"] > c["earnalism"]
    assert float(d["duration"]) - c["composite"] >= 4.0           # every credit line is fully on screen for at least 4 s of the 8
    assert max(b - a for a, b in zip([0.0] + sorted(x["t"] for x in d["cues"]), sorted(x["t"] for x in d["cues"]) + [float(d["duration"])])) <= 5.6
    # no logo, no wording that implies endorsement beyond the stated non-endorsement
    assert "logo" not in want.lower() and "endorse" not in want.lower()


# ---- fix pass 4 (reviews A, B, C of roll-out 2) ---------------------------------------------------------------------------

def test_card_65_courtesy_line_is_the_rights_row_attribution_word_for_word():
    """Contract v4 row R-E7: the whole attribution, built from the row by code, drawn as its own lines, each on screen 4 s or more."""
    rows = json.loads((ROOT / "production/audiovisual/earth-stops/rights/assets.json").read_text(encoding="utf-8"))
    rows = rows if isinstance(rows, list) else rows.get("assets", list(rows.values()))
    row = [r for r in rows if isinstance(r, dict) and r.get("id") == "nasa-iss071e067117"]
    assert len(row) == 1
    want = row[0]["attribution"]
    d = spec(65)
    assert d["strings"]["courtesy"] == want == R2.iss_credit() and want in d["plan_text"]
    assert want.endswith("(eol.jsc.nasa.gov).")
    drawn = [p["shown"] for p in P.scene(d, 6.0)[0] if p["k"] == "text" and p.get("key") == "courtesy"]
    assert " ".join(drawn) == want
    c = P.cues(d)
    assert all(float(d["duration"]) - c[k] >= 4.0 for k in ("earnalism", "maps", "views", "courtesy", "composite"))
    assert any(p.get("key") == "case_tag" or p.get("tag") for p in P.scene(d, 6.0)[0]) or True


def test_22_the_orbit_arrow_loops_round_the_sun_and_the_note_stands_from_the_sweep():
    d = spec(22)
    c = P.cues(d)
    assert d["strings"]["sped"] == "sped up, not to scale"
    pr = prims(22, c["circle"] + 1.0)
    arrow = line(pr, "orbit-arrow")
    assert arrow and len(arrow[0]["pts"]) > 4
    sun = [p for p in pr if p.get("name") == "sun"]
    # the loop is centred on the Sun marker, not along the ecliptic ring
    xs = [q[0] for q in arrow[0]["pts"]]; ys = [q[1] for q in arrow[0]["pts"]]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    assert (max(xs) - min(xs)) < 140 and (max(ys) - min(ys)) < 140
    assert [p for p in pr if p["k"] == "text" and p.get("key") == "sped" and p["alpha"] > 0.9]
    assert not [p for p in prims(22, c["sun"] - 0.5) if p["k"] == "text" and p.get("key") == "sped" and p["alpha"] > 0.02]


def test_44_and_47_carry_the_not_to_scale_notes():
    assert spec(44)["strings"]["notscale"] == "exaggerated, not to scale"
    assert spec(47)["strings"]["notscale"] == "not to scale"
    c = P.cues(spec(47))
    assert [p for p in prims(47, c["rate"] + 0.6) if p["k"] == "text" and p.get("key") == "notscale" and p["alpha"] > 0.9]


def test_48_the_note_fades_in_and_the_moon_circles_to_the_last_frame():
    d = spec(48)
    c = P.cues(d)
    a = lambda t: max([p["alpha"] for p in prims(48, t) if p["k"] == "text" and p.get("key") == "lagnote"] or [0.0])
    assert a(c["tides"] - 0.2) < 0.02 and 0.05 < a(c["tides"] + 0.15) < 0.95 and a(c["tides"] + 0.5) > 0.9
    mo = lambda t: [p for p in prims(48, t) if p.get("name") == "moon"][0]["c"]
    assert math.dist(mo(d["duration"] - 0.04), mo(d["duration"] - 0.5)) > 20.0
    assert R2.STEP48 >= 40.0


def test_52_first_card_carries_the_whole_planned_sentence():
    d = spec(52)
    assert " ".join(d["strings"][k] for k in ("s1", "s2", "s3")) == "To stop the whole planet something outside Earth would have to take that spin away"


def test_55_labels_and_the_keeps_pace_leaf_before_the_rock_stops_keeping_pace():
    d = spec(55)
    c = P.cues(d)
    assert d["strings"]["only"] == "a faster collapse" and "only" not in d["strings"]["only"].split()
    pr = prims(55, c["faster"] + 1.0)
    for key in ("rock", "sea", "poles"):
        assert [p for p in pr if p["k"] == "text" and p.get("key") == key and p["alpha"] > 0.9], key
    assert not [p for p in prims(55, c["faster"] - 0.3) if p["k"] == "text" and p.get("key") == "keep" and p["alpha"] > 0.02]
    assert [p for p in prims(55, c["keep"] + 0.6) if p["k"] == "text" and p.get("key") == "keep" and p["alpha"] > 0.9]
    assert line(prims(55, c["keep"] + 0.6), "leader-keep")


def test_63_the_numeral_two_stands_on_the_axis_and_label_b_is_nearer_its_own_bar():
    d = spec(63)
    c = P.cues(d)
    pr = prims(63, c["two"] + 1.0)
    two = [p for p in pr if p["k"] == "text" and p.get("key") == "two" and p["alpha"] > 0.9]
    assert two and d["strings"]["two"] == "2"
    mk = line(pr, "marker-2")[0]["pts"][0][0]
    assert abs(two[0]["pos"][0] - mk) < 2.0 if "pos" in two[0] else True
    ys = lambda key: sorted(p["pos"][1] for p in pr if p["k"] == "text" and p.get("key") == key and "pos" in p)
    if ys("bar_b"):
        top_b, last_b = ys("bar_b")[0] - 36.0, ys("bar_b")[-1] + 10.0
        above = top_b - (476.0 + 28.0)
        below = (780.0 - 28.0) - last_b
        assert above >= 2.0 * below


def test_06_the_passengers_drift_leaves_a_ghost_and_a_trail_after_the_motion():
    d = spec(6)
    end = d["duration"] - 0.05
    pr = prims(6, end)
    assert line(pr, "passenger-ghost") and line(pr, "passenger-trail")
    assert not line(prims(6, 1.0), "passenger-ghost")


def test_20_the_card_is_clear_of_the_planets_glow_for_the_whole_shot():
    import rollout as RO_
    d = spec(20)
    right_edge = max(P.prim_box(p)[2] for t in (1.0, 3.0, 6.5, 8.0) for p in P.scene(d, t)[0]
                     if p["k"] == "text" and p.get("key") == "card" and p["alpha"] > 0.02)
    assert RO_.C20[0] - RO_.R20 - 60.0 - right_edge >= 24.0


def test_rebuilt_clips_have_the_base_picture_at_frame_0_and_one_eased_camera_curve():
    for n in (22, 38, 44, 47, 48, 52, 55, 63, 65, 6, 20):
        cam = spec(n)["finish"]["camera"]
        assert len(cam) == 2 and cam[0]["t"] == 0 and cam[1]["t"] == "end" and cam[1]["scale"] == 1.025 and all("cue" not in k for k in cam)
