# Root's check of the unit-boundary candidate of The Selfish Giant (2026-12-18T12:39Z)

Codex's candidate (its commit f5e72173, `prove/unit-boundary-candidate-20261218.json`): one continuous excerpt of the take
(sha256 9eeb4785…58220) at source samples [1396426, 2565233) at 44.1 kHz, with the unit join marked at sample 1859582 and the
audio left uncut.

Checked here, on the same take, with this container's decoder (ffmpeg 6.1.1, `-f f32le -acodec pcm_f32le`, mono, 44.1 kHz):

| Item | Value | Verdict |
|---|---|---|
| Decoded length | 3,552,696 samples | equals Codex's |
| Excerpt length | 1,168,807 samples = 26.50356 s | equals Codex's |
| Start 1396426 | inside the pause-safe interval 1363894–1429201 | inside |
| Join marker 1859582 | inside 1834389–1884776 | inside |
| End 2565233 | inside 2537387–2593080 | inside |
| RMS over ±60 ms at start, join, end | -84.9, -85.1, -85.0 dB | silent, as Codex measured |
| Whole-take PCM sha256 with this decoder | 4fdb25b3a52517b45fd4342e39d4b64ca4dc4224067d95f4ee31ff883d3f5bbf | differs from Codex's cdf7976c… |
| Excerpt PCM sha256 with this decoder | cd23fca3992c936a3df394978c836dee43fc37b6bf84a6cf0a045aef7eb7bb85 | differs from Codex's ca5d1494… |

The two decoders (ffmpeg 6.1.1 here, a later major version there) give the same number of samples and the same levels at
the three points, but not the same float bytes. Root therefore does not assert byte identity with Codex's private WAV; the
hashes above are this decoder's. Sample positions, not decoder bytes, are what the candidate binds.

This is arithmetic and a level measurement. It is not a listening test, and the excerpt is not an accepted cut or a duration
cap. A person's listen of the excerpt, the staging and the route forecast remain the workstream's open items.
