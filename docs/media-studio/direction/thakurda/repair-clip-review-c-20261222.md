# Thakurda: independent review of the third set of repair clips (22 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made none of these clips. It read the maker's index first, so this is not a blind review.
**Scope.** The three clips of `repair-assets-20261222c.md`, plus S10 (`c21975ab`, set b) judged with S9 as a pair. Nothing here accepts a cut or the film.

## Method and limits
- The clip hashes and source-still hashes match the records. All frames were decoded: W3 108 (12+84+12), S9 89 (12+65+12), tin 98 (12+74+12), S10 114 (12+90+12); 1920x1080, 24 fps.
- Each frame was compared at 640x360 with a separate resample of its still: mean difference at most 2.8 of 255, worst block 5.4, brightness step at most 0.21, no repeated frame. So each clip is a clean glide, and a fault in the still is on every frame.
- Looked at by eye: slot-first and slot-last frames at 1920x1080, enlarged details, and the neighbouring stills held here. All other frames were checked by measurement only.
- **Not possible:** watching in real time, hearing anything, or seeing a join. Cut j is not here, nor are its edited pictures for shots 6 and 8 of scene 23.

## Verdicts (clip frames count from 0; the slot starts at frame 12)
| Clip (THK-) | sha256 | Verdict | Why |
|---|---|---|---|
| F1-W3-mansion-v2 | `4c2fff7b` | **CURE** (its part of F1) | 12, 95: empty decayed mansion, no person, nothing modern seen; it suits "debt-ridden family" |
| F5-S9-kusum-tears, with S10 | `d26b09bb` + `c21975ab` | **FIX BEFORE USE** | S9 ends the repeated drawing (B-01), but S9 to S10 reads as two different girls (C-01). The fix is on S10 |
| RF-0824-tobacco-tin | `1da6feac` | **FIX BEFORE USE** | 12, 85: the wrong face is gone, but a modern-looking glazed door fills the upper right (C-03) |

## The S9 and S10 pair, point by point
- **Bindi:** S9 has the canon black bindi; S10's bare forehead is in full view. Mismatch.
- **Room:** S9 is dark brown with a bed; S10 is a bright yellow-orange wall with a shelf and a curtain. Mean brightness goes from 44 to 103 of 255 at the cut.
- **Hair:** black, centre parting and a plait in both. Match. K1, the next clip, has a bun and a bare shoulder.
- **Face:** S9 is round, brown and streaming with tears; S10 is long, much lighter, dry-eyed and wears an earring. The words do turn from tears to lightning, so the anger is right; the dry cheeks are not.
- **Boys:** none in S9 or S10. The boy of j's old shot 9 is gone; the only other figure is the narrator, an adult with a moustache.

## Findings
| Id | Status or severity | Finding | Smallest fix |
|---|---|---|---|
| B-01 | **FIXED** (asset level) | S9 is a different drawing from S10, so the face no longer stays while a boy vanishes. It holds only if both go in together | Lay S9 and S10 in one edit |
| B-02 | **FIXED** (asset level) | W3 now uses the still the direction named; no man, and no repeat 11 s later | None |
| B-03 | **OPEN**, medium | The sad face is gone, but shot 1 (short beard) and shot 3 (another face) still differ across the insert | Matched pictures |
| B-04 | **FIXED** for 08:24; rest OPEN | The elder-hookah still is no longer used here. Its other uses stand | As review b says |
| B-05 | **OPEN**, medium | S10 to K1 is unchanged: bindi, room, hair and dress | Judge on the cut |
| C-01 | **high** (new cut) | S9 to S10: bindi, skin, tears and room all change mid-sentence | On S10's still add the bindi and tear tracks and grade skin and wall down towards S9; re-render, retest the pair |
| C-02 | medium | The words say her eyes fell "upon my face", but in S9 the narrator stands behind her while she faces us | Timeline owner accepts it as her look to camera, or a new picture |
| C-03 | medium | Tin: full-height pale glass door with a long pull handle and round lock, wrong for 1895; this crop makes it larger than in j's shot 6 | Paint out handle and lock and darken the glass, or crop to tin and leaf below the door |
| C-04 | low | The same tin is j's scene 8 shot 6, ending about 17 s earlier; the neighbour's gift was a packet. Pale rolled leaf can read as cigarettes | Accept, or a tighter framing; never with F2 fallback E2 |
| C-05 | low | S9 pushes in about 15 per cent within 2.7 s; the approved plan for this still had a 3 per cent pull-out | Judge on the cut |

## Derived slot and register rows
- **S9 slot 32763-32827 is right on paper.** Shot 9 runs 29.714-32.417 s in every plan revision that has this shot order; scene 23 starts at 22:15.416 in j, which gives frame 32763 and 65 frames, ending just before S10 at 32828. Confirm the real picture cut on j.
- W3 (348-431, 84 frames) and the tin (12115-12188, 74 frames) also match their stated times.
- **F1:** OPEN; the title collage is UNTESTED. **F5:** OPEN; the smiling-elder cut depends on K1 and K2a. **F5-F:** UNTESTED; the animated take is not here. **R-FACES:** OPEN. No row is REGRESSED, because nothing is in a cut.

## Retest of the second pass (22 December 2026, same reviewer and same limits)
S10 v2 `b731b1e8` and tin v2 `2f86242a` (`repair-assets-20261222d/`); S9 stays `d26b09bb`. Hashes match; 114 and 98 frames decoded, slots 90 and 74 unchanged, glides clean (mean difference at most 2.5, worst block 3.7, no repeat). Slot-first and slot-last frames seen at 1920x1080; no motion, sound or join seen. CURE = the stated fault is gone and no high defect is added.

| Item | Status | What the frames show |
|---|---|---|
| **S9 + S10 v2** | **CURE** | Bindi, tears, dark room and brown skin now carry across the cut (mean brightness 44 to 39, was 44 to 103). The angry look is kept |
| C-01 | **FIXED** (asset level) | No longer reads as two girls. Longer face, visible earring and a different drawing remain: low |
| C-06, new, **medium** | OPEN | The bindi touches the tip of her right eyebrow on every frame and reads as one joined mark; S9's sits clear above the brows. Move it up about 35 pixels on the still, re-render before the master |
| C-08, new, low | OPEN | Tears are flat, even tubes, plainer than S9's; a small lit patch of wall is left beside her neck (12, 101). Accept or tidy with C-06 |
| **Tin v2** | **CURE** (wrong face at 08:24 only) | Door, handle and lock are gone; tin and leaf unchanged |
| C-03 | **FIXED** (asset level) | Nothing modern seen at 12 or 85 |
| C-07, new, low | OPEN | The mirrored curtain is symmetrical about a bright slit above the lid, and the mirrored post ends without a foot at the floor. Accept for a 3-second insert |

No earlier finding REGRESSED. B-05 (S10 to K1) is OPEN and UNTESTED with the darker S10. B-03, C-02, C-04, C-05 and every register row stand as above.

**Retest of S10 v3 `d57b138e` (22 December 2026, same reviewer and limits).** C-06 **FIXED** (asset level): the bindi sits clear above both brows at frames 12 and 101, as in S9.
No regression: 114 frames, none repeated; compared frame by frame with v2 at 640x360, only the bindi area differs beyond encoding noise.
S9 `d26b09bb` + S10 v3: **CURE**; use v3 in place of v2. C-08 (low) and B-05 stay OPEN; no motion, sound or join was seen.
