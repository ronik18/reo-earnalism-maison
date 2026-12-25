# Earth version 7, lane C (shots 15, 16, 48 to 52): proof-still review

Reviewer: an independent AI model sub-agent (Claude Sonnet 5.6) that made none of these stills or their code. It saw
still images only: no clip, motion, cut or sound. It is not the owner, a lawyer or an audience. 25 December 2026.

Method: proposal and current stills compared first, then the maker's note and code. Neighbours taken from frames of the
master v21 file (shots 14, 17, 18, 19, 47, 53). Word times are estimated from the v7.6 caption cues, not heard.

## Verdict per shot

| Shot | Verdict | Better than now? | Smallest change before render |
|---|---|---|---|
| 15 | **FIX** | Yes: lit, readable globe and a large dial | "depends on how slowly": `a = ease(t, 5.0, 5.4)`, not 4.0 to 4.4 |
| 16 | **FIX** | Yes: equator and polar radius drawn on the globe | Delay the bulge emphasis and "about 21 km" to the spoken sentence (below) |
| 48 | **PASS** | Yes: clouded globe like its neighbours; ends exactly on 49's first globe | none |
| 49 | **PASS** | Yes: larger clouded globe; labels clear of ring and emblem | none |
| 50 | **FIX** | Yes, but two new marks are badly placed | Move both chips, drop the leader line (below) |
| 51 | **PASS** | Yes: much better lit, same text, matches 50's framing | none required |
| 52 | **FIX** | Globe yes; the added arrow no | Delete the spin arrow and the "today's spin" chip in shot 52 |

## Required changes

**15.** The phrase is half visible at frame 100; the current clip shows none there and first shows it near frame 112.
Its clause starts at frame 104 and "depends" is likely near frame 130. Starting at 5.0 s still leaves about 2.5 s on
screen with the carry-over into 16.

**16.** The note says cue times are unchanged; they are not. "about 21 km" appears at frames 230 to 240, but the current
clip shows it only between about frames 310 and 335, and the sentence "so the equator bulges out by about twenty-one
kilometres" runs from frame 266 to 366. Keep `grow` (the shape flattens as the polar radius is named), and:
- light-blue bulge fill alpha: `0.95 * ease(t, 11.6, 12.4)` instead of `0.95 * grow`;
- amber pulse: `bul = ease(t, 11.6, 12.4) * (...)`;
- label and leader: `d = ease(t, 12.6, 13.0)`.

**50.**
1. "passing place after place" sits across the middle of the globe, and its long leader crosses the map; on the last
   frame it joins the tether into one line from the chip to the satellite, which reads as a second signal. Delete the
   leader `stroke`, and put the chip above the ring at about (920, 190).
2. The "hovering" chip lies on the orbit ring and hides the direction arrowhead (frame 300), and it is struck about
   1.5 s before "instead of hovering" is said. Use `h = ease(t, 12.5, 12.75)`, strike `ease(t, 12.6, 12.95)` (still
   about 2.5 s on screen) and `hy = min(1030.0, sat[1] + 150.0)`.

**52.** A full eastward arrow labelled "today's spin" stands for about 4 s under "Case 3: no spin left". This is the
disagreement of G06 and LR-055, and "today's" also clashes with the case tag. The narration already says the spin would
have to be taken away. Without the arrow the shot is still clearly better than now (lit, clouded globe).

## Notes (not blocking)

- On-screen words: "today's spin" should go. "passing place after place" adds no new claim and answers G07's "label the
  passes". The amber equator and dashed radius in 16 add no words and agree with the narration.
- Contract: no cloud layer on 15 and 16 (es04); inset caption, both radii, 21 km, dial with no numbers, case and
  "Today" tags, 23 h 56 min, 35,786 km and the energy line are all present. No still shows text under the emblem.
- Brightness: 15 and 16 are clearly brighter than the current plates and than 18 and 19. They sit well after 14, and 17
  is clouded and darker but lit. The 16 to 17 and 52 to 53 cuts still need checking on rendered frames.
- Spin marks: 15 and 16 turn eastward and slow, as the case says; 50's satellite laps eastward over fixed ground; 51's
  arrow is under "Today" and agrees. The equator in 16 lies on the north Brazilian coast, as it should.
- 390 px (downscaled stills): large labels read; "not to scale", "schematic, not to scale" and the 48 note are small
  but legible.
- Optional, 15: give the opening tile the rounded corners of the corner tag so it does not change shape.
- Optional, 50: "not to scale" stacked on "ground: not turning" reads as one block.
- Optional, 51: the Case 3 lit equator lingers for half a second under "Today"; its `eq` stroke can go.
- The 18 dial still restarts at full after 15 and 16 have slowed (as it does now).

## Not judged by anyone here

Movement, speed of the turn and dial, fades, cuts, the new drifting stars in real time, and timing against the heard
voice.
