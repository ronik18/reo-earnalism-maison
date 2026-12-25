# Clip review: Earth flagship version 8, shots 10 to 13 (v23a re-renders)

Reviewer: an independent AI model (Claude) that made none of these clips.

Date: 25 December 2026. Compared against the clips `master-v22/edl/edl-v22-master.json` uses for shots 10 to 13 (their
hashes on disk matched the edit list). Findings answered: V22-09, V22-03, V22-04 of
`full-master-review-43fc7d23608c-20261225.md`. Scene row: es03 of `prove/contract-v18.json`; captions
`captions/earth-stops-v7.6.en.srt`. The maker's proof and notes were not opened.

## Verdicts

| Shot | New clip | sha256 | Verdict | Reason |
|---|---|---|---|---|
| 10 | `diagram-master-v23a/shot-10-finished.mp4` | `52e0d7d10c6e59e33ec46d251c1bb74d5ff70e578f0133bf3344cd6b4e2ac980` | ACCEPT AS CLIP | V22-09 met here: the source line's capitals rise from 35 to 41 px and it reads at 390 px wide. The chart sits about 105 px higher to make room, with no overlap or clipping. Words, figures, bar ratio and order of arrival are unchanged. The orange card ends about 34 px below the emblem's box. |
| 11 | `diagram-master-v23a/shot-11-finished.mp4` | `55985025ec89894ef5ec92715e30a443b82f1d9e9ecbb8d5a727bad33bfef4c6` | ACCEPT AS CLIP | The "Nothing would be flung into space" line is larger (capitals 35 to 40 px) and clears the globe's arrows. The globe sits 8 px higher, which makes the vertical jump smaller at both cuts. The rest looks the same. |
| 12 | `diagram-master-v23a/shot-12-finished.mp4` | `d3a4b67d73fcfef1b612a789d3b748b0a8253295e58c20ed19b59ea5b789fdb1` | ACCEPT AS CLIP | V22-03 fixed: "weight at the equator" fades in with the bar (from frame 8, full at about frame 14) instead of after about 3 s. The later frames match the replaced clip apart from encoding noise. |
| 13 | `composite-master-v23a/shot-13.mov` | `857cabade4991d80e45c93a2672f3a42494b8f1b2884158c603b16444256df21` | ACCEPT AS CLIP | V22-04 softened, not removed (see below). Over the first 36 frames the same plate is reframed: the globe starts further left, nearer where the last one sat, rises from dim, and eases into the old framing. Frames 36 to 141 are identical to the replaced clip. No new edge, seam or text fault seen. |

No clip is sent back.

## Checks common to all four

- Frame counts 234, 157, 166 and 142, 1920×1080, 24 fps, equal to the replaced clips. Codec, profile, pixel format
  (yuv420p for 10 to 12, yuv422p10le ProRes HQ for 13), range, matrix, primaries, transfer and duration also equal.
- All decode to the end with no error.
- No text enters the top-right emblem area on any frame. In shot 13 only the planet's surface passes under it, as
  before.
- Cuts 9→10 and 13→14 are unchanged. Cuts 10→11 and 11→12 are the same or slightly steadier. Cut 12→13 is discussed
  below.

## Shot 13 and V22-04

- The cut itself still jumps in scale: the globe goes from a radius of about 280 px (end of shot 12) to about 656 px
  (the replaced clip opened at about 677 px), and its centre still moves far up the frame.
- What is better: it opens at about 39 per cent brightness and reaches nearly full level in about half a second, so the
  large globe no longer arrives at once. The camera eases in and out, where the old one started at full speed. Its
  fastest edge movement is lower (about 24 px a frame against about 32).
- What it costs: a dim opening of about ten frames, and a camera move of 1.5 s where the old one took about 0.6 s. The
  move is a reframe of the whole picture; the surface does not turn against the disc.
- I judge it at least as good as the replaced clip. If the whole-film review still finds the jump, the smallest next
  step is a smaller starting globe (closer to shot 12's size and height) in those same first frames.

## Left as before (not faults of these renders)

- Shot 10: "more than 4x" shows about 1 s before the second bar and its label arrive.
- Shot 11: the unit square has no name for about the first 4 s.
- Shot 12: the weight panel's full text is still brief (owner-accepted).
- Shot 13: the panel reads "Not modelled: friction and coastline effects", shorter than the wording in es03.
- V22-09 also names notes outside these four shots; they are not covered here.

## Not judged

Nothing was watched in real time and nothing was heard. The verdicts rest on decoded frames, full-size and 390 px wide
stills and frame-difference figures. Judder or smoothness of the shot 13 camera move at normal speed, the timing of text
against the spoken voice (checked only against caption times) and the assembled master are not covered. These verdicts
accept the clips as clips only; they are not acceptance of the film.
