# Package B, round 3: narrow re-check of shots 26, 27, 46 and 57

Date: 18 December 2026. Reviewer: independent visual reviewer (sub-agent).

This is a verdict on the clips only. It accepts no shot, no film and no reference row.

Sound, sync and real-time playback were not assessed. The reviewer cannot hear and judged decoded frames, measurements and scaled views, not playback at speed.

Conventions:
- Frames count from 0 within each clip.
- Positions are in 1920x1080 pixels.
- Distances are measured core to core: from the solid part of one drawn item to the solid part of another, ignoring their soft edges. A distance of about 1 px therefore means touching.

## 1. Integrity, and what changed since round 2

All four clips have matching hashes and the expected frame counts. Each is ProRes 4:2:2, 10-bit, tagged tv/bt709 three times, at 24 fps.

| Shot | sha256 | Frames (timing v5) |
|---|---|---|
| 26 | f5c80d18…f616, matches | 91 / 91 |
| 27 | 8fb3a5b6…262b, matches | 41 / 41 |
| 46 | e1cf6a2c…b5e5, matches | 115 / 115 |
| 57 | 99181b51…3dde, matches | 82 / 82 |

Method: both rounds were decoded side by side and compared frame by frame. Below are the bounding boxes of every pixel that differs on any frame (x, y, width, height, each box padded by 12 px).

| Shot | Areas that differ | Explained by the maker's claims? |
|---|---|---|
| 26 | (84, 212, 168, 288): second leader of statement A. (405, 276, 474, 192): clock, plus the 'about half / the year' label moved with it. (459, 540, 322, 92): Sun glyph and arrow. | Yes. The label move goes with the clock move. Nothing else changed: plate, tag, inset panel, statements A and B, and credit unit are identical. |
| 27 | (84, 212, 168, 288): second leader. (668, 277, 210, 191): clock. | Yes |
| 46 | (741, 48, 871, 148): captions A and B moved up. (98, 727, 747, 221): credit unit wording, plus the ring and outline strokes cut back near it. | Yes |
| 57 | (795, 100, 452, 280): 'direction only' and its leader. (98, 727, 582, 117): first two lines of the credit unit. | Yes. This confirms the pixel-equality claim: nothing differs outside the unit, that text and its leader. |

At the 26→27 cut, the tag, inset panel with both leaders, statement A's text, statement B, credit unit and clock are identical (maximum difference 0). Only the 'about half the year' label, the Sun glyph and arrow, and the plate differ.

## 2. Measurements

Method:
- The plate was rebuilt for every frame, with the same black padding the maker used.
- Visible plate content means rebuilt plate pixels with 8-bit luma of 6 or more.
- Overlay items were separated by place and colour.
- The worst value over all frames is given, with its frame.

**Shots 26 and 27**

| Pair | 26 | 27 |
|---|---|---|
| Clock to visible plate | 29.2 px, frame 1 (the faint clock at frame 0 is under my detection level; maker reports 27.9 px at frame 0) | 65.1 px, frame 40 |
| Clock to 'about half the year' | 36.6 px, frame 90 | label not shown |
| Clock to statements A and B | 34.6 and 41.0 px | 34.6 and 41.0 px |
| Sun glyph to statement A ('stopped') | **1.0 px, frame 48 onward: touching** | — |
| Sun arrow to statement A | 31.4 px | — |
| Sun glyph and arrow to credit unit | 64.0 and 83.1 px | — |
| Second leader's start dot to statement A ('at') | **0 px: the dot merges with the 'a'** | **0 px** |
| Second leader's top run to the heading 'schematic' | 19.0 px | 19.0 px |
| Text to visible planet (all items) | 60.0 px or more | 104.6 px or more |

**Shots 46 and 57**

| Pair | 46 | 57 |
|---|---|---|
| Ring and bulge strokes to credit unit | 28.4 px, frame 84 (maker: 27.0) | 48.6 px |
| Strokes to caption A and caption B | 96.3 and 34.0 px | — |
| Strokes to 'exaggerated' and 'direction only' | — | 166.8 and 52.8 px |
| Credit unit to visible planet | 50.8 px | 73.1 px |
| Captions to visible planet | 85.0 px or more | 89.2 px or more |

## 3. Findings and judgement

### 26 and 27

- **R26-r2-01 (clock): CLOSED.** The clock clears visible planet content by 24 px or more on every frame I could detect, and clears all text by about 35 px or more.
- **R26-r2-02 (Sun arrow read as a leader): CHANGED, not closed.**
  - The arrow now stands 31 px clear of statement A.
  - The added Sun glyph, however, touches the 'd' of 'stopped' (about 1 px) from frame 48 to the end.
  - At 1920 px, and even more at 390 px, the glyph reads as an icon set at the end of 'on how Earth stopped'. The direction of sunlight can be read from the arrow, but the glyph is not separate from the statement, so the reading is not unambiguous.
- **R26-r2-03 (second leader): CHANGED.**
  - The new leader does end on the north cap: its top run enters the cap's hatching from the left, along its edge.
  - But its start dot at about (107, 478) merges with the 'a' of 'at'. At normal size this reads as a stray mark or apostrophe before 'at'.
  - Its top run also passes 19 px under the heading 'schematic'.
- **R26-r2-04 (spec note): CLOSED by claim.** The clip is unchanged by it; I did not re-read the spec text.
- **Item count, densest frame 44:**
  - The maker counts 5 items and 47 words with the tag. Under `rules.py` R7 as coded that is right: the credit unit counts as one item (rule a), statements A and B as one each (rule b), and the two-line label as two. The Sun glyph and the leaders are not text.
  - The rule's wording asks for a statement "attached to one leader". Statement A now has two. On a literal reading it loses exception (b) and counts as two lines, which makes 6 items, over the limit.
  - This needs the principal's ruling.
- **Overload:** every string is legible at 390 px. Plainly, though, I think frame 44 onward is overloaded for a first viewing:
  - The left half holds a tag, an inset with three leaders, two two-line statements, a two-line label, a clock, a Sun glyph with arrow and a five-line credit.
  - That is about 47 words in a 3.8 s shot, while the narration says something else.
  - The real-time viewing by a person that exception (b) requires is still outstanding.

### 46

- **R46-r2-01 (High, strokes through the credit): CLOSED as a collision.** Strokes stay 28 px or more from the credit text on every frame.
- **The keep-out gap:**
  - The far-side outline now stops about 27 px short of the credit. On frames toward the end it ends well above the credit, while the near-side outline runs on to its normal end.
  - With plain text on black, this reads as a deliberate knock-out around the text, not as an outline passing behind a panel. Taken alone I find it acceptable (Low).
- **New defect:** a small left-over piece of the outline is not acceptable.
  - A blue segment about 12 px long remains below the knock-out, at about (776–782, 905–916).
  - It is visible from about frame 72 and shrinks through frame 94.
  - It then appears on frames 96, 98 and 100 and is absent on 95, 97, 99 and from 101: a blink at 12 Hz in a fixed place, with nothing moving there.
- **Captions:** the new positions are fine. They are clear of the tag and of the strokes (34 px or more), and caption B sits 85 px from the planet.
- **Two-bracket reading (Low, round 2):** unchanged, and slightly weaker on the last frames because the far-side bracket is now shorter.

### 57

- Pixel equality is confirmed (section 1).
- The credit wording is truthful and has no digits.
- 'direction only' is clear of the strokes by 52.8 px, and its leader still ends on the tail of the spin arrow.
- I found no defect. My 'reviewed, not accepted' from round 2 becomes ACCEPT AS A CLIP.

### Credit units

- **46 and 57:**
  - The unit reads 'sea ice added from a / separate composite / rendered from satellite data, / not a live view or a photograph'.
  - The credit lines `credits.py` requires for PL-6 are both present: 'rendered from satellite data, not a live view or a photograph' and 'sea ice added from a separate composite'.
  - The unit is identical in every frame of both shots and the same in both: zero difference inside the glyph mask against 46's frame 0, frames 0–114 and 0–81. It is present at full strength from frame 0.
  - No digit or year appears in it, and no agency is named.
- **26 and 27:** the unit is unchanged and carries the four required lines ('composite built from satellite data, not a live view', 'rendered, not a photograph', 'night side lightened', 'today's lights, for place only').

## 4. Verdicts

### Shot 26: FIX NEEDED

| Id | Severity | Frames | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R26-r3-01 | Medium | 48–90 | The Sun glyph touches 'stopped' (about 1 px) and reads as part of statement A. | Move the glyph and arrow down (or right) so the glyph clears all text by 24 px or more. For example, put the glyph's centre at y ≥ 600, with the arrow on the same line. |
| R26-r3-02 | Medium | 0–90 | The second leader's start dot merges with the 'a' of 'at' (0 px) and reads as a stray mark. | Start the leader 8–10 px clear of the text, as the other two leaders do. For example, end the vertical run above the statement's cap height, or start it from the statement's left margin at mid-height with a gap. |
| R26-r3-03 | Low | 0–90 | The second leader's top run passes 19 px under 'schematic'. | Lower the run by about 5 px, or accept it as a panel line. |
| R26-r3-04 | Medium (principal's ruling) | 44–90 | Rule R7(b) says "attached to one leader", and statement A now has two. Read literally, that is 6 items. I also judge the frame overloaded for a first viewing. | Rule on the count. On the load, consider staging statement A or B so both are not on screen during 26. The person's real-time viewing is still required. |

- Closed: R26-r2-01 and R26-r2-04.
- Changed: R26-r2-02, now R26-r3-01, and R26-r2-03, now R26-r3-02.
- Ruled onto the real-time viewing list and not re-raised: twinkle and the navy-to-black step.

### Shot 27: FIX NEEDED

| Id | Severity | Frames | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R27-r3-01 | Medium | 0–40 | The same leader dot as R26-r3-02, merging with 'at'. This was introduced in round 3. | The same fix, applied to both shots so the cut stays identical. |
| R27-r3-02 | Low | 0–40 | The same as R26-r3-03. | As for 26. |

The clock is clear (65 px or more). Nothing else is open beyond the items on the real-time viewing list.

### Shot 46: FIX NEEDED

| Id | Severity | Frames | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R46-r3-01 | Medium (picture stability, row R-D5) | about 72–100; blinking 95–100 | A left-over piece of the far-side outline, about 12 px long, sits below the knock-out at about (776–782, 905–916). It shrinks, then shows on alternate frames (96, 98, 100) and is gone from 101. | Drop any clipped piece shorter than about 40 px, or extend the knock-out down to the lower clip band, so that the outline ends once and stays ended. |
| R46-r3-02 | Low | about 84–114 | The far-side outline ends short of the credit (the knock-out gap) and the bracket shape is weaker. | Acceptable as it is. Optionally end the near-side outline at the same height for symmetry. |

Closed: R46-r2-01 (strokes 28 px or more from the credit) and R46-r2-02 (no year on screen).

### Shot 57: ACCEPT AS A CLIP

Closed: the round-2 R-A2 credit-year finding, now that no year is shown. The 56→57 credit jump is on the real-time viewing list and is not re-raised; it is unchanged in kind.

## 5. Not assessed, and doubts

- **Not assessed:**
  - Sound, narration sync and pacing.
  - Real-time playback: whether the 12 Hz blink in R46-r3-01 is noticed at speed, the reading load on 26, and the drift reversal at the 26→27 cut.
  - The cut 45→46, because no clip is on disk.
- **Insufficient evidence:**
  - The person's real-time viewing that R7(b) requires on 26 and 27.
  - R05 and R06, which keep their frozen matched-view procedure.
- **Doubts:**
  - The clock-to-planet value at frame 0 on 26 rests on the maker's 27.9 px. The clock is fading in there and is below my detection level, so I measured 29.2 px from frame 1.
  - My distances are core to core and may be about 1 px larger than an edge-to-edge measure.
