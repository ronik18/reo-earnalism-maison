# Sounded check: proof-h under its narration (The Selfish Giant, f01s010-4)

Date: 23 December 2026. File checked: `giant-H-sounded-HOLD.mov`, sha256 `8ffb77db…693fc35`, from a package with sha256 `8e4ed7a9…4c71d2f`. The file stays private. Checked by a model (claude-opus-5-6) that made neither the picture nor the conform.

**The reviewer cannot hear and did not watch in real time.** Sound statements below are sample comparisons, meters or recogniser output. None of them is listening. Picture statements come from still frames. This page accepts nothing, and the file stays on HOLD.

## Result

- The conform is technically sound on every point that could be tested here. One point is UNTESTED: comparison with the source take, which is not on this machine.
- By approximate word times, the lift, the seat, the blossom and the bird sit under their own words. **No retiming is recommended before guides.**
- Two places need a person or the director: "took him", which comes before the child is taken, and the child's reach, which comes about 2.3 s before its words.

## 1. Clock

| Check | Result |
|---|---|
| Window 1396426 to 2565233, end exclusive | 1168807 samples: matches the file |
| 636 frames x 1837.5 samples | 1168650; remainder 157 samples (3.56 ms): matches |
| Streams | 636 frames, 24 fps, 960x540; PCM 16-bit mono 44100 Hz; both start at 0 |

The sound outlasts the picture by the 157 samples.

## 2. Audio identity

- **Against the source take (sha256 prefix `9eeb4785`): UNTESTED.** No file with that hash is in the title's two production folders. The test needs that take, and the decoder and version used for the conform, because an earlier record says decoded bytes differ between ffmpeg versions.
- The file's PCM hashes to `e6e2142d…`, the value in both its manifest and the earlier conform packet. This shows the sound is the one the sender meant to send. It does not prove where it came from.
- Its level curve matches the sender's earlier energy table of the take at zero offset (2649 windows of 10 ms; mean difference 0.03 dB, largest 1.6 dB). An offset of 1 ms already fits clearly worse. This supports the window position, but the table is the sender's own.

## 3. Picture identity

- Frames 0 to 419: **all 420 decoded frames are identical** to proof-h (`f420a2d9…`) by per-frame hash. PSNR on a 30-frame sample is infinite.
- Frames 420 to 635: all 216 are identical to frame 419.

## 4. Meters

| Measure | Value |
|---|---|
| Integrated loudness | -17.1 LUFS (range 4.9 LU) |
| True peak | -0.4 dBFS; sample peak -0.47 dBFS at 15.45 s |
| Clipping | none: no full-scale sample, no flat run at the peak |
| Leading quiet (below -38 dB) | 0.80 s |
| Trailing quiet (below -38 dB) | 0.69 s, from 25.81 s |
| Last 0.5 s | -85 dBFS RMS, peak -81 dBFS |

The peak leaves almost no headroom. That matters for the mix, not for this proof.

**The end of the window.** The last sound falls away to the noise floor by about 25.90 s, then stays there. The end is effectively silent, and the meters show no cut through a sound. In the sender's table the floor level continues for a further 0.68 s after the window, and then the next sound in the take begins; the window ends inside that pause.

**The word "him".** The packet's recogniser puts it at 26.13 s, where there is no signal. There are separate bursts of energy at about 25.16-25.48 s and 25.54-25.86 s. The second may be "him", but that is a guess from levels. A second recogniser run on this file stopped at "neck and" and returned neither "kissed" nor "him". **Whether "kissed him" is spoken whole and clearly is open, and a person must listen.** Nothing should be animated to that word.

## 5. Words against picture

**All word times are APPROXIMATE, RECOGNISER.** They come from the packet's unverified list, less 31.665 s. The local run (Whisper small.en, CPU, once) gave the same words up to "neck and" but no word times. The pauses are measured from level. Frame = seconds x 24. Picture frames were read from stills every 4 to 6 frames.

| Words | Time (s), frames | Picture meanwhile | Fit |
|---|---|---|---|
| (quiet) | 0-0.80, 0-19 | Giant already kneeling; child crying | - |
| And the Giant stole up behind him | 0.8-3.6, 20-85 | The open palm slides to the child and stops about 80 | Partly: see F1 |
| (quiet) | 3.6-4.4, 86-105 | Palm waits; child still crying | Good |
| and took him gently | 4.4-6.0, 105-145 | Child uncovers his face 112, looks at the hand, reaches to the bough 124-132, first foot on the fingers 136 | Late: see F2 |
| in his hand | 6.0-7.0, 145-167 | Both feet on the palm about 144; seated about 156 | Good |
| (quiet) | 7.0-7.7, 167-186 | Lift starts about 175 | Good |
| and put him up | 7.7-8.9, 186-214 | Rising, level with the bough about 210 | Good |
| into the tree | 8.9-9.9, 214-237 | Crosses 216-229; seated 230-236 | Good |
| (quiet) | 9.9-11.1, 237-267 | Hand leaves; bough dips; snow starts about 258-264 | Good |
| And the tree broke | 11.1-12.7, 267-304 | Snow falls; red buds show | Good |
| at once | 12.7-13.4, 304-322 | First flowers beside the child about 304; crown starts 316 | Good, within about 0.2 s |
| into blossom | 13.4-14.3, 322-344 | More than half in flower 324; nearly full 332 | Good |
| (quiet) | 14.3-15.0, 344-361 | Full blossom; push begins 350 | Good |
| and the birds came | 15.0-16.2, 361-389 | One bird enters about 369, perched by 384 | Good in time: see F3 |
| and sang on it | 16.2-17.2, 389-412 | Beak open from about 394; child turns to the Giant from about 404 | Good |
| (quiet) | 17.2-17.9, 412-429 | Hands nearly meet, still from about 415; hold starts 420 | - |
| and the little boy stretched out his two arms | 17.9-21.5, 429-516 | **Held frame** | F4, F5 |
| and flung them round the Giant's neck | 21.7-24.7, 521-592 | **Held frame** | F5 |
| and kissed him | from about 24.9, 598; sound ends about 25.9 | **Held frame** | F5 |

### Flags

- **F1. "stole up" is not shown as an approach.** The Giant is already kneeling at frame 0; only his hand travels. The words describe a walk this shot does not contain. The shot before must show it, or the sliding hand must be accepted as its meaning.
- **F2. "took him" comes early.** "took" is near 4.5 s (frame 108). The child's foot touches the hand at about 136 (1.2 s later) and he is seated at about 156 (2.0 s later). For most of that time the picture shows the child deciding. The clause closes correctly, because "hand" (about frame 160) finds him in the hand. In the picture he also climbs on by himself, where the words say the Giant took him; that is the director's chosen reading.
- **F3. "the birds" is plural; one bird is shown.** This follows root's ruling. It is not a timing fault.
- **F4. The reach comes before its words.** The child reaches toward the Giant from about 404 (16.8 s). "stretched" is near 19.1 s, about 2.3 s later. He uses **one** arm and keeps the other on the limb; the words say two.
- **F5. None of the last sentence is shown.** From about 17.9 s to 25.9 s the words tell the two arms, the embrace and the kiss while the picture is a still. In the film this is shot f01s010-5. It is expected in this proof, but the proof says nothing about how that sentence plays.

## 6. Recommendation to the director (not an acceptance)

1. **Do not retime the 420 frames before guides.** The rise, the seat, the first flower, full blossom and the bird all fall within about half a second of their words, and the cut at 420 lies inside a measured pause.
2. **F2: leave it for now and have a person listen for it.** If "took him" feels early, the smallest change is to bring the uncover, look and step (about 108-156) forward by 10 to 14 frames, taking the time from the waiting palm (80-105), then hold him seated until the lift at 175. The lift itself must not move. The cost is a shorter wait, which carries the child's trust.
3. **F4: decide it with shot 5.** Either shot 5 opens on the one-arm reach already made and brings up the second arm on "stretched out his two arms" (about frame 458), or shot 4 ends on the look and leaves the reach to shot 5. The first keeps root's ruled ending and is recommended.
4. **F1: check it in the shot before this one.**
5. Do not use this file to judge shot 5, and bind no action to "kissed" or "him" until someone has listened.

The word times can be wrong by a few frames, so guides should be anchored to the measured pauses first and to words second.

## UNTESTED, and owed to a person

- Listening: delivery, clicks, and whether "kissed him" is whole.
- The feel of sound against motion in real time.
- Silent comprehension by someone who does not know the tale.
- Sample comparison with the source take (section 2).
