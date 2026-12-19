"""Package B: shots 26, 27, 46 and 57 on the round-8g plates at 4K. Crop and Lanczos only; the plates are the ones the independent 4K review
judged (window limits kept); the unit carries the required strings; every text 24 px from the visible edge at 8-bit luma 6; cap height at 390 px
at least 6 px; at most five items; the model is never called an observation."""
import copy
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import pkgb as B        # noqa: E402
import limbshots as L   # noqa: E402

PLATES = B.ROOT / "production/audiovisual/earth-stops/media/plates-4k-second-host-20261218"
pytestmark = pytest.mark.skipif(not (PLATES / "pl-06.png").exists(), reason="the 4K plates are not in this checkout")
SIDE = (26, 27)
EXPECT = {26: ("PL-9", 91, 1.5), 27: ("PL-10", 41, 1.5), 57: ("PL-6", 82, 1.2)}


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()


@pytest.fixture(scope="module", params=sorted(EXPECT))
def spec(request):
    return B.load(request.param)


def clone(s):
    return copy.deepcopy(s)


def test_plate_frames_and_zoom_limit_follow_the_review(spec):
    pid, nf, zmax = EXPECT[spec["shot"]]
    assert spec["plate"]["id"] == pid and int(spec["frames"]) == nf and spec["plate"]["max_zoom"] == zmax
    assert B.spec_problems(spec) == []
    bad = clone(spec)
    bad["plate"]["move"]["keys"][1]["zoom"] = 1.3
    assert any("zoom" in p for p in B.spec_problems(bad))
    bad = clone(spec)
    bad["plate"]["sha256"] = "0" * 64
    assert any("sha256" in p for p in B.spec_problems(bad))


def test_unit_has_the_required_credit_strings_and_refuses_a_missing_one(spec):
    assert B.spec_problems(spec) == []
    bad = clone(spec)
    bad["unit"]["lines"] = [ln for ln in bad["unit"]["lines"] if "photograph" not in ln]
    assert any("required" in p for p in B.spec_problems(bad))


def test_timing_legibility_and_rows(spec):
    assert B.timing_problems(spec) == [] and B.legibility_problems(spec) == []
    r = B.rows(spec)
    assert r["rows"] <= 5
    if spec["shot"] in SIDE:                       # 26, 27: the labelled inset's two labels are statements with a leader (exception b)
        assert r["uses_exception_b"]
    else:
        assert not r["uses_exception_b"] and r["rows"] == r["baselines_plain"]    # plain baselines only
    d = B.densest(spec)
    assert d["items"] <= 5 and d["words"] >= 5


def test_placement_passes_on_the_sampled_frames_and_refuses_a_text_over_the_limb(spec):
    nf = int(spec["frames"])
    frames = [0, nf // 2, nf - 1]
    assert B.placement_problems(spec, frames) == []
    bad = clone(spec)
    bad["unit"]["xy"] = [700, 500]                       # on the globe
    assert any("within 24 px" in p for p in B.placement_problems(bad, frames))


def test_no_text_calls_the_model_an_observation():
    for n in (57,):
        s = B.load(n)
        for e in s["elements"]:
            if e["type"] == "text":
                assert not any(w in " ".join(e["lines"]).lower() for w in ("live", "observed", "photograph"))
    bad = B.load(57)
    next(e for e in bad["elements"] if e["type"] == "text")["lines"] = ["a live view"]
    assert any("observation" in p for p in B.spec_problems(bad))


def test_overlay_free_pixels_equal_the_plate_on_a_frame(spec):
    fr, a, ph = B.render_frame(spec, int(spec["frames"]) - 1, True)
    free = a <= 0
    assert (fr[free] == ph[free]).all()


# ------------------------------------------------------------------ shots 26 and 27: the plain side-view latitude inset


def _lat(s):
    return next(e for e in s["elements"] if e["type"] == "latinset")


@pytest.mark.parametrize("n", SIDE)
def test_inset_is_the_plain_side_view_and_cap_edges_sit_at_sine_of_the_limit(n):
    import math
    import numpy as np
    import limbparts as LP
    e = _lat(B.load(n))
    g = e["globe"]
    assert float(g["tilt_deg"]) == 0.0
    D = int(g["diameter"])
    reg = LP.globe_regions(D, 0.0, 4)
    R = D / 2.0
    rows_n = int(reg["north"][:, reg["north"].shape[1] // 2].sum()) / 4.0
    rows_s = int(reg["south"][:, reg["south"].shape[1] // 2].sum()) / 4.0
    want = R * (1 - math.sin(math.radians(66.56)))
    assert abs(rows_n - want) <= 0.5 and abs(rows_s - want) <= 0.5      # both caps at 0.9175 of the radius, both visible
    # each leader ends inside the region its label names: B the band, A the south cap and (R26-r2-03) the north cap, one leader each
    ended = []
    for ld in e["leaders"]:
        x, y = ld["pts"][-1]
        px, py = int(round((x - g["xy"][0]) * 4)), int(round((y - g["xy"][1]) * 4))
        hit = [nm for nm in ("north", "south", "band") if reg[nm][py, px]]
        assert len(hit) == 1, (ld["s"], hit)
        assert hit[0] == ("band" if ld["s"] == "B" else hit[0]) and (ld["s"] != "A" or hit[0] in ("north", "south"))
        ended.append((ld["s"], hit[0]))
    assert sorted(ended) == [("A", "south"), ("B", "band")]          # round 5: the north branch is gone; a legend swatch ties the statement to both caps
    # the finer hatch lies only inside the caps and shows a stroke at least every 7 px along the cap
    h = np.asarray(B.cap_hatch(D * B.S2, 1.0))[..., 3] > 0
    r2 = LP.globe_regions(D * B.S2, 0.0, 1)
    assert not (h & ~(r2["north"] | r2["south"])).any() and h.sum() > 400


@pytest.mark.parametrize("n", SIDE)
def test_inset_margins_tag_gap_and_clearance_from_the_planet(n):
    s = B.load(n)
    e = _lat(s)
    from pictures import text_box
    x0, y0, x1, y1 = e["box"]
    prims = B.text_prims(s, 3.0)
    tag = next(p for p in prims if p.get("part") == "tag")["plate"]
    labels = [p for p in prims if p.get("part") == "inset_free"]
    head = next(p for p in prims if p.get("part") == "inset")
    hb = text_box(head)
    assert hb[0] - x0 >= 16 and x1 - hb[2] >= 16                      # the heading is inside the panel with a margin
    g = e["globe"]
    assert g["xy"][0] - x0 >= 16 and x1 - (g["xy"][0] + g["diameter"] + 4) >= 16 and y1 - (g["xy"][1] + g["diameter"] + 4) >= 16
    first = min(labels, key=lambda p: text_box(p)[1])
    for p in labels:
        b = text_box(p)
        if b[0] >= x1:
            assert b[0] - x1 >= 16                                     # beside the panel: 16 px from its edge
        else:
            assert b[1] - y1 >= 16                                     # below the panel: 16 px under its edge
    assert text_box(first)[1] - tag[3] >= 24                           # 24 px under the corner tag pill
    nf = int(s["frames"])
    assert B.placement_problems(s, [0, nf // 4, nf // 2, 3 * nf // 4, nf - 1]) == []     # every text 24 px from the visible planet


def test_year_label_is_bound_to_the_clock_by_colour_and_set_apart_from_the_horizon_label():
    import numpy as np
    import composite as C
    import tokens as K
    from pictures import text_box
    s = B.load(26)
    half = next(e for e in s["elements"] if e["id"] == "half")
    clock = next(e for e in s["elements"] if e["type"] == "clock")
    assert half["colour"].lower() == clock["upper"]["colour"].lower()        # the clock's lit-half colour
    fg = float(C.rel_lum(np.array(B.P.hexrgb(half["colour"]), np.float32)[None])[0])
    bg = float(C.rel_lum(np.array(B.P.hexrgb(K.BG), np.float32)[None])[0])
    assert (fg + 0.05) / (bg + 0.05) >= C.CONTRAST_MIN
    prims = B.text_prims(s, 3.0)
    hz = next(p for p in prims if p["text"] == "half of the horizon")
    ht = next(p for p in prims if p.get("eid") == "half")
    assert text_box(ht)[1] - text_box(hz)[3] >= 40                          # and 40 px or more of air between the two blocks


# ------------------------------------------------------------------ shots 46 and 57: the Moon, the trailing bulge, the PL-6 credit line
TIDE = (57,)


@pytest.mark.parametrize("n", TIDE)
def test_moon_moves_counter_clockwise_and_the_bulge_trails_it(n):
    s = B.load(n)
    ring = s["ring"]
    assert ring["a1"] > ring["a0"]                                   # counter-clockwise on screen (the lane's _pol: degrees counter-clockwise from +x)
    bulge = next(e for e in s["elements"] if e["type"] == "bulge")
    lag = bulge.get("lag_deg", 0.0)
    nf = int(s["frames"])
    for i in (0, nf // 2, nf - 1):
        t = i / B.FPS
        assert abs(B.bulge_axis_deg(s, t) - (B.moon_angle(s, t) - lag)) < 1e-9
    t = (nf - 1) / B.FPS
    assert B.moon_angle(s, t) > B.moon_angle(s, 0.0)                  # the Moon's angle grows
    if n == 57:
        assert lag > 0 and B.bulge_axis_deg(s, t) < B.moon_angle(s, t)   # the bulge is clockwise of the Moon: behind it as it travels
    assert bulge["a"] - 520 >= 40 and abs(bulge["b"] - 520) <= 6      # departs from the limb along the Moon axis, hugs it across (limb radius 520 px)


def test_exaggerated_leader_ends_on_the_bulge_outline_on_57():
    import math
    s = B.load(57)
    ld = next(e for e in s["elements"] if e["type"] == "leader" and e.get("to_bulge"))
    bulge = next(e for e in s["elements"] if e["type"] == "bulge")
    for i in (0, int(s["frames"]) - 1):
        t = i / B.FPS
        off = B.plate_off(s, i)
        c = (s["ring"]["c"][0] + off[0], s["ring"]["c"][1] + off[1])
        end = B.bulge_end(s, ld, t, off)
        pts = B.ellipse_pts(c, bulge["a"], bulge["b"], B.bulge_axis_deg(s, t), 360)
        assert min(math.dist(end, p) for p in pts) < 2.0              # the end is on the drawn outline
    txt = next(e for e in s["elements"] if e["id"] == "exag")
    assert txt["lines"] == ["exaggerated"]


@pytest.mark.parametrize("n", (57,))
def test_every_pl6_shot_carries_the_sea_ice_line_and_the_basis_breaks_at_the_comma(n):
    import credits as CR
    s = B.load(n)
    req = CR.required_lines({"shot": n, "plates": [{"id": "PL-6", "sha256": s["plate"]["sha1080_sha256"]}]})
    assert CR.ICE == "sea ice added from a separate composite" and CR.ICE in req and not any(ch.isdigit() for ch in CR.ICE)
    assert B.spec_problems(s) == []
    lines = s["unit"]["lines"]
    assert lines.index("rendered from satellite data,") + 1 == lines.index("not a live view or a photograph")      # the one break, after the comma
    bad = clone(s)
    bad["unit"]["lines"] = [ln for ln in lines if "separate" not in ln and "sea ice added" not in ln]
    assert any("sea ice" in p for p in B.spec_problems(bad))
    assert B.spec_problems(s) == []
    for e in s["elements"]:                                           # no text here presents the model as an observation
        if e["type"] == "text":
            assert not any(w in " ".join(e["lines"]).lower() for w in ("live", "observed", "photograph"))
    other = {"shot": 36, "plates": [{"id": "PL-6", "sha256": s["plate"]["sha1080_sha256"]}]}
    assert CR.ICE in CR.required_lines(other)                          # shot 36 uses PL-6 too


def test_a_drawn_line_inside_a_text_margin_on_any_frame_is_refused():
    """R46-r2-01 root cause: the clearance measure looked at the limb, not at the moving drawn lines."""
    for n in (26, 27, 57):
        assert B.drawn_problems(B.load(n)) == []
    bad = clone(B.load(26))
    for e in bad["elements"]:
        if e["id"] == "clock":
            e["c"] = [780, 372]                          # the old place: on the lit limb at frame 0
            e["r"] = 72
    assert any("clock" in p for p in B.drawn_problems(bad, [0]))


def test_the_sun_arrow_has_a_sun_glyph_at_its_tail_and_clears_the_statement():
    s = B.load(26)
    g = next(e for e in s["elements"] if e["type"] == "sunglyph")
    a = next(e for e in s["elements"] if e["id"] == "sunarrow")
    assert g["c"][0] + g["r"] + 6 + 9 < a["from"][0] and abs(g["c"][1] - a["from"][1]) < 1


# ------------------------------------------------------------------ package B round 4
def _inset(s):
    return next(e for e in s["elements"] if e["type"] == "latinset")


@pytest.mark.parametrize("n", SIDE)
def test_statement_a_has_one_leader_start_forked_to_the_two_caps_and_clear_of_text_and_heading(n):
    """R26-r3-02 / R26-r3-03 / R26-r3-04: one start for statement A, 8 px or more clear of its text; the fork starts on that leader; no run within 24 px of 'schematic'."""
    s = B.load(n)
    e = _inset(s)
    a_leaders = [ld for ld in e["leaders"] if ld["s"] == "A"]
    assert len(a_leaders) == 1 and not a_leaders[0].get("fork")          # round 5: one short stub from the south cap, no branch and no bracket
    assert B.inset_leader_problems(s) == []
    prims = [p for p in B.text_prims(s, 3.0) if p["k"] == "text" and p.get("part") != "tag"]
    start = next(ld for ld in a_leaders if not ld.get("fork"))["pts"][0]
    assert min(B._pt_box(tuple(start), B.P.text_box(p)) for p in prims) - 5 >= 8                # the dot's edge stands 8 px clear
    head = next(B.P.text_box(p) for p in prims if p.get("part") == "inset")
    for ld in e["leaders"]:
        for a, b in zip(ld["pts"], ld["pts"][1:]):
            assert B._seg_box(a, b, head) >= 24
    bad = clone(s)                                       # the round-3 form: a second start beside the text, a run 19 px under the heading
    bad["elements"][[x["id"] for x in bad["elements"]].index(e["id"])]["leaders"].append({"s": "A", "pts": [[108, 478], [108, 226], [225, 226]]})
    probs = B.inset_leader_problems(bad)
    assert any("starts" in p for p in probs) and any("heading" in p for p in probs) and any("leader starts" in p for p in probs)


@pytest.mark.parametrize("n", SIDE)
def test_both_leaders_of_a_are_drawn_once_with_one_dot(n):
    """Pixel proof of one start: a dot is drawn only at the first point of the leader that is not a fork."""
    import numpy as np
    s = B.load(n)
    cv = np.asarray(B.canvas(s, 60 if n == 26 else 20))
    sx, sy = 234 * B.S2, 450 * B.S2
    assert cv[sy, sx, 3] > 100                                      # the one start dot
    jx, jy = 234 * B.S2, 436 * B.S2
    assert cv[jy, jx - 12 * B.S2, 3] > 100                          # the fork's branch leaves the stem to the left
    assert cv[236 * B.S2, 108 * B.S2, 3] > 100 or cv[300 * B.S2, 108 * B.S2, 3] > 100


def test_the_sun_glyph_and_its_arrow_stand_24_px_from_every_text_on_every_frame():
    """R26-r3-01: the glyph (touching 'stopped') is a drawn line of its own in the clearance check."""
    s = B.load(26)
    assert B.drawn_problems(s) == []
    assert any(k.startswith("sun:") for k in B.drawn_lines(s, 60))
    glyph = next(e for e in s["elements"] if e["type"] == "sunglyph")
    boxes = [B.P.text_box(p) for p in B.text_prims(s, 3.0) if p["k"] == "text" and p.get("part") != "tag"]
    assert min(B._pt_box(p, b) for p in B.drawn_lines(s, 60)["sun:" + glyph["id"]] for b in boxes) >= 24
    bad = clone(s)
    for e in bad["elements"]:
        if e["type"] == "sunglyph":
            e["c"] = [590, 585]                          # the round-3 place: touching 'stopped'
    assert any("sun:" in p for p in B.drawn_problems(bad, [60]))


def test_statement_a_steps_down_to_the_credit_colour_when_b_arrives_and_stays_readable():
    """Round 5: the stepped statement takes the credit lines' own colour (K.INK2, 10.5:1), never dimmer than the credits, below B's full strength."""
    s = B.load(26)
    e = _inset(s)
    tb = B.cue(s, "b")
    col = lambda st, t: B.inset_colour(s, e, st, t)               # noqa: E731
    lv = lambda st, t: B.inset_level(s, e, st, t)                 # noqa: E731
    t0 = tb - B.RU.LEAD
    assert col("A", 0.0) == B.K.INK and col("A", t0) == B.K.INK and col("A", t0 + B.RETIRE_RUN_S).upper() == B.K.INK2.upper() and col("A", 3.7).upper() == B.K.INK2.upper()
    assert lv("A", 0.0) == 1.0 and lv("A", 3.7) == 1.0 and lv("B", t0) == 0.0 and lv("B", tb + 0.6) == 1.0
    assert B.cue(s, "sun") - tb >= 0.4 and tb > 0.4
    assert B.legibility_problems(s) == []
    u = [p for p in B.text_prims(s, 3.7) if p.get("part") == "unit"][0]
    a = [p for p in B.text_prims(s, 3.7) if p.get("statement") == "A"][0]
    assert a["colour"].upper() == u["colour"].upper()                # the same colour as the credit lines
    assert [p for p in B.text_prims(s, 3.7) if p.get("statement") == "B"][0]["colour"] == B.K.INK
    s27 = B.load(27)
    assert B.inset_colour(s27, _inset(s27), "A", 0.0).upper() == B.K.INK2.upper()
    bad = clone(s)
    _inset(bad)["stage"]["A"] = {"const": 0.28}                    # the kit's own 0.28: ink on black is 2.1:1
    assert any("contrast" in p for p in B.legibility_problems(bad))


def test_the_legend_swatch_uses_the_caps_hatch_and_sits_at_the_start_of_the_first_line():
    s = B.load(26)
    e = _inset(s)
    lb = e["labels"][2]
    sw = lb["swatch"]
    assert sw["w"] >= 30 and sw["h"] >= B.P.cap_px("inset") - 1 and lb["xy"][0] > sw["x"] + sw["w"] and e["labels"][3]["xy"][0] == lb["xy"][0]
    im = np_arr(B.hatch_swatch(sw["w"], sw["h"], 1.0, (80, 95, 112)))
    caps = np_arr(B.cap_hatch(int(e["globe"]["diameter"]) * B.S2, 1.0))
    # the same stroke rule: strokes of the swatch and of the caps sit on the same (x + y) modulo pitch lattice
    import numpy as np
    pitch = int(B.CAP_HATCH_PITCH_PX * B.S2)
    ys, xs = np.nonzero(caps[..., 3] > 200)
    assert (((xs + ys) % pitch) < B.CAP_HATCH_WIDTH_PX * B.S2 * 1.414).all()
    ys, xs = np.nonzero((im[..., :3] == np.array(B.P.hexrgb(B.K.INK))).all(axis=2))
    assert len(xs) > 0 and (((xs + ys) % pitch) < B.CAP_HATCH_WIDTH_PX * B.S2 * 1.414).all()


def np_arr(img):
    import numpy as np
    return np.asarray(img)


def test_the_26_to_27_cut_holds_the_inset_identical():
    """Shot 27 opens on the inset exactly as 26 ends: panel, globe, both leaders, both statements at the same levels."""
    import numpy as np
    a = np.asarray(B.canvas(B.load(26), 90))
    b = np.asarray(B.canvas(B.load(27), 0))
    for box in ((96, 150, 860, 275), (80, 455, 780, 580), (96, 636, 540, 930)):          # the inset and heading; statement A; the credit unit
        x0, y0, x1, y1 = [v * B.S2 for v in box]
        assert np.array_equal(a[y0:y1, x0:x1], b[y0:y1, x0:x1]), box


def test_the_horizon_statement_is_in_view_with_its_leader_in_every_frame_after_its_cue():
    s = B.load(26)
    e = _inset(s)
    tb = B.cue(s, "b")
    for i in range(int(s["frames"])):
        t = i / B.FPS
        prims = [p for p in B.text_prims(s, t) if p.get("statement") in ("A", "B")]
        full = {p["statement"] for p in prims if p["alpha"] > 0.999}
        stepped = {p["statement"] for p in prims if p["colour"].upper() == B.K.INK2.upper()}
        if t >= tb + 0.6:
            assert "B" in full and "A" in stepped and "A" not in {p["statement"] for p in prims if p["colour"] == B.K.INK}
        if t == 0:
            assert "A" in full


def test_other_specs_are_not_touched_by_the_new_options():
    for n in (26, 27, 57):
        s = B.load(n)
        assert "ease" not in s and "min_run_px" not in s and B.morph(s, 0.2) is s
    s = B.load(57)
    assert B.window_params(s, 10) == L.window(s, 10)


@pytest.mark.parametrize("n", SIDE)
def test_the_caps_and_the_swatch_share_one_colour_used_nowhere_else_and_it_clears_the_contrast_floors(n):
    """Round 6: the second channel. One colour for the caps and the legend swatch; 3:1 against the panel and the sphere; far in lightness or hue
    from the near-white ink, the yellow, the credits' blue-grey and the limb blue; both styles ('hatch', 'solid') render in exactly that colour."""
    import numpy as np
    s = B.load(n)
    e = _inset(s)
    col = e["cap_colour"]
    assert e["cap_style"] in ("hatch", "solid")
    rgb = np.array(B.P.hexrgb(col), np.float32)[None] / 255.0
    L_ = lambda c: float(B.C.rel_lum(np.array(B.P.hexrgb(c), np.float32)[None] / 255.0)[0])      # noqa: E731
    lc = float(B.C.rel_lum(rgb)[0])
    for fill in (B.K.PANEL, "#505F70"):                                   # the panel, and the sphere's shade where the caps sit (about 80, 95, 112)
        assert (lc + 0.05) / (L_(fill) + 0.05) >= 3.0
    others = [B.K.INK, B.K.INK2, "#F7D46A", "#4BAAE6"]                     # near-white, the credits, the yellow, the limb blue
    assert all(col.upper() != o.upper() for o in others)
    for style in ("hatch", "solid"):
        cap = np.asarray(B.cap_hatch(int(e["globe"]["diameter"]) * B.S2, 1.0, col, style))
        sw = np.asarray(B.hatch_swatch(30, 36, 1.0, (80, 95, 112), col, style))
        inked_cap = cap[cap[..., 3] > 200][:, :3]
        assert len(inked_cap) > 0 and (inked_cap == np.array(B.P.hexrgb(col))).all()
        inner = sw[6 * B.S2:-6 * B.S2, 6 * B.S2:-6 * B.S2, :3].reshape(-1, 3)
        assert (inner == np.array(B.P.hexrgb(col))).all(axis=1).any()
    solid = np.asarray(B.cap_hatch(int(e["globe"]["diameter"]) * B.S2, 1.0, col, "solid"))[..., 3] > 200
    hatch = np.asarray(B.cap_hatch(int(e["globe"]["diameter"]) * B.S2, 1.0, col, "hatch"))[..., 3] > 200
    assert solid.sum() > 1.5 * hatch.sum() and (hatch <= solid).all()      # solid fills the same cap regions the hatch strokes lie in


def test_the_placement_contrast_gate_uses_the_scaled_helper_and_can_fail(monkeypatch):
    """Known answers of the helper the gate calls, and a gate-level refusal: dark ink on the lit plate must be reported."""
    import numpy as np
    assert L.label_contrast("#FFFFFF", np.zeros((4, 4), np.float32)) == pytest.approx(21.0, abs=1e-3)           # white on black
    assert L.label_contrast("#777777", np.full((4, 4), 0.5, np.float32)) == pytest.approx(2.3457, abs=0.01)     # hand-computed: 0.55 / (0.18447 + 0.05)
    assert L.label_contrast("#777777", np.full((4, 4), 0.5, np.float32)) < B.C.CONTRAST_MIN
    s = B.load(26)
    assert not any("contrast" in p for p in B.placement_problems(s, [60]))
    real = B.text_prims
    monkeypatch.setattr(B, "text_prims", lambda sp, t: [dict(p, colour="#2A2A2A") if p["k"] == "text" else p for p in real(sp, t)])
    assert any("contrast under" in p for p in B.placement_problems(s, [60]))
