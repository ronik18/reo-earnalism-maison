# Scalable content pipeline and data-first app behaviour: design

Status: **approved by the owner and implemented on branch claude/beautiful-brown-f1d8lp (3 Dec 2026).** Shipped: ElevenLabs allowance from rates.json, first-party daily funnel counters with the staff report, the `demand_gate` and `pass_readiness` reports, `eav plan-month`, the member-only Pass-interest question and the installable web app. Still owner-gated: serial release, YouTube posting and any Pass price change. Free access is unchanged. Sections 10 and 11 supersede any conflicting figure above.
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
| B4 | **Web first, installable web app now (US$0, days).** Finish the web manifest and install prompts. | India is overwhelmingly Android (about 92-94% of mobile OS share, StatCounter 2026); installable web reaches it today. |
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

## 10. Revision 2: checked against public data (3 Dec 2026)

Method: web search of public pages plus a read-only call to the live ElevenLabs account. Secondary or blog sources are marked *directional*. Dollar-rupee conversions use about Rs 88 per US$ (my assumption, not fetched).

### 10.1 What changed

| Item in revision 1 | Public or live data | Change |
|---|---|---|
| India Android about 95% | StatCounter 2026: Android 92-94%, iOS 6-7.5% | Use 93%. Web-first and Android-first still hold for India. |
| ElevenLabs 363,000 credits a month (repo) | **Live account: Creator, limit 441,650, used 31,718, annual billing, overage Rs 0, resets about 2 Jan 2027.** Public Creator tiers list about 100-121k credits, so the repo figure and the public list are both stale or differ. | Capacity is about 29 narrations of বিচারক size a month, not 24 (v3 is about 1 credit per character, matching 14,956 credits for 21 minutes). Plan price is not shown by the API; owner to confirm. |
| Audio marginal cost about US$0 | Audio is a fixed plan cost, not free | Cost per audio title is plan price divided by titles narrated; it falls only while the allowance is used. Idle credits are wasted at reset. |
| Conversion mode 2.5% of actives | RevenueCat 2026: freemium trial-to-paid median 2.1%; D35 download-to-paid median 2.6% North America, 2.0% Western Europe, **1.4% India and Southeast Asia** (cross-category, not content-specific) | Planning conversion: India 1.4%, US/GB 2.0-2.6%. 2.5% for India was optimistic. |
| ARPU about Rs 83 | Kuku FM FY25 revenue Rs 242 crore over 10 million paying users is about Rs 240 a year per payer (*directional*, blog sources, my arithmetic); Storytel India Rs 299 Unlimited, Rs 149 Select (App Store listing, coupon site); Kuku Rs 99-399 a month (aggregator) | Rs 999 a year is above what the largest Indian audio app appears to realise per payer. Treat India revenue as small and keep US/GB as the revenue market. |
| Revenue is India-led | TechCrunch citing Appfigures: Pocket FM gets 82% of downloads from India but 98% of revenue from outside India | Monetisation test leads in US/GB (Paddle) with English audio; India stays reach and free-tier acquisition. |
| Paddle fees | Paddle: 5% + 50 cents per transaction, plus about 1.5% on some international sales (secondary sources). US$3.99 monthly: about 17.5% effective (net US$3.29). US$39 annual: about 6.3% | Lead with annual in US/GB. At monthly US$3.99, an app-store 15% would be cheaper than Paddle, so do not assume stores cost more. |
| Razorpay | Vendor page: new accounts activated from 1 Jul 2026 pay zero platform fee on domestic payments up to Rs 5 lakh GMV or 90 days; UPI AutoPay limit Rs 15,000 | Verify the account's activation date; if eligible the first 90 days cost nothing. No failure-rate data found. |
| RevenueCat free to about US$2,500 | Official pricing page: free up to US$2,500 monthly tracked revenue, then 1%; the plans page says US$1,000 | Immaterial at our scale; confirm before integration. |
| Google Play 15% | 2026 restructure: service fee 10% plus a 5% billing fee in US, UK and EEA; older help page still says 15% for subscriptions | About 15% either way; confirm. Apple 15% small-business rate rests on a 2021 source: verify. Play US$25 and Apple US$99 not re-verified. |
| Modal caps | Modal rates (mirrored): A100-80GB about US$2.50/hr, L40S about US$1.95/hr, H100 about US$3.95/hr | US$6 per title is about 2.4 A100-hours; US$42.50 is about 17 A100-hours a month. The cap, not price, is the limit. Other providers list about half price (March 2026); switching is a vendor change needing owner approval, not recommended now. |
| Demand for paid Bengali audio | No consolidated size found. About 40 free Bengali story channels on YouTube, some with lakhs of subscribers (2022 list); an industry piece says the paid-listener market still needs tracking | Free substitutes for public-domain classics are plentiful. Our reasons to pay are narration quality, film, bilingual text and no ads; that is a hypothesis to test, not a fact. |
| iOS web apps | Home Screen web apps with push work outside the EU on recent iOS; EU behaviour confirmed only for 2024 | Installable web is viable for iOS outside the EU; EU state unverified. Android TWA and Play billing not verified. |

### 10.2 Economics (arithmetic on the figures above)

- Running burn I can see: Modal cap US$42.50 plus the ElevenLabs plan (price unknown; if the public Creator list price of US$22 a month applied, about US$65 a month, about US$780 a year). Hosting, database and tax costs are not counted.
- Net Pass revenue per payer: India Rs 83 a month, about US$0.95; US/GB annual plan about US$36.6 a year, about US$3.05 a month; US/GB monthly US$3.29.
- Break-even on US$65 a month: about 68 India payers or about 20-22 US/GB payers.
- Actives needed at benchmark conversion: India about 4,900 (68 / 1.4%); US/GB about 800-1,100 (22 / 2.0-2.6%). The G0.5 gate of 10,000 title visits a month is therefore in the right range for India-only revenue, and the 1,500 verified members gate in B3 is too high for US/GB and too low for India, so it is replaced below.
- The revenue valve (A4: film budget at most 25% of last month's net Pass revenue) only exceeds the US$42.50 floor above about US$170 a month of net revenue, roughly 180 India payers or 55 US/GB payers.

### 10.3 Revised decisions (replace the matching rows above)

| # | Revised decision |
|---|---|
| B3 | **Pass switch-on rule is economic, not a member count.** End free access for audio when the 60-day trailing monthly actives, weighted at benchmark conversion (India 1.4%, US/GB 2.3%) and net revenue per payer above, project at least 1.5 times the known monthly burn, and G0.5 (10,000 monthly title visits) also holds. Recompute the threshold when the ElevenLabs plan price and hosting costs are confirmed. The 20% day-28 return stays as a health check, not a gate. |
| B7 (new, needs owner approval) | **Price-intent signal before ending free access:** an honest "Pass opens when we reach our goal; join the list" prompt on audio, counting clicks and sign-ups. It adds a willingness-to-pay signal at no cost. It changes behaviour on the Pass page, so it is a design deviation until approved. |
| B8 (new) | **Market order for the first paid test:** US/GB web checkout first, English audio (Aesop volumes, Sakshi voice) plus Bengali for the diaspora; India follows at the planned Rs 99/999 after the test. US/GB annual plan is the default offer because Paddle's flat 50 cents makes monthly costly. |
| A1 | Audio-first stays, now sized by credits: about 29 narrations of বিচারক size a month on the live allowance. Do not narrate past the allowance (no overage, as approved); unused credits at reset are the real waste, so keep the queue full. |
| A2 and A4 | Unchanged, with the valve described as dormant below about US$170 a month of net revenue. |
| B5 | Android trigger unchanged (about 93% India Android). iOS trigger unchanged. |

### 10.4 Still unknown (cannot be settled from public data)

Our own demand and conversion; Bengali willingness to pay; the ElevenLabs plan price; hosting and database cost; current Rs per US$; Razorpay activation date; Apple and Google fee terms for our programmes; Android TWA and Play billing behaviour; US and UK iOS share (not searched). The first 30 days of funnel data replace these assumptions.

## 11. Revision 3: lessons from competitors (3 Dec 2026)

Method: SCOUT on public data; baseline in `docs/competitor-intel/2026-12-03-baseline.md` (sources, confidence, re-run monthly). Findings are observations of public pages; the interpretations are mine and marked.

### 11.1 What the competitors show

1. **The money is in serial episodes, not flat access.** Kuku FM gives the first episodes free, 50 free coins and 20 daily coins, then sells coins; Pocket FM earns about 83% of its reported revenue from per-episode unlocks; Pratilipi reports about 17% of monthly users paying. *Interpretation:* paywalls sit on the next episode, so a habit forms before the ask. Our approved Pass gates a format (audio), not the next episode.
2. **Our planned prices sit at the floor.** Rs 99 a month equals Kuku's monthly; hoichoi is Rs 199, Spotify's add-on Rs 199, Pratilipi Rs 150, Storytel Rs 149-299. Rs 999 a year equals hoichoi's annual and is above Kuku's Rs 899 (a smaller discount than Kuku's, 16% against 24% on the monthly price). *Interpretation:* price is not our weakness; catalogue size is (a handful of titles against thousands).
3. **A big competitor just arrived.** Spotify Audiobooks+ launched in India on 12 Nov 2026 at Rs 199 a month with about 7,000 Indian-language titles, Bengali included. *Interpretation:* generic Bengali audio will be bundled; our edge must be what a bundle does not offer.
4. **English public-domain audio is free everywhere.** Project Gutenberg's 5,000 AI audiobooks and LibriVox cost nothing. *Interpretation:* charging US/GB listeners for English Aesop narration is the weakest paid product we have.
5. **YouTube may pay before the Pass does.** A 173,000-subscriber Bengali story channel is estimated at US$1.5-4.5 thousand a month (third-party, unreliable), more than our US$65 a month burn and more than net Pass revenue at the early thresholds in section 10.2. YouTube monetisation rules for AI-voiced or AI-illustrated films are not verified here.
6. **AI narration is labelled, and listeners accept it when it is.** Audible labels Virtual Voice; our films already credit AI voice and images. *Interpretation:* disclosure is table stakes and can be a trust feature.
7. **Coin economies draw complaints** (rising unlock costs, auto-unlock) in reviews. Anti-goal for a literary, adults-only brand.

### 11.2 White space (as seen by my searches, not proof)

Bengali classics treated as short, high-quality audio and film pieces, rights-cleared, with a bilingual edition for the diaspora and no ads, sold without a coin economy. My searches did not find a product combining those; they found large free Bengali channels, a bundled Spotify catalogue and Bengali video originals.

### 11.3 Revised decisions (replace the matching rows above)

| # | Revision |
|---|---|
| B8 (replaces) | **First paid test targets Bengali-diaspora listeners in US/GB with Bengali and bilingual editions of the classics. English Aesop audio stays free** as top-of-funnel for US, GB, SG, PH and TH. Diaspora size in US/GB was not searched; the first 30 days of funnel data must show it before any paid push. |
| B9 (new, needs owner approval) | **Release serially.** Publish each title's audio and film as weekly parts (the player already lists parts) so a habit forms before the Pass ask. This is a release schedule, not a design change. |
| B10 (new, needs owner approval) | **Test the gate, not only the price.** Extend the waitlist prompt (B7) to learn whether visitors prefer "audio is the Pass" or "later parts are the Pass". Any switch to part-gating deviates from the approved design and needs your explicit approval after the data. |
| B11 (new, needs owner approval) | **Evaluate YouTube as acquisition and revenue:** publish films and Shorts on an Earnalism channel with UTM links. Before any posting: verify YouTube Partner Programme thresholds and its policy for AI-generated content, and get your authority (no social posting without it). |
| B12 (new) | **Keep AI disclosure prominent** on every title, and keep Pass copy free of coin-style mechanics. |
| A6 (amended) | Queue order: complete Bengali classics as serial parts first; Aesop volumes after, as free reach content. |
| B3 (unchanged) | Economic switch-on rule from section 10 stays; competitor figures such as Pratilipi's 17% are self-reported and are not used as our base case. They are an upside scenario if serial habit forms. |

### 11.4 Monitoring

Monthly re-run of the baseline file: the six prices, Spotify's Bengali title count, Pratilipi and Kuku revenue disclosures, hoichoi pricing, and a count of new Bengali story channels. Diff against the prior file; record changes with source and date. Needs no tooling beyond web search until the Hyper MCP is connected.
