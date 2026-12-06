"""The learning ledger and `eav retro`: what happened to each of root's autonomous picks afterwards (spec, Phase B).

`collect_outcomes(rec, film)` returns one row per `decided_by: root-autonomous` pick row of `<title root>/decisions.jsonl`
(the pick judge's `pick` and `only_eligible` rows, as `choose_apply.log_decision` writes them) that belongs to the film. It
reads only files and record events that already exist: later gate, qc and `film-score` findings that name the pick's shot,
critique findings, re-renders of its scene, a revert, and whether the owner's own pick or clip-pick now differs. It calls
no model, no provider and no network and never writes (`retro` writes the ledger).

Row shape (the contract Task 11 reads; keys are exactly these, none removed):

    scope        the decision row's scope: `stills-<job id>/<still key>` or `film-<NN>-<scene>-<n>`
    key          the still key (`s1-1`) or the clip entry (`<scene>/<n>`)
    decided_at   the decision row's `at`
    overruled    true when the pick or clip-pick in place is not the winner and the latest change to it was the owner's (or
                 unknown: an old pick file has no author); an unreadable clip-picks.json is not an overrule; false for root's own later pick, root's revert and a pick still in place
    rework       true when anything later named the shot and asked for work: a gate, qc, film-score or critique finding, a
                 re-render of its scene, or a revert
    scores       the winner's mean score per dimension over the critics of the pick's report.json (the prediction), {} when
                 the report is missing
    winner       the winner as decided (a candidate number or a take key); policy_version the policy it was decided under
    overall      the decision's weighted score of the winner (None when the row has none)
    status       "pending" (nothing later has checked, named or changed the pick) or "observed" (a film score, qc run or
                 critique round ran after the pick, or a defect, revert or overrule is recorded); pending is not "good"
    defects      [{"source": "gate"|"qc"|"film-score"|"critique"|"rerender"|"revert", "code", "detail", ...}]
    superseded   true when root decided the same scope again later: this row is history and is not judged
                 (winner, policy_version, overall and scores are the prediction: taken from the decision's first ledger row once it
             has one, because report.json is rewritten in place by each new decision; a superseded decision that already has
             rows is carried forward unchanged, only marked superseded)
    observed_at  the latest timestamp among the decision and the evidence behind this row (deterministic: the same files
                 give the same row, so `retro` run twice appends nothing the second time)

The ledger `<title root>/learning/ledger.jsonl` is append-only. `append` refuses a row that rewrites history: a row missing
a required key or with a wrong type, a row for a decision (scope, key, decided_at) whose winner, policy version or scores
(the prediction) differ from the first row recorded for it, a row observed earlier than the decision's latest recorded
observation, and any row when the file has a damaged line. A row identical to the decision's latest one is skipped. A
decision's later rows (a pending row, then the outcome) are new lines; the newest line of a decision is its current state.

`dimension_predictiveness(rows)` says per dimension whether a low score went with a later defect: over the observed,
non-superseded rows that scored the dimension, P(defect | score below LOW_BELOW) minus P(defect | score at or above it), where
a defect is `rework` or `overruled`; 0.0 when either group is empty. Positive means a low score predicted trouble.

`lesson_candidates(rows)` names every pattern (a defect source and code, or an overrule) seen in two or more different picks.

Limits, stated so they are not mistaken for facts: findings are matched to a pick by its shot key (the key, or `<scene>-<n>`
for a clip entry) as a whole token in a finding's fix, key, detail or evidence, so a finding that does not name the shot is
not linked; an overrule of a clip pick made after root's revert is not seen as an overrule of the reverted decision; evidence
is timed by the record's events (`quality/film_scored`, `qc`, `critique`/`round`, `film`/`scene_assembled`), the report
files themselves carry no clock."""
import datetime
import fcntl
import json
import math
import re
from pathlib import Path

from eav import choose_apply
from eav.record import Record

LEDGER = Path("learning") / "ledger.jsonl"
REQUIRED = ("scope", "key", "decided_at", "overruled", "rework", "scores")
IMMUTABLE = ("winner", "policy_version", "scores")       # the prediction: never changes for a decision
LOW_BELOW = 3.0                                          # a mean dimension score under this is "low" (policy evidence_below)
MIN_PATTERN = 2                                          # a pattern seen this often becomes a lesson candidate
DETAIL_MAX = 160
SOURCES = ("gate", "qc", "film-score", "critique", "rerender", "revert")
_STILLS = re.compile(r"stills-(?P<job>.+)/(?P<key>[^/]+)")
_CLIP = re.compile(r"film-(?P<film>\d+)-(?P<scene>.+)-(?P<n>\d+)")


class LedgerError(Exception):
    """The ledger cannot take the row, or cannot be read; `next_action` says what to do."""

    def __init__(self, message, next_action="fix the ledger line named above, then run retro again"):
        super().__init__(message)
        self.next_action = next_action


def _ts(s):
    try:
        t = datetime.datetime.fromisoformat(str(s))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def _not_before(a, b) -> bool:
    """a >= b as times (an unreadable time counts as not before)."""
    ta, tb = _ts(a), _ts(b)
    return ta is not None and tb is not None and ta >= tb


def _latest(*times):
    ts = [(t, s) for s in times if s and (t := _ts(s)) is not None]
    return max(ts)[1] if ts else None


# --- the ledger ----------------------------------------------------------------------------------
def ledger_path(title_root) -> Path:
    return Path(title_root) / LEDGER


def _ident(row) -> tuple:
    return row["scope"], row["key"], row["decided_at"]


def _check_row(row) -> None:
    if not isinstance(row, dict):
        raise LedgerError(f"a ledger row must be an object, not {type(row).__name__}")
    missing = [k for k in REQUIRED if k not in row]
    if missing:
        raise LedgerError(f"ledger row lacks {', '.join(missing)}")
    for k in ("scope", "key", "decided_at"):
        if not isinstance(row[k], str) or not row[k]:
            raise LedgerError(f"ledger row {k} must be a non-empty string")
    for k in ("overruled", "rework"):
        if not isinstance(row[k], bool):
            raise LedgerError(f"ledger row {k} must be true or false")
    if not isinstance(row["scores"], dict):
        raise LedgerError("ledger row scores must be an object of dimension to score")
    try:
        json.dumps(row, allow_nan=False)
    except (TypeError, ValueError) as e:
        raise LedgerError(f"ledger row is not plain finite JSON ({e})") from None


def read(title_root) -> list:
    """Every ledger row, oldest first; [] when there is no ledger. A damaged line raises LedgerError."""
    path = ledger_path(title_root)
    try:
        text = path.read_text("utf-8")
    except FileNotFoundError:
        return []
    except OSError as e:
        raise LedgerError(f"{path} cannot be read ({type(e).__name__})") from e
    return _parse(path, text)


def _parse(path, text) -> list:
    rows = []
    if text and not text.endswith("\n"):
        raise LedgerError(f"{path} ends in a partial line; the ledger is append-only, so it is not repaired here")
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            _check_row(row)
        except (ValueError, LedgerError) as e:
            raise LedgerError(f"{path} line {n} is damaged ({e})") from None
        rows.append(row)
    return rows


def _append(title_root, row) -> bool:
    """Append `row` unless it repeats the decision's latest row; True when a line was written."""
    _check_row(row)
    path = ledger_path(title_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        mine = [r for r in _parse(path, f.read()) if _ident(r) == _ident(row)]
        if mine:
            first, last = mine[0], mine[-1]
            for k in IMMUTABLE:
                if first.get(k) != row.get(k):
                    raise LedgerError(f"{row['scope']} {row['key']}: {k} would change from {first.get(k)!r} to "
                                      f"{row.get(k)!r}; the ledger is append-only and the prediction is never rewritten")
            if row == last:
                return False
            before, after = _ts(last.get("observed_at")), _ts(row.get("observed_at"))
            if before is not None and (after is None or after < before):
                raise LedgerError(f"{row['scope']} {row['key']}: observed_at {row.get('observed_at')!r} is earlier than "
                                  f"the recorded {last.get('observed_at')!r}; history is not rewritten")
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")
        f.flush()
    return True


def append(title_root, row: dict) -> None:
    """Add one row to <title root>/learning/ledger.jsonl (see the module doc for what is refused). LedgerError."""
    _append(title_root, row)


def current(rows) -> list:
    """The newest row of each decision, in the order the decisions were first recorded."""
    out = {}
    for r in rows:
        out[_ident(r)] = r
    return list(out.values())


# --- evidence ------------------------------------------------------------------------------------
def _json(path):
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except (OSError, ValueError):
        return None


def _decision_rows(root: Path) -> tuple:
    """(rows, the number of damaged lines skipped) of <title root>/decisions.jsonl; ([], 0) when it does not exist.
    A file that cannot be read or decoded raises LedgerError: no outcome is guessed from half a log."""
    path = root / "decisions.jsonl"
    try:
        lines = path.read_text("utf-8").splitlines()
    except FileNotFoundError:
        return [], 0
    except (OSError, UnicodeDecodeError) as e:
        raise LedgerError(f"{path} cannot be read ({type(e).__name__}); retro learns from nothing it cannot read",
                          f"restore {path} from git or its backup, then run retro again") from e
    out, damaged = [], 0
    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            row = None
        if isinstance(row, dict):
            out.append(row)
        else:
            damaged += 1
    return out, damaged


def _aliases(kind: str, key: str) -> set:
    """The names a finding may use for this pick: a still key `<scene>-<n>`, a clip entry `<scene>/<n>`."""
    scene, sep, n = key.rpartition("/" if kind == "clip" else "-")
    if not (sep and scene and n.isdigit()):
        return {key}
    return {f"{scene}-{n}", f"{scene}/{n}"}


def _names(aliases: set, *texts) -> bool:
    """Does any text name one of the aliases as a whole token?"""
    for text in texts:
        for a in aliases:
            if re.search(rf"(?<![\w\-]){re.escape(a)}(?![\w\-/])", str(text)):
                return True
    return False


def _short(text) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= DETAIL_MAX else text[:DETAIL_MAX - 3] + "..."


def _job_targets(events) -> dict:
    out = {}
    for e in events:
        if (e["stage"], e["result"]) == ("cli", "job_target"):
            out[e["detail"].get("job_id")] = e["detail"].get("target")
    return out


def _events(events, stage, result, decided, target=None) -> list:
    """The events of `stage`/`result` (for `target` when it names one) at or after `decided`."""
    return [e for e in events if e["stage"] == stage and e["result"] == result and _not_before(e["at"], decided)
            and (target is None or e["detail"].get("target") in (None, target))]


def _predicted(root: Path, row: dict) -> dict:
    """The winner's mean score per dimension over the critics of the decision's report.json ({} when unreadable)."""
    rel = row.get("report")
    doc = _json(root / rel) if isinstance(rel, str) else None
    if not isinstance(doc, dict):
        return {}
    sums = {}
    for rev in doc.get("reviews") or []:
        if not isinstance(rev, dict) or rev.get("role") != "critic":
            continue
        got = (rev.get("scores") or {}).get(str(row.get("winner")))
        if not isinstance(got, dict):
            continue
        for dim, v in got.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
                sums.setdefault(dim, []).append(float(v))
    return {d: round(sum(v) / len(v), 4) for d, v in sorted(sums.items())}


def _film_score(root, events, decided, target, aliases, hits) -> list:
    out = []
    ev = _events(events, "quality", "film_scored", decided, target)
    if not ev:
        return out
    hits.append(ev[-1]["at"])
    doc = _json(root / (ev[-1]["detail"].get("path") or f"quality/{target}.json"))
    for f in (doc or {}).get("findings") or []:
        if not isinstance(f, dict):
            continue
        fix = str(f.get("fix", ""))
        if fix.partition(":")[2] in aliases or _names(aliases, f.get("detail", "")):
            out.append({"source": "film-score", "code": f"{f.get('category')}/{fix.partition(':')[0]}",
                        "fix": fix, "detail": _short(f.get("detail", "")), "at": ev[-1]["at"]})
    return out


def _qc(root, events, decided, target, aliases, hits) -> list:
    out = []
    ev = _events(events, "qc", "pass", decided) + _events(events, "qc", "fail", decided)
    if not ev:
        return out
    at = max(ev, key=lambda e: _ts(e["at"]))["at"]
    hits.append(at)
    item = ((_json(root / "qc" / "report.json") or {}).get("items") or {}).get(target) or {}
    for part in ("faces", "identity"):
        sec = item.get(part) or {}
        for f in sec.get("flagged") or []:
            if not isinstance(f, dict):
                continue
            shot = f"{f.get('scene')}-{f.get('shot')}" if f.get("scene") is not None else ""
            if _names(aliases, f.get("key", ""), shot):
                out.append({"source": "gate", "code": f"{part}/{f.get('kind') or f.get('verdict') or 'flagged'}",
                            "detail": _short(f.get("detail") or "; ".join(map(str, f.get("reasons") or []))
                                             or f.get("key", "")), "at": at})
        for k in sec.get("fails") or []:
            if _names(aliases, k):
                out.append({"source": "qc", "code": f"{part}/fail", "detail": _short(f"{part} fail {k}"), "at": at})
    return out


def _critique(root, events, decided, target, aliases, hits) -> list:
    out = []
    for e in _events(events, "critique", "round", decided, target):
        n = e["detail"].get("round")
        hits.append(e["at"])
        doc = _json(root / "make" / "critique" / f"round-{int(n):02d}" / "findings.json") if isinstance(n, int) else None
        for f in (doc or {}).get("findings") or []:
            fix = f.get("fix") or {}
            if _names(aliases, " ".join(map(str, f.get("evidence") or [])), f.get("measured", ""),
                      fix.get("command", ""), " ".join(map(str, fix.get("argv") or []))):
                out.append({"source": "critique", "code": str(f.get("id")), "round": n,
                            "detail": _short(f.get("measured", "")), "at": e["at"]})
    return out


def _stills_state(rec, job, key, winner, superseded):
    """Is a stills pick overruled? True when the latest pick of the key is not root's winner and the latest change to
    the key, after root's pick file, was made by a file that is neither root's autonomous pick nor root's revert (the
    owner's, or one with no author). The owner choosing root's winner again is not an overrule."""
    docs = choose_apply._pick_docs(rec, job)
    start = None
    for i, d in enumerate(docs):
        cand = choose_apply._candidate((d.get("choices") or {}).get(key))
        before = choose_apply._candidate((docs[i - 1].get("choices") or {}).get(key)) if i else None
        if d.get("decided_by") == choose_apply.AUTONOMOUS and cand is not None and str(cand) == str(winner) and cand != before:
            start = i
    if start is None or superseded:
        return False
    last = choose_apply._candidate((docs[-1].get("choices") or {}).get(key))
    if last is not None and str(last) == str(winner):
        return False                                    # the pick in place is root's winner again
    for i in range(len(docs) - 1, start, -1):           # who made the latest change to the key
        now = choose_apply._candidate((docs[i].get("choices") or {}).get(key))
        before = choose_apply._candidate((docs[i - 1].get("choices") or {}).get(key))
        if now != before:
            return docs[i].get("decided_by") not in (choose_apply.AUTONOMOUS, choose_apply.REVERTED)
    return False


def _clip_state(root: Path, target, entry, winner, superseded, reverted) -> bool:
    """A clip pick is overruled when a readable clip-picks.json no longer holds the winner and root did not revert or
    redecide it. A missing, damaged or non-object file is not an overrule (and observes nothing)."""
    if superseded or reverted:
        return False
    picks = _json(root / "film" / target / "clip-picks.json")
    if not isinstance(picks, dict):     # missing, damaged or not an object: nothing shows the owner changed anything
        return False
    return picks.get(entry) != winner


def collect_outcomes(rec, film) -> list:
    """One outcome row (module doc) per root-autonomous pick row of `film`, in decision order. Reads only."""
    root, target = Path(rec.root), f"film-{int(film):02d}"
    events = rec.data["events"]
    jobs = _job_targets(events)
    rows, _ = _decision_rows(root)
    try:
        ledger = read(root)
    except LedgerError:
        ledger = []                     # retro's append reports a damaged ledger; here it only means no prior rows
    first, last = {}, {}
    for lr in ledger:
        first.setdefault(_ident(lr), lr)
        last[_ident(lr)] = lr
    picks = []
    for r in rows:
        if r.get("decided_by") != choose_apply.AUTONOMOUS or r.get("kind") != "pick" \
                or r.get("status") not in choose_apply.APPLICABLE or not r.get("winner") \
                or not isinstance(r.get("scope"), str) or not isinstance(r.get("at"), str):
            continue
        s = _STILLS.fullmatch(r["scope"])
        c = None if s else _CLIP.fullmatch(r["scope"])
        if s and jobs.get(s["job"]) == target:
            picks.append((r, "still", s["job"], s["key"]))
        elif c and f"film-{c['film']}" == target:
            picks.append((r, "clip", None, f"{c['scene']}/{c['n']}"))
    out = []
    for i, (r, kind, job, key) in enumerate(picks):
        decided = r["at"]
        ident = (r["scope"], key, decided)
        superseded = any(p[0]["scope"] == r["scope"] for p in picks[i + 1:])   # root decided it again, later in the log
        if superseded and ident in last:     # history: its last row stands, only marked superseded (observed_at kept)
            out.append({**last[ident], "superseded": True, "overruled": False})
            continue
        aliases = _aliases(kind, key)
        reverts = [x for x in rows if x.get("kind") == "outcome" and x.get("outcome") == "reverted"
                   and _not_before(x.get("at"), decided)
                   and ((kind == "still" and x.get("scope") == r["scope"].rpartition("/")[0] and x.get("key") == key)
                        or (kind == "clip" and x.get("scope") == r["scope"]))]
        hits, defects = [], []
        if not superseded:
            defects += _film_score(root, events, decided, target, aliases, hits)
            defects += _qc(root, events, decided, target, aliases, hits)
            defects += _critique(root, events, decided, target, aliases, hits)
            sid = key.rpartition("/" if kind == "clip" else "-")[0]
            made = [e for e in _events(events, "film", "scene_assembled", decided, target) if e["detail"].get("scene") == sid]
            if len(made) > 1:       # the first cut consumes the pick; each later one redoes the scene
                defects.append({"source": "rerender", "code": "scene_assembled", "count": len(made) - 1,
                                "detail": f"scene {sid} was assembled {len(made)} times after the pick",
                                "at": made[-1]["at"]})
            hits += [d["at"] for d in defects if d["source"] == "rerender"]
            for x in reverts:
                defects.append({"source": "revert", "code": "reverted", "detail": _short(x.get("what", "")),
                                "at": x.get("at")})
        overruled = (_stills_state(rec, job, key, r["winner"], superseded) if kind == "still"
                     else _clip_state(root, target, key, r["winner"], superseded, bool(reverts)))
        rework = bool(defects)
        if ident in first:          # the prediction is what the first row recorded; report.json is rewritten per decision
            f0 = first[ident]
            pred = {k: f0.get(k) for k in ("winner", "policy_version", "overall", "scores")}
        else:                       # a superseded decision never seen before: its report.json now holds a newer one
            pred = {"winner": r["winner"], "policy_version": r.get("policy_version"),
                    "overall": (r.get("scores") or {}).get(r["winner"]) if isinstance(r.get("scores"), dict) else None,
                    "scores": {} if superseded else _predicted(root, r)}
        out.append({
            "scope": r["scope"], "key": key, "decided_at": decided, "overruled": overruled, "rework": rework, **pred,
            "status": "observed" if (hits or defects or overruled) else "pending",
            "defects": defects, "superseded": superseded,
            "observed_at": _latest(decided, *hits, *[d.get("at") for d in defects]) or decided})
    return out


# --- measures ------------------------------------------------------------------------------------
def dimension_predictiveness(rows: list) -> dict:
    """Per dimension: P(defect | low score) - P(defect | not low) over the observed, non-superseded rows (module doc)."""
    seen = {}
    for r in current(rows):
        if r.get("superseded") or r.get("status") == "pending":
            continue
        bad = bool(r.get("rework") or r.get("overruled"))
        for dim, v in (r.get("scores") or {}).items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
                seen.setdefault(dim, {True: [], False: []})[v < LOW_BELOW].append(bad)
    out = {}
    for dim, g in sorted(seen.items()):
        if g[True] and g[False]:
            out[dim] = round(sum(g[True]) / len(g[True]) - sum(g[False]) / len(g[False]), 4)
        else:
            out[dim] = 0.0
    return out


def lesson_candidates(rows: list) -> list:
    """One line per pattern seen in MIN_PATTERN or more different picks (newest row of each decision)."""
    seen = {}
    for r in current(rows):
        if r.get("superseded"):
            continue
        sigs = {f"{d.get('source')}:{d.get('code')}": d.get("detail", "") for d in r.get("defects") or []}
        if r.get("overruled"):
            sigs["overruled"] = "the owner replaced root's pick"
        for sig, detail in sigs.items():
            seen.setdefault(sig, []).append((f"{r['scope']} {r['key']}", detail))
    out = []
    for sig, hits in sorted(seen.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(hits) >= MIN_PATTERN:
            where = ", ".join(w for w, _ in hits[:3]) + (f" and {len(hits) - 3} more" if len(hits) > 3 else "")
            out.append(f"{sig} seen in {len(hits)} picks ({where}): {hits[0][1] or 'no detail'}")
    return out


def _pct(n, d) -> str:
    return f"{100.0 * n / d:.0f}% ({n}/{d})" if d else "n/a (0/0)"


# --- the command ---------------------------------------------------------------------------------
def run(root, film) -> int:
    """`eav retro`: append the film's outcome rows, print the rates and the lesson candidates. LedgerError on a
    refused row (the others are still appended)."""
    from eav import cli
    root = Path(root)
    rec = Record.load(root)
    target = f"film-{int(film):02d}"
    rows = collect_outcomes(rec, film)
    damaged = _decision_rows(root)[1]
    if damaged:
        print(f"  WARNING: {damaged} damaged line(s) in {root / 'decisions.jsonl'} were skipped; picks on them are not learned from")
    if not rows:
        print(f"retro {target}: no root-autonomous picks to learn from (decisions.jsonl has none for this film).")
        print(f"Next: {cli.PROG} choose --root {root} --job <stills job>   (or --film {int(film)} --shot SCENE/N), then --apply")
        return 0
    added, refused = 0, []
    for r in rows:
        try:
            added += _append(root, r)
        except LedgerError as e:
            refused.append(str(e))
    live = [r for r in rows if not r["superseded"]]
    over = sum(r["overruled"] for r in live)
    work = sum(r["rework"] for r in live)
    pend = sum(r["status"] == "pending" for r in live)
    print(f"retro {target}: {len(live)} autonomous pick(s), {pend} pending; overrule rate {_pct(over, len(live))}, "
          f"rework rate {_pct(work, len(live))}; ledger +{added} row(s), {len(rows) - added - len(refused)} unchanged "
          f"({ledger_path(root)})")
    for r in live:
        flags = ", ".join(x for x in ("overruled" if r["overruled"] else "", "rework" if r["rework"] else "",
                                      r["status"] if r["status"] == "pending" else "") if x) or "observed, clean"
        print(f"  {r['scope']} {r['key']}: {flags}" + "".join(f"; {d['source']} {d['code']}" for d in r["defects"][:3]))
    full = read(root)
    pred = dimension_predictiveness(full)
    if pred:
        print("  predictiveness (low score minus not-low, defect rate): "
              + ", ".join(f"{d} {v:+.2f}" for d, v in pred.items()))
    cands = lesson_candidates(full)
    for c in cands:
        print(f"  Lesson candidate: {c}")
    for why in refused:
        print(f"  REFUSED: {why}")
    if refused:
        raise LedgerError(f"{len(refused)} outcome row(s) refused; the rest were appended",
                          "history is never rewritten: read the REFUSED lines, record a new decision instead")
    print(f"Next: " + (f"root decides whether each lesson candidate goes into references/lessons.md (or a shotlint advice code)"
                       if cands else f"{cli.PROG} retro --root {root} --film {int(film)} again after the next film score, qc or critique round"))
    return 0
