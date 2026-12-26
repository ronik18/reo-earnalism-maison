# Thakurda: handoff to Codex (timeline owner, WS-B2)

Date: 22 December 2026. From the direction lane, through the integration owner. This is a request and a
proposal; it reaches Codex only when the integration owner files it in the exchange. It changes no file
of the title folder, approves nothing and authorises no spend. The edits are in
`repair-direction-20261222.md` (reasons) and `edl-proposals-20261222.json` (in/out, sources, tests).

Everything is keyed to **live cut j** (`film-01-live-1080p-full.mp4`, recorded sha256 `8df59ffc…cdbbb`,
1707.652 s, 518 cues) and to the **j-era shot ids** (plans at commit `edf4a7cc`). The checkout's current
shot plans were re-mapped after j; `f01s008.json` there is the Version 2 plan.

## A. What I need from your timeline, in the order that unblocks repairs

**H1. Which file is which (blocks every frame number).** The owner's packet measured a 1280x720 file,
sha256 `173fb9030597…8fb0`, 40,978 frames, 1707.63 s. No record in the repository or on your branches
links that hash to cut j. Open question, not an assumption: is it a transcode of j `8df59ffc…`? Please
state (a) the hash of the cut you will edit, (b) whether the packet file is derived from it, (c) the
frame offset between them if any. My frame numbers are in the packet file's numbering (frame N at
N/24 + 0.021 s) and are estimates until you restate them.

**H2. The hand frames of scene f01s008 shot 7 (blocks F2).** On j's own frames, for clip
`f01s008-7-t2-c1` (08:07.350-08:13.863): the first frame of the shot; **the last frame in which the
seated man's two hands and the giver's hand are all whole at full size (L)**; the first bad frame; the
frame where the second chained generation begins (I estimate about frame 11817). Evidence so far: a
split hand at about frames 11781-11783, smearing 11805-11822, your own J-PACKET flag at excerpt frames
116-135. My provisional L is 11776. If L is below 11744, say so: the clip is then dropped.

**H3. Clean sources for 08:07.350-08:19.210 and the rebuild method (blocks F2).** The uncaptioned frames
of the clip, and how you will re-burn cues 149 and 150: a rebuild of the scene segment at master level,
or a patch on j. Either way, please return a frame-hash comparison showing that no frame before C or
after 08:19.210 differs from j, and that the audio stream is bit-identical.

**H6. Scene f01s023 pictures (blocks F5).** (a) The j stills of shots 6, 8, 11, 12, 13, 14 are not in
my container (jobs `edit-thakurda-shorts-b1-portrait`, `-b2-portrait`, `touchup-shorts-b-crops`): a
contact strip of them, please. (b) A frame check of clip `f01s023-10-t3-c1` for 22:47.833-22:51.600:
does any frame in that span show the distorted face your 14 Dec review rejected the take for? (c) What
the stills adopted after j for shots 9, 10 and 11 show (`adopt-f01s023-stills-a3668b3e52`,
`-bfc148277a`), and their review state.

**H5. Stems (blocks F7, the sound of F5, and F4).** The scene stems of `music-f01s023-arc` and
`music-f01s028-arc` (drone, phrase, solo) and the dry narration as laid in j for units f01s020-005,
f01s023-004, f01s028-003 and f01s028-006; the logo whoosh as a separate element; confirmation that
`narration/narration-elevenlabs-4c5a4e84-u2/f01s020-005.wav` (15.585 s) is the recording in j at
20:06.584. If no stems survive for a passage, say so; the proposals do not ask for edits on a mixed
track.

**H4. One still for F3.** The j still of scene f01s009 shot 14 (three pairs of sandals, job
`adopt-f01s009-stills-9b1eade87c`): confirm it exists and is clean at 1.2x.

**H8. Scene f01s028 replacements (improves F6).** What the stills adopted after j for shots 3, 8 and 15
show (`adopt-f01s028-stills-209f6874da`; sha `bdf08b10…`, `1ed96d23…`, `4d159ad4…`): is Kailas babu in
them the frozen canon (bald crown, clean chin)? If yes and reviewed, F6 should use them.

**H7. The opening (blocks F1-B only).** A frame from each of the four welcome clips and the tiles of the
title collage, so one elder can be chosen and the rest replaced; the uncaptioned welcome picture.

Two things I am **not** asking for: the section S run (it is for shot 4 of the Version 2 scene,
07:53.655-07:57.329, and repairs none of the seven findings in j), and any reuse of the frozen-hand
trial.

## B. What comes back to you from here

- From the native listener (`native-listener-sheet.md`): L1 decides whether F4 is an audio edit or only
  a caption move; L2 and L3 set the music moves of F5 and F7; L7a and L7b may raise two text questions
  that are the owner's, not ours.
- No trim of narration anywhere before L1. No other proposal cuts a spoken word.

## C. First-viewer retest sheet

For the independent viewer of the corrected cut (not the maker, not this lane). One viewing at normal
speed per passage, sound on, on a phone and on a 1080p screen. Class each finding FIXED, OPEN, REGRESSED
or UNTESTED. "REGRESSED" also covers anything new that the repair introduced.

| # | Watch | FIXED when the viewer, unprompted or asked once, … | REGRESSED when … |
|---|---|---|---|
| 1 | 00:00-01:00 | names one old man as the grandfather and counts one elder in the opening | more than one elder is still seen; the welcome voice, its captions or its music differ from j; the story no longer starts at 00:28.833 |
| 2 | 07:50-08:30 | says one neighbour brought tobacco for the grandfather; sees nothing wrong with any hand; says the giver and the room stayed the same from 08:07 to 08:19 | any frozen or held clip frame is seen; a hand is still malformed; the packet changes hand or shape; picture softness is noticed at 08:10-08:19; any word of cues 149-151 is clipped or shifted; the caption timing differs from the cue file |
| 3 | 09:05-09:50 | says the same old man invites the neighbours and they put it off; does not report another old man | a bearded or grinning elder is still seen between 09:19 and 09:43; the viewer cannot say who invited whom; the sandals or the sky read as a mistake; any speech is cut |
| 4 | 20:04-20:16 (listener, eyes on caption) | hears "কাঁপিতে" as often as it is written, or the listener had ruled three natural and the caption now changes with the voice | a click, a hole or a jump in the breath is heard at 20:11-20:13; any later cue is early or late; "হাঁপাইতে হাঁপাইতে" or the slow first "কাঁপিতে" is damaged |
| 5 | 22:20-23:15 | says the girl accused them of cheating her grandfather, the young man fell silent or ashamed, and it was no longer funny; saw her face on her questions | a smiling elder appears between 22:51 and 23:08; her face distorts; music or a piano note covers her words or lands before 23:07.9; a pause between her questions is shortened |
| 6 | 26:55-27:40 | says the old man embraced him (with the new still) or drew him close and was overjoyed (interim); says the old man was one man throughout | the two are shown standing apart during 27:14-27:21; a full-bearded elder appears; the pause after "প্রস্তাবটা শেষ" is shorter; with the interim edit the embrace itself stays **OPEN**, not FIXED |
| 7 | 27:50-end (listener, then viewer) | hears "করিতেছিলেন" once and whole; the piano dies away by itself; the logo sound does not startle; picture and sound end together or by a stated decision | any part of the last word is cut; a note is chopped; a new note sounds under the last word; the ending is louder than the scene; any picture frame differs from j |

Global checks for every corrected revision, before it is shown to anyone: a new revision id; the exact
media hash; the list of changed frame ranges with a frame-hash proof that all other frames equal j; the
audio diff limited to the stated spans; the caption file hash (unchanged, unless F4's caption move is
taken); and item L9a of the listener sheet (the sigh and pause at 10:25-10:35 are intact).

Residual items the retest should expect and not charge to these repairs: the other early changes of the
elder's face (02:24.2, 05:14.6, 05:42.3, 07:38.2, 08:24.8), the narrator's changing dress in scene 28,
and every pronunciation item of listener sheet L7-L8. They stay OPEN until the Version 2 work or a
re-reading addresses them.
