# Sound cues: foley and ambience on the word that asks for them

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

The score (`cue`) answers the story's emotion; sound cues answer its *nouns and verbs*. When the narrator says
"coins", "thunder", "tore the cloth", the matching sound lands on that word's onset, not near it, and the music
leaves room for it. `eav/soundcues.py` proposes the cues; the `cue --fx` stage mixes them.

## The contract

1. **Word times in.** The scene's words as `{t, start, end}` seconds, from the narration as heard (the re-timed
   scene wav). Exact: a forced alignment or a transcription with word timestamps (ElevenLabs
   `creative_transcribe_audio`, Whisper-style). Estimated: spoken units `{start, end, text}` (what
   `scene-voice` and `timing.json` keep), whose words share each unit's span by character weight; good to about
   ±0.15 s, which is audible on a sharp foley hit. Prefer alignment for any scene with a hard sound (a slam,
   a shot, thunder); the estimate is enough for a bed or a long ambience.
2. **Lexicon.** `references/soundcue-lexicon.json` maps stems (English and Bengali, with case endings:
   "জল", "জলে", "জলের") to library sound names, a role (foley, ambience, peak), a gain and fades. Stems shorter
   than 3 letters never match; look-alike words are listed so they do not.
3. **Onset alignment.** Each sound's own transient is measured (`transient_s`) and the sound is placed so its
   hit, not its file start, lands on the word's onset (`ONSET_FRACTION` of the way into the word for a stop
   consonant, 0 for a vowel start). Foley is spaced (minimum gap), thinned in dense passages and skipped when a
   sound has no licence record.
4. **Peak rest.** A word marked `peak` (for instance a death, a verdict) sets `peak_at`: the score drops out
   there (`cue`'s silence rule); foley around it is held back.
5. **Ambience as bed, not wallpaper.** `--base-bed` names a quiet bed under the whole scene; word-triggered
   ambience swells in on its word and out after it, never above the narration.

## Run it

```sh
python3 -m eav.cli sound-cues --words <scene words or units .json> --library <title>/sfx \
    --seconds <scene length> --lang bn --base-bed day-room-tone.wav --out specs/<scene>.fx.json
python3 -m eav.cli cue --root <title root> --film 1 --scene <scene id> --stems <music job> --fx specs/<scene>.fx.json
```

The printed report lists `time  sound <- word`; read it, listen to the cue mix, then record the decision in
`decisions.jsonl` (sound names are root's call under autonomy; a sound not in `licences.json` is never placed).

## What it will not do

It does not choose or buy sounds (the library and its licences are the owner's), does not invent a sound for a
word the lexicon lacks (add the stem and a licensed file), and does not replace the independent review of the mix: a cue that
fights the voice is cut, and the lesson goes to `lessons.md`.

## Measured audio acceptance (`audio-check`)

`python3 -m eav.cli audio-check --master M --narration N --music MU --script S --transcript T --contract <contract.json> --out report.json`
runs the film contract's audio tests by measurement: R-C1 word error rate of a transcript the caller supplies against the
script (normalised the same way on both sides; it never transcribes), R-C2 master integrated loudness and true peak (the
existing `mix.measure`) and the narration stem's 3 s short-term floor, R-C3 the music stem's margin under the narration.
The last two use only windows that are at least half speech (`--min-speech-fraction`), speech being found in the stem
above -45 dBFS (or from the transcript's word times with `--words-timing`). Thresholds come from the contract's R-C1..R-C3 text
when each reads unambiguously, or from `--max-wer`, `--integrated-target`, `--integrated-tolerance`, `--max-true-peak`,
`--min-short-term`, `--min-margin`. A missing input is `not_run`, never a pass: exit 0 needs every check that ran to pass
and none skipped (`--allow-missing` accepts a partial report; a failure is never excused). It does not judge pronunciation or voice.
A threshold or window option (`--silence-db`, `--bridge-s`, `--min-speech-fraction`) that is not a finite number inside its
range is refused before anything is measured (`STOP:`, exit 2, no report): a NaN threshold would pass whatever was measured.
In the word comparison a sign that starts a number is part of the word (-178, +178 and 178 are three words) and
combining marks are kept, so words that differ only by a vowel sign or an accent differ; hyphens between words and
punctuation still do not count.
