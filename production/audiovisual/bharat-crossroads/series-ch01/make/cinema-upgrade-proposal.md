# Bharat Chapter 1: cinema-upgrade proposal (10 Dec 2026)

Status: **proposal only.** Nothing spent, no plan changed, no record written. Written by the analysis fork for root.
Owner direction: "use all the available capabilities like Kling, seedance, veo, blender as and where applicable".

## Where the film stands
344 shots, 1,278 s: 308 glide (1,107 s), 22 hosted (98 s, all Veo 3.1 Lite), 14 sketch (73 s). The glide shots are mostly the right treatment: about 67 are top-down map inserts, about 114 are still lifes of files, ledgers, scales, chairs and desks, and 73 are under 2.5 s. Hosted video only earns its credits where the shot's subject *moves in the real world* (flame, cloth, water, steam, dust, wind-blown snow, vehicles, crowds from behind) or where the first minutes decide retention.

## What runs where (checked 10 Dec)
| tool | route | state |
|---|---|---|
| Veo 3.1 Lite / Fast, Seedance 2.5, Veo 3.1 | vidIQ credits, `import-hosted` works | ready; film cap 2,640 (1,300 used), month 3,600 (1,300 used); vidIQ account shows 1,344 credits left |
| Kling 4, Veo 3.1 (ElevenLabs), Runway 4.5 | ElevenLabs credits | terms recorded, **but `cmd_import_hosted` in `eav/cli.py` is still hard-wired to vidIQ** (`hosted.PROVIDER`, `r["vidiq_job_id"]`, lines 11429-11483): a non-vidIQ clip cannot be imported until root patches it. The route also needs a public image URL for the start frame (`needs_public_image_url`), i.e. the picked still would be published, or uploaded through ElevenLabs' asset upload. No owner credit cap exists for ElevenLabs. |
| Blender | local, 0 credits, terms recorded | **cannot run here:** no `blender` binary, no `bpy`, and about 3.1 GB of disk free. Needs a machine with Blender installed. |
| Canva Create Video | Canva credits | terms recorded; not proposed (look does not match the film's hand-inked style). |

## Real prices (free quote calls)
vidIQ, 720p: Veo 3.1 Lite 4/6/8 s = 40/60/80 credits; Veo 3.1 Fast 4/6 s = 120/180; Veo 3.1 4/6 s = 320/480; Seedance 2.5 4/5/6/8 s = 180/220/260/360. (HappyWan 6 s = 84 and MiniMax H3 6 s = 36 exist but are not accepted models.)
ElevenLabs `estimate_only` (one clip, 5 s prompt; currency INR): Kling 4 = 7,120 credits (about Rs 113.9); Kling 3 Pro = 5,090 (Rs 81.4); Seedance v2.5 = 14,003 (Rs 224), so Seedance belongs on vidIQ (220), not ElevenLabs. The estimate calls left three empty flows in the ElevenLabs workspace (no charge). `account_get_usage` shows only the narration character quota (214,704 of 441,650 used); whether video credits share that pool is not visible, and any Kling clip could eat narration allowance. Owner number for ElevenLabs: none, so counts are reported, never refused.

## Ranked, budgeted upgrade list (vidIQ only, fits the cap)
Budget: 2,640 cap - 1,300 used = 1,340 headroom; 10% of the cap (264) kept as reserve; 1,076 spendable. Proposed: **Tier 1 = 760, Tier 2 = 280, total 1,040; 300 credits stay as retake reserve.** 18 shots, 68.5 s of film (hosted share goes from 7.7% to about 13%). Models are as the routing matrix ranks them; Lite keeps the new clips matching the 22 already imported, and its 40 to 60 credit clips leave room for retakes.

| tier | shot | shot s | model | clip | credits | why | gate risk |
|---|---|---|---|---|---|---|---|
| 1 | f01s025-2 | 4.52 | seedance-2.5 | 5 s | 220 | The film's emotional peak (Nehru's funeral): a vast faceless crowd in white is the one beat where true crowd motion beats parallax; Seedance 2.5 is the routing's multi-subject pick. | medium: faces (crowd_far; expect_no_face), 5 s clip vs 4.524 s shot |
| 1 | f01s002-9 | 2.76 | veo-3.1-lite | 4 s | 40 | Midnight-1947 beat: rows of oil lamps; flame flicker is exactly what a depth-parallax still cannot give. | low-medium: flicker could trip the flash gate |
| 1 | f01s019-3 | 2.80 | veo-3.1-lite | 4 s | 40 | Tricolour lifting in steady wind: cloth is the clearest case for real simulated motion; the flag is an icon the film returns to. | medium: Ashoka Chakra and stripe order must survive (check frame by frame) |
| 1 | f01s006-7 | 5.27 | veo-3.1-lite | 6 s | 60 | A lamp that burns steadily while a storm darkens: the calm-against-storm image the narration is about; needs live flame and cloud. | low |
| 1 | f01s001-5 | 2.98 | veo-3.1-lite | 4 s | 40 | Opening hook (first 75 s decide retention): the film's first mountain image should breathe. | low |
| 1 | f01s001-14 | 3.30 | veo-3.1-lite | 4 s | 40 | Opening hook: layered ranges under stars with drifting cloud. | low |
| 1 | f01s001-15 | 1.97 | veo-3.1-lite | 4 s | 40 | Opening hook: a long line of tiny distant figures crossing the dark; the walking is the shot (faceless by scale). | medium: figures may merge or sprout detail; expect_no_face |
| 1 | f01s020-4 | 4.03 | veo-3.1-lite | 6 s | 60 | Column of soldiers from behind in the snow: marching is kinetic; backs only, no faces. | medium: marching gait/limbs; first retake could move to Kling (optional list) |
| 1 | f01s021-6 | 5.13 | veo-3.1-lite | 6 s | 60 | Column of trucks and soldiers on a dusty road: vehicle motion and dust plume. | low-medium |
| 1 | f01s010-12 | 4.24 | veo-3.1-lite | 6 s | 60 | Wind plume off a Himalayan crest at dusk: the cleanest hosted subject (cf. the two already hosted). | low |
| 1 | f01s026-4 | 5.37 | veo-3.1-lite | 6 s | 60 | Closing coda image: ridges at blue nightfall; the film's last wide image should move quietly. | low |
| 1 | f01s019-7 | 3.85 | veo-3.1-lite | 4 s | 40 | Rotary press rollers racing: machine motion is dull as a parallax still, vivid as video. | high: video models invent type on newsprint; plan says blank rolls, so a lettered result is a retake; 4 s clip is tight (96 frames vs 94+1) |
| 2 | f01s015-17 | 4.93 | veo-3.1-lite | 6 s | 60 | The film's central device is the hand-inked map: a sable brush laying a wash is its signature motion. | high: brush/hand artefacts, top-down; if Lite fails try Seedance 5 s (220) only with owner approval of the extra headroom |
| 2 | f01s010-7 | 4.51 | veo-3.1-lite | 6 s | 60 | Two equal teacups: the steam is the whole shot. | low |
| 2 | f01s014-8 | 2.96 | veo-3.1-lite | 4 s | 40 | Indus Waters Treaty beat: water moving through the headworks gates. | low |
| 2 | f01s014-7 | 2.97 | veo-3.1-lite | 4 s | 40 | Braided river aerial for the same sequence. | low |
| 2 | f01s013-4 | 3.61 | veo-3.1-lite | 4 s | 40 | Suez Canal at dawn: ships moving in file. | low-medium: ship geometry |
| 2 | f01s026-1 | 3.23 | veo-3.1-lite | 4 s | 40 | Quiet coda: white petals moving on an empty avenue. | low |

Prompt sketches (motion words only; the action must start in the first second because only the first shot-length of the clip is used; each prompt ends with the film's look and "no faces"):
- **f01s025-2**: Locked-off wide from far behind. The vast crowd in white lining the avenue sways and shifts slowly, a few banners and flowers lift in the breeze, thin dust and haze drift. No one turns. Hand-drawn illustration look, no lettering, no faces.
- **f01s002-9**: Near-static close view. Every oil-lamp flame along the balustrade flickers and sways softly, warm light breathing on the sandstone. Camera barely drifts. Hand-drawn illustration look, no lettering, no faces.
- **f01s019-3**: Locked-off medium. The tricolour lifts and ripples in a steady wind, cloth folding in long waves, sky unchanged. Hand-drawn illustration look, no lettering, no faces.
- **f01s006-7**: Locked-off. The small brass oil lamp burns steady on the stone windowsill, flame gently moving; outside the window storm cloud darkens and rain streaks begin. Hand-drawn illustration look, no lettering, no faces.
- **f01s001-5**: Very slow push over the snow ridgeline; spindrift lifts off the crests, pale band of dawn brightens. Hand-drawn illustration look, no lettering, no faces.
- **f01s001-14**: Layered mountain ranges under stars; thin cloud drifts between the ridges, a faint glow grows at the horizon. Hand-drawn illustration look, no lettering, no faces.
- **f01s001-15**: Extreme wide, locked-off. The long single line of tiny distant figures with packs moves steadily across the dark slope, snow drifting. Hand-drawn illustration look, no lettering, no faces.
- **f01s020-4**: Locked-off wide from far behind. The column of soldiers in heavy greatcoats walks away down the snow slope, breath and snow drifting. Hand-drawn illustration look, no lettering, no faces.
- **f01s021-6**: Locked-off wide from far behind. The column of army trucks and soldiers moves slowly along the dusty road, dust drifting. Hand-drawn illustration look, no lettering, no faces.
- **f01s010-12**: Locked-off. A long snow plume streams off the dark ridge crest in the wind, dusk light deepening. Hand-drawn illustration look, no lettering, no faces.
- **f01s026-4**: Locked-off. Snow lifts off the cornices at blue nightfall, stars appear one by one. Hand-drawn illustration look, no lettering, no faces.
- **f01s019-7**: Close on inked rollers; blank rolls of newsprint race through, steady mechanical rhythm. Newsprint stays blank. Hand-drawn illustration look, no lettering, no faces.
- **f01s015-17**: Top-down locked-off. A sable brush lays a band of warm ochre wash along the edge of the map, the wash spreading and darkening as it dries. No hand visible. Hand-drawn illustration look, no lettering, no faces.
- **f01s010-7**: Close locked-off. Thin steam rises from both cups and drifts, lamp light soft. Hand-drawn illustration look, no lettering, no faces.
- **f01s014-8**: Locked-off. Water pours through the row of iron sluice gates into the canal, spray and ripples. Hand-drawn illustration look, no lettering, no faces.
- **f01s014-7**: Slow aerial glide. The braided river winds through barren mountains, light moving on the water. Hand-drawn illustration look, no lettering, no faces.
- **f01s013-4**: Locked-off wide. Cargo ships move slowly in file along the canal at dawn, wakes spreading. Hand-drawn illustration look, no lettering, no faces.
- **f01s026-1**: Locked-off. Scattered white petals stir and drift across the empty avenue at dusk. Hand-drawn illustration look, no lettering, no faces.

Identity and history rules respected: every candidate is faceless (landscape, object, vehicle, crowd or marching column seen from behind). No real person's face is animated; Nehru stays in the graphite sketches. Crowds use `crowd_far` and `expect_no_face`. Every start frame is the shot's own picked still. Sound is left to the sound/score work: hosted clips' audio is not used.

## Optional list (needs an owner number or more headroom)
1. **Retake/headroom extras on vidIQ (280 credits):** f01s022-12 ridge (6 s, 60), f01s005-4 far trucks on the mountain road (4 s, 40), f01s007-12 lamp by the register (8 s, 80), f01s001-7 knife-edge ridge (4 s, 40), f01s005-9 soldiers climbing from behind (6 s, 60). Needs the film cap above 2,640 or the retake reserve spent.
2. **Kling 4 for the three body-motion shots** (the routing ranks Kling first for action): f01s020-4 marching column, f01s001-15 line of tiny figures, f01s025-2 funeral crowd (alternative to Seedance). 5 s clips at 1080p, 7,120 ElevenLabs credits each (about 21,400 for three, about Rs 342). Blockers: the `import-hosted` patch, public start-frame URLs, and an owner number for ElevenLabs credits.
3. **Veo 3.1 full** only for one hero shot (f01s002-9 lamps, 4 s = 320 vidIQ credits): about 8x the Lite price for the same style; not recommended.
4. **Blender (free once installed elsewhere):** the "ink line drawn on the map" beats (f01s006-12, f01s010-11, f01s019-5, f01s009-12, f01s014-6) are data-driven line draws, which a 3D or procedural render does better than video models. A CPU line-reveal in the style of the existing `sketch_reveal.py` would do the same at 0 credits and can run here; root's call.

## Leave on glide
Top-down map and atlas inserts (about 67), still lifes of files, ledgers, scales, chairs, desks and dossiers (about 114), empty chambers and corridors, shots under 2 s, shots whose point is printed or dialled detail (radio dial, envelopes, telegrams: video models invent lettering), and the 14 sketch shots. Parallax on a still is the right grammar for them and costs nothing.

## Blocked or risky
- Non-vidIQ providers cannot import until `cmd_import_hosted` is patched (root's file).
- Blender cannot run in this container.
- Every conversion changes `approved.hosted_shots`, so each of the 12 affected scenes needs a re-approval after an independent review (root-autonomous per the 5 Dec amendment).
- The two scenes with open work (f01s001, f01s002) are also touched by the sketch and score forks: do these edits after they finish, record.json is shared.
- Gate risk concentrates in f01s019-7 (lettering on newsprint), f01s015-17 (brush/hand), f01s019-3 (flag chakra), f01s001-15 and f01s020-4 (figures). Plan the 300-credit reserve for these.

## Next commands for root (not run)
Per affected scene S in {001, 002, 006, 010, 013, 014, 015, 019, 020, 021, 025, 026} (cd skills/earnalism-audiovisual/software, R = this root):
1. In `film/film-01/shots/fS.input.json` set `"motion": "hosted", "hosted_res": "1280x720"` on the listed shots (drop `camera`), then
   `python3 -m eav.cli plan-shots --root R --film 1 --scene fS` and, after the independent review, `... --approve --by root --reviewer <reviewer>`.
2. For each shot: upload the picked still (`vidiq_upload_image`), `vidiq_generate_video` with the model, duration, `resolution 720p`, `startFrameUrl` and the prompt above; poll `vidiq_job_poll`; download to `hosted/fS/<key>.mp4`.
3. Write `hosted/fS/hosted.json` (schema `eav.hosted-clips/1`, provider vidIQ, the job id, credits, sha256, `start_still_sha256`, `expect_no_face` for crowds and columns) and run
   `python3 -m eav.cli import-hosted --root R --spec hosted/fS/hosted.json`.
4. Re-assemble affected scenes with `film --film 1 --shots`, then `qc` and `film-score`.
