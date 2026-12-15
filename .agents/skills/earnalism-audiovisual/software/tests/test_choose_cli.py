"""`eav choose`: the request/apply handshake end to end on synthetic roots (a fake reviewer writes the review files;
ffmpeg is a fake runner; nothing is called, spent or published)."""
import json
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from eav import choose_apply, choose_policy, choose_run, cli
from eav.record import Record
from tests.test_choose_request import FakeFfmpeg
from tests.test_pick_decided_by import make_job

JOB = "stills-0001"
KEY = "s1-1"
PASS = {"eyes": 2, "hands_detached": False, "anachronisms": [], "anchor_similarity": 0.9, "pass": True,
        "needs_review": False, "notes": []}
REVIEW = {**PASS, "pass": False, "needs_review": True, "notes": ["profile face with 1 visible eye"]}
FAIL = {**PASS, "anachronisms": ["gas cylinder"], "pass": False, "notes": ["anachronism: gas cylinder"]}
DIMS = choose_policy.DIMENSIONS


@pytest.fixture(autouse=True)
def fakes(monkeypatch):
    monkeypatch.setattr(choose_run, "RUNNER", FakeFfmpeg())
    monkeypatch.setattr(choose_run, "PROBE", lambda p: 2.0)


def run(capsys, *argv):
    rc = cli.main(["choose", *map(str, argv)])
    return rc, capsys.readouterr().out


def enable_stills(root, on=True):
    (root / "choose").mkdir(exist_ok=True)
    (root / "choose" / "choose-state.json").write_text(json.dumps({"stills_apply_enabled": on, "policy_version": 1}))


def gate(root, job, key, n, doc):
    (root / "stills" / job / f"{key}--c{n}.gate.json").write_text(json.dumps(doc))


def add_key(root, job, key, cands=(1, 2, 3)):
    for c in cands:
        Image.new("RGB", (16, 16), (7 * c, 90, 0)).save(root / "stills" / job / f"{key}--c{c}.png")


def test_state_with_another_policy_version_disables_stills_apply(tmp_path):
    (tmp_path / "choose").mkdir()
    state = tmp_path / "choose" / "choose-state.json"
    for doc, want in (({"stills_apply_enabled": True, "policy_version": 1}, True),
                      ({"stills_apply_enabled": True, "policy_version": 2}, False),
                      ({"stills_apply_enabled": True}, False),
                      ({"stills_apply_enabled": True, "policy_version": True}, False)):
        state.write_text(json.dumps(doc))
        ok, why = choose_run._state_enabled(tmp_path, 1)
        assert ok is want and (want or "policy" in why), (doc, why)


def picks(root):
    return [a for a in Record.load(root).data["artifacts"] if a["kind"] == "stills_pick"]


def pick_doc(root):
    return json.loads((root / picks(root)[-1]["path"]).read_text())


def rows(root):
    p = root / "decisions.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.is_file() else []


def review(scope_dir, nn, who, role="critic", best=None, flat=None, cite=None):
    """The fake reviewer: reads request.json and the private label map (a real reviewer sees only the sheets)."""
    req = json.loads((scope_dir / "request.json").read_text())
    priv = json.loads((scope_dir / "labels.private.json").read_text())["labels"]
    dims = [d for d in DIMS if not (req["kind"] == "still" and d == "motion")]
    by_key = {k: lab for lab, k in priv.items()}
    scores = {lab: {d: (flat if flat is not None else (4 if priv[lab] == best else 3)) for d in dims}
              for lab in req["labels"]}
    doc = {"schema": "eav.choose-review/1", "request_sha256": req["request_sha256"], "scope": req["scope"],
           "reviewer": who, "role": role, "winner": by_key[best] if best else req["labels"][0], "scores": scores,
           "evidence": {by_key[best]: {"anatomy": cite}} if cite and best else {}, "runner_up_wins_if": "the runner-up reads clearer at film size" if role != "critic" else ""}
    path = scope_dir / f"choose-review-{nn:02d}-{who}.json"
    path.write_text(json.dumps(doc))
    return path


def two_critics(scope_dir, best, cite=None):
    """Two critics and the devil's advocate a pick needs; `cite`: ada's written look at the winner."""
    review(scope_dir, 1, "ada", best=best, cite=cite)
    review(scope_dir, 2, "bo", best=best)
    review(scope_dir, 3, "cy", role="devils_advocate", best=best)


# --- stills --------------------------------------------------------------------------------------
def stills_scope(root, key=KEY):
    return root / "choose" / f"stills-{JOB}" / key


def test_choose_writes_request_then_apply_records_pick(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB)
    assert rc == 0
    scope = stills_scope(tmp_path)
    assert (scope / "request.json").is_file() and (scope / "sheets" / "A.png").is_file()
    nxt = [ln for ln in out.splitlines() if ln.startswith("Next:")]
    assert len(nxt) == 1 and "choose-review-NN-<reviewer>.json" in nxt[0] and str(scope) in nxt[0]
    assert picks(tmp_path) == []
    two_critics(scope, best="2")
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0, out
    doc = pick_doc(tmp_path)
    assert doc["decided_by"] == "root-autonomous" and doc["choices"][KEY]["candidate"] == 2
    report = json.loads((scope / "report.json").read_text())
    assert report["status"] == "pick" and report["winner"] == "2" and report["policy_version"] == 1
    assert report["applied"]["recorded"] is True and report["reviewers"][0]["reviewer"] == "ada"
    assert {c["key"] for c in report["candidates"]} == {"1", "2", "3"}
    (row,) = rows(tmp_path)
    assert row["scope"] == f"stills-{JOB}/{KEY}" and row["reviewers"] == ["ada", "bo", "cy"] and row["winner"] == "2"
    assert row["policy_version"] == 1 and row["report"] == f"choose/stills-{JOB}/{KEY}/report.json"
    assert "Next:" in out


def test_context_is_blind_but_carries_the_shot(tmp_path, capsys):
    make_job(tmp_path)
    plan = tmp_path / "film" / "film-01" / "shots"
    plan.mkdir(parents=True)
    shots = [{"n": 1, "start": 0.0, "end": 3.0, "subject": "a lamp on a table", "framing": "close", "motion": "glide",
              "layer": "present", "transition_in": "cut", "sound": {"vo": "The lamp burned low."}},
             {"n": 2, "start": 3.0, "end": 6.0, "subject": "a doorway", "framing": "wide", "motion": "static",
              "layer": "present", "transition_in": "cut", "sound": {"vo": "Someone waited."}}]
    (plan / "s1.json").write_text(json.dumps({"scene_id": "s1", "spine": "a long night", "shots": shots}))
    run(capsys, "--root", tmp_path, "--job", JOB)
    text = (stills_scope(tmp_path) / "request.json").read_text()
    ctx = json.loads(text)["context"]
    assert ctx["shot_intent"]["subject"] == "a lamp on a table" and ctx["narration"] == "The lamp burned low."
    assert ctx["scene_spine"] == "a long night"
    assert [n["shot"] for n in ctx["neighbours"]] == [2] and ctx["neighbours"][0]["subject"] == "a doorway"
    assert "--c" not in text and "s1-1" not in json.dumps(ctx)


def test_apply_needs_owner_records_nothing_and_prints_sheet_path(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    run(capsys, "--root", tmp_path, "--job", JOB)
    scope = stills_scope(tmp_path)
    review(scope, 1, "ada", flat=3)
    review(scope, 2, "bo", flat=3)
    review(scope, 3, "cy", role="devils_advocate", flat=3)
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0
    assert picks(tmp_path) == [] and rows(tmp_path) == []
    assert str(scope / "sheets" / "A.png") in out and "needs_owner" in out
    report = json.loads((scope / "report.json").read_text())
    assert report["status"] == "needs_owner" and report["applied"]["recorded"] is False and report["reasons"]
    assert any(ln.startswith("Next:") and "owner" in ln for ln in out.splitlines())


def test_apply_without_reviews_says_what_is_missing(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    run(capsys, "--root", tmp_path, "--job", JOB)
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 2 and out.startswith("STOP:")
    assert "choose-review-NN-<reviewer>.json" in out and str(stills_scope(tmp_path)) in out
    assert "2 with role critic" in out
    assert picks(tmp_path) == [] and rows(tmp_path) == []


def test_apply_before_any_request_says_to_write_it(tmp_path, capsys):
    make_job(tmp_path)
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 2 and "without --apply" in out and picks(tmp_path) == []


def test_stills_apply_disabled_without_state_file_prints_recommendation_only(tmp_path, capsys):
    make_job(tmp_path)
    run(capsys, "--root", tmp_path, "--job", JOB)
    two_critics(stills_scope(tmp_path), best="3")
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0
    assert picks(tmp_path) == [] and rows(tmp_path) == []
    assert "recommendation only" in out.lower() and f"{KEY} -> candidate 3" in out
    report = json.loads((stills_scope(tmp_path) / "report.json").read_text())
    assert report["status"] == "pick" and report["applied"]["recorded"] is False
    assert "choose-state.json" in report["applied"]["why"]


def test_stills_apply_state_file_false_or_unreadable_keeps_it_disabled(tmp_path, capsys):
    make_job(tmp_path)
    run(capsys, "--root", tmp_path, "--job", JOB)
    two_critics(stills_scope(tmp_path), best="3")
    for text in (json.dumps({"stills_apply_enabled": False}), "{not json", json.dumps({"stills_apply_enabled": "yes"})):
        (tmp_path / "choose" / "choose-state.json").write_text(text)
        rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
        assert rc == 0 and picks(tmp_path) == [] and "recommendation only" in out.lower()


def test_revert_flag_restores(tmp_path, capsys):
    job = make_job(tmp_path)
    add_key(tmp_path, JOB, "s2-1")
    enable_stills(tmp_path)
    cli.cmd_pick(__import__("argparse").Namespace(root=tmp_path, job=job, choices=_choices(tmp_path, {"s2-1": 3}),
                                                 override=None, override_fail=None))
    run(capsys, "--root", tmp_path, "--job", JOB)
    two_critics(stills_scope(tmp_path), best="2")
    run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert {k: v["candidate"] for k, v in pick_doc(tmp_path)["choices"].items()} == {KEY: 2, "s2-1": 3}
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--revert", KEY)
    assert rc == 0, out
    assert {k: v["candidate"] for k, v in pick_doc(tmp_path)["choices"].items()} == {"s2-1": 3}
    last = rows(tmp_path)[-1]
    assert last["kind"] == "outcome" and last["scope"] == f"stills-{JOB}" and last["key"] == KEY
    assert "Reverted" in out and "Next:" in out


def _choices(root, choices):
    p = root / "owner-choices.json"
    p.write_text(json.dumps(choices))
    return p


def test_revert_of_an_owners_pick_is_refused(tmp_path, capsys):
    job = make_job(tmp_path)
    cli.cmd_pick(__import__("argparse").Namespace(root=tmp_path, job=job, choices=_choices(tmp_path, {KEY: 1}),
                                                 override=None, override_fail=None))
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--revert", KEY)
    assert rc == 2 and "STOP:" in out and "owner" in out
    assert len(picks(tmp_path)) == 1 and rows(tmp_path) == []


def test_stale_candidate_file_refuses_apply_and_records_nothing(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    run(capsys, "--root", tmp_path, "--job", JOB)
    two_critics(stills_scope(tmp_path), best="2")
    Image.new("RGB", (16, 16), (1, 2, 3)).save(tmp_path / "stills" / JOB / f"{KEY}--c2.png")
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 2 and out.startswith("STOP:") and "changed" in out
    assert picks(tmp_path) == [] and rows(tmp_path) == []
    assert not (stills_scope(tmp_path) / "report.json").exists()


def test_all_certain_fail_is_redo_and_nothing_written(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    for n in (1, 2, 3):
        gate(tmp_path, JOB, KEY, n, FAIL)
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB)
    assert rc == 0 and "redo" in out.lower()
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0 and "redo" in out.lower()
    assert picks(tmp_path) == [] and rows(tmp_path) == []
    assert [p.name for p in (tmp_path / "choose").rglob("*") if p.is_file()] == ["choose-state.json"]


def test_one_eligible_still_needs_no_review_and_is_applied(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    gate(tmp_path, JOB, KEY, 1, FAIL)
    gate(tmp_path, JOB, KEY, 3, FAIL)
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB)
    assert "only eligible" in out and not (stills_scope(tmp_path) / "request.json").exists()
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0, out
    assert pick_doc(tmp_path)["choices"][KEY]["candidate"] == 2
    assert rows(tmp_path)[0]["status"] == "only_eligible"


def test_review_gate_winner_is_recorded_with_an_override_reason(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    (tmp_path / "gate-calibration.json").write_text("{}")     # calibrated: a review verdict needs an override
    gate(tmp_path, JOB, KEY, 2, REVIEW)
    run(capsys, "--root", tmp_path, "--job", JOB)
    two_critics(stills_scope(tmp_path), best="2", cite="the profile reads fine: the far eye is hidden by the nose")
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0, out
    over = pick_doc(tmp_path)["overrides"][KEY]
    assert over["candidate"] == 2 and "pick judge" in over["reason"] and "profile face" in over["reason"]
    assert "far eye is hidden" in over["reason"]


def test_review_gate_winner_without_reviewer_evidence_goes_to_the_owner(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    (tmp_path / "gate-calibration.json").write_text("{}")
    gate(tmp_path, JOB, KEY, 2, REVIEW)
    run(capsys, "--root", tmp_path, "--job", JOB)
    two_critics(stills_scope(tmp_path), best="2")                    # no reviewer wrote a word about the gate's concern
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0 and "needs_owner" in out and "no reviewer gave evidence" in out
    assert picks(tmp_path) == [] and rows(tmp_path) == []


def test_a_pick_without_a_devils_advocate_waits_for_one(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    run(capsys, "--root", tmp_path, "--job", JOB)
    review(stills_scope(tmp_path), 1, "ada", best="2")
    review(stills_scope(tmp_path), 2, "bo", best="2")
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 2 and "devil's advocate" in out and picks(tmp_path) == [] and rows(tmp_path) == []
    review(stills_scope(tmp_path), 3, "cy", role="devils_advocate", best="2")
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0 and len(picks(tmp_path)) == 1


def test_a_lone_eligible_candidate_that_needs_review_goes_to_the_owner_not_an_override(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    (tmp_path / "gate-calibration.json").write_text("{}")
    gate(tmp_path, JOB, KEY, 1, FAIL)
    gate(tmp_path, JOB, KEY, 3, FAIL)
    gate(tmp_path, JOB, KEY, 2, REVIEW)
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB)
    assert rc == 0 and "needs review" in out and "the owner decides" in out
    assert not (stills_scope(tmp_path) / "request.json").exists()
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert "needs_owner" in out and "profile face" in out
    assert picks(tmp_path) == [] and rows(tmp_path) == []
    assert "Next: the owner decides" in out


def test_apply_twice_is_idempotent(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    run(capsys, "--root", tmp_path, "--job", JOB)
    two_critics(stills_scope(tmp_path), best="2")
    run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0 and "already" in out
    assert len(picks(tmp_path)) == 1 and len(rows(tmp_path)) == 1


def test_owners_own_pick_is_kept_and_not_logged(tmp_path, capsys):
    job = make_job(tmp_path)
    enable_stills(tmp_path)
    cli.cmd_pick(__import__("argparse").Namespace(root=tmp_path, job=job, choices=_choices(tmp_path, {KEY: 1}),
                                                 override=None, override_fail=None))
    run(capsys, "--root", tmp_path, "--job", JOB)
    two_critics(stills_scope(tmp_path), best="3")
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0 and "owner" in out
    assert len(picks(tmp_path)) == 1 and rows(tmp_path) == []


def test_several_keys_only_the_reviewed_one_is_applied_and_the_rest_wait(tmp_path, capsys):
    make_job(tmp_path)
    add_key(tmp_path, JOB, "s2-1")
    add_key(tmp_path, JOB, "s3-1", cands=(1,))
    enable_stills(tmp_path)
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB)
    assert (stills_scope(tmp_path) / "request.json").is_file() and (stills_scope(tmp_path, "s2-1") / "request.json").is_file()
    assert not (stills_scope(tmp_path, "s3-1") / "request.json").exists()
    two_critics(stills_scope(tmp_path), best="2")
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0, out
    assert {k: v["candidate"] for k, v in pick_doc(tmp_path)["choices"].items()} == {KEY: 2, "s3-1": 1}
    assert "s2-1" in out and "waiting" in out.lower()
    assert any(ln.startswith("Next:") and str(stills_scope(tmp_path, "s2-1")) in ln for ln in out.splitlines())


def test_a_bad_review_refuses_the_whole_apply(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    run(capsys, "--root", tmp_path, "--job", JOB)
    two_critics(stills_scope(tmp_path), best="2")
    p = stills_scope(tmp_path) / "choose-review-02-bo.json"
    doc = json.loads(p.read_text())
    doc["request_sha256"] = "0" * 64
    p.write_text(json.dumps(doc))
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 2 and "request_sha256" in out
    assert picks(tmp_path) == [] and rows(tmp_path) == []


def test_rewriting_a_changed_request_parks_the_old_reviews(tmp_path, capsys):
    make_job(tmp_path)
    run(capsys, "--root", tmp_path, "--job", JOB)
    scope = stills_scope(tmp_path)
    two_critics(scope, best="2")
    before = (scope / "request.json").read_text()
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB)
    assert (scope / "request.json").read_text() == before and "current" in out      # same files: nothing rewritten
    assert len(list(scope.glob("choose-review-*.json"))) == 3
    plan = tmp_path / "film" / "film-01" / "shots"
    plan.mkdir(parents=True)
    (plan / "s1.json").write_text(json.dumps({"scene_id": "s1", "spine": "new", "shots": [
        {"n": 1, "start": 0, "end": 2, "subject": "x", "framing": "wide", "motion": "static",
         "sound": {"vo": "v"}}]}))
    run(capsys, "--root", tmp_path, "--job", JOB)
    assert (scope / "request.json").read_text() != before
    assert list(scope.glob("choose-review-*.json")) == []
    assert len(list(scope.glob("choose-review-*.json.stale*"))) == 3


# --- clips ---------------------------------------------------------------------------------------
def make_film(root, takes, scene="sc1", n=1, motion=None):
    """takes: {end key: [segment keys in play order]}; segments are fake mp4 files of an imported film_clips job."""
    rec = Record.create(root, "t", {})
    job = "clips-0001"
    items = []
    for chain in takes.values():
        for i, k in enumerate(chain):
            items.append({"key": k, "shot": n, **({"continue_from": chain[i - 1]} if i else {})})
    (root / "jobs" / job).mkdir(parents=True)
    with zipfile.ZipFile(root / "jobs" / job / "inputs.zip", "w") as z:
        z.writestr("job.json", json.dumps({"items": items}))
    nb = root / "jobs" / job / "nb.ipynb"
    nb.write_text("{}")
    rec.event("cli", "job_target", {"job_id": job, "target": "film-01", "kind": "film_clips"})
    rec.add_artifact("colab_job", nb, {"job_id": job, "job_kind": "film_clips", "forecast_units": 0.0,
                                       "month": "2026-12", "inputs_zip": f"jobs/{job}/inputs.zip",
                                       "manifest": f"jobs/{job}/build-manifest.json"})
    rec.event("import", "accepted", {"job_id": job})
    clips = root / "film_clips" / job / "clips"
    clips.mkdir(parents=True)
    for chain in takes.values():
        for k in chain:
            (clips / f"{k}.mp4").write_bytes(b"mp4-" + k.encode())
    for k, doc in (motion or {}).items():
        (clips / f"{k}.motion.json").write_text(json.dumps(doc))
    shots = root / "film" / "film-01" / "shots"
    shots.mkdir(parents=True)
    (shots / f"{scene}.json").write_text(json.dumps({"scene_id": scene, "spine": "a quiet room", "shots": [
        {"n": n, "start": 0, "end": 4, "subject": "a hand on a latch", "framing": "close", "motion": "wan",
         "layer": "present", "transition_in": "cut", "sound": {"vo": "The latch gave."}}]}))
    return job


TAKES = {"sc1-1": ["sc1-1"], "sc1-2-c1": ["sc1-2", "sc1-2-c1"]}
CLIP = ("--film", "1", "--shot", "sc1/1")


def clip_scope(root):
    return root / "choose" / "film-01-sc1-1"


def clip_picks(root):
    p = root / "film" / "film-01" / "clip-picks.json"
    return json.loads(p.read_text()) if p.is_file() else None


def test_clip_request_then_apply_records_a_root_clip_pick(tmp_path, capsys):
    make_film(tmp_path, TAKES)
    rc, out = run(capsys, "--root", tmp_path, *CLIP)
    assert rc == 0, out
    scope = clip_scope(tmp_path)
    req = json.loads((scope / "request.json").read_text())
    assert req["kind"] == "clip" and req["scope"] == "film-01-sc1-1" and len(req["labels"]) == 2
    assert req["context"]["narration"] == "The latch gave." and "sc1-2-c1" not in json.dumps(req)
    assert [ln for ln in out.splitlines() if ln.startswith("Next:")][0].count(str(scope)) == 1
    two_critics(scope, best="sc1-2-c1")
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--apply")
    assert rc == 0, out
    assert clip_picks(tmp_path) == {"sc1/1": "sc1-2-c1"}
    prov = json.loads((tmp_path / "film" / "film-01" / "clip-picks.provenance.json").read_text())
    assert prov["sc1/1"][-1]["decided_by"] == "root-autonomous"
    (row,) = rows(tmp_path)
    assert row["scope"] == "film-01-sc1-1" and row["winner"] == "sc1-2-c1" and row["reviewers"] == ["ada", "bo", "cy"]
    assert json.loads((scope / "report.json").read_text())["applied"]["recorded"] is True


def test_clip_apply_passes_the_winners_gate_level(tmp_path, capsys, monkeypatch):
    make_film(tmp_path, TAKES, motion={"sc1-2": {"pass": True, "needs_review": True, "notes": ["slight stutter"]}})
    run(capsys, "--root", tmp_path, *CLIP)
    two_critics(clip_scope(tmp_path), best="sc1-2-c1", cite="a slight stutter at the join, hidden by the cut")
    seen = {}
    real = choose_apply.apply_clip

    def spy(*a, **kw):
        seen.update(kw)
        return real(*a, **kw)
    monkeypatch.setattr(choose_apply, "apply_clip", spy)
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--apply")
    assert rc == 0 and seen["gate_level"] == "review"


def test_clip_apply_is_not_held_by_the_stills_gate(tmp_path, capsys):
    make_film(tmp_path, TAKES)
    enable_stills(tmp_path, on=False)
    run(capsys, "--root", tmp_path, *CLIP)
    two_critics(clip_scope(tmp_path), best="sc1-1")
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--apply")
    assert rc == 0 and clip_picks(tmp_path) == {"sc1/1": "sc1-1"}


def test_clip_apply_without_reviews_says_what_is_missing(tmp_path, capsys):
    make_film(tmp_path, TAKES)
    run(capsys, "--root", tmp_path, *CLIP)
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--apply")
    assert rc == 2 and "choose-review-NN-<reviewer>.json" in out and str(clip_scope(tmp_path)) in out
    assert clip_picks(tmp_path) is None and rows(tmp_path) == []


def test_single_take_shot_is_only_eligible_without_reviews(tmp_path, capsys):
    make_film(tmp_path, {"sc1-1": ["sc1-1"]})
    rc, out = run(capsys, "--root", tmp_path, *CLIP)
    assert rc == 0 and "only eligible" in out and not (clip_scope(tmp_path) / "request.json").exists()
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--apply")
    assert rc == 0, out
    assert clip_picks(tmp_path) == {"sc1/1": "sc1-1"}
    assert rows(tmp_path)[0]["status"] == "only_eligible"


def test_clip_apply_twice_is_idempotent(tmp_path, capsys):
    make_film(tmp_path, TAKES)
    run(capsys, "--root", tmp_path, *CLIP)
    two_critics(clip_scope(tmp_path), best="sc1-1")
    run(capsys, "--root", tmp_path, *CLIP, "--apply")
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--apply")
    assert rc == 0 and "already" in out and len(rows(tmp_path)) == 1


def test_clip_all_certain_fail_is_redo(tmp_path, capsys):
    fail = {"pass": False, "needs_review": False, "notes": ["freeze"]}
    make_film(tmp_path, TAKES, motion={"sc1-1": fail, "sc1-2-c1": fail})
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--apply")
    assert rc == 0 and "redo" in out.lower()
    assert clip_picks(tmp_path) is None and rows(tmp_path) == []


def test_clip_stale_file_refuses_apply(tmp_path, capsys):
    make_film(tmp_path, TAKES)
    run(capsys, "--root", tmp_path, *CLIP)
    two_critics(clip_scope(tmp_path), best="sc1-1")
    (tmp_path / "film_clips" / "clips-0001" / "clips" / "sc1-1.mp4").write_bytes(b"other")
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--apply")
    assert rc == 2 and "changed" in out and clip_picks(tmp_path) is None and rows(tmp_path) == []


def test_clip_revert_flag_restores(tmp_path, capsys):
    make_film(tmp_path, TAKES)
    run(capsys, "--root", tmp_path, *CLIP)
    two_critics(clip_scope(tmp_path), best="sc1-1")
    run(capsys, "--root", tmp_path, *CLIP, "--apply")
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--revert", "sc1/1")
    assert rc == 0, out
    assert clip_picks(tmp_path) == {} and rows(tmp_path)[-1]["kind"] == "outcome"


def test_clip_shot_without_takes_stops(tmp_path, capsys):
    make_film(tmp_path, TAKES)
    rc, out = run(capsys, "--root", tmp_path, "--film", "1", "--shot", "sc1/9")
    assert rc == 2 and out.startswith("STOP:") and "Next:" in out


# --- arguments -----------------------------------------------------------------------------------
@pytest.mark.parametrize("argv", [
    [],                                            # no scope
    ["--job", JOB, "--film", "1", "--shot", "a/1"],  # both scopes
    ["--film", "1"],                               # no shot
    ["--shot", "a/1"],                             # no film
    ["--film", "1", "--shot", "nonsense"],         # bad shot
    ["--job", JOB, "--apply", "--revert", KEY],    # two actions
])
def test_bad_arguments_stop_with_a_next_line(tmp_path, capsys, argv):
    make_job(tmp_path)
    rc, out = run(capsys, "--root", tmp_path, *argv)
    assert rc == 2 and out.startswith("STOP:") and "Next:" in out
    assert not (tmp_path / "choose").exists()


def test_unknown_job_stops(tmp_path, capsys):
    make_job(tmp_path)
    rc, out = run(capsys, "--root", tmp_path, "--job", "nope")
    assert rc == 2 and out.startswith("STOP:")


def test_a_changed_candidate_under_the_same_name_parks_the_old_reviews(tmp_path, capsys):
    make_job(tmp_path)
    run(capsys, "--root", tmp_path, "--job", JOB)
    scope = stills_scope(tmp_path)
    two_critics(scope, best="2")
    before = (scope / "request.json").read_text()
    Image.new("RGB", (16, 16), (250, 3, 3)).save(tmp_path / "stills" / JOB / f"{KEY}--c2.png")   # same name, new pixels
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB)
    assert rc == 0 and "parked" in out
    assert (scope / "request.json").read_text() != before
    assert list(scope.glob("choose-review-*.json")) == []
    assert len(list(scope.glob("choose-review-*.json.stale*"))) == 3
    enable_stills(tmp_path)
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert picks(tmp_path) == [] and "nothing to apply yet" in out


def test_clip_apply_prints_the_spot_audit_reminder_and_holds_nothing(tmp_path, capsys):
    make_film(tmp_path, TAKES)
    run(capsys, "--root", tmp_path, *CLIP)
    two_critics(clip_scope(tmp_path), best="sc1-2-c1")
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--apply")
    assert rc == 0 and clip_picks(tmp_path) == {"sc1/1": "sc1-2-c1"}
    (line,) = [ln for ln in out.splitlines() if ln.startswith("Spot audit")]
    assert "clip pick 1 of film-01" in line and "every 4th" in line and "due" not in line and "Nothing is held" in line
    rc, out = run(capsys, "--root", tmp_path, *CLIP, "--apply")                # applying twice records nothing new
    assert "Spot audit" not in out


def test_the_fourth_clip_pick_is_due_for_the_owner(tmp_path):
    for i in range(4):
        choose_apply._append_row(tmp_path, {"kind": "pick", "decided_by": "root-autonomous", "scope": f"film-01-sc{i}-1"})
    choose_apply._append_row(tmp_path, {"kind": "pick", "decided_by": "root-autonomous", "scope": "film-02-sc1-1"})
    line = choose_run._spot_audit_line(tmp_path, "film-01-sc3-1")
    assert "pick 4 of film-01" in line and "this one is due" in line


def test_the_spot_audit_applies_to_the_first_film_only(tmp_path):
    choose_apply._append_row(tmp_path, {"kind": "pick", "decided_by": "root-autonomous", "scope": "film-02-sc1-1"})
    assert choose_run._spot_audit_line(tmp_path, "film-02-sc1-1") == ""
    assert choose_run._spot_audit_line(tmp_path, "film-10-sc1-1") == ""
    assert "Spot audit (the first film only)" in choose_run._spot_audit_line(tmp_path, "film-01-sc1-1")


# --- face verdicts written by the film pipeline under qc/faces/<scene>/ (P2) -------------------------------------
def qc_face(root, key, still, doc, scene="s1"):
    """What the film `qc` face stage writes: <root>/qc/faces/<scene>/<key>.face.json keyed by the medium's sha256."""
    import hashlib
    d = root / "qc" / "faces" / scene
    d.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(still.read_bytes()).hexdigest()
    (d / f"{key}.face.json").write_text(json.dumps({"sha256": sha, "pass": True, "needs_review": False, "notes": [], **doc}))


def test_red_qc_face_verdict_keeps_a_candidate_from_being_picked(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    c = lambda n: tmp_path / "stills" / JOB / f"{KEY}--c{n}.png"
    for n in (1, 2, 3):
        assert not c(n).with_suffix(".face.json").exists()                      # nothing beside any candidate
    qc_face(tmp_path, f"{KEY}-a", c(1), {"pass": False, "notes": ["double pupil"]})
    qc_face(tmp_path, f"{KEY}-b", c(3), {"pass": False, "notes": ["missing pupil"]})
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB)
    assert "only eligible" in out and not (stills_scope(tmp_path) / "request.json").exists()
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0, out
    assert pick_doc(tmp_path)["choices"][KEY]["candidate"] == 2                  # c1 and c3 were never picked
    assert rows(tmp_path)[0]["status"] == "only_eligible"


def test_red_qc_face_verdict_drops_the_candidate_from_the_judged_set(tmp_path, capsys):
    make_job(tmp_path)
    enable_stills(tmp_path)
    qc_face(tmp_path, f"{KEY}-a", tmp_path / "stills" / JOB / f"{KEY}--c2.png", {"pass": False, "notes": ["double pupil"]})
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB)
    scope = stills_scope(tmp_path)
    assert rc == 0 and (scope / "request.json").is_file()
    req = json.loads((scope / "request.json").read_text())
    priv = json.loads((scope / "labels.private.json").read_text())["labels"]
    assert sorted(priv.values()) == ["1", "3"] and len(req["labels"]) == 2       # candidate 2 never reaches the judge
    two_critics(scope, best="3")
    rc, out = run(capsys, "--root", tmp_path, "--job", JOB, "--apply")
    assert rc == 0, out
    assert pick_doc(tmp_path)["choices"][KEY]["candidate"] == 3
