"""The lessons registry names a real gate for every gated lesson and reports the critique failures nothing covers."""
import copy

from eav import lessons_registry as lr


def test_the_shipped_registry_is_healthy():
    assert lr.problems() == []


def test_owed_lists_only_failures_no_gated_lesson_covers():
    doc = lr.load()
    assert lr.owed(["score.theme_fit:judged:score_theme_fit"], doc) == []          # LR-001 and LR-002 cover it
    assert lr.owed(["voice.expressive:judged:voice_expressiveness"], doc) == ["voice.expressive"]
    assert lr.owed(["voice.expressive:a", "voice.expressive:b"], doc) == ["voice.expressive"]


def test_an_open_lesson_covers_nothing():
    doc = copy.deepcopy(lr.load())
    doc["lessons"].append({"id": "LR-x", "date": "d", "title": "t", "what": "w", "evidence": "e",
                           "covers": ["voice.expressive"], "gate": None, "status": "open"})
    assert lr.owed(["voice.expressive:a"], doc) == ["voice.expressive"]
    assert "LR-x" in lr.open_lessons(doc)


def test_a_gated_lesson_with_a_missing_gate_is_a_problem():
    doc = copy.deepcopy(lr.load())
    doc["lessons"][0]["gate"] = {"kind": "check", "ref": "no_such_check"}
    doc["lessons"][1]["gate"] = {"kind": "lint", "ref": "L99"}
    doc["lessons"][2]["gate"] = {"kind": "policy", "ref": "retention.no_such_function"}
    doc["lessons"][3]["gate"] = {"kind": "test", "ref": "tests/test_nothing.py::test_x"}
    doc["lessons"][4]["gate"] = {"kind": "expectation", "ref": "no.such"}
    bad = lr.problems(doc)
    assert len(bad) == 5 and all(m.startswith("LR-00") for m in bad)


def test_ids_are_unique_and_an_open_lesson_names_no_gate():
    doc = copy.deepcopy(lr.load())
    doc["lessons"][0]["status"] = "open"                  # still carries its gate
    doc["lessons"].append(dict(doc["lessons"][1]))        # a repeated id
    doc["lessons"][-1]["id"] = doc["lessons"][1]["id"]
    out = lr.problems(doc)
    assert any("repeated" in m for m in out) and any("names no gate" in m for m in out)
