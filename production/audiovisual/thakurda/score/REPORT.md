# Score beds and review mix: ঠাকুর্দ্দা (2 Dec 2026)

Local only; no network, no provider call, no git, no edit to any ledger, record.json, quality file, take or narration file.
New files only under `score/` (and nothing yet under `maison/review/`, see Blocked).

## 1. Chapter units and measured narration
The edition (`source.json`) has **one unit**: `56704ee3-26a0-4fce-8770-29e0b0d76069` ("ঠাকুর্দ্দা", 57 paragraphs), holding the two
headed sections প্রথম পরিচ্ছেদ (scenes f01s001-012) and দ্বিতীয় পরিচ্ছেদ (f01s013-028; heading at narration 742.9 s). bundle-audio's
`--score-dir` therefore wants exactly one bed, `56704ee3-26a0-4fce-8770-29e0b0d76069.wav`.
Narration (job `narration-elevenlabs-4c5a4e84` with -u1/-u2 redo takes, measured with bundle-audio's own `_measured_track`, ffprobe):
178 units, 28 scenes, **1610.942 s** (26 min 50.9 s). Data: `measured-timing.json`; reproduce: `measure_narration.py`.

## 2. Bed
| unit | narration | bed | margin | sha256 |
|---|---|---|---|---|
| 56704ee3-26a0-4fce-8770-29e0b0d76069 | 1610.942 s | 1617.742 s (stereo 24 kHz PCM16) | +6.80 s | 965f51b0c19e7146... |

Path: `score/vcsl/56704ee3-26a0-4fce-8770-29e0b0d76069.wav`; licences and method: `score/vcsl/PROVENANCE.md`.
Composer output and stems (piano, harp, unmastered) with the composer's provenance JSON (1176 events: 1143 piano, 33 harp): `score/compose/`.
Driver: `score/compose_bed.py` (route: `editorial_score.compose`, the cleared CC0 VCSL piano/harp samples, scene cues at measured boundaries,
authored silences at 741.0-744.7, 1277.0-1321.2, 1484.6-1488.3, 1578.0-1583.0 s of narration time plus the composer's own short rests).
Run time about 3.5 min.

## 5. Bed checks (all pass)
- Duration 1617.742 s >= narration 1610.942 s; under-bed span that bundle-audio needs (b - a = 1609.86 s) is covered.
- Levels (ffmpeg ebur128/astats): integrated -34.1 LUFS, LRA 7.3 LU, true peak -12.2 dBTP, sample peak -12.2 dBFS: no clipping.
- No vocals or drums: sources are 12 VCSL one-shots, piano 1143 events and concert harp 33 events, nothing else; no external composition.
- Authored hush cores measured digital silence (-180 dB) for all four turns.
- Listen-proxy, from a **scratch** audiobook master of this bed over the measured narration (`eav.mix.master_audiobook`, run in the
  session scratchpad only, not a review mix, not a deliverable): bed 24.0 LU under the voice (tool's gate), duck 6 dB, release 1.5 s;
  master -18.3 LUFS, true peak -2.3 dBTP, LRA 4.8 LU (the audiobook profile's own -18 LUFS / <= -2 dBTP / LRA 4-8 gates;
  the -16 LUFS / -1 dBTP master applies to the film-profile path). Speech minus music in voiced 1 s windows: median 28.4 dB,
  5th percentile 16.8 dB; 1.7% of windows under 10 dB and 3.7% under 15 dB, all of which are pauses between sentences (voice window
  -38 to -44 dB against a -19 dB median) where a note rings, not music over words. Bed stem 3 s level jumps over 8 dB: 4.9% of windows
  (entries/exits around the silences). The ratio is a proxy for audibility, not intelligibility or musical fit; only the owner's listen decides.
- Things to hear: bundle-audio replays the bed from its start under the voice at 16 s of the mix, so the opening chord and
  "D A E F" statement is heard at the intro (title/author) and again at the start of the narration; the ending replays the bed head under
  the closing word. Intended bookends of the tool's design; the owner may prefer otherwise.

## Commands run (exit codes)
1. `python3 -m eav.cli bundle-audio --root $R --out /home/user/.../scratchpad/review-noscore --review` (probe, no score): **exit 1**
   `QC failure: bundle-audio --narration-only --review: narration quality 74.1/100 of narration-elevenlabs-4c5a4e84 is below 80; no --accept-score on this path`
   (uncaught `eav.cli.Stop` traceback, code 5 intended). Nothing was written.
2. `python3 measure_narration.py ...` (read-only measure): exit 0.
3. `python3 compose_bed.py score/compose score/vcsl/<unit>.wav`: exit 0 (a `--test 120` run before it went to the scratchpad).
4. Dry check `python3 -m eav.cli bundle-audio --root $R --out /tmp/thakurda-bundle-dry --score-dir $R/score/vcsl --score-route vcsl --dry`: **exit 2**
   `STOP: bundle-audio needs every film assembled and a passing qc after the last assembly`
   `Next: python3 -m eav.cli qc --root /home/user/reo-earnalism-maison/production/audiovisual/thakurda, fix any failure, then the owner's review`
   This is the default (film) bundle-audio path's precondition, reached before any quality gate; not the redo-cap exit 5. `/tmp/thakurda-bundle-dry` was never created, then removed (absent).
5. ffprobe/ffmpeg ebur128, astats and a scratch `master_audiobook` run for the checks above.

## 3. Blocked: the review mix
`bundle-audio ... --review` (it accepts `--score-dir/--score-route`, via `_scores`) is refused at the score gate: the narration scores 74.1 and the tool
refuses `--accept-score` on this path (`narration-only` takes only takes that pass the gate of 80). The owner's acceptance of the six takes lives only in
`quality/owner-listen-20261202/OWNER_DECISION.md`; recording it needs the lane fix for the redo-cap mismatch (score lists 9 redo lines while `eleven reserve`
refuses a 4th take) and then `--accept-score 74.1` at `film`/`bundle-audio`, which the narration-only/--review path does not offer. I did not work around it, so
`maison/review/` (review-mix.mp3, review-mix.sha256, review.json with voicecheck_flags) was **not** produced and no mix duration/loudness/voicecheck summary exists.
Once the gate passes: `python3 -m eav.cli bundle-audio --root $R --out $R/maison/review --review --score-dir $R/score/vcsl --score-route vcsl`
(the beds are in place; expected length about narration + 22 s of frames and tails, about 1633 s, per the scratch master).
