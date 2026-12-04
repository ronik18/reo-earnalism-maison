"""rubric.evaluate (P5 Tasks 3 and 4): every item reads an existing score or gate, `not_run` is never a pass, the report
is a proposal. Built from records and report files in a temp root (tests/_rubricfix.py); nothing is rendered."""
import json
from unittest import mock

import pytest

from eav import cli, episodes, film_quality, quality, rubric, shotscore, stylepacks
from tests import _rubricfix as fx
from tests.test_makeinputs import BY, WORDS, confirm_treatment, propose_treatment_step, rec as mi_rec  # noqa: F401
from tests.test_makeinputs import root as mi_root, roster_path, _roster  # noqa: F401  (fixtures)

OWNER_KEYS = ("by", "quote", "approved", "decision", "waived")


def keys_of(node):
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from keys_of(v)
    elif isinstance(node, list):
        for v in node:
            yield from keys_of(v)


def values_of(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from values_of(v)
    elif isinstance(node, list):
        for v in node:
            yield from values_of(v)
    else:
        yield node


@pytest.fixture
def root(tmp_path):
    return tmp_path / "title"


# ------------------------------------------------------------------------------------------------ picture
def test_shot_below_threshold_fails_and_names_fix(root):
    bad = {**fx.GOOD_SCORES, "s1-2": shotscore.THRESHOLD - 1}
    fx.build(root, scores=bad)
    it = fx.item(fx.evaluate(root), "picture.shot_scores")
    assert it["status"] == "fail" and it["blocking"] is True
    assert "s1-2" in it["measured"] and str(shotscore.THRESHOLD - 1) in it["measured"]
    assert it["threshold"] == f"every shot >= {shotscore.THRESHOLD:g}"
    assert it["fix"]["who"] == "root" and f"{cli.PROG} orchestrate --root {root}" in it["fix"]["text"]
    good = root.parent / "good"
    fx.build(good)
    assert fx.item(fx.evaluate(good), "picture.shot_scores")["status"] == "pass"


def test_shot_at_threshold_passes(root):
    fx.build(root, scores={**fx.GOOD_SCORES, "s1-2": shotscore.THRESHOLD})
    assert fx.item(fx.evaluate(root), "picture.shot_scores")["status"] == "pass"


def test_no_shot_scores_is_not_run(root):
    fx.build(root, scores={})
    it = fx.item(fx.evaluate(root), "picture.shot_scores")
    assert it["status"] == "not_run" and "no shot score" in it["measured"]


def test_missing_film_score_is_not_run_and_blocks(root):
    fx.build(root, film_score=None)
    rep = fx.evaluate(root)
    it = fx.item(rep, "picture.film_score")
    assert it["status"] == "not_run" and it["fix"]["text"] == f"{cli.PROG} film-score film-01 --root {root}"
    assert rep["verdict"] == "blocked" and "picture.film_score" in rep["blocking_fails"]


def test_film_score_below_gate_fails_and_owner_accept_is_cited(root):
    rec = fx.build(root, film_score=film_quality.FILM_QUALITY_MIN - 4.5)
    assert fx.item(fx.evaluate(root, rec), "picture.film_score")["status"] == "fail"
    art = next(a for a in rec.data["artifacts"] if a["kind"] == "film")
    rec.event("quality", "film_accepted", {"target": fx.TARGET, "film_sha256": art["sha256"],
                                           "score": film_quality.FILM_QUALITY_MIN - 4.5})
    it = fx.item(fx.evaluate(root, fx.reload(root)), "picture.film_score")
    assert it["status"] == "owner_accepted" and it["cites"].startswith("quality/film_accepted@")
    # another score in the owner's event does not count
    root2 = root.parent / "other"
    rec2 = fx.build(root2, film_score=film_quality.FILM_QUALITY_MIN - 4.5)
    art2 = next(a for a in rec2.data["artifacts"] if a["kind"] == "film")
    rec2.event("quality", "film_accepted", {"target": fx.TARGET, "film_sha256": art2["sha256"], "score": 71.0})
    assert fx.item(fx.evaluate(root2, fx.reload(root2)), "picture.film_score")["status"] == "fail"


def test_a_film_score_of_another_cut_is_not_run(root):
    rec = fx.build(root)
    ev = next(e for e in rec.data["events"] if e["result"] == "film_scored")
    ev["detail"]["film_sha256"] = "0" * 64
    it = fx.item(fx.evaluate(root, rec), "picture.film_score")
    assert it["status"] == "not_run" and "another cut" in it["measured"]


# ------------------------------------------------------------------------------------------------ sound
def test_narration_accept_score_cited_as_owner_accepted(root):
    low = quality.QUALITY_MIN - 3.6
    rec = fx.build(root)
    state = fx.narr_state(score=low)
    assert fx.item(fx.evaluate(root, rec, narr=state), "sound.narration")["status"] == "fail"
    fx.accept_event(rec, low)
    it = fx.item(fx.evaluate(root, fx.reload(root), narr=state), "sound.narration")
    assert it["status"] == "owner_accepted" and it["cites"].startswith("quality/accepted@")
    # an acceptance of a different score, or not written by the owner's command, is nothing
    root2 = root.parent / "other"
    rec2 = fx.build(root2)
    fx.accept_event(rec2, low + 0.1)
    rec2.event("quality", "accepted", {"job_id": fx.JOB, "score": low, "takes_set_sha256": fx.DIGEST, "by": "someone"})
    assert fx.item(fx.evaluate(root2, fx.reload(root2), narr=state), "sound.narration")["status"] == "fail"


def test_accept_score_never_waives_a_failed_voicecheck(root):
    low = quality.QUALITY_MIN - 3.6
    rec = fx.build(root)
    fx.accept_event(rec, low)
    state = fx.narr_state(score=low, failed=("t2",))
    it = fx.item(fx.evaluate(root, fx.reload(root), narr=state), "sound.narration")
    assert it["status"] == "fail" and "t2" in it["measured"]


def test_words_not_run_listed_never_pass(root):
    fx.build(root)
    it = fx.item(fx.evaluate(root, narr=fx.narr_state(takes=3, words_not_run=("t1", "t3"))), "sound.narration")
    assert it["status"] == "advisory" and it["status"] != "pass"   # listed, never a pass; it does not hold the film
    assert "NOT RUN on t1, t3" in it["measured"] and "1 of 3" in it["measured"]
    assert "sound.narration" not in fx.evaluate(root, narr=fx.narr_state(takes=3, words_not_run=("t1", "t3")))["blocking_fails"]
    none = fx.item(fx.evaluate(root, narr=fx.narr_state(takes=0)), "sound.narration")
    assert none["status"] == "advisory" and "no per-take word check" in none["measured"]
    ok = fx.item(fx.evaluate(root, narr=fx.narr_state(takes=3)), "sound.narration")
    assert ok["status"] == "pass" and "3 of 3" in ok["measured"]


def test_narration_without_job_or_score_is_not_run(root):
    fx.build(root)
    with fx.narration(job=False):
        rep = rubric.evaluate(root, fx.TARGET, rec=fx.reload(root))
    assert fx.item(rep, "sound.narration")["status"] == "not_run"
    it = fx.item(fx.evaluate(root, narr=fx.narr_state(fresh=False)), "sound.narration")
    assert it["status"] == "not_run" and it["fix"]["who"] == "operator"


def test_loudness_and_peak_from_gates(root):
    fx.build(root, lufs=-18.5, true_peak=-0.4)
    rep = fx.evaluate(root)
    loud, peak = fx.item(rep, "sound.loudness"), fx.item(rep, "sound.true_peak")
    assert loud["status"] == "fail" and "-18.5 LUFS" in loud["measured"]
    assert loud["threshold"] == f"{film_quality.DELIVERY_LUFS['site']:g} LUFS +- {film_quality.LUFS_TOL:g}"
    assert peak["status"] == "fail" and peak["threshold"].startswith("<= -1.5")
    good = root.parent / "good"
    fx.build(good, lufs=film_quality.DELIVERY_LUFS["site"] + film_quality.LUFS_TOL, true_peak=-1.5)
    rep = fx.evaluate(good)
    assert fx.item(rep, "sound.loudness")["status"] == "pass" and fx.item(rep, "sound.true_peak")["status"] == "pass"


def test_loudness_unrecorded_is_not_run(root):
    rec = fx.build(root)
    art = next(a for a in rec.data["artifacts"] if a["kind"] == "film")
    del art["meta"]["lufs"], art["meta"]["true_peak"]
    rep = fx.evaluate(root, rec)
    assert fx.item(rep, "sound.loudness")["status"] == "not_run" and fx.item(rep, "sound.true_peak")["status"] == "not_run"


def test_voice_margin_from_the_qc_report(root):
    fx.build(root, margin_db=19.0)
    it = fx.item(fx.evaluate(root), "sound.voice_margin")
    assert it["status"] == "fail" and "19.0 dB" in it["measured"] and "s1" in it["measured"]
    good = root.parent / "good"
    fx.build(good)
    assert fx.item(fx.evaluate(good), "sound.voice_margin")["status"] == "pass"
    gone = root.parent / "gone"
    fx.build(gone, qc=False)
    it = fx.item(fx.evaluate(gone), "sound.voice_margin")
    assert it["status"] == "not_run" and it["fix"]["text"] == f"{cli.PROG} qc --root {gone}"
    # a qc report of another cut of the film is not this film's
    stale = root.parent / "stale"
    fx.build(stale)
    p = stale / "qc" / "report.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["items"][fx.TARGET]["sha256"] = "0" * 64
    p.write_text(json.dumps(doc), encoding="utf-8")
    assert fx.item(fx.evaluate(stale), "sound.voice_margin")["status"] == "not_run"


# ------------------------------------------------------------------------------------------------ motion
def test_clips_gate_states(root):
    for state, status in (("fail", "fail"), ("not_run", "not_run"), ("review", "advisory"), ("pass", "pass")):
        r = root.parent / state
        fx.build(r, motion_wan=state)
        assert fx.item(fx.evaluate(r), "motion.clips_gate")["status"] == status, state
    r = root.parent / "none"
    fx.build(r, scores={"s1-1": 90.0, "s1-2": 90.0, "s2-1": 90.0}, span_rows=[("s1", 1, "push", 4.0, 8.0)])
    assert fx.item(fx.evaluate(r), "motion.clips_gate")["status"] == "pass"
    r = root.parent / "unscored"
    fx.build(r, scores={"s1-1": 90.0})
    assert fx.item(fx.evaluate(r), "motion.clips_gate")["status"] == "not_run"


def test_pack_pacing_advisory(mi_root, roster_path):
    propose_treatment_step(mi_root)
    confirm_treatment(mi_root, choose="fable")   # the owner's confirmed pack lives in this title root
    root = mi_root
    rec = mi_rec(root)
    mp4 = root / "film" / fx.TARGET / f"{fx.TARGET}.mp4"
    mp4.parent.mkdir(parents=True)
    mp4.write_bytes(b"film")
    long = [("s1", 1, "push", 4.0, 8.0), ("s1", 2, "push", 8.0, 17.0)]
    rec.add_artifact("film", mp4, {"target": fx.TARGET, "mode": "shots", "lufs": -16.0, "true_peak": -3.0,
                                   "shot_spans": fx.spans(long)})
    rep = fx.evaluate(root, rec)
    it = fx.item(rep, "motion.shot_span")
    assert it["status"] == "advisory" and it["blocking"] is False and "s1-2 9.0 s" in it["measured"]
    assert rep["pack"]["id"] == "fable" and rep["pack"]["sha256"] == stylepacks.sha256("fable")
    assert "motion.shot_span" not in rep["blocking_fails"]
    assert rubric.verdict([it])[0] == "ready_for_owner"


def test_pack_pacing_blocks_when_the_pack_makes_it_blocking(root):
    pack = stylepacks.load("fable")
    info = {"id": "fable", "version": pack["version"], "sha256": stylepacks.sha256("fable")}
    rubric_doc = rubric.load()
    rubric_doc["packs"] = {f"fable@{pack['version']}": {"motion.shot_span": {"blocking": True}}}
    fx.build(root, span_rows=[("s1", 1, "push", 4.0, 14.0)])
    with mock.patch.object(rubric, "_confirmed_pack", return_value=(pack, info)), \
            mock.patch.object(rubric, "load", return_value=rubric_doc):
        rep = fx.evaluate(root)
    it = fx.item(rep, "motion.shot_span")
    assert it["status"] == "fail" and it["blocking"] is True and "motion.shot_span" in rep["blocking_fails"]
    assert rep["verdict"] == "blocked"


def test_no_pack_means_no_pacing_item(root):
    fx.build(root)
    rep = fx.evaluate(root)
    assert rep["pack"] is None and "motion.shot_span" not in {i["id"] for i in rep["items"]}


def test_pack_tightens_the_shot_gate(root):
    pack = stylepacks.load("fable")
    info = {"id": "fable", "version": pack["version"], "sha256": stylepacks.sha256("fable")}
    doc = rubric.load()
    doc["packs"] = {f"fable@{pack['version']}": {"picture.shot_scores": {"min_add": 5}}}
    fx.build(root, scores={**fx.GOOD_SCORES, "s1-2": shotscore.THRESHOLD + 2})
    with mock.patch.object(rubric, "_confirmed_pack", return_value=(pack, info)), \
            mock.patch.object(rubric, "load", return_value=doc):
        it = fx.item(fx.evaluate(root), "picture.shot_scores")
    assert it["status"] == "fail" and it["threshold"] == f"every shot >= {shotscore.THRESHOLD + 5:g}"
    assert fx.item(fx.evaluate(root), "picture.shot_scores")["status"] == "pass"


# ------------------------------------------------------------------------------------------------ the report
VARIANTS = {"pass": dict(), "weak": dict(scores={**fx.GOOD_SCORES, "s1-1": 60.0}, lufs=-18.5),
            "notrun": dict(scores={}, film_score=None, qc=False)}


@pytest.mark.parametrize("variant", sorted(VARIANTS))
def test_report_never_carries_owner_keys(root, variant):
    fx.build(root, **VARIANTS[variant])
    rep = fx.evaluate(root)
    assert not set(keys_of(rep)) & set(OWNER_KEYS)
    assert rep["schema"] == rubric.REPORT_SCHEMA and set(rep["dimensions"]) == set(rubric.DIMENSIONS)
    assert all(i["status"] in rubric.STATUS for i in rep["items"])


@pytest.mark.parametrize("variant", sorted(VARIANTS))
def test_verdict_words_never_approval(root, variant):
    fx.build(root, **VARIANTS[variant])
    rep = fx.evaluate(root)
    assert rep["verdict"] in rubric.VERDICTS
    assert "approved" not in set(values_of(rep)) and "passed" not in set(values_of(rep))
    assert set(rubric.VERDICTS) == {"ready_for_owner", "blocked"}


def test_weak_and_notrun_are_blocked_and_good_is_ready(root):
    fx.build(root, **VARIANTS["weak"])
    weak = fx.evaluate(root)
    assert weak["verdict"] == "blocked"
    assert {"picture.shot_scores", "sound.loudness"} <= set(weak["blocking_fails"])
    nr = root.parent / "nr"
    fx.build(nr, **VARIANTS["notrun"])
    notrun = fx.evaluate(nr)
    assert notrun["verdict"] == "blocked"
    assert {"picture.shot_scores", "picture.film_score", "sound.voice_margin"} <= set(notrun["blocking_fails"])
    assert notrun["dimensions"]["picture"]["fails"] == 2


def test_verdict_function():
    mk = lambda status, blocking=True: {"id": "x", "blocking": blocking, "status": status}  # noqa: E731
    assert rubric.verdict([mk("pass"), mk("advisory"), mk("owner_accepted")]) == ("ready_for_owner", [])
    assert rubric.verdict([mk("fail", False), mk("not_run", False)]) == ("ready_for_owner", [])
    assert rubric.verdict([mk("pass"), mk("not_run")]) == ("blocked", ["x"])
    assert rubric.verdict([mk("fail")]) == ("blocked", ["x"])


def test_evaluate_is_pure_and_deterministic(root):
    fx.build(root)
    before = fx.tree(root)
    one = fx.evaluate(root)
    assert fx.tree(root) == before
    two = fx.evaluate(root, now="2030-01-01T00:00:00+00:00")
    assert rubric.dump(one) == rubric.dump(two)
    p1, sha1 = rubric.write(root, one)
    assert p1 == root / "make" / "review" / f"rubric-{fx.TARGET}.json" and sha1 == rubric.sha256(p1)
    mtime = p1.stat().st_mtime_ns
    p2, sha2 = rubric.write(root, two)
    assert (p2, sha2) == (p1, sha1) and p1.stat().st_mtime_ns == mtime
    side = root / "make" / "review" / f"rubric-{fx.TARGET}.sha256"
    assert side.read_text(encoding="utf-8").strip() == sha1
    assert sorted(p.name for p in p1.parent.iterdir()) == sorted([side.name, p1.name])
    doc, sha, sidecar = rubric.read_report(root, fx.TARGET)
    assert doc == one and sha == sha1 == sidecar
    # a changed input is a changed report: one new file content, one new sha
    weak = root.parent / "weak"
    fx.build(weak, **VARIANTS["weak"])
    assert rubric.write(weak, fx.evaluate(weak))[1] != sha1


def test_rubric_sha_and_evidence_are_recorded(root):
    fx.build(root)
    rep = fx.evaluate(root)
    assert rep["rubric"] == {"version": rubric.load()["version"], "sha256": rubric.sha256()}
    assert rep["film"]["mp4_sha256"] and rep["lang"] == "en" and rep["role"] == "source" and rep["label"] is None
    assert {"shot_scores", "film_score", "qc"} <= set(rep["evidence"])
    der = root.parent / "der"
    fx.build(der, translation=True, language="bn")
    rep = fx.evaluate(der)
    assert rep["role"] == "translation" and rep["label"] == "AI translation" and rep["lang"] == "bn"


def test_no_film_is_not_run_everywhere(root):
    rec = fx.build(root)
    rec.data["artifacts"] = [a for a in rec.data["artifacts"] if a["kind"] != "film"]
    rep = fx.evaluate(root, rec)
    assert fx.item(rep, "sound.loudness")["status"] == "not_run" and rep["film"]["mp4_sha256"] is None
    assert rep["verdict"] == "blocked"


# ====================================================================================== Task 4: story, captions, label
def test_every_item_has_a_reader():
    assert set(rubric.READERS) == set(rubric.READS)
    assert {i["reads"] for i in rubric.load()["items"]} == set(rubric.READS)


def test_missing_recap_fails_story(root):
    fx.build(root, recap_s=None)
    it = fx.item(fx.evaluate(root), "story.hook_recap")
    assert it["status"] == "fail" and "episode 2 has no recap" in it["measured"]
    assert it["fix"]["who"] == "operator" and f"{cli.PROG} episodes --root {root} --film 1 --plan" in it["fix"]["text"]
    short = root.parent / "short"
    fx.build(short, recap_s=episodes.RECAP_S[0] - 2)
    it = fx.item(fx.evaluate(short), "story.hook_recap")
    assert it["status"] == "fail" and "recap runs 8.0 s" in it["measured"]
    long = root.parent / "long"
    fx.build(long, recap_s=episodes.RECAP_S[1] + 3)
    assert "recap runs 18.0 s" in fx.item(fx.evaluate(long), "story.hook_recap")["measured"]
    for edge in episodes.RECAP_S:   # the gate's own edges are inside it
        ok = root.parent / f"edge{edge:g}"
        fx.build(ok, recap_s=edge)
        assert fx.item(fx.evaluate(ok), "story.hook_recap")["status"] == "pass"


def test_hook_missing_fails_and_no_cue_list_is_not_run(root):
    fx.build(root, hook=False)
    it = fx.item(fx.evaluate(root), "story.hook_recap")
    assert it["status"] == "fail" and "episode 1, 2 is not marked a hook" in it["measured"]
    assert it["fix"]["who"] == "root" and "shot-score" in it["fix"]["text"]
    gone = root.parent / "gone"
    rec = fx.build(gone)
    (gone / "film" / fx.TARGET / "film.episodes.json").unlink()
    assert fx.item(fx.evaluate(gone, fx.reload(gone)), "story.hook_recap")["status"] == "not_run"
    noscore = root.parent / "noscore"
    fx.build(noscore, episodes_doc=None)
    (noscore / "film" / fx.TARGET / "film.episodes.json").write_text(json.dumps({"mp4_sha256": "x", "episodes": []}), encoding="utf-8")
    assert fx.item(fx.evaluate(noscore), "story.hook_recap")["status"] == "not_run"


def test_episode_score_below_gate_fails(root):
    rec = fx.build(root, episodes_doc="low")
    it = fx.item(fx.evaluate(root, rec), "story.episodes")
    assert it["status"] == "fail" and "episode 1 at 60" in it["measured"]
    assert it["threshold"] == f"every episode >= {episodes.GATE:g}"
    ev = next(e for e in rec.data["events"] if e["result"] == "scored")
    approval = {"target": fx.TARGET, "episode_score_sha256": ev["detail"]["json_sha256"]}
    rec.event("episodes", "owner_approved", {**approval, "accepted_episode_score": 60.0})
    ok = fx.item(fx.evaluate(root, fx.reload(root)), "story.episodes")
    assert ok["status"] == "owner_accepted" and ok["cites"].startswith("episodes/owner_approved@")
    other = root.parent / "other"
    rec2 = fx.build(other, episodes_doc="low")
    ev2 = next(e for e in rec2.data["events"] if e["result"] == "scored")
    rec2.event("episodes", "owner_approved", {"target": fx.TARGET, "episode_score_sha256": ev2["detail"]["json_sha256"],
                                              "accepted_episode_score": 61.0})
    assert fx.item(fx.evaluate(other, fx.reload(other)), "story.episodes")["status"] == "fail"
    good = root.parent / "good"
    fx.build(good)
    assert fx.item(fx.evaluate(good), "story.episodes")["status"] == "pass"


def test_episode_score_of_another_cut_or_missing_is_not_run(root):
    rec = fx.build(root)
    ev = next(e for e in rec.data["events"] if e["result"] == "scored")
    ev["detail"]["mp4_sha256"] = "0" * 64
    assert fx.item(fx.evaluate(root, rec), "story.episodes")["status"] == "not_run"
    none = root.parent / "none"
    fx.build(none, episodes_doc=None)
    assert fx.item(fx.evaluate(none), "story.episodes")["status"] == "not_run"


def test_score_arc_item(root):
    fx.build(root)
    it = fx.item(fx.evaluate(root), "story.score_arc")
    assert it["status"] == "pass" and "no score arc is confirmed" in it["measured"]
    arc = {"route": "vcsl"}
    rows = [{"kind": "recap_bed", "scene": "s2", "at_s": 0.0, "dur_s": 12.0}]
    with mock.patch.object(rubric, "_arc_rows", return_value=(arc, rows)):
        gone = fx.item(fx.evaluate(root), "story.score_arc")
        assert gone["status"] == "fail" and "s2 recap_bed" in gone["measured"]
        (root / "specs").mkdir()
        (root / "specs" / "s2.music.json").write_text(json.dumps({"edges": rows}), encoding="utf-8")
        assert fx.item(fx.evaluate(root), "story.score_arc")["status"] == "pass"
    with mock.patch.object(rubric, "_arc_rows", return_value=(arc, [])):
        assert fx.item(fx.evaluate(root), "story.score_arc")["status"] == "not_run"


def test_caption_overspeed_fails(root):
    fx.build(root, vtt=fx.FAST_VTT)
    rep = fx.evaluate(root)
    it = fx.item(rep, "captions.cps")
    assert it["status"] == "fail" and "cue at 16.000 s" in it["measured"] and "characters/s" in it["measured"]
    assert it["threshold"].startswith("at most ") and "en" in it["threshold"]
    assert fx.item(rep, "captions.accuracy")["status"] == "pass"   # the speed is the other item's
    good = root.parent / "good"
    fx.build(good)
    assert fx.item(fx.evaluate(good), "captions.cps")["status"] == "pass"


def test_caption_accuracy_fails_on_layout_and_on_cue_sync(root):
    three = fx.GOOD_VTT + "\n00:00:16.000 --> 00:00:19.000\na\nb\nc\n"
    fx.build(root, vtt=three)
    it = fx.item(fx.evaluate(root), "captions.accuracy")
    assert it["status"] == "fail" and "3 lines" in it["measured"]
    sync = root.parent / "sync"
    fx.build(sync, sync_off=2)
    it = fx.item(fx.evaluate(sync), "captions.accuracy")
    assert it["status"] == "fail" and "2 subtitle cue(s)" in it["measured"]
    novtt = root.parent / "novtt"
    fx.build(novtt, vtt=None)
    rep = fx.evaluate(novtt)
    assert fx.item(rep, "captions.accuracy")["status"] == "not_run" and fx.item(rep, "captions.cps")["status"] == "not_run"
    unscored = root.parent / "unscored"
    fx.build(unscored, film_score=None)
    it = fx.item(fx.evaluate(unscored), "captions.accuracy")
    assert it["status"] == "not_run" and "cue sync" in it["measured"]


def test_derived_film_without_label_fails_not_waivable(root):
    fx.build(root, translation=True, language="bn", cards="nolabel")
    rep = fx.evaluate(root)
    it = fx.item(rep, "label.ai_translation")
    assert it["status"] == "fail" and it["blocking"] is True and "no label line" in it["measured"]
    assert next(i for i in rubric.load()["items"] if i["id"] == "label.ai_translation")["waivable"] is False
    assert rep["verdict"] == "blocked" and "label.ai_translation" in rep["blocking_fails"]
    absent = root.parent / "absent"
    fx.build(absent, translation=True, language="bn", cards=False)
    assert fx.item(fx.evaluate(absent), "label.ai_translation")["status"] == "not_run"
    ok = root.parent / "ok"
    fx.build(ok, translation=True, language="bn")
    pass_ = fx.item(fx.evaluate(ok), "label.ai_translation")
    assert pass_["status"] == "pass" and "AI translation (" in pass_["measured"]
    # cards of another cut than this film are not its label
    swapped = root.parent / "swapped"
    rec = fx.build(swapped, translation=True, language="bn")
    art = next(a for a in rec.data["artifacts"] if a["kind"] == "film")
    art["meta"]["cards_sha256"] = "0" * 64
    assert fx.item(fx.evaluate(swapped, rec), "label.ai_translation")["status"] == "fail"


def test_source_film_label_item_is_pass_with_null_label(root):
    fx.build(root)
    rep = fx.evaluate(root)
    it = fx.item(rep, "label.ai_translation")
    assert it["status"] == "pass" and rep["label"] is None and rep["role"] == "source"
    # a source film is never asked for a label, even when its cards carry none
    assert "no label is asked" in it["measured"] or "none is asked" in it["measured"]


def test_disclosure_in_the_container_metadata(root):
    fx.build(root, mp4="meta")
    assert fx.item(fx.evaluate(root), "label.disclosure")["status"] == "pass"
    bare = root.parent / "bare"
    fx.build(bare, mp4="bare")
    it = fx.item(fx.evaluate(bare), "label.disclosure")
    assert it["status"] == "fail" and "comment and description" in it["measured"]
    fake = root.parent / "fake"
    fx.build(fake)
    assert fx.item(fx.evaluate(fake), "label.disclosure")["status"] == "not_run"


def test_licence_item_fails_on_missing_record(root):
    fx.build(root, stems="unlicensed")
    it = fx.item(fx.evaluate(root), "label.licences")
    assert it["status"] == "fail" and "s1-drone.wav" in it["measured"] and it["blocking"] is True
    assert it["fix"]["who"] == "root"
    good = root.parent / "good"
    fx.build(good)
    assert fx.item(fx.evaluate(good), "label.licences")["status"] == "pass"
    blocked = root.parent / "blocked"
    fx.build(blocked, extra_meta={"stills": {"release_blockers": [{"key": "s1-1", "blocker": "licence unverified"}]}})
    it = fx.item(fx.evaluate(blocked), "label.licences")
    assert it["status"] == "fail" and "still s1-1" in it["measured"]
    nomix = root.parent / "nomix"
    fx.build(nomix, stems=False)
    assert fx.item(fx.evaluate(nomix), "label.licences")["status"] == "not_run"
    nolic = root.parent / "nolic"
    rec = fx.build(nolic)
    mix = nolic / "film" / fx.TARGET / "audio" / "s1.mix.json"
    doc = json.loads(mix.read_text(encoding="utf-8"))
    doc["fx"]["foley"] = [{"path": "/x/step.wav"}]
    mix.write_text(json.dumps(doc), encoding="utf-8")
    it = fx.item(fx.evaluate(nolic, rec), "label.licences")
    assert it["status"] == "fail" and "step.wav" in it["measured"]


def test_period_findings_cite_owner_overrides(root):
    fx.build(root, bible=fx.BAD_BIBLE)
    it = fx.item(fx.evaluate(root), "label.period")
    assert it["status"] == "fail" and "'gas lamp'" in it["measured"]
    held = root.parent / "held"
    fx.build(held, bible=fx.BAD_BIBLE, overrides={"period:gas lamp": "the book names a gas lamp"})
    it = fx.item(fx.evaluate(held), "label.period")
    assert it["status"] == "owner_accepted" and "period:gas lamp" in it["cites"]
    assert "picks/gate-overrides.json" in it["cites"]
    clean = root.parent / "clean"
    fx.build(clean, bible=fx.BIBLE)
    assert fx.item(fx.evaluate(clean), "label.period")["status"] == "pass"
    nobible = root.parent / "nobible"
    fx.build(nobible)
    assert fx.item(fx.evaluate(nobible), "label.period")["status"] == "not_run"
    bad = root.parent / "badjson"
    fx.build(bad, bible=fx.BIBLE)
    (bad / "picks").mkdir()
    (bad / "picks" / "gate-overrides.json").write_text("{", encoding="utf-8")
    assert fx.item(fx.evaluate(bad), "label.period")["status"] == "not_run"


def test_derived_period_reads_the_source_roots_bible(tmp_path):
    src = tmp_path / "src"
    fx.build(src, bible=fx.BAD_BIBLE)
    child = src / "langs" / "bn"
    rec = fx.build(child, translation=True, language="bn")
    rec.data["source"]["derived_from"] = {"root": "../.."}
    assert fx.item(fx.evaluate(child, rec), "label.period")["status"] == "fail"


def test_series_needs_factcheck(root):
    sha = "5" * 64
    fx.build(root, series=True)
    it = fx.item(fx.evaluate(root), "label.factcheck")
    assert it["status"] == "fail" and it["blocking"] is True and "no factcheck.json" in it["measured"]
    assert it["fix"]["who"] == "reviewer"
    good = {"schema": "eav.series-factcheck/1", "scripts_sha256": sha, "role": "reviewer", "by": "R. Viewer",
            "claims": [{"anchor_index": 1, "n": 1, "verdict": "supported"}]}
    (root / "factcheck.json").write_text(json.dumps(good), encoding="utf-8")
    assert fx.item(fx.evaluate(root), "label.factcheck")["status"] == "pass"
    for bend in ({"scripts_sha256": "0" * 64}, {"role": "owner"}, {"by": ""},
                 {"claims": [{"anchor_index": 1, "n": 1, "verdict": "unsupported"}]}, {"schema": "x"}):
        (root / "factcheck.json").write_text(json.dumps({**good, **bend}), encoding="utf-8")
        assert fx.item(fx.evaluate(root), "label.factcheck")["status"] == "fail", bend
    export = root.parent / "export"
    fx.build(export)
    assert "label.factcheck" not in {i["id"] for i in fx.evaluate(export)["items"]}


def test_the_ready_film_is_ready_for_the_owner_and_nothing_more(root):
    fx.build(root, mp4="meta", bible=fx.BIBLE)
    rep = fx.evaluate(root)
    assert rep["verdict"] == "ready_for_owner" and rep["blocking_fails"] == []
    assert {i["id"] for i in rep["items"]} == {i["id"] for i in rubric.load()["items"]
                                               if i.get("when") not in ("pack", "series", "growth", "critique")}
    assert {i["status"] for i in rep["items"]} == {"pass"}
    assert all(rep["dimensions"][d]["score"] == 100 for d in rubric.DIMENSIONS)
    assert not set(keys_of(rep)) & set(OWNER_KEYS)
    assert "approved" not in set(values_of(rep)) and "passed" not in set(values_of(rep))


def test_derived_film_reads_the_source_roots_pictures(tmp_path):
    src = tmp_path / "src"
    fx.build(src, scores={**fx.GOOD_SCORES, "s1-2": shotscore.THRESHOLD - 1})
    child = src / "langs" / "bn"
    rec = fx.build(child, translation=True, language="bn", scores={}, derived_from="../..")
    rep = fx.evaluate(child, rec)
    it = fx.item(rep, "picture.shot_scores")
    assert it["status"] == "fail" and "s1-2" in it["measured"] and "the source's pictures" in it["measured"]
    good = tmp_path / "good"
    fx.build(good)
    child2 = good / "langs" / "bn"
    rec2 = fx.build(child2, translation=True, language="bn", scores={}, derived_from="../..")
    rep2 = fx.evaluate(child2, rec2)
    assert fx.item(rep2, "picture.shot_scores")["status"] == "pass" and "shot_scores" in rep2["evidence"]
    assert fx.item(rep2, "story.hook_recap")["status"] == "pass"        # the opening shots' hook marks are the source's
    # a source film (not derived) with no scores of its own is not run, never borrowed
    lone = tmp_path / "lone"
    assert fx.item(fx.evaluate(lone, fx.build(lone, scores={})), "picture.shot_scores")["status"] == "not_run"
    # a derived film with no source root to read is not run
    orphan = tmp_path / "orphan"
    assert fx.item(fx.evaluate(orphan, fx.build(orphan, translation=True, language="bn", scores={})),
                   "picture.shot_scores")["status"] == "not_run"
