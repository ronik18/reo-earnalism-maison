# Measurement: one weekly scorecard, honest numbers only

## Sources (no third-party trackers)

| Number | Source | Who reads it |
|---|---|---|
| Signups → verified → started reading → completed → Pass, by source and campaign | `python manage.py funnel_report --weeks 4 --by-campaign --json` (cells under 5 print as `<5`) | Claude, in an attended server run |
| Revenue by source | `revenue_report` (Phase 6 record) | Claude |
| Reach, views, watch time, followers, saves, shares | YouTube Studio, Meta Business Suite, X analytics, read manually | the owner, pasted as `platform,metric,value` CSV |
| Lead speed | the top of each `esm leads` digest, from `.local/leads/log.jsonl` (private) | Claude |
| Review decisions | `review_report --week <YYYY-Www>` | Claude |

`esm scorecard` combines them. It never fills a gap with an estimate. A missing number is "unknown", and a suppressed cell stays `<5`.

## North stars per phase

| Phase | The number that matters | Where |
|---|---|---|
| 5 Content engine | 3 or more posts a week, every week, and verified signups by campaign | ledger plus funnel |
| 6 Founding Pass | `pass_started` by source | funnel plus revenue_report |
| 7 Stores and podcast | store payouts; podcast listens (native) | provider statements |
| 8 Schools and CSR | hot leads answered within a day; pilot teachers active | leads log plus classroom_report |
| 9 US/UK | paying Indian Pass members (trigger: 10, amended 27 Nov 2026) | revenue_report |

## Decision thresholds (applied by `esm scorecard`, reviewed by Claude)

- **Repeat:** a campaign with 5 or more verified signups in the window. Feature that title again within 2 weeks and make more posts in its best-performing format.
- **Review the channel:** a source with 0 known signups after 3 or more weeks of posting. Check the link, the copy language and the posting time before dropping the channel.
- **Drop to maintenance:** after 4 weeks of scorecards, the lowest channel by verified signups per post goes to repurpose-only.
- **Spend gate (D1):** no spend until revenue exists. A proposed spend shows its expected payback, and anything that does not pay back within 60 days stops.

Results are observational. A before-and-after change is not a controlled test, so change one thing at a time when testing.
