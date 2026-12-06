"""`eav evolve`: the bounded, resumable driver of build -> critique -> retro -> tune (spec, Phase B).

    evolve(root, film, runner, max_rounds=3) -> one of STOPS        run_round(rec, film, runner, state) -> the round

A round runs `orchestrate --run`, `critique-loop` and `retro` through `runner(argv) -> (exit code, output)`, reads the
result from disk (make/critique/report.json and the film's latest film-score event), and may accept one bounded policy
change (policy_tune, only when the backtest does not get worse). Gain = fewer open blocker and major findings, the film
score breaking a tie; two rounds without gain stop it. Target = FILM_QUALITY_MIN (80) with none open. State is
<root>/evolve/state.json, {"films": {"<film>": {...}}} (other films' entries are kept), written atomically after every
round and resumed on restart; a damaged, old-shape or invalid entry starts fresh with a note. Only the three argv shapes
in TEMPLATES are ever issued. Modal filing within caps is orchestrate's existing route and evolve never pushes: a filed
request that waits stops the round as needs_root (root pushes it), uncounted. A critique report that did not change, or a
critique-loop that failed, is never scored. `met` is a measured state and approves nothing: the owner's watch (G5) stays."""
import hashlib, json, math, os, re, subprocess, sys, tempfile
from pathlib import Path

from eav import choose_policy
from eav.record import Record

STOPS = ("met", "round_limit", "no_progress", "over_reserve_or_cap", "needs_owner", "needs_root")
ALLOWED = ("orchestrate", "critique-loop", "retro")
TEMPLATES = (("orchestrate", "--root", None, "--run"),                                  # None: the root (or film) slot
             ("critique-loop", "--root", None, "--film", None, "--max-rounds", "2"),
             ("retro", "--root", None, "--film", None))
SPEND = ("modal-request", "modal-run", "modal-settle", "modal-fetch", "modal-replay", "modal-reconcile", "eleven",
         "job", "import", "social", "review", "pick", "film-score")   # a provider call, a spend, a booking or an owner act
REFUSED_FLAGS = ("--approve", "--by", "--reviewer", "--accept", "--override", "--override-fail", "--feedback", "--reason",
                 "--dry")
MAX_ROUNDS, FLAT_STOP, SCHEMA = 3, 2, "eav.evolve-state/2"
STATE = Path("evolve") / "state.json"
REPORT = Path("make") / "critique" / "report.json"        # critique.report_path, without importing the critique
CRITIQUE_EXIT = (0, 2, 3)                                  # critique.EXIT's values: any other exit is a failed run
CRITIQUE_STOPS = {"needs_owner": "needs_owner", "needs_root": "needs_root", "needs_operator": "needs_root",
                  "over_reserve_or_cap": "over_reserve_or_cap"}
_COLAB = re.compile(r"Colab batch prompt for the owner: (\S+)|Colab batch (\S+) handed over")
_MODAL = re.compile(r"Modal request (\S+) is (?:requested|running) \(the modal-jobs workflow")
POLICY_MIRROR = ("mirror skills/earnalism-audiovisual/references/choose-policy.json to .agents/skills/earnalism-audiovisual/"
                 "references/choose-policy.json, commit both together, then rerun choose --backtest (it makes choose-state "
                 "stale)")


def check_argv(argv) -> None:
    """ValueError unless argv is exactly one of TEMPLATES (the three commands the driver builds); a spend or owner
    command, a refused flag or any extra argument fails the shape."""
    argv = [str(a) for a in argv]
    if any(len(argv) == len(t) and all((x is None and a and not a.startswith("--")) or x == a for a, x in zip(argv, t))
           for t in TEMPLATES):
        return
    named = [a for a in argv if a in SPEND or a.split("=")[0] in REFUSED_FLAGS]
    raise ValueError(f"evolve issues only {', '.join(' '.join(x or '<..>' for x in t) for t in TEMPLATES)}, not {argv}"
                     + (f" ({', '.join(named)}: a spend or an owner decision)" if named else ""))


def _call(runner, argv) -> tuple:
    check_argv(argv)
    out = runner([str(a) for a in argv])
    return (out, "") if isinstance(out, int) else (int(out[0]), str(out[1] or ""))


def real_runner(argv) -> tuple:
    """Run `python3 -m eav.cli <argv>` for a TEMPLATES shape only: (exit code, the whole output)."""
    check_argv(argv)
    from eav import orchestrate
    p = subprocess.run([sys.executable, "-m", "eav.cli", *[str(a) for a in argv]], cwd=orchestrate.SOFTWARE_DIR,
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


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
    return {"film": film, "rounds": [], "flat": 0, "stop": None, "prompt": None, "requests": [], "baseline": None,
            "policy_version": None, "notes": [note] if note else []}


def _valid(fs, film) -> bool:
    return (isinstance(fs, dict) and fs.get("film") == film and isinstance(fs.get("notes"), list)
            and isinstance(fs.get("flat"), int) and not isinstance(fs.get("flat"), bool) and isinstance(fs.get("rounds"), list)
            and all(isinstance(r, dict) and all(k in r for k in ("n", "open", "score", "gain", "stop")) for r in fs["rounds"]))


def load_state(root, film) -> tuple:
    """(the whole state document, this film's entry inside it). Other films' entries are kept as they are."""
    doc, note = {"schema": SCHEMA, "films": {}}, None
    try:
        got = json.loads((Path(root) / STATE).read_text("utf-8"))
        if isinstance(got, dict) and got.get("schema") == SCHEMA and isinstance(got.get("films"), dict):
            doc = got
        else:
            note = "state file damaged or of an older shape; started fresh"
    except FileNotFoundError:
        pass
    except (OSError, ValueError) as e:
        note = f"state file damaged ({type(e).__name__}); started fresh"
    fs = doc["films"].get(str(film))
    if fs is None or not _valid(fs, film):
        fs = _fresh(film, note or (None if fs is None else "state of this film damaged; started fresh"))
    fs.setdefault("prompt", None), fs.setdefault("requests", []), fs.setdefault("policy_version", None)
    doc["films"][str(film)] = fs
    return doc, fs


# --- measures ------------------------------------------------------------------------------------
def _sig(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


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


def waiting_requests(root, text) -> list:
    """Modal request files orchestrate filed (or ran) that still wait: from its step lines, else the open request files."""
    found = [m.group(1) for m in _MODAL.finditer(text)]
    if not found:
        from eav import orchestrate
        try:
            found = [str(p) for p, _ in orchestrate._open_requests(root)]
        except (OSError, ValueError, KeyError):
            found = []
    return sorted(set(found))


# --- tuning --------------------------------------------------------------------------------------
def default_backtest(root, note=lambda _: None):
    """policy -> agreement rate of the judge with the owner's recorded stills picks (choose_backtest.judge_sets over the
    reviews on disk), or None with the reason given to `note` when a set lacks its reviews or its data is stale or
    invalid. Only those data errors are caught; anything else is a bug and raises."""
    def rate(policy):
        from eav import cli, choose_backtest, choose_decide, choose_request
        try:
            units, _ = choose_backtest._units(cli, cli._record(root))
            if not units:
                return note("backtest unavailable: no owner picks with three or more candidates")
            short = [u.key for *_, u in units if not choose_backtest._quorum(u, policy)]
            if short:
                return note(f"backtest unavailable: {len(short)} set(s) lack their reviews ({', '.join(short[:3])})")
            sets = choose_backtest.judge_sets(units, policy)
        except (choose_request.StaleRequest, choose_decide.ReviewError, OSError, ValueError) as e:
            return note(f"backtest unavailable: {type(e).__name__}: {str(e)[:160]}")
        return choose_backtest.agreement({j["name"]: j["owner"] for j in sets}, {j["name"]: j["judge"] for j in sets})["rate"]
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
            return note(f"round {len(state['rounds'])}: {len(changes)} policy change(s) proposed, none accepted: no backtest available")
        after = backtest(policy_tune.accept(change, policy, before, before))    # the candidate, for its backtest
        new = policy_tune.accept(change, policy, before, after) if after is not None else None
        if new is None:
            return note(f"{change['field']}: not accepted, the backtest could not be re-run")
        choose_policy.save_policy(new, policy_path)
        choose_apply._append_row(root, policy_tune.tooling_row(change, policy, new, before, after))
        state["policy_version"] = new["version"]
        note(f"policy version {policy['version']} -> {new['version']}: {change['field']} {change['old']} -> {change['new']}; "
             + POLICY_MIRROR)
    except (policy_tune.TuningRefused, learn_ledger.LedgerError, choose_apply.ApplyError, ValueError, OSError) as e:
        note(f"policy tuning refused: {e}")


# --- the round and the loop ----------------------------------------------------------------------
def _counted(state) -> list:
    """The rounds that built and judged something (a round that only waited for the owner or root is not one)."""
    return [r for r in state["rounds"] if r["gain"] is not None]


def run_round(rec, film, runner, state, *, backtest=None, policy_path=None) -> dict:
    """One round; appends it to state["rounds"] and returns it, with `stop` None or a name of STOPS."""
    root, n, notes = Path(rec.root), len(state["rounds"]) + 1, state["notes"]
    prev, rnd = (_counted(state) or [state.get("baseline")])[-1], {"n": n, "open": None, "score": None, "gain": None, "stop": None}
    state["rounds"].append(rnd)
    code, text = _call(runner, ["orchestrate", "--root", root, "--run"])
    colab, modal, state["requests"] = _COLAB.search(text), waiting_requests(root, text), []
    if colab:
        state["prompt"], rnd["stop"] = colab.group(1) or colab.group(2), "needs_owner"
    elif code == 3:
        rnd["stop"] = "over_reserve_or_cap"
    elif modal:
        state["requests"], rnd["stop"] = modal, "needs_root"
    elif code:
        rnd["stop"] = "needs_root"
    if rnd["stop"]:
        notes.append(f"round {n}: orchestrate stopped it ({rnd['stop']}; exit {code}): "
                     + (f"Modal request(s) wait, root pushes {', '.join(modal)}" if modal else (text.strip().splitlines() or [''])[-1][:160]))
        return rnd
    before = _sig(root / REPORT)
    code, _ = _call(runner, ["critique-loop", "--root", root, "--film", film, "--max-rounds", 2])    # 2: one fix round, then re-critique
    if code not in CRITIQUE_EXIT or _sig(root / REPORT) == before:
        notes.append(f"round {n}: critique-loop exited {code} and left {'no' if before is None else 'the old'} report unchanged; "
                     "not scored")
        rnd["stop"] = "needs_root"
        return rnd
    cur = measure(root, film)
    rnd.update(open=cur["open"], score=cur["score"], gain=gained(prev, cur))
    state["flat"] = 0 if rnd["gain"] else state["flat"] + 1
    if _call(runner, ["retro", "--root", root, "--film", film])[0]:
        notes.append(f"round {n}: retro exited non-zero")
    _tune(root, state, backtest or default_backtest(root, notes.append), policy_path)
    if cur["open"] is None:
        notes.append(f"round {n}: critique-loop wrote no readable report")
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
    doc, state = load_state(root, film)
    if not state["rounds"]:
        base = measure(root, film)
        state["baseline"] = {"open": base["open"], "score": base["score"]}
    while True:
        if len(_counted(state)) >= max_rounds:
            state["stop"] = "round_limit"
            break
        rnd = run_round(Record.load(root), film, runner, state, backtest=backtest, policy_path=policy_path)
        state["stop"] = rnd["stop"] or ("round_limit" if len(_counted(state)) >= max_rounds else None)
        _atomic(root / STATE, doc)
        if state["stop"]:
            break
    _atomic(root / STATE, doc)
    return state["stop"]


def run(root, film, max_rounds=MAX_ROUNDS, runner=None, **kw) -> int:
    """`eav evolve`: print the stop and what to do next; the exit code is 0 for met, 2 otherwise."""
    from eav import cli
    root, film = Path(root), int(film)
    was = load_state(root, film)[1].get("policy_version")
    stop = evolve(root, film, runner or real_runner, max_rounds, **kw)
    st = load_state(root, film)[1]
    last = st["rounds"][-1] if st["rounds"] else {}
    print(f"evolve film-{film:02d}: {len(st['rounds'])} round(s), stopped: {stop} (open blocker/major findings "
          f"{last.get('open')}, film score {last.get('score')}); state {root / STATE}")
    for note in st["notes"][-5:]:
        print(f"  note: {note}")
    again = f"{cli.PROG} evolve --root {root} --film {film}"
    nxt = {"met": "the owner watches the film (G5) with make/critique/report.json attached; evolve approves nothing",
           "needs_owner": f"the owner runs the Colab batch prompt {st.get('prompt') or '(see orchestrate)'}, imports it, then {again}",
           "needs_root": (f"root pushes the Modal request(s) {', '.join(st['requests'])} on the integration line, then {again}"
                          if st["requests"] else f"root reads the notes and make/critique/report.json, then {again}"),
           "over_reserve_or_cap": "the owner decides the spend past the reserve or cap; nothing was built",
           "no_progress": "root reads make/critique/report.json: the same findings twice, so the fix route is not working",
           "round_limit": f"root reviews the rounds in {root / STATE}; a higher --max-rounds continues them"}[stop]
    if st.get("policy_version") != was:
        nxt = f"a policy change was accepted: {POLICY_MIRROR}; then {nxt}"
    print(f"Next: {nxt}")
    return 0 if stop == "met" else 2
