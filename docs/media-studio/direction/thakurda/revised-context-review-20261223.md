# Thakurda: review of the two revised contexts, scenes 23 and 20 (23 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`). It made none of the pictures and not the cut. It had read the earlier reviews and the makers' records first, so it is not blind.
**Limits.** Judged on decoded still frames and measurements. Speech and sound are **not assessed by ear**. Watched in real time: **UNTESTED**. This accepts no clip, cut or film.

## Verdicts
| Context | Verdict | Why |
|---|---|---|
| Scene 23, film frames 32289-33260 | **NOT READY** | Every clip repair is laid correctly. Shot 14 is still the old picture with the electric cable, and another girl who does not weep; the logo still changes at five joins |
| Scene 20, film frames 28592-29375 | **READY FOR NEXT CHECK** (a private real-time viewing with sound, by a person) | The flash is gone, all six clips are right, and no high finding is open. The logo and caption style must still be made one before a master |

## Read-back
Archive `6015998898e3cc1f3b1fcd925f2b80adc6277c40b3b646a1348734ab9b0ba7ec`, 72269740 bytes. The sender's note gave no archive hash to compare.

| Member | sha256 begins | Bytes | Frames, span | Against the manifest |
|---|---|---|---|---|
| `J4-g70912-context-HOLD.mkv` | `c4a678e7532ed47c` | 35673505 | 972, 32289-33260 | MATCH (hash, bytes, frames, decoded PCM hash) |
| `J4-h60909-context-HOLD.mkv` | `63f2bad1aa99d1ba` | 36594760 | 784, 28592-29375 | MATCH (same) |
| `MANIFEST.json` | `f160203477a51f83` | 1095 | - | Does not list itself |

Both are 1920x1080, 24 fps, 48 kHz stereo. The span agrees with frame count, and every cut falls where the clip tables put it.

## 1. Repairs as laid
Each slot was matched to its clip at 480x270, over start offsets 0 to 29, with the logo and caption areas masked; every slot frame was compared. "Difference" is the mean of 255. Where older versions are on file they fit worse; shot 6 v3 was separated from v2 on the one patch where they differ (frame 32598).

| Scene 23 | Film frames | Clip | Difference |
|---|---|---|---|
| 4, 5a | 32325-32388, 32389-32448 | S4-wide-v2, S5a-wide-v2 | 1.45, 1.43 |
| 5b, 6 | 32449-32510, 32511-32598 | S5b-detail-v2, S6-wide-v3 | 1.53, 1.31 |
| 7, 8, 9 | 32599-32665, 32666-32762, 32763-32827 | S7-v5, S8-v3, S9-v3 | 1.53, 1.25, 1.59 |
| 10, K1, K2a | 32828-32917, 32918-32994, 32995-33057 | S10-v8, K1-v5, K2a-v7 | 1.39, 1.31, 1.41 |
| 13 | 33103-33160 | S13-v2 | 1.60 |
| **14** | 33161-33260 | **Not laid.** The old picture stands | - |

| Scene 20 | Film frames | Clip | Difference |
|---|---|---|---|
| 9, 10 | 28628-28759, 28760-28942 | S9-v3, S10-v4 | 0.88, 0.98 |
| 12a, 12b | 28943-29080, 29081-29146 | S12a-v4, S12b-v5 | 0.79, 1.05 |
| 13, 14 | 29147-29215, 29216-29339 | S13-v3, S14-v4 | 1.21, 1.06 |

All start at clip frame 12, with no slip, scaling or retiming. The pictures sit up to 0.9 of 255 brighter than the clips; this is too small to see.

## 2. Joins
Every frame was looked at from three or four before to three or four after each cut, and all of 29213-29244. **No old frame, flash, black frame or exact repeat was found.** 32388, 32389 and 32390 are one continuous drawing. 29241 and 29242 are both the guest.

| Join | Brightness, full frame | Note |
|---|---|---|
| 32325, laughing man to room | 102.4 to 50.6, **-51.8** | A hard drop on "হঠাৎ দেখি". It may serve the surprise; a person must judge it |
| 32389 | 0.0 | Continuous |
| 32449, 32511 | +4.3, -1.9 | Even |
| 32599 | -9.5 | Was -40. Even now, but day window to candle room |
| 32666, 32763, 32828, 32918, 32995 | +2.5, -4.3, -5.4, -1.0, +1.7 | Even |
| 33058, 33103 | +12.0, -15.2 | Acceptable |
| 33161, into shot 14 | **+25.8** | The old picture causes it |
| 28628, 28760, 28943 | **+87.5**, -30.2, +20.6 | Were +112, -73, +37 |
| 29081, 29147, 29216, 29340 | +11.1, +2.1, -23.7, -29.2 | 29340 seen for the first time: no fault |

Do not lift shots 4 to 6 yet: they now join shot 7 well, and a lift would undo that.

## 3. Findings
| Id | Film frames | Sev. | Class | Finding | Who acts |
|---|---|---|---|---|---|
| J4H-1 | 29241 | high | **FIXED** | No old bow and no joined palms | - |
| J4H-2 | 29216-29339 | medium | **FIXED** | The guest is laid and on screen for "ইংরাজবেশধারী"; his last frame is 29339 | - |
| J4H-3 | 29243-29331 | medium | **FIXED** | Both guest captions are present | - |
| Shot 4 | 32325-32390 | high | **FIXED** in this draft | Face down, covered, sobbing; no old frame; both captions present | - |
| J4G-1 | 32389-32598 | high | **FIXED** in this draft | The dry-eyed other girl is gone from shots 5 and 6 | - |
| J4G-5 | 32599 | medium | **FIXED** | Step is now -9.5 | - |
| J4G-7 | 32599-32665 | medium | **FIXED** | She stands on "দাঁড়াইল". She is already standing at the cut; the rise is not shown | - |
| J4G-4, shaping | all captions | high | **FIXED** | All conjuncts seen are whole, including গর্জ্জন, কৃষ্ণচক্ষের, সুতীক্ষ্ণ, ঠাকুর্দ্দা. Letters stay legible at 390 px wide | - |
| J4G-2, cable | 33161-33260 | **high** | **OPEN** | The electric cable and its switch still hang beside her. A painted still without them was delivered (`df32eea0…`) and is not laid | Timeline (Codex) |
| J4G-2, girl | 33161-33260 | **high** | **OPEN** | Another girl, bare-backed and dry, while the words say she covers her face with cloth and bursts out crying | Owner decision: it needs a new picture |
| J4G-3, J4H-4 | changes at 32325, 33058, 33103, 33161; 28628, 29340 | **high** in scene 23, medium in scene 20 | **OPEN**, partly met | A logo is now always on screen. But the repairs carry a larger one, without the flag, a few pixels to one side; the originals carry the smaller one with the flag. It jumps in size and the flag blinks off and on | Timeline (Codex): one logo, one size, with the flag, over clean pictures |
| J4G-4, J4H-5, style | 32289-32320, 33063-33096, 33168-33260; 28592-28610 | medium | **OPEN** | Two styles: letters on a dark box, and smaller cream letters on a soft shadow | Timeline (Codex): one style |
| J4H-5, place | 29150-29215 | medium | **OPEN**, improved | The bow's caption no longer touches his mouth but lies over his chin. It is also set smaller than the others, to keep one long line | Timeline (Codex): two lines of normal size would rise into his mouth, so split it into two cues |
| R-1, **new** | 32289-32324 | **high** for a master | **OPEN** | The laughing man has long pointed corner teeth. They read as fangs even at 390 px, in a realistic story. This is an original picture, not a repair | Visual maker: repaint the teeth; no generation needed |
| J4G-6 | 32510; also 32449 | low | **OPEN** | The caption for shot 6 comes on one frame before its cut. The one for shot 5a stays one frame past 32449 | Timeline (Codex) |
| J4H-6 | 29073 | medium | **UNTESTED** | "ছুটিয়া" appears eight frames before the doorway; the spoken onset is not known | Bengali listener, then timeline |
| P-02, P-03, P-04 | 32325-32448, 32511-32598 | medium | **OPEN** | The body reads as a plain blue roll; short arm, mitten hand, plain feet. At 390 px, head, plait and hand still say "a girl" | Visual maker, all three wides together |
| N-04 | 32449-32510 | medium | **OPEN** | The detail hand has no bangle and long adult fingers, before dark wood, where the wide shows a pale wall | Visual maker |
| N-06 | 32598/32599 | medium | **OPEN** | Bed, room and time of day change at one cut | Visual maker for the window; the room needs an owner decision |
| N-05, N-07 | 32599-32994 | medium | **OPEN** | One face in four framings; thick, opaque streams in shot 10 | Visual maker |
| J4G-8 | 32289-33102 | medium | **OPEN** | The young man changes: laughing man, moustache and shawl in shots 7 and 9, plain kurta in K2a, high quiff and slight smile in shot 12 on "কেন এসেচ তোমরা" | Visual maker for shot 12; one face needs an owner decision |
| J4G-10, J4G-11 | 32666-33160 | low | **OPEN** | She accuses a man standing behind her; hard red cheeks in shot 13 | Visual maker |
| J4H-7 | 28628-29215 | medium | **OPEN**, narrowed | The old man shares brows, moustache and skin now, but not head shape or age | Owner decision |
| H-05 | 29147-29215 | medium | **OPEN** | A deeper dip, still no salaam | Owner decision |
| H6-3, H6-4 | 29216-29339 | medium, low | **OPEN** | The guest's far eye is a ringed disc; a black block sits under his ear. Neither shows at 390 px | Visual maker |

**Who the young woman is.** From 32325 to 33057, and in 33103-33160, she is one character by costume: plait, teal or blue sari, bindi where her face is seen. She lies face down sobbing, stirs, stands, glares in tears, accuses, then falls silent. That follows the take text (`f01s023-t01`). The story breaks only at 33161. The blue of her blouse is darker and edged with gold in K2a.

**Anything modern in a period room.** The cable and switch in shot 14. Nothing else was seen in the frames looked at.

## 4. Sound, meters only
| Measure | Scene 23 | Scene 20 |
|---|---|---|
| Integrated loudness, range | -15.5 LUFS, 7.2 LU | -15.6 LUFS, 2.7 LU |
| True peak | -2.9 dBTP | -1.7 dBTP |
| Clipped samples | 0 | 0 |
| Silence below -45 dB for 0.25 s or more | none | none |
| Longest stretch below -32 dB | 32492-32529, 1.5 s, on the end of "sobbing" | 28608-28646, 1.6 s |
| Clicks | None found. Largest sample step within 20 ms of a cut: 0.013 | None found. Largest: 0.082, at 29216, inside speech level (0.35 elsewhere) |

The scene 20 peak of -1.7 is higher than scene 23's. Compare it with the film's own peak limit before a master.

## 5. What to fix, in order
**Timeline (Codex)**
1. 33161: lay the painted still without the cable, through the film's own move.
2. Whole span: one logo, one size, with the flag.
3. Whole span: one caption style; split the bow's cue at 29150.
4. 32510 and 32449: move the two caption edges to the cut.

**Visual maker**
1. 32289-32324: the fangs.
2. The three wides together (P-02 to P-04), then the detail (N-04).
3. Shot 12's expression, then the guest's far eye.

**Owner decision (new pictures):** shot 14's weeping girl; the salaam; one face for the old man and for the young man.

## UNTESTED
Real-time viewing (pace, the drop at 32325, held drawings); all sound by ear; Bengali speech and word timing; a native reader's check of the captions; frames 33261-33298 of shot 14, which are outside the excerpt; everything outside the two spans.
