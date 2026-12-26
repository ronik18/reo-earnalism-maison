"""`eav make-review`: the owner's waiver of a blocking rubric item and the owner's review of the promo drafts.

Like `make-confirm`, it is the owner's command and records exactly what is passed on the command line: the sha256 the
owner read (`--sha`), `--by`, `--quote` and, for a waiver, the items. Nothing is inferred, defaulted or approved here,
and no identity is checked (the owner's words are the owner's). `make` never runs it (make.MAKE_REFUSED) and never
writes either event.

  --slot rubric --target film-NN   the rubric report of that film (read-only without --record). `--record --sha S
                                   --waive ITEM[,ITEM] --by OWNER --quote "words"` records make/rubric_waived for
                                   exactly the report whose sha256 is S. An item is waivable only when it is a blocking
                                   `fail` or `not_run` of that report and the rubric allows it (never a label.* item).
  --slot promo --lang L            the latest promo draft manifest of that language (read-only without --record).
                                   `--record --sha S --by OWNER --quote "words"` records make/promo_reviewed for the
                                   exact manifest, only while it is a `draft` (never a blocked one). The manifest lists
                                   one draft set per film of the title, so one review covers every film's drafts.

`--root` is the title root that holds the report or the drafts (a derived language's child root for its own film). A
waiver binds the report's sha256, and the report names the rubric's sha256 and the film's: if either input changes
the report changes, and the waiver no longer matches (it lapses; the item is `fail` again)."""
import hashlib
import json
import re
from pathlib import Path

from . import makeinputs, rubric
from . import indreview

WAIVE_EVENT = ("make", "rubric_waived")     # {target, lang, report_sha256, items, by, quote[, reason]}
PROMO_EVENT = ("make", "promo_reviewed")    # {lang, manifest_sha256, n, by, quote}
SLOTS = ("rubric", "promo")
PROMO_DIR = Path("make") / "promo"
_DRAFT = re.compile(r"draft-(\d{3,})")


def _cli():
    from . import cli
    return cli


def _words(sha, by, quote) -> None:
    """ValueError for a blank or draft-marked --sha, --by or --quote (the same rules as make-confirm --record)."""
    makeinputs._check_owner_words(sha, by, quote)


def _waivable(item_id: str) -> bool:
    """The rubric allows the owner to waive this item (a label.* item never, whatever a file says)."""
    row = next((i for i in rubric.load().get("items", []) if i.get("id") == item_id), None)
    return bool(row) and row.get("waivable") is True and row.get("dimension") not in rubric.NOT_WAIVABLE_DIMENSIONS


def _current_report(root, target):
    """(report, sha256) of the report make wrote, only when its bytes are the sidecar's. ValueError otherwise."""
    report, sha, side = rubric.read_report(root, target)
    if report is None:
        raise ValueError(f"there is no rubric report of {target} under {root}/make/review yet; run make so it is written")
    if side is None or sha != side:
        raise ValueError(f"the rubric report of {target} does not match its sha256 sidecar: it was edited, so nothing "
                         "binds to it; make writes it again")
    return report, sha


def record_waiver(rec, root, target, lang, sha, items, by, quote, reason=None) -> dict:
    """Record make/rubric_waived and return its detail. ValueError (nothing recorded) when --by or --quote is blank,
    `sha` is not the current report's sha256, an item is not waivable (label.*, or the rubric says not), or an item is
    not a blocking `fail` or `not_run` of that report."""
    _words(sha, by, quote)
    items = list(dict.fromkeys(str(i).strip() for i in (items or []) if str(i).strip()))
    if not items:
        raise ValueError("--waive names no item: pass --waive ITEM[,ITEM] (the ids the report lists)")
    report, current = _current_report(root, target)
    if sha.strip() != current:
        raise ValueError(f"--sha {sha.strip()[:12]} is not the rubric report of {target} now on disk (sha256 "
                         f"{current[:12]}): it changed since it was read; nothing recorded")
    if lang is not None and lang != report.get("lang"):
        raise ValueError(f"--lang {lang!r} is not the language of the report ({report.get('lang')!r}); nothing recorded")
    never = [i for i in items if not _waivable(i)]
    if never:
        raise ValueError(f"{', '.join(never)}: not waivable (a label, licence or other item the rubric never lets the owner "
                         "waive); fix it instead; nothing recorded")
    rows = {i["id"]: i for i in report["items"]}
    open_ = {i for i, r in rows.items() if r["blocking"] and r["status"] in ("fail", "not_run")}
    bad = [i for i in items if i not in open_]
    if bad:
        raise ValueError(f"{', '.join(bad)}: not a blocking fail or not_run of this report (the open ones: "
                         f"{', '.join(sorted(open_)) or 'none'}); nothing to waive")
    detail = {"target": target, "lang": report["lang"], "report_sha256": current, "items": items,
              "by": by.strip(), "quote": quote.strip(), **({"reason": reason.strip()} if (reason or "").strip() else {})}
    rec.event(*WAIVE_EVENT, detail)
    return detail


def unwaived_fails(rec, report, report_sha) -> list:
    """The report's blocking failures that the owner has not waived for exactly this report (its sha256), in report order."""
    waived = waivers(rec, report["target"], report["lang"], report_sha)
    return [i for i in report["blocking_fails"] if i not in waived]


def waivers(rec, target, lang, report_sha) -> set:
    """The item ids the owner waived for exactly this report (sha256), in this language. An event without the owner's
    words, or naming a non-waivable item, counts for nothing."""
    out = set()
    for e in rec.data["events"]:
        if (e["stage"], e["result"]) != WAIVE_EVENT:
            continue
        d = e["detail"]
        if d.get("target") != target or d.get("lang") != lang or d.get("report_sha256") != report_sha:
            continue
        if not (str(d.get("by") or "").strip() and str(d.get("quote") or "").strip()) or not isinstance(d.get("items"), list):
            continue
        out |= {i for i in d["items"] if isinstance(i, str) and _waivable(i)}
    return out


# ------------------------------------------------------------------------------------------------ the promo drafts
def promo_dir(root, lang) -> Path:
    return Path(root) / PROMO_DIR / lang


def latest_manifest(root, lang):
    """(manifest, sha256, sidecar sha256 or None, path) of the newest draft of `lang`, or (None, None, None, None)."""
    base = promo_dir(root, lang)
    drafts = sorted((d for d in base.glob("draft-*") if d.is_dir() and _DRAFT.fullmatch(d.name)),
                    key=lambda d: int(_DRAFT.fullmatch(d.name).group(1))) if base.is_dir() else []
    for d in reversed(drafts):
        p = d / "promo.json"
        if not p.is_file():
            continue
        raw = p.read_bytes()
        try:
            doc = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            continue
        side = d / "promo.sha256"
        return doc, hashlib.sha256(raw).hexdigest(), (side.read_text(encoding="utf-8").strip() if side.is_file() else None), p
    return None, None, None, None


def record_promo(rec, root, lang, sha, by, quote, review=False) -> dict:
    """Record make/promo_reviewed for the newest draft manifest of `lang` (it binds every film's draft set the manifest
    lists, through its sha256). ValueError (nothing recorded) when --by or --quote is blank, there is no draft, `sha` is
    not its sha256 (a stale manifest), its sidecar disagrees, or it is not a `draft` (a blocked manifest is not reviewed:
    it is fixed)."""
    if review:
        if by or quote:
            raise ValueError("an independent review takes no --by and no --quote; nothing recorded")
    else:
        _words(sha, by, quote)
    doc, current, side, _ = latest_manifest(root, lang)
    if doc is None:
        raise ValueError(f"there is no promo draft of {lang} under {Path(root) / PROMO_DIR / lang} yet; make builds it "
                         "after the owner's G5")
    if side is None or side != current:
        raise ValueError("the promo manifest does not match its sha256 sidecar: it was edited; nothing binds to it")
    if sha.strip() != current:
        raise ValueError(f"--sha {sha.strip()[:12]} is not the newest promo manifest of {lang} (sha256 {current[:12]}): it "
                         "changed since it was read; nothing recorded")
    if doc.get("status") != "draft":
        raise ValueError(f"the promo manifest of {lang} is {doc.get('status')!r}, not 'draft' "
                         f"({'; '.join(map(str, doc.get('problems') or [])) or 'see its problems'}): a blocked draft is "
                         "fixed, never reviewed; nothing recorded")
    if review:
        cited, why = indreview.find(root, "promo_manifest", current)
        if not cited:
            raise ValueError(f"{indreview.how('promo_manifest', current)} ({why}); nothing recorded")
        who = {"by": cited["reviewer"], "independent_review": cited}
    else:
        who = {"by": by.strip(), "quote": quote.strip()}
    detail = {"lang": lang, "manifest_sha256": current, "n": doc.get("n"), **who}
    rec.event(*PROMO_EVENT, detail)
    return detail


def promo_reviewed(rec, lang, manifest_sha):
    """The make/promo_reviewed detail (an independent review's, or the owner's) for exactly this manifest sha256 of `lang`, or None."""
    for e in reversed(rec.data["events"]):
        d = e["detail"]
        if (e["stage"], e["result"]) == PROMO_EVENT and d.get("lang") == lang and d.get("manifest_sha256") == manifest_sha \
                and str(d.get("by") or "").strip() and (str(d.get("quote") or "").strip() or d.get("independent_review")):
            return d
    return None


# ------------------------------------------------------------------------------------------------ the command
def owner_command(root, slot, target=None, lang=None, sha="<sha>", items=None) -> str:
    cli = _cli()
    if slot == "rubric":
        return (f"{cli.PROG} make-review --root {root} --slot rubric --target {target}"
                + (f" --lang {lang}" if lang else "") + f" --record --sha {sha} --waive {','.join(items or ['<item>'])} "
                "--by <owner> --quote \"<the owner's words>\"")
    return f"{cli.PROG} make-review --root {root} --slot promo --lang {lang} --record --sha {sha} --independent-review"


def _print_report(root, report, sha, target):
    print(f"make-review rubric: the report of {target} ({report['lang']}) sha256 {sha}")
    print(f" rubric {report['rubric']['version']} sha256 {report['rubric']['sha256']}; film {report['film']['mp4_sha256']}; "
          f"verdict {report['verdict']} (a proposal for the owner's watch, never an approval)")
    for i in report["items"]:
        if i["status"] in ("pass",):
            continue
        mark = "BLOCKING " if i["blocking"] and i["status"] in ("fail", "not_run") else ""
        print(f" {mark}{i['id']}: {i['status']}: {i['measured']} (wanted {i['threshold']}); fix, {i['fix']['who']}: "
              f"{i['fix']['text']}")
    return [i["id"] for i in report["items"] if i["blocking"] and i["status"] in ("fail", "not_run") and _waivable(i["id"])]


def cmd_make_review(args) -> int:
    """eav make-review --root R --slot rubric|promo ...: print the report or the draft manifest (read-only unless
    --record) and the exact owner command; --record writes only make/rubric_waived or make/promo_reviewed."""
    cli = _cli()
    stop = cli.Stop
    slot = args.slot
    rec = cli._record(args.root)
    root = rec.root
    given = [f for f, v in (("--sha", args.sha), ("--by", args.by), ("--quote", args.quote), ("--waive", args.waive),
                            ("--reason", args.reason)) if v]
    if args.record:
        by_review = bool(args.independent_review)
        if by_review and slot == "rubric":
            raise stop("a waiver lowers a blocking rubric item: it is never a review's; fix the item", "Drop "
                       "--independent-review")
        if not ((args.sha or "").strip() and (by_review or ((args.by or "").strip() and (args.quote or "").strip()))):
            raise stop("--record needs --independent-review (--slot promo), or it is the owner's decision: it needs --sha <the sha256 printed here>, --by <owner> and "
                       "--quote \"<words>\"", "Add --sha, --by and --quote (the owner's own words); make never records it")
    elif given:
        raise stop(f"{', '.join(given)} go with --record", "Add --record, or drop them")
    if slot == "rubric":
        if not args.target:
            raise stop("--slot rubric needs --target film-NN", f"{cli.PROG} make-review --root {root} --slot rubric --target film-01")
        try:
            report, sha = _current_report(root, args.target)
        except ValueError as e:
            raise stop(str(e), f"{cli.PROG} make --root {root}") from e
        open_waivable = _print_report(root, report, sha, args.target)
        cmd = owner_command(root, "rubric", args.target, report["lang"], sha, open_waivable)
        if not args.record:
            print("Next: " + (f"the owner reads the report and, to waive a waivable item, runs: {cmd}" if open_waivable else
                              f"nothing here may be waived: fix the items above, then run {cli.PROG} make for the title again"))
            return 0
        items = [x for x in (args.waive or "").split(",")]
        try:
            detail = record_waiver(rec, root, args.target, args.lang, args.sha, items, args.by, args.quote, args.reason)
        except ValueError as e:
            raise stop(str(e), "Read the report above and record its sha: " + cmd) from e
        print(f"Recorded the owner's waiver of {', '.join(detail['items'])} for the report {sha[:12]} (by {detail['by']}).")
        print(f"Next: run {cli.PROG} make for the title again (it re-reads this report)")
        return 0
    lang = args.lang or (rec.data.get("source") or {}).get("language")
    if not lang:
        raise stop("--slot promo needs --lang", f"{cli.PROG} make-review --root {root} --slot promo --lang en")
    doc, sha, side, path = latest_manifest(root, lang)
    if doc is None:
        raise stop(f"there is no promo draft of {lang} yet", f"{cli.PROG} make --root {root}")
    print(f"make-review promo: the newest draft of {lang} (draft {doc.get('n')}), manifest sha256 {sha}, status {doc.get('status')}")
    print(f" manifest {path}")
    sets = doc.get("films") if isinstance(doc.get("films"), list) else [doc]   # one set per film, named by film index
    for e in sets:
        sub = f"{e.get('dir')}/" if e is not doc else ""
        for kind, a in sorted(((e.get("assets") if isinstance(e, dict) else None) or {}).items()):
            print(f" {kind}: {sub}{a.get('file')} sha256 {a.get('sha256')}")
    for p in doc.get("problems") or []:
        print(f" PROBLEM: {p}")
    cmd = owner_command(root, "promo", lang=lang, sha=sha)
    if not args.record:
        print("Next: " + (f"an independent reviewer checks the drafts and records it: {cmd}" if doc.get("status") == "draft"
                          else "nothing to review: the draft is blocked; it is fixed first"))
        return 0
    try:
        detail = record_promo(rec, root, lang, args.sha, args.by, args.quote, review=bool(args.independent_review))
    except ValueError as e:
        raise stop(str(e), "Read the manifest above and record its sha: " + cmd) from e
    print(f"Recorded the {'independent' if args.independent_review else 'owner' + chr(39) + 's'} review of the {lang} promo draft {detail['n']} ({sha[:12]}, by {detail['by']}).")
    print(f"Next: run {cli.PROG} make for the title again")
    return 0
