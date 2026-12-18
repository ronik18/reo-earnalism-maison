# Gemini audio review, SG source units 004-005 (advisory), review_id sg-source-units004-005-audio-20261218-v1

Filed by WS-B1 (PR 136, comment 7839842540); run by the integration owner through `eav gemini-review` and the shared ledger. Written 2026-12-18T12:14:52Z.

- Packet identity `e56112d028d75599c7867aadf602b9874f5739337d0884549f534da3a73fc9ff`: matches the identity the tool computes.
- Candidate f01s010.mp3 sha256 `9eeb4785ee7e95aa25c5048d5ff1a06de0881a6dd48179bdbea49fdc85458220`; recorded-script sha256 `c002470d49cc334bc61499d5084c85547c3b9dea35a27e58ba0fa06f7c8bc2aa`; unit-timing sha256 `345e0a46314eeeb2a87304dea320f4ecc508f986eb2e24a99e324d69e8d7754f`. All three verified before the run.
- Model gemini-3.8-flash (reported version 3.0), standard profile, thinking medium, purpose work, no tools, no grounding, one request, no retry. Rubric: the packet's own four-item checklist (no separate rubric version in the packet).
- Cost counted for this review: US$0.026370 (ledger key `gr.sg-source-units004-005-audio-20261218-v1#1`; worst-case reservation US$0.817152, settled at reported usage). No cache hit existed. Result sha256 `22eed119c840964296de0a3fd1ff3f077c10e4f55cadf6f5d83cbdd15e6da810`.
- `gemini-review check`: holds (self-hash, response, re-derived request and records, files and ledger agree).

## What the model said it heard

| item | answer | note and locator |
|---|---|---|
| complete-source | no | The window end at 56.455 s truncates the end of unit 005, "and kissed him", spoken to about 57.8 s (finding, high, 56.455-57.800 s). The model also says the whole recording contains all script words without textual alteration. |
| delivery | yes | Pronunciation, intelligibility, gentle warm tone and pacing appropriate, no audible vocal or recording defect (finding, info, 32.000-57.800 s). |
| boundary | no | The 40.490 s mark falls inside the spoken phrase "up into the tree", which ends about 41.3 s; the natural pause is about 41.3-42.2 s (finding, high, 40.490 s). |
| coverage | yes | Both target units and adjoining context audible and inspected; picture alignment, video and legal clearance out of scope (finding, info, 31.665-58.000 s). |

Two high findings (the window end and the 40.490 s boundary) are the model's reading and are not confirmed by a deterministic alignment; WS-B1 should re-measure both against the sample-exact timing.

## What the model says it did not inspect

Video, picture alignment, visual action fit, renders, release rights and legal clearance. It heard 31.665-58.000 s only (audio, with adjoining context); it gave no word-level timestamps beyond the locators above, and sample-exact splice safety is not certified.

## Notes

- result.json records the scratch packet path (`.../scratchpad/sg-audio-review/packet.json`) as the tool wrote it; it is hash-bound and left unedited. packet.json beside it is the packet as filed. The audio, script text and timing file are private and are not in the repository (hashes only).
- Ledger and identities files were appended by the tool and are uncommitted.

## Limits

Advisory only. Audio-only review of 31.665–56.455 s of one take. Not an acceptance of the scene, the film, the narration as a whole, rights or release. No person has listened. Emotional delivery is outside what this reviewer has been validated to judge.
