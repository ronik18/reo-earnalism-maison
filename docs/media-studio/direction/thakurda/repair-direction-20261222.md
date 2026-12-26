# Thakurda: repair direction for the seven owner findings

Date: 22 December 2026. Author: the direction lane (a Claude sub-agent working for the integration owner).
Status: PROPOSAL for the timeline owner (Codex, WS-B2). Nothing here is an acceptance, a release decision
or a spending authority. The maker of a repair does not approve it; every repair below names the test an
independent Bengali-speaking viewer runs.

Companion files in this folder: `edl-proposals-20261222.json` (the same edits, machine-readable),
`native-listener-sheet.md` (what a native listener must settle first), `handoff-to-codex.md` (what is needed
from the timeline, and the first-viewer retest sheet).

## 0. Ground rules of this document

**The cut.** Every timecode is on the clock of live cut **j**: `film-01-live-1080p-full.mp4`, recorded
sha256 `8df59ffc…cdbbb`, 1707.652 s, 1920x1080, 24 fps, 518 caption cues (decision row of 14 Dec 2026,
01:39 UTC). The caption clock is the same clock (`film/film-01/film-01-live-1080p-full.srt`). Story time on
the master is the live time minus 24.833 s.

**The shot ids.** Scene and shot ids are those of the j-era plans, read at commit `edf4a7cc`
(`film/film-01/shots/f01sNNN.json` as they stood then). The plans in the checkout today were re-mapped
after j (and `f01s008.json` is the Version 2 plan); they do not describe cut j and must not be used to
place these edits.

**Frame numbers.** Where a frame number is given it is "proxy numbering": frame N sits at N/24 + 0.021 s
in the 1280x720 file the owner's packet measured (40,978 frames). That file's hash (`173fb903…`) is not
recorded anywhere in the repository, so every frame number is an estimate to be restated by Codex on j
itself (handoff item 1). Times are the primary reference.

**What I could inspect.** The caption track; the j-era shot plans, timing rows and mix records; the
decisions log; the stills that exist in this container; the start stills of the animated clips; a dated
face sheet of one animated clip; the dry narration unit recordings (as waveforms and spectrograms only).
**What I could not inspect:** the film itself (no copy of j is in the container), any animated clip in
motion, any sound as sound (I cannot listen), and the j stills that live only in the private store
(marked "not in container" below). Where a statement rests on the owner's packet rather than on my own
eyes it says "packet".

**Two facts that shape every picture repair.**
1. Cut j does not have one Kailas babu. I counted four families of face in the stills j uses: (a) white
   hair, white moustache, clean chin (scene 4 shot 5, scene 10 shots 1, 3, 4, scene 11 shot 1);
   (b) bald crown, white side tufts, white moustache, clean chin, which is the frozen canon
   (`sheets/sheets-thakurda-20261214-l1of5/anchor-kailas-everyday--c2.png`) and appears in j only in the
   re-made animated clips (scene 8 shot 7, scene 28 shot 5); (c) moustache and goatee (scene 3 shot 1,
   scene 23 shot 11, scene 28 shots 3 and 8); (d) full grey or white beard (scene 5 shots 10 and 16,
   scene 8 shot 1, scene 9 shots 2 and 4, scene 10 shots 2 and 6, scene 27 shots 11 and 14, scene 28
   shot 6). A cut between two families is what the owner sees as "age, facial hair and costume change".
   The repairs below remove the cuts where two families collide inside one sentence. They do not make j
   one-faced; only the held Version 2 remake can.
2. Version 2 pictures cannot be cut into j. The Version 2 scene-8 candidates
   (`edit/edit-thakurda-v2-f01s008-round*/`) are a bright white room with blue sky, square frames and a
   different line; j's scene 8 is a warm amber room. The owner's one authorised generation run
   (section S) makes two more pictures of that Version 2 kind, for Version 2 **shot 4**
   (07:53.655-07:57.329 on the j clock). It therefore does not repair 08:11 (shot 7), by subject and by
   look. It stays unspent for its own purpose.

Priority order is the owner's. Verdict words: EXECUTABLE NOW (all sources exist, no generation);
EXECUTABLE AFTER CODEX CONFIRMS (needs a frame number or a file only Codex has); NEEDS LISTENER (blocked
on the native listener); NEEDS GENERATION (existing material cannot do it; said plainly).

---

## Finding 1. Opening character continuity (00:00-00:28, and the first Kailas pictures)

**Where.** Hook card 00:00.0-00:03.5; welcome 00:03.5-00:24.7 (cues 1-7: "নমস্কার, এই অনুষ্ঠানে আপনাদের
স্বাগত। / আজকের গল্প "ঠাকুর্দ্দা" — রবীন্দ্রনাথ ঠাকুরের রচনা, / আঠারোশো পঁচানব্বই সালের। / নয়নজোড়ের এক
ঋণগ্রস্ত জমিদার-বংশের কথা, কলকাতার / এক প্রতিবেশীর চোখে। / চলুন তাহলে দেখি, সেই প্রতিবেশীর অভিজ্ঞতা
আমাদের / চোখ দিয়ে।"); title collage 00:24.7-00:28.8; scene f01s001 00:28.833-01:31.7.

**What the viewer gets now.** The welcome is four bought animated clips made from four scene-21 stills
(decision of 10 Dec: `f01s021-3--c2`, `-5--c1`, `-6--c1`, `-7--c2`). I saw three of the four source
stills: an elder with a grey stubble beard offering a plate of gold coins; a thin bare-shouldered elder
with a grey beard and a scent flask; a turbaned elder. Packet: at 00:04 a bald clean-shaven elder, at
00:12 the coins, at 00:16 a white-bearded man, at 00:20-24 a clean-shaven turbaned face. Scene 1 then has
no person at all (places and objects), and the first Kailas of the story is a tiny figure at 01:47.5.
I did not see the clips move and did not see the title collage.

**Dramatic problem.** The welcome names one man ("ঠাকুর্দ্দা") and shows four. A first-time viewer cannot
tell which is the grandfather, or whether they are four people. The film spends its first half minute
teaching the viewer not to trust faces, and the later inconsistencies then read as new characters.

**Repair F1-A (EXECUTABLE NOW, picture only, sound and captions untouched).** Rebuild the welcome picture
bed so that it shows one elder once, and otherwise places:

| j time | Picture (existing still, the film's ordinary slow glide) | Words under it |
|---|---|---|
| 00:03.5-00:07.3 | the garlanded doorway of the lodging, `stills/retouch/f01s028-16--c3-1.png` (also the film's last picture: a bookend) | নমস্কার… স্বাগত। |
| 00:07.3-00:14.5 | **the one elder**: Kailas babu with his hookah, faint smile, `stills/stills-thakurda-identity-redo/f01s010-1--c3.png` (sha `f6243e94…`), push in 4 per cent | আজকের গল্প "ঠাকুর্দ্দা"… পঁচানব্বই সালের। |
| 00:14.5-00:18.0 | the shuttered mansion of Nayanjor (the still j uses for scene 10 shot 16) | নয়নজোড়ের এক ঋণগ্রস্ত জমিদার-বংশের কথা, |
| 00:18.0-00:20.0 | the two houses side by side (scene 3 shot 5 still) | কলকাতার এক প্রতিবেশীর চোখে। |
| 00:20.0-00:24.7 | the narrator's barred window with the lit window next door (scene 4 shot 1 still) | চলুন তাহলে দেখি… আমাদের চোখ দিয়ে। |

Crossfades of 0.5 s as now. The welcome's burned captions are re-burned on the new pictures from the
unchanged cues 1-7. The music bed, the voice and the 24.833 s lead-in do not change, so not one story
frame moves.

Why this elder: face family (a) is the one the viewer meets most in the first eleven minutes, and this
still is calm and dignified. Why places: each one is literally what the sentence says (Nayanjor, the
Calcutta neighbour, "through his eyes" as the window that looks next door).

**Smaller alternative F1-B (EXECUTABLE AFTER CODEX CONFIRMS).** Keep exactly one of the four bought clips,
the one whose elder an independent viewer matches to the elder of 09:24, and replace the other three
with the places above. I could not see the clips, so I cannot name the one.

**Title collage (Codex to check).** If the collage at 00:24.7-00:28.8 carries more than one elder tile,
keep one (the same still as above) and give the other tiles to places.

**What stays open after F1.** The story's own early pictures still change family: scene 3 shot 1
(02:24.2, goatee), scene 5 shots 10 and 16 (05:14.6 and 05:42.3, grey beard), scene 8 shot 1 (07:38.2,
white beard), scene 9 shot 2 (08:24.8, white-bearded profile, on "বেশ ভাই, বেশ তামাক।"). No replacement
exists for these in j; they are the Version 2 remake's work. They are listed so the retest does not
report them as regressions of this repair.

**Test T-F1.** A fresh viewer watches 00:00-01:00 once and is asked: "গল্পটা কার কথা? তাঁকে কি আপনি ছবিতে
দেখেছেন? কতজন বৃদ্ধকে দেখলেন?" FIXED if the answer is one old man, the grandfather.

**Risk.** The opening loses bought motion and becomes stills; if it feels flat, F1-B restores one moving
shot. The anchor still shows white hair, not the canon bald crown; it matches j, not Version 2.

---

## Finding 2. Malformed hand, 08:11-08:14 (scene f01s008 shot 7, and shot 8)

**Where.** j shot 7 = animated clip `f01s008-7-t2-c1`, 08:07.350-08:13.863, proxy frames about
11696-11852; cue 149 (08:07.565-08:13.615) "প্রায়ই পাড়ার কেহ না কেহ দুই এক সের তামাক কিনিয়া লইয়া গিয়া
তাঁহাকে বলিত,". j shot 8 = a still, 08:13.863-08:19.210, frames about 11853-11980; cue 150
(08:14.110-08:18.910) "ঠাকুর্দ্দামশায় একবার পরীক্ষা করিয়া দেখ দেখি, ভাল গয়ার তামাক পাওয়া গেছে।". Shot 9
(hookah, 08:19.210-08:20.910) and the elder's answer (scene f01s009 shot 1, 08:20.916, cue 151
"ঠাকুর্দ্দামশায় দুই এক টান টানিয়া বলিতেন,") follow.

**What the viewer gets now.** The clip's start still (`clip-sources/f01s008-7.png`, sha `de8f09a8…`,
which I saw): a black-haired moustached neighbour stands screen left in profile, facing right, an upright
white paper packet held at his chest in his left hand; Kailas babu sits screen right on the white-sheeted
chouki, bald crown, white tufts, drooping white moustache, beige coat, looking up at him. The clip is two
5.04 s generations chained (decision of 13 Dec), so the second generation begins about frame 11817.
Packet and the earlier rejected trial together: a split hand at about 08:10.90-08:10.98 (frames
11781-11783); the seated man's fingers and palms smear from 08:11.875 to 08:12.620 (frames 11805-11822);
the packet thins to a wedge by 08:13.57. Then shot 8, which I saw
(`stills/stills-ed96d9b7-c1of4/f01s008-8--c1.png`, sha `2f878d0e…`): three other men, one in a white cap
holding a small paper cone, and a grey-bearded man in the foreground. So the damage is not only the
hand: at 08:13.86 the packet changes owner, shape and company.

**Dramatic problem.** This is the film's first act of disguised charity: a neighbour brings tobacco and
pretends he wants an opinion. It only works if the viewer follows one packet from one hand to the old
man. The melting hand breaks the spell exactly on the gift, and the next cut hands the packet to a
stranger.

**The rejected trial is not reused.** Freezing the moving frame was rejected by the owner (the hold is
visible, a split hand remained inside it, the cut after it changed clothes). Nothing below holds a frame
of the clip.

**Repair F2-E1, first choice (EXECUTABLE AFTER CODEX CONFIRMS the cut frame).** Cut before the first
damaged frame to the listener, then to the same giver, both taken from the clip's own start still, so the
owner of the packet, the hand that holds it and the screen direction cannot change.

| Order | j time (proxy frames) | Picture | Words |
|---|---|---|---|
| keep | 08:07.350 to **C** (11696 to L) | clip `f01s008-7-t2-c1` from its first frame, untouched, not retimed | প্রায়ই পাড়ার কেহ না কেহ দুই এক সের তামাক… |
| new A | **C** to 08:13.863 (C to 11852), about 3.1 s | **the listener**: reframe of `clip-sources/f01s008-7.png`, source box x 530-1344, y 80-538 (814x458): Kailas babu from the chest up, eyes up and screen left toward the packet that is now just off screen. Glide: push in 3 per cent toward his eyes; the bottom edge must not travel down (his hands stay out of frame). | …কিনিয়া লইয়া গিয়া তাঁহাকে বলিত, |
| new B | 08:13.863-08:19.210 (11853-11980), 5.35 s, **replaces j shot 8** | **the giver**: reframe of the same still, source box x 0-790, y 100-544 (790x444): the neighbour in profile facing right, the white packet at his chest. Glide: drift 2 per cent right, toward the old man off screen. | ঠাকুর্দ্দামশায় একবার পরীক্ষা করিয়া দেখ দেখি, ভাল গয়ার তামাক পাওয়া গেছে। |
| keep | 08:19.210 onward | hookah tail and scene 9 as in j | (answer at 08:21.766) |

**C** is the first replaced frame. Provisional value: frame 11777 (08:10.729), four frames before the
earliest damage on record. Codex sets the real value: L = the last frame in which both of the seated
man's hands and the giver's hand are whole at full size, C = L + 1, then moved earlier (never later) by
up to six frames to sit on a word onset of the narration. If L turns out to be earlier than frame 11744
(08:09.35), so that less than two seconds of the clip survive, drop the clip and start A at 08:07.350.

Sound: nothing is touched. The narration, the room and the score run through unbroken; the neighbour's
line plays over his own picture, and the old man's answer at 08:21.766 arrives where it does now. The
burned captions of cues 149 and 150 are re-burned on the new frames from the same cue file. No frame
before C or after frame 11980 changes, and no cut time changes, so the caption clock holds.

Why it is truthful: both new pictures are the scene's own first frame, re-framed. Nothing is invented.
The order is ordinary coverage: wide (the approach), the listener (he sees what is coming), the speaker
(the white lie), the hookah, the answer. I rendered both reframes at 1920x1080 in scratch and looked at
them: flat line art, both read cleanly, the hands that the animation spoils are outside frame A and the
giver's hand in frame B is the intact hand of the start still.

**Repair F2-E2, fallback (EXECUTABLE NOW apart from C), full-frame j stills only, no reframe of the clip
still.** Use if an independent viewer finds A or B soft beside the neighbouring shots.

| j time | Picture | Words |
|---|---|---|
| 08:07.350 to C | the clip, as in E1 | |
| C to 08:13.863 | the three neighbours, `stills/retouch/f01s008-3--c1-1.png` (sha `f7bcc8d4…`), framed 1.15x on the black-haired moustached man, glide opposite to its use at 07:48.4 | …লইয়া গিয়া তাঁহাকে বলিত, |
| 08:13.863-08:19.210 | the open tobacco tin, `stills/stills-ed96d9b7-c1of4/f01s008-6--c1.png` (sha `3784b573…`), 1.2x tighter than at 08:01.8, glide reversed | …ভাল গয়ার তামাক পাওয়া গেছে। |
| 08:19.210 onward | as in j | |

It is safe (no face can change, no hand is drawn) but weaker: the giver is no longer seen giving, and two
pictures return within twenty seconds of their first use.

**Is the owner's authorised run still the best repair for 08:11? No.** It was authorised for shot 4
(the neighbourhood calling him grandfather, 07:53.7-07:57.3) in the Version 2 remake. Its two candidates
would be Version 2 pictures and would not sit in j's amber room. The existing-material cut E1 repairs
08:11 with no generation at all. Keep the run for shot 4.

**Replacement asset, only if both E1 and E2 fail review: spec NA-08-GIVER.** One still, j's look (warm
amber daylight, brown wall, white-sheeted chouki), 1344x768 native, made by image-edit from
`clip-sources/f01s008-7.png` so the two men stay the same men: the neighbour has stepped one pace nearer
and holds the packet out, low, in both hands, the packet between the two figures; Kailas babu's hands
rest closed on his knees, away from the packet; both faces as in the source; no third person; no
lettering on the packet. This needs generation; it is not requested here.

**Test T-F2.** A fresh viewer watches 07:50-08:30 once. Asked: "কে কী এনেছিল? কার জন্য? বৃদ্ধ কী বললেন?"
FIXED if they say one neighbour brought tobacco for the grandfather, report nothing odd about a hand, and
do not say the man or the room changed.

**Risk.** A is an enlargement of 2.4x from a 1344-pixel still (the clip beside it is itself a 1280-pixel
video enlarged 1.5x, so the step is smaller than it sounds, but it must be looked at on a phone and on a
1080p screen). Residual, not caused by this repair: at 08:24.8 the old man who answers is the white-bearded
profile of scene 9 shot 2.

---

## Finding 3. Age, facial hair, costume and voice change at 09:24 (scene f01s010 shots 2-6)

**Where.** Shot 2, 09:19.266-09:24.094, "সকলে বিদায় লইবার কালে বৃদ্ধ হঠাৎ বলিয়া উঠিতেন,". Shot 3,
09:24.094-09:28.587, "সে যেন হল, তোমরা কবে আমার এখানে খাবে বলদেখি ভাই?". Shot 4, 09:28.587-09:33.536,
"অমনি সকলে বলিত, সে একটা দিন ঠিক করে দেখা যাবে।". Shot 5, 09:33.536-09:38.942, "ঠাকুর্দ্দা মহাশয় বলিতেন,
সেই ভাল, একটু বৃষ্টি পড়ুক,". Shot 6, 09:38.942-09:43.411, "ঠাণ্ডা হোক্‌, নইলে এ গরমে গুরু ভোজনটা কিছু নয়।".

**What the viewer gets now (stills seen).** Shot 1 (09:13.5): thin Kailas babu, white hair, white
moustache, clean chin, hookah. Shot 2 (`stills/stills-42efe319-c1of2/f01s010-2--c2.png`, sha
`902f9e34…`): a different man, short grey beard, receding hair, grey-green shirt, a broad grin and a
raised finger, while three turbaned men walk **in** through the door although the words say they are
leaving. Shot 3: white hair, big white moustache, clean chin, white wrap, both hands held out. Shot 4:
the moustached face again with two young men behind. Shot 6 (`stills/stills-ed96d9b7-c1of4/f01s010-6--c1.png`,
sha `512eb91b…`): grey stubble beard again, black eyebrows, a folding fan. So in twenty-four seconds the
face goes moustache, beard, moustache, moustache, sky, beard. Packet: the grandfather's voice at 09:24 is
markedly younger and lighter, and at 09:24-29 and 09:37-43 it is unclear who is speaking; a possible cut
breath at 09:30-31. I cannot hear any of that.

**Dramatic problem.** This is the film's gentlest comedy: the old man who cannot afford a dinner invites
everyone to one, and everyone helps him postpone it. It needs one fragile, courteous man. The grinning
bearded man with the raised finger is a different temperament as well as a different face, and the
viewer loses who is inviting whom.

**Repair F3-E1 (EXECUTABLE AFTER CODEX CONFIRMS one file), picture only.** Remove the two bearded
pictures; give their time to a prop and to the face the scene already uses.

| j time (proxy frames) | Picture | Words |
|---|---|---|
| 09:13.541-09:19.266 | shot 1 as in j | শুনিয়া ঠাকুর্দ্দা… ঈষৎ হাস্য করিতেন। |
| 09:19.266-09:21.70 (13422-13480) | **the three pairs of sandals at the threshold**: the still j uses for scene 9 shot 14 (job `adopt-f01s009-stills-9b1eade87c`, not in container), framed 1.2x closer than at 09:11.8 with the glide reversed | সকলে বিদায় লইবার কালে বৃদ্ধ |
| 09:21.70-09:28.587 (13481-13645) | **shot 3 brought forward 2.39 s**: `stills/stills-thakurda-identity-redo/f01s010-3--c2.png` (sha `ffab5e45…`), 6.89 s; start at full frame and push in 5 per cent across the whole hold | হঠাৎ বলিয়া উঠিতেন, / সে যেন হল, তোমরা কবে আমার এখানে খাবে বলদেখি ভাই? |
| 09:28.587-09:33.536 | shot 4 as in j | অমনি সকলে বলিত… |
| 09:33.536-09:38.942 | shot 5 as in j (hazy sky, barred window, brass tumbler; `stills/stills-ed96d9b7-c1of4/f01s010-5--c1.png`, sha `d51b917f…`) | ঠাকুর্দ্দা মহাশয় বলিতেন, সেই ভাল, একটু বৃষ্টি পড়ুক, |
| 09:38.942-09:43.411 (13895-14001) | **the same sky still, cut in 1.35x on the brass tumbler of water and the one small cloud**, slow drift up | ঠাণ্ডা হোক্‌, নইলে এ গরমে গুরু ভোজনটা কিছু নয়। |
| 09:43.411 onward | rain, as in j | |

The cut at 09:21.70 sits in the gap the narration already has between "বৃদ্ধ" (ends 09:21.572) and "হঠাৎ"
(starts 09:21.830). The sandals are the right prop: they are what "taking leave" looks like at a Bengali
door, the viewer saw them a few seconds earlier as the guests' sandals, and now the old man calls out
before they are put back on. The old man is then on screen for the whole of his own invitation. For his
reply about the rain the viewer looks at the sky he is hoping will rain, then at the water that would
cool him, and then the rain comes: no face is needed, and the words "ঠাকুর্দ্দা মহাশয় বলিতেন" name the
speaker.

Sound: untouched. No narration is cut; the 09:30-31 breath is a listener question (sheet item L5).

**Voice.** Every quoted line in this film is the narrator's own performance (the take scripts mark the
line only "[warmly]", `takes/eleven-20261202/f01s010-t02.txt`); there is no separate grandfather voice to
restore. So the voice note is a direction question, not a casting fault. First make the picture show the
right speaker (above), then ask the listener (L4). Only if the speaker is still unclear with the right
face on screen is a new take of that one unit worth its credits, directed "slower, lower, an old man's
breath before সে যেন হল"; that decision and its authority are root's and the owner's, not this document's.

**Fallback F3-E2.** If the sandals still is unavailable: hold shot 1's still for 09:19.266-09:21.70,
cut in 1.3x on the face.

**Test T-F3.** A fresh viewer watches 09:05-09:50. Asked: "কে কাকে নিমন্ত্রণ করলেন? নিমন্ত্রণটা হল না কেন?
বৃদ্ধকে কি একই মানুষ মনে হল?" FIXED if the same old man invites the neighbours and they politely put it
off; no mention of another old man.

**Risk.** Shot 3 held for 6.9 s must keep moving or it will read as a stall. Shot 4's Kailas has heavier
eyes than shot 3's; same family, so it stays.

---

## Finding 4. A word that may be spoken three times, 20:10-20:12 (scene f01s020 shot 12)

**Where.** Cue 373 (20:06.584-20:11.356) "ছোটলাটের আগমনসংবাদ শুনিয়াই হাঁপাইতে হাঁপাইতে কাঁপিতে কাঁপিতে";
cue 374 (20:11.356-20:14.356) "ছুটিয়া দ্বারে গিয়া উপস্থিত হইলেন—". Picture: animated clip `f01s020-12-c1`,
20:05.958-20:14.464.

**The three texts agree: twice.** The stored source (`source.json`), the scene text (`plan.json`,
f01s020), the take script (`takes/eleven-20261202/f01s020-t03.txt`: "[breathless] ছোটলাটের আগমনসংবাদ
শুনিয়াই হাঁপাইতে হাঁপাইতে কাঁপিতে কাঁপিতে ছুটিয়া…") and the caption all have হাঁপাইতে twice and কাঁপিতে
twice. So a third কাঁপিতে, if it is there, was added by the voice generation under the "[breathless]"
direction; it is not Tagore's and not the script's.

**What I could establish without ears.** The unit recording whose length matches j exactly is
`narration/narration-elevenlabs-4c5a4e84-u2/f01s020-005.wav` (15.585 s; j's unit runs 20:06.584-20:22.169).
Its spectrogram shows, after a pause at about 3.9 s, nine syllable bursts in three groups of three: one
slow group (about 3.97-4.63 s into the file) and two quick ones (about 4.70-5.10 and 5.13-5.60), then a
gap before "ছুটিয়া" at about 5.95 s. That is what "কাঁ-পি-তে" said three times would look like, and it
puts the third one at about **20:11.71-20:12.18**, after the caption has already changed at 20:11.356,
which is exactly what the packet's listener described. A spectrogram cannot tell কাঁপিতে from the last
হাঁপাইতে, so this is a pointer for the listener, not a finding.

**Dramatic question, not only a fault.** A breathless old man stammering one word too many is in
character, and three is not a mispronunciation. Against that: the film reads Tagore's text, the caption
shows two, and the owner noticed. The default is fidelity to the text; the native listener decides
whether it is heard as an error (sheet item L1).

**Repair F4-E1 (NEEDS LISTENER; then EXECUTABLE by Codex), only if the listener hears three and calls it
a fault.** Remove the last quick group and keep the clock:
- Narration stem only: cut from the zero crossing before the third "কাঁ" to the zero crossing before
  "ছু" of "ছুটিয়া" minus the natural gap; provisional 20:11.71-20:12.18 (0.47 s), to be set on the
  waveform by ear.
- Do not close the gap. Fill it with the same recording's own breath or room tone from the pause at
  about 20:10.4-20:10.5, crossfades of 15 ms, so "ছুটিয়া" starts where it starts now and every later
  cue, cut and music entry stays put. The pause before "ছুটিয়া" becomes about 0.6 to 0.8 s, which suits a man
  catching his breath before he runs.
- Music, effects and picture untouched. Caption cue 373 then matches the audio again; no caption edit.
- Never cut inside হাঁপাইতে হাঁপাইতে, and never shorten the first, slow কাঁপিতে: that one carries the
  tremble.

**Repair F4-E2, alternative.** If the excision leaves a click or an audible hole: replace the span
20:06.584-20:14.356 with the same sentence from one of the two other existing recordings of the unit
(`narration-elevenlabs-4c5a4e84/f01s020-005.wav`, `…-u1/f01s020-005.wav`), time-aligned to end at the
same instant, if the listener confirms that recording says the word twice (L1c). No new generation.

**If the listener hears two, or hears three and finds it natural:** no edit. Then only the caption
timing is wrong: move the boundary between cues 373 and 374 from 20:11.356 to the true onset of "ছুটিয়া"
(about 20:12.5, to be measured), so the caption no longer changes before the words do.

**Test T-F4.** The listener, eyes on the caption, 20:04-20:16: "কাঁপিতে শব্দটা কতবার শুনলেন? লেখার সঙ্গে
মিলল?" FIXED if twice and matching, or if the listener ruled it natural and the caption now changes with
the voice.

**Risk.** An edit inside a breathless run is the easiest place to leave a splice audible; that is why the
gap is filled and not closed.

---

## Finding 5. Kusum's confrontation, 22:52-22:59 (scene f01s023 shots 10-13)

**Where.** Shot 10 (animated clip `f01s023-10-t3-c1`), 22:47.833-22:54.783: "সুতীক্ষ্ণ বিদ্যুৎ বর্ষণ করিয়া
কহিল—" (22:47.912-22:51.186) and "“আমার দাদামশায় তোমাদের কি করেছেন—" (22:51.776-22:54.660). Shot 11,
22:54.783-22:57.421: "কেন তোমরা তাঁকে ঠকাতে এসেচ—" ("কেন" at 22:54.905). Shot 12, 22:57.421-22:59.292:
"কেন এসেচ তোমরা”—". Shot 13, 22:59.292-23:01.600: "অবশেষে আর কোন কথা জুটিল না—". Then shot 14 (her back,
the sari over her head, to 23:06.160), shot 15 (the pumps on the threshold, silent, to 23:07.860) and the
narrator's "কোথায় গেল আমার হাস্যাবেগ!" at 23:07.875. Music in the plan: a melodic phrase on shot 10, a
drone elsewhere; a soft sobbing ambience under the scene from 22:26.6.

**What the viewer gets now.** Shot 10's start still (seen): Kusum from behind, the narrator a small
figure in the lit doorway. Its motion I did not see, but the dated face sheet of this very take
(`qc/f01s023-faces.jpg`) shows frames of a snarling, bared-teeth face, and the production's own review of
14 Dec rejected the take ("No Wan take of this shot ships") after j was built. Shot 11 (j's own file is
not in the container; I saw three sibling candidates): Kailas babu in white pagri with moustache and
goatee, palms joined, **smiling at the camera**, over the words "why have you come to cheat him". Shots
12-15 (candidates seen; j's files not in container): the narrator's still back in the doorway; Kusum's
lips; her back; the pumps.

**Dramatic problem.** This is the hinge of the story: the prank stops being funny because a girl who
loves the old man says so, in tears. At the height of her accusation the film cuts away from her to the
victim beaming. The smile tells the viewer the joke is still working, the opposite of what she is
saying; and it takes her face away on the one line she must own.

**Repair F5-E1 (EXECUTABLE AFTER CODEX CONFIRMS files), picture and one music move; no word is cut.**

| j time (proxy frames) | Picture | Words |
|---|---|---|
| 22:47.833-22:51.60 | shot 10 as in j **only if** Codex's frame check finds no distorted face in these frames; otherwise the reviewed replacement still for shot 10 that was adopted after j (adoption `adopt-f01s023-stills-a3668b3e52`, which re-assigns the stills of shots 9 and 10; not in container, not seen by me) | সুতীক্ষ্ণ বিদ্যুৎ বর্ষণ করিয়া কহিল— |
| 22:51.60-22:54.783 (32918-32994) | **Kusum, the still j uses for shot 8** (rigid by the bed, crying out; job `edit-thakurda-shorts-b1-portrait`, candidate 2, not in container), full frame, no glide for the first second, then push in 2 per cent | “আমার দাদামশায় তোমাদের কি করেছেন— |
| 22:54.783-22:57.421 (32995-33057), **replaces the smiling elder** | **Kusum closer**: the same still cut in 1.3x to head and shoulders, or, better, the close still j uses for shot 6 (job `touchup-shorts-b-crops`, not in container) if her eyes are wet in it | কেন তোমরা তাঁকে ঠকাতে এসেচ— |
| 22:57.421-22:59.292 | shot 12 as in j: the narrator's back, shoulders gone still. Her third question plays **over him**. | কেন এসেচ তোমরা”— |
| 22:59.292 onward | shots 13, 14, 15 as in j | অবশেষে আর কোন কথা জুটিল না—… |

So the viewer stays with Kusum through both "কেন", exactly as the listener's note asked, and lands on the
listener for the last, broken question: her voice breaks over his stillness. His spoken response is
already delayed by the film (her wordlessness, her turned back, 1.7 s of silent pumps); those three shots
are the delay and they are kept whole.

Sound:
- Narration: untouched, not one frame. Do not trim the pauses at 22:54.660-22:54.905,
  22:57.222-22:57.620 or 22:59.049-22:59.535; they are her breath.
- Score: the phrase stem (`f01s023-phrase-743548111`) is brought down to silence by 22:51.2, a fade of
  about 1.2 s starting at 22:50.0, so it has receded **before** "আমার দাদামশায়". From 22:51.2 to 23:07.86
  only the drone, 3 dB under its present level, and the sobbing ambience as now. No piano entry before
  the narrator's line at 23:07.875; if the present mix places a note on the cut at about 23:06-23:08,
  move it to land with "কোথায় গেল আমার হাস্যাবেগ!" or drop it.
- This needs the scene's stems (handoff item 5); the mix record shows they exist as separate stems.

**If a picture of the grandfather is wanted here at all,** it may only be one in which he is not
smiling at us: unaware, small, at his own door. I recommend none. The scene is hers.

**Replacement asset, only if j's Kusum stills fail the identity look (I could not see them): spec
NA-23-KUSUM.** Close-up, Kusum as frozen (`sheets/sheets-thakurda-20261214-l1of5/anchor-kusum-default--c3.png`:
faded blue sari, long plait, small bindi), three-quarter face toward screen right where the narrator
stands, eyes full and angry, a tear on the lower lid not yet fallen, mouth open on a word, chin up; the
dim inner room (`plate-inner-room-night` of the frozen sheets), one candle; no hands in frame; nobody
else. Needs generation; not requested here.

**Test T-F5.** A fresh viewer watches 22:20-23:15. Asked: "মেয়েটি কী বলল? কার জন্য? তখন যুবকের কী হল?
ঠাট্টাটা কি তখনও মজার লাগছিল?" FIXED if they say she accused them of cheating her grandfather, that the
young man was struck silent or ashamed, and that it was no longer funny. REGRESSED if they report a
smiling old man, or cannot say who was hurt.

**Risk.** The same Kusum still returns ten seconds after its first use; the closer framing must be a
clear step in, not a twitch. The 14 Dec reviewer's rejection of shot 10's motion means the first row may
have to be the still.

---

## Finding 6. The missing embrace and the changing elder, 27:15-27:25 (scene f01s028 shots 5-6)

**Where.** Shot 4 (the brass balance), 27:06.623-27:12.488, "যদিও নয়নজোড়ের বাবুদের সহিত আমাদের
বংশমর্যাদার তুলনাই হইতে পারে না তথাপি—". Shot 5 (animated clip `f01s028-5-t9-c1`), 27:12.488-27:21.162:
"প্রস্তাবটা শেষ" (27:12.488-27:13.182), a pause, then "হইবামাত্র বৃদ্ধ আমাকে বক্ষে আলিঙ্গন করিয়া ধরিলেন,
এবং আনন্দবেগে বলিয়া উঠিলেন—" (27:14.220-27:20.784). Shot 6, 27:21.162-27:26.563: "আমি গরীব— আমার যে
এমন সৌভাগ্য হবে তা আমি জানতুম ভাই—". Shot 7 (Kusum's sari and bangle), to 27:31.587. Shot 8 (his tears),
to 27:36.869.

**What the viewer gets now.** The clip's start still (`clip-sources/f01s028-5.png`, sha `2e8d7ae8…`,
seen): Kailas babu, canon face (bald crown, tufts, moustache, clean chin), seated on a red couch; the
narrator standing a pace away with his back to us. They do not touch. The production chose this on
13 Dec ("no embrace, hands away from faces") because an animated embrace had ghosted. Packet: through
27:20 the elder sits apart and raises a hand. Shot 6 (`stills/stills-ed96d9b7-c4of4/f01s028-6--c1.png`,
sha `3a7befe6…`, seen): a different man, a full head of white hair and a full white beard, laughing,
palm raised, in a greenish room. Shot 3 before it and shot 8 after it (seen) are a third face: moustache
and goatee. So the sentence that says "he clasped me to his chest" shows two men apart, and the man who
then speaks is not the man who was sitting.

**Dramatic problem.** This is the release of the whole story: the poor old man forgets his ancestors'
pride and takes the young man to his heart. The film says it and withholds it. A viewer who has just
forgiven the narrator is shown a polite distance, then a stranger laughing.

**The actual gesture needs a new picture (NEEDS GENERATION): spec NA-28-EMBRACE.** One still, not an
animated clip (the animated attempt is the recorded failure). 1344x768, j's warm morning room. Framing:
close two-shot from behind the narrator's left shoulder. We see the back of the narrator's head and his
cream shawl filling the left third; over his shoulder, Kailas babu's face, eyes shut, wet, mouth open in
a joyful cry, his cheek against the young man's shoulder. Kailas babu as frozen
(`anchor-kailas-everyday--c2.png`: bald crown, white side tufts, white curled moustache, clean chin,
white kurta, cream chadar with grey stripes on the left shoulder). The narrator as frozen
(`anchor-narrator-default--c3.png`: cream panjabi, cream shawl) but seen only from behind, so his face
defect does not arise. **Hands: at most one, Kailas babu's, lying flat and whole on the cream shawl; an
acceptable variant has no hand in frame at all.** Exactly one visible face. No third person, no lettering.
Use: 27:14.20-27:21.162 (6.96 s), slow push in 4 per cent; it replaces the whole of the clip after
"প্রস্তাবটা শেষ". Acceptance, by an independent reviewer at full size: one face; it is the canon Kailas;
the hand, if any, has five fingers and no fusion with cloth; the embrace reads at phone size in one
second; cut against the stills before and after it, the old man is the same man. With this picture the
scene should also take the canon-matched replacements for shots 3, 8 and 15 that were adopted after j
(`adopt-f01s028-stills-209f6874da`: sha `bdf08b10…`, `1ed96d23…`, `4d159ad4…`; not in container, not
seen by me), so that the embrace does not sit between two goatees. Whether to spend on it, and by which
route, is not decided here.

**Repair F6-E1, from existing material (EXECUTABLE NOW): a truthful reaction that leaves the embrace just
off screen and stops contradicting it.** The narration is first person ("আমাকে"), so the camera can be
the narrator: the old man's face comes to us.

| j time (proxy frames) | Picture | Words |
|---|---|---|
| 27:06.623-27:14.20 (to 39220) | **shot 4 extended by 1.71 s**: the balance, `stills/stills-ed96d9b7-c4of4/f01s028-4--c1.png` (sha `32932503…`), same glide continued, not slowed | …তথাপি— প্রস্তাবটা শেষ |
| 27:14.20 to **P** (39221 to about 39316), about 4.0 s | **his face comes toward us**: `stills/stills-ed96d9b7-c4of4/f01s028-3--c1.png` (sha `2b8d3d26…`), push in from 1.00 to 1.22 centred between the eyes, easing in (slow, then faster) | হইবামাত্র বৃদ্ধ আমাকে বক্ষে আলিঙ্গন করিয়া ধরিলেন, |
| **P** to 27:21.162 (to 39387), about 3.0 s | **the young man inside it**: `stills/stills-ed96d9b7-c4of4/f01s028-13--c1.png` (sha `b7ccb359…`), eyes down, flushed; framed 1.15x, still | এবং আনন্দবেগে বলিয়া উঠিলেন— |
| 27:21.162-27:26.563 (39388-39517), **replaces the bearded man** | **the speaker**: `stills/retouch/f01s028-8--c1-1.png` (sha `30daf92b…`), the wet-eyed smiling close-up, full frame, drift opposite to its later use | আমি গরীব— আমার যে এমন সৌভাগ্য হবে তা আমি জানতুম ভাই— |
| 27:26.563-27:31.587 | shot 7 as in j (her sari and bangle) | আমার কুসুম অনেক পুণ্য করেছে… |
| 27:31.587-27:36.869 | shot 8 as in j (the same close-up; now a return to the speaker) | বলিতে বলিতে বৃদ্ধের চক্ষু দিয়া জল… |

**P** is the comma pause after "ধরিলেন," which I estimate at 27:18.0-27:18.4; Codex places it on the
unit recording `f01s028-003`. The animated clip leaves the film entirely: its only content is two men
apart, and its canon Kailas matches none of the scene's stills. Extending the balance through the pause
after "প্রস্তাবটা শেষ" lets the proposal hang in the scales for one held breath; then the old man's face
rushes in. All three Kailas pictures in the passage are now the same family (c), and the full-bearded
man is gone.

Sound: untouched. Do not tighten the pause 27:13.182-27:14.220; it is the old man taking the proposal in.

**Test T-F6.** A fresh viewer watches 26:55-27:40. Asked: "প্রস্তাব শুনে বৃদ্ধ কী করলেন? কী বললেন? বৃদ্ধ কি
একই মানুষ ছিলেন?" FIXED if they say he embraced him (with NA-28-EMBRACE) or, with E1, that he drew the
young man to him or was overjoyed, and they do not say the two stayed apart or that another old man
appeared. E1 can earn FIXED on discontinuity and at best PARTIAL on the embrace; say so in the retest.

**Risk.** The push-in reads as an embrace only if it accelerates; a steady glide will look like any
other close-up. Shot 3's still was seen ten seconds earlier at 27:03.9. Shot 13's still returns at
27:53.3. The narrator stills of this scene differ in dress between themselves (dark shirt at 27:00.3,
grey wrap at 27:40.5); E1 does not add to that.

---

## Finding 7. Last narration, piano decay, logo, 28:01-28:20

**Where.** Scene f01s028 shot 15, 27:59.731-28:05.359: cue 513 (28:00.005-28:02.745) "বৃদ্ধ আমাকে পরম
সৎপাত্র জানিয়া", cue 514 (28:03.188-28:05.059) "একান্তমনে কামনা করিতেছিলেন।". Shot 16 (the garlanded
doorway, lane ambience), 28:05.359-28:07.059. Credits collage, logo and the subscribe lines (cues
515-518, 28:15.880-28:27.080) to the end. Picture ends at 1707.417 s, audio at 1707.652 s (packet).

**What the viewer gets now (packet only; I cannot hear).** In j a second partial "ছিলেন" and a piano
attack interrupt the last word at about 28:05.5-28:06.1. The owner's trial repair
(`Thakurda-ending-repair-private.mp4`, sha `332a697e…`, picture unchanged) removes the doubled syllable
by re-aligning a 0.696 s duplicate, with joins at 28:05.265-28:05.358 and 28:08.12-28:08.70; the last
"-লেন" is kept. What remains: a short musical attack that still sounds clipped near 28:05.4, and the
logo whoosh near 28:12-28:13 that jumps out of near-silence.

**Dramatic problem.** The last sentence turns the whole story over: while I plotted to shame him, he was
praying for me. It must end on a completed word and a note allowed to die. A doubled syllable and a
chopped note make the ending sound like a fault in the file, and the whoosh then sells something before
the viewer has breathed out.

**Repair F7-E1 (EXECUTABLE by Codex with stems; sound only, no picture frame changes).**
1. Voice: keep the trial's de-duplication of the last word. Nothing is cut from "একান্তমনে কামনা
   করিতেছিলেন।"; its end stays at 28:05.059.
2. Piano: do not repair the clipped attack by editing the mixed track. From the scene's own cleared
   score stems (job `music-f01s028-arc`: `f01s028-solo-…`, `-phrase-…`, `-drone-…`; the piano and harp
   bed is the CC0 route recorded in `score/vcsl/PROVENANCE.md`) lay one whole note or chord of the
   existing phrase so that its **attack lands at 28:05.10-28:05.20**, in the first silence after the
   last word, never under "-লেন"; let it ring its natural length, at least 4.5 s, over the doorway and
   into the credits; remove the truncated attack at about 28:05.4. Voice-over-music margin as in the
   rest of the scene (17 dB) until the word has ended.
3. Lane ambience on shot 16 as now, fading under the piano tail.
4. Logo: the whoosh enters under the tail of the piano and not out of silence. Lower it 6 dB, give it a
   fade-in of 0.4 s, and start it only when the piano tail is still audible (near 28:12.5); if the logo
   animation fixes the whoosh time, lengthen the piano tail to meet it.
5. End: either trim the audio to the picture's last frame with a 0.2 s fade, or hold the last picture
   frame 6 frames; state which. A 0.236 s overhang is harmless on most players but must be a decision,
   not an accident.

**Test T-F7.** The listener hears 27:50 to the end, once, without the picture, then once with it: "শেষ
শব্দটা কী ছিল? সম্পূর্ণ শোনা গেল? পিয়ানোর সুরটা কি হঠাৎ কেটে গেল? লোগোর শব্দটা কি চমকে দিল?" FIXED if the
last word is "করিতেছিলেন" heard whole and once, the piano dies away by itself, and the logo sound does
not startle.

**Risk.** A new note under the doorway changes the ending's colour; it must be a note of the phrase the
scene already plays, not a new cadence. If the stems cannot be found, do not improvise on the mixed
track: report it.

---

## Order of work and what each repair costs

| Rank | Finding | Repair | Verdict | Generation |
|---|---|---|---|---|
| 1 | 2 (08:11) | F2-E1; fallback F2-E2 | executable once Codex fixes frame C | none |
| 2 | 5 (22:52) | F5-E1 | executable once Codex confirms the Kusum stills | none |
| 3 | 7 (28:01) | F7-E1 | executable with the stems | none |
| 4 | 3 (09:24) | F3-E1 | executable once the sandals still is confirmed | none |
| 5 | 6 (27:15) | F6-E1 now; NA-28-EMBRACE for the real gesture | E1 executable now; full fix needs one new still | one still, undecided |
| 6 | 1 (opening) | F1-A | executable now | none |
| 7 | 4 (20:10) | F4-E1 or caption move | blocked on the native listener | none |

The rank is by confidence that the repair closes the finding, highest first; the owner's priority order
is the section order above.
