"""Lane L2 commands of the reference pipeline (owner, 14 Dec 2026): checking and learning.

  learn             <root>/learning/rules.json from learning/defects.jsonl (and a global root's): prompt guards, shotlint
                    rules, review lines, threshold proposals (eav/learnrules.py)
  learn-report      what the title has learned and what it has not: the reviewer defects no map rule classifies, by
                    reviewer kind (learning/unclassified.jsonl), each ledger kind's incidents and basis (symptom or
                    verified cause), the kinds owed; --kind K prints everything K maps to and its rows (reads only)
  learn-backfill    replay review/still-review.json through the reviewer-vocabulary map (eav/defectmap.py): a dry run
                    unless --apply; twice is the same as once
  learn-cause       record the VERIFIED root cause of one ledger row: who verified it and the evidence file are
                    required, nothing infers one (defects.verify_cause)
  check-candidates  every candidate still of an imported job through the detectors (eav/checkline.py) and the still
                    review: review/check-<job>.json, gate fails into learning/defects.jsonl
  fix-next          the next fix recipe action for a still's defect kind, round by round (at most 2, then the fallback),
                    each round logged in decisions.jsonl

`register(add, commands)` is called by eav/cli.py's LANE_MODULES hook: `add(name, **kw)` makes a subparser that already has
--root and --ledger; each command function goes into `commands[name]`. A name another command holds already is refused:
this lane's command is not registered and a warning goes to stderr (raising inside the parser would stop every command).
"""
import json
import sys
from pathlib import Path

from . import checkline, defectmap, defects, learnrules


def cmd_learn(args) -> int:
    rows = learnrules.rows_of(args.root, args.global_root)
    rules = learnrules.derive(rows)
    p = learnrules.write(args.root, rules)
    hard = sum(1 for x in rules["lint"] if x["level"] == "hard")
    print(f"learn: {len(rows)} defect row(s) -> {p} ({len(rules['guards'])} guard(s), {len(rules['lint'])} lint rule(s), "
          f"{hard} hard, {len(rules['calibrate'])} threshold proposal(s))")
    symptom = [k for k, b in rules["basis"].items() if b["basis"] == "symptom"]
    if symptom:
        print(f"  from symptoms alone (no verified cause): {', '.join(symptom)}")
    waiting = len(defectmap.open_unclassified(defectmap.read_unclassified(args.root)))
    if waiting:
        print(f"  {waiting} reviewer defect(s) are unclassified and in no rule: learn-report --root {args.root}")
    return 0


def _pipeline(root):
    """The title's pipeline from its record.json, None when it has none (a bare folder learns too)."""
    try:
        return json.loads((Path(root) / "record.json").read_text(encoding="utf-8")).get("pipeline")
    except (OSError, ValueError, AttributeError):
        return None


def cmd_learn_report(args) -> int:
    from . import lessons_registry
    pipeline = _pipeline(args.root)
    rep = defectmap.report(args.root, registry=lessons_registry.load(), pipeline=pipeline)
    un = rep["unclassified"]
    print(f"learn-report {args.root} ({rep['map_version']}, pipeline {pipeline}): {un['open']} reviewer defect(s) "
          f"unclassified, {un['resolved']} resolved since")
    for name, b in un["by_reviewer"].items():
        where = ", ".join(f"{s} {n}" for s, n in sorted(b["scopes"].items(), key=lambda kv: str(kv[0])))
        print(f"  unclassified {name!r}: {b['open']} on {b['keys']} key(s) ({where}), e.g. {b['sample']!r}")
    if un["open"]:
        print("  To classify: add a rule to references/defect-map.json (reviewer kind, scope, detail pattern, why), "
              "raise its version, then learn-backfill --apply")
    for k, b in rep["ledger"].items():
        gate = f"gate {b['gate']}" + ("" if b["enforced"] else " (not enforced on this pipeline)") if b["gate"] else "no gate"
        cause = (f"verified cause on {b['verified_incidents']} ({', '.join(f'{c} {n}' for c, n in b['causes'].items())})"
                 if b["verified_incidents"] else "symptom only")
        where = "; " + ", ".join(f"{s} {n}" for s, n in b["scopes"].items()) if b["scopes"] else ""
        print(f"  {k}: {b['incidents']} incident(s) in {b['rows']} row(s), {cause}, {gate}{where}")
    print("  owed (two incidents or more, no enforced gate, no gated lesson; the film score is held): "
          + (", ".join(rep["owed"]) or "none"))
    if args.kind:
        m = learnrules.mapping(args.kind, pipeline)
        print(json.dumps(m, ensure_ascii=False, indent=1))
        rows = defects.read(args.root)
        causes = defects.verified_causes(rows)
        for r in defects.live(rows):
            if r.get("kind") == m["kind"]:
                h = defects.row_hash(r)
                note = "; cause " + ", ".join(c["cause"] for c in causes[h]) if h in causes else ""
                print(f"  row {h[:12]} {r['key']} ({r['source']}, {r['at']}){note}: {defectmap._text(r.get('detail'))[:140]}")
    return 0


def cmd_learn_backfill(args) -> int:
    got = defectmap.backfill(args.root, apply=args.apply, reclassify=args.reclassify, scopes=args.scope)
    st = got["status"]
    print(f"learn-backfill {args.root} ({got['map_version']}, {'APPLIED' if got['applied'] else 'dry run: nothing written'}): "
          f"{got['defects']} reviewer defect(s)" + (f" of scope {', '.join(args.scope)}" if args.scope else "")
          + f" in {got['records']} record(s): "
          + ", ".join(f"{s} {n}" for s, n in st.items() if n))
    for title, table in (("reviewer kind", got["by_reviewer"]), ("ledger kind", got["by_kind"])):
        for name, c in table.items():
            print(f"  {title} {name}: " + ", ".join(f"{s} {n}" for s, n in c.items()))
    for o in got["outcomes"]:
        if o["status"] == "differs":
            print(f"  differs: {o['item']} {o['reviewer_kind']!r} is {o['ledger_kind']} in the ledger, {o['kind']} by "
                  f"rule {o['rule']}" + (" (an owner's row: only the owner's resolution retires it)"
                                         if args.reclassify else " (--reclassify retires the old row and writes the new)"))
    if not got["applied"] and any(st[s] for s in ("learned", "resolved", "reclassified", "unclassified")):
        print(f"Next: read the counts, then learn-backfill --root {args.root} --apply (it appends to learning/defects.jsonl "
              "and learning/unclassified.jsonl; nothing is rewritten), then learn")
    return 0


def cmd_learn_cause(args) -> int:
    rows = defects.read(args.root)
    want = str(args.row or "").lower()
    hit = [r for r in defects.live(rows) if len(want) >= 8 and defects.row_hash(r).startswith(want)]
    if len(hit) != 1:
        print(f"STOP: --row {args.row!r} names {len(hit)} live symptom row(s) of {defects.ledger_path(args.root)} "
              "(give at least 8 characters of the row hash)")
        print(f"Next: learn-report --root {args.root} --kind <kind> lists each row with its hash")
        return 2
    at = args.at or checkline._now()
    new = defects.verify_cause(args.root, hit[0], args.cause, args.verified_by, args.evidence, at, source=args.source,
                               note=args.note)
    print(f"learn-cause: {hit[0]['kind']} {hit[0]['key']} ({defects.row_hash(hit[0])[:12]}): cause {args.cause}, verified "
          f"by {args.verified_by}, evidence {args.evidence}" + ("" if new else " (already recorded)"))
    return 0


def cmd_check_candidates(args) -> int:
    doc = checkline.check_job(args.root, args.job)
    p = Path(args.root) / "review" / f"check-{args.job}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    clean = sum(1 for c in doc["candidates"] if c["clean"])
    print(f"check-candidates {args.job}: {clean} of {len(doc['candidates'])} candidate(s) clean -> {p}")
    for c in doc["candidates"]:
        if not c["clean"]:
            print(f"  {c['file']}: {', '.join(c['reasons'])}")
    if not clean:   # exit 5: nothing to pick; a pick reads the report and needs `clean` with a matching sha256
        print(f"Next: fix-next per defect, or supply what the unreviewed checks need, then check-candidates again")
        return 5
    return 0


def cmd_fix_next(args) -> int:
    kind = defects.normalize(args.kind) if args.kind not in defects.kinds() else args.kind
    if kind is None:
        print(f"STOP: defect kind {args.kind!r} is not one of references/defect-kinds.json's kinds")
        print(f"Next: one of {', '.join(defects.kinds())}")
        return 2
    row = checkline.log_fix(args.root, args.key, kind)
    print(f"fix-next {args.key} {kind}: round {row['round']}: {row['action']}"
          + (" (fallback: the rounds are spent)" if row["fallback"] else ""))
    return 0


def register(add, commands) -> None:
    class _Skipped:   # absorbs add_argument calls for a refused name
        def add_argument(self, *a, **kw):
            return None

    def put(name, fn, **kw):
        if name in commands and getattr(commands[name], "__qualname__", None) != fn.__qualname__ \
                or name in commands and getattr(commands[name], "__module__", None) != fn.__module__:
            print(f"WARNING: command {name!r} is registered already: lane L2 does not replace it", file=sys.stderr)
            return _Skipped()
        s = add(name, **kw)   # cli builds its parser on every main(): ours again is fine
        commands[name] = fn
        return s

    s = put("learn", cmd_learn, help="durable rules from learning/defects.jsonl: <root>/learning/rules.json (prompt guards, "
                                     "shotlint rules, review lines, threshold proposals that only tighten)")
    s.add_argument("--global-root", help="a second root whose learning/defects.jsonl is merged in (every title's lessons)")
    s = put("learn-report", cmd_learn_report,
            help="what the title has learned and what it has not: unclassified reviewer defects by reviewer kind "
                 "(learning/unclassified.jsonl), each ledger kind's incidents and basis (symptom or verified cause), "
                 "the kinds owed; reads only")
    s.add_argument("--kind", help="also print everything this kind maps to (gate, guard, review line, recipe, playbook) "
                                  "and its live rows with their hashes")
    s = put("learn-backfill", cmd_learn_backfill,
            help="replay review/still-review.json through references/defect-map.json into learning/defects.jsonl and "
                 "learning/unclassified.jsonl; a dry run that writes nothing unless --apply; running it twice appends "
                 "nothing the second time")
    s.add_argument("--apply", action="store_true", help="write the rows (append-only); without it nothing is written")
    s.add_argument("--reclassify", action="store_true",
                   help="where the ledger holds a defect under another kind than the map names now: retire that row "
                        "(with the reason) and write the new one; never an owner's row")
    s.add_argument("--scope", action="append", choices=list(defectmap.SCOPES),
                   help="replay only the records of this scope (repeatable): anchor and plate are the reference sheet "
                        "candidates, still and clip a cut's media (where the owner's flags are)")
    s = put("learn-cause", cmd_learn_cause,
            help="record the verified root cause of one ledger row (a row is a symptom until a person verifies its "
                 "cause): appends a note, rewrites nothing; nothing infers a cause")
    s.add_argument("--row", required=True, help="the row's hash, at least 8 characters (learn-report --kind K lists them)")
    s.add_argument("--cause", required=True, help="a cause id of references/defect-kinds.json's causes")
    s.add_argument("--verified-by", required=True, help="who or what verified it (a person, a named review, a test)")
    s.add_argument("--evidence", required=True, help="the file that shows it, under the root or as given (path or path#anchor)")
    s.add_argument("--note", help="one line on what was found")
    s.add_argument("--source", choices=list(defects.CAUSE_SOURCES), default="review",
                   help="who records it: review (default) or owner; never a gate")
    s.add_argument("--at", help="the time it was verified (ISO; default now)")
    s = put("check-candidates", cmd_check_candidates,
            help="run the reference-v1 detectors and the still review over every candidate of an imported job; a detector "
                 "that cannot run is unreviewed, never a pass; writes review/check-<job>.json")
    s.add_argument("--job", required=True)
    s = put("fix-next", cmd_fix_next, help="the next fix recipe action for a still's defect kind (2 rounds, then the "
                                           "fallback); logged in decisions.jsonl")
    s.add_argument("--key", required=True, help="the still or shot key")
    s.add_argument("--kind", required=True, help="the defect kind (references/defect-kinds.json)")
