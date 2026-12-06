"""Applying, recording, logging and reverting a pick judge's decisions (synthetic roots only)."""
import argparse
import json
from unittest import mock

import pytest

from eav import choose_apply as ca
from eav import cli
from eav.choose_decide import Decision
from eav.record import Record
from tests.test_pick_decided_by import make_job, pick

KEY = "s1-1"
PASS = {"eyes": 2, "hands_detached": False, "anachronisms": [], "anchor_similarity": 0.9, "pass": True,
        "needs_review": False, "notes": []}
REVIEW = {**PASS, "pass": False, "needs_review": True, "notes": ["profile face with 1 visible eye"]}
FAIL = {**PASS, "anachronisms": ["gas cylinder"], "pass": False, "notes": ["anachronism: gas cylinder"]}


def dec(winner, status="pick"):
    return Decision(status=status, winner=winner, scores={"1": 3.0, "2": 3.5}, margin=0.5, reasons=["clear"])


def gate(root, job, key, n, doc):
    (root / "stills" / job / f"{key}--c{n}.gate.json").write_text(json.dumps(doc))


def picks(root):
    return [a for a in Record.load(root).data["artifacts"] if a["kind"] == "stills_pick"]


def pick_doc(root, i=-1):
    return json.loads((root / picks(root)[i]["path"]).read_text())


def rows(root):
    p = root / "decisions.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.is_file() else []


# --- stills ------------------------------------------------------------------------------------
def test_apply_stills_records_a_root_autonomous_pick(tmp_path):
    job = make_job(tmp_path)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    doc = pick_doc(tmp_path)
    assert doc["decided_by"] == "root-autonomous" and doc["choices"][KEY]["candidate"] == 2


def test_apply_stills_only_eligible_is_applied_and_other_statuses_are_not(tmp_path):
    job = make_job(tmp_path, key=KEY)
    ca.apply_stills(Record.load(tmp_path), job,
                    {KEY: dec("3", "only_eligible"), "s2-1": dec(None, "needs_owner"), "s3-1": dec(None, "no_pick_redo")}, {})
    assert list(pick_doc(tmp_path)["choices"]) == [KEY]


def test_apply_stills_with_nothing_to_apply_writes_nothing(tmp_path):
    job = make_job(tmp_path)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec(None, "needs_owner")}, {})
    assert picks(tmp_path) == []


def test_apply_stills_passes_review_override_not_fail_override(tmp_path):
    job = make_job(tmp_path)
    seen = {}
    with mock.patch.object(cli, "cmd_pick", side_effect=lambda a: seen.update(vars(a))):
        ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {KEY: "reviewers cite: the second eye is behind the hair"})
    assert seen["decided_by"] == "root-autonomous"
    assert seen["override"] == [f"{KEY}=reviewers cite: the second eye is behind the hair"]
    assert not seen["override_fail"]
    assert json.loads(open(seen["choices"]).read()) == {KEY: 2}


def test_review_gate_winner_is_recorded_with_the_cited_reason(tmp_path):
    job = make_job(tmp_path)
    gate(tmp_path, job, KEY, 2, REVIEW)
    (tmp_path / "gate-calibration.json").write_text("{}")
    with pytest.raises(cli.Stop):   # calibrated and needs review: not without a cited reason
        ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {KEY: "second eye is behind the hair"})
    assert pick_doc(tmp_path)["overrides"][KEY]["reason"] == "second eye is behind the hair"


def test_review_override_for_a_key_with_no_pick_is_ignored(tmp_path):
    job = make_job(tmp_path)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {"other-1": "why"})
    assert "overrides" not in pick_doc(tmp_path)


def test_certain_fail_winner_raises_and_records_nothing(tmp_path):
    job = make_job(tmp_path)
    gate(tmp_path, job, KEY, 2, FAIL)
    with pytest.raises(cli.Stop):
        ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {KEY: "trying to talk past a fail"})
    assert picks(tmp_path) == []


def test_apply_twice_is_idempotent(tmp_path):
    job = make_job(tmp_path)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    assert len(picks(tmp_path)) == 1
    assert len([e for e in Record.load(tmp_path).data["events"] if e["stage"] == "pick"]) == 1


def test_apply_a_different_winner_over_its_own_pick_replaces_it(tmp_path):
    job = make_job(tmp_path)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("3")}, {})
    assert pick_doc(tmp_path)["choices"][KEY]["candidate"] == 3 and len(picks(tmp_path)) == 2


def test_apply_after_an_owners_own_pick_does_not_overwrite(tmp_path):
    job = make_job(tmp_path)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    pick(tmp_path, job, {KEY: 3})   # the owner's own later pick: no decided_by
    with pytest.raises(ca.OwnerPickKept):
        ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    assert len(picks(tmp_path)) == 2 and pick_doc(tmp_path)["choices"][KEY]["candidate"] == 3


def add_key(root, job, key, cands=(1, 2)):
    from PIL import Image
    for c in cands:
        Image.new("RGB", (16, 16), (0, 0, 10 * c)).save(root / "stills" / job / f"{key}--c{c}.png")


def test_apply_reports_an_owner_held_key_and_still_applies_the_others(tmp_path):
    job = make_job(tmp_path)
    add_key(tmp_path, job, "s2-1")
    pick(tmp_path, job, {"s2-1": 1})   # the owner picked s2-1
    with pytest.raises(ca.OwnerPickKept):
        ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2"), "s2-1": dec("2")}, {})
    assert len(picks(tmp_path)) == 1   # nothing was written by the refused call
    refused = []
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2"), "s2-1": dec("2")}, {}, refused=refused)
    assert [k for k, _ in refused] == ["s2-1"]
    assert {k: v["candidate"] for k, v in pick_doc(tmp_path)["choices"].items()} == {KEY: 2, "s2-1": 1}


def test_non_scene_job_pick_carries_the_other_current_picks_over(tmp_path):
    job = make_job(tmp_path)
    add_key(tmp_path, job, "s2-1")
    pick(tmp_path, job, {"s2-1": 1})
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    assert {k: v["candidate"] for k, v in pick_doc(tmp_path)["choices"].items()} == {KEY: 2, "s2-1": 1}
    # s2-1 is still the owner's: root cannot overwrite it afterwards, and cannot revert it
    with pytest.raises(ca.OwnerPickKept):
        ca.apply_stills(Record.load(tmp_path), job, {"s2-1": dec("2")}, {})
    with pytest.raises(ca.OwnerPickKept):
        ca.revert(Record.load(tmp_path), f"stills-{job}", "s2-1")
    ca.revert(Record.load(tmp_path), f"stills-{job}", KEY)
    assert {k: v["candidate"] for k, v in pick_doc(tmp_path)["choices"].items()} == {"s2-1": 1}


def test_a_key_removed_by_revert_can_be_applied_again(tmp_path):
    job = make_job(tmp_path)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    ca.revert(Record.load(tmp_path), f"stills-{job}", KEY)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("3")}, {})
    assert cli._latest_pick(Record.load(tmp_path), job)[KEY]["candidate"] == 3


def test_an_owner_pick_is_never_overwritten_even_without_a_root_pick_before_it(tmp_path):
    job = make_job(tmp_path)
    pick(tmp_path, job, {KEY: 1})
    with pytest.raises(ca.OwnerPickKept):
        ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})


def test_scene_bound_job_keeps_the_other_scenes_picks_without_carrying_them(tmp_path):
    job = make_job(tmp_path, scenes=["s1", "s2"])
    add_key(tmp_path, job, "s2-1")
    pick(tmp_path, job, {"s2-1": 1})
    seen = {}
    real = cli.cmd_pick
    with mock.patch.object(cli, "cmd_pick", side_effect=lambda a: (seen.update(vars(a)), real(a))):
        ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    assert json.loads(open(seen["choices"]).read()) == {KEY: 2}
    assert {k: v["candidate"] for k, v in pick_doc(tmp_path)["choices"].items()} == {KEY: 2, "s2-1": 1}


# --- clips -------------------------------------------------------------------------------------
def test_apply_clip_writes_clip_picks_entry(tmp_path):
    film = tmp_path / "film" / "film-01"
    film.mkdir(parents=True)
    (film / "clip-picks.json").write_text(json.dumps({"sc1/2": "take-b"}))
    path = ca.apply_clip(film, "sc1", 1, "take-a")
    assert path == film / "clip-picks.json"
    assert json.loads(path.read_text()) == {"sc1/1": "take-a", "sc1/2": "take-b"}
    prov = json.loads((film / "clip-picks.provenance.json").read_text())
    assert prov["sc1/1"]["decided_by"] == "root-autonomous" and prov["sc1/1"]["previous"] is None
    assert "sc1/2" not in prov and prov["sc1/1"]["at"]


def test_apply_clip_creates_the_file_when_absent(tmp_path):
    film = tmp_path / "film-01"
    path = ca.apply_clip(film, "sc1", 3, "take-a")
    assert json.loads(path.read_text()) == {"sc1/3": "take-a"}


def test_apply_clip_keeps_owner_entry(tmp_path):
    film = tmp_path
    (film / "clip-picks.json").write_text(json.dumps({"sc1/1": "owner-take"}))
    with pytest.raises(ca.OwnerPickKept):
        ca.apply_clip(film, "sc1", 1, "take-a")
    assert json.loads((film / "clip-picks.json").read_text()) == {"sc1/1": "owner-take"}
    assert not (film / "clip-picks.provenance.json").exists()


def test_apply_clip_keeps_an_entry_the_owner_changed_after_root_wrote_it(tmp_path):
    ca.apply_clip(tmp_path, "sc1", 1, "take-a")
    (tmp_path / "clip-picks.json").write_text(json.dumps({"sc1/1": "owner-take"}))
    with pytest.raises(ca.OwnerPickKept):
        ca.apply_clip(tmp_path, "sc1", 1, "take-a")
    assert json.loads((tmp_path / "clip-picks.json").read_text()) == {"sc1/1": "owner-take"}


def test_apply_clip_same_value_as_owner_is_a_no_op_without_provenance(tmp_path):
    (tmp_path / "clip-picks.json").write_text(json.dumps({"sc1/1": "take-a"}))
    ca.apply_clip(tmp_path, "sc1", 1, "take-a")
    assert not (tmp_path / "clip-picks.provenance.json").exists()


def test_apply_twice_is_idempotent_for_clips(tmp_path):
    ca.apply_clip(tmp_path, "sc1", 1, "take-a")
    before = (tmp_path / "clip-picks.provenance.json").read_text()
    ca.apply_clip(tmp_path, "sc1", 1, "take-a")
    assert (tmp_path / "clip-picks.provenance.json").read_text() == before
    assert json.loads((tmp_path / "clip-picks.json").read_text()) == {"sc1/1": "take-a"}


def test_apply_clip_replaces_its_own_earlier_pick_and_remembers_the_previous(tmp_path):
    ca.apply_clip(tmp_path, "sc1", 1, "take-a")
    ca.apply_clip(tmp_path, "sc1", 1, "take-b")
    prov = json.loads((tmp_path / "clip-picks.provenance.json").read_text())["sc1/1"]
    assert prov["previous"] == "take-a" and prov["winner"] == "take-b"


# --- log ---------------------------------------------------------------------------------------
def test_log_row_has_policy_version_and_report(tmp_path):
    report = tmp_path / "choose" / "stills-j" / "report.json"
    ca.log_decision(tmp_path, "stills-j", dec("2"), report, 3)
    row = rows(tmp_path)[0]
    assert row["kind"] == "pick" and row["scope"] == "stills-j" and row["status"] == "pick" and row["winner"] == "2"
    assert row["policy_version"] == 3 and row["report"] == "choose/stills-j/report.json"
    assert row["authority"] == "standing delegation + owner handover 6 Dec 2026"
    assert row["at"] and row["what"] and row["evidence"]


def test_log_appends_and_omits_none_fields(tmp_path):
    ca.log_decision(tmp_path, "s", dec(None, "needs_owner"), tmp_path / "r.json", 1)
    ca.log_decision(tmp_path, "s", dec("1"), tmp_path / "r.json", 1)
    got = rows(tmp_path)
    assert len(got) == 2 and "winner" not in got[0]


# --- revert ------------------------------------------------------------------------------------
def test_revert_restores_previous_pick_and_logs_outcome(tmp_path):
    job = make_job(tmp_path)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("1")}, {})
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("3")}, {})
    ca.revert(Record.load(tmp_path), f"stills-{job}", KEY)
    rec = Record.load(tmp_path)
    assert cli._latest_pick(rec, job)[KEY]["candidate"] == 1
    assert len(picks(tmp_path)) == 3
    out = rows(tmp_path)[-1]
    assert out["kind"] == "outcome" and out["outcome"] == "reverted" and KEY in out["what"]
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})   # the restored pick is still root's: replaceable
    assert cli._latest_pick(Record.load(tmp_path), job)[KEY]["candidate"] == 2


def test_revert_without_a_previous_pick_removes_the_key(tmp_path):
    job = make_job(tmp_path)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    ca.revert(Record.load(tmp_path), f"stills-{job}", KEY)
    assert cli._latest_pick(Record.load(tmp_path), job) == {}
    assert rows(tmp_path)[-1]["outcome"] == "reverted"


def test_revert_refuses_an_owners_pick(tmp_path):
    job = make_job(tmp_path)
    ca.apply_stills(Record.load(tmp_path), job, {KEY: dec("2")}, {})
    pick(tmp_path, job, {KEY: 3})
    with pytest.raises(ca.OwnerPickKept):
        ca.revert(Record.load(tmp_path), f"stills-{job}", KEY)
    assert cli._latest_pick(Record.load(tmp_path), job)[KEY]["candidate"] == 3
    assert rows(tmp_path) == []


def test_revert_clip_restores_previous_or_removes(tmp_path):
    film = tmp_path / "film" / "film-01"
    film.mkdir(parents=True)
    (film / "clip-picks.json").write_text(json.dumps({"sc1/1": "a", "sc1/2": "keep"}))
    ca.apply_clip(film, "sc1", 2, "keep")   # the owner already has it: no-op
    ca.apply_clip(film, "sc1", 3, "c")
    rec = Record.create(tmp_path, "t", {})
    ca.revert(rec, "film-01-sc1-3", "sc1/3")
    assert json.loads((film / "clip-picks.json").read_text()) == {"sc1/1": "a", "sc1/2": "keep"}
    assert "sc1/3" not in json.loads((film / "clip-picks.provenance.json").read_text())
    assert rows(tmp_path)[-1]["outcome"] == "reverted"


def test_revert_clip_restores_the_previous_autonomous_value(tmp_path):
    film = tmp_path / "film" / "film-01"
    ca.apply_clip(film, "sc1", 1, "a")
    ca.apply_clip(film, "sc1", 1, "b")
    ca.revert(Record.create(tmp_path, "t", {}), "film-01-sc1-1", "sc1/1")
    assert json.loads((film / "clip-picks.json").read_text()) == {"sc1/1": "a"}


def test_revert_clip_refuses_an_owner_change(tmp_path):
    film = tmp_path / "film" / "film-01"
    ca.apply_clip(film, "sc1", 1, "a")
    (film / "clip-picks.json").write_text(json.dumps({"sc1/1": "owner"}))
    with pytest.raises(ca.OwnerPickKept):
        ca.revert(Record.create(tmp_path, "t", {}), "film-01-sc1-1", "sc1/1")
    assert json.loads((film / "clip-picks.json").read_text()) == {"sc1/1": "owner"}


def test_revert_clip_of_something_never_applied_raises(tmp_path):
    with pytest.raises(ca.ApplyError):
        ca.revert(Record.create(tmp_path, "t", {}), "film-01-sc1-1", "sc1/1")


def test_revert_unknown_scope_raises(tmp_path):
    with pytest.raises(ca.ApplyError):
        ca.revert(Record.create(tmp_path, "t", {}), "weird", "k")
