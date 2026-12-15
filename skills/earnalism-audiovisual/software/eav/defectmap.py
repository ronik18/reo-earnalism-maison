"""The reviewer-vocabulary map: what a still reviewer called a defect -> the taxonomy kind it is learned under.

Why (15 Dec 2026): the still review takes any kind text, and the ledger learned only the ones that happened to be a
taxonomy id or alias. Measured over the three titles with a still review that day: 186 records, 554 reviewer
defects, 450 of them (81%) never reached learning/defects.jsonl: `off-canon` 215,
`object` 108, `composition` 78, `people` 16, `style` 13, `extra-figure` 10 (the taxonomy said "extra figure"), `faces` 5,
`other` 3, `face` 1, `geometry` 1. They were printed once as "not learned" and lost.

`classify(reviewer_kind, scope, detail)` reads references/defect-map.json (eav.defect-map/1): ordered rules
{id, reviewer: [kind texts], scope: [anchor|plate|still|clip]?, detail: regex?, kind: taxonomy kind | null, why}; the
first rule that matches decides. A reviewer kind is compared whole, with its separators folded (defects.fold); nothing is
matched by substring. After the rules: the taxonomy's exact match (rule id "taxonomy-exact"), its whole-word match
("taxonomy-words"), else unclassified ("no-rule"). `scope_of(key, media)` is anchor or plate for a reference sheet
candidate (checkline.SHEET's names), else the record's own still or clip.

`learn(root, key, found, sha, at, ...)` is what `still-review record` and `flag` call for one reviewed file. Per defect:

  learned       a row of learning/defects.jsonl (defects.make_row), a SYMPTOM, carrying reviewer_kind, scope, map_rule
                and map_version (and `backfilled_from` when a backfill wrote it), so the classification can be read
                back, derived again or reversed
  present       the ledger already holds this defect of this file (same sha256, source and detail) under the same kind
  retired       the ledger held this very review's row (same `at`) and a person retired it: a replay never restores it,
                under any kind (a reviewer who records the defect again, at a new time, is heard again)
  differs       it holds it under another kind: reported, and changed only with reclassify=True
  reclassified  with reclassify=True: the old row is retired with the reason and the row under the new kind appended
                (it names the old row in `reclassified_from`); nothing is rewritten, and an owner's row stays (only the
                owner's recorded resolution retires it)
  unclassified  kept in learning/unclassified.jsonl (append-only, one entry per defect of a file: `ref`), never dropped
  retained      already kept there
  resolved      kept there earlier, a rule names its kind now: learned, and a row {resolves: ref} is appended there
                (the entry stays: what was unknown, and when it stopped being, is the audit trail)

`backfill(root, apply=False)` replays every record of review/still-review.json through `learn`; without apply it writes
nothing and says what it would do. `report(root)` is what `learn-report` prints: the open unclassified defects by
reviewer kind (add a rule, raise the map's version, backfill), and each ledger kind's incidents and whether any has a
verified cause. One incident is one still key: the three candidates of a sheet with the same fault are one.

No clock (the review's own `at` is the row's), no network. Reads the map lazily, like defects reads the taxonomy.
"""
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path

from . import defects

SCHEMA = "eav.defect-map/1"
PATH = Path(__file__).resolve().parents[2] / "references" / "defect-map.json"
REL_UNCLASSIFIED = Path("learning") / "unclassified.jsonl"
SCOPES = ("anchor", "plate", "still", "clip")
EXACT, WORDS, NO_RULE = "taxonomy-exact", "taxonomy-words", "no-rule"
BUILT_IN = (EXACT, WORDS, NO_RULE)
REVIEW_REL = "review/still-review.json"
STATUSES = ("learned", "resolved", "reclassified", "present", "retired", "differs", "unclassified", "retained")
RECLASSIFIED = "reclassified by"     # how the reason of a reclassifying retirement starts
# a reference sheet candidate's still key (checkline.SHEET, kept equal by a test): anchor-<who>-<state>, plate-<location>-<tod>
_SHEET = re.compile(r"(?P<kind>anchor|plate)-[a-z0-9]+(?:-[a-z0-9]+)+")
_CANDIDATE = re.compile(r"--c\d+$")


def load(path=None) -> dict:
    """The map, checked: every rule has a unique id (not a built-in one), reviewer kinds, a kind of the taxonomy or
    null, a `why`, known scopes and a detail pattern that compiles. ValueError names the first fault."""
    p = Path(path or PATH)
    doc = json.loads(p.read_text(encoding="utf-8"))
    if doc.get("schema") != SCHEMA or not isinstance(doc.get("rules"), list):
        raise ValueError(f"{p}: not an {SCHEMA} file")
    if isinstance(doc.get("version"), bool) or not isinstance(doc.get("version"), int) or doc["version"] < 1:
        raise ValueError(f"{p}: version is a whole number from 1, raised with every change of the rules")
    kinds, seen = defects.kinds(), set()
    for r in doc["rules"]:
        rid = r.get("id") if isinstance(r, dict) else None
        if not isinstance(rid, str) or not rid.strip() or rid in seen or rid in BUILT_IN:
            raise ValueError(f"{p}: rule id {rid!r} is missing, repeated or a built-in id")
        seen.add(rid)
        names = r.get("reviewer")
        if not isinstance(names, list) or not names or any(not isinstance(n, str) or not defects.fold(n) for n in names):
            raise ValueError(f"{p}: rule {rid}: reviewer is a list of the reviewers' kind texts")
        if r.get("kind") is not None and r["kind"] not in kinds:
            raise ValueError(f"{p}: rule {rid}: kind {r.get('kind')!r} is not a kind of references/defect-kinds.json")
        if "kind" not in r:
            raise ValueError(f"{p}: rule {rid}: kind is a taxonomy kind, or null to keep the defect unclassified")
        if not isinstance(r.get("why"), str) or not r["why"].strip():
            raise ValueError(f"{p}: rule {rid}: why is empty (the evidence the rule rests on)")
        if "scope" in r and (not isinstance(r["scope"], list) or not r["scope"] or any(s not in SCOPES for s in r["scope"])):
            raise ValueError(f"{p}: rule {rid}: scope is a list of {', '.join(SCOPES)}")
        if "detail" in r:
            try:
                re.compile(r["detail"])
            except (re.error, TypeError):
                raise ValueError(f"{p}: rule {rid}: detail is not a regular expression") from None
        if set(r) - {"id", "reviewer", "scope", "detail", "kind", "why"}:
            raise ValueError(f"{p}: rule {rid}: unknown field(s) {sorted(set(r) - {'id', 'reviewer', 'scope', 'detail', 'kind', 'why'})}")
    return doc


def version_of(doc) -> str:
    return f"{doc['schema']}#{doc['version']}"


def scope_of(key, media=None) -> str:
    """anchor or plate for a reference sheet candidate (by its key, `--cN` aside), else the record's media: clip or still."""
    m = _SHEET.fullmatch(_CANDIDATE.sub("", str(key or "")))
    if m:
        return m["kind"]
    return "clip" if media == "clip" else "still"


def _text(detail) -> str:
    return detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False, sort_keys=True)


def classify(reviewer_kind, scope=None, detail="", doc=None) -> dict:
    """{"kind": a taxonomy kind or None, "rule": the rule id that decided (or a built-in one), "map_version"} for one
    reviewer defect; see the module doc for the order."""
    doc = doc if doc is not None else load()
    name, text = defects.fold(reviewer_kind), _text(detail)
    out = {"map_version": version_of(doc)}
    for r in doc["rules"] if name else []:
        if name not in {defects.fold(n) for n in r["reviewer"]}:
            continue
        if "scope" in r and scope not in r["scope"]:
            continue
        if "detail" in r and not re.search(r["detail"], text, re.IGNORECASE):
            continue
        return {"kind": r["kind"], "rule": r["id"], **out}
    kind = defects.exact(reviewer_kind)
    if kind:
        return {"kind": kind, "rule": EXACT, **out}
    kind = defects.words(reviewer_kind)
    return {"kind": kind, "rule": WORDS if kind else NO_RULE, **out}


def ref_of(sha, reviewer_kind, detail, source) -> str:
    """The identity of one reviewer defect of one file: what an unclassified entry is kept and resolved under."""
    body = json.dumps([str(sha), str(reviewer_kind), _text(detail), str(source)], ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def unclassified_path(root) -> Path:
    return Path(root) / REL_UNCLASSIFIED


def read_unclassified(root) -> list:
    """Every line of <root>/learning/unclassified.jsonl, in order ([] without the file); a damaged line is refused."""
    p = unclassified_path(root)
    return defects._parse(p, p.read_text(encoding="utf-8")) if p.is_file() else []


def open_unclassified(rows) -> list:
    """The entries no later {resolves: ref} row answers, in order."""
    done = {r.get("resolves") for r in rows if isinstance(r, dict) and r.get("resolves")}
    return [r for r in rows if isinstance(r, dict) and r.get("ref") and not r.get("resolves") and r["ref"] not in done]


def _append(root, row: dict, same) -> bool:
    """Append one line under a lock (flushed, fsynced) unless `same(existing rows)` says it is there; never rewrites."""
    p = unclassified_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        have = f.read()
        if same(defects._parse(p, have)):
            return False
        if have and not have.endswith("\n"):
            raise ValueError(f"{p}: the last line is unterminated; repair it by hand before appending")
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return True


def retain(root, entry: dict) -> bool:
    """Keep one unclassified reviewer defect; False when its `ref` is kept already (an entry is written once)."""
    for k in ("ref", "reviewer_kind", "key", "item", "sha256", "source", "at", "record", "map_rule", "map_version"):
        if not isinstance(entry.get(k), str) or not entry[k].strip():
            raise ValueError(f"an unclassified entry needs a non-empty {k}")
    if "detail" not in entry or entry.get("resolves"):
        raise ValueError("an unclassified entry carries the reviewer's detail and resolves nothing")
    return _append(root, entry, lambda rows: any(r.get("ref") == entry["ref"] and not r.get("resolves") for r in rows))


def resolve(root, ref: str, kind: str, rule: str, map_version: str, at: str) -> bool:
    """Mark a kept entry resolved (a rule names its kind now); the entry itself is never removed or changed."""
    if kind not in defects.kinds():
        raise ValueError(f"an entry is resolved to a kind of references/defect-kinds.json, not {kind!r}")
    if not any(r.get("ref") == ref for r in open_unclassified(read_unclassified(root))):
        return False
    row = {"resolves": ref, "kind": kind, "map_rule": rule, "map_version": map_version, "at": at}
    return _append(root, row, lambda rows: any(r.get("resolves") == ref for r in rows))


def _same_defect(row, sha, source, detail) -> bool:
    return row.get("sha256") == sha and row.get("source") == source and _text(row.get("detail")) == _text(detail)


def _ledger_state(root) -> dict:
    """The ledger as `learn` needs it: the live symptom rows, and the rows a person retired (a row retired only to be
    reclassified is not among them: its defect is learned again under the kind the map names now)."""
    rows = defects.read(root)
    live = defects.live(rows)
    alive = {defects.row_hash(r) for r in live}
    why = {r["supersedes"]: str(r.get("reason") or "") for r in rows if r.get("supersedes")}
    retired = [r for r in rows if not r.get("supersedes") and not r.get("verifies") and defects.row_hash(r) not in alive
               and not why.get(defects.row_hash(r), "").startswith(RECLASSIFIED)]
    kept = read_unclassified(root)
    return {"ledger": live, "retired": retired, "open": {r["ref"] for r in open_unclassified(kept)},
            "kept": {r["ref"] for r in kept if r.get("ref") and not r.get("resolves")}}


def learn(root, key, found, sha, at, media=None, shot=None, job=None, backfilled_from=None, apply=True,
          reclassify=False, doc=None, state=None) -> list:
    """Learn the reviewer defects `found` ({severity, kind, detail, source?, at?}) of one reviewed file (`key`, its
    sha256). Returns one outcome per defect: {"reviewer_kind", "kind" (None: unclassified), "rule", "map_version",
    "scope", "status" (see the module doc), "ref", "key"}. apply=False writes nothing and says what would happen.
    `state` (a dict the caller keeps over the files of one root) saves reading the ledger again for every file."""
    doc = doc if doc is not None else load()
    state = state if state is not None else {}
    if "ledger" not in state:
        state.update(_ledger_state(root))
    scope, still = scope_of(key, media), _CANDIDATE.sub("", str(key))
    out = []
    for d in found or []:
        source, when = d.get("source", "review"), d.get("at") or at
        got = classify(d["kind"], scope, d["detail"], doc)
        ref = ref_of(sha, d["kind"], d["detail"], source)
        res = {"reviewer_kind": d["kind"], "kind": got["kind"], "rule": got["rule"], "map_version": got["map_version"],
               "scope": scope, "ref": ref, "key": still}
        out.append(res)
        extra = {**({"severity": d["severity"]} if d.get("severity") else {}), **({"job": job} if job else {})}
        if got["kind"] is None:
            res["status"] = "retained" if ref in state["kept"] else "unclassified"
            if res["status"] == "unclassified":
                if apply:
                    retain(root, {"ref": ref, "reviewer_kind": d["kind"], "detail": d["detail"], "key": still,
                                  "item": str(key), "sha256": sha, "source": source, "scope": scope, "at": when,
                                  "record": f"{REVIEW_REL}#{sha}", "map_rule": got["rule"],
                                  "map_version": got["map_version"], **extra})
                state["kept"].add(ref)
                state["open"].add(ref)
            continue
        old = [r for r in state["ledger"] if _same_defect(r, sha, source, d["detail"])]
        if any(r.get("kind") == got["kind"] for r in old):
            res["status"] = "present"
            continue
        if any(r.get("at") == when and _same_defect(r, sha, source, d["detail"]) for r in state["retired"]):
            res["status"] = "retired"     # this very review's row was retired by a person: a replay never restores it,
            continue                      # under any kind (the retirement says the defect was not one)
        if old:
            res["ledger_kind"] = old[0].get("kind")
            if not reclassify or source == "owner":   # an owner's row is retired only with the owner's resolution
                res["status"] = "differs"
                continue
        row = defects._check(defects.make_row(
            got["kind"], still, source, shot or {}, when, detail=d["detail"], sha256=sha, reviewer_kind=d["kind"],
            scope=scope, map_rule=got["rule"], map_version=got["map_version"], **extra,
            **({"backfilled_from": backfilled_from} if backfilled_from else {}),
            # the row it replaces: the trail of a reclassification, and what keeps a row put back under an earlier kind
            # from being the very line that was retired
            **({"reclassified_from": defects.row_hash(old[0])} if old else {})))
        res["status"] = "reclassified" if old else "resolved" if ref in state["open"] else "learned"
        if apply:
            for r in old:   # retired by its own source with the reason, never rewritten; then the row under the new kind
                defects.retire(root, r, f"{RECLASSIFIED} {got['rule']} ({got['map_version']}): {r.get('kind')} -> "
                                        f"{got['kind']}", when, source=r["source"])
            defects.append(root, row)
            if ref in state["open"]:
                resolve(root, ref, got["kind"], got["rule"], got["map_version"], when)
        state["ledger"] = [r for r in state["ledger"] if r not in old] + [row]
        state["open"].discard(ref)
    return out


def backfill(root, apply=False, reclassify=False, resolver=None, doc=None, scopes=None) -> dict:
    """Replay every record of <root>/review/still-review.json through `learn` (see the module doc). apply=False (the
    default) writes nothing. `resolver(key)` gives a record's shot for its features (default: checkline's plan
    resolver; a key the plan does not have gets empty features). `scopes` replays only the records of those scopes
    (say anchor and plate: the reference sheets, leaving a cut's stills and clips, and the owner's flags on them, for
    another run). Returns {"root", "applied", "map_version", "records",
    "defects", "status": {status: n}, "by_reviewer": {reviewer kind: {status: n}}, "by_kind": {kind or
    "(unclassified)": {status: n}}, "outcomes": [..., each with its item and sha256]}; run twice with apply, the second
    run finds everything present or retained and appends nothing."""
    from . import stillreview
    doc = doc if doc is not None else load()
    review = stillreview.load(root)
    if resolver is None:
        from . import checkline
        resolver = checkline.plan_resolver(root)
    if scopes is not None and (not scopes or any(s not in SCOPES for s in scopes)):
        raise ValueError(f"scopes: one or more of {', '.join(SCOPES)}")
    state, outcomes, n_defects = {}, [], 0
    for sha, rec in sorted(review["records"].items(), key=lambda kv: (kv[1].get("key", ""), kv[0])):
        found = rec.get("defects") or []
        if not found or (scopes is not None and scope_of(rec.get("key"), rec.get("kind")) not in scopes):
            continue
        n_defects += len(found)
        try:
            shot = resolver(rec["key"]) or {}
        except (OSError, ValueError, KeyError, TypeError):
            shot = {}
        if not isinstance(rec.get("at"), str) or not rec["at"].strip():
            raise ValueError(f"{REVIEW_REL}: the record of {rec.get('key')} ({sha[:12]}) has no date (`at`)")
        for o in learn(root, rec["key"], found, sha, rec["at"], media=rec.get("kind"), shot=shot,
                       backfilled_from=f"{REVIEW_REL}#{sha}", apply=apply, reclassify=reclassify, doc=doc, state=state):
            outcomes.append({**o, "item": rec["key"], "sha256": sha})

    def tally(field):
        t = {}
        for o in outcomes:
            name = o[field] if o[field] is not None else "(unclassified)"
            t.setdefault(name, {}).setdefault(o["status"], 0)
            t[name][o["status"]] += 1
        return {k: t[k] for k in sorted(t)}

    status = {s: sum(1 for o in outcomes if o["status"] == s) for s in STATUSES}
    return {"root": str(root), "applied": bool(apply), "map_version": version_of(doc), "records": len(review["records"]),
            "defects": n_defects, "status": status, "by_reviewer": tally("reviewer_kind"), "by_kind": tally("kind"),
            "outcomes": outcomes}


def report(root, registry=None, pipeline=None) -> dict:
    """What the title has learned and what it has not: {"map_version", "unclassified": {"open", "resolved",
    "by_reviewer": {reviewer kind: {"open", "scopes", "keys", "sample"}}}, "ledger": {kind: {"rows", "incidents",
    "basis" (symptom | verified_cause), "verified_incidents", "causes", "scopes", "gate", "enforced"}}, "owed": the
    kinds defects.owed holds the film score for (None without `registry`)}. Reads only."""
    kept = read_unclassified(root)
    still_open = open_unclassified(kept)
    by = {}
    for r in still_open:
        b = by.setdefault(r["reviewer_kind"], {"open": 0, "scopes": {}, "keys": set(), "sample": _text(r.get("detail"))[:160]})
        b["open"] += 1
        b["scopes"][r.get("scope")] = b["scopes"].get(r.get("scope"), 0) + 1
        b["keys"].add(r.get("key"))
    for b in by.values():
        b["keys"] = len(b["keys"])
    rows = defects.read(root)
    live, causes = defects.live(rows), defects.verified_causes(rows)
    ledger = {}
    for k in defects.kinds():
        mine = [r for r in live if r.get("kind") == k]
        if not mine:
            continue
        verified, named, scopes = set(), {}, {}
        for r in mine:
            for c in causes.get(defects.row_hash(r)) or []:
                verified.add(defects.incident(r))
                named[c["cause"]] = named.get(c["cause"], 0) + 1
            if r.get("scope"):
                scopes.setdefault(r["scope"], set()).add(defects.incident(r))
        ledger[k] = {"rows": len(mine), "incidents": len({defects.incident(r) for r in mine}),
                     "basis": "verified_cause" if verified else "symptom", "verified_incidents": len(verified),
                     "causes": named, "scopes": {k2: len(v) for k2, v in sorted(scopes.items())},
                     "gate": defects.gate_of(k),
                     "enforced": defects.enforced(k, pipeline)}
    return {"map_version": version_of(load()),
            "unclassified": {"open": len(still_open), "resolved": sum(1 for r in kept if r.get("resolves")),
                             "by_reviewer": {k: by[k] for k in sorted(by, key=lambda k: (-by[k]["open"], k))}},
            "ledger": ledger,
            "owed": None if registry is None else defects.owed(root, registry, rows=rows, pipeline=pipeline)}
