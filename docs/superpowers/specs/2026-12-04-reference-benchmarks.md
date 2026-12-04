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
