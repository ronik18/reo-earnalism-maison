# Earth flagship, V10: the globe shots (36, 37, 42, 43, 45, 46, 57)

23 December 2026. Maker's record of the globe lane's work for a V10 master. Nothing here is accepted: every clip
below is new, unreviewed, and owes an independent review and retest before it may enter a master. The clips they
would replace stand by hash and were not touched. Narration, timing (v7), shot lengths, contract v6 and every
threshold are unchanged. No paid call, no GPU; the plates were rendered on the cloud container's CPU.

Findings addressed: E15 and N9-3 (one Arctic view serves six shots; shot 36 holds it for its whole length),
V8-08 (stair-stepped sea ice and a straight cut near the Bering Strait), V8-05 (the core inset's white shapes
jump). Looked at and left: the brightness steps round shot 34 (section 5). Kept as it was: the atmosphere and
limb (section 6).

**Second round, same day.** The independent retest (`docs/media-studio/direction/earth/v10-globe-clip-retest-20261223.md`)
accepted shot 37 as a clip and shots 36, 42, 43 and 57 with a records condition, and sent shots 45 and 46 back
(V10-B1). Section 10 records what was done about it. Where sections 1, 4, 7 and 8 speak of PL-14 for shots 45
and 46, section 10 replaces them: those two shots now stand on PL-17. A clip verdict is not acceptance of the film.

## 1. The view plan (E15, N9-3)

Before: plate PL-6 (pole-on over the Arctic from 3.1 planet radii, Sun at 6 o'clock) carried shots 36, 42, 43,
45, 46 and 57. Now four plates carry them. Each is PL-6's own scene with one thing changed, the camera (and the
meridian that faces it): the same NASA June 2004 day map with the sea-ice composite (now mended, section 2),
the same Sun (subsolar latitude 23.44 N), surface values, atmosphere pass and grade; no cloud layer, no night
lights, no stars, no new source imagery. The disc keeps PL-6's size and place on the plate, so the overlays'
geometry is unchanged.

| Plate | Camera | Light |
| --- | --- | --- |
| PL-6b | PL-6's own: pole-on, 3.1 R, 0 E at 6 o'clock | Sun at 6 o'clock, night a thin arc at the top |
| PL-14 | 4.2 R over 57 N 32 W (North Atlantic), turned 12.4 degrees about the view axis | Sun 35 degrees off the view axis, from below and a little right; both shores of the ocean lit |
| PL-15 | 5.0 R over 58 N 96 W (northern Canada), north up | Sun from the lower left; night a broad arc at the upper right |
| PL-16 | pole-on from 6.0 R (the cap reaches 10 N, against 19 N), 100 W at 3 o'clock | Sun at 3 o'clock, night an arc on the left |

| Shot | Time | Narration | View | Why |
| --- | --- | --- | --- | --- |
| 36 | 4:44 | "Then the magnetic field. You may have heard that without spin the magnetic field vanishes." | PL-16 | The chapter opens on a view no other shot uses. Contract es09 asks for the title over the pole-on stopped globe, so the view stays pole-on: from further out, turned, lit from the side, with the night beside the text. The push is 1.00 to 1.09 (was 1.00 to 1.04). No cut and no near-black globe (V8-01 stays cured). |
| 40 | 5:16 | (Venus and Mercury) | PL-9 | Unchanged: moved off the Arctic view in V9 and accepted there. Not rebuilt. |
| 42 | 5:34 | "For a core with no spin, the pages we read give no answer about the field." | PL-15 | The chapter closes on a different, high-latitude view. The cut to shot 43 used to be a same-view join; it is now a change of view at the change of chapter. |
| 43 | 5:40 | "Then the sea and the Moon. The Moon would still raise two bulges of water, one on the near side and one on the far." | PL-6b | The bulges and the Moon's ring are drawn round the pole, so the tide block opens pole-on: PL-6's own view, re-rendered with the mended ice. |
| 45 | 5:57 | "... a coast would meet one only as the Moon moves round the sky: a high tide about every 13.7 days." | PL-14 | An ocean between two lit shores, with the coast marker on a real coast (the head of the Bay of Fundy; no place is named on screen and no tide figure for a place is given). The marker keeps the screen direction it had (184.6 degrees), so the Moon's angles and the moment a bulge tip passes the marker are unchanged. |
| 46 | 6:08 | "That assumes the water follows the Moon, and it ignores the Sun's tides." | PL-14 | Joined to 45: it opens on 45's last window and the Moon carries on. |
| 57 | 7:57 | "and the Moon's tides would begin to spin Earth back up." | PL-6b | The answer's recap of the tide block calls back the tide block's opening view. Contract es13 asks for the pole-on Earth here, and the spin arrow is drawn round the pole. |

No view now serves more than two shots, and the two shots that share one are either joined (45, 46) or two
minutes apart as a deliberate callback (43, 57).

Not followed, and said plainly: the V9 direction's later note suggested one second plate over about 65 N 150 W
(North Pacific side up) for shots 45 and 57. A reduced-size proof of that side (62 N 170 W) was mostly open
ocean with the land in or near the terminator; the Atlantic side gives two lit shores and a coast for the
marker. Shot 57 stays pole-on because contract es13 says so.

Each plate was first rendered at 960 x 540 and looked at before its 4K render; two cameras were dropped at
that size (the North Pacific side, and a first Atlantic camera whose Sun left North America dark).

## 2. The sea ice (V8-08), mended at its source

Cause, read from the files: the day map's ice was the binary ice mask of the 2002 composite (2048 wide)
enlarged with straight interpolation, so its edge followed the source's texel grid (stair-steps); and the source
file itself has ice up to +180 degrees and open water at -180 degrees on the rows near 70 N, so the map's own
seam showed as a straight cut near Wrangel Island.

`docs/media-studio/render/derive_sea_ice_v2.py` makes the map again from the same pinned inputs with the same
ice and water rules. It resamples the mask to a north-polar equidistant grid (about 2.3 km a pixel), smooths it
there (22 km), and takes the edge back with a soft step (9 km); within 330 km of the seam at 69.9 N 180 it
smooths more widely (75 km) so the two sides meet in a curve. That stretch of the edge is an interpolation, not
data. The 50 N limit becomes a ramp from 50 to 52 N. `derive_sea_ice.py` and the first map are not edited.

Measured on the ice cover before the water rule (the report file beside the map):

| | first map | mended |
| --- | --- | --- |
| edge texels within 5 degrees of a map axis (random would be about 0.11) | 0.470 of 107,482 | 0.100 of 33,320 |
| longest jump of the edge across the 180 degree seam | 156.4 km | 4.9 km |
| texels more than half covered | 2,310,604 | 2,316,440 |

On the finished PL-6b plate against PL-6: 1.0 per cent of the disc's pixels differ by more than 8 levels, all
inside the ice zone; beyond 700 px from the pole the largest difference is 9 levels on 0.0005 per cent of the
pixels. Every shot on PL-6b, PL-14, PL-15 and PL-16 uses the mended map, so shots 36, 42, 43, 45, 46 and 57
carry it. Shot 40 no longer uses an ice plate. The mended map's sha256 and the report are in
`plates.record.json` beside the plates, and the map itself is kept there as `day_8192_june_ice-mended.png`
(the same bytes the plates were rendered from), so a plate can be rendered again.

What the mend costs: leads and fjord openings narrower than about 44 km close or turn grey; the ice edge moves
by up to about 22 km; a small rounded lobe forms where the mended edge meets the Siberian coast. The line
"sea ice added from a separate composite" stays on every one of these shots and stays true. The map is a
derived estimate, not a measured ice extent.

## 3. The core inset of shot 37 (V8-05)

Cause, read from the code: the flow was drawn as hard-edged bars clipped at the ends of their chords, so a bar
appeared at one end and vanished at the other in a single frame, about once a second.

Now each chord carries a file of chevrons that point the way the liquid moves (left side up, right side down,
as before) and travel along it at the same speed. A chevron's strength is a smooth function of its place on the
chord (nothing at the ends) and nothing is clipped, so no shape appears, vanishes or wraps in one frame. The
footage, the sentence, the four cues, the ring of current and its order of drawing, the labels and the length
are unchanged; the build names timing v7 and the frozen contract v6.

A first try (a pale band with brighter pulses) measured as smooth but read as cutlery beside a plate in stills;
it was dropped before any build.

Proof on the card alone, frames 36 to 66 (flow whole, ring not yet drawn), frame-to-frame change:

| | revision 2 | V10 |
| --- | --- | --- |
| largest frame change over the median | 1.47 | 1.02 |
| largest change of any 12 x 12 px block over its median | 1.80 (133 against 74 levels) | 1.03 (82 against 80) |

The same measure on the finished clips' inset (every frame decoded, three stretches: flow alone, ring drawn,
after the last label): revision 2 gives 1.73, 1.84 and 1.91; V10 gives 1.03, 1.04 and 1.04. Outside the inset
the V10 clip is the revision 2 picture (no pixel differs by more than 6 levels on the frames compared).

## 4. The clips

| Shot | File | Frames | sha256 | View | Would replace | Findings |
| --- | --- | --- | --- | --- | --- | --- |
| 36 | `shot-36.mov` | 159 | `c2123c96c7ed89e502e29a91148870b209e7ef37e0cc560923ba3614a5e248bf` | PL-16 | `composite-master-v8-fv1/shot-36.mov` | E15, N9-3, V8-08 |
| 37 | `shot-37.mov` | 191 | `0f067bdd6de9335bc03781d80b1a57304cd5938da3dfe7703a4bf0a0d6cacc78` | MV-3 footage (unchanged) | `composite-v6-shot37-r2/shot-37.mov` | V8-05 |
| 42 | `shot-42.mov` | 146 | `340d442ea50b8b1c5c928dd53491c2b5ced961e9aed71215855efc8c75096300` | PL-15 | `composite-packageE/shot-42.mov` | E15, V8-08 |
| 43 | `shot-43.mov` | 211 | `7da288f7462e1e0d2559b23a95215d393507e159bf3795b9fa5f2be4a30a03fb` | PL-6b | `composite-packageE-r2/shot-43.mov` | E15, V8-08 |
| 45 | `shot-45.mov` | 267 | `27839021149d4a0c9a9c9c4908ba2a98be4f5183605896da1274b5f668aa2a14` | PL-14 | `composite-packageE-r2/shot-45.mov` | E15, V8-08 |
| 46 | `shot-46.mov` | 115 | `1d7a2829b90439fff76b21bb400208a2d8ed0e592c62f22df4f5f597dd469a87` | PL-14 | `composite-packageB-rev5/shot-46.mov` | E15, V8-08 |
| 57 | `shot-57-tide.mov` | 82 | `9b67e65ba801ea609fa16a6005681f46ce8300ce3776c59add609da190a02de8` | PL-6b | `composite-packageB-rev4/shot-57-tide.mov` | E15, V8-08 |

Checked by the maker on each clip: the frame count against timing v7, ProRes 422 HQ at 1920 x 1080 and 24
frames a second, the lane's own spec check (text clear of the globe and of every drawn line, the sky exactly
black along the plate's edges, credit lines present), and the frame records (the plate identical away from the
overlays on every frame). Shot 46 opens on shot 45's last window as before (the two frames differ in 0.57 per
cent of their pixels, the same as the pair they would replace). The overlays, cues and wording of every shot
are the accepted shots' own; a cue frame moved by at most one frame with the timing file.

Each has its manifest and frame records beside it in `production/audiovisual/earth-stops/media/composite-master-v10/`,
and is listed in `production/audiovisual/earth-stops/master-v10/inputs/fix-clips-b.json`. The four plates and
their record are in `production/audiovisual/earth-stops/media/plates-4k-v10/`. All media was pushed to the
private store and read back.

## 5. The brightness steps round shot 34: not cured, and why

The steps at 4:29.4 (+62) and 4:35.9 (-65) are the cuts into and out of shot 34. Shot 34 is bound by contract
row R-E8: its picture may be cropped and resampled and nothing else, so no fade, dip or grade may be laid on
it. Its neighbours, shots 33 and 35, are vector diagram shots and belong to the diagram lane, which this lane
does not touch. The steps are the difference between a bright satellite composite and the dark-ground
diagrams on either side of it (shot 35 opens at a mean level of 18 of 255). Nothing was changed here. A cure,
if one is wanted, lies in the diagram lane (how shot 33 ends and how shot 35 opens) or in a new contract
version that permits a transition on shot 34; neither is this lane's to make.

## 6. Atmosphere and limb

The new plates use PL-6's own analytic atmosphere pass and grade, unchanged, so the limb is what the accepted
shots established: no outline was added. Measured at 4K across the sunlit limb, PL-6 against PL-14: limb at
987 px in both, glow reaching 5.5 to 6 px beyond it in both, peak colour (133, 148, 169) against (136, 153,
175). The sky is exactly black on every edge of all four plates.

## 7. What changed at the cuts

Mean picture level (8-bit luma) of the last frame before and the first frame after each cut; the neighbours are the V9 master's clips, so a neighbour rebuilt by the other lane will change its row.

| Cut | Master frame | V9 step | V10 step |
| --- | --- | --- | --- |
| 35 to 36 | 6830 | +0.0 | -3.4 |
| 36 to 37 | 6989 | +18.0 | +20.0 |
| 37 to 38 | 7180 | -28.6 | -28.5 |
| 41 to 42 | 8021 | +0.6 | -0.3 |
| 42 to 43 | 8167 | -2.4 | -1.5 |
| 43 to 44 | 8378 | -20.5 | -20.5 |
| 44 to 45 | 8574 | +4.1 | +5.3 |
| 45 to 46 | 8841 | +0.0 | +0.0 |
| 46 to 47 | 8956 | -23.5 | -25.7 |
| 56 to 57 | 11458 | -7.1 | -7.1 |
| 57 to 58 | 11540 | -22.7 | -22.7 |

## 8. What remains weak

- Every clip here is unreviewed. No one but the maker has seen them, and stills and measures are not a viewing.
- On PL-14 (shots 45, 46) the Moon's ring is the same screen-plane schematic as on the pole-on view; over an
  oblique globe it is not the Moon's real path. The shots say "schematic" as before. A reviewer may prefer the
  pole-on view here for that reason; the spec's plate block is the only thing to change.
- PL-16 (shot 36) and PL-6b (43, 57) are both pole-on with the ice cap central. They differ in distance, turn
  and light, but a viewer may still read them as one view.
- PL-15 (shot 42) has a broad night side at the upper right that is black, as every night side of these plates
  is (no night-side floor was added).
- Greenland's ice sheet reads grey and patchy. That is the June base map's land, not the sea-ice composite,
  and it was so on PL-6.
- The cut from 42 to 43 is now a cut between two globes of the same size. It falls on a chapter change, but it
  has not been watched in motion.
- The 1080 files recorded beside the plates are downscales of the 4K plates, not separate renders.
- (Closed in the second round, section 10.) The four plate ids were not in `credits.py` when the first clips
  were built; their manifests say the record was declared in the build's own process.
- The accepted clips were built on timing v5; these name timing v7 (review note V9-05). Cue frames moved by
  less than one frame.

## 9. Files

- `docs/media-studio/render/derive_sea_ice_v2.py` (the mend)
- `docs/media-studio/render/composite/rev_v10_plates.py` and `shots-v7/v10/plates/` (the four cameras, the coast marker)
- `docs/media-studio/render/composite/rev_v10_globe.py` and `shots-v7/v10/shot-36, 42, 43, 45, 46, 57-tide.json`
- `docs/media-studio/render/composite/rev_v10_37.py` and `shots-v7/v10/shot-37.json`
- Second round: `shots-v7/v10/plates/pl-17.json` and `coast-marker-pl-17.json`, `shots-v7/v10/r2/shot-45.json` and
  `shot-46.json`, `composite/tests/test_rev_v10_globe.py`; changed: `composite/credits.py`,
  `composite/tests/test_rules.py`, `production/audiovisual/earth-stops/rights/assets.json`

## 10. Second round, after the independent retest

### V10-B1: shots 45 and 46 rebuilt on a pole-on plate

The fault was the maker's and is as the retest says. The Moon's ring, the Moon and the water outline are drawn
flat to the screen. Over a globe seen along its axis that plane is the equator's, so the drawn Moon stays over
the equator and an angle on screen is a longitude. PL-14 looked down from 57 N, so its screen plane was tilted
33.0 degrees from the equator: the drawn Moon reached 33 degrees of latitude (the Moon's real limit is about
28.7), and at the coast marker's screen angle the Moon was over a meridian 43.1 degrees from the marker's, so
the pulse came with the Moon nowhere near overhead. Both figures are the maker's own measure
(`rev_v10_plates.ring_tilt_deg` and `moon_sub_point`) and agree with the reviewer's. PL-14 is retired: no clip
uses it.

The new plate, PL-17, is pole-on and is not the plate of shots 43 and 57:

| | PL-6b (43, 57) | PL-16 (36) | PL-17 (45, 46) |
| --- | --- | --- | --- |
| Distance | 3.1 R | 6.0 R | 10.0 R |
| Rim of the visible cap | about 19 N | about 10 N | about 6 N |
| Turn | 0 E at 6 o'clock | 100 W at 3 o'clock | Europe on the left, North America at the top |
| Light | Sun at 6 o'clock | Sun at 3 o'clock | Sun at 10 o'clock, night at the lower right |

Why this view for these words: shot 45 says "a coast would meet one only as the Moon moves round the sky". From
10 R the rim of the disc is almost the equator, which is the plane the ring is drawn in, and the globe is
turned so that a real, sunlit coast (the head of the Gulf of Saint-Malo, 48.65 N 1.6 W; no place is named on
screen and no tide figure for a place is given) lies exactly under the marker's old screen direction, 184.59
degrees. The Moon's angles, the cues and the pulse times against the narration are therefore the accepted
shot's own. The marker sits at plate pixel (1223, 1136), 0.71 of the disc's radius from its centre.

Measured on the specs and the plate camera (not on a viewing):

- ring tilt from the equator's plane: 0.0001 degrees, so the drawn Moon stays within 0.01 degrees of the equator;
- near-tip pulse at 4.38 s (frame 105): the Moon is over 1.57 W, 0.03 degrees from the coast's meridian;
- far-tip pulse at 8.32 s (frame 199): the Moon is over 178.5 E, 0.1 degrees from the meridian opposite the coast;
- the marker is within 3 plate pixels of the recorded coast's projection.

A reduced-size proof (960 x 540) was rendered and looked at before the 4K plate. The plate's sky is exactly
black on all four edges and its disc has PL-6's centre and radius (984.35 px at 4K).

| Shot | File | Frames | sha256 | View | Until retested |
| --- | --- | --- | --- | --- | --- |
| 45 | `composite-master-v10-r2/shot-45.mov` | 267 | `5ec5b5dba02e3596c24094408b7a336d1c96c0b1efa16526908da1124856c875` | PL-17 | the V9 clip `composite-packageE-r2/shot-45.mov` stands |
| 46 | `composite-master-v10-r2/shot-46.mov` | 115 | `e5958175ff4a0289fb5786c9d6cec4c764e5852687130accc44e21851a355669` | PL-17 | the V9 clip `composite-packageB-rev5/shot-46.mov` stands |

Maker's checks on both: frame counts against timing v7; ProRes 422 HQ, 1920 x 1080, 24 frames a second; the
lane's spec check plus the new geometry check; frame records with no differing pixel away from the overlays;
shot 46 opens on shot 45's last window (0.6 per cent of pixels differ, as in the pair they would replace).
Picture-level steps at the cuts (same measure as section 7; neighbours 44 and 47 are the V9 master's clips):
44 to 45 is +1.8 (V9 +4.1), 45 to 46 is 0.0, 46 to 47 is -19.3 (V9 -23.5). Both clips and the plate are in the
private store, read back by hash. The first V10 builds of 45 and 46 (`27839021...`, `1d7a2829...`) are kept
there as the record of what was sent back and are not to be used.

So that it cannot come back: `rev_v10_globe.geometry_problems()` refuses a tide shot whose plate tilts the ring
past 28.7 degrees, whose marker is off its recorded coast, or whose tip pulse comes with the Moon off the
marker's meridian; the build calls it before drawing anything, and
`composite/tests/test_rev_v10_globe.py` (11 tests) holds it, including that the PL-14 build is refused.

### V10-B2: records

- Rights ledger (`production/audiovisual/earth-stops/rights/assets.json`): six rows added.
  `derived-day-8192-jun-ice-v2` is the mended map (sha256 `d3438d27...c308`, 20,822,547 bytes), derived from
  the rows `derived-day-8192-jun`, `nasa-ice-2048` and `derived-water-mask` (its inputs' hashes equal those
  rows'), with the making script and its hash, the parameters, and the plain statement that within 330 km of
  69.9 N 180 E the ice edge is interpolated and that the file is not a measured extent. `render-earth-plate-pl-06b`,
  `-pl-14`, `-pl-15`, `-pl-16` and `-pl-17` are the plates, each with its file, hash, bytes, shot file,
  renderer and its dependency on the mended map. The three source rows' `used_in` now name the new plates.
- Every new row is on hold and was left so: an open list, `commercial_use` "unverified", no region, no review
  record; the mended map's scope and review blocks are unfilled shells. No existing row's status, commercial
  use or regions changed. Run through the release gate's row check, each new row holds for exactly those reasons
  and for no fault of form (the generator is named and hash-bound, the bytes are attested by a held file).
- Said plainly: the release package checker already failed at the committed ledger on eight rows whose
  attribution is not in the description; the mended-map row carries its sibling's attribution ("Blue Marble:
  Next Generation: NASA Earth Observatory.") and so adds a ninth of the same cause. The description is not this
  lane's file. The plate rows use the film's existing credit line for rendered pictures and add none.
- Credits module (`composite/credits.py`): PL-6b, PL-14, PL-15, PL-16 and PL-17 entered with PL-6's own record
  (`sea_ice_line`), and their shot files named. Its test (`test_rules.py`) now also checks, for every plate,
  that the sea-ice line follows the day map and that a V10 plate has no cloud, light or star layer. Tests run:
  the new file, `test_pkge`, `test_rev6`, `test_pkgb`, `test_scene_spec`, `test_nasa_record`: 273 passed;
  `test_rules`: 37 passed, 2 failed, both for want of an old scratch render on this machine
  (`test_built_shots_never_show_more_than_five_lines` for shots 29 and 31), not touched by this change.

### V10-B3 to B6 and the older low findings

- V10-B3 (shot 46): the two assumption boxes are 22 px wider (right edge 582, was 560), so "assumes the water"
  has the same 33 px on its right as on its left. The comma after "follows the Moon" is **kept**: contract v6
  (es10, must show) words the lower third "assumes the water follows the Moon, ignores the Sun's tides", and
  the two boxes are that sentence. Dropping it is a contract wording decision, not the maker's.
- V10-B4 (shot 36, the push reaches the frame's top and bottom rows at its end): open. The clip is accepted
  with conditions and a rebuild would owe a new retest. The change is one number, the end zoom of the plate
  move (1.09 to 1.07) in `rev_v10_globe.make_specs`.
- V10-B5 (regular look of the smoothed ice edge, pale lobe near the old seam): open, no action asked.
- V10-B6 (shot 37, slivers where chevrons pass the teal ring): open. The clip is accepted; the cure is to fade
  the chevrons near the ring in `rev_v10_37.py`.
- M-08 (43, 46) and RV-28 (37): open, low, unchanged.

### What remains weak in the second round

- The two rebuilt clips are unreviewed; the phase and latitude figures are computed from the camera and the
  specs, and nobody has watched the pulse against the Moon in motion.
- PL-17 is the third pole-on plate of the film. It differs from the other two in distance, turn and light, but
  the ice cap is central in all three, and a viewer may read 43, 45 and 46 as one view pushed back. The cut 44
  to 45 comes from a diagram, not from another globe.
- At the far tip's pulse the Moon is drawn on the right, off the globe's night side; the marker that pulses is
  on the lit side. Not watched in motion.
- The Sun's direction on PL-17 (10 o'clock) differs from PL-6b's (6 o'clock) inside one tide block. The Sun
  marker of shot 46 is the accepted shot's schematic sign at the frame's corner and was not moved.
