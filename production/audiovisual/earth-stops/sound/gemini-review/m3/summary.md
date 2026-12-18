# Mix 3: model audio review (advisory), round m3

Status: usable (the known-answer control was caught). Advisory evidence only: it accepts nothing and a person's listen is still owed.

Model: the validated review model (`gemini-3.8-flash`, reported version 3.0), standard profile, thinking medium, purpose work, rubric `mix-listen/1`, no tools, no grounding. Ten requests, one generation each, no retry. Counted cost of the round from the ledger rows added (keys `gr.es-mix3-*#1`): **US$0.060550** (worst-case reservations are larger and were released at settlement; no balance is recorded). All ten results pass `gemini-review check`.

## What was sent (clips are private and stay in scratch; packets here carry no audio)

| id | what | seconds | candidate sha256 |
|---|---|---|---|
| es-mix3-a01 | mix3_master (168.21-187.69 s) | 19.48 | `1499ae86e9215f5ad77db4ddaca1c305bbc1c4fd7b38bd01554fbd6d8c4a6abd` |
| es-mix3-a02 | narration_only (168.21-187.69 s) | 19.48 | `b0928805be745dea311612716ce8730178919a41e9d9ca0d36aa0addda430e1a` |
| es-mix3-a03 | mix2_master (168.21-187.69 s) | 19.48 | `1499ae86e9215f5ad77db4ddaca1c305bbc1c4fd7b38bd01554fbd6d8c4a6abd` |
| es-mix3-a04 | control_phrase_silenced (168.21-187.69 s) | 19.48 | `bc03d0ad1a1b860f9b28ab33fd3e18de5307e0c00ab07d0ddd2aceab809a4104` |
| es-mix3-b-s1 | mix 3 master, 0.0-32.64 s | 32.64 | `63b60d7a8fd809de25ef68b53b21b091c258ad5479219603aba5e213b884440c` |
| es-mix3-b-s2 | mix 3 master, 32.64-115.5 s | 82.86 | `a99caecc93475c2b50d54beb4fcf2d797cae73ba3c4931fb7caf9255f2b1312c` |
| es-mix3-b-s3 | mix 3 master, 115.5-172.82 s | 57.32 | `d8a039b0d6a5ca29dd451b479ba5d18a741126330e40488bdf162f319fceced8` |
| es-mix3-b-s4 | mix 3 master, 172.82-337.87 s | 165.05 | `a7bccba101aa5d3799e532af8a90a3e7585fd634df5e2815ebb2a689893b2d40` |
| es-mix3-b-s5 | mix 3 master, 337.87-440.4 s | 102.53 | `caf3012290bfd115c2391df930d33379d3f2b88d5c8e89159af972db3fc3d223` |
| es-mix3-b-s6 | mix 3 master, 440.4-535.583333 s | 95.183 | `18b3390251a0c82e28c72945fd05a7bccb25f3114b3ece62647dcd6e9281f042` |

Master: sha256 begins 5680a3d2, 535.58 s. Clips: mp3, 192 kb/s stereo 48 kHz (the API takes wav or mp3 only; wav of the longer cuts would pass 10 MB). Built by `build_packets.py` (ffmpeg, bitexact). Part B cuts fall in the middle of the gaps between passages that are not on the owner's list, so the five listed gaps (181.1, 258.9, 283.8, 389.5, 414.3 s) are inside a cut.

## Part A: the parenthetical, 168.21-187.69 s, heard blind (no script shown)

Script (timing v5 words 428-468): and then it would tend to move toward the poles, relative to the land. Case three. Suppose the whole planet, core, sea and air included, has no spin left. First, the sky. Today one turn against the stars takes 23 hours

| source | what the model wrote it heard |
|---|---|
| mix 3 master | And then it would tend to move toward the poles relative to the land. Case three. Suppose the whole planet, core, sea, and air included, has no spin left. First, the sky. Today, one turn against the stars takes 23 hours |
| narration alone at master level | And then it would tend to move toward the poles relative to the land. Case three. Suppose the whole planet, core, sea, and air included, has no spin left. First, the sky. Today, one turn against the stars takes 23 hours |
| mix 2 master | And then it would tend to move toward the poles relative to the land. Case three. Suppose the whole planet, core, sea, and air included, has no spin left. First, the sky. Today, one turn against the stars takes 23 hours |
| CONTROL: mix 3 with 176.80-179.47 s silenced | And then it would tend to move toward the poles relative to the land. Case three: Suppose the whole planet has no spin left. First, the sky. Today one turn against the stars takes twenty-three hours |

Against the script: all three real clips contain "core, sea and air included" (the commas differ in punctuation only; the model writes "23 hours" for the cut-off "23 hours" and adds no word). The model's transcripts differ from the script in no word. The control dropped the phrase (and wrote nothing in its place), so a model that merely repeats the script would have been caught; it was not. The model heard the phrase on the mix 3 master, on the narration alone and on mix 2.

Second question (mix 3 clip, about 8.5-11.5 s): answer yes: "Words heard: core, sea, and air included. None were unclear." The same question on the control answered no (clause not there).

## Part B: the whole master as a mix, six consecutive cuts

Times below are seconds of the whole film (recording time plus the cut's start). Findings: none in any cut; the model gave a yes on all four questions in every cut (m1 words against the script, m2 intelligibility over music and effects, m3 audible defects, m4 natural rise and fall of the bed at pauses).

| cut | film seconds | m1 words | m2 intelligibility | m3 defects | m4 bed at pauses | listed gaps inside (film s) |
|---|---|---|---|---|---|---|
| s1 | 0.0-32.64 | yes | yes | yes | yes | none |
| s2 | 32.64-115.5 | yes | yes | yes | yes | none |
| s3 | 115.5-172.82 | yes | yes | yes | yes | none |
| s4 | 172.82-337.87 | yes | yes | yes | yes | 181.1, 258.9, 283.8 |
| s5 | 337.87-440.4 | yes | yes | yes | yes | 389.5, 414.3 |
| s6 | 440.4-535.583333 | yes | yes | yes | yes | none |

The model's notes in cut s4 and s5 about the pauses are generic ("transition naturally"); only s4 repeats the three listed times. No time-stamped observation was returned anywhere.

## UNINSPECTED

- the whole master was sent in six consecutive cuts (0-535.58 s, no gap left out), but the joins at the cut points 32.64, 115.5, 172.82, 337.87 and 440.4 s were not heard in one piece
- part A inspected only 168.21-187.69 s on three renders; the other passages were not re-heard word-by-word on the narration alone or on mix 2
- emotional delivery, pace and expression (not validated, not asked)
- loudness evenness across the film, stereo image, low-frequency content on real playback systems, and the mp3 (192 kb/s) coding of what was sent: the model heard a lossy copy, not the 24-bit master
- the model's answers in part B are short (one note per question, no findings), so per-moment detail is absent
- the model's answer about the bed's lift and fall is a one-line yes per cut; it is not a measurement of the bed at 181.1, 258.9, 283.8, 389.5 and 414.3 s (the maker's meters carry that)

## What this does and does not show

A third, independent hearing (the validated audio review model, which passed its planted-defect control in this round) transcribed the 19.5 s span blind on the mix 3 master and wrote every word of "core, sea and air included", as it did on the narration alone and on mix 2; it also found the phrase fully intelligible over the bed. The master therefore has no word-level loss at that phrase that this hearing can detect, which points away from a real dropout and toward the other recogniser's own failure on the mixed signal. Over the whole master in six cuts it reported no differing word, no word hard to understand, no click, dropout, clipping, pumping, hum or abrupt start or end, and natural bed movement at the pauses. It does not show: that the mix is accepted (transcript agreement is not acceptance of a mix); anything about emotional delivery, pace or expression, which the model is not validated for and was not asked; the quality of the bed's lift and fall as a measurement; behaviour on real playback devices; or the joins at the cut points. The model heard a lossy copy and its part B answers are terse, with no timestamps; a yes from an uncontrolled check (m2 to m4 here have no planted-defect control) is a note, not a validated finding. A person's listen is still owed. It is not legal clearance and does not override any release gate.
