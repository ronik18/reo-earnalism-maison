# Execution plan

One plan for the whole mandate (`MASTER_MANDATE.md`, U1–U34), in the mandate's phases A–I.
Ledger of record: `TASK_LEDGER.json`. Model per package: `MODEL_ALLOCATION.yaml`.

## Critical path (smallest complete production-to-publication loop)

A2 traceability → C1 calendar picks the first film → G1 flagship contract and script → D2 benchmark picks the motion models →
G2 flagship produced and accepted → F1 YouTube adapter proved on a private upload → F3 standing authorisation approved →
H1 unattended run proved → I1 activation → first 24-hour to 28-day readings feed C1.

Longest waits outside the session: YouTube API consent and any audit (F1), the owner's reference material (G1), a large-memory GPU (G2).

## Packages

| Id | Phase | Objective | Depends on | Deliverable | Acceptance test | Model | Size | If it fails |
|---|---|---|---|---|---|---|---|---|
| A0 | A | Discovery, register, checkpoints | — | `docs/media-studio/*`, `CLAUDE.md` | committed; live checks recorded | principal | S | — |
| A1 | A | Close the audiovisual upgrade: suite result, regression gate, two reports, PR text | suite | gate row, reports, PR body | real numbers recorded; remote verified | sonnet + principal | S | rerun failing files alone |
| A2 | A | One traceability row per mandate requirement (U ids) | mandate | rows in `REQUIREMENTS_TRACEABILITY.csv` | every bullet of U1–U34 has a row; CSV parses | haiku, principal spot-checks | M | redo failing sections |
| A3 | A | Re-verify the five reference-fix deficiencies (U3) by evidence | A1 | five rows with evidence or gaps | each has a test or a GPU result named | sonnet | S | open defects |
| A4 | A | GPU validation: placement and stopped-run release | Colab card | collected jobs | 0 pixels outside the mask; peak near 39 GiB | script + sonnet | S | stays pending; re-queue |
| B1 | B | Channel and monetisation baseline (U5) | channel linked or public data | `commercial/baseline.md` | each figure marked measured, missing or assumed | sonnet | S | public figures only, gaps named |
| B2 | B | Revenue model to ₹9 lakh, three pathways, milestones, failure thresholds (U6) | B1, earlier research | `commercial/revenue-model.*` (recomputable) | formulas run; no invented private figure | sonnet, principal reviews | M | — |
| B3 | B | Competitive and failure evidence register (U7) | earlier research | `commercial/evidence-register.csv` | every row has URL, date, definition, limits | sonnet | M | — |
| C1 | C | Ranked backlog of 50+ researched topics; rolling 90-day calendar; annual to daily plans (U10) | B2, B3 | `editorial/backlog.csv`, `editorial/calendar-90d.md`, `editorial/plans.md` | real subjects; gates separate from scores; pillar shares shown | sonnet, principal reviews | L | — |
| C2 | C | First source-backed production briefs (U11) | C1 | `editorial/briefs/*.md` | each field of U11 filled with sources | sonnet | M | — |
| D1 | D | Stack evidence: official prices, licences, endpoints for every shortlisted model and platform API (U12, U21) | — | `stack/evidence.md`, `stack/model-manifest.yaml` | every claim has an official URL and date; unknowns named | sonnet | M | — |
| D2 | D | Benchmark: staged design, 24–40 fixtures, blind review, cost per accepted second (U14) | D1, Runway and Gemini keys, pilot authorisation | `stack/benchmark/*` | design frozen before runs; spend inside caps; results with uncertainty | principal designs; sonnet runs; opus/Gemini review blind | L | staged stop on budget |
| D3 | D | Scene-level routing with fallbacks, encoded in the skill (U13, U18) | D2 | routing module + tests | deterministic; tested fallbacks; no silent substitution | opus | M | — |
| D4 | D | Deterministic rendering lane: Blender/Manim scene graph for planetary and scientific shots | — | renderer module, one rendered test shot | shot renders in the container from a scene file | sonnet, opus on hard parts | L | — |
| E1 | E | Durable runtime: scheduler, queue, state, budget enforcement, dead letters, dashboard (U19, U20, U25) | architecture decision AD-6 | workflow files, state store, `LIVE_STATUS.json` | restart test; duplicate-job test; budget-stop test | principal designs; sonnet builds | L | — |
| E2 | E | Unattended GPU adapter | owner's word on Modal/Runpod | adapter + one real job | job runs with the Mac off, inside the cap | sonnet | M | — |
| F1 | F | YouTube adapter: upload, processing check, metadata, captions, schedule, reconcile, no duplicates (U21) | D1, owner consent | adapter + tests + one private upload | private upload verified remotely; retry creates no second video | sonnet, opus reviews | L | — |
| F2 | F | Analytics and revenue ingestion; 24h/72h/7d/28d/90d readings (U23) | F1 | ingestion job, measurements store | real rows from the channel | sonnet | M | — |
| F3 | F | Standing publication authorisation, versioned, with pause and revoke (U21) | F1 | `governance/standing-authorisation-v1.md` | owner's approval in their own words | principal drafts | S | — |
| F4 | F | Instagram adapter | F1 working | adapter + test post | remote state verified | sonnet | M | deferred |
| G1 | G | Flagship "What Would Happen If Earth Stopped Rotating?": sources, script, direction manifest, frozen acceptance contract (U28, U16) | references from the owner; D1 | title folder with contract | contract frozen before any generation | principal contract; sonnet research and script | M | — |
| G2 | G | Flagship production, baseline, blind review, corrections, publication package | G1, D2, D4, GPU | master and derivatives | PROVE verdict by the frozen contract | mixed | XL | quarantine; next title |
| G3 | G | Generalisation fixtures for the other three pillars; Thakurda Version 2 one scene (Stories That Stay) | sheets approved | fixtures, reviews | held-out fixtures pass their contracts | mixed | L | — |
| H1 | H | Operational acceptance: unattended cycle and the thirteen failure drills of U29 | E1, F1, G2 | drill records | each drill has a real run | sonnet runs; principal accepts | L | — |
| I1 | I | Activation and recurring operation | H1, F3 | active schedule, inventory of 7–14 days | scheduler starts the next production unprompted | principal | M | pause procedure |
| Z1 | all | Final independent acceptance and the 36-item handover (U33) | everything | handover | every matrix row checked against evidence | principal | M | — |

## Now

State of this section: 2026-12-17T04:37Z. The live list is `LIVE_STATUS.md`; the package states are in `TASK_LEDGER.json`.

The owner's mandate of 17 December 2026 (`MANDATE_P0_20261217.md`) sets the order: the P0 path to the first verified
film is `P0_CRITICAL_PATH.md` (flagship G1, G2 with the render lane D4). Packages outside that path keep their place in
the ledger as backlog and are taken only where they are a dependency.

Running at once, each with its own files: section profiles and rubric floor in the skill; the Earth scene at
reference level. Next: freeze-readiness audit of script v6, then the owner's approval of the script, then the freeze.
Held: G3 shot 4 retry (no GPU; nothing spent).
