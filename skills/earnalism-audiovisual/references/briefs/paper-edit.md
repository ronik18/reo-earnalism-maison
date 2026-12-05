# Paper-edit brief (a book film's scene shot plans) — read fully before starting; also read references/lessons.md
Written for film 1 "Thakurda"; for another title replace the root, film and scene ids. Standing delegation: references/autonomy.md.

Repo: /home/user/reo-earnalism-maison. Production root: production/audiovisual/thakurda. Shots dir: production/audiovisual/thakurda/film/film-01/shots/. CLI cwd: skills/earnalism-audiovisual/software (python3 -m eav.cli ...).

## Your job
For each scene assigned to you, write the planner input `<shots dir>/f01s0NN.input.json`, run plan-shots WITHOUT --approve, fix until R1–R3 and R12 pass (or report exactly why they cannot), and report. Do the scenes in order (continuity: motifs, light, who is on screen, what the previous scene ended on — read the neighbours' `.av.md` where they exist and the previous scene's TEXT in production/audiovisual/thakurda/plan.json: plan.films[0].scenes[i] has scene_id and text).

## Hard limits (owner/AGENTS.md)
- You may write ONLY f01s0NN.input.json and the files plan-shots itself writes (f01s0NN.json, f01s0NN.av.md) for YOUR scenes. Edit nothing else. No git commit/push/reset/stash (root commits). No spend, no provider calls, no network.
- Sub-agents never run plan-shots with --approve or --allow-wan-over, and never write a `breath_min` block themselves: root decides (references/autonomy.md; breath_min goes in through software/scripts/grant_breath.py, approvals only after an independent read-only review). NEVER re-run plan-shots on an approved scene unless root told you to re-plan it: it drops the approval.
- Other agents work in parallel on other scenes in the same folder; touch only your own files.

## Command
cd skills/earnalism-audiovisual/software && python3 -m eav.cli plan-shots --root ../../../production/audiovisual/thakurda --film 1 --scene f01s0NN
(prints R-codes = rule failures to fix; `P?` pack hints are advice; `L1?`–`L7?` shotlint advice: heed it. Exit 0 = ok.) Silence the noise with `| grep -vE "^P\?" | cut -c1-300`.

## Learn the format from these (read them first)
- production/audiovisual/thakurda/film/film-01/shots/f01s005.input.json (newest, fully reviewed) and f01s004.input.json; their .av.md tables.
- Scene text + measured timing: shots/f01s0NN.timing.json (rows with start/end/text; `breaths`); scene length_s is in it. Beats = timing rows merged where the gap is under 0.15 s without punctuation (eav/shotplan.py beats()). Print the beats for your scene with a scratch python snippet (see shotplan.beats(scene_text, timing)) BEFORE writing shots, so your `beats [a,b]` groups fit (shot k's beats must start where shot k-1 ended; last shot may use "tail" for the silent tail after the last word).
- Rules: skills/earnalism-audiovisual/references/film-recipe.md (R1–R13, L1–L7 note).
- World bible: production/audiovisual/thakurda/specs/world-bible.json (characters, places, palette_and_light, light_by_time, clean_frame). specs/peaks.json lists scenes whose peak beat should be the Wan shot (f01s020, f01s023, f01s028).

## Input fields
{"spine": one sentence, "fidelity": checked-against note (see f01s005), "motifs": [≥1 earlier motif reused changed (R8)], "shots":[...], "peak":{"shot":N,"at":seconds}}.
Shot: {"beats":[a,b] or "tail","subject","framing","motion":"glide"|"wan","camera":{"move":"push_in"|"drift"|"pull_out","zoom":0.03..0.05 (negative for pull_out with "zoom0":1.17),"pan_x":-0.05..0.05,"ease":"both"},"layer":"present|memory|imagined","transition_in":"cut"|"dissolve","bible_refs":["kailas",...],"sound":{"sfx":[...],"music":"drone"|"phrase"}}. Peak shot also "plants":[earlier shot number]. Wan shot: add "wan_res":"896x512" and "actions":[one concrete action text per 6 s of the shot].

## Rules in plain words
- R1: every non-Wan shot ≤ 6.0 s (a new subject/composition at least every 6 s). R2: at least ceil(length/6) shots. R3: ONE peak at 70–85% of the scene length, shot ≥ 4 s, planted by an earlier shot (`plants`). R12: at most ONE Wan shot per scene (Wan = a short generated clip for the single beat where motion carries the story; everything else is a slow glide over a still). Wan shot over 6 s needs one declared action per 6 s.
- If a beat is longer than ~6 s with no legal cut: do NOT cheat. Options: (a) put the scene's one Wan shot there (fine if that is the right beat), (b) otherwise report it to the root with ffmpeg silencedetect candidates (`ffmpeg -nostats -i production/audiovisual/thakurda/film/film-01/voice/f01s0NN.wav -af silencedetect=noise=-30dB:d=0.05 -f null -`, pauses ≥0.15 s inside the long beat and the likely word position) so the root can grant a `breath_min` (standing delegation) and cut there. Leave that shot as-is and say so.
- Layers: story time = "present" (as f01s004/f01s005). "memory" only for the narrator's/others' flashbacks the text frames as past (e.g. the father in f01s003–f01s004); "imagined" for the narrator's or characters' imaginings. Dissolve ONLY between layers and every layer change gets one (L1); at most one layer flip per 12 s (L2).
- Persons: only characters in the bible (bible_refs required whenever a person word appears, L6). Anchors are not drawn yet; the father is never drawn (objects stand for him). No invented named persons; the neighbours are a group with no single face. No lettering, numerals, signs, book titles anywhere in any picture: lettered objects (ledger, petition, cheque, letter, book, sign) must be described as plain/blank/unmarked/ruled/cloth-bound/red-lined (L3).
- Prompt-ability (pictures are made by FLUX.1-schnell stills, 180-token prompt cap including house style): subjects concrete, positive-only (no "not/no/without"), one clear composition, at most 2–3 people, avoid hand-to-face / hand-clasped-between-people / crowded faces, avoid reflections and mirrors, avoid anything needing legible text. Wan actions must be single filmable gestures with every figure already in frame (no people entering and touching).
- Period/place: early-1890s North Calcutta, oil lamps only, no electric light; light by time of day per the bible; keep one light family across a run of shots (no dusk-morning-dusk flipping); a visible flame needs the flame sfx and vice versa (L5); sfx only for visible sources, no crowd murmur on a lone figure.
- Vary composition and camera (L4/L7): no more than 2 near-identical compositions in a scene; at least 3 distinct camera moves in 8+ glides; don't repeat the same image motif in neighbouring shots.
- Every beat of the narration must have a picture that matches its WORDS (R7). Read the Bengali text carefully (gloss it first); do not invent plot. Honour continuity with the previous scene's last picture and light.
- Peak: pick the emotional/dramatic centre of the scene that falls in the 70–85% window (if the true turning point is outside, say so and choose the best honest beat within it). For f01s020, f01s023 and f01s028, the Wan shot should be the peak beat per specs/peaks.json (read it).

## Report (≤350 words, plain text, no praise)
Per scene: status (R1–R3/R12 pass? shots count, Wan shot number + one-line action, peak shot/at, any L-advice you left and why); every R1 stretch that needs an owner `breath_min` decision (beat text, time range, silencedetect pause candidates); any text/picture conflict or fidelity doubt for the reviewer; anything for the owner. Do not paste file contents.
