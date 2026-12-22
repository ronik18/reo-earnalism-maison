"""Shot 37, revision shot-37-v6r1 (timing v6, the sentence of 22 December 2026): the footage is one unbroken run of MV-3 files 70 to 260,
the printed line is the contract v5 draft's line word for word, the inset shows flow, then currents, then the label of the field in that
order and on their words, nothing says `all`, no field line is drawn, the last label has its reading time, and the accepted spec and its
timing are left as they were."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import rev6 as R        # noqa: E402
import limbshots as L   # noqa: E402

M = R.M
SENTENCE = "Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field"
ACCEPTED_SPEC_SHA256 = hashlib.sha256((HERE / "shots/shot-37.json").read_bytes()).hexdigest()


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()


@pytest.fixture(scope="module")
def spec37():
    with R.v6():
        s = R.load(37)
        try:
            M.input_frame(s, 0)
        except Exception:
            pytest.skip("the rendered input frames are not in this checkout")
    return s


@pytest.fixture
def spec(spec37):
    """The revision's spec with moving.py bound to timing v6 for this one test; the binding is put back when the test ends."""
    with R.v6():
        yield spec37


def test_the_footage_is_one_unbroken_run_of_files_70_to_260(spec):
    nf = int(spec["frames"])
    assert nf == 191 and spec["source"]["clip"] == "MV-3"
    nums = [M.input_file(spec, i) for i in range(nf)]
    assert nums == list(range(70, 261))
    assert M.continuity_problems(spec) == []
    assert "zoom_end" not in spec["source"]["window"]


def test_the_window_is_the_accepted_builds(spec):
    acc = json.loads((HERE / "shots/shot-37.json").read_text(encoding="utf-8"))
    assert spec["source"]["window"] == acc["source"]["window"] and spec["source"]["size"] == acc["source"]["size"]
    assert spec["unit"] == acc["unit"] and spec["case_tag"] == acc["case_tag"] == "Today"


def test_the_lanes_own_checks_pass(spec):
    assert R.check(spec) == []


def test_the_printed_line_is_the_contract_v5_drafts_line_word_for_word(spec):
    c = json.loads(R.CONTRACT5.read_text(encoding="utf-8"))
    sc = next(x for x in c["scenes"] if x["scene"] == "es09")
    assert any(("'" + SENTENCE + "'") in m for m in sc["must_show"])
    sent = next(e for e in spec["elements"] if e.get("sentence"))
    assert " ".join(sent["lines"]) == SENTENCE == spec["required_sentence"]
    assert "cue" not in sent                         # it stands for the whole shot


def test_every_string_on_screen_is_listed_and_none_says_all(spec):
    seen = set()
    for i in range(int(spec["frames"])):
        seen |= {p["shown"] for p in M.text_prims(spec, i / R.FPS) if p["alpha"] > 0.02}
    want = {"Today", "rendered from", "satellite data,", "not a live view", "or a photograph", "Liquid iron flowing in",
            "Earth's outer core", "drives electric", "currents, and those", "currents make", "most of our", "magnetic field",
            "schematic,", "not to scale", "electric currents"}
    assert seen == want
    words = " ".join(sorted(seen)).lower().replace(",", " ").split()
    assert "all" not in words and "most" in words
    assert not any(ch.isdigit() for ch in "".join(seen))


def test_no_field_line_no_spin_arrow_and_no_label_on_the_empty_limb(spec):
    kinds = {e["type"] for e in spec["elements"]}
    assert kinds == {"text", "inset", "leader", "chain"}
    assert not any(e.get("to_limb") for e in spec["elements"])


def test_flow_then_currents_then_field_each_at_or_before_its_word(spec):
    rows = {r["element"]: r for r in R.cue_table(spec)}
    order = ["outer core drawn as liquid", "marks moving in the outer core", "ring of current", "text 'magnetic field'"]
    firsts = [rows[k]["first_shown_frame"] for k in order]
    assert firsts == sorted(firsts) and len(set(firsts)) == 4
    for r in rows.values():
        assert r["first_shown_frame"] <= r["word_frame"] + 1e-9, r
    assert rows["text 'electric currents'"]["first_shown_frame"] > rows["marks moving in the outer core"]["whole_from_frame"]
    assert rows["text 'magnetic field'"]["first_shown_frame"] > rows["text 'electric currents'"]["whole_from_frame"]


def test_the_last_label_is_whole_for_a_second_and_a_half_before_the_cut(spec):
    rows = {r["element"]: r for r in R.cue_table(spec)}
    assert rows["text 'magnetic field'"]["whole_frames_to_the_cut"] >= 36
    assert [m["cue"] for m in spec["forced_moves"]] == ["field"]          # moved early by the reading-tail rule, and only that one


def test_the_flow_and_the_currents_are_still_drawn_when_the_field_is_named(spec):
    card = next(e for e in spec["elements"] if e.get("dynamo"))
    st = R.dynamo_state(spec, card, (int(spec["frames"]) - 1) / R.FPS)
    assert st["fill"] == 1.0 and st["flow"] == 1.0 and st["ring"] == 1.0


def test_the_marks_move_on_every_frame_once_they_are_in(spec):
    card = next(e for e in spec["elements"] if e.get("dynamo"))
    ph = [R.dynamo_state(spec, card, i / R.FPS)["phase"] for i in range(int(spec["frames"]))]
    moving = [b - a for a, b in zip(ph, ph[1:]) if a > 0]
    assert min(moving) > 0 and max(moving) <= 1 / R.FPS + 1e-9


def test_the_ring_of_current_lies_in_the_outer_core_and_has_no_arrowhead(spec):
    out_, in_ = R.core_shares()
    assert in_ < R.RING[0] < out_ and R.RING[1] < R.RING[0]
    card = next(e for e in spec["elements"] if e.get("dynamo"))
    pts = [p for seg in R.ring_points(card, 1.0) for p in seg]
    cx, cy = card["c"]
    assert max(abs(x - cx) for x, _ in pts) <= R.RING[0] * card["r"] + 1e-6
    assert max(abs(y - cy) for _, y in pts) <= R.RING[1] * card["r"] + 1e-6


def test_the_accepted_spec_and_timing_are_as_they_were_after_a_v6_load():
    with R.v6():
        R.load(37)
    assert hashlib.sha256((HERE / "shots/shot-37.json").read_bytes()).hexdigest() == ACCEPTED_SPEC_SHA256
    assert M.C.TIMING.name == "timing-v5.json" and M.CONTRACT.name == "contract-v4.json"
    acc = M.load(37)
    assert int(acc["frames"]) == 140 and "revision" not in acc


def test_a_timing_file_that_is_not_the_pinned_one_is_refused(monkeypatch):
    monkeypatch.setattr(R, "TIMING6_SHA256", "0" * 64)
    with pytest.raises(RuntimeError):
        with R.v6():
            pass
