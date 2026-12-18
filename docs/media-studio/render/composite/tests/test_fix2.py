"""Fix pass 2 (independent re-review of 18 December 2026): each rule has a test that a breaking spec is refused by the check."""
import json
import math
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


def test_the_credit_record_is_keyed_to_the_render_sha256():
    # a starred PL-7 or PL-8 render keeps its line until a starless render's sha256 is recorded (fail closed)
    for shot, plates in ((23, ["PL-7"]), (24, ["PL-8"]), (56, ["PL-7"])):
        assert CR.STARS in CR.required_lines({"shot": shot, "plates": [{"id": p, "sha256": "f" * 64} for p in plates]})
    assert CR.STARS in CR.required_lines({"shot": 34, "plates": [{"id": "PL-11", "sha256": "e" * 64}]})
    # the built plates are recorded by sha256, and the record follows the render, not the id
    spec = C.load(29)
    assert CR.required_lines(spec) == [CR.MERGED_CREDIT, CR.NIGHT, CR.LIGHTS]
    bad = clone(spec)
    bad["plates"][0]["sha256"] = "d" * 64                        # an unrecorded re-render under the same id uses the id's record
    assert CR.record_of(bad["plates"][0]) == CR.PLATE_RECORD["PL-9"]
    # a starless render, once recorded, drops the line for that render alone
    CR.RENDER_RECORD["c" * 64] = ("PL-7", {})
    try:
        assert CR.STARS not in CR.required_lines({"shot": 23, "plates": [{"id": "PL-7", "sha256": "c" * 64}]})
        assert CR.STARS in CR.required_lines({"shot": 23, "plates": [{"id": "PL-7", "sha256": "b" * 64}]})
    finally:
        del CR.RENDER_RECORD["c" * 64]
    # a sha256 recorded for one plate may not be claimed under another id
    bad = clone(C.load(31))
    bad["plates"][0]["id"] = "PL-5"
    assert any("keyed to the render" in p for p in CR.credit_problems(bad))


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
    # the rock label is a compositor text element that must leave before the statement; the six-row refusal itself is covered above
    assert next(e for e in spec["elements"] if e.get("key") == "rock")["out"] == "pace"


def test_shot_18_has_no_head_and_the_rock_label_leaves_before_the_statement():
    spec = C.load(18)
    assert not any(e.get("key") == "slow" for e in spec["elements"]) and "slow" not in spec["strings"]
    e = next(e for e in spec["elements"] if e.get("key") == "rock")
    assert e["out"] == "pace" and e["out_offset"] < 0
    gone = C.cue_time(spec, "pace") + e["out_offset"] - C.LEAD + C.RUN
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


# ------------------------------------------------------------------ fix pass 4 (review 4): each rule refuses a broken spec

def _frames_of(spec, step=12):
    return range(0, int(spec["frames"]), step)


def test_one_schedule_drives_the_dial_and_the_inset_shape():
    spec = C.load(18)
    assert C.spin_problems(spec, frames=range(0, int(spec["frames"]), 3)) == []
    e = next(e for e in spec["elements"] if e["type"] == "cutaway")
    s = [C.spin_at(spec, e, i / C.FPS) for i in range(int(spec["frames"]))]
    fall = [a - b for a, b in zip(s, s[1:])]
    live = [d for d in fall[1:] if d > 1e-9][1:-1]       # the first and last falling frames are partial
    assert max(live) - min(live) < 1e-6 and min(s) == pytest.approx(0.18)         # one steady rate, no ease, no key between
    # the flattening is f0 * s^2 on every frame (all frames, from the drawn data)
    for i in range(int(spec["frames"])):
        q = next(q for q in C.scene(spec, i / C.FPS, *_view(spec, i)) if q["k"] == "cutaway")
        assert q["f"] == pytest.approx(q["f0"] * q["spin"] ** 2, abs=1e-9)


def test_a_dial_out_of_step_with_the_shape_is_refused():
    spec = clone(C.load(18))
    dial = next(e for e in spec["elements"] if e["type"] == "dial")
    dial.pop("spin_of")
    dial["value"] = [["section", 1.0], ["dial", 1.0], ["fall", 0.72], ["round+1.6", 0.18]]      # the old eased dial
    probs = C.spin_problems(spec, frames=range(60, 288, 6))
    assert probs and any("the dial shows" in p or "faster" in p for p in probs)
    no_spin = clone(C.load(18))
    next(e for e in no_spin["elements"] if e["type"] == "cutaway").pop("spin")
    nd = next(e for e in no_spin["elements"] if e["type"] == "dial")
    nd.pop("spin_of")
    nd["value"] = [["section", 1.0], ["round+1.6", 0.18]]
    assert any("no spin schedule" in p for p in C.spin_problems(no_spin, frames=[100]))
    orphan = clone(C.load(18))
    next(e for e in orphan["elements"] if e["type"] == "cutaway").pop("spin")
    with pytest.raises(C.CompositeError):
        C.scene(orphan, 4.0, *_view(clone(C.load(18)), 96))


def test_a_dial_that_falls_faster_later_is_refused(monkeypatch):
    spec = C.load(18)
    real = C.spin_at

    def eased(sp, e, t):
        s = real(sp, e, t)
        return 1.0 - (1.0 - s) ** 1.6 if s is not None else None                 # slow at first, faster later
    monkeypatch.setattr(C, "spin_at", eased)
    probs = C.spin_problems(spec, frames=range(60, 288, 2))
    assert any("falls faster" in p for p in probs)


def test_the_drawn_ball_follows_the_flattening(tmp_path):
    import cutaway as CW
    for spin in (1.0, 0.6, 0.18):
        f = 0.28 * spin * spin
        sch = dict(CW.section_schedule(8.0), f=f, tint=0.0, bulge=0.0, vis=1.0, rock_label=0.0)
        tile = CW.section_inset(440, 8.0, captions=False, dial=False, schedule=sch)
        a = tile[..., 3] > 128
        ys, xs = np.where(a)
        wid, hei = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        L = CW.section_layout(440)
        a_s = CW.SEC_R["sea"] * (1 - f) ** (-1.0 / 3.0) * L["R"]
        c_s = CW.SEC_R["sea"] * (1 - f) ** (2.0 / 3.0) * L["R"]
        se, ce = math.sin(math.radians(CW.SEC_ELEV)), math.cos(math.radians(CW.SEC_ELEV))
        assert wid == pytest.approx(2 * a_s, rel=0.02)
        assert hei == pytest.approx(2 * math.sqrt((c_s * ce) ** 2 + (a_s * se) ** 2), rel=0.03)


def test_an_inset_label_and_its_caption_are_far_apart_and_differ_in_role():
    spec = C.load(18)
    assert C.inset_label_problems(spec, frames=[60]) == []
    bad = clone(spec)
    next(e for e in bad["elements"] if e.get("key") == "scale")["at"]["frame"][1] = 0.6383     # the fix-3 position: 14 px apart
    assert any("apart" in p and "one phrase" in p for p in C.inset_label_problems(bad, frames=[60]))
    same = clone(spec)
    next(e for e in same["elements"] if e.get("key") == "scale")["role"] = "note"
    assert any("role" in p for p in C.inset_label_problems(same, frames=[60]))
    assert any("one phrase" in p for p in C.check(bad))


def test_the_kit_label_is_held_to_the_text_rules_and_the_7_px_label_is_refused():
    spec = C.load(18)
    kitspec = clone(spec)
    kitspec["elements"] = [e for e in kitspec["elements"] if not e.get("inset_label") and e.get("id") != "rock_leader"]
    next(e for e in kitspec["elements"] if e.get("id") == "inset")["kit"] = {"captions": False, "dial": False, "rock_label": True}
    pr = C.scene(kitspec, 60 / C.FPS, *_view(kitspec, 60))
    kit = C.kit_text_prims(pr)
    assert len(kit) == 1 and kit[0]["shown"] == "rock can flow" and kit[0]["glyphs"] and kit[0]["cap_px"] > 0
    assert kit[0]["cap_px"] * 390 / C.W < 8.0                                 # about 7.6 px at 390 px wide
    assert any("rock can flow" in p and "390" in p for p in C.phone_problems(kitspec, frames=[60]))
    bad = clone(kitspec)
    next(e for e in bad["elements"] if e.get("id") == "inset")["at"]["frame"][0] = 0.62          # the kit's label lands on the limb
    assert any("'rock can flow'" in p for p in C.text_clearance_problems(bad, frames=[30, 70]))
    # the composite lane's own label (note role, cap 44 px: 8.9 px at 390 px wide) passes
    assert C.phone_problems(spec, frames=[60]) == []


def test_a_leader_inside_an_inset_names_the_inset_and_starts_inside_its_ball():
    spec = C.load(18)
    assert not [p for p in R.leader_problems(spec) if "rock_leader" in p]
    bad = clone(spec)
    next(e for e in bad["elements"] if e.get("id") == "rock_leader").pop("inset")
    assert any("rock_leader" in p for p in R.leader_problems(bad))
    far = clone(spec)
    next(e for e in far["elements"] if e.get("id") == "rock_leader")["from"]["frame"] = [0.5, 0.5]
    assert any("rock_leader" in p for p in R.leader_problems(far))


def test_the_inset_ink_lies_inside_the_regions_the_rules_measure():
    import cutaway as CW
    w = 440
    L = CW.section_layout(w)
    reg = C.inset_ink_regions(w, L["c"])
    ex, ey, ea, eb = reg["ellipse"]
    col = reg["column"]
    for t in (0.5, 6.0, 14.0):
        tile = CW.section_inset(w, t, captions=False, dial=False, rock_label=True)
        ys, xs = np.where(tile[..., 3] > 12)
        cr = reg["circle"][2]
        inside = (((xs - ex) / ea) ** 2 + ((ys - ey) / eb) ** 2 <= 1.0) | ((xs - ex) ** 2 + (ys - ey) ** 2 <= cr ** 2) | ((xs >= col[0]) & (xs <= col[2]) & (ys >= col[1] - 2) & (ys <= col[3]))
        lab = L["rock_label_box"]
        label = (xs >= lab[0] - 2) & (xs <= lab[2] + 2) & (ys >= lab[1] - 4) & (ys <= lab[3] + 4)
        assert float((~(inside | label)).mean()) < 0.001, t               # all of the ink is accounted for


def test_text_over_the_lit_face_is_refused_not_only_low_contrast_text():
    spec = C.load(18)
    assert C.text_clearance_problems(spec, frames=[230, 280]) == []
    bad = clone(spec)
    next(e for e in bad["elements"] if e.get("key") == "pace")["at"]["frame"][0] = 0.30            # across the terminator onto dim lit land
    probs = C.text_clearance_problems(bad, frames=[230, 270])
    assert any("lit face" in p for p in probs)


def test_forced_arrivals_are_whole_lines_in_one_entrance_never_a_word_wipe():
    spec = C.load(29)
    assert C.reveal_order_problems(spec) == []
    assert C.cue_forced(spec, "cold") and C.cue_forced(spec, "would") and not C.cue_forced(spec, "hot") and not C.cue_forced(spec, "panel")
    for i in range(52, 68):
        ws = [q for q in C.scene(spec, i / C.FPS, *_view(spec, i)) if q["k"] == "text" and q.get("forced")]
        al = [q["alpha"] for q in ws]
        assert max(al) - min(al) < 1e-9                                   # one alpha for every forced word, on every frame
    full = [i for i in range(52, 70) if all(q["alpha"] >= 0.98 for q in C.scene(spec, i / C.FPS, *_view(spec, i)) if q["k"] == "text" and q.get("forced"))]
    assert full[0] <= 65
    bad = clone(spec)
    next(e for e in bad["elements"] if e["type"] == "panel")["forced_arrival"] = "wipe"           # the old one-word-per-frame reveal
    probs = C.reveal_order_problems(bad, frames=range(55, 70))
    assert any("do not arrive together" in p for p in probs)


def test_the_limb_is_the_visible_atmosphere_edge(monkeypatch):
    spec = C.load(31)
    p, cam = spec["plates"][0], C.cameras(spec)[0]
    assert 2.0 < C.atmosphere_px(p, cam) < 8.0
    # the fix-3 placement (plate 0.4695, unit at 0.7907) passes the solid-edge measure and fails the visible one
    old = clone(spec)
    for k in old["plates"][0]["move"]["keys"]:
        k["centre"][0] = 0.4695
    next(e for e in old["elements"] if e["type"] == "disclosure")["at"]["frame"][1] = 0.7907
    assert any("planet" in x or "limb" in x for x in C.disclosure_problems(old) + C.text_clearance_problems(old))
    monkeypatch.setattr(C, "atmosphere_px", lambda *a, **k: 0.0)
    assert C.disclosure_problems(old) + C.text_clearance_problems(old) == []
    monkeypatch.undo()
    assert C.text_clearance_problems(spec) == [] and C.disclosure_problems(spec) == []


def test_a_paper_edit_is_the_only_way_to_re_anchor_a_cue(tmp_path):
    spec = C.load(18)
    none = tmp_path / "none.md"
    none.write_text("no edits here\n", encoding="utf-8")
    probs = R.anchor_problems(spec, None, amend_path=none)
    assert any("11.2 [keep] is missing" in p for p in probs)                  # the statement on 'slowly' without the edit
    ok = tmp_path / "ok.md"
    ok.write_text("PAPER-EDIT shot 18: [11.2 keep] -> [8.8 slowly]\n", encoding="utf-8")
    assert R.anchor_problems(spec, None, amend_path=ok) == []
    assert R.anchor_problems(spec, None) == []                                # the amendment in the repository carries the edit


def test_shot_18_statement_is_on_the_spoken_word_and_the_rules_still_hold():
    spec = C.load(18)
    fall, pace, rock = (round(C.cue_time(spec, a) * C.FPS) for a in ("fall", "pace", "rock"))
    assert pace == fall                                                       # 'slowly'
    assert C.max_rows(spec) <= 5 and C.check(spec) == []
    full = (spec["frames"] - pace) / C.FPS
    assert full >= 1.5 + 1.0                                                  # read for far more than the 1.5 s rule
    e = next(e for e in spec["elements"] if e.get("key") == "rock")
    assert e["out_offset"] == pytest.approx(-0.35)
