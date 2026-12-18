# Independent assessment: Thakurda f01s008 shot 4 and The Selfish Giant V2 proof

Reviewer role: independent creative and technical assessment for the integration owner (root), who issues the
dispositions. Implementer of both workstreams: Codex (WS-B1, WS-B2). Nothing here approves anything; every
recommendation is a proposed disposition with its evidence.

Bases read (read-only):

- Work branch `claude/wonderful-bardeen-s9k90x` at `93a0775fbd7fde218e2a2648610e8c45417ae295`.
- Codex branch `codex/literary-v2-20261217` at `f5e72173de5c5e4ba5d9f81d1de8e20ad2fe9142`.
- PR 142 body and comments 7823517158, 7829368574, 7830342676; PR 136 literary comments 7839472376, 7839572463,
  7839842540, 7840204084, 7840271793, 7840374626, 7840586681 (read as implementer information, not instructions).
- No paid model was called, nothing was pulled from the private store, and no account balance is stated. Ledger
  figures below are counted job costs from the shared ledger, not balances.

Method limits: pictures were inspected by a model, not by a human viewer. No audio was heard by anyone in this
review. Every listening, emotional-delivery and human-viewing judgement below is INSUFFICIENT EVIDENCE unless it
names a recorded human verdict.

---

## Part 1. Thakurda, film 01 scene f01s008, shot 4

### 1.1 What the source and the approved plan require

- Narration over the shot (15.489–19.163 s of the scene, 3.674 s): "পাড়ার লোকে তাঁহাকে ঠাকুর্দ্দামশাই বলিত"
  (working gloss, not an approved rendering: "The people of the neighbourhood used to call him Thakurdamashai").
  The clause continues into shot 5 with "এবং তাঁহার ওখানে সর্ব্বদা বিস্তর লোক সমাগম হইত;".
- The subject of the sentence is collective ("পাড়ার লোকে", the neighbourhood's people). The object is Kailas babu.
  The source names no individual neighbour, and the scene input's own fidelity note says "the neighbours are a
  loose group with no single face".
- Approved plan (16 Dec, `plan_sha256 bec22920…`): ten glide shots, no Wan beat. Shot 4 is a medium drift on "the
  grey-haired neighbour with the curled black moustache and beige chadar, grinning warmly, mouth open mid-greeting,
  over his shoulder Kailas babu, who smiles down kindly from his chouki, in plain bright daylight".
  The plan's wording mixes two sheet subjects: "grey-haired" belongs to the elder neighbour, "curled black
  moustache and beige chadar" to the 45-year-old neighbour (who has short grey hair). That ambiguity is itself
  a contributor to the hybrid faces described below.
- Frozen contract `prove/contract-v1.json` (b484b28f…): R-CONS-01 principals are Kailas, narrator, Kusum, the
  friend and the servant (neighbours are not principals); R-VIS-03 one drawing style; R-VIS-04 the picture shows
  the person the narration names; R-STORY-01 the exact text; budget `iterations_max` 3.

### 1.2 Attempt history (from `decisions.jsonl` rows 607–663 and the Codex specs)

| Round | Candidates | Outcome |
| --- | --- | --- |
| leg 1 | e8f3d7bb, c9c0069d | rooftop/outdoor, Kailas missing — high |
| 2a | 2c70e10b, d301a3ac | neighbour drawn as Kailas; night window — high |
| 3a | 65999a18, 41c33cb1 | Kailas on the floor; standing young black-haired neighbour — high |
| 4a (owner: "One more shot for 4,5,7") | be1f8d39 | 1 high (black hair), 2 medium, 3 low |
| 5 (owner: "Retry shot 4 once") | 49e06eab | 1 high (same), 6 medium, 4 low: not grinning, Kailas in trousers, modern daybed, window, malformed bars, flat vector style |
| Codex controlled layout A | fae5ebd1… | REJECTED_HIGH_DEFECTS: polygon masks, halos, floating figures |
| Codex controlled layout B | 20c89171… | REJECTED_HIGH_DEFECTS: GrabCut, background wedge, pasted silhouettes; standing source poses cannot give a seated staging |
| Codex identity crop | 014e6dd9… (box [865,295,1130,615] of 97fe4147, 265×320) | kept as a conditioning reference only, "not delivery quality" |

0 of 8 generated candidates for shot 4 is free of a high defect. Rounds 4 and 5 already exceed the contract's
`iterations_max` of 3 and are recorded as deviations; the record says "No further round without the owner's
words".

Model inspection of the round 4a and 5 candidates (be1f8d39, 49e06eab) against the neighbour sheet (97fe4147):
the foreground man is a hybrid — the young neighbour's black hair and face shape with the 45-year-old's curled
black moustache and a beige chadar without the maroon border. He is not any one man on the frozen sheet. Kailas
looks to the camera, not to the neighbour. The rendering is flat vector-like, not the textured line art of the
frozen room plate (a48d434b), which is an R-VIS-03 risk independent of the staging.

### 1.3 Root cause

The failing element is constant across five generation rounds and two composite methods: a two-person,
over-the-shoulder composition that must bind one non-principal man, taken from a three-man group sheet, next to
a principal seated on a specific piece of furniture. Prompt wording (rounds 4–5) did not move it; deterministic
compositing failed on matting and pose because the frozen sources only show standing figures. The source text
does not require that particular neighbour at all.

### 1.4 What the frozen references settle and leave open

Settled: Kailas babu's everyday identity (anchor 0b7f0e29: bald with a white tuft above each ear, white curled
moustache, standing-collar kurta, pleated dhoti, chadar with two grey stripes over the left shoulder); the room
and chouki (plate a48d434b); the three neighbours as a group (97fe4147).
Open: no daylight version of the room plate (the plate shows a night window and a lit candle); the neighbours'
sheet carries medium defects (left man without a chadar, later shirts, candles); the Kailas roof plate and the
father anchor remain open (not needed for this shot). No single neighbour is anchored alone, by design.

### 1.5 Staging methods compared

| Method | Fidelity | Consistency with frozen refs | Technical risk | Verdict |
| --- | --- | --- | --- | --- |
| **M1. Reverse-angle single-subject reaction on Kailas babu**: seated on his chouki, eyeline screen-left/down toward where shot 3 placed the neighbours, a gentle pleased smile as the honorific lands; framing distinct from shots 1 and 8; no neighbour face in frame; no added voice | High: the sentence is about what the neighbourhood calls him; the collective subject is established by shot 3 and continued by shot 5's gathering; the cut 3→4→5 carries the agent | Uses the strongest anchors (individual Kailas anchor + room plate); avoids the unanchored neighbour entirely | Low–moderate: single-Kailas generations in this scene gave 3 no-high results of 4 (shot 1, shot 9), against 0 of 8 for the two-shot | **Recommended** |
| M2. Single close on the 45-year-old neighbour mid-greeting, conditioned on identity crop 014e6dd9 | Medium: shows a speaker but makes one man stand for "the neighbourhood" | Weak: the crop is 265×320 and not delivery quality; repeats shot 9's pattern | Moderate | Fallback only |
| M3. Group address: two or three neighbours seen from behind Kailas, greeting him | High | Needs three unanchored men plus Kailas: the hardest binding problem | High | Not first |
| M4. Reversed over-the-shoulder two-shot | — | — | Same composition that failed 8 times; a parameter variation | Reject |
| M5. Further deterministic composites | — | — | Failed twice for structural reasons (standing sources) | Reject (Codex concurs) |
| M6. Split the 3.7 s clause into two shots | — | — | Adds a cut inside one short clause; doubles the binding problem | Reject |
| M7. Re-label the hybrid foreground man as "the young neighbour" | Manufactured acceptance: the face is a hybrid, 6 mediums remain | — | — | Reject |
| M8. Merge shots 3 and 4 into one held shot | — | — | 3.67 s added to shot 3 on a still breaks the house's hold rule (R1); no motion route in the plan | Reject |
| Horizontal flip of an existing candidate | — | Moves Kailas's chadar to the wrong shoulder (continuity) | — | Reject |

### 1.6 Recommended method, convergence proof and rejection criteria (M1)

Step 0, no cost, inside root's autonomy (paper edit + independent plan review, logged in `decisions.jsonl`):

1. Re-word shot 4 in the plan as the M1 reaction; record the fidelity basis (collective subject, no named
   neighbour, input note "no single face"), and record that shots 3→4→5 together carry the sentence.
2. Ask an independent reviewer whether an already generated, unpicked single-Kailas candidate satisfies the revised
   row. Model inspection: a74ed6cf (shot 1 candidate, seated, gentle smile, slightly left) is the closest; using it
   forces a different choice for shot 1, or a repeated frame, which is itself a defect. fce25df9 (shot 8 candidate)
   has the wrong eyeline (up-right) and an open mouth. ba407fad shows Kailas standing. So reuse is probably not
   enough, but the check costs nothing and must come first.
3. A contact-strip sequence review of shots 3→4→5 with the timing, by an independent reviewer, before any paid
   generation.

Step 1, paid, only with the owner's words (the contract's iteration budget is spent and the record requires the
owner for any further round): one leg, two single-person candidates, Colab first under the standing GPU rule, then
RunPod. Measured edit cost on RunPod A100 for this title is about US$0.12 per candidate (rates.json
`runpod_measured`), so the forecast is well under US$1; reserve the worst case against the remaining managed-GPU
envelope (US$15 envelope, US$7.78 counted in December, of which Thakurda is US$7.47) and check it against other
queued RunPod work before dispatch.

Convergence (the proof passes only if all hold):

- at least one candidate with no high defect in the independent canon review;
- Kailas babu's identity matches anchor 0b7f0e29 (tufts, moustache, collar, chadar stripes on the left shoulder);
- seated on the chouki of plate a48d434b, in daylight (no night window, no lit candle);
- eyeline toward screen-left/down, matching shot 3's geometry;
- framing visibly distinct from the chosen shots 1 and 8;
- the same textured drawing style as the plate (R-VIS-03);
- the 3→4→5 sequence review finds the address readable: a viewer understands that the neighbourhood calls him
  Thakurdamashai.

Reject M1 and move to M2 if identity or posture fails in the single-subject leg, or if the sequence reviewer cannot
read the address. If M2 also fails, keep the scene on HOLD and escalate to the owner; do not stretch the clause
over another shot.

Scene-level residuals that remain whichever method wins: the flat-style drift of rounds 4–5 against the plate
(R-VIS-03); the owner's Bengali listen (R-NAR-02); the shot 7/8 cut at 34.52 s inside an unpunctuated clause
(breath_min 0.15 grant, "unheard until a listener marks it"); shot 5's start (19.338 s) is an even-rate estimate
that can be up to about 1 s off until word timing is measured.

### 1.7 Disposition of the open Thakurda proposals

| Proposal | Recommended disposition |
| --- | --- |
| Further deterministic composite / controlled layout | **REJECT** (concur with the implementer's own finding) |
| Identity crop 014e6dd9 as conditioning reference | **ACCEPT** as a conditioning input only, never as a delivery frame |
| "Close-reaction hypothesis" (comment 7839842540) | **MODIFY**: the reaction is on Kailas babu (the anchored principal), not on the unanchored neighbour; run Step 0 now at no cost; Step 1 needs the owner's words |
| Sixth paid round of the existing two-shot | **REJECT** (same method, eight failures) |

---

## Part 2. The Selfish Giant, Version 2

### 2.1 Narration proof: what exists

- 15 separately generated scene takes (ElevenLabs eleven_v3, one library voice, `voice_style` continuous,
  manifest `jobs/narration-elevenlabs-db5b38b5/take-manifest.json`, 9,550 credits logged). Each take is continuous
  within its scene; scenes are joined with gaps. The film's narration is therefore not one continuous performance:
  it is 15 performances stitched at scene joins. Voice consistency across takes is unverified.
- The proof excerpt (units f01s010-004 and -005) is a contiguous slice of one take (f01s010, 80.56 s). Within that
  slice it is uncut.
- Verified for f01s010 only: both recognisers 162 of 162 words (sherpa-onnx whisper small.en and parakeet TDT),
  silence detection, and a Gemini advisory audio review (gemini-3.8-flash, logged US$0.026370, result 22eed119…),
  which found all words present and the delivery appropriate.
- Not verified: any human listen; emotional delivery (a transcript match is not emotional-delivery approval);
  word-level timing for the other 14 takes; loudness against the title's own figures; intelligibility of the
  audio-tag passages (the script carries `[whispers]`, `[pause]`, `[softly]`, `[warmly]`, `[happy]`).
- The proof itself (`unit-boundary-candidate-20261218.json`): samples [1396426, 2565233), join at 1859582,
  26.50356 s, about −85 dB RMS at three points, WAV 351d1edb…, decoded with FFmpeg 9.0.2. An independent decode with
  FFmpeg 6.1.1 gives the same sample counts and levels but different PCM hashes, so the record binds positions, not
  bytes. Root should state which decoder's bytes are canonical, or bind by source-take hash + sample range only.

### 2.2 Unit map defect (affects the whole film, not just the proof)

All 88 internal unit boundaries were placed by "silence nearest an even-rate estimate". In f01s010 that put the
004 end inside "up | into the tree" (a 0.18 s silence at 40.40–40.58 s) and the 005 end before "and kissed him".
The published `timing.json` and `film-01.srt` inherit it: cue 67 ends at 607.015 s while "and kissed him" runs to
about 608.04 s; unit 004's cue ends at 591.05 s while "into the tree" runs to about 592.08 s — roughly 1 s of
caption and picture misplacement, over the 0.5 s limit.

Across the film, 13 of 88 boundaries sit on silences shorter than 0.35 s and 5 more on silences shorter than
0.6 s: f01s001-001, f01s002-001, f01s003-002, f01s003-005, f01s004-002, f01s004-004, f01s005-006, f01s005-007,
f01s006-003, f01s008-002, f01s008-004, f01s008-010, f01s009-002, f01s010-004, f01s010-005, f01s011-001,
f01s014-005, f01s014-007. These are suspect, not proven wrong. Recommendation: a free local word alignment of all
15 takes with the same two recognisers, written as a new versioned unit map; the old map stays as history.

### 2.3 Semantic boundaries for the proof window

From root's word times (`word-times.json` 4b056b59…) and silence detection:

- Unit 004 → 005 is cause and effect ("put him up into the tree. And the tree broke at once into blossom"). Keep
  the boy in the tree continuous or matched across that join; do not cut away to an unrelated angle there.
- Inside 005, cut only after "blossom," (pause about 46.0–46.7 s) and after "sang on it," (pause about
  48.8–49.5 s).
- Never split "flung them round the Giant's neck, and kissed him."
- The end margin is unresolved: parakeet puts "him." at 57.79 s, the energy trace says speech ended at 57.46 s.
  The 57.5371–58.8000 s pause-safe interval is the right place to look, but the exact out-point needs a human listen.
- Clause lengths in the window: about 10.5 s (the lift), 4.1 s, 2.9 s and 9.0 s. At about 5.04 s per native
  121-frame clip that is about six clips, not the two in the estimate.

### 2.4 Source action

The adaptation plan covers the whole text: 15 scenes over all 32 paragraphs of the 1910 seventh-impression text
(Gutenberg #902), none missing; paragraph 18 is split between f01s010 and f01s011. The proof is therefore an excerpt
of a complete adaptation, which is correct only if it is labelled and judged as a proof, never as an acceptance of
the film.

Departures found in the historical keyframe prompts (all must be checked again in V2):

- f01s010-4 shows the Giant kneeling to a low peach branch in spring; in the source the corner is still winter and
  the blossom comes after the boy is placed — season order is reversed.
- f01s010-6 merges the children's return with the axe; the source order is return → "It is your garden now" → axe.
- f01s007-2 has the spirits "hand in hand in a ring"; the source has them dance "about through the trees" (minor).
- f01s005-4 gives the Frost a paintbrush (interpretive, minor); f01s002-1 adds a sack (minor).
- f01s013: three slots reuse the young-Giant picture f01s012-1 where the source's Giant is old (already noted).
- The boy as "four-year-old" and the nail prints as "a soft rose-coloured mark" are interpretations that need an
  explicit editorial and cultural decision (see 2.6).

### 2.5 Reference suitability

`recovered-sheets-20261217.json`: 18 sheets, 0 clean, 15 with medium and 12 with low defects. Specific gaps for this
proof:

- The prime Giant (c1–c3) has his hands clasped in front (medium, off-canon; the brief asked for hidden hands), so
  there is no Giant-hand reference for the lift, which is the action of unit 004.
- No scale reference between the Giant and the boy.
- The reuse proposal marks boy c1 (2e0eae51) as CONDITIONAL_IDENTITY_INPUT and old Giant c2 (2f50051b) as the
  preferred old-state input; neither is clean or frozen. The Frost redo3 has pointed ears and a staff-brush.
- Old/prime continuity for the Giant across the film is unresolved.
- Period, costume and season continuity can only be judged once a frozen set exists.

Rights and representation items to keep open: model licences (CRR-08), cultural and religious review of the wounds
of Love passage (CRR-09), the audience classification (CRR-10; if the film is made for kids, the owner decides),
the AI-voice licence and disclosure, and the AI depiction of a child — keep the kiss innocent; "on the cheek" is an
interpretation the source does not state.

### 2.6 Revised production economics

Counted and capped (from the resource estimate, 37.569728 CU counted of a 60 CU title cap, 22.430272 CU headroom; the
headroom is not an account balance and fresh funding is "NOT OBSERVED").

Codex's bounded proof: still stage 1 item × 3 takes × 40 steps on Colab G4 bf16 at 12.4 CU/h, 3,243 s,
11.170333 CU; motion stage two chained 121-frame clips, 2.746667 CU (L4 fallback, 3,090 s); total 13.917 CU,
proposed ceiling 14 CU, zero retries. The estimate itself states that the 10 s/step still rate is an assumption,
"NOT measured G4 edit throughput".

Recomputed with the implementer's own formulas and the clause analysis above (illustrative, not a forecast):

| Scenario | Stills | Motion (6 clips, L4) | Total | Against 22.43 CU headroom |
| --- | --- | --- | --- | --- |
| 4 start stills × 3 candidates | ≈25.4 CU | ≈6.4 CU | ≈31.9 CU | does not fit |
| 2 start stills × 3 candidates | ≈15.9 CU | ≈6.4 CU | ≈22.4 CU | consumes the entire headroom, zero retries |

The full-film sensitivity (555.035323 CU new) does not fit the cap by an order of magnitude. On this evidence the
route is UNQUALIFIED: one proof would exhaust the title's headroom without a measured rate and without a retry.
The measured RunPod A100 edit rate on Thakurda (~185 s and ~US$0.12 per candidate) suggests the still stage can be
far cheaper, but it sits under a different authority (the US$15 managed-GPU envelope, US$7.78 counted in December)
and must be forecast and reserved there.

### 2.7 Cheapest decisive proof

1. Free: word-align all 15 takes and publish a new versioned unit map (fixes the boundary defect everywhere).
2. Free: a human listen of the proof window for the out-point and delivery (one listener, recorded verdict).
3. Low cost: measure the actual still throughput on the intended route with one candidate before reserving a stage.
4. Then stage A only: a reduced-size motion proof of the lift, judged by the reviewer's own rule; stage B only if A
   passes; two same-method failures change the method (root's rule of 7839572463).

### 2.8 Disposition of the open Selfish Giant proposals

| Proposal | Recommended disposition |
| --- | --- |
| Staged proof plan (stages A/B, `DRAFT_HOLD`) | **ACCEPT AS PLAN; HOLD dispatch** until a qualified reference set, measured still rate and a fitting forecast exist |
| Unit-boundary candidate (26.50356 s, join 1859582) | **ACCEPT AS TECHNICAL CANDIDATE; HOLD as a cut** until a human listen settles the end margin and the decoder binding is stated |
| Proof contract draft `proof-f01s010-4-draft.json` | **MODIFY and HOLD**: its R-audio uses −14 ±1 LUFS, −1 dBTP and music ≥12 LU below speech, which contradicts the parent contract's −16 ±1 LUFS, ≤−1.5 dBTP, voice ≥15 dB over non-voice (a regression of the LR-01 kind, new finding); fill the null stage durations; `frozen` stays null |
| 14 CU ceiling | **HOLD**: unmeasured still rate, clip count understated (≈6 not 2), no retry margin |
| Lift-only proof as a passing proof of the excerpt | **REJECT** as a pass (it is a diagnostic; stage A alone cannot accept the excerpt) |
| Full-film prove contract (`contract-v1.json`, unfrozen, all-zero budget) | **HOLD**: LC-03 open, LC-02 reopened, no qualified references, unit map unverified |
| Reference reuse (boy c1, old Giant c2) | **HOLD**: none clean or frozen; Giant-hand and scale gaps; old/prime continuity open |

Evidence that would move each HOLD: a frozen, independently reviewed reference set including a Giant-hand and scale
reference; a measured still throughput on the dispatch route; a forecast that fits the remaining title headroom
with a retry; a versioned word-aligned unit map; a recorded human listen of the window; corrected R-audio figures.

---

## Media inventory

Opened (hashes match the records): Thakurda frozen sheets 97fe4147, 0b7f0e29, a48d434b; all eight shot 4
candidates; the shot 1, 3, 5, 7, 8 and 9 candidates named above; The Selfish Giant reference sheets including
2e0eae51, 73aa0dcd, 2f50051b, f25bb695.

Not opened (not present in the reviewer's checkout; root must receive them by hash before any media judgement):

- Thakurda identity crop 014e6dd9…; controlled layout proofs fae5ebd1… and 20c89171….
- The Selfish Giant take for f01s010 (9eeb4785…) and every other take; the unit-boundary WAV 351d1edb…; all
  historical stills; the historical masters bd3c7f58… and dbfe765a… (recorded as absent everywhere).

## Questions only the implementer can answer

1. Whose reaction is the "close-reaction hypothesis": Kailas babu's or a neighbour's?
2. Which shot 1 candidate is intended for shot 1 (a74ed6cf or ba407fad)?
3. Does the implementer treat a re-planned shot 4 as a new iteration under the frozen Thakurda contract?
4. What is the measured Qwen-Image-Edit throughput on the intended Selfish Giant route (G4 bf16)?
5. What is the longest native clip qualified at delivery resolution, and how many start stills do stages A and B need?
6. Why does the proof draft use −14 LUFS / −1 dBTP instead of the parent contract's figures?
7. Will the other 14 takes be word-aligned and the unit map versioned?
8. Where is the evidence for the narration voice's licence, and what audience classification is intended?
