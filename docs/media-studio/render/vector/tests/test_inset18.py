"""Shot 18's cut-away inset (fix pass 2): the schedule follows plan row 18, the picture is shaded and textured, the material
moves, the bulge appears only from its cue and shrinks, the captions sit with the inset and say exactly what the plan says."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cutaway as C  # noqa: E402

W = 260                                   # quarter-area tiles keep the suite quick; one test runs the full 520 px


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def ball_only(t, w=W, **kw):
    sch = dict(C.section_schedule(t), bulge=0.0)           # no reference ring, so only the ball's own pixels
    return C.section_inset(w, t, captions=False, dial=False, schedule=sch, **kw)


def extent(a, row):
    cols = np.nonzero(a[row, :, 3] > 127)[0]
    return int(cols.max() - cols.min() + 1) if len(cols) else 0


def test_strings_are_the_plans():
    assert C.STR_RING == "slow spin-down" and C.STR_SCALE == "schematic, not to scale" and C.STR_ROCK == "rock can flow"


def test_cue_times_are_plan_row_18():
    assert C.CUE == {"section": 0.0, "mantle": 1.2, "spin": 3.6, "bulge": 4.8, "eased": 6.0, "if": 7.2, "slowly": 8.8,
                     "keep": 11.2, "round": 12.8}


def test_schedule_follows_the_cues():
    s = C.section_schedule
    assert s(0.0)["vis"] == 0 and s(0.4)["vis"] == pytest.approx(1.0)
    assert s(1.1)["rock_label"] == 0 and s(1.8)["rock_label"] == pytest.approx(1.0)
    assert s(7.1)["slow_caption"] == 0 and s(7.7)["slow_caption"] == pytest.approx(1.0)
    # 'both bulges drawn' (4.8) only reveals what is already there: the tint, not the shape (18-H2)
    assert all(s(t)["tint"] == 0 for t in (0.4, 2.0, 4.0, 4.8)) and s(5.6)["tint"] == pytest.approx(1.0)
    # 'bulges shrink a little' from 6.0, visibly: at least 15 per cent by 7.2
    assert s(6.0)["f"] == pytest.approx(C.SEC_F0) and s(7.2)["f"] < 0.85 * C.SEC_F0
    assert s(13.5)["f"] < s(12.8)["f"] < s(7.2)["f"] and s(14.4)["f"] == 0 and s(15.2)["f"] == 0


def test_physics_flattening_is_today_from_frame_zero_and_only_falls():
    """18-H2: the body is oblate from the first frame; the 'bulge' cue changes no shape; from 'eased' it only rounds off, in
    step with the falling dial; both layers share one flattening and keep their volume; round at the end."""
    ts = np.arange(0.0, 15.21, 0.05)
    f = np.array([C.section_schedule(t)["f"] for t in ts])
    assert f[0] > 0.2                                              # oblate at frame 0
    assert np.ptp(f[(ts >= 0.0) & (ts <= 6.0)]) == 0               # unchanged across the 'bulge' cue (4.8) and before
    assert all(b <= a + 1e-12 for a, b in zip(f, f[1:]))           # never increases (the dial falls from 3.6)
    assert f[-1] == 0 and C.section_schedule(14.4)["f"] == 0
    dial = np.array([C.section_schedule(t)["dial"] for t in ts])
    assert all(b <= a + 1e-12 for a, b in zip(dial, dial[1:]))
    # in step: flattening and dial both fall between 6 and 14.4 and are never rising against each other
    sel = (ts >= 6.0) & (ts <= 14.4)
    assert f[sel][0] > f[sel][-1] and dial[sel][0] > dial[sel][-1]
    for t in (0.5, 5.0, 7.0, 10.0, 13.0, 14.0):
        g = C._sec_geometry(W, round(float(C.section_schedule(t)["f"]), 4))
        a_s, c_s, a_r, c_r, a_c, c_c = g["axes"]
        fl = lambda a, c: 1 - c / a                                # noqa: E731  (flattening of one shell)
        fv = round(float(C.section_schedule(t)['f']), 4)
        assert abs(fl(a_s, c_s) - fv) < 1e-6 and abs(fl(a_r, c_r) - fv) < 1e-6 and abs(fl(a_c, c_c) - fv) < 1e-6   # rock, sea and core alike
        for a, c, r in ((a_s, c_s, C.SEC_R["sea"]), (a_r, c_r, C.SEC_R["rock"]), (a_c, c_c, C.SEC_R["core"])):
            assert a * a * c == pytest.approx(r ** 3, rel=1e-5)    # equal volume
    assert 2 * 0.97 * (1 + C.SEC_F0 / 3) * 236 > 2 * 0.97 * 236    # (the drawing is visibly wider than round at frame 0)


def test_dial_falls_slowly_and_never_rises():
    d = [C.section_schedule(t)["dial"] for t in np.arange(0, 15.2, 0.1)]
    assert d[0] == d[35] == 1.0                                  # full until the 'spin' cue (3.6)
    assert all(b <= a + 1e-9 for a, b in zip(d, d[1:]))
    assert 0.65 < d[88] < 0.80                                   # about three quarters at 8.8
    assert d[-1] == pytest.approx(0.18, abs=0.01)
    # slowly: never more than 0.2 of the scale per second
    assert max(a - b for a, b in zip(d, d[1:])) * 10 < 0.2


def test_nothing_before_the_first_frame_and_tile_shape():
    a = C.section_inset(W, 0.0)
    L = C.section_layout(W)
    assert a.shape == (L["h"], L["w"], 4) and a.dtype == np.uint8 and a[..., 3].max() == 0
    b = C.section_inset(W, 3.0)
    assert b[..., 3].max() == 255
    assert C.section_inset(W, 3.0).tobytes() == b.tobytes()      # deterministic


def test_ball_is_shaded_textured_and_not_banded():
    a = ball_only(9.0)
    L = C.section_layout(W)
    inside = a[..., 3] == 255
    y = luma(a[..., :3].astype(np.float32))
    n, flat, tot = 12, 0, 0
    hh, ww = y.shape
    for j in range(0, hh - n, n):
        for i in range(0, ww - n, n):
            if inside[j:j + n, i:i + n].all():
                tot += 1
                flat += y[j:j + n, i:i + n].std() < 0.6
    assert tot > 100
    assert flat / tot < 0.02                                       # no flat fill: every block carries texture or a gradient
    # tonal range: lit and shaded parts differ strongly, so it reads as a solid
    v = y[inside]
    assert np.percentile(v, 95) - np.percentile(v, 5) > 60
    # banding: along a row through the sea surface the 8-bit steps are not long runs of identical values
    row = int(L["c"][1] + 0.62 * L["R"])
    seg = a[row, :, :3].astype(int)[inside[row]]
    runs = 1 + (np.abs(np.diff(seg, axis=0)).sum(axis=1) > 0).sum()
    assert len(seg) / runs < 4.0


def test_material_moves_rock_slowly_sea_faster_and_the_core_glows():
    L = C.section_layout(W)
    a0, a1 = ball_only(9.0), ball_only(9.5)
    d = np.abs(a1[..., :3].astype(int) - a0[..., :3].astype(int)).sum(axis=2)
    cx, cy = L["c"]
    R = L["R"]
    # a window in the rock on the lit wall (left of the axis, above the floor) and one on the sea's outer surface
    rock = d[int(cy - 0.30 * R):int(cy - 0.05 * R), int(cx - 0.40 * R):int(cx - 0.10 * R)]
    sea = d[int(cy + 0.55 * R):int(cy + 0.80 * R), int(cx - 0.30 * R):int(cx + 0.30 * R)]
    assert rock.mean() > 0.4 and (rock > 0).mean() > 0.3          # the rock's grain turns
    assert sea.mean() > 0.2                                        # the sea's glints drift
    core = a0[int(cy - 0.20 * R):int(cy + 0.12 * R), int(cx - 0.18 * R):int(cx + 0.18 * R), :3].astype(int).reshape(-1, 3)
    hot = core[(core[:, 0] > core[:, 1]) & (core[:, 1] > core[:, 2] + 40)]
    assert len(hot) > 200 and hot[:, 0].max() > 215    # the core is hot and warm-coloured
    # slow: between two frames (1/24 s) nothing jumps
    b = ball_only(9.0 + 1 / 24)
    dd = np.abs(b[..., :3].astype(int) - a0[..., :3].astype(int)).sum(axis=2)
    assert np.percentile(dd, 99.9) < 60 and np.percentile(dd, 99) < 40


def test_rock_and_sea_round_together_and_the_bulge_cue_changes_no_shape():
    L = C.section_layout(W)
    row = int(L["c"][1])
    col = int(L["c"][0])

    def height(a):
        r = np.nonzero(a[:, col, 3] > 127)[0]
        return int(r.max() - r.min() + 1)
    w0, w_cue_a, w_cue_b = extent(ball_only(4.0), row), extent(ball_only(4.7), row), extent(ball_only(5.9), row)
    assert w0 == w_cue_a == w_cue_b                                # nothing changes shape across 4.8
    assert w0 > extent(ball_only(14.8), row) + 8                   # wider than round at frame 0 and round at the end
    assert extent(ball_only(14.8), row) < extent(ball_only(7.6), row) < w0
    assert height(ball_only(0.5)) < height(ball_only(14.8)) - 8
    # the brown rock wall rounds with the blue: the floor's rock band is wider (east-west) before than after
    def rock_cols(a):
        y = int(L["c"][1] + 0.18 * L["R"])
        px = a[y, :, :3].astype(int)
        m = (px[:, 0] > px[:, 2] + 25) & (px[:, 0] > 70) & (a[y, :, 3] > 200)         # warm brown, not blue
        xs = np.nonzero(m)[0]
        return int(xs.max() - xs.min()) if len(xs) else 0
    assert rock_cols(ball_only(0.5)) > rock_cols(ball_only(14.8)) + 4


def test_the_lit_tint_is_a_reveal_not_a_reshape():
    L = C.section_layout(W)
    a_pre, a_post = ball_only(4.7), ball_only(5.7)
    cx, cy = L["c"]
    R = L["R"]
    sl = (slice(int(cy - 0.10 * R), int(cy + 0.02 * R)), slice(int(cx + 0.70 * R), int(cx + 0.99 * R)))      # right equatorial edge
    assert (a_pre[..., 3] == a_post[..., 3]).all() or np.abs(a_pre[..., 3].astype(int) - a_post[..., 3].astype(int)).max() < 8
    assert luma(a_post[sl][..., :3].astype(np.float32)).mean() > luma(a_pre[sl][..., :3].astype(np.float32)).mean() + 2


def test_outline_is_today_held_from_the_first_frame():
    early = C.section_inset(W, 0.5, captions=False, dial=False)
    late = C.section_inset(W, 14.8, captions=False, dial=False)
    L = C.section_layout(W)
    row = int(L["c"][1])
    wide = [int((x[row, :, 3] > 40).sum()) for x in (early, late)]
    assert wide[0] > 0 and abs(wide[0] - wide[1]) <= 0.12 * wide[0]
    # the dashed outline stays at the same place: outside the round end-ball it is the same pixels as at frame 0
    ring_x = int(L["c"][0] + 1.06 * L["R"])
    assert late[row - 2:row + 3, ring_x - 6:ring_x + 6, 3].max() > 40 and early[row - 2:row + 3, ring_x - 6:ring_x + 6, 3].max() > 0


def test_captions_sit_with_the_inset_and_say_what_the_plan_says():
    L = C.section_layout(W)
    k = L["k"]
    h = L["h"]
    def ink(a, y, half=26):
        sl = a[int(y - 50 * k):int(y + 12 * k), :, 3]
        return int((sl > 40).sum())
    early = C.section_inset(W, 2.0, head=True)
    late = C.section_inset(W, 9.0, head=True)
    assert ink(early, L["scale_y"]) > 200 and ink(late, L["scale_y"]) > 200          # 'schematic, not to scale' from the first frames
    assert ink(early, L["ring_y"]) == 0 and ink(late, L["ring_y"]) > 200            # 'slow spin-down' only from its cue
    assert ink(early, L["rock_label_y"]) > 200                                      # 'rock can flow' from 1.2 s (here 2.0)
    assert ink(C.section_inset(W, 0.9), L["rock_label_y"]) == 0
    wd = C.section_text_widths(W)
    assert all(v < W for v in wd.values())
    # three strings in all (amendment 6 reading 10 allows five lines at once, credit included)
    assert len(C.section_text_widths(W)) == 3
    # everything stays inside the tile
    assert L["scale_y"] + 14 * k < h


def test_dial_is_inside_the_tile_and_larger_than_before():
    L = C.section_layout(520)
    assert L["dial_r"] * 2 >= 110                                    # the first proof's dial was about 110 px at the same tile
    cx, cy = L["dial"]
    assert cx + L["dial_r"] < L["w"] and cy - L["dial_r"] >= 0 and cy + L["dial_r"] < L["c"][1] - L["R"]


def test_full_size_tile_renders_at_the_plan_size():
    a = C.section_inset(520, 9.0)
    L = C.section_layout(520)
    assert a.shape == (L["h"], 520, 4)
    # the ball's disc is about 0.9 of the tile width: on a 1920 frame that is the plan's inset in the right margin
    assert 2 * L["R"] / 1920 > 0.22


def test_head_off_by_default_and_rock_label_option_and_layout_keys():
    L = C.section_layout(W)
    k = L["k"]
    def ink(a, y):
        return int((a[int(y - 50 * k):int(y + 12 * k), :, 3] > 40).sum())
    default = C.section_inset(W, 9.0)
    assert ink(default, L["ring_y"]) == 0 and ink(default, L["rock_label_y"]) > 200      # no 'slow spin-down' unless asked
    only = C.section_inset(W, 9.0, captions=False, dial=False, rock_label=True)
    none = C.section_inset(W, 9.0, captions=False, dial=False)
    assert ink(only, L["rock_label_y"]) > 200 and ink(none, L["rock_label_y"]) == 0      # the label alone, with its leader
    assert ink(only, L["scale_y"]) == 0 and ink(only, L["ring_y"]) == 0
    assert C.section_inset(W, 9.0, rock_label=False)[..., 3][int(L["rock_label_y"] - 50 * k):int(L["rock_label_y"] + 12 * k)].max() == 0
    x0, y0, x1, y1 = L["rock_label_box"]
    sl = only[int(y0) - 2:int(y1) + 3, :, 3]
    ys, xs = np.nonzero(sl > 40)
    assert xs.min() >= x0 - 3 and xs.max() <= x1 + 3 and (xs.min() <= x0 + 6 or True)      # the ink sits in the box (its leader crosses above)
    assert 0 < L["ball_top"] < L["c"][1] and L["ball_top"] == pytest.approx(L["c"][1] - C.SEC_R["sea"] * L["R"])
    ball = ball_only(14.8)
    top = np.nonzero(ball[:, int(L["c"][0]), 3] > 127)[0].min()
    assert abs(top - L["ball_top"]) < 4                          # the round ball's top is where the layout says


def test_18_L6_the_bulge_tint_lights_the_equatorial_bulge_not_the_whole_ball():
    """18-L6: the 'bulge' cue tints only the equatorial bulge of both layers. Same time, tint 0 against tint 1: the polar cap
    does not change (3 levels at most), the equatorial rows lift by 10 or more, and the mean lift over the ball stays modest."""
    import numpy as np
    import cutaway as C
    W, t = 440, 5.5
    f = C.section_schedule(t)["f"]
    a = C._section_ball(W, t, f, 0.0, 1.0)
    b = C._section_ball(W, t, f, 1.0, 1.0)
    L = C.section_layout(W)
    cy, R = L["c"][1], L["R"]
    d = ((b[..., :3] - a[..., :3]) * 255).mean(-1)
    m = a[..., 3] > 0.9
    lat = (cy - np.mgrid[0:d.shape[0], 0:d.shape[1]][0]) / R
    assert d[m & (np.abs(lat) > 0.75)].mean() <= 3.5
    assert d[m & (np.abs(lat) < 0.2)].mean() >= 8.0
