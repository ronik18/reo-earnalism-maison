# Continuation checkpoint: Earth flagship and the media-studio programme

Written 2026-12-18 about 03:35Z by the integration owner's helper, for the owner's authority of 18 December 2026
(`OWNER_AMENDMENTS_20261218.md` section G items 4, 5 and 8). A different capable model, or Codex, can execute from this
file cold. It is a hand-over, not an acceptance: nothing here says a picture, sound or film is accepted. Anything not
checked while writing is marked "not verified". No account balance, key, bucket name or link is in this file.

## 1. Where things are

- Repository: `ronik18/reo-earnalism-maison` (public). Work branch, the only one to write: `claude/wonderful-bardeen-s9k90x`.
  Local checkout: `/home/user/reo-earnalism-maison`. Commit when this was written: `14a51e3eaabf0dbd0f761572ff548d5cd63c533b`
  (`git rev-parse HEAD`; later commits may exist: `git fetch origin claude/wonderful-bardeen-s9k90x` first, merge, never reset, stash or force).
- Pull requests: 136 (open, draft; the Earth flagship and the shared state; coordination comments with Codex live here,
  e.g. 7828297950, 7829061812, 7829069073, 7829156538) and 142 (Codex's branch `codex/literary-v2-20261217`, The Selfish Giant
  and Thakurda; review by the integration owner filed, four P1, LC-02 reopened, waiting for Codex).
- Uncommitted at the time of writing: files of running makers only (section 6). Commit each by path after its worker hands back and its tests pass.
- Read first, in this order: `AGENTS.md`, `CLAUDE.md`, `docs/media-studio/RESUME.md`, `CHECKPOINT.json`, `WORKSTREAMS.json`,
  `P0_CRITICAL_PATH.md` section 4b, this file, `supervision/CODEX_FINDINGS.md` (last 3 sections), the last 40 rows of
  `production/audiovisual/earth-stops/decisions.jsonl`, `OWNER_AMENDMENTS_20261217.md` and `OWNER_AMENDMENTS_20261218.md` (owner's words).
- Durable media: private store by sha256, manifests in git under `production/audiovisual/earth-stops/media/<group>/.media.json`
  (and the older `voice/`, `sound/` ones). Restore with `cd skills/earnalism-audiovisual/software && python3 -m eav.cli media-pull --root ../../../production/audiovisual/earth-stops <folder>`;
  verify with `media-check`. Scratch (`/tmp/claude-0/s/225564268549/scratchpad`) can be lost; every scratch path below names its manifest.
  Pushed 18 Dec: groups `views-passing`, `plates-1080-round8g`, `narration-master-v4`, `diagram-clips-fix1`,
  `composite-proofs-fix1`, `composite-proofs-fix2`, `moving-mv1-run1`, `moving-recipes`, `scratch-handover`, `render-snapshot-a3e0e564`, `render-data6` (about 3.2 GB in all).
  Short name `MEDIA/` below means `production/audiovisual/earth-stops/media/`. The private reference pack
  (`refpack/`) is NOT stored by anyone here; its ZIP sha256 is `877ccaceea687fd65e20073e46f462bd1cc9076ce4f145ba47f16564b88186e6`; the owner holds it.
  Scratch briefs and tools (all `brief-*.md`, `make_contract_v3.py`, `tools_sync_mirror.py`, `moving/bin/*`, `queue.log`) are in `MEDIA/scratch-handover/briefs-and-tools-20261218.tar`.

## 2. Verified and done (do not redo)

| What | Evidence |
|---|---|
| Script v7.4 narration: 12 selected takes, two recognisers clean, meters inside limits, two validated Gemini models heard it whole and found no defect; feeling NOT judged (needs a person) | `voice/narration-verification.json`, `voice/gemini-review/`, `voice/narration-evaluation-v2.md` |
| Contract v2 frozen (17 Dec 17:40Z, owner: "Freeze contract v2"); `prove-check` clean | `prove/contract-v2.json` |
| Timing v4 (8:50.75, 12,738 frames at 24 fps); narration master v4 builds from it, placement error 0.0 ms | `timing/timing-v4.json`, `sound/narration-master-v4.json` |
| Reference views R01, R05, R06 pass independent review (COMPARABLE); not re-made | `render/evidence/earth-ref-stills-review-round8-20261217.md`, `...round8b-20261217.md` |
| Second host (Codex, owner's machine) admitted for whole stills only: 712 of 2,073,600 pixels differ by one level on R01 | `supervision/CODEX_FINDINGS.md`, decisions row 03:27Z |
| Motion of MV-1: FIT on proof and on full-size frames 1 to 28; no High defect in MV-1, MV-2, MV-3 proofs | `render/evidence/moving-clips-motion-review-20261218.md` |
| Composite shots 31, 29, 53: FIT AFTER FIXES (fix pass 1 built them; re-check after fix pass 2) | `render/composite/evidence/review2-fix1-20261218.md` |
| Diagram look shots 17 and 51 fit as they are; 21 meets | `render/vector/evidence/review-look-rollout-A/B-20261217.md` |
| Script clearance v2 (all five rows HOLD, none FAIL); asset rows and disclosure drafts; tool licence audit (10 PASS, 6 HOLD) | `rights/script-clearance-v2.md`, `rights/assets.json`, `rights/disclosure.json`, `rights/tool-licences.md` |
| S43 wording ("...partly from the planet's turning...") independently read: SUPPORTED, no change | `docs/media-studio/flagship/earth-stops/review-s43-20261218.md` |
| Assembly, captions and sound tools with fail-closed fixes; placeholder dry run passes machine rules | `assembly/README.md`, `sound/README.md`, `captions/` tests |
| Release gate module (PASS, HOLD, FAIL) built and reviewed; Earth's dry read is HOLD, no FAIL | `skills/earnalism-audiovisual/references/release-compliance.md` |
| Plan amendments 1 to 4 adopted; 5 draft rev 2; 6 draft being revised; 7 draft | `docs/media-studio/flagship/earth-stops/direction-manifest-v4-amendment-*.md` |

## 3. Remaining P0 work for the Earth flagship, in dependency order

"Owner now" is the writer today. Reviews are never by the writer. A render that follows a proof is made only after the
proof passes the reviewer's own measurement (owner instruction E); a passing view is never re-made.

1. **Limb plates PL-7 (R02) and PL-8 (R03), round 9.** Owner now: Earth-lane worker (brief `brief-earth-round9-limb.md`, in the tar; writes `docs/media-studio/render/*.py`, `shots/`, `tests/`, `README.md`, `assets.md`, `evidence/`). Inputs: review `render/evidence/attr-review-r02-r03-20261218.md` (root causes: R02 no Sun and no brightening, no structure, no forward scattering; R03 gradients and glow BELOW); amendment 7 draft (limb plates take the caption's viewpoint and the stopped-Earth Sun side); current plates `MEDIA/plates-1080-round8g/pl-07_0001.png` `1b7e03e5…2731`, `pl-08_0001.png` `53f0ecaa…d700`. Command: per the brief, reduced-size proof first (`python3 earth_scene.py <shot.json> <outdir> --data <data> --res W H`), full 1080 only after the proof meets the reviewer's numbers. Acceptance: independent attribute review at the film's own framing, each mandatory attribute COMPARABLE or EXCEEDS (BELOW and INSUFFICIENT EVIDENCE fail). Reviewer: a fresh independent reviewer (`render/evidence/attr-review-*` method). Stop rule: two failed variants of one approach, then report.
2. **Contract v3**, after the skill's attribute form lands (a skill worker is adding it; `skills/earnalism-audiovisual/references/reference-comparison.md`). Owner now: root. Generator: Appendix A (also `MEDIA/scratch-handover` tar). Run from the repository root: `python3 make_contract_v3.py --at <UTC time> [--write]` (writes `production/audiovisual/earth-stops/prove/contract-v3.json`, never edits v2). Note: it names script v7.4; script v7.5 (item 3) changes the script name and the word count it records: update those three strings before writing (not verified: how many). Then an independent read, `python3 -m eav.cli prove-check`, then freeze ONLY on the owner's words ("Freeze contract v3"). Owner approval F (18 Dec) already covers the R02 and R03 attribute change; any other row keeps its frozen procedure.
3. **Script v7.5 and timing v5 chain** (owner's S43 sentence; end card 8.0 s). Owner now: script worker (brief `brief-script-v75.md`; writes `docs/media-studio/flagship/earth-stops/script-v7.5.md`, `check-script-v7.5.py`, `voice/**`, `timing/**`, `captions/**`, new `sound/narration-master-*` and `sound/cue-sheet-*`). S43 wording passed its independent read (`review-s43-20261218.md`: SUPPORTED, no change). The two checker findings E3-08b and E3-09b are with this script worker. Status at writing: files `script-v7.5.md`, `script-v7.5-reading.md`, `check-script-v7.5.py` exist untracked; one take to be regenerated (one ElevenLabs generation, credits logged); timing v5, captions v5 (two Codex P1 fixes E3-08b, E3-09b first), clearance against the new hash: not verified done. Acceptance: checker exit 0; two recognisers and meters on the new take; Gemini audio review through `eav gemini-review`; `timing/make_timing.py` v5 with every plan rule holding; then `python3 sound/retime_cues.py --check` and lane re-timing (`python3 docs/media-studio/render/vector/retime.py --check`, composite `--check`). Hashed earlier versions are never edited.
4. **Diagram lane.** Owner now: vector worker (brief `brief-vector-fix2.md`; writes `docs/media-studio/render/vector/**`; clips to scratch `look/fix2/`). Work: shot 18 cut-away inset, overlay parts for shots 23, 24, 56, the nine missing clips. Inputs: fix-1 clips `MEDIA/diagram-clips-fix1/` (shots 06, 09, 20, 25, 30, 32, 39, 60, 62; makers' state). Acceptance: independent re-review of all 18 diagram shots by the look spec; Highs V51, V52, V53, V80, V81 stay fixed. Re-time first if item 3 moved any cue.
5. **Composite roll-out.** Fix pass 2 is committed: 149 lane tests pass, shot 18 REBUILT, NOT ACCEPTED, an independent re-review is owed (31, 29, 18; shot 53 waits for frame 358 of MV-1). Owner now: composite worker (brief `brief-composite-fix2.md`; writes `docs/media-studio/render/composite/**` and amendment 6 draft; clips to scratch `composite/clips-fix2/`). Inputs: `MEDIA/composite-proofs-fix1/` (31, 29, 53), `MEDIA/composite-proofs-fix2/` (18, 29, 31). `composite-proofs-fix2/shot-18.mov` is a hard link of the maker's file and is still changing: after the composite worker hands back, run `media-push` on that folder again and `media-check --sha` (it reported one mismatch on shot-18.mov at 03:42Z). Order: shots 31, 29, 18, then limb shots 23, 24, 56 only after item 1 passes, then the other plate shots (28 need new overlay elements from item 4); plates PL-4, PL-5, PL-8, PL-12 are re-made already (round 8g). `composite/shots/shot-18.json` still names the round-1 PL-5: correct it when shot 18 is rebuilt. Acceptance: lane `--check`, then independent review of each shot, then adoption of amendment 6 after an independent read.
6. **Moving clips MV-1 (1920x1080, 370 frames), MV-2 and MV-3 (2560x1440, 238 and 430 frames); all three stay with the queue here: MV-3 was NOT transferred to Codex (offer withdrawn).** Owner now: the detached queue (section 6). Before any clip is accepted: the three v4 shot files enter the Earth lane through `author_shots.py`; then the independent motion review covers full-size frames. PL-2 is frame 358 of MV-1 (not 355): shot 53 is rebuilt on it. Acceptance: motion review FIT per clip, flicker measure (`moving/bin/flicker.py`) inside limits.
7. **3840 plates and R04** (ten 3840x2160 plates PL-1, 3 to 7, 9 to 12; R04 close view with the 8192 cloud composite). Owner now: Codex on the second host (WS-E packages P1, P2, P3, P4b, P4c taken, PR 136 comment 7829156538; admitted by root 18 Dec 03:27Z), only for whole stills; PL-7 and PL-8 wait for item 1. R04 keeps its frozen matched-view procedure: Codex's first proof was BELOW because the head's shot file is the full-disc reframe; the Earth-lane writer is authoring the matched close view as `ref-r04-close.json` (not yet delivered), and only then Codex renders one bounded 1080p proof on the second host with the 8192 composite; no retries without a bounded instruction. A second-host still enters the film only after root rebuilds the candidate check (the 712 positions list) and an independent review.
8. **Music and sound.** Owner now: skill worker for the truthful rights classes (`brief-skill-musicrights.md`), then root. Authority: owner section G item 3 (autonomous original or licensed music within existing budgets; never classed as exclusively human-authored). Inputs: `sound/music-spec-v1.json`, `music-route-v1.md`, `owner-rights-template.json`, `sfx/` interface sounds. Run music on Colab first (six tries 3.5 minutes apart, then RunPod), stems verified with provenance, licences and hashes recorded in `rights/assets.json`. Acceptance: release-gate music rows no longer HOLD; listening by a person or a validated live review (AD-21).
9. **Mix.** `sound/arrange_mix.py` (placeholder proof passed: -14.0 LUFS, true peak -2.4 dBTP, music at least 13 LU under narration; real stems untested). Acceptance: `eav audio-check` on the mix plus a person's or validated model's listen; a stale `audio-check.json` must not count (Codex E3-09b).
10. **Assembly and captions.** `python3 assembly/assemble.py --clips DIR --audio MIX.wav --out master.mp4`, `python3 assembly/check_master.py master.mp4 --report check.json`; captions `captions/make_captions.py`, `check_captions.py`; human caption review open (132 cues, worst offset 150 ms). Needs one finished clip per shot (65) at exact frame count.
11. **Whole-film independent review** with `--purpose release` (decoded picture and motion by an independent reviewer; sound by a listener; final-master Gemini review from the US$2 reserve), failed shots only re-rendered.
12. **Release gate and the owner's decisions.** `python3 -m eav.cli release-gate` must give PASS; the owner then listens, confirms the YouTube label, voice-use and sound confirmations, and makes the release decision. Publication stays with the owner (no standing authorisation yet).

## 4. Outstanding media defects and blockers (section 4b and the reviews)

- R02 on PL-7 BELOW (sunrise, layering, scattering; limb thickness COMPARABLE); R03 on PL-8 BELOW (gradients, glow, limb restraint). R04: no evidence.
- 48 of 65 shots have no clip; none is accepted. Diagram shots after fix pass 1 not re-reviewed; partly fixed V57, V89, V99, V84, V64, V66, V86, V103; not attempted V67, V93, V104, V82. Shot 18: first composite NOT FIT; rebuilt in fix pass 2 with the diagram lane's section inset (REBUILT, NOT ACCEPTED, re-review owed).
- Composite findings of the re-review (fix pass 2 reports 31-N1, 29-N2, 29-N3 fixed; unverified by a reviewer): 31-N1 credit three lines touches the limb; 29-N2 High four disclosure lines over the night side; 29-N3 panel box lags its words; 53-N1 question off-centre on bright clouds (contrast 2.42); rules R2, R5, R6 only partly enforced (fix pass 2 adds them).
- Moving clips: MV-2 and MV-3 at 2560x1440 (ruling M1); items M2 and others of `moving-clips-motion-review-20261218.md`.
- Narration needs a person's listen (feeling and storytelling). The script v7.5 take is not yet made or verified. Captions need human review. No music, no mix, no master.
- Release-gate HOLD rows: music rights, owner's label and voice-use confirmations, Blender colour-data licence file, the night-lights row (NASA bytes verified by hash; row stays HOLD), cloud composite provenance (R04 only).
- Evidence gaps: S64 primary source; other non-SUPPORTED rows of the v7.2 factual review (offered to Codex, comment 7829061812); sound-model licence receipts by hash.
- Codex packages not delivered: WS-B1 (no new commit since 17 Dec), WS-B2 (scene f01s008 HELD, shot 4 keeps a high defect), WS-C (detector thresholds synthetic: VALIDATION PENDING).
- Pinned water mask differs from today's derivation on 5,866 of 33,554,432 pixels (decisions 17 Dec 21:40Z); an exact pixel patch is published; passing views are not re-made.

## 5. Frozen contracts and accepted or passing asset hashes

- Contract v2: file sha256 `5067e327f8ece55f56700025f8ce07bd1ec7f66faec7f24b276e0ff030783be3`; freeze-recorded sha256 (its `frozen.sha256`) `1dd57bdd05df55ba8c80f84cfd4dd74e0fe078f5f38190327abf3cf8dede4b9a`. Contract v1 was superseded.
- Script v7.4 `docs/media-studio/flagship/earth-stops/script-v7.4.md` sha256 `a667b3a8529c93e6929e71f832b82e25d5fa5411bfc7f291f015c4325c70364c` (1,358 spoken words). Script v7.5: in progress, hash not recorded (not verified).
- Timing v4 `timing/timing-v4.json` sha256 `a237a9870a7037cbbc1529f4a285e0e3d80bcc6980e314f4f07de28f8b82f3ad`.
- Narration master v4 `MEDIA/narration-master-v4/narration-master-v4.wav` sha256 `fc148398e9dc326a3e8906c82f5caa765a3ff65b7607d1cf434458ac769bae18` (530.75 s; takes already in `voice/takes-20261217/.media.json`).
- Passing views (`MEDIA/views-passing/`): R01 `ref-r01_0001.png` `5d4ea94219356a04d64ddb5512546165ab7325b4df35255582622df1ed59c47e` (round 8); R05 `dbd6441522f5369bf90ccda4bcc7622750b43f77aaf11aa8fcb7f78872783c7a`; R06 `3138ea52185f7e37f9da1dcc05a9321cdcb416d01254019cf50fec7bbc844da7` (round 7). The round-8 copies of R05 and R06 are different renders and do not pass.
- Current 1080 plate set (`MEDIA/plates-1080-round8g/`, makers' state, not accepted; PL-7 and PL-8 BELOW): PL-1 `0668022bbe34…d0b3`, PL-3 `2489d1012545…46a0`, PL-4 `63e155a0fd43…487f`, PL-5 `25e59fad12a6…c502`, PL-6 `0b91ff3288f0…0976`, PL-7 `1b7e03e54d57…2731`, PL-8 `53f0ecaa9305…d700`, PL-9 `018ccb25518e…7a87`, PL-10 `7ea487bc25b3…e7ca`, PL-11 `ae02dedeec77…07f26f`, PL-12 `2360ec03371b…3ecb93`. Full hashes: the manifest. Coverage, linear and surface EXR per plate are in the same group.
- Render inputs, now stored: the pinned code snapshot of commit `a3e0e564` is `MEDIA/render-snapshot-a3e0e564/render-snapshot-a3e0e564.tar` (the queue's `moving/snapshot/`); the render data `render/data6/` is `MEDIA/render-data6/render-data6-maps.tar` (maps, masks, night lights, ice, hdr; without limb tables) plus the 35 limb-table files `MEDIA/render-data6/limb_tables/*.npz`. The queue's `moving/data/` is NOT a separate dataset: it is symlinks into `render/data6/` plus an empty `limb_tables/`, so no group exists for it. Restore: `cd skills/earnalism-audiovisual/software && python3 -m eav.cli media-pull --root ../../../production/audiovisual/earth-stops ../../../production/audiovisual/earth-stops/media/render-data6 ../../../production/audiovisual/earth-stops/media/render-snapshot-a3e0e564`, then `tar xf` the tars into `<scratch>/render/` (gives `data6/`) and `<scratch>/moving/` (gives `snapshot/`), `cp -l` limb tables into `data6/limb_tables/`, and recreate `moving/data` as symlinks to the `data6` files. The render virtual environment is not stored: `pip install bpy manim` (see `render/README.md`).

## 6. Running jobs and how to recover each

**Moving-clip queue** (detached shell, no provider, no cost). Script `moving/bin/full_queue.sh` (copy in `MEDIA/scratch-handover` tar and `MEDIA/moving-recipes/`), shot files `moving/shots-v4/mv-{1,2,3}.json` (same tar group), pinned snapshot `moving/snapshot/`, data `moving/data/` (links to `render/data6/`). Log `moving/full/queue.log`; lock `moving/full/queue.lock` (flock); pid files `queue.pid`, `render.pid`. At 03:30Z: MV-1 frames 1 to 52 done (marker `mv-1_NNNN.logged` plus PNG); about 1.7 to 4 minutes a frame while makers share the machine; 986 frames remain. Items run in order `mv-1:370 mv-2:238 mv-3:430`; a frame is "done" when its PNG and `.logged` marker exist (the script deletes its EXR and coverage intermediates then). MV-2 and MV-3 are 2560x1440 (`render.width/height` in the shot files; the 1080 original of MV-2 is `mv-2.1080.json.bak`). Done for the whole queue: `queue.log` ends `QUEUE DONE`.
- Check: `tail -3 moving/full/queue.log; cat moving/full/queue.pid; ps aux | grep earth_scene`.
- Restart after a container restart (every process dies; files survive): `cd /tmp/claude-0/s/225564268549/scratchpad/moving/full && nohup setsid bash ../bin/full_queue.sh mv-1:370 mv-2:238 mv-3:430 >> nohup.out 2>&1 &` (the script skips frames whose PNG exists, drops the PNG of a frame with no timing record, and refuses a second queue by lock). Do not delete PNGs by hand. Stop cleanly: `bash moving/bin/stop_queue.sh` (creates `STOP`). The 03:30Z checkpoint restart was at 02:27Z from frame 20.
- Storing the rest, run by run (a run is up to 48 frames; the log line `RUN END <clip> a-b rc=0` marks it finished): which frames are safe? Only PNGs that have a `.logged` marker AND lie inside a run whose `RUN END` line is in `queue.log` (a frame of a running run may still be rewritten; frames of the next run start only after `RUN START`/`RUN` line). Steps, from the repository root, `Q=/tmp/claude-0/s/225564268549/scratchpad/moving/full`, `N=mv-1`, `A=49 B=96` (a run's first and last frame): `df -h /` (stop under 6 GB free); `D=production/audiovisual/earth-stops/media/moving-$N-frames-$A-$B; mkdir -p $D`; `(cd $Q/$N && for i in $(seq $A $B); do b=$(printf "${N}_%04d" $i); [ -f $b.logged ] && [ -f $b.png ] && echo $b.png; done > /tmp/list.txt); wc -l /tmp/list.txt` (must equal the run length); `nice -n 19 tar cf $D/$N-frames-$A-$B.tar -C $Q/$N -T /tmp/list.txt` (read only: never touch, lock or delete anything in `$Q`); then `cd skills/earnalism-audiovisual/software && nice -n 19 python3 -m eav.cli media-push --root ../../../production/audiovisual/earth-stops ../../../$D` and `media-check --sha` on the same folder; if a push resets (a PUT of a few hundred MB can), re-run it, finished files are kept. Keep tars under about 200 MB (a 2560x1440 run may need two tars of 24 frames). Do not store the `.render.log` or timing files by tar unless needed: `moving/full/$N/$N.timing.jsonl` is small; add it to the same tar. Chunk boundaries are in `queue.log` (`RUN <clip> frames a-b`); after the restart at 02:27Z the first run was 20 to 67, so the run boundaries are not multiples of 48: use the log.
- Durable copy: frames 1 to 48 of MV-1 as one tar, `MEDIA/moving-mv1-run1/mv-1-frames-0001-0048.tar`. Frames 49 on are NOT yet stored: when a 48-frame run is done, `tar` only PNGs that have a `.logged` marker into a new folder under `MEDIA/` and run `media-push`. Read-only on `moving/full/` while the queue runs. Disk guard: the script waits under 2 GB free; makers stop under 6 GB.

**Workers** (`CHECKPOINT.json` `worker_register`, 02:38Z; all are makers writing only their own folder; nothing is committed until the lane's tests pass and root has run them; root commits by path):
| Worker | Writes | Brief (in the tar) | Half-finished file set |
|---|---|---|---|
| attribute review R02/R03 (done: filed 5927858b) | scratch only | `brief-attr-review.md` | none |
| motion review (done: c3418f3d) | scratch only | `brief-motion-review.md` | none |
| skill attribute comparison, then music rights (WS-A2/A3) | `skills/earnalism-audiovisual/**` and mirror `.agents/skills/earnalism-audiovisual/**` (never `test_gemini_qa_acceptance.py`; `SKILL.md` stays exactly 254 lines) | `brief-skill-attrcompare.md`, `brief-skill-musicrights.md` | run the skill tests, then `python3 tools_sync_mirror.py` from the repository root (tar); commit skill and mirror together; if tests fail, do not commit |
| diagram lane pass 2 (WS-A1) | `render/vector/**` | `brief-vector-fix2.md` | `python3 retime.py --check` and lane tests; clips in scratch `look/fix2/` are not evidence until reviewed |
| composite fix pass 2 (WS-A1) | `render/composite/**`, amendment 6 draft | `brief-composite-fix2.md` | lane `--check` and tests (108 before); clips in scratch `composite/clips-fix2/` |
| script v7.5 chain | files named in item 3 | `brief-script-v75.md` | check: `python3 docs/media-studio/flagship/earth-stops/check-script-v7.5.py`; do not commit a half chain (script without its timing and clearance) |
| Earth round 9 (limb plates) | `render/*.py`, `shots/`, `tests/`, `README.md`, `evidence/` | `brief-earth-round9-limb.md` | keep proofs in scratch; no full render commit before the proof passes |
| Codex WS-E | `production/audiovisual/earth-stops-second-host/**` on `codex/earth-support-20261217` | PR 136 comments | records only |

If a worker's session is gone: read its brief, `git status --short` for its folder, run its tests; keep what passes, mark the rest "makers' state" in the lane README and re-issue the brief to a new worker. Never run two writers on one folder.

**Paid or external jobs in flight:** none (`CHECKPOINT.json` `active_external_jobs` is empty). The script v7.5 take, if still being made, is one ElevenLabs generation: check `production/audiovisual/allowance-ledger.hosted-credits.json` before any retry; never repeat a generation.

## 7. Money

- Caps (owner): Gemini quality review US$8 soft, US$10 hard a month, ONE shared ledger `docs/media-studio/spend/provider-ledger.jsonl`, US$2 kept for final-master reviews; Runway pilot US$50 (nothing spent); managed GPU US$15 (RunPod, checked before every request); Modal no practical cap (not used for this film); ElevenLabs included plan credits only, no top-up or overage, title ceiling `hosted_credits_max` 11,700 in the contract, logged per take (4,916 used at the 17 Dec 11:20Z count, plus later regenerations: read the ledger file); Colab unit limits in `production/audiovisual/rates.json`, contract `colab_cu_max` 60.
- Ledger count read 18 Dec (`python3 -m eav.cli provider-spend status --ledger ../../../docs/media-studio/spend/provider-ledger.jsonl`, from the software folder): Gemini counted US$1.20 of the US$10 limit (all rows "unreconciled" until billing is read: they are counted in full); RunPod counted US$7.47 of US$15 (historical rows unreconciled, counted in full, a backlog item); Runway US$0. No paid call since 17 Dec about 19:50Z. These are ledger counts, not account balances.
- Rules: GPU job order is Colab first, six allocation attempts 3.5 minutes apart, then RunPod through the `runpod-jobs` workflow; a job that would pass a cap is not started and goes to the owner. Gemini reviews only through `python3 -m eav.cli gemini-review`; the single writer of the ledger is the integration owner, so any other party files a hash-bound review packet. Reviews are cached by artifact hash, model and rubric version; validate a model's audio and video capability on a known-answer control first. No purchase, recharge, plan change, new provider or limit increase, ever, without the owner. Do not ask for routine approval for authorised spend.
- A ledger row is the lock for a paid job: write the reservation row first; if a row for the same key exists, do not start the job.

## 8. Evidence index

- Science: `docs/media-studio/flagship/earth-stops/` (`freeze-readiness-v6.md`, `review-v2.md` to `review-v7.3-plan-contract.md`, `review-s43-20261218.md`, `sources.md` rows F-*); `check-script-v7.*.py`; claim map in direction manifests; the v7.2 factual review (rows not SUPPORTED listed there).
- Pictures: `docs/media-studio/render/evidence/` (reference reviews rounds 1 to 8b, attribute review, moving-clips motion review, cloud source evaluation), `render/vector/evidence/`, `render/composite/evidence/`, `render/README.md` section "round 8g" (plate hashes).
- Legal: `production/audiovisual/earth-stops/rights/` (`script-clearance-v2.md` and `.json`, `assets.json`, `disclosure.json`, `tool-licences.md`, `assets-disclosure-notes.md`, limb photo evaluations); `render/assets.md` (datasets, NASA usage policy hashed, credit line); owner's script authority in `OWNER_AMENDMENTS_20261218.md` item 2 (authorization to proceed, not a declaration of ownership or worldwide clearance); release interface `skills/earnalism-audiovisual/references/release-compliance.md`.
- Financial: `docs/media-studio/spend/provider-ledger.jsonl`, `production/audiovisual/allowance-ledger.json`, `production/audiovisual/allowance-ledger.hosted-credits.json`, `USAGE_BUDGET.json`, `rates.json`.
- Process: `decisions.jsonl` (132 rows at writing), `VALIDATION_EVIDENCE.md`, `supervision/CODEX_FINDINGS.md`, `EXECUTION_EVENTS.jsonl`, `HEARTBEAT.json`.

## 9. Hand-over protocol

**Another Claude model.** Read in the order of section 1. Routing is `MODEL_ALLOCATION.yaml`: the principal decides contracts, acceptance, rights and integration; a cheaper model does implementation, tests, documents and commits; scripts do hashing, pixel checks, queues. Decide and record without asking (autonomy.md): paper edits after an independent review, tooling, review fixes, minor narration refinements that change no fact (owner section D). Only the owner decides: spending past a cap or any new spend, publishing, provider or account changes, rights and clearance, the owner's own picks, reviews and approvals (the listen, the label, the release), any deviation from the approved design or a lowered acceptance bar, freezing a contract (needs "Freeze contract v3"-type words), and anything hard to reverse. Nothing is committed unless its tests pass; no model's score or a passing test is a film's acceptance.

**Passing work to Codex.** (1) Add a row to `WORKSTREAMS.json` with claimed paths, base commit, acceptance and `status`, then `python3 docs/media-studio/check_workstreams.py` must report no problem. (2) Add a note in `supervision/CODEX_FINDINGS.md`. (3) Comment on PR 136 naming the package, inputs by hash and the exact command. (4) Codex delivers on its own branch; the integration owner reviews, merges and mirrors (nothing is integrated on a report alone). One writer per file set. A paid job is never started by two parties: the ledger row is the lock; the party that holds the row runs the job and records its settled cost in the title's `decisions.jsonl`. Relinquish a package by a recorded row, not by silence; do not restart a running queue.

**Eligible for Codex now (proposal, the integration owner confirms each):** the 3840 plates (except PL-7, PL-8) and R04 on the second host (already taken, whole stills only); S64 primary source and the other non-SUPPORTED factual rows by hash; deterministic re-timing of the diagram and composite lanes after timing v5 (`retime.py --check`, composite `--check`); the caption checker fixes E3-08b and E3-09b; sound-model licence receipts; documentation and evidence indexes; reproducing the render snapshot and data from recipes; storing finished moving-clip runs in the media store. **Not eligible:** contract v3 decisions and freeze; any acceptance verdict or independent review of Codex's own output; the single provider ledger and `rates.json`; the owner's decisions; whole-clip moving renders on a second host (not admitted; MV-3 offer withdrawn); shared state files, the canonical skill and its mirror.

## 10. Next executable actions (at most 12)

1. `cd /home/user/reo-earnalism-maison && git fetch origin claude/wonderful-bardeen-s9k90x && git status --short && python3 docs/media-studio/check_workstreams.py`
2. `tail -5 /tmp/claude-0/s/225564268549/scratchpad/moving/full/queue.log; ps aux | grep -c "[e]arth_scene"`; if the queue is gone, run the restart command of section 6.
3. If scratch is empty after a restart: `cd skills/earnalism-audiovisual/software && python3 -m eav.cli media-pull --root ../../../production/audiovisual/earth-stops ../../../production/audiovisual/earth-stops/media` then untar `scratch-handover/briefs-and-tools-20261218.tar` into a new scratch folder.
4. Take back each finished worker's file set: run the lane's tests, commit by path (vector, composite, skill plus mirror, script chain), then update `TASK_LEDGER.json`, `CHECKPOINT.json`, `LIVE_STATUS.md`, one line in `EXECUTION_EVENTS.jsonl`.
5. Issue the independent attribute re-review of PL-7 and PL-8 as soon as round 9 hands back (brief like `brief-attr-review.md`).
6. Issue the independent re-review of the diagram shots (all 18 once clips exist) and of composite shots 31, 29, 18 from `MEDIA/composite-proofs-fix2/`.
7. Run `python3 -m eav.cli provider-spend status --ledger ../../../docs/media-studio/spend/provider-ledger.jsonl` before any paid step.
8. After script v7.5 chain lands: edit the three strings of Appendix A, run `python3 make_contract_v3.py --at <UTC>`, `--write`, `python3 -m eav.cli prove-check`, then an independent read; ask the owner for the freeze words.
9. When a 48-frame run of the moving clips is done: tar its `.logged` PNGs under `MEDIA/moving-mv1-run2/` (or the matching clip name) and `python3 -m eav.cli media-push --root ../../../production/audiovisual/earth-stops <folder>`; `media-check`.
10. Reply to Codex's second-host work: verify the 712-position list rebuild, review R04's restored close view proof, start the ten 3840 plates except PL-7, PL-8.
11. Music: after the skill's rights classes land, make the stems (Colab first, six tries 3.5 minutes apart), record rights in `rights/assets.json`, run `python3 sound/arrange_mix.py` and `eav audio-check`.
12. Before every commit: `python3 -m eav.cli media-check --root ../../../production/audiovisual/earth-stops` (restrict to your own folders; other makers' unrecorded files, e.g. `voice/gemini-review/**`, are theirs), then `git add` by path only.

## Appendix A. `make_contract_v3.py` (copied from scratch so it survives; contract v3 draft generator, not run with `--write`)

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
