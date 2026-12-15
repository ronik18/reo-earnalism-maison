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


def _lesson(**kw):
    return {"id": "LR-x", "date": "2026-12-15", "title": "t", "what": "w", "evidence": "e",
            "covers": ["voice.expressive"], "gate": None, "status": "open", **kw}


def _problems_of(**kw):
    doc = copy.deepcopy(lr.load())
    doc["lessons"].append(_lesson(**kw))
    return [m for m in lr.problems(doc) if m.startswith("LR-x")]


def test_scope_reviewer_and_promoter_are_optional_and_checked_when_given():
    assert _problems_of() == [] and lr.scope_of(_lesson()) == "global"          # an entry without them is read as global
    assert _problems_of(scope="global", reviewed_by="an independent reviewer", promoted_by="root") == []
    assert _problems_of(scope="title", scope_ref="some-title") == []
    assert lr.scope_of(_lesson(scope="series", scope_ref="some-series")) == "series"
    assert any("needs scope_ref" in m for m in _problems_of(scope="title"))
    assert any("needs scope_ref" in m for m in _problems_of(scope="series", scope_ref=" "))
    assert any("names no scope_ref" in m for m in _problems_of(scope="global", scope_ref="x"))
    assert any("not one of" in m for m in _problems_of(scope="film"))
    assert any("not one of" in m for m in _problems_of(scope_ref="x"))             # a ref without a scope
    assert any("reviewed_by is empty" in m for m in _problems_of(reviewed_by=""))
    assert any("promoted_by is empty" in m for m in _problems_of(promoted_by=None))


def test_a_retired_lesson_keeps_its_record_and_covers_nothing():
    gated = copy.deepcopy(lr.load())
    lesson = next(e for e in gated["lessons"] if e["status"] == "gated" and e["covers"])
    covered = lesson["covers"][0]
    others = [e for e in gated["lessons"] if e is not lesson and e["status"] == "gated" and covered in e["covers"]]
    for e in others:                                   # leave this one lesson as the only cover
        e["covers"] = [c for c in e["covers"] if c != covered]
    assert lr.owed([covered + ":x"], gated) == []
    lesson["status"] = "retired"
    lesson["retired"] = {"date": "2026-12-31", "reason": "the gate it named was replaced", "by": "root"}
    assert lr.problems(gated) == []                    # the gate text stays, as the record
    assert lr.owed([covered + ":x"], gated) == [covered]
    assert lesson["id"] not in lr.open_lessons(gated)


def test_retirement_needs_a_day_a_reason_and_a_name():
    ok = {"date": "2026-12-20", "reason": "r", "by": "root"}
    assert _problems_of(status="retired", retired=ok) == []
    assert any("needs retired" in m for m in _problems_of(status="retired"))
    assert any("needs retired" in m for m in _problems_of(status="retired", retired={**ok, "reason": ""}))
    assert any("not a YYYY-MM-DD day" in m for m in _problems_of(status="retired", retired={**ok, "date": "20 Dec"}))
    assert any("not a YYYY-MM-DD day" in m for m in _problems_of(status="retired", retired={**ok, "date": "2026-13-01"}))
    assert any("before the lesson's own date" in m for m in _problems_of(status="retired", retired={**ok, "date": "2026-12-01"}))
    assert any("retired is given but the status" in m for m in _problems_of(retired=ok))
    assert any("not one of gated, open, retired" in m for m in _problems_of(status="closed"))
