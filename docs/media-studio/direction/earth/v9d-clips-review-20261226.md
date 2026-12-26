# Earth: independent review of the rebuilt clips for shots 52, 60, 62 to 65 and end sequence v13 (26 December 2026)

Reviewer: an independent AI model (Claude Sonnet 5.6), not a person. It made none of these clips.

Nothing was watched in real time and nothing was heard. The verdicts rest on decoded frames (contact sheets, full-size stills, 390 px wide frames, strips of consecutive frames at reveals, frames either side of the joins), frame-to-frame and old-against-new difference measurements, and stream hashes. The maker's `PROOF.md` and scripts for these clips were not opened.

Compared against: the clips named in `edl-v23-master.json`, `contract-v19.json`, the v7.6 English captions and the lane D rows of `v9-fix-list-20261226.md`. New clips are in `production/audiovisual/earth-stops/media/composite-master-v24d/`. All six match the old clips in size (1920x1080), rate (24 fps) and frame count.

## Clips

| Shot | New clip | sha256 | Verdict | Reason |
|---|---|---|---|---|
| 52 | shot-52-finished.mp4 | d13556fa58d2cd99432374c419e55a669a50d04faa3380a65fd6092c5ba32b3b | SEND BACK | The spin ring is a circle in the plane of the screen around a globe seen equator-on with north up. It shows Earth turning about the line of sight, like a wheel facing the viewer, not about its own axis. This is wrong against R-B1 (west to east) and against the film's own left-to-right equator arrow on shot 51, immediately before. The rest is sound: the inset builds with the words, moves smoothly and names no way of stopping Earth. |
| 52 | shot-52-finished.mp4 | d65f6957e11b635fd2b054de12be03b66ba11dcbf4ebdec2b94d8da7c1c79aad | ACCEPT AS CLIP | Rebuilt bytes. The spin arrow is now a flat arc round the axis, near side left to right (west to east), on the small globe and on the copy that travels to "outside Earth", matching the arrow on shot 51. Reveals fade in and the arrow moves without a jump, in step with the captions. It reads at 390 px. Text, big globe and both joins are unchanged. Minor, not a fault of the fix: the lower sentence still sits near the bottom edge with tighter line spacing. |
| 60 | shot-60-finished.mp4 | 3a06d9a3cfcb5d78f139b12a27c680c021eedd0381c5429ed45c5c976946fbfe | ACCEPT AS CLIP | The source line is larger and clear, word for word. The new "2020" arrow points at the 2020 mark (a 1 to 2 px line on the axis, true scale kept) and covers no text. At 390 px the label and arrow read, but the mark itself is still barely visible. That limit follows from true scale (the value is -0.005 ms). |
| 62 | shot-62-finished.mp4 | 4e1b631a691b30513ce8467012e90e568271b96ee83f6fb2cb4ec86be69edcda | ACCEPT AS CLIP | The keys "tides", "spin" and "brake" read at 390 px, and the arrow senses are right for a north-pole view. Minor: "brake" appears at full strength in one frame (frame 50), about three frames before its arrow starts to draw. |
| 63 | shot-63-finished.mp4 | 7283f73a91235159f79c4de6b5643fc251f00ab7050fe12d53aa92689dabc886 | ACCEPT AS CLIP | Each value is at full strength from its first frame and sits on its own row. "a little under 2" is now on the first row, by the end of its bar. No new words, no other change seen. Both values appear in a single frame, which is what "readable from its first frame" asks for. |
| 64 | shot-64-finished.mp4 | ea9f3059d01d8ddb756e9b1ffd70986f6d2483f57117873705c4a3d1a9042fbd | ACCEPT AS CLIP | The inset shows a day matching a month: the same point on a still-turning Earth faces the orbiting Moon, both anticlockwise. It states no more than the words on screen and in the narration. It is gone by frame 189, and the final picture is today's turning Earth with "not at a standstill". Note: the inset does not itself say "when braking ends", and it sits under the "Today" tag. The sentence beside it carries that. |
| 65 | shot-65-finished.mp4 | 225c2c1e301ef1f3855b7ee6d32678227156fe6f08f5fce44bb2ff5b5db92fab | ACCEPT AS CLIP | The tiled discs are replaced by one dim turning globe. Credit wording, order, size and placement are unchanged, and the ground behind the text is darker than before, so it is as easy to read or easier. The join from shot 64 continues the same globe with no jump. |

## Rulings asked for

- **New on-screen words.** Shot 52: "schematic", "spin", "outside Earth" and a "?". Shot 60: "2020". Shot 62: "tides", "spin", "brake". Shot 64: "schematic, not to scale". Shots 63 and 65: none. None adds a figure or a claim.
- **Insets and schematics.** Shot 52's inset says nothing the narration does not, and draws no asteroid, weapon, machine or named way of stopping Earth. Its fault is the sense of rotation. Shot 64's inset draws the end of braking as the words describe it. It is a flat diagram, not a map or surface picture, its Earth is not stopped, and it is not the final picture, so it is not a picture the contract forbids.
- **Credit lines.** Unchanged and not harder to read.

## Smallest correction for shot 52

Draw the spin arrow, on the small globe and on the copy that travels to "outside Earth", as a flattened arc round the globe's axis with its near side moving left to right, in the same manner as the equator arrow on shot 51. No new word; timing, text and the rest of the inset stay.

Optional while the shot is open: the lower sentence ("This film does not claim any way to make it happen") now sits near the bottom edge with tighter line spacing than the text above, where a player's captions or controls can cover it.

## Shot 52, rebuilt after the send-back

The row with sha256 ending `c79aad` judges the new bytes and is the current verdict. The earlier row and the correction above apply only to the bytes ending `a32b3b`, which the rebuild replaced. The same frame checks were repeated (contact sheet, reveal and travel strips, full-size stills, 390 px, joins with shots 51 and 53, difference against the clip in use). The new-word ruling and the inset ruling stand, without the rotation fault. While checking how this file is read, a search for its name showed the first line of one maker's script (it says what the script rebuilds); the script was not opened.

## End sequence v13

sha256 `f46ea3d35eefbc265ed46bce24856aa042d66349805fd55388b9c21ccb019713`, compared with v12 (`a9dbcc5781f6045ecbeaaa6b1187dbb9198245bc9e682fedad7060bcd7a43cd6`).

Verdict: ACCEPT AS CLIP

- Only the held card differs visibly: frames 0 to 47 (the tiled discs are now the single dim globe). Frames 48 to 455 match v12 at 59 dB luma PSNR or better, which is encoder-level difference.
- The sound is identical: the audio stream hash and the decoded audio hash match v12.
- The held picture matches frame 179 of the new shot 65 named above. If shot 65 changes, this has to be rebuilt.
- As before, the card is a still, so the globe that turns through shot 65 stops for the two seconds of the hold.

## Seen on these cards, not caused by the rebuild

- In the credits typeface a zero looks like a capital O, so the photograph number reads like "ISSO71-E-67117". v12 and the old shot 65 look the same.

## What was not judged

- Nothing was watched in real time or heard. Pacing, reading time under playback, and the fit of the reveals to the spoken words were judged only from frame numbers and caption times.
- Not every frame was looked at by eye.
- No master built with these clips was seen, so the watermark, the trim before the end sequence, the sound mix and player captions over the picture were not checked.
- The 390 px check is a downscale, not a phone.
- The figures were not re-verified against their sources. Rights and clearance were not judged.
- Shots other than these six were looked at only at their joins with them.

## Record check

End sequence v13 against the v12 record, by the same reviewer (an independent AI model, not a person or a lawyer). This is a check of records and hashes, **not a legal clearance**. Licences, territories and Content ID were not judged.

- Video `end-sequence-v13/earth-end-sequence-v13.mp4`, sha256 `f46ea3d35eefbc265ed46bce24856aa042d66349805fd55388b9c21ccb019713`: matches the record's output entry.
- Record `end-sequence-v13/earth-end-sequence-v13.json`, sha256 `4a672052e4ddab93c3a6e45bc67d93c2c310bef4b5cfbb5ffca412852787ddc4`.
- All 15 listed sources, and the v8 video named as the audio source, hash as listed.
- 456 frames (counted by decoding), 48 kHz stereo sound.
- Decoded audio md5 `5aa57be1b311714cc40264616a3f9571`: equal to v12's and to the record's `decoded_md5`.

What differs from the v12 record:

- `built_utc`, `findings` and `output` (file name, sha256, bytes; still 456 frames and 19.0 s).
- Two sources: the held frame now comes from shot 65 of `composite-master-v24d` (was `v23d`), and the driver script is `end_v13.py` (was `end_v12.py`, both Earnalism's own).
- Nothing else. Audio, steps, watermark settings, next-film entry and the other 13 sources are identical.

Third-party inputs:

- The record lists none that v12's record did not.
- One thing to carry into the rights row. The new held globe is drawn by shot 65 itself from `derived-day-3840-diagrams-v20b`, `derived-cloud-cover-2048-diagrams-v20` and `derived-water-mask` (made from NASA maps). Each has its own row in `rights/assets.json` (commercial use "yes", the six regions; the first two still have no registered review record). The `sound-synth-end-buttons-v12` row does not name them as dependencies, so a v13 row should. They are NASA-derived like the rest of the film's maps, not a new outside source.
- Shot 65's manifest also lists a night-lights map, two Inter fonts and an MV-3 frame archive. Going by the code (opened after judging), the held frame draws only the star field, the globe without night lights and the credits. These serve other frames of shot 65 or are loaded and not drawn. The end-sequence row does not need them on that account.
- The open items on the v12 row carry over: no registered review record for the row, and no Content ID or originality check.
