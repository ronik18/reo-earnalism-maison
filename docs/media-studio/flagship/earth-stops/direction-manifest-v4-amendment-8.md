# Shot plan v4, amendment 8: shot 34 shows NASA's 2012 composite of satellite observations in place of plate PL-11 (root, 18 December 2026)

Status: PROPOSED by root, 18 December 2026 (revision 2, 10:15 UTC, after the independent read of the contract v4 draft
and the owner's answer). Adopted when contract v4 is frozen and the finished shot has been reviewed by the independent
reviewer. Plan v4 (`direction-manifest-v4.md`) and amendments 1 to 7 are otherwise unchanged. No picture is accepted by
this file.

## Why

The rendered regional plate PL-11 failed reference R04's cloud attributes at matched view and the route is stopped. The
owner approved NASA's 2012 satellite composite for shot 34 and R04 judged by its named attributes
(`docs/media-studio/OWNER_AMENDMENTS_20261218B.md` sections M and N; contract v4). The approval is a creative decision.
It is not a rights clearance: the rights row stays on hold until its source, conditions, regions and credit wording are
on file.

What the independent matched-view review found (`docs/media-studio/render/evidence/earth-ref-r04-composite-review-20261218.md`;
a model reviewer's read of one still at 1920 wide, not a person's watch): the five still attributes COMPARABLE, two of
them narrowly (separate layers, at the limb; consistent cloud morphology, at 1920); movement INSUFFICIENT EVIDENCE;
overall INSUFFICIENT EVIDENCE, so R04 does not pass on this still alone. Better than the stopped render on every still
attribute; worse at the rim and in what it can become on movement. It expected morphology to fall to BELOW at a native
3840 window unless the limb band is cropped out or hidden.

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
     not a single photograph, not a live observation and not a picture of a stopped Earth. NASA added a soft glow outside
     the limb.
2. **Crop and move (chosen on cinematic grounds).** The window is no longer held inside the matched band of the review:
   the owner asked for the film's own framing. Start window x 0, y 936, w 3328, h 1872 of the 8000 x 8000 source,
   resampled by Lanczos to 1920 x 1080 (a reduction, never an enlargement). The window moves right over the picture by
   128 source pixels over the 156 frames (about 74 px at 1920, under 4 per cent of the frame width), eased as the
   plan's other still drifts, so the planet slides slowly left. It does not move down (defect D3 lies below) and does not
   zoom. The crop box per frame and the filter are recorded. The alteration is crop and resampling only: no rotation, no
   grade, no sharpening, no dither, no added glow or stars, nothing painted. The finished shot is judged on every frame,
   the first and the last included; the framing is the shot's own, not the review's box.
3. **Caption.** On every frame of the shot, legible at phone size, never covered. Working string:
   `NASA composite of satellite observations, 4 January 2012 — today's rotating Earth.` The exact string is set here and
   in the shot spec; contract v4 (R-E8) fixes what it must say, not its letters, and no later string may say less.
   Agency names in it follow the published-conditions record of the image when it is filed. The rights row carries the
   same working string.
4. **Tag and lower third.** The 'Today' tag stays. The struck-through textbook lower third ('a picture of a planet heated
   as ours is today', then 'a day that lasts a year: not that picture') no longer lies over the real image. It is
   attached to a small inset of the textbook cell of shot 33, marked 'textbook picture', set in the black space at the
   upper left of the frame, clear of the limb. The inset is on screen from the cut, so the opening words of S40 ('That is
   a picture ...') point at the textbook inset and not at the satellite image. Why: struck through over a NASA image it
   could read as rejecting the image, or as saying the image is the textbook model. Nothing on screen or in the
   narration presents the picture as a stopped Earth. The narration is unchanged.
5. **Credit.** Description credit, institutional form: `NASA Earth Observatory image, using Suomi NPP VIIRS data,
   4 January 2012.` plus the film's standing non-endorsement line. The caption and the credit name NASA only: the
   initials of the satellite's second operating agency stay out of both while the script clearance's
   identification-clause question is open (the package checker refuses them, fail closed). NASA's page prints a longer
   credit line that also names an individual; that name is not written here. The exact required wording is settled when
   the published-conditions record for this image is on file.
6. **Plate credit.** Amendment 6's rule that 'stars invented' applies to shot 34 (PL-11) is withdrawn for shot 34 only:
   the composite has no invented stars, and the plan's credit 'rendered from satellite data, not a photograph' does not
   appear on this shot. Both stay as amendment 6 has them for every other shot.
7. **Reference R04 after this amendment.** Contract v4 judges R04 by its six named attributes at the film's own framing,
   by an independent reviewer: global cloud patterns, planetary staging, separate layers, consistent cloud morphology,
   restrained optical depth and movement. The five still attributes are judged on the finished shots that show them:
   shot 34, and every finished shot the plan names as a host of R04 (MV-3, shots 59, 61 and 64; plate PL-1, shot 31) is
   looked at, with no verdict resting on the best shot alone. Movement is judged only on the actual MV-3 moving footage,
   never from a still. An attribute that cannot be judged is INSUFFICIENT EVIDENCE, never a pass. The threshold is
   unchanged: every attribute COMPARABLE or EXCEEDS, and until MV-3 footage exists the row does not pass. This
   amendment does not decide that shot 34 is where movement is judged; it is judged on MV-3, as the owner said.
8. **Defects carried into the finished-shot review** (from the matched-view review, whose ratings were for crop E at
   1920): D1 (stretched, streaked cloud in the outer limb band) and D2 (wide dim glow outside the limb) are Medium at
   1920. D4 (brushed thin cloud, lower centre) was rated Low only under a bottom panel; with the lower third off the
   picture it is uncovered and counts Medium until the finished shot is judged. D5 (JPEG blocking in smooth ocean) is Low
   unless the ocean is graded up; no grade is applied. D3 and D6 to D8 are Low. The review found the limb streaks would be
   High at a native 3840 window: shot 34 is not to be delivered from a native 3840 window, and if a larger master is
   chosen the shot is reviewed again at that size (or the limb band is cropped out).
9. **Master size.** The first master is 1920 x 1080 by root's ruling; contract R-F4 allows 1920x1080 or larger, and
   this amendment does not settle a larger size.

## Open before adoption

- Contract v4 freeze (root, after an independent re-read).
- The published-conditions record for the image, NASA and NOAA terms, regions and credit wording (requested from Codex,
  PR 136 comment of 09:34Z). Until it is on file the rights row `nasa-bm2012-west-8000` is HOLD with `commercial_use`
  unverified and no region listed.
- The finished-shot review (compression, continuity with shots 33 and 35, phone-width presentation), and movement judged
  on the actual MV-3 footage.

## Not changed

The narration, the timing, the cue words, shots 31, 59, 61 and 64, the contract's threshold for a reference row.
