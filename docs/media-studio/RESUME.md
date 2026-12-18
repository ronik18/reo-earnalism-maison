# Resume procedure

Use this at the start of any session, after a restart, a model change or a quota reset.

1. Read `AGENTS.md` (owner rules) and the root `CLAUDE.md`.
2. Read `docs/media-studio/CONTINUATION.md` (owner, 18 Dec 2026: the durable hand-over; any capable model or Codex can continue from it cold), then `docs/media-studio/CHECKPOINT.json` and `TASK_LEDGER.json`. Do not read the conversation history of earlier sessions.
3. Check the repository: `git fetch origin claude/wonderful-bardeen-s9k90x`, compare with the checkpoint's commit, merge if the remote moved (never reset, stash or force).
4. Check external jobs named in the checkpoint before starting any new one, so nothing is paid for twice:
   the runner log on the owner's Mac, the title's `allowance-ledger.json`, and `decisions.jsonl`.
4a. Read `WORKSTREAMS.json` (owner amendment of 17 Dec 2026): who writes which paths. Before editing a file, `python3 docs/media-studio/check_workstreams.py --owner <path>`; a path owned by another writer's ACTIVE workstream is not edited here.
5. Since 17 Dec 2026 the order of work is `P0_CRITICAL_PATH.md` (the owner's P0 mandate): take its first item that is not blocked. Outside that list, take the first package in `TASK_LEDGER.json` that is RUNNING or PENDING and not blocked. Use the model in `MODEL_ALLOCATION.yaml`.
6. Before an expensive step (GPU job, paid generation, many agents) write the checkpoint first.
7. After each package: update the ledger, the checkpoint, `LIVE_STATUS.md`, one line in `EXECUTION_EVENTS.jsonl`,
   evidence in `VALIDATION_EVIDENCE.md`; commit and push; verify the remote head.
8. Stop and report only for: a spend past a cap, publishing, an account or provider change, rights, an owner pick or approval,
   or a deviation from the approved design.

Prompt for a fresh session or a scheduled run:

> Continue the Earnalism Autonomous Media Studio programme. Follow `docs/media-studio/RESUME.md` exactly and take the next eligible package.

Limit to know: a session cannot restart itself after the provider's usage limit is reached. Until a scheduled run has been
validated (package WP-6), resuming after a quota reset needs the prompt above to be sent once.
