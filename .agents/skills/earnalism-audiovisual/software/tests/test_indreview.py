"""The independent review that stands in place of a person (owner, 24 December 2026, CB/CC)."""
import hashlib
import json

import pytest

from eav import indreview

SHA = "a" * 64


def policy(tmp_path=None, models=("m-hears",), languages=None):
    """A review policy whose audio controls are a fixture: the capability check itself is monkeypatched."""
    return {"providers": {"gemini": {"review": {}}}}


@pytest.fixture
def hears(monkeypatch):
    monkeypatch.setattr(indreview, "hearers", lambda lang="en", policy=None: ["m-hears"] if lang == "en" else [])


def write(root, name="r1", **kw):
    doc = {"schema": indreview.SCHEMA, "reviewer": "reviewer-agent", "reviewer_kind": "agent", "maker": "maker-agent",
           "at": "2026-12-24T00:00:00+00:00", "verdict": "accept", "subjects": [{"kind": "film_master", "sha256": SHA}],
           "checked": ["frames"], "findings": [], "listening": "nobody", **kw}
    p = root / indreview.DIR / f"{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc), encoding="utf-8")
    return p


def test_an_accepting_review_of_the_exact_bytes_stands(tmp_path):
    write(tmp_path)
    got, why = indreview.find(tmp_path, "film_master", SHA)
    assert why is None and got["reviewer"] == "reviewer-agent" and got["listening"] == "nobody"
    assert indreview.find(tmp_path, "film_master", "b" * 64)[0] is None
    assert indreview.find(tmp_path, "narration_takes", SHA)[0] is None


@pytest.mark.parametrize("bad", [
    {"reviewer": "maker-agent"},                       # the maker
    {"reviewer": "owner"}, {"reviewer": "Jane Doe"}, {"reviewer_kind": "person"},
    {"quote": "looks good"}, {"owner_quote": "looks good"},
    {"checked": []}, {"maker": ""}, {"verdict": "reject"},
    {"findings": [{"severity": "medium", "detail": "x"}]},
])
def test_what_never_stands(tmp_path, bad):
    write(tmp_path, **bad)
    got, why = indreview.find(tmp_path, "film_master", SHA)
    assert got is None and why


def test_one_rejection_of_the_same_bytes_blocks(tmp_path):
    write(tmp_path, "a")
    write(tmp_path, "b", verdict="reject", reviewer="second-reviewer")
    assert indreview.find(tmp_path, "film_master", SHA)[0] is None


def test_a_model_hears_only_through_a_validated_check(tmp_path, hears):
    result = tmp_path / "heard.json"
    result.write_text("{}", encoding="utf-8")
    cite = {"model": "m-hears", "result": "heard.json", "sha256": hashlib.sha256(result.read_bytes()).hexdigest()}
    write(tmp_path, listening=cite)
    assert indreview.find(tmp_path, "film_master", SHA, "en")[0]["listening"] == "m-hears"
    assert indreview.find(tmp_path, "film_master", SHA, "bn")[0] is None          # no control in that language
    write(tmp_path, listening={**cite, "model": "m-deaf"})
    assert indreview.find(tmp_path, "film_master", SHA, "en")[0] is None
    write(tmp_path, listening={**cite, "sha256": "c" * 64})
    assert indreview.find(tmp_path, "film_master", SHA, "en")[0] is None


def test_nobody_listened_is_accepted_only_where_nobody_can_hear(tmp_path, hears):
    write(tmp_path, qc_accepted=["u1"])
    assert indreview.find(tmp_path, "film_master", SHA, "en")[0] is None           # a check exists: run it
    got = indreview.find(tmp_path, "film_master", SHA, "bn")[0]
    assert got["listening"] == "nobody" and got["qc_accepted"] == []               # nobody cannot accept a cut-off line


def test_the_repository_policy_has_no_bengali_hearer():
    assert indreview.hearers("bn") == []
