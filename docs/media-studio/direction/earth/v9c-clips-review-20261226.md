# Clip review: Earth flagship version 9, lane C (shots 36, 41, 42, 43, 45, 46, 47, 51)

Reviewer: an independent AI model (Claude), not a person. It made none of these clips.

Date: 26 December 2026. Each clip was compared with the one `master-v23/edl/edl-v23-master.json` uses. Read against the
lane C rows of `v9-fix-list-20261226.md`, the scene rows es09, es10 and es12 of `prove/contract-v19.json` and
`captions/earth-stops-v7.6.en.srt`. The maker's `master-v24c/PROOF.md` was opened only after the verdicts were reached.

## Verdicts

New clips are under `production/audiovisual/earth-stops/media/composite-master-v24c/`.

| Shot | New clip | sha256 | Verdict | Reason |
|---|---|---|---|---|
| 36 | `shot-36-finished.mp4` | `9891a50308c3ee0fb93aa36c75a03c6a1dfe296dbce8f1315c7f7f4461fb154d` | ACCEPT AS CLIP | Only "schematic" and "today's clouds, for place only" change: 40 px capitals, about 8 px at 390 px wide. Framing (centre 1286, 548; radius 492) matches shots 42 and 43. Text onsets as before. Cloud and its caption stay on this shot only. |
| 41 | `shot-41-finished.mp4` | `3f72846f7b778461d3b3e997078dca1ccc0a058ca069651b561be7da82c12d35` | ACCEPT AS CLIP | M1 met: the drawings and scale line now has 40 px capitals. Globes and lettering sit 2 to 4 px higher. No overlap; the case tag clears Venus by about 10 px. Reveal onsets as before. |
| 42 | `shot-42-finished.mp4` | `bfddab5964edccaa6cbdf1e0212807ca3f99ad90ab7544faf0cff650f1c76a18` | ACCEPT AS CLIP | W8-07 met: the box holds only "Not answered:" from frame 8 and deepens at frame 13 as the second line fades in. P16 met for framing: the globe now pulls out from radius 504 to 492 and ends on shot 43's opening. "Not answered:" still comes well before "no answer" is spoken, as in the clip in use. The flat sea ice remains (see Open). |
| 43 | `shot-43-finished.mp4` | `952000c73986ea274fc931ed3af35de50a56ff5d671d37857950c0f949fb5b8c` | ACCEPT AS CLIP | W8-07 met: a small "The sea" box grows with "and the Moon". Same framing as shot 36. Label onsets as before. The Moon stays clear of the sea outline on the frames viewed. "far side" now sits about 10 px from the bright outline (about 2 px at 390 px wide): tight, not touching, readable, and at the title-safe edge already. The Moon's ring leaves the frame top and bottom, as before. |
| 45 | `shot-45-finished.mp4` | `7747b180cbd7ad8191cd81d53a3e3dbda910ea0c5381879e531140ec240af2e2` | ACCEPT AS CLIP | "schematic" is 40 px. The "stopped Earth" box widens only as "13.7 days" arrives. The framing is unchanged (radius 390): at shot 43's size the Moon's whole ring could not stay in frame, so this part of P16 is rightly declined. The Moon crosses the thin "coast" leader line briefly near frame 92, as in the clip in use. |
| 46 | `shot-46-finished.mp4` | `41d06fedc725219068a86b071e290e5d1c96aab66805daf9299b18f609d3c22c` | ACCEPT AS CLIP | W8-07 met: each line arrives with its box, and no box stands half empty. "assumes the water" is now one phrase, up about 0.4 s before "water" is spoken but at "assumes"; the other two lines come at their words. "schematic" is 40 px and clears the boxes. |
| 47 | `shot-47-finished.mp4` | `90d4656f8d6e28de92e2e99a6eaf06ac59e18a000bb3c15e648125753d24ae7f` | ACCEPT AS CLIP | W8-10 met. New words ruled acceptable: "spin" (blue) and "brake" (amber) are true keys to the two arrows, add no claim, clear the sea outline and read at 390 px. "brake" arrives with its arrow at "brakes". "spin" is up from frame 0, about 2 s before "our spin", but it keys an arrow drawn from frame 0. "not to scale" is 40 px. |
| 51 | `shot-51-finished.mp4` | `aac8aa540e5b169346703319f6430a7f412853968a5f977206f143beacd1ef82` | ACCEPT AS CLIP | M11 met. "of world total energy supply" is whole at about frame 253 and "at 2024 rate" at about frame 301, each about 1.6 s before its words; the second line now stands about 3.4 s instead of 1.5 s. See the ruling below. The "360 million years" line is a little smaller and no longer runs over the globe. The opening dissolve from the satellite diagram is as in the clip in use. |

No clip is sent back.

## Ruling on labels ahead of their words

Shot 51's two lines are accepted as an exception to lesson LR-064 (a label never appears before the narrator says it):
the version 9 fix list asks for exactly this, both lines belong to the sentence being spoken, and they add no fact or
figure. The exception should be recorded so that the whole-film review does not take it as an oversight. If LR-064 is to
hold without exception, the change is to put the two onsets back (frames 285 and 333), and M11 then stays open.

The "spin" key on shot 47 is accepted for the reason in its row. Word times are read from the narration takes'
transcripts, set against the caption cue starts; they were not heard.

## Checks common to all eight

- Frame counts 159, 295, 146, 211, 267, 115, 156 and 382. Size, rate, codec, profile, pixel format and colour tags equal
  the replaced clips. All decode with no error.
- A frame-to-frame difference series over every frame shows no new flicker or pop. The one new step is shot 42's box
  deepening at frame 13.
- Joins viewed against the clips in use (35, 37, 40, 44, 48, 50, 52) and the unaccepted version 9 clips of shots 35 and
  52: no new jump. 42 to 43 is better than before. The size changes between shots 44, 45 and 46 are as in the film now.

## Measuring program

`master-v24c/measure_rd4_v24c.py`: **ACCEPT**.

- It imports `master-v23/measure_rd4.py` and replaces only the coded disc of shots 42 and 43. Thresholds, the match
  floor, panel detection and exit codes are the original's.
- A separate edge fit to the lit limb of the new clips gives centre (1285.7, 547.5) and radius 504.2, 498.0 and 492.1 at
  the start, middle and end of shot 42 (coded 504.3, 498.1, 492.0), and 492.0 for shot 43 (coded 492).
- The match score is 0.999 on every frame of both shots; a 6 px shift or a 2 per cent size change drops it to between
  0.89 and 0.92, below the 0.93 floor.
- On the new clips the new program counts 146 of 146 and 211 of 211, the same as the original on the replaced clips; the
  original counts none on the new ones. Shots 36 (159), 45 (0) and 46 (93 of 115) are unchanged.

## Open after these clips (not faults of the rebuild)

- P16, painted look: the flat pale sea ice on the cloudless pole plate (shots 42, 43, 45, 46) is unchanged. It needs a
  new plate or new data.
- P16, size: shots 45 and 46 keep their own framing, for the reason in shot 45's row.

## Not judged

- Nothing was watched in real time or heard: no judgement of motion at speed, sound, or sync by ear.
- Reveals were viewed as strips of frames 1 to 4 apart, not every single frame one by one.
- Phone legibility was judged on frames scaled to 390 px wide, not on a phone.
- The whole built master, the film's planet-share total, the watermark, captions overlaid by a player, facts, rights and
  other lanes' shots were not judged.
