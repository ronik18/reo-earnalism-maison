# Earth contract v8 draft: independent read, 24 December 2026

**Verdict: FIX FIRST.**

Read: frozen v7 (file sha256 `1c7dd6ffcfef9c2068e9448dab0552158d9c21e5d1c66c1183389bd90e717746`) against draft v8 (file sha256 `e105eb4b817fe559502606b6f6efa23f27e6fae2589680a7338a580ed1018c47`), sections BZ and CA, the Gemini review
reference and policy, and `eav/prove.py`. I wrote neither. No paid call; nothing sent, committed or changed but this file.

## What differs
R-F1 (text, threshold, procedure), X-C7 (text), the name of gate `human`, one added note, and version and supersedes.
`validate_contract` and `method_problems` report nothing. `validate_supersession` reports three relaxations (R-F1,
X-C7, gate `human`), so `prove-freeze` will record the owner's quote against all three.

## 1. Scope and the gate rename
- R-F1 and X-C7 are covered by "Allow and replace rules".
- **F1. The gate rename is not covered by that answer.** The question named two rules (captions reviewed by a person; the
  whole film reviewed by a person). The gate is a third, owner-only item. "With the gate named for a person's viewing" is
  root's reading in CA, not part of the question. BZ supports the intent but says it changes no frozen row.
- The rename is mechanically safe: `prove.py` uses the id and `owner_only`, both unchanged, and still needs the owner's
  own words. The name is only printed. I found it in `DEFAULT_GATES` (seed for new contracts), `references/prove.md`
  line 146, one generic test and old Thakurda reports; no `gates.jsonl` record for earth-stops.
- **Fix:** ask the owner before freezing: "Also rename your own gate 'Human viewer acceptance' to 'Owner's publish
  decision on root's written verdict', so your publish word meets it without you having watched the film?" If yes, keep
  the draft's name and quote that answer. If not asked or refused, restore `"name": "Human viewer acceptance"`, drop
  "The gate 'human' is the owner's publish decision." from the note, and remove `gates` from the script's two asserts.

## 2. Claims beyond the reviewer
- **F2. R-F1** says the captions are "reviewed against the sound". No caption control exists. The audio checks relied on
  are w1, w2, w3, w5 and w8, run on single narration takes. No check judges 200 ms timing, reading speed or placement.
  Replace with:
  - text: "Captions: an English SRT/VTT whose words equal the narration and are checked against the final master's sound
    by the validated Gemini reviewer (words only), with timing within 200 ms measured against the heard onsets."
  - threshold: "timing within 200 ms by measurement; text equals the narration by caption diff; the validated Gemini
    word-for-word check of the sound against the caption text reports no open difference"
  - procedure: "Caption diff; timing measured against the heard onsets; Gemini audio review of the final master's whole
    sound with the caption text as the source, using the validated word check (w1)."
- **F3. X-C7** requires both reviewers to cover every second of sound. An agent reviewer cannot hear or play motion.
  Gemini samples about one picture a second from a low-bitrate proxy, and no video control tested hearing. Replace with:
  "Release: The exact candidate, by its sha256, was reviewed from start to end. The whole running time, sound and
  picture, was sent to the validated Gemini reviewer, relied on only for the checks its known-answer controls cover, at
  about one sampled picture a second. An independent reviewer that did not make it inspected decoded frames across the
  whole timeline, with the sound measured and transcribed. Each finding was checked against the frames or the sound, and
  what none of these could judge is written down as judged by nobody. Not by snippets, scores or CI; the platform check
  and the rights check passed; the destination and time are authorised and the returned platform identity is verified; a
  held or unverified artifact is never published. The release decision is the owner's."
- **F4. The note** understates what is uncovered. Replace its third sentence ("The Gemini reviewer's controls cover ...
  by nobody.") with: "The Gemini controls cover only wrong or missing words, pronunciation, large audible glitches and
  joins, long mid-sentence pauses, cut-off endings, a one-second black, heavy block corruption and a large contradicting
  numeral, one or a few controls each. They do not cover pace, feeling, noise or clipping, loudness evenness, music and
  mix, sync, freezes, motion, fine detail or small text; what a meter does not read, the publish verdict names as judged
  by nobody."

## 3. Can "every second" be met by the existing tool?
Yes for sending, not for perception.
- Master v15 is 555.125 s, under the 600 s limit. `eav gemini-review` does not shrink or split media; the title script
  does (`sound/gemini-review/v1/build_controls.py`, `film` mode: 854x480, 12 fps, 100 kb/s x264, 32 kb/s mono AAC).
  At the rate of the v7 proxy this film is about 9.4 MB of the 10,000,000 allowed: one request, with little margin.
  Check the size before the run.
- Hearing needs a second, audio request (whole sound, mono, at most 128 kb/s, about 8.9 MB), because the video
  entry validates no hearing.
- Each audio or video request on `gemini-3.8-flash` reserves **US$0.817152**, not the "about US$0.53" the owner was
  told (that is the flash-lite figure). Tell the owner. The model's price read is valid through 31 December 2026.
- `gemini-review.md` ("What it is not") still says a review never replaces a human gate; for Earth this needs a line
  citing CA once v8 is frozen.

## 4. Other v7 rows that can still hold the film (not changed)
None of these says "person", but an agent cannot do them and Gemini is not validated for all of them.
- **R-D5**: judged "at normal playback" (motion flicker, popping, morphing). Mandatory.
- **X-C5**: "the complete playback of both output compositions is heard"; also "expressive" and a meaningful mix.
- **R-C4**: "Reviewer listen-through" of the pronunciation list (Gemini w2 covers part, one control).
- **R-E7, R-E8**: an independent reviewer "watches the finished shot with its sound" (R-E8 also at phone width).
- The verdict in `prove.py` stays pending ("not inspected by any reviewer: audio") unless a scorecard truthfully says
  `audio_heard`.

Unless these are met truthfully or the owner changes them in words, they stay NOT TESTED and the verdict cannot be
ACCEPTED. R-E3 (owner's disclosure decision) and gate c7 need the owner, which is as intended.
