# Thakurda: two narration pickups (22 December 2026)

**State: takes recorded as isolated assets and proposed to the title owner.** Nothing here is accepted
media, a splice, an acceptance, a release decision or a rights clearance. Nothing under
`production/audiovisual/thakurda/` was written. A native listener's confirmation is owed for both places.
Full detail, every figure and every recogniser output verbatim: `pickups.json`.

Authority: the owner's instruction on the two odd readings and the owner's answer "Allow 1,200 credits"
(`OWNER_AMENDMENTS_20261222.md`, sections AD and AF). The earlier stop at the title's frozen ceiling of 0
hosted credits is lifted by section AF for these two corrections only; the frozen contract file is not
edited, and the new contract version the source correction needs records the exception.

## Result

| Place | Take | sha256 | Speech | Against the original | Verdict |
|---|---|---|---|---|---|
| 1, about 05:30, "…জিজ্ঞাসা করিয়া **তবে** তাঁহার শিষ্টতা বিরাম লাভ করিত।" | `p1-f01s005-sentence-t01` | `43d912b518fa22765c9e932881076ccef186b7bd8e18c61f0907267ff873376b` | 14.62 s | duration -5.1 %, loudness +0.6 LU, pitch median +6.2 % | **PROPOSED** |
| 2, about 27:24, "…আমি জানতুম **না** ভাই—…" | `p2-f01s028-003-seg1-t02` | `9d3e006ae2e635d881b91579379da0eb75af2dba60bc91faf3b79e1e2f9effc8` | 10.90 s | duration +14.5 % (lead-in trimmed; +15.9 % speech to speech), loudness +0.3 LU, pitch median +10.4 % | **PROPOSED, MARGINAL** |
| 2 | `p2-f01s028-003-seg1-t01` | `c97c35492fc90334d50a2ea43ccc853aa1a4ec44f7dd6dde03892c0bf52cc98b` | 12.34 s | duration +29.6 %; জানতুম heard as জানতাম | **NOT USABLE** |

The rule applied: a take is proposed only if the words are right and it sits within about 1.5 LU, 12 per
cent in pitch median and 15 per cent in duration of the original. Both takes were made with the original's
voice id, model (`eleven_v3`), default settings and tag, one generation a take.

- **Place 1** passes all three by the method that made the baseline (Praat). The pipeline's own pitch
  tracker reads the same take +12.3 per cent (2.0 semitones) above the original sentence, a hair over the
  line by that estimator; the neighbouring sentences of the original take read higher still, so the pickup
  lies between the sentence it replaces and its neighbours. Stated so that the listener knows where to
  listen.
- **Place 2** is on the duration line and near the pitch line. The extra length is pause, not speech
  (articulated speech +3.4 per cent with one word added; pauses 2.89 s against 1.93 s). It is the only
  candidate: two takes were the limit. If the title owner's ear or the native listener finds that it does
  not sit in the scene, place 2 has no usable pickup from this batch.

## What the recogniser heard (eleven_scribe_v1, one recogniser)

- Original sentence at 05:30, run once on the original take's audio: "ছেলে হইতে বৃদ্ধ পর্যন্ত সকলকেই দেখা
  হইবা মাত্র তিনি হাসিমুখে প্রিয় সম্ভাষণ করিতেন। যেখানে যাহার যে কেহ আছে সকলেরই কুশল সংবাদ জিজ্ঞাসা করিয়া
  **হবে** তাহার শিষ্টতা বিরাম লাভ করিত।" The original speaks **হবে**; the acoustic reading made earlier
  agrees.
- Place 1 take t01: "ছেলে হইতে বৃদ্ধ পর্যন্ত সকলকেই দেখা হইবা মাত্র তিনি হাসিমুখে প্রিয় সম্ভাষণ করিতেন। যেখানে
  যাহার যে কেহ আছে সকলেরই কুশল সংবাদ জিজ্ঞাসা করিয়া **তবে** তাহার শিষ্টতা বিরাম লাভ করিত". Against the
  recognised original the only difference is হবে to তবে. The four differences from the printed text
  (পর্যন্ত, হইবা মাত্র, কুশল সংবাদ, তাহার) are the recogniser's spelling and spacing, identical on the
  original.
- Place 2 take t02: "আমি গরিব। আমার যে এমন সৌভাগ্য হবে তা আমি **জানতুম না** ভাই। আমার কুসুম অনেক পুণ্য
  করেছে। তাই তুমি আজ ধরা দিলে". Against the recognised original (recorded on 2 December, no না) the only
  difference is the added না. গরিব for গরীব is the recogniser's spelling on both.
- Place 2 take t01: "আমি গরিব। আমার যে এমন সৌভাগ্য হবে তা আমি **জানতাম** না ভাই। আমার কুসুম অনেক পুণ্য
  করেছে। তাই তুমি আজ ধরা দিলে".

The recogniser shows neither the chandrabindu of তাঁহার nor the long vowel of গরীব on any recording, so
those are untested by it. A recogniser's hearing is not a person's.

## Unit boundary finding (place 1)

Unit `f01s005-007` ends after "…তাঁহার শিষ্টতা"; the words "বিরাম লাভ করিত।" are at the head of unit
`f01s005-008`. The recogniser's word times on the original take support the earlier acoustic reading:
শিষ্টতা ends at 30.30 s, বিরাম starts at 30.62 s, করিত। ends at 31.56 s, and the manifest's unit boundary
is at 30.44 s. In the present cut the cue "…বিরাম লাভ করিত।" therefore probably ends about 1.1 s before
those words do. Not verified by a listener.

## Splice notes for the title owner

**Place 1, scene f01s005.** The pickup is the whole sentence and replaces it at its real pauses: all of
unit `f01s005-007` (take 15.865 to 30.44 s) and the head of unit `f01s005-008` up to the sentence-end
pause (take 30.44 to 31.56 s, about 1.12 s). Keep the pauses before and after. A one-word edit has no
clean cut point: the word runs into its neighbours without a pause.
- Expected change of duration: **-780 ms** (14.619 s of speech in place of 15.399 s).
- Gain: -0.6 dB brings the pickup to the original sentence's loudness. Lead-in to trim: 0.126 s.
- Cue 97 of `film-01.srt` (cue 104 of the full cut) reads তবে and should end with "করিত।"; later cues move.

**Place 2, scene f01s028.** The pickup replaces the whole piece `f01s028-003#1` (segment 1 of unit
`f01s028-003`, 9.52 s). The narrator's lead-in (segment 0) is not touched; the unit is re-joined as before.
- Expected change of duration: **+1379 ms** with the 0.241 s lead-in trimmed (+1620 ms untrimmed).
- Gain: -0.3 dB matches the original; optional. Shortening the inner pauses would edit the performance and
  is the title owner's call.
- Cue 493 of `film-01.srt` (cue 500 of the full cut) reads "আমি জানতুম না ভাই—"; later cues move.

## Adoption (the title owner's steps)

1. Listen to both takes in place; a native listener confirms the corrected words and the fit before a
   master.
2. Run the title's `source-compare` and `rebase-source --against` so that `source.json` carries তবে and
   জানতুম না (`references/production-record.md`, Correcting a published text).
3. Splice by the notes above, re-lay the two shots' timings and cues, rebuild only what moves.
4. Record this batch's credits in the title's own ElevenLabs ledger and `decisions.jsonl` under section
   AF. This lane wrote neither.

## Credits

641 of the 1,200 allowed, as the tool reported each call: speech 222 (65 + 92 + 65), transcription 419
(209 for the original take, 81, 61 and 68 for the three takes). Included plan credits only, no overage.
The account's usage was read at about 06:00 and again at about 06:16 UTC on 22 December, immediately
before the first generation: it covered the batch. No figure of the account is written here. One
generation a take; nothing was repeated to retry.

Two things to know for later batches. A transcription asked on a speech node of the connector returns the
prompt itself with its tags at no charge: that is the text alignment, not a recognition, and both such
results were discarded. A real recognition needs the audio attached as a file, and costs about 5.5 credits
a second of audio; the tool's estimate for the first one (12.77) understated the charge (209).

## Private store

The two proposed takes are in `audio/` beside this file, which git ignores (`.gitignore` here), and in the
private media store: `media-push` uploaded both and `media-check --sha` found both manifest entries present
with their sizes (253,733 and 196,055 bytes). The manifest is `audio/.media.json` (not ignored, so that it
can be committed and the title owner can `media-pull`). The push tool takes a file only while it is
untracked and not ignored by a folder rule, so the ignore rule was put in place after the push. The take
that is not usable was not pushed.

## Limits

- One recogniser; no second recogniser for Bengali was available. No listener has heard anything.
- Timbre and the joins were measured (loudness, pitch, brightness), not heard.
- The page images of the printings were not viewed (`../source-check-20261222.md`).
- No Gemini call and no other paid call. No third take for place 2; no whole-take redo for place 1.
