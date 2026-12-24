# Earth, revision 2 (the "v17" clips): fix hand-off, 24 December 2026

Source: `full-master-review-4f2313eebf14-20261224.md`. State: **maker's build, nothing accepted**. No master was built (preflight only,
without `--build`), nothing was committed or pushed, nothing went to the private media store, no paid call was made. Frames were
sampled and measured; nobody watched or listened. Master v1 (`4f2313ee…`) is untouched: after the work its six pinned files matched
`prove/versions.json`, and nothing under `master-v15/` records, inputs or EDL was changed.

All paths below are under `production/audiovisual/earth-stops/` unless they start with `docs/`.

## 1. How revision 2 is laid out

- `master-v17/` (new): its own `run_master.py`, `merge_inputs.py`, `join_end.py`, `measure_rd4.py`, `apply_verdicts.py`,
  `release_build.sh`, `inputs/`, `edl/`, `records/`. Nothing it writes lands in `master-v15/`.
- Drivers: `master-v15/composite/rev_v17_*` and `master-v15/composite/specs/v17/` (new files only; no accepted file edited).
- New media: `media/composite-master-v17/`, `media/diagram-master-v17/` (with `sprites/`), `media/end-sequence-v8/`. The video and
  sprite files are git-ignored; each folder's `.media.json` lists them. They exist only in this container until they are pushed to
  the private store.

## 2. Per defect

The 21 clips are in `inputs/picture-fixes.json` of `master-v17` as **pending** rows.

| ID | What changed | Shot and file (under `media/`) | sha256 |
|---|---|---|---|
| D03 | Lit, modelled props (Blender, built from primitives; no photograph, no generator), a perspective ground and horizon glow, lit wind belts, a graded glass card. Words, cues, positions and motion as the accepted shots | 6 `diagram-master-v17/shot-06-finished.mp4` | `a046a63283502d7f580466af322481e1a0eab60fa731e4c9858a2c45af25477b` |
| D03 | as above | 9 `diagram-master-v17/shot-09-finished.mp4` | `66256bf7fee3ee57ec5a3ae70d9f66d2357f4ce6d483007f9d73015bb2b1ac77` |
| D03 | as above | 35 `diagram-master-v17/shot-35-finished.mp4` | `f9e6b11d1a99c082ff1953b660942d858e8a3a6b73b56373c2b02b441b4b41c0` |
| D03, D09, D10 | Card 26 px lower so the emblem stays on (its mark-off row 10747-11082 removed); "air", "sea", "core" at cap 49 px (was 30) | 54 `composite-master-v17/shot-54.mov` | `e4fa9a257f8b53d0210fe03c90f2a7d7f917149c83e72c283fffd55bb742f282` |
| D04 | The three small Earths stand dimmed from the first frame and light on their cues | 4 `composite-master-v17/shot-04.mov` | `fa2b079d02db477e9ba130cc875b0238c5cd7026916a3e9b274196c71fd14886` |
| D05 | A faint dashed parallel under each eastward arrow. The arrows already followed their latitude; the line lets that be seen | 1 `composite-master-v17/shot-01.mov` | `f8fbee55f99d5d415b60ace3dd842c2c6de1133e2ab007cea453d5c9c5ff5627` |
| D05 | as above | 2 `composite-master-v17/shot-02.mov` | `2a691559e5922cd3678ec5df65ef0cbc56291dce2aacc12a3d1c051ea735cc54` |
| D07 | "-178 °C", "+117 °C" | 30 `diagram-master-v17/shot-30-finished.mp4` | `7474f631983e4e6f14f03716bca55be938add336186fccd88484fbe05ccb62ea` |
| D08 | Globe 300 → 270 px radius and 30 px right, inside title-safe | 51 `diagram-master-v17/shot-51-finished.mp4` | `ac622e9c5cdbb0648382361d4e593bbc75b35f76f61e0cfd367936a69ae293ab` |
| D08 | A turning Earth under the two sentences, coming to rest | 52 `diagram-master-v17/shot-52-finished.mp4` | `fb35a0331080443f8bd41e946b57418e7fc6827694e103636f230c3a6593364f` |
| D11 | Credits card: see section 4 | 65 `composite-master-v17/shot-65-finished.mp4` | `2440c97491b54b9bec384623d4d0b7d96ada7880f154269c6f250b84179841a2` |
| D11 | End sequence v8: it holds the new card; "Picture from the next film" at 58 px. Sound copied packet for packet from v7 (decoded sound identical) | `end-sequence-v8/earth-end-sequence-v8.mp4` | `242ef6ca0740bfd5671cff64c4dc52b60739e74ef95aeb30d03997b912b99dee` |
| D12 | "The sea and the Moon" on its own panel; the ring passes behind it | 43 `composite-master-v17/shot-43.mov` (also D18) | `61e94ce1f882252a1e2af932a763089036447893ec30d53a726a537c07ae683c` |
| D13 | "view from a point 400 km above 5° N, held still"; register row F-46 and arithmetic A2.23 | 23 `composite-master-v17/shot-23.mov` | `d9d37574488c6050e7187b495667cf52b33cb21a0436dd05bf48ff204b040867` |
| D13 | as above | 56 `composite-master-v17/shot-56.mov` | `57c1c12375adb888fc4cbfa6830e55da0bd7f678e082fd413eeaf441586728d4` |
| D15 | Signed scale with an unlettered tick at −0.25 ms and a dotted line at that height under the 2020-2025 group, which stands apart from the 2015 bar at the same scale; "2015" moved 58 px right, still under its bar. 0-3 ms axis and 1.3 ms bar kept, no tiny bar enlarged (2020 is still not drawn as an amount). Measured: tag "In 2015" on all 306 frames; source line from frame 75 to the last; "2015" mark from frame 11 to the last, so with its bar throughout; both year labels legible in a still at 480×270 | 60 `diagram-master-v17/shot-60-finished.mp4` | `0e12f01db015dc44faec4d6ce94b74ee5545beb7d2d9cb82858d6849a0ff04cc` |
| D16 | "about a third of a per cent" | 12 `diagram-master-v17/shot-12-finished.mp4` | `533f82e6bae0d439bdd58b40f37f9d39e655454b5859b36a02717f9771ed133c` |
| D17 | The panel grows to each new line over 0.33 s | 13 `composite-master-v17/shot-13.mov` | `dc87a3f0b84827cc12723c2ccb63bb0a467b022ddd78a16d00198f87aa2a982c` |
| D17 | as above | 29 `composite-master-v17/shot-29.mov` | `96d50f3211c73c771cda76f442a552a01afa5c90dc754b33b6fc338b0ed00ffd` |
| D18 | Credit block 45 px lower, clear of the Sun arrow | 26 `composite-master-v17/shot-26.mov` | `d16a0b6aa45db9bd7036ff362dcf9a8205f46c628878eeb474c67ec31f0f2caf` |
| D18 | "electric currents" leader 12 px further from "schematic, not to scale" | 37 `composite-master-v17/shot-37.mov` | `55e11335f75336b15553d312fa865beed1605d0597413ff56f95cc72cb7925ca` |
| D18 | "far side" leader ends on the arc instead of crossing the globe (shot 43 above); the lone wedge glyph before "exaggerated" removed | 48 `diagram-master-v17/shot-48-finished.mp4` | `2b1d2a14f44345649efafee45985dc06a624760871a65da3665635adadcd9db2` |
| D21 | `derived-night-soft-v15` dated 2026-12-24 from git history (commit 603ad34c) | `rights/assets.json` | |

Driver records: the manifests of shots 6, 9, 12, 30, 35, 48, 51 and 52 name an earlier state of `rev_v17_diagrams.py` (later edits
touched only shot 60 and, before them, 48, 51, 52). Stills from the current driver match those eight clips after a 4:2:0 round
trip (43.6 to 46.4 dB, at most 0.02 per cent of pixels differing by more than 24 levels); they were not re-rendered.
`rev_v17_2356.py` got a stricter guard after shots 23 and 56 were built (it now wraps the v16 spec once and accepts only the old
caption as input); `--check` passes for both layouts with the current file, shot 56 with the same printed note as before (the
wrapped-statement exception (b)). No plate was made again.

## 3. Not fixed

- **D06** (silence before the end music): audio may not change in this round.
- **D14** (streaks in the thin cloud): needs a change to the composite itself; recorded only.
- **D19** ("hovering" struck through): contract v11 es11 asks for exactly that.
- **D01, D02, D20**: rights evidence, the model video review of the final file and the release pack; not picture clips.
- **D21, second half** (altered-content decision logged without the policy text read): it is in `decisions.jsonl`, not edited here.

## 4. Credits card (D11): what it can and cannot do

- Every earlier credit line is kept word for word. One is added: "Night lights: NASA Earth Observatory image by Robert Simmon,
  using Suomi NPP VIIRS data provided courtesy of Chris Elvidge (NOAA National Geophysical Data Center)." It is the credit printed
  on NASA's record page of the file (`night-lights-2012-map-79765`), which links the exact file in the rights row. The capture is
  `production/audiovisual/compliance/.local/snapshots/sha256/bbccf37dc5d4b1191d52c89ee11b4975d304ec5ebba7228b244ac94cd66824f1`
  (private, git-ignored).
- Credits at 48 px under a 68 px heading (the owner asked for smaller type on this card), heavier strokes, on a translucent panel
  (0.80, top at y 178) through which the drifting collage is seen. Worst contrast 10.13 (the driver's check); legible in a still
  reduced to 390 px wide.
- **Reading time is a limit, and the card is not fully readable in it.** Measured on the decoded frames, the text stands at 95 per
  cent or more of its plateau brightness from card frame 19 to 227 (the last 48 are the end sequence's hold): 209 frames, 8.7 s,
  the same in v1 and v2. v1: 64 words, about 440 words a minute. v2: 88 words (the added night-lights credit), about 610 words a
  minute. No frame count, sound or caption was changed and no credit moved or dropped. The full references belong in the
  description.
- Release description (next version): add the night-lights line above. Existing descriptions were not edited.

## 5. Records

- `rights/assets.json`: D21 date; `render-earth-views` now says which plates and which night source each use has (night lights only in
  PL-9 and PL-10; the older Commons picture only in masters up to V14; V15 on, the two NASA 2012 plate rows; the shot 65 card holds no
  Commons night lights), history kept; in the notes of `derived-night-soft-v15` the stale input digest `861772eb…` is now
  `542e00fb…`, the sha256 of row `derived-night-3840-v15` (checked: `derive_night_soft.py` on that file gives the soft map byte for
  byte). No PASS, commercial_use or clearance field changed. No current record binds the file's hash, so nothing was rebound
  (`rights/rights-evidence-20261223.json` names the file as it was on 23 December and stays so).
- `docs/media-studio/flagship/earth-stops/sources.md`: pass 15, row F-46 and arithmetic A2.23 (401.8 km, 4.999974° N from
  `render/shots/pl-07.json`; a chosen virtual viewpoint, not telemetry). `check-script-v7.7.py` passes.
  `direction/earth/fact-disposition-v7.7-20261224.md` names the file's earlier sha256; no row it rules on changed.
- Shot 60's six values were checked against the Delta T figures in A2.22: 2015 +1.256; 2020 -0.005, 2021 -0.178, 2022 -0.248,
  2023 -0.079, 2024 -0.102, 2025 -0.076 ms. The spec's two-decimal values are these rounded (at most 0.3 px); no value changed.

## 6. For the reviewer and the principal: where the picture now meets contract v11's words differently

1. es rows quote "view from a point 400 km above 5 N, held still", "-178 C" / "+117 C" and "about a third of a percent" (the
   contract writes "per cent" elsewhere and uses no degree sign). The screen now has "5° N", "°C" and "per cent". Another wording
   offered for D13 ("Fixed viewpoint about …") was not used, because the contract quotes the caption; removing the figure was not
   open for the same reason. `limbshots.py` is not edited; the v17 driver sets its caption constant in process, so the engine's
   equality check still holds for shots 23 and 56.
2. es15 lists five credit lines word for word; all five are there, plus the sixth.
3. es14 bars "any figure on screen that is not listed": the "−0.25" lettering was removed after the review; the unlettered stub
   and dotted line remain.
4. es14 asks for the tag "In 2015" on every frame of shot 60, so it was **not** removed when the 2020-2025 bars appear (the
   request to clear it was withdrawn). No tag was removed or cleared anywhere in this revision.

## 7. Preflight and release checks

**After the independent review** (`release-clips-review-v17-20261224.md`) shots 6 (cube stands on its shadow), 13 (the panel
finishes growing before the words fade in; inside it on every frame by the geometry), 60 (no "−0.25" lettering), 65 (48 px card)
and end sequence v8 were built again; the other 17 clips were not touched. The preflight below ran on the files before that
rebuild and **was not run again** (so the edit list and its sha256 below are the earlier build's); the pins (end sequence,
`SHOT65`) are updated to the new files.

Run: `master-v17/run_master.py` without `--build`, exit 0.

- EDL `master-v17/edl/edl-v17-master.json` (sha256 `ea499ee339739734c186e723d1e0c1c3547746f4bb7e675bff20fac195f13c08`):
  65 ready; 0 missing, stale or ambiguous. Film 12,867 frames + end sequence 456 = 13,323 frames, 555.125 s, as v1.
- film-check assembly: LR-032, LR-033, LR-035, LR-036 pass (LR-034 not run: its inputs are not given). Watermark-over-text runs: 0.
  Emblem off only at 1278-1383 (shot 07) and in the end sequence; v1's gap 10747-11082 (shot 54) is gone.
- Sound: -14.1 LUFS, -1.9 dBTP, the known silence at 526.63-528.63 s (D06). Its decoded sha256 is
  `60b38ca0f903cd6f1bcbdaa638f702d8f0cf07db2ab09a2cc82564ea3e157a3f`, the same as v1's. Captions file unchanged (v7.6).
- R-D4 (moving footage): the counted shots (composite lane) have the same counted frames as in v1, so it stands at 36.08 per cent
  by frame and 35.44 per cent by whole shots (minimum 35).

- Release checks. `master-v15/run_master.py` (lines 202-205) replaced `check_master.sidecar_refusal` with a function that refuses
  nothing, wrote `release_master: false` into the report (line 208), and `master-v15/join_end.py` (line 100) forced the sidecar to
  `release_master: false`. So the private master's technical checks passed **with the sidecar refusal switched off**; run unmodified on
  `private-master-v15.mp4` it refuses the file.
- `master-v17/run_master.py` runs `check_master.py` as it stands on the real sidecar, and `join_end.py` keeps the assembler's own
  statement, lowering it only when the end sequence has no recorded acceptance. While clips are pending (the command carries
  `--allow-unreviewed-clips`) and end sequence v8 is unaccepted, a v2 build will be written and then **refused by check_master**. That
  is intended; the preflight does not reach this step.

## 8. What a program could check from now on

- D07, D16: a lint over every on-screen string: a number followed by a bare C, N, S, E or W; two spellings of "per cent" on screen.
- D09: the emblem going off and on inside one shot without a recorded reason.
- D10, D11: the smallest cap height of each text at 390 px wide; words on a card divided by its seconds.
- D12, D18: a line or glow crossing a text box; two text or leader boxes closer than a minimum.
- D15: chart values on the far side of zero with no tick there.
- D17: a panel edge jumping more than a few pixels between two frames.
- D21 and the digest slip: a rights row without a date; a 64-digit digest in a row's notes that matches no row or file.
- D13: a number on screen with no register row (needs the label list of every clip).
- D06 (silence over 1 s) and D20 (thumbnail hashes against files) are already measurable.
