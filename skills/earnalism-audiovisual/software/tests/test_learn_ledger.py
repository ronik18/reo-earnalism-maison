"""The learning ledger and `eav retro`: outcome rows of root's autonomous picks, on synthetic roots only (nothing is
called, spent or published)."""
import json
from pathlib import Path

import pytest
from PIL import Image

from eav import choose_apply, cli, learn_ledger
from eav.choose_decide import Decision
from eav.record import Record
from tests.test_pick_decided_by import make_job, pick

JOB = "stills-0001"
SCOPE = f"stills-{JOB}"           # the revert scope (choose_run's scope.name)
FILM = 1
AUTO = choose_apply.AUTONOMOUS


def report(root, key, winner="2", critics=(("a", 4, 3), ("b", 2, 3)), dims=("composition", "anatomy")):
    """choose/<scope>/<key>/report.json as choose_run writes it: reviews[].scores[candidate][dimension]."""
    reviews = []
    for who, first, rest in critics:
        reviews.append({"reviewer": who, "role": "critic",
                        "scores": {winner: {d: (first if i == 0 else rest) for i, d in enumerate(dims)}}})
    reviews.append({"reviewer": "adv", "role": "devils_advocate", "scores": {winner: {d: 0 for d in dims}}})
    path = root / "choose" / SCOPE / key / "report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"reviews": reviews}))
    return path


def root_pick(root, key="s1-1", cand=2, job=JOB, **kw):
    """Root's pick of `key` (a pick file by root-autonomous) and its decision row, as `choose --apply` leaves them."""
    pick(root, job, {key: cand}, decided_by=AUTO)
    dec = Decision("pick", str(cand), {str(cand): 3.4, "1": 2.0}, 1.4, ["ok"])
    choose_apply.log_decision(root, f"{SCOPE}/{key}", dec, report(root, key, str(cand), **kw), 1, reviewers=["a", "b"])


def decided_at(root, *stamps):
    """Rewrite the `at` of the decision rows in order (log_decision stamps whole seconds, so two rows can tie)."""
    path = root / "decisions.jsonl"
    rows = [json.loads(l) for l in path.read_text().splitlines()]
    for r, at in zip(rows, stamps):
        r["at"] = at
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def owner_pick(root, key, cand, job=JOB):
    pick(root, job, {key: cand})


def collect(root, film=FILM):
    return learn_ledger.collect_outcomes(Record.load(root), film)


def film_score(root, findings, target="film-01"):
    (root / "quality").mkdir(exist_ok=True)
    path = root / "quality" / f"{target}.json"
    path.write_text(json.dumps({"target": target, "findings": findings}))
    Record.load(root).event("quality", "film_scored", {"target": target, "score": 70.0, "path": f"quality/{target}.json"})


def finding(fix, category="picture", detail="still is soft"):
    return {"category": category, "detail": detail, "fix": fix, "at_s": 3.0}


@pytest.fixture
def root(tmp_path):
    make_job(tmp_path, key="s1-1")
    return tmp_path


# --- the five named behaviours ----------------------------------------------------------------
def test_overrule_detected_when_later_pick_differs(root):
    root_pick(root)
    (row,) = collect(root)
    assert row["overruled"] is False and row["scope"] == f"{SCOPE}/s1-1" and row["key"] == "s1-1"
    owner_pick(root, "s1-1", 3)
    (row,) = collect(root)
    assert row["overruled"] is True and row["status"] == "observed"


def test_overrule_detected_for_a_clip_pick(root):
    film = root / "film" / "film-01"
    film.mkdir(parents=True)
    (film / "clip-picks.json").write_text(json.dumps({"sc1/2": "take-b"}))
    choose_apply.log_decision(root, "film-01-sc1-2", Decision("pick", "take-b", {"take-b": 3.0}, 1.0, []),
                              root / "choose" / "r.json", 1)
    (row,) = collect(root)
    assert row["key"] == "sc1/2" and row["overruled"] is False
    (film / "clip-picks.json").write_text(json.dumps({"sc1/2": "take-a"}))
    assert collect(root)[0]["overruled"] is True


def test_ledger_append_only(root):
    root_pick(root)
    (row,) = collect(root)
    learn_ledger.append(root, row)
    path = root / "learning" / "ledger.jsonl"
    first = path.read_bytes()
    learn_ledger.append(root, row)                                  # the same observation again: nothing written
    assert path.read_bytes() == first
    newer = {**row, "rework": True, "observed_at": "2999-01-01T00:00:00+00:00"}
    learn_ledger.append(root, newer)                                # a later observation is a new line
    assert path.read_bytes().startswith(first) and len(path.read_text().splitlines()) == 2
    kept = path.read_bytes()
    for bad in ({**row, "scores": {"composition": 0.0}},            # the prediction is never rewritten
                {**row, "winner": "3"},
                {**newer, "observed_at": "2000-01-01T00:00:00+00:00"},     # observed before the recorded observation
                {k: v for k, v in row.items() if k != "rework"},
                {**row, "overruled": "no"}):
        with pytest.raises(learn_ledger.LedgerError):
            learn_ledger.append(root, bad)
    assert path.read_bytes() == kept
    path.write_text(path.read_text() + "{broken")                   # a damaged ledger takes nothing more
    with pytest.raises(learn_ledger.LedgerError):
        learn_ledger.append(root, {**row, "key": "s9-9"})


def test_outcome_row_links_later_film_score_finding(root):
    root_pick(root)
    film_score(root, [finding("regenerate_still:s1-1"), finding("regenerate_still:s1-2", detail="other shot"),
                      finding("retime", "pacing", "still s1-1 lasts only 0.4 s")])
    (row,) = collect(root)
    assert row["rework"] is True and row["status"] == "observed"
    assert [(d["source"], d["code"]) for d in row["defects"]] == [("film-score", "picture/regenerate_still"),
                                                                  ("film-score", "pacing/retime")]
    assert all("s1-2" not in d["detail"] for d in row["defects"])


def test_pick_without_outcome_gets_pending_row(root):
    root_pick(root)
    (row,) = collect(root)
    assert (row["status"], row["overruled"], row["rework"], row["defects"]) == ("pending", False, False, [])
    assert row["scores"] == {"anatomy": 3.0, "composition": 3.0}       # critics' mean; the advocate is left out
    assert row["winner"] == "2" and row["policy_version"] == 1 and row["overall"] == 3.4
    learn_ledger.append(root, row)
    assert learn_ledger.read(root)[0]["status"] == "pending"


def test_lesson_candidate_only_after_two_occurrences(root):
    def row(scope, key, defects):
        return {"scope": scope, "key": key, "decided_at": "t", "overruled": False, "rework": bool(defects),
                "scores": {}, "defects": defects, "status": "observed"}
    soft = [{"source": "film-score", "code": "picture/regenerate_still", "detail": "soft"}]
    assert learn_ledger.lesson_candidates([row("a", "s1-1", soft)]) == []
    two = learn_ledger.lesson_candidates([row("a", "s1-1", soft), row("a", "s1-2", soft)])
    assert len(two) == 1 and "film-score:picture/regenerate_still" in two[0] and "2 picks" in two[0]
    assert learn_ledger.lesson_candidates([row("a", "s1-1", soft), {**row("a", "s1-1", soft), "rework": True}]) == []
    gone = {**row("a", "s1-2", soft), "superseded": True}
    assert learn_ledger.lesson_candidates([row("a", "s1-1", soft), gone]) == []


# --- more evidence, rates, the command -----------------------------------------------------------
def test_gate_qc_and_critique_findings_name_the_shot(root):
    root_pick(root)
    (root / "qc").mkdir()
    (root / "qc" / "report.json").write_text(json.dumps({"items": {"film-01": {
        "faces": {"flagged": [{"scene": "s1", "shot": 1, "key": "s1-1", "kind": "double_pupil", "severity": "fail",
                               "detail": "two pupils"}, {"scene": "s1", "shot": 2, "key": "s1-2", "kind": "x"}],
                  "fails": ["s1-1"]},
        "identity": {"flagged": [{"shot": 1, "key": "identity:s1-1:c1", "verdict": "fail", "reasons": ["wrong age"]}],
                     "fails": ["identity:s1-1:c1"]}}}}))
    rec = Record.load(root)
    rec.event("qc", "fail", {"failed": ["film-01:faces"]})
    rd = root / "make" / "critique" / "round-01"
    rd.mkdir(parents=True)
    (rd / "findings.json").write_text(json.dumps({"findings": [
        {"id": "pic:judged:faces", "evidence": ["qc/faces/s1/s1-1.faces.png"], "measured": "shot s1-1 looks wrong",
         "fix": {"command": "regenerate s1-1", "argv": []}},
        {"id": "pic:other", "evidence": [], "measured": "shot s1-10 odd", "fix": {"command": "x", "argv": []}}]}))
    rec.event("critique", "round", {"round": 1, "target": "film-01", "verdict": "open"})
    (row,) = collect(root)
    got = sorted((d["source"], d["code"]) for d in row["defects"])
    assert got == [("critique", "pic:judged:faces"), ("gate", "faces/double_pupil"), ("gate", "identity/fail"),
                   ("qc", "faces/fail"), ("qc", "identity/fail")]
    assert row["rework"] is True


def test_clean_pick_after_a_film_score_is_observed_not_pending(root):
    root_pick(root)
    film_score(root, [finding("regenerate_still:s1-2")])
    (row,) = collect(root)
    assert (row["status"], row["rework"], row["defects"]) == ("observed", False, [])


def test_findings_before_the_decision_are_not_outcomes(root):
    film_score(root, [finding("regenerate_still:s1-1")])
    root_pick(root)
    decided_at(root, "2999-01-01T00:00:00+00:00")
    (row,) = collect(root)
    assert row["defects"] == [] and row["status"] == "pending"


def test_rerender_of_the_scene_and_revert_are_rework(root):
    root_pick(root)
    rec = Record.load(root)
    for _ in range(3):
        rec.event("film", "scene_assembled", {"target": "film-01", "scene": "s1", "duration": 5.0})
    rec.event("film", "scene_assembled", {"target": "film-01", "scene": "s2", "duration": 5.0})
    (row,) = collect(root)
    assert [(d["source"], d.get("count")) for d in row["defects"]] == [("rerender", 2)]
    choose_apply.revert(Record.load(root), SCOPE, "s1-1")
    (row,) = collect(root)
    assert row["rework"] is True and row["overruled"] is False
    assert {d["source"] for d in row["defects"]} == {"rerender", "revert"}


def test_a_later_root_decision_supersedes_and_is_not_an_overrule(root):
    root_pick(root, cand=2)
    root_pick(root, cand=3)
    decided_at(root, "2026-12-06T10:00:00+00:00", "2026-12-06T10:05:00+00:00")
    first, second = collect(root)
    assert first["superseded"] is True and first["overruled"] is False
    assert second["superseded"] is False and second["overruled"] is False


def test_other_films_and_owner_picks_are_not_collected(root):
    root_pick(root)
    assert collect(root, film=2) == []
    choose_apply.log_decision(root, f"{SCOPE}/s1-1", Decision("needs_owner", None, {}, None, ["x"]), root / "r.json", 1)
    rows = [json.loads(l) for l in (root / "decisions.jsonl").read_text().splitlines()]
    rows.append({**rows[0], "decided_by": "owner", "at": "2026-12-06T00:00:00+00:00"})
    (root / "decisions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert len(collect(root)) == 1


def test_dimension_predictiveness_low_scores_that_met_a_defect(root):
    def row(scores, bad, status="observed"):
        return {"scope": f"s{len(scores)}{bad}{id(scores)}", "key": "k", "decided_at": "t", "overruled": False,
                "rework": bad, "scores": scores, "status": status}
    rows = [row({"anatomy": 2.0, "story": 4.0}, True), row({"anatomy": 2.5, "story": 4.0}, True),
            row({"anatomy": 4.0, "story": 4.0}, False), row({"anatomy": 3.5, "story": 4.0}, False),
            row({"anatomy": 1.0, "story": 4.0}, True, status="pending")]
    out = learn_ledger.dimension_predictiveness(rows)
    assert out == {"anatomy": 1.0, "story": 0.0}          # story never had a low score: no evidence either way


def test_retro_appends_prints_rates_and_is_idempotent(root, capsys):
    root_pick(root)
    film_score(root, [finding("regenerate_still:s1-1")])
    assert cli.main(["retro", "--root", str(root), "--film", "1"]) == 0
    out = capsys.readouterr().out
    assert "1 autonomous pick(s), 0 pending" in out and "overrule rate 0% (0/1)" in out and "rework rate 100% (1/1)" in out
    assert out.strip().splitlines()[-1].startswith("Next:") and out.count("Next:") == 1
    ledger = root / "learning" / "ledger.jsonl"
    before = ledger.read_bytes()
    assert len(before.splitlines()) == 1
    assert cli.main(["retro", "--root", str(root), "--film", "1"]) == 0
    assert ledger.read_bytes() == before                                  # nothing new: nothing appended
    owner_pick(root, "s1-1", 3)
    assert cli.main(["retro", "--root", str(root), "--film", "1"]) == 0
    assert "overrule rate 100% (1/1)" in capsys.readouterr().out
    rows = learn_ledger.read(root)
    assert len(rows) == 2 and rows[0]["overruled"] is False and rows[1]["overruled"] is True   # history kept


def test_retro_prints_a_lesson_candidate_for_a_pattern_seen_twice(tmp_path, capsys):
    make_job(tmp_path, key="s1-1")
    for key in ("s1-1", "s1-2"):
        Image.new("RGB", (16, 16), (9, 9, 9)).save(tmp_path / "stills" / JOB / f"{key}--c2.png")
        root_pick(tmp_path, key=key)
    film_score(tmp_path, [finding("regenerate_still:s1-1"), finding("regenerate_still:s1-2")])
    cli.main(["retro", "--root", str(tmp_path), "--film", "1"])
    out = capsys.readouterr().out
    assert out.count("Lesson candidate:") == 1 and "film-score:picture/regenerate_still seen in 2 picks" in out


def test_retro_without_picks_says_so(root, capsys):
    assert cli.main(["retro", "--root", str(root), "--film", "1"]) == 0
    out = capsys.readouterr().out
    assert "no root-autonomous picks" in out and not (root / "learning").exists()


def test_retro_reports_a_refused_row_and_stops(root, capsys):
    root_pick(root)
    assert cli.main(["retro", "--root", str(root), "--film", "1"]) == 0
    ledger = root / "learning" / "ledger.jsonl"
    row = json.loads(ledger.read_text())
    row["observed_at"] = "2999-01-01T00:00:00+00:00"        # a recorded observation later than any evidence now
    ledger.write_text(json.dumps(row) + "\n")
    capsys.readouterr()
    assert cli.main(["retro", "--root", str(root), "--film", "1"]) == 2
    out = capsys.readouterr().out
    assert "REFUSED" in out and "STOP" in out and "Next:" in out


def test_retro_is_registered_beside_choose():
    assert cli.COMMANDS["retro"] is cli.cmd_retro and "retro" in cli.SELF_NEXT


# --- review round 1 -----------------------------------------------------------------------------
def retro(root, capsys):
    rc = cli.main(["retro", "--root", str(root), "--film", "1"])
    return rc, capsys.readouterr().out


def test_redeciding_the_same_key_does_not_wedge_retro(root, capsys):
    root_pick(root)
    decided_at(root, "2026-12-06T10:00:00+00:00")
    assert retro(root, capsys)[0] == 0
    first = learn_ledger.read(root)[0]
    root_pick(root, cand=3, critics=(("a", 1, 1), ("b", 1, 1)))      # choose_run rewrites report.json in place
    decided_at(root, "2026-12-06T10:00:00+00:00", "2026-12-06T10:05:00+00:00")
    assert retro(root, capsys)[0] == 0
    rows = learn_ledger.read(root)
    old = [r for r in rows if r["decided_at"] == "2026-12-06T10:00:00+00:00"]
    assert old[-1]["superseded"] is True and old[-1]["scores"] == first["scores"] and old[-1]["winner"] == "2"
    assert old[-1]["observed_at"] == first["observed_at"]
    new = [r for r in rows if r["decided_at"] == "2026-12-06T10:05:00+00:00"]
    assert new and new[0]["winner"] == "3" and new[0]["scores"] == {"anatomy": 1.0, "composition": 1.0}
    before = (root / "learning" / "ledger.jsonl").read_bytes()
    assert retro(root, capsys)[0] == 0
    assert (root / "learning" / "ledger.jsonl").read_bytes() == before


def test_a_superseded_decision_with_evidence_keeps_its_observation_time(root, capsys):
    root_pick(root)
    decided_at(root, "2026-12-06T10:00:00+00:00")
    film_score(root, [finding("regenerate_still:s1-1")])
    assert retro(root, capsys)[0] == 0
    root_pick(root, cand=3)
    decided_at(root, "2026-12-06T10:00:00+00:00", "2026-12-06T10:05:00+00:00")
    assert retro(root, capsys)[0] == 0


def test_owner_choosing_roots_winner_again_is_not_an_overrule(root):
    root_pick(root)
    owner_pick(root, "s1-1", 3)
    assert collect(root)[0]["overruled"] is True
    owner_pick(root, "s1-1", 2)
    assert collect(root)[0]["overruled"] is False


def test_revert_then_owner_picks_roots_own_winner_is_not_an_overrule(root):
    root_pick(root)
    choose_apply.revert(Record.load(root), SCOPE, "s1-1")
    assert collect(root)[0]["overruled"] is False
    owner_pick(root, "s1-1", 2)
    assert collect(root)[0]["overruled"] is False


def test_roots_revert_after_the_owners_change_is_not_an_overrule_of_its_own_undo(root):
    root_pick(root)
    owner_pick(root, "s1-1", 3)
    root_pick(root, cand=2)                  # root decides again: the earlier row is superseded, the new one stands
    rows = collect(root)
    assert rows[0]["superseded"] is True and rows[1]["overruled"] is False


@pytest.mark.parametrize("content", [None, "{broken", "[1, 2]", '"text"'])
def test_unreadable_clip_picks_is_not_an_overrule(root, content):
    film = root / "film" / "film-01"
    film.mkdir(parents=True)
    choose_apply.log_decision(root, "film-01-sc1-2", Decision("pick", "take-b", {"take-b": 3.0}, 1.0, []),
                              root / "choose" / "r.json", 1)
    if content is not None:
        (film / "clip-picks.json").write_text(content)
    (row,) = collect(root)
    assert row["overruled"] is False and row["status"] == "pending"


def test_a_damaged_decisions_line_is_counted_and_printed(root, capsys):
    root_pick(root)
    with open(root / "decisions.jsonl", "a") as f:
        f.write('{"at": "2026-12-06T1\n')
        f.write("[1]\n")
    rc, out = retro(root, capsys)
    assert rc == 0 and "2 damaged line(s)" in out and "1 autonomous pick(s)" in out


def test_an_undecodable_decisions_file_stops_retro(root, capsys):
    root_pick(root)
    with open(root / "decisions.jsonl", "ab") as f:
        f.write(b"\xff\xfe\n")
    rc, out = retro(root, capsys)
    assert rc == 2 and "STOP" in out and "decisions.jsonl" in out and "Next:" in out
    assert not (root / "learning").exists()
    with pytest.raises(learn_ledger.LedgerError):
        collect(root)


def test_a_finding_may_name_the_shot_inside_a_path(root):
    root_pick(root)
    rec = Record.load(root)
    rd = root / "make" / "critique" / "round-01"
    rd.mkdir(parents=True)
    (rd / "findings.json").write_text(json.dumps({"findings": [
        {"id": "a:b", "evidence": ["qc/faces/s1/s1-1.faces.png"], "measured": "", "fix": {"command": "", "argv": []}},
        {"id": "c:d", "evidence": ["qc/faces/s1/s1-10.faces.png", "film-01-s1-1"], "measured": "",
         "fix": {"command": "", "argv": []}}]}))
    rec.event("critique", "round", {"round": 1, "target": "film-01", "verdict": "open"})
    (row,) = collect(root)
    assert [d["code"] for d in row["defects"]] == ["a:b"]
