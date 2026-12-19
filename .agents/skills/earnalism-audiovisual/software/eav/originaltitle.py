"""`init-original`: a title record for an original script with no third-party source text, so that its scene-less music
and sound jobs can be built (references/release-compliance.md, "Original-script titles").

It writes `record.json` only: the script's sha256, the owner's `commissioned_ai_assisted` authorisation (verified by
`sourcerights.check_commissioned`; it asserts no ownership and clears no region), the allowance ledger and the title caps,
pinned exactly as `init` pins them. No source.json, no plan: such a record can build `job music` for a spec with no
"scene" and nothing else. Every budget and ledger check, the forbidden-model list and the weight-hash recording of the
job builder run unchanged. No network, no provider call, no secret."""
import os
import re
from pathlib import Path

from . import budget, sourcerights
from .record import Record, sha256_file

KIND = "original_script"
_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def is_original(rec) -> bool:
    return isinstance((rec.data.get("source") or {}), dict) and (rec.data.get("source") or {}).get("kind") == KIND


def rights_problems(rec) -> list[str]:
    """Why the title's commissioned authorisation no longer holds (empty: it does), against the files as they are now."""
    src = rec.data.get("source") or {}
    block = src.get("commissioned")
    reasons = sourcerights.verify_commissioned(block, base=rec.root)
    script = Path(str((src.get("script") or {}).get("path") or ""))
    if script.name:
        try:
            now = sha256_file(sourcerights.resolve_stored(str(script), rec.root))
        except OSError:
            now = None
        if now != (src.get("script") or {}).get("sha256") or now != (block or {}).get("input_sha256"):
            reasons.append("the script is not the file the authorisation names by hash")
    else:
        reasons.append("the record names no script")
    return reasons


def add_parsers(sub) -> None:
    s = sub.add_parser("init-original", help="a record for an original script with no book text (commissioned_ai_assisted "
                                             "basis): lets `job music` build a scene-less stems job; writes record.json only")
    s.add_argument("--root", required=True, help="the new title root")
    s.add_argument("--slug", required=True)
    s.add_argument("--script", required=True, help="the script file (its sha256 is what the authorisation binds)")
    s.add_argument("--rights", required=True, help="the owner's eav.source-rights/1 file of basis commissioned_ai_assisted")
    s.add_argument("--ledger", help="the shared allowance ledger (default: allowance-ledger.json beside the root)")
    s.add_argument("--title-caps", help="the owner's title-caps.json")


def cmd(args) -> int:
    from . import cli
    Stop = cli.Stop
    if not _SLUG.fullmatch(args.slug):
        raise Stop(f"slug {args.slug!r} is not a plain slug", "Use lowercase letters, digits and hyphens")
    script = Path(args.script)
    if not script.is_file():
        raise Stop(f"no script at {script}", "Pass the script file the owner commissioned")
    root = Path(args.root)
    if (root / "record.json").exists():
        raise Stop(f"{root} already holds a production record", f"{cli.PROG} status --root {root}")
    sha = sha256_file(script)
    res = sourcerights.check_commissioned(args.rights, sha)
    if not res["ok"]:
        raise Stop("no commissioned authorisation: " + "; ".join(res["reasons"]),
                   "The owner writes it (references/release-compliance.md, Original-script titles)")
    edition = f"original-{args.slug}"
    ledger = cli._requested_ledger(args) or (root.parent / "allowance-ledger.json").resolve()
    here = Path(os.path.relpath(root.resolve(), ledger.parent)).as_posix()
    try:   # R26, as init: one root per edition unless the owner ruled a sibling
        others = sorted(budget.unruled_roots(ledger, edition, here, budget.Ledger(ledger).roots(edition)))
    except ValueError as exc:
        raise Stop(str(exc), f"Fix {budget.EDITION_ROOTS} beside the ledger (references/compute-budget.md)")
    if others:
        raise Stop(f"edition {edition} already has a title root on this ledger ({', '.join(others)})",
                   f"Continue that root: {cli.PROG} status --root {ledger.parent / others[0]}")
    if args.title_caps and not Path(args.title_caps).is_file():
        raise Stop(f"--title-caps {args.title_caps} does not exist", "Pass the owner's title-caps.json")
    rec = Record.create(root, args.slug, {
        "edition_id": edition, "kind": KIND, "language": None, "rights": {"basis": sourcerights.COMMISSIONED_BASIS},
        "public_domain_evidence": False, "script": {"path": sourcerights.stored_path(script), "sha256": sha},
        "commissioned": res["commissioned"]})
    rec.data["ledger"] = Path(os.path.relpath(ledger, root.resolve())).as_posix()
    rec.data["pipeline"] = cli.PIPELINE_DEFAULT
    caps = Path(args.title_caps).resolve() if args.title_caps else budget.caps_path(ledger)
    if caps is not None:
        rec.data["title_caps"] = Path(os.path.relpath(caps, root.resolve())).as_posix()
    rec._save()
    rec.event("init", "ok", {"slug": args.slug, "source_kind": KIND, "basis": sourcerights.COMMISSIONED_BASIS})
    print(f"Initialised original-script title {args.slug} (basis {sourcerights.COMMISSIONED_BASIS}: authorisation to proceed, "
          "no ownership asserted, no region cleared). Only a scene-less music job can be built here: "
          f"{cli.PROG} job music --root {root} --film 1 --rates <rates.json> --spec <stems.json>")
    return 0
