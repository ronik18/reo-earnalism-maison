"""Episodic films, Task 4: the episode partition, the cue list in the contract's shape, its validator and the
bundle's episodes pair. Code only: nothing here calls a provider or the network."""
import copy
import hashlib
import json
import os
import subprocess
from pathlib import Path
from unittest import mock

import pytest

from eav import cli, episodes, film, film_bundle, shotplan
from eav.record import Record

REPO = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
CASES = json.loads((REPO / "contracts" / "film-episodes.cases.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((REPO / "contracts" / "film-episodes.example.json").read_text(encoding="utf-8"))
UNIT = "5e1f15b0-91a7-4c2e-8d3b-000000000001"
HEAD, TAIL = film.TITLE_S, film.CREDITS_S + film.END_CARD_S


def scenes_of(seconds, act=None, prefix="s", peak_ok=True):
    acts = act if isinstance(act, list) else [act] * len(seconds)
    return [{"scene_id": f"{prefix}{i + 1:03d}", "seconds": float(sec), "act": a, "peak_ok": peak_ok}
            for i, (sec, a) in enumerate(zip(seconds, acts))]


def lengths(parts):
    return [p["seconds"] for p in parts]


def check_partition(scenes, parts, head=HEAD, tail=TAIL):
    """Whole scenes, in order, once each; every episode inside the hard bounds on the film timeline."""
    flat = [s for p in parts for s in p["scenes"]]
    assert flat == [s["scene_id"] for s in scenes]
    assert [p["n"] for p in parts] == list(range(1, len(parts) + 1))
    by = {s["scene_id"]: s["seconds"] for s in scenes}
    for k, p in enumerate(parts):
        want = sum(by[s] for s in p["scenes"]) + (head if k == 0 else 0) + (tail if k == len(parts) - 1 else 0)
        assert p["seconds"] == pytest.approx(want)
        assert episodes.HARD_S[0] <= p["seconds"] <= episodes.HARD_S[1]


# ------------------------------------------------------------------------------------------- partition
def test_constants_are_the_contract_values():
    assert episodes.TARGET_S == (180.0, 300.0) and episodes.HARD_S == (150.0, 360.0)
    assert episodes.CENTER_S == 240.0
    assert episodes.SCHEMA == "earnalism.audiovisual-film-episodes.v1"


def test_partition_selfish_giant_three_episodes():
    sc = scenes_of([67.0] * 12)                 # 13.4 min of narration, no acts
    parts = episodes.partition(sc, HEAD, TAIL)
    check_partition(sc, parts)
    assert len(parts) == 3 and {p["act"] for p in parts} == {None}


def test_partition_thakurda_two_acts_seven_episodes():
    sc = scenes_of([60.0] * 13, act=1) + scenes_of([60.4] * 15, act=2, prefix="t")   # 13.0 + 15.1 min
    parts = episodes.partition(sc, HEAD, TAIL)
    check_partition(sc, parts)
    assert len(parts) == 7
    assert [p["act"] for p in parts].count(1) == 3 and [p["act"] for p in parts].count(2) == 4
    acts = {s["scene_id"]: s["act"] for s in sc}
    for p in parts:                              # a long act's heading is always an episode boundary
        assert len({acts[s] for s in p["scenes"]}) == 1


def test_partition_picks_the_count_that_minimises_distance_from_240():
    sc = scenes_of([60.0] * 20)                  # 1200 s + 12 = 1212 s: five episodes of about 242 s
    parts = episodes.partition(sc, HEAD, TAIL)
    assert len(parts) == 5
    assert sum((p["seconds"] - 240) ** 2 for p in parts) <= 5 * 60 ** 2


def test_short_act_merges_once():
    # act 2 is 100 s (under 150 s): no episode of its own, so one episode crosses exactly one heading
    sc = scenes_of([100.0] * 7, act=1) + scenes_of([100.0], act=2, prefix="b") + scenes_of([100.0] * 7, act=3, prefix="c")
    parts = episodes.partition(sc, HEAD, TAIL)
    check_partition(sc, parts)
    acts = {s["scene_id"]: s["act"] for s in sc}
    for p in parts:
        seen = [acts[s] for s in p["scenes"]]
        assert sum(1 for a, b in zip(seen, seen[1:]) if a != b) <= 1, "an episode crossed two headings"
    assert not any({acts[s] for s in p["scenes"]} == {2} for p in parts)      # the short act never stands alone
    crossing = [p for p in parts if len({acts[s] for s in p["scenes"]}) > 1]
    assert len(crossing) == 1                                                 # merged into one neighbour, once
    assert any(acts[s] == 2 for p in crossing for s in p["scenes"])


def test_short_last_act_merges_backwards():
    sc = scenes_of([100.0] * 8, act=1) + scenes_of([90.0], act=2, prefix="b")   # the last act is 90 + 8 s
    parts = episodes.partition(sc, HEAD, TAIL)
    check_partition(sc, parts)
    assert parts[-1]["scenes"][-1] == "b001" and len(parts[-1]["scenes"]) > 1


def test_an_episode_never_crosses_two_headings():
    # three short acts that together make one 282 s episode: that episode would cross two headings, so it is refused
    sc = scenes_of([120.0], act=1) + scenes_of([30.0], act=2, prefix="b") + scenes_of([120.0], act=3, prefix="c")
    with pytest.raises(ValueError, match="150"):
        episodes.partition(sc, HEAD, TAIL)


def test_long_acts_never_merge():
    sc = scenes_of([100.0] * 6, act=1) + scenes_of([100.0] * 6, act=2, prefix="b")
    parts = episodes.partition(sc, HEAD, TAIL)
    for p in parts:
        assert not ({"s006", "b001"} <= set(p["scenes"]))      # the heading between two long acts always splits


def test_prefers_ends_on_peak_scenes():
    sc = scenes_of([30.0] * 16)                  # 480 s + 12 s: two episodes, cut after scene 8 (244 s | 248 s)
    flat = episodes.partition(sc, HEAD, TAIL)
    assert len(flat) == 2 and len(flat[0]["scenes"]) == 8
    cut = flat[0]["scenes"][-1]
    moved = [dict(s, peak_ok=(s["scene_id"] != cut)) for s in sc]
    again = episodes.partition(moved, HEAD, TAIL)
    assert again[0]["scenes"][-1] != cut, "the episode still ends on a scene whose peak cannot close it"
    check_partition(moved, again)
    assert abs(len(again[0]["scenes"]) - 8) == 1     # one scene away: the preference never overrides the bounds


def test_peak_preference_never_breaks_the_hard_bounds():
    sc = [dict(s, peak_ok=False) for s in scenes_of([67.0] * 12)]       # no scene can close an episode at all
    check_partition(sc, episodes.partition(sc, HEAD, TAIL))


def test_head_and_tail_count_on_film_timeline():
    # The same three scenes: with no credits counted the whole film after the first scene is one 358 s episode, which
    # the 5 s credits and 3 s END card push to 366 s; counted, it is re-partitioned.
    sc = scenes_of([99.0, 113.0, 142.0])
    raw = episodes.partition(sc, HEAD, 0.0)
    assert lengths(raw) == [358.0]
    parts = episodes.partition(sc, HEAD, TAIL)
    check_partition(sc, parts)
    assert lengths(parts) == [216.0, 150.0]                    # 99 + 113 + 4 | 142 + 8


def test_head_counts_for_episode_one():
    with pytest.raises(ValueError):
        episodes.partition(scenes_of([357.0, 200.0]), HEAD, TAIL)       # 357 + 4 s title card is over 360 s
    parts = episodes.partition(scenes_of([356.0, 200.0]), HEAD, TAIL)   # 360.0 is inside the (inclusive) bound
    assert lengths(parts) == [360.0, 208.0]


def test_tail_counts_for_the_last_episode_at_the_bound():
    assert lengths(episodes.partition(scenes_of([236.0, 352.0]), HEAD, TAIL)) == [240.0, 360.0]
    with pytest.raises(ValueError):
        episodes.partition(scenes_of([236.0, 353.0]), HEAD, TAIL)       # 353 raw, 361 with credits and END


def test_infeasible_raises_value_error():
    with pytest.raises(ValueError, match="150"):
        episodes.partition(scenes_of([400.0]), HEAD, TAIL)           # one scene longer than any episode
    with pytest.raises(ValueError):
        episodes.partition(scenes_of([100.0]), HEAD, TAIL)           # the whole film is shorter than 150 s
    with pytest.raises(ValueError):
        episodes.partition(scenes_of([355.0]), HEAD, TAIL)           # 355 + 4 + 8 > 360
    with pytest.raises(ValueError):                                  # two long acts leave a 100 s act with no neighbour
        episodes.partition(scenes_of([100.0], act=1) + scenes_of([400.0], act=2, prefix="b"), HEAD, TAIL)


def test_partition_is_deterministic_and_does_not_mutate():
    sc = scenes_of([67.0] * 12)
    before = copy.deepcopy(sc)
    assert episodes.partition(sc, HEAD, TAIL) == episodes.partition(sc, HEAD, TAIL)
    assert sc == before


# ------------------------------------------------------------------------------------------- plan_film
def _title(tmp_path, specs, heading="প্রথম পরিচ্ছেদ।"):
    """specs: [(seconds, [lines])]; timing files of scene-timing, one shot plan with a peak for the last scene."""
    root = tmp_path / "t"
    fdir = root / "film" / "film-01"
    (fdir / "shots").mkdir(parents=True)
    scs = []
    for i, (sec, lines) in enumerate(specs, 1):
        sid = f"f01s{i:03d}"
        scs.append({"scene_id": sid, "text": "\n\n".join(lines), "seconds": sec})
        (fdir / "shots" / f"{sid}.timing.json").write_text(json.dumps({"length_s": sec, "timing": []}), encoding="utf-8")
    plan = {"language": "bn", "plan": {"series": False, "films": [{"unit_ids": [UNIT], "scenes": scs}]}}
    (root / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    return root, fdir


def test_plan_film_writes_the_plan_with_acts_from_headings(tmp_path):
    body = "ভোর হইল, পাখি ডাকিল।"
    specs = [(100.04, ["প্রথম পরিচ্ছেদ।", body])] + [(100.04, [body])] * 6 \
        + [(100.04, ["দ্বিতীয় পরিচ্ছেদ।", body])] + [(100.04, [body])] * 6
    root, fdir = _title(tmp_path, specs)
    plan = episodes.plan_film(root, 1)
    on_disk = json.loads((fdir / "episodes.plan.json").read_text(encoding="utf-8"))
    assert on_disk == plan
    assert plan["schema"] == "eav.episodes-plan/1" and plan["film"] == 1
    assert plan["head_s"] == film.TITLE_S and plan["tail_s"] == film.CREDITS_S + film.END_CARD_S
    assert plan["acts"] == [{"n": 1, "title": "প্রথম পরিচ্ছেদ", "scene": "f01s001"},
                            {"n": 2, "title": "দ্বিতীয় পরিচ্ছেদ", "scene": "f01s008"}]
    assert [e["act"] for e in plan["episodes"]][0] == 1 and plan["episodes"][-1]["act"] == 2
    ids = [s for e in plan["episodes"] for s in e["scenes"]]
    assert ids == [f"f01s{i:03d}" for i in range(1, 15)]
    ends = {e["scenes"][-1] for e in plan["episodes"]}
    assert {sid for sid, v in plan["scenes"].items() if v["episode_end"]} == ends
    assert plan["scenes"]["f01s001"]["episode"] == 1
    for e in plan["episodes"]:
        assert e["seconds"] >= 150 and {"n", "act", "scenes", "seconds"} == set(e)
    assert "f01s008" in plan["episodes"][[e["scenes"][0] for e in plan["episodes"]].index("f01s008")]["scenes"]  # act 2 opens one


def test_plan_film_seconds_are_frame_aligned(tmp_path):
    specs = [(67.013, ["a b c."])] * 12
    root, _ = _title(tmp_path, specs)
    plan = episodes.plan_film(root, 1)
    frames = film.scene_frames([67.013] * 12)
    total = sum(frames) / film.SHOT_FPS
    assert sum(e["seconds"] for e in plan["episodes"]) == pytest.approx(total + HEAD + TAIL, abs=0.01)


def test_plan_film_title_without_headings_has_no_acts(tmp_path):
    root, _ = _title(tmp_path, [(67.0, ["Every afternoon the children played."])] * 12)
    plan = episodes.plan_film(root, 1)
    assert plan["acts"] == [] and {e["act"] for e in plan["episodes"]} == {None}
    assert len(plan["episodes"]) == 3


def test_plan_film_names_scenes_without_timing(tmp_path):
    root, fdir = _title(tmp_path, [(67.0, ["a."])] * 12)
    (fdir / "shots" / "f01s004.timing.json").unlink()
    with pytest.raises(ValueError, match="f01s004.*scene-timing"):
        episodes.plan_film(root, 1)


def test_plan_film_refuses_a_heading_inside_a_scene(tmp_path):
    specs = [(67.0, ["a b c."])] * 5 + [(67.0, ["ভোর হইল।", "দ্বিতীয় পরিচ্ছেদ।", "পাখি ডাকিল।"])] + [(67.0, ["a."])] * 6
    root, _ = _title(tmp_path, specs)
    with pytest.raises(ValueError, match="f01s006.*heading"):
        episodes.plan_film(root, 1)


def test_plan_film_reads_the_peak_of_an_existing_shot_plan(tmp_path):
    root, fdir = _title(tmp_path, [(67.0, ["a."])] * 12)
    for sid, at in (("f01s004", 50.0), ("f01s005", 20.0)):      # 75 % and 30 % of 67 s
        (fdir / "shots" / f"{sid}.json").write_text(json.dumps({"seconds": 67.0, "peak": {"shot": 1, "at": at}}))
    plan = episodes.plan_film(root, 1)
    ends = {e["scenes"][-1] for e in plan["episodes"][:-1]}
    assert "f01s005" not in ends


def test_plan_film_is_read_by_a_later_run(tmp_path):
    root, fdir = _title(tmp_path, [(67.0, ["a."])] * 12)
    assert episodes.read_plan(fdir) is None
    plan = episodes.plan_film(root, 1)
    assert episodes.read_plan(fdir) == plan


# ------------------------------------------------------------------------------------------- the cue list
def _golden_plan(doc):
    """A plan whose episodes start where the golden document's do (the title card is 4 s)."""
    eps, starts, scene_ids = [], [], []
    for e in doc["episodes"]:
        a, b = f"e{e['n']}a", f"e{e['n']}b"
        eps.append({"n": e["n"], "act": e["act"], "scenes": [a, b], "seconds": (e["end_ms"] - e["start_ms"]) / 1000})
        mid = (e["start_ms"] + (e["end_ms"] - e["start_ms"]) // 2) / 1000
        first = 0.0 if e["start_ms"] == 0 else e["start_ms"] / 1000 - 4.0
        starts += [first, mid - 4.0]
        scene_ids += [a, b]
    acts = []
    for a in doc["acts"]:
        k = next(e for e in doc["episodes"] if e["start_ms"] == a["start_ms"])
        acts.append({"n": a["n"], "title": a["title"], "scene": f"e{k['n']}a"})
    return {"schema": "eav.episodes-plan/1", "film": 1, "head_s": 4.0, "tail_s": 8.0, "episodes": eps,
            "acts": acts, "scenes": {}}, starts


@pytest.mark.parametrize("case", ["valid_three_episodes_no_acts", "valid_two_acts_golden"])
def test_cue_list_reproduces_the_golden_documents(case):
    doc = next(c["doc"] for c in CASES if c["case"] == case)
    plan, starts = _golden_plan(doc)
    got = episodes.cue_list(plan, starts, doc["duration_ms"], doc["unit_id"], doc["mp4_sha256"],
                            {e["n"]: e["title"] for e in doc["episodes"]},
                            episodes.acts_for(plan, starts),
                            {e["n"]: (e["recap"]["start_ms"], e["recap"]["end_ms"]) for e in doc["episodes"] if e["recap"]})
    assert got == doc
    assert episodes.validate(got) == []


def test_cue_list_matches_the_contract_example_file():
    plan, starts = _golden_plan(EXAMPLE)
    got = episodes.cue_list(plan, starts, EXAMPLE["duration_ms"], EXAMPLE["unit_id"], EXAMPLE["mp4_sha256"],
                            {e["n"]: e["title"] for e in EXAMPLE["episodes"]}, [],
                            {e["n"]: (e["recap"]["start_ms"], e["recap"]["end_ms"]) for e in EXAMPLE["episodes"] if e["recap"]})
    assert got == EXAMPLE


def test_cue_list_episode_one_starts_at_zero_and_never_has_a_recap():
    plan, starts = _golden_plan(EXAMPLE)
    got = episodes.cue_list(plan, starts, EXAMPLE["duration_ms"], UNIT, "a" * 64, {}, [], {1: (1000, 12000)})
    assert got["episodes"][0]["start_ms"] == 0 and got["episodes"][0]["recap"] is None
    assert got["episodes"][1]["recap"] is None            # no recap given for it
    assert [e["title"] for e in got["episodes"]] == ["Episode 1", "Episode 2", "Episode 3"]   # draft placeholders


def test_cue_list_start_is_the_title_card_plus_the_frame_aligned_scene_start():
    plan = {"schema": "eav.episodes-plan/1", "film": 1, "head_s": 4.0, "tail_s": 8.0, "acts": [], "scenes": {},
            "episodes": [{"n": 1, "act": None, "scenes": ["a", "b"], "seconds": 0},
                         {"n": 2, "act": None, "scenes": ["c"], "seconds": 0}]}
    got = episodes.cue_list(plan, [0.0, 100.0, 258.8333333], 500000, UNIT, "b" * 64, {1: "x", 2: "y"}, [], {})
    assert [(e["start_ms"], e["end_ms"]) for e in got["episodes"]] == [(0, 262833), (262833, 500000)]


def test_acts_start_where_their_first_scene_does_and_act_one_at_zero():
    plan = {"head_s": 4.0, "episodes": [{"n": 1, "act": 1, "scenes": ["a", "b"]}, {"n": 2, "act": 2, "scenes": ["c"]}],
            "acts": [{"n": 1, "title": "প্রথম পরিচ্ছেদ", "scene": "b"}, {"n": 2, "title": "দ্বিতীয় পরিচ্ছেদ", "scene": "c"}]}
    # text before the first heading (scene a) belongs to act 1, which therefore starts at the title card
    assert episodes.acts_for(plan, [0.0, 70.0, 258.8333]) == [
        {"n": 1, "title": "প্রথম পরিচ্ছেদ", "start_ms": 0}, {"n": 2, "title": "দ্বিতীয় পরিচ্ছেদ", "start_ms": 262833}]


@pytest.mark.parametrize("case", CASES, ids=[c["case"] for c in CASES])
def test_cue_list_passes_every_contract_case(case):
    """validate() returns exactly each case's rule code (and nothing for a valid case), E-SHAPE included."""
    assert episodes.validate(case["doc"]) == ([case["rule"]] if case["rule"] else [])


def test_cue_list_cases_cover_the_seven_rule_codes():
    assert {c["rule"] for c in CASES} >= {"E-NUMBERING", "E-CONTIGUOUS", "E-LENGTH", "E-ACTS", "E-RECAP", "E-TITLE",
                                          "E-SHAPE"}


def test_validate_survives_non_documents():
    for junk in (None, [], "x", 3, {}):
        assert episodes.validate(junk) == ["E-SHAPE"]


def test_validate_counts_code_points_not_bytes():
    doc = copy.deepcopy(EXAMPLE)
    doc["episodes"][0]["title"] = "অ" * 60            # 60 code points, 180 UTF-8 bytes
    assert episodes.validate(doc) == []
    doc["episodes"][0]["title"] = "অ" * 61
    assert episodes.validate(doc) == ["E-TITLE"]


def test_validate_reports_every_broken_rule_in_rule_order():
    doc = copy.deepcopy(EXAMPLE)
    doc["episodes"][1]["n"] = 5                         # E-NUMBERING
    doc["episodes"][2]["end_ms"] = 900000               # E-CONTIGUOUS (last end != duration)
    doc["episodes"][0]["title"] = " lead"               # E-TITLE
    assert episodes.validate(doc) == ["E-NUMBERING", "E-CONTIGUOUS", "E-TITLE"]


def test_validate_shape_wins_over_the_cross_field_rules():
    doc = copy.deepcopy(EXAMPLE)
    doc["episodes"][1]["n"] = 5
    doc["extra"] = 1
    assert episodes.validate(doc) == ["E-SHAPE"]


def test_validate_booleans_are_not_integers():
    doc = copy.deepcopy(EXAMPLE)
    doc["duration_ms"] = True
    assert episodes.validate(doc) == ["E-SHAPE"]


# ------------------------------------------------------------------------------------------- recaps
def test_snap_recaps_end_on_the_clause_after_the_peak_and_stay_inside_10_to_15_s():
    # episode 1 is 0-260 s; its last peak lands at 200.0 s; clauses every 6 s
    clauses = [(i * 6000, i * 6000 + 5400) for i in range(60)]
    got = episodes.snap_recaps([(0, 260000), (260000, 520000)], [200000, None], clauses)
    s, e = got[2]
    assert 10000 <= e - s <= 15000 and s <= 200000 <= e
    assert (s, e) in {(a[0], b[1]) for a in clauses for b in clauses}      # both ends are clause edges
    assert e == min(c[1] for c in clauses if c[1] >= 200000)               # ends on the clause that carries the peak
    assert 1 not in got                                                    # episode 1 never has one


def test_snap_recaps_skips_an_episode_whose_previous_has_no_peak_or_no_fitting_clauses():
    clauses = [(i * 30000, i * 30000 + 29000) for i in range(20)]           # clauses all longer than 15 s
    assert episodes.snap_recaps([(0, 260000), (260000, 520000)], [200000, None], clauses) == {}
    assert episodes.snap_recaps([(0, 260000), (260000, 520000)], [None, None],
                                [(i * 6000, i * 6000 + 5400) for i in range(60)]) == {}


def test_snap_recaps_span_must_cover_the_peak():
    # the clause that carries the peak is 20 s long: no 10-15 s span between clause edges ends after it and still
    # starts at or before the peak, so there is no recap rather than one that misses the turn
    clauses = [(185000, 195000), (195000, 215000), (215000, 221000), (221000, 227000), (227000, 233000)]
    assert episodes.snap_recaps([(0, 260000), (260000, 520000)], [200000, None], clauses) == {}


def test_snap_recaps_never_leaves_the_previous_episode():
    clauses = [(i * 6000, i * 6000 + 5400) for i in range(120)]
    got = episodes.snap_recaps([(0, 260000), (260000, 520000), (520000, 700000)], [255000, 515000, None], clauses)
    for n, (s, e) in got.items():
        prev = [(0, 260000), (260000, 520000)][n - 2]
        assert prev[0] <= s and e <= prev[1]


# ------------------------------------------------------------------------------------------- the bundle pair
def _long_mp4(path, seconds=320):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=black:s=64x64:d={seconds}:r=2",
                    "-f", "lavfi", "-i", f"sine=frequency=220:d={seconds}:sample_rate=8000", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "16k", "-movflags", "+faststart", str(path)], check=True)


@pytest.fixture(scope="module")
def mp4(tmp_path_factory):
    p = tmp_path_factory.mktemp("epfilm") / "film.mp4"
    _long_mp4(p)
    return p


SRT = "1\n00:00:00,000 --> 00:00:01,500\nHello there.\n"


def _doc(mp4, titles=("the garden gate", "the long winter"), unit=UNIT, recap=(148000, 160000)):
    ms = round(float(film_bundle.probe(mp4)["format"]["duration"]) * 1000)
    return {"schema": episodes.SCHEMA, "unit_id": unit, "mp4_sha256": hashlib.sha256(mp4.read_bytes()).hexdigest(),
            "duration_ms": ms, "acts": [],
            "episodes": [{"n": 1, "act": None, "title": titles[0], "start_ms": 0, "end_ms": 160000, "recap": None},
                         {"n": 2, "act": None, "title": titles[1], "start_ms": 160000, "end_ms": ms,
                          "recap": {"start_ms": recap[0], "end_ms": recap[1]}}]}


def _put(tmp_path, doc, name="film.episodes.json"):
    p = tmp_path / name
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def test_bundle_pair_and_hash(tmp_path, mp4):
    doc = _doc(mp4)
    src = _put(tmp_path, doc)
    srt = tmp_path / "f.srt"
    srt.write_text(SRT, encoding="utf-8")
    out = tmp_path / "b"
    manifest = film_bundle.build(mp4, srt, UNIT, out, episodes=src)
    (u,) = manifest["units"]
    assert u["episodes"] == "film.episodes.json"
    assert u["episodes_sha256"] == hashlib.sha256((out / "film.episodes.json").read_bytes()).hexdigest()
    assert json.loads((out / "film.episodes.json").read_text(encoding="utf-8")) == doc
    assert json.loads((out / "film.json").read_text())["units"][0]["episodes_sha256"] == u["episodes_sha256"]
    assert u["mp4_sha256"] == doc["mp4_sha256"] and u["duration_ms"] == doc["duration_ms"]


def test_bundle_without_episodes_has_no_pair(tmp_path, mp4):
    srt = tmp_path / "f.srt"
    srt.write_text(SRT, encoding="utf-8")
    (u,) = film_bundle.build(mp4, srt, UNIT, tmp_path / "b")["units"]
    assert "episodes" not in u and "episodes_sha256" not in u
    assert not (tmp_path / "b" / "film.episodes.json").exists()


def _build(tmp_path, mp4, doc, unit=UNIT):
    srt = tmp_path / "f.srt"
    srt.write_text(SRT, encoding="utf-8")
    return film_bundle.build(mp4, srt, unit, tmp_path / "b", episodes=_put(tmp_path, doc))


def test_bundle_refuses_end_ms_not_duration(tmp_path, mp4):
    doc = _doc(mp4)
    doc["duration_ms"] += 40                           # the document's own duration is consistent with its last end...
    doc["episodes"][-1]["end_ms"] += 40                # ...but is not the measured film
    with pytest.raises(ValueError, match="duration"):
        _build(tmp_path, mp4, doc)
    assert not (tmp_path / "b").exists() or not any((tmp_path / "b").iterdir())


def test_bundle_refuses_a_list_for_another_mp4(tmp_path, mp4):
    doc = _doc(mp4)
    doc["mp4_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="sha256"):
        _build(tmp_path, mp4, doc)


def test_bundle_refuses_a_list_that_breaks_the_contract(tmp_path, mp4):
    doc = _doc(mp4)
    doc["episodes"][0]["end_ms"] = 100000              # a gap and a 100 s episode
    with pytest.raises(ValueError, match="E-CONTIGUOUS"):
        _build(tmp_path, mp4, doc)


@pytest.mark.parametrize("titles", [("Episode 1", "the long winter"), ("the garden gate", "episode 2"),
                                    ("Episode 1 · the garden gate", "the long winter")])
def test_bundle_refuses_placeholder_names(tmp_path, mp4, titles):
    with pytest.raises(ValueError, match="placeholder"):
        _build(tmp_path, mp4, _doc(mp4, titles=titles))


def test_bundle_refuses_another_units_list_and_binds_the_nil_placeholder(tmp_path, mp4):
    other = "7a4c0d11-3b2e-4f6a-9c8d-000000000002"
    with pytest.raises(ValueError, match="unit"):
        _build(tmp_path, mp4, _doc(mp4, unit=other))
    manifest = _build(tmp_path, mp4, _doc(mp4, unit=episodes.NIL_UNIT))   # film --shots could not know the unit
    bound = json.loads((tmp_path / "b" / "film.episodes.json").read_text(encoding="utf-8"))
    assert bound["unit_id"] == UNIT and episodes.validate(bound) == []
    assert manifest["units"][0]["episodes_sha256"] == hashlib.sha256((tmp_path / "b" / "film.episodes.json").read_bytes()).hexdigest()


def test_bundle_keeps_bengali_names_whole(tmp_path, mp4):
    name = "নয়নজোড়ের জমিদারের এককালে বাবু বলিয়া বিশেষ বিখ্যাত ছিলেন"
    _build(tmp_path, mp4, _doc(mp4, titles=(name, "the long winter")))
    assert json.loads((tmp_path / "b" / "film.episodes.json").read_text(encoding="utf-8"))["episodes"][0]["title"] == name


# ------------------------------------------------------------------------------------------- CLI: episodes --plan
def _cli_title(tmp_path, specs, **kw):
    from tests.test_cli import SOURCE, run
    src = tmp_path / "src.json"
    src.write_text(json.dumps(SOURCE), encoding="utf-8")
    root = tmp_path / "t"
    assert run("init", "--pipeline", "legacy", src, "--root", root)[0] == 0
    root2, _ = _title(tmp_path / "x", specs, **kw)
    (root / "plan.json").write_text((root2 / "plan.json").read_text(encoding="utf-8"), encoding="utf-8")
    (root / "film").mkdir(exist_ok=True)
    import shutil
    shutil.copytree(root2 / "film", root / "film", dirs_exist_ok=True)
    return root, run


def test_episodes_plan_command_writes_the_plan_and_records_it(tmp_path):
    root, run = _cli_title(tmp_path, [(67.0, ["a b c."])] * 12)
    code, out = run("episodes", "--root", root, "--film", 1, "--plan")
    assert code == 0, out
    path = root / "film" / "film-01" / "episodes.plan.json"
    assert json.loads(path.read_text(encoding="utf-8"))["schema"] == "eav.episodes-plan/1"
    assert "3 episodes" in out and "Next:" in out
    arts = [a for a in Record.load(root).data["artifacts"] if a["kind"] == "episodes_plan"]
    assert arts and arts[-1]["meta"]["target"] == "film-01"


def test_episodes_plan_command_says_what_to_fix_when_infeasible(tmp_path):
    root, run = _cli_title(tmp_path, [(400.0, ["a."])])
    code, out = run("episodes", "--root", root, "--film", 1, "--plan")
    assert code == 2 and "150" in out and "re-scene" in out.lower()
    assert not (root / "film" / "film-01" / "episodes.plan.json").exists()


def test_episodes_command_needs_a_mode(tmp_path):
    root, run = _cli_title(tmp_path, [(67.0, ["a."])] * 12)
    code, out = run("episodes", "--root", root, "--film", 1)
    assert code == 2


# ------------------------------------------------------------------------------------------- plan-shots advice
def _advice_title(tmp_path, at=9.0, first_cut=None):
    from tests.test_shotplan import _title, FIX
    root, run = _title(tmp_path)
    fdir = root / "film" / "film-01"
    plan = {"schema": "eav.episodes-plan/1", "film": 1, "head_s": 4.0, "tail_s": 8.0, "acts": [],
            "episodes": [{"n": 1, "act": None, "scenes": ["f01s014"], "seconds": 200.0}],
            "scenes": {"f01s014": {"episode": 1, "episode_end": True}}}
    (fdir / "episodes.plan.json").write_text(json.dumps(plan), encoding="utf-8")
    return root, run


def test_plan_shots_prints_e1_e3_advice_never_refuses(tmp_path):
    root, run = _advice_title(tmp_path)
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014")
    assert code == 0, out
    assert "E1:" in out and "E3:" in out
    assert "advice only" in out


def test_plan_shots_advice_measures_the_hook_and_the_peak(tmp_path):
    from tests.test_shotplan import FIX
    root, run = _advice_title(tmp_path)
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014")
    sp = json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    lines = [ln for ln in out.splitlines() if ln.startswith(("E1:", "E3:"))]
    first_voice = FIX["timing"][0]["start"]
    assert any(f"{first_voice:.2f} s" in ln for ln in lines)
    pk = sp["peak"]["at"] / sp["seconds"]
    assert any(f"{pk:.0%}" in ln for ln in lines)


def test_plan_shots_advice_never_fails_a_plan_that_misses_e1_and_e3(tmp_path):
    root, run = _advice_title(tmp_path)
    f = root / "film" / "film-01" / "shots" / "f01s014.input.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["peak"]["at"] = 37.0                             # 71 % of 51.9 s, inside shot 9: R3 holds, E3's band is missed
    f.write_text(json.dumps(d), encoding="utf-8")
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
                    "--reviewer", "rev")
    assert code == 0, out
    assert "E3:" in out and "71%" in out and "outside 75-85 %" in out


def test_plan_shots_prints_no_advice_without_an_episode_plan(tmp_path):
    from tests.test_shotplan import _title
    root, run = _title(tmp_path)
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014")
    assert code == 0 and "E1:" not in out and "E3:" not in out


def test_plan_shots_advice_for_a_middle_scene_prints_nothing(tmp_path):
    root, run = _advice_title(tmp_path)
    p = root / "film" / "film-01" / "episodes.plan.json"
    d = json.loads(p.read_text())
    d["episodes"][0]["scenes"] = ["f01s013", "f01s014", "f01s015"]
    d["scenes"] = {"f01s013": {"episode": 1, "episode_end": False}, "f01s014": {"episode": 1, "episode_end": False},
                   "f01s015": {"episode": 1, "episode_end": True}}
    p.write_text(json.dumps(d))
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014")
    assert code == 0 and "E1:" not in out and "E3:" not in out


def test_advice_for_a_first_scene_measures_from_the_marker():
    sp = {"seconds": 40.0, "shots": [{"n": 1, "start": 0.0, "end": 4.0}, {"n": 2, "start": 4.0, "end": 12.0}],
          "peak": {"shot": 2, "at": 31.0}}
    lines = shotplan.episode_advice(sp, [{"start": 0.85, "end": 3.0}], first=True, last=False)
    assert len(lines) == 1 and lines[0].startswith("E1:")
    assert "0.85 s" in lines[0] and "2 shot" in lines[0] and "first cut at 4.0 s" in lines[0]
    late = shotplan.episode_advice({**sp, "shots": [{"n": 1, "start": 0.0, "end": 8.0}]}, [{"start": 2.6, "end": 3.0}],
                                   first=True, last=False)
    assert "over 2 s" in late[0] and "over 5 s" in late[0]
    last = shotplan.episode_advice(sp, [], first=False, last=True)
    assert len(last) == 1 and last[0].startswith("E3:") and "78%" in last[0] and "within 75-85 %" in last[0]
    both = shotplan.episode_advice(sp, [{"start": 0.85, "end": 3.0}], first=True, last=True)
    assert [x[:2] for x in both] == ["E1", "E3"]
    assert shotplan.episode_advice(sp, [], first=False, last=False) == []


# ------------------------------------------------------------------------------------------- film --shots writer
def _fake_scenes(n=2):
    return [(f"f01s{i:03d}", {"seconds": 160.0, "peak": {"shot": 1, "at": 120.0}}, None) for i in range(1, n + 1)]


def _writer_title(tmp_path, mp4, with_plan=True, scene_ids=("f01s001", "f01s002")):
    root = tmp_path / "w"
    rec = Record.create(root, "t", {"language": "en"})
    fdir = root / "film" / "film-01"
    fdir.mkdir(parents=True)
    plan = {"language": "en", "plan": {"series": False, "films": [{"unit_ids": [UNIT], "scenes": [
        {"scene_id": s, "text": "x"} for s in scene_ids]}]}}
    (root / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    if with_plan:
        ep = {"schema": "eav.episodes-plan/1", "film": 1, "head_s": 4.0, "tail_s": 8.0, "acts": [],
              "episodes": [{"n": 1, "act": None, "scenes": [scene_ids[0]], "seconds": 164.0},
                           {"n": 2, "act": None, "scenes": [scene_ids[1]], "seconds": 168.0}],
              "scenes": {scene_ids[0]: {"episode": 1, "episode_end": True}, scene_ids[1]: {"episode": 2, "episode_end": True}}}
        (fdir / "episodes.plan.json").write_text(json.dumps(ep), encoding="utf-8")
    out = fdir / "film-01.mp4"
    out.write_bytes(mp4.read_bytes())
    return rec, fdir, out


def _timing():
    """Clause timing on the film's scene timeline (no title card): 6 s clauses over two 160 s scenes."""
    return [{"unit_key": f"c{i}", "start": i * 6.0, "end": i * 6.0 + 5.4} for i in range(53)]


def test_writer_writes_the_cue_list_names_recaps_and_the_record_artifact(tmp_path, mp4):
    rec, fdir, out = _writer_title(tmp_path, mp4)
    (fdir / "episode-names.json").write_text(json.dumps({"1": "the garden gate", "2": "the long winter"}))
    status = cli._write_film_episodes(rec, "film-01", 1, fdir, out, _fake_scenes(), [0.0, 160.0], _timing())
    assert status == "written"
    doc = json.loads((fdir / "film.episodes.json").read_text(encoding="utf-8"))
    assert episodes.validate(doc) == []
    assert doc["unit_id"] == UNIT and doc["mp4_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
    assert [e["title"] for e in doc["episodes"]] == ["the garden gate", "the long winter"]
    assert doc["episodes"][0]["start_ms"] == 0 and doc["episodes"][1]["start_ms"] == 164000
    r = doc["episodes"][1]["recap"]                       # inside episode 1, around its peak at 4 + 120 s
    assert r and 10000 <= r["end_ms"] - r["start_ms"] <= 15000 and r["start_ms"] <= 124000 <= r["end_ms"]
    art = [a for a in Record.load(rec.root).data["artifacts"] if a["kind"] == "film_episodes"][-1]
    assert art["meta"]["target"] == "film-01" and art["sha256"] == hashlib.sha256((fdir / "film.episodes.json").read_bytes()).hexdigest()


def test_writer_without_a_plan_writes_nothing(tmp_path, mp4):
    rec, fdir, out = _writer_title(tmp_path, mp4, with_plan=False)
    assert cli._write_film_episodes(rec, "film-01", 1, fdir, out, _fake_scenes(), [0.0, 160.0], _timing()) == "no plan"
    assert not (fdir / "film.episodes.json").exists()


def test_writer_without_names_writes_placeholders_that_the_bundle_refuses(tmp_path, mp4):
    rec, fdir, out = _writer_title(tmp_path, mp4)
    assert cli._write_film_episodes(rec, "film-01", 1, fdir, out, _fake_scenes(), [0.0, 160.0], _timing()) == "written"
    doc = json.loads((fdir / "film.episodes.json").read_text(encoding="utf-8"))
    assert [e["title"] for e in doc["episodes"]] == ["Episode 1", "Episode 2"]
    assert episodes.placeholder_titles(doc) == [1, 2]


def test_writer_refuses_a_plan_for_other_scenes_and_removes_the_stale_list(tmp_path, mp4):
    rec, fdir, out = _writer_title(tmp_path, mp4)
    (fdir / "film.episodes.json").write_text("{}")
    scenes = [("zzz001", *_fake_scenes()[0][1:]), ("zzz002", *_fake_scenes()[1][1:])]
    status = cli._write_film_episodes(rec, "film-01", 1, fdir, out, scenes, [0.0, 160.0], _timing())
    assert status.startswith("not written") and "episodes --root" in status and "--plan" in status
    assert not (fdir / "film.episodes.json").exists()


def test_writer_does_not_write_a_list_that_breaks_the_contract(tmp_path, mp4):
    rec, fdir, out = _writer_title(tmp_path, mp4)
    status = cli._write_film_episodes(rec, "film-01", 1, fdir, out, _fake_scenes(), [0.0, 100.0], _timing())
    assert status.startswith("not written") and "E-LENGTH" in status          # 104 s and 220 s
    assert not (fdir / "film.episodes.json").exists()


def test_writer_bad_names_file_is_a_stop_not_a_guess(tmp_path, mp4):
    rec, fdir, out = _writer_title(tmp_path, mp4)
    (fdir / "episode-names.json").write_text("not json")
    status = cli._write_film_episodes(rec, "film-01", 1, fdir, out, _fake_scenes(), [0.0, 160.0], _timing())
    assert status.startswith("not written") and "episode-names.json" in status


def test_writer_multi_unit_film_leaves_the_unit_to_the_bundle(tmp_path, mp4):
    rec, fdir, out = _writer_title(tmp_path, mp4)
    p = json.loads((rec.root / "plan.json").read_text())
    p["plan"]["films"][0]["unit_ids"] = ["u-1", "u-2"]
    (rec.root / "plan.json").write_text(json.dumps(p))
    cli._write_film_episodes(rec, "film-01", 1, fdir, out, _fake_scenes(), [0.0, 160.0], _timing())
    assert json.loads((fdir / "film.episodes.json").read_text())["unit_id"] == episodes.NIL_UNIT


# ------------------------------------------------------------------------------------------- bundle-film command
def _bundle_root(tmp_path, mp4, names=True):
    from tests.test_film_bundle import SRT as SRT_
    rec, fdir, out = _writer_title(tmp_path, mp4)
    if names:
        (fdir / "episode-names.json").write_text(json.dumps({"1": "the garden gate", "2": "the long winter"}))
    (fdir / "film-01.srt").write_text(SRT_, encoding="utf-8")
    rec.add_artifact("subtitles", fdir / "film-01.srt", {"target": "film-01"})
    rec.add_artifact("film", out, {"target": "film-01"})
    rec.event("film", "assembled", {"target": "film-01"})
    assert cli._write_film_episodes(rec, "film-01", 1, fdir, out, _fake_scenes(), [0.0, 160.0], _timing()) == "written"
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    report = rec.root / "qc" / "report.json"
    report.parent.mkdir()
    report.write_text(json.dumps({"result": "pass", "items": {"film-01": {"sha256": sha, "checks": {"loudness": "pass"}}}}))
    rec.add_artifact("qc_report", report, {"failed": []})
    rec.event("qc", "pass", {"failed": []})
    return rec.root


def _drop_artifacts(root, kind):
    p = Path(root) / "record.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["artifacts"] = [a for a in d["artifacts"] if a["kind"] != kind]
    p.write_text(json.dumps(d), encoding="utf-8")


def test_bundle_film_command_carries_the_episodes_pair(tmp_path, mp4):
    from tests.test_cli import run
    root = _bundle_root(tmp_path, mp4)
    code, out = run("bundle-film", "--root", root, "--film", "film-01", "--unit-id", UNIT, "--out", tmp_path / "b")
    assert code == 0, out
    (u,) = json.loads((tmp_path / "b" / "film.json").read_text())["units"]
    assert u["episodes"] == "film.episodes.json" and len(u["episodes_sha256"]) == 64
    assert "2 episodes" in out


def test_bundle_film_command_refuses_placeholder_names(tmp_path, mp4):
    from tests.test_cli import run
    root = _bundle_root(tmp_path, mp4, names=False)
    code, out = run("bundle-film", "--root", root, "--film", "film-01", "--unit-id", UNIT, "--out", tmp_path / "b")
    assert code == 2 and "placeholder" in out and "episode-names.json" in out


def test_bundle_film_command_refuses_a_plan_whose_list_was_never_written(tmp_path, mp4):
    from tests.test_cli import run
    root = _bundle_root(tmp_path, mp4)
    _drop_artifacts(root, "film_episodes")
    code, out = run("bundle-film", "--root", root, "--film", "film-01", "--unit-id", UNIT, "--out", tmp_path / "b")
    assert code == 2 and "film --shots" in out


def test_bundle_film_command_refuses_an_edited_list(tmp_path, mp4):
    from tests.test_cli import run
    root = _bundle_root(tmp_path, mp4)
    p = root / "film" / "film-01" / "film.episodes.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["episodes"][0]["title"] = "edited by hand"
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    code, out = run("bundle-film", "--root", root, "--film", "film-01", "--unit-id", UNIT, "--out", tmp_path / "b")
    assert code == 2 and "changed" in out


def test_bundle_film_command_without_a_plan_is_the_old_bundle(tmp_path, mp4):
    from tests.test_cli import run
    root = _bundle_root(tmp_path, mp4)
    (root / "film" / "film-01" / "episodes.plan.json").unlink()
    _drop_artifacts(root, "film_episodes")
    code, out = run("bundle-film", "--root", root, "--film", "film-01", "--unit-id", UNIT, "--out", tmp_path / "b")
    assert code == 0, out
    assert "episodes" not in json.loads((tmp_path / "b" / "film.json").read_text())["units"][0]


# ------------------------------------------------------------------------------------------- Task 7: the episode score
def _ep_in(groups=(("s1",),), lens=None, peaks=None, hook=True, onset=0.85, cuts=(0.0, 4.0, 9.0), review=True,
           peak_total=90.0, credits=True):
    """(plan, cut_meta, shot_scores, reviews, timing) of a film of episodes made of `groups` of scenes of 228 s (or
    `lens`); `peaks` {scene: (shot, at)}; every shot scores 90 and carries `hook`."""
    lens = lens or {sid: 228.0 for g in groups for sid in g}
    eps = []
    for k, g in enumerate(groups, 1):
        secs = sum(lens[s] for s in g) + (HEAD if k == 1 else 0) + (TAIL if k == len(groups) else 0)
        eps.append({"n": k, "act": None, "scenes": list(g), "seconds": secs})
    where = {sid: {"episode": e["n"], "episode_end": sid == e["scenes"][-1]} for e in eps for sid in e["scenes"]}
    plan = {"schema": episodes.PLAN_SCHEMA, "film": 1, "head_s": HEAD, "tail_s": TAIL, "acts": [], "episodes": eps,
            "scenes": where}
    peaks = peaks or {}
    scenes = {}
    for sid, ln in lens.items():
        shots = [{"n": i + 1, "start": c, "end": cuts[i + 1] if i + 1 < len(cuts) else ln} for i, c in enumerate(cuts)]
        pk = peaks.get(sid)
        scenes[sid] = {"seconds": ln, "shots": shots, "peak": {"shot": pk[0], "at": pk[1]} if pk else None}
    scores = {f"{sid}-{n}": {"total": 90.0, "hook": hook} for sid in lens for n in range(1, len(cuts) + 1)}
    for sid, pk in peaks.items():
        scores[f"{sid}-{pk[0]}"]["total"] = peak_total
    timing = {sid: [{"start": onset, "end": onset + 5.0}] for sid in lens}
    rv = {e["n"]: {"no_shot_after_peak_resolves_turn": review, "ends_on_last_line": review} for e in eps}
    return plan, {"scenes": scenes, "ends_with_credits": credits}, scores, {"episodes": rv}, timing


def _pts(doc, check, n=1):
    return doc["episodes"][n - 1][check]["points"]


def test_gate_and_weights_are_the_design_values():
    assert episodes.GATE == 80
    assert episodes.WEIGHTS == {"E1": 25, "E2": 25, "E3": 30, "E4": 20}


def test_e1_scores_onset_cuts_and_hook():
    assert _pts(episodes.score(*_ep_in()), "E1") == 25
    assert _pts(episodes.score(*_ep_in(onset=2.0)), "E1") == 25          # within 2 s
    assert _pts(episodes.score(*_ep_in(onset=2.01)), "E1") == 20
    assert _pts(episodes.score(*_ep_in(cuts=(0.0, 10.0))), "E1") == 15   # one shot in the first 10 s
    assert _pts(episodes.score(*_ep_in(cuts=(0.0, 9.99))), "E1") == 25
    assert _pts(episodes.score(*_ep_in(hook=False)), "E1") == 15
    assert _pts(episodes.score(*_ep_in(onset=3.0, cuts=(0.0,), hook=False)), "E1") == 0


def test_e1_episode_one_is_counted_after_the_title_card():
    # the title card is HEAD seconds before scene one: the 2 s are measured from the marker (the scene start)
    doc = episodes.score(*_ep_in(onset=1.5))
    assert _pts(doc, "E1") == 25 and HEAD + 1.5 > 2.0


def test_e1_looks_at_the_first_scene_of_each_episode():
    inp = _ep_in(groups=(("s1", "s2"), ("s3",)))
    plan, cut, scores, rv, timing = inp
    timing["s2"] = [{"start": 9.0, "end": 12.0}]          # a late voice in an episode's SECOND scene counts for nothing
    timing["s3"] = [{"start": 9.0, "end": 12.0}]
    doc = episodes.score(plan, cut, scores, rv, timing)
    assert _pts(doc, "E1", 1) == 25 and _pts(doc, "E1", 2) == 20


@pytest.mark.parametrize("frac,pts", [(0.30, 0.0), (0.425, 7.5), (0.55, 15.0), (0.70, 15.0), (0.90, 15.0),
                                      (0.95, 7.5), (0.10, 0.0)])
def test_e2_placement_curve_points(frac, pts):
    at = frac * 240.0 - HEAD            # one episode of 240 s on the film timeline: title card, one scene, tail
    plan, cut, scores, rv, timing = _ep_in(lens={"s1": 228.0}, peaks={"s1": (3, min(max(at, 0.0), 228.0))})
    doc = episodes.score(plan, cut, scores, rv, timing)
    assert doc["episodes"][0]["E2"]["checks"]["placement"]["points"] == pytest.approx(pts, abs=1e-6)


def test_e2_placement_ends_of_the_curve():
    ramp = lambda f: episodes._ramp(f, *episodes.PLACE_ZERO[:1], *episodes.PLACE_FULL, episodes.PLACE_ZERO[1], 15.0)  # noqa: E731
    assert (ramp(1.0), ramp(1.2), ramp(0.30), ramp(0.0)) == (0.0, 0.0, 0.0, 0.0) and ramp(0.99) > 0


def test_e2_strength_bands():
    for total, pts in ((100.0, 10), (85.0, 10), (84.99, 5), (75.0, 5), (74.99, 0), (0.0, 0)):
        doc = episodes.score(*_ep_in(peaks={"s1": (3, 150.0)}, peak_total=total))
        assert doc["episodes"][0]["E2"]["checks"]["strength"]["points"] == pts, total


def test_e2_main_peak_is_the_latest_peak_in_the_episode_and_a_missing_one_scores_zero():
    plan, cut, scores, rv, timing = _ep_in(groups=(("s1", "s2"),), lens={"s1": 100.0, "s2": 100.0},
                                           peaks={"s1": (3, 5.0), "s2": (3, 90.0)})
    scores["s1-3"]["total"] = 0.0                       # the early peak is weak, the latest one strong
    doc = episodes.score(plan, cut, scores, rv, timing)
    assert doc["episodes"][0]["E2"]["checks"]["strength"]["points"] == 10
    cut["scenes"]["s1"]["peak"] = cut["scenes"]["s2"]["peak"] = None
    gone = episodes.score(plan, cut, scores, rv, timing)
    assert _pts(gone, "E2") == 0 and gone["episodes"][0]["findings"]


def test_e3_full_marks_for_an_ending_turn():
    plan, cut, scores, rv, timing = _ep_in(groups=(("s1",), ("s2",)), lens={"s1": 160.0, "s2": 160.0},
                                           peaks={"s1": (3, 128.0), "s2": (3, 128.0)})   # 80 % of each scene
    doc = episodes.score(plan, cut, scores, rv, timing)
    assert doc["episodes"][0]["E3"]["points"] == 30
    assert {k: v["points"] for k, v in doc["episodes"][0]["E3"]["checks"].items()} == {
        "episode_end": 10, "peak_band": 10, "no_resolution_after_peak": 10}



def test_e3_peak_70_74_keeps_r3_scores_zero():
    for pct in (0.70, 0.72, 0.74):
        assert shotplan.PEAK_LO - 1e-9 <= pct <= shotplan.PEAK_HI + 1e-9        # R3 (70-85 %) still holds
        plan, cut, scores, rv, timing = _ep_in(groups=(("s1",), ("s2",)), lens={"s1": 160.0, "s2": 160.0},
                                               peaks={"s1": (3, 160.0 * pct)})
        doc = episodes.score(plan, cut, scores, rv, timing)
        checks = doc["episodes"][0]["E3"]["checks"]
        assert checks["peak_band"]["points"] == 0 and checks["episode_end"]["points"] == 10
        assert checks["no_resolution_after_peak"]["points"] == 10 and doc["episodes"][0]["E3"]["points"] == 20
    for pct in (0.75, 0.85):
        plan, cut, scores, rv, timing = _ep_in(groups=(("s1",), ("s2",)), lens={"s1": 160.0, "s2": 160.0},
                                               peaks={"s1": (3, 160.0 * pct)})
        assert episodes.score(plan, cut, scores, rv, timing)["episodes"][0]["E3"]["checks"]["peak_band"]["points"] == 10
    plan, cut, scores, rv, timing = _ep_in(groups=(("s1",), ("s2",)), lens={"s1": 160.0, "s2": 160.0},
                                           peaks={"s1": (3, 160.0 * 0.86)})
    assert episodes.score(plan, cut, scores, rv, timing)["episodes"][0]["E3"]["checks"]["peak_band"]["points"] == 0


def test_e3_review_that_a_shot_after_the_peak_resolves_the_turn_loses_its_points_and_none_is_not_a_pass():
    plan, cut, scores, rv, timing = _ep_in(groups=(("s1",), ("s2",)), lens={"s1": 160.0, "s2": 160.0},
                                           peaks={"s1": (3, 128.0)})
    rv["episodes"][1]["no_shot_after_peak_resolves_turn"] = False
    assert episodes.score(plan, cut, scores, rv, timing)["episodes"][0]["E3"]["points"] == 20
    assert episodes.score(plan, cut, scores, {}, timing)["episodes"][0]["E3"]["points"] == 20   # no review: 0, said so
    doc = episodes.score(plan, cut, scores, {}, timing)
    assert any("review" in f for f in doc["episodes"][0]["findings"])


@pytest.mark.parametrize("secs,pts", [(150.0, 0.0), (165.0, 10.0), (180.0, 20.0), (240.0, 20.0), (300.0, 20.0),
                                      (330.0, 10.0), (360.0, 0.0), (100.0, 0.0), (400.0, 0.0)])
def test_e4_curve(secs, pts):
    plan, cut, scores, rv, timing = _ep_in(lens={"s1": secs - HEAD - TAIL})
    assert _pts(episodes.score(plan, cut, scores, rv, timing), "E4") == pytest.approx(pts)


def test_last_episode_judged_on_ending():
    # the last episode's peak is nowhere near 75-85 %: only the ending counts, never the band
    plan, cut, scores, rv, timing = _ep_in(peaks={"s1": (3, 30.0)})
    e3 = episodes.score(plan, cut, scores, rv, timing)["episodes"][0]["E3"]
    assert e3["points"] == 30 and "peak_band" not in e3["checks"]
    assert set(e3["checks"]) == {"episode_end", "credits_and_end", "ends_on_last_line"}
    no_credits = episodes.score(*_ep_in(credits=False))["episodes"][0]["E3"]
    assert no_credits["checks"]["credits_and_end"]["points"] == 0 and no_credits["points"] == 20
    no_last_line = _ep_in()
    no_last_line[3]["episodes"][1]["ends_on_last_line"] = False
    assert episodes.score(*no_last_line)["episodes"][0]["E3"]["checks"]["ends_on_last_line"]["points"] == 0
    # a middle episode is not excused from the band
    mid = _ep_in(groups=(("s1",), ("s2",)), lens={"s1": 160.0, "s2": 160.0}, peaks={"s1": (3, 30.0)})
    assert "peak_band" in episodes.score(*mid)["episodes"][0]["E3"]["checks"]


def test_the_film_score_is_the_lowest_episode_and_the_gate_is_80():
    plan, cut, scores, rv, timing = _ep_in(groups=(("s1",), ("s2",)), lens={"s1": 160.0, "s2": 160.0},
                                           peaks={"s1": (3, 128.0), "s2": (3, 128.0)})
    good = episodes.score(plan, cut, scores, rv, timing)
    assert good["gate"] == 80 and good["score"] == min(e["total"] for e in good["episodes"])
    assert good["passed"] is (good["score"] >= 80)
    plan["episodes"][0]["seconds"] = 120.0                  # E4 -> 0 for episode 1 only
    bad = episodes.score(plan, cut, scores, rv, timing)
    assert bad["episodes"][0]["E4"]["points"] == 0
    assert bad["score"] == bad["episodes"][0]["total"] < good["score"]
    assert bad["worst_episode"] == 1
    edge = {**bad, "score": 80.0}
    assert episodes.passes(edge) and not episodes.passes({**bad, "score": 79.99})


def test_score_never_refuses_on_missing_inputs_and_says_what_is_missing():
    plan, *_ = _ep_in(groups=(("s1",), ("s2",)), lens={"s1": 160.0, "s2": 160.0})
    doc = episodes.score(plan, {"scenes": {}}, {}, {}, {})
    assert doc["score"] < 80 and not doc["passed"]
    assert all(e["findings"] for e in doc["episodes"])


def test_score_writes_the_report_when_asked(tmp_path):
    out = tmp_path / "quality" / "episodes-01.json"
    doc = episodes.score(*_ep_in(), out=out, bind={"mp4_sha256": "ab" * 32})
    on_disk = json.loads(out.read_text(encoding="utf-8"))
    assert on_disk == doc and on_disk["schema"] == episodes.SCORE_SCHEMA and on_disk["mp4_sha256"] == "ab" * 32


# ------------------------------------------------------------------------------------------- Task 7: the CLI
def _ep_title(tmp_path, specs=None, *, review=True, hook=True, peak_total=90.0, film_score=90.0, names=True):
    """A 12-scene title with its episode plan, shot plans, scene timing, the whole-film cut and its cue list, shot score
    files, root's episode review and a film score: everything `episodes --score` and `--approve` read."""
    from eav import adherence, shotscore
    root, run = _cli_title(tmp_path, specs or [(67.0, ["a b c."])] * 12)
    assert run("episodes", "--root", root, "--film", 1, "--plan")[0] == 0
    fdir = root / "film" / "film-01"
    plan = episodes.read_plan(fdir)
    sids = [s for e in plan["episodes"] for s in e["scenes"]]
    for sid in sids:
        (fdir / "shots" / f"{sid}.json").write_text(json.dumps({
            "seconds": 67.0, "shots": [{"n": 1, "start": 0.0, "end": 5.0}, {"n": 2, "start": 5.0, "end": 30.0},
                                       {"n": 3, "start": 30.0, "end": 67.0}], "peak": {"shot": 3, "at": 54.0}}))
        (fdir / "shots" / f"{sid}.timing.json").write_text(json.dumps(
            {"length_s": 67.0, "timing": [{"start": 0.85, "end": 6.0, "text": "a"}]}))
        shotscore.write_scene(root, sid, {f"{sid}-{n}": {"key": f"{sid}-{n}", "kind": "stills", "job_id": "j", "total":
                                                         peak_total if n == 3 else 90.0, "status": "pass", "verdict": "pass",
                                                         "hook": hook} for n in (1, 2, 3)}, 1)
    out = fdir / "film-01.mp4"
    out.write_bytes(b"the whole film")
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    rec = Record.load(root)
    rec.add_artifact("film", out, {"target": "film-01", "mode": "shots"})
    rec.event("film", "assembled", {"target": "film-01", "duration": 800.0, "mode": "shots"})
    frames = film.scene_frames([67.0] * 12)
    starts = [sum(frames[:k]) / film.SHOT_FPS for k in range(12)]
    dur = round((sum(frames) / film.SHOT_FPS + HEAD + TAIL) * 1000)
    nm = {e["n"]: f"part {e['n']}" for e in plan["episodes"]} if names else {}
    doc = episodes.cue_list(plan, starts, dur, UNIT, sha, nm, episodes.acts_for(plan, starts), {})
    cue = fdir / "film.episodes.json"
    cue.write_text(json.dumps(doc), encoding="utf-8")
    rec.add_artifact("film_episodes", cue, {"target": "film-01", "mp4_sha256": sha})
    if film_score is not None:
        rec.event("quality", "film_scored", {"target": "film-01", "score": film_score, "film_sha256": sha,
                                             "passed": film_score >= 80})
    if review:
        episodes.review_path(root, 1).parent.mkdir(parents=True, exist_ok=True)
        episodes.review_path(root, 1).write_text(json.dumps({
            "schema": episodes.REVIEW_SCHEMA, "reviewer": adherence.REVIEWER, "film": 1,
            "episodes": {str(e["n"]): {"no_shot_after_peak_resolves_turn": True, "ends_on_last_line": True}
                         for e in plan["episodes"]}}), encoding="utf-8")
    return {"root": root, "run": run, "fdir": fdir, "mp4": out, "cue": cue, "plan": plan, "sids": sids, "sha": sha}


def _approve(t, *extra, by="the owner", quote="I approve this film"):
    return t["run"]("episodes", "--root", t["root"], "--film", 1, "--approve", "--by", by, "--quote", quote, *extra)


def _scored(t):
    code, out = t["run"]("episodes", "--root", t["root"], "--film", 1, "--score")
    assert code == 0, out
    return json.loads(episodes.score_path(t["root"], 1).read_text(encoding="utf-8"))


def _events(root, result, stage="episodes"):
    return [e["detail"] for e in Record.load(root).data["events"] if e["stage"] == stage and e["result"] == result]


def test_episodes_score_command_writes_the_report_and_records_it(tmp_path):
    t = _ep_title(tmp_path)
    doc = _scored(t)
    assert doc["schema"] == episodes.SCORE_SCHEMA and doc["passed"] and doc["score"] >= 80
    assert len(doc["episodes"]) == len(t["plan"]["episodes"])
    assert doc["mp4_sha256"] == t["sha"]
    assert doc["episodes_sha256"] == hashlib.sha256(t["cue"].read_bytes()).hexdigest()
    ev = _events(t["root"], "scored")[-1]
    assert ev["target"] == "film-01" and ev["score"] == doc["score"] and ev["mp4_sha256"] == t["sha"]
    assert ev["json_sha256"] == hashlib.sha256(episodes.score_path(t["root"], 1).read_bytes()).hexdigest()


def test_episodes_score_without_the_cut_says_what_to_run_first(tmp_path):
    root, run = _cli_title(tmp_path, [(67.0, ["a b c."])] * 12)
    assert run("episodes", "--root", root, "--film", 1, "--plan")[0] == 0
    code, out = run("episodes", "--root", root, "--film", 1, "--score")
    assert code == 2 and "--shots" in out and "no whole-film cut" in out


def test_episodes_score_asks_root_for_the_turn_review_when_it_is_missing(tmp_path):
    t = _ep_title(tmp_path, review=False)
    doc = _scored(t)
    assert any("review" in f for e in doc["episodes"] for f in e["findings"])
    req = json.loads(episodes.request_path(t["root"], 1).read_text(encoding="utf-8"))
    assert [e["n"] for e in req["episodes"]] == [e["n"] for e in t["plan"]["episodes"]]
    assert req["review_path"] == str(episodes.review_path(t["root"], 1).relative_to(t["root"]))


def test_approve_binds_all_hashes_and_refuses_stale(tmp_path):
    t = _ep_title(tmp_path)
    _scored(t)
    root = t["root"]
    rec = Record.load(root)
    rec.event("film_estimate", "owner_decided", {"film": 1, "usd": 2.0, "cu": 3.0, "figure_usd": 2.5, "figure_cu": 3.75,
                                                 "reserve": {"share": 0.25, "cu": 0.75, "usd": 0.5},
                                                 "estimate_sha256": "e" * 64, "by": "o", "quote": "q"})
    code, out = _approve(t)
    assert code == 0, out
    (ev,) = _events(root, "owner_approved")
    assert ev["by"] == "the owner" and ev["quote"] == "I approve this film" and ev["target"] == "film-01"
    assert ev["mp4_sha256"] == t["sha"]
    assert ev["episodes_sha256"] == hashlib.sha256(t["cue"].read_bytes()).hexdigest()
    shots = hashlib.sha256()
    for sid in t["sids"]:
        shots.update(hashlib.sha256((root / "quality" / "shots" / f"{sid}.json").read_bytes()).hexdigest().encode())
    assert ev["shot_score_report_sha256"] == shots.hexdigest()
    assert ev["episode_score_sha256"] == hashlib.sha256(episodes.score_path(root, 1).read_bytes()).hexdigest()
    assert ev["spend"]["figure"]["figure_usd"] == 2.5 and ev["spend"]["figure"]["estimate_sha256"] == "e" * 64
    assert ev["spend"]["reserve"] == {"share": 0.25, "cu": 0.75, "usd": 0.5}
    assert ev["spend"]["used"]["cu"] == 0.0 and set(ev["spend"]["used"]) >= {"cu", "usd"}


@pytest.mark.parametrize("what", ["mp4", "cue", "shot_scores", "score_file", "review", "plan"])
def test_approve_refuses_a_stale_hash(tmp_path, what):
    t = _ep_title(tmp_path)
    _scored(t)
    root = t["root"]
    if what == "mp4":
        t["mp4"].write_bytes(b"another cut")
    elif what == "cue":
        t["cue"].write_text(t["cue"].read_text() + " ")
    elif what == "shot_scores":
        p = root / "quality" / "shots" / f"{t['sids'][0]}.json"
        p.write_text(p.read_text().replace('"total": 90.0', '"total": 91.0', 1))
    elif what == "score_file":
        p = episodes.score_path(root, 1)
        p.write_text(p.read_text() + " ")
    elif what == "review":
        p = episodes.review_path(root, 1)
        p.write_text(p.read_text() + " ")
    else:
        p = t["fdir"] / "episodes.plan.json"
        p.write_text(p.read_text() + " ")
    code, out = _approve(t)
    assert code == 2 and "changed since" in out, out
    assert not _events(root, "owner_approved")
    if what in ("shot_scores", "review", "plan", "score_file"):
        assert f"episodes --root {root} --film 1 --score" in out


def test_approve_never_scored_is_refused(tmp_path):
    t = _ep_title(tmp_path)
    code, out = _approve(t)
    assert code == 2 and "--score" in out and not _events(t["root"], "owner_approved")


def test_approve_needs_the_owners_words(tmp_path):
    t = _ep_title(tmp_path)
    _scored(t)
    for kw in ({"by": ""}, {"quote": "  "}):
        code, out = _approve(t, **kw)
        assert code == 2 and "--by" in out and "--quote" in out
    assert not _events(t["root"], "owner_approved")


def test_approve_refuses_without_a_film_score_of_80_or_its_recorded_acceptance(tmp_path):
    t = _ep_title(tmp_path, film_score=79.0)
    _scored(t)
    code, out = _approve(t)
    assert code == 2 and "film-score" in out and "79" in out and not _events(t["root"], "owner_approved")
    Record.load(t["root"]).event("quality", "film_accepted", {"target": "film-01", "score": 79.0, "film_sha256": t["sha"],
                                                               "command": "qc", "by": "owner (--accept-film-score)"})
    assert _approve(t)[0] == 0
    (tmp_path / "n").mkdir()
    t2 = _ep_title(tmp_path / "n", film_score=None)               # never scored
    _scored(t2)
    code, out = _approve(t2)
    assert code == 2 and "film-score" in out


def test_approve_below_the_gate_needs_the_exact_accepted_score(tmp_path):
    t = _ep_title(tmp_path, review=False, hook=False, peak_total=50.0)
    doc = _scored(t)
    assert not doc["passed"] and doc["score"] < 80
    code, out = _approve(t)
    assert code == 2 and "80" in out and "--accept-episode-score" in out
    code, out = _approve(t, "--accept-episode-score", f"{doc['score'] + 1:g}")
    assert code == 2 and not _events(t["root"], "owner_approved")
    code, out = _approve(t, "--accept-episode-score", f"{doc['score']:g}")
    assert code == 0, out
    (ev,) = _events(t["root"], "owner_approved")
    assert ev["accepted_episode_score"] == doc["score"] and ev["episode_score"] == doc["score"]
    (tmp_path / "ok").mkdir()
    t2 = _ep_title(tmp_path / "ok")
    _scored(t2)
    code, out = _approve(t2, "--accept-episode-score", "50")      # nothing below the gate to accept
    assert code == 2 and not _events(t2["root"], "owner_approved")


def test_approve_refuses_placeholder_names(tmp_path):
    t = _ep_title(tmp_path, names=False)
    _scored(t)
    code, out = _approve(t)
    assert code == 2 and "placeholder" in out and "episode-names.json" in out


def test_approve_is_the_owners_alone_orchestrate_cannot_pass_it(tmp_path):
    from eav import orchestrate
    for argv in (["episodes", "--root", "r", "--film", "1", "--approve", "--by", "x", "--quote", "y"],
                 ["episodes", "--root", "r", "--film", "1", "--by", "x"],
                 ["episodes", "--root", "r", "--film", "1", "--accept-episode-score", "70"],
                 ["episodes", "--root", "r", "--film", "1", "--supersede", "--reason", "x"]):
        with pytest.raises(ValueError):
            orchestrate.check_argv(argv)
    orchestrate.check_argv(["episodes", "--root", "r", "--film", "1", "--score"])
    orchestrate.check_argv(["film-score", "film-01", "--root", "r"])


# ------------------------------------------------------------------------------------------- Task 7: re-plan, headings
def test_replan_is_refused_once_the_owner_approved_the_plan(tmp_path):
    t = _ep_title(tmp_path)
    _scored(t)
    assert _approve(t)[0] == 0
    plan_file = t["fdir"] / "episodes.plan.json"
    before = plan_file.read_bytes()
    code, out = t["run"]("episodes", "--root", t["root"], "--film", 1, "--plan")
    assert code == 2 and "approv" in out.lower() and "--supersede" in out and "the owner" in out
    assert plan_file.read_bytes() == before
    assert len(_events(t["root"], "planned")) == 1


def test_replan_after_the_owner_supersedes_the_approval_is_allowed_once(tmp_path):
    t = _ep_title(tmp_path)
    _scored(t)
    assert _approve(t)[0] == 0
    code, out = t["run"]("episodes", "--root", t["root"], "--film", 1, "--supersede", "--by", "the owner")
    assert code == 2 and "--reason" in out and not _events(t["root"], "approval_superseded")
    code, out = t["run"]("episodes", "--root", t["root"], "--film", 1, "--supersede", "--by", "the owner", "--reason",
                         "re-scene the title")
    assert code == 0, out
    (ev,) = _events(t["root"], "approval_superseded")
    assert ev["target"] == "film-01" and ev["by"] == "the owner" and ev["reason"] == "re-scene the title"
    assert ev["mp4_sha256"] == t["sha"]
    assert episodes.approval_in_force(Record.load(t["root"]), "film-01") is None   # the approval is gone
    assert t["run"]("episodes", "--root", t["root"], "--film", 1, "--plan")[0] == 0


def test_supersede_without_an_approval_says_so(tmp_path):
    t = _ep_title(tmp_path)
    code, out = t["run"]("episodes", "--root", t["root"], "--film", 1, "--supersede", "--by", "o", "--reason", "r")
    assert code == 2 and "no approval" in out.lower()


def test_heading_refusal_names_the_scene_and_the_exact_re_scene_command(tmp_path):
    specs = [(67.0, ["a b c."])] * 5 + [(67.0, ["ভোর হইল।", "দ্বিতীয় পরিচ্ছেদ।", "পাখি ডাকিল।"])] + [(67.0, ["a."])] * 6
    root, run = _cli_title(tmp_path, specs)
    code, out = run("episodes", "--root", root, "--film", 1, "--plan")
    assert code == 2
    assert "scene f01s006" in out and "heading" in out
    assert f"python3 -m eav.cli plan --root {root}" in out and "rebase-source" not in out
    assert not (root / "film" / "film-01" / "episodes.plan.json").exists()


def test_heading_refusal_with_jobs_built_names_rebase_source_and_its_exact_usage(tmp_path):
    specs = [(67.0, ["a b c."])] * 5 + [(67.0, ["ভোর হইল।", "দ্বিতীয় পরিচ্ছেদ।", "পাখি ডাকিল।"])] + [(67.0, ["a."])] * 6
    root, run = _cli_title(tmp_path, specs)
    rec = Record.load(root)
    rec.event("cli", "job_target", {"job_id": "stills-0001", "target": "film-01", "kind": "stills"})
    rec.add_artifact("colab_job", root / "plan.json", {"job_id": "stills-0001", "job_kind": "stills",
                                                       "forecast_units": 0.0, "month": "2026-11",
                                                       "inputs_zip": "jobs/x/inputs.zip", "manifest": "jobs/x/m.json"})
    code, out = run("episodes", "--root", root, "--film", 1, "--plan")
    assert code == 2 and "scene f01s006" in out
    assert (f'python3 -m eav.cli rebase-source <corrected export.json> --root {root} '
            f'--reason "<why the text was corrected>"') in out
    assert f"eav.cli plan --root {root}" not in out


# ------------------------------------------------------------------------------------------- F7: a derived lane's score
def _tree(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(root).rglob("*")) if p.is_file() and p.name != ".record.lock"}


def _derived_pair(tmp_path, p6=True, wrong=lambda plan: ()):
    """A source title (its shots scored, each row bound to its picture's sha256 and the opening shots marked hooks) and a
    derived child root that adopted those pictures by sha256 and made no shot score of its own; `wrong` lists the keys
    (a function of the child's episode plan) whose adopted picture is NOT the one the source scored."""
    from eav import shotscore
    for d in ("src", "child"):
        (tmp_path / d).mkdir(parents=True)
    s = _ep_title(tmp_path / "src")
    src = s["root"]
    pics = {}
    for sid in s["sids"]:
        doc = shotscore.read_scene(src, sid)
        for key, row in doc["shots"].items():
            pics[key] = hashlib.sha256(f"the picture of {key}".encode()).hexdigest()
            row["inputs_sha256"] = {"media": pics[key]}
        shotscore.write_scene(src, sid, doc["shots"], 1)
    if p6:
        Record.load(src).event("make", "p6_aware", {})
    c = _ep_title(tmp_path / "child")
    child = c["root"]
    import shutil
    shutil.rmtree(child / "quality" / "shots")   # a derived film makes no shot of its own
    raw = json.loads((child / "record.json").read_text(encoding="utf-8"))
    raw["source"]["derived_from"] = {"root": os.path.relpath(src, child)}
    (child / "record.json").write_text(json.dumps(raw), encoding="utf-8")
    rec = Record.load(child)
    wrong = set(wrong(c["plan"]))
    for sid in c["sids"]:
        files, binding = [], {}
        for n in (1, 2, 3):
            key = f"{sid}-{n}"
            f = tmp_path / "media" / f"{key}.png"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(f"the picture of {key}".encode() if key not in wrong else b"another picture")
            sha = hashlib.sha256(f.read_bytes()).hexdigest()
            files.append((f, f"{key}--c1.png", sha, key, None))
            binding[key] = {"source": {"origin": "record", "job_id": "src-stills", "file": f.name, "sha256": sha}}
        jid = f"adopt-{sid}-stills-0"
        cli._adopt_write(rec, "film-01", sid, jid, "stills", {"schema": "earnalism.audiovisual-adoption.v1",
                         "job_id": jid, "kind": "stills", "target": "film-01", "scene": sid,
                         "binding": {"stills": binding}}, files, {})
    return s, c


def test_a_derived_lane_scores_the_adopted_shots_from_the_source_scores(tmp_path):
    s, c = _derived_pair(tmp_path)
    src_doc = _scored(s)
    before = _tree(s["root"])
    doc = _scored(c)
    assert _tree(s["root"]) == before   # the source root is read, never written
    for mine, theirs in zip(doc["episodes"], src_doc["episodes"]):
        assert mine["E1"]["checks"]["hook"]["points"] == 10 and mine["E2"]["checks"]["strength"]["points"] == 10
        assert mine["total"] == theirs["total"]
    assert doc["score"] == src_doc["score"] and doc["passed"]
    assert doc["shot_score_report_sha256"] is None   # the child has no shot score file of its own
    assert len(doc["adopted_shot_scores_sha256"]) == 64
    again = episodes.score_path(c["root"], 1).read_bytes()
    _scored(c)
    assert episodes.score_path(c["root"], 1).read_bytes() == again   # deterministic


def test_a_derived_lane_never_borrows_a_score_of_another_picture(tmp_path):
    keys = lambda plan: (f"{plan['episodes'][0]['scenes'][0]}-1", f"{plan['episodes'][1]['scenes'][-1]}-3")
    s, c = _derived_pair(tmp_path, wrong=keys)
    first, peak = keys(c["plan"])
    doc = _scored(c)
    e1, e2 = doc["episodes"][0], doc["episodes"][1]
    assert e1["E1"]["checks"]["hook"]["points"] == 0
    assert any(first in f and "not the picture the source scored" in f for f in e1["findings"])
    assert e2["E2"]["checks"]["strength"]["points"] == 0
    assert any(peak in f and "not the picture the source scored" in f for f in e2["findings"])
    assert doc["episodes"][2]["E1"]["checks"]["hook"]["points"] == 10   # the matched shots keep their source score


def test_a_derived_lane_of_a_title_before_p6_keeps_its_unscored_shots(tmp_path):
    s, c = _derived_pair(tmp_path, p6=False)
    doc = _scored(c)
    for e in doc["episodes"]:
        assert e["E1"]["checks"]["hook"]["points"] == 0 and e["E2"]["checks"]["strength"]["points"] == 0
        assert e["E1"]["checks"]["hook"]["detail"] == "the opening shot has no score or review"
    assert "adopted_shot_scores_sha256" not in doc


def test_a_changed_source_score_makes_the_derived_episode_score_stale(tmp_path):
    from eav import shotscore
    s, c = _derived_pair(tmp_path)
    _scored(c)
    sid = s["sids"][0]
    doc = shotscore.read_scene(s["root"], sid)
    doc["shots"][f"{sid}-1"]["hook"] = False
    shotscore.write_scene(s["root"], sid, doc["shots"], 1)
    code, out = _approve(c)
    assert code == 2 and "stale" in out and "adopted_shot_scores_sha256" in out


def test_an_adopted_wan_chain_is_matched_as_shot_score_binds_a_take():
    from eav import shotscore
    a, b = "a" * 64, "b" * 64
    assert episodes._chain_sha([a]) == a
    assert episodes._chain_sha([a, b]) == shotscore._sha_text(f"{a}\n{b}")
    assert episodes._chain_sha([]) is None and episodes._chain_sha([a, None]) is None
