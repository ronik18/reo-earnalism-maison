# Thakurda: independent retest of repair pass e (22 December 2026)

**Reviewer.** The same independent agent as `repair-clip-review-c-20261222.md` (Claude Opus 5.6, `claude-opus-5-6`); it made none of these clips. It read the maker's recipes and paint script first, so this is not a blind review.
**Scope.** The nine clips of `repair-assets-20261222e/`, each against the clip it replaces. FIXED means at asset level only: no register row closes and no cut is accepted.

## Method and limits
- All nine clip hashes and source-still hashes match. Every frame was decoded and compared at 640x360 with a separate resample of its still: mean difference at most 2.9 of 255, worst block 5.7, brightness step at most 0.21, no repeated frame. Slots are unchanged, and so is the framing of all but NB13 and S15.
- Looked at by eye: slot-first and slot-last frames of the new and old clips, with the painted areas enlarged. The rest was only measured.
- **Not possible:** real-time viewing, sound, any join, cut j, or j's own edited picture for scene 23 shot 8.

## Verdicts (CURE = its stated fault is gone and no high defect is added)
| Clip | sha256 | Finding | Status | Verdict |
|---|---|---|---|---|
| S10-v4 | `a6a31663` | C-08 | **FIXED** | **CURE.** Tears now look like water and the lit wall patch is gone. Use in place of v3 |
| K1-v2 | `f4562ced` | B-05 | **OPEN**, reduced | **FIX BEFORE USE** (E-02, E-03). It helps B-05; see below |
| K2a-v2 | `d481b359` | B-05, F5 | **OPEN**, reduced | **FIX BEFORE USE**, same two reasons. It does keep Kusum on screen in place of the smiling elder |
| W1-v2 | `4ba4200c` | B-09 | **OPEN**; picture REGRESSED | **FIX BEFORE USE** (E-01). Most wires are gone, but the paint-out broke the roof |
| W4-v2 | `45d727e3` | B-09 | **FIXED** | **CURE.** Wires, lamp and meter box are gone; small smears remain (E-04) |
| S8-v2 | `59ac05d9` | B-10 | **FIXED** | **CURE.** The drop is gone and no mark is left; nothing else in the still changed |
| S6-v2 | `08cb7a82` | B-10 | **FIXED** | **CURE.** Same clean still as S8; use the two together |
| NB13-v2 | `417aaa8f` | B-12 | **FIXED** | **CURE** for the sliver only: no bright lattice at the left edge, handles included. N-BANDS stays UNTESTED |
| S15-v2 | `943eaf28` | B-12 | **FIXED** | **CURE.** The vase no longer shows at normal size; a few very dark teal pixels remain at the lower right edge at slot end |

## Does K1-v2 help or hurt B-05?
**It helps the S10 to K1 cut.** Bindi and tears now carry across, and mean brightness goes from 38 to 44 of 255 (K1 v1 was 60). Three differences remain that a grade cannot cure: S9 and S10 have a plait and K1 a bun; S9 has a sleeved blouse and K1 a bare shoulder; and K1 has round staring eyes and a daylight window. So B-05 stays OPEN at **medium**.
**It may hurt elsewhere (E-02).** Scene 23 shot 8 is the same drawing and ends about 6 s before K1 starts. If j's edited shot 8 has no bindi or tears, or is brighter, the same picture returns changed.

## New findings
| Id | Clip | Sev. | Finding | Smallest fix |
|---|---|---|---|---|
| E-01 | W1-v2 | medium | At 12, about x 580-650, y 180-240, the upper tiled eave has a dark hole and an orange smear where a wire crossed it. A cut-off piece of wire is left by the lamp chain (x 1225-1290, y 285-310), and there is a grey smudge at x 598, y 37. The two switch-like plates by the door (x 603, y 665 and x 780, y 700) were never removed | Keep the paint mask off the tiles, or copy neighbouring tiles over the hole; remove the wire stub, smudge and plates. Until then v1 is the cleaner picture |
| E-02 | K1-v2, K2a-v2 | medium, UNTESTED | Made from the proxy still, with a look that shot 8 may not share | Apply the same grade, bindi and tears to j's own shot 8 picture, and use it for shot 8, K1 and K2a |
| E-03 | K1-v2, K2a-v2 | low | The bindi sits on the frown line, which sticks out above and below it like a pin; plainest in K2a | Paint out that short line on the still before adding the bindi |
| E-04 | W4-v2 | low | Soft smears at the roof tip, along the right-hand house's edge beside the roof, on the left house's edge (x 1132, y 375) and in the shadow at far right; the wall bracket now holds nothing | Accept for a 2-second shot, or tidy with W1 |
| E-05 | S10-v4 | low | Her plait and the fine hair behind the ear are now almost solid black, and her far ear is nearly lost; v3 kept them | Accept in the dim room, or lift the hair slightly |

## What this means
- Ready for the timeline as assets: S10-v4 (with S9 `d26b09bb`), W4-v2, S8-v2 with S6-v2, NB13-v2, S15-v2. The earlier conditions on these clips still apply (B-06, B-07, and all the canon clips of F6 together).
- Not ready: W1-v2, K1-v2, K2a-v2. Every row still needs the repaired cut reviewed with sound and in real time.

## Retest of W1-v3 `bb9dc040` (22 December 2026, same reviewer and limits)
**CURE** (its part of F1). Compared with v1 on all 115 frames at 640x360: only the painted areas differ, about 1.4 per cent of the picture; no repeated frame. Seen by eye at 12 and 102.
- **E-01 FIXED, B-09 FIXED for W1** (asset level): the tiled eave is whole again, the wire stub, grey smudge and both switch plates are gone, and the lamp chains are intact. The W1-v2 regression is cleared. Use v3 in place of v1 and v2.
- **E-06, new, low, OPEN:** a small grey-blue smudge under the upper eave's brace (12, about x 640, y 290), a faint dark peak above its tiles (x 598, y 170), and one thin line still running along the wall moulding at top (x 740-900), which reads as part of the moulding. Accept for a dim 4-second shot. The lamp that both hangs and stands is unchanged (part of B-09, low): accept.
