# Publishing

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

Publish only when the owner says so, and only to the destinations the owner names.
Root/Integration owns provider mutations; this skill prepares and stages.

## Maison: audio and full films (R2); social: reels and trailers

- **Audio** (chapter MP3s plus measured timing maps, private R2 intake) is allowed.
- **Full films go to Maison from private R2** (owner decision, 24 November 2026; this
  replaces the earlier Cloudflare Stream route, which stays unprovisioned). The film is a
  progressive faststart MP4 in the private bucket, served only through a short-lived signed
  GET after an entitlement check, never cached (`contracts/cache-policy.json`
  `private_r2_film`). Films built from stills and narration are small (the 21-minute
  বিচারক film-01 is about 13 MB), so adaptive streaming is not needed.
- **Full films are published on YouTube, for all four pillars** (owner decision,
  16 December 2026: "Full films on YouTube"; this replaces the 24 November rule that kept
  full films off social platforms). Long-form YouTube is the revenue engine of the
  media-studio mandate (`docs/media-studio/MASTER_MANDATE.md`). A film still goes out only
  when its rights and clearance are complete, its acceptance contract is met, and either the
  owner says so or a standing publication authorisation approved by the owner covers it.
  The Maison route above stays available.
- **Instagram and other social destinations get reels, Shorts and trailers**, each pointing to
  the full film on YouTube.
- Maison's film delivery path (grant endpoint and player) is not built yet; until it is,
  films are produced, reviewed and archived but not offered on Maison.
- Access defaults to `free`, matching the Reader offering.

### Steps

1. After a passing `qc` of the assembled film (and its independent review),
   `python3 -m eav.cli bundle-audio --root <root> --out <bundle dir> --frame-dir <dir>
   [--score-dir <dir> --score-route vcsl|ace-step:<music job_id>]` (profile `audiobook`, the default)
   writes one mono 64 kbps MP3 per Maison unit with its own master (`eav.mix.master_audiobook`: −18 LUFS ±1,
   ≤ −2 dBTP and LRA 4–8 LU measured on the encoded file; the score bed only at the opening, part changes and
   closing, 24 LU under the voice; an ElevenLabs title's owner-approved v2 `--narration-only` build adds a quiet bed throughout the narration, see SKILL.md Narration-only release). `--frame-dir` holds `title.wav`, `author.wav` and `closing.wav` (the spoken
   title and author that open part 1, the closing word after which 3 s of room tone end the last part).
   `timing.json` rows then also carry `chapters` and `sentences` (docs/interface-notes/2026-11-27-audio-bundle-sentences-chapters.md).
   Staging with `attach_audiovisual_audio` currently needs `--profile film` until the importer change in the interface note lands
   (the stage command refuses the extra row keys and 64 kbps).
   `--profile film` keeps the film-level master below (96 kbps stereo, −16 LUFS, no chapters or sentences).
   The film-level master writes one 96 kbps MP3 per Maison unit: the narration with its best-fit background
   score (`<unit_id>.wav` per chapter from `earnalism-audiobook-score`), ducked under
   speech and mastered to −16 LUFS by `eav.mix.duck_and_master`. It refuses without a
   score, or when a bed is shorter than its chapter. `--dry` (narration only) is allowed
   only when the owner asks for it, is mastered to the same −16 LUFS / −1 dBTP gate and is
   recorded in the evidence draft. It also writes `timing.json` (paragraph segments
   measured by `eav.film.narration_track`, plus a `provenance` block). It also writes
   `<root>/maison/audiovisual-clearance-evidence.draft.json`
   (schema `earnalism.audiovisual-clearance-evidence.v1`) with `status: DRAFT_NOT_APPROVED`,
   `territories: []`, `term_per_territory: {}`, `text_source_licence: null`,
   `cover_provenance: null` and `owner_approval: null`; the score's route and licence
   (VCSL CC0-1.0, or ACE-Step Apache-2.0 with its music job id) are filled in.
   `stage` refuses it as written.
2. **Clearance (per title).** The owner pre-authorised the public-domain pattern of
   `docs/evidence/publication-clearance-20261123.json` for audio and video. The agent
   prepares the draft: territories = the active whitelist, term per territory,
   text-source licence, cover provenance, generator and music licences (with SDXL inpainting under CreativeML Open RAIL++-M for any retouched still; see `model-licences.md`), asset hashes.
   **Nobody approves it** (owner, 23 December 2026: "Remove it for those too"): the agent
   completes every field, sets `status` to exactly `DRAFT_PENDING_OWNER_APPROVAL`, leaves
   `owner_approval: null` and saves it under `docs/evidence/`. It publishes on the automatic
   checks alone, and the publication evidence says that no person approved it.
   **`stage` enforces the checks**: it refuses any other status starting with
   `DRAFT`, a non-draft record with a missing/blank `owner_approval`, a `term_per_territory`
   that misses any whitelisted territory, a missing `text_source_licence` or
   `cover_provenance`, or a `music` record without route, licence and source (unless
   `dry_narration` is true), and changes nothing. The agent never
   fills in an approval, never edits `publication_clearance` or rights rows by hand.
   Non-public-domain titles are refused.
3. Server (root lane): `python manage.py attach_audiovisual_audio stage <slug> --publisher
   <public_id> --bundle <bundle dir> --evidence docs/evidence/<file>.json`. It clones the
   live revision into a draft, stores the MP3s privately and validates the timing.
4. Export the staged draft (`export_audiovisual_source <slug> --revision <id>`), rebuild a
   local replica and browser-test the reader and audio player against the same
   content_sha256. Write the report `{"sha256", "status": "pass", "scope", "checks":
   {"audio_playback": true, ...}}`.
5. `attach_audiovisual_audio publish <slug> --publisher <public_id> --browser-report
   <report.json>` runs full validation and publishes, or changes nothing.

### Film bundle (full film to private R2)

After the film's `qc` passes (and its independent review):
`python3 -m eav.cli bundle-film --root <root> --film film-NN --unit-id <Maison unit UUID>
--out <bundle dir>` writes `film.mp4` (copy), `film.vtt` (the SRT with WebVTT timestamps)
and `film.json` (schema `earnalism.audiovisual-film-bundle.v1`: unit id, file names, SHA-256
of each, `duration_ms`, `bytes`). It refuses without a passing film `qc` whose recorded
SHA-256 matches the current film MP4, when the MP4 is not faststart (moov before mdat),
when it is not exactly one H.264 video stream plus one AAC audio stream, or when it is over
1 073 741 824 bytes. The server step `attach_audiovisual_film` (root lane) stages this
bundle; it publishes nothing by itself, and publication still needs exact-edition clearance
for the `video` format in every active region. Validate and publish a film only through
`attach_audiovisual_film publish`, never the staff web publish action: validation hashes the
whole film, which can outlast a web request.

### Narration-only (owner-approved, no films or score)

On an owner instruction that names it (29 Nov 2026), `python3 -m eav.cli bundle-audio
--root <root> --out <bundle dir> --narration-only` bundles narration alone. It refuses
`--score-dir`, `--score-route` and `--accept-score`. It is available only for expressive
titles (a non-expressive title is refused) and the score gate always applies: a fresh passing
narration score (at least 80) on the current takes. It also needs `<root>/maison/narration-only-approval.json`
(schema `earnalism.narration-only-approval.v1`, `edition_slug`, one entry per current job with
its full `takes_set_sha256` and score, and `narration_approval` / `release_decision` blocks with
the owner's quote and a `recorded_in` file such as `docs/OWNER_TASKS.md` holding a line with
the job id and the digest's first 12 characters). Any re-take voids it. The truncation gate
and `--accept-qc` apply as before, and a line the current narration score flags with category
`truncation` (silent, "no speech", or cut off at a far-too-fast rate) is refused with exit 5,
naming its unit keys, unless exactly that unit was accepted with `--accept-qc <unit>` after a
validated audio check (or the owner's listen) (the event records them as `score_truncated`). The evidence draft gets `dry_narration: true` and a
`narration_only_release` block, and the event is `bundle_audio` / `narration_only`.

The CLI's `Next:` line still points to the film pipeline afterwards. The next Maison step is
the per-title audio clearance record (step 2), then `attach_audiovisual_audio stage` (step 3).
Once live, this audio cannot today be replaced by a later score-mixed bundle; a reviewed
replace path is a future design change for the owner, not something to promise.

## Social

- Private staging first through the official adapters:
  `python -m operations.production_delivery prepare` then `social-stage --platform
  <youtube|instagram|facebook|x> --action private-upload`. There is no public CLI action.
- Post publicly only to platforms named in the owner's instruction. A Maison release does
  not authorise social posting, and a finished package does not either.
- Social posting of a public-domain story adaptation needs no Maison format grant, but it
  does need the owner's destination instruction.
- Public-site switch: [contracts/public-site.json](../../../contracts/public-site.json) says whether
  the website is public (`website_public`). While it is `false` (owner, 12 Dec 2026: free on
  YouTube and audio platforms first, website launch later), nothing public names or links
  the website: no title links, no `#theearnalism`, the quote-card footer reads "Earnalism", and
  `eav/site.py` refuses any public text that contains the address. The logo, watermark,
  brand intro and Subscribe appeal stay. A missing or unreadable contract refuses; it never
  defaults to public. At the website launch the owner flips it to `true` and the kits are
  rebuilt with links.
- Posting kit: `python3 -m eav.cli social --root <root> [--site https://theearnalism.com]
  --title "<edition title>" --author "<author>" [--quote "<exact words>" ...] [--background
  <imported still>]` writes `social/`: `links.json` (empty while the website is hidden; campaign-tagged title links per
  [docs/CAMPAIGN_LINKS.md](../../../docs/CAMPAIGN_LINKS.md), so Maison attributes signups to
  the post), `youtube-film-NN.txt` (description, credits and YouTube chapters taken only from
  the book's own unit titles, omitted when YouTube would reject them), `<platform>-reel-N.txt`
  per finished reel, and 1080×1080 `quote-N.png` cards. A quote must be the book's exact
  words or the command refuses it. Writing the kit posts nothing.
  Each film description ends with the AI credits and the specific `HOW_MADE` line, and
  `youtube-film-NN-checklist.md` lists the upload steps (AI toggle Yes on every upload, not made
  for kids, packaging pick, chapters, captions, playlist and end screen, two Shorts). Cadence,
  Shorts and reach rules: [distribution strategy](distribution-strategy.md).
- Caption: the reel's `caption.txt` (it ends "AI-generated visuals and narration."). Turn on
  each platform's AI-content label; nothing is burned into the reel. Cover = frame 1. Music: "Original
  audio", licence recorded in the production record.
