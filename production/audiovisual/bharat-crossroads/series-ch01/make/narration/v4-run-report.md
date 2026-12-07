# Film-01 Eleven v4 passage run: STOPPED after the pilot (f01s001)

Date 2026-12-07. Route: Eleven v4 passages, voice CJlEMfhTiz6ruIfdcWB8 "Magellan - Deep Documentary Narrator",
model eleven_v4 (voice.json), one ElevenLabs flow ryEj6WWmDmkGcP2pRbnI, generations_count 1, no repeats.
Scripts: the untagged originals in passages-v4/ (no tags used; nothing copied or edited). Takes:
takes-v4-audio/f01s001-p01..p03.mp3 (downloaded from the generation URLs).

## Pilot f01s001 (3 passages, 932 credits: 271 + 300 + 361)
Text/words match the scripts (the tool's word timings checked). Pace: 23.4 s / 23.9 s / 24.8 s for 274 / 303 / 362
characters (11.7 / 12.7 / 14.6 chars per second including pauses; ~13.4 per speech second for p01).
`import-take ... --scene f01s001 --cps 14 --credits 932` ran and was NOT joined. Not a route refusal (model,
manifest and files accepted); the voicecheck gate failed all three:
- f01s001-p01: brightness (-26.4 dB vs profile -23.7, limit +-2)
- f01s001-p02: join (4.58 LU vs p01, limit 1.5)
- f01s001-p03: duration (24.6 s vs expected 28.4 s, -13%, limit 12%), join (3.99 LU, limit 1.5)
Cause (read from code): eav/cli.py:4888-4889 calls `voicecheck.check(...)` with the default engine "parler"
(strict Parler limits: brightness +-2 dB, join 1.5 LU, duration +-12%). The ElevenLabs-aware limits (owner ruling
2 Dec: only wrong voice, clipping, dropout, truncation/runaway, silent/corrupt block; the rest are flags) are applied
only on the `--manifest` route (eleven_import.py:579), not on the passage route. The profile was also measured from
only these 3 takes, so brightness/duration are relative to a 3-take median. 4 LU passage-to-passage loudness swings
are what v4 produces untagged, so regeneration would be a coin toss per passage, not a fix.

## Decision: stopped, no further generation
Voicing the other 53 passages (~16,100 credits) would, on this evidence, fail many on first pass; the headroom
above the first pass is only 2,557 credits (19,599 - 17,042), about 15% of passages redone once.
Up to 3 takes per passage cannot fit the cap. Per the brief (unexpected result, credits
at risk) I stopped. Nothing is held in a scene wav; no passage was `--accept`ed (that is the owner's call).

## Credits
Spent in this run: 932 (all f01s001, one take each; recorded by the import's passages_checked event).
Account usage reading before: 39,011 characters used; after: 39,282 (the endpoint lagged behind the last two
generations; the flow's own credit_costs sum to 932). Cap 19,599: 932 used, 18,667 left.

## Commands run
split-passages was already done. Then: import-take film-01 --root R --ledger ... --scripts R/make/narration/passages-v4
--audio R/make/narration/takes-v4-audio --engine elevenlabs --model eleven_v4 --voice-id CJlEMfhTiz6ruIfdcWB8
--voice-name "Magellan - Deep Documentary Narrator" --credits 932 --cps 14 --scene f01s001  (exit: STOP, 3 failures).

## Options for the owner/root (pick before any further spend)
1. Make the passage route use engine="elevenlabs" in voicecheck (code change in eav/cli.py, root's decision, same
   evidence as the 2 Dec ruling), then rerun the same import-take call for f01s001 at no credit cost: the existing
   takes would be re-judged (use --credits 0).
2. Or `--accept f01s001-p01="..." ...` for the pilot passages after the owner listens.
3. Then continue scene by scene (53 passages, ~16,100 credits).
