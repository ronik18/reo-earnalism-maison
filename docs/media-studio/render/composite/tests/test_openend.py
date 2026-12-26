"""Opening and ending revisions (openend.py, revision oe1): shots 01, 02, 03, 04 and 65 as new, isolated revisions.

What is pinned here: the revision context leaves the lane's engines as it found them and the accepted specs unread; frame counts are
timing v5's; the review's own tests that a program can count (three text blocks at most in the hook, 'you' held 48 frames, the credits
full 140 frames, a 12-frame dissolve and a 12-frame fade); each small Earth of shot 04 does what its case says; the invented sky turns
at the render's rate and then rests; the two tag variants differ only in the tag. Nothing here accepts a picture: that is a reviewer's."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import openend as O     # noqa: E402
import moving as V      # noqa: E402
import pkgd as D        # noqa: E402
import composite as C   # noqa: E402
import limbshots as L   # noqa: E402

FPS = 24
TIMING = json.loads(Path(C.TIMING).read_text(encoding="utf-8"))
FRAMES = {r["shot"]: int(r["frames"]) for r in TIMING["shots"]}


def _have_mv1():
    try:
        O.mv1(1)
        O.mv1(O.MV1_LAST)
        return True
    except Exception:
        return False


MV1 = pytest.mark.skipif(not _have_mv1(), reason="the MV-1 frames are not in this checkout")


def _have_mv3_tail():
    try:
        s = O.load(65)
        O.earth_tail(s, int(s["dissolve"]["frames"]) - 2, "review")
        return True
    except Exception:
        return False


HAVE_MV3_TAIL = _have_mv3_tail()
L.unregister_roles()                                   # the probes above loaded specs: the kit's pinned type tables go back before any other module's test runs


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()                               # the kit's pinned type tables are left as they were


@pytest.fixture(scope="module")
def specs():
    return {n: O.load(n) for n in O.SHOTS}


# ------------------------------------------------------------------ isolation
def test_the_revision_context_puts_the_engines_back_and_the_accepted_specs_are_what_the_lane_reads():
    before = (V.spec_path, D.spec_path, V.text_prims, V.fade_out, D.SHAPES["stake"], D.stake_figure_extent, D.draw_stake)
    with O.revision():
        assert V.spec_path(1).name == "shot-01-oe1.json" and D.spec_path(2).name == "shot-02-oe1.json"
    assert (V.spec_path, D.spec_path, V.text_prims, V.fade_out, D.SHAPES["stake"], D.stake_figure_extent, D.draw_stake) == before
    assert V.spec_path(1).name == "shot-01.json" and D.spec_path(2).name == "shot-02.json"


def test_the_context_is_put_back_after_an_error_too():
    before = V.spec_path
    with pytest.raises(RuntimeError):
        with O.revision():
            raise RuntimeError("x")
    assert V.spec_path is before


def test_every_revision_spec_exists_says_what_it_revises_and_keeps_the_frame_count_of_timing_v5(specs):
    for n, s in specs.items():
        assert O.rev_path(n).exists()
        assert s["revision"] == O.REV and "accepted build" in s["revises"]
        assert int(s["frames"]) == FRAMES[n], n
        assert s["findings"] and all(f.startswith(("E", "dwell")) for f in s["findings"])
        assert set(s["tags"]) == set(O.VARIANTS)


def test_shot_64_is_not_revised_and_no_file_is_added_to_the_vector_lanes_shots():
    assert 64 not in O.SHOTS and not O.rev_path(64).exists()
    assert not list((HERE.parent / "vector" / "shots").glob("*oe1*"))


# ------------------------------------------------------------------ tags: two variants from one render
def test_the_contract_variant_carries_the_frozen_contracts_tags(specs):
    want = {1: "Today", 2: "Case 1: the ground stops", 3: "Today", 4: "Today", 65: "Today"}
    for n, s in specs.items():
        assert [it["text"] for it in s["tags"]["contract"]] == [want[n]]
        assert all(it.get("in") is None and it.get("out") is None for it in s["tags"]["contract"])      # on every frame


def test_the_review_variant_has_no_case_1_tag_reads_the_question_on_03_and_04_and_leaves_the_card_bare(specs):
    assert [it["text"] for it in specs[2]["tags"]["review"]] == ["Today"]
    assert [it["text"] for it in specs[3]["tags"]["review"]] == ["The question"] == [it["text"] for it in specs[4]["tags"]["review"]]
    assert specs[65]["tags"]["review"] == []
    s = specs[2]
    stop = V.cue(s, "stops")
    assert O.tag_states(s, "review", stop - 0.05) == [("Today", 1.0)]
    assert O.tag_states(s, "review", stop + 0.4) == []
    assert O.tag_states(s, "contract", stop + 0.4) == [("Case 1: the ground stops", 1.0)]


def test_the_engines_draw_no_tag_inside_the_context_so_the_tag_is_laid_on_once(specs):
    s = specs[1]
    with O.revision():
        assert not [p for p in V.text_prims(s, 2.0) if p.get("part") == "tag"]
    assert [p for p in V.text_prims(V.load(1), 2.0) if p.get("part") == "tag"]


def test_a_tag_laid_on_changes_only_the_tags_own_box():
    fr = np.full((O.H, O.W, 3), 40, np.uint8)
    out, al = O.tag_over(fr, np.zeros((O.H, O.W), np.float32), [("Today", 1.0)])
    (x0, y0, x1, y1), _pm, _a = O.tag_tile("Today")
    changed = np.nonzero((out != fr).any(axis=2))
    assert changed[0].min() >= y0 and changed[0].max() < y1 and changed[1].min() >= x0 and changed[1].max() < x1
    assert al.max() > 0.9 and al[y1 + 5:].max() == 0
    same, _ = O.tag_over(fr, None, [])
    assert same is fr


# ------------------------------------------------------------------ shots 01 and 02 (E12)
@MV1
def test_the_lanes_own_checks_pass_on_the_revision_specs(specs):
    for n in (1, 2, 3, 4, 65):
        assert O.check(specs[n]) == [], n


def test_shot_01_holds_you_for_48_frames_or_more_and_never_shows_more_than_three_blocks(specs):
    s = specs[1]
    assert O.full_frames(s, "youtext") >= 48
    br = O.block_report(s)
    assert br["frames_over_limit"] == 0 and br["max_blocks"] <= 3


def test_shot_01_brings_the_disclosures_in_after_the_title_has_folded_and_keeps_the_time_lapse_label(specs):
    s = specs[1]
    assert s["unit_cue"] == "bar" and 2.6 <= V.cue(s, "bar") <= 3.0
    with O.revision():
        unit = lambda t: [p["alpha"] for p in V.text_prims(s, t) if p.get("part") == "unit"]     # noqa: E731
        assert max(unit(2.0)) == 0.0 and min(unit(3.3)) >= 0.98 and min(unit((int(s["frames"]) - 1) / FPS)) >= 0.98
        assert V.spec_problems(s) == []                                                           # the time-lapse label and the cloud line are there
    lapse = next(e for e in s["elements"] if e["id"] == "lapse")
    assert " ".join(lapse["lines"]) == "time-lapse: about 1,400 times real speed"
    assert not [e for e in s["elements"] if e["id"] == "lapseleader"]


def test_shot_02_drops_the_schematic_leader_enlarges_the_inset_and_shows_it_before_the_stop(specs):
    s = specs[2]
    ids = {e["id"] for e in s["elements"]}
    assert "seaschemleader" not in ids and not [e for e in s["elements"] if e["type"] == "leader" and "schem" in e["id"]]
    stake = next(e for e in s["elements"] if e["type"] == "stake")
    old = next(e for e in json.loads((HERE / "shots" / "shot-02.json").read_text())["elements"] if e["type"] == "stake")
    w, w0 = stake["box"][2] - stake["box"][0], old["box"][2] - old["box"][0]
    assert w >= 1.05 * w0 and stake["figure"]["height"] >= 2.5 * old["figure"]["height"]
    assert V.cue(s, stake["cue"]) + 0.25 < V.cue(s, "stops")                       # the figure is seen riding the ground before the ground stops
    br = O.block_report(s)
    assert br["frames_over_limit"] == 0


def test_shot_02_keeps_the_question_bar_until_the_stop_and_not_after(specs):
    s = specs[2]
    bar = next(e for e in s["elements"] if e["id"] == "bar")
    stop = V.cue(s, "stops")
    with O.revision(), D.ctx(s):
        assert V.alpha_of(s, bar, stop - 0.01) >= 0.99
        assert V.alpha_of(s, bar, stop + 0.31) <= 0.003


def test_an_explicit_out_is_a_plain_fade_from_its_cue(specs):
    s = specs[2]
    stop = V.cue(s, "stops")
    assert O.explicit_out(s, "@stops+0.0:0.3", stop - 0.1) == 1.0
    assert 0.0 < O.explicit_out(s, "@stops+0.0:0.3", stop + 0.15) < 1.0
    assert O.explicit_out(s, "@stops+0.0:0.3", stop + 0.3) == 0.0


# ------------------------------------------------------------------ shot 03 (E4): the sky
def test_the_sky_turns_at_the_renders_rate_brakes_from_the_word_stop_and_then_rests(specs):
    s = specs[3]
    ta, tb = V.word_t(s, "w:stop"), float(s["sky"]["rest_t"])
    assert O.sky_rate(s, ta - 0.2) == 6.0 == float(s["sky"]["rate_deg_per_s"])
    assert O.sky_theta(s, 1.0) == pytest.approx(6.0)
    th = [O.sky_theta(s, i / FPS) for i in range(int(s["frames"]))]
    assert all(b >= a - 1e-9 for a, b in zip(th, th[1:]))
    assert O.sky_rate(s, tb) == 0.0 and O.sky_theta(s, tb) == pytest.approx(O.sky_theta(s, tb + 3.0))
    assert tb < V.word_t(s, "w:leave")                                             # at rest before the sentence goes on to what is left alone
    assert int(s["frames"]) / FPS - tb < 4.0                                       # the review's test: no four seconds without a change


def test_the_stars_are_invented_from_a_seed_and_the_unit_says_so(specs):
    s = specs[3]
    a, b = O.stars(s), O.stars(json.loads(json.dumps({"sky": s["sky"]})))
    assert all(np.array_equal(x, y) for x, y in zip(a, b))
    assert "stars invented" in s["unit"]["lines"] and "stars invented" in s["required_lines"]
    assert s["move"]["from"] == s["move"]["to"]                                    # no push in: the plate is not moved


@MV1
def test_no_star_shows_on_the_planet_or_under_the_credit_and_the_plate_is_never_darkened(specs):
    s = specs[3]
    for i in (0, 30, 120, 220):
        sky = O.sky_layer(s, i)
        cx, cy, r = V.disc_geometry(O.MV1_SPEC, 0)
        yy, xx = np.mgrid[0:O.H, 0:O.W]
        assert sky[np.hypot(xx - cx, yy - cy) < r - 1].max() == 0.0
        with O.revision():
            x0, y0, x1, y1 = V.panel_box([p for p in V.text_prims(s, i / FPS) if p.get("part") == "unit"], 0)
        assert sky[int(y0):int(y1), int(x0):int(x1)].max() == 0.0
        fr, _a, ph, _r = O.frame_03(s, i)
        arr, _rec = D.pl2()
        assert (ph.astype(int) >= arr.astype(int)).all()
    assert O.sky_layer(s, 30).max() > 0.3 and not np.array_equal(O.sky_layer(s, 30), O.sky_layer(s, 31))
    assert np.array_equal(O.sky_layer(s, 200), O.sky_layer(s, 201))               # at rest


def test_not_the_sun_stands_a_second_and_a_half_or_more(specs):
    assert O.full_frames(specs[3], "sun_label") >= 36


# ------------------------------------------------------------------ shot 04 (E4): three small Earths
def test_the_three_tiles_are_the_plans_strings_in_spoken_order_each_on_its_word(specs):
    s = specs[4]
    chips = [e for e in s["elements"] if e.get("chip")]
    assert [e["lines"] for e in chips] == [["Case 1: the ground stops"], ["Case 2: a slow fade"], ["Case 3: no spin left"]]
    assert [e["cue"] for e in chips] == ["solid", "slow", "planet"] == [e["cue"] for e in s["earths"]["items"]]
    for c in s["cues"]:
        assert c["t"] <= c["word_t"] + 1.0 / FPS
    assert [e["centre"][0] for e in s["earths"]["items"]] == sorted(e["centre"][0] for e in s["earths"]["items"])


def test_each_small_earth_does_what_its_case_says(specs):
    s = specs[4]
    nf = int(s["frames"])
    e1, e2, e3 = s["earths"]["items"]
    dead = int(round(V.word_t(s, "w:dead") * FPS))
    assert O.earth_rate(s, e1, dead - 8) == 1.0 and O.earth_rate(s, e1, dead + 1) == 0.0          # the ground stops dead on the word
    assert O.earth_position(s, e1, dead + 1) == O.MV1_STOPPED
    assert O.earth_position(s, e1, nf - 1) == pytest.approx(O.MV1_LAST)                           # and the cloud shell goes on to the last frame
    p1 = [O.earth_position(s, e1, j) for j in range(nf)]
    assert all(b > a for a, b in zip(p1, p1[1:]))
    fade = int(round(V.word_t(s, "w:fade") * FPS))
    r2 = [O.earth_rate(s, e2, j) for j in range(nf)]
    assert r2[fade - 1] == 1.0 and all(b <= a for a, b in zip(r2, r2[1:])) and 0.05 < r2[-1] < 0.25  # slower and slower, never a dead stop
    assert max(O.earth_position(s, e2, j) for j in range(nf)) <= O.MV1_LAST_TURNING               # only frames in which the ground still turns
    assert {O.earth_position(s, e3, j) for j in range(nf)} == {float(e3["file"])} and O.earth_rate(s, e3, 100) == 0.0
    assert e3["file"] <= O.MV1_LAST_TURNING and "flow_arrows" not in e3


def test_a_small_earth_is_not_shown_before_its_word_and_the_heading_stands_48_frames(specs):
    s = specs[4]
    for e in s["earths"]["items"]:
        assert O.earth_alpha(s, e, V.cue(s, e["cue"]) - 0.2) == 0.0 and O.earth_alpha(s, e, V.cue(s, e["cue"]) + 0.3) == 1.0
    assert O.full_frames(s, "three") >= 48


@MV1
def test_the_small_earths_are_reductions_never_enlargements_and_stand_clear_of_each_other(specs):
    s = specs[4]
    (cx, cy, r), half, size, k = O.tile_geometry(s)
    assert k < 1.0 and half > r
    xs = [e["centre"][0] for e in s["earths"]["items"]]
    assert all(b - a >= 2 * r * k + 16 for a, b in zip(xs, xs[1:]))                               # the discs, 16 px apart or more
    ph, recs = O.plate_04(s, int(s["frames"]) - 1)
    assert {r_["earth"] for r_ in recs} == {"e1", "e2", "e3"} and all(len(r_["png_sha256"]) == 64 for r_ in recs)
    assert ph[:150].max() == 0 and ph[800:].max() == 0                                            # black above and below: text never stands on picture


# ------------------------------------------------------------------ shot 65 (E16)
def test_the_card_arrives_in_a_12_frame_dissolve_and_leaves_in_a_12_frame_fade_with_credits_full_140_frames(specs):
    s = specs[65]
    nf = int(s["frames"])
    assert s["dissolve"]["frames"] == 12 == s["fade_out"]["frames"]
    w = [O.dissolve_weight(s, i) for i in range(nf)]
    f = [O.fade_weight(s, i) for i in range(nf)]
    assert w[0] == pytest.approx(1 / 12) and w[10] < 1.0 and w[11] == 1.0 and all(b >= a for a, b in zip(w, w[1:]))
    assert f[179] == 1.0 and f[180] < 1.0 and f[191] == 0.0 and all(b <= a for a, b in zip(f, f[1:]))
    full = [i for i in range(nf) if w[i] == 1.0 and f[i] == 1.0]
    assert len(full) >= 140 and full == list(range(full[0], full[-1] + 1))


def test_the_card_is_the_vector_lanes_own_scene_with_every_credit_from_its_first_frame(specs):
    c = O.card_setup(specs[65])
    assert {x["action"] for x in c["spec"]["cues"]} == {"earnalism", "maps", "views", "courtesy", "composite"}
    assert all(x["t"] < 0 for x in c["spec"]["cues"])
    import pictures as P
    prims, _ = P.scene(c["spec"], 0.0)
    texts = [p for p in prims if p["k"] == "text" and p["key"] != "case_tag"]
    assert len(texts) >= 5 and min(p["alpha"] for p in texts) >= 0.99
    on_disk = json.loads((HERE.parent / "vector" / "shots" / "shot-65.json").read_text(encoding="utf-8"))
    assert [x["t"] for x in on_disk["cues"]] == [0.0, 0.6, 1.3, 2.0, 2.7]                          # the vector lane's file is not touched


@pytest.mark.skipif(not HAVE_MV3_TAIL, reason="the MV-3 frames after shot 64 are not in this checkout")
def test_shot_65_opens_on_shot_64s_picture_and_ends_on_black(specs):
    s = specs[65]
    tail, rec = O.earth_tail(s, 0, "review")
    assert rec["number"] == 420
    f0, recs = O.frame_65(s, 0, "review")
    assert np.abs(f0.astype(int) - tail.astype(int)).mean() < 8.0
    assert [r["source"] for r in recs] == ["vector lane scene 65", "shot 64 continued"]
    f191, _ = O.frame_65(s, 191, "review")
    assert f191.max() == 0
    a, _ = O.frame_65(s, 100, "review")
    b, _ = O.frame_65(s, 100, "contract")
    (x0, y0, x1, y1), _pm, _al = O.tag_tile("Today")
    diff = np.nonzero((a != b).any(axis=2))
    assert diff[0].size and diff[0].min() >= y0 and diff[0].max() < y1 and diff[1].min() >= x0 and diff[1].max() < x1
