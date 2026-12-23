# Distribution strategy: cadence, Shorts, AI disclosure, reach

The rules every packaging, season, social and reel step follows. Decided by root on the owner's instruction (12 Dec 2026)
from the evidence in `docs/superpowers/specs/2026-12-12-youtube-growth-strategy-design.md`. The execution plan is
`docs/superpowers/plans/2026-12-12-youtube-growth-strategy.md`. Each rule below is a house rule. None is a proven cause
of growth: our own first ten uploads are the test (section 6). Read this before `packaging`, `season`, `social` or
`reel`.

## 1. What the evidence says, in one paragraph

- **Peer evidence:** the proven peer in our niche (JolChobir Animation: animated Bengali classic stories, 264K
  subscribers) grew on 28 films in five years, with no Shorts. Its old films keep earning; its top films are
  searchable Tagore and classic titles.
- **Platform rule:** YouTube's mass-produced / repetitive content rule targets videos that are near-copies of each
  other. How often a channel posts does not trigger it.
- **Upload cadence:** cadence correlates with growth only in vendor data on established channels.
- **Shorts:** a few distinct Shorts per film helped in one dataset, and 35 or more a month erased the gain.
- **AI labels:** they do not change YouTube or Meta distribution, by those platforms' own statements. They can lower
  engagement when viewers read them as low effort, and a specific, effort-signalling disclosure softens that.

## 2. Rules for long-form films

- **Quality before cadence.** A film is published only after the gates of `qc` and `film-score` pass and the owner's
  G5 watch passes. A slot without a qualified film stays empty. Never ship a weaker film to keep a schedule.
- **Cadence:** one film every two weeks on a fixed slot (house slot: Saturday 18:00 Asia/Kolkata, a proposal to test).
  Go weekly only when two qualified films are queued.
- **Launch with three films** published together, then keep to the slot.
- **Every film is distinct:**
  - its own story, its own style-pack look and score, and its own thumbnail and title from `packaging`;
  - no template uploads (no audiobook over a still image on the film channel);
  - no re-uploads of the same film cut differently.
- **Packaging pattern:** `<Bengali title> || <author> || <romanised title>`. Thumbnail and title come from `packaging-pick`
  (the skill's delegated pick, or the owner's own, which always wins), never from `make`.
- **Session chain:** chapters (`social` writes them from the book's unit titles), the captions file, the series or
  author playlist, and an end screen pointing to the next film (`retention` end line).

## 3. Rules for Shorts

- **Count:** exactly two per film, the season plan's limit, made on the `reel` route as native vertical cuts. Never
  more without a measured reason (section 6).
- **Each Short is a different scene with its own hook.** Short a ends on an open loop; short b points to the next
  film.
- **Never reuse the same clip** across two Shorts, and never letterbox the film.
- **Posting:** two to four days after their film (`shorts_after_days`), so Shorts run at about 4–8 a month.

## 4. Rules for AI disclosure (non-negotiable)

- YouTube's "Altered or synthetic content" toggle is **Yes on every upload**, film or Short. The narration is a
  synthetic voice even when the pictures are stylised, so the label is always right. Each film's
  `youtube-film-NN-checklist.md` (written by `eav social`) carries the item.
- **Every film description carries:**
  - the AI credits (narration voice, "Visuals: AI-generated illustrations.");
  - the specific "How it was made" line (`social.HOW_MADE`): what AI made, and what Earnalism did.
  - Keep it truthful. "AI-assisted" may replace "made with AI tools" only if a human made the pictures.
- **Never:**
  - contest or remove a platform's AI label;
  - strip C2PA or SynthID metadata;
  - use wording that makes AI content look human-made;
  - leave the toggle off "because it is animation".
- The same applies on Instagram, Facebook and every audio platform (Spotify's AI-narration disclosure).
- Audience is decided per video from its content and recorded with its reason; the adults-only house policy is about
  website accounts, not a video's audience. A video classed as made for kids is held for the owner's decision.

## 5. Rules for reach

- **Story choice:** before a title enters the film queue, record vidIQ keyword demand for its Bengali and romanised
  titles in `make/packaging/<film>/demand.json`. That record is optional and advisory, and it never blocks a title. Favour
  classic stories people search for, within the adults-only, six-region rights scope.
- **Second language:** add an English audio track to a Bengali film only when the same edition's English narration is
  cleared (the kabuliwala-en kind). Otherwise publish the English edition as its own film in an English playlist.
  Hindi versions are an owner decision.
- **Audiobooks:** keep them off the film feed. Use Spotify (Spotify for Authors or Findaway, with the AI-narration
  disclosure). Audible / KDP Virtual Voice takes English editions only. Kuku FM only after its AI policy is confirmed.
- **Bharat at the Crossroads** is English non-fiction: its own playlist. A separate channel is an owner decision.
- **The website stays hidden** while `contracts/public-site.json` says so; the subscribe appeal stays.

## 6. Measurement and decision rules (fixed in advance)

- **Per film:** read YouTube Studio after 28 days, and never estimate a number. Record:
  - CTR, 30-second retention, AVD %;
  - views from search, browse and suggested;
  - subscribers per 1,000 views;
  - for Shorts: viewed vs swiped away, and clicks to the long film.
- **After 6 films:**
  - Keep the story type and length band where median AVD % and subscribers per 1,000 views are both higher.
  - If Shorts are under 70% viewed, or bring no lift to the long film, drop to one Short per film.
  - If films under 50% AVD run 15 minutes or more, test 8–15 minute cuts.
- **After 10 films:**
  - Recalibrate `reference-benchmark.json` from our own numbers.
  - Decide between weekly and biweekly from capacity and the per-film trend.
- Log each decision with `decide.py`. A change to these rules goes into the strategy design and this file, never into a
  title's notes alone.

## 7. What stays with the owner

Channel creation, every upload and its timing, YouTube availability outside the six active regions,
a separate channel for English non-fiction, Hindi versions, and audio-platform accounts.
