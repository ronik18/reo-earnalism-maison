# Study: an illustrated Bengali history channel (8 Dec 2026), and what eav takes from it

The owner supplied a screen recording (18.5 s, 2940x1912, 60 fps, no audio track) of a long-form Bengali history video on a
channel with 15.7K subscribers (the page showed 439K views in three weeks on "Hutom Pyanchar Naksha: the book that shook
Kolkata's babu society", 10:11 long). The owner liked "its detailing in visualisation and content-context-based representation".
This file records what the recording shows, what it does not, and which parts eav now has, takes next, or leaves alone.
Nothing here copies the channel's artwork, mascot, wording or title: only the *method*. Facts below were read from extracted
frames (every 0.5 s plus a close read of six frames); anything about sound, voice, pacing beyond 18 s or the rest of the film is
unknown and marked as such.

## What the recording shows (verified from frames)

1. **The set carries the claim.** One narrated passage (about 27 words in 10 s, 2.7 words/s) is staged in ONE painted set, and
   every clause has a visible referent in it: "babus have set up a drinking party" is a man with a wine goblet and a cane;
   "a baiji dances" is the dancer; "in the name of the puja a competition of money" is the Durga image with rows of lamps,
   chandeliers and a long line of red velvet chairs (a European-furnished thakur-dalan, the babus' taste); the night windows show
   a rival mansion across the road. The place, period and class are in the props, not in the caption.
2. **Additive staging inside a held composition.** The dancer is alone at 0:12; the babu is in the frame by 0:13 as the words
   "babura" arrive. The composition then holds about 9.5 s, yet nothing is static: the dancer changes pose every 0.5 s (large
   pose changes, so a generated clip or limited animation, not a camera move), the mascot blinks and squints, lamps burn. The
   secondary figure (the babu) barely moves: only the hero element is animated.
3. **A flat mascot narrator in a painted world.** An owl (the book's narrator persona) is drawn flat, with a thick outline and
   two colours, against the dense painted set. It perches on the set, reacts to the line (eyes narrow into a smile on "laughing
   to himself") and recurs in the next set, larger and centred. A different style from the world makes it read as the narrator
   and never as a character in the story.
4. **Callout cartouches.** A red, gold-bordered rounded label with two or three white Bengali words appears beside the speaker
   for about two seconds, keyed to a phrase ("sees everything..."). On introduction the mascot gets a name tag (one word).
   Labels carry a punchline or a name, never the sentence (the sentence is the caption).
5. **Hard-edged slide into the next set.** At 0:21 the next set (the author's study: lamp, quill, ink, books, an armillary
   sphere, moon through a shuttered window) enters from the right with a straight vertical edge while the old scene keeps
   moving, then the camera is on the new set with the mascot moved to the centre. The study is a metaphor for the text
   ("the book was written here"), not a generic room.
6. **Art direction.** Kalighat/Company-school pata drawing at high ornament density; warm gold-red interior against indigo night
   outside (a colour-temperature split that puts the eye on the interior); cast, mascot and set share a limited palette.
7. **Packaging (from the sidebar, six thumbnails of the same channel).** Hand-lettered Bengali title inside the picture, thick
   outline, one or two colours, a question or a shock number ("one groom, 80 brides!", "what if the zamindar's rent is not
   paid?"); the video title is "book/subject: the dramatic claim | channel"; the description opens with the year and the hook.
8. **Captions** in the recording are the platform's own track (white on a black box, two lines, sound tags like [music]); they
   are not a design to copy.

Not known: the voice, music and sound, the cut rate over the whole film, how the clips were made (the pose changes suggest an
image-to-video model, but that is a belief), the production cost.

## Capability map

| # | What the sample does | eav today | Decision |
|---|---|---|---|
| C1 | Every spoken clause has a visible referent in the set | `R1`-`R3`, `bible_refs`, the caption-hold check; no per-clause link between words and picture | **Build (advisory):** `shotplan.clause_depicts` lint: a shot's optional `depicts` list names, per spoken clause, the visible element; a missing one is advice `L13`, never a block |
| C2 | Additive reveal inside a held composition | R1 flags a frame at least 0.9 similar to the span anchor for over 6 s; a reveal changes the frame, so by that rule it resets the span (belief: test on a real cut before relying on it) | **Document and test** (below): plan a reveal in the Wan/hosted prompt ("the babu walks in from the left at 4 s") instead of cutting to a second still |
| C3 | Flat narrator mascot | `sketch` shots (pencil reveal) and bible characters only | **Owner decision.** A mascot is a new recurring character and brand element (design scope), so it is not built. If approved: a transparent PNG loop composited by the same overlay as C4 |
| C4 | Callout cartouche (keyword label, name tag) | none | **Build, opt-in:** optional `callouts` on a shot: `{text, at, dur, pos}`; one style from the confirmed style pack, safe-area checked, off by default so no existing film changes |
| C5 | Hard-edged slide between sets | `dissolve`, `cut`, `match` only | **Build, opt-in:** transition `slide` (ffmpeg `xfade slideleft`, 0.6 s) allowed in plans; never used unless a plan asks |
| C6 | Place and period in the props (lamps, chandeliers, drum, idol) | the lookbook and period lexicons exist for words; prompts rely on the author | **Build (advisory):** `lookbook-check` already runs; add the `depicts` data of C1 to the review packet so the reviewer sees word-to-prop pairs |
| C7 | Warm/cool split of interior and night | `layer-grades.json` grades by layer | **No code.** Add as a prompt note in the lookbook recipe |
| C8 | Packaging: lettered title in picture, question or number | `packaging` command and `references/growth-engine.md` | **Feed the packaging step** with the pattern list in section "Packaging patterns" below |

## Packaging patterns observed (for the packaging step, not for copying)
- Title = subject + the dramatic claim as a question or a number + channel name.
- The picture carries 2-4 lettered words, outlined, in the film's own art style.
- First 12 s: the hook line and the set that shows it in the same breath.

## What would prove each item works
- C1: a plan with `depicts` for every clause passes `L13` clean; one with a gap lists the clause.
- C2: render a 9 s shot whose clip reveals an actor at 4 s and run `qc`'s `new_info` on it; it must pass. If it fails the belief is wrong and C2 is struck here.
- C4, C5: a unit test that the filter graph and the plan validator accept them, a render of one shot that shows the cartouche inside the safe area, and the default plan (no callouts, no slide) producing byte-identical shot cache keys as before.
