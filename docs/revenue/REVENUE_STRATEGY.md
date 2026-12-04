# REVENUE_STRATEGY: frozen baseline for owner approval (2 Dec 2026)

Status: price ladder (section 2b) APPROVED by the owner on 2 Dec 2026 ("Approve the ladder"), including the founding limit of 1,000 members and the US/UK steps above US$3.99; the rest of the baseline awaits the owner's word. Frozen once the owner approves; reopened only by new evidence that changes the economics (the gates in section 6).
Builds on, and does not replace: `docs/superpowers/specs/2026-11-24-earnalism-revenue-strategy-design.md`. Numbers: `docs/revenue/target_math.py`.
Target: INR 9,00,000/month NET profit after tax (proprietorship, new regime: effective about 32.8% at this scale, per the accountant's advisory), sustainable. Not GST registered (owner, 2 Dec 2026).

## 1. Honest position

Revenue today is INR 0; 16 titles are live and free to read; no film is published; no audience or conversion data exists. Free access was
ended on 2 Dec 2026 by the owner's instruction; the Pass has no offers yet, so nothing can be bought. The existing model's year-1 median
is INR 12.9 L for the whole year. The target needs about INR 12.9 L/month pre-tax profit plus about INR 0.6 L/month costs. Reaching it in 2027
needs outcomes above the model's P90 on at least two streams at once. I will not move the assumptions to make it fit. The fastest credible
path is to buy information cheaply and early, then scale the one stream the data favours.

## 2. Baseline portfolio (smallest set that can reach the target)

| Rank | Engine | Class | Why it is in | Time to first rupee | Cost to start |
|---|---|---|---|---|---|
| 1 | **US/UK Pass via Paddle** (US$3.99/mo founding, ladder in 2b; approved price today US$3.99/39) | Near-term recurring | About 4x the contribution per member of the India Pass (INR 279 vs 72); about 4,800 members carry the target at 30% tax | After Paddle live approval | Built, sandbox-proven only |
| 2 | **India Pass** (INR 99/mo, INR 999/yr) | Near-term recurring | Home market, lowest price anchor; carries volume | After Razorpay live approval | Built |
| 3 | **Content flywheel** (YouTube long form + Shorts + quote cards) | Medium-term engine | The only traffic source in the plan; feeds 1, 2, 4 | 3 to 6 months (needs 1,000 subscribers and 4,000 watch hours for ads) | Narration credits + CU already budgeted |
| 4 | **Licensing** (catalogue deal for the owned translation and audiobook) and **CSR/classroom seats** | Upside / long-term | Unmodelled but the only step-change in ARPU; schools need slow pilots | Unknown | Packaging time only |

Not pursued now: paid ads (no authority, no funnel data), standalone courses and e-books (hold until a film has views), coins/episodic pay (rejected, baseline deviation), site ads (rejected).

## 2b. Recommended price ladder (computed: `python3 docs/revenue/target_math.py`, `docs/revenue/PRICE_LADDER.csv`)

Contribution needed for INR 9 L net after tax: INR 13.98 L/month (INR 13.38 L pre-tax profit at the new-regime tax of INR 52.6 L a year, plus INR 0.6 L costs). Members needed ALONE, GST-registered
(18% inside the price), same fee, refund, churn and cost assumptions:

| Plan (monthly / annual) | Contribution per member | Members needed alone |
|---|---|---|
| India INR 99 / 999 (today's reference) | INR 72 | 19,300 |
| India INR 149 / 1,499 | INR 111 | 12,600 |
| India INR 199 / 1,999 | INR 149 | 9,400 |
| India INR 299 / 2,999 | INR 226 | 6,200 |
| US/UK US$3.99 (approved 28 Nov) | INR 279 | 5,000 |
| US/UK US$5.99 / 59 | INR 443 | 3,200 |
| US/UK US$7.99 | INR 607 | 2,300 |

**Mix that reaches the target: 3,000 India members at INR 199/1,999 plus about 2,150 US/UK members at US$5.99 = about 5,150 paying members**
(INR 14.0 L contribution). At 3% free-to-paid that is about 170,000 monthly active users, against about 650,000 on the INR 99 plan alone.

**Price only helps if conversion holds.** MAU needed is flat if demand elasticity is about 1, falls 20-45% if buyers are price-insensitive
(e about 0.5) and rises 20-190% if they are price-sensitive (e 1.5-2). Elasticity for a new Bengali catalogue is unknown, so it must be measured,
not assumed. Benchmarks: Storytel India INR 149/month with 400,000+ titles; Kuku INR 899/year; SpeakX about INR 300/month; Everand US$11.99.
Earnalism has 16 free-to-read titles today, so it has no pricing power for INR 199 yet.

**Recommendation: a price ladder that follows the catalogue and the value, with founding prices locked.** Each step needs the owner's approval; nothing is charged until live merchant approval and the owner's sign-off.

| Stage (trigger) | India | US/UK | What the member gets that justifies it |
|---|---|---|---|
| Founding (first 1,000 members, or until 30 titles) | INR 99 / 999, locked for life | US$3.99 / 39, locked for life | Early believers; price-lock shown on the page; also our cleanest elasticity read |
| Standard (30+ titles with audio, films and learning tracks) | INR 149 / 1,499 | US$5.99 / 59 | Play story, parallel bn/en, offline, new titles a week early |
| Plus (50+ titles; learning tracks with certificates and printable worksheets) | INR 199 / 1,999 | US$7.99 / 79 | Everything in Standard plus tracks, quizzes, certificates, worksheets |

Rules: prices are tax-inclusive from day one, so GST registration later does not change what a customer pays (it changes what we keep, 15%).
No decoy tiers, no fake urgency, one-step cancel, annual about 2 months free (about 17% off). Founding members are never repriced. Raise a stage price
only when the stage's gates are met: catalogue size, 60-day retention above 70%, and conversion at the previous price not falling by more than the revenue gain.
Cohort-based price steps (each new cohort sees the next price) measure elasticity without showing two people different prices at once.

## 3. GST position (not registered)

- While turnover stays under the registration threshold (INR 20 L/year for most services; confirm with an accountant), do not charge or show GST.
  Prices are final prices; invoices are bills of supply; no input credit. Contribution per India member is then about INR 85, not 72.
- At the target scale turnover is far above the threshold, so registration becomes mandatory long before INR 9 L/month: plan for it at about
  INR 1.5 L/month revenue, and keep 18% GST inside the target maths (as modeled). Registration also lets the platform issue tax invoices to institutions.
- Paddle (merchant of record) handles US and UK sales tax and VAT; India GST is not involved in those sales. This is planning, not tax advice.

## 4. Scenarios (December 2027 monthly NET run-rate; estimates from the existing model, low confidence)

| Scenario | What has to be true | Net run-rate Dec 2027 | Gap to INR 9 L |
|---|---|---|---|
| Conservative (P10-like) | Films get under 2,000 views/month; Pass conversion about 1% | INR 0 to 0.3 L | 30x or more |
| Base (P50-like) | Steady 2-3 titles/month; Pass conversion 2-3%; no licence deal | INR 1 to 2 L | 4.5-9x |
| Aggressive (P90 + a licence or CSR win) | Films break out; US/UK tier converts; one catalogue deal | INR 4 to 6 L | 1.5-2.3x |

Conclusion for planning: INR 9 L/month net is a 2028 outcome in the aggressive case and later in the base case. It is a stretch goal for 2027, not a forecast.
The milestones below are validation gates, not profit promises.

## 5. Milestones (gates, not guarantees)

| When | Gate to pass | Owner acts |
|---|---|---|
| 7 days | `eav make` P1 plan reviewed; ঠাকুর্দ্দা Bengali narration finished and listened; accountant asked about GST and proprietorship tax; Pass page honest (done) | Listen; confirm accountant answer |
| 30 days | First film (bn) and 3 Shorts approved; sandbox Razorpay and Paddle purchases proven; one classroom pilot teacher reporting | Approve film; publish when told |
| 60 days | English film; second title; lead magnet live; channel at 300+ subscribers | Approve; publish when told |
| 90 days | Decision gate: films average 2,000+ views/month and click-through measured; Pass intent measured | Approve live pricing and live merchant sign-off, or hold |
| 2027 | Monthly reforecast from real data; scale the best contribution per rupee stream; stop streams that miss their gate twice | Monthly review |

## 6. Go / no-go and stop rules

- Scale a stream only when its measured contribution per rupee spent beats the alternatives for two consecutive months.
- Invalidating evidence (reopen the strategy): published film under 2,000 monthly views after 3 months; Pass conversion under 1% of active users; payment provider refuses the business.
- Stop rules: no paid acquisition until payback under 6 months is measured (CAC below about INR 430 for India, higher for US/UK); no spend beyond the caps without the owner's authority.

## 7. Dependencies and risks

Live merchant approval (Razorpay, Paddle) is outside our control; a US/UK audience must be reached by content in English; account service
regions and the six-region publication whitelist limit who can buy; YouTube monetisation needs time; the audiovisual pipeline cost and quality are being proven on the first title.
Fallbacks: India-only Pass if Paddle is delayed; classroom licences if B2C conversion is low; licensing if audience grows slowly.
