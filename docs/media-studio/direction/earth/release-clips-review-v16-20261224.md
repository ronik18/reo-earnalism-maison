# Earth: independent review of the V16 re-rendered clips (24 December 2026)

Reviewer: an independent Claude Sonnet 5.6 session that made none of this and fixed nothing. No paid or metered call.
Judged from decoded stills and frame-by-frame scripts only: nothing was watched at normal speed and nothing was heard.
No V16 master exists; the emblem was laid on stills by this reviewer at its 1760,48 position. Contract v10.

## Verdicts

| Shot | sha256 | Verdict |
|---|---|---|
| 09 | 03c9765a4a327c3b581cc18f16577724bdc6658bf54cab71376db8cae2d3c197 | ACCEPT AS CLIP |
| 19 | 4f572446c995877903311c3c41a63ee7f0b6277bfeb48565c19bd5809bc7186a | ACCEPT AS CLIP |
| 34 | 602ce8d47db03fbb4c4fd4588b938322a3116a73a6d3efddd929cfb9961ed5c3 | ACCEPT AS CLIP |
| 37 | d871f63760114b6453c950649bc9c5d5fb351e7f31fd11b861859e881817168a | ACCEPT AS CLIP |
| 65 | b7671c2742ddb1d63ae80307769cc96f38e4002dcf865a96b42413d92eaad255 | ACCEPT AS CLIP |
| End sequence v6 | 47f424135402d7aa8101c4517704b39f270fb1afced5b7b9c95be30659ae63a5 | SEND BACK (E1, E2 below) |
| Coming-next clip | 8db3f8ef6d1424af00379fbb5080e48d68ef5b6668a3ade636c1a929452f0d8b | SEND BACK (E2; no re-render needed) |

## Send back

**E1, master 8:56.1 (end sequence frame 0).** The film ends on credits-card frame 179, but the hold is card frame 168.
The text matches; all the background globes jump back about 10 px in one frame (mean difference 3.1 against 0.7 for normal
drift) and then stop. It is new: the V15 card did not move. Smallest fix: rebuild the end sequence holding frame 179
(`--hold-back` 13/24 s instead of 1.0 s).

**E2, 8:58.1 to 9:04.1.** "Picture from the next film" is not backed by any record. The still's record names its use in this
ending, not in the ocean film, and the ocean treatment (`preproduction/backlog-20261222/what-if-1.md`) still says this ending
previews `ocean-first-image-v1.png`, the AI still. The owner's rule is a still the next film **will really use**.
Smallest fix: write in that treatment which shot will use this render (still sha256 starts `fe96db37`) and replace the stale
line. No pixel changes.

## What was measured

**09.** Only the "east" marker moved (about 50 px); elsewhere encoder noise. All 185 frames: marker at least 46 px from the
emblem box (about 9 px at 390 wide), nothing bright under the box. V14-02 fixed.

**19.** Unchanged to frame 14. All 279 frames: disc whole in frame, fill 39.6 to 42.9 %; inset, tag and label together cover at
most about 43 %; nothing under the emblem. Legible at 390. The two checks the maker waived stay waived, not passed.

**34.** No strike-through; "textbook picture: assumes today's heating", then "a day that lasts a year: not that picture".
Caption and "Today" on every frame, caption cap height 32 px (6.5 px at 390). The inset stays on black (level 1 of 255 under
it, with 24 px spare). Independent Lanczos rebuild from the verified source (sha256 starts `a2d98cb0`): PSNR 54.3 dB or
better away from overlays on all 156 ProRes frames; six rebuilt lossless frames match the frame records and differ from my
rebuild in no pixel there. Only the inset changed from V15, so its picture findings carry over unchanged.

**37.** All 191 frames: rim radius about 483 px (471 at the most cautious fit), fill 33.7 to 35.3 %, no panel on the disc, no
lettering within 20 px of the rim, emblem corner black. Legible at 390; labels clear the leaders.

**65.** Same words, 48 px (M cap 34 px, 6.9 px at 390). Weakest line contrast by my method 5.4 to 1. Collage: eight plates,
hashes match the files, each used by an accepted shot; it moves every frame. No text under the emblem. The closing fade
(frames 180 to 191) is cut by the assembly.

**End sequence, the rest.** Logo segment matches the approved `landscape.mp4` (encoder noise only); Like and Subscribe
matches v5; sound decodes identically to v5; emblem corner carries no text on hold or glimpse; title clears the globe; all
readable at 390. The globe is a render (spec, maps and record on file), is nowhere called a photograph, and follows a card
saying the views were rendered by Earnalism.

## Low, no change required to accept

- 19, 2:42.5 to 2:43.0: the smaller new inset does not register with the held 3D globe during the dissolve (brief double rim).
- 65: the lettering stands still (bookends describes drifting columns); only the collage moves. No soft panel behind the text.
- Coming next: at full size a faint straight edge, about 80 px, in the cloud map at lower left of the globe. Not seen at 390.

## R-D4, measured again

Method (not `measure_rd4.py`): my own limb fits on five frames of each shot; scale tracking every third frame of shot 46;
planet share of frame for the close views 5, 7 and 13; horizon row for 23 and 56; a bordered-panel scan of every frame for
the disc shots. Current shot list, 13,323 frames with the end sequence; 4,664 needed.

| Count | Frames | Share | Margin over 35 % |
|---|---|---|---|
| Frame by frame | 4,808 | 36.09 % | 1.09 points (144 frames) |
| Whole shots only (46 left out) | 4,722 | 35.44 % | 0.44 point |

Not counted: 4 (three globes of 11 % each), 24 (photograph), 34 (composite), 45 (radius about 384 px; 469 needed), the first
29 frames of 46, 49 and 50 (small globe), 65. **The pass depends on shots 23 and 56** (234 frames): their planet is the dark
night side below the horizon, about 44 % of the frame. I count it, as the earlier whole-film review did; without them the
figure is 34.3 % and the row fails.

## Findings

| Id | State |
|---|---|
| V15F-01 (R-D4) | FIXED, with the dependence above; to be confirmed on the built master |
| V15F-02, V15F-03, V15F-06, V14-02 | FIXED in the clips |
| V15F-04 (coming next) | OPEN (E2) |
| V15F-05 (emblem off) | FIXED in the build inputs; UNTESTED on a master |
| E1 (join jump) | REGRESSED by the moving card |

## Judged by nobody

Motion at normal speed, sound, a real phone, the platform's encode, the built master, rights and clearance (the new render's
rights row still says commercial use unverified). The contract's sound review of the master is not done here.
