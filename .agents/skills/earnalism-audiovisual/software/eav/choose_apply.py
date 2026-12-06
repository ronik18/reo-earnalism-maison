"""Apply, record, log and revert the pick judge's decisions (references/choose-policy.json, the spec's "Applying").

Nothing here judges: `choose_decide.decide` already did. This module writes the winner the same way the owner's own
picks are written, marks every write as root's, and never overwrites a pick the owner made.

- Stills go through `cli.cmd_pick` (imported inside the functions: `cli` never imports this module at module level, so
  there is no cycle). The pick file and the `pick` event carry `decided_by: "root-autonomous"`. `keep_prior=True`
  makes a plain job keep its other keys' picks verbatim (file, sha256, overrides, advisories; not re-gated), as a
  scene-bound job already does. A winner whose gate needs review is passed as `--override KEY=reason` with the
  reviewers' cited reason (only from `review_overrides`); `--override-fail` is never set, so a certain-fail winner
  makes `cmd_pick` stop and nothing is recorded.
- Clips go into `<film dir>/clip-picks.json` as `"<scene>/<n>": "<take key>"`, with provenance beside it in
  `clip-picks.provenance.json`: `{"<scene>/<n>": [{"value", "decided_by", "at", "previous"}, ...]}`, one record per
  root write, newest last; `previous` is the entry's value before that write (null: none). Both files are written
  atomically (temp file, os.replace), provenance first, so a crash between them leaves a record whose value is not the
  one in clip-picks.json, which reads as not root's.
- Authorship. A pick is the owner's (or unknown: old pick files carry no author) unless it is root's: for stills the
  pick file that last changed its key (by candidate number) says `decided_by: "root-autonomous"`; for clips the
  entry's current value is the `value` of a root-autonomous provenance record. Such a pick is never overwritten or
  reverted here: apply and revert raise `OwnerPickKept` (apply may instead collect them into a `refused` list).
- `revert` restores the previous state and appends an `outcome` row; it touches nothing else.
- `log_decision` appends the `pick` row to `<title root>/decisions.jsonl` in the row shape of scripts/decide.py."""
import datetime
import json
import math
import os
import re
import tempfile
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
    """Write JSON atomically: a temp file in the same folder, then os.replace."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


def _nonfinite(obj, where="row"):
    """The path of the first NaN or infinite number in `obj`, or None."""
    if isinstance(obj, float) and not math.isfinite(obj):
        return where
    if isinstance(obj, dict):
        for k, v in obj.items():
            hit = _nonfinite(v, f"{where}.{k}")
            if hit:
                return hit
    if isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            hit = _nonfinite(v, f"{where}[{i}]")
            if hit:
                return hit
    return None


def _append_row(title_root: Path, row: dict) -> None:
    """One line of <title root>/decisions.jsonl, None fields left out, as scripts/decide.py writes it. A NaN or
    infinite number would make the line invalid JSON: ApplyError naming it, nothing written."""
    row = {k: v for k, v in row.items() if v is not None}
    try:
        line = json.dumps(row, ensure_ascii=False, allow_nan=False)
    except ValueError:
        raise ApplyError(f"the decision row has a non-finite number at {_nonfinite(row)}; not logged") from None
    path = Path(title_root) / "decisions.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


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


def _candidate(entry):
    return entry.get("candidate") if isinstance(entry, dict) else None


def _origin(docs: list, key: str):
    """Index of the pick file that last changed `key`'s candidate, or None when the latest pick lacks the key.
    A file that merely kept the same candidate (a pick that carries the other keys over, even with a rebuilt file
    or sha256) is not the origin. A file `revert` wrote puts an earlier pick back: its origin is that pick's."""
    if not docs or key not in (docs[-1].get("choices") or {}):
        return None
    return _origin_at(docs, len(docs) - 1, key)


def _origin_at(docs: list, i: int, key: str):
    cand = _candidate(docs[i]["choices"][key])
    while i > 0 and _candidate((docs[i - 1].get("choices") or {}).get(key)) == cand:
        i -= 1
    if docs[i].get("decided_by") == REVERTED and docs[i].get("reverted") == key:
        for j in range(i - 1, -1, -1):                  # the pick it put back: the newest earlier file with it
            if _candidate((docs[j].get("choices") or {}).get(key)) == cand:
                return _origin_at(docs, j, key)
    return i


def _author(docs: list, key: str):
    """Who made the current pick of `key`: its origin file's decided_by (None: the owner, or unknown)."""
    o = _origin(docs, key)
    return None if o is None else docs[o].get("decided_by")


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
    without it `OwnerPickKept` is raised before anything is written. Every other key's current pick is kept
    verbatim (`keep_prior`: same file, sha256, overrides and advisories, not re-gated), so an owner's override never
    blocks a later autonomous pick. The choices file is written to <root>/choose/stills-<job>/choices.json (also
    when there is nothing to apply) and returned. `cli.cmd_pick` is called with decided_by root-autonomous,
    `override` KEY=reason from `review_overrides` only and never `override_fail`; its `Stop` (a certain-fail
    winner, an unreviewed gate verdict) propagates and nothing is recorded."""
    from eav import cli
    docs = _pick_docs(rec, job_id)
    latest = dict(docs[-1]["choices"]) if docs else {}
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
    path = _write(rec.root / "choose" / f"stills-{job_id}" / "choices.json", todo)
    if not todo:
        return path
    import argparse
    overrides = [f"{k}={review_overrides[k]}" for k in sorted(todo) if review_overrides.get(k)]
    cli.cmd_pick(argparse.Namespace(root=rec.root, job=job_id, choices=str(path), override=overrides or None,
                                    override_fail=None, decided_by=AUTONOMOUS, keep_prior=True))
    return path


# --- clips ---------------------------------------------------------------------------------------
def _read_text(path: Path):
    try:
        return Path(path).read_text("utf-8")
    except FileNotFoundError:
        return None


def _load_clips(film_dir: Path):
    """(clip-picks dict, provenance dict, the raw text of clip-picks.json or None)."""
    path, prov_path = film_dir / "clip-picks.json", film_dir / PROVENANCE
    raw = _read_text(path)
    try:
        picks = json.loads(raw) if raw is not None else {}
    except ValueError as e:
        raise ApplyError(f"{path} cannot be read ({e}); fix it before root writes to it") from e
    prov = _read(prov_path, {})
    if not isinstance(picks, dict) or not isinstance(prov, dict):
        raise ApplyError(f"{path} and {prov_path} must be JSON objects")
    for k, stack in prov.items():
        if not (isinstance(stack, list) and all(isinstance(r, dict) for r in stack)):
            raise ApplyError(f"{prov_path}: {k!r} must be a list of provenance records")
    return picks, prov, raw


def _root_record(stack: list, cur):
    """Index of the newest root-autonomous record whose value is the entry's current value, else None."""
    if cur is None:
        return None
    for i in range(len(stack) - 1, -1, -1):
        if stack[i].get("decided_by") == AUTONOMOUS and stack[i].get("value") == cur:
            return i
    return None


def _commit_clips(film_dir: Path, picks: dict, prov: dict, raw_before) -> None:
    """Provenance first, then clip-picks.json, each atomic; clip-picks.json re-read before its replace and the
    commit refused (OwnerPickKept) when it changed since it was read."""
    _write(film_dir / PROVENANCE, prov)
    if _read_text(film_dir / "clip-picks.json") != raw_before:
        raise OwnerPickKept(f"{film_dir / 'clip-picks.json'} changed while root was writing it; nothing was recorded")
    _write(film_dir / "clip-picks.json", picks)


def apply_clip(film_dir: Path, scene: str, n: int, winner_key: str, rec=None, refused: list | None = None,
               gate_level: str | None = None) -> Path:
    """Write `"<scene>/<n>": winner_key` into <film_dir>/clip-picks.json (other entries kept) and return that path.

    `gate_level` is the winner's motion-gate verdict level: "fail" (a certain fail) raises `ApplyError`, only the
    owner may pick it. Provenance (a stack per entry, see the module doc) records the write with the value it
    replaced. An entry that exists with another value and is not root's (no root record holds its current value:
    the owner's, or one the owner changed after root wrote it) is left alone and `OwnerPickKept` is raised (or,
    with `refused` a list, (key, reason) is appended and the path returned). The same winner twice changes
    nothing. Both files are written atomically; a concurrent change of clip-picks.json is refused, not overwritten."""
    if gate_level == "fail":
        raise ApplyError(f"clip {scene}/{n}: {winner_key!r} is a certain motion-gate fail; only the owner may pick it")
    film_dir = Path(film_dir)
    entry_key = f"{scene}/{n}"
    path = film_dir / "clip-picks.json"
    picks, prov, raw = _load_clips(film_dir)
    cur = picks.get(entry_key)
    if cur == winner_key:
        return path                                     # nothing to change (root's earlier write, or the owner's)
    stack = prov.get(entry_key, [])
    i = _root_record(stack, cur)
    if cur is not None and i is None:
        why = f"clip pick {entry_key} is the owner's ({cur!r}); root does not overwrite it"
        if refused is None:
            raise OwnerPickKept(why)
        refused.append((entry_key, why))
        return path
    kept = stack[:i + 1] if i is not None else []       # records above it were never applied (a crash): dropped
    prov[entry_key] = kept + [{"value": winner_key, "decided_by": AUTONOMOUS, "at": _now(), "previous": cur}]
    picks[entry_key] = winner_key
    try:
        _commit_clips(film_dir, picks, prov, raw)
    except OwnerPickKept as e:
        if refused is None:
            raise
        refused.append((entry_key, str(e)))
        return path
    if rec is not None:
        rec.event("choose", "clip_pick", {"entry": entry_key, "winner": winner_key, "previous": cur,
                                          "decided_by": AUTONOMOUS})
    return path


# --- log -----------------------------------------------------------------------------------------
def log_decision(title_root: Path, scope: str, decision: Decision, report_path: Path, policy_version: int,
                 reviewers: list | None = None) -> None:
    """Append the `pick` row (row shape of scripts/decide.py plus scope, status, winner, margin, scores, reviewers,
    policy version, report and decided_by root-autonomous). A NaN in the decision raises `ApplyError`."""
    what = f"pick judge: {decision.status} for {scope}" + (f", winner {decision.winner}" if decision.winner else "")
    evidence = (f"scores {json.dumps(decision.scores, sort_keys=True)}; margin {decision.margin}; "
                f"{'; '.join(str(r) for r in decision.reasons)}")
    _append_row(title_root, {
        "at": _now(), "kind": "pick", "what": what, "evidence": evidence, "authority": AUTHORITY,
        "decided_by": AUTONOMOUS, "scope": scope, "status": decision.status, "winner": decision.winner,
        "margin": decision.margin, "scores": decision.scores, "reviewers": list(reviewers or []),
        "policy_version": policy_version, "report": _rel(report_path, title_root)})


def _log_revert(title_root: Path, scope: str, key: str, what: str) -> None:
    _append_row(title_root, {"at": _now(), "kind": "outcome", "what": f"reverted {key} of {scope}: {what}",
                             "evidence": "pick reverted by root; the previous state is restored",
                             "outcome": "reverted", "authority": AUTHORITY, "decided_by": REVERTED,
                             "scope": scope, "key": key})


# --- revert --------------------------------------------------------------------------------------
def revert(rec, scope: str, key: str) -> None:
    """Undo root's pick of `key` in `scope` (stills-<job> or film-<NN>-<scene>-<n>) and log an `outcome` row.

    Stills: a new pick file (author root-revert, naming the reverted key) puts back the key's entry from the pick
    file before root's, or drops the key when there was none; the other keys stay as they are, and a restored
    pick of root's is still root's. Clips: the newest root record is popped, the entry goes back to its `previous`
    value (removed when it had none) and the earlier record that wrote that value stays. A pick that is not
    root's, or that the owner changed after root wrote it, raises `OwnerPickKept` and nothing changes. For a clip
    scope, a `key` with a "/" must be the scope's own <scene>/<n>."""
    if scope.startswith("stills-"):
        what = _revert_stills(rec, scope[len("stills-"):], key)
    else:
        m = _CLIP_SCOPE.fullmatch(scope)
        if not m:
            raise ApplyError(f"scope {scope!r} is neither stills-<job> nor film-<NN>-<scene>-<n>")
        own = f"{m['scene']}/{m['n']}"
        if "/" in key and key != own:
            raise ApplyError(f"key {key!r} is not the scope's clip {own!r}")
        what = _revert_clip(rec, rec.root / "film" / m["film"], own)
    _log_revert(rec.root, scope, key, what)


def _revert_stills(rec, job_id: str, key: str) -> str:
    from eav import cli
    docs = _pick_docs(rec, job_id)
    i = _origin(docs, key)
    if i is None:
        raise ApplyError(f"{key} has no current pick in {job_id}; nothing to revert")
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
    path = _write(rec.root / "picks" / f"{job_id}.pick-{version}.json",
                  {"job_id": job_id, "choices": choices, **extra, "decided_by": REVERTED, "reverted": key})
    rec.add_artifact("stills_pick", path, {"job_id": job_id, "choices": choices, "version": version, **extra})
    rec.event("pick", "reverted", {"job_id": job_id, "version": version, "key": key, "decided_by": REVERTED,
                                   "choices": {k: v["candidate"] for k, v in choices.items()}})
    return (f"restored candidate {prev['candidate']}" if prev is not None else "removed the key's pick")


def _revert_clip(rec, film_dir: Path, entry_key: str) -> str:
    picks, prov, raw = _load_clips(film_dir)
    stack = prov.get(entry_key, [])
    if not stack:
        raise ApplyError(f"{entry_key} was not written by root (no provenance in {PROVENANCE}); nothing to revert")
    cur = picks.get(entry_key)
    i = _root_record(stack, cur)
    if i is None:
        raise OwnerPickKept(f"clip pick {entry_key} was changed by the owner after root wrote it; root does not revert it")
    previous = stack[i].get("previous")
    if previous is None:
        picks.pop(entry_key, None)
    else:
        picks[entry_key] = previous
    if stack[:i]:
        prov[entry_key] = stack[:i]
    else:
        prov.pop(entry_key)
    _commit_clips(film_dir, picks, prov, raw)
    rec.event("choose", "clip_reverted", {"entry": entry_key, "restored": previous})
    return f"restored {previous!r}" if previous is not None else "removed the entry"
