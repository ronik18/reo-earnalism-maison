# Efficiency playbook: do this order, skip these slow paths (8 Dec 2026)

Distilled from the Thakurda film 1 run and the Bharat chapter 1 stills (evidence and numbers: [lessons](lessons.md), "8 Dec 2026
efficiency pass"; failing gates: [gate triage](gate-triage.md)). Tags: **verified** = seen in the repo files, **belief** = from the
retrospective or inference, **proposal** = a code or design change for root or the owner, not in the skill's code yet.

## 1. Before any film-wide generation: pilot one scene end to end (belief, strong)

Thakurda had no `film` or `qc` event until 8 Dec 00:06 (the title was initialised 26 Nov; **verified** in `record.json`), by which time
every stills, clip and cue job was done. All four causes found then were scene-local (planned sfx never cued, letterbox bands, a 5 ms mix
lag, group characters without anchors) and cost about 13 film runs. So, on the first approved scene of a new title or a new kind of
shot, run the whole chain on that scene alone before fanning out: anchors for every character it names, stills with gates,
the clips, `cue --scene --fx`, `film --shots --scene S`, `film-score`, `qc`, and the `new_info` measure. Fix what it finds in
the skill or the plan, then generate the rest. Never assemble the whole film with provisional picks or first-cut-only overrides
(**proposal**: only `--scene` or a diagnostic cut, which writes no release record).

## 2. Plan-time prerequisites (cheap now, expensive after stills)

- Every `bible_ref` character needs an `anchor_file` (path, sha256, face_box) before the stills round (**verified**: 12 scenes
  `not_run:identity` for group characters; the 8 real continuity defects were found only after all stills existed). Adopted
  policy (8 Dec 2026, code queued for root): `plan-shots --approve` refuses an unanchored `bible_ref` unless the bible marks it `"identity": "group"`; groups are
  never passed (`qc`: `group: not judged`, named in the review pack).
- Run the stills specs through `scripts/stills_specs.py` and a completeness count before the first stills job: of 21 Thakurda stills
  jobs 11 were redo, gap or fix (belief, retrospective figure not recounted). Composition risks that drew wires, spotlights or
  gas cylinders caused about 30 of 55 hard fails (**verified** in lessons): write exterior and lamp shots with the wall-filling
  composition the first time.
- Confirm the score arc with the treatment, price re-rolls into `film-estimate` (belief: re-rolls were about 42% of Modal clip spend;
  allow roughly 0.7 of the take-1 cost), and set the title cap once, with the reserve, instead of raising it in steps (Thakurda's
  cap was raised five times on 7 Dec; belief on the count).

## 3. Choose the runner before `job`, and probe a new kind alone

- Decide Modal or Colab before building the job: a Colab-exchange job is superseded **as a group**, never one chunk, and rebuilt
  with `job stills --replace-chunk` before `modal-request` (**verified** in the CLI). Bharat's seven chunks were built for Colab and
  rebuilt for Modal.
- A new job kind or a new notebook revision runs first as a single request (parallel 1). Three parallel Modal clip runs failed on one
  ImportError (US$1.08; belief, retrospective figure). Fan out only after one run came back clean.
- Preflight before the owner's time or the money: `python3 -m eav.preflight --root R` (disk, stale cut, ungated stills; `--strict-gates`
  makes ungated stills a stop). `scripts/handover_check.py` for Colab zips.

## 4. The Modal stills route, in the order it works (**verified** on Bharat chapter 1, 8 Dec 2026)

1. The workflow triggers only on a push that touches `production/audiovisual/modal-requests/*.json` (one flat folder on the
   integration branch). A series root (`production/audiovisual/<series>/<chapter>`) is supported by `modal_requests.requests_dir`;
   an older checkout wrote the request under the series folder and nothing ran.
2. The worst case reserves about US$2.87 a stills chunk until it settles; the actual chunk was about US$0.19 and 5 minutes. With
   the US$42.50 month shared, request in waves of three (`max-parallel` 3) and let settled rows free headroom; one refusal for a
   cap is the ledger working.
3. The workflow pushes ledger and request changes back to the branch. Pull before you request or settle; a conflict in
   `allowance-ledger.json` is merged by position and `run_id` (rows are a list; keep `indent=2`, no sort keys), never by taking one side.
4. `.downloads/` under a title root holds duplicate caches of fetched outputs; it is gitignored and safe to delete when disk is short.
   Imported stills are the record.
5. Stills fetched from Modal carry no gate output (the gate cell fails on Modal, see [gate triage](gate-triage.md)): schedule the
   gates explicitly right after import, then `shot-score` and picks. Never print `exchange.json` or a signed R2 URL (`cat` of
   `exchange.json` leaked one once): print only its key names or expiry (`python3 -c "import json;print(list(json.load(open(F))))"`), never the file; it is gitignored for this reason.

## 5. Run independent work in parallel, visibly (the owner asked for parallelism at least five times on 7-8 Dec and on 8 Dec asked "are not you orchestrating and monitoring each task's progress?"; **verified** in the session transcript)

- Open a task list (TaskCreate) at the start of any multi-step request and keep it current: one line per task, owner of its files,
  state. The owner reads progress from it ("are you not orchestrating and monitoring each task's progress?").
- Split by **disjoint files** (briefs in `references/briefs/`), no commits from agents, root commits explicit paths after each
  report, and re-syncs the `.agents` mirror once at integration.
- Waiting is not work: while a Modal run, a render or a fetch runs, start the next independent task (Bharat gates while Thakurda
  assembles). Use `run_in_background` and Monitor, or an `until` loop with a bounded filter, because `sleep` and chained
  waits are blocked; wait on a PID, never `pgrep -f`; chain steps with `&&`; kill ffmpeg children with their parent.
- Disk before any render: `df -h .` (a film re-render needs about 5 GB temp; Thakurda had 3 GB free more than once). Free finished
  scratch copies and regenerable caches first, never history or imported media. Keep generated media out of commits.

## 6. Reminders on who decides

- Root decides without waiting (record in `decisions.jsonl`): the judgement calls in [autonomy](autonomy.md): `breath_min`, `cut_at`,
  Wan beat and resolution, peaks, review fixes, sound names, consistency edits, plan approval after an independent review, re-plans
  with a logged reason, the film estimate within the caps, hosted-provider terms only on the owner's acceptance.
- The owner's: review hand-off and verdicts (`review`), `episodes --approve`, `packaging-pick`, `make-quote` and `make-confirm`
  `--record`, a certain gate fail with `--override-fail`, deputy-spectacles, spend past a cap or on a new provider, publishing, rights.
  Picks: root makes clip picks through `choose`; stills picks stay a recommendation until the backtest passes (18% agreement on
  44 sets, 7 Dec: not enabled), unless the owner delegates a title's picks in words (Bharat stills, 8 Dec: "run the judge and pick
  yourself"); an owner's earlier pick is never overwritten.
- Do not carry unrelated product decisions into the skill (the certificate-to-badge change is Maison UI, not eav).

## 7. Narration, scoring and cost habits (belief unless marked)

- Narration redo keeps the best take per line and stops when the score stops improving (75.3, 79.5, 74.1 on Thakurda; redo used about
  37% of the ElevenLabs credits). Skip re-scoring an identical `takes_set_sha256` (8 of 40 score events were repeats).
- One re-roll job per review round, prompt changed, two seeds ([lessons](lessons.md), Thakurda retrospective).
- A treatment confirmation hashes only the chosen pack (adopted 8 Dec 2026; code queued for root). The master limiter already starts at -2.0 dBTP on shot
  films, so no default change; the plain film path is queued for a check.
