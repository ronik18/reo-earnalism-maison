# Earth: corrections after the master v8 review (9b73a0cfa843), 22 December 2026
Maker's change list; nothing here is accepted. No master was built, no frozen contract or earlier record edited,
no narration, sound or timing changed, no paid or network call. Model: claude-sonnet-5-6.
Paths are under `production/audiovisual/earth-stops/` unless they begin with `docs/`.

## Fixed
**V8-01 (shot 36).** Cause: the shot spec had two plate segments, PL-6 (lit Arctic) then, on the word "without"
(frame 87), PL-5 (near-black night side). Fix: one PL-6 view for all 159 frames, same push 1.00 to 1.04; the
"night side lightened" line goes with its plate. The builder's check passes, 0 differing pixels away from overlays.
Frame difference (480x270 grey, 0 to 255): old largest 24.73 at frame 87; new largest 0.26, none above 1.
The cut into shot 37 steps +18 in mean luma (was +35, by the earlier record's figure for shot 37's first frame).
This also removes the 4:48 half of E19. The blinking ring at the question is unchanged.

| File | sha256 |
|---|---|
| `media/composite-master-v8-fv1/shot-36.mov` (local, not uploaded) | `1becde27cecde0833494703d73c58f0ed1f850d3b38fc6d557953fb6e9ab223a` |
| `media/composite-master-v8-fv1/shot-36.record.json` | `2f189fcde03cd1fbdbf36de7a456d81e6402d99a3c1f14b4fcac795d760e2056` |
| `docs/media-studio/render/composite/shots-v7/v9/shot-36.json` | `2baf3a5a99d1a42d40c8593d73b7aa49964ef74411c33dc41988d3b8a3a1a705` |
| `docs/media-studio/render/composite/rev10_36.py` | `3641514051c4146ce04a05faa47069720cd551b120b80e2869efa621e513bc14` |

**V8-02, V8-06, S-03 (captions v7.2).** No word added, dropped or changed (the maker script refuses it).

| File | sha256 |
|---|---|
| `captions/earth-stops-v7.2.en.srt` | `e2238d9a2d06cbb1d444d2837b3d3f545ae4cb574a9a72557657880f55f69345` |
| `captions/earth-stops-v7.2.en.vtt` | `bc7f775779ebc9b10c34c6dc075488604ee97c6b71c4348015ed8c9f443871a5` |
| `captions/make_captions_v72.py` | `5be2f6e96c3846a20b3f6cce36556b7877e9cc58a4910b8b7c8ff444295118c0` |

- Measure: energy onset on narration master v7 (5 ms windows) for cues after a pause; an offline recogniser's
  word time (Parakeet, its -0.08 s median bias removed) for the rest. Cue 1 was checked by onset (0.05 s).
- Starts off the voice by more than 0.2 s: **v7.1: 3 of 135** (cues 47, 67, 100, each 0.30 s early);
  **v7.2: 0 of 135**. 97 cues (v7.1) and 101 (v7.2) rest on the onset; the rest only on the recogniser.
  Without the bias removed the recogniser alone shows three cues about 0.2 s late (62, 63, 105, -0.20 to -0.24).
- `check_captions.py --version 7` passes on v7.2 (135 cues, start and end within 200 ms of timing v7).
- Cost: fastest cue 18.5 characters a second (was 18.1); 10 cues exceed 17 (was 7), all where the speech is faster.
- Re-broken at 0:48, 1:48, 6:13, 6:20, 6:34, 7:45 and 7:51. One pair (old cues 85, 86) is merged to keep 135.
- Not in any master: the next builder must name v7.2, and shot 36 needs an independent clip acceptance first.

## Triage of the other open findings
**Fixable now, deterministic, not done** (each needs a clip re-render and its own retest):
| Ids | Work |
|---|---|
| V8-05 | Shot 37 flow that runs continuously with no visible wrap |
| V8-07 | First element already present at 0:37.5, 3:44.0, 5:21.9, 7:13.2, 8:00.8 |
| V8-09, M-07, M-06 | Raise shot 60's source note and close its note gap; widen shot 46's box, drop the comma |
| M-08, M-09, M-12 | Shorten the far-side leader; move "not to scale" off the glow; enlarge shots 49 and 50 |
| E19 (3:52, shot 29) | Hold one view or dissolve, once the second view's purpose is confirmed |
| E20, E21, E22, N-4 | Arrow and line order, "45°", one spin arrow, earlier chart rows, label fade over the card |
| P-03 to P-07 | Shot 07 panel size and place, arrow removal, label timing and wording, joined panels |
| RV-22, 27 to 30, 32, 34 | Spacing, leader end, label pitch, lighter flow marks, gap mark, longer hold |

**Needs a creative decision** (root or owner; some need a new contract version):
| Ids | Question |
|---|---|
| V8-03 | Add "today's continents" on shot 17 (on-screen wording) |
| V8-04 | One grain level throughout, or none |
| M-11, M-13, RV-15, RV-33 | Corner tags and paired lines the contract fixes or forbids |
| E3, E6R-19, RV-03, RV-04, RV-05, RV-07 | Field-passage labels, order and palette; contract forbids field lines |
| E9, E12, E13, E14, RV-12, RV-25 | Struck line, text load, bus beat, Sun path, card reading time |
| RV-06, RV-11, RV-19, RV-31 | Time-lapse and disclosure labels, frozen clouds, the 2020 tick with no bar |

**Needs new material:**
| Ids | Material |
|---|---|
| V8-08 | A smoothed, mended sea-ice mask and new plate |
| E11, P-02, S-01, S-02 | Shot 05 rebuilt on the same cloud map as shot 07 |
| E15 | A second reviewed Arctic (or other) plate; medium, holds visual fidelity at its floor |
| E23, RV-08 | A Moon element in shot 64; a cooler mantle texture |

**Needs a person** (hearing, real-time viewing or release checks):
| Ids | What |
|---|---|
| M-04, M-05 | The silent ending and the drop-outs |
| M-10, P-01, N-5, E17, E18 | Brightness jumps, edge speckle, near-still card, sliding photographs (distance not measured) |
| RV-09, 10, 18, 26, E6R-02 to 15, 18 | Untested without sound or normal-speed playback |
| R-F1 | Human review of captions and a real phone check (V8-09) |

RV-14, 17, 23 and 24 concern a variant that is not in the master. The open rights and source rows
(R-E1, R-E2, R-A3) are evidence work outside this change list.

## After the retest (v9-retest-20261222.md): captions v7.3
N9-1: cues 85 and 86 restored (136 cues). Cue 63 starts 0.08 s earlier and cue 62 ends 0.08 s earlier. No word changed.
Starts over 0.2 s off the voice by onset or bias-corrected recogniser: 0 (cue 1 checked by onset, 0.05 s).
`check_captions.py --version 7` reports one problem, expected: 136 cues where its generator derives 135; no other.
Shot 36's plate is now named in `docs/media-studio/flagship/earth-stops/direction-manifest-v4-amendment-12-20261222.md`.
The next builder names v7.3, not v7.2.

| File | sha256 |
|---|---|
| `captions/earth-stops-v7.3.en.srt` | `228a4c1848842f8e43732d6cd14306b9bca1923380304f00c47e1f6c72b715de` |
| `captions/earth-stops-v7.3.en.vtt` | `3a23fd58a8944ef7ead82fcd2510b59623f8b6270d76a029d2ea988ae1690d87` |
| `captions/make_captions_v73.py` | `e8b48c77cc7b88423df74f3778136be90a74a59ee59b2ce4f7db2fd6fdf609be` |
