# Shot plan v4, amendment 8: shot 34 shows a NASA satellite composite in place of plate PL-11 (root, 18 December 2026)

Status: PROPOSED by root, 18 December 2026. Adopted when contract v4 is frozen and the finished shot has been reviewed
by the independent reviewer. Plan v4 (`direction-manifest-v4.md`) and amendments 1 to 7 are otherwise unchanged. No
picture is accepted by this file.

## Why

The rendered regional plate PL-11 failed reference R04's cloud attributes at matched view and the route is stopped. An
independent matched-view review of NASA's 'Blue Marble 2012' western-hemisphere composite found it COMPARABLE with R04
on the five still attributes at 1920 wide and better than the stopped render on every still attribute
(`docs/media-studio/render/evidence/earth-ref-r04-composite-review-20261218.md`). Authority: the owner's approval of 18
December 2026, section I, standing rule for verified, commercially permitted photographic alternatives
(`docs/media-studio/OWNER_AMENDMENTS_20261218B.md`, summarised in `AGENTS.md`), and owner mandate J items 2 and 5 of the
same file. Movement cannot be judged on a still.

## Changes

1. **Shot 34 picture.** The shot (sentence S40, 156 frames, a still with a slow sideways drift, corner tag 'Today')
   shows the NASA composite instead of plate PL-11. PL-11 is retired from the film and kept in the record; nothing is
   deleted.
   - File `bluemarbleearth_npp_8000.jpg`, 8000 x 8000 RGB JPEG, 6,418,120 bytes, sha256
     `a2d98cb05cb99433027d24290ef4742aeff58ebb1b7b51ec3c51bdb581cdedd2`.
   - File URL: `https://assets.science.nasa.gov/content/dam/science/cds/apod/apod/2012/january/bluemarbleearth_npp_8000.jpg`
   - Source page: `https://science.nasa.gov/image-article/apod-2012-january-30-blue-marble-earth-from-suomi-npp/`
     (page sha256 `ff5f3941a5f404dbfbfb8fb89708008f045f6a4aed85ad92db45f00a0df06ace`); second NASA page
     `https://www.nasa.gov/image-article/blue-marble-2012/` (sha256
     `b9163dc5835ca174349306111c2094fd180309568bff8c072f5d3c74e335654c`).
   - What it is: a composite of Suomi NPP VIIRS satellite swaths of 4 January 2012, projected on a globe by NASA. It is
     not a single photograph, and NASA added a soft glow outside the limb.
2. **Crop and move.** Start window x 0, y 936, w 3328, h 1872 of the 8000 x 8000 source (the reviewer's matched-view
   box), resampled by Lanczos to 1920 x 1080. No rotation, no grade, no sharpening, no dither, nothing painted. The
   window moves right over the picture by 64 source pixels over the 156 frames (about 37 px at 1920), eased as the
   plan's other still drifts; it does not move down (defect D3 lies below). The alteration is crop and resampling only.
3. **Caption.** On every frame of the shot, legible at phone size, word for word: `NASA composite of Suomi NPP satellite
   data, 4 January 2012, projected as a globe — today's rotating Earth.`
4. **Tag and lower third.** The 'Today' tag and the lower third stay as planned for the shot. Nothing on screen or in
   the narration presents the picture as a stopped Earth.
5. **Credit.** Description credit, institutional form: `NASA Earth Observatory image, using Suomi NPP VIIRS data,
   4 January 2012.` plus the film's standing non-endorsement line. The caption and the credit name NASA only: the
   initials of the satellite's second operating agency stay out of both while the script clearance's
   identification-clause question is open (the package checker refuses them, fail closed).
   NASA's page prints a longer credit line that also names an individual; that name is not written here. The exact
   required wording is settled when the published-conditions record for this image is on file.
6. **Reference R04 after this amendment.** The still attributes (global cloud patterns, planetary staging, separate
   layers, consistent cloud morphology, restrained optical depth) are judged on shot 34 at matched view; movement is
   judged on MV-3 (shots 59, 61, 64) as before; plate PL-1 (shot 31) as before. The row's final record needs the
   finished shot 34 reviewed as cut and encoded and movement judged on MV-3. The row's threshold and procedure are
   unchanged (contract v4 changes only the production prompt's exception).
7. **Defects carried into the finished-shot review** (from the matched-view review): D1 (stretched, streaked cloud in the
   outer limb band) and D2 (wide dim glow outside the limb) are Medium at 1920; D3 to D8 are Low. The master is
   1920 x 1080. The review found the limb streaks would be High at a native 3840 window, so this shot is not to be
   delivered from a native 3840 window.

## Open before adoption

- Contract v4 freeze (root, after an independent read).
- The published-conditions record for the image (requested from Codex, PR 136 comment of 09:34Z). Until it is on file the
  rights row `nasa-bm2012-west-8000` is HOLD with `commercial_use` unverified and no region listed.
- The finished-shot review, and movement judged on MV-3.

## Not changed

The narration, the timing, the cue words, shots 31, 59, 61 and 64, the contract's threshold for a reference row.
