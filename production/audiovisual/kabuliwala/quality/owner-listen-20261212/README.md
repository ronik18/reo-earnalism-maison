# কাবুলিওয়ালা: two lines for the owner's listen before the G3 review mix

Job narration-elevenlabs-b4986301 (Subhajit, eleven_v3), takes digest 987c90dc3804, score 80.1.

`bundle-audio --narration-only --review` refuses to build the full-listen mix while the score marks
two lines as possibly silent or cut off. Root's reading of both is a line-split artefact, not missing words:
the whole takes read at a normal rate. Only the owner's listen can settle it. If both lines are complete,
root builds the review mix with `--accept-qc f01s001-002,f01s017-003` (exactly these two keys).

| # | Line | Words | Why the score flags it | Listen to |
|---|------|-------|------------------------|-----------|
| 1 | f01s001-002 | আমার পাঁচ বছর বয়সের ছোটো মেয়ে মিনি এক দণ্ড কথা না কহিয়া থাকিতে পারে না। | The narrator runs the heading কাবুলিওয়ালা straight into this sentence with no pause, so the cut after the heading falls at 6.73 s (expected about 1.1 s): the heading's piece holds the sentence and this line's piece is only 0.6 s. ElevenLabs' word timings: heading 0.08-0.80 s, next word 1.20 s. | `01-f01s001-t01-whole-take.mp3`, first 8 s (the sentence should be whole after the title) |
| 2 | f01s017-003 | রহমতের মুখ মুহুর্তের মধ্যে কৌতুকহাস্যে প্রফুল্ল হইয়া উঠিল। | The line before it is only the book's elision mark (…।), which has nothing to speak, yet the splitter gives it its own pause: that pause falls inside this sentence (17.16 s), so this line's piece is 1.2 s. The whole take is 18.5 s for 216 characters (11.7 a second; typical 12.3). | `02-f01s017-t01-whole-take.mp3`, from about 13 s to the end |

The `*-line-*.mp3` files are the pieces exactly as cut, for reference.

Splitter fix (for later imports, not these takes): a unit with nothing to speak should share the
previous pause instead of taking its own, and a pause far from the expected cut should not win over an
estimated cut. Queued as a tooling change; it does not change these takes.
