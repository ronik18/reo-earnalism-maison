# Earth: contract rows, evidence and clearances, 25 December 2026

Scope: candidate `T/master-v19/media/private-master-v19.mp4` (registered v4, sha256 `9609f033…`, 13,323 frames), rows of
frozen `T/prove/contract-v11.json`. `T = production/audiovisual/earth-stops`. Contract v12 (frozen during this work) differs
only in R-G1 (five revisions). Lanes `T/master-v20a` and `v20b` were being built at the same time: a newer master needs its
own measurements. This is an evidence note, not a contract verdict, a clearance or a publish verdict. Nobody watched or
listened in real time; no paid or Gemini call was made.

Read beside it: `full-master-review-3b5e337fdaae-20261224.md` (the rows asked about) and
`full-master-review-9609f0330621-20261225.md` (independent review of this file, 81/100). Where a verdict below differs from
the second, the reason is given.

## Read first

1. **A second unverified cloud map.** The small globe in diagram shots 10, 11, 12, 17, 21, 22, 25, 28, 32, 33, 44, 47, 48,
   51, 60, 62 is textured with a Commons day map (`2259add1…`) and a cloud estimate derived from the Commons composite
   (`1b577b30…`). Neither had a rights row. Both rows are now recorded, commercial use `unverified`. The v20a and v20b
   scripts change only the night lights, so they keep these maps. Fixing shot 07 alone does not close R-E2.
2. **One number has no register row:** "about 1,400 times real speed" (label on the time-lapse shots). No picture change is needed.
3. Release gate on this file: **HOLD**, all 11 gates.

## Rows

| Row | Verdict | Evidence and command | What remains |
|---|---|---|---|
| R-CLASSES | PASS | `python -B docs/media-studio/flagship/earth-stops/check-script-v7.7.py`: no problem; 1,362 words, 77 tagged, 53 factual (S16 D23 P12 M2); class support judged by the independent fact read | none |
| R-A2 | **FAIL** | 555 frames at 1 per second, OCR and number match against `flagship/earth-stops/sources.md`. Only unregistered number: "about 1,400 times real speed". (The v4 review's PASS was a spot check.) OCR match is by number, not meaning | add to `sources.md`: "A2.24 (class D) Time-lapse factor on the shot 1 label: 86,164.2 s (F-02.2, 23 h 56 min 4.2 s) / 60 s per turn on screen (direction-manifest-v4.md) = 1,436, shown as 'about 1,400 times real speed'." The same derivation is in `direction-manifest-v4.md` (its on-screen number table), which is not the register |
| R-A3 | PASS | exceptions for S64 and S20 approved (`decisions.jsonl`, 2026-12-22T16:04:52Z); S74 second source re-read today: https://maia.usno.navy.mil/information/what-is-eop, HTTP 200, 16,077 bytes, sha256 `c3fa58565e4039f643f6254c790d9fe688ee64528bc66bff0f43e2bd8082971e` (rows F-23.9, F-28.3). Other claims rest on the 22 December read | none |
| R-A7 | PASS | independent read of v7.7 on record, no high finding; script sha256 unchanged `c43fea79…` | the release gate still wants that read registered in `rights/script-clearance.json` |
| R-B1 | PASS, with limit | WGS 84 flattening is the default in `render/earth_spec.py`, no plate spec overrides it; spin west to east; tilt 23.44; `render/shots/measure-flattening.json`: 0.99714 against 0.99665, within half a pixel. (The v4 review did not measure: NT) | one measured frame only; it cannot resolve better than about 1/200 |
| R-B3 | PASS | decoded frames of chart shots 8, 10, 11, 12, 60, 63 against register values: cosine heights 1,674/1,184/0 at 0/45/90; 4.66 against 4.65; 24.3 against 24.06 (ratio bar, no axis); 0.33 on a marked zoom axis; shot 60 2015 bar about 1.26 ms, 2021 to 2025 bar heights 30:42:14:17:14 px as A2.22; shot 63 1.78 and 1.09 on a 0 to 2 axis | shot 60's negative side has no tick scale (V04 stub still open as a craft item) |
| R-C1 | **FAIL** | `asr-caption-check-0db88f85-20261224.json` (same decoded sound, `60b38ca0…`): strict 3.36 % (VAD 3.14 %, narration alone 2.99 %), limit 3 %. 1.02 % only with a written-form mapping the row does not allow. My rerun failed (model file missing) | owner question 1, or a narration pickup, or a rerun meeting the row as written |
| R-C2 | PASS | `ffmpeg -af ebur128=peak=true`: -14.1 LUFS, -1.9 dBTP. Narration-only short-term minimum -18.0 (at the limit) from `T/sound/mix6/mix6-record.json`, maker-run; stems not on disk | none |
| R-C3 | PASS | same record: lowest voice margin 12.9 LU (limit 12) | none |
| R-C4 | PASS | see below. (The v4 review: NT, because a recogniser cannot show pronunciation; the row's procedure names the Gemini check for that) | accent and stress: judged by nobody |
| R-D4 | STILL OPEN | builder record 38.3 % (stride 3; `master-v19/check-master-v19.json`). A stride-1 count of v18 gave 34.65 %, a fail; on v19 it was still running | finish the stride-1 count of v19; independent per-shot frame-fill and overlay check |
| R-E1 | PASS | `T/rights/assets.json`: every row has licence and a date; source, generator or dependencies recorded. Added today: dates on six older rows and six Inter rows, and the two diagram-map rows | the v8 end record names a Noto Serif Bengali font with no row (not used in this English film) |
| R-E2 | **FAIL** | see below | re-render with cleared layers |
| R-E4 | STILL OPEN | publication gate, outside production | at upload, by whoever presses publish |
| R-E7 | STILL OPEN | `python -B row-evidence-20261225/pixel_identity.py 24`: 88/88 frame hashes, 0 differing of 164,946,496 free pixels, source `cd0151a9…`; caption word for word on all 88 master frames; labels inside the marked inset. (The v4 review passed it on sampled frames) | independent check of cuts 23-24 and 24-25 with timestamps, encode defects, 390 px; final description |
| R-E8 | STILL OPEN | same script, `34`: 156/156 PNG and RGB hashes, 0 differing of 295,242,792, source `a2d98cb0…`; caption word for word on all 156 frames; tag "Today" | model video review of this shot (changed since v15); cuts 33-34 and 34-35, 390 px; `prove-defect` entries for D1, D2, D4, D5; final description |
| R-F1 | PASS | muxed captions equal `captions/earth-stops-v7.6.en.srt`, 140/140; `check_captions_v76.py` passes; Gemini word check w1 yes on the same sound and words (`sound/gemini-review/v15/results/es-v15-audio-01/`). Cue 130, "not shown" in two reviews, was measured before v7.6 moved it 139 ms earlier: it now starts at 490.82 s and the onset lies in 490.66-490.96 s, so within 160 ms. Cue 111 about +125 ms | upload the v7.6 file; `release/earth-stops.en.srt` is stale |
| R-F2 | STILL OPEN | two model reviews pass the three thumbnails; `thumbnails.json` names an old master (D20) | title and thumbnail review on the final file, then re-pin |
| R-F3 | PASS (draft v8) | `release/description-youtube-v8.md`: sources are opened rows, illustrative parts stated | re-pin to the final file. It says "one estimated" cloud map: there are two until re-rendered. `release/metadata/youtube-film.json` still says "AI next-film image": stale, do not upload it |
| R-G1 | STILL OPEN | v1 registered with spend; 3 revisions of 5 (v12); no new paid call | `prove/defects.jsonl` holds only v1's 21 defects, all `open`, four without a video time; enter v2-v4 findings and record retests |
| R-G2 | PASS | each reference comparison on file carries one of the four classes with what was inspected | none |
| R-ref-R01, R05, R06 | STILL OPEN | COMPARABLE on v15 (`reference-check-0db88f85-20261224.md`, R05 narrowly) and in the v4 review | a reviewer with the pack to write `eav ref-compare` records; that check found these three hold only if the matched view may be reprojected |
| R-ref-R02 | STILL OPEN | COMPARABLE, sunrise and layering narrowly, on v16b clips; v4 review NT (limb thickness and scale not measured; white band clipped, W07) | measure and judge on the final file |
| R-ref-R03 | PASS | shot 24 byte-identical since v14 (`7b2dc92e…`); COMPARABLE in two earlier independent comparisons and the v4 review. I did not open the reference pack | no `eav ref-compare` record yet (the gate reads that) |
| R-ref-R04 | STILL OPEN | COMPARABLE narrowly on v15; shots 34 and 37 re-rendered since; v4 review: layering and movement INSUFFICIENT EVIDENCE | independent judgement on moving footage |

### R-C4, item by item

Checked by the validated Gemini pronunciation answer (w2, one control, yes) on the identical sound, the recognition record
(none of these among its differences) and the v1 independent reviewer's comparison: 30,000 years; kilometres an hour; 1,674;
1,184; 6,378; 6,357; 23 hours; 24 hours and 24-hour; 27 days; minus 178; 243; 59; 12 hours; 13.7; 3.8; 35,786; 2.14; 360
million; 2024; 2015; 86,400; milliseconds; Newton; Venus; Mercury; Kepler; Celsius; centrifugal; cosine. Not spoken in v7.7,
so nothing to check: 1820, NASA, NOAA, Phobos, Mars, Deguen, Lasbleis, geostationary.

## R-E2: what is open and how to close it

| Map | Where | Made from | State |
|---|---|---|---|
| `derived-cloud-estimate-8192` (`edf908c0…`) | shot 07 only | Commons `Land_ocean_ice_cloud_hires.jpg` (`1b0dad77…`, 8192x4096), NASA 2048 clear composite (`417bd479…`), NASA `cloud_combined_2048` (`cf8624a2…`) | commercial use unverified |
| `derived-cloud-map-3840-diagrams` (`1b577b30…`) and `commons-land-shallow-topo-3840` (`2259add1…`) | small globe of the 16 diagram shots | Commons 3840 px thumbnails of the same composite and of the land map | commercial use unverified |

- Read at NASA on 25 December (`T/rights/pages/blue-marble-2002-record-20261225.json`, with URLs, hashes, quotes): the 2002
  Blue Marble is offered to "educators, scientists, museums, and the public"; NASA content is not copyright in the US;
  factual, non-endorsing use needs no explicit permission; acknowledge NASA. That is about NASA's files.
- The Commons file against NASA's 2048 composite: mean difference 1.02 of 255, correlation 0.9999 (control pair 73.35 and
  0.665). Same picture, not the same bytes. The 8192 NASA file was not reached (`visibleearth.nasa.gov` refused by the proxy).
- The owner's rule that Earth imagery comes from the named NASA sources is also not met by a Commons input.
- Codex had not answered this question on pull request 136.
- **Recommended, no cost:** re-render shot 07 and the diagram globes using only rows already recorded from NASA hosts
  (cloud: `nasa-cloud-2048`; day: a `derived-day-8192-*` map), then composite and review the changed shots. Fine cloud detail
  is lost on shot 07; the diagram globes are small. Other ways: fetch NASA's 8192 file (needs the host allowed) and
  re-derive, or an independent rights reviewer accepts the content match.

## Rejection criteria

| Id | State |
|---|---|
| X-C1, X-EF-H6 | FAIL: used assets with unverified rights (R-E2) |
| X-C2 | STILL OPEN: captions and pronunciation shown above; R-A2 and R-C1 fail |
| X-C3, X-EF-H2, X-EF-H3 | STILL OPEN: no patch, seam or geography fault reported on sampled frames; motion not watched |
| X-C4, X-EF-H4 | STILL OPEN: lossless equality shown for shots 24 and 34 only; other repaired plates not re-run; no claim on the encoded master |
| X-C5 | STILL OPEN: Gemini audio answers clean, meters in limits; R-C1 fails; both output compositions must have been sent |
| X-C6 | STILL OPEN: v2 to v4 spend records add no paid call; a text search of `T` and `docs/media-studio` for key patterns found none; ledger and caps not audited |
| X-C7 | STILL OPEN (v4 review: FAIL): no model video review of this file; rights and platform checks open |
| X-EF-H1 | rests on the independent fact read; one unregistered label number (R-A2) |
| X-EF-H5 | STILL OPEN: the defect ledger is incomplete (R-G1) |
| X-EF-H7 | STILL OPEN: nobody reviewed footage and sound end to end in motion |
| X-FS-1, X-FS-2 | PASS (no class X sentence; no stopped-Earth map seen in either review) |

## Release gate

`releasegate.decide(T, <v19>, write=False)` with `PYTHONPATH=skills/earnalism-audiovisual/software`: **HOLD**, six regions held.

| Gate | Why |
|---|---|
| prove.verdict | no row verdicts entered for this file |
| script.facts, originality, ownership | fact reads not registered; popular treatments not compared; later sentences unread; publication contract missing; ownership record predates the owner's section CJ statement and is not updated |
| assets.rights | NASA and Commons rows on HOLD; review records not registered |
| voice, music, sound licence | take and synth rows without registered review records; music has no originality or platform Content ID check |
| narration.verification | record bound to another script; no authorised hearing record |
| regions.eligibility | NOAA name clause; ownership of the text |
| disclosure.attribution | `rights/disclosure.json` still a draft |

Most of these are records for an independent reviewer and the release preparer to file, not owner actions. Music Content ID
can only be read from YouTube's Checks after a Private upload.

## For the owner

1. R-C1: "May a new contract version count a number written in digits and the same number spoken in words as one word?
   Strict word error is 3.36 % against a 3 % limit; with that rule it is 1.02 %." This loosens a frozen rule, so it is yours.

Nothing else above needs an owner answer now. The press of Publish stays yours.
