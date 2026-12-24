# Thakurda: repair batch 20261224a (zero generation)

24 December 2026. Three clips, painted by code from the film's own stills. No generator, no paid call. Every one is
**awaiting independent retest**: the maker has seen decoded frames only; real-time picture and sound are UNTESTED, and
nothing here closes a register row or accepts anything. Scripts: `repair-assets-20261224a/` (`make.py stills|clips|checks`;
figures in `results.json`). Media: `production/audiovisual/thakurda/review/repair-assets-20261224a/` (private store,
`eav media-pull` from its `.media.json`). Frames are cut j film frames at 24 fps. Clips are silent, 1920x1080, clean
(no logo, no caption), 12 handle frames each end.

| Clip | sha256 | Lay (decoded frames, 0-based) on film frames | Finding | State |
|---|---|---|---|---|
| `THK-S23-14-kusum-veiled-v1.mp4` | `9c1a97726dc7341dff97725bdb73e2bd594a758cf9e4d49f7577279ce4750e3b` | 12-149 on 33161-33298 | J4G-2 shot 14 (high: a different, bare-backed girl, not weeping, with a cable) | awaiting independent retest |
| `THK-S23-12-head-bowed-v1.mp4` | `4d2e9527887a78e83d5b64fd399ed8855489adc479fb67852dc4092eebbe6559` | 12-56 on 33058-33102 | J4G-8 for shot 12 (slight smile and high quiff on her accusation) | awaiting independent retest |
| `THK-F4-S14-guest-v5.mp4` | `d327b942d529a25a6001e4827a35a7cf4480224e85a16b448f71e67e009ef1ba` | 12-135 on 29216-29339 | H6-3 (ringed far eye), H6-4 (black block under ear) | awaiting independent retest |

## Sources and what was done

- **S14 veiled.** `clip-sources/f01s023-10.png` (`d3ba000de71e643b…`, the K2a from-behind still). Young man painted out
  of the doorway; the end of her sari painted over her bowed head and held to her face; a sob lift and candle waver;
  slow pull back. It replaces the girl at the shutters (and supersedes `THK-F5-S14-kusum-nocable-v1` if it passes).
- **S12.** `stills/stills-ed96d9b7-c4of4/f01s023-12--c1.png` (`085da71f75b1aa6f…`). Quiff cut to a short crop, smile
  painted to a closed mouth, head bows and eyes lower from frame 33068 to 33092. The push was fitted on the J4 draft
  (scale 1.030 to 1.081).
- **Guest v5.** Batch h6's clip re-rendered with only the far eye and the patch under the ear changed
  (compared with v4 frame by frame: differences only at those two places).

## Conditions and open defects (maker's own; the reviewer decides)

- S14: flat painted veil and hand; elbow out of frame; motion is only the sob and the pull; the room is K2a's (candle
  and bed), not the shuttered window the plan described; the join into shot 15 (33299) was not seen.
- S12: the closed eye has a faint soft patch; he still lacks the shawl and moustache of shots 7 and 9.
- Guest v5: everything else in h6's record stands (darker than S13, warm room).
- Lay all three with the same logo and caption renderer as the rest of the film (T-OV-1). Kept separate from section S:
  nothing was dispatched.

## Still open after this batch

| Items | Who |
|---|---|
| T-OV-1, J4G-3/4/6, J4H-4/5, J4G-2 cable (moot if S14 veiled is laid), N-PAN, F7; lay of the g9 teeth clip and the earlier delivered clips | Codex (timeline) |
| P-02 to P-04 wides, N-04 detail hand and wall, N-05, N-07, N-06 window, J4G-10, J4G-11, H6-1, H6-2 | visual maker, no generation, not done here (low or medium) |
| R-FACES (02:24, 05:14, 05:42, 07:38), F6-G embrace, F6-N1, R-DRESS, V2-5 | new pictures: owner's decision and money; roughly US$3 to 6 of edit jobs (past jobs settled US$0.30 to 0.79 each), not forecast or reserved |
| N-06 room, J4G-8 young man's face across shots, J4H-7 head shape, H-05 salaam | owner: accept or new pictures |
| J4H-6, T1, T2, T2-V and the other listening rows | native Bengali listener |

A `decisions.jsonl` line for this batch is owed by the session that may write it.
