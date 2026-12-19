# Fourth independent adversarial review: release-gate follow-up `d19f3984` (compliance, PR 144)

Written 2026-12-18, probes run 10:41Z to 10:53Z UTC. Reviewer: independent, read only. Code under review: commit
`d19f3984` ("Bind narration assembly and reviewed music use to release evidence") in the detached read-only worktree
`(scratch)`, merge base `4a10f5f66863`. Nothing in any repository checkout or
worktree was edited, committed or pushed; no network call and no paid call was made. Every probe ran on the shipped
synthetic fixture builders in temporary folders, or on copies of the Earth title under the scratchpad. This is not
legal advice, not a release decision and not acceptance of any film.

**Verdict: MERGE AFTER FIXES.** The commit is mostly a tightening: rules go to 4 (older decisions stale); a music
generation record is now hash-bound and its output digest must equal the row's bytes; weight maps must be non-empty
maps of exact digests; a small list of floating revision words is refused; transitive AI-voice ancestry through one,
two or three bridge rows of any kind label now FAILs when the end row is relabelled human or public domain (N11: FAIL
here, PASS at the merge base); the Earth narration chain (selection, timing, assembly receipt, heard takes, sample
placement, dependency set, approval hash) is checked in detail when it is used. No P0. But two P1s remain. (1) The
one acceptance the commit adds, a "reviewed open-weight basis" in place of a quoted commercial-use clause, rests on
three rights reviews that the producer can sign itself, although the code's own docstring says independence is
checked elsewhere (it is not). This must be fixed before merge, because it is the only input the new code accepts that
the old code refused. (2) The narration chain is opt-in: drop two optional fields and the generic route takes over,
where a heard AI take can have no ledger row at all, and a whole AI narration can be recorded as human with no
generation or entitlement evidence. This is pre-existing (passes at the merge base too), but it defeats the commit's
stated purpose and its reference text; fix it before any title's narration relies on a gate PASS.

Open P0: none. Open P1: CR4-01, CR4-02. P2: CR4-03, CR4-04, CR4-05. P3: CR4-06, CR4-07, CR4-08.

Evidence names: `N..`, `M..`, `S..` are probes in `the reviewer's scratch folder `
(`probes_narr.py` -> `probes_narr.out`, `probes_narr2.py` -> `probes_narr2.out`, `probes_music.py` ->
`probes_music.out`; the same probes against the merge-base code: `base_narr.out`, `base_music.out`; Earth: `earth.py` ->
`earth-{NEW,BASE}-{earth-stops,earth-stops-wt}.json`). Every probe runs the real `releasegate.decide` (all eleven
gates plus `publication_contract.evaluate`, no validator doubles). Line numbers are of the worktree files
`skills/earnalism-audiovisual/software/eav/*.py`.

## 1. Earlier findings this commit touches

| Finding | State after d19f3984 | Evidence |
|---|---|---|
| CR3-06 AI provenance is a declaration | PARTLY improved, still open for root rows | Transitive taint added (publication_contract.py 1048-1062, 1124-1129): N11 three-hop bridge with kind `data` ending in `human_authored`: FAIL (base: PASS). Case/whitespace kinds (`Voice`, ` voice`, `VOICE`): FAIL/HOLD (N12). But the taint starts only from rows already typed AI, or from hashes the narration record lists that are typed AI; a take row relabelled `human_authored`, `ai_generated: false` with no generation block is not a source: N05b PASS (see CR4-01). |
| CR3-03 synthetic narrator exported without disclosure | CLOSED for YouTube by the house rule already merged | `containsSyntheticMedia: false` FAILs (publication_contract.py 618-619). N05b shows `disclosure.synthetic_voice: false` still passes the decision when the ledger has been relabelled; the YouTube payload still carries the flag. |
| CR3-10 who decided is unauthenticated | Still open, and now load-bearing for music | M04 (CR4-02). |
| CR-12 AI music recorded as exclusively owned | CLOSED, unchanged | The basis route additionally HOLDs unless `exclusive_claim: false` and `exclusive_claims.result: not_claimed` (releasegate.py 365-367); shipped tests cover it. |

## 2. Findings

### P1

**CR4-01 (P1) The narration chain is optional; heard AI takes need not be in the ledger, and a whole AI narration can
be recorded as human.** The chain (`narration_chain`, publication_contract.py 926-1026) runs only when
`narration_join` is true: the master's bytes equal `voice/narration-verification.json`'s `master_assembly`, or the row's
`creation` has a `narration` key, or its creation receipt has schema `earth-stops.narration-master/1` (1131-1142). All
three are written by the producer. `master_assembly` is itself optional (1063: `if ... "master_assembly" in
narration`). With them omitted, the master falls back to the generic `script_synthesised` route, which compares the
creation verification with the declared `dependencies` only. Nothing anywhere requires the takes listed in the fixed
narration-verification record to be rows of the ledger, or to be in the audio role's dependency closure.
Reproductions (all from the shipped `install_narration_assembly` PASS fixture):
- N01: `master_assembly` and `creation.narration` removed, creation receipt replaced by any JSON with another schema:
  **PASS**.
- N02: N01 plus take `p12-t01` deleted from the ledger, inventory and master dependencies, while it stays in
  narration-verification's `takes` (heard, on disk, in the assembly record): **PASS**. One AI take with no generation
  receipt, no entitlement and no licence row is in the published narration.
- N03b: all twelve AI takes deleted from the ledger; master `script_synthesised` with no upstream; destination
  `uses_ai: false`: **PASS**.
- N05b: twelve takes and the master relabelled `human_authored`, `ai_generated: false`, generation blocks removed,
  `disclosure.synthetic_voice: false`, `uses_ai: false`: **PASS** (the YouTube payload must still say
  `containsSyntheticMedia: true` by the house rule, so the platform label survives; the voice entitlement and the
  disclosure record do not).
- Same four at the merge base: all PASS (`base_music.out`, `base_narr.out`), so this is not a regression; it is the
  gap the commit set out to close. `release-compliance.md` (rules 4 section) says the master_assembly binding holds
  "independent of asset kind labels or optional adapter fields" and that "A bare hash list, relabelled asset kind,
  intermediate bridge ... cannot replace this chain": N01/N02 show both sentences are not true of the code.
The fix should guarantee, in `publication_contract.inventory` (no Earth-only schema needed):
1. every take in `voice/narration-verification.json` `takes` has exactly one used ledger row with the same sha256, of
   kind `voice`, inside the dependency closure of the `audio` role; otherwise HOLD on `voice.licence`;
2. the narration record types where its takes came from (for example `generator: {provider, model}` per take, or a
   top-level one copied from the takes-selection `model_id`), and a typed generator makes the matching ledger row
   `ai_generated: true` with origin `ai_generated`/`ai_assisted` mandatory (FAIL on a human/public-domain label, as for
   known AI script sources at 1166-1170); a narration record with no generator field HOLDs;
3. when the record lists more than one take, or the audio root's sha256 is not one of the takes, `master_assembly` is
   mandatory and the chain runs; and N01, N02, N03b, N05b become negative tests.

**CR4-02 (P1) The new "reviewed open-weight basis" accepts reviews made by the producer.** This is the one input the
commit newly accepts: `commercial_use: yes` without a quoted clause now passes when `commercial_use_basis` is
`open_weights_no_extra_output_commercial_restriction_identified` and three rights reviews are PASS and bound
(releasegate.py 332-369, 421-423). `_reviewed_commercial_basis` uses `_decision` (by, at, evidence, open), which has no
independence test, and its docstring says "The publication-contract helper additionally checks their bodies, reviewer
independence". It does not: `publication_contract.inventory` checks the four rights reviews with `self.decision`
(1096-1104), not `self.independent`. Reproduction M04 (`probes_music.py`, the shipped `ReviewedMusicRealGateTests`
fixture): all three music reviews `by` set to the producer: **PASS**. The same holds for every creation verification
(M06: the video assembly's creation verification by the producer, PASS; S01). So the assessment that substitutes for a
licence grant can be the maker's own statement, against "Never substitute my approval for checks that the system
itself is capable of performing" and the reference text's own "independent review remain required". The fix should
guarantee: on any row, `rights_reviews.*` and `creation.verification` go through the existing `independent()`
comparison with `pub.producer` (HOLD when equal or missing), and, on the open-weight basis, the commercial assessment
names a reviewer who is neither the producer nor the person who ran the generation job (the receipt or job record
should name its operator so the comparison can be made). Add M04 and M06 as negative tests, and correct the docstring.

### P2

**CR4-03 (P2) Run provenance of a music generation is a self-written JSON checked against a short word list.**
`_generation_problems` refuses `unknown`, `latest`, `main`, `default`, `resolved-at-run-time` and a few others, but M01:
revisions `HEAD`, `refs/heads/main`, `n/a`, `none`, `TBD`, `unknown-at-run-time`, `latest-2026-12` all **PASS** (the
same list guards `generation.version` in publication_contract.py 1177). M02: `weight_sha256: {"model.safetensors": "0"*64}`
**PASS**; nothing compares weight digests with anything. M03: the licence card is fetched after the run (the shipped
fixture already does this: generation 03:00Z, fetch 04:00Z) with a later version label; `effective_from` is a declared
field: **PASS**. M05: the open-weight basis on a row whose `licence` says "Proprietary API terms of service" and whose
provider is a closed API: **PASS**; nothing ties the basis to an open-weights licence or to the existence of weights.
The reference text says "A later model card or a floating/unknown revision cannot replace missing run provenance"; the
code can only refuse the listed words. The fix should guarantee: for a Hugging Face model the revision is a 40-hex
commit; the generation record is bound by hash to the job's own run manifest or job ledger entry (for Earth,
`jobs/music-4285f52d/run-manifest.json` exists and carries the revision), and the weights and revision are read from
that manifest, not retyped; the licence evidence URL is pinned to the same revision (`.../resolve/<revision>/...`) or,
if fetched later, an archived copy at that revision is required; the basis requires `licence` to name an open licence
from a closed list (for example SPDX `Apache-2.0`, `MIT`) and a weights row of kind `model`/`weights` in the
dependencies. (On the canonical tree, commit `85919cdd` filled the Earth music records' revision and weights from
that run manifest; this review did not judge those values, only that the code cannot tell a retyped value from a
recorded one.)

**CR4-04 (P2) The deterministic-sound route proves nothing deterministic.** For `origin: script_synthesised` and
`ownership_claim: owner_authorised_use`, releasegate needs a hash-bound `generating_script` and the owner's words;
publication_contract needs a creation block whose `receipt` is any file and a verification decision. S01: bytes that
are plainly not the script's output (`"PRETEND THIRD-PARTY LIBRARY SOUND"`), a receipt of free text, the creation
verification and the rights reviews by the producer: **PASS**. S02: an empty generating script: **PASS**. Pre-existing,
but the new reference section now directs deterministic sounds to this route. A third-party or model-made sound can
therefore pass on a self-attested label. The fix should guarantee: the creation receipt is a typed JSON (script hash,
interpreter and library versions, seed, arguments, output sha256 equal to the row's) and the output is checked by
re-running the script offline in a sandbox (the gate or a recorded CI receipt bound to the script and output hashes),
with an independent verifier (CR4-02). Content ID screening is not required for these rows (releasegate.py 419-427
returns before the Content ID check at 436); consider requiring it too, since the check is cheap and catches the S01 case.

**CR4-05 (P2) The reference text promises more than the code enforces.** `release-compliance.md`, "Bound
commercial-use assessments and joined narration (rules 4)": (a) "independent of asset kind labels or optional adapter
fields" and "A bare hash list, relabelled asset kind, intermediate bridge ... cannot replace this chain" (false while
CR4-01 stands, N01/N02); (b) "Full-text licence evidence, similarity findings, attribution, restrictions, disclosures and
independent review remain required" (independence not enforced, M04); (c) "A later model card or a floating/unknown
revision cannot replace missing run provenance" (word list only, M01/M03); (d) "Generation records must identify the
actual model and retained revision, a nonempty filename-to-SHA-256 weight map" applies only to music and sound rows in
releasegate; voice takes (API models) are checked for model, revision and output only, which is right, but the
sentence should say so. Fix the code (CR4-01..03) or narrow the sentences; the page is the contract others build to.

### P3

**CR4-06 (P3)** `releasegate._generation_problems` reads the record a second time after `_bound_file` already noted it;
the new hash comparison closes the race, fine. But `_reviewed_commercial_basis` computes the scope hash with its own
`json.dumps` while publication_contract uses `_hash`; both are canonical JSON with sorted keys today. Use one function
so the two can never disagree.

**CR4-07 (P3)** `master_assembly`, the selection, timing and take paths may be `@repo/` paths (the reader allows any
file under the repository), so a title's chain can point at another title's records. Hash equality with the master
makes a real substitution hard; N15 was inconclusive (the fixture was not re-pinned). Restrict these references to the
title root.

**CR4-08 (P3)** The real Earth title has no `rights/publication-contract.json`, so `publication_contract.run` stops at
"publication contract missing or malformed" and none of the new narration or taint code executes on the real records
yet (item 8). Add a test that loads the live Earth records with a minimal publication contract so the new code is
exercised against the real schemas (the real chain records do satisfy the chain's arithmetic; see section 4).

## 3. What the commit changed, condition by condition (brief item 5)

- `RULES 3 -> 4` (releasegate.py 31): stricter; `verify_decision` refuses other rules (723).
- `_generation_problems`: now hash-binds the record, requires output digest == row sha256, a non-empty exact weight map,
  a non-empty revision outside a word list, a non-empty model. Every change refuses more. Nothing loosened.
- `_origin_problems` commercial clause: old `yes and no clause -> HOLD`; new `yes and (basis present or no clause) ->
  _reviewed_commercial_basis`. No clause and no basis: still HOLD (basis != constant). Clause plus basis: now also needs
  the reviews (stricter). Basis without clause: **new acceptance** (intended), guarded by three reviews that need not
  be independent (CR4-02).
- `publication_contract.inventory`: every new branch adds HOLD or FAIL; no `return` or `continue` skips an older check;
  an exception inside the new code turns every gate to HOLD (evaluate's catch), never PASS.
- Fixtures: `test_publication_contract.build` changes `video-asset` from `human_authored` to `script_synthesised` with a
  creation block. That was forced by the new FAIL (the video depends on an AI voice), so it records the truth; it is
  not a relaxation. `ReviewedMusicRealGateTests` adds a music row to the integration fixture with the basis; its
  reviews are by `fixture-independent-reviewer`, so the producer case is never tested (CR4-02). No pre-existing
  assertion was removed or weakened (the diff only adds test lines apart from the fixture above).

## 4. Integration effect on the Earth title (brief item 8)

Copies under `scratch /compliance-review4/earth/`: `earth-stops` (canonical working tree
at `85919cdd` plus its uncommitted files, `media/` excluded) and `earth-stops-wt` (same, with `rights/` and
`voice/narration-verification.json` replaced by the merge base's committed `4a10f5f6` versions); dummy master; trusted
repository patched to the canonical checkout (read only) so `@repo/` references resolve identically for both code
versions; `decide(write=False)`. The copies and the merge-base code export were deleted after the runs (disk);
the results are kept in `probes/earth-*.json`.

- Both copies, new code and base code: verdict **HOLD**, all eleven gates HOLD, every region HELD, no exception.
- Canonical records: the new code gives exactly the same open items as the base code (no row changes verdict).
- Merge-base records (`4a10f5f6`): only `music.licence` text changes, for all 18 ACE-Step rows, from "lacks revision,
  weight_sha256" to "lacks valid revision, weight_sha256". **Which field keeps them on hold:** `revision` (null; the
  run's build manifest said `resolved-at-run-time`) and `weight_sha256` (null) in each
  `rights/generation/music-ace-step-*.json`, via `_generation_problems`; independently, `commercial_use: "unverified"`.
  On the canonical records those two fields are now filled (from `jobs/music-4285f52d/run-manifest.json`) and that
  item is gone; the rows still HOLD on the items below.
- Real open items under the new code (canonical): music rows: "commercial use is unverified", "the licence evidence file
  changed since it was recorded" (`sound/README.md` has changed since its hash was written), no Content ID check, no
  monetisation notes; `voice-magellan`: "commercial use is unverified"; narration: no recorded hearing; disclosure: a
  field not stated; and on every gate "publication contract missing or malformed".

Record edits the integration owner would have to make before the new routes can pass (listed, not made):

1. `rights/publication-contract.json` (`eav.publication-contract/1`) with inventory, package, independent reviews and
   destinations; until it exists the new code does not run on this title (CR4-08).
2. Voice: replace the single `voice-magellan` row (no `sha256`; its `generation_record` is the selection file
   `takes-v5.json`, not a receipt) by
   - twelve take rows, one per selected take in `voice/takes-20261217/takes-v5.json` (`p01-t01`, `p02-t01`, `p03-t02`,
     ...): `kind: voice`, `origin: ai_generated`, `ai_generated: true`, `sha256` = the mp3 digest already listed in
     narration-verification, `generation` {provider, model `eleven_v4`, version, actual_plan, at, entitlement
     {plan, provider, model, version, valid_from, valid_until, plus a PASS decision}}, `generation_record` = a per-take
     receipt {model, revision == generation.version, output_sha256 == take digest}, the four rights reviews bound to
     the take digest, licence and scope, `commercial_use: yes` only after the review (today "unverified");
   - one master row: `kind: voice`, `origin: script_synthesised`, `ai_generated: false`, no `generation` and no
     `generation_record` keys, `dependencies` = the twelve take ids (same list in the inventory), `creation` {tool,
     tool_version, at, upstream_dependencies = same list, `receipt` = {path `sound/narration-master-v5.json`, sha256},
     `narration` = {selection `voice/takes-20261217/takes-v5.json` ref, timing `timing/timing-v5.json` ref, verification
     `voice/narration-verification.json` ref}, `verification` = a PASS decision with `asset_sha256` = the master WAV
     digest `1f70007f...a5ed0`, `upstream_sha256` = the twelve take digests, `tool_version`, and `narration_sha256` =
     `_hash(dict(narration, assembly=receipt))`}; `sha256` = the master WAV digest, and the WAV itself must be a file
     under the title root at that digest (the receipt says it is "private media, outside git").
   - `voice/narration-verification.json`: add `master_assembly: {path: "sound/narration-master-v5.json", sha256:
     <its digest>}`, then re-pin `creation.narration.verification` and recompute `narration_sha256` (order matters: the
     verification file's hash changes when the field is added).
   Checked here, read only: the real selection, assembly, timing and narration records already agree with the chain's
   arithmetic: same passage order and take ids in all four, zero sample-placement mismatches against `timing-v5.json`
   passages at 48 kHz, every take mp3, the selection file, the script and the reading copy pinned in
   `timing-v5.json` `inputs_sha256` with repository-relative keys, and the verification's script digest equal to the
   cleared script's (`838090f1...`).
3. Music (each of the 18 rows), to use the basis: `commercial_use: "yes"` only after the reviews, `commercial_use_basis`
   = the constant, `licence_evidence.full_text_verified: true` (today `false`) and its `sha256` re-pinned to the actual
   first-party card bytes (today the lane's `sound/README.md`, whose hash no longer matches), `licence_read_at`,
   `rights_scope` with its review, the three reviews `commercial_authorization` (with `basis`,
   `generation_record_sha256`, `licence_url/issuer/fetched_at/version`, `generation_at`), `third_party_risk` and
   `exclusive_claims` (`result: not_claimed`), each bound to asset, licence and scope digests and decided by someone
   other than the producer (the code does not yet require that: CR4-02), `exclusive_claim: false`, `content_id`
   {checked, method, result, at}, `monetisation` {youtube, instagram}, `restrictions`, `attribution` or
   `attribution_reason`, and the `generation` block's entitlement for the RunPod/Colab run.
4. Sounds (`sound-synth-*`): `creation.at`, `creation.receipt` and `creation.verification` (today an `open` note says
   they are not recorded), the rights reviews, and `content_id` if CR4-04's advice is taken.
5. `rights/disclosure.json`: the field the gate reports as not stated.

## 5. Test counts

Focused suites as shipped (brief item 7), venv Python, `-B -p no:cacheprovider`, two cores, 10:41:31Z to 10:46:16Z:
`tests/test_releasegate.py tests/test_release_origin.py tests/test_publication_contract.py`:
**121 passed, 113 subtests passed, 0 failed** (281.11 s). Basetemp `pt-cr4-a` deleted; no `__pycache__` was left in
the worktree and `git status` there is clean.

Probes: 35 probe cases. PASS where a material issue should block: N01, N02, N03b, N05b, M01 (7 revision words), M02,
M03, M04, M05, M06, S01, S02. Correctly refused: N06, N07 (path `../`), N08 (symlink out of the root), N09 (master
rebuilt after binding), N10 (approval bound to another hash), N11 (three-hop bridge, FAIL), N12 (case and whitespace
kinds), N13 (missing parent), N14 (cycle). Inconclusive: N15.

## 6. What I did not check

- The law of any country, any licence, ElevenLabs', ACE-Step's or any platform's terms, and whether any record's
  content is true; whether the canonical tree's newly filled music revision and weights are the run's real values.
- Real media bytes (the master WAV and `media/` were not copied); the private catalogue.
- The kit suites and the full skill suite; the mirror (`.agents/`) and CR3-09 after a sync.
- Concurrency (the reader's stat/hash re-checks were read, not attacked).
- `@repo/` cross-title substitution with a correctly re-pinned chain (N15).
