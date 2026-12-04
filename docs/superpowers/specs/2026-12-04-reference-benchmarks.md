# Reference benchmarks for the earnalism-audiovisual pipeline (4 Dec 2026)

## Evidence and limits

- Observed: ONE reference only, SoRVrgoNmwM ("Aranyak Part 2", KK Chitra Katha, ~33 min, Bengali narration), via one vidIQ `video_watch` (25 credits). The text is vidIQ's model-generated walkthrough, not frame-measured by us. Treat every figure as an approximate target, not a verified measurement.
- NOT observed: SM3IQFgP-d8, f40hldi5luo, TIbLlxwr1cY. YouTube and ytimg are blocked by the proxy and vidIQ credits are spent (5 left). No claim is made about them.
- Owner decision, 4 Dec 2026: the 3D direction is 2.5D parallax on illustrated stills. Real 3D is out of scope (it would change the approved house style).

## Observed in SoRVrgoNmwM

| Dimension | Observation | Benchmark target for eav |
|---|---|---|
| Hook | Title and landscape 0:00-0:19; first cut 0:03; narration enters by ~0:19; an interrupt (gunshots) at 0:38 | First cut within 4 s; narration by 20 s; first pattern interrupt by 40 s |
| Shot length | ~4-7 s typical, range 2-15 s; longer shots on pauses | Median 4-7 s; none over 8 s unless Wan/motion (matches R1-R3) |
| Camera | 2.5D multi-plane parallax on 2D art, gentle pans, slow push-ins on faces, particle effects (dust, leaves, ripples, lamplight) | Depth-layered parallax on every still; one particle or light effect per shot |
| Style | Graphic-novel illustration, earthy palette shifting with story (ochre drought, green monsoon, red fire, blue night) | Palette arc per scene set in the shot plan; character sheet kept consistent |
| Audio | Steady first-person Bengali narration, soft flute/sitar pad, rich ambience, specific SFX on beats; almost no true silence | Music bed plus ambience on every scene; SFX only on plan-marked beats |
| Peak | 68-75% of runtime (15:37-17:35) after a long build | Existing rule R12 (70-85%) is slightly late; allow 68-85% |
| Text | Title card, scene markers, "to be continued", end card with channel logo and call to action | Title card, end card; no per-scene captions unless ordered |
| Retention | Open loop at 4:53, reveal at 14:10, catalyst at 15:38, character climax at 26:18 | At least one open loop or reveal every ~4-5 min of runtime |

## Changes proposed (not yet implemented)

1. Allow the R12 peak window to start at 68%.
2. Add a parallax-depth item to the quality rubric: every non-Wan still has at least 2 depth planes and a camera move.
3. Add a retention check: an open loop or reveal at least every 5 minutes.
4. Add an ambience-bed check per scene.

Items 1-4 touch the eav lane's code and tests, so they go to the eav lane as a request, not a direct edit. A single reference does not justify tightening any hard gate; they ship as warnings until more references are observed.


## Measured from the owner's screen recordings (4 Dec 2026)

Two owner-supplied screen recordings (2940x1912, 60 fps, H.264, no audio track). Cuts were found with ffmpeg scene
detection on 480 px frames at 10 fps (score above 0.18; detections within 0.35 s merged), so cuts shorter than about
0.3 s are not resolved. Each clip also shows the YouTube player chrome, which is ignored here.

| Clip | What it is | Length | Measured |
|---|---|---|---|
| "Youtube Sampl 2" | The first 46.8 s of Aranyak Part 2 (SoRVrgoNmwM), the same video vidIQ described | 46.8 s | One hard cut only, at 40.3 s (wide valley to the protagonist). Before it, 40 s of continuous slow drift and dissolves: flowers to forest, title overlays fading, egrets in flight from about 20 s (animated particles). Frame-to-frame change is small throughout (median 0.004 per 100 ms) |
| "Youtube Sample Click - Animation" | The first 197.2 s of a video essay on the character design of a feature film, built from film clips (not illustration) | 197.2 s | 40 cuts, 41 shots. Mean 4.8 s, median 2.8 s, min 0.9 s, max 19.1 s. Under 2 s: 10 shots; 2-4 s: 15; 4-8 s: 9; over 8 s: 7 |

### What this corrects

- vidIQ's description said Aranyak's first cut is at 0:03 and shots run 4-7 s. Measured: no hard cut for the first 40 s. The title text fades over a slowly moving plate. The vidIQ shot-length figures are not supported for this stretch.
- Confirmed by the frames: the golden-hour flower opening, the title card at about 12-20 s, the banyan tree and white egrets from about 20 s, and the protagonist in a white kurta and brown vest at about 44 s.

### What this does and does not show

- Aranyak's opening is a long-dwell style: slow drift, dissolves and particle motion carry 40 s without a cut. The skill's glide-plus-dissolve shots fit that style; no gate needs to change.
- The essay clip is a different genre (fast, 2.8 s median) and says little about narrated illustrated stories.
- Neither clip has audio, so nothing here measures the score, ducking or loudness. Peak placement cannot be measured from the first 47 s or 197 s of a longer video.
- The third reference (f40hldi5luo) and the fourth (TIbLlxwr1cY) are still unobserved.


## Measured from the owner's recording with audio (5 Dec 2026)

`VID_20261205_010252.mp4`: a 49.7 s screen recording, with AAC stereo 44.1 kHz audio, of the first 50 s of the same video
essay as "Youtube Sample Click - Animation" (the character-design essay built from film clips and narration). Measured
with ffmpeg ebur128 on the decoded audio:

| Measure | Reference | The skill's film master (R10) |
|---|---|---|
| Integrated loudness | -14.6 LUFS | -16 LUFS +-1 |
| Loudness range (LRA) | 2.2 LU (a very even, compressed master) | not yet measured on a finished film |
| True peak | -1.3 dBTP | at most -1.5 dBTP (film), -1.0 (gate) |
| 3 s RMS spread over the 50 s | 5.9 dB (-19.1 to -13.2 dBFS) | not yet measured |
| Silence | no gap longer than 0.4 s below -12 dB of the median level | the skill keeps room tone, never digital silence |

### What this shows and what it cannot

- The reference is mastered about 1.4 LU louder than our -16 LUFS film master and holds a narrow 2.2 LU range. YouTube only turns louder files down, so a -16 LUFS film plays about 1.4 LU quieter than this reference. R10's -16 LUFS is an approved figure; raising it is the owner's decision. Nothing was changed.
- The recording mixes narration over the film clips' own dialogue and music. The narration and the score cannot be separated, so the duck depth, release time and voice-over-music margin of this reference are not measured. Band-level step statistics on the mix were computed but are dominated by the clips' own audio, so no duck figure is claimed.
- This is a different genre from narrated illustrated Bengali stories. Only the mastering figures (loudness, range, peak) transfer.


## Measured from two more owner recordings (5 Dec 2026)

Both are screen recordings with AAC audio. Loudness by ffmpeg ebur128; cuts by scene detection (score above 0.18).
Contact sheets identified the content.

| Clip | What it is | Length | Loudness | LRA | True peak | Cuts |
|---|---|---|---|---|---|---|
| `VID_20261205_010534.mp4` | Opening of the character-design essay built from film clips ("what you want" segment, same essay as the earlier clips) | 36.1 s | -14.7 LUFS | 2.1 LU | -0.6 dBFS | 9 (8.3, 13.3, 15.6, 22, 23, 24.3, 25.7, 31.2, 33.9 s) |
| `VID_20261205_011303.mp4` | Opening of Aranyak Part 2 (the same video as SoRVrgoNmwM) with its audio: flower field, title and credit cards in Bengali, banyan tree | 26.7 s | -17.2 LUFS | 3.5 LU | -7.4 dBFS | none |

### Aranyak opening, 0.5 s RMS (dBFS, mono)

- 0 to 2.5 s: near silence (-50 to -57). Owner: this is a recording artifact (the owner started playback by hand), so it is ignored. Timings below are from the clip start, so subtract about 2.5 s for the video's own timeline.
- 3 to 11 s: steady at -15 to -18 (a spread of about 3 dB).
- 12.5 to 13.5 s and 17.5 to 18 s: dips of 5 to 7 dB, each recovering within 1 s. 23.5 to 24 s: a dip to -25, then a swell to -13 at 24.5 to 25.5 s, then a fade to -27 at the end.
- No hard cut for the whole 26.7 s; the title overlays fade over a slowly moving plate. This matches the earlier silent recording.

### What this shows and what it cannot

- The Aranyak master is quieter (-17.2 LUFS) than the essay (-14.7), and close to our -16 LUFS. Its true peak is -7.4 dBFS, so it carries far more headroom than the -1.5 dBTP our film master allows. This is a screen recording of a player, so the figures include the player's own processing; they are a guide, not the uploaded master.
- The bed holding within a few dB and a swell at the end of the clip support the skill's shape. The opening silence is not evidence of anything. The dips of 5 to 7 dB for about 1 s are consistent with voice or event ducking, but the recording does not let us separate narration from score, so no duck depth, release time or voice margin is claimed.
- The essay clip repeats the earlier essay finding (-14.7 LUFS, LRA about 2). The two references disagree by 2.5 LU, so there is no single "reference loudness"; the choice of -16 LUFS sits between them. No change is made to R10.
- Still unobserved: f40hldi5luo and TIbLlxwr1cY, unless these clips come from them (the contact sheets show only the Soul essay and Aranyak).


## Owner decision, 5 Dec 2026

Film master stays at -16 LUFS (R10 unchanged; true peak at most -1.5 dBTP). The references (-14.7 and -17.2 LUFS) are context only, not a target.
