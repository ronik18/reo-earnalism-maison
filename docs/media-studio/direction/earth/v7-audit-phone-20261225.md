# Earth flagship: phone readability audit (25 December 2026)

Candidate: `production/audiovisual/earth-stops/master-v22/media/private-master-v22.mp4` (13,323 frames). Auditor made no part of it.

## Method and limits

- Frames at 1 fps (555) viewed as sheets at 390x219; nine dense frames also at 480x270.
- Cap height measured on full-size frames, about ±2 px. Threshold: 30 px at 1920 (about 6 px at 390).
- Seconds marked (f) were tracked frame by frame (time fully legible). Seconds marked (s) come from the 1 fps sheets, about ±1 s.
- Need = words / 3 + 1 s. Word counts are by hand, about ±2 where labels are stacked.
- Nothing was heard or watched in real time.

## What the measures say

- **Size mostly passes, with little margin.** Body labels, notes, source lines and captions are about 32 to 39 px (6.5 to 7.9 px at 390, 8 to 10 px at 480). Only three strings are under 30 px.
- **The main faults are reading time and stacked blocks.**
- **Contrast passes** except as listed (L3, L13). No watermark over text was seen.

Counts: **7 high, 12 medium, 14 low.**

## Findings, by severity

Clip folders are under `production/audiovisual/earth-stops/media/`; scripts under `production/audiovisual/earth-stops/`.

| id | time | shot | text | cap px | seconds | problem | severity | smallest fix (source) |
|---|---|---|---|---|---|---|---|---|
| H1 | 8:49 | 65 + end hold | Credits card: 83 words plus "Earnalism", 12 lines | 37 (header 52) | 8.8 (f), 8:49.3 to 8:58.1 | Needs about 29 s; runs at about 9 words/s. One solid block, 10.6 px line pitch at 390. Contrast is good (16:1) | high | Two pages inside the same frames, about 4.4 s each, left-aligned groups with space between, cap 44 px or more, every line word for word. Page A: maps, night lights, Moon maps, views rendered. Page B: ISS photograph, 2012 composite, narration and endorsement line. This cuts density, not the reading rate: 3 words/s cannot be met without changing the total length, so record that limit and carry all credits in the description too. `diagram-master-v21c/shot-65` (`master-v21c/scripts/rev_v21c_65.py`); rebuild the end-sequence hold, which takes a frame of this shot |
| H2 | 1:39 | 13 | "Not modelled: what friction and coastlines would then do to the moving air and sea" | about 33 | 1.7 whole, 3.1 any (f) | 16 words need 6.3 s; the typed reveal leaves 1.7 s for the whole line | high | Show the whole sentence by about 1:39.5 and hold. `composite-master-v17/shot-13` (`master-v15/composite/specs/v17/shot-13.json`; `rev_v17_fix.py`, `panel_grow_s`) |
| H3 | 1:35.7 | 12 | "zoomed: 0 to 0.5 per cent / weight rises about a third of a per cent" | 34 to 45 | 1.75 (f) | 15 words need 6 s | high | Bring the zoom panel and both lines in at about 1:33 and hold to the cut. `diagram-master-v20a/shot-12` (`master-v15/composite/rev_v17_diagrams.py` and the v20a lane) |
| H4 | 3:28.5 | 24 | ISS caption (15 words) plus inset "schematic: a stopped Earth / sets in the east / a year" | caption 34, inset about 32 | 3.7 (f) | 25 words need 9 s; two caption lines nearly touch | high | Caption stays word for word (R-E7), shot length fixed. Cut the inset header to "schematic" (3 words fewer) and open the leading. Rate stays over 3 words/s; record it. `composite-master-v14/shot-24` (`master-v14/composite/specs/shot-24.json`) |
| H5 | 3:38 | 26, 27 | "schematic", "rises in the western half of the horizon", "about half the year", "at some longitudes, depends on how Earth stopped", composite note, lights note, "night side lightened" | about 36 | 6.3 (f); "night side lightened" 1.7 | About 38 words need 14 s; seven blocks at once on the left half | high | Stage it: the two provenance notes first and alone, then the inset with one rule at a time; drop "about half the year" if no contract row asks for it (check first). `composite-master-v19/shot-26`, `shot-27` (`master-v19/composite/rev_v19.py`) |
| H6 | 3:49.6 | 29 | "Not modelled: how hot and how cold that world would get" plus two provenance notes | about 39 | 1.6 whole (f) | 12 words need 5 s, with 14 more beside them | high | Show the full panel from the shot's first frames. `composite-master-v19/shot-29` (`master-v15/composite/specs/v17/shot-29.json`) |
| H7 | 4:29.4 | 34 | Composite caption (4 lines), "textbook picture: assumes today's heating", "a day that lasts a year: not that picture" | about 33 | 6.5 (f); last block 2.1 | 26 words need 9.7 s; three tight blocks in one corner, line pitch 9 px at 390 | high | Bring the last block in at about 4:31; open the leading; put the caption lower left, apart from the box, still clear of the disc. Words unchanged (R-E8). `diagram-master-v21b/shot-34` (`master-v21b/shot34.py`, `master-v15/composite/rev_v16_34.py`) |
| M1 | whole film | many | Notes and source lines: "rendered from satellite data…", "schematic, not to scale", "drawings, not photographs…", Moon credit, "not at a standstill" | 30 to 36 | n/a | Passes the 6 px rule by 0 to 1.3 px; reads as fine print on a phone | medium | Where the space is empty, raise the note size to 40 px or more (8 px at 390), starting with "sizes not to scale" (about 30, shot 41), "not at a standstill" (31) and "braking ends when…" (32). The shared label size is set in each lane's script |
| M2 | 0:13 | 2 | "air and sea: still moving east (arrows: schematic)" | 34 to 36 | 1.7 (f) | 8 words need 3.7 s, while "ground: stopped" and the credit are also up | medium | Start the line with "ground: stopped" (about 0:11.5). `diagram-master-v22a/shot-02` (`master-v22a/shot02.py`) |
| M3 | 0:20.6 | 3 | "Earth held still for the question / gravity: left alone / the Moon: left alone / our orbit: left alone" | 36 | 3.5; last line 1.6 (f) | 15 words need 6 s | medium | Start the list about 2 s earlier or tighten the stagger; keep it to the cut. `composite-master-v19/shot-03` (`master-v19/composite/rev_v19.py`) |
| M4 | 3:25.4 | 23 | "view from a point 400 km above 5° N, held still / today's clouds, for place only" | about 36 | 3.1 (f) | 17 words need 6.7 s (shown again at 7:51) | medium | No time can be added; shorten only if no contract row fixes the words ("today's clouds, for place only" is fixed for shot 56). Otherwise accept and record. `diagram-master-v21b/shot-23` (`master-v21b/shot23.py`) |
| M5 | 7:54.6 | 56 | "at some longitudes, depends on how Earth stopped / rises in the western half of the horizon" | about 34 | 2.8 (f) | 16 words need 6.3 s, on top of the 17-word view caption | medium | Bring the inset and both lines in at the shot's start (7:51). `composite-master-v19/shot-56` (`rev_v19.py`) |
| M6 | 3:22 | 22 | "a little less than one degree a day", "eastward", "against the fixed stars" plus five earlier labels | 37 to 43 | 2.1 to 2.9 (f/s) | About 35 words on screen; the last 5 need 2.7 s | medium | Fade "sped up, not to scale" and the orbit box's text before the last labels; bring "eastward" in 1 s earlier. `diagram-master-v20a/shot-22` |
| M7 | 1:19 | 10 | Speed bars, "fastest wind speed listed…", "Earth Fact Sheet…", "more than 4x", "A starting speed, not a forecast" | 36 to 47 | about 6 (s) | About 35 words need 12.7 s | medium | Bring the wind bar and both its notes in about 1.5 s earlier; fade "more than 4x" before the amber line if no contract row holds it (check first). `diagram-master-v20a/shot-10` |
| M8 | 8:05.5 | 60 | Axis title, "zoomed: only the excess…", source line, "2020 to 2025 slightly shorter" | 34 to 36 | 12.8; last group 2.1 (f) | About 42 words need 15 s; last group needs 3 s | medium | Bring "2020 to 2025" in about 1.5 s earlier; the source line stays as it is (es14). `diagram-master-v22b/shot-60` (`master-v22b/rev_v22b.py`) |
| M9 | 4:42.6 | 35 | "change the rotation and the pattern changes" | about 40 | 2.0 (f) | 7 words need 3.3 s | medium | Fade it in about 1.5 s earlier. `diagram-master-v22b/shot-35` (`master-v22b/shot35.py`) |
| M10 | 4:51 | 37 | "Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field" plus labels and credit | 37 | 8 in all; last words 1.1 (f) | About 30 words with labels; the sentence is whole for only 1 s | medium | Let each clause appear slightly ahead of its place in the build, so the whole sentence holds 3 s. `composite-master-v19/shot-37` (`rev_v19.py`) |
| M11 | 7:10.4 | 51 | "of the world's total energy supply at the 2024 rate" | about 41 | 2.75; "at the 2024 rate" 1.6 (f) | 10 words need 4.3 s | medium | Fade both lines in together about 1.5 s earlier. `diagram-master-v22c/shot-51` (`master-v22c/scripts/`) |
| M12 | 7:23 | 53 | "What would happen if Earth stopped rotating?", provenance note, "Earth held still for the question" | about 36 | 3.8; question whole 1.7 (f) | 27 words need 10 s | medium | Show the whole question from the first frame. `composite-master-v19/shot-53` (`rev_v19.py`) |
| L1 | 8:59 | end | "Coming next" | 29 | 5.0 (f) | Just under 30 px; small serif | low | Set it at 36 px or more (end sequence coming-next card, `end_sequence.py`) |
| L2 | 9:05 | end | Logo video's tagline and "A REO ENTERPRISE VENTURE" | 28 and 21 | about 9 (s) | Too small and faint (2.6 to 2.7:1) | low | Approved logo video, used unchanged: leave; no fix without the owner |
| L3 | 0:38, 1:08 | 6, 9 | "east" with arrow | about 40 | about 9 and 7 (s) | 3.4:1 over bright cloud at 0:38; right edge x about 1830 passes title-safe 1824 | low | Move 20 px left, add a soft dark backing. `diagram-master-v22a/shot-06`, `shot-09` (`master-v22a/shots_close.py`, `lib.py`) |
| L4 | 0:03 | 1 | Title, time-lapse note, satellite note, "1,674 km/h" | 33 to 42 | about 5 (f) | About 30 words arrive in the hook | low | Bring the satellite note in at about 0:08; it has time to 0:15. `composite-master-v22a/shot-01` |
| L5 | 2:47, 2:51.7 | 19 | "less to hold it there"; "relative to the land" | 36 | 2.1; 1.7 (f) | Need 2.7 and 2.3 s | low | Start each 0.7 s earlier. `composite-master-v19/shot-19` (`master-v15/composite/specs/v16/shot-19.json`) |
| L6 | 1:29.5 | 11 | "speed of the ground at the equator" | about 36 | 1.9 (f) | 7 words need 3.3 s | low | Start 1.5 s earlier. `diagram-master-v20a/shot-11` |
| L7 | 6:06.4 | 45 | "stopped Earth: about every 13.7 days" | 36 to 38 | 2.2 (f) | Needs 3 s | low | Start 1 s earlier. `composite-master-v19/shot-45` |
| L8 | 7:18 | 52 | "…would have to take that spin away" (typed) | about 40 | 0.7 whole (f) | Whole sentence barely holds | low | Finish typing 1 s sooner. `diagram-master-v22c/shot-52` |
| L9 | 8:01 | 58 | "None of this is a forecast" | over 60 | 1.8 (f) | Needs 3 s; very large and spoken | low | Leave; shot length fixed. Or drop the fade-in. `diagram-master-v10/shot-58` |
| L10 | 8:02.7 | 59 | Satellite note and time-lapse note | 36 | 2.9 (f) | 15 words need 6 s; both seen earlier | low | Leave: es14 asks for both notes. `composite-master-v19/shot-59` |
| L11 | 8:42.5 | 64 | "braking ends when a day matches a lengthened month" | 32 | 1.9 whole, 3.3 any (f) | Needs 4 s | low | Show it from about 8:41.5. `composite-master-v19/shot-64` |
| L12 | 1:06, 4:17.5, 6:40, 7:40 | 8, 32, 49, 54 | "pole 0"; "a sense of scale only"; "hovers over one spot"; "back to the rock" | 32 to 44 | 1.7 to 2.1 (f/s) | Each 0.1 to 1 s short | low | Start each up to 1 s earlier in its shot's script |
| L13 | 8:31 | 63 | Grey "shorter modern record, 1680 to 2020" before it lights | about 42 | about 5 (s) | 4.3:1 while dimmed | low | Raise the dim state to 4.5:1. `diagram-master-v22b/shot-63` |
| L14 | 3:28.5, 4:29.4 | 24, 34 | Both NASA captions' leading | 33 to 34 | n/a | Lines nearly touch at 390 px | low | Line pitch 1.6 x cap height (with H4 and H7) |

## Checked and not a fault

- Chart ticks and the rotated axis title of shot 8, the "spin" gauge labels (x-height about 24, so cap about 32), the inset labels, and the source lines of shots 10, 39 and 60 are all 30 px or more.
- The Deguen and Lasbleis source line (shot 39) holds about 9.5 s; "not at a standstill" holds 3.3 s.
