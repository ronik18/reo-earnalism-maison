"""`eav evolve`: the bounded, resumable driver of build -> critique -> retro -> tune (spec, Phase B).

    evolve(root, film, runner, max_rounds=3) -> one of STOPS        run_round(rec, film, runner, state) -> the round

A round runs `orchestrate --run`, `critique-loop` and `retro` through `runner(argv) -> (exit code, output)`, reads the
result from disk (make/critique/report.json and the film's latest film-score event), and may accept one bounded policy
change (policy_tune, only when the backtest does not get worse). Gain = fewer open blocker and major findings, the film
score breaking a tie; two rounds without gain stop it. Target = FILM_QUALITY_MIN (80) with none open. State is
<root>/evolve/state.json, written atomically after every round and resumed on restart; a damaged file starts fresh with
a note. Only ALLOWED commands are ever issued; a SPEND command or an owner flag is refused before any runner sees it.
`met` is a measured state and approves nothing: the owner's watch (G5) stays."""
import json, math, os, re, tempfile
from pathlib import Path

from eav import choose_policy
from eav.record import Record

STOPS = ("met", "round_limit", "no_progress", "over_reserve_or_cap", "needs_owner", "needs_root")
ALLOWED = ("orchestrate", "critique-loop", "retro")
SPEND = ("modal-request", "modal-run", "modal-settle", "modal-fetch", "modal-replay", "modal-reconcile", "eleven",
         "job", "import", "social", "review", "pick", "film-score")   # a provider call, a spend, a booking or an owner act
REFUSED_FLAGS = ("--approve", "--by", "--reviewer", "--accept", "--override", "--feedback", "--reason", "--dry")
MAX_ROUNDS, FLAT_STOP, SCHEMA = 3, 2, "eav.evolve-state/1"
STATE = Path("evolve") / "state.json"
REPORT = Path("make") / "critique" / "report.json"        # critique.report_path, without importing the critique
CRITIQUE_STOPS = {"needs_owner": "needs_owner", "needs_root": "needs_root", "needs_operator": "needs_root",
                  "over_reserve_or_cap": "over_reserve_or_cap"}
_COLAB = re.compile(r"Colab batch prompt for the owner: (\S+)|Colab batch (\S+) handed over")


def check_argv(argv) -> None:
    """ValueError unless argv is an ALLOWED command without a SPEND name or an owner flag."""
    argv = [str(a) for a in argv]
    if not argv or argv[0] not in ALLOWED:
        raise ValueError(f"evolve runs only {', '.join(ALLOWED)}, never {argv[:1] or 'nothing'}"
                         + (" (a spend or owner command)" if argv[:1] and argv[0] in SPEND else ""))
    bad = [a for a in argv[1:] if a.split("=")[0] in REFUSED_FLAGS or a in SPEND]
    if bad:
        raise ValueError(f"evolve never passes {', '.join(bad)} (an owner decision or a spend)")


def _call(runner, argv) -> tuple:
    check_argv(argv)
    out = runner([str(a) for a in argv])
    return (out, "") if isinstance(out, int) else (int(out[0]), str(out[1] or ""))


def real_runner(argv) -> tuple:
    """Run `python3 -m eav.cli <argv>` (orchestrate's runner, imported lazily) for an ALLOWED command only."""
    check_argv(argv)
    from eav import orchestrate
    return orchestrate.subprocess_runner([str(a) for a in argv])


# --- state ---------------------------------------------------------------------------------------
def _atomic(path: Path, doc) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(doc, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _fresh(film, note=None) -> dict:
    return {"schema": SCHEMA, "film": film, "rounds": [], "flat": 0, "stop": None, "prompt": None,
            "policy_version": None, "notes": [note] if note else []}


def load_state(root, film) -> dict:
    path = Path(root) / STATE
    try:
        doc = json.loads(path.read_text("utf-8"))
    except FileNotFoundError:
        return _fresh(film)
    except (OSError, ValueError) as e:
        return _fresh(film, f"state file damaged ({type(e).__name__}); started fresh")
    if not (isinstance(doc, dict) and doc.get("schema") == SCHEMA and isinstance(doc.get("rounds"), list)
            and isinstance(doc.get("notes"), list)):
        return _fresh(film, "state file damaged (not an evolve state); started fresh")
    return doc if doc.get("film") == film else _fresh(film)


# --- measures ------------------------------------------------------------------------------------
def measure(root, film) -> dict:
    """{open: blocker + major findings (None when no critique report), score: the film's latest film-score or None,
    stop: the critique's own stop}."""
    from eav import cli
    root, target = Path(root), f"film-{int(film):02d}"
    ev = cli._latest_film_score(Record.load(root), target)
    score = ev.get("score") if ev else None
    score = float(score) if isinstance(score, (int, float)) and not isinstance(score, bool) and math.isfinite(score) else None
    try:
        rep = json.loads((root / REPORT).read_text("utf-8"))
        rem = [x for x in rep["remaining"] if isinstance(x, dict)]
        if rep.get("target") not in (None, target):
            raise ValueError("another film")
        return {"open": sum(x.get("severity") in ("blocker", "major") for x in rem), "score": score,
                "stop": (rep.get("stop") or {}).get("reason"), "met": rep.get("verdict") == "met"}
    except (OSError, ValueError, KeyError, TypeError):
        return {"open": None, "score": score, "stop": None, "met": False}


def gained(prev, cur) -> bool:
    """Fewer open blocker and major findings than `prev`, the film score higher on a tie. No earlier measure: a baseline."""
    if prev is None or prev.get("open") is None:
        return True
    if cur["open"] is None or cur["open"] > prev["open"]:
        return False
    if cur["open"] < prev["open"]:
        return True
    return cur["score"] is not None and (prev.get("score") is None or cur["score"] > prev["score"])


# --- tuning --------------------------------------------------------------------------------------
def default_backtest(root):
    """policy -> agreement rate of the judge with the owner's recorded stills picks (choose_backtest's units and the
    reviews on disk), or None when no set has its reviews or one cannot be judged."""
    def rate(policy):
        try:
            from eav import cli, choose_backtest, choose_run
            units, _ = choose_backtest._units(cli, cli._record(root))
            if not units:
                return None
            owner, judge = {}, {}
            for _job, key, own, u in units:
                if not choose_backtest._quorum(u, policy):
                    return None
                dec = choose_run._decide_unit(u, policy)[0]
                owner[u.key] = own["candidate"]
                judge[u.key] = int(dec.winner) if dec.status in ("pick", "only_eligible") and dec.winner is not None else None
            return choose_backtest.agreement(owner, judge)["rate"]
        except Exception:
            return None
    return rate


def _tune(root, state, backtest, policy_path) -> None:
    """Accept at most one bounded change per round, only when the backtest does not get worse; persist the policy
    (choose_policy.save_policy) and its `decide.py --kind tooling` row (decisions.jsonl)."""
    from eav import choose_apply, learn_ledger, policy_tune
    note = state["notes"].append
    try:
        policy = choose_policy.load_policy(policy_path)
        changes = policy_tune.propose(learn_ledger.read(root), policy)
        if not changes:
            return
        change, before = changes[0], backtest(policy)
        if before is None:
            return note(f"round {len(state['rounds']) + 1}: {len(changes)} policy change(s) proposed, none accepted: no backtest available")
        after = backtest(policy_tune.accept(change, policy, before, before))    # the candidate, for its backtest
        new = policy_tune.accept(change, policy, before, after) if after is not None else None
        if new is None:
            return note(f"{change['field']}: not accepted, the backtest could not be re-run")
        choose_policy.save_policy(new, policy_path)
        choose_apply._append_row(root, policy_tune.tooling_row(change, policy, new, before, after))
        state["policy_version"] = new["version"]
        note(f"policy version {policy['version']} -> {new['version']}: {change['field']} {change['old']} -> {change['new']}")
    except (policy_tune.TuningRefused, learn_ledger.LedgerError, choose_apply.ApplyError, ValueError, OSError) as e:
        note(f"policy tuning refused: {e}")


# --- the round and the loop ----------------------------------------------------------------------
def _counted(state) -> list:
    """The rounds that built and judged something (a round that only waited for the owner's Colab run is not one)."""
    return [r for r in state["rounds"] if r["gain"] is not None]


def run_round(rec, film, runner, state, *, backtest=None, policy_path=None) -> dict:
    """One round; appends it to state["rounds"] and returns it, with `stop` None or a name of STOPS."""
    root, n = Path(rec.root), len(state["rounds"]) + 1
    prev, rnd = (_counted(state) or [state.get("baseline")])[-1], {"n": n, "open": None, "score": None, "gain": None, "stop": None}
    state["rounds"].append(rnd)
    code, text = _call(runner, ["orchestrate", "--root", root, "--run"])
    colab = _COLAB.search(text)
    if colab:
        state["prompt"] = colab.group(1) or colab.group(2)
        rnd["stop"] = "needs_owner"
    elif code:
        rnd["stop"] = "over_reserve_or_cap" if code == 3 else "needs_root"
        state["notes"].append(f"round {n}: orchestrate exited {code}: {(text.strip().splitlines() or [''])[-1][:160]}")
    if rnd["stop"]:
        return rnd
    _call(runner, ["critique-loop", "--root", root, "--film", film, "--max-rounds", 2])    # 2: one fix round, then re-critique
    cur = measure(root, film)
    rnd.update(open=cur["open"], score=cur["score"], gain=gained(prev, cur))
    state["flat"] = 0 if rnd["gain"] else state["flat"] + 1
    if _call(runner, ["retro", "--root", root, "--film", film])[0]:
        state["notes"].append(f"round {n}: retro exited non-zero")
    _tune(root, state, backtest or default_backtest(root), policy_path)
    if cur["open"] is None:
        state["notes"].append(f"round {n}: critique-loop wrote no readable report")
        rnd["stop"] = "needs_root"
    elif cur["met"] and cur["open"] == 0 and cur["score"] is not None and cur["score"] >= _target():
        rnd["stop"] = "met"
    elif cur["stop"] in CRITIQUE_STOPS:
        rnd["stop"] = CRITIQUE_STOPS[cur["stop"]]
    elif state["flat"] >= FLAT_STOP:
        rnd["stop"] = "no_progress"
    return rnd


def _target() -> float:
    from eav import film_quality
    return film_quality.FILM_QUALITY_MIN


def evolve(root, film, runner, max_rounds: int = MAX_ROUNDS, *, backtest=None, policy_path=None) -> str:
    """Run rounds until one STOP; `max_rounds` counts the film's judged rounds across restarts. Returns the stop."""
    root, film = Path(root), int(film)
    if isinstance(max_rounds, bool) or not isinstance(max_rounds, int) or max_rounds < 1:
        raise ValueError(f"max_rounds must be a whole number of 1 or more, not {max_rounds!r}")
    state = load_state(root, film)
    if not state["rounds"]:
        base = measure(root, film)
        state["baseline"] = {"open": base["open"], "score": base["score"]}
    while True:
        if len(_counted(state)) >= max_rounds:
            state["stop"] = "round_limit"
            break
        rnd = run_round(Record.load(root), film, runner, state, backtest=backtest, policy_path=policy_path)
        state["stop"] = rnd["stop"] or ("round_limit" if len(_counted(state)) >= max_rounds else None)
        _atomic(root / STATE, state)
        if state["stop"]:
            break
    _atomic(root / STATE, state)
    return state["stop"]


def run(root, film, max_rounds=MAX_ROUNDS, runner=None) -> int:
    """`eav evolve`: print the stop and what to do next; the exit code is 0 for met, 2 otherwise."""
    from eav import cli
    stop = evolve(root, film, runner or real_runner, max_rounds)
    st = json.loads((Path(root) / STATE).read_text("utf-8"))
    last = st["rounds"][-1] if st["rounds"] else {}
    print(f"evolve film-{int(film):02d}: {len(st['rounds'])} round(s), stopped: {stop} (open blocker/major findings "
          f"{last.get('open')}, film score {last.get('score')}); state {Path(root) / STATE}")
    for note in st["notes"][-5:]:
        print(f"  note: {note}")
    nxt = {"met": "the owner watches the film (G5) with make/critique/report.json attached; evolve approves nothing",
           "needs_owner": f"the owner runs the Colab batch prompt {st.get('prompt') or '(see orchestrate)'}, imports it, "
                          f"then {cli.PROG} evolve --root {root} --film {int(film)}",
           "needs_root": f"root reads the notes and make/critique/report.json, then {cli.PROG} evolve --root {root} --film {int(film)}",
           "over_reserve_or_cap": "the owner decides the spend past the reserve or cap; nothing was built",
           "no_progress": "root reads make/critique/report.json: the same findings twice, so the fix route is not working",
           "round_limit": f"root reviews the rounds in {Path(root) / STATE}; a higher --max-rounds continues them"}[stop]
    print(f"Next: {nxt}")
    return 0 if stop == "met" else 2
