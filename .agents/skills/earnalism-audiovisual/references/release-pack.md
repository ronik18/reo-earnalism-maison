# Release pack: what every film ships with (owner question, 23 December 2026)

Every film, on every line (Earth, stories, any later one), is prepared **with** its release pack. The pack is drafted by
default, without being asked. Publishing stays with the owner until the standing authorisation of 16 December exists.

## Contents

| Item | Count | Rules |
|---|---|---|
| Full film | 1 | emblem watermark, end sequence, captions, chapters |
| Shorts (9:16, native cuts, never a letterboxed film) | 2 | a different scene each, own hook; emblem watermark; end sequence; on-screen text never under the mark |
| Instagram Reels | the same 2 cuts | own caption and cover; no extra production |
| Film thumbnail | 3 options | one subject, at most 4 words, legible at 168 px, shows something that is in the film |
| Vertical cover | 1 per Short and Reel | same rules |
| Metadata file | 1 per asset and platform | below |

Count and timing of Shorts follow `distribution-strategy.md` section 3.

## Metadata: research, then write (method: social-seo; X: x-growth)

1. **Demand, never invented.** Collect what people type: YouTube and Instagram autocomplete, comments, and keyword
   research on a connected tool (vidIQ uses plan credits: read the balance first). Record the terms, source and date in
   `demand.json`. No record, say `demand: not researched`; never write a volume nobody measured.
2. **One search intent per asset.** The same phrase is spoken in the opening, shown on screen and written in the title.
3. **Title:** 3 options, phrase early, then the hook; true to the film; a hypothesis reads as one ("What would happen
   if..."). Score them if a scorer is available; a score is advice, not evidence.
4. **Description:** the first two lines carry the phrase and the reason to watch; then 200 to 300 words, chapters,
   credits, the AI disclosure. No website link while `contracts/public-site.json` says the site is hidden.
5. **Hashtags:** 3 to 5 on YouTube and Instagram (subject, niche, one series tag); 1 or 2 on X. No unrelated trending
   tags, no stuffing.
6. **X (drafts only):** the clip uploaded natively, the link in the first reply, replies written and posted by a person.
   X is not one of the designated publication accounts, and no paid tier is bought.
7. Never "made for kids" (owner rule).
8. **Disclose only what is required** (owner, 24 December 2026: "Only maintain the legal and compliance requirement -
   nothing extra disclosure is needed."; `AGENTS.md`). No label, disclaimer or AI note on screen or in a description
   unless the law, the platform's policy or a licence requires it. Unchanged: required credits and attributions, rights
   and provenance records, the platform's own synthetic-content declaration answered truthfully at upload, captions a
   frozen contract or an earlier owner approval requires for a named picture, and nothing made or generated is ever
   presented as a real photograph, record or event. When it is unclear whether something is required, keep it until the
   rule's own text has been checked.
9. **YouTube's copyright check on a Private upload, every film and Short** (owner, 25 December 2026: "Accepted, note it
   permanently."). Upload Private, wait for YouTube's Checks and read them before anything goes Public. Replace or remove
   whatever is claimed, then upload and check again. No file review or licence record stands in for this check, and no
   publish verdict says it has run until someone has read it. The upload is made by the owner, or by a publisher the
   owner has named for that film; the skill itself does not upload.

## Measurement, per asset

Read at 48 hours, 7 days and 28 days from YouTube Studio or Instagram exports, or a connected read-only account. Never
estimate a figure.

| Asset | Read |
|---|---|
| Film | impressions, click-through, 30-second retention, average % viewed, traffic sources, search terms, subscribers per 1,000 views, revenue per 1,000 views once monetised |
| Short, Reel | viewed against swiped away, average % viewed, shares and saves, subscribers gained, clicks to the film |

Decisions, one change at a time, each logged with `decide.py`; under 10 videos every difference is noise:

- low click-through, good retention: change the thumbnail or title (use YouTube's own test where offered);
- good click-through, early drop: the packaging promises what the opening does not give; fix the next film's first 30 s;
- Short viewed under 70%: change its hook;
- the rules of `distribution-strategy.md` section 6 decide story type, length and cadence.

## Who does what

Autonomous: research, drafting, scoring, checking, reading exports, recommending, and picking titles and thumbnails.
The skill picks (owner, 23 December 2026: "Let the skill pick"): an option that passes the packaging checks, is true to the
film and puts the search phrase first; the owner may override any pick at any time. `eav packaging-pick --delegated
--reason` records the film's pick where `eav packaging` made the options; elsewhere it goes in the title's
`decisions.jsonl` with its reason. A pick is not acceptance of the finished thumbnail, which is still independently
reviewed. No paid scorer while spending is zero. The owner's: publishing and its timing, connecting accounts, any spend.
No bought, traded or coordinated engagement, ever.

## What is automated today

| Part | State |
|---|---|
| Title and thumbnail drafts (`eav packaging`), retention plan, weekly CSV report (`eav analytics`), descriptions and chapters (`eav social`), trailer, reel and thumbnail drafts (`eav promo`) | exist, built for the **book** film route; `make` does not run the growth commands |
| The pack for Earth-line films | by hand from these rules |
| The pack completeness check (`eav release-pack init` and `check`, any film line, `make/release-pack/<film>/pack.json`) | exists; run by hand; a pass is completeness only, not a review or a permission to publish |
| Demand research, hashtag choice, per-Short and per-Reel reading | **not built** |

No rule here promises views or income; the revenue goal is a target that the measurements above are read against.
