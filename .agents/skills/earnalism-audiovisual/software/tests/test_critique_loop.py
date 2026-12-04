"""eav critique (W3 core): the round report, root's judged review, the fix allowlist and the bounded loop's named stops.
Synthetic fixtures only (a temp root built by _rubricfix; fake checks and fake expectations), never production/audiovisual;
nothing is spent, posted or called: the runner is a fake that records each argv."""
import hashlib
import json
from pathlib import Path

import pytest

from eav import cli, critique
from eav.record import Record

from . import _rubricfix as rf

CONFIG = {"logo": "/x/logo.png", "end_card": "/x/end.png", "title": "T", "author": "A"}
ASK = "Is the picture premium?"
JUDGED = {"id": "picture.premium", "dimension": "picture", "how": "judged", "checks": ["judged:premium"],
          "label": False, "blocking": True, "ask": ASK}
MARGIN = {"id": "voice.audible", "dimension": "voice", "how": "machine", "checks": ["voice_music_margin"],
          "label": False, "blocking": True}


def _state(root):
    return json.loads((Path(root) / "fake-checks.json").read_text())


def _set(root, **st):
    p = Path(root) / "fake-checks.json"
    cur = json.loads(p.read_text()) if p.is_file() else {}
    cur.update(st)
    p.write_text(json.dumps(cur))


def checks_fn(root, film):
    """Fake W1: each check's status from <root>/fake-checks.json (a missing id is simply absent: not_run)."""
    out = []
    for cid, st in sorted(_state(root).items()):
        measured = st if isinstance(st, str) else st[1]
        out.append({"id": cid, "dimension": "x", "status": st if isinstance(st, str) else st[0],
                    "measured": measured, "threshold": "t", "evidence": ["qc/report.json"], "note": ""})
    return out


class Runner:
    """Records each argv; `on` maps a command name to a callable run when it is called (the fake fix)."""

    def __init__(self, on=None, code=0):
        self.calls, self.on, self.code = [], on or {}, code

    def __call__(self, argv):
        self.calls.append(list(argv))
        if argv[0] in self.on:
            self.on[argv[0]]()
        return self.code, ""


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "title"
    rf.build(r)
    return r


def _mp4_sha(root):
    return [a for a in Record.load(root).data["artifacts"] if a["kind"] == "film"][-1]["sha256"]


def write_review(root, n, verdict="pass", film_sha=None, check="judged:premium", ask=ASK, request_sha=None):
    req = critique.request_path(root, n)
    doc = {"schema": critique.REVIEW_SCHEMA, "reviewer": critique.REVIEWER, "film_sha256": film_sha or _mp4_sha(root),
           "request_sha256": request_sha or hashlib.sha256(req.read_bytes()).hexdigest(),
           "items": [{"check": check, "ask_sha256": critique.ask_sha256(ask), "verdict": verdict, "notes": "looked"}]}
    critique.review_path(root, n).write_text(json.dumps(doc), encoding="utf-8")


def judged_round_one(root, verdict="pass"):
    _set(root, voice_music_margin="pass")
    critique.run_round(root, 1, 1, judge=True, expectations=[JUDGED], checks_fn=checks_fn, config=CONFIG)
    write_review(root, 1, verdict)


# ------------------------------------------------------------------------------------------------ a round
def test_round_writes_findings_without_a_clock_and_journals(root):
    _set(root, voice_music_margin=["fail", "s1 20 dB"])
    a = critique.run_round(root, 1, 1, expectations=[MARGIN], checks_fn=checks_fn, config=CONFIG)
    raw = critique.findings_path(root, 1).read_bytes()
    b = critique.run_round(root, 1, 1, expectations=[MARGIN], checks_fn=checks_fn, config=CONFIG)
    assert critique.findings_path(root, 1).read_bytes() == raw and a["sha256"] == b["sha256"]
    doc = json.loads(raw)
    assert doc["schema"] == critique.SCHEMA and doc["verdict"] == "open" and '"at":' not in raw.decode()
    (f,) = doc["findings"]
    assert f["id"] == "voice.audible:voice_music_margin" and f["severity"] == "blocker"
    assert f["fix"]["kind"] == "auto" and f["fix"]["action"] == "remix" and f["fix"]["within_reserve"] is True
    assert [a[0] for a in f["fix"]["argv"]] == ["cue", "cue", "film", "qc", "film-score"]
    assert set(f["fix"]) >= {"kind", "action", "command", "est_usd", "within_reserve"}
    assert [e["result"] for e in Record.load(root).data["events"] if e["stage"] == "critique"] == ["round", "round"]


def test_not_run_never_passes(root):
    _set(root, voice_music_margin="pass")
    doc = critique.evaluate(root, 1, 1, expectations=[MARGIN, JUDGED], checks_fn=checks_fn, config=CONFIG)
    assert doc["verdict"] == "open" and doc["by_expectation"]["picture.premium"]["status"] == "not_run"
    (f,) = doc["findings"]
    assert f["status"] == "not_run" and f["fix"]["kind"] == "root"
    _set(root, voice_music_margin="advisory")   # an advisory check is never a pass either
    doc = critique.evaluate(root, 1, 1, expectations=[MARGIN], checks_fn=checks_fn, config=CONFIG)
    assert doc["by_expectation"]["voice.audible"]["status"] == "not_run" and doc["verdict"] == "open"
    _set(root, voice_music_margin="pass")
    doc = critique.evaluate(root, 1, 1, expectations=[{**MARGIN, "checks": ["caption_cps"]}], checks_fn=checks_fn,
                            config=CONFIG)   # a check that did not run at all
    assert doc["findings"][0]["status"] == "not_run" and doc["verdict"] == "open"


def test_judge_request_and_root_review_binding(root):
    judged_round_one(root)
    req = json.loads(critique.request_path(root, 1).read_text())
    assert req["schema"] == critique.REQUEST_SCHEMA and req["checklist"][0]["ask_sha256"] == critique.ask_sha256(ASK)
    assert {"opening", "closing", "transitions"} <= set(req["transcript"]) and req["answer"]["writer"] == "root only"
    doc = critique.evaluate(root, 1, 2, expectations=[JUDGED], checks_fn=checks_fn, config=CONFIG)
    assert doc["verdict"] == "met"
    # bound to the cut, the request and the question: any of them changed and the review no longer counts
    for kw in ({"film_sha": "0" * 64}, {"request_sha": "1" * 64}, {"ask": "another question"}):
        write_review(root, 1, **kw)
        doc = critique.evaluate(root, 1, 2, expectations=[JUDGED], checks_fn=checks_fn, config=CONFIG)
        assert doc["by_expectation"]["picture.premium"]["status"] == "not_run", kw
    write_review(root, 1)
    bad = json.loads(critique.review_path(root, 1).read_text())
    bad["reviewer"] = "someone-else"
    critique.review_path(root, 1).write_text(json.dumps(bad))
    assert critique.evaluate(root, 1, 2, expectations=[JUDGED], checks_fn=checks_fn, config=CONFIG)["verdict"] == "open"


# ------------------------------------------------------------------------------------------------ the loop
def test_loop_fails_then_fixes_then_met(root):
    judged_round_one(root)
    _set(root, voice_music_margin=["fail", "s1 20 dB"])
    run = Runner(on={"qc": lambda: _set(root, voice_music_margin="pass")})
    rep = critique.loop(root, 1, expectations=[MARGIN, JUDGED], checks_fn=checks_fn, config=CONFIG, runner=run)
    assert rep["stop"]["reason"] == "met" and rep["verdict"] == "met"
    assert [e["round"] for e in rep["rounds"]] == [2, 3]
    assert rep["rounds"][0]["findings"] == ["voice.audible:voice_music_margin"] and rep["rounds"][1]["findings"] == []
    assert [c[0] for c in run.calls] == ["cue", "cue", "film", "qc", "film-score"]
    assert [f["argv"][0] for f in rep["rounds"][0]["fixes"]] == [c[0] for c in run.calls]
    assert json.loads(critique.report_path(root).read_text()) == rep
    assert (critique.round_dir(root, 2) / "fixes.json").is_file()
    ev = Record.load(root).data["events"]
    assert [e["detail"]["argv"][0] for e in ev if e["stage"] == "orchestrate" and e["result"] == "step_finished"] == \
        ["cue", "cue", "film", "qc", "film-score"]   # journalled as orchestrate journals its own steps
    assert [e["detail"]["reason"] for e in ev if e["stage"] == "critique" and e["result"] == "stopped"] == ["met"]
    assert "approval" in rep["note"] and "never an approval" in rep["stop"]["detail"]


def test_no_progress_stop(root):
    _set(root, voice_music_margin=["fail", "s1 20 dB"])
    run = Runner()
    rep = critique.loop(root, 1, expectations=[MARGIN], checks_fn=checks_fn, config=CONFIG, runner=run)
    assert rep["stop"]["reason"] == "no_progress" and len(rep["rounds"]) == 2 and len(run.calls) == 5


def test_round_limit_stop(root):
    both = {**MARGIN, "checks": ["voice_music_margin", "transition_gaps"]}
    _set(root, voice_music_margin=["fail", "a"], transition_gaps="pass")
    run = Runner(on={"qc": lambda: _set(root, voice_music_margin="pass", transition_gaps=["fail", "b"])})
    rep = critique.loop(root, 1, max_rounds=2, expectations=[both], checks_fn=checks_fn, config=CONFIG, runner=run)
    assert rep["stop"]["reason"] == "round_limit" and [e["round"] for e in rep["rounds"]] == [1, 2]
    assert rep["remaining"][0]["id"] == "voice.audible:transition_gaps"
    with pytest.raises(ValueError):
        critique.loop(root, 1, max_rounds=0, expectations=[both], checks_fn=checks_fn, config=CONFIG, runner=run)


RUBRIC = {"id": "picture.quality", "dimension": "picture", "how": "machine", "checks": ["rubric_report"],
          "label": False, "blocking": True}


def test_over_reserve_stop_builds_nothing(root, monkeypatch):
    _set(root, rubric_report=["fail", "blocked: picture.shot_scores"])
    monkeypatch.setattr(critique, "regen_route", lambda f: {
        "argv": None, "within_reserve": False, "est_cu": None, "over": True,
        "why": "film-01: reserve used: stub-stills-f01-r1 would forecast 9.00 CU"})
    run = Runner()
    rep = critique.loop(root, 1, expectations=[RUBRIC], checks_fn=checks_fn, config=CONFIG, runner=run)
    assert rep["stop"]["reason"] == "over_reserve_or_cap" and "reserve used" in rep["stop"]["detail"]
    assert run.calls == [] and rep["rounds"][0]["fixes"] == []
    assert critique.EXIT[rep["stop"]["reason"]] == 3


def test_regenerate_inside_the_reserve_runs_orchestrates_fix_step_then_waits(root, monkeypatch):
    _set(root, rubric_report=["fail", "blocked: picture.shot_scores, motion.clips_gate"])
    argv = ["job", "stills", "--root", str(root), "--film", "1", "--rates", "/x/rates.json", "--spec", "s.json",
            "--job-id", "stub-stills-f01-r1", "--within-reserve", "e" * 64]
    monkeypatch.setattr(critique, "regen_route", lambda f: {"argv": argv, "within_reserve": True, "est_cu": 1.5,
                                                            "why": "stub-stills-f01-r1: the fix of 2 shot(s)"})
    run = Runner()
    rep = critique.loop(root, 1, expectations=[RUBRIC], checks_fn=checks_fn, config=CONFIG, runner=run)
    assert run.calls == [argv] and rep["stop"]["reason"] == "needs_operator" and "waits for compute" in rep["stop"]["detail"]
    assert rep["cost"]["est_cu"] == 1.5 and rep["rounds"][0]["cost"]["est_usd"] == 0.0


def test_owner_needed_stop(root):
    judged_round_one(root, verdict="fail")
    owner = {**JUDGED, "id": "packaging.appeal", "dimension": "packaging"}
    rep = critique.loop(root, 1, expectations=[JUDGED, owner], checks_fn=checks_fn, config=CONFIG, runner=Runner())
    # picture.premium failed (owner), packaging.appeal has no review of its question id -> root; owner first
    assert rep["stop"]["reason"] == "needs_owner" and "root" in rep["stop"]["detail"]
    _set(root, shot_length_band=["fail", "median 9 s"])
    pace = {**MARGIN, "id": "picture.pace", "dimension": "picture", "checks": ["shot_length_band"]}
    rep = critique.loop(root, 1, expectations=[pace], checks_fn=checks_fn, config=CONFIG, runner=Runner())
    assert rep["stop"]["reason"] == "needs_operator" and "plan-shots" in rep["stop"]["detail"]


def test_a_cap_or_failed_fix_stops(root):
    _set(root, voice_music_margin=["fail", "s1"])
    rep = critique.loop(root, 1, expectations=[MARGIN], checks_fn=checks_fn, config=CONFIG, runner=Runner(code=3))
    assert rep["stop"]["reason"] == "over_reserve_or_cap" and len(rep["rounds"][-1]["fixes"]) == 1
    rep = critique.loop(root, 1, expectations=[MARGIN], checks_fn=checks_fn, config=CONFIG, runner=Runner(code=1))
    assert rep["stop"]["reason"] == "needs_operator" and "failed" in rep["stop"]["detail"]


# ------------------------------------------------------------------------------------------------ labels and the allowlist
def test_label_items_are_never_auto_fixed_or_waived(root):
    lab = {**MARGIN, "id": "labels.mix", "dimension": "labels", "label": True}
    lab2 = {**RUBRIC, "id": "labels.ai", "dimension": "labels", "label": True}
    _set(root, voice_music_margin=["fail", "s1"], rubric_report=["fail", "blocked: label.disclosure"])
    doc = critique.evaluate(root, 1, 1, expectations=[lab, lab2], checks_fn=checks_fn, config=CONFIG)
    assert [f["fix"]["kind"] for f in doc["findings"]] == ["root", "root"]
    assert all(f["fix"]["argv"] == [] and f["severity"] == "blocker" for f in doc["findings"])
    assert "waive" not in json.dumps(doc["findings"]).replace("never waives", "")
    run = Runner()
    rep = critique.loop(root, 1, expectations=[lab, lab2], checks_fn=checks_fn, config=CONFIG, runner=run)
    assert run.calls == [] and rep["stop"]["reason"] == "needs_root"
    # a rubric fail with a label item among others is root's too, never the regenerate route
    _set(root, rubric_report=["fail", "blocked: picture.shot_scores, label.licences"])
    doc = critique.evaluate(root, 1, 1, expectations=[RUBRIC], checks_fn=checks_fn, config=CONFIG)
    assert doc["findings"][0]["fix"]["kind"] == "root"


@pytest.mark.parametrize("argv", [
    ["modal-request", "j", "--root", "r", "--colab-units", "0"],
    ["job", "stills", "--root", "r", "--job-id", "x-r3"],                  # a job outside the reserve route
    ["episodes", "--root", "r", "--film", "1", "--approve", "--by", "o"],  # an owner flag
    ["episodes", "--root", "r", "--film", "1", "--plan"],
    ["shot-score", "--root", "r", "--film", "1"],
    ["plan-shots", "--root", "r"],
    ["review", "--root", "r"]])
def test_the_allowlist_refuses(argv):
    with pytest.raises(ValueError):
        critique.check_argv(argv)


def test_the_allowlist_accepts_the_fix_routes():
    for argv in (["cue", "--root", "r", "--scene", "s1", "--stems", "m"], ["qc", "--root", "r"],
                 ["film-score", "film-01", "--root", "r"], ["episodes", "--root", "r", "--film", "1", "--score"],
                 ["job", "stills", "--root", "r", "--within-reserve", "e" * 64],
                 ["shot-score", "--root", "r", "--film", "1", "--fix-spec", "--kind", "stills", "--round", "1"]):
        critique.check_argv(argv)


def test_remix_without_a_film_config_is_the_operators(root):
    _set(root, voice_music_margin=["fail", "s1"])
    doc = critique.evaluate(root, 1, 1, expectations=[MARGIN], checks_fn=checks_fn, config={})
    assert doc["findings"][0]["fix"]["kind"] == "operator" and "orchestrate.json needs" in doc["findings"][0]["fix"]["command"]


def test_regen_route_fails_closed_on_an_unreadable_scan(root):
    f = critique._Film(root, 1, {})
    route = critique.regen_route(f)
    assert route["argv"] is None and route["within_reserve"] is False


# ------------------------------------------------------------------------------------------------ the commands
def test_cli_round_and_loop(root, capsys):
    assert cli.main(["critique", "--root", str(root), "--round", "1", "--judge"]) == 0
    out = capsys.readouterr().out
    assert "Round 1: open" in out and "Next: " in out and out.count("Next:") == 1
    assert critique.findings_path(root, 1).is_file() and critique.request_path(root, 1).is_file()
    rc = cli.main(["critique-loop", "--root", str(root), "--max-rounds", "2"])
    out = capsys.readouterr().out
    assert rc in (2, 3) and "Stopped: " in out and critique.report_path(root).is_file()
    assert cli.main(["critique", "--root", str(root), "--loop", "--round", "4"]) == 2   # refused, said once
