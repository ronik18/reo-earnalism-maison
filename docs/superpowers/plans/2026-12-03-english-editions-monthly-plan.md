# English editions for every Bengali title: monthly plan

Drafted 3 December 2026. Status: **draft for the owner's decision**. Nothing here is approved, published or spent.

## Why

The approved design (revenue phases 5-9, step 5.3 and decision D4) says each Bengali title gets an English edition labelled "AI translation". Today 1 of 14 live Bengali titles has one (ক্ষুধিত পাষাণ / The Hungry Stone, approved 26 Nov). 13 Bengali sources have an intake packet and no English packet.

## Rules this plan keeps (unchanged)

- Each English edition is its own exact edition: owner approval of its clearance and the edition on the Monday page, valid across all six active regions (IN, US, GB, SG, PH, TH). Standing permission never clears a new edition.
- Label "AI translation" on the edition and in its metadata; "Translated with AI, edited by {name}" only when a named human editor revised it. The Bengali original is never altered.
- Licensing titles take the editor path (AI draft plus a credited human editor); the rest stay AI-only. Which titles are licensing candidates is the owner's decision (open question 1).
- Adults only, no child data; no spend beyond the approved caps (Modal US$42.50 a month, US$6 per title; ElevenLabs inside the plan's monthly credits, no overage).

## What each English edition needs (the pipeline already exists)

| Step | Who/what | Cost | Gate |
|---|---|---|---|
| 1. Translation, 1:1 by paragraph and kind | Claude in-session, `manage.py intake_translation <slug>-en --from <slug> --method ai` | none (no API call) | automatic checks below |
| 2. Cover, matching the existing English-title covers | designed per the owner's 25 Nov instruction | ElevenLabs credits (to measure on the pilot) | owner sees it on the Monday page |
| 3. Clearance draft and edition queued | written by the command, `DRAFT_PENDING_OWNER_APPROVAL` | none | **owner approval, Monday page** |
| 4. Publish with the browser report | existing publish step and gate | none | browser report passes |
| 5. English audio | ElevenLabs via `eleven reserve` | about 1 credit per character | stays inside monthly credits; owner approves the voice |

Automatic checks on every packet: paragraph count and kinds equal the Bengali source; no untranslated Bengali left in the English text; recurring names spelled the same throughout; the command's tests pass; the Bengali packet unchanged. The side-by-side reader toggle only appears when the two structures match, so the 1:1 rule is also what keeps that feature working.

## Batches (smallest first, so each month's first publish arrives early)

Sizes are Bengali source characters. English narration is estimated at the same number of credits, plus or minus 20%; the ledger measures the real figure on the first title.

| Month | Titles | Source chars | Narration credits (est.) |
|---|---|---|---|
| **Dec 2026** | বিচারক (pilot), ঠাকুর্দ্দা, শাস্তি, দিদি, আপদ | 101,393 | about 101,000 (23% of 441,650) |
| **Jan 2027** | মানভঞ্জন, মধ্যবর্ত্তিনী, নিশীথে, প্রায়শ্চিত্ত | 100,621 | about 101,000 |
| **Feb 2027** | প্রতিহিংসা, অতিথি, সমাপ্তি, মেঘ ও রৌদ্র | 160,934 | about 161,000 |
| Total | 13 titles | 362,948 | about 363,000 (82% of one month) |

Text editions are free and can be queued all at once. Audio is the constraint: Bengali narration of new titles uses the same credits, so English narration takes at most about a third of any month (about 150,000 credits). The three batches fit that. If a month's Bengali queue is heavy, the English audio for that batch slips a month; the text editions do not.

Order: batch 1 is the shortest titles, which proves the pipeline fastest. This plan covers text, cover and audio (Tier 1). An English film is Tier 2 and only follows the demand gate (100 visits and a median preview-finish rate over 14 days, or your pick); it is not planned here, and I have not checked which titles already have a Bengali film.

## Monthly rhythm

1. Week 1: translate the month's batch (Claude, in parallel by title); packets and clearance drafts land on the Monday page.
2. Weeks 1-2: covers; you approve clearance, cover and edition per title on Monday.
3. Weeks 2-3: publish approved titles; browser report each; English audio inside the credit share.
4. Week 4: check what the funnel counters show for the English editions and re-order the next batch by demand.

## Cards and pages

Library, search, collection and home cards now say "AI translation" on a translated edition and "Also in English" on an original whose translation is live and available in the visitor's country. Title pages already link each edition to the other, and the reader already offers the side-by-side toggle. No card change is needed per title.

## Risks

- AI literary translation of Tagore-era prose can miss register or idiom. Mitigation: label, 1:1 structure so any paragraph can be compared side by side, and a short list of ambiguous paragraphs flagged per title for your spot check.
- Copyright in an AI-only translation is uncertain in some jurisdictions. That is why the design routes licensing titles through a credited human editor and keeps AI-only titles out of licence deals. This is planning context, not legal advice.
- Narration credits compete with new Bengali titles; the ledger stops a run that would exceed the allowance.

## Open questions for the owner

1. Which titles are licensing candidates (editor path, named editor)?
2. Approve this three-month order, or name the titles you want first?
3. Cover design for English editions: keep the existing instruction (design them like the present covers), or approve a different approach?
4. English narration voice: reuse the Hungry Stone voice, or choose another?

## Pilot and December batch: result

All five December packets are built, structurally checked and committed as drafts: বিচারক, ঠাকুর্দ্দা, শাস্তি, দিদি, আপদ. The pilot found one pipeline gap (the command could not find a clearance listed inside a combined record) and it is fixed and tested. See [ENGLISH_EDITIONS_STATUS.md](../../ENGLISH_EDITIONS_STATUS.md) for titles, paragraph counts and the paragraphs a human should read first.
