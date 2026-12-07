"""`eav evolve`: the bounded, resumable build -> critique -> retro -> tune driver, on synthetic roots with a fake runner
that records every argv (nothing is built, called, spent or published)."""
import copy
import itertools
import json

import pytest

from eav import choose_policy, evolve
from eav.record import Record

FILM = 1
SERIAL = itertools.count()      # every critique report differs, as a real one does (round numbers, sha256)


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
            if s.get("norun"):
                return s.get("crit_exit", 2), ""
            if s.get("same"):      # a rerun that changes nothing: the report is byte-identical, but a round ran
                Record.load(self.root).event("critique", "round", {"round": 9, "target": "film-01", "verdict": "open"})
                return s.get("crit_exit", 2), ""
            rem = [{"id": f"b{i}", "severity": "blocker"} for i in range(s.get("blockers", 0))]
            rem += [{"id": f"m{i}", "severity": "major"} for i in range(s.get("majors", 0))]
            rem += [{"id": "n", "severity": "minor"}]
            path = self.root / "make" / "critique" / "report.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"call": next(SERIAL), "stop": {"reason": s.get("stop", "round_limit"), "detail": "d"},
                                        "verdict": "met" if s.get("stop") == "met" else "open", "remaining": rem}))
            if s.get("score") is not None:
                Record.load(self.root).event("quality", "film_scored", {"target": "film-01", "score": s["score"]})
            return s.get("crit_exit", 2), ""
        return 0, ""

    def step(self):
        return self.script[min(self.round, len(self.script) - 1)]

    def commands(self):
        return [a[0] for a in self.argvs]


@pytest.fixture
def root(tmp_path):
    Record.create(tmp_path, "t", {})
    return tmp_path


def state(root, film=FILM):
    return json.loads((root / "evolve" / "state.json").read_text())["films"][str(film)]


def test_stops_met_when_no_blockers_and_score_at_least_80(root):
    fake = Fake(root, [{"blockers": 2, "majors": 1, "score": 70.0}, {"stop": "met", "score": 82.0}])
    assert evolve.evolve(root, FILM, fake) == "met"
    assert len(state(root)["rounds"]) == 2 and state(root)["stop"] == "met"
    # critique says met but the film score is under the gate: not met
    root2 = root / "b"
    Record.create(root2, "t", {})
    low = Fake(root2, [{"stop": "met", "score": 79.0}])
    assert evolve.evolve(root2, FILM, low, max_rounds=1) == "round_limit"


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


def test_old_shape_or_invalid_state_starts_fresh_with_a_note(root):
    (root / "evolve").mkdir()
    (root / "evolve" / "state.json").write_text(json.dumps({"schema": "eav.evolve-state/1", "film": 1, "rounds": []}))
    assert evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}])) == "met"
    assert any("older shape" in n for n in state(root)["notes"])
    # a round entry without gain/flat is not resumed (never a KeyError)
    doc = json.loads((root / "evolve" / "state.json").read_text())
    del doc["films"]["1"]["rounds"][0]["gain"]
    (root / "evolve" / "state.json").write_text(json.dumps(doc))
    assert evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}])) == "met"
    assert len(state(root)["rounds"]) == 1 and any("this film damaged" in n for n in state(root)["notes"])
    doc["films"]["1"]["rounds"][0]["gain"] = True
    del doc["films"]["1"]["flat"]
    (root / "evolve" / "state.json").write_text(json.dumps(doc))
    assert evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}])) == "met"


def test_state_is_per_film_and_switching_films_keeps_other_counts(root):
    assert evolve.evolve(root, 2, Fake(root, [{"blockers": 3}, {"blockers": 2}]), max_rounds=2) == "round_limit"
    assert evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}])) == "met"
    assert len(state(root, 2)["rounds"]) == 2 and len(state(root, FILM)["rounds"]) == 1
    assert set(json.loads((root / "evolve" / "state.json").read_text())["films"]) == {"1", "2"}
    again = Fake(root, [{"blockers": 1}])
    assert evolve.evolve(root, 2, again, max_rounds=2) == "round_limit" and again.argvs == []     # film 2 still counts 2
    assert len(state(root, FILM)["rounds"]) == 1


def test_no_progress_counts_flat_rounds_across_a_restart(root):
    flat = {"blockers": 2, "score": 50.0}
    assert evolve.evolve(root, FILM, Fake(root, [{"blockers": 3, "score": 50.0}, flat]), max_rounds=2) == "round_limit"
    assert state(root)["flat"] == 0
    assert evolve.evolve(root, FILM, Fake(root, [flat, flat]), max_rounds=5) == "no_progress"
    assert [r["gain"] for r in state(root)["rounds"]] == [True, True, False, False]


def test_waiting_modal_request_stops_needs_root_uncounted(root):
    text = ("  s1 compute: Modal request production/audiovisual/modal-requests/j1.json is requested (the modal-jobs "
            "workflow runs it from a push to the integration line)\nSummary: x")
    fake = Fake(root, [{"orch": (0, text)}, {"blockers": 1, "score": 50.0}])
    assert evolve.evolve(root, FILM, fake) == "needs_root"
    st = state(root)
    assert st["requests"] == ["production/audiovisual/modal-requests/j1.json"] and st["flat"] == 0
    assert st["rounds"][0]["gain"] is None and "critique-loop" not in fake.commands()
    assert any("root pushes" in n for n in st["notes"])
    # a later run, the request pushed and done: the round is judged and the waiting round was never counted
    assert evolve.evolve(root, FILM, Fake(root, [{"blockers": 1, "score": 50.0}]), max_rounds=1) == "round_limit"
    assert state(root)["requests"] == [] and len(state(root)["rounds"]) == 2


def test_stale_or_failed_critique_report_is_not_scored(root):
    fake = Fake(root, [{"blockers": 1, "score": 50.0}, {"norun": True}])
    assert evolve.evolve(root, FILM, fake, max_rounds=5) == "needs_root"       # round 2 left round 1's report in place
    st = state(root)
    assert st["rounds"][1]["gain"] is None and st["flat"] == 0 and any("unchanged" in n for n in st["notes"])
    bad = root / "x"
    Record.create(bad, "t", {})
    assert evolve.evolve(bad, FILM, Fake(bad, [{"blockers": 1, "crit_exit": 1}]), max_rounds=5) == "needs_root"
    assert "retro" not in Fake(bad, []).commands() and state(bad)["rounds"][0]["gain"] is None


def test_evolve_itself_issues_only_its_three_templates(root):
    # Claims only what evolve's own runner calls show: the argv evolve builds are the three TEMPLATES shapes. What
    # orchestrate and critique-loop run inside their own steps is bounded by their own allow-lists, not by this test.
    fake = Fake(root, [{"blockers": 2, "score": 50.0}, {"blockers": 1, "score": 60.0}, {"blockers": 0, "score": 70.0}])
    evolve.evolve(root, FILM, fake)
    assert fake.argvs and set(fake.commands()) <= set(evolve.ALLOWED)
    assert not set(fake.commands()) & set(evolve.SPEND)
    assert all("--approve" not in a and "--by" not in a for a in fake.argvs)
    for a in fake.argvs:
        evolve.check_argv(a)                                       # each one is a TEMPLATES shape


def test_real_runner_returns_the_whole_output(root, monkeypatch):
    class P:
        returncode, stdout, stderr = 0, "".join(f"line {i}\n" for i in range(90)) + "Colab batch p.md handed over; x\n", ""
    monkeypatch.setattr(evolve.subprocess, "run", lambda *a, **k: P())
    code, text = evolve.real_runner(["orchestrate", "--root", str(root), "--run"])
    assert code == 0 and text.startswith("line 0") and evolve._COLAB.search(text)


@pytest.mark.parametrize("argv", [["modal-request", "j1"], ["eleven", "x"], ["modal-run", "j"], ["job", "--spec", "s"],
                                  ["orchestrate", "--root", "r", "--run", "--approve"], ["social"], [],
                                  ["orchestrate", "--root", "r", "--run", "--override-fail", "x"],
                                  ["critique-loop", "--root", "r", "--film", "1", "--max-rounds", "9"],
                                  ["retro", "--root", "r", "--film", "1", "--by", "owner"], ["orchestrate", "--root"]])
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
    note = next(n for n in state(root)["notes"] if "version 1 -> 2" in n)
    assert ".agents/skills/earnalism-audiovisual/references/choose-policy.json" in note and "choose --backtest" in note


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


def test_accepted_change_next_line_names_both_copies(root, policy_file, capsys):
    _ledger(root)
    code = evolve.run(root, FILM, runner=Fake(root, [{"stop": "met", "score": 90.0}]), backtest=lambda p: 0.8,
                      policy_path=policy_file)
    out = capsys.readouterr().out
    assert code == 0 and "a policy change was accepted" in out and "choose --backtest" in out
    assert "skills/earnalism-audiovisual/references/choose-policy.json to .agents/skills/" in out


def test_default_backtest_without_owner_picks_is_unavailable_with_a_reason(root):
    notes = []
    assert evolve.default_backtest(root, notes.append)(choose_policy.load_policy()) is None
    assert notes and "no owner picks" in notes[0]


def test_default_backtest_catches_data_errors_only(root, monkeypatch):
    from eav import choose_backtest, choose_decide
    unit = type("U", (), {"key": "j/k"})()
    monkeypatch.setattr(choose_backtest, "_units", lambda cli, rec: ([("j", "k", {"candidate": 1}, unit)], []))
    monkeypatch.setattr(choose_backtest, "_quorum", lambda u, p: True)
    pol, notes = choose_policy.load_policy(), []

    def boom(units, policy):
        raise choose_decide.ReviewError("review of another request")
    monkeypatch.setattr(choose_backtest, "judge_sets", boom)
    assert evolve.default_backtest(root, notes.append)(pol) is None and "ReviewError" in notes[0]
    monkeypatch.setattr(choose_backtest, "judge_sets", lambda units, policy: (_ for _ in ()).throw(RuntimeError("bug")))
    with pytest.raises(RuntimeError):
        evolve.default_backtest(root, notes.append)(pol)
    monkeypatch.setattr(choose_backtest, "judge_sets", lambda units, policy: [{"name": "j/k", "owner": 1, "judge": 1}])
    assert evolve.default_backtest(root)(pol) == 1.0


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
def test_cmd_evolve_maps_bad_input_to_stop(tmp_path):
    from argparse import Namespace
    from eav import cli
    for ns in (Namespace(root=tmp_path, film=1, max_rounds=0), Namespace(root=tmp_path / "none", film=1, max_rounds=1)):
        with pytest.raises(cli.Stop):
            cli.cmd_evolve(ns)


def test_cli_wiring():
    from eav import cli
    assert "evolve" in cli.COMMANDS and "evolve" in cli.SELF_NEXT
    args = cli._parser().parse_args(["evolve", "--root", "r", "--film", "2", "--max-rounds", "2"])
    assert args.command == "evolve" and args.film == 2 and args.max_rounds == 2



# --- the final fix wave ----------------------------------------------------------------------
def test_a_stills_pick_wait_stops_needs_root_naming_the_choose_scope(root, capsys):
    text = ("Ran 2 step(s).\ns1 stills_pick (waiting on owner): pick the stills of scene s1 (contact sheets "
            "stills/stills-0003/, stills/stills-0004/). x\nSummary: y")
    fake = Fake(root, [{"orch": (0, text)}, {"blockers": 1, "score": 50.0}])
    assert evolve.evolve(root, FILM, fake) == "needs_root"
    st = state(root)
    assert "critique-loop" not in fake.commands() and "retro" not in fake.commands()
    assert st["rounds"][0]["gain"] is None and st["flat"] == 0 and st["requests"] == []
    assert st["picks"] == [f"choose --root {root} --job stills-0003", f"choose --root {root} --job stills-0004"]
    assert any("choose" in n and "stills-0003" in n for n in st["notes"])
    evolve.run(root, FILM, runner=Fake(root, [{"orch": (0, text)}]))
    out = capsys.readouterr().out
    assert "Next: a pick waits: root runs" in out and "--job stills-0003" in out and "--job stills-0004" in out


def test_a_pick_that_is_not_the_owners_yet_does_not_stop_it(root):
    waiting_for_a_fix_round = "s1 stills_pick (waiting on nobody): waiting for the film's automatic still fix round"
    fake = Fake(root, [{"orch": (0, waiting_for_a_fix_round), "blockers": 1, "score": 50.0}])
    assert evolve.evolve(root, FILM, fake, max_rounds=1) == "round_limit" and "critique-loop" in fake.commands()


def test_a_clip_pick_wait_stops_needs_root_naming_the_shot(root):
    text = ("s1 scene_film (waiting on operator): film exited 1: Import the film_clips job for it (eav job film_clips) "
            "or name the take in clip-picks.json\nSummary: y")
    fake = Fake(root, [{"orch": (1, text)}])
    assert evolve.evolve(root, FILM, fake) == "needs_root"
    st = state(root)
    assert "critique-loop" not in fake.commands()
    assert len(st["picks"]) == 1 and f"choose --root {root} --film {FILM} --shot s1/" in st["picks"][0]


def test_a_clip_pick_wait_names_the_shots_with_several_takes(root, monkeypatch):
    from eav import cli
    items = {k: {"job_id": "j", "item": {"key": k, "shot": n, **({"continue_from": c} if c else {})}}
             for k, n, c in (("s1-1", 1, None), ("s1-2", 1, None), ("s1-3", 2, None), ("s1-4", 3, None),
                             ("s1-5", 3, None), ("s2-1", 1, None), ("s2-2", 1, None))}
    monkeypatch.setattr(cli, "_film_clip_items", lambda rec, t: items)
    film_dir = root / "film" / "film-01"
    film_dir.mkdir(parents=True)
    (film_dir / "clip-picks.json").write_text(json.dumps({"s1/3": "s1-4"}))      # shot 3 is already picked
    text = "s1 scene_film (waiting on operator): film exited 1: name the take in clip-picks.json"
    assert evolve.evolve(root, FILM, Fake(root, [{"orch": (1, text)}])) == "needs_root"
    assert state(root)["picks"] == [f"choose --root {root} --film {FILM} --shot s1/1"]


def test_an_identical_critique_report_after_a_real_round_is_scored(root):
    fake = Fake(root, [{"blockers": 1, "score": 50.0}, {"same": True}])
    evolve.evolve(root, FILM, fake, max_rounds=2)
    st = state(root)
    assert st["rounds"][1]["gain"] is not None and st["rounds"][1]["stop"] != "needs_root"
    assert not any("unchanged" in n for n in st["notes"])


def test_a_critique_loop_that_wrote_nothing_is_not_scored_and_says_so_plainly(root):
    evolve.evolve(root, FILM, Fake(root, [{"blockers": 1, "score": 50.0}, {"norun": True}]), max_rounds=5)
    note = next(n for n in state(root)["notes"] if "unchanged" in n)
    assert "no new critique round" in note and "not scored" in note


@pytest.mark.parametrize("field,bad", [("requests", None), ("requests", "x"), ("requests", [3]), ("baseline", None),
                                       ("baseline", "x"), ("baseline", [1]), ("baseline", {"open": "many", "score": 1})])
def test_a_hand_edited_requests_or_baseline_starts_fresh_with_a_note(root, field, bad):
    assert evolve.evolve(root, FILM, Fake(root, [{"blockers": 2, "score": 50.0}]), max_rounds=1) == "round_limit"
    doc = json.loads((root / "evolve" / "state.json").read_text())
    doc["films"]["1"][field] = bad
    (root / "evolve" / "state.json").write_text(json.dumps(doc))
    assert evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}])) == "met"
    st = state(root)
    assert len(st["rounds"]) == 1 and any("this film damaged" in n for n in st["notes"])


def test_the_tooling_row_is_logged_before_the_policy_is_saved(root, policy_file, monkeypatch):
    _ledger(root)
    seen = {}
    real = choose_policy.save_policy

    def spy(policy, path=None):
        seen["rows_before_save"] = (root / "decisions.jsonl").read_text() if (root / "decisions.jsonl").exists() else ""
        return real(policy, path)
    monkeypatch.setattr(choose_policy, "save_policy", spy)
    evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}]), backtest=lambda p: 0.8, policy_path=policy_file)
    assert '"kind": "tooling"' in seen["rows_before_save"] or '"kind":"tooling"' in seen["rows_before_save"]
    assert choose_policy.load_policy(policy_file)["version"] == 2


def test_a_failed_policy_save_logs_that_the_change_was_not_applied(root, policy_file, monkeypatch):
    _ledger(root)
    before = policy_file.read_text()

    def broken(policy, path=None):
        raise RuntimeError("disk full")
    monkeypatch.setattr(choose_policy, "save_policy", broken)
    with pytest.raises(RuntimeError):
        evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}]), backtest=lambda p: 0.8, policy_path=policy_file)
    rows = [json.loads(l) for l in (root / "decisions.jsonl").read_text().splitlines()]
    assert [r["kind"] for r in rows] == ["tooling", "outcome"]
    assert rows[1]["outcome"] == "not_applied" and rows[1]["what"] == "NOT applied: " + rows[0]["what"]
    assert "disk full" in rows[1]["evidence"]
    assert policy_file.read_text() == before and choose_policy.load_policy(policy_file)["version"] == 1


def test_a_crash_after_the_policy_was_saved_keeps_the_mirror_reminder(root, policy_file, monkeypatch, capsys):
    _ledger(root)
    real = evolve._atomic
    calls = []

    def crash_after_the_round(path, doc):
        calls.append(path)
        if len(calls) >= 2:               # the start-of-run write went through; the end-of-round write is lost
            raise RuntimeError("crash")
        return real(path, doc)
    monkeypatch.setattr(evolve, "_atomic", crash_after_the_round)
    with pytest.raises(RuntimeError):
        evolve.evolve(root, FILM, Fake(root, [{"stop": "met", "score": 90.0}]), backtest=lambda p: 0.8, policy_path=policy_file)
    monkeypatch.setattr(evolve, "_atomic", real)
    assert choose_policy.load_policy(policy_file)["version"] == 2
    assert evolve.run(root, FILM, runner=Fake(root, [{"stop": "met", "score": 90.0}]), backtest=lambda p: None,
                      policy_path=policy_file) == 0
    out = capsys.readouterr().out
    assert "a policy change was accepted" in out and "choose --backtest" in out
    assert any("version 1" in n and "version 2" in n and "mirror" in n for n in state(root)["notes"])
