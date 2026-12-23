# Earth flagship, V10 globe clips: independent retest

23 December 2026. The reviewer made none of these clips and looked at the frames before reading the maker's note.
A clip verdict is not acceptance of the film.

**Not tested:** motion at normal speed, sound, and the clips inside an assembled V10 master.

## Verdicts

| Shot | Verdict | Reason or condition |
| --- | --- | --- |
| 36 | **ACCEPT WITH CONDITIONS** | V10-B2 (records) |
| 37 | **ACCEPT AS CLIP** | |
| 42 | **ACCEPT WITH CONDITIONS** | V10-B2 (records) |
| 43 | **ACCEPT WITH CONDITIONS** | V10-B2 (records) |
| 45 | **SEND BACK** | V10-B1: the Moon's ring no longer fits the view |
| 46 | **SEND BACK** | V10-B1; it is joined to 45 and must change with it |
| 57 | **ACCEPT WITH CONDITIONS** | V10-B2 (records) |

Until 45 and 46 are re-made, their V9 clips stand. Their tide geometry is right, but they keep the old ice edge. The
pole-on PL-6 camera would then serve four shots (43, 45, 46, 57).

## What was checked

- **Files.** For all seven, sha256, bytes, manifest hash and frame-record hash match `fix-clips-b.json`. All are ProRes
  422 HQ, 1920 x 1080, 24 fps, BT.709. The frame counts (159, 191, 146, 211, 267, 115, 82) match timing v7.
- **Frames.** Every 12th frame of each clip at 960 wide; one late frame of each at full size, with crops where detail
  mattered; the cue changes in 37, 42, 45 and 46; six consecutive frames of the 37 inset.
- **Every frame, by measurement only.** Frame-to-frame change on small greyscale copies. The largest change is 0.71 of
  255 or less in 36, 42, 43, 45 and 57. In 46 it is 4.9 at frames 28 to 31, which is the intended push-in.
  Shot 37 was measured in its inset only.
- **Joins.** Compared with frames of the V9 master.

## 1. Earlier findings

| Finding | State | Evidence |
| --- | --- | --- |
| V8-05, shot 37 flow | **FIXED** on frames | See the inset table below. In six consecutive frames the chevrons move evenly and fade at both ends; none pops or wraps. |
| V8-08, ice edge | **FIXED** in all six | The steps between Greenland and Svalbard are gone. In that crop of shot 43, edges within 5 degrees of an axis fall from 0.218 to 0.126 (random is about 0.11). |
| V8-08, seam | **FIXED** in all six | On the map, rows with a break of over 40 levels at 180 degrees fall from 41 to 7. The straight cut at 69 to 70.5 N is gone. The seven left are short breaks near 73 and 75 N; none was noticed in the clips. |
| N9-3, shot 36 | **FIXED** | It is still one view for 6.6 s, but no other shot uses it, and it now pushes in by 9 per cent. |
| E15, one Arctic view | **FIXED as submitted; OPEN if V9's 45 and 46 are used** | No view serves more than two shots. The cure in 45 and 46 causes V10-B1. |
| V8-01, shot 36 dark swap | **FIXED**, holds | Largest frame change 0.34. |
| M-08, shots 43 and 46 | **OPEN**, low | The "far side" leader still crosses the bulge. The last disclosure line still runs to the water outline. |
| RV-28, shot 37 | **OPEN**, low | "not to scale" and "electric currents" still stack as one block. |
| V9-05, timing version | **FIXED** for these seven | All seven manifests name timing v7. |

The maker's axis-share figure for the map (0.470 to 0.100) was **not reproduced**. My own map-space test could not tell
the two maps apart, because longitude is stretched near the pole. The FIXED state rests on the crops and the picture-space
figure above.

**Shot 37 inset, largest change divided by the median**

| Frames | Whole inset, V9 | Whole inset, V10 | Worst 12 px block, V9 | Worst 12 px block, V10 |
| --- | --- | --- | --- | --- |
| 36 to 66 | 1.39 | 1.02 | 1.71 | 1.04 |
| 100 to 140 | 1.44 | 1.02 | 1.83 | 1.06 |
| 160 to 189 | 1.41 | 1.02 | 1.78 | 1.04 |

## 2. Contract and science

| Shot | Reading |
| --- | --- |
| 36 | Pole-on, as es09 requires. Title, question, "spin: none" dial and case tag are present. There is no cloud layer, so no cloud caption is owed. No field lines. |
| 37 | "Today" tag. Flow, then currents, then field, in the narration's order; flow and currents are still on screen when the field is named. No field lines. |
| 42 | "Not answered: a core with no spin" and the case tag are present. es09 asks for a pole-on view in shot 36 only, so North America is allowed. |
| 43 | Pole-on. Near side, far side, Moon marker, "not to scale" and "exaggerated" are present. The bulge axis points at the Moon (no lag). |
| 45 | All es10 labels are present. The marker is on a real coast, at the head of the Bay of Fundy, and no place is named. The Moon circles the right way. **The ring geometry fails: V10-B1.** |
| 46 | The assumption text and the struck-out Sun are present. **Same geometry fault.** |
| 57 | Pole-on, as es13 requires. The bulge trails the Moon by 24 degrees, and the spin arrow turns west to east. "exaggerated" and "direction only" are present. |

- No clip presents the stopped Earth as an observation. The six Case 3 clips say "rendered from satellite data, not a live
  view or a photograph".
- The geography is not mirrored in any view.
- No label states more than the narration does.

### The Moon's ring on the oblique view (shots 45 and 46)

The ring and the bulges are drawn flat to the screen. That is right when looking down on the pole. PL-14 looks down on
57 N, 32 W, so the same ring now means something else:

- **The Moon's path is wrong.** It reaches about 32 degrees north and south of the equator. The real limit is about
  28.7 degrees. On screen the Moon passes over the Arctic side, and a water bulge sits above the ice cap (frame 240).
- **The meeting is wrong.** The coast marker pulses as a bulge tip "passes" it, with the Moon at 184.6 degrees on screen.
  The Moon is then over about 108 W, and the marker is at 64.5 W: about 43 degrees of longitude apart, or roughly three
  days of the Moon's circuit. In the V9 pole-on view the two lined up.

The 13.7-day interval is still right, and "schematic" is on screen whenever the ring is. But this moment is what the
narration describes ("a coast would meet one only as the Moon moves round the sky"), so the label does not excuse it.
The V9 direction note also says these shots need a pole-on view, because the bulge is drawn round the pole.

### Interpolated ice

No contract row found asks for an on-screen note, and "sea ice added from a separate composite" stays true. Within 330 km
of the seam the edge is interpolated, not data. That belongs in the rights ledger and the disclosure notes (V10-B2).

## 3. Picture quality

- **Banding, moire, compression:** none seen in the frames viewed. With contrast raised eight times, a hairline shows in
  the ice near the pole, 1 to 2 levels deep. It is also in V9 and cannot be seen normally.
- **Limb and atmosphere:** thin and even, with no added outline. There is no star field in these clips.
- **Text:** legible at 1080p. At 640 wide the titles and labels read well, and the grey disclosure lines are small but
  readable. In shot 37 the words read at that size, but the chevrons are tiny.
- **Margins:** text stays inside the frame margins. Shot 36's globe reaches the frame edge at its end (V10-B4).

## 4. Joins and sequence

Mean luma step (video levels, where black is 16) from the last frame before each cut to the first frame after it:

| Cut | V9 | V10 |
| --- | --- | --- |
| 33 to 34 | +52.9 | +52.9 (unchanged) |
| 34 to 35 | -56.2 | -56.2 (unchanged) |
| 35 to 36 | -1.3 | -4.3 |
| 36 to 37 | +15.8 | +17.4 |
| 37 to 38 | -23.5 | -23.4 |
| 41 to 42 | -0.9 | -1.6 |
| 42 to 43 | -2.1 | -1.4 |
| 43 to 44 | -16.4 | -16.3 |
| 44 to 45 | +2.0 | +3.1 |
| 45 to 46 | 0.0 | 0.0 |
| 46 to 47 | -19.1 | -21.1 |
| 56 to 57 | -6.5 | -6.5 |
| 57 to 58 | -18.3 | -18.3 |

- **Colour:** no V10 join moves mean colour by more than about 1.3 levels from its V9 value.
- **Around shot 34: OPEN.** Row R-E8 binds shot 34's picture. The clips that would have to change are shot 33 (a brighter
  ending) and shot 35 (a brighter opening). None of the seven clips here can cure it.
- **45 to 46:** a true match. 0.46 per cent of pixels differ by more than 8 levels.
- **Sequence:** it reads as motivated in 36 (new chapter, pole-on), 43 (tides, pole-on) and 57 (a return to 43). Shot 42's
  North America is the least motivated view: the narration gives no reason for it, but it misleads no one. The cut from 42
  to 43 joins two globes of similar size and position and needs watching at speed.

## 5. New findings

| ID | Severity | Where | Finding | Fix |
| --- | --- | --- | --- | --- |
| V10-B1 | **medium** | 45, about frame 38 to the end; 46, all | The flat Moon ring and bulges no longer fit the tilted globe (section 2). X-EF-H1. A regression from V9. | Use a pole-on camera that differs from PL-6b and PL-16 in distance, turn and light, with the mended ice. Put the marker on a real coast at the 184.6 degree screen angle, so the Moon and the coast share a longitude. Rebuild 45 and 46 together. |
| V10-B2 | **medium**, records | 36, 42, 43, 57 (and 45, 46) | The mended ice map (`d3438d27...`) and the four plates are not in `rights/assets.json`. The ledger still says the ice source is used in "PL-6 only". The new plate ids are not in `credits.py`. R-E1 allows no gap. | Add a derived row for the map, including the interpolated seam. Record the plates and update "used in". Enter the plate ids in the credits module. |
| V10-B3 | low | 46, frame 12 to the end | "assumes the water" touches the right border of its box, and "follows the Moon," ends on a stray comma. Also in V9. | Widen the box and drop the comma in the rebuild. |
| V10-B4 | low | 36, last frames | After the 9 per cent push, the limb glow reaches the top and bottom rows of the frame. | Limit the push to about 7 per cent if the shot is rebuilt. |
| V10-B5 | low | 36, 42, 43 | The smoothed ice edge has a regular, wavy look. A small pale lobe sits on the Siberian coast near the old seam. | None needed at this size. |
| V10-B6 | low | 37, from about frame 81 | Where chevrons pass the teal ring, small white slivers show beside it. | Fade chevrons near the ring if the shot is rebuilt. |

**Sources.** The mended map's three recorded inputs (the 2002 ice composite, the June day map and the water mask) are all
in the rights ledger already, with commercial use and the six regions recorded. The plate record names no other image source.
What is missing is the record of the derived files, not a source. This is not a rights clearance.

## Conditions before a V10 master

1. Re-make 45 and 46 (V10-B1) and retest them, or use their V9 clips and keep E15 and V8-08 open for those two shots.
2. Close V10-B2 before 36, 42, 43 or 57 enters a master.
3. Watch the assembled passage from shot 33 to shot 47 at normal speed.
