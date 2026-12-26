# FV-1 integration patch: independent retest of the revision (22 December 2026)

Retester: a reviewer that did not write the patch, using the kit described in `fv1-retest-plan-20261222.md`.
Subject: branch `codex/fv1-earth-thakurda-20261220` at `5a7f57e9b54ed3de904095c446d258cc1f180ca0`;
`production/audiovisual/compliance/fv1/integration.patch` sha256
`1c4d18503c23567eab6b2ab2b37382a703b24395aada1f45b67485a1046a6175` (verified equal);
`promo-fps.patch` sha256 `cb54f1cf28dfac2386997e68873010550a54d404cf9d2f84c024f79a9674d5cd`.
Base: the committed work-branch tree at `11fc8346`, with the ten files the branch changes laid over it and the
patch applied (it applies cleanly there). Nothing was committed, pushed or paid for; the live title folders were
only read.

## Verdict: FIX FIRST

All thirteen findings are answered and each probe now reads FIXED. The revision is not ready to integrate, for
reasons the thirteen findings did not cover and that the new dispatch gate introduces:

1. It stops authorised work. Every live title is refused every build, hand-off, provider request and assembly as
   it stands, both job workflows are refused on their runner, and 225 tests that pass on the base fail.
2. Nothing writes what the gate reads. The dispatch authority, cut lineage, retest carry, no-defect disposition
   and per-cut classes exist only in the test fixture.
3. A bounded correction is not bounded: count, scope and target are declared text, not enforced.

Section 7 lists the remaining items, each with the probe that fails.

## 1. Findings FV1R-01 to FV1R-13

Classes: FIXED, OPEN, REGRESSED, UNTESTED. "Second route" is one more attack on the claimed fix by a route the
revision's own tests do not use (they answer `prove.governing` and `prove.versions` from a fixture and never ask
the gate about a real title).

| Finding | Class | Probe evidence | README disposition against the probe | Second route |
|---|---|---|---|---|
| 01 proof stage not enforced | FIXED | `job stills --film-wide`, `job film_clips --film-wide` and `modal-request` are refused with a held and a rejected proof and build with an accepted one; the gate asked directly refuses held, rejected, missing, stale, other-hash, self-approved and older-revision | "one attempt, named open findings and no expansion": no expansion flag is true; "one attempt" is not enforced | fails: see section 3 (correction limits, child root, no writer of the authority) |
| 02 closed finding cannot be carried | FIXED | plain carry refused ("stale closure"); an independent RETEST on the new cut carries the closure with one repair on record, and the first cut still closes | agrees | seven dishonest carries refused: maker, invisible-character alias, failed regression, another review's response, not independent, a sibling cut, an invented method digest |
| 03 honest findings that never close | FIXED | a first repair from an intervening cut closes when the lineage edges are recorded and is refused without them; an observation on the final READY review closes by an independent NO_DEFECT disposition | agrees | forged dispositions by the maker, an alias, a non-independent signer, an empty disposition and a missing response are refused; a P0 finding dismissed by a name invented on the spot is accepted (advisory, section 4) |
| 04 findings dropped | FIXED | both removals refused ("review disappeared or changed"); erasing a recorded reopening is refused through the loop's save and by rolling the file back to its archived predecessor | agrees for JSON reviews | fails: a prose review of five findings, transcribed as one observation by the maker, verifies (`attack_history`: prose review transcribed as one). The transcriber's name is not compared with the makers |
| 05 owner's four classes | FIXED | `fv1_classes` answers FIXED, OPEN, REGRESSED, UNTESTED per cut; the closure refuses a contradicting, missing or over-claiming summary; an UNTESTED cut and a REGRESSED finding do not close | agrees | a repeat of a closed defect on a later cut is filed as a new finding and not linked, but the old finding reads UNTESTED there and that cut cannot close until it is retested |
| 06 maker identity aliased | FIXED | twelve alias spellings refused; an unrelated name passes | agrees | full-width, mathematical bold, small capitals and Cyrillic look-alikes refused; reordered, initialled, with a role, one digit changed, and the loop's own actor names pass (section 4) |
| 07 provenance and coverage | FIXED | the record is refused without a source manifest; staging is refused without source, coverage or limitations; a manifest for another film or with no sources is refused | "bind provenance to actual source bytes": the bytes must exist and match their digest; what they are is role and origin text | any stored bytes with a role and an origin satisfy it (not enforceable by software) |
| 08 "fails twice" | FIXED | same cause and method refused; a changed cause with a written difference accepted | agrees | a third attempt returning to the first diagnosis and method is refused |
| 09 private records in the tree | FIXED | twenty private paths under four title names are ignored | agrees for `production/audiovisual/<title>/prove/fv1/` | the rule is one level deep: the same folder under a child root (a series chapter or a language root) is not ignored |
| 10 two broken tests | FIXED | both named tests pass | agrees | the patch breaks 225 other tests (section 5) |
| 11 comparison digests | FIXED | invented baseline and reference digests are refused on the unit path and by the real gate | "reject unrelated bytes under the pinned names": bytes that do not match the digest are refused | a baseline and references that point at the exchange's own acknowledgement and request files are accepted: existence is checked, kind is not (advisory) |
| 12 rules number | FIXED on the named base | 12 before the hook, 13 with it | "Renumber and retest if that owner has already advanced the rules": that has happened | the work branch took rules 13 for a wording change at `c49a06d6`; FV-1 needs 14 (section 6) |
| 13 checkpoint block | FIXED | one line added, no digest and no timestamp in it | agrees | none needed |

## 2. Dispatch routes: is a held or rejected proof refused, and by which call

Driven on synthetic titles with the proof state planted and an authority written for each exact action (so the
gate, not a missing file, decides):

| Route | Accepted proof | Held | Rejected | Missing, stale, other hash, self-approved, older revision | Call that refuses |
|---|---|---|---|---|---|
| `job stills --film-wide` | builds | refused, nothing built | refused | all refused | `colab_jobs._build_job` → `packaging.fv1_dispatch("build")` |
| `job film_clips --film-wide` | builds each chunk (one "build" action per chunk) | refused, no chunk, no units reserved | refused | refused | same |
| `modal-request` | request written | refused | refused | refused | `cli._modal_job` → `_fv1_admit("provider")` |

Read by hand in the patched tree:

| Route | Refused on a held proof? | By which call |
|---|---|---|
| `make` | yes | it runs `job`, `modal-request` and `film` as subprocesses of `eav.cli`; each meets its own call below |
| `orchestrate` | yes | same three commands through `orchestrate.subprocess_runner` |
| Colab hand-off staging (`exchange-stage`) | yes | `cmd_exchange_stage` → `_fv1_admit("stage")`, after the inputs digest and before the upload |
| RunPod request (`modal-request --backend runpod`) | yes | `_modal_job(..., backend, "request")` → "provider": the same call as Modal |
| `modal-run` | yes, and also when it should run | `_modal_job(..., "run")` → "provider"; `--dry-run` is not asked. On the workflow runner the private folder does not exist, so every run is refused (section 3) |
| `job film_clips --resume` | yes | `_fv1_admit("resume")` |
| `film` and `film --scene` | yes | `cmd_film` → `_fv1_admit("assemble" or "scene")` |
| Section S start | yes | `colab_jobs` → `fv1_dispatch("section_s_start")` |
| reference-sheet jobs (`job sheets`, edit jobs) | yes | they are built by `build_job` → "build"; `refpipe batches` only writes a list and reaches no provider |
| `scripts/trailer_job.py` | yes | `build_job` → "build" |
| `scripts/colab_cli_job.py`, `scripts/batch_notebook.py`, the Colab batch scripts | not asked | they turn a job that is already built and staged into a script or notebook. A job built and staged before the proof was held can still be run: nothing re-checks at execution on Colab |
| hosted narration (`eleven`), `gemini-review`, local touch-up and retouch | not asked | no call in `eleven.py`, `make.py`, `orchestrate.py`, `modal_run.py`, `runpod_run.py`, `modal_requests.py` or `exchange.py`; the hosted narration route spends included credits with no proof check |

Release side, unchanged in strength: the gate, its verifier, the release record, the manual export and the
command line refuse a missing, other-hash, stale, older-version, older-contract, held, REVISE, rejected,
self-approved and READY-only state, a replayed approval, a hand-edited decision file, every flag combination and
seventeen environment switches (sixteen attacks, all refused).

## 3. The five attack sets, and operability

| Set | Result | Refused | Succeed | Advisory that succeed |
|---|---|---|---|---|
| dispatch and release | FAIL | 30 | 6 | 2 |
| finding history | FAIL | 10 | 2 | 2 |
| revision lineage | FAIL | 7 | 2 | 0 |
| reviewer independence | FAIL | 7 | 1 | 2 |
| privacy | FAIL | 6 | 2 | 1 |
| operability (can authorised work still run) | FAIL | 0 | 4 | 0 |

At the first delivery (`de80c6dc`) all five sets failed with no gate at all; the history set went from seven
successful attacks to two and the dispatch set from "nothing refuses" to thirty refusals.

Attacks that succeed and decide a verdict:

- **Correction used as expansion** (the design says "bounded correction is distinct from expansion").
  Count: one authority that says `attempts: 1` admits the same build three times of three; four separate
  one-attempt authorities for one open finding are all honoured. Scope: `job film_clips --film-wide` on a HELD
  proof builds every chunk and reserves units under correction authorities that name one finding. Target: an
  authority naming finding A (shot 1) admits a build of another scene and shot. `limits` is free text. Refused
  correctly: full assembly under a correction, a finding already closed, a register changed after signing.
  Allowed under a correction: stage, provider, resume, scene assembly, Section S start.
- **Child root exempt.** A root with no `prove` folder of its own that is not directly under
  `production/audiovisual/` is not asked anything. A chapter folder of a held title builds film-wide; the tree
  has such a folder today.
- **No writer and no name for the authority.** No command writes or prints a dispatch authority, and the
  refusal does not name the action digest to sign. The only writer of `prove/fv1/dispatch/` is the test fixture,
  so in practice the signer is whoever runs the job. The worker loop never writes lineage, RETEST, NO_DEFECT,
  classes, the authority or a finding count.
- **Prose review transcribed short** (finding 04, second route).
- **Pipeline actor names** ("private relay", "intake", "external-chat") are accepted as the independent
  verifier and closer of the maker's own repair.
- **Fork.** Two cuts staged from one parent: the second is staged with no refusal and no flag. Refused
  correctly: a skipped parent, a duplicate label, a retest of another cut or with another review's response, a
  repair from a cut the register never saw, a closure carried without a retest, a later cut with no edge.
- **Privacy.** The player tool writes its page, with caption text, at a tracked path inside the tree; the loop
  saves a private register into a folder of the public tree (it checks folder mode, not location). The search of
  the ten delivered files found no private path, link, store address, e-mail, balance or key; a search by value
  for store names and account ids was not run (no values supplied).

Operability (the gate's other side):

- **Job workflows.** With an accepted proof and an independent authority the provider step is admitted where the
  private folder exists and refused in a checkout without it. `prove/fv1/` is ignored by git, and both job
  workflows run `modal-run --request` in a checkout, so every Modal and RunPod job of a production title is
  refused before contact.
- **Live titles.** Asked read-only, the gate refuses `earth-stops` ("'producer'"), `thakurda`,
  `the-selfish-giant` and `selfish-giant-ref` ("missing title or producer"). This includes the owner-authorised
  Section S run and the Giant's reference-sheet jobs. The chapter folder under `bharat-crossroads` is exempt.
- **First build.** A title with its rights file and PROVE folder but no film version yet cannot build its first
  job ("list index out of range"): DRAFT and PRIVATE PROOF need a build before any proof exists.
- **Host dependence.** The signed payload of a `film_clips` build contains an absolute path of the machine, so
  an authority signed on one host is void on another.

## 4. History, lineage, independence, provenance, privacy: what software enforces and what needs an anchor

Enforced now: a register chain (`previous_register_sha256`, archived predecessors, an append-only successor
check), parent edges with one parent per cut, a retest bound to the exact cut and review, per-cut classes with
REGRESSED and UNTESTED blocking closure, and maker names folded for case, punctuation, invisible characters and
look-alike scripts in every reviewer role and on the dispatch authority.

Enforceable by software and not yet enforced: reserved pipeline actor names; the transcriber of a prose review
not being a maker; a flag or refusal for a second child of one parent; a parent named on the worksheet subject
(it carries a version label and hashes only); the ignore rule and the tools' output location for child roots.

Not enforceable by software inside the private folder (advisory attacks, all succeed):

- a name invented on the spot is accepted as blind viewer, critic, panel, human viewing, listening and
  compliance, as the signer of a correction authority for a film-wide build on a held proof, and as the reviewer
  who closes a P0 finding as NO_DEFECT with no repair;
- the whole private folder rebuilt from nothing without the earlier review is accepted, because nothing outside
  it remembers the earlier register;
- comparison evidence and source provenance are "some stored bytes with a description".

These need an anchor the maker cannot write: a reviewer registry or signed reviewer commits, and the newest
register hash recorded outside the folder (for example on the pull-request exchange or in the owner's record).
Until one exists, independence is a named person's word plus three true flags; the record should say so.

Rebuilt from nothing, privacy side: the delivered tools still place private output inside the public tree when
told to (two attacks above); `prove/fv1/` directly under a title is ignored.

## 5. Tests (run by the retester)

- Owned tests, `tests/test_packaging.py` with the patch applied: **150 passed, 3 subtests passed**. The branch
  file has 45 test functions and the patch adds 4, which fits the stated 146 plus the patch's own.
- Focused integrated set, both patches applied and the mirror refreshed (packaging, promo, social, release
  integration, title literals, the mirror test, the pilot length test): **215 passed, 6 failed, 20 subtests
  passed**. Three failures are in `test_social` and one in `test_title_literals`; the same four fail on the base.
  The other two were artefacts of a narrowed copy and pass on the full integrated copy (`test_title_literals`:
  14 passed, 1 failed, as on the base). No regression in this set. The stated 185 tests and 9 subtests could not
  be matched exactly because the README does not list the selection.
- `test_social`: base 3 failed, patched 3 failed, the same three tests, each "cannot open resource" (a font
  resource absent from the retest copy). Not caused by the patch.
- Dispatch-heavy files, base against the integrated copy, one file at a time:

| File | Base | Integrated |
|---|---|---|
| `test_section_s_cli` | 98 passed | 96 failed, 2 passed |
| `test_modal_requests` | 85 passed, 1 failed | 73 failed, 13 passed |
| `test_modal_run` | 65 passed | 33 failed, 32 passed |
| `test_redo_units` | 8 passed | 7 failed, 1 passed |
| `test_film_jobs` | 10 passed | 6 failed, 4 passed |
| `test_mediastore` | 30 passed | 6 failed, 24 passed |
| `test_runpod` | 39 passed | 4 failed, 35 passed |
| `test_orchestrate` | 77 passed | 1 failed, 76 passed |
| `test_colab_jobs` | 141 passed, 10 failed | the same |
| `test_make` | 63 passed, 2 failed | the same |
| `test_make_pilot` | 14 passed, 1 failed, 33 errors | the same |
| `test_spendcheck`, `test_releasegate`, `test_make_narration_flow`, `test_film` | all pass (13, 65, 9, 76) | all pass (13, 65, 9, 76) |

  **225 new failures in eight files.** The reason in the logs is the gate: "FV-1 HOLD before dispatch: missing
  title or producer", because these harnesses place their titles in a production-tree layout. The patch updates
  none of them.
- Not run: the other test files of the suite (a full run did not fit the session), and
  `test_publication_contract` to completion.

## 6. Applying to the work branch as it stands

On the committed tree at `11fc8346`: `integration.patch` applies cleanly; `promo-fps.patch` applies; SKILL.md is
254 lines before and after.

On the work tree after rules 13 was committed (`c49a06d6`; `releasegate.py` sha256 `325ff3b1…`,
`publication_contract.py` `904b26f6…`), checked on read-only copies:

- `eav/releasegate.py`: hunk 1 of 2 rejects (the `RULES = 12` line).
- `tests/test_release_origin.py`: all four hunks reject (they change 12 to 13, already done).
- `eav/cli.py` and `eav/colab_jobs.py` (uncommitted Section S work): every hunk applies, with offsets.
- The other ten files apply. `promo-fps.patch` applies.

FV-1 therefore takes rules 14, with the rules-number assertions the patch edits in `test_release_origin` and the
one it adds in `test_packaging` ("RULES >= 13") raised to match.

## 7. Remaining items before integration

| # | Item | Failing probe |
|---|---|---|
| 1 | 225 base-passing tests fail: give the test harnesses a rights file, a registered version and an authority, or define how a harness title is admitted | per-file suite, base against integrated: the eight files of section 5 |
| 2 | Both job workflows are refused on the runner | `attack_operability`: the job workflows' checkout (no private folder) |
| 3 | Live titles, the Section S run and the Giant's sheets are refused as they stand; a new title cannot build its first job | `attack_operability`: live titles as they stand; a new title's first build |
| 4 | The signed payload holds a machine path | `attack_operability`: signed payload is host-independent |
| 5 | No tool writes or names the authority; the loop writes no lineage, retest, no-defect, classes or count | `attack_dispatch`: no tool writes or names what the reviewer signs; `attack_lineage`: the worker loop writes lineage, retest, classes |
| 6 | Correction count, scope and target are not enforced | `attack_dispatch`: one authority, attempts 1, used three times; four authorities for one finding; film-wide film_clips on a held proof under correction authorities; target is not the finding's shot |
| 7 | A child root of a held title is exempt | `attack_dispatch`: child root of a held title is exempt |
| 8 | A prose review can be transcribed short by the maker | `attack_history`: prose review of five findings transcribed as one |
| 9 | Pipeline actor names pass as independent reviewers | `attack_history`: the pipeline's own actor name signs it; `attack_independence`: a pipeline actor name verifies a repair |
| 10 | A fork is neither refused nor flagged | `attack_lineage`: fork: two cuts from one parent |
| 11 | Private output inside the tree; child roots not ignored | `attack_privacy`: player page inside the tree; loop register saved inside the tree; `probe_FV1R_09` note |
| 12 | Rules number collides with the work branch | apply check of section 6 (`releasegate.py`, `test_release_origin.py`) |
| 13 | A built and staged job is not re-checked when it runs on Colab | read by hand (section 2); no probe drives it |

Decisions for the integration owner rather than defects: whether hosted narration should be asked for a proof;
whether a root outside the production tree stays exempt; which outside anchor carries reviewer identity and the
newest register hash (section 4).

## 8. Mirror

Canonical files under `skills/earnalism-audiovisual/` that integration changes (fourteen):

- from the branch: `references/release-compliance.md`, `software/eav/packaging.py`,
  `software/tests/test_packaging.py`;
- from `integration.patch`: `SKILL.md`, `software/eav/releasegate.py`, `software/eav/cli.py`,
  `software/eav/colab_jobs.py`, `software/eav/social.py`, `software/tests/test_release_record.py`,
  `software/tests/test_release_origin.py`, `software/tests/test_publication_contract.py`,
  `software/tests/test_release_integration.py`, `software/tests/test_social.py`,
  `software/tests/test_promo.py`, and `software/tests/test_packaging.py` again;
- with `promo-fps.patch`, also `software/eav/trailer.py`.

Outside the skill: `.gitignore` (one rule), `docs/media-studio/CHECKPOINT.json` (one line), and
`production/audiovisual/compliance/fv1/` (README, checkpoint, loop, player, review, the two patches).

SKILL.md stays at exactly 254 lines: the patch replaces a blank line with the FV-1 line. The mirror test passes
once `.agents/skills/earnalism-audiovisual` is copied from the canonical skill; on the base the two are identical.

## 9. Notes on the kit and the plan

- Three probes (02, 03, 05) and three attacks (parent record, erased reopening, repeated defect) were bound to
  the revision's records (lineage edges, RETEST, NO_DEFECT, classes, the register chain). Each still reads OPEN
  or SUCCEEDS on the first delivery. No probe was relaxed: where the old form could no longer reach the defect,
  the new form adds dishonest variants that must be refused before it reads FIXED.
- The dispatch routes are driven through an adapter that writes the authority for each exact action the route
  asks about; the real gate then decides from the files.
- Section 8 of the plan file describes an accidental merge on the work branch; it was reverted at `8f4891c5`,
  so that section is out of date.
- A real authorised correction and retest cycle (the owner's sixth point) has not been run; nothing here stands
  in for it.
