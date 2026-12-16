# Programme handoff from the implementation owner (Claude) to the coordinator (Codex)

Written 16 December 2026, 16:57 UTC, on top of commit `daeac68a` of branch `claude/wonderful-bardeen-s9k90x`.
This page is a sanitised export of the actual state. It holds no key, no account balance, no private analytics and no
session cost figure. The canonical state stays in the files named in section 16; where this page and those files
differ, those files are right and this page is stale.

Words used here: VERIFIED means checked first-hand against evidence named in the row. TESTED means automated tests
pass, with no real-world run. PARTIALLY VERIFIED means part is checked and the gap is named. Nothing in this page
calls a prepared, mocked or offline-tested capability a production capability.

## 1. Governing mandates and instructions actually received

"Received" means the text reached this session as an owner message or is checked into the repository.

| Ref | Instruction | Where the text is | Ids |
|---|---|---|---|
| I-01 | Standing owner rules and amendments of 17, 18, 29 Nov, 5 Dec (two), 8 Dec, 16 Dec (four) | `AGENTS.md`, imported by `CLAUDE.md` | none; binding over everything else |
| I-02 | "Earnalism Audiovisual: One-Time Architectural Excellence Upgrade", tasks 1 to 12 | received in session; not stored verbatim in the repository | `EAV-1..12`, detailed in `production/audiovisual/thakurda/prove/traceability-20261216.json` (29 rows) |
| I-03 | "Final Strategic Excellence" prompt | received in session; not stored verbatim | folded into the decision record of the audiovisual upgrade; no ids of its own |
| I-04 | "Real-World Production Acceptance" prompt (PROVE and MEASURE, Pilot A and B) | received in session, first copy cut off, second complete; not stored verbatim | Thakurda `prove/` records; verdict rules in the title's contract |
| I-05 | "Initial Provisioning, Prerequisite Discovery and Assisted Onboarding" | `MASTER_REQUIREMENTS.md` section P | `P-1` to `P-14` |
| I-06 | "Master Execution Governance" | `MASTER_REQUIREMENTS.md` section G | `G-1` to `G-15` |
| I-07 | "Earnalism Autonomous Media Studio: Unified Commercial Mission", sections 1 to 34 | verbatim in `MASTER_MANDATE.md` | `U1.x` to `U34.x`, 514 rows |
| I-08 | Supervision by Codex (delivered twice, the second time with a paragraph on the Gemini lane) | verbatim in `MASTER_REQUIREMENTS.md`; summary in `AGENTS.md` | `S-1` to `S-13` |
| I-09 | Owner decisions in their own words: pilot envelope "Yes, authorized."; "Yes, unattended GPU jobs may use runpod."; "Full films on YouTube"; "Keep figures out"; "Use colab for the GPU run."; "One scene first, 60 units"; "No high defect, you sign off"; the source-comparison rule before any manuscript change; "Not now" to one live Gemini review; no additional paid Gemini calls; "Yes" (twice) and "Restart Mac runner" for the staged GPU check | `AGENTS.md` amendments; `EXECUTION_EVENTS.jsonl`; title `decisions.jsonl` | recorded as events and decisions, not as matrix rows |
| I-10 | Gemini lane messages of 16 Dec: one unbilled `models.list`; four authorised smoke requests; the price read; "Remove ai.google.dev"; integrate offline with the shared ledger, soft US$8 and hard US$10 a month; findings on unknown cost, duplicate dispatch and the input-token ceiling | `supervision/CODEX_FINDINGS.md`, `VALIDATION_EVIDENCE.md` | `S-11`; findings C-003, C-016, C-018, C-019, C-020 |
| I-11 | Supervisor audit relays of 16 Dec on the benchmark design, the verdict validation and the render lane | `supervision/CODEX_FINDINGS.md` (C-025 to C-035) | C-025 to C-035 |
| I-12 | "Continue with the D2 fixture records" | this session | package D2 |
| I-13 | "Programme Reconciliation: Export Actual Implementation State" (this page) | this session | row `R-1` added to the matrix today |

Mentioned but NOT received, inferred, or not accessible: section 17.

## 2. Requirements recognised by the implementation

Update, 2026-12-16T17:06Z: after this page was written the matrix grew to 637 rows (591 for the mandate). A bullet-by-bullet gap
analysis (`A2-gap-analysis.md`) added 77 rows in the mandate's own words and restored the wording of five. The counts
below are those of the first writing.

`REQUIREMENTS_TRACEABILITY.csv`: 560 rows after today's `R-1`. By source: Unified mandate 514, Governance 15,
Provisioning 14, Supervision 13, one row each for the master mandate text, the unsupplied source documents A, B, C,
the earlier audiovisual tasks 1 to 12, and this reconciliation.

Status by row count before `R-1`: PENDING 512, ACTIVE 17 (standing rules in force), IMPLEMENTED 8, VERIFIED 8,
RUNNING 5, PARTIALLY VERIFIED 4, BLOCKED 2, TESTED 2, VALIDATED 1. By count, under 2 percent of rows are verified.

Limits of the matrix, stated plainly:
- Package A2 is PARTIALLY VERIFIED: the 514 mandate rows parse and cover every section U1 to U34, six were sampled, and
  some long lists of the mandate were condensed into one row. It has not been checked bullet by bullet.
- I-03, I-04, I-09, I-10 and I-11 are tracked as decisions, events and findings, not as one matrix row per sentence.
- Most U rows still carry the package that will implement them and the status PENDING; a row's "implementation" text
  names a design or a draft where one exists and says so.

## 3. Repository, branch, HEAD, working tree, worktrees

| Item | State at 16:57 UTC |
|---|---|
| Repository | `ronik18/reo-earnalism-maison` (public) |
| Work branch | `claude/wonderful-bardeen-s9k90x`, 117 commits ahead of `origin/main` (`17d2560c`) before today's handoff commit |
| HEAD before this page | `daeac68addd914bb4ce901988b290c7e7fc1078b`, equal to the remote branch (checked with `git ls-remote`) |
| Pull request | #136, open, draft, base `main`; not merged, no merge requested |
| Working tree | clean before this page; this page and its state lines go in one commit, named in the session's reply |
| Worktrees | the main checkout in the cloud session; one detached scratch worktree at `2468f8d7` outside the repository, used for checks; its few local changes are scratch, not work to keep |
| Owner's Mac clone | separate, sparse, not synced with the cloud checkout; this session does not commit there |
| Skill mirror | `.agents/skills/earnalism-audiovisual` is byte-identical to `skills/earnalism-audiovisual` (test `tests/test_skill_files.py -k mirror`) |

## 4. Completed work and its evidence

Only packages whose acceptance has first-hand evidence. Evidence rows are in `VALIDATION_EVIDENCE.md`, dated 16 Dec 2026.

| Package | What is complete | Evidence | Commit |
|---|---|---|---|
| A0 | Discovery, prerequisite register, checkpoints | `PREREQUISITES.md` (36 rows); `P-1`, `P-3`, `P-5`, `P-9`, `P-10`, `P-12`, `G-1`, `G-15` VERIFIED | see `EXECUTION_EVENTS.jsonl` |
| A1 | Audiovisual upgrade closed: regression gate recorded as not satisfied on `deae4fef`, release-step fix, full suite green in CI on the fix | rows "Full regression suite on `deae4fef`" and "on the fix commit `26a0e2a9` (CI)"; `prove/gates.jsonl` | `26a0e2a9`, `809b7997` |
| A3 | The five reference-fix deficiencies of U3 re-verified by evidence; finding: none fully resolved | `A3-reference-fix-verification.md`; rows `U3.4` to `U3.8` | `e3ec48b6` |
| S1 | Provider spend ledger and readiness gates (corrected 16 Dec, 17:33 UTC: this row first named S1 "Supervision set up", which is not a package; the supervision set-up is rows `S-1` to `S-13`: `supervision/CODEX_FINDINGS.md`, `heartbeat.py`, `HEARTBEAT.json`, `24774bfd`) | `eav/provider_spend.py`, 67 tests, used for the Gemini smoke run; task ledger S1 | `a729bc74` |
| EAV 1 to 12 | Tasks 1 to 12 of I-02 are traced row by row, NOT all complete: of 29 rows, 4 verified in real production, 8 verified through separate testing, 8 partially verified, 6 implemented with validation pending, 1 not exercised, 1 failed, 1 blocked | `production/audiovisual/thakurda/prove/traceability-20261216.json` | see that file |
| GPU, part of A4 | Edit resume after an interrupt verified on a real card; placement measured on a 95 GiB card | rows "Colab GPU, edit resume after an interrupt", "Colab GPU, placement on the card" | `87364a84` |
| Gemini sign-in | One `models.list` and four smoke requests through the ledger, each correct | rows "Gemini sign-in", "Gemini smoke tests"; `gemini/smoke-20261216.json` | `b383cf92`, `fdc86a32` |
| Runway key and balance | Key answers; funded balance read and it covers the cap (figure not kept) | `runway/balance-read-20261216.json`, `spend/runway-readiness.json` | `1661ee63` |

## 5. Implemented but not verified in the real world

| Package | State | What exists | What is missing before it may be called verified |
|---|---|---|---|
| S2 Gemini reviewer | TESTED offline | `eav gemini-review` (`eav/gemini_review.py`), shared ledger `eav/provider_spend.py`; 199 offline tests; supervisor's offline check of `4a355e8b` | any live review. BLOCKED by the owner: no additional paid calls. Review quality unverified |
| D4 render lane | TESTED on local CPU | `render/earth_spin.py`, `day_length_chart.py`; real NASA map pinned by hash, kept out of git; 144 frames at 720p | 1080p, real cloud data or no cloud shell, publication clearance of the imagery; not accepted for any film |
| D2 benchmark | BLOCKED, design and fixtures built | section 9 below, and `stack/` | every paid stage; see section 8 |
| A4 stopped-run release | RUNNING | stronger release step, unit-tested (`1e187d31`); GPU job `edit-thakurda-reffix-release3-20261216` built and staged | a card. The GPU check of the earlier step (job `release2`) FAILED to free the memory |
| B2, B3, C1 | PARTIALLY VERIFIED | `commercial/revenue-model.md` and `revenue_model.py`, `evidence-register.csv` (40 rows), `editorial/backlog.csv` (62 topics), `calendar-90d.md`, `plans.md` | channel baseline; backlog source links were not opened; scores and RPM inputs are estimates or assumptions |
| C2 | PARTIALLY VERIFIED | two draft briefs (Chicxulub, Antikythera), 20 of 20 sampled quotations found again | three more briefs; central figures rest on one encyclopaedia source; not a basis for a script yet |
| D1 | PARTIALLY VERIFIED | `stack/evidence.md` (105 rows), `model-manifest.yaml` (50 candidates) | many rows rest on search excerpts; prices to be read first-hand before spend |
| A2 | PARTIALLY VERIFIED | 514 mandate rows | bullet-by-bullet check against `MASTER_MANDATE.md` |
| G1 flagship | RUNNING, drafts only | section 10 | owner's references, frozen contract, production |

## 6. Running now

| What | Where | Model or agent | State at 16:54 UTC |
|---|---|---|---|
| Sub-agents | none | none | the fixture builder, two writers and the reviewer have all finished and reported |
| A4 GPU runner for job `release3` | the owner's Mac, one script started with the owner's approval at 14:25 UTC | a shell script, no model | round 23 of 25; every request for a card so far was refused by the provider (HTTP 503). It ends by itself after round 25. Do not start a second one |
| CI on pull request #136 | GitHub | none | `3ed86119`, `cbbaa8d7`, `9fd21a57` green; `e4f3ab52`, `72cb531a`, `409fb746`, `daeac68a` still running, not called green |

Model allocation in force (`MODEL_ALLOCATION.yaml`): the principal decides and accepts; Sonnet builds and writes;
Opus reviews adversarially; Haiku inventories; at most two agents at once. Each agent's served model is recorded.

## 7. Remaining packages and what each depends on

| Package | Next work | Depends on |
|---|---|---|
| D2 | image tiers and edit-model limits read first-hand; five candidate ids in the ledger policy; anonymiser, order seed, rating packet, statistics on rating sheets, dry run on synthetic clips; editing and audio arms | no spend for these; then the gates of section 8 |
| D3 | scene-level routing with tested fallbacks | D2 results |
| C2 | second research pass; three remaining Q1 briefs | research hosts that answer from this environment |
| D4 | real cloud data or no shell, 1080p, full renderer | none technical; clearance for publication |
| E1 | durable runtime: scheduler, queue, budget enforcement, dashboard | architecture decision AD-6 validated |
| E2 | unattended GPU adapter | Runpod key and funded balance |
| F1 to F4 | YouTube adapter, analytics ingestion, standing authorisation, Instagram | YouTube API consent; F1 first |
| G1, G2 | flagship contract frozen, then production | owner's visual references; D2, D4, a GPU |
| G3 | Thakurda Version 2, one scene | owner's approval of the reference sheets by name |
| H1, I1 | thirteen failure drills, then activation | E1, F1, G2; then F3 |
| Z1 | final independent acceptance, 36-item handover | everything |

## 8. Failed, blocked and deferred

| Item | State | Reason |
|---|---|---|
| Thakurda Version 1 | REJECTED | 41 recorded reasons in the title's review; not published |
| Stopped-run memory release on a GPU | FAILED (job `release2`) | memory not freed: 38.33 GiB still held after the step, second pass peaked at 77.46 GiB on a 95 GiB card; a stronger step, tested only with a stand-in, awaits a card |
| Whole-suite run on the cloud machine | NOT A PASS | stopped with the disk allowance full (4 failed, 3247 passed); a resource failure, not repeated; CI is the full-suite evidence |
| `A-B-C` source documents | BLOCKED | named in the mandate, never supplied |
| B1 channel baseline | BLOCKED | no channel linked for analytics |
| D2 paid stages | BLOCKED | freeze gates of `stack/benchmark-design.md` section 13: set still a draft; one reference waits on the owner; image tiers and edit limits unread; five ledger ids; anonymiser and rating packet not built; third-party terms unread; no owner go-ahead for a first paid stage (not requested) |
| E2 | BLOCKED | no Runpod key in the environment (`S-10`); the host is allowed and answers |
| F1 | BLOCKED | no YouTube API project, client or consent |
| G3 | BLOCKED | reference sheets not approved by name |
| Gemini live reviewer | BLOCKED by the owner | "no additional paid calls" |
| F4 Instagram | DEFERRED | after F1 works |
| BR, MY, ID regions; UAE and Mainland China | deferred; out of scope | `AGENTS.md`, 29 Nov |

## 9. Tests actually run, and validation not run

Run by this session on 16 Dec (full detail and commands in `VALIDATION_EVIDENCE.md`):

| Scope | Result |
|---|---|
| CI full suite on `26a0e2a9`, `4a355e8b`, `3ed86119`, `cbbaa8d7`, `9fd21a57` | all four jobs success, read first-hand |
| `tests/test_benchplan.py` | 94 passed, 80 subtests |
| `tests/test_benchfixtures.py` | 47 passed, 3 subtests |
| `test_benchfixtures`, `test_benchplan`, `test_skill_files`, `test_make_pilot` together | 229 passed, 83 subtests, 137.63 s |
| `tests/test_cli.py` | 171 passed, 10 subtests |
| `tests/test_gemini_review.py` with `tests/test_provider_spend.py` | 199 passed; the duplicate, race and crash subset 11 passed; one HTTP call per reservation |
| `eav bench-plan check` on `stack/benchmark-plan.json` | arithmetic ok, runnable no, 7 gate lines |
| `eav bench-plan fixtures-check` on `stack/fixtures/` | no errors; gates H4, H1, H2; freezable no |
| Held-out seal | 14 files read back from private storage with sha256 equal to the seal; root `ca1432fb...a5eef28e` |

NOT run, and not claimed: any benchmark generation or rating; any live Gemini review; the third GPU release check;
any Runpod job; any upload, scheduled run or failure drill; a whole-suite pass on the cloud machine; CI to completion
on the four newest commits; the rubric on a real take; a Bengali speaker's read of fixture `D-A-2`.

## 10. Creative quality and the flagship

- No film of this programme is accepted. Thakurda Version 1 is REJECTED. Version 2 is not started (G3 blocked).
- Flagship "What Would Happen If Earth Stopped Rotating?" (`flagship/earth-stops/`): sources re-read first-hand;
  script at version 6, a DRAFT, after independent reviews of versions 2 to 5 by a second model and a check script per
  version; direction manifest and acceptance contract are drafts, NOT frozen; no shot produced beyond two render-lane
  test shots that are not accepted for the film.
- Quality so far is AI-assessed only. There is no human audience evidence and no blind human review.

## 11. Infrastructure, publishing, commercial intelligence

- Autonomous infrastructure: none deployed. No scheduler, queue, dashboard or unattended GPU runtime exists. The
  programme runs only while a session runs.
- Publishing: no adapter, no API consent, nothing uploaded or scheduled. No standing publication authorisation exists;
  publishing stays with the owner.
- Commercial intelligence: a recomputable revenue model with labelled inputs, a 40-row evidence register from public
  figures, a 62-topic backlog and a 90-day calendar. No channel analytics, no publication, so no commercial result.
  The ₹9,00,000 a month figure is a management objective, never a forecast or a guarantee.

## 12. Prerequisites and credentials (names only, no values)

Correction, 2026-12-16T17:36Z: this handoff understated Runpod. The skill already has an unattended RunPod route (`eav/runpod_run.py`, the `runpod-jobs` workflow with a scheduled sweep, `references/runpod-route.md`; owner, 13 Dec 2026: "Yes, add RunPod and build the route"), with 71 requests on record (52 done, 17 failed, 2 refused; 13 and 14 Dec). So "any Runpod job" in section 9 is unexecuted only for the media-studio programme since 16 Dec, and E2 is that existing route plus the pilot-envelope accounting, not a new adapter. A duplicate adapter built on 16 Dec was withdrawn (`a08023fb`) after review.

Update, 2026-12-16T17:13Z: the Runpod row below is out of date. The owner stored the key; sign-in, an idle account and a balance
below the US$15 cap were read without starting anything (`runpod/account-read-20261216.json`). E2 is now PENDING, not
BLOCKED; the adapter is not built and no job has run.

Full register: `PREREQUISITES.md`, 36 rows. Keys are injected by the session's network proxy; this session never reads them.

| Service | Reachable from the cloud session | Note |
|---|---|---|
| GitHub (this repository) | yes | push and remote check today |
| Cloudflare R2 private bucket | yes | job exchange, benchmark references and the sealed held-out set |
| Render (signed links), Cloudinary, Modal | yes | Modal only through the modal-jobs workflow |
| Runway Developer API | yes | key answers; no generation ordered |
| Gemini Developer API | yes | sign-in and smoke tests done; live use blocked by the owner |
| Runpod | host allowed, NO key | owner action: store the key as a network secret, never in chat |
| YouTube Data and Analytics APIs | no project, client or consent | owner action |
| Channel linked for analytics | no | owner action |
| Instagram | not connected | deferred |
| Colab Pro+ | owner's account, through the owner's Mac only | cards refused all afternoon |
| Owner's Mac | attached again at 16:54 UTC | used only to read the runner's log |
| Research and image hosts | several refused by the network policy | named in the evidence rows; not worked around |

## 13. Budgets, spending, open authorisations

| Budget | Cap | Spent by this programme | State |
|---|---|---|---|
| Runway (pilot) | US$50, planned under the 85 percent line in four stage caps | no generation ordered | authorised 16 Dec; balance read and covers the cap; first paid stage NOT requested |
| Gemini (pilot) | US$10 a month hard, US$8 soft | four smoke requests, each reserved and settled in `spend/provider-ledger.jsonl` | further paid calls blocked by the owner |
| Managed GPU, Runpod (pilot) | US$15 | none | no key; balance unread |
| Modal | US$10 a title, code ceiling US$100 a month | no job ordered by the media-studio programme | workflow only |
| Colab | the owner's units; one scene first within 60 units for Version 2 | each GPU job's units are in the title's `decisions.jsonl` | owner item open: about 16 units used outside this session's records |

Not authorised and not requested: any purchase, upgrade, recharge or budget increase; any new provider; publication.
Open owner decisions: section 18, list B.

## 14. Files and components under this session's ownership

Do not edit these from another lane without an interface note first:

- `skills/earnalism-audiovisual/**` and its mirror `.agents/skills/earnalism-audiovisual/**` (the `eav` toolkit, tests, references)
- `docs/media-studio/**` state files: `TASK_LEDGER.json`, `CHECKPOINT.json`, `LIVE_STATUS.md`, `EXECUTION_EVENTS.jsonl`,
  `VALIDATION_EVIDENCE.md`, `REQUIREMENTS_TRACEABILITY.csv`, `PREREQUISITES.md`, `HEARTBEAT.json`, `USAGE_BUDGET.json`
- `docs/media-studio/stack/**`, `render/**`, `flagship/**`, `editorial/**`, `commercial/**`, `spend/**`, `gemini/**`, `runway/**`
- `production/audiovisual/thakurda/**` and the title ledgers under `production/audiovisual/`
- `AGENTS.md`, `CLAUDE.md` (root integration), pull request #136
- The A4 runner on the owner's Mac and the job `release3`

Outside this session's ownership and untouched: the website, accounts, payments, reader, library and billing code.

## 15. Work Codex could take without conflict

Each of these reads the repository and writes only new files of its own (suggested: `docs/media-studio/supervision/codex-*.md`,
or a branch of its own with a pull request into the work branch). None needs a spend.

1. Audit A2: check `REQUIREMENTS_TRACEABILITY.csv` bullet by bullet against `MASTER_MANDATE.md`; report missing or condensed bullets with their section.
2. Audit the fixture checker and records at `72cb531a` and `409fb746` (`eav/benchfixtures.py`, `stack/fixtures/`), without opening the held-out objects.
3. Read first-hand, from a network that reaches them, the pages this environment cannot: image-model tiers and the edit model's input limits, third-party terms for benchmark use and review copies (`benchmark-design.md` section 12), the YouTube API quota and audit rules (F1), the NASA imagery terms for publication.
4. Open the source links of `editorial/backlog.csv` and report dead or unsupported ones (C1's stated gap).
5. Reconcile the four Gemini smoke rows with the provider console, and report only "matches" or "differs".
6. Prerequisite coordination with the owner: the Runpod key as a network secret, the YouTube API project and consent, the channel link, the reference-sheet approval by name, a Bengali reader for `D-A-2`.
7. Draft, for the owner's approval, the standing publication authorisation text (F3). Draft only; nothing is activated by it.
8. If assigned implementation: F1's design note and an offline-tested adapter skeleton in a new module, on its own branch. Say so first, so no second writer starts.

Not for a second writer while this session holds them: the benchmark code and fixtures, the ledger and reviewer, the
render lane, the flagship script, the state files.

## 16. Checkpoint and continuation

1. `docs/media-studio/RESUME.md`: the procedure and the prompt for a fresh session.
2. `docs/media-studio/CHECKPOINT.json`: last verified commit, running jobs, do-not-touch list, next step.
3. `docs/media-studio/TASK_LEDGER.json`: package states and evidence. `EXECUTION_PLAN.md`: packages and their order.
4. `docs/media-studio/LIVE_STATUS.md`, `HEARTBEAT.json` (written by `heartbeat.py`), `EXECUTION_EVENTS.jsonl` (one line per transition).
5. `docs/media-studio/VALIDATION_EVIDENCE.md`: every claim's evidence. `supervision/CODEX_FINDINGS.md`: findings C-001 to C-035 with dispositions.
6. Title state: `production/audiovisual/<title>/decisions.jsonl` and its ledgers.

No component is being handed over by this page. If one is, its checkpoint is written first and the transfer is recorded
in `supervision/CODEX_FINDINGS.md`.

## 17. Missing sources and instructions this session cannot see

- Source documents A, B and C (ids A1 to A26, B1 to B13, C1 to C9): named in the mandate, never supplied. Their coverage cannot be checked.
- The visual references for the four pillars and the planetary look: "previously supplied" according to the mandate; not in the repository and not received here.
- Any instruction given to Codex or ChatGPT and not relayed here. This session has seen only what the owner pasted into it.
- The supervisor's private handoff and audit files on the owner's Mac: read on request, not copied; known here by hash and line count only (`supervision/CODEX_FINDINGS.md`).
- The verbatim text of I-02, I-03 and I-04 is not in the repository. The session's early conversation was condensed several times; those prompts are held here as summaries with quoted constraints, so their literal wording should be re-supplied if a line-by-line audit is wanted.
- Earlier sessions' conversations are not read (resume rule); only their committed records count.
- One conflict to note: the session's default branch name differs from the work branch. The owner's instruction and `CLAUDE.md` name `claude/wonderful-bardeen-s9k90x`; all work is there.

## 18. Recommended critical path

A. What this session does next, without spend, in order:
1. D2: the anonymiser, order seed, rating packet and statistics on rating sheets, with a dry run on synthetic clips; then the two first-hand reads and the ledger ids. This closes every benchmark gate that does not need the owner.
2. A4: read the runner's result; if a card was granted, collect and record; if not, stop there and report, since a new start needs the owner's word.
3. C2 and D4 open items; G1 contract ready to freeze once the references arrive.
4. E1 design (AD-6), since every later phase waits on a runtime.

B. What only the owner can unblock, in the order that frees the most work:
1. Runpod key as a network secret, and its funded balance (frees E2, then H1).
2. YouTube API consent and the channel link (frees F1 to F3 and B1).
3. Approval of the Thakurda reference sheets by name (frees G3 and fixture `D-E-3`); the flagship's visual references (frees G1's freeze).
4. A go-ahead for the first paid benchmark stage, once section 13's gates are closed. Not requested yet.
5. A Bengali reader for `D-A-2`; the publication clearance of NASA imagery; whether the live Gemini reviewer stays off.

C. The honest distance: one rejected film, no accepted film, no deployed runtime, no publishing path and no channel
data. The shortest route to a first real result is benchmark, routing, one flagship film through the frozen contract,
then the owner's publication decision. Commercial effectiveness stays unproven until real publication evidence exists.
