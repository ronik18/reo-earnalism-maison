"""Fix pass 1 rules (review R1, R2, R5, R7; amendment 6 readings 1 to 5, 9, 10). Each rule has its test before its code."""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import composite as C           # noqa: E402
import credits as CR            # noqa: E402
import rules as R               # noqa: E402

BUILT = (31, 29)


def spec_of(n):
    return C.load(n)


def clone(spec):
    return json.loads(json.dumps(spec))


# ------------------------------------------------------------------ R1: the reading tail is the compositor's own

def test_text_tail_is_the_entrance_plus_one_and_a_half_seconds():
    assert R.ENTRANCE == pytest.approx(C.RUN - C.LEAD) == pytest.approx(0.25)
    assert R.READ_S == 1.5
    assert R.TAIL_TEXT == pytest.approx(1.75)
    assert R.TAIL_TEXT != C.RT.TAIL_TEXT            # the diagram kit's 2.2 s is not used here


def test_shot_31_label_sits_on_its_word_not_2_2_seconds_before_the_end():
    spec = spec_of(31)
    cue = next(c for c in spec["cues"] if c["action"] == "label")
    assert cue["word_t"] == pytest.approx(1.223, abs=1e-3)       # "Earth" in timing-v4
    assert cue["t"] == pytest.approx(cue["word_t"], abs=1e-6)
    assert spec.get("forced_moves", []) == []
    # the label is full 0.25 s later and still has at least 1.5 s on screen
    assert spec["duration"] - (cue["t"] + R.ENTRANCE) >= R.READ_S


def test_shot_29_late_text_cues_are_moved_to_the_tail_and_recorded():
    spec = spec_of(29)
    latest = round(spec["duration"] - R.TAIL_TEXT, 4)
    by = {c["action"]: c for c in spec["cues"]}
    assert latest == pytest.approx(2.4583, abs=1e-4)
    assert by["panel"]["t"] == pytest.approx(by["panel"]["word_t"], abs=1e-6)
    assert by["hot"]["t"] == pytest.approx(1.867, abs=1e-3)
    assert by["cold"]["t"] == pytest.approx(latest, abs=1e-4)
    assert by["would"]["t"] == pytest.approx(latest, abs=1e-4)
    assert by["cut"]["t"] == pytest.approx(latest, abs=1e-4)      # held with 'how cold' (amendment 6 reading 3)
    moved = {m["cue"]: m for m in spec["forced_moves"]}
    assert set(moved) == {"cold", "would"}                        # the cut is 0.009 s (inside a frame) ahead: no record needed
    assert moved["cold"]["reason"] == "tail" and moved["would"]["reason"] == "tail"
    for m in moved.values():
        assert m["t"] < m["word_t"] and m["word_t"] > latest
    assert any("tail" in line for line in spec["retime_log"])
    assert any("held at" in line and "cut" in line for line in spec["retime_log"])
    assert abs(by["cut"]["t"] - by["cut"]["word_t"]) < R.FRAME_TOL
    assert round(by["cut"]["t"] * 24) == round(by["cut"]["word_t"] * 24) == 59


def test_cue_to_word_errors_are_reported_per_cue():
    errs = R.cue_word_errors(spec_of(29))
    assert errs["panel"] == pytest.approx(0.0, abs=1e-6)
    assert errs["hot"] == pytest.approx(0.0, abs=1e-6)
    assert errs["cold"] == pytest.approx(2.4583 - 2.667, abs=2e-3)
    assert errs["would"] == pytest.approx(2.4583 - 3.467, abs=2e-3)
    assert "plate" not in R.cue_word_errors(spec_of(31))         # an unspoken cue has no word


# ------------------------------------------------------------------ R2: events, cuts, early cues

@pytest.mark.parametrize("n", BUILT)
def test_built_shots_pass_the_event_rules(n):
    spec = spec_of(n)
    assert R.event_problems(spec) == []
    assert R.cut_problems(spec) == []
    assert R.cue_problems(spec) == []


def test_more_than_one_new_element_in_0_4_s_is_refused():
    spec = clone(spec_of(29))
    for c in spec["cues"]:
        if c["action"] == "hot":
            c["t"] = 2.3                                          # 0.158 s before the cut and 'how cold'
    probs = R.event_problems(spec)
    assert probs and "0.4 s" in probs[0]
    # the same cue 0.5 s before the cut is fine
    for c in spec["cues"]:
        if c["action"] == "hot":
            c["t"] = 1.9
    assert R.event_problems(spec) == []


def test_arrivals_on_one_frame_are_one_event():
    spec = spec_of(29)
    ev = R.events(spec)
    assert [round(t, 3) for t, _ in ev] == [0.187, 1.867, 2.458]
    assert sorted(ev[2][1]) == ["cold", "cut", "would"]


def test_a_plate_cut_off_its_anchor_word_is_refused():
    spec = clone(spec_of(29))
    for c in spec["cues"]:
        if c["action"] == "cut":
            c["t"] = 2.0                                          # the old build: on "hot", 0.46 s early
    probs = R.cut_problems(spec)
    assert probs and "anchor word" in probs[0]


def test_a_cut_with_no_anchor_word_is_refused():
    spec = clone(spec_of(29))
    for c in spec["cues"]:
        if c["action"] == "cut":
            c["anchor"] = "t"
            c["word_t"] = None
    assert any("no anchor word" in p for p in R.cut_problems(spec))


def test_a_cue_earlier_than_its_word_without_a_tail_reason_is_refused():
    spec = clone(spec_of(31))
    for c in spec["cues"]:
        if c["action"] == "label":
            c["t"] = 0.883                                        # the first build: 0.34 s early, no tail reason
    probs = R.cue_problems(spec)
    assert probs and "earlier than its word" in probs[0]
    # a cue early only because its word falls inside the tail is explained
    spec = clone(spec_of(29))
    assert R.cue_problems(spec) == []
    assert {e["reason"] for e in R.early_cues(spec)} == {"tail"}
    # a cue held with the next, tail-moved cue is explained as "order"
    for c in spec["cues"]:
        if c["action"] == "cut":
            c["word_t"] = 2.9
    assert {e["cue"]: e["reason"] for e in R.early_cues(spec)} == {"cut": "order", "cold": "tail", "would": "tail"}
    assert R.cue_problems(spec) == []


def test_cue_unbound_to_anything_is_not_an_event():
    spec = spec_of(31)
    assert [t for t, _ in R.events(spec)] == [pytest.approx(1.223, abs=1e-3)]   # 'plate' at 0.0 shows nothing new


def test_plan_row_cues_finds_a_row_written_with_or_without_the_leading_zero(tmp_path):
    cue_col = "text 1.0 [alpha] 2.5 [beta]"
    rows = {"short": f"| 8 | T1 Plate | a | b | c | {cue_col} | x |", "padded": f"| 08 | T1 Plate | a | b | c | {cue_col} | x |",
            "wide": f"| 12 | T1 Plate | a | b | c | {cue_col} | x |"}
    for n, kinds in ((8, ("short", "padded")), (12, ("wide",))):
        for kind in kinds:
            plan = tmp_path / f"plan-{n}-{kind}.md"
            plan.write_text("| Shot | T |\n" + rows[kind] + "\n", encoding="utf-8")
            assert R.plan_row_cues(n, plan, tmp_path / "no-amendment.md") == [(1.0, "alpha"), (2.5, "beta")], (n, kind)
    with pytest.raises(KeyError):
        R.plan_row_cues(9, tmp_path / "plan-8-padded.md", tmp_path / "no-amendment.md")


def test_the_real_plan_row_of_a_single_digit_shot_is_found_as_written():
    assert R.plan_row_cues(8)           # '| 08 | T..' in direction-manifest-v4.md, shot 8 (the pkgc shim rewrote it until this fix)


# ------------------------------------------------------------------ R5: credits derived from the plate record

def test_the_credit_is_the_basis_string():
    assert CR.BASIS_CREDIT == "rendered from satellite data, not a live view or a photograph"
    plan = C.ROOT / "docs/media-studio/flagship/earth-stops"
    txt = (plan / "direction-manifest-v4.md").read_text(encoding="utf-8")
    for s in (CR.BASIS_CREDIT, CR.NIGHT, CR.STARS, CR.COMPOSITE, CR.LIGHTS, CR.CLOUDS):
        assert s in txt, s


def test_plate_record_matches_the_plan_and_the_earth_lane_shot_files():
    rec = CR.PLATE_RECORD
    assert {k for k, v in rec.items() if v.get("night_lightened")} == {"PL-5", "PL-9", "PL-10"}
    assert {k for k, v in rec.items() if v.get("stars_invented")} == {"PL-7", "PL-8", "PL-11"}      # fail closed until a starless render is recorded
    assert {k for k, v in rec.items() if v.get("lights_caption")} == {"PL-9", "PL-10"}
    assert CR.CLOUDS_CAPTION_SHOTS == {23, 56}
    assert {k for k, v in rec.items() if v.get("sea_ice_line")} == {"PL-6", "PL-6b", "PL-14", "PL-15", "PL-16", "PL-17"}
    shots = HERE.parent / "shots"
    for pid, v in rec.items():
        path = HERE.parent / CR.PLATE_SHOT_FILE[pid] if pid in CR.PLATE_SHOT_FILE else shots / f"pl-{int(pid[3:]):02d}.json"
        f = json.loads(path.read_text(encoding="utf-8"))
        floor = f["atmosphere_pass"]["night_side_floor"]
        assert (floor >= 0.02) == bool(v.get("night_lightened")), (pid, floor)     # the lightening is in the render itself
        day = f.get("maps", {}).get("day")
        assert (day == "day_8k_june_ice") == bool(v.get("sea_ice_line")), (pid, day)     # the ice line follows the day map
        if pid in CR.PLATE_SHOT_FILE:
            layers = f["layers"]
            assert not (layers["clouds"] or layers["night_lights"] or layers["stars"]), pid     # a V10 plate adds nothing else


def test_required_lines_per_shot():
    assert CR.required_lines(spec_of(31)) == [CR.BASIS_CREDIT]
    assert CR.required_lines(spec_of(29)) == [CR.MERGED_CREDIT, CR.NIGHT, CR.LIGHTS]      # 29-N4: one merged credit line


@pytest.mark.parametrize("n", BUILT)
def test_built_shots_carry_every_required_line(n):
    assert CR.credit_problems(spec_of(n)) == []


def test_a_shot_without_its_night_side_line_is_refused():
    spec = clone(spec_of(29))
    for e in spec["elements"]:
        if e.get("type") == "disclosure":
            e["lines"] = [ln for ln in e["lines"] if ln["key"] != "night"]
    probs = CR.credit_problems(spec)
    assert probs and any(CR.NIGHT in p for p in probs)


def test_the_short_credit_form_is_refused():
    spec = clone(spec_of(31))
    spec["strings"]["credit"] = "rendered from satellite data, not a photograph"
    probs = CR.credit_problems(spec)
    assert any("Basis form" in p or CR.BASIS_CREDIT in p for p in probs)


def test_a_credit_that_only_appears_on_a_cue_is_refused():
    spec = clone(spec_of(31))
    for e in spec["elements"]:
        if e.get("type") == "disclosure":
            e["cue"] = "label"
    assert any("every frame" in p for p in CR.credit_problems(spec))


# ------------------------------------------------------------------ R7: text lines at once; dim and retire

def _prim(y, key="x", alpha=1.0, **kw):
    return {"k": "text", "key": key, "shown": key, "text": key, "role": "credit", "xy": (100.0, float(y)), "alpha": alpha,
            "colour": "#fff", **kw}


def test_rows_group_text_on_one_baseline():
    prims = [_prim(225, "a"), _prim(226, "b"), _prim(280, "c"), _prim(225, "case_tag")]
    assert R.text_rows(prims) == [225.0, 280.0] or len(R.text_rows(prims)) == 2


def test_more_than_five_lines_at_once_is_refused():
    prims = [_prim(100 + 50 * k, f"l{k}") for k in range(6)]
    assert R.row_problems(prims, 1.0) and "6 text items" in R.row_problems(prims, 1.0)[0]
    assert R.row_problems(prims[:5], 1.0) == []


def test_invisible_and_tag_text_is_not_counted():
    prims = [_prim(100 + 50 * k, f"l{k}") for k in range(5)] + [_prim(500, "faint", alpha=0.01), _prim(600, "case_tag")]
    assert R.row_problems(prims, 1.0) == []


@pytest.mark.parametrize("n", BUILT)
def test_built_shots_never_show_more_than_five_lines(n):
    spec = spec_of(n)
    probs = C.line_problems(spec)
    assert probs == [], probs[:3]


def test_a_retired_statement_leaves_and_a_dimmed_one_fades():
    spec = clone(spec_of(31))
    spec["cues"].append({"t": 2.5, "anchor": "t", "action": "retire"})
    spec["cues"].append({"t": 2.0, "anchor": "t", "action": "dimmer"})
    lab = next(e for e in spec["elements"] if e.get("key") == "label")
    lab["out"] = "retire"
    assert C.visible_alpha(spec, lab, 1.5) == pytest.approx(1.0)
    assert C.visible_alpha(spec, lab, 3.0) == pytest.approx(0.0, abs=1e-9)
    lab.pop("out")
    lab["dim"] = {"cue": "dimmer", "alpha": 0.4}
    assert C.visible_alpha(spec, lab, 1.8) == pytest.approx(1.0)
    assert C.visible_alpha(spec, lab, 3.0) == pytest.approx(0.4, abs=1e-9)
    assert any("dim" in p for p in C.validate({**spec, "elements": [dict(lab, dim={"cue": "nowhere", "alpha": 0.4})]}))
