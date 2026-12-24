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
- publication and its authority: the automatic post checks (`operations/review.py`) and `post_approved`;
- brand: `SOCIAL_BRAND.md`.

Binding authority:
- `docs/superpowers/specs/2026-11-29-earnalism-social-media-design.md`
- `docs/superpowers/specs/2026-11-25-earnalism-revenue-phases-5-9-design.md`
- `docs/CAMPAIGN_LINKS.md`
- `skills/earnalism-video/references/SOCIAL_BRAND.md` and `HASHTAG_STRATEGY.md`
- `docs/BOOK_PUBLICATION_POLICY.md`
- `AGENTS.md`

These documents win over this skill.

## Standing owner rules for every video and post (December 2026)

These come after this file was first written and override anything in it that says otherwise.
The canonical text is in `AGENTS.md` and the `earnalism-audiovisual` references.

- **End sequence** on every video: a short hold, a truthful glimpse of the next film of the same
  line, the approved Earnalism logo video unchanged, then Like and Subscribe
  ([bookends.md](https://github.com/ronik18/reo-earnalism-maison/blob/main/skills/earnalism-audiovisual/references/bookends.md)).
- **Watermark:** the official emblem alone, small, top right, no words and no glow, and never over
  on-screen text. A master that covers text fails.
- **Audience:** never declare a video "made for kids"; films are made for a general adult audience.
- **Background score** follows the score arc: a hook in the first 15 seconds, a lift at each turn,
  up in the pauses, always behind the voice ([score.md](https://github.com/ronik18/reo-earnalism-maison/blob/main/skills/earnalism-audiovisual/references/score.md)).
- **Disclosures:** only what law, the platform's policy or a licence requires. Licence credits,
  rights records and the platform's own synthetic-content declaration stay, answered truthfully.
- **No person in the review loop:** no one is asked to review, listen, watch or pick. Use validated
  model checks, measurements and an independent reviewer that did not make the work, and state what
  nobody judged. The owner alone publishes.

## Hard rules (never break)

1. **Drafts only.** Nothing is posted, sent or replied to publicly until the owner approves that exact batch. The only command that touches a provider is `post_approved` (private YouTube uploads). Since 23 December 2026 a `post` item that passes every automatic check needs no approval; it is an attended run, and the video stays private until the owner makes it public in YouTube Studio. A skill edit, a finished kit or a "sounds good" about strategy is not posting authority.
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
  --ledger ../../../production/social/ledger.json --out ../../../production/social/2026-W49 \
  [--titles a,b,c] [--quotes ../../../production/social/quotes.json] [--commit-ledger] [--replace]
python3 -m esm.cli approve --batch ../../../production/social/2026-W49 --by <name> --note "<owner's exact words>"
python3 -m esm.cli check-approval --batch ../../../production/social/2026-W49
python3 -m esm.cli leads --in <inbox.jsonl> --out ../../../.local/leads
python3 -m esm.cli scorecard --funnel <funnel.json> [--native native.csv] [--previous last.json] \
  [--posted-sources facebook,instagram,threads,x,whatsapp] --out <scorecard.md>
```

Options:
- Public-site switch: `week` reads `contracts/public-site.json`. While `website_public` is false, posts carry no link and no `#theearnalism`, the quote-card footer reads "Earnalism", and any copy containing the address is refused. `catalogue --site` still records title URLs for later; they are only used once the website is public. Owner-approved batches built with links stay as approved; link-free rebuilds for re-approval go in `production/social/hidden-site/<week>/`.
- `--quotes`: curated exact-word quotes (`earnalism.social_quotes.v1`, slug to a list of sentences). Each is re-checked against the book and refused if it is not the book's own words.
- `--commit-ledger`: records the featured titles in `--ledger` **when the batch is built**.
- `--replace`: lets `week` rebuild a batch directory that has `posts.json`. Without it `week` refuses. It refuses always if the directory has `approval.json`. The ledger already records the batch's titles as featured, so a `--replace` rebuild must repeat the same `--titles`; without them rotation picks different titles.
- `--previous`: the last scorecard's JSON sidecar, for the week-on-week signup change.
- `--posted-sources`: the platforms the owner posted on, so a channel with no signups after 3 weeks shows as "review the channel". `threads` counts as `instagram`, because Threads signups arrive as `utm_source=instagram`; other names must be real sources.

Exit codes: 0 means ok and 2 means refused (this includes an unsupported language and a Pillow without libraqm). A refusal is a decision, so never re-run with edited inputs to get past it. Run the tests with `python3 -m unittest discover -s tests -v`.

## Profiles

Every profile field on every platform (names, bios, About text, links, categories, banners) is in [the profile kit](references/profiles.md). Banners are rendered by `esm/banners.py` into `production/social/profile/`. Profiles change only through the owner's own accounts.

## Hashtags and moments

Hashtags rotate from a bank (`software/esm/hashtags.py`), with brand tags set per platform. That follows the owner's 8 Dec 2026 amendment in `HASHTAG_STRATEGY.md`. Dated cultural moments that fit the brand are in [moments](references/moments.md); plan them into the weekly batch.

## The weekly loop

**Cancelled by the owner (12 Dec 2026), see `production/social/ON-HOLD.md`:** build, approve, schedule or post no weekly batch until the owner restarts the loop. The approved weeks W51–2027-W01 and the W50 draft are not to be posted.

| Step | Do | Skill or command that owns it |
|---|---|---|
| 1 Measure (Monday) | On the server: `python manage.py funnel_report --weeks 4 --by-campaign --json > funnel.json`. Then `esm scorecard` with `--previous` (last week's JSON) and `--posted-sources` (where the owner posted). Add the numbers the owner reads from native analytics (YouTube Studio, Meta Business Suite, X) as a CSV. Never estimate them. | [measurement](references/measurement.md) |
| 2 Refresh catalogue | `esm catalogue`. It exits 2 if a live title has no packet; fix the packet, don't guess. | — |
| 3 Plan the batch | `esm week`, featuring 3 titles a week by rotation. Override with `--titles` when the scorecard says "repeat", or when a film or launch needs the slot. | [strategy](references/strategy.md), [social SEO](references/social-seo.md) |
| 4 Polish | Read `plan.md`. Edit hooks for the platform, but keep quotes untouched. Check that each post makes sense on its own. Curated quotes (`--quotes`) bypass the adult-audience auto-filter, so choose them with the audience in mind. Add a film or Short only if `earnalism-audiovisual` produced one. | [platforms](references/platforms.md), [honesty](references/honesty.md) |
| 5 Owner approval | Give the owner the batch (`plan.md` and the cards) in one message. When they approve it, record their own words with `esm approve --batch <dir> --by <name> --note "<their exact words>"`. That writes `approval.json` with the sha256 of `posts.json`. The record is evidence for the posts the owner schedules by hand. Post only if `esm check-approval --batch <dir>` exits 0 (the sha matches). If `posts.json` changes after approval, ask again. YouTube videos are not part of this approval: a `post` item (a video bundle) that passes every automatic check is uploaded privately by step 6; sponsored posts and posts with claims are held. | — |
| 6 Post | The owner schedules in Meta Business Suite (Facebook and Instagram, free), the X native scheduler, Threads, and the WhatsApp Channel. For YouTube: `python manage.py post_approved --provider youtube --execute`, attended, private, then the owner makes it public in Studio. The ledger is recorded when the batch is built (`--commit-ledger`), so do **not** rerun `week` after posting. A rerun would overwrite the approved batch, and `week` refuses to. If a built batch is abandoned, revert its ledger entries by hand. | [platforms](references/platforms.md) |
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
