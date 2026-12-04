# The make pilot (P6): one dry walk, who acts and where

The pilot is a test, not a feature. `tests/test_make_pilot.py` walks one synthetic title (a short text written for the
test and dedicated to the public domain; `fixture: synthetic` in its export) from its source to the staged bundle that
waits on the owner's G6, in English (the source) and Bengali (`translations[bn]`, the derived language labelled AI
translation). It runs offline in the dry-run harness of [make.md](make.md): no provider call, no spend, nothing staged or
published, and the real rates, ledgers, roster and contracts are byte-identical after it. It adds no `eav` code.

It certifies the order of the waits and who acts on each. It does not certify providers, quality, rights or cost.

## The two legs and why

- **Leg B** (`mx`): the Maison export carrying `translations[bn]`, from the first `make` run to the owner's G6. G1 is
  the export's own clearance. Every owner wait is re-run once with nobody acting, and must not move.
- **Leg A** (`text`): the same title as the owner's text file (`--text`), from G1 to the first confirm. A text source
  carries no translation, so it cannot reach a derived bn language (open question 1 for root); leg A shows the text
  front door's G1 only.
- **Words variant** (`asr`): leg B's title with an `asr` rate, to the words cell's wait (who would act; no `asr` rate
  exists).

## Running it

From the skill's `software` folder:

- `python -m pytest -q tests/test_make_pilot.py` walks the legs once per module and compares the pilot golden (the
  `golden.json` of the pilot's fixture folder under `tests/fixtures/make/`) and the report byte for byte.
- `EAV_UPDATE_GOLDENS=1 python -m pytest -q tests/test_make_pilot.py` rewrites only those two; it is refused under
  `CI`. Read the new report against the plan's expected human-in-the-middle set before keeping it; a surprising row is
  a finding for root, never edited away.
- The golden's `figures` (credits, the measured Modal figure, the films' seconds) depend on the generated media and are
  compared only on the toolchain that recorded them (the golden's top-level `toolchain`); the report carries none of
  them. The quote and episode-score figures the waits print are measured too: on another numpy/ffmpeg build they are
  masked and only the structure, every other figure and the walk's determinism are compared.

The module takes about 115 seconds on two workers (pytest-xdist `-n 2`).

## Reading the report

The report is [pilot/pilot-report.md](pilot/pilot-report.md), generated from the walk. Each row of the walk has one
class:

- **designed gate**: the owner's G1, the three confirms, G2, G3 and G5 per language, G6; the reviewer's G4 per scene and
  language.
- **hand-off to root / compute**: root's ElevenLabs orders and adherence reviews; compute through the modal-jobs
  workflow.
- **human in the middle**: a step someone must take that no gate names (the operator's paper edits, specs, imports,
  episode plan and bundle, the spoken closing, the owner's stills pick); the table names what the tooling lacks.
- **setup**: a file a person places before the first run (frames, caps, rates, roster).
- **re-run**: a row where `make` stopped after a hand-over nobody waits on.

It also lists the hidden acts (a person's file written inside another person's act), the human touches per leg,
which touches could be automated (safe, safe only as a proposal, safe only if checked, keep human), the stub stand-ins
and what the real command does instead, and the findings of the dry run with their status.

## What the pilot cannot prove

Real ElevenLabs, Modal, Colab and ASR output, voice and picture quality, real device and player acceptance, rights and
clearance of a real title, cost against a real invoice, and the derived-language film bundle (R10). The report lists
them verbatim. Real-provider pilots are separate and need the owner's spend approval.
