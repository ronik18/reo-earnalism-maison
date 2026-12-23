"""packaging: 3 titles and 3 thumbnails with reasons and deterministic checks; a pick (skill or owner) only by packaging-pick."""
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


def _options(tmp_path, stills):
    root = tmp_path / "root"
    doc = packaging.build(1, "en", "The Selfish Giant", "A wall against children", stills)
    return root, doc, packaging.write(root, doc)[1], root / "make/packaging/film-01/pick.json"


def test_delegated_pick_is_the_skills_and_an_owner_may_replace_it(tmp_path, stills):
    root, _, sha, path = _options(tmp_path, stills)
    args = ("packaging-pick", "--root", root, "--film", "1", "--title", "3", "--thumbnail", "3", "--sha", sha)
    code, out = run(*args, "--delegated", "--reason", "true to the film, phrase first")
    assert code == 0 and "skill's pick" in out, out
    doc = json.loads(path.read_text())
    assert doc["picked_by"] == "skill" and doc["authority"] == "owner delegation 2026-12-23 (BL)"
    assert doc["reason"] == "true to the film, phrase first" and "by" not in doc and "quote" not in doc
    st = packaging.status(root, 1)
    assert st["picked"] and "the skill picked title 3" in st["detail"] and "owner picked" not in st["detail"]
    assert run(*args, "--delegated", "--reason", "again")[0] == 0   # a skill pick may replace a skill pick
    code, out = run(*args, "--by", "Owner", "--quote", "title three")
    assert code == 0, out
    assert json.loads(path.read_text())["picked_by"] == "owner"
    assert "owner picked title 3" in packaging.status(root, 1)["detail"]


@pytest.mark.parametrize("extra, why", [(["--by", "Owner"], "never carries"), (["--quote", "x"], "never carries"),
                                        (["--quote", ""], "never carries"), ([], "needs why")])
def test_delegated_pick_refuses_owner_words_and_no_reason(tmp_path, stills, extra, why):
    root, _, sha, path = _options(tmp_path, stills)
    argv = ["packaging-pick", "--root", root, "--film", "1", "--title", "3", "--thumbnail", "3", "--sha", sha, "--delegated"]
    code, out = run(*argv, *extra, *(["--reason", "r"] if extra else []))
    assert code == 2 and why in out and not path.exists()


def test_owner_pick_refuses_a_reason_and_stays_bound_to_the_sha(tmp_path, stills):
    root, _, sha, path = _options(tmp_path, stills)
    with pytest.raises(ValueError, match="goes with --delegated"):
        packaging.record_pick(root, 1, title=1, thumbnail_n=1, by="Owner", quote="q", reason="r", options_sha256=sha)
    with pytest.raises(ValueError, match="current file"):
        packaging.record_pick(root, 1, title=3, thumbnail_n=3, delegated=True, reason="r", options_sha256="0" * 64)
    assert not path.exists()


@pytest.mark.parametrize("title, thumb", [(1, 3), (3, 1)])
def test_delegated_pick_refuses_a_failing_option(tmp_path, stills, title, thumb):
    root = tmp_path / "root"
    inp = {"schema": packaging.INPUT_SCHEMA,
           "titles": [{"text": "x" * 90, "reason": "long"}] + [{"text": "The Selfish Giant", "reason": "plain"}] * 2,
           "thumbnails": [{"text": "one two three four five", "still": str(stills[0]), "subjects": ["a"], "reason": "r"}]
           + [{"text": "", "still": str(stills[1]), "subjects": ["a"], "reason": "r"}] * 2}
    sha = packaging.write(root, packaging.build(1, "en", "t", "h", authored=inp))[1]
    with pytest.raises(ValueError, match="no failing option"):
        packaging.record_pick(root, 1, title=title, thumbnail_n=thumb, delegated=True, reason="r", options_sha256=sha)
    assert not (root / "make/packaging/film-01/pick.json").exists()


@pytest.mark.parametrize("old", ['{"by": "owner", "quote": "title 1", "title": 1, "thumbnail": 3}',
                                 '{"picked_by": "owner"}', "not json"])
def test_delegated_pick_never_replaces_an_owner_pick(tmp_path, stills, old):
    root, _, sha, path = _options(tmp_path, stills)
    path.write_text(old, encoding="utf-8")
    with pytest.raises(ValueError, match="never replaces"):
        packaging.record_pick(root, 1, title=3, thumbnail_n=3, delegated=True, reason="r", options_sha256=sha)
    assert path.read_text(encoding="utf-8") == old


def test_a_changed_pick_note_alone_keeps_the_pick_bound(tmp_path, stills):
    root, doc, _, _ = _options(tmp_path, stills)
    path = packaging.paths(root, 1)["options"]
    path.write_bytes(packaging.dump({**doc, "pick": "the owner picks"}))
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    assert packaging.write(root, doc)[1] == sha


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
