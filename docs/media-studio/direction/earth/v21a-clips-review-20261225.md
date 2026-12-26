# Earth version 6, maker A's seven clips: independent clip review (25 December 2026)

Reviewer: a Claude model (Sonnet 5.6) that did not make these clips; it cannot watch in real time or hear.

This rests on
decoded frames (stills and strips at full size and at 390 px wide, the cuts into and out of each shot), frame-difference
and motion measurements, the captions v7.6, the word times of `timing/timing-v7.json`, contract v14 and the v6 direction.
The maker's note was read after the views were formed. Nothing was built, committed or paid for. A passing row is a clip
review only: not acceptance of the film, factual verification or rights clearance.

T = `production/audiovisual/earth-stops`. Compared with `T/master-v20/media/private-master-v20.mp4`. All seven file
hashes and frame counts match `T/master-v21a/inputs/picture-fixes.json`.

## Verdicts

| Shot | Verdict | Clip sha256 |
|---|---|---|
| 2 | **SEND BACK** | `d57d7ef31d65518e20ad757359eee7f2b13835fc21c5d92fdf10a34ec357a265` |
| 6 | PASS | `67707719635164f7fb40b6834776c9e9facd957b70217bde01764b7ffc0b764e` |
| 7 | PASS | `8ea5635c3b6037bf29bbff58c8618d965162a00570ba14e60742102d78e2d6b3` |
| 9 | **SEND BACK** | `8f0217d1486ca690bc9e1424c2c648d1ecec28f51bad7e2596cfaf1d997d2402` |
| 17 | PASS | `901bb903b62a821c8bdab22d65583c0a1467ca65029c706b325744b8b2cb0e69` |
| 54 | PASS | `aaa8cba038906c28df9390684e338317db815d68d14f48015571f3599d885f1c` |
| 55 | **SEND BACK** | `c7bf76a078a7676c4dced04750bce600e4834cd9217b02af2ef777aeebdb7710` |

Common to all seven: no on-screen text lies in the emblem's place (measured on v20 at x 1766–1871, y 48–157); no flash,
jump or frame-difference spike; text is complete. At 390 px the main labels read. Shot 2's small "(schematic)" lines are
very small there, as before.

## Shot 2: SEND BACK

Better: the thin line person replaces the stick figure; the cuts from shot 1 and into shot 3 are clean.

Worse: the new fade (frames 95–106) removes the proof that air and sea keep going. The solid east arrows are at full
strength only on about frames 90–96 and gone by 102; in v20 they stay through frame 106. The labels start to fade at 96,
while "do not" is being said (frames 89–107).

Smallest fix (`shot02.py`): start the fade at frame 100 or 101 instead of 95. This still fixes W05.

## Shot 6: PASS

Clearly better: a real globe with the ground still and cloud going east, in place of the toy box on a brown plain.
Shot 5 to 6 and 6 to 7 continue (mean cut difference 8.6 and 5.7 levels; same place, same cloud phase). The bus stops
as "brakes" begins and the passenger dot carries on to the right. No ghosting or warping seen.

Recommended, not blocking:
- The white arrow pointing west (frames about 104–140) is unnamed. Label it "force", so it cannot be read as motion.
- The "air" and "sea" arrows move at 3 degrees a second, half the cloud rate under them. Use 6.
- The passenger's lurch shows for under a second before the fade at frame 247 takes it, while "brakes" is still being
  said (to about frame 260). Start that fade at about 252.
- A few hard round white cloud spots over the Sahara late in the shot (they move with the cloud, so they are map cells,
  not a fit error).

## Shot 7: PASS

Clearly better: no dark blocks over the globe, one large figure, one foot line. "1,674 km/h", "Up to" and "at the
equator" agree with the words. The east arrow is right. The cloud rate measured and coded (6 degrees a second, about
1,440 times) agrees with "about 1,400×", which es03 requires here.

The removed words: what remains is honest but thinner. Contract v14 does **not** require "a live view or" or "cloud
drift: time-lapse illustration, not a model" on this shot. es03 asks for "air, illustrative" at shot 05 (kept) and the
rate at shot 07 (present); "rendered ... not a photograph" covers the live-view point in substance. But "illustrative"
is on screen only on frames 36–85, and the rate appears later (from 124) with no such word. Recommended: add
"clouds illustrative" beside the rate, as a second foot line if one line will not fit.

The cut to shot 8 (unchanged) jumps from the close globe to a small one, as it does today in kind; it is not this
clip's fault, but the passage 5–8 still breaks "keep place and size" there.

## Shot 9: SEND BACK

Better in every other way: real globe, thin line car, boulder and person, no faces, equal arrows, "same starting speed".

The defect: the three icons slide at 2.4 degrees a second while the cloud on the same globe, which the film has just
called the air, goes at 6. Near the middle of the globe that is about 2.2 against 5.4 pixels a frame. The car visibly
falls behind the air, although both start at the ground's old speed.

Smallest fix (`shots_close.py`, `shot09`): `here = lon + 6.0 * (t - t0)`. By the maker's projection all three stay on
the near face to the last frame. Then re-check the person's arrow against the "east" key.

## Shot 17: PASS

Slightly better: the two equator arrows now fade in whole instead of growing from dots. Otherwise the picture matches
v20. Directions are right (surface and top arrow go east, centrifugal arrows outward). "about 22-hour day" still sits
tight on "continents shown as today", as before.

## Shot 54: PASS

Clearly better: a lit globe with cloud replaces the flat one, and line icons replace the toy inset. The ground does not
move; cloud and all arrows go east; labels arrive with their words ("ground: stopped" 16, figure 138, core arrow 300,
"back to the rock" 318). No smearing or warping.

**es13 "panel":** I judge the row met. The tag "Case 1: the ground stops" heads one grouped column that holds only case
1; no answer is mixed. The word "panel" is not met if it means a backing box, so the next contract version should say
what is meant (below).

Minor, not blocking: the globe's cloud moves only about 0.2 pixels a frame (hard to see); the two light arrows on the
globe have no name; "1,674 km/h" stands without "up to", as in v20 (the words say it).

## Shot 55: SEND BACK

Clearly better than the flat rings, and the first case is right: rock and sea round together and the rock keeps its
bulge in the second.

1. **Wrong end shape.** In the faster collapse the sea ends taller than it is wide: outer radius 1.040 at the equator and
   1.090 at the poles in `shots_recap.py`, and it shows as a slightly upright outline. With no spin the sea cannot stand
   higher at the poles than at the equator over a bulged rock. Fix: end at 1.04 and 1.04 or flatter
   (`B_state` polar term `rc + 0.095 + 0.085 * v`). The water still piles to the poles.
2. **Tag box too wide.** `lib.case_tag` draws the "Case 1" width, so about 140 px of empty box follows "Case 2: a slow
   fade", unlike every other case 2 tag. Fix: size the box from the text.
3. **"rock" sits half on the orange core.** Move it into the brown band (`ra * 0.77` instead of `ra * 0.62`).

Recommended: the first 30 frames are all but still (the dial starts at 0.5 s); start it at frame 0. The dissolve between
the two cases, where the dial jumps back to full, reads acceptably as a new case.

## Contract wording for a new version

Only es13, items 2 and 3 (shots 54 and 55 carry no boxed card). Replace "The panel 'Case 1: the ground stops' with ..."
and "The panel 'Case 2: a slow fade' with ..." by:

> Under the corner tag '<case name>', which alone heads that case's answer (no backing card is required), ...

with the rest of each item unchanged. A frozen version is not edited.

## Retest of shots 2, 7, 9 and 55 (same day, after commit 7323cf88)

Same method on the four fixed clips: decoded frames (stills, full-size crops, 390 px), frame differences and the cuts in
and out. All four hashes match `picture-fixes.json`; each decodes to its frame count (107, 226, 185, 216), with no
frame-difference spike. Still not watched in real time or heard. The verdicts above for these four refer to the replaced
files.

- **Shot 2: PASS.** The fade now starts at frame 99. The eastward arrows are at full strength to about frame 100, stay
  visible to 103 and are gone before the cut; the cut into shot 3 is clean (1.11 levels). This is one frame earlier
  than I asked for, and enough.
- **Shot 7: PASS.** "clouds illustrative, about 1,400× real speed" is now on screen with the rate, as a second foot
  line; it is complete and reads at 390 px.
- **Shot 9: PASS.** The icons now keep pace with the cloud under them (car about 5.2 pixels a frame; cloud matched at
  4.8 to 5.8 nearby), and stay on the globe's near face. Minor: late in the shot the person's arrow passes close under
  the "east" key, without touching it.
- **Shot 55: PASS.** The faster collapse now ends with a round sea over the bulged rock (1.04 and 1.04), the tag box
  fits its words, and "rock" is in the brown band (in the last frames its "k" reaches the edge of the thinned sea and
  stays readable). The dial starts at once.

The recommendations for shots 6 and 54 and the es13 wording above stand; none blocks.

## Clips accepted

| Shot | Clip sha256 | Verdict |
|---|---|---|
| 2 | 29c23f79402ddee1c8be5a701e0b42ded5727a00a3c8785a0858de87b0ff2d1b | ACCEPT AS CLIP |
| 6 | 67707719635164f7fb40b6834776c9e9facd957b70217bde01764b7ffc0b764e | ACCEPT AS CLIP |
| 7 | dca6c49f6cc10d8363f78ddb5b12d8e3523af258fc6e598c1a42acd34dbde0b2 | ACCEPT AS CLIP |
| 9 | c58600610c896194b25ec58cc7eec404d56d5336874606b6a1ed96438bf0a993 | ACCEPT AS CLIP |
| 17 | 901bb903b62a821c8bdab22d65583c0a1467ca65029c706b325744b8b2cb0e69 | ACCEPT AS CLIP |
| 54 | aaa8cba038906c28df9390684e338317db815d68d14f48015571f3599d885f1c | ACCEPT AS CLIP |
| 55 | 6ada145812fbea07d8660ab8dc820f0d266e5252485bb1f73e2978241d0f08ee | ACCEPT AS CLIP |
