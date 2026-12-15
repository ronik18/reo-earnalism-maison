# Platform playbooks

Account identity, bio and icon come from `SOCIAL_BRAND.md`. Hashtags follow the owner's 8 Dec 2026 amendment in `HASHTAG_STRATEGY.md`:
- YouTube 12: the trio plus 9 discovery tags.
- Facebook 6 and LinkedIn 5: the trio plus 3 and 2.
- Instagram 5: `#theearnalism` plus 4.
- X 2: `#theearnalism` plus 1.
- Threads 1: a topic tag only.

Discovery tags rotate from the bank in `esm/hashtags.py`, and `esm` applies all of this. Every link is a tagged link from `posts.json`.

While `contracts/public-site.json` hides the website, `#theearnalism` is dropped from every set (`esm` applies this through `eav.site.tags`).

## YouTube (primary when films exist)

- Each film: the description and chapters come from `eav social`. The title follows the social-seo.md pattern. Add a custom thumbnail through the bridge `thumbnail` action.
- Shorts: 1–2 per film from `eav reel`. Link the related video to the full film only after the film is public.
- Podcasts: one public preview episode per title (D10, at most 120 s), with the full narration for members.
- Uploads: `post_approved --provider youtube --execute`. The run is attended and the upload is **private**. The owner makes it public in Studio. Then record the public URL in the ledger.
- First 48 hours: pin a comment with the free-read link (tagged `utm_content=pinned-comment`) and reply to every comment.

## Facebook Page (primary discovery)

- One post a day from `posts.json`: a quote card, or a text post with the link in the post. Facebook does not penalise links as hard as X does.
- Schedule in **Meta Business Suite**, which is free. Confirm the post is on the `theearnalism` Page and not a personal profile.
- **Bengali literature groups:** the owner joins and takes part as a member first. Share only where group rules allow, at most one share per group per week, and only a quote with the link. Never cross-post the same text to many groups on the same day, because that reads as spam and gets the account limited.

## Instagram (secondary)

- 4 quote cards a week. The caption leads with the exact quote and the title and author follow on the next line. Write "the full story is free — link in bio".
- The **bio link** goes to the title page of the week's featured title, tagged `utm_source=instagram&utm_content=bio`. Change it when the featured title changes. Do not use a link-in-bio service.
- Alt text on every card comes from `esm`. Reels come later, from `eav reel`, with Original audio and the AI-visuals label.

## WhatsApp Channel (the share loop)

- 3 posts a week: one exact quote and one tagged link (`utm_source=whatsapp`). Readers forward them, and that forwarding is the growth loop in India.
- Never add people to groups without asking them, and never message individuals in bulk.

## X and Threads (repurpose only)

From x-growth, scaled down because the Bengali-literature audience on X is small and Premium is not budgeted:
- 1 post a day. The post is the quote with no link; the **link goes in the first reply** (`reply` in `posts.json`). X throttles external links in the post itself.
- **First hour:** post when the audience is online (India evening, about 19:00–22:00 IST), and answer replies within an hour. A reply chain is worth far more than a like.
- **Replies as reach:** 3 thoughtful replies a day to larger Bengali literature, Tagore and education accounts, with real comments about the book and never a link drop. The split is about 60% into larger niche accounts, 30% peers and 10% our own threads.
- Threads: the same quote in the same rhythm, one post a day, with the link in the first reply as on X. Threads signups arrive as `utm_source=instagram`; `utm_content` starts with `threads-`.
- Never use bait ("RT if…"), pods, or copy-paste replies.

## LinkedIn company page (Phase 8)

- 1 post a week once school or CSR outreach starts: what classroom mode does, a worksheet example, and certificate pages.
- Use aggregate numbers from `classroom_report` only, and only if 5 or more.
- The audience is teachers, school heads and CSR managers. The goal is a reply, which goes into speed-to-lead.

## Before posting, per platform

1. The copy matches `posts.json` exactly, the quote is untouched and the link is the tagged one.
2. The hashtags are exactly those in `posts.json`: the right brand tags for the platform, within its limit.
3. The AI label is on if the visual is AI.
4. After posting, reload the public post and check that the saved text and link are correct. A filled form is not proof that it posted.
