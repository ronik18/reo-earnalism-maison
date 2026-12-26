# Earth: open release rows prepared for revision 5 (25 December 2026)

Scope: the rows that do not depend on the new pictures (contract v14). Prepared by a sub-agent that is not a reviewer
of the film. **Nothing was watched or heard, and no picture was judged.** No paid call, upload, commit or contract edit.
The release gate, read again on master v19 (nothing written), is still **HOLD**. Paths under `T` mean
`production/audiovisual/earth-stops/`; support files are in `release-rows-v5-20261225/` beside this file.

| Row | State |
|---|---|
| R-G1 | Ledger brought up to date; **open** (24 defects open) |
| R-E2 and asset rights | **Blocked**: independent rights review, and which maps the final build uses |
| X-C6 | Audit done (below); one log gap filled; the row's verdict is a reviewer's |
| X-C4, X-EF-H4 | Array-level equality shown for the carried repairs; **not closed** (gaps below) |
| R-ref-R01 to R06 | **Ready to run on the final file** |
| Release records that need the final sha256 | **Ready to run on the final file** |

## R-G1: defect ledger

- Added D-022 to D-051 through `eav prove-defect`: D-022..D-034 = v2's N01..N13, D-035..D-043 = v3's V01..V09,
  D-044..D-051 = v4's W01..W08, each with the review's video times. Reviewer grades "low-medium" are entered as medium.
- 25 marked fixed, each only from a later independent review that lists it FIXED (decoded frames, not at speed):
  in v2: D-004, 005, 007, 008, 010..013, 016..018, 021; in v3: D-009, 022..025, 027, 029..032; in v4: D-035..037.
- 2 marked wontfix with the reason: D-019 (the contract requires the struck-out word) and D-028 (es09 forbids field lines).
- **24 open**: D-001, 002, 003, 006, 014, 015, 020, 026, 033, 034, 038..051. High: D-001, D-002, D-044.
  Nothing was resolved on revision 5.
- Still short of the row's words: D-001, 002, 020, 021 and 034 have no video time (whole-release or records findings).
  The ledger is append-only and no earlier row was edited.
- After the v5 review: resolve with `eav prove-resolve --root T --id D-0xx --status fixed --fixed-in v5
  --evidence "words: ..." --regression-checked --by "..."` (high severity needs what the command asks for).

## R-E2 and asset rights

Done:
- Three rows added to `T/rights/assets.json` for revision 5's new small-globe maps, which had none:
  `derived-day-3840-diagrams-v20a` (`d12a3da7…`), `derived-day-3840-diagrams-v20b` (`ab458361…`),
  `derived-cloud-cover-2048-diagrams-v20` (`67f95cb1…`). Each file's pixels were re-derived from the recorded NASA-host
  source rows (`d3438d27…`, `cf8624a2…`) and were equal. All are `commercial_use: unverified`, with open items; the gate
  holds them like any unreviewed row. Lane v20a's cloud copy has the same hash as v20b's.
- Stale wording: "The next-film preview is an AI image" removed from `T/release/web/metadata.json`. The film's end
  sequence v8 uses the Blender render `glimpse-ocean-render.mp4`, pinned by v19's build inputs and not AI. The stale
  text in `youtube-film.json` (description v6, "AI next-film image") is replaced by v9's, and its visibility is now
  `private`. Short 2 really uses an AI still, so its wording stays; that row is unverified and blocks Short 2, not the film.
- `T/release/earth-stops.en.srt` was the old v7.5; it is now a copy of v7.6 (`4e5ff8d8…`).

Blocked:
- No row may be marked complete without an independent rights reviewer's record. That includes the three new rows.
- Which rows the final film uses is file-bound. v20 rebuilds composites 07, 16, 49, 50 and 31 diagram shots, so
  `derived-cloud-estimate-8192`, `commons-land-shallow-topo-3840` and `derived-cloud-map-3840-diagrams` may drop out.
  Read the v5 build inputs, then set their `used_in`; drop "one estimated" from the description only then.
- `check_package_v9.py` fails 2: the two Commons rows' "proposed credit, not accepted" lines are demanded. The
  attribution loop in `check_package.py` does not apply `row_is_used`, though that function's docstring says a row not
  in the film is not demanded. **The checker was not changed**; if the rows drop out, a reviewer should decide that.

## X-C6: spend, caps, keys (read from repository records)

- Provider ledger replay: no duplicate reserve key; no Gemini reservation ever took a month past the US$8 soft or
  US$10 hard limit; RunPod stayed within its cap as raised by the owner. No open Earth reservation.
- This film's Gemini: 153 requests, US$1.558013 counted (17 Dec 120; 18 Dec 12; 22 Dec 19; 24 Dec 2), including one
  failed attempt at its known cost, retried once. These are priced-usage figures; no console bill figure is recorded.
- No RunPod or Runway reservation is this film's. Colab: 0.6 units settled (forecast 4.845) of 60. ElevenLabs:
  8,890 of 11,700 credits. Modal: 0.
- Gap found and filled: ten requests of 22 December (es-end-a01/a02, es-vc-s1..s7, es-vc-film; US$0.116188) had no
  entry in `T/decisions.jsonl`. One catch-up line was appended. Their authority is the standing 17 December Gemini
  quality-review amendment.
- Key-pattern search (provider key prefixes, private-key blocks, bearer and signed-URL markers) over tracked files under
  `T` and `docs/media-studio`, their git history, and the zip members there: **no hit**.
- One git-ignored, untracked file (`T/jobs/music-4285f52d/exchange.json`) holds signed links that expired on
  18 December. It is not in git.
- Before the next paid review: record the owner's words allowing that request (section CI covered one request only).

## X-C4 and X-EF-H4: repairs that carry into v5

- `repair_mask_check.py` (result `repair-mask-check.jsonl`): the 21 revision 4 composite repairs not rebuilt in v20
  (shots 1-3, 18, 19, 23, 26, 27, 29, 31, 36, 40, 43, 45, 46, 53, 54, 56, 59, 61, 64). Source hashes match, every
  frame was run, and **0 samples differ outside the declared boxes** in the arrays before encoding.
- Limit: the builds were made with earlier, partly uncommitted states of `rev_v19.py`, so the driver hash in all 21
  manifests differs from today's file. The note boxes are identical; this reconstructs the edit and does not prove the
  built bytes. The built files match their manifests' hashes, are lossy x264 and get **no pixel-identity claim**.
- Shots 24 and 34: shown earlier (`row-evidence-20261225/pixel-identity.jsonl`).
- **Not covered**: shot 37's revision 3 rebuild; earlier lettering repairs further up the source chain; the sea-ice
  mend inside the day map (`day_8192_june_ice`, which declares no permitted mask); the rest of the row's clauses.
- To run on the final file: the motion check of the lossy exports at the repaired places (the row asks for it).
  v19's diagram repairs are all superseded by v20 renders.

## R-ref-R01 to R06

- The private pack is in this session's scratch folder (not in the repository); all six hashes match the contract.
  It is session-specific: check it is still there, or fetch it again, before the review.
- `eav ref-compare` applies only to the attribute rows R02, R03, R04 (R03 also has no record yet). R01, R05, R06 are
  matched view and are recorded with `eav prove-test`.
- Commands and brief: `release-rows-v5-20261225/ref-reviewer-brief.md`; `ref_prepare.py` cuts the frames,
  side-by-sides and empty records outside the repository. Tried on v19; no verdict was given. Check its frame numbers
  against the v5 EDL.
- Known from the v4 review: R02 not judged (limb thickness and scale not measured; clipped band, W07) and R04
  layering and movement were insufficient evidence. R01, R05, R06 pass only if the view may be reprojected.

## Release records

After the final file exists, from the repository root (run it before any upload):

    python -B production/audiovisual/earth-stops/release/repin_final.py --master <final file>

Add `--no-cloud-estimate` only if the build inputs show no estimated cloud map. It fills `description-youtube-v9.md`,
`upload-sheet-v3.md`, `metadata/youtube-film.json` and `web/metadata.json`, copies the captions, re-makes thumbnails,
covers and poster from the file (D-020), and runs `check_package_v9.py`.

- Dry run on v19 into a scratch folder worked (555 s). The real run and `--no-cloud-estimate` are untested.
- Nobody has looked at re-made thumbnails; D-020 stays open until someone compares them with the master.
- If v5 changed any narration or timing, pass `--captions` with the new file and check chapter times.
- Do not run `release/make_pack.py`: it still pins V14 and would overwrite these records.
- `make_thumbnails.py` gained `--master` and `--out`; its default is unchanged.

## Other gate rows, not handled here

`script.facts`, `script.originality`, `script.ownership`, `voice.licence`, `music.licence`, `sound.licence`,
`narration.verification`, `regions.eligibility` and `prove.verdict` stay HOLD.
