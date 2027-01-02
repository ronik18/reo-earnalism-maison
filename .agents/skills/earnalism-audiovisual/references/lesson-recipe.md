# Lesson recipe: interview and how-it-works lessons

For a lesson in the system design interview series, or any short teaching video made from our own script, with the
series' AI presenter and invented characters. Not for a book: no edition, Maison export, scene plan or `init` is
needed. Everything else in the skill that a lesson touches still binds: rights, captions, emblem, end sequence,
spending, publishing. **It is ready only by the [ready bar](ready-bar.md), `kind: "lesson"`.**

## Settled for this series

| Question | Answer |
|---|---|
| Look | Illustrated story with people who react. This is the owner's pick, so `filmable_world` is `false`, the 70% real footage rule doesn't apply, and the office scenes of the `interview-prep` style pack aren't used. The benchmark for the look proof is the last lesson the owner liked |
| Words on screen | Short labels, code and numbers are part of the lesson. The reel rule of no text doesn't apply |
| Length and shapes | One script, under 3 minutes, in two layouts: 1920×1080 and 1080×1920. The 60 s or 120 s reel lengths don't apply, and the upright lesson isn't one of a film's two Shorts, so `release-pack check` doesn't fit: write the titles, descriptions, tags, settings and cover choices for each platform in one upload file |
| Sound | -14 LUFS ±1, true peak -1 dBTP at most, the series' one voice always in front. `qc`'s -16 is for book films |
| Language | Indian English master. The platforms' own translation makes the rest |
| Presenter | Called an AI presenter aloud. Intro wording is the owner's, used word for word; it is kept with the series' notes, so ask if you don't have it. Bracketed cues are never spoken |
| Voice and avatar ids, credits, prices | Kept outside this public repository |
| AI wording in posts | Only what a platform, law or licence requires (`release-pack.md`, rule 8) |
| Hosted credits | The presenter's clips and the moving shots are the exception to `free-stack.md`, only inside a limit the owner named for this lesson. None named: prepare everything that costs nothing, and ask for a limit with the price of each item |

## The shape of a lesson

Spoken lesson: about 150 s. With the end sequence (19 s wide, less upright) it stays under 180 s. At about 2.4 words a
second that is 330 to 350 words, pauses included; time the real recording before any picture is made.

| Part | About | What it does |
|---|---|---|
| Question | 0-4 s | The surprising result, shown and asked. No hello yet |
| Hello | 12-13 s | The presenter, over something moving |
| Story | 20 s | Two people want one thing. The obvious answer visibly fails, and they react |
| First answer | 25 s | One step, seen working on the same two people |
| Proof | 12 s | Our own test, both ways, with real numbers and "our test" on screen |
| The twist | 40 s | One condition changes, the first answer breaks, it's repaired one idea at a time |
| Your turn | 10 s | A question for the viewer, with 3 seconds or more to think |
| One good answer | 15 s | Said as one good answer, never the only one |
| Take away | 12 s | Three rules at most, each already shown |
| End | `bookends.md` | The end sequence for its shape |

Write for the ear: short sentences, a name for everybody, a joke where it costs nothing. Every few seconds somebody
wants, waits, wins or loses. A diagram that only moves its arrows is the version the owner called monotonous.

**Where drawn lessons lose points:** movement first, then empty upright pictures, then a slow start. Independent reviewers put
the ceiling of drawn characters that swap between still poses under 95. So a lesson planned with still poses is planned
to miss the target. Before the script is final, name the 6 to 8 changes of
feeling that carry the story, and plan a real animated move for each. If the limit doesn't pay for them, tell the owner
then that the lesson will probably land under 95, not after the reviews. One More Twist is ready from 90 (the owner's
mark for that series, [ready bar](ready-bar.md)); set `series` to `one-more-twist` in its record, and still plan for 95.

**The hello** is where independent reviewers first lost interest. The owner's wording stands until the owner picks a shorter one: say once
what it costs, offer a version that starts the story within 9 s, and put the credentials on a name card.

## Facts before the script is recorded

1. Write the smallest real program of the story and run it on the real thing (the database, queue or protocol named in
   the lesson), many times and at once. Save the program and its output under `facts/`.
2. Run the wrong way too. Its failure is the lesson's best number. Give the range, never only the worst case.
3. Attack your own answer: the late message, the same message twice, messages out of order, a crash after every step,
   two messages for one event under different ids. Each is run, or ruled out with a reason.
4. Put every line of code from the **finished frame and the description** through the same test. A line shortened for
   the screen is a different line. A check left out to save space is an error, not a simplification.
5. Open the maker's own documentation for each rule. Note the version and the setting it depends on.

## Pictures that hold

- **People:** draw each character once as a sheet of poses, then make moving shots between two of those poses. No prop
  leaves a hand, nothing crosses the frame's edge, and hands stay away from faces.
- **Crowds:** never ask for a crowd in one picture; far faces melt. Draw people one at a time or in small groups, open
  every face, and seat them row by row. No person twice where a viewer could see both.
- **Keyed figures:** step through the edges for colour spill, and stand every figure on or behind something.
- **Changes of pose:** animate from the start pose to the end pose. Never swap two poses while the person is on screen.
  Effects start on the frame of contact. Nothing changes within 10 frames of a cut.
- **Causes:** write beside each one in the script the frame where the picture proves it.
- **Big hands stay still.** A hand that fills a third of the upright frame and moves will be looked at, and will melt.
- **Moving shots:** list each clip's bad frames and skip them in the build file, so a rebuild can't bring them back.
- **Upright is its own layout.** Place big faces first, then the captions where no face ever is, then the labels.
- **One finish, several lights:** props are painted like the places they stand in; each act has its own light or place.
- **Code:** one statement on screen, in a fixed-width face, the part being spoken lit. Hold it for its reading time.

## Build so that a fix stays fixed

One timeline drives the picture, sound, captions and both shapes. The series name is in one place. Keep finished clips,
voice takes and the build files in the title's own folder; a fix is made there and both shapes are built again.

## Before the first review

The cheapest faults to catch yourself: a card up for too short a time, a caption over a face in one shape only, an old answer
still on screen when its opposite arrives, a figure floating above a card, an old name in the file's own title, a sign
the description won't accept. The questions in `ready-checks.json` are these faults, so answer them honestly first.
