"""Look proof v2 (pictures.py, cutaway.py): geometry of shot 21, the 24 : 1 drawing and the count of shot 11, the
cut-away of shot 14, framing, one title role and allowed strings. No picture is rendered here except one small cut-away."""
import math
from pathlib import Path

import numpy as np
import pytest

import spec as S
import grounds as G
import pictures as P
import cutaway as CW

FPS = 24
PROOF = (11, 14, 21)


def spec(n):
    return S.load(S.spec_path(n))


def frames(d, step=1):
    return [i / FPS for i in range(0, int(d["frames"]), step)]


def direction(frm, to):
    """Screen angle in degrees, counter-clockwise (y up), from point frm to point to."""
    return math.degrees(math.atan2(-(to[1] - frm[1]), to[0] - frm[0]))


def adiff(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


# ---- shot 21: amendment 1, third clarification

def test_21_start_mark_star_and_sun_on_one_line():
    d = spec(21)
    g = P.geom21(d, 0.0)
    sun_dir = direction(g["earth"], P.S21_SUN)
    assert adiff(g["mark_deg"], g["star_deg"]) < 1.0
    assert adiff(sun_dir, g["star_deg"]) < 1.0 and adiff(sun_dir, g["mark_deg"]) < 1.0


def test_21_mark_on_star_at_sidereal_cue_and_on_sun_at_solar_cue():
    d = spec(21)
    c = P.cues(d)
    g = P.geom21(d, c["label_star"])
    assert adiff(g["mark_deg"], g["star_deg"]) < 1.0 and abs(g["rot"] - 360.0) < 1.0
    # before that the mark has not yet met the star: '23 h 56 min' is not yet on screen (L07)
    g_b = P.geom21(d, c["label_star"] - 0.2)
    assert g_b["rot"] < 359.0
    prims, _ = P.scene_21(d, c["label_star"] - 0.01)
    assert all(p["alpha"] == 0 for p in prims if p.get("key") == "sidereal")
    g = P.geom21(d, c["label_sun"])
    sun_dir = direction(g["earth"], P.S21_SUN)
    assert adiff(g["mark_deg"], sun_dir) < 1.0
    # the Sun's direction ends changed by the labelled exaggerated angle, in the direction of spin (counter-clockwise)
    theta = float(d["params"]["sun_offset_deg"])
    assert abs(sun_dir - theta) < 0.5 and sun_dir > 0
    # the mark needed more than one turn to face the Sun again
    assert g["rot"] > 360.0 + theta - 0.5


def test_21_star_direction_fixed_and_earth_steps_along_its_orbit():
    d = spec(21)
    e0 = P.geom21(d, 0.0)["earth"]
    e1 = P.geom21(d, float(d["duration"]))["earth"]
    for t in frames(d, 6):
        g = P.geom21(d, t)
        assert g["star_deg"] == P.STAR_DEG
        assert abs(math.hypot(g["earth"][0] - P.S21_SUN[0], g["earth"][1] - P.S21_SUN[1]) - P.S21_D) < 1e-6
    assert math.hypot(e1[0] - e0[0], e1[1] - e0[1]) > 200          # a visible orbital step
    # the Sun's direction and the turn advance together (one law): phi = theta * rot / (360 + theta)
    theta = float(d["params"]["sun_offset_deg"])
    for t in frames(d, 5):
        g = P.geom21(d, t)
        assert abs(direction(g["earth"], P.S21_SUN) - theta * g["rot"] / (360 + theta)) < 0.01


def test_21_spin_is_motion_blurred_and_star_not_drawn_nearer_than_sun():
    d = spec(21)
    c = P.cues(d)
    tm = (c["turn"] + c["label_star"]) / 2
    prims, _ = P.scene_21(d, tm)
    assert sum(1 for p in prims if p.get("name") == "mark") > 1      # several sub-frame positions (180-degree shutter)
    prims, _ = P.scene_21(d, float(d["duration"]))
    assert not any(p.get("name", "").startswith("star") and p["k"] == "disc" for p in prims)
    star = [p for p in prims if p.get("name") == "star-line"][0]
    assert star["pts"][-1][0] > P.S21_SUN[0] + 300                  # the star line runs past the Sun, off toward the edge


def test_21_no_limb_under_the_pole_view():
    assert spec(21)["finish"]["ground"] == "G-space"
    assert "limb_still" not in G.load_params()["grounds"]["G-space"]


# ---- shot 11: true 24 : 1 drawing, a count that is true of what is drawn, timing on 'twenty-four'

def test_11_lengths_drawn_in_true_ratio():
    d = spec(11)
    _, st = P.scene_11(d, float(d["duration"]))
    ratio = int(d["params"]["scale_ratio"])
    assert ratio == 24 and st["long_len"] == ratio * st["unit_len"]
    prims, _ = P.scene_11(d, float(d["duration"]))
    head = [p for p in prims if p.get("name") == "escape-head"][0]
    assert abs(head["pts"][-1][0] - P.X11 - ratio * P.UNIT11) < 1e-6
    copies = [p for p in prims if p.get("name") == "copy"]
    assert len(copies) == 6 * ratio                                 # each copy is one six-part streak


def test_11_unit_exists_before_anything_is_counted_and_count_is_true():
    d = spec(11)
    c = P.cues(d)
    prims, _ = P.scene_11(d, 0.0)
    assert any(p.get("name") == "unit" for p in prims)              # the unit is in the base picture at frame 0
    for t in frames(d):
        prims, st = P.scene_11(d, t)
        n_drawn = sum(1 for p in prims if p.get("name") == "copy") // 6
        assert n_drawn == st["copies"] == P.lay11(d, t)
        shown = [p for p in prims if p.get("key") == "ratio" and p["alpha"] > 0.02]
        if shown:
            assert n_drawn == 24                                    # '24 x' only when 24 copies are drawn
    assert P.lay11(d, c["bracket"]) == 24 and P.lay11(d, c["bracket"] - 0.05) < 24
    assert abs(c["bracket"] - 3.752) < 0.01                         # the word 'twenty-four' (timing-v1)
    assert float(d["duration"]) - (c["bracket"] + 0.35) >= 1.5      # '24 x' held at least 1.5 s


# ---- shot 14: the cut-away

def test_14_arrows_point_east_and_the_hand_off_conserves_the_drawn_total():
    d = spec(14)
    c = P.cues(d)
    for t in frames(d, 3):
        prims, st = P.scene_14(d, t)
        for p in prims:
            if p.get("name", "").startswith("arrow-"):
                assert p["pts"][-1][0] > p["pts"][0][0]              # right is east
        three = sum(2 * P.ARROW_SPAN - st["give"] for _ in range(3))
        if t >= c["ground_arrow_start"] + 1.5:
            assert abs(three + st["span"] - 6 * P.ARROW_SPAN) < 1e-6
    prims, _ = P.scene_14(d, c["ground_arrow_start"] - 0.05)
    assert not any(p.get("name") == "arrow-ground" for p in prims)


def test_14_crust_identifiable_throughout():
    d = spec(14)
    for t in frames(d, 2):
        prims, _ = P.scene_14(d, t)
        lab = sum(p["alpha"] for p in prims if p.get("key") in ("ground", "conserved"))   # crossfade: one label into the next
        assert lab >= 0.4, t
        assert any(p.get("name") == "leader-ground" for p in prims)


def test_14_materials_flow_east_ground_still_until_the_hand_off():
    d = spec(14)
    c = P.cues(d)
    f0, f1 = P.flow14(d, c["ground_arrow_start"]), P.flow14(d, float(d["duration"]))
    for k in ("air", "sea", "core"):
        assert f0[k] > 0 and f1[k] > f0[k]
    assert f0["ground"] == 0 and f1["ground"] > 0
    # the ground gains some spin, the three keep most of theirs (the narration: "hand some of it back")
    assert f1["ground"] < min(f1[k] for k in ("air", "sea", "core"))


def test_14_credit_readable():
    assert P.CAP["credit"] / 1080 >= 0.028
    d = spec(14)
    prims, _ = P.scene_14(d, 0.0)
    cr = [p for p in prims if p.get("key") == "schematic"][0]
    b = P.text_box(cr)
    assert b[3] <= P.SAFE[3] and b[2] <= P.SAFE[2] and b[0] > 960     # a credit position, lower right


def test_cutaway_right_is_east_and_layers_in_order():
    a = CW.floor_to_screen((0, 0), 100, 0.5, -20)
    b = CW.floor_to_screen((0, 0), 100, 0.5, 20)
    assert b[0] > a[0]
    assert 0 < CW.CORE < CW.ROCK < CW.SEA < CW.AIR
    mids = [CW.LAYER_MID[k] for k in ("core", "ground", "sea", "air")]
    assert mids == sorted(mids)


@pytest.mark.skipif(not Path(G.load_params()["cutaway"]["map"]).exists(), reason="Earth lane maps not on this machine")
def test_cutaway_renders_and_flow_moves_while_ground_is_still():
    p = G.load_params()["cutaway"]
    CW.geometry.cache_clear()
    z = {"air": 0.0, "sea": 0.0, "core": 0.0, "ground": 0.0}
    a, _ = CW.render((80, 80), 60.0, p, z)
    b, _ = CW.render((80, 80), 60.0, p, dict(z, air=0.3, sea=0.3, core=0.3))
    c, _ = CW.render((80, 80), 60.0, p, dict(z, ground=0.3))
    CW.geometry.cache_clear()
    assert a.shape[2] == 4 and a[..., 3].max() == pytest.approx(1.0)
    assert float(np.abs(a - b).mean()) > 1e-4 and float(np.abs(a - c).mean()) > 1e-4


# ---- framing, title role, strings (all three)

@pytest.mark.parametrize("n", PROOF)
def test_framing_every_frame(n):
    d = spec(n)
    params = G.load_params()
    probs = []
    for t in frames(d):
        probs += P.framing_problems(d, t, params)
    assert probs == []


def test_framing_check_catches_tag_title_safe_and_leading(monkeypatch):
    d = spec(11)
    real = P.scene

    def bad(sp, t):
        pr, st = real(sp, t)
        pr = pr + [P.L([(300, 120), (400, 120)], "#FFFFFF", 4, 1.0, name="near-tag"),
                   P.L([(1700, 900), (1900, 900)], "#FFFFFF", 4, 1.0, name="off-safe"),
                   P.T(sp, "escape", "note", (900, 500)), P.T(sp, "ground", "note", (900, 520))]
        return pr, st
    monkeypatch.setattr(P, "scene", bad)
    probs = " ".join(P.framing_problems(d, 6.0))
    assert "near-tag within 40 px" in probs and "off-safe outside title-safe" in probs and "stacked" in probs


@pytest.mark.parametrize("n", PROOF)
def test_one_title_role_and_strings_from_the_plan(n):
    d = spec(n)
    seen = set()
    for t in frames(d, 4) + [float(d["duration"])]:
        prims, _ = P.scene(d, t)
        for p in prims:
            if p["k"] != "text":
                continue
            assert p["text"] in d["plan_text"]
            assert p["role"] not in ("title", "heading")
            if p["alpha"] > 0.02:
                seen.add(p["key"])
    assert seen == set(d["strings"])
    roles = {p["role"] for p in P.scene(d, float(d["duration"]))[0] if p["k"] == "text"}
    assert "eyebrow" in roles


def test_takeaway_amber_once_per_shot():
    import tokens as K
    for n in PROOF:
        d = spec(n)
        prims, _ = P.scene(d, float(d["duration"]))
        amber = [p for p in prims if p["k"] == "text" and p["colour"] == K.TAKEAWAY]
        assert len(amber) == 1, n


@pytest.mark.parametrize("n", PROOF)
def test_camera_never_leaves_the_picture(n):
    d = spec(n)
    params = G.load_params()
    for t in frames(d, 2):
        s, cx, cy = P.camera(d, params, t)
        assert s >= 1.0
        assert cx - P.W / (2 * s) >= -1e-6 and cx + P.W / (2 * s) <= P.W + 1e-6
        assert cy - P.H / (2 * s) >= -1e-6 and cy + P.H / (2 * s) <= P.H + 1e-6


def test_orbit_arc_is_not_joined_across_the_earth():
    d = spec(21)
    prims, g = P.scene_21(d, float(d["duration"]))
    E = g["earth"]
    for p in prims:
        if p.get("name") in ("orbit", "orbit-step"):
            for a, b in zip(p["pts"], p["pts"][1:]):
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                assert math.hypot(mx - E[0], my - E[1]) > P.S21_R
