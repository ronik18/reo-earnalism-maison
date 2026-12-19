# Section O reconciled against the canonical plan
Read-only, 2026-12-18T10:58Z. Source: `OWNER_AMENDMENTS_20261218B.md` section O. Plan files read: MASTER_MANDATE, REQUIREMENTS_TRACEABILITY.csv (661 rows), TASK_LEDGER.json, EXECUTION_PLAN, P0_CRITICAL_PATH, MODEL_ALLOCATION, WORKSTREAMS (WS-A1 to WS-G), VALIDATION_EVIDENCE, stack/, ARCHITECTURE_DECISIONS, the 29 rows. Machine form: `reconciliation.json`.

## 1. Verdicts by count
| Verdict | Clauses |
|---|---|
| COVERED AND DONE | 8 |
| COVERED AND OPEN | 25 |
| PARTLY COVERED | 20 |
| NOT COVERED | 2 |
| Total | 55 |

DONE here means the rule or protocol is recorded. No clause that asks for accepted media or unattended operation is DONE: no film is accepted and no unattended run exists.

## 2. Clause table
| Id | Clause (owner's words, shortened) | Covered by | Verdict | Missing |
|---|---|---|---|---|
| O-01 | Phase 1: Complete and lawfully publish Earth flagship | G1 RUNNING; G2 PENDING; D4 TESTED; WS-A1 (claude); WS-E (codex support) | COVERED AND OPEN | - |
| O-02 | Phase 1: ... Thakurda V2 | G3 BLOCKED (one pilot scene f01s008, shot 4 holds a high defect); WS-B2 (codex) | PARTLY COVERED | No package for the full Thakurda V2 film (acceptance contract, production, whole-film review, release decision). |
| O-03 | Phase 1: ... The Selfish Giant V2 | WS-B1 (codex); G3 (does not name it) | PARTLY COVERED | No ledger package; no acceptance test in the ledger; no release path. |
| O-04 | Phase 1: ... lawfully publish (each of the three) | F3 PENDING; F1 BLOCKED; WS-A3 release gate; WS-F (codex) merged at 3a9a6b2e | COVERED AND OPEN | - |
| O-05 | Phase 2: Complete the existing Final Strategic Excellence, Architectural Advancement and Rev... | A2 PARTIALLY VERIFIED; B2 PARTIALLY VERIFIED | PARTLY COVERED | The three named requirement sets have no stored text or ids, so 'complete them' cannot be tested; the nearest records... |
| O-06 | Phase 2: ... and all applicable open canonical execution-plan packages | see phase map | COVERED AND OPEN | - |
| O-07 | Phase 3: Produce the Bharat at the Crossroads documentary web series | none in ledger; no workstream | PARTLY COVERED | No ledger package, owner or acceptance test; no season-level continuity record check; no section profile chosen. |
| O-08 | Phase 3: ... and Bicharak Bengali literary adaptation | none in ledger; WS-A4 (acceptance only, WAITING) | PARTLY COVERED | No package; not independently researched under the new literary capabilities; no acceptance contract. |
| O-09 | Phase 3: ... as held-out generalization tests | D2 BLOCKED | PARTLY COVERED | Both titles were worked on and informed the skill, so they are not held out by the usual meaning; no rule says what h... |
| O-10 | Phase 4: Qualify and activate unattended recurring production across all six established pro... | E1 PENDING; H1 PENDING; I1 PENDING; F3 PENDING | PARTLY COVERED | Per-profile qualification verdict as a gate to I1 (see M4). |
| O-11 | Do not interrupt the current P0 flagship production with nonessential architectural expansion | standing rule | COVERED AND DONE | Behavioural rule; compliance is checked by the ownership registry only. |
| O-12 | Begin capturing reusable production intelligence immediately | WS-G (claude, registered, nothing committed); lessons-registry.json (existing) | COVERED AND OPEN | WS-G has no row in TASK_LEDGER.json. |
| O-13 | Systematically extract all validated knowledge acquired throughout the programme, especially... | WS-G; WS-B1/B2 hand-backs awaited | COVERED AND OPEN | - |
| O-14 | Convert ... into executable software, machine-readable recipes and reusable production contr... | WS-G (ledger, checker, query only) | PARTLY COVERED | Executable recipes and structured task packets are outside WS-G's acceptance (K2). |
| O-15 | Distinguish experimentally validated knowledge from unproven hypotheses. Never promote a fai... | WS-G (rule only, not yet built) | COVERED AND OPEN | Enforcement code (eav intelligence-check) does not exist yet. |
| O-16 | Premium-model intelligence used predominantly during one-time system improvement, difficult ... | MODEL_ALLOCATION.yaml (static roles) | PARTLY COVERED | Measurement (M3) and an escalation record per exception. |
| O-17 | Cheapest adequately qualified models orchestrate, supported by deterministic software, scope... | MODEL_ALLOCATION.yaml; WS-G query (planned); eav toolkit | PARTLY COVERED | Task packet schema and execution-recipe format; no model is 'qualified' for any task type. |
| O-18 | Create a task-level model capability registry | none | NOT COVERED | - |
| O-19 | ... a cost-aware router | D3 PENDING (scene-level video routing, waits for D2 BLOCKED); provider-spend ledger (cost side) | PARTLY COVERED | Task router decoupled from D2 (M2). |
| O-20 | ... and fail-closed fallback mechanism | D3; H1 drill U29.5 PENDING | PARTLY COVERED | No fallback chain for a model that is unavailable or fails a qualification, and no drill. |
| O-21 | Use Fable 5.2 High strategically while allowance is available. Preserve its high-value archi... | ARCHITECTURE_DECISIONS.md AD-1..AD-21; WS-G | COVERED AND OPEN | Fable-only judgements are not yet captured systematically (WS-G). |
| O-22 | Eliminate repeated reasoning and unnecessary context consumption | RESUME/CHECKPOINT protocol; WS-G query | PARTLY COVERED | Metering (M3). |
| O-23 | Use bounded structured outputs, cached research, evidence reuse, exact-hash deduplication an... | gemini_review cache; media sha256 exchange; resume files in jobs | PARTLY COVERED | Research cache keyed by source hash; bounded output schema for worker reports (K2). |
| O-24 | Measure total tokens, compute cost, accepted-media yield and elapsed production time | yieldreport.py (VERIFIED THROUGH SEPARATE TESTING); provider ledger; EXECUTION_EVENTS.jsonl | PARTLY COVERED | Token counts per package and a cost per accepted second by title (U14.12 is PENDING). |
| O-25 | Treat major token reduction as an engineering target, never as justification for reduced acc... | standing rule | COVERED AND DONE | - |
| O-26 | Build a rigorous paired, blinded qualification suite comparing premium-model and lower-cost ... | D2 BLOCKED (freeze gates) | PARTLY COVERED | Qualification of production routes (task x model), fixtures for all six profiles, a run; D2 itself is blocked on a dr... |
| O-27 | Require equivalent mandatory quality, scientific accuracy, literary fidelity, temporal conti... | D2 rubric (draft); PROVE contracts | PARTLY COVERED | A route-selection rule that names these six equivalence tests with the sections' hard gates as the bar. |
| O-28 | Escalate genuinely difficult cases or retain HOLD rather than manufacturing acceptance | D2 'INSUFFICIENT EVIDENCE never ranked'; release gate HOLD | COVERED AND OPEN | Applies to M2/M4. |
| O-29 | Build Bharat at the Crossroads as a research-backed, balanced, cinematic documentary series ... | none | PARTLY COVERED | Balance/sensitivity contract for the series, season continuity bible and acceptance. |
| O-30 | Build Bicharak as an independently researched, source-faithful Bengali cinematic adaptation ... | none; WS-A4 | PARTLY COVERED | Independent research record, source comparison against the edition, a frozen contract. |
| O-31 | Both must demonstrate that the architecture generalizes without requiring excessive premium-... | none | NOT COVERED | Intervention budget and count (M3, T1). |
| O-32 | Reconcile the complete original programme mandate against the canonical traceability matrix ... | A2 PARTIALLY VERIFIED | COVERED AND OPEN | Matrix statuses lag the ledger (see conflicts). |
| O-33 | Close ... model benchmarking | D1 PARTIALLY VERIFIED; D2 BLOCKED | COVERED AND OPEN | - |
| O-34 | Close ... routing | D3 PENDING | COVERED AND OPEN | - |
| O-35 | Close ... scheduler | E1 PENDING; WS-D studio_queue.py (offline core, merged 14ea73fd); schedule.py (job DAG only) | COVERED AND OPEN | - |
| O-36 | Close ... durable execution | E1 PENDING; E2 PARTIALLY VERIFIED (RunPod route used) | COVERED AND OPEN | - |
| O-37 | Close ... financial controls | S1 VERIFIED; S2 TESTED; B2 PARTIALLY VERIFIED | COVERED AND OPEN | - |
| O-38 | Close ... rights | WS-A3; WS-F; P0-12 IN_PROGRESS | COVERED AND OPEN | - |
| O-39 | Close ... independent acceptance | WS-A4 WAITING; P0-11 NOT_STARTED; Z1 PENDING | COVERED AND OPEN | - |
| O-40 | Close ... platform authorization | F1 BLOCKED (owner's Google consent); F3 PENDING; F4 PENDING | COVERED AND OPEN | - |
| O-41 | Close ... analytics | F2 PENDING; analytics.py (CSV only); WS-D | COVERED AND OPEN | - |
| O-42 | Close ... revenue optimization | B1 BLOCKED; B2 PARTIALLY VERIFIED; C1 PARTIALLY VERIFIED; F2 | COVERED AND OPEN | - |
| O-43 | Close ... operational failure drills | H1 PENDING | COVERED AND OPEN | - |
| O-44 | Close ... final handover | Z1 PENDING | COVERED AND OPEN | - |
| O-45 | Do not create a duplicate programme or discard previously agreed work | standing rule | COVERED AND DONE | Applies to every proposal here: extend, do not fork. |
| O-46 | Claude owns high-value architectural and creative decisions. Codex owns assigned implementat... | WS-A1..WS-G | COVERED AND DONE | Phase 2 packages are unassigned. |
| O-47 | Use independent reciprocal review, explicit ownership and durable handoffs | WS registry; supervision/CODEX_FINDINGS.md | COVERED AND DONE | - |
| O-48 | Continue production and implementation across model allowances without restarting completed ... | protocol | COVERED AND DONE | - |
| O-49 | Success requires actual accepted audiovisual content | G2; H1; Z1 | COVERED AND OPEN | - |
| O-50 | ... operational evidence of unattended workflows | E1; H1; I1 | COVERED AND OPEN | - |
| O-51 | ... tested lower-cost model qualification | D2 | PARTLY COVERED | M1-M4. |
| O-52 | ... and a repeatable commercially meaningful production process | C1; B2; I1 | COVERED AND OPEN | - |
| O-53 | Do not declare the programme complete merely because the code is implemented or the tests pass | weighted_completion in TASK_LEDGER.json | COVERED AND DONE | - |
| O-54 | Commit and push verified work through the existing canonical integration protocol | standing rule | COVERED AND DONE | - |
| O-55 | The 9 lakh monthly YouTube revenue goal remains a measurable commercial objective, not a gua... | B1 BLOCKED; B2; F2 PENDING; C1 (reads F2) | COVERED AND OPEN | - |

## 3. Phase map of open ledger packages
| Package | Status | Phase | Owner now |
|---|---|---|---|
| A2 | PARTIALLY VERIFIED | 2 | WS-A2 (claude) |
| B1 | BLOCKED | 2 | unassigned |
| B2 | PARTIALLY VERIFIED | 2 | unassigned (WS-D holds trace:H, the revenue row) |
| B3 | PARTIALLY VERIFIED | 2 | unassigned |
| C1 | PARTIALLY VERIFIED | 2 (feeds 3 and 4) | unassigned |
| C2 | PARTIALLY VERIFIED | 2 (briefs for 3) | unassigned |
| D1 | PARTIALLY VERIFIED | 2 | unassigned |
| D2 | BLOCKED | 2 (rebuilt as the qualification base) | unassigned |
| D3 | PENDING | 2 | unassigned |
| D4 | TESTED | 1 | WS-A1 / WS-E |
| E1 | PENDING | 2 (prerequisite of 4) | WS-D (codex), offline core merged |
| E2 | PARTIALLY VERIFIED | 2 | no workstream names it; RunPod workflows belong to WS-A2 by file ownership |
| F1 | BLOCKED | 2 (manual owner upload covers Phase 1, AD-20) | WS-D (codex), offline core merged |
| F2 | PENDING | 2 | WS-D (codex) |
| F3 | PENDING | 1 for P0-13 release package; the versioned standing authorisation is 2/4 | WS-A1 (P0-13) |
| F4 | PENDING | 2 | unassigned |
| G1 | RUNNING | 1 | WS-A1 (claude) |
| G2 | PENDING | 1 | WS-A1 (claude) with WS-E |
| G3 | BLOCKED | 1 | WS-B1 and WS-B2 (codex) |
| H1 | PENDING | 4 | unassigned |
| I1 | PENDING | 4 | unassigned |
| Z1 | PENDING | 4 (final) | unassigned |
| S2 | TESTED | 1 (in use for the flagship reviews; status stale) | WS-A2 |

Done or no phase: A0, A1, A3, A4 (VERIFIED), S1 (VERIFIED, balance receipts still open). Packages missing from the ledger: WS-G, Phase 3 titles, full Thakurda V2 and Selfish Giant V2 films.

## 4. The six established profiles
Yes, the records define six: the section profiles of the one acceptance machinery (AD-18).
- `earth-flagship`: `skills/earnalism-audiovisual/references/section-profiles.json` line 39
- `science-of-everything`: `skills/earnalism-audiovisual/references/section-profiles.json` line 78
- `what-if`: `skills/earnalism-audiovisual/references/section-profiles.json` line 112
- `forgotten-worlds`: `skills/earnalism-audiovisual/references/section-profiles.json` line 146
- `stories-that-stay`: `skills/earnalism-audiovisual/references/section-profiles.json` line 179
- `mythology`: `skills/earnalism-audiovisual/references/section-profiles.json` line 211
- Also: ARCHITECTURE_DECISIONS.md line 25 (AD-18); P0_CRITICAL_PATH.md lines 16 and 24; `eav/sections.py` line 1.
- Not the six: MASTER_MANDATE U8 has four pillars; `colab-profiles.md` section 2 has three hardware profiles.
- Caution: earth-flagship is a cross-cutting benchmark film and mythology has no share or D2 fixtures, so 'recurring' needs defining for them.

## 5. Proposed additions (11, minimal)
| Id | Goal | Acceptance (one sentence) | Phase | Owner | Extends |
|---|---|---|---|---|---|
| M1 | Task-level model capability registry and task-packet schema | A checker refuses a production task routed to a model whose registry entry lacks a qualified status with evidence for that task type, and every task type the skill uses has an entry (qualified, escalate-only or unqualified). | 2 | principal specifies task taxonomy and statuses; Codex implements and tests | new (O-18, O-17) |
| M2 | Cost-aware task router with fail-closed fallback | A test shows the router picks the cheapest qualified route, falls to the next qualified route when a model is unavailable, escalates when none qualifies, and halts with HOLD rather than use an unqualified model or pass a spend cap. | 2 | principal designs rules; Codex implements; drill case added to H1 | new, separate from D3 (D3 is shot-level video routing and waits on D2) |
| M3 | Metering of tokens, compute cost, accepted-media yield and elapsed time per package and title, with premium-intervention counts | A report for the Earth flagship's P0 packages lists tokens (counts only), compute cost from the ledger, accepted seconds from the records and elapsed time from EXECUTION_EVENTS, each marked measured or unavailable, with no estimate counted as measured. | 2 | Codex | build on yieldreport.py and the provider ledger |
| M4 | Paired blinded qualification of production routes on representative and held-out tasks from all six profiles | For each profile, a sealed held-out set is rated blind on premium and cheaper routes with the hard gates, accuracy, fidelity, continuity, rights and perceptual dimensions all at least equal, else the route stays unqualified; inconclusive results are recorded INSUFFICIENT EVIDENCE. | 2 | principal owns rubric and equivalence rule; Codex builds fixtures tooling and runs it | reuse D2 tooling (benchfixtures, benchrate, benchplan); D2's video-model design stays |
| K1 | Ledger row for the existing WS-G production-intelligence ledger | TASK_LEDGER.json has the package with WS-G's acceptance and the checker's result as evidence. | 2 | integration owner | records WS-G; no new work |
| K2 | Executable recipes and structured task packets generated from validated ledger entries | A task packet for one stage replaces a prose re-read: it is built only from validated, independently accepted entries and a failed or proposed entry cannot appear in it. | 2 | principal defines recipe format; Codex implements | after WS-G; could be a second acceptance line of K1 |
| T1 | Held-out protocol for Phase 3 | A signed record states what 'held out' means for Bharat and Bicharak given their earlier work, what the capture, registry and router had not seen, and the premium-intervention limit for each. | 3 | principal | new (O-09, O-31) |
| T2 | Bharat at the Crossroads documentary series: season plan, contract, first episodes accepted | One episode passes a frozen PROVE contract on the decoded master; season continuity and balance checks pass; premium interventions are within T1's limit. | 3 | Codex writes; principal accepts | new, builds on production/audiovisual/bharat-crossroads |
| T3 | Bicharak source-faithful Bengali adaptation under the new literary capabilities | Independent research record, source comparison against the edition, frozen contract, whole-film review PASS, premium interventions within T1's limit. | 3 | Codex writes; principal accepts (WS-A4) | new, builds on production/audiovisual/bicharak |
| G4 | Thakurda Version 2 full film: contract, production, whole-film review, release decision | Whole master passes a frozen contract with an independent review and a release decision PASS bound to the master hash. | 1 | Codex (WS-B2); principal reviews | G3 covers one scene only |
| G5 | The Selfish Giant Version 2 full film: contract, production, whole-film review, release decision | As G4. | 1 | Codex (WS-B1); principal reviews | G3 does not name it |

Extend, do not add: A2 gets the row mapping for 'Final Strategic Excellence', 'Architectural Advancement' and 'Revenue-Driven Optimisation' (the owner supplies the text if it exists; otherwise root records that no such set was stored); I1 gets 'a qualified route per profile from M4' as a precondition; H1 gets a model-unavailable drill for M2; every ledger package gets a `phase` field (1 to 4).

## 6. Conflicts, re-orderings and stale statuses
1. Ledger G2 depends on D2 (BLOCKED, Phase 2) but AD-19 and the P0 plan produce the flagship without D2's model choice; the dependency is stale or Phase 1 is not allowed to proceed. Remove D2 from G2's dependencies or restate it as 'not for the first cut'.
2. WS-A1's status text says contract v3 is drafted and not frozen; the ledger G1 note says v3 frozen 07:58Z and git log shows contract v4 frozen (c71e930f). Stale text in WORKSTREAMS.json.
3. S2 is TESTED and 'NOT EXERCISED live, blocked by the owner' but the owner authorised live Gemini reviews on 17 Dec and the provider ledger holds 133 gemini lines. Status and note are stale.
4. A1 VERIFIED but waiting_on still names a CI run that its own note says passed.
5. weighted_completion says 637 rows; the CSV has 661 and many U-rows are PENDING though their package is VERIFIED, TESTED or PARTIALLY VERIFIED (for example U19.6 and E2, U14 rows and D2's design, S1 ledger rows).
6. G3 is one package for three things (Thakurda scene, generalisation fixtures, Selfish Giant by implication). Section O's Phase 1 needs two full films.
7. Phase 3 titles 'held out': Bharat chapter 1 was prepared on 8 Dec and a Bicharak film was owner-approved on 28 Nov; the skill was tuned on the Bengali pilot. They are not unseen.
8. Phase 1 includes a lawful publication while F1 (live upload) is Phase 2 and blocked: consistent only because AD-20 lets the owner upload by hand; the plan should say so for the two literary films too.
9. EXECUTION_PLAN.md sequences D2 before G2 and H1 before I1 with no phase for Bharat or Bicharak and treats D3 as the only routing package: section O re-orders the order (films first, then strategic packages) and adds the model-independence layer, which no ledger package holds.
10. The id 'H' is used for two things: trace:H (revenue model, WS-D) and ledger H1 (operational acceptance drills).
11. MODEL_ALLOCATION.yaml names 'principal', 'opus', 'sonnet', 'haiku'; section O names Fable 5.2 High and 'cheapest adequately qualified' models. The file does not use qualification; M1 replaces its static roles with evidence-based ones.
12. WS-A1 has Claude as writer of routine rendering and review work while owner section G(4) sends routine engineering to Codex.
13. Section O says Phase 4 covers 'all six established profiles'; the earth-flagship profile is a one-off benchmark film and Mythology has no fixtures or share, so 'recurring unattended' needs a definition per profile.
14. Owner's 'Keep figures out' (16 Dec) restricts writing usage-cost figures; token metering must store counts only, not the session's usage-cost figure.

## 7. Three gaps that matter most
1. No task-level model registry, router, fallback or metering exists (O-18 to O-24): the whole model-independence layer is unbuilt and D3 and D2 do not cover it.
2. Phase 1 has no package for the full Thakurda V2 and Selfish Giant V2 films, and Phase 3 has no package, owner or held-out rule for Bharat and Bicharak, which are not unseen.
3. The qualification suite is a video-model benchmark (blocked, nothing run), with no fixtures for earth-flagship or mythology and no premium-versus-cheaper route comparison.
