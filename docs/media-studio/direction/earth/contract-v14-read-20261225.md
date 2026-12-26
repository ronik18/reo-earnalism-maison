# Independent read of earth-stops contract v14 (draft), 25 December 2026

Reader: a Claude Sonnet 5.6 subagent that wrote neither the draft, its maker script nor Mix 7. No paid or network call; no file but this one written.

## Contract (my own field-by-field script, `python3 -I -B`)

`contract-v14.json` (file sha256 `cafd8832…`) against frozen `contract-v13.json` (`18fa4cc8…`). All differences:

- `version` 13 to 14; `frozen` removed; `supersedes` names v13 and its frozen sha `667d9e28…`, which I recomputed.
- `scenes` es15 `must_show[0]`: "staying through the silent closing hold" to "staying through the closing hold, over which the score carries on".
- `notes`: one added.

No other row, gate, threshold or scene line differs.

## Silence elsewhere

I searched every string for silence, hold, last word, final sentence, quiet, music, score, fade and end card. Outside the new note's record of the question, no line requires silence after the last word. es15 `must_show[1]` asks for the moving Earth and on-screen words through the closing hold, not for silence. R-C3 governs music only while speech is present.

## Mix 6 against Mix 7 (both wav files read)

- sha256: Mix 6 `a44fa7e4…`, Mix 7 `c4c668f2…`, both equal to `sound/mix7/mix7-record.json`; `build_mix7.py` matches the record's script hash.
- Same format and length (25,758,000 frames, 48 kHz 24-bit stereo).
- 165,358 frames differ, the first at 526.680042 s and the last at 530.124979 s. The last word ends at 526.63 s (`timing/timing-v7.json`). Every earlier and later frame is identical.
- In Mix 6 the closing hold is near silent (about -82 dBFS and falling); in Mix 7 it is about -37 to -23 dBFS.

The record supports "differs from Mix 6 only after the last word". The end score that joins at 528.625 s is added when the master is assembled, so the handover there has to be checked on the built master. Nobody has listened to either mix.

FREEZE
