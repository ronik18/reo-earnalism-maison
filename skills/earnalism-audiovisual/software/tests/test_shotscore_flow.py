"""Episodic films plan Task 5: `shot-score` end to end on a small real title root, and the two halves that must not drift:
what `shot-score` writes and what orchestrate's fix loop (Task 3) reads (`_read_scores`, `_fix_steps`/`scan`) and runs
(`job --spec specs/fNN.<kind>-rN.json`). Free CPU only: the gates here are OpenCV and ffmpeg on 320 px clips and noise
images; nothing is spent and nothing touches the network."""
import json
import zipfile
from pathlib import Path
from unittest import mock

import pytest

from eav import adherence, cli, orchestrate, shotscore
from eav.record import Record

from tests import _shotflow as flow
from tests.test_cli import run
from tests.test_fix_guard import _decide
from tests.test_orchestrate import NOW, _est


@pytest.fixture
def title(tmp_path):
    return flow.new_title(tmp_path)


def _score(t, *extra):
    code, out = run("shot-score", "--root", t.root, "--film", 1, *extra)
    assert code == 0, out
    return out


def _request_and_review(t, family=flow.STILLS, kind="stills", per_key=None, **common):
    assert run("shot-score", "--root", t.root, "--film", 1, "--request", "--kind", kind)[0] == 0
    flow.write_review(t.root, family, 1, per_key, **common)


def _scan(t, **cfg):
    return orchestrate.scan(t.root, t.config(**cfg), now=NOW)


@pytest.fixture
def decided(title):
    """The film's figure decided by the owner (the reserve is 1.0 CU), as test_fix_guard does it."""
    est = _est(usd=4.0, cu=4.0, takes=2, candidates=1, film=1)
    with mock.patch.object(cli, "_film_estimate", side_effect=lambda rec, i, rates, *a, **k: dict(est, film=i)):
        _decide(title, est)
        yield est


def test_scores_pass_with_a_matching_review_and_clean_gates(title):
    """A still with a clean stills gate, a clean face gate, a cut in a pause and a matching review scores 100 (identity
    not applicable: the plan names no character). Fails if a signal is dropped or the rescaling is wrong."""
    flow.build_stills(title)
    _request_and_review(title)
    out = _score(title)
    sc = shotscore.read_scores(title.root, 1)
    one = sc[f"{title.sids[0]}-1"]
    assert (one["total"], one["status"], one["verdict"]) == (100, "pass", "pass")
    assert one["components"]["identity"]["state"] == "not_applicable"
    assert one["kind"] == "stills" and one["job_id"] == flow.STILLS and one["inputs_sha256"]["media"]
    # the wan shot has no take yet: it is listed as not scored, never scored from nothing
    doc = json.loads((title.root / "quality" / "shots" / f"{title.sids[0]}.json").read_text())
    assert f"{title.sids[0]}-2" in doc["unscored"] and "Scored 2 shot(s)" in out
    assert doc["jobs"] == {"stills": flow.STILLS}


def test_without_a_review_the_shot_is_review_never_a_pass_or_a_redo(title):
    """No review record yet: adherence is unmeasured, the shot is `review`, and no fix is built for it however the other
    signals look. Fails if an unreviewed shot passes or is regenerated."""
    flow.build_stills(title, gate=lambda sid: {**flow.GATE_OK, "anachronisms": ["gas cylinder"], "pass": False})
    _score(title)
    one = shotscore.read_scores(title.root, 1)[f"{title.sids[0]}-1"]
    assert (one["status"], one["verdict"]) == ("review", "review") and "adherence" in one["unmeasured"]
    doc = json.loads((title.root / "quality" / "shots" / f"{title.sids[0]}.json").read_text())
    assert doc["jobs"] == {}          # scored before root's review: orchestrate scores it again once the review has landed


def test_stills_gate_findings_reach_the_score(title):
    """The stills gate.json's anachronism is a certain period fail (regenerate), a detached hand a certain anatomy fail,
    `possible anachronism` a review (8). Fails if gate.json is not read per candidate."""
    a, b = title.sids

    def gate(sid):
        if sid == a:
            return {**flow.GATE_OK, "pass": False, "anachronisms": ["gas cylinder"], "notes": ["anachronism: gas cylinder"]}
        return {**flow.GATE_OK, "pass": False, "needs_review": True, "hands_detached": False,
                "notes": ["possible anachronism: ac box"]}
    flow.build_stills(title, gate=gate)
    _request_and_review(title)
    _score(title)
    got = shotscore.read_scores(title.root, 1)
    bad, soft = got[f"{a}-1"], got[f"{b}-1"]
    assert bad["components"]["period"]["points"] == 0 and (bad["status"], bad["verdict"]) == ("fail", "regenerate")
    assert soft["components"]["period"]["points"] == 8 and (soft["status"], soft["verdict"]) == ("pass", "pass")
    # a detached hand
    (title.root / "stills" / flow.STILLS / f"{a}-1--c1.gate.json").write_text(json.dumps(
        {**flow.GATE_OK, "pass": False, "hands_detached": True, "notes": ["a hand with no body or arm near its wrist"]}))
    _score(title, "--scene", a)
    hand = shotscore.read_scores(title.root, 1)[f"{a}-1"]
    assert hand["components"]["anatomy"]["checks"]["hands"]["state"] == "fail" and hand["verdict"] == "regenerate"


def test_gate_override_turns_a_recorded_fail_into_review(title):
    """The owner's recorded reason in picks/gate-overrides.json stands: the score shows a review, never an automatic
    redo of a shot the owner accepted. Fails if an overridden fail still regenerates."""
    a = title.sids[0]
    flow.build_stills(title, gate=lambda sid: {**flow.GATE_OK, "pass": False, "anachronisms": ["gas cylinder"]})
    _request_and_review(title)
    (title.root / "picks").mkdir(exist_ok=True)
    (title.root / "picks" / "gate-overrides.json").write_text(json.dumps({f"{a}-1": "owner viewed it: a period lamp"}))
    _score(title)
    one = shotscore.read_scores(title.root, 1)[f"{a}-1"]
    assert one["components"]["period"]["state"] == "review" and one["verdict"] != "regenerate"


def test_identity_not_run_blocks_and_names_no_fix(title, decided):
    """A character named in the plan with the identity gate unable to run (no weights, no anchor) is BLOCKED with the free
    repair, and the fix loop names no paid job for it. Fails if it becomes review or regenerate."""
    a = title.sids[0]
    flow.build_stills(title)
    p = title.fdir / "shots" / f"{a}.json"
    sp = json.loads(p.read_text())
    sp["shots"][0]["bible_refs"] = ["amma"]
    p.write_text(json.dumps(sp))
    _request_and_review(title, per_key={f"{a}-1": {"adherence": "contradicts"}})
    _score(title)
    one = shotscore.read_scores(title.root, 1)[f"{a}-1"]
    assert (one["status"], one["verdict"]) == ("blocked", "repair_anchor") and "identity" in one["blocked"]
    rows = orchestrate._score_rows(orchestrate._read_scores(title.root, 1))
    assert {r["key"]: r["verdict"] for r in rows}[f"{a}-1"] == "repair_anchor"
    steps = _scan(title)
    assert not [s for s in steps if s.argv and (s.argv[0] == "job" or "--fix-spec" in s.argv)]


def test_read_scores_and_the_fix_loop_against_real_output(title, decided):
    """The two halves cannot drift: what shot-score writes is what orchestrate._read_scores returns and _score_rows keeps,
    the fix loop asks shot-score for the spec, and the REAL `job` command builds the fix job from it (scenes, only the
    regenerate keys, the reserve guard). Fails if a field orchestrate needs is missing, the spec shape is refused, or a
    non-regenerate key is in it."""
    a, b = title.sids
    flow.build_stills(title)
    _request_and_review(title, per_key={f"{a}-1": {"adherence": "contradicts", "notes": "the giant is missing"}})
    _score(title)
    got = orchestrate._read_scores(title.root, 1)
    rows = {r["key"]: r for r in orchestrate._score_rows(got)}
    assert rows[f"{a}-1"] == {"key": f"{a}-1", "kind": "stills", "job_id": flow.STILLS, "total": 75.0, "status": "fail",
                              "verdict": "regenerate"}
    assert rows[f"{b}-1"]["verdict"] == "pass"
    # step 1: the spec is missing, so the fix loop asks shot-score for it
    steps = _scan(title)
    [ask] = [s for s in steps if s.state == "stills_fix"]
    assert ask.argv[:1] == ["shot-score"] and ask.argv[ask.argv.index("--round") + 1] == "1" and "--fix-spec" in ask.argv
    orchestrate.check_argv(ask.argv)
    assert run(*ask.argv)[0] == 0
    spec = json.loads((title.root / "specs" / "f01.stills-r1.json").read_text())
    assert spec["scenes"] == [a] and "scene" not in spec and [i["key"] for i in spec["items"]] == [f"{a}-1"]
    assert "the giant is missing" in spec["items"][0]["prompt"] and spec["items"][0]["seed"] != 7
    # step 2: the fix job inside the reserve, with the spec as written; the real `job` accepts it
    steps = _scan(title)
    [build] = [s for s in steps if s.argv and s.argv[0] == "job"]
    assert build.job_id == f"{flow.STILLS}-r1" and "--within-reserve" in build.argv
    assert build.argv[build.argv.index("--spec") + 1].endswith("f01.stills-r1.json")
    code, out = run(*build.argv)
    assert code == 0, out
    row = next(j for j in cli._jobs(title.rec()) if j["job_id"] == f"{flow.STILLS}-r1")
    assert row["scenes"] == [a] and row["kind"] == "stills"
    # the first round's scores are about the first pass: until round 1 is imported and scored nothing more is named
    assert not [s for s in _scan(title) if s.argv and s.argv[0] == "job"]


def test_a_regenerated_shot_is_requested_and_scored_again_only_for_changed_media(title, decided):
    """After fix round 1 is imported, only the regenerated shot is asked of root (the other shot's review is reused by
    sha256), and scoring it moves the row to the new job. Fails if the round asks for every shot again."""
    a, b = title.sids
    flow.build_stills(title)
    _request_and_review(title, per_key={f"{a}-1": {"adherence": "contradicts", "notes": "the giant stands at the gate"}})
    _score(title)
    assert run(*[s for s in _scan(title) if s.state == "stills_fix"][0].argv)[0] == 0
    [build] = [s for s in _scan(title) if s.argv and s.argv[0] == "job"]
    code, out = run(*build.argv)
    assert code == 0, out
    r1 = f"{flow.STILLS}-r1"
    folder = title.root / "stills" / r1
    flow.noise_png(folder / f"{a}-1--c1.png", seed=99)
    (folder / f"{a}-1--c1.gate.json").write_text(json.dumps(flow.GATE_OK))
    title.imported(r1)
    [req] = [s for s in _scan(title) if s.state == "adherence_request"]
    assert req.job_id == r1
    assert run(*req.argv)[0] == 0
    doc = json.loads(adherence.request_path(title.root, r1, 1).read_text())
    assert [e["key"] for e in doc["shots"]] == [f"{a}-1"]                    # b-1 is unchanged: its review is reused
    flow.write_review(title.root, r1)
    [step] = [s for s in _scan(title) if s.state == "shot_score"]
    assert step.argv[-1] == a
    assert run(*step.argv)[0] == 0
    got = shotscore.read_scores(title.root, 1)
    assert got[f"{a}-1"]["job_id"] == r1 and got[f"{a}-1"]["verdict"] == "pass"
    assert got[f"{b}-1"]["job_id"] == flow.STILLS and got[f"{b}-1"]["verdict"] == "pass"
    assert not [s for s in _scan(title) if s.argv and s.argv[0] in ("job", "shot-score")]


def test_sync_only_loss_never_builds_a_job(title, decided):
    """A cut that falls inside speech loses only sync points: the verdict is retime, the shot passes, and no job or fix spec
    is asked for. Fails if sync loss regenerates."""
    a = title.sids[0]
    flow.build_stills(title)
    # the plan cuts shot 2 at 6.2 s (the pause between the clauses); move the cut into speech
    p = title.fdir / "shots" / f"{a}.json"
    sp = json.loads(p.read_text())
    sp["shots"][1]["start"] = 3.0
    p.write_text(json.dumps(sp))
    tp = cli._timing_path(title.fdir, a)
    doc = json.loads(tp.read_text())
    doc["timing"] = [{"start": 0.85, "end": 5.5, "text": "x"}, {"start": 5.8, "end": 11.0, "text": "y"}]
    tp.write_text(json.dumps(doc))
    sp["shots"][0]["end"] = 3.0
    p.write_text(json.dumps(sp))
    # shot 1 is the still; give it the cut at 3.0 by making shot 1 start at 3.0 (a still shot cut in speech)
    sp["shots"][0]["start"] = 3.0
    p.write_text(json.dumps(sp))
    _request_and_review(title)
    _score(title, "--scene", a)
    one = shotscore.read_scores(title.root, 1)[f"{a}-1"]
    assert one["components"]["sync"]["checks"]["cut"]["state"] == "fail"
    assert (one["status"], one["verdict"]) == ("pass", "retime")
    assert not [s for s in _scan(title) if s.argv and (s.argv[0] == "job" or "--fix-spec" in s.argv)]


def test_request_for_a_take_has_frames_and_scores_use_the_best_take(title):
    """A Wan shot with two takes: each take is reviewed (three frames at 10, 50, 90 % and its motion sheet), each is scored,
    the shot's score is its best take's, `takes` lists both, and the start still's OWLv2 verdict is inherited through the
    sha256 of the item's image. Fails if a take is reviewed as the shot or the inheritance is lost."""
    a, b = title.sids
    flow.build_stills(title)
    # the stills were reviewed and scored already (shot 1 of each scene); now the film_clips job is imported
    still = title.root / "stills" / flow.STILLS / f"{a}-1--c1.png"
    items = [{"key": f"{a}-2a", "shot": 2, "image": "wan-start.png", "continue_from": None, "prompt": "walks", "seed": 1},
             {"key": f"{a}-2b", "shot": 2, "image": "wan-start.png", "continue_from": None, "prompt": "walks", "seed": 2}]

    def files(out):
        for it in items:
            flow.tiny_clip(out / "clips" / f"{it['key']}.mp4", frames=24 if it["key"].endswith("a") else 36)
    title.job("film_clips", None, job_id=flow.CLIPS, scenes=title.sids, imported=True, items=items, files=files)
    with zipfile.ZipFile(title.root / "jobs" / flow.CLIPS / "inputs.zip", "a") as z:
        z.writestr("wan-start.png", still.read_bytes())
    code, out = run("shot-score", "--root", title.root, "--film", 1, "--request", "--kind", "film_clips")
    assert code == 0, out
    req = json.loads(adherence.request_path(title.root, flow.CLIPS, 1).read_text())
    assert sorted(e["take"] for e in req["shots"]) == [f"{a}-2a", f"{a}-2b"] and {e["key"] for e in req["shots"]} == {f"{a}-2"}
    assert all(len(e["tile"]["frames"]) == 3 and e["frames_at"] == [0.1, 0.5, 0.9] for e in req["shots"])
    flow.write_review(title.root, flow.CLIPS, 1, {f"{a}-2": {"adherence": "match"}})
    flow.write_review(title.root, flow.STILLS, 1) if adherence.requested(title.root, flow.STILLS) else None
    out = _score(title, "--scene", a)
    got = shotscore.read_scores(title.root, 1)[f"{a}-2"]
    assert got["kind"] == "film_clips" and got["job_id"] == flow.CLIPS and got["take"] in (f"{a}-2a", f"{a}-2b")
    assert set(got["takes"]) == {f"{a}-2a", f"{a}-2b"}
    assert got["components"]["period"]["state"] in ("pass",) and got["components"]["anatomy"]["checks"]["motion"]["state"]
    assert "enlargement" not in got["components"]["technical"]["checks"]
    assert got["status"] in ("pass", "fail", "review") and got["verdict"] in shotscore.VERDICTS
    assert (title.root / "quality" / "shots" / f"{a}.json").is_file() and "film_clips" in json.loads(
        (title.root / "quality" / "shots" / f"{a}.json").read_text())["jobs"]


def test_a_film_without_a_film_wide_job_is_not_scored(title):
    """A film built per scene (the legacy ids) gets no scoring steps or waits from orchestrate."""
    t = title
    sid = t.sids[0]
    t.stills(sid)   # a per-scene stills job: <slug>-stills-<scene>
    steps = _scan(t)
    assert not [s for s in steps if s.state in ("adherence_request", "adherence_review", "shot_score")]


def test_shot_score_modes_refuse_what_they_cannot_do(title):
    """--fix-spec with nothing to regenerate, a missing kind or round, and --request on a film with no imported job each
    stop with a message and write nothing. Fails if a missing round writes round 0."""
    flow.build_stills(title)
    code, out = run("shot-score", "--root", title.root, "--film", 1, "--fix-spec", "--kind", "stills", "--round", 1)
    assert code != 0 and "no shot" in out and not (title.root / "specs" / "f01.stills-r1.json").exists()
    assert run("shot-score", "--root", title.root, "--film", 1, "--fix-spec", "--kind", "stills")[0] != 0
    assert run("shot-score", "--root", title.root, "--film", 1, "--fix-spec")[0] != 0
    assert run("shot-score", "--root", title.root, "--film", 1, "--request", "--kind", "film_clips")[0] != 0
    assert run("shot-score", "--root", title.root, "--film", 9)[0] != 0


def test_identity_gate_verdicts_reach_the_score_and_the_owners_override_stands(title, tmp_path):
    """With the identity gate runnable (a fake backend finds drawn faces), a shot that matches its anchor scores identity
    full marks; a shot whose earring is far larger than the anchor's is a certain identity fail: regenerate. The owner's
    recorded `identity:` override turns that fail into a review. Fails if the gate's verdict is not read per shot or an
    override is ignored."""
    import hashlib
    import cv2
    from eav import identitygate
    from tests import test_identitygate as tig
    a, b = title.sids
    flow.build_stills(title)
    anchor = tmp_path / "anchor.png"
    cv2.imwrite(str(anchor), tig.picture(dict()))
    (title.root / "specs" / "world-bible.json").write_text(json.dumps({"characters": {"amma": {"anchor_file": {
        "path": str(anchor), "sha256": hashlib.sha256(anchor.read_bytes()).hexdigest(), "face_box": list(tig.BOX)}}}}))
    folder = title.root / "stills" / flow.STILLS
    cv2.imwrite(str(folder / f"{a}-1--c1.png"), tig.picture(dict()))
    cv2.imwrite(str(folder / f"{b}-1--c1.png"), tig.picture(dict(r=22)))     # a far larger earring than the anchor's
    for sid in title.sids:
        p = title.fdir / "shots" / f"{sid}.json"
        sp = json.loads(p.read_text())
        sp["shots"][0]["bible_refs"] = ["amma"]
        p.write_text(json.dumps(sp))
    _request_and_review(title)
    with mock.patch.object(identitygate, "BACKEND_FACTORY", lambda: tig.FakeBackend()):
        _score(title)
        got = shotscore.read_scores(title.root, 1)
        assert got[f"{a}-1"]["components"]["identity"]["state"] == "pass"
        bad = got[f"{b}-1"]
        assert bad["components"]["identity"]["state"] == "fail" and (bad["status"], bad["verdict"]) == ("fail", "regenerate")
        (title.root / "picks").mkdir(exist_ok=True)
        (title.root / "picks" / "gate-overrides.json").write_text(json.dumps({f"identity:{b}-1:amma": "owner: a festival earring"}))
        _score(title)
    again = shotscore.read_scores(title.root, 1)[f"{b}-1"]
    assert again["components"]["identity"]["state"] == "review" and again["verdict"] != "regenerate"


def test_review_reused_by_sha256(title):
    """A shot whose media and plan line are unchanged keeps its review: asking again for the same job writes a request for
    the changed shot only (here the plan line of one shot), and the unchanged shot still scores from its old review.
    Fails if every shot is asked again, or a changed plan line keeps the old review."""
    a, b = title.sids
    flow.build_stills(title)
    _request_and_review(title)
    _score(title)
    p = title.fdir / "shots" / f"{a}.json"
    sp = json.loads(p.read_text())
    sp["shots"][0]["subject"] = "a different room"
    p.write_text(json.dumps(sp))
    assert run("shot-score", "--root", title.root, "--film", 1, "--request", "--kind", "stills")[0] == 0
    doc = json.loads(adherence.request_path(title.root, flow.STILLS, 1).read_text())
    assert [e["key"] for e in doc["shots"]] == [f"{a}-1"]
    assert adherence.pending(title.root, flow.STILLS) == [1]
    _score(title)
    got = shotscore.read_scores(title.root, 1)
    assert got[f"{b}-1"]["status"] == "pass"                                  # b's review is reused by its hashes
    assert got[f"{a}-1"]["status"] == "review" and "adherence" in got[f"{a}-1"]["unmeasured"]   # a's must be redone


def test_stills_with_several_candidates_do_not_hold_the_pick_forever(title):
    """A film built with several candidates per shot has nothing to score before the owner's pick (which candidate?): the
    request has no batches, the scene is marked scored for that round, and the owner's pick opens. Fails if the scoring
    step comes back every scan and hides the pick for good."""
    flow.build_stills(title)
    for sid in title.sids:
        flow.noise_png(title.root / "stills" / flow.STILLS / f"{sid}-1--c2.png", seed=50)
    [req] = [s for s in _scan(title) if s.state == "adherence_request"]
    assert run(*req.argv)[0] == 0
    assert adherence.requested(title.root, flow.STILLS) and adherence.pending(title.root, flow.STILLS) == []
    steps = _scan(title)
    scoring = [s for s in steps if s.state == "shot_score"]
    assert len(scoring) == 2
    for s in scoring:
        assert run(*s.argv)[0] == 0
    doc = json.loads((title.root / "quality" / "shots" / f"{title.sids[0]}.json").read_text())
    assert "2 candidates" in doc["unscored"][f"{title.sids[0]}-1"] and doc["shots"] == {}
    steps = _scan(title)
    assert not [s for s in steps if s.state in ("shot_score", "adherence_request", "adherence_review")]
    assert [s.waiting_on for s in steps if s.state == "stills_pick"] == ["reviewer"] * 2
