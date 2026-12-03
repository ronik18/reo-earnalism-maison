# Scalable content pipeline and data-first app behaviour: design

Status: **proposal, decided by Claude acting as the owner at the owner's request (3 Dec 2026). Not approved; nothing is built.**
Nothing here ends free access, publishes a title, spends money or changes the approved architecture. Every spending item still needs the owner's authority (AGENTS.md).

## 1. Intent

1. Make the autonomous content pipeline (source, narration, cover, film, bundle, review, publish) run at volume with **cost per title that falls or stays flat as volume grows**, inside the standing caps (Modal US$42.50/month shared, US$6 per title, US$7 for three long titles; ElevenLabs monthly credits only, no overage).
2. Decide app and website behaviour from **evidence, not guesses**, while keeping the revenue plan intact (Read free, Play-story audio as the Pass, film free for now).

## 2. What is true today (verified in the repository)

- **There are no real user statistics.** Production has no customers, free access is on, and the funnel plan `2026-11-29-first-party-funnel-analytics.md` is written but `FunnelDailyCount` is not in the code. Only UTM attribution and the `funnel_report` command exist (deployed 24 Nov). Any behaviour decision made now rests on market figures and planning assumptions, never on our own users.
- **Revenue model inputs are assumptions:** Pass INR 99/month or INR 999/year (about INR 83/month), conversion 1-6% of monthly actives (mode 2.5%), monthly churn 5-15% (mode 9%). No conversion or willingness-to-pay data exists (`FREE_ACCESS_ROLLOUT.md`).
- **Cost drivers measured by the pipeline:** ElevenLabs narration: 363,000 credits a month; বিচারক took 14,956 credits for 21 minutes, so a month holds about 24 narrations of that size (about 510 minutes). Film route C (cinematic stills and Wan clips) costs about US$5-11 per film on Modal. So **film, not narration, is the volume limit**: US$42.50 at about US$8 a film is 5 films a month.
- **Approved already (do not reopen):** one Play story button with Film | Audio only, film free for now, audio is the Pass; Razorpay for India; Paddle for US and GB (sandbox only); ElevenLabs voices; episodic films; six regions; adults only; threshold G0.5 (10,000 monthly title-page visits) before paid Pass.

## 3. Approaches considered

| | Approach | Why not / why |
|---|---|---|
| A | Film every title as fast as the cap allows | Spends the only scarce budget on titles with no demand signal; 5 films a month. Rejected. |
| B | Audio-first for every cleared title, film only for titles that earn it (**chosen**) | Audio is almost free at the margin; the film budget goes where measured demand is. Scales cost per title down. |
| C | Raise the Modal cap and brute-force volume | Needs the Modal plan change and cash before any revenue. Only as a revenue-linked valve (section 4). |

For behaviour: (1) decide pricing and app work now from market research (rejected: no own data, high regret), (2) **measure first with pre-agreed thresholds, then switch on the Pass and apps (chosen)**, (3) build native apps now (rejected: cost and review burden before traction; the installable web app gives most of the reach).

## 4. Decisions: workstream A, pipeline

| # | Decision | Cost per title | Why |
|---|---|---|---|
| A1 | **Tier 1, every cleared title:** text, bilingual edition, cover, ElevenLabs audio. No film. | Modal about US$0; about 15,000 ElevenLabs credits (4% of a month) | Gets the whole catalogue live and Playable. About 24 such titles a month fit the credits. |
| A2 | **Tier 2, titles that pass the demand gate:** episodic film (route C). Gate: at least 100 title visits and a preview-finish rate at or above the catalogue median over 14 days, or an owner pick. | US$6-7 (cap) | Spends film budget where people already read and listen. |
| A3 | **Month plan at 20 new titles:** 20 Tier 1 plus up to 4 Tier 2. | about US$24-28 Modal of the US$42.50 cap; narration inside credits | Stays under every cap with headroom for remakes (25% reserve per title, already approved). |
| A4 | **Revenue-linked valve:** the film budget may exceed US$42.50 only when it is at most 25% of the previous month's net Pass revenue, and only after the owner raises Modal's workspace limit. | n/a | Cost scales with revenue, not ahead of it. |
| A5 | **Autonomy:** `eav orchestrate` runs Tier 1 and Tier 2 end to end up to the human gates (clearance, voice, music, film review, publish), and a per-title and per-month cost governor stops runs before the cap. | 0 | Already designed (autonomy upgrade); finish and run it on the queue. |
| A6 | **Queue order:** Tier 1 for all remaining cleared Bengali classics first; Aesop volumes after; films by demand gate. | n/a | Catalogue breadth is the acquisition surface; films are the retention and revenue surface. |

Time: 3-4 working days to wire the queue, gate and cost governor and run the first Tier 1 batch; Tier 2 films follow the gate.

## 5. Decisions: workstream B, behaviour

| # | Decision | Why |
|---|---|---|
| B1 | **Switch on first-party measurement now** (finish the funnel-counter plan; privacy wording A; no cookies, no third parties). Metrics fixed in advance: title visit to preview start, preview finish, sign-up, chapter finished, Film or Audio chosen, return at day 7 and day 28. | Today we have no data. This is the cheapest, highest-value step and unblocks every later decision. |
| B2 | **Free access stays on for at least 30 days of measurement.** Read is free forever (acquisition, rights-safe); film free for now; audio is the Pass. | Keeps the approved revenue design; no price is tested before there are users. |
| B3 | **Pass switch-on rule (replaces guessing):** end free access for audio only when **both** hold: at least 10,000 monthly title-page visits (G0.5, approved) **and** at least 1,500 verified members with day-28 return at or above 20% among members who finished a chapter. First price: INR 99/month or INR 999/year; US and GB via Paddle at US$3.99 or GBP 3.49. | Traffic alone can be bots or one viral post; retention shows habit. The 1,500 and 20% are my assumptions, labelled, to be replaced by the observed numbers after 30 days. |
| B4 | **Web first, installable web app now (US$0, days).** Finish the web manifest and install prompts. | India is overwhelmingly Android (about 95% share, approximate); installable web reaches it today. |
| B5 | **Android app trigger:** at least 500 weekly active members and at least 30% of sessions on phones. Build Capacitor shell with RevenueCat; Play fee US$25 once; 15% platform fee. **iOS trigger:** at least 50 paying US or GB members, or an Apple-only partner request; US$99 a year; 15% under the small-business programme. | Avoids store fees and review work before traction; one shell serves both stores. |
| B6 | **Default behaviour on the site:** Play story shows Film or Audio only by connection and device (already approved); preview first, sign-in after the free chapter; episode autoplay. No change until B1 data says otherwise. | Keeps the approved design stable while measuring. |

Time: B1 and B4 together about 2-3 working days. B5 only after its trigger.

## 6. Cost, tokens and time budget

| Item | Cash | Agent tokens (estimate) | Time |
|---|---|---|---|
| A: queue, demand gate, cost governor, first Tier 1 batch | Modal within US$42.50 cap; ElevenLabs within monthly credits | 1.0-1.5M build plus 0.7M reviews | 3-4 days |
| B1 and B4: funnel counters, decision report, web manifest | US$0 | 0.8-1.2M plus 0.5M reviews | 2-3 days |
| B5 Android (after trigger) | US$25 once; RevenueCat free to about US$2,500 a month | 0.6-0.9M | about 1 week |
| B5 iOS (after trigger) | US$99 a year | 0.4-0.6M | about 1 week |
| **Total now (A plus B1, B4)** | **no new spend** | **about 3-4M** | **about 1 week, parallel** |

Token figures are estimates from this session's measured agent usage (130-295k per implementer task, 130-200k per reviewer). ElevenLabs plan price is not recorded in the repository, so the monthly cash for narration is unknown here and must be confirmed by the owner.

## 7. Goals, non-goals, anti-goals

- **Goals:** cost per title flat or falling; every decision tied to a metric; revenue plan unchanged.
- **Non-goals:** no pricing change, no payments, no store accounts, no new vendors, no ad trackers in this design.
- **Anti-goals:** spending the film budget on titles nobody opens; ending free access on traffic alone; treating market figures as our users' behaviour; any child data; any title published outside the six-region clearance.

## 8. Risks and kill criteria

- If after 30 days fewer than 1,000 monthly title visits: stop adding titles, fix acquisition (YouTube and Shorts with UTM links) before any new spend.
- If Tier 2 films show no lift in return rate versus audio-only titles after 3 films: stop films, keep audio-first.
- If Modal spend reaches 80% of the month cap before the 20th: the cost governor pauses Tier 2.

## 9. Left to the builder

Exact gate queries, the cost governor's reporting format, wording of the privacy notice (owner decision A or B in the analytics spec), and the web manifest assets (icons already approved). The analytics decisions in section 11 of the funnel spec still need owner approval before Tasks 1, 3 and 10 merge.
