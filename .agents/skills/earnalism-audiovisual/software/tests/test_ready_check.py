"""software/ready_check.py: the ready bar (owner, 1 January 2027). Every test breaks one thing in a record that passes."""
import copy
import json
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ready_check as rc  # noqa: E402

SKILL = Path(__file__).resolve().parents[2]
CATALOGUE = json.loads((SKILL / "references" / "ready-checks.json").read_text(encoding="utf-8"))["checks"]
LEVELS = {"width": 1920, "height": 1080, "fps": 30.0, "seconds": 60.0, "sound": True, "lufs": -14.2, "range": 4.0, "peak": -1.5}
# The faults that reviews found and the questions that now ask about them. A question here is never dropped.
LESSONS = {
    "LR-071": ["facts.code_runs", "facts.code_guards", "facts.code_unhappy_paths", "facts.every_place"],
    "LR-072": ["picture.every_face"], "LR-073": ["picture.every_hand", "picture.clean_motion"],
    "LR-075": ["screen.no_face_covered"], "LR-076": ["motion.poses_move", "motion.contact", "motion.clean_cuts"],
    "LR-077": ["motion.proves_the_words"], "LR-078": ["screen.upright_filled", "release.both_shapes"],
}


def review(sha, who, score=9.6):
    return {"reviewer": who, "file_sha256": sha, "told": [],
            "inspected": {"whole_film": True, "every_cut": True, "full_size": True, "phone_size": True,
                          "frames_per_second": 2, "heard_by": "tested listening model"},
            "controls": [{"dimension": "visual", "caught": True}, {"dimension": "audio_captions", "caught": True}],
            "scores": {d: score for d in rc.WEIGHTS}, "evidence": {d: "0:12 seen" for d in rc.WEIGHTS}, "findings": []}


def srt(*lines):
    return "\n\n".join(f"{i + 1}\n00:00:{2 * i:02d},000 --> 00:00:{2 * i + 2:02d},000\n{t}" for i, t in enumerate(lines)) + "\n"


@pytest.fixture
def made(tmp_path, monkeypatch):
    levels = {"up.mp4": dict(LEVELS, width=1080, height=1920)}
    monkeypatch.setattr(rc, "probe", lambda path: dict(levels.get(Path(path).name, LEVELS)))
    (tmp_path / "wide.mp4").write_bytes(b"the cut")
    (tmp_path / "said.txt").write_text("The parcel is late. Who has it?", encoding="utf-8")
    (tmp_path / "run.txt").write_text("1 row", encoding="utf-8")
    (tmp_path / "c.srt").write_text(srt("The parcel is late.", "Who has it?"), encoding="utf-8")
    sha = rc.sha256(tmp_path / "wide.mp4")
    return {"schema": rc.SCHEMA, "kind": "lesson", "title": "The late parcel", "one_shape_owner_quote": "Only the wide one this time.",
            "makers": ["maker"], "files": [{"path": "wide.mp4", "shape": "wide", "sha256": sha}],
            "captions": "c.srt", "narration": "said.txt",
            "cards": [{"at": "0:10", "words": "Ask the sender", "seconds": 2, "cap_px": 40}],
            "facts": [{"id": 1, "says": "x", "where": ["0:10 screen"], "basis": "run", "evidence": ["run.txt"],
                       "result": "holds", "checked_by": "checker"}],
            "checks": {c["id"]: {"answer": "yes", "by": "checker", "evidence": "sheet.png"} for c in CATALOGUE
                       if "lesson" in c["kinds"]},
            "reviews": [review(sha, w) for w in ("r1", "r2", "r3")]}, tmp_path


def run(made, change=lambda d: None):
    doc = copy.deepcopy(made[0])
    change(doc)
    r = rc.check(doc, made[1])
    return r.verdict(), " | ".join(r.fix + r.open), r


def each(field, **new):
    return lambda d: [v[field].update(new) for v in d["reviews"]]


def test_good_record_is_ready(made):
    verdict, why, r = run(made)
    assert (verdict, why, r.score) == ("READY", "", 96)


def test_between_the_pass_mark_and_the_target(made):
    verdict, _, r = run(made, each("scores", **{d: 9.4 for d in rc.WEIGHTS}))
    assert verdict == "BELOW TARGET" and r.score == 94


def test_total_is_weighted_not_averaged(made):
    """Averages 9.53 and is still under the target."""
    scores = {"accuracy": 9.2, "visual": 9.3, "motion": 9.3, "storytelling": 10, "audio_captions": 9.6, "platform": 9.8}
    verdict, _, r = run(made, each("scores", **scores))
    assert verdict == "BELOW TARGET" and r.score == Decimal("94.6")


def test_nearly_is_not_the_target(made):
    assert run(made, each("scores", **{d: 9.4999 for d in rc.WEIGHTS}))[0] == "BELOW TARGET"
    assert run(made, each("scores", **{d: 9.5 for d in rc.WEIGHTS}))[0] == "READY"


def test_one_weak_part_sends_it_back(made):
    assert run(made, each("scores", platform=7.9))[0] == "REVISE"


def test_median_not_the_kindest_reviewer(made):
    def change(d):
        for v, s in zip(d["reviews"], (10, 9.0, 9.1)):
            v["scores"] = {k: s for k in rc.WEIGHTS}
    assert run(made, change)[2].score == 91


def test_a_kinder_fourth_reviewer_adds_nothing(made):
    sha = made[0]["files"][0]["sha256"]
    assert run(made, lambda d: d.update(reviews=[review(sha, w, 9.1) for w in "abc"] + [review(sha, w, 10) for w in "defg"]))[2].score == 91


def test_review_of_another_cut_does_not_count(made):
    verdict, why, r = run(made, lambda d: d["reviews"][0].update(file_sha256="0" * 64))
    assert verdict == "HOLD" and "has 2 score(s)" in why and r.score is None


def test_every_part_needs_three_scores_and_sound_needs_one_listener(made):
    assert run(made, lambda d: [v.update(scores={}) for v in d["reviews"][1:]])[0] == "HOLD"
    assert run(made, lambda d: d["reviews"][0]["scores"].update(motion=None))[0] == "HOLD"

    def one_hears(d):
        for v in d["reviews"][1:]:
            v["inspected"]["heard_by"], v["scores"]["audio_captions"] = "nobody", None
    assert run(made, one_hears)[0] == "READY"


@pytest.mark.parametrize("finding", [
    {"severity": "medium", "status": "OPEN"}, {"severity": "High", "status": "open"}, {"severity": "blocker", "status": "OPEN"},
    {"status": "FIXED"}, {"severity": "medium", "status": "accepted"}, {"severity": "critical", "status": "FIXED"}, "a melted hand",
    {"severity": "high", "status": "NOT A FAULT"}, {"severity": "high", "status": "NOT A FAULT", "by": "maker", "why": "fine"}])
def test_open_finding_sends_it_back(made, finding):
    assert run(made, lambda d: d["reviews"][0].update(findings=[finding]))[0] == "REVISE"


def test_finding_that_is_settled(made):
    old = {"reviewer": "r0", "file_sha256": "0" * 64}
    for g in ({"severity": "high", "status": "fixed"}, {"severity": "high", "status": "NOT A FAULT", "by": "r2", "why": "a shadow"}):
        assert run(made, lambda d: d["reviews"].append(dict(old, findings=[g])))[0] == "READY"
    assert run(made, lambda d: d["reviews"].append(dict(old, findings=[{"severity": "high", "status": "OPEN"}])))[0] == "REVISE"


@pytest.mark.parametrize("change", [
    lambda d: d["reviews"][0].update(reviewer="Maker "),
    lambda d: d["reviews"][0].update(told=["the target"]),
    lambda d: d["reviews"][0].pop("told"),
    lambda d: d["reviews"][0]["inspected"].update(frames_per_second=0.25),
    lambda d: d["reviews"][0]["inspected"].update(whole_film="no"),
    lambda d: d["reviews"][0].update(reviewer="r2"),
], ids=["maker", "told", "told-unsaid", "sparse", "not-whole", "same-reviewer-twice"])
def test_review_that_does_not_stand(made, change):
    assert run(made, change)[0] == "HOLD"


@pytest.mark.parametrize("makers", ["maker", [], [None], [{"name": "maker"}], None])
def test_makers_are_named(made, makers):
    assert run(made, lambda d: d.update(makers=makers))[0] == "REVISE"


def test_unheard_sound_holds(made):
    for change in [each("inspected", heard_by=h) for h in ("nobody", "none", "a level meter", "N/A", "", None)] + [
            lambda d: [v["controls"].pop() for v in d["reviews"]]]:
        verdict, why, r = run(made, change)
        assert verdict == "HOLD" and "audio_captions" in why and r.score is None


def test_missed_planted_fault_drops_the_visual_score(made):
    missed = {"dimension": "visual", "caught": False}
    for where in (0, 9):
        verdict, why, r = run(made, lambda d: [v["controls"].insert(where, missed) for v in d["reviews"]])
        assert verdict == "HOLD" and "visual" in why and r.score is None


def test_score_without_a_time_does_not_count(made):
    assert run(made, each("evidence", motion=["looks smooth"]))[0] == "HOLD"


def test_changed_file_is_found(made):
    (made[1] / "wide.mp4").write_bytes(b"one small fix")
    verdict, why, _ = run(made)
    assert verdict == "REVISE" and "another cut" in why


@pytest.mark.parametrize("fact,word", [
    ({"evidence": ["well known"]}, "anyone can open"), ({"evidence": ["gone.txt"]}, "missing"), ({"basis": "memory"}, "basis"),
    ({"basis": "secondary", "evidence": ["https://a.example/x", "https://a.example/x?u=1"]}, "somewhere else"),
    ({"basis": "primary", "evidence": ["https://"]}, "missing"), ({"evidence": ["wide.mp4"]}, "not evidence"),
    ({"basis": "run", "evidence": ["https://a.example/x"]}, "saved output"), ({"checked_by": "maker"}, "didn't make"),
    ({"result": "probably"}, "result")])
def test_weak_fact_is_found(made, fact, word):
    verdict, why, _ = run(made, lambda d: d["facts"][0].update(fact))
    assert verdict == "REVISE" and word in why


def test_a_source_address_may_hold_any_word(made):
    url = "https://docs.example/model/well-known-uris"
    assert run(made, lambda d: d["facts"][0].update(basis="primary", evidence=url))[0] == "READY"


@pytest.mark.parametrize("card", [
    {"code": "if parcel.late and not parcel.lost: ask(sender)", "seconds": 2, "cap_px": 40},
    {"words": "Ask the sender before you ask the neighbour", "seconds": 2, "cap_px": 40},
    {"words": "Ask", "seconds": float("nan"), "cap_px": 40}, {"words": "Ask", "seconds": None, "cap_px": 40},
    {"words": "Ask", "seconds": 3, "cap_px": "40"}, {"wrods": "Ask", "seconds": 3, "cap_px": 40}])
def test_short_card_is_found(made, card):
    verdict, why, _ = run(made, lambda d: d["cards"].append(dict(card, at="0:20")))
    assert verdict == "REVISE" and "card at 0:20" in why


@pytest.mark.parametrize("said,shown,same", [
    ("It costs ₹499.", "It costs ₹499", True), ("It costs ₹499.", "It costs $499.", False), ("-178 degrees", "178 degrees", False),
    ("“Don’t,” he said.", "Don't, he said.", True), ("version 1.5", "version 15", False), ("half-open", "half open", True),
    ("আজ দিন", "আজ দান", False), ("বিচারক এলেন", "বিচারক এলেন", True), ("caf\u00e9", "cafe\u0301", True), ("", "", False)])
def test_captions_against_the_voice(made, said, shown, same):
    (made[1] / "said.txt").write_text(said, encoding="utf-8")
    (made[1] / "c.srt").write_text(srt(shown), encoding="utf-8")
    assert run(made)[0] == ("READY" if same else "REVISE")


def test_captions_past_the_end(made, monkeypatch):
    monkeypatch.setattr(rc, "probe", lambda path: dict(LEVELS, seconds=3))
    assert "past the end" in run(made)[1]


def test_a_lesson_has_both_shapes_and_three_minutes(made, monkeypatch):
    verdict, why, _ = run(made, lambda d: d.pop("one_shape_owner_quote"))
    assert verdict == "REVISE" and "no upright file" in why
    monkeypatch.setattr(rc, "probe", lambda path: dict(LEVELS, seconds=191))
    assert "at most 180" in run(made)[1]


def test_the_weaker_shape_decides_and_is_scored_apart(made):
    (made[1] / "up.mp4").write_bytes(b"upright cut")
    up = rc.sha256(made[1] / "up.mp4")

    def both(d, scored=True):
        d["files"].append({"path": "up.mp4", "shape": "upright", "sha256": up})
        d["reviews"] += [review(up, w, 9.1) for w in ("r1", "r2", "r3")] if scored else []
    verdict, _, r = run(made, both)
    assert verdict == "BELOW TARGET" and r.score == 91 and r.totals() == {"wide.mp4": 96, "up.mp4": 91}
    assert run(made, lambda d: both(d, False))[0] == "HOLD"
    wide = made[0]["files"][0]["sha256"]
    assert "one review is of one file" in run(made, lambda d: d["reviews"][0].update(file_sha256=[wide, up]))[1]


def film(d, **new):
    d.update(kind="film", **new)
    d["checks"] = {c["id"]: {"answer": "yes", "by": "checker", "evidence": "sheet.png"} for c in CATALOGUE if "film" in c["kinds"]}


def test_films_keep_their_own_loudness_length_and_stories(made, monkeypatch):
    monkeypatch.setattr(rc, "probe", lambda path: dict(LEVELS, lufs=-16.3, seconds=1800))
    assert "at most 540" in run(made, film)[1]
    assert run(made, lambda d: film(d, max_seconds=1980))[0] == "REVISE"
    assert run(made, lambda d: film(d, max_seconds=1980, length_owner_quote="Full film first"))[0] == "READY"
    monkeypatch.setattr(rc, "probe", lambda path: dict(LEVELS, lufs=-16.3))
    assert run(made)[0] == "REVISE"        # a lesson is mastered at -14
    assert run(made, lambda d: film(d, facts=[]))[0] == "REVISE"
    assert run(made, lambda d: film(d, facts=[], no_claims_because="a fable, read word for word"))[0] == "READY"


def test_a_wide_reel_is_not_a_reel(made):
    assert "shape" in run(made, lambda d: d.update(kind="reel"))[1]


def test_every_question_needs_an_answer(made):
    for c in (c for c in CATALOGUE if "lesson" in c["kinds"]):
        verdict, why, _ = run(made, lambda d: d["checks"].pop(c["id"]))
        assert verdict == "HOLD" and c["id"] in why
        assert run(made, lambda d: d["checks"][c["id"]].update(answer="no"))[0] == "REVISE"
        assert run(made, lambda d: d["checks"][c["id"]].update(evidence="-"))[0] == "HOLD"
        if c.get("independent"):
            assert run(made, lambda d: d["checks"][c["id"]].update(by="maker"))[0] == "HOLD"


def test_only_some_questions_can_be_skipped(made):
    skip = {"answer": "not applicable", "evidence": "no people in it"}
    assert run(made, lambda d: d["checks"].update({"picture.every_hand": skip}))[0] == "READY"
    assert run(made, lambda d: d["checks"].update({"voice.right_words": skip}))[0] == "HOLD"


def test_lessons_keep_their_questions():
    asked = {c["id"]: c for c in CATALOGUE}
    for lesson, ids in LESSONS.items():
        for i in ids:
            assert i in asked and asked[i].get("independent") and "lesson" in asked[i]["kinds"], (lesson, i)
    registry = json.loads((SKILL / "references" / "lessons-registry.json").read_text(encoding="utf-8"))["lessons"]
    named = {e["id"] for e in registry if str((e.get("gate") or {}).get("ref")).endswith("::test_lessons_keep_their_questions")}
    assert named == set(LESSONS)


def test_catalogue_is_well_formed():
    ids = [c["id"] for c in CATALOGUE]
    assert len(ids) == len(set(ids))
    for c in CATALOGUE:
        assert c["ask"].endswith("?") and c["how"] and set(c["kinds"]) <= set(rc.KINDS), c["id"]


def test_no_record_and_a_blank_one_are_not_ready(tmp_path, capsys):
    path = tmp_path / "new folder" / "ready.json"
    assert rc.main([str(path)]) == 1 and "HOLD" in capsys.readouterr().out
    for kind in rc.KINDS:
        path.unlink(missing_ok=True)
        assert rc.main([str(path), "--new", kind]) == 1
        assert "REVISE" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        rc.main([str(path), "--new", "film"])


@pytest.mark.parametrize("raw", ["", "[]", "null", "{", '{"schema": "eav.ready/1", "kind": "film"}', "\ufeff{}"])
def test_broken_record_says_so(tmp_path, capsys, raw):
    path = tmp_path / "ready.json"
    path.write_text(raw, encoding="utf-8")
    assert rc.main([str(path)]) == 1
    assert "REVISE" in capsys.readouterr().out


@pytest.mark.parametrize("key", ["files", "facts", "cards", "checks", "reviews", "captions", "narration"])
@pytest.mark.parametrize("junk", [None, "text", 7, ["text"], [None], {"a": 1}, [[1]]])
def test_junk_never_passes_and_never_crashes(made, key, junk):
    assert run(made, lambda d: d.update({key: junk}))[0] in ("REVISE", "HOLD")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_real_file_is_measured(tmp_path):
    """A steady hum in the right shape: too quiet and never changing, so never taken for a voice."""
    f = tmp_path / "hum.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=navy:s=1080x1920:r=12:d=5", "-f", "lavfi", "-i",
                    "sine=f=180:d=5", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", str(f)], check=True)
    r = rc.Report()
    rc.check_files({"kind": "short", "files": [{"path": f.name, "shape": "upright", "sha256": rc.sha256(f)}]}, tmp_path, r)
    assert "12 frames" in " ".join(r.fix) and "never changes" in " ".join(r.fix) and "LUFS" in " ".join(r.fix)
    turned = tmp_path / "turned.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-display_rotation", "90", "-i", str(f), "-c", "copy", str(turned)], check=True)
    assert (rc.probe(turned)["width"], rc.probe(turned)["height"]) == (1920, 1080)


# ------------------------------------------------------------- a series' own release mark (owner, 2 January 2027: 90 for one)
SERIES = "one-more-twist"


def at(score, **more):
    return lambda d: (each("scores", **{k: score for k in rc.WEIGHTS})(d), d.update(more))


def test_shipped_marks_are_the_owners_answers():
    """One series has its own mark. Another needs the owner's own words for that series, so this list is pinned."""
    doc = json.loads(rc.MARKS.read_text(encoding="utf-8"))
    assert doc["default"] == rc.TARGET == 95 and rc.PASS_MARK == 90
    assert {k: (v["name"], v["asked_about"], v["mark"], v["owner_quote"], v["date"]) for k, v in doc["series"].items()} == {
        SERIES: ("One More Twist", "One More Twist", 90, "Release at 90", "2027-01-02")}
    for name in ("references/ready-bar.md", "references/lesson-recipe.md"):
        said = (SKILL / name).read_text(encoding="utf-8")
        assert f"`{SERIES}`" in said and "One More Twist" in said and "90" in said, name


@pytest.mark.parametrize("score, series, verdict", [
    (9.0, SERIES, "READY"), (9.49, SERIES, "READY"), (9.6, SERIES, "READY"), (8.99, SERIES, "REVISE"),
    (9.0, None, "BELOW TARGET"), (9.49, None, "BELOW TARGET"), (9.5, None, "READY")])
def test_only_the_named_series_is_released_at_its_mark(made, score, series, verdict):
    assert run(made, at(score, series=series))[0] == verdict


def test_the_mark_changes_the_total_and_nothing_else(made):
    """At 90 every other gate still stands: the floor, the three reviews, the sound, the facts, open findings."""
    for change, want in ((lambda d: each("scores", platform=7.9)(d), "REVISE"),
                         (lambda d: d["reviews"].pop(), "HOLD"),
                         (lambda d: each("inspected", heard_by="nobody")(d), "HOLD"),
                         (lambda d: d["facts"][0].update(result="unsure"), "REVISE"),
                         (lambda d: d["checks"].clear(), "HOLD"),
                         (lambda d: d["reviews"][0].update(findings=[{"severity": "medium", "status": "OPEN"}]), "REVISE"),
                         (lambda d: d["files"][0].update(sha256="0" * 64), "REVISE")):
        assert run(made, lambda d: (at(9.2, series=SERIES)(d), change(d)))[0] == want


@pytest.mark.parametrize("series", ["one more twist", "One-More-Twist", "another-series", "", 90, True, [SERIES], {"mark": 90}])
def test_an_unknown_series_gets_no_lower_mark_and_says_so(made, series):
    verdict, why, r = run(made, at(9.2, series=series))
    assert verdict == "REVISE" and "release-marks.json" in why and SERIES in why and r.mark == 95


@pytest.mark.parametrize("value", [90, None])
@pytest.mark.parametrize("key", ["mark", "release_mark", "target"])
def test_a_record_cannot_set_its_own_mark(made, key, value):
    assert run(made, at(9.2, **{key: value}))[0] == "REVISE"


@pytest.mark.parametrize("title", ["", "  ", None, 7])
def test_a_series_video_has_a_title_so_its_series_can_be_checked(made, title):
    verdict, why, r = run(made, at(9.2, series=SERIES, title=title))
    assert verdict == "REVISE" and "title" in why and r.mark == 95


def test_a_title_that_names_the_series_is_told_to_set_it(made, capsys):
    doc, path = copy.deepcopy(made[0]), made[1] / "ready.json"
    at(9.2, title="One more twist: the late parcel")(doc)
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert rc.main([str(path)]) == 1
    shown = capsys.readouterr().out
    assert "BELOW TARGET" in shown and "note  the title names One More Twist" in shown and repr(SERIES) in shown
    assert not run(made)[2].notes


@pytest.mark.parametrize("row", [
    {"mark": 89}, {"mark": 0}, {"mark": 96}, {"mark": "90"}, {"mark": True}, {"mark": None}, {"mark": float("nan")},
    {"owner_quote": ""}, {"owner_quote": None}, {"date": ""}, {"date": "soon"}, {"date": "2027-01-02 or so"}, {"date": "2027-99-99"}, {"date": [1]},
    {"mark": 10 ** 400}, {"name": ""}, {"name": "x\nscore: 96 of 100"}])
def test_a_mark_without_the_owners_words_or_out_of_range_counts_for_nothing(made, monkeypatch, tmp_path, row):
    doc = json.loads(rc.MARKS.read_text(encoding="utf-8"))
    doc["series"][SERIES].update(row)
    marks = tmp_path / "release-marks.json"
    marks.write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(rc, "MARKS", marks)
    verdict, why, r = run(made, at(9.2, series=SERIES))
    assert verdict == "REVISE" and "release-marks.json" in why and r.mark == 95
    assert run(made)[0] == "READY"             # and no other video is held up by it


@pytest.mark.parametrize("raw", [None, "", "{", "[]", '{"series": []}', '{"series": {"one-more-twist": 90}}',
                                 pytest.param("[" * 200000, id="nested too deep")])
def test_a_broken_marks_file_never_lowers_the_mark(made, monkeypatch, tmp_path, raw):
    marks = tmp_path / "marks.json"
    if raw is not None:
        marks.write_text(raw, encoding="utf-8")
    monkeypatch.setattr(rc, "MARKS", marks)
    assert run(made, at(9.2, series=SERIES))[0] == "REVISE" and run(made, at(9.2))[0] == "BELOW TARGET"


@pytest.mark.parametrize("score, series, says, never", [
    (9.2, SERIES, ["release mark 90 for One More Twist, target 95", "The late parcel", "under the 95 target", "not 9.5"], []),
    (9.6, SERIES, ["release mark 90 for One More Twist, target 95"], ["under the 95 target"]),
    (9.2, None, ["release mark 95"], ["One More Twist", "under the 95 target"])])
def test_the_result_says_which_mark_it_met(made, capsys, score, series, says, never):
    doc = copy.deepcopy(made[0])
    at(score, series=series)(doc)
    path, out = made[1] / "ready.json", made[1] / "out.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert rc.main([str(path), "--json", str(out)]) == (0 if series else 1)
    shown, kept = capsys.readouterr().out, json.loads(out.read_text(encoding="utf-8"))
    assert all(s in shown for s in says) and not any(s in shown for s in never), shown
    assert (kept["release_mark"], kept["series"], kept["target_met"]) == ("90" if series else "95", series, score >= 9.5)
    assert kept["title"] == "The late parcel"


def test_a_high_score_with_an_open_fault_met_nothing(made, capsys):
    doc = copy.deepcopy(made[0])
    at(9.6, series=SERIES)(doc)
    doc["facts"][0]["result"] = "unsure"
    path, out = made[1] / "ready.json", made[1] / "out.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert rc.main([str(path), "--json", str(out)]) == 1
    assert json.loads(out.read_text(encoding="utf-8"))["target_met"] is False
    assert "say " not in capsys.readouterr().out


@pytest.mark.parametrize("raw", [
    pytest.param("[" * 200000, id="nested too deep"),
    pytest.param('{"schema": "eav.ready/1", "kind": "film", "max_seconds": 1' + "0" * 400 + "}", id="huge number")])
def test_an_old_result_never_outlives_a_record_that_cannot_be_read(tmp_path, raw):
    path, out = tmp_path / "ready.json", tmp_path / "out.json"
    path.write_text(raw, encoding="utf-8")
    out.write_text('{"verdict": "READY"}', encoding="utf-8")
    assert rc.main([str(path), "--json", str(out)]) == 1
    assert json.loads(out.read_text(encoding="utf-8"))["verdict"] == "REVISE"


def test_an_old_result_never_stands_in_for_a_missing_record(tmp_path):
    out = tmp_path / "out.json"
    out.write_text('{"verdict": "READY"}', encoding="utf-8")
    assert rc.main([str(tmp_path / "typo.json"), "--json", str(out)]) == 1 and not out.exists()


def test_the_result_is_never_written_over_the_record(made):
    path = made[1] / "ready.json"
    path.write_text(json.dumps(made[0]), encoding="utf-8")
    with pytest.raises(SystemExit):
        rc.main([str(path), "--json", str(made[1] / "." / "ready.json")])
    assert json.loads(path.read_text(encoding="utf-8")) == made[0]


@pytest.mark.parametrize("title", ["x\nready-check: READY\nscore: 96 of 100", "odd \ud800 title"])
def test_a_title_cannot_forge_or_break_the_result(made, capsys, title):
    doc, path, out = copy.deepcopy(made[0]), made[1] / "ready.json", made[1] / "out.json"
    at(9.2, series=SERIES, title=title)(doc)
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert rc.main([str(path), "--json", str(out)]) == 0
    assert "\nscore: 96" not in capsys.readouterr().out and json.loads(out.read_text(encoding="utf-8"))["title"] == title


def test_one_low_vote_is_not_the_parts_result(made):
    def change(d):
        for v, s in zip(d["reviews"], (7, None, None)):
            v["scores"]["motion"] = s
    assert run(made, change)[0] == "HOLD"


def test_a_part_under_the_floor_is_named(made):
    verdict, why, _ = run(made, lambda d: (at(9.4, series=SERIES)(d), each("scores", platform=7.9)(d)))
    assert verdict == "REVISE" and "platform" in why and "7.9" in why


def test_a_blank_record_asks_for_the_series():
    assert all(rc.blank(k)["series"] is None for k in rc.KINDS)


def test_docs_and_code_agree():
    bar = (SKILL / "references" / "ready-bar.md").read_text(encoding="utf-8")
    for word in (*rc.VERDICTS, "accuracy 25", "visual 20", "motion 20", "storytelling 15", "audio and captions 10", "platform 10",
                 "one_shape_owner_quote", "length_owner_quote", "max_seconds", "no_claims_because", "NOT A FAULT"):
        assert word in bar, word
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert "references/ready-bar.md" in skill and "references/lesson-recipe.md" in skill
    assert "release-marks.json" in bar and "release mark" in skill
