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
    subject.setdefault("source_provenance_sha256", "3"*64)
    if subject["source_provenance_sha256"] is None:
        subject["source_provenance_sha256"] = "3"*64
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
    ("subject.coverage", "excerpt"), ("subject.limitations", ["silent"]),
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

def _fv_blob(root, folder, data):
    raw = json.dumps(data, sort_keys=True).encode()
    pin = hashlib.sha256(raw).hexdigest()
    path = root / "prove/fv1" / folder / pin
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return pin


def _fv_proof(root, stamp, kind, finding=None):
    stamp.pop("proof_sha256", None)
    stamp["proof_sha256"] = _fv_blob(root, "evidence", {
        "schema": "eav.fv1-proof/1", "record": stamp, "kind": kind, "finding": finding,
        "attachments": [_fv_blob(root, "evidence", {"synthetic": kind})]})


def _fv_write(root, record, reg):
    record["closure"]["index"] = {r["review_sha256"]: r["finding_ids"] for r in reg["reviews"]}
    cuts = {r["media_sha256"] for r in reg["reviews"]}
    sources = {r["review_sha256"]: r["media_sha256"] for r in reg["reviews"]}
    for edge in reg["lineage"]:
        cuts.update([edge["parent_sha256"], edge["media_sha256"]])
    record["closure"]["classes"] = {i["id"]: packaging.fv1_classes(i, sources.get(i["review_sha256"]), cuts)
                                      for i in reg["findings"]}
    raw = json.dumps(reg, sort_keys=True).encode()
    (root / packaging.FV1_REGISTER).write_bytes(raw)
    record["closure"].update(register_sha256=hashlib.sha256(raw).hexdigest(),
                             review_sha256s=sorted(r["review_sha256"] for r in reg["reviews"]))


def install_fv1_history(root, record, repaired=False, rid="cut-test"):
    """Synthetic offline evidence only. No Drive traffic, no actual acceptance."""
    subject = record["subject"]
    cut, contract = subject["film_sha256"], subject["contract_sha256"]
    subject["source_provenance_sha256"] = _fv_blob(root, "evidence", dict(schema="eav.fv1-sources/1",
        film_sha256=cut, contract_sha256=contract,
        sources=[dict(role="plate", origin="fixture", sha256=_fv_blob(root, "evidence", {"plate": 1}))]))
    source = root / "prove/fv1/sources" / (cut + ".json")
    source.parent.mkdir(exist_ok=True)
    source.write_bytes((source.parent.parent / "evidence" / subject["source_provenance_sha256"]).read_bytes())
    record["comparison"]["baseline_sha256"] = _fv_blob(root, "evidence", {"baseline": 1})
    for key, row in record["comparison"]["attributes"].items():
        row["reference_sha256"] = _fv_blob(root, "evidence", {"reference": key})
    critic = record["panel"][0]["by"]
    closure = record["closure"] = dict(subject=subject, by=critic, inventory_complete=True, final_request_id=rid)
    rights = root / "rights/assets.json"
    title = json.loads(rights.read_text())["title"] if rights.exists() else "fixture"
    for kind in ("human_av", "listening", "compliance"):
        closure[kind] = dict(by=critic, human=True, qualified=True, complete=True,
                             subject=subject, language=record["language"], title_id=title,
                             observation="fixture only", media_sha256=cut)
        _fv_proof(root, closure[kind], kind)
    base = dict(schema="fv1-review/1", id=rid, cut_sha256=cut)
    request = dict(base, type="request", origin="mac", film="fixture", task_id="test", contract_sha256=contract, media_id="fixture")
    q = _fv_blob(root, "evidence", request)
    raw = dict(base, type="review", verdict="READY_FOR_INDEPENDENT_REVIEW", reviewer="external-chat", request_sha256=q, media_id="fixture",
               contract_sha256=contract, release_authority=False, findings=[])
    pin = _fv_blob(root, "reviews", raw)
    ack = dict(base, type="ack", origin="mac", task_id="test", status="RECEIVED", review_sha256=pin, run_id="run")
    a = _fv_blob(root, "evidence", ack)
    b = _fv_blob(root, "evidence", dict(base, type="receipt", ack_sha256=a, review_sha256=pin, run_id="run"))
    row = dict(request_id=rid, film="fixture", revision="new", kind="external", verdict=raw["verdict"], review_sha256=pin,
               request_sha256=q, ack_sha256=a, receipt_sha256=b, media_sha256=cut, contract_sha256=contract, finding_ids=[])
    reg = dict(schema=packaging.FV1_REGISTER_SCHEMA, title_id=title, task_id="test", reviews=[row], findings=[], pending=[], lineage=[])
    if repaired:
        old = _fv_blob(root, "reviews", {"observations": ["flicker"]})
        reg["reviews"].append(dict(film="fixture", revision="before", kind="local", review_sha256=old,
                                   media_sha256="d"*64, contract_sha256=contract, finding_count=1, finding_ids=["A"]))
        edge = dict(media_sha256=cut, parent_sha256="d"*64)
        _fv_proof(root, edge, "LINEAGE")
        reg["lineage"].append(edge)
        item = dict(id="A", status="CLOSED", revision="before", film="fixture", review_sha256=old,
                    priority="P0", events=[], evidence={}, severity="high", impact="flicker", cause="bad join",
                    timecode="00:00:02.125", shot="1", locator="observations/0", action="retime", owner="ws", next="archive")
        for index, state in enumerate(packaging.FV1_FLOW):
            e = dict(state=state, by=critic if index >= 5 else "fixture-writer",
                     at=f"2026-01-01T00:00:0{index}Z", detail="synthetic only")
            if index >= 2:
                e.update(media_sha256=cut)
            if index == 2:
                e.update(before_sha256="d"*64, method_sha256="1"*64)
            if index == 3:
                e.update(passed=True, both_joins=True)
            if index >= 4:
                e.update(request_id=rid, delivery_verified=True, private_verified=True)
            if index >= 5:
                e.update(independent=True, verified=True, response_sha256=pin, disposition="fixture retested")
            if index:
                _fv_proof(root, e, state, "A")
            else:
                e.update(proof_sha256=old)
            item["events"].append(e)
        reg["findings"].append(item)
    initial = dict(reg, findings=[dict(i, status="OPEN", events=i["events"][:1]) for i in reg["findings"]])
    reg["previous_register_sha256"] = _fv_blob(root, "history", initial)
    _fv_write(root, record, reg)
    return reg


def _fv_error(root, rec):
    from eav.releasegate import _Reader
    reader = _Reader(root, None)
    reader.title_id = "fixture"
    return packaging._fv1_register_check(reader, rec, rec["subject"], None)


@pytest.mark.parametrize("tamper", [
    lambda c, r, i, h: r["findings"].clear(),
    lambda c, r, i, h: r["reviews"].pop(),
    lambda c, r, i, h: r["reviews"][0].update(finding_ids=["orphan"]),
    lambda c, r, i, h: r["reviews"][0].update(receipt_sha256="c"*64),
    lambda c, r, i, h: r["pending"].append("lost ACK"),
    lambda c, r, i, h: h.pop(4),
    lambda c, r, i, h: h[3].update(both_joins=False),
    lambda c, r, i, h: h[5].update(by=" FIXTURE-writer "),
    lambda c, r, i, h: h[4].update(private_verified=False),
    lambda c, r, i, h: h[4].update(delivery_verified=False),
    lambda c, r, i, h: h[2].update(method_sha256=None),
    lambda c, r, i, h: h[2].update(before_sha256=h[2]["media_sha256"]),
    lambda c, r, i, h: h[5].update(response_sha256="0"*64),
    lambda c, r, i, h: h[-1].update(media_sha256="0"*64),
    lambda c, r, i, h: h[-1].update(at=h[0]["at"]),
    lambda c, r, i, h: h[-1].update(verified=1),
    lambda c, r, i, h: h[5].pop("disposition"),
    lambda c, r, i, h: r["reviews"][0].update(verdict="HELD"),
    lambda c, r, i, h: r.update(task_id="other"),
    lambda c, r, i, h: r.update(title_id="other"),
    lambda c, r, i, h: c["closure"]["human_av"].update(subject={}),
    lambda c, r, i, h: i.update(status="REOPENED"),
    lambda c, r, i, h: c["closure"].pop("listening"),
    lambda c, r, i, h: c["closure"]["compliance"].update(qualified=False),
    lambda c, r, i, h: c["closure"]["human_av"].update(complete=False),
    lambda c, r, i, h: c.update(language="bn-IN"),
    lambda c, r, i, h: c["closure"].update(by="fixture-writer"),
    lambda c, r, i, h: c["closure"]["human_av"].update(media_sha256="0"*64),
])
def test_fv1_unproven_correction_blocks_even_reindexed_snapshot(tmp_path, tamper):
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    assert _fv_error(tmp_path, rec) is None
    item = reg["findings"][0]
    tamper(rec, reg, item, item["events"])
    for e in item["events"][1:]:
        _fv_proof(tmp_path, e, e["state"], "A")
    _fv_write(tmp_path, rec, reg)
    assert _fv_error(tmp_path, rec)


def test_fv1_inventory_and_bytes_not_just_signed_flags(tmp_path):
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec)
    assert _fv_error(tmp_path, rec) is None
    _fv_blob(tmp_path, "reviews", {"new": "not in index"})
    assert _fv_error(tmp_path, rec)
    other = tmp_path / "other"
    install_fv1_history(other, rec)
    path = other / "prove/fv1/evidence" / rec["closure"]["listening"]["proof_sha256"]
    path.write_bytes(b"unrelated")
    assert _fv_error(other, rec)
    with pytest.raises(ValueError):
        row = reg["reviews"][0]
        raw = json.loads((tmp_path / "prove/fv1/reviews" / row["review_sha256"]).read_bytes())
        packaging.fv1_external(row, dict(raw, findings=["missed"]))


def test_fv1_reopening_requires_new_work_and_a_different_method(tmp_path):
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    item = reg["findings"][0]
    reopen = dict(item["events"][-1], state="REOPENED", at="2026-01-02T00:00:00Z")
    item["status"] = "REOPENED"
    item["events"].append(reopen)
    assert packaging.fv1_replay(item, rec["makers"]) == "REOPENED"
    item["events"].extend([dict(e, at=e["at"].replace("01-01", "01-02")) for e in item["events"][1:3]])
    item["status"] = "FIX_IMPLEMENTED"
    with pytest.raises(ValueError, match="repeated failed"):
        packaging.fv1_replay(item, rec["makers"])

def _fv_loop():
    import importlib.util
    path = Path(__file__).resolve().parents[4] / "production/audiovisual/compliance/fv1/loop.py"
    spec = importlib.util.spec_from_file_location("test_workflow", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_fv1_no_clean_pass_from_an_unrelated_review(tmp_path):
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec)
    reg["reviews"][0]["kind"] = "local"
    _fv_write(tmp_path, rec, reg)
    assert _fv_error(tmp_path, rec)
    reg["reviews"][0]["kind"] = "external"
    rec["closure"]["human_av"]["subject"] = dict(rec["subject"], version="wrong")
    _fv_proof(tmp_path, rec["closure"]["human_av"], "human_av")
    assert _fv_error(tmp_path, rec)


@pytest.mark.parametrize("field", ["method_sha256", "media_sha256", "request_id", "response_sha256"])
def test_fv1_failed_attempt_may_not_replay_prior_evidence(tmp_path, field):
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    item = reg["findings"][0]
    first = item["events"]
    new = [dict(e, at=e["at"].replace("01-01", "01-02")) for e in first]
    new[0]["state"] = "REOPENED"
    new[2]["before_sha256"] = first[2]["media_sha256"]
    for name, revised in (("method_sha256", "2"*64), ("media_sha256", "6"*64),
                          ("request_id", "cut-new"), ("response_sha256", "9"*64)):
        if field != name:
            for entry in new[1:]:
                if name in entry:
                    entry[name] = revised
    first.extend(new)
    with pytest.raises(ValueError):
        packaging.fv1_replay(item, rec["makers"])


def test_fv1_new_response_joins_inventory_and_never_completes_a_repair(tmp_path):
    import datetime as dt
    loop = _fv_loop()
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    row = reg["reviews"][0]
    review = json.loads((tmp_path / "prove/fv1/reviews" / row["review_sha256"]).read_text())
    request = json.loads((tmp_path / "prove/fv1/evidence" / row["request_sha256"]).read_text())
    review.update(id="cut-next", verdict="REVISE", findings=[dict(timecode="01:23", consequence="lost word")])
    request.update(revision="next", id="cut-next", film="second")
    now = dt.datetime.now(dt.timezone.utc)
    loop.ingest(reg, review, "5"*64, request, now)
    assert loop.queue(reg)["second"]["id"] == "cut-next/1"
    assert reg["findings"][-1]["status"] == "OPEN"
    before = reg["findings"][-1].copy()
    with pytest.raises(ValueError):
        loop.append(reg["findings"][-1], dict(before["events"][0], state="CLOSED"), [], "done")
    assert before == reg["findings"][-1]
    path = tmp_path / "private.json"
    loop.save(path, None, reg)
    with pytest.raises(ValueError, match="stale"):
        loop.save(path, None, {})
    assert json.loads(path.read_bytes()) == reg


def test_fv1_staging_requires_a_new_verified_revision_and_never_delivers(tmp_path, monkeypatch):
    loop = _fv_loop()
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    media = tmp_path / "subject"
    media.write_bytes(b"new fixture bytes")
    cut = loop.sha(media)
    item = reg["findings"][0]
    item.update(status="REGRESSION_PASSED", events=item["events"][:4])
    item["events"][2]["media_sha256"] = item["events"][3]["media_sha256"] = cut
    state = tmp_path / "state"
    state.mkdir()
    (state / "state.json").write_text(json.dumps(dict(routing=True, requests={}, receipts={})))
    reg["active"] = {"fixture": dict(media_sha256=rec["subject"]["film_sha256"], av_sha256="2"*64,
                                    contract_sha256=rec["subject"]["contract_sha256"])}
    flags = ("private_owner_only", "verified_upload", "technical_pass", "timing_preserved", "captions_checked",
             "audio_preserved", "integrity_pass", "material_change")
    proof = dict(dict.fromkeys(flags, True), media_sha256=cut, previous_sha256=rec["subject"]["film_sha256"],
                 contract_sha256=rec["subject"]["contract_sha256"], ids=["A"], film="fixture", revision="newer",
                 av_sha256="1"*64, previous_av_sha256="2"*64, upload_receipt_sha256="4"*64,
                 media_id="private", format="test")
    proof.update(coverage="opening only", limitations="partial", source_provenance_sha256=_fv_blob(
        tmp_path, "evidence", dict(schema="eav.fv1-sources/1", film_sha256=cut, contract_sha256=proof["contract_sha256"],
            sources=[dict(role="video", origin="synthetic", sha256=_fv_blob(tmp_path, "evidence", {"sample": 1}))])))
    admission = tmp_path / "prove/fv1/evidence/admission"
    calls = []
    def fake(root, helper, run, cmd, *args):
        calls.append(cmd)
        req = state / "REQUEST-unique.txt"
        req.write_text(json.dumps(dict(proof, id="unique", type="request", schema="fv1-review/1",
                                      origin="mac", task_id="test", cut_sha256=cut, run_id=run)))
        return dict(status="STAGED_LOCAL", file=dict(id="unique", sha256=loop.sha(req)))
    monkeypatch.setattr(loop, "wire", fake)
    monkeypatch.setattr(loop, "av_pin", lambda file: "1"*64)
    def stage(**override):
        admission.write_text(json.dumps(dict(proof, **override)))
        return loop.stage(reg, tmp_path, "test", "run", admission, media, loop.sha(admission))
    for change in [dict(coverage=""), dict(limitations=""), dict(source_provenance_sha256="bad"),
                   dict(private_owner_only=False), dict(audio_preserved=1), dict(technical_pass=False),
                   dict(revision="new"), dict(av_sha256="2"*64), dict(av_sha256="3"*64), dict(film="other"), dict(ids=[])]:
        with pytest.raises(ValueError):
            stage(**change)
    reg["reviews"][0]["av_sha256"] = "7"*64
    with pytest.raises(ValueError, match="fingerprint conflicts"):
        stage()
    reg["reviews"][0]["av_sha256"] = "2"*64
    assert not calls
    assert packaging._fv_digest(stage())
    with pytest.raises(ValueError, match="one pending"):
        stage()
    assert calls == ["request"]
    reg["pending"] = []
    with pytest.raises(ValueError, match="forked cut"):
        stage(revision="fork")
    assert calls == ["request"]
    assert item["status"] == "REGRESSION_PASSED"


def _fv_exchange_records(tmp_path, row):
    rid = row["request_id"]
    box, state = tmp_path / "input", tmp_path / "state"
    box.mkdir()
    state.mkdir()
    for kind, folder, source in (("review", box, "reviews"), ("ack", state, "evidence"),
                                 ("receipt", box, "evidence"), ("request", state, "evidence")):
        file = tmp_path / "prove/fv1" / source / row[kind + "_sha256"]
        (folder / (kind.upper() + "-" + rid + ".txt")).write_bytes(file.read_bytes())
    req = dict(sha256=row["request_sha256"], cut=row["media_sha256"], media="fixture", film="fixture",
               contract=row["contract_sha256"])
    data = dict(routing=True, requests={rid: req}, receipts={rid: row["receipt_sha256"]},
                acks={rid: dict(review_sha256=row["review_sha256"], sha256=row["ack_sha256"])})
    return state, box, data


@pytest.mark.parametrize("case", ["positive", "prior", "unknown", "changed", "swap", "link", "bad-call",
                                  "lost-ack", "wrong-task", "contract", "receipt", "pin", "request", "receipt-bytes"])
def test_fv1_bind_reviewed_media_preserves_history(tmp_path, monkeypatch, case):
    from copy import deepcopy
    loop = _fv_loop()
    media = tmp_path / "review.mp4"
    media.write_bytes(b"synthetic reviewed export")
    rec, _ = fv1_fixture()
    rec["subject"]["film_sha256"] = loop.sha(media)
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    row, *_ = reg["reviews"]
    rid = row["request_id"]
    state, box, data = _fv_exchange_records(tmp_path, row)
    active = {"media_sha256": row["media_sha256"], "contract_sha256": row["contract_sha256"]}
    reg["active"] = {"fixture": active}
    monkeypatch.setattr(loop, "wire", lambda *_: pytest.fail("no outbound side effects"))
    def fingerprint(src):
        if case == "swap":
            src.write_bytes(b"changed during probe")
        return "6"*64
    monkeypatch.setattr(loop, "av_pin", fingerprint)
    if case == "prior":
        active["media_sha256"] = "5"*64
    elif case == "changed":
        media.write_bytes(b"not the same")
    elif case == "link":
        alias = tmp_path / "alias"
        alias.symlink_to(media)
        media = alias
    elif case == "unknown":
        rid = "other"
    elif case == "contract":
        active["contract_sha256"] = "5"*64
    elif case == "receipt":
        data["receipts"].clear()
    elif case == "wrong-task":
        reg["task_id"] = "other"
    elif case == "pin":
        active["av_sha256"] = "5"*64
    elif case == "request":
        data["requests"].clear()
    elif case == "lost-ack":
        data["acks"].clear()
    elif case == "receipt-bytes":
        (box / f"RECEIPT-{rid}.txt").write_text("{}")
    (state / "state.json").write_text(json.dumps(data))
    baseline = deepcopy(reg)
    path = tmp_path / "active.json"
    loop.save(path, None, reg)
    original = loop.sha(path)
    argv = ["loop.py", "--register", str(path), "--exchange", str(tmp_path), "--helper-sha", "0"*64,
            "--run", "test", "--bind-reviewed", rid, "--media", str(media)]
    if case == "bad-call":
        argv.append("--advance")
    monkeypatch.setattr(loop.sys, "argv", argv)
    if case not in ("positive", "prior"):
        with pytest.raises(ValueError):
            loop.main()
        assert loop.sha(path) == original
        return
    loop.main()
    actual = loop.read(path)
    packaging.fv1_successor(baseline, actual)
    assert actual["previous_register_sha256"] == original
    assert actual["reviews"][0]["av_sha256"] == "6"*64
    assert actual["findings"] == baseline["findings"]
    assert actual["active"]["fixture"].get("av_sha256") == ("6"*64 if case == "positive" else None)
    after = loop.sha(path)
    loop.main()
    assert loop.sha(path) == after


def test_fv1_exchange_stale_dropped_ack_and_idempotent_consumption(tmp_path, monkeypatch):
    import datetime as dt
    loop = _fv_loop()
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec)
    row = reg["reviews"][0]
    rid = row["request_id"]
    state, box, data = _fv_exchange_records(tmp_path, row)
    req = data["requests"][rid]
    def check(delta=0):
        (state / "state.json").write_text(json.dumps(data))
        now = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=delta)
        return loop.reconcile(reg, tmp_path, "test", "run", now)
    assert not check()
    assert not check() and len(reg["reviews"]) == 1
    trial = install_fv1_history(tmp_path, rec, repaired=True)
    fixed = trial["findings"][0]
    fixed.update(status="REGRESSION_PASSED", events=fixed["events"][:4])
    reg["findings"] = [fixed]
    reg["reviews"].append(trial["reviews"][1])
    reg["active"] = {}
    reg["staged"] = {rid: dict(ids=["A"], request_sha256=row["request_sha256"],
                               media_sha256=row["media_sha256"], contract_sha256=row["contract_sha256"],
                               av_sha256="1"*64)}
    assert not check() and fixed["status"] == "RESUBMITTED"
    assert not check() and len(fixed["events"]) == 5
    assert not loop.queue(reg)
    reg.pop("staged")
    data["receipts"].clear()
    assert check(30)[0]["stale"]
    assert loop.advance(reg, tmp_path, "test", "run") == "INSPECT_STALE"
    assert not check()[0]["stale"]
    calls = []
    def mock_helper(root, pin, run, action, *args):
        calls.append(action)
        return {"status": "SEEN" if action == "receipt" else "STAGED_LOCAL"}
    monkeypatch.setattr(loop, "wire", mock_helper)
    assert loop.advance(reg, tmp_path, "test", "run") == "RECONCILE_RECEIPT"
    data["acks"].clear()
    with pytest.raises(ValueError, match="receipt before"):
        check()
    (box / ("RECEIPT-" + rid + ".txt")).unlink()
    reg["active"] = {"fixture": row}
    assert check()[0]["issue"].startswith("stage ACK")
    assert loop.advance(reg, tmp_path, "test", "run") == "VERIFY_ACK_DELIVERY"
    assert calls == ["receipt", "ack"]
    (box / ("REVIEW-" + rid + ".txt")).write_text("{}")
    with pytest.raises(ValueError, match="review changed"):
        check()


# FV1R-01..13. These are private synthetic records. No account calls, media approval or spending.
def _fv_private_proof(root, monkeypatch, *, basis="FIRST_JOB", old=False, job="proof-a", pin=True, **change):
    """Synthetic integration-owner digest. No private decisions are bundled with the skill."""
    from eav import record
    loop = _fv_loop()
    payload = dict(kind="edit", spec=dict(job_id=job, items=[dict(key="pilot")]),
                   route="notebook", chunk=None, replace=None, redo=None)
    req = root / (job + ".json")
    req.write_text(json.dumps(payload))
    if not (root / "record.json").exists():
        rec = record.Record.create(root, "fixture", {})
        rec.data.update(created_at="2000-01-01T00:00:00Z", events=[dict(stage="init", result="ok")])
        (root / "record.json").write_text(json.dumps(rec.data))
    flags = ["--action", "build", "--payload", str(req), "--root", str(root)]
    if old:
        (root / "prove").mkdir(exist_ok=True)
        (root / "prove/versions.json").write_text(json.dumps(dict(versions=[
            dict(by="visual author", registered_at="2000-01-02T00:00:00Z", version="v1", film_sha256="a"*64)])))
    preview = loop.dispatch_command(flags)
    assert preview["authorized"] is False and preview["expansion"] is False
    path = root / preview.pop("destination")
    decision = dict(preview, schema="eav.fv1-dispatch/1", independent=True, by="integration review",
                    authorized=True, producer="producer", basis=basis, issued_at="2000-01-03T00:00:00Z",
                    expires_at="2200-01-01T00:00:00Z")
    if basis == "PRE_FV1":
        decision.update(open_jobs=[job], in_production_before="2000-01-02T23:00:00Z")
    decision.update(change)
    _fv_proof(root, decision, "DISPATCH")
    issued = root / (job + "-issued.json")
    issued.write_text(json.dumps(decision))
    anchors = {(decision["by"], decision["proof_sha256"])} if pin else set()
    monkeypatch.setattr(packaging, "_FV_INITIAL_PINS", frozenset(anchors))
    return loop, payload, flags + ["--authority", str(issued), "--proof-pin", loop.sha(issued)], path


@pytest.mark.parametrize("basis,old", [("FIRST_JOB", False), ("PRE_FV1", False), ("PRE_FV1", True)])
def test_fv1_initial_only_import_and_consume(tmp_path, monkeypatch, basis, old):
    import concurrent.futures
    loop, payload, flags, dest = _fv_private_proof(tmp_path, monkeypatch, basis=basis, old=old)
    result = loop.dispatch_command(flags)
    assert result["installed_sha256"] == loop.sha(dest)
    for action in ("provider", "stage", "section_s_start", "resume", "scene", "assemble"):
        with pytest.raises(ValueError, match="HOLD"):
            packaging.fv1_dispatch(tmp_path, action, payload)
    with pytest.raises(ValueError):
        packaging.fv1_dispatch(tmp_path, "build", dict(payload, route="other"))
    assert not (tmp_path / "prove/fv1/consumed").exists()

    def build(_):
        try:
            return packaging.fv1_dispatch(tmp_path, "build", payload)
        except ValueError as exc:
            assert "consumed" in str(exc)
            return "held"

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(build, range(2))) == ["PRIVATE_PROOF", "held"]
    assert not (tmp_path / packaging.FV1_REGISTER).exists()


@pytest.mark.parametrize("change", [
    {"pin": False}, {"by": "pIpeline"}, {"by": "P r o d u c e r"}, {"by": "visual author"},
    {"independent": 1}, {"authorized": 1}, {"expansion": True}, {"attempts": True}, {"attempts": 2},
    {"scope": "EXPANSION"}, {"basis": "FIRST_JOB"}, {"basis": "CURRENT"}, {"open_jobs": ["other"]},
    {"open_jobs": ["proof-a", "another"]}, {"issued_at": "2200-01-01T00:00:00Z"},
    {"expires_at": "2001-01-01T00:00:00Z"}, {"issued_at": "2000-01-03"},
    {"in_production_before": "2000-01-02T00:00:00Z"}, {"in_production_before": "2201-01-02T00:00:00Z"},
    {"title_id": "sibling"}, {"project": "other"}, {"action": "resume"}, {"action_sha256": "0"*64},
    {"state": {}}, {"approval": True}, {"proof_media_sha256": "f"*64},
])
def test_fv1_private_proof_reject_invalid_admission(tmp_path, monkeypatch, change):
    loop, payload, flags, dest = _fv_private_proof(tmp_path, monkeypatch, old=True,
                                                 **{"basis": "PRE_FV1", **change})
    with pytest.raises(ValueError):
        loop.dispatch_command(flags)
    assert not dest.exists()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(Path(flags[-3]).read_bytes())
    with pytest.raises(ValueError, match="HOLD"):
        packaging.fv1_dispatch(tmp_path, "build", payload)
    assert not (tmp_path / "prove/fv1/consumed").exists()


@pytest.mark.parametrize("name", ["record.json", "prove/contract-v2.json", "rights/assets.json",
                                  "prove/versions.json", "prove/fv1/register.json", "prove/fv1/history",
                                  "anchor", "symlink"])
def test_fv1_private_proof_revalidates_new_state(tmp_path, monkeypatch, name):
    loop, payload, flags, dest = _fv_private_proof(tmp_path, monkeypatch, basis="PRE_FV1", old=True)
    loop.dispatch_command(flags)
    if name == "anchor":
        monkeypatch.setattr(packaging, "_FV_INITIAL_PINS", frozenset())
    elif name == "symlink":
        dest.unlink()
        dest.symlink_to(Path(flags[-3]))
    elif name.endswith("history"):
        (tmp_path / name).mkdir()
    else:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            path.write_bytes(path.read_bytes() + b"\n")
        else:
            path.write_bytes(b"{}")
    with pytest.raises(ValueError, match="HOLD"):
        packaging.fv1_dispatch(tmp_path, "build", payload)
    assert not (tmp_path / "prove/fv1/consumed").exists()


def test_fv1_private_proof_no_second_first_job(tmp_path, monkeypatch):
    for job in ("proof-a", "proof-b"):
        loop, payload, flags, dest = _fv_private_proof(tmp_path, monkeypatch, job=job)
        loop.dispatch_command(flags)
        if job == "proof-a":
            assert packaging.fv1_dispatch(tmp_path, "build", payload) == "PRIVATE_PROOF"
        else:
            with pytest.raises(ValueError, match="consumed"):
                packaging.fv1_dispatch(tmp_path, "build", payload)


@pytest.mark.parametrize("change", [
    {"spec": {"job_id": "foo", "scenes": ["one"]}}, {"spec": {"job_id": "foo", "film_wide": True}},
    {"spec": {}}, {"spec": {"job_id": "../file"}}, {"replace": {}}, {"redo": {"k": 0}},
    {"chunk": 0}, {"kind": "assemble"}, {"title_child": "other"},
])
def test_fv1_private_proof_no_redirect_or_wide(tmp_path, monkeypatch, change):
    loop, payload, flags, dest = _fv_private_proof(tmp_path, monkeypatch)
    Path(flags[3]).write_text(json.dumps(dict(payload, **change)))
    with pytest.raises(ValueError):
        loop.dispatch_command(flags[:6])
    assert not dest.exists()


def test_fv1_first_proof_no_restart_after_work(tmp_path, monkeypatch):
    loop, _, _, _ = _fv_private_proof(tmp_path, monkeypatch)
    record = tmp_path / "record.json"
    data = json.loads(record.read_bytes())
    data["events"].append(dict(stage="job", result="built"))
    record.write_text(json.dumps(data))
    loop, _, flags, dest = _fv_private_proof(tmp_path, monkeypatch, job="other")
    with pytest.raises(ValueError, match="first job"):
        loop.dispatch_command(flags)
    assert not dest.exists()


def test_fv1_first_job_real_builder_stops_before_budget(tmp_path, monkeypatch):
    from eav import record, colab_jobs
    loop, payload, flags, dest = _fv_private_proof(tmp_path, monkeypatch)
    rec = record.Record.load(tmp_path)

    class ReachedPlanner(Exception):
        pass

    def sentinel(*a, **k):
        raise ReachedPlanner

    monkeypatch.setattr(colab_jobs, "_plan", sentinel)

    def build():
        return colab_jobs.build_job("edit", rec, payload["spec"], None, {}, tmp_path / "jobs",
                                    route=payload["route"])

    with pytest.raises(ValueError, match="HOLD"):
        build()
    loop.dispatch_command(flags)
    with pytest.raises(ReachedPlanner):
        build()
    with pytest.raises(ValueError, match="consumed"):
        build()
    assert not (tmp_path / "jobs").exists()


def test_fv1_first_build_cannot_displace_history_or_owner(tmp_path, monkeypatch):
    _, payload, _, _ = _fv_private_proof(tmp_path, monkeypatch)
    rights = tmp_path / "rights/assets.json"
    rights.parent.mkdir()
    rights.write_text(json.dumps(dict(title="fixture", producer="Integration Review")))
    loop, _, flags, _ = _fv_private_proof(tmp_path, monkeypatch, job="renamed")
    with pytest.raises(ValueError, match="maker"):
        loop.dispatch_command(flags)
    rights.unlink()
    (tmp_path / packaging.FV1_REGISTER).write_text("{}")
    with pytest.raises(ValueError, match="review history"):
        loop.dispatch_command(flags[:6])


def _fv_authority(root, monkeypatch, record, contract, action="build", payload=None, **fields):
    from eav import prove
    subject = record["subject"]
    entry = dict(film_sha256=subject["film_sha256"], contract_sha256=subject["contract_sha256"],
                 version=subject["version"], duration_s=6, by="fixture-writer")
    monkeypatch.setattr(prove, "governing", lambda root: contract)
    monkeypatch.setattr(prove, "versions", lambda root: [entry])
    rights = root / "rights/assets.json"
    rights.parent.mkdir(exist_ok=True)
    rights.write_text(json.dumps(dict(title="fixture", producer="fixture-producer")))
    data = json.dumps(record).encode()
    (root / packaging.fv1_path(subject)).write_bytes(data)
    digest = packaging.fv1_action_sha256(action, payload or {})
    admission = dict(schema="eav.fv1-dispatch/1", action=action, action_sha256=digest, title_id="fixture",
                     scope="EXPANSION", expansion=True, subject=subject, authorized=True, independent=True,
                     by=record["critic"], proof_media_sha256=entry["film_sha256"],
                     contract_sha256=entry["contract_sha256"], review_sha256=hashlib.sha256(data).hexdigest())
    admission.update(fields)
    _fv_proof(root, admission, "DISPATCH")
    path = root / "prove/fv1/dispatch" / (digest + ".json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(admission))


@pytest.mark.parametrize("attack", ["no_authority", "held", "revise", "stale_proof", "contract", "alias",
                                    "no_retest", "unrelated_job", "authority_flag", "unknown_scope"])
def test_fv1r01_dispatch_fails_closed(tmp_path, monkeypatch, attack):
    rec, con = fv1_fixture()
    install_fv1_history(tmp_path, rec, repaired=True)
    overrides = dict(stale_proof=dict(proof_media_sha256="b"*64), contract=dict(contract_sha256="e"*64),
                     alias=dict(by="fixture writer"), authority_flag=dict(authorized=1), unknown_scope=dict(scope="draft"))
    if attack == "held":
        rec["qualified_listening"] = False
    if attack == "revise":
        rec["comparison"]["no_regression"] = False
    if attack == "no_retest":
        rec["closure"]["final_request_id"] = "unknown"
    if attack != "no_authority":
        _fv_authority(tmp_path, monkeypatch, rec, con, **overrides.get(attack, {}))
    with pytest.raises(ValueError, match="FV-1 HOLD"):
        packaging.fv1_dispatch(tmp_path, "build", {"job": 2} if attack == "unrelated_job" else {})


def test_fv1r01_expansion_and_exact_correction_are_different(tmp_path, monkeypatch):
    rec, con = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    _fv_authority(tmp_path, monkeypatch, rec, con)
    assert packaging.fv1_dispatch(tmp_path, "build", {}) == "EXPANSION"
    item = reg["findings"][0]
    item.update(events=item["events"][:1], status="OPEN")
    _fv_write(tmp_path, rec, reg)
    rec["comparison"]["no_regression"] = False
    fields, payload = _fv_correction(tmp_path, rec)
    _fv_authority(tmp_path, monkeypatch, rec, con, payload=payload, **fields)
    assert packaging.fv1_dispatch(tmp_path, "build", payload) == "BOUNDED_CORRECTION"
    for override in (dict(attempts=2), dict(expansion=True), dict(finding_ids=["absent"]), dict(attempts=True)):
        _fv_authority(tmp_path, monkeypatch, rec, con, payload=payload, **{**fields, **override})
        with pytest.raises(ValueError):
            packaging.fv1_dispatch(tmp_path, "build", payload)


def _fv_correction(root, rec):
    path = root / packaging.FV1_REGISTER
    reg = json.loads(path.read_bytes())
    rec["comparison"]["no_regression"] = False
    item = reg["findings"][0]
    item.update(events=item["events"][:1], status="OPEN", scene="f01s008")
    _fv_write(root, rec, reg)
    fields = dict(scope="BOUNDED_CORRECTION", attempts=1, expansion=False, finding_ids=["A"],
                  limits=dict(kind="stills", key="f01s008-1", candidates=1),
                  register_sha256=rec["closure"]["register_sha256"])
    payload = dict(kind="stills", spec=dict(scene="f01s008",
                   items=[dict(key="f01s008-1", shot=1, candidates=1, seed=3)]))
    return fields, payload


@pytest.mark.parametrize("attack", ["wide", "scene", "other", "multi", "batch", "depth", "sfx", "limit",
                                    "free", "bool", "duplicate", "child", "assemble", "chunk", "resume"])
def test_fv1_held_build_scope_fails_before_claim(tmp_path, monkeypatch, attack):
    rec, con = fv1_fixture()
    install_fv1_history(tmp_path, rec, repaired=True)
    fields, payload = _fv_correction(tmp_path, rec)
    spec = payload["spec"]
    row = spec["items"][0]
    action = attack if attack in ("assemble", "resume") else "build"
    if attack == "wide":
        payload["kind"] = fields["limits"]["kind"] = "film_clips"
        spec["scenes"] = ["f01s008", "f01s009"]
    if attack == "other":
        row.update(shot=2, key="f01s008-2")
        fields["limits"]["key"] = row["key"]
    if attack == "scene":
        spec["scene"] = "f01s009"
        row["key"] = fields["limits"]["key"] = "f01s009-1"
    if attack == "multi":
        spec["items"].append(dict(row))
    if attack == "batch":
        row["candidates"] = 2
    if attack == "depth":
        spec["depth_stills"] = ["other.png"]
    if attack == "sfx":
        spec["sfx"] = ["extra"]
    if attack == "limit":
        fields["limits"]["candidates"] = 2
    if attack == "free":
        fields["limits"] = "only this one"
    if attack == "bool":
        fields["limits"]["candidates"] = True
    if attack == "duplicate":
        fields["finding_ids"].append("A")
    if attack == "chunk":
        payload["chunk"] = {}
    root = tmp_path / "chapter" if attack == "child" else tmp_path
    _fv_authority(tmp_path, monkeypatch, rec, con, action=action, payload=payload, **fields)
    with pytest.raises(ValueError, match="FV-1 HOLD"):
        packaging.fv1_dispatch(root, action, payload)
    assert not (tmp_path / "prove/fv1/consumed").exists()


def test_fv1_single_atomic_claim_even_with_new_authorities(tmp_path, monkeypatch):
    import concurrent.futures
    rec, con = fv1_fixture()
    install_fv1_history(tmp_path, rec, repaired=True)
    fields, payload = _fv_correction(tmp_path, rec)
    _fv_authority(tmp_path, monkeypatch, rec, con, payload=payload, **fields)

    def try_once(_):
        try:
            return packaging.fv1_dispatch(tmp_path, "build", payload)
        except ValueError as exc:
            assert "consumed" in str(exc)
            return "HELD"

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(try_once, range(3))) == ["BOUNDED_CORRECTION", "HELD", "HELD"]
    for seed in (4, 5, 6):
        payload["spec"]["items"][0]["seed"] = seed
        _fv_authority(tmp_path, monkeypatch, rec, con, payload=payload, **fields)
        assert try_once(seed) == "HELD"
    assert len(list((tmp_path / "prove/fv1/consumed").iterdir())) == 1


@pytest.mark.parametrize("marker", ["versions", "broken-marker", "broken-root"])
def test_fv1_off_tree_legacy_export_still_needs_authority(tmp_path, marker):
    # An existing registered film in private staging may predate the FV-1 directory.
    proof = tmp_path / "prove"
    if marker == "broken-root":
        proof.symlink_to(tmp_path / "missing", target_is_directory=True)
    else:
        proof.mkdir()
        if marker == "versions":
            (proof / "versions.json").write_text(json.dumps({"versions": [{"version": 1}]}))
        else:
            (proof / "versions.json").symlink_to(tmp_path / "missing")
    child = tmp_path / "chapters/1"
    child.mkdir(parents=True)
    for location in (tmp_path, child):
        with pytest.raises(ValueError, match="FV-1 HOLD"):
            packaging.fv1_dispatch(location, "build", {"kind": "edit", "spec": {}})
    assert not (proof / "fv1").exists()


def test_fv1_nested_title_inherits_and_cannot_reroute(tmp_path):
    root = tmp_path / "production/audiovisual/film"
    sub = root / "chapters/1"
    sub.mkdir(parents=True)
    outside = tmp_path / "other"
    outside.mkdir()
    (sub / "link").symlink_to(outside)
    for p in (root, sub, sub / "link"):
        with pytest.raises(ValueError, match="FV-1 HOLD"):
            packaging.fv1_dispatch(p, "build", {})
    assert packaging.fv1_dispatch(outside, "build", {}) is None


def test_fv1_selected_input_digest_portable(tmp_path):
    def on(mount, content):
        mount.mkdir(exist_ok=True)
        (mount / "f01s008-1.png").write_bytes(content)
        return dict(kind="film_clips", spec=dict(art_dir=str(mount), depth_stills=["f01s008-1.png"]))
    first = on(tmp_path / "one", b"fixture")
    second = on(tmp_path / "two", b"fixture")
    key = packaging.fv1_action_sha256("build", first)
    assert packaging.fv1_action_sha256("build", second) == key
    assert str(tmp_path) not in json.dumps(packaging.fv1_action_payload("build", first))
    on(tmp_path / "one", b"changed")
    assert packaging.fv1_action_sha256("build", first) != key


@pytest.mark.parametrize("proxy", ["private relay", "INTAKE", "External-\u200bChat", "ｅｘｔｅｒｎａｌ.chat"])
def test_fv1_pipeline_cannot_verify_or_close(tmp_path, proxy):
    from copy import deepcopy
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    for step in (-1, -2):
        item = deepcopy(reg["findings"][0])
        item["events"][step]["by"] = proxy
        with pytest.raises(ValueError):
            packaging.fv1_replay(item, rec["makers"])
    assert not packaging._fv_signer(proxy)


def test_fv1_transcription_exact_and_independent():
    lines = [f"{i}. observation {i}" for i in range(1, 6)]
    data = "\n".join(lines).encode()
    for by, rows in [("Editor", lines), ("private relay", lines), ("Second", lines[:1]),
                     ("Second", lines[::-1]), ("Second", lines + ["extra"])]:
        with pytest.raises(ValueError):
            packaging._fv1_transcription(data, dict(by=by, findings=rows), ["editor"])
    packaging._fv1_transcription(data, dict(by="Second", findings=lines), ["editor"])


def test_fv1_fork_is_not_a_linear_retest():
    edges = [dict(media_sha256=x*64, parent_sha256="d"*64, proof_sha256="c"*64) for x in "ab"]
    with pytest.raises(ValueError, match="share a parent"):
        packaging._fv1_parents(dict(lineage=edges))


def test_fv1_private_outputs_refused_in_checkout(tmp_path):
    import importlib.util
    repo = Path(__file__).resolve().parents[4]
    spec = importlib.util.spec_from_file_location("held_viewer", repo / "production/audiovisual/compliance/fv1/player.py")
    player = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(player)
    box = tmp_path / "public"
    box.mkdir(mode=0o700)
    (box / ".git").mkdir()
    media = tmp_path / "in.mp4"
    media.write_bytes(b"inert")
    with pytest.raises(ValueError, match="repository"):
        player.build(media, "a"*64, "", "", "", "", box / "page.html")
    with pytest.raises(ValueError, match="repository"):
        _fv_loop().save(box / "active.json", None, {})
    assert not (box / "active.json").exists() and not (box / "page.html").exists()
    assert not (box / "active.lock").exists()


def _fv_packet(root, monkeypatch):
    from eav import prove
    loop = _fv_loop()
    rec, con = fv1_fixture()
    reg = install_fv1_history(root, rec, repaired=True)
    monkeypatch.setattr(prove, "governing", lambda folder: con)
    (root / "rights").mkdir()
    (root / "rights/assets.json").write_text(json.dumps(dict(title="fixture", producer="fixture-producer")))
    item = reg["findings"][0]
    reviewer = item["events"][-1]["by"]
    item.update(status="RESUBMITTED", events=item["events"][:-2])
    path = root / packaging.FV1_REGISTER
    path.parent.chmod(0o700)
    _fv_write(root, rec, reg)
    packet = dict(schema="eav.fv1-evidence-batch/1", by=reviewer, register_sha256=loop.sha(path),
                  contract_sha256=rec["subject"]["contract_sha256"], task_id="test", title_id="fixture", records=[])
    return loop, rec, reg, packet, path


def _fv_run_packet(loop, root, packet):
    inbox = root / "batch.json"
    inbox.write_bytes(json.dumps(packet).encode())
    return loop.evidence_command(["--root", str(root), "--packet", str(inbox), "--proof-pin", loop.sha(inbox)])


def _fv_packet_event(root, packet, row):
    _fv_proof(root, row, row["state"], "A")
    packet["records"].append(dict(kind=row["state"], record=row, finding="A", next="Check next cut."))


def _fv_packet_finish(root, packet, reg):
    row = reg["reviews"][0]
    for step in ("INDEPENDENTLY_VERIFIED", "CLOSED"):
        ev = dict(state=step, request_id=row["request_id"], media_sha256=row["media_sha256"],
                  response_sha256=row["review_sha256"], by=packet["by"], independent=True, verified=True,
                  disposition="Synthetic interval checked", detail="Synthetic return only",
                  at="2026-01-02T00:00:0" + str(len(packet["records"])) + "Z")
        _fv_packet_event(root, packet, ev)


@pytest.mark.parametrize("bad", ["receipt", "maker", "response", "relay", "prior", "task", "contract",
                                 "evidence", "held", "cut", "verification", "skip", "pending"])
def test_fv1_bad_return_writes_nothing(tmp_path, monkeypatch, bad):
    loop, rec, reg, packet, path = _fv_packet(tmp_path, monkeypatch)
    if bad == "held":
        reg["reviews"][0]["verdict"] = "REVISE"
    if bad == "pending":
        reg["pending"] = ["unmatched"]
    _fv_write(tmp_path, rec, reg)
    packet["register_sha256"] = loop.sha(path)
    if bad == "maker":
        packet["by"] = "fixture writer"
    if bad == "relay":
        packet["by"] = "Private Relay"
    _fv_packet_finish(tmp_path, packet, reg)
    row = packet["records"][0]["record"]
    if bad == "response":
        row["response_sha256"] = "0"*64
    if bad == "receipt":
        row["state"] = packet["records"][0]["kind"] = "RESUBMITTED"
    if bad == "cut":
        row["media_sha256"] = "b"*64
    if bad == "verification":
        row["verified"] = False
    if bad == "prior":
        packet["register_sha256"] = "a"*64
    if bad == "task":
        packet["task_id"] = "other"
    if bad == "contract":
        packet["contract_sha256"] = "c"*64
    _fv_proof(tmp_path, row, row["state"], "A")
    if bad == "evidence":
        (path.parent / "evidence" / row["proof_sha256"]).unlink()
    if bad == "skip":
        packet["records"].pop(0)
    previous = loop.sha(path)
    with pytest.raises(ValueError):
        _fv_run_packet(loop, tmp_path, packet)
    assert loop.sha(path) == previous and not (path.parent / "history" / previous).exists()


def test_fv1_real_writer_requires_explicit_disposition_and_retest(tmp_path, monkeypatch):
    loop, rec, reg, packet, path = _fv_packet(tmp_path, monkeypatch)
    _fv_packet_finish(tmp_path, packet, reg)
    result = _fv_run_packet(loop, tmp_path, packet)
    assert result["register_sha256"] == loop.sha(path)
    assert result["worksheet"]["classes"]["A"]["a"*64] == "FIXED"
    rec["closure"].update(result["worksheet"], register_sha256=loop.sha(path))
    assert _fv_error(tmp_path, rec) is None
    with pytest.raises(ValueError, match="stale"):
        _fv_run_packet(loop, tmp_path, packet)
    edge = dict(parent_sha256="a"*64, media_sha256="9"*64)
    _fv_proof(tmp_path, edge, "LINEAGE")
    packet.update(register_sha256=loop.sha(path), records=[dict(kind="LINEAGE", record=edge)])
    _fv_packet_event(tmp_path, packet, dict(state="RETEST", by="maker-2", at="2026-01-03T00:00:00Z",
                                           detail="Confirm carry-forward", media_sha256="9"*64, before_sha256="a"*64))
    result = _fv_run_packet(loop, tmp_path, packet)
    assert result["worksheet"]["classes"]["A"]["a"*64] == "FIXED"
    assert result["worksheet"]["classes"]["A"]["9"*64] == "UNTESTED"
    reg = json.loads(path.read_bytes())
    assert reg["lineage"][-1] == edge and reg["findings"][0]["status"] == "RETEST"
    rec["closure"].update(result["worksheet"], register_sha256=loop.sha(path))
    assert _fv_error(tmp_path, rec)
    fork = dict(parent_sha256="a"*64, media_sha256="b"*64)
    _fv_proof(tmp_path, fork, "LINEAGE")
    packet.update(register_sha256=loop.sha(path), records=[dict(kind="LINEAGE", record=fork)])
    with pytest.raises(ValueError, match="share a parent"):
        _fv_run_packet(loop, tmp_path, packet)


def test_fv1_no_defect_import_requires_existing_source(tmp_path, monkeypatch):
    loop, rec, reg, packet, path = _fv_packet(tmp_path, monkeypatch)
    item = reg["findings"][0]
    item.update(status="OPEN", events=item["events"][:1])
    _fv_write(tmp_path, rec, reg)
    packet["register_sha256"] = loop.sha(path)
    _fv_packet_finish(tmp_path, packet, reg)
    op = packet["records"][0]
    op["kind"] = "NO_DEFECT"
    row = op["record"]
    row.update(state=op["kind"], reviewed_source_sha256="f"*64)
    _fv_proof(tmp_path, row, op["kind"], "A")
    with pytest.raises(ValueError, match="NO_DEFECT"):
        _fv_run_packet(loop, tmp_path, packet)
    row["reviewed_source_sha256"] = item["review_sha256"]
    _fv_proof(tmp_path, row, op["kind"], "A")
    result = _fv_run_packet(loop, tmp_path, packet)
    rec["closure"].update(result["worksheet"], register_sha256=loop.sha(path))
    assert _fv_error(tmp_path, rec) is None


def test_fv1_authority_import_mints_no_consent_or_attempt(tmp_path, monkeypatch):
    loop = _fv_loop()
    rec, con = fv1_fixture()
    install_fv1_history(tmp_path, rec, repaired=True)
    fields, payload = _fv_correction(tmp_path, rec)
    _fv_authority(tmp_path, monkeypatch, rec, con, payload=payload, **fields)
    fixture = tmp_path / "build.json"
    fixture.write_text(json.dumps(payload))
    flags = ["--action", "build", "--payload", str(fixture)]
    request = loop.dispatch_command(flags)
    assert request["authorized"] is False
    path = tmp_path / request["destination"]
    held = tmp_path / "return.json"
    path.rename(held)
    command = flags + ["--root", str(tmp_path), "--authority", str(held), "--proof-pin"]
    with pytest.raises(ValueError):
        loop.dispatch_command(command + ["1"*64])
    fixture.write_text(json.dumps(dict(payload, film_wide=True)))
    with pytest.raises(ValueError):
        loop.dispatch_command(command + [loop.sha(held)])
    assert not path.exists()
    fixture.write_text(json.dumps(payload))
    output = loop.dispatch_command(command + [loop.sha(held)])
    assert output["installed_sha256"] == loop.sha(path) == loop.sha(held)
    assert not (path.parent.parent / "consumed").exists()
    assert packaging.fv1_dispatch(tmp_path, "build", payload) == "BOUNDED_CORRECTION"
    with pytest.raises(ValueError, match="consumed"):
        packaging.fv1_dispatch(tmp_path, "build", payload)


def test_fv1_counts_and_unrelated_edges_cannot_be_imported(tmp_path, monkeypatch):
    loop, rec, reg, packet, path = _fv_packet(tmp_path, monkeypatch)
    first, other = reg["reviews"]
    for bad in (True, -1, 0, 2):
        other["finding_count"] = bad
        with pytest.raises(ValueError, match="review count"):
            packaging.fv1_inventory(reg)
    other["finding_count"] = 1
    row = dict(media_sha256=other["media_sha256"], parent_sha256=first["media_sha256"])
    _fv_proof(tmp_path, row, "LINEAGE")
    packet["records"] = [dict(kind="LINEAGE", record=row)]
    with pytest.raises(ValueError, match="reparent"):
        _fv_run_packet(loop, tmp_path, packet)
    assert loop.sha(path) == packet["register_sha256"]


def test_fv1_pinned_return_refuses_wrong_packet_and_unrelated_closure(tmp_path, monkeypatch):
    loop, rec, reg, packet, path = _fv_packet(tmp_path, monkeypatch)
    _fv_packet_finish(tmp_path, packet, reg)
    inbox = tmp_path / "external-decision.json"
    inbox.write_text(json.dumps(packet))
    with pytest.raises(ValueError, match="changed source"):
        loop.evidence_command(["--root", str(tmp_path), "--packet", str(inbox), "--proof-pin", "0"*64])
    packet["records"][-1]["record"]["response_sha256"] = "f"*64
    _fv_proof(tmp_path, packet["records"][-1]["record"], "CLOSED", "A")
    with pytest.raises(ValueError, match="returned cut"):
        _fv_run_packet(loop, tmp_path, packet)
    assert loop.sha(path) == packet["register_sha256"]


def test_fv1r02_two_cuts_retest_without_invented_second_repair(tmp_path):
    from copy import deepcopy
    import shutil
    first, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, first, repaired=True)
    second, _ = fv1_fixture()
    second["subject"].update(film_sha256="9"*64, version="v2")
    other = tmp_path / "incoming"
    more = install_fv1_history(other, second, rid="cut-second")
    for name in ("reviews", "evidence", "sources"):
        shutil.copytree(other / "prove/fv1" / name, tmp_path / "prove/fv1" / name, dirs_exist_ok=True)
    reg["reviews"].extend(more["reviews"])
    edge = dict(media_sha256="9"*64, parent_sha256="a"*64)
    _fv_proof(tmp_path, edge, "LINEAGE")
    reg["lineage"].append(edge)
    _fv_write(tmp_path, second, reg)
    assert _fv_error(tmp_path, second)  # a silent review and old repair do not suffice
    item = reg["findings"][0]
    events = deepcopy(item["events"][2:])
    events[0].update(state="RETEST", before_sha256="a"*64)
    del events[0]["method_sha256"]
    for ev in events:
        ev.update(media_sha256="9"*64, at=ev["at"].replace("01-01", "01-02"))
        if "request_id" in ev:
            ev.update(request_id="cut-second")
        if "response_sha256" in ev:
            ev.update(response_sha256=more["reviews"][0]["review_sha256"])
        _fv_proof(tmp_path, ev, ev["state"], "A")
    item["events"].extend(events)
    for rec in (second, first):
        _fv_write(tmp_path, rec, reg)
        assert _fv_error(tmp_path, rec) is None
    assert sum(e["state"] == "FIX_IMPLEMENTED" for e in item["events"]) == 1
    events[-2]["response_sha256"] = reg["reviews"][0]["review_sha256"]
    _fv_proof(tmp_path, events[-2], "INDEPENDENTLY_VERIFIED", "A")
    _fv_write(tmp_path, second, reg)
    assert _fv_error(tmp_path, second)


def test_fv1r03_first_repair_from_intervening_cut(tmp_path):
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    edge = dict(media_sha256="8"*64, parent_sha256="d"*64)
    _fv_proof(tmp_path, edge, "LINEAGE")
    reg["lineage"].append(edge)
    event = reg["findings"][0]["events"][2]
    event.update(before_sha256="8"*64)
    _fv_proof(tmp_path, event, event["state"], "A")
    _fv_write(tmp_path, rec, reg)
    assert _fv_error(tmp_path, rec)  # the intermediate version is not yet a parent of the fixed cut
    reg["lineage"][0].update(parent_sha256="8"*64)
    _fv_proof(tmp_path, reg["lineage"][0], "LINEAGE")
    # Replace fixture genesis, before any edges existed. A recorded parent can never be changed.
    _fv_genesis(tmp_path, reg)
    _fv_write(tmp_path, rec, reg)
    assert _fv_error(tmp_path, rec) is None
    edge.update(parent_sha256="a"*64)
    _fv_proof(tmp_path, edge, "LINEAGE")
    _fv_write(tmp_path, rec, reg)
    assert _fv_error(tmp_path, rec)


def _fv_genesis(root, reg):
    folder = root / "prove/fv1/history"
    (folder / reg.pop("previous_register_sha256")).unlink()
    reg["previous_register_sha256"] = _fv_blob(root, "history", dict(reg, lineage=[], findings=[
        dict(i, events=i["events"][:1], status="OPEN") for i in reg["findings"]]))


def test_fv1r03_ready_review_may_contain_an_independently_refuted_finding(tmp_path):
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    row, prior = reg["reviews"]
    def read(folder, key):
        return json.loads((tmp_path / "prove/fv1" / folder / row[key+"_sha256"]).read_bytes())
    source = read("reviews", "review")
    source["findings"] = [dict(consequence="possible flicker")]
    for r in (row, prior):
        (tmp_path / "prove/fv1/reviews" / r["review_sha256"]).unlink()
    sha = _fv_blob(tmp_path, "reviews", source)
    ack = _fv_blob(tmp_path, "evidence", dict(read("evidence", "ack"), review_sha256=sha))
    receipt = _fv_blob(tmp_path, "evidence", dict(read("evidence", "receipt"), ack_sha256=ack, review_sha256=sha))
    row.update(review_sha256=sha, ack_sha256=ack, receipt_sha256=receipt, finding_ids=["cut-test/1"])
    item = reg["findings"][0]
    item.update(id="cut-test/1", review_sha256=sha, revision=row["revision"], disputed=True, locator="/findings/0")
    item["events"] = [item["events"][0], *item["events"][-2:]]
    opened, verified, closed = item["events"]
    opened.update(proof_sha256=sha)
    verified.update(state="NO_DEFECT", reviewed_source_sha256=sha, response_sha256=sha,
                    disposition="Independent review of the full frame interval excludes flicker.")
    closed["response_sha256"] = sha
    reg.update(reviews=[row], lineage=[])
    _fv_genesis(tmp_path, reg)
    for ev in (verified, closed):
        _fv_proof(tmp_path, ev, ev["state"], item["id"])
    _fv_write(tmp_path, rec, reg)
    assert _fv_error(tmp_path, rec) is None
    for field, value in (("by", "fixture-writer"), ("independent", False), ("disposition", "")):
        old = verified[field]
        verified[field] = value
        _fv_proof(tmp_path, verified, verified["state"], item["id"])
        _fv_write(tmp_path, rec, reg)
        assert _fv_error(tmp_path, rec)
        verified[field] = old


@pytest.mark.parametrize("attack", ["drop", "empty", "locator", "history", "reindex", "absent", "reset", "rewrite", "impact"])
def test_fv1r04_prior_and_actual_local_inventory_survive_resigning(tmp_path, attack):
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    row, item = reg["reviews"][-1], reg["findings"][0]
    if attack == "drop":
        (tmp_path / "prove/fv1/reviews" / row["review_sha256"]).unlink()
        reg["reviews"].pop()
        reg["findings"].clear()
    elif attack == "empty":
        row.update(finding_ids=[], finding_count=0)
        reg["findings"].clear()
        _fv_genesis(tmp_path, reg)
    elif attack == "impact":
        item["impact"] = "silently downgraded"
    elif attack == "locator":
        item["locator"] = "observations/1"
    elif attack == "history":
        item["events"][0]["detail"] = "rewritten"
    elif attack == "reindex":
        row.pop("finding_count")
        _fv_genesis(tmp_path, reg)
    elif attack == "absent":
        (tmp_path / "prove/fv1/history" / reg["previous_register_sha256"]).unlink()
    elif attack == "reset":
        reg.pop("previous_register_sha256")
    else:
        (tmp_path / "prove/fv1/history" / reg["previous_register_sha256"]).write_text("{}")
    _fv_write(tmp_path, rec, reg)
    assert _fv_error(tmp_path, rec)


def test_fv1r04_worker_archives_before_atomic_replace(tmp_path):
    loop = _fv_loop()
    reg = install_fv1_history(tmp_path, fv1_fixture()[0], repaired=True)
    folder = tmp_path / "private"
    folder.mkdir(mode=0o700)
    path = folder / "register.json"
    path.write_text(json.dumps(reg))
    pin = loop.sha(path)
    reg["pending"] = ["pending"]
    loop.save(path, pin, reg)
    assert loop.sha(folder / "history" / pin) == pin == json.loads(path.read_bytes())["previous_register_sha256"]
    fresh = loop.sha(path)
    loop.save(path, fresh, reg)
    assert loop.sha(path) == fresh
    reg["findings"][0]["events"][0].update(detail="replaced")
    with pytest.raises(ValueError):
        loop.save(path, fresh, reg)
    assert loop.sha(path) == fresh


def test_fv1r05_classes_are_derived_by_revision(tmp_path):
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    item = reg["findings"][0]
    view = packaging.fv1_classes(item, "d"*64, ["3"*64])
    assert view == {"d"*64:"OPEN", "a"*64:"FIXED", "3"*64:"UNTESTED"}
    item["events"].append(dict(state="REOPENED", media_sha256="a"*64))
    assert packaging.fv1_classes(item, "d"*64, [])["a"*64] == "REGRESSED"
    rec["closure"]["classes"]["A"]["d"*64] = "FIXED"
    assert _fv_error(tmp_path, rec)


@pytest.mark.parametrize("actor", ["fixture wrіter", "fixture-wri\u200bter", "fiXture.writer", "fixture‑writer"])
def test_fv1r06_alias_is_not_an_independent_reviewer(tmp_path, actor):
    rec, con = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    rec["blind"]["viewer_id"] = actor
    assert fv1_run(rec, con)["status"] == "HELD"
    rec["closure"]["human_av"]["by"] = actor
    _fv_proof(tmp_path, rec["closure"]["human_av"], "human_av")
    _fv_write(tmp_path, rec, reg)
    assert _fv_error(tmp_path, rec)


@pytest.mark.parametrize("key", ["baseline", "reference", "source"])
def test_fv1r07_11_require_actual_bytes_not_only_digests(tmp_path, key):
    rec, con = fv1_fixture()
    install_fv1_history(tmp_path, rec)
    comp = rec["comparison"]
    pins = dict(baseline=comp["baseline_sha256"], reference=next(iter(comp["attributes"].values()))["reference_sha256"],
                source=rec["subject"]["source_provenance_sha256"])
    (tmp_path / "prove/fv1/evidence" / pins[key]).write_bytes(b"unrelated")
    assert _fv_error(tmp_path, rec)
    rec["subject"].pop("source_provenance_sha256")
    assert fv1_run(rec, con)["status"] == "HELD"


def test_fv1r08_digest_rotation_is_not_a_diagnosis(tmp_path):
    rec, _ = fv1_fixture()
    reg = install_fv1_history(tmp_path, rec, repaired=True)
    item = reg["findings"][0]
    events = item["events"]
    retry = [dict(e, at=e["at"].replace("01-01", "01-02")) for e in events[:3]]
    retry[0].update(state="REOPENED")
    retry[2].update(method_sha256="2"*64, before_sha256="a"*64, media_sha256="b"*64)
    item.update(events=events + retry, status="FIX_IMPLEMENTED")
    for update in ({}, {"cause": "bad join", "method_difference": "clip start"},
                   {"cause": "wrong camera key"}):
        retry[2].update(update)
        if len(update) == 1:
            retry[2].pop("method_difference", None)
        with pytest.raises(ValueError):
            packaging.fv1_replay(item, rec["makers"])
    retry[2].update(method_difference="Change key timing instead of replacing frames")
    assert packaging.fv1_replay(item, rec["makers"]) == "FIX_IMPLEMENTED"
