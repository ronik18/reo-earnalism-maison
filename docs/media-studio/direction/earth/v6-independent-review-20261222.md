# Earth flagship, v6 corrections: independent review (22 December 2026)

Reviewer: a model session that made none of the material below (no script line, take, join, shot spec, caption,
timing file, contract text or ledger row). Advice only. It accepts nothing, clears no right and is not a listen: every
statement about sound is a measurement of the file. No paid call was made (no Gemini, no ElevenLabs, no GPU). No
existing file was edited; this file is the only thing written.

Read at repository commit `ca0aa675` (the v6 files arrived in `54a070bf`). The maker-side record
`science-corrections-review-20261222.md` was read last, after the four parts below had been judged.

| Part | Verdict | Open findings |
|---|---|---|
| 1. Science, first hand | **PASS WITH FIXES** | 2 medium, 3 low |
| 2. Script and contract consistency | **PASS WITH FIXES** | 3 medium, 2 low |
| 3. Audio, by measurement only | **PASS WITH FIXES** on what a meter can read; **INSUFFICIENT EVIDENCE** on everything only a listener can judge | 2 medium, 3 low |
| 4. Timing and captions | **PASS WITH FIXES** | 1 medium, 3 low |

No high finding. **Neither sentence needs a wording change for accuracy.** One optional improvement of the day-length
line (a clause on the years after 2015, which the fact check itself preferred) would be the owner's choice, not a
correction: see E6R-01.

Files judged, by sha256: script v7.6 `6077ff24…0e532`; contract v5 draft `9d314a45…0f05`; timing v6 `5319d4d1…0152`;
captions v6 srt `1b5407f7…563d` and vtt `265a3665…9388`; master record `41a224a8…463a`; pickups record
`6b3dc7f7…add0`; narration master v6 audio `78e6b314383a3361822418d019f37b45c971b1509bb53b74cb290c387278e056`
(hashed here from the local copy); shot specs v6: 37 `184c00fe…feae`, 38 `dc7feab8…9402`, 60 `fea0350e…3e58`;
maker-side science record `11340a12…c93f`.

---

## Part 1. Science, first hand

### What was opened, and how

WebFetch could not resolve the three owner-allowed hosts (its resolver is not the session's). The same hosts, and only
those plus hosts already cited in `sources.md`, were read with a plain HTTPS request through the session's own proxy.
All reads: 22 December 2026, about 07:31 to 07:33 UTC.

| Page | Result | sha256 of the bytes read |
|---|---|---|
| `https://maia.usno.navy.mil/ser7/deltat.data` | read, 13,545 bytes | `7396fcfdad33856b5242f288887678d75f3803494fa79394bc02f37eb99efc1e` (equals the hash in row F-42) |
| `https://maia.usno.navy.mil/products/deltaT` | read | `84f628aad079a808dcc37511f8b9e5767fed67206334d3e09954f762854bbf37` |
| `https://maia.usno.navy.mil/ser7/finals2000A.data` | read, 2,480,096 bytes | `1b8bb5d91334cde71670e7f2e7e64a25f3714028679b301b2b98dc039fea03e0` |
| `https://maia.usno.navy.mil/ser7/historic_deltat.data` | read | `9f43514119060601a00624a5d9287a91b0b1f5e12bec5209bbabda90b392b70b` |
| NASA Science, "Earth's Magnetosphere: Protecting Our Planet from Harmful Space Energy" (3 August 2021, updated 23 October 2024), `https://science.nasa.gov/science-research/earth-science/earths-magnetosphere-protecting-our-planet-from-harmful-space-energy/` | read | `54a50ccf3006778f22159172b357acd1958eff749a6e40d619eaf6a52cdc6158` |
| NASA, "NASA Researchers Track Slowly Splitting 'Dent' in Earth's Magnetic Field" (17 August 2020), `https://www.nasa.gov/missions/icon/nasa-researchers-track-slowly-splitting-dent-in-earths-magnetic-field/` | read | `f0d5ea1eee3d1ea96dfeb95c2402f433b93f6b22b9f3eed155649220777931ea` |
| Deguen and Lasbleis, lecture notes, `https://arxiv.org/pdf/1905.10416` (rows F-19.2, F-34) | read | `9fd4d74885be4e2938d8f5a35ad86ae4bf9d6c8b600c94933315009c1f06c63a` |
| `https://www.usgs.gov/faqs/how-does-earths-core-generate-magnetic-field` | **unreachable** (the site answered 403) | none |
| `https://www.noaa.gov/jetstream/atmosphere/earths-magnetic-field` | **not read** (404; the address was this reviewer's guess, and no other was tried) | none |

Not tried, because the hosts are not allowed: the IERS C04 series at its own data centre, and the pages of geomagnetic
data centres that give a percentage for the core's share of the field. **No first-hand percentage for "most" was
read.**

### Sentence at 08:03: "In 2015 the average day was about 1.3 milliseconds longer than 86,400 seconds."

Verdict of this read: **SUPPORTED**.

- Rows 504 and 516 of the Delta T file read ` 2015  1  1  67.6439` and ` 2016  1  1  68.1024`.
  (68.1024 − 67.6439) × 1000 ÷ 365 = **1.2562 ms**, as arithmetic A2.21 has it.
- The product page defines the quantity: "the difference between time determined from the Earth's rotation and a more
  uniform time scale, such as Ephemeris Time or Terrestrial Time." It adds that the monthly files are "of lower
  precision than the daily updated Earth Orientation Parameter files".
- Independent product, same institution: the mean of the 365 daily length-of-day values for 2015 in `finals2000A.data`
  is **1.2549 ms**. Both routes round to 1.3. "About two" would not have been a fair rounding.
- The leap second of 30 June 2015 does not enter, because Delta T is counted from Terrestrial Time.
- "The average day" is a fair plain form of "mean excess of the length of day over the year".
- Dropping "not exactly 86,400 seconds since around 1820" is right. In the historic file the length of day derived
  from successive rows is at or below zero in 117 of the 331 half-year steps from 1820 to 1984 (for example −0.48 ms at
  1820.0 and about −3.3 ms in 1867), and the annual mean was at or below zero in every year from 2020 to 2025.

Annual mean excess from the same file (ms): 2010 0.70, 2011 0.76, 2012 0.83, 2013 1.03, 2014 0.99, **2015 1.26**,
2016 1.34, 2017 1.03, 2018 0.69, 2019 0.39, 2020 −0.005, 2021 −0.18, 2022 −0.25, 2023 −0.08, 2024 −0.10, 2025 −0.08.

### Sentence at 04:51: "Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field."

Verdict of this read: **SUPPORTED**; the sentence says no more than the quoted words.

- "most": the second NASA page says "Regions outside of the solid Earth also contribute to the observed magnetic
  field" and then "the bulk of the field comes from the core." The first says "Nearly all of Earth's geomagnetic field
  originates in the fluid outer core." "Most" is correct and the cautious word. The lecture notes agree in kind: the
  crust's field dominates only above spherical-harmonic degree 13.
- "flowing … drives electric currents": first page, "As this roiling mass of metal moves around, it generates
  electrical currents hundreds of miles wide"; second page, "These churning metals act like a massive generator, called
  the geodynamo, creating electric currents that produce the magnetic field."
- "Liquid iron": the first page names the outer core as "composed of molten iron and nickel". A fair short form.
- The next sentence ("Rotation also helps organise the liquid iron into columns along the axis.") is carried by the
  same page: the metals "swirl in whirlpools driven by Earth's rotation" and are "organized into rolls by the Coriolis
  force".

Attack on "drives": taken alone it reads one way, flow then currents. Physically the flow induces currents only because
a field is already there, and the currents keep that field up: a loop. The lecture notes say so: "the motion of the
conducting material into the seed magnetic field produces electric currents", and "the induced electric currents can
maintain the geomagnetic field." NASA's own wording makes the same simplification, the sentence does not say how the
field began, and two sentences later the film itself removes the motion. It stands; see E6R-04.

### Findings

**E6R-01, medium. 2015 is a peak year, not a typical or a present one, and nothing tells the viewer.**
Where: sentence at 08:03 (S73 in the script's numbering); shot 60 spec (`docs/media-studio/render/vector/shots-v6/shot-60.json`:
case tag "Today", bar label "about 1.3 ms", mark "2015").
Evidence: the table above. 2015 and 2016 are the highest annual means of the last fifteen years; the mean has been at
or below 86,400 s in every year from 2020 to 2025. The sentence is true as spoken, but a viewer in 2027 who sees
"Today" beside a 2015 bar can take 1.3 ms as the present excess. The maker-side fact check saw the same thing: it
recommended the longer line with "but in several years since then it has averaged slightly shorter than that" and
named the short line the fallback, while the choice recorded as the owner's reads "Short line (Recommended)".
Smallest fix, no re-recording: (a) keep the mark "2015" attached to the bar for as long as the bar is on screen, never
only the case tag; (b) add one plain sentence to the description and to row F-42: annual averages vary, and from 2020
to 2025 the average day was slightly shorter than 86,400 s; (c) record in the title's decisions why the short line was
put to the owner as the recommended one, or that the later years were shown with the question. A wording change is
**not required**; the fuller line would be an improvement that only the owner can choose.

**E6R-02, medium. Row R-A3 is not yet met for the 2015 figure: one institution, no recorded exception.**
Where: `sources.md` row F-42; contract v5 row R-A3 ("two independent sources, or one NASA, NIST or NOAA reference
constant, or a recorded exception approved by the principal").
Evidence: F-42 says itself that the US Naval Observatory is one institution and not in that list; its only cross-check
is second-hand (a redistributed package). No exception is recorded.
Smallest fix: either a ledger row for the IERS C04 series, honestly labelled as read through the redistributed package
with the file hash the fact check recorded, or the principal's recorded exception. Replace the second-hand sentence in
F-42 with the first-hand daily-series figure above (1.2549 ms, `finals2000A.data`, hash above), stating that it is a
second product of the same institution and not a second lineage.

**E6R-03, low. Row F-43 lacks page hashes, does not say which page carries which quote, and does not quote the best
words for "most".**
Fix: page (a) carries "Nearly all…", "As this roiling mass…", the whirlpools and the rolls; page (b) carries "These
churning metals…" and "the bulk of the field comes from the core." Add that last quote and the two hashes above.

**E6R-04, low. "drives electric currents" is a one-way short form of a loop.**
Fix: none in speech. Add one line to F-43 or F-19.2 with the lecture notes' two sentences quoted above, so the
register shows the step. Shot 37's order (flow, currents, field) is right as teaching; no picture should claim the
flow alone starts the field.

**E6R-05, low. `sources.md` still titles itself "(passes 1 to 9 …)" although pass 11 is in it.** Fix: the title.

---

## Part 2. Script and contract consistency

Checked: word-level difference of `script-v7.6.md` against `script-v7.5.md` (only the two sentences, the header, the
status cells, change rows C38 and C39 and the count block differ; 1,359 words become 1,349; S 17 to 16, D 22 to 23);
the two reading copies differ only in header and the two sentences; `check-script-v7.6.py` exits 0 with "problems:
none"; `prove/compare_contract_v4_v5.py` exits 0 ("scorecard, gates, budget and rejection criteria: ALL EQUAL", 38
rows identical, 6 fields differ only in the script binding, scenes es09 and es14 changed). No pass mark changed. The
one thing removed from required content (the "since around 1820" mark) is removed because it is false, and is now
forbidden instead; that is not a loosening. Rows F-19.2, F-19.3 and F-34 are unchanged since the v4 freeze, so R-E6
keeps its ground. The change record and the reopen list (`contract-v5-reopens-20261222.md`) are candid and nearly
complete; what follows is what they miss or what is still only a promise.

**E6R-06, medium. The record cited as "the independent fact check … COMPLETE" was written by the party that drafted
the adopted field-origin line.**
Where: status cell of `script-v7.6.md`; contract v5 note for version 5; `OWNER_AMENDMENTS_20261222.md` section X note.
Evidence: `science-corrections-review-20261222.md` is independent of the outside packet it examined, but the line the
owner chose is recorded as the "Reviewer's line", its R2, and the short day-length line is its R1-short. The same
record then declares the factual verification of both complete. Under the sprint's rule a maker does not approve their
own output, and R-A7 asks for a reviewer "who is not the author".
Smallest fix: say in those three places "fact check by the drafter of the line", and bind the independent read
separately. This review can serve as that read **for the two sentences only**: both SUPPORTED at first hand (part 1).
The R-A7 read of the whole final narration and the R-A5 read of the two sections on script v7.6 stay owed, as the
script's own status cell says.

**E6R-07, medium. The release files still describe the old film.**
Where: `release/description-youtube-v1.md`, `release/source-labels-v1.json`, `release/chapters-v1.json`.
Evidence: built from script v7.5 and timing v5. Shot 60 now prints "full reference in the description", and the
description holds no credit for the Delta T series; it still lists F-18.5 and F-23 for sentences no longer spoken;
the chapters end at 8:55.6 while master v6 is 8:52.5. The reopen list names this (its section 10) but nothing is done.
Fix: regenerate the three at script v7.6 and timing v6 before any release read; R-F3 and R-E5 are measured on them.

**E6R-08, medium. `rights/script-clearance.json` still shows factual verification PASS, bound to script v7.5.**
Evidence: the file names `script-v7.5.md` and its hash, status PASS of 18 December; no v7.6 record exists; the reopen
is written in the reopen list, in `sources.md` and in the standing rules, not where the release gate reads. The gate
hashes the script the clearance names, and that file is unchanged on disk, so the stale record still verifies on its
own. Whether another binding (the narration hash over script and takes) would stop a v7.6 master was **not traced**.
Fix: a v7.6 clearance record bound to `6077ff24…0e532`, with factual verification on HOLD until the independent reads
of E6R-06 are recorded, the other four decisions carried as they stand.

**E6R-09, low. Sound cues still name the old figures.** `sound/cue-sheet-v4.md` and `sound/retime_cues.py` (line 156)
carry ticks for "about 2 ms" and "since around 1820" (reopen list, section 9). Fix with the mix's next version.

**E6R-10, low. Stamps typed ahead of the clock.** The eight v6 entries of `timing/timing-overrides-v6.json` carry
`2026-12-22T07:30Z`, later than the commit that contains the file (06:41:51 UTC) and than the decision row that cites
its hash. Fix: true times in the next version, recorded as a correction.

---

## Part 3. Audio, by measurement only

**This part is not a listen.** Nobody has yet heard the two pickups, the joined passages or master v6 as a person
hears them. A meter cannot judge: whether "one point three" is heard cleanly and as a figure, pronunciation (R-C4),
whether the two sentences sound like the same narrator in the same sitting, emphasis and feeling, whether the slower
field sentence sounds deliberate or dragged, and whether the gaps feel natural. Those need a person, and the paid
model review prepared at the end of this file is an aid to that, not a substitute.

### Measured on the master (48 kHz, 24-bit, mono)

| Check | Result |
|---|---|
| Length | 25,558,000 samples = 532.458 s = 12,779 frames at 24 fps: as recorded |
| Loudness, peak | integrated −24.7 LUFS, range 4.0 LU, true peak −1.3 dBTP (ffmpeg ebur128): as recorded |
| Ten unchanged passages against master v5 | sample-identical inside every passage (largest difference 0) |
| Clicks at the four joins (291.389, 299.069, 485.647, 493.967 s) | none: all four lie in silence, peak within ±20 ms at most −83 dBFS, largest sample step about 3e-5 |
| Clicks at the 24 passage edges | none above the noise; the one larger step (7e-3, start of passage 6) is that take's first word beginning at once, in a passage whose samples equal master v5 |
| Gaps around the new sentences | field line 0.60 s before, 0.56 s after; day-length line 0.51 s before, 0.45 s after; the passages' own sentence gaps run 0.25 to 0.72 s |
| Loudness of each new sentence against its neighbours (K-weighted) | field line +0.6 and +0.4 LU; day-length line +0.3 and +0.4 LU: inside ±1 LU |
| Median pitch against neighbours | field line +0.1 and −1.3 semitones; day-length line +1.9 and −0.8; unchanged neighbours differ from one another by up to 2.9 |
| Long-term spectrum against neighbours | correlation 0.93 to 0.97, shape difference 2.1 to 3.2 dB against 1.9 to 3.7 dB between unchanged sentences; bandwidth about 15.5 kHz throughout |
| Silences inside the new sentences | none of 0.10 s or more inside the day-length line; one of 0.14 s at the comma of the field line |
| Room tone, twelve fills | no repetition: largest self-correlation at lags of 0.05 to 1.0 s is 0.085 (master v5: 0.97 and more at 0.22 s); different noise in every gap (largest cross-correlation 0.073) |
| Tail | last sound about 522.45 s; fill fades to exact silence by 523.94 s; 8.5 s of digital silence to the end |

### Recogniser records (read, not re-run)

- Take `p08-t06`: both recognisers heard the field sentence word for word. CLEAN.
- Take `p12-t03`: the first pass heard "1.3% … 3 milliseconds" in both recognisers, verdict DEFECT. The record
  explains it as a window cut at 45.94 s inside "one point three". After a recut at sentence gaps both heard the
  sentence correctly, but the formal verdict is ONE-RECOGNISER, because the comparison does not treat "twenty fifteen"
  and "2015" as equal. The explanation is plausible. It is not a clean record.
- This reviewer could not re-run a recogniser: none is installed, and the free model download stopped after five of
  six files. Word fidelity of master v6 therefore rests on the maker's records.
- Two stored model reviews of these takes answered yes on every check, but their number check and join check have no
  known-answer control, so by the review reference those answers are notes.

### Findings

**E6R-11, medium. Passages 8 and 12 are a second lossy generation and 0.45 dB lower than their sources; the record
says "no gain".**
Where: `voice/pickups-20261222.json`, `join_method`; takes `p08-t06` and `p12-t03`; passages 8 and 12 of master v6.
Evidence: over the unchanged opening of each passage, master v6 against master v5 fits a gain of 0.9496 and 0.9493
(−0.449 and −0.452 dB); the pickup inside each joined take against its own pickup file fits 0.9475 and 0.9487. After
the gain is removed the remaining difference is −59.0 and −56.3 dBFS, 35 and 32 dB under the speech. The record's
"difference about −49.5 dB RMS" is therefore mostly a level change, not coding noise. The figure matches an encoder
preset that scales by 0.95 at this bit rate; that cause was not verified. Effect: both passages sit 0.45 dB lower
against passages 7, 9 and 11 than they did in master v5, and about 2.2 minutes of the film carry an avoidable second
encoding. Small, inside ±1 LU, and unrecorded.
Smallest fix, no new generation and no credits: join in PCM (decode each source once, splice, hand the builder a
lossless joined take), or encode with no scaling; then correct the record and rebuild.

**E6R-12, medium. The one changed number has no clean automatic hearing and no human one; R-C1 is not measured on
master v6.**
Evidence: the recogniser records above; no word-error figure for master v6 was found in the master record, the
verification records or the pickups record.
Smallest fix: give the comparison a rule for year forms (or a recorded ruling), run `eav audio-check` on master v6
with windows cut at sentence gaps, and have a person hear 485 to 495 s. Until then "one point three" is supported by a
recut transcript only.

**E6R-13, low. The fill is 11 to 14 dB louder than the takes' real noise.**
Evidence: the takes' silence measures −86 dBFS only because of a constant offset of about 4.8e-5; with the offset
removed it is −96 to −99 dBFS, and −99.0 dBFS in the band 100 Hz to 16 kHz, where the fill is −85.5 dBFS.
`voice/room_tone.py` reads the level before removing the mean and shapes the spectrum after, so it matched the
offset. The 3 to 5 dB dips measured at the four joins are the same step. All of it is some 60 dB under the speech and
under any music bed: not a defect one would hear at a normal level, but the method's claim ("at the level those parts
really have") is not met.
Fix: read the level after the 40 Hz cut; the floor of the allowed range (−90 dBFS) then applies.

**E6R-14, low. The field sentence is slower than its neighbours.** About 3.9 syllables a second against 4.2 before
and 4.75 after (hand count; 7 to 18 per cent slower). The day-length sentence is level with its neighbours (4.06
against 4.1 and 4.35). A listener decides whether it reads as weight or as drag.

**E6R-15, low. The generator's word times inside the day-length sentence are not acoustic.** "2015" is given 0.24 s,
"the" 1.04 s, "1.3" 0.08 s, "milliseconds" 1.36 s. Cues anchored on a number's first sound are probably right; the
bar's growth on "average" (487.33 s) may trail the word by a few tenths. Not verified, for want of a recogniser. Fix:
word times from a forced alignment of these thirteen words, or a person's look at shot 60 against the sound.

---

## Part 4. Timing and captions

Checked independently of the maker's checker:

- `captions/check_captions.py --version 6` exits 0 ("PASS (machine rules; human review still open)").
- SRT and VTT: 131 cues each, equal in every time and every line.
- The cues' words are the 1,349 words of timing v6, in order, with no difference; the words of timing v6 are the
  script's reading copy.
- Numbers as written: "1.3 milliseconds", "86,400 seconds", consistent with the rest of the file.
- Longest line 42 characters, two lines at most, cue length 1.03 to 6.96 s, fastest 18.4 characters a second (18 cues
  above 17, each where the speech itself is that fast); the last cue ends at 522.6 s, inside the master.
- Timing v6: 12,779 frames; shots contiguous; only shots 37 (140 to 191 frames) and 60 (332 to 206) change length; no
  shot starts after its first word; the four cuts around the new sentences (291.208, 299.167, 485.542, 494.125 s) all
  fall in silence, at least 0.16 s from speech.
- Corrected cues: 74 `04:51,389` "Liquid iron flowing in Earth's / outer core drives electric currents,"; 75
  `04:56,029` "and those currents make / most of our magnetic field."; 122 `08:05,651` "In 2015 the average day / was
  about 1.3 milliseconds longer"; 123 `08:11,091` "than 86,400 seconds. And although / Earth's spin is slowing on
  average,".

**E6R-16, medium. Cue 123 runs the end of the corrected sentence into the next one and stays up across the cut from
shot 60 to shot 61.**
Evidence: `08:11,091 → 08:16,945`, 3.03 s before the cut at 494.125 s and 2.82 s after it; the figure the correction
is about shares a card with "And although Earth's spin is slowing on average,", and the comparison is split between
cues 122 and 123 ("…milliseconds longer" / "than 86,400 seconds."). The old file did the same with "around 1820.", so
the pattern is inherited; v6 is where to end it. Six other cues in the film cross a cut with more than 0.25 s on both
sides (20, 52, 55, 56, 117, 119); they are outside this change.
Smallest fix: end cue 123 after "seconds." (491.09 to about 494.05 s, inside shot 60) and start "And although Earth's
spin / is slowing on average," at 494.32 s in shot 61.

**E6R-17, low. Cue 121 touches cue 122 with no gap, and the checker does not test the gap rule.**
Evidence: cue 121 ends at `08:05,651`, exactly where 122 starts; `make_captions.py` sets a minimum gap of 0.04 s, and
`check_captions.py` tests order and overlap only (three inherited gaps of 0.026 s also pass). Cause: the generator's
time for "gentler." runs to 485.651 s, 0.44 s past its last sound, so the cue also stays 2.6 frames into shot 60.
Cue 75 likewise stays 3.2 frames into shot 38. Across the file 68 of 131 cues end more than 0.2 s after the last
sound (median 0.26 s, most 0.74 s), because word ends are the generator's, not the sound's: inherited, noted only.
Fix: end cue 121 at the last sound plus the hold (about 485.36 s), and add the gap test to the checker.

**E6R-18, low. Three picture cues sit close to their cuts.** By the timing report's own table: shot 37 "Liquid iron"
at frame 4 after its cut, shot 38 "Rotation" at frame 5.5, shot 60 "2015" at frame 8. The first two are inside six
frames, by design of the 0.2 s lead; shot 60 starts only 0.109 s before its first word, against the 0.2 s rule, as its
recorded override says. A person should confirm that none reads as a jump.

**E6R-19, low. In shot 37 the field appears 0.6 s before the word "magnetic".** The spec forces the [field] cue to
6.2083 s (frame 149) while the word starts at frame 164, to leave a reading tail. The order flow, currents, field is
kept. A person should judge the sync; a longer hold after the sentence would remove the need, at the cost of one more
length change.

---

## What was not opened or not checked

- USGS page: unreachable (403). NOAA page: not read (404 at a guessed address). IERS C04 at its own host and any page
  giving a percentage for the core's share: hosts not allowed, not tried.
- No listening of any kind. No recogniser re-run. R-C1 and R-C4 on master v6 are open.
- No picture was viewed: shots 37, 38 and 60 were read as specs and cue times only. Whether the builds match the
  specs, and whether the pictures demonstrate the sentences, is not judged here.
- The release gate's behaviour with the stale clearance record was read in part, not run.
- The sound mix, the music and the assembly were not examined.
- The two stored paid reviews of the takes were read, not repeated.

---

## Prepared, not sent: packet for a paid audio review of the whole master v6

For root to order through `eav gemini-review` once the ledger write in flight has landed. Nothing below was sent,
planned or reserved by this reviewer.

- **Kind and model.** `media`, role audio, by the review model whose audio controls are on record for this title;
  `economy_allowed: false`; one request, so the joins are heard in context.
- **Candidate.** A derived copy of narration master v6 that fits the limits (at most 10,000,000 bytes and 600 s; the
  master is 532.458 s, so a mono mp3 near 128 kbit/s fits). Record the derivation command, the master's sha256
  (`78e6b314…e056`) and the copy's sha256 in the packet folder. The copy is one more encoding of passages 8 and 12:
  say so in the record, and prefer to send it after E6R-11 is fixed.
- **Source.** `script-v7.6-reading.md` as a primary excerpt, by hash (`95bd7a7b…7dcb` as `passages-v7.json` records).
- **Rubric.** A new version (suggested name `narration-master/2`), so the cache does not return an older answer.
- **Controls first, by the reference's rule.** The number check and the join check have no known-answer control yet.
  Make them from the title's own material, at no generation cost: (1) a copy of the 481 to 501 s stretch with the old
  take's "about two milliseconds … since around 1820" spliced in, which must draw "no" on words and numbers; (2) a
  copy of 285 to 305 s with the new field sentence raised by 4 dB and shifted up two semitones, which must draw "no"
  on the join check; (3) a copy with a 0.22 s loop in one gap raised to −60 dBFS, which must draw "no" on room tone.
  A check whose control passes unnoticed stays a note.
- **Questions** (at most 40 items; these are the ones that matter):
  1. Word for word against the source, whole master: any word added, left out or replaced, with time and words heard.
  2. Every number, digit by digit, with the time: above all "twenty fifteen", "one point three milliseconds" and
     "eighty-six thousand four hundred seconds" at 485 to 494 s; also 1,674, 243, 59, 30,000 and 29 and a half.
  3. Is "one point three milliseconds" heard as one clean figure, with no swallowed or doubled syllable, and could it
     be mistaken for "one point three per cent" or "three milliseconds"?
  4. From 284 to 305 s: does the sentence beginning "Liquid iron flowing" sound like the same narrator in the same
     recording as the sentences before and after it, in voice, pitch, pace, loudness and room? Is it noticeably
     slower?
  5. From 481 to 501 s: the same question for the sentence beginning "In 2015".
  6. At about 291.4, 299.1, 485.6 and 494.0 s: any click, bump, cut-off breath, change of background or pause that
     feels edited?
  7. At each of the eleven gaps between passages, and from 522 s to the end: any pulse, loop, hiss step or abrupt
     silence?
  8. Pronunciation of every unit and proper name against the list in `voice/audition-plan.md` section 4.
  9. Do passages 8 and 12 as a whole sound duller, quieter or different in tone from passages 7, 9 and 11?
  10. Pace and pauses over the whole: any sentence rushed or dragged, any silence over 1.5 s inside a sentence.
  11. Delivery in the corrected sentences: is the stress on the figure and on "most", neither flat nor overacted?
  12. Artefacts anywhere: metallic or warbling timbre, doubled syllables, a change of voice.
- **To record with the result.** That it is advice and not acceptance; what the model could not inspect; that feeling
  and delivery still need a person; and that a person's hearing of 284 to 305 s and 481 to 501 s is still
  owed before a master is called accepted.
