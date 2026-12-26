# Version 7, lane C: proof stills (maker's state, nothing accepted)

Code: `scripts/rev_v22c.py` (copied from `master-v21c/scripts/rev_v21c.py`; no older folder edited). Shots 15, 16 and 48
to 52. The proof stills were reviewed (`docs/media-studio/direction/earth/v7c-proof-review-20261225.md`); its required
fixes are applied and the clips rendered (below). No one has reviewed the clips.

One globe for all seven: the version 20b day map, water mask and cloud map (no cloud layer on 15 and 16), blue rim,
code-drawn stars, Inter from `rights/fonts/`. The specular hot spot is much weaker. Frame counts unchanged.

| Shot | Change | Answers |
|---|---|---|
| 15 | Bright globe drawn in code (WGS 84 flattening, no clouds) that turns and visibly slows; large dial whose needle is the same rate; tile shrinks to the corner tag | dim, unchanging hold 1:56 to 2:18 |
| 16 | Same globe, still slowing; equator and polar axis draw on the globe as each radius is named; larger inset goes from circle to flattened shape at "bulges" | same |
| 48 | Clouded globe, system about 1.1 times larger; ends on the globe 49 starts from | one world, cut 48 to 49 |
| 49 | Globe grows to 660 px (61 per cent of frame height), rings leave the one spot, stars and sunlight move with the turning-ground frame | G04, 6:32 to 7:23 |
| 50 | Same large globe and ring; equator lights behind the passing satellite, twelve places light in turn, label "passing place after place" above the ring; struck "hovering" sits beside the satellite from 13.25 s (struck by 13.9 s, about 1.8 s on screen) | G04, G07, 6:32 to 7:23 |
| 51 | Starts on 50's exact framing; ring, tether and lit equator fade as the globe comes forward; disc mostly lit | G04, cut 50 to 51 |
| 52 | Disc mostly lit; no spin arrow or chip; push-in 6 per cent | half-dark globe 7:13 to 7:23 |

## Review fixes applied

- 15: "depends on how slowly" fades in at 5.0 to 5.4 s.
- 16: bulge fill and amber pulse at 11.6 to 12.4 s; "about 21 km" and its leader at 12.6 to 13.0 s.
- 50: leader line removed, "passing" chip above the ring; "hovering" later and lower, with no leader.
- 52: spin arrow and "today's spin" chip removed.
- The review's optional notes were not applied.

## Clips (`media/diagram-master-v22c/`, H.264 yuv420p, BT.709 limited, 1920x1080, 24 fps)

| File | Frames | sha256 |
|---|---|---|
| `shot-15-finished.mp4` | 169 | `5937d63c676ee58f4a436a528ce6cc18d2805ce877a09193280075be38740579` |
| `shot-16-finished.mp4` | 362 | `1411ed5c4b7ef3f1c03c42fc50e126721572ae4cfb8ae44a7d8c28870e66e5be` |
| `shot-48-finished.mp4` | 306 | `906c5ad0f16468aacd1be433ad89157bd540320ddef698ad5e583c4e87bc2e2c` |
| `shot-49-finished.mp4` | 234 | `01e181fad532f1074b23abe7d4e9c2cf5fe58d67bf17010f0a18b6d7c11f3349` |
| `shot-50-finished.mp4` | 362 | `ded510d7527b62770bb984d600cbdb672ddaffd657a485970450fe11a9f39dc9` |
| `shot-51-finished.mp4` | 382 | `838d40bd3fb4d99f6cb68160877d89ce022533ca6cab1448f9ecb78b5429bcc6` |
| `shot-52-finished.mp4` | 238 | `2627167cefa892018503c2ee31e29a3e840853268d0164fa1a00e68551e712b6` |

Checked on every decoded frame (by the maker): frame counts equal `master-v21/edl/edl-v21-master.json`; no first frame is
empty; the emblem box (1760,48 to 1872,160) holds only dark sky. Cuts, compared as frame pairs against the v21 edit
list's neighbours:

- 15 to 16, 49 to 50, 50 to 51, 51 to 52: the globe holds its place; only labels and marks change.
- 48 to 49: same globe in the same place; 48's Moon, tides and words drop.
- 14 to 15: a change of picture, as expected.
- 16 to 17: the globe changes size, place and lighting and gains clouds (17 as in master v21).
- 47 to 48: the globe changes lighting and framing (47 has a night half).
- 52 to 53: the globe changes size, place and lighting; 53 has a plain black sky.

## Title-safe fix (shot 50)

The "hovering" chip ended below title-safe. It is now 56 px, sits further left of the satellite and stops at y 978. The
render code raises on any text or label box outside x 96 to 1824, y 54 to 1026, or inside the emblem area (right of 1752
and above 168). `rev_v22c.py --check` passed every frame of all seven shots. Only shot 50 was rendered again. The other
six manifests name the script as it was before this change, which added only the checks for their shots.

## Clip-review fixes (v7c-clips-review-20261225.md)

- 15 and 16: the "Case 2: a slow fade" tag is at version 6's size (57 px, box ending x 703).
- 16: "about 21 km" and its leader from 13.1 s.
- 49: altitude and figure from 3.35 s, "hovers over one spot" from 7.65 s, no pulse on the tether.
- 49 and 50: "not to scale" at the top centre.
- 50: "hovering" from 13.25 s, struck 13.6 to 13.9 s. No word before it is spoken wins over the longer hold.
- Found by the new rule, not by the review: the dial and "spin" in 15 now start at 1.1 s (was 0.8 s), and "The
  satellites" in 49 at 0.25 s (was 0.15 s).

The render code now refuses (raises) a label shown more than 6 frames before its first spoken word (`timing-v7.json`,
table `SPOKEN`; a label not in the table is refused), and a satellite or Moon over any text box. `--check` over every
frame of the seven shots: 0 breaches. Only 15, 16, 49 and 50 were re-rendered; the manifests of 48, 51 and 52 name the
earlier script. The check tests onsets and boxes only, not whether later words of a line run ahead of the voice.

## Not done or not checked

- No motion was watched in real time and nothing was heard.
- At 390 px wide the large labels read; the small notes ("not to scale", "schematic, not to scale") are very small.
- Version 6's 15 and 16 were 10-bit composites; these are 8-bit, like the other diagram clips.
