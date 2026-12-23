# The Selfish Giant: shot bible for the proof shot f01s010-4

Version 1, 22 December 2026. Workstream WS-A5 (root's creative direction). Written by the creative-direction
agent of the coordinating session, from the files cited below. This is direction: it is not a contract, not a paper
edit approval, not an acceptance of any picture or sound, and it authorises no generation and no spending. The maker
of the proof (Codex's lane, `production/audiovisual/the-selfish-giant/**`) executes it; a reviewer who did not make
the proof judges it; the person who wrote this page may not approve the result.

Authority for the shot: the owner's message of 22 December 2026, `docs/media-studio/OWNER_AMENDMENTS_20261222.md`
section V, part 3 ("Direct the Giant's change of heart in one coherent shot", nine beats, the silent-viewing test), with
root's readings in sections W ("the lift proof for The Selfish Giant on compute that costs nothing") and AA (reference
freeze and silent viewing run through the FV-1 pipeline).

Every statement about the present state is marked **VERIFIED** (I read the file named) or **ASSUMED** (design
judgement or something I could not check). Numbers that come from a recogniser are marked PROVISIONAL.

---

## 1. What the shot is

One locked camera. A crying child stands under a snow-loaded tree. An enormous open hand is laid on the snow behind
him and waits. He looks at it, backs onto it and sits. The hand lifts him and sets him on the bough. The bough takes
his weight and nods. The nod shakes the snow off. Where the snow was, the wood is in bud, and the buds open. A bird
comes to the blossom and sings, and only then does the score begin.

The meaning the viewer must take away without sound: **the hand that could have seized the child offered itself
instead, the child accepted, and the tree flowered because the child was put into it.** Every beat below exists to
make one link of that chain visible. Nothing in the shot happens "by magic": each event is caused by the one before.

The shot is the first of two that make the proof. The second, f01s010-5 (the embrace and the kiss), is planned in
section 10 only as far as the cut between them needs.

---

## 2. The words, and the clocks

### 2.1 Wilde's text carried by the proof

Source: `production/audiovisual/the-selfish-giant/plan.json`, scene 10 (**VERIFIED**; the scene text matches the
unit texts in `film/film-01/timing.json`).

Unit f01s010-004, carried whole by this shot:

> And the Giant stole up behind him and took him gently in his hand, and put him up into the tree.

Unit f01s010-005, first two clauses carried by this shot:

> And the tree broke at once into blossom, and the birds came and sang on it,

Unit f01s010-005, remainder, carried by the next shot (f01s010-5):

> and the little boy stretched out his two arms and flung them round the Giant’s neck, and kissed him.

The narration plays exactly as recorded: no word cut, no pause shortened or lengthened, no speed change, no padding
(the proof draft's rule, `prove/proof-f01s010-4-draft.json` on Codex's branch, **VERIFIED** as a draft that is not
frozen). The picture is built to the voice, never the voice to the picture.

### 2.2 Which clock the timings use

Four clocks exist for this title and they are not interchangeable.

| Clock | What it measures | Used here |
|---|---|---|
| **P** (proof window) | seconds from sample 1,396,426 of the decoded take `f01s010.mp3` at 44.1 kHz; the window is samples [1,396,426, 2,565,233), 26.50356 s; Codex's boundary candidate `prove/unit-boundary-candidate-20261218.json`, status CANDIDATE ONLY (**VERIFIED**) | **every timing in this page** |
| **T** (take) | seconds from the first decoded sample of `f01s010.mp3` (sha256 `9eeb4785ee7e95aa25c5048d5ff1a06de0881a6dd48179bdbea49fdc85458220`, 80.56 s) | T = P + 31.665 |
| **H** (historical film) | the 15-take, 103-unit presentation whose last unit ends at 909.84 s; scene 10 starts at 550.560 (`timing-reference.json` of the recovery kit and `film/film-01/timing.json`, **VERIFIED**) | H = P + 582.225 |
| **Alternate reading** | the private 11:19.54 alternate cut with different speech | **not used; no arithmetic maps it to P, T or H** |

Frame numbers are at 24 fps, counted from the shot's first frame: frame = round(P x 24). Frame 0 is P 0.000
(T 31.665, H 582.225).

### 2.3 How firm the word times are

The word onsets come from `docs/media-studio/supervision/gemini-exchange/sg-source-units004-005-audio-20261218-v1/word-times.md`
(**VERIFIED**). They are a recogniser's onsets on a 0.08 s grid, not a forced alignment and not a listening test;
no person has yet listened to this take in this window (**VERIFIED**: `summary.md` in the same folder). So:

- a beat anchored to a **silence boundary** (measured from the audio's energy) is good to about one frame;
- a beat anchored to a **word onset** is PROVISIONAL to about two frames either way until Codex publishes the
  word alignment (root's next action 1 in `docs/media-studio/WORKSTREAMS.json`, WS-B1).

The historical unit boundary between 004 and 005 (H 591.050, P 8.825) falls inside the spoken clause "put him up into
the tree" by these onsets (PROVISIONAL). It must not be used as a cut or as a clip join.

Words and silences in the window (P seconds; PROVISIONAL onsets, measured silences):

| P | Word or silence |
|---|---|
| 0.000 to 0.815 | silence (tail of the pause after "...did not see the Giant coming.") |
| 0.815 | And (the Giant stole up behind him: stole 1.80, behind 2.76, him 3.56) |
| 3.570 to 4.379 | **silence** |
| 4.38 | and took (4.52) him (5.00) gently (5.32) in his hand (6.68) |
| 6.965 to 7.732 | **silence** |
| 7.73 | and put (7.80) him (8.28) up (8.60) into (8.92) the tree (9.56, ends 9.855) |
| 9.871 to 11.134 | **silence** (Codex's join marker, sample 1,859,582, is P 10.502) |
| 11.135 | And the tree (11.48) broke (12.04) at (12.68) once (12.92) into blossom (13.72, ends about 14.34) |
| 14.341 to 15.030 | **silence** |
| 15.03 | and the birds (15.33) came (15.89) and sang (16.37) on it (ends about 17.17) |
| 17.166 to 17.875 | **silence**; the cut to f01s010-5 is at P 17.500 |
| 17.875 to 25.795 | and the little boy stretched out his two arms (19.09 to 21.4) and flung them round the Giant's neck (22.05 to 24.67), and kissed him (25.09 to 25.80) |
| 25.795 to 26.504 | silence; end of window |

---

## 3. Length, and the two house rules it meets

Shot f01s010-4 runs P 0.000 to 17.500: **420 frames, 17.5 s**. f01s010-5 runs P 17.500 to 26.500: 216 frames. The
window is 26.50356 s, which is 636 frames and 3.6 ms; that remainder is conformed by Codex at the window's tail
without stretching anything (request C-5 in the handoff).

Two rules of `skills/earnalism-audiovisual/references/film-recipe.md` (**VERIFIED**) bear on a 17.5 s shot. I am not
entitled to waive either, so this is how the shot is offered to them:

- **R2** allows a shot up to 12 s for a performed action, and `plan-shots` refuses a longer one. The owner's nine
  beats, on the narration as recorded, take 17.5 s. In the shot plan the shot is therefore two rows that share one
  camera and are joined on a held pose: **4a** = frames 0 to 243 (10.17 s, the approach, the trust and the lift) and
  **4b** = frames 244 to 419 (7.33 s, the bough, the snow, the blossom, the bird). To the viewer there is no cut.
  Whether a same-camera continuation satisfies R2 or needs a recorded exception is root's paper-edit decision with
  an independent reviewer (R11); this page asks for it and does not assume it.
- **R12** allows one native-motion shot per scene unless the owner overrides. The proof needs two (4 and 5). On a
  legacy Wan route that is the owner's `--allow-wan-over`; on the reference-v1 route native Wan clips are refused
  and hosted motion is capped at one shot in ten. Which rule governs depends on the route, which is not yet named
  (handoff request C-1).

R1 (no stretch over 6 s without a new subject, action or composition) is met by action, not by camera: a new event
begins at least every 2.6 s throughout (section 4).

---

## 4. Beat sheet

Nine beats, in the owner's words and order. Times are P seconds; frames in brackets. "Read" is what a viewer with the
sound off must understand at the end of the beat.

### Beat 1. The hand stops. P 0.000 to 4.380 [0 to 105]

| P [frames] | What moves |
|---|---|
| 0.00 to 0.82 [0-20] | Nothing new. The boy stands under the bough, three-quarter front to camera, facing the tree, fists at his eyes, shoulders hitching twice (about 0.9 s apart). The Giant is already down on his right knee behind him at frame left, bowed over, right hand open, palm up, a hand's breadth above the snow, low at frame left beneath his bowed head. Wind from screen right moves the boy's curls and hem. |
| 0.82 to 3.33 [20-80] | The hand travels about 1.3 m toward the boy, skimming 10 to 15 cm above the snow, **palm up from its first frame**. Fastest about 0.75 m/s at frames 40 to 50; slowing from frame 56. In the last ten frames it lowers until its back rests on the snow: the snow compresses 2 to 3 cm and a small ridge is pushed up ahead of the knuckles. Only the arm moves; the Giant's body does not shift and he holds his breath. |
| 3.33 to 4.38 [80-105] | **Stillness.** The hand does not move by a pixel. Fingers relaxed, slightly spread, slightly curved, fingertips 5 to 10 cm behind the boy's heels and a little toward camera. The narration is silent from frame 86. The boy still cries (one hitch at frame 90). |

Read: a hand big enough to carry the child has been laid open on the ground beside him and is waiting. It is not
reaching for him.

### Beat 2. The child trusts him. P 4.380 to 5.500 [105 to 132]

| P [frames] | What moves |
|---|---|
| 4.38 to 4.85 [105-116] | The boy lowers his fists and turns his head and shoulders over his camera-side shoulder, down to the hand. His face passes through the lens: we see it the whole time. |
| 4.85 to 5.17 [116-124] | **Held look (key pose K2).** He looks at the open palm. One visible breath: the shoulders drop, the sobbing stops. He looks at the hand and its cuff, **not up at the Giant's face**. |
| 5.17 to 5.50 [124-132] | His eyes go from the hand up to the bough he could not reach, and back to the hand. |

Read: he has seen the hand, he is not afraid of it, and he understands what it is for. Three looks: hand, bough, hand.

### Beat 3. The palm receives the child's weight. P 5.500 to 6.965 [132 to 167]

| P [frames] | What moves |
|---|---|
| 5.50 to 6.10 [132-146] | He takes two small steps backward onto the hand: heels onto the fingers, then the finger bases. |
| 6.10 to 6.50 [146-156] | He sits down on the palm, knees up, feet on the finger bases, facing the tree, his back to the Giant. |
| 6.25 to 6.60 [150-158] | **The palm yields.** The hand sinks a further 1.5 to 2 cm into the snow and squeezes a lip of snow out at its edge; the pad of the palm dimples under him; the four fingers part by a finger's gap; the wrist gives a few degrees. A hand that feels weight, not a tray. |
| 6.50 to 6.97 [156-167] | The four fingers curl up in front of his shins like the prow of a sledge, and he takes hold of two fingertips, each as thick as his forearm. The thumb rises at his camera-side hip and stops 3 to 4 cm from him: a rail, not a grip. "in his hand" lands here ("hand" at frame 160). |

Read: he got on by himself; the hand took his weight and then closed just enough to keep him safe. Not a fist, not a
cage: he stays fully visible from the camera side.

### Beat 4. The Giant carefully lifts him. P 6.965 to 9.000 [167 to 216]

| P [frames] | What moves |
|---|---|
| 6.97 to 7.22 [167-173] | Anticipation in the narration's silence: the cuff shifts as the forearm takes the load, the hand rises 2 cm and pauses for two frames. Loose snow drops from the underside of the hand. **The hand-shaped hollow stays in the snow for the rest of the shot.** |
| 7.22 to 9.00 [173-216] | The lift. The palm's surface rises from about 0.14 m to about 1.49 m and travels about 0.7 m toward the tree, on a shallow S-shaped arc: first straight up to clear the snow, then up and across, then a nearly level final approach. Ease in over 12 frames; fastest about 1.3 m/s around frames 190 to 196 (for a figure of his size, the pace of a man moving his hand at under half a metre a second); ease out over 16 frames; under 0.25 m/s for the last 8. The palm stays level within 5 degrees. The elbow leads and the shoulder follows; the Giant's bowed torso rises by about 10 degrees. |
| within it | The boy's curls and hem lag two or three frames behind the motion and settle. Around frames 192 to 198 he glances down once at the ground leaving (wonder; mouth closed or just parted, never a scream), then his eyes go to the bough coming toward him. His feet stay on the finger bases; no limb hangs below the hand. |

Read: he is carried, slowly and level, by something strong that is being careful. "put him up" lands in mid-rise
(frames 187 to 206).

### Beat 5. The child settles onto the branch. P 9.000 to 10.170 [216 to 244]

| P [frames] | What moves |
|---|---|
| 9.00 to 9.25 [216-222] | Docking. The fingers straighten and the fingertips come to rest **on top of the bough** at its fork: the hand is a bridge from palm to wood. The bough does not dip; if anything the fingertips steady it. |
| 9.25 to 9.83 [222-236] | The boy shifts forward off the palm, over the fingers, onto the bough: one hand takes the upright limb (frame 224), his seat slides onto the wood (frames 226 to 234), the other hand takes the limb (frame 236). His seat touches wood on the word "tree" (frame 229). |
| 9.83 to 10.17 [236-244] | **Held pose (K3).** He sits on the bough, both hands on the limb, bare feet hanging about 1.2 m above the snow. The Giant's fingertips are still on the bough beneath and behind him, carrying part of the load. |

Read: he moved from the hand to the tree himself, and the hand has not let go yet.

### Beat 6. The branch responds to his weight. P 10.170 to 11.920 [244 to 286]

| P [frames] | What moves |
|---|---|
| 10.17 to 10.58 [244-254] | The fingers slide out from under him; the hand lowers 18 to 20 cm and stays there, open, palm up, directly below him. It remains there to the end of the shot. |
| 10.42 to 10.75 [250-258] | **The bough dips** as the hand gives up the load: 7 cm at his seat, 12 cm at the tip. The whole slender crown leans about 2 degrees toward him. He drops with it: his hands tighten, his shoulders rise, his curls lift. The Giant's open hand jumps up 3 to 4 cm by reflex and stops short of touching him. |
| 10.75 to 11.17 [258-268] | Rebound to about 3 cm above the loaded rest position. |
| 11.17 to 11.54 [268-277] | Second, smaller dip, about 1.5 cm. |
| 11.54 to 11.92 [277-286] | Stillness, with the bough resting about 3 cm lower than it stood unloaded. |

The motion is a damped spring: about 1.25 cycles a second, each swing about 40 per cent of the one before, two
visible swings and no more. Read: the tree has felt him. This is the hinge of the shot: everything after it is the
tree's answer.

### Beat 7. Snow falls. P 10.750 to 13.330 [258 to 320]

Snow falls only because the wood moved. Until frame 258 **no snow is in the air anywhere in the frame**.

| P [frames] | What moves |
|---|---|
| 10.75 [258] | At the lowest point of the dip the snow cap on the loaded bough cracks where the bough flexes and slides off both sides. |
| 10.92 to 11.46 [262-275] | The bough's own twigs shed, working outward from the boy to the tip. |
| 11.17 to 11.67 [268-280] | The rebound flicks the snow off the side shoots above him. A dusting lands on his curls and shoulders; he flinches once and looks up. No clump strikes his face. |
| 11.33 to 12.50 [272-300] | The rest of the crown sheds as the tree nods, the last and largest slab leaving the top on "broke" (frame 289). |
| to 13.33 [320] | Everything has landed; the hanging powder is gone by frame 336. |

Clumps fall under gravity: about 13 frames from the bough (1.5 m) to the ground, about 18 from the crown. They leave
pits in the snow that stay. Some land on the Giant's sleeve and in his open palm and stay there. Read: the child's
weight shook the winter off the tree.

### Beat 8. Blossoms appear. P 11.170 to 14.580 [268 to 350]

| P [frames] | What moves |
|---|---|
| 11.17 to 12.68 [268-304] | **Buds are revealed, not conjured.** Wherever snow has left the wood, the bark is dark and wet and carries swollen buds. They are visible for more than a second before any opens. |
| 12.68 [304] | The first bud opens on the twig beside the boy's hand, on "at once". |
| 12.68 to 13.25 [304-318] | The opening runs along his bough in both directions, outward to the tip and inward to the trunk, at about 1.2 m/s. |
| 13.25 to 14.58 [318-350] | It climbs the crown. By "blossom" (frame 329) more than half the visible tree is in flower. Complete at frame 350. |

Each flower takes about 16 frames: the bud swells (4), splits (3), five petals unfold (6), and settle (3). Blossom on
bare wood, no leaves. The branch structure stays readable through the flowers; they never fuse into a flat mass.
The wave starts at the child and spreads from him: that is how a silent viewer learns the cause. Read: the tree
flowered from the place where he sits.

### Beat 9. The bird and the music answer. P 14.341 to 17.500 [344 to 420]

| P [frames] | What moves, what sounds |
|---|---|
| 14.45 [347] | In the narration's silence, a bird's two-note call from off screen right. The first living sound of the shot. |
| 14.45 to 14.83 [347-356] | The boy turns his head toward the sound. |
| 14.83 to 15.17 [356-364] | **Held pose (K5):** full blossom, no petal in the air, the boy looking up right, the Giant's hand open below him. |
| 15.03 [361] | **The score enters**, very quietly, taking up the bird's two notes (section 8). The bird came first; the music answers the bird. |
| 15.17 to 15.89 [364-381] | A linnet flies in from the top right in the bounding flight of a finch (three bursts of wing-beats) and lands on a twig about 35 cm above and to the right of the boy's head, on "came". The twig dips 2 cm under it and bobs twice: the big dip of beat 6, repeated small. |
| 16.00 [384] | It folds its wings. |
| 16.37 to 17.17 [393-412] | It sings: beak open on "sang", throat moving, tail flicking. The first loose petals begin to fall after frame 366, a few at a time. |
| 16.83 to 17.46 [404-419] | The boy's head turns from the bird, down and left, toward the Giant's face: the first time he looks at him. The cut to f01s010-5 is on this look. |

Read: life has come back to this one tree, and the child is about to turn to the one who put him there.

### What the Giant's face does

He is bowed over the child throughout, eyes on him. Beats 1 to 5: brows drawn, mouth shut, breath held (no vapour
from frame 56). Beat 6: eyes widen at the dip (will it hold?). One long breath out, visible as vapour, at frame 280.
Beat 7: he blinks when snow lands on his sleeve. Beats 8 and 9: the brow lifts, the mouth comes open a little, the
shoulders drop. No broad smile in this shot; the smile belongs to the embrace. His head stays within about 10 cm of
its position after frame 216. His left hand rests on his raised left knee, five fingers visible and still, for the
whole shot.

### The held poses

Five poses in which nothing travels, so that a route which builds the shot from several native clips can join them
without a visible seam, and so that a reviewer can check anatomy on a still frame:

| Pose | P [frames] | Picture |
|---|---|---|
| K1 | 3.33 to 4.38 [80-105] | hand stopped, open, on the snow; boy crying |
| K2 | 4.85 to 5.17 [116-124] | boy looking down at the hand |
| K3 | 9.83 to 10.17 [236-244] | boy seated on the bough, fingertips still under him |
| K4 | 11.54 to 11.92 [277-286] | bough at rest, hand open below, snow still falling from the crown |
| K5 | 14.83 to 15.17 [356-364] | full blossom, boy looking up right, no petal or bird in frame |

K2, K3 and K5 straddle frames 120, 240 and 360, where a chain of 121-frame clips would join (**ASSUMED** route; the
chain arithmetic is `film-recipe.md`'s). K4 contains falling snow and is a review pose, not a join. If the route is
different, the poses still stand and the joins move to wherever that route needs them, but only onto a held pose.

---

## 5. Physical rules

These are the rules a reviewer checks frame by frame.

1. **Scale.** The Giant is three times a grown man's height (`specs/world-bible.json`, **VERIFIED**): about 5.25 m.
   His hand is about 0.57 m long and 0.30 m across the four fingers; a finger is about 7 cm wide. The boy is about
   1.0 m tall. So: the boy standing is one and three-quarter hand-lengths tall; his head is two finger-widths wide;
   his whole hand is the size of the last joint of the Giant's thumb; seated on the palm, the curled fingers reach
   his shins and the thumb reaches his hip. These ratios hold in every frame.
2. **Contact.** The boy's feet press prints into the snow, and his earlier prints circle the trunk (Wilde: "he was
   wandering all round it"). The hand presses a hollow that stays. The boy's seat deforms the palm; the palm does
   not deform the boy. Nothing passes through anything.
3. **Support.** From frame 146 to the end the boy is always carried by something visible: the palm, then palm and
   bough together (frames 222 to 250), then the bough. There is no frame in which he is in the air.
4. **Weight.** The hand sinks when he sits (beat 3). The bough dips when the hand lets go (beat 6), not before and
   not later. The twig dips when the bird lands (beat 9).
5. **Order.** Dip, then snow, then buds, then blossom, then bird, then music. No blossom is visible before frame
   268. No bird before frame 364. No music before frame 361.
6. **Secondary motion.** Hair and hem follow the body late and settle. The wind from screen right moves them through
   beats 1 to 5 and dies away between frames 250 and 286; after that the air is still, and only falling things move.
7. **The Giant "stole up".** His body is already in place at frame 0. He does not walk, shuffle or lean into frame
   during the shot. Only the right arm travels.

---

## 6. Camera

- **Locked off.** No push, no glide, no zoom, no rack focus, no handheld drift, no reframing at the join between
  rows 4a and 4b. This also follows the house prompt rule for a native action clip ("static locked-off camera",
  `film-recipe.md`, **VERIFIED**).
- **Field:** that of a 35 mm lens on a Super 35 frame: about 39 degrees wide, 23 degrees high. In an illustrated
  film this means moderate perspective: neither a telephoto flatness nor a wide-angle bulge on the hand.
- **Distance:** about 7.5 m from the boy.
- **Height:** lens at 1.0 m, just above the boy's eye level, tilted up 2.5 degrees. We are in the child's world,
  looking slightly up at the tree and well up at the Giant.
- **What the frame holds at the boy's distance:** 3.0 m high by 5.3 m wide, from 0.17 m below the snow line to
  2.83 m above it. The horizon sits 39 per cent up the frame.
- **Angle:** the line of action runs from the Giant through the boy to the trunk. The camera axis is turned 35 to
  40 degrees off the perpendicular to that line, so that the tree is a little nearer the lens than the boy and the
  Giant is 1.5 to 2 m farther away. The boy and the Giant are both seen three-quarter front; the hand comes from
  behind the boy, as Wilde says, and the viewer sees both the boy's face and the hand he has not yet seen.

**Amendment of 23 December 2026 (narrow; root's ruling after the proof-g retest,
`proof-g-retest-20261223.md`, "Camera").** The camera is locked for frames 0 to 350, the lift included. From about
frame 350, when the tree is in full flower, one slow push toward the pair is allowed, enlarging the picture by at most
8 per cent, ended by about frame 408; the frame is then still to the cut at 420. Nothing else in this section changes:
no pan, zoom, rack focus, drift or reframing at the join of rows 4a and 4b, and where section 10 forbids any camera
movement it is read with this one exception. The locked and the pushed endings still have to be compared in real time
by a person before the push is made final.

**Why it does not move.** The shot is a chain of small physical events measured against fixed things: a 7 cm dip
of a bough, snow leaving a twig, a bud where snow was, a hollow left in the snow where a hand lay. A viewer can
only see those against a frame that holds still. Any camera travel adds parallax larger than the events themselves,
moves the eye away from the cause at the moment of the effect, and turns "the tree answered the child" into "the
picture changed". The stillness is also the Giant's: he is holding his breath, and so is the frame.

---

## 7. Composition, eyelines, continuity

**Layout** (fractions of frame width from the left, and of frame height from the bottom):

| Element | Position |
|---|---|
| Snow line at the boy | 6 per cent up |
| Boy, standing | 58 per cent across; head top 39 per cent up (he fills a third of the frame's height) |
| Hand at rest (beats 1 to 3) | 46 to 56 per cent across, on the snow; forearm entering low from the left |
| Seat on the bough | 70 per cent across, 56 per cent up (1.5 m) |
| Trunk | 82 per cent across, slightly nearer the lens; the bough reaches from it leftward toward centre |
| Giant's head, bowed | 25 to 38 per cent across; 65 to 82 per cent up in beats 1 to 3, rising to 73 to 90 per cent after the lift; about a fifth of the frame's height; his eyes never leave the frame |
| Giant's raised left knee | about 30 per cent across, behind the forearm |
| Open sky and far wall | the top left and the middle band; the garden wall and bare trees behind stay in winter all through |

The bough is low because the tree has bent it down (Wilde, scene 9: "it bent its branches down as low as it could;
but the boy was too tiny"). At 1.5 m it is half a metre above the boy's reach. The crown runs out of the top of the
frame: the blossom fills the upper right and leaves the frame, which is how a tree "breaks" into flower.

**Depth and occlusion.** The forearm passes in front of the Giant's raised knee. The curled fingers pass in front
of the boy's shins; the thumb in front of his hip; nothing covers his face or chest. The tip of the bough overlaps
the Giant's far shoulder. The wall and the trees behind are a fifth to a third lighter and bluer than the
foreground, with thinner line.

**Phone-size truth.** At 1080 lines the boy's face is about 58 pixels high and a Giant finger about 25 pixels wide:
the Giant's five fingers can and must be counted; the boy's fingers cannot be drawn singly at this size and must
read as a small hand with a thumb that does not flicker. The Giant's head is about 215 pixels high.

**Eyelines.** Boy: up right to the bough (beat 1); down left over his camera-side shoulder to the hand (2); bough,
hand (2); bough as it approaches (4, 5); up at the falling snow (7); at the blossom by his hand (8); up right to the
bird (9); down left to the Giant's face (last 16 frames). Giant: on the boy throughout; on the bough at the dip;
on the blossom in beat 8; back to the boy as the boy turns.

**Screen direction.** The Giant's side is the left, the tree's side the right, in shots 3, 4 and 5. The Giant's
approach and the lift both run left to right. The camera stays on the same side of the line through all three.

**Into the shot (from f01s010-3,** "Only the little boy did not run, for his eyes were so full of tears that he did
not see the Giant coming."**).** Shot 3 should be close on the boy, facing right, tears standing in his eyes, with
the Giant arriving small and soft in the left background and sinking onto one knee as the shot ends. Shot 4 then
opens with him already down. In the proof, shot 3 is absent, so shot 4 alone must show whose hand it is: that is
why the Giant's face is inside this frame.

**Out of the shot (to f01s010-5).** Cut at frame 420 on the boy's look toward the Giant. Shot 5 is a closer
two-shot from the same side: lens at bough height, frame about 1.6 m high, the boy on the right turning left, the
Giant's face on the left. The size of the boy roughly doubles across the cut, so it reads as a cut-in and not a
jump. State carried across: the boy seated on the same bough with the same hand-hold; snow dust on his curls; snow
on the Giant's sleeve; full blossom; the linnet on its twig above the boy's right shoulder; the light as at frame
419. At the scale in rule 1 the boy's arms reach round the sides of the Giant's neck as far as the jaw hinge, not
round it. Shot 5 needs its own page before it is made; its own held pose (arms fully stretched, about P 21.4 to
21.7) decides where its clips join.

---

## 8. Light and atmosphere: winter to spring inside the shot

Spring arrives in this shot only on this tree. The rest of the garden turns with the children's return, in the next
unit ("and with them came the Spring"). So the change is local and it is caused.

| P [frames] | Light and air |
|---|---|
| 0.00 to 11.54 [0-277] | **Winter.** Overcast: soft slate-blue light from above, no cast shadows, only the dark of contact under the hand, the feet and the knee. Low contrast; the snow is blue-grey, never pure white. Frost rime on the bark's windward side. Wind from the right until frames 250 to 286. The boy's breath shows as small quick puffs (beats 1 and 2); the Giant's breath is held. |
| 11.54 to 15.00 [277-360] | **The turn.** The cloud thins behind the tree. A warm, low key light grows from the upper right, from nothing at frame 277 to full at frame 360. It touches the boy and his bough first (frames 277 to 302), then the Giant's hand and forearm, then his face (by frame 350). Cast shadows appear for the first time: the bough's shadow across the Giant's forearm, the boy's shadow on the trunk. Lit snow turns warm white with clear blue shadows. No breath vapour after frame 290. |
| 15.00 to 17.50 [360-420] | **Spring on one tree.** Honey-gold key, cool sky fill, blossom carrying the warm colour. The snow beneath the tree darkens and turns wet and glassy in a ring round the trunk; the first drips fall from the twigs. No grass yet. The wall and the far trees are still grey and frosted. |

Palette from the world bible (**VERIFIED**): "winter silver and slate blue" before; "blossom pink and pearl" and
"honey-gold light" after. The blossom here is pink at the heart paling to pearl at the edge, which is Wilde's own
phrase for the peach-trees in scene 1. Wilde does not name the colour of this tree's blossom at this moment
(**ASSUMED** choice); the white blossom, golden branches and silver fruit are kept for scene 14, so that the last
sight of this tree is something the viewer has not seen before.

No glow, sparkle, light rays, lens flare, colour wash over the whole frame, or dissolve between a winter picture and
a spring picture. The change is made of things: snow off, bud out, sun through.

---

## 9. Sound and music

The contract draft's figures apply and are not restated here (voice over everything else by at least 15 dB, score
16 to 18 dB under the voice; **VERIFIED** as draft text). All effects are from sounds with a licence record, or
they are not placed (`sound-cues.md`, **VERIFIED**).

| P [frames] | Sound |
|---|---|
| before 0.00 | The score has already gone out under "Only the little boy did not run". There is **no music from the start of the shot until P 15.03.** |
| 0.00 to 3.33 | Wind, low and broad, no whistle. The boy's crying: small hitching breaths under the voice. The hand's travel is almost silent (he "stole up"): a soft hiss of snow, ending at frame 80. |
| 3.57 to 4.38 | **First silence.** The narration pauses and the wind drops with it. One caught breath from the boy at frame 105. |
| 6.10 to 6.60 | A low squeak of packed snow as the hand takes his weight. Cloth. |
| 6.97 to 7.73 | **Second silence.** Nothing but air. |
| 7.22 to 9.00 | The lift has no whoosh. Cloth, and a few grains of snow falling from the hand. |
| 9.56 [229] | A small creak of wood as he sits, on "tree". |
| 9.87 to 11.13 | **Third silence of the voice, and the loudest thing in it is the tree:** the creak of the bough going down (frames 250 to 258), a lighter creak coming back (268), the hiss of the first snow sliding (258), soft thuds as it lands (from 271). The wind is gone by frame 286. |
| 11.13 to 14.34 | Under "And the tree broke at once into blossom": the last heavy slab landing just after "broke" (about frame 306), then nothing but the first drips of meltwater, irregular, from frame 312. **The blossoms make no sound.** No chime, shimmer, harp run or riser. |
| 14.45 [347] | The bird's two-note call, off screen right, in the voice's silence. |
| 15.03 [361] | **Score in:** solo clarinet, very quiet, answering the bird's two notes, then harp. This is the opening of the third cue of the existing music plan (`specs/music-film-01.json`, "cue-3-spring-returns": "solo clarinet and harp blooming into warm strings", **VERIFIED** as a spec; whether a usable recording of it exists is not verified). |
| 15.89 [381] | Wings, and the tick of the landing. |
| 16.37 [393] | The linnet's song, in step with its beak, under "sang". |
| into shot 5 | The strings open under "stretched out his two arms" and the score **stops** on "and kissed him" (P 24.94), leaving the bird and one breath, then 0.7 s of quiet to the end of the window. That stop is the scene's sound mark (R3: the kiss falls at 70 per cent of the scene). |

The bird is the linnet that sang at the Giant's window in scene 7: the same bird, the same song, returning as a
motif (R8). Wilde's "the birds" is plural; one lands in this shot and others arrive during shot 5.

---

## 10. What must not happen

Anatomy and identity:

- more or fewer than five digits on either Giant hand, a thumb on the wrong side, fused or doubled fingers, a finger
  bending backward, a hand that changes size, a left hand that leaves the knee;
- the boy's hands, feet or face changing shape between frames; extra or missing limbs; his smock changing length,
  colour or neckline; shoes appearing; his hair changing colour or curl;
- either face drifting to a different person, age or expression not directed; the Giant with white or grey hair or
  a shawl (that is the old Giant of scenes 13 to 15); a second child, or a group of children, standing in for the boy;
- the boy growing or shrinking against the hand; the hand drawn large enough to close round him like a fist.

Action and physics:

- the hand moving in from above, grabbing, pinching, scooping, or closing over him; any frame in which he looks
  seized, startled into a scream, struggling or falling;
- the boy floating, sliding without contact, or hanging in the air between hand and bough; the hand or the bough
  passing through him;
- the bough dipping before the hand releases, or not dipping; the bough springing like rubber or wobbling on;
- snow in the air before frame 258; snow falling upward, sideways without wind, or from an already bare twig;
- blossom before frame 268 anywhere on the tree; blossom appearing on the far trees, the wall or the ground;
  flowers popping on in one frame, morphing out of snow, or swelling into a single pink mass; leaves;
- a bird before frame 364; more than one bird in this shot; a bird that changes species, hovers, or sings with a
  closed beak;
- the whole garden turning to spring; green grass; the children visible anywhere in the frame.

Camera, picture and sound:

- any camera movement, zoom, reframing or focus change; a jump or a dissolve at the join of rows 4a and 4b;
- texture boil, line flicker, a redrawn background between clips, a repeated or mirrored background;
- glow, sparkles, rays, magic dust, colour wash;
- any word of the two units cut, slid, stretched, or covered by an effect; music before P 15.03; a musical sting on
  the lift; any text or card on the picture.

The Giant's face is not seen by the boy until the last 16 frames. If the boy looks up at the Giant earlier, the
line "he did not see the Giant coming" is contradicted and the embrace loses its first look.

---

## 11. References: what constrains this shot today

**No reference of the Giant, the boy or the garden is frozen for this title** (**VERIFIED**:
`OWNER_AMENDMENTS_20261222.md` section W; Codex's `selfish-giant-ref/review/recovered-sheets-20261217.json` finds
18 sheets and none clean). A reference is frozen when Codex's FV-1 review of it passes (section AA). Until then
nothing below is a canon picture: these are the candidates the design above was read against, and none of them may
be copied into the shot as it stands.

| Subject | Candidate (path under `production/audiovisual/selfish-giant-ref/sheets/`) | sha256 | State and what it gives or lacks |
|---|---|---|---|
| Giant, prime | `sheets-selfish-giant-redo2-20261216-l1of2/anchor-giant-prime--c2.png` | `5134777a422c1d4a0e3e5d168f1b32692eef6a22644e0f451df2a8764da35d9e` | Not frozen. Gives: brown hair and beard, brown tunic with ribbed cuffs, belt, boots, clean-line flat colour. Lacks: open hands (they are clasped), a kneeling pose, a hand from the palm side. |
| Boy | `sheets-selfish-giant-redo-20261215-l1of3/anchor-boy-default--c1.png` | `2e0eae51dc00bcb310780527295f09e2d6358da04f4d89a3c540fe3c6c2b5f0c` | Conditional identity input, not frozen. Gives: fair curls, long white smock, bare feet, about four heads tall. Lacks: a neutral ground (it shows a room), a seated pose, a back view. |
| Winter garden | `sheets-selfish-giant-redo2-20261216-l2of2/plate-garden-winter-day--c2.png` | `49eb8c73df0cc9dd995366696005b14a6dc9027a4fcb7603ea1d8d9d36bb9262` | Conditional, not frozen. Gives: slender young bare trees about wall height, high grey wall, snow. Lacks: the farthest corner, a three-quarter view, a hero tree. |
| Spring garden | `sheets-selfish-giant-redo2-20261216-l1of2/plate-garden-spring-day--c1.png` | `a1dcfbca283d4b58da571b103f8876a63330db46dee601b9324e223010b16732` | Not frozen. Blossom colour and density only. |

I viewed the first three at full size; the fourth is cited from Codex's review record.

**References this shot needs and the title does not have** (each is a blocker for a faithful proof, handoff
request C-3):

1. the Giant's right hand, open, palm side and back, five digits, with the cuff, at a size where each finger can be
   checked;
2. a scale sheet: the Giant kneeling, bowed, beside the standing boy, in one picture, at the ratios of section 5;
3. the hero tree of the farthest corner in three states: under snow, in pink-and-pearl blossom, and (for scenes 14
   and 15) white blossom on golden branches with silver fruit; one tree, one branch structure, with the low bough;
4. the corner plate at this shot's camera: winter, three-quarter view, the wall behind;
5. the linnet, checked against a real linnet (the scene 7 still is on hold for species, **VERIFIED**:
   `recovery/remediation-matrix-20261218.csv`, f01s007-4).

Once any of these is frozen, the frozen sheet wins over this page wherever they differ in look, and this page is
revised; the action, order, timing and camera here do not change with it.

---

## 12. If the first staging cannot be made

Each alternative keeps the nine beats, their order, their timing against the voice, the locked camera, and section
10. They are ranked: use the first that the authorised route can hold.

**Alternative 1 (preferred fallback): the hand, the boy and the bough; the Giant's face withheld.** Same axis and
angle, camera at 5 m, frame about 2.0 m high (from the snow to just above the bough). The Giant is present only as
his forearm, cuff and hand entering from the left; his knee may show at the left edge. The boy fills half the
frame's height and his face is about 85 pixels high; a Giant finger is about 38 pixels wide. Use it when the
primary staging fails on the Giant's face or identity, or on the smallness of the boy, while the action is right.
Cost: the Giant's own reaction moves entirely to shot 5, and the proof's silent viewer learns whose hand it is only
from the cuff, the scale and the embrace that follows. Question 6 of the viewing test is dropped; question 1 must
still be answered correctly.

**Alternative 2: establish, then hold.** Two set-ups on the same axis. First the primary frame for beat 1 only,
frames 0 to 95 (the Giant kneeling, the hand arriving and stopping), then a cut in the narration's silence at
P 3.96 to the frame of alternative 1, held without a cut from the child's look to the bird (frames 96 to 419). Use
it when alternative 1 fails the viewing test on "who did this", or when the reviewer finds that the withheld face
weakens the change of heart. Cost: it puts one cut inside the owner's nine beats, after the first; the camera is
still the same from the palm receiving his weight through the transfer to the bough and on to the bird, which is
the part the plan packet asks to be held. Because it departs from "one coherent shot", it is root's decision to
record, not the maker's to take.

**Not alternatives:** a card or a caption in place of any beat; a glide or a zoom across a still; a dissolve from a
winter picture to a spring picture; the lift implied by a cut from "hand under him" to "boy in the tree"; the boy
replaced by a group; a second reading of the lines. If neither alternative can be made, the proof is held and the
method is changed, as the owner's FV-1 rule requires after two failures of the same kind.

---

## 13. Three points an independent reviewer must rule on

1. **"The child trusts him" against "he did not see the Giant coming".** Wilde's boy does not see the Giant come,
   is taken gently in his hand, and is not afraid: he kisses him. The owner asks for the hand to stop and the child
   to trust. This page plays both: the boy never sees the approach and never sees the Giant's face before the last
   frames; he sees only the hand, after it has stopped, and gets onto it; the fingers then curl, which is the
   "took him gently in his hand" of the narration. The boy's look at the hand and his two steps are a performance
   added to the text. I judge it an interpretation of "gently" and not a new event; the reviewer applying the
   stories profile's rule against invented plot should say so or say otherwise. If it is refused, the source-literal
   variant is: the boy keeps his fists at his eyes until the palm has slid under his feet and lifted him a hand's
   breadth (frames 132 to 167), then lowers his fists, looks at the hand, and sits. Timing and every later beat are
   unchanged.
2. **Row 4a and row 4b as one shot** (section 3).
3. **The blossom's colour** at this moment (section 8).

---

## 14. Silent-viewing comprehension test

Required by the owner before production expands beyond the proof; run inside the FV-1 pipeline
(`OWNER_AMENDMENTS_20261222.md`, sections V and AA).

**What is shown.** The proof file itself, both shots joined (26.5 s), by its sha256: sound off, captions off, no
title, no description, no context sentence. Once, at normal speed, on a phone held sideways. Then the questions.
After the answers are written, a second viewing is allowed for question 7 only.

**Who may judge.** A person who did not make, plan, direct or review the shot, who has not read this page or any
maker's note about it, and who has not seen an earlier version. Not the director, not root, not the maker. A viewer
is fresh once: a retest after a correction needs a new viewer. The record says whether the viewer already knew the
story. An automated viewer may be given the same file and the same questions first as a **pre-check**: if it fails,
the proof is corrected before a person's first viewing is spent; if it passes, that is recorded as a model's viewing
and is not a pass.

**Questions, asked in this order, answered in the viewer's own words, written down before any discussion.**

| # | Question | Passes if the answer says | Fails if |
|---|---|---|---|
| 1 | What did the big figure do? | He lifted or put the child up into the tree, with his hand, gently or carefully. | It says grabbed, caught, snatched or picked up as a threat; or the tree is not mentioned. |
| 2 | Did the child want to go? How could you tell? | Yes, or he was not afraid; and it cites something the child did (looked at the hand, stepped or sat onto it himself, held on calmly). | The child is called scared, trapped or struggling; or no reason from the picture is given. |
| 3 | What happened to the tree, and what made it happen? | It lost its snow and flowered, **because the child was put in it** (or: when he sat on the branch; or: because of what the big figure did for him). | The change is described with no cause, or put down to the weather, the time passing or "an effect". |
| 4 | Put these in the order you saw them: flowers, snow falling, bird, branch moving. | Branch, snow, flowers, bird. | Any other order. |
| 5 | Was the child ever in danger of falling, or not held by anything? | No. | Yes, or "for a moment", with or without a timecode. |
| 6 | How did the big figure seem at the start, and at the end? (primary staging and alternative 2 only) | Careful, anxious or holding back at the start; relieved, moved or glad at the end. | The same throughout, angry, or frightening. Advisory: a fail is a finding, not a hold. |
| 7 | Did anything look wrong: hands, fingers, faces, sizes, things passing through each other, anything that jumped? | Nothing is named. | Anything is named. Each item is logged with its timecode and checked frame by frame; a confirmed defect is a hold. |

**Pass.** Questions 1 to 5 pass, unprompted, for the viewer of record; question 3's cause is mandatory; question 7
names nothing that a frame-by-frame check confirms. One word of threat in answers 1 or 2 fails the test however
good the rest is: the change of heart was not read.

**Then, sound on** (a separate pass, after the silent answers are sealed): "Did the bird or the music come first?"
(bird); "Was any word hard to hear, missing or covered?" (none); "Where was it most quiet?" (any of the three
silences, or the kiss). This pass does not replace the recorded listen of the take by a person that root's next
actions already require.

**Record** (kept with root's acceptance records, `docs/media-studio/supervision/acceptance/**`): the file's sha256,
the date, the device, who or what viewed it by role, whether they knew the story, the answers word for word, the
result per question, and what was not shown. A pass allows the FV-1 retest; it is not an acceptance of the shot.
