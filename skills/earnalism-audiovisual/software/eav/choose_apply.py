"""Apply, record, log and revert the pick judge's decisions (references/choose-policy.json, the spec's "Applying").

Nothing here judges: `choose_decide.decide` already did. This module writes the winner the same way the owner's own
picks are written, marks every write as root's, and never overwrites a pick the owner made.

- Stills go through `cli.cmd_pick` (imported inside the functions: `cli` never imports this module at module level, so
  there is no cycle). The pick file and the `pick` event carry `decided_by: "root-autonomous"`. A winner whose gate
  needs review is passed as `--override KEY=reason` with the reviewers' cited reason (only from `review_overrides`);
  `--override-fail` is never set, so a certain-fail winner makes `cmd_pick` stop and nothing is recorded.
- Clips go into `<film dir>/clip-picks.json` as `"<scene>/<n>": "<take key>"`, with provenance beside it in
  `clip-picks.provenance.json` (`{"<scene>/<n>": {"decided_by", "at", "winner", "previous"}}`; `previous` is the
  entry's value before root wrote it, null if it had none).
- Authorship. A pick is the owner's (or unknown: old pick files carry no author) unless the file that last changed
  its key says `decided_by: "root-autonomous"` (stills), or the clip entry is root-autonomous in the provenance file
  and still holds the value root wrote (clips). Such a pick is never overwritten or reverted here: apply and revert
  raise `OwnerPickKept` (apply may instead collect them into a `refused` list and carry on with the rest).
- `revert` restores the previous state (a pick file authored `root-revert` that records in "restored" whose earlier pick
  came back, so the authorship of the restored entry is unchanged) and appends an `outcome` row; it touches nothing else.
- `log_decision` appends the `pick` row to `<title root>/decisions.jsonl` in the row shape of scripts/decide.py."""
import datetime
import json
import re
from pathlib import Path

from eav.choose_decide import Decision

AUTONOMOUS = "root-autonomous"
REVERTED = "root-revert"            # the author recorded on a pick file that `revert` writes
AUTHORITY = "standing delegation + owner handover 6 Dec 2026"
APPLICABLE = ("pick", "only_eligible")
PROVENANCE = "clip-picks.provenance.json"
_CLIP_SCOPE = re.compile(r"(?P<film>film-\d+)-(?P<scene>.+)-(?P<n>\d+)")


class ApplyError(Exception):
    """The decision cannot be applied or reverted as asked."""


class OwnerPickKept(ApplyError):
    """The pick belongs to the owner (or to nobody known): root does not overwrite or revert it."""


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _read(path: Path, default):
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except FileNotFoundError:
        return default
    except (OSError, ValueError) as e:
        raise ApplyError(f"{path} cannot be read ({type(e).__name__}); fix it before root writes to it") from e


def _write(path: Path, data) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    return path


def _append_row(title_root: Path, row: dict) -> None:
    """One line of <title root>/decisions.jsonl, None fields left out, as scripts/decide.py writes it."""
    path = Path(title_root) / "decisions.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps({k: v for k, v in row.items() if v is not None}, ensure_ascii=False) + "\n")


def _rel(path: Path, root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return str(path)


# --- stills --------------------------------------------------------------------------------------
def _pick_docs(rec, job_id: str) -> list:
    """The job's pick files, oldest first, each {"choices", "overrides", "advisories", "decided_by"?, "path"}."""
    from eav import cli
    out = []
    for a in cli._artifacts(rec, "stills_pick", job_id=job_id):
        doc = _read(rec.root / a["path"], None)
        if not isinstance(doc, dict):
            doc = {"choices": a["meta"].get("choices") or {}, "overrides": a["meta"].get("overrides") or {}}
        out.append({**doc, "path": a["path"]})
    return out


def _origin(docs: list, key: str):
    """(index of the pick file that last changed `key`, its entry) or None when the latest pick lacks the key.
    A file that merely kept an identical entry (a scene-by-scene pick carries the others over) is not the origin."""
    if not docs or key not in (docs[-1].get("choices") or {}):
        return None
    entry = docs[-1]["choices"][key]
    i = len(docs) - 1
    while i > 0 and (docs[i - 1].get("choices") or {}).get(key) == entry:
        i -= 1
    return i, entry


def _author(docs: list, key: str):
    """Who made the current pick of `key`: its origin file's decided_by (None: the owner, or unknown). A pick file
    that `revert` wrote says in "restored" whose pick it put back."""
    o = _origin(docs, key)
    if o is None:
        return None
    doc = docs[o[0]]
    if doc.get("decided_by") == REVERTED:
        return (doc.get("restored") or {}).get(key)
    return doc.get("decided_by")


def _winner_number(key: str, d: Decision) -> int:
    try:
        return int(d.winner)
    except (TypeError, ValueError):
        raise ApplyError(f"{key}: a {d.status} decision needs a candidate number as its winner, not {d.winner!r}")


def apply_stills(rec, job_id: str, decisions: dict, review_overrides: dict, refused: list | None = None) -> Path:
    """Record `decisions` ({still key: Decision}, winner = str(candidate number)) as a pick of `job_id`, by root.

    Only `pick` and `only_eligible` decisions are applied. A key already picked at that candidate is left alone
    (applying twice records one pick). A key whose current pick is not root-autonomous (the owner's, or an old pick
    with no author) is kept: with `refused` (a list) it is appended as (key, reason) and the rest is applied;
    without it `OwnerPickKept` is raised before anything is written. In a job that is not bound to scenes `pick`
    replaces the job's picks wholesale, so the job's other current picks are carried over unchanged (and
    re-checked against the gate: one that needs an override the owner gave stops the apply). The choices file is
    written to <root>/choose/stills-<job>/choices.json (also when there is nothing to apply) and returned.
    `cli.cmd_pick` is called with decided_by root-autonomous, `override` KEY=reason from `review_overrides` only and
    never `override_fail`; its `Stop` (a certain-fail winner, an unreviewed gate verdict) propagates."""
    from eav import cli
    docs = _pick_docs(rec, job_id)
    latest = dict(docs[-1]["choices"]) if docs else {}
    job = next((j for j in cli._jobs(rec) if j["job_id"] == job_id), None)
    todo, held = {}, []
    for key, d in sorted(decisions.items()):
        if d.status not in APPLICABLE:
            continue
        n = _winner_number(key, d)
        cur = latest.get(key)
        if cur is not None and cur.get("candidate") == n:
            continue                                    # already picked: applied before (or the owner's same pick)
        if cur is not None and _author(docs, key) != AUTONOMOUS:
            held.append((key, f"{key} is the owner's pick (candidate {cur.get('candidate')}); root does not overwrite it"))
            continue
        todo[key] = n
    if held and refused is None:
        raise OwnerPickKept("; ".join(why for _, why in held))
    if refused is not None:
        refused.extend(held)
    choices = dict(todo)
    if job is not None and not job.get("scenes"):       # pick replaces a plain job's picks: carry the others over
        choices = {**{k: v["candidate"] for k, v in latest.items()}, **todo}
    path = _write(rec.root / "choose" / f"stills-{job_id}" / "choices.json", choices)
    if not todo:
        return path
    import argparse
    overrides = [f"{k}={review_overrides[k]}" for k in sorted(todo) if review_overrides.get(k)]
    cli.cmd_pick(argparse.Namespace(root=rec.root, job=job_id, choices=str(path), override=overrides or None,
                                    override_fail=None, decided_by=AUTONOMOUS))
    return path


# --- clips ---------------------------------------------------------------------------------------
def apply_clip(film_dir: Path, scene: str, n: int, winner_key: str, rec=None, refused: list | None = None) -> Path:
    """Write `"<scene>/<n>": winner_key` into <film_dir>/clip-picks.json (other entries kept) and return that path.

    Provenance goes to clip-picks.provenance.json: {"decided_by": root-autonomous, "at", "winner", "previous"}.
    An entry that exists with another value and is not root's (no provenance, or the value is no longer the one
    root wrote) is the owner's: it is left alone and `OwnerPickKept` is raised (or, with `refused` a list, (key,
    reason) is appended and the path returned). The same winner twice changes nothing."""
    film_dir = Path(film_dir)
    entry_key = f"{scene}/{n}"
    path, prov_path = film_dir / "clip-picks.json", film_dir / PROVENANCE
    picks, prov = _read(path, {}), _read(prov_path, {})
    if not isinstance(picks, dict) or not isinstance(prov, dict):
        raise ApplyError(f"{path} and {prov_path} must be JSON objects")
    cur = picks.get(entry_key)
    if cur == winner_key:
        return path                                     # nothing to change (root's earlier write, or the owner's)
    mine = prov.get(entry_key)
    if cur is not None and not (isinstance(mine, dict) and mine.get("decided_by") == AUTONOMOUS
                                and mine.get("winner") == cur):
        why = f"clip pick {entry_key} is the owner's ({cur!r}); root does not overwrite it"
        if refused is None:
            raise OwnerPickKept(why)
        refused.append((entry_key, why))
        return path
    picks[entry_key] = winner_key
    prov[entry_key] = {"decided_by": AUTONOMOUS, "at": _now(), "winner": winner_key, "previous": cur}
    _write(path, picks)
    _write(prov_path, prov)
    if rec is not None:
        rec.event("choose", "clip_pick", {"entry": entry_key, "winner": winner_key, "previous": cur,
                                          "decided_by": AUTONOMOUS})
    return path


# --- log -----------------------------------------------------------------------------------------
def log_decision(title_root: Path, scope: str, decision: Decision, report_path: Path, policy_version: int) -> None:
    """Append the `pick` row (row shape of scripts/decide.py plus scope, status, winner, policy version, report)."""
    what = f"pick judge: {decision.status} for {scope}" + (f", winner {decision.winner}" if decision.winner else "")
    evidence = (f"scores {json.dumps(decision.scores, sort_keys=True)}; margin {decision.margin}; "
                f"{'; '.join(str(r) for r in decision.reasons)}")
    _append_row(title_root, {
        "at": _now(), "kind": "pick", "what": what, "evidence": evidence, "authority": AUTHORITY,
        "scope": scope, "status": decision.status, "winner": decision.winner, "margin": decision.margin,
        "scores": decision.scores, "policy_version": policy_version, "report": _rel(report_path, title_root)})


def _log_revert(title_root: Path, scope: str, key: str, what: str) -> None:
    _append_row(title_root, {"at": _now(), "kind": "outcome", "what": f"reverted {key} of {scope}: {what}",
                             "evidence": "pick reverted by root; the previous state is restored",
                             "outcome": "reverted", "authority": AUTHORITY, "scope": scope, "key": key})


# --- revert --------------------------------------------------------------------------------------
def revert(rec, scope: str, key: str) -> None:
    """Undo root's pick of `key` in `scope` (stills-<job> or film-<NN>-<scene>-<n>) and log an `outcome` row.

    Stills: a new pick file (author root-revert) puts back the key's entry from the pick file before root's, or
    drops the key when there was none; the other keys stay as they are. Clips: the entry goes back to the
    provenance `previous` value (removed when it had none) and its provenance is dropped. A pick that is not
    root's, or that the owner changed after root wrote it, raises `OwnerPickKept` and nothing changes."""
    if scope.startswith("stills-"):
        what = _revert_stills(rec, scope[len("stills-"):], key)
    else:
        m = _CLIP_SCOPE.fullmatch(scope)
        if not m:
            raise ApplyError(f"scope {scope!r} is neither stills-<job> nor film-<NN>-<scene>-<n>")
        what = _revert_clip(rec, rec.root / "film" / m["film"], key if "/" in key else f"{m['scene']}/{m['n']}")
    _log_revert(rec.root, scope, key, what)


def _revert_stills(rec, job_id: str, key: str) -> str:
    from eav import cli
    docs = _pick_docs(rec, job_id)
    origin = _origin(docs, key)
    if origin is None:
        raise ApplyError(f"{key} has no current pick in {job_id}; nothing to revert")
    i, _entry = origin
    if docs[i].get("decided_by") != AUTONOMOUS:
        raise OwnerPickKept(f"{key} of {job_id} was last picked by the owner (or has no author); root does not revert it")
    before = docs[i - 1] if i > 0 else {}
    prev = (before.get("choices") or {}).get(key)
    now = docs[-1]
    choices = {k: v for k, v in now["choices"].items() if k != key}
    overrides = {k: v for k, v in (now.get("overrides") or {}).items() if k != key}
    advisories = {k: v for k, v in (now.get("advisories") or {}).items() if k != key}
    if prev is not None:
        choices[key] = prev
        if key in (before.get("overrides") or {}):
            overrides[key] = before["overrides"][key]
    version = len(cli._artifacts(rec, "stills_pick", job_id=job_id)) + 1
    extra = {**({"overrides": overrides} if overrides else {}), **({"advisories": advisories} if advisories else {})}
    restored = {key: _author(docs[:i], key)} if prev is not None else {}   # whose pick came back (None: the owner's)
    path = _write(rec.root / "picks" / f"{job_id}.pick-{version}.json",
                  {"job_id": job_id, "choices": choices, **extra, "decided_by": REVERTED, "reverted": key,
                   "restored": restored})
    rec.add_artifact("stills_pick", path, {"job_id": job_id, "choices": choices, "version": version, **extra})
    rec.event("pick", "reverted", {"job_id": job_id, "version": version, "key": key, "decided_by": REVERTED,
                                   "choices": {k: v["candidate"] for k, v in choices.items()}})
    return (f"restored candidate {prev['candidate']}" if prev is not None else "removed the key's pick")


def _revert_clip(rec, film_dir: Path, entry_key: str) -> str:
    path, prov_path = film_dir / "clip-picks.json", film_dir / PROVENANCE
    picks, prov = _read(path, {}), _read(prov_path, {})
    mine = prov.get(entry_key) if isinstance(prov, dict) else None
    if not (isinstance(mine, dict) and mine.get("decided_by") == AUTONOMOUS):
        raise ApplyError(f"{entry_key} was not written by root (no provenance in {prov_path.name}); nothing to revert")
    if picks.get(entry_key) != mine.get("winner"):
        raise OwnerPickKept(f"clip pick {entry_key} was changed by the owner after root wrote it; root does not revert it")
    previous = mine.get("previous")
    if previous is None:
        picks.pop(entry_key, None)
    else:
        picks[entry_key] = previous
    prov.pop(entry_key)
    _write(path, picks)
    _write(prov_path, prov)
    rec.event("choose", "clip_reverted", {"entry": entry_key, "restored": previous})
    return f"restored {previous!r}" if previous is not None else "removed the entry"
