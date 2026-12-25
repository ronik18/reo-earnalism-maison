# Earth, version 7 second pass: review of thirteen re-rendered clips (25 December 2026)

Reviewer: an AI model working as a separate reviewer agent; I made none of these clips or their code, and I judged decoded frames only.

Nothing was watched in real time and nothing was heard. This is a clip check, not acceptance of a scene or of the film,
and not a rights or legal check.

Clips, under `production/audiovisual/earth-stops/media/`: shots 6, 10, 11 and 12 in `diagram-master-v22a/`
(`shot-NN-finished.mp4`), shot 13 in `composite-master-v22a/` (`shot-13.mov`), shots 22 and 28 in
`composite-master-v22b/`, and shots 19, 27, 29, 44, 45 and 49 in `composite-master-v22c/` (`shot-NN-finished.mp4`).
Frame numbers are local to the shot, 24 fps, first frame 0.

| Shot | sha256 | Verdict |
|---|---|---|
| 6 | a17f326ba2e40429b9f3552ef340d718d8f7b457adca30b82d54ac24cc60a120 | ACCEPT AS CLIP |
| 10 | 079ea8ec96f582fc7a117dc8ba908e61ca5f7912a226a49fb7ea0d5f7da17924 | ACCEPT AS CLIP |
| 11 | 57fafc2a8417d2b49b49eb27906890f543ecefbf56ac73f0f7d751408c6bfcee | ACCEPT AS CLIP |
| 12 | 4e425eef584ea48d5139576be3e567440d162b632500ace2dce598f05c5cb3e0 | ACCEPT AS CLIP |
| 13 | 0253bb5b7ed144333e7c280902a6c87cfea78b03f2ed0384e78398ac30db60cd | ACCEPT AS CLIP |
| 19 | 77bf54e00d3eb1509eb46316d508a97279ef87d53aa34c41a36fcb7cb9a1113c | SEND BACK |
| 19 | 4cc10df82ae1cc164870cb6f51ed61c3054433de4e79c24686ebbdacdc6372cb | ACCEPT AS CLIP |
| 22 | a827c706f144d117e2c5a05e76b27fccb72e53279f14d68582a2baef600b5287 | ACCEPT AS CLIP |
| 27 | ba93cf257d8dca8a9f37539005ce1cae064cd5a114627db2847cbb869cd62cb0 | ACCEPT AS CLIP |
| 28 | 66c2673d29abe03f5acfd966a780cd09ee6ccc19c4c8083118b2b41b7c9b572a | ACCEPT AS CLIP |
| 29 | 741803cc7c2f0737f3c288a953485c464b2eadf825927a1872e1653c9bc29f45 | ACCEPT AS CLIP |
| 44 | f8424a5f9530881e8cb6db7b4b1e42ae25ce4b6acefeaccb777e910faeb05a72 | ACCEPT AS CLIP |
| 45 | 22568d11df6893ee733a287ef7a51d1d4941ee8eb76df57f007c8b6b7d2d87d0 | ACCEPT AS CLIP |
| 49 | 996b230e60c334c46755c2aea63b1f38625b61fb8f71f54d62445e34a6492afa | ACCEPT AS CLIP |

## Sent back

### Shot 19: the cross-section carried over from shot 18 loses its caption

Frames 0 to about 17 show shot 18's cutaway of the Earth, fading into the new inset. Shot 18 ends with "schematic, not
to scale" under it; shot 19 drops that line at frame 0, and no frame before about 23 carries the words. es04 must not
show "A cross-section without the caption 'schematic, not to scale'". This was not among the reasons for the earlier
send-back, and the earlier reviews did not name it.

Smallest fix: in `shot19` of `master-v22c/scripts/s_case2.py`, keep shot 18's "schematic, not to scale" line, same
place and size, from frame 0 until "(schematic, not to scale, ...)" is fully up. Nothing else changes. Render 19 again.

The reason it was sent back before is fixed: the inset solid is shaded rock with no coastlines, wider than tall, and the
sea ends deeper toward the poles (LR-058). Background globe, arrows and "relative to the land" are as they should be.

### Shot 19, re-rendered (the second row for shot 19, sha256 4cc10df8...): accepted

Fixed: "schematic, not to scale" stands under the cutaway from frame 0 and fades out, about frames 24 to 30, after
"(schematic, not to scale, ...)" is up. Hash matches, full decode with no error, 279 frames. On the sampled frames the
earlier fixes hold and nothing new is broken. The first row for shot 19 and its send-back apply to the earlier file only.

## Accepted

| Shot | Found |
|---|---|
| 6 | Shaded passenger dot in the box and in the bus (es03). The ground is held still in the model and only the clouds drift east. The bus stops as "brakes" is said and the dot carries on before the fade. |
| 10 | No turn of the globe between sampled frames, only the slow camera move (LR-055). Two bars from zero, "more than 4x", then the card. |
| 11 | Same fixed globe. "Nothing would be flung into space", "24 x" and "speed of the ground at the equator" arrive with their words. |
| 12 | Same fixed globe; full weight bar beside the labelled zoomed axis. Its reading time is the open item below. |
| 13 | The panel is now in the lower third (es03). "Not modelled:" from about frame 40, the rest as "friction" is said (frame 48). The line stands whole for about 3.5 s; six words need 3.0 s. The coast coincides between frames 30 and 141 once the zoom is removed. |
| 22 | Checked on every frame: `fixed stars` (frames 41 to 240) never rises above y 57, and the Sun disc stays clear of its letters, by about 7 px at the closest. `eastward` ends at x 1819. |
| 27 | Fixed: night now comes in from the west and the day side leaves to the east (LR-055). Tag, composite and lights notes, credit present. |
| 28 | Checked on every frame: `the Moon` (frames 39 to 89) reaches no lower than y 1021 and stays inside title-safe. It stays off the Moon disc on the frames looked at (every second one). `about 27 days` follows on its words. |
| 29 | Same fix as 27, seen between about frames 62 and 86. "its temperatures" arrives on "how". |
| 44 | The marker is on the British Columbia coast, checked at full size. It turns east under the bulges; both labels with their words. |
| 45 | Marker on the same coast; the leader meets it; the Moon moves prograde without crossing any text. |
| 49 | "not to scale" is present from about frame 48, where shot 50 has it. |

## Open, listed but not deciding a verdict

- **12, weight panel reading time** (owner-accepted open finding): the figure stands whole for about 1.5 s.
- **28:** as `the Moon` travels round the ring, the glow of a fixed star dot touches a letter for a few frames (about
  frames 60 and 77). The words stay legible. Low.
- **Panel and note wording against quoted contract strings.** Shot 13 reads "Not modelled: friction and coastline
  effects" (es03 quotes "what friction and coastlines would then do to the moving air and sea"); shot 29 reads "Not
  modelled: its temperatures" (es07 quotes "how hot and how cold that world would get"); shots 27 and 29 read
  "satellite composite, not live" (es06 quotes "composite built from satellite data, not a live view"); shot 22 splits
  and shortens es06's label for the Sun's drift ("just under 1° a day", "eastward", "against fixed stars"). Earlier
  reviews ruled that the shortened lines keep the meaning, and I see no changed claim. The frozen rows still quote the
  longer strings, so the whole-film review should record how they are met.
- **45:** today's coastlines are the base globe under "Case 3". I read es10's ban on "a coastline map, drawn for the
  stopped Earth" as ruling out a new or end-state coastline, not this.

## Checks and limits

- All thirteen: hash matches; full decode with no error; 258, 234, 157, 166, 142, 279, 302, 41, 133, 101, 196, 267 and
  234 frames, equal to `master-v22/edl/edl-v22-master.json`; 1920x1080, 24 fps, BT.709.
- Apart from the label checks named for 22 and 28, pictures were judged from sampled frames, mostly at one third size,
  including label arrivals and transitions. On those frames no text is in or near the emblem box and the text is inside
  title-safe. Smoothness of motion was not judged.
- Label arrivals were set against the word times in `timing/timing-v7.json`. The small "east" direction mark of shot 6
  and `no turning` at the start of shot 22 are up before their words, as in the builds reviewed before.
- Rights rows (LR-052) and the frame-share measure (LR-062) were not checked.
