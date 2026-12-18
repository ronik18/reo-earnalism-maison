"""Lane commands of PROVE and MEASURE, the production acceptance protocol (eav/prove.py, references/prove.md).

Every file is under <root>/prove/. A ledger is appended to; a frozen contract and a registered version are not changed.

  prove-init         write the unfrozen contract-v1.json skeleton (default scorecard and gates; --section seeds it from
                     a section profile); refused when a contract exists
  prove-check        validate the latest contract (or --contract N): its problems, a frozen contract's hash, and what a
                     draft relaxes against the contract it supersedes
  prove-freeze       freeze the draft contract; a relaxation is refused without --owner-quote
  prove-new-version  copy the frozen contract to the next version as a draft that names what it supersedes
  prove-version      register a film version (v1 is the baseline) by its sha256; a registered version is immutable
  prove-test         append a test row against a requirement or rejection criterion of the frozen contract
  prove-exact-text   compare a caption sidecar or transcript with the edition, letter for letter, allowing only the
                     requirement's approved deviations; with --test-id the result is recorded as a test row
  source-compare     compare a title's edition (source.json, or --export) with a saved copy of the real source text
                     and keep the record; a manuscript is corrected only after this (owner, 16 Dec 2026)
  prove-defect       append a defect with its timestamps, modality, severity and root cause
  prove-resolve      append a defect's new status: fixed (version, evidence, regression check), accepted, wontfix, open
  prove-score        append a reviewer's scorecard from a JSON file {"scores", "inspected", "notes"}
  prove-gate         append a gate record; an owner-only gate is satisfied only with --owner-quote
  prove-verdict      ACCEPTED, ACCEPTANCE PENDING or REJECTED with every reason (reads only)
  prove-compare      a later version against an earlier one: superior, regressed or not superior (reads only)
  prove-report       the acceptance report as markdown, printed or written to --out
  prove-trace        validate a traceability file of skill enhancements against a repository (reads only)
  measure-plan       write the hypotheses, windows and metric names once, before publication
  measure-record     append one observation at one window with its source
  measure-verdict    the commercial verdict: PENDING until a 28d observation and enough published videos exist, then
                     EVIDENCE AVAILABLE with the observed numbers (reads only)

Exit codes: 0 done (prove-verdict: ACCEPTED; prove-compare: superior), 1 the check found problems (prove-verdict: not
accepted; prove-compare: not superior), 2 refused, with the reason after "STOP:".

`register(add, commands)` is called by eav/cli.py's LANE_MODULES hook: `add(name, **kw)` makes a subparser that already has
--root and --ledger; each command function goes into `commands[name]`. A name another command holds already is refused:
this lane's command is not registered and a warning goes to stderr.
"""
import functools
import json
import sys
from pathlib import Path

from . import prove, sections


def _guard(fn):
    """A refusal of the protocol is one "STOP:" line and exit code 2, never a traceback."""
    @functools.wraps(fn)
    def run(args) -> int:
        try:
            return fn(args)
        except prove.Refused as e:
            print(f"STOP: {e}")
            return 2
    return run


def _json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as e:
        raise prove.Refused(f"{path} cannot be read: {e.strerror or e}") from None
    except json.JSONDecodeError as e:
        raise prove.Refused(f"{path} is not valid JSON: {e}") from None


def _listed(problems) -> None:
    for p in problems:
        print(f"  - {p}")


@_guard
def cmd_prove_init(args) -> int:
    path = prove.init_contract(args.root, args.title or Path(args.root).resolve().name, args.prompt, args.section)
    seeded = (f" for section {args.section} (reference requirements, rejection criteria and rubric from "
              "references/section-profiles.json)") if args.section else ""
    print(f"prove-init: {path} written{seeded}, unfrozen: add the audience, promise, requirements, rejection criteria, "
          f"scenes and budget, then prove-check and prove-freeze (the default threshold {prove.DEFAULT_THRESHOLD} is "
          "uncalibrated)")
    return 0


@_guard
def cmd_prove_check(args) -> int:
    doc = prove.load_contract(args.root, args.contract)
    number = args.contract or prove.contract_versions(args.root)[-1]
    problems = prove.validate_contract(doc)
    if doc.get("frozen"):
        state = "frozen"
        problems += [p for p in prove.check_frozen(args.root, number) if p not in problems]
    else:
        state = "draft"
        problems += [f"{p} (a relaxation: prove-freeze needs --owner-quote with the owner's own words)"
                     for p in prove.relaxations(args.root, doc)]
        problems += prove.reference_method_changes(args.root, doc)
    print(f"prove-check: contract v{number} ({state}, sha256 {prove.contract_sha256(doc)[:12]}): "
          + (f"{len(problems)} problem(s)" if problems else "no problem"))
    _listed(problems)
    for warning in prove.freeze_holds(doc):
        print(f"  warning: {warning}" + ("" if doc.get("frozen") else "; prove-freeze will refuse this contract"))
    return 1 if problems else 0


@_guard
def cmd_prove_freeze(args) -> int:
    doc = prove.freeze(args.root, args.contract, args.by, owner_quote=args.owner_quote)
    frozen = doc["frozen"]
    print(f"prove-freeze: contract v{doc['version']} frozen by {frozen['by']} at {frozen['at']}, sha256 {frozen['sha256']}"
          + (f"; {len(frozen['relaxations'])} relaxation(s) recorded with the owner's words" if frozen.get("relaxations")
             else ""))
    _listed(frozen.get("relaxations", []))
    return 0


@_guard
def cmd_prove_new_version(args) -> int:
    doc = prove.new_version(args.root, args.reason, args.by)
    print(f"prove-new-version: {prove.contract_path(args.root, doc['version'])} written as a draft that supersedes "
          f"contract v{doc['supersedes']['version']}; v{doc['supersedes']['version']} governs until the draft is frozen")
    return 0


@_guard
def cmd_prove_version(args) -> int:
    known = {v["version"] for v in prove.versions(args.root)}
    entry = prove.register_version(args.root, args.version, args.film_sha256, by=args.by, film_path=args.film_path,
                                   duration_s=args.duration, manifest=args.manifest or (),
                                   predates_contract=args.predates_contract,
                                   spend=_json(args.spend) if args.spend else None, note=args.note or "")
    under = "predates the contract" if entry["predates_contract"] else f"contract v{entry['contract_version']}"
    print(f"prove-version: {entry['version']}" + (" (baseline)" if entry["version"] == "v1" else "")
          + (" is registered already, unchanged" if entry["version"] in known else " registered")
          + f": film sha256 {entry['film_sha256']}, {len(entry['manifest'])} manifest file(s), {under}")
    return 0


@_guard
def cmd_prove_test(args) -> int:
    deviations = [d.strip() for d in (args.deviations or "").split(",") if d.strip()]
    row = prove.record_test(args.root, args.test_id, args.requirement, args.version, args.expected, args.actual,
                            args.evidence, args.result, args.by, negative=args.negative, deviations=deviations)
    state = prove.test_summary(args.root, row["version"])
    item = state["requirements"].get(row["requirement"]) or state["rejections"][row["requirement"]]
    print(f"prove-test: {row['test_id']} {prove.result_label(row['result'], row.get('deviations'))} for "
          f"{row['requirement']} on {row['version']}" + (" (negative test)" if row["negative"] else "")
          + f"; {row['requirement']} is now {prove.result_label(item['status'], item.get('deviations'))}")
    return 0


@_guard
def cmd_source_compare(args) -> int:
    """The edition beside the real source text, letter for letter (eav/sourcecompare.py). Exit 0 when they agree, 1 when
    a reading differs or the work is not in the file. The record is written to <root>/review/source-comparison-
    <revision>.json (or --out) and is never the clearance: rights stay with book production and the owner."""
    from datetime import datetime, timezone

    from . import sourcecompare
    root = Path(args.root)
    export = Path(args.export) if args.export else root / "source.json"
    doc = _json(export)
    name = (args.against_name or "").strip()
    if not name:
        raise prove.Refused("pass --against-name <which printing or transcription the file is: title, year, where it was "
                            "read>; a comparison with an unnamed text cannot be repeated")
    if not Path(args.against).is_file():
        raise prove.Refused(f"{args.against} is not a file: save the page or text of the real source first")
    try:
        rec = sourcecompare.record(export, prove.edition_text(doc), args.against, name, url=args.against_url,
                                   now=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    except (OSError, UnicodeDecodeError) as e:
        raise prove.Refused(f"{args.against} cannot be read as text ({type(e).__name__})") from None
    rec["manuscript"]["revision_id"] = doc.get("revision_id")
    got = rec["result"]
    if not got["found"]:
        print(f"source-compare: NOT FOUND: no run of 30 letters of the edition stands in {args.against}; "
              "nothing was written")
        return 1
    print(f"source-compare: {'AGREES' if rec['agrees'] else 'DIFFERS'}: {got['manuscript_letters']} edition letters "
          f"against {name}; differences: {len(got['differences'])}; {got['outside_letters']} letters of the file are "
          "outside the work")
    for d in got["differences"][:20]:
        print(f"  - edition {d['manuscript']!r}, source {d['source']!r}, near {d['near']!r}")
    out = Path(args.out) if args.out else root / "review" / f"source-comparison-{doc.get('revision_id') or 'export'}.json"
    if out.exists() and not args.out:
        raise prove.Refused(f"{out} exists: a kept comparison is not overwritten; pass --out <another file>")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {out}.")
    return 0 if rec["agrees"] else 1


def cmd_prove_exact_text(args) -> int:
    def read(path):
        try:
            return Path(path).read_text(encoding="utf-8")
        except OSError as e:
            raise prove.Refused(f"{path} cannot be read: {e.strerror or e}") from None
    edition = prove.edition_text(_json(args.edition)) if str(args.edition).endswith(".json") else read(args.edition)
    spoken = read(args.spoken)
    if str(args.spoken).lower().endswith((".srt", ".vtt")):
        spoken = prove.caption_text(spoken, args.start, args.end)
    elif args.start is not None or args.end is not None:
        raise prove.Refused("--from and --to select cues of an .srt or .vtt file; a text file is compared whole")
    contract = prove.governing(args.root) if args.test_id else prove.load_contract(args.root)
    requirement = next((r for r in contract["requirements"] if r["id"] == args.requirement), None)
    if requirement is None:
        raise prove.Refused(f"{args.requirement} is not a requirement of contract v{contract['version']}")
    if args.negative:
        spoken = prove.one_letter_removed(spoken)
    got = prove.exact_text(edition, spoken, requirement.get("approved_deviations") or ())
    summary = (f"{got['edition_letters']} edition letters against {got['spoken_letters']} spoken; approved deviations "
               f"found: {', '.join(got['approved_found']) or 'none'}; approved but not found: "
               f"{', '.join(got['approved_missing']) or 'none'}; other differences: {len(got['other_differences'])}")
    print(f"prove-exact-text: {got['result']}" + (" on the text with one letter removed" if args.negative else "")
          + f": {summary}")
    for problem in got.get("deviation_problems") or ():
        print(f"  - approved deviation not usable: {problem}")
    for d in got["other_differences"][:20]:
        print(f"  - edition {d['edition']!r}, spoken {d['spoken']!r}, near {d['near']!r}")
    caught = got["result"] == "FAIL"
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"edition": str(args.edition), "spoken": str(args.spoken), "from_s": args.start,
                                   "to_s": args.end, "requirement": args.requirement, "contract": contract["version"],
                                   "negative": bool(args.negative), **got}, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
    if args.test_id:
        if not (args.version and args.by and args.out):
            raise prove.Refused("recording the result needs --version, --by and --out (the evidence file under the root)")
        try:
            evidence = str(Path(args.out).resolve().relative_to(Path(args.root).resolve()))
        except ValueError:
            raise prove.Refused(f"--out {args.out} is not under the root: the evidence of a test row is kept with the title") from None
        if args.negative:
            row = prove.record_test(args.root, args.test_id, args.requirement, args.version,
                                    "the exact-text check fails the text with one letter removed",
                                    f"the check returned {got['result']}: {summary}", evidence,
                                    "PASS" if caught else "FAIL", args.by, negative=True)
        else:
            row = prove.record_test(args.root, args.test_id, args.requirement, args.version,
                                    "0 differences from the edition other than the approved deviations, each present",
                                    summary, evidence, got["result"], args.by,
                                    deviations=got["approved_found"] if got["result"] == "PASS" else None)
        print(f"  recorded {row['test_id']} {prove.result_label(row['result'], row.get('deviations'))} for "
              f"{row['requirement']} on {row['version']}" + (" (negative test)" if row["negative"] else ""))
    if args.negative:
        return 0 if caught else 1
    return 0 if got["result"] == "PASS" else 1


@_guard
def cmd_prove_defect(args) -> int:
    row = prove.add_defect(args.root, args.version, args.modality, args.severity, args.description, args.root_cause,
                           args.found_by, t_start=args.t_start, t_end=args.t_end, scene=args.scene,
                           systemic=args.systemic)
    print(f"prove-defect: {row['id']} recorded open: {row['severity']} {row['modality']} defect in {row['version']}, "
          f"root cause {row['root_cause']}" + (", systemic" if row["systemic"] else ""))
    return 0


@_guard
def cmd_prove_resolve(args) -> int:
    resolution = {}
    if args.fixed_in:
        resolution["fixed_in"] = args.fixed_in
    if args.evidence:
        resolution["evidence"] = args.evidence
    if args.regression_checked:
        resolution["regression_checked"] = True
    if args.reason:
        resolution["reason"] = args.reason
    if args.duplicate_of:
        resolution["duplicate_of"] = args.duplicate_of
    row = prove.resolve_defect(args.root, args.id, args.status, resolution, args.by, owner_quote=args.owner_quote)
    print(f"prove-resolve: {row['id']} is {row['status']}"
          + (f" in {row['resolution']['fixed_in']}" if row["status"] == "fixed" else "")
          + " (a new row; the earlier rows are kept)")
    return 0


@_guard
def cmd_prove_score(args) -> int:
    card = _json(args.scores)
    if not isinstance(card, dict) or "scores" not in card or "inspected" not in card:
        raise prove.Refused(f"{args.scores} must hold {{\"scores\": {{dimension: 0-10 or null}}, \"inspected\": "
                            "{\"frames\", \"audio_heard\", \"full_master\", \"not_inspected\"}, \"notes\"}: a score "
                            "is recorded with what the reviewer inspected")
    row = prove.record_score(args.root, args.version, args.reviewer, card["scores"], card["inspected"],
                             independent=args.independent, notes=card.get("notes", ""))
    summary = prove.score_summary(args.root, prove.governing(args.root), row["version"])
    own = next(r["score"] for r in summary["reviewers"] if r["reviewer"] == row["reviewer"])
    print(f"prove-score: {row['reviewer']} scored {row['version']}: "
          + (f"{own:g} of 100" if own is not None else "no total (a dimension is null)")
          + "; weighted total of the dimension medians "
          + (f"{summary['median']:g}" if summary["median"] is not None
             else "none (not scored by anyone: " + ", ".join(summary["unscored"]) + ")")
          + f" over {len(summary['reviewers'])} reviewer(s)")
    return 0


@_guard
def cmd_prove_gate(args) -> int:
    row = prove.record_gate(args.root, args.gate, args.version, args.satisfied == "yes", args.evidence, args.by,
                            owner_quote=args.owner_quote)
    print(f"prove-gate: gate {row['gate']} recorded {'satisfied' if row['satisfied'] else 'not satisfied'} for "
          f"{row['version']} by {row['by']}" + (" with the owner's words" if row["owner_quote"] else ""))
    return 0


@_guard
def cmd_prove_verdict(args) -> int:
    got = prove.verdict(args.root, args.version)
    print(f"prove-verdict {got['version']}: {got['verdict']} (contract v{got['contract_version']}; score "
          + (f"{got['score']:g}" if got["score"] is not None else "none") + f", threshold {got['threshold']:g}; "
          f"{len(got['reasons'])} reason(s))")
    _listed(got["reasons"])
    if got["not_inspected"]:
        print("  not inspected by any reviewer: " + ", ".join(got["not_inspected"]))
    return 0 if got["verdict"] == "ACCEPTED" else 1


@_guard
def cmd_prove_compare(args) -> int:
    got = prove.compare(args.root, args.a, args.b)
    score = got["score"]
    print(f"prove-compare {got['a']} -> {got['b']}: {got['b']} is {got['result']} (weighted score "
          + " -> ".join("none" if s is None else f"{s:g}" for s in (score["a"], score["b"]))
          + f"; {len(got['defects_fixed'])} defect(s) fixed, {len(got['defects_new'])} new)")
    for line in got["regressions"]:
        print(f"  regression: {line}")
    for line in got["improvements"]:
        print(f"  improvement: {line}")
    return 0 if got["superior"] else 1


@_guard
def cmd_prove_report(args) -> int:
    text = prove.report(args.root, args.version)
    if not args.out:
        print(text, end="")
        return 0
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"prove-report {args.version}: {prove.verdict(args.root, args.version)['verdict']} -> {out}")
    return 0


@_guard
def cmd_prove_trace(args) -> int:
    doc = _json(args.file)
    problems = prove.validate_traceability(doc, args.repo)
    results = prove.trace_results(args.root, doc, args.version)
    rows = [r for r in doc.get("rows", []) if isinstance(r, dict)] if isinstance(doc, dict) else []
    print(f"prove-trace {args.file}: {len(rows)} row(s), "
          + (f"{len(problems)} problem(s)" if problems else "no problem"))
    for row in rows:
        print(f"  {row.get('id')} [{row.get('status')}] {' '.join(str(row.get('requirement', '')).split())[:110]}"
              + (": " + "; ".join(results[row.get("id")]) if row.get("id") in results else ""))
    _listed(problems)
    return 1 if problems else 0


@_guard
def cmd_measure_plan(args) -> int:
    given = _json(args.hypotheses)
    plan = prove.measure_plan(args.root, args.version, given.get("hypotheses") if isinstance(given, dict) else given)
    print(f"measure-plan: {prove.measure_plan_path(args.root)} holds {len(plan['hypotheses'])} hypothesis(es) for "
          f"{plan['version']}, written {plan['written_at']}; windows {', '.join(plan['windows'])}; it is not rewritten")
    return 0


@_guard
def cmd_measure_record(args) -> int:
    row = prove.measure_record(args.root, args.version, args.window, _json(args.metrics), args.source, args.by)
    print(f"measure-record: {row['version']} at {row['window']}: {len(row['metrics'])} metric(s) from {row['source']}")
    return 0


@_guard
def cmd_measure_verdict(args) -> int:
    got = prove.measure_verdict(args.root, args.version, min_videos=args.min_videos,
                                videos_published=args.videos_published)
    print(f"measure-verdict {got['version']}: commercial verdict {got['commercial']} ({got['observations']} "
          "observation(s) recorded)")
    _listed(got["reasons"])
    for h in got.get("hypotheses", []):
        against = "no comparison value was given" if h["comparison_value"] is None \
            else f"{h['comparison']} {h['comparison_value']:g}: {h['outcome']}; the plan expected {h['direction']}"
        print(f"  {h['id']} {h['metric']} at {h['window']}: "
              + ("not observed" if h["observed"] is None else f"observed {h['observed']:g}; {against}"))
    print(f"  {got['note']}")
    return 0


def register(add, commands) -> None:
    class _Skipped:   # absorbs add_argument calls for a refused name
        def add_argument(self, *a, **kw):
            return None

    def put(name, fn, **kw):
        if name in commands and (getattr(commands[name], "__qualname__", None) != fn.__qualname__
                                 or getattr(commands[name], "__module__", None) != fn.__module__):
            print(f"WARNING: command {name!r} is registered already: the PROVE lane does not replace it", file=sys.stderr)
            return _Skipped()
        s = add(name, **kw)   # cli builds its parser on every main(): ours again is fine
        commands[name] = fn
        return s

    version = "the film version (v1, v2, ...; baseline is v1)"
    s = put("prove-init", cmd_prove_init,
            help="write <root>/prove/contract-v1.json: an unfrozen acceptance contract with the default scorecard and "
                 "gates and no requirement yet; refused when the title has a contract")
    s.add_argument("--title", help="the title as the contract names it (default: the root folder's name)")
    s.add_argument("--prompt", required=True, help="the production requirement the film is proved against")
    s.add_argument("--section", choices=sections.SECTION_IDS,
                   help="seed the contract from a section profile (references/cinematic-standards.md): the rubric with "
                        "its dimension floor, the common gates, a rejection criterion per hard gate and a mandatory "
                        "requirement per reference")
    s = put("prove-check", cmd_prove_check,
            help="validate the latest contract: ids, weights that sum to 100, mandatory requirements with a threshold "
                 "and a procedure, budget, gates; a frozen contract's hash; a draft's relaxations; exit 1 with problems")
    s.add_argument("--contract", type=int, help="the contract version to check (default: the latest)")
    s = put("prove-freeze", cmd_prove_freeze,
            help="freeze the draft contract: its sha256 is written into it and it is not changed afterwards; a draft "
                 "that lowers a standard of the contract it supersedes is refused without --owner-quote")
    s.add_argument("--by", required=True, help="who freezes it")
    s.add_argument("--owner-quote", help="the owner's own words allowing the relaxations; recorded with them")
    s.add_argument("--contract", type=int, help="the contract version to freeze (default: the latest)")
    s = put("prove-new-version", cmd_prove_new_version,
            help="copy the frozen contract to the next version as a draft that records what it supersedes and why")
    s.add_argument("--reason", required=True, help="why a new contract version is needed")
    s.add_argument("--by", required=True, help="who opens it")
    s = put("prove-version", cmd_prove_version,
            help="register a film version by its sha256 in <root>/prove/versions.json; ids run v1, v2, ... and a "
                 "registered version is immutable")
    s.add_argument("--version", required=True, help="v1 (the baseline), v2, ...")
    s.add_argument("--film-sha256", required=True, help="the sha256 of the rendered master")
    s.add_argument("--film-path", help="where the master is; when the file is there its sha256 must match")
    s.add_argument("--duration", type=float, help="the master's length in seconds")
    s.add_argument("--manifest", nargs="+", metavar="PATH",
                   help="files under the root the version was built from; each must exist and is hashed from disk")
    s.add_argument("--predates-contract", action="store_true", help="the film was made before the contract was written")
    s.add_argument("--spend", metavar="JSONFILE",
                   help="the acceptance run's cumulative spend up to this version: {iterations, colab_cu, modal_usd, "
                        "hosted_credits, wall_hours}; the verdict holds it against the contract's budget, and "
                        "a budget figure with no recorded spend (0 included) keeps the verdict pending")
    s.add_argument("--note", help="one line about this version")
    s.add_argument("--by", required=True, help="who registers it")
    s = put("prove-test", cmd_prove_test,
            help="append a test row to <root>/prove/tests.jsonl; the contract must be frozen and unchanged; PASS and "
                 "FAIL need the actual result and evidence, and an evidence file must exist")
    s.add_argument("--test-id", required=True, help="T-<name>; the latest row per test and version wins")
    s.add_argument("--requirement", required=True, help="a requirement (R-...) or rejection criterion (X-...) id of the contract")
    s.add_argument("--version", required=True, help=version)
    s.add_argument("--expected", required=True, help="the expected result")
    s.add_argument("--actual", required=True, help="what was seen; for NOT TESTED, the reason it was not tested")
    s.add_argument("--evidence", required=True,
                   help="a file under the root (path or path#anchor), or 'words:' followed by what was inspected; a "
                        "PASS needs one of the two")
    s.add_argument("--result", required=True, help="PASS, FAIL or \"NOT TESTED\"")
    s.add_argument("--negative", action="store_true",
                   help="a negative test: the check was given a known-bad input and PASS means it rejected it")
    s.add_argument("--deviations", metavar="ID,ID",
                   help="the approved deviations of the requirement that the result relied on, as the frozen contract "
                        "lists them; an id it does not list is refused")
    s.add_argument("--by", required=True, help="who ran the test")
    s = put("source-compare", cmd_source_compare,
            help="compare the title's edition with a saved copy of the real source text, letter for letter, and keep "
                 "the record under review/; before any manuscript correction (rebase-source --against)")
    s.add_argument("--export", help="the export to compare (default: the root's source.json)")
    s.add_argument("--against", required=True, help="a saved copy (text or HTML) of the printed or scan-backed source")
    s.add_argument("--against-name", required=True, help="which printing or transcription it is (title, year, where read)")
    s.add_argument("--against-url", help="where it was read, for the record")
    s.add_argument("--out", help="write the record here instead of review/source-comparison-<revision>.json")
    s = put("prove-exact-text", cmd_prove_exact_text,
            help="compare what is spoken or captioned with the edition, letter for letter (spacing and punctuation "
                 "are not compared); only the requirement's approved deviations may differ, each once and each "
                 "present; reads only unless --out or --test-id is given")
    s.add_argument("--edition", required=True, help="the title's source.json (units[].paragraphs[].text) or a text file")
    s.add_argument("--spoken", required=True, help="an .srt or .vtt caption sidecar, or a transcript as a text file")
    s.add_argument("--from", dest="start", type=float, metavar="SECONDS", help="first cue to compare (after an opening card)")
    s.add_argument("--to", dest="end", type=float, metavar="SECONDS", help="last cue to compare (before a closing card)")
    s.add_argument("--requirement", required=True, help="the exact-text requirement (R-...) whose approved deviations apply")
    s.add_argument("--negative", action="store_true",
                   help="the negative test: one letter is removed from the spoken text first, and the check must fail it")
    s.add_argument("--out", help="write the result as JSON here; with --test-id it is the test row's evidence")
    s.add_argument("--test-id", help="record the result as this test row (T-...); needs --version, --by and --out")
    s.add_argument("--version", help=version)
    s.add_argument("--by", help="who ran the test")
    s = put("prove-defect", cmd_prove_defect,
            help="append a defect to <root>/prove/defects.jsonl with the next id (D-001, ...): where it is in the "
                 "master, its modality, severity and root cause")
    s.add_argument("--version", required=True, help=version)
    s.add_argument("--modality", required=True, help=", ".join(prove.MODALITIES))
    s.add_argument("--severity", required=True, help=", ".join(prove.SEVERITIES))
    s.add_argument("--description", required=True, help="what is wrong, as seen or heard")
    s.add_argument("--root-cause", required=True, help=", ".join(prove.ROOT_CAUSES))
    s.add_argument("--found-by", required=True, help="who or what found it")
    s.add_argument("--t-start", type=float, help="seconds into the master where it starts")
    s.add_argument("--t-end", type=float, help="seconds into the master where it ends")
    s.add_argument("--scene", help="the scene id")
    s.add_argument("--systemic", action="store_true", help="the cause will recur in other films unless the skill changes")
    s = put("prove-resolve", cmd_prove_resolve,
            help="append a defect's new status (the earlier rows are kept): fixed needs --fixed-in, --evidence and "
                 "--regression-checked; accepted or wontfix needs --reason, and on a critical or high defect "
                 "--owner-quote (or, for wontfix, --duplicate-of an open defect at least as severe)")
    s.add_argument("--id", required=True, help="the defect id (D-001, ...)")
    s.add_argument("--status", required=True, help=", ".join(prove.DEFECT_STATUSES))
    s.add_argument("--fixed-in", help="the later version the fix is in")
    s.add_argument("--evidence", help="what shows the defect is gone: a file under the root (path or path#anchor), or "
                                      "'words:' followed by what was inspected")
    s.add_argument("--regression-checked", action="store_true", help="the fix was checked for what it may have broken")
    s.add_argument("--reason", help="why the defect is accepted or left")
    s.add_argument("--owner-quote", help="the owner's own words; needed to accept or leave a critical or high defect")
    s.add_argument("--duplicate-of", metavar="ID",
                   help="with --status wontfix: the open defect, at least as severe, that carries the same finding; "
                        "needs no --owner-quote")
    s.add_argument("--by", required=True, help="who resolves it")
    s = put("prove-score", cmd_prove_score,
            help="append a reviewer's scorecard to <root>/prove/scores.jsonl: every dimension 0-10, or null for a "
                 "dimension the reviewer lists as not inspected")
    s.add_argument("--version", required=True, help=version)
    s.add_argument("--reviewer", required=True, help="the reviewer's name")
    s.add_argument("--scores", required=True, metavar="JSONFILE",
                   help="{\"scores\": {dimension id: 0-10 or null}, \"inspected\": {\"frames\": int, \"audio_heard\": "
                        "bool, \"full_master\": bool, \"not_inspected\": [str]}, \"notes\": str}")
    s.add_argument("--independent", action="store_true", help="the reviewer took no part in making the film")
    s = put("prove-gate", cmd_prove_gate,
            help="append a gate record to <root>/prove/gates.jsonl; evidence is needed, and a gate the contract marks "
                 "owner-only is satisfied only with --owner-quote")
    s.add_argument("--gate", required=True, help="a gate id of the contract")
    s.add_argument("--version", required=True, help=version)
    s.add_argument("--satisfied", required=True, choices=("yes", "no"))
    s.add_argument("--evidence", required=True,
                   help="a file under the root (path or path#anchor), or 'words:' followed by what was inspected")
    s.add_argument("--by", required=True, help="who records it")
    s.add_argument("--owner-quote", help="the owner's own words")
    s = put("prove-verdict", cmd_prove_verdict,
            help="the verdict of a film version against the frozen contract, with every reason; exit 0 only for "
                 "ACCEPTED; a score never makes up for a gate, a test or a defect; reads only")
    s.add_argument("--version", required=True, help=version)
    s = put("prove-compare", cmd_prove_compare,
            help="a later film version against an earlier one: dimension changes, defects fixed and new, tests that "
                 "regressed; exit 0 only when the later one is superior; reads only")
    s.add_argument("--a", required=True, help="the earlier version")
    s.add_argument("--b", required=True, help="the later version")
    s = put("prove-report", cmd_prove_report,
            help="the acceptance report of a film version as markdown: contract, versions, test table, defects by "
                 "timestamp, scores, gates, verdict, what was not inspected")
    s.add_argument("--version", required=True, help=version)
    s.add_argument("--out", metavar="FILE", help="write the report there instead of printing it")
    s = put("prove-trace", cmd_prove_trace,
            help="validate a traceability file of skill enhancements (schema eav.prove-traceability/1): implementation "
                 "paths exist, and each status has the evidence it needs; exit 1 with problems; reads only")
    s.add_argument("--file", required=True, help="the traceability file")
    s.add_argument("--repo", required=True, help="the repository root the file's paths are relative to")
    s.add_argument("--version", help="the film version whose test results are printed beside the rows that name a "
                                     "requirement id of the root's contract (default: the latest registered)")
    s = put("measure-plan", cmd_measure_plan,
            help="write <root>/prove/measure-plan.json once, before publication: the hypotheses, the windows "
                 f"({', '.join(prove.WINDOWS)}) and the metric names")
    s.add_argument("--version", required=True, help=version)
    s.add_argument("--hypotheses", required=True, metavar="JSONFILE",
                   help="[{\"id\", \"decision\", \"metric\", \"direction\": \"up\"|\"down\", \"comparison\", "
                        "\"comparison_value\" (optional number)}]")
    s = put("measure-record", cmd_measure_record,
            help="append one observation of a published version to <root>/prove/measure.jsonl")
    s.add_argument("--version", required=True, help=version)
    s.add_argument("--window", required=True, help=", ".join(prove.WINDOWS))
    s.add_argument("--metrics", required=True, metavar="JSONFILE", help="{metric name: number}; " + ", ".join(prove.METRICS))
    s.add_argument("--source", required=True, help="where the numbers were read from, for example the export file's name")
    s.add_argument("--by", required=True, help="who recorded it")
    s = put("measure-verdict", cmd_measure_verdict,
            help="the commercial verdict: PENDING until a 28d observation and enough published videos exist, then "
                 "EVIDENCE AVAILABLE with the observed number per hypothesis; reads only")
    s.add_argument("--version", required=True, help=version)
    s.add_argument("--videos-published", type=int, required=True, help="how many videos the channel has published")
    s.add_argument("--min-videos", type=int, default=10, help="the number of published videos a reading needs (default 10)")
