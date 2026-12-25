# Earth end sequence v12: independent review, 25 December 2026

Reviewer: an independent AI model (a Claude subagent) that did not make the clip, its inputs' renders or its record. Not the owner, not a lawyer.

Clip: `production/audiovisual/earth-stops/media/end-sequence-v12/earth-end-sequence-v12.mp4`
sha256: `a9dbcc5781f6045ecbeaaa6b1187dbb9198245bc9e682fedad7060bcd7a43cd6`

Verdict:

ACCEPT

The verdict is for the clip only. It is not acceptance of the film, rights clearance or permission to publish.
The maker's notes were not read.

## Checks (by decoding; compared with v11, which is present)

- **Format:** 456 frames, 19.000 s, 1920x1080, 24 fps, H.264 High, yuv420p, tv range, bt709 matrix, primaries and transfer. AAC stereo, 48 kHz. It decodes with no errors.
- **Hold (frames 0 to 47):** it is shot 65's **frame 179** (new shot 65, sha256 `01a9a27bfbff827b8b8623f80c22632c47a940e9e35e2b7f5916af0313f2e29d`), PSNR about 45 to 47 dB.
  - It is not the file's literal last frame. Frames 180 to 191 are the closing fade, and frame 191 is fully black.
  - The assembly (`master-v23/run_master.py`, `TRIM = 12`) cuts that fade, so frame 179 is the last frame the film keeps.
- **Join:** frame 179 to hold frame 0 keeps the same picture and layout.
  - There is a mean luma step of about +0.85 of 255, with larger differences only at some edges (maximum 44).
  - v11's join measured the same (+0.85, maximum 44).
  - The join was checked from the two source files, not from a built master.
- **Other frames against v11:**
  - Frames 48 to 303 (glimpse, logo video, start of Like and Subscribe) and frames 306 and 307 decode identical.
  - Frames 304, 305 and 308 to 455 (150 frames) are **not bit-identical**. The differences are confined to the button and pointer area (x 532 to 1240, y 812 to 1079).
  - PSNR is at least 60.4 dB and the largest luma difference is 37. At 8x amplification it is edge noise only, with no change of shape, position or wording. I did not establish the cause.
- **Audio:** identical to v11. Decoded md5 `5aa57be1b311714cc40264616a3f9571`, the same packet md5 and the same packet timing.
- **Text:** the held card's heading and all its credit lines are complete and match page B in the shot 65 manifest. The glimpse title, its two lines and the appeal line are complete.
  - At full size all are legible. At 390 px wide the card, glimpse and appeal text read.
  - The smallest line of the logo lockup ("A REO ENTERPRISE VENTURE") is very small at 390 px. It is the same in v11.
- **Emblem:** the clip itself carries none. The master join lays it, and off frames are recorded as 192 to 263.
  - I overlaid the emblem (112 px, at 1760,48) on 18 sampled frames. No text sits under it.
  - Across the hold, glimpse and Like and Subscribe frames, that corner holds only the globe collage, black, the dissolve, or cream with a thin frame line.
- **Logo video:** frames 192 to 263 are identical to v11. Against the approved `landscape.mp4` (sha256 `443be73b41cbcef6ae533dc16f843ba701cf9ef44240d33c6ea0e0a912cb421a`) PSNR is at least 53.9 dB, so the design is unaltered.
- **Order and timing:** 2 s hold, 6 s glimpse of the next Earth film, 3 s logo video, 8 s Like and Subscribe, as `bookends.md` requires.

## Record check

This is a record check, not a legal clearance. `rights/assets.json` was not edited.

- File sha256: `a9dbcc5781f6045ecbeaaa6b1187dbb9198245bc9e682fedad7060bcd7a43cd6` (1,996,779 bytes). It matches the record's `output` and `master-v23/inputs/build-inputs.json`.
- Record `earth-end-sequence-v12.json` sha256: `b68cae13b91cd38e8efd314aaa45600ef0e1bebd235604883fb6c0c6fd07ea50`. It matches `build-inputs.json`.
- Every source listed in the record hashes as listed. So does the v8 file the audio was copied from.
- Decoded audio md5 `5aa57be1b311714cc40264616a3f9571` equals:
  - the record's `audio.decoded_md5`;
  - the md5 noted in the v10 and v11 rows of `assets.json` for v8;
  - the md5 of the v8 file decoded here.
- **No new third-party input against the v11 row (`sound-synth-end-buttons-v11`).**
  - The only source changes from the v11 record are the hold source (new shot 65) and the added driver `end_v12.py`.
  - The held card shows the same layout as v11's, with a brighter globe collage.
  - Shot 65's new opening dissolve from shot 64 is not part of the held frame.
- `assets.json` has **no row for v12** yet.

## Not judged

- Nothing was watched in real time and nothing was listened to. Pacing, the feel of the dissolve and the sound are not judged.
- No built version 8 master was checked.
- YouTube's end-screen element placement, the glimpse's picture quality, and rights, licences and Content ID were not reviewed.
