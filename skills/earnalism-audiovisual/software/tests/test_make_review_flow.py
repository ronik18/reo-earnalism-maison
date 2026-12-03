"""The quality rubric in `eav make` (P5 Task 6): a P5-aware title's G5 carries the rubric report as a proposal and is held
on a blocking item; nothing the report says ever passes G5, and make never writes the owner's waiver or review. A title
that was not marked P5-aware keeps its G5 word for word (the committed goldens)."""
import ast
import json
from pathlib import Path

import pytest

import eav
from eav import cli, make, makereview, makestate, rubric
from eav.record import Record
from tests._makeharness import Harness, OWNER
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
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("watch", "G5", "owner")
    report, sha = report_of(h.root)
    assert report["verdict"] == "ready_for_owner" and report["blocking_fails"] == []
    assert f"The rubric report {rubric.report_path(h.root, 'film-01')} (sha {sha}) is attached: a proposal, not an approval" \
        in row["next"]
    st = state_of(h)
    assert st["gates"]["G5"]["status"] == "waiting" and st["gates"]["G5"]["evidence"] is None
    assert st["review"]["en"]["rubric"]["verdict"] == "ready_for_owner" and "review" not in st["waiting"]
    rec = Record.load(h.root)
    assert not [e for e in rec.data["events"] if (e["stage"], e["result"]) == ("episodes", "owner_approved")]
    # only the owner's approval passes it
    h.actors.owner("G5")
    row = h.step()
    assert row["gate"] == "G6" and state_of(h)["gates"]["G5"]["status"] == "passed"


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
    assert rows[-1]["lang"] == "en" and rows[-1]["gate"] == "G5" and rows[-1]["waiting_on"] == "owner"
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
