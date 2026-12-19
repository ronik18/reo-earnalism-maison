# Revenue model: what INR 9,00,000 a month from YouTube would need (16 Dec 2026)

Status: arithmetic and evidence for the owner. It is a back-solve, **not a forecast, not a guarantee, and not a promise**. It authorises no spend, upload or application. The objective (INR 9,00,000 a month, stretch INR 12,00,000, from YouTube advertising and Premium revenue alone) is the owner's management target and may never be met.

Files: `revenue-inputs.json` (every input, each with a basis label), `revenue_model.py` (plain `python3`, standard library), `evidence-register.csv` (sources). Run `python3 revenue_model.py` to reprint section 4 from the JSON; replace JSON values with measured ones when they exist.

## 1. Headline

- The target is about US$9,730 a month at INR 92.5 per US$. To earn it from long-form views the channel needs, at steady state, about **17.95M views a month (conservative), 6.18M (baseline) and 2.83M (optimistic)**. The spread is almost entirely the share of viewers in high-price countries, not the language or quality of the film.
- Those views arrive, on the three pathways, in about **60, 36 and 24 months** from a launch in January 2027, with a catalogue of about 228, 180 and 132 long films, which means the average film must pull about **78,700, 34,300 and 21,400 views a month** (21, 9.3 and 5.8 times the 3,700-views median of eleven public reference channels; those channels are story and audio channels, not science films).
- In the first twelve months the baseline pathway earns INR 51,818 in the last quarter and nothing before about month 10, because revenue is zero until the Partner Programme accepts the channel. Year-1 revenue on any pathway does not approach the objective.
- Every pathway's first-year trajectory is a **requirement**, not an expectation. If the first ten films come in under the failure thresholds in section 6, the plan changes.
- Shorts and Instagram are discovery. On the reported 1 Feb 2027 terms Shorts pay only above 10M engaged views in 90 days; only the optimistic pathway clears that. Instagram direct revenue is carried at zero.

## 2. What was reused, and what is new

Reused, not repeated: `docs/superpowers/specs/2026-12-15-revenue-model-9-lakh.md` and `.py` (structure, Premium-inside-RPM rule, platform rules, Instagram at zero), `docs/superpowers/specs/2026-12-16-revenue-model-adversarial-review.md` (rates by country, the new-channel base rate, K1-K8 kill criteria, ledger cost of the one cinematic film), and `docs/superpowers/specs/2026-12-16-competitor-failure-intelligence.md` (failure patterns and channel statistics). Rows copied from them are marked "reused" in `evidence-register.csv`.

New in this pass: (a) the model is for the English cinematic science, what-if, history and literature channel, so audience segments are English by geography plus a later Hindi audio track, instead of Bengali and English; (b) twelve-month monthly and quarterly trajectories with the Partner Programme gate and film cost in the arithmetic; (c) fresh public statistics for ten benchmark channels read on 16 Dec 2026 (evidence rows E01 to E11); (d) the Kurzgesagt "spin the Earth twice as fast" comparable for the flagship (E02).

Where this model differs from the 16 Dec review: the review's baseline needs about 11M views a month (15% tier-1 viewers at US$4.00 and 85% India-set viewers); this model's baseline needs 6.2M because it assumes 25% tier-1 viewers, which is a hypothesis about global-topic science films that nothing yet supports. Use the review's less favourable figures for any commitment until Earnalism's own geography data exists (kill criterion K4).

## 3. Baseline, gates and revenue lines

**Earnalism channel baseline: missing.** The vidIQ public statistics page for the channel named in `docs/OWNER_TASKS.md` returned HTTP 404 on 16 Dec 2026, so subscribers, views, Partner Programme status, RPM, retention, click-through and geography are all missing. No credits were spent. Nothing here guesses them. The owner's actual Studio figures replace the JSON inputs.

**Gates in front of revenue** (reported thresholds, to be re-read at the YouTube help page): from 1 Feb 2027 a new applicant needs 1,000 subscribers and 8,000 qualified long-form watch hours in 365 days (4,000 today); acceptance is a review of the whole channel, with inauthentic-content and reused-content policies in play; until accepted, revenue is zero whatever the views. Evidence rows E31-E36. Whether full films may go on YouTube at all is an open owner question (K1).

**Revenue lines, kept separate and counted once:** long-form views by audience segment (the main line, YouTube's 55% creator share); Shorts (pooled, gated); Premium (a part of each RPM, never added on top); Instagram (zero). "Revenue" in the tables is estimated creator revenue before tax and before costs. Estimated and finalised revenue differ in YouTube Studio and the model does not distinguish them; "surplus" is revenue less GPU cost per film and excludes owner time, narration, tooling subscriptions and tax. Net profit is not modelled.

**Rates (all third-party estimates or assumptions; YouTube publishes none):** see `revenue-inputs.json` for each value and its basis, and evidence rows E25-E30. The main driver is the tier-1 RPM (US$3.00, 4.50, 7.00) and the tier-1 share of views (10%, 25%, 38%). Education and Science has a vendor median of US$10.22 but that figure is advertiser-side and not country-specific, so it is not used directly.

## 4. Script output (pasted unchanged from `python3 revenue_model.py`, run 16 Dec 2026)

Inputs: revenue-inputs.json (as of 2026-12-16). Objective INR 9,00,000 a month = US$9,730 at INR 92.5 per US$; stretch INR 12,00,000.
Channel baseline: subscribers missing, monthly_views missing, partner_programme_status missing, rpm missing.

Table 1. Assumed effective RPM by audience segment (US$ per 1,000 views, creator share, Premium inside)

| Segment | Conservative | Baseline | Optimistic |
|---|---|---|---|
| en_tier1 | 3.00 | 4.50 | 7.00 |
| en_tier2 | 1.20 | 2.00 | 3.00 |
| en_india | 0.17 | 0.33 | 0.80 |
| en_rest | 0.20 | 0.50 | 1.00 |
| hi_india | 0.15 | 0.30 | 0.60 |

Table 2. Assumed share of long-form views by segment

| Segment | Conservative | Baseline | Optimistic |
|---|---|---|---|
| en_tier1 | 10% | 25% | 38% |
| en_tier2 | 8% | 10% | 12% |
| en_india | 40% | 35% | 25% |
| en_rest | 30% | 22% | 17% |
| hi_india | 12% | 8% | 8% |

Table 3. What each pathway needs for the objective and the stretch (steady state, long-form only)

| Pathway | Blended RPM | Views a month (objective) | Views a month (stretch) | Watch hours a month | Target month | Films by then | Avg views per film per month | x median ref / x best ref |
|---|---|---|---|---|---|---|---|---|
| Conservative | US$0.54 (INR 50) | 17.95M | 23.94M | 1,496K | 60 | 228 | 78,735 | 21.3x / 2.42x |
| Baseline | US$1.57 (INR 146) | 6.18M | 8.24M | 824K | 36 | 180 | 34,331 | 9.3x / 1.06x |
| Optimistic | US$3.44 (INR 318) | 2.83M | 3.77M | 566K | 24 | 132 | 21,440 | 5.8x / 0.66x |

Median reference yardstick 3,700 views per video per month; best reference 32,500 (public, other niches; see inputs).

Table 4. Shorts and Instagram (Shorts gate: 10M engaged views in 90 days; Instagram direct revenue is zero)

| Pathway | Shorts engaged views a month | 90-day total | Above gate | Shorts revenue a month | Instagram direct |
|---|---|---|---|---|---|
| Conservative | 0.80M | 2.40M | no | INR 0 | INR 0 |
| Baseline | 3.00M | 9.00M | no | INR 0 | INR 0 |
| Optimistic | 8.00M | 24.00M | yes | INR 59,200 | INR 0 |

Table 5. Combinations: average views per film per month needed, by catalogue size (objective)

| Pathway | 50 films | 100 films | 200 films | 400 films |
|---|---|---|---|---|
| Conservative | 359,031 | 179,515 | 89,758 | 44,879 |
| Baseline | 123,591 | 61,796 | 30,898 | 15,449 |
| Optimistic | 56,601 | 28,301 | 14,150 | 7,075 |

Table 6. Upload rate needed: long films a month, steady state, to reach a catalogue by the target month (after the year-1 ramp)

| Pathway | Target month | At 3,700 views per film | At 10,000 | At 30,000 |
|---|---|---|---|---|
| Conservative | 60 | 4,852 films, 100.3 a month | 1,795 films, 36.6 a month | 598 films, 11.7 a month |
| Baseline | 36 | 1,670 films, 68.1 a month | 618 films, 24.2 a month | 206 films, 7.1 a month |
| Optimistic | 24 | 765 films, 60.7 a month | 283 films, 20.6 a month | 94 films, 4.9 a month |

Year-1 ramp assumed: [1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 4, 4] = 36 long films.

Table 7 (Conservative). First 12 months: the trajectory this pathway needs (not a forecast)

Views per film per month rise from 300 to 78,735 by month 60 (9.9% a month). Partner Programme gate: 8,000 hours and 1,000 subscribers, 1 month review lag; revenue is zero until accepted.

| Month | Long films | Catalogue | Avg views/film | Views | Cum hours | Cum subs | YPP | Revenue INR | Film cost INR | Surplus INR |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 300 | 300 | 25 | 1 | not yet | 0 | 13,782 | -13,782 |
| 2 | 2 | 3 | 330 | 989 | 107 | 4 | not yet | 0 | 27,565 | -27,565 |
| 3 | 2 | 5 | 362 | 1,812 | 258 | 9 | not yet | 0 | 27,565 | -27,565 |
| 4 | 2 | 7 | 398 | 2,788 | 491 | 18 | not yet | 0 | 27,565 | -27,565 |
| 5 | 3 | 10 | 438 | 4,376 | 855 | 31 | not yet | 0 | 41,348 | -41,348 |
| 6 | 3 | 13 | 481 | 6,253 | 1,376 | 50 | not yet | 0 | 41,348 | -41,348 |
| 7 | 3 | 16 | 529 | 8,458 | 2,081 | 75 | not yet | 0 | 41,348 | -41,348 |
| 8 | 4 | 20 | 581 | 11,619 | 3,049 | 110 | not yet | 0 | 55,130 | -55,130 |
| 9 | 4 | 24 | 638 | 15,323 | 4,326 | 156 | not yet | 0 | 55,130 | -55,130 |
| 10 | 4 | 28 | 702 | 19,647 | 5,964 | 215 | not yet | 0 | 55,130 | -55,130 |
| 11 | 4 | 32 | 771 | 24,676 | 8,020 | 289 | not yet | 0 | 55,130 | -55,130 |
| 12 | 4 | 36 | 847 | 30,509 | 10,562 | 380 | not yet | 0 | 55,130 | -55,130 |

Quarterly milestones (Conservative)

| Quarter | Catalogue at end | Views in quarter | Cum hours | Cum subs | YPP at end | Revenue INR | Film cost INR |
|---|---|---|---|---|---|---|---|
| Q1 (months 1-3) | 5 | 3,101 | 258 | 9 | not yet | 0 | 68,912 |
| Q2 (months 4-6) | 13 | 13,417 | 1,376 | 50 | not yet | 0 | 1,10,260 |
| Q3 (months 7-9) | 24 | 35,399 | 4,326 | 156 | not yet | 0 | 1,51,608 |
| Q4 (months 10-12) | 36 | 74,832 | 10,562 | 380 | not yet | 0 | 1,65,390 |

Month 60: views 17,951,531, revenue INR 9,00,000 (objective INR 9,00,000), film cost INR 55,130, surplus before owner time and tax INR 8,44,870.

Table 7 (Baseline). First 12 months: the trajectory this pathway needs (not a forecast)

Views per film per month rise from 1,500 to 34,331 by month 36 (9.4% a month). Partner Programme gate: 8,000 hours and 1,000 subscribers, 1 month review lag; revenue is zero until accepted.

| Month | Long films | Catalogue | Avg views/film | Views | Cum hours | Cum subs | YPP | Revenue INR | Film cost INR | Surplus INR |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 1,500 | 1,500 | 200 | 8 | not yet | 0 | 9,250 | -9,250 |
| 2 | 2 | 3 | 1,640 | 4,921 | 856 | 32 | not yet | 0 | 18,500 | -18,500 |
| 3 | 2 | 5 | 1,794 | 8,969 | 2,052 | 77 | not yet | 0 | 18,500 | -18,500 |
| 4 | 2 | 7 | 1,962 | 13,732 | 3,883 | 146 | not yet | 0 | 18,500 | -18,500 |
| 5 | 3 | 10 | 2,145 | 21,452 | 6,743 | 253 | not yet | 0 | 27,750 | -27,750 |
| 6 | 3 | 13 | 2,346 | 30,497 | 10,810 | 405 | not yet | 0 | 27,750 | -27,750 |
| 7 | 3 | 16 | 2,565 | 41,047 | 16,283 | 611 | not yet | 0 | 27,750 | -27,750 |
| 8 | 4 | 20 | 2,805 | 56,110 | 23,764 | 891 | not yet | 0 | 37,000 | -37,000 |
| 9 | 4 | 24 | 3,068 | 73,632 | 33,581 | 1,259 | applied | 0 | 37,000 | -37,000 |
| 10 | 4 | 28 | 3,355 | 93,942 | 46,107 | 1,729 | paying | 13,682 | 37,000 | -23,318 |
| 11 | 4 | 32 | 3,669 | 117,408 | 61,761 | 2,316 | paying | 17,099 | 37,000 | -19,901 |
| 12 | 4 | 36 | 4,012 | 144,442 | 81,020 | 3,038 | paying | 21,037 | 37,000 | -15,963 |

Quarterly milestones (Baseline)

| Quarter | Catalogue at end | Views in quarter | Cum hours | Cum subs | YPP at end | Revenue INR | Film cost INR |
|---|---|---|---|---|---|---|---|
| Q1 (months 1-3) | 5 | 15,390 | 2,052 | 77 | not yet | 0 | 46,250 |
| Q2 (months 4-6) | 13 | 65,681 | 10,810 | 405 | not yet | 0 | 74,000 |
| Q3 (months 7-9) | 24 | 170,789 | 33,581 | 1,259 | applied | 0 | 1,01,750 |
| Q4 (months 10-12) | 36 | 355,792 | 81,020 | 3,038 | paying | 51,818 | 1,11,000 |

Month 36: views 6,179,568, revenue INR 9,00,000 (objective INR 9,00,000), film cost INR 55,500, surplus before owner time and tax INR 8,44,500.

Table 7 (Optimistic). First 12 months: the trajectory this pathway needs (not a forecast)

Views per film per month rise from 6,000 to 21,440 by month 24 (5.7% a month). Partner Programme gate: 8,000 hours and 1,000 subscribers, 1 month review lag; revenue is zero until accepted.

| Month | Long films | Catalogue | Avg views/film | Views | Cum hours | Cum subs | YPP | Revenue INR | Film cost INR | Surplus INR |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 6,000 | 6,000 | 1,200 | 48 | not yet | 0 | 5,550 | -5,550 |
| 2 | 2 | 3 | 6,342 | 19,025 | 5,005 | 200 | not yet | 0 | 11,100 | -11,100 |
| 3 | 2 | 5 | 6,703 | 33,513 | 11,708 | 468 | not yet | 0 | 11,100 | -11,100 |
| 4 | 2 | 7 | 7,084 | 49,589 | 21,625 | 865 | not yet | 0 | 11,100 | -11,100 |
| 5 | 3 | 10 | 7,488 | 74,875 | 36,600 | 1,464 | applied | 0 | 16,650 | -16,650 |
| 6 | 3 | 13 | 7,914 | 102,879 | 57,176 | 2,287 | paying | 94,266 | 16,650 | 77,616 |
| 7 | 3 | 16 | 8,364 | 133,829 | 83,942 | 3,358 | paying | 1,01,760 | 16,650 | 85,110 |
| 8 | 4 | 20 | 8,840 | 176,810 | 119,304 | 4,772 | paying | 1,15,428 | 22,200 | 93,228 |
| 9 | 4 | 24 | 9,344 | 224,251 | 164,154 | 6,566 | paying | 1,30,515 | 22,200 | 1,08,315 |
| 10 | 4 | 28 | 9,876 | 276,521 | 219,458 | 8,778 | paying | 1,47,138 | 22,200 | 1,24,938 |
| 11 | 4 | 32 | 10,438 | 334,015 | 286,262 | 11,450 | paying | 1,65,422 | 22,200 | 1,43,222 |
| 12 | 4 | 36 | 11,032 | 397,160 | 365,693 | 14,628 | paying | 1,85,503 | 22,200 | 1,63,303 |

Quarterly milestones (Optimistic)

| Quarter | Catalogue at end | Views in quarter | Cum hours | Cum subs | YPP at end | Revenue INR | Film cost INR |
|---|---|---|---|---|---|---|---|
| Q1 (months 1-3) | 5 | 58,538 | 11,708 | 468 | not yet | 0 | 27,750 |
| Q2 (months 4-6) | 13 | 227,344 | 57,176 | 2,287 | paying | 94,266 | 44,400 |
| Q3 (months 7-9) | 24 | 534,890 | 164,154 | 6,566 | paying | 3,47,703 | 61,050 |
| Q4 (months 10-12) | 36 | 1,007,696 | 365,693 | 14,628 | paying | 4,98,062 | 66,600 |

Month 24: views 2,830,055, revenue INR 9,59,200 (objective INR 9,00,000), film cost INR 44,400, surplus before owner time and tax INR 9,14,800.

Leading indicators (measured in YouTube Studio; targets are assumptions until measured)

| Indicator | Why | Conservative | Baseline | Optimistic |
|---|---|---|---|---|
| Qualified long-form watch hours per upload at day 28 | unit of the 8,000-hour gate; product of reach and retention | 100 | 250 | 700 |
| Share of day-28 long-form views from tier-1 countries | the assumption the target rests on | 0.1 | 0.25 | 0.38 |
| Impressions click-through rate on long-form | diagnostic for packaging | report only | report only | report only |
| Average percentage viewed and 30-second retention | diagnostic for structure | report only | report only | report only |
| Returning viewers per month | audience satisfaction and Premium-viewing signal | report only | report only | report only |
| Cost per accepted finished minute | production cost recovery | 5.35 | 3.6 | 2.2 |

Failure thresholds (decided before the first upload)

| Id | Trigger | Action |
|---|---|---|
| K1 | Owner confirms full films stay on Maison and are not posted to YouTube (publishing.md lines 15-16 say so today) | Drop the YouTube ad-revenue target; it cannot be met by trailers and Shorts alone |
| K2 | After ten long-form uploads and 90 days: best film under 2,000 views at day 28 and median under 300 | Stop the format; change topic selection and packaging before more spend |
| K3 | Six months after launch with at least 12 long films: under 1,000 cumulative qualified watch hours | The 8,000-hour gate is more than two years away; restate as audience-building |
| K4 | After ten English uploads: tier-1 share of long-form views under 20% | Move to the conservative pathway or abandon the ads-only objective |
| K5 | Partner Programme application rejected twice for reused or inauthentic content | Stop treating ads as a revenue line for this format |
| K6 | Any film set as made for kids and the appeal fails | Remove that line from the channel |
| K7 | Three full months in the programme with measured blended RPM under INR 25 and tier-1 share under 5% | Stop; this is the 37M-view case |
| K8 | Three films in a row cost more than their projected 24-month revenue at measured rates | Cut that film type's cost by an order of magnitude or stop it |
| K9 | Production system accepts no film by 31 Jan 2027, or fewer than 3 accepted long films by 31 Mar 2027 | Re-plan Q2 capacity from the measured rate; do not backfill with lower-quality films |


## 5. Reading the output

- **Combinations that reach the objective.** Table 3 gives the views per month; table 5 gives the average views per film for a catalogue of 50, 100, 200 or 400 films; table 6 gives the upload rate. At the median reference performance (3,700 views per film per month) the target needs thousands of films, so it is not reachable by catalogue size alone. At the best reference performance (32,500) the baseline needs about 190 films. The channel therefore needs per-film performance in the top tail of the public examples, not the median.
- **Language.** The Hindi audio track assumed from month 7 carries 8-12% of views at an assumed rate below English-India; it adds audience and watch hours more than money. English-tier-1 viewers supply most of the revenue on every pathway; the model's audio language matters mostly because it sets which geographies find the film.
- **Capacity.** The year-1 ramp (1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 4, 4 long films) starts at one film because no film has yet been accepted. The mandate's eight a month is reached only in the optimistic pathway after year 1. At the single observed cost (US$148.83 of GPU per film) two films a month is about INR 27,600, above the INR 12,000-20,000 lean-launch envelope in the mandate; the conservative pathway uses that cost and the others assume it falls. That is an assumption, not a measured fact.
- **Quarterly milestones for year 1** are in each pathway's quarterly table above; monthly milestones are in the monthly tables. The first measurable checks are: first ten films by day 28 (watch hours per upload, tier-1 share), month 6 (K3), month 9-10 (Partner Programme application).

## 6. Leading indicators and failure thresholds

Both tables are printed from the JSON at the end of section 4. The thresholds are decided before the first upload so that early numbers cannot be read as encouraging whatever they show. K1-K8 come from the 16 Dec review; K9 is new and ties to the first-quarter capacity in `docs/media-studio/editorial/calendar-90d.md`.

## 7. Limits and what is unknown

- All rates and audience shares are assumptions or third-party estimates. No private analytics of any channel were used or invented.
- Public view counts are not causal evidence; a benchmark channel's results do not show what a new channel would get. The only base rate for a new channel is the first-ten-videos study (E24): a median new long-form upload has a few hundred views at 30 days.
- The 24 Aug 2026 change to how a view is counted makes older RPM data hard to compare with new counts; no haircut was applied.
- Platform rules were read through search summaries of official pages; re-read the primary pages before relying on any threshold. The 1 Feb 2027 thresholds are reported, not yet in force.
- Seasonality of RPM, YouTube's decisions on inauthentic-content review of AI-made films, and viewer response to AI disclosure are unknown.
- The model has no sponsorship, store, Pass or fan-funding income, which belong to other documents.
