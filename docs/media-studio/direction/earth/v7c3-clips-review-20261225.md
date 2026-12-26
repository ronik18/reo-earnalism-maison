# Earth, version 7 second pass, lane c: clip review of shots 44 to 53, 57 and 64 (25 December 2026)

Reviewer: an AI model working as a separate reviewer agent. I made none of these clips. Nothing was watched in real time
and nothing was heard. I judged decoded frames only: hashes, a full decode, frame counts, frame-to-frame differences,
about 12 sampled frames a clip, some at full size, and label arrivals measured against the word times in
`timing/timing-v7.json`. This is a clip check, not acceptance of a shot set or of the film.

Clips: `production/audiovisual/earth-stops/media/composite-master-v22c/shot-NN-finished.mp4`.

| Shot | sha256 | Verdict |
|---|---|---|
| 44 | a2c6b39d89b81613bfc3684f09368d32bc19793d6806a635d7f3bab1bebaf6c5 | SEND BACK |
| 45 | dc64436dad812b519998f34fe20d104e87c045b3213c40262c3c937770406289 | SEND BACK |
| 46 | 1ec849e8c7f0869065e4552761b34bfd26b408af227d1dacc34b8969cc7f23fc | ACCEPT AS CLIP |
| 47 | bd728fcc3ecf124276f9764d091f0709410b64b68d6e011ed352ece72e8d265e | ACCEPT AS CLIP |
| 48 | 41a1328bb8c71605589b91f84c5142072fe2b6be0d8e5b860ebf1bc2d0248c5d | ACCEPT AS CLIP |
| 49 | dcddc754a9c835b2046674159bb7372b0721209b78f76f2f9abf6b8d61616e3e | SEND BACK |
| 50 | af269231f547695ec9d8261be140d107073e4fac7c756e2b4bf0dc2f7d26b1ec | ACCEPT AS CLIP |
| 51 | 7b24144e0dc906f376c372c483fb04683a82efee4b2a044928f5ed9ec15fed9b | ACCEPT AS CLIP |
| 52 | b4a71bdfa128a0c7b155c742ff63696d1cdc6c119be45be1ba288de737753ae7 | ACCEPT AS CLIP |
| 53 | 01c2021241bacf32b22974214581a68dbd9f9ed8f8f60541352d148a1ace20ee | ACCEPT AS CLIP |
| 57 | 8d5d2a72e9884dcbb82dc577bc7579b336e471daba6da15b6d3f1bef8bc14e71 | ACCEPT AS CLIP |
| 64 | a05cf9e72eec74fd11b856ce8b0a6461a3133cc7a8e37cbaed06ab0738db4e94 | ACCEPT AS CLIP |

## Checks all twelve pass

- Each hash matches the one given for review. Full decode with no error. Frame counts equal `edl-v22-master.json`
  (196, 267, 115, 156, 306, 234, 362, 382, 238, 91, 82, 196). H.264, yuv420p, BT.709, 24 fps, 1920x1080.
- No isolated jump or identical consecutive frame found. No empty first frame.
- No text in or near the emblem box. The text seen is inside title-safe.
- No label seen arriving ahead of the spoken phrase it belongs to by more than the fade allowance.
- Motion agrees with the case named: Earth turns east in 44, 47 and 51; it holds in 45, 46, 48, 50, 52 and 53. The
  Moon moves prograde. The bulges sit on the Moon line in 45 and 46, and trail it in 48 and 57. The satellite laps
  eastward in 50.

## Send backs

### Shots 44 and 45: the "coast" marker is in the open ocean

The marker is drawn at 28° N, 130° W, in the Pacific, about 1,100 km from any coast by the clip's own water mask. Shot
45 labels it "coast" with a leader, and es10 asks for "a coast marker fixed on the ground". The replaced shot 45 had its
marker on land.

Smallest fix: `MARK_LAT = 55.0` in `master-v22c/scripts/s_moon.py` (the Alaska and British Columbia coast on the same
meridian, so the screen angle and the tide timing do not change). Render 44 and 45 again, and check the leader and the
Moon's path on 45. Both need their new hashes reviewed.

### Shot 49: "not to scale" has been dropped

"altitude 35,786 km" stands beside a ring drawn about 2.2 Earth radii from the centre; the true figure is about 6.6. No
frame sampled says the picture is not to scale. The replaced clip did, and the note now appears suddenly at the cut to
50.

Smallest fix: in `shot49` of `s_sat.py` add
`text(img, "not to scale", 1092, 130, 48, NOTE, ease(t, 2.0, 2.5), align="right")`. That place is empty in this clip.

## The two questions asked

- **Shot 45, frames 0 to 64, and shot 46, frame 0, under a third of the frame.** They look right as picture. The globe
  is large and clear (about 70 per cent of frame height at the start of 45), sits right of centre to leave room for the
  labels that follow, and grows smoothly. I would not change them. I did not run the frame-share measure.
- **Globe look, 48 to 52.** The glossy saturated blue and the wide glow are gone, and no highlight clips. 49 to 53 match
  one another and are close to shots 59, 61 and 64 in colour and cloud, though somewhat darker and a little bluer. 48 is
  darker again, like the other cloudless pole views. None of this blocks.

## Notes, none blocking

- **45.** "about every 13.7 days" arrives with "about" (frame 197); the figure is spoken at 216. The Moon passes across
  the "coast" leader line, not across any text.
- **44 to 45.** The globe jumps far to the right at the cut; the case tag changes with it.
- **48.** "exaggerated" has no leader and stays at the left while its wedge moves to the bottom; only the colour links
  them.
- **51.** The end of "million years" lies about 40 px over the globe's dark limb. It reads. A small move left of the
  globe or the line would clear it in any later render.
- **53.** The question stands whole for about 1 s (ruled open, M12).
- **57.** "direction only" is up for about 1.5 s, slightly under its reading time. The dashed orbit is cut by the top and
  bottom of the frame, as in 46.
