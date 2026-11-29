"""esm command line. Writes drafts and reports only; never posts or calls a provider."""
import argparse
import json
import sys
from pathlib import Path

from . import catalogue, week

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


def cmd_week(args) -> int:
    cat = json.loads(Path(args.catalogue).read_text(encoding="utf-8"))
    ledger_path = Path(args.ledger) if args.ledger else None
    ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path and ledger_path.is_file() else {}
    titles = [s for s in args.titles.split(",") if s] if args.titles else None
    try:
        new = week.build(cat, args.week, ledger, args.out, per_week=args.per_week, titles=titles,
                         render_cards=not args.no_cards)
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
    w.add_argument("--per-week", type=int, default=3)
    w.add_argument("--no-cards", action="store_true")
    w.add_argument("--commit-ledger", action="store_true")
    w.set_defaults(fn=cmd_week)
    return p


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        return args.fn(args)
    except (OSError, ValueError) as e:  # includes bad XML and non-UTF-8 pages (raised as ValueError)
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
