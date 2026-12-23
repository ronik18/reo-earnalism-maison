# Earth contract v7 (draft): independent read, 23 December 2026

I did not write the draft or `make_contract_v7.py`. I compared `contract-v6.json` and `contract-v7.json` with my own
JSON diff. Draft read: sha256 `77329ad914a1b7c5f9f75825b7fb4749f0bf738b498942ff1350f96a6ab802f9` (file, commit
`edd43f5f`); canonical contract sha256 `7f0a4e9a5772e230a66ae6fd7111f7663588f8ea8ffbc71a893891687e56aecd`.

## Verdict: ACCEPT

## (a) Every changed string

| Place | v6 | v7 |
| --- | --- | --- |
| `version` | 6 | 7 |
| R-ref-R03 `framing` | "the corner tag 'Today' and the caption of R-E7" | "no corner tag and the caption of R-E7" |
| R-E7 `threshold` | "the shot's corner tag is 'Today'" | "the shot carries no corner tag" |
| es06 `must_show[10]` | "'Today' on shots 21, 24 and 25 (today's Earth, the photograph of today's Earth and the check sum)" | "'Today' on shots 21 and 25 (today's Earth and the check sum), none on shot 24 (the photograph, whose caption says it is today's rotating Earth)" |
| es06 `must_not_show[7]` | "... or a shot with no corner tag" | "... or a shot with no corner tag, the photograph of shot 24 alone excepted" |
| `notes` | 15 entries | 16; the new one begins "Version 7: shot 24 carries no corner tag." |
| `supersedes.version`, `.sha256` | 5, `0d9c78b9…4dac` | 6, `cb154d47…cd24` (equals v6's frozen hash, recomputed) |
| `supersedes.reason` | "The end card row asked for credit wording ... (finding M-01) ... No pass mark, gate, ... changes." | "Shot 24 loses its corner tag (owner, 23 December 2026); nothing else changes." |
| `supersedes.at` | 2026-12-22T19:44:26Z | 2026-12-23T19:41:03Z |
| `frozen` | v6's freeze block | absent (a draft) |

## (b) Nothing else changed

The diff has no other difference: pass marks, gates, scorecard, budget, rejection criteria, the other requirement rows
and the other scenes are equal. v6 equals its committed blob and passes `prove.check_frozen`.

## (c) No row still needs the tag; no new contradiction

- The remaining 'Today' tag rules are for other shots. Shot 34's (R-ref-R04, R-E8, es08) stays.
- es06 `must_not_show[8]` (no case 3 tag on the photograph) still agrees with "no corner tag".
- R-A4 is not affected: 'Today' never labelled case three on shot 24.
- Note 12 of 16 (`notes[11]`, "version 3") still says "The corner tag of shot 24 is 'Today'". It is history, not a row,
  and the new note supersedes it.

## (d) Protection against reading the photograph as a stopped Earth

Unchanged: the caption word for word on every frame with its size floor, the marked schematic inset, no label or arrow
on the photograph, the narration clause, the first-time-viewer test (a "yes" fails the row) and es06
`must_not_show[8]`. One redundant "today" cue goes, as the owner chose. The viewer test must be judged again on the new
shot.

## (e) Tests and checks

Nothing I found pins v6 in a way v7 breaks. With the draft on disk `prove.governing` still returns v6. Run:
`test_contract_v4.py` and `test_contract_v5.py` (37 passed); `RealEarthRecordSmokeTests` and `test_audiocheck.py`
(38 passed). Not the whole suite. `release/check_package_v2.py` to `v4.py` and the v8 to v12 build inputs name v6
explicitly; v6's bytes are unchanged. The next build must pin v7 once frozen.

## Before freezing (not defects in the change)

- `prove.validate_contract` and `method_problems` return nothing. `validate_supersession` lists three changed standards
  (R-ref-R03, R-E7, es06), so `freeze` will refuse without `owner_quote`. Record the question and the "Yes." as section
  BN has them. That question asked to write the new version; it did not use the word "freeze".
- The new note says the V11 check found the tag "could read as labelling the schematic inset". The repository record
  (`direction/earth/v12-review-fixes-20261223.md`) says it "sat over the schematic inset". If the finding's own words
  are not on file elsewhere, use these; a frozen note cannot be edited.
- The V12 build (tag moved, not removed) would not meet v7's R-E7. `composite/shots-v12/shot-24.json` still has
  `"case_tag": "Today"`.

After this read, root applied its one wording suggestion to the version 7 note (the tag "sat over" the inset); that change was not re-read. Freezing waits for the owner's word.
