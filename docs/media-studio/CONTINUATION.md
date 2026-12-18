# Continuation checkpoint: Earth flagship and the media-studio programme

Written 2026-12-18 about 03:35Z and brought up to date at about 04:26Z (third pass) by the integration owner's helper, for the owner's authority of 18 December 2026
(`OWNER_AMENDMENTS_20261218.md` section G items 4, 5 and 8). A different capable model, or Codex, can execute from this
file cold. It is a hand-over, not an acceptance: nothing here says a picture, sound or film is accepted. Anything not
checked while writing is marked "not verified". No account balance, key, bucket name or link is in this file.

## 1. Where things are

- Repository: `ronik18/reo-earnalism-maison` (public). Work branch, the only one to write: `claude/wonderful-bardeen-s9k90x`.
  Local checkout: `/home/user/reo-earnalism-maison`. Commit when this was brought up to date: `57ed0429` ("Heartbeat", pushed and verified; read with `git log -1`;
  the first version of this file was written at `14a51e3e`; later commits may exist: `git fetch origin claude/wonderful-bardeen-s9k90x` first, merge, never reset, stash or force).
- Pull requests: 136 (open, draft; the Earth flagship and the shared state; coordination comments with Codex live here,
  e.g. 7828297950, 7829061812, 7829069073, 7829156538) and 142 (Codex's branch `codex/literary-v2-20261217`, The Selfish Giant
  and Thakurda; review by the integration owner filed, four P1, LC-02 reopened; Codex's literary hand-back at `e4b4de7c`, PR 142 comment 7829368574, is RECEIVED and NOT reviewed; no acceptance inferred). Owner instruction H (comment 7830071212 on PR 136 carries the coordination note; the comment id is from the integration owner's brief and was not re-read here).
- Uncommitted at the time of writing: files of running makers only (section 6): the vector lane (`render/vector/`), the composite lane, the skill music-rights change (`skills/earnalism-audiovisual/` and its mirror) and the draft `prove/contract-v3.json`. Commit each by path after its worker hands back and its tests pass.
- Read first, in this order: `AGENTS.md`, `CLAUDE.md`, `docs/media-studio/RESUME.md`, `CHECKPOINT.json`, `WORKSTREAMS.json`,
  `P0_CRITICAL_PATH.md` section 4b, this file, `supervision/CODEX_FINDINGS.md` (last 3 sections), the last 40 rows of
  `production/audiovisual/earth-stops/decisions.jsonl`, `OWNER_AMENDMENTS_20261217.md` and `OWNER_AMENDMENTS_20261218.md` (owner's words).
- Durable media: private store by sha256, manifests in git under `production/audiovisual/earth-stops/media/<group>/.media.json`
  (and the older `voice/`, `sound/` ones). Restore with `cd skills/earnalism-audiovisual/software && python3 -m eav.cli media-pull --root ../../../production/audiovisual/earth-stops <folder>`;
  verify with `media-check`. Scratch (`/tmp/claude-0/s/225564268549/scratchpad`) can be lost; every scratch path below names its manifest.
  Pushed 18 Dec: groups `views-passing`, `plates-1080-round8g`, `narration-master-v4`, `diagram-clips-fix1`,
  `composite-proofs-fix1`, `composite-proofs-fix2`, `moving-mv1-run1`, `moving-recipes`, `scratch-handover`, `render-snapshot-a3e0e564`, `render-data6` (about 3.2 GB in all), and `second-host-20261218` (four files from the second host; see section 2).
  Short name `MEDIA/` below means `production/audiovisual/earth-stops/media/`. The private reference pack
  (`refpack/`) is NOT stored by anyone here; its ZIP sha256 is `877ccaceea687fd65e20073e46f462bd1cc9076ce4f145ba47f16564b88186e6`; the owner holds it.
  Scratch briefs and tools (all `brief-*.md`, `make_contract_v3.py`, `tools_sync_mirror.py`, `moving/bin/*`, `queue.log`) are in `MEDIA/scratch-handover/briefs-and-tools-20261218.tar`.

## 2. Verified and done (do not redo)

| What | Evidence |
|---|---|
| Script v7.4 narration (superseded by v7.5 below): 12 selected takes, two recognisers clean, meters inside limits, two validated Gemini models heard it whole and found no defect; feeling NOT judged (needs a person) | `voice/narration-verification.json`, `voice/gemini-review/`, `voice/narration-evaluation-v2.md` |
| **Current narration chain: script v7.5, timing v5, captions v5, narration master v5.** Script v7.5 is v7.4 plus the owner's S43 word "partly" (change C37); one take (passage 7) regenerated (one generation); two recognisers and the meters clean; the validated panel model heard the take (no finding); `check-script-v7.5.py` exits 0. Factual verification PASS (53 of 53 rows SUPPORTED; S64 supported by Codex's primary-source receipt, root re-did the arithmetic). Editorial approval, originality, ownership and legal release stay HOLD (script clearance v3). Feeling still needs a person's listen | `docs/media-studio/flagship/earth-stops/script-v7.5.md`, `timing/timing-v5.json`, `captions/earth-stops-v5.en.srt`, `sound/narration-master-v5.json`, `rights/script-clearance.json`, decisions rows 18 Dec 03:39Z |
| Second host (Codex on the owner's machine) admitted for whole stills only. Its five uploaded files were fetched here by key and verified (sha256 and length equal the request); four are stored privately by hash. R01 was rebuilt from root's own reference plus the 712 signed rows: RGB sha256 equals the second host's (712 pixels, each by one level). That closes the check owed before any second-host still enters the film. The PL-01 3840x2160 candidate and the held R04 proof are RECEIVED, NOT reviewed | `MEDIA/second-host-20261218/.media.json`, decisions rows 18 Dec 04:13Z, `supervision/CODEX_FINDINGS.md` |
| Attribute-based reference comparison is a permanent part of the skill (`eav ref-compare check`, `references/reference-comparison.md`; commit `6fbaf92d`, mirror identical; 170 tests of the files touched run by root, the whole suite left to CI) | `skills/earnalism-audiovisual/references/reference-comparison.md` |
| Composite shot 31: FIT by the third independent review (nothing open). Shot 29 and shot 18: FIT AFTER FIXES (shot 18 has two High findings, see section 4). Shot 53's clip is unjudged. NOT accepted | `render/composite/evidence/review3-fix2-20261218.md` |
| Release-gate mixer reading fixed (Codex E3-09c, commit `04848eaf`) | decisions row 18 Dec 04:21Z |
| Contract v2 frozen (17 Dec 17:40Z, owner: "Freeze contract v2"); `prove-check` clean | `prove/contract-v2.json` |
| Timing v4 (8:50.75, 12,738 frames at 24 fps); narration master v4 builds from it, placement error 0.0 ms | `timing/timing-v4.json`, `sound/narration-master-v4.json` |
| Reference views R01, R05, R06 pass independent review (COMPARABLE); not re-made | `render/evidence/earth-ref-stills-review-round8-20261217.md`, `...round8b-20261217.md` |
| Second host (Codex, owner's machine) admitted for whole stills only: 712 of 2,073,600 pixels differ by one level on R01 | `supervision/CODEX_FINDINGS.md`, decisions row 03:27Z |
| Motion of MV-1: FIT on proof and on full-size frames 1 to 28; no High defect in MV-1, MV-2, MV-3 proofs | `render/evidence/moving-clips-motion-review-20261218.md` |
| Composite shots 31, 29, 53: FIT AFTER FIXES (fix pass 1 built them; re-check after fix pass 2) | `render/composite/evidence/review2-fix1-20261218.md` |
| Diagram look shots 17 and 51 fit as they are; 21 meets | `render/vector/evidence/review-look-rollout-A/B-20261217.md` |
| Script clearance v2 (superseded by v3 for script v7.5; all five decisions HOLD, none FAIL); asset rows and disclosure drafts; tool licence audit (10 PASS, 6 HOLD) | `rights/script-clearance-v2.md`, `rights/assets.json`, `rights/disclosure.json`, `rights/tool-licences.md` |
| S43 wording ("...partly from the planet's turning...") independently read: SUPPORTED, no change | `docs/media-studio/flagship/earth-stops/review-s43-20261218.md` |
| Assembly, captions and sound tools with fail-closed fixes; placeholder dry run passes machine rules | `assembly/README.md`, `sound/README.md`, `captions/` tests |
| Release gate module (PASS, HOLD, FAIL) built and reviewed; Earth's dry read is HOLD, no FAIL | `skills/earnalism-audiovisual/references/release-compliance.md` |
| Plan amendments 1 to 4 adopted; 5 draft rev 2; 6 draft (revision 2 not adoptable as it stands, per the third review; a fix pass is running); 7 draft | `docs/media-studio/flagship/earth-stops/direction-manifest-v4-amendment-*.md` |

## 3. Remaining P0 work for the Earth flagship, in dependency order

"Owner now" is the writer today. Reviews are never by the writer. A render that follows a proof is made only after the
proof passes the reviewer's own measurement (owner instruction E); a passing view is never re-made.

1. **Limb plates PL-7 (R02) and PL-8 (R03): round 9 did NOT pass; round 10 is RUNNING.** Cause as measured: about 1.3 px per km at the plan's 20 degree field of view (the whole lit atmosphere is about 50 px tall and its layers are thinner than a pixel). Round 10 is one bounded attempt per plate with a longer lens from the same viewpoint, at most two proof rounds per plate by the reviewer's rule; if it does not pass, a redesign decision follows and there are no further tuning rounds (owner instruction E). Owner now: Earth-lane worker (brief `brief-earth-round9-limb.md` and the round 10 instruction, in the tar; writes `docs/media-studio/render/*.py`, `shots/`, `tests/`, `README.md`, `assets.md`, `evidence/`, never `render/vector/` or `render/composite/`). Inputs: review `render/evidence/attr-review-r02-r03-20261218.md` (root causes: R02 no Sun and no brightening, no structure, no forward scattering; R03 gradients and glow BELOW); amendment 7 draft (limb plates take the caption's viewpoint and the stopped-Earth Sun side); current plates `MEDIA/plates-1080-round8g/pl-07_0001.png` `1b7e03e5…2731`, `pl-08_0001.png` `53f0ecaa…d700`. Command: per the brief, reduced-size proof first (`python3 earth_scene.py <shot.json> <outdir> --data <data> --res W H`), full 1080 only after the proof meets the reviewer's numbers. Acceptance: independent attribute review at the film's own framing, each mandatory attribute COMPARABLE or EXCEEDS (BELOW and INSUFFICIENT EVIDENCE fail). Reviewer: a fresh independent reviewer (`render/evidence/attr-review-*` method). Stop rule: two failed variants of one approach, then report.
2. **Contract v3: DRAFT corrected after its independent read (READY AFTER CHANGES); NOT frozen.** The read and root's dispositions are `production/audiovisual/earth-stops/prove/contract-v3-read-20261218.md`. The draft is `production/audiovisual/earth-stops/prove/contract-v3.json` (file sha256 `435acc66367b34764717b9fc775cb733507f015ff770650fef056ca419b41f4a`; untracked on purpose, because the release record and the gate list every `contract-v*.json` in that folder; NOT frozen). Its generator is committed beside it: `make_contract_v3.py` (run from the repository root: `python3 production/audiovisual/earth-stops/prove/make_contract_v3.py --at <UTC> --write`). Contract v2 stays the frozen contract. Before the freeze: (a) amendment 7 adopted with its lens line updated for the limb plates actually used (the R02 and R03 framing names it); (b) a short independent re-read of the two reference rows, whose version 2 conditions are now carried as attributes of their own; (c) `python3 -m eav.cli prove-check` shows only the seven expected lines; (d) `prove-freeze` with the owner's quotes listed in section 5 of the read (amendment sections D, F and G item 1). Owner approval F covers R02 and R03 only; every other reference row keeps its frozen procedure.
3. **Script v7.5 and timing v5 chain: DONE and committed** (`9600cb46`, `14a51e3e`; no writer). Script, one take, verification, timing v5 (535.5833 s, 12,854 frames), captions v5, narration master v5, cue sheet v4, clearance v3 and the Codex checker fixes E3-08b and E3-09b are in. Factual verification PASS (53 of 53); editorial, originality, ownership and legal release stay HOLD. What is left of it: the lane re-timing checks (`python3 sound/retime_cues.py --check`, `python3 docs/media-studio/render/vector/retime.py --check`, composite `--check`) whenever a lane moves, and a person's listen. Hashes: section 5. Hashed earlier versions are never edited.
4. **Diagram lane.** Owner now: vector worker, pass 2 with the cutaway fix (brief `brief-vector-fix2.md`; writes only `docs/media-studio/render/vector/**`; clips to scratch `look/fix2/`; RUNNING). Work: the shot 18 cut-away inset must be drawn bulged from the first frame with rock and sea rounding out together (third review finding, physics tests required), overlay parts for shots 23, 24, 56, the nine missing clips. Inputs: fix-1 clips `MEDIA/diagram-clips-fix1/` (shots 06, 09, 20, 25, 30, 32, 39, 60, 62; makers' state). Acceptance: independent re-review of all 18 diagram shots by the look spec; Highs V51, V52, V53, V80, V81 stay fixed. Re-time first if item 3 moved any cue.
5. **Composite roll-out.** Fix pass 2 is committed and the third independent review is filed (`render/composite/evidence/review3-fix2-20261218.md`): 31 FIT, 29 and 18 FIT AFTER FIXES, 53 unjudged; roll-out GO WITH CHANGES; root accepted every finding. **Fix pass 3 is RUNNING** (composite writer): no glyph of any text within 24 px of the limb, the merged Basis line for a disclosure unit over two plates, 'stars invented' following the plate render actually used; shot 18's cut-away physics is fixed in the vector lane (item 4). Amendment 6 stays DRAFT until fix pass 3 and a re-review. Shot 53 waits for frame 358 of MV-1. Owner now: composite worker (brief `brief-composite-fix2.md` and the pass 3 rulings; writes only `docs/media-studio/render/composite/**` and amendment 6 draft; clips to scratch `composite/clips-fix2/`). Inputs: `MEDIA/composite-proofs-fix1/` (31, 29, 53), `MEDIA/composite-proofs-fix2/` (18, 29, 31). `composite-proofs-fix2/shot-18.mov` is a hard link of the maker's file and is still changing: after the composite worker hands back, run `media-push` on that folder again and `media-check --sha` (it reported one mismatch on shot-18.mov at 03:42Z). Order: shots 31, 29, 18, then limb shots 23, 24, 56 only after item 1 passes, then the other plate shots (28 need new overlay elements from item 4); plates PL-4, PL-5, PL-8, PL-12 are re-made already (round 8g). `composite/shots/shot-18.json` still names the round-1 PL-5: correct it when shot 18 is rebuilt. Acceptance: lane `--check`, then independent review of each shot, then adoption of amendment 6 after an independent read.
6. **Moving clips MV-1 (1920x1080, 370 frames), MV-2 and MV-3 (2560x1440, 238 and 430 frames); all three stay with the queue here: MV-3 was NOT transferred to Codex (offer withdrawn).** Owner now: the detached queue (section 6). Before any clip is accepted: the three v4 shot files enter the Earth lane through `author_shots.py`; then the independent motion review covers full-size frames. PL-2 is frame 358 of MV-1 (not 355): shot 53 is rebuilt on it. Acceptance: motion review FIT per clip, flicker measure (`moving/bin/flicker.py`) inside limits.
7. **3840 plates and R04** (ten 3840x2160 plates PL-1, 3 to 7, 9 to 12; R04 close view with the 8192 cloud composite). Owner now: Codex on the second host (WS-E packages P1, P2, P3, P4b, P4c taken, PR 136 comment 7829156538; admitted by root 18 Dec 03:27Z), only for whole stills. Codex reports PL-01, 03, 04, 05, 06 rendered at 3840x2160 and PL-09 in work; only PL-01 has been received (NOT reviewed); PL-7 and PL-8 are held until item 1 passes. R04 keeps its frozen matched-view procedure: Codex's first proof was BELOW because the head's shot file is the full-disc reframe. The matched close-view shot file `docs/media-studio/render/shots/ref-r04-close.json` is committed (`d1673e87`, sha256 `ce4c250083788542bf3a8f9f770ac598126e7289a04c47d09c80e82ae2b22da6`) and its framing matches, but its footprint lies under heavy cloud, so the longitude is being chosen from the cloud map on small proofs here before the one 1080p proof is asked of the second host. NOT sent yet; no command goes to Codex until the longitude is chosen and a 480x270 proof exists; no retries without a bounded instruction. A second-host still enters the film only after root rebuilds the candidate check (the 712 positions list) and an independent review.
8. **Music and sound.** Owner now: skill worker for the truthful rights classes (RUNNING, one writer in `skills/earnalism-audiovisual/` and its mirror; `brief-skill-musicrights.md`; it also fixes the review tool's default model), then root. The stems job is NOT started. Authority: owner section G item 3 (autonomous original or licensed music within existing budgets; never classed as exclusively human-authored). Inputs: `sound/music-spec-v1.json`, `music-route-v1.md`, `owner-rights-template.json`, `sfx/` interface sounds. Run music on Colab first (six tries 3.5 minutes apart, then RunPod), stems verified with provenance, licences and hashes recorded in `rights/assets.json`. Acceptance: release-gate music rows no longer HOLD; listening by a person or a validated live review (AD-21).
9. **Mix.** `sound/arrange_mix.py` (placeholder proof passed: -14.0 LUFS, true peak -2.4 dBTP, music at least 13 LU under narration; real stems untested). Acceptance: `eav audio-check` on the mix plus a person's or validated model's listen; a stale `audio-check.json` must not count (Codex E3-09b).
10. **Assembly and captions.** `python3 assembly/assemble.py --clips DIR --audio MIX.wav --out master.mp4`, `python3 assembly/check_master.py master.mp4 --report check.json`; captions `captions/make_captions.py`, `check_captions.py`; human caption review open (132 cues, worst offset 150 ms). Needs one finished clip per shot (65) at exact frame count.
11. **Whole-film independent review** with `--purpose release` (decoded picture and motion by an independent reviewer; sound by a listener; final-master Gemini review from the US$2 reserve), failed shots only re-rendered.
12. **Release gate and the owner's decisions.** `python3 -m eav.cli release-gate` must give PASS. Owner instruction H (18 Dec 04:15Z): Codex owns the compliance implementation and evidence (WS-F, claimed path `production/audiovisual/compliance/**`); root reviews. The first independent adversarial review of the release gate and the release path is FILED: `supervision/compliance-review-20261218.md` (CR-01 to CR-18: four structural P0, eight P1, six P2; no override or waiver switch exists; every title is HOLD and none is near release; the P0 items are a manual publishing path not tied to the gate, a title-local policy file that narrows the whitelist, disclosure not checked against assets, and asset hashes not compared with files). Dispositions are in `supervision/CODEX_FINDINGS.md`. Ownership of `eav/releasegate.py`, `tests/test_releasegate.py`, a new `eav/publication_contract.py` with tests, and `references/release-compliance.md` passes to Codex (branch `codex/release-compliance-20261218`) at the commit that lands the music-rights hand-back; until that commit is named in `WORKSTREAMS.json` and on PR 136, Codex is read-only on them. `eav/cli.py`, the mirror, shared state, the ledger and the Earth rights records stay with the integration owner, who re-attacks Codex's branch before integration. The owner then listens, confirms the YouTube label, voice-use and sound confirmations, and makes the release decision. Publication stays with the owner (no standing authorisation yet).

## 4. Outstanding media defects and blockers (section 4b and the reviews)

- R02 on PL-7 BELOW (sunrise, layering, scattering; limb thickness COMPARABLE); R03 on PL-8 BELOW (gradients, glow, limb restraint); round 9 did not improve them to a pass (cause: about 1.3 px per km); round 10 running. R04: no evidence (close-view shot file committed, framing matches, longitude under cloud being chosen).
- 48 of 65 shots have no clip; none is accepted. Diagram shots after fix pass 1 not re-reviewed; partly fixed V57, V89, V99, V84, V64, V66, V86, V103; not attempted V67, V93, V104, V82. Shot 18: first composite NOT FIT; rebuilt in fix pass 2 with the diagram lane's section inset (REBUILT, NOT ACCEPTED, re-review owed).
- Composite findings of the third review (18 Dec 04:21Z): shot 31 FIT; shot 29 FIT AFTER FIXES (one Medium: the disclosure unit repeats 'satellite data, not a live view'; one Low); shot 18 FIT AFTER FIXES with two High (the statement sits on the lit limb; the cut-away inset shows the physics backwards: round until the 'bulge' cue, rock never changes shape); shot 53's clip unjudged. The earlier items 31-N1, 29-N2, 29-N3 were judged by that review; 53-N1 (question off-centre on bright clouds) and rules R2, R5, R6 stay for fix pass 3. Not judged by any review: sound, the shot 53 clip, playback on a real phone, the platform's re-encode.
- Moving clips: MV-2 and MV-3 at 2560x1440 (ruling M1); items M2 and others of `moving-clips-motion-review-20261218.md`.
- Narration (script v7.5, master v5) needs a person's listen (feeling and storytelling); the v7.5 take itself is made and machine-verified. Captions v5 need human review. No music, no mix, no master.
- Release-gate HOLD rows: music rights, owner's label and voice-use confirmations, Blender colour-data licence file, the night-lights row (NASA bytes verified by hash; row stays HOLD), cloud composite provenance (R04 only).
- Evidence gaps: the evidence gap on S64 is CLOSED (supported by Codex's primary-source receipt; root re-did the arithmetic; root has not seen the PDF). Open: sound-model licence receipts (received from Codex, input to the music rights change, not yet applied); the compliance contract and evidence (WS-F, not yet in the repository).
- Codex packages: literary hand-back at `e4b4de7c` (PR 142) RECEIVED, NOT reviewed (WS-B1, WS-B2 acceptance by the integration owner still owed); WS-B2 scene f01s008 was HELD (shot 4 keeps a high defect) before that hand-back; WS-C detector thresholds synthetic: VALIDATION PENDING; WS-D offline only; WS-E plates and R04 in work; WS-F registered, nothing delivered.
- Pinned water mask differs from today's derivation on 5,866 of 33,554,432 pixels (decisions 17 Dec 21:40Z); an exact pixel patch is published; passing views are not re-made.

## 5. Frozen contracts and accepted or passing asset hashes

- Contract v2: file sha256 `5067e327f8ece55f56700025f8ce07bd1ec7f66faec7f24b276e0ff030783be3`; freeze-recorded sha256 (its `frozen.sha256`) `1dd57bdd05df55ba8c80f84cfd4dd74e0fe078f5f38190327abf3cf8dede4b9a`. Contract v1 was superseded.
- CURRENT script v7.5 `docs/media-studio/flagship/earth-stops/script-v7.5.md` sha256 `838090f17562e84c35b84ff72f046a429addbc916101b7fa782b798d28d06b50` (1,359 spoken words). Timing v5 `timing/timing-v5.json` sha256 `66f22aa0e15904a34c0125cf386bcc464cc7e38fcc01ebc0a3ae5d345b1bb533` (535.5833 s, 12,854 frames at 24 fps). Narration master v5 `sound/narration-master-v5.json`, private wav sha256 `1f70007f2c85265ffa0ba50d75e052e3d7e54b88952d530b9142bc79548a5ed0`. Captions v5 `captions/earth-stops-v5.en.srt`. Contract v3 draft file sha256 `435acc66367b34764717b9fc775cb733507f015ff770650fef056ca419b41f4a` (not frozen, untracked).
- Historical, superseded: script v7.4 `.../script-v7.4.md` sha256 `a667b3a8529c93e6929e71f832b82e25d5fa5411bfc7f291f015c4325c70364c` (1,358 spoken words).
- Historical, superseded: timing v4 `timing/timing-v4.json` sha256 `a237a9870a7037cbbc1529f4a285e0e3d80bcc6980e314f4f07de28f8b82f3ad`.
- Historical, superseded (the master the lanes were first timed on): narration master v4 `MEDIA/narration-master-v4/narration-master-v4.wav` sha256 `fc148398e9dc326a3e8906c82f5caa765a3ff65b7607d1cf434458ac769bae18` (530.75 s; takes already in `voice/takes-20261217/.media.json`).
- Passing views (`MEDIA/views-passing/`): R01 `ref-r01_0001.png` `5d4ea94219356a04d64ddb5512546165ab7325b4df35255582622df1ed59c47e` (round 8); R05 `dbd6441522f5369bf90ccda4bcc7622750b43f77aaf11aa8fcb7f78872783c7a`; R06 `3138ea52185f7e37f9da1dcc05a9321cdcb416d01254019cf50fec7bbc844da7` (round 7). The round-8 copies of R05 and R06 are different renders and do not pass.
- Current 1080 plate set (`MEDIA/plates-1080-round8g/`, makers' state, not accepted; PL-7 and PL-8 BELOW): PL-1 `0668022bbe34…d0b3`, PL-3 `2489d1012545…46a0`, PL-4 `63e155a0fd43…487f`, PL-5 `25e59fad12a6…c502`, PL-6 `0b91ff3288f0…0976`, PL-7 `1b7e03e54d57…2731`, PL-8 `53f0ecaa9305…d700`, PL-9 `018ccb25518e…7a87`, PL-10 `7ea487bc25b3…e7ca`, PL-11 `ae02dedeec77…07f26f`, PL-12 `2360ec03371b…3ecb93`. Full hashes: the manifest. Coverage, linear and surface EXR per plate are in the same group.
- Render inputs, now stored: the pinned code snapshot of commit `a3e0e564` is `MEDIA/render-snapshot-a3e0e564/render-snapshot-a3e0e564.tar` (the queue's `moving/snapshot/`); the render data `render/data6/` is `MEDIA/render-data6/render-data6-maps.tar` (maps, masks, night lights, ice, hdr; without limb tables) plus the 35 limb-table files `MEDIA/render-data6/limb_tables/*.npz`. The queue's `moving/data/` is NOT a separate dataset: it is symlinks into `render/data6/` plus an empty `limb_tables/`, so no group exists for it. Restore: `cd skills/earnalism-audiovisual/software && python3 -m eav.cli media-pull --root ../../../production/audiovisual/earth-stops ../../../production/audiovisual/earth-stops/media/render-data6 ../../../production/audiovisual/earth-stops/media/render-snapshot-a3e0e564`, then `tar xf` the tars into `<scratch>/render/` (gives `data6/`) and `<scratch>/moving/` (gives `snapshot/`), `cp -l` limb tables into `data6/limb_tables/`, and recreate `moving/data` as symlinks to the `data6` files. The render virtual environment is not stored: `pip install bpy manim` (see `render/README.md`).

## 6. Running jobs and how to recover each

**Moving-clip queue** (detached shell, no provider, no cost). Script `moving/bin/full_queue.sh` (copy in `MEDIA/scratch-handover` tar and `MEDIA/moving-recipes/`), shot files `moving/shots-v4/mv-{1,2,3}.json` (same tar group), pinned snapshot `moving/snapshot/`, data `moving/data/` (links to `render/data6/`). Log `moving/full/queue.log`; lock `moving/full/queue.lock` (flock); pid files `queue.pid`, `render.pid`. At 04:24Z: MV-1 frame 72 of 370 done (marker `mv-1_NNNN.logged` plus PNG); MV-2 (238 frames) and MV-3 (430 frames) queued behind it; 966 of 1,038 frames remain (read `tail -3 queue.log` for the live frame). Measured rate under load: about 130 to 250 s a frame (recent frames 100 to 165 s at 1080p); when the machine is quiet about 50 s per 1080p frame and 90 s per 1440p frame. Items run in order `mv-1:370 mv-2:238 mv-3:430`; a frame is "done" when its PNG and `.logged` marker exist (the script deletes its EXR and coverage intermediates then). MV-2 and MV-3 are 2560x1440 (`render.width/height` in the shot files; the 1080 original of MV-2 is `mv-2.1080.json.bak`). Done for the whole queue: `queue.log` ends `QUEUE DONE`.
- Check: `tail -3 moving/full/queue.log; cat moving/full/queue.pid; ps aux | grep earth_scene`.
- Restart after a container restart (every process dies; files survive): `cd /tmp/claude-0/s/225564268549/scratchpad/moving/full && nohup setsid bash ../bin/full_queue.sh mv-1:370 mv-2:238 mv-3:430 >> nohup.out 2>&1 &` (the script skips frames whose PNG exists, drops the PNG of a frame with no timing record, and refuses a second queue by lock). Do not delete PNGs by hand. Stop cleanly: `bash moving/bin/stop_queue.sh` (creates `STOP`). The restart command is unchanged since the first version of this file. The queue was restarted once, at 02:27Z from frame 20, after a container restart.
- Storing the rest, run by run (a run is up to 48 frames; the log line `RUN END <clip> a-b rc=0` marks it finished): which frames are safe? Only PNGs that have a `.logged` marker AND lie inside a run whose `RUN END` line is in `queue.log` (a frame of a running run may still be rewritten; frames of the next run start only after `RUN START`/`RUN` line). Steps, from the repository root, `Q=/tmp/claude-0/s/225564268549/scratchpad/moving/full`, `N=mv-1`, `A=49 B=96` (a run's first and last frame): `df -h /` (stop under 6 GB free); `D=production/audiovisual/earth-stops/media/moving-$N-frames-$A-$B; mkdir -p $D`; `(cd $Q/$N && for i in $(seq $A $B); do b=$(printf "${N}_%04d" $i); [ -f $b.logged ] && [ -f $b.png ] && echo $b.png; done > /tmp/list.txt); wc -l /tmp/list.txt` (must equal the run length); `nice -n 19 tar cf $D/$N-frames-$A-$B.tar -C $Q/$N -T /tmp/list.txt` (read only: never touch, lock or delete anything in `$Q`); then `cd skills/earnalism-audiovisual/software && nice -n 19 python3 -m eav.cli media-push --root ../../../production/audiovisual/earth-stops ../../../$D` and `media-check --sha` on the same folder; if a push resets (a PUT of a few hundred MB can), re-run it, finished files are kept. Keep tars under about 200 MB (a 2560x1440 run may need two tars of 24 frames). Do not store the `.render.log` or timing files by tar unless needed: `moving/full/$N/$N.timing.jsonl` is small; add it to the same tar. Chunk boundaries are in `queue.log` (`RUN <clip> frames a-b`); after the restart at 02:27Z the first run was 20 to 67, so the run boundaries are not multiples of 48: use the log.
- Durable copy: frames 1 to 48 of MV-1 as one tar, `MEDIA/moving-mv1-run1/mv-1-frames-0001-0048.tar`. Frames 49 on are NOT yet stored: when a 48-frame run is done, `tar` only PNGs that have a `.logged` marker into a new folder under `MEDIA/` and run `media-push`. Read-only on `moving/full/` while the queue runs. Disk guard: the script waits under 2 GB free; makers stop under 6 GB.

**Workers running at about 04:26Z** (each writes only its own file set; no two share a path; nothing is committed until the lane's tests pass and root has run them; root commits by path). The table below is the register of the first version (02:38Z); the rows marked DONE are finished and committed, the others are the live set. The register's current form is `CHECKPOINT.json` `worker_register` and `agents_running`:
- Earth lane round 10 (limb plates, longer lens): `docs/media-studio/render/` outside `vector/` and `composite/`.
- Composite fix pass 3: `docs/media-studio/render/composite/` and the draft amendment 6.
- Vector lane pass 2 with the cutaway fix: `docs/media-studio/render/vector/`.
- Skill music-rights writer (truthful rights classes for AI-made music; the review tool's default model): `skills/earnalism-audiovisual/` and its mirror `.agents/skills/earnalism-audiovisual/` (one writer).
- Read-only reviewers: none running (the compliance review is filed; the independent read of contract v3 came back READY AFTER CHANGES, see section 10).
- Detached render queue (not an agent): scratch `moving/full/`.
- Codex (its own branches, paths in `WORKSTREAMS.json`): WS-B1, WS-B2, WS-C, WS-D, WS-E, WS-F.

| Worker | Writes | Brief (in the tar) | Half-finished file set |
|---|---|---|---|
| attribute review R02/R03 (DONE: filed 5927858b) | scratch only | `brief-attr-review.md` | none |
| motion review (done: c3418f3d) | scratch only | `brief-motion-review.md` | none |
| skill attribute comparison (DONE, `6fbaf92d`), then music rights (running) (WS-A2/A3) | `skills/earnalism-audiovisual/**` and mirror `.agents/skills/earnalism-audiovisual/**` (never `test_gemini_qa_acceptance.py`; `SKILL.md` stays exactly 254 lines) | `brief-skill-attrcompare.md`, `brief-skill-musicrights.md` | run the skill tests, then `python3 tools_sync_mirror.py` from the repository root (tar); commit skill and mirror together; if tests fail, do not commit |
| diagram lane pass 2 (WS-A1) | `render/vector/**` | `brief-vector-fix2.md` | `python3 retime.py --check` and lane tests; clips in scratch `look/fix2/` are not evidence until reviewed |
| composite fix pass 2 (WS-A1) | `render/composite/**`, amendment 6 draft | `brief-composite-fix2.md` | lane `--check` and tests (108 before); clips in scratch `composite/clips-fix2/` |
| script v7.5 chain (DONE, committed `9600cb46`, `14a51e3e`) | files named in item 3 | `brief-script-v75.md` | none; check: `python3 docs/media-studio/flagship/earth-stops/check-script-v7.5.py` |
| Earth round 9 (DONE, handed back, not passed, committed `d1673e87`), then round 10 (running) (limb plates) | `render/*.py`, `shots/`, `tests/`, `README.md`, `evidence/` (never `vector/` or `composite/`) | `brief-earth-round9-limb.md` | keep proofs in scratch; no full render commit before the proof passes |
| Codex WS-E | `production/audiovisual/earth-stops-second-host/**` on `codex/earth-support-20261217` | PR 136 comments | records only |

If a worker's session is gone: read its brief, `git status --short` for its folder, run its tests; keep what passes, mark the rest "makers' state" in the lane README and re-issue the brief to a new worker. Never run two writers on one folder.

**Paid or external jobs in flight:** none (`CHECKPOINT.json` `active_external_jobs` is empty). The script v7.5 take (passage 7, take p07-t03) was one ElevenLabs generation, 178 credits, already made and logged (title at 8,715 of its 11,700 credits per decisions.jsonl); never repeat it. Check `production/audiovisual/allowance-ledger.hosted-credits.json` before any further narration generation. The music stems job is not started.

## 7. Money

- Caps (owner): Gemini quality review US$8 soft, US$10 hard a month, ONE shared ledger `docs/media-studio/spend/provider-ledger.jsonl`, US$2 kept for final-master reviews; Runway pilot US$50 (nothing spent); managed GPU US$15 (RunPod, checked before every request); Modal no practical cap (not used for this film); ElevenLabs included plan credits only, no top-up or overage, title ceiling `hosted_credits_max` 11,700 in the contract, logged per take (8,715 of 11,700 per the decisions row of the passage 7 take; read the ledger file for the live count); Colab unit limits in `production/audiovisual/rates.json`, contract `colab_cu_max` 60.
- Ledger count read 18 Dec at about 04:25Z (`python3 -m eav.cli provider-spend status --ledger ../../../docs/media-studio/spend/provider-ledger.jsonl`, from the software folder): Gemini counted US$1.21 against the US$10 hard limit (US$8 soft; every row "unreconciled" until billing is read: they are counted in full; the passage 7 hearing, round r16, cost US$0.004305); RunPod counted US$7.47 of US$15 (historical rows unreconciled, counted in full, a backlog item); Runway US$0 of US$50. One ElevenLabs generation since the previous count (above). These are ledger counts, not account balances.
- Rules: GPU job order is Colab first, six allocation attempts 3.5 minutes apart, then RunPod through the `runpod-jobs` workflow; a job that would pass a cap is not started and goes to the owner. Gemini reviews only through `python3 -m eav.cli gemini-review`; the single writer of the ledger is the integration owner, so any other party files a hash-bound review packet. Reviews are cached by artifact hash, model and rubric version; validate a model's audio and video capability on a known-answer control first. No purchase, recharge, plan change, new provider or limit increase, ever, without the owner. Do not ask for routine approval for authorised spend.
- A ledger row is the lock for a paid job: write the reservation row first; if a row for the same key exists, do not start the job.

## 8. Evidence index

- Science: `docs/media-studio/flagship/earth-stops/` (`freeze-readiness-v6.md`, `review-v2.md` to `review-v7.3-plan-contract.md`, `review-s43-20261218.md`, `sources.md` rows F-*); `check-script-v7.*.py`; claim map in direction manifests; the v7.2 factual review (rows not SUPPORTED listed there).
- Pictures: `docs/media-studio/render/evidence/` (reference reviews rounds 1 to 8b, attribute review, moving-clips motion review, cloud source evaluation), `render/vector/evidence/`, `render/composite/evidence/`, `render/README.md` section "round 8g" (plate hashes).
- Legal: `production/audiovisual/earth-stops/rights/` (`script-clearance-v2.md` and `.json`, `assets.json`, `disclosure.json`, `tool-licences.md`, `assets-disclosure-notes.md`, limb photo evaluations); `render/assets.md` (datasets, NASA usage policy hashed, credit line); owner's script authority in `OWNER_AMENDMENTS_20261218.md` item 2 (authorization to proceed, not a declaration of ownership or worldwide clearance); release interface `skills/earnalism-audiovisual/references/release-compliance.md`.
- Financial: `docs/media-studio/spend/provider-ledger.jsonl`, `production/audiovisual/allowance-ledger.json`, `production/audiovisual/allowance-ledger.hosted-credits.json`, `USAGE_BUDGET.json`, `rates.json`.
- Compliance (owner instruction H): `production/audiovisual/compliance/**` (WS-F, Codex; nothing delivered yet) and the principal's review `supervision/compliance-review-20261218.md` with dispositions in `supervision/CODEX_FINDINGS.md`.
- Process: `decisions.jsonl` (152 rows at 04:25Z), `VALIDATION_EVIDENCE.md`, `supervision/CODEX_FINDINGS.md`, `EXECUTION_EVENTS.jsonl`, `HEARTBEAT.json`.

## 9. Hand-over protocol

**Another Claude model.** Read in the order of section 1. Routing is `MODEL_ALLOCATION.yaml`: the principal decides contracts, acceptance, rights and integration; a cheaper model does implementation, tests, documents and commits; scripts do hashing, pixel checks, queues. Decide and record without asking (autonomy.md): paper edits after an independent review, tooling, review fixes, minor narration refinements that change no fact (owner section D). Only the owner decides: spending past a cap or any new spend, publishing, provider or account changes, rights and clearance, the owner's own picks, reviews and approvals (the listen, the label, the release), any deviation from the approved design or a lowered acceptance bar, freezing a contract (needs "Freeze contract v3"-type words), and anything hard to reverse. Nothing is committed unless its tests pass; no model's score or a passing test is a film's acceptance.

**Passing work to Codex.** (1) Add a row to `WORKSTREAMS.json` with claimed paths, base commit, acceptance and `status`, then `python3 docs/media-studio/check_workstreams.py` must report no problem. (2) Add a note in `supervision/CODEX_FINDINGS.md`. (3) Comment on PR 136 naming the package, inputs by hash and the exact command. (4) Codex delivers on its own branch; the integration owner reviews, merges and mirrors (nothing is integrated on a report alone). One writer per file set. A paid job is never started by two parties: the ledger row is the lock; the party that holds the row runs the job and records its settled cost in the title's `decisions.jsonl`. Relinquish a package by a recorded row, not by silence; do not restart a running queue.

**Eligible for Codex now (proposal, the integration owner confirms each):** the 3840 plates (except PL-7, PL-8) and R04 on the second host (already taken, whole stills only); compliance implementation and evidence (WS-F, owner instruction H; taken); deterministic re-timing of the diagram and composite lanes after timing v5 (`retime.py --check`, composite `--check`); the caption checker fixes E3-08b and E3-09b; sound-model licence receipts; documentation and evidence indexes; reproducing the render snapshot and data from recipes; storing finished moving-clip runs in the media store. **Not eligible:** contract v3 decisions and freeze; the release gate module before the hand-over commit named in `WORKSTREAMS.json` (after it, Codex writes it and the principal reviews); any acceptance verdict or independent review of Codex's own output; the single provider ledger and `rates.json`; the owner's decisions; whole-clip moving renders on a second host (not admitted; MV-3 offer withdrawn); shared state files, the canonical skill and its mirror.

## 10. Next executable actions (at most 12; brought up to date at about 04:26Z, 18 December)

1. `cd /home/user/reo-earnalism-maison && git fetch origin claude/wonderful-bardeen-s9k90x && git status --short && python3 docs/media-studio/check_workstreams.py` (head when this was written: `57ed0429`).
2. `tail -5 /tmp/claude-0/s/225564268549/scratchpad/moving/full/queue.log; ps aux | grep -c "[e]arth_scene"`; if the queue is gone, run the restart command of section 6. If scratch is empty after a restart: `cd skills/earnalism-audiovisual/software && python3 -m eav.cli media-pull --root ../../../production/audiovisual/earth-stops ../../../production/audiovisual/earth-stops/media` then untar `scratch-handover/briefs-and-tools-20261218.tar` into a new scratch folder.
3. Act on each worker hand-back in the order it comes: run the lane's tests, commit by path with a decisions row, push, launch the independent review it owes (Earth round 10, composite fix pass 3, vector pass 2 with the cutaway fix, skill music rights; then `python3 -m eav.cli media-check` on your own folders only, `git add` by path only), and update `TASK_LEDGER.json`, `CHECKPOINT.json`, `LIVE_STATUS.md` and `EXECUTION_EVENTS.jsonl`.
4. Contract v3: adopt amendment 7 once the limb plates pass (lens line updated), have the two reference rows re-read, then `prove-freeze` with the owner's quotes of amendment sections D, F and G item 1 (see item 2 of section 3 and the read's section 5). Contract v2 stays the frozen contract until then.
5. After the composite fix pass 3 and the vector cutaway fix: independent re-review of composite shots 31, 29, 18 (from `MEDIA/composite-proofs-fix2/` or its successor) and of all 18 diagram shots; then adopt amendment 6 after an independent read.
6. Issue the independent attribute re-review of PL-7 and PL-8 as soon as round 10 hands back a plate that meets the reviewer's own numbers on a proof. If it does not pass, a redesign decision follows; do not tune further.
7. Choose the R04 longitude from the cloud map on small proofs, render one 480x270 proof here, then post the file hash (`ref-r04-close.json`, `ce4c2500...`) and the one 1080p command to Codex through PR 136. Nothing is sent before then.
8. Review PL-01 at 3840x2160 and the other second-host plates as they arrive (each still needs its own independent review; the 712-row rebuild check is done), and review Codex's literary hand-back `e4b4de7c` (PR 142) on the media itself.
9. Music: after the skill's rights classes land, make the stems (Colab first, six tries 3.5 minutes apart, then RunPod within the cap; read `python3 -m eav.cli provider-spend status ...` first), record rights in `rights/assets.json`, run `python3 sound/arrange_mix.py` and `eav audio-check`.
10. Compliance review is filed (CR-01 to CR-18). When the music-rights hand-back is committed: add the four gate paths to WS-F `claimed_paths` with that commit as base and name it on PR 136. Then re-attack Codex's branch (same scripts plus its ten cases) before integration; sync the mirror at integration. Own fixes still owed in the Earth rights records: the stale `rights/tool-licences.md` hash in `assets.json`, and licence evidence that points at an internal notes file (CR-14).
11. When a 48-frame run of the moving clips is done: tar its `.logged` PNGs under `MEDIA/moving-mv1-run2/` (or the matching clip name) and `media-push`, `media-check --sha` (steps in section 6); then the independent motion review of the full-size frames, and shot 53 on frame 358 of MV-1.
12. Assembly, whole-film independent review (`--purpose release`), the release gate, then the owner's listen, label, voice-use and sound confirmations and release decision. Publication stays with the owner.

ETA, measured and not promised: about 966 moving frames remain at 130 to 250 s each while workers share the machine (about 35 to 67 hours at that rate; faster when the machine is quiet: about 50 s per 1080p frame, 90 s per 1440p frame). A candidate master is not realistic before 20 to 21 December. There is no measured basis for The Selfish Giant or Thakurda.

## Appendix A. `make_contract_v3.py` (copied from scratch so it survives; the first version of the contract v3 generator, which names script v7.4; the draft that exists was generated later against script v7.5, so treat this as history)

```python
"""Draft contract v3 of earth-stops from frozen v2 (never edits v2). Run from the repository root.
   python3 make_contract_v3.py --at 2026-12-17T21:30:00Z [--write]"""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v2.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v3.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v2 = json.loads(raw)
v3 = copy.deepcopy(v2)
v3.pop('frozen', None)
v3['version'] = 3
changed = []
def walk(o, path=''):
    if isinstance(o, dict):
        for k in list(o):
            o[k] = walk(o[k], path + '/' + k)
        return o
    if isinstance(o, list):
        return [walk(x, path + '/%d' % i) for i, x in enumerate(o)]
    if isinstance(o, str):
        n = (o.replace('script-v7.3.md', 'script-v7.4.md').replace('check-script-v7.3.py', 'check-script-v7.4.py')
              .replace('script v7.3', 'script v7.4').replace('for v7.3 on 17 December 2026', 'for v7.4 on 17 December 2026')
              .replace('1,362 spoken words', '1,358 spoken words'))
        if n != o:
            changed.append(path)
        return n
    return o
keep_notes = v3['notes']
v3['notes'] = []
walk(v3)
v3['notes'] = keep_notes  # version 2's own history notes are not rewritten
for r in v3['requirements']:
    if r['id'] == 'R-C4':
        r['text'] = ("Pronunciation of every unit, number and proper name that is spoken, from the pronunciation list of "
                     "voice/audition-plan.md section 4, is correct (among them WGS 84 and the units of speed, length and time). "
                     "Deguen, Lasbleis and Phobos, also in that list, are not spoken in script v7.4: the two authors' names are "
                     "shown on screen instead (R-E6).")
i = [k for k, r in enumerate(v3['requirements']) if r['id'] == 'R-E5'][0]
v3['requirements'].insert(i + 1, {
    "id": "R-E6", "area": "rights", "kind": "objective", "mandatory": True,
    "text": ("The lecture notes behind the magnetic-field decay figure are credited to their authors on screen and in full in "
             "the description: shot 39 carries the source line naming both authors (Deguen and Lasbleis), and the description "
             "carries the complete reference. Owner, 17 December 2026 (amendments section D): the names leave the spoken "
             "narration and stay 'in a tasteful, legible on-screen citation', with 'the complete source reference in the video "
             "description and scientific evidence ledger'."),
    "threshold": ("the source line of shot 39 as direction-manifest-v4-amendment-4.md gives it: on screen to the shot's last "
                  "frame and for at least 5.0 s, at no less than the smallest caption size of look-spec-v1.md, never covered, "
                  "with no logo, portrait or affiliation; the description's reference names both authors, the title, the year "
                  "and arXiv:1905.10416; sources.md rows F-19.2, F-19.3 and F-34 unchanged"),
    "procedure": ("Measure the line's frames and glyph height on the finished shot 39 and on the master; read the description "
                  "draft against the arXiv record; diff the three sources.md rows against their state at this freeze.")})
# Owner approval of 18 December 2026 (amendments section F): R02 and R03 by named attributes at the film's own framing.
sys.path.insert(0, 'skills/earnalism-audiovisual/software')
from eav import sections as _sections
OWNER_F = ("owner, 18 December 2026 (docs/media-studio/OWNER_AMENDMENTS_20261217.md section F): 'Approved. Evaluate R02 and "
           "R03 against their named visual attributes at the film's own scientifically appropriate cinematic framing.' ... "
           "'The resulting visual experience must meet or exceed the respective reference standards. This is a refinement "
           "of the comparison methodology, not a relaxation of the quality requirements.' ... 'Where mandatory attributes "
           "cannot be assessed, retain the insufficient-evidence verdict.'")
ATTR = {
 'R-ref-R02': {
  'text': ("meets or exceeds reference R02, judged at the film's own framing, for: realistic sunrise; atmospheric layering; "
           "physically accurate light scattering; limb thickness. As in version 2 the sunrise is edge-on at the limb, and "
           "the light direction, the scattering, the limb scale and the limb thickness agree with the view."),
  'attributes': ['realistic sunrise', 'atmospheric layering', 'physically accurate light scattering', 'limb thickness'],
  'framing': ("Shots 23 and 56 as the plan frames them: plate PL-7 full frame, the view from a point 400 km above 5 N held "
              "still, with the plan's slow 2D move; judged on the plate and again on the finished shots.")},
 'R-ref-R03': {
  'text': ("meets or exceeds reference R03, judged at the film's own framing, for: sophisticated twilight gradients; natural "
           "atmospheric glow; restrained, realistic limb without artificial outlines. As in version 2 the limb is thin, "
           "with no neon halo and no hard outline."),
  'attributes': ['sophisticated twilight gradients', 'natural atmospheric glow',
                 'restrained, realistic limb without artificial outlines'],
  'framing': ("Shot 24 as the plan frames it: plate PL-8 full frame, the same view in twilight, with the plan's slow 2D "
              "drift; judged on the plate and again on the finished shot.")}}
for r in v3['requirements']:
    if r['id'] in ATTR:
        a = ATTR[r['id']]
        assert r['threshold'] == _sections.REFERENCE_THRESHOLD
        r['text'] = a['text']
        r['comparison'] = 'attributes'
        r['attributes'] = [{'name': n, 'mandatory': True, 'needs_motion': False} for n in a['attributes']]
        r['framing'] = a['framing']
        r['procedure'] = _sections.REFERENCE_PROCEDURE_ATTRIBUTES
        r['authority'] = OWNER_F
v3['notes'] = v3['notes'] + [
    ("What version 3 changes against version 2, in full: (1) the script named (v7.4 for v7.3, with its checker and its "
     "recorded count of 1,358 spoken words; the class counts are unchanged) in audience.source, R-CLASSES, R-A1, R-A2 and "
     "R-A5; the one changed sentence is the owner's own wording for passage 8 (change C36, amendments section D); (2) R-C4 "
     "no longer lists the two authors' surnames as spoken; (3) a new mandatory requirement R-E6 keeps their credit on screen "
     "in shot 39 and in the description, as the owner directed; (4) "
     "R-ref-R02 and R-ref-R03 are judged by their named attributes at the film's own framing (shots 23 and 56 on plate "
     "PL-7; shot 24 on plate PL-8) instead of side by side at the reference's close view, on the owner's approval of 18 "
     "December 2026 (amendments section F); the threshold is word for word the same, every quality the version 2 rows "
     "named is still named, an attribute that cannot be assessed keeps INSUFFICIENT EVIDENCE, and R-ref-R01, R04, R05 and "
     "R06 keep the matched-view procedure. No threshold is lowered; one requirement is added.")]
v3['supersedes'] = {"version": 2, "sha256": hashlib.sha256(raw).hexdigest(),
                    "reason": ("The owner approved a new wording for one sentence of passage 8 on 17 December 2026 (script v7.4, "
                               "change C36): the two authors' surnames are no longer spoken and are credited on screen and in "
                               "the description instead. Version 3 names script v7.4, moves the credit from R-C4's pronunciation "
                               "list to a new requirement R-E6, and, on the owner's approval of 18 December 2026, judges "
                               "R02 and R03 by their named attributes at the film's own framing. No threshold is lowered."),
                    "by": "root", "at": at}
out = json.dumps(v3, ensure_ascii=False, indent=json.loads('1') if raw.startswith(b'{\n "') else 2) + '\n'
print('changed string paths:', len(changed)); [print(' ', p) for p in changed]
left = [p for p in ['7.3'] if p in json.dumps({k: v for k, v in v3.items() if k not in ('notes', 'supersedes')})]
print('v7.3 still named outside notes/supersedes:', left)
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(out); print('written', dst)
```
