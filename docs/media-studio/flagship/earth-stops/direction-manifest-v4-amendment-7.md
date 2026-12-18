# Shot plan v4, amendment 7: the sunrise plate PL-7, the photograph of shot 24, and shots 23, 24, 56 (root, 18 December 2026)

Status: DRAFT by root, revision 6 of 18 December 2026, 08:41 UTC (three small changes to shot 24 after the re-review of revision 2 passed; section 'Revision 6'). Earlier: revision 5 of 18 December 2026, 08:07 UTC (the contents of shot 24's inset after the finished-shot review; section 'Revision 5'). Earlier: revision 4 of 18 December 2026, 07:39 UTC (cue times from timing v5, the credit condition of item 4, the rendered-plate count; section 'Revision 4'). Earlier: revision 3 of 18 December 2026, 07:33 UTC (revision 2: 07:25 UTC; revision 1: 02:46 UTC). Revision 3 adds the corner tag of shot 24 (item 2). Revision 2 replaces the rendered
twilight plate PL-8 by a NASA photograph on the owner's approval (section 'Revision 2' below; each changed item is
marked). Not adopted: it is adopted only after the finished shots 23, 24 and 56 have been judged by the independent
reviewer. Plan v4 (`direction-manifest-v4.md`) and amendments 1 to 6 are otherwise unchanged. No
picture is accepted by this file.

## Why

On 18 December 2026 the owner approved judging references R02 and R03 by their named attributes at the film's own
framing (`docs/media-studio/OWNER_AMENDMENTS_20261217.md`, section F). The independent attribute review of the two
plates (`docs/media-studio/render/evidence/attr-review-r02-r03-20261218.md`) found both rows BELOW and found two
faults in the plan itself:

- H1: the PL-8 plate row puts the camera 600 km above 10 N 60 E, while shot 24 carries the caption 'view from a point
  400 km above 5 N, held still'. Plate and caption disagree.
- H2: the film's premise for these shots is a stopped Earth, on which the Sun rises in the west and sets in the east
  once a year (script S29, S68). The PL-7 row says only 'looking along the horizon toward the Sun'; the plate was built
  looking east at a Sun rising in the east, and PL-8 looking west. The labels the shots plan ('rising on the west
  side', 'sets in the east') would have been false on those pictures.

## Changes

1. **PL-7 (shots 23, 56).** Camera 400 km above 5 N 40 E, looking WEST along the horizon; pitch, field of view and
   limb height as the row gives them. The Sun is just clear of the western horizon (about 0.3 degrees above it), drawn
   by the render lane's own Sun layer from the same physical pass as the air. The sentence 'The Sun disc and bloom are
   added in compositing' is withdrawn: nothing is painted on in the edit. 'Sun 3 degrees below the limb on the right'
   is withdrawn. No star points.
2. **Shot 24: NASA photograph in place of plate PL-8.** [changed in rev 2] Plate PL-8 is withdrawn: three rounds of
   rendering did not reach reference R03 and the route is stopped (decisions rows `earth_round12_pl8_stop`,
   `owner_approval_shot24_photograph`). Shot 24 shows NASA photograph ISS071-E-067117, taken from the International
   Space Station on 8 May 2024, which NASA's page describes as 'The last rays of an orbital sunset' and credits to
   NASA. Rules for the picture:
   - Source file sha256 `cd0151a9bc2e1184edf993e7f7913b74068b927ec8570626a2fd0ba2fef2a9dd` (8256 x 5504). The frame is
     a 16:9 window 5120 px wide (source box 1568,1524 to 6688,4404), reduced to the film's size. Crop and resampling
     only: no retouching, sharpening, denoising, regrading, generated pixels or enlargement. The slow 2D drift to the
     right is cut from a larger window of the same photograph, so no frame is enlarged.
   - Caption, on screen on every frame of the shot, word for word as the owner gave it: 'NASA photograph from the ISS,
     8 May 2024 — an orbital sunset on today’s rotating Earth.' It is set at no less than the 'Source and credit'
     size of the look spec and must read at 480 x 270 and at 390 px wide.
   - The caption 'view from a point 400 km above 5 N, held still' is NOT shown on shot 24: it is true of the rendered
     shot 23 and false of the photograph.
   - Everything that speaks of the stopped Earth sits inside one schematic inset, marked 'schematic: a stopped Earth':
     the latitude-band inset of shot 23, the label 'sets in the east', and the year clock that completes one lap at
     'a year'. No label, arrow or leader points into the photograph, and nothing names a compass direction on it.
   - [added in rev 3] Corner tag: 'Today', not 'Case 3: no spin left'. The plan's rule is that the tag names the
     subject of the picture, and the picture is a photograph of today's rotating Earth; the case is carried inside
     the inset by its marking. Shots 22, 23 and 26 to 28 keep 'Case 3: no spin left'.
   - The narration is unchanged ('set in the east, and come back ...' is the stopped-Earth sentence begun in shot 23,
     spoken in the conditional). The caption and the inset keep the picture and the hypothesis apart.
   - Credit: 'NASA' for the photograph, in the shot's caption and in the film's credits and description; no NASA
     insignia or logotype and no wording that suggests NASA's endorsement.
   - Cue times [changed in rev 4]: the cue words are the plan's ([set] the label inside the inset, [come] the year
     clock appears inside the inset, [year] the clock completes one lap); their times come from timing v5, as for every
     shot: the shot is 88 frames (3.67 s) and the words fall at 0.19 s, 1.47 s and 3.07 s. The label 'sets in the
     east' is visible inside the inset from the shot's first frame, so the words are never heard without it.
3. **Shot 23.** 'Labels 'west' and 'east' on the horizon' becomes: the label 'west' on the horizon under the rising
   Sun. A view about 35 degrees wide looking west cannot show the eastern horizon; 'east' is carried by shot 24.
   Shot 56 already names only 'west'.
4. **Plate credit, shots 23, 24, 56.** 'Plate credit adds 'stars invented'' is withdrawn for the three shots: the
   plate has no stars and the photograph is not a plate. [changed in rev 4] The withdrawal holds for a shot only while
   its picture has no generated stars (PL-7 as reviewed has none); a plate with star points carries the credit again. [changed in rev 2: shot 24 carries the NASA credit of item 2
   in place of the Basis credit.] The Basis credit and the caption 'today's clouds, for place only' on shots 23 and 56 are unchanged.
5. **Plate PL-7** [changed in rev 2: was 'Both plates'] is rendered at 3840 x 2160 for the film (the review: the push of shot 56 aims at a band about 10 px
   deep at 1080p), after the 1080p plate has passed the independent review (done: the 4K plate keeps the verdict; the push of shot 56
   stays at about 1.1 times at 4K delivery, the reviewer's limit).
6. **Risk note in the plate rows** ('The render lane has not yet reached the reference for this view') is replaced
   by: rows R-ref-R02 and R-ref-R03 are judged by named attributes at this framing (contract v3). [changed in rev 2]
   As of revision 2: PL-7 is COMPARABLE on all seven attributes at 1080 and at 4K by the independent reviewer; the
   photograph of shot 24 is COMPARABLE on all five as a still; both rows are judged again on the finished shots, and
   neither counts until contract v3 is frozen.

## Not changed

The narration, the timing, the cue words of the three shots, the latitude-band inset and the year clock (on shot 24
they move inside the schematic inset, item 2), the caption 'view from a point 400 km above 5 N, held still' on shots
23 and 56, the contract's threshold for a reference row.

## Also: the crops of MV-2 (shots 05, 13) and the frame of PL-2 (added 18 December after the motion review)

From `docs/media-studio/render/evidence/moving-clips-motion-review-20261218.md` (no High defect; these are its M1, M2
and L3):

7. **MV-2 is rendered at 2560 x 1440**, as MV-3 is. Shot 07 uses the full frame. Shot 05's 'crop of the lower third'
   becomes: a crop of no more than 1.25 times on the equator band, with the push toward the equator. Shot 13's 'cropped
   on the upper part' becomes: a crop of no more than 1.25 times on the upper part, with a slow push. Both crops are
   placed on the picture as rendered and neither enlarges a pixel of the 2560 frame.
8. **PL-2**, the held still of shot 03 (also shots 04 and 53), is frame 358 of MV-1 as timed for timing v4: the last
   frame of shot 02. The plan's '355' was the frame count of an earlier timing.

## Revision 2 (18 December 2026): why a photograph

The owner approved the substitution with conditions on 18 December 2026
(`docs/media-studio/OWNER_AMENDMENTS_20261218B.md`, section I). Evidence: the stop of the rendered route
(`docs/media-studio/render/README.md`, 'PL-8 (job B)'), the independent review of the photograph
(`docs/media-studio/render/evidence/attr-review-r03-round13-photo-20261218.md`) and its provenance note
(`docs/media-studio/render/evidence/shot24-photo-provenance-20261218.md`). Open before the shot can be accepted: the
finished shot's independent review against all R03 attributes and scientific accuracy; a full-rate encode checked for
the block churn the reviewer saw in a low-rate proxy; the rights row in `rights/assets.json` (use outside the United
States is not established by NASA's page and stays on hold there); NASA's archive original, requested through the
second agent. Draft contract v3 carries the photograph in row R-ref-R03 and the conditions in the new row R-E7.

## Revision 3 (18 December 2026): corner tag; archive original

Shot 24's corner tag is 'Today' (item 2), so that no label outside the schematic inset presents the photograph as a
stopped Earth. Since revision 2: NASA's archive original was fetched and is the same file as the copy held (same
sha256); the rights row `nasa-iss071e067117` and its evidence note are in `rights/`; use outside the United States
stays open and on hold in the release gate.

## Revision 4 (18 December 2026): after the second read of the draft contract

Cue times of shot 24 follow timing v5 (item 2). The credit condition of item 4 is stated. Rendered-plate share
(contract R-D4): shot 24 is no longer a rendered plate, so its seconds leave the plan's count of rendered Earth
seconds; by the second independent read of the draft contract the count still holds (242.5 s against 201.7 s needed)
and it is counted again on the master. The plan's credit 'rendered from satellite data, not a photograph' is not used
on shot 24. The end card and the description carry NASA's requested courtesy line for the photograph with its photo
number (the rights row's attribution); amendment 5's end card takes that line when it is revised. Draft contract v3
frames rows R-ref-R02 and R-ref-R03 by this revision's words.

## Revision 5 (18 December 2026): shot 24's inset after the independent finished-shot review

Contract v3 was frozen with the framings of revision 4; their words bind and are not changed by this revision.
The independent review of the finished shot (`render/composite/evidence/shot24-finished-review-20261218.md`) found the
photograph COMPARABLE on all seven attributes of R-ref-R03 and found row R-E7 failing on one clause (S24-01, high):
with about 38 words on screen in 3.67 s and "set in the east" heard over a real west-north-west sunset, a first-time
viewer could take the photograph for the stopped Earth. The owner forbids exactly that ("Never represent an actual
orbital sunset photograph as evidence of the hypothetical stopped Earth."), so the shot's design changes:

- Shot 24's inset, still one inset marked 'schematic: a stopped Earth', holds only: its heading; the latitude bands as
  a glyph with no text (the shaded band and the two hatched caps); the label 'sets in the east', placed clear of the
  polar hatch; the year clock completing one lap at 'a year'. It is smaller, opaque, bordered, and sits in the dark
  top right of the frame, off the photograph's upper glow.
- The labelled latitude inset (band labelled with the plan's string inside "rises in the western half of the horizon";
  caps labelled 'at some longitudes, depends on how Earth stopped'; an 'equator' label) leaves shot 24 and is shown on
  shot 26, under "Almost anywhere you stood…", where the narration itself makes the latitude caveat. The contract's
  scene item for the labelled inset names no shot; the item for shot 24 asks that its inset hold the latitude bands,
  which the glyph does. If shot 26 is crowded at 390 px with the inset, the inset gets a beat of its own instead of
  smaller text.
- 'Today' and the owner's caption are on from the first frame at full strength; 'sets in the east' begins to appear at
  the first frame and is fully visible before the word "east" ends.
- Unchanged: the photograph full frame by crop and resampling only, ungraded (the paler upper band, S24-03, is the
  photograph's own); the caption word for word at its present size; nothing on or pointing into the photograph.

The revised shot is reviewed again by the independent reviewer, and by readers who have not seen the plan, shown only
the frames and the words heard, who are asked what the picture shows. A person's watch with sound is still owed and is
part of the owner's consolidated review; no reader here can hear.

## Revision 6 (18 December 2026): shot 24 after the re-review of revision 2

The same independent reviewer re-reviewed the rebuilt shot (clip sha256 `35f79779…1e71`;
`render/composite/evidence/shot24-finished-review2-20261218.md`; record
`render/evidence/attr-record-R-ref-R03-shot24-rev2-20261218.json`): R-ref-R03 COMPARABLE on all seven attributes, every
on-screen clause of R-E7 PASS, the photograph region equal on all 88 lossless frames, finding S24-01 closed on screen
evidence. Three readers who had seen no plan, shown only frames and the heard words, all read the photograph as
today's Earth (`render/composite/evidence/shot24-rev2-blind-readings-20261218.md`). Both reviews found the text-free
band glyph unreadable (a grey rectangle), and the reviewer found the 'schematic' heading dimmer than the label under it.
Revision 3 of the shot therefore changes only this, inside the frozen contract's words:

- The latitude bands are drawn on a small globe disc with no text (the diagram lane's `lat_globe`, tilted so the
  north cap shows as a hatched ellipse, the equator dashed), in place of the flat rectangle. The contract's item for
  shot 24 asks that the inset hold the latitude bands; the globe does.
- The heading 'schematic: a stopped Earth' is drawn at least as bright as 'sets in the east'.
- 'sets in the east' is whole from the first frame.
- The photograph, its window and drift, the owner's caption, the 'Today' tag, the year clock and its cues are unchanged.
- The word 'schematic' under the labelled latitude inset on shot 26 follows amendment 1 rule 2 (a drawn explanation of
  the hypothetical is marked as a drawing).

Still open for this shot: the watch with sound that R-E7 asks of a person (the reviewer and the readers cannot hear);
the cut 23 to 24 (shot 23 is in build); regions other than the US in the rights row. The cut 24 to 25 was judged not
seen as a defect at a hard cut; its cause (the diagram clip carries no colour range tag, so its black level is a
decoder's guess) is fixed in the assembly, which declares every input's range and tags the master, never by grading
the photograph.

