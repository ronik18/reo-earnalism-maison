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
  viewer-coverage   which rows of the viewer rubric (references/viewer-rubric.json) have left a record for this title,
                    which have none and which this report cannot see; coverage only, never a viewer score; reads only
                    (eav/viewer_coverage.py)
  mask-preview      before a masked edit job is staged: each masked source with the region the model may repaint left
                    bright and outlined and everything else dimmed (review/mask-preview-<job>/), to be opened before
                    any GPU time is spent (15 Dec 2026: a mask that sat on a wall beside the chin it was written for)
  sheet-lint        a sheets spec against the brief rules (references/sheet-brief-rules.json, eav/sheetlint.py): wording
                    the still reviews show is drawn as a defect, one line per finding with what to write instead; exit
                    1 on a hard finding; reads only (a sheets build prints the same as advisory brief-lint: lines)
  yield-report      per reviewed job and job kind: candidates made, reviewed, with a high defect, clean and picked, the
                    settled units per usable candidate, and how often a later seed has no high defect when the first
                    has one; advice only from 30 reviewed subjects up; reads only (eav/yieldreport.py)

`register(add, commands)` is called by eav/cli.py's LANE_MODULES hook: `add(name, **kw)` makes a subparser that already has
--root and --ledger; each command function goes into `commands[name]`. A name another command holds already is refused:
this lane's command is not registered and a warning goes to stderr (raising inside the parser would stop every command).
"""
import json
import sys
from pathlib import Path

from . import checkline, defectmap, defects, learnrules, sheetlint, viewer_coverage, yieldreport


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


def cmd_viewer_coverage(args) -> int:
    try:
        report = viewer_coverage.coverage(args.root, args.category)
    except ValueError as e:
        print(f"Refused: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=1, ensure_ascii=False))
    else:
        print("\n".join(viewer_coverage.lines(report)))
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


def cmd_mask_preview(args) -> int:
    """Write one picture per masked source of a built edit job: the pixels the model may change (the boxes grown and
    feathered, exactly the region the import check allows) at full brightness inside a magenta outline, the rest
    dimmed. Reads the job's inputs.zip; changes nothing else. A mask is written by hand as pixel boxes, so it is looked
    at before the run, not after."""
    import io

    import numpy as np
    from PIL import Image

    from . import importcheck
    from .colab_jobs import edit_cell_helpers
    root = Path(args.root)
    zpath = root / "jobs" / args.job / "inputs.zip"
    if not zpath.is_file():
        print(f"STOP: {zpath} is not there: mask-preview reads a built edit job's inputs.zip")
        print(f"Next: build the job (job edit), or put its inputs.zip back from the exchange, then mask-preview again")
        return 2
    z, items = importcheck._items(zpath)
    out = root / "review" / f"mask-preview-{args.job}"
    alpha_of, seen = edit_cell_helpers()["mask_alpha"], {}
    with z:
        for key, item in sorted(items.items()):
            mask = item.get("mask")
            if mask is None:
                continue
            ident = (item["source"], json.dumps(mask, sort_keys=True))
            if ident in seen:
                continue
            src = Image.open(io.BytesIO(z.read(item["source"]))).convert("RGB")
            allowed = np.asarray(alpha_of(src.size, mask["boxes"], int(mask["grow"]), int(mask["feather"]))) > 0
            px = np.asarray(src).astype(np.float32)
            px[~allowed] *= 0.35
            edge = allowed & ~(np.roll(allowed, 1, 0) & np.roll(allowed, -1, 0) & np.roll(allowed, 1, 1)
                               & np.roll(allowed, -1, 1))
            for dy, dx in ((0, 0), (1, 0), (0, 1)):   # a 2 px line
                px[np.roll(np.roll(edge, dy, 0), dx, 1)] = (255, 0, 255)
            out.mkdir(parents=True, exist_ok=True)
            name = f"{item.get('base') or key}--mask-preview.png"
            Image.fromarray(px.clip(0, 255).astype(np.uint8)).save(out / name)
            seen[ident] = (name, float(allowed.mean()), item.get("instruction", ""))
    if not seen:
        print(f"STOP: {args.job} has no masked item: nothing to preview")
        print("Next: a whole-picture edit has no mask; check the job id")
        return 2
    print(f"mask-preview {args.job}: {len(seen)} masked source(s) -> {out}")
    for name, share, words in seen.values():
        print(f"  {name}: the model may repaint {share:.1%} of the picture; instruction: {words[:110]}")
    print("Next: open every picture at full size. The bright region must cover the whole thing the instruction changes "
          "and nothing that must stay; a box in the wrong place wastes the run. Fix the spec's boxes and build again "
          "before exchange-stage.")
    return 0


def cmd_sheet_lint(args) -> int:
    """A sheets spec (either form) against the brief rules, with the title's style line when the root has a confirmed
    style pack. Reads only. 0 with no hard finding, 1 with one, 2 when the spec or the rule file cannot be read."""
    try:
        doc = sheetlint.load_rules(args.rules)
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        said = []
        if isinstance(spec, dict) and "style" not in spec:
            style, why = sheetlint.style_of(args.root)
            if why:
                said.append(f"the style line was not read ({why}): only the prompts were checked")
            elif style:
                spec = {**spec, "style": style}
        found, keys = sheetlint.lint_spec(spec, doc), [s["key"] for s in sheetlint.subjects(spec)]
    except (OSError, ValueError) as e:
        print(f"Refused: {e}", file=sys.stderr)
        return 2
    for line in sheetlint.lines(found) + said:
        print(line)
    hard = sum(1 for f in found if f["level"] == "hard")
    print(f"sheet-lint {args.spec}: {len(keys)} subject(s), {len(found)} finding(s), {hard} hard, "
          f"{len(set(keys) - {f['key'] for f in found})} subject(s) with no finding ({sheetlint.version_of(doc)})")
    if hard:
        print("Next: rewrite the briefs with a HARD finding as their lines say, then sheet-lint again; advice is the "
              "writer's call")
    return 1 if hard else 0


def cmd_yield_report(args) -> int:
    """Counts and costs of the title's reviewed candidates (eav/yieldreport.py). Reads only; always 0 on a title root."""
    try:
        rows = yieldreport.read_ledger(args.ledger) if args.ledger else None
        report = yieldreport.title_yield(args.root, ledger_rows=rows)
    except (OSError, ValueError) as e:
        print(f"Refused: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({**report, "advice": yieldreport.advice(report)}, ensure_ascii=False, indent=1))
        return 0
    for line in yieldreport.lines(report):
        print(line)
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
    s = put("viewer-coverage", cmd_viewer_coverage,
            help="which rows of the viewer rubric have left a record for this title (evidence), which have none, and "
                 "which this report has no probe for; coverage only, never a viewer score and never a pass; reads only")
    s.add_argument("--category", help="a category of references/viewer-rubric.json (literary_film, fable, "
                                      "history_episode, short_reel): the other categories' rows are left out")
    s.add_argument("--json", action="store_true", help="print the whole report as JSON")
    s = put("check-candidates", cmd_check_candidates,
            help="run the reference-v1 detectors and the still review over every candidate of an imported job; a detector "
                 "that cannot run is unreviewed, never a pass; writes review/check-<job>.json")
    s.add_argument("--job", required=True)
    s = put("mask-preview", cmd_mask_preview,
            help="each masked source of a built edit job with the region the model may repaint left bright and the rest "
                 "dimmed (review/mask-preview-<job>/): open them before the job is staged or run")
    s.add_argument("job", help="the built edit job's id")
    s = put("sheet-lint", cmd_sheet_lint,
            help="a sheets spec against the brief rules (references/sheet-brief-rules.json): one line per finding with "
                 "what to write instead; exit 1 on a hard finding; reads only")
    s.add_argument("--spec", required=True, help="the sheets spec (anchors/plates, or the built items form)")
    s.add_argument("--rules", help="another rule file (default: references/sheet-brief-rules.json)")
    s = put("yield-report", cmd_yield_report,
            help="per reviewed job and job kind: candidates made, reviewed, with a high defect, clean, picked, settled "
                 "units per usable candidate, and whether a later seed helps when the first fails; reads only")
    s.add_argument("--json", action="store_true", help="print the whole report as JSON")
    s = put("fix-next", cmd_fix_next, help="the next fix recipe action for a still's defect kind (2 rounds, then the "
                                           "fallback); logged in decisions.jsonl")
    s.add_argument("--key", required=True, help="the still or shot key")
    s.add_argument("--kind", required=True, help="the defect kind (references/defect-kinds.json)")
