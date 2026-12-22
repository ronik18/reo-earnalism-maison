"""Shot 60 for timing v7 (revision shot-60-v7r1, the owner's longer line of 22 December 2026): the first beat is revision B's; the
second beat names the years 2020 to 2025 and hangs one bar per year under the zero row, drawn to the same scale as the 2015 bar from
the annual means of ledger row F-44; 2020 is not drawn as an amount; nothing says or suggests `today`, `now` or `ever since 2015`;
the cues stand on the recogniser's word starts; no stretch without a change reaches 6 s; the timing v6 revisions and the accepted
spec are as they were."""
import copy
import hashlib
import json
import re
from pathlib import Path

import pytest

import rev7 as R
import rev6 as R6
import pictures as P
import rollout as RO
import retime as RT
import spec as S

HERE = Path(__file__).resolve().parents[1]
ROOT = RT.ROOT
KEPT = {"shots-v6/shot-60-r2.json": "0063968a4dd71fb549a1603866cd876b11b39324844351e0a202c6d8d2988a61", "shots-v6/shot-60.json": "fea0350eb8980e0733bfd3705cc59ebed32c8f452f185b1c2cf932f051443e58",
        "shots/shot-60.json": "3ed6754b223c17fea6d194f145c81520401a0212e28e840b89bc0adf96220afe"}
F44 = [("2020", -0.005), ("2021", -0.18), ("2022", -0.25), ("2023", -0.08), ("2024", -0.10), ("2025", -0.08)]
SOURCE = "source: measured record of Earth's rotation, Delta T series; full reference in the description"
START = 11653                       # the shot's first frame in timing v7
BRIEF_FRAMES = {"2015": 10, "1.3": 73, "86,400": 134, "but": 200, "slightly": 269}       # the brief's recogniser column
HEARD_TOKEN = {"2015": "twenty", "average": "average", "1.3": "one", "86,400": "eighty", "but": "but", "slightly": "slightly"}
MIN_480 = 3.0                       # px of a 480 px wide picture: the least depth and width of a later bar that is drawn


@pytest.fixture(scope="module")
def spec():
    return R.load(60)


@pytest.fixture(scope="module")
def frames(spec):
    with R.v7():
        return [P.scene(spec, i / R.FPS)[0] for i in range(int(spec["frames"]))]


@pytest.fixture(scope="module")
def table(spec):
    return {r["element"]: r for r in R.cue_table(spec)}


def test_the_spec_is_valid_and_timed_to_v7(spec):
    assert spec["frames"] == 306 and spec["duration"] == 12.75 and spec["timing_sha256"] == R.TIMING7_SHA256
    row = next(r for r in R.timing7()["shots"] if r["shot"] == 60)
    assert (row["start_frame"], row["end_frame"], row["frames"]) == (START, 11959, 306)
    assert R.retimed(60) == json.loads(R.spec_path7(60).read_text(encoding="utf-8"))
    assert R.check(spec) == []


def test_strings_are_exactly_these_and_carry_no_other_figure(spec):
    shown = [s for _, s in R.rendered_strings(spec)]
    joined = " ".join(shown)
    assert set(spec["strings"].values()) == {"In 2015", "excess over 86,400 s, milliseconds", "0", "1", "2", "3", "about 1.3 ms",
                                             "zoomed: only the excess is plotted, the whole day is 86,400 s", "2015", "2020 to 2025",
                                             "slightly shorter", SOURCE}
    assert spec["strings"]["source"] == SOURCE
    assert set(re.findall(r"\d[\d,.]*\d|\d", joined)) == {"86,400", "0", "1", "2", "3", "1.3", "2015", "2020", "2025"}
    assert not re.search(r"NASA|NOAA|USNO|IERS|Naval|Observatory", joined)
    for gone in ("1820", "not exactly", "about 2 ms", "century", "magnified", "x10"):
        assert gone not in joined


def test_no_word_on_any_frame_means_the_present_or_ever_since(spec, frames):
    assert spec["case_tag"] == spec["strings"]["case_tag"] == "In 2015"
    for prims in frames:
        words = re.findall(r"[a-z]+", " ".join(p["shown"] for p in prims if p["k"] == "text" and p["alpha"] > 0).lower())
        assert not {"today", "now", "present", "currently", "since", "still", "ever", "nowadays"} & set(words)


def test_the_spoken_cues_stand_on_the_recognisers_word_starts(spec):
    heard = dict(json.loads(R.HEARD.read_text(encoding="utf-8"))["recognisers"]["word_starts_in_master_s"]["p12"])
    got = {c["anchor"]: c["args"]["heard_s"] for c in spec["cues"] if (c.get("args") or {}).get("heard_s") is not None}
    assert set(got) == set(HEARD_TOKEN) == {c["anchor"] for c in spec["cues"] if c["anchor"] != "t"}
    for anchor, s in got.items():
        assert s == heard[HEARD_TOKEN[anchor]]
    for anchor, f in BRIEF_FRAMES.items():
        assert round(got[anchor] * 24) - START == f
    by = {c["anchor"]: c for c in spec["cues"]}
    for anchor in ("2015", "average", "1.3", "86,400", "but"):                 # on the heard start, to the timing file's 4 decimals
        assert abs(by[anchor]["t"] - (got[anchor] - START / 24)) < 1e-4
    # the last cue shows text: the lane's reading-time rule holds it 2.2 s before the cut, earlier than its word, and says so
    assert by["slightly"]["t"] == 10.55 < got["slightly"] - START / 24
    assert spec["retime_log"] == ["cue 6 (note) moved from 11.1983 to 10.55: a fact must be fully visible for 1.5 s before the end (earlier than its word)"]


def test_a_heard_start_must_be_one_word_of_the_shot_and_near_the_timing_files(spec):
    bad = copy.deepcopy(spec)
    bad["cues"][5]["anchor"] = "than"                                          # two words of the shot
    with pytest.raises(SystemExit):
        R.heard_timing(bad, R.timing7())
    bad = copy.deepcopy(spec)
    bad["cues"][5]["args"]["heard_s"] += 0.4                                    # over 0.25 s from the timing file's start of the word
    with pytest.raises(SystemExit):
        R.heard_timing(bad, R.timing7())
    t = R.heard_timing(spec, R.timing7())
    base = R.timing7()
    assert sum(a != b for a, b in zip(t["words"]["start_s"], base["words"]["start_s"])) == 6 and t["shots"] == base["shots"]


def test_the_cue_frames_of_both_beats(table):
    assert table["year"]["whole_from_frame"] <= BRIEF_FRAMES["2015"] + 6
    assert table["bar"]["whole_from_frame"] < BRIEF_FRAMES["1.3"] <= table["bar_label"]["whole_from_frame"] <= BRIEF_FRAMES["1.3"] + 6
    assert table["source"]["whole_from_frame"] == table["bar_label"]["whole_from_frame"]
    # on `but` (frame 200): the row runs on and the years are named
    assert BRIEF_FRAMES["but"] - 4 <= table["zero-row"]["first_shown_frame"] <= BRIEF_FRAMES["but"]
    assert BRIEF_FRAMES["but"] - 4 <= table["later_years"]["first_shown_frame"] <= BRIEF_FRAMES["but"]
    assert table["later_years"]["whole_from_frame"] <= BRIEF_FRAMES["but"] + 6
    # for `slightly` (frame 269): nothing of the values before `averaged` is heard, the bars whole before the word, the label readable
    assert 250 <= table["later_label"]["first_shown_frame"] and 250 <= table["later-bar"]["first_shown_frame"]
    assert table["later-bar"]["whole_from_frame"] <= BRIEF_FRAMES["slightly"]
    assert table["later_label"]["whole_frames_to_the_cut"] >= 36 and table["later-bar"]["whole_frames_to_the_cut"] >= 36
    assert table["later_years"]["whole_frames_to_the_cut"] >= 36


def test_the_later_values_are_the_ledgers_and_the_ledger_has_them(spec):
    assert R.later_values(spec) == F44
    ledger = (ROOT / "docs/media-studio/flagship/earth-stops/sources.md").read_text(encoding="utf-8")
    line = next(ln for ln in ledger.splitlines() if ln.startswith("A2.22"))
    assert ", ".join(f"{v:.3f}" if abs(v) < 0.01 else f"{v:.2f}" for _, v in F44) in line
    assert "| F-44 |" in ledger and R.later_cue(spec, 1)["args"]["data_row"] == "F-44, A2.22"


def test_the_later_bars_are_drawn_to_the_same_scale_as_the_2015_bar(spec, frames):
    last = frames[-1]
    bar = next(p for p in last if p.get("name") == "bar")
    (x0, y0), (x1, y1) = bar["pts"]
    px = (y0 - y1) / 1.3                                                       # the 2015 bar's own px per ms, as drawn
    assert abs(px - R.px_per_ms(spec)) < 1e-9 and abs(px - 490 / 3) < 1e-9
    drawn = {p["pts"][0][0]: p for p in last if p.get("name") == "later-bar"}
    for b in R.later_bars(spec):
        if b["drawn"]:
            (ax, ay), (bx, by) = drawn[b["x"]]["pts"]
            assert ay == RO.Y60_0 and ax == bx == b["x"]
            assert abs((by - ay) - (-b["ms"]) * px) < 1e-6 and by > ay           # hangs under the row, to scale: no magnification
            assert drawn[b["x"]]["colour"] == RO.DATA != RO.AMBER and drawn[b["x"]]["width"] == R.LATER_W
    assert max(p["pts"][1][1] - p["pts"][0][1] for p in drawn.values()) < 0.26 * px
    assert bar["colour"] == RO.AMBER


def test_2020_is_never_drawn_as_an_amount(spec, frames):
    b20 = R.later_bars(spec)[0]
    assert b20["year"] == "2020" and not b20["drawn"] and b20["depth_px"] < R.ROW_W          # 0.8 px against the row's own 2.2 px stroke
    assert [b["drawn"] for b in R.later_bars(spec)] == [False, True, True, True, True, True]
    for prims in frames:
        assert not [p for p in prims if p.get("name") == "later-bar" and p["pts"][0][0] == b20["x"]]
        assert len([p for p in prims if p.get("name") == "later-bar"]) in (0, 5)
    ticks = [p for p in frames[-1] if p.get("name") == "year-tick"]
    assert sorted(p["pts"][0][0] for p in ticks) == [b["x"] for b in R.later_bars(spec)]      # six years, six ticks, 2020's among them
    assert all(p["pts"][0][1] < p["pts"][1][1] == RO.Y60_0 for p in ticks)                    # standing on the row, not under it


def test_the_later_group_is_apart_from_the_2015_bar_and_nothing_joins_them_but_the_zero_row(spec, frames):
    bx, bw = RO.BAR60
    bars = R.later_bars(spec)
    assert bars[0]["x"] - R.LATER_W / 2 - (bx + bw) >= 200                     # empty row where 2016 to 2019 would stand: nothing is drawn for them
    for prims in frames:
        for p in prims:
            if p.get("name") in ("zero-row", "zero-row-years"):
                assert all(y == RO.Y60_0 for _, y in p["pts"])
            if p.get("name") in ("later-bar", "year-tick"):
                assert p["pts"][0][0] >= bars[0]["x"]
    # the labels stand right of the bars and right of where the source line ends, under the zoom note
    src1 = SOURCE[:SOURCE.index("; ") + 1]
    assert R.LATER_LAB_X >= R6.SRC_X + P._advance(src1, "credit") + 24
    assert R.LATER_LAB_X >= bars[-1]["x"] + R.LATER_W / 2 + R.ROW_PAD + 12
    note_last = R6.NOTE_XY[1] + 156 + R6.NOTE_GAP
    assert R.YEARS_Y - note_last >= 100 and R.SHORTER_Y > R.YEARS_Y


def test_the_year_2015_stands_under_its_bar_for_as_long_as_the_bar_is_on_screen(frames):
    bx, bw = RO.BAR60
    n = 0
    for prims in frames:
        if [p for p in prims if p.get("name") == "bar"]:
            n += 1
            year = next(p for p in prims if p.get("key") == "year")
            assert year["alpha"] == 1.0 and year["shown"] == "2015" and year["xy"][0] == bx + bw / 2
    assert n > 250 and [p for p in frames[-1] if p.get("name") == "bar"]


def test_no_stretch_without_a_change_reaches_six_seconds_and_the_second_beat_is_what_keeps_it_so(spec):
    st = R.still_stretches(spec)
    assert st["by_counted_cues_s"] == round(S.max_gap(spec), 4) < 3.0
    assert st["longest_s"] < 3.0 and st["longest_frames"] == st["to_frame"] - st["from_frame"] + 1
    assert all(b - a + 1 <= st["longest_frames"] for a, b in st["still_runs"])
    without = copy.deepcopy(spec)
    without["cues"] = [c for c in without["cues"] if c["action"] != "note"]
    for k in ("later_years", "later_label"):
        del without["strings"][k]
    without["plan_text"] = [s for s in without["plan_text"] if s not in ("2020 to 2025", "slightly shorter")]
    assert abs(S.max_gap(without) - (12.75 - 5.5983)) < 1e-6                   # 7.15 s from `86,400` to the cut
    assert any(m.startswith("pacing:") for m in S.problems(without))


def test_the_later_bars_hold_at_480_px_wide(spec):
    for b in R.later_bars(spec):
        if b["drawn"]:
            assert b["depth_px"] * 480 / R.W >= MIN_480 and R.LATER_W * 480 / R.W >= MIN_480
    assert R.later_bars(spec)[0]["depth_px"] * 480 / R.W < 0.25               # 2020 at that size: a fifth of a pixel, nothing to show


def test_the_tag_is_one_declared_exception(spec):
    bad = copy.deepcopy(spec)
    bad["case_tag"] = bad["strings"]["case_tag"] = "Today in 2015"
    bad["plan_text"][0] = "Today in 2015"
    with pytest.raises(Exception):
        R6.validate6(bad)
    assert spec["case_tag"] in R6.TAG_EXCEPTIONS[60] and spec["case_tag"] not in S.CASE_TAGS


def test_the_kept_revisions_and_the_accepted_spec_and_scene_are_as_they_were():
    for rel, h in KEPT.items():
        assert hashlib.sha256((HERE / rel).read_bytes()).hexdigest() == h
    with R.v7():
        assert RO.SCENES[60] is R.scene_60
    assert RO.SCENES[60] is RO.scene_60
    with R6.v6():
        assert RO.SCENES[60] is R6.scene_60
    assert R6.load(60)["frames"] == 206 and "later_years" not in R6.load(60)["strings"]
