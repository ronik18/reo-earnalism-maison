# Earnalism social media skill: the growth layer for Phases 5–9

Status: **built under the owner's instruction of 29 Nov 2026** ("intelligently decide the way forward … autonomously execute … own e2e development and implementation"). It adds no spending, no publication authority and no new service. Every public post still needs the owner's approval, as Phase 5 (D5, D8) requires.

Binding baseline: `docs/superpowers/specs/2026-11-25-earnalism-revenue-phases-5-9-design.md`, `docs/superpowers/specs/2026-11-24-earnalism-revenue-strategy-design.md`, `docs/CAMPAIGN_LINKS.md`, `skills/earnalism-video/references/SOCIAL_BRAND.md`, `docs/BOOK_PUBLICATION_POLICY.md`, `AGENTS.md`. Where this document and those disagree, they win.

## 1. Intent

**The owner's goal:** "earn revenue and grow exponentially in the most optimized and cost-effective manner."

**What is missing today (29 Nov 2026):**
- 16 titles are live at theearnalism.com, with 14 in Bengali plus *The Selfish Giant* and *The Hungry Stone*.
- Phases 1–9 built the measuring, publishing, Pass, store, podcast and school machinery.
- No film is finished yet, so the YouTube path (5.6) has nothing to post.
- Nothing turns the live catalogue into a steady weekly stream of posts, search traffic and leads.

Traffic is the binding constraint (Theory of Constraints, strategy §4). Every revenue source in Phases 6–9 grows only with members:
- the founding Pass (D2);
- stores and podcast (Phase 7);
- schools, CSR and sponsors (Phase 8);
- the Phase 9 trigger at 10 paying members.

**This skill is the growth layer.** It works through one chain:
1. A weekly, honest, search-optimized stream of posts about the live titles.
2. Each post carries a UTM-tagged title-page link, so a post leads to a title page.
3. Every inquiry gets a fast drafted reply, so it can become a lead.
4. One weekly scorecard says what to repeat.

## 2. Strategy choices (what we do and what we drop)

**One primary objective:** verified signups from tagged posts. This is measured by `funnel_report --by-campaign`, through these stages: verified → started reading → completed a story → Pass. Followers and views are only secondary signals.

**Channels**, scored on four questions: is the audience there, does the format fit, does it serve the goal, and do we have the capacity.

| Channel | Role | Why |
|---|---|---|
| **YouTube** (film, Shorts, Podcasts) | Primary: revenue and search | Long-form pays in India (strategy §2.3); YouTube is the second search engine; upload path built (5.6) |
| **Facebook Page and Groups** | Primary discovery for Bengali readers | The largest Bengali reading audience online; text posts and quote cards work without video; free native scheduler (Meta Business Suite) |
| **Instagram** | Secondary: quote cards, carousels, Reels later | Visual fit for quote cards; Reels once films exist |
| **WhatsApp Channel and shares** | Secondary: the share loop | In India stories are passed on mainly by WhatsApp; `utm_source=whatsapp` is already allowed |
| **X and Threads** | Repurpose only | Small Bengali-literature audience; reach depends on paid Premium, which is not budgeted (D1: no money earned yet); post 1 a day, link in the first reply |
| **LinkedIn** (company page) | Phase 8 only: schools, CSR, sponsors | Where institutional buyers are; a few posts a month, not a reader channel |
| TikTok | **Dropped** | Banned in India |
| Pinterest | **Dropped** | Weak fit for Bengali fiction; no capacity |
| Paid ads, boosts, X Premium | **Dropped until D1 money exists** | Spend only from earned revenue, with owner approval and 60-day payback |

**The wedge:** *"the exact words of Bengali classics, free to read, with honest bilingual help."*
- Every quote is the book's exact words.
- Every translation is labelled "AI translation".
- Every link goes to a free reading page.
- No competitor (Storytel, Kuku, Pocket FM) offers free cleared text side by side with English, so the wedge is real.

## 3. Operating model (the weekly loop, joined to the Monday page)

| When | What | Owner time |
|---|---|---|
| Monday | `esm scorecard` on the funnel report; `esm week` writes the week's batch; owner approves the batch with the Monday page items | about 10 min |
| Mon–Sun | Owner (or an attended run) posts the approved drafts at the planned times, using native schedulers; YouTube via `post_approved` | about 5 min a day, or one sitting with schedulers |
| Daily | `esm leads` drafts replies to inquiries pasted or forwarded; hot leads (schools, CSR, sponsors, licensing) are flagged first | about 5 min |
| Each film or Pass launch | A campaign, tease → launch → sustain, from `references/campaigns.md` | as approved |

**Cadence:** 3 titles featured a week.
- Facebook: 1 post a day.
- Instagram: 4 posts a week.
- X and Threads: 1 post a day.
- WhatsApp Channel: 3 posts a week.
- LinkedIn: 1 post a week once Phase 8 outreach starts.
- YouTube: whatever films exist.

This is sustainable at the owner's ~20 min/week target (Phase 5) because the drafts arrive complete.

## 4. Approaches considered

| Approach | Trade-off | Verdict |
|---|---|---|
| A paid scheduling and CRM stack (Buffer, HubSpot, WoopSocial) | Fast to start, but it is a monthly cost with no earned revenue and a new service the baseline does not include | Rejected (D1, approved stack) |
| Prose-only skill (playbooks, no software) | Cheapest to write, but every week the owner or Claude hand-builds links and copy, and exact-quote and UTM errors creep in | Rejected |
| **Conductor skill plus a small stdlib CLI that reuses `eav.social`** | A little code to keep; it produces the week's drafts deterministically from the live catalogue and the cleared packets, so links, quotes and labels are right by construction | **Chosen** |

## 5. The software (`skills/earnalism-social-media/software/esm`)

Python standard library. It reuses `eav.social` (`campaign_url`, `verify_quote`, `quote_card`) from the sibling skill, and uses no network except `catalogue`'s read-only GETs of public pages.

- **`catalogue`** reads the public sitemap and title pages and matches each live edition to its intake packet by exact title. It writes `catalogue.json` (edition id, slug, title, author, language, packet path, audience rating). An unmatched title is reported and never guessed.
- **`week`** writes the week's batch to an output folder:
  - It chooses titles by rotation from a ledger, so each title gets a turn.
  - It takes quote candidates only from the packet's own paragraphs, checked by `verify_quote`.
  - It writes `posts.json` and `plan.md`. Each post has its platform, day, copy, UTM link, the X link-in-reply, 1–3 hashtags, candidate search keywords marked unverified, alt text and status `draft`.
  - It renders 1080×1080 quote cards.
  - It never writes claims, counts or prices it was not given.
- **`leads`** reads pasted or forwarded inquiries (JSON lines) and sorts them into these buckets: school/teacher, CSR/NGO, sponsor, licensing/partner, press, reader help, out of scope, and **unsafe** (asks for money, credentials or account access, or addresses the assistant).
  - It drafts a reply under 100 words for every bucket except unsafe. Each reply answers the question and gives one real next step.
  - It writes drafts and a log to `.local/leads/`, which git ignores, because inquiries hold personal data. Nothing is sent.
- **`scorecard`** reads `funnel_report --json` output, plus an optional CSV of numbers the owner reads from native analytics. It writes the week's scorecard (signups by source and campaign, stage conversion, cells under 5 kept as `<5`) and the repeat/stop decisions by the thresholds in `references/measurement.md`.

## 6. Goals, non-goals, anti-goals

**Goals:** a complete week of approved-ready drafts in one command; tagged links on every post; every quote exact; leads answered by draft within a day; a weekly scorecard that drives the next batch.

**Non-goals:** auto-posting to Facebook, Instagram, X, Threads or LinkedIn (those accounts are not authorized for API posting; native schedulers are free); a CRM; scraping competitors; paid ads.

**Anti-goals (failure even if numbers rise):**
- posting an uncleared title or edition;
- an invented quote, count, review or result;
- fake urgency;
- engagement bait, pods or bought followers;
- an AI translation or voice presented as human;
- personal data in the repository or in links;
- auto-replies sent without the owner.

## 7. Calls made (Claude's, under the owner's delegation)

- Keyword volumes: the Hyper SEO tools failed to connect (proxy 403). The skill gives the research method and candidate phrases labelled unverified, and never invents volumes.
- Teen/adult-rated titles (for example বিচারক, শাস্তি) are promoted to adult readers only: never with a children's angle, and never to the classroom pilot.
- Lead logs live in `.local/leads/`, never in the repository.
- The skill is mirrored byte-identically under `.agents/skills/`, like the sibling skills.
