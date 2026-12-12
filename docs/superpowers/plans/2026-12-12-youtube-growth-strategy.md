# YouTube and audio growth strategy: execution plan

**Goal:** Launch and grow the Earnalism film and audio channels on the evidence-based rules of the strategy design,
with the eav skill enforcing them on every title.

**Spec:** `docs/superpowers/specs/2026-12-12-youtube-growth-strategy-design.md`. Operational rules:
`skills/earnalism-audiovisual/references/distribution-strategy.md`.

**Status, 12 Dec 2026:** steps 1 and 2 are done in this commit. Steps 3–9 wait on owner instructions where marked.

## Global constraints

- Owner alone does each of these:
  - every upload, publication, schedule and account or channel creation;
  - the packaging picks;
  - any spend outside the per-title cap.
- The AI toggle is on for every upload; audience "not made for kids"; six active regions; website hidden while
  `contracts/public-site.json` says so.
- Shorts: two per film. Films: one per two weeks, weekly only with two qualified films queued.

## Steps

1. **Enforce in the skill (done).**
   - `eav social`:
     - adds `social.HOW_MADE` to each film description;
     - writes `youtube-film-NN-checklist.md`: AI toggle on, not for kids, packaging pick, chapters, captions,
       playlist and end screen, the audio-track rule, the Shorts rule, publish on owner's instruction.
   - Tests: `tests/test_social.py` (kit, description and checklist).
   - The skill reads `references/distribution-strategy.md` before `packaging`, `season`, `social` and `reel`
     (linked from SKILL.md, growth-engine.md and publishing.md).
2. **Persist the strategy (done).**
   - Spec, this plan, the reference, and the social-media strategy row are written.
   - Logged in `production/audiovisual/thakurda/decisions.jsonl`.
3. **Launch stock (in progress).** Finish three qualified films: Thakurda, Bharat at the Crossroads ch. 1 and
   Kabuliwala. For each, a film passes when all of these hold:
   - `qc` passes;
   - `film-score` passes;
   - the anomaly review is done;
   - the owner's G5 watch passes.
4. **Packaging per film.** For each film:
   - run `eav packaging`, which writes 3 titles and 3 thumbnails in the `<Bengali> || <author> || <romanised>`
     pattern;
   - record optional keyword demand from vidIQ in `make/packaging/<film>/demand.json`;
   - the owner picks with `packaging-pick`.
5. **Season plan.** Run `eav season` per channel:
   - the Bengali story playlist; Bharat in its own English playlist;
   - slot Saturday 18:00 Asia/Kolkata, biweekly at first;
   - two Shorts per film on the `reel` route, two and four days after the film;
   - the launch week carries the three films.
6. **Social kit per film.** Run `eav social` per film:
   - description with credits and HOW_MADE;
   - chapters, captions file and checklist;
   - Shorts captions from the reel route;
   - no website link while hidden.
7. **Owner decisions** (asked once, with the review). Steps 3–6 do not wait for these.
   - channel availability outside the six active regions;
   - a separate channel for English non-fiction;
   - Hindi versions;
   - Spotify for Authors / Findaway account for the audiobooks;
   - Kuku FM.
8. **Audio route** (after the owner's account decision). Kabuliwala and Thakurda audiobooks:
   - upload to Spotify with the AI-narration disclosure;
   - Audible / KDP Virtual Voice only for an English edition (Kabuliwala-en).
9. **Measure.** After each film's first 28 days:
   - `eav analytics` with the Studio CSV;
   - at 6 films, apply the decision rules (distribution-strategy section 6) and log them with `decide.py`;
   - at 10 films, recalibrate `reference-benchmark.json`.

## Review focus

- A film missing the AI toggle at upload. The checklist item exists, and the owner ticks it at upload time.
- A third Short added to a film "because it did well": the season plan refuses it, and a rule change needs section 6
  evidence.
- An English track added to a Bengali film without the edition's English clearance: checklist item.
- Two films that look alike (same pack, same thumbnail layout). `packaging` options differ per film; the owner
  checks before picking.
- A weak film shipped to keep the slot: the G5 watch and the gates are required before step 6.
