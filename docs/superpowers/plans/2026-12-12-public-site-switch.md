# Public-site switch Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One switch, `contracts/public-site.json`, hides the website address from every public card, caption and description until the owner flips it at launch.

**Architecture:** A small reader module `eav/site.py` (eav is already imported by esm) loads the contract and offers `is_public()`, `footer()`, `tags()` and `guard()`. eav's social kit and reel captions and esm's weekly kit call it where they build public text; the subscribe-pointer animation reads the same file. Already-made material is regenerated with the switch off.

**Tech Stack:** Python 3 (unittest/pytest), Pillow, Node + Playwright (subscribe-pointer frames), ffmpeg.

**Spec:** docs/superpowers/specs/2026-12-12-public-site-switch-design.md (owner approved 12 Dec 2026).

## Global Constraints

- Contract: `contracts/public-site.json` = `{"website_public": false, "site": "https://theearnalism.com", "brand": "Earnalism", ...}`.
- While hidden: no "earnalism.com" in any public text or card; no #theearnalism (#earnalism, #learnalism stay); quote-card footer "Earnalism".
- The logo pixels, watermark, brand line and Subscribe appeal never change.
- Private uses of the site (catalogue fetches, lead replies in direct messages) are out of scope.
- No spending, uploads or platform-account changes. Mirror `.agents/skills/...` after skill edits.

## Review Focus

- The address in mixed case or inside a longer URL ("https://TheEarnalism.com/en/...") must still be caught by the guard.
- A missing or malformed contract file must stop the tools, never default to public.
- Flipping the switch to true must restore today's output exactly (links, footer, #theearnalism).
- A Bengali post must not keep a dangling "বিনামূল্যে পড়ুন" call to action without a link.
- An already approved social week (approval.json) is never rewritten.

---

### Task 1: The contract and `eav/site.py`

**Files:** Create `contracts/public-site.json`, `skills/earnalism-audiovisual/software/eav/site.py`; Test `skills/earnalism-audiovisual/software/tests/test_site.py`.

**Interfaces (produces):** `load(path=None) -> dict`; `is_public(contract=None) -> bool`; `site(contract=None) -> str`; `footer(contract=None) -> str` ("theearnalism.com" or "Earnalism"); `tags(tags: list, contract=None) -> list` (drops "#theearnalism" when hidden); `guard(text: str, where: str, contract=None) -> str` (raises ValueError naming `where` when hidden and `earnalism\.com` matches case-insensitively; returns text). `contract` is a dict; None loads the repo file.

- [ ] Tests: hidden contract → footer "Earnalism", tags drop only #theearnalism, guard raises on "Read: https://TheEarnalism.com/x"; public contract → footer "theearnalism.com", tags unchanged, guard passes; a missing or non-boolean `website_public` raises.
- [ ] Implement; run `pytest tests/test_site.py`; commit.

### Task 2: eav social kit and reel captions

**Files:** Modify `eav/social.py` (`film_description(..., url=None)` omits the "Read it free" line; `reel_post(caption, url=None, clickable)` with no url adds no link line), `eav/reel.py` (`caption` filters tags through `site.tags`), `eav/cli.py` `cmd_social` (hidden: no campaign links, links.json `{}`, footer `site.footer()`, every written .txt through `site.guard`; `--site` optional, required only when public). Tests in `tests/test_social*.py` / `tests/test_reel.py`.

- [ ] Tests: hidden → description has no "earnalism.com" and no "Read it free"; reel post has no link line; caption has no #theearnalism; public → today's text unchanged.
- [ ] Implement; run the social and reel tests; commit.

### Task 3: esm weekly kit

**Files:** Modify `esm/copy.py` (`hashtags` through `site.tags`; `render(..., link=None)` with no link drops the call-to-action and "link in bio" and returns reply None), `esm/week.py` (`build`: hidden → link None, footer `site.footer()`, every post's copy through `site.guard`). Tests in `skills/earnalism-social-media/software/tests/test_week.py`.

- [ ] Tests: hidden → no post copy, reply or card footer holds the address or the CTA; tags lack #theearnalism; public → unchanged.
- [ ] Implement; run esm tests; commit.

### Task 4: Subscribe card and Thakurda tail

**Files:** Modify `assets/subscribe-pointer/anim.html`, `anim2.html` (the address span gets `id=site`), `shot.js`, `shot2.js` (read `contracts/public-site.json`; hidden → hide `#site`). Rebuild the Thakurda live deliverable's tail (logo + subscribe, 21.6 s) with the re-rendered overlay; story and head untouched.

- [ ] Render a frame with the switch off: the address is gone, the logo and Subscribe button are unchanged.
- [ ] Re-render fr2 frames, recompose the tail as on 9-12 Dec, splice, verify duration and the last 20 s visually, media-push, log in decisions.jsonl, commit.

### Task 5: Regenerate existing public text; skill docs

- [ ] Bicharak: regenerate `social/` with the switch off (or strip the address where regeneration needs gates that cannot pass); check no "earnalism.com" remains.
- [ ] Social weeks not yet posted and without approval.json (2026-W51 onward): rebuild with `--replace`; past weeks stay.
- [ ] Docs: publishing.md, bookends.md, reel-recipe.md, earnalism-social-media SKILL.md/platforms.md note the switch. Mirror; log; commit and push.
