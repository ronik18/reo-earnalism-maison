# Owner amendments of 22 December 2026

Messages from the owner received in the session on or before 22 December 2026 after section S, each kept word for word.
Sections I to S are in `OWNER_AMENDMENTS_20261218B.md`; sections G and H are in `OWNER_AMENDMENTS_20261218.md`, which is
bound by hash and is not edited. How each message is carried out is recorded in `AGENTS.md`, `WORKSTREAMS.json`,
`supervision/CODEX_FINDINGS.md` and the Earth title's `decisions.jsonl`.

---

## T. Thakurda V2, scene f01s008, shot 4: picture size of the two candidates (owner's answer, recorded 22 December 2026)

Asked by root at the end of its last report of 19 December: "Should Thakurda shot 4's two candidates be generated at
1344×768 instead of the 1328×1328 named in the criteria?" The owner answered:

```
Approve 1344 by 768
```

Root's note (not the owner's words). A size decision only. The two candidates of section S may be generated at 1344 by
768 in place of the 1328 by 1328 named in section 4, criterion 4, of the literary paper-edit review. Every other term of
section S stands: exactly one run, exactly two candidates, this shot only; the worst case is forecast and reserved in
the one shared ledger before dispatch and no ceiling is raised; the plans and the job are re-read by an independent
reviewer and approved with fresh hashes because the size changes them; it is not media acceptance, not a waiver of the
frozen contract and not permission to publish. The frozen contract file is not edited.

## U. Storage in the cloud container: clean up first (owner, 22 December 2026, about 04:47 UTC)

Saved word for word.

```
Could you first cleanup all possible unwanted files to make sufficient storage available?
```

Root's note (not the owner's words). What was done in the cloud container, in order, each step with a recorded list
before anything was removed (the lists are kept in the session's scratch area and summarised in the Earth title's
`decisions.jsonl`):

1. Free space before: 7,002,480,640 bytes (6.52 GiB).
2. Leftovers with no unique content: 543 tool temp folders (443,759,745 bytes),
   13 test temp folders (117,724,231 bytes), 9 empty render temp
   folders, one bytecode cache folder (4,154,956 bytes) and the 8 stray files a
   worker had left in the container's root folder (73,562 bytes; the owner had been asked about
   these and this request covers them). Free space after: 7,581,913,088 bytes.
3. Local copies of 17 superseded media sets of the Earth title (5,561,656,949 bytes by their
   indexes), none of them used by `assembly/source-rulings.json`. A set's local files were removed only after its index
   (`.media.json`) was tracked and unchanged in git, every local file matched its index entry by sha256, every stored
   object (and every part of a split object) was listed in the private store with its size, and nothing in the folder
   lay outside the index or git. The indexes stay in the repository, so `eav media-pull` restores any set. Sets:
   `composite-rollout1-rev2b`, `composite-packageC-group1`, `diagram-clips-fix1`, `composite-moving1`, `composite-packageC-g23`, `composite-packageC-shot54`, `composite-packageB-rev2`, `composite-packageB-rev3`, `moving-mv1-run1`, `composite-moving-shot64-final`, `composite-moving-mv2-shot13-r1`, `composite-packageD-r2`, `composite-proofs-fix1`, `composite-packageC-r2`, `composite-packageD-r3`, `composite-packageB`, `composite-shot24-photo`. Free space after: 12,794,241,024 bytes.
4. Inactive scratch render sets of earlier rounds, by the method of the 19 December storage ruling (move under a scratch
   push root, `media-push` with read-back at upload, `media-check --sha`, copy of each index to
   `docs/media-studio/render/evidence/scratch-archive-20261219/`, and only then removal of the files the index names).
   Sixteen sets were queued; at the time of writing (05:19 UTC) 13 are stored and removed
   (3,682,898,273 bytes in 304 objects: `render-plates4`, `render-plates2`, `render-plates3`, `render-final6`, `render-final5`, `render-final7`, `render-final8`, `render-final4`, `render-plates2-4k`, `render-mvtime6`, `render-plates1`, `r11`, `render-x7`);
   the rest follow in the same run and their indexes are committed as they complete. Five sets had been archived the
   same way on 19 December (`sound-mix1`, `sound-chain-E`, `look`, `r8`, `v1`).
5. Free space at the time of writing: 16,090,120,192 bytes (14.99 GiB).

Not touched: the clips the assembly uses, every input a rebuild needs (second-host frames, plates, stems, the mix,
narration, music), the test and render tool folders, the speech-recognition models, git history, and everything on the
owner's computer. No file was removed whose bytes are not either held and verified in the private store or plainly
disposable (temp folders and caches); no accepted asset's last recoverable copy was deleted. This follows section P's method for the cloud side; root still deletes nothing on the
owner's computer.

## V. Maximum-capacity cinematic production sprint: three films, FV-1 discipline, ownership (owner, 22 December 2026, about 04:58 UTC)

Sent with two attachments: `Three-Film-Plan.md` (11,591 bytes, sha256
`f031ca131e122dc2d49548a162355cf15b4196c0e1fd685afa9777e8396c8017`) and `Earnalism-Three-Film-Plan.zip` (2,125,503 bytes,
sha256 `97234f862cfca8c534327848b4dbbdb2a858ad3214e1e2db894cdc3d28e69132`). The packet is a private editorial handoff: it
stays outside this repository and is referenced by these hashes. The message is saved word for word with one
substitution, marked in square brackets: the absolute path of a file on the owner's computer (section 3 of the message)
is a private path and is not written into this public repository.

```
EARNALISM — MAXIMUM-CAPACITY CINEMATIC PRODUCTION SPRINT

Model preference: Fable 5.2 High.
Use Opus 5.6 High selectively for particularly difficult
technical or architectural problems, where available.

Act as Earnalism's Executive Creative Director, Cinematic
Production Director, Animation Director and senior audiovisual
production specialist.

Our immediate commercial objective is to complete three
exceptional audiovisual productions and establish a dependable
pipeline capable of producing future premium content rapidly.

The long-term business target is INR 900,000 monthly YouTube
revenue. Optimize for audience satisfaction, storytelling,
retention, originality and sustainable economics. Do not
assume or guarantee revenue.

I have restored my Claude premium allowance, and my next
normal weekly reset is expected tomorrow. Verify actual
availability and maximize productive usage of the available
included capacity before it resets.

Use all genuinely available premium capabilities that improve
the work, including advanced reasoning, parallel specialist
agents, multimodal inspection, creative direction, code
execution, research, rendering and independent criticism.

Do not manufacture activity to consume allowance.
Do not purchase credits, enable paid overages or initiate
additional expenditure.

============================================================
1. RECONCILE AND START IMMEDIATELY
============================================================

Use the existing Earnalism repository, production workspace,
canonical checkpoint, active workstream registry, latest
approved contracts and Claude–Codex exchange records.

Read the attached Earnalism-Three-Film-Plan.zip and
Three-Film-Plan.md.

Reconcile their findings with the latest actual production
state. Historical reports are evidence of earlier states,
not automatic authority over newer revisions.

Do not restart completed work, regenerate accepted assets,
duplicate active jobs or interfere with Codex-owned files.

Establish explicit ownership of every active production
artifact and use isolated working directories or branches.

Keep storage management separate from creative production.

Spend approximately:

45% of available creative effort on The Selfish Giant.
25% on Thakurda.
20% on Earth.
10% on subsequent premium content preparation.

Dynamically redistribute capacity when a workstream becomes
blocked or reaches diminishing returns.

============================================================
2. RUN SPECIALIST PRODUCTION WORK IN PARALLEL
============================================================

Create appropriately sized independent workstreams, subject
to actual available concurrency.

A. CINEMATIC DIRECTION

Evaluate composition, camera motivation, emotional staging,
visual hierarchy, shot progression, transitions, lighting,
environmental realism and audience comprehension.

B. 3D AND MOTION DIRECTION

Use real spatial geometry, physically credible movement,
occlusion, depth, shadows, atmospheric perspective, material
response and motivated camera movement where appropriate.

Avoid slideshow-like results, artificial camera glides,
unmotivated zooming, flat image warping, unstable anatomy,
repeated backgrounds and unnecessary effects.

C. STORY AND RETENTION

Challenge the opening, dramatic progression, narrative
clarity, emotional engagement, curiosity, pacing, information
density, payoff and conclusion.

Make each scene earn its duration.

D. SOUND AND PERFORMANCE

Evaluate emotional delivery, pronunciation, character voice,
breathing, dramatic pauses, ambience, Foley, music,
transitions and audiovisual synchronization.

Use silence intentionally. Avoid repetitive musical
punctuation or music competing with narration.

E. FACTS, AUTHENTICITY AND RIGHTS

Verify scientific claims, primary sources, literary fidelity,
visual authenticity, historical representation, attribution,
commercial usage rights and applicable disclosures.

F. INDEPENDENT CRITICISM

Use reviewers who have not created the candidate under
review. Obtain a fresh viewer response before exposing
maker explanations or previous findings.

============================================================
3. THE SELFISH GIANT — PRIMARY PRODUCTION OWNERSHIP
============================================================

Take creative ownership of completing The Selfish Giant.

Codex owns recovery of the original narration, audio timing
evidence and deterministic production integration.

Coordinate using the verified handoff mechanism.

The supplied historical narration archive is expected at:

[path on the owner's computer, kept out of the public repository]

Do not assume that the archive has already been verified.

Preserve existing approved sources and reconcile the 15
historical narration takes and 103 units before conforming
the final timeline.

The existing 11:19 alternate reading and the approximately
15:13 historical presentation have different clocks.

Do not interchange them.

Creative priorities:

1. Protect Oscar Wilde's narrative and emotional meaning.
2. Establish the children's happiness and the garden's
   importance through visible character interaction.
3. Make winter and spring feel materially and emotionally
   distinct.
4. Preserve Giant and child identity, anatomy and scale.
5. Ensure trees are occupied when the narration requires it.
6. Restore the missing spoken question after verifying its
   original approved performance.
7. Preserve the distinction between both questions near
   the conclusion.
8. Replace explanatory cards with genuine staged action
   wherever authorized and feasible.
9. Make the removal of the wall visually meaningful.
10. Maintain the returning child's identity.

Prioritize the authorized f01s010-4 proof.

Direct the Giant's change of heart in one coherent shot:

The hand stops.
The child trusts him.
The palm receives the child's weight.
The Giant carefully lifts him.
The child settles onto the branch.
The branch responds to his weight.
Snow falls.
Blossoms appear.
The bird and music answer the action.

Require a silent-viewing comprehension test before expanding
production beyond the authorized proof.

Apply existing contracts and approved amendments. Do not
bypass a frozen reference or authorized production stage.

============================================================
4. THAKURDA — CINEMATIC RECONSTRUCTION
============================================================

Act as the creative repair director for the existing Bengali
film. Codex owns the working production timeline.

Preserve the historical film wherever it remains suitable.

Prioritize the following findings after mapping them to the
latest verified cut:

- Opening character continuity.
- Malformed hand movement around 08:11–08:14.
- Age, facial hair, costume and voice changes around 09:24.
- Possible excessive spoken repetition around 20:10.
- Kusum's confrontation around 22:52–22:59.
- Missing embrace and character discontinuity around 27:15.
- Final narration, piano decay and logo transition.

Do not reuse the rejected frozen-hand trial as a solution.

Prefer a truthful reaction shot, existing object insert or
approved clean replacement that preserves story continuity.

Maintain Bengali cultural authenticity, facial expression,
character relationships, native pronunciation, meaningful
pauses and the emotional dignity of the original story.

Produce directly usable replacement assets, edit decisions,
scene directions and reviewable sequences within your
authorized ownership.

============================================================
5. EARTH — CINEMATIC AND SCIENTIFIC REFINEMENT
============================================================

Codex owns the active production timeline.

Independently scrutinize the actual latest material and
deliver corrections in isolated assets or versioned patches.

Prioritize:

- First 30 seconds and audience curiosity.
- Opening caption readability.
- S07 inertia illustration and cloud depth.
- S24 source fidelity and photographic presentation.
- S34 weather visualization and disclosure.
- Outer-core electricity and magnetic field explanation.
- The 2015 average day-length comparison.
- Scientific distinction between hypothetical scenarios.
- Final musical tail and emotional conclusion.

Verify the attached science corrections against authoritative
sources and the actual recorded narration before adoption.

Ensure visuals demonstrate the explanation instead of
simply decorating the narration.

============================================================
6. COMPETITIVE CREATIVE ADVANTAGE
============================================================

Benchmark against the approved cinematic reference collection
and appropriate successful educational, documentary,
literary and animated productions.

Assess observable creative qualities:

- Opening curiosity.
- Immediate comprehension.
- Shot composition.
- Cinematic depth.
- Motion choreography.
- Narrative economy.
- Emotional progression.
- Sound design.
- Visual explanation.
- Memorability.
- Rewatch motivation.
- Honest audience packaging.

Study unsuccessful choices and audience criticisms where
credible evidence is available.

Develop original Earnalism treatments.

Do not copy protected characters, footage, compositions,
music or distinctive creative assets.

Do not invent competitor retention, advertising revenue or
private analytics.

============================================================
7. MANDATORY FV-1 FEEDBACK AND APPROVAL
============================================================

All three films and all future Earnalism AVs must follow the
same independent feedback discipline.

The mandatory sequence is:

DRAFT
-> PRIVATE PROOF
-> INDEPENDENT FV-1 REVIEW
-> CORRECTIONS
-> INDEPENDENT RETEST
-> AUTHORIZED PRODUCTION EXPANSION
-> COMPLETE PRIVATE MASTER
-> FULL-MASTER FV-1 REVIEW
-> FINAL INDEPENDENT ACCEPTANCE
-> RELEASE READINESS CHECK.

A rejected or held proof must not progress into unrestricted
production expansion.

An existing unfinished master may receive bounded corrections
while held.

Every new revision must have:

- Unique revision identifier.
- Exact media hash.
- Applicable contract hash.
- Source provenance.
- Timecoded correction record.
- Prior finding dispositions.
- Actual visual and audio coverage.
- Remaining limitations.

Classify every finding as FIXED, OPEN, REGRESSED or UNTESTED.

A maker may never independently approve their own output.

The external FV-1 verdict READY_FOR_INDEPENDENT_REVIEW is an
intermediate state. Preserve all independent human, rights,
native-language and final release controls.

If the same issue fails twice, diagnose its cause and change
the approach. Do not repeatedly generate similar failed
variants.

============================================================
8. UTILIZE SURPLUS PREMIUM CAPACITY PRODUCTIVELY
============================================================

When the three films have active owners and no additional
parallel action can accelerate their completion, prepare
future content without consuming additional paid resources.

Develop a production-ready concept backlog across all six
established Earnalism content lanes.

Prioritize:

- Bharat at the Crossroads.
- Bicharak.
- Two additional Earth-related evergreen science films.
- Original scientifically grounded What If concepts.
- Historically accurate Forgotten Worlds concepts.
- Literary and mythology treatments with verified sources.

Prepare scripts, evidence dossiers, shot directions,
storyboards, sound concepts, reusable original assets,
thumbnail concepts and production estimates.

Keep unapproved projects in preproduction.

============================================================
9. EXECUTION AND HANDOFF
============================================================

Continue all authorized independent work without waiting
for routine conversational confirmation.

Use actual outputs and verified artifacts as evidence.

Provide Codex with precise, versioned handoffs through the
existing authorized exchange.

Do not assume that a chat response has reached another
worker.

Keep progress reports concise. Report completed media,
resolved findings, newly reviewable cuts, actual costs and
genuine exceptions.

Preserve financial safeguards, privacy, approved contracts,
production freezes and release controls.

Do not publish, upload publicly or spend additional money.

Start immediately and maximize the amount of independently
reviewable, high-quality audiovisual content produced before
the next allowance reset.
```

Root's note (not the owner's words). The message sets priority, ownership and method and widens no authority: no
purchase, no paid overage, no publication, and every contract, freeze, financial safeguard and release control stands.
How it is read:

- Money. "Do not purchase credits, enable paid overages or initiate additional expenditure." and "Do not publish,
  upload publicly or spend additional money." During the sprint root makes no paid call at all (no Gemini review, no
  RunPod job) until the owner says whether the standing review budget of section C may be used inside the sprint.
  Section S's one run for Thakurda shot 4 stays authorised and undispatched; its prerequisites are unchanged.
- Ownership. Codex owns the active production timelines of Earth and Thakurda (assembly and cut) and, for The Selfish
  Giant, the recovery of the original narration, the audio timing evidence and the deterministic integration. Root has
  creative ownership of completing The Selfish Giant, is the creative repair director for Thakurda and scrutinises Earth
  independently, delivering "corrections in isolated assets or versioned patches". Root's composite lane, the Earth
  voice, the rights files, the canonical skill, its mirror and the shared state stay root's. The registry of paths is
  `WORKSTREAMS.json`; the Earth assembly folder passes to Codex once Codex acknowledges on the pull request, and until
  then root writes nothing new there.
- Where root's deliverables live: creative direction in `docs/media-studio/direction/**`, preproduction in
  `docs/media-studio/preproduction/**`; reviewable media stay in the private store and are referenced by hash.
- FV-1. The sequence in section 7 of the message is mandatory for the three films and every later one. A maker never
  approves its own output; READY_FOR_INDEPENDENT_REVIEW is an intermediate state; an automated first viewer is a
  pre-check and never a person's viewing, a native listener's hearing, a rights clearance or a release decision.
- Verified on receipt: the Selfish Giant narration takes archive on the owner's computer has the bound size
  (14,581,760 bytes) and sha256 `2e055e7de13a2484a93bddbf1a4926ca994ceb9678126191662a496d65eeef26` (read-only hash; the
  recovery itself is Codex's). The packet's own hash list was checked on extraction.

## W. Review budget in the sprint (owner's answer, 22 December 2026)

Asked by root at the end of its report on the sprint's start: "May this sprint use the already-authorised Gemini review
budget to hear audio?" The owner answered:

```
Use Gemini review budget
```

Root's note (not the owner's words). The US$8 soft and US$10 hard month limits, the US$2 final-master reserve and the one
shared ledger are unchanged. No other paid call is covered.

## X. Two Earth narration corrections (owner's choices, 22 December 2026)

For the day-length line at 08:03, asked which replacement to record and audition, the owner chose:

```
Short line (Recommended)
```

That is the sentence "In 2015 the average day was about 1.3 milliseconds longer than 86,400 seconds.", with the "since
around 1820" claim dropped.

For the magnetic-field line at 04:51, asked whether to replace it, the owner chose:

```
Reviewer's line (Recommended)
```

That is the sentence "Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of
our magnetic field."

Root's note (not the owner's words). These are editorial choices of wording. Factual verification is the separate record
`direction/earth/science-corrections-review-20261222.md`: the US Naval Observatory delta-T file was read first-hand
(67.6439 and 68.1024 give 1.2562 ms), NASA's pages were read first-hand for the origin of the field, and the USGS and NOAA
pages answered 403 and were not read, so no credit names them. Contract v4 names the old wording as required on-screen
content, so the change goes into a new contract version; ledger row F-23 and the factual PASS for that passage are
reopened until the new record is bound.

## Y. Network hosts for first-hand source reading (owner's approval, 22 December 2026)

On the environment's approval card the owner allowed three hosts for first-hand source reading: `www.usgs.gov`,
`maia.usno.navy.mil` and `www.noaa.gov`. This is recorded from the approval and its result, not from a typed message.

## Z. Autonomous corrective action (owner, 22 December 2026)

Saved word for word.

```
Take all necessary corrective actions in parallel for the caveats and autonomously so that the final AV gets approved by the FV1 Execution Feedback review cycle.
```

Root's reading (not the owner's words). The caveats are those root reported the same hour: no record authorises the
f01s010-4 proof of The Selfish Giant and no reference of the Giant, the boy or the garden is frozen; the 08:11 hand in
Thakurda is scene f01s008 shot 7, separate from the shot 4 run; the Earth timeline hand-over is unacknowledged; the
canonical state files are stale; the Thakurda cut hash in the packet is not linked to cut j; the two Earth lines need a
contract version, new takes and rebuilt shots. Root acts on each without asking again: reference repair and the lift
proof for The Selfish Giant on compute that costs nothing, each judged by a reviewer who did not make it; a new Earth
contract version for the two corrected lines, frozen after an independent read; direction and replacement specifications
to Codex for Thakurda; refreshed records. It widens no spending authority (no purchase, no paid compute; Gemini review
only, inside its budget), does not let a maker approve their own output, does not make READY_FOR_INDEPENDENT_REVIEW an
acceptance, and leaves the release decision, publication and rights clearance where they were.

## AA. The Selfish Giant: reference freeze and silent viewing run through FV-1 (owner, 22 December 2026)

Root had told the owner: "Two things will come back to you rather than be decided by me: freezing the Giant's reference
sheets once an independent review finds clean candidates, and a person's silent viewing of the lift proof before
production expands. The earlier Thakurda sheets were frozen on your sign-off, so I am treating the Giant's the same way."
The owner answered, exactly:

```
Pass it on to the Codex and run it through the FV1 execution review pipeline and make progress autonomously.
```

Root's reading (not the owner's words). For The Selfish Giant the two decisions no longer wait for the owner. (1) A
reference sheet is frozen when Codex's FV-1 review, made by a reviewer who did not make the sheet and before seeing the
maker's notes, finds no open high defect against the skill's sheet criteria; the freeze record names the candidate by
hash, the review by hash and this section as authority. (2) The silent-viewing comprehension test of the lift proof is run
inside the same FV-1 pipeline by a viewer who has not seen the direction; its record says who or what viewed it (a model's
viewing is recorded as a model's viewing and is never written as a person's), what was shown and what was not. Production
expands beyond the proof only when that test and the FV-1 retest pass. Unchanged: a maker never approves their own output;
READY_FOR_INDEPENDENT_REVIEW stays an intermediate state; no threshold is lowered; no purchase or paid compute; the final
acceptance of a complete master, the rights and native-language controls, the release decision and publication stay where
they were; the approval names The Selfish Giant's references and lift proof and no other title's frozen references.

## AB. Storage and the private store (owner, 22 December 2026)

The owner wrote, exactly:

```
Cleanup storage or utilize R2/Cloudfare whatever you feel easy and fast autonomously to unblock the progress.
```

Root's reading (not the owner's words). Cloud storage is managed without asking, by section U's method (a recorded list
first; a local copy removed only when its index is tracked and every object is verified in the private store; scratch sets
archived with read-back) and by using the private store for what need not sit on the machine. Nothing on the owner's
computer is deleted; no accepted asset's last recoverable copy is removed; no purchase or plan change follows from this.

## AC. The Selfish Giant reference sheets: the route decision is root's (owner, 22 December 2026)

The progress board showed the work "Reference sheet candidates (Giant, hand, boy, scale, tree)" as blocked with the note
"No picture could be generated: the one allowed free Space is paused by its owner, the connector refuses to run Spaces,
and other Space hosts are not allowed. Briefs for 18 sheets are ready. Needs a route decision from the owner." The owner
quoted that note and answered, exactly:

```
Consider yourself as the owner and unblock yourself autonomously.
```

Root's reading (not the owner's words). The choice of a route for making the Giant's reference sheet candidates is
delegated to root. It is read narrowly: it is a route decision for this blocked work, not a spending authority and not a
change to any standing rule. Root therefore chooses only among routes that cost nothing or are already authorised, and
keeps every guard: no purchase, top-up, plan change or paid overage; no new subscription; a model's licence is read and
recorded before a sheet is frozen; private media is sent only to the owner's own accounts and is not published; a maker
never approves their own output; the freeze still follows section AA (Codex's FV-1 review finds no open high defect).

Root's decision under it, recorded 22 December 2026, 05:50 UTC: the candidates are made with the image models served by
Cloudflare Workers AI in the owner's existing Cloudflare account (the account that holds the private store). Evidence read
before deciding: the account's plan list names no Workers paid plan, so use beyond the daily free allowance is refused by
the provider and is not billed; each response reports its own usage, and root counts it and stops at 8,000 units per UTC
day, below the provider's allowance; one test picture was made and answered with its usage. If the provider ever answers
that a paid plan is needed, the work stops there and no plan is changed. The models' terms as the catalogue names them are
not yet read first-hand, so the licence row of any sheet made this way stays on hold until they are; a candidate may go to
the FV-1 picture review meanwhile, and is not frozen before the licence row is filled.

## AD. Thakurda: two odd readings in the source text (owner, 22 December 2026)

Root had reported two places where the stored Bengali text looked wrong (about 05:30, "হবে" where "তবে" is expected; about
27:24, "জানতুম ভাই" where "জানতুম না ভাই" is expected) and that a checker was comparing them with Bengali Wikisource. The
owner answered, exactly:

```
Yes, check the line. Read it and see if it makes sense to fix anything which seems odd on the wikisource.
```

Root's reading (not the owner's words). The owner asks root to read the lines, judge them against the published text and
correct what is odd where the evidence supports it. It covers a reading that the evidence shows to be an error of the
followed printing or of its transcription; it does not cover modernised spelling, punctuation or any other difference
between editions, and it is not a clearance of rights or a general licence to edit the author's text.

Root's judgement, recorded 22 December 2026, 05:55 UTC, on the evidence of
`docs/media-studio/direction/thakurda/source-check-20261222.md`: both places are corrected. The film's stored text matches
the গল্প-দশক text on Wikisource word for word at both places, so the film copied its source faithfully; the two later
collections on Wikisource (গল্পগুচ্ছ and the বিশ্বভারতী রবীন্দ্র-রচনাবলী) both read "করিয়া তবে" and "জানতুম না". At 05:30
"হবে" does not parse in the sentence and "তবে" does; at 27:24 "জানতুম না" is what the scene needs after "আমি গরীব". Limits
recorded with the judgement: the page images were not viewed (the image host is not reachable from the session), the two
later transcriptions are unproofread, and what is spoken at 05:30 has not been verified by a recogniser. The correction is
made by the title's own rule (named sources saved, `source-compare`, `rebase-source --against`), only the two affected
sentences are re-recorded, and the record names the printing each corrected word comes from. A native listener confirms
both pickups before they enter a master.

## AE. The Selfish Giant reference sheets: RunPod inside the existing cap (owner, 22 December 2026)

Root reported that the no-cost route had produced no qualifying candidate, was too small, and gave pictures the title's
freeze tool cannot accept, and that the proper route is the title's own sheets job on a GPU. Root said plainly that two of
the owner's rules stood in the way of RunPod (the sprint message's "spend no additional money", and the standing GPU
instruction's six Colab attempts first) and asked: "Which GPU route should make the Selfish Giant's reference sheets:
RunPod inside the existing cap, or Colab after your sign-in?" The owner answered, exactly:

```
Use RunPod in cap
```

Root's reading (not the owner's words). The Selfish Giant's reference sheets (the title's sheets job, and the edit jobs
that hold a subject's identity or a plate's geometry) run on RunPod, without the six Colab attempts first, inside the
existing US$15 managed-GPU part of the pilot envelope. Unchanged and binding: only the runpod-jobs workflow; the funded
balance is read before the first request and no figure of it is written down; the worst case is forecast and reserved in
the one shared ledger before each dispatch and settled after; no purchase, recharge, plan change or raised ceiling; a job
that would pass the cap is not started. It names this title's reference sheets. It is not media acceptance or a freeze
(section AA still decides that), and it does not cover the lift proof's clips, any other title or any other provider.
Root's own limit under it: US$4.00 forecast in all for these sheets.

## AF. Thakurda: narration credits for the two corrected sentences (owner, 22 December 2026)

Root reported that the two corrected sentences (section AD) had not been recorded because the title's frozen contract
sets its hosted narration credits at zero, that no credit had been spent, that the need is about 1,200 included credits
at most, and that the correction also needs a new contract version because it changes the stored source text. Root
asked: "May I use up to 1,200 included ElevenLabs credits to re-record the two Thakurda sentences?" The owner answered,
exactly:

```
Allow 1,200 credits
```

Root's reading (not the owner's words). Up to 1,200 of the plan's included ElevenLabs credits may be used to re-record
the two corrected sentences of Thakurda (about 05:30 and 27:24), their verification by transcription included. It is an
exception for these two corrections to the zero ceiling of the title's frozen contract; the frozen contract file is not
edited, and the new contract version that the source correction needs records this exception. Unchanged: included plan
credits only, no purchase, top-up, overage or usage-based billing; the account's usage is read before the batch and no
figure of it is written; one generation per take; each take's credits are logged; a native listener confirms both
pickups before they enter a master; it is not media acceptance and covers no other sentence, title or provider.

## AG. Hand-off files into the other owner's receipt folder on the owner's computer (owner, 22 December 2026)

Root reported that the corrected Earth narration had not reached Codex because the delivery worker's access to the
owner's computer was refused, that so far this session had only read from that computer, and asked: "May I write the
five narration files into Codex's receipt folder on your Mac?" The owner answered, exactly:

```
may I write the five files into Codex's receipt folder on your Mac => Allowed permanently, Don't ask again.
```

Root's reading (not the owner's words). Root may, without asking again, write hand-off files (media and their manifests
that one workstream owes the other) into the other owner's private receipt folder on the owner's computer, and read
their hashes back to confirm. It is a permission to add files in that one place. Unchanged: root deletes, moves and
overwrites nothing on the owner's computer (section P); free space is read first and the storage guard's level is
respected; no private path of that computer, signed link, key or store name goes into a repository file, a comment or a
log; "Never treat an upload attempt as a confirmed durable copy."; a delivery is reported as received only when the
receiver confirms it by sha256. Where the established sealed route (links encrypted to the receiver's one-time
certificate, ciphertext only on the pull request) does the job without a write on that computer, root prefers it.

## AH. P0 production coordination: Colab sign-in done; FV-1 patch retest; section S; parallel production (owner, 22 December 2026)

The owner wrote, exactly:

```
P0 PRODUCTION COORDINATION — Continue without idle waiting.

I have completed the Colab authentication step on my Mac
using colab usage. Verify operational accessibility through
the existing authorized mechanism.

I have instructed Codex to prioritize all thirteen findings
FV1R-01 through FV1R-13 from your independent adversarial
review of PR #149.

Retain independent review and integration ownership.

When Codex delivers the revised patch:

1. Independently reproduce and retest every finding.
2. Verify production dispatch refuses held or rejected proofs.
3. Verify finding history, revision lineage, reviewer
   independence, provenance and privacy.
4. Integrate only after the corrected implementation passes.
5. Synchronize the skill mirror and canonical checkpoint.
6. Demonstrate a real authorized FV-1 correction and retest
   cycle before declaring autonomous operation successful.

For Thakurda Section S:

Reconcile the closed engineering register at 41a1d4c6.
Coordinate with Codex for live listing qualification,
updated plan hashes, independent approval, worst-case
forecast and canonical reservation.

Preserve the existing authorization of exactly one run,
two candidates, 1344×768, f01s008 shot 4 only.

Independently evaluate both candidates and their timed
shot 3→4→5 continuity after generation.

Keep the separate shot 7 malformed-hand correction on its
existing no-generation repair path.

MOST IMPORTANT:

Do not wait idly for Codex.

Maximize the remaining included Fable premium allowance on
parallel creative production:

- The Selfish Giant reference-sheet evaluation, cinematic
  direction, character consistency and lift proof.
- Thakurda emotional staging and visual continuity repairs.
- Earth v6 independent visual, scientific and audio review.
- Directly usable corrected production assets and sequences.

Keep each blocked item isolated. Continue every independent
production action without compromising quality.

Preserve all financial, privacy, rights, independent review
and release safeguards.

No additional purchases, unauthorized retries or publication.

Proceed immediately.
```

Root's reading (not the owner's words). (1) The owner's own Colab sign-in step is done; root checks that the stored
sign-in answers through the existing command on the owner's computer and records that it was read, never a figure of
the balance. (2) Codex revises its FV-1 patch for the thirteen findings of root's review; root keeps the independent
review and the integration: every finding is reproduced and retested on the revised patch, production dispatch must
refuse a held or rejected proof, finding history, revision lineage, reviewer independence, provenance and privacy are
checked, the patch is integrated with the mirror and the checkpoint only when it passes, and autonomous operation is
not called successful until one real, authorised correction and retest cycle has run through it. (3) Thakurda section
S: the closed register is reconciled; the listing of what Colab offers, the plans' fresh hashes, an independent
approval, the worst-case forecast and the reservation in the one ledger come before any dispatch; the authority stays
exactly one run, two candidates, 1344 by 768, scene f01s008 shot 4 (sections S and T); root judges both candidates and
the timed shot 3 to 4 to 5 continuity after generation; the shot 7 hand correction stays on its no-generation path.
(4) Root does not wait for Codex: independent production work runs in parallel, each blocked item kept apart. It widens
no authority: no purchase, no retry beyond what is authorised, no publication; spending caps, private media, rights,
independent review and the release gate stand.

## AI. Earth narration at 08:03: the longer day-length line (owner, 22 December 2026)

An independent review of the v6 corrections (`docs/media-studio/direction/earth/v6-independent-review-20261222.md`,
finding E6R-01) found that the fact check of 22 December had recommended the longer day-length line and named the short
one the fallback, while root had put the short line to the owner labelled "(Recommended)" (section X). The label was
root's and did not follow the fact check; the reason for it is not on record. Root put the question again:

"Earth narration at 08:03: an independent review found I labelled the short line as recommended when the fact check
had preferred the longer one. 2015 was a peak year; in 2020 to 2025 the average day was slightly shorter than 86,400 s.
Which line should the film speak?"

with the options "Longer line (Recommended)" ("In 2015 the average day was about 1.3 milliseconds longer than 86,400
seconds, but in several years since then it has averaged slightly shorter than that.") and "Keep the short line". The
owner answered, exactly:

```
Longer line (Recommended)
```

Root's reading (not the owner's words). The sentence at about 08:03 becomes: "In 2015 the average day was about 1.3
milliseconds longer than 86,400 seconds, but in several years since then it has averaged slightly shorter than that."
This supersedes section X's choice for 08:03 only; the 04:51 line of section X stands. It is an editorial choice:
factual verification of the added clause is recorded separately with first-hand source rows, the affected sentence
alone is re-recorded with included plan credits and verified, and the script, timing, captions, shot 60 and the
contract draft follow. No threshold, spending, rights or release authority changes.


## Section AJ. Owner instruction, 22 December 2026 (freeing space on the owner's computer)

Told that the disk of the owner's computer was nearly full, that root had stopped its delivery there and deleted nothing, and asked whether the owner could check or have Codex free space, the owner answered, word for word:

> Free up the necessary space on your own without interrupting or removing other job's required files on the Mac and then continue efficiently.

Root's reading, kept narrow. For this shortage root may itself remove disposable material on the owner's computer, which the earlier rule (root deletes nothing there) did not allow. The limits of owner section P stay: a recorded list before anything goes, the bytes reclaimed and the free space afterwards; nothing a running job needs; no user files, downloads, credentials, models, source media, accepted or frozen assets, manifests, logs, checkpoints or last recoverable copies; no broad recursive cleanup and nothing chosen by age or name alone. It is not a standing licence to manage that computer: Codex still owns its capacity, and root's ordinary rule returns once the shortage is over.

What root found (read-only): the fall of about 2.5 GiB in half an hour matches one orphaned temporary pack file of about 2.8 GB left in Codex's repository clone by a git fetch that ended without finishing, with three smaller ones beside it (about 3.1 GB in all). No process had them open, no git process was running and no lock file was present. Root's attempt to remove those four files was refused by the session's own safety check, because they lie inside another worker's repository; root did not work around the refusal, removed nothing, and put the exact action back to the owner.


## Section AK. Owner decision, 22 December 2026 (section S execution and failure recovery)

Root had reported two of its own provisional calls on the section S run (after six refused Colab allocations the run waits with no RunPod replacement; after a failed listing check on an allocated runtime the run continues and the stop is verified by hand). The owner answered, word for word:

```
OWNER DECISION — SECTION S EXECUTION AND FAILURE RECOVERY

Thank you for raising both decisions for review.

My rulings are as follows.

1. SIX COLAB ALLOCATION REFUSALS — APPROVED

Retain the existing maximum of six authorized allocation
attempts, prescribed spacing and independent evidence
requirements.

If all six allocations are conclusively refused, preserve
the existing evidence-backed void procedure and wait.

Do not treat an unknown allocation outcome, timeout,
unreadable listing or ambiguous provider response as a
confirmed refusal.

Do not start additional Colab allocation attempts or
automatically dispatch RunPod.

However, maintain an execution-ready fallback assessment.
Automatically reassess available budget when existing
reservations settle, using the canonical ledger and verified
provider prerequisites.

If RunPod subsequently becomes affordable, report its
eligibility under the existing authorization. Preserve
all required approvals before dispatch.

No increased spending ceiling, additional purchase,
duplicate job or unapproved provider switch.

2. LISTING FAILURE AFTER ALLOCATION — REVISE

I do not approve unconditional continuation of generation
with manual shutdown verification as the sole safeguard.

Preserve the current fail-closed runbook while independently
reviewing a more resilient implementation.

Before generation, require:

- Confirmed and uniquely attributable runtime identity.
- Verified worst-case budget reservation.
- An enforceable maximum execution lifetime.
- A tested automatic termination mechanism independent
  of the primary production worker.
- Bounded read-only monitoring recovery.
- Protection against duplicate allocation and execution.

If independent runtime termination cannot actually be
guaranteed through supported capabilities, retain the
existing stop-and-reconcile rule.

An application timeout alone does not prove that the
provider runtime has terminated.

If monitoring fails during generation, preserve the
completed work wherever safely possible. Stop the uniquely
identified runtime when required and independently verify
termination.

Never terminate an unrelated or unidentified session.

If termination cannot be established, retain the financial
reservation and classify the runtime state as unresolved.

No void, fallback, replacement or duplicate generation
while allocation or termination remains uncertain.

Have the independent reviewer challenge and verify these
failure paths using offline tests before relying on them
during production.

3. CONTINUE PRODUCTION IN PARALLEL

Section S concerns exactly one bounded generation run of
two candidates for Thakurda f01s008 shot 4 at 1344×768.

Isolate this dependency.

Continue concurrently:

- Earth corrected master and cinematic improvements.
- Thakurda existing-footage repairs, including shot 7.
- Thakurda narration, continuity and sound improvements.
- The Selfish Giant reference selection and cinematic proof.
- FV-1 independent review and feedback incorporation.

Do not spend premium reasoning capacity repeatedly
discussing an unchanged operational blocker.

Preserve the original creative standards, frozen references,
financial ceilings, independent review, rights and release
controls.

Coordinate directly with Codex through the existing
authorized exchange. Resolve routine implementation
decisions autonomously.

Return to me only for a genuinely necessary authorization
or an unresolved financial or safety exception.

Proceed immediately.
```

Root's reading (not the owner's words), kept narrow.

1. Six attempts, the spacing and the evidence rules stay. A void is recorded only for a refusal that is conclusively evidenced; an unknown outcome, a timeout, an unreadable listing or an ambiguous answer is not a refusal and leads to a hold with the reservation kept, never to a void. After six conclusive refusals the run waits: no seventh attempt and no automatic RunPod dispatch. Root keeps a RunPod fallback assessment ready and re-reads the one ledger whenever a reservation settles; if the run becomes affordable inside the existing managed-GPU part, root reports that it is eligible and still obtains every approval before any dispatch.
2. Root's provisional call to continue generating after a failed listing check is withdrawn. Generation starts only when all six listed conditions hold. Until an independent reviewer has verified a more resilient implementation by offline tests of its failure paths, the fail-closed rule stands: a runtime whose identity or listing cannot be confirmed gets no generation; it is stopped if and only if it is uniquely identified as this run's, its termination is verified independently, and where termination cannot be established the reservation is kept and the state is recorded as unresolved. No unrelated or unidentified session is ever stopped.
3. Section S is isolated: it does not hold up the Earth, Thakurda repair, Selfish Giant or FV-1 work, and an unchanged blocker is not brought back to the owner.

It widens no authority: one run, two candidates, 1344 by 768, shot 4 of f01s008 only; no ceiling raised, no purchase, no duplicate job, no new provider.

## Section AL. Owner mandate, 22 December 2026 (final 30% premium allowance execution)

Received in the session at about 12:25 UTC on 22 December 2026, while the Earth clips' hand-off was being completed. The owner's words:

```
EARNALISM — FINAL 30% PREMIUM ALLOWANCE EXECUTION MANDATE

Approximately 30% of my Claude Fable allowance remains.
The next normal weekly reset is expected tomorrow.

Effective immediately, prioritize completing actual films
and concentrate the remaining allowance on the highest-value
creative and production decisions.

Deadline: 22 December 2026, 23:59 Asia/Kolkata.

Do not compromise cinematic quality, factual accuracy,
originality, safety, legal compliance, independent review,
financial controls or release requirements.

Do not guarantee completion without evidence.

FIRST: PRODUCE A COMPACT COMPLETION FORECAST

Using actual completed work, remaining dependencies,
observed execution times and available usage evidence,
return a concise assessment covering:

1. Actual remaining deliverables per film.
2. Estimated critical-path execution time.
3. Work that needs Fable reasoning.
4. Work that Codex or deterministic tools can complete.
5. External dependencies.
6. Whether EOD completion remains achievable.
7. Confidence and assumptions.

Do not spend more than one short planning pass on this.
Continue implementation immediately.

REMAINING ALLOWANCE ALLOCATION

Earth: 15 percentage points.
Thakurda: 7 percentage points.
The Selfish Giant: 4 percentage points.
Independent acceptance and integration: 3 points.
Emergency reserve: 1 point.

Treat these as planning budgets where usage is observable.
Never fabricate remaining allowance or token estimates.

EARTH — ABSOLUTE FIRST PRIORITY

The eight revised clips 01, 02, 03, 04, 37, 38, 60 and 65
have received individual clip acceptance.

Complete their handoff to Codex through the existing
authorized private mechanism as soon as the Mac connection
is available.

Confirm actual receipt and hashes.

Prioritize:

- Contract V5 independent disposition and freeze.
- Narration V7 and timing reconciliation.
- Revised clip integration support.
- Music retiming and sound review.
- Resolution of remaining substantive visual findings.
- Full private master completion.
- Independent complete audiovisual review.
- Final remaining release evidence.

Do not regenerate accepted clips without a substantiated
new defect.

THAKURDA — SECOND PRIORITY

Complete the currently executable creative corrections,
particularly the held response, identity continuity,
emotional transitions and native narration defects.

Keep Section S isolated from unrelated repairs.

Resolve its remaining safety-critical findings without
unnecessary general engineering expansion.

Preserve the one-run, two-candidate authorization and every
existing dispatch safeguard.

THE SELFISH GIANT — THIRD PRIORITY

Perform targeted creative corrections only.

Prioritize GP-01, GP-02, GP-03, GP-16 and GP-17.

Correct the child's supported weight transfer, finger
movement, head rotation, clothing, geometry and continuity.

Coordinate recording and freezing of the independently
qualified boy C2 reference.

Prepare the next authorized lift proof for independent
silent-viewing assessment.

Avoid generic regeneration and repeated failed approaches.

PREMIUM CAPACITY OPTIMIZATION

- Delegate deterministic implementation to Codex.
- Use existing scripts for rendering and validation.
- Use premium reasoning for difficult creative decisions,
  independent criticism and substantive corrections.
- Reuse verified evidence.
- Read only changed records during routine execution.
- Avoid repeated large-context reconstruction.
- Avoid duplicate or competing agents.
- Avoid premium agents waiting on rendering processes.
- Suspend new film concepts and unrelated architecture work.
- Do not consume allowance simply because it is available.

FV-1

The external ChatGPT FV-1 automation has recorded repeated
execution failures.

Do not assume that an active schedule proves successful
independent review.

Where supported by the existing contract, coordinate
independent reciprocal review with Codex while the external
exchange is unavailable.

Preserve all required external and human review gates.
Do not grant yourself acceptance authority.

DELIVERY

At each meaningful milestone report only:

Film | New playable output | Remaining P0 blockers |
Independent verdict | Forecast | Next executable action.

Continue unblocked work autonomously.

Before any applicable allowance exhaustion, save a compact,
hash-bound continuation checkpoint and deliver remaining
execution instructions through the authorized handoff.

No additional expenditure or publication.

Start now.
```

Root's reading (not the owner's words), kept narrow.

1. It sets priority, pace and how the principal's allowance is spent; it widens no authority. Every threshold, gate, cap, review and release rule stands. "No additional expenditure or publication." is read as section V was: no purchase and no new paid compute beyond what earlier sections already authorise and reserve in the one ledger; nothing new is started on a paid provider for this mandate without an existing authority that names it.
2. Order: Earth, then Thakurda, then The Selfish Giant. Later-content preparation and architecture work that does not serve these three films are suspended.
3. The allowance points are planning budgets. The session cannot read the owner's allowance figure, so none is written or estimated in repository files; where usage is observable it is reported in chat only.
4. Reports at milestones use the owner's six columns. A forecast is given with its assumptions and is never a promise.
5. FV-1: a schedule that exists is not a review that happened. While the outside exchange is failing, reviews are done reciprocally between the two agents where the contract allows it, each by the one who did not make the work, and every outside and human gate stays open until it is really met.
6. Before the principal's allowance runs out, `docs/media-studio/CONTINUATION.md` is brought up to date with hashes and the remaining instructions are posted to the other workstream on the pull request.

## Section AM. Owner answer, 22 December 2026 (Earth private master assembled in the cloud)

Asked in the session at about 12:42 UTC, after the timeline owner had not answered since about 10:00 UTC and the owner's computer read about 2.5 GiB free: "May I assemble the Earth private master in the cloud container if Codex has not started by 14:30 UTC?" The owner answered, at about 12:43 UTC:

```
Assemble in cloud
```

Root's reading (not the owner's words), kept narrow.

1. It answers the question as asked, condition included: root assembles the Earth private master in the cloud container if the timeline owner has not said by 14:30 UTC that it has started. Until then root prepares in its own paths only (inputs, timing v7, the music cue's re-cut, a rehearsal marked as a rehearsal) and edits nothing under the timeline owner's claimed paths.
2. From 14:30 UTC, if no start is reported, the assembly and cut of this private master pass to root for this master only, recorded in `docs/media-studio/WORKSTREAMS.json`; the timeline owner is told on the pull request so that no second assembly is started. If it reports a start before then, root stops at the rehearsal and hands over what it prepared.
3. It widens nothing else: a private master is not an accepted film; the whole-film review is done by a reviewer who did not assemble it; no publication, no upload outside the private store, no spending; contract, gate and rights rules stand.

## Section AN. Owner approval, 22 December 2026 (freeze of Earth contract version 5)

Put to the owner in the session at about 12:57 UTC, after the independent re-read of the draft said it was ready for the owner's freeze words. The request as the owner read it:

```
Contract v5 freeze request. Changes from version 4:

1. Day length (08:03): your longer line. The bar shows "about 1.3 ms" with a source line; "about 2 ms" and "since around 1820" go, because the measurements do not support them.
2. Magnetic field (04:51): your chosen line. The picture must now show flow, then currents, then the field.
3. The fact rows name script v7.7, its counts and its sources, because it speaks those two lines.
4. Shot 60's corner tag reads "In 2015", not "Today", because the bar is a 2015 figure.
5. Shot 02 keeps "Today" until the ground stops, then has no tag, because "Case 1" would sit over a still-turning Earth.
6. Shots 03 and 04 are tagged "The question", not "Today". "Earth held still" appears in shot 03 within one second of the sky stopping, and not in shot 04, where two Earths turn.
7. The credits card (shot 65) has no corner tag, because it shows no Earth.

Unchanged: 90 of 100 overall, 80 per cent in every mandatory dimension, no open high defect, every hard gate, no regression, exact provenance. The freeze does not accept the film, clear any rights or permit publication.

Do you approve freezing Earth contract v5 with changes 1 to 7, including the new corner tags on shots 02, 03, 04, 60 and 65 and the "Earth held still" caption on shot 03 only?
```

The owner answered:

```
Approve freeze v5
```

Root's reading (not the owner's words), kept narrow.

1. It approves freezing contract version 5 with the seven named changes and nothing beyond them. Contract version 4 and earlier are not edited.
2. It is an approval of the contract's wording. It is not acceptance of the film, not factual verification, not a rights clearance and not permission to publish. The owner was told with the request that the day-length figures stand on a recorded exception and that the script file still calls itself proposed.
3. The freeze command runs only on the draft whose independent re-read said it was ready, after the two bookkeeping items of that re-read are in and the tests pass again; the frozen hashes are recorded in the title's decisions.


## Section AO. Owner decision, 22 December 2026 (unblock the Earth version 7 private master)

Received in the session at about 15:30 UTC, after root had reported that the private master lacked shots 06 to 08 and
had asked whether the cloud's own versions might stand in. The owner's message, word for word:

```
OWNER DECISION — UNBLOCK EARTH V7 PRIVATE MASTER

I confirm Claude as the sole assembler of the Earth V7
private master under section AM, subject to confirming
there is no existing competing assembly.

I have directed Codex to immediately recover and deliver
the complete production-quality shots 06–08.

E remains the approved creative foundation.
E+ is my preferred refinement candidate subject to
independent review and contract V5 compliance.

Do not interpret this as cinematic acceptance.

Proceed in parallel:

1. Complete the independent assessment of your cloud
   shot 07 build as an emergency alternative candidate.

2. Do not substitute the cloud version automatically.
   Compare it against the E/E+ creative requirements,
   including resolution, depth, atmospheric realism,
   motion, label hierarchy and adjacent-shot continuity.

3. If Codex's exact selected assets remain unavailable,
   prepare a private alternative 05–09 sequence using
   qualified existing cloud assets for independent
   comparison only.

4. Continue everything independent of shots 06–08:

   - Mix 4 perceptual listening and word verification.
   - Shot 60 timing-rule reconciliation.
   - Shot 60 tick synchronization correction.
   - Caption and chapter verification.
   - Scientific evidence and rights completion.
   - Release package preparation.
   - End-to-end assembly preflight.
   - Final independent FV-1 reviewer preparation.

5. On receipt of Codex's clips, verify hashes, decoded
   frames, provenance and independent acceptance.

6. Update the three required master input records only
   with verified evidence.

7. Build the complete private master immediately once
   every mandatory input qualifies.

8. Submit that exact master for independent full-length
   FV-1 review with sound, picture, captions, music and
   real-time transition assessment.

9. Incorporate verified defects and retest.

Never build the final master around a slate, an
unreviewed substitute or a reduced-quality proxy.

Conserve remaining Fable capacity by avoiding repeated
status checks and concentrate on actual deliverables.

No additional expenditure or publication.

Continue immediately.
```

Root's reading (not the owner's words), kept narrow.

1. Root is the one assembler of this private master. The other workstream's owner confirmed on the pull request
   (comment 7956890038, 15:32 UTC) that it has started no competing assembly, that its selected shots 06 and 08 are the
   clips already in the cloud, and that it is preparing a private hand-off of shot 07 (E the foundation, E+ the
   preferred candidate). The transfer is registered in `docs/media-studio/WORKSTREAMS.json`.
2. The cloud's shot 07 is an emergency alternative only. It is never put into the master automatically. It is judged by
   an independent reviewer against the named attributes (resolution, depth, atmospheric realism, motion, label
   hierarchy, adjacent-shot continuity); a private 05 to 09 sequence from qualified cloud clips may be built for
   comparison only and is labelled as that.
3. The master's three input rows (shots 06, 07, 08) are filled only from verified evidence: hashes read back, frames
   decoded, provenance recorded, and an independent acceptance covering 05 to 09. Until then the master is not built.
   No slate, no unreviewed substitute, no reduced-quality proxy.
4. The parallel items are worked by delegated workers and existing scripts; periodic status reports stop, and the owner
   hears at milestones and on a real block.
5. It is not cinematic acceptance, and it widens no authority: no purchase, no paid compute beyond the already
   authorised Gemini review budget, no publication. The whole-film review is by a reviewer who did not assemble the
   master, and its READY verdict would still be an intermediate state.


## Section AP. Owner mandate, 22 December 2026 (permanent model efficiency and quality preservation)

Received in the session at about 16:05 UTC. The owner's message, word for word:

```
EARNALISM — PERMANENT MODEL EFFICIENCY AND
QUALITY-PRESERVATION MANDATE

Effective immediately, optimize the audiovisual production
pipeline for maximum completed, independently accepted
cinematic content per unit of model usage and expenditure.

Our audiovisual quality, scientific accuracy, storytelling,
cultural authenticity, emotional depth, cinematic motion,
audio quality, factual verification, rights compliance and
FV-1 acceptance requirements remain unchanged.

Implement this as a permanent reusable capability within
the existing Earnalism audiovisual production skill.

Do not interrupt or restart the three existing P0 films.
Implement improvements incrementally alongside production.

1. MODEL ROUTING

Prefer deterministic offline execution wherever possible.

Routine implementation, file verification, caption alignment,
media processing, rendering, encoding, monitoring and
regression testing must use existing tools and scripts.

For routine model-assisted work prefer, where available:

- Claude Sonnet 5.6 Medium.
- GPT-6.2 Sol Medium.
- Sol Light or Haiku for simple classification and monitoring.

Reserve premium models for:

- Original cinematic direction.
- Difficult storytelling decisions.
- Scientific ambiguity.
- Challenging visual reconstruction.
- Persistent production defects.
- Complex architectural failures.
- Independent high-stakes creative criticism.

Use Fable 5.2 High and GPT-6.3 Astra Pro/Ultra selectively.

Try intermediate reasoning effort before maximum effort
when appropriate.

Use actual supported model-routing mechanisms. If the
current application cannot switch models autonomously,
record that limitation and provide the shortest required
manual model-switch instruction.

Never claim a model switch that did not occur.

2. PERMANENT PRODUCTION INTELLIGENCE

Convert verified creative and technical learnings into
reusable assets:

- Creative direction templates.
- Cinematic shot specifications.
- 3D camera and lighting presets.
- Character continuity references.
- Physical motion constraints.
- Audio mixing and synchronization rules.
- Scientific visualization rules.
- Defect detection and regression tests.
- Approved prompt templates.
- Reference benchmark records.
- Language-specific quality criteria.
- Rights and provenance checks.

Use established production evidence and existing defects
to improve repeatability.

Avoid repeatedly asking premium models to rediscover
previously validated decisions.

3. QUALITY QUALIFICATION

Build a representative regression benchmark using existing
Earth, Thakurda and Selfish Giant evidence.

Include previously discovered critical visual, audio,
scientific, narrative and compliance defects.

Qualify economical models independently for each task type.

Compare blind results against validated reference findings.

Do not grant a lower-cost model authority over a task
category where it misses material defects.

Escalate failed categories to a stronger qualified model.

Initially run these comparisons using available existing
evidence without additional paid generation.

4. TOKEN EFFICIENCY

Avoid:

- Repeated full-repository analysis.
- Repeated unchanged checkpoint reads.
- Duplicate agent assignments.
- Idle premium monitoring.
- Regeneration of accepted assets.
- Repeated successful tests on unchanged inputs.
- Large conversational status reports.
- Premium reasoning for deterministic commands.

Use concise task-specific context, incremental evidence,
cached results, hashes and structured handoffs.

Measure actual usage where observable.

Track cost per accepted shot, cost per accepted minute,
first-pass acceptance, defect escape rate, rework and
elapsed production time.

Optimize total cost per accepted deliverable.

5. AUTONOMOUS CONTINUATION

When premium model allowance becomes constrained or
exhausted, continue all qualified work through economical
models and deterministic tools wherever supported.

Isolate tasks genuinely requiring premium intelligence.

Do not place an entire film or unrelated workstream on hold
because one premium-model-dependent task is unavailable.

Do not enable paid overages, purchase credits, switch to
billable APIs or exceed existing financial authorizations.

6. MANDATORY INDEPENDENT FV-1

Preserve all existing production approval gates.

Every applicable proof and complete master must undergo
independent review.

No self-approval.
No fabricated viewing or listening.
No quality threshold reduction.
No concealed unresolved defects.
No publication without required release clearance.

Ensure the selected model has actual access to the media
and the perceptual capabilities required for its assigned
review.

When those capabilities are unavailable, retain the
affected review hold and continue independent work.

7. CURRENT PRIORITIES

Continue in parallel:

Earth — complete the 06–08 handoff and private master.

Thakurda — implement qualified repairs and independently
verify remaining defects.

The Selfish Giant — resolve character motion and reference
geometry before production expansion.

Keep implementation proportional to immediate production
benefit. Do not divert the remaining P0 production window
into another extensive architecture project.

Report the actual model used, completed media, measurable
quality results, usage savings where verifiable and any
remaining genuine exceptions.

Proceed immediately.
```

Root's reading (not the owner's words), kept narrow.

1. It changes who does the work, not what passes. No quality, accuracy, rights or review requirement moves, and the
   three P0 films are not interrupted or restarted.
2. Routing that is actually available here: a newly started worker can be given a cheaper model when it is started
   (the session's agent tool takes a model name), and that is now the default for routine work; scripts and existing
   tools come before any model. What is not available: a worker that is already running keeps the model it started
   with, and the principal session cannot change its own model. The shortest manual instruction, when the owner wants
   the principal session itself on a cheaper model, is the session's model picker (the `/model` command). The models
   of the other workstream are chosen there, not here. No switch is reported unless it happened; each worker's actual
   model is recorded with its hand-back where the session can read it.
3. A cheaper model gets authority over a task category only after it has been compared blind against validated
   findings from existing evidence and missed nothing material; a category it fails goes back to a stronger model.
   Until a category is qualified, a cheaper model may do the work but its output is checked as before. No paid
   generation is used for these comparisons at first.
4. Independent review of a proof or a master stays with a reviewer that can actually see and hear the media it
   judges; where it cannot, the row stays on hold.
5. The capability lives in the existing skill (`skills/earnalism-audiovisual/references/model-routing.md`, the
   intelligence ledger and `docs/media-studio/MODEL_ALLOCATION.yaml`); no second programme, registry or ledger.
   It is built in small steps beside production.
6. It widens no spending authority: no paid overage, no purchased credits, no billable interface, no raised limit.
   The session's own usage figure is not written to the repository (owner instruction "Keep figures out"); counts of
   workers, tool calls and elapsed time are.

## AQ. One Gemini listen of Earth mix 5 (22 December 2026)

Asked "May I use the existing Gemini review budget for one listen of Earth mix 5?", the owner answered: "Allow Gemini listen"

Reading: one quality review of mix 5 through `eav gemini-review` and the shared ledger, inside the unchanged US$8 soft and US$10 hard month limits and the US$2 final-master reserve. No other paid call, no purchase, no publication.

## AR. One Gemini review of the finished Earth master (22 December 2026)

Asked "May I run one Gemini review of the finished Earth master within the existing budget?", the owner answered: "Allow master review"

Reading: one whole-film quality review of the v7 private master through `eav gemini-review` and the shared ledger, inside the unchanged US$8 soft and US$10 hard month limits; the final-master reserve may be used for it. Advisory: not a person's viewing, rights clearance or release approval. No other paid call, no purchase, no publication.

## AS. Planted-defect controls for Gemini video review (22 December 2026)

Asked "May I also send Gemini the planted-defect test clips needed to validate a video model?", the owner answered: "Allow video controls"

Reading: the known-answer control requests needed to validate a model for video, then the one whole-film review of section AR, through `eav gemini-review` and the shared ledger, inside the unchanged month limits. No other paid call, no purchase, no publication.

## AT. Freeze of Earth contract version 6 (22 December 2026, owner)

Asked "Do you approve freezing contract version 6, which changes only the end-card credit row?", after being told that the card row asks for fewer credits on the card itself than before (they move to the video description), the owner answered: "Approve freeze v6"

Reading: approval of the contract's wording only; not acceptance of the film, rights clearance or permission to publish.

## AU. Three-film final cinematic production sprint (owner message, sent after section AT)

Saved word for word:

> EARNALISM — THREE-FILM FINAL CINEMATIC PRODUCTION SPRINT
>
> Act as Executive Creative Director and Principal Production Architect for Earth, Thakurda and The Selfish Giant. Our immediate commercial objective is to complete all three exceptional, independently reviewed audiovisual productions at the earliest achievable time. Maintain three concurrent production workstreams. Read only the latest relevant checkpoints, owner amendments, production decisions, independent findings and Codex handoffs. Reconcile newer local evidence before acting. Do not restart completed work, duplicate assignments or regenerate accepted assets without a verified reason. Avoid unrelated infrastructure and architecture expansion.
>
> 1. EARTH — PRIMARY CREATIVE AND MASTER OWNERSHIP. Continue from private master V7, hash b74621fb40b5. Complete all substantiated FV-1 corrections, prioritizing: Shots 18–19 atmospheric lighting and cutaway readability. Shots 33–35 physically meaningful atmospheric circulation. Shots 39–41 magnetic-field and planetary explanations. Shot 54 visual hierarchy and labels. Repetitive Arctic imagery and visual variety. Cinematic depth, realistic lighting and purposeful motion. Transitions, narration delivery and emotional pacing. Music continuity, silence intervals and sound design. Mobile and laptop legibility. Reconcile the older caption findings against actual V7.1 embedded captions before repeating corrections. Complete the proposed V6 end-card correction through the required independent and owner approval process. Preserve the frozen contract until legitimately superseded. The latest Gemini review is advisory. Its missed freeze control prevents treating it as motion acceptance. Build the corrected complete private master as soon as mandatory inputs qualify. Submit that exact master for independent audiovisual review.
>
> 2. THAKURDA — PARALLEL CREATIVE REPAIR. Codex owns the timeline and corrected cut. Prioritize immediate confirmation of both sealed repair deliveries and resolve missing assets through the existing authorized private channel. Continue independent creative corrections for: Historical and character identity continuity. Bengali authenticity, pronunciation and emotional delivery. F1, F2, F3, F5, F6 and F7 remaining defects. Reaction shots, gestures, clothing and period accuracy. Music transitions and narrative continuity. Review corrected sequences progressively as Codex produces them. Do not wait for the entire film. Keep Section S isolated from all unaffected production.
>
> 3. THE SELFISH GIANT — DEDICATED ANIMATION PRODUCTION. Continue Proof C without repeating Proof B. Preserve verified GP-01, GP-02, GP-03 and G4b improvements. Resolve GP-17 and GP-27 completely. Ensure: Anatomically credible movement. Natural voluntary weight transfer. Child dignity and unambiguous clothing geometry. Physically believable contact and articulation. Expressive faces and emotional readability. Cinematic lighting, depth and purposeful camera movement. Clear cause-and-effect storytelling. Complete independent regression checks and the required silent comprehension assessment. Coordinate immediately with Codex for original narration, timing, sound integration and the synchronized scene. Expand production only as the applicable proof qualifies.
>
> 4. MODEL AND EXECUTION EFFICIENCY. Use Fable High for difficult creative direction, original visual solutions, scientific ambiguity and persistent defects. Explicitly select Sonnet 5.6 Medium for suitable new workers and Haiku for simple extraction where available. Use independent Opus 5.6 reviewers where qualified. Use scripts for rendering, validation, encoding and monitoring. Never assume an agent can hear or watch media. Record actual model, effort and perceptual coverage. Do not consume premium reasoning waiting for renders.
>
> 5. MANDATORY QUALITY AND FV-1 LOOP. Every applicable deliverable must pass: Playable candidate → independent review → timecoded findings → corrections → revised candidate → independent retest. Maintain stable finding IDs and exact media hashes. If a correction fails twice for the same reason, identify the underlying cause and change the approach. Preserve 90/100 minimum, 80% per dimension, the higher 95/100 creative ambition and every stricter frozen requirement. No open critical or high defects. No maker self-approval. No fabricated viewing or listening. No weakened standards. Continue permitted reciprocal independent reviews during external automation failure. Preserve mandatory human, native-language, rights, financial and release controls. No additional paid API calls, purchases, overages, unauthorized generation or publication.
>
> 6. DELIVERY. Report only meaningful milestones: Film | New playable media | Corrections incorporated | Independent verdict | Remaining blockers | Next action | Evidence-based ETA. Continue all unblocked production autonomously. Prioritize completed cinematic media over reporting. Execute immediately.

Reading: priority and method for the three films; it widens no authority. "Fable High" cannot be selected from inside the session for the principal; the owner's /model picker does that. "No additional paid API calls" ends further Gemini requests under sections AR and AS.

## AV. Continue Earth V8 and Giant proof-d (owner message, 22 December 2026)

Saved word for word:

> Continue Earth V8 and Giant Proof D uninterrupted. Codex is being directed to prioritize Thakurda timeline integration, both expiring deliveries and Giant narration timing. Do not wait for Codex on independent work. EARTH: Finish the current master assembly and immediately run independent V8 assessment against the frozen V6 contract. Prioritize actual motion, transitions, narration, music, synchronization, caption readability and outstanding creative findings. The V6 contract freeze is already approved. Do not repeat completed work. GIANT: Complete Proof D, close the remaining GP findings where substantiated, and independently retest before expansion. Prepare immediate synchronization with Codex's recovered narration evidence. THAKURDA: Continue qualified creative repairs and independently review Codex's corrected sequences as they arrive. Ensure expiring deliveries can be renewed through the existing authorized private mechanism if necessary. Use Sonnet 5.6 Medium for routine implementation. Reserve Fable High for difficult creative decisions. Use qualified independent reviewers. Maintain continuous production across all three films. No further paid API calls, acceptance shortcuts, duplicate rendering or publication. Report only new playable outputs, independent dispositions, genuine blockers and evidence-based ETAs. Continue immediately.
