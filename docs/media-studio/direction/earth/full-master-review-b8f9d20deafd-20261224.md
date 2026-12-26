# Earth flagship: whole-film adversarial review of version v2 (24 December 2026)

**Candidate:** `production/audiovisual/earth-stops/master-v17/media/private-master-v17.mp4`,
sha256 `b8f9d20deafd64021dafc4d3865709bf8360d8f10d9650b1a2a199d6ae47d499` (checked: matches).
13,323 frames, 24 fps, 555.125 s, 1920x1080. **Contract:** `prove/contract-v11.json`.

**Reviewer:** an AI reviewer that made no part of the film.
**I did not watch it in real time and I heard nothing.** A transcript or a meter is not listening.
No paid or metered call was made. This is not acceptance, a rights clearance or a release decision.

## What was inspected

- First view from decoded frames, written down before opening any earlier review or maker's note: contact sheets,
  full-size checkpoints, phone-width (390 px) sheets, consecutive-frame strips in moving shots, frame-difference of
  all frames.
- Sound: measured (`ebur128`, silence detection), compared with v1 bit for bit, and transcribed offline
  (faster-whisper `small.en`). `eav audio-check` run on the master.
- Comparison with v1: every frame differenced at 480x270; changed places looked at side by side.

**Not inspected:** real-time motion and transitions with sound; any listening; the reference pack (rows R-ref);
source pages for the facts; chart values against data files; lossless pixel identity of shots 24 and 34; caption
timing against reliable onsets; the Shorts; thumbnails as pictures.

## First view: what the film promises and delivers

**Promise:** what happens if Earth stops rotating, in three separate cases (sudden stop, slow fade, no spin left),
saying what is computed and what is not modelled, with no forecast.

**Delivers:** the question and the 1,674 km/h stake within about 4 s; a case chip on screen throughout; a recap
(7:23-8:02); a real-Earth coda (8:02-8:46); credits, "Coming next", logo, Like and Subscribe. The structure is
clear and the globe shots are good. The emblem watermark is small and I never saw it cover text.

**Where it is unclear without the sound, or looks wrong:** see the new defects below. In short: several devices are
unlabelled (spin dial, white dot rows, a white curve at 0:36, a hollow ring at 4:28); the weight change at
1:32-1:38 has no direction; the core demonstration at 4:51-5:03 is tiny and then starts empty; diagram shots are
far flatter than the globe shots; small grey notes cannot be read on a phone.

## Sound compared with v1 (`master-v15`, sha256 `4f2313ee...`)

The audio of v2 is **bit-identical** to v1: same MD5 for the copied AAC stream and for the decoded PCM. Both read
-14.1 LUFS integrated, LRA 2.9 LU, true peak -1.9 dBFS. So every sound fault in v1 is still here, including 2.0 s
of near silence at 8:46.6-8:48.6. Equality says nothing about quality: nobody has listened (the mix record says so too).

## 1. Status of v1 defects D01 to D21

**12 FIXED, 9 OPEN, 0 REGRESSED, 0 UNTESTED.**

| ID | Status | Evidence on v2 |
|---|---|---|
| D01 | OPEN | 7 rights rows still `commercial_use: unverified` (was 64), one of them in this film (the cloud estimate); release check on file says HOLD and names an older master |
| D02 | OPEN | found no model video review bound to this sha |
| D03 | OPEN | bus, cube, car and rock, striped ball and panel now have a horizon or shading but are still flat cartoon beside the renders |
| D04 | FIXED | dimmed globes are inside the three circles at 0:24.2 |
| D05 | FIXED | a dashed latitude line is now drawn and the arrows lie along it (the line itself is unlabelled) |
| D06 | OPEN | silence measured 526.63-528.63 s; audio unchanged |
| D07 | FIXED | "-178 °C" and "+117 °C" |
| D08 | FIXED | a globe now accompanies the text of shot 52 |
| D09 | OPEN | part fixed: the emblem now stays at 7:27.8; it still leaves mid-shot at 0:53.3-0:57.6 to make room for the time-lapse box |
| D10 | FIXED | "air", "sea", "core" are much larger |
| D11 | FIXED | credits have a dark plate; the next-film sub-line reads at 390 px (credits still small) |
| D12 | FIXED | heading "The sea and the Moon" sits on a plate, clear of the ring |
| D13 | FIXED | "5° N"; register row F-46 exists |
| D14 | OPEN | shot unchanged; no free fix without altering the composite |
| D15 | OPEN | tag "In 2015" stays over the 2020-2025 bars; still no negative scale |
| D16 | FIXED | "per cent" both times |
| D17 | FIXED | frame differences at 1:42 and 3:50 ramp; no one-frame step |
| D18 | FIXED | Sun arrow clear of the note; no overlap seen at the other places (the 4:57 leader still runs close to its note) |
| D19 | OPEN | "hovering" is still struck through |
| D20 | OPEN | image hashes now match the files, but `release/media/thumbnails.json` names master `822418ad...` and description v8 says the master is PENDING |
| D21 | FIXED | `derived-night-soft-v15` is dated; the decision log quotes the policy wording |

## 2. New defects (none critical)

| ID | Time | Severity | What is wrong | Free fix |
|---|---|---|---|---|
| N01 | 4:59.2-about 5:03 | medium | shot 38 opens on a core with no flow drawn (bare core at 4:59.4); scene es09 says it must not open on an empty or still core. The texture churns, but nothing shows motion of the liquid | flow arrows from the first frame |
| N02 | 4:51-4:59 | medium | the line is typed out as a paragraph over an ordinary globe; flow, currents and field are in a thumbnail inset unreadable on a phone (es09: the picture must show the line) | make the core schematic the main picture; drop the paragraph |
| N03 | 1:32-1:38 | medium | "about a third of a per cent" never says the weight **rises** (es03 asks for the weight rise) | label "rise" and animate it upward |
| N04 | 2:22-2:29 | medium | globe marked "today's continents" beside "600 million years ago" reads as a contradiction | reword: "600 million years ago (continents shown as today)" |
| N05 | 3:54-4:09, 4:36-4:45 | low-medium | the Moon is a flat grey half disc and the wind belts a striped beach ball, a sharp drop from the renders | shaded, textured spheres from existing assets |
| N06 | 6:12-6:19 | low-medium | "3.8 cm a year" with only a faint ring: the outward drift (es10) is not legible silently | label "moving away", visible outward arrow |
| N07 | 5:05-5:16 | low-medium | a dot runs along a 30,000-year line but no field is drawn or fades | draw field lines that fade with the dot |
| N08 | 4:14-4:20 | low | on-screen fragment "take the Moon only" reads as broken | "using the Moon only for scale" |
| N09 | 1:56-2:02, 2:30-2:53, 7:42-7:50 | low | dial with no label (it is labelled "spin" only later, at 4:48) | label "spin" on first use |
| N10 | 4:28; 3:14-3:25; 8:22-8:25; 0:36 | low | unexplained hollow ring, two white dot rings or rows, white curve | label or remove |
| N11 | 0:48-0:57 | low | two disclaimer boxes, a speed card and an arrow at once | merge the notes |
| N12 | e.g. 2:41, 3:52, 6:30, 8:14 | low | small grey notes unreadable at 390 px | one minimum size, brighter |
| N13 | records | low | I found no mix6 narration or music stems in the checkout I had, so the narration floor and ducking cannot be retested; the maker's figure for the floor is exactly -18.0 LUFS, with no margin | export the stems and record their hashes |

## 3. Contract rows: 17 PASS, 3 FAIL, 23 NOT TESTABLE BY ME (43)

| Row | Verdict | Evidence in one line |
|---|---|---|
| R-ref-R01 | NOT TESTABLE BY ME | reference pack not available to me |
| R-ref-R02 | NOT TESTABLE BY ME | same |
| R-ref-R03 | NOT TESTABLE BY ME | same |
| R-ref-R04 | NOT TESTABLE BY ME | same |
| R-ref-R05 | NOT TESTABLE BY ME | same |
| R-ref-R06 | NOT TESTABLE BY ME | same |
| R-CLASSES | NOT TESTABLE BY ME | script checker passes; sentence classes not re-judged against sources |
| R-A1 | PASS | `check-script-v7.7.py`: no problems, exit 0 |
| R-A2 | NOT TESTABLE BY ME | v1's failure is closed; on-screen numbers not exhaustively audited |
| R-A3 | NOT TESTABLE BY ME | sources not re-read |
| R-A4 | PASS | three cases tagged on screen and named in the captions; no mixing seen |
| R-A5 | PASS | weather and magnetic-field passages carry limits in caption text and on screen |
| R-A6 | PASS | none of the unsupported popular claims is asserted in the captions |
| R-A7 | NOT TESTABLE BY ME | earlier review record not re-read |
| R-B1 | NOT TESTABLE BY ME | a 0.3 % flattening cannot be measured on these lit discs |
| R-B2 | PASS | no stopped-Earth map; cross-sections marked schematic |
| R-B3 | NOT TESTABLE BY ME | axes and units seen, 1.09 and 1.78 bars reach plausible lengths; data files not diffed |
| R-B4 | PASS | air, cloud and rotation move eastward in the strips inspected |
| R-B5 | PASS | edit list holds only earth-scene, vector and title-card lanes |
| R-B6 | PASS | same |
| R-C1 | FAIL | tool's strict word error rate 4.60 % (limit 3 %). With the team's written-form mapping 2.63 %; I found no substantive word error. The row's text says the normalisation is the tool's |
| R-C2 | NOT TESTABLE BY ME | -14.1 LUFS and -1.9 dBTP pass; narration floor needs the exported stem. My own reconstruction of it was not valid and is not used; the maker records -18.0 |
| R-C3 | NOT TESTABLE BY ME | no stems; maker records 12.9 LU |
| R-C4 | NOT TESTABLE BY ME | pronunciation needs hearing |
| R-D1 | PASS | every 6 s window changes; the credits drift (8:49-8:58) is very faint |
| R-D2 | PASS | question and stake inside 15 s |
| R-D3 | PASS | 9:15.1 |
| R-D4 | PASS | coarse count 35-38 % after dropping photograph, composite and small-globe shots; thin margin, disc areas judged by eye |
| R-D5 | PASS | no flash frame, flicker or duplicated step found |
| R-E1 | FAIL | the ledger must have no blank rows; `ai-still-ocean-first-image` (release Short 2 and older masters, not this film) has no date |
| R-E2 | FAIL | `derived-cloud-estimate-8192`, a data layer credited in this film, says `commercial_use: unverified` |
| R-E3 | PASS | decision log carries the label decision with the policy wording (record) |
| R-E5 | PASS | no agency named as owner of a figure outside credits and the two picture captions |
| R-E6 | PASS | two-author source line on screen about 5:07-5:16, legible at 480 px |
| R-E7 | NOT TESTABLE BY ME | caption on all 88 frames, cap height about 6.5 px at 390; photograph not rebuilt for pixel identity |
| R-E8 | NOT TESTABLE BY ME | caption on all 156 frames, about 6.5 px; same limit |
| R-E4 | NOT TESTABLE BY ME | publication gate |
| R-F1 | NOT TESTABLE BY ME | muxed captions equal the SRT (140/140); timing not reliably measurable with my recogniser; word check not re-run |
| R-F2 | NOT TESTABLE BY ME | principal's title and thumbnail review |
| R-F3 | NOT TESTABLE BY ME | description v8 states what is illustrative; source list not diffed; master still PENDING in it |
| R-F4 | PASS | 1920x1080 H.264 and AAC, `moov` before `mdat` |
| R-G1 | NOT TESTABLE BY ME | v1 and v2 are registered by sha256 with spend; closure needs corrections revalidated |
| R-G2 | NOT TESTABLE BY ME | comparison records not re-audited |

**Rejection criteria not satisfied:** X-C1 and X-EF-H6 (rights not cleared), X-C7 (no model video review of this sha).
X-FS-1 and X-FS-2 pass. The rest I cannot close. **Scene items failing:** es09 (N01, N02), es03 (N03).

## 4. Scorecard (0-10, only what I inspected)

| Dimension (weight) | Mark | Basis |
|---|---|---|
| Source accuracy (25) | null | sources not re-read |
| Visual fidelity (20) | 7.5 | globes and limb shots good; diagrams flat and uneven |
| Motion and continuity (20) | 8.0 | decoded frames only: smooth and clean; hard style jumps between shots |
| Story and learning (15) | 7.5 | clear frame of three cases; unlabelled devices, text walls, weak core demonstration |
| Voice, music, captions (10) | null | I heard nothing |
| Platform composition (10) | 7.5 | safe layout; small notes and insets fail on a phone |

The four marked dimensions give 49.75 of their 65 points. Even with 10 in both unmarked ones the total would be
**84.75, under the contract's 90**; visual, story and platform are under the 80 % floor. These are one reviewer's
judgements from stills and strips; a different mark from v1's review is not by itself a change in the film.

## 5. What to change, in order of score gained per effort (no paid service)

1. **One label-and-wording pass over the vector specs**, then re-render: N03, N04, N06, N08, N09, N10, N12, D15,
   D19. Lifts story and platform for little work.
2. **Rebuild shots 37 and 38:** large core schematic, flow from the first frame, no paragraph (N01, N02); add the
   fading field (N07). Highest gain on story, and closes the es09 failures.
3. **Keep the emblem and declutter shot 7** (D09, N11); enlarge small insets.
4. **Redraw the flat objects** in one lit style matched to the renders: bus, car, rock, Moon, wind belts, panel
   (D03, N05). Most work and the largest gain on visual fidelity; without it visual is unlikely to pass 8.
5. **Fill the 2 s silence** (D06) and export the stems (N13); re-run the audio checks on the new mix.
6. **Records:** clear or replace the cloud-estimate layer, date the blank row, re-pin the release pack to the
   final sha (D01, D20, R-E1, R-E2).
7. **After the last picture change:** the matched-reference rows, pixel identity for shots 24 and 34, and a model
   video review of the exact final sha (D02). R-C1's strict figure will not change with picture work; how the row's
   normalisation is read is for the principal, not for this reviewer.

No mark here covers how the film sounds. That remains judged by nobody in this review.
