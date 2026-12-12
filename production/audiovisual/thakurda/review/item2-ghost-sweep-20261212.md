# Item 2 sweep: ghosting figures and figures without clear edges (film-01, 12 Dec 2026)

Owner item 2, 12 Dec 2026: "Replace the attached clip with an accurate one where the figures are not dissolving like
ghosts and the characters are being rendered without clear edges and body parts." The attachment never arrived and the
item gives no time, so it is closed by evidence: every animated (Wan) shot of the current master was checked.

- Master: `film/film-01/film-01.mp4` (sha256 0eb74078..., 1670.33 s). Live time = master + 24.792 s (the welcome in
  front of the story).
- Method ($0): each of the 25 Wan shots was cut from the master by its recorded `shot_spans` and run through
  `eav edgegate` (outline loss, flicker, smear, fade; uncalibrated). Then 8 evenly spaced frames per shot were viewed,
  and extra frames were viewed where something looked wrong. Glide (still) shots were not swept frame by frame. Their
  cross-dissolves are listed at the end, because a dissolve between two shots of figures reads as a double exposure.
- Edgegate: 9 pass, 9 review, 7 fail. It flagged every shot that was found defective by eye, but also
  some clean ones, so its verdict was not used alone.

## Ranked: clearly defective (re-rolls in Modal jobs film-clips-thakurda-ownerfix-20261212-3-1 and -4)

| # | Shot | Master s | Live | What is wrong | Edgegate | Re-roll |
|---|---|---|---|---|---|---|
| 1 | f01s021-3 | 1205.86-1213.33 | 20:30.7-20:38.1 | Kailas turns away and **vanishes from the frame** about 4 s in. The friend's top hat **doubles** (one on his head, one in his lap), and the friend slumps sideways into the chair. | fail (outline loss, fade) | **covered by hosted lane** (root scope note, 12 Dec: f01s021 shots 3, 5, 6, 7 go to the hosted-clips lane); this lane's re-roll was withdrawn before push (job -3-2 refused and superseded) |
| 2 | f01s006-5 | 358.40-363.08 | 6:23.2-6:27.9 | The rug-shake **swallows Kailas's face and arms**: the rug smears into a formless brown blob (about frame 85) and hides the face. Hands melt into the cloth. | fail (outline loss x3) | f01s006-5-t3, 896x512, rug held at chest, face kept clear |
| 3 | f01s028-5 | 1607.78-1616.45 | 27:12.6-27:21.3 | In the last ~1.5 s the two men walk into the doorway glare and **dissolve into it like ghosts**, their legs merging. The embrace also smears the faces at about frame 29. | fail (outline loss x3) | f01s028-5-t5 + t5-c1 (job -4), 1280x704, embrace held in the room (the plan's two actions), no walk-out |
| 4 | f01s002-9 | 95.26-105.14 | 2:00.1-2:09.9 | A foreground figure **materialises out of nothing** at the left (absent at frame 0, half-transparent at 10, solid by 20). Small background figures appear, fade and reappear. A second coated figure fades in at the right. | pass (small figures are below its grid) | f01s002-9-t3 + t3-c1, 896x512, figures kept in place, only the lamps change |

Item 4 (f01s005-11, live 5:19.6-5:26.9) is the owner's own item and is fixed separately (f01s005-11-t5 chain). The
take now in the film has an extra hand, at frames ~72 and ~145.

## Defective but milder (re-rolled 12 Dec on the owner's order, Modal jobs film-clips-thakurda-ownerfix-20261212-5-1 and -5-2)

Owner order, 12 Dec 2026 (relayed by root): "Push it now and re-roll the milder ghosting shots too." Each shot below gets a
new two-clip chain `<shot>-r12` / `<shot>-r12-c1` from its current start still, with the prompt changed to hold the part
that broke (hands apart and whole, cloth on the lap, tunics on, lips closed, faces unchanged, no turn-away). Job -5-1:
f01s007-1, f01s008-7, f01s011-16, f01s014-9, f01s017-5 (worst US$5.6166). Job -5-2: f01s020-12, f01s022-11,
f01s023-10, f01s024-6 (worst US$4.6102). A re-roll fixes motion only. From the start stills, and not fixable this way:
Kailas's beard or goatee (f01s007-1, f01s008-7, f01s011-16, f01s020-12, plus pseudo-text on the f01s020-12 walls), an
extra seated figure (f01s008-7, f01s011-16), and in f01s023-10 the long-haired figure in white standing where the plan
has the narrator and the tiny man in the doorway. The f01s024-6 dissolve to the stray dog is an edit choice.

| # | Shot | Master s | Live | Finding |
|---|---|---|---|---|
| 5 | f01s024-6 | 1381.18-1387.93 | 23:26.0-23:32.7 | The narrator's head sinks out of the bottom of the frame until only his hair shows. Kusum folds into a shapeless lump on the bench. The shot ends in the dissolve to the stray dog (a double exposure for ~0.5 s). Edgegate fail. |
| 6 | f01s022-11 | 1288.10-1295.29 | 21:52.9-22:00.1 | The right-hand peon's white tunic dissolves into a bare back from about frame 140, and the shawl and tray he carries change shape. A dark silhouette stands at the left wall (a shadow, but it reads as a figure). Edgegate fail. |
| 7 | f01s020-12 | 1181.25-1189.76 | 20:06.0-20:14.6 | Kailas's raised hand melts into an orange smear at about frame 28. After that he walks off cleanly. |
| 8 | f01s008-7 | 462.69-469.16 | 8:07.5-8:14.0 | Kailas's two hands fuse into one blob at about frame 107. The bearded neighbour's hand at the left blurs. |
| 9 | f01s007-1 | 385.21-394.23 | 6:50.0-6:59.0 | Kailas lifts the dhoti cloth and it **covers his whole body**, with only the hands above it (frames ~150-190). Then a grey object appears on top. |
| 10 | f01s023-10 | 1343.12-1350.08 | 22:47.9-22:54.9 | The standing woman turns and her face and dress change identity at the end (frame ~161). The lad in the doorway has dark band-like eyes. |
| 11 | f01s011-16 | 674.76-682.87 | 11:39.6-11:47.7 | Kailas's face turns into a different man as he gestures (frames 54-108). Outlines hold. |
| 12 | f01s017-5 | 972.42-979.04 | 16:37.2-16:43.8 | The narrator's mouth glitches into a smear of teeth (frames ~60-150). |
| 13 | f01s014-9 | 843.19-852.46 | 14:28.0-14:37.3 | The narrator's hand blurs over the coins at about frame 93. Otherwise clean. |

Clean (no ghosting or missing parts found): f01s001-12, f01s004-11, f01s009-10, f01s010-13 (but rain falls
inside the room), f01s012-11, f01s015-5, f01s017-8, f01s018-15, f01s025-8, f01s026-10, f01s027-14.

Canon drift seen in passing (not item 2): Kailas carries a beard or goatee in f01s006-5, f01s007-1, f01s008-7, f01s011-16,
f01s020-12, f01s021-3, f01s026-10, f01s027-14 and f01s028-5 (pointed elf ear in its start still). The re-rolls above
start from the current start stills, so they fix the motion, not the chin.

## Cross-dissolves between shots with figures (a 2-frame-plus double exposure; edit choice, not regenerated)

Master s / live, shot dissolving in: 81.92 / 1:46.7 f01s002-5 (Kailas); 159.07 / 3:03.9 f01s003-11 (narrator);
200.59 / 3:45.4 f01s004-4 (narrator); 608.03 / 10:32.8 f01s010-17 (Kailas); 622.87 / 10:47.7 f01s011-3 (neighbours);
646.86 / 11:11.7 f01s011-9 (Kailas); 751.50 / 12:56.3 f01s012-15; 832.12 / 14:16.9 f01s014-6; 931.52 / 15:56.3
f01s016-5 (Kusum); 936.77 / 16:01.6 f01s016-6; 952.14 / 16:16.9 f01s016-10 (Kusum); 1025.86 / 17:30.7 f01s018-8
(Kailas); 1055.23 / 18:00.0 f01s018-16 (over the deputy's face, seen in the sweep); 1075.82 / 18:20.6 f01s019-4;
1102.74 / 18:47.5 f01s019-10 (Kailas); 1237.13 / 21:01.9 f01s021-9 (Kailas); 1392.07 / 23:36.9 f01s024-8 (narrator);
1415.08 / 23:59.9 f01s025-2 (Kusum); 1455.05 / 24:39.8 f01s025-11 (narrator). If the owner's "dissolving like
ghosts" meant one of these, the fix is a hard cut in that scene's plan ($0, a re-plan), not a new clip.

## Hosted-lane shots

f01s001 shots 1-11 and 13-15 and f01s021 shots 3, 5, 6, 7 belong to the hosted-clips lane (root, 12 Dec 2026).
Found there: f01s021-3 (rank 1 above), covered by hosted lane. The other shots of that set are glide shots; this sweep found no ghosting in them (f01s001-4 and f01s001-6 dissolve over objects only). f01s001-12 (pigeon, this lane's) is clean.

## Notes for the owner's next review (visual lane, 12 Dec 2026)

- **f01s023-10, facing reversed.** The plan has Kusum facing the camera and the narrator seen from behind in the doorway.
  The new canon start still (stills-thakurda-ownerfix-20261212c, c1, now clip-sources/f01s023-10.png) shows the
  reverse: Kusum from behind, her plait down her back, and the narrator facing us in the doorway. It was the only
  candidate with two adults and no lettering (c2 put a cloth in the narrator's hand, c3 drew the narrator as a boy), and
  root accepted it as the best available. Its clips (job film-clips-thakurda-ownerfix-20261212-7-2, keys
  f01s023-10-r13 / -r13-c1) keep the plan's actions from that side: Kusum lifts her chin, steps toward him and lifts an
  arm as she speaks; Kusum's tear-filled eyes are therefore not seen. A new still with Kusum facing us is the fix if
  the owner wants the plan's framing.
- **f01s011-16** (new still c3): Kailas's chin and moustache are on canon, but swept white side hair partly covers the
  crown, and the neighbour has a black beard (the bible says moustached).
- **f01s005-15** (new still c3): the neighbour has a grey beard and spectacles (the bible says moustached).
- **f01s005-20** (new still c1): thin overhead wires cross the sky at the end of the lane.
- **f01s005-11** (item 4, chain t5 + t5-c1): Kailas has a full head of white hair rather than the bald crown; this comes
  from the start still, not the clip.

## Picks for the next rebuild (visual lane, 12 Dec 2026)

Jobs film-clips-thakurda-ownerfix-20261212-7-1 (settled US$2.3450) and -7-2 (settled US$2.4361), keys `<shot>-r13`
and `-r13-c1`. Every shot here is longer than 121 frames, so a take is usable only as the full two-clip chain. The film
resolves a chain by its end key. Checked from contact sheets every 16 frames, plus full-resolution crops of the hand,
face and prop areas every 8-15 frames. Root applies these picks after the current rebuild; the visual lane has not edited
clip-picks.json, clip-in.json, clip-sources or shots.

Recommended (swap in):
- **f01s011-16** -> `"f01s011/16": "f01s011-16-r13-c1"` (chain r13 + r13-c1). This fixes row 11: Kailas keeps
  one face throughout, the white moustache and the clean chin. The neighbour's hands stay whole (two hands, five
  fingers) through the open-armed gesture and the raised hand. Kailas's hands stay still on his knees. Left as they
  are, from the start still: white hair over Kailas's crown, the neighbour's black beard, and a worried rather than
  smiling Kailas.
- **f01s014-9** -> `"f01s014/9": "f01s014-9-r13-c1"` (chain r13 + r13-c1). This fixes row 13: the narrator's hand,
  ring, coins and balance hold steady in every crop, with no blur over the coins. In the second clip his face moves
  from worry to a heavier frown, with no identity drift.

Rejected (keep the current pick):
- **f01s007-1**: in r13 his arms over-reach to the cloth corners (frames 32-96). In r13-c1 he lifts the cloth into a
  sheet that hides him completely at frame 32 and grows several times its size, which repeats the row 9 defect.
- **f01s008-7**: in r13 the neighbour's paper packet vanishes by frame 16. In r13-c1 the neighbour turns to the camera
  with blank white eyes (frames 84-120), his identity drifts and the camera pushes in.
- **f01s017-5**: r13 is clean, but in r13-c1 the mouth flickers between closed lips and odd single teeth from frame 72
  to 120, which repeats the row 12 defect.
- **f01s020-12**: in r13 Kailas's hands turn into grey-green multi-finger blobs (frames 44-52). A black band appears
  at his coat hem, and from frame 96 into the c1 clip a black shoe trails detached from his foot. In r13-c1 he crouches
  at the door instead of bowing.
- **f01s022-11**: in r13 the shawl appears from nowhere at frame 16, and the gold plate never reads as a plate. In
  r13-c1 the picture turns photoreal, the peons become different people, and a horse and an extra figure appear in the
  doorway.
- **f01s023-10**: in r13 Kusum walks away from the narrator toward the bed, shrinking, instead of stepping toward him.
  r13-c1 continues from that wrong position.
- **f01s024-6**: the narrator's head turns fully away from frame 36, so only the back of his head shows for about 70
  frames. His hand on the door frame has twisted, crossed fingers. In r13-c1 the face returns only in profile.

Net: 2 of 9 shots are fixed this round. Of the 7 rejected, f01s017-5 has a clean first clip. Any re-roll is a new
spending decision for root.

### Canon start stills, stills-f and stills-g (visual lane, 12 Dec 2026)

Jobs stills-thakurda-ownerfix-20261212f (f01s006-5, settled US$0.0575) and -20261212g (f01s026-10, f01s027-14 and
f01s028-5, settled US$0.0543). Each candidate was checked at full resolution against the Kailas canon (bald crown,
white side hair, white moustache, clean-shaven chin, no goatee, right cast count, no lettering) and, in 026/027/028,
the narrator canon (young, clean-shaven, thin black moustache).

- **f01s026-10: pick stills-g c3** (`stills/stills-thakurda-ownerfix-20261212g/f01s026-10--c3.png`). Kailas: bald
  crown with a thin white forelock wisp at the front, white side hair, white moustache, clean-shaven chin. Kusum is
  young, in a blue sari, hands in her lap. Two figures, no lettering. Unlike the plan, the pair sit on the floor beside
  a water pot rather than on the chouki, and Kailas wears a white jacket and dhoti. The current start still has a goatee
  and a signature mark, so this is a clear improvement. Root action after the rebuild: archive
  `clip-sources/f01s026-10.png` (a tracked file), overwrite it in place with this still, then modal-request
  film-clips-thakurda-ownerfix-20261212h. That job is already built from this still (chain `f01s026-10-r14` +
  `-r14-c1`, 1280x704, worst case US$3.10). Its spec reads the still from the stills folder, so the job does not
  depend on the overwrite. The clip pick follows only after its frame check.
  - Rejected for this shot: c1 has a goatee and pseudo-text ("kailas babu 1077") on the wall. In c2, Kailas passes,
    but Kusum has silver hair and reads as an old woman.
- **f01s027-14: no pick.** c1 has a goatee. c3 has a full white beard. c2 is the closest: clean chin, white moustache,
  and a narrator who matches his canon exactly. But Kailas has a full head of swept-back white hair (no bald crown),
  so it fails the crown rule.
- **f01s028-5: no pick.** c1's moustache runs down into side whiskers, with stubble hatching across the chin and jaw,
  which reads as a beard. c2 and c3 have a goatee or beard. The narrator stands with his back to the camera in all
  three.
- **f01s006-5: no pick.** c1 is canon in the face (bald crown with a small tuft, white side hair, white moustache,
  clean chin), but it shows three hands: two fists on the face of the rug plus a third hand at the top right corner.
  c2 and c3 have full white beards.

After three rounds the model keeps putting a beard on Kailas in these three shots. Another reroll is a spending
decision for root. A fix by hand (painting out the chin hair on 027-14 c2, or the third hand on 006-5 c1) would be a
retouch job, and that is root's call.
