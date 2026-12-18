"""Fix pass 2 (independent re-review of 18 December 2026): each rule has a test that a breaking spec is refused by the check."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import composite as C           # noqa: E402
import credits as CR            # noqa: E402
import rules as R               # noqa: E402

BUILT = (31, 29, 53)


def clone(x):
    return json.loads(json.dumps(x))


def cue(spec, action):
    return next(c for c in spec["cues"] if c["action"] == action)


def unit(spec):
    return next(e for e in spec["elements"] if e.get("type") == "disclosure")


# ------------------------------------------------------------------ R2: anchors are the plan row's own

@pytest.mark.parametrize("n", BUILT)
def test_built_shots_match_the_plan_rows_cue_lists(n):
    spec = C.load(n)
    assert R.anchor_problems(spec, C.RT.load_timing(C.TIMING)) == []
    assert R.late_problems(spec) == [] and R.tail_problems(spec) == [] and R.bound_text_problems(spec) == []


def test_the_plan_row_is_read_from_the_plan_not_from_the_spec():
    assert R.plan_row_cues(29) == [(0.0, "nothing"), (2.8, "hot"), (3.6, "how"), (4.0, "cold"), (5.2, "would")]
    assert R.plan_row_cues(31) == [(0.0, "t"), (1.2, "earth")]


def test_a_cut_moved_to_another_word_is_refused():
    raw = C.load_raw(29)
    raw["cues"][2]["anchor"] = "hot"            # the first proof's High defect: the night side under "hot"
    raw["plan_row"] = raw["plan_row"].replace("3.6 [how]", "3.6 [hot]")          # the spec's own copy of the row cannot save it
    spec = C.RU.retime_spec(raw, C.RT.load_timing(C.TIMING), "x", "timing-v5.json")
    probs = R.anchor_problems(spec)
    assert probs and any("not in the plan row" in p for p in probs) and any("missing" in p for p in probs)
    assert any("not in the plan row" in p for p in C.rule_problems(spec))


def test_a_label_moved_to_another_word_is_refused():
    raw = C.load_raw(31)
    raw["cues"][1]["anchor"] = "moon"
    assert R.anchor_problems(raw)


def test_a_t_anchor_is_a_time_only_where_the_plan_row_writes_t():
    raw = C.load_raw(29)
    raw["cues"][2]["anchor"] = "t"              # frees the cut from its word; the row ties it to [how]
    assert any("not in the plan row" in p for p in R.anchor_problems(raw))
    ok = C.load_raw(31)
    assert R.anchor_problems(ok) == []          # 31 writes 0.0 [t]
    ok["cues"][0]["t"] = ok["cues"][0]["t_plan"] = 0.4
    assert R.anchor_problems(ok)


def test_a_cue_later_than_its_word_is_refused():
    spec = clone(C.load(29))
    cue(spec, "hot")["t"] = cue(spec, "hot")["word_t"] + 0.79      # the re-review's case: 0.79 s late
    probs = R.late_problems(spec)
    assert probs and "later than its word" in probs[0]
    assert R.late_problems(C.load(29)) == []


def test_a_text_cue_inside_the_reading_tail_is_refused():
    spec = clone(C.load(31))
    cue(spec, "label")["t"] = spec["duration"] - 1.0
    assert any("reading" in p for p in R.tail_problems(spec))


def test_unrelated_arrivals_on_one_frame_are_refused():
    spec = clone(C.load(53))
    for e in spec["elements"]:
        if e.get("key") == "caption":
            e["cue"] = "earth"                   # the caption arrives with the question's second line
    assert any("one frame" in p for p in R.event_problems(spec))
    assert R.event_problems(C.load(53)) == []


def test_a_leader_arrives_with_its_label_and_a_cut_with_its_words():
    assert R.event_problems(C.load(31)) == [] and R.event_problems(C.load(29)) == []


def test_a_whole_statement_moved_onto_its_first_cue_is_refused():
    spec = clone(C.load(29))
    for e in spec["elements"]:
        if e.get("type") == "panel":
            for pc in e["pieces"]:
                pc["cue"] = "panel"
    probs = R.bound_text_problems(spec)
    assert probs and any("hot" in p for p in probs)


# ------------------------------------------------------------------ R5 and the disclosure unit

def test_shot_36_no_longer_needs_the_clouds_caption():
    assert CR.CLOUDS_CAPTION_SHOTS == {23, 56}
    spec = {"shot": 36, "plates": [{"id": "PL-6"}, {"id": "PL-5"}]}
    assert CR.required_lines(spec) == [CR.BASIS_CREDIT, CR.NIGHT]


def test_stars_invented_is_left_only_on_pl_11():
    assert {k for k, v in CR.PLATE_RECORD.items() if v.get("stars_invented")} == {"PL-11"}
    for shot, plates in ((23, ["PL-7"]), (24, ["PL-8"]), (56, ["PL-7"])):
        assert CR.STARS not in CR.required_lines({"shot": shot, "plates": [{"id": p} for p in plates]})
    assert CR.STARS in CR.required_lines({"shot": 34, "plates": [{"id": "PL-11"}]})


@pytest.mark.parametrize("n", BUILT)
def test_built_shots_have_one_unit_at_the_floor(n):
    spec = C.load(n)
    assert CR.credit_problems(spec) == []
    assert unit(spec)["role"] == "floor" and C.P.CAP["floor"] == 26


@pytest.mark.parametrize("field,value", [("cue", "label"), ("out", "label"), ("plate", 0), ("dim", {"cue": "label", "alpha": 0.4})])
def test_a_unit_that_is_not_on_every_frame_of_every_plate_is_refused(field, value):
    spec = clone(C.load(31))
    unit(spec)[field] = value
    assert any("every frame of every plate" in p for p in CR.credit_problems(spec))


def test_a_credit_set_in_another_role_is_refused():
    spec = clone(C.load(31))
    unit(spec)["role"] = "credit"
    assert any("credit floor" in p for p in CR.credit_problems(spec))


def test_a_credit_split_out_of_the_unit_is_refused():
    spec = clone(C.load(29))
    spec["elements"].append({"type": "text", "key": "night", "role": "floor", "at": {"frame": [0.8, 0.2]}, "align": "left"})
    assert any("never split" in p for p in CR.credit_problems(spec))
    spec = clone(C.load(29))
    unit(spec)["lines"] = [ln for ln in unit(spec)["lines"] if ln["key"] != "night"]
    assert any("night side lightened" in p for p in CR.credit_problems(spec))


def test_a_unit_that_repeats_a_phrase_of_four_words_is_refused():
    spec = clone(C.load(29))
    spec["strings"]["dup"] = "not a live view or a photograph"
    spec["plan_text"].append("not a live view or a photograph")
    unit(spec)["lines"].append({"key": "dup", "shown": "not a live view or a photograph"})
    assert any("never repeats a phrase" in p for p in CR.credit_problems(spec))


def test_the_separate_composite_label_is_refused_and_the_merged_line_keeps_every_element():
    spec = clone(C.load(29))
    assert spec["strings"]["credit"] == CR.MERGED_CREDIT
    for w in ("rendered", "composited", "satellite data", "not a live view", "not a photograph"):
        assert w in CR.MERGED_CREDIT.replace("or a photograph", "not a photograph") or w in CR.MERGED_CREDIT
    spec["strings"]["composite"] = CR.COMPOSITE
    assert any("merged" in p for p in CR.credit_problems(spec))


def test_the_basis_credit_breaks_after_the_comma_only():
    spec = clone(C.load(31))
    unit(spec)["lines"] = [{"key": "credit", "shown": "rendered from"}, {"key": "credit", "shown": "satellite data, not a"},
                           {"key": "credit", "shown": "live view or a photograph"}]
    assert any("broken after the comma" in p for p in CR.credit_problems(spec))


def test_a_unit_over_the_planet_is_refused_by_the_check():
    spec = clone(C.load(31))
    unit(spec)["at"]["frame"] = [0.35, 0.5]              # over the lit face
    probs = C.disclosure_problems(spec, frames=[0, 36, 73])
    assert probs and "planet" in probs[0]


def test_a_unit_touching_the_limb_is_refused_but_24_px_clear_passes():
    spec = clone(C.load(31))
    cams = C.cameras(spec)
    rep = C.unit_frame_report(spec, 73, cams)
    assert rep["planet_px"] == 0 and rep["contrast"] >= C.CONTRAST_MIN
    unit(spec)["at"]["frame"] = [0.20, 0.7907]           # the right end of the lines now meets the limb
    assert C.unit_frame_report(spec, 73, cams)["planet_px"] > 0


@pytest.mark.parametrize("n", BUILT)
def test_every_frame_of_every_plate_keeps_the_unit_clear_and_visible(n):
    spec = C.load(n)
    assert C.disclosure_problems(spec) == []


def test_a_dimmed_unit_fails_the_frame_check_too():
    spec = clone(C.load(31))
    spec["cues"].append({"t": 1.0, "anchor": "t", "action": "dimmer", "t_plan": 1.0})
    unit(spec)["dim"] = {"cue": "dimmer", "alpha": 0.4}
    assert any("dimmed" in p for p in C.disclosure_problems(spec, frames=[0, 60]))


def test_the_unit_counts_as_one_row():
    def pr(y, unit_=False):
        return {"k": "text", "key": "k", "shown": "k", "text": "k", "role": "floor", "xy": (0, float(y)), "alpha": 1.0, "unit": unit_}
    prims = [pr(100 + 50 * k, True) for k in range(6)] + [pr(500), pr(600)]
    assert len(R.text_rows(prims)) == 3
    assert R.row_problems([pr(100 + 50 * k) for k in range(6)], 1.0)


# ------------------------------------------------------------------ R6: the leader

def test_the_leader_must_be_ink_3_px_from_a_feature_to_its_label():
    assert R.leader_problems(C.load(31)) == []
    for edit in ({"width": 5}, {"colour": "SKY"}, {"from": {"frame": [0.5, 0.5]}}, {"label": "nothing"}):
        spec = clone(C.load(31))
        next(e for e in spec["elements"] if e["type"] == "leader").update(edit)
        assert R.leader_problems(spec), edit
    spec = clone(C.load(31))
    spec["elements"].append(dict(next(e for e in spec["elements"] if e["type"] == "leader"), id="second"))
    assert any("two leaders" in p for p in R.leader_problems(spec))


def test_a_leader_that_does_not_reach_its_label_is_refused():
    spec = clone(C.load(31))
    next(e for e in spec["elements"] if e["type"] == "leader")["to"] = {"frame": [0.5, 0.9]}
    assert C.leader_attach_problems(spec)
    assert C.leader_attach_problems(C.load(31)) == []


# ------------------------------------------------------------------ the panel box leads its words (29-N3)

def test_every_visible_panel_glyph_lies_inside_its_box_on_every_frame():
    spec = C.load(29)
    e = next(e for e in spec["elements"] if e["type"] == "panel")
    for i in range(int(spec["frames"])):
        pr = C._panel_prims(spec, e, i / 24, 1.0)
        box = pr[0]["box"]
        for q in pr[1:]:
            if q["alpha"] > 0.02:
                assert C.text_box(q)[2] <= box[2] + 0.5, (i, q["shown"])


# ------------------------------------------------------------------ ProRes colour tags

def test_prores_output_carries_a_range_tag(tmp_path):
    frames = (np.full((C.H, C.W, 3), 90, np.uint8) for _ in range(3))
    out = tmp_path / "t.mov"
    C.encode_frames(frames, 3, out, "prores-hq")
    assert C.probe_colour(out).get("color_range", "unknown") == "unknown"
    assert C.tag_colr_range(out)["range"] == "tv"
    c = C.probe_colour(out)
    assert (c["color_range"], c["color_space"], c["color_transfer"], c["color_primaries"]) == ("tv", "bt709", "bt709", "bt709")
    assert subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-f", "null", "-"]).returncode == 0


# ------------------------------------------------------------------ shot 18: the cut-away inset

def _extra_statement(spec, y):
    bad = clone(spec)
    pace = next(e for e in bad["elements"] if e.get("key") == "pace")
    ex = clone(pace)
    ex["key"], ex["at"]["frame"][1], ex["cue"] = "scale", y, "pace"
    bad["elements"].append(ex)
    return bad


def test_cutaway_rows_and_the_five_row_rule():
    spec = C.load(18)
    assert R.text_rows([{"k": "cutaway", "alpha": 1.0}]) == [-1000.0, -1100.0, -1200.0]
    assert R.text_rows([{"k": "cutaway", "alpha": 1.0, "rows": 1}]) == [-1000.0]
    assert R.text_rows([{"k": "cutaway", "alpha": 1.0, "rows": 0}]) == []
    assert C.max_rows(spec) <= 5 and C.check(spec) == []
    bad = clone(spec)
    next(e for e in bad["elements"] if e["type"] == "cutaway").pop("rock_out")        # the rock label stays: six rows at the end
    bad["elements"] = [e for e in bad["elements"] if e.get("type") != "cutaway"] + [next(e for e in bad["elements"] if e["type"] == "cutaway")]
    assert any("text rows" in p for p in C.check(bad))


def test_shot_18_has_no_head_and_the_rock_label_leaves_before_the_statement():
    spec = C.load(18)
    assert not any(e.get("key") == "slow" for e in spec["elements"]) and "slow" not in spec["strings"]
    e = next(e for e in spec["elements"] if e["type"] == "cutaway")
    assert e["rock_out"]["cue"] == "pace" and e["rock_out"]["offset"] < 0
    gone = C.cue_time(spec, "pace") + e["rock_out"]["offset"] - C.LEAD + C.RUN
    assert gone < C.cue_time(spec, "pace") - C.LEAD + C.RUN * 0.2 + 0.01
    assert C.cue_time(spec, "pace") - C.cue_time(spec, "rock") >= 1.5          # 'rock can flow' is read for far more than 1.5 s


def test_two_statements_overlapping_in_one_place_are_refused():
    assert any("stacked" in p for p in C.check(_extra_statement(C.load(18), 0.27)))


def test_shot_18_last_cue_has_no_text_and_the_statement_holds_to_the_end():
    spec = C.load(18)
    last = next(c for c in spec["cues"] if c["action"] == "together")
    assert "text" not in last and not any(e.get("key") == "together" for e in spec["elements"])
    pace = next(e for e in spec["elements"] if e.get("key") == "pace")
    assert "out" not in pace and R.tail_problems(spec) == []
    assert C.visible_alpha(spec, pace, spec["duration"] - 0.05) == 1.0


def test_cutaway_ink_stays_inside_title_safe_and_off_the_tag():
    spec = C.load(18)
    e = next(e for e in spec["elements"] if e["type"] == "cutaway")
    x0, y0, x1, y1 = C.cutaway_box(e)
    assert C.SAFE[0] <= x0 and x1 <= C.SAFE[2] and C.SAFE[1] <= y0 and y1 <= C.CAPTION_TOP
    bad = clone(spec)
    next(e for e in bad["elements"] if e["type"] == "cutaway")["at"]["frame"][0] = 0.97
    assert any("outside title-safe" in p for p in C.check(bad))


def test_the_inset_follows_the_retimed_cues_not_the_plan_seconds():
    spec = C.load(18)
    assert C.cutaway_plan_time(spec, 0.0) == 0.0
    assert abs(C.cutaway_plan_time(spec, C.cue_time(spec, "rock")) - 1.2) < 1e-6
    assert abs(C.cutaway_plan_time(spec, C.cue_time(spec, "bulge")) - 4.8) < 1e-6
    assert C.cutaway_plan_time(spec, 0.5) < C.cutaway_plan_time(spec, 1.0) < C.cutaway_plan_time(spec, 3.0)


def test_cutaway_arrivals_are_cue_bound_text():
    spec = C.load(18)
    assert R.bound_text(spec, "rock") == "rock can flow" and R.bound_text(spec, "section") == "schematic, not to scale"
    assert R.bound_text_problems(spec) == [] and R.anchor_problems(spec, C.RT.load_timing(C.TIMING)) == []


# ------------------------------------------------------------------ timing v5

@pytest.mark.parametrize("n", (18, 29, 31, 53))
def test_built_shots_are_unchanged_between_timing_v4_and_v5(n):
    v4 = C.ROOT / "production/audiovisual/earth-stops/timing/timing-v4.json"
    a, b = C.load(n, v4), C.load(n)
    assert a["frames"] == b["frames"] and a["duration"] == b["duration"]
    # same cues on the same frames (shot 53's 'earth' word moves 0.02 s, inside frame 49)
    assert [(c["action"], round(c["t"] * 24)) for c in a["cues"]] == [(c["action"], round(c["t"] * 24)) for c in b["cues"]]


def test_the_lane_reads_timing_v5():
    assert C.TIMING.name == "timing-v5.json" and C.sha256(C.TIMING) == C.TIMING_SHA256


# ------------------------------------------------------------------ revision 3: text clearance (18-H1, attack A2b)

def test_a_label_moved_onto_the_limb_with_its_leader_end_is_refused():
    spec = clone(C.load(31))
    for e in spec["elements"]:
        if e.get("key") == "label":
            e["at"]["frame"] = [0.60, 0.30]
        if e["type"] == "leader":
            e["to"] = {"frame": [0.62, 0.30]}
    assert any("lies on the limb" in p or "over the planet" in p for p in C.text_clearance_problems(spec, frames=range(0, 74, 12)))


def test_the_statement_of_shot_18_clears_the_limb_on_every_frame():
    assert C.text_clearance_problems(C.load(18)) == []
    bad = clone(C.load(18))
    for e in bad["elements"]:
        if e.get("key") == "pace":
            e["at"]["frame"][0] = 0.02                           # starts in the sky and runs onto the limb
    assert C.text_clearance_problems(bad, frames=range(0, 288, 12))


def test_shot_31_label_clears_the_limb_on_every_frame():
    assert C.text_clearance_problems(C.load(31)) == []


def test_a_panels_words_are_held_to_the_limb_rule_its_box_does_not_hide_the_limb():
    spec = C.load(29)
    assert C.text_clearance_problems(spec) == []
    bad = clone(spec)
    next(e for e in bad["elements"] if e["type"] == "panel")["at"]["frame"] = [0.3, 0.5]      # the caption over the disc, its box behind it
    probs = C.text_clearance_problems(bad, frames=range(60, 101, 8))
    assert probs and any("lies on the limb or within 24 px" in p for p in probs)


def test_shot_53_is_refused_while_its_plate_is_stale_and_its_text_clears_the_limb():
    spec = C.load(53)
    assert any("STALE" in p for p in C.check(spec))
    assert C.text_clearance_problems(spec) == []


def test_panel_words_arrive_in_reading_order_across_a_line_break():
    spec = C.load(29)
    assert C.reveal_order_problems(spec) == []
    # lines two and three share one cue frame: line three must wait for line two (a prefix of the text on every frame)
    cue = round(C.cue_time(spec, "cold") * C.FPS)
    assert cue == round(C.cue_time(spec, "would") * C.FPS)
    for i in range(cue - 2, cue + 14):
        ws = sorted((q for q in C.scene(spec, i / C.FPS, *_view(spec, i)) if q["k"] == "text" and q.get("piece")),
                    key=lambda q: (round(q["xy"][1]), q["xy"][0]))
        al = [q["alpha"] for q in ws]
        assert all(b <= a + 0.02 for a, b in zip(al, al[1:])), (i, [(q["shown"], round(q["alpha"], 2)) for q in ws])


def test_a_mis_indexed_panel_is_refused():
    spec = clone(C.load(29))
    e = next(e for e in spec["elements"] if e["type"] == "panel")
    e["pieces"][-1]["cue"] = "hot"                                   # 'that world would get' on an earlier cue than 'how cold'
    probs = C.reveal_order_problems(spec)
    assert probs and any("reading order" in p for p in probs)
    assert any("reading order" in p for p in C.check(spec))


def _view(spec, i):
    t = i / C.FPS
    k = C.active_plate(spec, t)
    p = spec["plates"][k]
    info = C.plate_info(p, i)
    return (C.View(info["w"], info["h"], *C.move_at(p, spec, t)), C.cameras(spec)[k], p, i)


def test_the_inset_keeps_24_px_from_the_planets_lit_disc_on_every_frame():
    spec = C.load(18)
    assert C.inset_planet_problems(spec, frames=range(0, int(spec["frames"]), 12)) == []
    bad = clone(spec)
    for e in bad["elements"]:
        if e.get("id") == "inset":
            e["at"]["frame"][0] = 0.62                                       # the ball over the planet's edge
    probs = C.inset_planet_problems(bad, frames=range(0, 60, 12))
    assert probs and "planet" in probs[0]
    assert any("planet sample points" in p for p in C.check(bad))


def test_shot_18_ink_stays_inside_the_title_safe_edge():
    spec = C.load(18)
    assert not [p for p in C.check(spec) if "title-safe" in p]
    e = next(e for e in spec["elements"] if e["type"] == "cutaway")
    assert C.cutaway_box(e)[2] <= C.SAFE[2] and C.cutaway_box(e)[0] >= C.SAFE[0]
