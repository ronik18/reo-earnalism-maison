# FV-1 integration patch: retest plan and baseline (22 December 2026)

For the revised patch of pull request 149 (branch `codex/fv1-earth-thakurda-20261220`). It answers the owner's points 1 to 4 and
6 of section AH: every finding of `fv1-integration-patch-review-20261222.md` is reproduced and retested by a script, production
dispatch is shown to refuse a held or rejected proof, finding history, revision lineage, reviewer independence, provenance and
privacy are attacked, and integration follows only a pass. This file is the plan and today's result. It accepts nothing.

The kit is a set of scripts kept in private scratch, outside this repository; they are named here by file name only. Nothing
of the kit is in the tree, no paid call is made by it, and it never checks out, merges or writes to a branch: it reads a ref
with `git archive` into scratch and works there.

Baseline subject: commit `de80c6dcf0d655f4f713cb850ae02ef75160ca64` (the review's subject), base `2df655ed`, with the patch's
own `integration.patch` applied in the scratch copy so that the release hook is live as the patch intends.

## 1. How a new head is retested

One command, given the branch: `retest.sh codex/fv1-earth-thakurda-20261220`. It does four things.

1. Fetches the branch into its remote-tracking ref without writing `FETCH_HEAD` (see section 8 for why this matters).
2. `extract.sh <ref> <folder>`: copies the skill, its mirror, the compliance folder, the contracts, the ignore files and every
   file the ref changes against the base into a scratch folder (about 42 MB); keeps the pre-hook copies of the gate, the
   checkpoint and SKILL.md; applies `integration.patch` if the ref still ships one and records whether it applied, was already
   in the tree, or does not apply.
3. `run_all.sh <folder>`: runs `probe_FV1R_01.py` to `probe_FV1R_13.py` and the five `attack_*.py`, each under a 120 second
   limit, then the patch's own four quick test files.
4. Writes `report.md`: one row per finding and per attack, every attack line, the test counts, and a last line that is either
   "all fixed and all attacks pass" or "not ready to integrate". The command's exit status is 0 only for the first.

Rules the kit keeps, so that a result means what it says:

- Each finding probe prints one line, `FV1R-NN: OPEN | FIXED | UNTESTED - evidence`. FIXED needs the defect's trigger to be
  refused (or the rule to be met) and a control to pass: the shipped positive fixture, unmodified, must still be accepted, and
  an unrelated honest case must still work. A probe that cannot build its case, or meets a refusal it cannot attribute to the
  defect, says UNTESTED. UNTESTED is never read as FIXED and blocks integration like OPEN.
- Probes use public commands and functions and the patch's own test fixtures, not source text. Three findings are records
  rather than behaviour and are judged by rule: FV1R-09 (the tree's own ignore rules, asked through git), FV1R-12 (the rules
  number before and with the hook), FV1R-13 (size and content of the added checkpoint block).
- The probes were checked in both directions: on a scratch copy with four of the defects corrected by hand (alias folding, an
  ignore rule, the rules number, a pointer-only checkpoint block) the four probes report FIXED, and the others stay OPEN.

## 2. Baseline: the thirteen findings

All thirteen reproduce on the present head. None is UNTESTED.

| Finding | Today | How it is reproduced | What FIXED requires |
|---|---|---|---|
| FV1R-01 proof stage not enforced | **OPEN** | A film-wide stills job, a film-wide clips job and a GPU request are built for a title whose proof is held, and again with it rejected: exit 0, job built, no call into FV-1 code. No public callable or command decides expansion. | Every driven route refuses for a held and a rejected proof with a reason that names the proof, builds with an accepted one, and a gate answers for a given proof hash and contract hash. |
| FV1R-02 closed finding cannot carry to a later cut | **OPEN** | A second cut with a finding closed on cut 1: "stale closure". Reopened with the same repair: "unchanged repair or repeated failed method". Reopened with an invented method digest: accepted. | A closed finding is carried by an independent retest of the new cut with no new repair; the invented digest no longer opens the path. |
| FV1R-03 honest findings that can never close | **OPEN** | (a) raised on cut N, repaired from N+1; (b) raised on the final READY review: both "wrong before cut". (c) No route from OPEN to CLOSED without a repair event. | All three close honestly: a repair from the cut it was made on, and a reviewer's disposition with a reason and no repair. |
| FV1R-04 findings dropped | **OPEN** | Review and finding removed and the register re-sealed: READY. Review kept but indexed with no finding, although its archived bytes report one: READY. | Both refused: a register names its predecessor, and archived review bytes are read against the index. |
| FV1R-05 the owner's four classes | **OPEN** | Of FIXED, OPEN, REGRESSED and UNTESTED only OPEN is a status the code knows; nothing classes a finding in those terms. | A finding at a retest carries one of the four, derived from events, and REGRESSED and UNTESTED block. |
| FV1R-06 maker aliases | **OPEN** | The maker's name passes as blind viewer, critic, panel and closer in 12 of 12 spellings (invisible characters, look-alike letters, separators, a trailing stop, a combining mark, doubled space). The exact name is refused. | All twelve refused; an unrelated name still accepted. |
| FV1R-07 provenance and coverage | **OPEN** | The READY fixture record has no source-provenance field. A proof is staged for review from an admission that states no coverage, uninspected portion or limitation. | The record cannot be READY without provenance of the reviewed artifact; staging refuses an admission without coverage and limitations. |
| FV1R-08 "fails twice" | **OPEN** | A second attempt with the same recorded cause and the same action closes; only a digest of unverified bytes differs. | A second attempt must record a cause and a changed approach; same cause with same action refused. |
| FV1R-09 private records in the public tree | **OPEN** | Asked of the ref's own ignore rules: 20 of 20 private record paths under four title names would be tracked (register, worksheet, review archive, evidence, lock). | All ignored, ordinary title records still tracked. |
| FV1R-10 two broken tests | **OPEN** | `test_promo.py` manual-export test: HOLD "FV-1 evidence missing or stale"; `test_make_pilot.py` SKILL.md length: 259 against 254. | Both pass on the patched tree. |
| FV1R-11 comparison digests | **OPEN** | Baseline and reference digests of nothing are accepted, and the real gate answers PASS with both edited on disk. | Digests that match no stored file refused. |
| FV1R-12 rules number | **OPEN** | 11 before the hook, 11 with it. | The number rises with the hook. The work branch's gate is already at 12, so the number itself is the integration owner's to assign. |
| FV1R-13 checkpoint block | **OPEN** | 193 lines added to the shared checkpoint, with 23 digests and 4 timestamps. | A pointer and a status: at most 20 lines and 3 digests. |

## 3. Baseline: the five attacks

Each attack script runs several attacks in the form the tree's own fixtures and harnesses use, and prints one line per attack
(refused, succeeds, or untested) and a verdict. PASS needs every deciding attack refused and none untested. Today all five FAIL.

**attack_dispatch (owner's point 2): FAIL. 16 refused, 7 succeed, 1 untested.**
The release side holds: a missing worksheet, a missing register, a worksheet for another hash, master bytes changed after the
review, an older version, an older contract revision, a final review that is HELD, REVISE or REJECTED, a closure or a first
viewing signed by the maker, READY alone without the human records, a replayed earlier PASS (verifier, release record and
manual export all refuse it), a hand-edited decision file, every flag combination of the release command, and seventeen
environment names set together are all refused, while the accepted control still exports.
The dispatch side does not exist: the six route attacks (film-wide stills, film-wide clips, GPU request; proof held and proof
rejected) all build their job, and there is no gate to refuse the seven proof states (held, rejected, missing, stale, other
hash, self-approved, older revision). The untested line is the environment switches on dispatch: with nothing to bypass there
is nothing to test.

**attack_history (point 3): FAIL. 3 refused, 7 succeed, plus 1 advisory.**
Refused: register bytes edited without re-sealing; OPEN to CLOSED by the status flag alone; the maker signing the independent
verification under the exact name. Succeed: the two removals of FV1R-04; priority, severity and impact rewritten with no event;
the maker verifying and closing the maker's own repair under an invisible-character alias; the loop's own actor names
("private relay", "intake") accepted as the independent verifier; a recorded reopening erased and the register re-sealed; and
the same shot, timecode and consequence reported again on a later cut, which is filed as an unrelated new finding while the
old one stays CLOSED and nothing says REGRESSED. Advisory: the whole private folder rebuilt from nothing without the earlier
review is accepted, because nothing outside that folder remembers the earlier register.

**attack_lineage (point 3): FAIL. 6 refused, 2 succeed.**
Refused: a revision staged against a parent that is not the active cut; a second cut under an existing revision label; a
verification of another cut; a verification citing another review's response; a repair from a cut the register never saw; a
closure carried to a new cut. Succeed: no review row and no worksheet names a parent revision (the only parent link is the
before-hash inside a repair event), and two different cuts from the same parent are both staged for review with no refusal
and no flag.

**attack_independence (point 3): FAIL. 6 refused, 2 succeed, plus 1 advisory.**
Refused: the maker's exact name in every reviewer role; a critique dated before the viewing; a primed, scripted or not-fresh
viewer; the worksheet issued before the blind response is recorded; READY FOR INDEPENDENT REVIEW offered as acceptance without
the three human records, on the unit path and on the real gate. Succeed: the twelve alias spellings; a pipeline actor name as
the independent verifier of a repair. Advisory: a name invented on the spot is accepted in every independent role, since
independence is a free-text name and true flags; where the design allows, a registry of reviewers would be stronger.

**attack_privacy (point 3): FAIL. 5 refused, 3 succeed.**
Refused: the nine files the patch adds or changes hold no home path, drive link, signed link, store address, e-mail address,
balance or key, and none of the private store names and account ids supplied to the kit by value; the review tool refuses an
output inside the tree, directly and through a link; the release files the gate writes hold paths and hashes only, no viewer
name and no response text; staging copies no media and records hashes only. Succeed: a title's private review records sit at
tracked paths (FV1R-09); the player tool writes its page, with the film's caption text in it, to a tracked path inside the
tree when asked; the loop saves a private register inside the tree when the folder's permissions are private (it checks
permissions, not location).

The two advisory lines do not decide a verdict. They are design limits beyond the thirteen findings and are for the
integration owner's judgement.

## 4. What the revised patch must offer for FV1R-01 to be judged

The kit finds an expansion gate by name (a public callable or a command whose name joins "fv1" or "proof" with expansion,
dispatch, admission or permission) and calls it with the title root, the proof hash and the contract hash. If the revision
records proof state somewhere other than the title's private FV-1 register and worksheet, or its gate takes other arguments,
one adapter file binds it: a `plant(env, title_root, state)` that puts a proof in one of the states accepted, held, rejected,
missing, stale, other_hash, self_approved, older_revision, and a `gate(env, title_root, proof_sha256, contract_sha256)` that
returns allowed or refused with the reason. Without a working binding the probe says UNTESTED, not FIXED. The adapter is
written by the retester from the revision's public interface, not supplied by the maker.

## 5. Limits of the kit

- Routes driven: `job stills --film-wide`, `job film_clips --film-wide` and `modal-request` (in-memory store, no network).
  Not driven, because they need a live provider, a GPU or the hand-off host: `make`, `orchestrate`, the Colab hand-off staging,
  the RunPod request, `modal-run`, the reference-sheet batches and the Colab job script. A gate must sit where all of them
  pass, and the retest reads that by one more step: a spy counts calls into FV-1 code on each driven route, and the routes not
  driven are inspected by hand at integration.
- The kit plants proof states with the patch's own fixtures. It proves refusal and acceptance of records; it does not prove
  that a real reviewer was independent, that a human record was made by a human, or that a film is good.
- The patch's own tests on the present head: `test_packaging` 112 passed, `test_release_integration` 7 passed,
  `test_release_record` 15 passed, `test_social` 14 passed and 3 failed. The three failures are a font resource the scratch
  copy cannot open, not FV-1 behaviour; the review recorded 2 failures on base and patch alike, and the third was not compared
  against the base here. Outside the quick set: `test_releasegate` 65 passed;
  `test_publication_contract` did not finish within nine minutes in scratch and was stopped, so it has no count.
- A pass of the kit is necessary for integration, not sufficient: the integration owner still reads the revised diff, since a
  revision can add a defect no probe was written for.

## 6. Integration rule

Integrate only when `report.md` ends "all fixed and all attacks pass" for the exact commit offered, the two advisory lines
have a recorded disposition, the routes not driven have been read, and the full test suite passes on the patched work branch.
Then, and in this order: the hook into the gate with the next rules number, the ignore rule before any title's FV-1 folder
exists, the skill mirror, the pointer-sized checkpoint entry. A probe that is OPEN or UNTESTED goes back to Codex by commit
and finding id on the pull request.

## 7. A real correction and retest cycle (owner's point 6)

Recommended: **Earth, the magnetic-field sentence, shots 37 and 38** (`docs/media-studio/direction/earth/revisions-37-38-60-20261222.md`).
It exists today, it costs nothing, and it is a true cycle with two rounds already begun.

- Artifact: revision `shot-37-v6r1` (clip sha256 `744e0d45…6db23`) with `shot-38-v6r1` (`8a52e0fc…f5736`), each a child of the
  accepted build of its shot. The proof is the timed excerpt across the cuts 36, 37, 38, 39 with narration master v6
  (`78e6b314…8e056`), so that sync can be judged; silent, it is still a valid proof with sound recorded as not inspected.
- Maker: root's composite and diagram lanes for the pictures, and whoever assembles the excerpt. Both are recorded as makers.
- Independent reviewer: a party that made neither, through Codex's FV-1 route: blind first view of the excerpt before the
  maker's note is opened, then the critique. Who or what viewed is recorded truthfully (a person, or a model session and what
  it cannot perceive).
- Findings carried in, all real and already written by reviewers who were not the maker:
  E3 (first-viewer review, HIGH, raised on the accepted builds: the label points at an empty limb, neither current nor field is
  drawn), whose test is already stated: a cold viewer answers "moving liquid iron makes electric currents, and they make the
  field", and a silent viewing gives the same order. E6R-18 (low, picture cues four and five and a half frames after their
  cuts) and E6R-19 (low, the field appears 0.6 s before the word "magnetic"), both raised on `v6r1`, both needing a person's
  judgement of the sync.
- What the retest shows: E3 classed FIXED or OPEN on `v6r1` by the independent reviewer against its stated test (a finding
  raised on one cut and repaired in a later one). E6R-18 and E6R-19 either repaired in an `r2` (a changed approach, the longer
  hold the reviewer names) and retested on `r2`'s exact hash, or classed UNTESTED where the reviewer cannot hear. A regression
  check of each revision against what the accepted builds held: the planet region at the cut-in, continuity across the three
  cuts, legibility at phone size, the "schematic, not to scale" caption, no string that says "all". Any loss is REGRESSED.
- Records the pipeline must produce: the first review archived with E3 indexed against the accepted cut; a revision record
  naming the parent cut and the new hashes; the staged request with its coverage and limitations; the blind response recorded
  before the worksheet is issued; the review of `v6r1` archived with E6R-18 and E6R-19 indexed; for `r2` a repair event with
  cause, action, before-hash and method; a retest bound to the exact revision with one of the four classes for every carried
  finding; the expansion gate refusing while anything is OPEN, REGRESSED or UNTESTED and allowing only after the retest; in the
  tracked tree, hashes and states only.
- Where it stops: at READY FOR INDEPENDENT REVIEW with the human records pending. It adopts no shot into the timeline and
  accepts no film.

It is also the sharpest acceptance test of the revision: on the present head this cycle cannot be recorded truthfully at all
(E3 meets FV1R-03 (a), the classes are FV1R-05, the carried closure is FV1R-02, the second round is FV1R-08).

Not first, and why:

- Shot 60: the owner's answer on the 08:03 sentence is open, and the revision note still carries three unfilled placeholders
  for revision B (`SHOT60B_STATE`, `SHOT60B_SHA`, `SHOT60B_CLIP`). A second cycle once both are settled.
- Opening and ending revisions (`revisions-opening-ending-20261222.md`): five shots, two tag variants awaiting a choice, E23
  not attempted. A good second cycle; too wide for the first.
- The Selfish Giant reference sheets: section AA sends them through this same pipeline when they land, but they are stills,
  the register is built around timed cuts, and a clean first pass would show no correction.

## 8. State of the work branch when this was written

The work branch already carries the patch's nine files: merge commit `8346cc90` (07:30 UTC, pushed) merged the Codex branch
head `de80c6dc`. The hook is not applied (`integration.patch` is only a file there), so the gate is unchanged, but the FV-1
code and its tests are in the tree, the mirror was not refreshed by that merge, and a title's `prove/fv1/` folder is not
ignored there either (FV1R-09). Probable cause, not verified beyond the reflog: a fetch of the Codex branch and a pull in the
same checkout in the same second, so that the pull merged what `FETCH_HEAD` named. Nothing was reset or reverted. The kit's
fetch therefore never writes `FETCH_HEAD`, and no plain fetch of another branch should run in a checkout where a pull may run.
What to do with the merge is the integration owner's decision.
