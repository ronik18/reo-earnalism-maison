# Thakurda film-01: review pack (8 Dec 2026)

Small pack (about 4.4 MB) from the film as it stands on disk: `film/film-01/film-01.mp4`, assembled BEFORE this round's fixes.
The picture in every file here is therefore the stale cut; the fixes below take effect only after `film --shots` rebuilds it.

Files: `qc-contact-sheet.jpg`; `keyframes/` (28 scene frames at 40% of each scene, 6 frames in the new_info gaps, 1 in the bar span at
389 s, 3 at the hitches 100 s, 851 s, 1182 s; 960 px wide); `stats.json` (loudness, per-scene margin, gate spans);
`excerpt-opening.mp4` (0-20 s), `excerpt-midstory-scene14.mp4` (840-860 s), `excerpt-ending.mp4` (last 20 s incl. logo end card); all 480p.

## qc result now (`qc --root ... ` on current code): FAIL
failed: not_run:faces, not_run:identity, new_info, black_bars, hitches. margin now PASSES. loudness -15.9 LUFS, LRA 4.9, true peak -2.2 dBTP pass.

| Gate | State | What was done |
| --- | --- | --- |
| margin | FIXED (no mix change) | The saved report predated `qc.voice_lag` (commit 720aaa0). Re-run: all 28 scenes residual 16.5-17.0 dB, music-only 17.0. |
| black_bars | FIXED IN CODE, needs rebuild | The 385.0-393.5 s span is the Wan take of f01s007 shot 1 (clip 1280x704 with flat black bands 27 px top, 36 px bottom, inherited from its start still). `film.clip_bands` finds such bands; `_encode_wan` crops them (+2 px) and cover-fits. Checked on a scratch render of that shot: `qc.black_bars` = []. |
| hitches | FIXED IN CODE, needs rebuild | The 5 hitches sit inside three Wan clips (f01s002-9-c1, f01s014-9-c1, f01s020-12 base), the clips' own luma flutter, not dissolves. `film.clip_hitches` (via `clip_pumps`) sends such a clip through the existing deflicker path. Scratch renders of the three shots: `frame_hitches` = [] (was 1 / 2 / 1 per shot). |
| faces | PARTLY | Three real fails: f01s019-12 had a true double pupil in both eyes: retouched ($0, `retouch`), passes facegate. f01s004-12 (coins) and f01s008-3 (pupils present) are false alarms: override with sha256 recorded in `picks/gate-overrides.json`. `not_run:faces` stays until the cut is rebuilt (59 stills changed after assembly). |
| identity | NOT FIXED | `not_run`: group characters (neighbours, suppliants, nayanjor_babus, chaprasi; scenes 05, 08-11, 15, 16, 18-20, 22, 27) have `anchor_file: null`. The adopted group rule needs code in `identitygate.py`/`cli.py` (outside this round's ownership). Eight FIRST-CUT-ONLY continuity overrides (f01s004-5, 006-1, 012-3, 021-11, 023-11, 023-13, 024-10, 025-8) are real defects with a single candidate each: they need new stills (spend). |
| new_info | NOT FIXED | Five Wan shots stay near-static for 6.25-9.5 s (f01s001/12, 010/13, 021/3, 023/10, 028/5; similarity to the first frame 0.93-0.97 at the end). f01s017/5 no longer gaps on the current take. Needs new takes (spend) or a retime plus re-approval; see the report. |

Not for release: f01s014-9 is the PROVISIONAL clip pick (see decisions.jsonl); film-score 94.7 was computed on a cut where qc fails.
