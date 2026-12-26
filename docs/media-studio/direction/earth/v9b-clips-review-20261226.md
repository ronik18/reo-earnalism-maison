# Earth, version 9 lane B: eight rebuilt clips against the clips in use (26 December 2026)

Reviewer: an independent AI model (Claude Sonnet 5.6), not a person, which made none of these clips

Judged on decoded frames: full-size stills, frames at 390 px wide, the reveal frames, strips of consecutive
frames, frame-to-frame change over each new clip, and the joins with the neighbouring shots in
`master-v23/edl/edl-v23-master.json`. Against: the lane B rows of `v9-fix-list-20261226.md`, contract
`prove/contract-v19.json` (es06 to es08, R-E7, R-E8, R-D4, the 6-second rule) and the captions file
`captions/earth-stops-v7.6.en.srt`. Every new clip is 1920x1080, 24 fps, BT.709, with the frame count of the
clip it replaces.

Clip paths are under `production/audiovisual/earth-stops/media/`.

| Shot | New clip | sha256 | Verdict | Reason |
|---|---|---|---|---|
| 23 | `composite-master-v24b/shot-23.mov` | `7805420391cf3c51efe2aaaca9b9b585ebc643c99a49d09c296e582650faf88c` | ACCEPT AS CLIP | Fix done: the two notes sit at the top under the case tag, about 40 px, whole from the first frame and readable at 390 px. The picture changes only where the notes were and are; "west" and the Sun arrow are as before. |
| 24 | `composite-master-v24b/shot-24.mov` | `8bb3fd6bd95a2e9011b3001b5ee38cf57b1d21eaa274aef1c8c782f41b34689f` | ACCEPT AS CLIP | Fix done: the inset and its text are larger (about 40 px). Photograph and caption are unchanged: on all 88 frames no decoded 10-bit sample differs from the clip in use outside the inset box, and a fresh crop and resample of the source file (sha256 as in the contract) matches to codec error, never enlarged. Caption word for word. The inset stays on dark sky; "a year" and its clock arrive cleanly. |
| 25 | `composite-master-v24b/shot-25-finished.mp4` | `1855775fbee1d90baa60df87730cbf8532df2f0c058e7e24a269df05f45bd2cd` | ACCEPT AS CLIP | Fix done: the long bar grows with "the Sun's drift", so no lone glowing block. "today's spin" is in by about frame 7 and the bar reaches it at about frame 23: a short, clean lead ahead of the bar and the words, not an empty box. "not to scale" is larger; the sum row, "24-hour day", check mark and globe are unchanged. |
| 29 | `composite-master-v24b/shot-29-finished.mp4` | `da227274d356b0b01b95c1e6293fadb9ae184e98ee3d1a6f1b856d3dd50b75ff` | ACCEPT AS CLIP | Fix done: the box arrives with both lines together (frames 1 to 5), never empty. The three notes are larger and readable; globe and day-night sweep are unchanged and the box does not touch the globe. |
| 30 | `diagram-master-v24b/shot-30-finished.mp4` | `75c9eaf3d3d4a74398f8a493447c06039eb3fff78d7dfa63fc93b260a465e60a` | ACCEPT AS CLIP | Fix done: the data credit, now three lines, is well clear of "almost no air" and about 40 px below "+117 °C". All reveals arrive without overlap; Moon, figures and tag unchanged. |
| 32 | `composite-master-v24b/shot-32-finished.mp4` | `5eb361af6981fe7c32c81c6e74f97960cb5385b67fd5ce24a9ee61353be95479` | ACCEPT AS CLIP | Fix done: Earth and Moon are larger, Moon to Earth about 0.27 (true size ratio), and the cloud note is spaced. Nothing overlaps. Note, not blocking: the gaps are tighter (about 22 px Moon to Earth, 28 px tag to Moon, 12 to 25 px Earth to the year bar at the start). |
| 34 | `composite-master-v24b/shot-34.mov` | `3c83282c3ae5a8ece5dddf95cb8a7405b84907955ad572a712aaed3a19daa80b` | ACCEPT AS CLIP | Fix done: caption and inset are larger and readable at 390 px. Composite pixels unchanged outside the lettering: on all 156 frames, outside the old and new lettering boxes, no sample on the picture differs from the clip in use (only single 10-bit steps in black space). Caption word for word, clear of disc and glow; tag "Today"; inset in black space, not struck through. Note: the inset box opens a few frames (about 0.3 s) before its second statement fades in. |
| 35 | `composite-master-v24b/shot-35-finished.mp4` | `437110c9aea01961f515f530342bea8ee8ddf043ca7dbbe014a5446fb0bd46e3` | SEND BACK | es08's test on the film's own Earth: yes, a first-time viewer could take the bands as showing where today's winds blow over particular places (below). Also, once dimmed over the real clouds the bands are hard to tell from weather. |
| 35 | `composite-master-v24b/featureless/shot-35-finished.mp4` | `3ef72f1a7b806917572742d3b4a5aaba45e3f4e8507323795323488396487e86` | ACCEPT AS CLIP | The one shot 35 build accepted. No land, sea or coastline, so the bands name no place. Streaks dropped; bands dim over frames 126 to 142 (band level about 92 to 80 of 255, band contrast down about a third), visible as a step at 390 px and still visible after; second line whole from frame 138 (about 2.9 s, was 1.7 s). "Today", heading, "schematic" from the first frame, turn arrow and "the planet's turning" present; no arrows on the surface, no named belts, no numbers, no band edge at 30 or 60 degrees. |

## Shot 35: could the bands be read as today's winds over particular places?

**Yes, for the build with the film's own Earth.** The card says "TODAY'S WIND BELTS"; the globe is plainly the real
Earth with real clouds; and nine crisp-edged bands sit at fixed latitudes across the Sahara, the Atlantic, South
America and Europe's side of the north cap. A first-time viewer has under nine seconds and reads the heading and the
picture first. The tag "schematic, band positions are not real" is there on every frame and the streaks are gone, but
the tag asks the viewer to disbelieve what the picture shows. The row's words are that a "yes" fails that globe so
that the featureless one is used.

Smallest correction: use the featureless build above. No change to the main build short of removing the land and sea
was found that would answer the question "no".

Limits of the accepted fallback, not blocking: nothing on the globe moves, so apart from text and the arrow the frame
is still from about 0.4 s to 3.9 s and from 5.9 s to the end (inside the contract's 6-second limit), and the turning is
told by the arrow and its label only. The flat banded-ball look that the fix list mentions is not cured; es08 allows it.

## Seen in the rows but unchanged from the accepted clips (not reasons to send back)

- Shot 23: the screen says "view from 400 km above 5° N"; the row quotes "view from a point 400 km above 5 N".
- Shot 29: "Not modelled: its temperatures" for the row's "how hot and how cold that world would get"; "satellite
  composite, not live".
- Shot 32: "for scale only" for "a sense of scale only".
- Shot 34: "year-long day: not that picture" for "a day that lasts a year: not that picture".

## Joins

Shots 22 to 26 and 28 to 36 were checked on the last and first frames (the join from 35 to 36 on the accepted build). No join shows a new jump, stray
lettering or a flash. No new lettering enters the top-right emblem area.

## What I did not judge

- Nothing was watched in real time and nothing was heard. Sound, narration, music and sync by ear are not judged;
  timing against speech is read from the captions file.
- No assembled master: watermark placement, assembly, loudness and the final encode are not judged.
- The quality verdicts of the reference rows (R-ref-R03, R-ref-R04) were not judged again; for shot 34 only the
  pixel identity of the picture was checked.
- The lossless frames from before encoding were not available; "unchanged" rests on identity with the clips in use.
- Motion was read from strips of consecutive frames and change measurements, not from playback.
- Facts and figures, rights and clearance are not judged.

I opened no PROOF.md. For shot 35 I read the render script and build manifest after viewing the clips, to check the
band latitudes and that the clouds take the ground's longitude. I had also seen earlier reviewers' rulings on earlier
real-geography builds of this shot; the ruling above is my own reading of es08 on this file.
