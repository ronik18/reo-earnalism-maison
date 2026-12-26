"""The pilot report's static tables, on synthetic trees and rows (no walk)."""
import json
import re
from pathlib import Path

import pytest

from tests import _pilotreport as pr

FIX = Path(__file__).resolve().parent / "fixtures"


# ---------------------------------------------------------------- snapshot / diff
def test_snapshot_and_diff(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "x.json").write_text("1")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "m.pyc").write_text("z")
    s1 = pr.snapshot(tmp_path)
    assert list(s1) == ["a/x.json"] and len(s1["a/x.json"]) == 64
    (tmp_path / "a" / "x.json").write_text("2")
    (tmp_path / "b.txt").write_text("n")
    (tmp_path / "__pycache__" / "m2.pyc").write_text("z")
    s2 = pr.snapshot(tmp_path)
    assert pr.diff(s1, s2) == ["a/x.json", "b.txt"]
    assert pr.diff(s2, s2) == []
    (tmp_path / "b.txt").unlink()
    assert pr.diff(s2, pr.snapshot(tmp_path)) == []   # a removal is not a write


# ---------------------------------------------------------------- ROLE_OF / VIA
ROLE_SAMPLES = [
    ("owner/rights.json", "owner"), ("root/maison/narration-only-approval.json", "owner"),
    ("docs/OWNER_TASKS.md", "owner"), ("choices-stills.json", "owner"),
    ("root/review/independent/film_master-0123456789ab.json", "reviewer"), ("reviewer-choices-stills.json", "reviewer"),
    ("root/film/film-01/shots/s01.approved.json", "reviewer"),
    ("root/quality/shots/review-stills-1.json", "root"), ("root/quality/episode-review-01.json", "root"),
    ("root/film/film-01/episode-names.json", "root"), ("production/audiovisual/elevenlabs-ledger.json", "root"),
    ("root/eleven-audio-1/t1.mp3", "root"), ("root/scripts-1/t1.txt", "root"),
    ("root/specs/s01.stills.json", "operator"), ("root/specs/art/s01-2.png", "operator"),
    ("root/film/film-01/shots/s01.input.json", "operator"), ("orchestrate.json", "operator"),
    ("root/maison/audiovisual-clearance-evidence.draft.json", "operator"),
    ("root/stills/s01-1.png", "compute"), ("root/film_clips/s01-2a.mp4", "compute"),
    ("root/music/s01-drone-1.wav", "compute"), ("production/audiovisual/modal-requests/j1.json", "make"),
    ("root/record.json", "make"), ("root/make/quote.json", "make"),
    # make's own files the real walk shows beside root's reviews and the compute media (P6 Task 4)
    ("root/quality/shots/review-request-j1-1.json", "make"), ("root/quality/shots/review-requests-j1.json", "make"),
    ("root/quality/shots/review-sheet-j1-1-1.jpg", "make"), ("root/quality/episode-review-request-01.json", "make"),
    ("root/langs/bn/stills/adopt-s01-stills-ab12/s01-2--c1.png", "make"),
    ("root/langs/bn/music/adopt-s01-music-cd34/licences.json", "make"),
    ("root/film_clips/j2/clips/s01-1a.contact.png", "make"), ("root/film_clips/j2/clips/s01-1a.motion.json", "make"),
    ("root/film_clips/j2/clips/s01-1a.edges.json", "make"), ("root/film_clips/j2/clips/s01-1a.edges.png", "make"),
    ("root/music/j3/cue-pick.json", "make"), ("root/film_clips/j2/clips/s01-1a.mp4", "compute"),
    ("root/music/j3/licences.json", "compute"),
]


@pytest.mark.parametrize("path,role", ROLE_SAMPLES)
def test_role_of(path, role):
    assert pr.role_of(path) == role


def test_every_role_pattern_is_exercised():
    for rx, role in pr.ROLE_OF:
        assert any(re.search(rx, p) and r == role for p, r in ROLE_SAMPLES), rx


VIA_SAMPLES = [
    ("G1", "file"), ("factcheck", "file"), ("G3", "file"), ("G3 bn", "file"), ("G2", "cli"), ("G5", "cli"),
    ("G5 bn", "cli"), ("ESTIMATE", "cli"), ("confirm style", "cli"), ("pick job-7", "cli"), ("promo bn", "cli"),
    ("waive film-01,x", "cli"), ("fix story.hook_recap", "cli"), ("fix sound.loudness", "cli"), ("film", "cli"),
    ("approve s01", "cli"), ("approve bn s01", "cli"), ("review stills", "file"), ("order en 1", "stub"),
    ("narration", "stub"), ("Write the paper edit of scene s01 (shots first)", "file"),
    ("Write specs/<scene>.stills.json for scene(s) s01, s02 (", "file"),
    ("The owner confirmed a score arc; write specs", "cli"),
    ("s01 was composed locally and the operator imports it (eav.cli", "cli"),
    ("the operator plans the bn film's episodes on its own timing", "cli"),
    ("the operator bundles the audio", "stub"), ("stills-job-3", "stub"),
]


@pytest.mark.parametrize("what,via", VIA_SAMPLES)
def test_via_of(what, via):
    assert pr.via_of(what) == via


# (what, the whole wait text, via): an operator's `what` is the first 60 characters of the wait it answers
VIA_TEXT_SAMPLES = [
    ("The operator writes the spoken closing words, exactly as the",
     "The operator writes the spoken closing words, exactly as the narrator speaks them", "file"),
    ("closing", "The operator writes the spoken closing words", "file"),
    ("as_imported", "film-01: the owner watches the whole film", "stub"),
    ("Write specs/s01.music.json (the operator's creative inpu",
     "Write specs/s01.music.json (the operator's creative input). The owner confirmed a score arc: the operator's "
     "own command writes its specs", "cli"),
    ("Write specs/s01.music.json (the operator's creative inpu",
     "Write specs/s01.music.json (the operator's creative input).", "file"),
    ("bn (AI translation): Every scene is accepted: the operator b",
     "bn (AI translation): Every scene is accepted: the operator bundles the audio (eav.cli bundle-audio)", "stub"),
    ("bn (AI translation): the operator plans the bn film's episod",
     "bn (AI translation): the operator plans the bn film's episodes on its own timing", "cli"),
]


@pytest.mark.parametrize("what,text,via", VIA_TEXT_SAMPLES)
def test_via_of_reads_the_whole_wait(what, text, via):
    assert pr.via_of(what, text) == via   # "closing" and "as_imported" are their own acts: the text is not read


def test_via_of_ignores_a_text_the_what_does_not_start():
    assert pr.via_of("G2", "Write specs/s01.music.json. The owner confirmed a score arc") == "cli"
    assert pr.via_of("bn (AI translation): the operator b") is None   # truncated, no text: unclassified


def test_via_unknown_is_none_and_every_pattern_used():
    assert pr.via_of("something nobody scripted") is None
    samples = [*VIA_SAMPLES, *((t if t.startswith(w) else w, v) for w, t, v in VIA_TEXT_SAMPLES)]
    for rx, via in pr.VIA:
        assert any(re.search(rx, w) and v == via for w, v in samples), rx
    assert {v for _, v in pr.VIA} == {"cli", "file", "stub"}


# ---------------------------------------------------------------- hidden acts
def test_hidden_acts():
    rows = [{"run": 3, "acts": [
        {"actor": "operator", "what": "w", "wrote": ["p/the-slug/film/film-01/episode-names.json",
                                                    "p/the-slug/specs/s01.stills.json", "p/the-slug/record.json"]},
        {"actor": "owner", "what": "G3", "wrote": ["docs/OWNER_TASKS.md"]}]},
        {"run": 1, "acts": [{"actor": "harness", "what": "as_imported", "wrote": ["r/film_clips/j/clips/a.mp4"]}]},
        {"run": 2, "acts": []}]
    assert pr.hidden_acts(rows, "the-slug") == [
        (1, "harness", "r/film_clips/j/clips/a.mp4", "compute"),
        (3, "operator", "p/<SLUG>/film/film-01/episode-names.json", "root")]
    assert pr.hidden_acts(rows)[1][2] == "p/the-slug/film/film-01/episode-names.json"


# ---------------------------------------------------------------- classify / category
def row(on, gate=None, nxt="", acts=(), **kw):
    return {"stage": "x", "gate": gate, "waiting_on": on, "next": nxt, "acts": [dict(a) for a in acts], **kw}


def act(actor, what):
    return {"actor": actor, "what": what, "via": pr.via_of(what), "wrote": []}


@pytest.mark.parametrize("r", [
    *[row("owner", g, acts=[act("owner", g)]) for g in ("G1", "G2", "G3", "G5", "G6")],
    row("owner", None, "make-confirm --root r --slot style --record --sha " + "a" * 64, [act("owner", "confirm style")]),
    row("owner", None, "film-estimate --root r --record", [act("owner", "ESTIMATE")]),
    row("reviewer", "G4", "plan-shots --scene s01 --approve", [act("reviewer", "approve s01")]),
    row("reviewer", "G1", "fact-check", [act("reviewer", "factcheck")]),
])
def test_designed(r):
    assert pr.classify(r) == "designed-gate" and pr.category(r) is None


def test_handoffs():
    assert pr.classify(row("root", None, "root voices order 1", [act("root", "order en 1")])) == "handoff-root"
    assert pr.classify(row("root", None, "root reviews 2 batch(es) of stills (1, 2;")) == "handoff-root"
    assert pr.classify(row("compute", None, "waiting on modal")) == "handoff-compute"
    assert pr.category(row("compute")) is None


def test_hitm_pick_is_owner_but_not_designed():
    r = row("owner", None, "eav.cli pick --root r --job j", [act("owner", "pick j")])
    assert pr.classify(r) == "hitm" and pr.category(r) == "owner:pick"


HITM = [
    ("Write the paper edit of scene s01 from timing", "paper-edit"),
    ("Write specs/<scene>.stills.json for scene(s) s01 (", "specs:stills"),
    ("Write specs/<scene>.film_clips.json for scene(s) s01 (", "specs:film_clips"),
    ("Write specs/s01.music.json", "specs:music"),
    ("s01 was composed locally here; operator imports it (eav.cli import j --root r --from f)", "import:local-music"),
    ("the operator plans the bn film's episodes on its own timing (eav.cli episodes --root c --film 1 --plan)",
     "episodes:plan"),
    ("the operator bundles the audio", "bundle-audio"),
]


@pytest.mark.parametrize("text,cat", HITM)
def test_hitm_categories(text, cat):
    r = row("operator", None, text, [act("operator", text[:60])])
    assert pr.classify(r) == "hitm" and pr.category(r) == cat
    assert cat in pr.HITM_CATEGORIES


@pytest.mark.parametrize("text", ["step done; nobody waits on it", "This run stopped after 12 stages; run eav make again"])
def test_rerun(text):
    r = row("operator", None, text)
    assert pr.classify(r) == "rerun" and pr.category(r) == "rerun"


def test_operator_act_on_rerun_text_is_hitm():
    r = row("operator", None, "nobody waits on it", [act("operator", "Write the paper edit of scene s01")])
    assert pr.classify(r) == "hitm"


def test_setup():
    for cat in ("setup:orchestrate", "setup:title-caps"):
        r = row("operator", setup=cat)
        assert pr.classify(r) == "setup" and pr.category(r) == cat
    assert pr.classify(row("root", setup="setup:title-caps")) == "setup"


def test_unknown_waiter_fails_loudly():
    with pytest.raises(ValueError):
        pr.classify(row("nobody"))


def test_every_class_is_reachable():
    got = {pr.classify(r) for r in [row("owner", "G1"), row("root"), row("compute"), row("operator", None, "x"),
                                    row("operator", None, "nobody waits on it"), row("operator", setup="setup:orchestrate")]}
    assert got == set(pr.CLASSES)


# ---------------------------------------------------------------- the tables
def test_gaps_keys_are_the_category_set():
    assert set(pr.GAPS) == set(pr.HITM_CATEGORIES) and len(pr.HITM_CATEGORIES) == len(set(pr.HITM_CATEGORIES))
    # the two root setup categories the real walk shows beyond the plan's table (P6 Task 5 findings)
    assert {"setup:rates", "setup:roster"} <= set(pr.HITM_CATEGORIES)


def test_standins_keys_match_the_plan():
    assert set(pr.STANDINS) == {"runner:cue", "runner:film", "runner:qc", "runner:film-score", "runner:scene-voice",
                                "runner:score", "providers:eleven_order", "providers:compute", "harness:as_imported",
                                "actors:operator_bundles"}


def test_cannot_prove_is_the_plan_list():
    assert len(pr.CANNOT_PROVE) == 8 and len(set(pr.CANNOT_PROVE)) == 8


def _texts():
    yield from pr.GAPS.values()
    yield from pr.STANDINS.values()
    yield from pr.CANNOT_PROVE
    yield from (why for _, why in pr.AUTOMATION.values())
    yield from (why for _, why in pr.DESIGNED_TOUCHES.values())
    yield from (what for _, what, _, _, _ in pr.FINDINGS)


def test_texts_are_non_empty():
    assert all(isinstance(t, str) and t.strip() for t in _texts())


def test_texts_carry_no_date_path_sha_or_title():
    seed = json.loads((FIX / "title_literals_pending.json").read_text("utf-8"))["seed"]
    forbidden = [s.casefold() for s in seed] + ["lantern", "ferry"]
    for t in _texts():
        assert not re.search(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w* \d{4}", t), t
        assert not re.search(r"(?<![\w`.])/[\w.-]+/|[A-Za-z]:\\|~/", t), t
        assert not re.search(r"\b[0-9a-f]{40,}\b", t), t
        assert not [f for f in forbidden if f in t.casefold()], t


# ---------------------------------------------------------------- setup rows (Task 5, reconciled with the real walk)
SETUP = [
    {"path": "production/audiovisual/rates.json", "role": "root", "why": "rates"},
    {"path": "production/audiovisual/allowance-ledger.json", "role": "harness", "why": "ledger"},
    {"path": "production/audiovisual/title-caps.json", "role": "root", "why": "caps"},
    {"path": "the-slug.json", "role": "harness", "why": "export"},
    {"path": "logo.png", "role": "operator", "why": "logo"},
    {"path": "end.png", "role": "operator", "why": "end card"},
    {"path": "production/audiovisual/the-slug/orchestrate.json", "role": "operator", "why": "frames"},
    {"path": "voices-elevenlabs.json", "role": "root", "why": "roster"},
]


def test_setup_rows_are_the_operator_and_root_placements():
    rows = pr.setup_rows(SETUP, "mx")
    assert [(r["leg"], r["run"], r["waiting_on"], r["setup"], r["lang"]) for r in rows] == [
        ("mx", 0, "root", "setup:rates", None), ("mx", 0, "root", "setup:title-caps", None),
        ("mx", 0, "operator", "setup:orchestrate", None), ("mx", 0, "operator", "setup:orchestrate", None),
        ("mx", 0, "operator", "setup:orchestrate", None), ("mx", 0, "root", "setup:roster", None)]
    assert all(pr.classify(r) == "setup" and pr.category(r) == r["setup"] and r["acts"] == [] for r in rows)
    assert [r["next"] for r in rows][:2] == ["rates", "caps"]


def test_setup_category_of_an_unknown_operator_file_fails_loudly():
    with pytest.raises(ValueError):
        pr.setup_rows([{"path": "something-new.json", "role": "operator", "why": "?"}], "mx")


# ---------------------------------------------------------------- human touches per title
def test_human_touches_counts_each_actor_once_per_wait():
    rows = [
        *pr.setup_rows(SETUP, "mx"),
        row("owner", "G1", "evidence", [act("owner", "G1")], run=1),
        row("owner", "G1", "evidence", [], run=2),                    # the same wait printed again: one touch
        row("owner", None, "make-confirm --root r --slot style --record", [act("owner", "confirm style")], run=3),
        row("operator", None, "The operator writes the spoken closing words", [act("operator", "closing")], run=4),
        row("reviewer", "G4", "plan-shots --scene s01 --approve", [act("reviewer", "approve s01")], run=5),
        row("root", None, "root voices order 1", [act("root", "order en 1")], run=6),
        row("compute", None, "Modal request", [act("compute", "job-1")], run=7),
        row("owner", None, "eav.cli pick --root r --job j", [act("owner", "pick j")], run=8),
        row("operator", None, "step done; nobody waits on it", [], run=9),
        row("operator", None, "Write specs/<scene>.stills.json for scene(s) s01 (", [
            {**act("operator", "Write specs/<scene>.stills.json for scene(s) s01 ("),
             "wrote": ["p/film/film-01/episode-names.json", "p/specs/s01.stills.json"]}], run=10),
        row("owner", "G1", "evidence", [act("owner", "G1")], run=11),  # not consecutive with run 2: a new touch
    ]
    assert pr.human_touches(rows) == {"owner designed": 3, "owner hitm": 1, "reviewer": 1, "root": 1, "compute": 1,
                                      "operator": 2, "rerun": 1, "setup": 6, "hidden": 1}
    assert pr.human_touches([]) == dict.fromkeys(pr.TOUCH_BUCKETS, 0)


def test_human_touches_hidden_counts_a_person_once_per_act():
    r = row("operator", None, "the operator plans the bn film's episodes", [
        {**act("operator", "x"), "wrote": ["p/episode-names.json", "p/quality/episode-review-01.json",
                                            "p/music/j/a.wav"]}], run=38)
    assert pr.human_touches([r])["hidden"] == 1   # root's names and turn review in one act; compute media is no person


# ---------------------------------------------------------------- automation verdicts and findings (Task 7)
def test_every_category_has_an_automation_verdict():
    assert set(pr.AUTOMATION) == set(pr.HITM_CATEGORIES)
    assert {v for v, _ in [*pr.AUTOMATION.values(), *pr.DESIGNED_TOUCHES.values()]} <= set(pr.VERDICTS)
    assert set(pr.DESIGNED_TOUCHES) <= set(pr.TOUCH_BUCKETS)


def test_findings_ids_are_unique_and_statused():
    ids = [f[0] for f in pr.FINDINGS]
    assert len(ids) == len(set(ids))
    assert all(f[4].startswith((pr.FIXED_EAV, pr.FIXED_FIXTURE, pr.OPEN, pr.RULED)) for f in pr.FINDINGS)


def test_shows_marks_an_unexpected_observation():
    assert pr._shows(True, True) == "yes" and pr._shows(False, False) == "no" and pr._shows(3, None) == "3"
    assert "NOT as expected" in pr._shows(False, True)
