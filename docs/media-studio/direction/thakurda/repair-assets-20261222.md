# Thakurda: repair assets and exact edit specifications, 22 December 2026

**Status: PROPOSED.** Made by the direction lane; the maker does not approve them. Every clip and every cut
below needs an independent review on the cut itself. Nothing here is an acceptance.

What this is: the written repair direction (`repair-direction-20261222.md`) turned into isolated clips that
can be laid on the timeline, the edit list for each repaired scene, the concrete no-generation path for
scene f01s008 shot 7, and a tool that shows a candidate for the Version 2 shot 4 between its neighbours.
**No generation and no paid call was made.** Every clip is a re-framing of a still the title already has: one
bicubic resampling of a rectangle, no model, no paint, no frame of any animated clip, and the rejected
frozen-hand trial is not used anywhere. The author's words are not touched and no narration time changes.

The title folder was only read. Media was restored there by `media-pull` beside existing indexes (git-ignored
files; no tracked file changed).

## 1. The clips

Format: 1920x1080, 24 fps, H.264 (libx264 medium, crf 15), yuv420p, no audio, no burned caption (captions
are re-burned from the cue file). Each clip has **12 handle frames before and 12 after** its slot; the camera
move runs through the handles, so a cut may slide inside them. "Slot" is frames of live cut j
(`film-01-live-1080p-full.mp4`, sha256 prefix `8df59ffc`; frame = seconds x 24), first to last inclusive.
Cut j itself and its animated clips were not reachable, so the slot numbers come from the plans of commit
`edf4a7cc` and are **restated by the timeline owner on j**.

Where they are: in the private media store, listed by sha256 in
`repair-assets-20261222/clips/.media.json` (restore with `eav media-pull --root docs/media-studio/direction/thakurda
docs/media-studio/direction/thakurda/repair-assets-20261222`). Recipes (source still, its sha256, the two
rectangles, the easing): `repair-assets-20261222.json`. Hashes of the decoded frames and all measurements:
`repair-assets-20261222.results.json`. To rebuild a clip, or to re-cut one for a different slot:
`python3 repair-tools/render_repairs.py --recipes repair-assets-20261222.json --root production/audiovisual/thakurda
--out <folder> [--only ID] [--slot ID=IN:OUT]` (needs numpy, opencv, ffmpeg).

| Clip | sha256 | frames (head+slot+tail) | slot in j | source still (kind) | size-up |
|---|---|---|---|---|---|
| `THK-F2-W2-twoshot` | `1815244b4838d461cedfb08433f2cabc67ff0b346ce2b9812a98eb183f439960` | 181 (12+157+12) | 11696-11852 (08:07.333-08:13.875) | `clip-sources/f01s008-7.png` `de8f09a8` (clip start still (never animated)) | 2.35x |
| `THK-F2-A-listener` | `917c68fb1690d9a9af190d925ecf3ab02050e2bca2ceb37b57e7433fc48e8f1c` | 107 (12+83+12) | 11770-11852 (08:10.417-08:13.875) | `clip-sources/f01s008-7.png` `de8f09a8` (clip start still (never animated)) | 2.43x |
| `THK-F2-B-giver` | `d44711bb0899ab97b454518324aa2e6cfd14b585fe4c6d4afd1a946e26680257` | 152 (12+128+12) | 11853-11980 (08:13.875-08:19.208) | `clip-sources/f01s008-7.png` `de8f09a8` (clip start still (never animated)) | 2.48x |
| `THK-F2-E2a-neighbours` | `3abedcc1a208e66f91be02088e48d9651089cf80f8ae52d48779429f7d9531b2` | 107 (12+83+12) | 11770-11852 (08:10.417-08:13.875) | `stills/retouch/f01s008-3--c1-1.png` `f7bcc8d4` (j still (shot 3)) | 1.71x |
| `THK-F2-E2b-tin` | `432790d312ccc07092332920b5bc909f831a0e41373cc5ca9ca6c21dbe35b5db` | 152 (12+128+12) | 11853-11980 (08:13.875-08:19.208) | `stills/stills-ed96d9b7-c1of4/f01s008-6--c1.png` `3784b573` (j still (shot 6)) | 1.77x |
| `THK-F3-S2-hold-fallback` | `81b885337b54fa070c66ddc6d9cdc5d989356ed99411189ef2c9878addc11420` | 83 (12+59+12) | 13422-13480 (09:19.250-09:21.708) | `stills/stills-thakurda-identity-redo/f01s010-1--c3.png` `f6243e94` (j still (shot 1)) | 1.89x |
| `THK-F3-S3-invitation` | `95d2afbfc9577c7681ab1f08b5d18f1ed62bfcb03ac93cce65c7c5e4f5b6466a` | 189 (12+165+12) | 13481-13645 (09:21.708-09:28.583) | `stills/stills-thakurda-identity-redo/f01s010-3--c2.png` `ffab5e45` (j still (shot 3)) | 1.54x |
| `THK-F3-S6-sky-tumbler` | `317e51debd4594507c3237deb32adafcb5f8aa8e669e631d8d8b0170b0e70abb` | 131 (12+107+12) | 13895-14001 (09:38.958-09:43.417) | `stills/stills-ed96d9b7-c1of4/f01s010-5--c1.png` `d51b917f` (j still (shot 5)) | 1.93x |
| `THK-F5-K1-kusum` | `d4d9462656381bdec682565c28b832d39fa081faa2fad4c5411a6db26d67b087` | 101 (12+77+12) | 32918-32994 (22:51.583-22:54.792) | `stills/stills-ed96d9b7-c4of4/f01s023-8--c1.png` `6aedb86f` (PROXY: the unedited candidate behind j shot 8; j used an edited version that is not reachable here) | 1.50x |
| `THK-F5-K2a-kusum-close` | `b9483a04209faa28efd5ba7873785d64188417ee41f703b439011406510e8b73` | 87 (12+63+12) | 32995-33057 (22:54.792-22:57.417) | `stills/stills-ed96d9b7-c4of4/f01s023-8--c1.png` `6aedb86f` (PROXY: the unedited candidate behind j shot 8) | 2.11x |
| `THK-F5-K2b-kusum-eyes` | `1e4e79f9cd434d06668a724a632603b15154f297d83ff02ae4c48b44327fcd62` | 87 (12+63+12) | 32995-33057 (22:54.792-22:57.417) | `stills/adopt-f01s023-stills-bfc148277a/f01s023-9--c1.png` `64e2de60` (post-j adopted still (shot 9)) | 1.52x |
| `THK-F6-S4-balance-ext` | `49f199624678dcd548d327ad12ea9ee69211dceef169423defcb9425001833cb` | 206 (12+182+12) | 39039-39220 (27:06.625-27:14.208) | `stills/stills-ed96d9b7-c4of4/f01s028-4--c1.png` `32932503` (j still (shot 4)) | 1.53x |
| `THK-F6-S5a-face-canon` | `9c4babbb87710f866d8f8c40240cf5bd11179dc68565186ab1bb7a67d8018360` | 131 (12+107+12) | 39221-39327 (27:14.208-27:18.667) | `stills/adopt-f01s028-stills-209f6874da/f01s028-3--c1.png` `bdf08b10` (post-j adopted still (shot 3), frozen-canon face) | 1.74x |
| `THK-F6-S5a-face-jfamily` | `842b0b5a9afb87257fdf1b3889840f0420d2f3ec47471e551dbc8c2c5d48afe2` | 131 (12+107+12) | 39221-39327 (27:14.208-27:18.667) | `stills/stills-ed96d9b7-c4of4/f01s028-3--c1.png` `2b8d3d26` (j still (shot 3), goatee family) | 1.74x |
| `THK-F6-S5b-youngman` | `0bddb51c3fef32a4fe595459de2fac4ca06bac4c2077bf84dd06c2b09f7b4c8e` | 84 (12+60+12) | 39328-39387 (27:18.667-27:21.167) | `stills/stills-ed96d9b7-c4of4/f01s028-13--c1.png` `b7ccb359` (j still (shot 13)) | 1.64x |
| `THK-F6-S6-speaker-canon` | `d3499d2124ebcdff3c625ea35ed619be2bfebfb114e675412c36cf0cd7aff96d` | 154 (12+130+12) | 39388-39517 (27:21.167-27:26.583) | `stills/adopt-f01s028-stills-209f6874da/f01s028-8--c1.png` `1ed96d23` (post-j adopted still (shot 8), frozen-canon face) | 1.62x |
| `THK-F6-S6-speaker-jfamily` | `4e702c2fd8e69f6828970cc59b3a7124c97cc29144fa6c8faeb722b9c7299ae3` | 154 (12+130+12) | 39388-39517 (27:21.167-27:26.583) | `stills/retouch/f01s028-8--c1-1.png` `30daf92b` (j still (shot 8, retouched)) | 1.62x |

What each one looks like (contact strips looked at by the maker, said plainly) and what to check first:

| Clip | Honest look | Reviewer checks first |
|---|---|---|
| `THK-F2-W2-twoshot` | Both heads whole, the old man looking up at the standing neighbour, the white packet at the bottom edge with the top of the fist; the seated hands are below the frame. Softer than a full-frame still. | softness on a 1080p screen and a phone; that no part of the seated hands enters at the bottom edge on any frame |
| `THK-F2-A-listener` | The old man chest up, worried brows, looking screen left; his shadow on the wall; no hand in frame. Soft. | in the E1 variant, the jump from the last moving frame back to the pose of the first frame (expression or position reset) |
| `THK-F2-B-giver` | The neighbour in profile, the whole fist and packet at his chest, window behind him; the frame settles toward the packet. The softest clip of the set. | softness; the fist and packet at full size on the last frames |
| `THK-F2-E2a-neighbours` | Three seated men laughing. The black-haired one has a grey beard and a white wrap, so he is not the man with the packet; several hands are in frame. Weak as a stand-in. | whether a viewer takes the bearded man for the giver; the hands at full size |
| `THK-F2-E2b-tin` | The open brass tin with tobacco leaves on the floor, a rug edge and a door behind. Clean, no person. | that the tin is not felt as a repeat of 08:01.8 |
| `THK-F3-S2-hold-fallback` | The thin grey-haired old man beside his hookah, hands in his lap. Cut straight to the invitation picture it shows a narrower, greyer face than that one. | the face against THK-F3-S3 across the cut: not recommended unless the sandals picture cannot be had |
| `THK-F3-S3-invitation` | The old man leaning forward, wide eyes, both hands held open toward us; slow push in. Both hands are in frame for the whole 6.9 s. | both hands at full size; whether 6.9 s on one picture stalls |
| `THK-F3-S6-sky-tumbler` | Barred window, hazy rooftops, a brass tumbler and bowl on the sill, small, at the bottom; the cloud is faint. It reads as the window more than as the water. | whether the tumbler reads at phone size; the cut from the wider use of the same picture (a step in of 1.26x) |
| `THK-F5-K1-kusum` | Kusum facing us, fists raised and clenched, mouth open, the bed behind; still for one second, then a slight push. Proxy picture. | re-render from the picture cut j really uses; her teeth and fists at full size |
| `THK-F5-K2a-kusum-close` | The same picture, head and shoulders, wide eyes, mouth open, no tear visible; fists out of frame. Soft. Proxy picture. | that the step in from K1 is felt as a cut and not a twitch (it is 1.38x); softness |
| `THK-F5-K2b-kusum-eyes` | Extreme close-up of her angry eyes, one brow down. Flatter, cleaner drawing and a brighter orange room with a candle: a visible change of look and place after K1. | the change of drawing and room after K1; use only if K2a fails |
| `THK-F6-S4-balance-ext` | The brass balance, a garland on one pan and a tied paper bundle on the other, window behind; slow push, crisp. | that the glide has not visibly slowed against j |
| `THK-F6-S5a-face-canon` | The bald old man with white tufts and moustache looks straight at us, eyes wide, white kurta, windows behind; the push starts slowly and ends fast. | whether the accelerating push reads as being drawn in; the face against the pictures of shots 3 and 8 the timeline will carry |
| `THK-F6-S5a-face-jfamily` | The same move on the picture cut j uses: grey hair, moustache and goatee, grey jacket. Only for a timeline that keeps the goatee pictures. | the same, in the goatee family |
| `THK-F6-S5b-youngman` | The young man close, eyes down, brows drawn, thin moustache; nothing moves. | that 2.5 s of a held picture after a fast push feels like stillness inside the embrace, not a stall |
| `THK-F6-S6-speaker-canon` | The bald old man smiling through tears, close. He wears a dark wrap and a courtyard gate is behind him, unlike the white kurta and window room of S5a. | dress and background against S5a; the tear lines at full size |
| `THK-F6-S6-speaker-jfamily` | The goatee version of the same close-up, dark wrap, same courtyard behind. | the same |

Proof sheets (private store, `repair-assets-20261222/proofs/.media.json`): `proof-F2-shot7-before-after.png`,
`proof-all-assets-strips.png` (first, middle, last slot frame of every clip), `proof-new-cuts.png` (the two
frames on either side of every new cut).

## 2. Scene f01s008 shot 7: the no-generation path, made concrete

Shot 7 is the animated clip in j frames 11696-11852 (08:07.333-08:13.875); shot 8 is 11853-11980; the hookah
starts at 11981. Recorded damage: a split hand at frames 11781-11783, smeared fingers and palms at
11805-11822, the packet thinning by 08:13.57. Looked at here at native size: in the
clip's own start still the seated man's two hands already lie crowded on his shin, the hardest place in
the picture, and that is where the animation breaks; the standing man's fist with the packet is whole.
So the repair keeps the men, the packet and the eyeline and never shows the seated hands.

**Recommended, variant E3 (new): no moving frame at all.**

| j frames | time | clip | words under it |
|---|---|---|---|
| 11696-11852 (157) | 08:07.333-08:13.875 | `THK-F2-W2-twoshot` replaces the animated clip | প্রায়ই পাড়ার কেহ না কেহ দুই এক সের তামাক কিনিয়া লইয়া গিয়া তাঁহাকে বলিত, |
| 11853-11980 (128) | 08:13.875-08:19.208 | `THK-F2-B-giver` replaces j shot 8 (the three other men) | ঠাকুর্দ্দামশায় একবার পরীক্ষা করিয়া দেখ দেখি, ভাল গয়ার তামাক পাওয়া গেছে। |
| 11981 on | 08:19.208 | as in j (hookah, then the answer) | |

What the viewer sees: the neighbour standing with the packet at his chest and the old man looking up at
him, one held two-shot for the whole sentence; then the same neighbour alone as his white lie is spoken,
the frame settling toward the packet in his fist; then the hookah and the answer. Why it is truthful: both
pictures are the scene's own first frame, re-framed; one packet, one hand, one screen direction; nothing is
invented and nothing is frozen out of the animation. What it costs: the small movement of the clip is lost,
and the two-shot is held 6.5 s with only a 4 per cent push.

**Variant E1 (the direction's first choice), kept available:** the animated clip from 11696 to 11769, then
`THK-F2-A-listener` on 11770-11852, then `THK-F2-B-giver`. Cut C = frame 11770 (08:10.417) is the word onset
after the pause measured at 08:10.336-08:10.413 in the unit recording cut j uses (piece sha256 prefix
`a019f6c7`), eleven frames before the earliest recorded damage. It holds only if the timeline owner finds
every hand whole through frame 11769 at full size; if not, use E3. E1 carries a risk E3 does not: after 3 s of
motion the old man returns to the pose of the clip's first frame.

**Fallback E2:** `THK-F2-E2a-neighbours` (11770-11852) and `THK-F2-E2b-tin` (11853-11980). Not recommended: the
only black-haired man in that picture is bearded and dressed differently, so the giver is lost.

Measured (section 5): the new cuts inside the passage step 5.3 to 14.0 Delta E against 9.2 and 11.9 for
j's own two cuts there, and the cut out to the hookah steps 34.8, as j's does (35.4); no flicker (largest
frame-to-frame luma step 0.13 of 255). The weakness is sharpness: the re-framed clips measure 16 to 43
against 69 to 126 for the neighbouring full-frame pictures. That is the
first thing to judge by eye. If it fails, the still needs a clean enlargement or the replacement picture
NA-08-GIVER of the direction; both are generation and are not requested here.

## 3. Edit lists for the repaired scenes

Frames are j frames, inclusive. Narration, room and score are not moved by any row; every cut time of j
that is not listed stays. Words are copied from the title's timing records of commit `edf4a7cc`.

**Scene f01s008 (08:07-08:19):** section 2. Breath kept: the cut into the two-shot at frame 11696 sits inside
the pause 08:07.134-08:07.564 that precedes the sentence. Held reaction: the old man's upward look, the whole
sentence long.

**Scene f01s010 (09:19-09:43), the invitation.**

| j frames | time | picture | words | why |
|---|---|---|---|---|
| 13422-13480 (59) | 09:19.250-09:21.708 | the sandals at the threshold, 1.2x closer than at 09:11.8, glide reversed: **not built** (see below); stand-in `THK-F3-S2-hold-fallback` | সকলে বিদায় লইবার কালে বৃদ্ধ | leave-taking, without the bearded stranger |
| 13481-13645 (165) | 09:21.708-09:28.583 | `THK-F3-S3-invitation` (shot 3 brought forward 2.39 s) | হঠাৎ বলিয়া উঠিতেন, / সে যেন হল, / তোমরা কবে আমার এখানে খাবে বলদেখি ভাই? | the cut lands in the gap 09:21.572-09:21.830 before the second phrase; he is on screen for all of his own invitation |
| 13646-13894 | 09:28.583-09:38.958 | shots 4 and 5 as in j | | |
| 13895-14001 (107) | 09:38.958-09:43.417 | `THK-F3-S6-sky-tumbler` replaces the bearded man with the fan | ঠাণ্ডা হোক্‌, / নইলে এ গরমে গুরু ভোজনটা কিছু নয়। | the sky he hopes will rain, then the water; the rain follows at 14002 |

The sandals picture: the file of that name in the container (`stills/retouch/f01s009-14--c1-1.png`) shows
three sandals, an odd number, and is not the picture j uses (j's is a later edit that is in no media index).
No clip was built from it. Recipe for the timeline owner, on j's own sandals picture: the film's full frame
enlarged 1.2x about the sandals, gliding out 3 per cent, 59 frames plus handles, `ease` both. The stand-in
is weaker than the sandals: it puts two different drawings of the old man back to back.

**Scene f01s023 (22:51-22:57), Kusum.**

| j frames | time | picture | words | why |
|---|---|---|---|---|
| to 32917 | to 22:51.583 | shot 10 as in j only if its frames show no distorted face; otherwise its adopted still | | timeline owner's frame check |
| 32918-32994 (77) | 22:51.583-22:54.792 | `THK-F5-K1-kusum`: nothing moves for 24 frames, then a 2 per cent push | “আমার দাদামশায় তোমাদের কি করেছেন— | her face owns her first question; the held second is her breath |
| 32995-33057 (63) | 22:54.792-22:57.417 | `THK-F5-K2a-kusum-close` replaces the smiling old man (alternative `THK-F5-K2b-kusum-eyes`) | কেন / তোমরা তাঁকে ঠকাতে এসেচ— | we stay with her through both questions; the cut sits in the pause 22:54.660-22:54.905 |
| 33058 on | 22:57.417 | shot 12 and after as in j | | her third question breaks over the young man's still back |

Keep the pauses 22:54.660-22:54.905, 22:57.222-22:57.620 and 22:59.049-22:59.535 untouched. The score move of
the direction (phrase down to silence by 22:51.2) needs the scene's stems and is the timeline owner's.
Both Kusum clips are built on the unedited candidate behind j's shot 8, because j's edited picture is in
no media index: the rectangles in the recipe apply to j's picture if its composition is the same, and the
clips must be re-rendered from it before review.

**Scene f01s028 (27:06-27:26), the embrace that is told and not shown.**

| j frames | time | picture | words | why |
|---|---|---|---|---|
| 39039-39220 (182) | 27:06.625-27:14.208 | `THK-F6-S4-balance-ext` (shot 4 held 41 frames longer, same glide rate) | যদিও নয়নজোড়ের বাবুদের সহিত আমাদের বংশমর্যাদার তুলনাই হইতে পারে না / তথাপি— / প্রস্তাবটা শেষ | the proposal hangs in the scales through the pause 27:13.182-27:14.220 |
| 39221-39327 (107) | 27:14.208-27:18.667 | `THK-F6-S5a-face-canon` (or `-jfamily`): push from 1.00 to 1.22, slow then fast | হইবামাত্র বৃদ্ধ আমাকে বক্ষে আলিঙ্গন করিয়া ধরিলেন, এবং আনন্দবেগে বলিয়া উঠিলেন— | first person narration: his face comes to us |
| 39328-39387 (60) | 27:18.667-27:21.167 | `THK-F6-S5b-youngman`, held still | (the same sentence continues) | the young man inside it; the only fully still picture of the passage |
| 39388-39517 (130) | 27:21.167-27:26.583 | `THK-F6-S6-speaker-canon` (or `-jfamily`) replaces the full-bearded man | আমি গরীব— / আমার যে এমন সৌভাগ্য হবে তা / আমি জানতুম ভাই— | the speaker is the man who was sitting |
| 39518 on | 27:26.583 | shot 7 and after as in j | | |

Cut P = frame 39328 (27:18.667) sits in the pause measured at 27:18.610-27:18.752 in the unit recording
`f01s028-003` of the title's narration job (its length equals j's unit), later than the direction's estimate
of 27:18.0-18.4; which word precedes it is for a Bengali listener or the timeline owner to confirm. The
animated clip of shot 5 leaves the film. The pictures adopted after j for shots 3, 8 and 15 of this scene
were restored and looked at: they are the frozen-canon old man (bald crown, white tufts, moustache, clean
chin). Use the canon pair only if the timeline carries the canon pictures for shots 3, 8 and 15 as well;
otherwise the j-family pair, so that no cut changes his face. This repair removes the contradiction and the
stranger; it does not show the embrace. That still needs the new picture NA-28-EMBRACE (generation, and a
spending decision).

## 4. Version 2, scene f01s008: the timed shot 3 -> 4 -> 5 template

`repair-tools/continuity_345.py --root production/audiovisual/thakurda --candidate <still or clip> --label
A_NEIGHBOUR|B_KAILAS --out <folder> [--crop-source <png> --crop-bbox x0,y0,x1,y1]`

It lays the candidate into the shot 4 slot (scene 15.489-19.163 s, 88 frames) between the scene's present
shot 3 picture (sha256 prefix `0e202be7`, 126 frames) and shot 5 picture (`669dbc9d`, 107 frames), with each
shot's planned camera move and the real narration of 10.248-23.629 s built from the two unit pieces the
scene's voice record names (pinned by sha256; `media-pull` the pieces folder first). A clip candidate must
play the whole slot at 24 fps: it is never frozen, looped or slowed. Outputs: the 321-frame sequence with
sound, a 3x3 contact strip, the two cut pairs, and a JSON with
- measured: Delta E and L* step at both cuts (and the 3 -> 5 step the neighbours have between themselves,
  10.05), sharpness ratio and flat-area grain at both cuts, mean L* of shot 4 against the daylight criterion
  (at least 65), flicker inside shot 4, and, with the crop arguments, SSIM against the enlarged crop
  (criterion: at most 0.85);
- cut rhythm: the words under each shot and the breaths in the span (12.837-13.166 and 18.989-19.338 s);
  cut 3-4 is the join of two narration units, cut 4-5 at 19.163 s falls inside the second breath;
- by eye, left empty for the independent reviewer: eyeline direction per shot, screen position of the
  followed face (0 to 1), whether screen direction holds across both cuts, seated or standing and the carved
  chouki, chadar colour and shoulder, shirt or kurta, hair and moustache, exactly one face, no hand, limb
  or mouth artefact, whether the address reads across 3-4-5, native-size inspection, emotional effect,
  phone-size read. The expected answers are printed beside them from the fixed section 4 criteria.

It was run once as a dry run on the round-5 picture that is already rejected (a tool test, not a
candidate): 321 frames, decodes, sound in place. The tool judges nothing. Two things it made visible, for
whoever reviews the real candidates: shot 5 shows only white or bald heads from behind, so the black-haired
young neighbour of shot 3 is missing whatever shot 4 is; and the neighbours are framed by a centre crop of
their square pictures, so if the Version 2 timeline frames them otherwise the boxes in the script must be
set to match before the numbers are read.

## 5. Measurements

Flicker = largest change of mean luma between consecutive frames (of 255). Sharpness = variance of the
Laplacian of the middle slot frame. Cut step = Delta E (CIE76) between the mean L*a*b* of the frames on
either side. "proxy" = an animated neighbour stood in for by its start still. "j reference" rows are cuts
cut j already has, for scale.

| Clip | decodes, frames | flicker | sharpness | mean L* first-last |
|---|---|---|---|---|
| `THK-F2-W2-twoshot` | yes, 181 | 0.075 | 39 | 38.5-38.3 |
| `THK-F2-A-listener` | yes, 107 | 0.088 | 30 | 44.3-44.8 |
| `THK-F2-B-giver` | yes, 152 | 0.098 | 16 | 39.2-39.9 |
| `THK-F2-E2a-neighbours` | yes, 107 | 0.132 | 167 | 47.7-48.0 |
| `THK-F2-E2b-tin` | yes, 152 | 0.090 | 50 | 36.1-35.8 |
| `THK-F3-S2-hold-fallback` | yes, 83 | 0.096 | 43 | 34.8-34.9 |
| `THK-F3-S3-invitation` | yes, 189 | 0.097 | 84 | 38.1-37.9 |
| `THK-F3-S6-sky-tumbler` | yes, 131 | 0.099 | 56 | 59.8-61.0 |
| `THK-F5-K1-kusum` | yes, 101 | 0.082 | 38 | 25.4-25.4 |
| `THK-F5-K2a-kusum-close` | yes, 87 | 0.083 | 18 | 25.9-25.6 |
| `THK-F5-K2b-kusum-eyes` | yes, 87 | 0.071 | 78 | 44.1-44.5 |
| `THK-F6-S4-balance-ext` | yes, 206 | 0.127 | 142 | 21.4-22.3 |
| `THK-F6-S5a-face-canon` | yes, 131 | 0.193 | 99 | 44.9-46.2 |
| `THK-F6-S5a-face-jfamily` | yes, 131 | 0.279 | 88 | 39.2-42.5 |
| `THK-F6-S5b-youngman` | yes, 84 | 0.002 | 39 | 31.8-31.8 |
| `THK-F6-S6-speaker-canon` | yes, 154 | 0.069 | 55 | 37.7-37.8 |
| `THK-F6-S6-speaker-jfamily` | yes, 154 | 0.097 | 43 | 35.8-36.1 |

| Cut | kind | Delta E | L* step | sharpness before / after |
|---|---|---|---|---|
| F2-j-6-to-clip | j reference (proxy) | 11.9 | +2.1 | 85 / 126 |
| F2-j-clip-to-8 | j reference (proxy) | 9.2 | +4.1 | 126 / 120 |
| F2-j-8-to-9 | j reference | 35.4 | +14.7 | 111 / 69 |
| F2-6-to-W2 | new | 9.1 | -1.2 | 85 / 43 |
| F2-W2-to-B | new | 5.3 | +0.9 | 39 / 17 |
| F2-clip-to-A | new (proxy) | 10.9 | +2.5 | 126 / 33 |
| F2-A-to-B | new | 14.0 | -5.7 | 31 / 17 |
| F2-B-to-9 | new | 34.8 | +20.4 | 16 / 69 |
| F2-clip-to-E2a | new (proxy) | 12.2 | +5.9 | 126 / 160 |
| F2-E2a-to-E2b | new | 12.6 | -11.9 | 179 / 49 |
| F3-j-1-to-2 | j reference | 7.8 | +6.7 | 64 / 130 |
| F3-1-to-S2hold | new | 2.6 | +0.5 | 64 / 46 |
| F3-S2hold-to-S3 | new | 4.3 | +3.2 | 45 / 95 |
| F3-j-5-to-6 | j reference | 16.3 | -15.9 | 108 / 148 |
| F3-5-to-S6 | new | 9.4 | +9.1 | 108 / 56 |
| F3-S6-to-7 | new | 47.0 | -42.3 | 56 / 48 |
| F5-clip-to-K1 | new (proxy) | 6.1 | +5.7 | 16 / 40 |
| F5-K1-to-K2a | new | 2.5 | +0.4 | 37 / 19 |
| F5-K1-to-K2b | new | 23.2 | +18.6 | 37 / 82 |
| F5-K2a-to-12 | new (proxy) | 6.0 | -4.5 | 19 / 39 |
| F6-j-4-to-clip | j reference (proxy) | 37.4 | +33.3 | 142 / 112 |
| F6-j-clip-to-6 | j reference (proxy) | 26.4 | -19.3 | 112 / 70 |
| F6-S4-to-S5a-canon | new | 23.5 | +22.6 | 143 / 108 |
| F6-S5a-canon-to-S5b | new | 15.7 | -14.3 | 76 / 39 |
| F6-S5b-to-S6-canon | new | 7.1 | +5.9 | 39 / 57 |
| F6-S6-canon-to-7 | new | 7.3 | -5.2 | 61 / 27 |
| F6-S4-to-S5a-jfamily | new | 18.0 | +17.0 | 143 / 94 |
| F6-S5b-to-S6-jfamily | new | 5.9 | +3.9 | 39 / 44 |

Reading: no clip flickers (the largest step, 0.28, is the fast end of the embrace push). In scenes 8, 10
and 28 every new cut but one steps no more than the largest j cut measured in the same passage (35.4, 16.3
and 37.4); the one is F3-S6-to-7 (47), the scene's own change from the bright sky to the dark rain picture,
whose j counterpart was not measured. Scene 23 has no j reference here; its K1-to-K2b step (23) is the
change of look that makes K2b the alternative and not the choice. Sharpness is the open question for
every clip enlarged more than about 2x (W2, A, B, K2a). No grain was measured on the repairs because cut j
has no grain stage. These numbers are not a verdict.

## 6. Inventory of open visual and staging defects

State: **specified** (written, nothing built), **asset made**, **needs generation**, **needs Codex** (timeline
owner), **needs owner** (a decision, or a native listener). "No-gen" = repairable from existing material.

| Id | Scene / shot | j time | What is wrong | Sev. | Route | No-gen | State |
|---|---|---|---|---|---|---|---|
| F1 | opening, first pictures of the old man | 00:00-00:28 | four different elders before the story starts | high | direction F1-A/B | yes | specified (not built in this pass) |
| F2 | f01s008 shots 7-8 | 08:07-08:19 | hands break in the animation; the packet changes owner at the cut | high | E3 (new), E1, E2 | yes | asset made |
| F2-N1 | f01s008 shot 7 start still | 08:07 | seated hands crowded in the still itself; any frame that shows the lap fails | medium | framed out in every clip | yes | asset made |
| F3 | f01s010 shots 2 and 6 | 09:19-09:43 | a bearded, grinning other man speaks the old man's invitation | high | E1 | yes | asset made |
| F3-S | f01s010 shot 2 slot | 09:19-09:21.7 | sandals insert: j's picture not reachable; the container file has three sandals | medium | recipe in section 3 | yes | needs Codex |
| F3-V | f01s010 | 09:24 | the grandfather's voice heard as younger | medium | listener sheet L4 | n/a | needs owner |
| F4 | f01s020 shot 12 | 20:10-20:12 | a word possibly spoken three times | medium | native listener first (direction, finding 4) | n/a | needs owner |
| F5 | f01s023 shots 10-11 | 22:51-22:57 | the film cuts from her accusation to the victim smiling | high | E1 | yes | asset made (proxy source) |
| F5-C | f01s023 shot 10 and score | 22:47-23:08 | distorted face in the animated take; phrase music over her line | high | frame check; stems | yes | needs Codex |
| F6 | f01s028 shots 4-6 | 27:06-27:26 | two men apart under "clasped me to his chest", then a stranger speaks | high | E1 | yes | asset made |
| F6-G | f01s028 shot 5 | 27:14-27:21 | the embrace itself is never shown | high | NA-28-EMBRACE | no | needs generation |
| F6-N1 | f01s028 shots 3 and 8 pictures | 27:03, 27:21, 27:31 | white kurta in a window room, then dark wrap before a courtyard gate (both picture families) | medium | edit of one picture, or accepted | no | needs generation |
| F7 | ending | 28:01-28:20 | last narration, piano decay and logo (sound) | medium | direction F7-E1, stems | yes | needs Codex |
| R-FACES | several | 02:24.2, 05:14.6, 05:42.3, 07:38.2, 08:24.8 | the old man's face changes between neighbouring pictures | medium | canon-matched pictures | no | needs generation |
| R-DRESS | f01s028 | 27:00.3, 27:40.5 | the narrator's dress differs between pictures | low | canon-matched pictures | no | needs generation |
| N-BANDS | pictures f01s010-5, f01s028-8, f01s028-13, f01s023-6 | 09:33.5, 27:31.6, 27:53.3, scene 23 shot 6 | black bands inside the 1344x768 picture; could show as bars at full frame | low, untested | check on j; crop inside the picture rows | yes | needs Codex |
| N-PAN | all drift shots | whole film | read in the render code, not confirmed on j: the plans' sideways drift is applied as a fraction of a pixel, so drifts are plain 3 per cent pushes | low | timeline owner's call | yes | needs Codex |
| V2-4 | Version 2, f01s008 shot 4 | scene 15.5-19.2 s | the address has no qualifying picture | high | the one authorised run (another worker); template in section 4 | no | needs generation (authorised) |
| V2-5 | Version 2, f01s008 shot 5 | scene 19.2-23.6 s | no black-haired young neighbour among the five backs, against shot 3 | medium | a further round is the owner's | no | needs owner |

Counts: 19 rows. asset made 5, specified 1, needs Codex 5, needs generation 5, needs owner 3. Rows
repairable without generation: 11; clips exist here for 5 of them (F2, F2-N1, F3, F5, F6).

## 7. What was not reachable here

- Cut j and every animated clip: in no media index. So no moving frame of shot 7 was measured (the hand
  frames stay as recorded), and the neighbours of some cuts are start-still proxies.
- j's edited Kusum pictures (shots 6 and 8) and j's sandals picture: in no media index.
- Sound: nothing was listened to. Pauses were measured by level only.

## 8. Still open

- Independent review of every clip and cut (FV-1), on cut j, at full size and on a phone. Not done.
- Timeline owner: restate the slots on j; check hands through frame 11769 if E1 is wanted; re-render the
  Kusum clips from j's picture; build the sandals insert; the two score moves.
- Generation, undecided: NA-28-EMBRACE; NA-08-GIVER only if F2 fails review for softness; NA-23-KUSUM only if
  j's Kusum picture fails.
- Native listener: F3-V, F4, the word before cut P.

## 9. Files of this hand-off

`repair-assets-20261222.md` (this file), `repair-assets-20261222.json` (recipes), `repair-assets-20261222.results.json`
(hashes and measurements), `repair-assets-20261222/clips/.media.json` and `repair-assets-20261222/proofs/.media.json`
(private-store indexes), `repair-tools/render_repairs.py`, `repair-tools/verify_assets.py`, `repair-tools/neighbours.json`,
`repair-tools/continuity_345.py`.
