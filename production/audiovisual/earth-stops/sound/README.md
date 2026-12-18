# Earth-stops sound preparation (no GPU, no provider)

Written 17 December 2026 (UTC, `date -u`: 20:35Z to about 21:20Z). Nothing here is committed, staged or pushed. No provider was called, no `eav` command that writes a ledger or record was run (only `eav audio-check`, writing to `--out` in scratch). Audio files are private media and are not in git; they sit in `/tmp/claude-0/s/225564268549/scratchpad/sound/`.

## Status per step

| Step | State | Files here |
|---|---|---|
| 1 Narration master | done | `build_narration_master.py`, `narration-master-v4.json`, `wavio.py` |
| 2 Cue sheet v3 from timing v4 | done, `--check` passes | `cue-sheet-v3.md`, `retime_cues.py` (extended; v2 output byte-identical) |
| 3 Music spec, plan, rights template | done | `make_music_spec.py`, `music-spec-v1.json`, `arrangement-plan-v1.json`, `make_rights_template.py`, `owner-rights-template.json` |
| 4 Model licence reading | done (entry below, for root to place in `references/model-licences.md`) | this file |
| 5 Interface sounds | done | `sfx/make_sfx.py`, `sfx/licences.json`, `sfx/README.md` |
| 6 Arrange-and-mix chain on placeholders | done, passes R-C2 and R-C3 measurements | `arrange_mix.py`, `make_placeholder_stems.py`, `arrange-mix-proof-placeholder-v1.json`, `tests/` |

## 1 Narration master

25,476,000 samples at 48 kHz = 530.75 s = 12,738.0 frames at 24 fps (timing v4). Worst passage start error 0.0 ms, all 12 correlations 1.0 at lag 0, 0 clipped samples, sample peak -1.53 dBFS. Integrated -24.7 LUFS, true peak -1.5 dBTP, LRA 4.0. It is not normalised. Wall time 11.6 s. Scratch sha256 `fc148398e9dc326a3e8906c82f5caa765a3ff65b7607d1cf434458ac769bae18`.
Finding: over windows with at least 50 percent speech the raw short-term level has median -25.2, 5th percentile -27.9 and minimum -32.0 LUFS. One gain cannot give both -14 integrated and the -18 narration floor; the chain needs a rider and limiter (step 6).

## 2 Cue sheet v3

Generated from `timing/timing-v4.json`. 82 times compared with v1, 5 unchanged, largest move -22.75 s (M14 in); master 553.50 to 530.75 s. Longest cue M03 65.16 s, shortest M04 10.32 s. Findings the check still prints: P11 conflict (0.08 s gap against the 1.0 s plan), P12 note, ticks 3 and 4 only 1.64 s apart. New in v4: shot 25's anchor word "nasa's" is no longer spoken, so the offset falls back to the word at the plan position (tick 12, on "the" of "24-hour day"), recorded as a NOTE. Root or the owner should confirm that placement by ear.

## 3 Music spec

Option B stems bank: 7 moods (still, dry, round, cold, deep, tide, warm) times 3 roles (drone, solo, phrase) = 21 items, key `<mood>-<role>-<seed>`, model `ACE-Step/ACE-Step-v1-3.5B`, 60 steps, lyrics "[instrumental]", all in tonic D, 1,359 s of stems in all. Durations: still 36, dry 80, round 58, cold 120, deep 50, tide 55, warm 54 s.

What stands between this spec and a job (nothing below was done by me):
1. Owner: fill `by`, `quote`, `at` and `evidence` in the rights file made by `make_rights_template.py`, in the owner's own words, and confirm the CC0 dedication of the three interface sounds (R-E1). The template is refused by `sourcerights.check` as it stands, as intended. The adapter's Markdown subset refuses inline code and tables (line 3 of the reading copy has backticks), so root must prepare a clean input and recompute `input_sha256`.
2. Root: `eav make` / `eav init` with `--slug`, `--source-lang en` and the rights file, then `eav plan --root R` (required even for a scene-less job, `cli.py:3772`).
3. Root: a `title-caps.json` entry for earth-stops (default cap 60 CU; the contract's `colab_cu_max` is 60).
4. Root: `eav job music --spec music-spec-v1.json`, Colab first (six allocation tries 3.5 min apart), then RunPod through the runpod-jobs workflow only. Estimate about 4.85 CU on Colab, about US$2.97 worst case on RunPod.
5. Root: import, name the stems as `<mood>-<role>-<seed>`, then run `arrange_mix.py` on them. Owner: the listening verdicts (X-C5, X-EF-H7).

## 4 ACE-Step licence reading (proposed entry for `references/model-licences.md`)

Retrieved 2026-12-17T20:56Z from https://huggingface.co/ACE-Step/ACE-Step-v1-3.5B, which answers 307 to `ACE-Music/ACE-Step-v1-3.5B`. Licence field `apache-2.0` (card: "License: Apache 2.0"). Revision `82cd0d7b6322bd28cd4e830fe675ddb6180ce36c`, last modified 2025-05-22, not gated, not private; card by ACE Studio and StepFun. The card has no wording on commercial use. Its guidance: "Verify originality of generated works", "Disclose AI involvement", "Respect cultural elements and copyrights"; out of scope: "Generating copyrighted content without permission" and "Misrepresenting AI-generated music as human-created". Treat these as developer guidance and meet them by disclosure in the film's synthetic-content record; the licence grants use of outputs. A reading of the licence text, not legal advice. Flag: `MUSIC_REPO` in code still names the old org (works through the redirect).

## 5 Interface sounds

See `sfx/README.md`: tick 0.06 s, whoosh 0.60 s, drone 36 s, peaks -10, -12, -14 dBFS, first and last sample exactly 0, `cue.sound_licence` returns `cc0-synthesis` for all three, deterministic rebuild.

## 6 Arrange-and-mix chain (placeholders)

`arrange_mix.py` builds the bed from the plan (windows, level and floor ramps, cue edges), levels the narration with a rider, local floor lifts and the skill's limiter, ducks and masters with `mix.duck_and_master` (19 dB duck, -12 dB score gain), adds effects after the ducker, masters once by one linear gain, scales stems to master level and runs `eav audio-check`. It does not use `mix.arrange_cues` (forced 1 s fades, loops to fill gaps, no envelope).
Result, run of 21:07Z (`arrange-mix-proof-placeholder-v1.json`): master -14.0 LUFS, true peak -2.4 dBTP, LRA 2.5; narration short-term minimum -18.0 LUFS (floor -18); music margin minimum 13.0 LU (need 12); mastering residual 7e-5 (one linear gain, +15.0 dB); WER not run (no transcript supplied). Wall times: bed 10.0 s, narration levelling 83.3 s, duck and master 33.5 s, stems at master level 33.2 s, audio-check 14.3 s, total 177 s.
Scratch sha256: master `32dfceece01467090150875350863af6ac2a07619d993c8ff222f17e1f1484a4`; narration at master level `99d366100f28810163fb50996c365e798e43f0a4c981173c66cbf6f686ab0af0`; bed at master level `86a52fe95913e32f3e2e3000de799d5595bb86b0d20821d901f692ed3a82fb56`; leveled narration `4c4f43dab3a64e2fcd72ecb3d02c6f0b6dd0bab4327e2acf7ee091911aa224e7`; bed for ducker `710ed98c6d3228573b86cd602844a0f986d343e19137d927f48d77607d1bf5bd`.

## Risks and what a placeholder cannot show

- Narration peak-to-loudness is 23.2 dB raw; a -14 LUFS / below -1 dBTP master leaves 12.6 dB. The limiter reduced the loudest peak by 15 dB and 30 percent of 100 ms frames by more than 6 dB. Whether that sounds natural is a listening call for the owner.
- The -18 floor needed four local lifts (1.5, 1.7, 0.6, 3.1 dB at 32-35 s, 170.4-173.4 s, 281-284 s, 436.6-439.7 s), and the minimum sits exactly on the floor. A real take change can move it; rerun the check.
- Effects placed before the ducker would be ducked about 31 dB and be inaudible, so they go after it (`--fx-mode after-duck`).
- The cold stem's windows are reused across four cues plus M12; the skill's `bankcue` variation guard is bypassed because `cue` is not used.
- A placeholder cannot show: real music's spectrum or masking of speech, key drift, pulse, whether windows and loops sound musical, tick and whoosh audibility, or any listening verdict.

Tests: from this folder's parent, `pytest sound/tests` (19 tests: timing arithmetic, windows, level breakpoints, rider, lifts, cue sheet v2 and v3 `--check`, spec shape).

## 7 First real mix, from the 21 generated stems (18 December 2026, 08:22Z to 08:45Z; maker's state, nothing heard)

Inputs: the 21 stems of job `music-4285f52d` (ACE-Step v1 3.5B), narration master v5 (sha256 `1f70007f…5ed0`), `timing/timing-v5.json`, `cue-sheet-v4.md`, `arrangement-plan-v1.json`, the contract `prove/contract-v3.json`. Audio stays in scratch (`/tmp/claude-0/s/225564268549/scratchpad/sound/mix1/`), never in git.

- **Stem intake** (`stems_intake.py`, `make_intake_report.py`, `stems-intake-v1.json`, `stems-intake-v1.md`): all 21 hashes equal the job's `.media.json`; none clipped, none with digital silence inside, no click, no mains line. 3 USABLE, 18 USABLE WITH LIMIT, 0 NOT USABLE, so **no substitution** was made. Limits are measurements: tonic D is not among the two strongest pitch classes in 12 stems, onset pulse of 0.6 and over in six stems, tide-phrase stops at 46.4 s of 55 s (its cue M09 is 52.1 s, so the phrase layer is silent for the last 5.7 s), a 43.07 Hz line in several stems. Everything that needs ears (vocal-like timbre, audible pulse, tonal clash, beauty) is NEEDS A LISTENER in that file.
- **Chain change** (`arrange_mix.py`, one line): the timing file rounds `master_s` to 4 decimals (535.5833), which is 2 samples short of the 12,854 frames of the narration master, and the length check refused the first run. The total is now snapped to whole 24 fps frames (`round(master_s * 24) / 24`), tested in `tests/test_stems_intake.py`. No other change; the placeholder proof is unaffected.
- **Run** (`arrange_mix.py --stems music/music-4285f52d --timing timing-v5.json --contract contract-v3.json --bed-lufs -32 --tag mix1-`; `-32` is the setting the placeholder proof used, not tuned): master 535.5833 s = 25,708,000 samples, no length problem. The skill's gated master is 16-bit; `measure_mix.py` writes the same sum (narration plus bed, both at master level) as 24-bit stereo, which differs from it by -101 dBFS RMS. Both read -14.0 LUFS, -2.4 dBTP, LRA 2.5.
- **Rows** (`arrange-mix-proof-v1.json`): R-C2 integrated -14.0 LUFS PASS; true peak -2.4 dBTP PASS; narration short-term minimum -18.0 LUFS PASS (exactly on the floor, as in the placeholder run; four local lifts, 1.5, 1.7, 4.4 and 2.5 dB at 32-35, 170.4-173.4, 282-285.4 and 437.9-441 s); R-C3 music-and-effects margin minimum 13.8 LU PASS over 5,159 speech windows (music alone 20.5 LU). R-C1 not run (no transcript), R-C4 NEEDS A LISTENER. No row failed, so no corrected mix was made.
- **What the meters do not say.** The bed is very quiet: music alone reads -43.9 LUFS integrated and -36.5 LUFS in its loudest 3 s, 22 LU under the master; the margin has only 1.8 LU of room above the contract's 12, so the bed cannot be raised by much without a change of ducker design. Whether it is audible, too quiet, or masks consonants in 2-5 kHz (the worst moment, 340.9 s, has the bed 1.4 dB over a very weak narration band; eight more within -10 dB) NEEDS A LISTENER. The ducker is 19.0 dB at all 99 entries, ramps 0.3 s at most; two exit ramps (183.55 and 261.3 s) take 1.55 s. The master ends on room tone at about -56 dBFS (last music 522.9 s, end-card tone off by default), with no fade on the last sample (|x| = 0.002).
- **Listening copies**: `listen/mix1-master-256k.m4a` and `listen/mix1-excerpt-120s-256k.m4a` (AAC 256 kbit/s). The excerpt joins three cuts with 0.5 s fades: 18.0 to 53.0 s (quietest narration window, ending 35.0 s), 356.0 to 396.0 s (two of the three loudest bed windows, ending 371.2 and 392.2 s) and 490.6 to 535.6 s (the third, ending 509.6 s, and the tail).
- **Rights draft**: `music-rights-draft-v1.json` (18 music rows, 2 sound rows) for root to enter; origin `ai_generated` / `script_synthesised`, ownership `none_asserted`, `commercial_use` stays `unverified` for the music because the model card has no wording on outputs, Content ID not checked, revision and weight hash not in the generation record, `disclosure.json` has no `synthetic_music_or_sound` field.
- **Disk**: the container disk was full between about 08:16Z and 08:21Z; the first run died writing the bed; every file listed here was written or re-written after space returned (11 GB or more free) and decoded.
