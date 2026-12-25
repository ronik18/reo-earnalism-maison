# Earth version 8: review of the re-rendered clips for shots 41, 51 and 65 (v23d)

Reviewer: an independent AI model (Claude Sonnet 5.6) that made none of these clips.

**What was compared.** Each new clip in `production/audiovisual/earth-stops/media/composite-master-v23d/` against the one
`edl-v22-master.json` uses (shot 41: v22b; shot 51: v22c; shot 65: v22b). Every frame was decoded and compared by
program. By eye: samples every half second, first, last and reveal frames, full size and 390 px wide, and the joins with
the neighbouring shots. The clips were looked at before the v23d manifests were opened.

| Shot | sha256 of the new clip | Verdict | Reason |
|---|---|---|---|
| 41 | `ff34933314e484a198ef7a62137bbbc3e62beb4dae2eb70f604b5f241e5ad490` | ACCEPT AS CLIP | The crowding at the foot is cured: clear space between "no field of its own" and "drawings, not photographs" goes from 19 to 41 px. To make room the text block is a little tighter (name to "turns once in" 23 to 19 px, on to "243" 20 to 15 px, Venus globe to its name 19 to 15 px) and the globes sit a few px higher. Nothing touches, and it reads at 390 px as well as before. Wording and reveal timing unchanged. Plain cuts from shot 40 and to shot 42, as before. |
| 51 | `23725b2f19b7d7ec845aa179250c65bdb2e88a612ae90fdc048d9b58f9e5b32c` | ACCEPT AS CLIP | Only "of world total energy supply" and "at 2024 rate" change: about 11 to 12 per cent larger, nothing clipped or colliding, a little clearer at 390 px. **M11 is only partly answered:** the time is unchanged. "at 2024 rate" starts at frame 335, is complete at frame 347 and the shot ends after frame 381, so about 1.5 s complete (2.0 s with its reveal). Not new: the end of "million years" crosses the globe's dim left edge by about 40 px; it is the same in the replaced clip and stays legible. Cuts from shot 50 and to shot 52 as before. |
| 65 | `01a9a27bfbff827b8b8623f80c22632c47a940e9e35e2b7f5916af0313f2e29d` | ACCEPT AS CLIP | It now dissolves from a shot 64 that matches the current shot 64 clip (v22c, `a05cf9e72eec74fd11b856ce8b0a6461a3133cc7a8e37cbaed06ab0738db4e94`): frame 0 carries the same text in the same places as that clip's last frame (allowing for the first step of the dim) and the globe goes on turning at the same rate. The replaced clip lacked "braking ends when a day matches a lengthened month" and had a smaller "not at a standstill" box, a visible jump. Credit wording and layout unchanged and fully legible. **P32 is only modestly improved:** mean frame luma 27.0 to 29.4 on the first card and 23.3 to 25.5 on the second (8-bit), most at the uncovered edges; behind the text panel the globes are still very dim. |

**Format, all three.** 1920×1080, 24 fps, yuv420p, range tv, BT.709 matrix, primaries and transfer, progressive; frame
counts 295, 382 and 192; profile, level and time base equal to the replaced clips. Each decodes with no error.

**Emblem area.** No text in the top-right corner in any of the three. Globes pass near it in shots 51 and 65.

**No send-back.** No new fault was found against the replaced clips. The two partial answers above (M11 time, P32
brightness) remain for whoever keeps the findings list; they are not reasons to prefer the old clips.

**Not judged.** Nothing was watched in real time and nothing was heard, so motion at normal speed, judder, how long the
text takes to read in practice, and text against speech are judged by nobody here. The 390 px view is a downscale, not a
phone. The clips were not seen inside an assembled master with the emblem and caption track. Facts and rights were not
re-audited.
