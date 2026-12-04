# Serial release feasibility (design item B9)

Date: 3 Dec 2026. Status: note for owner approval or rejection. Changes no behaviour; nothing here is started. Based on reading `library/models.py`, `library/services.py` (`_transition_revision`, `edition_units`, `publication_clearance_matches`), `operations/publication.py`, `docs/SCHEDULED_ACTIVATION_ACCEPTANCE.md`, `web/views.py` (title and play pages) and `client/player.tsx`. Note: the plan calls the model `EditionRevision`; the code class is `Revision` (table `maison_edition_revision`).

## What exists

- A title is a `Work`, with `Edition`s (one per locale/translation). An `Edition` points to exactly one `live_revision`. All content (units, paragraphs, assets, timing maps) hangs off a `Revision`, which is frozen once it leaves `draft` (model `clean`, service guards and PostgreSQL triggers).
- `Revision.scheduled_for` and `published_at` are per revision. Action `schedule` on a `ready` revision sets `scheduled_for` and queues an `OutboxJob` of kind `scheduled_publication` (`not_before = scheduled_for`); `operations/publication.py::process_scheduled_publication` re-checks version, hash and publisher authority and then publishes. Publishing retires the previous live revision of that edition and moves reader state across (`move_reader_state`).
- `Unit` (kind chapter, lesson or episode) has `ordinal`, `title`, `duration_ms`, `preview`; it has no date or availability field. `edition_units()` returns every unit of the live revision. The title page and `client/player.tsx` list all units of that revision as parts/chapters.
- Access is decided per revision and per format (`access_policy` reader/audio/video: deny, free, paid), not per unit.
- Publication clearance is exact-edition: `publication_clearance_matches` requires `validation_evidence.publication_clearance` to match the revision's `content_sha256`, every active region (IN, US, GB, SG, PH, TH), the offered formats and each ready asset's sha256.
- Acceptance gap already recorded in `docs/SCHEDULED_ACTIVATION_ACCEPTANCE.md` (19 Nov 2026): `run_maintenance` did not scan `Revision.scheduled_for`; the outbox job is the scheduling path. Whether the scheduler has run automatically in production is not evidenced in these files and is not claimed here.

## What a weekly part release needs

1. A way for part N to be visible from a date while the title page, player and download list show only released parts.
2. Part N's text, audio and film to be cleared for all six regions before it is visible, without re-clearing parts already live.
3. No stale cache: the catalogue purge (`queue_catalog_purge`) must fire at each release.
4. Reader progress, queue and offline downloads to survive a release.
5. Honest copy: a "coming" calendar must not imply audio or film that is not ready.

## Options

### A. Each part as its own scheduled edition (or work)

- Meaning: model each part as a separate Edition/Work, each with a one-unit revision, scheduled weekly through the existing `schedule` action.
- Files touched: none in the model; content import and seeding; `web/` title page and catalogue would need grouping logic to show parts as one title (templates, `catalog_query`, `web/views.py`), plus player queue across editions (`client/`).
- Migration: none for the model, probably a grouping field (series) if parts are to appear as one title; that is a data-model change.
- Six-region clearance risk: low per part (each part is exact-edition cleared), but N clearances per title, and catalogue search/SEO sees N titles.
- Size: medium to large, mostly the grouping UI. Changes the approved data model only if a series field is added; without it the experience is poor.

### A2 (variant, uses only existing mechanics). One edition, successive revisions that each add the next part

- Meaning: revision 1 contains parts 1-2, revision 2 parts 1-3, and so on, each scheduled weekly; publishing retires the older live revision and moves reader state.
- Files touched: none in code; content process only.
- Migration: none.
- Risk: every weekly revision has a new `content_sha256`, so the full six-region clearance (text, assets, formats) must be redone and recorded per revision; the "exact-edition" rule makes this the heaviest legal workload per week. The part already live is re-validated each time. Anchors and timing maps are per revision, so reader and audio positions rely on `move_reader_state` and `anchor_revision` continuity, which this path has not been tested for with a growing revision.
- Size: small in code, large in operations. Does not change the approved data model, but stretches the clearance rule.

### B. Per-part availability dates on one edition

- Meaning: add `available_from` (nullable datetime) on `Unit`; `edition_units`, the reader/player/download endpoints and the title page filter on it; a maintenance step (or the existing outbox) purges cache at each date.
- Files touched: `library/models.py` (`Unit`), a migration, `library/services.py` (`edition_units`, `get_reader_document`, audio/video delivery, downloads), PostgreSQL frozen-row triggers (field would sit inside a frozen revision, so it must be mutable outside the content hash or the dates are fixed at freeze), `web/views.py`, `templates/web/title.html`, `client/` player and reader lists, tests across `library`, `web`, `client`.
- Migration: yes. Changes the approved data model.
- Six-region clearance risk: the whole title is cleared once, before any part is visible, which fits the rule well; the risk is that a hidden part can leak through any endpoint that does not filter by the date (reader, audio, video, download, search index, sitemap, preview cut), which would be publication of uncleared-looking, unreleased content.
- Size: large; the leak surface is the main cost.

### C. Announce parts as a calendar while publishing the whole title

- Meaning: publish the whole title as today (one clearance, one revision) and run a public "one part a week" reading/listening calendar on the title page, newsletter and YouTube, with no gating.
- Files touched: optional static copy in `templates/web/title.html` or a content page; no model change.
- Migration: none. Does not change the approved data model.
- Risk to clearance: none. Weakness: no gating, so it does not create the "wait for the next episode" habit that competitors monetise; it only shapes marketing. With Free access on, there is nothing to gate behind anyway.
- Size: small.

## Recommendation

Start with C (no code, no clearance change, can run on the next published title) and measure with the demand gate whether visitors return weekly. Hold B until the counters show a return-visit habit worth gating and the owner approves the data-model change (it is the only option that changes the approved model; A changes it too if a series field is added). Do not use A2 for production without a legal confirmation that per-revision clearance can be done weekly at acceptable cost. Owner approval of this note is the gate; no option is started.

Not verified: that the scheduler has fired automatically in production; that per-unit filtering covers every delivery endpoint (not audited); effort sizes are rough judgement, not estimates from measurement.
