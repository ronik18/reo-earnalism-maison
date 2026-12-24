# Earth: independent review of shots 23 and 56, end sequence v7 and captions v7.6 (24 December 2026)

Reviewer: an independent Claude Sonnet 5.6 session that made none of this and fixed nothing. No paid or metered call.
Judged from decoded frames, scripted measurements and spectrograms under contract v11. Nothing was watched at normal
speed and nobody listened. No V16 master exists.

## Verdicts

| Item | sha256 | Verdict |
|---|---|---|
| 23 | a7c41c02c55a138d6b47d7da808fd96ab3f671689d2fb71ac6b86d6cc11d477d | ACCEPT AS CLIP |
| 56 | eb768d9e1be54f88f056ad182a8ac5479f26dafaea6f4a4ddbc8490d3b5ff67a | ACCEPT AS CLIP |
| End sequence v7 | 37d85d822dcf659a2bc083330c11f7966925897b2fb1748e9962e831e552cfcf | ACCEPT AS CLIP |
| Coming-next clip (sent back before for E2 only) | 8db3f8ef6d1424af00379fbb5080e48d68ef5b6668a3ade636c1a929452f0d8b | ACCEPT AS CLIP |

R-ref-R02 on the finished clips: **COMPARABLE**, with sunrise and layering only narrowly. Captions v7.6: the text is
identical and every re-timed cue start is within 200 ms. No open high defect found in these items.

## Shots 23 (3:25.4) and 56 (7:50.8)

- **Source:** plate sha 7396ab87…2fd22 as stated. My own rebuild of each window from it matches the clip outside the
  overlays (PSNR 58–59 dB; 99.99th percentile difference 1 level of 255; every sixth frame).
- **Motion, every frame:** no popping, flicker or drift. The Sun pans smoothly (23) or holds (56). "west" stays within
  1.4 px of it across, the arrow within 0.5 px. The arrow arrives on the same frames as before (36 and 61). No hairline
  at the frame edges. On the limb rows no pixel steps and reverses by more than 4 levels, in the clip or the encode.
- **Layout moves:** no overlap on any frame. "west" clears the viewpoint caption by 33 px at 1920. The caption reads as a
  separate line from "today's clouds, for place only". The emblem box (1760,48) holds no text.
- **Text and science:** words as before; a Sun rising in the west, seen from a view looking west, is what the arrow and
  label show. Readable at 1920, 480 and 390 px; the two grey and white caption lines are very small at 390, as before.
- **Low, shot 56 (L1), 7:53–7:57:** the two wrapped statements are now about 6 px closer. The gap between them is only
  about 10 px more than their own line pitch (about 2 px extra at 390), so the leaders carry the separation. I could read
  them as two statements at all three sizes. Not a reason to send back.

### R-ref-R02 (private reference sha256 70c84755…083ed), attribute by attribute

| Attribute | Verdict | Basis |
|---|---|---|
| 1 realistic sunrise | COMPARABLE, narrowly | small Sun in the limb with a soft cream and amber bloom; no deep red as in the reference |
| 2 atmospheric layering | COMPARABLE, narrowly | brown-amber, orange hairline, cream-white, blue, black; no striations; warm part only 16–19 px at 1920 |
| 3 light scattering | COMPARABLE | brightest round the Sun, blue above, warm below, dark night side |
| 4 limb thickness | COMPARABLE | about 90 px of visible band at 1920, roughly 60 km through the clips' lens; thinner in the frame than the reference, which has a longer lens |
| 5 sunrise edge-on at the limb | COMPARABLE | Sun cut by the limb on every frame |
| 6 light direction agrees with the view | COMPARABLE | backlit night ground, glow centred on the Sun |
| 7 limb scale agrees with the view | COMPARABLE | the traced limb curves like a 16–19° vertical field (by the edge traced); the plan's 20° is 18–19° after the crop; 10° fits worse |
| 8 finished shots as cut and encoded | COMPARABLE | see below |
| Overall | **COMPARABLE** | none below, none unassessable |

**Attribute 8 / banding.** I judged the cut clips and my own encode of each at the master's settings (libx264, CRF 16,
medium, 4 threads, yuv420p, bt709, the assembler's scale and limiter). Clip to encode: PSNR about 49 dB. At 1x and 2x I
saw no banding, ringing or block at the limb or in the glow. At 5x to 10x gain the encode has very faint contour rings in
the dark sky round the Sun and faint mottling on the night ground that the clip lacks. Look there again on the built master.

For R-D4: the planet below the limb fills about 44% of the frame in both shots, above the one-third needed to count.

## End sequence v7

- **E1 is fixed.** The first held frame is shot 65's frame 179, the last one the film shows (mean difference 0.89 of 255,
  codec level; neighbouring card frames differ by 0.72). Background globes show 0 px shift at 8:56.1. The hold (frames
  0–47) is static.
- **Nothing else changed.** Frames 48–455 equal v6 (largest mean difference 0.0006); decoded audio is byte-identical;
  456 frames, 19.0 s. The record's sha is 0ebd44d4…7bc as stated.
- **E2 is closed on the record.** The ocean treatment now commits its act 4 opening to the previewed picture by sha
  (fe96db37…fcdc, which matches the file); the still's record says so and the rights file carries that record's sha.
  The next film is not made yet, so this is a commitment that it must keep.

## Captions v7.6 (SRT 4e5ff8d8…5cea, VTT 70421ae4…7ea1)

140 cues; text identical to v7.5 in both files; only the five stated timings differ; the builder's `--check` matches.
Onsets are mine, read from spectrogram and level of the narration-alone audio, plus the 14.9 ms mix offset that I
confirmed by cross-correlation. Plus means the caption is late. Treat each onset as good to about ±40 ms.

| Cue and edge | Caption (s) | Sound (s) | Caption minus sound |
|---|---|---|---|
| 17 start | 70.230 | "a" about 70.21 | +20 ms |
| 17 end (changed) | 75.083 | voice gone about 74.93 | stays 150 ms; clears before the 75.125 cut |
| 110 start | 426.020 | about 426.00 | +20 ms |
| 110 end (changed) | 431.260 | "supply" until about 431.30 | leaves about 40 ms early |
| 111 start (changed) | 431.300 | "at" about 431.355 | −55 ms |
| 129 start | 485.679 | about 485.72 | −45 ms |
| 129 end (changed) | 490.780 | "longer" until about 490.91 | leaves about 130 ms early |
| 130 start (changed) | 490.820 | "than" about 490.91–490.94 | −90 to −120 ms |

- **R-F1 (starts within 200 ms): met** for cues 17, 110, 111, 129 and 130. For 111 and 130 it also holds against the
  team's recogniser times (431.18 gives +120 ms; 490.64 gives +180 ms), so it does not rest on my reading.
- **Low (C1):** cue 129 now leaves while "longer" is still being said. R-F1 sets no limit on ends. I would leave it: a
  later end means a later cue 130, which would rest on my reading of "than" alone.

## What I could not judge

Motion at normal speed; anything by ear (I ran no speech recogniser); a real phone (390 px is a downscale); the
platform's re-encode; the built V16 master, including its own rate allocation, the joins and the muxed caption track;
whether v7.6 is what gets muxed; rights and clearance. The other 135 cues were not re-measured. No paid check was made.
