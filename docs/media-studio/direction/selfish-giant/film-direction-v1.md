# The Selfish Giant: film direction, version 1

22 December 2026. Workstream WS-A5 (root's creative direction). Authority: the owner's message of 22 December 2026,
`docs/media-studio/OWNER_AMENDMENTS_20261222.md` section V part 3 (the ten creative priorities), read with sections
W and AA. This page directs; it approves nothing, freezes nothing, and authorises no generation or spending. It is
preproduction: production does not expand beyond the f01s010-4 proof until that proof's silent-viewing test and
FV-1 retest pass (`shot-bible-f01s010-4.md`, section 14).

How to read the marks: **VERIFIED** means I read the named file in this checkout or on Codex's branch
`origin/codex/literary-v2-20261217` (read with `git show`, never checked out). **ASSUMED** means a design choice of
mine, or something I could not check. **PACKET** means reported by the owner's plan packet about the private
alternate reading, which I have not seen or heard. Times are on the **historical clock H** (the 15-take, 103-unit
presentation ending at 909.84 s) unless a line says otherwise. Alternate-reading times are quoted only to identify a
finding and are never converted.

---

## 1. The film in one line, and its spine

A man who owns a garden learns that it was never the garden he loved: it was the children in it. He learns it with
his hand.

**The spine is the Giant's hand.** It drives the children out and bolts the gate (scenes 3, 4). It wipes a hole in a
frozen window to look for a spring that will not come (6). It is laid open on the snow and lifts a child into a tree
(10). It takes an axe to its own wall (10). It lies open on a chair arm for a child to put a flower in (13). It
closes on a sword that is not there, and opens again (15). At the end it lies open under the tree, full of white
blossom (15). The owner's plan packet puts it in a sentence: "a hand that once excluded the children now gives a boy
somewhere safe to stand." Every scene below says where the hand is.

**The rule of this world, which the film shows and never states:** spring is where the children are. A tree flowers
when a child's weight comes onto it; frost returns when the child leaves. The viewer learns this in scene 8 from a
small event at a distance, sees it reversed in scene 10 when the children run, and then sees it close, slowly, in
the proof shot. Without scenes 8 and 10 doing that work, the proof shot is a pretty effect; with them it is the
film's argument.

**Three movements.** Possession and loss (scenes 1 to 4). The long winter and the turn (5 to 10). Longing, age and
return (11 to 15).

---

## 2. The present state, as verified

- Narration: 15 takes, 103 units, 893.04 s of speech plus fourteen gaps of 1.2 s; last unit ends H 909.84
  (**VERIFIED**: `film/film-01/timing.json`, the recovery kit's `timing-reference.json`). `qc/report.json` records
  loudness and peak only and says "listening: unassessed" (**VERIFIED**). No person has passed the performance.
- Unit boundaries were placed by silence nearest an even-rate estimate; 18 of 88 inner boundaries are suspect
  (**VERIFIED**: `docs/media-studio/supervision/literary-assessment-20261218.md`, part 2). Every per-unit duration
  below can move by about a second until Codex's word alignment exists.
- Pictures: the historical plan has 62 keyframes across 15 scenes (**VERIFIED**: `plan.json`,
  `specs/stills-film-01.json`). 22 are on hold (**VERIFIED**: `holds/film-01.hold-1.json`). Codex's
  `recovery/remediation-matrix-20261218.csv` (**VERIFIED**, all 62 rows read) gives every slot either HOLD or
  "conditional still reuse, reciprocal review pending". **No shot, scene or master is accepted.** Both historical
  masters are in no readable store (**VERIFIED**: `recovery/README.md`).
- References: none frozen for the Giant, the boy or the garden (**VERIFIED**: section W of the 22 December
  amendments; Codex's `selfish-giant-ref/review/recovered-sheets-20261217.json`).
- Contract: `prove/contract-v1.json` and `prove/proof-f01s010-4-draft.json` are drafts, not frozen
  (**VERIFIED**). Their scene rows are used below as the current wording of what each scene must and must not show.
- Explanatory cards: **there is none in the repository's plan** (**VERIFIED**: no card in `plan.json`, the stills
  spec or Codex's title paths). The cards the owner's priority 8 refers to are in the alternate reading (**PACKET**,
  `reading-repairs.json` findings SG01, SG02, SG03, SG09). Section 5 lists them.
- Structural defects in the plan's scene division (**VERIFIED**, `plan.json`): the notice is split between scene 3
  ("TRESPASSERS / WILL BE") and scene 4 ("PROSECUTED"); the Tree's line is split between scene 8 ("“Climb up!")
  and scene 9 ("little boy,” said the Tree"); each split has a 1.2 s take gap in its middle.

---

## 3. Rules for the whole film

### 3.1 One garden, one map (**ASSUMED**; needs plates, handoff C-3)

The castle stands on the west side; its door and the Giant's bedroom window face east across the garden. The road
runs along the south wall; the gate and the notice-board are in that wall; the little hole the children creep
through is low in the same wall, east of the gate. The tree of the farthest corner stands in the north-east, as far
from the castle door as the garden goes, and in view from the bedroom window. The stretch of wall the Giant knocks
down is the stretch that carries the notice-board.

Three camera positions are fixed and reused, because the story is told by what changes in a frame the viewer already
knows:

- **G1, the window view.** From the Giant's bedroom window, looking east and down over the whole garden, the
  farthest corner small in the upper right. Used in scenes 6, 8, 9, 13 and 14.
- **W1, the road view.** From the road, at a child's height, looking north at the wall where the notice-board is.
  Used in scenes 3, 4, 5, 7, 8, 10, 11 and 12.
- **C1, the corner view.** The proof shot's camera and its family of closer set-ups, all on one side of the line
  from the castle to the tree: the Giant's side is screen left, the tree's side screen right. Used in scenes 8, 9,
  10, 12, 14 and 15.

Screen direction: the Giant's journeys to the corner tree run left to right, both times (10, 14). The children run
into the garden away from the lens and out of it toward the lens.

The candidate plates show a symmetrical one-point garden with two towers and no corner view (**VERIFIED**: the
winter plate c2, viewed). None of G1, W1, C1 exists as a plate.

### 3.2 Who is who

- **The children are one group the viewer can follow:** six or seven, each with a silhouette and a colour of their
  own, the same faces in scenes 1 to 4 and 8 to 12 (**ASSUMED** number; the candidate group sheets are not frozen).
  Their happiness in scene 1, their exile in 4, their return in 8 and their farewell in 11 are one story because
  they are the same children. Scenes 13 and 15 have other, later children: years have gone over.
- **The little boy** appears only in scenes 8, 9, 10, 14 and 15. He is never among the children in scenes 1 to 7
  ("had never seen him before"). He is the same in scene 14 as in scene 10 to the last curl: fair curls, bare head,
  long plain white smock, bare feet, about a metre tall (`specs/world-bible.json`, **VERIFIED**). **He has not aged
  and the Giant has.** That is the image; any drift in the boy destroys it.
- **The Giant** in his prime: brown hair and beard, brown tunic with ribbed cuffs, belt, boots; three times a man's
  height. Old: white beard, grey shawl, a stick, the same face, the same hands (world bible, **VERIFIED**). The
  relation between the two designs is unresolved in the candidates (**VERIFIED**: Codex's review).
- **The Snow, the Frost, the North Wind, the Hail** are persons, as Wilde wrote them, each with one manner of
  moving. The trees, the flowers and the Autumn act but have no faces.

### 3.3 Four material states, never a colour filter

| State | Scenes | Light | Matter | What moves | Sound |
|---|---|---|---|---|---|
| **Spring** | 1, 2, 8, 10 end, 11, 12 | honey-gold key, cool sky fill, soft long shadows with green in them | soft grass that takes a footprint and springs back; blossom pink at the heart, pearl at the edge; warm stone | leaves, petals, birds, children | birds, children's voices, leaves |
| **Hostile winter** | 5, 6, 7, 8 corner, 9, 10 start | overcast, slate blue, no cast shadows | snow as a heavy cloak; rime on the windward side of bark; broken slates; ice inside the window | only what the wind drives; nothing alive | wind, hail on slate, creaking wood; no birds |
| **Resting winter** | 13 end, 14, 15 | low clear sun, warm white snow, long blue shadows | clean deep snow with sledge tracks and a snowman; smoke from the chimney | slow smoke, a child's scarf | stillness, far-off children, one robin-quiet morning |
| **The tree of the last scenes** | 14, 15 | high and even, no glow | white blossom on golden branches, silver fruit | falling white petals | almost nothing |

Rules: a season never changes by dissolve, by tint or by a wipe of light across a still. It changes because
something happens to matter in the frame: snow slides, a bud opens, frost creeps along a bough as a child drops
from it. Hostile winter and resting winter must not be confused: in the first nothing lives in the garden; in the
second the children's tracks are everywhere. Wilde's sentence in scene 13 ("it was merely the Spring asleep")
depends on the viewer seeing that difference.

### 3.4 Motifs (R8)

The open hand (section 1). The linnet: the same bird at the window in scene 7, in the blossom in scene 10, and at
the armchair in scene 13. The children's game (scene 1). The road view W1. The bolt of the gate: shot home in scene
4, drawn back softly in scene 10. The falling white: snow off the bough in scene 10, white petals from the same
tree in scene 15, with the same weight and speed.

### 3.5 Camera

A move needs a motive that the viewer can name: it follows someone who moves, it follows someone's look, or it is
the Giant's own point of view. Where an event must be measured against its surroundings (a bough dipping, a wall
opening, a season turning) the camera is locked. No glide across a still to give it life, no slow push to add
feeling, no background used twice in a scene for different places.

### 3.6 Score, sound and silence

The music plan is four beds, one per quarter of the film, "silence at turns is the edit's job"
(`specs/music-film-01.json`, **VERIFIED**; whether usable recordings exist is not verified). The edit's job, then:

| Where | What the sound does |
|---|---|
| Scene 3, after "and the children ran away" | The birds leave the trees with the children. Score out. The first silence of the film. |
| Scenes 5 to 7 | No melody. Wind, and from scene 6 the hail on the slates as the only rhythm. |
| Scene 7, "Then the Hail stopped dancing over his head" | The rattle that has run for over a minute stops. The linnet alone. |
| Scene 10, the lift | No score from "Only the little boy did not run" until the bird has called. The score stops again on "and kissed him". |
| Scene 11, "But where is your little companion?" | The score thins to one held note and goes. |
| Scene 14, from "and came near to the child" | Score out. The first question is spoken into silence. |
| Scene 15, after "which is Paradise." | Silence, then the last sentence over one sustained tone, ending before the last word. The film ends on falling petals and no chord. |

No melodic instrument plays a tune under a line of dialogue; the tune belongs to the voice's pauses. Effects land
on the word that names them and carry a licence record or are left out (`sound-cues.md`).

### 3.7 Words on screen

The only words in the story's pictures are the notice-board's, which are Wilde's and are a thing in the world. The
title and the credits follow the house bookends. **A missing picture is a hold, never a card.**

---

## 4. Scene by scene

Each scene gives: its span and units; what exists (**VERIFIED** from the remediation matrix unless marked); purpose;
what the viewer must feel; staging; and what does not yet earn its time. "Floor" is the least number of shots that
rule R2 allows for the scene's length (one per six seconds).

### Scene 1. H 0.00 to 51.04. Six units. Floor 9; the plan has 4 keyframes.

*"EVERY afternoon, as they were coming from school, the children used to go and play in the Giant’s garden." to
"“How happy we are here!” they cried to each other."*

- **Exists:** slots 1, 2, 4 conditional; slot 3 (peach-trees) on hold for botanical readability.
- **Purpose:** make the garden theirs, and make us want them to keep it, before a word about its owner.
- **Feel:** ease; belonging; the pleasure of a place you run into without knocking.
- **Staging (priority 2).** The children play one game that the viewer can follow and will recognise later:
  **a chase among the peach-trees in which touching a trunk makes you safe**, and the smaller ones are boosted into
  the low boughs by the bigger ones. It gives the happiness a shape, it makes the trees part of the play, it plants
  "a child in a tree" and "a child helped up", and it can be taken away. Section 8 gives the first thirty seconds
  shot by shot. Then: "The birds sat on the trees and sang so sweetly that the children used to stop their games"
  (35.16 to 45.71): the chase **stops in mid-stride**; a child half-way up a bough hangs still; a finger goes to a
  lip; the linnet sings. The stop is the staged action, and the score stops with it. "“How happy we are here!”"
  (45.71 to 49.23): two children say it to each other, close, in a two-shot that scene 4 will repeat.
- **The hand:** absent. The castle door is shut and dusty; the door-knocker is out of a child's reach.
- **Does not earn its time:** unit 3 (14.72 to 35.16, 20.4 s of description). See section 8.

### Scene 2. H 52.24 to 83.76. Four units. Floor 6; 3 keyframes.

*"One day the Giant came back." to "When he arrived he saw the children playing in the garden."*

- **Exists:** slots 1 and 3 conditional or unrecovered; slot 2 on hold (the replay shows the Giant on a road, not
  the children round his boots).
- **Purpose:** the owner arrives. Size before character.
- **Feel:** play with a shadow coming over it; and a little comedy, because Wilde is being dry.
- **Staging.** "One day the Giant came back" (3 s): the chase is running; the child highest in a bough sees over
  the hedge first and stops. "He had been to visit his friend the Cornish ogre..." (9 s): two enormous figures at
  one hearth with nothing left to say, both looking at the fire; a spider's thread from a tankard to the table.
  "...for his conversation was limited, and he determined to return" (14 s): he stands, nods, takes his bundle;
  the road, hedges at his knee; his castle. "When he arrived he saw the children" (5 s): his boots come down among
  the dropped satchels; the children are knee-high to him and stock still. First full statement of scale.
- **The hand:** carrying his bundle. Not yet used on anyone.
- **Does not earn its time:** the 14 s unit, unless the walk home has three distinct places in it.

### Scene 3. H 84.96 to 120.32. Six units. Floor 6; 2 keyframes.

*"“What are you doing here?” he cried in a very gruff voice..." to "TRESPASSERS / WILL BE"*

- **Exists:** slot 1 on hold (it shows wall-building where the shout should be); slot 2 on hold (the lifting pose).
- **Purpose:** the selfish act, done by hand.
- **Feel:** injustice; a door closing in your face.
- **Staging.** The shout from above, seen from a child's height; the children run toward the lens and out, a hoop
  and a satchel left on the grass. The birds leave the trees after them. "“My own garden is my own garden”" is
  said to nobody, in an empty garden. **The wall is built between us and the garden:** from W1, on the road with
  the children, his hands set course after course of stone until the trees are hidden to their tops, and then
  entirely. The building of the wall is the shot; it is also the reason W1 exists. Then the post is driven and the
  board hung, facing the road.
- **The notice.** One unbroken shot from "TRESPASSERS" (116.88) to "PROSECUTED" (ends 123.77), across the scene
  join and its take gap: a small child reads the board upward with a finger, and the frame follows the finger.
  The lettering is exact and is painted on the board, not laid over the picture.
- **The hand:** pointing them out; laying stone; hammering the post.

### Scene 4. H 121.52 to 160.00. Six units. Floor 7; 3 keyframes.

*"PROSECUTED / He was a very selfish Giant." to "“How happy we were there,” they said to each other."*

- **Exists:** slot 1 on hold (board orientation); slot 2 on hold (season and action); slot 3 conditional.
- **Purpose:** the loss, measured against scene 1.
- **Feel:** longing; being small against something high.
- **Staging.** "He was a very selfish Giant" (2 s): inside, the great hand shoots the bolt of the gate. On the road
  the same children try the same chase with no trees: a child touches the wall for safety and it gives her nothing;
  a stone turns an ankle; dust. They walk along the wall with their palms flat on it. One is boosted on another's
  shoulders, as in scene 1, and still cannot see over: this plants "too small to reach". "“How happy we were
  there”" is the scene 1 two-shot again, the same two children, the same framing, with grey stone behind them where
  the blossom was.
- **The hand:** on the bolt.

### Scene 5. H 161.20 to 262.88. Ten units, 101.7 s. Floor 17; 6 keyframes.

*"Then the Spring came, and all over the country there were little blossoms and little birds." to "“...we must ask
the Hail on a visit.”"*

- **Exists:** slot 1 on hold (the season boundary); 2 conditional; 3 on hold (the flower); 4 on hold (the Frost's
  identity and tool); 5 on hold (no North Wind, no chimney-pots); 6 on hold.
- **Purpose:** the consequence. The garden is taken over by the wrong guests, and they are delighted.
- **Feel:** cold comedy that turns oppressive. Time that has stopped.
- **Staging.** From W1 raised to the wall's top: green and lambs on the road side, snow on the garden side, the
  wall as the line between; the children on the verge in spring clothes looking at snow on the coping. A bird
  lands on the wall, looks in, and flies back out. **The flower** (188.69 to 207.27, 18.6 s) is a performed action
  in four parts: it pushes up at the foot of the gate-post, turns its head, bends toward the board, and slips back
  under. **The Snow** sweeps her cloak across the lawn and the cloak becomes the lying snow; it buries the hoop and
  the satchel left in scene 3. **The Frost** paints by touch: silver runs along each bough from his fingers
  (Wilde says "painted"; an artist's brush is one reading and was flagged in the independent assessment, so the
  touch is the safer one). **The North Wind** comes in furs, sits on the roof ridge, and sends the chimney-pots
  down one after another. Last shot: the Giant's window from outside, his face behind it growing dim as the frost
  closes over the pane.
- **The hand:** unseen; the garden is in other hands.
- **Does not earn its time:** this is the largest gap in the film: ten sentences, each needing its own action, and
  no qualifying picture for most of them.

### Scene 6. H 264.08 to 307.84. Four units. Floor 8; 3 keyframes.

*"So the Hail came." to "“...I hope there will be a change in the weather.”"*

- **Exists:** slot 1 on hold (roof action); 2 on hold (the Hail's continuity); 3 conditional.
- **Purpose:** the Giant suffers and does not know why. The first sympathy for him.
- **Feel:** pity with a smile in it.
- **Staging.** Hail on the slates as percussion; slates slide and smash. The Hail runs his laps of the garden and
  is seen from inside as a grey figure passing the window, again, and again, during the Giant's speech. The Giant,
  in a blanket, wipes a round hole in the frosted pane with the flat of his hand and looks out through it; G1,
  first use: his "cold white garden", the hoop a shape under the snow, the farthest corner a blur. From outside:
  a small face in a small clear circle in a huge white window.
- **The hand:** wiping the glass. The first time it does something that is not against someone.
- **Does not earn its time:** the 20.6 s unit at the window, unless it is cut as four set-ups: his face, his hand
  on the glass, G1, and the window from outside.

### Scene 7. H 309.04 to 404.64. Nine units. Floor 16; 6 keyframes.

*"But the Spring never came, nor the Summer." to "...and he jumped out of bed and looked out."*

- **Exists:** slots 1 and 5 conditional; 2 on hold (the four as a ring); 3 on hold (no Giant listening in bed);
  4 on hold (the linnet's species); 6 on hold (no leap from the bed).
- **Purpose:** a year goes round outside the wall; then the turn starts with the smallest sound in the film.
- **Feel:** being stuck; then a held breath; then hope.
- **Staging, first half.** From W1: summer on the road. The Autumn comes along the lane with her basket, handing
  fruit over every wall; at this wall she looks at the board and takes her hand back ("“He is too selfish”").
  The four winter guests go "about through the trees", each in their own manner, never hand in hand: the ring
  belongs to nobody in Wilde, and the assessment flagged it.
- **Staging, second half.** The bedroom. He lies awake, grey, under the noise of the hail. The linnet is heard
  through the hail before it is seen. "He thought it must be the King’s musicians": he sits up and smooths his
  hair, as if someone grand were passing. Then the bird on the sill beside his face: the linnet is hardly bigger
  than his eye. "Then the Hail stopped dancing over his head, and the North Wind ceased roaring": the rattle stops;
  the linnet alone. "A delicious perfume came to him through the open casement": the curtain breathes inward; the
  ice at the casement's edge has drawn back. "He jumped out of bed": bedclothes thrown, a jug shaking on its
  stand, two strides. End on his back at the window. We do not see what he sees.
- **The hand:** flat on the window-sill beside the bird, not touching it.
- **Does not earn its time:** units 7 (19.3 s) and 8 (15.5 s) need the three sound events above to be three
  pictures, not one.

### Scene 8. H 405.84 to 496.48. Eleven units. Floor 16; 6 keyframes.

*"What did he see?" to "“Climb up!"*

- **Exists:** slots 1 and 3 conditional; 2 unrecovered; 4 on hold (three girls on the grass; no child in a tree, no
  corner); 5 on hold (the boy's canon and garment); 6 on hold (arms down, no Wind). **There is no picture of a
  child in a tree.** In the alternate reading the branches are empty at 05:10 to 05:35 and the hole is a card
  (**PACKET**, SG03).
- **Purpose:** the film's central discovery, and then its one exception.
- **Feel:** wonder; then a pang.
- **Staging (priority 5).** "What did he see?" plays on his face, lit warm for the first time in the film; hold it
  through "He saw a most wonderful sight". Then G1 in spring. **The hole in the wall is an action:** the last child
  is still wriggling in through it, low in the south wall, and runs to a tree, and is pulled up into it by another
  child, and **the blossom opens along the bough as she sits**. That small event at a distance is the rule of the
  world, and the proof shot is its close-up. "In every tree that he could see there was a little child": his look
  travels along the trees and the frame goes with it. **Hard rule: every tree in any frame of this scene has a
  child in it, plainly visible, one to a tree at least; a tree without a child is not in frame. The only exception
  is the corner tree.** The reviewer counts trees and children in every shot. Up in the crowns: boughs swaying over
  the children's heads, petals in their hair, two children in neighbouring trees reaching across the gap. Birds;
  and by the gate-post the flower from scene 5 comes up again.
- **The corner.** His look reaches the north-east and the colour goes out of the frame along a soft edge. From G1
  the boy is white on white and is found by his movement. Then C1, at his height: arms up, on tiptoe, his
  fingertips a clear hand's breadth short of the bough, a ring of his own footprints trodden round the trunk. He is
  the same boy as in scenes 10 and 14. The North Wind above the tree. The contract draft's row applies: the lonely
  boy is not lost among the others.
- **The split line.** One unbroken shot from "“Climb up!" (495.69) to "but the boy was too tiny" (ends 510.69),
  across the scene join: the bough bends down toward his hands, slowly, as low as it can, and stops short. The gap
  between his fingers and the wood is the gap the Giant's hand will close.
- **The hand:** his fingers tight on the window-frame.

### Scene 9. H 497.68 to 549.36. Six units. Floor 9; 4 keyframes.

*"little boy,” said the Tree..." to "He was really very sorry for what he had done."*

- **Exists:** slot 1 a pose reference only; 2, 3, 4 on hold (placement, the Giant's identity, the tree's place).
- **Purpose:** the decision. He names two acts, in order: the boy into the tree, then the wall down.
- **Feel:** recognition; shame; resolve.
- **Staging (priority 9 begins here).** His face at the window. For each clause his eyes go to its object and we go
  with them: "that poor little boy" (the corner, far off); "I will knock down the wall" (**the wall and the back of
  the notice-board, from G1**); "the children’s playground for ever and ever" (the children in the trees). The
  wall's fall is planted here as his own decision, with a look. "And the Giant’s heart melted": the ice on the
  inside of his window runs where his forehead rests against it. That is the melting, in matter.
- **The hand:** it lets go of the window-frame.
- **Does not earn its time:** unit 5 (16.6 s) unless cut as the three looks. In the alternate reading the leading
  "How" of "How selfish I have been!" is missing (**PACKET**, SG04); on the original take it has to be heard and
  confirmed by a person.

### Scene 10. H 550.56 to 631.12. Seven units. Floor 14; 6 keyframes.

*"So he crept downstairs..." to "...and he took a great axe and knocked down the wall."*

- **Exists:** slot 2 conditional (the flight); 1 and 5 on hold; 3, 4, 6 on hold. **There is no picture of the
  lift and none of the wall coming down.** In the alternate reading both are cards (**PACKET**, SG02, SG09).
- **Purpose:** the change of heart, done with the hand; then made public with the axe.
- **Feel:** fear of frightening them; tenderness; then joy let loose.
- **Staging.**
  - Unit 1 (550.56 to 560.31): he creeps down; **his hand draws back the bolt of scene 4, softly**.
  - Unit 2 (560.31 to 570.85): from the children's height: his boots on the step, heads turning. They drop from
    the trees and run to the hole. **As each tree empties its blossom shuts and the frost runs back along its
    boughs, tree by tree.** He sees it. Now he knows what the viewer knows.
  - Unit 3 (570.85 to 582.23): the boy, close, tears standing in his eyes; the Giant arriving small and soft
    behind him and going down on one knee.
  - Units 4 and 5 (582.23 to 608.73): **the proof**, `shot-bible-f01s010-4.md`, and the embrace.
  - Unit 6 (the children "came running back, and with them came the Spring"): faces at the hole, one above
    another, watching the kiss. They come through one by one, then run. **Spring comes in at their feet:** the
    snow draws back from their footprints, each tree flowers as it is climbed, and the green crosses the garden
    from the wall to the corner tree.
  - Unit 7 (priority 9): "“It is your garden now, little children,”": he is down among them, the boy still in his
    tree above, and the open hand that lifted him sweeps across the whole garden. "and he took a great axe": from
    the block by the castle door. "and knocked down the wall": **from W1, the road**, where the children sat in
    the dust: the coping jumps at the first blow, the stretch with the notice-board leans at the second, and it
    comes down outward in the scene's tail. The children are behind him and far from the swing; no frame has a
    child and the moving axe together. The dust clears into scene 11.
- **Order is Wilde's and is not to be merged:** return, then the line, then the axe. The historical slot 6 merged
  them (**VERIFIED**: the assessment).
- **The hand:** on the bolt; open on the snow; lifting; sweeping the garden; on the axe.

### Scene 11. H 632.32 to 667.76. Five units. Floor 6; 3 keyframes.

*"And when the people were going to market at twelve o’clock..." to "...because he had kissed him."*

- **Exists:** slot 1 on hold (the wall after its fall); 2 on hold (anatomy); 3 conditional.
- **Purpose:** the joy is seen by the world; then the first absence.
- **Feel:** fullness; then one cold spot in it.
- **Staging.** W1 again: the market people stop on the road with their carts and look in through the gap at what
  the wall hid. **This is what makes the wall's removal mean something: the same frame that showed stone going up
  in scene 3 now shows the garden to everyone.** The rubble stays as a low step the children hop over, in this
  scene and every later one. The chase from scene 1 is played again with the Giant standing in it, arms out, as
  the biggest tree: they touch him to be safe. Evening: they line up at his knee to say good-bye; he looks over
  their heads at the corner tree, in blossom, with nobody in it. "The Giant loved him the best because he had
  kissed him": two of his fingers go to his cheek.
- **Must not:** the boy visible anywhere once the Giant asks for him (contract draft).
- **The hand:** at his own cheek.

### Scene 12. H 668.96 to 727.44. Eight units. Floor 10; 4 keyframes.

*"“We don’t know,” answered the children; “he has gone away.”" to "“How I would like to see him!” he used to say."*

- **Exists:** slot 1 conditional; 2, 3, 4 on hold: all three reuse slot 1's smiling picture.
- **Purpose:** longing. A happiness with a hole in it.
- **Feel:** content, and watching the lane.
- **Staging.** The children's shrug at dusk; one points vaguely down the road. "Every afternoon, when school was
  over, the children came and played with the Giant": **the first shot of the film again**, the same lane and the
  same run, now ending at the gap in the wall where he sits on the rubble waiting for them. Wilde repeats his own
  opening phrase here; the picture should too. In the play, his eyes go to the corner tree each time a small fair
  head passes. "“How I would like to see him!”": alone under that tree at dusk (C1), his open hand resting on the
  low bough.
- **The hand:** open and empty on the bough.
- **Does not earn its time:** nearly all of it, today: one picture for 58 seconds.

### Scene 13. H 728.64 to 779.44. Five units. Floor 9; 3 keyframes.

*"Years went over, and the Giant grew very old and feeble." to "...and that the flowers were resting."*

- **Exists:** nothing usable: all three slots reuse the young Giant's picture from scene 12. Codex's records name
  old-Giant alternatives that I have not seen (**ASSUMED** as not yet qualified).
- **Purpose:** time, age, and a winter that is no longer a punishment.
- **Feel:** tenderness; lateness; calm.
- **Staging.** "Years went over" (6 s): C1 locked on the corner tree and the gap in the wall, three states cut on
  the same frame: the tree thicker each time, the rubble mossed and flowered over, other children, his beard
  greying at the frame's edge. The armchair stands on the lawn; the old Giant in it with a shawl and a stick;
  children play round its legs, one asleep against his slipper; a girl lays a daisy in **his open hand on the
  chair arm**, and the linnet is on the chair's back. "The children are the most beautiful flowers of all": from
  his eyes, heads moving among the flower-beds. "One winter morning... as he was dressing": the scene 7 bedroom;
  slow fingers at a cuff. G1 in resting winter: clean snow, low sun, **sledge tracks and a snowman in a child's
  scarf**. One picture that says winter and children can be in the garden together.
- **The hand:** old, the same hand, with a flower in it.

### Scene 14. H 780.64 to 852.48. Eight units. Floor 12; 5 keyframes.

*"Suddenly he rubbed his eyes in wonder, and looked and looked." to "...and the prints of two nails were on the
little feet."*

- **Exists:** slot 2 on hold (hard-edged light, the boy's clothing); 1, 3, 4, 5 on hold: all four reuse slot 2's
  wide picture. No accepted picture of the approach, the marks, or his face.
- **Purpose:** the return. Joy, and then the ground going from under it.
- **Feel:** wonder; the heart running ahead of the legs; shock.
- **Staging (priority 10).** G1: **the exact reverse of scene 8.** Then the whole garden was in spring and one
  corner in winter; now the whole garden is in winter and one corner in flower. Same window, same lens, same
  frame. Closer: white blossom, golden branches, silver fruit, no glow; and under it the boy, **standing where he
  stood in scene 8, the same child in every particular**, not crying, not circling, waiting. He is first seen from
  G1 as he was first seen then. The stair he crept down in scene 10 he now hurries down, old, a hand on the wall,
  the stick left behind. Across the garden left to right, two shots: the distance, and his face. He slows as he
  comes near (C1): the proof shot's composition, with the child turned toward him this time.
- **The first question** (unit 7, 827.98 to 838.25) is section 6. **The marks** are shown only during unit 8
  ("For on the palms of the child’s hands..."), after the question, because Wilde gives the effect before the
  cause: his eyes drop, and we see the two small open hands, and then the feet in the snow. The world bible's
  handling applies (**VERIFIED**): "small soft rose-coloured marks", no blood, no wound drawn. The cultural and
  religious review of this passage is open (**VERIFIED**: the assessment, CRR-09) and is not mine to close.
- **The hand:** reaching toward the child, and stopping.

### Scene 15. H 853.68 to 909.84. Eight units. Floor 10; 4 keyframes.

*"“Who hath dared to wound thee?” cried the Giant..." to "...lying dead under the tree, all covered with white
blossoms."*

- **Exists:** all four slots on hold (the anger, the boy and tree continuity, the kneel's eyeline, the death).
- **Purpose:** the truth of who the child is; the gift returned; a quiet death.
- **Feel:** awe; release; grief that is also gladness.
- **Staging.** The second question and "“Who art thou?”" are section 6. "“Nay!”": the child's small raised palm
  stops the great fist: the proof shot turned round. "He knelt before the little child": the same kneel as in
  scene 10, the right knee down, performed whole; this time it brings his eyes level with the child's and he is
  the smaller of the two. "“You let me play once in your garden...”": the child holds out his hand, palm up, as
  the Giant's hand was once held out to him, and the old fingertip is laid in it. (The offered hand is my staging
  of Wilde's invitation, not his text: **ASSUMED**, for the independent reviewer and the CRR-09 review.) White
  petals begin to fall from the tree as the snow fell in scene 10.
- **The last sentence** (898.14 to 909.84): "that afternoon" is the film's third afternoon. The children run up
  the lane as in the first shot, in winter clothes, through the gap; they slow; they stop. From their height: the
  Giant lying under the tree with his eyes closed, covered in white blossom, and **his hand open on the snow, palm
  up, full of petals**. The crown of the tree is out of frame; whether its gold and silver were there for anyone
  else is left alone. A child takes off her cap. No light from above, no figure rising, no chord.
- **The hand:** closed on nothing; opened; laid in the child's; open at rest.

---

## 5. Cards, and what replaces each

Priority 8. None of these is in the repository's plan (**VERIFIED**); all are in the alternate reading
(**PACKET**: finding numbers from `reading-repairs.json`; times are that reading's own clock and identify the
finding only).

| Card | Finding | Wilde's words it stands in for | Staged action that replaces it |
|---|---|---|---|
| The lift | SG02, 428.94 to 435.72 | "took him gently in his hand, and put him up into the tree" | The proof shot, entire. |
| The hole in the wall | SG03, within 310 to 335 | "Through a little hole in the wall the children had crept in" | The last child wriggling through, running to a tree and being pulled up; blossom opening as she sits (scene 8). |
| The wall's fall | SG09, 464 to 469.01 | "he took a great axe and knocked down the wall" | The look at the wall in scene 9; the axe; the fall seen from W1; the market people looking through the gap (scenes 10, 11). |
| The first question, silent | SG01, 616.08 to 626.08 | "And when he came quite close his face grew red with anger, and he said, “Who hath dared to wound thee?”" | The original spoken performance, once a person has verified it, over the old Giant's face (section 6). **A silent passage with text is not a staging; nor is the second question's audio copied into its place.** |

Three things that are not cards and stay: the notice-board (a painted object, read aloud); the title; the credits.
The rhetorical "What did he see?" is spoken over his face and is never set as text.

---

## 6. The questions near the end

The same six words are spoken twice, and they are not the same question. A third question follows them.

| | First | Second | Third |
|---|---|---|---|
| Unit | f01s014-007, H 827.98 to 838.25 (in take `f01s014.mp3` at 47.335 to 57.605 s) | f01s015-001 and -002, H 853.68 to 863.84 | f01s015-005 and -006, H 871.22 to 882.10 |
| Wilde | "...his face grew red with anger, and he **said**, “Who hath dared to wound thee?”" | "“Who hath dared to wound thee?” **cried** the Giant; “tell me, that I may take my big sword and slay him.”" | "“Who art thou?” said the Giant, and a strange awe fell on him, and he knelt before the little child." |
| What it is | A wound to himself. He has just seen something on the child he loves and cannot believe it. It is asked of the child, close, almost under his breath, and it is half grief. | A vow. He has turned from the child to the world: he wants a name and a sword. It is thrown outward and it is loud. | A surrender. The anger has nowhere to go. It is hardly voiced. |
| Voice | Low, starting on a caught breath; weight on "wound"; the heat rising through the line. | Full voice from the first word; weight on "Who" and on "slay". | Breath more than tone; slow. |
| Picture | **Close on the old Giant's face, eyes down at something we have not been shown.** One continuous performed shot through the narration's lead-in: the joy of the run still on his face, stopping, draining, the colour rising. We learn why only afterwards. | **Wide and low, both figures:** he pulls himself up to what height he has left, the shawl slipping, a fist closing where a hilt would be; the child very small, quite still, looking up, unafraid. | **The kneel**, performed whole, ending with his eyes level with the child's. |
| Sound | No score. Snow-quiet. | Wind stirs in the tree; his breath. Still no score. | Nothing. The child's answer has emptied the air. |

**State of the audio.** The narration scripts tag both of the first two with the same marks, "[angry] [deep voice]"
(**VERIFIED**: `takes/scripts/f01s014.txt`, `f01s015.txt`), so the two recorded readings may not differ as the
table asks. Nobody has listened and said (**VERIFIED**: no listening record). In the alternate reading the first is
missing and the second "sounds mild" (**PACKET**, SG01, SG17), which is about other speech and proves nothing about
these takes. So: (1) the first question is restored from the original take only after a person has heard it in
context and against the second (handoff C-6); (2) if the two readings are found alike, the picture and the mix
above carry the difference, and a new take of either line is a request to root, with the owner's narration rules,
not something this page can order; (3) the two are never swapped, doubled or cross-faded.

On an audio-only pass, the packet's cold test asks a listener who asks each question and why; both answers must
come from the film. The table is what the answers should be.

---

## 7. Pacing: what does not yet earn its duration

The narration fixes the length. A scene earns its time by what happens in its pictures, not by being trimmed.

| Scene | Seconds | Units | Keyframes in the plan | R2 floor | Usable pictures today |
|---|---|---|---|---|---|
| 1 | 51.0 | 6 | 4 | 9 | 3 conditional |
| 2 | 31.5 | 4 | 3 | 6 | 1 conditional |
| 3 | 35.4 | 6 | 2 | 6 | none |
| 4 | 38.5 | 6 | 3 | 7 | 1 conditional |
| 5 | 101.7 | 10 | 6 | 17 | 1 conditional |
| 6 | 43.8 | 4 | 3 | 8 | 1 conditional |
| 7 | 95.6 | 9 | 6 | 16 | 2 conditional |
| 8 | 90.6 | 11 | 6 | 16 | 2 conditional |
| 9 | 51.7 | 6 | 4 | 9 | none |
| 10 | 80.6 | 7 | 6 | 14 | 1 conditional |
| 11 | 35.4 | 5 | 3 | 6 | 1 conditional |
| 12 | 58.5 | 8 | 4 | 10 | 1 conditional |
| 13 | 50.8 | 5 | 3 | 9 | none |
| 14 | 71.8 | 8 | 5 | 12 | none |
| 15 | 56.2 | 8 | 4 | 10 | none |
| **Film** | **893.0** | **103** | **62** | **155** | **14 conditional, none accepted** |

(Seconds from the take lengths, **VERIFIED**; "usable" counts the matrix's "conditional still reuse" rows,
**VERIFIED**, and a conditional still is not an accepted one.)

What this says, plainly: the film as planned has 62 pictures for a narration that the house rule gives at least
155 shots, and the matrix leaves 14 of the 62 standing, each still awaiting review. The scenes in most need, in order: **5, 7, 8** (the long
winter and the discovery: over 280 seconds on five pictures), **13 and 14** (no picture at all for the old Giant's
last winter and the return), **12** (one picture for 58 seconds), **9 and 15**.

Twenty-six units run longer than 12 seconds and cannot be one shot under R2: f01s001-003 (20.4), f01s002-003,
f01s003-003, f01s004-004, f01s004-005, f01s005-004 (18.6), f01s006-002, f01s006-004 (20.6), f01s007-004,
f01s007-007 (19.3), f01s007-008, f01s008-005 (16.5), f01s008-006, f01s008-009, f01s008-010, f01s009-001,
f01s009-005 (16.6), f01s010-005 (16.0), f01s010-006, f01s011-001, f01s013-002, f01s013-003, f01s013-005,
f01s014-004, f01s014-008, f01s015-007 (16.0). Section 4 says how each long one is divided. These lengths rest on
the historical boundaries and will shift with the alignment.

The size of that remake against the title's allowance is root's and Codex's to price; the independent assessment
already records the route as unqualified and the title at 37.57 of 60 Colab units (**VERIFIED**). Nothing in this
page asks for any of it to start before the proof passes.

---

## 8. The first thirty seconds

**Before the story.** The house bookends put a hook card of up to 3.5 s and, as built for an earlier title, a
20-second welcome before the title and the story (`skills/earnalism-audiovisual/references/bookends.md`,
**VERIFIED** as the house recipe; whether this title will use the welcome is **ASSUMED**). Two recommendations, both
decisions for root and the owner's packaging rules, not mine:

- Hook line, Wilde's own words in quotation marks over the title and his name: **“My own garden is my own garden.”**
  It sets a child's happiness against an owner's claim in six words and gives nothing of the ending away. Not the
  wound question: it spends the film's last turn in its first second.
- A 20-second welcome before any picture of the story is the largest retention risk in the opening half-minute. If
  it must stay, the children's running feet and laughter should already be heard under it.

**The story's first thirty seconds** (H 0.00 to 30.00): units 1 and 2 and most of unit 3; the table runs to the end of unit 3. In the
alternate reading a viewer's attention first drifted at 00:20 to 00:30, on the garden's description, and the note
was to keep the children's happiness near 00:40 and let the blossom lead to a child's response to the birds
(**PACKET**, the alternate's viewing notes and SG15). The words are the same here, so the risk is the same. The
answer is to describe the garden through the game, never to stop the children so that the garden can be shown.

| H (estimated) | Words | Picture | Why the viewer stays |
|---|---|---|---|
| 0.0 to 0.9 | (the breath before the first word) | Sound first: a far school bell, running feet, a laugh. Picture from the first frame: the lane, at a child's height. | A face and a laugh inside one second. |
| 0.9 to 6.1 | "EVERY afternoon, as they were coming from school," | Among six or seven children running up the lane with satchels and slates; the frame travels with them because they run. At about 4 s a great open gate comes into view ahead, green through it. | Movement toward something. |
| 6.1 to 9.4 | "the children used to go and play" | From inside: they burst through the gate toward the lens; satchels are dropped on the grass in a heap. | The pleasure of arrival. |
| 9.4 to 11.7 | "in the Giant’s garden." | The smallest girl hangs her satchel on the iron boot-scraper of a door three times too big; the knocker is far above her head; the door is shut and dusty. | **A question, planted by the eleventh second: whose is this, and where is he?** |
| 11.7 to 14.7 | "It was a large lovely garden, with soft green grass." | Shoes kicked off; bare feet in grass that springs back. The chase begins: one child is "it". | Touch. The game starts. |
| 14.7 to 21.1 | "Here and there over the grass stood beautiful flowers like stars," | Two shots. The chase swerves round a drift of white flowers; the runner jumps them rather than tread on them. Then low among the flowers as the chaser jumps too, feet passing over the lens. | The flowers matter to the children. |
| 21.1 to 24.4 | "and there were twelve peach-trees" | Hands slap trunks: safe, safe, safe. The frame goes from tree to tree with the hands. A small boy is boosted into a low bough by a bigger girl. | The trees are the game. A child helped up into a tree. |
| 24.4 to 31.8 | "that in the spring-time broke out into delicate blossoms of pink and pearl," | Up in that bough with him, two set-ups: blossom all round his head; then petals coming down on his hair as the bough shakes with his climbing. He blows one off his nose. | A child's face in blossom: the film's key image, twenty-five seconds in. |
| 31.8 to 35.2 | "and in the autumn bore rich fruit." | **The same bough, the same boy, the same frame, in autumn:** leaves gold, a peach by his hand; he picks it and bites. A cut on a held frame, not a dissolve. | The children are here all year. The seasons are shown as matter on one branch. |

The unit boundaries (11.72, 14.72, 35.16) are from `timing.json`; the positions of phrases inside a unit are
estimated from the length of the text and are good to about a second (**ASSUMED**: no word alignment exists for
this take). The boy in the bough is one of the regular children, dark-haired, and is not the little boy of scene 8.

After that: the stop for the birds, the linnet, and "“How happy we are here!”" (section 4, scene 1).

Checks for this half-minute: something new at least every four seconds; no shot of the garden without a child in
it; no glide over an empty view; the Giant's size told by a door, not by a sentence; and nothing in the picture that
Wilde does not give (children, school, garden, grass, flowers, twelve peach-trees, blossom, fruit) except the game
itself, which is how "play" is staged.

---

## 9. Decisions this page leaves open

1. The children's game (section 4, scene 1): a staging of "play" that recurs in scenes 4, 11 and 12. For the
   independent reviewer under the stories profile.
2. The garden's map and the three fixed cameras (3.1): they need plates before any scene is planned on them.
3. The Frost painting by touch, and the four winter guests not in a ring (scenes 5, 7).
4. The blossom opening as a child sits (scenes 8, 10): Wilde says the trees "had covered themselves with blossoms";
   showing one tree still doing so is an interpretation.
5. The child's offered hand, and the Giant's hand full of petals (scene 15); the handling of the marks (scene 14):
   with the open cultural and religious review.
6. The notice and the Tree's line held in one shot across a scene join (scenes 3 to 4, 8 to 9): depends on what
   Codex says about the take gaps (handoff C-7).
7. The hook line and the welcome (section 8).
8. How many shots the film is planned at, and on what route (section 7).
