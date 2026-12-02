"""Episodic films plan Task 5: the shot score (design 7.2.1). score_shot is a pure function of recorded gate states and
root's review: free CPU signals only, never a paid call. Each test names the behaviour it protects."""
import json
from pathlib import Path

import pytest

from eav import adherence, shotscore

KEY = "f01s001-1"


def inputs(**kw):
    """A still with every signal at full marks (a character named in the plan)."""
    base = {"key": KEY, "kind": "stills", "job_id": "g-stills-f01", "bible_refs": ["amma"],
            "identity": {"state": "pass"},
            "period": {"owl": {"state": "clean"}, "review": {"state": "clean"}},
            "anatomy": {"faces": {"state": "pass"}, "hands": {"state": "pass"}},
            "technical": {"sharpness": {"state": "pass"}, "enlargement": {"state": "pass"}, "crop": {"state": "pass"}},
            "sync": {"cut": {"state": "pass"}, "captions": {"state": "pass"}},
            "adherence": {"state": "match", "notes": ""}, "inputs_sha256": {"media": "a" * 64}}
    base.update(kw)
    return base


def take(**kw):
    base = inputs(kind="film_clips", job_id="g-film-clips-f01",
                  anatomy={"faces": {"state": "pass"}, "motion": {"state": "pass"}, "hands": {"state": "ok"}},
                  technical={"sharpness": {"state": "pass"}, "crop": {"state": "pass"}})
    base.update(kw)
    return base


def test_constants():
    assert shotscore.THRESHOLD == 75
    assert shotscore.WEIGHTS == {"identity": 20, "period": 15, "anatomy": 15, "technical": 15, "sync": 15,
                                 "adherence": 20}
    assert shotscore.SCHEMA == "earnalism.audiovisual-shot-score.v1"
    assert sum(shotscore.WEIGHTS.values()) == 100


def test_full_marks_is_100():
    """Every signal clean scores 100 and passes, for a still and for a take (enlargement is left out of a take and the
    total stays 100). Fails if a component's weight or the rescaling is wrong."""
    s = shotscore.score_shot(inputs())
    assert (s["total"], s["status"], s["verdict"]) == (100, "pass", "pass")
    assert {c: v["points"] for c, v in s["components"].items()} == shotscore.WEIGHTS
    t = shotscore.score_shot(take())
    assert (t["total"], t["status"], t["verdict"]) == (100, "pass", "pass")
    assert t["components"]["technical"]["points"] == 15 and "enlargement" not in t["components"]["technical"]["checks"]
    assert s["key"] == KEY and s["kind"] == "stills" and s["job_id"] == "g-stills-f01"


def test_identity_not_applicable_only_from_plan_bible_refs():
    """No character in the plan line: identity is not applicable and the other five components are rescaled to 100.
    A character named in the plan with no identity measurement is never not-applicable: it is unmeasured (review).
    Fails if N/A comes from a missing measurement instead of the plan."""
    s = shotscore.score_shot(inputs(bible_refs=[], identity=None))
    assert s["components"]["identity"]["state"] == "not_applicable"
    assert (s["total"], s["status"]) == (100, "pass")
    half = shotscore.score_shot(inputs(bible_refs=[], identity=None, adherence={"state": "partial"}))
    assert half["total"] == pytest.approx(87.5)       # 10 of the 20 adherence points lost: 70 of 80 applicable
    assert half["components"]["adherence"]["points"] == 10
    named = shotscore.score_shot(inputs(identity=None))
    assert named["components"]["identity"]["state"] == "unmeasured"
    assert (named["status"], named["verdict"]) == ("review", "review")
    assert shotscore.score_shot(inputs(identity={"state": "not_applicable"}))["status"] == "review"


def test_no_face_found_scores_review_not_na():
    """Builder B5: a character named in the plan and no face found is the gate's `review`: 10 of 20, listed for a person,
    never not applicable. Fails if 'no face' is treated as no person."""
    s = shotscore.score_shot(inputs(identity={"state": "review", "reasons": ["no face found"]}))
    idn = s["components"]["identity"]
    assert (idn["state"], idn["points"], idn["max"]) == ("review", 10, 20)
    assert s["total"] == 90 and s["status"] == "pass"
    assert any("identity" in f for f in s["flags"])


def test_identity_not_run_is_blocked_and_never_regenerated():
    """A gate whose not-run already fails qc stays a BLOCK: no paid redo, the free fix is the anchor."""
    s = shotscore.score_shot(inputs(identity={"state": "not_run:identity"}))
    assert (s["status"], s["verdict"]) == ("blocked", "repair_anchor")
    f = shotscore.score_shot(inputs(anatomy={"faces": {"state": "not_run:faces"}, "hands": {"state": "pass"}}))
    assert f["status"] == "blocked" and f["verdict"] != "regenerate"
    # even when everything else is terrible, a not-run is never a regenerate
    bad = shotscore.score_shot(inputs(identity={"state": "not_run:identity"}, adherence={"state": "contradicts"}))
    assert (bad["status"], bad["verdict"]) == ("blocked", "repair_anchor")


def test_unmeasured_component_is_review_not_pass():
    """A component that could not be measured puts the shot in review, never a pass and never a paid redo."""
    for key, value in (("adherence", None), ("technical", {"sharpness": None, "enlargement": {"state": "pass"},
                                                            "crop": {"state": "pass"}}),
                       ("sync", {"cut": {"state": "pass"}, "captions": None})):
        s = shotscore.score_shot(inputs(**{key: value}))
        assert (s["status"], s["verdict"]) == ("review", "review"), key
        assert key in s["unmeasured"]
    low = shotscore.score_shot(inputs(adherence=None, identity={"state": "fail"}, sync=None))
    assert low["status"] == "review" and low["verdict"] == "review"     # still never a regenerate on a gap


def test_take_inherits_still_owl_and_takes_lower_period():
    """A take's period is the lower of its start still's OWLv2 verdict and the review's finding; no review finding on a
    take is `review` (8 of 15), never clean. Fails if either side is ignored or the missing finding scores clean."""
    ok = shotscore.score_shot(take(period={"owl": {"state": "clean"}, "review": {"state": "clean"}}))
    assert ok["components"]["period"]["points"] == 15
    still_bad = shotscore.score_shot(take(period={"owl": {"state": "needs_review"}, "review": {"state": "clean"}}))
    assert still_bad["components"]["period"]["points"] == 8          # the still's verdict is inherited
    motion_bad = shotscore.score_shot(take(period={"owl": {"state": "clean"}, "review": {"state": "anachronism"}}))
    assert motion_bad["components"]["period"]["points"] == 0         # what the motion added: the lower of the two
    assert motion_bad["status"] == "fail" and motion_bad["verdict"] == "regenerate"   # certain fail
    none = shotscore.score_shot(take(period={"owl": {"state": "clean"}, "review": None}))
    assert none["components"]["period"]["points"] == 8 and none["components"]["period"]["state"] == "review"
    assert shotscore.score_shot(take(period={"owl": None, "review": {"state": "clean"}}))["status"] == "review"


def test_take_without_hands_finding_is_review():
    """MediaPipe hands do not run on takes: a take whose review gives no hands finding counts hands as review (half of
    its share), and a defect is a fail. Fails if absent hands count as ok."""
    anat = {"faces": {"state": "pass"}, "motion": {"state": "pass"}}
    s = shotscore.score_shot(take(anatomy=anat))
    comp = s["components"]["anatomy"]
    assert comp["checks"]["hands"]["state"] == "review" and comp["points"] == pytest.approx(15 - 2.5)
    ok = shotscore.score_shot(take(anatomy={**anat, "hands": {"state": "ok"}}))
    assert ok["components"]["anatomy"]["points"] == 15
    bad = shotscore.score_shot(take(anatomy={**anat, "hands": {"state": "defect"}}))
    assert bad["components"]["anatomy"]["checks"]["hands"]["state"] == "fail"
    assert (bad["status"], bad["verdict"]) == ("fail", "regenerate")


def test_motion_gate_only_applies_to_takes():
    """Motiongate on a still is not applicable (no points owed, no gap); on a take it is a check."""
    s = shotscore.score_shot(inputs())
    assert "motion" not in s["components"]["anatomy"]["checks"]
    t = shotscore.score_shot(take(anatomy={"faces": {"state": "pass"}, "hands": {"state": "ok"}}))
    assert t["status"] == "review" and "anatomy" in t["unmeasured"]


def test_sync_only_loss_verdict_retime():
    """Points lost only in sync are a $0 retime or re-plan, never a new picture."""
    s = shotscore.score_shot(inputs(sync={"cut": {"state": "fail"}, "captions": {"state": "fail"}},
                                    adherence={"state": "partial"}, identity={"state": "review"}))
    assert s["total"] == 100 - 15 - 10 - 10                     # sync 0, adherence 10, identity 10
    assert s["status"] == "fail" and s["verdict"] != "retime"   # adherence and identity lost points too
    only = shotscore.score_shot(inputs(sync={"cut": {"state": "fail"}, "captions": {"state": "pass"}}))
    assert only["total"] == 90 and only["verdict"] == "retime" and only["status"] == "pass"
    below = shotscore.score_shot(inputs(sync={"cut": {"state": "fail"}, "captions": {"state": "fail"}},
                                        technical={"sharpness": {"state": "pass"}, "enlargement": {"state": "pass"},
                                                   "crop": {"state": "pass"}}, bible_refs=[], identity=None,
                                        adherence={"state": "partial"}, period={"owl": {"state": "review"},
                                                                                 "review": None}))
    assert below["verdict"] == "regenerate"                       # lost points outside sync: the picture is at fault


def test_crop_only_loss_verdict_reframe():
    """Points lost only in technical crop or enlargement are a $0 re-frame (glide zoom0/pan_y) or re-plan."""
    s = shotscore.score_shot(inputs(technical={"sharpness": {"state": "pass"}, "enlargement": {"state": "fail"},
                                               "crop": {"state": "pass"}}))
    assert s["verdict"] == "reframe" and s["total"] == pytest.approx(95)
    both = shotscore.score_shot(inputs(technical={"sharpness": {"state": "pass"}, "enlargement": {"state": "fail"},
                                                  "crop": {"state": "fail"}}, sync={"cut": {"state": "fail"},
                                                                                      "captions": {"state": "pass"}}))
    assert both["verdict"] in ("retime", "reframe") and both["verdict"] != "regenerate"    # free fixes first
    soft = shotscore.score_shot(inputs(technical={"sharpness": {"state": "fail"}, "enlargement": {"state": "pass"},
                                                  "crop": {"state": "pass"}}, adherence={"state": "partial"},
                                       identity={"state": "review"}, period={"owl": {"state": "review"},
                                                                              "review": None}))
    assert soft["total"] < 75 and soft["verdict"] == "regenerate"


def test_below_75_in_adherence_verdict_regenerate():
    """A shot that contradicts its plan line is a certain fail: regenerate in the next automatic fix job."""
    s = shotscore.score_shot(inputs(adherence={"state": "contradicts", "notes": "the giant is missing"}))
    assert (s["status"], s["verdict"]) == ("fail", "regenerate")
    assert s["total"] == 80                                      # a certain fail regenerates even above 75
    weak = shotscore.score_shot(inputs(adherence={"state": "contradicts"}, identity={"state": "fail"}))
    assert weak["total"] == 60 and (weak["status"], weak["verdict"]) == ("fail", "regenerate")
    # identity, anatomy, period fails
    for kw in (dict(identity={"state": "fail"}),
               dict(anatomy={"faces": {"state": "fail"}, "hands": {"state": "pass"}}),
               dict(period={"owl": {"state": "detected"}, "review": {"state": "clean"}})):
        r = shotscore.score_shot(inputs(**kw))
        assert (r["status"], r["verdict"]) == ("fail", "regenerate"), kw


def test_threshold_edge():
    """75 passes, below 75 fails (a partial adherence, a review identity and a review period worth 8: 100 - 10 - 10 - 7 = 73)."""
    s = shotscore.score_shot(inputs(adherence={"state": "partial"}, identity={"state": "review"},
                                    period={"owl": {"state": "review"}, "review": None}))
    assert s["total"] == pytest.approx(73.0) and s["status"] == "fail"
    t = shotscore.score_shot(inputs(adherence={"state": "partial"}, identity={"state": "review"},
                                    sync={"cut": {"state": "pass"}, "captions": {"state": "review"}}))
    assert t["total"] == pytest.approx(77.5) and t["status"] == "pass"
    edge = shotscore.score_shot(inputs(adherence={"state": "partial"}, identity={"state": "review"},
                                       sync={"cut": {"state": "review"}, "captions": {"state": "pass"}}))
    assert edge["total"] == pytest.approx(75) and edge["status"] == "pass"


def test_inputs_hashes_are_carried():
    s = shotscore.score_shot(inputs(inputs_sha256={"media": "a" * 64, "gate": "b" * 64}))
    assert s["inputs_sha256"] == {"media": "a" * 64, "gate": "b" * 64}


# ------------------------------------------------------------------------------------------------ files
def _score(key, **kw):
    return {"key": key, "kind": "stills", "job_id": "g-stills-f01", "total": 60, "status": "fail",
            "verdict": "regenerate", "components": {}, "inputs_sha256": {}, "notes": "", **kw}


def _title(tmp_path, sids=("f01s001", "f01s002")):
    (tmp_path / "plan.json").write_text(json.dumps({"plan": {"films": [{"scenes": [{"scene_id": s} for s in sids]}]}}))
    return tmp_path


def test_scene_file_roundtrips_and_read_scores_merges_the_films_scenes(tmp_path):
    """quality/shots/<scene>.json is the score file; read_scores(root, film) is {key: score} over the film's scenes with
    the fields orchestrate reads. Fails if a scene of the film is not read or another film's is."""
    root = _title(tmp_path)
    shotscore.write_scene(root, "f01s001", {"f01s001-1": _score("f01s001-1"), "f01s001-2": _score("f01s001-2", total=90,
                                                                                               status="pass",
                                                                                               verdict="pass")}, film=1)
    shotscore.write_scene(root, "f01s002", {"f01s002-1": _score("f01s002-1", kind="film_clips")}, film=1)
    shotscore.write_scene(root, "f09s001", {"f09s001-1": _score("f09s001-1")}, film=9)
    got = shotscore.read_scores(root, 1)
    assert sorted(got) == ["f01s001-1", "f01s001-2", "f01s002-1"]
    assert {"key", "kind", "job_id", "total", "status", "verdict"} <= set(got["f01s001-1"])
    doc = json.loads((root / "quality" / "shots" / "f01s001.json").read_text())
    assert doc["schema"] == shotscore.SCHEMA and doc["scene"] == "f01s001" and doc["threshold"] == 75
    assert shotscore.read_scores(root, 2) == {}
    (root / "quality" / "shots" / "f01s002.json").write_text("{broken")
    assert sorted(shotscore.read_scores(root, 1)) == ["f01s001-1", "f01s001-2"]    # an unreadable file scores nothing


def _job_spec(root, job_id, items, **extra):
    p = Path(root) / "jobs" / f"{job_id}.spec.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"art_dir": "/x/art", "min_vram_gib": 20, **extra, "scenes": ["f01s001", "f01s002"],
                             "items": items}))
    return p


def test_fix_spec_holds_only_regenerate_keys(tmp_path):
    """specs/fNN.<kind>-rN.json carries "scenes" (never "scene") and ONLY the keys whose verdict is regenerate (status
    fail) of that kind, a changed seed, and the review notes appended to the prompt; retime and reframe shots, passes and
    the other kind are left out, and the job's own options are kept. Fails if a non-regenerate key is included."""
    root = _title(tmp_path)
    _job_spec(root, "g-stills-f01", [
        {"key": "f01s001-1", "prompt": "a room one", "seed": 7}, {"key": "f01s001-2", "prompt": "a room two", "seed": 8},
        {"key": "f01s002-1", "prompt": "a room three", "seed": 9}, {"key": "f01s002-2", "prompt": "four", "seed": 10}])
    shotscore.write_scene(root, "f01s001", {
        "f01s001-1": _score("f01s001-1", notes="the giant is missing"),
        "f01s001-2": _score("f01s001-2", total=80, status="pass", verdict="retime")}, film=1)
    shotscore.write_scene(root, "f01s002", {
        "f01s002-1": _score("f01s002-1", verdict="reframe"),
        "f01s002-2": _score("f01s002-2", kind="film_clips", job_id="g-film-clips-f01")}, film=1)
    path = shotscore.fix_spec(root, 1, "stills", 1, slug="g")
    assert path == root / "specs" / "f01.stills-r1.json"
    spec = json.loads(path.read_text())
    assert "scene" not in spec and spec["scenes"] == ["f01s001"]
    assert spec["art_dir"] == "/x/art" and spec["min_vram_gib"] == 20
    [item] = spec["items"]
    assert item["key"] == "f01s001-1" and item["seed"] != 7
    assert item["prompt"].startswith("a room one") and "the giant is missing" in item["prompt"]


def test_fix_spec_seed_changes_per_round_and_never_repeats(tmp_path):
    """Round 2 starts from round 1's item (a regenerated key keeps its latest prompt and seed) and changes the seed
    again. Fails if round 2 repeats round 1's seed or goes back to the first pass's prompt."""
    root = _title(tmp_path)
    _job_spec(root, "g-stills-f01", [{"key": "f01s001-1", "prompt": "p", "seed": 7}])
    shotscore.write_scene(root, "f01s001", {"f01s001-1": _score("f01s001-1", notes="n1")}, film=1)
    one = json.loads(shotscore.fix_spec(root, 1, "stills", 1, slug="g").read_text())["items"][0]
    shotscore.write_scene(root, "f01s001", {"f01s001-1": _score("f01s001-1", job_id="g-stills-f01-r1", notes="n2")},
                          film=1)
    two = json.loads(shotscore.fix_spec(root, 1, "stills", 2, slug="g").read_text())["items"][0]
    assert two["seed"] not in (7, one["seed"])
    assert "n1" in two["prompt"] and "n2" in two["prompt"]
    assert two["prompt"].count("n1") == 1


def test_fix_spec_refuses_without_regenerate_keys_or_a_base_job(tmp_path):
    root = _title(tmp_path)
    shotscore.write_scene(root, "f01s001", {"f01s001-1": _score("f01s001-1", total=90, status="pass",
                                                                verdict="pass")}, film=1)
    with pytest.raises(ValueError, match="no shot"):
        shotscore.fix_spec(root, 1, "stills", 1, slug="g")
    shotscore.write_scene(root, "f01s001", {"f01s001-1": _score("f01s001-1")}, film=1)
    with pytest.raises(ValueError, match="spec"):
        shotscore.fix_spec(root, 1, "stills", 1, slug="g")


def test_fix_spec_film_clips_clones_the_best_takes_chain(tmp_path):
    """A Wan shot's regenerate is ONE more take: the best take's chain cloned under new keys (continue_from remapped),
    new seeds, the notes in every prompt. Fails if the chain is broken or the old take's keys are reused."""
    root = _title(tmp_path)
    items = [{"key": "f01s001-2a", "shot": 2, "image": "s.png", "prompt": "walks", "seed": 1, "continue_from": None},
             {"key": "f01s001-2b", "shot": 2, "image": None, "prompt": "turns", "seed": 2, "continue_from": "f01s001-2a"},
             {"key": "f01s001-2c", "shot": 2, "image": "s.png", "prompt": "walks", "seed": 3, "continue_from": None},
             {"key": "f01s001-2d", "shot": 2, "image": None, "prompt": "turns", "seed": 4, "continue_from": "f01s001-2c"}]
    _job_spec(root, "g-film-clips-f01", items)
    shotscore.write_scene(root, "f01s001", {"f01s001-2": _score(
        "f01s001-2", kind="film_clips", job_id="g-film-clips-f01", notes="both hands rest on the table", take="f01s001-2d",
        takes={"f01s001-2b": 40, "f01s001-2d": 55})}, film=1)
    spec = json.loads(shotscore.fix_spec(root, 1, "film_clips", 1, slug="g").read_text())
    assert spec["scenes"] == ["f01s001"] and "scene" not in spec
    keys = [i["key"] for i in spec["items"]]
    assert len(keys) == 2 and not set(keys) & {i["key"] for i in items}
    first, second = spec["items"]
    assert first["continue_from"] is None and second["continue_from"] == first["key"]
    assert first["seed"] not in (3, 1, 2, 4) and second["seed"] not in (3, 1, 2, 4)
    assert all("both hands rest on the table" in i["prompt"] for i in spec["items"]) and first["image"] == "s.png"
    assert all(i["shot"] == 2 for i in spec["items"])


def test_fix_spec_never_appends_a_note_the_generator_refuses(tmp_path):
    """FLUX has no negative prompt: `job` refuses a prompt with a negative word, so a review note with one is not appended
    (the key is reported, the seed still changes) and the spec stays buildable. Found by building the real fix job from a
    note "no giant". Fails if the note is appended anyway."""
    root = _title(tmp_path)
    _job_spec(root, "g-stills-f01", [{"key": "f01s001-1", "prompt": "a room", "seed": 7},
                                      {"key": "f01s001-2", "prompt": "a hall", "seed": 8}])
    shotscore.write_scene(root, "f01s001", {"f01s001-1": _score("f01s001-1", notes="no giant"),
                                            "f01s001-2": _score("f01s001-2", notes="the giant stands at the gate")}, film=1)
    skipped = []
    spec = json.loads(shotscore.fix_spec(root, 1, "stills", 1, slug="g", skipped=skipped).read_text())
    by = {i["key"]: i for i in spec["items"]}
    assert by["f01s001-1"]["prompt"] == "a room" and by["f01s001-1"]["seed"] != 7 and skipped == ["f01s001-1"]
    assert "the giant stands at the gate" in by["f01s001-2"]["prompt"]
