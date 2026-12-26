# Full-master FV-1 review brief: "What Would Happen If Earth Stopped Rotating?", version 7

Prepared before the master exists (owner section AO, item 4: "Final independent FV-1 reviewer preparation"). It is a
brief for the reviewer, not a review. The reviewer is someone who did not assemble the master and made none of its
clips, its mix or its captions. The assembler does not write, edit or soften the verdict.

## 1. What is reviewed

One file: the private master named by its sha256 in the assembler's hand-off, with its sidecar, its caption file and
its chapter list. The reviewer first checks the bytes it holds against that hash, the duration and the frame count; a
file that does not match is not reviewed. A rehearsal file is not a master and is not reviewed under this brief.

The verdict binds to that exact hash. Any re-assembly is a new file and needs its own retest.

## 2. Order of work

**Phase 1, first view, before anything else is opened.** The whole film once, in real time, with sound and captions,
at the size of a phone held upright in the hand and then at full size. No script, no direction note, no earlier review,
no maker's notes. Written down straight after: what the film promised, what it delivered, where attention dropped,
where something was not understood, where something looked or sounded wrong, each with its timecode. This record is
filed unedited as the first part of the review.

**Phase 2, against the frozen contract.** `production/audiovisual/earth-stops/prove/contract-v5.json` (frozen; its
hash is in the title's decisions). Scene by scene and row by row, with the timecode of each finding.

**Phase 3, findings history.** Every finding of the earlier reviews named in section 6 is given exactly one status on
this master: FIXED, OPEN, REGRESSED or UNTESTED. UNTESTED needs its reason.

## 3. What must be judged, and on what evidence

| area | judged on | not acceptable as evidence |
|---|---|---|
| picture: clarity, light, materials, labels, legibility at phone size | decoded frames of the master at native size, and at phone size | a still of a clip before assembly; a metric alone |
| motion, camera, continuity | the master played in real time; frame-by-frame where a fault is suspected | a still; a frame sample |
| every cut and transition | real time, with sound, including the 05 to 09 run and every cut into and out of a revised clip | the clips judged separately |
| narration: intelligibility, pronunciation, pacing, the two corrected sentences, the four pauses, the ending | listening to the master's own sound | a transcript; a loudness meter |
| music and effects: balance under the voice, entries and exits, the tick at the 1.3 figure, anything that masks a word | listening | a meter |
| captions: words, numbers, timing against the voice, reading speed, position, no overlap with on-screen labels | the master with captions shown, and the caption file | the caption file alone |
| chapters | the chapter list against the picture | the timing plan alone |
| science as shown and said | the frozen contract's rows and the evidence ledger; what is on screen at the moment each claim is spoken | a model's opinion |
| truthful representation | the NASA photograph of shot 24 named as a photograph of today's rotating Earth; the composite of shot 34 named as a composite with its date; nothing real presented as the stopped Earth; nothing generated presented as NASA's | |
| synchronisation | each on-screen cue against its spoken word | the cue list alone |

Where the reviewer cannot hear, cannot play in real time, or cannot see at the stated size, the affected rows are
**INSUFFICIENT EVIDENCE**, never passed, and the review says which modality was missing. A model that hears through a
review service says so, names the service, the model and the request record, and its listening is advisory: it is not
a person's listen.

## 4. Scoring and verdict

The contract's own scorecard, unchanged: six dimensions (source accuracy 25, visual fidelity 20, motion and continuity
20, storytelling and learning 15, voice, music and captions 10, platform composition 10); the film needs 90 of 100
overall and at least 80 per cent in every dimension, no open high defect, every hard gate passed, no regression, exact
provenance. A dimension that could not be judged scores nothing and is named.

Each finding: id, timecode, what is seen or heard, the contract row or rejection criterion it touches, severity (high,
medium, low), and the smallest correction that would cure it. Praise is recorded where it is earned, briefly.

The verdict is one of:

- **NOT READY**: one or more open high findings, a failed hard gate, a regression, or a score under the bar.
- **READY_FOR_INDEPENDENT_REVIEW**: nothing above is open on this hash. This is an intermediate state. It is not
  acceptance of the film, not a rights clearance and not permission to publish. A person's viewing and listening, the
  native-language and rights controls where they apply, the release gate on this exact hash and the owner's release
  decision all remain.

The reviewer does not grant acceptance, does not waive a contract row, and does not lower a threshold.

## 5. Corrections and retest

Verified defects go back to the makers as timestamped findings. A correction is a new clip, mix or caption file by
hash and a new master by hash. The retest is by the same reviewer or another who did not make the correction; it
re-judges the corrected spans, the cuts either side of them, and anything the correction could have disturbed, and
re-states every earlier finding's status. A finding that fails twice the same way is not sent round a third time: its
cause is diagnosed and the approach changed.

## 6. Earlier reviews whose findings must be carried

- `docs/media-studio/direction/earth/first-viewer-review-20261222.md`
- `docs/media-studio/direction/earth/v6-independent-review-20261222.md`
- `docs/media-studio/direction/earth/revisions-independent-review-20261222.md`
- `docs/media-studio/render/evidence/clip-review-shot07-r1-20261222.md` (the cloud's own shot 07; applies only if
  that lineage is in the master)
- the independent acceptance of shots 05 to 09 written on receipt of the selected shot 07
- `production/audiovisual/earth-stops/master-v7/records/` (the master check, the mix record, the caption and chapter
  check, the stems' provenance record): read in phase 2, after the first view

## 7. Known open items the reviewer is told about only after phase 1

So that the first view is not led. They are handed over at the start of phase 2: the state of the mix's listening, the
shot 60 timing rule and where its tick sits, the caption reading-speed list, the independent script reads owed under
rows R-A3, R-A5 and R-A7, and the rights rows on hold.

## 8. The record

One file under `docs/media-studio/direction/earth/`, named for the master's first twelve hash characters, with no
machine paths, no personal names beyond published credit lines, and no account figures. Private notes are not filed.
