# Independent review: shot 02 revision 2 (package D), 18 December 2026

Reviewer: the same independent reviewer as the first review of package D (`review-packageD-20261218.md`). I made
none of this material and fixed nothing. This is a clip verdict for the rebuilt shot 02 only. Sound, sync by ear,
pacing and real-time playback are NOT ASSESSED; every judgement below is from decoded frames.

## Material

| Item | File | sha256 | Check |
|---|---|---|---|
| New build | `composite-packageD-r3/shot-02.mov` | b759d60fd5bd83da1e60f8683782457602213e78afbb0c44eac56ca5f77e62fe | verified; ProRes 422 HQ (apch), yuv422p10le, bt709 tv, 24 fps, 107 frames |
| First build | `composite-packageD/shot-02.mov` | c80f6150f8d00b45... | as in the first review |
| Shot 01 final | `composite-moving3/shot-01.mov` | 8a018dcb664fa0b6f1ec81b1c86e5f5df28d1723917f70fc2f2bf328f29c50b2 | verified; 251 frames, MV-1 files 1-251 |
| Shot 03 accepted | `composite-packageD-r2/shot-03.mov` | eef10ab4... | the re-checked build; plate MV-1 file 358 |
| Spec | `shot-02.json` | cb679f789ed83dd3ad32ea27122ca772cc67b17893fddac61024d2369504a5f9 | matches the manifest |
| Timing | `timing-v5.json` | 66f22aa0e15904a34c0125cf386bcc464cc7e38fcc01ebc0a3ae5d345b1bb533 | matches the manifest |

Frame records: 107 records for output frames 0-106. Inputs are MV-1 files 252-358: consecutive, none repeated, all 107
input hashes distinct. I hashed all 107 input PNGs myself and every one matches its record. They are the same input
files as in the first build, so the picture under the overlays is the same footage.

## Method

I decoded every frame twice, at low priority on two cores:
- 10-bit Y: minimum, maximum, counts below 64 and 60 and above 940, frame-to-frame change, repeated frames.
- RGB (bt709, tv to full range): each frame compared with its own MV-1 input to get the overlay mask, and with the
  same frame of the first build to locate every change.

I looked at full frames, at 390 px wide, and at the arrow growth frames at 1.5x and 4x, nearest-neighbour. I measured
fade curves of each element against its own final state, and clearances on the ink. For the two cuts I compared the
stored last and first frames, with the plate inputs, region by region.

## Measured

- Luma: minimum Y 62 (10-bit), no pixel below 60, maximum 888, none above 940. No repeated frame.
- Mean Y rises smoothly from 162 to 172 as the lit cloud moves on.
- Encode error against the source, away from overlays: at most 21 8-bit code values at cloud edges, p99.9 at most 10,
  and a mean offset of about -0.7. This matches the first build; nothing is visible at 1x or 4x.
- Every change from the first build is one of the declared changes:
  - Frames 0-106: credit line 6 only, at x 1578-1721, y 780-830 ('time-lapse').
  - Frames 0-8: the carried sea arrows of shot 01, which now match the rebuilt shot 01.
  - Frames 63-99: the cloud leader, which now arrives with its label.
  - Frames 77-106: the new 'schematic' tag and its leader, and the sea arrows' new growth and heads.
- Nothing else moved: the bar, the case tag, the inset, 'ground: stopped' with its leader, and the first five credit
  lines are unchanged on every frame.

## Claims, tested

**R02-01, straight arrows: CLOSED.**
- All three sea arrows draw nothing from 'sea' (frame 79) to frame 83.
- First ink is at frame 84 (3.50 s; the word 'sea' starts at 3.30 s). The top and middle arrows each arrive as a shaft
  about one head long with the head at its tip, at partial alpha. The bottom arrow starts on the same frame but much
  fainter, and is still translucent at frame 85. All three are at full strength by frame 86. Growth ends at 'not' (frame 95).
- On every growth frame (84-95) each head sits on its own shaft. Each head points east-south-east along its arrow from
  its first visible frame to the last. Nothing pops: the old north-pointing heads of frames 80-83 are gone.
- At 1x this reads as three arrows sliding out east on the word 'sea'.
- The cosmetic side effect is the same as R03r2-01 on the dial: on the first one or two partial-alpha frames of each
  arrow (84 for the top and middle arrows, 84-85 for the bottom), the shaft's end shows through the translucent head as a
  brighter tongue (R02-r2-03).
- This also closes the straight-arrow part of R03-02. The dial part was already closed in the re-check of shot 03.

**R02-02, hyphen: CLOSED.**
- Credit line 6 now reads 'time-lapse' with a plain hyphen and no spaces, on all 107 frames.
- No other credit line changed: lines 1-5 and 7-8 show 0 difference from the first build. The unit is not re-broken.

**R02-03, 'schematic' tag on the sea arrows: substitution ACCEPTED, with a residual Low (R02-r2-01).**
- The tag 'schematic' is set at x 303-530, y 654-690 (ink). It fades in over frames 77-85: it starts 0.15 s before
  'sea', as every label does, and is full at 3.54 s. It stays to the end.
- Its leader runs from x 545, y 676 to a dot on the tail of the middle arrow. It strikes no word. It runs roughly
  parallel to the 'ground: stopped' leader, at least 90 px from it, and does not cross it.
- The panel clearance is exactly 24 px (tag ink bottom at y 690, inset panel top edge at y 715): the floor, met.
- Does it do the job R02-03 asked for? Yes, on a reading at 1920: the arrows are marked as a diagram, the credit unit
  still says the cloud drift is an illustration, and nothing on screen claims the arrows are computed.
- Two 'schematic' words on one frame do partly confuse. The free tag stands directly above the inset's panel, 24 px
  from it, in the same grey and the same size. It overlaps the inset's own 'schematic' horizontally by about 55 px
  (x 303-357), so the claim that it does not sit above that word is only partly true.
- At 390 px wide, the tag's 3 px leader thins to a faint line. The tag then reads first as a caption of the inset box,
  repeated, and only second as a label of the arrows.
- See R02-r2-01. That the cloud-drift line could not be widened within title-safe and x 1824 is the maker's own
  measurement; I did not re-measure it.

**R02-04, cloud leader with its label at 'air': CLOSED.**
- The leader is drawn at full length and fades in with 'air and sea: still moving east' over frames 62-71 (first ink
  at frame 62-63, full at frame 71 = 2.96 s).
- Its dot sits on the moving cloud and tracks it east to the last frame. From frame 100 it is identical to the first
  build's end state.
- Cue timing: the word 'air' starts at 2.7417 s in timing v5 (word 32; the shot starts at 10.4583 s). The cue is forced
  to 2.7083 s (frame 65), 0.033 s or 0.8 frame early. The reason is recorded (reading tail: entrance 0.25 s plus 1.5 s
  read before the shot ends at 4.458 s).
- The label is therefore fully up for 1.50 s and on screen for 1.9 s, beginning as the word is spoken.
- The contract es01 must_show requirement (both labels with the stop, the air and sea label as the narration reaches
  'air') is MET.
- Plan note: direction-manifest row 02 anchors 'arrow from the label to the moving cloud layer' at [not]. That arrival
  now happens at [air], and nothing new arrives at 'not' (the arrows finish growing there). This is my suggested fix
  and is not a defect in the clip, but root should record it against the plan row (R02-r2-04).
- The dot ending on bright cloud is still low-contrast, white on white. It is visible at 1920 and faint at 390.

**R02-05: STANDS, as ruled.** The lower block of the unit swaps on the 01 to 02 cut. It is unchanged.

## Cuts

**01 to 02 (stored last frame 250 of shot 01 final, first frame 0 of 02):**
- The picture is continuous: MV-1 files 251 to 252, camera locked. The plate difference across the cut equals the
  difference between the two inputs (mean 3.2 code values, the ground and cloud moving about 2.5 px).
- Decoded and compared region by region, with 0 difference (max 0) on both frames:
  - the question bar panel;
  - 'air moves with you';
  - 'sea moves with you (schematic)';
  - the first four credit lines.
- The two leaders and three sea arrows move 1 to 3 px east with the ground: their component boxes shift by that much
  at unchanged size. Nothing jumps.
- What changes on the cut: the case tag goes from 'Today' to 'Case 1: the ground stops' (contract), and the unit's
  lower block swaps (R02-05).
- The carried overlays fade over frames 0-8 and are gone from frame 9, within noise. The maker states frame 11; the
  difference does not matter.
- The cut is clean.

**02 to 03 (last frame 106 of 02, first frame 0 of the accepted 03):**
- Same plate, MV-1 file 358 on both sides: the difference away from overlays has a mean of 0.006, and its maximum of
  19 is at overlay fringes. The cloud drift halts on the cut. The first credit block is in the same place.
- Every overlay of 02 clears at once: the bar, labels, leaders, inset, arrows, the tag and the drift lines of the unit.
- The case tag goes from 'Case 1: the ground stops' to 'Today'.
- As in the first review, this reads as a deliberate hold for the question. The note stands that the same frame is
  tagged first 'Case 1' and then 'Today'. No new issue.

## Lane rules and contract, every frame

- Items:
  - Frame 0 is the densest: the bar (panel, exception b), 'air moves with you', 'sea moves with you' plus
    '(schematic)' as two plain baselines, and the unit make 5 items, 39 words with the tag.
  - From frame 9 at most 4 items. Both one-word 'schematic' labels are tags under R7(c) and are not counted.
  - Exception b is used by at most two statements (bar, air).
  - Frames using exception b need a person's real-time viewing, as the maker flags.
- Arrivals:
  - Inset at 19, 'ground: stopped' at 29: 0.42 s apart.
  - 'air' at 62, 'sea' at 77: 0.63 s apart.
  - At 'sea' the tag, its leader and the arrows arrive as one statement ('these arrows are schematic'). I accept this
    under R2(g).
- Clearances: minimum 25.0 px (bar panel to limb, frame 19), as declared. The new tag to the inset panel is exactly
  24 px, the floor. The unit clears the limb by at least 33 px.
- 390 px: the bar, labels, tag and credit text have ascenders of 32-36 px, which is 6.5-7.3 px at 390, above the 6 px
  floor. The 3 px leaders are faint at 390 (R02-r2-01).
- Required lines: both are on every frame, the second now with a plain hyphen.
- Legal levels: met (see Measured).
- Contract v4 es01 for shot 02:
  - must_show 0 (bar stays through the stop): MET.
  - must_show 4: MET. The stop is at frames 31-36 on 'stops'. Both labels are word for word. Cloud east and the ocean
    arrows east, now without the entrance defect.
  - must_show 5 ('schematic' inset, figure moving east over a stopped bar): MET.
  - must_show 6 (tag 'Case 1: the ground stops'): MET.
  - must_not_show: all MET. No label on a glint; nothing moves west (the heads never point west or north now); no
    damage, waves or landscape; no generative shot; no speed figure and no unregistered number (the only numeral is
    the tag's '1'); no ground view or face.

## Footage reading

The footage reading of the first review still holds on these bytes. The inputs are byte-identical, and the
composite equals the input away from the overlays (frame records: 0 differing pixels; my check agrees within the
encode error). The ground stops at 'stops' (frames 31-36) and is still from about frame 48. The cloud keeps moving
east to the last frame: the air leader's dot moves east at about 2-3 px per frame through frames 71-106.

## Findings

| Id | Severity | Frames / place | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R02-r2-01 | Low (principal's reading) | 77-106; tag at x 303-530, y 654-690; inset panel from y 715 | The arrows' 'schematic' tag stands 24 px above the inset's panel, in the inset's own grey and size, overlapping the inset's 'schematic' horizontally by about 55 px. Two identical words stacked read at first glance as a repeated caption of the inset. The tag's link to the arrows rests on a 3 px leader that is faint at 390 px. R02-03's purpose is met at 1920, but less surely on a phone. | Name what is meant, for example 'arrows: schematic' (it would then count as an item; frames 77-106 would have 5, still within R7). Or set the tag away from the inset, nearer the arrows. Or accept by ruling after real-time viewing at phone size. |
| R02-r2-02 | Low | 78-83 (0.25 s), leader dot at the middle arrow's tail (about x 1080, y 825) | The tag's leader and its end dot are up before any arrow is drawn. For six frames the tag points at empty cloud, then the arrows grow out of the dot. At 1x this may read as an intended origin point; on frames it breaks R6 (the leader ends on nothing yet). | Delay the tag and leader to the first arrow ink (frame 84), or let the arrows draw from the cue. Or accept. |
| R02-r2-03 | Low | 84 (top and middle arrows), 84-85 (bottom arrow) | On the first partial-alpha frame of each arrow, the shaft's end shows through the translucent head as a brighter tongue. This is the same cause as R03r2-01: head and shaft are each composited at partial alpha. About one frame per arrow; probably not seen at 1x. | Composite each arrow (shaft and head) as one layer and fade the layer, or clip the shaft at the head's base. The same fix applies to R03r2-01. |
| R02-r2-04 | Note (record) | 65 and 95 | The plan row's [not] arrival ('arrow from the label to the moving cloud layer') now arrives at [air] with its label, as the first review proposed. Nothing new arrives at 'not'. | Root records the change against direction-manifest row 02, or a ruling. |

## Status of earlier findings on 02

| Finding | Status |
|---|---|
| R02-01 (Medium, popping and turning arrowheads) | CLOSED. Measured on every growth frame 84-95: no head without a shaft, no turning head, no pop. |
| R02-02 (spaced hyphen) | CLOSED. |
| R02-03 (sea arrows not marked as schematic) | CLOSED by the accepted substitution; residual Low R02-r2-01. |
| R02-04 (cloud leader late, weak end) | CLOSED for the timing. The white-on-white end dot is unchanged and noted. |
| R02-05 (unit lower block swaps on the cut) | STANDS as ruled. |
| R03-02, straight-arrow part | CLOSED. The dial part was closed in the shot 03 re-check. |

## Verdict

**Shot 02 revision 2: ACCEPT AS A CLIP** (replaces the first build). It has no High and no Medium findings; three Lows
and one record note. R02-r2-01 needs a real-time viewing at phone size and either a ruling or the small wording or
placement fix. The clip verdict accepts no shot or film.

## Not assessed

- Real-time playback: the arrows' growth and fades at 1x, R02-r2-01 to R02-r2-03 at normal speed, and the
  exception-b frames.
- Sound and sync by ear.
- A person's reading at 480 x 270.
- The maker's claim that no split of a widened cloud-drift line fits within title-safe and x 1824 (not re-measured).
- Shot 01's own clauses (another reviewer has it).
