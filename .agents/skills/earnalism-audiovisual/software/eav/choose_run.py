"""The `choose` command's logic (`cli.cmd_choose` is a thin wrapper around `run`; `cli` imports this module only inside
that wrapper, and this module imports `cli` only inside functions).

    python3 -m eav.cli choose --root R (--job JOB | --film N --shot SCENE/N) [--apply] [--revert KEY]
    python3 -m eav.cli choose --root R --backtest      (eav/choose_backtest.py: the judge against the owner's picks)

Scopes. A stills job is `stills-<job>` (folder `<root>/choose/stills-<job>/`): one sub-request per still KEY with
at least two eligible candidates, in `<scope folder>/<key>/` (its request scope string is `stills-<job>/<key>`); a key
with one eligible candidate is `only_eligible` and one with none is `no_pick_redo`, both without a request. A clip shot
is `film-<NN>-<scene>-<n>` (folder `<root>/choose/film-<NN>-<scene>-<n>/`, one request, the shot's take chains as
candidates).

Without --apply the request, relabelled sheets, rubric and context are written and the `Next:` line names the review
files root's reviewers write beside it (`choose-review-NN-<reviewer>.json`, schema eav.choose-review/1). With
--apply every review is loaded against its request, the request is verified (a changed candidate file or request
refuses the whole apply and nothing is written or recorded), `choose_decide.decide` rules with the REQUEST's kind, a
`report.json` is written (not for a redo) and the winner is recorded through `choose_apply` and logged. Stills are
recorded only when `<root>/choose/choose-state.json` says `"stills_apply_enabled": true` for the current policy
version (absent, unreadable, another version or anything else: the recommendation is printed and nothing is recorded); clips are always recorded. A key without
reviews yet is reported as waiting and left alone; the others are applied. --revert KEY undoes root's pick.

Nothing here calls a model, a provider or the network. ffmpeg/ffprobe are reached through `RUNNER`/`PROBE` (None: the
real ones), which tests replace."""
import datetime
import json
import os
import tempfile
from pathlib import Path

from eav import (choose_apply, choose_decide, choose_evidence, choose_policy, choose_request, film, shotplan)

REPORT_SCHEMA = "eav.choose-report/1"
INDEX_SCHEMA = "eav.choose-report-index/1"
STATE = "choose-state.json"
REVIEW_GLOB = "choose-review-*.json"
SPOT_EVERY = 4      # the first film's spot audit: one autonomous clip pick in four goes to the owner as a one-line glance
FIRST_FILM = "film-01"     # film numbers start at 1 (cli._film_target); only this film is spot-audited
RUNNER = None     # test injection: runner(cmd) -> None for ffmpeg (None: subprocess)
PROBE = None      # test injection: probe(path) -> seconds (None: ffprobe)


class ChooseStop(Exception):
    """A refusal with the next step; `cli.cmd_choose` turns it into `cli.Stop`."""

    def __init__(self, message, next_action, code=2):
        super().__init__(message)
        self.next_action, self.code = next_action, code


def _cli():
    from eav import cli
    return cli


def run(args):
    cli = _cli()
    try:
        return _run(cli, args)
    except cli.Stop as e:
        raise ChooseStop(str(e), e.next_action, e.code) from e
    except choose_request.StaleRequest as e:
        raise ChooseStop(f"{e}; nothing was recorded", _again(cli, args)) from e
    except choose_decide.ReviewError as e:
        raise ChooseStop(f"{e}; nothing was recorded",
                         "fix or remove the review file named above (a reviewer rewrites it against the current "
                         f"request.json), then rerun {_again(cli, args)}") from e
    except choose_apply.ApplyError as e:
        raise ChooseStop(str(e), "nothing was changed; fix what the message names and rerun") from e
    except ValueError as e:        # write_request, policy and shot-plan refusals name their own input
        raise ChooseStop(str(e), "fix the input the message names, then rerun the same command") from e


# ------------------------------------------------------------------------------------------------ scope
class Unit:
    """One thing judged: a still key (sub-request folder) or a clip shot (the scope folder itself)."""

    def __init__(self, key, kind, cands, folder, scope, context):
        self.key, self.kind, self.cands, self.dir, self.scope, self.context = key, kind, cands, folder, scope, context

    @property
    def eligible(self):
        return [c for c in self.cands if c.eligible]


class Scope:
    def __init__(self, name, folder, kind, units, label, command, film_dir=None, job=None, entry=None):
        self.name, self.dir, self.kind, self.units, self.label = name, folder, kind, units, label
        self.command, self.film_dir, self.job, self.entry = command, film_dir, job, entry


def _again(cli, args) -> str:
    base = f"{cli.PROG} choose --root {args.root} " + (f"--job {args.job}" if args.job else
                                                      f"--film {args.film} --shot {args.shot}")
    return base


def _check_args(cli, args):
    rr = f"{cli.PROG} choose --root {args.root}"
    if bool(args.job) == bool(args.film is not None or args.shot):
        raise ChooseStop("choose needs exactly one scope: --job JOB (a stills job) or --film N --shot SCENE/N",
                         f"{rr} --job <stills job id>   or   {rr} --film 1 --shot <scene>/<n>")
    if not args.job:
        if args.film is None or not args.shot:
            raise ChooseStop("a clip scope needs both --film N and --shot SCENE/N", f"{rr} --film 1 --shot <scene>/<n>")
        sid, sep, n = args.shot.rpartition("/")
        if not sep or not sid or not n.isdigit() or int(n) < 1:
            raise ChooseStop(f"--shot {args.shot!r} must be SCENE/N (a scene id, a slash and a shot number from 1)",
                             f"{rr} --film {args.film} --shot <scene>/<n>")
    if args.apply and args.revert:
        raise ChooseStop("--apply and --revert are two actions; give one", f"{_again(cli, args)} --apply")


def _run(cli, args):
    if getattr(args, "backtest", False):       # a mode of its own: the judge against the owner's historical picks
        from eav import choose_backtest        # imported here only: choose_backtest imports this module
        return choose_backtest.run(cli, args)
    _check_args(cli, args)
    rec = cli._record(args.root)
    policy = choose_policy.load_policy()
    if args.job:
        scope = _stills_scope(cli, rec, args.job, policy)
    else:
        scope = _clip_scope(cli, rec, args.film, args.shot)
    if args.revert:
        return _revert(cli, rec, args, scope)
    return _apply(cli, rec, args, scope, policy) if args.apply else _request(cli, rec, args, scope, policy)


def _plan(root: Path, target, sid):
    """The scene's shot plan (film/film-NN/shots/<scene>.json) or None."""
    if not target:
        return None
    try:
        doc = json.loads(shotplan.paths(root / "film" / target, sid)["plan"].read_text("utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _shot_text(s: dict) -> dict:
    out = {k: s[k] for k in ("subject", "framing", "motion", "layer", "transition_in", "camera", "bible_refs")
           if s.get(k) not in (None, "", [], {})}
    vo = (s.get("sound") or {}).get("vo") if isinstance(s.get("sound"), dict) else None
    if vo:
        out["narration"] = vo
    return out


def _context(what, sid, n, plan, pick_state) -> dict:
    """The shot as the approved plan states it, in words only: no candidate key, path or hash. `pick_state(m)` says
    in words whether neighbouring shot m is picked (None: not known, left out)."""
    ctx = {"what": what, **({"scene": sid, "shot": n} if n is not None else {})}
    shots = {s.get("n"): s for s in (plan or {}).get("shots") or [] if isinstance(s, dict)}
    if n not in shots:
        ctx["shot_plan"] = "no shot plan recorded for this shot: judge the picture on its own"
        return ctx
    shot = shots[n]
    ctx["scene_spine"] = plan.get("spine") or ""
    ctx["shot_intent"] = {k: v for k, v in _shot_text(shot).items() if k != "narration"}
    ctx["narration"] = (shot.get("sound") or {}).get("vo") or ""
    if "start" in shot and "end" in shot:
        ctx["window_s"] = [shot["start"], shot["end"]]
    ctx["scene_narration"] = " ".join((s.get("sound") or {}).get("vo") or "" for _, s in sorted(shots.items())).strip()
    near = []
    for m, where in ((n - 1, "before"), (n + 1, "after")):
        if m in shots:
            entry = {"shot": m, "position": where, **_shot_text(shots[m])}
            state = pick_state(m)
            if state:
                entry["pick"] = state
            near.append(entry)
    ctx["neighbours"] = near
    return ctx


def _stills_scope(cli, rec, job_id, policy):
    job = next((j for j in cli._jobs(rec) if j["job_id"] == job_id), None)
    if job is None or job["kind"] not in cli.PICK_KINDS or not job["imported"] or cli._ended(job):
        raise ChooseStop(f"{job_id} is not an imported stills job",
                         f"{cli.PROG} status --root {rec.root}; choose names an imported stills, retouch, touchup "
                         "or edit job with <key>--cN candidates")
    files = cli._candidate_files(cli._stills_files(rec, job_id, job["kind"]))
    if not files:
        raise ChooseStop(f"stills job {job_id} has no candidate files (<key>--cN.png)",
                         "build the redone shots with \"candidates\": N in the stills spec, import, then choose")
    by_key = choose_evidence.stills_candidates(files, gated=cli._job_gated(rec, job_id),
                                               identity=choose_evidence.identity_index(rec.root / "qc" / "identity"),
                                               faces=choose_evidence.face_index(rec.root / "qc" / "faces"))
    name = f"stills-{job_id}"
    folder = rec.root / "choose" / name
    picked = cli._latest_pick(rec, job_id) or {}
    units = []
    for key, cands in sorted(by_key.items()):
        sid, _, n = key.rpartition("-")
        shot = int(n) if sid and n.isdigit() else None
        plan = _plan(rec.root, job["target"], sid) if shot else None
        ctx = _context("still", sid, shot, plan,
                       lambda m, sid=sid: "a still is picked" if f"{sid}-{m}" in picked else "not picked yet")
        units.append(Unit(key, "still", cands, folder / key, f"{name}/{key}", ctx))
    return Scope(name, folder, "still", units, job_id,
                 f"{cli.PROG} choose --root {rec.root} --job {job_id}", job=job_id)


def _clip_scope(cli, rec, film_n, shot_arg):
    t = cli._film_target(film_n)
    sid, _, n = shot_arg.rpartition("/")
    n = int(n)
    clip_items = cli._film_clip_items(rec, t)
    items = [c["item"] for c in clip_items.values()]
    mine = [i for i in items if i.get("shot") == n and str(i.get("key", "")).startswith(sid + "-")]
    if not mine:
        raise ChooseStop(f"{t} has no film_clips item for shot {n} of scene {sid}",
                         f"import the film_clips job that builds scene {sid} ({cli.PROG} status --root {rec.root})")
    continued = {i["continue_from"] for i in mine if i.get("continue_from")}
    chains = []
    for end in sorted(i["key"] for i in mine if i["key"] not in continued):
        keys = film.pick_wan_clips(items, sid, n, {f"{sid}/{n}": end})
        files = [rec.root / "film_clips" / clip_items[k]["job_id"] / "clips" / f"{k}.mp4" for k in keys]
        gone = [f for f in files if not f.is_file()]
        if gone:
            raise ChooseStop(f"take {end}: clip file {gone[0]} is missing", "restore the imported clip files, then rerun")
        chains.append(files)
    cands = choose_evidence.clip_candidates(chains, identity=choose_evidence.identity_index(rec.root / "qc" / "identity"),
                                            faces=choose_evidence.face_index(rec.root / "qc" / "faces"))
    film_dir = rec.root / "film" / t
    name = f"film-{film_n:02d}-{sid}-{n}"
    plan = _plan(rec.root, t, sid)
    ctx = _context("clip", sid, n, plan, lambda m: None)
    entry = f"{sid}/{n}"
    unit = Unit(entry, "clip", cands, rec.root / "choose" / name, name, ctx)
    return Scope(name, unit.dir, "clip", [unit], entry,
                 f"{cli.PROG} choose --root {rec.root} --film {film_n} --shot {entry}", film_dir=film_dir, entry=entry)


# ------------------------------------------------------------------------------------------------ files
def _atomic_json(path: Path, doc) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return path


def _load(path: Path):
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return None


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _reviews_in(folder: Path) -> list:
    return sorted(folder.glob(REVIEW_GLOB)) if folder.is_dir() else []


def _park_stale_reviews(folder: Path, request_sha: str) -> list:
    """Reviews written against an older request are renamed to <name>.stale (kept, never read again)."""
    parked = []
    for p in _reviews_in(folder):
        doc = _load(p)
        if isinstance(doc, dict) and doc.get("request_sha256") == request_sha:
            continue
        target, i = p.with_name(p.name + ".stale"), 1
        while target.exists():
            i += 1
            target = p.with_name(f"{p.name}.stale-{i}")
        p.rename(target)
        parked.append(target)
    return parked


def _current(unit: Unit) -> bool:
    """True when the unit's request.json still describes exactly these candidates and this context."""
    req = _load(unit.dir / "request.json")
    priv = _load(unit.dir / "labels.private.json")
    if not isinstance(req, dict) or not isinstance(priv, dict) or req.get("scope") != unit.scope \
            or req.get("context") != json.loads(json.dumps(unit.context)):
        return False
    if set((priv.get("labels") or {}).values()) != {c.key for c in unit.eligible}:
        return False
    try:
        choose_request.verify_request(unit.dir, unit.cands)
    except choose_request.StaleRequest:
        return False
    return True


# ------------------------------------------------------------------------------------------------ phase 1
def _request(cli, rec, args, scope, policy):
    print(f"Choose {scope.name} (policy v{policy['version']}), {len(scope.units)} "
          f"{'still key(s)' if scope.kind == 'still' else 'shot'}:")
    need, redo, lone = [], [], []
    for u in scope.units:
        elig = u.eligible
        if not elig:
            redo.append(u)
            print(f"  {u.key}: every candidate is a certain fail: redo the shot (see lessons.md); no request written")
        elif len(elig) == 1 and elig[0].level == "review":
            lone.append(u)
            print(f"  {u.key}: only eligible candidate {elig[0].key} needs review ({elig[0].why}); no reviewer compares "
                  "it, so the owner decides (--apply records nothing)")
        elif len(elig) == 1:
            print(f"  {u.key}: only eligible candidate {elig[0].key}; no review needed (--apply records it)")
        elif _current(u):
            need.append(u)
            print(f"  {u.key}: request is current ({len(elig)} candidates) -> {u.dir / 'request.json'}")
        else:
            path = choose_request.write_request(u.dir, u.scope, u.kind, u.cands, u.context, policy,
                                                runner=RUNNER, probe=PROBE)
            sha = json.loads(path.read_text("utf-8"))["request_sha256"]
            for p in _park_stale_reviews(u.dir, sha):
                print(f"  {u.key}: parked a review written for an older request: {p.name}")
            need.append(u)
            skipped = len(u.cands) - len(elig)
            print(f"  {u.key}: request written ({len(elig)} candidates labelled"
                  f"{f', {skipped} certain-fail left out' if skipped else ''}) -> {path}")
    if need:
        folders = ", ".join(str(u.dir) for u in need)
        print(f"Next: root's reviewers each write {Path('choose-review-NN-<reviewer>.json')} (schema "
              f"eav.choose-review/1: {int(policy['min_reviewers'])} critics plus one devils_advocate, NN = 01, 02, ...) "
              f"into {folders}, reading only request.json and sheets/; then run {scope.command} --apply")
    elif redo and len(redo) == len(scope.units):
        print(f"Next: redo the shot(s) {', '.join(u.key for u in redo)}: no candidate survives (see lessons.md)")
    elif lone:
        print(f"Next: the owner decides {', '.join(u.key for u in lone)}: the only eligible candidate needs review; "
              f"look at it at full size, then {_owner_how(cli, rec, scope)}")
    else:
        print(f"Next: no review needed; run {scope.command} --apply to record the only eligible candidate(s)")
    return 0


# ------------------------------------------------------------------------------------------------ phase 2
def _decide_unit(unit: Unit, policy):
    """(Decision, reviews, labels, request) or (None, [why it waits]). Raises StaleRequest / ReviewError."""
    if len(unit.eligible) < 2:
        return choose_decide.decide(unit.cands, [], {}, policy, unit.kind), [], {}, {}
    req_path = unit.dir / "request.json"
    if not req_path.is_file():
        return None, [f"no request yet: run the command without --apply to write {req_path}"]
    request = _load(req_path)
    if not isinstance(request, dict) or request.get("scope") != unit.scope or request.get("kind") != unit.kind:
        raise choose_request.StaleRequest(
            f"{req_path} is not the {unit.kind} request of {unit.scope}; write the request again")
    files = _reviews_in(unit.dir)
    if not files:
        return None, [f"no review files in {unit.dir}"]
    choose_request.verify_request(unit.dir, unit.cands)
    reviews = [choose_decide.load_review(p, request) for p in files]
    if not any(r["role"] == "devils_advocate" for r in reviews):     # a pick needs one; it is cheap to add
        return None, [f"no devil's advocate review yet in {unit.dir} (a pick needs at least one, role devils_advocate)"]
    labels = _load(unit.dir / "labels.private.json")["labels"]
    return choose_decide.decide(unit.cands, reviews, labels, policy, request["kind"]), reviews, labels, request


def _state_enabled(root: Path, policy_version):
    """(stills apply enabled, why not). Absent, unreadable, not exactly true or written under another policy
    version than `policy_version`: disabled (a backtest of an older policy certifies nothing about this one)."""
    p = root / "choose" / STATE
    if not p.is_file():
        return False, f"{p} is absent: the backtest has not enabled stills apply"
    doc = _load(p)
    if not (isinstance(doc, dict) and doc.get("stills_apply_enabled") is True):
        return False, f"{p} does not say stills_apply_enabled: true"
    v = doc.get("policy_version")
    if isinstance(v, bool) or v != policy_version:
        return False, (f"{p} was written for policy version {v!r}, not the current {policy_version}: "
                       "run the backtest again")
    return True, ""


def _report(unit: Unit, dec, policy, reviews, labels, request) -> dict:
    by_key = {k: lab for lab, k in labels.items()}
    key_of = labels
    return {
        "schema": REPORT_SCHEMA, "scope": unit.scope, "kind": unit.kind, "policy_version": policy["version"],
        "policy": {k: policy[k] for k in ("margin", "min_dimension", "min_reviewers", "evidence_below")},
        "decided_at": _now(), "status": dec.status, "winner": dec.winner, "winner_label": by_key.get(dec.winner),
        "margin": dec.margin, "scores": dec.scores, "reasons": list(dec.reasons),
        "request_sha256": request.get("request_sha256"),
        "candidates": [{"key": c.key, "label": by_key.get(c.key), "eligible": c.eligible, "level": c.level,
                        "why": c.why, "score": dec.scores.get(c.key)} for c in unit.cands],
        "reviewers": [{"reviewer": r["reviewer"], "role": r["role"], "winner_label": r["winner"],
                       "winner_key": key_of.get(r["winner"]), "runner_up_wins_if": r.get("runner_up_wins_if", "")}
                      for r in reviews],
        "reviews": [{"reviewer": r["reviewer"], "role": r["role"],
                     "scores": {key_of[lab]: row for lab, row in r["scores"].items() if lab in key_of},
                     "evidence": {key_of[lab]: ev for lab, ev in (r.get("evidence") or {}).items() if lab in key_of}}
                    for r in reviews],
        "applied": {"recorded": False, "why": "not recorded yet"}}


def _line(unit: Unit, dec, reviews) -> str:
    who = ", ".join(r["reviewer"] for r in reviews)
    what = "take" if unit.kind == "clip" else "candidate"
    if dec.status == "pick":
        return (f"  {unit.key}: pick {what} {dec.winner} (score {dec.scores.get(dec.winner)}, margin {dec.margin}; "
                f"reviewers {who})")
    if dec.status == "only_eligible":
        return f"  {unit.key}: only eligible {what} {dec.winner}; no review needed"
    if dec.status == "no_pick_redo":
        return f"  {unit.key}: redo: every candidate is a certain fail; nothing recorded, no report written"
    return f"  {unit.key}: needs_owner: {dec.reasons[0]}"


def _apply(cli, rec, args, scope, policy):
    decided, waiting = [], []
    for u in scope.units:
        got = _decide_unit(u, policy)
        if got[0] is None:
            waiting.append((u, got[1]))
        else:
            decided.append((u, *got))
    if not decided:
        missing = "; ".join(f"{u.key}: {why[0]}" for u, why in waiting)
        raise ChooseStop(
            f"nothing to apply yet: {missing}",
            f"root's reviewers write choose-review-NN-<reviewer>.json (schema eav.choose-review/1, at least "
            f"{int(policy['min_reviewers'])} with role critic, one devils_advocate) into "
            f"{', '.join(str(u.dir) for u, _ in waiting)}, then rerun {scope.command} --apply")
    print(f"Choose {scope.name} --apply (policy v{policy['version']}):")
    out = []      # (unit, decision, reviews, labels, report doc or None)
    for u, dec, reviews, labels, request in decided:
        doc = None
        if dec.status != "no_pick_redo":
            doc = _report(u, dec, policy, reviews, labels, request)
            _atomic_json(u.dir / "report.json", doc)
        out.append((u, dec, reviews, labels, doc))
        print(_line(u, dec, reviews))
    notes = _record(cli, rec, scope, policy, out)
    held = _print_outcomes(out, notes)
    if scope.kind == "clip" and any(n["recorded"] for n in notes.values()):
        line = _spot_audit_line(rec.root, scope.name)
        if line:
            print(line)
    for u, dec, reviews, labels, doc in out:     # the report ends up saying what was recorded
        if doc is not None:
            doc["applied"] = notes[u.key]
            _atomic_json(u.dir / "report.json", doc)
    if scope.kind == "still" and any(doc is not None for *_, doc in out):
        _atomic_json(scope.dir / "report.json", {
            "schema": INDEX_SCHEMA, "scope": scope.name, "policy_version": policy["version"], "keys": {
                u.key: {"status": dec.status, "winner": dec.winner, "recorded": notes[u.key]["recorded"],
                        "report": f"{u.key}/report.json" if doc is not None else None}
                for u, dec, _, _, doc in out}, "waiting": [u.key for u, _ in waiting]})
    return _finish(cli, rec, scope, out, waiting, held)


def _record(cli, rec, scope, policy, out) -> dict:
    """Record what the policy allows; {unit key: {"recorded": bool, "why": str}} for every decided unit."""
    notes = {u.key: {"recorded": False, "why": f"{dec.status}: nothing to record"} for u, dec, *_ in out}
    todo = [x for x in out if x[1].status in choose_apply.APPLICABLE]
    if not todo:
        return notes
    if scope.kind == "still":
        return _record_stills(cli, rec, scope, policy, todo, notes)
    return _record_clip(rec, scope, policy, todo[0], notes)


def _reason(unit, cand, dec, reviews, labels, policy) -> str:
    """The `--override KEY=reason` text for a winner whose gate verdict is `review`: the gate's own note plus what
    the reviewers cited about it."""
    why = f"pick judge (policy v{policy['version']}) over the gate advisory ({cand.why})"
    who = ", ".join(r["reviewer"] for r in reviews)
    why += f": {who} named it the best of {len(unit.eligible)} (score {dec.scores.get(cand.key)}, margin {dec.margin})"
    by_key = {k: lab for lab, k in labels.items()}
    cited = [f"{r['reviewer']} {dim}: {txt}" for r in reviews
             for dim, txt in ((r.get("evidence") or {}).get(by_key.get(cand.key)) or {}).items()]
    return why + (" | " + " | ".join(cited) if cited else "")


def _record_stills(cli, rec, scope, policy, todo, notes):
    ok, why = _state_enabled(rec.root, policy["version"])
    if not ok:
        for u, dec, *_ in todo:
            notes[u.key] = {"recorded": False, "why": f"recommendation only: stills apply is disabled ({why})"}
        return notes
    job = scope.job
    decisions = {u.key: dec for u, dec, *_ in todo}
    overrides = {}
    for u, dec, reviews, labels, _doc in todo:
        cand = next(c for c in u.cands if c.key == dec.winner)
        if cand.level == "review":
            overrides[u.key] = _reason(u, cand, dec, reviews, labels, policy)
    before = {k: v["candidate"] for k, v in (cli._latest_pick(rec, job) or {}).items()}
    refused = []
    choose_apply.apply_stills(rec, job, decisions, overrides, refused)
    after_rec = type(rec).load(rec.root)
    after = {k: v["candidate"] for k, v in (cli._latest_pick(after_rec, job) or {}).items()}
    held = dict(refused)
    for u, dec, reviews, labels, doc in todo:
        n = int(dec.winner)
        if u.key in held:
            notes[u.key] = {"recorded": False, "why": held[u.key]}
        elif before.get(u.key) == n:
            notes[u.key] = {"recorded": False, "why": "already recorded: the key is already picked at this candidate"}
        elif after.get(u.key) == n:
            choose_apply.log_decision(rec.root, u.scope, dec, u.dir / "report.json", policy["version"],
                                      reviewers=[r["reviewer"] for r in reviews])
            notes[u.key] = {"recorded": True, "why": "recorded as a root-autonomous pick"}
        else:
            notes[u.key] = {"recorded": False, "why": "the pick command did not record this key"}
    return notes


def _record_clip(rec, scope, policy, item, notes):
    u, dec, reviews, labels, _doc = item
    cand = next(c for c in u.cands if c.key == dec.winner)
    picks_path = scope.film_dir / "clip-picks.json"
    current = (_load(picks_path) or {}).get(scope.entry) if picks_path.is_file() else None
    refused = []
    choose_apply.apply_clip(scope.film_dir, *_entry(scope), dec.winner, rec=rec, refused=refused,
                            gate_level=cand.level)
    if refused:
        notes[u.key] = {"recorded": False, "why": refused[0][1]}
    elif current == dec.winner:
        notes[u.key] = {"recorded": False, "why": "already recorded: the shot is already picked at this take"}
    else:
        choose_apply.log_decision(rec.root, u.scope, dec, u.dir / "report.json", policy["version"],
                                  reviewers=[r["reviewer"] for r in reviews])
        notes[u.key] = {"recorded": True, "why": "recorded in clip-picks.json as a root-autonomous pick"}
    return notes


def _entry(scope):
    sid, _, n = scope.entry.rpartition("/")
    return sid, int(n)


def _print_outcomes(out, notes) -> list:
    held = []
    for u, dec, reviews, labels, doc in out:
        note = notes[u.key]
        what = "take" if u.kind == "clip" else "candidate"
        if dec.status in choose_apply.APPLICABLE:
            if note["recorded"]:
                print(f"    recorded {u.key}: {what} {dec.winner}")
            elif note["why"].startswith("recommendation only"):
                held.append(u.key)
                print(f"    recommendation only, nothing recorded: {u.key} -> {what} {dec.winner}. {note['why']}")
            elif note["why"].startswith("already recorded"):
                print(f"    {u.key}: already recorded; nothing changed")
            else:
                print(f"    {u.key}: not recorded: {note['why']}")
        elif dec.status == "needs_owner":
            for r in dec.reasons:
                print(f"    reason: {r}")
            sheets = sorted((u.dir / "sheets").glob("*.png"))
            if sheets:
                print(f"    comparison sheets: {', '.join(str(s) for s in sheets)}")
                print(f"    which label is which {what} is in {u.dir / 'report.json'}; nothing recorded")
            else:
                print(f"    no comparison sheets (nothing was compared): look at the {what}'s file(s) at full size; "
                      "nothing recorded")
        else:
            print(f"    redo {u.key}: regenerate the shot; nothing recorded")
    return held


def _spot_audit_line(root: Path, scope_name: str) -> str:
    """One reminder, no gate: the first film's (film-01) autonomous clip picks are spot-audited, every SPOT_EVERY-th one is
    sent to the owner as a one-line glance (the pick, its two reviewers' reasons and the sheet path). Nothing here blocks.
    Any other film gets "" (no reminder)."""
    film, n = scope_name[:len(FIRST_FILM)], 0
    if film != FIRST_FILM:
        return ""
    try:
        for line in (Path(root) / "decisions.jsonl").read_text("utf-8").splitlines():
            row = json.loads(line)
            n += (isinstance(row, dict) and row.get("kind") == "pick" and row.get("decided_by") == choose_apply.AUTONOMOUS
                  and str(row.get("scope", "")).startswith(film + "-"))
    except (OSError, ValueError):
        n = 0
    due = n > 0 and n % SPOT_EVERY == 0
    return (f"Spot audit (the first film only): this is root's autonomous clip pick {n} of {film}; every {SPOT_EVERY}th goes "
            "to the owner as a one-line glance" + ("; this one is due: send it (the winner, the margin, the sheet path)"
                                                   if due else "") + ". Nothing is held.")


def _owner_how(cli, rec, scope) -> str:
    return (f"{cli.PROG} pick --root {rec.root} --job {scope.job} --choices <file>" if scope.kind == "still"
            else f"name the take in {scope.film_dir / 'clip-picks.json'} as {{\"{scope.entry}\": \"<take key>\"}}")


def _finish(cli, rec, scope, out, waiting, held):
    for u, why in waiting:
        print(f"  {u.key}: waiting for reviews: {why[0]}")
    if waiting:
        print(f"Next: root's reviewers write choose-review-NN-<reviewer>.json into "
              f"{', '.join(str(u.dir) for u, _ in waiting)}, then rerun {scope.command} --apply")
    elif any(dec.status == "needs_owner" for _, dec, *_ in out):
        keys = ", ".join(u.key for u, dec, *_ in out if dec.status == "needs_owner")
        print(f"Next: the owner decides {keys}: look at the comparison sheets above, then {_owner_how(cli, rec, scope)}")
    elif held:
        print(f"Next: stills apply is disabled, so nothing was recorded; record the picks above with "
              f"{cli.PROG} pick --root {rec.root} --job {scope.job} --choices <file>, or enable stills apply "
              f"through the backtest (it writes {rec.root / 'choose' / STATE})")
    elif all(dec.status == "no_pick_redo" for _, dec, *_ in out):
        print("Next: redo the shot(s): no candidate survives (see lessons.md)")
    else:
        print(f"Next: {cli.next_action(rec.root)}")
    return 0


# ------------------------------------------------------------------------------------------------ revert
def _revert(cli, rec, args, scope):
    choose_apply.revert(rec, scope.name, args.revert)     # a stills key, or "<scene>/<n>" for a clip scope
    print(f"Reverted {args.revert} of {scope.name}: root's pick is undone and an outcome row is logged.")
    print(f"Next: {cli.next_action(rec.root)}")
    return 0
