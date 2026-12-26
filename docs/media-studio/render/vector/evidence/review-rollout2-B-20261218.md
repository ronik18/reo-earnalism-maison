# Independent review B: diagram clips 55, 63, cards 41, 52, 58, end card 65 (revision 2)

Film: What Would Happen If Earth Stopped Rotating? Reviewer: independent; did not make these clips. Date: 18 December 2026.

Clips reviewed (sha256 prefix, read from the stored bytes):

| Shot | File | sha256 (first 16) | Frames (decoded) | Spec frames | Colour tags |
|---|---|---|---|---|---|
| 41 | `production/audiovisual/earth-stops/media/diagram-clips-rollout2/shot-41-finished.mp4` | 20bb5814cb5b83b8 | 295 | 295 | tv / bt709 |
| 52 | `.../diagram-clips-rollout2/shot-52-finished.mp4` | c85c53aa035ae171 | 238 | 238 | tv / bt709 |
| 55 | `.../diagram-clips-rollout2/shot-55-finished.mp4` | a4da8073c7b80a1d | 216 | 216 | none; declared tv / bt601 by this exact hash in `production/audiovisual/earth-stops/assembly/source-rulings.json` |
| 58 | `.../diagram-clips-rollout2/shot-58-finished.mp4` | 51e9e3c43bf90de6 | 44 | 44 | tv / bt709 |
| 63 | `.../diagram-clips-rollout2/shot-63-finished.mp4` | 98acecbdeef6ea34 | 238 | 238 | tv / bt709 |
| 65 | `.../diagram-clips-rollout2-rev2/shot-65-finished.mp4` | d463532883102d80 | 192 | 192 | tv / bt709 |

All 1920 x 1080, 24 fps, H.264 yuv420p, no audio stream. Frame counts equal the specs and timing v5.

## Method

Every frame of each clip was decoded one clip at a time (low priority) and measured: mean luma change frame to frame, the
99.9th percentile change (pops), the brightest pixel in the caption zone (y 929 and below), in the side margins (x < 96,
x > 1824) and in the top margin (y < 54). Every 12th frame, every cue frame and the cue frame plus 6 were saved at 1920
and at 390 px wide and looked at. Wording was read against `docs/media-studio/flagship/earth-stops/script-v7.5.md`, the
shot rows of `direction-manifest-v4.md` (tables 1 and 2), the word times of `timing/timing-v5.json`, and the look spec.
The end card was read against `rights/assets.json`, `rights/disclosure.json` and contract v4 rows R-E5 and R-E8.

Common results (all six clips):
- Caption zone: brightest pixel at y 929 or below is luma 94 to 104 (star ground only); no text there. Side and top
  margins: luma at most 89 (stars only). No mark or label outside the 90 per cent title-safe box.
- No near-still stretch: the ground grain is re-drawn on every frame (mean frame-to-frame change 3.4 to 4.5 luma on
  every frame of every clip). There is no still stretch over 5.6 s anywhere, and no pop: the largest jumps are text fades
  and the card swap of shot 52.
- No banding or blocking was seen on the ground at full size.

Common Low notes (not counted per clip):
- L-C1 (Low, all): the camera push changes speed at cue 1 (the finish block's keyframe). It is most visible on shot 58,
  where cue 1 is at frame 31 of 44: the text edges move about twice as fast from frame 33 to 43 (99.9th percentile change
  rises from 18 to 210). A single eased curve over the shot would remove the kink.
- L-C2 (Low, all): the grain changes completely every frame. It is not visible as flicker at full size here, but it is
  costly for the platform encoder; whether it survives the platform encode as block churn could not be judged.

## Shot 41 (card, Venus and Mercury) - ACCEPT AS A CLIP

Narration (S48-S49): "Venus turns once in 243 Earth days and has no field of its own. Mercury turns once in 59 Earth days
and still has a magnetic field, weaker than ours." Every string on screen is a phrase of these sentences; the figures are
the plan's (F-20.2, F-20.5). Each piece enters on its spoken word: 'Venus' frame 5, 'turns once in' 18, '243 Earth days'
43, 'no field of its own' 104, 'Mercury' 145, 'turns once in' 160, '59 Earth days' 182, 'a field' 225; all full about
6 frames after their cue.

Maker's open point, 'turns once in' cues and early text: the added 'turns once in' rows are the spoken words and land on
'turns' (frames 18 and 160); this is better than the plan row, which bundles them with the heading. Early text: 'a field'
lands on 'still' (9.39 s), 0.5 s before 'magnetic field' is heard; 'weaker than ours' lands at 10.09 s, 1.0 s before
'weaker' (11.07 s), moved so that it is full for 1.5 s before the cut. Both are acceptable: the viewer reads a phrase that
is said within a second.

- L41-1 (Low, frames 182 to 294): four elements at hero weight ('Venus', 'Mercury', '243', '59'); the look spec asks for
  one hero per shot. The two-column comparison reads well; demote the planet names to label weight if the look spec is
  to be applied literally.
- L41-2 (Low, last frame): after the camera push '243' starts at x 104, 8 px inside title-safe.
- Legibility at 390 px: smallest text ('turns once in') has a cap height of about 8 px; all readable.

First-time viewer: "Venus turns very slowly and has no magnetic field; Mercury turns faster than Venus and has a weak one."

## Shot 52 (card, 'something outside Earth', then the disclaimer) - FIX NEEDED

Narration (S63-S64): "To stop the whole planet, something outside Earth would have to take that spin away. This film does
not claim any way to make it happen." Cue strings enter on 'To' (frame 5), 'something' (47), 'take' (93); the first card
fades out from frame 120 and the screen is blank for about 0.3 s (frames 126 to 133) before 'This' (136); the disclaimer
enters word by word to 'happen' (frame 195), 'claim' in amber. Wording of the disclaimer equals S64.

- M52-1 (Medium, frames 93 to 125): maker's open point, cue strings against the plan's heading. The card shows three lines,
  'To stop the whole planet / something outside Earth / take that spin away'. The words 'would have to', which carry the
  sentence's conditional, are not drawn, so the card read on its own says 'something outside Earth, take that spin away',
  which reads as an instruction or a bare statement. The plan row names the card 'Something outside Earth would have to take
  that spin away'; its cue strings name the moments the words arrive, not a licence to drop the modal. Fix: draw the whole
  sentence 'To stop the whole planet, something outside Earth would have to take that spin away' with its words entering
  on the same cues ('would have to' with 'take that spin away' at 3.88 s, or on 'would' at 3.40 s).
- L52-1 (Low, all frames): label-size text (cap height about 42 px, 3.9 per cent) in the upper third of an empty field;
  the lower two thirds of the frame are empty for the whole shot. Readable, but it looks unfinished next to the hero-size
  cards 41 and 58.
- Legibility at 390 px: cap height about 8 px; readable.

First-time viewer: "Stopping Earth would need some outside force, and the film is not saying how that could happen."

## Shot 55 (cross-section, a slow fade) - FIX NEEDED

Narration (S67): "If the spin faded slowly enough for the rock to keep pace, it would round out along with the sea, and a
faster collapse would send water toward the poles."

- H55-1 (High, frames 144 to 215): the label reads 'only a faster collapse'. The word 'only' was removed from this very
  sentence by script change C30 ("'only' claims more than the opened pages say"; `script-v7.5.md` change list) and is not
  spoken. The screen therefore makes a claim the script withdrew. The plan row still carries 'only a faster collapse' (it
  predates C30); the plan does not override the script on a claim. Fix: 'a faster collapse' (the spoken words). Maker's
  open point, the anchor on 'faster': the anchor is right (5.99 s, the label is full by frame 150); the word 'only' is the
  defect, not the timing.
- M55-1 (Medium, frames 62 to 215): nothing on the picture says which shape is the rock and which the sea, where the poles
  are, or that water moves toward them. 'the rock keeps pace' floats at the left beside the dial, not attached to the rock
  (look spec section 4: a label is attached to its object by position or a leader). From frame 171 the rock visibly does
  NOT keep pace (the inner outline stays oblate while the outer ring goes round), yet 'the rock keeps pace' stays on
  screen next to 'only a faster collapse': the two phases' labels contradict each other in the final state. Fix: label the
  inner shape 'rock' and the ring 'sea' (or 'ocean'), mark the poles, dim or strike 'the rock keeps pace' when the collapse
  starts (or make it 'slow: the rock keeps pace' / 'fast: the sea moves first'), and put a short 'water toward the poles'
  leader on the thickened polar sea at [send] to [poles].
- L55-1 (Low, frames 171 to 215): the spin arrow above the section keeps its full length and glow after the dial has
  collapsed; the dial carries the message, but the arrow says the spin is unchanged.
- L55-2 (Low): the outline's flattening is drawn far beyond the real 1/298 (start ratio about 1.26). The section is
  captioned 'schematic, not to scale' from frame 20; under direction-manifest-v4 amendment 6 (rev 4) a captioned schematic
  cut-away is not a globe shot for R-B1, so no factor is required. Recorded only because the contract re-read of that
  reading is still open; if it disagrees, a factor label is needed here too.
- Encoding: untagged; the hash equals the source-rulings declaration (tv, bt601). Not a defect of the clip.
- Legibility at 390 px: 'schematic, not to scale' has a cap height of about 6 px (the floor); the other labels about 9 px.

First-time viewer (as built): "When the spin dies the planet goes round, and only a sudden stop does something to the
outer layer" - the viewer would not know the outer layer is the sea or that it piles up at the poles.

## Shot 58 (card, 'None of this is a forecast') - ACCEPT AS A CLIP

Two lines at hero size, fading in from frame 1, full by frame 6 (0.25 s) and held to frame 43: 1.58 s fully on screen.
Maker's open point, 44 frames: six short words at hero size, said aloud at the same moment (0.19 to 1.83 s), are readable
in 1.58 s; at 390 px the cap height is about 11 px (judged on stills, not at playback speed on a phone). It would not be
readable as a silent card of that length with more words. The 'forecast' hold has no mark of its own; the plan's '~word
holds' is met by the card staying up.

- L58-1 (Low, frames 33 to 43): the camera kink of L-C1 is most visible here, as a small lurch in the last 0.4 s.

First-time viewer: "The film is saying that what came before is not a prediction."

## Shot 63 (chart, growth of the day) - FIX NEEDED

Narration (S74): "In records reaching back to ancient eclipses, the day has grown longer by a little under two thousandths
of a second a century, though a shorter modern record gives less." Figures 1.78 and 1.09 ms per century, 720 BC to AD
2015 and 1680 to 2020, match F-35 and F-23.8 in `sources.md`. Measured on the last frame: bar A 1197 px, bar B 733 px,
zero to dashed marker 1345 px; ratios 1.633 (1.78 / 1.09 = 1.633) and 1.124 (2 / 1.78 = 1.124). The bars are to scale
and start at zero. Timing: axis by frame 6, label A at 37 and bar A grows 43 to 60, marker line from 81, 'a little under
2' at 124, label B at 185 and bar B from 191; all on their spoken words.

- M63-1 (Medium, frames 124 to 237): maker's open point, the axis has no numerals. Because nothing says the dashed line is
  2, the label 'a little under 2', set on top of that line, reads as the line's own value. The meaning (bar A stops a
  little under the 2 line) is not readable without the narration. Fix: a '2' (or '2 ms') at the foot of the dashed line,
  and 'a little under 2' moved to bar A's end with a short leader; one numeral needs no zoomed-axis label because the axis
  starts at zero.
- M63-2 (Medium, frames 185 to 237): label B ('1.09 ms per century, shorter modern record, 1680 to 2020') starts about
  15 px under bar A, while it is about 30 px above its own bar B. By proximity it groups with bar A, so on the final frame
  '1.09' can be read as bar A's value. Fix: at least twice the gap above label B as below it (for example 45 px above,
  20 px below), or put each label at the right end of its own bar.
- L63-1 (Low, frames 185 to 237): label B is on screen 2.2 s for ten words and numbers, of which '1680 to 2020' is not
  spoken; readable, but tight.
- Legibility at 390 px: smallest text cap height about 8 px; readable.

First-time viewer: "The day is getting longer by about 1.8 thousandths of a second a century by one record and 1.1 by
another" - provided the bar labels are not swapped by M63-2.

## Shot 65 (end card, revision 2) - FIX NEEDED (records), card text otherwise correct

Lines and timing: 'Earnalism' frame 0 (full by 6), line 2 at 24 (1.0 s), line 3 at 60 (2.5 s), line 4 at 96 (4.0 s),
line 5 at 132 (5.5 s, full by about 138). Fully on screen: line 2 about 6.75 s, line 3 about 5.25 s, line 4 about 3.75 s,
line 5 about 2.25 s. No logo, insignia or seal anywhere on the card. Text ends at about y 865, inside title-safe; longest
line runs x 122 to 1784.

R-E8 checks:
- Fifth line: read on the final frame as 'Satellite composite, 4 January 2012:' / 'NASA/NOAA/GSFC/Suomi NPP/VIIRS/[the person's name as
  published].' This equals, character for character (the line break replacing the space after the colon), the `attribution`
  of row `nasa-bm2012-west-8000` in `rights/assets.json`, including the final full stop. The spec string equals the row as
  well. Pass.
- Other lines against `rights/disclosure.json` `on_screen_credits`: 'Maps: NASA Visible Earth and NASA Earth
  Observatory.' and 'Views rendered by Earnalism. Synthetic narration. No NASA endorsement implied.' equal entries 1 and 2
  exactly (those two entries do not say 'end card' in their text; only entry 6, the composite credit, names the end card,
  and it is on the card). Pass.
- M65-1 (Medium, records): the fourth line, 'Image courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson
  Space Center', is in no `on_screen_credits` entry. It is a shortened form of row `nasa-iss071e067117`'s attribution and
  of that row's first required credit, which ends with a full stop the card drops. So the card carries a credit line that
  no rights record names for the end card, in a wording that equals no record character for character. Fix: add the line
  to `on_screen_credits` (naming the end card) in the exact wording the card shows, or set the card to the row's wording;
  either way, card and record equal.
- L65-1 (Low, records): the composite row's `required_credits` place the agency credit in the description only, while R-E8
  and `on_screen_credits` entry 6 put it on the end card. The card carries it, which satisfies both; the row should say so,
  so that the release gate reads one answer.
- Endorsement: nothing implies endorsement; 'No NASA endorsement implied.' stands. L65-2 (Low): NOAA is now named on the
  card but the on-card disclaimer names only NASA; NOAA's published conditions say its materials may not be used to imply
  its endorsement. Crediting is not endorsement, so no defect, but 'No NASA or NOAA endorsement implied.' (a change to
  `on_screen_credits` entry 2, root's decision) would close the asymmetry.
- R-E5: agency names appear only in imagery credits. Pass.
- Readability at 390 px: credit lines have a cap height of about 8 to 9 px at 390 px (about 3.4 per cent of frame height,
  above the 2.4 per cent credit floor); 'Earnalism' about 20 px. All readable in size.
- L65-3 (Low, frames 138 to 191): the fifth line, about eleven tokens of agency abbreviations and a name, is fully on
  screen for only 2.25 s; lines 2 to 4 have 3.75 s or more. It can be read but not comfortably. Entering the lines faster
  (for example 0.6, 1.6, 2.8 and 4.0 s) gives every line at least 3.75 s without changing the card's length, and keeps the
  no-still-stretch rule (the grain and push never stop).

The two questions:
1. A 'Today' world-state tag on the end card: it does not belong there in my view. The tag tells the viewer which world a
   picture shows; the end card shows no world, so the tag reads as a stray label on the last frame of the film. It is not
   harmful or misleading (everything credited is imagery of today's Earth), so this is not a defect of the clip; but the
   plan row sets 'Today' for shot 65, so removing it is a plan amendment for root, not a maker's fix.
2. Whether the courtesy line should say which picture it credits: yes. The card names the composite's picture
   ('Satellite composite, 4 January 2012:') but the courtesy line does not say it is the orbital sunset photograph of shot
   24. Row `nasa-iss071e067117`'s own attribution already continues 'Photograph ISS071-E-67117, 8 May 2024
   (eol.jsc.nasa.gov).', so the card can name the picture without touching the published courtesy words: either the
   row's whole attribution (a prefix-free match to the record, which also answers M65-1), or a prefix in the same pattern
   as line 5 ('Orbital sunset photograph, 8 May 2024: Image courtesy of ...'). Either needs the matching record change.

First-time viewer: "The film is by Earnalism; the maps and photographs come from NASA sources; the views are computer
rendered and the voice is synthetic; NASA did not endorse it."

## Verdicts

| Shot | Verdict | High | Medium |
|---|---|---|---|
| 41 | ACCEPT AS A CLIP | - | - |
| 52 | FIX NEEDED | - | M52-1 |
| 55 | FIX NEEDED | H55-1 | M55-1 |
| 58 | ACCEPT AS A CLIP | - | - |
| 63 | FIX NEEDED | - | M63-1, M63-2 |
| 65 (rev 2) | FIX NEEDED | - | M65-1 (record/card mismatch of the courtesy line) |

A clip accepted here is accepted as a clip only, not as part of the film.

## Not judged

Sound and narration sync by ear (no audio in the clips; word times were taken from timing v5); the cuts into and out of
each shot; a real phone, a television, and the platform's own re-encode (L-C2); the rights and commercial-use status of
the credited images (the composite row is 'commercial_use: unverified' and its non-endorsement review is on HOLD: not a
clip question, but the end card's R-E8 row cannot pass in the release gate until those are closed); OCR was not run, so
the character-for-character check of the credit lines is by reading the full-size final frame.
