# Music route v1: how the earth-stops score can be produced with what the repo has

Decision paper for root, 17 December 2026. Paper only: no provider called, no job folder built, no ledger written.
"Read" means I read the code at the cited line. "Help" means I ran `--help` (only `eav audio-check --help`). I ran no other `eav` command.
Cue times come from `cue-sheet-v2.md` (generated from `timing/timing-v1.json`). Paths are under `skills/earnalism-audiovisual/` unless stated.

## 1. What `eav job music` needs, and what earth-stops has

| Need | Where (read) | earth-stops today |
|---|---|---|
| `record.json` from `eav init <source.json>` | `software/eav/cli.py:3424`; `_validate_export` `cli.py:3384` (language, units, content_sha256, edition_id, clearance); `_clearance_problems` `cli.py:3331` (owner-verified clearance for IN, US, GB, SG, PH, TH; non-public-domain titles refused) | None. No `source.json`. The clearance route for an original script is an `owned_original` rights file, which is the owner's call (`pilot-earth-rotation/prove/cold-start-report-20261216.md`, gap G1) |
| `plan.json` from `eav plan` | `cmd_plan` `cli.py:3742`; `_job_spec` calls `_plan(rec)` first, `cli.py:3772`, so even a scene-less job needs it | None |
| A spec JSON: `items` of `{key, prompt, seed, duration_s, lyrics "[instrumental]", role?}` and optional `"scene"` | `software/eav/colab_jobs.py` about 2347-2360; `MUSIC_REPO = "ACE-Step/ACE-Step-v1-3.5B"`, `MUSIC_STEPS = 60` at `colab_jobs.py:35-36` | None. Could be written by script from the cue list |
| For a spec with `"scene"`: an approved paper shot plan | `cli.py:4620-4641`; `shotplan.require_approved` `shotplan.py:793-832` | None. Earth-stops has its own manifest and scenes es01-es15 in the contract, not the skill's planner format |
| For `cue`: imported music job, approved shot plan per scene, `film/film-NN/voice/<scene>.wav` within 50 ms of the plan length, licence records for fx | `cmd_cue` `cli.py:11473` onward | No narration master wav, no per-scene voice file, no shot plans |
| Budget: title cap | `budget.py:41` default `TITLE_CAP` 60 CU | `title-caps.json` has no earth-stops entry. The contract's own ceilings are `colab_cu_max` 60, `modal_usd_max` 0, `hosted_credits_max` 11700 |

Precise gap: `record.json`, `plan.json`, an approved owner clearance, a spec file, and for `cue` also approved shot plans and per-scene voice wavs. The music items themselves are not the problem; the book-film bookkeeping around them is.

## 2. Options

Common facts. ACE-Step is recorded as Apache-2.0 in `references/free-stack.md:15`, `SKILL.md:172`, `references/production-record.md:83` and `cli.py:624-634` (`_music_licence`). `references/model-licences.md` has no ACE-Step entry: Hub-card reading, "Not recorded". The music notebook `templates/music_cell.py.txt` pins ACE-Step to a GitHub commit, uses 60 steps, and records weight hashes; it checks no licence at run time. MusicGen is forbidden (CC-BY-NC, `free-stack.md:37`, `_FORBIDDEN` `colab_jobs.py:268`). Commercially clear for YouTube by the repository's record: yes for ACE-Step, on the repo's Apache-2.0 statement, not on a card reading. Whether generated output carries rights the owner is happy to claim is the owner's call.

### Option A: fit the title into `job music` with a scene per cue
Steps: owner clearance, `init`, `plan`, an approved shot plan for each of es01-es15, one spec per scene, `job music` per scene, `import`, `cue`.
Model: ACE-Step 3.5B. GPU: Colab L4 or T4-class per the notebook, RunPod L4/L40S (`runpod_run.py`, music kind class). Minutes: about 14 jobs, each 5-8 min set-up plus about 13 s per 60 s stem (`free-stack.md:106-107`).
Cost (rates.json `music`: 3.0 s/step, 60 steps, decode 900 s, export 60 s, 3.2 units/h, margin 1.15): seconds = (180 x N + 960) x 1.15, CU = seconds/3600 x 3.2. N=3 items: 1725 s, 1.533 CU. Fourteen jobs: about 21.5 CU. With three seeds per role (9 items) about 36.9 CU, my rough figure, not checked against `rates.json`. These share the contract's 60 CU with the three Wan clips.
RunPod worst case, N=3: US$1.83 per job (formula in section 3), 14 jobs about US$25.6, above the US$15 managed-GPU part, so RunPod cannot carry Option A.
Goes wrong: duplicates the manifest as shot plans; needs `cue` and its -16 LUFS master; ACE-Step holds a key only 27 of 78 times (`style-packs.md:138`).

### Option B: scene-less stems bank (recommended)
Steps: (1) owner clearance, `init`, `plan` (still required, `cli.py:3772`). (2) A script writes one spec, no `"scene"`, with keys `<mood>-<role>-<seed>` (`bankcue.py:58-80`, read: one item per role per mood). Seven moods x three roles = 21 items: still (M01, M02), dry (M03, M04), round (M05), cold (M06, M07, M10, M11), deep (M08), tide (M09), warm (M13, M14); M12 reuses windows of dry, round, cold. (3) `job music` on Colab, import. (4) Arrange and mix with a short root script (section 4).
Model and licence: as above. GPU: L4. Minutes: about 7 min generation plus 5-8 min set-up on measured pilots; the forecast reserves 91 min.
Cost: N=21 gives 5451 s, about 4.85 CU on Colab. Music is not chunked (`colab_jobs.py:259`). RunPod worst case about US$2.97 (N=21), a reservation, not a measured spend. Nothing in the repo measures RunPod music. A Modal job was US$0.05-0.08 per 3-stem job (`style-packs.md:137`), but the contract has `modal_usd_max` 0.
Goes wrong: key drift between stems (35% hold a key); `mood_bank` is not carried into `job.json` (`colab_jobs.py`, read), so key naming is the only link; the arrangement script is new code; M03 needs 68.08 s from a bank of 60 s stems, so the arranger must loop or crossfade (`mix.arrange_cues`, `mix.py:234`, 1 s crossfade, loops short cues).

### Option C: VCSL local (CC0), no GPU
`job music --local` renders the CC0 kit `software/assets/music/vcsl-piano-harp-v1` (LICENSE file, read) with `compose.render` (`_local_music_job` `cli.py:4735`). It needs a confirmed score arc (an owner step in the make flow). Cost: 0 CU, 0 dollars. The drone is piano notes (tonic, fifth, octave); solo and phrase carry a motif, which conflicts with "no melody to hum". Whether the drone is good enough is "to be tried and heard". A direct `compose.render` call would skip the record but then no `cue` record exists. Best used as the fallback and for M14.

### Not tried
Hosted music (vidIQ, ElevenLabs music) would be a new provider route for this title; not recorded as allowed here and not costed.

## 3. Compute order and cost rule
Standing owner rule (AGENTS.md, 16 December 2026): Colab first, six allocation attempts 3.5 minutes apart, then RunPod through the runpod-jobs workflow only (`references/colab-operations.md`, section 13). RunPod worst case (read in `runpod_run.py`): (forecast + 900 + 1500 + 600 + 1200) / 3600 x (1.0 + 60 x 0.00014) x 1.10, in dollars, L40S ceiling 1.0 per hour; music disk 60 GB. N=9: US$2.21. N=18: US$2.78. N=21: about US$2.97. The reservation is charged to the provider ledger against the US$15 part. I did not read the ledger or any balance; root reads it before a request and records only that it was read.

## 4. Mix and measurement against the contract
Contract (`prove/contract-v1.json`, frozen): R-C2 integrated -14 LUFS +/-1, true peak at most -1 dBTP, narration-only short-term no lower than -18 LUFS. R-C3 music and effects at least 12 LU below narration while speech is present.
Skill film defaults: `FILM_LUFS=-16`, `REEL_LUFS=-14`, `LUFS_TOL=1.0`, `TP_MAX=-1.0` (`cli.py:400`); `film-recipe.md:117` R10: "Master -16 LUFS +/-1, true peak <= -1.5 dBTP". `cue.scene_mix` hard-codes -16.0 with a 17 dB voice-over-music margin, gate 16-18, `TRUE_PEAK_MAX=-1.5` (`cue.py:44-49`, 434-530). So `cue` and the film QC gate cannot produce the contract master.
Existing command that can: `mix.duck_and_master(speech, score, out, target_lufs, duck_db=19)` (`mix.py:124`), used with `REEL_LUFS` at `cli.py:10190`. It gates to +/-1 LU and peak at most -1 (`_loudnorm_gated`) and returns `score_stem`, which is the ducked score and can be passed as `--music`. Its ducker (`_frame_gain_db`, `mix.py:86`) returns 0 dB gain in pauses over 0.3 s, so the score rises in every pause. The sheet's silences and floors therefore need an arrangement envelope built before it, from `retime_cues.py --json`. `cue`'s own ducker (`cue.py:139-187`, `DUCK_BRIDGE_S=1.7`) holds across pauses under 1.7 s, but is unusable without the scene machinery.
Measurement (read and help): `eav audio-check` takes `--master`, `--narration`, `--music` (a music-and-effects stem), `--script`, `--transcript`, `--contract`, `--words-timing`. It reads thresholds from the contract (`audiocheck.thresholds_from_contract`: WER 0.03, -14.0 +/-1.0, TP -1.0, short-term -18.0, margin 12.0), measures `master_loudness` via `mix.measure`, `narration_short_term` and `music_under_speech` over 3 s windows with speech fraction at least 0.5 (`eav/audiocheck.py` about 257-470). It measures R-C2 and R-C3. It does not measure R-C1 listening or X-C5.
No narration master wav exists yet, so no mix or check can run until the take is assembled.

## 5. Interface sounds
`job sfx` (CPU Colab, Wikimedia Commons CC0/PD) does not suit ticks, drones or whooshes. Original synthesis by script (numpy tones, sine decays, filtered noise) fits the record format: `cue.sound_licence(path, ...)` `cue.py:897` needs a `licences.json` beside the file keyed by file name; `cue.licence_ok` `cue.py:756` accepts `"CC0-1.0"` with `basis.rule` null, `"cc0"` or `"cc0-synthesis"`. Format (`film-recipe.md:347-349`): `{"<file>": {"title","licence":"CC0-1.0","author","basis":{"rule":"cc0-synthesis"}}}` plus a declaration in `sfx/README.md`. Example: `production/audiovisual/bicharak/pilot/v5/sfx/licences.json`. `cue --fx` entries are `{"path","at","gain_db","fin","fout"}`; a root mix script can read the same shape. The CC0 dedication by the maker is a rights statement, so the owner confirms it. Cost: none; CPU seconds.

## 6. Recommendation
Option B, run on Colab first (six tries 3.5 minutes apart, then RunPod), with a thin root arrangement-and-mix script built on `mix.arrange_cues` plus an envelope from `retime_cues.py --json`, then `mix.duck_and_master(..., -14.0)`, then `audio-check` with `score_stem` as `--music`. Effects by numpy synthesis with `licences.json`. Option C only for M14 or as the fallback.
Why: it needs no shot plans, uses the stems-bank code that exists, costs about 4.85 CU (8% of the contract's 60 CU) and about US$2.97 worst case on RunPod, and does not depend on `cue`'s -16 LUFS assumptions.
Risks: the clearance and `init`/`plan` are still needed; ACE-Step has no card reading; key drift; new arrangement code with no test yet; ducker rises in pauses; P11 (0.08 s) cannot hold music at its floor (`cue-sheet-v2.md` section 0); Colab units are shared with the Wan clips.

## 7. Only the owner can decide
- The `owned_original` clearance and the CC0 dedication of the synthesised effects (R-E1).
- Whether ACE-Step output is acceptable provenance for R-E1 and X-EF-H6 when `model-licences.md` has no card reading.
- Any listening verdict (X-C5, X-EF-H7): rest at "stops", the three silences, the ticks, the end-card tone.
- Any spend beyond the caps, and any new provider.
Root decides: P11 handling, the shared-tick rule, -14 against -16, and using a script instead of `cue`.
