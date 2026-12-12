# কাবুলিওয়ালা: proposed scene split (film-01)

**DRAFT, nothing approved.** Machine-readable copy: `scenes.json`.

## How the split was made

The split is the one `eav plan` will produce: it was computed by running `eav.scenes.plan_film` (the pure function behind `eav plan`; 120 wpm, scenes of 30 to 90 s, a scene closes at a paragraph end once it reaches 30 s) in memory on the intake source, with positional anchors p01 to p69. Nothing was written to a title root. The result is **28 scenes, the same count as Thakurda** (Thakurda: 28 scenes, 17,947 characters, 30.5 to 79 s each; Kabuliwala: 15,012 characters, 30.5 to 83.5 s by the eav estimate). No scene splits a paragraph, so each scene's English text is exactly the same paragraph numbers of the AI translation (1:1).

- Bengali: 69 paragraphs, 15,012 characters, eav estimate 1172 s. Thakurda's real scene audio ran at about 11.4 characters a second of speech, which gives about 1,317 s of speech, or about 23 minutes with each scene's 0.85 s lead-in and 2 s tail.

- English (AI translation): 69 paragraphs, 17,558 characters, eav estimate 1648 s at 120 wpm; at the English narrator's roster estimate of 14 characters a second, about 1,254 s (21 minutes). English scenes keep the Bengali scene ids and anchors (derived lane), so some English scenes run past 90 s; that is expected for a derived language.

- Wan beats: R12 allows one per scene. `core` = the 8 beats funded in the US$10 plan (`estimate.md`); `optional` = glide unless the owner funds it.

- Moods use the expressive set (calm, happy, sad, anger, fear, surprise). Music suggestions follow Thakurda's route: a VCSL editorial score (local, free) with Indian chamber colour (esraj, bansuri, sarod, tanpura, shehnai), no drums or vocals under narration, one key family per mood, and music that falls silent at each scene's peak.


## Summary

| Scene | ¶ (bn = en) | bn chars | en chars | est. s (bn) | Place | Time | Mood | Wan |
|---|---|---|---|---|---|---|---|---|
| f01s001 | 1 | 449 | 462 | 40.5 | study | autumn morning | calm (warm, wry) |  |
| f01s002 | 2-3 | 402 | 530 | 32.5 | study | autumn morning | happy |  |
| f01s003 | 4-6 | 495 | 523 | 39.5 | study / novel_vision | autumn morning | happy (comic) | optional |
| f01s004 | 7-8 | 483 | 560 | 36.5 | study window / lane | autumn morning | surprise | core |
| f01s005 | 9-10 | 516 | 629 | 40.0 | street_door / study | autumn morning | happy (comic) |  |
| f01s006 | 11-13 | 557 | 638 | 43.0 | study | autumn morning | calm (wary) | optional |
| f01s007 | 14 | 579 | 727 | 42.5 | street_door | autumn morning | happy | core |
| f01s008 | 15-20 | 431 | 520 | 33.5 | inner_courtyard | autumn morning | anger (domestic, light) |  |
| f01s009 | 21-23 | 455 | 513 | 33.5 | street_door | autumn morning | happy |  |
| f01s010 | 24-25 | 358 | 415 | 30.5 | street_door | autumn morning | happy | optional |
| f01s011 | 26-27 | 440 | 537 | 31.5 | street_door | autumn morning | happy (comic) | core |
| f01s012 | 28-29 | 1086 | 1408 | 83.5 | study / pass_vision | autumn morning | calm (wonder) | core |
| f01s013 | 30-31 | 752 | 811 | 57.5 | inner_courtyard / study | autumn morning | fear (gently comic) |  |
| f01s014 | 32-33 | 860 | 1023 | 68.0 | study at dusk | dusk (winter coming) | calm turning warm | optional |
| f01s015 | 34 | 442 | 547 | 34.0 | study / winter_lane | winter morning | calm, then surprise |  |
| f01s016 | 35-36 | 506 | 549 | 36.5 | winter_lane / street_door | winter morning | fear | core |
| f01s017 | 37-40 | 505 | 553 | 38.0 | street_door | winter morning | sad (bittersweet) | core |
| f01s018 | 41-43 | 663 | 714 | 53.5 | lane / street_door / study | autumn mornings passing | sad (wry) |  |
| f01s019 | 44-45 | 468 | 562 | 33.5 | lane / rooftops | autumn morning | calm (luminous, tender) |  |
| f01s020 | 46-47 | 426 | 618 | 33.5 | gate_platform / wedding_courtyard | wedding morning | sad (Bhairavi ache under festivity) | optional |
| f01s021 | 48-52 | 533 | 563 | 45.5 | study | wedding morning | fear (unease) |  |
| f01s022 | 53-55 | 644 | 685 | 50.5 | study door | wedding morning | sad | optional |
| f01s023 | 56-59 | 415 | 426 | 35.0 | study door / study | wedding morning | sad |  |
| f01s024 | 60-61 | 492 | 539 | 44.0 | study | wedding morning | sad (tender) | optional |
| f01s025 | 62-63 | 816 | 1011 | 59.0 | study | wedding morning | sad (the turn) |  |
| f01s026 | 64-65 | 396 | 452 | 31.0 | study | wedding morning | sad | optional |
| f01s027 | 66 | 419 | 547 | 33.5 | study / homeland_vision | wedding morning | sad (longing) | core |
| f01s028 | 67-69 | 424 | 496 | 32.0 | study / wedding_courtyard at dusk | wedding day to dusk | happy (quiet, warm) | core |

## Scenes

### f01s001 (¶1, English ¶1)

- **Beat:** The narrator introduces Mini, his five-year-old chatterbox, whom only he cannot bear to silence.
- **Place / time:** study; autumn morning
- **Characters:** narrator, mini_child, mother
- **Mood / music:** calm (warm, wry); solo esraj and tanpura, light and playful, D dorian ~70 bpm; one motif for Mini (a skipping bansuri figure) introduced here
- **Notes:** Mother seen only at the edge (she 'often silences her'); keep the scene in the study.

### f01s002 (¶2-3, English ¶2-3)

- **Beat:** Mini bursts in on chapter seventeen of his novel: Ramdayal the doorkeeper says 'kauwa' for crow; Bhola says an elephant in the sky sprays the rain.
- **Place / time:** study; autumn morning
- **Characters:** narrator, mini_child
- **Mood / music:** happy; Mini's motif on bansuri over a soft drone, light pizzicato on sitar
- **Notes:** Bhola's elephant can be an imagined cloud elephant (no person). Ramdayal and Bhola are undrawn.

### f01s003 (¶4-6, English ¶4-6)

- **Beat:** 'What is Ma to you?' He sends her to play; she plays agdum-bagdum at his feet while his novel's hero leaps from a prison window into the river.
- **Place / time:** study / novel_vision; autumn morning
- **Characters:** narrator, mini_child
- **Mood / music:** happy (comic); playful bansuri, a mock-heroic swell under the novel's leap (brief, ironic)
- **Wan beat (optional (glide in the US$10 plan; Colab CU or owner-funded), 1280x704 (faces or hands)):** novel_vision: two tiny figures leap from the moonlit tower window toward the river (no faces; 896x512 is enough)
- **Notes:** The novel vision is an imagined layer: dissolve in and out (L1/L2).

### f01s004 (¶7-8, English ¶7-8)

- **Beat:** Mini runs to the window shouting 'Kabuliwala, O Kabuliwala!': a tall Afghan in loose clothes and turban, bag on shoulder, grape boxes in hand, strolls down the lane.
- **Place / time:** study window / lane; autumn morning
- **Characters:** mini_child, rahamat, narrator
- **Mood / music:** surprise; lane ambience bed; a low rubab-like plucked figure (sarod) enters with Rahamat: his motif
- **Wan beat (core (first-pass Modal plan), 1280x704 (faces or hands)):** Rahamat walks slowly down the lane, bag swaying (one slow walk, every figure already in frame; wide, so legs read small)
- **Notes:** First sight of Rahamat: dignified, warm, never ominous, even though the narrator jokes about an 'apad' arriving.

### f01s005 (¶9-10, English ¶9-10)

- **Beat:** At his smile Mini flees to the inner rooms, sure the bag holds children like her; Rahamat salaams and the narrator feels bound to buy something.
- **Place / time:** street_door / study; autumn morning
- **Characters:** rahamat, narrator, mini_child
- **Mood / music:** happy (comic); Rahamat's sarod motif warm, Mini's bansuri scurrying away
- **Notes:** Mini's fear of the bag is told, not drawn: no children inside a bag on screen.

### f01s006 (¶11-13, English ¶11-13)

- **Beat:** Something is bought; frontier talk (Abdur Rahman, Russians, English). 'Babu, where is your larki?' Mini is fetched, clings to her father's knee and refuses his raisins and apricots.
- **Place / time:** study; autumn morning
- **Characters:** narrator, rahamat, mini_child
- **Mood / music:** calm (wary); conversation bed; Mini's motif hesitant
- **Wan beat (optional (glide in the US$10 plan; Colab CU or owner-funded), 1280x704 (faces or hands)):** Rahamat holds out a palm of raisins and apricots, Mini edges behind her father's knee (two figures, no touch)
- **Notes:** No maps for the frontier talk (lettering): the two men talking, dried fruit on the table.

### f01s007 (¶14, English ¶14)

- **Beat:** Days later: Mini chatters on the bench by the door, Rahamat sitting on the ground at her feet, listening and answering in broken Bengali; her little sari-end is full of nuts. The narrator gives him a half-rupee, which he pockets.
- **Place / time:** street_door; autumn morning
- **Characters:** mini_child, rahamat, narrator
- **Mood / music:** happy; both motifs together for the first time, gentle
- **Wan beat (core (first-pass Modal plan), 1280x704 (faces or hands)):** Rahamat, seated on the ground, laughs and nods while Mini talks (medium, his gesture only)
- **Notes:** Key friendship image: daylight, open doorway, father present at the end. No touching.

### f01s008 (¶15-20, English ¶15-20)

- **Beat:** At home, a sixteen-anna row over the half-rupee: the mother demands where Mini got it; 'I didn't ask, he gave it'; the narrator rescues her.
- **Place / time:** inner_courtyard; autumn morning
- **Characters:** mother, mini_child, narrator
- **Mood / music:** anger (domestic, light); short tense pizzicato, resolving warmly when the father steps in
- **Notes:** The coin is blank-faced and small in frame.

### f01s009 (¶21-23, English ¶21-23)

- **Beat:** It is not their second meeting: he comes almost daily with pistachios and almonds. Their running joke: 'What's in your bag?' 'Haanti!' (an elephant).
- **Place / time:** street_door; autumn morning
- **Characters:** mini_child, rahamat
- **Mood / music:** happy; light, bouncing; Rahamat's motif plays the 'haanti' as a low brass-like sarod drop

### f01s010 (¶24-25, English ¶24-25)

- **Beat:** The joke's subtle point is the elephant in the bag; the narrator enjoys an adult and a child laughing on an autumn morning. Second saying: 'Khokhi, you never go to your father-in-law's house!'
- **Place / time:** street_door; autumn morning
- **Characters:** rahamat, mini_child, narrator
- **Mood / music:** happy; warm, unhurried; the 'shoshurbari' phrase gets its own small figure (it returns three times)
- **Wan beat (optional (glide in the US$10 plan; Colab CU or owner-funded), 1280x704 (faces or hands)):** Rahamat throws back his head laughing, Mini laughing beside him (no touch)
- **Notes:** Plant the 'father-in-law's house' motif: it pays off in f01s017 and f01s026.

### f01s011 (¶26-27, English ¶26-27)

- **Beat:** Mini, raised in a modern household, does not know the word, so she asks back, 'Will you go to your father-in-law's house?'; Rahamat shakes a huge fist at an imaginary father-in-law: 'Me, I beat father-in-law!'
- **Place / time:** street_door; autumn morning
- **Characters:** mini_child, rahamat
- **Mood / music:** happy (comic); comic, a mock-fierce sarod flourish on the fist
- **Wan beat (core (first-pass Modal plan), 1280x704 (faces or hands)):** Rahamat raises one big fist in mock threat at the empty air, grinning (one slow gesture; hands at 1280x704; check fingers)
- **Notes:** The fist is comedy, never menace: big grin, Mini laughing.

### f01s012 (¶28-29, English ¶28-29)

- **Beat:** Mini laughs at the plight of the unknown 'father-in-law'. Autumn: the stay-at-home narrator travels in his mind with the Kabuli's stories: red mountains, a narrow pass, laden camels, turbaned merchants with spears and old flintlocks.
- **Place / time:** study / pass_vision; autumn morning
- **Characters:** narrator, rahamat, caravan
- **Mood / music:** calm (wonder); open, spacious: drone and long bansuri over a slow hand-drum-free pulse; Rahamat's motif widened; the vision layer in a brighter mode (lydian colour)
- **Wan beat (core (first-pass Modal plan), 896x512 (no faces or hands)):** pass_vision: the camel caravan winds slowly through the red-brown pass (no faces; 896x512)
- **Notes:** The longest scene (about 84 s, 1,088 characters): the paper edit may split the vision into several glides. Weapons are small, carried, never raised.

### f01s013 (¶30-31, English ¶30-31)

- **Beat:** Mini's mother fears every noise: drunks, thieves, snakes, malaria, 'goras'. She asks: don't children get stolen? Is there no slave trade in Kabul? Could a huge Kabuli not carry off a small child?
- **Place / time:** inner_courtyard / study; autumn morning
- **Characters:** mother, narrator
- **Mood / music:** fear (gently comic); uneasy low drone with a nervous tremolo, undercut by the narrator's amusement
- **Notes:** Her fears are hers: nothing she lists is drawn (no soldiers, no child-stealing). Show her face and the lane at the window.

### f01s014 (¶32-33, English ¶32-33)

- **Beat:** The narrator cannot forbid Rahamat without cause. Each year in mid-Magh Rahamat goes home and is busy collecting debts, yet always visits Mini, sometimes at dusk: a tall loose-robed figure in a dark corner, until Mini runs laughing to him.
- **Place / time:** study at dusk; dusk (winter coming)
- **Characters:** narrator, rahamat, mini_child
- **Mood / music:** calm turning warm; lamp-light hush; Rahamat's motif in the low register, then both motifs brighten
- **Wan beat (optional (glide in the US$10 plan; Colab CU or owner-funded), 1280x704 (faces or hands)):** Lamp-lit corner: Rahamat turns from the shadow with a smile as Mini runs in from the doorway (her run ends before him; no touch)
- **Notes:** Rahamat's winter shawl appears here. The 'apprehension in the dark corner' is resolved by the laugh, not exaggerated.

### f01s015 (¶34, English ¶34)

- **Beat:** A cold winter morning, about eight: the narrator corrects proofs, sun warming his feet under the table; the morning walkers are home. A commotion breaks out in the lane.
- **Place / time:** study / winter_lane; winter morning
- **Characters:** narrator
- **Mood / music:** calm, then surprise; thin, cool sustained strings (esraj) and room tone; a cut to silence on the commotion
- **Notes:** Proof sheets are blank cream (no lettering).

### f01s016 (¶35-36, English ¶35-36)

- **Beat:** Two constables bring Rahamat along bound, boys trailing; blood on his clothes, a bloody knife in a constable's hand. A neighbour denied a debt for a Rampuri shawl; in the quarrel Rahamat stabbed him.
- **Place / time:** winter_lane / street_door; winter morning
- **Characters:** rahamat, constables, lane_boys, narrator
- **Mood / music:** fear; low drone, no melody; ambience of the lane; music drops out under the account of the stabbing
- **Wan beat (core (first-pass Modal plan), 1280x704 (faces or hands)):** The constables lead Rahamat by the rope down the hazy lane toward the door (walk, wide; no knife, no blood)
- **Notes:** OFF-SCREEN VIOLENCE: the knife, the blood and the stabbing are only heard in the narration; picture holds on the lane, the faces, the rope.

### f01s017 (¶37-40, English ¶37-40)

- **Beat:** Rahamat curses the liar, then Mini runs out calling 'Kabuliwala!'; his face lights up. No bag today, so she asks 'Will you go to your father-in-law's house?' 'That's where I'm going.' Seeing her unamused: 'I'd beat father-in-law, but my hands are tied.'
- **Place / time:** street_door; winter morning
- **Characters:** rahamat, mini_child, constables, narrator
- **Mood / music:** sad (bittersweet); the 'shoshurbari' figure returns, now in a minor colour; Rahamat's motif cracked
- **Wan beat (core (first-pass Modal plan), 1280x704 (faces or hands)):** Rahamat's grim face breaks into a smile as he lifts his bound wrists a little (medium; hands and rope at 1280x704)
- **Notes:** Curses are not voiced as new words: the text only reports them. Constables in frame keep it an arrest, not a reunion.

### f01s018 (¶41-43, English ¶41-43)

- **Beat:** He is jailed for some years and forgotten. Fickle Mini forgets him too: first Nabi the groom, then girl friends; she no longer comes to her father's study.
- **Place / time:** lane / street_door / study; autumn mornings passing
- **Characters:** narrator, mini_child
- **Mood / music:** sad (wry); a slow passing-of-time cue: the bench empty, seasons turning; Mini's motif matures and moves away
- **Notes:** Prison is never shown; time passes over the empty bench and the lane. Nabi and the girl friends are undrawn or seen from behind.

### f01s019 (¶44-45, English ¶44-45)

- **Beat:** Many years later, another autumn: Mini's marriage is arranged for the Puja holidays. The morning is beautiful; washed autumn sunlight like molten gold even on the crowded brick houses of the lane.
- **Place / time:** lane / rooftops; autumn morning
- **Characters:** narrator
- **Mood / music:** calm (luminous, tender); radiant but restrained: tanpura, santoor-like shimmer; a first hint of shehnai
- **Notes:** The narrator's later look starts here.

### f01s020 (¶46-47, English ¶46-47)

- **Beat:** The shehnai plays raga Bhairavi from before dawn, as if weeping from his ribs; the courtyard fills with bustle: the awning raised on bamboo, chandeliers hung, shouts everywhere.
- **Place / time:** gate_platform / wedding_courtyard; wedding morning
- **Characters:** shehnai_players, wedding_household, narrator
- **Mood / music:** sad (Bhairavi ache under festivity); a real Bhairavi shehnai phrase (licensed or VCSL-composed) over festive ambience; never drown the narration
- **Wan beat (optional (glide in the US$10 plan; Colab CU or owner-funded), 1280x704 (faces or hands)):** The cream canvas awning lifts and settles as workmen tie the bamboo frame (slow cloth motion; no faces near camera)
- **Notes:** One of the score's anchor scenes: Bhairavi is named by the text.

### f01s021 (¶48-52, English ¶48-52)

- **Beat:** At his accounts, the narrator looks up: Rahamat salaams. Unrecognised at first: no bag, no long hair, no vigour, until the smile. 'Released from jail last evening.' The word jars; he wishes the man gone on this auspicious day.
- **Place / time:** study; wedding morning
- **Characters:** narrator, rahamat_after
- **Mood / music:** fear (unease); the shehnai distant through the wall; Rahamat's motif returns thin and older
- **Notes:** Identity: rahamat_after is a new anchor, deliberately unlike his younger self.

### f01s022 (¶53-55, English ¶53-55)

- **Beat:** 'There's a ceremony today; go.' At the door he hesitates: 'May I not see Khokhi once?' He believes Mini is still the same child, and has begged grapes, raisins and almonds from a countryman, his own bag long gone.
- **Place / time:** study door; wedding morning
- **Characters:** narrator, rahamat_after
- **Mood / music:** sad; very spare: one held note, the shehnai far off
- **Wan beat (optional (glide in the US$10 plan; Colab CU or owner-funded), 1280x704 (faces or hands)):** Rahamat stops in the doorway and turns back, the small grape box in his hands (slow turn; medium)

### f01s023 (¶56-59, English ¶56-59)

- **Beat:** 'No one can be seen today.' Hurt, he looks steadily at the narrator, says 'Babu, salaam' and leaves. A pang; then he returns of his own accord: 'These grapes and nuts are for Khokhi.'
- **Place / time:** study door / study; wedding morning
- **Characters:** narrator, rahamat_after
- **Mood / music:** sad; silence after 'Babu, salaam', then the motif softly on his return

### f01s024 (¶60-61, English ¶60-61)

- **Beat:** The narrator offers to pay; Rahamat grips his hand: 'You are kind, do not give me money. As you have a daughter, I have one at home; I bring dried fruit for your Khokhi remembering her face.' He draws a folded scrap of paper from inside his shirt and opens it on the table.
- **Place / time:** study; wedding morning
- **Characters:** narrator, rahamat_after
- **Mood / music:** sad (tender); the score thins to a single bowed line under his speech
- **Wan beat (optional (glide in the US$10 plan; Colab CU or owner-funded), 1280x704 (faces or hands)):** Rahamat's broad hands slowly unfold the creased paper on the table (hands-only framing; check fingers; slow)
- **Notes:** The grip on the narrator's hand is the one touch in the scene: adult to adult.

### f01s025 (¶62-63, English ¶62-63)

- **Beat:** A small soot handprint, not a photograph: the touch of his daughter's hand he carries to Calcutta every year. The narrator's eyes fill; father and father. He sends for Mini over the inner apartments' objections; she comes in red wedding silk with sandal paste, shy.
- **Place / time:** study; wedding morning
- **Characters:** narrator, rahamat_after, mini_bride
- **Mood / music:** sad (the turn); the film's peak: music falls silent on the handprint (peak rest), then the shehnai motif re-enters softly as Mini appears
- **Notes:** PEAK at about 70-85% of the scene on the handprint or 'he too a father'. The handprint is a hero insert: extra candidates, finger count reviewed by eye.

### f01s026 (¶64-65, English ¶64-65)

- **Beat:** Rahamat falters, then laughs: 'Khokhi, you go to your father-in-law's house?' Now she understands; she blushes and turns away. The narrator remembers their first meeting; his heart aches.
- **Place / time:** study; wedding morning
- **Characters:** rahamat_after, mini_bride, narrator
- **Mood / music:** sad; the 'shoshurbari' figure, last time, unresolved
- **Wan beat (optional (glide in the US$10 plan; Colab CU or owner-funded), 1280x704 (faces or hands)):** Mini, eyes lowered, turns her face away (one slow turn; medium shot from the narrator's side)
- **Notes:** Decorous framing only (depiction_rules.mini_bride).

### f01s027 (¶66, English ¶66)

- **Beat:** When Mini goes, Rahamat sighs and sits down on the floor: his own daughter too has grown in these eight years; he must meet her anew. The shehnai plays in the autumn sun; in a Calcutta lane he sees a desert mountain of Afghanistan.
- **Place / time:** study / homeland_vision; wedding morning
- **Characters:** rahamat_after, narrator
- **Mood / music:** sad (longing); shehnai Bhairavi and Rahamat's motif finally together; the vision opens wide
- **Wan beat (core (first-pass Modal plan), 1280x704 (faces or hands)):** Rahamat sinks slowly to sit on the floor, gaze far away (one slow movement; medium)
- **Notes:** The homeland vision has no people: the daughter is never given a face.

### f01s028 (¶67-69, English ¶67-69)

- **Beat:** The narrator gives him a banknote: 'Go home to your daughter; may your reunion bless my Mini.' The lights and the band are cut from the budget, the women grumble, but the auspicious lamps make the festival shine. (Dateline: Agrahayan 1299.)
- **Place / time:** study / wedding_courtyard at dusk; wedding day to dusk
- **Characters:** narrator, rahamat_after
- **Mood / music:** happy (quiet, warm); resolution: both motifs in the major, tanpura, then the lamps' glow; end sting
- **Wan beat (core (first-pass Modal plan), 896x512 (no faces or hands)):** Rows of small clay oil lamps flicker gold along the veranda at dusk (flame motion; no faces)
- **Notes:** Electric light and the Fort band are absent by the text: show only oil lamps. Paragraph 69 is the dateline 'অগ্রহায়ণ ১২৯৯' / 'Agrahayan 1299': spoken by the narration unless Maison marks it otherwise; never drawn (numerals).

## Things the paper edit must carry

- **f01s012** is the longest scene (about 84 s, 1,086 characters): the vision of the pass needs several glides and one Wan beat; keep weapons small and carried.
- **f01s016** is the violence beat: the stabbing, the knife and the blood are only heard. Picture: the lane, the faces, the rope.
- **f01s025** holds the film's peak (the handprint, 'he too is a father'): place it at 70-85 % of the scene on a measured pause; the score falls silent there. The handprint is a hero insert with extra candidates.
- **f01s028** ends on oil lamps only: the text says the planned new lighting and the Fort band were cut. Paragraph 69 is the dateline (অগ্রহায়ণ ১২৯৯ / Agrahayan 1299): narrated unless Maison marks it as a non-paragraph, never drawn.
- The 'father-in-law's house' saying recurs in f01s010, f01s011, f01s017 and f01s026: one musical figure carries it and changes each time (R8).
