# Launch kit: films to Founding Pass (prepared 7 December 2026)

Status: **draft for owner review. Nothing here is published, sent, charged or posted.** It prepares the
sequence agreed in the 7 December strategy discussion: the two films (Thakurda, Bharat chapter 1) bring
viewers to a Maison title page, the free sign-up collects them, and the Founding Pass is offered first to
people the owner already knows. Prices, markets and the Pass design are the approved ones in
`docs/superpowers/specs/2026-11-28-paying-accounts-in-us-gb-design.md` and
`docs/PAYMENTS_GO_LIVE_OWNER_CHECKLIST.md`; this kit invents none.

## 0. What this kit cannot promise

- No audience is verified. vidIQ shows no connected YouTube channel for the owner's account (checked 7 Dec,
  0 credits). Every number in the tripwires below is a decision line, not a forecast.
- Revenue figures are judgement from general benchmarks, not measurements. The only honest outcome claim is
  "first paying stranger within 30 days: about 35-40%, ₹10,000 a month by day 90: about 10-15%".
- The kit works only if something purchasable exists (section 1, gate G2).

## 1. Gates: nothing is announced until all hold

| Gate | What must be true | Who confirms |
|---|---|---|
| G1 Film | The film is finished, passed QC, and its sign-offs match its final script (`scripts_sha256`). Bharat chapter 1 also needs its own fact-check and rights sign-off. | Owner (sign-offs), reviewer (fact-check) |
| G2 Something to buy or join | The title page the film links to is released in India (and, for US/GB, in those regions), with exact-edition clearance for every active region the policy requires. The founding offers stay inactive until 8 audio titles and merchant approval exist. Count the cleared titles before claiming anything. | Owner (publication), Claude (count) |
| G3 Honest price wording | While `MAISON_FREE_ACCESS=true` the page says Free, with the planned ₹99 a month and ₹999 a year struck through and labelled as planned amounts. Pass copy is not changed until free access ends. | Owner (switch), Claude (copy check) |
| G4 Payments live | Razorpay live sign-off, one real small purchase and one real refund checked (checklist section 5), then India opened in `MAISON_PAID_MARKETS`. | Owner (KYC, sign-off), Claude (qualification) |
| G5 Disclosure | The film's AI-narration and generated-imagery disclosure is set the way YouTube's current policy requires (belief: verify in YouTube Studio's altered or synthetic content setting before publishing). Adults only; no child data. | Owner |

## 2. Sequence (T0 = the day the first film is published by the owner)

| When | Step | Owner | Claude |
|---|---|---|---|
| Now (T-14 or earlier) | Start Razorpay KYC and the merchant entity record. It has an external waiting time and is the one step that cannot be rushed later. | yes | prepares the entity-config request |
| T-10 | List the people you will invite first: a plain list kept outside the repository (never in a link, never committed). | yes | none |
| T-7 | Confirm gates G1 to G3 for each film. Decide the India switch date for free access. | yes | counts cleared titles, checks Pass-page copy against `web/test_pass_page.py` rules |
| T-3 | Generate the tagged links (section 4), the YouTube description, the pinned comment. | approves | generates |
| T0 | Publish the film. Post the pinned comment. Send the warm-network message (section 6) to the first group only. | yes | none |
| T+1 to T+7 | Read the weekly numbers (section 7). Reply to every comment by hand. | yes | fills the tracking sheet from the funnel report |
| T+7 | Retention check (eav `retention`): if the first 30 seconds lose more than the film's plan assumed, re-cut the opening before making anything new. | decides | produces the cut list |
| T+30 | Tripwire 1 (section 7). | decides | reports |
| T+60 | Tripwire 2. | decides | reports |
| T+90 | Full review: keep, change or stop. | decides | reports |

## 3. Copy: two modes. Use the mode that is true on the day

**Mode A: free access on (today).** The page shows Free. Do not write "subscribe" or "pay".

- Film end card, spoken (about 8 seconds): "If you enjoyed this, the full story is free to read and listen to
  on Earnalism. The link is below."
- Film end card, on screen: "Read and listen free: theearnalism.com. Link in the description."
- Description block:
  "Read and listen to the full story on Earnalism, free for members in India, the United States and the
  United Kingdom: <tagged link>. Earnalism Pass: planned ₹99 a month (not yet charged). Founding members
  will keep their price for as long as they stay a member."
  Keep the last sentence only if the founding offer is shown on the page that day.
- Pinned comment: "The full story is on Earnalism: <tagged link>. Tell me which chapter you want as the next
  film."

**Mode B: payments live in a market and free access ended there.** Use the wording the Pass page itself
shows. The founding line is the design's own sentence: "Founding member: your price stays the same for as
long as you stay a member." Prices only as decided: India ₹99 a month or ₹999 a year; US $3.99 a month or
$39 a year; UK £3.49 a month or £34 a year (tax-inclusive). No other price is stated anywhere.

**Rules that apply to every line (from the Pass-page tests and the social-media skill):**
no countdown, no pre-ticked box, no invented counts, reviews, results or urgency, no "limited spots", no
claim about how many members exist. Quotes only as exact words from the book. English films carry English
copy only. Scarcity is allowed only where it is literally true: the price lock for founding members.

## 4. Links and the film description

Every outbound link points at a title page and carries three tags (`docs/CAMPAIGN_LINKS.md`):
`utm_source=youtube`, `utm_campaign=<title-slug>`, `utm_content=<asset>` (for example `film`, `end-card`,
`pinned-comment`, `warm-network`). Use `whatsapp` or `newsletter` as the source for the warm-network
messages so the funnel report can split them from YouTube.

Generate a link (the edition UUID comes from the Maison title page; do not guess it):

```bash
cd skills/earnalism-audiovisual/software
python3 -c "from eav.social import campaign_url as c; print(c('https://theearnalism.com','<edition-uuid>','<title-slug>','youtube','film'))"
```

The film's own description, chapters and tags are built by `eav social` from the film's final cues; check
its output against the Mode A or Mode B text above before the owner pastes it.

## 5. What the page must do for a visitor (checks, not new design)

The Pass page and title page are the Web lane's. Before T0, Claude checks that: the cancel link is one step
from the account; no countdown; no pre-ticked box; every price comparison has a source link; the planned
price is labelled planned while free access is on. Any change goes to that lane as an interface request.

## 6. Warm-network message (first group only; the owner sends it, one to one or a small list)

"I made two short films from the stories I have been working on, and the full stories are on Earnalism:
<tagged link>. It is free to read and listen right now. If you like it, tell me what you would pay for, and
which story you want next. I am keeping the first Founding Pass price (₹99 a month) for anyone who joins
early, for as long as they stay."

Send only after G2 and G3 hold. Do not message people who have not asked to hear from you in the region's
rules; the lists stay outside the repository (leads go only under `.local/`, which git ignores).

## 7. Measurement and tripwires

The funnel counts, in order: signed up, verified, started reading, completed a story, Pass started
(`python manage.py funnel_report --weeks 8 --by-campaign`). Any count under 5 prints as `<5`; the weekly
sheet keeps that mark and never replaces it with a guess. The template is `docs/launch-tracking-template.csv`.
Views and retention come from YouTube Studio (or vidIQ once a channel is connected).

| Tripwire | Line | If crossed |
|---|---|---|
| Day 30: sign-ups | fewer than 50 from all sources | Stop publishing new films. Review the title page, the opening 30 seconds and the call to action. Propose another path to the owner. |
| Day 30: payments | the first stranger has not paid once payments are live | Check checkout end to end (a real purchase and refund) before changing price. |
| Day 60: payments | no paying stranger | Stop and propose a different revenue path. |
| Any week | a refund request, a payment dispute or a complaint about a claim in a film | Pause outbound posts, handle it, then continue. |
| Cost | cumulative production spend above total revenue by more than the owner's stated limit | Owner decides; no new spend without the applicable authority. |

## 8. Failure register (kept short; each has a check and an answer)

| Failure | Check | Answer |
|---|---|---|
| No audience | Owner states channel size and network size. | Treat the first 90 days as audience building; do not forecast revenue. |
| The film points at nothing | Gate G2. | Hold the call to action until a purchasable title exists. |
| Free access removes the reason to pay | Mode A copy only. | Offer the price lock only to the first group; end free access in one market at a time. |
| Payment or tax rule missed | Checklist sections 1 to 4, accountant on GST and invoices. | Sandbox first, then one real purchase and refund, then open the market. |
| A claim in a film is wrong | Fact-check and sign-off tied to the final script. | Fix, re-sign, republish; never leave a known error up. |
| The film loses viewers early | Retention at T+7. | Re-cut the opening; do not make more films first. |
| Platform or provider change | Re-read the YouTube and merchant terms at T-7. | Change the plan, not the claim. |

## 9. Owner-only decisions this kit does not make

Publishing any film, enabling or ending free access, opening a market, sending any message, signing the
rights and fact-check records, choosing the title and thumbnail, and any spend.
