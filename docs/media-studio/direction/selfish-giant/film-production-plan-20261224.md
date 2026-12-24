# The Selfish Giant: full-film production plan (24 December 2026)

By the Giant creative direction workstream. A plan, not a dispatch, reservation, contract or acceptance. Builds on
`film-direction-v1.md` (scene-by-scene direction) and `lift-proof-job-plan-20261222.md` (the proof's Wan route).

## 0. Can a finished film be made now? No.

| Missing | State on 24 December |
|---|---|
| Accepted shots | **0 of at least 155.** One 17.5 s shot (f01s010-4) exists, as a rough silent 3D blocking proof, not a finished picture |
| Gate before any expansion | independent retest of proof K, then the silent-viewing test by a fresh person: neither has happened (proofs I and J were retested: CONDITIONAL) |
| References | **one frozen** (the boy, `anchor-boy-plain`, candidate c2). None for the Giant, his hands, the palm seat, the linnet or the garden |
| Accepted stills | none. 14 of the 62 historical stills are "conditional reuse", 48 are held |
| Narration | the takes exist (893.04 s of speech plus 14 gaps, 909.84 s); no person's listen, no word alignment; 18 of 88 inner unit boundaries suspect (the narration workstream owns this) |
| Contract, music, sound design, captions, rights and disclosure rows | contract drafts not frozen; no music cue accepted; release records not made |
| Money | zero additional spend stands |

The proof on file is `production/audiovisual/selfish-giant-ref/media/previz-proof-k-20261224/`, awaiting independent retest.

The 11:19 alternate reading and the 15:13 historical presentation have different clocks. This plan uses only the
historical takes' timing and maps nothing from the alternate reading.

## 1. Shot list status, by scene

"Floor" is the least number of shots the 12-second rule allows. "Conditional" stills are candidates still awaiting
review, not accepted pictures.

| Scene | Seconds | Keyframes planned | Floor | Conditional stills | Shots accepted |
|---|---|---|---|---|---|
| 1 | 51.0 | 4 | 9 | 3 (s001-1, -2, -4) | 0 |
| 2 | 31.5 | 3 | 6 | 1 (s002-3) | 0 |
| 3 | 35.4 | 2 | 6 | 0 | 0 |
| 4 | 38.5 | 3 | 7 | 1 (s004-3) | 0 |
| 5 | 101.7 | 6 | 17 | 1 (s005-2) | 0 |
| 6 | 43.8 | 3 | 8 | 1 (s006-3) | 0 |
| 7 | 95.6 | 6 | 16 | 2 (s007-1, -5) | 0 |
| 8 | 90.6 | 6 | 16 | 2 (s008-1, -3) | 0 |
| 9 | 51.7 | 4 | 9 | 0 | 0 |
| 10 | 80.6 | 6 | 14 | 1 (s010-2) | 0 (shot 4 in proof) |
| 11 | 35.4 | 3 | 6 | 1 (s011-3) | 0 |
| 12 | 58.5 | 4 | 10 | 1 (s012-1) | 0 |
| 13 | 50.8 | 3 | 9 | 0 | 0 |
| 14 | 71.8 | 5 | 12 | 0 | 0 |
| 15 | 56.2 | 4 | 10 | 0 | 0 |
| **Film** | **893.0** | **62** | **155** | **14** | **0** |

Sources: take lengths and `plan.json` as read in `film-direction-v1.md`, section 7; the matrix
`recovery/remediation-matrix-20261218.csv` on the narration workstream's branch (`origin/codex/literary-v2-20261217`,
`c7053e58`, read only).

## 2. What can be made at no cost

| Item | Cost | Note |
|---|---|---|
| Shots from accepted stills with a camera move | nil to render | **None today.** At most 14 if the conditional stills pass review, about 9% of the floor |
| Of those, likely pure held or move shots | nil | My reading of the matrix notes, **stills not viewed here**: s001-2 (peach trees), s002-3 (the Giant's point of view), s005-2 (winter interior), s007-5 (empty window), s008-1 (footprints at the entry). The other nine are marked as needing natural walking, gesture or acting |
| 3D blocking previews and geometry guides | nil (local CPU) | a staging and guide tool; not a film picture |
| Hook card, end sequence, small emblem, credits, captions | nil | built by code after shots exist |

A camera move needs a motive (a walk, a look, a point of view). A still cannot show an event: a season turning, a
wall coming down, a bough dipping. No glide is used to give a still life.

## 3. What needs new pictures or GPU animation: estimate

**Assumptions** (from `production/audiovisual/rates.json`, not fresh quotes): an identity-holding edit picture about
185 s and US$0.12 on RunPod (measured 14 December on another title); a native 1280×704 five-second clip about
215 s on an A100, times 1.15, plus about 17 minutes of load and export per job; RunPod ceiling US$2.20 an hour.
The owner's rule R12 allows one native-motion shot a scene.

| Line | Quantity | RunPod estimate | Colab units (title's alternative) |
|---|---|---|---|
| A. Missing references and plates (Giant, two hands, palm seat, plate, linnet; second angles) | 24 to 36 candidates | US$3 to 5 | 9 to 13 |
| B. New shot pictures (first frames included), 2 candidates each | 282 to 310 candidates | US$34 to 37 | 100 to 110 |
| B at 3 candidates each | 423 to 465 | US$51 to 56 | 150 to 170 |
| C. Native motion: up to 15 shots plus the proof's two rows, one take | 16 to 32 clips | US$5 to 8 | 11 to 16 |
| C with a second take | 32 to 64 clips | US$8 to 13 | 16 to 26 |
| **Total, if every picture works as estimated** | | **about US$42 to 74** | **about 120 to 210 units** |

Read it with this: **these are floors, not a forecast of success.** On the 22 December reference sheets 3 of 21
pictures had no open high defect on first independent view (US$1.39 for the job). At anything like that rate line
B is several times larger, and the film route has been assessed as unqualified. The managed-GPU part of the pilot
envelope is US$15, shared by all titles; the title's Colab cap is 60 units with 37.57 used on the last logged count.
Either route needs the owner's authority. Music (the local music route) is small beside these; narration needs no
new take unless a listener rejects one. Review calls are not costed here.

**Recommendation:** do not ask for the whole sum. After the gates, ask for a scene 10 pilot only (about 14
shots: roughly US$4 of pictures at 2 candidates, US$2 to 4 of motion including job loads, plus the references in
line A; about US$9 to 13 in all), measure the accepted yield, then price the rest from that measurement.

## 4. Order of work

**Now, free:**

1. Independent retest of proof K (not the maker).
2. If no high or medium defect: the silent-viewing test (`silent-viewing-test-sheet-20261224.md`) with a fresh
   person. Root first rules on running it with shot 4 alone.
3. Narration workstream: listening note on the takes used (including whether "kissed him" is whole), word
   alignment, proof K conformed to the original narration.

**Only after the retest and the silent test pass, and the owner names a figure:**

4. References for the Giant, hands, palm seat, plate and linnet from the 3D geometry guides with the frozen boy;
   independent review; freeze.
5. The proof shot as a finished picture (guides, first frames, native motion). New independent retest and a new
   silent viewer, because the rough proof says nothing about the finished look. A child is fully clothed in every
   frame.
6. Contract frozen after an independent read; paper edit for every scene on aligned timings.
7. Scene 10 complete with sound, as a private pilot; FV-1 review, corrections, retest.
8. Then, scene by scene, each through the same proof and review: 8 and 9 (same tree, same corner); 13 to 15 (the
   ending); 5 to 7 (the winter, the largest share); 1 to 4; 11 and 12.
9. Assembly by the narration and assembly workstream, bookends and watermark, full-master independent review,
   rights and AI-disclosure records, then the owner's release decision. Publication is separate from all of this.

The rejected lift animation is not carried forward or extended to any other scene. Nothing is animated against a
recogniser's timestamp without a listen and source reconciliation.

**Listener note, 24 December (another workstream's listener, pull-request comment 8020088738, relayed; not checked
by this agent).** In the original narration the proposed last onset 57.791 s is rejected: the final syllable is
audible in the window-relative replay at 25.55 s, and the last sample above about -40 dBFS is at take 57.477 s,
which is not a word-end measurement. That onset is not bound, and the 420 frames of shot 4 are not treated as
covering the embrace.

## 5. Decisions owed

| Who | Decision |
|---|---|
| Root | run the silent test on shot 4 alone; the open points in `film-direction-v1.md`, section 9 |
| Owner | whether to lift zero spend for the scene 10 pilot, and by what figure; whether two native-motion rows are allowed for the lift shot (rule R12) |
| Narration workstream | alignment, listening, clock map, agreement on file ownership for the next proof |
