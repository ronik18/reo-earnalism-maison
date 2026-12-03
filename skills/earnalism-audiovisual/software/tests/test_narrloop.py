"""narrloop, the words part: a pure check over supplied transcripts. NOT RUN is never a pass."""
import pytest

from eav import narrloop, voicecheck
from eav import makestate

PLAN = {"takes": [{"take_id": "t1", "text": "the quick brown fox"}, {"take_id": "t2", "text": "jumps over the lazy dog"}],
        "frames": []}
SHA = {"t1": "aa" * 32, "t2": "bb" * 32}


def tr(t1="the quick brown fox", t2="jumps over the lazy dog", sha=SHA):
    return {"t1": {"sha256": sha["t1"], "text": t1}, "t2": {"sha256": sha["t2"], "text": t2}}


def calibrated(median=0.02):
    return voicecheck.with_words({}, {f"x{i}": median for i in range(voicecheck.WORDS_MIN_TAKES)})


def test_words_fail_over_calibrated_threshold():
    prof = calibrated()
    limit, prov = voicecheck.words_threshold(prof)
    assert not prov
    out = narrloop.words_flags(tr(t2="completely different words here"), PLAN, SHA, prof)
    assert out["provisional"] is False
    assert out["run"]["t2"] > limit and "t2" in out["fail"] and out["listen"] == []
    assert out["run"]["t1"] == 0.0 and "t1" not in out["fail"]


def test_words_within_margin_does_not_fail():
    out = narrloop.words_flags(tr(), PLAN, SHA, calibrated())
    assert out["fail"] == {} and out["not_run"] == []


def test_words_provisional_is_listen_not_redo():
    few = voicecheck.with_words({}, {f"x{i}": 0.0 for i in range(voicecheck.WORDS_MIN_TAKES - 1)})
    for prof in ({}, few):
        out = narrloop.words_flags(tr(t2="completely different words here"), PLAN, SHA, prof)
        assert out["provisional"] is True and out["fail"] == {} and out["listen"] == ["t2"]


def test_missing_transcript_is_not_run_never_pass():
    out = narrloop.words_flags({"t1": tr()["t1"]}, PLAN, SHA, calibrated())
    assert out["not_run"] == ["t2"] and "t2" not in out["run"] and "t2" not in out["fail"]
    none = narrloop.words_flags({}, PLAN, SHA, calibrated())
    assert none["run"] == {} and none["not_run"] == ["t1", "t2"]
    nosha = narrloop.words_flags(tr(), PLAN, {}, calibrated())
    assert nosha["run"] == {} and nosha["not_run"] == ["t1", "t2"]


def test_transcript_for_other_bytes_is_not_run():
    other = {"t1": "cc" * 32, "t2": SHA["t2"]}
    out = narrloop.words_flags(tr(sha=other), PLAN, SHA, calibrated())
    assert out["not_run"] == ["t1"] and "t1" not in out["run"] and "t2" in out["run"]


def test_whole_transcripts_document_is_accepted():
    doc = {"schema": voicecheck.TRANSCRIPT_SCHEMA, "takes": tr()}
    assert narrloop.words_flags(doc, PLAN, SHA, calibrated())["run"] == {"t1": 0.0, "t2": 0.0}


def test_words_due_from_rates_only():
    assert narrloop.words_due({}) is False
    assert narrloop.words_due({"eleven_redo_share": 0.1}) is False
    assert narrloop.words_due(None) is False
    assert narrloop.words_due({"asr": 1}) is True


def test_actions_equal_makestate():
    assert tuple(narrloop.ACTIONS) == makestate.NARRATION_ACTIONS


def test_no_asr_or_network_in_module():
    import ast, inspect
    names = {n.id for n in ast.walk(ast.parse(inspect.getsource(narrloop))) if isinstance(n, ast.Name)}
    mods = {a.name.split(".")[0] for n in ast.walk(ast.parse(inspect.getsource(narrloop)))
            if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    assert not ({"subprocess", "urllib", "requests", "socket", "http"} & (names | mods))
