"""`eav evolve`: the bounded, resumable build -> critique -> retro -> tune driver, on synthetic roots with a fake runner
that records every argv (nothing is built, called, spent or published)."""
import copy
import json

import pytest

from eav import choose_policy, evolve
from eav.record import Record

FILM = 1


class Fake:
    """A runner: records each argv; `script[i]` describes critique round i (blockers, majors, score, stop, orch)."""

    def __init__(self, root, script):
        self.root, self.script, self.argvs, self.round = root, list(script), [], -1

    def __call__(self, argv):
        self.argvs.append(list(argv))
        if argv[0] == "orchestrate":
            self.round += 1
            orch = self.step().get("orch", (0, "Ran 0 step(s)."))
            return orch
        if argv[0] == "critique-loop":
            s = self.step()
            rem = [{"id": f"b{i}", "severity": "blocker"} for i in range(s.get("blockers", 0))]
            rem += [{"id": f"m{i}", "severity": "major"} for i in range(s.get("majors", 0))]
            rem += [{"id": "n", "severity": "minor"}]
            path = self.root / "make" / "critique" / "report.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"stop": {"reason": s.get("stop", "round_limit"), "detail": "d"},
                                        "verdict": "met" if s.get("stop") == "met" else "open", "remaining": rem}))
            if s.get("score") is not None:
                Record.load(self.root).event("quality", "film_scored", {"target": "film-01", "score": s["score"]})
            return 2, ""
        return 0, ""

    def step(self):
        return self.script[min(self.round, len(self.script) - 1)]

    def commands(self):
        return [a[0] for a in self.argvs]


@pytest.fixture
def root(tmp_path):
    Record.create(tmp_path, "t", {})
    return tmp_path


def state(root):
    return json.loads((root / "evolve" / "state.json").read_text())


def test_stops_met_when_no_blockers_and_score_at_least_80(root):
    fake = Fake(root, [{"blockers": 2, "majors": 1, "score": 70.0}, {"stop": "met", "score": 82.0}])
    assert evolve.evolve(root, FILM, fake) == "met"
    assert len(state(root)["rounds"]) == 2 and state(root)["stop"] == "met"
    # critique says met but the film score is under the gate: not met
    root2 = root / "b"
    Record.create(root2, "t", {})
    low = Fake(root2, [{"stop": "met", "score": 79.0}])
    assert evolve.evolve(root2, FILM, low, max_rounds=1) != "met"


def test_stops_no_progress_after_two_flat_rounds(root):
    fake = Fake(root, [{"blockers": 1, "majors": 2, "score": 60.0}, {"blockers": 1, "majors": 2, "score": 60.0},
                       {"blockers": 1, "majors": 2, "score": 59.0}])
    assert evolve.evolve(root, FILM, fake, max_rounds=5) == "no_progress"
    assert len(state(root)["rounds"]) == 3      # round 1 sets the baseline, rounds 2 and 3 are flat


def test_score_breaks_a_tie_on_equal_counts(root):
    fake = Fake(root, [{"blockers": 1, "score": 60.0}, {"blockers": 1, "score": 61.0}, {"blockers": 1, "score": 62.0}])
    assert evolve.evolve(root, FILM, fake, max_rounds=3) == "round_limit"


def test_stops_round_limit_at_three(root):
    fake = Fake(root, [{"blockers": 5, "score": 50.0}, {"blockers": 4, "score": 50.0}, {"blockers": 3, "score": 50.0},
                       {"blockers": 2, "score": 50.0}])
    assert evolve.evolve(root, FILM, fake) == "round_limit"
    assert fake.commands().count("orchestrate") == 3 and fake.commands().count("critique-loop") == 3
    assert evolve.evolve(root, FILM, fake) == "round_limit" and fake.commands().count("orchestrate") == 3   # no 4th


def test_colab_job_needed_stops_needs_owner(root):
    text = "Ran 1 step(s).\nSummary: x\nColab batch prompt for the owner: codex-prompts/owner-colab-batch-3.md"
    fake = Fake(root, [{"orch": (0, text)}])
    assert evolve.evolve(root, FILM, fake) == "needs_owner"
    assert state(root)["prompt"] == "codex-prompts/owner-colab-batch-3.md"
    assert "critique-loop" not in fake.commands()          # nothing to critique until the owner has run it


def test_waiting_colab_batch_without_a_new_prompt_line_still_needs_owner(root):
    text = "  s1 waiting: j1: Colab batch codex-prompts/owner-colab-batch-2.md handed over; import its results"
    assert evolve.evolve(root, FILM, Fake(root, [{"orch": (0, text)}])) == "needs_owner"
    assert state(root)["prompt"] == "codex-prompts/owner-colab-batch-2.md"


@pytest.mark.parametrize("stop,want", [("needs_owner", "needs_owner"), ("needs_root", "needs_root"),
                                       ("needs_operator", "needs_root"),
                                       ("over_reserve_or_cap", "over_reserve_or_cap")])
def test_critique_stops_map_to_the_named_stops(root, stop, want):
    assert evolve.evolve(root, FILM, Fake(root, [{"blockers": 1, "stop": stop}])) == want


def test_orchestrate_cap_and_failure(root):
    assert evolve.evolve(root, FILM, Fake(root, [{"orch": (3, "a cap stopped it")}])) == "over_reserve_or_cap"
    other = root / "o"
    Record.create(other, "t", {})
    assert evolve.evolve(other, FILM, Fake(other, [{"orch": (2, "another orchestrate holds the root")}])) == "needs_root"


def test_state_resumes_after_restart(root):
    fake = Fake(root, [{"blockers": 5, "score": 50.0}, {"blockers": 4, "score": 50.0}, {"blockers": 3, "score": 50.0}])
    assert evolve.evolve(root, FILM, fake, max_rounds=1) == "round_limit"
    assert len(state(root)["rounds"]) == 1
    again = Fake(root, [{"blockers": 3, "score": 50.0}, {"blockers": 2, "score": 50.0}])   # a new process
    assert evolve.evolve(root, FILM, again, max_rounds=3) == "round_limit"
    assert [r["n"] for r in state(root)["rounds"]] == [1, 2, 3] and again.commands().count("orchestrate") == 2


def test_damaged_or_absent_state_starts_fresh_with_a_note(root):
    (root / "evolve").mkdir()
    (root / "evolve" / "state.json").write_text("{not json")
    assert evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}])) == "met"
    assert any("damaged" in n for n in state(root)["notes"])
    assert not list((root / "evolve").glob("*.tmp")) and not list((root / "evolve").glob(".*tmp"))


def test_state_of_another_film_is_not_resumed(root):
    assert evolve.evolve(root, 2, Fake(root, [{"blockers": 1}]), max_rounds=1) == "round_limit"
    assert evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}])) == "met"
    assert state(root)["film"] == FILM and len(state(root)["rounds"]) == 1


def test_never_calls_provider(root):
    fake = Fake(root, [{"blockers": 2, "score": 50.0}, {"blockers": 1, "score": 60.0}, {"blockers": 0, "score": 70.0}])
    evolve.evolve(root, FILM, fake)
    assert fake.argvs and set(fake.commands()) <= set(evolve.ALLOWED)
    assert not set(fake.commands()) & set(evolve.SPEND)
    assert all("--approve" not in a and "--by" not in a for a in fake.argvs)


@pytest.mark.parametrize("argv", [["modal-request", "j1"], ["eleven", "x"], ["modal-run", "j"], ["job", "--spec", "s"],
                                  ["orchestrate", "--root", "r", "--run", "--approve"], ["social"], []])
def test_spend_and_unlisted_commands_are_refused_before_any_runner(root, argv):
    fake = Fake(root, [{}])
    with pytest.raises(ValueError):
        evolve.check_argv(argv)
    with pytest.raises(ValueError):
        evolve._call(fake, argv)
    assert fake.argvs == []
    with pytest.raises(ValueError):
        evolve.real_runner(argv)


# --- policy tuning inside a round ------------------------------------------------------------
def _ledger(root, n=4, version=1):
    path = root / "learning" / "ledger.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [{"scope": "stills-j/s1", "key": f"s1-{i}", "decided_at": f"2026-12-0{i}T00:00:00+00:00", "overruled": True,
             "rework": True, "scores": {d: 3.5 for d in choose_policy.DIMENSIONS}, "winner": 1,
             "policy_version": version, "status": "observed", "defects": [], "superseded": False} for i in range(1, n + 1)]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


@pytest.fixture
def policy_file(tmp_path_factory):
    path = tmp_path_factory.mktemp("pol") / "choose-policy.json"
    path.write_text(json.dumps(choose_policy.load_policy()))
    return path


def test_accepted_change_persists_policy_and_tooling_row(root, policy_file):
    _ledger(root)
    seen = []
    fake = Fake(root, [{"stop": "met", "score": 90.0}])
    stop = evolve.evolve(root, FILM, fake, backtest=lambda p: seen.append(p["version"]) or 0.8, policy_path=policy_file)
    assert stop == "met"
    new = choose_policy.load_policy(policy_file)
    assert new["version"] == 2 and new["margin"] == pytest.approx(0.5)
    rows = [json.loads(l) for l in (root / "decisions.jsonl").read_text().splitlines()]
    assert [r["kind"] for r in rows] == ["tooling"] and "version 1 -> version 2" in rows[0]["what"]
    assert "retro" in fake.commands() and seen == [1, 2]
    assert state(root)["policy_version"] == 2


def test_worse_backtest_or_no_backtest_changes_nothing(root, policy_file):
    _ledger(root)
    before = policy_file.read_text()
    evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}]),
                  backtest=lambda p: 0.9 if p["version"] == 1 else 0.5, policy_path=policy_file)
    assert policy_file.read_text() == before and not (root / "decisions.jsonl").exists()
    assert any("backtest" in n for n in state(root)["notes"])
    other = root / "n"
    Record.create(other, "t", {})
    _ledger(other)
    evolve.evolve(other, FILM, Fake(other, [{"stop": "met", "score": 90.0}]), backtest=lambda p: None, policy_path=policy_file)
    assert policy_file.read_text() == before


def test_default_backtest_without_owner_picks_is_unavailable(root):
    assert evolve.default_backtest(root)(choose_policy.load_policy()) is None


def test_save_policy_validates_and_is_atomic(tmp_path):
    path = tmp_path / "p.json"
    pol = copy.deepcopy(choose_policy.load_policy())
    choose_policy.save_policy(pol, path)
    assert choose_policy.load_policy(path) == pol and [p.name for p in tmp_path.iterdir()] == ["p.json"]
    pol["weights"]["story"] = 0.9
    with pytest.raises(ValueError):
        choose_policy.save_policy(pol, path)
    assert choose_policy.load_policy(path)["weights"]["story"] != 0.9


# --- the command ----------------------------------------------------------------------------
def test_cli_wiring():
    from eav import cli
    assert "evolve" in cli.COMMANDS and "evolve" in cli.SELF_NEXT
    args = cli._parser().parse_args(["evolve", "--root", "r", "--film", "2", "--max-rounds", "2"])
    assert args.command == "evolve" and args.film == 2 and args.max_rounds == 2
