# Thakurda: two narration pickups (22 December 2026)

**State: NOT GENERATED.** The work stopped before any generation, at the title's own ElevenLabs ceiling.
No audio exists, no credit was spent, nothing under `production/audiovisual/thakurda/` was written. This
folder holds the record (`pickups.json`) and the instructions that apply once the pickups can be made.
Nothing here is accepted media, a release decision or a rights clearance.

## Why it stopped

- The title's frozen contract (`production/audiovisual/thakurda/prove/contract-v1.json`, frozen
  16 December 2026, sha256 `b484b28f…49d3`) sets `hosted_credits_max` to **0**. `AGENTS.md` (owner,
  17 December 2026): a title's own ceiling in its frozen contract still binds.
- The ElevenLabs ledger holds 35,066 credits for this title, all dated 2 to 14 December, before the
  freeze; none since. Remaining under the ceiling: 0.
- The two pickups need 184 and 130 characters a take: 314 credits for one take each at one credit a
  character (about 157 at the rate the ledger records for this model since 12 December), 628 in the worst
  case of two takes each. The connector's transcription also spends credits, so it is held as well.
- The account's usage was read on 22 December 2026 at about 06:00 UTC: it covers the batch (included plan
  credits, no overage). The figure is not written here.

What lifts the stop: the owner's words giving this title a hosted-credit figure in a new contract
version. A new version is needed anyway, because R-STORY-01 names `source.json` by its content hash
(which the text correction changes) and its list of deviations is closed at freeze.

## What was established without spending

1. **How the two units were made** (full detail in `pickups.json`): model `eleven_v3`, one generation a
   take, default voice settings (empty), speed 1.0, mp3 44.1 kHz mono as delivered, no text normalisation
   and no spoken-form respelling for these takes; the text sent was the tagged script file.
   - Place 1: unit `f01s005-007`, inside take `f01s005-t02` (narrator voice `j5PhP1QJv2DvlhRv3mEv`, tag
     `[amused]` before the sentence).
   - Place 2: unit `f01s028-003`, segment 1, which is the whole of take `f01s028-t02` (character voice
     `2jEx4hVYePE2ZcBrZfqj`, tag `[joyfully, through tears]`).
   - No later redo job (u1 to u7) replaces either unit.
2. **What the original speaks at 05:30.** No recogniser could be run (the hosted one is held by the
   ceiling; the local models are English only; a free multilingual model could not be fetched). The text
   sent has হবে. A waveform reading agrees: the consonant after করিয়া is voiced throughout with a dip of
   about 7 to 10 dB and no closure, where a known ত in the same recording (শিষ্টতা) dips about 36 dB with
   the voicing broken. So the recording is consistent with **হবে**, not তবে. This is an analysis, not a
   recogniser's output and not a person's hearing.
3. **What the original speaks at 27:24.** The earlier recorded recogniser output for the take has no না
   (quoted in `pickups.json`). Not run again.
4. **A unit boundary that looks misplaced (new finding).** By the same reading, unit `f01s005-007` ends
   after "…তাঁহার শিষ্টতা", and "বিরাম লাভ করিত।" sits at the head of unit `f01s005-008` (about 1.1 s),
   before the real sentence pause. The slice was made on a 0.18 s pause at 30.44 s of the take; the 0.63 s
   sentence pause is at 31.56 s. If a listener confirms it, the cue "…বিরাম লাভ করিত।" ends about 1.1 s
   early in the present cut and "এই জন্য কাহারও" shows over those words. Ten seconds of listening at
   05:30 to 05:36 settles it.
5. **Baseline figures of the two original sentences** (duration, loudness, true peak, pitch, rate), ready
   for comparison with a pickup.

## When the pickups can be made

Requests are prepared word for word in `pickups.json` (`pickup_request_prepared`): the same voice id,
model and empty settings as the original, one generation a take, at most two takes a sentence, the second
only if the first fails verification. A pending generation is polled, never repeated.

- Place 1 has a choice the integration owner and the title's owner must make. A lone sentence is not a
  take of the takes plan, and `eleven reserve` refuses a script whose words are not the take's. The
  title's own route is a redo of the whole take `f01s005-t02` (456 characters, round 2 of 3) after the
  source is rebased, with only this sentence used from it. The lone sentence is cheaper (184 characters)
  but has no sentence before it to set the pace and tone.
- Place 2 is the whole take, so it is an ordinary redo of `f01s028-t02` (round 2 of 3).

Verification owed for each take: the hosted recogniser word by word (তবে; জানতুম না), a second
recogniser if one for Bengali can be had, the same measurements as the baseline, and then **a native
listener**. A model's or a recogniser's hearing is not a person's.

## Splice instruction for the timeline owner

Before adoption the title's owner runs the title's own correction rule: save the named later printing,
`source-compare`, then `rebase-source --against` (`references/production-record.md`, Correcting a
published text). The record names the printing each corrected word comes from (`pickups.json`,
`corrected_word_from`).

**Place 1, scene f01s005.** Replace the whole sentence "ছেলে হইতে … বিরাম লাভ করিত।".
- If finding 4 is confirmed, the sentence is all of unit `f01s005-007` (14.575 s, sha256 `09ee555d…5bad`)
  **and** the first 1.12 s of speech of unit `f01s005-008` with the pause after it (to about 1.75 s into
  its first piece, sha256 `3c23542d…`; in the take: 15.865 s to about 31.88 s). The rest of unit
  `f01s005-008` stays.
- If finding 4 is not confirmed, replace unit `f01s005-007` alone.
- Expected change of duration: about 0 ms from the wording (হবে and তবে have the same length); a new
  generation of a 15.4 s sentence can still differ by a few hundred milliseconds, so re-time from the
  delivered file. This is an estimate, not a measurement.
- Captions: the cue "কুশলসংবাদ জিজ্ঞাসা করিয়া হবে / তাঁহার শিষ্টতা বিরাম লাভ করিত।" (05:05.407 in
  `film-01.srt`, cue 97; cue 104 at 05:30.240 in the full cut) reads তবে; its end and the start of the next
  cue move with the audio.

**Place 2, scene f01s028.** Replace segment 1 of unit `f01s028-003` only (the old man's speech, 9.52 s,
piece sha256 `6feb88d6…cf67`; it starts 8.906 s into the unit after a 606 ms seam with a 40 ms crossfade).
The narrator's lead-in (segment 0) is not touched.
- Expected change of duration: about +150 to +300 ms for the added না, plus the same take-to-take
  variation. An estimate; re-time from the delivered file. The 1345 ms seam after the unit can take it or
  the later units move.
- Captions: the cue "আমি জানতুম ভাই—" (27:00.086 in `film-01.srt`, cue 493; cue 500 at 27:24.919 in the
  full cut) reads "আমি জানতুম না ভাই—"; the two cues after it in the unit move with the audio.

Level and tone: match the pickup to the neighbouring speech by ear and by the baseline figures (place 1:
-17.3 LUFS, true peak -1.7 dBTP, pitch median 156 Hz; place 2: -13.2 LUFS, true peak -0.7 dBTP, pitch
median 187 Hz), with the room tone the title's cast file records.

## Private hand-off (prepared, not sent)

No audio exists, so the hand-off set holds only the two request texts and a manifest with their sha256
and sizes, in the session's scratch folder (`sprint/thk-pickups/handoff/`). When pickups exist, the route
used for earlier private media is the media store: the integration owner copies the accepted-for-review
audio into a folder it owns, runs `media-push`, commits only the `.media.json` manifest and names the
commit to the title's owner, who runs `media-pull`.

```
D=docs/media-studio/direction/thakurda/pickups-20261222/audio
mkdir -p "$D" && cp <scratch>/sprint/thk-pickups/handoff/*.mp3 "$D"/
cd skills/earnalism-audiovisual/software
python3 -B -m eav.cli media-push  --root ../../../docs/media-studio/direction/thakurda/pickups-20261222 ../../../$D
python3 -B -m eav.cli media-check --root ../../../docs/media-studio/direction/thakurda/pickups-20261222 --sha ../../../$D
git add ../../../$D/.media.json        # the manifest only
```

Care: the `.gitignore` media block covers `production/**` only, so audio under `docs/` is **not** ignored;
never `git add` the folder itself. `media-push` under a `docs/` root has not been tried here.

## Limits

- No pickup, so no take hash, duration, recogniser output or comparison.
- No hosted transcription, no Gemini call, no other paid call.
- The waveform readings (items 2 and 4) are one analyst's reading of spectrograms and level curves; they
  are not verified by a recogniser or a listener.
- The page images of the printings were not viewed (see `../source-check-20261222.md`); the two later
  transcriptions are unproofread.
- A native listener's confirmation is owed for both places before anything enters a master.
