# Earth, version 7: publication readiness (25 December 2026, before the release build)

**Not ready to publish.** The text package is prepared; the release gate is HOLD and the owner's hold stands.

| Requirement | State | Why / what closes it |
|---|---|---|
| Title, description, source list, lecture-notes reference | DONE | `description-youtube-v11.md`; `check_package_v10.py` passes (text checks, not a review) |
| All end-card credits word for word in the description (section DC) | DONE | same file; checked against contract v17 es15 and the shot 65 card lines |
| Tags, category, language | DONE | `upload-sheet-v4.md`, `metadata/youtube-film.json` |
| Not made for kids; synthetic content "Yes" | DONE | recorded; both are set by hand at upload |
| Caption files (SRT, VTT) | DONE | `check_captions_v76.py` passes its machine rules on the same cues |
| Caption words checked against the final sound (R-F1) | BLOCKED | no Gemini word check of this master is recorded |
| Master file name and sha256 | PENDING MASTER | `repin_final.py sha` |
| Chapter times against the master | PENDING MASTER | `repin_final.py chapters` |
| Thumbnail and poster | PENDING MASTER | `repin_final.py thumbnail`; the v14 design remade cleanly from the first-pass v22 file, so look again on the final one |
| Title and thumbnail truthfulness review (R-F2) | PENDING MASTER | an independent reviewer has not seen the v7 thumbnail |
| Format: 1920x1080, H.264/AAC, faststart (R-F4) | PENDING MASTER | read from the built file |
| Whole-film review and score (X-C5, X-C7), publish verdict | BLOCKED | no version 7 score or verdict; the two Gemini requests of section DA are not recorded as used here |
| Release gate: rights rows (assets, voice, music, sound) | BLOCKED | HOLD on many rows: rows still say HOLD or unverified, or carry open lists |
| Release gate: script facts, originality, ownership | BLOCKED | the review records' wording is refused as qualified or not bound |
| Release gate: regions, disclosure and attribution | BLOCKED | open legal-release item on agency identification; `rights/disclosure.json` carries draft notes and earlier-version text |
| Release gate: film version and publication contract | BLOCKED | version 7 is not registered; `rights/publication-contract.json` is bound to version 5 |
| Narration verification record | BLOCKED | the gate's file is for script v7.5 with no hearing recorded; the v7.7 machine record (12 of 12 passages clean) is in another format |
| YouTube Private upload and Checks (section CV) | BLOCKED | no upload made; it needs the built file and someone allowed to upload |
| Owner releases the hold (section CX, "Hold Earth") | BLOCKED | no release of the hold is recorded |

Gate reading: `releasegate.decide(..., write=False)` on 25 December against the first-pass `private-master-v22.mp4`
(left over, not the release file): HOLD, all 11 gates, all six regions held. Run it again on the release file.

Outside this folder, for its writer: `rights/disclosure.json` (end-card list still shows the removed estimated-cloud line;
picture statement names version 15), `rights/publication-contract.json` (version 5), and
`master-v22/inputs/build-inputs.json` (pins description v10; the text to upload is v11).
