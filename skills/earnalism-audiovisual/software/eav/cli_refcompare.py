"""`ref-compare check <record.json> --contract <contract.json> [--files <dir>]`: check the record of an attribute-based
reference comparison (eav/refcompare.py, references/reference-comparison.md). Reads only. Exit 0 and the verdict when the
record is sound, 1 with every problem when it is not, 2 when a file cannot be read.

`register(add, commands)` is called by eav/cli.py's LANE_MODULES hook. `--root` (every command has it) is where the
subject files are read from; the hashes are re-checked only when it holds them, and a missing file is refused."""
from . import refcompare


def cmd_ref_compare(args) -> int:
    try:
        record, contract = refcompare.load(args.record), refcompare.load(args.contract)
    except ValueError as e:
        print(f"STOP: {e}")
        return 2
    problems = refcompare.check(record, contract, None if args.no_files else args.root)
    if problems:
        print(f"ref-compare: {len(problems)} problem(s)")
        for p in problems:
            print(f"  - {p}")
        return 1
    verdict = record["verdict"]
    print(f"ref-compare: record sound; verdict {verdict} ({'passes' if refcompare.passes(verdict) else 'does not pass'})")
    return 0


def register(add, commands) -> None:
    if "ref-compare" in commands and commands["ref-compare"] is not cmd_ref_compare:
        import sys
        print("WARNING: command 'ref-compare' is registered already", file=sys.stderr)
        return
    s = add("ref-compare", help="check the record of an attribute-based reference comparison against its contract")
    s.add_argument("action", choices=("check",))
    s.add_argument("record", help="the comparison record (JSON)")
    s.add_argument("--contract", required=True, help="the contract file holding the requirement (JSON)")
    s.add_argument("--no-files", action="store_true",
                   help="skip re-reading the subject files (default: they are read under --root and must match)")
    commands["ref-compare"] = cmd_ref_compare
