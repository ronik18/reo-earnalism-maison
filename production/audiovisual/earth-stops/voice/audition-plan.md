# Voice audition plan: What Would Happen If Earth Stopped Rotating?

Status: PAPER PLAN, written 17 December 2026 for the principal and the owner. Nothing here has been generated, recorded,
heard or measured. No provider was called, no audio exists, and no credit was spent in writing it. It starts only after the
owner approves the text of `docs/media-studio/flagship/earth-stops/script-v7.md` (v7 is a draft, reviewed, not approved).
The voice pick is the owner's; this plan proposes and does not pick.

Principal's note, 17 December 2026 (added after this plan was written): one Magellan take of the paragraph in section 2 was made the same day, ahead of the script approval, to measure the pace: 164.4 words a minute, a master of about 8:47. Record: `audition-20261217/README.md`. Everything else in this plan is still a plan. Its contract-conflict notes (the skill's film route gates at -16 LUFS and -1.5 dBTP against the contract's -14 and -1; no tool yet for word error rate, narration short-term loudness or the 12 LU stem difference) are open work for the mix and check tooling before the freeze, not changes to the contract.

Basis read: `script-v7.md` and `script-v7-reading.md` (1,393 spoken words, 75 tagged sentences), `direction-manifest-v4.md`
(65 shots, 12 pauses), `prove/contract-v1.json` (R-C1 to R-C4, R-D1, R-D3, R-E1 to R-E4, R-F1 to R-F4, budget block, rejection
criteria), the skill's `earnalism-voice.md`, the three voice-bank files, `spoken-forms-en.json`, `expressive-en.json`,
`rates.json` (keys `elevenlabs_monthly_credits`, `eleven_redo_share`, `music`, `narration`) and rows 3 and 5 of the stage
table in `skills/earnalism-audiovisual/SKILL.md`.

## 1. The voice bank, and a candidate shortlist

Three files make up the voice bank:

| File | What it holds | Usable for an English narration? |
|---|---|---|
| `voices-elevenlabs.json` (status `chosen`) | ElevenLabs Voice Library entries. English: one narrator, no male or female list. Bengali: one narrator, two male, three female. | Yes, for the one English narrator. The Bengali entries have no English record. |
| `voices-en.json` (status `placeholder`) | Indic Parler speaker names with no ids, no pick, genders assumed, an Indian-English accent in its description template. | Not as it stands: nothing is chosen, and the owner moved narration off Parler on 24 November 2026 after it "fell short of a natural, dramatic storytelling voice" (`earnalism-voice.md`). |
| `voices.json` (status `chosen`) | Bengali Parler speakers. | No (wrong language). |

Plain statement: the bank holds exactly one voice described as a documentary narrator, Magellan. The owner already named it
for the English documentary series on 7 December 2026 ("We already decided the voice to be Magellan-Deep-Documentary-Narrator",
recorded in the bank file). The file does not say whether that decision covers this film, so the owner confirms it. The other
two candidates below are contrast voices from the Bengali part of the bank, with no English record, and they are weaker fits.
If the owner wants a wider field than this bank, adding voices to the bank is the owner's call; the repository has a 7
December audition record (`production/audiovisual/bharat-crossroads/narrator-audition-20261207/`) that names other documentary
voices, but they are not in a bank file, so this plan does not shortlist them.

### Shortlist (ids exactly as `voices-elevenlabs.json` gives them)

| # | voice_id | Name in the file | Why it suits a calm, precise science narrator | Limits the file records |
|---|---|---|---|---|
| 1 | `CJlEMfhTiz6ruIfdcWB8` | Magellan - Deep Documentary Narrator (`en.narrator`) | Register in the file: "deep, grounded documentary narrator, calm authority, clear diction, unhurried". The only English voice in the bank and the owner's stated pick for the English documentary series. | `cps` 14.0 is "an estimate (a documentary pace) until its first take is measured". Rights line says "owner to re-confirm for this voice" (Voice Library terms, commercial use on the owner's Creator plan). `settings` is empty. The file's top-level `model` says `eleven_v3`, while `earnalism-voice.md` makes Eleven v4 (`eleven_v4`) the standard. |
| 2 | `2jEx4hVYePE2ZcBrZfqj` | Rahat (`bn.male[0]`) | Register in the file: "deep, confident, cinematic". Included as a contrast: a deeper, more cinematic read than Magellan. | Bengali-bank voice, "young", used for a character in the Bengali audition; no English record and no `cps`. Whether it reads English science calmly is unknown until heard. Rights line is the 3 December owner confirmation of Voice Library terms. |
| 3 | `bAflOx3qWJ0dSskWpOUH` | Israt - Female Bangla Storyteller (`bn.female[0]`) | Register in the file: "warm, calm, expressive". Included as the contrast of a female, calm read. | Bengali-bank voice, "young"; no English record and no `cps`. "Storyteller" is not "documentary"; precision unknown until heard. Same rights line as Rahat. |

### Considered and left off

| voice | Reason |
|---|---|
| Sakshi, `XdbTvfQSkW1sgZYKdZdF` (named in the bank file's note and in `earnalism-voice.md`, not as an entry) | "Warm Bedtime Storyteller", the earlier English narrator; wrong register for this film. The note records `cps` 10.4 and tempo 1.08. On this script's 7,538 characters that is 724.8 s of speech before tempo (671.1 s after), a master of 11:30.1 on the manifest's own arithmetic, so it would fail R-D3 by arithmetic. The `cps` was measured on another text, so this is a warning, not a measurement. No rights record sits in a bank entry. |
| Parler English speakers Thoma, Raghav, Kabir (male, assumed) and Mary, Tisha, Priya (female, assumed) | Placeholder file, no ids, nothing audited, owner moved off Parler, and a Parler audition is a Colab job (units), while the contract budget has `colab_cu_max` 0. |
| Subhajit, VALF, Girija, Indrani K (Bengali ElevenLabs entries) | Registers are folk-tale or dramatic (Girija "dramatic, emotionally deep"; Indrani K "energetic, animated, over-the-top", with an open "patri" pronunciation fix). Not calm and precise. |

### What the owner would have to choose

1. Approve the script text (the precondition for everything below).
2. Confirm Magellan for this film, or name another voice for the bank. Only the owner adds to the bank.
3. Re-confirm the commercial-use basis for Magellan (the file says "owner to re-confirm for this voice"); R-E1 needs a rights
   row for the voice.
4. Whether to spend credits on the two contrast voices at all. Magellan alone costs one third of the audition figure in section 6.
5. If the measured pace falls short (section 5), whether to cut words. That choice is the owner's because the script is the owner's.
6. The synthetic-voice disclosure decision (R-E3), made against the platform policy text, logged in `decisions.jsonl`.

## 2. The audition paragraph

Proposed: sentences S55 to S57 of `script-v7.md`, shots 46 to 48 of manifest v4 (6:37.7 to 7:06.7 at 150 words a minute),
inside the script's paragraph "The sea and the Moon". 70 words, 375 characters, all plain ASCII. Quoted exactly from
`script-v7-reading.md`:

> That assumes the water follows the Moon, and it ignores the Sun's tides. Today the Moon also brakes our spin and drifts away by about 3.8 centimetres a year. On a stopped Earth that would run backwards: the Moon would circle faster than the ground turns, so the tides it raises would trail behind it, drag it inward and begin to spin Earth up, the way Phobos is nearing Mars.

Why this one:

- A number with a decimal point: "3.8".
- A unit: "centimetres a year" (the script says "kilometres" seven times; the audition does not carry that word, so its stress is checked in the first production passages).
- One hard name: "Phobos" (with "Mars", "the Sun's tides").
- One of the two longest sentences in the film (S57 and S34, 41 words each); S57 has a colon. A voice that holds that sentence calmly, without
  rushing the end or dropping the verb run "trail behind it, drag it inward and begin to spin Earth up", will hold the rest.
- It is plain content, not a hook: the test is steadiness and diction, which is what an eight-to-ten-minute explainer needs.
- It starts "That assumes", so the opening word is a function word; the owner should read it as a sample, not a standalone line.

Trade-off, stated: it does not contain "Deguen and Lasbleis", the film's hardest names (S46, shot 39) or the large
thousands-separator numbers. Those are covered by risk-first ordering in the production pass (section 4, last paragraph), not
by a second audition paragraph.

How the audition runs, once approved: the same text for every candidate, one take per voice, no voice settings changed, no audio
tags (the owner hears the voice itself; tags are a production tool, at most one per sentence). Each take is saved as downloaded
with its sha256. The credit use of each take is logged against the account's usage. Results go to the owner unranked; the pick
is the owner's. The first audition standard (words exact, read by a speech-to-text pass; owner listens) is the one used on
1 December 2026 (`elevenlabs-audition-20261201/README.txt`).

## 3. What the audition does not test

A 70-word take shows tone, diction and pace. It cannot show whether a voice drifts or sing-songs across nine minutes, how it
reads "Case one." style fragments, or how it takes 30 digit groups. That is why the production pass is passage by passage with a
voicecheck gate and the owner's full listen (section 7).

## 4. Pronunciation and spoken-form list for the whole script

Coverage check: `spoken-forms-en.json` has an empty `forms` list (its own text: "Empty until the owner corrects an English
word"). So nothing below is covered by the file. The repository's rule (`earnalism-voice.md`, 12 December 2026) is that a spoken form is
used only when the owner asks for a word to be said differently from the edition; it is then recorded in the title's
`specs/spoken-forms.json` (`eav.spoken-forms/1`, entries `{scene, take_id, book, spoken, caption?, why}`, `why` citing the owner's
words), and the global English file only gains a rule after an owner correction. So the right-hand column is a checklist of how
each item should be heard, not a set of respellings to send. The audition and the first passages are sent with the script's own
words; a form is written only for a word the owner hears wrongly. Captions must equal the narration (R-F1), so a form that changes
the spoken text carries a `caption` choice made by the owner.

"S" numbers are the sentence numbers of manifest v4; "shot" is the manifest v4 shot. The script spells many numbers as words
already; those are read as written and are listed once at the end.

### Numbers and units written in digits

| Written in the script | Should be heard as | Where (sentence, shot) | In `spoken-forms-en.json` |
|---|---|---|---|
| 1,674 kilometres an hour | one thousand six hundred and seventy-four kilometres an hour | S01 shot 01; S08 shot 07; S66 shot 54 | no |
| 1,184 kilometres an hour at forty-five degrees | one thousand one hundred and eighty-four kilometres an hour | S09 shot 08 | no |
| 6,378 kilometres ... polar radius 6,357 | six thousand three hundred and seventy-eight kilometres; six thousand three hundred and fifty-seven (the unit is carried from the clause before) | S18 shot 16 | no |
| 23 hours 56 minutes; 24 hours | twenty-three hours fifty-six minutes; twenty-four hours | S26 shot 21; S60 shot 50 | no |
| NASA's 24-hour day | twenty-four-hour day | S30 shot 25 | no |
| 27 days | twenty-seven days | S32 shot 28 | no |
| minus 178 to plus 117 degrees Celsius | minus one hundred and seventy-eight to plus one hundred and seventeen degrees Celsius | S34 shot 30 | no |
| 30,000 years | thirty thousand years | S46 shot 39 | no |
| 243 Earth days; 59 Earth days | two hundred and forty-three; fifty-nine | S48, S49 shot 41 | no |
| 12 hours and 25 minutes | twelve hours and twenty-five minutes | S53 shot 44 | no |
| 13.7 days | thirteen point seven days | S54 shot 45 | no |
| 3.8 centimetres a year | three point eight centimetres a year | S56 shot 47 (in the audition paragraph) | no |
| 35,786 kilometres | thirty-five thousand seven hundred and eighty-six kilometres | S59 shot 49 | no |
| about 2.14 times ten to the twenty-ninth joules | two point one four times ten to the twenty-ninth joules ("joules" as "jools") | S62 shot 51 | no |
| 360 million years | three hundred and sixty million years | S62 shot 51 | no |
| the 2024 rate | the twenty twenty-four rate | S62 shot 51 | no |
| 2015 | twenty fifteen | S71 shot 60 | no |
| 86,400 seconds (twice) | eighty-six thousand four hundred seconds | S71 shot 60 | no |
| 1820 | eighteen twenty | S71 shot 60 | no |

All numbers and units above are spoken in words by the voice but shown as digits and symbols on screen. The owner's British
spelling in the reading copy (kilometres, centimetres, organise) suggests a British "and" in "one thousand six hundred and
seventy-four"; that is a register choice for the owner, not a repository rule. Whichever stress is chosen for "kilometres" must
be the same in all seven uses.

Numbers the script already spells as words (read as written, checked at audition by ear): twenty-four times (S13), a third of
a percent (S14), twenty-one kilometres (S18), six hundred million years (S20), twenty-two of today's hours (S20), forty-five
degrees (S09), twenty-nine and a half of ours (S34), twelve times (S36), one degree (S28), once a year (S29), about two
milliseconds (S71), a little under two thousandths of a second a century (S74).

### Symbols and shown-only forms

The narration has no spoken symbol: it says "kilometres an hour", "degrees", "percent", "times ten to the twenty-ninth", "minus",
"plus". These forms are on screen only and are never spoken, so no spoken form is needed and none is proposed: `km/h`, `m/s`,
`10^29 J`, `ms`, `h`, `min`, `WGS 84` (it appears on the shot 16 plate and in source notes, not in the spoken script) and
"milliseconds per century" (shot 63's axis; the spoken words are "thousandths of a second a century"). The examples "WGS 84" and
"milliseconds per century" therefore need no pronunciation entry.

### Abbreviations and names spoken

| Item | Should be heard as | Notes | In file |
|---|---|---|---|
| NASA, NASA's | "NASS-uh" as a word | said six times | no |
| NOAA | "NOH-uh" as a word (the owner may prefer the letters) | S39 shot 33; the one acronym with two common readings | no |
| Newton's first law | "NEW-tunz" | S07 shot 06 | no |
| Deguen and Lasbleis | provisional only: "duh-GEN" and "lahs-BLAY" | The repository holds no pronunciation for either. These respellings are a guess to be checked by the owner's ear or against the authors' own usage. The hardest items in the script. S46 shot 39 | no |
| Phobos | "FOH-boss" | S57 shot 48 (in the audition paragraph) | no |
| Mars, Venus, Mercury | ordinary | S48, S49, S57 | no |
| Kepler's third law | "KEP-lerz" | S60 shot 50 | no |
| Celsius | "SEL-see-us" | S34 shot 30 | no |
| centrifugal | "sen-TRIF-yoo-gul" | S19 shot 17 | no |
| cosine | "KOH-sine" | S09 shot 08 | no |
| joules, milliseconds, centimetres, kilometres, thousandths | as the dictionary says; one stress for "kilometres" (seven uses) throughout | | no |

R-C4 in the contract still names "Fraczek, exajoules, Coriolis". None of those three words is in script v7 (a search of
the reading copy finds none). The spoken-name list for R-C4 should be the table above; changing the contract text is the
principal's.

### Homographs the voice may read the wrong way

| Word | Needed reading | Where |
|---|---|---|
| read | past tense, "red": "the pages we read give no answer" | S50 shot 42 |
| record | noun, "REK-ord": "a shorter modern record gives less"; "In records reaching back" | S74 shot 63 |
| wind(s) | noun, "wind": "fastest wind speed", "pattern of winds" | S11 shot 10; S41 shot 35 |

### Risk-first ordering in the production pass

After the owner's pick, send first the passages that carry the riskiest items, so a wrong reading is found before the whole pass
is spent: S46 (Deguen and Lasbleis, 30,000), S59 to S60 (35,786, Kepler, 23 hours 56 minutes), S62 (2.14 times ten to the
twenty-ninth joules, 360 million, 2024), S34 (minus 178 to plus 117, Celsius), S71 (2015, milliseconds, 86,400, 1820), and
S01 plus S08 (1,674). The credits are the same as a normal pass; only the order changes.

## 5. Pace measurement and the decision it drives

Fixed arithmetic from manifest v4 (150 words a minute plus the explicit holds):

- Speech 557.2 s at 150, 597.0 s at 140 (1,393 words).
- Explicit pauses 14.5 s in 12 pauses, end card 4.5 s: 19.0 s that does not depend on the voice.
- Master = speech + 19.0 s. At 150: 576.2 s (9:36.2). At 140: 616.0 s (10:16.0). The master is exactly 10:00.0 at 143.86 words
  a minute. R-D3 needs 8:00 to 10:00, so the ceiling is the live risk; the 8:00 floor is reached only above 181 words a minute.

### How the pace is measured on the audition take

1. Words: count the audition text with the same rule as `check-script-v7.py` (tokens split on white space, tags removed):
   70 words.
2. Speech span: from the first word's start to the last word's end, with the lead-in and tail silence left out. The best source
   is word timestamps (the skill, `sound-cues.md`, names ElevenLabs `creative_transcribe_audio` or a Whisper-style transcript
   as the exact source); the fallback is a silence detection on the take, good to about 0.15 s (the skill's figure for
   estimated times).
3. Pace = 70 divided by the span in seconds, times 60. Also record characters a second (375 divided by the span) to compare with the
   bank's `cps` field.
4. The span counts the take's own pauses between sentences, not the film's 12 explicit pauses, which are added by the edit.
   Measure the take as downloaded and, if a retiming step is used, after it, because the retimed audio is what reaches the
   master. The skill's `retime` documents pause targets for Bengali punctuation (`।`, `?`, `!`, comma); its target for an English full
   stop is not documented, so measure both.
5. Master forecast = 1,393 x 60 / pace + 19.0 s.
6. 70 words is a small sample and one voice's pace varies with content. The audition figure is a screen. The binding figures
   are the joined passages as they arrive (re-measure after the first three) and finally the master's own duration (R-D3,
   ffprobe on the master). No plan in the repository tests pace on more than the audition take, so this plan adds the
   re-measure after three passages.

No tool in the skill prints words a minute for a take. The skill's `plan --wpm` and `measured_wpm` exist for the Parler English
file, and the sum above is by hand or a short script. Two pre-audition numbers disagree, so the measurement matters:

- The bank's Magellan `cps` 14.0 (an estimate) on this script's 7,538 characters is 538.4 s of speech, which is about 155.2
  words a minute.
- The 7 December audition record (another text, "about 92 words" per its README, a clip of 42.3 s to 45.6 s including lead and
  tail silence) works out to about 121 to 130 words a minute, 123.7 for Magellan's 44.64 s. That is a different text and not a
  measurement of this script, but it sits inside the failing band below.

### Decision table (words a minute measured as above; master = speech + 19.0 s)

| Measured pace | Master | R-D3 (8:00 to 10:00) | What happens |
|---|---|---|---|
| 150 or faster | 9:36.2 or shorter | passes, at least 23.8 s spare | Nothing to decide. Proceed. |
| 145.1 to 150 | 9:36.2 to 9:55.0 | passes, 5.0 s or more spare | Proceed. Re-measure on the first joined passages. |
| 143.9 to 145.1 | 9:55.0 to 10:00.0 | passes on paper, under 5.0 s spare | Too thin for a 70-word sample. Measure the first three production passages before deciding; do not start the full pass on this reading alone. |
| below 143.9 | over 10:00.0 | fails | Do not start the full pass. Routes: another shortlist voice if faster; a voice-setting change only if one is documented (none is: the bank's `settings` is empty and the 1 December "tempo 1.08" for Sakshi is not explained in the files read); or the owner cuts words. Widening the contract's 10:00 ceiling is the principal's decision and is not proposed here. |

If the owner is to cut words, the count needed (1,393 words now) is below. A cut also needs the script checker re-run,
the manifest re-pointed (shots are tied to sentence spans), and the sources re-audited: all after the owner's choice.

| Pace | Words to cut to land exactly on 10:00.0 | Words to cut to land on 9:55.0 |
|---|---|---|
| 140 | 38 (keeps 1,355) | 49 (keeps 1,344) |
| 135 | 86 (keeps 1,307) | 97 (keeps 1,296) |
| 130 | 135 (keeps 1,258) | 145 (keeps 1,248) |
| 125 | 183 (keeps 1,210) | 193 (keeps 1,200) |

Per the contract's own R-D3 text the master includes the title and end cards, which the table already counts (the 4.5 s card
and the 12 pauses).

## 6. Credits

This uses the existing ElevenLabs subscription's monthly characters. No purchase, top-up, overage, plan change or new provider
is part of it. No account balance is stated here; headroom is read from the account's usage at the time of each reservation.

Rules the figure rests on: Eleven v4 costs "about one credit per character" (`earnalism-voice.md`); at most 3 takes of a
passage before the owner decides; the redo reserve is the owner-approved 15 per cent of the first pass (`eleven_redo_share` 0.15
in `rates.json`; the skill rounds up: `ceil(first pass x 0.15)`); the plan's monthly credits are 441,650 (`rates.json`
`elevenlabs_monthly_credits`), and the 24 November owner limit of 60,000 credits a month without asking again is still the
written rule in `earnalism-voice.md`.

| Line | Arithmetic | Credits |
|---|---|---|
| Characters in the spoken script | the 12 spoken paragraphs of `script-v7-reading.md`, joined by single separators, headings not spoken: 7,538 characters for 1,393 words | 7,538 |
| Allowance for audio tags and spoken forms | tags: at most one per sentence, 75 sentences, up to about 13 characters each = 975, rounded to 1,000. Spoken forms: if every one of the 30 digit groups were spelled out as in section 4, about 577 extra characters, rounded to 600. This is an assumption to be replaced by the real tagged script; the skill's tag length is not fixed | 1,600 |
| Full first pass | 7,538 + 1,600 | 9,138 |
| Redo reserve | ceil(9,138 x 0.15) = ceil(1,370.7) | 1,371 |
| Audition | 3 voices x 1 take x 375 characters, untagged | 1,125 |
| Total | 9,138 + 1,371 + 1,125 | 11,634 |
| Proposed `hosted_credits_max` | 11,634 rounded up to the next hundred | **11,700** |

11,700 is about 2.6 per cent of the plan's monthly 441,650 and well inside the 60,000 written limit, before other titles' use of
the same month, which the reservation step reads from the account (`eleven reserve --remaining`, as the skill's CLI requires).

What the figure does not cover: a full second pass (another 9,138) if the pace forces a different voice or a script change; takes
past the three-take cap (the skill allows one more only with the owner's own words after listening, `--owner-round`); any
audition beyond one take per voice. Any of those goes back to the owner. If the owner wants Magellan alone, the audition line
is 375 and the total 10,884, which rounds to 10,900.

Credit bookkeeping conventions the skill gives: `eleven reserve`, `eleven issue`, `eleven settle` on the ElevenLabs ledger
(`production/audiovisual/elevenlabs-ledger.json`), one generation per take, never a blind second generation, credits per run
recorded with `import-take --credits`. The 7 December audition did not use the ledger (no takes plan existed for an audition);
this title has no takes plan yet either, so the audition's credits should be written to `decisions.jsonl` and the account usage.

## 7. Acceptance checks that apply to narration (from the contract)

| Contract requirement | Threshold (copied) | Tool or command the skill provides | Gap |
|---|---|---|---|
| R-C1 intelligibility | "word error rate no more than 3 per cent after normalisation"; procedure: transcribe the master, diff to the script, write the normalisation rule in the measurement record, apply it to both sides | A transcript: `software/eav/templates/words_cell.py.txt` (stand-alone Colab cell, Whisper, licence checked at run time, takes as downloaded, writes `transcripts.json`). The compare in `eav voicecheck --transcripts --sources` works on a character error rate with a Bengali-oriented normalisation. ElevenLabs `creative_transcribe_audio` is named in `sound-cues.md` for word times. | **No tool found** for a word error rate on the master with numerals and units normalised. The cell's `LANGUAGE` is preset to "bengali" and no English run is documented. A diff and the normalisation rule would need writing. An ASR result alone never accepts audio (X-C5). |
| R-C2 integrated loudness | "integrated -14 LUFS +/- 1" | `ffmpeg ebur128` on the master (the contract's procedure); `eav.mix.measure(path)` wraps it and returns integrated loudness and true peak | The skill's own film gate is -16 +/- 1 LUFS (R10, `qc`, `FILM_LUFS`); the contract's -14 is the reel figure in the code. A master built by the standard film route would not meet the contract. Root decides how the title is mastered. |
| R-C2 true peak | "true peak no higher than -1 dBTP" | same measure; `eav.mix` mastering limit -2.0 dBTP internally and `cue` -1.5 dBTP | Covered by the stricter skill limits. |
| R-C2 narration-only | "narration-only short-term no lower than -18 LUFS" | The contract's procedure, `ffmpeg ebur128` | **No tool found** that reports short-term values by window; `eav.mix.measure` returns only integrated, true peak and range. Note: a 3-second short-term window that holds a 1.5 s pause loses about 3 dB, so those windows are the ones to read. The music-silent spans in `sound/cue-sheet-v1.md` are the narration-only passages this tests. |
| R-C4 pronunciation | "zero mispronounced units or names" | Reviewer listen-through of the whole narration. The skill states a transcript or waveform never claims a listening result. | Contract names Fraczek, exajoules, Coriolis, none spoken in v7; names to check are in section 4. |
| Per-take gate (not a contract line) | | `eav voicecheck` with the ElevenLabs limits, applied by `import-take --manifest`: wrong voice (median pitch more than 8 semitones from its profile), clipping (more than 8 full-scale samples), dropout, truncation or runaway, silent, corrupt | Flags (pitch, brightness, jumps) are for the owner's listen; they are not redo gates. |
| X-C5 and R-D1 | complete playback heard | the owner's or reviewer's listen to the whole master | cannot be done by a tool |

## 8. Not covered by the repository's references (stated, not invented)

- How a title that is not a book (a script, a Blender and vector film) enters the voice workflow: the skill's `init`, `plan`,
  `split-passages` and `import-take` start from an exported book source and a `film-NN` plan. `production/audiovisual/earth-stops/`
  has no title root, no plan and no `voice.json` yet. Root decides whether to create one from `script-v7-reading.md`.
- The voice workflow joins each scene wav with a 0.85 s lead-in and 2 s tail (`import-take`); manifest v4 starts the narration at
  0:00 and has no lead-in or tail in its arithmetic.
- The English full-stop pause target in `retime`; where the 1 December "tempo 1.08" was applied.
- A pace-in-words-a-minute command; a word-error-rate command; a short-term loudness report.
- Whether the 7 December decision on Magellan covers a film outside the Bharat series.
- A pronunciation for "Deguen" and "Lasbleis".
