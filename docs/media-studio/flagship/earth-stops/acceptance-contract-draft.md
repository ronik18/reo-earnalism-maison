# Acceptance contract (DRAFT - NOT FROZEN): What Would Happen If Earth Stopped Rotating?

Proposed by the research pass for principal review. Nothing here is accepted. Thresholds in square brackets are proposals to be confirmed or changed before freezing. The framework weights from MASTER_MANDATE.md U-section (visual 20, story 15, motion 15, factual 15, sound 15, clarity 10, originality 5, platform 5) are not restated here; this contract sets the pass/fail gates under them.

## Principal decision, 16 December 2026: what counts as a supported sentence (replaces the wording of A1 and A3; still DRAFT, not frozen)

A factual sentence of the narration may be recorded only if it falls in one of these classes, and its tag says which:

| class | what it is | what the register must hold |
|---|---|---|
| S, sourced | A statement an institutional or primary page makes | The row is `opened`, with the page's own words quoted. Two independent sources where the film leans on it; one is enough for a reference constant from NASA, NIST or NOAA |
| D, derived | Arithmetic or geometry from class-S constants using a named law | The constants' rows, the law by name, and the arithmetic written out and rerun by script |
| P, principle | A qualitative consequence of a textbook principle (inertia, co-rotation, conservation of angular momentum, the Coriolis effect) | An `opened` page that states the principle itself, and one sentence in the register showing the step from principle to claim. The narration may not add a magnitude that class D has not computed |
| M, a named model | One party's model or demonstration (for example the Esri ocean map) | The source `opened`, and the narration names it as one model and says what it leaves out |
| X, unsupported | Anything else, including a popular estimate with no derivation | Not spoken and not shown |

A sentence that cannot be placed in S, D, P or M is cut or reworded; it is never kept with a warning tag. Class-M material whose source has not been opened (Esri refuses requests from here) stays out until the source is read.

## A. Factual and source gates (blocking)

| id | criterion | check |
|---|---|---|
| A1 | Every factual sentence of the final narration carries a claim id and maps to a `sources.md` row with `read = opened` by a reviewer who read the source text. | script-to-register diff; reviewer lists any sentence with a `search-excerpt` or `not found` row; zero allowed at freeze of the recorded script. |
| A2 | Every number spoken or shown appears in `sources.md` with unit and scenario. | number audit by script (regex on narration and on-screen text) against the register. |
| A3 | Each claim the script leans on has two independent sources, or a recorded exception approved by the principal. Esri and Gizmodo count as one lineage. | register review. |
| A4 | Sudden stop, gradual slowdown and already-stopped are each labelled on screen and in speech, and no sentence mixes them. | reviewer reads the script against `sources.md` scenario column. |
| A5 | Disputed claims (magnetic field, climate of a stopped Earth, Esri map) are voiced as uncertain; no sentence states them as settled. | list of F-14, F-17, F-19, F-20 sentences; each must contain an uncertainty marker. |
| A6 | No claim in the "could NOT support" list appears. | grep of narration and captions against that list. |
| A7 | An independent factual review (a second model or a human, not the author) finds no unsupported claim. | review record in the title's folder. |

## B. Visual accuracy gates (blocking)

| id | criterion | check |
|---|---|---|
| B1 | Globe shots: oblateness from WGS 84 flattening (F-09) unless exaggeration is labelled with its factor; rotation direction west-to-east; axis tilt only as sourced. | render parameters recorded; measure equatorial/polar ratio from a rendered frame. |
| B2 | No shot shows a final arrangement of land and sea for a stopped Earth as a map (the only published map, Esri's, has not been read at source, and we have not computed one). The water-moves-poleward idea is shown only as a cross-section labelled "schematic, not to scale", with the 21 km radius difference from the register. Any real-Earth map uses a named dataset whose licence is recorded. | reviewer checks every globe and map shot against this rule; caption present; dataset and licence in the rights record. |
| B3 | Chart shots: axes labelled with units; values equal those in `sources.md`; y-axes not truncated deceptively. | check chart source data file against register. |
| B4 | Direction continuity: after the stop, air and water move east relative to the ground in every shot. | frame-by-frame review of shots 06, 08. |
| B5 | No generative shot contains legible text, flags, landmarks, or identifiable people. | frame sampling every 1 s plus OCR pass. |
| B6 | Generative shots carry no number or measured quantity. | manifest check. |

## C. Sound and narration

| id | criterion | check |
|---|---|---|
| C1 | Narration intelligibility: speech-to-text of the master matches the script at word error rate no more than [3%]. | transcribe master, diff to script. |
| C2 | Loudness: integrated [-14 LUFS +/- 1], true peak no higher than [-1 dBTP] (YouTube target), narration-only passages no lower than [-18 LUFS short-term]. | ffmpeg ebur128 on the master. |
| C3 | Music and effects stay at least [12 LU] below narration while speech is present. | stem measurement. |
| C4 | Pronunciation of units and names (Fraczek, exajoules, Coriolis) is correct. | reviewer listen-through. |

## D. Pacing and craft

| id | criterion | check |
|---|---|---|
| D1 | No static hold longer than [6 s]; some change (motion, cut, camera, text) every [6 s]. | frame-difference script on the master; flags any run below a motion threshold. |
| D2 | Hook states the question and a concrete stake within [15 s]. | timestamp check. |
| D3 | Runtime between [8:00 and 10:00]. | duration metadata. |
| D4 | Lane mix within [+/-5 percentage points] of 55/25/20 or a recorded reason. | manifest totals vs rendered timeline. |
| D5 | Temporal coherence: no flicker, morphing or identity drift in generative shots beyond a recorded tolerance. | independent multimodal review at timestamp level. |

## E. Rights and disclosure

| id | criterion | check |
|---|---|---|
| E1 | Every asset (footage, data, fonts, music, sound effects, voice) has a rights record: source, licence, URL or generator, date. | rights ledger complete; zero rows blank. |
| E2 | Datasets used (topography, bathymetry, textures) carry licences permitting commercial use with the stated attribution. | ledger check. |
| E3 | The narrator voice is a synthetic voice; the YouTube altered-or-synthetic-content disclosure decision is made and logged (proposal: disclose Yes if realistic generated footage of real-looking events or places remains in the final cut, i.e. shots 02, 05, 06, 08, 12, 14, 17, 21, 22, or if the synthetic voice is deemed realistic; the principal and owner decide against current YouTube policy, which was not checked here). | decision recorded in `decisions.jsonl` with the policy text read. |
| E4 | Publication stays with the owner or a standing authorisation; active regions IN, US, GB, SG, PH, TH; adults only. | publication gate, not part of production sign-off. |

## F. Platform and packaging

| id | criterion | check |
|---|---|---|
| F1 | Captions: a human-reviewed English SRT/VTT, timing within [200 ms], matching narration. | caption diff and spot check. |
| F2 | Title and thumbnail are truthful: title does not promise a prediction the film does not make; thumbnail shows only content that is in the film. | principal review; thumbnail may not imply an instant event as fact for the gradual case. |
| F3 | Description lists sources (from `sources.md` rows with `opened`) and states which parts are illustrative. | text check. |
| F4 | Master is 1080p [or higher], 16:9, H.264/AAC, faststart. | ffprobe. |

## G. Review and baseline

- The first complete render is kept immutable as the baseline. Independent adversarial multimodal review produces a timestamp-level defect list; corrections are revalidated.
- Classify the comparison to references as BELOW / COMPARABLE TO / EXCEEDS / INSUFFICIENT EVIDENCE. No superiority claim without inspection evidence.

DRAFT - NOT FROZEN.

## Open items before this contract can be frozen (principal, 16 December 2026, script v3)

1. "The rock keeps pace with a slow fade" rests on one Wikipedia passage (F-10.3). An institutional or primary source must be read at first hand, or the sentence is cut.
2. "The Moon's tides would spin Earth back up" rests on one Wikipedia passage (P-07); NASA's Phobos page (F-22.5) supports only the inward spiral. Same rule.
3. The independent re-review of script v3 (`review-v3.md`) must end without a high finding.
4. The Esri page behind the end-state map was never opened; no such map is shown (gate B2).
5. The owner has not yet said where the visual references are.
