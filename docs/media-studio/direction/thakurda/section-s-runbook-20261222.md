# Thakurda V2, f01s008 shot 4: the one authorised run ("section S"). Reconciliation, state and runbook

Prepared 22 December 2026 at head `8346cc90` of `claude/wonderful-bardeen-s9k90x`. Preparation only: nothing was
built, forecast in a ledger, reserved, requested or dispatched while writing this, and no provider or computer of the
owner was contacted. It is not media acceptance and not a dispatch permission.

Authority, unchanged (owner sections S, T and AH, `AGENTS.md`): exactly one run, two candidates, 1344×768, scene
f01s008 shot 4 only. Treatments: (A) the anchored grey-haired neighbour addressing the principal in a close-up;
(B) the principal's own reaction with his identity and seated posture kept. No retry. Shot 7's hand correction is a
separate matter and stays on its no-generation repair path.

Shorthand used in the commands (all paths are repository-relative; `<repo>` is the checkout on the owner's computer):

```
SW=skills/earnalism-audiovisual/software          # run eav as: (cd $SW && python3 -m eav.cli ...)
T=production/audiovisual/thakurda                 # the title root (WS-B2, Codex's files)
RATES=production/audiovisual/rates.json           # WS-A2
JOB=<job id, fixed at build; e.g. edit-thakurda-section-s-<date>>
```

## 0. Short answer

The run is **not dispatchable today**, and not only because of Codex's deliverables. Seven things stand between now
and the start, in this order:

| # | Open item | Whose | Section |
|---|---|---|---|
| B1 | The compiler, the importer and the rates row bind **1328×1328**; the owner approved 1344×768. A build refuses today. | root (code, rates, mirror) + independent re-check | 1.2 (W1) |
| B2 | No fresh plans, item hashes, model-file hashes, spec, job folder or forecast exist at 1344×768. | Codex (files), root (approval) | 2 |
| B3 | No command writes the approved candidate plan files with their section S binding. | root to decide the method; Codex's files | 1.2 (W2) |
| B4 | The allocation cannot start from the command line: no runner and no listing observer are injected. | root (driver) + Codex (re-qualification on the exact bytes) | 1.2 (W3) |
| B5 | The live listing qualification on the owner's computer has not been run. | root's main session with Codex | 3, step 9 |
| B6 | Criterion 4 names 1328×1328; its restatement for 1344×768 must be recorded before dispatch. | root, independent read | 4.1 |
| B7 | RunPod fallback has no headroom (worst case about US$6.45 against about US$0.07 unreserved). Not a blocker for the Colab attempt; it decides what happens after a sixth refusal. | ledger state | 3.3 |

None of B1 to B7 needs the owner. One possible owner action is named in step 9 (a browser-started runtime as the
account-wide positive control), with an alternative.

## 1. Reconciling the register closed at `41a1d4c6`

Source: `docs/media-studio/supervision/section-s-compiler-review-r6-delta3-20261222.md` (verdict CLOSED), with
rounds 5, 5-delta and 6-delta beside it. Checked for this note: the six files of the register
(`eav/colab_jobs.py`, `eav/importer.py`, `eav/cli.py`, `eav/budget.py`, `eav/adopt.py`,
`scripts/colab_cli_job.py`) are unchanged between `41a1d4c6` and `8346cc90`; the mirror copy of the allocation
client is identical; the client's sha256 is `ba1938f90c8a4a2f3b0764115ab1cfdf82ae131b0de417fe4f1acd4137333cb5`.

Present state of the register, read from the files: **unused**. `$T/record.json` has no `section_s_run`, there is no
`$T/.section-s-authority.json`, and the title's pinned ledger (`production/audiovisual/allowance-ledger.json`) has no
authority-tagged row.

### 1.1 What the register enforces

- **One build.** `eav job edit` with a `section_s` contract in the spec writes the run into the title record
  (`section_s_run`, schema `eav.section-s-run/1`) and into an independent marker file in the title root, under a
  title lock. A second build is refused. Modal is refused outright; RunPod is refused unless the Colab run is void.
- **The contract is narrow.** Title `thakurda`, target `film-01`, key `f01s008-4`, exactly two items named
  `neighbour` and `kailas`, one candidate each, bf16 (`min_vram_gib` 70), `gpu_fallback` `none`, no mask, no canvas,
  an exact 40-hex model revision with the hash of every model file, and for each item an approved plan file whose
  approval binds the item's hash (prompt, references, size, seed, settings) and the baseline timing.
  The neighbour conditions only on the verified crop; the principal only on the frozen room plate and his anchor.
- **Reservation with an authority tag.** The build reserves the forecast on the pinned ledger with
  `{"kind": "section_s", "authority_sha256": 0344361d…c31, "contract_sha256": <run>}` before anything is written.
  The allocation, the start mark and the void each re-read that open tagged row.
- **States.** `built → attempt_started → spent`, or `built → void` and then one RunPod run with the same contract
  hash. Any return, even a held or partial one, spends the exception at the importer's entry. A late return after a
  void spends the replacement too. `close` spends a non-void run; `supersede` is refused.
- **Void only on evidence.** `eav section-s-void` accepts only: one start event, six attempt events each confirmed
  `NO_GPU_CONFIRMED` by an empty account-wide listing 30 s after the request ended, a closing empty listing 60 s
  after the last, the readings file, the outcome file, the same SDK identity throughout, and the exact bytes of the
  allocation client named in the start event. The checks run again in the locked core, at the RunPod build, at the
  request gate and at the start mark (18 of 18 evidence changes refused at both ends in the last review).
- **RunPod side.** The envelope reservation carries the tag as the suffix of `model_version`; the workflow's run
  re-checks it and refuses a request whose provider was already contacted.

What it does not prove (the reviews say so): the vendor client, a real listing, a real allocation, two real
processes at once, and a fully consistent hand-written set of evidence. The last one stays a procedure rule: root
records a void only after checking that the events were appended by the allocation run named in the start event.

### 1.2 "Not wired for production", concretely

- **W1. Size.** The register is written for the square. `eav/colab_jobs.py` refuses anything but 1328 at lines
  837–838 (`"section_s requires exact native1328, never rounded"`), 942, 1008 and 1011, 1961–1967 and 2860–2862
  (`"section_s forecast rate must explicitly bind native1328 and model revision"`); `eav/importer.py` does the same
  at 151–155, 304–309, 351 and 402; the tests fix 1328. The `edit` row of `$RATES` has neither `native_size` nor
  `model_revision`, so a section S build refuses at the forecast today (fail closed). Needed: the size made
  {1344, 768} in those places and in the tests, the two keys added to the rates row, the mirror synchronised, and an
  independent re-check. None of it touches `scripts/colab_cli_job.py`.
- **W2. Candidate plan approvals.** The compiler requires, for each variant, a directory under the title root with
  `shots/f01s008.json`, `.input.json` and `.timing.json`, approved, whose `approved.section_s` equals
  `{variant, item_sha256, baseline_timing_sha256, principal_ruling}`. `eav plan-shots` writes only
  `film/film-NN/shots/` and writes no `section_s` binding; in the tests the binding is added by the fixture. So there
  is no reviewed command that produces the two files the build needs. Needed: a small reviewed step (a script or a
  documented library call to `shotplan.approve` plus the binding) run once per variant, with root as approver and an
  independent reviewer named, and the resulting file hashes placed in the spec.
- **W3. Allocation.** `scripts/colab_cli_job.py --allocate-only --dispatcher <who>` refuses with "allocation
  disabled: no qualified injected allocation AND listing observers; no request started", because the runner and the
  listing observer are only keyword parameters of `main()` and the file's entry point passes none. Missing pieces:
  (a) a runner that turns the answer of `colab new -s $JOB --gpu A100 --high-mem` into
  `{"returned_assignment": true|false, "evidence_sha256": <64 hex>|null}`; (b) the construction of the
  already-authenticated SDK client with `settings_store = None` for `make_listing_observer`; (c) a way to launch
  both. Recommended shape, for root to decide: a separate small driver that imports the client module and calls its
  `main(..., allocation_runner=…, allocation_listing_observer=…)`, so the client's reviewed bytes stay
  `ba1938f9…`. The driver is new code: independent review, mirror, its own hash recorded in the title's decisions.
- **W4. The Colab side after an allocation.** `mark_section_s_attempt_started` exists ("Dispatcher calls BEFORE
  runtime/model execution") but its only caller is the RunPod request. On Colab the register stays `built` from the
  allocation until the importer marks the return. This is safe as far as read (a `GPU_ALLOCATED` attempt event makes
  every void refuse, and a second build is refused), but the step "allocated → mark → stage → execute → stop" is
  not named by any reviewed command, and the allocation's own result line says "no model/exec/void/fallback" for
  every outcome. The driver or a written procedure must name that step before the start, and the independent read
  must cover it.

### 1.3 The three open P3 notes

| Note | What it is | Before the real run? |
|---|---|---|
| SR5E-04 | The preliminary listing's age is unbounded; the maker declined a maximum age. The reviewer's smaller ask is the order `precondition_at <= started_at`. Exploiting it needs hand-edited evidence. | **No fix needed.** If root adds the order check, do it together with W1, before the build, never after the start (it is in the core, not in the client file). |
| SR5E-07 | The same SDK distribution visible twice gives no SDK identity, and the client then refuses to start. Safe direction; an availability matter. | **No fix.** Check it in step 9: the identity must resolve once on the owner's computer. |
| SR5F-01 | Closing a voided job at 0 units writes `ran: true` and prints "it ran but is not imported". No check reads it. | **Fix recommended before the build** (two lines in `eav/cli.py`, 7652 and 7663), or record a procedure note. It only matters on the void path, but a "ran" in the title record would contradict the void. It is not in the client file. |

Operating rule from the review, kept in the runbook: `scripts/colab_cli_job.py` is not edited between the start
event and the RunPod request, because the void is bound to its exact bytes. Stronger and simpler: every code change
of this section lands, is re-checked and is mirrored **before the build**; nothing under `$SW` changes between the
build and the settlement.

### 1.4 Records that still say something superseded

Root's own state files; listed for root's next checkpoint, not edited here.

| File | Says | Now |
|---|---|---|
| `docs/media-studio/CONTINUATION.md` lines 16, 24, 34, 45, 277 | "Integrated at `7c2a9456`, NOT dispatchable … root's void-proof tightening … the owner's Colab sign-in step; the owner's picture-size answer"; the frame question "WITH THE OWNER" | Register closed at `41a1d4c6`; size answered (section T); sign-in done (section AH). |
| `docs/media-studio/P0_CRITICAL_PATH.md` lines 81, 263, 318 | void-check fix and the owner's sign-in "still owed"; sign-in listed as an owner-only item | Both done. What is owed is B1 to B7 above. |
| `docs/media-studio/WORKSTREAMS.json` WS-B2 `next_action` | "dispatch still waits on the fresh-core fix of the void checks …, the owner's Colab sign-in step and Codex's live listing qualification; root makes no paid call during the sprint" | The first two are done; the third stands; section AH directs the coordination. |
| `docs/media-studio/HEARTBEAT.json`, `CHECKPOINT.json`, `LIVE_STATUS.md` addenda | "section S fix" as running; waiting-on-Codex entries for the re-check | Closed. |
| Pull request 136, comment 7939586835, item 2 | "the owner's own Colab sign-in step is still owed" | Done (section AH); correct it in the next comment. |
| `docs/media-studio/EXECUTION_EVENTS.jsonl` line 223 and Codex's `PAPER_PLAN_APPROVAL.json` | Plans A `f302d2f7…` and B `865b2257…` approved | True for the paper plans at the square. The size changes every item hash, so the build needs new bindings (section 2). |
| Codex's `prove/section-s-sdk-qualification-20261219.json` | Offline qualification on client `deea009b…` at `2df655ed`; sign-in and size "PENDING" | Stale: the client is `ba1938f9…`; the missing-list finding was fixed by root at `cc934f3b` and is not yet re-run by Codex on the new bytes. |

## 2. State of Codex's side (read with `git show origin/<branch>:<path>`, fetched 22 December)

| Branch (head) | Section S material |
|---|---|
| `codex/literary-v2-20261217` (`4d616a35`, 19 Dec; pull request 142) | `$T/proposals/section-s-20261219/` (23 files) and `$T/prove/section-s-sdk-qualification-20261219.json` |
| `codex/thakurda-section-s-20261219` (`f1d8c955`, 19 Dec; pull request 148) | compiler work only, since integrated and superseded by `41a1d4c6` |
| `codex/ws-b2-thakurda-af-20261222` (`85aaaf8c`, 22 Dec) | none (the two source readings and the narration splices) |
| `codex/fv1-earth-thakurda-20261220` (`de80c6dc`, 21 Dec; pull request 149) | none |

What exists, all at the **square** (1328×1328):

- Paper plans, corrected at `9d13f1fd` and unchanged at the head:
  `A_NEIGHBOUR.plan.UNAPPROVED.json` sha256 `f302d2f75302328c61b34f2ec0b632deea52d8a6e2cad714ba0254770c1271cf`,
  `B_KAILAS.plan.UNAPPROVED.json` sha256 `865b2257704a757f85d62ce43aa41bfb71e5723cbd5617316ad040f24dd97b70`.
- Paper approval by hash: `PAPER_PLAN_APPROVAL.json` (disposition `PAPER_PLANS_APPROVED_ONLY`, 18 December, record
  commit `62861c8b`), after root's independent re-check
  (`docs/media-studio/supervision/literary-section-s-plan-recheck-20261218.md`).
- Candidate descriptions (`A_NEIGHBOUR.candidate.json` `250b9ecd…`, `B_KAILAS.candidate.json` `7649faff…`):
  `native_width` and `native_height` 1328, 40 steps, true CFG 4.0, seed 1788442679, bf16, 70 GiB.
- `FIXED_SECTION4_CRITERIA.md` (sha256 `9aba910a…`), a copy of section 4 of the paper-edit review.
- `PROPOSED_MODEL_PIN.json`: revision `6f3ccc0b56e431dc6a0c2b2039706d7d26f22cb9`, status "proposed current
  upstream pin, not the historical run revision, not approved"; no model file hashes.
- `FORECAST_AND_DISPATCH_HOLD.json`: "HOLD_NOT_A_JOB_PACKET_OR_RESERVATION", forecast unknown, reservation none.

The six corrections of the paper-edit review are present in the plans at the head (checked in the plan files
themselves, not judged creatively):

| # | Correction | Where seen |
|---|---|---|
| 1 | The action is back: he speaks to Kailas babu off screen, mouth open | plan A, shot 4 subject: "grinning warmly with his mouth open mid-speech as he addresses Kailas babu seated off screen" |
| 2 | Eyeline stated | plan A: "looking screen-right and slightly up toward the established chouki side"; plan B: "looking screen-left and slightly down toward the neighbours off screen" |
| 3 | "short grey hair", "about 45" | plan A subject: "a man of about 45 with short grey hair" |
| 4 | Plan choices labelled as plan choices | both `fidelity` texts end "Section S paper edit: shot 4 shows … as a plan choice …" |
| 5 | The self-check no longer reads as root's review | `PREPARATION_VALIDATION.json` schema `eav.implementer-paper-self-check/1`, status "EXECUTED_SELF_CHECK_ONLY_NOT_ROOT_OR_INDEPENDENT_APPROVAL" |
| 6 | M1 named as the paired alternative, criteria fixed first | `B_KAILAS.*` files and `FIXED_SECTION4_CRITERIA.md` in the same folder |

What does **not** exist on any branch: plans, candidate files, item hashes or approvals at 1344×768; the model
file hashes; the edit spec with the `section_s` contract; the two approved plan directories with their bindings; a
job folder; a build manifest; a forecast; a re-run of the SDK qualification on the current client bytes; any live
listing reading. No job folder exists anywhere, which agrees with the unused register.

## 3. Runbook: from now to "both candidates fetched and imported"

Each step: owner, command, precondition, evidence, what stops the run. A step that stops the run stops it there;
nothing later is started "to save time".

### 3.1 Before the build (no money, no provider)

**Step 1. Size change of the register and the rates row.** Owner: root (WS-A2).
- Change: the places of W1; rates `edit` row gains `"native_size": {"width": 1344, "height": 768}` and
  `"model_revision": "<the approved 40-hex revision>"`; optional SR5F-01 and SR5E-04 fixes in the same change.
- Check: `(cd $SW && python3 -m pytest tests/test_thakurda_section_s_job.py tests/test_section_s_adopt_sources.py tests/test_colab_cli_job.py -q)`
  and the ordinary suite; `cmp` of every changed file against `.agents/skills/earnalism-audiovisual/…`.
- Precondition: none. Evidence: commit, test counts, an independent re-check file under
  `docs/media-studio/supervision/`. Stops the run: any failing test, a wrong-size build that is not refused, a
  mirror difference, or a change to `scripts/colab_cli_job.py` that was not meant.

**Step 2. Criteria restated for the approved size** (section 4.1 below). Owner: root, with an independent read.
Evidence: the restatement committed before the build, named by path and sha256 in the title's decisions. Stops the
run: a restatement that loosens anything.

**Step 3. Fresh plans, items and model pin at 1344×768.** Owner: Codex (WS-B2).
- Deliver on its branch: the two candidate items exactly as the spec will carry them (prompt, source, references,
  `native_size` 1344×768, steps, CFG, seed, negative), their `section_s_item_sha256`, the planner inputs and plans
  with the six corrections kept word for word, the model revision with the sha256 of every file of that revision
  (weights by the hub's recorded digests, no download needed for those), and the reason for the revision if it is
  not the one the earlier rounds ran on.
- Evidence: commit hash and file sha256 on pull request 142, repeated on 136. Stops the run: any text change in
  shot 4's subjects beyond the size (that would need a new paper review), or an incomplete file-hash list.

**Step 4. Independent approval with fresh hashes.** Owner: root approves; the reviewer is independent of the maker.
- Read: both plans against the six corrections and the size; both items against the plans.
- Write (method of W2, to be reviewed first): for each variant an approved plan under the title root whose
  `approved` carries `by`, `reviewer`, `at`, `input_sha256`, `timing_sha256` (baseline timing sha256
  `4f744c295b461b6c9d1ae00e7f44ff4c6d38cf839971dded3cbed7f484977866`) and the `section_s` binding with the
  principal ruling of pull request 142, comment 7852639719. The files live in Codex's title folder: Codex commits
  them, or the registry gives root a carve-out for exactly those paths.
- Evidence: the two `plan_file_sha256` values; a line in `$T/decisions.jsonl`. Stops the run: `by` equal to
  `reviewer`, the maker as approver, or a binding that does not equal the item hash.

**Step 5. Allocation wiring and its qualification.** Owner: root writes the driver (W3, W4); Codex re-runs its
offline SDK controls against the exact bytes (client `ba1938f9…` unless changed, plus the driver) and reviews the
driver; root does not review its own driver.
- The runner answers `true` only for a returned assignment it can hash, `false` only for the exact no-capacity
  answer (HTTP 503 after about 3 minutes 20 seconds, as recorded for the nineteen refused attempts of 17 December
  in `$T/decisions.jsonl` lines 655 to 660), and raises on everything else, so an unfamiliar answer is `UNKNOWN`.
  Its timeout is longer than the provider's own answer time. It sets `COLAB_CLI_ASSIGN_RETRIES=0`.
- Evidence: driver sha256, Codex's control matrix on the new bytes, review file. Stops the run: any control in which
  an unreadable listing reads as empty, or a runner that maps an unknown answer to "no GPU".

### 3.2 Build, forecast and reservation (still no provider contact)

**Step 6. Who builds and where.** The build writes `$T/jobs/$JOB/**`, lines in `$T/record.json` and
`$T/decisions.jsonl`, the marker file and one row in the pinned ledger. Those title paths are WS-B2's, and the
ledger row is the canonical reservation. Two ways, to be settled once on the pull request before step 7:
(a) Codex builds, after the skill at root's integration commit and the canonical ledger are on its checkout, and
hands over the job folder path and the build manifest; the ledger row must then reach the work branch unchanged
(two branches writing one ledger file is the hazard). (b) Recommended: the registry carves `jobs/$JOB/**` and the
appended lines out for root (as was done for the reference sheets of the other literary title), root builds on the
work branch, and Codex verifies the folder against its manifest. Either way the party that did not build verifies
folder, manifest, register and ledger row by hash, and Codex confirms nothing else writes the title record during
the sequence.
The checkout that builds must be the checkout that later runs the allocation and the import, because the events
are appended to the same `record.json`: a clean checkout of the work branch at the build commit on the owner's
computer (`<repo>`), with the frozen references present (`eav media-pull` for the room plate, the anchor and the
neighbours sheet).

**Step 7. Dry forecast, then the build (the reservation).** Owner: the builder settled in step 6.

```
cd <repo>/$SW
python3 -m eav.cli status --root ../../../$T                      # register "unused"; no open section S row
python3 -m eav.cli job edit --root ../../../$T --rates ../../../$RATES \
        --spec ../../../$T/specs/v2-f01s008/<section-s spec>.json --film 1 --job-id $JOB
```

- Precondition: steps 1 to 6 done and committed; `git status` clean for `$SW` and `$T`; the rates row binds
  1344×768 and the revision.
- What the build does in one step: validates the contract and both plan bindings, forecasts, checks the title cap,
  **reserves the forecast on the pinned ledger with the section S authority tag**, writes the register and the
  marker, then the job folder (`build-manifest.json`, `edit.ipynb`, `inputs.zip`).
- Evidence: `$T/jobs/$JOB/build-manifest.json` (`inputs_sha256`, `notebook_sha256`, `deadline_seconds`), the
  register line of `status`, the ledger row. Commit and push at once (register, marker, ledger, job folder).
- Stops the run: any refusal. A refused build writes nothing and may be repeated after the cause is fixed; a
  **successful** build can never be repeated, so the spec is read one last time by the independent reviewer before
  this command.

**Forecast arithmetic (computed with the code's own functions; a forecast, not a measurement of this job).**

| Term | Value | Row |
|---|---|---|
| steps × seconds per step × items × takes | 40 × 10.0 × 2 × 1 = 800 s | `rates.json` `edit.steps`, `edit.s_per_step` |
| load and decode allowance | 1,500 s | `edit.decode_s` |
| export allowance | 120 s | `edit.export_s` |
| margin | × 1.15 | `budget.MARGIN` |
| GPU seconds | (800 + 1,500 + 120) × 1.15 = **2,783 s** | |
| A100 rate | 4.5 CU an hour | `film_clips.units_per_hour_a100` (the `edit` row has no A100 rate of its own) |
| **Reservation** | 2,783 ÷ 3,600 × 4.5 = **3.47875 CU, about 3.48 CU** | |

Honest labels: `s_per_step` 10.0 was measured on 26 November on an L4 with a 4-bit transformer and offload at about
one megapixel; applied to a bf16 A100 run at 1344×768 it is a conservative forecast (RunPod's A100 measured 145 to
227 s a candidate against the 400 s assumed here). The two allowances are allowances. The 4.5 CU an hour is the
figure measured for the film-clip pilots, not for this job. The code has no size term, so the square and the wide
picture forecast the same. An existing two-picture edit row of this title is reserved at exactly 3.47875 CU, which
agrees. Title cap 600 CU with 117.53 CU counted: it fits. The notebook's own hard stop follows the same 2,783 s.
Not in the forecast: minutes an allocated GPU idles while the job is staged (step 11); keep them short.

**Reservation command and tag.** There is no separate reserve command for section S: the build of step 7 is the
reservation (`Ledger.reserve(..., authority={"kind": "section_s", "authority_sha256":
"0344361dfc7feaf4b5022276bbc14753d73baac3e93465686308fc17fa169c31", "contract_sha256": <the run's>})`), on
`production/audiovisual/allowance-ledger.json`. Read-back: `python3 -m eav.cli status --root ../../../$T`. The
dollar ledger (`docs/media-studio/spend/provider-ledger.jsonl`) is written only if the run goes to RunPod, by
`eav modal-request … --backend runpod` itself, with the tag as the suffix of `model_version`. No row is ever
written by hand.

### 3.3 Listing qualification and allocation (the owner's computer, through root's main session)

**Step 8. Unit reading.** `colab usage` on the owner's computer. Record only: read at <UTC>, and whether it covers
3.48 CU (yes or no). The figure itself is written nowhere.

**Step 9. Live listing qualification (read-only; no GPU is asked for).**

What is listed: the account's runtime assignments, all of them, by the SDK's `list_assignments()` through
`observe_existing_client` of the allocation client (reading schema `eav.colab-assignment-list/1`: `observed_at`,
`readable`, `assignment_count`, nothing else). It is not a list of GPU types. Which GPU qualifies is decided
elsewhere: the allocation asks only for `--gpu A100 --high-mem`; the job's GPU cell accepts only 70 GiB or more of
GPU memory (it checks memory, not the name; on 16 December that request gave an 80 GB A100) and stops before any
download on less; an L4 is never asked for (`gpu_fallback` `none`); H100 and G4 are refused by entitlement and are
not tried.

Commands, in order, all in `<repo>`:

```
git rev-parse HEAD && git status --short skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual
shasum -a 256 skills/earnalism-audiovisual/software/scripts/colab_cli_job.py     # must be ba1938f9…cb5 (or the re-reviewed hash)
python3 -m pip show google-colab-cli                                             # version only; Codex qualified 0.8.1
colab usage                                                                       # answers = the stored sign-in works; figure not recorded
colab sessions                                                                    # must list no live session
python3 skills/earnalism-audiovisual/software/scripts/<driver of step 5> --root production/audiovisual/thakurda --observe-only
```

The last command does not exist yet (W3): it must build the existing authenticated client with
`settings_store = None`, print `sdk_identity_of(client)` and one `observe_existing_client(client, purpose="qualification")`
reading, and write nothing. How the vendor's client is constructed from the stored sign-in without touching its
settings, history or sign-in state is exactly what Codex's review of the driver has to show; it is not in this
repository.

What qualifies:

| Control | Required result | Recorded |
|---|---|---|
| SDK identity | resolves once (`version`, `sha256`); same value on two calls (SR5E-07) | version and hash |
| Empty account | `readable: true`, `assignment_count: 0`, while `colab sessions` shows none | the reading and its hash |
| Positive control | with one known runtime alive, `readable: true`, `assignment_count: 1` | the reading and its hash |
| Account-wide scope | the known runtime was started outside the client (a notebook connected in the browser of the signed-in account) and is still counted | which way it was started |
| Unreadable cases | empty-body HTTP 200, sign-in failure and network failure give `readable: false`: Codex's offline controls on the exact bytes (step 5); not forced live | the control matrix |
| No side effect | the vendor's settings, history and sign-in files are byte-identical before and after (hashes of those files, values never printed) | yes or no |
| Timeout or kill | not tested live; the client already treats a timed-out or killed request as `UNKNOWN`, and that is not relaxed | "not relaxed" |

The positive control needs a runtime to exist for a few minutes. The cheapest is a CPU-only runtime connected in
the browser and deleted straight after (public figure in `rates.json`: about 0.07 CU an hour). That is either Codex
on the owner's computer, if it can drive the signed-in browser, or the owner's own two minutes; root does not start
a session for it without deciding that it is inside the standing authority. If no positive control can be had
before the start, the Colab attempt may still be made on the empty-account control alone only if root records that
**no void will be accepted** until the positive control exists (the first real allocation is itself the positive
control; a void without one is the case the control guards against).

Evidence: one qualification record (Codex's file under `$T/prove/`, re-read by root) with the readings, the SDK
identity, the client and driver hashes and the commit; no balance figure, no path of the owner's computer, no
account id. Stops the run: any required result missing, a listing that is not empty, a client or SDK hash that
differs from the reviewed one.

**Step 10. The allocation: six requests, at least 3.5 minutes apart.** Owner: root's main session, on the owner's
computer, started detached so that a dropped session cannot kill it half way (the pattern of
`references/colab-operations.md` section 12: `nohup caffeinate -i … > <log outside the work tree> 2>&1 &`).

```
python3 skills/earnalism-audiovisual/software/scripts/<driver of step 5> --root production/audiovisual/thakurda \
        --job $JOB --allocate-only --dispatcher "<who dispatches>"
```

- Precondition: steps 7 to 9; the register `built` on route `colab`; the open tagged reservation; `colab sessions`
  empty; nothing else using the account for the next 45 minutes (the listing is account-wide, so any other runtime
  makes the readings non-empty and the outcome `UNKNOWN`).
- What it does: a pre-start listing that must be readable and empty; one start event (start id, client sha256, SDK
  version and hash); then up to six `colab new -s $JOB --gpu A100 --high-mem` with the vendor's own retries off, the
  next request no sooner than 210 s after the previous one was confirmed, a listing 30 s after each answer, a closing
  listing 60 s after the sixth. Worst case about 45 minutes.
- Outcomes (exit code 0 only for the first):
  - `GPU_ALLOCATED` at attempt n: a runtime exists and units accrue from that request. Go to step 11 at once.
  - `NO_GPU_CONFIRMED` six times and an empty close: `$T/jobs/$JOB/section-s-allocation-readings.json` and
    `section-s-allocation-outcome.json` are written. Go to step 12.
  - `UNKNOWN` (an answer the runner does not know, a timeout, an unreadable or non-empty listing): the sequence
    stops. **No retry, no restart** ("allocation already started; reconcile, never restart"), no void, no fallback,
    and no release of a runtime that cannot be attributed. Run `colab sessions`, record what it shows, and take the
    reconciliation to the owner with the events. This is the outcome a poorly qualified runner would cause, which is
    why step 5 comes first.
- Evidence: the events in `$T/record.json`, the two files, the log. Commit and push them straight after the
  sequence ends, whatever the outcome.

**Step 11. A GPU was allocated: stage, execute, stop.** Owner: root's main session.

```
cd <repo>/$SW
python3 -m eav.cli exchange-stage $JOB --root ../../../$T                       # uploads inputs.zip, prints the two presign commands
python3 -m eav.cli exchange-stage $JOB --root ../../../$T --signed <presign output file outside the work tree>
python3 scripts/colab_cli_job.py --root ../../../$T --job $JOB --check
python3 scripts/colab_cli_job.py --root ../../../$T --job $JOB --out <folder outside any work tree>
colab exec -s $JOB -f <that folder>/$JOB.colab.py --timeout 0
colab stop -s $JOB                                                               # ALWAYS, after success and after any failure
colab sessions                                                                   # must be empty again
```

- Before `colab exec`, the start mark of W4 as the reviewed driver or procedure names it.
- The generated `.colab.py` holds signed links: mode 0600, outside any work tree, never pasted, deleted after the
  run. The store's names and the signed links are written to no file, comment or log.
- The GPU cell refuses a GPU under 70 GiB before any download. If that happens the run has had its allocation and
  returns no picture: stop the session, do not void, do not fall back; it goes to the owner as a spent or
  unresolved exception with the facts.
- Stops the run: any refusal of staging or of the check. A stopped run keeps the session stopped (`colab stop`).

**Step 12. Six confirmed refusals: the void, and why the run then waits.** Owner: root.

```
cd <repo>/$SW && python3 -m eav.cli section-s-void $JOB --root ../../../$T
```

- Precondition: root has checked that the events were appended by the allocation run named in the start event
  (commit, session log), the client file's sha256 still equals the start event's, the positive control of step 9 is
  on record, and `colab sessions` shows none. The command re-checks the rest and refuses, changing nothing,
  otherwise. It builds, starts and settles nothing.
- After a void the only continuation is one RunPod replacement with the same contract hash:

```
python3 -m eav.cli job edit --root ../../../$T --rates ../../../$RATES --spec <the same spec with "route": "runpod"> --film 1 --job-id <replacement id>
python3 -m eav.cli close $JOB --root ../../../$T --units 0 --reason "six confirmed no-GPU answers; void recorded"
python3 -m eav.cli modal-request <replacement id> --root ../../../$T --backend runpod --colab-units 0
```

  (the build reads the route from the spec's top-level `"route"`, default `colab`: `eav/colab_jobs.py` 3796 and
  3919. The replacement must compile to the same contract hash, which the build guard checks; confirm the spec form
  against `tests/test_thakurda_section_s_job.py` before typing. The replacement's build reserves its own tagged
  units on the pinned ledger; the voided job is closed at 0 units only after it.)
- **Money on RunPod.** Worst case of this job on the RunPod route: watchdog 2,783 + 900 = 3,683 s, plus 1,500 s
  start, 600 s and 1,200 s of slack = 6,983 s at the dearest ceiling of US$3.00 an hour, plus 150 GB of disk, with a
  1.10 margin: about **US$6.45** (the earlier two-picture rows of this scene were reserved at that order). The
  managed-GPU part is US$15 in all; the ledger counts about US$14.93, of which US$7.46 is the open worst case of
  another title's job. So about US$0.07 is free: the request would be refused by the ledger before any provider
  contact. It fits only after that other job settles, and only if its counted amount leaves US$6.45 (that is, if it
  settles at about US$1.08 or less). The provider's balance is also read before a RunPod request and never written.
- **Therefore: on a sixth refusal the run waits.** Recording the void is allowed (it starts nothing). The
  replacement is not built and not requested until a reservation of its whole worst case fits. A request is not
  "tried to see": a refused reservation writes no row, but the request path has by then uploaded the inputs, and a
  request refused after its reservation counts toward the two attempts a job id has. The run does not
  start on RunPod without a reservation that fits, no ceiling is raised, and more Colab attempts are not made (the
  six are the rule, and the client refuses a restart). If the headroom cannot come from the other job's settlement,
  that is a spending question and goes to the owner. The frozen contract's note that RunPod spend is not authorised
  by the contract stays on record beside the owner's standing GPU instruction; root names which of the two the
  request rests on in the title's decisions before requesting.
- Never edit `scripts/colab_cli_job.py` between the start event and the RunPod request.

### 3.4 Fetch, import, settle

**Step 13. Fetch and import.** Owner: root's main session; the importer decides, not a person.

Colab route:

```
cd <repo>/$SW
python3 -m eav.cli exchange-collect $JOB --root ../../../$T --units <CU the session used>
```

RunPod route:

```
python3 -m eav.cli modal-fetch <replacement id> --root ../../../$T
python3 -m eav.cli import <replacement id> --root ../../../$T --from <the fetched folder>
```

- The importer marks the return **first**: from that moment the exception is spent, whatever the import then
  finds. It then checks: exactly two PNGs named for the two variants, each a complete native RGB 1344×768 picture,
  the pinned revision and every model file hash, bf16 (a quantised return is refused), the input archive and the
  conditioning lineage (the neighbour's crop is the exact crop of the frozen parent; the principal's inputs are the
  frozen plate and anchor), both receipts.
- A held import is not a reason to run anything again. One picture returned, or none, still spends the exception.
- Evidence: the import record, the two stills with their sha256, the register `spent`. Commit and push.

**Step 14. Settle and close the books.** Owner: root.
- Colab: the units passed to `exchange-collect` settle the reservation; the unit figure used by the job is logged
  (a job's own cost may be written; the account's balance may not). If the job was closed without an import:
  `python3 -m eav.cli close $JOB --root ../../../$T --units <CU> --reason "<what happened>"`.
- RunPod: `python3 -m eav.cli modal-settle <replacement id> --root ../../../$T --usd <billed>` when the bill is
  readable; until then the worst case stays counted.
- One line in `$T/decisions.jsonl` with the forecast, the settled cost, the cap and the authority (sections S and
  T); `status` shows the register `spent` and no open tagged row.
- Then, and only then, the evaluation of section 4 starts. Import is not acceptance.

### 3.5 What stops the run, in one list

A refused build; a spec, plan or item that differs from what the independent reviewer read; a client, driver or SDK
hash that differs from the reviewed one; an unreadable or non-empty listing at any point; an `UNKNOWN` answer; a
GPU under 70 GiB; a failed staging check; a ledger refusal; any cap that would be passed; any second attempt of
anything that reached a provider. In every such case: stop sessions that are ours by name, change nothing else,
commit the evidence, report.

### 3.6 The unresolved state, and what the qualification's proof covers (added after the third engineering re-check)

This section replaces "stop sessions that are ours by name" above wherever the two differ.

- The driver stops a runtime, records its termination and lets the run settle only for a runtime it identified at
  the allocation: the endpoint in the entry the allocation request wrote, found among the listed runtimes. The stop
  acts on that recorded identity. If the local entry later names another endpoint, nothing is stopped.
- A runtime that was never identified is never stopped by the driver and never identified afterwards, and no
  listing, empty or not, is recorded as its termination. This covers a request with no known answer, a request
  that was cut off, a start with no answered attempt (even when no request left), a driver that stopped before the
  identification, and a listing that never showed the job's endpoint. Such a runtime is bounded by its watchdog if
  that was armed, and otherwise by nothing in the code.
- The state is then UNRESOLVED. The reservation stays open. Nothing is settled at any figure, voided, replaced by
  the fallback, built or requested a second time. `--stop`, `--reconcile` and the second line say so and name what
  to check; after an unknown answer the second line ends by itself.
- **The only way out of an unresolved state is the owner's decision after a person has checked the account**: its
  sessions (is one of the job's name listed, and is it ended there) and the units used. No code path leads out.
  The facts go to the owner as one exception; nothing is retried meanwhile.
- The allocation is refused while the local store of sessions already holds an entry of the job's name, stale or
  not, or cannot be read. The driver deletes nothing there; a person looks at it first.
- A runtime is identified only by the driver run that made its allocation request (the library takes the identity
  only with that run's token, which exists in its memory alone): `--allocate-only` run again later requests,
  arms and identifies nothing, writes only the start mark when a matched identity is already on record, and
  otherwise records RUNTIME_NEVER_IDENTIFIED and exits 2, which is the unresolved state above.
- The proof of the CPU-only qualification stands only while the watchdog's text, the arm cell, the allocation
  client, the SDK and the route are the ones it was made with. A change to any of them needs a new qualification
  before the dispatch.
- From the allocation request until the verified stop, nothing else may use this job's session name (no other person or program, in that account or on that computer).

## 4. Root's evaluation sheet (after import; root did not make the pictures)

### 4.1 The predefined rejection criteria, quoted

Source: `docs/media-studio/supervision/literary-paper-edit-review-20261218.md`, section 4 (file sha256
`488a03eea792e906d51861a688603c61a2def79060ad7843917d5babc6a077d1`); the same text is Codex's
`FIXED_SECTION4_CRITERIA.md` (sha256 `9aba910a66b6567b4faffda48041c21cd904794351688e97d20ba3fb1f1cfa9a`).

> ## 4. Rejection criteria for the first visual proof
>
> Common to either method (any failure rejects the candidate):
>
> 1. Independent canon review: 0 HIGH. Every MEDIUM is listed, and none may be about identity, the chouki or light.
> 2. Daylight: frame mean L* ≥ 65, matching the 67–78 of the scene's daylight stills; no flame, candle or night window.
> 3. Style: line and palette match the room plate and the chosen neighbouring shots; a blind reviewer does not flag it
>    off-style (R-VIS-03).
> 4. Delivery: native generation at the scene's still size (1328×1328). The candidate is not an upscaled or pasted crop,
>    checked by SSIM ≤ 0.85 against the crop resized to the same box.
> 5. Exactly one visible face. No hand, limb or mouth artefact.
> 6. A 3→4→5 contact-strip review with the timing, by an independent reviewer: the address is readable and no cut breaks
>    the geography.
> 7. A clean still is only still evidence. Motion, narration, captions, sound, the scene and the film each still need
>    their own acceptance.
>
> Neighbour close-up (the paper edit, modified):
>
> - Hair: median L* of the scalp hair ≥ 45 and at least 20 L* lighter than the moustache. The crop measures 53 against
>   17; the failed `49e06eab` has jet-black hair and would fail this test.
> - Curled black moustache, beige chadar with maroon border on his left shoulder, collared white shirt. An independent
>   reviewer judges him the same man as the crop.
> - Looking screen-right and slightly up; mouth open as if speaking.
> - Head-and-shoulders: face height 35–60 % of the frame height.
>
> Kailas reaction (M1):
>
> - Bald crown, a white tuft above each ear, white curled moustache, standing-collar kurta, chadar with two grey stripes
>   on the left shoulder (anchor `0b7f0e29`).
> - Seated on the carved chouki of shots 5 and 7, not the slatted one.
> - Looking screen-left and slightly down.
> - The expression and framing are visibly distinct from shot 1 (close-up, proud) and shot 8 (medium, drawing himself
>   up, pleased).
>
> Stop rule: if both candidates fail, the scene stays on HOLD and goes back to the owner with the measurements. There is
> no third method in the same leg, no composite and no rewording-only retry.
>
> Authority (unchanged): the paid leg needs the owner's own words, because the contract's `iterations_max` 3 is spent
> and the record says "No further round without the owner's words". The regenerated plan needs an independent plan
> review and new approval hashes. No reference is re-frozen.

Restatement for the approved size, to be recorded before the build (step 2). It changes the size named and how
three measurements are taken at a 16:9 picture; it loosens nothing. Section T covers the size only, so every other
line stands as quoted.

| Criterion | As quoted | At 1344×768 |
|---|---|---|
| 4, size | native 1328×1328 | native 1344×768 exactly (owner section T); the importer refuses any other size |
| 4, paste test | SSIM ≤ 0.85 against the crop resized to the same box | the **highest** SSIM over aspect-preserving placements of the crop, scaled to the picture's height and slid across its width, must be ≤ 0.85; for the principal's candidate the same against the anchor and the plate. Stricter than one placement, never looser. |
| Neighbour, face height 35–60 % | of the frame height | must hold on the first and on the last delivered frame of the glide (1920×1080 crop of the native picture; the range corresponds to about 33.5 to 55.4 % of the native height) |
| 2, daylight | frame mean L* ≥ 65 | measured on the native picture, as the 67–78 benchmark was, and also reported on the delivered frame |
| 5, one face | exactly one visible face | judged on the native picture, so a face the glide crops away still counts |

### 4.2 Order of the evaluation

1. Hashes first: each still's sha256 against the import record; nothing is judged from a preview.
2. Machine measurements (4.3), written down before any opinion.
3. Blind style read: a reviewer who has not seen the prompts or which picture is which, shown each candidate among
   the neighbouring stills, asked only "is any of these off-style, and why?" (criterion 3).
4. Independent canon review of each candidate (criterion 1).
5. Timed 3→4→5 continuity (4.4), by a reviewer who did not make the pictures.
6. Emotional storytelling impact (4.5), in motion with the narration line.
7. Decision (4.6). A model's read is advisory and is recorded as a model's read; no human verdict is written that
   no person gave.

### 4.3 Native-resolution inspection (each candidate at 100 %, 1344×768, no scaling)

| Point | Neighbour (A) | Principal (B) |
|---|---|---|
| File | PNG, RGB, exactly 1344×768, complete | same |
| Paste test | highest SSIM against the crop `014e6dd9…` (box [865, 295, 1130, 615] of the neighbours sheet `97fe4147…`) ≤ 0.85 | highest SSIM against anchor `0b7f0e29…` and plate `a48d434b…` ≤ 0.85 |
| Daylight | frame mean L* ≥ 65 (benchmark 67–78); no flame, candle or night window | same |
| Identity marks | scalp hair median L* ≥ 45 and ≥ 20 lighter than the moustache (crop: 53 against 17); curled black moustache; beige chadar with maroon border on his left shoulder; collared white shirt; the same man as the crop | bald crown, a white tuft above each ear, white curled moustache, standing-collar kurta, chadar with two grey stripes on the left shoulder |
| Pose and eyeline | looking screen-right and slightly up; mouth open as if speaking | seated on the **carved** chouki of shots 5 and 7; looking screen-left and slightly down |
| Framing | face height 35–60 % of the frame, on first and last delivered frame | visibly distinct from shot 1 (close-up, proud) and shot 8 (medium, drawing himself up, pleased) |
| Faces | exactly one | exactly one |
| Artefacts | mouth interior and teeth, moustache edge, ear, collar, chadar border continuity, any hand or finger at the frame edge | both hands if visible (finger count, joints), the ear tufts, the collar, the chouki's carving and its edge, limbs at the frame edge |
| Line and texture | line weight and paper texture against shots 3 and 5 at the same magnification (a 16:9 native picture may draw finer lines than the squares: note it, it feeds criterion 3) | same |
| Edges | the 12 or so native rows the 1920×1080 cover trims, and the rows the glide crops (about 734 delivered rows at the start, about 708 at the end): nothing needed for the story lies there | same |

Every MEDIUM found is listed; none may be about identity, the chouki or light.

### 4.4 Timed shot 3→4→5 continuity

Material: shot 3 still `0e202be7…`, the candidate, shot 5 still `669dbc9d…`, each rendered through the title's own
glide at 1920×1080 with its planned move (shot 3 push-in 0.04; shot 4 drift, zoom 0.03, pan −0.04, ease both;
shot 5 pull-out from 1.17), cut at the plan's times, with the scene voice and the real caption burned in. One strip
per candidate, everything else identical. The strips are rehearsal material, not a master.

| Time (scene clock) | What is on screen | What is heard |
|---|---|---|
| 10.248–15.489 s | shot 3 | "সকল লোকেই তাহাতে প্রশ্রয় দিত এবং বিশেষ আমোদ বোধ করিত।" (voice to 15.489 s) |
| 15.489–19.163 s | shot 4, the candidate (3.674 s) | "পাড়ার লোকে তাঁহাকে ঠাকুর্দ্দামশাই বলিত" (voice 15.489–18.989 s) |
| 19.163 s on | shot 5 | "এবং তাঁহার ওখানে সর্ব্বদা বিস্তর লোক সমাগম হইত;" (voice from 19.338 s) |

Checks, each answered yes or no with the frame number:

1. In-cut at 15.489 s: this boundary sits on an estimated timing row, so it is **heard**, not assumed. Does the
   picture change on the first syllable of "পাড়ার", not inside the last word of shot 3?
2. Out-cut at 19.163 s: does it fall inside the measured pause 18.989–19.338 s, with no word clipped?
3. Geography, A: shot 3 has the neighbours facing screen-right with the chouki at the right edge. Does the
   neighbour in shot 4 look screen-right and slightly up, toward where the chouki is, and does shot 5 then show the
   room with the principal where that look pointed?
4. Geography, B: does the principal look screen-left and slightly down, toward where shot 3 left the neighbours,
   and does shot 5 keep him on the same side and on the same carved chouki, with the same chadar?
5. Is the address readable without sound: can a viewer who hears nothing tell that someone is being spoken to
   (A) or spoken of and receiving it (B)?
6. Light and palette across both cuts: no jump in the daylight (L* of the three delivered frames noted), no change
   of line weight that reads as a different film.
7. First and last delivered frame of shot 4: framing criteria still met at the tightest moment (end of the drift).
8. Does shot 4 repeat shot 1 or pre-empt shot 8 (for B), and does it leave shot 8 its beat (for A and B)?
9. Caption: legible over the candidate for the whole line, not over the face.

Criterion 6 passes only if the independent reviewer finds the address readable and no cut breaking the geography.

### 4.5 Emotional storytelling impact (viewer's frame, in motion, with the line)

Asked of each strip, answered in a sentence each, before the two are compared:

1. The line names what the neighbourhood calls him. After these 3.7 seconds, does the viewer feel the affection in
   that name, or only see a face?
2. Does the shot carry the scene's double note: the neighbours indulge him and are fond of him at once? Is there
   warmth without mockery?
3. Whose moment is it? Does the treatment keep the film's point of view steady between shot 3 (them) and shot 5
   (his room full of people)?
4. Does the expression read in one glance at a phone's size, or does it need study?
5. Does the shot earn its close framing, or would the viewer rather have stayed wide?
6. Does anything in the face (the grin, the open mouth, the half-smile) tip into caricature or the uncanny when it
   moves under the drift?
7. Does the shot make shot 8's pleasure land better later, or spend it early?
8. Silent test: with the sound off, what does a first viewer say happened in these three shots?

A treatment that is clean but leaves the name's warmth unfelt is recorded as such; it does not qualify on
cleanliness alone, and the film-level acceptance stays separate either way.

### 4.6 Decision rule

Owner section S, word for word: "If both qualify, select the superior cinematic treatment under the agreed
criteria. If neither qualifies, retain HOLD, document the measured root causes and develop a materially different
recovery strategy without another paid retry."

- A candidate **qualifies** only if it fails none of the common criteria and none of its own.
- **Both qualify:** choose the superior cinematic treatment by 4.4 and 4.5. The paper-edit review's stated
  preference for a tie on those ("If both pass, prefer the neighbour close-up, because it keeps shot 8's beat for
  shot 8.") applies only when the continuity and impact reads do not separate them.
- **One qualifies:** it goes forward as shot 4's still; the other is recorded with its measured failures.
- **Neither qualifies:** HOLD. The measured root causes are written per criterion; the recovery strategy must be
  materially different (not a rewording, not a composite, not a third method in the same leg) and is developed
  without another paid retry. Any further generation is the owner's.
- Whatever the outcome: the still is still evidence only; the scene, the motion, the captions, the sound and the
  film keep their own acceptance; nothing is published; the frozen contract file is not edited; the validated
  findings and failure patterns go into the skill's lessons, as section S asks.
