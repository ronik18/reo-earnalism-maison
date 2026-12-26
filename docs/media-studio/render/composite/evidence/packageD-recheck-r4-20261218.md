# Independent re-check: tidy-pass builds of shots 02 and 03 (package D r4), 18 December 2026

Reviewer: the same independent reviewer as the earlier package D reviews. I judge and fix nothing. I compared each
build with the accepted build it would replace: shot 02 with the r3 build (b759d60f...) and shot 03 with the r2
build (eef10ab4...). Every judgement is from decoded frames. Real-time playback and sound are NOT ASSESSED.

## 1. Files

| Shot | sha256 | Frames | Encoding |
|---|---|---|---|
| 02 | 0fa17223878cc2cf48e46eb5b646f5ae9d0fc56ec29374431db3c2cf9f6b2aad (verified) | 107 | apch, yuv422p10le, tv, bt709/bt709/bt709, 24 fps |
| 03 | 86c06c1c5e7efaf98dd85a6bf48fc6586a891506f649e963829fb7bd833a13fb (verified) | 221 | the same |

## 2. Frame-by-frame comparison with the accepted builds

I decoded both builds of each shot in full, one shot at a time, and compared the 10-bit planes. A pixel counts as
differing when its Y moves by more than 16 code values.

**Shot 02** (67 of 107 frames bit-identical, all planes):
- Frames 0 and 10-75 are bit-identical. Frame 0, the cut frame from shot 01, is equal.
- Frames 1-9: differences at x 1133-1223, y 793-917 only, on the carried shot-01 sea arrows while they fade. Frames 1
  and 9 differ by at most 12-13 code values; frames 2-8 by up to 115.
- Frames 76-83: frame 76 differs by at most 6 code values. On frames 77-83 the old tag and leader are absent from the
  new build (x 302-1086, y 654-832).
- Frames 84-106: the new tag 'arrows: schematic' and its leader (x 112-1086, y 644-832). On frames 84-91 there are
  also changes at the arrows' heads (to x 1150, y 834).
- Frame 106 (the cut frame to 03) differs only in the tag region. The plate and every other overlay are equal, so the
  02 to 03 cut is unchanged apart from the tag that clears on it. Shot 03's frame 0 is bit-identical to the accepted
  build.
- Nothing outside the arrow, leader and tag regions changed on any frame. The maker's claim holds.

**Shot 03** (207 of 221 frames bit-identical):
- Differences only on frames 52-59 and 137-140, inside x 1722-1730, y 264-278: the inner part of the dial's
  arrowhead, at most 140 code values, only while it fades. Frames 60 and 141 differ by at most 4 code values with no
  differing pixel.
- Frames 0, 61-136 and 142-220, including both cut frames, are bit-identical. The maker's claim holds.

## 3. The four Lows

**R03r2-01 (shaft through the dial head while fading): CLOSED.** At 4x on frames 54, 56 and 139 the arc and head fade
as one tone: there is no brighter tongue inside the triangle. The changed pixels are exactly the old overlap.

**R02-r2-03 (shaft through the arrowheads while fading): CLOSED.**
- I estimated per-pixel overlay alpha against the arrows' colour #5BB8F0 on the plate.
- Inside each arrow, the 50th, 90th and 99th percentiles are equal within 0.01-0.04:
  - frame 84: top arrow 0.40/0.40/0.41, middle 0.35/0.37/0.39, bottom 0.10/0.10/0.11;
  - frame 85: top 0.95/0.95/0.96, bottom 0.51/0.52/0.53.
- Each arrow is one layer with no double-alpha patch, as on the carried shot-01 arrows in frames 1-9.
- At 4x no head shows its shaft. Heads stay on their shafts, point east-south-east and never turn.

**R02-r2-02 (tag and leader 0.25 s before the arrows): CLOSED.** Frames 77-83 carry no tag or leader. The tag, its
leader and the three arrows all take first ink on frame 84 (tag strength 0.04 at 84, 0.25 at 86, 0.56 at 88, full by
about frame 90). The leader never points at empty cloud.

**R02-r2-01 (two stacked 'schematic' words): CLOSED.**
- The tag now reads 'arrows: schematic', left-aligned at x 112 in the column of the other labels.
- Its ink is at y 644-685. That is 63 px below 'ground: stopped' (ink bottom at y 580) and 29 px of ink above the
  inset panel's top edge at y 715. The maker's 35 px is to the text box, not the ink. Both are above the 24 px floor.
- The word 'arrows' names what the leader points at, so the tag no longer reads as a second caption of the inset.
- At 390 px wide it reads clearly. Its ascender is about 36 px, 7.3 px at 390, above the 6 px floor.

## 4. New checks

- Item count: the densest frame is 85, with 5 items and 41 words including the tag. The items are the bar panel
  (exception b), 'air and sea' (exception b), 'ground: stopped', 'arrows: schematic' (two words, so now counted) and
  the unit. The inset's 'schematic' is a tag. This is within R7. From frame 85 to 106 it stays at 5.
- Clearances: minimum 25.0 px, unchanged (maker 25.0; I measured the tag gaps above). The tag's own limb distance is
  declared as 67 px. No overlap.
- Nothing blinks or jumps:
  - The carried arrows fade smoothly over frames 1-9.
  - The tag and arrows fade in together over frames 84-90.
  - The dial fades are unchanged in timing.
- Luma: minimum 62, the maker's own measure, unchanged in kind; the plate is bit-identical where untouched.

| Id | Severity | Frames | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R02-r4-01 | Low (real-time viewing) | 84-106 | 'arrows: schematic' is on screen for 0.96 s and fully up for only about 0.7 s (from frame 90) before every overlay clears at the cut to 03. The spec sets it as a tag, not a text cue, so the 1.75 s text tail does not apply. Two words in 0.7 s are readable, but a viewer reading the 'air and sea' and 'ground' labels may miss it. It is a direct consequence of arriving with the arrows, as ordered. | Accept by ruling after the real-time viewing, or start the tag (not the arrows) earlier, which reopens R02-r2-02. |

## 5. Verdicts

- **Shot 02 r4: REPLACES THE ACCEPTED BUILD (ACCEPT AS A CLIP).** R02-r2-01, R02-r2-02 and R02-r2-03 are closed, there
  are no changes outside the ordered regions, and there is one new Low for real-time viewing (R02-r4-01). R02-05 and
  the record note R02-r2-04 stand as before.
- **Shot 03 r4: REPLACES THE ACCEPTED BUILD (ACCEPT AS A CLIP).** R03r2-01 is closed, the changes are confined to the
  dial head on its fade frames, and there is no new finding. R03-03 and R03-04 stand as ruled.

A clip verdict accepts no shot or film.

## Not assessed

- Real-time playback (the fades at 1x, R02-r4-01).
- Sound and sync.
- A person's reading at 480 x 270.
- The unchanged frames, which carry over the earlier reviews' judgements by bit-identity.
