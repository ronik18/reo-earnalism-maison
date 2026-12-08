"""depicts: the advisory per-clause lint L13 (opt-in, never a refusal, never a hash or cache-key change)."""
import copy
import json
from pathlib import Path

from eav import depicts, film, shotlint, shotplan

FIX = json.loads((Path(__file__).parent / "fixtures" / "scene14.json").read_text(encoding="utf-8"))
C8A, C8B = "কোন্‌খানে গিয়া প্রভাত হইবে,", "এবং সেই নিরানন্দ প্রভাতে"   # the two spoken clauses of shot 8


def _scene(depicts_by_shot=None):
    sc = {**FIX["scene"], **copy.deepcopy(FIX["input"])}
    for n, d in (depicts_by_shot or {}).items():
        sc["shots"][n - 1]["depicts"] = d
    return sc


def _plan(depicts_by_shot=None):
    return shotplan.plan(_scene(depicts_by_shot), FIX["timing"], FIX["bible"])


def _all_clauses(sp):
    return {s["n"]: depicts.spoken_clauses(s) for s in sp["shots"]}


def _full():
    base = _plan()
    return {n: [{"clause": c, "shows": f"prop of shot {n}"} for c in cl] for n, cl in _all_clauses(base).items() if cl}


def _l13(sp):
    return [m for c, m in shotlint.lint(sp) if c == "L13?"]


def test_two_clauses_in_one_shot_use_the_voice_clause_splitter():
    s = next(s for s in _plan()["shots"] if s["n"] == 8)
    assert depicts.spoken_clauses(s) == [C8A, C8B]


def test_every_clause_covered_gives_no_advice():
    sp = _plan(_full())
    assert _l13(sp) == []
    assert depicts.advice(sp) == []


def test_a_gap_names_the_clause():
    d = _full()
    d[8] = [{"clause": C8A, "shows": "a street lamp at dawn"}]   # the second clause has no entry
    sp = _plan(d)
    out = _l13(sp)
    assert len(out) == 1 and "shot 8" in out[0] and C8B in out[0] and "L13" not in out[0]
    assert shotlint.lint(sp)[-1][0] == "L13?"


def test_a_shot_with_an_empty_depicts_list_lists_all_its_clauses():
    sp = _plan({8: []})
    assert len(_l13(sp)) == 2


def test_no_depicts_anywhere_reports_nothing_and_changes_nothing():
    sp = _plan()
    assert "depicts" not in sp and _l13(sp) == []
    assert depicts.markdown_section(sp) == []
    assert "Word to prop" not in shotplan.av_markdown(sp)


def test_clause_depicts_is_pure_on_a_shot_and_matches_loosely():
    shot = {"n": 3, "sound": {"vo": "the babus set up a drinking party, and sang."},
            "depicts": [{"clause": "The babus set up a drinking party", "shows": "man with a wine goblet and cane"}]}
    out = depicts.clause_depicts(shot)
    assert [c for c, _ in out] == ["L13?"] and "and sang." in out[0][1]
    assert depicts.clause_depicts(shot, ["the babus set up a drinking party,"]) == []
    assert depicts.clause_depicts({"n": 1, "sound": {"vo": "a b."}}) == []   # no depicts list: nothing


def test_the_lint_never_raises_on_bad_data():
    for bad in (None, 5, "x", {"clause": 1}, [None, 3, {"clause": None, "shows": 4}, {"clause": "", "shows": ""}]):
        shot = {"n": 1, "sound": {"vo": "one two, three."}, "depicts": bad}
        assert isinstance(depicts.clause_depicts(shot), list)
    for sp in ({}, {"shots": None}, {"shots": [{"n": 1, "start": 0}], "depicts": [1]}, {"shots": [{"n": 1}], "depicts": {"1": 7}},
               {"shots": [{"n": 1, "start": 0, "sound": None, "depicts": []}]}):
        assert isinstance(depicts.advice(sp), list) and isinstance(depicts.markdown_section(sp), list)
    assert depicts.clause_depicts("not a shot") == []


def test_depicts_never_changes_the_plan_hash_or_a_shot_cache_key():
    plain, withd = _plan(), _plan(_full())
    assert withd["depicts"] and "depicts" not in plain
    assert all("depicts" not in s for s in withd["shots"])
    assert plain["shots"] == withd["shots"]
    assert shotplan.plan_sha256(plain) == shotplan.plan_sha256(withd)
    for a, b in zip(plain["shots"], withd["shots"]):
        assert film._shot_key(a, {}, 24) == film._shot_key(b, {}, 24)


def test_a_depicts_data_edit_does_not_unapprove_a_plan():
    plain, withd = _plan(), _plan(_full())
    assert shotplan.check(plain) == shotplan.check(withd)


def test_the_reviewer_script_gets_the_word_to_prop_pairs_only_with_data():
    d = _full()
    d[8] = [{"clause": C8A, "shows": "a street lamp at dawn"}]
    md = shotplan.av_markdown(_plan(d))
    assert "Word to prop" in md and "a street lamp at dawn" in md and C8A in md
    assert "1 clause(s)" in md and "L13?" in md
    assert "Word to prop" not in shotplan.av_markdown(_plan())
