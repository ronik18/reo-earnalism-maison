# বিচারক film-01: the Colab line, archived (superseded)

**Owner decision, 29 Nov 2026.** Main's film-01 line is canonical: the Modal runs of 26–27 Nov 2026, which feed
the live public audio sample. This branch's film-01 line (claude/great-gates-tpoz8n: the Colab runs of 23 Nov and
the film the owner approved and bundled on 26 Nov, mp4 sha256
`869ffc90bbe47c114e0b608e797b2f575893e38ef4025ce5d35864214fd6b84d`) is kept here as an archived, superseded record.
Its spend is still counted. Nothing is deleted.

## Why
Both lines reused the same job ids for different runs (narration-film-01-r2/-r3/-r4, music-film-01-r2/-r3/-r4,
stills-film-01-r3, and stills-film-01-r4, which main runs as a chunk group). One record cannot attest two sets of
bytes for the same job id and path, so main's entries stay in `../../record.json` and the ledger, and this line's
entries are kept here.

## Contents
- `record-entries.json`: this branch's record events and artifacts (paths and sha256) of those job ids, and of the
  film-01 assembly, qc, owner review and bundle of the archived film, exactly as they were on the branch.
- `ledger-entries.json`: this branch's ledger entries for those ids, exactly as they were. On the shared ledger they
  are kept as `<job_id>~archived-colab-20261126`: state settled, route colab, with a note pointing here, so the CU
  they used still count against the title and month caps without clashing with main's ids.
- `files/`: this branch's copies of the files main's line replaced in the tree (film-01 srt and timing, the job
  notebooks, build manifests and inputs.zip, the qc report and contact sheet). Every other file of the line is in
  git history at the branch commit before the merge.

No R2 or Modal object reference was renamed. `pilot/v5/root` (scene 14 v5–v14) is a separate root and is unchanged.

## Retired in the shared record (29 Nov 2026)
This line's film-01 stills, patch jobs, picks and hold were still active in `../../record.json` after the merge, so
`film` would have taken this line's picks-and-patches route for a rebuilt film-01. They are now ended there with the
record's own commands, which add events and change nothing else (every artifact, file, event and ledger row stays):
- `eav retire` (one `job`/`retired` event each, the replaced-job form of supersede: `eav supersede` is only for jobs
  that never ran, and these were imported): stills-film-01-r5, stills-film-01-r8-house, stills-film-01-r9,
  stills-film-01-r10, retouch-film-01-r9, touchup-film-01, edit-test3-film-01, and the scene-14 pilot rounds in this
  record, stills-pilot2/4/5/6/7-f01s014, touchup-f01s014-7-nomole, touchup-f01s014-9-onepupil and
  touchup-f01s014-9-onepupil-r2. Picks of a retired job are never used.
- `eav hold --film 1 --clear` (`hold`/`recorded` version 2, no keys; `holds/film-01.hold-2.json`): the 15 held keys
  of version 1 no longer apply.

After this, film-01's stills resolve by main's per-key rule (stills-film-01-r6 and -r7). Not changed here, because
they are not stills and choosing them is the owner's: `voice.json` and the ElevenLabs take
narration-elevenlabs-0bca7520 (which keep film-01 on the cinematic flow), film_clips motion-pilot6-f01s014 (its clips
are calibration labels), music-pilot3b-f01s014, and `film/film-01/bundle/` (this line's bundle descriptor, cited by
docs/evidence/audiovisual-clearance-bicharak-film-20261126.json).
