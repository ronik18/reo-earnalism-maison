"""make-review (P5 Task 5): the owner's waiver of a blocking rubric item and the owner's review of the promo drafts. It
records exactly what the owner passes, bound to the sha256 of what was read; the label and licence items cannot be
waived; make never runs it."""
import hashlib
import json

import pytest

from eav import cli, make, makereview, rubric
from eav.record import Record
from tests import _rubricfix as fx

BY, WORDS = "the owner", "I have read the report and I accept this one"
WEAK = dict(scores={**fx.GOOD_SCORES, "s1-1": 60.0})


@pytest.fixture
def root(tmp_path):
    return tmp_path / "title"


def report_of(root, **kw):
    """A root, its rubric report written under make/review, and the report's sha256."""
    rec = fx.build(root, **{**WEAK, **kw})
    _, sha = rubric.write(root, fx.evaluate(root, rec))
    return fx.reload(root), sha


def review(*argv):
    return cli.main(["make-review", *[str(a) for a in argv]])


def waive(root, sha, items="picture.shot_scores", by=BY, quote=WORDS, *extra):
    return review("--root", root, "--slot", "rubric", "--target", fx.TARGET, "--record", "--sha", sha, "--waive", items,
                  "--by", by, "--quote", quote, *extra)


def waived_events(root):
    return [e for e in Record.load(root).data["events"] if (e["stage"], e["result"]) == makereview.WAIVE_EVENT]


def test_read_only_writes_nothing(root, capsys):
    rec, sha = report_of(root)
    before, record = fx.tree(root), (root / "record.json").read_bytes()
    assert review("--root", root, "--slot", "rubric", "--target", fx.TARGET) == 0
    out = capsys.readouterr().out
    assert sha in out and "BLOCKING picture.shot_scores" in out and "a proposal for the owner's watch" in out
    assert f"--record --sha {sha} --waive" in out and "--by <owner>" in out and "picture.shot_scores" in out.split("Next:")[1]
    assert out.count("Next:") == 1 and out.strip().splitlines()[-1].startswith("Next:")   # main adds none: make-review is SELF_NEXT
    assert fx.tree(root) == before and (root / "record.json").read_bytes() == record
    # the same read of a promo slot writes nothing either
    assert review("--root", root, "--slot", "promo", "--lang", "en") == 2
    assert fx.tree(root) == before


def test_waiver_bound_to_report_sha(root):
    rec, sha_a = report_of(root)
    detail = makereview.record_waiver(rec, root, fx.TARGET, "en", sha_a, ["picture.shot_scores"], BY, WORDS)
    rec = fx.reload(root)
    assert makereview.waivers(rec, fx.TARGET, "en", sha_a) == {"picture.shot_scores"}
    report_a = json.loads((root / "make/review/rubric-film-01.json").read_text(encoding="utf-8"))
    assert "picture.shot_scores" in report_a["blocking_fails"]
    assert makereview.unwaived_fails(rec, report_a, sha_a) == [i for i in report_a["blocking_fails"] if i != "picture.shot_scores"]
    assert detail["report_sha256"] == sha_a
    # the film's picture changes: another report, another sha; the waiver does not follow
    shotscore_dir = root / "quality" / "shots"
    doc = json.loads((shotscore_dir / "s1.json").read_text(encoding="utf-8"))
    doc["shots"]["s1-1"]["total"] = 61.0
    (shotscore_dir / "s1.json").write_text(json.dumps(doc), encoding="utf-8")
    report_b = fx.evaluate(root, rec)
    _, sha_b = rubric.write(root, report_b)
    assert sha_b != sha_a
    assert makereview.waivers(rec, fx.TARGET, "en", sha_b) == set()
    assert fx.item(report_b, "picture.shot_scores")["status"] == "fail"
    assert makereview.unwaived_fails(rec, report_b, sha_b) == report_b["blocking_fails"]
    # the old sha is not the current report's any more: a waiver on it is refused
    assert waive(root, sha_a) == 2
    # a waiver of another language or target does not carry over
    assert makereview.waivers(rec, fx.TARGET, "bn", sha_a) == set() and makereview.waivers(rec, "film-02", "en", sha_a) == set()


def test_rubric_change_lapses_the_waiver(root):
    rec, sha = report_of(root)
    makereview.record_waiver(rec, root, fx.TARGET, "en", sha, ["picture.shot_scores"], BY, WORDS)
    # a revised rubric is another rubric sha, so the report (which names it) is another report
    doc = rubric.load()
    doc["version"] = "2"
    import unittest.mock as mock
    with mock.patch.object(rubric, "load", return_value=doc), mock.patch.object(rubric, "sha256", return_value="9" * 64):
        report = fx.evaluate(root, fx.reload(root))
    _, sha2 = rubric.write(root, report)
    assert sha2 != sha and makereview.waivers(fx.reload(root), fx.TARGET, "en", sha2) == set()


@pytest.mark.parametrize("item", ["label.ai_translation", "label.licences"])
def test_label_and_licence_items_not_waivable(root, item, capsys):
    rec, sha = report_of(root, translation=True, language="bn", cards="nolabel", stems="unlicensed")
    report = json.loads((root / "make/review/rubric-film-01.json").read_text(encoding="utf-8"))
    assert fx.item(report, item)["status"] == "fail" and fx.item(report, item)["blocking"] is True
    before = (root / "record.json").read_bytes()
    assert waive(root, sha, item) == 2
    assert "not waivable" in capsys.readouterr().out
    assert waived_events(root) == [] and (root / "record.json").read_bytes() == before
    # nor does a mixed list slip one through
    assert waive(root, sha, f"picture.shot_scores,{item}") == 2 and waived_events(root) == []
    # a forged event in the record counts for nothing
    rec = fx.reload(root)
    rec.event(*makereview.WAIVE_EVENT, {"target": fx.TARGET, "lang": "bn", "report_sha256": sha,
                                        "items": [item, "picture.shot_scores"], "by": BY, "quote": WORDS})
    assert makereview.waivers(fx.reload(root), fx.TARGET, "bn", sha) == {"picture.shot_scores"}


def test_cannot_waive_a_passing_item(root, capsys):
    rec, sha = report_of(root, lufs=-16.0)
    assert fx.item(json.loads((root / "make/review/rubric-film-01.json").read_text()), "sound.loudness")["status"] == "pass"
    assert waive(root, sha, "sound.loudness") == 2
    assert "not a blocking fail" in capsys.readouterr().out and waived_events(root) == []
    assert waive(root, sha, "picture.nothing") == 2
    assert waive(root, sha, " , ") == 2 and waived_events(root) == []
    # an advisory or non-blocking item is no blocking failure either: only the blocking fail or not_run is waivable
    assert waive(root, sha, "picture.shot_scores") == 0 and len(waived_events(root)) == 1


def test_a_not_run_blocking_item_is_waivable(root):
    rec, sha = report_of(root, film_score=None)
    assert waive(root, sha, "picture.film_score") == 0
    assert waived_events(root)[0]["detail"]["items"] == ["picture.film_score"]


def test_waiver_needs_a_report_that_is_the_sidecars(root, capsys):
    fx.build(root)
    assert review("--root", root, "--slot", "rubric", "--target", fx.TARGET) == 2     # no report yet
    rec, sha = report_of(root.parent / "r2")
    r2 = root.parent / "r2"
    edited = r2 / "make" / "review" / "rubric-film-01.json"
    edited.write_text(edited.read_text(encoding="utf-8").replace('"blocked"', '"ready_for_owner"'), encoding="utf-8")
    assert waive(r2, hashlib.sha256(edited.read_bytes()).hexdigest()) == 2         # the hand-edited report binds nothing
    assert "does not match its sha256 sidecar" in capsys.readouterr().out and waived_events(r2) == []
    assert makereview.waivers(fx.reload(r2), fx.TARGET, "en", sha) == set()


def make_draft(root, n=1, status="draft", lang="en", problems=()):
    d = root / "make" / "promo" / lang / f"draft-{n:03d}"
    d.mkdir(parents=True)
    doc = {"schema": "eav.promo-draft/1", "n": n, "lang": lang, "status": status, "problems": list(problems),
           "assets": {"trailer": {"file": "trailer.mp4", "sha256": "a" * 64}}}
    raw = (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode("utf-8")
    (d / "promo.json").write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    (d / "promo.sha256").write_text(sha + "\n", encoding="utf-8")
    return sha


def promo(root, sha, by=BY, quote=WORDS, lang="en"):
    return review("--root", root, "--slot", "promo", "--lang", lang, "--record", "--sha", sha, "--by", by, "--quote", quote)


def promo_events(root):
    return [e for e in Record.load(root).data["events"] if (e["stage"], e["result"]) == makereview.PROMO_EVENT]


def test_promo_record_needs_current_draft_sha(root, capsys):
    fx.build(root)
    sha1 = make_draft(root, 1)
    assert review("--root", root, "--slot", "promo", "--lang", "en") == 0
    out = capsys.readouterr().out
    assert sha1 in out and "trailer: trailer.mp4" in out and out.count("Next:") == 1
    assert promo(root, "0" * 64) == 2 and promo_events(root) == []                       # not the manifest's sha
    sha2 = make_draft(root, 2)
    assert promo(root, sha1) == 2 and promo_events(root) == []                           # stale: a newer draft exists
    blocked = make_draft(root, 3, status="blocked", problems=["a stem has no licence record"])
    assert promo(root, blocked) == 2 and promo_events(root) == []
    assert "not 'draft'" in capsys.readouterr().out
    # a hand-edited manifest does not match its sidecar
    p = root / "make" / "promo" / "en" / "draft-003" / "promo.json"
    p.write_text(p.read_text(encoding="utf-8").replace("blocked", "draft"), encoding="utf-8")
    assert promo(root, hashlib.sha256(p.read_bytes()).hexdigest()) == 2 and promo_events(root) == []
    p.parent.rename(p.parent.parent / "gone")
    assert promo(root, sha2) == 0
    (ev,) = promo_events(root)
    assert ev["detail"] == {"lang": "en", "manifest_sha256": sha2, "n": 2, "by": BY, "quote": WORDS}
    rec = fx.reload(root)
    assert makereview.promo_reviewed(rec, "en", sha2) == ev["detail"]
    assert makereview.promo_reviewed(rec, "en", sha1) is None and makereview.promo_reviewed(rec, "bn", sha2) is None


def test_no_draft_is_refused(root):
    fx.build(root)
    assert review("--root", root, "--slot", "promo", "--lang", "en") == 2
    assert promo(root, "a" * 64) == 2 and promo_events(root) == []


@pytest.mark.parametrize("by, quote", [("", WORDS), (WORDS, ""), ("  ", WORDS), (BY, "   "), (BY, "DRAFT: not yet")])
def test_owner_words_required(root, by, quote):
    rec, sha = report_of(root)
    before = (root / "record.json").read_bytes()
    assert waive(root, sha, "picture.shot_scores", by, quote) == 2
    assert (root / "record.json").read_bytes() == before
    sha_p = make_draft(root)
    assert promo(root, sha_p, by, quote) == 2 and promo_events(root) == []


def test_flags_without_record_are_refused(root):
    rec, sha = report_of(root)
    base = ("--root", root, "--slot", "rubric", "--target", fx.TARGET)
    before = (root / "record.json").read_bytes()
    for extra in (("--sha", sha), ("--by", BY), ("--quote", WORDS), ("--waive", "picture.shot_scores"), ("--reason", "x")):
        assert review(*base, *extra) == 2, extra
    assert review(*base, "--record", "--waive", "picture.shot_scores", "--by", BY, "--quote", WORDS) == 2   # no --sha
    assert (root / "record.json").read_bytes() == before


def test_records_exactly_what_was_passed(root):
    rec, sha = report_of(root)
    assert waive(root, sha, "picture.shot_scores, picture.film_score", "  Owner Name ", "  my own words  ") == 2   # film score passes
    assert waive(root, sha, "picture.shot_scores", " Owner Name ", "  my own words  ") == 0
    (ev,) = waived_events(root)
    assert ev["detail"] == {"target": fx.TARGET, "lang": "en", "report_sha256": sha, "items": ["picture.shot_scores"],
                            "by": "Owner Name", "quote": "my own words"}
    assert set(ev["detail"]) == {"target", "lang", "report_sha256", "items", "by", "quote"}   # nothing else is inferred
    assert review("--root", root, "--slot", "rubric", "--target", fx.TARGET, "--record", "--sha", sha, "--waive",
                  "picture.shot_scores", "--by", "O", "--quote", "q", "--reason", "why") == 0
    assert waived_events(root)[-1]["detail"]["reason"] == "why"
    assert makereview.waivers(fx.reload(root), fx.TARGET, "en", sha) == {"picture.shot_scores"}


def test_a_waiver_never_rewrites_the_report(root):
    rec, sha = report_of(root)
    before = (root / "make/review/rubric-film-01.json").read_bytes()
    assert waive(root, sha) == 0
    assert (root / "make/review/rubric-film-01.json").read_bytes() == before
    report = json.loads(before)
    assert report["verdict"] == "blocked" and fx.item(report, "picture.shot_scores")["status"] == "fail"


def test_make_never_runs_make_review():
    with pytest.raises(ValueError):
        make.check_argv(["make-review", "--root", "r", "--slot", "rubric", "--target", "film-01"])
    assert "make-review" not in make.MAKE_ALLOWED


def test_cli_registers_the_command():
    assert cli.COMMANDS["make-review"] is cli.cmd_make_review
    with pytest.raises(SystemExit):
        cli.main(["make-review", "--root", "r", "--slot", "nothing"])


def test_the_events_are_written_only_here():
    import ast
    from pathlib import Path
    import eav
    writers = set()
    for p in Path(eav.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "event":
                text = ast.unparse(node)
                if any(w in text for w in ("WAIVE_EVENT", "PROMO_EVENT", "rubric_waived", "promo_reviewed")):
                    writers.add(p.name)
    assert writers == {"makereview.py"}
