# Version 8 ("v23"), lane D picture fixes: maker's note

Maker's state. Nothing here is accepted; the rows in `inputs/picture-fixes.json` are pending a reviewer who did not make
them. Narration, sound, captions, card words, cue frames and frame counts are unchanged. No paid call, GPU or new asset.

## Rendered (media/composite-master-v23d/; h264 yuv420p, bt709 limited, 1920x1080, 24 fps)

| Shot | Frames | sha256 | Change |
|---|---|---|---|
| 41 | 295 | `ff34933314e484a198ef7a62137bbbc3e62beb4dae2eb70f604b5f241e5ad490` | Note crowding the column lines (5:22-5:34) |
| 51 | 382 | `23725b2f19b7d7ec845aa179250c65bdb2e88a612ae90fdc048d9b58f9e5b32c` | M11, size only |
| 65 | 192 | `01a9a27bfbff827b8b8623f80c22632c47a940e9e35e2b7f5916af0313f2e29d` | P32, and the join from shot 64 |

- **41** (`shot41_v23d.py`): column lettering moved up 7 to 18 px, the note down 4 px, both globes up 3 px at the same
  size. Outside the globes and lettering the decoded frames match the clip in use (largest mean difference 0.003 of 255).
- **51** (`shot51_v23d.py`): "of world total energy supply" and "at 2024 rate" at 62 px (was 56). The time on screen is
  **not** longer: each phrase is still timed to its spoken word (LR-064), and the shot ends about 2 s after "at". M11's
  reading-time complaint therefore stays open in part. Frames before the two lines are identical to the clip in use;
  later frames differ by the lines and by encoder noise on the globe.
- **65** (`shot65_v23d.py`): globes behind the card brighter (collage 0.66, was 0.48; backing 0.72, was 0.74; worst text
  contrast 11.4). The 12-frame opening dissolve now leaves from shot 64 as it is drawn today. The clip in use dissolved
  from an older shot 64, so "braking ends when a day matches a lengthened month" vanished at the cut and the other
  labels changed size. The review of 43fc7d23608c does not list this.

### For the assembler

- The end sequence holds frame 179 of shot 65. Rebuild it on the new shot 65 and move `run_master.py`'s `SHOT65` pin;
  until then the assembly refuses.
- The join fault is the integration owner's to record as a lesson (not written from this lane): when a shot is redrawn,
  rebuild every clip that dissolves from it.

## Left as they are

| Shot | Finding | Why |
|---|---|---|
| 4 | three small globes | Radius is 271.5 px already. About 5 per cent more would fit before the discs crowd each other, the case tag or the case names, which would not show on a phone; their light matches shot 3 across the cut. |
| 42, 43, 45 | P16 (cloudless pole views, flat ice) | The ice is one flat fill from a recorded derived map; texture would invent surface detail. Clouds would need a new caption. Changing these three alone would also break the match with shots 44 and 46 to 48, which use the same globe. |
| 59 | L10 (two notes, 2.9 s) | Both notes are required and were seen earlier. The left note already reaches the globe's limb, so larger type would sit on the planet. |
| 27 | V22-06 ("a year") | Already in the v23c build of shot 27. |

M9 is shot 35, which another maker owns.

## Checked by the maker

Each rendered clip: frame count and stream tags against the clip in use; the builder's own title-safe, emblem-area and
overlap rules (no breach); own look at decoded frames at full size and 390 px wide. Not checked: motion at normal speed,
sound, or the assembled film.
