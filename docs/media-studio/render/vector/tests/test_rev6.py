"""Revisions for timing v6 (22 December 2026). Shot 60 (revision 2): one bar to 1.3 on the axis 0 to 3, the spoken figure, the year 2015
under the bar for as long as the bar is there, the zoom note and a source line that names no agency; no 1820, no timeline, no
`about 2 ms`, and no corner tag that means the present; its length comes from the timing file and a second beat is a parameter of the
spec. Shot 38: the accepted scene with the outer core liquid and moving from the first frame. The accepted specs and scenes are not
changed, and revision A of shot 60 is kept as built."""
import copy
import hashlib
import json
import re
from pathlib import Path

import pytest

import rev6 as R
import pictures as P
import rollout as RO
import rollout2 as R2

HERE = Path(__file__).resolve().parents[1]
ACCEPTED = {n: hashlib.sha256((HERE / f"shots/shot-{n:02d}.json").read_bytes()).hexdigest() for n in (38, 60)}


@pytest.fixture(scope="module")
def s60():
    return R.load(60)


@pytest.fixture(scope="module")
def s38():
    return R.load(38)


def _prims(spec, i):
    with R.v6():
        return P.scene(spec, i / R.FPS)


def test_specs_are_valid_and_timed_to_v6(s60, s38):
    assert (s60["frames"], s38["frames"]) == (206, 131)
    assert s60["timing_sha256"] == s38["timing_sha256"] == R.TIMING6_SHA256
    assert R.retimed(60) == s60 and R.retimed(38) == s38


def test_60_strings_are_exactly_these_and_carry_no_other_figure(s60):
    shown = [s for _, s in R.rendered_strings(s60)]
    joined = " ".join(shown)
    assert set(s60["strings"].values()) == {"In 2015", "excess over 86,400 s, milliseconds", "0", "1", "2", "3", "about 1.3 ms",
                                            "zoomed: only the excess is plotted, the whole day is 86,400 s", "2015",
                                            "source: measured record of Earth's rotation, Delta T series; full reference in the description"}
    for gone in ("1820", "since", "not exactly", "about 2 ms", "century"):
        assert gone not in joined
    nums = set(re.findall(r"\d[\d,.]*\d|\d", joined))
    assert nums == {"86,400", "0", "1", "2", "3", "1.3", "2015"}
    assert not re.search(r"NASA|NOAA|USNO|IERS|Naval|Observatory", joined)


def test_60_one_bar_drawn_to_scale_from_zero(s60):
    ch = s60["chart"]
    assert ch["axis_min"] == 0 and ch["axis_max"] == 3 and [b["value"] for b in ch["bars"]] == [1.3]
    prims, _ = _prims(s60, 205)
    bars = [p for p in prims if p.get("name") == "bar"]
    assert len(bars) == 1
    (x0, y0), (x1, y1) = bars[0]["pts"]
    assert y0 == RO.Y60_0
    assert (RO.Y60_0 - y1) / (RO.Y60_0 - RO.Y60_3) == pytest.approx(1.3 / 3, abs=1e-6)
    names = {p.get("name") for p in prims}
    assert not names & {"timeline", "timeline-start", "mark-2015", "mark-1820", "since-bar"}


def test_60_cues_land_on_their_words(s60):
    c = {x["action"]: x["t"] * R.FPS for x in s60["cues"]}
    assert c["mark"] == pytest.approx(8.4, abs=0.1) and c["bar_label"] == pytest.approx(75.6, abs=0.1)
    assert c["note_pulse"] == pytest.approx(140.9, abs=0.1)
    assert "retime_log" not in s60
    rows = {r["element"]: r for r in R.cue_table(s60)}
    assert rows["year"]["first_shown_frame"] <= 9
    assert rows["bar"]["first_shown_frame"] >= 43                       # the bar starts on `average`
    grow = next(x for x in s60["cues"] if x["action"] == "bar_grow")
    assert (grow["t"] + grow["dur"]) * R.FPS <= c["bar_label"]          # and is whole before the figure is spoken
    assert rows["bar_label"]["first_shown_frame"] <= 76 <= rows["bar_label"]["whole_from_frame"] + 1


def test_60_source_line_is_whole_from_the_frame_the_label_is_whole_to_the_last_frame(s60):
    rows = {r["element"]: r for r in R.cue_table(s60)}
    assert rows["source"]["whole_from_frame"] == rows["bar_label"]["whole_from_frame"]
    for i in range(rows["source"]["whole_from_frame"], 206):
        src = [p for p in _prims(s60, i)[0] if p.get("key") == "source"]
        assert len(src) == 2 and all(p["alpha"] == 1.0 and p["role"] == "credit" and p.get("hud") for p in src)
    assert " ".join(p["shown"] for p in src) == s60["strings"]["source"]


def test_60_figure_in_the_note_turns_amber_on_its_word(s60):
    def colour(i):
        return next(p["colour"] for p in _prims(s60, i)[0] if p.get("shown") == "86,400 s")
    assert colour(138).upper() == RO.INK.upper() and colour(160).upper() == RO.AMBER.upper()


def test_38_only_the_core_state_differs_from_the_accepted_scene(s38):
    for i in (0, 30, 60, 90, 130):
        new_p, new_s = _prims(s38, i)
        old_p, old_s = R2.scene_38(s38, i / R.FPS)
        assert new_p == old_p
        assert new_s == {"fill": 1.0, "flow": 1.0, "t": old_s["t"]}


def test_38_strings_cue_words_and_camera_are_the_accepted_ones(s38):
    acc = json.loads((HERE / "shots/shot-38.json").read_text(encoding="utf-8"))
    assert s38["strings"] == acc["strings"] and s38["plan_text"] == acc["plan_text"] and s38["finish"] == acc["finish"]
    assert [(c["action"], c["anchor"]) for c in s38["cues"]] == [(c["action"], c["anchor"]) for c in acc["cues"]]
    assert s38["case_tag"] == "Today"


def test_60_no_corner_tag_that_means_the_present(s60):
    assert s60["case_tag"] == s60["strings"]["case_tag"] == "In 2015"
    for i in range(206):
        shown = " ".join(p["shown"] for p in _prims(s60, i)[0] if p["k"] == "text").lower()
        assert not any(w in shown.split() for w in ("today", "now", "present", "currently"))


def test_60_the_tag_exception_is_one_string_for_one_shot(s60):
    bad = copy.deepcopy(s60)
    bad["case_tag"] = bad["strings"]["case_tag"] = "Nowadays"
    bad["plan_text"][0] = "Nowadays"
    with pytest.raises(Exception):
        R.validate6(bad)
    other = copy.deepcopy(R.load(38))
    other["case_tag"] = other["strings"]["case_tag"] = "In 2015"
    other["plan_text"][0] = "In 2015"
    with pytest.raises(Exception):
        R.validate6(other)


def test_60_the_year_stands_under_the_bar_for_as_long_as_the_bar_is_on_screen(s60):
    bx, bw = RO.BAR60
    seen_bar = False
    for i in range(206):
        prims, _ = _prims(s60, i)
        bar = [p for p in prims if p.get("name") == "bar"]
        if bar:
            seen_bar = True
            year = next(p for p in prims if p.get("key") == "year")
            assert year["alpha"] == 1.0 and year["shown"] == "2015"
            assert year["xy"][0] == bx + bw / 2 and 0 < year["xy"][1] - RO.Y60_0 < 90      # centred under the bar's foot
    assert seen_bar


def test_60_length_and_spoken_cues_come_from_the_timing_file(s60):
    """A timing file with a longer shot 60 gives a longer clip and the same words: nothing in the spec or the scene fixes 206.
    The lane's pacing rule then refuses the long still tail, and the second beat is what fills it."""
    t = copy.deepcopy(R.timing6())
    row = next(r for r in t["shots"] if r["shot"] == 60)
    row["frames"] += 120
    plan = json.loads(R.spec_path6(60).read_text(encoding="utf-8"))
    longer = R.RT.retime(plan, t, "0" * 64, "a longer timing")
    assert longer["frames"] == 326 and longer["duration"] == pytest.approx(326 / 24, abs=1e-3)
    assert [c["t"] for c in longer["cues"]] == [c["t"] for c in s60["cues"]]
    with pytest.raises(Exception, match="pacing"):
        R.validate6(longer)
    plan["strings"]["later"] = "some later years: slightly shorter"
    plan["plan_text"].append(plan["strings"]["later"])
    plan["cues"].append({"t": 9.0, "anchor": "t", "action": "note", "text": "later", "args": {"range_ms": [-0.25, -0.005]}})
    longer = R.validate6(R.RT.retime(plan, t, "0" * 64, "a longer timing"))
    with R.v6():
        assert P.framing_problems(longer, 325 / 24) == []


def test_60_second_beat_is_off_unless_the_spec_asks_and_then_draws_a_band_to_scale_under_zero(s60):
    names = {p.get("name") for p in _prims(s60, 205)[0]}
    assert not names & {"later-band", "zero-row"} and "later" not in s60["strings"]
    v = copy.deepcopy(s60)
    v["strings"]["later"] = "some later years: slightly shorter"
    v["plan_text"].append(v["strings"]["later"])
    v["cues"].append({"t": 6.2, "anchor": "t", "action": "note", "text": "later", "args": {"range_ms": [-0.25, -0.005]}})
    R.validate6(v)
    prims, _ = _prims(v, 205)
    band = next(p for p in prims if p.get("name") == "later-band")
    (_, y_a), (_, y_b) = band["pts"]
    px = (RO.Y60_0 - RO.Y60_3) / 3
    assert y_a == pytest.approx(RO.Y60_0 + 0.005 * px) and y_b == pytest.approx(RO.Y60_0 + 0.25 * px) and y_b > y_a >= RO.Y60_0
    assert [p["shown"] for p in prims if p.get("key") == "later"] == ["some later years:", "slightly shorter"]
    with R.v6():
        for i in range(140, 206):
            assert P.framing_problems(v, i / R.FPS) == []


def test_60_revision_a_is_kept_as_built():
    a = R.spec_path6(60, "shot-60.json")
    assert hashlib.sha256(a.read_bytes()).hexdigest() == "fea0350eb8980e0733bfd3705cc59ebed32c8f452f185b1c2cf932f051443e58"
    assert R.revision_of(60, "shot-60.json") == "shot-60-v6r1" and R.load(60, "shot-60.json")["case_tag"] == "Today"


def test_the_accepted_specs_and_scenes_are_as_they_were():
    with R.v6():
        assert RO.SCENES[60] is R.scene_60 and RO.SCENES[38] is R.scene_38
    assert RO.SCENES[60] is RO.scene_60 and RO.SCENES[38] is R2.scene_38
    for n, h in ACCEPTED.items():
        assert hashlib.sha256((HERE / f"shots/shot-{n:02d}.json").read_bytes()).hexdigest() == h
    assert not list((HERE / "shots").glob("*v6*"))
