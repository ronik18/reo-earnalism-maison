"""Lane L2 commands of the reference pipeline (owner, 14 Dec 2026): checking and learning.

  learn             <root>/learning/rules.json from learning/defects.jsonl (and a global root's): prompt guards, shotlint
                    rules, review lines, threshold proposals (eav/learnrules.py)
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

from . import checkline, defects, learnrules


def cmd_learn(args) -> int:
    rows = learnrules.rows_of(args.root, args.global_root)
    rules = learnrules.derive(rows)
    p = learnrules.write(args.root, rules)
    hard = sum(1 for x in rules["lint"] if x["level"] == "hard")
    print(f"learn: {len(rows)} defect row(s) -> {p} ({len(rules['guards'])} guard(s), {len(rules['lint'])} lint rule(s), "
          f"{hard} hard, {len(rules['calibrate'])} threshold proposal(s))")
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
    s = put("check-candidates", cmd_check_candidates,
            help="run the reference-v1 detectors and the still review over every candidate of an imported job; a detector "
                 "that cannot run is unreviewed, never a pass; writes review/check-<job>.json")
    s.add_argument("--job", required=True)
    s = put("fix-next", cmd_fix_next, help="the next fix recipe action for a still's defect kind (2 rounds, then the "
                                           "fallback); logged in decisions.jsonl")
    s.add_argument("--key", required=True, help="the still or shot key")
    s.add_argument("--kind", required=True, help="the defect kind (references/defect-kinds.json)")
