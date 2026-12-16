# Thakurda film-01, Version 1: root causes

Version 1 is the master delivered on 14 Dec 2026 (sha256 `8df59ffc…`, 28 min 28 s). Against contract v1 it is
**REJECTED** (`report-v1.md`). This note says why each class of defect happened in the pipeline, and what has to change
before a Version 2 is worth making. The defect rows are in `defects.jsonl`; the reviewers' rows are in `reviews/v1/`.

What the evidence is and is not: three AI reviewers who took no part in making the film looked at sampled frames
(one frame every 4 to 8 s, plus 48 s of motion). Nobody listened to the film and nobody watched it play through. The
measurements in `evidence/` are from the file itself. No human has reviewed Version 1 under this contract.

## Counts

137 defects recorded, 136 open (D-015 is folded into D-137). 23 critical, 73 high. Every one of the 28 scenes has a
critical or high defect.

| Root cause | Defects | Critical | What it is |
| --- | --- | --- | --- |
| Prompt construction | 39 | 0 | Objects from the wrong time (electric lamps, sockets, a flat screen, a radiator) and stray lettering |
| Canonical references | 28 | 14 | The principals are different people from shot to shot; six drawing styles |
| Quality gate | 22 | 4 | Broken hands, faces and figures that the stills gate and the film score let through |
| Not determined | 24 | 3 | Viewer-level rows that span several causes (identity, a headless figure, picture against words) |
| Script and storyboard | 9 | 1 | Continuity inside a scene: clothes, weather indoors, who is in the room |
| Creative decision | 6 | 0 | The opening is a greeting, not a hook; scene breaks are all the same length; four slow stretches |
| Assembly | 5 | 0 | Logo and captions over faces; the end card's caption style |
| Generation algorithm | 2 | 1 | Hands and a face deform inside two animated takes |
| Source interpretation | 1 | 0 | Three words of the 1895 printing that a viewer hears as wrong (D-137) |
| Sound (two of the rows above) | 2 | 0 | Speech sits 9.2 dB above the gaps, against 10 dB required |

## Why each class happened

**1. No fixed reference for any person (canonical references).** Every shot of Kailas Babu, the narrator and Kusum was
drawn from a written description. Nothing held their faces from one shot to the next. The reference-sheet pipeline
that fixes this was started for this title and never finished: of 195 reviewed sheet candidates none was ever marked
clean, so nothing was frozen and no shot was ever made from a frozen sheet. The audit found the reason is in the
tooling, not only in the pictures: the check line asks for a hands and faces verdict that was never written for
sheets, so a sheet could not become clean however good it was. This is the largest cause and it is systemic.

**2. Briefs that do not exclude the wrong period (prompt construction).** The shot briefs name the room and the mood
but not what must be absent. The stills gate looks for eight modern objects; sockets, switches, bulbs, radiators,
telephones and screens are not on its list. All 39 rows are systemic.

**3. A pass that was not an acceptance (quality gate).** The film scored 94.5 and passed its checks six times with
these defects in it. The stills gate did not catch these hands and faces (why, shot by shot, is not determined); the
film score samples frames and does not look for a principal who changes. A passing score was read as "ready".

**4. Motion made things worse where it was used (generation algorithm).** Two of the animated takes deform hands
and a face. The film spent US$70.85 on 23 animated shots out of 405.

**5. Three words a viewer hears as wrong (source interpretation, D-137).** A reviewer suspected three caption words
(5:30, 22:18, 27:22; the third reverses the meaning of the old man's line). On the owner's instruction the edition was
compared with its real source before anything was changed: it equals the validated Bengali Wikisource transcription
of the 1895 book letter for letter (0 differences in 14,841 letters; `evidence/source-comparison-20261216.json`). So
these are readings of that printing, not errors in this edition, and the manuscript stays as it is. The owner's two
approved spoken corrections of 12 Dec are the same kind of case. What the pipeline lacked is the comparison itself:
until today no step set the edition beside its source, so nobody could tell a faithful reading from a slip. Not done:
the scan images were not viewed and no later edition was compared (those hosts are not reachable from this session).

**6. Decisions nobody tested on a viewer (creative decision, storyboard, assembly).** The first 24 s are a title card
and a welcome; the lead is not clear until 1:47 and the narrator's motive until 3:34. These were choices, not faults
of a tool.

## What a Version 2 needs

Selective shot fixes will not reach the contract: the identity and period defects are in every scene. A Version 2
needs, in this order:

1. The owner's decision on D-137: keep the 1895 readings, or speak a later edition's words at the three places
   after that edition has been compared (the narration of those lines would be re-recorded).
2. Frozen reference sheets for the three principals and the main rooms. This needs a GPU session (Colab has had no
   card free since 15 Dec) and the owner's decision on how clean a sheet must be to freeze.
3. Shots made again from the frozen sheets, with period exclusions in every brief.
4. A full play-through with sound by a human before any verdict.

The contract's budget for corrections is 3 iterations, 60 Colab units, no Modal spend. Remaking every shot does not
fit 60 units on this title's past costs (103.73 units and US$148.83 so far), so a Version 2 inside this contract is
not possible without a budget decision by the owner. The thresholds are not lowered.

## What changed in the skill because of this

- The acceptance protocol itself (PROVE): a film score no longer stands in for acceptance.
- The exact-text check with approved deviations, and its negative test.
- A local hands and faces gate for reference sheets, so a sheet can be judged at all (advisory until its error rate
  is known).
- Sheet brief lint and the yield report (advice only).
- Fail-closed fixes in pick, the check line and freeze.

Still open in the skill: period exclusions in briefs and gate labels (experiment), a second-source comparison of the
edition as a command (done by hand today, not built), identity checking across shots in the film score (not built).
