# The Selfish Giant: lift shot f01s010-4 against the narration (sync plan, 22 December 2026)

**Verdict on the evidence: enough to lay out a provisional sync and cut on measured pauses; not enough to conform, freeze or certify it.** No word alignment with word ends exists and no person has listened. Nothing here is an approval.
## Passage and clock
Paragraph 18, on clock **P** (seconds from sample 1,396,426 of take `f01s010.mp3`, sha256 `9eeb4785…58220`, 44.1 kHz; take time T = P + 31.665; frame = round(24 P)).
The shot (420 frames, P 0.000–17.500) carries all of unit 004, "And the Giant stole up … into the tree.", and the first two clauses of unit 005, "And the tree broke at once into blossom, and the birds came and sang on it,".
On the **historical 15:13 presentation** (clock H) P 0 is H 582.225, a placement point only. The **11:19 alternate reading** is a different clock and is mapped to nothing here.

## Evidence (Codex files are on `origin/codex/literary-v2-20261217`, head `c7053e58`)
| File (commit), sha256 | Gives | Strength |
|---|---|---|
| Codex `prove/unit-boundary-candidate-20261218.json` (`f5e72173`), `cbb7c6fb…94af80c` | window samples [1,396,426, 2,565,233) = 26.5036 s; unit join 1,859,582 (P 10.502) | candidate only; root re-measured length and levels (decoded bytes differ between ffmpeg versions) |
| Root `word-times.json` (`1b9e0c13`), `4b056b59…a99a675` | word onsets; all 162 script words matched by two recognisers | onsets only, 0.08 s grid, no ends; differs from energy onset by up to 0.14 s (3 frames) at phrase starts |
| Root `root-addendum.md`, same exchange folder, `ee0c7c9a…afd3` | pauses (ffmpeg silencedetect, -38 dB) | energy only; good to about a frame; names no word |
| Codex `film/film-01/timing.json` (`42a8de0c`), `75301687…eba43` | H unit bounds: 004 582.225–591.050, 005 591.050–607.015 | **unusable for cuts**: 591.050 (P 8.825) falls inside "up into the tree"; 005 ends before "kissed him" does |

Word evidence is root's own recogniser run, which Codex's candidate cites; it is not independent alignment from Codex.

## Cue points (frames of the 420-frame previsualisation, proof-c, sha256 `6ada081d…77d6`)
Previz frames are read from stills (reviewers' notes, and every 8th frame from 236 sampled for this plan, ±8). The clip is silent.
| Frames | Voice (word onset frames provisional; pauses measured) | Planned picture (shot bible) | Proof-c shows |
|---|---|---|---|
| 0–19 | pause; "And" 16 by recogniser, speech energy 20 | boy crying, hand open | cry 0–108 (proof-a note) |
| 20–85 | "…Giant 26, stole 43, behind 66, him 85" | hand slides, stops at 80 | slide 22–90 (proof-a) |
| 86–105 | **pause** | held hand K1, to 105 | gap held 80–105 |
| 105–167 | "and 103, took 108, gently 128, in his hand 145–160" | looks 105–132, steps and sits 132–156, fingers close by 167 | reach 130–138, steps 138–150, seated by about 165 (proof-a) |
| 167–186 | **pause** (167–185) | lift anticipation, lift from 173 | lift from about 175 (proof-a) |
| 181–237 | "and put 187, him up into 199–214, the tree 224–229" | lift to 216, on the bough, seated at 229 | lift to 216, climbs 216–229, seated 230–236 |
| 237–266 | **pause** (join marker 252) | row join **239**, hand lowers, bough dips 250, snow from 258 | hand withdraws about 244–268 |
| 266–343 | "and the tree 266–275, broke 289, at once 304–310, into blossom 322–329" | snow 258–320, first bud opens **304**, crown full 350 | snow about 268–308; first pink about **324–332** |
| 344–360 | **pause** | bird call 347, held pose K5 356–364 | blossom held |
| 361–412 | "and the birds 360–368, came 381, sang 393, on it 402–412" | score in 361, bird lands 381, song 393–412 | bird visible about 380; boy turns to the Giant about 388–419 |
| 413–419 | **pause** (412–431) | cut at **420** (P 17.500, inside pause P 17.166–17.875) | ends |

Cut only on the pauses: row join frame 239 (P 9.958), cut out at 420. Never join on the historical unit boundary.
To fix in the previz or its successor: blossom opens about 20–28 frames after "at once" (planned 304); the bird read as a robin, the plan says linnet.

## Where the 17.5 s shot does not fit the passage
- The two units run to about P 25.795 (frame 619). **8.3 s ("and the little boy … kissed him") lies outside the shot** and needs shot 5 (frames 420–635, plus 3.6 ms), which has no shot bible.
- Codex's held proof draft (`893100c4`, `019e6788…4066`) stages A = whole unit 004 and B = whole unit 005. This shot crosses that split and cuts inside unit 005. The draft must be revised, or root must rule.
- 17.5 s is over the 12 s shot ceiling (R2): two rows, 4a and 4b, joined at 239; the second native-motion row (R12) still needs the owner's words.
- The score enters at 361, on the same frames as "and the birds": the mix has to keep the voice on top. The bird call fits the pause before it.

## Still missing from Codex (no answer to handoff C-1 to C-11 found at `c7053e58`)
1. C-2a: forced word alignment with onsets **and ends**, in samples, decoder and MP3 padding handling named, units 003–006; confirm or correct the window and join; settle "him" (recogniser 57.791 s against energy end 57.46 s, take clock).
2. A recorded listen to the window by a person.
3. C-2b/c and C-7: a versioned unit map replacing the historical boundaries, and one table defining the clocks and the inter-take gaps.
4. C-5: the conform note (frame 0 on sample 1,396,426; the 3.6 ms tail; holds only in held poses).
5. C-4 and C-1, C-8: the revised proof contract frozen after independent read, the route with its clip lengths and joins, and whether the two rows and the score cue can be held by the tools.
6. The energy export's output: code is committed (`a9ca5a13`), the measured file the candidate cites (`d3df0822…6642`) is not in the repository.
