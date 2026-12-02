# Score bed provenance: ঠাকুর্দ্দা (route `vcsl`)

Bed: `56704ee3-26a0-4fce-8770-29e0b0d76069.wav` (the title's single chapter unit), sha256
`965f51b0c19e7146c137e63d85fc92b88b693fdaa18cd819b23fa52e0dc9bfa5`, 1617.742 s, stereo 24 kHz PCM16.
Made 2 Dec 2026, locally, no network, no provider call, no cost.

## What it is
An original computer-arranged chamber accompaniment (D A E F question, harp answer, F E A D return; Dadd9, Cadd9,
B-flat major-seven, G minor, Asus, D open-ninth) rendered by `skills/earnalism-video/software/editorial_score.py`
(version `moon-score-v12-editorial-orchestration`, over `final_chamber_score.py`). Instruments: piano and concert harp
one-shots only. No drums, no percussion, no vocals, no pads, no imported melody, no external composition.
The toolkit's fixed label inside the composer's JSON ("Light, Seen Again") is the toolkit's own composition name, not this title.

## Sample licence (cleared route)
- Collection: Versilian Community Sample Library (VCSL), Versilian Studios LLC / VCSL contributors, revision
  `c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e` (https://github.com/sgossner/VCSL), licence **CC0-1.0** (public-domain dedication;
  commercial use, mixing and distribution permitted, no attribution required).
- Local copy: `skills/earnalism-video/software/assets/music/vcsl-piano-harp-v1/` (`LICENSE`, `README.md`, `manifest.json`).
  The composer verified every sample's sha256 against `manifest.json` and the CC0 text before rendering.
  manifest.json sha256 `b1e624aeb7ebb7a4032f2dcc99a25eb6fd13229331132c1aabc6e62993e12e32`;
  LICENSE sha256 `a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499`;
  README.md sha256 `6f7214a188f106c917d6503748485413c3e47cf56bce69f82beb9d16aa0894a9`.
- Samples used (12 of the pack; file, sha256 prefix; full rows and URLs in `../compose/composed.provenance.json` `third_party_samples`):
  piano A1, C2, D2, E2, F#2, A#2, D3, E3, A#3 (Kawai grand, GPiano_sus_*_v1_rr1_Player.wav); harp D4, F4, A4 (KSHarp_*_mf1.wav).
- Route record for the evidence draft (`eav.cli._music_licence("vcsl")`): route `vcsl`, licence `CC0-1.0`.
- This records file identity and the licence the pack carries. It is not a rights clearance of the title and certifies nothing
  about rights, R2/CDN, merchant or release; the owner's approval and the per-title clearance record stay separate.

## How it was made (cues at measured boundaries)
- Narration measured from the imported takes of job `narration-elevenlabs-4c5a4e84` (with its -u1 and -u2 redo jobs) by the
  same code bundle-audio uses (`eav.cli._measured_track`): 178 units, 28 scenes, narration ends 1610.942 s. Saved in
  `../measured-timing.json` (`../measure_narration.py` reproduces it). Narration was not changed or re-timed.
- bundle-audio plays the bed under the voice from bed time 0 = narration time 2.5 s (INTRO_BED_AFTER_S 4.0 - BED_RELEASE_S 1.5),
  so every cue is placed at narration time - 2.5 s (`../compose_bed.py`).
- One cue kind per scene (editorial_score scene diagrams, alternating colour: D/Cadd9/Asus/Bb maj7/G minor harmonies), from the
  measured scene start/end; speech intervals (timestamps of the 178 units, not audio) soften attacks that land on words.
- Authored silences at literary turns (narration time): chapter break 741.0-744.7 s (end of the first chapter, heading of the
  second); the turn 1277.0-1321.2 s (he laughs, sees Kusum weeping, her outburst; the composer's eclipse silence continues to
  1326.9 s); "I sat a long while in silence" 1484.6-1488.3 s; the old man weeps 1578.0-1583.0 s. The composer also authors short
  rests in its "phases" scenes (about 4.5 s each). Hush cores measured digital silence.
- Composed to narration end - 1.2 s (1609.742 s) so the closing D open ninth (narration 1606.8 s) and harp tonic ring out inside the
  bed's span; then 8 s of silence appended (`ffmpeg apad`, no other processing) so the bed (1617.742 s) is longer than the 1610.942 s
  narration. Composer output sha256 `de7696017ae8fc54bccf4805403db070da108651a325649cd32910671855a5da` (`../compose/composed.wav`).
- Composer sources: editorial_score.py sha256 `9db8382ba99d35893bbf0f77ef7d2cf2c1ee1789edcd9447271c5a98ffb9b6e5`;
  final_chamber_score.py sha256 `ee63903e363b750df531a7db5e621f5eb77c6d935a385020d61b41cb58cb5c93`.
- Mastering by the composer: -34 LUFS target, 24 kHz stereo; bundle-audio re-levels the bed to 24 LU under the voice and ducks 6 dB under speech.

## Status
Private candidate. No human listening to the scored mix has happened; instrumental quality and fit are unreviewed.


## Revision 2 (2 Dec 2026)
The bed was regenerated with 40 s of trailing silence (was 8 s): 1649.742 s against 1610.942 s of narration. Reason: the under-bed no longer restarts after the intro window (audiovisual lane, mix.master_audiobook), so the bed must cover intro window + narration. Same VCSL CC0 sources and cues; `python3 compose_bed.py <new dir> vcsl/56704ee3-26a0-4fce-8770-29e0b0d76069.wav`.
