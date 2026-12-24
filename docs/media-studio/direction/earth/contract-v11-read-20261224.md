# Earth contract v11 draft: independent read before the freeze (24 December 2026)

Reader did not write or edit the draft. No paid or metered call. Not acceptance of any film, clearance or permission to publish.

## 1. Diff against frozen v10: PASS
- Changed: R-G1 `text` and `threshold`; `version`; one appended note; `supersedes`; `frozen` removed. Nothing else: pass mark,
  floors, gates, budget, scenes, scorecard, rejection criteria and every other requirement are identical.
- `supersedes.sha256` equals v10's frozen hash and v10 checks unchanged. `validate_contract`: no problem; `freeze_holds`: none.
- `validate_supersession` lists R-G1 only, so the freeze needs the owner's quoted words (section CG).

## 2. R-G1 wording: one change needed
- The approval is matched: next registered master as v1; `iterations_max` 3 counts versions after v1 (`_budget_reasons`:
  v4 passes, v5 is over). Immutability, sha256, adversarial review with timestamps and revalidation are kept.
- "Every complete master built before it ... is not a version" follows from "next registered ... master" and "further".
- **One check is lost.** v10 says "registered before any correction". The draft says "before any edit to it". v1 is an
  immutable file, so nothing edits it; a correction to its sources or cut before registration would pass.
- Not enforced by the tool (unchanged): "no-cost". Spend caps still have headroom, so compare each version's spend with v1's.

## 3. History and spend
- Ten master hashes: all match the media manifests in git history and no other complete private master appears there.
  Nine sizes match current records; the first V15 output's size is only in an overwritten manifest (commit 603ad34c),
  and its decision row reports 4 decode errors. No `prove/versions.json` exists in any commit, so v7 was never registered.
- I did not list the private store. The file was written at 14:48 UTC but says it was listed "at about 15:00 UTC".
- hosted_credits 8890: correct (3759 first + 4790 additional + 187 audition + 154 control).
- colab_cu 0.6: correct (one settled job; the one-frame reservation released). modal_usd 0: correct.
- iterations 0 at v1: correct.
- **wall_hours 0.3: wrong as a cumulative figure.** `media/moving-mv1-run1/mv-1.timing.jsonl` records 50,759 s (14.1 h) for
  358 frames; the MV-2 reference timing adds 0.47 h. So at least 14.9 h is on record. The second host's 668 frames
  (MV-3 430, MV-2 238) at the reported 62 to 75 s a frame add about 12 to 14 h more, an estimate. Still under the cap of 96.
- **Left out:** Gemini review spend for this title. The shared provider ledger has 153 `gr.es-` reservations, US$1.56
  counted. No budget field holds it, but it is cumulative spend. No RunPod row for this title was found.

## 4. Notes in the draft
Nothing false in the v11 note. "Cumulative spend ... is not reset" holds only if v1 is registered with the corrected figures.
The prior-masters list must gain any further complete master built before the baseline.

## Outside this read, but it bears on the release
R-F1 and X-C7 still require Gemini checks. A new master needs either evidence allowed to carry over or a paid call, which the
instructions passed with sections CF and CG do not allow.

## Verdict: DO NOT FREEZE
In `make_contract_v11.py`, in `req['threshold']`, replace

> "v1 registered by sha256, with the title's cumulative spend, before any edit to it;"

with

> "v1 registered by sha256, with the title's cumulative spend, before any correction or edit made after it was built;"

Then rebuild with `--write`. With that one change the draft is fit to FREEZE (re-diff: R-G1 only).

Before registering v1, correct `prior-masters-20261224.md`:

- wall_hours row: `29 | 96 | 14.9 h timed (GPU job, narration, MV-1 and MV-2 reference frames) plus about 14 h estimated for
  the second host's 668 frames; other local rendering was never timed`
- add under the table: `Outside the budget fields: Gemini review, 153 reservations, US$1.56 counted in the provider ledger.`
- replace "at about 15:00 UTC" with the time the listing was actually made.
