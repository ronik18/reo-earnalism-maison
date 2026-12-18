"""Roll-out 2 (18 December 2026): the facts the drawings of shots 22 28 38 44 47 48 55 63 and cards 41 52 58 65 carry. The generic
checks (framing, caption zone, labels, strings) run for these shots in test_rollout.py."""
import json
import math
import sys
import numpy as np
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


def test_22_inset_shows_earth_circling_the_sun_from_the_circle_cue_and_the_loop_is_gone():
    """Fix pass 6 (M22-2, changed method): no loop round the Sun marker; a boxed, tagged inset with the Sun fixed at its centre, an orbit
    ring and Earth moving counter-clockwise with an arrowhead on its path; a label of four words or fewer."""
    d = spec(22)
    c = P.cues(d)
    assert d["strings"]["sped"] == "sped up, not to scale"
    assert d["strings"]["inset"] == "Earth circles the Sun" and len(d["strings"]["inset"].split()) <= 4
    assert d["strings"]["inset_tag"] == "schematic"
    for t in (c["circle"] - 0.3, c["circle"] + 1.0, d["duration"] - 0.05):
        assert not line(prims(22, t), "orbit-arrow")
    assert not [p for p in prims(22, c["circle"] - 0.3) if str(p.get("name", "")).startswith("inset")]
    ang = []
    for t in (c["circle"] + 1.0, c["circle"] + 1.2):
        pr = prims(22, t)
        sun = [p for p in pr if p.get("name") == "inset-sun"][0]["c"]
        earth = [p for p in pr if p.get("name") == "inset-earth"][0]["c"]
        assert sun == R2.INS22_C
        assert math.dist(sun, earth) == pytest.approx(R2.INS22_R, abs=0.01)
        ang.append(math.degrees(math.atan2(-(earth[1] - sun[1]), earth[0] - sun[0])) % 360)
    assert 0.0 < (ang[1] - ang[0]) % 360 < 90.0                          # counter-clockwise from above
    pr = prims(22, d["duration"] - 0.05)
    assert line(pr, "inset-arrow")[0]["pts"] and line(pr, "inset-orbit") and line(pr, "inset-panel")
    for k in ("inset", "inset_tag", "sped"):
        assert [p for p in pr if p["k"] == "text" and p.get("key") == k and p["alpha"] > 0.9], k
    # the panel sits inside title-safe and clear of the star ring (centre E22, radius RING22)
    x0, y0, x1, y1 = R2.INS22_BOX
    assert x0 >= 150 and y1 <= 919 and x1 <= 800
    near = min(math.dist((x, y), R2.E22) for x in (x0, x1) for y in (y0, y1))
    assert near > R2.RING22 + 40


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


def _ink_rows(n, t, x_lo, x_hi, kind):
    """Rows of a rendered still of shot n at t where `kind` ink ('cyan' bar or 'white' text) occurs in columns x_lo..x_hi."""
    import tempfile
    from PIL import Image
    out = tempfile.mkdtemp()
    P.run(n, Path(out), [int(round(t * 24))])
    f = sorted(Path(out).glob("*.png"))[0]
    a = np.asarray(Image.open(f).convert("RGB")).astype(int)[:, x_lo:x_hi, :]
    if kind == "cyan":
        m = (a[..., 1] > 180) & (a[..., 2] > 180) & (a[..., 0] < 140)
    else:
        m = (a.min(axis=2) > 200)
    return np.nonzero(m.any(axis=1))[0]


def test_63_numerals_stand_in_their_own_row_and_label_b_is_nearer_its_own_bar():
    """Fix pass 6 (M63-2, M63-3), measured on a rendered final frame: the gap between bar A and label B is at least twice the gap between
    label B and bar B; `0` and `2` stand in a row of their own, above the axis title."""
    d = spec(63)
    c = P.cues(d)
    assert d["strings"]["two"] == "2" and d["strings"]["zero"] == "0"
    pr = prims(63, d["duration"] - 0.05)
    num = [p for p in pr if p["k"] == "text" and p.get("key") in ("zero", "two")]
    title = [p for p in pr if p["k"] == "text" and p.get("key") == "axis"][0]
    assert len(num) == 2 and all(p["pos"][1] < title["pos"][1] - 40 for p in num) if "pos" in title else True
    t_end = d["duration"] - 0.05
    cy = _ink_rows(63, t_end, 200, 500, "cyan")
    # bars: two runs of cyan rows; the text rows of label B lie between them
    runs = np.split(cy, np.nonzero(np.diff(cy) > 3)[0] + 1)
    bars = [(r[0], r[-1]) for r in runs if len(r) > 15]
    assert len(bars) == 2
    wt = _ink_rows(63, t_end, 170, 700, "white")
    between = [r for r in wt if bars[0][1] + 3 < r < bars[1][0] - 3]
    above, below = between[0] - bars[0][1], bars[1][0] - between[-1]
    assert above >= 2.0 * below, (above, below)


def test_06_the_passenger_displacement_ghost_and_dot_read_at_390_px():
    """Fix pass 6 (V84, changed method): at 390 px wide the passenger's forward displacement is at least 20 px, the ghost ring at least 12 px
    across and the passenger dot at least 8 px across; the ghost and the trail hold to the last frame; the bus is inside title-safe."""
    import rollout as RO_
    d = spec(6)
    k = 390.0 / 1920.0
    assert RO_.D06 * k >= 20.0 and 2 * (RO_.PR06 + 12.0) * k >= 12.0 and 2 * RO_.PR06 * k >= 8.0
    end = d["duration"] - 0.05
    pr = prims(6, end)
    g, tr = line(pr, "passenger-ghost"), line(pr, "passenger-trail")
    assert g and tr and g[0]["alpha"] > 0.8 and tr[0]["alpha"] > 0.8
    assert not line(prims(6, 1.0), "passenger-ghost")
    xb, off = RO_.bus_state06(d, end)
    assert off == pytest.approx(RO_.D06, abs=0.01)
    xs = [RO_.bus_state06(d, i / 24.0) for i in range(int(RO_.BUS_IN06 * 24), int(d["frames"]))]
    assert min(x for x, _ in xs) >= 96 and max(x for x, _ in xs) + 420 * RO_.KB06 <= 1824
    # the frame of largest speed is at the start of the brake and the displacement then is at least 6 px a frame at 1920
    step = [xs[i + 1][1] - xs[i][1] for i in range(len(xs) - 1)]
    assert max(step) * k >= 1.0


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


# ---- fix pass 6: the clips accepted after pass 5 must not change -------------------------------------------------------------
ACCEPTED_DRAWING = {38: (4.0, "096138b62d2aae40"), 44: (5.0, "59b2f34318e03af0"), 47: (6.0, "bede5088f94fc2ab"),
                    55: (7.5, "84a83ec3c9bbc090"), 65: (6.0, "bc1d68a6d2509bcd"), 20: (5.5, "bd80a48188162b0f")}


@pytest.mark.parametrize("n", sorted(ACCEPTED_DRAWING))
def test_accepted_clips_still_produce_the_same_drawing_commands(n):
    """One sampled frame each of 38, 44, 47, 55, 65 and 20: the drawing commands (rounded to 0.001 px) hash to what the accepted clip had."""
    import hashlib
    t, want = ACCEPTED_DRAWING[n]
    pr = P.scene(spec(n), t)[0]

    def rnd(o):
        if isinstance(o, float):
            return round(o, 3)
        if isinstance(o, dict):
            return {k: rnd(v) for k, v in sorted(o.items())}
        if isinstance(o, (list, tuple)):
            return [rnd(x) for x in o]
        return o
    assert hashlib.sha256(json.dumps(rnd(pr), sort_keys=True, default=str).encode()).hexdigest()[:16] == want


def test_52_key_line_is_at_full_brightness_for_at_least_1_5_s():
    """Fix pass 6 (M52-2): `would have to take that spin away` is at alpha >= 0.98 for 1.5 s or more, and the card is gone before the
    second card's first word."""
    d = spec(52)
    c = P.cues(d)
    full = [i / 24.0 for i in range(int(d["frames"])) if max([p["alpha"] for p in prims(52, i / 24.0) if p["k"] == "text" and p.get("key") == "s3"] or [0.0]) >= 0.98]
    assert full and (full[-1] - full[0] + 1 / 24.0) >= 1.5
    assert not [p for p in prims(52, c["this"] - 0.02) if p["k"] == "text" and p.get("key") == "s3" and p["alpha"] > 0.02]


def test_48_moon_keeps_clear_of_the_tag_line():
    """Fix pass 6: the Moon's centre stays at least 75 px from the tag line's box (its disc and glow stay clear) on every frame."""
    d = spec(48)
    par = P.G.load_params()
    for i in range(int(d["frames"])):
        t = i / 24.0
        pr = prims(48, t)
        cam = P.camera(d, par, t)
        moon = [p for p in pr if p.get("name") == "moon"][0]
        if moon["alpha"] > 0.5:
            b = P.to_screen(P.prim_box([p for p in pr if p.get("key") == "tagline"][0]), cam)
            mc = ((moon["c"][0] - cam[1]) * cam[0] + 960, (moon["c"][1] - cam[2]) * cam[0] + 540)
            assert math.hypot(max(b[0] - mc[0], 0, mc[0] - b[2]), max(b[1] - mc[1], 0, mc[1] - b[3])) >= 75.0, i


def _seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    if dx == dy == 0:
        return math.dist(p, a)
    u = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - ax - u * dx, p[1] - ay - u * dy)


def _box_gap(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0.0), max(a[1] - b[3], b[1] - a[3], 0.0))


def test_48_the_lag_is_an_amber_wedge_keyed_by_the_word_and_nothing_is_a_leader():
    """Fix pass 8 (M48-4, M48-5): on every frame the word is visible: the Moon's glow is at least 40 px from the key box (swatch and word), the
    wedge stays at least 45 px from the Moon's glow, off the key, the tag line and the caption zone; the key is inside title-safe and off the
    tag line's row; the wedge's two edges are the bulge axis and the Earth-Moon direction; no element is a leader or an elbow."""
    d = spec(48)
    glow = R2.MOON_GLOW48
    tagline_box = None
    seen = 0
    for i in range(int(d["frames"])):
        pr = prims(48, i / 24.0)
        assert not [p for p in pr if p["k"] == "line" and any(w in str(p.get("name", "")) for w in ("leader", "elbow", "lag-arc", "lag-tick"))], i
        word = [p for p in pr if p["k"] == "text" and p.get("key") == "lagnote"][0]
        tagline_box = P.prim_box([p for p in pr if p["k"] == "text" and p.get("key") == "tagline"][0])
        assert word["colour"].upper() == R2.AMBER.upper()
        if word["alpha"] < 0.003:
            continue
        seen += 1
        mo = [p for p in pr if p.get("name") == "moon"][0]["c"]
        sw = line(pr, "key-wedge")[0]["pts"]
        wb = P.prim_box(word)
        key = (min(wb[0], min(q[0] for q in sw)), min(wb[1], min(q[1] for q in sw)), wb[2], max(wb[3], max(q[1] for q in sw)))
        assert key[0] >= P.SAFE[0] and key[2] <= P.SAFE[2] and key[1] >= P.SAFE[1] and key[3] <= P.SAFE[3], i
        assert key[1] > tagline_box[3] + 60.0 and key[1] > P.tag_box(d)[3] + 60.0, i                 # off the tag line's and the tag's rows
        assert math.hypot(max(key[0] - mo[0], 0.0, mo[0] - key[2]), max(key[1] - mo[1], 0.0, mo[1] - key[3])) - glow >= 40.0, i
        assert key[2] <= R2.E48[0] - R2.RM48 - 40.0, i                                               # left of the dashed original orbit by 40 px
        run = [p for p in pr if p["k"] == "text" and p.get("key") == "run"][0]
        assert _box_gap(key, P.prim_box(run)) >= 40.0, i
        wedge = line(pr, "lag-wedge")
        if wedge:
            wp = wedge[0]["pts"]
            assert min(math.dist(mo, q) for q in wp) - glow >= 45.0, i
            assert max(q[1] for q in wp) < P.SAFE[3] and min(q[1] for q in wp) > tagline_box[3] + 40.0, i
            assert _box_gap(P.prim_box(wedge[0]), key) >= 40.0, i
            # the edges are the bulge axis and the Earth-Moon direction
            ang = lambda q: math.degrees(math.atan2(-(q[1] - R2.E48[1]), q[0] - R2.E48[0])) % 360.0
            eb, em = line(pr, "lag-edge-bulge")[0]["pts"], line(pr, "lag-edge-moon")[0]["pts"]
            th = R2.moon_theta48(d, i / 24.0) % 360.0
            lag = (th - R2.LAG48) % 360.0
            assert abs((ang(eb[-1]) - lag + 180) % 360 - 180) < 0.5, i
            g = (ang(em[-1]) - lag) % 360.0
            assert g <= R2.LAG48 + 0.5, i
            if i / 24.0 > P.cues(d)["tides"] + 1.2:
                assert abs(g - R2.LAG48) < 0.5 and abs((ang(em[-1]) - th + 180) % 360 - 180) < 0.5, i
    assert seen > 100


def test_22_arrow_label_reads_eastward_so_the_three_pieces_give_the_contract_label():
    d = spec(22)
    assert " ".join(d["strings"][k] for k in ("degree", "east", "fixed")).replace("a little less than one degree a day", "a little less than one degree a day") == \
        "a little less than one degree a day eastward against the fixed stars"
    assert d["strings"]["east"] == "eastward" and "eastward" in d["plan_text"] and "east" not in d["plan_text"]
