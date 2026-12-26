# Lessons from the independent reviews (film 1 "Thakurda", f01s001-f01s028)

What the independent reviewers raised again and again. Read this before a paper edit; the measurable ones are `shotlint`
advice (L1-L13) and print when `plan-shots` runs. `L13?` is opt-in (`eav/depicts.py`): a planner-input shot may carry
`"depicts": [{"clause": "<spoken clause>", "shows": "<the visible element>"}]`; every spoken clause of a shot that has the
list and no matching entry is advice, and the reviewer's `.av.md` gets a "Word to prop" table. Nothing is printed for a film
in which no shot has `depicts`; the data sits beside the shots in the plan (`sp["depicts"]`), outside the plan hash and the
shot cache keys.

## Pictures (FLUX stills, 180-token prompt)
- Positive-only: "no horses" draws horses. Say what is there ("slack traces on the floor"), never what is not (L8).
- Concrete and drawable: "hidden sorrow", "sceptical eyebrow", "as if the house still lived" cannot be drawn. Use
  "eyes glistening, a closed-lip smile, gaze lowered".
- At most 2-3 people. A bible group line ("three men with a tobacco packet") draws three men: give a one-person shot its own
  bible entry or use a close-up of one face.
- Hands to faces, reflections, mirrors, glints garble (L10). "Hands resting on his knees" is safe; arms-only framings
  ("chest and forearms") avoid the face.
- A tilted balance is drawn level: show the heavy pan as the content (coins low, sheet high) and check the still.
- Lettered things (ledger, plate, sign, coin) are "plain", "blank-faced", "unlettered" (L3).
- A person word needs `bible_refs` (L6); a shadow-only shot needs none, or the builder draws the man.
- Motion words ("swinging", "flying", "crumbles") are not still pictures: describe the held moment.

## Wan shots (5B model)
- One filmable gesture per action; every figure already in frame; nothing enters, nothing touches, no hands to faces.
- Faces, hands or a climax: 1280x704 (about double the cost of 896x512). Beats with no face or hands may stay at 896x512.
- The action that carries the story must land in the first clip (a clip is about 5 s; the second starts near 5 s).
- Put the Wan on the beat that cannot be cut (an unpunctuated clause over 6 s) when it is also the right beat.

## Sound, light, layers
- A bed (lane ambience, room tone, rain, birdsong) runs under a whole run of shots or not at all (L9); sfx only for visible sources;
  a visible flame needs flame sound and the reverse (L5); no crowd murmur on a lone figure.
- One light family per run (L11); end a scene in the light the next one opens in; no dusk-morning-dusk flipping.
- A dissolve only between layers; present = story time, memory and imagined only where the text says so (L1, L2).

## Story and continuity
- The picture says what the words say (R7): "none was my equal" is not a level balance; "I never greeted him" is not a bow.
- The father is never drawn (objects stand for him); no named persons the book does not name; no lettering or numerals.
- Props follow the text: no invented ancestors, boys, garlands, crowds; a prop held in one scene is held in the next.
- A repeated motif must change (R8); neighbouring shots and scenes must not repeat a composition (L7).
- Match neighbours: the same window open or shut, the same carriage far or near, the same dress (formal dress without the shawl
  when the text puts it elsewhere).

## Timing
- Cut only in a measured pause. A pause shorter than 0.15 s at -38 dB is cut only under a recorded `breath_min` (0.05-0.15,
  `grant_breath.py`); where a pause is long enough but its middle leaves a shot a few milliseconds over 6 s, set `cut_at`.
- A regenerated narration voids every plan: run `scene-timing` (stale `voice_sha256`), then `software/scripts/retime_rows.py SCENE --write` (old shot starts mapped to the nearest legal new start, cuts only in measured pauses, `cut_at` and whole-beat shifts to keep every non-Wan shot under 6 s and the peak shot over 4 s, peak second carried to the same words), then `plan-shots`; a shot whose own words run past 6 s with no pause needs a new shot or a Wan beat. Approval still needs an independent reviewer.
- Split rows put their words at an even rate: pictures may sit about 1 s off their words; the fidelity note says so.
- The peak sits at 70-85 % of the scene on a word or a measured pause (so the music silence falls on it), is at least 4 s long,
  and is planted by an earlier shot. When the real turn lies outside the window, keep the best in-window beat and note it.

## Process
- Draft in parallel, review independently, apply fixes, re-plan, approve: about 6 sonnet agents per 20 scenes covers a film.
- Re-planning an approved scene drops its approval: never re-run plan-shots on an approved scene without meaning to.
- Keep briefs and scripts in the skill (`references/briefs/`, `software/scripts/`), not in a scratch folder.

- Swapping a negative for another word that cannot be drawn ("silent", "dark blue", "no horses" -> still names horses) fails
  the same way: say what is visible ("closed-lip smiles", "a deep blue square of dusk sky", the pole resting on the floor).
  A crop is stated by what fills the frame ("the frame ending at his ankles"), not by what is absent.
- Do not re-plan a scene whose stills are already generated for a lint nicety: the stills bind to the shot's words.

## From the first stills round (film 1, 5 Dec 2026: 68 stills, gate fails measured by software/scripts/gate_summary.py)

- Of 44 scene stills, 5 hard-failed (an `anachronism:` note, not `possible anachronism:`): exterior street and house views drew
  electric cables, lamp "threads" read as cables, a brass bowl on its side read as a gas cylinder. Name the period object
  exactly and give the sky and walls: "bare lime-plastered walls, open clear sky above the roof edges, an iron oil street lamp
  on a bracket"; "short curled pieces of silver zari thread"; "a wide shallow brass lamp dish with a ring of wick-cups".
- `possible anachronism:` notes (spotlight on a lamp, plastic) are advice for the pick, not a redo. Redo only a hard fail.
- A hard `modern eyeglasses` note on a character whose bible entry lists spectacles is a false positive: leave the bible
  alone and tell the owner at the pick (a gate override is the owner's).
- Anchors: run `software/scripts/anchor_check.py` before the owner picks. A candidate with no detected face makes the identity
  gate `not_run`; frame anchors facing the viewer, chest-up, hands out of frame (hand-detached notes came from hands on canes).
- A redo is a new stills job per scene (a film-wide job reads one spec per scene), 3 candidates, new seeds, same bible lines;
  a spec in `specs/stills-<scene>-redo*.json`; ask for 3 candidates with `job stills --candidates 3` (an item's own `candidates` key is ignored, and a one-candidate redo that fails again wastes the round). Never edit a shot's words for it when its stills exist: the stills bind to the plan.
- Redo round 1 (5 Dec 2026) failed again for f01s003 shots 2, 5, 6: I had added "an iron oil street lamp on a bracket", and the still drew
  wires across the sky and a modern streetlamp. A street lamp or bracket invites wires: leave lamps out of exterior street views, and
  describe the roofline ("straight roof edges against a clear empty sky"). Look at a failed redo before the next round (one image).
- Settle a batch's observed CU pro rata to the reservations when Colab shows only the total balance drop; say so in the report.
- Redo round 2 worked once the lamp was gone and 3 candidates were drawn: of 9 stills, 4 had no hard anachronism (every shot had one).
  Three candidates per redo shot is the default for a hard-fail redo; one candidate is a coin toss the gate loses about half the time.
- **Film-wide stills round (5 Dec 2026, scenes 4-28, 350 stills, 4 chunks, 3.9 CU).** Build every scene's spec from the approved plans with
  `scripts/stills_specs.py` (appearance lines, subject, framing, place, palette, light; token-checked with the builder's own
  estimator). Hand-writing 350 prompts is the slow path. Three things that cost a round trip:
  - The builder's limit is 180 tokens **including the house style (about 63) and the confirmed style pack prefix (29 for Thakurda)**:
    an item has about 88. Check with `stills_specs.py` before `job stills`; 45 plan subjects (of 350) were too long and were shortened
    once in `specs/stills-subject-fixes.json`. Shorten the subject (who, the one action, the setting, the light), never the plan.
  - Period words clash with objects: a coach's "pole" is refused by the period check (use "shaft"). Rewrite in the prompt only.
  - Ask for the film's one stills job with `--spec specs/stills-film-NN-rest.json` (a `"scenes"` list plus all items): it splits into
    chunks by itself (350 stills = 4 chunks, 1.73 CU forecast each, actual 0.76-1.34).
- **Gate round for the same job: 55 of 350 hard fails (16%).** Causes: wires/spotlight/AC/gas cylinder in lamp, dusk and sunlit-lane shots
  (about 30), "modern eyeglasses" on old men (about 15; 4 were the deputy's bible spectacles), detached hands (a few). The deputy exemption
  applies only when "modern eyeglasses" is the **only** anachronism: f01s018-14 also had a spotlight and needs a redo. Let
  `gate_summary.py ... --redo SPEC --out OUT` write the redo set (it applies that rule); do not classify by hand.
  A redo of all hard fails at 3 candidates and new seeds costs about 3 CU for 50 shots: cheap against the owner's time.
- **Drive fetch** goes to haiku sub-agents, one per chunk, in parallel (`briefs/drive-fetch.md`); their listings page unreliably, so
  every brief demands count checks. Import chunks one at a time. A finished run's report from the owner may omit the final balance: settle
  from the elapsed time or pro rata, say it is approximate, and correct the ledger when the owner's next balance arrives.
- **`film-estimate` prices the R1-minimum plan, not the approved plans** (film 1: 26 CU against 121 CU for the approved plans with 25 Wan shots).
  Before quoting a film's price, total the approved plans (stills + film_clips) and say which figure is which; never `--record` the minimum.
- **Redo round 1 result: 48 of 51 shots got a clean candidate from 3 draws (94%).** `gate_summary.py` now prints the per-shot
  outcome (a shot is only open when every candidate hard-failed) and takes only those into `--redo`. The three left, and the
  deputy shot f01s018-14, were sky-and-roof views ("a low angle upward", "far down its length", "a bare empty lane") that draw wires:
  describe the roofline ("straight roof edges against a clear empty sky") and hard sunlight, never an empty lane or an upward angle.
  "an old man" draws spectacles; "a bare-faced grey-haired man" does not.
- **Redo rounds 2 and 3.** Rewording the sky ("a clear empty sky", no empty lane) rescued 2 of 4 shots; the two exterior views with a
  large sky (f01s012-18 lodging front, f01s020-4 midday lane) drew wires in 13 of 13 candidates over three rounds. When a shot has failed
  twice, stop rewording the sky: change the composition so the sky is out of frame ("tall whitewashed walls filling the frame to the
  top edge", "wall filling the frame"). Plan subjects stay as approved; only the prompt changes. Colab balances drift more than the
  forecast (the 51-shot redo cost 2.77 CU against 3.22 forecast, but 1.47 CU of that was failed T4 attempts and stuck allocations):
  record the owner's balance after every batch and settle from that, not from elapsed time.
- **Close every stills round with a per-shot census, not per job**: count the plan's shots against the stills present and their gates
  (`gate_summary.py` per-shot line, plus a shots-with-no-still check). The film-1 census found two Wan shots (f01s001-12, f01s002-9)
  that no job had ever drawn, because the hand-written scene-1/2 specs skipped them; `stills_specs.py` writes every shot of an
  approved plan, so use it for early scenes too (its tail rule treats "mansion" as Nayanjor). A 2-still job costs 0.82 CU, mostly the
  300 s setup: batch stray stills into the next stills job when one is due.


- Pick sheets: `scripts/contact_sheets.py TITLE_ROOT FILM_N` renders the whole film's stills (8 shots per page, all candidates, gate colour border, ★ = suggested newest non-hard-fail) in under a minute into `picks/sheets/` with `index.md` and a draft `recommended.json` for `eav pick`. Build them as soon as the last redo is imported so the owner never waits on picks. Deputy-spectacles shots carry no ★: the override is the owner's.

- Clip jobs: `scripts/clip_specs.py TITLE_ROOT FILM_N` writes `specs/<sid>.film_clips.json` from the approved plans and the recorded picks (picked still copied sha-checked to `clip-sources/<sid>-<n>.png`; 2 takes per Wan shot, each a chain covering the shot; `--price RATES` prints per-scene CU). A film-wide spec (`scenes` + `items`, glide-only scenes listed without items) builds the whole film's sessions in one `job film_clips` call and reserves them all at once, so check the month headroom first: all 37 sessions of Thakurda reserved 80.13 CU of the month's 86.68. Count plan shots against picks (not against candidates) before building: two Wan shots (f01s017-5, -8) had no still because the scene spec had been written before the plan added them.
- The gate rule `pick` applies is `pass is False and not needs_review`; eyes == 0 on a closed-eyes pose (praying) is a false positive that only the owner can override. Sheets and gate_summary now use the same rule.
- A film-wide `job film_clips` puts every glide depth still into session 1: for 346 stills the zip was 342 MB and GitHub refused the push (100 MB limit), the Codex route being git. Build film_clips in groups of scenes (about 80 depth stills each, `specs/film-clips-NN-gK.json`) and check `ls -l jobs/*/inputs.zip` before committing; never commit a file over 95 MB. Supersede (0 CU) is allowed for never-run jobs only.
- **Colab hands-on round (Thakurda film 1, Dec 2026)**: the manual run is the bottleneck, so its levers now live in `references/colab-operations.md`:
  A100 first (HD clip 0.27 CU in 215 s against 0.60 CU in 900 s on an L4), stop a stuck or sub-22 GiB allocation at once (failed T4 attempts were 1.47 of
  2.77 CU in one redo), group builds under 95 MB zips with `scripts/handover_check.py`, keep the 25 % reserve when reserving a month (all 37 clip sessions took 80.12 of
  86.68 CU, leaving 6.55 CU: reserve less next time), rework was 5 of 9 stills sessions, and Modal can take only part of a film's clips under a US$10 title cap.

## Learning loop: picks that came back (6 Dec 2026)

- Evidence of what happened to root's autonomous picks (owner overrules, rework from later gates, qc, film scores and critique findings: `eav retro`,
  `references/choose.md`) may tune the pick judge, only inside the hard bounds in `policy_tune.py`, one step per accepted change, and only when
  the backtest does not get worse. Tuning only tightens (a higher margin or minimum dimension, weight moved toward the dimension a low score predicted trouble in).
- The judge never decides alone on a certain fail: a gate fail, a failed motion gate or a red face or identity gate stays ineligible however
  the policy is tuned, and `--override-fail` stays the owner's.
- Every accepted change is logged as a `kind: tooling` row in `decisions.jsonl` (`scripts/decide.py --kind tooling` when done by hand; `evolve`
  appends the same row itself) and is a new `choose-policy.json` version, mirrored under `.agents/` in the same commit.
- A pattern seen in two or more picks is a lesson candidate from `retro`; it becomes a line here, or a `shotlint` advice code with a test when
  a program can measure it.

## Modal A100 clip re-rolls: s12/11 (Thakurda, 7 Dec 2026)

- One A100 leg (2 SD clips, 896x512) settled at US$0.83-0.89 from Modal rows; the worst case reserved is US$3.60, so the cap check
  refuses a re-roll when title headroom is under that reserve, and one leg settling frees about US$2.7 again. Plan re-rolls one or two at a time.
- Takes 1-4 of s12/11 (boulder tips, bounces, "dust and pebbles streaming") each failed motion or face on some clip; take 4 failed
  the motion gate for periodic near-duplicate frames (spacing 4). Takes 5-8 (new prompt: slow, heavy, steady roll, "thin veil of dust", no bounce) had
  0 motion fails over 8 clips. Lesson: for a falling or rolling object give one slow action per clip and no debris verbs; fast chaotic
  motion is what Wan stutters on. The prompt changed the result, the seed alone did not.
- Same-prompt re-rolls differ little by gate numbers (borderline jumps 4-6.6x the median, 0-6 near-duplicate runs); once the prompt is right,
  look at the contact sheets before spending another take. Gates stay reports; picks are the owner's.
- Build the next take's spec by copying the last one and changing key, seed (+2 per take) and continue_from; `job film_clips` prints a
  different id in its "Next" hint than the job directory it builds: use the directory name for `modal-request`.

## P4 backtest of the pick judge on the owner's stills picks (Thakurda, 7 Dec 2026)

- 44 sets (three or more candidates, the owner's own picks as truth), each reviewed blind by two model critics and one devil's advocate
  (12 sub-agents of one tier, same model family: `independence` in the report says so). Result: agree 8 of 44 (18%); the bar is 70%, so
  `stills_apply_enabled` stays false under policy v1. Of the 16 sets where the judge named a winner it matched the owner on 8 (50%);
  in 28 sets the critics split, so no winner was named and each counts as a disagreement.
- The owner's picks skew late: candidate 3 in 27 sets, 2 in 14, 1 in 3. "Take the last candidate" would have matched 61%. Candidate numbers
  are generation order, which the blind sheets hide; the judge cannot know what the owner knows about later redos. Do not tune the
  rubric weights from this alone: first test whether the owner's picks follow the identity and period dimensions the critics scored
  lowest (`eav evolve` takes one change a round and must log it).
- Cost lesson: 132 reviews took about 15 minutes with 12 parallel sub-agents of 11 sets each; a smaller sample (the 16 decided sets plus
  8 split ones) would have told the same story. Stills stay a recommendation; clips apply is unaffected.

## Thakurda retrospective: what to change for the next title (7 Dec 2026)

Evidence: production/audiovisual/thakurda/decisions.jsonl, modal-requests/*.json, allowance-ledger.json (ledger estimates; no Modal bill was reconciled).

- **Worst-case reserve is the main cost and delay driver.** 26 settled Modal jobs reserved US$85.06 worst case and settled at US$30.96; a single A100 re-roll reserves US$3.60 and settles near US$0.85-1.1, which caused 5 cap refusals and 4 cap raises. `budget.gpu_seconds` prices the SD clip on the A100 with the L4's 435 s, and `decode_s` 900 / `start_overhead` 600 in rates.json are ESTIMATES. Measure them, run `modal-reconcile` before cap checks, and fix the SD A100 figure. Until then, size a title cap with the reserve, not the settled cost.
- **One re-roll job per review round.** Collect every FAIL or two-critic REDO shot, give each two seeds and a CHANGED prompt, and request one job. Each A100 job carries about US$0.60 of start overhead; s12/11 takes 3-8 as six jobs cost US$5.12, batched about US$2.0. This replaces "plan re-rolls one or two at a time" above.
- **Change the prompt, not the seed.** Same-prompt re-rolls wasted US$1.68 (s12/11 t3-t4) and US$2.61 (unpicked t5-t7); stop re-rolling after a clean contact sheet.
- **Gates miss what critics catch.** Motion gate over 98 clips: 40 pass, 43 review, 15 fail, and four picked review flags were false alarms. It missed s14/9 (a brass pan swelling into a disc), s23/10 (a hallucinated face), s15/5 (back-turned narrator with a head pop) and s26/10 (an arm snap). Run two blind critics on every take when it is imported, before it can be picked; when most face samples have no judged eyes, the face gate should say "n/a", not "review".
- **Pick judge margin.** 8 of 17 clip picks were hand-recorded, three of them below the 0.4 margin (0.2, 0.275, 0.325) with both critics and the advocate's runner-up naming the same winner. Hand-recording with a logged reason is allowed; an owner decision on a "unanimous below margin applies" rule is pending.
- **Release reservations.** Jobs refused by a cap or never requested still held 20.38 CU of Colab reservations (7 jobs). Close deferred jobs when the route moves to Modal.
- **Plan the score before assembly.** A film that is assembled with `--shots` needs a per-scene cue for every scene; a title with no confirmed score arc cannot assemble. Confirm the score arc (local VCSL is free) at the start, with the treatment, not at the end.
- **Owner minutes were never logged.** Log every hand-over with `scripts/timeline.py --owner`; Thakurda has a 9.7-day span and no owner-minute baseline.

## Thakurda assembly and QC loop: what broke and what now stops it (8 Dec 2026)

Each line is a mistake of this run, its cost, and the permanent change (code unless marked).

- **195 planned sounds were never cued; the film assembled, scored 90.8 and only qc found it.** `cue --fx` accepted an empty fx and the
  plans' `sound.sfx` names had no files. Now `cue` prints `warning: N planned sound(s) ... not placed` (the R4 check, run at cue time);
  `scripts/fx_from_plan.py` turns the approved plans plus a folder of CC0 files into every scene's fx.json (bed runs, foley at the
  shot, levels under the scene's own voice, a fallback bed so no scene is silent, a main bed from its first listing to the scene end so
  day and night never mix). The CC0 library is original numpy synthesis (`<title>/sfx/synth_sfx.py`, licences keyed by file name):
  brief a sub-agent with `references`' name rule (name lower-cased, hyphens) and verify its files yourself (`ffprobe`, peak, licences).
- **Baked letterbox bands (13-73 px of 768) in 36 glide stills failed `black_bars` after a 40 minute encode.** The film step now writes a
  trimmed copy (`film.trim_still_bands`: crop the flat black top/bottom rows, cover-fit back, the depth map cut alike) into
  `film-NN/stills-trimmed/` and renders from it; the pick, its sha256 and the depth-map binding stay as imported. A still with
  over 22% banding stops the film (regenerate it). Side bands are painted walls and are left alone.
- **Never edit a still in place: film stills are hard links to the imported candidates, and `film` rebuilds `film-NN/stills` from the
  picks on every run.** My first trim wrote through the link (changing the tracked candidate, restored from my backup) and the next
  film run overwrote it anyway; the depth map is keyed by the still's sha256, so a changed file lost it. A fix to what a film sees
  belongs in the film step, on a copy.
- **A generated clip can pump brightness by 10+ levels (f01s006-5) and fails `hitches`.** `film.clip_pumps` measures every Wan/hosted clip
  (p95 step over 3 or any step over 4 levels) and `_encode_wan` applies `deflicker` to those only; a clean clip keeps its cache key.
  Boundary hitches of 1-4 levels where a clip enters a dissolve are not clip faults: look at the film, do not re-roll for them.
- **The staged join was added only after two OOM kills at 411 inputs** (ffmpeg holds 30-50 MB per input): above `STAGE_INPUTS` (100) clips
  the join is staged; keep ~5 GB of disk free for it and never raise the limit.
- **`--burn` encodes the audio twice and the true peak differs by up to 1 dB run to run;** the master failed the -1.5 dBTP gate by 0.1.
  `film` now borrows the burned rendition's audio (stream copy, `film.remux_audio`, recorded as `meta.audio_from`) when only the master fails.
- **Wait on a PID, never `pgrep -f`** (it matched its own command line, I declared a live run dead and launched a duplicate that overwrote
  the recorded film). **`setsid nohup` forks:** `$!` is not the script; `echo $$` inside the script to a pid file. Killing "the loop" by
  that `$!` left two re-cue loops racing on the same files. A `| grep` in a detached script buffers its log until exit: do not read
  progress from it.
- **A chained script keeps going after a failed step:** the first film run stopped after 7 s (rc 2) and the chain still ran
  `film-score` and `qc` on the stale film. Chain steps with `&&` (or `set -e`), and print each step's exit code.
- **Killing a script leaves its ffmpeg children running** (4 decoders ate 70% CPU each until killed by PID): kill the children too, and
  check `ps` for orphans before launching the next heavy step.
- **Edit the code a running chain will import only atomically and tested** (a chain's later `film-score`/`qc` step loads the new files).
- **The identity gate's shot pool depends on the picture the film sees, not only on the picks:** trimming the letterbox bands changed
  the stills the gate compared, so ear_ratio and torso_red_delta fired on pose artefacts (f01s012-16 narrator three-quarter turn,
  f01s023-14 kusum lamp-lit profile) and stopped the film at run 13. Read the sheet, record the override with the sheet's reason
  (`picks/gate-overrides.json`, root's call, the owner may reverse), and log it; a gate that stops after a tooling change is the
  gate working, not a regression to patch away.
- **Disk was the real limiter, three times (2-3 GB free during the join):** a stale scratch checkout in the scratchpad held 5.3 GB.
  Before a long render check `du` of the scratchpad and delete finished scratch copies; do not leave a second production tree there.
- Process (workflow, no code): decide the fx and ambience rule before the first re-cue (it was run three times: coverage, then day/night);
  run `film-score` and `qc` on one scene's cut (`film --scene`) before the whole 40 minute film when only mixes or stills changed.

## 8 Dec 2026 retrospective: measurements that failed the film for the wrong reason
- **A gate that fails every window of a film is a measurement smell, not a mix fault.** `film-score` read speech 16.6 dB UNDER music
  in all 1541 windows (0 of 5 points) and `qc` failed 25 of 28 scenes' margin, yet the mix records said voice 17 dB over music. Cause:
  the mix chain delays the voice by 5.0 ms (239 samples at 48 kHz), and a one-gain fit of the narration inside the mix leaves the voice
  itself in the residual. Aligned, speech is +15.9 dB over everything else and every scene's margin is 16.5-16.8 dB. Both fits now
  estimate the lag first (`film_quality.mix_lag`, `qc.voice_lag`; a 3:1 decimated search is only good to +-1 sample, which still
  costs ~13 dB at 6 kHz, so settle the last samples at full rate). Before trusting a failing gate over the whole film, cross-correlate the
  two signals and read the residual's spectrum; add a synthetic known-delay test to every gate that fits one signal inside another.
- **Compare like with like in a level-jump check.** Seven "jumps" of -8 to -12 dB were a 64-94% voiced window next to a 0-35% voiced
  one: speech then a pause. `film_quality.level_steps` now compares voiced frames with voiced frames and pause frames with pause
  frames (each counted only with at least 0.5 s of them) and ignores the speech/pause alternation.
- **A Modal image must carry everything the notebook's own `pip install` cell would install, in the same order, and its transitive
  pins too.** Run 1 died on a mixed `huggingface_hub` (the cell reinstalled it under the loaded modules); run 2 on `sentencepiece`
  0.2.3, whose protobuf-7 generated code (`gencode 7.36.1`) cannot load under the cell's `protobuf<7`. Check a suspect wheel before a
  paid re-run: `pip download <pkg>==<v> --no-deps --only-binary=:all: --python-version 3.12 --platform manylinux2014_x86_64` and read
  its `*_pb2.py` header (a `ValidateProtobufRuntimeVersion(...)` line means it needs that protobuf). The cell and the image now pin
  `sentencepiece<0.2.3`; `tests/test_modal_run.py` ties the image layers to the cell text.
- **ffmpeg started without `-nostdin` swallows the shell's next stdin bytes**: a chain fed on a shell's stdin (`bash -s`, `sh < file`)
  lost the line after `film` (`cho: command not found`), so `film-score` never ran. `eav.cli` now points fd 0 at /dev/null first thing.
- **A status note must come from the same logic the command uses.** `status` said narration "is rebuilt" from the rebase event
  alone; it now asks `_latest_job`/`_stale_narration` and says current, built-not-imported, or not rebuilt.
- **Parallel code agents without worktrees** (disk had 6 GB free; a worktree of this repo does not fit): give each a disjoint file
  set in the shared checkout, forbid commits, and commit explicit paths from root after each report. The `.agents` mirror drifts the
  moment two agents edit: re-sync it once, at integration, and run `test_skill_files`.

## 8 Dec 2026 efficiency pass: every lesson so far in one place

Sources: the sections above, `thakurda/decisions.jsonl` (118 rows) and `qc/report.json`, the Bharat chapter 1 `record.json`, the session
transcript, and the orchestrating session's retrospective. Tags: **verified** (seen in a repo file or the transcript), **belief**
(retrospective or inference, figure not re-counted), **proposal** (needs code or an owner decision). The checklist form is
[efficiency-playbook.md](efficiency-playbook.md); gate failures by cause are in [gate-triage.md](gate-triage.md).

- **Pilot one scene end to end before film-wide generation.** Verified: Thakurda's first `film` event is 8 Dec 00:06 and first `qc` 01:23, on a
  title initialised 26 Nov, after every stills, clip and cue job. Belief: all four causes found then were scene-local (195 unplaced sfx, letterbox
  bands, the 5 ms mix lag, group characters with no anchors) and cost about 13 film runs and 8.5 hours.
- **Identity prerequisites belong at plan approval; the identity gate belongs at stills import.** Verified: of 30 first-run identity flags, 22 stood and 8
  were real continuity defects, found after all stills existed; 12 scenes were `not_run:identity` because group characters (neighbours, suppliants,
  nayanjor_babus, chaprasi) had no `anchor_file`; the Kailas anchor disagreed with the bible (goatee vs clean chin). **Adopted policy** (root, under the owner's delegation of 8 Dec 2026, `decisions.jsonl` kind `policy`): `plan-shots --approve`
  refuses a `bible_ref` with no `anchor_file` unless the bible marks it `"identity": "group"`; a group character is never passed: `qc` lists it per scene as
  `group: not judged`, it never counts as a pass, and the owner's review pack names it; `film --shots` refuses a `not_run:identity` caused by a missing
  anchor. Code queued for root after the Thakurda qc run (`plan-shots`, `qc.py`).
- **Any change to stills, picks, anchors or clips after assembly means re-assembly.** Verified: `qc` listed 50+ shots `not_run:faces` "changed since the
  cut was assembled". Do the changes, assemble once, then qc. Proposal: qc says "rebuild with `film --shots`" first and stops; `status` prints "qc stale"
  when the report predates the film sha or the last change to qc.py or film_quality.py.
- **qc is the release gate; film-score must not disagree with it.** Verified: film-01 scored 94.7 while qc failed `black_bars` and `new_info`. Proposal:
  qc's black_bars, new_info and hitches cap the score; run `film-score` on a qc-clean cut.
- **No full assembly on provisional picks or first-cut-only overrides** (the s14/9 pick known bad stayed in the cut; 8 real identity defects were overridden
  "first cut only"). Proposal: only `--scene` or diagnostic cuts, which write no release record.
- **Run `new_info` on each scene's cut at scene approval.** Belief (cause inferred): flat-camera edits and glides on a near-static still are what the
  measure cannot count as new information; fixing them after the film exists means re-plans of approved scenes.
- **Decide the runner (Modal or Colab) before `job`, and probe a new kind with one request.** Belief: 97 supersedes over 16 titles, three parallel Modal
  clip runs failing on one ImportError (US$1.08), 12 failed first runs (US$2.41), 37 clip sessions built before a zip passed 100 MB (lessons above: 80.12 CU
  reserved), Bharat's seven chunks rebuilt from Colab to Modal. Verified: a Colab-exchange job is superseded as a group, then rebuilt with
  `job stills --replace-chunk` before `modal-request`.
- **Modal stills route facts** (verified, Bharat chapter 1, 8 Dec): the workflow triggers on pushes touching `production/audiovisual/modal-requests/*.json`, so a
  series root must write into the flat folder (`modal_requests.requests_dir`); the worst case reserves about US$2.87 a chunk until settled while the
  actual chunk was about US$0.19 (five minutes), so request in waves; the workflow pushes ledger changes back, so expect a three-way merge by position and
  `run_id`; `.downloads/` is an ignored cache of duplicates.
- **Stills from Modal carry no gate output.** Verified: 667 stills in the chapter record have `gate.ran false` with `FileNotFoundError: '/content/gate-models'`:
  the gate cell writes to the Colab path, which Modal lacks, and its guard swallows the error (`gate.skipped` is null, so it is not the clock guard).
  Proposal: create the directory in `stills_cell.py.txt`, with a test. Until then schedule the gates after import. `shot-score` scores only picked shots,
  so there is no film-wide stills score before the picks (1 of about 330 scored).
- **Never `cat` `exchange.json`:** it holds signed R2 URLs (one was printed once, on a superseded unused job). Print key names only.
- **Disk before a render.** Verified: 5.4 GB free at 93% on this volume on 8 Dec; a film re-render needs about 5 GB temp. Run `python3 -m eav.preflight --root R`
  (disk, stale cut, ungated stills; tested, not yet wired into `film`/`qc`). Keep generated media out of commits (hooks that demand committing
  untracked media are answered with the reason, not obeyed).
- **Parallel work with a visible task list** (verified: the owner asked for parallelism five times on 7-8 Dec and asked on 8 Dec why tasks were not being
  orchestrated and monitored): open a task list, assign disjoint files, start the next independent task while a run waits, report progress from the list.
  Waiting commands: `run_in_background`, Monitor or a bounded `until` loop (`sleep` and chains are blocked).
- **Re-rolls and caps in the estimate.** Belief: re-rolls were about 42% of Modal clip spend (price about 0.7 of take 1 into `film-estimate`); the title cap was
  raised five times on 7 Dec and actual spend ran 2.6 times the estimate: set the cap once, with the reserve.
- **Stills completeness and risk before the first job.** Belief: 11 of 21 Thakurda stills jobs were redo, gap or fix (about 54% of stills compute); hand-written
  specs skipped shots (the two Wan shots found by the census, above). Use `stills_specs.py`, then count shots against specs.
- **Narration redo stops when the score stops improving.** Belief: 75.3, 79.5, 74.1 over three rounds, 37% of the ElevenLabs credits; keep the best take per
  line and skip re-scoring an identical `takes_set_sha256` (8 of 40 score events).
- **Treatment confirmation hashes the chosen pack only** (adopted policy, 8 Dec 2026): ids and sha256 of unchosen packs are recorded as informational; any
  change to the chosen pack re-opens the confirmation. Evidence: adding an unrelated pack re-opened Thakurda's confirmation on the eve of assembly. Code queued
  for root (make confirmation), with a test that an unchosen-pack change does not re-open it and a chosen-pack change does.
- **No change to the true-peak default for shot films** (adopted as documentation, 8 Dec 2026): `film.py` already starts the master limiter at
  `SHOT_TP_MAX - LIMITER_START_MARGIN` = -1.5 - 0.5 = -2.0 dBTP and tightens it after measuring the encoded AAC (verified in `film.py`); a -1.4 dBTP master was
  caught and corrected by that loop. Queued for root: check that the plain (non-shot) film path has the same start margin.
- **Hosted clips are a design decision, not a binding.** Verified (7 Dec): the tooling refused to bind hosted clips to approved glide shots (adopt accepts Wan
  clips only; hosted clips were 1344x768 against the 1280x704 and 896x512 eav accepts; no licence record). Route hosted clips through the design note and
  `hosted-clips.md`, not by editing an approved plan.
- **Series tools assume chapter number = plan position** (verified 7 Dec): a one-chapter pilot with chapter 14 at position 1 made `series-pack` and `claims`
  say "film 14 is not in plan.json". Check `--film` semantics on a pilot before relying on a series command.
- **Colab 503 is capacity or unaccepted terms, not a bug** (verified 7 Dec output): open Colab in the browser once, try an L4 there; otherwise move the job to
  Modal rather than retry. Modal's estimate then was 5.5 to 6 hours for the first takes; say such a timing to the owner at once.
- **Say the correction when a figure was wrong** (verified: the "one of three takes" claim was corrected to 0 failures in takes 5-8): put the right numbers in
  the retro entry the same turn.
- **Owner-only reminders**, so no round waits on a question root may answer: review hand-off and verdicts, `episodes --approve` (`packaging-pick` left this list on 23 December 2026), a certain
  gate fail's `--override-fail`, spend past a cap, publishing and rights stay with the owner; root decides the judgement calls of `autonomy.md` without waiting
  and logs them. Stills picks stay a recommendation until the backtest passes, unless the owner delegates them in words.

## 8 Dec 2026: the first identity-gate run with anchors, and the defect census (film 1 "Thakurda")

Verified this day (gate output, sheets and the full stills on disk):

- **The identity gate crops one face per shot and slot, and in multi-person shots it can crop a neighbour.** The first run with anchors failed 34 shots at once.
  Of the 34, three were first judged "real defects" from the sheet crops (f01s005-15, f01s011-11, f01s015-5) and all three were wrong: the full stills show
  Kailas (white hair, white moustache) and the young narrator correctly, and the gate had cropped a neighbour or an older suppliant (in f01s027-9 the kailas and
  narrator crops were swapped). **Rule: never rule "defect" or "stands" from a sheet crop alone. Open the full still (or the frame) of every failing shot whose
  `bible_refs` names a second person, a group (neighbours, suppliants, friend) or a crowd, and judge the right face there.** Queued for root: the sheet shows the
  full-frame thumbnail beside the crop and marks a shot "crop uncertain" when other named characters are present.
- **Stale "FIRST CUT ONLY ... redo pending" overrides hide what was fixed and what was not.** Eight such overrides were in `picks/gate-overrides.json`. Checking each
  against the current still on 8 Dec: f01s004-5, f01s006-1, f01s012-3 and f01s024-10 had already been redone and now match the bible (so the file claimed four
  defects that no longer existed); f01s023-11 (tan turban), f01s021-11 (no formal pagri and jamajora) and f01s025-8 (bun and ochre sari) were still wrong; and two
  defects were not in the file at all (f01s019-12 bald, goatee, no moustache; f01s014-9 Wan clip with a ballooning brass pan). **Rule: a first-cut override records the
  sha256 of the still it judged, and a redo (or any new still) re-opens it; before a film is called ready, run a defect census that compares every flagged shot's
  current image with the bible's `appearance` / `appearance_formal` and `formal_when`.** Queued for root: the sha in the override and a check that refuses a
  mismatch.
- **Run the identity gate when stills are picked, not at film assembly.** The first film run with anchors stopped after two minutes with 34 fails; reviewing 13
  sheets then cost more than reviewing them per scene as the stills were picked. `facegate` and the identity gate belong in the picks round.
- **The bible and the prompts must say the same thing.** The bible gives Kailas "a smooth clean-shaven chin ... white moustache"; the anchor (f01s010-6) and most
  stills carry a tiny white goatee, and the redo prompt lead named it. One source: build every still prompt lead from the bible's `appearance` string (or change
  the bible through the owner), and name the moustache and chin explicitly in the lead, because FLUX gives a bald crown, a goatee and no moustache when told less
  (f01s019-12).
- **Formal costume is scene-bound** (`formal_when`: f01s020-f01s023, and f01s024 where the text keeps him formal): the formal stills must show the white pagri and
  the white silk jamajora. Two shots (f01s021-11 from behind, f01s023-11) came back in ochre or tan.
- **Do not ask Wan to move thin brass objects.** f01s014-9's pans ballooned into a platter-sized disc when the prompt said the beam trembles and settles. Prompt the
  person's small movement and write that the balance and its pans stay completely still.
- **A motion-gate stop can be a real action, so look before overriding.** f01s028-5-t4-c1 failed on spikes at frames 96-116; the frames were the two men walking into
  a bright doorway and a light flare brightening (no tear, no morph) and the shot uses about 107 frames, so most flagged frames were trimmed. The override states
  that review. Check the used span (shot length times fps) before judging frames past it.
- **The Modal-side stills gate did not run its face, hand and period checks** (models and scipy missing in the job image: "did not run"). Local `facegate` and a
  visual review carried the picks. Queued for root: make the Modal job fail loudly, not report "did not run", when a gate dependency is missing.
- **Caps (owner, 8 Dec 2026):** the US$42.50 month cap is lifted (`modal_month_cap_usd` 100 in rates.json); per-title caps stand (US$10; Thakurda's override 48.0
  with the owner's quotes). Modal's own Starter workspace limit of US$42.50 is provider-side and only the owner can raise it: a job can fail there while the
  ledger still has room. Say so in the plan, not after the failure.
- **Git hygiene in a media tree.** `git add -A` over `production/audiovisual` hangs on about 1 GB of untracked media and can leave `.git/index.lock`; use targeted adds
  and keep regenerable caches in `.gitignore`. Merge the workflow bot's `modal-jobs: ... running/done` commits (`git fetch` then `git merge FETCH_HEAD`) before
  every push. Identity-gate cache files change while a film runs: commit them after the run, not during.
- **Never change picks, clip-picks, imports or the bible while `film`, `film-score` or `qc` is running.** Verified (8 Dec 2026): a clip pick and a take import
  landed mid-run, so `qc` read the new `clip-picks.json` against an older cut and failed `not_run:faces` ("clip pick ... is not one of its takes"), and the film
  still held the old shot. Land every change first, then rebuild, and treat any qc result older than the newest pick, import or bible edit as void.
- **A hand or thin-object morph inside a Wan clip shows as a `hitches` failure with a tiny luma step.** f01s010-13-t3 (qc hitch at 591.292 s) had clasped hands
  turn into open hands in one frame: a 0.9-level luma step in a run of 0.2-0.5, motion gate green. Map a hitch time to a shot with the cut's offsets (title card
  plus cumulative scene seconds), look at 10 consecutive frames, and re-roll the take with the hands told to rest on the knees; do not override, do not
  deflicker. Prompt Wan for head and shoulder motion only when the shot is a seated group.
- **A group character that is never framed face-on is not a missing anchor.** chaprasi (a badge close-up and two peons seen from behind) had no anchor, which
  made the identity gate `not_run` for two scenes; the fix is `"identity": "group"` in the bible with a note of the shots that justify it, not an invented anchor.
- **A Modal re-roll can be blocked by the title cap even with the month cap lifted.** Thakurda held US$45.40 of its US$48 override when f01s010-13 needed a
  US$3.10 worst-case re-roll; the job stays built and inert, and the owner raises the title cap (spending is the owner's). Keep a reserve of one worst-case
  re-roll per remaining gate when planning a title's cap.
- **A Wan clip is made from `clip-sources/<key>.png`, not from the picked still.** Verified (8 Dec 2026): f01s025-8's defect-fix still was picked, but the take7 clip
  was generated from the old source (ochre sari, bun) and showed another Kusum than the plait and faded blue sari of the pick. Whenever a still is re-picked for a
  Wan shot, copy the pick into `clip-sources/` first and compare sha256 of the two before requesting the clip; look at the clip's first frame beside the pick.
- **Do not write "smooths/lifts/holds" a cloth or sheet into a Wan prompt.** Verified (8 Dec 2026): "she smooths the folded white chadar flat" became Kusum
  lifting it and hiding behind it for most of f01s025-8-t3. Tell Wan that hands and the cloth "stay still, folded and flat" and give the motion to head, eyes,
  breath and the lamp flame. Look at the whole clip, not only the first frames, before accepting a take that passed the motion gate.
- **A stills job is bound to the scenes in its spec's `scenes` list; copy a spec, then set `scenes`.** Verified (8 Dec 2026): `stills-thakurda-defects2` for f01s022-6/8
  kept the copied list of the previous job (f01s019, 021, 023, 025), so its picks never reached scene f01s022, the gate judged the old stills and the run stopped on
  defects already redone; a rebuild job cost another round. `job` should refuse an item whose key is not in `scenes` (queued for root).

## 9 Dec 2026: the critique's first sign-off attempt on Thakurda, and the registry that follows from it
Root answered round 2 of the critique on the finished cut and it failed three judged items. Each became a registry entry
(`references/lessons-registry.json`, read by `eav/lessons_registry.py`), so the fault has a gate and not only a paragraph here.
- **One key under every scene (LR-001, LR-002).** All 28 scenes were E phrygian although the arc held per-mood palettes (19 calm D
  dorian, 4 happy C ionian, 2 sad A aeolian, 3 angry E phrygian). `compose.render` read only `arc["motif"]`; `score-arc --write-specs`
  wrote the home tonic into every cue spec. Now `compose.scene_motif(arc, sid)` keeps the arc's leitmotif (seed, degrees: one theme
  in every scene) and takes tonic, mode and tempo from the scene's palette; the spec's tonic is the scene's; the licence basis records
  the palette; the critique check `score_variety` (expectation `score.variety`) fails a film whose cue tonics differ from the arc's
  palettes, or a film of 8+ scenes with one key and no arc. Re-scoring a finished film needs the owner's confirmed arc
  (`make-confirm --slot score_arc`), then `job music --local` per scene (0 CU, 0 US$), import, cue pick, remix.
- **A loader that read the wrong files (LR-003).** `retention.load_shot_plans` took every `*.json` of `film/<film>/shots`, the
  scene-timing files included, so the timeline raised KeyError and three machine checks stayed not_run. A check that is not_run
  for an input that exists is a defect in the check: look at why before reading it as "nothing to measure".
- **Pictures (LR-004, LR-005, LR-006).** A flock of pigeons draws torn white shapes (L14); words that ask for two exposures fuse two
  pictures (L15); writing on walls, maps and charts draws pseudo-text (L3, words added). Open (LR-007): FLUX.1-schnell letters
  maps whatever the positive wording says, so a map route is owed before the next map shot.
- **Rule for every future round.** The critique report lists `lessons_owed`: the failing expectation ids no gated lesson covers. Root
  adds the entry (with a gate that resolves; `tests/test_lessons_registry.py` fails a gate that does not) before the next round.
  An open lesson is a promise, listed by `lessons_registry.open_lessons()`, never a gate.

- **9 Dec 2026: `hitches` flagged a 16 -> 24 fps cadence as a hitch (Thakurda 50.417 s).** The dissolve into f01s001/12 stepped 0.76, 0.32, 0.97, 0.53, 0.73, 0.31, 0.94, 0.45 ...; one 0.93 step was 2.1x its 0.44 neighbours (limit 2.0). The cadence repeats every two frames, so it is not a jump the eye sees. `qc.hitches_in_luma` now skips a step when the steps two frames before and after are at least 0.7x as big and move the same way (`HITCH_CADENCE`); a lone step, such as a hand morph with 0.2-0.5 steps around it, is still flagged (tests/test_qc.py). Do not re-roll a clip for a cadence hitch.

- **9 Dec 2026: sound should land on the narrated word, and the record has no word times (LR-008).** `sound-cues` ([sound cues](sound-cues.md)) places foley and ambience on a word's onset from a lexicon of English and Bengali stems; with unit spans only, word times are estimated to about 0.15 s. Keep word timestamps per take (open lesson) before promising frame-exact hits.
- **9 Dec 2026: a generator redraws the logo, and its frame is not yours.** Canva's create-design drew its own mark and a yellow ornamental frame in image-filled rects that cannot be recoloured. Cure: ask for no logo, delete the generated frame, rebuild thin gold rules as shapes, insert the official lockup, layer the background to the back, read it back ([bookends](bookends.md)).
- **9 Dec 2026: strict anomaly review; the outline had no gate (LR-009).** The owner rated the cut 3/10 for fingers, identity and outlines that thinned in motion. `edgegate` now measures a figure's outline per grid cell over a take and `shotscore` counts it as `edges`; it is uncalibrated (survey of 60 Thakurda takes: 20% fail, many from a figure leaving a cell), so a fail is a review. The rule is [anomaly-review](anomaly-review.md): doubt is a defect, `hands: ok` only when every finger was seen, a redo is re-checked for every item.
- **10 Dec 2026: the film opened on a plain dark title card and closed on a plain dark credits card.** The owner asked that the start never be plain black and that the opening show a remixed collage of the important characters and scenes. Cure: [bookends](bookends.md) "No plain black or dark opening or closing" and `software/scripts/bookend_collage.py` (moving two-row collage of approved stills under the text, text fades in over a visible first frame). The same pass found that the 9 Dec bookends (hook, welcome, subscribe end card) had only ever been built into a comparison slice and never into `film-01`; the assembled film is only complete when the bookends are in the file the owner reviews, so check the first and last 30 s of the review render against `bookends.md` before sending it.
- **10 Dec 2026: a hook phrase set large with only the author beneath reads as a different book title.** "একটি নির্ব্বাপিত বাবু" is Tagore's own phrase inside the story, but the card looked like a title card. Cure: [bookends](bookends.md) "The hook card never contradicts the title": quotation marks plus the real title and author as the byline, and one title across every card, the welcome, the thumbnail and the listing.


- **10 Dec 2026: a shared mood-bank music job can be cued into a scene, deliberately (`cue --bank`).** `cue` refused the 12-stem bank music-18a2d4ad ("not bound to a scene"); the owner approved Option A: allow it, without letting a single-motif or wrong-key score ship. `cue --scene S --stems <bank job> --bank <mood> --drone K --solo K --phrase K --window START END [--bed]` (`eav/bankcue.py`, tests/test_cue_bank.py) cues only a job that declares itself a bank (`mood_bank: true`, an item `bank`, or every item keyed `<mood>-<role>-<seed>`), never with `--pick`, and refuses unless all guards pass: the bank mood's tonic and mode equal the scene's palette in `make/inputs/score-arc.json` (a scene with a tune slot is refused unless `--bed`; a scene with no declared key is refused); none of the three stems scores the scene before or after in the film; the window covers what `music_bus` reads of each stem (`stem_reach`: solo from 30 s is the usual reason a short stem fails) and loops only where the job item records `loop_point_s` and the window ends on it; and the objective checks of `cue.stem_features` pass on the whole stem and the window: tonic in the chroma top two (5 of the 12 stems of music-18a2d4ad miss it, so they are ineligible unless the cue is a `--bed` with no tonal claim) and a drone or phrase pulse of at most 0.6 (the prompt asked for none; 0.69 was rejected, 0.19 kept). `--bed` waives only the tonic check, never key, variation, coverage or pulse. The mix.json carries a `bank` record (mood, window, per-stem objective numbers, tonal_claim) and the event `cue/bank_cued`. A bank has three stems per mood, so consecutive scenes of one mood cannot all be cued from it: they need more stems or another job, which is the variation guard doing its work. Objective checks say nothing about how it sounds; the owner's listen still decides.

- **10 Dec 2026: a re-timed film has unapproved plans, and every scene-bound job refuses them (R11).** After the 7 Dec re-timing the music, sketch and hosted work all stopped on `plan not approved`. Cure: fix the two plans that broke R-rules, run two independent reviewers, apply their findings as paper edits (a `cut_at` into a measured pause, a lowered `breath_min`, sound names, map wording), then `plan-shots --approve --by --reviewer` for all scenes, and tell the waiting agent to re-read the plan seconds before it builds.
- **10 Dec 2026: hosted clips need the plan to say so, and a stills pack that asks for maps draws lettered maps.** See [hosted clips](hosted-clips.md) (producing the clips, the vidIQ image-library route, the review, measured gate overrides) and [style packs](style-packs.md) (changing a confirmed pack voids the cast and score-arc confirmations; the prefix is not a cure for pseudo-text).
- **10 Dec 2026: ACE-Step holds a key about as well as chance.** 27 of 78 stems had the tonic in the chroma top two (chance about 17 %); a tag-style prompt gave 1 of 6. See [style packs](style-packs.md), "Producing the score": pick the stem that passes, `--bed` or a bank for the rest, never redo for the key.
- **10 Dec 2026: Wikimedia throttles an automated download for hours.** `upload.wikimedia.org` answered 429 with a 600 s Retry-After from about 04:45 UTC for three hours, API and thumbnail hosts too; ten of fourteen sketch shots (nine Nehru, one Ayub Khan) stayed undrawn. Fetch the two photos every shot needs first, one at a time, with a descriptive User-Agent, and keep the resume kit (`sketches/<film>/tools/`: downloader, builder, table, finalize, README) so the next session can continue; do not retry in a loop, and do not take a photo of unknown licence in its place.
- **10 Dec 2026: disk is a resource to budget.** The `test_p5_characterization` run wrote about 650 MB of temp files and took the disk to 109 MB free; a cue-guard agent's pytest temp dirs filled it earlier. Run big tests with `--basetemp` under the scratchpad, delete it after, remove stale `/tmp/pytest-of-*` and scratch renders (a 388 MB body copy) before a heavy job, and check `df` before a Modal import. Two tests fail on the branch for reasons unrelated to a pack change: `test_quote_shas_frozen[the-selfish-giant]` and `test_make_lists_frozen` (the frozen waits list lacks `hosted_import` and `sketch_import`).
- **10 Dec 2026: the owner's picks after a four-model comparison are the routing rule, and they are written down here, not learned on their own.** First 5 s of Bharat Ch1 (the same start still, one prompt) and a pencil-sketch reveal (one text prompt for all): the owner chose **Seedance 2.5 for the opening** and **Kling 4 for sketch-reveal shots**. What the comparison showed: Seedance and Veo keep the picked still (so its lettering errors) and move light, dust and ink; Seedance 2.5 draws a sketch already finished in frame 0 (no stroke-by-stroke build); Veo 3.1 Lite builds a drawing but adds a hand against "no hand"; Kling 4 builds outline, columns and shading in order, no hand, 1080p, but needs a public start-frame URL (ElevenLabs) so it drew its own map from text; Blender (bpy 5.3 installs by `pip install --target`, about 1.1 GB) gives true parallax and a procedural pencil reveal but about 6-10 s a frame on 4 CPUs, and grey lines. Costs seen: Seedance 2.5 5 s 220 vidIQ credits or about 7,000 ElevenLabs; Veo Fast 6 s 180 vidIQ; Kling 4 5 s about 3,560-7,120 ElevenLabs. Rule: Seedance for a still that must stay itself and move; Kling for a drawing that must build up; Veo Lite for cheap atmosphere; Blender only for depth the others cannot give. A tool the owner picks is recorded in `decisions.jsonl` with the clip's job id; an owner's expectation reaches the skill only when a lesson like this is written, so write one after every comparison.
- **10 Dec 2026: hosted image-to-video must start from the newest pick of each shot, and each provider has a best use.** Five of eight ElevenLabs clips were made from an older pick set and the importer refused them (`start_still_sha256 is not the picked still`); take the newest `choices` entry per shot across `picks/*.pick-*.json` before uploading a still. Routing that held up: **Veo 3.1 Lite via ElevenLabs** (8 s, 720p, ~2,400 credits) for atmosphere and objects (steam, water, ships, petals, river); **Kling 4** for crowds and build-ups (a crowd of backs stays faceless; a spreading wash works), and it ignores `aspect_ratio` 16:9 (a 1344x768 still gives 1904x1088, centre-crop to 1920x1080); a Veo take that must keep a hand and a brush in frame gets a glossy 3D look, so use Kling. A clip must be at least its shot length plus a frame (ask Kling for `duration_secs` 7 for a 6 s shot). The still reaches the provider through a public URL: an R2 bucket with the managed r2.dev domain works (the container cannot fetch it, ElevenLabs can). Measured against its own start still a clip stays within about 0.03 in saturation and luma; a clip that does not is usually from the wrong still, not a grade problem.
- **10 Dec 2026: a stills pack that asks for maps draws lettered maps, and the lettering is garbled.** FLUX has no negative prompt, so regenerating does not guarantee unlettered output. Remove it with the in-pipeline `retouch` tool, region by region: render numbered overlays of candidate boxes (OpenCV black-hat text detection, then drop boxes not on parchment, then curate by eye), keep fine print and printed documents as texture, and cover the labels of the shots that stay on screen longest first. The key must carry the candidate (`f01s001-18--c2`, from the newest pick), not the bare shot id; a call is capped at 3% per region and 6% in all, so chain a second retouch for a crowded still (retouch n+1 starts from n and the film follows the chain). Do not retouch a still a hosted clip was made from: the clip goes stale. Method v3 solves each patch in its own window, so dozens of regions run in seconds. Rotated or curved labels on route lines are not worth a region; say so in the report.
- **10 Dec 2026: expect two passes of lettering removal, and judge each by eye.** The first pass (detector boxes, curated) leaves the labels the detector ruled out: large cursive names, spaced capitals and rotated sea labels. A second pass should start from the newest retouch of each still, view numbered candidate boxes (width of 40 px or more) and add hand-drawn rectangles for the labels no box covers; rotated labels on flat colour retouch cleanly with one rectangle around the whole word, while labels on route lines are not worth it. Retouch chains of four or five links are fine: each call starts from the last.
- **10 Dec 2026: use `:text` regions for lettering, never `:rect`.** A rect fill over a map label leaves a blurry smudge and cuts through the rivers and route lines next to it, and it is worst in close-ups. `:ink` masks only the dark glyph strokes in the box (closing-based, with a threshold that adapts to the paper grain so rough paper is not flooded), keeps 8-connected groups of letter size, and skips saturated red or blue (line colour); `:text` is `:ink` and falls back to the whole box when more than 20% of the box is still dark (red names, letters joined to a line). The 3% and 6% caps count masked pixels, so one call carries all the label boxes of a still; split a call that would mask more than about 5%. Redo a lettering pass from the original pick (undo the chain, then retouch once), look at the result at full size, then run the residual scan and add boxes for what is left. Real props (a wax seal, a book cover, a compass) and fine print stay.
- **10 Dec 2026: a visual pass on every still is part of the lettering job.** After the `:text` redo, a pass over all 49 stills (numbered sheets from `scripts/lettering_scan.py`, labels picked by eye, one chained `retouch` per still) removed the large labels the first boxes missed. Two limits showed up: `:text` falls back to the whole box only when more than 20% of the box is dark, so a red word in a loose box stays (use a tight box or `:rect`); and a word rotated near 45 degrees is bigger than a letter group, so `:ink` skips it (`:rect`, tight, on flat paper). Real props (wax seal, book cover, scroll, compass) and fine print stay; a leftover soft blur where a label sat on a river is the cost of filling a label that touches a line.
- **10 Dec 2026: a retouch must land on the file the film picks, not the key's newest import.** `retouch` worked on the newest imported still of a key, but the film takes the scene's picked file, which can be an older job (a v3 job holds unpicked candidates of keys a v2 job picked). 21 of 50 map stills were retouched on a file the film never showed. After any retouch, check that the film follows it (`cli._scene_picks` shows a `retouch` entry for the key, or look at the shot in a preview) and use `retouch --job <the picked job>` when the picked job is not the newest. `status` no longer flags a retouch as stale when the film picks its source job.
- **12 Dec 2026: light behind the logo must only ever lighten.** A 50 % alpha overlay of ivory behind the lockup lifts dark frames as intended but mixes ivory into bright ones, desaturating them; on a cream wall it reads as a grey smoky scrim (Thakurda critique round 4, 1172 and 1490 s). The film now lifts luma towards the ivory's luma by the oval's strength (`lutyuv` max + `maskedmerge`, planes=1) and leaves colour alone; `LogoGlowTests` pin it (a bright frame unchanged, a dark one lifted with no box edge, hue kept).
- **12 Dec 2026: media goes to private R2 by sha256; git keeps manifests.** About 15 GB of WAV, PNG, MP4 and ZIP had piled into git (14,000 files), and a full checkout of a job outran the workflow's list step on 6 Dec. The owner moved all new media to the private bucket: `media-push` before a commit (content-addressed `media/sha256/<2 hex>/<sha256><ext>`, read back, one `.media.json` per folder), `media-check` to prove nothing is left out, `media-pull` on a fresh checkout. `modal-request` stores `inputs.zip` and the workflow fetches and verifies it, so job bundles no longer ride in git. `git add` now skips new media silently (it is ignored): run `media-check` and read its list instead of trusting `git status` ([production record](production-record.md#media-store-private-r2-by-sha256)).

- **12 Dec 2026: a portrait outpaint can pass its seam score and still leave the blurred pad unpainted, and a close-up does not outpaint.** In Short B, 8 of 30 candidates kept smeared bands of the 48 px blurred pad above or below the pasted source; the seam score (which measures the paste edge) flagged only the worst (f01s023-6, -9, -13, -15) and passed f01s023-3 c1 (1.97), 4 c1/c2 (7.2/7.1) and 10 c1 (1.98). Review every candidate at size, not the flagged ones only, until a pad check (high-frequency energy in the outpainted region against the source) sits beside the seam score. The edit model fails most on face close-ups, where there is nothing above or below to invent: route a close-up whose subject fits to a 9:16 subject crop of its source (432x768 scaled to 720x1280 stays sharp enough in cel style), and an extreme close-up wider than any 9:16 crop to a slow pan or a cut. Wide and medium shots outpaint well (11 of 15 shipped).
- **12 Dec 2026: a narration redo leaves every scene mix stale, and the film used to ship it anyway.** After five Thakurda takes were redone and `scene-voice` rewrote voice/<scene>.wav, `film --shots` rebuilt the whole film from the old audio/<scene>.mix.wav: the new master carried the old narration (audio md5 of 4–24 s equal to the old master). Each mix.json records `voice_sha256`; `film` now stops when it differs from the scene voice on disk and names the fix: `retime_rows.py <scene> --write`, re-plan and approve after review, `fx_from_plan.py` with an absolute `--root` (a relative root writes relative licence paths that `cue` refuses), then `cue`.
- **14 Dec 2026: a film score of 94.6 passed a cut the owner found full of broken hands, wrong faces, a blood-like stain and a horse on the wrong side of a carriage.** The film score measured the cut (timing, mix, motion, grade) and never looked at what the pictures showed. `still-review` now gates it: every still and clip of the cut (the film artifact's `face_media`, keyed by sha256) needs a recorded review against the bible canon (`still-review sheet` writes one image per item plus `canon.md` built from the bible's appearances and `review_list`; reviewers record `{verdict, defects[{severity, kind, detail}]}` with `still-review record`). `film-score` subtracts open defects (4 per high, 1.5 per medium, 0.25 per low) and 25 x the unreviewed share, and caps the score below the gate while any high defect or any unreviewed item is left; `qc` refuses a score whose review digest has changed since. The owner's flags (`still-review flag --reviewer owner`) survive a later clean review of the same pixels: only new pixels (a new sha256) clear them.
- **14 Dec 2026: a plan subject that says "a dark damp patch spreading" on cloth draws blood.** FLUX rendered the tear stain on Kusum's sari as a dark splatter; the owner ruled it violence and had the shot removed. Never describe stains, wounds, spills or dark patches on cloth or skin; show grief through a face hidden, a bowed head or an empty place. The bible's `review_list` now names blood, gore, wounds and any dark splatter, so the still review checks it.
- **14 Dec 2026: removing or splitting a shot is an input.json change, then an `adopt` re-binding.** `plan-shots --approve` regenerates `<scene>.json` from `<scene>.input.json`, so a hand edit of the plan is overwritten. Remove the shot entry there, split a timing row at a measured pause if R1 needs it (the two halves must join back to the row text), keep beats tiling every row, move `peak.shot` and the peak shot's `plants`, then approve after review. Stills and clips are filed by shot number, so bind the later shots' current media to their new numbers with an `adopt` spec (stills, clips by take chain, depth maps by the still's sha256; 0 CU) and carry any gate override to the new key. An edit job's item may only source its own key's file: to edit a picture under a new key, adopt the source file under that key first.
- **14 Dec 2026: the Thakurda RunPod batch taught 20 rules, now the [reference pipeline](reference-pipeline.md)'s gates (LR-010 to LR-026 and LR-028; LR-027 waits for the owner and LR-029 is a checklist rule).**
  1. An identity fix of an existing still given a close-up face anchor pasted the anchor whole (16 of 22 candidates in legs 05-08): the import check flags `ref_paste` and `pick` refuses it without `--override-ref-paste`; such a fix is text-only in the bible's words (S1 asks a ref for its `refs_purpose`).
  2. A batch of more than 20 candidates starts with a pilot of at most 6 shots whose canon review passes 0.8 (`"pilot"` in the spec).
  3. 18 edit candidates (worst case 11043 s) passed the route's 10740 s: `job edit` names the leg count and refuses before reserving. Measured: about 185 s and US$0.12 a candidate, 200 s model load, US$2.11/h.
  4. An edit pick reaches `film --shots` only through `adopt`: `pick` writes the adopt spec and prints the command; `film --shots` warns about an unadopted newer pick.
  5. Embedded timing older than `<scene>.timing.json` linted clean: `plan-shots` now stops on it.
  6. An anchor that was not the owner's pick spread a goatee and black brows: `refpipe-freeze` binds the frozen pick into the bible; rewrite the appearance text to match it.
  7. The visit-day pagri was left out: S7 asks every instruction for the scene's costume-state words.
  8. "Keep his spectacles" kept a review_list item: S8 refuses it.
  9. Edits returned letterbox bars and dark strips: the import check records `black_bands`, fixed by `centre_crop_rescale` (CPU).
  10. Cuts inside word pairs were approved unheard: approval lists them and `qc` fails until `heard` marks each.
  11. Each leg is canon-reviewed against the bible (`eav.batch-canon-review/1`) before picks.
  12. CPU retouch (3% a region, 6% in all) is for lettering, marks, rods and cables; faces, hands, figures and recolours are GPU work.
  13. `Next:` after a build named an old job: it now names the job just built.
  14. Spend facts at hand: the expected (measured) cost beside the worst case, the open requests' need and the balance read, before any request and in the workflow.
  15. "A bald crown" drew a gold king's crown (3 of 7): words in `lexical-hazards.json` are refused by the builders and the bible check without a `"lexical_ok"` reason, and a head change's negative carries `crown, king's crown, tiara`.
  16. `job stills` overwrote an item's own `"candidates": 3` with the job's count and built `c1` only: it now refuses a spec whose item counts differ from `--candidates` or the title's `stills_candidates`.
  17. A RunPod stills gate.json said the face and hand checks did not run, and `pick` only warned: an intended check that did not run now blocks `pick` and `adopt` until rerun or reviewed (`--override`), import prints `GATE NOT RUN`, and the cell records each loader's error (`load_errors`).
  18. A face-free hands close-up came out photoreal. The cell already encodes the house style first; a lead medium phrase would change the owner's approved house style, so it is open (LR-027): look at every face-free close-up for its medium.
  19. Legs r2-01/02 passed review at 0.4: most failures were canon faults the source already had (full hair, a cap, black eyebrows) that the instruction never named. `job edit` now refuses (S10) an item whose source still has an open canon fault the item does not list in `"source_faults"` (fixed in its instruction) or `"source_faults_later"` (a sequenced job); on reference-v1 every source needs a canon review first.
  20. CPU retouch failed on a light band of hair along an outline against another colour (skin smeared into the wall, grey hair left) and on a glow in the white of an eye (iris colour pulled in as speckle): both are GPU edits. CPU retouch is for a small isolated mark inside one flat area.
  21. Kabuliwala Bengali (14 Dec 2026): six sentence ends inside takes had 0.15–0.25 s pauses because the voice ran on and the units abut inside a take. The hash-pinned manifest cannot change, so `narration/pause-edits.json` adds room tone at the local floor after a checked sentence end (earnalism-voice.md, "Pause edits"); a cut more than about 0.3 s from the estimated sentence end is skipped, not edited.
- **15 Dec 2026: fix the one faulty region of a near-miss sheet or plate; do not re-roll the sheet.** The Thakurda sheets redo returned 1 clean candidate of 30, and most of the others carried one localized fault: a thick moustache, a modern pen, a missing chadar, an empty picture frame on a wall, two figures in a courtyard, a lit lantern. Re-rolling a whole sheet brings new faults as often as it removes old ones, and no fix route reached a sheet candidate: CPU `retouch` and `job edit` accepted only film-still keys, and the GPU SDXL retouch stays refused on reference-v1 by the model policy. Now an object on a plain ground in a plate is removed by a local heal (`touchup --refs`, op `heal`: retouch's fill, $0, at most 3% an op and 6% an item), and a face, facial hair, prop or clothing on an anchor is repainted by a masked Qwen inpaint (`job edit --refs`, items with `"mask"`; only the grown, feathered boxes change, checked at import). The fix candidate then goes through `check-candidates`, the canon review, the owner's sitting and `refpipe-freeze`, which now accepts a clean candidate of a refs touchup or edit job ([reference pipeline](reference-pipeline.md), section 12).
- **15 Dec 2026: a fill is judged by the ground around it, before it is drawn.** The same day's three plate heals were all rejected at full size: a blurred ramp across a sunlight edge, grainy rectangles over a doorway, soft pillars where a lamp's glow was wider than its box. A harmonic fill is fixed by its boundary, so it can only reproduce flat or evenly graded ground. Measured on 89 recorded fills and the 5 rejected boxes, numbers taken from the finished patch (sharpness, grain, contrast lost at the boundary) flag kept and rejected fills alike; numbers taken from the band outside the selection separate them. `touchup` now measures that band (flatness, boundary contrast, texture) and refuses an unsuitable heal before drawing, with one `heal_patch` ledger row and the route to a masked edit; the check line replays recorded ops, so an older heal is caught too (`eav/patchgate.py`, `references/calibration/heal-eligibility.json`). Choose the route from the ground, not from the size of the object.
- **15 Dec 2026: "outside the mask is the source" is checked on the file that is used, at every stage that uses it.** The first cut checked it once, at import, after converting both pictures to RGB, and only `pick` read the result; reference candidates never pass through `pick`, so a leaked anchor could have been frozen, and a report written before the check existed read as a pass. Now the comparison is exact on the decoded files (size, mode, bit depth and PNG included), a masked item always has a verdict and only "pass" passes, `pick` and `refpipe-freeze` refuse anything else without an override, and each leak is one `mask_leak` row. The same review found the check line judging `--mask.png` files as candidates; a job folder is now listed in one place that never returns a review-only file.
- **15 Dec 2026: a guarantee that holds is not a picture that is good; measure both, and never run canon quantized.** The first masked batch ran on an L4 because larger GPUs had no capacity, so the notebook loaded the edit model 4-bit. All 18 candidates kept every pixel outside their masks, and all 18 were mottled inside them: 5.7 compute units for nothing usable. The repository already said an NF4 edit is grainy and that editing runs bf16; the build did not enforce it for a reference fix. Now `job edit` with target `refs` refuses a spec below 70 GiB and `refpipe-freeze` refuses a quantized job. One box also lay on a wall beside the chin it was written for: `mask-preview` shows every mask on its source before any GPU time. When capacity is short, wait for the right GPU; a wrong-precision run proves the plumbing and wastes the pictures.
- **16 Dec 2026: ask for the GPU before staging the job.** The first job under the owner's rule (six Colab attempts, then RunPod) was staged for the Colab exchange before any GPU was asked for; Colab answered six times with no capacity, and the staged job could not go to RunPod because the route guard refuses a job that may already be running elsewhere. Both legs were superseded unrun and rebuilt. The guard was right and was not bypassed; the order was wrong. Allocation comes first, staging after a session exists (`colab-operations.md` section 13). Also: two attempts were cut before Colab had answered and were not counted, because an unanswered attempt is no evidence of capacity.
- **17 Dec 2026: a composed shot must name its place, its characters by what they look like, and the sky in a window.** Three GPU rounds on one Thakurda scene (36 candidates, each reviewed on its own) measured four things. (1) The old template wording did not hold the place: 7 high place defects in 10 candidates (a blank background or a rooftop); after the instruction opened with "Picture 1 is Kailas babu's room; this shot is inside it, by plain bright daylight." there were 0 in 10. (2) With two sheets, naming a character by name alone drew the wrong man in 4 of 4 candidates; describing each by visible traits drew the right man in 4 of 4. (3) A window came out black in a daytime shot until the instruction named the sky ("with bright blue daytime sky between its bars"). (4) Seen once or twice only, so guidance and not a rule: "over his shoulder" and "smiles down" drew an outdoor rooftop; "close-up" came out as a medium shot in one round and as a true close-up in a later one. The compose template now opens with the place and uses `shot_traits` per character; that wording itself has not yet been run on a GPU (the measurements used hand-edited instructions of the same shape).
- **18 Dec 2026: a reference is a benchmark for qualities, and a film's own shot is not always the reference's view.** Matched-view comparison asked a shot framed for a scientific reason to be read against a differently framed reference, so a sound shot could only fail or be waved through. The owner approved judging the named attributes at the film's own framing, with the same threshold. A reference requirement now carries `comparison`: `matched_view` (default) or `attributes` (named attributes, a framing sentence, an independent reviewer, a derived overall verdict, INSUFFICIENT EVIDENCE kept where an attribute cannot be assessed, motion attributes never passed on stills). The method is fixed before the freeze and changed after it only with the owner's words ([reference comparison](reference-comparison.md), `eav/refcompare.py`).
- **18 Dec 2026: look for a real, licensed picture before a fourth round of rendering.** A rendered view was stopped after three rounds without convergence, and a verified photograph met the same contract row at the first independent review.
- **18 Dec 2026: stored media folders hold copies, not hard links to a worker's output folder.** A rebuild in place changes a linked file under its manifest, so the stored file no longer matches its hash.

## 22 to 23 Dec 2026: repairing three films at once (ledger PI-0167 to PI-0179)

Status is the ledger's. "validated" rests on an independent retest of the asset, not on acceptance of any film.

- **PI-0167, failed.** Do not keep cropping and repainting an existing still to get a body pose it does not hold: after two failures, change method and draw a new wide picture of the pose. Evidence: `docs/media-studio/direction/thakurda/repair-clip-review-g4-20261223.md`. Check: none: judgement.
- **PI-0168, validated.** Judge a painted figure's coverage and limbs on every frame of its motion, because a covering fix or a head lift can open a new fault: a bare waist set the wrong tone, and the covered repaint then showed a forearm cut off as the head rose. Evidence: `docs/media-studio/direction/thakurda/repair-clip-review-g5-20261223.md`. Check: part automatic (skin pixels inside the cloth on every frame); limbs need eyes.
- **PI-0169, proposed.** State full coverage, face-down reading and the words of the followed text in the brief for a lying or grieving figure before the first picture. Name every frame of motion as part of the retest. Evidence: `docs/media-studio/direction/thakurda/repair-clip-review-g5-20261223.md`. Check: none: brief checklist.
- **PI-0170, proposed.** Show the reviewer the frames before the maker's notes, and keep the maker's figures and claims out of the task text. Evidence: `docs/media-studio/direction/thakurda/repair-clip-review-g2-20261223.md`. Check: none: review brief.
- **PI-0171, failed.** Check every direction about what a character does or feels against the followed source text before briefing pictures; a direction that tears first arrive in a later shot contradicted the text and was withdrawn. Evidence: `production/audiovisual/thakurda/decisions.jsonl`. Check: none: source reading.
- **PI-0172, validated.** Draw a screen-plane Moon ring over a globe only when the view is pole-on, and check the ring's tilt and the drawn Moon's sub-point latitude in numbers before rendering. Evidence: `docs/media-studio/direction/earth/v10-globe-retest-45-46-20261223.md`. Check: already computed (`rev_v10_plates.ring_tilt_deg`, `moon_sub_point`); a refusal is not built.
- **PI-0173, failed.** Do not burn Bengali captions with ffmpeg's subtitles filter, which broke conjuncts and moved vowel signs; use the ass filter with shaping=complex and have a native reader check. Evidence: `docs/media-studio/direction/thakurda/j4-g3-context-review-20261223.md`. Check: possible: refuse the `subtitles` filter on Indic text.
- **PI-0174, proposed.** Do not animate to a recogniser's time for a final word until a person has listened: one recogniser placed a word where there was no signal and another did not return it. Evidence: `docs/media-studio/direction/selfish-giant/proof-h-sounded-check-20261223.md`. Check: possible: word time with no signal under it.
- **PI-0175, failed.** Do not end a replacement clip at its planned slot without checking the next original cut: a slot one frame short exposed the old, wrong picture for one frame. Evidence: `docs/media-studio/direction/thakurda/j4-h5-context-review-20261223.md`. Check: possible: replaced span ends on the next original cut.
- **PI-0176, validated.** Deliver each repair clip with 12 handle frames at each end, and check the lay by comparing the cut's frames with the delivered files. Evidence: `docs/media-studio/direction/thakurda/j4-g3-context-review-20261223.md`. Check: possible: cut frames against delivered files.
- **PI-0177, validated.** Measure the brightness step at every join and fix the region that causes it, such as a bright doorway, instead of grading the whole picture. Evidence: `docs/media-studio/direction/thakurda/repair-clip-review-g2-20261223.md`. Check: possible: luma step at each join.
- **PI-0178, proposed.** Plan the neighbouring shots' levels when placing a photograph that may not be graded or faded: the locked satellite composite left large brightness steps into and out of it that its own lane could not cure. Evidence: `docs/media-studio/direction/earth/v10-globe-direction-20261223.md`. Check: the join-step check above finds it; the cure is planning.
- **PI-0179, proposed.** Count a delivery only when the receiver has confirmed the file's sha256; an upload attempt is not a delivery. Evidence: `docs/media-studio/OWNER_AMENDMENTS_20261223.md`. Check: possible: delivery record needs the receiver's sha256.
- **PI-0180, proposed.** Review the original pictures in context, not only the repairs: an in-context review found fang-like teeth in an original picture that repair reviews had not seen. Evidence: `docs/media-studio/direction/thakurda/revised-context-review-20261223.md`.
- **PI-0181, proposed.** Lay a matched set of replacement shots together and check the frame either side: replacing one shot alone would flash an old frame and join two different rooms. Evidence: `docs/media-studio/direction/thakurda/shot4-original-check-20261223.md`.
- **PI-0182, proposed.** Store a rebuilt clip in a new folder under the same shot-NN-finished.mp4 name, not under an -r2 file name, which the assembly plan's name pattern does not find. Evidence: `production/audiovisual/earth-stops/assembly/plan.py`.
- **PI-0183, proposed.** Write the sha256 of each accepted clip in the review itself, not only that the files matched an input list, so the build can bind the acceptance to those bytes. Evidence: `docs/media-studio/direction/earth/v10-globe-clip-retest-20261223.md`.

## 23 Dec 2026: the end sequence, the watermark and the credits card (ledger PI-0185 to PI-0189)

- **PI-0185, validated.** Settle the look of anything that sits on the whole film (watermark, credits card type, end
  sequence) with the owner on a two-option still made from the film's own frames, **before** any clip is rebuilt for it.
  Fourteen clips were rebuilt to clear a large watermark the owner then rejected; only four were still needed.
- **PI-0186, proposed.** The watermark is the small emblem alone (`bookends.md`).
- **PI-0187, proposed.** The references card is small, in a distinctive serif (Latin: Marcellus), every credit legible.
- **PI-0188, validated.** An overlay change reruns the text check on every clip, then a person looks at the corner
  contact sheet: the check is a candidate finder, not proof.
- **PI-0189, proposed.** Detector test frames are drawn at film size; a cached answer is keyed to what was checked.
- **PI-0190, proposed.** The watermark keeps off a label's box as well as its lettering: the text check reads letters only, so a person looks at the corner contact sheet for boxes under the emblem, and leaves the mark off for those frames.
- **PI-0191, proposed.** The text check of the watermark can miss a letter's tip under the emblem's thin outer parts: test the emblem's own pixels against the picture's edges, and do not report a film clear on the text check alone.

## 24 Dec 2026: repainting a background box by box (ledger PI-0192)

- **PI-0192, failed.** Masked inpainting with rectangular boxes over large wall and floor areas of a shaded background
  leaves visible rectangles and stair-stepped blocks (Kabuliwala round 2: high patch faults on 4 of 6 candidates). Keep
  masked inpainting for small local fixes. To make a background plain, composite the figure on one plain plate. The
  pixel check "nothing changed outside the mask" passed: it says nothing about how the inside of the mask looks.
- **PI-0193, proposed.** A cut-out figure on a plain backdrop can lose outline strokes, keep old background between
  loose strands and show a seam at the floor line. "No figure pixel changed" sees none of these: enlarge the outline,
  hair and floor line before review.
- **PI-0194, proposed.** A canon that counts worn items says per wrist or in all. "Two red glass bangles" was read both
  ways.
- **PI-0195, failed.** Remaking a drawn item as a flat recoloured copy, with the cloth behind filled row by row, looks
  pasted on. Keep the source's shading, redraw the background up to its drawn lines and use smooth strokes.
- **PI-0197, failed.** Asking the owner to accept a fault the freeze rule cannot take. Before the question, have the
  sheet rated at full severity, count fingers and toes, and check that nothing rated high is in what is asked.
- **PI-0198, failed.** A sheet's name read by its first word bound an old character's sheet to the young one. The freeze
  now matches the whole name first and refuses a name no character owns; check the bible's `anchor_file` after it.
- **PI-0199, failed.** Small painted patches over a generated sheet failed two reviews in the same places. Before
  compositing, look through every candidate for a better base. Then move a whole part (a foot, a shoe, a hand) or draw
  the region again as a few closed shapes with their own outlines.
- **PI-0200, failed.** Painting out objects that cover about a third of a background by copying its own rock failed
  three ways (flat shapes, streaks, chevrons). Estimate the share first; past a small share, redraw that region with an
  edit model or the whole picture, and do not promise a free paint-over.
- **PI-0201, failed.** Cloudflare's usage report lagged and still showed free image allowance after it was gone. Read it
  to plan, treat the refusal as the truth, send one call and wait for the 00:00 UTC reset.
- **PI-0202, failed.** Free classical edits failed a blind review on all five background plates although they looked
  fine at reduced size. Compare each edited region with the original, enlarged, before calling it done, and redraw
  rather than patch anything more than a small removal.
- **PI-0203, failed.** A test run's temporary folder grew to 11 GB, filled the shared disk and broke a release
  assembly part way through. Give each test run its own temporary folder, delete it after the run, and have a long
  build read the free space and refuse before it starts.
- **PI-0204, failed.** A release score pooled every reviewer's marks, so the maker's or a sample reviewer's high marks
  could lift an independent score over the pass mark, and a voice and music category could be scored by a reviewer who
  heard nothing. Acceptance now also holds the pass mark and floors on the independent whole-master marks alone.
- **PI-0205, failed.** A change of who a wait is for left expected values in other test files stale, and negative
  assertions naming the old waiter passed without testing anything; only the full suite in CI showed it. After a rule
  change that renames a role or a wait, search every test for the old name and run the full suite before calling it
  done.
- **PI-0206, failed.** The pass mark was compared with the total rounded to two places, so 89.9975 would have passed
  a mark of 90. Compare the exact sum with the mark and round only what is shown; this is now a test.
- **PI-0207, failed.** A release checklist demanded a full PASS before any upload, while the platform checks that PASS needs exist only after an upload. Put each check at the stage where its evidence can first exist, and keep the public step gated on all of them.
- **PI-0208, failed.** A master shipped about two seconds of near silence before its end music. Run film-check
  quiet_gaps on every assembled master: no stretch under -60 dB for a second or more.
- **PI-0209, failed.** A thumbnail record named an older master than the file to be released. Regenerate such a record
  when the master or an image changes, and run film-check record_files with the master.
- **PI-0210, failed.** On-screen text showed temperatures and a latitude without the degree sign, and both 'per cent'
  and 'percent' on one screen. Run film-check screen_text on every on-screen string, including strings drawn in code,
  before rendering.
- **PI-0211, failed.** A rights row had no date and a row's note quoted a digest that no row or file has. Run
  film-check rights_rows before a master and read each finding: a superseded file kept for history also shows.
- **PI-0212, failed.** A new version must build in its own directory: a revision's build would have written over the
  registered baseline's inputs and output. After any build, run film-check baseline_intact against
  prove/versions.json.
- **PI-0213, failed.** A fix asked a maker to remove an on-screen tag that a frozen contract row requires on every
  frame. Before asking for any on-screen change, read the frozen contract's tag and caption rows for that shot.
- **PI-0214, failed.** A private-master build replaced the technical checker's sidecar refusal, so its 'checks passed'
  was not the release checks. Write next to any pass what was switched off or overridden; a pass with a refusal off is
  never reported as a release pass.
- **PI-0215, failed.** A decoded PCM digest of the same file differed between FFmpeg builds. Pin audio by a digest of
  its encoded packets as well as any decoded digest, and name the decoder build.
- **PI-0216, proposed.** Any change to a master's audio bytes drops an audio review carried over from an earlier file; a
  script that rewrites or re-muxes sound must not keep the old review's evidence unless the audio packets are
  identical.
- **PI-0217, failed.** A closing card held more words than can be read in its time (hundreds of words a minute on a
  phone). Count words against the seconds at full brightness and phone cap height when the card is designed; full
  references belong in the description.
- **PI-0218, failed.** Flat schematics far below the globe renders beside them, empty outline placeholders, direction
  arrows that read as another heading and long stretches of text alone held the whole film under its visual mark.
  Review diagrams against the film's best shots and as a first-time viewer reads them.
- **PI-0219, failed.** Labels unreadable at phone width, lines and glows crossing headings or notes, a watermark that
  left and returned inside one shot, unscaled values below a chart's zero and text boxes that jumped were found only
  in the whole-film review. Check each at clip stage on a 390 px still and on consecutive frames.
- **PI-0232, failed.** A box, bar or shape that is on screen before its words or its comparison reads as an empty box or an artefact; coloured arrows without a key and a dimmed state only a few per cent darker are not understood. Bring each with its words, key each arrow colour and make a dim visibly dim.
- **PI-0233, failed.** Redone shots accepted one by one as clips still failed the film: the whole-film reviewer found low faults in shots that passed and scored 89.2 against 90. A clip review asks for every fault at phone width and in every reveal frame, not only whether the named fault is fixed.
- **PI-0234, failed.** Chapters, final pin and upload sheet still named a refused master two versions later. Repin them when a master passes and run the pin check before upload.
- **PI-0235, failed.** Ledger entries were committed after running only a neighbouring test, and CI refused them: pointers that were not verbatim and an automation type that does not exist. Run eav intelligence-check after any ledger edit, before the commit.
- **PI-0236, failed.** A label was restyled in one shot while the next shot still opened on the old one, so it jumped at the match cut. A change to anything carried across a cut is made on both sides.
- **PI-0237, failed.** Schematic wind bands drawn over a recognisable Earth read as today's winds over real places, despite the tag saying positions are not real. Draw a schematic over a plain globe.
- **PI-0238, failed.** A spin ring drawn as a circle facing the viewer showed Earth turning like a wheel. Draw rotation as a flattened arc round the globe's axis, near side moving in the true direction.
