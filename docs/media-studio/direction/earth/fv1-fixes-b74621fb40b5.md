# Earth: fixes for the full-master review of b74621fb40b5

Maker's change list, 22 December 2026. Review answered: `fv1-full-master-review-b74621fb40b5.md`. Nothing here is
accepted: the maker does not accept their own work. The master was not rebuilt, no narration, sound, timing or frozen
contract changed, and no existing clip or record was overwritten. No paid, network or generative step was used.

Clips are under `production/audiovisual/earth-stops/media/`, each with a `shot-NN.record.json` and a `.media.json` in
its folder. They are local, not uploaded, and not yet in the edit list.

| Finding (shot) | Change | New clip and sha256 |
|---|---|---|
| Near-black globe (18) | Section inset enlarged 1.55 times to be the main picture over the unlit half; caption, dial and credit moved to the right column | `composite-master-v7-fv1/shot-18.mov` `66acf72b1183c7b993273bd3f4266f56c2aa1601c49da081aa2cea5ba003fc59` |
| Near-black globe (19) | Same layout; opens on the new shot 18 (use the two together) | `composite-master-v7-fv1/shot-19.mov` `b66b53692c35634bdeaeaf7aee622971de0e2cf7e80648458ed74a5c9127ad53` |
| Unlabelled arrows (54) | "air", "sea", "core" beside the three arrows, each on its spoken word | `composite-master-v7-fv1/shot-54.mov` `4474b85433213aa0aadd22dff62ab65bdd97fcdc32cd0eef3d961f1a4a7668a8` |
| Bare globe (33) | The circulation cell is drawn from the "textbook" cue, not the later "loop" cue | `diagram-master-v7-fv1/shot-33-finished.mp4` `12c5926a1a6930da8c3854fafe89d06db1d5f9fa5945da6d7dbddde7afe38755` |
| Striped wind globe (35) | Plain disc of nine equal latitude bands, tagged schematic as before; no wind arrows | `diagram-master-v7-fv1/shot-35-finished.mp4` `f55aa87281b85fa1557699016610edb5f23062cdc147c84ac43a1ff3d1b3e2f2` |
| Bar filling while the field fades (39) | Bar fill removed; a time axis with nine unlabelled ticks and a pointer that travels to 30,000 years | `diagram-master-v7-fv1/shot-39-finished.mp4` `b7542a9206c186efa1787754fb1b87595cd141915b46a90a18443b8266732bc8` |
| Words only (41) | Plain Venus and Mercury discs, sized to each other, beside the names; "schematic" credit added | `diagram-master-v7-fv1/shot-41-finished.mp4` `b505065be4f074d774fd9a70215d183d30528720a1d2d3003d58a3c71f5397cd` |
| Card omits the derived cloud estimate (65; contract v5 es15) | One line added in the smaller credit type: "Some clouds estimated from a satellite composite (NASA Blue Marble 2002; Reto Stöckli, Robert Simmon), modified by Earnalism." Every earlier credit kept, lines re-spaced, slow push reduced from 1.025 to 1.005 to stay title-safe; dissolve and fade as before, no corner tag. "No NASA endorsement implied" was already on the card | `composite-master-v7-fv1/shot-65-finished.mp4` `5ee6810a0cfd985b5017aa0b20ee10b3ddd3102446e2c2ac5413fb9cd95bc1ed` |

Description: `release/description-youtube-v2.md` (4,995 characters in the paste block). It no longer says there is one
cloud map and carries the derived credit; to fit, the Delta T file hash is left to the evidence records and one
repeated sentence is shortened. `check_package.py` and `package-v7-prepared.json` still name v1.

## Captions: no v7.2

The subtitle track embedded in `private-master-v7.mp4` is identical to captions v7.1, and
`captions/check_captions.py --version 7` passes (worst start offset 200 ms; human review still open). Measured against
the narration's onset after the pause:

| Cue | Caption start | Onset | Difference |
|---|---|---|---|
| near 3:38.73 | 3:38.542 | 3:38.50 | +0.04 s |
| near 3:49.77 | 3:49.610 | 3:49.56 | +0.05 s |
| near 8:22.93 (regrouped in v7.1) | 8:21.160 | 8:21.07 | +0.09 s |

The late values in `master-v7/records/captions-chapters-check-v7.json` describe the v7 captions, not v7.1.

## Left as they are

- Shot 34: the struck-through lower third is required by the contract, and the R04 composite is not to be touched.
- Repeated Arctic view (shots 36, 40, 42, 43, 45, 46, 57): no change. These shots use one pole-on plate whose reviewed
  zoom window is 1.00 to 1.10. A move inside it would not read as a different view, and trials outside it (40 at 1.2,
  42 at 0.78) failed the builder's checks. Shots 43, 45, 46 and 57 differ by their ring overlays. A different view
  needs another reviewed plate.

## For the reviewer

- Shot 18: the engine's 24 px planet clearance is recorded as waived for the enlarged inset and its two labels; shot 19
  the same for its sea disc. The inset now sits over the unlit half by design. The messages are in each record.
- Shot 54: the three arrow labels are drawn by the revision driver, so the engine's text rules do not check them.
- Drivers and specs: `render/vector/rev8.py`, `render/vector/shots-v7/shot-41.json` and `shot-65.json`,
  `render/composite/rev8.py`, `rev8_card.py`, `shots-v7/fv1/`.
- Only single frames were looked at by the maker; motion, timing against sound and the joins are untested.

## Shot 19 again, after the retest (`fv1-fixes-retest-20261222.md`)

New clip `composite-master-v7-fv2/shot-19.mov`, sha256
`861a1a0e6ae4eda76a3e5b0469ca316abfe4e23b2c2bc30367a166b944353721` (279 frames). It replaces the fv1 shot 19, which is
kept. Not accepted; to be retested with its joins. Use with the new shot 18.

- N-1: the section and its poleward arrows stand on a bordered dark panel, and the arrows are drawn closer to the
  section, so nothing moves over the real Earth. The panel fades in as the held picture from shot 18 dissolves out.
- N-2: "relative to the land" is under the section; "night side lightened" stands apart from the credit again.
- N-3: the held picture is erased below y 862, which removes the left-over caption pixels. Frame 0 is otherwise as in
  the fv1 clip, on shot 18's last picture.
- New clearance waiver, in the record: the panel lies over the lit planet; it is drawn by the driver, so the engine does
  not check it. The earlier sea-disc waiver remains.
- Driver and spec: `render/composite/rev9_19.py`, `shots-v7/fv2/shot-19.json`. The maker looked at single frames only.
