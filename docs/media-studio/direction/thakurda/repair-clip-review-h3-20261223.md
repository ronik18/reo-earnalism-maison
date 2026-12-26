# Thakurda: independent retest of repair clips, batch h3 (23 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made none of these clips. Frames from all six clips were looked at before the maker's notes; more frame steps, enlargements, the frozen sheets and the neighbouring clips after.
**Scope.** The six clips of `repair-assets-20261223h3.md`, as assets only, against the conditions of `repair-clip-review-h2-20261223.md`. Nothing here accepts a cut, closes a register row or accepts the film.

## Checks
- All six match the recorded sha256 and size. All are 1920x1080, 24 fps, with no audio track, and decode in full with the stated frame counts.
- The proposed frame ranges in scene 20 follow each other with no gap or overlap (28760 to 29338).
- **UNTESTED:** motion at real speed (judged from frame steps and measured positions), sound, the Bengali speech, every word onset, captions, and every join in the actual cut, which is not here.

## Verdicts
| Clip (THK-) | sha256 | Frames | Verdict | Main reason |
|---|---|---|---|---|
| F4-S10-ganesh-v3 | `c382a75b` | 207 | **CURE** | The smear, fleck and open ear lobe are gone |
| F4-S12a-pant-v3 | `dd923708` | 174 | **CURE** | He no longer slides; clean wall |
| F4-S12b-doorway-v3 | `d2bbd4b3` | 50 | **CURE WITH CONDITIONS** | Right idea, weak push (T-02) |
| F4-S12c-arrived-v3 | `7cf276af` | 64 | **CURE WITH CONDITIONS**, private cut only | Visible continuity break (T-01) |
| F4-S14-guest-v3 | `7ec41bfe` | 147 | **CURE WITH CONDITIONS** | Honest early start; word onset must be heard (T-03) |
| F1-title-collage-v3 | `13ab469b` | 111 | **CURE WITH CONDITIONS** | Sky band gone, but faint hills now show (T-05) |

## The h2 conditions
| Id | Condition | Status | Evidence |
|---|---|---|---|
| R-01 | S10 smear, nose fleck, ear lobe | **FIXED** | v2 and v3 compared at the same frame, enlarged: one clean lower lid, plain skin to the far ear, one nose line, closed lobe. The lobe is slightly darker than the ear. A very faint arc stays on the near cheek, seen only enlarged |
| R-02 | S12 run is a sliding puppet | **FIXED** | No frame shows him crossing. In S12a he stays in place and bobs about 20 px of 1080 |
| R-02 | He ends at the door | **FIXED** in meaning | S12c shows him in an open doorway. Its continuity is a new fault, T-01 |
| R-03 | Jagged wall patches | **FIXED** | None seen in S12a, S12b |
| R-04 | S13 small dip, tan garment | **OPEN** | Clip not remade. Low |
| R-05 | Band across the title's pond sky | **FIXED** | The sky is even |
| H-02 | Servant's fuller hair, no forehead mark | **OPEN** | Both frozen sheets show receding hair and a red forehead mark. Low; goes to R-FACES |
| H-05 | A salaam is shown | **OPEN** | Not shown in any clip |
| H-05 | A Bengali viewer's opinion | **UNTESTED** | None asked |
| H-07 | No hills in the title's skyline | **REGRESSED** | See T-05. Low |
| H-07 | Compare with the cut's own collage | **UNTESTED** | Not here |

## The S12 run, laid end to end
First, middle and last frames of the three clips were laid in order. **Yes, it tells the story:** frightened old man; open door; the man at a door. The words carry the running, and nothing false is drawn. This is clearly better than v2. Two weaknesses:
- **Panting** is only a bob with a closed mouth. It reads as trembling more than breathlessness. For roughly the first 70 frames he stands still apart from the slow camera move. Low.
- **The door push** is weak: T-02.

## New findings
| Id | Clip | Sev. | Finding | Fix from existing pictures |
|---|---|---|---|---|
| T-01 | S12c | **medium** | **A visible break.** Beside S12a and S12b the head-wrap is a flat cap instead of a high wound pagri, the moustache is short instead of long and pointed, and the nose, robe and collar differ. The pale arch in a peach wall becomes a brown arch with a panelled door (mean brightness 178 to 122 of 255). He also has his back to the outside, so he seems to have come in. At 1.7 s, with white hair, moustache and robe in common, he is still understood as the same man | See below |
| T-02 | S12b | low | In its 26 slot frames the door grows only about 1.16 times and stays at the left edge, so the camera seems to approach the wall | Aim the push so that the door moves to the centre, and make it about twice as strong |
| T-03 | S14 | medium | The start on "ইংরাজবেশধারী" is an estimate. If the cut falls early, the guest appears during "সেলাম করিতে করিতে" and seems to be the one saluting | A Bengali listener sets the frame. There are 12 spare frames at the head |
| T-04 | S14 | low | Evening gold after S13's grey daylight. The far iris is speckled, there is a dark smudge under the ear, and the beard is far longer than on the friend's sheet. The film already uses this still, so only the first two weigh more here | Clean the iris and smudge; cool the light a little. Beard: R-FACES |
| T-05 | Title | low | Removing the dark panel uncovered a faint line of hills above the left palms. They were hidden in v2, which the last review wrongly recorded as "no hills" | Paint the hills into the sky colour |
| T-06 | Title | low | The last letter of the author's name touches the panel divider at mid-clip | Move the divider or the name a few pixels |

### S12c: which fix before a master?
A **crop** or **grade** will not cure it: a crop tight enough to lose the arch keeps the wrong cap and moustache, and a grade can only bring the wall nearer. The other three stills for this shot are worse: two show a beard or dark hair, and one shows a different old man with the servant.

1. **Recommended, simplest:** drop S12c. Extend a corrected S12b over 29081 to 29146, ending in the light, then cut to S13, where he is already at a door. This needs a new render: S12b has only 50 frames, so the present file cannot be stretched over 66.
2. **If his face is wanted on "উপস্থিত হইলেন":** stand the S12a figure still beside the S12b doorway, from the same still, facing out. Same man, same door, and no sliding. It must pass its own review for a pasted look.

## "সেলাম": truthful, or hidden?
- **The early guest does not cover the word.** The sentence runs "সন্নতদেহে বারম্বার সেলাম করিতে করিতে ইংরাজবেশধারী…". By the maker's own timing "সেলাম" is spoken over S13; the guest starts on the next phrase. So S14 shows what is being said when it appears. It is truthful, provided T-03 holds.
- **The omission is in S13.** It shows him bowing with lowered eyes and leaves his hands out of frame. That is true to "সন্নতদেহে বারম্বার" and silent about the raised hand. It hides the gesture but does not show a wrong one.
- S13 now ends at its frame 80 with his eyes closed in a bow. That suits the word; the join is UNTESTED.
- **Private cut: acceptable.** **Master: acceptable only as a recorded omission**, after a Bengali viewer has said that it does not jar. H-05 stays OPEN. A true salaam needs a new picture, which is the owner's decision.

## What to lay now (private cut)
Trim 12 frames at the head of each scene 20 clip. Hard cuts.

| Film frames | Lay | Replaces |
|---|---|---|
| 593-691 | F1-title-collage-v3 (no head trim) | F1-title-collage-v2 |
| 28760-28942 | F4-S10-ganesh-v3 | F4-S10-ganesh-v2 |
| 28943-29080 | F4-S12a-pant-v3 | F4-S12-run-v2, first part |
| 29081-29106 | F4-S12b-doorway-v3 | F4-S12-run-v2, second part |
| 29107-29146 | F4-S12c-arrived-v3, until T-01 is cured | F4-S12-run-v2, last part |
| 29147-29215 | F4-S13-bow-v2, its frames 12-80 | the same clip at full length |
| 29216-29338 | F4-S14-guest-v3 | the last 25 frames of S13-bow-v2 and the cut's own shot 14 |

Keep S9-canon-v2 and S21-10-guest-v2. Do not lay S12-run-v1 or v2 again. S5c-embrace stays REJECTED.
The S13 and S14 rows go together: if S14 is not laid, S13 keeps its full length and the cut's shot 14 stays.

**Before a master:** T-01, T-03, T-05 and the salaam decision. T-02, T-04, T-06 and R-04 are finishing work. R-FACES stays OPEN.
