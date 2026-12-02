# Source adapters and language data

## Language constants live in data (Task 11)

No language- or voice-specific number is typed in `eav/`. Each is read from a file, validated on load, and an
unknown language is refused with an error that names the file.

| Constant | File | Read through |
|---|---|---|
| story profile, caption characters per second (default 20), passage-length estimate, script block | `references/languages.json` (`eav.languages/1`) | `eav/languages.py` |
| narrator characters per second (`bn` 10.6, `en` 10.4) | `references/voices-elevenlabs.json`, `<lang>.narrator.cps` | `eleven.narrator_cps(lang)` |
| voicecheck limits (Parler and ElevenLabs), word-check margin, ceiling, minimum takes, jump floor | `references/calibration/voicecheck-limits.json` (`eav.voicecheck-limits/1`, with the calibration notes in `provenance`) | `voicecheck.load_limits()` |

ESTIMATE to re-measure: `languages.json` gives `en` a `passage_cps_estimate` of 13.0. That is the Bengali estimate,
which the code used for every language before the move; it was copied explicitly so that nothing changed. Measure
it on the first English takes and replace it.

`voicecheck.normalise` maps every Unicode decimal digit (category Nd) to its ASCII digit. Bengali digits map exactly
as before; Devanagari and the others are new.

Behaviour that changed on purpose: `split-takes` without `--cps` now uses the narrator's rate for the root's
language, so an English root defaults to 10.4 (it was 10.6 for every language). A provisional quote
(`makequote`) for an English film reads the same roster rate. Adding `cps` to the roster changes its sha256; plans and
imports record `roster_sha256` but do not compare it, so earlier plans keep working.
