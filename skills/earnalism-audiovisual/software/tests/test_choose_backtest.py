"""`choose --backtest`: the judge run blind over the owner's historical picks, and the state file that gates stills
apply. Synthetic records only; reviewers are fakes."""
import json

import pytest

from eav import choose_backtest, choose_run
from tests.test_choose_cli import add_key, review, run
from tests.test_pick_decided_by import make_job

JOB = "stills-0001"


def pick_file(root, job, n, choices, **extra):
    path = root / "picks" / f"{job}.pick-{n}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"job_id": job, "choices": {k: {"candidate": c} for k, c in choices.items()}, **extra}))
    return path


def record(root):
    from eav.record import Record
    return Record.load(root)


def sets_of(root):
    return {(j, k): p["candidate"] for j, k, p in choose_backtest.historical_sets(record(root))}


def test_only_multi_candidate_owner_picks_counted(tmp_path):
    make_job(tmp_path, key="s1-1", cands=(1, 2, 3))
    add_key(tmp_path, JOB, "s1-2", cands=(1, 2))
    add_key(tmp_path, JOB, "s1-3", cands=(1,))
    pick_file(tmp_path, JOB, 1, {"s1-1": 2, "s1-2": 1, "s1-3": 1})
    assert sets_of(tmp_path) == {(JOB, "s1-1"): 2}
    assert {(j, k) for j, k, _ in choose_backtest.historical_sets(record(tmp_path), min_candidates=2)} \
        == {(JOB, "s1-1"), (JOB, "s1-2")}


def test_autonomous_picks_excluded(tmp_path):
    make_job(tmp_path, key="s1-1", cands=(1, 2, 3))
    add_key(tmp_path, JOB, "s1-2", cands=(1, 2, 3))
    pick_file(tmp_path, JOB, 1, {"s1-1": 3})
    pick_file(tmp_path, JOB, 2, {"s1-1": 3, "s1-2": 1}, decided_by="root-autonomous")
    assert sets_of(tmp_path) == {(JOB, "s1-1"): 3}
    # a job whose only pick file is autonomous contributes nothing
    pick_file(tmp_path, JOB, 1, {"s1-2": 2}, decided_by="root-autonomous")
    assert sets_of(tmp_path) == {}


def test_agreement_rate_and_disagreements():
    got = choose_backtest.agreement({"a": 1, "b": 2, "c": 3, "d": 1}, {"a": 1, "b": 3, "c": 3})
    assert (got["n"], got["agree"], got["rate"]) == (4, 2, 0.5)
    assert got["disagreements"] == [{"key": "b", "owner": 2, "judge": 3}, {"key": "d", "owner": 1, "judge": None}]
    assert choose_backtest.agreement({}, {})["rate"] == 0.0


@pytest.mark.parametrize("agree,enabled", [(69, False), (70, True), (71, True)])
def test_state_file_enabled_only_at_70_percent_or_better(tmp_path, agree, enabled):
    owner = {f"k{i}": 1 for i in range(100)}
    judge = {k: (1 if i < agree else 2) for i, k in enumerate(owner)}
    result = choose_backtest.agreement(owner, judge)
    state = choose_backtest.state_for(result, policy_version=3)
    assert state == {"stills_apply_enabled": enabled, "backtest_rate": agree / 100, "n": 100, "policy_version": 3}
    path = choose_backtest.write_state(tmp_path, state)
    assert path == tmp_path / "choose" / "choose-state.json"
    assert choose_run._state_enabled(tmp_path)[0] is enabled


def test_fewer_than_five_sets_reports_low_confidence():
    result = choose_backtest.agreement({f"k{i}": 1 for i in range(4)}, {f"k{i}": 1 for i in range(4)})
    assert result["rate"] == 1.0
    assert choose_backtest.low_confidence(result) is True
    assert choose_backtest.state_for(result, policy_version=1)["stills_apply_enabled"] is False
    five = choose_backtest.agreement({f"k{i}": 1 for i in range(5)}, {f"k{i}": 1 for i in range(5)})
    assert choose_backtest.low_confidence(five) is False
    assert choose_backtest.state_for(five, policy_version=1)["stills_apply_enabled"] is True


# --- the command, end to end ------------------------------------------------------------------------
def build(root, owner_picks):
    """Five keys of three candidates each; the owner picked candidate owner_picks[i] for key s1-<i+1>."""
    make_job(root, key="s1-1", cands=(1, 2, 3))
    for i in range(2, 6):
        add_key(root, JOB, f"s1-{i}", cands=(1, 2, 3))
    pick_file(root, JOB, 1, {f"s1-{i + 1}": c for i, c in enumerate(owner_picks)})


def scope(root, i):
    return root / "choose" / "backtest" / JOB / f"s1-{i}"


def test_backtest_waits_for_reviews_and_writes_nothing(tmp_path, capsys):
    build(tmp_path, [1, 2, 3, 1, 2])
    rc, out = run(capsys, "--root", tmp_path, "--backtest")
    assert rc == 0
    assert all((scope(tmp_path, i) / "request.json").is_file() for i in range(1, 6))
    assert not (tmp_path / "choose" / "choose-state.json").exists()
    assert not (tmp_path / "choose" / "backtest" / "report.json").exists()
    assert out.count("Next:") == 1 and "Waiting for reviews on 5 of 5" in out and "s1-3" in out
    text = "".join(p.read_text() for i in range(1, 6) for p in [scope(tmp_path, i) / "request.json"])
    assert "owner" not in text and "pick-" not in text and "picks/" not in text
    # partly reviewed: still nothing written
    review(scope(tmp_path, 1), 1, "ada", best="1")
    rc, out = run(capsys, "--root", tmp_path, "--backtest")
    assert rc == 0 and not (tmp_path / "choose" / "choose-state.json").exists()


@pytest.mark.parametrize("owner,enabled,agree", [([1, 2, 3, 1, 2], True, 5), ([1, 2, 1, 2, 3], False, 2)])
def test_backtest_rate_written_to_state_after_reviews(tmp_path, capsys, owner, enabled, agree):
    build(tmp_path, owner)
    run(capsys, "--root", tmp_path, "--backtest")
    best = [1, 2, 3, 1, 2]       # the reviewers pick these candidates
    for i in range(1, 6):
        review(scope(tmp_path, i), 1, "ada", best=str(best[i - 1]))
        review(scope(tmp_path, i), 2, "bo", best=str(best[i - 1]))
        review(scope(tmp_path, i), 3, "cy", role="devils_advocate", best=str(best[i - 1]))
    rc, out = run(capsys, "--root", tmp_path, "--backtest")
    assert rc == 0, out
    state = json.loads((tmp_path / "choose" / "choose-state.json").read_text())
    assert state == {"stills_apply_enabled": enabled, "backtest_rate": agree / 5, "n": 5, "policy_version": 1}
    report = json.loads((tmp_path / "choose" / "backtest" / "report.json").read_text())
    assert report["n"] == 5 and report["agree"] == agree and report["low_confidence"] is False
    assert len(report["disagreements"]) == 5 - agree
    assert report["sets"][0]["owner"] == owner[0] and "owner" not in (scope(tmp_path, 1) / "request.json").read_text()
    assert out.count("Next:") == 1


def test_backtest_with_few_sets_is_low_confidence_and_disabled(tmp_path, capsys):
    make_job(tmp_path, key="s1-1", cands=(1, 2, 3))
    pick_file(tmp_path, JOB, 1, {"s1-1": 2})
    run(capsys, "--root", tmp_path, "--backtest")
    review(scope(tmp_path, 1), 1, "ada", best="2")
    review(scope(tmp_path, 1), 2, "bo", best="2")
    rc, out = run(capsys, "--root", tmp_path, "--backtest")
    assert rc == 0, out
    state = json.loads((tmp_path / "choose" / "choose-state.json").read_text())
    assert state == {"stills_apply_enabled": False, "backtest_rate": 1.0, "n": 1, "policy_version": 1}
    assert json.loads((tmp_path / "choose" / "backtest" / "report.json").read_text())["low_confidence"] is True
    assert "low confidence" in out


def test_backtest_refuses_other_scope_flags(tmp_path, capsys):
    make_job(tmp_path)
    rc, out = run(capsys, "--root", tmp_path, "--backtest", "--job", JOB)
    assert rc == 2 and "STOP" in out
