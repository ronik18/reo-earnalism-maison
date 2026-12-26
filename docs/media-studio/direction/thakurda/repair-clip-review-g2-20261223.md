# Thakurda: independent retest of repair clips, batch g2, Kusum in scene 23 (23 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made none of these clips. Contact sheets of all five clips and the frozen sheet were looked at before the maker's notes. The earlier reviews and the task text had been read first, so this is not fully blind.
**Scope.** Five clips, as assets only. **S7-v2 and S8-v2 get no verdict:** they are being remade, because the text has her crying from shot 6. S8-v2 was used only as a neighbour. Nothing here accepts a cut, closes a register row or accepts the film.

## Checks
- All five match the indexed sha256 and size, are 1920x1080 at 24 fps with no audio track, and decode in full. The frozen sheet matches `refs.json` (`cc18c7cb`).
- Every frame was measured for brightness and change. Seen by eye: nine steps through each clip, plus enlarged details of tears, brows, chin, ear and mouth.
- The caption band from the J3 context clip was laid over a still of S10-v5 and of K2a-v4.
- **Edge width** is this reviewer's own measure (10 to 90 per cent rise, median of strong edges, in pixels). It is not the script of the earlier reviews; compare only within this record.
- **UNTESTED:** motion at real speed, sound, the Bengali speech, the captions of the slots after S10, and all of these clips laid in the cut.

## Verdicts
| Clip (THK-F5-) | sha256 | Frames (slot) | Edge | Verdict | Main reason |
|---|---|---|---|---|---|
| S9-kusum-tears-v3 | `f8958219` | 89 (65) | 2.2 to 2.6 | **CURE** | Rage and tears together at last. It depends on how the new S8 ends (K-01) |
| S10-kusum-eyes-v5 | `11e87e6e` | 114 (90) | 2.2 to 2.3 | **CURE WITH CONDITIONS** | The mouth is clear of the caption. The new tears look like bent pipe (K-02), and the chin join shows (K-03) |
| K1-kusum-v4 | `f7ec0d31` | 101 (77) | 1.9 to 2.2 | **CURE WITH CONDITIONS** | Angry, and the brightness step is gone. Still close to a held drawing (K-04) |
| K2a-kusum-close-v4 | `6fa4ee6d` | 87 (63) | 2.5 | **CURE WITH CONDITIONS**, private cut only | Right feeling, but it is S10 again, slightly nearer (K-05) |
| S13-kusum-v1 | `151f47f4` | 82 (58) | 2.2 to 2.3 | **REJECT** | Pipe tears across the whole face, a broken ear, and an unverified slot (K-06) |

## The earlier conditions
| Id | Condition | Status | Evidence |
|---|---|---|---|
| G-04, J-04 | Anger when the words speak of it | **FIXED** in S9 and K1 | Inner brow ends are low and drawn together. With the wet eyes it reads as rage through tears. The brow strokes end in blunt cuts, seen enlarged. S8 is not judged |
| G-05 | S9's drop flares over the track | **FIXED** on the steps seen | No bright patch in nine steps or at frame 44 enlarged |
| G-06 | S10's tears match S9's | **OPEN** | There is a pool and a bluer colour now, but not S9's drawing: see K-02. As drawing they are worse than v4's thin tears |
| J-05 | S10's mouth clear of the caption | **FIXED** on a still | With J3's caption laid over it, the whole mouth is visible. The mouth ends near row 896; the box starts near row 940 |
| J-08 | S10 needs a push | **FIXED**, weakly | About 5 per cent over the clip; change between frames is about 0.06 to 0.11 of 255 at the slot start |
| G-07 | K1 starts moving at once | **FIXED**, weakly | The first slot steps change by 0.08 to 0.20 of 255, never zero |
| G-07 | K1's doorway step | **FIXED** | S10 to K1 is now +0.6 of 255 (was +14.3) |
| Grade test | Edge width near J3's neighbours | **FIXED** as a number | K1 1.9 to 2.2 and S9 2.2 to 2.6, against 1.8 to 2.5 in J3. In K1 the filter leaves stair-stepped lines and a pale halo round the face, seen enlarged. No detail came back |
| G-08 | K2a: another method, with anger | **FIXED** in method | It uses S10's drawing, as asked. The remaining weakness is K-05 |
| G-10 | Shot 13 brought to the sheet | **OPEN** | S13-v1 is rejected. Shots 6 and 14 are not made |

## Brightness at the joins (slot frames, full frame, of 255)
| Join | Out, in | Step |
|---|---|---|
| S8-v2 to S9-v3 (S8 will change) | 43.1, 37.9 | -5.2 |
| S9-v3 to S10-v5 | 43.6, 37.2 | -6.4 |
| S10-v5 to K1-v4 | 38.9, 39.5 | +0.6 |
| K1-v4 to K2a-v4 | 39.7, 42.7 | +3.0 |

None of these is a visible jump. The joins into S8 and out of K2a and S13 are UNTESTED.

## Findings
| Id | Clip | Sev. | Finding | Smallest fix |
|---|---|---|---|---|
| K-01 | S9 | medium, a dependency | S9 opens with pools and **one** tear already running, and with angry brows. If the new S7 and S8 show older tracks, S9 would wipe them at the cut | End the remade S8 on exactly S9's first slot frame (32763), or remake S9's opening to match. A dried track must then stay visible in S9 |
| K-02 | S10, K2a | **medium**; high for a master | The tears are even, opaque grey-blue tubes hanging from a flat strip that sits under the lashes. At this size they read as bent wire stuck to the face, not water. S9 and K1 on either side have tapered, see-through tears, so the style changes at each cut | Paint them by hand in S9's manner: tapered, broken, lighter in the middle, skin showing through, and the pool inside the lid. Two tracks are enough. Until then v4's thin tears are the better drawing |
| K-03 | S10, K2a | medium | **The 64 added rows do show.** A faint straight line crosses the chin (row 994 at frame 56), the jaw line has a small kink at both ends of it, and the neck edges turn suddenly vertical. The caption covers only the middle, and not for the whole shot. In K2a the same line is close to the bottom edge | Blend the skin over the line, redraw the jaw as one stroke, and continue the neck edges at their own slope |
| K-04 | K1 | medium | A beads-only shot: the camera moves about 3 per cent and nothing in the face moves for 3.2 seconds. Her eyes look up and away while she accuses | Add one blink or a small brow or mouth tremble. Paint the pupils slightly toward the listener |
| K-05 | K2a | medium | **Is it a new, living shot?** Different from the rejected v3, yes: it is sharp, angry and a true change of picture after K1. Living and new, no: it is S10's face, 1.2 times nearer, with the same tears in the same places and two running beads. The mouth clears the caption by only about 6 rows | Reframe to the eyes alone, with the mouth fully out of the picture instead of on the caption edge. That makes a different shot of the same drawing. Add a lid tremble |
| K-06 | S13 | **high** | (a) Three rigid pipes run from strips under the eyes, and one has a joint beside the mouth. They look like a harness. (b) At the ear, a hard black wedge cuts off the lobe, the stud floats on the edge of the hair, and a black chip is left on the cheek. Visible at full size. (c) A third room, with a clock and a framed photograph-like portrait. (d) Red glossy lips, unlike the sheet's muted mauve. (e) The slot was never checked against the cut | **Changed method:** go back to the source still. Recolour the old earring smaller instead of painting it out. Paint wet lashes, a pool and **one** thin tapered tear by hand. Mute the lips, darken the portrait and clock. Confirm the slot first |

## S13 against the sheet and the words
- **For it:** bindi, plait, blue sari with a pale border, heavy brows and flushed cheeks. Of all the drawings in this scene, this face is closest in age and type to the frozen sheet. The hurt, closed mouth is right for "অবশেষে আর কোন কথা জুটিল না— বাক্‌রুদ্ধ হইয়া": no more words came.
- **Against it:** K-06. The base still is worth keeping; the painted additions are what fail.

## The run
- **Identity:** S9 and K1 are one drawing; S10 and K2a are a second; S13 is a third. Bindi, plait and skin tone hold them together. Acceptable for a draft, medium for a master, as before.
- **Dress:** the sari in S9 and K1 is still deeper teal than the sheet, with no wide pale border.
- **Rage:** it now holds from S9 to K2a without falling back to pleading. This is the largest gain of the batch.
- **A gap:** frames 33058 to 33102 ("কেন এসেচ তোমরা" by the text order) have no clip in this batch. What the cut shows there is unknown.

## What Codex should lay now (private cut)
Trim 12 frames at each end; hard cuts; no retiming.

| Film frames | Lay |
|---|---|
| 32763-32827 | S9-kusum-tears-v3 |
| 32828-32917 | S10-kusum-eyes-v5 |
| 32918-32994 | K1-kusum-v4 |
| 32995-33057 | K2a-kusum-close-v4 |

- Lay these four **together**. They replace S9-v2 (or the older S9), S10-v4, K1-v3 and K2a-v3.
- **Do not lay S13-v1.** Keep what the cut has there.
- S7 and S8 wait for their remakes. Until then the join into S9 stays a known fault: batch g's S8 ends in sorrow and S9-v3 opens in anger.

**Before a master:** K-01, K-02, K-03, K-05 and a new S13. K-04 is strongly advised. Each needs a retest in the cut, with sound and at real speed, by someone other than the maker.
