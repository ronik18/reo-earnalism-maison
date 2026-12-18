# E3 correction delta — 18 December 2026

Read source at 5a5462bb2e512b68814eb7539640e55deccbd7c3; root personally reran 74 sound/assembly/caption tests (all PASS) and the negative probes. No production source edits, provider calls or media acceptance.

E3-07 CLOSED for bounded decoder cases: failed/empty/trailing partial/short whole-frame decode each returns 1 and all_pass=false. E3-10 CLOSED: short narration refuses before stems. E3-08 comma-decimal case CLOSED, but remaining P1 at captions/check_captions.py:66–77: add EXTRA after each optional cue identifier before its timing row. Checker returns 0 with 132 cues and zero syntax errors; actual FFprobe decodes zero cues. Require timing at row zero or row one only, reject additional prefix rows; retain valid optional identifiers.

E3-09 original mastering refusal and explicit failed measurements CLOSED, but remaining P1 at sound/arrange_mix.py:386–387,539–547: leave a prior audio-check.json with technical PASS and WER not_run; make current checker exit 2 before writing a report. Arranger returns 0/incomplete using the stale file. Require a fresh invocation report and propagate nonzero subprocess exits even if an older report exists. Acceptance: stale report + current early refusal returns nonzero, and a fresh WER-only incomplete report remains distinguishable from technical failure.

Correction ownership stays with Claude’s existing checker/mixer writer. No overall closure claimed. Deterministic reproduction receipts retained privately; no fabricated live run or AV verdict.
