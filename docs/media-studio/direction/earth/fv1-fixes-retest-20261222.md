# Independent retest: eight Earth clips made to answer the review of b74621fb40b5

22 December 2026. Reviewer: claude-opus-5-6 (Opus 5.6); made none of these clips and nothing in this film.
Tested: `fv1-fixes-b74621fb40b5.md` against `fv1-full-master-review-b74621fb40b5.md` and frozen contract v5.

**What this is not.** I cannot watch in real time or hear. I judged still frames, plus a frame-difference measurement over
every decoded frame. Smoothness, reading pace, cut comfort and sync by ear are UNTESTED for all eight. A clip verdict is not
acceptance of the film, a rights clearance or permission to publish.

## Result

| Shot | Finding | Finding status | Clip verdict |
|---|---|---|---|
| 18 | M-02, near-black globe | FIXED | ACCEPT AS CLIP, only together with a corrected 19 |
| 19 | M-02, near-black globe | FIXED, but the new layout adds faults (N-1, N-2, N-3) | **SEND BACK** |
| 33 | E9, bare globe | FIXED for this shot (shot 34's part of E9 is untouched) | ACCEPT AS CLIP |
| 35 | E8, striped globe | FIXED | ACCEPT AS CLIP |
| 39 | E6, bar fills while the field fades | FIXED; the slow start remains, low: the pointer only starts at about 7.5 s | ACCEPT AS CLIP |
| 41 | E7, words only | FIXED for "words only"; the "Case 3" tag stays because v5 requires it | ACCEPT AS CLIP |
| 54 | M-03, unlabelled arrows | FIXED | ACCEPT AS CLIP, with N-4 (low) |
| 65 | M-01, end-card wording | OPEN against v5; the cloud-estimate part is FIXED | ACCEPT AS CLIP, with N-5 |

No finding is REGRESSED. The faults in shot 19 are new ones.

All eight sha256 values match the change list, and the master is `b74621fb…`. Decoded frames equal the edit list: 288, 279,
234, 208, 273, 295, 358, 192. All are 1920x1080 at 24 fps, tagged bt709, limited range. No one-frame jump was found.

## What the frames show

- **18.** The lit section is now the subject: mean brightness is 21.1 against 14.4. The bulge shrinks inside its dashed
  outline. "schematic, not to scale", "rock can flow", "slowly enough for the rock to keep pace", the lightened-night credit
  and the tag are all present and legible.
- **19.** The sea heaps, then moves poleward, at a readable size. See N-1 to N-3.
- **33.** The cell starts at 2.2 s, on "textbook", and is whole by 4.2 s; before, it started at 6.3 s. It always has its label
  "textbook picture: no rotation". The beads still wait for "flow". No heat band or heating label.
- **35.** A plain banded ball, clearly a diagram. No wind arrows, names or numbers. The bands dim but stay visible. The nine
  bands are equal in height on the disc, not in degrees of latitude as the change list says. Their edges fall near 6, 19, 34
  and 51 degrees, so the v5 ban on edges at 30 or 60 holds. "schematic" still arrives after the ball, as before.
- **39.** A pointer travels along a time axis, so nothing grows while the field fades. "0", "30,000 years", the limiting-case
  title and the source line are unchanged. No picture of the field. The figure is still tied to "no motion in the core".
- **41.** Two plain shaded balls, marked "schematic", with no invented surface. Venus reaches x 53, outside the 96 px
  title-safe line. It is a picture, not text, and accepted globes also cross that line: low. All text is inside.
- **54.** "air", "sea" and "core" sit beside their arrows, inside the card. All three are up from 12.5 s to the end (14.9 s).
- **65.** Every earlier credit is still there. The new line names the source and says "modified by Earnalism".

**Claims.** None of the eight says more than the narration. **Captions.** All overlay text ends above y 929, where the caption
zone starts; the lowest is shot 65 at y 926, and that shot has no caption.
**Joins.** Both sides of each cut were compared with the neighbours in the master. New 18 to new 19 holds the picture and swaps
the text, as before. New 18 beside old 19, or the reverse, would jump. The other joins are as in the master. Shot 65 still
opens on shot 64's picture, dissolves, and fades to black.

## New findings

| Id | Shot | What is seen | Severity | Smallest correction |
|---|---|---|---|---|
| N-1 | 19 | From about 6.5 s the two right-hand sea arrows lie on the real Earth, over Vietnam, Borneo and Java. The section has no border. Contract es04 forbids the sea moving poleward "on the plate itself rather than inside the labelled inset", and this can read as exactly that. In the old clip the arrows were on black. | medium, contract | Put a dark bordered panel behind section and arrows, or draw the arrows inside the sea layer. |
| N-2 | 19 | "relative to the land" now sits directly under "not a prediction)", across the globe from the arrows it explains, and reads as part of that note. "night side lightened" also runs on from the credit above it. | medium | Put the label under the section, where "less to hold it there" already fits; restore the credit gap. |
| N-3 | 19 | Two small dots, left over from shot 18's erased caption, show below the ball for about the first 0.8 s (near x 470 and x 580, y 880). | low | Widen the erased area. |
| N-4 | 54 | Each word fades up from black instead of from the card: for 1 to 2 frames it is darker than the card, and it takes about 5 frames to reach colour. | low | Blend the words over the card. |
| N-5 | 65 | From about frame 10 to frame 180 (7.1 s) the only change is a push of about 1 px a second at the text edge; it was up to about 5. R-D1 allows no more than 6 s without change. A camera move counts, but this one may not be seen. | low, for a viewer | A person judges it; if it looks frozen, let the background stars drift. |

## The maker's three flags

1. **Planet clearance waived, 18 and 19.** Accepted for the section, its two labels and the sea disc: they sit on the unlit
   half and stay legible. Not accepted for shot 19's arrows. The record does not list them, and they are the real problem (N-1).
2. **Shot 54's labels unchecked by the engine.** Checked here by eye and measurement: inside the card and title-safe, clear of
   the arrowheads and of each other, good contrast. Capital height is about 2.8 per cent: above the credit minimum (2.4), below
   the look specification's label minimum (3.2). At 390 px wide they are small but readable. Acceptable; low.
3. **Shot 65's slower push and smaller line.** The smaller line is legible, meets the credit size, and is title-safe. The slower
   push is N-5.

## Contract points for the integrator

- **es15.** v5's end-card row also asks for Blue Marble and Earth at night "via Wikimedia Commons" and "rendered by Earnalism
  from satellite data". The card does not say that. The unfrozen v6 draft matches this card. M-01 closes only when a
  version with matching words is frozen. The derived cloud map's rights row still says commercial use "unverified".
- **R-D4.** The section now covers much of the lit view in 18 and 19. If their 23.6 s no longer count, the recorded 43.2 per
  cent falls to about 38.8, still above 35. Recompute it on the next master.
- **Next:** correct shot 19 (N-1 to N-3), keeping its first frame equal to the new shot 18, then retest 19 and its joins.

## Second retest, shot 19 only, 22 December 2026

Same reviewer, stills and frame measurement only; motion and sync by ear stay UNTESTED. Clip: `composite-master-v7-fv2/shot-19.mov`,
sha256 `861a1a0e6ae4eda76a3e5b0469ca316abfe4e23b2c2bc30367a166b944353721` (matches); 279 frames, 1920x1080, 24 fps.

- **N-1 FIXED.** A bordered dark panel holds the section, the sea and all four arrows; none touches the real Earth.
- **N-2 FIXED.** "relative to the land" stands directly under the panel; "night side lightened" is set apart again.
- **N-3 FIXED.** No leftover dots on frames 0, 8 or 16.
- **Contract v6 es04** (same words as v5): met on the frames seen. The caption, "relative to the land", the lightened-night credit
  and the tag are present; the sea moves only inside the inset.
- **Joins.** Frame 0 holds new shot 18's last picture, with only the text changed; the panel fades in from about frame 12. The cut
  to shot 20 is the same kind of plain cut as before, checked against shot 20's accepted source clip, as the v7 master is no longer here.
- **Panel waiver: accepted.** Covering part of the lit Earth is the purpose of the panel, and Australia and Indonesia stay visible.
- **Regressions:** none found. All text is title-safe and above y 929, and readable at 390 px wide.

**M-02 FIXED. ACCEPT AS CLIP**, used together with the new shot 18. This replaces the SEND BACK above.
