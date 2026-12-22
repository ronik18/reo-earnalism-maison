# Thakurda: defect register for the repairs (22 December 2026)

Times are on live cut j (sha256 `8df59ffc…`), which is **not** in this container (no `.mp4` of it). This register is a reading of records; no media was judged.
**Status rule.** FIXED = an independent reviewer verified the repair on actual media. OPEN = the defect stands (cut j unchanged, or the scene held), even where a repair asset exists. UNTESTED = a suspected fault, or a maker's claim, not yet checked independently on the media. REGRESSED = a repair made it worse.
**Count: FIXED 0, OPEN 16, REGRESSED 0, UNTESTED 9 (25 rows).** No repair has been written into any cut.

Evidence keys (`path` @ commit; D/ = `docs/media-studio/direction/thakurda/`):
- DIR `D/repair-direction-20261222.md` @1c98f7fc; LS `D/native-listener-sheet.md` @1c98f7fc
- AS `D/repair-assets-20261222.md` @11fc8346; F3A `D/repair-f3-answer-20261222.md` @a58b3c2f
- HOLD `production/audiovisual/thakurda/proposals/repair-f3-20261222/edit.HOLD.json` @c7053e58 (branch `codex/literary-v2-20261217`)
- SRC `D/source-check-20261222.md` @6503ede9; PU `D/pickups-20261222/README.md` @e76d212a
- SPL `production/audiovisual/thakurda/jobs/thakurda-AD-AF-20261222/splice-proof.json` @85aaaf8c (branch `codex/ws-b2-thakurda-af-20261222`)
- R5 `production/audiovisual/thakurda/specs/v2-f01s008/round5-results-20261217.json` @102a6369; RUN `D/section-s-runbook-20261222.md` @ca0aa675

Owner of the next step: **root**, **WS-B2** (the other workstream, timeline owner), **listener** (native Bengali), **owner**.
"Now?" = what can be checked from bytes here. "Asset only" never closes a row: that needs the cut.

| Id | Time | Sev. | Defect | Status | Evidence | Next | Now? (file, sha256 prefix) |
|---|---|---|---|---|---|---|---|
| F1 | 00:00-00:28 | high | Welcome shows several elders before the story starts | OPEN | DIR; AS 6 (specified, not built) | WS-B2 | No: no clip built |
| F2 | 08:07-08:19 | high | Malformed hands; tobacco packet changes owner at the cut | OPEN | DIR; AS 2 (no-generation clips) | WS-B2 | Asset only: D/repair-assets-20261222/clips/`THK-F2-W2-twoshot.mp4` 1815244b, `THK-F2-B-giver.mp4` d44711bb |
| F2-N1 | 08:07 | medium | Seated hands crowded in the start still; framing must keep them out | UNTESTED | AS 6 (maker: framed out) | root (reviewer) | Yes for the clips: same two files |
| F3-I | 09:19-09:28 | high | A bearded, grinning other man speaks the old man's invitation | OPEN | DIR; F3A 1-3; HOLD (nothing written) | WS-B2 | Asset only: D/repair-f3-answer-20261222/clips/`THK-F3-S2-sandals.mp4` 8163d570; D/repair-assets-20261222/clips/`THK-F3-S3-invitation.mp4` 95d2afbf |
| F3-R | 09:39-09:43 | high | The same other face (with fan) gives the reply about rain | OPEN | F3A 4 (hold agreed; no substitute) | WS-B2 | No repair exists |
| F3-V | 09:24 | medium | Grandfather's voice heard as much younger (owner packet) | UNTESTED | DIR; LS L4 | listener | No cut-j audio here |
| F3-B | 09:30-09:31 | low | Possibly clipped breath | UNTESTED | LS L5 | listener | No cut-j audio here |
| F4 | 20:10-20:12 | medium | A word possibly spoken three times; caption changes early | UNTESTED | DIR; LS L1 | listener | L1c yes: title `narration/narration-elevenlabs-4c5a4e84{,-u1,-u2}/f01s020-005.wav` 6fcb45a7, 25476647, 77d2fe40 |
| F5 | 22:54-22:57 | high | Film cuts from Kusum's accusation to the victim smiling | OPEN | DIR; AS 3 (proxy-source clips) | WS-B2 (re-render from j's picture) | No: built clips are from a proxy still |
| F5-F | 22:47-22:54 | high | Animated take may show a distorted face | UNTESTED | DIR (take rejected 14 Dec, after j) | WS-B2 (frame check) | No: clip not here |
| F5-M | 22:47-23:08 | unrated | Phrase music sits over her line | UNTESTED | DIR; LS L2c | listener, then WS-B2 | No: stems and cut not here |
| F6 | 27:14-27:26 | high | Two men apart under "clasped me to his chest", then a different man speaks | OPEN | DIR; AS 3 | WS-B2 | Asset only: D/repair-assets-20261222/clips/`THK-F6-*.mp4` (hashes in AS 1) |
| F6-G | 27:14-27:21 | high | The embrace itself is never shown | OPEN | DIR (spec NA-28-EMBRACE) | owner (generation and spend) | No: needs a new picture |
| F6-N1 | 27:03-27:31 | medium | Old man's dress and room differ between pictures | OPEN | AS 6 | owner (edit or accept) | No |
| F7 | 28:01-28:20 | medium | Doubled last syllable, clipped piano note, logo sound jumps out | OPEN | DIR (owner trial repair not independently reviewed) | WS-B2, then listener L3 | No: no cut, trial audio or stems here (music folders hold records only) |
| T1 | 05:30 | unrated | Narration and captions say হবে; ruled reading is তবে | OPEN | SRC; PU; SPL (HOLD, private audition; re-cue needed) | listener, then WS-B2 | Pickup only: D/pickups-20261222/audio/`p1-f01s005-sentence-t01.mp3` 43d912b5 |
| T2 | 27:24 | unrated | "জানতুম ভাই" lacks না | OPEN | SRC; PU (marginal on duration); SPL | listener, then WS-B2 | Pickup only: D/pickups-20261222/audio/`p2-f01s028-003-seg1-t02.mp3` 9d3e006a |
| T2-V | 27:24 | unrated | New dialogue sounds unlike an elderly speaker in the splice audition (independent read-only audio critic) | OPEN | SPL `finding_2` (HOLD) | listener; WS-B2 | Pickup yes (as T2); the splice was made in memory only |
| R-FACES | 02:24, 05:14, 05:42, 07:38, 08:24 | medium | Old man's face changes between neighbouring pictures | OPEN | DIR; AS 6 | owner (Version 2 or accept) | No |
| R-DRESS | 27:00, 27:40 | low | Narrator's dress differs between pictures | OPEN | AS 6 | owner | No |
| N-BANDS | 09:33, 27:31, 27:53, scene 23 shot 6 | low | Black bands inside the source pictures may show as bars | UNTESTED | AS 6 | WS-B2 | Stills here (e.g. `f01s010-5--c1.png`); on-screen effect needs the cut |
| N-PAN | whole film | low | Planned sideways drifts may render as plain pushes | UNTESTED | AS 6 (read from code) | WS-B2 | No cut |
| L7/L8 | various | unrated | Possibly misheard words (27:40, 24:53 and the L8 list) | UNTESTED | LS L7c, L7d, L8 | listener | No cut-j audio; unit recordings not mapped here |
| V2-5 | V2 scene 19.2-23.6 s | medium | No black-haired young neighbour in shot 5, against shot 3 | OPEN | AS 4, 6 | owner (a further round) | No |

## Section S, kept separate: Version 2, f01s008 shot 4 (j 07:53.7-07:57.3 slot). Repairs none of the rows above.

| Id | Sev. | Defect | Status | Evidence | Next | Now? |
|---|---|---|---|---|---|---|
| S (counted in OPEN, 25th row) | high | Shot 4 has no candidate without a high defect (round 5: independent reviewer, 1 high) | OPEN | R5; RUN 0 (authorised run unspent, not dispatchable at preparation) | root with WS-B2 | No: no section S candidate exists; `D/repair-tools/continuity_345.py` is ready for one |
