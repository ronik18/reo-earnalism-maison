# Apply-review-fixes brief (film 1 "Thakurda") — read fully before starting

Repo /home/user/reo-earnalism-maison. Shots dir: production/audiovisual/thakurda/film/film-01/shots/. Read FIRST the original drafting brief at skills/earnalism-audiovisual/references/briefs/paper-edit.md (formats, rules R1-R3/R12, L1-L7, prompt-ability, command). Everything in it still holds except where this brief says otherwise.

## Your job
For each scene assigned to you: read the independent reviewer's report named in your prompt, then edit `<scene>.input.json` so the reviewer's MUST-FIX and SHOULD-FIX findings are applied and the NITS where cheap and sound. Re-run plan-shots (no --approve) and iterate until R1-R3 and R12 pass (or only R1 stretches that need a breath_min remain). Update `fidelity` (what changed and why, one honest line each; keep any position-split timing caveat the reviewer asks for) and `motifs` if affected. Do the scenes in order.

## Standing decisions (references/autonomy.md: the owner's delegation of 5 Dec 2026, "work self-governed and autonomous")
- Make wise judgment calls yourself; record each non-obvious call in the fidelity note. Do not ask questions.
- Wan cost is approved: use `wan_res` "1280x704" for any Wan shot whose beat has a face, hands or a climax (recipe section 7). Keep Wan actions single filmable gestures, every figure already in frame, no touching, no entering.
- If the reviewer's fix conflicts with another finding, prefer: the words of the text (R7) > rule compliance > continuity > repetition/nits.
- Peak: choose the best honest beat in the 70-85% window as the reviewer suggests; you may move `peak.at` onto a measured pause/word as they advise. Where the true dramatic beat lies outside the window, keep the in-window beat and say so in the fidelity note.
- Wan placement: you may move the scene's single Wan shot to a different beat when the reviewer shows that removes an R1 stretch (e.g. f01s018, f01s025) or better serves the peak.
- `breath_min`: root grants it (software/scripts/grant_breath.py writes the block, the timing rows and `length_s`); you write it yourself only when your prompt says so. Otherwise leave an over-long shot as one shot (R1 will report it) and list it for the root with the pause time range and the proposed split text. A shot may also carry `cut_at` (inside its measured pause) when the pause middle leaves the shot before it a few milliseconds over R1.
- Bible: root already added a `suppliants` group (f01s015: two gentlemen of 50 and 58 who pay court to the narrator) and widened Kailas's `formal_when` through f01s023 (f01s024 where the text keeps the same dress). Any other bible change you want, list in your report; do not edit the bible.
- Sound: put an ambience bed the reviewers ask for on every shot of a run (no on/off flicker); name sfx only for visible sources; add sfx for visible sources the reviewer found missing.

## Hard limits
- Edit ONLY the `<scene>.input.json` of your scenes and the files plan-shots writes (`<scene>.json`, `<scene>.av.md`). Nothing else: no bible, no other scene (including f01s017 which is approved; never re-plan it or any approved scene f01s001-f01s005, f01s017), no skill code.
- Never run plan-shots with --approve or --allow-wan-over (root approves after an independent review). No git commit/push/reset/stash (root commits). No spend, no provider calls, no network.
- Other agents edit other scenes in parallel; if a fix needs a change in a neighbouring scene (one not yours), do not make it; list it for the root.

## Report (<=300 words, plain text, no praise)
Per scene: shots count, Wan shot + resolution, peak shot/at, R1-R3/R12 pass? any L-advice left and why; every R1 stretch still needing an owner `breath_min` (time range, pause candidates, proposed split); findings you declined and why; neighbour-scene or bible changes needed. Do not paste file contents.
