# Runbook: making the next video (ঠাকুর্দ্দা, Bengali then English)

Status: written 4 Dec 2026 from the skill's own docs (`references/make.md`, `colab-exchange.md`, `compute-budget.md`,
`new-title-runbook.md`). **Nothing here has been run on a real title yet.** The pilot so far is the offline synthetic walk.

## What "single command" means here (read this first)

There is **no one notebook that makes a whole film**. What exists:

- **One command for the whole title: `eav make`.** Run it again after each person acts; it re-derives where it is and ends with
  exactly one `Next:` line. It never approves, spends past a cap, or publishes.
- **Colab is the free overflow, one notebook per job**, not the main engine. Compute goes to Modal first (within caps); only
  jobs Modal cannot take are queued into **one dated Codex prompt** (the Colab batch). Your whole part per Colab job: open the
  notebook, set `RUN = True`, Run all, tell Claude the CU Colab shows.

Cheapest-first order the skill already enforces: reuse (`adopt`, 0 cost) -> Modal inside its caps -> free Colab allowance.
Wan animated clips are the largest cost, so a scene gets at most 1 (`film_max_wan_shots_per_scene`); everything else is a slow
glide over a still, cut at least every 6 s.

## Money and caps (owner numbers, never changed by Claude)

| Resource | Cap | Notes |
|---|---|---|
| Modal | US$42.50 a month for all sessions; US$10 a title | only through the `modal-jobs` workflow; asks the owner above the cap |
| Colab | 100 CU a month, 60 CU a title unless raised | free allowance; ledger `production/audiovisual/allowance-ledger.json` |
| ElevenLabs | the monthly credits in `rates.json` | one narration per title serves Listen and the film; no second voice |

## Steps

1. **Quote (you).** `python3 -m eav.cli make <export.json> --root <title root> --langs bn,en`. Claude re-derives the quote for the
   real title (the old US$8.06 / US$5.51 were the synthetic fixture), shows it to you, and you record it with `make-quote --record`.
   Nothing spends before this.
2. **Confirm the creative inputs (you).** Treatment + style pack, cast, score arc: `make-confirm` (read the proposal, then record).
3. **Narration (Claude, root).** `make` writes the narration order; Claude runs `eleven reserve --order ...`, issue, generate,
   settle, import. You listen and approve the takes (G3). Bengali first.
4. **Shot plan (reviewer).** `plan-shots --approve`. Then `film-estimate --record` sets the title's figure (25% reserve).
5. **Compute (Claude, automatic).** `eav orchestrate --root <title root> --run` files Modal requests (Claude commits and pushes
   them on the integration line; the workflow runs them) and puts anything else in the day's Codex Colab prompt.
   Pull the ledger first and push it right after (one checkout at a time).
6. **Colab batch (you, only if a prompt was written).** Paste the Codex prompt as instructed in it; for each job notebook: set
   `RUN = True`, Run all, report the CU shown. Claude stages and collects (`exchange-stage`, `exchange-collect`).
   A failed or incomplete run is `close`d with its CU, never rebuilt to get past a hold.
7. **Rubric report + watch (you, G5).** `make` attaches the rubric report. Read it, watch the film against your reference videos,
   then `episodes --approve`. Waive only a blocking, waivable item, with `make-review --waive`; `label.*` items cannot be waived.
8. **Second language (English)** repeats from step 3 as its own run, with its own quote and G5. Owner, 4 Dec 2026: ঠাকুর্দ্দা is a Bengali original, so Bengali is the source and English is the derived language, labelled AI translation. Check at step 1 that `make` accepts a Bengali source with an English translation; the pilot walk only covered English as the source.
9. **Packaging and Shorts (growth engine, new, advisory).** `eav packaging`, `eav retention`, `eav season`; you pick the title and
   thumbnail. Posting is a separate step after G6 and needs your instruction.
10. **Record the figures** after the run: measured Modal US$, ElevenLabs credits, Colab CU, hours per finished minute.

## Keeping token use low

- Run `make` and read only the `Next:` line; do not re-read the state files.
- One Colab prompt per day for all jobs, not one per job.
- Reuse before generating (`adopt`); regenerate only shots whose score says `regenerate`, inside the 25% reserve.
- Do not re-run a job to get past a hold; close it.

## Not proven by this runbook

Real provider output, voice and picture quality, Bengali glyph rendering in the real film, real cost against invoices, device
acceptance, rights clearance of the real title, and whether the film matches your references. The first run answers these.
