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


def test_21_star_direction_is_two_still_parallel_lines_running_off_frame_and_no_glyph():
    """v4 (V25, V27; reverses the v3 glyph test): the star's direction does not change, so nothing that stands for the
    star moves on screen. Two parallel dashed lines, one from where the Earth began and one from where it stands as the turn ends, run
    off frame to the right with an arrowhead; no glyph sits at a finite place (a star at infinity has none)."""
    d = spec(21)
    c = P.cues(d)
    E0 = (P.S21_SUN[0] - P.S21_D, P.S21_SUN[1])
    E_end = P.geom21(d, c["label_star"])["earth"]                    # where the Earth stands as the mark meets the star direction
    seen = {}
    for t in [x for x in frames(d, 2) if x >= c["earth_and_stars"]] + [float(d["duration"])]:
        prims, g = P.scene_21(d, t)
        assert not [p for p in prims if p.get("name") == "star-glyph"]
        for nm in ("star-line-start", "star-line"):
            ln = [p for p in prims if p.get("name") == nm][0]
            (xa, ya), (xb, yb) = ln["pts"][0], ln["pts"][-1]
            assert ya == yb                                          # horizontal: the star's direction (STAR_DEG = 0) never changes
            assert xb == P.STAR_END and xb > P.S21_SUN[0] + 300 and xa < P.S21_SUN[0]
            seen.setdefault(nm, set()).add((round(xa, 6), round(ya, 6), xb, yb))
    assert all(len(v) == 1 for v in seen.values())                   # both lines are still on screen for the whole shot
    assert [round(v) for v in list(seen["star-line-start"])[0][:2]][1] == round(E0[1])
    assert [round(v) for v in list(seen["star-line"])[0][:2]][1] == round(E_end[1])
    assert abs(E_end[1] - E0[1]) > 200                               # parallel, and offset by the Earth's orbital step
    # the second line arrives during the turn; the first is there from 'today'
    p_t = lambda t, nm: [p for p in P.scene_21(d, t)[0] if p.get("name") == nm][0]["alpha"]
    assert p_t(c["turn"], "star-line") == 0 and p_t(c["label_star"], "star-line") > 0.8 and p_t(c["label_star"], "star-line-start") > 0.8
    # no ghost circle over the Earth, and the start dot is drawn only once the Earth has left it (V28)
    for t in (4.0, 6.0, float(d["duration"])):
        prims, g = P.scene_21(d, t)
        assert not any(p["k"] == "disc" and p.get("ring") for p in prims)
    for t in frames(d):
        prims, g = P.scene_21(d, t)
        for p in prims:
            if p.get("name") == "earth-start-dot" and p["alpha"] > 0.02:
                assert math.hypot(p["c"][0] - g["earth"][0], p["c"][1] - g["earth"][1]) > P.S21_R


def test_21_first_star_line_starts_at_the_start_dot_and_both_lines_end_at_a_still_star_mark():
    """v5 (V32, V01): the first star line starts at the start dot (hidden only where the Earth's disc is, its dashes stay
    where they are), and each line ends in an arrowhead and, beyond it, a still star mark on the line's own row: the
    marks are the same on every frame, so the lines visibly point at a fixed star."""
    d = spec(21)
    c = P.cues(d)
    E0 = (P.S21_SUN[0] - P.S21_D, P.S21_SUN[1])
    seen = {}
    for t in [x for x in frames(d, 2) if x >= c["earth_and_stars"]] + [float(d["duration"])]:
        prims, g = P.scene_21(d, t)
        first = [p for p in prims if p.get("name") == "star-line-start"][0]
        assert first["pts"][0] == E0                                           # starts at the start dot
        assert first["clip_out"][1] == P.S21_R + 14 and first["clip_out"][0] == g["earth"]   # only the disc hides it
        for nm in ("star-line-start", "star-line"):
            ln = [p for p in prims if p.get("name") == nm][0]
            head = [p for p in prims if p.get("name") == nm + "-head"][0]
            mk = [p for p in prims if p.get("name") == nm.replace("line", "mark")][0]
            assert mk["c"][1] == ln["pts"][0][1] and mk["c"][0] > head["pts"][-1][0] + head["head"]       # beyond the arrowhead, on the row
            seen.setdefault(nm, set()).add(mk["c"])
    assert all(len(v) == 1 for v in seen.values())                              # the star marks never move
    # the visible part of the first line reaches the start dot once the Earth has left it, and never lies inside the disc
    prims, g = P.scene_21(d, float(d["duration"]))
    first = [p for p in prims if p.get("name") == "star-line-start"][0]
    segs = P.visible_segments(first)
    assert min(q[0] for s_ in segs for q in s_) < E0[0] + 30
    for s_ in segs:
        for q in s_:
            assert math.hypot(q[0] - g["earth"][0], q[1] - g["earth"][1]) >= P.S21_R + 14 - 1e-6


def test_21_travelled_path_runs_beside_the_earth_and_its_head_never_points_into_the_disc():
    """v5 (V26, V06; replaces the v4 test of a chevron on the orbit): the step along the orbit is a path BESIDE the Earth,
    the orbit shifted left by PATH_DX, from the level of the start dot to the level of the Earth's centre. Its one head points
    the way the Earth travels, is level with the centre, and the ray along it never comes within a radius of the disc."""
    d = spec(21)
    c = P.cues(d)
    n_checked = 0
    for t in [x for x in frames(d, 2) if x >= c["turn"] + 0.2] + [float(d["duration"])]:
        prims, g = P.scene_21(d, t)
        path = [p for p in prims if p.get("name") == "orbit-step"]
        if not path:
            continue
        path = path[0]
        E = g["earth"]
        n_checked += 1
        assert path["head"] and not any(p.get("name") == "orbit-chevron" for p in prims)
        for q in path["pts"]:                                             # the orbit, shifted left: clear of the disc by 60 px
            assert abs(math.hypot(q[0] + P.PATH_DX - P.S21_SUN[0], q[1] - P.S21_SUN[1]) - P.S21_D) < 1e-6
            assert math.hypot(q[0] - E[0], q[1] - E[1]) > P.S21_R + 60
        tip, prev = path["pts"][-1], path["pts"][-2]
        assert abs(tip[1] - E[1]) < 1e-6                                  # the head is level with the Earth's centre
        assert abs(path["pts"][0][1] - P.S21_SUN[1]) < 1e-6                # and the tail with the start dot
        dx, dy = tip[0] - prev[0], tip[1] - prev[1]
        assert dy > 0                                                     # the way the Earth travels (down the orbit)
        for k in range(0, 700, 10):                                       # the ray along the head never gets near the disc
            r = (tip[0] + dx / math.hypot(dx, dy) * k, tip[1] + dy / math.hypot(dx, dy) * k)
            assert math.hypot(r[0] - E[0], r[1] - E[1]) > P.S21_R + 20
        ext = [p for p in prims if p.get("name") == "path-ext-head"][0]   # tied to the Earth's limb by an extension line
        assert abs(ext["pts"][-1][0] - (E[0] - P.S21_R - 14)) < 1e-6
    assert n_checked > 20


def test_21_angle_arc_ends_exactly_on_its_two_lines_at_1920_by_1080():
    """v5 (V31): the angle arc starts on the second star line and ends on the Sun line, within 1 px, on every frame it is
    drawn (it used to run about 20 px past the star line into `23 h 56 min`)."""
    d = spec(21)
    c = P.cues(d)
    y_star = P.geom21(d, c["label_star"])["earth"][1]
    n = 0
    for t in [x for x in frames(d, 1) if x >= c["sun_line"]] + [float(d["duration"])]:
        prims, g = P.scene_21(d, t)
        arc = [p for p in prims if p.get("name") == "angle-arc"][0]
        if arc["alpha"] < 0.05:
            continue
        n += 1
        x0, y0 = arc["pts"][0]
        assert abs(y0 - y_star) < 1.0                                     # starts on the star line (it is horizontal at y_star)
        sun = [p for p in prims if p.get("name") == "sun-line"][0]
        (ax, ay), (bx, by) = sun["pts"]
        x1, y1 = arc["pts"][-1]
        dist = abs((bx - ax) * (ay - y1) - (ax - x1) * (by - ay)) / math.hypot(bx - ax, by - ay)
        assert dist < 1.0                                                 # ends on the Sun line
        assert all(q[1] <= y_star + 1.0 for q in arc["pts"])              # never crosses to the far side of the star line
    assert n > 40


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
    assert abs(c["bracket"] - 3.595) < 0.01                         # the word 'twenty-four' (timing-v4; 3.615 in timing-v3, 3.752 in timing-v2)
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


def test_14_hand_off_arrows_visibly_shorten_and_the_ground_arrow_ends_the_smallest_and_the_crust_stays_brown():
    """v6 (V39; changes the v5 test in kind: v5 required the ground arrow to end about as long as one giver, which made it the
    largest arrow in the picture): each of air, sea and core gives a share and keeps most of its length, the ground's arrow is
    exactly the sum of what they gave, and it ends shorter than every one of the three (plan row 14: `a small east arrow`)."""
    d = spec(14)
    c = P.cues(d)
    a0 = P.arrows14(d, c["ground_arrow_start"] - 0.01)
    a1 = P.arrows14(d, float(d["duration"]))
    assert a0["layer"] == 2 * P.ARROW_SPAN and a0["ground"] == 0
    assert a1["layer"] <= 0.88 * a0["layer"]                                  # each of the three is visibly shorter (at least 12 per cent)
    assert abs(3 * a1["layer"] + a1["ground"] - 3 * a0["layer"]) < 1e-9       # and the ground's arrow is exactly what they gave
    assert 0 < a1["ground"] <= 0.6 * a1["layer"]                              # ... which is the smallest arrow: less than 60 per cent of a giver's
    prims, _ = P.scene_14(d, float(d["duration"]))
    deg = {}
    for p in prims:
        if p.get("name", "").startswith("arrow-"):
            deg[p["name"]] = p
    assert set(deg) == {"arrow-air", "arrow-sea", "arrow-core", "arrow-ground"}
    assert float(G.load_params()["cutaway"]["ground_glint"]) == 0.0           # no blue on the crust
    assert (c["ground_arrow_start"] + P.HAND_S) < float(d["duration"]) - 0.5   # the whole transfer is seen
    # the hand-off glow runs along the interfaces during the hand-off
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


def _ground_label_pieces(prims):
    return [p for p in prims if p["k"] == "text" and p.get("key") == "ground"]


def test_14_stopped_is_never_drawn_while_the_ground_arrow_has_length():
    """v6 (V38; replaces the v5 test that required `ground: stopped` on every frame, which kept a false word on screen for the
    last 2.9 s beside a growing east arrow). Root's decision: the label reads `ground: stopped` until `hand`; from `hand` the word
    `stopped` with its colon fades out over about 0.3 s and the name `ground` stays. The ground's arrow starts to grow only
    after that fade, so on every frame where the arrow has length the word `stopped` is not drawn at all."""
    d = spec(14)
    c = P.cues(d)
    t_hand = c["ground_arrow_start"]
    n_len = n_stopped = 0
    for i in range(int(d["frames"])):
        t = i / FPS
        prims, st = P.scene_14(d, t)
        stopped = [p for p in _ground_label_pieces(prims) if "stopped" in p["shown"]]
        has_len = st["span"] > 0 or any(p.get("name") == "arrow-ground" for p in prims)
        if has_len:
            n_len += 1
            assert all(p["alpha"] <= 0.003 for p in stopped), t               # not drawn (Layer.draw skips alpha <= 0.003)
        if stopped and stopped[0]["alpha"] > 0.003:
            n_stopped += 1
        if t < t_hand:
            assert stopped and stopped[0]["alpha"] == 1.0, t                  # until `hand` the whole label is there, at full level
    assert n_len > 50 and n_stopped > 200
    # the fade itself: about 0.3 s, from `hand`
    assert abs(P.STOPPED_FADE - 0.3) < 1e-9
    a = lambda t: [p for p in _ground_label_pieces(P.scene_14(d, t)[0]) if "stopped" in p["shown"]][0]["alpha"]
    assert a(t_hand) == 1.0 and 0.2 < a(t_hand + 0.15) < 0.8 and a(t_hand + 0.3) < 1e-9
    # the arrow has no length before the fade is over, and the shown pieces are the plan's own string split in two
    assert P.arrows14(d, t_hand + 0.3)["ground"] < 1e-6 and P.arrows14(d, t_hand + 0.5)["ground"] > 0.0
    prims, _ = P.scene_14(d, 0.5)
    assert "".join(p["shown"] for p in sorted(_ground_label_pieces(prims), key=lambda p: p["xy"][0])) == d["strings"]["ground"]


def test_14_the_name_ground_is_visible_on_every_frame_after_it_first_appears_and_stays_in_place():
    """v6 (V38; the v4 review asked for the ground to stay NAMED, which is what this checks): from the first frame the label is
    drawn to the last, the name `ground` is on screen at full level, at one fixed place, with its leader to the ground's
    band; once the ground's own arrow has grown that arrow is there too."""
    d = spec(14)
    c = P.cues(d)
    first, where = None, set()
    for t in frames(d, 1):
        prims, _ = P.scene_14(d, t)
        name = [p for p in _ground_label_pieces(prims) if p["shown"] == "ground"]
        if first is None and name and name[0]["alpha"] > 0.02:
            first = t
        if first is not None:
            assert name and name[0]["alpha"] >= 0.99, t
            where.add(tuple(name[0]["xy"]))
            # fix pass 1 (V60): during the cross-fade (the word's 0.3 s fade plus the new leader's 0.15 s) the leader dips, never gone
            cf = c["ground_arrow_start"] <= t <= c["ground_arrow_start"] + P.STOPPED_FADE + P.LEADER_IN14
            assert any(p.get("name") == "leader-ground" and p["alpha"] > (0.0 if cf else 0.4) for p in prims) or cf, t
        if t >= c["ground_arrow_label"]:
            assert any(p.get("name") == "arrow-ground" for p in prims), t
    assert first is not None and first <= c["ground_arrow_start"]
    assert len(where) == 1                                                  # in place: the name never moves
    # the name keeps the place it has inside `ground: stopped` (right edge of the whole string at LX14)
    x0 = next(iter(where))[0]
    assert abs(x0 - (P.LX14 - P._advance(d["strings"]["ground"], "note"))) < 1e-6


def test_14_hand_off_glow_is_a_thin_pale_line_and_every_arrow_is_drawn_above_it():
    """v5 (V33): the hand-off's line of light is 6 px or thinner and paler than the arrows' blue, and it is drawn before the
    arrows, so the arrowheads stay above it on every frame of the hand-off."""
    d = spec(14)
    c = P.cues(d)
    n = 0
    for i in range(int(c["ground_arrow_start"] * 24), int(float(d["duration"]) * 24)):
        prims, _ = P.scene_14(d, i / 24)
        names = [p.get("name", "") for p in prims]
        packets = [k for k, nm in enumerate(names) if nm.startswith("packet-")]
        arrows = [k for k, nm in enumerate(names) if nm.startswith("arrow-")]
        for k in packets:
            n += 1
            assert prims[k]["width"] <= 6.0 and prims[k]["colour"] != P.K.SKY and prims[k]["alpha"] <= 0.85
            assert all(k < j for j in arrows)                       # arrows are later in the list, so drawn on top
    assert n > 20


def test_14_not_final_is_a_statement_in_the_label_role_not_a_title_and_conclusion_spans_all_four_arrows():
    """v4 (V19, V20): `not final`, `spin cannot vanish` and `spin is conserved` are three lines of one statement, same
    face, same left edge, label role (not the grey capitals of the eyebrow); the conclusion is amber, is not on the ground's
    leader, and when it lands the arrows of all four layers glow together."""
    d = spec(14)
    c = P.cues(d)
    prims, _ = P.scene_14(d, float(d["duration"]))
    lines = [p for p in prims if p["k"] == "text" and p.get("key") in ("final", "spin", "conserved")]
    assert len(lines) == 3 and {p["role"] for p in lines} == {"label"}
    assert len({p["xy"][0] for p in lines}) == 1
    ys = sorted(p["xy"][1] for p in lines)
    assert [p["key"] for p in sorted(lines, key=lambda p: p["xy"][1])] == ["final", "spin", "conserved"]
    assert all(b - a >= 80 for a, b in zip(ys, ys[1:]))
    assert not any(p["k"] == "text" and p["role"] == "eyebrow" for p in prims)
    cons = [p for p in lines if p["key"] == "conserved"][0]
    assert cons["colour"] == P.K.TAKEAWAY and cons["xy"][0] < 200                    # top left with the statement, not at the ground row
    t0, t1 = c["ground_arrow_label"] - 0.05, c["ground_arrow_label"] + 0.6
    lum = lambda col: sum(P.hexrgb(col)) / 3.0
    for nm in ("arrow-air", "arrow-sea", "arrow-core", "arrow-ground"):
        p0 = [p for p in P.scene_14(d, t0)[0] if p.get("name") == nm][0]
        p1 = [p for p in P.scene_14(d, t1)[0] if p.get("name") == nm][0]
        # v6 (V45; changed in kind from "the glow rises by 0.2 or more"): the arrows light up by brightening the stroke itself
        # (its colour moves toward white); the glow, which widens an arrow into a soft band, rises by no more than 0.12
        assert lum(p1["colour"]) > lum(p0["colour"]) + 25, nm
        assert 0 <= p1["glow"] - p0["glow"] <= 0.12, nm


def test_14_hand_off_runs_along_the_layer_boundaries_not_across_the_arrows():
    """v4 (V15, V23): the glow of the hand-off runs east along the air-sea, sea-ground and core-ground interfaces."""
    d = spec(14)
    c = P.cues(d)
    RS = P.rs14()
    want = {"packet-air": 1.0, "packet-sea": CW.ROCK, "packet-core": CW.CORE}
    n = 0
    for i in range(int(c["ground_arrow_start"] * 24), int((c["ground_arrow_start"] + P.HAND_S) * 24)):
        for p in P.scene_14(d, i / 24)[0]:
            if p.get("name") in want:
                n += 1
                for (x, y) in p["pts"]:
                    # undo the floor projection: radius about the centre in floor units
                    fx, fy = (x - P.C14[0]) / RS, (y - P.C14[1]) / (RS * math.sin(math.radians(CW.ELEV)))
                    assert abs(math.hypot(fx, fy) - want[p["name"]]) < 1e-6
                assert p["pts"][-1][0] > p["pts"][0][0]                    # runs east
    assert n > 20


def test_14_ground_material_moves_only_when_its_arrow_grows_in_proportion_to_it():
    d = spec(14)
    c = P.cues(d)
    f = lambda t: P.flow14(d, t)["ground"]
    assert f(c["ground_arrow_start"]) == 0.0
    ts = [c["ground_arrow_start"] + 0.5 * k for k in range(1, 5)]
    arrow = [P.arrows14(d, t)["ground"] for t in ts]
    rate = [(f(t + 0.01) - f(t)) / 0.01 for t in ts]
    assert all(r2 >= r1 for r1, r2 in zip(rate, rate[1:])) and rate[0] > 0
    assert abs(rate[-1] / max(arrow[-1], 1e-9) - rate[0] / arrow[0]) / (rate[0] / arrow[0]) < 0.25    # rate follows the arrow's length
    assert math.degrees(f(float(d["duration"]))) > 8.0                # enough to see (v3: about 3 degrees)


def test_cutaway_textures_have_no_seam_where_the_angle_closes_and_the_view_is_lower():
    """v4 (V21, V18): the streak and rock textures wrap without a join; the viewpoint is lower than v3's 78 degrees."""
    for tex in (CW._streaks(11), CW._streaks(29), CW._rock_polar(5)):
        step = np.abs(np.diff(tex, axis=1)).mean()
        join = np.abs(tex[:, 0] - tex[:, -1]).mean()
        assert join < 3.0 * step + 1e-6
    assert CW.ELEV <= 55.0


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
    if n == 14:
        assert "eyebrow" not in roles        # v4 (V19): the plan row has no title; `not final` is a statement line, not a title
    else:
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


# ---- v4 additions for shot 11 (V09, V29, V30, V08)

def test_11_blocks_are_countable_at_phone_size_and_the_label_never_starts_behind_the_planet():
    """V29: blocks at least 16 px tall (twice v3), all 24 share one lightness, and no shaft shows through the gaps once
    they are laid; V30: `escape speed` is never drawn over the planet or its unit arrows; V09: the figure is in the
    under the bracket, right of the unit's label; V08: a dimension mark exactly the unit's length sits under the unit."""
    d = spec(11)
    prims, _ = P.scene_11(d, float(d["duration"]))
    copies = [p for p in prims if p.get("name") == "copy"]
    assert min(p["width"] for p in copies) >= P.BLOCK_H11 >= 16
    assert len({(p["alpha"], p["glow"], p["colour"], p["width"]) for p in copies}) == 1     # v5 (V35; replaces the v4 test that required alternating lightness): all 24 the same
    shaft = [p for p in prims if p.get("name") == "escape"][0]
    assert shaft["alpha"] < 0.02                                                # no line shows through the gaps
    for t in frames(d):
        for p in P.scene_11(d, t)[0]:
            if p["k"] == "text" and p.get("key") == "escape" and p["alpha"] > 0.02:
                b = P.text_box(p)                                        # nearest point of the label's box to the planet's centre
                nx, ny = min(max(P.E11[0], b[0]), b[2]), min(max(P.E11[1], b[1]), b[3])
                assert math.hypot(nx - P.E11[0], ny - P.E11[1]) > P.R11 + 34, t       # clear of the limb and the unit arrows
    ratio = [p for p in prims if p.get("key") == "ratio"][0]       # v5 (V09; replaces the v4 test "figure in the upper right"):
    lab = [p for p in prims if p.get("key") == "ground"]            # the figure hangs under the bracket, right of the unit's label
    assert P.text_box(ratio)[0] > max(P.text_box(p)[2] for p in lab) + 30 and P.text_box(ratio)[1] > P.YB11
    dim = [p for p in prims if p.get("name") == "unit-leader"][0]
    unit = [p for p in prims if p.get("name") == "unit"][0]
    assert abs((dim["pts"][1][0] - dim["pts"][0][0]) - (unit["pts"][1][0] - unit["pts"][0][0])) < 1e-9


# ---- v5 additions

@pytest.mark.parametrize("n", PROOF)
def test_no_line_crosses_a_label_on_any_sampled_frame(n):
    """Review fix 5 (V31, V37, look spec 7): on every 3rd frame and the last, no drawn piece of any line (dashes as drawn,
    stroke width included) touches the box of any visible text, in output pixels after the camera."""
    d = spec(n)
    params = G.load_params()
    ts = frames(d, 3) + [(int(d["frames"]) - 1) / FPS]
    bad = []
    for t in ts:
        for gap, key, nm in P.line_label_gaps(d, t, params):
            # fix pass 1 (V60, root's ruling): no exemption any more; the ground leader cross-fades instead of sliding
            if gap <= 0.0:
                bad.append((round(t, 2), key, nm, round(gap, 1)))
    assert bad == []


def test_line_label_check_catches_a_line_through_a_label(monkeypatch):
    d = spec(21)
    real = P.scene

    def bad(sp, t):
        pr, st = real(sp, t)
        sid = [p for p in pr if p.get("key") == "sidereal"]
        x, y = sid[0]["xy"] if sid else (900, 700)
        return pr + [P.L([(x - 20, y - 15), (x + 200, y - 15)], "#FFFFFF", 3, 1.0, name="strike")], st
    monkeypatch.setattr(P, "scene", bad)
    assert any(g <= 0 and nm == "strike" for g, k, nm in P.line_label_gaps(d, float(d["duration"])))


def test_21_labels_clear_every_line_by_at_least_12px_at_the_end():
    d = spec(21)
    gaps = P.line_label_gaps(d, (int(d["frames"]) - 1) / FPS)
    assert min(g for g, k, nm in gaps) >= 12.0


def test_11_copies_are_laid_over_about_a_second_ending_as_the_figure_lands_and_a_bracket_spans_them():
    """v5 (V36, V09): the 24 copies are laid at a steady pace over 0.9 s or more, the last on `twenty-four`; the plan's bracket
    spans all 24 (end to end, under the arrow) and the figure hangs from it."""
    d = spec(11)
    c = P.cues(d)
    first = P.lay_time11(d, 0)
    last = P.lay_time11(d, 23)
    assert last == c["bracket"] and last - first >= 0.9
    counts = [P.lay11(d, t) for t in frames(d)]
    assert counts == sorted(counts) and max(counts) == 24
    per_frame = [b - a for a, b in zip(counts, counts[1:])]
    assert max(per_frame) <= 2                                       # at most two copies in a frame: it can be counted
    prims, _ = P.scene_11(d, float(d["duration"]))
    br = [p for p in prims if p.get("name") == "bracket"][0]
    copies = [p for p in prims if p.get("name") == "copy"]
    assert abs(br["pts"][0][0] - copies[0]["pts"][0][0]) < 1e-9 and abs(br["pts"][1][0] - copies[-1]["pts"][1][0]) < 1e-9
    assert br["pts"][0][1] > P.Y11 + 14 and br["alpha"] > 0.8
    notch = [p for p in prims if p.get("name") == "bracket-notch"][0]
    hero = [p for p in prims if p.get("key") == "ratio"][0]
    assert br["pts"][0][0] < notch["pts"][0][0] < br["pts"][1][0] and abs(notch["pts"][0][0] - hero["xy"][0]) < 1e-9
    assert P.text_box(hero)[1] > notch["pts"][1][1]                  # the figure is under the notch
    # nothing of the bracket before it starts to arrive, and (v6, V44; changed from "nothing of the bracket before the figure
    # starts") the bracket is drawn, notch included, before the figure is half in: the figure never hangs from a notch not yet drawn
    prims0, _ = P.scene_11(d, c["bracket"] - P.LEAD - 0.02)
    assert [p for p in prims0 if p.get("name") == "bracket"][0]["alpha"] < 0.02
    for t in (c["bracket"] + 0.02, c["bracket"] + 0.1, c["bracket"] + 0.2):
        pr, _ = P.scene_11(d, t)
        b_a = [p for p in pr if p.get("name") == "bracket-notch"][0]["alpha"] / 0.9
        f_a = [p for p in pr if p.get("key") == "ratio"][0]["alpha"]
        assert b_a >= f_a - 1e-9, t
    pr, _ = P.scene_11(d, c["bracket"] + 0.1)
    assert [p for p in pr if p.get("name") == "bracket-notch"][0]["alpha"] > 0.8 * 0.9


# ---- v6 additions

def _marks(prims):
    """The marks layer at 1x as straight RGBA float (what Layer.draw composited), no picture, no finishing."""
    lay = P.Layer()
    for p in prims:
        lay.draw(p)
    return np.asarray(lay.marks.reduce(2), dtype=np.float32) / 255.0


def _components(mask):
    """Number of 8-connected components of a boolean mask (no scipy here)."""
    seen = np.zeros_like(mask, bool)
    n = 0
    h, w = mask.shape
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        n += 1
        stack = [(y0, x0)]
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True
                        stack.append((yy, xx))
    return n


def test_a_faint_mark_drawn_over_a_bright_one_does_not_erase_it():
    """v6 (V41): PIL replaces pixels when it draws on an RGBA image; a copy of the unit laid at alpha near 0 over the unit block
    or the arrow head wiped them to transparent. Each primitive is now composited OVER what is there."""
    under = P.L([(100, 100), (300, 100)], P.K.SKY, 18, 1.0, glow=1.0, caps=False, name="under")
    over = P.L([(150, 100), (250, 100)], P.K.SKY, 16, 0.02, glow=0.02, caps=False, name="over")
    head = P.L([(400, 100), (402, 100)], P.K.INK, 3, 1.0, head=34, name="head")
    over2 = P.L([(380, 100), (440, 100)], P.K.SKY, 16, 0.02, glow=0.02, caps=False, name="over2")
    lay = P.Layer()
    for p in (under, over, head, over2):
        lay.draw(p)
    m = np.asarray(lay.marks.reduce(2), dtype=np.float32) / 255.0
    assert m[95:105, 160:240, 3].min() > 0.98                         # the block is still opaque under the faint copy
    assert np.asarray(lay.glow, dtype=np.float32)[95:105, 160:240, 2].min() >= 235              # and its glow is not replaced by the faint one
    assert (m[85:115, 395:430, 0] > 0.7).sum() > 150                  # the head is whole under the faint copy


def test_11_unit_block_and_arrowhead_are_whole_on_every_frame_of_the_laying():
    """v6 (V41): on EVERY frame from the start of the laying to a beat after the last copy, the unit block is at full lightness
    and the arrowhead is one connected piece with most of its area (v5: the block dropped to two thin edges on one frame and the
    head split into two slivers on about eight)."""
    d = spec(11)
    c = P.cues(d)
    t0 = P._cue(d, "bar", 0)
    t_end = c["bracket"] + 0.5
    ref = _marks(P.scene_11(d, 0.0)[0])
    x0, x1 = int(P.X11 + 6), int(P.X11 + P.UNIT11 - 6)
    y0, y1 = int(P.Y11 - 5), int(P.Y11 + 5)
    ref_rgb = (ref[y0:y1, x0:x1, :3] * ref[y0:y1, x0:x1, 3:4]).mean(axis=(0, 1))
    hl = P.HEAD11
    tri = [(hl * 0.55, 0.0), (hl * 0.75 * math.cos(2.5), hl * 0.75 * math.sin(2.5)), (hl * 0.75 * math.cos(2.5), -hl * 0.75 * math.sin(2.5))]
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(tri, tri[1:] + tri[:1]))) / 2.0
    n_head = 0
    i0, i1 = int((t0 - 0.05) * FPS), int(t_end * FPS) + 1
    assert i1 - i0 > 30
    for i in range(i0, i1):
        t = i / FPS
        prims, st = P.scene_11(d, t)
        m = _marks(prims)
        a = m[y0:y1, x0:x1, 3]
        rgb = (m[y0:y1, x0:x1, :3] * m[y0:y1, x0:x1, 3:4]).mean(axis=(0, 1))
        assert a.min() >= 0.97, (i, float(a.min()))                          # the unit block is present, opaque
        assert (rgb >= 0.97 * ref_rgb).all(), (i, rgb, ref_rgb)              # at the lightness it has before the laying
        head = [p for p in prims if p.get("name") == "escape-head"]
        if head and head[0]["alpha"] >= 0.99:
            head = head[0]
            n_head += 1
            hx, hy = head["pts"][-1]
            win = m[int(hy - 18):int(hy + 14), int(hx - 40):int(hx + 40)]      # clear of the label `escape speed` above and the bracket's tick below
            white = (win[..., 0] > 0.8) & (win[..., 1] > 0.8) & (win[..., 3] > 0.8)    # the head is ink (F3EFE6); the blocks are sky blue (R 0.36)
            assert _components(white) == 1, i                                # one piece
            assert white.sum() >= 0.7 * area, (i, int(white.sum()), area)    # and most of its area
    assert n_head > 20


def test_14_and_21_arrowheads_grow_in_with_their_shaft_and_do_not_pop_in_at_full_size():
    """v6 (V40): the ground's arrow in 14 and the travelled path in 21 come in with their heads eased over a few frames; the
    first frame they exist the head is at most a third of its full size, and it is full within 30 frames (14) and 16 frames (21), the head always shorter than the shaft that carries it."""
    d = spec(14)
    first = None
    heads = []
    for i in range(int(d["frames"])):
        pr, _ = P.scene_14(d, i / FPS)
        g = [p for p in pr if p.get("name") == "arrow-ground"]
        if g:
            first = first if first is not None else i
            heads.append(g[0]["head"])
            full = 26 + 0.5 * g[0]["width"]
            assert g[0]["head"] <= math.hypot(g[0]["pts"][-1][0] - g[0]["pts"][0][0], g[0]["pts"][-1][1] - g[0]["pts"][0][1]), i   # never longer than its shaft
    assert heads[0] <= full / 3 and heads == sorted(heads)
    assert next(k for k, h in enumerate(heads) if h >= 0.99 * (26 + 0.5 * 7.0)) <= 30       # full within 1.25 s of the arrow's start
    d = spec(21)
    heads = []
    for i in range(int(d["frames"])):
        pr, _ = P.scene_21(d, i / FPS)
        g = [p for p in pr if p.get("name") == "orbit-step"]
        if g:
            heads.append(g[0]["head"])
            assert g[0]["head"] <= math.hypot(g[0]["pts"][-1][0] - g[0]["pts"][0][0], g[0]["pts"][-1][1] - g[0]["pts"][0][1]), i
    assert heads[0] <= 26 / 3 and heads == sorted(heads) and max(heads) == 26
    assert next(k for k, h in enumerate(heads) if h >= 26) <= 16


def _timing_words(n):
    """(text, start, end) of every word of shot n relative to its start, from the pinned timing file."""
    import json
    import retime
    t = json.load(open(retime.TIMING))
    sh = {s["shot"]: s for s in t["shots"]}[n]
    w = t["words"]
    return [(w["text"][i - 1], w["start_s"][i - 1] - sh["start_s"], w["end_s"][i - 1] - sh["start_s"])
            for i in range(sh["first_word"], sh["last_word"] + 1)]


def test_labels_are_full_by_the_end_of_their_word():
    """v6 (V44): `angle exaggerated` (21: full by the end of `Sun`), the labels `air`, `sea`, `core` (14) and the bracket of 11
    (before `24 x` is half in) start to fade in a few frames before their word, so each is full when its word ends."""
    words = {n: _timing_words(n) for n in (14, 21, 11)}
    end = lambda n, w: next(e for (x, s_, e) in words[n] if x.strip(",.:").lower() == w)
    d = spec(21)
    t = end(21, "sun")
    ex = [p for p in P.scene_21(d, t)[0] if p.get("key") == "exaggerated"][0]
    assert ex["alpha"] >= 0.97, ex["alpha"]
    assert not [p for p in P.scene_21(d, P.cues(d)["sun_line"] - P.LEAD - 0.01)[0] if p.get("key") == "exaggerated" and p["alpha"] > 0.02]
    # v7 (V48; replaces "the note is in before the angle"): the Sun line first, then the arc, then the note
    ts = P.cues(d)["sun_line"]
    pr_ = P.scene_21(d, ts - 0.12)[0]
    line = [p for p in pr_ if p.get("name") == "sun-line"][0]
    arc = [p for p in pr_ if p.get("name") == "angle-arc"][0]
    note = [p for p in pr_ if p.get("key") == "exaggerated"]
    assert line["alpha"] > arc["alpha"] + 0.2 and (not note or note[0]["alpha"] < arc["alpha"])
    for t in frames(d):
        pr_ = P.scene_21(d, t)[0]
        a = {nm: next((p["alpha"] / (0.85 if nm == "line" else 1.0) for p in pr_ if p.get("name") == k or p.get("key") == k), 0.0)
             for nm, k in (("line", "sun-line"), ("arc", "angle-arc"), ("note", "exaggerated"))}
        assert a["line"] >= a["arc"] - 1e-6 and a["arc"] >= a["note"] - 1e-6, (t, a)
    d = spec(14)
    for key in ("air", "sea", "core"):
        t = end(14, key)
        lab = [p for p in P.scene_14(d, t)[0] if p["k"] == "text" and p.get("key") == key][0]
        assert lab["alpha"] >= 0.97, (key, lab["alpha"])


def test_21_the_path_start_has_only_a_short_stub_so_star_line_1_visibly_starts_at_the_start_dot():
    """v6 (V42): the upper extension of the travelled path lay on star line 1's own row and ran 270 px to the left of the start
    dot, so at viewing size that line seemed to start at the path. It is now a stub of at most 60 px at the path's start, ending at
    least 150 px before the start dot, and nothing else is drawn on star line 1's row left of the start dot."""
    d = spec(21)
    E0 = (P.S21_SUN[0] - P.S21_D, P.S21_SUN[1])
    n = 0
    for t in frames(d, 2):
        prims, g = P.scene_21(d, t)
        for p in prims:
            if p.get("name") == "path-ext-start" and p["alpha"] > 0.02:
                n += 1
                (xa, ya), (xb, yb) = p["pts"]
                assert xb - xa <= 60 and E0[0] - xb >= 150, t
        for p in prims:
            if p["k"] == "line" and p["alpha"] > 0.02 and p.get("name") not in ("path-ext-start", "path-ext-head", "orbit", "star-line-start", "orbit-step"):
                ys = [q[1] for q in p["pts"]]
                if max(ys) - min(ys) < 2 and abs(ys[0] - E0[1]) < 6:
                    assert min(q[0] for q in p["pts"]) >= E0[0] - 1, (t, p.get("name"))
    assert n > 20


@pytest.mark.skipif(not Path(G.load_params()["insets"]["earth_v2"]["map"]).exists(), reason="Earth lane maps not on this machine")
def test_earth_inset_night_side_is_dark_with_city_lights_only_and_no_mauve_at_the_terminator():
    """v6 (V43): the Earth inset's night half is dark (the median of its pixels, which leaves the city lights out, is under 12 of
    255), has no lifted grey over the clouds, and the day-night line carries no magenta or mauve band (red and blue both above
    green) in the shots' two lighting states."""
    import insets as I
    p = G.load_params()["insets"]["earth_v2"]
    for rot, sun in ((100.0, 22.5), (0.0, -12.0)):
        im = I.earth_pole(190, math.radians(rot), math.radians(sun), p)
        n = im.shape[0]
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        x, y = (xx - (n - 1) / 2) / 190.0, -(yy - (n - 1) / 2) / 190.0
        ndl = x * math.cos(math.radians(sun)) + y * math.sin(math.radians(sun))
        disc = (x * x + y * y) < 0.96
        rgb = im[..., :3] * 255
        night = disc & (ndl < -0.3)
        luma = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        assert np.median(luma[night]) < 12, (rot, float(np.median(luma[night])))
        assert np.percentile(luma[night], 97) < 60                     # clouds are not lifted to grey; only the lights stand out
        band = disc & (np.abs(ndl) < 0.35)
        mauve = band & (rgb[..., 0] > rgb[..., 1] + 6) & (rgb[..., 2] > rgb[..., 1] + 6)
        assert mauve.sum() < 0.01 * band.sum(), (rot, int(mauve.sum()), int(band.sum()))


def test_14_ground_leader_is_attached_to_the_name_or_the_visible_word_on_every_frame():
    """v7 (V47): from the hand-off the leader's start follows the fade of `: stopped` and is at most 14 px (18 with the ink margin) beyond the right edge of
    whatever of the label is still visible, on every frame (v6: a gap of up to 286 px for half a second)."""
    d = spec(14)
    th = P.cues(d)["ground_arrow_start"]
    n_ = 0
    for t in frames(d):
        prims, _ = P.scene_14(d, t)
        texts = [p for p in prims if p["k"] == "text" and p["key"] == "ground" and p["alpha"] > 0.05]
        right = max(P.text_box(p)[2] for p in texts)
        for lead in [p for p in prims if p.get("name") == "leader-ground" and p["alpha"] > 0.05]:
            gap = lead["pts"][0][0] - right
            assert gap <= 18.0, (round(t, 2), gap)          # every visible leader starts at the visible label
        xs = {round(p["pts"][0][0], 6) for p in prims if p.get("name") == "leader-ground"}
        assert len(xs) <= 2                                 # V60: two still leaders at most (cross-fade), none sliding
        if th <= t <= th + P.STOPPED_FADE:
            n_ += 1
    assert n_ >= 6


def test_21_sun_line_arrives_before_the_arc_and_the_arc_before_its_note():
    d = spec(21)
    ts = P.cues(d)["sun_line"]
    first = {}
    for t in frames(d):
        for p in P.scene_21(d, t)[0]:
            nm = p.get("name") or p.get("key")
            if nm in ("sun-line", "angle-arc", "exaggerated") and p["alpha"] > 0.05:
                first.setdefault(nm, t)
    assert first["sun-line"] < first["angle-arc"] <= first["exaggerated"] + 0.05
    assert first["exaggerated"] >= ts - 0.15


# ---- the opt-in plain-hyphen switch (a hyphen between letters is not widened by tabular figures)
def _txt(s, role="note"):
    return {"k": "text", "key": "x", "text": s, "shown": s, "role": role, "xy": (100.0, 200.0), "colour": "#F3EFE6", "alpha": 1.0}


def _paint_arr(s):
    import numpy as np
    lay = P.Layer()
    lay.draw(_txt(s))
    return np.asarray(lay.marks)


def test_plain_hyphen_is_off_by_default_and_changes_nothing():
    import numpy as np
    s = "time-lapse: about 1,400 times real speed, 3-4"
    f = P.font("note")
    assert P._advance(s, "note") == f.getlength(s, features=["tnum"])
    a = _paint_arr(s)
    with P.plain_hyphen(False):
        assert np.array_equal(a, _paint_arr(s))
    assert P.set_plain_hyphen(False) is False


def test_plain_hyphen_on_sets_letter_hyphen_letter_plain_and_keeps_tabular_digits():
    f = P.font("note")
    plain = f.getlength("-", features=["-tnum"])
    assert plain < f.getlength("-", features=["tnum"]) - 5.0                      # the tabular hyphen is wider
    s = "time-lapse: about 1,400 times real speed"
    off = P._advance(s, "note")
    with P.plain_hyphen():
        on = P._advance(s, "note")
        assert on == pytest.approx(
            f.getlength("time", features=["tnum"]) + plain + f.getlength("lapse: about 1,400 times real speed", features=["tnum"]))
        assert P._advance("1,400", "note") == f.getlength("1,400", features=["tnum"])         # digits stay tabular
        assert P._advance("3-4", "note") == f.getlength("3-4", features=["tnum"])             # a hyphen between digits is unchanged
        assert P._advance("-5", "note") == f.getlength("-5", features=["tnum"])               # a minus sign is unchanged
        assert P._advance("a-1", "note") == f.getlength("a-1", features=["tnum"])
    assert on < off - 5.0
    assert P._advance(s, "note") == off                                                       # the context manager restored the switch


def test_plain_hyphen_measure_and_paint_agree():
    import numpy as np
    s = "time-lapse: about 1,400 times"
    with P.plain_hyphen():
        box = P.text_box(_txt(s))
        arr = _paint_arr(s)
    cols = np.nonzero(arr[..., 3].max(axis=0) > 40)[0] / 2.0
    assert box[2] - cols.max() < 12.0 and cols.max() <= box[2] + 6.0                         # the ink ends where the measured box ends
    with P.plain_hyphen():
        w = P._advance(s, "note")
    assert box[2] - box[0] == pytest.approx(w)
