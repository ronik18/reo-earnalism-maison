"""Lane L1 commands of the reference pipeline (reference-v1, spec 2026-12-14): sheets specs, freezing the owner's
picks, composing shot edits, batching, and the spend preflight. eav/cli.py registers them through LANE_MODULES.

    refpipe-sheets-spec --root R --input SHEETS_IN.json [--out specs/sheets.json]
    refpipe-freeze      --root R --picks PICKS.json --by WHO --quote "THE OWNER'S WORDS" [--replace NAME ...]
    refpipe-compose     --root R --shots SHOTS.json [--guards GUARDS.json] [--candidates N] --out OUT.json
    refpipe-compose     --root R --pending OUT.json --after-job EDIT_JOB --out PASS2.json
    refpipe-batches     --root R --items ITEMS.json [--lo 40] [--hi 60] [--out BATCHES.json]
    preflight-spend     --root R [--runpod-usd X | --runpod-requests] [--elevenlabs-credits N] [--vidiq-credits N]
                        [--vidiq-balance N] [--require runpod,elevenlabs,vidiq] (default: every provider with a need)
    gate-candidates     --root R --job J [--models DIR] [--dry-run]
    refpipe-guides      --root R --register MANIFEST.json [--replace NAME ...]
    refpipe-guides      --root R --check | --check-job EDIT_JOB
    refpipe-guides      --root R --answer-clothed EDIT_JOB FILE --by REVIEWER --report PATH

Every command writes only the file it names (never over an existing one) and refs/refs.json (freeze); gate-candidates
writes each reference candidate's <stem>.gate.json beside it (eav/sheetgate.py; its own earlier verdict is replaced,
another gate's is kept); refpipe-guides --register writes refs/guides.json (the registry of geometry guides: the
studio's own renderings that fix shape for one sheet, never a reference), --answer-clothed adds to it an independent
reviewer's answer about one candidate of a guide that shows a child (the report must hold the line "child-clothed:
<the candidate's sha256> YES by <reviewer>", written exactly so and alone: any other line that names that sha256
beside a verdict, NO or FAIL, under a bullet, a quote mark, a comment mark or an indent, defeats it, as it does for
a guide review's "guide-review: <guide> PASS by <reviewer>"; a guide that shows a child registers only when its
review row also says child_matte_is_whole_child: true with child_matte_sha256), and its two checks read only and
exit 1 on any problem. None builds or
runs a job, and only preflight-spend reads a provider (two balance reads, no mutation)."""
import json
from pathlib import Path

from . import refsheets

COMPOSE_SCHEMA = "eav.refpipe-compose/1"   # the file refpipe-compose writes: {schema, pass1 (an edit spec), pass2}
NAMES = ("refpipe-sheets-spec", "refpipe-freeze", "refpipe-compose", "refpipe-batches", "preflight-spend",
         "gate-candidates", "refpipe-guides")


def _read(path, what):
    if not path:
        raise ValueError(f"pass {what}")
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_new(path, doc) -> Path:
    p = Path(path)
    if p.exists():
        raise ValueError(f"{p} already exists; pass a new --out (nothing is overwritten)")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def cmd_sheets_spec(args):
    spec = refsheets.sheets_spec(_read(args.input, "--input <sheets input JSON>"))
    out = _write_new(args.out or Path(args.root) / "specs" / "sheets.json", spec)
    print(f"Wrote {out}: {len(spec['items'])} sheet(s) and plate(s), {refsheets.colab_jobs.SHEETS_CANDIDATES} "
          f"candidates each, Qwen-Image ({refsheets.colab_jobs.SHEETS_REPO}).")


def cmd_freeze(args):
    picks = _read(args.picks, "--picks <{name: {job, file}} JSON>")
    review = bool(args.independent_review)
    if not review and (not (args.by or "").strip() or not (args.quote or "").strip()):
        raise ValueError("pass --independent-review (review/independent/*.json accepts each pick's sha256; no person "
                         "is asked), or --by <owner> and --quote <the owner's own words> for picks the owner made")
    from .cli import REPO
    out = refsheets.freeze(args.root, picks, by=args.by, quote=args.quote, replace=list(args.replace or ()),
                           signoff=list(args.signoff or ()), repo=REPO, review=review)
    print(f"Froze {len(picks)} reference(s) in {out}, "
          + ("on their independent reviews" if review else f"picked by {args.by.strip()}")
          + f": {', '.join(sorted(picks))}.")
    frozen = refsheets.load(args.root)
    for name in sorted(args.signoff or ()):   # what the owner's sign-off carries, said at the freeze
        entry = next((sec[name] for sec in frozen.values() if isinstance(sec, dict) and name in sec), {})
        carried = entry.get("signed_off")
        if not carried:
            print(f"  {name}: clean on the check line; the sign-off carries nothing.")
            continue
        print(f"  {name}: frozen on {'the independent review' if review else 'the owner' + chr(39) + 's sign-off'}, reviewed by {carried.get('reviewer') or 'a reviewer'}, with "
              f"{len(carried['defects'])} recorded defect(s) and {len(carried['machine'])} check line row(s) that did "
              "not pass:")
        for d in carried["defects"]:
            print(f"    - {d.get('severity')} {d.get('kind')}: {d.get('detail') or ''}".rstrip(": "))
        for m in carried["machine"]:
            print(f"    - check line {m}")
    from .cli import REPO
    bound = refsheets.bind_bible(args.root, REPO)   # the bible names the frozen refs; the check line reads them there
    if bound:
        print(f"World bible: anchor_file of {', '.join(sorted({w for w, _ in bound}))} now names the frozen sheet(s) "
              f"({', '.join(f'{w} {s_}' for w, s_ in bound)}); rewrite each appearance text to describe its sheet.")


def cmd_compose(args):
    if not (args.shots or args.pending or args.after_job):
        raise ValueError("pass --shots <shot rows JSON> (pass 1), or --pending and --after-job (pass 2)")
    if not args.out:
        raise ValueError("pass --out <file> for the composed spec")
    if args.pending or args.after_job:
        if not (args.pending and args.after_job):
            raise ValueError("pass 2 needs both --pending <compose output> and --after-job <pass 1 edit job>")
        pending = _read(args.pending, "--pending")
        pending = pending.get("pass2") if isinstance(pending, dict) else pending
        spec = refsheets.second_pass(args.root, pending, args.after_job)
        out = _write_new(args.out, spec)
        print(f"Wrote {out}: pass 2 of {len(spec['items'])} shot(s) from the picks of {args.after_job}.")
        return
    shots = _read(args.shots, "--shots <shot rows JSON>")
    shots = shots.get("shots") if isinstance(shots, dict) else shots
    if args.guards:
        guards = _read(args.guards, "--guards")
    else:   # spec 3.5: the title's learned rules, per kind (learning/rules.json), refreshed before the shot edits
        from . import defects, learnrules
        if defects.ledger_path(args.root).is_file():
            learnrules.write(args.root, learnrules.derive(learnrules.rows_of(args.root, None)))
        guards = learnrules.load(args.root)
    got = refsheets.compose(args.root, shots, guards=guards, candidates=args.candidates)
    out = _write_new(args.out, {"schema": COMPOSE_SCHEMA, **got})
    dropped = sorted({k for p in got["guards"].values() for m in p.values() for k in m["dropped"]})
    print(f"Wrote {out}: pass 1 of {len(got['pass1']['items'])} shot(s) for {got['pass1']['target']}"
          + (f"; guards dropped for length on some shots (see its guards manifest): {', '.join(dropped)}"
             if dropped else "")
          + (f"; {len(got['pass2'])} shot(s) wait for pass 2 (refpipe-compose --pending {out} --after-job <job>)"
             if got["pass2"] else "") + ".")


def cmd_batches(args):
    doc = _read(args.items, "--items <edit spec, compose output or item list JSON>")
    items = doc
    if isinstance(doc, dict):
        items = (doc.get("pass1") or doc).get("items")
    got = refsheets.batches(items, args.lo, args.hi)
    print(f"{len(got)} batch(es): " + ", ".join(str(len(b)) for b in got) + " shot(s).")
    if args.out:
        _write_new(args.out, {"schema": "eav.refpipe-batches/1", "lo": args.lo, "hi": args.hi, "batches": got})


def cmd_preflight_spend(args):
    from . import modal_requests, spendcheck, spendneed
    runpod = args.runpod_usd
    if args.runpod_requests:   # the open RunPod reservations: what the queued pods may draw, never 0 by default
        if runpod is not None:
            raise ValueError("pass --runpod-usd or --runpod-requests, not both")
        runpod, rows = spendneed.runpod_need(modal_requests.requests_dir(args.root))
        print("RunPod need from the open requests: " + (", ".join(f"{j} US${u:.2f}" for j, u in rows) if rows else
                                                        "none open (the need is unknown, not 0)"))
    need = {"runpod_usd": runpod, "elevenlabs_credits": args.elevenlabs_credits,
            "vidiq_credits": args.vidiq_credits}
    if args.require is None:   # by default every provider with a need must be read and cover it
        require = [name for name, key in spendcheck.PROVIDERS.items() if need[key] is not None]
    else:
        require = [r.strip() for r in args.require.split(",") if r.strip()]
    result = spendcheck.check(need, spendcheck.real_fetchers(vidiq_balance=args.vidiq_balance), require=require)
    for line in spendcheck.report(result):
        print(line)
    return 0 if result["covered"] else 1   # exit 0 only when every given need was read and covered


def cmd_gate_candidates(args):
    """The local hands and faces gate of a reference job's candidates. Exit 0 when both checks judged every
    reference candidate (whatever they found), 1 when a check did not run on one or another gate's verdict was kept."""
    from . import sheetgate
    rows = sheetgate.gate_job(args.root, args.job, models=args.models, dry_run=args.dry_run)
    for r in rows:
        did = "kept" if r["state"] == "kept" else ("nothing written" if r["verdict"] is None else
                                                   ("would write" if args.dry_run else "wrote")
                                                   + f" {sheetgate.gate_path(r['file']).name}")
        print(f"  {r['file']}: {r['state']} ({did})" + (f": {r['why']}" if r["why"] and r["state"] != "NOT RUN" else ""))
    for why in sorted({r["why"] for r in rows if r["state"] == "NOT RUN" and r["why"]}):   # said once, not per file
        print(f"  not run: {why}")
    judged = [r for r in rows if r["verdict"] is not None]
    whole = [r for r in judged if all(v == "ran" for v in r["verdict"]["checks"].values())]
    count = {s_: sum(1 for r in rows if r["state"] == s_) for s_ in ("pass", "REVIEW", "FAIL", "NOT RUN", "kept")}
    print(f"gate-candidates {args.job}: {len(whole)} of {len(rows)} candidate(s) judged by both checks"
          + (" (dry run: nothing written)" if args.dry_run else "") + ": "
          + ", ".join(f"{n} {s_}" for s_, n in count.items() if n) + ".")
    if len(whole) < len(rows):
        print("A check that did not run leaves its row unreviewed on the check line, as before; see each reason above.")
    print(f"Then: check-candidates --root {args.root} --job {args.job} reads these verdicts.")
    return 0 if rows and len(whole) == len(rows) else 1


def cmd_guides(args):
    """refpipe-guides: register geometry guides, or check the registry or a built job against it (see refsheets)."""
    from .cli import REPO
    modes = [m for m in ("register", "check", "check_job", "answer_clothed") if getattr(args, m, None)]
    if len(modes) != 1:
        raise ValueError("pass exactly one of --register <manifest JSON>, --check, --check-job <edit job> and "
                         "--answer-clothed <edit job> <file>")
    if args.replace and modes != ["register"]:
        raise ValueError("--replace goes with --register")
    if (args.by or args.report) and modes != ["answer_clothed"]:
        raise ValueError("--by and --report go with --answer-clothed")
    if modes == ["answer_clothed"]:
        if not args.by or not args.report:
            raise ValueError("--answer-clothed needs --by <the independent reviewer> and --report <a path in the "
                             "repository holding the line \"child-clothed: <sha256> YES by <reviewer>\">")
        ans = refsheets.answer_child_clothed(args.root, args.answer_clothed[0], args.answer_clothed[1], args.by,
                                             args.report, REPO)
        print(f"Recorded: the child on {ans['job']}/{ans['file']} (guide {ans['guide']}) is clothed, answered by "
              f"{ans['by']} in {ans['report']}. The freeze reads that report again.")
        return 0
    if modes == ["register"]:
        manifest = _read(args.register, "--register <manifest JSON>")
        out = refsheets.register_guides(args.root, manifest, REPO, replace=list(args.replace or ()))
        rows = refsheets.load_guides(args.root)["guides"]
        print(f"Registered {len(manifest['guides'])} guide(s) in {out}:")
        for name in sorted(manifest["guides"]):
            row = rows[name]
            print(f"  {name} for {row['for']}, {row['size'][0]}x{row['size'][1]}, maps {', '.join(sorted(row['maps']))}; "
                  f"clay {row['maps']['clay']['sha256'][:12]}, row {refsheets.guide_row_sha256(row)[:12]}; the matte "
                  f"overlaps the clay's figure at {row['tool']['clay_follow_iou']}; reviewed by {row['review']['by']}"
                  + ("; shows a child, modelled clothed" if row["shows_child"] else ""))
        print("A guide is never frozen and never a reference: it may only be the source of an edit of the sheet it "
              "is registered for.")
        return 0
    if modes == ["check"]:
        found = refsheets.check_guides(args.root, repo=REPO)
        if not found:
            print("No guide is registered (refs/guides.json).")
            return 1
        for name, problems in found.items():
            print(f"  {name}: {'ok' if not problems else 'NOT OK'}")
            for p in problems:
                print(f"    - {p}")
        bad = sum(1 for p in found.values() if p)
        print(f"{len(found) - bad} of {len(found)} registered guide(s) still give their rows.")
        return 1 if bad else 0
    result = refsheets.check_guide_job(args.root, args.check_job, repo=REPO)
    for item in result["items"]:
        corr = item.get("guide_ref_corr") or {}
        margin = ("; clay against its references: " + ", ".join(f"{k} {v}" for k, v in sorted(corr.items()))) if corr else ""
        print(f"  {item['key']}: guide {item['guide']}, {'ok' if not item['problems'] else 'NOT OK'}{margin}")
    for p in result["problems"]:
        print(f"    - {p}")
    print(f"{args.check_job}: {result['guided']} guided item(s), {len(result['problems'])} problem(s)."
          + ("" if result["problems"] else " Every guided item is bound to its registered guide."))
    return 1 if result["problems"] else 0


def register(add, commands) -> None:
    """Add the lane's subcommands (add(name, **kw) gives a parser with --root) and their functions to commands.

    A name another command already holds is refused. cli._parser() runs on every main() and registers the lanes
    each time into the module-level COMMANDS, so a name that already maps to this lane's own function is not a
    clash."""
    fns = dict(zip(NAMES, (cmd_sheets_spec, cmd_freeze, cmd_compose, cmd_batches, cmd_preflight_spend,
                           cmd_gate_candidates, cmd_guides)))
    taken = [n for n in NAMES if n in commands and commands[n] is not fns[n]]
    if taken:
        raise ValueError(f"command name(s) already registered: {', '.join(taken)}")
    s = add("refpipe-sheets-spec", help="reference-v1: a Qwen-Image sheets job spec (anchor sheets, location plates, "
                                        "3 candidates each) from a short input; writes the spec only")
    s.add_argument("--input", help='{"anchors": [{name, state, prompt, seed}], "plates": [{location, tod, prompt, seed}]}')
    s.add_argument("--out", help="the spec to write (default <root>/specs/sheets.json; never overwritten)")
    s = add("refpipe-freeze", help="reference-v1: freeze the owner's sheet and plate picks by sha256 in refs/refs.json")
    s.add_argument("--picks", help='{"anchor-<name>-<state>" | "plate-<location>-<tod>": {"job", "file"}}')
    s.add_argument("--by", help="for picks the owner made: who picked (recorded in refs.json and the record)")
    s.add_argument("--quote", help="for picks the owner made: the owner's own words choosing them (recorded)")
    s.add_argument("--independent-review", action="store_true",
                   help="freeze on review/independent/*.json accepting each pick's sha256 (subject reference_sheet); "
                        "no --by, no --quote, no person")
    s.add_argument("--replace", action="append", metavar="NAME", help="a frozen name the new pick may replace")
    s.add_argument("--signoff", action="append", metavar="NAME",
                   help="a pick the owner signs off by name although the check line does not call it clean: only a "
                        "reviewed candidate with no defect above medium; its defects are listed and kept (owner, 16 "
                        "Dec 2026). The mask and precision checks take no sign-off")
    s = add("refpipe-compose", help="reference-v1: shot rows to a Qwen-Image-Edit spec (plate source, anchor refs); "
                                    "with --pending and --after-job, the pass-2 spec of three-character shots")
    s.add_argument("--shots", help="[{key, subject, framing, location, tod, cast: [names]}]")
    s.add_argument("--guards", help="learning/rules.json (eav.learned-rules/1) or its {kind: {positive, negative}} "
                                     "guards; each shot gets only the kinds it can show, within the length limit "
                                     "(default: the title's own learning/rules.json, derived again from its defects)")
    s.add_argument("--candidates", type=int, default=refsheets.DEFAULT_CANDIDATES)
    s.add_argument("--pending", help="a compose output (its pass2) or a list of pending pass-2 items")
    s.add_argument("--after-job", help="the imported, picked pass-1 edit job")
    s.add_argument("--out", help="the spec to write (never overwritten)")
    s = add("refpipe-batches", help="reference-v1: cut shot items into batches of 40 to 60, never inside a scene")
    s.add_argument("--items", help="an edit spec, a compose output or a list of items with keys")
    s.add_argument("--lo", type=int, default=refsheets.BATCH_LO)
    s.add_argument("--hi", type=int, default=refsheets.BATCH_HI)
    s.add_argument("--out", help="write the batches here (never overwritten)")
    s = add("preflight-spend", help="before any job: read the RunPod balance and the ElevenLabs credits, take the vidIQ "
                                    "balance as given, and stop (exit 1) with what is missing; reads only")
    s.add_argument("--runpod-usd", type=float, help="US$ the planned RunPod jobs need (required with --require runpod)")
    s.add_argument("--elevenlabs-credits", type=int, help="ElevenLabs characters the narration needs (required with "
                                                             "--require elevenlabs)")
    s.add_argument("--vidiq-credits", type=int, help="vidIQ credits the hosted clips need (required with --require "
                                                       "vidiq)")
    s.add_argument("--vidiq-balance", type=float, help="the vidIQ balance read through the vidIQ MCP (vidiq_balance)")
    s.add_argument("--runpod-requests", action="store_true",
                   help="the RunPod need is the worst_case_usd of every open RunPod request (production/audiovisual/"
                        "modal-requests); none open leaves it unknown, never 0")
    s.add_argument("--require", help="providers whose balance must be read, comma-separated (runpod,elevenlabs,vidiq); "
                                     "default: every provider with a need")
    s = add("gate-candidates", help="reference-v1: the hands and faces checks of a sheets job's (or a reference fix's) "
                                    "candidates, on the CPU, written as <stem>.gate.json for check-candidates; a check "
                                    "that cannot run writes nothing and says why")
    s.add_argument("--job", required=True, help="an imported sheets job, or an edit or touch-up job of the references")
    s.add_argument("--models", help="the folder holding face_landmarker.task and hand_landmarker.task (verified by "
                                    "sha256; default: the folder named by EAV_SHEETGATE_MODELS; never downloaded)")
    s.add_argument("--dry-run", action="store_true", help="judge and print; write no gate file")
    s = add("refpipe-guides", help="reference-v1: register the studio's geometry guides (a clay rendering and its "
                                   "matte, by sha256, only with a passed independent review) in refs/guides.json, or "
                                   "check the registry or a built edit job against it; a guide is never a reference")
    s.add_argument("--register", metavar="MANIFEST", help='{"guides": {"guide-<subject>-<state>": {for, size, maps: '
                   '{clay: {sha256}, matte: {sha256}, ...}, scene, measured, origin, third_party_assets, made_by, '
                   'shows_child, review}}}; the pictures are read from <root>/refs/guides/<name>--<map>.png')
    s.add_argument("--replace", action="append", metavar="NAME", help="a registered guide the new row may replace")
    s.add_argument("--check", action="store_true", help="build every registered row again from its files; exit 1 "
                                                         "when one no longer gives its row")
    s.add_argument("--answer-clothed", nargs=2, metavar=("JOB", "FILE"), help="record an independent reviewer's "
                   "answer that the child on this candidate is clothed (a condition of freezing a candidate made "
                   "from a guide that shows a child); with --by and --report")
    s.add_argument("--by", help="with --answer-clothed: the reviewer, who is not the guide's maker")
    s.add_argument("--report", help="with --answer-clothed: the reviewer's report, a path inside the repository")
    s.add_argument("--check-job", metavar="JOB", help="the independent plan check of a built edit job's guided items "
                                                       "(registry, packed bytes, references, fixed words); exit 1 on "
                                                       "any problem or when the job holds no guided item")
    commands.update(fns)
