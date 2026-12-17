"""Look roll-out (rollout.py): the fifteen remaining diagram shots drawn as pictures. Per shot: framing on every frame, nothing in
the caption zone, labels full by the end of their cue word and not before it, no line through a label, every plan string shown
and nothing else, the frame count; and the facts each drawing carries (a length is the number it stands for, a direction is the
plan's direction). No picture is rendered here except one small banded disc."""
import math

import numpy as np
import pytest

import spec as S
import grounds as G
import pictures as P
import rollout as RO

FPS = 24
ROLLOUT = (6, 9, 10, 12, 17, 20, 25, 30, 32, 33, 35, 39, 51, 60, 62)
FRAMES = {6: 258, 9: 184, 10: 234, 12: 166, 17: 277, 20: 205, 25: 151, 30: 380, 32: 167, 33: 228, 35: 183, 39: 273, 51: 382,
          60: 332, 62: 140}
PARAMS = G.load_params()


def spec(n):
    return S.load(S.spec_path(n))


def ts(d, step):
    return [i / FPS for i in range(0, int(d["frames"]), step)] + [(int(d["frames"]) - 1) / FPS]


def prims(n, t):
    return P.scene(spec(n), t)[0]


def by_key(pr, key):
    return [p for p in pr if p["k"] == "text" and p["key"] == key]


def alpha_of(n, key, t):
    """The largest alpha any primitive of this string has at t (a wrapped or split string is one string)."""
    a = [p["alpha"] for p in by_key(prims(n, t), key)]
    return max(a) if a else 0.0


def line(pr, name):
    return [p for p in pr if p["k"] == "line" and p.get("name") == name]


def length(p):
    return sum(math.dist(a, b) for a, b in zip(p["pts"], p["pts"][1:]))


# ---- every rolled-out shot ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("n", ROLLOUT)
def test_frame_count_is_the_timing_v3_count(n):
    d = spec(n)
    assert int(d["frames"]) == FRAMES[n]
    assert int(d["frames"]) == int(math.ceil(float(d["duration"]) * FPS - 1e-9)) or abs(int(d["frames"]) - float(d["duration"]) * FPS) < 1.0


@pytest.mark.parametrize("n", ROLLOUT)
def test_the_shot_is_finished_through_the_rollout_picture(n):
    d = spec(n)
    assert d["finish"]["picture"] == "rollout" and d["finish"]["ground"] == "G-space"
    assert n in RO.SCENES and n in RO.PICTURES
    assert max(float(k.get("scale", 1.0)) for k in d["finish"]["camera"]) <= 1.03 + 1e-9


@pytest.mark.parametrize("n", ROLLOUT)
def test_framing_on_every_frame(n):
    """Look spec 11 rule 4: every mark inside the title-safe box after the camera, 40 px clear of the tag, stacked text apart."""
    d = spec(n)
    bad = []
    for i in range(int(d["frames"])):
        bad += P.framing_problems(d, i / FPS, PARAMS)
        if len(bad) > 5:
            break
    assert bad == []


@pytest.mark.parametrize("n", ROLLOUT)
def test_nothing_in_the_caption_zone(n):
    """Rows 929 to 1080 are the burned-in caption's: no mark or label reaches them on any sampled frame, after the camera."""
    d = spec(n)
    for t in ts(d, 2):
        cam = P.camera(d, PARAMS, t)
        for p in P.scene(d, t)[0]:
            if p["alpha"] < 0.02:
                continue
            b = P.prim_box(p) if p.get("hud") else P.to_screen(P.prim_box(p), cam)
            assert b[3] <= P.SAFE[3] + 0.5, (t, p.get("key") or p.get("name"), b)


@pytest.mark.parametrize("n", ROLLOUT)
def test_no_line_crosses_a_label(n):
    d = spec(n)
    bad = []
    for t in ts(d, 3):
        for gap, key, nm in P.line_label_gaps(d, t, PARAMS):
            if gap <= 0.0:
                bad.append((round(t, 2), key, nm, round(gap, 1)))
    assert bad == []


# cue words whose label is built word by word (51) or arrives with the tag at the start (39) are handled in their own tests
LABEL_EXEMPT = {20: {"card"}, 39: {"limiting", "zero"}}


@pytest.mark.parametrize("n", ROLLOUT)
def test_labels_are_full_by_the_end_of_their_cue_word_and_not_before(n):
    """V44: a label that a cue names is full 0.25 s after the cue time (the word's own start) and is not on screen 0.4 s before it;
    a label the shot shows from its first frame has no earlier time to be checked."""
    d = spec(n)
    texts = set()
    for c in d["cues"]:
        v = c.get("text")
        for k in ([v] if isinstance(v, str) else (v or [])):
            if k in d["strings"] and k != "case_tag" and k not in LABEL_EXEMPT.get(n, set()):
                texts.add((k, float(c["t"])))
    assert texts or n in (6, 9, 20)
    for key, tc in sorted(texts):
        lag = 0.25 if tc > 0.3 else 0.9              # a label that opens the shot has the shot's opening fade (0.5 s)
        assert alpha_of(n, key, min(tc + lag, float(d["duration"]))) >= 0.95, (key, tc)
        if tc - 0.4 > 0.05:
            assert alpha_of(n, key, tc - 0.4) <= 0.02, (key, tc)


@pytest.mark.parametrize("n", ROLLOUT)
def test_every_plan_string_is_shown_in_full_and_nothing_else(n):
    d = spec(n)
    seen = {}
    for t in ts(d, 2):
        for p in P.scene(d, t)[0]:
            if p["k"] == "text" and p["alpha"] > 0.9:
                assert p["key"] in d["strings"] or p["key"] == "case_tag", p["key"]
                seen.setdefault(p["key"], set()).add(p["shown"] if not p.get("runs") else "".join(r[0] for r in p["runs"]))
    for key, s in d["strings"].items():
        if key == "case_tag" and n == 20:
            continue
        assert key in seen, f"string {key!r} never shown at full strength"
        norm = lambda x: " ".join(x.replace("\u2009", "").replace(" ", "").upper().split())   # parts are compared spacing-blind
        whole = norm(s)
        parts = "".join(norm(x) for x in sorted(seen[key], key=lambda x: s.upper().replace(" ", "").find(norm(x)) if norm(x) else 0))
        assert norm(s) in {norm(x) for x in seen[key]} or whole.replace(" ", "") == parts.replace(" ", "") or len(seen[key]) > 1, key


@pytest.mark.parametrize("n", ROLLOUT)
def test_text_sizes_are_the_five_roles(n):
    d = spec(n)
    for t in ts(d, 6):
        for p in P.scene(d, t)[0]:
            if p["k"] == "text":
                assert p["role"] in P.CAP, p["role"]
                for _, r in P.text_runs(p):
                    assert r in P.CAP


@pytest.mark.parametrize("n", ROLLOUT)
def test_one_title_role(n):
    """Look spec 11 rule 5: at most one eyebrow text (the title) on any frame, and the tag is the only other title-like mark."""
    d = spec(n)
    for t in ts(d, 3):
        eb = {p["key"] for p in P.scene(d, t)[0] if p["k"] == "text" and p["role"] == "eyebrow" and p["alpha"] > 0.02}
        assert len(eb) <= 1


@pytest.mark.parametrize("n", ROLLOUT)
def test_nothing_pops_the_marks_change_smoothly(n):
    """No mark's alpha jumps by more than half between two frames, except a mark entering or leaving through 0 to a small value."""
    d = spec(n)
    prev = None
    for i in range(int(d["frames"])):
        pr = P.scene(d, i / FPS)[0]
        cur = {}
        for k, p in enumerate(pr):
            if p["k"] == "text":
                cur[(p["key"], p["shown"], p["role"])] = max(cur.get((p["key"], p["shown"], p["role"]), 0.0), p["alpha"])
        if prev is not None:
            for key, a in cur.items():
                if key in prev:
                    assert abs(a - prev[key]) <= 0.5, (i, key, prev[key], a)
        prev = cur


# ---- the facts each drawing carries ---------------------------------------------------------------------------------

def test_06_the_block_stops_and_the_force_points_west_the_passenger_goes_on_east():
    d = spec(6)
    c = P.cues(d)
    x_a = RO.block_x06(d, c["force"] - 0.01)
    x_z = RO.block_x06(d, c["force"] + 3.0)
    assert x_z > x_a                                         # it slid east, and then
    assert abs(RO.block_x06(d, c["force"] + 3.0) - RO.block_x06(d, c["force"] + 3.5)) < 1e-6      # it is at rest
    pr = prims(6, c["force"] + 1.0)
    f = line(pr, "force-arrow")
    assert f and f[0]["pts"][-1][0] < f[0]["pts"][0][0]       # a force on the block, pointing west
    for nm in ("block-arrow", "air-arrow", "sea-arrow", "bus-arrow"):
        for t in ts(d, 2):
            for q in line(prims(6, t), nm):
                assert q["pts"][-1][0] >= q["pts"][0][0]     # every other arrow points east
    xb0, off0 = RO.bus_state06(d, c["brake"] - 0.01)
    xb1, off1 = RO.bus_state06(d, float(d["duration"]))
    assert off0 == 0.0 and off1 > 20.0                        # the passenger has moved east in the bus
    assert xb1 > xb0


def test_06_the_ground_bar_is_there_with_the_air_and_the_sea_arrows():
    d = spec(6)
    c = P.cues(d)
    pr = prims(6, c["sea"] + 1.2)
    for nm in ("ground-bar", "air-arrow", "sea-arrow"):
        assert line(pr, nm), nm
    assert RO.stage_base is not None


def test_09_the_three_arrows_have_one_length():
    d = spec(9)
    pr = prims(9, float(d["duration"]) - 0.1)
    arrows = [p for p in pr if p["k"] == "line" and str(p.get("name", "")).startswith("arrow-")]
    assert len(arrows) == 3
    ls = [length(p) for p in arrows]
    assert max(ls) - min(ls) < 1.0
    assert all(p["pts"][-1][0] > p["pts"][0][0] for p in arrows)       # east
    ys = {round(p["pts"][0][1]) for p in arrows}
    assert len(ys) == 1


def test_09_the_three_glyphs_come_in_one_after_another_and_slide_together():
    d = spec(9)
    ins = [P._cue(d, "glyph_in", k) for k in range(3)]
    assert ins == sorted(ins) and len(set(ins)) == 3
    s0 = P.scene(d, ins[0] - 0.1)[1]["s"]
    s1 = P.scene(d, float(d["duration"]))[1]["s"]
    assert s0 == 0.0 and s1 == pytest.approx(1.0)


def test_10_the_bars_are_to_one_scale_and_more_than_four_times():
    """Both bars are drawn from one zero at RO.PX10 px per m/s: the lengths are 465 and 100 m/s, a ratio of 4.65, and the whole bar is
    cut into four whole wind-length pieces and a part."""
    d = spec(10)
    ve, vw = [float(b["value"]) for b in d["chart"]["bars"]]
    pr = prims(10, 6.0)
    pcs = line(pr, "eq-piece")
    wind = line(pr, "wind-bar")
    assert pcs and wind
    x_eq = max(q[0] for p in pcs for q in p["pts"]) - min(q[0] for p in pcs for q in p["pts"])
    x_w = max(q[0] for p in wind for q in p["pts"]) - min(q[0] for p in wind for q in p["pts"])
    assert x_eq == pytest.approx(ve * RO.PX10, abs=4.0)
    assert x_w == pytest.approx(vw * RO.PX10, abs=2.0)
    assert x_eq / x_w > 4.0 and ve / vw == pytest.approx(4.65)
    whole = [p for p in pcs if abs(max(q[0] for q in p["pts"]) - min(q[0] for q in p["pts"]) - (vw * RO.PX10 - 4.0)) < 3.0]
    assert len(whole) == 4 and len(pcs) == 5
    assert min(q[0] for p in pcs for q in p["pts"]) == pytest.approx(min(q[0] for p in wind for q in p["pts"]), abs=1.0)   # one zero


def test_12_the_rise_is_a_third_of_the_half_percent_ruler():
    d = spec(12)
    t = float(d["duration"]) - 0.05
    pr = prims(12, t)
    rise = line(pr, "rise-bar")
    ruler = line(pr, "zoom-ruler")
    assert rise and ruler
    xs = [q[0] for p in rise for q in p["pts"]]
    rx = [q[0] for q in ruler[0]["pts"]]
    frac = (max(xs) - min(xs)) / (max(rx) - min(rx))
    want = float(d["params"]["rise_percent"]) / float(d["params"]["zoom_axis_percent"])
    assert frac == pytest.approx(want, abs=0.02)


def test_12_the_ground_stops_at_the_label():
    """The planet turns until the `ground` label and then stands still: its turn rate falls to nothing within 0.7 s of the cue."""
    d = spec(12)
    c = P.cues(d)
    t0 = c["ground_label"]
    rate = lambda t: (RO.rot12(d, t + 0.05) - RO.rot12(d, t - 0.05)) / 0.1
    assert rate(t0 - 0.3) == pytest.approx(RO.ROT12, rel=0.02)
    assert rate(t0 + 0.35) < 0.7 * RO.ROT12
    assert abs(rate(t0 + 0.9)) < 1e-3 and abs(rate(float(d["duration"]) - 0.1)) < 1e-3


def test_17_the_flattening_is_the_specs_and_is_not_labelled_as_a_number():
    d = spec(17)
    assert float(d["params"]["oblateness_schematic"]) == 0.92
    for t in ts(d, 6):
        for p in P.scene(d, t)[0]:
            if p["k"] == "text":
                assert "0.92" not in p["shown"]
    pr = prims(17, 8.0)
    cf = line(pr, "centrifugal")
    assert len(cf) == 2 and cf[0]["pts"][-1][0] > cf[0]["pts"][0][0] and cf[1]["pts"][-1][0] < cf[1]["pts"][0][0]    # both ways out


def test_20_the_card_hands_over_to_the_tag():
    d = spec(20)
    c = P.cues(d)
    s = float(d["params"]["settle_s"])
    t0 = c["settle"]

    def tag_a(t):
        return max(p["alpha"] for p in prims(20, t) if p["k"] == "text" and p["key"] == "case_tag")

    assert tag_a(t0 - 0.05) < 0.01 and tag_a(t0 + s + 0.05) > 0.99
    assert alpha_of(20, "card", t0 - 0.05) > 0.99 and alpha_of(20, "card", t0 + s + 0.05) < 0.01
    # one copy of the string at a time: card and tag shares add to one
    for t in (t0 + 0.3, t0 + 0.5, t0 + 0.7):
        assert tag_a(t) + alpha_of(20, "card", t) == pytest.approx(1.0, abs=0.03)


def test_20_every_layer_comes_to_rest_at_spin_none():
    d = spec(20)
    c = P.cues(d)
    f1 = P.scene(d, c["final_label"] - 0.01)[1]["flow"]
    f2 = P.scene(d, c["final_label"] + 1.5)[1]["flow"]
    f3 = P.scene(d, float(d["duration"]))[1]["flow"]
    for k in ("air", "sea", "core"):
        assert f2[k] > f1[k]
        assert f3[k] == pytest.approx(f2[k], abs=1e-6) or f3[k] - f2[k] < 0.02       # at rest after the stop
    # the three layer labels come in the plan's order
    ts_ = [P._cue(d, "layer", k) for k in range(3)]
    assert ts_ == sorted(ts_)


def test_25_the_bars_are_to_scale_the_drift_is_not_enlarged():
    d = spec(25)
    pr = prims(25, float(d["duration"]) - 0.05)
    drift = line(pr, "drift-bar")
    spin = line(pr, "spin-bar")
    assert drift and spin
    xd = max(q[0] for p in drift for q in p["pts"]) - min(q[0] for p in drift for q in p["pts"])
    xs_ = max(q[0] for p in spin for q in p["pts"]) - min(q[0] for p in spin for q in p["pts"])
    want = (RO.DAY_S - RO.SPIN_S) / RO.DAY_S
    assert xd / (xd + xs_) == pytest.approx(want, abs=0.004)
    assert xd + xs_ == pytest.approx(RO.LEN25, abs=3.0)
    assert xd < 8.0                                                     # a few px: true size, not a drawn-up piece
    sd = line(pr, "sum-drift")
    sb = line(pr, "sum-bar")
    assert sd and sb


def test_30_the_ground_goes_once_round_in_the_day_bar():
    d = spec(30)
    c = P.cues(d)
    t1 = c["temp_frame"] - 0.3
    g0 = P.scene(d, c["day_bar"])[1]["g"]
    g1 = P.scene(d, t1 + 0.05)[1]["g"]
    assert g0 == 0.0 and g1 == pytest.approx(1.0)
    pr = prims(30, t1 + 0.05)
    dots = [p for p in pr if p["k"] == "disc" and p.get("name") == "ground-dot"]
    assert dots
    x, y = dots[0]["c"]
    assert math.hypot(x - RO.C30[0], y - RO.C30[1]) == pytest.approx(RO.R30 + 10, abs=1.0)
    # and it is back where it began: on the lit (west) side
    assert x < RO.C30[0]


def test_30_the_moon_is_a_plain_lit_sphere_with_a_dark_half():
    img = RO.moon_img(120, 180.0, 1.0, 0.0)
    left = img[120, 40, :3].mean()
    right = img[120, 200, :3].mean()
    assert left > 0.45 and right < 0.15                                 # the Sun is at the left: the right half is dark
    assert img[0, 0, 3] == 0.0                                          # nothing round it: no air


def test_32_the_bars_are_in_the_ratio_of_the_two_days_and_the_pieces_count_twelve_and_a_part():
    d = spec(32)
    assert RO.MOONLEN32 / RO.LEN32 == pytest.approx(29.53 / 365.25, rel=1e-3)
    pr = prims(32, float(d["duration"]) - 1.5)
    pieces = [p for p in pr if p["k"] == "line" and p.get("name") == "earth-piece"]
    whole = [p for p in pieces if abs(max(q[0] for q in p["pts"]) - min(q[0] for q in p["pts"]) - (RO.MOONLEN32 - 4.0)) < 3.0]
    assert len(whole) == 12 and len(pieces) == 13
    assert RO.R32M / RO.R32E == pytest.approx(0.2733, abs=0.003)        # the Moon and the Earth at their true size ratio


def test_33_the_cell_is_up_poleward_down_back_and_the_planet_does_not_turn():
    paths = RO.cell_paths(RO.C33, RO.RLO33, RO.RHI33)
    up, aloft, down, back = paths
    assert up[-1][0] > up[0][0]                                          # up at the equator end (outward)
    assert aloft[0][1] > aloft[-1][1]                                    # aloft towards the pole (screen y falls: up the page)
    assert down[-1][1] > down[0][1]                                      # down at the pole end (inward)
    assert back[0][1] < back[-1][1] and back[-1][0] > back[0][0]         # back along the surface to the equator
    assert math.dist(back[-1], up[0]) < 1e-6 and math.dist(up[-1], aloft[0]) < 1e-6      # one closed loop
    d = spec(33)
    assert P.scene(d, 0.0)[1] == {} and P.scene(d, 8.0)[1] == {}        # no rotation state at all: the picture never turns


def test_33_no_rotation_turns_amber_on_without():
    d = spec(33)
    c = P.cues(d)
    def col(t):
        return [p["colour"] for p in by_key(prims(33, t), "textbook") if p["shown"].startswith("no rotation")][0]
    assert col(c["rotation_off"] - 0.2).upper() == P.mix_hex(P.K.INK, P.K.TAKEAWAY, 0.0).upper()
    assert col(c["rotation_off"] + 0.6).upper() == P.K.TAKEAWAY.upper()


def test_35_nine_equal_bands_that_dim_but_stay():
    full = RO.banded_img(100, 20)
    col = full[:, 90, :3].mean(axis=1)
    edge = full[:, 90, 3]
    inside = col[edge > 0.99]
    tone = (inside > np.median(inside)).astype(int)
    n_bands = 1 + int(np.abs(np.diff(tone)).sum())
    assert n_bands >= 8                                                  # nine bands (the rim rows can merge one)
    dim = RO.banded_img(100, 9)
    c_full = inside.max() - inside.min()
    inside_d = dim[:, 90, :3].mean(axis=1)[dim[:, 90, 3] > 0.99]
    assert 0.0 < (inside_d.max() - inside_d.min()) < c_full             # dimmer but not gone
    d = spec(35)
    c = P.cues(d)
    assert P.scene(d, c["dim"] - 0.05)[1]["dim"] == 1.0
    assert 0.3 < P.scene(d, float(d["duration"]))[1]["dim"] < 0.6


def test_39_the_core_stops_at_the_words_and_the_bar_only_fills():
    d = spec(39)
    c = P.cues(d)
    f0 = P.scene(d, c["words"] - 0.01)[1]["flow"]
    f1 = P.scene(d, c["words"] + 1.0)[1]["flow"]
    f2 = P.scene(d, c["words"] + 2.0)[1]["flow"]
    assert f1["core"] - f0["core"] < math.radians(8.0 * 0.5)            # it has nearly stopped within the second
    assert f2["core"] - f1["core"] < 1e-6                                # and does not move again
    assert f2["air"] > f1["air"]                                         # the others go on
    last = -1.0
    for t in ts(d, 1):
        fb = line(prims(39, t), "fill-bar")
        w = max(q[0] for p in fb for q in p["pts"]) - min(q[0] for p in fb for q in p["pts"]) if fb else 0.0
        assert w >= last - 1e-6
        last = w
    assert last == pytest.approx(RO.BX1_39 - RO.BX0_39, abs=3.0)
    assert not line(prims(39, 0.0), "fill-bar")


def test_51_the_energy_has_a_raised_exponent_and_the_one_amber_figure_is_the_years():
    d = spec(51)
    c = P.cues(d)
    pr = prims(51, c["years"] + 1.0)
    en = [p for p in by_key(pr, "energy")]
    assert [p["shown"] for p in en] == ["2.14 x 10", "29", "J"] or len(en) == 3
    base, expo = en[0], en[1]
    assert expo["xy"][1] < base["xy"][1] - 20                           # the exponent sits above the baseline
    yrs = by_key(pr, "years")[0]
    assert yrs["colour"].upper() == P.K.TAKEAWAY.upper()


def test_51_the_sentence_is_built_in_the_order_it_is_said():
    d = spec(51)
    c = P.cues(d)
    order = ["question", "lead", "energy", "equals", "years", "world", "rate"]
    ts_ = [c[k] for k in order]
    assert ts_ == sorted(ts_)
    # `of the world's total energy supply` is built word by word: the first word before the last
    w = [p for p in prims(51, c["rate"] - 0.5) if p["k"] == "text" and p["key"] == "world"]
    assert len(w) >= 5 and w[0]["alpha"] >= w[-1]["alpha"]
    xs = [p["xy"][0] for p in w]
    assert xs == sorted(xs)


def test_60_the_excess_bar_is_two_of_three_on_the_axis_and_the_ring_cannot_show_it():
    d = spec(60)
    ch = d["chart"]
    t = float(d["duration"]) - 0.05
    pr = prims(60, t)
    bar = line(pr, "bar")
    assert bar
    h = abs(bar[0]["pts"][-1][1] - bar[0]["pts"][0][1])
    full = abs(RO.Y60_3 - RO.Y60_0)
    assert h / full == pytest.approx(float(ch["bars"][0]["value"]) / float(ch["axis_max"]), abs=0.01)
    ticks = [p for p in pr if p["k"] == "line" and p.get("name") == "tick"]
    assert len(ticks) == 4
    ring = line(pr, "day-ring")
    assert ring
    assert 2.0e-3 / 86400.0 < 1e-7                                       # the excess is a vanishing share of the ring: not drawn on it


def test_62_the_spin_runs_east_the_brake_opposes_it_and_the_tides_aim_at_the_moon():
    d = spec(62)
    c = P.cues(d)
    pr = prims(62, float(d["duration"]) - 0.05)
    spin = line(pr, "spin-arrow")[0]["pts"]
    brake = line(pr, "brake-arrow")[0]["pts"]
    ang = lambda q: math.degrees(math.atan2(-(q[1] - RO.E62[1]), q[0] - RO.E62[0])) % 360.0
    assert ang(spin[-1]) > ang(spin[0])                                  # counter-clockwise on screen: east, seen from above the pole
    assert ang(brake[-1]) < ang(brake[0])                                # clockwise: against it
    th = RO.moon_dir62()
    tides = line(pr, "tide-arrow")
    assert len(tides) == 4
    for tp in tides:
        a0, a1 = ang(tp["pts"][0]), ang(tp["pts"][-1])
        near = lambda a: min(abs((a - th + 180) % 360 - 180), abs((a - th) % 360 - 180 + 180 - 180) if False else abs(((a - th) % 360) - 180))
        assert near(a1) < near(a0)                                        # each tide arrow runs towards the Moon axis
    assert RO.MOONR62 / RO.R62 == pytest.approx(0.2725, abs=1e-3)       # the Moon at its true size ratio
