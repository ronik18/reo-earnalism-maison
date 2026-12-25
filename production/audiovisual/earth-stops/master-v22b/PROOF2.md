# V22 second pass, lane b: stage 1 (proof stills only)

Maker's state. Nothing here accepts a clip. No full clip is rendered; `media/composite-master-v22b/` does not exist yet.

Stills (1920x1080): `${EAV_SCRATCH}/p2b/stills/shot-NN-fNNNN.png` (scratch: a reboot loses them).
390 px copies of the text-heavy ones: `.../stills/phone390/`, same names. Below, "f 0 45" means files `-f0000`, `-f0045`.

All drawn globes now use one look (`look.py`): the film's day map and cloud cover, soft terminator, black star field,
shaded Sun and Moon. Narration, sound, frame counts and figures are unchanged. Shortened labels keep figure, direction,
qualification and case tag (contract v17, note on label text). Word times are the narration's frame inside the shot.

| Shot | Findings | Change | Stills (frames) | Not fixed, and why |
|---|---|---|---|---|
| 21 | P22 | Earth 540 px (half the height), fill light, shaded Sun | 0 65 131 197 262 | |
| 22 | P08, M6, M1 | Earth 540 px, ring enlarged; orbit inset leaves before the last labels; `just under 1° a day` on "one" (228); `against fixed stars` on "against" (266; was 249, 1.2 s early); `eastward` on its word; left column | 0 151 220 245 270 301 | `eastward` not brought 1 s earlier (said at 243). `sped up, not to scale` stays while the sweep runs. `fixed stars` over the ring stands before "fixed" is said, as before |
| 23 | P19, P26, P31 | Inset globe shaded; first 8 frames fade up | 0 40 74 | M4: 17-word view caption in 3.1 s. Even cut to its figures plus `today's clouds, for place only` (fixed) it is about 11 words and needs 4 s, so it is left as it is. P31: no tighter crop (R02/R03 framing) |
| 24 | H4, L14, P19 | Caption pitch 48 px (1.6 x cap); inset globe shaded; photograph and words untouched | 0 44 87 | H4: the fixed 15-word caption alone needs about 5.5 s in 3.7 s. Inset header kept: it is the only mark that the inset is the stopped Earth |
| 25 | P22 | Earth 544 px, lit | 0 38 76 114 151 | |
| 28 | P08 | Earth and ring enlarged, shaded Sun and NASA-data Moon; `about 27 days` beside the ring; `the Moon` named while the marker passes the left (frames 41 to 63) | 0 45 66 99 132 | |
| 30 | none for this lane | Unchanged | | |
| 32 | P21, L12 | Earth 540 px, Moon to scale; `using the Moon` on "Moon" (105); `a sense of scale only` is now `for scale only` on "scale" (136) | 0 41 83 124 165 | |
| 33 | P10, P18 | Brighter globe; last 8 frames fade down | 0 117 225 233 | |
| 34 | H7, L14, P10 | Caption lower left, apart from the inset, 48 px pitch; inset pitch opened; last statement `year-long day: not that picture` on "day" (118). Picture and caption unchanged | 0 92 126 155 | `year` is said at 140, so it leads by 0.9 s; on 140 the line would show for 0.7 s. About 21 words in 6.5 s: still slightly over time (caption fixed). The first statement stays on from the cut, as the shot plan sets it |
| 35 | P10, M9, es08 | The film's Earth under the bands with `schematic, band positions are not real`; `change the rotation,` on "rotation" (143), `pattern changes` on "changes" (172); first 8 frames fade up | 0 8 100 150 207; fallback `stills/plain/shot-35-f0207.png` (`--plain`) | es08 still needs an independent reviewer to record whether the bands read as real wind positions; "yes" means render `--plain` |
| 41 | P30, M1 | Limb darkening and relief; note 44 to 52 px | 0 73 221 294 | |
| 55 | P14, P26, P29 | Shot-14 cut-away artwork, shaded shot-18 dial; fade up | 0 60 120 180 215 | |
| 56 | M5, P19, P26, P29 | Inset and `at some longitudes...` from frame 0 (not narrated); `rises in the western half...` from "rise" (70); globe and dials shaded; fade up | 0 39 76 92 158 | With the repeated view caption the shot still carries about 33 words in 6.6 s. P31: no tighter crop |
| 58 | P23, L9 | Dim Earth behind; card is now `Not a forecast` from "None" (5) | 0 8 43 | "forecast" is said at 32, so the card leads it by 1.1 s (the current cut leads it too); on 32 it would show for 0.5 s |
| 60 | P24, M8 | Larger, brighter globe; `zoomed: excess only` / `whole day: 86,400 s`; `slightly shorter` on "slightly" (268) | 0 76 215 270 305 | Globe is 44 % of the height (the chart needs the rest). About 36 words in 12.75 s: at the limit |
| 62 | P25, M1 | Earth 584 px, lit; NASA-data Moon | 0 70 105 139 | |
| 63 | P24, L13 | Dim Earth behind the chart; grey labels raised (about 6.7:1) | 0 59 119 178 237 | |
| 65 | H1, P32 | Two pages in the same 192 frames, left-aligned groups, cap 45.5 px, every credit word for word; globes behind brighter | 0 14 60 112 150 179 | Reading time: accepted exception (section DC). Carry all credits in the description |
| End | H1, L1, P33 | Hold takes page B; `Coming next` 60 px; dissolve into the logo video 24 frames (was 12); logo video, 456 frames and sound unchanged | `end-f0000/0120/0180/0191.png` | Logo video's small taglines: accepted exception (section DC) |

Layout check: the only complaints left are drawings (rings, stars, arrows) of the enlarged globes past the text-safe box
on 22, 28, 60 and 62. No text is outside it.

## End sequence: pins it needs (not edited here)

New file `media/diagram-master-v22b/earth-end-sequence-v11.mp4` with its `.json` (built by `end_v11.py`; it keeps the
end-sequence naming, not `shot-NN`). It needs:

- `master-v22/inputs/build-inputs.json`: `end_sequence` and `end_sequence_record` (now the v10 pair in
  `media/diagram-master-v21c/`);
- `master-v22/run_master.py`: `SHOT65` set to the new `shot-65-finished.mp4` sha256.

## Stage 2 commands (one shot per process; run from `master-v22b/`)

Render into `media/composite-master-v22b/`, because `media/diagram-master-v22b/` already holds the clips the current cut
pins for shots 33, 35, 41, 60 and 63 and must not be overwritten.

- `diag2.py N --out ../media/composite-master-v22b` for N = 21 22 25 28 32 33 60 62 63
- `s35.py`, `s41.py`, `s55.py`, `s58.py` with `--out ../media/composite-master-v22b`
- `s2356.py 23 --out`, `s2356.py 56 --out`
- `s24.py --out ../media/composite-master-v22b` (remove its `frames/` after checking)
- `s34.py --out ../media/composite-master-v22b --frames-dir <scratch>` (lossless frames; remove after checking)
- `s65.py --out ../media/diagram-master-v22b`, then `end_v11.py --out ../media/diagram-master-v22b` (no shot-65 or
  end file there yet)

## After proof review b (25 December)

- 23 and 56: view caption is `view from 400 km above 5° N, held still`, at full strength from frame 0. Render: `base2356.py N ../media/composite-master-v22b/base2356`, then `s2356.py N --out`.
- 28: `the Moon` stands beside the marker, outside the ring, frames 41 to 89; `about 27 days` from frame 90.
- 32: `for scale only` from frame 113.
- 34: last statement from frame 92. The caption cannot go lower (the limb glow reaches it from baseline 482), so the inset is tightened and ends 42 px above it.
- 35: featureless globe (render with `--plain`); amber lines from frames 126 and 162.
- Accepted shots and the end sequence (`earth-end-sequence-v11`) are rendered in `media/composite-master-v22b/`.
