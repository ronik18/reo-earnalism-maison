# Narration run report: Bharat at the Crossroads, Chapter 1 (film-01, en)

Status: STOPPED BEFORE ANY SPEND. Nothing reserved, issued, generated, settled or imported. 0 credits spent of the 19,599 cap.

## Why I stopped (model conflict between the order route and voice.json)

The brief says to use the model in R/voice.json (`eleven_v4`) and to stop if the docs and the CLI disagree. They do:

- The order, `takes-plan.json` (`"model": "eleven_v3"`, `eav.takes-plan/1`) and `eleven.MODEL = "eleven_v3"` fix the make-written order route to `eleven_v3`.
  - `eleven reserve` writes each ledger row with `model` = the plan's model (`eleven.py` ~733-815), so rows would be recorded as `eleven_v3`.
  - `import-take --manifest` (`eleven_import.py` lines 44, 67-69, 442-444) refuses any `--model` other than `eleven_v3`, and refuses a take whose ledger row did not voice `eleven_v3`/the plan's voice.
  - The `Next:` line printed by `make` (make/state.json) also says `--model eleven_v3`, as the CLI code does (cli.py 1561, 2813).
- `voice.json` = `{"model_id": "eleven_v4"}` is read only by the per-passage Eleven v4 route (`split-passages`, `<scene>-p<NN>.txt`, `import-take` without `--manifest`, `cli.py` `_v4_model`/`_import_passages`). That route does not take an order, a takes plan or the ElevenLabs ledger reserve/settle path. `earnalism-voice.md` lines 72-73 say voice.json is not used by the one-take (`eleven_v3`) route.
- Neither doc nor CLI message says how to voice an order-001 take with v4. The takes plan is 40 takes plus 3 frames (max 45 s each), not 15-30 s passages, and the scripts contain no audio tags.

Consequence either way is irreversible spend with a wrong record:
- Generate with `eleven_v4` (voice.json): the ledger and the imported job would claim `eleven_v3`, or the CLI refuses the import; a false model record.
- Generate with `eleven_v3` (what the CLI and order enforce): that departs from the owner's stated model (voice.json) for this title.

I did not choose between them. It needs root/owner to decide: (a) re-plan the title on the passage route (`split-passages`, voice.json v4), or (b) confirm `eleven_v3` for this order and align voice.json/plan, or (c) change the CLI so the manifest route carries the model (a code change in another lane).

## Per-take results

None run. All 43 takes (f01s001-t01 ... plus 3 frames) are pending; no CLI codes produced.

## Credits

- Spent: 0 (cap 19,599; order: 17,042 first pass + redo reserve).
- Account (account_get_usage, read only): tier creator, 39,011 used of 441,650, so 402,639 left; resets at unix 1798862389. This is the figure `--remaining` would take. (The shared ledger's last batch row says 413,599 remaining; it was written on 2 Dec, earlier thakurda work.)
- Order sha checked: `order-001.json` sha256 matches `order-001.sha256` (2a5518f4...).

## Held for the owner

Whole order held pending the model decision above. No take has reached 3 attempts.

## Commands run

Read-only: reads of references/make.md, earnalism-voice.md, cli/eleven/eleven_import source; `python3 -m eav.cli eleven --help`, `eleven reserve --help`, `import-take --help`; sha256sum of the order; JSON reads of the ledger, rates, order and takes plan; MCP `account_get_usage` (free). No `eleven reserve`, no `creative_create_flow`, no `creative_generate_speech`.

## Skipped or could not run
Everything after reading: reserve, issue, generation, settle, import-take. Stopped on the model conflict.

## Deviated from the brief and why
Did not generate. The brief said to stop when the CLI and docs conflict; they do on the model (`eleven_v3` required by the order route vs `eleven_v4` in voice.json). No file under R other than this report was written; git untouched.

## Risks
- Spending credits under either model creates a ledger/import record that conflicts with either the owner's voice.json or the actual generation.
- Ledger rows in the shared elevenlabs-ledger.json are not removable by me; a premature reserve would leave 43 open rows.
- Credits on the account (402,639) are enough for the order, so budget is not the blocker.
