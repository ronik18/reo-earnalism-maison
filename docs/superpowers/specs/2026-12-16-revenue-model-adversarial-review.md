# Adversarial review: what INR 9,00,000 a month of YouTube creator revenue would require

Date of work: 16 December 2026. Reviewer stance: sceptical media economist and content entrepreneur.
Scope: one YouTube channel and one Instagram account publishing AI-narrated, AI-illustrated films of public-domain
literature (Bengali and English), an English history series, and Shorts and reels. Adults only.

**This is a back-solve, not a forecast.** Nothing here promises revenue, reach, acceptance into the Partner
Programme or virality. The target may never be met. Every rate is a third-party estimate or an assumption; no
analytics of the channel (RPM, CTR, retention, demographics) were available and none is invented.

Read first, and challenged rather than repeated (this session's checkout of the repository, read-only):
`docs/superpowers/specs/2026-12-15-revenue-model-9-lakh.md` and `.py`,
`skills/earnalism-audiovisual/references/audience-evidence.md`, `distribution-strategy.md`, `growth-engine.md`,
`publishing.md`, and `docs/superpowers/specs/2026-12-12-youtube-growth-strategy-design.md`.


> **Correction, 16 Dec 2026 (second reviewer, checked against `production/audiovisual/allowance-ledger.json`):** the
> statement that stills-and-narration films cost US$1 to 5 of GPU is wrong. The twelve titles at US$0.89 to 2.71 have
> narration rows only; none has a film. The ledger's two films are Thakurda (US$148.83 plus 103.73 Colab units) and
> Bicharak, a legacy stills film (US$4.62 plus 53.24 units). Break-even figures built on US$1 to 5 are therefore too low.

---

## 0. Headline

1. **The target is about US$9,730 a month** (INR 92.5 per US$). On vidIQ's public modelled estimates read on
   15-16 Dec 2026, that is more than the modelled monthly ad revenue of every reference channel I pulled, including
   Mirchi Bangla (3.3M subscribers, 41.4M views in 28 days, 180 uploads in 28 days: modelled US$7,000) and Pursuit
   of Wonder (3.53M subscribers: modelled US$7,600). These are a third party's model, not creator income, and may be
   wrong in either direction. They still set the order of magnitude: the target is "largest Bengali audio-story
   broadcaster on YouTube" money.
2. **Views needed: about 37M a month (conservative), 11M (baseline), 3.0M (optimistic).** The difference between
   scenarios is almost entirely the share of viewers in high-RPM countries, not the language of the film.
3. **Three gates sit in front of any revenue**, in this order: (a) the channel must be accepted into the Partner
   Programme as original work, when YouTube's own negative examples include "narrated stories with only superficial
   differences", slideshows, and "readings of other materials you did not originally create"; (b) from 1 Feb 2027 a
   new applicant needs 8,000 long-form watch hours, and a median new long-form video gets a few hundred views in its
   first 30 days; (c) the repository's own documents disagree about whether full films go on YouTube at all.
4. **Unit economics are fine for a stills-and-narration film (US$1-5 of GPU in the ledger) and poor for the
   cinematic route** (Thakurda: US$148.83 settled on Modal for one 27.8-minute film, plus 576 decision-log entries
   over 11 days). At an India-heavy RPM the cinematic film needs roughly 450,000-900,000 lifetime views to pay for
   itself; the stills film needs about 30,000 before owner time.
5. **My judgement (INFERRED, low confidence because no channel data exists):** INR 9 lakh a month from ads alone is a
   3-5 year outcome that needs either an English long-session line with a mostly non-Indian audience, or a catalogue
   several times larger than the approved cadence can produce. It should be run as a staged bet with kill criteria
   (section 7), not as a plan.

---

## 1. How the evidence was read, and what could not be read

- **OBSERVED** = a primary page or a direct public statistic. **INFERRED** = my reasoning or a third-party estimate.
- A second column says *how* it was read, because this matters here:
  - **direct** = I fetched the page itself in this session. Only `vidiq.com` was reachable.
  - **summary** = I read a search-engine summary of the page. The page itself could not be opened.
- **Could not be fetched (host outside this session's allowed network):** `support.google.com`, `blog.youtube`,
  `techcrunch.com`, `air.io`, `milx.app`, `creators.instagram.com`, `help.instagram.com`, `instagram.com`,
  `youtube.com`, `arxiv.org`, `fbil.org.in`, `rbi.org.in`. To read them at source, those hosts must be added to the
  session's network settings. Until then **every YouTube and Meta rule below is "OBSERVED via summary" and must be
  re-read on the primary page before a decision depends on it.** This is the same limitation the existing model
  declared; I did not escape it. What I add is direct public statistics for eleven reference channels and a
  direct read of three vidIQ pages.
- Several facts post-date my own training knowledge (the August 2026 Partner Programme announcement, the July 2026
  policy clarification, the August 2026 view-count change). They rest only on what this session retrieved.
- Items marked **"from memory, unverified"** were not confirmed by any retrieval in this session.
- All pages were read on **16 Dec 2026** unless a row says otherwise.

---

## 2. Facts table

### 2.1 YouTube eligibility and monetisation rules

| # | Claim | Label | How read | Source | Date read |
|---|---|---|---|---|---|
| F1 | Ad-revenue tier today: 1,000 subscribers plus 4,000 public watch hours in 12 months or 10M Shorts views in 90 days | OBSERVED | summary | https://support.google.com/youtube/answer/72851 | 16 Dec 2026 |
| F2 | Announced 10 Aug 2026, effective 1 Feb 2027: new applicants need 1,000 subscribers plus 8,000 qualified long-form watch hours in 365 days or 20M Shorts views in 90 days. Existing partners keep status but must accept new terms by 31 Jan 2027 | OBSERVED | direct (third-party reading of YouTube's post) and summary of the YouTube post | https://vidiq.com/blog/post/youtube-partner-program-changes-2027/ ; https://blog.youtube/news-and-events/youtube-partner-program-updates-2027-new-opportunities-earn/ | 16 Dec 2026 |
| F3 | From 1 Feb 2027 Shorts pool and Premium earnings on Shorts need 10M qualified Shorts views in the previous 90 days; below that Shorts earnings pause, long-form is unaffected | OBSERVED | direct (vidIQ) and summary (YouTube Help, YouTube blog) | same as F2 ; https://support.google.com/youtube/answer/12504220 | 16 Dec 2026 |
| F4 | "Stay active" from Feb 2027: 1,000 long-form hours in 365 days, or 1M Shorts views in 90 days, or two long-form or five Shorts uploads every 90 days; 90-day recovery window | OBSERVED | direct (third-party) | https://vidiq.com/blog/post/youtube-partner-program-changes-2027/ | 16 Dec 2026 |
| F5 | Fan-funding tier unchanged: 500 subscribers, 3 public uploads in 90 days, 3,000 hours or 3M Shorts views; no watch-page ads | OBSERVED | direct (third-party) | same as F4 | 16 Dec 2026 |
| F6 | Qualified watch hours exclude Shorts, private, unlisted and deleted videos and ad-campaign views | OBSERVED | direct (third-party) | same as F4 | 16 Dec 2026 |
| F7 | vidIQ notes two cases YouTube's announcement does not settle: a channel in the 500-subscriber tier on 1 Feb 2027, and an application pending on that date | OBSERVED | direct (third-party) | same as F4 | 16 Dec 2026 |
| F8 | Meeting a threshold makes a channel eligible to apply. Automated systems and human reviewers review "your channel as a whole". After a first rejection a channel may reapply after 30 days, after later ones 90 days; suspension appeals within 21 days | OBSERVED | summary | https://support.google.com/youtube/answer/9235730 ; https://support.google.com/youtube/answer/9564590 ; https://support.google.com/youtube/answer/1311392 | 16 Dec 2026 |
| F9 | "Repetitious content" renamed "inauthentic content" on 15 Jul 2025, clarified to cover "mass-produced or repetitive" content. Example given: "a channel that uploads narrated stories with only superficial differences between them or slideshows that all have the same narration". AI-generated content made with generic templates is named. YouTube: "Channels that use AI in their content remain eligible for monetization" | OBSERVED | summary | https://support.google.com/youtube/answer/1311392 ; https://support.google.com/youtube/blog/356734251 | 16 Dec 2026 |
| F10 | Reused-content policy, unchanged in 2025: not monetisable examples include "content that exclusively features readings of other materials you did not originally create, like text from websites or news feeds". The policy applies channel-wide and "even if you have permission from the original creator" | OBSERVED | summary | https://support.google.com/youtube/answer/1311392 | 16 Dec 2026 |
| F11 | Clarification rolled out 16 Jul 2026: three kinds of inauthentic content cannot be monetised: generic, repetitive or template-based; off-putting or distressing; AI personas on sensitive topics such as health and finance. Channels dedicated to these are removed from the programme "regardless of whether the content is AI-generated or not" | OBSERVED | summary (press, not the policy page) | https://techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos/ ; https://moneywise.com/news/top-stories/youtube-ai-slop-inauthentic-content-monetization-rules | 16 Dec 2026 |
| F12 | Third-party guides say the Help page (as of 30 Oct 2026) lists image slideshows, templated storylines and scrolling text with little narrative as not monetisable | INFERRED (third-party reading) | summary | https://lume-studio.ai/blog/youtube-inauthentic-content-ai-channels and similar guides | 16 Dec 2026 |
| F13 | January 2026: 16-18 large AI-generated channels (reported about 35M subscribers, 4.7B views in total) were terminated; YouTube cited spam policies. Counts differ between outlets | OBSERVED | summary (press) | https://www.ibtimes.co.uk/youtube-cracks-down-ai-generated-content-1800213 ; https://www.techtimes.com/articles/320629/20260715/youtube-wiped-35m-subscribers-over-ai-slop-now-its-judging-your-taste.htm | 16 Dec 2026 |
| F14 | No YouTube announcement dated Sep-Dec 2026 on AI content was found. In April 2026 over 200 groups asked YouTube to ban AI-generated "made for kids" content; that is an advocacy request, not a rule | OBSERVED (absence not proven) | summary | https://www.fortune.com/2026/04/01/ai-slop-200-organizations-letter-youtube-google | 16 Dec 2026 |
| F15 | Disclosure is required for realistic altered or synthetic content. YouTube's examples include "synthetically generating a person's voice to narrate a video" under realistic likeness. Not required: clearly unrealistic or animated content, cloning one's own voice, production help such as scripts. Disclosure alone does not limit audience or eligibility to earn | OBSERVED | summary | https://support.google.com/youtube/answer/14328491 ; https://blog.youtube/news-and-events/disclosing-ai-generated-content/ | 16 Dec 2026 |
| F16 | Whether a stock synthetic narrator that imitates no real person needs the toggle is not settled by any official example found | INFERRED | summary of several guides | https://support.google.com/youtube/answer/14328491 (list is "not complete") | 16 Dec 2026 |
| F17 | Advertiser-friendly guidelines, violence: dead bodies "shown in historical events like wars, as part of an educational video" can earn; graphic bodies in educational or documentary settings earn limited ads; without context, no ads. Documentary or news treatment of sensitive events may earn. Fleeting, non-graphic references to controversial issues are not treated as a focus on them | OBSERVED | summary | https://support.google.com/youtube/answer/6162278 | 16 Dec 2026 |
| F18 | Guideline changelog: Aug 2026 update on depictions of death in educational, documentary or news content; Nov 2026 update that content critiquing ideologies or beliefs may earn while hate or harassment stays ineligible; Mar 2026 tightening on young-looking subjects in distress | OBSERVED (texts of the changes not retrieved) | summary | https://support.google.com/youtube/answer/9725604 | 16 Dec 2026 |
| F19 | Made for kids: personalised ads, comments, cards and end screens, memberships and watermarks are off. Factors include animated characters and "songs or stories for children"; having some factors does not by itself make content made for kids; "animated content that appeals to everyone" is general audience. YouTube may set the audience itself; an unsuccessful appeal leaves the label | OBSERVED | summary | https://support.google.com/youtube/answer/9528076 ; https://support.google.com/youtube/answer/9527654 ; https://support.google.com/youtube/answer/9632097 | 16 Dec 2026 |
| F20 | Shorts: feed ad revenue is pooled, split with music partners by tracks used, allocated by engaged views, and the creator keeps 45% of the allocation | OBSERVED | summary | https://support.google.com/youtube/answer/12504220 | 16 Dec 2026 |
| F21 | Mid-roll ads can be turned on for monetised videos of 8 minutes or longer; automatic slots are placed at natural breaks | OBSERVED | summary | https://support.google.com/youtube/answer/6175006 | 16 Dec 2026 |
| F22 | From 24 Aug 2026 a public view is counted from the first frame for long-form, live, podcasts and Shorts; "engaged views" keeps the older, stricter measure in Studio. YouTube says earnings and eligibility are unaffected. Whether Studio's RPM denominator changed is not stated | OBSERVED | direct (third-party) | https://vidiq.com/blog/post/youtube-view-count-update/ | 16 Dec 2026 |
| F23 | Title and thumbnail A/B tests: up to three variants, winner by watch-time share; public long-form only; not available on made-for-kids videos | OBSERVED | summary | https://support.google.com/youtube/answer/16391400 | 16 Dec 2026 |
| F24 | Multi-language audio: YouTube says creators who uploaded their own dubbed tracks saw, on average, over 25% of watch time from the non-primary language (company-reported, no sample published) | OBSERVED | summary | https://support.google.com/youtube/answer/13338784 | 16 Dec 2026 |
| F25 | Auto-dubbing covers 27 languages. For a Bengali original the only auto-dub target listed is English; a Hindi original can go to Bengali and English; an English original to about 20 languages including Bengali and Hindi. Tracks are marked "auto-dubbed" | OBSERVED | summary | https://support.google.com/youtube/answer/15569972 ; https://blog.youtube/news-and-events/youtube-auto-dubbing-expressive-speech/ | 16 Dec 2026 |
| F26 | YouTube's own guide on moving Shorts viewers to long-form recommends the Related video link and standalone Shorts. It publishes no click-through or conversion rate | OBSERVED | summary | https://blog.youtube/creator-and-artist-stories/youtube-related-videos-traffic-guide/ | 16 Dec 2026 |
| F27 | arXiv 2402.18208 (2024, 250 large creators): long-form views and engagement fell after channels began posting Shorts; the effect was uneven across creator types | OBSERVED | summary | https://arxiv.org/pdf/2402.18208v1 | 16 Dec 2026 |
| F28 | New channels (448,413 created Jan-Jun 2025 that posted ten same-format videos in 90 days): median 30-day views of a long-form upload were 180 (1st), 211 (5th), 272 (10th); the best of the first ten had 1,948. 30.2% of individual long-form videos reached 1,000 views and 10.0% reached 10,000. Channels that quit before ten uploads are excluded | OBSERVED | direct | https://vidiq.com/research/youtube-first-10-videos-study/ | 16 Dec 2026 |

### 2.2 Rates (all third-party; YouTube publishes none)

| # | Claim | Label | How read | Source | Date read |
|---|---|---|---|---|---|
| R1 | Long-form RPM, all niches: median about US$2.30; Education and Science median US$10.22 (P25 US$2.31, P75 US$19.50); Kids US$0.33. 300 client channels, May 2025-May 2026. Median channel monetised 53% of its views | INFERRED (vendor data) | summary | https://air.io/en/air-data-findings/youtube-monetization-statistics-2026 ; https://milx.app/en/guidelines/how-much-does-youtube-pay-per-view | 16 Dec 2026 |
| R2 | Long-form RPM by viewer country (same vendor family): US US$5.13-8.07; UK US$3.12-4.90; India US$0.26-0.41 | INFERRED (vendor data) | summary | https://milx.app/en/guidelines/how-much-does-youtube-pay-per-view | 16 Dec 2026 |
| R3 | Creator-reported payouts collected by a blog: US typical US$9.00 (4-28); UK US$7.50 (3.50-22); India US$0.80 (0.30-2.20). Method not verified | INFERRED (low) | summary | https://www.revenuelab.fyi/youtube-rpm-by-country | 16 Dec 2026 |
| R4 | vidIQ earnings model (Oct 2026), long-form, US audience: History US$3.60-9.60; Book summaries US$3.60-9.60 (both "Education"); Horror stories US$1.50-4.00 ("Entertainment"). Shorts modelled at about 2% of the long-form rate. The page says audiences outside the US mostly earn less | INFERRED (modelled) | direct | https://vidiq.com/youtube-niches/history/ ; https://vidiq.com/youtube-niches/book-summaries/ ; https://vidiq.com/youtube-niches/horror-stories/ | 16 Dec 2026 |
| R5 | vidIQ has no niche page for audiobooks, sleep stories or storytelling (404 on each) | OBSERVED | direct | https://vidiq.com/youtube-niches/ | 16 Dec 2026 |
| R6 | Indian blogs: long-form INR 25-150 or INR 40-250 per 1,000 views; Hindi entertainment US$0.50-1.50 | INFERRED (low) | summary | https://adfox.media/blog/youtube-income-per-1000-views-india/ ; https://brollyacademy.com/youtube-income-per-1000-views/ | 16 Dec 2026 |
| R7 | Sleep or sleep-history: blog estimates US$2-8; one blog states that nobody has published a measured RPM for history, true crime, horror or sleep | INFERRED (low) | summary | https://wickandreel.com/blog/youtube-rpm-by-niche | 16 Dec 2026 |
| R8 | Shorts RPM: India about US$0.01, US about US$0.33 per 1,000 | INFERRED (vendor data) | summary | https://air.io/en/monetization/what-rpm-can-you-expect-from-shorts-in-2026 | 16 Dec 2026 |
| R9 | No measured RPM exists in public for Bengali literary films, Hindi story channels, AI-narrated audiobooks or English-language Indian history | OBSERVED (absence after search) | - | searches of 16 Dec 2026 | 16 Dec 2026 |
| R10 | USD/INR: FBIL reference INR 93.0431 on 4 Dec 2026; market close INR 92.58 on 9 Dec, 92.46 in early trade 10 Dec. The repository records the owner's own rate of INR 92.75 (7 Dec). **Used here: INR 92.5**, the same as the existing model, so the two can be compared; the spread across these sources is under 1% | OBSERVED | summary (republishers, not FBIL); repository file | https://clarityupsc.com/live-economic-data/rupee-dollar/ ; https://nriglobe.com/business/dollar-rupee-rate-december-2026-nri-remittance/ ; `production/audiovisual/rates.json` | 16 Dec 2026 |

### 2.3 Public statistics of reference channels (vidIQ public pages, fetched directly 16 Dec 2026)

"Est. ad revenue" is vidIQ's label for "a modelled estimate, not income reported by the creator or YouTube", for
16 Nov-15 Dec 2026. Views per video per month and the implied rate are **my arithmetic** (INFERRED) on those
OBSERVED figures: 28-day views scaled to 30.4 days, divided by the public video count (which includes Shorts).
Source pattern: `https://vidiq.com/youtube-stats/channel/<handle>/`.

| Channel (handle) | Country set | Subscribers | Videos | Views, 28 days | Views per video per month | vidIQ modelled ad revenue, 30 days | Implied US$ per 1,000 views |
|---|---|---|---|---|---|---|---|
| Mirchi Bangla (@mirchibangla) | India | 3.30M | 6,068 | 41,425,767 | 7,400 | US$7,000 | 0.16 |
| JolChobir Animation (UC1NJ0pma2_HedGm72meZd7w) | India | 265K | 28 | 837,913 | 32,500 | US$160 | 0.18 |
| Radio Milan Audio Story (@radiomilan) | India | 292K | 621 | 1,429,092 | 2,500 | US$250 | 0.16 |
| THRILLER LAND (@thrillerland) | India | 258K | 434 | 1,217,644 | 3,000 | US$210 | 0.16 |
| Jay Vardhan Singh (@jayvardhansingh) | India | 52K | 189 | 306,257 | 1,800 | US$130 | 0.40 |
| Odd Compass (@oddcompass) | US | 412K | 31 | 105,206 | 3,700 | US$390 | 3.46 |
| Greatest AudioBooks (@greatestaudiobooks) | US | 1.02M | 939 | 515,463 | 600 | US$1,900 | 3.44 |
| Pursuit of Wonder (@pursuitofwonder) | not stated | 3.53M | 330 | 3,045,659 | 10,000 | US$7,600 | 2.33 |
| Chloe VS History (@chloevshistory) | not stated | 449K | 71 | 2,801,575 | 42,800 | US$3,900 | 1.30 |
| Sleepless Historian (@sleeplesshistorian) | US | 720K | 384 | 857,107 | 2,400 | shown as "Not monetized" | - |
| গল্প Animated (@golpoanimated) | Bangladesh | 441K | 33 | 806,313 | 26,500 | shown as "Not monetized" | - |

Other points on those pages:

- JolChobir: November 2026 calendar-month views 1,836,550 against 837,913 for the last 28 days, so one month is
  not a run-rate. Its newest film (28 Jul 2026, a translated French classic) has 97.84K views; its top film has
  4.43M. No upload in the last 28 days.
- গল্প Animated: October 2026 shows a change of minus 18.21M views (the page does not explain it; a large removal
  of videos is one possible reading, INFERRED), no uploads and no subscriber gain in 28 days.
- Sleepless Historian: a different tracker, reported in a search summary as of 29 Oct 2026, estimated US$9,798 a
  month for it. vidIQ shows "Not monetized". I found no definition of vidIQ's label and no press report of a
  monetisation action against this channel. **Unresolved; do not read either figure as fact.**
- Median of the eleven "views per video per month" figures: about 3,700. These are established channels with 52K
  to 3.5M subscribers.
- The channel named in `docs/OWNER_TASKS.md` (UCw-UnAXdRzqij8_B2TlgQjQ) returns 404 on vidIQ's public statistics
  page: no public statistics were available for it.
- The vidIQ model appears to price by channel country and category (India-set channels all sit at about US$0.16-0.18
  per 1,000 views, US-set ones at about US$3.4). It is not evidence about who actually watches.

### 2.4 Instagram and Meta

| # | Claim | Label | How read | Source | Date read |
|---|---|---|---|---|---|
| I1 | To be recommended, reels must be 3 minutes or less; use 9:16 video without borders; third-party watermarks reduce recommendation; post original content | OBSERVED | summary | https://creators.instagram.com/blog/instagram-recommendations-eligibility-tips-creators ; https://creators.instagram.com/reels/ | 16 Dec 2026 |
| I2 | Accounts that mostly post unoriginal content are excluded from recommendations; the rule now also covers photos and carousels; eligibility returns when most posts in a 30-day period are original; status is shown in Account Status | OBSERVED | summary | https://creators.instagram.com/blog/rewarding-original-creators-on-instagram ; https://creators.instagram.com/original-content-guidelines | 16 Dec 2026 |
| I3 | Trial reels are shown to non-followers first and can be shared to followers if they do well in 72 hours | OBSERVED | summary | https://creators.instagram.com/blog/instagram-trial-reels | 16 Dec 2026 |
| I4 | Instagram's own advice: hook within the first 3 seconds; the creators with the greatest follower growth post 10 or more reels a month on average (company-reported correlation) | OBSERVED | summary | https://creators.instagram.com/reels/ ; https://creators.instagram.com/blog/the-latest-with-instagram | 16 Dec 2026 |
| I5 | Top ranking signals named by the head of Instagram (Jan 2025): watch time, likes, sends; sends weigh more for non-followers | INFERRED (secondary reports of his words) | summary | https://later.com/blog/instagram-reels-algorithm/ | 16 Dec 2026 |
| I6 | Gifts: professional account, 18+, at least 500 followers, a payout account; India is in the country list; US$0.01 per star | OBSERVED | summary | https://help.instagram.com/738469380549477 | 16 Dec 2026 |
| I7 | Partner Monetization Policies: the creator must reside in an eligible country and may monetise only content they created or were involved in creating | OBSERVED | summary | https://www.facebook.com/help/instagram/512371932629820 ; https://help.instagram.com/2635536099905516 | 16 Dec 2026 |
| I8 | Bonuses: no primary page listing eligible countries was found. Three third-party sources (Oct-Nov 2026) say bonuses are not open to creators in India; one says they are | INFERRED (conflicting, low) | summary | https://rahii.in/blog/instagram-monetization-in-india ; https://influencermetric.in/blog/how-to-monetize-instagram-reels-india | 16 Dec 2026 |
| I9 | 31 Aug 2026: Instagram renamed the "AI creator" label "AI-generated profile" and reduces reach for accounts that do not label an AI-generated profile; using AI to edit or polish does not need the profile label | OBSERVED | summary (press) | https://techcrunch.com/2026/08/31/instagram-puts-new-limits-on-undisclosed-ai-profiles/ | 16 Dec 2026 |
| I10 | A rule dated 2 Dec 2026 under which unlabelled realistic AI content loses recommendation is reported only by blogs that cite no Meta page | INFERRED (unverified) | summary | https://kompozy.io/guides/instagram-facebook-ai-content-labeling-requirements | 16 Dec 2026 |
| I11 | Links in reel captions are not clickable; the profile link is the main outbound path | from memory, unverified | - | - | - |

### 2.5 Repository facts (this session's checkout, read 16 Dec 2026)

| # | Claim | Label | Source |
|---|---|---|---|
| P1 | Settled Modal spend by title in the allowance ledger (sum of the `usd` field, state `settled`): thakurda US$148.83; bharat-crossroads-ch01 US$10.60; bicharak US$4.62; eleven other stills-and-narration titles US$0.89-2.71 each. I did not reconcile the ledger against Modal's own billing | OBSERVED | `production/audiovisual/allowance-ledger.json` |
| P2 | Thakurda's film duration in its record is 1,670 s (27.8 min); its decision log has 576 entries from 5 Dec to 16 Dec 2026, including 60 picks and 7 owner decisions | OBSERVED | `production/audiovisual/thakurda/record.json`, `decisions.jsonl` |
| P3 | `publishing.md` lines 15-16: "YouTube and other social destinations get reels, Shorts and trailers, each pointing to the full film on Maison. Full films are not posted to social platforms." `docs/OWNER_TASKS.md` line 90 records that full episodes are for members | OBSERVED | those files |
| P4 | The 12 Dec strategy and `distribution-strategy.md` plan full films on YouTube ("Launch with three films") | OBSERVED | those files |
| P5 | Narration cost: ElevenLabs Creator is reported at US$22 a month for 100,000-121,000 credits, roughly 100-120 minutes of speech (third-party summaries that disagree with each other) | INFERRED (low) | https://eesel.ai/blog/elevenlabs-pricing ; https://magichour.ai/blog/elevenlabs-pricing (summary, 16 Dec 2026) |

---

## 3. Question 1: can this content earn at all, and what must each upload be?

### 3.1 The honest reading of the rules

- **AI is not the disqualifier** (F9, F11, F15). Similarity, template production and lack of visible original
  contribution are.
- **The exposure the existing plan under-weights is the reused-content clause, not the inauthentic-content one.**
  YouTube's not-monetisable list includes content that "exclusively features readings of other materials you did
  not originally create" (F10), and says permission does not cure it. A public-domain text is, by definition,
  material we did not create. A film whose audio is a faithful reading of Tagore's or Wilde's text and whose
  pictures are generated stills with camera motion sits between two of YouTube's own negative examples: "readings of
  other materials" and "slideshows" (F9, F12). INFERRED: whether our films fall on the right side depends on how
  much of what is on screen and in the script is demonstrably ours. Nobody has tested this for our format; it is
  the first thing to find out.
- **The review is of the channel as a whole** (F8, F10). One weak template series can cost the whole channel.
- **Enforcement is real and uneven** (F11, F13). Two channels in or next to our niche show "Not monetized" on a
  third-party tracker (section 2.3), cause unknown.
- **Public domain solves copyright, not monetisation.** Third-party guides say the same; the policy text says it is
  not a copyright rule (F10). It also does not solve territory: YouTube is global, and public-domain status and our
  clearance are per country.
- **Made for kids** is a per-video (or channel) classification that YouTube can set itself (F19). For Wilde's fairy
  tales and Aesop the listed factors (animated characters, stories for children) are present. A made-for-kids film
  loses personalised ads, comments, end screens and A/B tests (F19, F23); vendor data puts kids RPM at US$0.33 (R1).
- **History with violence** is monetisable when educational or documentary and not graphic (F17, F18). Partition
  material is exposed on three guideline families at once: violence, sensitive events, and hateful or derogatory
  content (communal framing). INFERRED: the treatment, thumbnail and title decide the rating more than the topic.
  Several Tagore stories also turn on suicide, execution or abuse ("from memory, unverified" for the specific
  stories in the queue); where that is the focus, "controversial issues" applies.
- **Shorts** pay nothing below 10M qualified views per 90 days from 1 Feb 2027 (F3). At the house cadence that is
  zero. I agree with the existing model here.
- **Timing.** Unless the channel is in the programme before 1 Feb 2027, plan on 8,000 hours (F2). F7 shows the
  transition cases are unsettled.

### 3.2 Properties every upload needs to stay on the safe side

Each is INFERRED from the rules above; none is a guarantee of acceptance.

1. **An adaptation, not a reading.** A screenplay with our own framing narration, scene selection and a short
   original introduction or afterword (context, why this story, what was changed). The description and credits say
   what Earnalism wrote, directed and edited. Keep the script, storyboard and edit timeline as an evidence pack for
   an appeal (21-day window, F8).
2. **Directed pictures, not a slideshow.** A shot plan with staged motion, cuts on story beats, sound design and
   captions. Still-image stretches over a fixed length are a policy risk as well as a retention risk.
3. **Visible difference from the last several uploads** in title pattern, thumbnail composition, opening and
   structure. A fixed channel ident of a few seconds is fine; a fixed first minute is not.
4. **Not made for kids, and not looking it.** No child-directed title words, nursery-style thumbnails or
   "bedtime story" framing on the main channel. Fairy-tale adaptations either get an explicitly adult framing or
   stay off this channel.
5. **Advertiser-friendly by construction.** No graphic injury or bodies in the thumbnail, title or opening;
   documentary framing for historical violence; no focal depiction of suicide or sexual violence; neutral language
   on communal events. Complete the self-certification honestly for every upload.
6. **Honest AI disclosure.** The house rule (toggle on, specific credits) is harmless and stays (F15, F16).
7. **Rights for every territory where the video is visible**, including the translation and the music.
8. **Eight minutes or longer** for anything meant to earn (F21), with chapters at real scene breaks.
9. **A channel that reads as a publisher run by people:** an About section that says who makes the films and how,
   a human-scale cadence, replies in comments.
10. **No upload that exists only to fill a slot.** The existing "quality before cadence" rule is right.

---

## 4. Question 2: revenue arithmetic

### 4.1 RPM ranges I am prepared to use

RPM here means creator revenue per 1,000 views of long-form video, after YouTube's share, including the Premium
share. **Rates follow the viewer's country and the advertiser category far more than the film's language.** An
English film watched in India earns an Indian rate.

| Viewer geography and niche | Range (US$ per 1,000 views) | Basis | Strength |
|---|---|---|---|
| India or Bangladesh viewers, stories or literature, Bengali or Hindi | 0.16-0.40 typical, up to 0.80 | R2 (0.26-0.41), R3 (0.80 typical, 0.30-2.20), R6, vidIQ model about 0.16-0.18 for four Bengali story channels | Low: no measured figure for this niche |
| India viewers, English education or history | 0.30-1.00 | R3, R6; vidIQ model 0.40 for one Indian history channel | Low |
| US or UK viewers, stories, audiobooks, literature ("entertainment") | 1.50-4.00 | R4 horror stories; vidIQ model 2.3-3.4 for Pursuit of Wonder and Greatest AudioBooks | Low |
| US or UK viewers, history or education | 3.60-9.60, vendor median 10.22 for the whole Education and Science category | R1, R2 (US 5.13-8.07, UK 3.12-4.90), R4 | Low to medium |
| Long-session sleep or audiobook, US or UK viewers | 2-8 (blog estimates only) | R7 | Very low |
| Made-for-kids or kids-adjacent | about 0.33 | R1 | Medium for direction, low for level |
| Shorts | India about 0.01; US about 0.33; modelled at about 2% of long-form | R8, R4 | Low; and zero below the gate (F3) |

Caveat that cuts across every row: these rates were measured on the older, stricter view count. Since 24 Aug 2026
public views count from the first frame (F22). If a public view count is higher than the old count, the same
revenue is spread over more views. No source states the size of the effect or whether Studio's RPM changed its
denominator. I have **not** applied a haircut, because I have no evidence for its size; treat every "views needed"
figure below as a floor on public views.

### 4.2 Three scenarios, explicit arithmetic

Target: INR 9,00,000 / 92.5 = **US$9,729.7 a month**. Shorts revenue is zero in all three (F3). "Tier 1" means
viewers in high-RPM countries (US, UK, Canada, Australia, Singapore and similar). Every input is an assumption
chosen inside the ranges of 4.1. Minutes watched per view are assumptions with no data behind them.

| Input | Conservative | Baseline | Optimistic |
|---|---|---|---|
| RPM, India and Bangladesh viewers | US$0.17 | US$0.33 | US$0.80 |
| RPM, tier-1 viewers | US$2.00 | US$4.00 | US$7.00 |
| Tier-1 share of views | 5% | 15% | 40% |
| Assumed minutes watched per view | 5 | 8 | 12 |

Conservative:
- Blended RPM = 0.95 x 0.17 + 0.05 x 2.00 = 0.1615 + 0.1000 = **US$0.2615** (INR 24.2)
- Views = 9,729.7 / 0.2615 x 1,000 = **37.2M a month** (35.3M India-geo, 1.9M tier-1)
- Watch hours = 37.2M x 5 / 60 = **3.10M hours a month**
- Tier-1 viewers supply 38% of revenue

Baseline:
- Blended RPM = 0.85 x 0.33 + 0.15 x 4.00 = 0.2805 + 0.6000 = **US$0.8805** (INR 81.4)
- Views = 9,729.7 / 0.8805 x 1,000 = **11.05M a month** (9.4M India-geo, 1.66M tier-1)
- Watch hours = 11.05M x 8 / 60 = **1.47M hours a month**
- Tier-1 viewers supply 68% of revenue

Optimistic:
- Blended RPM = 0.60 x 0.80 + 0.40 x 7.00 = 0.48 + 2.80 = **US$3.28** (INR 303)
- Views = 9,729.7 / 3.28 x 1,000 = **2.97M a month** (1.78M India-geo, 1.19M tier-1)
- Watch hours = 2.97M x 12 / 60 = **0.59M hours a month**
- Tier-1 viewers supply 85% of revenue

**Translation into catalogue and uploads.** Monthly views = catalogue size x average views per video per month
(new uploads and old ones averaged together). Three yardsticks from section 2.3: 3,700 (the median of eleven
established reference channels), 10,000 (Pursuit of Wonder), 30,000 (JolChobir, the best case in our niche, with
human voices, school-syllabus demand and five years). Uploads per month are what builds that catalogue in 36
months, ignoring ramp-up and decay.

| Scenario | Views a month | Catalogue at 3,700 per video | at 10,000 | at 30,000 | Uploads a month over 36 months (3,700 / 10,000 / 30,000) |
|---|---|---|---|---|---|
| Conservative | 37.2M | 10,056 | 3,721 | 1,240 | 279 / 103 / 34 |
| Baseline | 11.05M | 2,987 | 1,105 | 368 | 83 / 31 / 10 |
| Optimistic | 2.97M | 802 | 297 | 99 | 22 / 8 / 2.7 |

Reading: only the optimistic row at JolChobir-level per-film performance (99 films, 2.7 a month for three years)
is near the approved cadence of one film every two weeks. Every other cell needs an upload rate at which the
"mass-produced" policy risk and the quality bar both bind. The conservative scenario is not reachable by this
channel at any cadence.

**Share that must come from high-RPM geographies.** At the baseline rates (US$0.33 and US$4.00), for a given total:

| Total views a month | Blended RPM needed | Tier-1 share of views needed |
|---|---|---|
| 2M | US$4.86 (INR 450) | not reachable (over 100%) |
| 3M | US$3.24 (INR 300) | 79% |
| 5M | US$1.95 (INR 180) | 44% |
| 7.4M | US$1.31 (INR 122) | 27% |
| 10M | US$0.97 (INR 90) | 17.5% |
| 20M | US$0.49 (INR 45) | 4.3% |
| 29.5M | US$0.33 (INR 31) | 0% |

**The 8,000-hour gate (F2).** 8,000 hours is 120,000 views at 4 minutes watched, 60,000 at 8, 40,000 at 12. Set
that against F28: a median new long-form upload gets 180-272 views in 30 days. Twenty-six films at 272 views and 8
minutes is about 940 hours. INFERRED: on a median new-channel trajectory the gate is not reached in the first year;
it takes at least one film in the top tenth of new-channel outcomes (10,000 views or more in 30 days, F28).

**Intermediate ladder at the baseline blended rate (INR 81.4):** INR 10,000 a month needs about 123,000 views a
month; INR 1 lakh needs about 1.23M; INR 9 lakh needs 11.05M.

### 4.3 Where I disagree with the existing model, exactly

Agreements first: the exchange rate; Shorts planned at zero; Instagram at zero; the Bengali band (their
INR 15/35/70, mine INR 16/31/74); "multi-year, not first-year"; Premium inside RPM; nothing is a forecast.

| # | Existing model | My position | Why |
|---|---|---|---|
| D1 | An "English long-form" line at INR 140/325/650 (US$1.51/3.51/7.03), described as "mixed or US-heavy" | RPM belongs to viewer geography, not language. A blended US$3.51 needs roughly 60-87% of English-line viewers in tier-1 countries (87% at tier-1 US$4.00 and India US$0.33; 60% at US$5.50 and US$0.50) | The series that is supposed to carry this line is Indian history. Nothing shows its audience would be mostly outside India. The only English Indian-history reference with a US country setting (Odd Compass, 412K subscribers) had 105,206 views in 28 days in total. Their mix C baseline (3.8M views, 2.6M of them English) is, in my parametrisation, an optimistic case, not a baseline. Their baseline mixes B and C give 7.4M and 3.8M views; mine gives 11.05M |
| D2 | Peer yardstick: one channel (JolChobir), 0.75M views a month, 26,786 views per video per month; table 5 expresses needs as multiples of it | JolChobir is the best case in the set, not the typical one. The median of eleven reference channels is about 3,700 views per video per month. JolChobir's own month varies from 0.84M (last 28 days) to 1.84M (November) | Using the top of the distribution as the unit understates the catalogue needed by roughly seven to eight times. "2.6x peer" in table 5 reads as within reach; it is about 19x the median reference |
| D3 | Policy risk is a table row with qualitative mitigations; acceptance is "unknown" | It is a binary gate that should sit in the arithmetic: revenue = P(accepted and stays accepted) x views x RPM. The specific exposure is the reused-content "readings of other materials" clause plus the slideshow example, which the existing documents do not quote | The plan's mitigation (each film differs from the others) answers the inauthentic-content test. It does not answer "what did you add to a text you did not write" |
| D4 | No cost side | Revenue is not income. The ledger shows US$148.83 for one cinematic film and US$1-5 for stills films (P1) | A model that sizes views without sizing the cost of the films that earn them cannot say whether the target is worth pursuing |
| D5 | Vendor RPMs applied to public view counts with no adjustment | Since 24 Aug 2026 public views count from the first frame (F22). The vendor RPM data mostly pre-dates that. Size of effect unknown; the model's view counts are therefore floors | `audience-evidence.md` records the confounder; the revenue model does not carry it |
| D6 | Watch-hour gate shown as views needed (table 6) with no base rate | Add the new-channel base rate (F28): median 180-272 views per long-form upload at 30 days | Without a base rate the gate looks like a formality |
| D7 | Assumes full films are on YouTube | The repository's own publishing rule says they are not (P3 against P4) | If only reels, Shorts and trailers go to YouTube, YouTube ad revenue is zero under the Shorts gate. This needs one owner sentence before anything else |
| D8 | Kids risk priced as a stress case on the English line | Agree on size; disagree on handling: remove the cause (fairy tales on the main channel) instead of modelling it | A made-for-kids override also removes end screens, comments and A/B tests (F19, F23), which the growth plan depends on |

---

## 5. Question 3: format and language portfolio

All INFERRED unless a fact number is cited.

**What the arithmetic says.** Bengali and Hindi views are cheap to imagine and nearly worthless per view: at
US$0.33, a film with JolChobir-level evergreen demand (30,000 views a month) earns about US$10 (INR 916) a month.
Tier-1 views at US$4 are worth twelve times as much. The goal is therefore a geography problem. The realistic
tier-1 products this pipeline can make are English long-form history and English literary adaptations.

**Durations.**

| Format | Earning logic | Evidence | Risk |
|---|---|---|---|
| 8-15 min | Clears the mid-roll threshold (F21); cheapest test of a title | No public RPM-by-length data for this niche | Few ad slots; low watch hours per view |
| 20-40 min | Most watch hours per production hour for narrated documentary; several natural mid-roll breaks; matches the reference channels that grow (fern median 28 min in `audience-evidence.md` E18) | Indirect | Retention must hold; long stills stretches will not |
| 60 min and over (complete story, omnibus, sleep-style) | Long sessions, most ad slots per view, strong for the 8,000-hour gate | Blog estimates only (R7); Mirchi Bangla and Radio Milan show the demand for hour-plus Bengali audio stories (section 2.3) | This is the genre most associated with AI mass production (F13; the 2025 "boring history" coverage). The two long-session or animated-story channels in my sample show "Not monetized". The house rule also keeps audiobooks off the film feed |

My ranking for this goal: 20-40 minute English history films first; complete-story Bengali and English literary
films of 15-30 minutes second; a small number of 60-minute-plus omnibus editions assembled from finished films with
new connective material third (they add watch hours at almost no production cost, but each must add something, and
there should be few of them). I would not build a sleep-story line: highest policy exposure, most crowded, and the
viewer is asleep.

**Do Shorts convert to long-form viewers?** Not shown. YouTube's own guide gives no rate (F26). The one academic
study found long-form views fell after Shorts adoption among large creators (F27). Vendor studies point both ways
and are not independent. The repository's own matrix shows pointer Shorts on Bengali audio channels getting a few
hundred views. With the revenue gate (F3), Shorts are a small discovery and brand expense. I would not fix "two per
film"; I would make one standalone Short per film, link it with Related video, and read Studio's "Shorts feed"
traffic into the long film before making more.

**Multi-language audio.** This is the cheapest lever in the portfolio and the plan under-uses it.
- One upload with Bengali, English and Hindi audio tracks concentrates views, watch hours and comments on one video
  instead of three, and avoids near-duplicate uploads, which is exactly what the inauthentic-content policy
  dislikes.
- Use our own dubbed tracks, not auto-dubbing. Auto-dub from a Bengali original reaches English only (F25), and a
  literary text deserves a controlled translation and voice.
- YouTube's "over 25% of watch time from the non-primary language" (F24) is a company-reported average of creators
  who chose to do it. It is not a forecast for us.
- Limits: the rate follows the viewer's country, so a Hindi track adds volume at Indian rates, not rate. An English
  track earns tier-1 rates only if tier-1 viewers find the film, which needs an English title, thumbnail without
  Bengali lettering and a topic that travels. Translation rights and territory clearance apply per language.

**Mid-roll and long sessions.** Eligibility at 8 minutes (F21). No public data links length to RPM for our niches.
Treat "longer earns more per view" as a hypothesis to measure by length band.

**Evergreen against trend.** The catalogue's value is evergreen search demand: JolChobir earned 0.84-1.84M views a
month with no upload in 28 days (section 2.3). The same data shows the limit: its newest films are far below its old
ones, and a 939-video public-domain audiobook channel averages about 600 views per video per month. Evergreen means
slow, not free. Seasonal demand (exam calendars, anniversaries, Partition remembrance in August) is the only "trend"
worth planning for; news-driven topics do not fit the production lead time.

**One channel, three promises.** The brief fixes one channel. Bengali literary films, English fairy-tale
adaptations and English history documentaries are three audiences and three advertiser categories. The existing
evidence file already finds off-promise uploads are the weakest on five channels (P5 there). Audio tracks let the
literary line stay one promise in three languages. The history series still shares a feed with it, and the
channel-as-a-whole review (F8) means each line carries the others' policy risk. That is a cost of the one-channel
constraint the plan should state.

---

## 6. Question 4: production economics

**Costs observed in the repository (P1, P2), not estimates:**

| Film type | GPU spend (Modal, settled) | Length | GPU cost per finished minute |
|---|---|---|---|
| Stills, narration, camera motion (bicharak) | US$4.62 | about 21 min | about US$0.22 |
| Eleven other stills titles | US$0.89-2.71 each | - | - |
| Cinematic with animated shots and re-rolls (thakurda) | US$148.83 | 27.8 min | about US$5.35 |
| English history chapter so far (bharat-crossroads ch01) | US$10.60 | not finished | - |

Add narration: open TTS is inside those figures; ElevenLabs at Creator pricing is roughly US$0.18-0.22 a minute
(P5, low confidence), so US$5-6 for a 28-minute film. Add owner time, which no ledger records. The brief's
"US$5-10 of GPU plus several hours of owner review" describes the stills route. It does not describe Thakurda.

**Break-even views per film (lifetime), cost divided by RPM:**

| Fully loaded cost of one film | at US$0.17 | at US$0.33 | at US$0.80 | at US$4.00 |
|---|---|---|---|---|
| US$10 (stills film, GPU only) | 58,800 | 30,300 | 12,500 | 2,500 |
| US$70 (US$10 GPU and narration plus 4 owner hours valued at US$15) | 411,800 | 212,100 | 87,500 | 17,500 |
| US$149 (Thakurda GPU only) | 876,500 | 451,500 | 186,300 | 37,300 |
| US$299 (Thakurda GPU plus 10 owner hours at US$15) | 1,758,800 | 906,100 | 373,800 | 74,800 |

The US$15 hourly value is an illustration; the owner should substitute their own. For scale: JolChobir's median
film has 539K lifetime views after years (growth strategy design, section 2.1).

**What makes each scenario sustainable.**

| | Conservative | Baseline | Optimistic |
|---|---|---|---|
| Views a month | 37.2M | 11.05M | 2.97M |
| Films needed (at 10,000 views per film per month) | 3,721 | 1,105 | 297 |
| Films a month over 36 months | 103 | 31 | 8 |
| Owner hours per film that fit 40 owner hours a month | 0.4 | 1.3 | 5 |
| Cost per finished minute that keeps GPU and voice under 10% of target revenue (US$973 a month, 25-minute films) | US$0.38 | US$1.26 | US$4.86 |
| Verdict | Not a business this pipeline can run | Needs a second reviewer and near-autonomous quality control; collides with the mass-production policy | The only one compatible with a human-scale channel, and it needs 40% tier-1 viewers |

**Where the bottleneck is, in order (INFERRED):**

1. **Demand per film.** Three orders of magnitude separate a median new-channel upload (F28) from what the target
   needs per film. No amount of production quality substitutes for choosing titles people already look for.
2. **Policy acceptance.** Binary, channel-wide, unpredictable, and it arrives late (after 8,000 hours).
3. **Owner attention.** 576 logged decisions and repeated owner interventions for one film (P2). At eight films a
   month this is the binding production constraint; compute is not.
4. **Rights and territory.** Translations, six-region clearance against a global platform, and Bangladesh, where
   the largest Bengali audience for these titles is reported to be.
5. **Ideas and titles.** The public-domain canon with real search demand in any one language is finite.
6. **Compute.** The least binding in capacity. It is a unit-economics problem only when a film is made the
   cinematic way for an audience that pays US$0.33 per 1,000 views.

---

## 7. Question 5: the entrepreneur's criticism

### 7.1 What is wishful

- That an English line will be "US-heavy" (D1).
- That the best peer is the yardstick (D2).
- That differing from our own previous film is what the Partner Programme review asks (D3).
- That a quality-gated cinematic film is worth US$149 and eleven days when its likely audience pays INR 31 per
  1,000 views (section 6).
- That two Shorts per film do anything measurable. The rule is a ritual until Studio shows clicks to the film.
- That "our first ten uploads are the test" is a test. With no pre-set bar tied to the target, ten uploads will be
  read as encouraging whatever they show. The existing decision rules choose between formats; none says when to stop.
- That more documents reduce risk. There are five strategy documents and no published film.

### 7.2 What is missing

- One owner decision on whether full films go to YouTube at all (D7).
- A cost side and a break-even per film type.
- A demand model: which titles, in which language, have search demand and thin supply. The existing demand record
  is "optional and advisory, and it never blocks a title".
- A tier-1 audience hypothesis: which specific films a viewer in the US or UK would search for or be recommended.
- An early, cheap test of Partner Programme acceptance, and a plan for rejection.
- Advertiser-friendly and made-for-kids checks before a title is commissioned, not at upload.
- Geography in the measurement plan. The 28-day reading lists CTR, retention and traffic source but not viewer
  country, which is the variable the revenue depends on most.
- A seasonal calendar.
- Kill criteria.

### 7.3 What I would cut

- The cinematic animated-shot route for Bengali-audience films, until a stills version of the same title has shown
  demand. Animate winners, not candidates.
- Fairy-tale adaptations (Wilde, Aesop) on the main channel: kids-classification risk, crowded supply, and the
  existing evidence already marks translated classics as likely under-performers on a Bengali feed.
- The fixed two-Shorts rule and every pointer Short.
- Parallel language uploads of the same film; use audio tracks.
- Any expectation of Instagram traffic or income (section 8).
- Further revenue modelling until Studio data exists.

### 7.4 The single metric for the first ten uploads

**Qualified long-form watch hours per upload at day 28, with its share from tier-1 countries.**

It is the product of reach and retention; it is the unit of the 8,000-hour gate; mid-roll revenue scales with it;
and split by country it is the earliest reading of the one assumption the target rests on. CTR, 30-second retention
and average percentage viewed are diagnostics for why it is high or low, not the metric.

Reference points (INFERRED from F28 at an assumed 8 minutes watched): a median new-channel upload is about 30 hours
at day 28 (about 225 views); a top-decile one is about 1,300 hours (10,000 views). Reaching 8,000 hours in a year
with 26 films needs an average of about 300 hours per film over the year.

### 7.5 Kill criteria (set now, before the first upload)

| # | Trigger | Action |
|---|---|---|
| K1 | The owner confirms full films stay on Maison only | Drop the YouTube ad-revenue target; it cannot be met by trailers and Shorts |
| K2 | After ten long-form uploads and 90 days: the best film is under 2,000 views at day 28 **and** the median is under 300 | The channel is on the median new-channel path (F28). Stop producing in this format; change topic selection and packaging before any further spend |
| K3 | Six months after launch with at least 12 films: under 1,000 cumulative qualified watch hours | The 8,000-hour gate is more than two years away at this rate. Restate the goal as audience-building for Maison, not ad revenue |
| K4 | After ten English uploads: tier-1 share of English-line views under 20% | The high-RPM route is closed for this content. At 100% India-geo the target needs about 29M views a month. Abandon the ads-only target |
| K5 | Partner Programme application rejected for reused or inauthentic content, and rejected again after a reworked reapplication (30 then 90 days, F8) | Stop treating ads as a revenue line for this format |
| K6 | Any film set as made for kids by YouTube and the appeal fails | Remove that line from the channel |
| K7 | After three full months in the programme: measured blended RPM under INR 25 with tier-1 share under 5% | This is the conservative scenario (37M views). Stop |
| K8 | For three consecutive films: fully loaded cost exceeds the film's projected 24-month revenue at measured rates | Cut that film type's cost by an order of magnitude or stop making it |

### 7.6 Capabilities the production skill needs that a quality-gates pipeline lacks

A quality gate asks "is this film good enough to release". The goal needs the skill to ask "is this the right film,
will anyone click it, will they stay, will it be paid, and what did the last one teach us". Each capability below
has a measure.

| Capability | What it does | How to measure it |
|---|---|---|
| Demand-aware title selection, as a gate | Scores each candidate before commissioning: search demand in each language, existing supply and its age, tier-1 travel, seasonality, rights across territories, kids and advertiser risk | Rank correlation between the pre-commission score and day-28 watch hours; share of day-28 views from YouTube search; share of films above the channel's same-age median |
| Originality evidence | Makes the human contribution visible and recorded: adaptation script with a diff against the source text, original framing narration, direction notes, credits; a similarity check against the last N uploads on title pattern, thumbnail layout, opening and structure | Share of script words that are ours; similarity score against the previous five uploads; Partner Programme outcome; count of reused or inauthentic notices (target zero) |
| Packaging tests | Three titles and three thumbnails through YouTube's own A/B test on every long-form upload (F23), with a written hypothesis per variant | Watch-time share by variant; impressions CTR against the same-age channel median; share of hypotheses confirmed over time |
| Retention-driven structure | Maps Studio's retention curve back to scene and shot IDs and feeds the next script: where viewers leave, which devices hold | 30-second retention; average percentage viewed; drop-off per scene; change in both after a structural rule is adopted |
| Catalogue analytics | A cohort table per film: views, watch hours, traffic source, viewer country and (later) revenue, by month since release | Views per film per month at months 2-12; decay half-life; tier-1 share; revenue per production dollar and per owner hour |
| Monetisation preflight | Predicts the advertiser-friendly rating and kids risk from the script, title and thumbnail before production; prepares the self-certification | Share of uploads with full ads; number of limited-ad or kids overrides; disagreement rate between our prediction and YouTube's rating |
| Language multiplication | Produces reviewed audio tracks and localised titles and descriptions for one upload | Watch-time share by audio language and by country; incremental watch hours per added track against its cost |
| Staged spend | A cheap first version of every title; upgrade (animated shots, re-score, omnibus) only for films that clear a demand bar | Cost and owner minutes per finished minute by stage; share of total spend that went to top-quartile films |
| Series and session design | A stated promise per series, an end screen and playlist that lead to a specific next film | Views per viewer; end-screen click rate; share of watch time inside playlists; returning viewers |
| Experiment registry | Pre-registered tests with sample sizes and stop rules (the existing X1-X6 are a good start) | Tests completed against tests started; decisions changed by a result |

---

## 8. Question 6: Instagram

**Realistic role (INFERRED):** discovery among non-followers and brand presence for the literary and history
identity. Not a revenue line and not a dependable traffic source.

- **Discovery:** reels of 3 minutes or less are eligible for recommendation (I1); trial reels let a hook be tested
  on non-followers before followers see it (I3). This is the one Meta feature that matches the skill's
  experimental habit.
- **Brand:** quote cards and carousels made from the films. They are now judged for originality too (I2), which
  favours us, since everything is our own.
- **Traffic:** weak by design. Caption links are not clickable (I11, from memory, unverified), so the path is
  profile link, then YouTube. Measure it in YouTube Studio's external traffic sources and the profile link's own
  clicks. Assume zero until measured.

**Formats that fit literary, history and education content under Meta's own guidance:**
- A reel that is a complete scene or a single surprising fact with the hook in the first 3 seconds (I4), 9:16,
  no borders, no other app's watermark (I1), cut from our own footage (I2).
- One line worth sending to a friend; sends are reported as the leading signal for non-followers (I5, secondary).
- Carousels of the book's own words over our stills.
- Trial reels for hook variants (I3).
- Label AI honestly at post and profile level; unlabelled AI profiles lose reach (I9); the reported December 2026
  rule is unverified (I10).

**What not to expect:**
- No bonus income. No primary page shows bonuses open to an Indian account, and most third-party sources say they
  are not (I8).
- No per-view pay or ad revenue share on reels in India (third-party; no primary page found).
- Gifts exist for Indian creators at 500 followers (I6). For a narrated-film account this is pocket change and
  should be planned at zero.
- No transfer of YouTube findings. Instagram needs its own reading: sends per reach and watch time.
- Instagram's "10 or more reels a month" (I4) is a correlation in the company's own data. It is not a reason to
  produce filler.

Effort cap I would set: Instagram gets cuts that already exist from the film, at no more than about a tenth of the
hours a film takes.

---

## 9. Ranked requirements for the production system

Ranked by how much each bears on reaching any ad revenue at all, then on the size of it.

| Rank | Requirement | Why | How measured | Evidence strength |
|---|---|---|---|---|
| 1 | Settle whether full films are published on YouTube, and record it in one place | The repository's publishing rule and its growth strategy contradict each other (P3, P4). With trailers and Shorts only, ad revenue is zero (F3) | One owner decision recorded; `publishing.md` and `distribution-strategy.md` agree | High (repository text; YouTube rule via summary) |
| 2 | Originality evidence on every film: adaptation not reading, directed pictures not slideshow, visible human credits, similarity check against recent uploads | YouTube's negative examples describe our nearest failure mode (F9, F10, F12); review is channel-wide (F8); enforcement is active (F11, F13) | Share of script that is ours; similarity score; zero policy notices; Partner Programme decision | High for the rule, low for how our films will be judged |
| 3 | Demand-aware title selection as a blocking gate, including a tier-1 travel score | Views per film is the largest unknown and the largest lever; the median new-channel upload gets a few hundred views (F28); rates differ about twelvefold by viewer country (4.1) | Score-to-outcome rank correlation; search share of views; tier-1 share of watch hours | Medium |
| 4 | Catalogue analytics with viewer country and watch hours per film at day 28 as the headline | The target rests on geography and watch hours; neither is in the current 28-day reading | The cohort table exists and is filled for every film; tier-1 share reported monthly | High as a measurement need |
| 5 | Staged spend: a stills-route first version of every title; animated shots only for proven titles | Ledger: US$148.83 against US$1-5 per film (P1); break-even at India rates is 450K-900K views for the cinematic route | US$ and owner minutes per finished minute by stage; share of spend on top-quartile films | High (own ledger) for cost; medium for the rule |
| 6 | Monetisation preflight for advertiser-friendly rating and made-for-kids risk before commissioning | A limited-ads or kids outcome removes most of a film's revenue and several growth features (F17-F19, F23) | Share of uploads with full ads; overrides; prediction accuracy | High for the rules |
| 7 | Multi-language audio tracks on one upload (Bengali, English, Hindi) with localised titles | Adds reach without near-duplicate uploads; company-reported average of over 25% watch time from the non-primary language (F24) | Watch-time share by track and country; incremental hours per track | Medium (company-reported, self-selected) |
| 8 | Packaging tests on every long-form upload | Native tool exists and decides by watch-time share (F23); packaging is the cheapest thing to change after release | Variant watch-time share; CTR against same-age median | Medium for the tool, low for effect size in our niche |
| 9 | Retention-driven structure with feedback from Studio's curve to scene IDs | Watch hours per view drive both the gate and mid-roll revenue (F21); stills-heavy films are at risk | 30-second retention; average percentage viewed; per-scene drop-off | Medium |
| 10 | A 20-40 minute English history line and a few omnibus editions as the watch-hour and tier-1 engines | Highest plausible RPM band (R1, R4) and most hours per upload | Watch hours per upload; RPM by length band once monetised | Low to medium (modelled rates; no measured niche data) |
| 11 | Owner-time accounting and a second reviewer or sampled review above about four films a month | One film generated 576 logged decisions (P2); owner attention binds before compute | Owner minutes per finished minute; lead time per film | High (own log) |
| 12 | Kill criteria adopted before launch (7.5) | Without them ten uploads cannot fail | Criteria recorded with dates; each checked on schedule | High as a discipline, by construction |
| 13 | Shorts and reels as low-cost standalone cuts, sized by measured clicks to the film | Zero revenue below the gate (F3); conversion unproven (F26, F27) | Shorts-feed traffic into long films; related-video clicks; sends per reach on Instagram | Low |

---

## 10. Open questions only the channel's own analytics can answer

1. Where do viewers of each line live? Tier-1 share of views and of watch hours, per film and per audio track.
2. Average view duration and average percentage viewed by length band (8-15, 20-40, 60 and over) and by route
   (stills against animated shots).
3. Does an animated-shot film hold viewers measurably longer than a stills film of the same story? This decides
   whether the cinematic route is ever worth its cost.
4. Measured RPM by viewer country, by line and by length band, three full months after acceptance. Also whether
   Studio's RPM is per public view or per engaged view after the August 2026 change.
5. Traffic sources: what share comes from search, and for which queries? This validates or kills title selection.
6. Views per film per month at months 2 to 12: is there an evergreen tail, and how fast does it decay?
7. Do Shorts send anyone to the film? Related-video clicks and Shorts-feed traffic into long-form.
8. Does a second or third audio track add watch hours, or only move them?
9. The advertiser-friendly rating YouTube gives the Partition and darker literary films.
10. Whether YouTube ever sets a film's audience to made for kids.
11. The Partner Programme decision itself, and the reason given if it is a refusal.
12. Returning viewers and subscribers per 1,000 views by line: is this one audience or three?
13. On Instagram: sends per reach, average watch time, profile link clicks, and YouTube's external traffic from
    Instagram.

And three that analytics cannot answer but the owner can, today:

- Are full films published on YouTube (D7)?
- Is the channel already in, or about to apply to, the Partner Programme before 1 Feb 2027?
- Will the films be visible in Bangladesh and other countries outside the six active regions?

---

## 11. Limits of this review

- No primary YouTube or Meta page was opened; all are summaries. Re-read F1-F27 and I1-I10 at source.
- All rates are third-party. The reference-channel revenue figures are one vendor's model.
- The eleven reference channels were chosen because they appear in the repository's evidence or are obvious
  comparables. They are not a sample.
- Minutes watched per view, the US$15 owner hour and the scenario inputs are assumptions.
- The ledger total for Thakurda was not reconciled with Modal's billing.
- Nothing was watched; no film of ours or anyone's was assessed for quality.
- Nothing in the repository was changed. No paid lookup, generation or account action was made.
