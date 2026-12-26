"""The quality rubric in `eav make` (P5 Task 6): a P5-aware title's G5 carries the rubric report as a proposal and is held
on a blocking item; nothing the report says ever passes G5, and make never writes the owner's waiver or review. A title
that was not marked P5-aware keeps its G5 word for word (the committed goldens)."""
import ast
import json
import subprocess
from pathlib import Path
from unittest import mock

import pytest

import eav
from eav import cli, film, filmreel, make, makereview, makestate, promo, rubric, trailer
from eav.record import Record
from tests import _makeharness
from tests._makeharness import Harness, OWNER
from tests.test_make_golden import assert_matches_golden
from tests.test_p5_characterization import frozen

GIANT, BNEN = "the-selfish-giant", "thakurda-bnen"
WEAK = ("shot", "lufs", "disclosure")   # one shot at 60, the film at -18.5 LUFS, no AI disclosure in its metadata


def report_of(root, target="film-01"):
    p = rubric.report_path(root, target)
    return json.loads(p.read_text(encoding="utf-8")), rubric.sha256(p)


def state_of(h):
    return makestate.load(h.root)


def hold_row(rows):
    return next(r for r in rows if (r["stage"], r["gate"], r["waiting_on"]) == ("watch", None, "root"))


# ------------------------------------------------------------------------------------------------ the hold
def test_weak_film_blocks_g5_and_names_fix(tmp_path):
    h = Harness(tmp_path, GIANT, p5=True, p5_faults=WEAK)
    rows = h.drive(until_gate="G5")
    row = rows[-1]
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("watch", None, "root")
    assert not [r for r in rows if r["gate"] == "G5"]           # no G5 owner row before the fixes land
    report, sha = report_of(h.root)
    assert report["verdict"] == "blocked"
    assert set(report["blocking_fails"]) == {"picture.shot_scores", "sound.loudness", "label.disclosure"}
    nxt = row["next"]
    assert str(rubric.report_path(h.root, "film-01")) in nxt and sha in nxt
    for item in report["items"]:
        if item["id"] in report["blocking_fails"]:
            assert f"[{item['id']}]" in nxt and item["fix"]["text"] in nxt
    st = state_of(h)
    assert st["gates"]["G5"]["status"] == "waiting" and st["waiting"]["review"] == "rubric"
    assert st["waiting"]["on"] == "root" and st["waiting"]["gate"] is None and st["stage"] == "watch"
    assert st["review"]["en"]["rubric"] == {"path": "make/review/rubric-film-01.json", "sha256": sha, "verdict": "blocked"}
    events = [e["detail"] for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.RUBRIC_EVENT]
    assert events and events[-1]["sha256"] == sha and events[-1]["verdict"] == "blocked"
    assert events[-1]["blocking_fails"] == report["blocking_fails"]


def test_ready_report_still_waits_g5(tmp_path):
    h = Harness(tmp_path, GIANT, p5=True)
    rows = h.drive(until_gate="G5")
    row = rows[-1]
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("watch", "G5", "reviewer")
    report, sha = report_of(h.root)
    assert report["verdict"] == "ready_for_owner" and report["blocking_fails"] == []
    assert f"The rubric report {rubric.report_path(h.root, 'film-01')} (sha {sha}) is attached: a proposal, not an approval" \
        in row["next"]
    st = state_of(h)
    assert st["gates"]["G5"]["status"] == "waiting" and st["gates"]["G5"]["evidence"] is None
    assert st["review"]["en"]["rubric"]["verdict"] == "ready_for_owner" and "review" not in st["waiting"]
    rec = Record.load(h.root)
    assert not [e for e in rec.data["events"] if (e["stage"], e["result"]) == ("episodes", "owner_approved")]
    # only an approval passes it, here the scripted owner's (Task 11: the promo drafts' review then stands before G6)
    h.models_imported()
    h.actors.owner("G5")
    row = h.step()
    assert (row["gate"], row["waiting_on"]) == (None, "reviewer") and "--slot promo" in row["next"]
    assert state_of(h)["gates"]["G5"]["status"] == "passed" and state_of(h)["gates"]["G6"]["status"] != "passed"


def test_forged_report_never_passes_g5(tmp_path):
    h = Harness(tmp_path, GIANT, p5=True, p5_faults=WEAK)
    h.drive(until_gate="G5")
    path = rubric.report_path(h.root, "film-01")
    real, real_sha = report_of(h.root)
    forged = {**real, "verdict": "ready_for_owner", "blocking_fails": [],
              "items": [{**i, "status": "pass"} for i in real["items"]]}
    path.write_text(rubric.dump(forged), encoding="utf-8")
    (path.parent / "rubric-film-01.sha256").write_text(rubric.sha256(path) + "\n", encoding="utf-8")
    st = state_of(h)
    st["review"]["en"]["rubric"].update(verdict="ready_for_owner", sha256=rubric.sha256(path))
    makestate.write(h.root, st)
    row = h.step()
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("watch", None, "root")   # make evaluated it again, and held
    now, now_sha = report_of(h.root)
    assert now == real and now_sha == real_sha                                              # and wrote the true report back
    st = state_of(h)
    assert st["gates"]["G5"]["status"] == "waiting" and st["review"]["en"]["rubric"]["verdict"] == "blocked"
    assert not [e for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == ("episodes", "owner_approved")]
    # a forged waiver event does not pass a label item, and one on another sha does not carry over
    rec = Record.load(h.root)
    rec.event(*makereview.WAIVE_EVENT, {"target": "film-01", "lang": "en", "report_sha256": "0" * 64,
                                        "items": ["picture.shot_scores"], "by": OWNER, "quote": "x"})
    rec.event(*makereview.WAIVE_EVENT, {"target": "film-01", "lang": "en", "report_sha256": real_sha,
                                        "items": ["label.disclosure"], "by": OWNER, "quote": "x"})
    row = h.step()
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("watch", None, "root")
    assert "[label.disclosure]" in row["next"] and "[picture.shot_scores]" in row["next"]


def test_owner_waiver_unblocks_only_the_named_item(tmp_path):
    h = Harness(tmp_path, GIANT, p5=True, p5_faults=WEAK)
    h.drive(until_gate="G5")
    report, sha = report_of(h.root)
    h.actors._cli("make-review", "--root", h.root, "--slot", "rubric", "--target", "film-01", "--record", "--sha", sha,
                  "--waive", "picture.shot_scores", "--by", OWNER, "--quote", "the one shot is fine (scripted)")
    row = h.step()
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("watch", None, "root")
    assert "[picture.shot_scores]" not in row["next"] and "[sound.loudness]" in row["next"]
    assert "[label.disclosure]" in row["next"]
    # the report is the same bytes: a waiver is a separate record, never an edit of the report
    assert report_of(h.root)[1] == sha
    assert state_of(h)["review"]["en"]["rubric"]["verdict"] == "blocked"
    h.actors._cli("make-review", "--root", h.root, "--slot", "rubric", "--target", "film-01", "--record", "--sha", sha,
                  "--waive", "sound.loudness", "--by", OWNER, "--quote", "the loudness is fine (scripted)")
    row = h.step()
    assert "[sound.loudness]" not in row["next"] and "[label.disclosure]" in row["next"]
    # the disclosure label item cannot be waived
    with pytest.raises(AssertionError):
        h.actors._cli("make-review", "--root", h.root, "--slot", "rubric", "--target", "film-01", "--record", "--sha", sha,
                      "--waive", "label.disclosure", "--by", OWNER, "--quote", "x")
    assert (row["gate"], row["waiting_on"]) == (None, "root")


# ------------------------------------------------------------------------------------------------ make never decides
def test_make_never_writes_owner_review_events():
    root = Path(eav.__file__).parent
    bad = ("WAIVE_EVENT", "PROMO_EVENT", "rubric_waived", "promo_reviewed", "owner_approved")
    scanned = []
    for name in ("make.py", "rubric.py", "promo.py", "trailer.py", "filmreel.py", "thumbnail.py"):
        p = root / name
        if not p.is_file():   # the promo modules are another stream's: scanned once they exist
            continue
        scanned.append(name)
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", "")) in ("event", "emit",
                                                                                                   "add_artifact"):
                text = ast.unparse(node)
                assert not any(w in text for w in bad), (name, text)
    assert {"make.py", "rubric.py"} <= set(scanned)
    for argv in (["make-review", "--root", "r", "--slot", "rubric", "--target", "film-01"],
                 ["make-review", "--root", "r", "--slot", "promo", "--lang", "en", "--record", "--sha", "a", "--by", "o"]):
        with pytest.raises(ValueError):
            make.check_argv(argv)
    assert "make-review" in make.MAKE_REFUSED and "make-review" not in make.MAKE_ALLOWED
    with pytest.raises(ValueError):
        make.check_argv(["score", "job", "--root", "r", "make-review"])


# ------------------------------------------------------------------------------------------------ before P5, and derived
def test_pre_p5_title_unchanged(tmp_path):
    h = Harness(tmp_path, GIANT)   # p5=False: walked as a title that existed before P5
    rows = h.drive(until_gate="G5")
    row = rows[-1]
    want = [w for w in frozen()["waiting"][GIANT] if w["gate"] == "G5"][0]
    assert (row["stage"], row["gate"], row["waiting_on"]) == (want["stage"], want["gate"], want["waiting_on"])
    assert row["next"].replace(str(h.root), "<ROOT>") == want["waiting"]["next"]   # Task 1's frozen G5 text, word for word
    assert "rubric" not in row["next"] and "review" not in state_of(h)
    assert not [e for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) in
                (make.P5_AWARE_EVENT, make.RUBRIC_EVENT)]
    assert not (h.root / "make" / "review").exists()


def test_first_run_marks_the_title_once(tmp_path):
    h = Harness(tmp_path, GIANT, p5=True)
    h.step()
    h.step()
    events = [e for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.P5_AWARE_EVENT]
    assert len(events) == 1 and make._p5_applies(Record.load(h.root))
    # a title an earlier make ran is never marked by a later one
    h2 = Harness(tmp_path / "other", GIANT)
    h2.step()
    assert not make._p5_applies(Record.load(h2.root))
    h2.p5 = True
    h2.step()
    assert not make._p5_applies(Record.load(h2.root))


def test_a_title_with_a_film_is_not_marked(tmp_path):
    h = Harness(tmp_path, GIANT)
    h.drive(until_gate="G5")   # pre-P5 title with its film
    h.p5 = True
    h.step()
    assert not make._p5_applies(Record.load(h.root))


def test_a_title_with_a_film_on_its_record_is_never_marked(tmp_path):
    """The marker is for a title that has no film yet: a record that already holds a film (and no make run) keeps its G5."""
    from eav.record import Record as Rec
    bare, filmed = tmp_path / "bare", tmp_path / "filmed"
    for root in (bare, filmed):
        rec = Rec.create(root, "stub", {"language": "en"})
    mp4 = filmed / "film-01.mp4"
    mp4.write_bytes(b"film")
    Rec.load(filmed).add_artifact("film", mp4, {"target": "film-01"})
    make._mark_p5_aware(bare, run_id="r1")
    make._mark_p5_aware(filmed, run_id="r1")
    assert make._p5_applies(Rec.load(bare)) and not make._p5_applies(Rec.load(filmed))
    make._mark_p5_aware(bare, run_id="r1")   # once only
    assert len([e for e in Rec.load(bare).data["events"] if (e["stage"], e["result"]) == make.P5_AWARE_EVENT]) == 1


def test_derived_language_has_its_own_rubric(tmp_path):
    h = Harness(tmp_path, BNEN, langs=("bn", "en"), p5=True)
    rows = h.drive(until_gate="G6", stop=lambda r: r.get("lang") == "en" and r["gate"] == "G5")
    child = h.root_of("en")
    report, sha = report_of(child)
    assert report["lang"] == "en" and report["label"] == "AI translation" and report["role"] == "translation"
    assert report["verdict"] == "ready_for_owner"
    assert rows[-1]["lang"] == "en" and rows[-1]["gate"] == "G5" and rows[-1]["waiting_on"] == "reviewer"
    assert str(rubric.report_path(child, "film-01")) in rows[-1]["next"]
    assert state_of(h)["review"]["en"]["rubric"]["path"] == "langs/en/make/review/rubric-film-01.json"
    assert report_of(h.root)[0]["verdict"] == "ready_for_owner" and report_of(h.root)[0]["lang"] == "bn"   # the source's own, from its G5


def test_a_derived_film_without_its_label_blocks_its_g5(tmp_path):
    h = Harness(tmp_path, BNEN, langs=("bn", "en"), p5=True, p5_faults=("label",))
    rows = h.drive(until_gate="G6", stop=lambda r: r.get("lang") == "en" and r["gate"] == "G5" or (
        r.get("lang") == "en" and r["stage"] == "watch" and r["waiting_on"] == "root"))
    row = rows[-1]
    assert (row["lang"], row["stage"], row["gate"], row["waiting_on"]) == ("en", "watch", None, "root")
    assert "[label.ai_translation]" in row["next"]
    report, _ = report_of(h.root_of("en"))
    assert report["blocking_fails"] == ["label.ai_translation"] and report["label"] == "AI translation"
    assert state_of(h)["waiting"]["review"] == "rubric" and state_of(h)["waiting"]["lang"] == "en"
    # not waivable: the owner cannot lift it
    with pytest.raises(AssertionError):
        h.actors._cli("make-review", "--root", h.root_of("en"), "--slot", "rubric", "--target", "film-01", "--record",
                      "--sha", report_of(h.root_of("en"))[1], "--waive", "label.ai_translation", "--by", OWNER, "--quote", "x")


# ------------------------------------------------------------------------------------------------ the promo drafts (Task 11)
LABEL = makestate.AI_LABEL
NEW_REFUSED = ("--waive", "social", "bundle-film", "r2-upload", "r2-probe")


def promo_wait(lang=None):
    """The drive stops at the owner's review of `lang`'s drafts (None: the source's)."""
    return lambda r: r["waiting_on"] == "reviewer" and r["gate"] is None and "--slot promo" in r["next"] \
        and r.get("lang") == lang


def promo_events(root, kind=make.PROMO_DRAFTED_EVENT):
    return [e["detail"] for e in Record.load(root).data["events"] if (e["stage"], e["result"]) == kind]


def owner_text(h, root, lang, n, sha):
    cmd = f"{cli.PROG} make-review --root {root} --slot promo --lang {lang} --record --sha {sha} --independent-review"
    return (f"An independent reviewer checks the drafts in {root / 'make' / 'promo' / lang / f'draft-{n:03d}'} (nothing is uploaded, "
            f"staged or published): `{cmd}`")


def test_drafts_follow_g5_and_wait_owner(tmp_path):
    h = Harness(tmp_path, GIANT, p5=True)
    g5 = h.drive(until_gate="G5")[-1]
    row = h.step()   # the owner has not watched: nothing is cut, and G5 still waits on the owner
    assert (row["stage"], row["gate"], row["waiting_on"], row["next"]) == (g5["stage"], "G5", "reviewer", g5["next"])
    assert not (h.root / "make" / "promo").exists() and not promo_events(h.root)
    h.models_imported()
    h.actors.owner("G5")
    row = h.step()
    d = h.root / "make" / "promo" / "en"
    assert [p.name for p in d.iterdir()] == ["draft-001"]
    files = {p.name for p in (d / "draft-001").iterdir()}
    assert {"trailer.mp4", "reel.mp4", "reel.vtt", "reel-post.txt", "thumbnail.png", "promo.json", "promo.sha256"} <= files
    doc, sha = promo.current(h.root, "en")
    assert doc["status"] == "draft" and doc["problems"] == [] and set(doc["assets"]) == set(promo.KINDS)
    assert (doc["role"], doc["label"], doc["n"]) == ("source", None, 1)
    assert doc["film"]["mp4_sha256"] == promo.film_source(Record.load(h.root), h.root, "film-01")["mp4_sha256"]
    for a in doc["assets"].values():
        assert promo.sha256_file(d / "draft-001" / a["file"]) == a["sha256"] and "label" not in a
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("publish", None, "reviewer")
    assert row["next"] == owner_text(h, h.root, "en", 1, sha)
    st = state_of(h)
    assert st["waiting"]["review"] == "promo" and st["gates"]["G5"]["status"] == "passed"
    assert st["gates"]["G6"]["status"] == "open" and st["gates"]["G6"]["evidence"] is None
    assert st["review"]["en"]["promo"] == {"path": "make/promo/en/draft-001/promo.json", "sha256": sha, "status": "draft"}
    assert [(e["lang"], e["n"], e["sha256"], e["status"]) for e in promo_events(h.root)] == [("en", 1, sha, "draft")]
    assert not promo_events(h.root, makereview.PROMO_EVENT)          # make never records the owner's review
    # the next run cuts nothing again: the drafts wait for the owner as they are; nor does the operator's `promo`
    assert h.step() == {**row, "run": row["run"] + 1}
    out = h.actors._cli("promo", "--root", h.root)
    assert "are not stale; nothing is cut again" in out and sha in out and "--slot promo" in out.splitlines()[-1]
    assert [p.name for p in d.iterdir()] == ["draft-001"] and len(promo_events(h.root)) == 1


def test_review_of_drafts_is_not_g6(tmp_path):
    h = Harness(tmp_path, GIANT, p5=True)
    rows = h.drive(until_gate="G6", stop=promo_wait())
    assert not [r for r in rows if r["gate"] == "G6"]                  # no G6 row before the owner's review
    sha = promo.current(h.root, "en")[1]
    h.owner_reviews_promo(rows[-1]["next"])
    assert [e["manifest_sha256"] for e in promo_events(h.root, makereview.PROMO_EVENT)] == [sha]
    rows = h.drive(until_gate="G6")
    g6 = [r for r in rows if r["gate"] == "G6"]
    want = [w for w in frozen()["waiting"][GIANT] if w["gate"] == "G6"]
    assert [(r["stage"], r["gate"], r["waiting_on"]) for r in g6] == [(w["stage"], w["gate"], w["waiting_on"]) for w in want]
    assert [r["next"].replace(str(h.root), "<ROOT>") for r in g6] == [w["waiting"]["next"] for w in want]
    assert rows[-1]["waiting_on"] == "owner" and "evidence.draft.json" in rows[-1]["next"]   # the frozen rights_clearance row
    assert not [r for r in rows if "--slot promo" in r["next"]]       # the review is not asked again
    st = state_of(h)
    assert st["gates"]["G6"]["status"] == "waiting" and st["gates"]["G6"]["evidence"] is None   # G6 stays the owner's
    assert "review" not in st["waiting"]


def test_blocked_draft_waits_root(tmp_path):
    h = Harness(tmp_path, GIANT, p5=True)
    h.drive(until_gate="G5")
    h.models_imported()
    h.actors.owner("G5")
    film_dir = h.root / "film" / "film-01"
    job = json.loads((film_dir / "audio" / "f01s001.mix.json").read_text(encoding="utf-8"))["stems_job"]
    lic = h.root / "music" / job / "licences.json"
    kept = json.loads(lic.read_text(encoding="utf-8"))
    stem = sorted(kept)[0]
    lic.write_text(json.dumps({k: v for k, v in kept.items() if k != stem}), encoding="utf-8")   # one record removed
    row = h.step()
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("publish", None, "root")
    assert stem in row["next"] and "blocked" in row["next"] and "nothing is uploaded" in row["next"].lower()
    doc, sha = promo.current(h.root, "en")
    assert doc["status"] == "blocked" and doc["assets"] == {} and any(stem in p for p in doc["problems"])
    draft = h.root / "make" / "promo" / "en" / "draft-001"
    assert sorted(p.name for p in draft.iterdir()) == ["promo.json", "promo.sha256"]   # no media in a blocked draft
    st = state_of(h)
    assert st["waiting"]["review"] == "promo" and st["review"]["en"]["promo"]["status"] == "blocked"
    with pytest.raises(AssertionError):   # a blocked draft is fixed, never reviewed
        h.actors._cli("make-review", "--root", h.root, "--slot", "promo", "--lang", "en", "--record", "--sha", sha,
                      "--by", OWNER, "--quote", "x")
    assert h.step()["waiting_on"] == "root" and len(promo_events(h.root)) == 1   # held, not cut again for nothing
    lic.write_text(json.dumps(kept), encoding="utf-8")   # root restores the record: make cuts the next draft
    row = h.step()
    doc, sha = promo.current(h.root, "en")
    assert (doc["n"], doc["status"]) == (2, "draft") and row["next"] == owner_text(h, h.root, "en", 2, sha)


def test_changed_film_reopens_review(tmp_path):
    h = Harness(tmp_path, GIANT, p5=True)
    rows = h.drive(until_gate="G6", stop=promo_wait())
    old = promo.current(h.root, "en")[1]
    h.owner_reviews_promo(rows[-1]["next"])
    assert h.step()["gate"] == "G6"
    # the film is assembled again (the stub assembly, with other bytes), so the owner's G5 no longer binds it
    real = _makeharness.tiny_video

    def other_bytes(path, seconds, disclosed=False, sound=None):
        real(path, seconds, disclosed=disclosed, sound=sound)
        again = Path(path).with_name("again.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-map", "0", "-c", "copy", "-map_metadata", "0",
                        "-metadata", "title=assembled again", str(again)], check=True)
        again.replace(path)
    argv = [c for c in h.runner.calls if c[0] == "film" and "--scene" not in c][-1]
    with mock.patch.object(_makeharness, "tiny_video", other_bytes):
        h.runner(argv)
    mp4 = h.root / "film" / "film-01" / "film-01.mp4"
    assert promo.stale(h.root, "en", Record.load(h.root))             # the drafts are of the old cut
    rows = h.drive(until_gate="G6", stop=promo_wait())
    assert [r for r in rows if r["gate"] == "G5" and r["waiting_on"] == "reviewer"]   # the new cut is checked again
    doc, sha = promo.current(h.root, "en")
    assert doc["n"] == 2 and sha != old and rows[-1]["next"] == owner_text(h, h.root, "en", 2, sha)
    assert doc["film"]["mp4_sha256"] == promo.sha256_file(mp4)
    assert makereview.promo_reviewed(Record.load(h.root), "en", old) and not makereview.promo_reviewed(
        Record.load(h.root), "en", sha)                                   # the old review does not carry over
    assert not [r for r in rows if r["gate"] == "G6"]


def test_make_never_runs_publish_commands(tmp_path):
    calls = []
    real = make._call

    def spy(argv, runner, confirmed_cast=False):
        calls.append([str(a) for a in argv])
        return real(argv, runner, confirmed_cast=confirmed_cast)
    h = Harness(tmp_path, GIANT, p5=True)
    with mock.patch.object(make, "_call", spy):
        rows = h.drive(until_gate="G6", stop=promo_wait())
        h.owner_reviews_promo(rows[-1]["next"])
        h.drive(until_gate="G6")
    assert calls and all(c[0] in make.MAKE_ALLOWED for c in calls)
    every = calls + h.runner.calls
    assert not [c for c in every if c[0] in ("make-review", "social", "bundle-film", "r2-upload", "r2-probe", "promo")]
    assert not [c for c in every if "--waive" in c or "--record" in c]
    assert (h.root / "make" / "promo" / "en" / "draft-001" / "promo.json").is_file()   # cut in-process, not by a command
    for name in NEW_REFUSED:
        assert name in make.MAKE_REFUSED and name not in make.MAKE_ALLOWED
        with pytest.raises(ValueError):
            make.check_argv([name, "--root", "r"])
        with pytest.raises(ValueError):
            make.check_argv(["score", "job", "--root", "r", name])
    with pytest.raises(ValueError):
        make.check_argv(["adopt", "--spec", "s", "--root", "r", "--waive=label.disclosure"])


def test_derived_language_drafts_labelled(tmp_path):
    h = Harness(tmp_path, BNEN, langs=("bn", "en"), p5=True)
    rows = h.drive(until_gate="G6", max_runs=60, stop=promo_wait("en"))
    assert rows[-1]["lang"] == "en" and rows[-1]["next"].startswith(f"en ({LABEL}): An independent reviewer checks the drafts")
    child = h.root_of("en")
    en, en_sha = promo.current(child, "en")
    bn, _ = promo.current(h.root, "bn")
    assert rows[-1]["next"] == f"en ({LABEL}): " + owner_text(h, child, "en", 1, en_sha)
    line = film.label_line(LABEL, "en")
    # en: the manifest and every asset carry the label (Tasks 8-10 checks, on the drafts make cut)
    assert (en["role"], en["label"], en["status"]) == ("translation", LABEL, "draft")
    assert all(a["label"] == LABEL for a in en["assets"].values()) and set(en["assets"]) == set(promo.KINDS)
    d = child / "make" / "promo" / "en" / "draft-001"
    mp4 = promo.film_source(Record.load(child), child, "film-01")["mp4"]
    assert "label" not in json.loads((d / "cards" / "cards.json").read_text(encoding="utf-8"))   # drawn once, on END
    segs = [{k: s[k] for k in ("t0", "t1")} for s in en["assets"]["trailer"]["segments"]]
    g = trailer.graph(mp4, segs, d / "cards", label=LABEL, language="en", role="translation")
    assert line in g["video"] and g["video"].count("drawtext") == 1
    vtt = (d / "reel.vtt").read_text(encoding="utf-8").split("\n")
    assert vtt[0] == "WEBVTT" and vtt[2] == f"NOTE {line}"
    rsegs = [{k: s[k] for k in ("t0", "t1")} for s in en["assets"]["reel"]["segments"]]
    g = filmreel.graph(mp4, rsegs, d / "cards", label=LABEL, language="en", role="translation")
    assert line in g["video"] and g["video"].count("drawtext") == 1
    assert promo.probe(d / "reel.mp4")["subtitles"] == ["mov_text"]
    assert (d / "reel-post.txt").read_text(encoding="utf-8").rstrip("\n").endswith(line)
    th = json.loads((d / "thumbnail.json").read_text(encoding="utf-8"))
    assert th["label"] == line and th["strings"][-1] == line
    # bn (the source): none
    assert (bn["role"], bn["label"], bn["status"]) == ("source", None, "draft")
    assert all("label" not in a for a in bn["assets"].values())
    b = h.root / "make" / "promo" / "bn" / "draft-001"
    assert "NOTE" not in (b / "reel.vtt").read_text(encoding="utf-8")
    assert json.loads((b / "thumbnail.json").read_text(encoding="utf-8"))["label"] is None
    assert LABEL not in (b / "reel-post.txt").read_text(encoding="utf-8")
    # one review per language: the source's review does not stand for en
    reviewed = promo_events(h.root, makereview.PROMO_EVENT) + promo_events(child, makereview.PROMO_EVENT)
    assert [e["lang"] for e in reviewed] == ["bn"]
    assert not makereview.promo_reviewed(Record.load(child), "en", en_sha)


def test_pre_p5_title_has_no_promo_stage(tmp_path):
    h = Harness(tmp_path, GIANT)   # p5=False: walked as a title that existed before P5
    rows = h.drive(until_gate="G6", max_runs=80)
    assert_matches_golden(h, rows)
    assert not [r for r in rows if "--slot promo" in r["next"] or "promo drafts" in r["next"]]
    assert not (h.root / "make" / "promo").exists() and not promo_events(h.root)
    assert "review" not in state_of(h)
