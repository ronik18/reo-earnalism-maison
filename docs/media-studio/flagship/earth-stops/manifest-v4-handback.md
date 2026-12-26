# Manifest v4 hand-back

Paper plan only. Nothing was rendered, recorded or composited. The narration (`script-v7.md`, 1,393 words, 75 sentences) is untouched. Files made: `direction-manifest-v4.md`, `check-manifest.py`, this file. Nothing else was edited; no git command that changes anything was run.

## What changed from v3, by finding

| Finding | v4 |
|---|---|
| N-1 | R04 host is a global view: moving full-disc clip MV-3 (shots 59, 61, 64) plus full-disc plate PL-1 (shot 31). Regional oblique plate PL-11 (shot 34) is supplementary only. |
| N-2 | Old 59 and 62 are now shots 61 and 64, moving (MV-3 extended to 20.1 s). Shots 05 and 13 reuse MV-2 frames. Old 35 is now a vector card (shot 35). Old 52 is now shot 54 with a cloud-free plate. |
| N-3 | Glint off in all clips, no label points at one. "Air" tied to the cloud layer. Sea drawn as schematic arrows over open ocean, labelled schematic. |
| N-4 | Latitude inset on an equal-area (sine) scale; band labelled "western half of the horizon" (shots 23, 24, 56). |
| N-5 | Case-three cloudy plates carry low-opacity clouds and "today's clouds, for place only" at first use per section; night-light shots carry "today's lights, for place only"; shot 34 tagged "Today". |
| N-6 | R-D4 computed shot by shot as written. 247.3 s counted of 576.2 s = 42.9 per cent (need 35.0 per cent). Shots 49 and 50 (PL-12, 2.6 per cent fill) do not count. Full-disc views enlarged to 91 to 95 per cent of frame height so they pass the one-third area test. |
| N-7 | No pause sits on shots 23, 24, 26, 27, so none was lengthened and no narration added. R05 and R06 exposure grows by reuse (shot 29 shows PL-9 then PL-10). |
| N-8 | One real change each for old 13, 29, 36, 40, 44 (now 13, 29, 36, 42, 46). |
| N-9 | Ends on the moving Earth (shot 64, reverse push). "not at a standstill" is on screen 3.1 s before the end card, using a new 1.5 s silent closing hold (pause P12). Last chart is one bar pair. |
| N-10 | Crop and camera path differ at every reuse. Second pole-on plate PL-13 is conditional on render time; fallback stated in the manifest. |
| N-11 | One drift rate, 6 degrees a second, in all clips; label "about 1,400 times real speed" (derived, flagged). |
| N-12 to N-16 | Captions and credits as decided; see the mapping table in the manifest. |
| N-17 | The list below. |
| 2-03 | Human-scale schematic inset on shot 02. |
| 2-07 | No ground-level view. |
| 2-13 | The 40.8 s no-planet run is broken by plate shots 37 and 40; the longest run in that section is now 16.8 s. |
| 2-14 | Not closable on paper. 10:00 is met only at about 143.9 words a minute or faster. |

## Checker output (final, verbatim; run as `python3 -I check-manifest.py`, exit code 1)

```text
shots: 65
sentences: 75 in script, each covered exactly once and in order: True; word stream 1393 = 1393 (required 1393); splits inside a sentence: [29, 31, 68]
shots: 65; shot durations sum to 576.2 s; master 576.2 s (9:36.2) at 150 wpm, inside 8:00 to 10:00: True
master at 140 wpm: 616.0 s (10:16.0); inside 8:00 to 10:00: False; over ten minutes by 16.0 s
speech 557.2 s at 150 and 597.0 s at 140; pauses 14.5 s; end card 4.5 s; pace for exactly 10:00: 143.86 wpm (speech alone at 140 plus the end card: 10:01.5)
pauses: 14.5 s in 12 pauses (need 12.0)
lanes: only earth-scene, manim and title-card (no generative shot); case tags: every shot has exactly one of the four tags
plate share (R-D4 as written): counted 247.3 s of 576.2 s = 42.9% at 150 wpm (need 35.0%, i.e. 201.7 s; margin 45.6 s); 42.9% at 140 wpm; all plate shots 268.7 s = 46.6%
plate shots that do not count: 49 (2.6% fill, 10% cover, 6.0 s), 50 (2.6% fill, 12% cover, 15.4 s)
seconds at 150: still plate 207.8, moving plate 60.9 (of which reused frames 16.8), vector 269.7, card 37.8; total 576.2
newly rendered moving seconds: 44.1 (cap 45.0); clips: MV-1 14.8 s = 355 frames, MV-2 9.2 s = 221 frames, MV-3 20.1 s = 482 frames; frames in all 1058
cues: 363 (13 highlights, pulses or holds, not counted); longest stretch without a real change (limit 6.0 s): 4.8 s at 150 (shot 34), 5.1 s at 140 (shot 34); MOVING shots are continuous motion and are not measured
longest stretch in one visual mode: 36.0 s at 150, 38.6 s at 140 (limit 40)
longest run with no rendered planet: 36.0 s at 150 (shots 09 to 12), 38.6 s at 140 (shots 09 to 12) (limit 40)
longest run with no counted plate shot: 70.3 s at 150 (shots 47 to 52), 75.1 s at 140 (printed, no limit)
still-plate rule: 14 STILL shots carry a cloud layer, none of them under a sentence in the motion list (28 sentences): True; moving shots: 01, 02, 05, 07, 13, 37, 59, 61, 64
references R01 to R06 exposed on counted plate shots: R01 31,59,61,64 (23.3 s); R02 23,56 (12.4 s); R03 24 (4.8 s); R04 59,61,64,31 (23.3 s); R05 27,29 (8.4 s); R06 26,29 (11.6 s)
on-screen numbers: 151 number tokens in the on-screen text and cues, uncovered by the numbers table or the script: 0
ending: last picture before the end card is shot 64 (MOVING); "not at a standstill" is on screen 3.1 s at 150 and 3.2 s at 140 before the end card (need 3.0)
review findings mapped: 21 of 21
problems: 1
  - R-D3 at 140 wpm: master 10:16.0 is over 10:00 by 16.0 s (cannot be closed on paper: the speech alone plus the end card is 10:01.5; needs a pace of 143.9 wpm or faster, or an owner cut)
```

The single failure is deliberate and visible: R-D3 at 140 wpm. It is a property of the script (speech alone at 140 wpm plus the end card is 10:01.5), so no shot plan can close it. At 150 wpm the master is 9:36.2.

## What I could not do

- Close R-D3 at 140 wpm (see above). It needs a measured pace of 143.9 wpm or faster, or an owner decision.
- Verify any frame fill or overlay cover: they are computed from stated camera geometry and layout, not measured on renders.
- Make the 11 firm still renders, the conditional PL-13, or the three clips. Newly rendered moving time is 44.1 s of 45 s (0.9 s spare); render time for MV-3 at 2560 x 1440 is not measured.
- Source "about 1,400 times real speed" and the camera caption "400 km, 5 N" from `sources.md`. Both are film properties, listed in the numbers table as derived; the principal may drop them, which also removes the time-lapse label.
- The contract text itself names no specific shot numbers; R-B4, R-E3 and one line cite "direction-manifest-v2-proposed.md" only by reference. The lists below are for whoever re-points those procedures.

## Shot numbers for the contract's procedures (v4 numbering)

v3 to v4 renumbering: 1 to 36 unchanged; old 37 becomes 37 and 38; old 38 becomes 39 and 40; old 39 and up add 2 (old 62 is 64). The end card is shot 65.

- R-B4 (air, sea and ground after the stop, east): shots 02, 05, 06, 07, 09, 13, 14, 54. Moving host shots: 02, 05, 07, 13. Global R04 host: 59, 61, 64 (clip), 31 (still).
- R-A5 (not-modelled and limit statements): hot and cold, shots 29 to 32; weather, shots 33 to 35; magnetic field, shots 36 to 42.
- R-E3 (narration-to-picture alignment): every narrated shot, 01 to 64.
- R-ref hosts: R01 31, 59, 61, 64; R02 23, 56; R03 24; R04 59, 61, 64, 31; R05 27, 29; R06 26, 29.
