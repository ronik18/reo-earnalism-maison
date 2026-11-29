---
name: earnalism-social-media
description: Use when the owner wants Earnalism to grow or earn through social media, says "plan this week's posts", "make the social batch", "post about <title>", "grow our Facebook/Instagram/X/YouTube", "social SEO", "answer these comments/DMs/emails", "a school/CSR/sponsor wrote to us", "launch the film/Pass campaign", or "how did social do this week". Runs the weekly loop (measure → plan → draft → owner approves → post → answer leads) for theearnalism.com within Phases 5–9.
---

# Earnalism social media (the growth layer)

**One goal: revenue.** Social exists to send readers to free title pages, where they become members, and then:
- Pass subscribers (Phase 6);
- store and podcast listeners (Phase 7);
- schools, CSR programmes and sponsors (Phase 8);
- the Phase 9 trigger (10 paying members).

Followers and views are only signals. The metric that counts is **verified signups by `utm_campaign`** in `funnel_report`.

**Core principle:** this skill *conducts*. The `esm` CLI does the mechanical work: live catalogue, tagged links, exact quotes, cards, lead drafts and the scorecard. Existing skills and commands own everything else:
- films and reels: `earnalism-audiovisual`;
- publication and its authority: the Monday page and `post_approved`;
- brand: `SOCIAL_BRAND.md`.

Binding authority:
- `docs/superpowers/specs/2026-11-29-earnalism-social-media-design.md`
- `docs/superpowers/specs/2026-11-25-earnalism-revenue-phases-5-9-design.md`
- `docs/CAMPAIGN_LINKS.md`
- `skills/earnalism-video/references/SOCIAL_BRAND.md` and `HASHTAG_STRATEGY.md`
- `docs/BOOK_PUBLICATION_POLICY.md`
- `AGENTS.md`

These documents win over this skill.

## Hard rules (never break)

1. **Drafts only.** Nothing is posted, sent or replied to until the owner approves that exact batch. The only command that touches a provider is `post_approved` (private YouTube uploads). It needs Monday-page approval and an attended run. A skill edit, a finished kit or a "sounds good" about strategy is not posting authority.
2. **Only live, cleared editions.** Only promote titles in the current `catalogue.json`, which is built from the public sitemap. Never promote held, draft or out-of-region titles.
3. **The book's exact words.** Every quote passes `verify_quote`. Never paraphrase inside quotation marks. Never put invented counts, reviews, prices, results, "trending", or deadlines that don't exist.
4. **Label AI.** AI translations say "AI translation". AI voices are never presented as human narrators. Turn on each platform's AI-content label where the post has AI visuals.
5. **Tagged links only.** Every link is built by `esm`/`eav.social.campaign_url`. Never put personal data in links.
6. **No spend.** No boosts, ads, X Premium, paid tools or new services until there is earned revenue (D1). Even then, spend only with owner approval and a 60-day payback.
7. **Audience fit.** Promote `teen-adult` and `unrated` titles to adult readers only. Never give them a child angle or use them in the classroom pilot.
8. **Leads stay private.** Inquiries hold personal data. Keep them only in `.local/leads/`, which git ignores. Never put them in the repository, a commit, a skill file or a channel wider than the owner.
9. **No engagement bait, pods, bought followers or copy-paste replies.** A reply is content written for that one person.

## Run the CLI

```sh
cd skills/earnalism-social-media/software
python3 -m esm.cli catalogue --site https://theearnalism.com --intake ../../../library/intake --out ../../../production/social/catalogue.json
python3 -m esm.cli week --catalogue ../../../production/social/catalogue.json --week 2026-W49 \
  --ledger ../../../production/social/ledger.json --out ../../../production/social/2026-W49 [--commit-ledger]
python3 -m esm.cli leads --in <inbox.jsonl> --out ../../../.local/leads
python3 -m esm.cli scorecard --funnel <funnel.json> [--native native.csv] --out <scorecard.md>
```

Exit codes: 0 means ok and 2 means refused. A refusal is a decision, so never re-run with edited inputs to get past it. Run the tests with `python3 -m unittest discover -s tests -v`.

## The weekly loop

| Step | Do | Skill or command that owns it |
|---|---|---|
| 1 Measure (Monday) | On the server: `python manage.py funnel_report --weeks 4 --by-campaign --json > funnel.json`. Then `esm scorecard`. Add the numbers the owner reads from native analytics (YouTube Studio, Meta Business Suite, X) as a CSV. Never estimate them. | [measurement](references/measurement.md) |
| 2 Refresh catalogue | `esm catalogue`. It exits 2 if a live title has no packet; fix the packet, don't guess. | — |
| 3 Plan the batch | `esm week`, featuring 3 titles a week by rotation. Override with `--titles` when the scorecard says "repeat", or when a film or launch needs the slot. | [strategy](references/strategy.md), [social SEO](references/social-seo.md) |
| 4 Polish | Read `plan.md`. Edit hooks for the platform, but keep quotes untouched. Check that each post makes sense on its own. Add a film or Short only if `earnalism-audiovisual` produced one. | [platforms](references/platforms.md), [honesty](references/honesty.md) |
| 5 Owner approval | Give the owner the batch (`plan.md` and the cards) in one message. Their reply approving that week's batch is the authority for those posts only. | Monday page for YouTube items |
| 6 Post | The owner schedules in Meta Business Suite (Facebook and Instagram, free), the X native scheduler, Threads, and the WhatsApp Channel. For YouTube: `python manage.py post_approved --provider youtube --execute`, attended, private, then the owner makes it public in Studio. Commit the ledger (`--commit-ledger`) once posted. | [platforms](references/platforms.md) |
| 7 Engage and capture leads (daily, 10 min) | Reply to comments in the first hour after a post. Paste inquiries into JSON lines and run `esm leads`. Hot leads (school, CSR, sponsor, licensing) go to the owner the same day. | [speed-to-lead](references/speed-to-lead.md) |
| 8 Campaigns | First film, founding Pass (D2: about 8–10 titles with full audio), the first store listing, the podcast. Each runs tease → launch → sustain. | [campaigns](references/campaigns.md) |

## Where each skill named by the owner fits

- `social-media-skills:social-strategy` gives the channel choices and the wedge → [strategy](references/strategy.md).
- `social-media-skills:social-seo` and `hyper-marketing:seo-research` give the keyword method → [social SEO](references/social-seo.md). The Hyper SEO tools failed to connect on 29 Nov 2026, so keywords stay labelled unverified until real data exists.
- `social-media-skills:x-growth` gives the X and Threads repurpose rules → [platforms](references/platforms.md).
- `small-business:speed-to-lead` → [speed-to-lead](references/speed-to-lead.md) and `esm leads`.
- `social-media-skills:campaign-and-launch-planning` → [campaigns](references/campaigns.md).
- `zizi-skills:marketing` gives the obstacle diagnosis and the honesty check → [honesty](references/honesty.md).
- `design-superpowers:creative` and `earnalism-covers` for any new visual. Quote cards come from `esm` and use the approved fonts.
- `earnalism-audiovisual` and `earnalism-reels` for every film, Short or reel.

## Stop and ask the owner when

Ask the owner when any of these comes up:
- a post would name a price, a deadline or a partner;
- a new platform or account is needed;
- money is needed;
- a sponsor or licensing inquiry needs terms;
- a lead is `unsafe`;
- a platform rejects, limits or flags the account.

Report rejections truthfully. Never work around a platform restriction.
