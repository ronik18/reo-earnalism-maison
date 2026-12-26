#!/usr/bin/env python3
"""Write docs/media-studio/HEARTBEAT.json: when the implementation owner was last alive and what it is doing.

Read from the clock and from the state files; nothing is typed by hand. It holds no credential, no account
balance, no private analytics and no spend figure. Run from the repository root before a milestone commit:

    python3 docs/media-studio/heartbeat.py
"""
import collections
import datetime
import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=HERE).stdout.strip()


def main():
    checkpoint = json.loads((HERE / "CHECKPOINT.json").read_text())
    ledger = json.loads((HERE / "TASK_LEDGER.json").read_text())
    packages = ledger["packages"] if isinstance(ledger, dict) else ledger
    beat = {
        "schema": "earnalism.media-studio.heartbeat/1",
        "heartbeat_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "clock": "read from the machine clock when this file was written",
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head_when_written": git("rev-parse", "HEAD"),
        "head_note": "the commit that carries this file is the child of head_when_written",
        "checkpoint_at": checkpoint.get("at"),
        "next_package": checkpoint.get("next_package"),
        "next_step": checkpoint.get("next_step"),
        "agents_running": checkpoint.get("agents_running", []),
        "package_status_counts": dict(collections.Counter(p.get("status") for p in packages)),
        "packages": {p.get("id"): p.get("status") for p in packages},
        "where_to_look": {
            "status": "docs/media-studio/LIVE_STATUS.md",
            "ledger": "docs/media-studio/TASK_LEDGER.json",
            "events": "docs/media-studio/EXECUTION_EVENTS.jsonl",
            "evidence": "docs/media-studio/VALIDATION_EVIDENCE.md",
            "prerequisites": "docs/media-studio/PREREQUISITES.md",
            "traceability": "docs/media-studio/REQUIREMENTS_TRACEABILITY.csv",
            "supervisor_findings": "docs/media-studio/supervision/CODEX_FINDINGS.md",
        },
    }
    (HERE / "HEARTBEAT.json").write_text(json.dumps(beat, indent=2, ensure_ascii=False) + "\n")
    print(beat["heartbeat_at"], beat["head_when_written"][:8])


if __name__ == "__main__":
    main()
