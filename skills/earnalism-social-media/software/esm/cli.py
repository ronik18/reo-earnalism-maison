"""esm command line. Writes drafts and reports only; never posts or calls a provider."""
import argparse
import json
import sys
from pathlib import Path

from . import approval, catalogue, leads, scorecard, week

DEFAULT_CANDIDATES = "candidates-20261124.json"


def cmd_catalogue(args) -> int:
    fetch = catalogue.make_fetch(args.site)
    candidates = args.candidates
    if candidates is None:
        default = Path(args.intake) / DEFAULT_CANDIDATES
        candidates = str(default) if default.is_file() else None
    print(f"audience from: {candidates or 'nothing (every title unrated)'}")
    doc = catalogue.build(args.site, args.intake, fetch, candidates)
    Path(args.out).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(doc['titles'])} titles matched, {len(doc['unmatched'])} unmatched -> {args.out}")
    for u in doc["unmatched"]:
        print(f"  unmatched: {u['edition_id']} {u['page_title']!r}", file=sys.stderr)
    return 2 if doc["unmatched"] and not args.allow_unmatched else 0


def load_quotes(path) -> dict:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("schema") != "earnalism.social_quotes.v1" \
            or not isinstance(doc.get("quotes"), dict):
        raise ValueError(f"{path} is not an earnalism.social_quotes.v1 file")
    for slug, qs in doc["quotes"].items():
        if not isinstance(qs, list) or not all(isinstance(q, str) for q in qs):
            raise ValueError(f"{path}: quotes for {slug} must be a list of strings")
    return doc["quotes"]


def cmd_week(args) -> int:
    cat = json.loads(Path(args.catalogue).read_text(encoding="utf-8"))
    ledger_path = Path(args.ledger) if args.ledger else None
    ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path and ledger_path.is_file() else {}
    titles = [s for s in args.titles.split(",") if s] if args.titles else None
    try:
        quotes = load_quotes(args.quotes) if args.quotes else None
        new = week.build(cat, args.week, ledger, args.out, per_week=args.per_week, titles=titles,
                         render_cards=not args.no_cards, quotes=quotes, replace=args.replace)
    except ValueError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(f"drafts written to {args.out} (nothing posted)")
    if args.commit_ledger:
        if not ledger_path:
            print("refused: --commit-ledger needs --ledger", file=sys.stderr)
            return 2
        ledger_path.write_text(json.dumps(new, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


def cmd_approve(args) -> int:
    try:
        doc = approval.approve(args.batch, args.by, args.note)
    except ValueError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(f"approval recorded in {Path(args.batch) / 'approval.json'} for posts.json sha256 {doc['posts_sha256']}")
    return 0


def cmd_check_approval(args) -> int:
    try:
        why = approval.check(args.batch)
    except ValueError as e:
        why = str(e)
    if why:
        print(f"not approved: {why}", file=sys.stderr)
        return 2
    print("approved: approval.json matches posts.json")
    return 0


def cmd_leads(args) -> int:
    try:
        res = leads.run(args.infile, args.out or leads.repo_root() / ".local" / "leads")
    except ValueError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(f"{res['count']} inquiries triaged -> {res['digest']} (nothing sent)")
    return 0


def cmd_scorecard(args) -> int:
    if Path(args.out).suffix != ".md":
        print("refused: --out must be a .md file (the JSON sidecar is written beside it)", file=sys.stderr)
        return 2
    try:
        funnel = json.loads(Path(args.funnel).read_text(encoding="utf-8"))
        native = Path(args.native).read_text(encoding="utf-8") if args.native else None
        previous = json.loads(Path(args.previous).read_text(encoding="utf-8")) if args.previous else None
        posted = [s for s in args.posted_sources.split(",") if s.strip()] if args.posted_sources else None
        card = scorecard.build(funnel, native, previous, posted_sources=posted)
    except json.JSONDecodeError as e:
        print(f"refused: not JSON ({e.msg})", file=sys.stderr)
        return 2
    Path(args.out).write_text(scorecard.render(card), encoding="utf-8")
    json_out = Path(args.out).with_suffix(".json")  # feed to a later run's --previous
    json_out.write_text(json.dumps(card, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"scorecard written to {args.out} and {json_out}")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="esm")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("catalogue")
    c.add_argument("--site", default="https://theearnalism.com")
    c.add_argument("--intake", required=True)
    c.add_argument("--candidates", help=f"audience ratings; default <intake>/{DEFAULT_CANDIDATES} if present")
    c.add_argument("--out", default="catalogue.json")
    c.add_argument("--allow-unmatched", action="store_true")
    c.set_defaults(fn=cmd_catalogue)
    w = sub.add_parser("week")
    w.add_argument("--catalogue", required=True)
    w.add_argument("--week", required=True)
    w.add_argument("--out", required=True)
    w.add_argument("--ledger")
    w.add_argument("--titles")
    w.add_argument("--quotes", help="curated exact quotes JSON (earnalism.social_quotes.v1)")
    w.add_argument("--per-week", type=int, default=3)
    w.add_argument("--no-cards", action="store_true")
    w.add_argument("--commit-ledger", action="store_true",
                   help="record the featured titles in --ledger when the batch is built")
    w.add_argument("--replace", action="store_true", help="rebuild a batch that has posts.json but no approval.json")
    w.set_defaults(fn=cmd_week)
    ap = sub.add_parser("approve")
    ap.add_argument("--batch", required=True, help="batch directory holding posts.json")
    ap.add_argument("--by", required=True)
    ap.add_argument("--note", required=True, help="the owner's exact words approving the batch")
    ap.set_defaults(fn=cmd_approve)
    ca = sub.add_parser("check-approval")
    ca.add_argument("--batch", required=True)
    ca.set_defaults(fn=cmd_check_approval)
    l = sub.add_parser("leads")
    l.add_argument("--in", dest="infile", required=True, help="JSON-lines inbox")
    l.add_argument("--out", default=None, help="default <repo>/.local/leads")
    l.set_defaults(fn=cmd_leads)
    sc = sub.add_parser("scorecard")
    sc.add_argument("--funnel", required=True, help="funnel_report --json --by-campaign output")
    sc.add_argument("--native", help="CSV platform,metric,value read by the owner")
    sc.add_argument("--previous", help="previous scorecard as JSON (optional)")
    sc.add_argument("--posted-sources", help="comma-separated platforms the owner posted on")
    sc.add_argument("--out", required=True)
    sc.set_defaults(fn=cmd_scorecard)
    return p


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        return args.fn(args)
    except (OSError, ValueError, RuntimeError) as e:  # bad XML, non-UTF-8 pages, Pillow without libraqm
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
