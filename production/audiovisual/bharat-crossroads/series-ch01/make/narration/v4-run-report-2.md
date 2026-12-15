# Film-01 Eleven v4 passage run 2: f01s002..f01s026 voiced and joined

Date 2026-12-07. Route: Eleven v4 passages, voice CJlEMfhTiz6ruIfdcWB8 "Magellan - Deep Documentary Narrator",
model eleven_v4, one flow ryEj6WWmDmkGcP2pRbnI, one creative_generate_speech per passage (generations_count 1,
no repeats, no retakes). Scripts: the untagged originals in passages-v4/ (verbatim, nothing edited). Takes:
takes-v4-audio/<scene>-p<NN>.mp3 (53 new files; 56 in all with the pilot). Download: creative_get_generations
(preview_url) then curl, right after each batch.

## Result
All 25 scenes f01s002..f01s026 imported with `import-take ... --engine elevenlabs --model eleven_v4 --scene <scene>`:
every passage passed the voicecheck gate on the first take, every scene is joined (film/film-01/voice/<scene>.wav
and .passages.json exist for f01s001..f01s026). No failing passages, no regenerations, nothing held, no --accept.

Credits per scene (flow credit_costs; recorded by each passages_checked event):
f01s002 585, s003 686, s004 467, s005 821, s006 713, s007 735, s008 542, s009 496, s010 563, s011 560,
s012 779, s013 771, s014 960, s015 1018, s016 431, s017 563, s018 649, s019 883, s020 409, s021 594,
s022 634, s023 677, s024 345, s025 418, s026 458.
This run: 15,757 credits. With the pilot (932): 16,689 of the 19,599 cap; 2,910 left. One estimate_only call
(junk prompt "/dev/null", 9 credits estimate) was made by mistake while pipelining; it generated and charged nothing.

## Voicecheck flags (non-blocking: uncalibrated v4 limits, "listen", not a redo)
- clicks above the 0.2 limit: s002-p01 0.30, s006-p01 0.51, s007-p01 0.70, s010-p02 0.92, s011-p02 0.20,
  s013-p02 0.53, s016-p02 0.50, s018-p02 0.64, s023-p02 0.73, s025-p01 0.82, s026-p01 0.93
- no_breath above 9: s002-p01 10.7, s005-p02 9.4
- Scenes of fewer than 3 passages: duration is only the --cps 14 estimate (warning, not a failure).
- Word check NOT RUN for any passage (no Whisper transcripts supplied): the takes are not word-checked.
- Notes "no pause near the comma ..." printed for several passages: no pause inserted; listen there.

## Commands
Per scene: cd skills/earnalism-audiovisual/software && python3 -m eav.cli import-take film-01 --root R
--ledger production/audiovisual/allowance-ledger.json --scripts R/make/narration/passages-v4
--audio R/make/narration/takes-v4-audio --engine elevenlabs --model eleven_v4 --voice-id CJlEMfhTiz6ruIfdcWB8
--voice-name "Magellan - Deep Documentary Narrator" --credits <that scene's credit_costs sum> --cps 14 --scene <scene>
Confirmed: --credits is per run and is recorded as a passages_checked event (record.json: 27 events, 932 + 25 runs;
the second f01s001 event is root's 0-credit rejudge).
