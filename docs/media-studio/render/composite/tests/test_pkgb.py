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
EXPECT = {26: ("PL-9", 91, 1.5), 27: ("PL-10", 41, 1.5), 46: ("PL-6", 115, 1.2), 57: ("PL-6", 82, 1.2)}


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
    for n in (46, 57):
        s = B.load(n)
        for e in s["elements"]:
            if e["type"] == "text":
                assert not any(w in " ".join(e["lines"]).lower() for w in ("live", "observed", "photograph"))
    bad = B.load(46)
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
    assert sorted(ended) == [("A", "north"), ("A", "south"), ("B", "band")]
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
TIDE = (46, 57)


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


@pytest.mark.parametrize("n", (46, 57))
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
    for n in (26, 27, 46, 57):
        assert B.drawn_problems(B.load(n)) == []
    s = B.load(46)
    bad = clone(s)
    del bad["keepout"]                                   # without the keep-out the far-side bulge enters the credit unit's margin
    assert any("bulge" in p and "unit" in p for p in B.drawn_problems(bad))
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
