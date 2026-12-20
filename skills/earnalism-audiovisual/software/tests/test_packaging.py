"""packaging: 3 titles and 3 thumbnails with reasons and deterministic checks; the owner's pick only by packaging-pick."""
import contextlib
import hashlib
import io
import json
from pathlib import Path

import pytest
from PIL import Image

from eav import cli, packaging


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


def still(path: Path, shade=90) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (320, 180), (shade, 60, 40)).save(path)
    return path


@pytest.fixture
def stills(tmp_path):
    return [still(tmp_path / "s1.png"), still(tmp_path / "s2.png", 120)]


def test_graphemes_count_a_conjunct_once():
    assert packaging.graphemes("ক্ষ") == 1
    assert packaging.graphemes("ঠাকুর্দ্দা") == 3   # ঠা কু র্দ্দা
    assert packaging.graphemes("The  Giant") == 9


def test_title_band_per_language():
    assert packaging.check_title("The Selfish Giant: a wall against children", "en")[0]["status"] == "pass"
    assert packaging.check_title("Giant", "en")[0]["status"] == "fail"
    assert packaging.check_title("The Selfish Giant", "en")[0]["status"] == "pass"
    assert packaging.check_title("x" * 90, "en")[0]["status"] == "fail"
    assert packaging.check_title("ঠাকুর্দ্দার শেষ গল্প", "bn")[0]["status"] == "pass"


def test_legibility_at_168():
    assert packaging.legibility("The Selfish Giant")["ok"]
    assert packaging.legibility("")["ok"]
    assert not packaging.legibility("A very long title that will never fit here at all")["ok"]


def test_bengali_shaping_fuses_conjuncts_and_finds_no_tofu():
    sh = packaging.shaping("ঠাকুর্দ্দা ক্ষমা")
    assert sh["raqm"] and sh["tofu"] == [] and sh["ok"]
    assert {c["cluster"] for c in sh["conjuncts"]} >= {"ক্ষ"} and all(c["fused"] for c in sh["conjuncts"])
    assert packaging.shaping("ক ข")["tofu"] == ["ข"]   # Thai is not in the Maison fonts: tofu


def test_build_default_three_and_three(tmp_path, stills):
    doc = packaging.build(1, "en", "The Selfish Giant", "This giant built a wall against children.", stills,
                          subjects=["the giant"])
    assert doc["schema"] == packaging.SCHEMA and doc["film"] == "film-01"
    assert len(doc["titles"]) == len(doc["thumbnails"]) == 3
    assert all(o["reason"] and "\n" not in o["reason"] for o in doc["titles"] + doc["thumbnails"])
    # nothing that is not in the title or hook is written
    for t in doc["titles"]:
        assert set(t["text"].replace(":", " ").replace("|", " ").split()) <= set(
            "The Selfish Giant This giant built a wall against children".split())
    th = doc["thumbnails"]
    assert [v["still"]["path"] for v in th] == [str(stills[0]), str(stills[1]), str(stills[0])]
    checks = {c["check"]: c["status"] for c in th[0]["checks"]}
    assert checks == {"one_subject": "pass", "words": "pass", "legible_168": "pass", "no_logo": "pass"}
    assert {c["check"]: c["status"] for c in th[1]["checks"]}["one_subject"] == "not_run"   # nobody declared it
    assert all(v["logo"] is None for v in th)
    assert packaging.build(1, "en", "The Selfish Giant", "This giant built a wall against children.", stills,
                           subjects=["the giant"]) == doc   # deterministic


def test_authored_input_is_checked(tmp_path, stills):
    inp = {"schema": packaging.INPUT_SCHEMA,
           "titles": [{"text": "ঠাকুর্দ্দার শেষ গোপন কথা", "reason": "promise"}] * 3,
           "thumbnails": [{"text": "দাদুর গোপন কথা", "still": str(stills[0]), "subjects": ["ঠাকুর্দ্দা"], "reason": "one face"},
                          {"text": "one two three four five", "still": str(stills[1]), "subjects": ["a", "b"], "reason": "two"},
                          {"text": "", "still": str(stills[0]), "subjects": ["x"], "reason": "picture"}]}
    doc = packaging.build("film-02", "bn", "t", "h", authored=inp)
    c0 = {c["check"]: c["status"] for c in doc["thumbnails"][0]["checks"]}
    assert c0["bengali_shaping"] == "pass" and c0["words"] == "pass"
    c1 = {c["check"]: c["status"] for c in doc["thumbnails"][1]["checks"]}
    assert c1["one_subject"] == "fail" and c1["words"] == "fail"
    assert doc["summary"]["fail"] >= 2
    bad = dict(inp, titles=inp["titles"][:2])
    with pytest.raises(ValueError, match="exactly 3"):
        packaging.build("film-02", "bn", "t", "h", authored=bad)
    with pytest.raises(ValueError, match="one-line reason"):
        packaging.build("film-02", "bn", "t", "h", authored=dict(inp, titles=[{"text": "x", "reason": "a\nb"}] * 3))


def test_film_id_is_strict():
    assert packaging.film_id("3") == "film-03"
    for bad in ("../x", "film-1", "film-01/.."):
        with pytest.raises(ValueError):
            packaging.film_id(bad)


def test_write_only_under_make_packaging_and_pick_binds_sha(tmp_path, stills):
    root = tmp_path / "root"
    doc = packaging.build(1, "en", "The Selfish Giant", "A wall against children", stills)
    path, sha = packaging.write(root, doc)
    assert path == root / "make" / "packaging" / "film-01" / "options.json"
    assert sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) == ["make/packaging/film-01/options.json"]
    assert not packaging.status(root, 1)["picked"]
    with pytest.raises(ValueError, match="current file"):
        packaging.record_pick(root, 1, title=1, thumbnail_n=1, by="Owner", quote="this one", options_sha256="0" * 64)
    with pytest.raises(ValueError, match="1-3"):
        packaging.record_pick(root, 1, title=4, thumbnail_n=1, by="Owner", quote="this one", options_sha256=sha)
    packaging.record_pick(root, 1, title=2, thumbnail_n=1, by="Owner", quote="this one", options_sha256=sha)
    st = packaging.status(root, 1)
    assert st["present"] and st["picked"]
    # a new options file un-binds the old pick
    packaging.write(root, packaging.build(1, "en", "The Selfish Giant", "A wall against the children", stills))
    assert not packaging.status(root, 1)["picked"]


def test_make_never_picks():
    src = (Path(packaging.__file__).parent / "make.py").read_text(encoding="utf-8")
    assert "packaging" not in src


def test_cli_smoke(tmp_path, stills):
    root = tmp_path / "root"
    code, out = run("packaging", "--root", root, "--film", "1", "--lang", "en", "--title", "The Selfish Giant",
                    "--hook", "This giant built a wall against children.", "--still", stills[0], "--subject", "the giant")
    assert code == 0, out
    assert "thumbnail 3: (picture only)" in out and "packaging-pick" in out
    sha = hashlib.sha256((root / "make/packaging/film-01/options.json").read_bytes()).hexdigest()
    code, out = run("packaging-pick", "--root", root, "--film", "film-01", "--title", "1", "--thumbnail", "2",
                    "--by", "Owner", "--quote", "title one", "--sha", sha)
    assert code == 0, out
    assert json.loads((root / "make/packaging/film-01/pick.json").read_text())["thumbnail"] == 2
    code, out = run("packaging-pick", "--root", root, "--film", "1", "--title", "1", "--thumbnail", "2",
                    "--by", "Owner", "--quote", "x", "--sha", "f" * 64)
    assert code == 2 and "STOP" in out


import tempfile
import unittest
from unittest import mock


class ManualExportTests(unittest.TestCase):
    """Boundary orchestration only: mocked PASS is not real title acceptance."""
    def test_exact_payload_account_and_candidate_reach_canonical_verifier(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            decision = root / "release" / "decision.json"
            film = root / "candidate.mp4"
            metadata = {"title": "Reviewed exact text", "selfDeclaredMadeForKids": False}
            result = {"ok": True, "film_sha256": "a" * 64,
                      "publication": {"artifacts": {"title": {"path": "title.txt", "sha256": "b" * 64}}}}
            with mock.patch.object(releasegate, "verify_publication", return_value=result, create=True) as verify:
                got = packaging.manual_export(root, film, decision_path=decision, metadata=metadata, account_id="actual-account")
            verify.assert_called_once_with(decision.resolve(), film.resolve(), metadata, channel_id="actual-account", platform="youtube")
            self.assertEqual(got["status"], "READY_FOR_OWNER_RELEASE")
            self.assertEqual(got["publication"], result["publication"])

    def test_missing_review_payload_or_account_refuses_before_verification(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            good = dict(decision_path=root / "release" / "decision.json", metadata={"title": "Reviewed"}, account_id="account")
            with mock.patch.object(releasegate, "verify_publication", create=True) as verify:
                for field in good:
                    with self.subTest(field=field), self.assertRaises(releasegate.Refused):
                        packaging.manual_export(root, root / "candidate.mp4", **{**good, field: None})
                verify.assert_not_called()

    def test_changed_or_unreviewed_package_and_other_title_refuse(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            args = dict(decision_path=root / "release" / "decision.json", metadata={"title": "Changed"}, account_id="account")
            with mock.patch.object(releasegate, "verify_publication", return_value={"ok": False, "reasons": ["stale metadata or master"]}, create=True):
                with self.assertRaisesRegex(releasegate.Refused, "stale metadata or master"):
                    packaging.manual_export(root, root / "candidate.mp4", **args)
            with mock.patch.object(releasegate, "verify_publication", create=True) as verify:
                with self.assertRaises(releasegate.Refused):
                    packaging.manual_export(root, root / "candidate.mp4", **{**args, "decision_path": root / "other-title" / "release" / "decision.json"})
                verify.assert_not_called()

    def test_child_directed_selection_holds_for_owner_disposition(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with mock.patch.object(releasegate, "verify_publication", return_value={"ok": True}, create=True):
                with self.assertRaisesRegex(releasegate.Refused, "audience-policy disposition"):
                    packaging.manual_export(root, root / "candidate.mp4", decision_path=root / "release" / "decision.json",
                                         metadata={"selfDeclaredMadeForKids": True}, account_id="account")


def fv1_fixture(section="earth-flagship", contract=None, subject=None):
    """Artificial reviewer responses for unit tests only. Never a template for production observations."""
    from eav import prove, sections
    contract = contract or prove.skeleton("fixture", "test", section)
    subject = subject or packaging.fv1_subject("a"*64, prove.contract_sha256(contract), section,
        {"platform": "youtube", "channel_id": "fixture", "metadata_sha256": "b"*64}, {"captions": {"sha256": "c"*64}}, "v1")
    first = dict(schema="FV-1", scope="full_export", viewer_id="new viewer", fresh_independent=True, heard_sound="yes",
                 sha256=subject["film_sha256"], format="16:9 · 24 fps", audience="adults", language="English",
                 started_at="2026-12-17T12:00:00Z", ended_at="2026-12-17T12:00:06Z", recorded_at="2026-12-17T12:01:00Z",
                 coverage=dict(reason="ended", playing_elapsed_s=6, ended=True, full_range=True, initial_rate=1, initial_muted=False, initial_hidden=False,
                               initial_volume=1, seeks=0, rate_changes=0, mute_events=0, hidden_events=0, pauses=0,
                               waiting_events=0, sequence_errors=0, first_frame=0, last_frame=143,
                               frame_callbacks=144, frames_dropped=0, issues=[], duration_s=6, played_s=[[0, 6]], frames_expected=144, frames_total=144),
                 response=dict.fromkeys(("limitations", "retelling", "opening_promise", "payoff", "strongest_beat", "first_issue",
                                         "consequence", "first_issue_timecode"), "synthetic observation"))
    first["response"].update(first_issue_timecode="none", first_issue="none", consequence="none")
    critic = "independent-fixture"
    panel = [dict(by=critic, independent=True, qualified=True, full_av=True, sha256=subject["film_sha256"],
                  scores={k: 9.5 for k, _ in sections.RUBRIC_DIMENSIONS})]
    comparison = dict(baseline_sha256="e"*64, approval_evidence="fixture", best_approved=True, unlabeled=True,
                      normal_speed_sound=True, both_joins=True, ordinary="ordinary", hero="hero", framing="matched",
                      duration_scale="matched", level_device="matched", no_regression=True, attributes={})
    for key, mode in packaging.fv1_criteria(section, contract).items():
        comparison["attributes"][key] = dict(start_s=0, end_s=5, by=critic, evidence="fixture",
            reference_sha256="f"*64, source="moving_with_sound" if mode == "moving" else "still",
            verdict="EXCEEDS" if mode == "moving" else "COMPARABLE", improvement="fixture",
            independently_confirmed=True, failure_detected=True)
    gates = dict.fromkeys(sections.COMMON_IDS, True)
    gates.update({g["id"]: True for g in sections.profile(section)["hard_gates"]})
    rec = dict(schema="eav.fv1/1", subject=subject, blind=first, makers=["fixture-writer", "fixture-producer"], audience="adults",
               format=first["format"], language=first["language"], private_scope_verified=True, unprimed=True,
               no_script=True, critique_at="2026-12-17T12:05:00Z", critic=critic, panel=panel, gates=gates,
               criticism=dict.fromkeys(packaging.FV1_DIAGNOSIS, "fixture"), devices_actual=True,
               qualified_listening=True, full_av=True, uninspected=[], defects=[], defect_sweep="fixture",
               comparison=comparison)
    return rec, contract


def fv1_run(rec, contract, **kwargs):
    return packaging.fv1_assess(rec, kwargs.get("subject", rec["subject"]), contract, "fixture-writer", 6, producer="fixture-producer")


@pytest.mark.parametrize("section", ["earth-flagship", "stories-that-stay", "what-if",
                                     "science-of-everything", "forgotten-worlds", "mythology"])
def test_fv1_six_profiles(section):
    rec, c = fv1_fixture(section)
    out = fv1_run(rec, c)
    assert out["score"] == 95 and out["status"] == packaging.FV1_READY
    if section in ("what-if", "science-of-everything"):
        assert "R04/texture" in rec["comparison"]["attributes"]
    rec["comparison"]["attributes"].pop(next(k for k in rec["comparison"]["attributes"] if "/" in k))
    assert fv1_run(rec, c)["status"] == "HELD"


@pytest.mark.parametrize("path,value", [
    ("blind.fresh_independent", False), ("blind.viewer_id", " FIXTURE-Writer "), ("blind.heard_sound", "partly"),
    ("blind.viewer_id", " FIXTURE-PRODUCER "), ("makers", ["fixture-writer"]),
    ("blind.scope", "excerpt"), ("blind.coverage.frame_callbacks", 119), ("blind.coverage.waiting_events", 1),
    ("blind.coverage.seeks", 1), ("blind.coverage.issues", ["hidden"]), ("blind.coverage.full_range", False),
    ("blind.coverage.frames_dropped", 1), ("blind.coverage.initial_rate", 1.5), ("blind.coverage.played_s", [[1, 6]]),
    ("blind.response.retelling", ""), ("blind.response.strongest_beat", None), ("blind.sha256", "c"*64),
    ("critique_at", "2026-12-17T11:00:00Z"), ("criticism.every_join", ""), ("criticism.muted_space_and_action", None),
    ("devices_actual", False), ("qualified_listening", False), ("full_av", False), ("uninspected", ["sound"]),
    ("panel", []), ("gates.C1", False), ("gates.C7", False), ("comparison.baseline_sha256", "a"*64),
    ("comparison.unlabeled", False), ("comparison.normal_speed_sound", False), ("comparison.both_joins", False),
    ("comparison.no_regression", False), ("comparison.attributes.motion.source", "still"),
    ("comparison.attributes.sound.verdict", "COMPARABLE"), ("comparison.attributes.R01/coastline.verdict", "BELOW"),
    ("comparison.attributes.R02/rim depth.verdict", "INSUFFICIENT EVIDENCE"),
    ("comparison.attributes.clarity.failure_detected", False), ("comparison.attributes.motion.independently_confirmed", False),
    ("comparison.attributes.motion.end_s", 7), ("defects", [{}])
])
def test_fv1_refuses_missing_or_contradictory_evidence(path, value):
    rec, c = fv1_fixture()
    obj = rec
    *keys, k = path.split(".")
    for part in keys:
        obj = obj[part]
    obj[k] = value
    assert fv1_run(rec, c)["status"] != packaging.FV1_READY


def test_fv1_real_floor_independent_only_and_no_waiver():
    from copy import deepcopy
    rec, c = fv1_fixture()
    row = rec["panel"][0]
    row["scores"] = dict.fromkeys(row["scores"], 9)
    assert fv1_run(rec, c)["score"] == 90 and fv1_run(rec, c)["status"] == packaging.FV1_READY
    row["scores"]["platform_composition"] = 7.9
    row["scores"]["source_accuracy"] = 10
    assert fv1_run(rec, c)["status"] == "REVISE"
    row["scores"]["platform_composition"] = float("nan")
    assert fv1_run(rec, c)["status"] == "HELD"
    row["scores"]["platform_composition"] = 9
    rec["panel"].append(deepcopy(row))
    assert fv1_run(rec, c)["score"] is None
    rec["panel"][1]["by"] = "another"
    rec["panel"][1]["independent"] = False
    assert fv1_run(rec, c)["score"] is None
    rec["panel"][1]["independent"] = True
    rec["panel"][1]["scores"]["source_accuracy"] = 9
    assert fv1_run(rec, c)["score"] == 91.25
    c["scorecard"]["threshold"] = 96
    assert fv1_run(rec, c)["status"] == "REVISE"


def test_fv1_export_context_and_native_listener():
    rec, c = fv1_fixture("stories-that-stay")
    rec["language"] = rec["blind"]["language"] = "Bengali"
    assert fv1_run(rec, c)["status"] == "HELD"
    rec["native_listener"] = "native"
    assert fv1_run(rec, c)["status"] == packaging.FV1_READY
    for key in rec["subject"]:
        changed = {**rec["subject"], key: "changed"}
        assert packaging.fv1_path(changed) != packaging.fv1_path(rec["subject"])
        assert fv1_run(rec, c, subject=changed)["status"] == "HELD"


def test_fv1_one_frame_does_not_establish_playback():
    rec, contract = fv1_fixture()
    rec["blind"]["coverage"].update(frame_callbacks=1, frames_total=1, frames_expected=1, last_frame=0)
    assert fv1_run(rec, contract)["status"] == "HELD"


def test_fv1_separate_destinations_with_same_payload():
    rec, _ = fv1_fixture()
    old = rec["subject"]
    changed = {**old, "target": {**old["target"], "channel_id": "another"}}
    assert packaging.fv1_path(changed) != packaging.fv1_path(old)
    assert packaging.fv1_destination(changed["target"]) != packaging.fv1_destination(old["target"])


def test_fv1_primes_no_viewer_and_fills_no_scores():
    rec, contract = fv1_fixture()
    subject = rec["subject"]
    with pytest.raises(ValueError):
        packaging.fv1_review_form(subject, contract, {**rec["blind"], "scope": "excerpt"})
    form = packaging.fv1_review_form(subject, contract, rec["blind"])
    assert set(form["comparison"]["attributes"]) == set(rec["comparison"]["attributes"])
    assert fv1_run(form, contract)["score"] is None
    assert fv1_run(form, contract)["status"] == "HELD"


def test_fv1_targeted_repair_does_not_auto_close_or_repeat():
    rec, contract = fv1_fixture()
    item = dict(id="d1", start_s=1, end_s=2, severity="high", consequence="hard to read", evidence="sample",
                fix="reflow", retest="read on phone", status="open")
    rec["defects"] = [dict(item, severity="medium", id="d2", start_s=2, end_s=3), item]
    assert fv1_run(rec, contract)["status"] == "REVISE"
    work = packaging.fv1_next_fix(rec, [], 1)
    assert work["id"] == "d1" and work["action"] == "REVISE"
    assert packaging.fv1_next_fix(rec, [dict(work, outcome="regression")], 1)["id"] == "d2"
    assert packaging.fv1_next_fix(rec, [], 0)["action"] == "HOLD"
    rec["defects"] = [item]
    item.update(status="corrected", verified=True, before_sha256="b"*64, result="read", verified_by="fixture-writer")
    assert fv1_run(rec, contract)["status"] == "HELD"
    item.update(verified_by=rec["critic"], after_sha256=rec["subject"]["film_sha256"])
    assert fv1_run(rec, contract)["status"] == packaging.FV1_READY
    item.update(end_s=100)
    assert fv1_run(rec, contract)["status"] == "HELD"


def test_fv1_first_friction_requires_a_matching_timecoded_disposition():
    rec, c = fv1_fixture()
    answer = rec["blind"]["response"]
    answer.update(first_issue="The label disappeared", consequence="Lost the meaning of the speed")
    assert fv1_run(rec, c)["status"] == "HELD"
    answer["first_issue_timecode"] = "00:01"
    rec["first_issue_disposition"] = "checked"
    assert fv1_run(rec, c)["status"] == "HELD"
    rec["first_issue_disposition"] = dict(start_s=1.5, end_s=2.4, reason="deliberate fade", evidence="frames 36–57")
    assert fv1_run(rec, c)["status"] == packaging.FV1_READY
    for stamp in ("00:02:00", "00:60", "00:06", "-1:01", "01:00", "00:00", "only once"):
        answer["first_issue_timecode"] = stamp
        assert fv1_run(rec, c)["status"] == "HELD"
    answer["first_issue_timecode"] = "unknown"
    assert fv1_run(rec, c)["status"] == packaging.FV1_READY
    del rec["first_issue_disposition"]["evidence"]
    assert fv1_run(rec, c)["status"] == "HELD"
    assert answer["first_issue_timecode"] == "unknown"


def test_fv1_disposition_cannot_hide_behind_unrelated_or_duplicate_finding():
    rec, c = fv1_fixture()
    rec["blind"]["response"].update(first_issue="Type too small", first_issue_timecode="00:02",
                                    consequence="Missed the point")
    defect = dict(id="d1", start_s=1, end_s=2, severity="high", consequence="hard to read", evidence="sample",
                  fix="reflow", retest="read on phone", status="corrected", verified=True, before_sha256="b"*64,
                  result="read", verified_by=rec["critic"], after_sha256=rec["subject"]["film_sha256"])
    rec["defects"] = [defect]
    assert fv1_run(rec, c)["status"] == "HELD"
    rec["first_issue_disposition"] = {"defect_id": "d1"}
    assert fv1_run(rec, c)["status"] == "HELD"
    defect["end_s"] = 2.5
    assert fv1_run(rec, c)["status"] == packaging.FV1_READY
    rec["defects"].append(dict(defect, id=" D1 "))
    assert fv1_run(rec, c)["status"] == "HELD"


@pytest.mark.parametrize("outcome", ["active", "awaiting_review", "failed", "regression"])
def test_fv1_retest_wording_and_aliases_do_not_enable_duplicate_jobs(outcome):
    rec, _ = fv1_fixture()
    defect = dict(id="d1", start_s=1, end_s=2, severity="high", fix="move label", retest="read", status="open")
    rec["defects"] = [defect]
    prior = dict(packaging.fv1_next_fix(rec, [], 1), outcome=outcome)
    defect.update(fix=" Move  Label ", retest="read on phone")
    assert packaging.fv1_next_fix(rec, [prior], 1)["action"] == "HOLD"
    defect.update(id="another", start_s=1.5, end_s=3)
    assert packaging.fv1_next_fix(rec, [prior], 1)["action"] == "HOLD"
    defect["fix"] = "adjust contrast"
    expected = "HOLD" if outcome in ("active", "awaiting_review") else "REVISE"
    assert packaging.fv1_next_fix(rec, [prior], 1)["action"] == expected
    defect["start_s"] = 2
    assert packaging.fv1_next_fix(rec, [prior], 1)["action"] == "REVISE"
    del prior["end_s"]
    assert packaging.fv1_next_fix(rec, [prior], 1)["action"] == expected


def test_fv1_streamed_history_protects_every_open_interval():
    rec, _ = fv1_fixture()
    item = dict(id="a", start_s=1, end_s=2, severity="high", fix="time", retest="read", status="open")
    rec["defects"] = [item, dict(item, id="b", start_s=3, end_s=4)]
    history = [dict(r, outcome="active", id="other") for r in reversed(rec["defects"])]
    assert packaging.fv1_next_fix(rec, iter(history), 1) == {"action": "HOLD", "blocked": ["a", "b"]}
