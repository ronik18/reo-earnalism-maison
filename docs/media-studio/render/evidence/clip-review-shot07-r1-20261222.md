# Independent clip review: Earth flagship shot 07, build r1

Date: 22 December 2026. Reviewer: an independent reviewer that made none of this clip, its plate or its overlay.
The clip had not been reviewed before.

| | |
|---|---|
| Clip | `production/audiovisual/earth-stops/media/composite-moving-mv2-shot07-r1/shot-07.mov` |
| sha256 | `b24753c6a83848d39aea34cc0209eb7cd0327b63fe8cf64611d0b643152b15c6` (matches the brief) |
| Size | 321,327,278 bytes (matches) |
| **Verdict** | **SEND BACK** (one medium finding and three low ones against look spec 7; no high finding; the fix is in the overlay only) |

## 1. What this verdict is, and is not

- It is information for a possible stand-in in a **private** master. It is not acceptance of a film, of a scene or of
  a master, and it is not a release, rights or factual decision.
- It covers this one build (root's r1 of 19 December) and nothing else. **It does not cover the other maker's later
  versions of shots 06 to 08.** Those are not in the cloud checkout and were not seen.
- Stated, not resolved: an owner hold on the 06 to 08 sequence was **reported** through the pull request ("use E as
  foundation", "exclude sequential D"). The versions those letters name are another maker's and are on the owner's
  computer. This review neither confirms nor weighs that hold, and nothing here is a reason to lift it. Whether r1 may
  stand in anywhere while the hold is reported is not the reviewer's decision.
- Order of work: the encoded clip was pulled, hashed, decoded and looked at first; the contract and plan were read
  second; the maker's records were read last.

## 2. Lineage, from the build records

| Shot | Build | Picture source named by its record | Cloud map |
|---|---|---|---|
| 07 r1 (this clip) | `composite-moving-mv2-shot07-r1` | Moving render MV-2 (`docs/media-studio/render/shots/mv-2.json`, sha256 `bd3ee764…`), input frames 1 to 226 of the second host, 2560 x 1440, full frame, one Lanczos pass to 1920 x 1080. The record calls the frames "a conditional production admission, not an accepted clip". Day map `day_8k` (8192-wide, derived from the January 2004 map). | `clouds` = `cloud_combined_2048.tif`, the 2048 x 1024 greyscale cloud composite, as fetched (registry in `docs/media-studio/render/earth_spec.py`) |
| 05 (accepted, `b018d7b6…`) | `composite-moving-mv2-shot05-r2` | The same MV-2 shot file and the same second-host frames, numbers 1 to 103, with a push | the same map |
| 06 (accepted, `fffd1c9e…`) | `diagram-clips-fix6` | A vector diagram; no Earth plate | none |
| 08 (accepted, `c3a7673e…`) | `composite-packageC-r5` | Still plate PL-3 (`docs/media-studio/render/shots/pl-03.json`), 3840 x 2160, second host | **none**: PL-3 is rendered with the cloud layer off |
| 09 (accepted, `ef9c187e…`) | `diagram-clips-fix1` | A diagram clip (hash verified; its picture was not opened in this review) | not read |

- The records name **no lineage letter** (no A to E) for any of these builds. The letters in the reported hold belong
  to the other maker's versions; nothing in the cloud records maps r1 or the cloud's accepted 06 and 08 onto them.
- Shot 07 r1 was built against `timing-v5.json` and names contract v4. Checked here: timing v7 gives shot 07 the same
  226 frames, the same start frame (1158) and the same six word times to 0.01 s; the contract item that names shot 07
  is word for word the same in v4 and v5.
- The cloud map's bytes, source and terms were not verified in this review (records read only).

## 3. Checks

| Check | Result |
|---|---|
| sha256 and byte size after the pull | PASS |
| Frames decoded | 226 of 226, no decode error; presentation times step by 1/24 s throughout |
| Frame count against the plan (226 at 24 fps) | PASS (9.417 s) |
| Picture | 1920 x 1080, progressive, ProRes 422 HQ, 10-bit 4:2:2 |
| Colour tags | bt709 primaries, transfer and matrix, video range; black sits at code 64 (lowest sample 62, at text edges), peak 888: legal |
| Duplicated frames | none (smallest whole-frame change between neighbours 4.08 of 255; the sky is exactly black and still) |
| Dropped frames | none (ten-frame cloud displacement on the equator 55 or 56 px in every interval tested) |
| Camera | locked: limb position steady to 0.004 px (standard deviation) on three rays over all frames |
| Ground | still: Sahara detail moves 0.06 px at most between frame 0 and any later frame |
| Corner tag 'Case 1: the ground stops' | on all 226 frames, pixel-aligned with the tags of 05, 06 and 08 |
| Agency named on screen (R-E5) | none |
| Planet share of the frame (R-D4) | 66 per cent; overlays well under half of the planet |
| Neighbour clips | 05, 06, 08, 09 found by `master-v7/shot-list-v7.json`, sha256 verified |

## 4. Motion, measured on every frame

| Measure | Value |
|---|---|
| Cloud drift on the equator at the central meridian (frames 1 to 60, before the arrow covers it) | 5.60 px a frame, standard deviation 0.07, range 5.46 to 5.76 |
| Largest change of that speed between consecutive frames | 0.14 px (frame 28) |
| Cloud drift about 4 degrees south of the equator (all frames) | 5.28 px a frame, standard deviation 0.05 (the camera gives 5.33 there for 6 degrees a second) |
| Direction | east (left to right) everywhere measured; nothing moves west |
| Implied rate | The plate's camera (2.0 R, 40 degree vertical field) gives 5.55 px a frame for 6 degrees a second, which is 1,436 times real speed. Measured 5.60: within about 1 per cent. The label 'about 1,400' is the record's computed 1,436 rounded to two figures. |
| Stutter, jump, speed pulse | none found. A 0.2 to 0.3 px wobble near frames 164 to 167 appears in one measuring window and not in three others: it is the measurement, not the picture. |
| Mean picture level | 67.4 at frame 0 to 62.5 at frame 225; largest single step 1.08 at frame 121 (a label arriving, finding C07-03) |

Terminator: none in frame; the whole visible disc is lit (the Sun is behind the camera), the same as shot 08.
Limb: a thin blue rim of constant width, no crawl, no stair-stepping at native size. Cloud shadows travel with the
clouds. No banding (the sky is flat black), no blocking, no ringing that shows at native size.

## 5. Text on screen

Timecodes are in the clip (frame, seconds) with the film time in brackets; the shot starts at film frame 1158, 0:48.25.

| Element | Wording, as read from the frames | On screen | Its word in timing v7 |
|---|---|---|---|
| Corner tag | Case 1: the ground stops | 0 to 225 | - |
| Disclosure, left | rendered / from satellite / data, not a live / view or a photograph | 0 to 225 | - |
| Disclosure, right | cloud drift: / time-lapse / illustration, / not a model | 0 to 225 | - |
| Label | ground: stopped | fades in 17 to 22, whole 23 to 28, gone by 31 (0.71 to 1.29 s) | "stopped" 0.74 s |
| Label | air: drifting / east, illustrative | fades in 35 to 40, whole 41 to 71, gone by 75 (1.46 to 3.13 s) | "they" 1.50 s |
| East arrow on the equator | (blue line, drawn west to east) | drawn 63 to 80, then held | "east" 2.58 s |
| Label | the ground's old speed | fades in 78 to 85, then held | "ground's" 3.30 s |
| Readout | 1,674 km/h | fades in 121 to 128, then held (4.0 s whole) | "1,674" 5.14 s |
| Label | time-lapse: about 1,400 / times real speed | fades in 121 to 129, then held (4.0 s whole) | "1,674" 5.14 s |
| Equator line (white) | - | drawn 208 to 222, whole 222 to 225 | "equator." 8.70 s |

- Every cue lands on its word within two frames.
- Wording against the contract (v5, scene es03) and the plan row: the cloud layer drifts east over the stopped
  ground; the time-lapse rate is shown where the ground's speed is read out; the only speed figure is the spoken
  1,674 km/h; the qualification of the drift ('illustration, not a model') is on every frame. All met. The label
  texts are the plan row's.
- Size (capital height, estimated from the measured line boxes): tag about 38 px; labels about 32 px; disclosure
  lines about 30 px (2.8 per cent of the frame height). At 480 x 270 every string is still readable, the disclosure lines included.

## 6. Findings

| Id | Class | Where | Finding |
|---|---|---|---|
| C07-01 | **medium** | frames 17 to 30, 0.71 to 1.25 s (film 0:48.96 to 0:49.50) | The label 'ground: stopped' is on screen for 14 frames and whole for about 7 (0.29 s). It cannot be read: at speed it is a blink in the upper left. Look spec 7 asks 1.5 s fully visible. This is the build's design (the label leaves on the next cue, "they"), not an encoding fault. The fact itself is not lost (the corner tag and the narration both say it), which is why this is medium and not high. |
| C07-02 | low | frames 41 to 71, 1.71 to 2.96 s | 'air: drifting east, illustrative' is whole for 31 frames (1.29 s), under the same 1.5 s. Five words in two lines; readable once, not comfortably. Its qualification stays on screen in the right-hand disclosure. |
| C07-03 | low | frame 121, 5.04 s (film 0:53.29) | Two new elements arrive together: the readout '1,674 km/h' and the time-lapse label (look spec 7: at most one new element in any 0.4 s). On the same frame the dark panel under 'the ground's old speed' grows to two lines in a single step while its text is still fading in: a one-frame pop about 550 x 60 px ("nothing pops"). |
| C07-04 | low | frames 208 to 225, 8.67 to 9.38 s | The white equator line is drawn in 0.6 s and is whole for 4 frames before the cut. It is drawn over the blue arrow's shaft and leaves the blue arrowhead sticking out on both sides of it near the right-hand end, at a slightly different angle. Seen at native size and at 480 wide. The late cue is the plan's (the word "equator." is the last word of the sentence). |
| C07-05 | low | whole clip | The clouds are soft and blobby at this framing: the cloud map is 2048 px round the globe, about a quarter of what this close view would need for crisp detail. Look only; the accepted shot 05 uses the same frames. |
| C07-06 | low | cut 07 to 08 | Shot 07 is under broken cloud; shot 08's plate has no cloud layer at all, so the clouds vanish on the cut. The cut also changes scale and mode (close plate to graticule view), which hides most of it. A property of the pair, not of this clip alone. |
| C07-07 | low | records | The build manifest's `clip` field holds a build-scratch path, in a tracked file of a public repository. There is no measure record beside this build (the accepted 05 and 08 builds each carry one). No effect on the picture. |

Nothing found is high. Nothing found contradicts the contract's must-show or must-not-show items for this shot.

## 7. The cuts

Measured on the last and first decoded frames, same decode method for all.

| Cut | Mean level | Position and scale | Light | Colour | Read |
|---|---|---|---|---|---|
| 06 to 07 | 34.4 to 67.3 (+32.9) | Diagram (bus under a dark sky) to the close globe; the corner tag does not move by a pixel | n/a to fully lit disc | dark blue-brown diagram to the plate | A clean change of mode. The step up in level is in the range of cuts already accepted elsewhere in the film. |
| 07 to 08 | 62.4 to 33.5 (-28.8) | Disc radius about 895 px, centre near (959, 48), limb along the bottom, to a whole disc of radius about 485 px centred near (658, 538); Africa is in both | fully lit in both, no terminator in either | desert 174/148/120 to 187/164/136, ocean 25/36/53 to 23/36/55: the same palette, 08 a little brighter on land | Reads as a pull back to the whole planet. The clouds vanish (C07-06). Tag pixel-aligned. |
| 05 to 06 to 07 (context) | 05 ends at 68.9 | Shot 07's first frame is the same plate frame as shot 05's first frame (identical pixels away from the overlays), so the cloud field starts again from where shot 05 started, and the equator outline drawn in shot 05 is gone and is drawn again at the end of 07 | same | same | By plan (05 reuses the opening of the 07 plate). With 10.75 s of diagram between them a first-time viewer has no way to notice the clouds restarting. |

## 8. INSUFFICIENT EVIDENCE (not judged; none of these is a pass)

- Playback at real speed on a display or a phone: the clip was judged from every decoded frame, frame-to-frame
  measurements, stepped sequences and a 480 x 270 reduction, not by watching it run. Judder or strobing of the cloud
  layer at 5.6 px a frame that only shows in real-time viewing is not ruled out by measurement.
- Sound: no audio was heard. Cue timing was compared with the word times of timing v7, not with the recorded voice.
- The contract's "same time-lapse rate as shot 02": the rate of this clip was measured (section 4); shot 02's footage
  was not measured beside it in this review.
- The cuts inside an assembled master (with sound, at speed): only boundary frames were compared.
- The MV-2 input frames' own admission (the record calls it conditional) and the reference rows a moving globe may
  be compared against: not re-judged here.
- Rights and provenance of the day and cloud maps: records read, nothing verified.
- Colour on a calibrated display.
- The other maker's later versions of shots 06 to 08, and how this clip would sit against them.

## 9. Verdict and what would change it

**SEND BACK.** The plate, the encode, the motion and the wording hold; the overlay's timing breaks look spec 7 in
three places, one of them (C07-01) plain to a first-time viewer. All of it is in the overlay: the build record shows
the output equal to the plate frames away from the overlays, so no frame of the moving render needs to be made again.

To clear it:

1. C07-01: keep 'ground: stopped' whole for at least 1.5 s (for example, hold it to the cue "ground's", or to the end).
2. C07-03: put at least 0.4 s between the readout and the time-lapse label, and ease the panel's growth.
3. C07-02, C07-04: lengthen the 'air' label by a few frames; let the equator line cover or replace the arrowhead.

C07-05 to C07-07 need no change to this clip.

For a private-master stand-in the plain reading is: this clip is technically sound and says nothing wrong, and it
would show a label blink at 0:48.96, a doubled arrival at 0:53.29 and an untidy last half second. It is unaccepted,
and if used it should be marked as a stand-in and as r1. That use, and the reported hold, are for the integration
owner and the owner to settle; this record settles neither.
