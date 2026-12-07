"""The pick judge's backtest (`choose --backtest`): does the blind judge agree with the owner's own historical picks?

    python3 -m eav.cli choose --root R --backtest

The sets are every (stills job, key) the owner picked from `picks/<job>.pick-N.json` where the key has at least
`min_candidates` candidates. A pick carrying `decided_by` (root's autonomous picks) is never the owner's and is
excluded. Each usable set (two or more eligible candidates) gets a blind request in
`<root>/choose/backtest/<job>/<key>/` written by the same `choose_request.write_request` (same deterministic label
shuffle, no gate level, no key, and never the owner's pick), so root's reviewers can judge it exactly as a live
shot. The owner's pick map exists only in `choose/backtest/report.json`, written after the reviews are in.

Run again after every set has its reviews: the judge's winners are compared with the owner's picks, `report.json`
is written, and `<root>/choose/choose-state.json` is written for `choose --apply`:
`{"stills_apply_enabled": rate >= 0.70 (and at least 5 sets), "backtest_rate", "n", "policy_version"}`. While any set
still lacks min_reviewers critic reviews nothing but requests is written, and an earlier run's report.json and
choose-state.json are renamed to .stale. A judge that names no winner (needs_owner) counts as a
disagreement (conservative) and is listed under `abstained`. Nothing here calls a model, a provider or the network."""
import json
import re
from pathlib import Path

from eav import choose_evidence, choose_policy, choose_request, choose_run

REPORT_SCHEMA = "eav.choose-backtest/1"
ENABLE_RATE = 0.70         # stills apply may be enabled at or above this agreement rate
MIN_SETS = 5               # below this the rate is reported but never enables anything
MIN_CANDIDATES = 3
_PICK = re.compile(r"(?P<job>.+)\.pick-(?P<n>[1-9][0-9]*)\.json")
_SHOT_KEY = re.compile(r"[^-]+-[1-9][0-9]*")     # <scene id>-<shot>; a key with a hyphenated prefix (anchor-x-1) is no shot


def _cli():
    from eav import cli
    return cli


def _load(path: Path):
    return choose_run._load(path)


# ------------------------------------------------------------------------------------------------ owner picks
def _owner_picks(root: Path) -> dict:
    """{job id: {key: the owner's choice entry}}. Every pick file of a job is walked in version order, the
    autonomous ones (`decided_by`) included, and each entry is credited to its author: a new or changed entry to the
    file's author, an entry identical (candidate and sha256) to the previous version's entry for that key (a film-wide
    pick carries the other keys over) to whoever wrote it there. Only the owner's own entries count, and a later
    autonomous entry never removes the owner's earlier pick. A job with an `adopted` pick file is left out."""
    files = []
    for p in (root / "picks").glob("*.pick-*.json") if (root / "picks").is_dir() else []:
        m = _PICK.fullmatch(p.name)
        if m:
            files.append((m["job"], int(m["n"]), p))
    out, current, adopted = {}, {}, set()      # current: {job: {key: (signature, is_owner)}}
    for job, _n, p in sorted(files, key=lambda t: (t[0], t[1])):
        doc = _load(p)
        if not isinstance(doc, dict) or not isinstance(doc.get("choices"), dict):
            continue
        if doc.get("adopted"):
            adopted.add(job)
        by_owner = not doc.get("decided_by")
        seen = current.setdefault(job, {})
        for key, entry in doc["choices"].items():
            if not (isinstance(entry, dict) and isinstance(entry.get("candidate"), int)
                    and not isinstance(entry["candidate"], bool)):
                continue
            sig = (entry["candidate"], entry.get("sha256"))
            if key in seen and seen[key][0] == sig:
                continue                                   # carried over: it keeps its author
            seen[key] = (sig, by_owner)
            if by_owner:
                out.setdefault(job, {})[key] = entry
    return {job: picks for job, picks in out.items() if job not in adopted}


def _job_files(cli, rec, job: dict) -> dict:
    """{key: {candidate number: path}} of one imported pick-kind job, {} when its folder is gone."""
    try:
        return cli._candidate_files(cli._stills_files(rec, job["job_id"], job["kind"]))
    except OSError:
        return {}


def historical_sets(rec, min_candidates: int = MIN_CANDIDATES) -> list:
    """[(job id, key, the owner's pick entry)] for every key the owner picked (no `decided_by`) from a job that
    offered at least `min_candidates` candidates for it, with the picked candidate among them. Shot keys only: a key
    whose prefix is not a scene id (anchor-<name>-N) is left out, and so is every job with an adopted pick file."""
    cli = _cli()
    picks = _owner_picks(rec.root)
    out = []
    for job in sorted((j for j in cli._jobs(rec) if j["kind"] in cli.PICK_KINDS and j["imported"]),
                      key=lambda j: j["job_id"]):
        mine = picks.get(job["job_id"])
        if not mine:
            continue
        files = _job_files(cli, rec, job)
        for key in sorted(mine):
            offered = files.get(key) or {}
            if _SHOT_KEY.fullmatch(key) and len(offered) >= min_candidates and mine[key]["candidate"] in offered:
                out.append((job["job_id"], key, dict(mine[key])))
    return out


# ------------------------------------------------------------------------------------------------ the numbers
def agreement(owner: dict, judge: dict) -> dict:
    """{n, agree, rate, disagreements}: n is the owner's picks; a key the judge named no winner for (absent or None)
    is a disagreement. disagreements = [{key, owner, judge}] in key order."""
    disagreements = []
    agree = 0
    for key in sorted(owner):
        j = judge.get(key)
        if j is not None and j == owner[key]:
            agree += 1
        else:
            disagreements.append({"key": key, "owner": owner[key], "judge": j})
    n = len(owner)
    return {"n": n, "agree": agree, "rate": round(agree / n, 4) if n else 0.0, "disagreements": disagreements}


def low_confidence(result: dict) -> bool:
    return result["n"] < MIN_SETS


def state_for(result: dict, policy_version: int) -> dict:
    """The choose-state.json document. Enabled only with at least MIN_SETS sets and agreement >= ENABLE_RATE (the
    comparison is on the integer counts, never on a rounded rate)."""
    n, agree = result["n"], result["agree"]
    enabled = n >= MIN_SETS and agree * 100 >= round(ENABLE_RATE * 100) * n
    return {"stills_apply_enabled": enabled, "backtest_rate": result["rate"], "n": n, "policy_version": policy_version}


def write_state(root: Path, state: dict) -> Path:
    return choose_run._atomic_json(Path(root) / "choose" / choose_run.STATE, state)


# ------------------------------------------------------------------------------------------------ the command
def _units(cli, rec) -> tuple:
    """([(job id, key, owner entry, Unit)], [(set, why)]): one unit per usable historical set, and the skipped sets."""
    jobs = {j["job_id"]: j for j in cli._jobs(rec)}
    units, skipped = [], []
    for job_id, key, owner in historical_sets(rec):
        job = jobs[job_id]
        files = _job_files(cli, rec, job)
        cands = choose_evidence.stills_candidates(
            {key: files[key]}, gated=cli._job_gated(rec, job_id),
            identity=choose_evidence.identity_index(rec.root / "qc" / "identity"),
            faces=choose_evidence.face_index(rec.root / "qc" / "faces"))[key]
        sid, _, n = key.rpartition("-")
        shot = int(n) if sid and n.isdigit() else None
        plan = choose_run._plan(rec.root, job["target"], sid) if shot else None
        ctx = choose_run._context("still", sid, shot, plan, lambda m: None)     # neighbours' picks are not shown
        scope = f"backtest/{job_id}/{key}"
        unit = choose_run.Unit(f"{job_id}/{key}", "still", cands, rec.root / "choose" / "backtest" / job_id / key,
                               scope, ctx)
        if len(unit.eligible) < 2:
            skipped.append((unit.key, f"{len(unit.eligible)} eligible candidate(s): nothing for the judge to choose"))
        else:
            units.append((job_id, key, owner, unit))
    return units, skipped


def _ensure_request(unit, policy) -> str:
    if choose_run._current(unit):
        return "current"
    path = choose_request.write_request(unit.dir, unit.scope, unit.kind, unit.cands, unit.context, policy,
                                        runner=choose_run.RUNNER, probe=choose_run.PROBE)
    sha = json.loads(path.read_text("utf-8"))["request_sha256"]
    for p in choose_run._park_stale_reviews(unit.dir, sha):
        print(f"  {unit.key}: parked a review written for an older request: {p.name}")
    return "written"


def _quorum(unit, policy) -> bool:
    """Does the set hold the reviews `choose_decide.decide` needs (min_reviewers reviews with role critic and at least
    one devils_advocate)? Read leniently: a review still being written does not count and does not stop the run;
    `_decide_unit` validates."""
    critics = advocates = 0
    for p in choose_run._reviews_in(unit.dir):
        doc = choose_run._load(p)
        if isinstance(doc, dict):
            critics += doc.get("role") == "critic"
            advocates += doc.get("role") == "devils_advocate"
    return critics >= int(policy["min_reviewers"]) and advocates >= 1


def _park_results(root: Path) -> list:
    """Rename an earlier run's report.json and choose-state.json to <name>.stale (numbered when taken, never
    deleted): while the backtest waits for reviews, its old verdict must neither sit beside the new requests nor
    keep enabling stills apply."""
    parked = []
    for p in (root / "choose" / "backtest" / "report.json", root / "choose" / choose_run.STATE):
        if not p.is_file():
            continue
        target, i = p.with_name(p.name + ".stale"), 1
        while target.exists():
            i += 1
            target = p.with_name(f"{p.name}.stale-{i}")
        p.rename(target)
        parked.append(target)
    return parked


def run(cli, args):
    """`choose --backtest --root R`. Returns 0; refusals are `choose_run.ChooseStop` (raised by the caller's wrapper
    for cli.Stop, StaleRequest and ReviewError)."""
    rr = f"{cli.PROG} choose --root {args.root}"
    if args.job or args.film is not None or args.shot or args.apply or args.revert:
        raise choose_run.ChooseStop("--backtest is a mode of its own: it takes no --job, --film, --shot, --apply or "
                                    "--revert", f"{rr} --backtest")
    rec = cli._record(args.root)
    policy = choose_policy.load_policy()
    units, skipped = _units(cli, rec)
    print(f"Backtest (policy v{policy['version']}): {len(units)} set(s) from the owner's own picks "
          f"({len(skipped)} skipped).")
    for name, why in skipped:
        print(f"  skipped {name}: {why}")
    waiting = []
    for _job, _key, _owner, u in units:
        how = _ensure_request(u, policy)
        if not _quorum(u, policy):
            waiting.append(u)
        print(f"  {u.key}: request {how} ({len(u.eligible)} candidates) -> {u.dir / 'request.json'}")
    if waiting:
        for old in _park_results(rec.root):
            print(f"  parked the result of an earlier run: {old.name}")
        print(f"Waiting for reviews on {len(waiting)} of {len(units)} set(s): {', '.join(u.key for u in waiting)}; "
              "nothing else was written.")
        print(f"Next: root's reviewers each write choose-review-NN-<reviewer>.json (schema eav.choose-review/1: "
              f"{int(policy['min_reviewers'])} critics plus one devils_advocate) into "
              f"{', '.join(str(u.dir) for u in waiting)}, reading only request.json and sheets/; then run "
              f"{rr} --backtest")
        return 0
    try:
        return _finish(cli, rec, policy, units, skipped)
    except Exception:
        # a review that fails against its request (or a stale one) after the quorum: the earlier verdict must not keep
        # enabling stills apply while this run could not re-judge it
        for old in _park_results(rec.root):
            print(f"  parked the result of an earlier run: {old.name}")
        raise


def judge_sets(units, policy) -> list:
    """[{name, owner, judge, dec, reviews}] for each (job, key, owner entry, Unit): the blind judge's winner (None when it
    names none) beside the owner's pick, under `policy`. Raises StaleRequest / ReviewError. Shared by `_finish` and evolve."""
    out = []
    for _job, _key, owner, u in units:
        dec, reviews, *_ = choose_run._decide_unit(u, policy)
        judge = int(dec.winner) if dec.status in ("pick", "only_eligible") and dec.winner is not None else None
        out.append({"name": u.key, "owner": owner["candidate"], "judge": judge, "dec": dec, "reviews": reviews})
    return out


def _finish(cli, rec, policy, units, skipped) -> int:
    owner_map, judge_map, rows, abstained = {}, {}, [], []
    for j in judge_sets(units, policy):
        name, dec, reviews, judge = j["name"], j["dec"], j["reviews"], j["judge"]
        owner_map[name] = j["owner"]
        judge_map[name] = judge
        if judge is None:
            abstained.append({"key": name, "status": dec.status, "reasons": list(dec.reasons)})
        rows.append({"set": name, "owner": j["owner"], "judge": judge, "status": dec.status,
                     "margin": dec.margin, "scores": dec.scores, "reviewers": [r["reviewer"] for r in reviews],
                     "reasons": list(dec.reasons)})
    result = agreement(owner_map, judge_map)
    state = state_for(result, policy["version"])
    report = {
        "schema": REPORT_SCHEMA, "policy_version": policy["version"], "decided_at": choose_run._now(),
        **result, "low_confidence": low_confidence(result), "threshold": ENABLE_RATE, "min_sets": MIN_SETS,
        "stills_apply_enabled": state["stills_apply_enabled"], "abstained": abstained,
        "skipped": [{"set": n, "why": w} for n, w in skipped], "sets": rows,
        "independence": "judged by Claude sub-agents of different tiers and roles, not different model families; "
                        "weaker than independent judges",
        "note": "a set where the judge named no winner counts as a disagreement"}
    choose_run._atomic_json(rec.root / "choose" / "backtest" / "report.json", report)
    write_state(rec.root, state)
    pct = f"{result['rate'] * 100:.1f}%"
    print(f"Backtest: the judge agreed with the owner on {result['agree']} of {result['n']} set(s) ({pct}).")
    for d in result["disagreements"]:
        print(f"  disagreement {d['key']}: owner picked {d['owner']}, judge "
              f"{d['judge'] if d['judge'] is not None else 'named no winner'}")
    if report["low_confidence"]:
        print(f"  low confidence: fewer than {MIN_SETS} sets, so stills apply stays disabled whatever the rate")
    print(f"Wrote {rec.root / 'choose' / 'backtest' / 'report.json'} and {rec.root / 'choose' / choose_run.STATE}: "
          f"stills apply {'ENABLED' if state['stills_apply_enabled'] else 'disabled'} "
          f"(needs {int(ENABLE_RATE * 100)}% over at least {MIN_SETS} sets).")
    print(f"Next: {cli.next_action(rec.root)}")
    return 0
