# Earth private master V13: independent review (24 December 2026)

Reviewer: a session that assembled neither V13 nor its clips. Basis: **decoded frames, the caption file, on-disk records
and meters only.** The reviewer cannot watch in real time or listen, so real-time picture and all sound judgement are
**UNTESTED**. This is not an acceptance of the film, a factual verification, a rights clearance or a release decision.
Zero spend; nothing was rebuilt.

Master: `production/audiovisual/earth-stops/master-v13/media/private-master-v13.mp4`, sha256
`b3065a0dca32c5748b5f4e5d3d9b0dfd968a8602b61cc869701a4ca8b2d12a59`, 13,323 frames, 555.125 s, 24 fps, 1920x1080.
Frame numbers below are master frames from 0. Contract: `prove/contract-v7.json`.

## Method

Every frame decoded once; 893 frames viewed as contact sheets, denser at cuts and labels; full-size frames for each
finding; 545 crops of the top-right corner between frames 0 and 13,058; loudness and silence meters; the caption file
compared word by word with `timing/timing-v7.json`; corner tags compared with the contract on a middle and a late frame
of every shot.

## Verdict

**Not ready.** One layout defect to fix (V13-01), 22 shots with no recorded independent clip acceptance (frame verdicts
below do not replace one), and V13 is built with unreviewed clips allowed (`release_master: false`). It pins contract
v6, and v7 is current. No high-severity picture defect found.

## Checks that pass on frames and meters

| check | result |
|---|---|
| Stills, black or blank frames, flashes, slates | none found (no still run of 2 s or more); large frame differences away from cuts are camera moves |
| Corner case tags, all 65 shots | match contract v7 (shot 24 none; shot 60 "In 2015"; credits card none) |
| Watermark over on-screen text | none in any crop; the mark is off in frames 1278-1383, 1718-1802, 10747-11082, 13059-13130, 13131-13322 |
| Figures on screen against the script | consistent (speeds, radii, Moon temperatures and day, 30,000 years with the Deguen and Lasbleis line, tides, satellites, energy, day length in 2015) |
| Shot 24 and shot 34 captions (R-E7, R-E8) | present and legible through the shot |
| Captions (`captions/earth-stops-v7.5.en.srt`, sha256 `cfa0a9c5...`) | 140 cues, 1,362 of 1,362 words equal to timing v7; start offset at most 0.2 s; two cues end 0.16 s early (cues 28, 127); at most 2 lines of 42 characters; at most 18.2 characters/s; no overlap; last cue ends 526.78 s |
| Loudness (R-C2) | integrated -14.2 LUFS, range 3.0 LU, true peak -2.2 dBTP, no clipped run |
| Music under narration (R-C3), short-term narration | pass on the mix 5 record (12.8 LU margin), not re-measured from the master |
| Length, motion, rendered Earth (R-D3, R-D1, R-D4) | 9:15; longest unchanged run 3.96 s; 38.3 % (build record) |
| End sequence | hold 12867-12914, next-film glimpse 12915-13058 (labelled AI-generated), approved logo video 13059-13130 (sha256 `443be73b...` equal), Like and Subscribe 13131-13322 |

Word error rate on the master (R-C1) was **not run**: UNTESTED.

## Defects

| id | severity | frames | what | precise fix |
|---|---|---|---|---|
| V13-01 | MEDIUM | 6989-7179 (shot 37) | The contract sentence about the outer core is set as 11 lines of 1 to 3 words and runs straight into the grey "rendered from satellite data, not a live view or a photograph" note with no gap, so the two read as one paragraph; it is tight on a phone. | Re-set the same words in at most 6 lines (column about 560 px at x 110, globe and inset moved right or scaled about 92 %), and leave a clear gap of at least one line (about 60 px) before the disclosure, or move the disclosure to the bottom centre. Wording unchanged. Local compositing only (`composite-master-v11/shot-37.mov` driver). |
| V13-02 | LOW | about 12688-12697 | The credits card fades in over shot 64 while "Today", "not at a standstill" and the disclosure are still visible; the longest credit line runs through the disclosure. | Fade shot 64's labels out over frames 12676-12686, before the card text starts; or start the card from a plain dark frame. |
| V13-03 | LOW | about 12540-12686 (shot 64) | The on-screen "braking ends when a day matches a lengthened month" omits the spoken "Left alone ... would end only". The text is the one contract v7 quotes, so it conforms; the qualification is only in voice and captions. | Optional: "left alone, braking ends only when a day matches a lengthened month". |
| V13-04 | LOW | 1158-1383 (shot 7) | The two-line disclosure box sits at y 800-938, where players draw soft captions. | Move the box to the upper left under the tag, or reduce it. UNTESTED on a player. |
| V13-05 | LOW | 864-899 (shot 5) | A white line is drawn across the globe with no label; its meaning is not clear. | Label it or remove it. |
| V13-06 | LOW | shot 56 | Two small dials (spin and year clock) carry no label. | Label each with one or two words. |
| V13-07 | LOW | shot 31, and grey notes generally | Grey disclosure notes are small at phone width; shot 31's are the smallest. | Raise to at least 40 px at 1080p where space allows. |
| V13-08 | LOW | shot 43 | "far side" label within about 32 px of the emblem (no overlap). | Move the label 40 px down. |
| V13-09 | LOW | shot 50 | "Kepler's third law" sits about 7 px under the corner tag. | Move it down 24 px. |
| V13-10 | LOW | 2400-2448 (shot 13) | Word-by-word reveal inside a full-size box leaves the first line off centre while it builds. | Cosmetic; left-align the box text. |

Observations, not defects:

- Total silences of 1.0 to 2.1 s (music stops too) at 31.9, 114.7, 172.0, 339.5, 441.7 and 526.6 s. A listener should
  judge them. The end sequence has its own music.
- "-178 C" and "+117 C" have no degree sign (the contract writes them so).
- The credits card is small by the owner's choice; full readable credits must therefore go in every description.

## Earlier findings

| finding | state |
|---|---|
| Emblem over the "Cloud time-lapse" box (V11/V12, shot 07) | FIXED (mark off 1278-1383) |
| Emblem over the eastward label (frames 1718-1802) | FIXED (mark off) |
| Emblem touching the card corner (shot 54) | FIXED (mark off 10747-11082) |
| Near-total silence in the last 10 s (V10) | FIXED on meters (end-sequence music runs) |
| Shot 37 text layout (V10: seven ragged lines) | REGRESSED (now 11 lines, V13-01) |
| Credits legibility on a phone | OPEN (owner's choice of size) |
| Human review of the captions (R-F1) | OPEN, UNTESTED |
| `rights/disclosure.json` said no generative picture model is used, though the end sequence shows an AI-generated next-film image | FIXED (sentence corrected and rights rows added, 24 December; no review or clearance) |

## Frame verdicts, the 22 shots with no clip acceptance

The sidecar lists shots 1, 3, 8, 16, 24, 28, 31, 36, 37, 42, 43, 45, 46, 49, 50, 56, 57, 59, 60, 62, 64, 65. These are
verdicts on decoded frames only. Movement and sound are UNTESTED for every one, so none of them is a clip acceptance by
itself for a row that asks for movement.

| shot | frames | verdict on frames |
|---|---|---|
| 1 | 0-250 | PASS |
| 3 | 358-578 | PASS |
| 8 | 1384-1617 | PASS |
| 16 | 2954-3315 | PASS |
| 24 | 5005-5092 | PASS |
| 28 | 5377-5509 | PASS |
| 31 | 5992-6065 | PASS, with V13-07 |
| 36 | 6830-6988 | PASS |
| **37** | 6989-7179 | **HOLD: V13-01** |
| 42 | 8021-8166 | PASS |
| 43 | 8167-8377 | PASS, with V13-08 |
| 45 | 8574-8840 | PASS |
| 46 | 8841-8955 | PASS |
| 49 | 9418-9651 | PASS |
| 50 | 9652-10013 | PASS, with V13-09 |
| 56 | 11299-11457 | PASS, with V13-06 |
| 57 | 11458-11539 | PASS |
| 59 | 11584-11652 | PASS |
| 60 | 11653-11958 | PASS |
| 62 | 12113-12252 | PASS |
| 64 | 12491-12686 | PASS, with V13-02 and V13-03 |
| 65 | 12687-12866 | PASS, with V13-02 (card size is the owner's choice) |

## What a V14 must change

1. Fix V13-01 (shot 37). Fix V13-02; V13-03 to V13-10 are optional and can ride along.
2. Re-pin `prove/contract-v7.json` in the build inputs (V13 pins v6).
3. Pin the current description, `release/description-youtube-v5.md` (V13 pins v2).
4. Record independent clip acceptances for the listed shots (including movement), then build without
   `--allow-unreviewed-clips`.
5. Keep sound, captions and the end sequence unchanged unless a listener asks otherwise; if any frame count changes,
   re-time the captions and chapters.
6. After the build: word-error check on the master, a viewing and listening pass in real time, then the release gate.

No generation is needed for any item above, so no money is needed for the picture fixes.
