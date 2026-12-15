"""checkline: the reference-v1 detectors, the clean verdict and the fix recipes. Synthetic numpy images only."""
import builtins
import json

import numpy as np
import pytest
from PIL import Image

from eav import checkline, cli, defects, identitygate

SHOT = {"subject": "a brass lamp on a teak desk", "framing": "medium", "bible_refs": []}


def save(tmp_path, arr, name="s1-1--c1.png"):
    p = tmp_path / name
    Image.fromarray(np.asarray(arr, np.uint8)).save(p)
    return p


def plain(h=200, w=300, rgb=(150, 140, 120)):
    a = np.zeros((h, w, 3), np.uint8)
    a[:] = rgb
    return a


def gate(p, **kw):
    doc = {"eyes": 0, "hands_detached": False, "anachronisms": [], "anchor_similarity": None, "pass": True,
           "needs_review": False, "notes": [], **kw}
    p.with_name(p.stem + ".gate.json").write_text(json.dumps(doc), encoding="utf-8")


def test_detectors_listed():
    assert checkline.DETECTORS == ("hands", "faces", "identity", "extra_figure", "lettering", "edges", "blood_red",
                                   "black_bands")


def test_run_reports_every_detector(tmp_path):
    res = checkline.run(save(tmp_path, plain()), SHOT)
    assert set(res) == set(checkline.DETECTORS)
    assert all(v["verdict"] in ("pass", "fail", "review", "unreviewed") and isinstance(v["detail"], str)
               for v in res.values())


def test_missing_gate_file_is_unreviewed_not_pass(tmp_path):
    res = checkline.run(save(tmp_path, plain()), SHOT)
    assert res["hands"]["verdict"] == "unreviewed"
    assert res["faces"]["verdict"] == "unreviewed"
    ok, why = checkline.clean(res, [])
    assert ok is False and "unreviewed:hands" in why and "unreviewed:faces" in why


def test_gate_file_verdicts(tmp_path):
    p = save(tmp_path, plain())
    gate(p)
    res = checkline.run(p, SHOT)
    assert res["hands"]["verdict"] == "pass" and res["faces"]["verdict"] == "pass"
    gate(p, hands_detached=True, **{"pass": False}, notes=["a hand with no body or arm near its wrist"])
    assert checkline.run(p, SHOT)["hands"]["verdict"] == "fail"
    gate(p, notes=["hand check did not run: model not loaded", "face check did not run: model not loaded"],
         needs_review=True, **{"pass": False})
    res = checkline.run(p, SHOT)
    assert res["hands"]["verdict"] == "unreviewed" and res["faces"]["verdict"] == "unreviewed"
    gate(p, eyes=6)                                    # six eyes where the cast has one person: an extra face
    assert checkline.run(p, {**SHOT, "bible_refs": ["kailas"]})["faces"]["verdict"] == "fail"
    p.with_name(p.stem + ".gate.json").write_text("{not json", encoding="utf-8")
    assert checkline.run(p, SHOT)["hands"]["verdict"] == "unreviewed"


def test_no_tesseract_is_unreviewed(tmp_path, monkeypatch):
    real = builtins.__import__

    def no_tess(name, *a, **kw):
        if name == "pytesseract" or name.startswith("pytesseract."):
            raise ImportError("No module named 'pytesseract'")
        return real(name, *a, **kw)

    monkeypatch.setattr(builtins, "__import__", no_tess)
    res = checkline.run(save(tmp_path, plain()), SHOT)
    assert res["lettering"]["verdict"] == "unreviewed"
    assert "unreviewed:lettering" in checkline.clean(res, [])[1]


def test_lettering_counts_letters_when_ocr_runs(tmp_path, monkeypatch):
    class FakeTess:
        def __init__(self, text):
            self.text = text

        def image_to_string(self, img):
            return self.text

    monkeypatch.setattr(checkline, "_tesseract", lambda: FakeTess("Ab3"))
    assert checkline.run(save(tmp_path, plain()), SHOT)["lettering"]["verdict"] == "pass"
    monkeypatch.setattr(checkline, "_tesseract", lambda: FakeTess("SHOP"))
    assert checkline.run(save(tmp_path, plain()), SHOT)["lettering"]["verdict"] == "fail"


def test_blood_red_blob_is_a_review_flag_unless_the_plan_names_blood(tmp_path):
    # root's ruling (I8): red in shade may be clothing; it fails only where the plan's words name blood, a wound or a stain
    blood = plain()
    blood[80:110, 100:140] = (140, 15, 20)       # dark red, one blob of 1200 px = 2% of the frame
    p = save(tmp_path, blood, "b.png")
    assert checkline.run(p, SHOT)["blood_red"]["verdict"] == "review"
    assert checkline.run(p, {**SHOT, "subject": "Sarala walks to the well in a deep red blouse"})["blood_red"]["verdict"] \
        == "review"
    for subject in ("a wounded sepoy by the gate", "blood on the steps", "a dark stain on the floor"):
        assert checkline.run(p, {**SHOT, "subject": subject})["blood_red"]["verdict"] == "fail", subject
    assert checkline.run(p, None)["blood_red"]["verdict"] == "unreviewed"      # no shot: the words cannot be read
    ok = {d: {"verdict": "pass", "detail": ""} for d in checkline.DETECTORS}
    flagged = {**ok, "blood_red": {"verdict": "review", "detail": "x"}}
    assert checkline.clean(flagged, None)[1] == ["review:blood_red", "unreviewed:review"]   # never a pass
    assert checkline.clean(flagged, []) == (True, [])                         # a review record of the still lifts it
    saffron = plain()
    saffron[60:140, 80:220] = (170, 135, 15)      # saffron cloth (hue about 23 on the 0-180 scale, V 0.67)
    assert checkline.run(save(tmp_path, saffron, "s.png"), SHOT)["blood_red"]["verdict"] == "pass"
    specks = plain()                              # scattered red specks: no single blob of 0.4 %
    for y in range(10, 190, 20):
        for x in range(10, 290, 20):
            specks[y:y + 2, x:x + 2] = (140, 15, 20)
    assert checkline.run(save(tmp_path, specks, "k.png"), SHOT)["blood_red"]["verdict"] == "pass"


def test_black_band_detected(tmp_path):
    band = plain()
    band[:10] = 0                                 # a 10-row black band on top: 5 % of the height
    assert checkline.run(save(tmp_path, band, "t.png"), SHOT)["black_bands"]["verdict"] == "fail"
    side = plain()
    side[:, -8:] = 5                               # 8 of 300 columns, 2.7 %
    assert checkline.run(save(tmp_path, side, "r.png"), SHOT)["black_bands"]["verdict"] == "fail"
    thin = plain()
    thin[:2] = 0                                   # 1 % only
    assert checkline.run(save(tmp_path, thin, "n.png"), SHOT)["black_bands"]["verdict"] == "pass"
    night = plain(rgb=(40, 40, 60))                # a dark scene is not a band
    assert checkline.run(save(tmp_path, night, "d.png"), SHOT)["black_bands"]["verdict"] == "pass"


def test_identity_and_figures_without_models_are_unreviewed(tmp_path, monkeypatch):
    def missing():
        raise identitygate.ModelsMissing("weights absent")

    monkeypatch.setattr(identitygate, "BACKEND_FACTORY", missing)
    p = save(tmp_path, plain())
    anchor = save(tmp_path, plain(), "anchor.png")
    res = checkline.run(p, {**SHOT, "bible_refs": ["kailas"]}, [anchor])
    assert res["identity"]["verdict"] == "unreviewed"
    assert res["extra_figure"]["verdict"] == "unreviewed"
    assert checkline.run(p, {**SHOT, "bible_refs": ["kailas"]})["identity"]["verdict"] == "unreviewed"   # no anchor


def test_extra_figure_counts_faces_against_the_cast(tmp_path, monkeypatch):
    class Fake:
        def __init__(self, n):
            self.n = n

        def detect(self, img):
            return [{"box": (10 + 40 * i, 10, 30, 30), "landmarks": ((0, 0),) * 5, "score": 0.9} for i in range(self.n)]

    p = save(tmp_path, plain())
    monkeypatch.setattr(identitygate, "BACKEND_FACTORY", lambda: Fake(2))
    res = checkline.run(p, {**SHOT, "bible_refs": ["a", "b"]})["extra_figure"]
    assert res["verdict"] == "review" and "animal" in res["detail"]           # spec gap 5: the reviewer counts animals
    monkeypatch.setattr(identitygate, "BACKEND_FACTORY", lambda: Fake(3))
    assert checkline.run(p, {**SHOT, "bible_refs": ["a", "b"]})["extra_figure"]["verdict"] == "fail"


def test_unreadable_image_is_unreviewed_everywhere(tmp_path):
    p = tmp_path / "x.png"
    p.write_bytes(b"not a png")
    res = checkline.run(p, SHOT)
    assert {v["verdict"] for v in res.values()} == {"unreviewed"}


def test_clean_requires_no_high_or_medium():
    ok = {d: {"verdict": "pass", "detail": ""} for d in checkline.DETECTORS}
    assert checkline.clean(ok, []) == (True, [])
    assert checkline.clean(ok, [{"severity": "low", "kind": "hands", "detail": "x"}]) == (True, [])
    bad, why = checkline.clean(ok, [{"severity": "medium", "kind": "hands", "detail": "x"}])
    assert bad is False and why == ["review:medium:hands"]
    assert checkline.clean(ok, [{"severity": "high", "kind": "text", "detail": "x"}])[0] is False
    assert checkline.clean(ok, [{"severity": "High", "kind": "hands", "detail": "x"}])[0] is False   # unknown: closed
    assert checkline.clean(ok, [{"kind": "hands", "detail": "x"}])[0] is False
    assert checkline.clean(ok, None) == (False, ["unreviewed:review"])          # no review record is not clean
    fail = {**ok, "blood_red": {"verdict": "fail", "detail": "x"}}
    assert checkline.clean(fail, []) == (False, ["fail:blood_red"])
    missing = {k: v for k, v in ok.items() if k != "edges"}
    assert checkline.clean(missing, []) == (False, ["unreviewed:edges"])


def test_next_fix_two_rounds_then_fallback():
    doc = json.loads(checkline.RECIPES_PATH.read_text(encoding="utf-8"))
    assert doc["schema"] == "eav.fix-recipes/1" and doc["max_rounds"] == 2 and doc["fallback"] == "swap_shot"
    assert checkline.MAX_FIX_ROUNDS == 2
    assert checkline.next_fix("hands", 1) == "remove_or_hide_edit"
    assert checkline.next_fix("hands", 2) == "recompose_from_anchors"
    assert checkline.next_fix("hands", 3) == "swap_shot"
    assert checkline.next_fix("identity", 1) == "recompose_anchor_first"
    assert checkline.next_fix("blood_violence", 2) == "recompose_from_anchors"
    assert checkline.next_fix("edge_tear", 1) == "camera_flat"
    assert checkline.next_fix("sparkles", 1) == "swap_shot"
    assert checkline.next_fix("lettering", 2) == "swap_shot"


def test_fix_next_logs_each_round(tmp_path, capsys):
    for want in ("remove_or_hide_edit", "recompose_from_anchors", "swap_shot"):
        assert cli.main(["fix-next", "--root", str(tmp_path), "--key", "s1-1", "--kind", "hand"]) == 0
        assert want in capsys.readouterr().out
    rows = [json.loads(x) for x in (tmp_path / "decisions.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["round"] for r in rows] == [1, 2, 3] and rows[-1]["fallback"] is True
    assert all(r["kind"] == "fix_round" and r["defect_kind"] == "hands" and r["key"] == "s1-1" for r in rows)
    assert all(r["decided_by"] == "root-autonomous" and r["authority"] for r in rows)
    assert cli.main(["fix-next", "--root", str(tmp_path), "--key", "s1-1", "--kind", "sparkles"]) == 2


def test_fix_rounds_are_bounded_per_shot_across_kinds(tmp_path):
    # review I1: hands, then fingers, then limbs on one shot is three rounds of that shot, so the third is the fallback
    got = [checkline.log_fix(tmp_path, "s1-1", k) for k in ("hands", "fingers", "limbs")]
    assert [r["round"] for r in got] == [1, 2, 3]
    assert [r["action"] for r in got] == ["remove_or_hide_edit", "recompose_from_anchors", "swap_shot"]
    assert got[-1]["fallback"] is True
    assert checkline.log_fix(tmp_path, "s1-2", "identity")["round"] == 1     # another shot counts its own rounds
    (tmp_path / "decisions.jsonl").open("a", encoding="utf-8").write("{damaged\n")
    with pytest.raises(ValueError, match="cannot be counted"):
        checkline.log_fix(tmp_path, "s1-1", "hands")


def title(tmp_path, subject="Kailas holding a lamp", refs=("kailas",), anchor=True):
    """A title root in the real layout: film/film-01/shots/f01s003.json and specs/world-bible.json, anchors repo-relative."""
    shots = tmp_path / "film" / "film-01" / "shots"
    shots.mkdir(parents=True)
    plan = {"scene_id": "f01s003", "shots": [{"n": 4, "start": 0, "end": 5, "subject": subject, "framing": "medium",
                                               "bible_refs": list(refs)}]}
    (shots / "f01s003.json").write_text(json.dumps(plan), encoding="utf-8")
    (shots / "f01s003.input.json").write_text(json.dumps({"scene_id": "f01s003", "shots": [{"n": 9}]}), encoding="utf-8")
    chars = {}
    if anchor:
        a = save(tmp_path, plain(), "kailas-anchor.png")
        chars["kailas"] = {"anchor_file": {"path": a.name, "sha256": checkline._sha(a), "face_box": [0, 0, 10, 10]}}
    (tmp_path / "specs").mkdir()
    (tmp_path / "specs" / "world-bible.json").write_text(json.dumps({"characters": chars}), encoding="utf-8")
    return checkline.plan_resolver(tmp_path, repo=tmp_path)


def test_plan_resolver_reads_a_real_jobs_candidate_keys(tmp_path):
    # review C1: a job's items are keyed <key>--cN with no subject; the shot comes from the plan
    resolve = title(tmp_path)
    shot = resolve("f01s003-4--c2")
    assert shot["subject"] == "Kailas holding a lamp" and shot["bible_refs"] == ["kailas"]
    assert [p.name for p in shot["anchors"]] == ["kailas-anchor.png"] and "anchor_problem" not in shot
    assert resolve("f01s003-4") is not None and resolve("f01s003-9--c1") is None   # .input.json is not a plan
    assert resolve("f01s099-1--c1") is None
    (tmp_path / "kailas-anchor.png").write_bytes(b"changed")
    assert "changed" in resolve("f01s003-4--c1")["anchor_problem"]


def test_check_files_writes_gate_fails_to_the_ledger_once(tmp_path):
    resolve = title(tmp_path, subject="a wounded sepoy holding a lamp", refs=())
    band = plain()
    band[:10] = 0
    blood = band.copy()
    blood[80:110, 100:140] = (140, 15, 20)
    p = save(tmp_path, blood, "f01s003-4--c1.png")
    doc = checkline.check_files(tmp_path, {"f01s003-4--c1": p}, resolve, "stills-x")
    assert doc["schema"] == "eav.check-candidates/1"
    c = doc["candidates"][0]
    assert c["key"] == "f01s003-4" and c["shot_found"] is True and c["clean"] is False
    assert "fail:blood_red" in c["reasons"]
    rows = defects.read(tmp_path)
    # Task R (L2 M4): a black band is a defect kind of its own now, so the band of this picture is a row too
    assert [r["kind"] for r in rows] == ["blood_violence", "black_bands"] and rows[0]["source"] == "gate"
    assert rows[0]["key"] == "f01s003-4" and "hold" in rows[0]["features"]["action_words"]
    checkline.check_files(tmp_path, {"f01s003-4--c1": p}, resolve, "stills-x")
    assert len(defects.read(tmp_path)) == 2                    # a second run appends nothing


def test_check_files_review_flag_writes_no_ledger_row(tmp_path):
    resolve = title(tmp_path, subject="Sarala walks to the well in a red blouse", refs=())
    blood = plain()
    blood[80:110, 100:140] = (140, 15, 20)
    p = save(tmp_path, blood, "f01s003-4--c1.png")
    c = checkline.check_files(tmp_path, {"f01s003-4--c1": p}, resolve, "stills-x")["candidates"][0]
    # extra_figure joins the flags (a review, never a pass) where the pinned YuNet weights are on disk
    assert "blood_red" in c["flags"] and set(c["flags"]) <= {"blood_red", "extra_figure"}
    assert "review:blood_red" in c["reasons"] and not c["clean"]
    assert defects.read(tmp_path) == []


def test_check_files_without_the_shot_runs_nothing_that_needs_it(tmp_path, monkeypatch):
    # review C1: no shot found -> every check that needs the shot is unreviewed, never pass, and nothing is written
    class Fake:
        def detect(self, img):
            return [{"box": (10 + 40 * i, 10, 30, 30), "landmarks": ((0, 0),) * 5, "score": 0.9} for i in range(4)]

    monkeypatch.setattr(identitygate, "BACKEND_FACTORY", lambda: Fake())
    resolve = title(tmp_path)
    band = plain()
    band[:10] = 0
    band[80:110, 100:140] = (140, 15, 20)
    p = save(tmp_path, band, "f01s077-1--c1.png")
    gate(p)
    c = checkline.check_files(tmp_path, {"f01s077-1--c1": p}, resolve, "stills-x")["candidates"][0]
    assert c["shot_found"] is False and c["clean"] is False
    for name in ("faces", "identity", "extra_figure", "edges", "blood_red"):
        assert c["detections"][name]["verdict"] == "unreviewed", name
    assert c["detections"]["black_bands"]["verdict"] == "fail"   # a shot-free check still runs and reports
    assert defects.read(tmp_path) == []                          # but nothing reaches the ledger


def test_identity_with_a_changed_anchor_is_unreviewed(tmp_path, monkeypatch):
    class Fake:
        def detect(self, img):
            return [{"box": (10, 10, 30, 30), "landmarks": ((0, 0),) * 5, "score": 0.9}]

    monkeypatch.setattr(identitygate, "BACKEND_FACTORY", lambda: Fake())
    resolve = title(tmp_path)
    (tmp_path / "kailas-anchor.png").write_bytes(b"changed")
    p = save(tmp_path, plain(), "f01s003-4--c1.png")
    c = checkline.check_files(tmp_path, {"f01s003-4--c1": p}, resolve, "stills-x")["candidates"][0]
    assert c["detections"]["identity"]["verdict"] == "unreviewed" and "changed" in c["detections"]["identity"]["detail"]


def test_check_candidates_exits_5_when_nothing_is_clean(tmp_path, monkeypatch, capsys):
    doc = {"schema": checkline.CHECK_SCHEMA, "job": "stills-x",
           "candidates": [{"key": "f01s003-4", "file": "f01s003-4--c1.png", "clean": False, "reasons": ["fail:edges"]}]}
    monkeypatch.setattr(checkline, "check_job", lambda root, job: doc)
    assert cli.main(["check-candidates", "--root", str(tmp_path), "--job", "stills-x"]) == 5
    assert "0 of 1" in capsys.readouterr().out
    assert json.loads((tmp_path / "review" / "check-stills-x.json").read_text(encoding="utf-8")) == doc
    doc["candidates"][0]["clean"] = True
    assert cli.main(["check-candidates", "--root", str(tmp_path), "--job", "stills-x"]) == 0


def test_check_candidates_without_a_record_stops(tmp_path, capsys):
    assert cli.main(["check-candidates", "--root", str(tmp_path), "--job", "stills-x"]) != 0
    assert "STOP" in capsys.readouterr().out


def test_edges_without_a_reference_and_red_without_opencv_are_unreviewed(tmp_path, monkeypatch):
    p = save(tmp_path, plain())
    assert checkline.run(p, SHOT)["edges"]["verdict"] == "unreviewed"
    real = builtins.__import__

    def no_cv2(name, *a, **kw):
        if name == "cv2":
            raise ImportError("No module named 'cv2'")
        return real(name, *a, **kw)

    monkeypatch.setattr(builtins, "__import__", no_cv2)
    assert checkline.detect_blood_red(plain())["verdict"] == "unreviewed"


def test_candidate_clean_is_clean():
    assert checkline.candidate_clean is checkline.clean


def test_a_reviewed_still_can_be_clean_with_the_figure_flag(tmp_path, monkeypatch):
    # re-review N1: extra_figure within the cast is a reviewer flag, so a still the reviewer recorded clean is clean
    class Fake:
        def detect(self, img):
            return [{"box": (10, 10, 30, 30), "landmarks": ((0, 0),) * 5, "score": 0.9}]

    monkeypatch.setattr(identitygate, "BACKEND_FACTORY", lambda: Fake())
    fig = checkline.run(save(tmp_path, plain()), {**SHOT, "bible_refs": ["kailas"]})["extra_figure"]
    assert fig["verdict"] == "review"
    det = {**{d: {"verdict": "pass", "detail": ""} for d in checkline.DETECTORS}, "extra_figure": fig}
    assert checkline.clean(det, None) == (False, ["review:extra_figure", "unreviewed:review"])
    assert checkline.clean(det, []) == (True, [])                           # the review record of a clean still
    assert checkline.clean(det, [{"severity": "low", "kind": "hands", "detail": "x"}]) == (True, [])
    assert checkline.clean(det, [{"severity": "medium", "kind": "extra_figure", "detail": "a goat"}])[0] is False
