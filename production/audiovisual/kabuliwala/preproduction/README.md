# কাবুলিওয়ালা (Kabuliwala): pre-production pack

**Status: DRAFT. Nothing in this folder is approved. Zero spend.** Written 12 Dec 2026 by a root sub-agent for the owner and
root. No provider was called (no ElevenLabs, Modal, vidIQ, Canva or other generation, no balance or credit call), no
network was used, no `eav` command that writes a record was run, and nothing was committed.

This is **not a title root**. There is no `record.json` here and there must never be one: a title root is created only by
`python3 -m eav.cli init` from a Maison export that carries a passing public-domain clearance. Kabuliwala's clearance
(`docs/evidence/publication-clearance-kabuliwala-draft.json`) is `DRAFT_PENDING_OWNER_APPROVAL`, and the book has no Maison
edition yet. So `init`, `plan`, `job` and the rest wait. This pack is the thinking that can be done on paper first, so that
production can start as soon as the owner approves the clearance.

The work: Rabindranath Tagore, কাবুলিওয়ালা, first published in *Sadhana*, Agrahayan 1299 BS (1892). It goes out as an
audiobook in Bengali and English and as one animated film (film-01, Bengali, with an English derived-language film that
reuses the same pictures).

## Files

| File | What it holds |
|---|---|
| `README.md` | this page: status, inputs and the gate order to go live |
| `scenes.md`, `scenes.json` | the proposed 28-scene split of the 69 Bengali paragraphs (the split `eav plan` itself produces), with a beat, place, time of day, characters, mood, music cue and possible Wan beat for each scene, and the 1:1 English paragraph mapping |
| `world-bible.draft.json` | the world bible in the shape of Thakurda's `specs/world-bible.json`: characters with fixed visual lines (Mini at five and as a bride, Rahamat before and after prison, the narrator young and later, Mini's mother, constables, caravan, wedding household), places, props, palette and light, depiction rules, review list. Checked offline with the lexicon (`eav.periodcheck`, 0 findings), the stills negative-word rule (0) and the T5 estimate (every character line 20 to 62 tokens) |
| `cast-voices.draft.json` | the proposed narrator and character voices (Bengali: Subhajit, reused from Thakurda, plus Rahat, Israt and Girija; English: Magellan, single voice) in the `eav.cast-voices/1` shape |
| `audiobook.md` | the narration plan for both languages: voice briefs, Rahamat's speech, a pronunciation list, character counts, the ElevenLabs credit estimate, source-text points to check, and what the owner approves |
| `estimate.md` | the film cost estimate (Modal US$, scaled from Thakurda's settled costs and held to the US$10 per-title cap), the narration credits and the hosted-clip option. An estimate, not a quote |
| `risks.md` | identity drift, hands, child depiction, cultural sensitivity, period errors, violence, lettering, budget and the Thakurda lessons that apply, each with the gate that catches it |
| `look-development.md` | art direction, staging of the key beats, motion rules and the A1-A9 / M1-M3 quality bar, derived (not copied) from the owner's reference still of 12 Dec 2026; the medium choice (O1) is the owner's |

## Inputs (read only)

- Bengali source: `library/intake/kabuliwala/source.json` (one unit, 69 paragraphs, 15,012 characters, sha256
  `491d30c1…8c820`; Wikisource validated transcription of the 1951 Visva-Bharati *Galpaguchchha* reprint, CC BY-SA 4.0
  transcription layer). Manifest: `library/intake/kabuliwala/manifest.json`.
- English AI translation draft (scratchpad, `kw-en/kabuliwala-en.source.json`, 69 paragraphs, 17,558 characters, sha256
  `7b156933…0f68a` when read). It lines up 1:1 with the Bengali paragraphs. It is a draft: it still needs review, and it
  must carry the label "AI translation" on every surface. Its own clearance draft is
  `docs/evidence/publication-clearance-kabuliwala-en-draft.json` (edition slug `kabuliwala-en`, also pending).
- The skill `skills/earnalism-audiovisual` (SKILL.md and references) and the finished example
  `production/audiovisual/thakurda` (plan, specs, decisions.jsonl, the ledgers).

## The gate order to go live

Each step runs only when the one before it has passed. The CLI's `Next:` line stays the authority once a title root exists.
**Owner** means only the owner can do or approve it.

1. **Owner: approve the publication clearance.** Approve `docs/evidence/publication-clearance-kabuliwala-draft.json` (and,
   for the English, `publication-clearance-kabuliwala-en-draft.json`). Both are `DRAFT_PENDING_OWNER_APPROVAL`, cover the
   six active regions (IN, US, GB, SG, PH, TH) for the `reader` format only, and say audio and video need their own record.
   CC BY-SA ShareAlike applies to the delivered transcription; a cover with provenance the owner holds is still needed.
   Until this happens nothing below starts.
2. **Maison draft import** (book production, integration line): import the intake packet as a draft edition (and the
   reviewed English as `kabuliwala-en`). The editions stay draft or held, never published.
3. **Export.** On the server: `python manage.py export_audiovisual_source kabuliwala --out src.json`. Check that it has
   69 paragraphs and that `public_domain_evidence` is true. **Gap for the English film:** the eav derived-language lane
   (one set of pictures, an English voice chain) reads only the source export's `translations["en"]` block
   (`eav/langtext.py`), and `export_audiovisual_source` does not write a `translations` block today. Either the integration
   line adds it (export the `kabuliwala-en` text as `translations.en` of the Bengali export, an interface change owned by root),
   or the English becomes its own title root from a `kabuliwala-en` export, which would make a second picture set and a
   second Modal budget. Recommended: the first. The English audiobook alone could also go the narration-only way on a
   named owner instruction.
4. **`eav init`.** `python3 -m eav.cli init src.json --root production/audiovisual/kabuliwala --slug kabuliwala` (root, on
   the integration checkout; the ledger is pinned here). Then copy the drafts from this folder into the root
   (`specs/world-bible.json`, `specs/cast.json`, `specs/cast-voices.json` once the owner picks), never the other way round.
5. **Plan.** `eav plan` (expect the 28 scenes of `scenes.json`), `episodes --plan`, then `make` proposes the treatment and score
   arc. **Owner:** `make-confirm` (treatment: house style, no pack, as Thakurda; cast; score arc) and `make-quote --record`
   (the whole-run quote, priced from the real plan).
6. **Narration.** **Owner** picks the voices and the route (eleven_v3 scene takes, as Thakurda, or Eleven v4 passages) and
   approves the credits. Root generates takes inside the decided credits; `import-take`, `voicecheck`, `score` (gate 80),
   redo only failures (at most 3 takes per unit). **Owner listens (G3)**, Bengali first; English later in its own child
   root, with its own listen.
7. **Timing and paper edits.** `scene-timing` on every scene, then `plan-shots` per scene. **Claude plus an independent reviewer**
   approve each paper edit (`plan-shots --approve --by --reviewer`; R12: at most one Wan shot per scene; only the owner
   allows more). Identity anchors are picked before approval. `lookbook-check` on the bible.
8. **Price the film.** `film-estimate --root R --film 1 --rates rates.json`. **Owner:** `film-estimate --record --by` if the
   figure needs it. Hold the title to the US$10 Modal plan of `estimate.md` (see the note there on how the code reads the cap).
9. **Stills and clips on Modal, inside the cap.** Anchor stills, then film-wide stills (1 candidate), gates, local face and
   identity gates (Modal stills carry no gate output), reviewer checks, **owner picks**; then one A100 `film_clips` job for the
   Wan beats and every depth map; one batched re-roll round. Every job goes through `modal-request` → the `modal-jobs`
   workflow (root commits and pushes the request) → `modal-fetch` → `import`, and is logged in `decisions.jsonl`.
10. **Cue.** Score (VCSL local, plus an optional ACE-Step bed job), `sound-cues`, `cue --pick`, `cue --fx` for every scene.
11. **Film.** `film --shots` with the bookends (hook as a quotation with title and author as the byline, welcome voice-over,
    title and credits over the moving still collage, never a plain black card, official logo top-right, subscribe card).
12. **QC and score.** `qc` (faces, identity, new_info, hitches, black bars, loudness), `film-score` (gate 80), `episodes --score`,
    the minute anomaly review (eyes, pupils, hands, outlines, identity, background; doubt is a defect).
13. **Owner reviews.** The owner watches (G5) and gives the one title approval (`episodes --approve`). Then the English child
    root adopts the pictures (0 CU), runs its own narration, listen and watch.
14. **`bundle-audio`** (`--profile audiobook`), per language.
15. **Owner: audio clearance.** The per-title audio clearance record, completed and approved by the owner, then Maison
    `attach_audiovisual_audio stage` with a fresh browser report.
16. **Publish only when told**, only where told. The full film stays a private review copy until the Maison film path and the
    title's video clearance exist; social destinations get reels, Shorts and trailers only, on the owner's instruction.

## What needs an owner decision now (no spend involved)

- The clearance approval (step 1), and the cover.
- How the English reaches eav (step 3): a `translations.en` block in the Bengali export (recommended, root's interface change)
  or a separate `kabuliwala-en` title root.
- How Mini appears as a bride: at the text's age (about thirteen, eight years on) with decorous framing, as proposed, or another
  treatment (`world-bible.draft.json`, depiction_rules).
- Voices and narration route; English narrator (Magellan or Sakshi).
- Whether Kabuliwala is held to US$10 of Modal spend. `rates.json` currently reads a per-title cap of US$100,000 (the owner's
  9 Dec "Consider no cap on modal"), while AGENTS.md (8 Dec) and this brief keep US$10 per title; and the code refuses every
  request for a title whose override is below the title cap, so a `kabuliwala: 10` override cannot enforce it. `estimate.md`
  plans to US$10 either way.
- The source-text points listed in `audiobook.md` (a typo-like `কন্যারত্বের`, doubled chandrabindus, a missing opening quote, a
  `...।`), to check against the scan pages before the Maison import, because narration reads the text exactly.
