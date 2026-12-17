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
    assert sum(1 for p in prims if p.get("name") == "mark") > 1      # several sub-frame positions (90-degree shutter)
    prims, _ = P.scene_21(d, float(d["duration"]))
    star = [p for p in prims if p.get("name") == "star-line"][0]
    assert star["pts"][-1][0] > P.S21_SUN[0] + 300                  # the star line runs past the Sun, toward the edge


def test_21_fixed_star_glyph_at_the_far_end_beyond_the_sun_and_no_ghost_outline():
    """v3 (V01, V02): a glyph, no text, at the end of the star line and beyond the Sun; no ghost circle over the Earth."""
    d = spec(21)
    for t in (4.0, 6.0, float(d["duration"])):
        prims, g = P.scene_21(d, t)
        glyph = [p for p in prims if p.get("name") == "star-glyph"]
        assert glyph and all(p["alpha"] > 0.5 for p in glyph)
        disc = [p for p in glyph if p["k"] == "disc"][0]
        assert disc["c"][0] > P.S21_SUN[0] + 300                     # beyond the Sun, at the far end
        assert abs(disc["c"][1] - g["earth"][1]) < 1e-6              # on the star line (the line from the Earth)
        line = [p for p in prims if p.get("name") == "star-line"][0]
        assert 20 < disc["c"][0] - line["pts"][-1][0] < 80           # the line ends at the glyph
        assert not any(p["k"] == "disc" and p.get("ring") for p in prims)   # no ghost outline of the starting Earth


def test_21_turn_takes_the_planned_two_seconds_and_blur_is_light():
    d = spec(21)
    c = P.cues(d)
    t1 = c["label_star"]
    dur = float(next(x["dur"] for x in d["cues"] if x["action"] == "turn"))
    assert dur == 2.0 and P.rot21(d, t1) == pytest.approx(360.0)
    assert P.rot21(d, t1 - dur) == 0.0 and P.rot21(d, t1 - dur + 0.05) > 0.0       # the whole 360 degrees takes 2.0 s
    peak = max(P.rot21(d, i / 96 + 0.01) - P.rot21(d, i / 96) for i in range(int((t1 - dur) * 96), int(t1 * 96)))
    assert peak * 96 / FPS < 9.5                                                    # degrees a frame at the peak
    assert P.SHUTTER <= 0.25                                                        # light blur: 90-degree shutter


def test_21_not_to_scale_is_a_credit_for_the_whole_diagram():
    d = spec(21)
    prims, _ = P.scene_21(d, float(d["duration"]))
    n = [p for p in prims if p.get("key") == "notscale"][0]
    b = P.text_box(n)
    assert n["role"] == "credit" and n.get("hud") and b[0] > 960 and b[3] <= P.SAFE[3]     # lower right, not beside the Sun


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
    assert len(copies) == ratio                                     # each copy is one crisp block


def test_11_unit_exists_before_anything_is_counted_and_count_is_true():
    d = spec(11)
    c = P.cues(d)
    prims, _ = P.scene_11(d, 0.0)
    assert any(p.get("name") == "unit" for p in prims)              # the unit is in the base picture at frame 0
    for t in frames(d):
        prims, st = P.scene_11(d, t)
        n_drawn = sum(1 for p in prims if p.get("name") == "copy")
        assert n_drawn == st["copies"] == P.lay11(d, t)
        shown = [p for p in prims if p.get("key") == "ratio" and p["alpha"] > 0.02]
        if shown:
            assert n_drawn == 24                                    # '24 x' only when 24 copies are drawn
    assert P.lay11(d, c["bracket"]) == 24 and P.lay11(d, c["bracket"] - 0.05) < 24
    assert abs(c["bracket"] - 3.752) < 0.01                         # the word 'twenty-four' (timing-v2: unchanged)
    assert float(d["duration"]) - (c["bracket"] + 0.35) >= 1.5      # '24 x' held at least 1.5 s


def test_11_unit_is_a_crisp_block_exactly_one_pitch_long_and_the_ratio_is_on_the_planet():
    """v3 (V12, V09): the unit and each copy have the same length; both start on the planet's limb at 6 o'clock;
    unit arrows ride the equator all round."""
    d = spec(11)
    prims, _ = P.scene_11(d, float(d["duration"]))
    unit = [p for p in prims if p.get("name") == "unit"][0]
    copies = [p for p in prims if p.get("name") == "copy"]
    lu = unit["pts"][1][0] - unit["pts"][0][0]
    assert unit["caps"] is False and all(c["caps"] is False for c in copies)
    assert all(abs((c["pts"][1][0] - c["pts"][0][0]) - lu) < 1e-9 for c in copies)           # exactly one block each
    pitch = copies[1]["pts"][0][0] - copies[0]["pts"][0][0]
    assert abs(pitch - P.UNIT11) < 1e-9 and 0 < P.UNIT11 - lu < 8                              # one block per unit of length
    assert abs(unit["pts"][0][1] - (P.E11[1] + P.R11)) < 8 and abs(unit["pts"][0][0] - P.E11[0]) < 8   # on the limb
    ring = [p for p in prims if p.get("name") == "ring-unit"]
    assert len(ring) >= 8
    for p in ring:                                                                              # on the equator, counter-clockwise
        mx = sum(q[0] for q in p["pts"]) / len(p["pts"]); my = sum(q[1] for q in p["pts"]) / len(p["pts"])
        assert abs(math.hypot(mx - P.E11[0], my - P.E11[1]) - (P.R11 + 14)) < 3
    assert not any(p.get("name") == "zero-ring" for p in prims)


def test_11_each_label_sits_against_its_own_bar_and_the_limb_is_inside_title_safe():
    d = spec(11)
    for t in frames(d):
        prims, _ = P.scene_11(d, t)
        for p in prims:
            if p["k"] == "text" and p.get("key") == "ground" and p["alpha"] > 0.5:
                b = P.text_box(p)
                assert b[0] < P.X11 + 40                              # starts at the unit, not under the long arrow
                assert b[2] < P.X11 + 700                             # two short lines, far shorter than the long arrow
    assert P.E11[0] - P.R11 - 18 >= P.SAFE[0]                         # limb and halo inside title-safe (V11)


# ---- shot 14: the cut-away

def test_14_shells_are_concentric_with_the_disc_and_cut_ends_are_inside_it():
    """V13: the centre of every shell is the disc centre (within 2 px); the cut's ends lie inside the disc."""
    C = P.C14
    cs = CW.shell_centres(C)
    for k, v in cs.items():
        assert math.hypot(v[0] - C[0], v[1] - C[1]) <= 2.0, k
    assert math.hypot(cs["apex"][0] - cs["disc"][0], cs["apex"][1] - cs["disc"][1]) <= 2.0       # apex = the centre
    RS = P.rs14()
    assert abs(RS * CW.AIR - P.R14) < 1e-6                                                          # the disc is the air shell's edge
    for rho in (CW.CORE, CW.ROCK, CW.SEA, CW.AIR):
        for a in range(-45, 46, 5):                                                                 # every point of every cut end
            x, y = CW.floor_to_screen(C, RS, rho, a)
            assert math.hypot(x - C[0], y - C[1]) <= P.R14 + 1e-6


@pytest.mark.skipif(not Path(G.load_params()["cutaway"]["map"]).exists(), reason="Earth lane maps not on this machine")
def test_14_rendered_shells_are_centred_on_the_disc_centre_within_2px():
    """Pixels: along the floor's centre line (straight down from the apex) the shell boundaries are where the rho values
    put them, and the disc's outer edge sits at the same distance from the centre to the left and to the right."""
    p = G.load_params()["cutaway"]
    CW.geometry.cache_clear()
    C, RD = (300.0, 300.0), 220.0
    RS = CW.solid_radius(RD)
    img, (x0, y0) = CW.render(C, RS, p, {"air": 0.0, "sea": 0.0, "core": 0.0, "ground": 0.0})
    CW.geometry.cache_clear()
    a = img[..., 3]
    cx, cy = C[0] - x0, C[1] - y0
    row = a[int(round(cy))]
    xs = np.nonzero(row > 0.3)[0]
    assert abs(((xs.min() + xs.max()) / 2) - cx) <= 2.0                          # disc symmetric about the centre
    assert abs((xs.max() - xs.min()) / 2 - RD) <= 3.0                            # and its radius is R_DISC
    col = img[..., :3][:, int(round(cx))]                                        # centre line down the floor
    def edge(r0, r1):
        want = CW.floor_to_screen(C, RS, 0.5 * (r0 + r1), 0.0)[1] - y0         # mid-shell pixel row
        return col[int(round(want))]
    core, rock, sea = edge(0.0, CW.CORE), edge(CW.CORE, CW.ROCK), edge(CW.ROCK, CW.SEA)
    assert core[0] > core[2] and rock[0] > rock[2] and sea[2] > sea[0]            # hot core, brown rock, blue sea
    for rho, (lo, hi) in ((CW.CORE, (core, rock)), (CW.ROCK, (rock, sea))):      # the colour changes at the shell's radius
        y_edge = CW.floor_to_screen(C, RS, rho, 0.0)[1] - y0
        above, below = col[int(round(y_edge)) - 6], col[int(round(y_edge)) + 6]
        assert np.abs(above - lo).sum() < np.abs(above - hi).sum() and np.abs(below - hi).sum() < np.abs(below - lo).sum()


def test_14_hand_off_arrows_visibly_shorten_and_the_crust_stays_brown():
    d = spec(14)
    c = P.cues(d)
    a0 = P.arrows14(d, c["ground_arrow_start"] - 0.01)
    a1 = P.arrows14(d, float(d["duration"]))
    assert a0["layer"] == 2 * P.ARROW_SPAN and a0["ground"] == 0
    assert a1["layer"] <= 0.75 * a0["layer"]                                  # each of the three is at least 25 per cent shorter
    assert abs(3 * a1["layer"] + a1["ground"] - 3 * a0["layer"]) < 1e-9       # and the ground's arrow is exactly what they gave
    assert a1["ground"] >= 0.8 * a0["layer"]                                  # the ground arrow has become about as long as one of them
    assert float(G.load_params()["cutaway"]["ground_glint"]) == 0.0           # no blue on the crust
    assert (c["ground_arrow_start"] + P.HAND_S) < float(d["duration"]) - 0.5   # the whole transfer is seen
    # comets leave each layer for the ground during the hand-off
    names = set()
    for i in range(int(c["ground_arrow_start"] * 24), int((c["ground_arrow_start"] + P.HAND_S) * 24)):
        names |= {p["name"] for p in P.scene_14(d, i / 24)[0] if p.get("name", "").startswith("packet-")}
    assert names == {"packet-air", "packet-sea", "packet-core"}


def test_14_leaders_stay_outside_the_globe_at_the_cut_end_and_are_haloed():
    d = spec(14)
    prims, _ = P.scene_14(d, float(d["duration"]))
    for k in ("air", "sea"):
        ld = [p for p in prims if p.get("name") == "leader-" + k][0]
        assert ld["pts"][0][0] < P.C14[0] - P.R14 - 40                         # starts well outside the disc
        (xa, ya), (xb, yb) = ld["pts"][0], ld["pts"][-1]
        n = 200
        inside = sum(1 for j in range(n + 1) if math.hypot(xa + (xb - xa) * j / n - P.C14[0], ya + (yb - ya) * j / n - P.C14[1]) < P.R14)
        assert inside / n * math.hypot(xb - xa, yb - ya) < 140                 # air and sea: under 140 px across the globe
    assert any(p.get("name") == "leader-halo-air" for p in prims)


def test_14_arrows_point_east_and_the_hand_off_conserves_the_drawn_total():
    d = spec(14)
    c = P.cues(d)
    for t in frames(d, 3):
        prims, st = P.scene_14(d, t)
        for p in prims:
            if p.get("name", "").startswith("arrow-"):
                assert p["pts"][-1][0] > p["pts"][0][0]              # right is east
        three = sum(2 * P.ARROW_SPAN - st["give"] for _ in range(3))
        assert abs(three + st["span"] - 6 * P.ARROW_SPAN) < 1e-6          # conserved at every frame, not only at the end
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
