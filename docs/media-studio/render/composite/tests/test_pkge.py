"""Package E: shots 36, 40, 42, 43 and 45 (es09, es10) on PL-6 and, for shot 36's second half, PL-5. Crop and Lanczos only; the unit carries the
credit lines the plate records require and nothing else (no digit, no year); every text 24 px from the visible planet; every drawn line 24 px from
every text item on every frame; at most five items; the Moon of shot 45 turns at a constant rate after a short ramp; nothing is called an
observation; the cloud caption of shot 36 is absent because PL-6 has no cloud layer."""
import copy
import math
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import pkge as E        # noqa: E402
import pkgb as B        # noqa: E402
import limbshots as L   # noqa: E402

PLATES = B.ROOT / "production/audiovisual/earth-stops/media/plates-4k-second-host-20261218"
pytestmark = pytest.mark.skipif(not (PLATES / "pl-06.png").exists() or not (PLATES / "pl-05.png").exists(), reason="the 4K plates are not in this checkout")
EXPECT = {36: 159, 40: 142, 42: 146, 43: 211, 45: 267, 46: 115}
CLOUD_CAPTION = "today's clouds, for place only"


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()


@pytest.fixture(scope="module", params=sorted(EXPECT))
def spec(request):
    return E.load(request.param)


def clone(s):
    return copy.deepcopy(s)


def shown(s, i, part=None):
    return [p["shown"] for p in B.text_prims(s, i / 24.0) if p["k"] == "text" and p["alpha"] >= 0.5 and (part is None or p.get("part") == part)]


def test_frames_follow_timing_v5_and_the_spec_checks_clean(spec):
    assert int(spec["frames"]) == EXPECT[spec["shot"]]
    assert E.check(spec) == []


def test_no_cloud_caption_over_a_plate_without_clouds(spec):
    for i in (0, int(spec["frames"]) - 1):
        assert CLOUD_CAPTION not in shown(spec, i)
    assert all(CLOUD_CAPTION not in e.get("lines", []) for e in spec["elements"])


def test_credit_unit_has_no_digit_no_agency_and_the_basis_break(spec):
    for i in (0, int(spec["frames"]) - 1):
        u = shown(spec, i, "unit")
        assert u and not any(ch.isdigit() for ln in u for ch in ln)
        assert not any(w in " ".join(u).lower() for w in ("nasa", "noaa", "esa"))
        assert u.index("rendered from satellite data,") + 1 == u.index("not a live view or a photograph")


def test_the_sea_ice_line_only_over_pl6_and_the_night_line_only_over_pl5():
    s = E.load(36)
    cut = s["segments"][1]["from_frame"]
    assert 0 < cut < int(s["frames"])
    before, after = shown(s, cut - 1, "unit"), shown(s, cut, "unit")
    assert "sea ice added from a" in before and "night side lightened" not in before
    assert "sea ice added from a" not in after and "night side lightened" in after
    for n in (40, 42, 43, 45):
        u = shown(E.load(n), 10, "unit")
        assert any(x.startswith("sea ice added from") for x in u) and "night side lightened" not in u


def test_a_credit_line_the_plate_record_does_not_support_is_refused():
    s = E.load(36)
    bad = clone(s)
    for e in bad["elements"]:
        if e["type"] == "unitx":
            for ln in e["lines"]:
                if ln["text"] == "night side lightened":
                    ln["seg"] = None                     # now also over PL-6, whose record does not say so
    assert any("night side lightened" in p and "PL-6" in p for p in E.spec_problems(bad))
    bad = clone(s)
    for e in bad["elements"]:
        if e["type"] == "unitx":
            for ln in e["lines"]:
                if "sea ice" in ln["text"]:
                    ln["seg"] = None                     # now also over PL-5
    assert any("sea-ice line" in p and "PL-5" in p for p in E.spec_problems(bad))
    bad = clone(s)
    bad["elements"][-1]["lines"][0]["text"] = "sea ice from a 2002"
    assert any("digit" in p for p in E.spec_problems(bad))


def test_items_words_and_events(spec):
    assert B.timing_problems(spec) == []
    d = B.densest(spec)
    assert d["items"] <= 5 and d["words"] >= 5
    for i in range(int(spec["frames"])):
        assert B.rows(spec) is not None
        assert E.RU.row_report(B.text_prims(spec, i / 24.0))["items"] <= 5


def test_contract_strings_are_on_screen_at_the_end():
    want = {36: ["The magnetic field", "Without spin,", "does the field vanish?", "spin: none"],
            40: ["limiting case", "no flow", "not a forecast", "a planet without spin"],
            42: ["Not answered:", "a core with no spin", "no answer"],
            43: ["not to scale", "exaggerated", "near side", "far", "side"],
            45: ["today:", "every 12 h 25 min", "stopped Earth:", "about every 13.7 days"]}
    for n, strs in want.items():
        s = E.load(n)
        got = shown(s, int(s["frames"]) - 1)
        for w in strs:
            if n == 36 and w == "The magnetic field":
                assert w in shown(s, 20)
            else:
                assert w in got, (n, w)
    s = E.load(43)
    assert "The sea and the Moon" in shown(s, 100) and "The sea and the Moon" not in shown(s, int(s["frames"]) - 1)    # the title retires before the fifth item


def test_shot_40_and_36_show_no_field_lines_and_no_arrows():
    for n in (36, 40, 42, 43, 45):
        s = E.load(n)
        assert not any(e["type"] in ("arrow", "spin") for e in s["elements"])      # no head-first arrow can exist: the shots draw none


def test_labels_are_in_spoken_order_on_40():
    s = E.load(40)
    ts = [B.cue(s, c) for c in ("limiting", "flow", "forecast", "without")]
    assert ts == sorted(ts) and all(b - a >= 0.4 - 1e-6 for a, b in zip(ts, ts[1:]))
    ys = [next(e for e in s["elements"] if e["id"] == k)["xy"][1] for k in ("l1", "l2", "l3", "l4")]
    assert ys == sorted(ys)


def test_shot_45_moon_turns_at_a_constant_rate_after_the_ramp_and_the_bulges_follow():
    s = E.load(45)
    E.band_for(s)
    nf = int(s["frames"])
    ang = [B.moon_angle(s, i / 24.0) for i in range(nf)]
    steps = [b - a for a, b in zip(ang, ang[1:])]
    assert all(x >= -1e-9 for x in steps)                                    # never backwards (counter-clockwise)
    t0 = B.cue(s, "follow")
    i0 = int(round(t0 * 24))
    assert steps[i0 - 2] == pytest.approx(0.0, abs=1e-9) and steps[i0 - 1] < 0.05 and steps[i0 + 1] < 0.35 * max(steps)    # starts from rest, no pop
    late = steps[i0 + 20:]
    assert max(late) - min(late) < 1e-6                                       # constant rate after the ramp
    assert max(steps) < 2.2                                                   # at most about 2 degrees a frame: smooth
    for i in (0, 100, 200, nf - 1):
        assert B.bulge_axis_deg(s, i / 24.0) == pytest.approx(B.moon_angle(s, i / 24.0))      # lag 0: the bulges follow the Moon
    # half way round at the word 'sky', and a bulge meets the fixed coast marker at the word 'meet'
    t_half = next(t for w, t in s["shot_words"] if w.strip(":").lower() == "sky")
    assert B.moon_angle(s, t_half) - s["ring"]["a0"] == pytest.approx(180.0, abs=3.0)
    t_meet = next(t for w, t in s["shot_words"] if w.lower() == "meet")
    m = next(e for e in s["elements"] if e["id"] == "coastm")
    phi = math.degrees(math.atan2(-(m["plate_xy"][1] - 1080), m["plate_xy"][0] - 1920)) % 180
    assert abs((B.bulge_axis_deg(s, t_meet) % 180) - phi) < 4.0


def test_the_moon_marker_stays_in_frame_on_every_frame_of_45():
    s = E.load(45)
    E.band_for(s)
    for i in range(0, int(s["frames"]), 3):
        off = B.plate_off(s, i)
        r = s["ring"]
        x, y = B._pol((r["c"][0] + off[0], r["c"][1] + off[1]), r["r"], B.moon_angle(s, i / 24.0))
        assert 24 <= x <= 1920 - 24 and 24 <= y <= 1080 - 24


def test_a_drawn_line_in_a_text_margin_or_a_dial_too_near_a_text_is_refused():
    s = E.load(43)
    bad = clone(s)
    del bad["keepout"]
    E.band_for(bad)
    assert any("unit" in p for p in B.drawn_problems(bad))
    s = E.load(36)
    bad = clone(s)
    next(e for e in bad["elements"] if e["id"] == "dial")["c"] = [150, 440]       # under the question
    assert any("dial" in p for p in E.shapes_problems(bad))


def test_the_base_shots_are_not_changed_by_the_ramp_key():
    """pkgb.moon_angle without 'ramp_s' is the old formula, so the package B clips stay byte-reproducible."""
    for n in (57,):
        s = B.load(n)
        assert "ramp_s" not in s["ring"] and "linear" not in s["ring"]


TIDE_SHOTS = [(43, None), (45, None), (46, None), (57, "tide")]


@pytest.mark.parametrize("n,variant", TIDE_SHOTS)
def test_tide_rule_the_moon_is_outside_the_outline_and_48_px_inside_every_frame_edge_on_every_frame(n, variant):
    s = E.load(n, variant)
    E.band_for(s)
    assert s["tide"]["ring_k"] == 1.23 and s["tide"]["a_k"] == 1.11 and s["tide"]["b_k"] == 1.005
    assert B.tide_problems(s) == []
    worst_gap = worst_edge = 1e9
    for i in range(int(s["frames"])):
        st = B.tide_state(s, i)
        sp = B.morph(s, i / 24.0)
        r = next(e for e in sp["elements"] if e["type"] == "ring")["r"]
        b = next(e for e in sp["elements"] if e["type"] == "bulge")
        assert r == pytest.approx(1.23 * st["R"], abs=1e-6)
        assert b["a"] == pytest.approx(1.11 * st["R"], abs=1e-6) and b["b"] == pytest.approx(1.005 * st["R"], abs=1e-6)
        assert st["gap_px"] > 0                                             # the marker, halo included, is outside the outline
        worst_gap, worst_edge = min(worst_gap, st["gap_px"]), min(worst_edge, st["edge_px"])
    assert worst_edge >= B.EDGE_MARGIN - 1e-6
    assert worst_gap >= s["tide"]["min_gap"] - 1e-6


def test_the_water_fill_is_light_and_does_not_hide_the_globe_on_the_tide_shots():
    for n, v in TIDE_SHOTS:
        s = E.load(n, v)
        assert 0.1 <= s["tide"]["fill"] <= 0.3


def test_46_opens_on_45s_last_state_and_then_pushes_in():
    s45, s46 = E.load(45), E.load(46)
    nf = int(s45["frames"])
    assert B.window_box(s46, 0) == pytest.approx(B.window_box(s45, nf - 1))
    assert B.plate_off(B.morph(s46, 0.0), 0) == pytest.approx(B.plate_off(B.morph(s45, (nf - 1) / 24.0), nf - 1))
    a, b = B.tide_state(s45, nf - 1), B.tide_state(s46, 0)
    assert b["R"] == pytest.approx(a["R"], abs=1e-6)
    assert b["centre"][0] == pytest.approx(a["centre"][0], abs=1e-6) and b["centre"][1] == pytest.approx(a["centre"][1], abs=1e-6)
    step = B.moon_angle(s45, (nf - 1) / 24.0) - B.moon_angle(s45, (nf - 2) / 24.0)
    d = (B.moon_angle(s46, 0.0) - B.moon_angle(s45, (nf - 1) / 24.0)) % 360
    assert abs(d - step) < 2.0 + 1e-6                                          # one frame step on, within 2 degrees
    assert B.window_params(s46, 6)[0] == pytest.approx(B.window_params(s46, 0)[0])   # no push before frame 6
    zs = [B.window_params(s46, i)[0] for i in range(0, 60)]
    assert all(y >= x - 1e-12 for x, y in zip(zs, zs[1:])) and zs[-1] == pytest.approx(1.05)
    for i in range(int(s46["frames"])):
        assert B.tide_state(s46, i)["R"] == pytest.approx(B.globe_R(s46, i))


def test_short_clipped_outline_pieces_are_dropped_on_46():
    s = E.load(46)
    assert s["min_run_px"] == 40
    for i in range(0, int(s["frames"]), 5):
        sp = B.morph(s, i / 24.0)
        off = B.plate_off(sp, i)
        kp = B.keep_pred(sp, i / 24.0)
        for pts in (B.ring_points(sp, 0, 360, 900, off),):
            assert all(B._plen(r) >= 40 for r in B.kept_runs(sp, pts, kp))


def test_the_accepted_57_spec_is_untouched_and_the_tide_variant_is_separate():
    acc, var = B.load(57), E.load(57, "tide")
    assert "tide" not in acc and var["tide"]["ring_k"] == 1.23
    assert B.out_name(acc) != B.out_name(var)
