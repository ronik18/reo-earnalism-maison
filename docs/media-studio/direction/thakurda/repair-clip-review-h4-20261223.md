# Thakurda: independent retest of repair clips, batch h4 (23 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`) that made neither clip. Frame steps of both were looked at before the maker's notes. The h3 review and the task text were known first.
**Scope.** Two clips, as assets only. Nothing here accepts a cut, closes a register row or accepts the film.

## Checks
Both match the recorded sha256 and size, are 1920x1080 at 24 fps with no audio track, and decode in full.
**UNTESTED:** motion at real speed, sound, the Bengali speech, word onsets, captions, and both clips laid in the cut.

## Verdicts
| Clip (THK-) | sha256 | Frames (slot) | Verdict | Main reason |
|---|---|---|---|---|
| F4-S12b-doorway-v4 | `a54b45ca` | 90 (66) | **CURE WITH CONDITIONS** | It carries the run and the arrival. The cut into S13 is a large brightness drop (D-01) |
| F1-title-collage-v4 | `3ff2fc1f` | 111 (99) | **CURE** | Hills and band are both gone; lettering unchanged |

## The h3 conditions
| Id | Condition | Status | Evidence |
|---|---|---|---|
| T-01 | S12c's different man and arch | **FIXED** | S12c is no longer needed. No figure is shown, so nothing contradicts S12a |
| T-02 | Push to the door, about twice as strong | **FIXED** | The opening grows about 1.8 times over the slot (286 to 537 px wide, against about 1.16 times in v3) and moves from the left to near the centre |
| T-03 | Word onsets | **UNTESTED** | A Bengali listener must set the frame |
| T-05, H-07 | Faint hills in the title | **FIXED** | Enlarged beside v3: the ridge above the left palms is gone, and palms and huts are kept |
| R-05 | Dark band across the sky | **FIXED**, holds | The sky is even; the band has not come back |
| T-06 | Divider touches the author's name | **OPEN** | Unchanged, low |
| T-04, R-04, H-05 | S14 and S13 details, the salaam | **OPEN** | Not in this batch |

## The doorway
- **Does it hold about 2.7 seconds? Yes, on frame steps.** The view keeps closing in with a running bounce that dies away, then settles over about the last eight slot frames. The path never returns to an earlier position, so it is not a loop. The door and arch keep their shape, so it does not look like a warp.
- **Life:** the bounce, the growing light and a few dust specks are there. The sway of the door leaf could not be told apart from the camera move in the steps seen. The dust is sparse and faint.
- **Does it say "he ran out through here"? Yes, as his own view of the way out:** frightened man, same room, open door, running bounce. The camera stops at the threshold and does not go through. With "উপস্থিত হইলেন" (he arrived), that reads as arriving.

| Join | Brightness out, in (of 255) | Step | Room |
|---|---|---|---|
| S12a-v3 to S12b-v4 | 156.9, 168.7 | +11.8 | Good. Same wall colour and same corner line |
| S12b-v4 to S13-bow-v2 | 194.0, 118.6 | **-75.4** | A warm smooth wall becomes grey cracked stone and dark plank doors |

## Findings
| Id | Clip | Sev. | Finding | Smallest fix |
|---|---|---|---|---|
| D-01 | S12b | **medium** | The step into S13 is large, and the swelling light at the end adds about 25 of it. Going from glare to shade can be believed, but with the change of wall it may read as another place | Hold the wall at its opening brightness and let only the doorway glow. Warm S13 slightly. Then judge the join in the cut |
| D-02 | S12b | low | By the end the still is enlarged about 4.6 times. The dark door edge and arch show stair-steps, and the walls look mottled at full size | Smooth those edges, or end the push at about 1.6 times |

## What to lay now (private cut)
| Film frames | Lay | Replaces |
|---|---|---|
| 29081-29146 | F4-S12b-doorway-v4, trimmed 12 and 12 | S12b-doorway-v3 and S12c-arrived-v3 |
| 593-691 | F1-title-collage-v4, no head trim, 12 at the end | F1-title-collage-v3 |

**Before a master:** D-01 and T-03. A Bengali reader still confirms the title and name. On stills the lettering pixels of v3 and v4 agree within 15 of 255 (compression only).
