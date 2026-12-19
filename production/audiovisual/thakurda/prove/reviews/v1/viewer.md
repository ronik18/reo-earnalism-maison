# ঠাকুর্দ্দা, film 01: independent viewer and story review

Reviewer: viewer-story (story editor and YouTube long-form strategist). Blind review: I did not open the project repository.

## Verdict

Not ready to publish. A newcomer can follow the plot because the narration carries it, but the pictures do not give them a person to follow: Kailas Babu, Kusum, the narrator and the false Lieutenant-Governor each change face, age and drawing style from shot to shot. The opening gives no reason to stay, the turn is cut at the same pace as the comedy, and several frames carry defects a viewer will screenshot (a headless man, an electric bulb, a face mask, Kusum as a toddler a minute before the proposal).

| Dimension | Score (0-10) | Basis |
|---|---|---|
| story | 4 | Plot survives through the words; pictures do not carry character or cause |
| hook | 3 | Greeting instead of a hook; no protagonist until 1:47 |
| visual | 3 | Identity and style change at almost every cut; frame defects |
| fact | 4 | Period and culture errors in pictures; caption words that look changed |
| audio | not judged | I heard nothing |
| animation | 4 | From 12 sampled sequences only: near-static drift, no morphing seen |
| originality | 4 | Some witty literal metaphors, otherwise generic AI storybook |
| accessibility | 6 | Caption size and margin pass; segmentation and text errors |
| platform | 4 | No retention design, generic end card, no chapter cards |
| ending | 5 | Last images are apt; embrace and tears not shown; Kusum absent |

Using the contract's weights without audio, this comes to about 38 out of 100 against a threshold of 90.

Defects recorded: 46 (4 critical, 15 high, 21 medium, 6 low). Full list with evidence is in `viewer.json`.

## What I inspected and what I did not

- Looked at: all 10 opening sheets (120 frames), all 36 overview sheets (427 frames), all 12 sequences (144 frames), 12 frames from `full/`, and 24 frames I extracted from the mp4 at exact times to confirm suspected defects. About 727 frames in total.
- Read: the full caption track (518 cues) and the contract.
- Measured: caption height and margin on 1280x720 frames; pauses and speaking rate from cue timings.
- Not inspected: any audio (voice, pronunciation, music, effects, mix); motion outside the 12 sequences (48 s of 1,707 s); frames between the 4-second samples; the cleared source text (caption words are compared with my memory of the published story, so the caption errors need checking against the source); titles, thumbnails, description and chapter list; the SRT file.
- Disclosures. I wrote working files outside `v1/` in the session scratchpad (a compacted copy of the captions and 30 extracted frames); nothing in `v1/` other than my two output files was changed. While listing `v1/` I saw one line of `manifest.json` that carried the makers' own score; I disregarded it. The stamps on `full/f-*.jpg` run about 4 s early against the caption track, so where I cite those files I give the stamp and the caption visible in the frame; the sheet, opening and sequence stamps agree with the captions.

## 1. The opening, second by second (0:00-2:00)

| Time | On screen | Words |
|---|---|---|
| 0:00-0:03 | Cream text card: "একটি নির্ব্বাপিত বাবু", title and author, logo | silence |
| 0:04-0:07 | Bald old man reads a paper to a clean-shaven man in a top hat seated on a red shawl | "নমস্কার, এই অনুষ্ঠানে আপনাদের স্বাগত।" |
| 0:08-0:12 | A different old man offers a plate of gold coins | "আজকের গল্প ঠাকুর্দ্দা, রবীন্দ্রনাথ ঠাকুরের রচনা, ১৮৯৫ সালের।" |
| 0:13-0:17 | Bare-chested bearded servant with rose-water sprinkler and silver box | "নয়নজোড়ের এক ঋণগ্রস্ত জমিদার-বংশের কথা, কলকাতার এক প্রতিবেশীর চোখে।" |
| 0:18-0:24 | A fourth old man, in a white turban, smiling | "চলুন তাহলে দেখি..." |
| 0:25-0:28 | Dark four-panel title collage with a bearded man in a top hat | silence (5.4 s without words) |
| 0:29-0:31 | Colonnaded porch | "প্রথম পরিচ্ছেদ" |
| 0:32-0:41 | Hookah and cushions; empty hall with chandelier | the Nayanjore zamindars were once famous "babus" |
| 0:42-0:58 | Sealed scroll; a dancer's foot; a fan on a desk; a doorway | what "babu" meant then |
| 0:59-1:09 | Hands tearing a cloth border | they tore the borders off Dhaka cloth |
| 1:10-1:14 | Chibi kitten in bridal dress with coins | a lakh spent on a kitten's wedding |
| 1:15-1:27 | Lamp-lit court; blue Rajput-style palace lighting up; woman among tinsel strings | night turned to day |
| 1:28-1:29 | A young man in an East-Asian style robe with a girl | silver tinsel rained down |
| 1:30-1:46 | Lamps; an empty room of chairs with shaded table lamps; a many-wicked lamp | why such babus do not last |
| 1:47-1:50 | First Kailas Babu: storybook old man, big moustache, yellow shirt, orange chadar | "আমাদের কৈলাসচন্দ্র রায় চৌধুরী... একটি নির্ব্বাপিত বাবু" |
| 1:51-2:00 | Small lamp, bed, a boy looking at a low lamp | born when the oil was at the bottom of the lamp |

Reason to stay:
- By 0:10: none. A broadcast greeting, a title and a date, over three unnamed old men who are plainly not the same person.
- By 0:30: a premise line ("a debt-ridden zamindar family, through a neighbour's eyes") and a title card. No question, no stake, no promise of what will happen.
- By 1:00: the story has started but only rooms and objects are on screen. A viewer who does not already love the text has no one to attach to.
- First recognisable, named character: 1:47. The narrator is not introduced until 2:40 and never gets a face of his own until 3:04; why he resents the old man comes at 3:34.
- Skippable: 0:00-0:29 entirely. The welcome also spends the film's best comic images (the impostor on the shawl, the plate of gold) before the viewer knows what they mean.

## 2. Story delivery

A newcomer who reads or hears every word will understand who Kailas Babu is (by about 2:25), who the narrator is (2:40-4:35) and why the prank matters (16:25-17:00, then 22:27-23:52). The pictures do not help with any of the three:

- Kailas Babu and the narrator never share a frame in the first chapter until the group shots at 7:48, so the relationship that drives the story (a young man's contempt for a harmless old one) is not staged.
- The narrator's father, the reason for the narrator's pride, is never shown; 2:47-4:35 is objects.
- Kusum's entrance at 15:36 is a good plain shot, replaced four seconds later by a different girl and then by a glamorous woman at 16:16, so her innocence, which the turn depends on, is not established.

Attention sags (time range, what is on screen):

1. 0:29-1:47. Rooms, lamps, cloth, a kitten, palaces. No person.
2. 2:28-2:47. Five empty facades, windows and doors while the son dies and the narrator says "we".
3. 2:47-4:35. The father passage: scales, coins, lamps; nine still lifes in a row from 3:58.
4. 4:44-5:12. Scale, safe, coin, hookah, lane, a cloth on a bench held 8 s.
5. 6:12-7:36. Inventory of bedding, shelves and empty rooms; Kailas Babu in five shots with four faces.
6. 10:36-11:58 and 12:46-13:09. Essay passages over interchangeable groups of men in white; a cracked wall with an electric bulb.
7. 13:14-15:35. The narrator's self-praise: his changing close-up alternating with scales and coins for 2 min 20 s.
8. 17:12-18:06. The deputy magistrate as three or four different men, and palace shots.
9. 18:44-19:17. Six smiling-old-man close-ups in a row while the words describe his worry.

The cut rhythm is about one picture every 4 s from the first minute to the last, which is itself a cause of sag: nothing is ever held, and nothing is ever quickened.

## 3. The turn and the ending

- Prank (19:33-22:13). The most watchable stretch. The sleeping dog (19:36), the carriage horses (19:40), the red-turbaned orderly (19:48), the empty hat peg (21:20), the plate of coins with a garland (21:48) and the loot being carried off (21:52-21:56) are specific and funny. It is undercut because the impostor is clean-shaven in khaki at 20:32 and heavily bearded in black from 21:12, and Kailas Babu is in a pagri at 19:52, a navy-trousered runner at 20:08 and bare-headed in a lungi at 20:32.
- The stop (22:16-23:05). The frame gets closer and darker, which is right. But in 40 seconds Kusum is six different girls; she is on her back with dry open eyes when the text says face down and sobbing (22:27); and at 22:48, under her accusation, the picture shows two unknown women and a man with a black band for eyes. The single most important shot in the film is the one a viewer cannot read.
- Shame (23:08-23:52). The emptied chest (23:16), the kicked dog (23:32) and the narrator leaving (23:36) are good. At 23:28 the narrator appears to smile and the girl has a black band across her eyes.
- Pace. The pause before the turn is 2.85 s and after the weeping 2.87 s, the same as at every other scene break, and the speaking rate measured from the captions is flat through the last six minutes. If the voice slows or the music drops, I could not hear it; the timing says the edit does not breathe.
- Ending (26:18-28:05). The empty room with two stools (26:56), the bowed narrator (27:00), the sari with a bangle (27:28) and the last calm close-up of the old man (28:00-28:05) suit the text. The embrace (27:12) is not shown and is in a flat vector style; the tears (27:32) fall over a dry smiling face; Kusum, whose happiness the last line is about, does not appear after 26:13, where she is a toddler.
- After the last word: 3 s, then a lightning-storm collage, a logo, and a subscribe-and-bell card. No reason is given to watch another film: no next story named, no suggested-video slot.

## 4. Picture to words

Sampled 70 cues, one every 24 s from 0:32 to 28:04, each against the frame at that time.

- Matches: 57
- Generic (could sit under any line): 11 (0:56, 2:32, 4:08, 14:56, 15:44, 17:20, 22:56, 23:20, 24:08, 24:32, 27:44)
- Contradicts: 2 (20:08 a man in navy trousers and cap for Kailas Babu in jama-jora and pagri; 26:08 Kusum as a toddler)

Contradictions found outside the sample: 1:28 (East-Asian pair for the Nayanjore feast), 20:36 (impostor alone holding a second hat while Kailas Babu "reads his speech"), 22:27 (girl on her back, not prone and sobbing), 22:48-22:54 (two unknown women), 23:28 (narrator smiling in his shame), 27:12-27:19 (no embrace), 27:32-27:36 (no tears), 18:48-19:12 (contented smile for anxiety).

## 5. Platform fit

- Pacing: uniform 4 s cuts and uniform pauses. No pattern break in 28 minutes.
- Captions at phone size: pass on size and placement (line height 4.2-5.1 percent of frame height, 6-8 percent above the bottom edge, white with dark halo). Problems are in the text and the cutting of lines: several words look wrong against the published text (5:30 "হবে" for "তবে"; 22:18 "প্রকাশ" for "প্রবেশ"; 27:24 the "না" missing from "জানতুম না"; spellings at 20:53, 20:57, 23:04, 4:22), seven cues run the end of one sentence into the next, and many lines break inside a phrase.
- Title cards: the 0:00 card is clean but silent and static; the 0:25 collage is in a different, darker style from the film. Chapters are announced only as a caption line (0:29, 13:12).
- End card: generic channel outro with an English "Subscribe" mock button; caption style and position change.
- Identity: the amber lamp-lit palette and the literal-metaphor still lifes are a recognisable idea. Everything with a face reads as unsupervised AI output, because the faces do not hold. The persistent logo carries an Indian flag and sits on a grey patch that dulls the top-right corner of every frame.
- Share or subscribe drivers: none that I can see. The story's own strongest hook (a young man humiliates a harmless old man and is undone by a girl's tears) is never put to the viewer as a promise.

## 6. Contract check

| Requirement | Result | Evidence |
|---|---|---|
| R-STORY-03 | FAIL | By 2:00 a viewer can say who Kailas Babu is (1:47-1:59) but not why the narrator finds him absurd; the narrator first appears in the text at 2:40 and his irritation at 3:34 |
| R-STORY-04 | FAIL | My story 4 and ending 5 against a threshold of 8; reasons in section 3 |
| R-VIS-03 | FAIL | At least five drawing idioms; I estimate about 15 percent of shots off the majority style against a 5 percent limit |
| R-VIS-04 | FAIL | 2 contradictions in a 70-cue sample (limit 0) and 15.7 percent generic (limit 10) |
| R-ACC-01 | PASS | Measured caption height and margin, see section 5 |
| R-PLAT-03 | CANNOT JUDGE | Titles, thumbnails and chapter list not supplied; in the film, chapters are marked only by caption lines at 0:29 and 13:12 and the turn has no marker |

Per-scene expectations (my mapping of scenes to times from the caption pauses): 19 pass, 9 fail.

- Fail: s002 (electric-looking lamps 1:35), s003 (different old man 1:48 against 2:24), s004 (the two men never share a frame), s005 (no older narrator), s009 (cigarette-like stem 8:24), s010 (different old man 9:20-9:40), s016 (glamorous Kusum 16:16), s023 (distorted faces 22:24, 22:51), s027 (Kusum adult at 25:28 and toddler at 26:10).
- I also record s001 as a weak pass (Rajput palace, East-Asian pair) and s019 as a pass on its own terms that contains the headless figure at 18:40.

Observed without being asked: R-VIS-01 (anatomy), R-VIS-02 (stray text and modern objects), R-CONS-01 (identity) and R-FACT-02 (period) all fail on what is visible. Rejection criteria X-01 (open critical defect) and X-08 (a principal visibly a different person) apply; X-02 (a book sentence changed) applies if the caption words I flagged are confirmed against the source.

## The five changes that would most improve the film

1. Lock one reference each for Kailas Babu, the narrator, Kusum, the friend and Ganesh, and regenerate every shot they appear in from that reference. Kusum should be one plain girl of the story's marriageable age in every shot; remove the toddler (26:08-26:13), the chibi child (22:27) and the glamour faces (16:16, 24:20, 25:20).
2. Rebuild the turn, 22:16 to 23:52, as one room with one Kusum: face down on the cot, then standing, then covering her face. Hold those shots longer than 4 s and leave a real silence after "কঁদিয়া উঠিল" before the shame passage.
3. Replace the 0:00-0:29 welcome with a hook that states the stake, and put Kailas Babu and the narrator on screen together inside the first 30 seconds of story. Illustrate 0:29-1:47 with the old man's ancestors as people, or shorten the wait some other way that keeps the text.
4. Fix the frames a viewer will stop on: headless man 18:40; electric bulb 12:48; wall sockets 2:16 and 20:08; face mask 21:26; "ARNALISM" lettering 25:03; broken mouth 16:40; black band over the girl's eyes 23:28; the two women at 22:48; the missing embrace 27:12; the cigarette stem 8:24; the impostor's two looks. Bring every shot to one drawing style while doing so.
5. Check every caption against the cleared source and recut the cues on clause boundaries; replace the storm collage and generic outro with a held last image and a named next story with a suggested-video slot; add chapter cards at chapter two and at the turn.

## What it already does well

1. Literal picturing of Tagore's metaphors and objects, where it is specific: the empty hat peg (21:20), the fish out of water (21:08), the kicked dog (23:32), the fort with cannon and the teetering boulder (12:08-12:44), the garlanded narrator as an idol (15:16-15:20), the empty verandah chair for the absent Haricharan (5:52).
2. Captions are large enough and well placed for a phone, sit clear of the frame edge, and stay readable over bright walls.
3. A steady warm lamp-and-daylight palette in the backgrounds gives the film one colour mood, and the last shot of the old man at peace (28:00-28:05) is the right picture to end on.
