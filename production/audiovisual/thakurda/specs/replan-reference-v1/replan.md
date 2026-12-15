# Thakurda film-01 reference-v1 shot-plan audit (read-only, 14 Dec 2026)

Total shots 405 (glide 376, Wan 23, hosted 6). Hosted cap floor(0.1 x 405) = 40.
Failing shots: 88 (Wan 23, glide with V-rule faults 65); 6 hosted shots carry a tool flag only. Every proposed new subject was re-run through the repo's `shotlint.reference` and passes it.

Break counts (a shot can have several): V1 60, V2 10, V3 1, V4 5, V5 6, Wan 23, hosted tool 6

Fix tags: *new still* = the fix changes what the picture shows (framing or subject), so the picked still must be redone or the owner must accept the existing still against the reworded plan; unmarked Wan -> glide keeps the picked still.

## f01s001: 15 shots, 3 failing, 1 Wan, 6 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 2 | hosted | hosted tool minimax-h3 is not in reference_v1.tools | KEEP (see Hosted motion section) |
| 3 | glide | V2 more than 3 faces | subject: "a long white-sheeted carpet laid for a gathering that has not yet begun" -> "a long white-sheeted carpet laid for an occasion that has not yet begun"; why: 'gathering' is read as a crowd of 4; the hall is empty, so a wording fix only |
| 7 | hosted | hosted tool minimax-h3 is not in reference_v1.tools | KEEP (see Hosted motion section) |
| 9 | glide | V1 hands in action without a close framing | framing medium shot -> close-up; why: a gold-ringed hand letting a strip fall is the beat: close-up on the hand *(new still)* |
| 10 | hosted | hosted tool minimax-h3 is not in reference_v1.tools | KEEP (see Hosted motion section) |
| 12 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.06 pan_x 0.0 ease both (no wan_res, no film_clips job); why: the lamps flare is carried by a push toward the lit mansion; optional hosted Seedance 2.5 (see promotions) |
| 13 | hosted | hosted tool minimax-h3 is not in reference_v1.tools | KEEP (see Hosted motion section) |
| 14 | hosted | hosted tool minimax-h3 is not in reference_v1.tools | KEEP (see Hosted motion section) |
| 15 | hosted | hosted tool minimax-h3 is not in reference_v1.tools | KEEP (see Hosted motion section) |

## f01s002: 14 shots, 1 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 9 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.05 pan_x 0.0 ease both (no wan_res, no film_clips job); why: slow push into the lit courtyard |

## f01s003: 18 shots, 2 failing, 0 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 1 | glide | V1 hands in action without a close framing | subject: "a small bundle in his hand" -> "a small bundle slung over his shoulder"; why: hand dropped *(new still)* |
| 17 | glide | V1 hands in action without a close framing; V4? lettering | subject: "one pan holding a faded gilded garland, the other holding a bundle of Company papers and sinking lower" -> "one pan loaded with a faded gilded garland, the other loaded with a bundle of plain unmarked papers and sinking lower"; why: 'holding' read as hands; 'Company papers' made plain |

## f01s004: 16 shots, 1 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 11 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.04 pan_x 0.0 ease both (no wan_res, no film_clips job); why: the storm-to-morning change cannot be shown by a glide over one still; keep the rain-streaked window still and let the VO/sfx carry the change (or optional hosted Seedance 2.5) |

## f01s005: 21 shots, 4 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 10 | glide | V1 hands in action without a close framing; V2 | framing medium shot -> close-up; subject: "smiling warmly at three moustached neighbours in white dhotis standing in a loose row facing him" -> "smiling warmly past the shoulders of two moustached neighbours seen from behind"; why: 4 faces cut to 3 (two neighbours as backs) and joined palms in close framing *(new still)* |
| 11 | wan | Wan film_clip | Wan -> glide: camera drift zoom 0.03 pan_x 0.04 ease both (no wan_res, no film_clips job); why: gestures (hand on shoulder, namaskar) are dropped; the still holds the warm greeting |
| 14 | glide | V1 hands in action without a close framing | subject: "as he raises one hand in greeting" -> "as he nods in greeting"; why: 2.2 s shot; hand dropped *(new still)* |
| 20 | glide | V1 hands in action without a close framing | subject: "one hand raised as if still asking" -> "his head lifted as if still asking"; why: hand dropped *(new still)* |

## f01s006: 11 shots, 2 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 1 | glide | V1 hands in action without a close framing | subject: "a wooden clothes rack that holds only a few folded white garments" -> "a wooden clothes rack with only a few folded white garments on it"; why: 'holds' read as a hand verb; false positive |
| 5 | wan | Wan film_clip; V1 hands in action without a close framing | Wan -> glide: camera push_in zoom 0.04 pan_x 0.0 ease both (no wan_res, no film_clips job); subject: "holding a small striped rug up by two corners" -> "a small striped rug hanging from the line beside him, rippling in the sun"; why: hands in action removed; the rug hangs on the line *(new still)* |

## f01s007: 11 shots, 1 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 1 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.05 pan_x 0.0 ease both (no wan_res, no film_clips job); why: 9.0 s glide; the smoothing hands are dropped (hands appear only in the Wan actions) |

## f01s008: 9 shots, 3 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 1 | glide | V1 hands in action without a close framing | framing medium shot -> close-up; why: the sweeping hand gesture is the beat: close-up *(new still)* |
| 5 | glide | V2 more than 3 faces | subject: "two men standing against the wall" -> "two men from behind standing against the wall"; why: the standing men's faces counted (4); drawn as backs *(new still)* |
| 7 | wan | Wan film_clip; V1 hands in action without a close framing | Wan -> glide: camera drift zoom 0.03 pan_x -0.04 ease both (no wan_res, no film_clips job); subject: "a thick plain brown-paper-wrapped bundle of tobacco held at chest height" -> "a thick plain brown-paper-wrapped bundle of tobacco tucked under his arm"; why: no hand holding; the bundle is tucked under the arm *(new still)* |

## f01s009: 14 shots, 5 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 1 | glide | V1 hands in action without a close framing | framing medium shot -> close-up; why: hookah pipe-stem in the lowered hand: close-up *(new still)* |
| 3 | glide | V1 hands in action without a close framing | framing medium shot -> close-up; why: the pouch on the open palm is the beat: close-up *(new still)* |
| 4 | glide | V1 hands in action without a close framing | subject: "and one palm turned up in friendly invitation" -> "and a friendly inviting smile"; why: palm dropped *(new still)* |
| 10 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.04 pan_x 0.0 ease both (no wan_res, no film_clips job); why: the slow nod is dropped; a still of the blank patient face with arms hanging |
| 11 | glide | V1 hands in action without a close framing | subject: "a few raising a palm together in polite refusal" -> "a few shaking their heads together in polite refusal"; why: palms replaced by head-shakes *(new still)* |

## f01s010: 18 shots, 5 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 2 | glide | V1 hands in action without a close framing | subject: "with one finger lifted as if struck by a thought" -> "his head lifted as if struck by a thought"; why: finger dropped *(new still)* |
| 3 | glide | V1 hands in action without a close framing; V2 more than 3 faces | subject: "one open palm held out toward his departing guests" -> "one arm stretched toward his departing guests as white backs at the doorway"; why: 'guests' counted as a crowd of 4 faces and a palm; guests drawn as backs, palm dropped *(new still)* |
| 6 | glide | V1 hands in action without a close framing | subject: "a palm-leaf hand fan" -> "a palm-leaf fan"; why: 'hand fan' read as a hand |
| 9 | glide | V1 hands in action without a close framing | framing medium shot -> close-up; why: palm out to catch rain is the beat: close-up *(new still)* |
| 13 | wan | Wan film_clip | Wan -> glide: camera drift zoom 0.03 pan_x 0.05 ease both (no wan_res, no film_clips job); why: 9.3 s glide; the head-shakes are dropped |

## f01s011: 20 shots, 5 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 5 | glide | V2 | subject: "with three moustached neighbours on a mat before him, all four smiling warmly" -> "with two moustached neighbours on a mat before him, all three smiling warmly"; why: 4 faces cut to 3 (two of the three neighbours) *(new still)* |
| 8 | glide | V1 hands in action without a close framing | subject: "the left pan sunk low holding one small clay pot, the right pan raised high holding a coil of iron chain" -> "the left pan sunk low under one small clay pot, the right pan raised high under a coil of iron chain"; why: 'holding' read as hands; false positive |
| 10 | glide | V1 hands in action without a close framing; V2 | subject: "three moustached neighbours bending earnestly toward seated Kailas babu, who raises one thoughtful finger to give his counsel" -> "three moustached neighbours seen from behind bending earnestly toward seated Kailas babu, who gives his counsel with a thoughtful tilt of the head"; why: neighbours drawn as backs; finger dropped *(new still)* |
| 11 | glide | V1 hands in action without a close framing; V2 | subject: "one arm swept wide, palm up, three moustached neighbours listening politely" -> "one arm swept wide, two moustached neighbours listening politely"; why: 4 faces cut to 3; palm dropped *(new still)* |
| 16 | wan | Wan film_clip; V2 more than 3 faces; V2 | Wan -> glide: camera drift zoom 0.03 pan_x 0.04 ease both (no wan_res, no film_clips job); subject: "both men's hands resting on their knees, both in frame" -> "each with his hands resting on his knees"; why: 'men' plus two refs counted as 4; the real face count is 2, so a wording fix only *(new still)* |

## f01s012: 18 shots, 4 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 4 | glide | V4 pointed weapon aimed | subject: "aimed at a thin whitewashed plaster fort wall" -> "beside a thin whitewashed plaster fort wall"; why: no person is targeted; kept as precaution because the cannon is a pointed weapon aimed at a target *(new still)* |
| 6 | glide | V4 lettering/pointed weapon/wound/blood; V4 pointed weapon at a live bird | subject: "the long black barrel of an old muzzle-loading gun levelled at a leafy branch where one small bird sits" -> "an old muzzle-loading gun lying at rest along a mossy log, its black barrel angled down toward the ground, a leafy branch above where one small bird sits at ease"; why: the hunter's wish is kept as the gun waiting beside an unaware bird; nothing aims at the bird; no person drawn (as the plan intended). Needs a new still *(new still)* |
| 11 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.06 pan_x 0.0 ease both (no wan_res, no film_clips job); why: the tumble is dropped; a push on the poised boulder; pebbles/sfx carry it; best hosted Seedance 2.5 candidate (7.2 s must be split to <=6 s) |
| 14 | glide | V4 gun muzzle faced to a live bird | subject: "before the black muzzle of an old gun" -> "beside the black barrel of an old gun lying on the ground"; why: same treatment as shot 6: the gun lies at rest beside the cockerel; the plant for the peak shot 15 is kept *(new still)* |

## f01s013: 12 shots, 2 failing, 0 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 5 | glide | V1 hands in action without a close framing | framing medium shot -> close-up; why: the rolled certificate held at the chest is the beat: close-up *(new still)* |
| 9 | glide | V1 hands in action without a close framing | subject: "head held high" -> "head high"; why: 'held' read as a hand verb; false positive |

## f01s014: 11 shots, 1 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 9 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.04 pan_x 0.0 ease both (no wan_res, no film_clips job); why: the beam settling and the sheet being lifted are dropped; hand already resting |

## f01s015: 13 shots, 2 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 5 | wan | Wan film_clip; V1 hands in action without a close framing; V2 more than 3 faces; V1 | Wan -> glide: camera drift zoom 0.03 pan_x 0.03 ease both (no wan_res, no film_clips job); subject: "two Bengali gentlemen in white dhotis and chadars at left and right foreground, seen from behind and the side, the left with palms joined, the right holding a marigold garland across both outstretched hands" -> "the backs of two gentlemen in white dhotis and chadars at left and right foreground, a marigold garland draped across the right one's forearms"; why: the two suppliants counted as faces beside the 2 refs (4); drawn as backs, hands words removed *(new still)* |
| 9 | glide | V1 hands in action without a close framing | subject: "its brass offering plate bare" -> "its brass plate bare"; why: 'offering' read as a hand verb; false positive |

## f01s016: 12 shots, 2 failing, 0 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 5 | glide | V1 hands in action without a close framing | subject: "holding a brass tray of sweets and a marigold garland" -> "a brass tray of sweets and a marigold garland carried on her forearm"; subject: "Kailas babu in white with joined palms" -> "Kailas babu in white bowing in greeting"; why: hold verb and palms dropped *(new still)* |
| 9 | glide | V1 hands in action without a close framing | subject: "hands clasped behind him" -> "hands behind his back"; why: hands out of sight *(new still)* |

## f01s017: 8 shots, 2 failing, 2 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 5 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.05 pan_x 0.0 ease both (no wan_res, no film_clips job); why: the expression change is dropped; close-up of the sly sparkle; optional hosted Veo 3.1 Lite (acting_face) |
| 8 | wan | Wan film_clip; V1 hands in action without a close framing | Wan -> glide: camera push_in zoom 0.04 pan_x 0.0 ease both (no wan_res, no film_clips job); subject: "a sly grin dawning as he dips a pen and begins to write out his plan" -> "a sly grin dawning as he sits over a pen, an inkwell and a blank sheet, his plan taking shape"; why: 11.5 s glide (long); writing action removed *(new still)* |

## f01s018: 18 shots, 5 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 8 | glide | V1 hands in action without a close framing | subject: "hands clasped before him" -> "hands folded before him"; why: hands at rest *(new still)* |
| 9 | glide | V1 hands in action without a close framing | subject: "bowing politely with joined palms to the portly" -> "bowing politely to the portly"; why: palms dropped *(new still)* |
| 13 | glide | V1 hands in action without a close framing | subject: "one hand on the edge of the door-frame" -> "one hand resting on the edge of the door-frame"; why: hand at rest on the frame *(new still)* |
| 14 | glide | V1 hands in action without a close framing | subject: "speaking eagerly with one hand lifted a little" -> "speaking eagerly"; why: hand dropped *(new still)* |
| 15 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.05 pan_x 0.0 ease both (no wan_res, no film_clips job); why: the slow knowing smile is dropped; close-up of the sideways smile; optional hosted Veo 3.1 Lite (acting_face) |

## f01s019: 18 shots, 3 failing, 0 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 7 | glide | V5 | subject: "an imagined pair-horse carriage seen from the front trotting" -> "an imagined carriage in side view drawn by two horses, trotting"; why: 'pair-horse' is one token so the linter misses it; side view and horse count added *(new still)* |
| 12 | glide | V1 hands in action without a close framing | subject: "hands clasped at his chest" -> "hands folded at his chest"; why: hands at rest *(new still)* |
| 14 | glide | V1 hands in action without a close framing | subject: "palms joined before his chest" -> "hands folded at his chest"; why: hands at rest *(new still)* |

## f01s020: 15 shots, 6 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 1 | glide | V1 hands in action without a close framing | subject: "waving a worry aside with an open palm" -> "brushing a worry aside with a dismissive shake of the head"; why: palm dropped *(new still)* |
| 6 | glide | V5 horse and carriage without side view and horse count | subject: "two bay horses in brass harness drawing up, seen from a low three-quarter front angle at the threshold, their heads and the black carriage filling the frame" -> "a black carriage in side view drawn by two bay horses in brass harness, drawing up at the threshold, filling the frame"; why: side view and the horse count of two *(new still)* |
| 8 | glide | V1 hands in action without a close framing | subject: "one arm lifted with open palm" -> "one arm lifted"; why: palm dropped *(new still)* |
| 12 | wan | Wan film_clip | Wan -> glide: camera drift zoom 0.03 pan_x 0.05 ease both (no wan_res, no film_clips job); why: 8.5 s glide; the hurried walk and bows are dropped (shot 13 shows the bow) |
| 13 | glide | V1 hands in action without a close framing | subject: "bowing low with joined palms in the arched doorway" -> "bowing low in the arched doorway"; why: palms dropped *(new still)* |
| 15 | glide | V3? animals without a stated number; V5 horse and carriage without side view and horse count | subject: "the black carriage and bay horses waiting in the bright lane beyond" -> "the black carriage in side view with its two bay horses waiting in the bright lane beyond"; why: side view and horse count added *(new still)* |

## f01s021: 12 shots, 3 failing, 0 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 4 | glide | V1 hands in action without a close framing | subject: "reading from a blank sheet of paper held at chest height" -> "reading from a blank sheet of paper at chest height"; why: 'held' read as a hand verb |
| 7 | glide | V1 hands in action without a close framing | subject: "a cut-glass and silver rose-water sprinkler held in his right hand against his chest, a small silver perfume box on his open left palm" -> "a cut-glass and silver rose-water sprinkler and a small silver perfume box carried against his chest"; why: hands dropped, props carried at the chest *(new still)* |
| 12 | glide | V1 hands in action without a close framing | subject: "hands joined in front of him" -> "hands folded in front of him"; why: hands at rest *(new still)* |

## f01s022: 15 shots, 4 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 6 | glide | V1 hands in action without a close framing | subject: "a cut-glass and silver rose-water sprinkler in his right hand against his chest and a small silver perfume box in his left" -> "a cut-glass and silver rose-water sprinkler and a small silver perfume box carried against his chest"; subject: "who bows with joined palms" -> "who bows low"; why: hands dropped *(new still)* |
| 7 | glide | V5 horse and carriage without side view and horse count | subject: "a black carriage and two bay horses waiting at an arched doorway" -> "a black carriage in side view drawn by two bay horses waiting at an arched doorway"; why: side view (horse count already two) *(new still)* |
| 11 | wan | Wan film_clip; V5 horse and carriage without side view and horse count | Wan -> glide: camera drift zoom 0.04 pan_x 0.06 ease both (no wan_res, no film_clips job); subject: "a glossy black carriage with two bay horses waiting in the sunlit lane beyond" -> "a glossy black carriage in side view drawn by two bay horses waiting in the sunlit lane beyond"; why: the peons walking is dropped; carriage given a side view and two horses *(new still)* |
| 12 | glide | V1 hands in action without a close framing | subject: "a slow nod of understanding, joined palms at his chest" -> "a slow nod of understanding"; why: palms dropped *(new still)* |

## f01s023: 15 shots, 5 failing, 0 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 1 | glide | V1 hands in action without a close framing | subject: "one hand pressed to his ribs" -> "winded, his shoulders heaving"; why: hand dropped *(new still)* |
| 2 | glide | V1 hands in action without a close framing | subject: "one hand pressed to his ribs" -> "winded, his shoulders heaving"; why: hand dropped *(new still)* |
| 7 | glide | V1 hands in action without a close framing | subject: "her faded blue sari gathered in one hand" -> "her faded blue sari gathered at her waist"; why: hand dropped *(new still)* |
| 11 | glide | V1 hands in action without a close framing | subject: "gentle smile, palms joined at his chest in a courteous greeting" -> "gentle smile, head dipped in a courteous greeting"; why: palms dropped *(new still)* |
| 12 | glide | V1 hands in action without a close framing | subject: "one hand still pressed to his ribs, his shoulders gone still" -> "his breath still short, his shoulders gone still"; why: hand dropped *(new still)* |

## f01s024: 11 shots, 2 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 2 | glide | V5 | subject: "a pair-horse carriage a tiny dark shape rolling away" -> "a carriage in side view drawn by two horses, a tiny dark shape rolling away"; why: 'pair-horse' is one token so the linter misses it; side view and horse count added *(new still)* |
| 5 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.04 pan_x 0.0 ease both (no wan_res, no film_clips job); why: the sinking shoulders are dropped; hand already resting on the frame |

## f01s025: 13 shots, 2 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 4 | glide | V1 hands in action without a close framing | subject: "one hand loose at his side" -> "arms loose at his sides"; why: arms at the sides *(new still)* |
| 8 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.04 pan_x 0.0 ease both (no wan_res, no film_clips job); why: smoothing and the swaying flame are dropped; hands already resting |

## f01s026: 13 shots, 4 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 2 | glide | V1 hands in action without a close framing | subject: "a bulky white cloth bundle held against his chest" -> "a bulky white cloth bundle against his chest"; why: 'held' read as a hand verb |
| 4 | glide | V1 hands in action without a close framing | subject: "the white bundle held to his chest" -> "the white bundle against his chest"; why: 'held' read as a hand verb |
| 7 | glide | V1 hands in action without a close framing | subject: "the white bundle held to his chest" -> "the white bundle against his chest"; why: 'held' read as a hand verb |
| 10 | wan | Wan film_clip | Wan -> glide: camera drift zoom 0.03 pan_x 0.04 ease both (no wan_res, no film_clips job); why: 8.5 s glide; the sweeping arc and clapping are dropped; hands already resting |

## f01s027: 18 shots, 5 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 5 | glide | V1 hands in action without a close framing | subject: "one hand lifted in a closing flourish" -> "a closing flourish"; why: hand dropped *(new still)* |
| 11 | glide | V1 hands in action without a close framing | subject: "bowing low with joined palms at his chest before" -> "bowing low before"; why: palms dropped *(new still)* |
| 13 | glide | V1 hands in action without a close framing | subject: "a faint rueful smile, palms joined at his chest" -> "a faint rueful smile"; why: palms dropped *(new still)* |
| 14 | wan | Wan film_clip; V1 | Wan -> glide: camera drift zoom 0.03 pan_x -0.04 ease both (no wan_res, no film_clips job); subject: "telling a tale with sweeping hands and a beaming smile, the narrator seated beside him smiling, an open hand resting on his knee" -> "telling a tale with a beaming smile, the narrator seated beside him smiling, his open hand resting on his knee"; why: 9.4 s glide; sweeping hands removed *(new still)* |
| 15 | glide | V1 hands in action without a close framing | subject: "one holding a plain unprinted paper-wrapped tobacco packet" -> "a plain unprinted paper-wrapped tobacco packet on one neighbour's knee"; why: 'holding' read as hands |

## f01s028: 16 shots, 4 failing, 1 Wan, 0 hosted
| shot | kind | breaks | fix |
|---|---|---|---|
| 2 | glide | V1 hands in action without a close framing | subject: "hands joined low at his waist" -> "hands folded low at his waist"; why: hands at rest *(new still)* |
| 5 | wan | Wan film_clip | Wan -> glide: camera push_in zoom 0.04 pan_x 0.0 ease both (no wan_res, no film_clips job); why: the embrace is dropped (still shows the close two-shot); optional hosted Kling 4 two_character is ElevenLabs spend with no cap given, not proposed |
| 6 | glide | V1 hands in action without a close framing | subject: "one hand raised, palm open, in delighted wonder, laughing and speaking" -> "in delighted wonder, laughing and speaking"; why: hand dropped *(new still)* |
| 15 | glide | V1 hands in action without a close framing | subject: "palms joined at his chest" -> "hands folded at his chest"; why: hands at rest *(new still)* |

## Hosted motion

- Film total 405 shots, cap floor(40.5) = 40. Hosted today: 6 (all f01s001 shots 2, 7, 10, 13, 14, 15, vidIQ minimax-h3, 180 credits, already imported). 6 <= 40, so no hosted shot has to become a glide for the cap. Keep all 6: shots 13 and 14 (falling silver threads) and 15 (guttering lamp) and 2 (curling smoke) are where only motion shows the beat; 7 and 10 carry less motion but dropping them saves nothing now.
- One flag for root/owner: reference-v1 `tool-routing.json` lists only kling-4, veo-3.1-lite and seedance-2.5 as hosted tools; the six clips are minimax-h3 (not listed), at 1344x768, and the plan shots carry no motion_role. Whether those clips stand is the owner's call; a remake would be new spend.
- Optional promotions of Wan shots to hosted (owner spend; adds nothing to the base replan, which makes all 23 Wan shots glides): f01s012#11 boulder tips and tumbles (seedance-2.5 environment_wide; 7.2 s, hosted clips must be <= 6 s, so split the shot at the tip), f01s001#12 lamps flare (seedance-2.5; 6.4 s, trim or split), f01s004#11 storm turns to clear morning (seedance-2.5, 5.9 s), f01s002#9 lamps blaze (seedance-2.5, 4.9 s), f01s017#5 sly sparkle (veo-3.1-lite acting_face, 5.9 s), f01s018#15 knowing smile (veo-3.1-lite acting_face, 6.1 s, trim). That would be 12 hosted of 40 allowed. The two-person Wan shots (f01s005#11, f01s026#10, f01s028#5) would need kling-4 (ElevenLabs credits, no cap given), so they stay glides.
