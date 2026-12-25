# Earth version 8: independent review of seven re-rendered clips (v23c)

Reviewer: an independent AI model (Claude Sonnet 5.6, a sub-agent) that made none of these clips. 25 December 2026.

**Verdict: six ACCEPT AS CLIP, one SEND BACK (shot 19).** These are clip verdicts only, not acceptance of a master.

**Method.** Frames of each new clip and the clip it replaces (the one `edl-v22-master.json` uses), every half second
with first and last; extra frames where text or objects change; full size and 390 px wide; the cuts into the
neighbouring shots. The first impression was formed from the pictures before reading any manifest or code. The
maker's `PROOF.md` and notes were not read. The shot 19 manifest and the inset code were read afterwards, only to
learn what the texture is made from.

**Technical.** All seven decode to the end with no error. Frame count, 1920x1080, 24 fps, H.264 High, yuv420p and
the bt709 limited-range tags equal those of the replaced clip. No text appears under the top-right emblem area.

| Shot | sha256 of the new clip | Verdict | Reason |
|---|---|---|---|
| 19 | `26eda3cbf45dcd129858c02673e9e6cb94e34564ef7264ee12cb4732d95297d6` | SEND BACK | The clay-ball look is gone, but the sphere now reads as **another body**: a cratered Moon, Mercury or Venus, with round dark pits and pitted relief along the shaded left limb, and still planet-like at 390 px. It does not read clearly as Earth's rock. The source is Earth's day map (desert and highland windows, mirrored and lit as relief), but a viewer cannot tell. Nothing else changed. **Smallest correction:** remove the crater cues: no round dark patches, relief shading and detail contrast much lower so no pits show at the shaded edge; or texture the solid with the mantle rock of the film's own cutaway that this shot dissolves from. |
| 26 | `12167d228a600d1541af2dafd7b6de0528e0a223a27c7746631e785dfeede7e9` | ACCEPT AS CLIP | Fixes V22-06: the disc is named "a year"; nothing else changed. The words arrive with the empty disc (about frame 31), just before the line about half the year. They name what the circle measures and claim nothing early, so this is not misleading. Clear at 390 px. |
| 27 | `a9fd8098b8090225ae0da5a56c69491be7301ebabf7b7cb13b9539a2494d7886` | ACCEPT AS CLIP | "a year" is held across the cut from shot 26 in the same place and size; only that label differs from the replaced clip. |
| 38 | `3e78077a2bc336dd85bb7e6a0ea9e5672e8ca5551d17bd6e5200d9365bfbd918` | ACCEPT AS CLIP | Fixes V22-07: "electric currents, arrow, magnetic field" carries over from shot 37 and fades with the sentence text, so the last word is up about 3.4 s instead of about 1.2 s. The cut from 37 is now seamless (the replaced clip dropped the labels there). Minor: for about a quarter second near frame 52 "liquid iron" shows two leader lines while one dissolves into the other. |
| 46 | `33eb2db504f04e4c7915e8aae84e99c29f9dbf8f053cd72240217558de8fc772` | ACCEPT AS CLIP | Fixes V22-08: "ignores the Sun's tides" is whole at frame 69 instead of frame 82, about half a second earlier, and stays to the cut. It now appears as a whole line rather than word by word. No new overlap. |
| 49 | `1dcccecadf350300a8d2a2be6aedf0fd7c4168aac658e96ef14bb7b2c6621718` | ACCEPT AS CLIP | Fixes V22-11: globe about 23% and ring about 10% larger, thicker ring, larger satellite; the far side of the ring is hidden by the globe and the sight line agrees with the view. "not to scale" stays on screen. The es11 row **still passes as written**: it asks for the title "The satellites", and the words are there; it sets no case or size. **Cost:** the title is now small grey spaced capitals (cap height about 34 px, about 7 px at 390 wide, against about 10 px before). It is readable, and is the style of "THE SKY" and "THE WEATHER", which answers the review's note on uneven section headings. |
| 50 | `06cf33e805f1ff852980afadb08f59f0ee10ffd79e6d856b29f831d37594dccf` | ACCEPT AS CLIP | Fixes V22-11 and matches shot 49 at the cut. The satellite now goes behind the globe (hidden for about frames 160 to 200), which is truthful. The ease back (about frames 305 to 361) is smooth and lands on the size and position of the new shot 51 (`composite-master-v23d`); only that cut of shot 51 was checked. No text is covered or clipped. Minor: the satellite does not clip cleanly at the limb. Just before and after it is hidden, a panel overlaps the globe although it is on the far side, and it dissolves over about four frames. A clip by the globe's disc would fix it; not required. |

**Not judged.** No real-time viewing and no sound: motion was judged from sampled frames and frame differences, and
timing against the narration from the caption file only. Nobody here tested the clips on an actual phone; the 390 px
check is a downscale. The complete master, and shot 51 itself, are outside this review.
