# PROJECT_STATE (compact source of truth; resume from here)

Updated 2 Dec 2026 (owner answers recorded in section 4). Mandate: Reo Enterprise x Earnalism, INR 9,00,000/month sustainable NET profit (after tax) from 2027, as early as
realistic. Never confuse revenue, contribution, cash and net profit. No spend, post, charge or publish without the owner's word.
Resource order: Reuse > Repair > Optimize > Integrate > Extend > Build > Purchase.

## 1. Verified (read or measured this session)
- Platform live: theearnalism.com (Render, Neon, Cloudflare R2). Access is deliberately FREE (`MAISON_FREE_ACCESS`); Pass INR 99/mo,
  INR 999/yr shown struck through as planned only. Nothing charged, no film published, no podcast items. Revenue today: INR 0. Traffic and
  conversion data: none (docs/FREE_ACCESS_ROLLOUT.md, docs/evidence/release-20261125-revenue-phases-5-9.md).
- Revenue strategy exists: `docs/superpowers/specs/2026-11-24-earnalism-revenue-strategy-design.md` (S1 content flywheel, S2 bilingual Pass,
  S3 classroom licences) with a Monte Carlo (`2026-11-24-revenue-model.py`), phases 5-9 built and released (ledger, institution invoices,
  sponsor tracks, translation field, podcast feeds). Year-1 P50 all three: INR 12.9 L TOTAL FOR THE YEAR (P10 8.7, P90 19.2). S2 year-2
  run-rate P50 INR 45 L/yr (P90 98). All inputs are assumptions; the model says it is replaced by real data within about 90 days.
- Content engine: `earnalism-audiovisual` (stage CLI + `orchestrate`, ElevenLabs narration, FLUX stills, Wan clips, ACE-Step score, episodic
  films in build, `eav make` design approved: docs/superpowers/specs/2026-12-02-eav-make-design.md). Compute: Colab 100 CU/month, Modal
  US$42.50/month, ElevenLabs Creator 441,650 credits/month. First film (ঠাকুর্দ্দা) not yet produced.
- Callable here: ElevenLabs (speech, image, video, transcription), Canva, Figma, Adobe, Hugging Face, Neon, Render and Cloudflare via API.
  NOT connectable this session (proxy 403): ai-video-editor, runway, animatedwebs, hyperfx. Remotion, kling, luma, veo-3, social-media and
  small-business skills are procedural guidance, not callable video engines.

## 2. The gap (computed: `python3 docs/revenue/target_math.py`, output `docs/revenue/REVENUE_MODEL.csv`)
INR 9 L/month NET after tax needs about INR 12.6 L/month contribution at 25% tax (INR 9.6 L at 0%; entity type unknown).
At INR 72 contribution per paying member (INR 99/999 plan mix, 18% GST, fees, refunds, infra; assumptions, low-medium confidence):
13,300 to 19,300 paying members. At 2-3% free-to-paid that is 440,000 to 930,000 monthly active users. LTV about INR 900; payback-safe CAC under INR 430.
Verdict: NOT supported by current evidence for 2027 on the INR 99 B2C Pass alone. The year-1 model total (INR 12.9 L for the year) is about
1/9 of ONE month of the target. It becomes plausible only if ARPU rises (higher tiers, diaspora USD, B2B/CSR, licensing) AND audience compounds.
Highest-leverage hypotheses (all unvalidated): (a) the approved US/UK tier (US$3.99) needs about 5,000 members after the advisory's tax, not 19,300 (ARPU about 4x);
(b) one catalogue licence deal (Storytel/Kuku/Pocket FM) is unmodelled upside; (c) classroom/CSR seats at INR 200/yr need about 90,000 seats.

## 3. Critical path (fastest credible)
1. Produce and publish the first cleared film (Bengali then English) and 2-4 Shorts per title (audiovisual lane; owner gates). Gate: views at day 30.
2. Measure: film views, click-through to title page, free-to-paid intent. Keep Pass free until the 90-day gate; do not tune pages before traffic.
3. In parallel, zero-cost validation: classroom pilot (free), one licensing conversation, diaspora-tier willingness test (needs owner decision).
4. Scale only the stream whose measured contribution per rupee is best; stop streams that miss their gate. Reforecast monthly from real data.
Go/no-go: published film under 2,000 views/month after 3 months, or Pass conversion under 1% of MAU, invalidates the base case.

## 4. Owner decisions (2 Dec 2026) and what they mean
- **Tax basis:** proprietorship; the accountant's advisory (2 Dec 2026, see docs/revenue/ACCOUNTANT_ANSWERS.md) computes new-regime tax of INR 52.6 L a year at the pre-tax profit needed, effective 32.8%. The target needs about 19,300 India members (INR 99/999 plan) or about 5,000 US/UK members
  (US$3.99, already approved 28 Nov, Paddle merchant of record; INR 279 contribution each), or a mix. Model now uses the progressive new-regime tax (target_math.py).
- **Paid Pass "sooner":** recorded as the owner's intent to end free access earlier than the 90-day data gate. Nothing is switched on or charged by this
  record. The existing path (docs/OWNER_TASKS.md): end free access (G0.5), Razorpay test mode and a sandbox payment, then LIVE only with merchant approval
  and the owner's explicit live sign-off; US/UK via Paddle, test-only until the owner says real charging starts. Open facts before live: GST registration
  status for charging 18% GST (accountant), live merchant approvals, refund and cancellation pages. Risk to watch: conversion near zero with 2 titles and no audience.
- **Diaspora tier:** reuse the approved US/UK Paddle prices (US$3.99/mo, US$39/yr; GBP 3.49/34); validation only, nothing charged until the owner says.
- **Marketing skills:** run none that spend money; hook-writer and lead-magnets only on the first film's assets; ad-manager only with spend authority.

## 4b. Owner decisions, later on 2 Dec 2026
- **Free access ENDED** (instruction: "End free access with two titles and no audience"). `MAISON_FREE_ACCESS=false` set on Render, deploy dep-dc8178nlk1mc73862cvg. All 16 live titles keep free reading (intrinsic policy); Pass has 0 offers so nothing is purchasable; side-by-side bn/en reading is now a Pass feature (by design), so it is off for everyone until the Pass is on sale.
- **Reo Enterprise: proprietorship, not GST registered.** No GST shown or charged below the registration threshold; plan registration before it is crossed (accountant to confirm).
- Matrices written: `docs/revenue/SKILL_CAPABILITY_MATRIX.md`, `docs/revenue/CONTENT_MULTIPLICATION_MATRIX.md`. Baseline strategy PROPOSED for approval: `docs/revenue/REVENUE_STRATEGY.md`; plan: `docs/revenue/EXECUTION_ROADMAP.md`.

- **Price ladder APPROVED by the owner (2 Dec 2026):** founding INR 99/999 and US$3.99/39 locked; Standard INR 149/1,499 and US$5.99/59 at 30+ titles; Plus INR 199/1,999 and US$7.99/79 at 50+ titles with tracks and certificates. Target mix: 3,000 India @199 + 2,000 US/UK @5.99 = 5,000 paying members (about 170,000 MAU at 3%). Elasticity unknown, measure by cohorts. See REVENUE_STRATEGY.md 2b.

- **Accountant's advisory received (2 Dec 2026):** summarised in docs/revenue/ACCOUNTANT_ANSWERS.md (source is not a practising CA; conditional on a written CA opinion on 5 matters). Key: GST threshold INR 20 L; no GST may be shown while unregistered; voluntary registration advised before launch; new regime tax; company only above about INR 53-54 L retained profit; Paddle acceptance is a gating risk; checkout must capture billing state and country.

- **Founding Pass offers created (2 Dec 2026, draft only):** founding-pass-month INR 99 and founding-pass-year INR 999 in production, test_only, unapproved, inactive, via `manage.py ensure_pass_offers founding --actor-id N` (PR #98). Not purchasable. US/GB offers need Paddle sandbox price ids (owner). Standard/Plus codes are created when their stage gates are met.

## 5. Done this session
Fixes live: Google sign-in link (#95), dark-theme home (#96), Explore cards and gold Read button (#97). `eav make` design approved. ঠाকুর्দ्दा
narration waits on the lane's tooling and ElevenLabs availability. Cost ledger: no new spend this session (ElevenLabs/Modal/Colab ledgers
stay in production/audiovisual/*ledger*.json; this mandate adds none).

## 6. Next actions
(1) Owner approves or edits the baseline in REVENUE_STRATEGY.md. (2) ঠাকুর্দ্দা narration finish (roadmap #2). (3) Continue `eav make` P1 plan via the lane.

## 7. Static release rule (3 Dec 2026, after a site-wide JS outage)
Production served `shell-X5W4ATGK.js`, `auth-WISHIZPF.js` and every other island from R2 release 5b7c8d45…, which held differently named files, so
every island (Welcome-back band, sign-in help, reader, player, etc.) 404ed and stayed on its server placeholder. Cause: those releases were built in a
worktree whose `node_modules` was a symlink; esbuild's content hashes then differ from the Docker image's (`npm ci` in a plain checkout).
Rule: build the release ONLY in a clean checkout (`git archive origin/main`, real `npm ci`, `npm run build`, `manage.py prepare_public_assets`),
upload it with `python3 -I operations/upload_static_release.py .local/public-assets https://assets-maison.theearnalism.com` (which also checks
every file on the public host), set `STATIC_RELEASE_ID`, deploy, then load a page in a browser and require zero 404s. Never build releases from a symlinked
`node_modules`. Fixed live: release 2d244e3c…, deploy dep-dc8fjqfavr4c73bjpn1g; verified `/en/sign-in/` loads shell and auth with no 404s.

## 8. Open items (24 Dec 2026)
Books held below a critic score of 100, so no translation or correction of them is published and the live editions are unchanged.
Reviews are under `docs/evidence/original-reviews/<title>/`.
- শাস্তি (99): one mark in ¶27 cannot be read from the scan; a better scan or another copy of the edition would settle it.
- ক্ষুধিত পাষাণ (96) and নিশীথে (86): two and seven section breaks are lost, and a section break cannot be represented yet.
- বিচারক (89 as published): the live edition is a legacy publication with audio of the old text, so it cannot be revised.
  The corrected text is `proposed-source.json`.
- The Selfish Giant (97): two differences from the 1888 print; the original is to be corrected later.

Other open items:
- Some back covers do not match their stories: apad-en, didi-en, thakurda-en, and the Bengali সমাপ্তি and প্রতিহিংসা. A redraw was offered at no cost.
- Some audio and film sources under `production/audiovisual/` still hold text from before the corrections.
- ঠাকুর্দ্দা has no narration since its corrected text was published. A new recording costs money (owner's decision).
  The old recording is kept (retired revision). To put it back, with the old uncorrected text, stage and publish with
  `attach_audiovisual_audio` from revision bde56df5 (tested); cloning the retired revision and publishing it does not work.
- Not checked on a real device: the reader's book view in Safari on an iPhone or a Mac, and the wider Android and iOS acceptance.
- `reader-journeys (firefox)` timed out once waiting for `networkidle` (PR 169); it passed on a re-run and the cause is unknown.
- `main` requires the five checks, for admins too. It does not require a branch to be up to date before merging.
- A Render one-off job's `startCommand` is not run through a shell: quotes in it are passed as text, and the job can exit 0 having done nothing.
