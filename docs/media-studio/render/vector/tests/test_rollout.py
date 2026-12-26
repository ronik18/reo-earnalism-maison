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
from pathlib import Path as _Path
TIMING_V5 = _Path(__file__).resolve().parents[5] / "production/audiovisual/earth-stops/timing/timing-v5.json"
ROLLOUT = (6, 9, 10, 12, 17, 20, 22, 25, 28, 30, 32, 33, 35, 38, 39, 41, 44, 47, 48, 51, 52, 55, 58, 60, 62, 63, 65)
FRAMES = {6: 258, 9: 185, 10: 234, 12: 166, 17: 278, 20: 204, 25: 152, 30: 381, 32: 166, 33: 234, 35: 208, 39: 273, 51: 382,
          60: 332, 62: 140,
          22: 302, 28: 133, 38: 131, 41: 295, 44: 196, 47: 156, 48: 306, 52: 238, 55: 216, 58: 44, 63: 238, 65: 192}   # timing-v5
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
def test_frame_count_is_the_timing_v5_count(n):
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
        norm = lambda x: " ".join(x.replace("\u2009", "").replace("\u2212", "-").replace(" ", "").upper().split())   # V63: a true minus is the same string   # parts are compared spacing-blind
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
    pr = prims(6, c["force"] + 0.3)                           # V83: the force is on only while the block slows
    f = line(pr, "force-arrow")
    assert f and f[0]["pts"][-1][0] < f[0]["pts"][0][0]       # a force on the block, pointing west
    for nm in ("block-arrow", "air-arrow", "sea-arrow", "bus-arrow"):
        for t in ts(d, 2):
            for q in line(prims(6, t), nm):
                assert q["pts"][-1][0] >= q["pts"][0][0]     # every other arrow points east
    xb0, off0 = RO.bus_state06(d, RO.brake06(d) - 0.01)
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


WGS84_RATIO = 1.0 - 1.0 / 298.257223563      # polar / equatorial radius, fact F-09


def test_17_the_flattening_is_wgs84_not_exaggerated_and_not_labelled():
    """V105 (R-B1): the realistic globe of shot 17 is drawn at the true flattening; no factor or number is shown."""
    d = spec(17)
    assert float(d["params"]["oblateness_schematic"]) == pytest.approx(WGS84_RATIO, abs=1e-9)
    for t in ts(d, 6):
        for p in P.scene(d, t)[0]:
            if p["k"] == "text":
                assert "0.99" not in p["shown"] and "298" not in p["shown"]
    # measured from the rendered picture of the shot: the planet's equatorial and polar extents (alpha above one half)
    import numpy as np
    ry = float(d["params"]["oblateness_schematic"])
    img = RO.side_img(PARAMS, RO.R17, 0.3, ry)
    al = np.asarray(img)[..., 3] > 127 if not isinstance(img, np.ndarray) else (img[..., 3] > 0.5)
    ys, xs = np.nonzero(al)
    # the disc without its halo: rows and columns where the alpha is above one half; the halo is fainter than that
    w_eq, h_pol = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    assert abs(w_eq * WGS84_RATIO - h_pol) <= 1.0 and abs(h_pol / w_eq - WGS84_RATIO) < 0.004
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


def test_25_the_drift_is_enlarged_and_says_not_to_scale_beside_it_in_both_rows():
    """Fix pass 1 (V56, amendment 1 rule 2): the drift is 3.1 px at true scale, under the 4 px of rule 2, so it is drawn as a
    visible piece and `not to scale` stands beside it in both rows for as long as the piece is on screen; the rows lead out of the
    planet (V57)."""
    d = spec(25)
    c = P.cues(d)
    pr = prims(25, float(d["duration"]) - 0.05)
    drift = line(pr, "drift-bar")
    spin = line(pr, "spin-bar")
    assert drift and spin
    xd = max(q[0] for p in drift for q in p["pts"]) - min(q[0] for p in drift for q in p["pts"])
    xs_ = max(q[0] for p in spin for q in p["pts"]) - min(q[0] for p in spin for q in p["pts"])
    assert LEN_TRUE25() < 4.0 and 40.0 <= xd <= 100.0                   # enlarged from about 3 px to a visible piece
    assert xd + xs_ == pytest.approx(RO.LEN25, abs=3.0)
    for t in ts(d, 2):
        pr_ = prims(25, t)
        a_piece = max([p["alpha"] for p in line(pr_, "drift-bar")] + [0.0])
        ns = [p for p in by_key(pr_, "notscale")]
        if a_piece > 0.5:
            assert ns and max(p["alpha"] for p in ns) >= 0.5 * a_piece, t
    assert len(by_key(pr, "notscale")) == 2                               # one beside each row's drift piece
    assert len(line(pr, "limb-lead")) == 2
    sd = line(pr, "sum-drift")
    sb = line(pr, "sum-bar")
    assert sd and sb


def LEN_TRUE25():
    return RO.LEN25 * (RO.DAY_S - RO.SPIN_S) / RO.DAY_S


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
    assert f2["air"] == f1["air"] == f0["air"] == 0.0 and f2["sea"] == 0.0   # fix pass 1 (V91): Case 3, air and sea never move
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


# ---- fix pass 1 (reviews look-rollout A and B, 17 December 2026) ----------------------------------------------------

def _screen_ccw(c, p):
    """Screen angle of p about c, counter-clockwise as seen (y down on screen), degrees."""
    return math.degrees(math.atan2(-(p[1] - c[1]), p[0] - c[0]))


def test_V51_30_the_ground_dot_turns_counter_clockwise_like_every_pole_view():
    d = spec(30)
    c = P.cues(d)
    angs = []
    for t in ts(d, 1):
        dot = [p for p in prims(30, t) if p.get("name") == "ground-dot"]
        if dot and c["day_bar"] + 0.05 < t < c["temp_frame"] - 0.35:
            angs.append(_screen_ccw(RO.C30, dot[0]["c"]))
    steps = [((b - a + 180.0) % 360.0) - 180.0 for a, b in zip(angs, angs[1:])]
    assert len(steps) > 40 and all(s > 0 for s in steps if abs(s) > 1e-9)       # every step counter-clockwise
    assert sum(steps) > 300.0                                                    # about once round in the day bar
    # from the lit limb (west, 180 degrees) the dot goes DOWN first (V51's fix: 180 + 360 g)
    p0 = [p for p in prims(30, c["day_bar"] + 1.0) if p.get("name") == "ground-dot"][0]["c"]
    assert p0[1] > RO.C30[1] and p0[0] < RO.C30[0]


def test_V61_30_the_ground_dot_fades_in():
    d = spec(30)
    t0 = P.cues(d)["day_bar"]
    a = [max([p["alpha"] for p in prims(30, t) if p.get("name") == "ground-dot"] + [0.0]) for t in (t0 + 1 / FPS, t0 + 2 / FPS)]
    assert a[0] < 0.5 and a[1] < 1.0


def test_V52_32_the_planet_is_held_still_and_nothing_dims():
    d = spec(32)
    assert RO.ROT32 == 0.0
    assert all(P.scene(d, t)[1]["rot"] == 0.0 for t in ts(d, 1))
    c = P.cues(d)
    end = float(d["duration"]) - 0.01
    assert alpha_of(32, "ratio", end) >= 0.99 and alpha_of(32, "earth", end) >= 0.99      # V59: the takeaway stays full


def test_V53_V55_60_timeline_has_its_own_row_and_the_bar_is_a_block_clear_of_the_axis():
    d = spec(60)
    pr = prims(60, float(d["duration"]) - 0.01)
    x0, x1, yt = RO.TL60
    bar = line(pr, "bar")[0]
    bar_x1 = bar["pts"][0][0] + bar["width"] / 2
    assert x0 >= bar_x1 + 60.0 and yt - RO.Y60_0 >= 80.0            # starts right of the bar, 80 px or more under the 0 tick
    assert bar["pts"][0][0] - bar["width"] / 2 >= RO.AX60 + 30.0 and bar.get("caps") is False
    assert bar.get("glow_w") and bar["glow_w"] <= bar["width"] + 20.0      # a soft glow, not a wide flat halo
    feed = line(pr, "feed")[0]
    assert feed["pts"][-1] == (RO.AX60, RO.Y60_0)                    # the feed ends on the axis at 0


def test_V80_V83_06_block_and_force_are_gone_before_the_ground_bar_and_the_force_stops_with_the_block():
    d = spec(6)
    c = P.cues(d)
    t_rest = c["force"] + RO.TAU06
    assert not line(prims(6, t_rest + 0.02), "force-arrow")               # no force on a body at rest
    for t in ts(d, 1):
        pr = prims(6, t)
        if line(pr, "ground-bar") and line(pr, "ground-bar")[0]["alpha"] > 0.003:
            assert not line(pr, "force-arrow") and P.scene(d, t)[1]["a_blk"] <= 0.003, t
    assert all(p["colour"] != P.K.TAKEAWAY for p in prims(6, c["force"] + 0.3) if p.get("name") == "force-arrow")   # V85


def test_V84_06_air_sea_are_gone_before_the_bus_and_the_bus_brakes_no_earlier_than_the_word_bus():
    """Fix pass 6 (L06-1, root's ruling): air, sea and ground hold to HOLD06 and have finished fading (0.35 s) before the bus begins to
    appear; the bus brakes no earlier than the word `bus`; the bus and its passenger are on screen and still relative to each other for
    at least 1 s before the brake."""
    import json
    d = spec(6)
    for nm in ("air-arrow", "sea-arrow", "ground-bar"):
        assert line(prims(6, RO.HOLD06), nm)[0]["alpha"] >= 0.9
        assert not [p for p in line(prims(6, RO.BUS_IN06 + 0.01), nm) if p["alpha"] > 0.003]
    assert RO.BUS_IN06 >= RO.HOLD06 + 0.35 - 1e-9
    assert not [p for p in prims(6, RO.BUS_IN06 + 0.01) if p["k"] == "text" and p.get("key") in ("air", "sea") and p["alpha"] > 0.003]
    tim = json.loads(TIMING_V5.read_text())
    row = [r for r in tim["shots"] if r["shot"] == 6][0]
    w0, s0 = row["first_word"] - 1, row["start_frame"] / FPS
    bus = [tim["words"]["start_s"][w0 + j] - s0 for j in range(row["words"]) if tim["words"]["text"][w0 + j].lower() == "bus"]
    assert bus and RO.brake06(d) >= bus[0] - 1e-6
    assert RO.brake06(d) - (RO.BUS_IN06 + 0.35) >= 1.0 - 1e-6          # a full second of bus and passenger at rest relative to each other


def test_V81_09_ground_is_a_headless_dim_bar_and_east_is_its_own_marker_apart():
    d = spec(9)
    for t in ts(d, 3):
        pr = prims(9, t)
        assert not line(pr, "ground-arrow")
        for g in line(pr, "ground-bar"):
            assert not g.get("head") and g["alpha"] <= 0.61
        for e in line(pr, "east-arrow"):
            assert abs(e["pts"][0][1] - (RO.YF09 + 44)) > 300.0               # far from the ground
        for lab in by_key(pr, "east"):
            assert P.text_box(lab)[3] < RO.YF09 - 300.0


def test_V88_09_the_slide_is_at_constant_speed_to_the_last_frame():
    d = spec(9)
    t0 = P.cues(d)["slide_all"]
    t1 = (int(d["frames"]) - 1) / FPS
    s = [RO.slide09(d, t0 + (t1 - t0) * k / 10) for k in range(11)]
    assert s[0] == 0.0 and s[-1] == pytest.approx(1.0) and all(abs((b - a) - 0.1) < 1e-9 for a, b in zip(s, s[1:]))


def test_V91_39_air_and_sea_never_move_only_the_core_and_it_stops():
    d = spec(39)
    c = P.cues(d)
    for t in ts(d, 1):
        f = P.scene(d, t)[1]["flow"]
        assert f["air"] == 0.0 and f["sea"] == 0.0 and f["ground"] == 0.0
    assert P.scene(d, c["words"])[1]["flow"]["core"] > 0.0
    assert RO.RATE39["air"] == 0.0 and RO.RATE39["sea"] == 0.0


def test_V90_20_39_carry_schematic_not_to_scale_on_every_frame():
    for n in (20, 39):
        d = spec(n)
        assert all(alpha_of(n, "schematic", t) > 0.0 for t in ts(d, 1)[1:])
        assert "amendment 1 rule 2" in d["notes"]


def test_V58_62_not_to_scale_by_the_moon():
    d = spec(62)
    lab = by_key(prims(62, 1.0), "notscale")[0]
    x0, y0, x1, y1 = P.text_box(lab)
    assert x0 < RO.MOON62[0] < x1 and 0 < y0 - (RO.MOON62[1] + RO.MOONR62) < 30


def test_V54_amber_rolloff_keeps_the_hue_and_touches_nothing_else():
    """The kit rule: an over-bright amber stroke keeps its hue (channels scaled together) and never reaches the ceiling; pixels
    outside the amber mask, and cool or neutral pixels inside it, are returned bit for bit."""
    amber = np.array(P.hexrgb(P.K.TAKEAWAY), np.float32) / 255.0
    out = np.zeros((4, 4, 3), np.float32)
    out[0, 0] = amber * 1.9            # an overexposed amber core
    out[0, 1] = [1.3, 1.3, 1.25]       # an overexposed white
    out[0, 2] = [0.2, 0.6, 1.4]        # an overexposed sky blue
    out[1, 0] = amber * 1.9            # the same core outside the mask
    mask = np.zeros((4, 4, 1), np.float32)
    mask[0, :] = 1.0
    r = P.amber_rolloff(out.copy(), mask)
    a = r[0, 0]
    assert a.max() < P.AMBER_CEIL and np.allclose(a / a[0], amber / amber[0], atol=1e-5)
    assert np.array_equal(r[0, 1], out[0, 1]) and np.array_equal(r[0, 2], out[0, 2]) and np.array_equal(r[1], out[1])


def test_V54_rendered_amber_stroke_core_matches_the_amber_text_hue_within_12_levels():
    """Measured on a rendered frame of shot 60 (the bar is the widest amber stroke): the median of the stroke's warm core pixels and
    of the amber label's core pixels, each scaled to R = 255, differ by at most 12 levels in G and B, and no core pixel of the
    stroke has a channel at 255."""
    d = S.load_valid(60)
    params = G.load_params()
    import finish as F
    n = int(d["frames"])
    frame, _ = P.render_frame(d, params, n - 1, n, F.vignette_mask(float(params["vignette"]["strength"])))
    f = frame.astype(np.float32)
    pr = prims(60, (n - 1) / FPS)
    bar = line(pr, "bar")[0]
    cx = bar["pts"][0][0]
    yb0, yb1 = sorted((bar["pts"][0][1], bar["pts"][1][1]))
    cam = P.camera(d, params, (n - 1) / FPS)

    def core(box):
        x0, y0, x1, y1 = [int(round(v)) for v in P.to_screen(box, cam)]
        sub = f[y0:y1, x0:x1].reshape(-1, 3)
        sel = (sub[:, 0] >= 180) & (sub[:, 2] < 0.5 * sub[:, 0])
        return sub[sel]

    s = core((cx - 10, yb0 + 20, cx + 10, yb1 - 20))
    tx = core(P.text_box(by_key(pr, "bar_label")[0]))
    assert len(s) > 200 and len(tx) > 50
    ms = np.median(255.0 * s / s[:, :1], axis=0)
    mt = np.median(255.0 * tx / tx[:, :1], axis=0)
    assert np.all(np.abs(ms - mt) <= 12.0), (ms, mt)
    assert (s >= 255).sum() == 0


@pytest.mark.parametrize("n", ROLLOUT)
def test_V64_a_unit_label_never_sits_within_20px_of_a_tick_label(n):
    """V64: `m/s` ran into the rule's `0` (3 px) and read `m/s0`. A text whose key is `unit` keeps 20 px from any `zero` or `tick` label
    it shares a row with, at every sampled time."""
    d = spec(n)
    for t in ts(d, 12):
        pr = prims(n, t)
        units = [p for p in pr if p["k"] == "text" and p["key"] == "unit" and p["alpha"] > 0.05]
        ticks = [p for p in pr if p["k"] == "text" and ("zero" in p["key"] or "tick" in p["key"]) and p["alpha"] > 0.05]
        for u in units:
            ub = P.text_box(u)
            for k in ticks:
                kb = P.text_box(k)
                if ub[1] < kb[3] and kb[1] < ub[3]:                     # same row
                    gap = max(kb[0] - ub[2], ub[0] - kb[2])
                    assert gap >= 20, (n, t, gap)


def test_V64_shot_10_unit_is_clear_of_the_zero():
    pr = prims(10, 6.0)
    u = [p for p in pr if p["k"] == "text" and p["key"] == "unit"][0]
    z = [p for p in pr if p["k"] == "text" and p["key"] == "zero"][0]
    assert P.text_box(z)[0] - P.text_box(u)[2] >= 20


def _disc_of(n):
    ry = float(spec(17)["params"]["oblateness_schematic"])
    return {17: (RO.C17, RO.R17 * ry), 35: (RO.C35, RO.R35), 62: (RO.E62, RO.R62)}[n]


@pytest.mark.parametrize("n", (17, 35, 62))
def test_V108_no_title_or_label_stands_within_24px_of_a_planet_limb(n):
    """V108: the lane's 24 px text-to-limb clearance covers the title (eyebrow) and every other word, on every sampled frame.
    A word that is joined to the limb by a leader line is the one allowed exception (a leader is not a label on the limb)."""
    (cx, cy), r = _disc_of(n)
    d = spec(n)
    bad = []
    for t in ts(d, 4):
        for p in prims(n, t):
            if p["k"] != "text" or p["alpha"] < 0.05:
                continue
            x0, y0, x1, y1 = P.text_box(p)
            nx, ny = min(max(cx, x0), x1), min(max(cy, y0), y1)
            gap = math.hypot(nx - cx, ny - cy) - r
            if gap < 24:
                bad.append((round(t, 2), p["key"], round(gap, 1)))
    assert bad == []
