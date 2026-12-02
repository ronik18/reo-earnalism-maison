# Film-wide Colab notebooks: integration checklist (2 Dec 2026)

Scope: the notebooks for the film's ONE stills job and ONE film_clips job (`<slug>-stills-f01`, `<slug>-film-clips-f01`)
and their `-r1`/`-r2` fixes. Figures are `rates.json` (production/audiovisual) run through `budget.forecast`,
`colab_jobs.chunk_sizes`, `colab_jobs.split_film_spec`; thakurda has no film plan yet, so the shape is synthetic:
345 shots, 9 Wan shots, 1 candidate, each Wan shot 2 takes x 2 clips = 36 clips (VERIFIED by running the code, not by a
real thakurda build). Anything Modal takes needs no notebook. Nothing here was run on Colab or Modal.

## Stills (`kind stills`, L4, FLUX.1-schnell int8, then the gate cell)
- Notebook: per chunk, set-up (pip, model), encode every prompt once, one still per item (`<key>--c1.png`), then the
  gate (MediaPipe, OWLv2, DINOv2, writes `<key>.gate.json`), manifest, upload. The gate is skipped, never fatal, if time is short.
- Chunks: 345 stills = 4 chunks `thakurda-stills-f01-c1of4..c4of4`, 87/86/86/86 stills. Hard stop and forecast per chunk
  3196 / 3176 / 3176 / 3176 s (53 min), 1.722 / 1.711 / 1.711 / 1.711 CU; 6.856 CU in all (3.0 s/step is MEASURED on Modal L40S,
  decode_s/export_s and the gate's 300 s + 6 s/still are ESTIMATES; Colab L4 pace for stills is NOT measured).
- Runtime: L4 (`min_vram_gib` 0). Do not pick an A100 for stills: it burns 4.5 CU/h against the reserved 1.94.
- Resume: Run all again continues (`progress.jsonl`, sha256 per file). The Codex prompt says run once; a chunk that stops is
  INCOMPLETE and is closed, then `job stills --replace-chunk <chunk id>` rebuilds only that chunk (fixed in this task: it kept no scenes).
- Candidates above 1 can put one shot's candidates in two chunks; the film uses 1 (D8). Not fixed.

## film_clips (`kind film_clips`, Wan 2.2 TI2V-5B + depth maps)
- Notebook: per session, depth maps of the stills (first session only), then each clip `<key>.mp4`, `.last.png`,
  `.last-depth.png`, `done.json` journal (sha256), hard stop at the forecast (at most 4200 s), manifest, upload.
- 896x512 on L4 (default estimate): 6 sessions `thakurda-film-clips-f01-1..6` of 6 clips, 4144 s, 2.762 CU each, 16.57 CU
  (+ depth maps of every glide still in session 1: 336 glides make 7 sessions, 18.21 CU). 1280x704 on L4: 18 sessions of 2
  clips, 38.3 CU. 1280x704 on A100 (`min_vram_gib: 30`): 3 sessions of 12 clips, 4137 s, 5.171 CU, 15.51 CU. 896x512 on A100
  costs 31.07 CU (the A100 SD clip is unmeasured and priced at the L4's 435 s): keep SD on L4.
- Runtime: SD L4. HD "A100 else L4": a 12-clip session that lands on L4 stops at 4200 s with about 3 clips done, manifest INCOMPLETE.
- Resume: `job film_clips --resume <session> --from <partial download>` reserves the rest and writes
  `film_clips.resume-K.ipynb` (fixed in this task: it refused a chain whose first clip was done).

## Commands, in order (root R, rates RATES, title thakurda; orchestrate emits each build line itself)
1. Owner decides the figure: `eav film-estimate --root R --film 1 --rates RATES --record --by <owner> --quote "<words>"`.
2. `eav job stills --root R --film 1 --rates RATES --film-wide --job-id thakurda-stills-f01 [--candidates 1]` (4 chunks).
3. Operator copies each chunk's `notebook` and `inputs.zip` to Drive `earnalism-audiovisual/thakurda/<chunk id>/`; commit the prompt.
4. Codex (batched prompt) per chunk: open the notebook, runtime L4, note balance, `RUN = True`, Run all once, note balance. Owner clicks nothing else.
5. Operator downloads the folder; `eav import <chunk id> --root R --from <folder> --units <CU shown>` for each of the 4 chunks.
6. `eav shot-score --root R --film 1 --request --kind stills`; root writes the reviews; `shot-score --film 1 --scene <S>` per scene.
7. Fix loop (automatic, inside the reserve): `shot-score --fix-spec --kind stills --round 1`, then
   `job stills ... --job-id thakurda-stills-f01-r1 --within-reserve <estimate sha>`: same notebook, run and import like step 4-5; at most 2 rounds.
8. Owner picks scene by scene: `eav pick --root R --job <chunk id> --choices <json>`, one call per chunk that holds the scene's keys
   (the Next text now names each chunk and its keys); picks of other scenes are kept.
9. `eav job film_clips --root R --film 1 --rates RATES --film-wide --job-id thakurda-film-clips-f01` (sessions `-1..-6`), steps 3-5 per
   session with `eav import thakurda-film-clips-f01-<k> ...`; then `shot-score --request --kind film_clips`, one `-r1` fix (cloned chains
   `<key>r1`), import, score again. A fix after split sessions builds (proved).

## Stop conditions (report, do not retry)
- Runtime offered is not the one named (stills not L4, SD clips not L4), CU balance does not fall as forecast, or Colab asks for payment or sign-in.
- A cell stops on purpose (`RUN is False`, GPU below `min_vram_gib`, licence not on the allowlist, `Drive` missing `inputs.zip`): copy the message.
- Manifest INCOMPLETE or `import` exit 4: stills `close <chunk> --units`, then `--replace-chunk`; film_clips `--resume`; never Run all twice.
- Exit 3 at any build (title cap 60, month cap 100, reserve used): owner decides. Gate printed "gate skipped" or "ungated stills": pick sees needs_review.
- `exchange.json` or a signed URL appears in any output, message or commit: stop. The prompt never reads or prints it (tested).
- Not verified: Colab-real timings, the A100 SD clip speed, depth-map seconds, real thakurda counts, R2 exchange for a film-wide job.
