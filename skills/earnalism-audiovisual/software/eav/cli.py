"""earnalism-audiovisual orchestrator: one title root, one production record, one next action.

  python3 -m eav.cli init <source.json> --root <dir> [--slug <maison-edition-slug>]
  python3 -m eav.cli plan --root <dir>
  python3 -m eav.cli rebase-source <corrected export.json> --root <dir> --reason "<why>"
                         [--against <saved real source text> --against-name "<which printing>"]
                         (--against is needed when a word changes: every changed reading must stand in it)
                         (a corrected revision of the SAME edition: same language, units and paragraph
                          count per unit; maps plan anchors by position, refreshes plan text, keeps
                          scene ids and still keys; supersedes never-run film narration built from the
                          old text and marks imported film narration stale; the old export stays as
                          source-<old revision>.json)
  python3 -m eav.cli job <narration|stills|music|reel_clips|film_clips> --root <dir> --rates <rates.json>
                         [--film N | --reel N] [--spec <spec.json>] [--clause "..."]
                         (narration/stills forecast over 3600 s: built as chunks <id>-c<i>of<n>, each
                          its own job of <= 3600 s; the caps are checked once for the sum)
  python3 -m eav.cli job <stills|film_clips> --root <dir> --rates <rates.json> --film N --film-wide
                         --job-id <slug>-<kind>-fNN   (ONE job for the whole film: every scene's
                         specs/<scene>.<kind>.json composed into jobs/<job id>.spec.json, keys <scene>-<n>; built
                         once every scene is ready; or --spec with "scenes": [...]; the row lists the scenes)
  python3 -m eav.cli job <stills|film_clips> ... --job-id <slug>-<kind>-fNN-rN --within-reserve <estimate sha256>
                         (orchestrate's automatic film-level fix: refused with exit 3, nothing built or reserved, unless
                         the owner decided that estimate and the whole forecast fits the reserve it recorded, less what
                         the film's other fix jobs used; tested under the ledger lock; stills -r1/-r2, film_clips -r1)
  python3 -m eav.cli job sfx --root <dir> --rates <rates.json> [--film N] --spec <sfx.json> [--job-id <id>]
                         ({"sfx": {"<name>": "<search words>"}}: a CPU-only Colab job (its forecast CU is the CPU rate times its hard stop) that fetches CC0 or
                         author-released public-domain sounds from Wikimedia Commons into sfx/<job>/ with licences.json;
                         needs units_per_hour_cpu in rates.json; then `cue --fx` uses them; references/film-recipe.md)
  python3 -m eav.cli job retouch --root <dir> --rates <rates.json> --film N --spec <retouch.json>
                         [--job-id <id>]  (inpaint masked regions of imported stills; candidates;
                         references/visual-style.md, Retouch)
  python3 -m eav.cli job edit --root <dir> --rates <rates.json> --film N --spec <edit.json>
                         [--job-id <id>]  (Qwen-Image-Edit-2511 instruction edits of imported stills
                         with up to 2 reference images; candidates; references/visual-style.md, Edit;
                         an item's "mask": {"boxes", "grow", "feather"} repaints only those boxes)
  python3 -m eav.cli job edit --root <dir> --rates <rates.json> --refs --spec <edit.json> [--job-id <id>]
                         (reference-v1: a masked fix of near-miss sheet or plate candidates, keys anchor-*/plate-*,
                         target refs; references/reference-pipeline.md, Fixing a near-miss sheet or plate)
  python3 -m eav.cli job narration --root <dir> --rates <rates.json> [--film N | --reel N]
                         --expressive [--directions <directions.json>] [--voice <OWNER_SELECTED
                         storyteller preset>] [--list-units]   (storyteller style, references/earnalism-voice.md)
  python3 -m eav.cli job narration --root <dir> --rates <rates.json> --audition <audition.json>
                         (one Colab job: 3 passages x candidate storyteller presets + the current preset)
  python3 -m eav.cli import-take <film-NN|reel-N> --root <dir> --scripts <dir of <key>.txt> --audio
                         <dir of <key>.mp3> --engine elevenlabs --model eleven_v3 --voice-id <id>
                         --voice-name "<name>" --credits <credits used>
                         (ElevenLabs: one tagged-script take per scene, key = scene_id; a reel's
                         one take is keyed by its target; references/earnalism-voice.md)
  python3 -m eav.cli split-passages film-NN --root <dir> --out <dir> [--cps 13]
                         (writes the untagged <scene>-p<NN>.txt passages of 15-30 s to tag for Eleven v4)
  python3 -m eav.cli import-take film-NN --root <dir> --scripts <dir of <scene>-p<NN>.txt> --audio
                         <dir of <scene>-p<NN>.mp3> --engine elevenlabs --model <model_id of <root>/voice.json>
                         --voice-id <id> --voice-name "<name>" --credits <credits used> [--cps 13]
                         [--profile voicecheck-profile.json] [--scene ID] [--accept PID=reason] [--no-retime]
                         (Eleven v4: each passage retimed (pauses matched to punctuation by position; --no-retime
                         keeps an already-retimed, owner-endorsed take as it is, recorded) and voicechecked, the
                         scene joined to film/film-NN/voice/<scene>.wav with a 0.85 s lead-in and a 2 s tail; a
                         failed passage blocks the join; after 3 different failed takes of a passage the owner
                         decides; --accept joins it on a recorded reason)
  python3 -m eav.cli scene-timing --root <dir> --film N --scene ID [--min-pause 0.3 --threshold-db -38]
                         (the measured clause timing of the scene voice for plan-shots, its lead-in and tail:
                         film/film-NN/shots/<scene>.timing.json; each clause boundary's pause is matched to its
                         punctuation by position, unpunctuated breaths stay inside their clauses, and a boundary
                         with no pause near its words stops)
  python3 -m eav.cli episodes --root <dir> --film N --plan
                         (3-5 minute episodes on scene ends, acts from chapter headings: film/film-NN/episodes.plan.json;
                         film --shots then writes film.episodes.json, bundle-film carries it; refused once the owner
                         approved the plan)
  python3 -m eav.cli episodes --root <dir> --film N --score
                         (the episode score E1-E4, gate 80: quality/episodes-NN.json from the cut, the shot plans, the shot
                         scores and root's turn review; writes quality/episode-review-request-NN.json for root)
  python3 -m eav.cli episodes --root <dir> --film N --approve --by <owner> --quote "<words>" [--accept-episode-score <n>]
                         (the owner's ONE approval per title: records episodes/owner_approved bound to the mp4, film.episodes.json,
                         the shot score report, the episode score and the spend; refuses on any stale hash or a film score
                         below 80 not accepted; orchestrate never runs it)
  python3 -m eav.cli episodes --root <dir> --film N --supersede --by <owner> --reason "<why>"
                         (the owner withdraws that approval so the film may be re-planned)
  python3 -m eav.cli shot-score --root <dir> --film N [--scene ID] | --request --kind stills|film_clips |
                         --fix-spec --kind stills|film_clips --round N
                         (the 0-100 shot score, pass 75: quality/shots/<scene>.json from the gates and root's adherence
                         review; --request writes the contact sheets and review requests root answers; --fix-spec writes
                         specs/fNN.<kind>-rN.json with only the shots to regenerate; free CPU, nothing is spent)
  python3 -m eav.cli film-estimate --root <dir> --film N --rates <rates.json> [--candidates 1|2|3]
                         [--wan-res 896x512] [--record --by <owner> --quote "<words>"]
                         (read-only: the film's R1-minimum plan priced batched; Modal within the title's remaining
                         cap, the rest in Colab CU against the title and month caps; --record is the owner's)
  python3 -m eav.cli scene-voice <narration job> --root <dir> --film N [--rates <rates.json>]
                         (owner-approved narration, any engine the quality gate holds: the film's current job, freshly
                         scored >= 80, named with its takes in docs/OWNER_TASKS.md; every scene sliced from the Listen track with a 0.85 s
                         lead-in and a 2 s tail into film/film-NN/voice/<scene>.wav, its manifest and timing)
  python3 -m eav.cli job film_clips --root <dir> --rates <rates.json> --resume <job_id> [--from <partial download>]
                         (reserves the rest of a job a hard stop cut short, then writes its resume notebook)
  python3 -m eav.cli job <narration|stills> --root <dir> --rates <rates.json> --replace-chunk <closed chunk id>
                         (rebuilds only that chunk's items as <chunk id>-r<k>; the group keeps its other chunks)
  python3 -m eav.cli job narration --root <dir> --rates <rates.json> --redo-units <job_id>:<unit_key>[,<unit_key>...]
                         (a suspect_truncated unit voiced again: only those units of an imported film narration
                          job or chunk, same text/voice/generation/model, as <job_id>-u<k>; forecast, caps,
                          ledger and modal-request like any job (--colab-units 0 on Modal). Its import checks each
                          new take against the source job's median: a take that passes supplies the unit to
                          film/bundle-audio/preview in place of the old one (narration/unit_replaced event; the
                          old take stays on disk; `retire <redo job>` reverts it); a take still suspect is
                          recorded (unit_redo_suspect) and the unit keeps its take and its flag)
  python3 -m eav.cli audition --root <dir> --rates <rates.json> [--from <title slug | cast.json>] [--job-id <id>]
                         [--style-audition]
                         (Bengali multi-voice casting: each of the 6 Indic Parler-TTS Bengali speakers reads
                          the same 3 short passages of a real story (one narration sentence, one male and one
                          female line of dialogue, from that title's specs/cast.json) as narration job
                          audition-<hash> under target `audition`; forecast, caps, ledger and modal-request like
                          any job; never any title's narration. After import: audition/<job_id>/<Speaker>/ and
                          per-speaker truncation/rate stats. The owner then records 2 male + 2 female voices in
                          references/voices.json. With --style-audition: the expressive layer of a cast with
                          `tone` instead (calm narration, a sad/fear narration line, two character lines with
                          different emotions, in the chosen voices with their composed descriptions), as job
                          style-audition-<hash>; same forecast, caps, ledger and modal-request flow)
  python3 -m eav.cli import <job_id> --root <dir> --from <folder|archive> [--units <CU>]
                         [--archive-sha256 <sha>]           (reel_clips)
  python3 -m eav.cli exchange-stage <job_id> --root <dir> [--account <id> --bucket <name>]
                         (uploads inputs.zip to R2, prints the two Maison presign commands)
  python3 -m eav.cli exchange-stage <job_id> --root <dir> --signed <presign output file>
                         (checks the signed URLs, writes jobs/<job_id>/exchange.json)
  python3 -m eav.cli exchange-collect <job_id> --root <dir> --units <CU Colab shows>
                         [--account <id> --bucket <name>]   (downloads outputs.tar, then import)
  python3 -m eav.cli plan-month --month YYYY-MM --rates <rates.json> [--demand FILE] [--pick SLUG ...] [--forecast SLUG=USD ...] [--json]
                         (read-only month report: Modal spent against the cap, ElevenLabs credits free, film-tier pause)
  python3 -m eav.cli modal-reconcile --root <dir> --usd <US$ Modal's usage page shows> --month YYYY-MM [--rates <rates.json>]
                         (records the real bill; the month-cap check uses it + later settled estimates + open forecasts)
  python3 -m eav.cli retouch <key> --root <dir> (--target film-NN|reel-N | --film N | --reel N)
                         --region x,y,w,h[:ellipse|rect|ink|text] [--region ...] --reason "<what is removed>"
                         (small defects only: each region <= 3% of the still, all <= 6%; paints them over
                          from the surrounding texture at $0, deterministically, into
                          stills/retouch/<key>-<n>.png; it supplies the key while its source import
                          stays current; a second retouch of the key starts from the first)
  python3 -m eav.cli retouch-undo <key> --root <dir> (--target ... | --film N | --reel N) --reason "<why>"
                         (retires the key's newest current retouch; kept on record)
  python3 -m eav.cli modal-run <job_id> --root <dir> --request [--download <dir>] [--dry-run]
                         (ONLY inside the modal-jobs workflow: needs --request and GITHUB_ACTIONS=true, else exit 3; write a
                          request with modal-request. Below: what the workflow's run does)
                         (runs the built notebook headlessly on a Modal GPU (L4, or L40S for stills); --dry-run only checks and prints the plan;
                          leaves the job folder `import` expects; refuses (exit 3) past the UTC-month (shared) or the
                          lifetime title Modal cap of rates.json; keeps --colab-units (the CU Colab already showed for the job)
                          on the Colab caps and releases the rest of its CU reservation (Modal is capped in USD only);
                          appends the actual spend to the ledger; then import/close take --units only for Colab work
                          after the move)
  python3 -m eav.cli modal-request <job_id> --root <dir> --colab-units <CU, 0 if none> [--backend modal|runpod]
                         (--backend runpod: the runpod-jobs workflow runs it on a RunPod Secure Cloud pod;
                          same caps, row, R2 exchange, fetch and settle: references/runpod-route.md)
                         (no Modal access here: the same checks, move and pending worst-case row as modal-run,
                          then production/audiovisual/modal-requests/<job_id>.json for the modal-jobs workflow,
                          which runs `r2-probe`, `modal-run --request` (caps re-checked for the run month) and
                          `r2-upload` (`modal-replay` re-applies a result after a push conflict); root commits
                          and pushes the request. A request refused before Modal was contacted releases its
                          row and restores the job's CU reservation)
  python3 -m eav.cli modal-request <job_id> --root <dir> --abandon --reason "<why>"
                         (a `running` request whose run never reached Modal (no modal_contacted_at): refused,
                          its pending row released and the CU reservation restored)
  python3 -m eav.cli section-s-void <job_id> --root <dir> [--outcome <file under the root>]
                         (the one-time section S exception only: records the void after six confirmed no-GPU Colab
                          attempts (the allocation client's events and outcome file, the pinned ledger's open tagged
                          reservation); refuses, changing nothing, otherwise; builds, starts and settles nothing)
  python3 -m eav.cli modal-fetch <job_id> --root <dir> [--into <dir>]
                         (a finished request: download its job folder from private R2, sha256-verified; never imports)
  python3 -m eav.cli modal-settle <job_id> --root <dir> --usd <billed> [--run <run_id>]
                         (reconcile from the Modal bill: the job's pending row(s), else its one unbilled finished
                          row, or the named run; the row records billed: true and keeps estimated_usd)
  python3 -m eav.cli supersede <job_id> --root <dir> --reason "<why it never ran>" [--group]
                         (a chunk only with --group: every never-run chunk of its group together)
  python3 -m eav.cli close <job_id> --root <dir> [--units <CU Colab shows>] --reason "<what happened>"
  python3 -m eav.cli retire <job_id | chunk group id> --root <dir> --reason "<what replaced it>"
                         [--discard-finished]
                         (kept on record, never used as current by film/bundle-audio/reels/next/status;
                          every job of it imported, closed, superseded or failed on Modal (closed here
                          first); refused while one has a pending Modal row or an open request, or a
                          finished (ok) Modal run: re-request or import it; --discard-finished: the
                          owner gives those paid outputs up)
  python3 -m eav.cli touchup --root <dir> --film N --spec <touchup.json> --job-id <id>
                         (local OpenCV repaint of hand-placed boxes of imported stills: inpaint,
                         recolor, fill, clone; one <key>--c1 candidate + <key>--mask per item; a scene-bound
                         item may name {"job", "file", "frame": N}: frame N of a recorded take of that scene)
  python3 -m eav.cli touchup --root <dir> --refs --spec <touchup.json> --job-id <id>
                         (reference-v1: the same repaint of near-miss sheet or plate candidates of imported
                         refs jobs, keys anchor-*/plate-*; op "heal" removes an object with retouch's fill, $0)
  python3 -m eav.cli clip-touchup --root <dir> --film N --spec <clip-touchup.json> --job-id <id>
                         (local OpenCV repaint of one recorded mask in every frame of imported Wan clips into
                         NEW clips: fill along a direction or inpaint; sha256 of source and output, motion gate;
                         then adopt binds the touched clip to its shot)
  python3 -m eav.cli glide <image> <depth.png|depth.npy|-> <out.mp4> --seconds S [--zoom 0.12 --pan-x 0 --pan-y 0
                         --ease both|in|out|none --flat --sweep down-left|down-right --drain]
                         (no --root: a layered 2.5D camera glide of one still, 1920x1080 at 24 fps; "-" = flat)
  python3 -m eav.cli retime <take.mp3|wav> <out.wav> --text <script text file> [--seed 0 --cuts 1.2,3.4]
                         (no --root: pauses detected, re-timed by punctuation, filled with the take's room tone;
                         prints JSON with the cut times mapped into the new timeline and the new duration)
  python3 -m eav.cli cue --root <dir> --film N --scene ID --stems <imported music job id> --tonic D --pick
                         (the scene's own music job only; measures its stems and saves the drone/solo/phrase choice,
                         each within its family (item "role", else the word in its key), to music/<job>/cue-pick.json)
  python3 -m eav.cli cue --root <dir> --film N --scene ID --stems <music job id> [--drone K --solo K --phrase K]
                         [--voice <retimed wav>] [--fx <fx.json>]
                         (the scene's soundtrack: needs the approved shot plan and every fx file's licence record in
                         a licences.json beside it (CC0 or author-released public domain); cuts = shot starts, peak = plan peak;
                         voice default film/film-NN/voice/<scene>.wav, writes film/film-NN/audio/<scene>.mix.wav
                         (stereo, -16 LUFS, <= -1.5 dBTP) and <scene>.mix.json. fx.json: {"ambience": [...], "foley": [...]}
                         entries {"path","at","gain_db","fin","fout","start"?,"dur"?}; gain_db = the clip's RMS dBFS)
  python3 -m eav.cli lookbook-check --root <dir> [--bible <world-bible.json>]
                         (period check of the bible's period_and_place, clean_frame and character lines against
                         references/period-lexicons.json before any stills; prints findings, exit 1 on any;
                         job stills runs it too, with the prompts, and a reason in picks/gate-overrides.json
                         {"period:<term>": "<reason>"} lets a term stand)
  python3 -m eav.cli claims --root <dir> --film N
                         (the claims ledger gate: film/film-NN/claims.json, schema eav.claims/1; every on-screen date,
                         number, quotation and label of the film's approved shot plans has a verbatim cite in the pinned
                         chapter text, with the book's own hedge; one line per problem, exit 5; also prints the shot
                         lint's L12? advice for the ledger's people; reads only)
  python3 -m eav.cli series-pack --root <dir> --film N [--clearance F] [--sensitivity F]
                         (the release pack: film/film-NN/release-pack.json, schema eav.release-pack/1, status `held` or
                         `ready_for_owner_review` only; held unless the claims gate passes, every shot has a clean faceless
                         face verdict, every item of references/series-sensitivity.json is cleared in the owner's
                         sensitivity.json, the legal clearance verifies and the production record was built from the outline.md and
                         episodes/ on disk (script_ok); prints the reasons; exit 5 when held, 0 when ready)
  python3 -m eav.cli plan-shots --root <dir> --film N --scene ID [--bible <world-bible.json>] [--rates <rates.json>]
                         [--approve --by <name> --reviewer <name> [--allow-wan-over N --reason <text>]]
                         (the paper edit, R11: lays film/film-NN/shots/<scene>.input.json out on its measured timing,
                         writes <scene>.json and the two-column <scene>.av.md and prints rules R1-R3 (hard) and
                         R7?/R8? (soft: "?" = reviewer must look, never a refusal). The input is written by Claude
                         and an independent reviewer; the code never invents content:
                           {"timing": [{"start","end","text"}, ...]  measured clauses, re-timed narration seconds
                            (optional: else <scene>.timing.json of scene-timing, its length_s included),
                            "spine", "fidelity" (R7 note), "motifs": [...], "peak": {"shot": n, "at": s},
                            "shots": [{"beats": [first, last], "subject", "framing", "motion": wan|glide|static|hosted|sketch,
                              "layer": present|memory|imagined, "transition_in": cut|dissolve|match|slide,
                              (slide, opt-in: a hard-edged 0.6 s xfade slideleft; "callouts", opt-in: [{"text","at","dur","pos"}],
                              a rounded keyword label inside the shot, at/dur in seconds from its start, pos upper-left|
                              upper-right|lower-left|lower-right; R14 keeps it in the safe area, see eav/callouts.py)
                              "bible_refs": [character keys], "camera": {"move","zoom","pan_x","ease"} (glide),
                              "wan_res": "1280x704"|"896x512" (wan), "actions": [one per 6 s] (a wan shot over 6 s),
                              "hosted_res": "1344x768"|"1280x720" (hosted: a vidIQ clip imported by import-hosted, never
                              a Wan shot; owner-approved 7 Dec 2026, references/hosted-clips.md),
                              "sketch": {"person", "label": "NAME|pencil illustration"} (sketch: a pencil portrait drawn
                              locally from a CC0/public-domain photo, imported by import-sketch; owner decision 7 Dec 2026),
                              "sound": {"sfx": [...], "music"},
                              "plants": [earlier shot n] (the peak shot),
                              "cut_at": seconds (optional: the cut before this shot, inside the measured pause that
                                precedes it, instead of the pause's middle)}]}
                         R12 (the cheap-film limit, owner 29 Nov 2026): at most max_wan_shots_per_scene wan shots (the
                         title's orchestrate.json, else rates.json film_max_wan_shots_per_scene, else 1); the line printed
                         also gives the scene's estimated US$ (Modal rates of --rates or the rates.json orchestrate.json
                         names). Approved plans are not re-judged.
                         --approve records approved {by, at, reviewer}; the two names must differ and rules R1-R3 and
                         R12 must pass. --allow-wan-over N (the owner's override, needs --approve, --by and --reason)
                         approves a plan whose wan shots number exactly N (refused if it is within the limit) and records
                         {limit, allowed, wan_shots, by, reason}; only the owner gives it, orchestrate refuses it. A job spec that declares "scene" is refused until its plan is approved.)
  python3 -m eav.cli voicecheck <take...> --expected S[,S...] [--profile profile.json] [--prev-tail <wav>] [--out <dir>]
                         [--transcripts transcripts.json --sources <dir of <take-stem>.txt>]
                         (no --root: the narration redo gate; writes <take-stem>.voicecheck.json beside each take (or into --out)
                         with pass, failures and metrics; exits 1 if any take fails. Without --profile the book
                         profile is measured from the given takes and saved as voicecheck-profile.json; REDO RUNS MUST
                         PASS --profile <that file>. --expected is one value for all or one per take; --prev-tail is
                         the take before the first listed one, for the join check. With --transcripts (Whisper, from
                         templates/words_cell.py.txt) and --sources the `words` CER check runs; without a matching transcript it
                         is recorded as NOT RUN, never as a pass; import-take --transcripts does the same per passage)
  python3 -m eav.cli pick --root <dir> --job <stills|retouch|touchup|edit job id> --choices <{"<key>": N} json file>
                         (after review: one candidate per <key>--cN still; film uses only picks)
  python3 -m eav.cli adopt --root <dir> --spec <adopt.json> [--scene ID]
                         (G1: bind media that already exists to one scene's APPROVED shots, 0 CU, idempotent:
                         {"scene", "sources": {"<job>": {"root": <title root>} | {"folder": <pilot job folder>}},
                          "stills": {"<scene>-<n>": {"job", "file"} | {"file", "reason", "from"?: {"job", "file"}}},
                          "clips": {"<n>": {"job", "takes": [take, continuation...], "art"?: {"file", "reason"}}},
                          "depth": {"<scene>-<n>": {"job", "file": "<stem>.depth.png"}},
                          "music": {"job", "keys"?, "roles"?: {"<key>": drone|solo|phrase}}}
                         every file verified by sha256 against the job's recorded import (or a pilot job folder's
                         own COMPLETE outputs manifest and inputs.zip); hand-copied files need a reason and are
                         traced; takes keep their motion verdict (gated now if none); a depth map binds only to the
                         still it was made from; picks, licences and provenance are recorded)
  python3 -m eav.cli import-hosted --root <dir> --spec <hosted.json>
                         (owner-approved hosted route, 7 Dec 2026, references/hosted-clips.md: a clip per `hosted` shot of one
                         scene's APPROVED plan, made on vidIQ (MiniMax H3 768p, Veo 3.1 Lite/Fast 720p) from the picked still;
                         re-hashed, refused unless the owner recorded the model's terms (references/hosted-terms.json),
                         900 credits per film and 3,600 per month are hard caps, same motion and face gates and a drift
                         check against the start still; 0 CU, no provider call)
  python3 -m eav.cli import-sketch --root <dir> --spec <sketch.json>
                         (owner decision 7 Dec 2026, references/film-recipe.md "Sketch shots": a clip per `sketch` shot of
                         one scene's APPROVED plan, drawn locally by scripts/sketch_reveal.py --photo from a CC0 or
                         public-domain photograph; re-hashed, 1280x720, covers its shot by measured fps, label
                         "NAME|pencil illustration"; photos listed in film/film-NN/sketch-rights.json; no gates; 0 CU)
  python3 -m eav.cli hold --root <dir> --film N --keys k1,k2,... [--clear]
                         (shots with no approved still: the film shows the scene's nearest approved still;
                         a picked edit of a held key releases that key)
  python3 -m eav.cli film --root <dir> [--film N] --logo <png> --end-card <png>
                         (--score <wav> --score-route vcsl|ace-step:<job_id> | --cues-job <id>)
                         [--accept-qc <unit_key,...>]  (suspect_truncated units the owner heard)
         cinematic: film --root <dir> --film N --logo <png> --end-card <png> --shots --title T --author A
                         [--burn] [--fonts <dir>]  (approved shots/<scene>.json + audio/<scene>.mix.wav)
                         [--scene ID]  (one scene's own cut, film/film-NN/film-NN-<ID>.mp4, for its review)
  python3 -m eav.cli reel <n> --root <dir> --script <script.json> [--hashtags ...]
  python3 -m eav.cli reel <n> --root <dir> --plan-shots           (after reel narration import)
  python3 -m eav.cli reel <n> --root <dir> [--score <wav> --score-route ...] [--accept-qc <unit_key,...>]
  python3 -m eav.cli score <job_id> --root <dir> [--redo --rates <rates.json>]
                         (signal-level narration quality score 0-100 of the current takes (redone ones
                          included), as the mix plays them: quality/<job_id>.json and a quality/scored
                          event; lines grouped redo/listen. --redo below the gate (80) builds one
                          job narration --redo-units per chunk (never a unit in a pending redo, at most
                          3 rounds per unit). film, bundle-audio and preview refuse an expressive title
                          whose current score is missing, stale or below 80 unless --accept-score <the
                          exact score> (owner, recorded))
  python3 -m eav.cli film-score <film_id> --root <dir>
                         (film quality score 0-100 of the assembled film (film runs it too, advisory):
                          quality/film-NN.json and a quality/film_scored event; findings grouped by fix
                          (regenerate_still:<key>, retime, remix, rerender, listen). qc and social refuse
                          a film whose latest score is missing, stale (mp4 sha256) or below 80 unless
                          --accept-film-score <the exact score> (owner, recorded))
  python3 -m eav.cli qc --root <dir> [--accept-film-score <score>]
                         (cinematic films also run the face gate per scene on the media recorded in the cut:
                         qc/<scene>-faces.jpg, qc/faces/<scene>/; a double or missing pupil on a still, or held over
                         3 (double) or 4 (missing) sampled frames of a take, fails unless picks/gate-overrides.json has
                         "faces:<key>": reason; a pick changed since the cut fails until film --shots rebuilds it; a
                         shot with a character but no face judged is listed as not judged)
  python3 -m eav.cli edgegate <clip|folder> ... [--out <dir>] [--fresh] [--step N]
                         (no --root: the outline gate: dark outline loss round a figure, flicker, smear, fade over a take;
                         <key>.edges.json and the sheet <key>.edges.png; thresholds uncalibrated: a finding is a
                         review unless the loss is large and persistent; media untouched)
  python3 -m eav.cli facegate <clip|still|folder> ... [--out <dir>] [--fresh] [--expect-face | --expect-no-face]
                         (no --root: double/missing pupils, eye asymmetry, eyes off the face (takes only), morphing
                         eyes, LED-like glows; <key>.face.json and the face close-up sheet <key>.faces.png; media
                         untouched; --expect-face: a file with no face judged is a review finding;
                         --expect-no-face: a faceless documentary still fails when a face is found or the file
                         cannot be read, and the face.json carries faces_found; a pass means none was found, not
                         that none exists; not with --expect-face)
  python3 -m eav.cli fetch-models [--dir <dir>]
                         (no --root: the only networked step of the identity gate; downloads the YuNet and SFace weights
                         pinned in software/models-identity.txt over HTTPS, checks size and sha256 and renames each into
                         place as <name>-<sha256[:12]>.onnx; default dir $EAV_MODEL_DIR, else production/audiovisual/models;
                         a mismatch deletes the partial file and exits 2)
  python3 -m eav.cli calibrate --gate face|motion|identity --labels <labels.json> [--base <repo root>] [--propose] [--record]
                         (no --root: runs the gate on owner-reviewed labelled media and counts tp/fp/tn/fn; --propose
                         tries a small grid of clear-fail thresholds and keeps the fewest false alarms among those that
                         miss no known-bad item; --record writes references/calibration/<gate>-thresholds.json for the
                         gate's current thresholds only when they miss nothing, with calibrated_on = the labels' sha256)
  python3 -m eav.cli calibrate --gate face --carry-over <measured.json>   (labelled files gone: measured old-vs-new carry-over)
  python3 -m eav.cli status --root <dir> [--scene ID]   (--scene: that one scene's route, not the film's first scene)
  python3 -m eav.cli bundle-audio --root <dir> --out <bundle dir> [--profile audiobook|film]
                         [--frame-dir <dir of title.wav, author.wav, closing.wav>]
                         (--score-dir <dir> --score-route vcsl|ace-step:<job_id> | --dry)
                         [--accept-qc <unit_key,...>]
  python3 -m eav.cli bundle-film --root <dir> --film film-NN --unit-id <uuid> --out <bundle dir>
                         (faststart MP4 + WebVTT + film.json for Maison private R2)
  python3 -m eav.cli preview --root <dir> --bundle <bundle dir> --out <preview dir>
                         (public preview clip of chapter 1: <= 120 s, <= 2 MiB, 96 kbps MP3)

Every command ends with "Next: ..." -- the one action the owner (or Claude) takes next.
Reels: script -> reel narration (measured) -> --plan-shots (ceil(narration / 5.04 s) Wan clips)
-> keyframe stills -> reel_clips batches of <= 5 shots (one Wan job each) -> reel.
The CLI wraps the eav modules; it spends nothing, runs no GPU work, never marks legal clearance
and never publishes. Exit codes: 0 ok, 2 stop, 3 budget exceeded, 4 import held, 5 QC failure.
The allowance ledger is shared by every title and pinned in record.json at init (--ledger,
else $EAV_LEDGER, else <root>/../allowance-ledger.json); later commands refuse any other path.
The 60 CU title cap is lifetime (title-caps.json pinned at init, or beside/above the ledger, sets a title's own cap);
the 100 CU cap is per calendar month; both are Colab-only.
Modal (the one route: modal-request, the modal-jobs workflow, modal-run): modal_month_cap_usd of rates.json
per UTC month shared by every title, and modal_title_cap_usd per title over its whole life (a
title's entry replaces it, for the titles named in rates.json modal_title_cap_usd_overrides), in
dollars only; both are read from --rates or the rates.json beside the ledger and never defaulted. Modal runs
narration, stills, music, film_clips, retouch and edit (the last three on the GPU their build manifest prefers).
"""
import argparse
import importlib
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import uuid
import zipfile
import zlib
from datetime import datetime, timedelta, timezone
from decimal import ROUND_CEILING, Decimal
from pathlib import Path, PureWindowsPath

from . import languages
from . import budget, colab_jobs, exchange, film, film_bundle, importer, mix, qc, reel, scenes, take
from . import site, soundcues, spoken
from . import adopt, bankcue, calibrate, callouts, cliptouch, compose, cue, edgegate, facegate, glide, hosted, identitygate, motiongate, passages, periodcheck, retime, scenevoice, shotlint, shotplan, sketch, touchup, voicecheck
from . import (adherence, cast, eleven, eleven_import, episodes, expressive, jobunits, film_quality, filmestimate, modal_requests, modal_run, monthplan, runpod_run, motionsample,
               narration_join, preview, quality, shotscore, social, stillreview)
from . import learnrules, motionplan, orchestra
from .record import Record, sha256_file
from .text import estimate_seconds, sentences
from .voice import CONTINUOUS, EXPRESSIVE, _segments, _style, block_parts, unit_anchors, unit_boundaries, voice_units

PROG = "python3 -m eav.cli"
ROSTER = (Path(__file__).resolve().parents[3] / "earnalism-audiobook-go-live" / "references"
          / "final-voice-roster.json")
STORY_PROFILE = {c: languages.story_profile(c) for c in languages.codes()}   # references/languages.json
STORYTELLER_ROSTER = Path(__file__).resolve().parents[2] / "references" / "storyteller-voices.json"
OWNER_SELECTED = "OWNER_SELECTED"
AUDITION_TARGET = "audition"
REFS_TARGET = "refs"   # the job target of a reference-v1 sheets job (refs/refs.json holds its frozen picks)
EVIDENCE_SCHEMA = "earnalism.audiovisual-clearance-evidence.v1"
EVIDENCE_DRAFT = "audiovisual-clearance-evidence.draft.json"
SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")
SHA = re.compile(r"[0-9a-f]{64}")
FILM_LUFS, REEL_LUFS, LUFS_TOL, TP_MAX = -16.0, -14.0, 1.0, -1.0
STAGING_NOTE = ("Staging with attach_audiovisual_audio currently needs --profile film until the importer change in "
                "docs/interface-notes/2026-11-27-audio-bundle-sentences-chapters.md lands.")
FRAME_UNITS = ("title", "author", "closing")  # the audiobook's spoken opening and closing word
LOOP_MIN = 0.8
HOOK_ONSET_MAX_S = 0.2
REEL_HEAD_DB = -40.0   # a reel's head edge is cut at the level qc.speech_onset measures the hook at
MP3_END_SLACK_MS = 50
TAKE_JOB = "narration_take"   # artifact kind of an imported ElevenLabs take job (its manifest)
TOUCHUP_JOB = "touchup_job"   # artifact kind of a local touch-up job (its manifest)
ADOPT_JOB = "adopted_job"     # artifact kind of an adoption (G1): already-imported media bound to one scene's shots
TOUCHUP_SCHEMA = "earnalism.audiovisual-touchup.v1"
TAKE_ENGINES = {"elevenlabs": ("eleven_v3",)}  # owner decision 2026-11-24
TAKE_AUDIO = (".mp3", ".wav")
VOICE_SETTINGS = "voice.json"   # the title's voice settings: {"model_id": "<the owner-chosen Eleven v4 model id>"}
TAKE_SCHEMA = "earnalism.audiovisual-take-import.v1"
PASSAGES_SCHEMA = "earnalism.audiovisual-passages.v1"
RETOUCH_DIR = "retouch"  # <root>/stills/retouch/<key>-<n>.png


if __name__ == "__main__":
    # Run as `python -m eav.cli` this module is `__main__`; a module that does `from . import cli` would load a second
    # copy whose Stop main() does not catch (make, make-quote printed a traceback, 16 Dec 2026). One module, one Stop.
    sys.modules.setdefault("eav.cli", sys.modules["__main__"])


class Stop(Exception):
    def __init__(self, message, next_action, code=2):
        super().__init__(message)
        self.next_action, self.code = next_action, code


# ---------------------------------------------------------------- state helpers
_MONTH = None  # test injection only; there is deliberately no --month flag


def _requested_ledger(args):
    path = args.ledger or os.environ.get("EAV_LEDGER")
    return Path(path).resolve() if path else None


def _ledger(rec, args) -> budget.Ledger:
    """The ledger pinned in record.json at init, relative to the record root (R17); any other
    path is refused, so a moved or copied checkout keeps the same caps."""
    pinned = rec.data.get("ledger")
    if not pinned:
        raise Stop("this record has no pinned allowance ledger", "Re-run init for this title root")
    if Path(pinned).is_absolute() or PureWindowsPath(pinned).is_absolute():
        raise Stop(f"record.json pins the ledger by an absolute path ({pinned}); it would be missed "
                   "from another checkout and the caps would read 0",
                   f"Re-run init for this title root so the ledger is pinned relative to it: "
                   f"{PROG} init <source.json> --root <new root> --ledger <the shared ledger>")
    path = (rec.root / pinned).resolve()
    asked = _requested_ledger(args)
    if asked is not None and asked != path:
        raise Stop(f"ledger {asked} differs from the ledger pinned at init ({path}); the "
                   "allowance cannot be split across ledgers",
                   "Drop --ledger / unset EAV_LEDGER and rerun")
    caps = rec.data.get("title_caps")   # G11: a title-caps.json pinned at init, relative to the root
    caps = (rec.root / caps).resolve() if caps else None
    if caps is not None and not caps.is_file():
        raise Stop(f"record.json pins the title caps {caps}, which does not exist; the caps are never assumed",
                   "Restore that title-caps.json (the owner's caps), then rerun")
    return budget.Ledger(path, caps=caps)


def _require_reservation(ledger, job_id, rec) -> None:
    """Stop before any download or import when the pinned ledger holds no open reservation for the job, naming the
    ledger file read (clips-f01s014-fix-r1: the reservation was written only into a worktree's copy of the ledger)."""
    entry = next((e for e in ledger._load() if e["job_id"] == job_id), None)
    if entry is None or entry["state"] != "reserved":
        raise Stop(f"Import held: job {job_id} has {'no reservation' if entry is None else 'no open reservation (' + entry['state'] + ')'} "
                   f"on the ledger this root pins, {ledger.path}. Nothing was downloaded or imported.",
                   f"Find where the job was reserved (a reservation written into another checkout's or a worktree's "
                   f"copy of the ledger is not seen here) and record it on {ledger.path}; never rerun the job to get "
                   f"past it. {PROG} status --root {rec.root}", code=4)


def _already_done(rec, ledger, job_id):
    """What our own records say about a finished job_id, or None: a SETTLED entry for it on the pinned ledger, or
    record.json showing it imported or collected (owner, 29 Nov 2026: clips-f01s014-fix-r2 ran twice after its Drive
    folder was cleared and settled at 3.43 CU against a 2.13 forecast). A reserved, unsettled entry is not a finished
    job: `job` reserves first and `exchange-stage` comes after."""
    found = []
    entry = next((e for e in ledger._load() if e["job_id"] == job_id), None)
    if entry is not None and entry["state"] == "settled":
        found.append(f"the ledger {ledger.path} holds a settled entry for it ({entry['units']:g} CU settled)")
    how = [word for word, stage, result in (("imported", "import", "accepted"), ("collected", "job", "exchange_collected"),
                                            ("collected from Modal", "job", "modal_collected"))
           if any(e["stage"] == stage and e["result"] == result and e["detail"].get("job_id") == job_id
                  for e in rec.data["events"])]
    if how:
        found.append(f"{rec.root / 'record.json'} shows it {' and '.join(how)}")
    return "; ".join(found) or None


def _refuse_done(rec, ledger, job_id, kind, fix_of=None) -> None:
    """Stop `job <kind>` and `exchange-stage` before anything is reserved, written or uploaded for a finished job, or
    for an id already used by a superseded or closed job. `fix_of`: the id the operator passed when job_id is one
    session of it (a split film job), so the hint names that id's next fix."""
    what = _already_done(rec, ledger, job_id)
    if not what:
        return
    nxt = budget.next_fix_id(fix_of or job_id)
    hint = (f"{PROG} job {kind} --root {rec.root} ... --job-id {nxt} (a first attempt has no suffix; -r1 is the "
            "first fix, -r2 the second)")
    known = next((j for j in _jobs(rec) if j["job_id"] == job_id), None)
    ended = known and (_ended(known) or known["unfinished"])
    entry = next((e for e in ledger._load() if e["job_id"] == job_id), None)
    unused = entry is not None and entry["state"] == "settled" and not entry["units"] and "record.json shows" not in what
    if ended or unused:   # superseded, closed or a failed build: the id is spent even if nothing (useful) ran
        how = (("superseded" if known["superseded"] else "closed") if known and _ended(known) else
               "superseding or closing" if ended else "")
        state = f"; {rec.root / 'record.json'} shows it {how}" if how else ""
        raise Stop(f"Refused: job id {job_id} is already used: {what}{state}. A job id is never reused; nothing was "
                   "built, reserved, uploaded or staged.", f"Give the new job a new fix id: {hint}")
    raise Stop(f"Refused: job {job_id} is already done: {what}. A finished job is never built or staged again (a "
               "second run is billed again); nothing was built, reserved, uploaded or staged.",
               f"Ask the owner before any re-run, and give it a new fix id: {hint}")


def _chunk_groups(ids) -> list:
    """The group ids whose chunks <group>-c1of<n>..<group>-c<n>of<n> are ALL among `ids` (a build is all or nothing,
    so a group with a chunk missing was never built)."""
    have = set(ids)
    found = {m.group(1): int(m.group(3)) for i in have for m in [re.fullmatch(r"(.+)-c(\d+)of(\d+)", str(i))] if m}
    return [g for g, n in sorted(found.items()) if all(f"{g}-c{k}of{n}" in have for k in range(1, n + 1))]


def _require_fix_base(rec, ledger, job_id) -> None:
    """Owner, 29 Nov 2026: -r1 means a fix. A new -rN id needs an earlier job of its base (the id without -rN, or
    with -r(N-1)) on the ledger or in record.json; historical ids are left as they are."""
    lineage = budget.fix_lineage(job_id)
    if lineage is None:
        return
    title = rec.data["title_slug"]
    ids = [e["job_id"] for e in ledger._load() if e.get("title") == title] + [j["job_id"] for j in _jobs(rec)]
    ids += _chunk_groups(ids)   # a first attempt built as chunks -c1ofN..-cNofN is its group's id, the fix base
    if budget.earlier_attempt(job_id, ids) is None:
        base, n = lineage
        looked = " or ".join(budget.first_attempts(job_id)
                             + ([f"{base}-r{n - 1}{budget._fix_tail(job_id)}"] if n > 1 else []))
        raise Stop(f"Refused: {job_id} names fix -r{n}, but no earlier job {looked} is on the ledger {ledger.path} "
                   f"or in {rec.root / 'record.json'}. {budget.FIRST_ATTEMPT_RULE}. Nothing was built or reserved.",
                   f"Build the first attempt as --job-id {budget.first_attempt_id(job_id)}; name a fix -rN only "
                   "after its earlier job exists")


def _require_within_reserve(rec, ledger, args, kind, spec, units) -> None:
    """`job --within-reserve <estimate sha256>` (orchestrate's automatic fix job, owner answer 3 of 30 Nov 2026): Stop
    (exit 3, nothing built or reserved) unless ALL of these hold, tested again here under the ledger lock whatever the
    scan that named the job saw:
    - the id is the film-level fix lineage <slug>-<kind>-f<NN>-r<N> of THIS film (no tail), N within budget.FIX_ROUNDS,
      and the job binds scenes of the film ("scenes", not one "scene");
    - the owner decided the estimate with this sha256 for this film (film_estimate/owner_decided) and recorded its
      reserve;
    - the whole forecast (every chunk and session summed: a fix is never split to fit) is no more than the recorded
      reserve's CU less what the film's other fix jobs used (budget.reserve_used: settled units, the forecast of the
      open ones, Modal jobs by their forecast CU and rows in US$; the record's own jobs count too if the ledger lost
      them)."""
    slug, film_no = rec.data["title_slug"], args.film
    job_id = spec.get("job_id") or ""
    lineage = budget.fix_lineage(job_id)
    stop = lambda why, code=3: Stop(f"Refused: {job_id or 'this job'} is not an automatic fix inside the reserve: {why}. "
                                    "Nothing was built or reserved.", "The owner decides; orchestrate names a film-level "
                                    "fix only inside the recorded reserve", code=code)
    if kind not in budget.FIX_ROUNDS or lineage is None \
            or job_id != f"{budget.film_job_id(slug, kind, film_no)}-r{lineage[1]}":
        raise stop(f"only {budget.film_job_id(slug, kind or 'stills', film_no)}-r<N> of film {film_no} is a film-level fix id")
    if not 1 <= lineage[1] <= budget.FIX_ROUNDS[kind]:
        raise stop(f"{kind} has {budget.FIX_ROUNDS[kind]} automatic fix round(s); -r{lineage[1]} is the owner's")
    if "scenes" not in spec or spec.get("scene"):
        raise stop("a film-level fix binds the film's scenes (\"scenes\")")
    decision = next((e for e in reversed(rec.data["events"])
                     if e["stage"] == "film_estimate" and e["result"] == "owner_decided"
                     and e["detail"].get("film") == film_no
                     and e["detail"].get("estimate_sha256") == args.within_reserve), None)
    if decision is None:
        raise stop(f"no owner decision (film_estimate/owner_decided) on the estimate {str(args.within_reserve)[:12]} "
                   f"of film {film_no}")
    reserve = recorded_reserve(decision)
    if reserve is None:
        raise stop("the owner's decision records no usable reserve")
    ids = budget.film_job_ids(slug, film_no)
    used = budget.reserve_used(ledger, slug, ids, {j["job_id"]: j["forecast_units"] for j in _jobs(rec)})
    if units > reserve["cu"] - used["cu"] + 1e-9:
        raise stop(f"reserve used: this job forecasts {units:.2f} CU (all of it, never split) and the film's recorded "
                   f"reserve is {reserve['cu']:.2f} CU with {used['cu']:.2f} CU used by its fix jobs "
                   f"({max(reserve['cu'] - used['cu'], 0.0):.2f} left)")


def _cap_note(ledger, title) -> str:
    """The title's lifetime cap and the file it comes from (G11: never a silent default)."""
    src = budget.caps_path(ledger.path, ledger.caps)
    cap = budget.title_cap(ledger.path, title, ledger.caps)
    return f"{cap:g} ({src if src else f'default: no {budget.CAPS_FILE} pinned, beside or above the ledger'})"


_NOW = None  # test injection only: the current UTC datetime


def _month() -> str:
    return _MONTH or (_NOW or datetime.now(timezone.utc)).strftime("%Y-%m")


def _month_after(seconds) -> str:
    """The UTC month `seconds` from now (the injected month when only _MONTH is set)."""
    if _MONTH and _NOW is None:
        return _MONTH
    return ((_NOW or datetime.now(timezone.utc)) + timedelta(seconds=seconds)).strftime("%Y-%m")


def _score_route(rec, route) -> str:
    """vcsl (cleared VCSL editorial score) or ace-step:<imported music job id>."""
    if route == "vcsl":
        return route
    m = re.fullmatch(r"ace-step:([a-z0-9][a-z0-9-]*)", route or "")
    if m and any(j["job_id"] == m.group(1) and j["kind"] == "music" and j["imported"]
                 for j in _jobs(rec)):
        return route
    raise Stop(f"score route {route!r} is not vcsl or ace-step:<imported music job id>",
               "Pass --score-route vcsl or --score-route ace-step:<job_id>")


def _music_licence(route) -> dict:
    """Route and licence of a score for the clearance record (R24)."""
    if route == "vcsl":
        return {"route": route, "licence": "CC0-1.0", "music_job_id": None,
                "source_and_licence": "VCSL (Versilian Community Sample Library) piano/harp samples, CC0-1.0, "
                                      "via earnalism-audiobook-score editorial_score.py "
                                      "(earnalism-video/software/assets/music/vcsl-piano-harp-v1)"}
    job_id = route.split(":", 1)[1]
    return {"route": route, "licence": "Apache-2.0", "music_job_id": job_id,
            "source_and_licence": f"ACE-Step {colab_jobs.MUSIC_REPO}, Apache-2.0, instrumental cues from "
                                  f"imported music job {job_id} (revision, seeds and hashes in its manifest)"}


def _check_bed(bed: Path, needed_s: float, what: str) -> None:
    have = film._duration(bed)
    if have + 0.05 < needed_s:
        raise Stop(f"score bed {bed} ({have:.2f} s) is shorter than the {what} ({needed_s:.2f} s)",
                   "Extend the bed in `earnalism-audiobook-score` so it covers the narration, then rerun")


def _record(root) -> Record:
    if not (Path(root) / "record.json").is_file():
        raise Stop(f"no production record in {root}",
                   f"{PROG} init <source.json> --root {root} --slug <maison-edition-slug>")
    return Record.load(root)


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def stale_mix_voice(film_dir, sid):
    """The reason scene `sid`'s mix was cut from a voice other than the scene voice on disk, else None.

    `cue` records the voice it mixed (`voice`, `voice_sha256` in audio/<scene>.mix.json). A narration redo that
    rewrites voice/<scene>.wav leaves that mix stale; `film --shots` must not ship the old narration under it."""
    mj = Path(film_dir) / "audio" / f"{sid}.mix.json"
    if not mj.is_file():
        return None
    rec = _json(mj)
    want = rec.get("voice_sha256")
    voice = Path(rec.get("voice") or Path(film_dir) / "voice" / f"{sid}.wav")
    if not want or not voice.is_file():
        return None
    have = sha256_file(voice)
    if have == want:
        return None
    return (f"the mix of scene {sid} was made from voice {want[:12]}, but {voice.name} is now {have[:12]}: "
            f"the film would carry the old narration")


def _write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                    encoding="utf-8")
    return path


def _plan(rec) -> dict:
    p = rec.root / "plan.json"
    if not p.is_file():
        raise Stop("no scene plan yet", f"{PROG} plan --root {rec.root}")
    return _json(p)


def _jobs(rec) -> list:
    """Every built job with its target, its build order and how it ended (if it has)."""
    events = rec.data["events"]
    targets, order, details = {}, {}, {}
    for i, e in enumerate(events):
        if e["stage"] == "cli" and e["result"] == "job_target":
            targets[e["detail"]["job_id"]], order[e["detail"]["job_id"]] = e["detail"]["target"], i
            details[e["detail"]["job_id"]] = e["detail"]
    done = {r: {e["detail"]["job_id"] for e in events if e["stage"] == s_ and e["result"] == r}
            for s_, r in (("import", "accepted"), ("job", "superseded"), ("job", "closed"),
                          ("job", "superseding"), ("job", "closing"))}
    retired = {jid for e in events if e["stage"] == "job" and e["result"] == "retired"
               for jid in e["detail"].get("jobs", [])}
    out = []
    for a in rec.data["artifacts"]:
        if a["kind"] not in ("colab_job", TAKE_JOB, TOUCHUP_JOB, ADOPT_JOB):
            continue
        m = a["meta"]
        jid = m["job_id"]
        colab = a["kind"] == "colab_job"  # an imported take, touch-up or adoption has no notebook or zip
        out.append({"job_id": jid, "kind": m["job_kind"], "target": targets.get(jid),
                    "engine": details.get(jid, {}).get("engine", "parler"),
                    "order": order.get(jid, -1), "chunk": m.get("chunk"),
                    # job narration --redo-units: {source_job_id, unit_keys}; never a current job
                    "redo": m.get("redo"),
                    # narration voice style and storyteller preset (None: the default style/plan voice)
                    "style": details.get(jid, {}).get("voice_style"),
                    "voice": details.get(jid, {}).get("voice"),
                    "scene": details.get(jid, {}).get("scene"),   # the scene a cinematic job is bound to
                    # a film-wide stills or film_clips job: every scene it binds (and then no "scene")
                    "scenes": details.get(jid, {}).get("scenes"),
                    "via": details.get(jid, {}).get("via", "colab"),   # "modal" only on a record from the retired HTTPS route
                    "notebook": rec.root / a["path"] if colab else None,
                    "inputs_zip": rec.root / m["inputs_zip"] if colab else None,
                    "manifest": rec.root / m["manifest"], "forecast_units": m["forecast_units"],
                    # an adoption's bindings (adoption.json): its job.json is the "job" in it
                    "adopted": a["kind"] == ADOPT_JOB,
                    "adoption": rec.root / m["manifest"] if a["kind"] == ADOPT_JOB else None,
                    "imported": jid in done["accepted"],
                    "superseded": jid in done["superseded"],
                    "closed": jid in done["closed"],
                    # retired (eav retire): kept on record, never used as current again
                    "retired": jid in retired,
                    # a supersede/close that recorded its intent but has not finished (R23)
                    "unfinished": (jid in done["superseding"] and jid not in done["superseded"])
                    or (jid in done["closing"] and jid not in done["closed"])})
    return out


def _ended(j) -> bool:
    """Superseded (never ran), closed (ran, not imported) or retired (kept on record, replaced):
    it produces nothing more and is never used as current."""
    return j["superseded"] or j["closed"] or j.get("retired", False)


def _logical(rec) -> list:
    """Jobs as consumers see them: a plain job, or one entry per chunk group (job_id = the group
    id). For each chunk index the group uses the imported chunk, else the latest live one (a
    closed or superseded chunk can be rebuilt with job --replace-chunk as <chunk id>-r<k>).
    `chunks` holds those, in index order; `all_chunks` every job of the group; `missing` the
    indices with no imported or live chunk (each names its latest, ended chunk). The group is
    imported when every index 1..of has an imported chunk; while an index is missing it is
    closed/superseded (it cannot complete until that index is replaced)."""
    out, groups = [], {}
    for j in _jobs(rec):
        c = j["chunk"]
        if not c:
            out.append({**j, "chunks": [j]})
            continue
        if c["group"] not in groups:
            groups[c["group"]] = {"job_id": c["group"], "kind": j["kind"], "target": j["target"],
                                  "order": j["order"], "all_chunks": [], "of": c["of"],
                                  "style": j.get("style")}  # one build: every chunk has the group's voice style
            out.append(groups[c["group"]])
        groups[c["group"]]["all_chunks"].append(j)
    for g in groups.values():
        use, missing = [], {}
        for i in range(1, g["of"] + 1):
            mine = sorted((j for j in g["all_chunks"] if j["chunk"]["index"] == i),
                          key=lambda j: j["order"])
            done = [j for j in mine if j["imported"] and not j["retired"]]
            live = [j for j in mine if not _ended(j)]
            if done or live:
                use.append((done or live)[-1])
            elif mine:
                missing[i] = mine[-1]
        g.update(chunks=use, missing=missing,
                 imported=len(use) == g["of"] and all(j["imported"] for j in use),
                 superseded=any(j["superseded"] for j in missing.values()),
                 closed=any(j["closed"] for j in missing.values()),
                 retired=all(j["retired"] for j in g["all_chunks"]),
                 unfinished=any(j["unfinished"] for j in g["all_chunks"]))
    return out


def _find(rec, job_id):
    """A plain job or chunk group by its id (as film/reel/plan records name it)."""
    return next((j for j in _logical(rec) if j["job_id"] == job_id), None)


def _dirs(rec, job) -> list:
    """Output folders of a job: one, or every chunk's in chunk order."""
    return [rec.root / job["kind"] / c["job_id"] for c in job["chunks"]]


def _one_dir(rec, job):
    """The WAV source of a narration job (or chunk group) as film, reels, qc and bundle-audio
    read it: its folder(s), and with film.Takes the units whose redone take replaced the job's."""
    dirs = _dirs(rec, job)
    one = dirs[0] if len(dirs) == 1 else dirs
    if job["kind"] == "narration":
        replaced = _replacements(rec, job)
        if replaced:
            _check_takes(rec, replaced)
            return film.Takes(one, {k: rec.root / d["path"] for k, d in replaced.items()})
    return one


def _replacements(rec, job) -> dict:
    """unit_key -> the unit_replaced event detail of a narration job (or chunk group): the redone
    take that supplies the unit in place of the job's own (job narration --redo-units, passed the
    truncation check at import). The latest replacement of a unit wins; a retired redo job supplies
    nothing, so `retire <redo job>` reverts the unit to the take used before it. The job's own
    takes stay on disk and on record."""
    if job is None or job.get("kind") != "narration" or job.get("redo"):
        return {}
    members = {c["job_id"] for c in job.get("chunks") or [job]}
    live = {j["job_id"] for j in _jobs(rec) if j["redo"] and j["imported"] and not j["retired"]}
    out = {}
    for e in rec.data["events"]:
        d = e["detail"]
        if e["stage"] == "narration" and e["result"] == "unit_replaced" \
                and d.get("source_job_id") in members and d.get("job_id") in live:
            out[d["unit_key"]] = d
    return out


def _job_units(rec, job):
    """(unit_key -> the job's own unit row, the job's cast summary or None) of a narration job or
    chunk group: each chunk's job.json, or an ElevenLabs take manifest (v1 or v2) through the one
    adapter eav.jobunits; ({}, None) when they cannot be read."""
    return jobunits.job_units(job, lambda t: _unit_texts(rec, t))


def _unit_texts(rec, target) -> dict:
    """unit_key -> text of a film's voice units (the v1 take manifest records only their samples)."""
    m = re.fullmatch(r"film-0*([1-9][0-9]*)", str(target or ""))
    if not m:
        return {}
    try:
        plan = _plan(rec)
    except Stop:
        return {}
    films = plan["plan"]["films"]
    n = int(m.group(1))
    if n > len(films):
        return {}
    return {u["unit_key"]: u["text"] for sc in films[n - 1]["scenes"]
            for u in voice_units(sc, {"description": ""}, None, plan["language"], CONTINUOUS)}


def _segment_report(rec, job_id) -> dict:
    """unit_key -> seconds per segment that the import of job_id recorded (multi-voice units)."""
    for e in rec.data["events"]:
        if e["stage"] == "import" and e["result"] == "accepted" and e["detail"].get("job_id") == job_id:
            return dict(e["detail"].get("segment_seconds") or {})
    return {}


def _voices(rec, job) -> dict:
    """The per-voice view qc.narration_suspects measures a multi-voice job with (eav.qc
    narration_rows); {} for a single-voice job, which is measured exactly as before."""
    if job is None:
        return {}
    rows, _ = _job_units(rec, job)
    if not any(r.get("voice") for r in rows.values()):
        return {}
    seconds = {}
    for c in job.get("chunks") or [job]:
        seconds.update(_segment_report(rec, c["job_id"]))
    for k, d in _replacements(rec, job).items():  # a redone take: its own job's report
        seconds[k] = _segment_report(rec, d["job_id"]).get(k)
    return {k: {"voice": r.get("voice"), "segments": r.get("segments"),
                "segment_seconds": seconds.get(k),
                **({"segment_gaps_ms": r["segment_gaps_ms"]} if r.get("segment_gaps_ms") else {})}
            for k, r in rows.items()}


def _check_takes(rec, replaced: dict) -> None:
    bad = [d["path"] for d in replaced.values() if not (rec.root / d["path"]).is_file()
           or sha256_file(rec.root / d["path"]) != d["sha256"]]
    if bad:
        jobs = sorted({d["job_id"] for d in replaced.values() if d["path"] in bad})
        raise Stop(f"redone narration take(s) {', '.join(bad)} are missing or no longer match their "
                   "recorded sha256", f"Restore them (they were verified at import), or revert the "
                   f"unit(s) to the take used before: {PROG} retire {' / '.join(jobs)} --root "
                   f"{rec.root} --reason \"<why>\"")


def _chunk_ids(job) -> list:
    return [c["job_id"] for c in job["chunks"]]


def _latest_job(rec, kind, target, imported=True, after=-1):
    """The latest live job (or complete chunk group, when imported=True) for kind and target.
    Film narration built before a text-changing rebase-source is stale and never current."""
    if kind == "narration" and str(target).startswith("film-"):
        after = max(after, _rebase_index(rec))
    found = [j for j in _logical(rec) if j["kind"] == kind and j["target"] == target
             and not _ended(j) and j["order"] > after and (j["imported"] or not imported)
             and not j.get("redo")]  # a per-unit redo only supplies units to its source job
    found.sort(key=lambda j: j["order"])  # the newest by build order (never a retired one)
    return found[-1] if found else None


def _rebase_index(rec) -> int:
    """Index of the last rebase-source event that changed narrated text, or -1. Film narration
    built before it was made from the old text."""
    return max((i for i, e in enumerate(rec.data["events"]) if e["stage"] == "rebase_source"
                and e["result"] == "ok" and e["detail"].get("narration_stale")), default=-1)


def _text_stale(rec, job) -> bool:
    """A film narration job (or chunk group) built from text a later rebase-source corrected."""
    return (job["kind"] == "narration" and str(job["target"] or "").startswith("film-")
            and job["order"] < _rebase_index(rec))


def _stale_narration(rec, target=None) -> list:
    """Imported film narration made from the text before the last text-changing rebase."""
    return [j for j in _logical(rec) if j["imported"] and not j["retired"] and _text_stale(rec, j)
            and (target is None or j["target"] == target) and not j.get("redo")]


def _rebase_narration_state(rec) -> str:
    """Status note: what a text-changing rebase left of film narration, per film, from the same rules
    film uses (_latest_job ignores narration built before the rebase; _stale_narration lists it)."""
    targets = []
    try:
        targets = [_film_target(i) for i in range(1, len(_json(rec.root / "plan.json")["plan"]["films"]) + 1)]
    except (OSError, KeyError, TypeError, ValueError):
        pass
    after = _rebase_index(rec)
    for j in _logical(rec):
        if (j["kind"] == "narration" and str(j["target"] or "").startswith("film-") and not j.get("redo")
                and j["target"] not in targets):
            targets.append(j["target"])
    cur, waiting, need = [], [], []
    for t in sorted(targets):
        job = _latest_job(rec, "narration", t)
        if job:
            cur.append(f"{t} ({job['job_id']})")
            continue
        newer = [j for j in _logical(rec) if j["kind"] == "narration" and j["target"] == t and not j.get("redo")
                 and not _ended(j) and j["order"] > after and not j["imported"]]
        (waiting if newer else need).append(f"{t} ({newer[-1]['job_id']})" if newer else t)
    if not (waiting or need):
        return ("is rebuilt from the corrected text and current"
                + (f": {', '.join(cur)}" if cur else "") + "; ")
    parts = []
    if cur:
        parts.append("rebuilt and current for " + ", ".join(cur))
    if waiting:
        parts.append("a newer narration job is built but not imported yet for " + ", ".join(waiting))
    if need:
        parts.append("NOT rebuilt yet for " + ", ".join(need)
                     + (" (only the stale narration made from the old text exists)"
                        if any(_stale_narration(rec, t) for t in need) else "")
                     + ": needs another narration job (`job narration`)")
    return "is " + "; ".join(parts) + "; "


def _current_films(rec, target) -> list:
    """Assembled films of target whose narration is not stale."""
    stale = {j["job_id"] for j in _stale_narration(rec, target)}
    out = []
    for a in _artifacts(rec, "film", target=target):
        if a["meta"].get("narration_job_id") in stale:
            continue
        # assembled before (or after the retirement of) a unit's redone take: not current
        job = _find(rec, a["meta"].get("narration_job_id"))
        now = {k: d["sha256"] for k, d in _replacements(rec, job).items()}
        if (a["meta"].get("narration_replaced_units") or {}) != now:
            continue
        out.append(a)
    return out


def _item_keys(job, rec=None) -> list:
    """The item keys a stills job (or one chunk) was built with, in build order; for an imported
    job without a readable job.json, the stills its verified output folder holds."""
    try:
        with zipfile.ZipFile(job["inputs_zip"]) as z:
            return [it["key"] for it in json.loads(z.read("job.json"))["items"]]
    except (OSError, KeyError, TypeError, ValueError, AttributeError, zipfile.BadZipFile):  # no inputs.zip (adopted)
        folder = rec.root / "stills" / job["job_id"] if rec is not None and job["imported"] else None
        if folder is None or not folder.is_dir():
            return []
        return sorted(p.stem for p in folder.iterdir() if p.suffix.lower() in film.STILL_EXTS)


def _still_file(folder: Path, key: str):
    """<key>.<png|jpg|jpeg|webp> in an imported stills folder, or None."""
    found = [folder / f"{key}{ext}" for ext in film.STILL_EXTS if (folder / f"{key}{ext}").is_file()]
    return found[0] if found else None


def _retouches(rec, target, key=None) -> list:
    """Recorded retouches (artifact still_retouch) of a target, oldest first, each with
    `undone` set when retouch-undo retired it."""
    undone = {e["detail"]["path"] for e in rec.data["events"]
              if e["stage"] == "retouch" and e["result"] == "undone"}
    return [{**a, "undone": a["path"] in undone} for a in rec.data["artifacts"]
            if a["kind"] == "still_retouch" and a["meta"].get("target") == target
            and (key is None or a["meta"].get("key") == key)]


def _retouch_view(a) -> dict:
    m = a["meta"]
    return {"path": a["path"], "sha256": a["sha256"], "n": m["n"], "reason": m["reason"],
            "source_path": m["source_path"], "source_sha256": m["source_sha256"],
            "source_job_id": m["source_job_id"], "regions": m["regions"],
            "method": m["method"]["name"]}


def _apply_retouches(rec, target, base: dict) -> dict:
    """A retouch supplies its key in place of its source still while the import it was made
    from (source_job_id) is still the key's current import; the newest live retouch of that
    chain wins (n+1 was made from n). `intact` is False when the retouched file is missing or no
    longer matches its recorded sha256 (_check_retouches stops film and reel on it)."""
    out = dict(base)
    for key, v in base.items():
        chain = [a for a in _retouches(rec, target, key)
                 if not a["undone"] and a["meta"]["source_job_id"] == v["job_id"]]
        if not chain:
            continue
        head = chain[-1]
        path = rec.root / head["path"]
        out[key] = {"job_id": v["job_id"], "path": path, "import_path": v["path"],
                    "retouch": _retouch_view(head),
                    "intact": path.is_file() and sha256_file(path) == head["sha256"]}
    return out


def _tampered(have: dict) -> str:
    """next_action text when a current retouch no longer matches its record, else ''."""
    bad = [v["retouch"]["path"] for v in have.values() if not v.get("intact", True)]
    return (f"Restore {', '.join(bad)} from git (a retouched still no longer matches its recorded "
            f"sha256), or retire it: {PROG} retouch-undo <key> --root <root> --target <target> "
            "--reason \"<why>\"") if bad else ""


def _check_retouches(rec, target, have: dict) -> None:
    bad = [k for k, v in have.items() if not v.get("intact", True)]
    if bad:
        paths = ", ".join(have[k]["retouch"]["path"] for k in bad)
        raise Stop(f"retouched still(s) {paths} (key(s) {', '.join(bad)}) are missing or no longer "
                   "match their recorded sha256; retouches are never edited by hand",
                   f"Restore them from git, or retire each: {PROG} retouch-undo <key> --root {rec.root} "
                   f"--target {target} --reason \"<why>\"")


def _picked_job_ids(rec, target, key) -> set:
    """The stills job(s) the film takes the key's still from: the operator's pick of the key's scene
    (_scene_picks), which can be an older job than the key's newest import (`retouch --job`)."""
    stem = key.partition("--")[0]
    try:
        picks = _scene_picks(rec, target, stem.rpartition("-")[0])
    except Stop:
        return set()
    return {p["job_id"] for k, p in picks.items() if k == stem}


def _job_still(rec, target, job_id, key):
    """{job_id, path} of `key` as imported by one stills job (not the per-key newest import), with
    that job's retouch chain applied; None when the job does not hold the key."""
    for j in _jobs(rec):
        if j["job_id"] == job_id and j["kind"] == "stills" and j["target"] == target and j["imported"] \
                and not j["retired"]:
            path = _still_file(rec.root / "stills" / j["job_id"], key)
            if path is not None:
                return _apply_retouches(rec, target, {key: {"job_id": job_id, "path": path}})[key]
    return None


def _stale_retouches(rec, target) -> list:
    """Live (not undone) retouches no longer used: a newer stills import (or the retirement of
    their source job) changed the key's current import and the film does not pick the source job."""
    base = _stills_by_key(rec, target, retouched=False)
    return [a for a in _retouches(rec, target) if not a["undone"]
            and (base.get(a["meta"]["key"]) or {}).get("job_id") != a["meta"]["source_job_id"]
            and a["meta"]["source_job_id"] not in _picked_job_ids(rec, target, a["meta"]["key"])]


def _stills_by_key(rec, target, after=-1, retouched=True) -> dict:
    """Per-key replacement rule for stills: key -> {job_id, path}, each key's still taken from the
    most recently IMPORTED, non-retired stills job (a plain job or one chunk) for the target that
    provides it. A newer small job therefore replaces only the keys it holds; every other key keeps
    its earlier still. Superseded, closed and retired jobs never supply a key; a retired group or
    job is never used again. With retouched=True (the default) a current retouch of a key's
    import supplies that key instead (path = the retouched file; `retouch` holds its provenance,
    `import_path` the imported still)."""
    imports = {}
    for i, e in enumerate(rec.data["events"]):
        if e["stage"] == "import" and e["result"] == "accepted":
            imports[e["detail"]["job_id"]] = i
    jobs = [j for j in _jobs(rec) if j["kind"] == "stills" and j["target"] == target
            and j["imported"] and not j["retired"] and j["order"] > after]
    out = {}
    for j in sorted(jobs, key=lambda j: imports.get(j["job_id"], -1)):  # later import wins
        folder = rec.root / "stills" / j["job_id"]
        for key in _item_keys(j, rec):
            path = _still_file(folder, key)
            if path is not None:
                out[key] = {"job_id": j["job_id"], "path": path}
    return _apply_retouches(rec, target, out) if retouched else out


def _stills_expected(rec, target, after=-1) -> list:
    """Keys a consumer must have before it uses the stills of a target: those of every imported or
    live stills job, and of every chunk of a group that has an imported chunk (a closed or
    superseded chunk there leaves its keys to be supplied by a newer job). Dead groups, plain
    superseded/closed jobs and retired jobs add none."""
    jobs = [j for j in _jobs(rec) if j["kind"] == "stills" and j["target"] == target
            and not j["retired"] and j["order"] > after]
    used_groups = {j["chunk"]["group"] for j in jobs if j["chunk"] and j["imported"]}
    keys = []
    for j in jobs:
        if j["imported"] or not _ended(j) or (j["chunk"] and j["chunk"]["group"] in used_groups):
            keys += [k for k in _item_keys(j, rec) if k not in keys]
    return keys


def _stills_view(rec, target, after=-1):
    """(key -> {job_id, path}, missing keys) for a target under the per-key rule."""
    have = _stills_by_key(rec, target, after)
    return have, [k for k in _stills_expected(rec, target, after) if k not in have]


def _stills_sources(have: dict) -> dict:
    """job_id -> its keys, in the order the jobs first supply a key."""
    out = {}
    for key, v in have.items():
        out.setdefault(v["job_id"], []).append(key)
    return out


def _live_stills_keys(rec, target, after=-1) -> set:
    return {k for j in _jobs(rec) if j["kind"] == "stills" and j["target"] == target
            and not _ended(j) and not j["imported"] and j["order"] > after for k in _item_keys(j)}


def _last_event(rec, stage, result, target) -> int:
    """Index of the last stage/result event for target, or -1."""
    return max((i for i, e in enumerate(rec.data["events"]) if e["stage"] == stage
                and e["result"] == result and e["detail"].get("target") == target), default=-1)


def _reel_narration(rec, n, imported=True):
    """The reel's narration job built after its current script (R20)."""
    t = f"reel-{n}"
    return _latest_job(rec, "narration", t, imported, after=_last_event(rec, "reel", "scripted", t))


def _misfits(rec) -> set:
    return {e["detail"]["narration_job_id"] for e in rec.data["events"]
            if e["stage"] == "reel" and e["result"] == "narration_misfit"}


def _plan_event(rec, n):
    """(index, detail) of the current shots_planned event for reel n, or (-1, None)."""
    t = f"reel-{n}"
    planned = _last_event(rec, "reel", "shots_planned", t)
    if planned < 0 or planned < _last_event(rec, "reel", "scripted", t):
        return -1, None
    return planned, rec.data["events"][planned]["detail"]


def _planned_shots(rec, n):
    """shots.json, but only when planned from this script's measured narration (R20)."""
    planned, _ = _plan_event(rec, n)
    if planned < 0:
        return None, -1
    return _json(rec.root / "reels" / f"reel-{n}" / "shots.json"), planned


def _bound_plan(rec, n):
    """R27: the current shot plan, checked to be exactly what --plan-shots wrote and still bound
    to the narration it was planned from (the latest imported reel narration, not ended)."""
    t = f"reel-{n}"
    planned, detail = _plan_event(rec, n)
    if detail is None:
        raise Stop(f"{t} has no shot plan from its measured narration", next_action(rec.root))
    path = rec.root / "reels" / t / "shots.json"
    want = detail.get("shots_sha256")
    if want is None:  # plans before R27: the shot_list artifact recorded with the plan
        arts = [a for a in rec.data["artifacts"] if a["kind"] == "shot_list"
                and a["meta"].get("target") == t and a["meta"].get("narration_job_id")]
        want = arts[-1]["sha256"] if arts else None
    if not path.is_file() or sha256_file(path) != want:
        raise Stop(f"reels/{t}/shots.json is not the plan --plan-shots wrote; it is never edited by hand",
                   "Report this; restore it from git, never re-plan around it")
    narr_id = detail["narration_job_id"]
    job = _find(rec, narr_id)
    latest = _reel_narration(rec, n)
    if job is None or _ended(job) or not job["imported"] or latest is None or latest["job_id"] != narr_id:
        raise Stop(f"{t} shots were planned from narration {narr_id}, but the latest imported reel "
                   f"narration is {latest['job_id'] if latest else 'missing'}; clips and assembly stay "
                   "bound to the planned narration",
                   "Re-voicing a reel: supersede (never ran) or close (ran) every reel_clips batch of "
                   f"the plan, then {PROG} reel {n} --root {rec.root} --script <script>, new reel "
                   "narration, a fresh --plan-shots and new batches (references/reel-recipe.md)")
    return _json(path), planned, narr_id


def _clip_jobs(rec, n, after, imported=False) -> list:
    t = f"reel-{n}"
    return [j for j in _jobs(rec) if j["kind"] == "reel_clips" and j["target"] == t
            and not _ended(j) and j["order"] > after and (j["imported"] or not imported)]


def _covered(rec, n, after) -> dict:
    """shot id -> the active reel_clips job that holds it, or the reel_still render (job id) that does."""
    out = {}
    for j in _clip_jobs(rec, n, after):
        for sc in _json(j["inputs_zip"].parent / "job.json")["scenes"]:
            out[sc["id"]] = j["job_id"]
    for shot, a in _still_clips(rec, n, after).items():
        out.setdefault(shot, a["meta"]["job_id"])
    return out


def _still_clips(rec, n, planned) -> dict:
    """shot id -> the latest reel_clip artifact of job_kind "reel_still" (reel N --still-shots) rendered for the
    current shot plan (its shots_planned event index), so a re-plan leaves every earlier render behind."""
    out = {}
    for a in rec.data["artifacts"]:
        m = a["meta"]
        if a["kind"] == "reel_clip" and m.get("job_kind") == "reel_still" and m.get("target") == f"reel-{n}" \
                and m.get("plan_event") == planned and planned >= 0:
            out[m["scene"]] = a
    return out


def _check_clip_batch(rec, n, spec):
    """A reel_clips batch names only planned shots not already held by another batch."""
    shots, planned, _ = _bound_plan(rec, n)
    ids = [sh.get("id") for sh in spec.get("shots") or []]
    known = {sh["id"] for sh in shots}
    unknown = [i for i in ids if i not in known]
    if unknown:
        raise Stop(f"shot id(s) {', '.join(map(str, unknown))} are not planned in reels/reel-{n}/shots.json",
                   "Use the ids from shots.json")
    taken = _covered(rec, n, planned)
    clash = [f"{i} ({taken[i]})" for i in ids if i in taken]
    if clash:
        raise Stop(f"shot(s) {', '.join(clash)} are already in another reel_clips batch",
                   "Batch only the uncovered shots: " + next_action(rec.root))
    if len(ids) > colab_jobs.MAX_CLIPS_PER_BATCH:
        raise Stop(f"{len(ids)} shots in one batch: one Wan job holds at most "
                   f"{colab_jobs.MAX_CLIPS_PER_BATCH} (2700 s wall at ~500 s per clip)",
                   f"Split the shots into batches of at most {colab_jobs.MAX_CLIPS_PER_BATCH}")


def _artifacts(rec, kind, **meta):
    return [a for a in rec.data["artifacts"] if a["kind"] == kind
            and all(a["meta"].get(k) == v for k, v in meta.items())]


def _film_target(n: int) -> str:
    return f"film-{n:02d}"


def _reel_scene(script: dict, n: int) -> dict:
    return {"scene_id": f"r{n}", "blocks": [{"anchor_id": None, "kind": "line", "text": line}
                                            for line in reel.spoken(script)]}


def _reel_script(rec, n: int):
    p = rec.root / "reels" / f"reel-{n}" / "script.json"
    return _json(p) if p.is_file() else None


def _story_preset(language: str) -> dict:
    profile = STORY_PROFILE[language]
    preset = _json(ROSTER)["profiles"][profile]["presets"]["story"]
    return {"profile": profile, "preset_key": preset["preset_key"],
            "description": preset["description"], "roster_sha256": sha256_file(ROSTER),
            **{k: preset[k] for k in colab_jobs.GENERATION_KEYS if k in preset}}


def _storyteller(language: str, key=None) -> list:
    """Storyteller presets of the title language (all, or the one named)."""
    roster = _json(STORYTELLER_ROSTER)
    found = [p for lang, ps in roster["presets"].items() for p in ps if key in (None, p["preset_key"])
             and (key is not None or lang == language)]
    if key is not None and not found:
        raise Stop(f"{key} is not in {STORYTELLER_ROSTER.name}",
                   "Use a preset_key from references/storyteller-voices.json")
    for p in found:
        if p["language"] != language:
            raise Stop(f"{p['preset_key']} is a {p['language']} preset; this title's language is {language}",
                       "Use a storyteller preset of the title's language")
    return found


def _voice_preset(p: dict) -> dict:
    return {"description": p["description"], "speaker": p["speaker"],
            **{k: p[k] for k in colab_jobs.GENERATION_KEYS if k in p}}


def _production_storyteller(language: str, key: str) -> dict:
    p = _storyteller(language, key)[0]
    if p.get("status") != OWNER_SELECTED:
        raise Stop(f"{key} is {p.get('status')!r}, not {OWNER_SELECTED}: a storyteller preset voices "
                   "production narration only after the owner picks it from an audition",
                   f"{PROG} job narration --root <dir> --rates <rates.json> --audition <audition.json>, "
                   "then the owner listens and selects (references/earnalism-voice.md)")
    return p


def _plan_preset(plan: dict) -> dict:
    preset = {k: v for k, v in plan["voice"].items()
              if k == "description" or k in colab_jobs.GENERATION_KEYS}
    profile = (_json(ROSTER)["profiles"].get(plan["voice"].get("profile")) or {})
    if profile.get("speaker"):
        preset["speaker"] = profile["speaker"]
    return preset


def _audition_spec(rec, args, plan) -> dict:
    if args.reel or args.expressive or args.directions or args.voice or args.clause:
        raise Stop("--audition takes no --reel, --expressive, --directions, --voice or --clause: it "
                   "renders the control as production does today and every candidate in the storyteller style",
                   "Put the passages, optional candidates and optional directions in audition.json")
    lang = plan["language"]
    a = _json(args.audition)
    unknown = sorted(set(a) - {"passages", "candidates", "directions"})
    if unknown:
        raise Stop(f"audition.json has unknown field(s) {', '.join(unknown)}",
                   "Use passages {narration, dialogue, emotional}, optional candidates and directions")
    keys = a.get("candidates")
    candidates = ([_storyteller(lang, k)[0] for k in keys] if keys else _storyteller(lang))
    control = _plan_preset(plan)
    variants = [{"name": "control", "preset_key": plan["voice"]["preset_key"], "preset": control,
                 "style": None}]
    variants += [{"name": p["preset_key"].replace("::", "-"), "preset_key": p["preset_key"],
                  "preset": _voice_preset(p), "style": dict(EXPRESSIVE)} for p in candidates]
    return {"audition": {"passages": a.get("passages"), "language": lang, "variants": variants,
                         "directions": a.get("directions")}}


def _title_spent(ledger, rec) -> float:
    """Lifetime spend of this title, keyed by the export's edition_id (R26)."""
    return ledger.spent(rec.data["title_slug"], None, rec.data["source"].get("edition_id"))


def _remaining(ledger, rec, month, modal=False) -> float:
    """CU left for a job: the title's lifetime cap and, for a Colab job, the Colab month cap (Modal jobs are outside
    the Colab month cap: controller ruling, 29 Nov 2026)."""
    cap = budget.title_cap(ledger.path, rec.data["title_slug"], ledger.caps)
    title_left = cap - _title_spent(ledger, rec)  # title cap: lifetime
    return title_left if modal else min(title_left, budget.MONTH_CAP - ledger.spent(None, month, colab_only=True))


def _measured_track(rec, units, job, out: Path):
    """film.narration_track over the imported WAVs of a narration job (or every chunk of its
    group, in order), plus provenance of what was measured."""
    wav_dir = _one_dir(rec, job)
    rows, summary = _job_units(rec, job)
    room = None
    if jobunits.expressive(summary):
        # an expressive title (cast.json with tone): each unit's pause is the one its job row
        # recorded at build (eav.expressive rule table), and pauses are room tone
        missing = [u["unit_key"] for u in units if "pause_rule" not in rows.get(u["unit_key"], {})]
        if missing:
            raise Stop(f"narration job {job['job_id']} is expressive but has no pause rule for "
                       f"unit(s) {', '.join(missing[:8])}", "Report as a bug")
        segs = _voices(rec, job)  # recorded segment seconds: each voice segment is levelled alone
        units = [dict(u, pause_after_ms=rows[u["unit_key"]]["pause_after_ms"],
                      segment_seconds=(segs.get(u["unit_key"]) or {}).get("segment_seconds"),
                      segment_gaps_ms=(segs.get(u["unit_key"]) or {}).get("segment_gaps_ms"))
                 for u in units]
        room = summary["expressive"]["room_tone"]
    tidied = {}
    take_room = None
    if not room and any("gap_after" in r for r in rows.values()):
        # an ElevenLabs v2 job: one continuous take, with §7 room-tone seams where a take seam is a unit edge
        try:
            take_room = jobunits.room_tone(summary, rec.root)
        except ValueError as e:
            raise Stop(f"the room tone of {job['job_id']} cannot be used: {e}",
                       "Fix the room_tone of its take manifest cast, or drop it for the default")
        head_db = REEL_HEAD_DB if str(job.get("target") or "").startswith("reel-") else None
        try:
            edits, edit_rec = jobunits.pause_edits(rec.root, rows)
        except ValueError as e:
            raise Stop(str(e), f"Fix {jobunits.PAUSE_EDITS}: an edit only lengthens a sentence-end pause inside a take")
        timing = jobunits.take_track(units, rows, wav_dir, out, take_room, head_db=head_db, edits=edits)
    else:
        if (rec.root / jobunits.PAUSE_EDITS).is_file():
            raise Stop(f"{jobunits.PAUSE_EDITS} applies only to an ElevenLabs take job; {job['job_id']} is not one",
                       f"Remove {jobunits.PAUSE_EDITS} or voice the narration as ElevenLabs takes")
        edit_rec = None
        timing = film.narration_track(units, wav_dir, out, room=room, tidied=tidied)
    provenance = {"method": "eav.film.narration_track", "measured_with": "ffprobe",
                  "narration_job_id": job["job_id"],
                  "wav_sha256": {u["unit_key"]: sha256_file(film.unit_wav(wav_dir, u["unit_key"]))
                                 for u in units},
                  "track_sha256": sha256_file(out)}
    if "of" in job:  # a chunk group
        provenance["narration_chunk_job_ids"] = _chunk_ids(job)
    keys = {u["unit_key"] for u in units}
    replaced = {k: {"job_id": d["job_id"], "path": d["path"], "sha256": d["sha256"],
                    "replaces_path": d["original_path"], "replaces_sha256": d["original_sha256"]}
                for k, d in _replacements(rec, job).items() if k in keys}
    if replaced:  # job narration --redo-units: these units come from their redone take
        provenance["replaced_units"] = replaced
    if jobunits.voiced(summary):  # multi-voice (specs/cast.json): who voiced each unit, segment by segment
        provenance["cast"] = summary
        provenance["unit_voices"] = {
            u["unit_key"]: [{"voice": s["voice"], "role": s.get("role", "narrator"), "speaker": s.get("speaker")}
                            for s in rows[u["unit_key"]]["segments"]]
            if rows.get(u["unit_key"], {}).get("segments") else
            [{"voice": rows.get(u["unit_key"], {}).get("voice"), "role": "narrator", "speaker": None}]
            for u in units}
        if not room:  # an ElevenLabs v2 job: the speaker seams inside a unit are room tone in its WAV, so the
            # track stays one continuous take and scene-voice reads each seam as a breath (scenevoice.unit_rows)
            seams = {u["unit_key"]: {"segment_gaps_ms": rows[u["unit_key"]]["segment_gaps_ms"],
                                     "take_ids": [s.get("take_id") for s in rows[u["unit_key"]]["segments"]]}
                     for u in units if len(rows.get(u["unit_key"], {}).get("segments") or []) > 1
                     and rows[u["unit_key"]].get("segment_gaps_ms")}
            if take_room:
                provenance["take_track"] = {
                    "method": "eav.jobunits.take_track", "room_tone": take_room,
                    "edge_keep_ms": round(passages.EDGE_KEEP_S * 1000),
                    "gaps_ms": {u["unit_key"]: rows[u["unit_key"]]["gap_after"] for u in units[:-1]
                                if (rows.get(u["unit_key"]) or {}).get("gap_after", {}).get("ms")}}
            if seams:
                provenance["speaker_seams"] = seams
                provenance["speaker_seams_rule"] = ("room tone joined at take seams inside the unit WAV "
                                                    "(passages.join_passages); a pause, read as a breath")
    if edit_rec:   # owner-asked silence edits at sentence ends inside takes (jobunits.pause_edits)
        provenance.setdefault("take_track", {})["pause_edits"] = dict(
            edit_rec, add_ms={k: v for k, v in edit_rec["add_ms"].items() if k in {u["unit_key"] for u in units}})
    if room:  # the expressive layer: what each voice was asked for, each pause and the room tone
        for u in units:
            row = rows[u["unit_key"]]
            segs = row.get("segments") or [dict(row, role="narrator")]
            for v, s in zip(provenance["unit_voices"][u["unit_key"]], segs):
                v.update({k: s[k] for k in ("mood", "emotion") if k in s},
                         description=s["description"])
        provenance["expressive"] = {
            "table_sha256": summary["expressive"]["table_sha256"],
            "tone": summary["expressive"]["tone"],
            "room_tone": {**room, "between_units_seed": "eav.expressive.gap_seed(unit_key)",
                          "between_segments_seed": "the unit row's room_tone.seed + gap index"},
            "tidy": {"method": "eav.narration_join.tidy", "floor_db": narration_join.TIDY_FLOOR_DB,
                     "keep_ms": narration_join.TIDY_KEEP_MS,
                     "max_inner_ms": narration_join.TIDY_MAX_INNER_MS,
                     "units": {k: v for k, v in tidied.items() if not k.startswith("_")}},
            "levelling": {"method": "eav.narration_join.level_gain_db",
                          "target_level_db": tidied.get("_target_level_db"),
                          "keep_db": narration_join.LEVEL_KEEP_DB, "max_db": narration_join.LEVEL_MAX_DB,
                          "max_cut_db": narration_join.LEVEL_MAX_CUT_DB,
                          "peak_ceiling_db": narration_join.PEAK_CEILING_DB},
            "unit_pauses": {u["unit_key"]: {"ms": rows[u["unit_key"]]["pause_after_ms"],
                                            **{k: v for k, v in rows[u["unit_key"]]["pause_rule"].items()
                                               if k != "ms"},
                                            **({"segment_gaps_ms": rows[u["unit_key"]]["segment_gaps_ms"]}
                                               if rows[u["unit_key"]].get("segment_gaps_ms") else {})}
                            for u in units}}
        provenance["expressive"]["unit_pauses"][units[-1]["unit_key"]]["applied"] = False  # track end
    return timing, provenance


def _print_suspects(suspects, where: str):
    print(f"{where}: {len(suspects)} narration unit(s) suspect_truncated (listen to each):")
    for s in suspects:
        where = (f" segment {s['segment']} ({s['voice']})" if "segment" in s
                 else f" ({s['voice']})" if s.get("voice") else "")
        print(f"  {s['unit_key']}{where}: {s['chars']} chars, {s['seconds']:.2f} s, "
              f"{s['chars_per_s']:.1f} chars/s ({'; '.join(s['reasons'])})")


def _accept_qc(args, units) -> set:
    """The unit keys the owner accepted after listening (--accept-qc k1,k2); each must be a unit."""
    keys = {k.strip() for k in (getattr(args, "accept_qc", None) or "").split(",") if k.strip()}
    unknown = sorted(keys - {u["unit_key"] for u in units})
    if unknown:
        raise Stop(f"--accept-qc names unit(s) that are not narration units here: {', '.join(unknown)}",
                   "Pass the unit_key values exactly as the suspect_truncated list prints them")
    return keys


def _truncation_gate(rec, groups, accepted: set, cmd: str) -> list:
    """Refuse to build from narration with a suspect_truncated unit the owner has not accepted.
    groups: [(narration job, every unit of that job)]; the median is per job."""
    suspects, holder = [], {}
    for job, units in groups:
        if job.get("engine", "parler") != "parler":   # Parler's ~30 s generate() cut-off; an ElevenLabs take has none
            continue
        found = qc.narration_suspects(units, _one_dir(rec, job), _voices(rec, job))
        suspects += found
        for s_ in found:  # the job or chunk whose take it is: what --redo-units names
            holder[s_["unit_key"]] = next(
                (c["job_id"] for c in job["chunks"]
                 if (rec.root / "narration" / c["job_id"] / f"{s_['unit_key']}.wav").is_file()),
                job["job_id"])
    if suspects:
        _print_suspects(suspects, cmd)
    stale = sorted(accepted - {s["unit_key"] for s in suspects})
    if stale:  # an acceptance covers what the owner heard now, never a future regeneration
        raise Stop(f"--accept-qc names unit(s) that are not suspect_truncated now: {', '.join(stale)}",
                   "Pass only the unit_key values the current suspect_truncated list prints "
                   "(after listening to each)")
    # a multi-voice unit can have several suspect segments: the unit is accepted or redone once
    open_ = list(dict.fromkeys(s["unit_key"] for s in suspects if s["unit_key"] not in accepted))
    if open_:
        film_only = all(str(job["target"] or "").startswith("film-") for job, _ in groups)
        redo = ("voice just those units again: " + "; ".join(
            f"{PROG} job narration --root {rec.root} --rates <rates.json> --redo-units "
            f"{jid}:{','.join(k for k in open_ if holder[k] == jid)}"
            for jid in dict.fromkeys(holder[k] for k in open_))
            + " (import it; a take that passes replaces the unit)") if film_only else (
            "regenerate that narration (supersede/close the job and build a new one)")
        raise Stop(f"QC failure: suspect_truncated narration unit(s) {', '.join(open_)} (Parler cuts "
                   "output at ~30 s; text may be lost)",
                   "Listen to each. If it is complete, rerun with --accept-qc "
                   f"{','.join(open_)} (the owner's listening decision); otherwise {redo}", code=5)
    return suspects


# ---------------------------------------------------------------- quality score (eav.quality)
def _quality_job(rec, job_id):
    """The film narration job (or chunk group) `score` measures; a chunk id names its group."""
    job = _find(rec, job_id)
    if job is None:
        chunk = next((j for j in _jobs(rec) if j["job_id"] == job_id), None)
        if chunk is not None and chunk["chunk"]:
            job = _find(rec, chunk["chunk"]["group"])
    if job is None:
        raise Stop(f"unknown narration job {job_id}", f"{PROG} status --root {rec.root}")
    if job["kind"] != "narration" or job.get("redo") or not str(job["target"] or "").startswith("film-"):
        raise Stop(f"{job_id} is not a film narration job; the quality score measures a title's "
                   "film narration (a redo job's takes are scored with its source job)",
                   f"{PROG} status --root {rec.root}")
    if job["retired"] or not job["imported"]:
        raise Stop(f"{job['job_id']} is {'retired' if job['retired'] else 'not fully imported'}; "
                   "only the current, imported narration is scored" + _incomplete(rec, "narration", job["target"]),
                   next_action(rec.root))
    return job


def _expressive(rec, job) -> bool:
    """A narration job built with the expressive layer (cast.json with `tone`): the gated kind."""
    _, summary = _job_units(rec, job)
    return jobunits.expressive(summary)   # an ElevenLabs job is gated (cast.gated), never expressive


def _engine(job) -> str:
    """The engine of a narration job (a group's too): parler unless its job_target event names another."""
    return (job or {}).get("engine") or "parler"


def _gated(rec, job) -> bool:
    """The job's takes are held by the quality gate (ElevenLabs plan Task 3): Parler's expressive layer, or an
    ElevenLabs job (cast.gated: a v2 manifest, or a v1 one). The one gate helper:
    _quality_state, the import's score and status all ask it. `_expressive` stays for what only Parler's expressive
    layer does (_measured_track's tidy and levelling, the score's expressive argument)."""
    # calibration: references/calibration/provenance.json "cli._gated"
    _, summary = _job_units(rec, job)
    return jobunits.gated(summary)


def _takes_sha256(rec, job, keys, actual=False) -> dict:
    """unit_key -> sha256 of the take the mix uses now (redone takes included): as recorded at
    import (cheap: next/status), or of the files on disk (actual: the gates)."""
    wav_dir = _one_dir(rec, job)
    recorded = {a["path"]: a["sha256"] for a in rec.data["artifacts"] if a["kind"] == "narration"}
    out = {}
    for k in keys:
        try:
            p = film.unit_wav(wav_dir, k)
        except ValueError:
            out[k] = None
            continue
        out[k] = sha256_file(p) if actual else recorded.get(_rel(rec, p))
    # an ElevenLabs v2 job's spoken frames count too (ruling 30 Nov): a frame redo voids an approval
    for kind, f in eleven_import.frames_in_use(sys.modules[__name__], rec, job).items():
        audio = (f.get("post") or {}).get("audio") or f["audio"]
        want = (f.get("post") or {}).get("audio_sha256") or f["audio_sha256"]
        p = rec.root / audio
        out[f"frame:{kind}"] = (sha256_file(p) if p.is_file() else None) if actual else want
    return out


def _takes_digest(takes: dict) -> str:
    return hashlib.sha256(json.dumps(takes, sort_keys=True).encode()).hexdigest()


def _redo_history(rec, job):
    """(unit_key -> redo rounds made, unit_key -> pending redo job id) of a narration job or group:
    every imported redo of the unit (unit_replaced or unit_redo_suspect) and every pending redo
    job (built, not imported, not ended) naming it."""
    members = set(_chunk_ids(job))
    rounds, pending = {}, {}
    for e in rec.data["events"]:
        d = e["detail"]
        if e["stage"] == "narration" and e["result"] in ("unit_replaced", "unit_redo_suspect") \
                and d.get("source_job_id") in members:
            rounds[d["unit_key"]] = rounds.get(d["unit_key"], 0) + 1
    for j in _jobs(rec):
        if j["redo"] and j["redo"]["source_job_id"] in members and not j["imported"] and not _ended(j):
            for k in j["redo"]["unit_keys"]:
                rounds[k] = rounds.get(k, 0) + 1
                pending[k] = j["job_id"]
    return rounds, pending


def _redo_cap(job) -> dict:
    """apply_redo_history's cap for the job: a Parler unit is redone MAX_REDO_ROUNDS times; an ElevenLabs line is a
    take, and eleven reserve --redo refuses a fourth (eleven.MAX_ROUND takes = eleven.REDO_ROUNDS redo rounds)."""
    if _engine(job) == "parler":
        return {}
    return {"max_rounds": eleven.REDO_ROUNDS,
            "reason": f"take cap reached ({eleven.MAX_ROUND} takes): the owner listens"}


def _take_manifests(rec, job) -> list:
    """The take manifests (v1 or v2) an ElevenLabs job's takes are in now, oldest first: its own, then its live redo
    jobs' (a redo job's take replaces the one with the same id). [] for a Parler job or a group."""
    if job is None or job.get("kind") != "narration" or job.get("redo") or job.get("chunk") or job.get("of") \
            or job.get("inputs_zip") or job.get("adopted") or not job.get("manifest"):
        return []
    out = []
    jobs = [job] + sorted((j for j in _jobs(rec) if j["redo"] and j["redo"]["source_job_id"] == job["job_id"]
                           and j["imported"] and not j["retired"]), key=lambda j: j["order"])
    for j in jobs:
        data = jobunits.manifest_data(j["manifest"]) if j.get("manifest") and not j.get("inputs_zip") else None
        if data is None or data.get("schema") not in (jobunits.V1, jobunits.V2):
            break
        out.append(data)
    return out


def _voicecheck_state(rec, job) -> dict:
    """The voicecheck of the takes of an ElevenLabs v2 job as it stands (jobunits.voicecheck_state): a take that
    failed and was not accepted after listening holds the gate. Nothing to gate for Parler and v1 jobs."""
    return jobunits.voicecheck_state(_take_manifests(rec, job) if _engine(job) != "parler" else [])


def _pause_units(rec, job) -> set:
    """The units of an ElevenLabs job that may hold the longer tagged silence (jobunits.pause_units): a pause tag
    inside their words in the take script, or opening one of the film's headings."""
    manifests = _take_manifests(rec, job)
    if not manifests:
        return set()
    rows, _ = _job_units(rec, job)
    headings = []
    try:
        plan = _plan(rec)
        m = re.fullmatch(r"film-0*([1-9][0-9]*)", str(job.get("target") or ""))
        for sc in plan["plan"]["films"][int(m.group(1)) - 1]["scenes"] if m else []:
            headings += list(_scene_text(sc, plan["language"])[1])
    except (Stop, OSError, KeyError, IndexError, ValueError):
        headings = []
    return jobunits.pause_units(manifests, rec.root, rows, headings)


def _score_hint(job, r, redo=True) -> str:
    """The command that scores a job again: Parler's builds its redo jobs with --rates/--redo; an ElevenLabs job has
    no such builder (its redo is eleven reserve --redo, printed with the flagged lines)."""
    return (f"{PROG} score {job['job_id']} {r}"
            + (" --rates <rates.json>" + (" --redo" if redo else "") if _engine(job) == "parler" else ""))


def _holders(rec, job, keys) -> dict:
    """unit_key -> the job or chunk whose take it is (what --redo-units names)."""
    return {k: next((c["job_id"] for c in job["chunks"]
                     if (rec.root / "narration" / c["job_id"] / f"{k}.wav").is_file()), job["job_id"])
            for k in keys}


def _redo_specs(rec, job, result) -> list:
    """[(chunk id, [unit keys])]: one --redo-units per chunk holding redo lines (a Parler job; an ElevenLabs job's
    redo is a take, _redo_commands)."""
    if _engine(job) != "parler":
        return []
    keys = quality.redo_keys(result)
    holder = _holders(rec, job, keys)
    return [(c, [k for k in keys if holder[k] == c]) for c in dict.fromkeys(holder[k] for k in keys)]


def _eleven_redo_commands(rec, job, result) -> list:
    """The ElevenLabs redo of the flagged lines (ElevenLabs plan Task 3): a take is voiced again, never a unit. For
    each take holding a line to redo, `eleven reserve --redo <take_id>=owner:score-<flagged categories>`, then the
    redo import (import-take --manifest ... --redo-of <job>). A v1 job (one take per scene, no per-take record) has
    no redo route: [] (the lines go to the owner's listen)."""
    rows, _ = _job_units(rec, job)
    takes = {}
    for f in result["flagged"]:
        if f["unit_key"] not in quality.redo_keys(result) or f.get("redo_rounds", 0) >= eleven.REDO_ROUNDS:
            continue   # a line at the take cap is the owner's listen (eleven reserve --redo would STOP)
        cats = {x["category"] for x in f["flags"]}
        for seg in (rows.get(f["unit_key"]) or {}).get("segments") or []:
            if seg.get("take_id"):
                takes.setdefault(seg["take_id"], set()).update(cats)
    if not takes:
        return []
    redo = " ".join(f"--redo {t}=owner:score-{'+'.join(sorted(c))}" for t, c in sorted(takes.items()))
    m = re.fullmatch(r"film-0*([1-9][0-9]*)", str(job["target"] or ""))
    film = f"film-{int(m.group(1)):02d}" if m else "<film-NN>"
    return [f"{PROG} eleven reserve --ledger <elevenlabs-ledger.json> --plan <takes-plan.json> --scripts <scripts> "
            f"--remaining <credits left> {redo}; generate and settle each, download it over its old file, then "
            f"{PROG} import-take {film} --root {rec.root} --manifest <takes-plan.json> --scripts <scripts> "
            f"--audio <audio> --engine elevenlabs --model eleven_v3 --eleven-ledger <elevenlabs-ledger.json> "
            f"--redo-of {job['job_id']}"]


def _redo_commands(rec, job, result) -> list:
    if _engine(job) != "parler":
        return _eleven_redo_commands(rec, job, result)
    return [f"{PROG} job narration --root {rec.root} --rates <rates.json> --redo-units {c}:{','.join(ks)}"
            for c, ks in _redo_specs(rec, job, result)]


def _latest_quality(rec, job_id):
    """The latest quality/scored event detail of a narration job, or None."""
    return next((e["detail"] for e in reversed(rec.data["events"]) if e["stage"] == "quality"
                 and e["result"] == "scored" and e["detail"].get("job_id") == job_id), None)


def _voicecheck_refusal(cmd, job, st, r) -> None:
    """Refuse (exit 5) an ElevenLabs job with a take whose voicecheck failed and the owner did not accept after
    listening (design §9.1): --accept-score never waives it; the take is voiced again, or the owner's --accept
    (import-take, recorded) says it was heard."""
    failed = ((st or {}).get("voicecheck") or {}).get("failed")
    if failed:
        listing = "; ".join(f"{f['take_id']} ({', '.join(f['failures'])})" for f in failed[:8])
        raise Stop(f"QC failure: {cmd}: voicecheck failed on {len(failed)} take(s) of {job['job_id']}: {listing}",
                   "Voice each again (eleven reserve --redo <take_id>=<codes>, then import-take --manifest "
                   f"<takes-plan.json> --redo-of {job['job_id']}), or after the owner listens import it with "
                   "--accept <take_id>=\"<reason>\"", code=5)


# The one writer of a quality/accepted event is _quality_gate (the owner's --accept-score); it records `command` (the
# command that ran it) and `by`. Only an event with one of these commands and exactly this `by` counts as the owner's
# acceptance; any other event of that name (planted, hand-edited, from another tool) is ignored.
QUALITY_ACCEPT_BY = "owner (--accept-score)"
QUALITY_ACCEPT_COMMANDS = re.compile(r"film film-\d+|bundle-audio|preview|bundle-audio --narration-only(?: --review)?|scene-voice film-\d+")


def _owner_accept_event(e) -> bool:
    """True for a quality/accepted event written by the owner's --accept-score (_quality_gate): a known command and `by`."""
    d = e.get("detail")
    if not isinstance(d, dict):
        return False
    c = d.get("command")
    return d.get("by") == QUALITY_ACCEPT_BY and isinstance(c, str) and QUALITY_ACCEPT_COMMANDS.fullmatch(c) is not None


def _quality_state(rec, job, actual=False):
    """None for a job the quality gate does not hold (_gated: Parler's expressive layer or an ElevenLabs job); else
    {event, fresh, score, passed, accepted, result (the scored json with the redo history applied now), digest,
    voicecheck (an ElevenLabs v2 job's takes: {takes, failed, ran, words_not_run}; no failed take is the gate's)}.
    `passed` needs a fresh score of at least QUALITY_MIN and no take whose voicecheck failed unaccepted."""
    if not _gated(rec, job):
        return None
    rows, _ = _job_units(rec, job)
    digest = _takes_digest(_takes_sha256(rec, job, list(rows), actual))
    d = _latest_quality(rec, job["job_id"])
    st = {"event": d, "digest": digest, "fresh": bool(d) and d.get("takes_set_sha256") == digest,
          "score": d.get("score") if d else None, "result": None, "accepted": False,
          "voicecheck": _voicecheck_state(rec, job)}
    st["passed"] = st["fresh"] and quality.passed(st["score"]) and not st["voicecheck"]["failed"]
    if st["fresh"]:
        try:
            st["result"] = quality.apply_redo_history(_json(rec.root / d["path"]), *_redo_history(rec, job), **_redo_cap(job))
        except (OSError, ValueError, KeyError):
            st["fresh"] = st["passed"] = False
        st["accepted"] = any(e["stage"] == "quality" and e["result"] == "accepted" and _owner_accept_event(e)
                             and e["detail"].get("job_id") == job["job_id"]
                             and e["detail"].get("takes_set_sha256") == digest
                             and e["detail"].get("score") == st["score"] for e in rec.data["events"])
    return st


OWNER_RECORD = "docs/OWNER_TASKS.md"   # the owner's record, found above the title root


def _names_job(job_id: str):
    """The owner-record match of a job id: a whole id, so narration-x1 is not narration-x1-u1."""
    return re.compile(rf"(?<![\w-]){re.escape(job_id)}(?![\w-])")


_WITHDRAWN = re.compile(r"\s*-\s*withdrawn:\s*(.*)")   # the owner's record: "      - withdrawn: <job_id> (<slug>)"


def _owner_approval(root, job_id: str, digest: str) -> dict:
    """The one definition of "the owner approved these takes" (scene-voice refusals 4 and 5), shared by the gate
    (_approved_take_set) and the cheap status reading (_approved_voice). Reads only:
    {owner: the owner's record or None, line_ok: a line names job_id (whole id) with digest[:12], line_names: a line
    names job_id at all, file: maison/narration-only-approval.json exists, file_digests: the takes_set_sha256 it names
    for job_id (None when unreadable), ok: line_ok and (no file, or the file names exactly [digest]), exists: an
    approval of job_id is on record (the file names it, or with no file an owner line does), approved: the digest
    (or its 12-hex prefix from an owner line) the approval names, or None, withdrawn: a `- withdrawn: <job_id>` line
    of the owner's record names job_id (whole id; the owner's "Withdraw them", 30 Nov 2026)}. A withdrawn job is
    never approved, whatever the approval file or an owner line says: ok and exists are False, approved None."""
    from eav import narration_bundle
    root = Path(root)
    owner = narration_bundle._owner_record(root, OWNER_RECORD)
    lines = owner.read_text(encoding="utf-8").splitlines() if owner is not None else []
    rx = _names_job(job_id)
    withdrawn = any(m is not None and rx.search(m.group(1)) for m in map(_WITHDRAWN.match, lines))
    lines = [ln for ln in lines if not _WITHDRAWN.match(ln)]   # a withdrawal line is never an approval line
    line_names = any(rx.search(ln) for ln in lines)
    line_ok = any(rx.search(ln) and digest[:12] in ln for ln in lines)
    apath = root / "maison" / narration_bundle.APPROVAL_FILE
    file_, digests = apath.exists(), None
    if file_:
        try:
            jobs = json.loads(apath.read_text(encoding="utf-8")).get("jobs")
            digests = [j.get("takes_set_sha256") for j in jobs or [] if isinstance(j, dict) and j.get("job_id") == job_id]
        except (OSError, ValueError, AttributeError):
            digests = None
    ok = line_ok and (not file_ or digests == [digest])
    exists = bool(digests) if file_ else line_names
    approved = (digests[0] if file_ and digests and isinstance(digests[0], str) else
                digest if not file_ and line_ok else None)
    if withdrawn:
        ok, exists, approved = False, False, None
    return {"owner": owner, "line_ok": line_ok, "line_names": line_names, "file": file_, "file_digests": digests,
            "ok": ok, "exists": exists, "approved": approved, "withdrawn": withdrawn}


def _recorded_qc_accepted(rec, job_id: str, digest: str, keys: set) -> set:
    """The units of job_id the owner accepted after listening (--accept-qc) for exactly these takes, as bundle-audio
    --narration-only or scene-voice recorded them; an acceptance of other takes never counts."""
    out = set()
    for e in rec.data["events"]:
        d = e["detail"]
        same = ((e["stage"], e["result"]) == ("bundle_audio", "narration_only")
                and any(isinstance(j, dict) and j.get("job_id") == job_id and j.get("takes_set_sha256") == digest
                        for j in d.get("jobs") or [])) or \
            ((e["stage"], e["result"]) == ("scene_voice", "built") and d.get("job_id") == job_id
             and d.get("takes_set_sha256") == digest)
        if same:
            out |= {k for k in d.get("qc_accepted") or [] if k in keys}
    return out


def _require_v2_listen(rec, cmd: str, job_id: str, digest: str) -> None:
    """A non-Parler (ElevenLabs) narration is cut into scene voices only on maison/narration-only-approval.json of
    schema v2 with owner_listen.listened_in_full true that names this job with the full takes digest (design §10;
    review of ElevenLabs Tasks 3-4, I2). An owner-record line, a v1 file or a v2 file without the full listen is
    refused. The bundle checks the rest of the file (mix hash, score bed, frames); this reads what scene-voice needs."""
    from eav import narration_bundle
    rel, v2 = narration_bundle.APPROVAL_REL, narration_bundle.APPROVAL_SCHEMA_V2
    fix = (f"The owner's v2 approval: {rel} (schema {v2}, jobs [{job_id}: takes_set_sha256 {digest}], "
           f"owner_listen.listened_in_full true after listening to the whole {PROG} bundle-audio --review file); "
           "never written for the owner")
    doc = narration_bundle._read_approval(rec)
    if doc is None:
        raise Stop(f"{cmd}: {job_id} is an ElevenLabs narration: it needs the owner's v2 approval, and {rel} is "
                   f"missing or unreadable (a line in {OWNER_RECORD} alone never releases it)", fix)
    if doc.get("schema") != v2:
        raise Stop(f"{cmd}: {rel} has schema {doc.get('schema')!r}; an ElevenLabs narration needs {v2} "
                   "(a v1 approval records no full listen)", fix)
    listen = doc.get("owner_listen")
    if not isinstance(listen, dict) or listen.get("listened_in_full") is not True:
        raise Stop(f"{cmd}: {rel} has no owner_listen.listened_in_full true: the owner approves an ElevenLabs "
                   "narration only after listening to the whole file", fix)
    named = [j.get("takes_set_sha256") for j in doc.get("jobs") or [] if isinstance(j, dict) and j.get("job_id") == job_id]
    if named != [digest]:
        raise Stop(f"{cmd}: {rel} names {job_id} with takes {named or None}, not the current takes {digest}", fix)


def _scene_voice_accepted(rec, job_id: str, st) -> bool:
    """True when the owner already recorded --accept-score on scene-voice for exactly this score and these takes."""
    return any(e["stage"] == "quality" and e["result"] == "accepted" and _owner_accept_event(e)
               and re.fullmatch(r"scene-voice film-\d+", str(e["detail"].get("command")))
               and e["detail"].get("job_id") == job_id and e["detail"].get("takes_set_sha256") == st["digest"]
               and e["detail"].get("score") == st["score"] for e in rec.data["events"])


def _approved_take_set(rec, job_id: str, film: int, accept_qc=None, accept_score=None) -> dict:
    """The owner-approved take set a film's scene voices are cut from (scene-voice, owner decision C, 30 Nov 2026;
    any engine whose narration the quality gate holds: Parler's expressive layer or ElevenLabs takes): {job, digest,
    score, quality_path}. Refuses (exit 2, or 5 for a score below the gate or a failed voicecheck) unless job_id is
    the film's current narration, gated, freshly scored at QUALITY_MIN or more on the actual takes (redone units
    included) with no take whose voicecheck failed unaccepted, quality/<job>.json names the same takes_set_sha256,
    the owner's record has a line with the job id and the digest's first 12 hex, no `withdrawn: <job_id>` line
    names it, and maison/narration-only-approval.json, when it exists, names this job with the full digest.
    Loudness is the audiobook master's gate, not this one. Nothing is written."""
    from eav import narration_bundle  # lazy, as bundle-audio --narration-only dispatches to it
    target = _film_target(film)
    r = f"--root {rec.root}"
    cmd = f"scene-voice {job_id} --film {film}"
    job = _latest_job(rec, "narration", target)
    if job is None or job["job_id"] != job_id:
        raise Stop(f"{cmd}: {job_id} is not the current narration of {target} "
                   f"({job['job_id'] if job else 'none imported'}); a redo job supplies its units through its "
                   "source job, and a chunk or retired job is never cut",
                   f"{PROG} scene-voice {job['job_id']} {r} --film {film}" if job else next_action(rec.root))
    st = _quality_state(rec, job, actual=True)
    if st is None:
        raise Stop(f"{cmd}: narration {job_id} is not a gated narration (no quality gate holds its "
                   "takes): scene voices come only from an owner-approved, quality-gated narration",
                   f"Voice {target} with Eleven v4 (split-passages, import-take) instead")
    if not st["fresh"]:
        raise Stop(f"{cmd}: the quality score of {job_id} is "
                   + ("missing" if not st["event"] else
                      f"stale ({st['score']:.1f} was scored on other takes than the current ones)"),
                   _score_hint(job, r))
    _voicecheck_refusal(cmd, job, st, r)
    if not st["passed"]:
        # The owner's own recorded acceptance of exactly this score on exactly these takes (owner amendment, 4 Dec
        # 2026: scene-voice honours --accept-score as film, bundle-audio and preview do). It never waives a failed
        # voicecheck (refused above), a stale score or any later gate; film-estimate reads the recorded event.
        if st["fresh"] and not st["voicecheck"]["failed"]:
            if _scene_voice_accepted(rec, job_id, st):
                pass
            elif accept_score is not None and round(float(accept_score), 1) == round(float(st["score"]), 1):
                rec.event("quality", "accepted", {"job_id": job_id, "score": st["score"],
                                                  "takes_set_sha256": st["digest"],
                                                  "command": f"scene-voice film-{film:02d}",
                                                  "by": QUALITY_ACCEPT_BY})
                print(f"{cmd}: quality {st['score']:.1f}/100 below {quality.QUALITY_MIN:g} accepted by the owner "
                      "(--accept-score, recorded).")
            else:
                raise Stop(f"QC failure: {cmd}: narration quality {st['score']:.1f}/100 of {job_id} is below "
                           f"{quality.QUALITY_MIN:g}" + (f" (--accept-score {accept_score} is not the current score)"
                                                         if accept_score is not None else ""),
                           _score_hint(job, r) + f" (or the owner names the exact score: {cmd} --accept-score "
                           f"{st['score']:.1f})", code=5)
        else:
            raise Stop(f"QC failure: {cmd}: narration quality {st['score']:.1f}/100 of {job_id} is below "
                       f"{quality.QUALITY_MIN:g}", _score_hint(job, r), code=5)
    digest = st["digest"]
    qpath = rec.root / "quality" / f"{job_id}.json"
    try:
        qdigest = _json(qpath).get("takes_set_sha256")
    except (OSError, ValueError, AttributeError):
        qdigest = None
    if qdigest != digest:
        raise Stop(f"{cmd}: quality/{job_id}.json names takes_set_sha256 {qdigest!r}, not the current "
                   f"takes {digest}", _score_hint(job, r, redo=False))
    ask = (f"The owner approves the exact current takes first: a line in {OWNER_RECORD} naming {job_id} "
           f"with takes {digest[:12]}; never written for the owner")
    ap = _owner_approval(rec.root, job_id, digest)
    if ap["owner"] is None:
        raise Stop(f"{cmd}: the owner's record {OWNER_RECORD} is not a file above {rec.root}", ask)
    if ap["withdrawn"]:
        raise Stop(f"{cmd}: the owner withdrew {job_id} (a \"withdrawn: {job_id}\" line in {ap['owner']}); its takes are "
                   "never cut into scene voices", "The film's narration is ElevenLabs (references/earnalism-voice.md); "
                   "only the owner reverses a withdrawal")
    if not ap["line_ok"]:
        raise Stop(f"{cmd}: the owner's record {ap['owner']} has no line naming {job_id} with takes {digest[:12]}",
                   ask)
    if ap["file"] and ap["file_digests"] != [digest]:
        raise Stop(f"{cmd}: {narration_bundle.APPROVAL_REL} names {job_id} with takes {ap['file_digests'] or None}, "
                   f"not the current takes {digest}",
                   f"The owner approves the exact current takes first: {narration_bundle.APPROVAL_REL} naming "
                   f"{job_id} with takes_set_sha256 {digest}, and a line in {OWNER_RECORD} naming it with "
                   f"takes {digest[:12]}; never written for the owner")
    if _engine(job) != "parler":   # design §10: an ElevenLabs job is cut only on the owner's v2 full-listen approval
        _require_v2_listen(rec, cmd, job_id, digest)
    # Listen's two truncation gates (PR #91 review I1), the bundle's own functions: a line the score flags
    # `truncation` and a qc.narration_suspects unit pass only when the owner accepted them after listening
    # (--accept-qc now, or recorded for exactly these takes by bundle-audio --narration-only or scene-voice)
    plan = _plan(rec)
    style = job.get("style")
    units = [u for sc in plan["plan"]["films"][film - 1]["scenes"]
             for u in voice_units(sc, {"description": ""}, None, plan["language"],
                                  *([style] if style is not None else []))]
    keys = {u["unit_key"] for u in units}
    explicit = {k for k in (accept_qc or ()) if k}
    unknown = sorted(explicit - keys)
    if unknown:
        raise Stop(f"{cmd}: --accept-qc names unit(s) that are not narration units of {target}: {', '.join(unknown)}",
                   "Pass the unit_key values exactly as the refusal lists them")
    accepted = explicit | _recorded_qc_accepted(rec, job_id, digest, keys)
    groups = [(job, units)]
    flagged = narration_bundle._score_truncated([st["result"]])
    seen = narration_bundle._score_truncation_gate(sys.modules[__name__], rec, groups, flagged, accepted, cmd)
    _truncation_gate(rec, groups, seen, f"{PROG} {cmd}")
    return {"job": job, "digest": digest, "score": st["score"], "quality_path": qpath,
            "qc_accepted": sorted(accepted)}


def _score_job(rec, job) -> dict:
    """Score the current takes of a film narration job (or group), write quality/<job_id>.json and
    record quality/scored. Returns the result (with the redo history applied)."""
    rows, _ = _job_units(rec, job)
    if not rows:
        raise Stop(f"the job.json rows of {job['job_id']} cannot be read", "Report as a bug")
    textless = [k for k, r_ in rows.items() if not r_.get("text")]
    if textless:   # a v1 take manifest keeps no unit text: it comes from plan.json (jobunits, via _unit_texts)
        raise Stop(f"{job['job_id']}: {len(textless)} unit row(s) have no text ({', '.join(textless[:4])}"
                   f"{'...' if len(textless) > 4 else ''}), so the score cannot measure their speaking rate; a "
                   "take manifest v1 takes its unit text from plan.json",
                   f"Restore plan.json for {job['target']} ({PROG} plan --root {rec.root}), then {PROG} score "
                   f"{job['job_id']} --root {rec.root}")
    expressive_, engine = _expressive(rec, job), _engine(job)
    wav_dir = _one_dir(rec, job)
    result = quality.score_narration(list(rows.values()), wav_dir, _voices(rec, job), expressive_, engine=engine,
                                     pause_units=_pause_units(rec, job) if engine != "parler" else ())
    quality.apply_redo_history(result, *_redo_history(rec, job), **_redo_cap(job))
    takes = _takes_sha256(rec, job, list(rows), actual=True)
    replaced = _replacements(rec, job)
    result.update(job_id=job["job_id"], chunk_job_ids=_chunk_ids(job), target=job["target"],
                  takes_sha256=takes, takes_set_sha256=_takes_digest(takes),
                  replaced_units={k: d["job_id"] for k, d in replaced.items()})
    path = _write_json(rec.root / "quality" / f"{job['job_id']}.json", result)
    redo = [f for f in result["flagged"] if f["action"] == "redo"]
    rec.event("quality", "scored", {
        "job_id": job["job_id"], "score": result["score"], "categories": result["categories"],
        "quality_min": quality.QUALITY_MIN, "passed": quality.passed(result["score"]),
        "expressive": expressive_, "lines": result["lines"], "path": _rel(rec, path),
        "json_sha256": sha256_file(path), "takes_set_sha256": result["takes_set_sha256"],
        "redo_lines": len(redo), "listen_lines": len(result["flagged"]) - len(redo)})
    return result


def _score_line(result) -> str:
    s = result["score"]
    redo = [f for f in result["flagged"] if f["action"] == "redo"]
    return (f"quality {s:.1f}/100 over {result['lines']} lines ({result['minutes']:.1f} min, "
            + ("expressive mix" if result["expressive"] else "raw takes") + "): "
            + (f"≥{quality.QUALITY_MIN:g} ok" if quality.passed(s) else
               f"below {quality.QUALITY_MIN:g}: {len(redo)} line(s) to redo, "
               f"{len(result['flagged']) - len(redo)} to listen to"))


def _print_score(rec, job, result):
    print(f"{_used(job)} {job['target']}: {_score_line(result)}")
    print("  categories: " + ", ".join(f"{c} {v:g}/{quality.WEIGHTS[c]}" for c, v in result["categories"].items()))
    for action, what in (("redo", "voice again (a new take fixes it)"),
                         ("listen", "listen (the mix handles level/clipping/edges; capped redos)")):
        lines = [f for f in result["flagged"] if f["action"] == action]
        if not lines:
            continue
        print(f"  {action}: {len(lines)} line(s) to {what}:")
        for f in lines:
            extra = (f" [redo {f['pending_redo']} pending]" if f.get("pending_redo") else
                     f" [{f['reason']}]" if f.get("reason") else
                     f" [redone {f['redo_rounds']}x]" if f.get("redo_rounds") else "")
            print(f"    {f['unit_key']}" + (f" ({f['voice']})" if f.get("voice") else "")
                  + f": {f['chars']} chars; " + "; ".join(f"{x['category']}: {x['detail']}" for x in f["flags"])
                  + extra)
    if _engine(job) != "parler":
        vc = _voicecheck_state(rec, job)
        if vc["takes"]:
            print(f"  voicecheck: {vc['takes']} take(s), {len(vc['failed'])} failed"
                  + (": " + "; ".join(f"{f['take_id']} ({', '.join(f['failures'])})" for f in vc["failed"][:8])
                     if vc["failed"] else "")
                  + (f"; the words check did not run on {len(vc['words_not_run'])} (the owner's full listen "
                     "covers the words)" if vc["words_not_run"] else ""))
        else:
            print("  voicecheck: none on record (a take manifest v1 has no per-take voicecheck); the owner's full "
                  "listen covers the takes")
        for c in _redo_commands(rec, job, result) if not quality.passed(result["score"]) else []:
            print(f"  to redo: {c}")
    print(f"  written: {rec.root / 'quality' / (job['job_id'] + '.json')}")


def _voicecheck_next(job, st):
    """The next step for an ElevenLabs job with a failed take (none: nothing failed)."""
    failed = st["voicecheck"]["failed"]
    if not failed:
        return None
    return (f"Voicecheck failed on {', '.join(f['take_id'] for f in failed[:8])}: voice each again "
            f"(eleven reserve --redo <take_id>=<codes>, then import-take --manifest <takes-plan.json> --redo-of "
            f"{job['job_id']}), or the owner listens and imports it with --accept <take_id>=\"<reason>\"")


def _quality_next(rec, job, r, film_cmd=None):
    """next_action's quality step for a film narration job: None when nothing is due. Without
    film_cmd: a missing/stale score, or a low score with lines to redo; with film_cmd: a low score
    with only lines to listen to that the owner has not accepted (the film step then names
    --accept-score)."""
    try:
        st = _quality_state(rec, job)
    except (Stop, ValueError, OSError):
        return f"{PROG} score {job['job_id']} {r}" if film_cmd is None else None
    if st is None or st["passed"] or st["accepted"]:
        return None
    if film_cmd is None:
        if not st["fresh"]:
            return (f"{PROG} score {job['job_id']} {r} (the narration quality score, gate "
                    f"≥ {quality.QUALITY_MIN:g}, of the current takes; film, bundle-audio and preview "
                    "refuse a gated title without it)")
        cmds = _redo_commands(rec, job, st["result"])
        if cmds:
            return (f"Quality {st['score']:.1f}/100 is below {quality.QUALITY_MIN:g}: voice the flagged "
                    f"lines again: {'; '.join(cmds)}"
                    + (f" (or {PROG} score {job['job_id']} {r} --rates <rates.json> --redo builds them)"
                       if _engine(job) == "parler" else "") + "; run and import them, then score again")
        return _voicecheck_next(job, st)
    if st["voicecheck"]["failed"]:
        return _voicecheck_next(job, st)
    n = len(st["result"]["flagged"])
    return (f"Quality {st['score']:.1f}/100 is below {quality.QUALITY_MIN:g} and none of its {n} flagged "
            f"line(s) is left to voice again (quality/{job['job_id']}.json). The owner listens to them; "
            f"to go ahead on that listen: {film_cmd} --accept-score {st['score']:.1f}")


def _quality_gate(rec, job, args, cmd) -> dict:
    """Refuse film/bundle-audio/preview of a gated title (Parler's expressive layer, or ElevenLabs takes) whose
    narration has no current score of at least QUALITY_MIN, or has a take whose voicecheck failed unaccepted
    (never waived by --accept-score), unless the owner names the exact current score with --accept-score
    (recorded). Other titles are never gated (None)."""
    given = getattr(args, "accept_score", None)
    st = _quality_state(rec, job, actual=True)
    if st is None:
        return None
    r = f"--root {rec.root}"
    if not st["fresh"]:
        raise Stop(f"{cmd}: narration {_used(job)} has "
                   + ("no quality score" if not st["event"] else
                      f"a quality score ({st['score']:.1f}) of other takes than the current ones")
                   + f" (gate ≥ {quality.QUALITY_MIN:g} for a gated title)",
                   _score_hint(job, r))
    _voicecheck_refusal(cmd, job, st, r)
    if st["passed"]:
        if given is not None:
            raise Stop(f"--accept-score {given}: the current score {st['score']:.1f} already passes "
                       f"{quality.QUALITY_MIN:g}", "Drop --accept-score and rerun")
        return {"score": st["score"], "takes_set_sha256": st["digest"], "accepted": False}
    if given is None or round(float(given), 1) != round(float(st["score"]), 1):
        redo = _redo_commands(rec, job, st["result"])
        raise Stop(f"QC failure: {cmd}: narration quality {st['score']:.1f}/100 is below "
                   f"{quality.QUALITY_MIN:g}" + (f" (--accept-score {given} is not the current score)"
                                                 if given is not None else "")
                   + f"; {len(redo)} command(s) to redo lines (quality/{job['job_id']}.json)",
                   _score_hint(job, r)
                   + ("" if redo else f" (nothing left to redo: the owner listens to the flagged lines "
                      f"and may pass --accept-score {st['score']:.1f})"), code=5)
    rec.event("quality", "accepted", {"job_id": job["job_id"], "score": st["score"],
                                      "takes_set_sha256": st["digest"], "command": cmd,
                                      "by": QUALITY_ACCEPT_BY})
    print(f"{cmd}: quality {st['score']:.1f}/100 below {quality.QUALITY_MIN:g} accepted by the owner "
          "(--accept-score, recorded).")
    return {"score": st["score"], "takes_set_sha256": st["digest"], "accepted": True}


def cmd_score(args):
    rec = _record(args.root)
    job = _quality_job(rec, args.job_id)
    result = _score_job(rec, job)
    _print_score(rec, job, result)
    if not args.redo:
        return
    if quality.passed(result["score"]):
        print(f"--redo: nothing to build, the score passes {quality.QUALITY_MIN:g}.")
        return
    if _engine(job) != "parler":   # an ElevenLabs line is a take: eleven reserve --redo, not a unit-redo job
        cmds = _redo_commands(rec, job, result)
        raise Stop(f"--redo builds Parler narration jobs (job narration --redo-units); {job['job_id']} is "
                   f"{_engine(job)}: a flagged line is voiced again as a take, never built here",
                   "; ".join(cmds) if cmds else
                   "No line has a take to voice again (a take manifest v1 has one take per scene): the owner "
                   "listens to the flagged lines and re-imports the title as a v2 job if they need voicing again")
    specs = _redo_specs(rec, job, result)
    if not specs:
        print("--redo: no line is left to voice again (each is pending, capped at "
              f"{quality.MAX_REDO_ROUNDS} rounds, or a listen line); the owner listens.")
        return
    if not args.rates:
        raise Stop("--redo builds narration jobs: pass --rates <rates.json> (the measured rates)",
                   f"{PROG} score {job['job_id']} --root {rec.root} --rates <rates.json> --redo")
    for chunk, keys in specs:
        _redo_units(rec, argparse.Namespace(
            kind="narration", replace_chunk=None, spec=None, job_id=None, clause=None, reel=None,
            redo_units=f"{chunk}:{','.join(keys)}", rates=args.rates, ledger=args.ledger))


# ---------------------------------------------------------------- film score (eav.film_quality)
FILM_FIX_TEXT = {"regenerate_still": "regenerate the still (a stills job with that key and a new prompt)",
                 "retime": "retime (narration pauses / subtitle cues; rerun film)",
                 "remix": "remix (rebalance the score bed; rerun film)",
                 "rerender": "rerender (rerun film)",
                 "listen": "the owner looks or listens (advisory)",
                 "review": "review the stills and clips by eye (eav still-review sheet, then record)"}


def _film_id(value) -> str:
    """film-NN from a film id: 1, 01 or film-01."""
    m_ = re.fullmatch(r"(?:film-)?0*(\d{1,3})", str(value).strip())
    if not m_ or int(m_.group(1)) < 1:
        raise Stop(f"{value!r} is not a film id (1, 01 or film-01)", f"{PROG} film-score film-01 --root <dir>")
    return _film_target(int(m_.group(1)))


def _latest_film_art(rec, t):
    arts = _artifacts(rec, "film", target=t)
    return arts[-1] if arts else None


def _latest_film_score(rec, t):
    """The latest quality/film_scored event detail of a film target, or None."""
    return next((e["detail"] for e in reversed(rec.data["events"]) if e["stage"] == "quality"
                 and e["result"] == "film_scored" and e["detail"].get("target") == t), None)


def _film_score_state(rec, art, actual=False) -> dict:
    """{event, sha256, fresh, score, passed, accepted} of a film artifact's latest film score: fresh
    when it scored this mp4 (the file's own sha256 with actual, else the recorded one)."""
    t = art["meta"]["target"]
    sha = sha256_file(rec.root / art["path"]) if actual else art["sha256"]
    d = _latest_film_score(rec, t)
    fresh = bool(d) and d.get("film_sha256") == sha
    score = d.get("score") if d else None
    return {"event": d, "sha256": sha, "fresh": fresh, "score": score,
            "passed": fresh and film_quality.passed(score),
            "accepted": fresh and any(e["stage"] == "quality" and e["result"] == "film_accepted"
                                      and e["detail"].get("target") == t
                                      and e["detail"].get("film_sha256") == sha
                                      and e["detail"].get("score") == score for e in rec.data["events"])}


def _linked_stills(rec, t) -> dict:
    """key -> still of a film assembled from picks and patches (_film_stills links them into film/<t>/stills)."""
    folder = rec.root / "film" / t / "stills"
    return {p.stem: p for p in sorted(folder.iterdir()) if p.suffix.lower() in film.STILL_EXTS} \
        if folder.is_dir() else {}


def _score_film_art(rec, art) -> dict:
    """Score an assembled film (its mp4, timing, subtitles, mix and the exact stills it used), write
    quality/<film-NN>.json and record quality/film_scored. Returns the result."""
    t = art["meta"]["target"]
    films = _plan(rec)["plan"]["films"]
    n = int(t.split("-", 1)[1])
    if not 1 <= n <= len(films):
        raise Stop(f"{t} is not in the plan", f"{PROG} status --root {rec.root}")
    mp4 = rec.root / art["path"]
    folder = mp4.parent
    if not mp4.is_file() or not (folder / "timing.json").is_file():
        raise Stop(f"{t}: {art['path']} or its timing.json is missing",
                   f"{PROG} film --shots ... (a cut assembled before film-score covered it)"
                   if art["meta"].get("mode") == "shots" else f"{PROG} status --root {rec.root}")
    sha = sha256_file(mp4)
    opt = lambda p: p if p.is_file() else None  # noqa: E731 (a missing one is unmeasured, never full points)
    size = tuple(art["meta"].get("size") or (1920, 1080))
    if art["meta"].get("mode") == "shots":
        spans = art["meta"].get("shot_spans")
        if not spans:
            raise Stop(f"{t}: {art['path']} records no shot spans (assembled before film-score covered --shots cuts)",
                       f"Assemble it again: {PROG} film --root {rec.root} --film {n} --shots --logo <lockup> --end-card "
                       "<END> --title <T> --author <A>")
        stills = {}
        for m_ in art["meta"].get("face_media") or []:   # the stills the cut shows, as it recorded them
            if m_["kind"] != "still":
                continue
            f = rec.root / m_["path"]
            if not f.is_file():
                raise Stop(f"{t}: the still {m_['key']} of the cut ({m_['path']}) is missing", f"{PROG} status --root {rec.root}")
            stills[m_["key"]] = f
        result = film_quality.score_film(
            mp4, folder / "timing.json", films[n - 1]["scenes"], stills, mix_wav=opt(folder / "audio" / "film.mix.wav"),
            narration_wav=opt(folder / "narration.wav"), srt=opt(folder / f"{t}.srt"), size=size,
            mode="shots", shots=spans)
    else:
        result = film_quality.score_film(
            mp4, folder / "timing.json", films[n - 1]["scenes"],
            (film_quality.stills_map(rec.root, art["meta"]["stills_by_key"]) if "stills_by_key" in art["meta"]
             else _linked_stills(rec, t)),
            mix_wav=opt(folder / "mix.wav"), narration_wav=opt(folder / "narration.wav"),
            srt=opt(folder / f"{t}.srt"), size=size)
    result.update(target=t, film_path=art["path"], film_sha256=sha)
    # the still review (owner, 14 Dec 2026): the measured signals cannot see a wrong hand, an extra horse or a beard
    # on a clean-shaven man; every still and clip of the cut needs a visual review of its file, and an open high
    # defect holds the score below the gate (eav.stillreview)
    stillreview.apply(result, stillreview.evaluate(stillreview.load(rec.root), stillreview.media_of(art),
                                                   stillreview.cameras_of(art)), film_quality.FILM_QUALITY_MIN)
    _hold_for_lessons(rec, result)
    path = _write_json(rec.root / "quality" / f"{t}.json", result)
    fixes = {}
    for f in result["findings"]:
        k = f["fix"].split(":", 1)[0]
        fixes[k] = fixes.get(k, 0) + 1
    rec.event("quality", "film_scored", {
        "target": t, "score": result["score"], "categories": result["categories"],
        "film_quality_min": film_quality.FILM_QUALITY_MIN, "passed": film_quality.passed(result["score"]),
        "film_sha256": sha, "path": _rel(rec, path), "json_sha256": sha256_file(path),
        "findings_by_fix": fixes, "unmeasured": len(result["unmeasured"]),
        "measured_score": result.get("measured_score"),
        "still_review": {k: result["still_review"][k] for k in ("media", "reviewed", "open", "blocked", "digest")},
        "lessons_owed": result["lessons_owed"]})
    return result


def _lessons_owed(rec) -> list:
    """The defect kinds this title owes a lesson for (defects.owed on the title's pipeline): seen in two incidents with
    no enforced gate and no gated lessons-registry entry. [] without a defect ledger."""
    from . import defects, lessons_registry
    if not defects.ledger_path(rec.root).is_file():
        return []
    return defects.owed(rec.root, lessons_registry.load(), pipeline=rec.data.get("pipeline"))


def _hold_for_lessons(rec, result):
    """Spec 3.5: while any lesson is owed the film score is held below the gate (the measured score is kept)."""
    owed = _lessons_owed(rec)
    result["lessons_owed"] = owed
    if owed:
        gate = film_quality.FILM_QUALITY_MIN
        result["score"] = round(min(float(result["score"]), gate - stillreview.BLOCK_CAP_BELOW_GATE), 1)
        result.setdefault("findings", []).append({
            "category": "lessons_owed", "at_s": None, "fix": "review",
            "detail": f"defect kind(s) {', '.join(owed)} seen in two incidents or more with no enforced gate and no "
                      "gated lessons-registry entry: build the gate and its registry entry "
                      "(references/lessons-registry.json, defect_kind), then score again"})


def _film_fix_summary(result) -> str:
    """'regenerate stills a, b; 2 remix; ...' of a film score's non-advisory findings."""
    keys, counts = [], {}
    for f in result["findings"]:
        kind, _, key = f["fix"].partition(":")
        if kind == "regenerate_still" and key and key not in keys:
            keys.append(key)
        elif kind not in ("regenerate_still", "listen"):
            counts[kind] = counts.get(kind, 0) + 1
    parts = ([f"regenerate still(s) {', '.join(keys)} (a stills job with those keys)"] if keys else [])
    parts += [f"{v} {k} finding(s)" for k, v in counts.items()]
    return "; ".join(parts) or "only advisory (listen) findings"


def _print_film_score(rec, result):
    s, t = result["score"], result["target"]
    print(f"{t} film quality {s:.1f}/100 ("
          + (f"≥{film_quality.FILM_QUALITY_MIN:g} ok" if film_quality.passed(s)
             else f"below {film_quality.FILM_QUALITY_MIN:g}") + f"; {result['elapsed_s']:.0f} s)")
    print("  categories: " + ", ".join(f"{c} {v:g}/{film_quality.WEIGHTS[c]}"
                                       for c, v in result["categories"].items()))
    sr = result.get("still_review")
    if sr:
        print(f"  still review: {sr['reviewed']}/{sr['media']} stills and clips reviewed; open defects high "
              f"{sr['open']['high']}, medium {sr['open']['medium']}, low {sr['open']['low']}; measured "
              f"{sr['measured_score']:.1f}, -{sr['penalty']:g}"
              + (f"; BLOCKED: {'; '.join(sr['blocked'])}" if sr["blocked"] else ""))
    if result.get("lessons_owed"):
        print(f"  lessons owed: {', '.join(result['lessons_owed'])}: the score is held below "
              f"{film_quality.FILM_QUALITY_MIN:g} until each has a gate (references/lessons-registry.json)")
    groups = {}
    for f in result["findings"]:
        groups.setdefault(f["fix"].split(":", 1)[0], []).append(f)
    for kind in ("regenerate_still", "review", "retime", "remix", "rerender", "listen"):
        found = groups.get(kind)
        if not found:
            continue
        print(f"  {kind}: {len(found)} finding(s): {FILM_FIX_TEXT[kind]}:")
        for f in found:
            at = f"{f['at_s']:.1f} s " if f["at_s"] is not None else ""
            key = f" [{f['fix'].split(':', 1)[1]}]" if ":" in f["fix"] else ""
            print(f"    {at}{f['category']}: {f['detail']}{key}")
    print(f"  written: {rec.root / 'quality' / (t + '.json')}")


def _film_score_next(rec, t, r, low_only=False):
    """next_action's film-score step for an assembled film: None when nothing is due. low_only:
    only a current score below the gate that the owner has not accepted (its fixes)."""
    art = _latest_film_art(rec, t)
    if art is None:
        return None
    st = _film_score_state(rec, art)
    if not st["fresh"]:
        if low_only:
            return None
        return (f"{PROG} film-score {t} {r} (the film quality score, gate ≥ "
                f"{film_quality.FILM_QUALITY_MIN:g}, of {art['path']}; qc and social refuse a film without it)")
    if st["passed"] or st["accepted"]:
        return None
    try:
        fixes = _film_fix_summary(_json(rec.root / st["event"]["path"]))
    except (OSError, ValueError, KeyError):
        fixes = "see the findings"
    return (f"Film quality {st['score']:.1f}/100 of {t} is below {film_quality.FILM_QUALITY_MIN:g} "
            f"(quality/{t}.json): {fixes}; then rerun film (it scores the new cut). Only after the "
            f"owner's review of the findings: {PROG} qc {r} --accept-film-score {st['score']:.1f}")


def _film_score_gate(rec, args, cmd) -> dict:
    """Refuse qc/social while the latest film (also a `--shots` cut) of a target has no film score of its current mp4
    (sha256) of at least FILM_QUALITY_MIN, unless the owner names that exact score with
    --accept-film-score (recorded as quality/film_accepted). Returns target -> {score,
    film_sha256, accepted}."""
    given = [round(float(g), 1) for g in (getattr(args, "accept_film_score", None) or [])]
    r = f"--root {rec.root}"
    latest = {}
    for a in rec.data["artifacts"]:
        if a["kind"] == "film":
            latest[a["meta"]["target"]] = a
    out, accept, used = {}, [], set()
    for t, art in sorted(latest.items()):
        st = _film_score_state(rec, art, actual=True)
        if not st["fresh"]:
            raise Stop(f"{cmd}: {t} has " + ("no film quality score" if not st["event"] else
                                             f"a film quality score ({st['score']:.1f}) of another cut "
                                             f"than {art['path']} now (sha256 differs)")
                       + f" (gate ≥ {film_quality.FILM_QUALITY_MIN:g})", f"{PROG} film-score {t} {r}")
        ev = stillreview.evaluate(stillreview.load(rec.root), stillreview.media_of(art),
                                  stillreview.cameras_of(art))
        if (st["event"].get("still_review") or {}).get("digest") != stillreview.digest(ev):
            raise Stop(f"{cmd}: the still review of {t} changed since its film score (or the score predates the "
                       "still review): the score no longer describes the cut",
                       f"{PROG} film-score {t} {r} (then rerun {cmd})")
        if sorted(st["event"].get("lessons_owed") or []) != _lessons_owed(rec):
            raise Stop(f"{cmd}: the lessons owed by this title changed since the film score of {t} (now: "
                       f"{', '.join(_lessons_owed(rec)) or 'none'}): the score no longer holds",
                       f"{PROG} film-score {t} {r} (then rerun {cmd})")
        if st["passed"]:
            out[t] = {"score": st["score"], "film_sha256": st["sha256"], "accepted": False}
            continue
        if round(float(st["score"]), 1) not in given:
            raise Stop(f"QC failure: {cmd}: {t} film quality {st['score']:.1f}/100 is below "
                       f"{film_quality.FILM_QUALITY_MIN:g}"
                       + (f" (--accept-film-score {', '.join(f'{g:g}' for g in given)} is not its current "
                          "score)" if given else "") + f" (quality/{t}.json)",
                       _film_score_next(rec, t, r) or f"{PROG} film-score {t} {r}", code=5)
        used.add(round(float(st["score"]), 1))
        accept.append((t, st))
    unused = [g for g in given if g not in used]
    if unused:
        raise Stop(f"--accept-film-score {', '.join(f'{g:g}' for g in unused)}: no film below the gate "
                   "has that current score", "Drop it (or name the exact current score) and rerun")
    for t, st in accept:
        rec.event("quality", "film_accepted", {"target": t, "score": st["score"],
                                               "film_sha256": st["sha256"], "command": cmd,
                                               "by": "owner (--accept-film-score)"})
        print(f"{cmd}: {t} film quality {st['score']:.1f}/100 below {film_quality.FILM_QUALITY_MIN:g} "
              "accepted by the owner (--accept-film-score, recorded).")
        out[t] = {"score": st["score"], "film_sha256": st["sha256"], "accepted": True}
    return out


def cmd_film_score(args):
    rec = _record(args.root)
    t = _film_id(args.film_id)
    art = _latest_film_art(rec, t)
    if art is None:
        raise Stop(f"{t} is not assembled yet", next_action(rec.root))
    _print_film_score(rec, _score_film_art(rec, art))


def _still_review_shot_text(rec, t) -> dict:
    """(scene, shot n) -> {subject, vo} of a shots cut's shot plans (film/<t>/shots/<scene>.json)."""
    out = {}
    for f in sorted((rec.root / "film" / t / "shots").glob("*.json")):
        try:
            d = _json(f)
        except (OSError, ValueError):
            continue
        for sh in d.get("shots") or []:
            out[(d.get("scene_id"), sh.get("n"))] = {"subject": sh.get("subject"),
                                                    "vo": (sh.get("sound") or {}).get("vo")}
    return out


def _still_review_sheet(rec, t, media, review, out, every, batch):
    """One jpg per still (a clip as three frames side by side), manifest(-NN).json and canon.md in an empty folder."""
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise Stop(f"{out} is not empty", "Name a new or empty folder with --out")
    out.mkdir(parents=True, exist_ok=True)
    bible_p = rec.root / "specs" / "world-bible.json"
    bible = _json(bible_p) if bible_p.is_file() else {}
    (out / "canon.md").write_text(stillreview.canon_text(bible), encoding="utf-8")
    text = _still_review_shot_text(rec, t)
    items = [m for m in media if every or m["sha256"] not in review["records"]]
    rows = []
    for m in items:
        src = rec.root / m["path"]
        if not src.is_file():
            raise Stop(f"{m['key']}: {m['path']} is missing", f"{PROG} media-pull --root {rec.root}")
        jpg = out / f"{m['key']}.jpg"
        if m["kind"] == "still":
            cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", "scale=1280:-2", "-q:v", "3", str(jpg)]
        else:
            dur = film._duration(src)
            ins = []
            for f in (0.08, 0.5, 0.92):
                ins += ["-ss", f"{dur * f:.3f}", "-i", str(src)]
            cmd = ["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex",
                   "[0:v]scale=640:-2[a];[1:v]scale=640:-2[b];[2:v]scale=640:-2[c];[a][b][c]hstack=3",
                   "-frames:v", "1", "-q:v", "3", str(jpg)]
        subprocess.run(cmd, check=True)
        tx = text.get((m["scene"], m["shot"]), {})
        rows.append({"key": m["key"], "kind": m["kind"], "sha256": m["sha256"], "picture": jpg.name,
                     "scene": m["scene"], "shot": m["shot"], "subject": tx.get("subject") or m.get("subject"),
                     "vo": tx.get("vo"),
                     "known_defects": (review["records"].get(m["sha256"]) or {}).get("defects", [])})
    size = batch if batch and batch > 0 else max(1, len(rows))
    parts = [rows[i:i + size] for i in range(0, len(rows), size)] or [[]]
    names = []
    for i, part in enumerate(parts, 1):
        name = "manifest.json" if len(parts) == 1 else f"manifest-{i:02d}.json"
        _write_json(out / name, {"schema": "eav.still-review-sheet/1", "film": t, "items": part,
                                 "canon": "canon.md", "answer": "a JSON list of {key, sha256, verdict "
                                 "(clean|defect), defects: [{severity (high|medium|low), kind, detail}]}"})
        names.append(name)
    return rows, names


def _job_review_media(rec, job_id) -> list:
    """still-review --job: the candidates of an imported stills, edit or sheets job as review media (one still per
    file, keyed by its file stem), with the job item's prompt or instruction as the subject. The check line reads
    these records by sha256 (checkline.clean): a candidate, a sheet or a plate is clean only once a person looked."""
    job = next((j for j in _jobs(rec) if j["job_id"] == job_id), None)
    if job is None or job["kind"] not in PICK_KINDS or not job["imported"] or _ended(job):
        raise Stop(f"{job_id} is not an imported stills, edit or sheets job", f"{PROG} status --root {rec.root}")
    words = {}
    try:
        if job.get("inputs_zip") is None:   # a touch-up has no notebook and no zip: its words are its ops' notes
            raise KeyError("inputs_zip")
        with zipfile.ZipFile(rec.root / job["inputs_zip"]) as z:
            for it in json.loads(z.read("job.json")).get("items") or []:
                if isinstance(it, dict) and it.get("key"):
                    words[it["key"]] = it.get("subject") or it.get("instruction") or it.get("prompt")
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        pass
    if job["kind"] == "touchup":
        try:
            for it in json.loads(job["manifest"].read_text(encoding="utf-8")).get("items") or []:
                notes = [str(o["note"]) for o in it.get("ops") or [] if isinstance(o, dict) and o.get("note")]
                words[it["key"]] = "touch-up of " + str(it.get("source")) + (": " + "; ".join(notes) if notes else "")
        except (OSError, KeyError, ValueError, TypeError, AttributeError):
            pass
    out = []
    for stem, path in sorted(_stills_files(rec, job_id, job["kind"]).items()):
        base = re.sub(r"--c\d+$", "", stem)
        out.append({"key": stem, "kind": "still", "path": path.relative_to(rec.root).as_posix(),
                    "sha256": sha256_file(path), "scene": None, "shot": None,
                    "subject": words.get(stem) or words.get(base)})
    return out


def _learn_review(rec, key, found, sha, at, job=None) -> list:
    """Each recorded defect goes through the reviewer-vocabulary map (eav/defectmap.py, references/defect-map.json): a
    kind it names becomes a row of learning/defects.jsonl (a symptom row carrying reviewer_kind, scope, map_rule and
    map_version; features from the plan's shot), any other is kept in learning/unclassified.jsonl, never dropped.
    Returns the reviewer kind texts kept unclassified (15 Dec 2026: 450 of 554 recorded defects had only been
    printed as not learned)."""
    from . import checkline, defectmap
    try:
        shot = checkline.plan_resolver(rec.root)(key) or {}
    except (OSError, ValueError, KeyError, TypeError):
        shot = {}
    try:   # the review is saved before this runs: its record says whether the file is a still or a clip
        media = (stillreview.load(rec.root)["records"].get(sha) or {}).get("kind")
    except (OSError, ValueError):
        media = None
    got = defectmap.learn(rec.root, key, found, sha, at, media=media, shot=shot, job=job)
    return [o["reviewer_kind"] for o in got if o["kind"] is None]


def _print_unlearned(unlearned):
    if unlearned:
        print("Unclassified (no rule of references/defect-map.json and no kind of references/defect-kinds.json names "
              "them; kept in learning/unclassified.jsonl): " + ", ".join(sorted(set(unlearned)))
              + f". See {PROG} learn-report; add a map rule, then {PROG} learn-backfill --apply.")


def cmd_still_review(args):
    rec = _record(args.root)
    if getattr(args, "job", None):   # a job's candidates (stills, edit, sheets): the check line's review records
        t = args.job
        media, art = _job_review_media(rec, args.job), None
        if args.action == "flag":
            raise Stop("still-review flag names a still of a cut, not a job candidate",
                       f"Record the candidate's defect with {PROG} still-review record --job {args.job} --results F")
    else:
        t = _film_id(args.film)
        art = _latest_film_art(rec, t)
        if art is None:
            raise Stop(f"{t} is not assembled yet", next_action(rec.root))
        media = stillreview.media_of(art)
    cameras = stillreview.cameras_of(art) if art is not None else {}
    review = stillreview.load(rec.root)
    by_key = {}
    for m in media:
        by_key.setdefault(m["key"], m)
    r = f"--root {rec.root}"
    if args.action == "status":
        ev = stillreview.evaluate(review, media, cameras)
        print(f"{t}: {ev['reviewed']}/{ev['media']} stills and clips of the cut reviewed; open defects high "
              f"{ev['open']['high']}, medium {ev['open']['medium']}, low {ev['open']['low']}")
        for d in ev["defects"]:
            print(f"  {d['key']}: {d['severity']} {d['kind']} ({d['source']}): {d['detail']}")
        if ev["unreviewed"]:
            print(f"  unreviewed: {', '.join(ev['unreviewed'][:30])}" + (" ..." if len(ev["unreviewed"]) > 30 else ""))
        return
    if args.action == "sheet":
        if not args.out:
            raise Stop("still-review sheet needs --out <empty folder>", f"{PROG} still-review sheet --out <dir> {r}")
        rows, names = _still_review_sheet(rec, t, media, review, args.out, args.all, args.batch)
        print(f"still-review sheet: {len(rows)} item(s) of {t} in {args.out} ({', '.join(names)}, canon.md). "
              f"Review each picture against canon.md and its subject/vo, then {PROG} still-review record "
              f"--results <answers.json> --reviewer <name> {r}")
        return
    if not str(args.reviewer or "").strip():
        raise Stop(f"still-review {args.action} needs --reviewer", "Name who looked (root, an agent's name, owner)")
    bible_p = rec.root / "specs" / "world-bible.json"
    canon = sha256_file(bible_p) if bible_p.is_file() else None
    if args.action == "record":
        if not args.results:
            raise Stop("still-review record needs --results <answers.json>", f"{PROG} still-review record --results F {r}")
        answers = _json(Path(args.results))
        if isinstance(answers, dict):
            answers = answers.get("items") or answers.get("results") or []
        if not isinstance(answers, list) or not answers:
            raise Stop(f"{args.results}: no answers (a JSON list)", "Write one answer per reviewed item")
        shas = {m["sha256"]: m for m in media}
        done, seen, unlearned, learn = [], set(), [], []
        for a in answers:
            m = shas.get(a.get("sha256")) if isinstance(a, dict) else None
            if m is None or m["key"] != a.get("key"):
                what = "a candidate of job" if art is None else "a still or clip of the current"
                raise Stop(f"{args.results}: {(a or {}).get('key')} sha256 {str((a or {}).get('sha256'))[:12]} is not "
                           f"{what} {t}{'' if art is None else ' cut'} (a stale sheet?)",
                           f"{PROG} still-review sheet ... {r}")
            sample = bool(a.get("camera_sha256"))   # a motion-samples row: its views share the source's sha256
            if m["sha256"] in seen and not sample:
                raise Stop(f"{args.results}: two answers name {m['key']} (sha256 {m['sha256'][:12]}); a file has one "
                           "review record, so one answer per file (the answers of a clip's motion samples carry "
                           "their row's camera_sha256 and are merged)", "Merge those answers into one and rerun")
            seen.add(m["sha256"])
            try:
                if sample:
                    row = {"key": m["key"], "kind": m["kind"], "sha256": m["sha256"],
                           "camera_sha256": a["camera_sha256"]}
                    got = motionsample.record(review, row, a.get("verdict"), a.get("defects"), args.reviewer)
                else:
                    got = stillreview.put(review, m["sha256"], m["key"], m["kind"], a.get("verdict"), a.get("defects"),
                                          args.reviewer, canon_sha256=canon)
            except ValueError as e:
                raise Stop(f"{args.results}: {e}", "Fix that answer and rerun") from None
            learn.append((m["key"], [stillreview.check_defect(d) for d in a.get("defects") or []], m["sha256"],
                          got["at"]))
            done.append(m["key"])
        path = stillreview.save(rec.root, review)
        for key, found, sha, at in learn:   # after the review is saved: the ledger never holds an unsaved review
            unlearned += _learn_review(rec, key, found, sha, at, job=getattr(args, "job", None))
        rec.event("quality", "still_review_recorded", {"target": t, "reviewer": args.reviewer, "items": len(done),
                                                       "path": _rel(rec, path), "json_sha256": sha256_file(path)})
        ev = stillreview.evaluate(review, media, cameras)
        print(f"still-review: recorded {len(done)} review(s) by {args.reviewer}; {ev['reviewed']}/{ev['media']} "
              f"reviewed, open high {ev['open']['high']}, medium {ev['open']['medium']}, low {ev['open']['low']}")
        _print_unlearned(unlearned)
        return
    # flag
    m = by_key.get(args.key or "")
    if m is None:
        raise Stop(f"--key {args.key!r} is not a still or clip of the current {t} cut", f"{PROG} still-review status {r}")
    if not args.kind or not args.detail:
        raise Stop("still-review flag needs --kind and --detail", "Say what is wrong and where in the frame")
    defect = {"severity": args.severity, "kind": args.kind, "detail": args.detail, "source": args.source}
    if args.kind in stillreview.RENDER_KINDS and m["kind"] == "still":
        cam = stillreview.cameras_of(art).get(m["key"])
        if cam:   # a fault of the glide's render, not of the still: it clears when the camera changes
            defect["camera_sha256"] = cam
    got = stillreview.flag(review, m["sha256"], m["key"], m["kind"], defect, reviewer=args.reviewer)
    path = stillreview.save(rec.root, review)
    flagged = stillreview.check_defect({"source": "owner", **defect})
    _print_unlearned(_learn_review(rec, m["key"], [d for d in got["defects"] if d == flagged], m["sha256"], got["at"]))
    rec.event("quality", "still_flagged", {"target": t, "key": m["key"], "sha256": m["sha256"],
                                           "severity": args.severity, "kind": args.kind, "source": args.source,
                                           "path": _rel(rec, path)})
    print(f"still-review: flagged {m['key']} ({m['kind']}, {m['sha256'][:12]}) {args.severity} {args.kind}")


def _import_quality(rec, job):
    """After a film narration import (or a redo's): when its whole job is imported and expressive,
    score it (advisory: the import stands) and print the score line."""
    try:
        if job["redo"]:
            src = next((j for j in _jobs(rec) if j["job_id"] == job["redo"]["source_job_id"]), None)
            logical = _source_logical(rec, src) if src else None
        else:
            logical = _source_logical(rec, job)
        if logical is None or not logical["imported"] or logical["retired"] \
                or not str(logical["target"] or "").startswith("film-") or not _gated(rec, logical):
            return
        result = _score_job(rec, logical)
    except (Stop, OSError, KeyError, ValueError, subprocess.CalledProcessError) as e:
        print(f"Quality score not run ({e}); {PROG} score <job_id> --root {rec.root} runs it.")
        return
    print(f"Score (advisory; the import stands; film, bundle-audio and preview need ≥ "
          f"{quality.QUALITY_MIN:g}): {_used(logical)} {_score_line(result)}"
          f" (quality/{logical['job_id']}.json; {PROG} score {logical['job_id']} --root {rec.root} lists the lines)")


def _status_quality(rec):
    for g in _logical(rec):
        if g["kind"] != "narration" or g.get("redo") or g["retired"] or not g["imported"] \
                or not str(g["target"] or "").startswith("film-"):
            continue
        d = _latest_quality(rec, g["job_id"])
        try:
            st = _quality_state(rec, g)
        except (Stop, ValueError, OSError):
            st = None
        if st is None and d is None:
            continue
        head = f"  quality {g['job_id']} {g['target']}: "
        if st is None:  # not gated: neither Parler's expressive layer nor an ElevenLabs job
            print(head + f"{d['score']:.1f}/100 (not gated: no expressive layer, not an ElevenLabs job)")
        elif not st["fresh"]:
            print(head + ("not scored yet" if d is None else f"{d['score']:.1f}/100 is STALE (the takes "
                          "changed since)") + f": {PROG} score {g['job_id']} --root {rec.root}")
        elif st["passed"]:
            print(head + f"{st['score']:.1f}/100 (≥{quality.QUALITY_MIN:g} ok)")
        else:
            n = len(quality.redo_keys(st["result"]))
            print(head + f"{st['score']:.1f}/100 below {quality.QUALITY_MIN:g}: {n} line(s) to redo"
                  + (" (accepted by the owner)" if st["accepted"] else ""))


def _used(job) -> str:
    """How a consumer names the job it used: the id, plus its chunks for a group."""
    return job["job_id"] + (f" (chunks {', '.join(_chunk_ids(job))})" if "of" in job else "")


def _incomplete(rec, kind, target) -> str:
    """' (<group>: k of n chunks imported)' for a live chunk group not fully imported, else ''."""
    found = [g for g in _logical(rec) if g["kind"] == kind and g["target"] == target and "of" in g
             and not g["superseded"] and not g["imported"] and not g["retired"]]
    if not found:
        return ""
    g = found[-1]
    return (f" ({g['job_id']}: {sum(c['imported'] for c in g['chunks'])} of {g['of']} chunks "
            "imported; incomplete)")


def _ff(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *map(str, args)], check=True)


# ---------------------------------------------------------------- next action
def _wan_action(rec, job) -> str:
    """The wan22 batch notebook's own flags and the owner-written authority file (R22)."""
    job_json = job["inputs_zip"].parent / "job.json"
    wall = _json(job_json)["wall_seconds"]
    return (f"Owner runs the Wan 2.2 batch notebook {job['notebook']} in Colab (L4). It has no RUN flag; "
            "set each flag to True in its cell only after the previous step succeeded: RUN_BATCH "
            f"(prepare the bound software); upload {job['inputs_zip']} with Colab Files as "
            "/content/wan22-batch-inputs.zip, then VERIFY_INPUTS; the OWNER (Claude never writes or "
            "edits this file) writes and signs /content/wan22-batch-authority.json for this exact job: "
            '{"schema": "earnalism.wan22-batch-authority.v1", "owner_authorized": true, '
            f'"job_sha256": "{sha256_file(job_json)}", "evidence_ref": "<the owner\'s own approval '
            'record>", "observed_units_per_hour": <the rate Colab shows for this allocation>, '
            '"approved_compute_units": <at most 5 and at least 2 x that rate x '
            f'{wall} / 3600>, "free_runtime_confirmed": false, "allocation_started_at": <unix time this '
            f"allocation started>}}; then BEGIN_ALLOCATION (binds the {wall} s wall, within the Wan "
            "contract's 2700 s, and arms the runtime unassign guard), SETUP_BATCH, GENERATE_BATCH "
            "(RESUME_UNATTEMPTED stays False), EXPORT_AND_DOWNLOAD; then: "
            f"{PROG} import {job['job_id']} --root {rec.root} --from <downloaded export archive.zip> "
            "--archive-sha256 <archive_sha256 from the printed export-receipt.json> --units <CU shown in "
            "Colab>; then LOCAL_IMPORT_VERIFIED and DISCONNECT_RUNTIME. If it ran but cannot be "
            f"imported: {PROG} close {job['job_id']} --root {rec.root} --units <CU shown in Colab> "
            '--reason "<what happened>"')


def _exchange_events(rec, job_id, result) -> list:
    return [e for e in rec.data["events"] if e["stage"] == "job" and e["result"] == result
            and e["detail"].get("job_id") == job_id]


def _on_modal(rec, job_id) -> bool:
    pinned = rec.data.get("ledger")
    if not pinned or Path(pinned).is_absolute():
        return False
    return budget.Ledger((rec.root / pinned).resolve()).is_modal_job(job_id)


def _colab_action(rec, job) -> str:
    if job["kind"] == "reel_clips":
        return _wan_action(rec, job)
    if _on_modal(rec, job["job_id"]) or _open_request(rec, job["job_id"]):  # moved to Modal: Modal dollar caps for the Modal portion
        jid = job["job_id"]
        return (f"Job {jid} runs on Modal (the rest of its CU reservation is released). Once its "
                f"request is done: {PROG} modal-fetch {jid} --root {rec.root}, then {PROG} import "
                f"{jid} --root {rec.root} --from <the fetched folder> (add --units <CU> only for "
                f"Colab work after the move). If it failed or stopped short, request it again to "
                f"resume from the Modal volume: {PROG} modal-request {jid} --root {rec.root} "
                f"--colab-units <CU Colab showed for this job in total> (commit and push the "
                f"request; `modal-run` itself runs only inside the modal-jobs workflow); "
                f"if a run died with a pending row: {PROG} modal-settle {jid} --root {rec.root} --usd <billed>. If it can never be imported: {PROG} close {jid} --root "
                f"{rec.root} --reason \"<what happened>\" (--units only for Colab work after the move)")
    resumed = _exchange_events(rec, job["job_id"], "resume_reserved")
    if resumed:
        last = resumed[-1]["detail"]
        return (f"Resume {last['resume_id']} of {job['job_id']} is reserved ({last['units']:.2f} CU): the owner runs "
                f"{rec.root / last['notebook']} in Colab in the job's same Drive folder (done.json skips the finished "
                f"clips), then {PROG} import {job['job_id']} --root {rec.root} --from <downloaded folder> --units <CU of "
                f"all its sessions>. If it cannot be imported: {PROG} close {job['job_id']} --root {rec.root} --units "
                '<CU of all its sessions> --reason "<what happened>"')
    drive = _json(job["manifest"]).get("drive_dir", colab_jobs.DRIVE_ROOT)
    c = job.get("chunk")
    part = (f" (chunk {c['index']} of {c['of']} of group {c['group']}; each chunk is its own job, "
            "run and imported on its own)" if c else "")
    r = f"--root {rec.root}"
    if job["kind"] == "sfx":   # CPU runtime, manual Drive route (the R2 exchange is for the GPU kinds)
        return (f"Run the sfx notebook in Colab on a CPU runtime (no GPU): copy {job['inputs_zip']} to Drive "
                f"{drive}/, open {job['notebook']}, Runtime > Change runtime type > CPU, set RUN = True in the first "
                f"cell, Run all; download that Drive folder, then: {PROG} import {job['job_id']} --root {rec.root} "
                f"--from <downloaded folder> --units <CU shown in Colab>. If it ran but cannot be imported: {PROG} "
                f"close {job['job_id']} --root {rec.root} --units <CU shown in Colab> --reason \"<what happened>\"")
    staged = _exchange_events(rec, job["job_id"], "exchange_staged")
    if staged:
        ex = job["notebook"].parent / exchange.FILENAME
        return (f"R2 exchange staged (URLs expire {staged[-1]['detail']['expires_at']}): put {ex} and "
                f"{job['notebook']} in Drive {drive}/; the owner opens that notebook in Colab, sets "
                f"RUN = True in the first cell and runs all (inputs download and outputs upload "
                f"themselves). Then: {PROG} exchange-collect {job['job_id']} {r} --units <CU shown in "
                f"Colab>. If it ran but cannot be imported: {PROG} close {job['job_id']} {r} --units "
                '<CU shown in Colab> --reason "<what happened>" (references/colab-exchange.md)')
    if _exchange_events(rec, job["job_id"], "exchange_uploaded"):
        return (f"Sign the two exchange URLs printed by {PROG} exchange-stage {job['job_id']} {r} with "
                f"Maison (Render one-off job: presign_colab_exchange), save both JSON lines to a file "
                f"outside the repo, then: {PROG} exchange-stage {job['job_id']} {r} --signed <that file> "
                "(references/colab-exchange.md)")
    resume = (f" If the notebook's hard stop cut it short (manifest INCOMPLETE): {PROG} job film_clips --root "
              f"{rec.root} --rates <rates.json> --resume {job['job_id']} --from <the partial download> (reserves the "
              "rest before any rerun)." if job["kind"] == "film_clips" else "")
    return (f"Default (R2 exchange, references/colab-exchange.md): {PROG} exchange-stage "
            f"{job['job_id']} {r} --account <cloudflare account id> --bucket <private bucket>. "
            f"Manual fallback: run the {job['kind']} notebook{part} in Colab: copy {job['inputs_zip']} to Drive {drive}/, "
            f"open {job['notebook']}, set RUN = True in the first cell, Run all; download that Drive "
            f"folder, then: {PROG} import {job['job_id']} --root {rec.root} --from <downloaded folder> "
            f"--units <CU shown in Colab>. If it ran but cannot be imported (crash, hard stop, lost "
            f"download): {PROG} close {job['job_id']} --root {rec.root} --units <CU shown in Colab> "
            '--reason "<what happened>"' + resume)


# Scene states (cli.scene_state; eav orchestrate acts on them). Up to the mix: PRE_MIX_STATES, whose texts are
# _scene_next's; after it: film --shots --scene, qc, the owner's review (`review`), accepted.
PRE_MIX_STATES = ("voice", "timing", "paper_edit", "plan_review", "stills_build", "stills_run", "stills_pick",
                  "clips_build", "clips_run", "hosted_import", "sketch_import", "music_build", "music_run", "cue")
POST_MIX_STATES = ("scene_film", "qc", "qc_fix", "scene_ready", "owner_review", "owner_changes", "accepted")


def _pick_holders(rec, jobs, want) -> list:
    """[(job, [keys])]: which of the imported stills `jobs` (build order) holds each key of `want` (the latest job
    wins, as in _scene_picks), in job order. A film-wide job cut into chunks keeps a scene's shots in whichever chunk
    they fell; with no image on disk to say (or none of the keys found) the last job is named for every key."""
    where = {}
    for j in jobs:
        try:
            files = _stills_files(rec, j["job_id"], j["kind"])
        except OSError:
            continue
        for stem in files:
            key = colab_jobs.CANDIDATE_SUFFIX.sub("", stem)
            if key in want:
                where[key] = j
    held = [(j, [k for k in want if where.get(k) is j]) for j in jobs]
    held = [(j, keys) for j, keys in held if keys]
    return held or [(jobs[-1], list(want))]


def stills_pick_jobs(rec, root, i, sid) -> list:
    """[(job, [keys])] of the imported stills jobs that hold the still shots of scene `sid` its owner has yet to pick
    (what scene_state names at stills_pick); [] when the scene is not at a pick."""
    t = _film_target(i)
    try:
        sp = shotplan.require_approved(Path(root) / "film" / t, sid)
    except shotplan.NotApproved:
        return []
    picks = _scene_picks(rec, t, sid)
    want = [f"{sid}-{s['n']}" for s in _still_shots(sp) if f"{sid}-{s['n']}" not in picks]
    jobs = [j for j in _jobs(rec) if j["kind"] == "stills" and j["target"] == t and sid in _job_scenes(j)
            and j["imported"] and not _ended(j) and not j["adopted"]]
    return _pick_holders(rec, jobs, want) if want and jobs else []


def _scene_next(rec, root, i, sid) -> str:
    """The cinematic flow's next step for one scene (C3), or "" when its mix is made: v4 passages (voicecheck runs
    in import-take) -> scene-timing -> plan-shots and approval -> stills job, pick -> film_clips (Wan shots plus
    the glide stills' depth maps) -> the scene's own music job -> cue."""
    state, text = scene_state(rec, root, i, sid)
    return text if state in PRE_MIX_STATES else ""


def _job_scenes(job) -> list:
    """The scenes a job is bound to: a film-wide job's "scenes", or its one "scene" (a per-scene job), or []."""
    if job.get("scenes"):
        return list(job["scenes"])
    return [job["scene"]] if job.get("scene") else []


def _pending_scene_jobs(rec, t, sid, kind) -> list:
    """Built jobs of one scene and kind that are neither imported nor ended (they wait on compute); a film-wide job
    is the job of every scene it binds."""
    return [j for j in _jobs(rec) if j["kind"] == kind and j["target"] == t and sid in _job_scenes(j)
            and not j["imported"] and not _ended(j) and not j["adopted"]]


def scene_state(rec, root, i, sid) -> tuple:
    """(state, text) of one scene of film i: the state names of PRE_MIX_STATES and POST_MIX_STATES. Up to the mix
    the text is _scene_next's (a built job that is not imported yet makes the state <kind>_run, its text unchanged);
    after it, the scene film, its qc and the owner's recorded review (`review`, bound to the film's sha256)."""
    root = Path(root)
    r, t = f"--root {root}", _film_target(i)
    film_dir = root / "film" / t
    voice = film_dir / "voice" / f"{sid}.wav"
    pv = _approved_voice(rec, root, t)
    if pv is not None:
        cmd = f"{PROG} scene-voice {pv['job_id']} {r} --film {i}"
        why = ("" if pv["ok"] else
               f"; the owner's approval names other takes than the current ones (now {pv['current'][:12]}, approved "
               f"{(pv['approved'] or 'none')[:12]}): the owner approves the current takes first")
        if not voice.is_file():
            return "voice", (f"{cmd} (owner-approved narration, takes {pv['current'][:12]}){why}")
    man_path = _scene_voice_manifest_path(film_dir, sid)
    if voice.is_file() and man_path.is_file():
        try:
            man = _json(man_path)
        except (OSError, ValueError):
            man = {}
        current = pv is not None and pv["ok"] and man.get("job_id") == pv["job_id"] and \
            man.get("takes_set_sha256") == pv["current"] and man.get("wav_sha256") == sha256_file(voice)
        if not current:
            return "voice", (f"Rebuild scene {sid}'s voice: its scene-voice manifest names other takes or another wav "
                             "than the current ones; "
                             + (f"{cmd} (owner-approved narration, takes {pv['current'][:12]}){why}"
                                if pv is not None else f"{PROG} scene-voice <the film's current narration job> {r} "
                                f"--film {i} once the owner approves its takes"))
    if not voice.is_file():
        if not (root / VOICE_SETTINGS).is_file():
            return "voice", (f"Eleven v4 narration (references/earnalism-voice.md): write {root / VOICE_SETTINGS} "
                    '{"model_id": "<the owner-chosen Eleven v4 model id>"}; then split-passages, tag, one take per '
                    f"passage and import-take {t} (each passage voicechecked)")
        return "voice", (f"Scene {sid} voice (Eleven v4 passages, references/earnalism-voice.md): {PROG} split-passages {t} {r} "
                f"--out <dir>; tag each passage; generate one take per passage; then {PROG} import-take {t} {r} "
                f"--scene {sid} --scripts <dir> --audio <dir> --engine elevenlabs --model <model_id of "
                f"{VOICE_SETTINGS}> --voice-id <id> --voice-name \"<name>\" --credits <credits used> (each passage is "
                "retimed and voicechecked; only failed passages are regenerated, at most "
                f"{MAX_PASSAGE_ATTEMPTS} takes each)")
    paths = shotplan.paths(film_dir, sid)
    if not paths["input"].is_file() and not _timing_path(film_dir, sid).is_file():
        return "timing", f"{PROG} scene-timing {r} --film {i} --scene {sid} (the measured clause timing for the paper edit)"
    try:
        sp = shotplan.require_approved(film_dir, sid)
    except shotplan.NotApproved:
        if not paths["input"].is_file():
            return "paper_edit", (f"Write the paper edit of scene {sid} into {paths['input']} (Claude with an independent reviewer; "
                    f"{PROG} --help, plan-shots; references/film-recipe.md), then {PROG} plan-shots {r} --film {i} "
                    f"--scene {sid}")
        return "plan_review", (f"{PROG} plan-shots {r} --film {i} --scene {sid}; once rules R1-R3 pass: the same with --approve "
                "--by <name> --reviewer <independent reviewer>")
    picks = _scene_picks(rec, t, sid)
    stills = [s for s in _still_shots(sp) if f"{sid}-{s['n']}" not in picks]
    if stills:
        jobs = [j for j in _jobs(rec) if j["kind"] == "stills" and j["target"] == t and sid in _job_scenes(j)
                and j["imported"] and not _ended(j) and not j["adopted"]]
        state = "stills_run" if _pending_scene_jobs(rec, t, sid, "stills") else "stills_pick" if jobs \
            else "stills_build"
        if jobs:   # one job usually; a chunked film-wide job: each chunk that holds some of the scene's shots
            held = _pick_holders(rec, jobs, [f"{sid}-{s['n']}" for s in stills])
            return state, (f"Review the candidates of {' and '.join(j['job_id'] for j, _ in held)} (contact sheets; "
                    f"the gate's verdicts), then " + "; then ".join(
                        f"{PROG} pick {r} --job {j['job_id']} --choices <{{\"{sid}-<n>\": N}} json> for "
                        + ", ".join(keys) for j, keys in held))
        try:
            n_cand = stills_candidates(root)
            flag = f" --candidates {n_cand}" if stills_candidates_set(root) else ""
        except ValueError as e:   # named, never a quiet 3 (fix round 3, minor 4)
            n_cand, flag = f"<fix orchestrate.json first: {e}>", ""
        return state, (f"Write stills.json for scene {sid} (\"scene\": \"{sid}\"; one item per glide/static shot, key "
                f"{sid}-<n>, \"candidates\": {n_cand}; references/film-recipe.md) for "
                + ", ".join(f"{sid}-{s['n']}" for s in stills) + f", then {PROG} job stills {r} --film {i} "
                f"--rates <rates.json> --spec stills.json{flag} (media the owner already picked: {PROG} adopt {r} "
                "--spec adopt.json instead, 0 CU)")
    maps = _depth_maps(rec, t)
    no_depth = [s for s in _depth_shots(sp) if (f"{sid}-{s['n']}.png", picks[f"{sid}-{s['n']}"]["sha256"]) not in maps]
    items = _film_clip_items(rec, t)
    no_clip = [s for s in sp["shots"] if s["motion"] == "wan"
               and not any(c["item"].get("shot") == s["n"] and k.startswith(sid + "-") for k, c in items.items())]
    if no_depth or no_clip:
        wan_n = ", ".join(str(s["n"]) for s in no_clip)
        depth_keys = ", ".join(f"{sid}-{s['n']}" for s in no_depth)
        what = ([f"Wan shot(s) {wan_n} (each take chained to cover its shot)"] if no_clip else []) + (
            [f"the depth maps of glide still(s) {depth_keys}"] if no_depth else [])
        state = "clips_run" if _pending_scene_jobs(rec, t, sid, "film_clips") else "clips_build"
        return state, (f"Write clips.json for scene {sid} (\"scene\": \"{sid}\", art_dir, items {{key {sid}-<n>..., shot, "
                "image, width, height, seed, prompt, continue_from}}; references/film-recipe.md) for "
                + " and ".join(what) + f", then {PROG} job film_clips {r} --film {i} --rates <rates.json> --spec "
                "clips.json (depth stills are filled in from the picks; split per 70-minute session; takes and depth "
                f"maps that already exist: {PROG} adopt {r} --spec adopt.json, 0 CU)")
    no_hosted = [s for s in sp["shots"] if s["motion"] == "hosted"
                 and not any(c["item"].get("shot") == s["n"] and k.startswith(sid + "-") for k, c in items.items())]
    if no_hosted:   # owner-approved hosted route (references/hosted-clips.md): root makes the clips; eav only imports them
        return "hosted_import", (f"Make the hosted clip(s) of shot(s) {', '.join(str(s['n']) for s in no_hosted)} of scene "
                f"{sid} on vidIQ from the picked stills (the model and size each shot's hosted_res allows), write hosted.json "
                f"(schema {hosted.SPEC_SCHEMA}; references/hosted-clips.md), then {PROG} import-hosted {r} --spec hosted.json "
                "(refused until the owner has recorded the model's terms; 0 CU)")
    no_sketch = [s for s in sp["shots"] if s["motion"] == "sketch"
                 and not any(c["item"].get("shot") == s["n"] and k.startswith(sid + "-") for k, c in items.items())]
    if no_sketch:   # owner decision 7 Dec 2026: drawn locally from a rights-clear photograph; eav only imports them
        return "sketch_import", (f"Draw the sketch clip(s) of shot(s) {', '.join(str(s['n']) for s in no_sketch)} of scene "
                f"{sid} with scripts/sketch_reveal.py --photo from a CC0 or public-domain photograph (1280x720, as long as "
                f"the shot, the label the plan names), write sketch.json (schema {sketch.SPEC_SCHEMA}; "
                f"references/film-recipe.md \"Sketch shots\"), then {PROG} import-sketch {r} --spec sketch.json (0 CU)")
    if not (film_dir / "audio" / f"{sid}.mix.wav").is_file():
        music = [j for j in _jobs(rec) if j["kind"] == "music" and j["target"] == t and sid in _job_scenes(j)
                 and j["imported"] and not _ended(j)]
        if not music:
            arc = _arc_if_confirmed(rec, root)
            scored = (f"The owner confirmed a score arc (route {arc['route']}): {PROG} score-arc {r} --film {i} "
                      f"--write-specs writes scene {sid}'s music, cue and fx specs where absent; then " if _arc_scene_open(arc, sid)
                      else "")
            return "music_run" if _pending_scene_jobs(rec, t, sid, "music") else "music_build", (scored + f"Write music.json for scene {sid} (\"scene\": \"{sid}\", stems with \"role\" drone, solo or phrase, "
                    f"three seeds each; references/film-recipe.md), then {PROG} job music {r} --film {i} --rates "
                    f"<rates.json> --spec music.json (stems already made for this scene: {PROG} adopt {r} --spec "
                    "adopt.json, 0 CU)")
        m = music[-1]["job_id"]
        return "cue", (f"{PROG} cue {r} --film {i} --scene {sid} --stems {m} --pick --tonic <note>, then {PROG} cue {r} "
                f"--film {i} --scene {sid} --stems {m} --fx <fx.json, every sound with its licence record>")
    return _scene_after_mix(rec, root, i, sid)


def _film_next(rec, root, i, scenes) -> str:
    """The cinematic flow of film i (C3): every scene through its mix, then `film --shots`; or "" when the film is
    assembled shot by shot."""
    t = _film_target(i)
    if [a for a in _artifacts(rec, "film", target=t) if a["meta"].get("mode") == "shots"]:
        return ""   # assembled shot by shot: qc and review follow
    for sc in scenes:
        step = _scene_next(rec, root, i, sc["scene_id"])
        if step:
            return step
    return (f"{PROG} film --root {root} --film {i} --shots --logo <approved logo lockup> --end-card <approved END> "
            "--title <title> --author <author> [--burn], then "
            f"{PROG} qc --root {root}")


def _scene_film(rec, t, sid):
    """The latest film of one scene (`film --shots --scene`), or None."""
    found = [a for a in _artifacts(rec, "scene_film", target=t) if a["meta"].get("scene") == sid]
    return found[-1] if found else None


def _scene_reviews(rec, t, sid) -> list:
    """The owner's recorded verdicts on the films of one scene (`review`), oldest first."""
    return [e["detail"] for e in rec.data["events"] if e["stage"] == "review" and e["result"] == "scene_reviewed"
            and e["detail"].get("target") == t and e["detail"].get("scene") == sid]


def _scene_after_mix(rec, root, i, sid) -> tuple:
    """(state, text) once the scene's mix is made: the scene film (made again after a re-mix), its qc, the owner's
    review of that exact film (its sha256; `review`) and the change loop (cue feedback -> re-mix -> re-film)."""
    t, r = _film_target(i), f"--root {root}"
    film_cmd = (f"{PROG} film {r} --film {i} --scene {sid} --shots --logo <approved logo lockup> --end-card "
                "<approved END> --title <title> --author <author> [--burn], then "
                f"{PROG} qc {r}")
    art = _scene_film(rec, t, sid)
    if art is None:
        return "scene_film", film_cmd
    mix_wav = Path(root) / "film" / t / "audio" / f"{sid}.mix.wav"
    mix_sha = sha256_file(mix_wav) if mix_wav.is_file() else None
    mine = [v for v in _scene_reviews(rec, t, sid) if v.get("film_sha256") == art["sha256"]]
    verdict = mine[-1] if mine else None
    cut_mix = art["meta"].get("mix_sha256") or (verdict or {}).get("mix_sha256")
    if mix_sha and cut_mix and cut_mix != mix_sha:
        return "scene_film", film_cmd   # the mix changed after this cut (a re-mix): the scene is filmed again
    events = rec.data["events"]
    made = max((k for k, e in enumerate(events) if e["stage"] == "film" and e["result"] == "scene_assembled"
                and e["detail"].get("scene") == sid and e["detail"].get("target") == t), default=-1)
    qcs = [(k, e) for k, e in enumerate(events) if e["stage"] == "qc" and k > made]
    if not qcs:
        return "qc", f"{PROG} qc {r}"
    failing = [f for f in qcs[-1][1]["detail"].get("failed") or [] if f.startswith(f"{t}/{sid}:")]
    if failing:
        return "qc_fix", (f"Fix only the failing items of scene {sid} ({', '.join(failing)}; qc/report.json), "
                          f"re-assemble it ({PROG} film {r} --film {i} --scene {sid} --shots ...), then {PROG} qc {r}")
    if episodes.plan_path(Path(root) / "film" / t).is_file():   # one owner approval per title (episodic films, D4)
        whole, cues = _shots_film_art(rec, t), _artifacts(rec, "film_episodes", target=t)
        held = episodes.approval_in_force(rec, t)
        if whole and cues and episodes.approval_fresh(rec, t, whole["sha256"], cues[-1]["sha256"]):
            return "accepted", (f"Scene {sid} is part of {t}, which the owner approved ({held.get('by')}): the film, its "
                                f"episodes and their scores. The whole film: {PROG} status {r} (without --scene)")
        return "scene_ready", (f"Scene {sid} is cut and passed qc ({art['path']}); nobody waits on it. The owner approves "
                               f"the whole title once, after the whole-film cut, qc, film-score and episodes --score: "
                               f"{PROG} episodes {r} --film {i} --approve --by <owner> --quote \"<words>\"")
    if verdict is None:
        return "owner_review", (
            f"Owner reviews scene {sid} ({art['path']}: picture, motion, sound; listening stays unassessed until "
            f"then). The whole film: {PROG} status {r} (without --scene). On the owner's stated verdict only: "
            f"{PROG} review {r} --film {i} --scene {sid} --verdict accept|changes --by <owner> --notes \"<notes>\"")
    if verdict["verdict"] == "accept":
        return "accepted", (f"Scene {sid} accepted by {verdict['by']} ({art['path']}). The whole film: "
                            f"{PROG} status {r} (without --scene)")
    remix = [e for e in events if e["stage"] == "cue" and e["result"] == "feedback_recorded"
             and e["detail"].get("scene") == sid and e["detail"].get("candidate_sha256") == mix_sha]
    if remix:
        mj = mix_wav.with_suffix(".json")
        stems = (_json(mj).get("stems_job") if mj.is_file() else None) or "<music job>"
        return "cue", (f"{PROG} cue {r} --film {i} --scene {sid} --stems {stems} (the re-mix applies the owner's "
                       "recorded feedback), then the scene is filmed again")
    return "owner_changes", (
        f"Owner asked for changes to scene {sid} ({art['path']}): {verdict['notes']}. Record the sound notes on the "
        f"mix ({PROG} cue {r} --film {i} --scene {sid} --feedback <feedback.json>) and fix the shots the notes name; "
        f"the re-mix and the re-film follow, then {PROG} qc {r}")


def _scene_route(rec, root, sid) -> str:
    """G6: the next step of one scene, for an operator working on that scene alone (a reference scene): its
    cinematic flow, then `film --shots --scene`, qc and the owner's review. The whole film is untouched by it."""
    plan = _plan(rec)
    for i, f in enumerate(plan["plan"]["films"], 1):
        if any(sc["scene_id"] == sid for sc in f["scenes"]):
            break
    else:
        return f"Scene {sid} is not in the plan; {PROG} status --root {root} (the whole film)"
    return scene_state(rec, root, i, sid)[1]


def _approved_voice(rec, root, t):
    """The owner-approved narration of film t (any engine the quality gate holds), read cheaply for status (scene-voice does the full gate on the
    actual takes): {"job_id", "current" (the digest of the takes as recorded at import, redone units included),
    "ok" (the owner approved exactly these takes: _owner_approval), "approved" (what the approval names, or None)}
    when an approval of the film's current narration is on record (_owner_approval "exists"); else None."""
    job = _latest_job(rec, "narration", t)
    if job is None:
        return None
    rows, _ = _job_units(rec, job)
    current = _takes_digest(_takes_sha256(rec, job, list(rows)))
    ap = _owner_approval(root, job["job_id"], current)
    if not ap["exists"]:
        return None
    return {"job_id": job["job_id"], "current": current, "ok": ap["ok"], "approved": ap["approved"],
            "engine": _engine(job)}


_parler_voice = _approved_voice   # the name before the narration became engine-neutral (ElevenLabs plan Task 3)


def _scene_voice_argv(rec, root, i, t):
    """orchestrate's local scene-voice step of film i: its argv when the owner approved exactly the current takes,
    else None (the owner approves first; without an approved narration the voice is the operator's)."""
    pv = _approved_voice(rec, root, t)
    if pv is None or not pv["ok"]:
        return None
    return ["scene-voice", pv["job_id"], "--root", str(root), "--film", str(i)]


def _cinematic(rec, root, t) -> bool:
    """Film t follows the cinematic flow (this branch: Eleven v4 passages, scene timing, shot plans, film --shots)
    once the title has chosen it: a voice.json, a shot plan or scene voice of the film, an imported take or a shots
    film, or no imported narration yet (narration made stale by a rebase still counts as imported). A film whose imported, approved-or-Parler narration is current and has none of these follows
    main's flow (quality score, stills, film, film score)."""
    film_dir = Path(root) / "film" / t
    if not _latest_job(rec, "narration", t) and not _stale_narration(rec, t):
        return True   # nothing narrated yet: the cinematic flow is the default (a rebase that made the imported
        # narration stale keeps the title on the flow it chose, below)
    return (_approved_voice(rec, root, t) is not None   # owner decision C: films from the approved narration
            or (Path(root) / VOICE_SETTINGS).is_file() or (film_dir / "shots").is_dir()
            or (film_dir / "voice").is_dir()
            or any(a["kind"] == TAKE_JOB for a in rec.data["artifacts"])
            or any(a["meta"].get("mode") == "shots" for a in _artifacts(rec, "film", target=t)))


def next_action(root, scene=None, prefer=None) -> str:
    """The one next step. `prefer` is the job a build (or supersede/close) of this run names (lesson 13, 14 Dec 2026): a
    "Next:" printed after a build names that job, never the record's oldest open job."""
    root = Path(root)
    if not (root / "record.json").is_file():
        return f"{PROG} init <source.json> --root {root} --slug <maison-edition-slug>"
    rec = Record.load(root)
    if (rec.data.get("source") or {}).get("kind") == "original_script":   # init-original: no book text, no plan
        return (f"{PROG} job music --root {root} --film 1 --rates <rates.json> --spec <stems.json> (a spec with no "
                "\"scene\"), or run the built job; its outputs and manifest are the sound row's generation record "
                "(references/release-compliance.md)")
    if not (root / "plan.json").is_file():
        return f"{PROG} plan --root {root}"
    jobs = _jobs(rec)
    unfinished = [j for j in jobs if j["unfinished"]]
    if unfinished:
        j = unfinished[0]
        return (f"Finish the interrupted supersede/close of {j['job_id']}: rerun the same "
                f"{PROG} supersede|close {j['job_id']} --root {root} command"
                + (" (supersede of a chunk: with --group)" if j["chunk"] else ""))
    for g in _logical(rec):  # a closed chunk is rebuilt on its own; the rest of the group is kept
        # superseded or retired: the group was given up (or replaced) and is never rebuilt
        if "of" in g and g["closed"] and not g["superseded"] and not g["retired"]:
            i, c = next((i, c) for i, c in sorted(g["missing"].items()) if c["closed"])
            if g["kind"] == "stills":  # per-key rule: newer stills jobs may already hold its keys
                have = set(_stills_by_key(rec, g["target"])) | _live_stills_keys(rec, g["target"])
                if all(k in have for m in g["missing"].values() for k in _item_keys(m, rec)):
                    continue
            return (f"Chunk {i} of {g['of']} of group {g['job_id']} ({c['job_id']}) ran but was closed; "
                    f"rebuild only that chunk's items: {PROG} job {g['kind']} --root {root} --rates "
                    f"<rates.json> --replace-chunk {c['job_id']} (the group's other chunks are kept). "
                    + ("Or build a new stills job (job stills --spec) holding those keys with new "
                       "prompts: the film uses, per key, the most recently imported still. "
                       if g["kind"] == "stills" else "")
                    + f"To give the whole group up instead: {PROG} supersede {c['job_id']} --root {root} "
                    "--group --reason \"<why>\"")
    if prefer:
        open_ = [j for j in jobs if not j["imported"] and not _ended(j)]
        mine = next((j for j in open_ if j["job_id"] == prefer), None)
        if mine is not None:
            others = [j["job_id"] for j in open_ if j["job_id"] != prefer]
            return _colab_action(rec, mine) + (f" (other open jobs: {', '.join(others)}; {PROG} status --root {root})"
                                               if others else "")
    pending = [j for j in jobs if not j["imported"] and not _ended(j) and (scene is None or scene in _job_scenes(j))]
    if pending:
        return _colab_action(rec, pending[0])
    if scene:
        return _scene_route(rec, root, scene)
    r = f"--root {root}"
    plan = _plan(rec)
    for i, f in enumerate(plan["plan"]["films"], 1):
        t = _film_target(i)
        if _cinematic(rec, root, t):   # the cinematic flow (ElevenLabs v4 passages, shot plans)
            step = _film_next(rec, root, i, f["scenes"])
            if step:
                return step
            continue
        narr = _latest_job(rec, "narration", t)
        if not narr:
            return (f"{PROG} job narration {r} --film {i} --rates <rates.json with measured "
                    f"s_per_step, units_per_hour, steps, decode_s, export_s>")
        q = _quality_next(rec, narr, r)  # expressive titles: score -> redo -> score (gate >= 80)
        if q:
            return q
        have, missing = _stills_view(rec, t)
        if _tampered(have):
            return _tampered(have)
        if have and missing:
            return (f"{t} has no imported still for key(s) {', '.join(missing)}: write prompts for "
                    f"exactly those keys (references/film-recipe.md) into a stills spec, then: {PROG} "
                    f"job stills {r} --film {i} --rates <rates.json> --spec <that spec> (the film uses, "
                    "per key, the most recently imported still)")
        if not have:
            return (f"Write the world bible and one FLUX prompt per keyframe (keys <scene_id>-<k>, "
                    f"references/film-recipe.md) into stills.json, then: {PROG} job stills {r} "
                    f"--film {i} --rates <rates.json> --spec stills.json")
        film_cmd = (f"{PROG} film {r} --film {i} --logo <approved logo lockup> --end-card <approved END> "
                    f"--score <score bed from earnalism-audiobook-score> --score-route vcsl")
        q = _quality_next(rec, narr, r, film_cmd)
        if q:
            return q
        if not _current_films(rec, t):
            return film_cmd + " (or --cues-job <imported ACE-Step music job_id>)"
        q = _film_score_next(rec, t, r, low_only=True)  # a scored film below 80: its fixes first
        if q:
            return q
    n = 1
    while True:
        script = _reel_script(rec, n)
        if script is None:
            if n == 1:
                return (f"Write reel 1 (hook, lines, loop_close; references/reel-recipe.md) into "
                        f"reel-1.json, then: {PROG} reel 1 {r} --script reel-1.json")
            break
        t = f"reel-{n}"
        folder = root / "reels" / t
        narr = _reel_narration(rec, n)
        if narr is None:
            return (f"Owner approves the reel {n} script ({folder / 'script.json'}); then one tagged "
                    f"Eleven v3 take of the whole reel and {PROG} import-take {t} {r} --scripts <dir "
                    f"with {t}.txt> --audio <dir with {t}.mp3> --engine elevenlabs --model eleven_v3 "
                    f"--voice-id <id> --voice-name \"<name>\" --credits <credits used> (Parler route: "
                    f"{PROG} job narration {r} --reel {n} --rates <rates.json>)")
        if narr["job_id"] in _misfits(rec):
            return (f"The measured reel {n} narration does not fit {script['length']} s +- "
                    f"{reel.FIT_TOLERANCE_S:g} s: rewrite the script's words (references/reel-recipe.md), "
                    f"then: {PROG} reel {n} {r} --script <new script.json>, and build new reel narration")
        shots, planned = _planned_shots(rec, n)
        if shots is None:
            return f"{PROG} reel {n} {r} --plan-shots"
        if _still_clips(rec, n, planned) and all(sh["id"] in _covered(rec, n, planned) for sh in shots):
            if not _artifacts(rec, "reel", target=t):
                return f"{PROG} reel {n} {r} --score <reel score bed> --score-route vcsl|ace-step:<job_id>"
            n += 1
            continue
        have, missing = _stills_view(rec, t, after=planned)
        if _tampered(have):
            return _tampered(have)
        missing += [sh["id"] for sh in shots if sh["id"] not in have and sh["id"] not in missing]
        if not have:
            return (f"Write one keyframe prompt per shot of {folder / 'shots.json'} into stills.json "
                    f"(key = the shot id, e.g. shot-01; references/reel-recipe.md), then: {PROG} job "
                    f"stills {r} --reel {n} --rates <rates.json> --spec stills.json")
        if missing:
            return (f"{t} has no imported still for shot key(s) {', '.join(missing)}: write prompts "
                    f"for exactly those keys into a stills spec, then: {PROG} job stills {r} --reel {n} "
                    "--rates <rates.json> --spec <that spec> (per key, the most recently imported "
                    "still is used)")
        covered = _covered(rec, n, planned)
        todo = [sh["id"] for sh in shots if sh["id"] not in covered]
        if todo:
            batch = todo[:colab_jobs.MAX_CLIPS_PER_BATCH]
            dirs = list(dict.fromkeys(str(v["path"].parent) for v in have.values()))
            names = [v["path"].name for v in have.values()]
            clash = (any(sum((Path(d) / nm).is_file() for d in dirs) > 1 for nm in names)
                     or any("retouch" in v for v in have.values()))
            # a retouched file is <key>-<n>.png: the map names it by the key's own image name
            art = ({f"{k}{v['import_path'].suffix}" if "retouch" in v else v["path"].name:
                    str(v["path"]) for k, v in have.items()} if clash else
                   dirs if len(dirs) > 1 else dirs[0])
            return (f"Write clips.json per references/reel-recipe.md (Clips spec): art_dir = "
                    + (json.dumps(art, ensure_ascii=False) + (
                        " (image name -> the still the per-key rule uses: a newer stills job or a "
                        "retouch replaced some keys)" if clash else " (the stills' folders; each shot's image "
                        "is taken from the one that holds it)")
                       if not isinstance(art, str) else art) + ", "
                    f"prior_attempt_evidence = the retained Wan "
                    f"l4-balanced-v2 provenance (prior run ids, observed s/step, completed clips), "
                    f"shots = one {{id, image, seed, prompt}} for each of the next shots "
                    f"{', '.join(batch)} ({len(todo)} of {len(shots)} still need clips; at most "
                    f"{colab_jobs.MAX_CLIPS_PER_BATCH} per batch, one Wan job each), then: {PROG} job "
                    f"reel_clips {r} --reel {n} --rates <rates.json> --spec clips.json")
        if not _artifacts(rec, "reel", target=t):
            return f"{PROG} reel {n} {r} --score <reel score bed> --score-route vcsl|ace-step:<job_id>"
        n += 1
    last_media = max((i for i, e in enumerate(rec.data["events"])
                      if e["stage"] in ("film", "reel") and e["result"] == "assembled"), default=-1)
    qcs = [(i, e) for i, e in enumerate(rec.data["events"]) if e["stage"] == "qc"]
    for i in range(1, len(plan["plan"]["films"]) + 1):  # qc and social refuse an unscored film
        q = _film_score_next(rec, _film_target(i), r)
        if q:
            return q
    if not qcs or qcs[-1][0] < last_media:
        return f"{PROG} qc {r}"
    if qcs[-1][1]["result"] != "pass":
        return ("Fix only the failing items in qc/report.json (regenerate failing shots/stills or "
                f"re-mix), re-assemble, then: {PROG} qc {r}")
    if not _artifacts(rec, "evidence_draft"):
        return ("Owner reviews the first package (opening, every join, climax, full ending); that review "
                f"is the listening assessment. Then for Maison audio: {PROG} bundle-audio {r} --out "
                f"{root / 'maison' / 'bundle'} --frame-dir <title.wav, author.wav, closing.wav> "
                "--score-dir <one score bed per chapter> --score-route "
                f"vcsl|ace-step:<music job_id>. {STAGING_NOTE} For Maison video (full films, private R2): {PROG} bundle-film. "
                "Social posting only to destinations the owner names (references/publishing.md).")
    return (f"Owner completes (territories, term_per_territory for every territory, text_source_licence, "
            f"cover_provenance) and approves {root / 'maison' / EVIDENCE_DRAFT}, saves it under docs/evidence/, "
            "then on the server: python manage.py attach_audiovisual_audio stage <slug> --publisher "
            f"<public_id> --bundle <bundle dir> --evidence docs/evidence/<file>.json (references/publishing.md). {STAGING_NOTE}")


# ---------------------------------------------------------------- commands
def _clearance_problems(src: dict, base=None) -> list[str]:
    """Why an export's owner-verified `clearance` block does not hold (empty: it does). The block is
    re-verified against the evidence file, the policy and the exact input as they are now. `base`: the export or
    title root its repo-relative paths resolve against (sourcerights.resolve_stored)."""
    from . import sourcerights   # lazily: sources.py imports cli
    c = src.get("clearance")
    if not isinstance(c, dict):
        return ["clearance is not an object"]
    try:
        reasons = list(sourcerights.verify_clearance(c, policy_path=sourcerights.POLICY, base=base))
    except ValueError as e:
        return [str(e)]
    try:
        want = sourcerights.active_regions(sourcerights.POLICY)[0]
    except ValueError:
        want = None
    if want is not None and c.get("regions") != want:
        reasons.append(f"clearance regions {c.get('regions')} do not cover every active region {want}")
    if (c.get("basis") == "public_domain") is not (src.get("public_domain_evidence") is True):
        reasons.append(f"public_domain_evidence {src.get('public_domain_evidence')!r} does not match "
                       f"clearance basis {c.get('basis')!r}")
    ad = src.get("adapter")
    if not isinstance(ad, dict) or ad.get("input_sha256") != c.get("input_sha256"):
        reasons.append("adapter.input_sha256 is not the input the clearance binds")
    return reasons


def _adapter_text_problem(src: dict, base=None) -> None:
    """A clearance binds the INPUT's sha, not the export's text: re-run the adapter on the cleared input (same language
    and slug) and require the export's units, content_sha256 and revision_id to be exactly what it emits. An export
    that carries a cleared block over other text is refused (Stop)."""
    from . import series, sourcerights, sources   # lazily: sources.py imports cli
    ad, kind = src["adapter"], (src["adapter"].get("id"))
    prefix = {"text": "x-text-", "series": "x-series-"}.get(kind)
    eid = src.get("edition_id")
    if prefix is None or not eid.startswith(prefix):
        raise Stop(f"no cleared source: adapter {kind!r} and edition_id {eid!r} do not name a known adapter export",
                   "Rebuild the export with `make` from the cleared input")
    build = sources.build_text if kind == "text" else series.build_series
    try:
        rebuilt = build(str(sourcerights.resolve_stored(ad["input_path"], base)) if ad.get("input_path") else "",
                        slug=eid[len(prefix):], language=src["language"], rights_path=None)["doc"]
    except (OSError, ValueError, TypeError) as e:
        raise Stop(f"no cleared source: the cleared input {ad.get('input_path')!r} cannot be re-read to check the "
                   f"text ({e})", "Restore the cleared input where the adapter block names it, then re-run make")
    if (rebuilt["units"], rebuilt["content_sha256"], rebuilt["revision_id"]) != (
            src["units"], src["content_sha256"], src["revision_id"]):
        raise Stop("no cleared source: text differs from the cleared input (the clearance covers the input the adapter "
                   "read, not this text)", "Rebuild the export with `make` from the cleared input")


def _validate_export(src_path: Path) -> dict:
    """The checks init makes on a Maison export (rebase-source makes the same ones)."""
    try:
        src = _json(src_path)
    except (OSError, ValueError) as e:
        raise Stop(f"no cleared source: cannot read {src_path}: {e}",
                   "Export it on the server: python manage.py export_audiovisual_source <slug> --out <path>")
    units = src.get("units") or []
    if src.get("language") not in languages.codes() or not units or not SHA.fullmatch(
            str(src.get("content_sha256", ""))) or not src.get("revision_id") or any(
            not (p.get("text") or "").strip() for u in units for p in u.get("paragraphs") or [{}]):
        raise Stop("no cleared source: the export lacks language en/bn, units, paragraph text, "
                   "revision_id or content_sha256",
                   "Import and clear the edition with `earnalism-book-production`, then re-export it")
    if not isinstance(src.get("edition_id"), str) or not src["edition_id"].strip():
        raise Stop("no cleared source: the export has no edition_id (the allowance is keyed by it)",
                   "Re-export it on the server: python manage.py export_audiovisual_source <slug> --out <path>")
    if src.get("derived_from") is not None:   # a lang-root child: its text is the parent's translations[lang]
        from . import langtext
        bad = langtext.derived_problems(src, src_path)
        if bad:
            raise Stop("no cleared source: " + "; ".join(bad), f"Rebuild it with {PROG} lang-root, never by hand")
    if "clearance" in src:
        reasons = _clearance_problems(src, src_path)
        if reasons:
            raise Stop("no cleared source: " + "; ".join(reasons),
                       "The owner writes the rights evidence (references/sources.md), then re-run make")
        if isinstance(src.get("adapter"), dict) and src.get("derived_from") is None:
            _adapter_text_problem(src, src_path)
    elif src.get("public_domain_evidence") is not True:
        raise Stop("the revision carries no passing public-domain publication clearance; "
                   "non-public-domain titles are out of scope for this skill",
                   "Hold the title. Clear the Reader edition first (`earnalism-book-production`)")
    return src


PIPELINE_DEFAULT = "reference-v1"   # init's default; "legacy" writes no key (the pre-2026-12-14 behaviour)
PIPELINES = ("reference-v1", "legacy")


def cmd_init(args):
    src_path = Path(args.source)
    src = _validate_export(src_path)
    units = src["units"]
    slug = args.slug or src_path.stem
    if not SLUG.fullmatch(slug):
        raise Stop(f"slug {slug!r} is not a Maison edition slug", "Pass --slug <maison-edition-slug>")
    root = Path(args.root)
    if (root / "record.json").exists():
        raise Stop(f"{root} already holds a production record", f"{PROG} status --root {root}")
    ledger = _requested_ledger(args) or (root.parent / "allowance-ledger.json").resolve()
    here = Path(os.path.relpath(root.resolve(), ledger.parent)).as_posix()
    try:   # R26: one root per edition, unless the owner ruled a sibling (edition-roots.json); the cap is shared
        others = sorted(budget.unruled_roots(ledger, src["edition_id"], here,
                                             budget.Ledger(ledger).roots(src["edition_id"])))
    except ValueError as exc:
        raise Stop(str(exc), f"Fix {budget.EDITION_ROOTS} beside the ledger (references/compute-budget.md, The ledger)")
    if others:
        raise Stop(f"edition {src['edition_id']} already has a title root on this ledger "
                   f"({', '.join(others)}); one production record per edition",
                   f"Continue that root: {PROG} status --root {ledger.parent / others[0]}")
    if args.title_caps and not Path(args.title_caps).is_file():
        raise Stop(f"--title-caps {args.title_caps} does not exist", "Pass the owner's title-caps.json")
    rec = Record.create(root, slug, {
        "edition_id": src.get("edition_id"), "revision_id": src["revision_id"],
        "content_sha256": src["content_sha256"], "language": src["language"],
        "rights": src.get("rights", {}),
        "public_domain_evidence": src.get("public_domain_evidence") is True,
        "state": src.get("state"), "export_sha256": sha256_file(src_path),
        **{k: src[k] for k in ("clearance", "adapter") if k in src}})
    rec.data["ledger"] = Path(os.path.relpath(ledger, root.resolve())).as_posix()  # R17: relative pin
    pipeline = getattr(args, "pipeline", None) or PIPELINE_DEFAULT   # spec 2026-12-14: new titles are reference-v1
    if pipeline != "legacy":
        rec.data["pipeline"] = pipeline
    caps = Path(args.title_caps).resolve() if args.title_caps else budget.caps_path(ledger)
    if caps is not None:   # G11: the caps the ledger is held to, pinned like the ledger
        rec.data["title_caps"] = Path(os.path.relpath(caps, root.resolve())).as_posix()
    rec._save()
    shutil.copyfile(src_path, root / "source.json")
    rec.add_artifact("source", root / "source.json", {"revision_id": src["revision_id"]})
    audio_read = "read" in (src.get("rights") or {}).get("audio", [])
    rec.event("init", "ok", {"slug": slug, "audio_rights_on_maison": audio_read,
                             "source_kind": (src.get("adapter") or {}).get("id", "maison_export")})
    print(f"Initialised {slug}: revision {src['revision_id']}, {len(units)} units, "
          f"language {src['language']}, pipeline {rec.data.get('pipeline', 'legacy')}.")
    if not audio_read:
        print("Maison audio is not cleared on this revision yet: production continues; Maison audio "
              "publication waits for the per-title evidence (bundle-audio drafts it, the owner approves it).")


def _rebase_plan(plan, old_src, new_src, amap, umap, lang):
    """plan.json moved to the new revision by position: anchors and unit ids mapped, block, scene
    and voice text refreshed; scene ids, structure, keyframes (still keys) and flags unchanged.
    Returns (new plan, changed scene ids, changed voice unit keys)."""
    old_text = {p["anchor_id"]: p["text"] for u in old_src["units"] for p in u["paragraphs"]}
    new_text = {p["anchor_id"]: p["text"] for u in new_src["units"] for p in u["paragraphs"]}
    by_anchor = {}
    for f in plan["plan"]["films"]:
        for sc in f["scenes"]:
            for b in sc["blocks"]:
                if b["anchor_id"] not in old_text:
                    raise Stop(f"plan.json scene {sc['scene_id']} names anchor {b['anchor_id']}, "
                               "which is not in source.json; the plan does not match the source",
                               "Report this; restore plan.json and source.json from git")
                by_anchor.setdefault(b["anchor_id"], []).append(b)
    block_text = {}  # id(old block) -> its text in the new revision
    for a, blocks in by_anchor.items():
        old_s, new_s = sentences(old_text[a], lang), sentences(new_text[amap[a]], lang)
        counts = [len(sentences(b["text"], lang)) for b in blocks]
        cuts = [sum(counts[:i]) for i in range(len(counts) + 1)]
        if cuts[-1] != len(old_s) or any(" ".join(old_s[cuts[i]:cuts[i + 1]]) != b["text"]
                                         for i, b in enumerate(blocks)):
            raise Stop(f"plan.json text of paragraph {a} does not match source.json",
                       "Report this; restore plan.json and source.json from git")
        if len(blocks) > 1 and len(new_s) != len(old_s):
            raise Stop(f"paragraph {a} is split across scenes and the corrected text has "
                       f"{len(new_s)} sentences instead of {len(old_s)}; its scenes cannot be kept "
                       "by position; nothing was changed",
                       "Hold for the owner: the corrected revision needs a new title root (its "
                       f"stills and music do not carry over): {PROG} init <export> --root <new dir>")
        for i, b in enumerate(blocks):
            block_text[id(b)] = (" ".join(new_s) if len(blocks) == 1
                                 else " ".join(new_s[cuts[i]:cuts[i + 1]]))
    films, changed_scenes, changed_units = [], [], []
    for f in plan["plan"]["films"]:
        out = []
        for sc in f["scenes"]:
            blocks = [{**b, "anchor_id": amap[b["anchor_id"]], "text": block_text[id(b)]}
                      for b in sc["blocks"]]
            text = "\n\n".join(b["text"] for b in blocks)
            new = {**sc, "anchor_ids": [amap[a] for a in sc["anchor_ids"]], "blocks": blocks,
                   "text": text}
            if text != sc["text"]:
                new["seconds"] = estimate_seconds(text, lang, plan.get("wpm", 120))
                changed_scenes.append(sc["scene_id"])
                old_u = {u["unit_key"]: u["text"]
                         for u in voice_units(sc, {"description": ""}, None, lang)}
                new_u = {u["unit_key"]: u["text"]
                         for u in voice_units(new, {"description": ""}, None, lang)}
                changed_units += [k for k in dict.fromkeys([*old_u, *new_u])
                                  if old_u.get(k) != new_u.get(k)]
            out.append(new)
        films.append({**f, "unit_ids": [umap[u] for u in f["unit_ids"]], "scenes": out})
    new_plan = {**plan, "plan": {**plan["plan"], "films": films}}
    covered = []
    for f in films:
        for sc in f["scenes"]:
            covered += [a for a in sc["anchor_ids"] if not covered or covered[-1] != a]
    if covered != [p["anchor_id"] for u in new_src["units"] for p in u["paragraphs"]]:
        raise Stop("the mapped plan does not cover every paragraph in order", "Report this as a bug")
    dumped = json.dumps(new_plan)
    kept = set(amap.values()) | set(umap.values())
    left = [x for x in (*amap, *umap) if x not in kept and json.dumps(x) in dumped]
    if left:
        raise Stop(f"plan.json still names old id(s) {', '.join(left[:3])} after mapping",
                   "Report this as a bug")
    return new_plan, changed_scenes, changed_units


def _against_real_source(args, cur, new, cur_path, new_path) -> dict:
    """Owner rule, 16 Dec 2026: a manuscript is corrected only after it is compared with the real source text. A
    revision that changes a word needs --against <a saved copy of the printed or scan-backed text> and --against-name
    <which printing it is>; every changed reading, with a few letters on each side, must stand in that text. A reading
    the source does not have is refused whoever proposed it: a word that sounds wrong is not evidence. Returns the
    comparison record (eav/sourcecompare.py); nothing is written here."""
    from . import prove, sourcecompare
    against, name = getattr(args, "against", None), (getattr(args, "against_name", None) or "").strip()
    usage = (f'{PROG} rebase-source {new_path} --root {args.root} --reason "<why>" --against <saved real source text> '
             '--against-name "<which printing: title, year, where it was read>"')
    if not against or not name:
        raise Stop("this revision changes the text, and a manuscript is corrected only against the real source text "
                   "(owner, 16 Dec 2026): save the page or text of the printed or scan-backed source to a file and "
                   "name it", usage)
    if not Path(against).is_file():
        raise Stop(f"{against} is not a file", usage)
    try:
        source = sourcecompare.source_text(against)
    except (OSError, UnicodeDecodeError) as e:
        raise Stop(f"{against} cannot be read as text ({type(e).__name__})", usage) from None
    old_text, new_text = prove.edition_text(cur), prove.edition_text(new)
    if not sourcecompare.compare(new_text, source)["found"]:
        raise Stop(f"{against} does not hold this work: no run of 30 letters of the corrected text stands in it",
                   "Save the right page of the real source and pass it with --against")
    unsupported = sourcecompare.unsupported_changes(old_text, new_text, source)
    if unsupported:
        shown = "; ".join(f"{u['old']!r} -> {u['new']!r} near {u['near']!r}" for u in unsupported[:5])
        raise Stop(f"{len(unsupported)} changed reading(s) are not in {name}: {shown}"
                   + (" ..." if len(unsupported) > 5 else "") + "; nothing was changed",
                   "Keep the edition as printed, or compare with the printing that has these readings and name it")
    return sourcecompare.record(new_path, new_text, against, name, url=getattr(args, "against_url", None),
                                changes=unsupported, now=datetime.now(timezone.utc).isoformat(timespec="seconds"))


def cmd_rebase_source(args):
    """Move this title root to a corrected revision of the same edition (references/
    production-record.md, "Correcting a published text"). Everything is checked before any write."""
    rec = _record(args.root)
    if not args.reason.strip():
        raise Stop("a reason is required", 'Pass --reason "<why the text was corrected>"')
    new_path = Path(args.source)
    new = _validate_export(new_path)
    s = rec.data["source"]
    cur_path = rec.root / "source.json"
    cur = _json(cur_path)
    if cur.get("revision_id") != s["revision_id"] or sha256_file(cur_path) != s.get("export_sha256"):
        raise Stop("source.json is not the export record.json binds", "Restore it from git")
    restart = (f"Start a new title root for that export ({PROG} init <export> --root <new dir>); "
               "this root's plan, stills and music are bound to its edition and paragraph structure")
    if new["edition_id"] != s["edition_id"]:
        raise Stop(f"the export is edition {new['edition_id']}, this root is edition "
                   f"{s['edition_id']}; rebase-source only takes a corrected revision of the same "
                   "edition", restart)
    if new["language"] != s["language"]:
        raise Stop(f"the export is in {new['language']}, this root in {s['language']}", restart)
    old_units, new_units = cur["units"], new["units"]
    shape = lambda units: [len(u.get("paragraphs") or []) for u in units]
    if shape(old_units) != shape(new_units):
        raise Stop(f"the export has {len(new_units)} unit(s) with {shape(new_units)} paragraph(s); "
                   f"this root has {len(old_units)} with {shape(old_units)}; paragraphs are mapped by "
                   "position only when the unit and paragraph counts are the same", restart)
    kinds = lambda units: [p.get("kind", "paragraph") for u in units for p in u["paragraphs"]]
    if kinds(old_units) != kinds(new_units):
        raise Stop("a paragraph changed kind (heading/paragraph); the scene plan cannot be kept "
                   "by position", restart)
    if new["revision_id"] == s["revision_id"] or new["content_sha256"] == s["content_sha256"]:
        raise Stop(f"this root is already on revision {s['revision_id']} (content "
                   f"{s['content_sha256'][:12]})", f"{PROG} status --root {rec.root}")
    old_rev, new_rev = s["revision_id"], new["revision_id"]
    old_content = s["content_sha256"]
    backup = rec.root / f"source-{old_rev}.json"
    if backup.exists() and sha256_file(backup) != sha256_file(cur_path):
        raise Stop(f"{backup.name} exists and is not the current source.json", "Report this")

    amap, umap, mapping, changed, n = {}, {}, [], [], 0
    for ui, (ou, nu) in enumerate(zip(old_units, new_units), 1):
        umap[ou["unit_id"]] = nu["unit_id"]
        paras = []
        for pi, (op, np_) in enumerate(zip(ou["paragraphs"], nu["paragraphs"]), 1):
            n += 1
            amap[op["anchor_id"]] = np_["anchor_id"]
            paras.append({"position": pi, "ordinal": n, "old_anchor_id": op["anchor_id"],
                          "new_anchor_id": np_["anchor_id"]})
            if " ".join(op["text"].split()) != " ".join(np_["text"].split()):
                changed.append({"unit": ui, "position": pi, "ordinal": n,
                                "old_anchor_id": op["anchor_id"], "new_anchor_id": np_["anchor_id"],
                                "old_text": op["text"], "new_text": np_["text"]})
        mapping.append({"unit": ui, "old_unit_id": ou["unit_id"], "new_unit_id": nu["unit_id"],
                        "paragraphs": paras})

    comparison = _against_real_source(args, cur, new, cur_path, new_path) if changed else None

    plan_path = rec.root / "plan.json"
    new_plan, changed_scenes, changed_units = None, [], []
    if plan_path.is_file():
        new_plan, changed_scenes, changed_units = _rebase_plan(
            _json(plan_path), cur, new, amap, umap, new["language"])
    stale_text = bool(changed)  # film narration speaks every paragraph: a text change makes it stale
    live, stale = [], []
    if stale_text:
        ledger = _ledger(rec, args)
        for j in _logical(rec):
            if j["kind"] != "narration" or not str(j["target"] or "").startswith("film-") or j["retired"]:
                continue
            if j["unfinished"]:
                raise Stop(f"narration job {j['job_id']} has an unfinished supersede/close; nothing "
                           "was changed", next_action(rec.root))
            if j["imported"]:
                stale.append(j["job_id"])
                continue
            todo = [c for c in j["all_chunks" if "of" in j else "chunks"]
                    if not c["imported"] and not _ended(c)]
            ran = [c["job_id"] for c in todo if ledger.is_modal_job(c["job_id"])]
            if ran:
                raise Stop(f"narration job(s) {', '.join(ran)} ran on Modal from the old text and are "
                           "not imported; nothing was changed",
                           f"Import or close each first ({PROG} close <job_id> --root {rec.root} "
                           "--reason \"...\"), then rerun rebase-source")
            if todo:
                live.append(j)

    reason = f"source rebased to {new_rev}"
    superseded = []
    for j in live:  # built from the old text, never ran: released at 0 CU (R23 per job)
        ns = argparse.Namespace(root=args.root, ledger=args.ledger, reason=reason,
                                job_id=j["job_id"], group="of" in j)
        if "of" in j:
            _supersede_group(ns)
        else:
            _end_job(ns, "supersede", j["job_id"])
        superseded.append(j["job_id"])

    rec = _record(args.root)  # the supersedes wrote to the record
    if not backup.exists():
        shutil.copyfile(cur_path, backup)
    detail = {"reason": args.reason,
              "old_revision_id": old_rev, "new_revision_id": new_rev,
              "old_content_sha256": old_content, "new_content_sha256": new["content_sha256"],
              "old_export_sha256": rec.data["source"].get("export_sha256"),
              "new_export_sha256": sha256_file(new_path),
              "changed_paragraphs": changed, "anchor_mapping": mapping,
              "plan_changed_scenes": changed_scenes, "plan_changed_voice_units": changed_units,
              "narration_stale": stale_text, "superseded_narration_jobs": superseded,
              "stale_narration_jobs": stale,
              "kept": "stills and music (text-independent: scene ids and still keys unchanged)"}
    if comparison is not None:
        cmp_path = _write_json(rec.root / "review" / f"source-comparison-{new_rev}.json", comparison)
        detail["source_comparison"] = {"file": cmp_path.relative_to(rec.root).as_posix(),
                                       "sha256": sha256_file(cmp_path),
                                       "compared_with": comparison["compared_with"]}
    diff_path = _write_json(rec.root / "rebases" / f"{old_rev}-to-{new_rev}.json",
                            {"schema": "earnalism.audiovisual-source-rebase.v1", **detail})
    if new_plan is not None:
        _write_json(plan_path, new_plan)
    if new_path.resolve() != cur_path.resolve():
        shutil.copyfile(new_path, cur_path)
    rec.data["source"].update(revision_id=new_rev, content_sha256=new["content_sha256"],
                              state=new.get("state"), rights=new.get("rights", {}),
                              export_sha256=sha256_file(cur_path),
                              public_domain_evidence=new.get("public_domain_evidence") is True)
    for k in ("clearance", "adapter"):
        if k in new:
            rec.data["source"][k] = new[k]
        else:
            rec.data["source"].pop(k, None)
    rec._save()
    rec.add_artifact("source_previous", backup, {"revision_id": old_rev})
    rec.add_artifact("source", cur_path, {"revision_id": new_rev, "rebased_from": old_rev})
    rec.add_artifact("source_rebase", diff_path, {"old_revision_id": old_rev,
                                                  "new_revision_id": new_rev})
    if new_plan is not None:
        rec.add_artifact("plan", plan_path, {"films": len(new_plan["plan"]["films"]),
                                             "series": new_plan["plan"]["series"],
                                             "rebased_to": new_rev})
    rec.event("rebase_source", "ok", detail)
    print(f"Rebased {rec.data['title_slug']} from revision {old_rev} (content {old_content[:12]}) "
          f"to {new_rev} (content {new['content_sha256'][:12]}): {len(changed)} paragraph(s) changed"
          + (" (" + ", ".join(f"¶{c['ordinal']}" for c in changed) + ")" if changed else "")
          + f"; {n} anchors and {len(umap)} unit id(s) mapped by position. Previous export kept as "
          f"{backup.name}; diff in {diff_path.relative_to(rec.root)}.")
    if new_plan is not None:
        print("plan.json: anchors mapped, scene ids and still keys unchanged; text changed in scene(s) "
              + (", ".join(changed_scenes) or "none") + "; voice unit(s) "
              + (", ".join(changed_units) or "none") + ".")
    if superseded:
        print(f"Superseded never-run narration from the old text: {', '.join(superseded)}.")
    if stale:
        print(f"Imported narration now stale (film refuses it): {', '.join(stale)}.")
    if comparison is not None:
        print(f"Every changed reading stands in {comparison['compared_with']['name']} "
              f"({detail['source_comparison']['file']}).")
    print("Stills and music kept: they are text-independent."
          + (" Narration is rebuilt from the corrected text." if stale_text else ""))


def _rebase_usage(root) -> str:
    return f'{PROG} rebase-source <corrected export.json> --root {root} --reason "<why the text was corrected>"'


def cmd_plan(args):
    rec = _record(args.root)
    if (rec.data.get("source") or {}).get("kind") == "original_script":
        raise Stop("an original-script title has no book text to plan", "Only a scene-less music job is built here")
    if _jobs(rec):
        raise Stop("jobs were already built from the current plan; re-planning would desynchronise them",
                   f"Correct the text with {_rebase_usage(rec.root)} (the plan is kept by position); "
                   f"{PROG} status --root {rec.root} shows where the title stands")
    src = _json(rec.root / "source.json")
    p = scenes.plan_film(src, wpm=args.wpm)
    anchors = [p_["anchor_id"] for u in src["units"] for p_ in u["paragraphs"]]
    covered = []
    for f in p["films"]:
        for sc in f["scenes"]:
            covered += [a for a in sc["anchor_ids"] if not covered or covered[-1] != a]
    if covered != anchors:
        raise Stop("scene plan does not cover every paragraph in order", "Report this as a planner bug")
    voice = _story_preset(src["language"])
    path = _write_json(rec.root / "plan.json", {"plan": p, "voice": voice, "wpm": args.wpm,
                                                "language": src["language"]})
    rec.add_artifact("plan", path, {"films": len(p["films"]), "series": p["series"]})
    flags = [sc["scene_id"] + ":" + sc["flag"] for f in p["films"] for sc in f["scenes"] if sc["flag"]]
    rec.event("plan", "ok", {"films": len(p["films"]), "flags": flags, "voice": voice["preset_key"]})
    total = sum(sc["seconds"] for f in p["films"] for sc in f["scenes"])
    print(f"Planned {len(p['films'])} film(s), "
          f"{sum(len(f['scenes']) for f in p['films'])} scenes, ~{total / 60:.1f} min narration "
          f"(estimate; real timing is measured later). Voice {voice['preset_key']} byte-for-byte."
          + (" Series: one film per unit (over 40 min)." if p["series"] else ""))
    if flags:
        print("Flagged scenes: " + ", ".join(flags))


def _scene_less_original_music(rec, args, kind) -> bool:
    """A music job with no "scene" under an original-script title (`init-original`): it needs no scene plan, only the
    owner's commissioned authorisation, re-verified now. Any other job of such a title still needs the plan."""
    from . import originaltitle
    if kind != "music" or not originaltitle.is_original(rec) or not getattr(args, "spec", None):
        return False
    try:
        spec = _json(args.spec)
    except (OSError, ValueError):
        return False
    if not isinstance(spec, dict) or "scene" in spec or "scenes" in spec:
        return False
    why = originaltitle.rights_problems(rec)
    if why:
        raise Stop("job not built: the commissioned authorisation does not hold: " + "; ".join(why),
                   "The owner re-authorises the script as it is (references/release-compliance.md)")
    return True


def _job_spec(rec, args, kind, target):
    plan = None if _scene_less_original_music(rec, args, kind) else _plan(rec)
    lang = plan["language"] if plan else None
    if kind == "narration" and args.audition:
        spec = _audition_spec(rec, args, plan)
    elif kind == "narration":
        if args.reel:
            planned, detail = _plan_event(rec, args.reel)
            if detail is not None:  # R27
                raise Stop(f"reel {args.reel} shots are already planned from narration "
                           f"{detail['narration_job_id']}; new narration would unbind them",
                           "Re-voicing a reel: supersede (never ran) or close (ran) every reel_clips "
                           f"batch of the plan, then {PROG} reel {args.reel} --root {rec.root} --script "
                           "<script>, build the new reel narration, run a fresh --plan-shots and "
                           "re-batch (references/reel-recipe.md)")
            script = _reel_script(rec, args.reel)
            if script is None:
                raise Stop(f"reel {args.reel} has no script", f"{PROG} reel {args.reel} --root {rec.root} --script <file>")
            todo = [_reel_scene(script, args.reel)]
        else:
            films = plan["plan"]["films"]
            if not 1 <= args.film <= len(films):
                raise Stop(f"film {args.film} is not in the plan ({len(films)} films)", f"{PROG} status --root {rec.root}")
            todo = films[args.film - 1]["scenes"]
        if args.directions and not args.expressive:
            raise Stop("--directions needs --expressive (the direction mode)",
                       "Rerun with --expressive --directions <file>")
        preset = (_voice_preset(_production_storyteller(lang, args.voice)) if args.voice
                  else _plan_preset(plan))
        spec = {"scenes": todo, "preset": preset,
                "language": lang, "clause": args.clause}
        if args.expressive:
            spec["style"] = dict(EXPRESSIVE)
        if args.directions:
            spec["directions"] = _json(args.directions)
        if not args.reel:  # film narration of a cast title is multi-voice; without cast.json: as before
            voices = _cast_spec(rec, plan)
            if voices is not None:
                spec["cast"] = voices
    else:
        if args.audition or args.expressive or args.directions or args.voice or args.list_units:
            raise Stop("--audition, --expressive, --directions, --voice and --list-units are narration "
                       "options", f"Drop them from the {kind} job")
        if not args.spec:
            raise Stop(f"a {kind} job needs --spec (prompts, seeds{', shots' if kind == 'reel_clips' else ''})",
                       "Write it per references/film-recipe.md or references/reel-recipe.md")
        spec = _json(args.spec)
        cand = getattr(args, "candidates", None)
        if cand is None and kind == "stills" and (spec.get("scene") or spec.get("scenes")) \
                and isinstance(spec.get("items"), list):
            try:   # fix round 3 (I3): a scene's stills job takes the title's count on every route, so a
                if stills_candidates_set(rec.root):   # 1-candidate shot is still <key>--c1 and picked
                    cand = stills_candidates(rec.root)
            except ValueError as e:
                raise Stop(str(e), f"Fix {rec.root / 'orchestrate.json'} ({STILLS_CANDIDATES_KEY}: 1, 2 or 3)") from None
        if cand is not None:   # Task 8b: the title's candidates per shot, every item
            args.candidates = cand
            if kind != "stills" or not isinstance(spec.get("items"), list):
                raise Stop("--candidates sets the candidates per shot of a stills job's items",
                           f"Drop --candidates from the {kind} job")
            spec["items"], differ = _stills_counts(spec["items"], args.candidates)   # <key>--cN even for 1
            if differ:   # batch lesson 16: the count overwrote an item's own "candidates": 3 and built c1 only
                raise Stop(f"{len(differ)} stills item(s) ask their own candidate count, not this job's "
                           f"{args.candidates} (--candidates or the title's {STILLS_CANDIDATES_KEY}): "
                           + ", ".join(differ) + "; the job would build a different count without saying so",
                           f"Make them agree: drop the items' \"candidates\" or pass --candidates with their count "
                           f"(build items of another count as their own job)")
        if kind in ("retouch", "edit"):
            if args.reel:
                raise Stop(f"{kind} jobs patch a film's stills", "Pass --film <n>, not --reel")
            if target == REFS_TARGET and (spec.get("scene") or spec.get("scenes")):
                raise Stop("an edit --refs fixes reference sheets and plates; it binds no scene",
                           "Drop \"scene\" from the spec")
            spec["target"] = target
        if (kind in ("reel_clips", "film_clips") or (kind == "stills" and "art_dir" in spec)):
            # one folder, or a list (the chunk folders of chunked stills), or a map
            art = spec.get("art_dir", ".")
            resolve = lambda d: d if not isinstance(d, str) or Path(d).is_absolute() else str(
                (Path(args.spec).parent / d).resolve())
            spec["art_dir"] = ([resolve(d) for d in art] if isinstance(art, list) else
                               {k: resolve(v) for k, v in art.items()} if isinstance(art, dict)
                               else resolve(art))
        if kind == "reel_clips":
            _check_clip_batch(rec, args.reel, spec)
    if args.job_id:
        taken = {j["job_id"] for j in _jobs(rec)} | {j["chunk"]["group"] for j in _jobs(rec)
                                                    if j["chunk"]}
        if args.job_id in taken:  # a job id or a chunk group id names one thing only
            # a finished or ended job gets the named refusal first (done / used, and the fix id to pass)
            _refuse_done(rec, _ledger(rec, args), args.job_id, kind)
            raise Stop(f"--job-id {args.job_id} is already a job or chunk group id in this record",
                       "Pass a new --job-id (or none: a fresh id is made)")
        if args.job_id == RETOUCH_DIR:  # stills/retouch/ holds the recorded retouches
            raise Stop(f"--job-id {RETOUCH_DIR} is reserved (stills/{RETOUCH_DIR}/ holds retouched stills)",
                       "Pass another --job-id (or none: a fresh id is made)")
        spec["job_id"] = args.job_id
    try:
        return spec, colab_jobs.job_items(kind, spec)
    except ValueError as e:
        raise Stop(f"job not built: {e}", "Fix the directions, audition or clause and rerun")


def _job_json(job) -> dict:
    """The built job.json of a notebook job (inside its inputs.zip), or an adoption's bound job, or {}."""
    if job.get("adoption"):
        try:
            return _json(job["adoption"]).get("job") or {}
        except (OSError, ValueError):
            return {}
    if job.get("kind") == "clip_touchup":   # a clip touch-up's items (the source items, key unchanged)
        try:
            return _json(job["manifest"]).get("job") or {}
        except (OSError, ValueError):
            return {}
    if not job.get("inputs_zip"):   # a local job (touch-up, take) has no notebook inputs: nothing was built
        return {}
    try:
        with zipfile.ZipFile(job["inputs_zip"]) as z:
            return json.loads(z.read("job.json"))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, TypeError):
        return {}


def _scene_picks(rec, t, sid) -> dict:
    """{"<sid>-<n>": {"path", "sha256", "job_id", "candidate"}}: the operator's recorded picks of the stills (and
    retouch, touchup, edit) jobs bound to scene `sid` ("scene" in their spec), the latest job's pick winning per key.
    Nothing else is a cinematic still: no unpicked file, no base job, no older film's still with the same key (C2)."""
    out = {}
    for j in sorted(_jobs(rec), key=lambda j: j["order"]):
        if j["kind"] not in PICK_KINDS or j["target"] != t or not j["imported"] or _ended(j) \
                or sid not in _job_scenes(j):
            continue
        for key, c in (_latest_pick(rec, j["job_id"]) or {}).items():
            if key.rpartition("-")[0] != sid:
                continue
            src = rec.root / c["file"]
            if not src.is_file() or sha256_file(src) != c["sha256"]:
                raise Stop(f"picked still {c['file']} changed since it was picked",
                           f"{PROG} pick --root {rec.root} --job {j['job_id']} --choices <json>")
            out[key] = {"path": src, "sha256": c["sha256"], "job_id": j["job_id"], "candidate": c.get("candidate")}
            ret = _live_pick_retouch(rec, t, j["job_id"], c)
            if ret is not None:   # the film and the gates see the retouched still, never the defective pick
                out[key] = {**out[key], "path": ret[0], "sha256": ret[1], "retouch": ret[2], "picked_path": src}
    return out


def _live_pick_retouch(rec, t, job_id, choice):
    """(path, sha256, retouch artifact path) of the newest live `retouch` of exactly this pick (same import job, made from
    this pick's sha256, <key>--c<n> named by its candidate), else None. A retouched file that is missing or no longer
    matches its recorded sha256 stops the film like any picked still that changed."""
    stem = Path(choice["file"]).stem
    live = [a for a in _retouches(rec, t, stem) if not a["undone"] and a["meta"].get("source_job_id") == job_id]
    chain, sha = [], choice["sha256"]
    while True:   # a retouch made from a retouch (retouch n+1 starts from n) stands: follow the chain from the pick
        nxt = [a for a in live if a["meta"].get("source_sha256") == sha and a not in chain]
        if not nxt:
            break
        chain.append(nxt[-1])
        sha = nxt[-1]["sha256"]
    if not chain:
        return None
    head = chain[-1]
    path = rec.root / head["path"]
    if not path.is_file() or sha256_file(path) != head["sha256"]:
        raise Stop(f"retouched still {head['path']} is missing or no longer matches its recorded sha256; retouches are "
                   "never edited by hand", f"Restore it from git, or retire it: {PROG} retouch-undo {stem} --root "
                   f"{rec.root} --target {t} --reason \"<why>\"")
    return path, head["sha256"], head["path"]


def _still_shots(sp) -> list:
    """The shots that need a picked still: glide and static (the picture) and hosted (the start still of its clip); never
    a sketch shot (its clip is drawn from a photograph, not a still)."""
    return [s for s in sp["shots"] if s["motion"] in ("glide", "static", "hosted")]


def _depth_shots(sp) -> list:
    return [s for s in sp["shots"] if s["motion"] == "glide" and not (s.get("camera") or {}).get("flat")]


def _film_clip_jobs(rec, t, imported=None) -> list:
    return [j for j in _jobs(rec) if j["kind"] == "film_clips" and j["target"] == t and not _ended(j)
            and (imported is None or j["imported"] == imported)]


def _depth_maps(rec, t) -> dict:
    """{(still name, sha256 of the still): depth map path} of the imported film_clips jobs' depth-only stills."""
    out = {}
    for j in _film_clip_jobs(rec, t, imported=True):
        for name, sha in (_job_json(j).get("depth_stills") or {}).items():
            path = rec.root / "film_clips" / j["job_id"] / "depth" / (name.rsplit(".", 1)[0] + ".depth.png")
            if path.is_file():
                out[(name, sha)] = path
    return out


def _film_clips_scene_spec(rec, args, spec, t, approved):
    """C1/I3/I5: bind a scene's film_clips spec to its approved plan. The depth stills are filled in from the
    scene's picks (every non-flat glide shot whose picked still has no depth map yet from an active job), each
    take's chain must cover its shot, and Wan shots already held by another active job of the scene count."""
    sid = spec["scene"]
    picks = _scene_picks(rec, t, sid)
    unpicked = [f"{sid}-{s['n']}" for s in _depth_shots(approved) if f"{sid}-{s['n']}" not in picks]
    need = [s for s in _depth_shots(approved) if f"{sid}-{s['n']}" in picks]
    if unpicked:
        print(f"NOTE: glide shot(s) {', '.join(unpicked)} have no picked still yet: their depth maps need a later "
              f"film_clips job of scene {sid} (depth only), built after the pick; film --shots refuses them until then.")
    held = {}
    for j in _film_clip_jobs(rec, t):
        held.update(_job_json(j).get("depth_stills") or {})
    depth = {f"{sid}-{s['n']}.png": {"path": str(picks[f"{sid}-{s['n']}"]["path"]),
                                      "sha256": picks[f"{sid}-{s['n']}"]["sha256"]}
             for s in need if held.get(f"{sid}-{s['n']}.png") != picks[f"{sid}-{s['n']}"]["sha256"]}
    listed = spec.get("depth_stills")
    if listed is not None and sorted(listed) != sorted(depth):
        raise Stop(f"the spec lists depth_stills {sorted(listed)}, but the scene's glide shots need exactly "
                   f"{sorted(depth)} (their picked stills without a depth map yet)",
                   "Drop depth_stills from the spec: job film_clips fills it in from the picks")
    if depth:
        spec["depth_stills"] = depth
    else:
        spec.pop("depth_stills", None)
    covered = set()
    for j in _film_clip_jobs(rec, t):
        jj = _job_json(j)
        if jj.get("scene") == sid:
            covered |= {i.get("shot") for i in jj.get("items") or []}
        elif sid in (jj.get("scenes") or []):   # a film-wide job: the items keyed <sid>-... are this scene's
            covered |= {i.get("shot") for i in jj.get("items") or [] if str(i.get("key", "")).startswith(sid + "-")}
    if not spec.get("items") and not depth:
        raise Stop(f"nothing to build for scene {sid}: every Wan shot has a job and every glide still has a depth map",
                   next_action(rec.root))
    try:
        colab_jobs.check_film_plan(spec, approved, covered)
    except ValueError as e:
        raise Stop(f"job not built: {e}", "Give every item the number of an approved wan shot (\"shot\") at that "
                   "shot's wan_res, chain continuations until each take covers its shot, and give every wan shot "
                   "at least one item")
    return spec


FILM_WIDE_KINDS = ("stills", "film_clips")
FILM_WIDE_BUILD = {"stills": "stills_build", "film_clips": "clips_build"}   # the scene state that needs the job


def _spec_scenes(spec, kind, film_scenes=None) -> list:
    """The scenes a stills/film_clips/music/retouch/edit spec binds: its "scene", or the "scenes" of a film-wide job
    (stills and film_clips only; every one a scene of the film), else []. Stop for a malformed binding."""
    if kind not in ("stills", "film_clips", "music", "retouch", "edit"):
        return []   # (a narration spec's "scenes" are its scene texts)
    if "scenes" not in spec:
        return [spec["scene"]] if spec.get("scene") else []
    got = spec["scenes"]
    if kind not in FILM_WIDE_KINDS:
        raise Stop(f"a {kind} job binds one scene (\"scene\"); \"scenes\" is for film-wide stills and film_clips jobs",
                   f"Use \"scene\" in the {kind} spec")
    if spec.get("scene"):
        raise Stop("the spec has both \"scene\" and \"scenes\"", "A film-wide job lists \"scenes\" only")
    if not isinstance(got, list) or not got or not all(isinstance(x, str) for x in got) or len(set(got)) != len(got):
        raise Stop(f"\"scenes\" must be a list of distinct scene ids, not {got!r}", "Fix the spec's \"scenes\"")
    unknown = [x for x in got if film_scenes is not None and x not in film_scenes]
    if unknown:
        raise Stop(f"scene(s) {', '.join(unknown)} are not scenes of this film", f"The film's scenes: "
                   f"{', '.join(film_scenes)}")
    return got


def _film_wide_spec_path(rec, args, kind, target) -> Path:
    """job stills|film_clips --film-wide: ONE spec composed from the specs/<sid>.<kind>.json of every scene of the
    film that needs the job (the scenes in the state <kind>'s BUILD state), written beside the job as
    jobs/<job id>.spec.json. Refused while any scene is still before that state (the film gets one job, built once
    every scene is ready), naming the scenes whose spec file is missing, or whose specs disagree beyond their items."""
    if kind not in FILM_WIDE_KINDS:
        raise Stop(f"--film-wide is for stills and film_clips jobs, not {kind}", f"Drop --film-wide from the {kind} job")
    if args.reel or args.spec:
        raise Stop("--film-wide composes the spec itself from specs/<scene>.<kind>.json; it takes no --spec and no --reel",
                   "Drop --spec (or pass a spec with \"scenes\": [...] and no --film-wide)")
    if not args.job_id:
        raise Stop("--film-wide needs --job-id <slug>-<kind>-fNN (the film's one job)", "Add --job-id")
    films = _plan(rec)["plan"]["films"]
    if not 1 <= args.film <= len(films):
        raise Stop(f"film {args.film} is not in the plan ({len(films)} films)", f"{PROG} status --root {rec.root}")
    scenes = [sc["scene_id"] for sc in films[args.film - 1]["scenes"]]
    want = FILM_WIDE_BUILD[kind]
    states = {sid: scene_state(rec, rec.root, args.film, sid) for sid in scenes}
    early = [sid for sid in scenes if states[sid][0] in PRE_MIX_STATES
             and PRE_MIX_STATES.index(states[sid][0]) < PRE_MIX_STATES.index(want)]
    if early:
        raise Stop(f"the film's {kind} job waits for every scene: {', '.join(f'{sid} ({states[sid][0]})' for sid in early)} "
                   f"not ready yet; nothing was built", states[early[0]][1])
    need = [sid for sid in scenes if states[sid][0] == want]
    if not need:
        raise Stop(f"no scene of film {args.film} is waiting for a {kind} job", next_action(rec.root))
    files = {sid: rec.root / "specs" / f"{sid}.{kind}.json" for sid in need}
    missing = [sid for sid, f in files.items() if not f.is_file()]
    if missing:
        raise Stop(f"scene(s) {', '.join(missing)} have no specs/<scene>.{kind}.json: the film-wide {kind} job needs "
                   "every scene's spec; nothing was built", "Write them (references/film-recipe.md)")
    base, items, sfx, depth = None, [], {}, None
    for sid in need:
        sp = dict(_json(files[sid]))
        if sp.get("scene") not in (None, sid):
            raise Stop(f"{files[sid].name} binds scene {sp['scene']!r}, not {sid}", "Fix the spec's \"scene\"")
        for k in ("scene", "scenes", "job_id"):
            sp.pop(k, None)
        mine = sp.pop("items", None) or []
        stray = [i.get("key") for i in mine if not str(i.get("key", "")).startswith(sid + "-")]
        if stray:
            raise Stop(f"{files[sid].name}: item key(s) {', '.join(map(str, stray))} are not <{sid}>-<n>",
                       "Keys of a film-wide job stay <scene>-<n> so every scene finds its shots")
        items += mine
        sfx_i = sp.pop("sfx", None)
        for name, query in (sfx_i or {}).items():
            if sfx.setdefault(name, query) != query:
                raise Stop(f"sound {name!r} has different search words in two scene specs", "Make them agree")
        dep = sp.pop("depth_stills", None)
        if dep is not None:
            if depth is None:
                depth = type(dep)()
            if type(dep) is not type(depth):
                raise Stop("depth_stills is a list in one scene spec and a map in another", "Drop depth_stills")
            depth.update(dep) if isinstance(dep, dict) else depth.extend(dep)
        if "art_dir" in sp:
            art = sp["art_dir"]
            resolve = lambda d: d if not isinstance(d, str) or Path(d).is_absolute() else str(
                (files[sid].parent / d).resolve())
            sp["art_dir"] = ([resolve(d) for d in art] if isinstance(art, list) else
                             {k: resolve(v) for k, v in art.items()} if isinstance(art, dict) else resolve(art))
        if base is None:
            base = sp
        elif sp != base:
            diff = sorted(k for k in set(sp) | set(base) if sp.get(k) != base.get(k))
            raise Stop(f"the specs of scene {need[0]} and scene {sid} differ in {', '.join(diff)} (apart from "
                       "their items): one job has one set of options", "Make them agree, or build separate jobs")
    spec = {**(base or {}), "scenes": need, "items": items, **({"sfx": sfx} if sfx else {}),
            **({"depth_stills": depth} if depth is not None else {})}
    out = rec.root / "jobs" / f"{args.job_id}.spec.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def _film_clips_scenes_spec(rec, args, spec, t, approved):
    """A film-wide film_clips spec ("scenes"): each scene's items (keys <sid>-...) and depth stills are bound to that
    scene's approved plan exactly as a per-scene job (_film_clips_scene_spec: the picks fill the depth stills, every
    take's chain covers its shot, every wan shot has an item or an earlier job), and the results are joined."""
    scenes = spec["scenes"]
    common = {k: v for k, v in spec.items() if k not in ("scenes", "items", "depth_stills")}
    per = {sid: [] for sid in scenes}
    for item in spec.get("items") or []:
        sid = next((s for s in scenes if str(item.get("key", "")).startswith(s + "-")), None)
        if sid is None:
            raise Stop(f"job not built: film_clips item {item.get('key')!r} is not <scene>-... of this job's scenes "
                       f"({', '.join(scenes)})", "Name the items <scene>-<n>... after their scene")
        per[sid].append(item)
    listed = spec.get("depth_stills")
    items, depth = [], {}
    for sid in scenes:
        sub = {**common, "scene": sid, "items": per[sid]}
        if listed is not None:
            sub["depth_stills"] = ({n: v for n, v in listed.items() if n.startswith(sid + "-")} if isinstance(listed, dict)
                                   else [n for n in listed if str(n).startswith(sid + "-")])
        got = _film_clips_scene_spec(rec, args, sub, t, approved[sid])
        items += got.get("items") or []
        depth.update(got.get("depth_stills") or {})
    out = {**common, "scenes": scenes, "items": items}
    if depth:
        out["depth_stills"] = depth
    return out


def _resume_film_clips(args, rec):
    """I5: a film_clips job that a session's hard stop cut short is resumed in a new session of the SAME job (its
    Drive folder's done.json skips the finished clips). The remaining items' forecast is reserved first, as a
    ledger entry linked to the job within the title and month caps, and the resume notebook's hard stop is that
    entry's seconds; import (or close) settles the job and its resumes together at the actual CU."""
    job = next((j for j in _jobs(rec) if j["job_id"] == args.resume), None)
    if job is None or job["kind"] != "film_clips":
        raise Stop(f"{args.resume} is not a film_clips job of this title", f"{PROG} status --root {rec.root}")
    _refuse_done(rec, _ledger(rec, args), args.resume, "film_clips")
    if job["imported"] or _ended(job) or job["unfinished"]:
        raise Stop(f"film_clips job {args.resume} is imported, superseded or closed: nothing to resume",
                   f"{PROG} status --root {rec.root}")
    jj = _job_json(job)
    items, depth = jj.get("items") or [], dict(jj.get("depth_stills") or {})
    done, folder = set(), Path(args.source) if args.source else None
    if folder is not None:   # the partial Drive download: done.json, checked against the clips it lists
        try:
            journal = json.loads((folder / "done.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            journal = {}
        done = {k for k, sha in (journal if isinstance(journal, dict) else {}).items()
                if (folder / f"{k}.mp4").is_file() and sha256_file(folder / f"{k}.mp4") == sha}
        depth = {n: h for n, h in depth.items() if not (folder / (n.rsplit(".", 1)[0] + ".depth.png")).is_file()}
    left = [i for i in items if i["key"] not in done]
    if not left and not depth:
        raise Stop(f"every item of {args.resume} is finished in {folder}", f"Let the notebook's manifest cell finish, "
                   f"then {PROG} import {args.resume} --root {rec.root} --from <folder> --units <CU of all sessions>")
    rates = _json(args.rates)
    build = _json(job["manifest"])
    with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(job["inputs_zip"]) as z:
        for name in {i["image"] for i in left if i.get("image")} | set(depth):
            (Path(td) / name).write_bytes(z.read(name))
        # a continuation whose head is finished starts from the head's last frame on Drive: priced as a clip with an
        # image (one more depth map, conservative), since the forecast's spec needs every continue_from inside it
        priced = [dict(i, continue_from=None, image=i.get("image") or "done-head.png")
                  if i.get("continue_from") in done else i for i in left]
        sub = {"art_dir": td, "items": priced, "min_vram_gib": build.get("min_vram_gib", 0),
               "gpu_fallback": "l4" if (build.get("gpu") or {}).get("fallback") else "none",
               **({"depth_stills": sorted(depth)} if depth else {}),
               **({"sfx": jj["sfx"]} if jj.get("sfx") and not (folder and (folder / "sfx-licences.json").is_file()) else {})}
        try:
            compute = colab_jobs.derive_compute("film_clips", sub, rates, colab_jobs.job_items("film_clips", sub))
        except ValueError as e:
            raise Stop(f"resume not built: {e}", "Use the rates.json measured on the last Colab run")
    secs = budget.forecast_seconds(compute, rates)
    units = budget.forecast(compute, rates)
    k = 1 + len(_exchange_events(rec, args.resume, "resume_reserved"))
    resume_id = f"{args.resume}-resume-{k}"
    ledger, month = _ledger(rec, args), _month()
    edition_id = rec.data["source"].get("edition_id")
    here = Path(os.path.relpath(rec.root.resolve(), ledger.path.parent.resolve())).as_posix()
    try:
        ledger.reserve(rec.data["title_slug"], month, units, resume_id, edition_id=edition_id,
                       root=here if edition_id else None, resume_of=args.resume)
    except budget.BudgetExceeded as e:
        raise Stop(f"Budget exceeded: the resume needs {units:.2f} CU: {e}. Nothing was reserved.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    nb = colab_jobs.resume_notebook(job["notebook"], job["notebook"].with_name(f"film_clips.resume-{k}.ipynb"),
                                    budget.gpu_seconds(compute, rates), resume_id, [i["key"] for i in left] + sorted(depth),
                                    budget.run_seconds(compute, rates, compute.get("fallback_gpu")))
    rec.event("job", "resume_reserved", {"job_id": args.resume, "resume_id": resume_id, "units": units,
                                         "seconds": int(secs), "keys": [i["key"] for i in left],
                                         "depth_stills": sorted(depth),
                                         "notebook": nb.relative_to(rec.root).as_posix()})
    print(f"Resume {resume_id} of film_clips job {args.resume}: {len(left)} clip(s) and {len(depth)} depth still(s) "
          f"left, {int(secs)} s hard stop, {units:.2f} CU reserved (linked to the job). Run {nb} in Colab in the same "
          f"Drive folder; then {PROG} import {args.resume} --root {rec.root} --from <folder> --units <CU of ALL its "
          "sessions> (the job and its resumes settle together).")


def _plan_units(plan) -> list:
    """Every voice unit of every film of the plan, as job narration builds them now."""
    return [u for f in plan["plan"]["films"] for sc in f["scenes"]
            for u in voice_units(sc, {"description": ""}, None, plan["language"])]


def _current_cast(rec, plan, path=None):
    """(cast.json data, path) checked against the CURRENT source and voice units; a stale or
    invalid cast is refused with the next action."""
    path = Path(path) if path else cast.cast_path(rec.root)
    data = _json(path)
    s = rec.data["source"]
    errors = cast.validate(data, rec.data["title_slug"], s["revision_id"], s["content_sha256"],
                           _plan_units(plan))
    if errors:
        more = f" (+{len(errors) - 8} more)" if len(errors) > 8 else ""
        raise Stop(f"{path} does not fit the current source of {rec.data['title_slug']} (revision "
                   f"{s['revision_id']}): {'; '.join(errors[:8])}{more}. Nothing was reserved or written.",
                   f"Re-annotate {path} against the current narration units (title, source_revision and "
                   "source_sha256 of the current source; every unit's segments joined must equal its text "
                   "exactly), check it, then rerun. To narrate the title single-voice instead, the owner "
                   "removes the cast file.")
    return data, path


def _cast_spec(rec, plan):
    """spec["cast"] for film narration of a title with specs/cast.json (eav.cast.job_cast), or None
    for a title without one (single voice, exactly as before)."""
    if not cast.cast_path(rec.root).is_file():
        return None
    data, path = _current_cast(rec, plan)
    lang = plan["language"]
    try:
        voices_file = cast.voices_path(lang)
        return cast.job_cast(data, cast.load_voices(language=lang), sha256_file(path),
                             language=lang)
    except cast.VoicesNotChosen:
        raise Stop(f"{rec.data['title_slug']} has a cast ({path}) but {cast.NOT_CHOSEN} "
                   f"({voices_file} holds the placeholder). Nothing was reserved or written.",
                   f"{PROG} audition --root {rec.root} --rates <rates.json>; after its import the owner "
                   f"listens and records 2 male + 2 female voices ([primary, secondary]) in {voices_file}; "
                   "then rerun this job") from None
    except (KeyError, ValueError) as e:
        where = cast.voices_path(lang) if lang in cast.LANGUAGES else "the voices file"
        raise Stop(f"the owner's voice choice in {where} is not usable: {e}",
                   f"Correct {where} (two different speakers per gender, each with its "
                   "description), then rerun") from None


def _replace_chunk(rec, args):
    """Rebuild one closed (ran, not imported) or superseded chunk: exactly its own items, order and
    settings (from its job.json and build manifest), as <chunk id>-r<k>, cap-checked and reserved on
    its own. The group's other chunks are kept, and the group completes once it is imported."""
    old = next((j for j in _jobs(rec) if j["job_id"] == args.replace_chunk), None)
    if old is None or not old["chunk"]:
        raise Stop(f"{args.replace_chunk} is not a chunk of a chunked job", f"{PROG} status --root {rec.root}")
    if old["kind"] != args.kind:
        raise Stop(f"{args.replace_chunk} is a {old['kind']} chunk, not {args.kind}",
                   f"{PROG} job {old['kind']} --root {rec.root} --rates <rates.json> "
                   f"--replace-chunk {args.replace_chunk}")
    if args.spec or args.job_id or args.clause:
        raise Stop("--replace-chunk takes the chunk's own items and settings; --spec, --job-id and "
                   "--clause do not apply", "Drop them and rerun")
    c = old["chunk"]
    group = _find(rec, c["group"])
    if _text_stale(rec, group):
        raise Stop(f"chunk group {c['group']} was built from the text before the last rebase-source; "
                   "it is never rebuilt", next_action(rec.root))
    if old["retired"] or group["retired"]:
        raise Stop(f"chunk group {c['group']} is retired (a newer build replaced it); it is never "
                   "rebuilt", next_action(rec.root))
    if old["unfinished"] or not _ended(old):
        raise Stop(f"{args.replace_chunk} is {'imported' if old['imported'] else 'still live'}; only a "
                   "closed (ran, not imported) or superseded chunk is replaced",
                   next_action(rec.root))
    if c["index"] not in group["missing"]:
        live = next(j for j in group["chunks"] if j["chunk"]["index"] == c["index"])
        raise Stop(f"chunk {c['index']} of group {c['group']} already has {live['job_id']} "
                   f"({'imported' if live['imported'] else 'live'})", next_action(rec.root))
    k = 1 + sum(1 for j in group["all_chunks"]
                if j["chunk"]["index"] == c["index"] and j["job_id"] != colab_jobs.chunk_job_id(
                    c["group"], c["index"], c["of"]))
    job_dir = old["inputs_zip"].parent
    try:
        with zipfile.ZipFile(old["inputs_zip"]) as z:
            job_json = json.loads(z.read("job.json"))
        build = _json(old["manifest"])
        if sha256_file(old["inputs_zip"]) != build.get("inputs_sha256"):
            raise ValueError(f"inputs.zip of {old['job_id']} does not match its build manifest")
        replace = {"job_json": job_json, "build": build, "k": k}
        rates = _json(args.rates)
        compute = colab_jobs._replacement_plan(args.kind, job_json, build, rates)["compute"]
    except (KeyError, ValueError, zipfile.BadZipFile) as e:
        raise Stop(f"chunk {old['job_id']} cannot be replaced: {e}",
                   f"Check {job_dir} and the measured rates.json (references/compute-budget.md)")
    if budget.forecast_seconds(compute, rates) > colab_jobs.MAX_CHUNK_SECONDS:
        raise Stop(f"at the current rates chunk {c['index']} is forecast over "
                   f"{colab_jobs.MAX_CHUNK_SECONDS} s", "Hold for the owner: the measured rates changed")
    ledger, month = _ledger(rec, args), _month()
    units = budget.forecast(compute, rates)
    remaining = _remaining(ledger, rec, month)
    if units > remaining:
        raise Stop(f"Budget exceeded: forecast {units:.2f} CU > remaining {remaining:.2f} CU "
                   f"(caps {budget.TITLE_CAP:g}/title, {budget.MONTH_CAP:g}/month, {month}). "
                   "Nothing was reserved or written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    try:
        result = colab_jobs.build_job(args.kind, rec, {}, ledger, rates, rec.root / "jobs",
                                      month=month, replace=replace)
    except budget.BudgetExceeded as e:
        raise Stop(f"Budget exceeded: {e}. Nothing was written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    except (ValueError, FileExistsError, KeyError) as e:
        raise Stop(f"job not built: {e}", "Fix the input it names and rerun")
    bound = {k: old[k] for k in ("scene", "scenes") if old.get(k)}   # the replacement is the same scenes' job
    rec.event("cli", "job_target", {"job_id": result["job_id"], "target": old["target"],
                                    "kind": args.kind, "chunk": {**c, "replaces": old["job_id"]}, **bound})
    print(f"Built {args.kind} job {result['job_id']} for {old['target']}: chunk {c['index']} of "
          f"{c['of']} of group {c['group']} again (replaces {old['job_id']}; the same "
          f"{compute['items']} items), forecast {units:.2f} CU reserved ({remaining - units:.2f} CU "
          "left under the title and month caps). Inert until the owner enables it.")


def _source_logical(rec, src):
    """The logical job (plain job or chunk group) a narration job or chunk belongs to."""
    return _find(rec, src["chunk"]["group"] if src["chunk"] else src["job_id"])


def _redo_units(rec, args):
    """job narration --redo-units <job_id>:<unit_key>[,...]: only those units of an imported film
    narration job (or chunk) again, as <job_id>-u<k>, with the source job's own unit rows, voice
    description, generation settings, batch, model and revision; forecast, cap-checked and reserved
    like every job (and run on Colab or with modal-request). Its import checks the new takes for
    truncation against the source job and records each one that passes as the unit's take
    (narration/unit_replaced); the source job stays the current narration and keeps its own takes."""
    if args.kind != "narration":
        raise Stop("--redo-units redoes narration units only", f"{PROG} job narration --root "
                   f"{rec.root} --rates <rates.json> --redo-units <job_id>:<unit_key>[,<unit_key>...]")
    if args.replace_chunk or args.spec or args.job_id or args.clause or args.reel:
        raise Stop("--redo-units takes the source job's own units and settings; --replace-chunk, "
                   "--spec, --job-id, --clause and --reel do not apply", "Drop them and rerun")
    src_id, _, rest = (args.redo_units or "").partition(":")
    keys = [k.strip() for k in rest.split(",") if k.strip()]
    if not src_id.strip() or not keys:
        raise Stop(f"--redo-units {args.redo_units!r} is not <job_id>:<unit_key>[,<unit_key>...]",
                   "Name the imported narration job (a chunk id for a chunked job) and its unit keys, "
                   "e.g. --redo-units narration-ab12cd34-c1of2:f01s019-011")
    src_id = src_id.strip()
    if len(set(keys)) != len(keys):
        raise Stop(f"--redo-units names a unit twice: {', '.join(keys)}", "Name each unit once")
    src = next((j for j in _jobs(rec) if j["job_id"] == src_id), None)
    if src is None:
        group = _find(rec, src_id)
        if group is not None and "of" in group:
            raise Stop(f"{src_id} is a chunk group; a redo names the chunk that holds the units",
                       f"Use one of {', '.join(_chunk_ids(group))} ({PROG} status --root {rec.root})")
        raise Stop(f"unknown narration job {src_id}", f"{PROG} status --root {rec.root}")
    if src["kind"] != "narration":
        raise Stop(f"{src_id} is a {src['kind']} job; --redo-units redoes narration units",
                   f"{PROG} status --root {rec.root}")
    if src["redo"]:
        raise Stop(f"{src_id} is itself a redo of {src['redo']['source_job_id']}; name the source "
                   "job again (each redo of it is numbered -u<k>)",
                   f"--redo-units {src['redo']['source_job_id']}:{','.join(keys)}")
    if not str(src["target"] or "").startswith("film-"):
        raise Stop(f"{src_id} is {src['target']} narration; a reel's shot plan is bound to its "
                   "measured narration, so a reel is re-voiced as a whole (references/reel-recipe.md)",
                   next_action(rec.root))
    if not src["imported"] or src["retired"]:
        raise Stop(f"{src_id} is {'retired' if src['retired'] else 'not imported'}; only units of an "
                   "imported, current narration job are redone", next_action(rec.root))
    logical = _source_logical(rec, src)
    if logical is None or logical["retired"] or _text_stale(rec, logical):
        raise Stop(f"{src_id} belongs to narration that is retired or made from the text before the "
                   "last rebase-source; its units are never redone", next_action(rec.root))
    try:
        with zipfile.ZipFile(src["inputs_zip"]) as z:
            job_json = json.loads(z.read("job.json"))
        build = _json(src["manifest"])
        if sha256_file(src["inputs_zip"]) != build.get("inputs_sha256"):
            raise ValueError(f"inputs.zip of {src_id} does not match its build manifest")
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        raise Stop(f"units of {src_id} cannot be redone: {e}", f"Check {src['inputs_zip'].parent}")
    have = {u.get("unit_key") for u in job_json.get("units") or []}
    unknown = [k for k in keys if k not in have]
    if unknown:
        raise Stop(f"unit(s) {', '.join(unknown)} are not in narration job {src_id} "
                   f"({len(have)} units); nothing was reserved or written",
                   "Pass the unit_key values exactly as the suspect_truncated list prints them, with "
                   "the job (chunk) that holds them")
    redos = [j for j in _jobs(rec) if j["redo"] and j["redo"]["source_job_id"] == src_id]
    busy = [f"{k} ({j['job_id']})" for j in redos if not j["imported"] and not _ended(j)
            for k in keys if k in j["redo"]["unit_keys"]]
    if busy:
        raise Stop(f"unit(s) {', '.join(busy)} already have a live redo job (built, not imported)",
                   "Run and import it, or supersede (never ran) / close (ran) it first: "
                   + next_action(rec.root))
    taken = {j["job_id"] for j in _jobs(rec)} | {j["chunk"]["group"] for j in _jobs(rec) if j["chunk"]}
    k = len(redos) + 1
    while colab_jobs.redo_job_id(src_id, k) in taken:
        k += 1
    rates = _json(args.rates)
    try:
        compute = colab_jobs._redo_plan(job_json, build, keys, rates)["compute"]
    except (KeyError, ValueError) as e:
        raise Stop(f"units of {src_id} cannot be redone: {e}",
                   "Check the measured rates.json (references/compute-budget.md)")
    ledger, month = _ledger(rec, args), _month()
    units = budget.forecast(compute, rates)
    remaining = _remaining(ledger, rec, month)
    if units > remaining:
        raise Stop(f"Budget exceeded: forecast {units:.2f} CU > remaining {remaining:.2f} CU "
                   f"(caps {budget.TITLE_CAP:g}/title, {budget.MONTH_CAP:g}/month, {month}). "
                   "Nothing was reserved or written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    try:
        result = colab_jobs.build_job("narration", rec, {}, ledger, rates, rec.root / "jobs",
                                      month=month, redo={"job_json": job_json, "build": build,
                                                         "unit_keys": keys, "k": k})
    except budget.BudgetExceeded as e:
        raise Stop(f"Budget exceeded: {e}. Nothing was written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    except (ValueError, FileExistsError, KeyError) as e:
        raise Stop(f"job not built: {e}", "Fix the input it names and rerun")
    order = [u["unit_key"] for u in job_json["units"] if u["unit_key"] in keys]
    rec.event("cli", "job_target", {"job_id": result["job_id"], "target": src["target"],
                                    "kind": "narration",
                                    "redo": {"source_job_id": src_id, "unit_keys": order}})
    print(f"Built narration redo job {result['job_id']} for {src['target']}: unit(s) "
          f"{', '.join(order)} of {src_id} again (the same text, voice description, generation "
          f"settings and model), forecast {units:.2f} CU reserved ({remaining - units:.2f} CU left "
          f"under the title and month caps). {_used(logical)} stays the current narration; on "
          "import each new take that passes the truncation check replaces that unit's take "
          "(the original stays on disk and on record). Inert until the owner enables it.")




def _audition_cast(rec, given):
    """(cast data, title slug) for the audition passages: --from a title slug (a sibling title
    root), a cast.json path, or this root's own cast; checked against that title's current source."""
    if given and Path(given).suffix == ".json":
        path = Path(given)
        src_root = path.resolve().parent.parent  # <title root>/specs/cast.json
    else:
        src_root = rec.root if not given else rec.root.parent / given
        path = cast.cast_path(src_root)
    if not path.is_file():
        raise Stop(f"no cast file {path}", "Pass --from <title slug> of a title with specs/cast.json")
    src = rec if src_root.resolve() == rec.root.resolve() else _record(src_root)
    data, _ = _current_cast(src, _plan(src), path)
    return data, path, src, _plan_units(_plan(src))


def cmd_audition(args):
    """Each of the six Parler speakers of the root's language (cast.SPEAKERS: Bengali, or English
    from references/voices-en.json) reads the same three short passages of a real story
    (narration, a male line, a female line) as one narration job under target `audition`."""
    rec = _record(args.root)
    plan = _plan(rec)
    lang = plan["language"]
    if lang not in cast.LANGUAGES:
        raise Stop(f"the audition is for a multi-voice cast in {', '.join(cast.LANGUAGES)}, not "
                   f"{lang!r}", "Run it in a Bengali or English title root")
    data, path, src, units = _audition_cast(rec, args.source)
    if _plan(src)["language"] != lang:
        raise Stop(f"--from {src.data['title_slug']} is in {_plan(src)['language']}, this root in "
                   f"{lang}", "Pass --from a title of the same language")
    voices_file = cast.voices_path(lang)
    style = bool(getattr(args, "style_audition", False))
    try:
        voices = cast.load_voices(language=lang)
        if style:  # the expressive layer in the owner's chosen voices, on the story's own lines
            passages, rows = cast.style_audition(data, units, voices, language=lang)
            speakers = {g: [n for n in voices["speakers"][g] if n in {p["voice"] for p in passages}]
                        for g in cast.GENDERS}
        else:
            passages = cast.audition_passages(data, units)
            rows = cast.audition_units(voices, passages)
            speakers = voices["speakers"]
    except cast.VoicesNotChosen:
        raise Stop(f"the style audition plays the chosen voices, but {cast.NOT_CHOSEN}",
                   f"{PROG} audition --root {rec.root} --rates <rates.json> first; the owner records "
                   f"the voices in {voices_file}") from None
    except (KeyError, ValueError) as e:
        raise Stop(f"audition not built: {e}", "Choose another --from title"
                   + (" with an expressive cast (tone, narration_moods, character emotions)"
                      if style else ""))
    preset = {k: v for k, v in plan["voice"].items() if k in colab_jobs.GENERATION_KEYS}
    digest = hashlib.sha256(json.dumps({"units": rows, "generation": preset}, sort_keys=True,
                                       ensure_ascii=False).encode("utf-8")).hexdigest()
    job_id = args.job_id or f"{'style-audition' if style else 'audition'}-{digest[:8]}"
    taken = {j["job_id"] for j in _jobs(rec)} | {j["chunk"]["group"] for j in _jobs(rec) if j["chunk"]}
    if job_id in taken:
        raise Stop(f"audition job {job_id} (these passages and voices) is already built",
                   f"{PROG} status --root {rec.root} (run and import it; or --job-id <new id> for a "
                   "fresh take of the same passages)")
    spec = {"units": rows, "preset": {"description": "", **preset}, "job_id": job_id,
            "audition": {"from": src.data["title_slug"], "cast_sha256": sha256_file(path),
                         "source_revision": src.data["source"]["revision_id"],
                         "passages": passages, "speakers": speakers,
                         **({"style": True, "expressive_sha256": expressive.table_sha256(language=lang)}
                            if style else {})}}
    rates = _json(args.rates)
    try:
        compute = colab_jobs.derive_compute("narration", spec, rates,
                                            colab_jobs.job_items("narration", spec))
    except ValueError as e:
        raise Stop(f"audition not built: {e}", "Use the measured rates.json (references/compute-budget.md)")
    if budget.forecast_seconds(compute, rates) > colab_jobs.MAX_CHUNK_SECONDS:
        raise Stop("the audition is forecast over one session", "Hold for the owner: check the rates")
    ledger, month = _ledger(rec, args), _month()
    units_cu = budget.forecast(compute, rates)
    remaining = _remaining(ledger, rec, month)
    if units_cu > remaining:
        raise Stop(f"Budget exceeded: forecast {units_cu:.2f} CU > remaining {remaining:.2f} CU "
                   f"(caps {budget.TITLE_CAP:g}/title, {budget.MONTH_CAP:g}/month, {month}). "
                   "Nothing was reserved or written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    try:
        result = colab_jobs.build_job("narration", rec, spec, ledger, rates, rec.root / "jobs",
                                      month=month)
    except budget.BudgetExceeded as e:
        raise Stop(f"Budget exceeded: {e}. Nothing was written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    except (ValueError, FileExistsError, KeyError) as e:
        raise Stop(f"audition not built: {e}", "Fix the input it names and rerun")
    rec.event("cli", "job_target", {"job_id": result["job_id"], "target": AUDITION_TARGET,
                                    "kind": "narration"})
    if style:
        what = (f"{len(rows)} takes of the expressive layer in the chosen voices, from "
                f"{src.data['title_slug']} (tone {data['tone']['pace']}/{data['tone']['expressivity']}"
                f"/'{data['tone']['atmosphere']}'): "
                + "; ".join(f"{p['passage']} {p['voice']} {p['unit_key']} \"{p['text']}\""
                            for p in passages))
    else:
        what = (f"{len(rows)} takes ("
                + ", ".join(voices["speakers"]["male"] + voices["speakers"]["female"])
                + f" x {len(passages)} passages from {src.data['title_slug']}: "
                + "; ".join(f"{p['passage']} {p['unit_key']} \"{p['text']}\"" for p in passages)
                + ")")
    print(f"Built audition job {result['job_id']}: {what}, forecast {units_cu:.2f} CU reserved ({remaining - units_cu:.2f} CU left under the "
          "title and month caps). It narrates no title. Inert until the owner enables it (Colab, or "
          f"{PROG} modal-request {result['job_id']} --root {rec.root} --colab-units 0).")


def _audition_report(rec, job):
    """After an audition import: the listening set per speaker and each speaker's rates."""
    lang = _plan(rec)["language"]
    voices_file, table_file = cast.voices_path(lang), expressive.table_path(lang)
    with zipfile.ZipFile(job["inputs_zip"]) as z:
        data = json.loads(z.read("job.json"))
    folder = rec.root / "narration" / job["job_id"]
    out = rec.root / AUDITION_TARGET / job["job_id"]
    rows = []
    for u in data["units"]:
        wav = folder / f"{u['unit_key']}.wav"
        seconds = qc._duration(wav)
        rows.append({"unit_key": u["unit_key"], "voice": u["voice"], "chars": len(u["text"]),
                     "seconds": seconds})
        passage = u["unit_key"][len(u["voice"]) + 1:]
        dest = out / u["voice"] / f"{passage}.wav"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(wav, dest)
    # the rate check across all six voices (each passage is the same text for every speaker)
    suspects = {s_["unit_key"]: s_ for s_ in qc.truncation_suspects(
        [{k: r[k] for k in ("unit_key", "chars", "seconds")} for r in rows])}
    stats = {}
    for r in rows:
        st = stats.setdefault(r["voice"], {"takes": {}, "suspect": []})
        st["takes"][r["unit_key"][len(r["voice"]) + 1:]] = {
            "seconds": round(r["seconds"], 3),
            "chars_per_s": round(r["chars"] / r["seconds"], 2) if r["seconds"] > 0 else None}
        if r["unit_key"] in suspects:
            st["suspect"].append({"passage": r["unit_key"][len(r["voice"]) + 1:],
                                  "reasons": suspects[r["unit_key"]]["reasons"]})
    for st in stats.values():
        rates_ = [t["chars_per_s"] for t in st["takes"].values() if t["chars_per_s"]]
        st["median_chars_per_s"] = round(sorted(rates_)[len(rates_) // 2], 2) if rates_ else None
    _write_json(out / "listening-set.json", {
        "job_id": job["job_id"], "from": data["audition"]["from"],
        "passages": data["audition"]["passages"], "speakers": data["audition"]["speakers"],
        "stats": stats, "choose": (
            f"listen to the expressive layer ({table_file}); approve it or adjust the phrase, "
            "pause and room-tone table before the full narration run"
            if data["audition"].get("style") else
            f"2 male + 2 female, [primary, secondary], in {voices_file}")})
    rec.event("audition", "imported", {"job_id": job["job_id"], "folder": _rel(rec, out),
                                       "stats": stats})
    print(f"Audition listening set: {out} (one folder per speaker, one WAV per passage).")
    for g, names in data["audition"]["speakers"].items():
        for name in names:
            st = stats[name]
            print(f"  {name} ({g}): " + ", ".join(
                f"{p} {t['seconds']:.2f} s / {t['chars_per_s']} chars/s" for p, t in st["takes"].items())
                + f"; median {st['median_chars_per_s']} chars/s"
                + (f"; SUSPECT_TRUNCATED: " + "; ".join(
                    f"{x['passage']} ({', '.join(x['reasons'])})" for x in st["suspect"])
                   if st["suspect"] else "; no truncation suspect"))
    if data["audition"].get("style"):
        print(f"The owner listens to the expressive layer and approves it (or the table "
              f"{table_file} is adjusted) before the full run; no title's narration changed.")
    else:
        print(f"The owner listens and records 2 male + 2 female voices ([primary, secondary]) in "
              f"{voices_file}; no title's narration changed.")


def _job_plan(rec, args, kind, target) -> dict:
    """The spec of a stills/film_clips/... job as `job` builds it, before anything is priced or reserved: {spec, items,
    bound} (bound: the scenes it binds, every one with its approved plan, R11). Shared by `job` and by orchestrate's
    forecast of a fix job, so the figure the reserve guard tests is the one `job` reserves."""
    if getattr(args, "film_wide", False):   # one spec from every scene's specs/<sid>.<kind>.json
        args.spec = str(_film_wide_spec_path(rec, args, kind, target))
    spec, items = _job_spec(rec, args, kind, target)
    film_scenes = ([sc["scene_id"] for sc in _plan(rec)["plan"]["films"][args.film - 1]["scenes"]]
                   if kind in FILM_WIDE_KINDS and "scenes" in spec and 1 <= args.film <= len(_plan(rec)["plan"]["films"])
                   else None)
    bound = _spec_scenes(spec, kind, film_scenes)
    approved = {}
    for sid in bound:   # R11: a shot-plan-driven job needs the approved paper edit, of every scene it binds
        try:
            approved[sid] = shotplan.require_approved(rec.root / "film" / target, sid)
        except shotplan.NotApproved as e:
            raise Stop(str(e), f"{PROG} plan-shots --root {rec.root} --film {args.film or '<n>'} --scene {sid}")
    if kind == "film_clips" and bound:   # the approved plan limits what is built: its wan shots, at its wan_res
        spec = (_film_clips_scenes_spec(rec, args, spec, target, approved) if "scenes" in spec
                else _film_clips_scene_spec(rec, args, spec, target, approved[bound[0]]))
        items = colab_jobs.job_items(kind, spec)
    return {"spec": spec, "items": items, "bound": bound}


def _job_forecast(kind, spec, items, rates) -> dict:
    """{specs, computes, compute, pairs, unchunkable, sizes, units}: the sessions or chunks a job is cut into and the CU
    forecast of the whole job (the sum of every chunk's or session's), the one figure every cap is checked against."""
    specs = [spec]
    try:  # R21: items and steps come from the job itself, rates from the last measured run
        if kind == "film_clips":   # I5: one job per Colab session (70 min), split where needed
            specs = colab_jobs.split_film_spec(spec, rates)
            if len(specs) > 1 and spec.get("job_id"):
                specs = [{**sp, "job_id": f"{spec['job_id']}-{k}"} for k, sp in enumerate(specs, 1)]
            elif spec.get("job_id"):
                specs[0]["job_id"] = spec["job_id"]
        computes = [colab_jobs.derive_compute(kind, sp, rates, colab_jobs.job_items(kind, sp)) for sp in specs]
    except ValueError as e:
        raise Stop(f"job not built: {e}", "Use the values measured on the last Colab run "
                   "(references/compute-budget.md) and never a compute block that differs from the job")
    compute = computes[0]
    pairs, unchunkable = None, None
    if kind in colab_jobs.CHUNKED_KINDS:
        try:  # [(units, items)]: one chunk if <= 3600 s; chunks end on a unit boundary
            pairs = (colab_jobs.narration_chunks(colab_jobs.narration_units(spec), compute, rates)
                     if kind == "narration" else
                     [(k, k) for k in colab_jobs.chunk_sizes(compute, rates)])
        except ValueError as e:
            pairs, unchunkable = [(items, items)], e
    sizes = [k for _, k in pairs] if pairs else []  # forecast items per chunk
    units = (sum(budget.forecast({**compute, "items": k}, rates) for k in sizes) if len(sizes) > 1
             else sum(budget.forecast(c, rates) for c in computes))
    return {"specs": specs, "computes": computes, "compute": compute, "pairs": pairs, "unchunkable": unchunkable,
            "sizes": sizes, "units": units}


def cmd_job(args):
    if getattr(args, "within_reserve", None):   # the reserve test and the reservation are one step under the ledger lock
        rec = _record(args.root)
        with _ledger(rec, args).locked():
            return _cmd_job(args)
    return _cmd_job(args)


def _confirmed_input(rec, slot, *, needed=False, whole=False):
    """The owner-confirmed input for a film-stage consumer (makeinputs.require): None when the title has no proposal
    for the slot, or Stop naming the exact owner command when it is proposed and not confirmed (a proposal is never
    used). makeinputs imports this module, so it is imported here."""
    from . import makeinputs
    try:
        return makeinputs.require(rec, rec.root, slot, needed=needed, whole=whole)
    except makeinputs.Unconfirmed as e:
        raise Stop(str(e), e.command) from None


def _arc_if_confirmed(rec, root):
    """The confirmed score arc (route as the owner chose it) for step texts and orchestrate's argv: None when there is
    no arc proposal or the owner has not confirmed it. Never a gate and never raises."""
    from . import makeinputs
    try:
        if makeinputs.read_proposal(root, "score_arc")[0] is None:
            return None
        return makeinputs.resolved(rec, root, "score_arc")
    except (ValueError, OSError, KeyError, TypeError):
        return None


def _arc_scene_open(arc, sid) -> bool:
    """The confirmed arc scores scene `sid`: it is one of the arc's scenes and not already scored."""
    return bool(arc) and sid in (arc.get("scenes") or {}) and sid not in (arc.get("skip_scenes") or [])


def _music_route_gate(rec, spec_path):
    """A Colab/Modal (ACE-Step) music job under a title that has a score arc: the arc must be confirmed, and while the
    owner's confirmed route is the local one (vcsl, or existing: every scene already scored) no paid music job is
    built, with or without a scene in its spec. Only the owner's re-confirmation of the arc with --choose ace-step
    opens it. A title with no arc proposal is unchanged."""
    arc = _confirmed_input(rec, "score_arc")
    if arc and arc.get("route") in ("vcsl", "existing"):
        try:
            spec = _json(spec_path)
        except (OSError, ValueError):
            return          # an unreadable spec is refused by the plan, as before
        sid = spec.get("scene") if isinstance(spec, dict) and isinstance(spec.get("scene"), str) else None
        ofs = f" for scene {sid}" if sid else ""
        choose = (f"; the owner re-confirms the arc with: {PROG} make-confirm --root {rec.root} --slot score_arc "
                  f"--choose ace-step --record --sha <the arc's sha256> --by <owner> --quote \"<the owner's words>\""
                  if arc.get("route") == "vcsl" else "; every scene already has a score, so there is no paid route to choose")
        local = (f" (0 CU: {PROG} job music --root {rec.root} --film <n> --rates <rates.json> --spec "
                 f"specs/{sid}.music.json --local)") if sid and arc.get("route") == "vcsl" else ""
        raise Stop(f"job not built: the owner confirmed the {arc['route']} (local) score route{ofs}; a paid music job "
                   f"would spend against it{local}{choose}",
                   f"{PROG} make-confirm --root {rec.root} --slot score_arc --choose ace-step"
                   if arc.get("route") == "vcsl" else "Score the film locally; no paid music job applies")


def _local_music_job(rec, args):
    """job music --local: the owner-confirmed arc's stems composed in-process from the CC0 VCSL samples
    (compose.render) into jobs/<id>/outputs, as an inert music job with route "local". 0 CU and 0 US$: nothing is
    reserved and no ledger row is written. `import` brings it in as it does any music job. The arc is
    makeinputs.resolved(score_arc) (the route the owner confirmed), refused when it is only proposed. --spec:
    {"scene", "seconds", "edges"?: [scorearc.edge_cues rows]}."""
    if args.kind != "music":
        raise Stop(f"--local composes a music job only, not {args.kind}", "Drop --local, or build a music job")
    if not args.spec:
        raise Stop("a local music job needs --spec", 'Write {"scene": "<scene id>", "seconds": <n>, "arc": "<arc.json>"}')
    doc = _json(args.spec)
    sid, seconds = doc.get("scene"), doc.get("seconds")
    if "arc" in doc:
        raise Stop("job not built: a local music spec names no arc: the arc composed is the owner's confirmed one",
                   "Drop \"arc\" from the spec (score-arc --write-specs writes it without)")
    arc = _confirmed_input(rec, "score_arc", needed=True)   # the owner's confirmed arc and route, never the proposal file
    try:
        compose.check_arc(arc, sid, seconds)
    except (OSError, ValueError) as e:
        raise Stop(f"job not built: {e}", "Pass the scene's seconds, a scene of the confirmed vcsl score arc")
    errs = compose.check_kit()
    if errs:
        raise Stop("job not built: the VCSL sample kit does not verify: " + "; ".join(errs),
                   "Restore skills/earnalism-video/software/assets/music/vcsl-piano-harp-v1 (never download samples)")
    taken = {j["job_id"] for j in _jobs(rec)}
    job_id = args.job_id or colab_jobs.new_job_id("music")
    if job_id in taken:
        raise Stop(f"--job-id {job_id} is already a job id in this record", "Pass a new --job-id (or none)")
    if not isinstance(job_id, str) or not colab_jobs._SAFE.fullmatch(job_id):   # before any filesystem action
        raise Stop(f"job not built: --job-id {job_id!r} must be lowercase letters, digits and hyphens "
                   "(never a path, '..' or empty)", "Pass a plain --job-id (or none)")
    jobs_dir = rec.root / "jobs"
    job_dir = jobs_dir / job_id
    if os.path.lexists(job_dir):
        raise Stop(f"job not built: {job_dir} already exists; a job directory is never overwritten or deleted",
                   "Pass a new --job-id (or none)")
    snapshot = (list(rec.data["artifacts"]), list(rec.data["events"]))
    try:
        result = colab_jobs.build_job("music", rec, {"route": "local", "job_id": job_id, "scene": sid,
                                                     "seconds": seconds, "arc": arc, "edges": doc.get("edges") or []},
                                      None, None, rec.root / "jobs")
        compose.render(arc, sid, seconds, rec.root / "jobs" / job_id / "outputs", edges=doc.get("edges"),
                       job_id=job_id, input_zip_sha256=sha256_file(result["inputs_zip"]))
    except (ValueError, FileExistsError, OSError) as e:
        # job_dir did not exist when this call began, so anything there was created by it; still delete only a real
        # directory that resolves strictly under <root>/jobs
        real = job_dir.resolve()
        if (job_dir.is_dir() and not job_dir.is_symlink() and real != jobs_dir.resolve()
                and jobs_dir.resolve() in real.parents):
            shutil.rmtree(real, ignore_errors=True)
        rec.rollback(snapshot)
        raise Stop(f"job not built: {e}", "Fix the spec and rerun")
    rec.event("cli", "job_target", {"job_id": job_id, "target": _film_target(args.film), "kind": "music",
                                    "scene": sid, "route": "local"})
    print(f"Built music job {job_id} for {_film_target(args.film)} scene {sid}: composed locally from the CC0 VCSL samples "
          f"(0 CU, 0 US$, no ledger row). Next: {PROG} import {job_id} --root {rec.root} --from "
          f"{rec.root / 'jobs' / job_id / 'outputs'}")


LEARN_KINDS = ("stills", "edit", "sheets", "retouch", "film_clips", "reel_clips")   # the picture and motion jobs


def _stills_counts(items, count):
    """Each stills item at the job's count, as <key>--cN files, and the items whose own "candidates" says another
    count (batch lesson 16: the count overwrote an item's own 3 and the job built c1 only, silently). An item's bad
    count is left for colab_jobs to refuse."""
    out, differ = [], []
    for it in items:
        if not isinstance(it, dict):
            out.append(it)
            continue
        own = it.get("candidates")
        if isinstance(own, int) and not isinstance(own, bool) and own != count:
            differ.append(f"{it.get('key')} asks {own}")
        out.append(dict(it, candidates=count, candidate_files=True))
    return out, differ


def _learn_first(rec):
    """`eav learn` before a generation job or request: learning/rules.json derived again from the title's defect
    ledger (a title without one writes nothing). Never a refusal: the rules are advice to the builders."""
    from . import defects, learnrules
    if not defects.ledger_path(rec.root).is_file():
        return None
    rules = learnrules.derive(learnrules.rows_of(rec.root))
    return learnrules.write(rec.root, rules)


def _lint_edit_spec(rec, spec):
    """speclint over an edit spec's items (S1 refs on an existing still, S7 costume states, S8 the review list, S9 the
    bible's lexical hazards) and the source canon pass (S10): any finding refuses the job before anything is reserved."""
    from . import checkline, speclint
    bible_p = rec.root / "specs" / "world-bible.json"
    bible = _json(bible_p) if bible_p.is_file() else {}
    try:
        resolve = checkline.plan_resolver(rec.root)
    except (OSError, ValueError):
        resolve = None

    def cast_of(key):
        shot = resolve(key) if resolve else None
        return None if shot is None else list(shot.get("bible_refs") or [])
    found = speclint.edit_items(spec.get("items") or [], bible, rec.data.get("pipeline"), cast_of)
    found += _source_canon(rec, spec)
    if found:
        raise Stop("job not built: the edit spec fails the bible lint: " + " | ".join(f"{c} {m}" for c, m in found),
                   "Fix those items or the bible (references/reference-pipeline.md, lessons 1, 7, 8, 15 and 19) and "
                   "rerun; nothing was reserved")


def _source_canon(rec, spec):
    """S10 (lesson 19): every open canon fault of an edit item's source still is named by the item; on reference-v1
    the source must have a canon review. The source sha256 is the recorded artifact's ({job, file}); a frozen plate
    ({"ref": ...}) or a source the builder cannot resolve is left to the builder."""
    from . import sourcecanon, stillreview
    arts = {(a["meta"].get("job_id"), Path(a["path"]).name): a["sha256"] for a in rec.data["artifacts"]
            if isinstance(a.get("meta"), dict) and a.get("sha256")}

    def sha_of(item):
        src = item.get("source")
        return arts.get((src.get("job"), src.get("file"))) if isinstance(src, dict) and "ref" not in src else None
    try:
        review = stillreview.load(rec.root)
    except (OSError, ValueError) as e:
        raise Stop(f"job not built: the still review cannot be read: {e}", "Fix review/still-review.json and rerun")
    return sourcecanon.problems(spec.get("items") or [], sha_of, review, rec.data.get("pipeline"))


def _pilot_first(rec, spec, items):
    from . import pilot
    jobs = {}
    for j in _jobs(rec):
        if j["kind"] == "edit" and j["imported"] and not _ended(j):
            try:
                with zipfile.ZipFile(rec.root / j["inputs_zip"]) as z:
                    jobs[j["job_id"]] = json.loads(z.read("job.json"))["items"]
            except (OSError, KeyError, ValueError, zipfile.BadZipFile):
                continue
    try:
        got = pilot.check(rec.root, spec, int(items or 0), jobs)
    except ValueError as e:
        raise Stop(f"job not built: {e}. Nothing was reserved.", "references/reference-pipeline.md (pilot first)")
    if got:
        print(f"Pilot {got['job']} passed {got['passed']} of {got['shots']} shots ({got['review']}): the batch may run.")


def _brief_lint(rec, spec, job_id):
    """After a sheets job is built: the brief rules over its spec (eav/sheetlint.py), printed as "brief-lint:" lines
    and saved as jobs/<job>/brief-lint.json. Advisory: the job is built already and nothing here changes it or fails it."""
    try:
        from . import sheetlint
        for line in sheetlint.advisory(spec, rec.root / "jobs" / job_id, root=rec.root):
            print(line)
    except Exception as e:   # noqa: BLE001 -- an advisory check never fails a build
        print(f"brief-lint: not run ({e})")


def _cmd_job(args):
    rec = _record(args.root)
    kind = args.kind
    if args.resume:
        return _resume_film_clips(args, rec)
    if args.redo_units:
        return _redo_units(rec, args)
    if args.replace_chunk:
        return _replace_chunk(rec, args)
    if getattr(args, "local", False):
        return _local_music_job(rec, args)
    if kind == "reel_clips" and not args.reel:
        raise Stop("reel_clips jobs belong to one reel", "Pass --reel <n>")
    if getattr(args, "refs", False) and (kind != "edit" or args.reel):
        raise Stop(f"--refs builds an edit job of the title's reference sheets and plates, not a {kind} job"
                   + (" of a reel" if args.reel else ""), "Drop --refs (or --reel)")
    target = (AUDITION_TARGET if kind == "narration" and args.audition
              else REFS_TARGET if kind == "sheets" or getattr(args, "refs", False)   # the title's sheets and plates
              else f"reel-{args.reel}" if args.reel else _film_target(args.film))
    if kind == "music" and args.spec:
        _music_route_gate(rec, args.spec)   # before the plan: a vcsl spec carries no items to plan
    if kind in LEARN_KINDS:
        _learn_first(rec)   # spec 3.5: the title's defect ledger becomes rules before any generation job is built
    plan = _job_plan(rec, args, kind, target)
    spec, items, bound = plan["spec"], plan["items"], plan["bound"]
    if kind == "edit":
        _lint_edit_spec(rec, spec)   # lessons 1, 7 and 8 of the 14 Dec batch, before anything is priced or reserved
        _pilot_first(rec, spec, items)   # lesson 2: a batch past 20 candidates waits for its passed pilot
    if args.list_units:  # for writing directions.json: the keys this job would use; nothing built
        for u in colab_jobs.narration_units(spec):
            print(f"{u['unit_key']}\t{u['text']}")
        return
    rates = _json(args.rates)
    u = _job_forecast(kind, spec, items, rates)
    specs, computes, compute, pairs, unchunkable, sizes, units = (u[k] for k in (
        "specs", "computes", "compute", "pairs", "unchunkable", "sizes", "units"))
    ledger, month = _ledger(rec, args), _month()
    if getattr(args, "within_reserve", None):   # orchestrate's automatic fix: the reserve test, before anything else
        _require_within_reserve(rec, ledger, args, kind, spec, units)
    for jid in [spec.get("job_id")] + [sp.get("job_id") for sp in specs]:   # before anything is reserved
        if jid:
            _refuse_done(rec, ledger, jid, kind, fix_of=spec.get("job_id"))
    if spec.get("job_id"):
        _require_fix_base(rec, ledger, spec["job_id"])
    # the caps see the whole job: the sum of every chunk's (or session's) forecast (units), checked once
    remaining = _remaining(ledger, rec, month)
    if units > remaining:
        hint = "Hold the job and ask the owner; never retry past a cap."
        if kind == "reel_clips":
            fit = budget.fit_reel_job(compute, rates, remaining)
            if fit:
                hint = (f"The allowance covers {fit['items']} of these {items} shots: cut the clips "
                        f"spec's shots list to {fit['items']} entries and rerun (takes are fixed at 1 by "
                        "the Wan contract). The reel needs every planned shot, so the rest wait for "
                        "allowance; or hold for the owner.")
        whole = f" for all {len(sizes)} chunks of the job" if len(sizes) > 1 else ""
        raise Stop(f"Budget exceeded: forecast {units:.2f} CU{whole} > remaining {remaining:.2f} CU "
                   f"(caps {_cap_note(ledger, rec.data['title_slug'])}/title, {budget.MONTH_CAP:g}/month, {month}). "
                   "Nothing was reserved or written.", hint, code=3)
    if unchunkable is not None:
        raise Stop(f"job not built: {unchunkable}", "Check the measured rates.json (references/"
                   "compute-budget.md); hold for the owner if they are right")
    route = None   # a job is built for Colab; modal-request moves it to Modal (references/modal-route.md)
    extra = {}
    if spec.get("style"):
        extra["voice_style"] = spec["style"]
    if kind == "narration" and args.voice:
        extra["voice"] = args.voice
    if isinstance(spec.get("scene"), str):
        extra["scene"] = spec["scene"]
    if kind in FILM_WIDE_KINDS and bound and "scenes" in spec:
        extra["scenes"] = list(bound)   # a film-wide job: the row keeps the list and no "scene"
    if len(sizes) > 1:
        try:
            results = _build_chunks(rec, kind, spec, ledger, rates, month, [n for n, _ in pairs], target,
                                    route=route, detail=extra)
        except budget.BudgetExceeded as e:
            raise Stop(f"Budget exceeded: {e}. Nothing was written.",
                       "Hold the job and ask the owner; never retry past a cap.", code=3)
        except (ValueError, FileExistsError, KeyError) as e:
            raise Stop(f"job not built: {e}", "Fix the spec and rerun")
        _print_cast(rec, spec, items)
        spent = sum(r["forecast_units"] for r in results)
        print(f"Built {kind} job for {target} as {len(results)} chunks of at most "
              f"{colab_jobs.MAX_CHUNK_SECONDS} forecast seconds each (one GPU session each): "
              + ", ".join(f"{r['job_id']} ({r['forecast_units']:.2f} CU)" for r in results)
              + f"; {spent:.2f} CU reserved in all ({remaining - spent:.2f} CU left under the title and "
              "month caps). Each chunk is its own job: run and import each one; film, bundle-audio and "
              "reels use the group only once every chunk is imported. Inert until the owner enables it.")
        return
    built = []
    for sp in specs:
        try:
            result = colab_jobs.build_job(kind, rec, sp, ledger, rates, rec.root / "jobs", month=month,
                                          route=route)
        except budget.BudgetExceeded as e:
            raise Stop(f"Budget exceeded: {e}. Nothing more was written"
                       + (f" (built before it: {', '.join(built)})" if built else "") + ".",
                       "Hold the job and ask the owner; never retry past a cap.", code=3)
        except (ValueError, FileExistsError, KeyError) as e:
            raise Stop(f"job not built: {e}" + (f" (built before it: {', '.join(built)})" if built else ""),
                       "Fix the spec and rerun")
        rec.event("cli", "job_target", {"job_id": result["job_id"], "target": target, "kind": kind, **extra})
        built.append(result["job_id"])
        if len(specs) > 1:
            print(f"Built {kind} job {result['job_id']} ({len(built)} of {len(specs)}: one Colab session each): "
                  f"forecast {result['forecast_units']:.2f} CU reserved"
                  + (f" (rate basis: {result['rate_basis']['basis']})" if result.get("rate_basis") else "") + ".")
    if len(specs) > 1:
        print(f"Split into {len(specs)} {kind} jobs of at most {colab_jobs.FILM_SESSION_S} s each: {', '.join(built)}; "
              f"{units:.2f} CU reserved in all ({remaining - units:.2f} CU left under the title and month caps). "
              "Inert until the owner enables each in Colab.")
        return
    _print_cast(rec, spec, items)
    if "variants" in (spec.get("audition") or {}):
        print("Audition job: the same passages in "
              + ", ".join(v["name"] for v in spec["audition"]["variants"])
              + ". Files <variant>__<unit_key>.wav; it is never film narration. After import the owner "
              "listens and selects a preset (references/earnalism-voice.md).")
    print(f"Built {kind} job {result['job_id']} for {target}: forecast {result['forecast_units']:.2f} CU "
          f"reserved ({remaining - result['forecast_units']:.2f} CU left under the title and month caps). "
          + ("CPU runtime only (no GPU). " if kind == "sfx" else "")
          + "Inert until the owner enables it in Colab (or modal-request it: references/modal-route.md).")
    if result.get("rate_basis"):   # a forecast row is never shown as measured (L1 M1)
        b = result["rate_basis"]
        print(f"Rate basis: {b['basis']} ({b.get('note') or b.get('source')}); this forecast is not a measurement.")
    if kind == "sheets":
        _brief_lint(rec, spec, result["job_id"])


def _print_cast(rec, spec, items):
    """The multi-voice cast and expressive layer a narration job was built with (main's casting)."""
    if not spec.get("cast"):
        return
    c = spec["cast"]
    print(f"Multi-voice ({cast.cast_path(rec.root)}): narrator {c['narrator']['speaker']} "
          f"({c['narrator']['gender']}, {c['narrator']['slot']}); "
          + ", ".join(f"{n} {v['speaker']}" for n, v in sorted(c["characters"].items()))
          + f"; {sum(1 for u in colab_jobs.narration_units(spec) if u.get('segments'))} unit(s) "
          f"in segments ({items} Parler generations).")
    if c.get("expressive"):
        ex = c["expressive"]
        print(f"Expressive layer ({expressive.table_path(_plan(rec)['language'])}): tone "
              f"{ex['tone']['pace']}/"
              f"{ex['tone']['expressivity']}/'{ex['tone']['atmosphere']}', "
              f"{len(ex['narration_moods'])} narration mood(s); composed descriptions, "
              "punctuation-aware pauses and room tone are recorded per unit in job.json.")


def _build_chunks(rec, kind, spec, ledger, rates, month, sizes, target, route=None, detail=None) -> list:
    """Build every chunk as its own job (own id, inputs.zip, notebook, manifest, reservation), in
    item order. The caps were checked for the sum first; if a chunk still fails, every chunk built
    so far is removed, its reservation settled at 0 and the record restored (all or nothing)."""
    group = spec.get("job_id") or colab_jobs.new_job_id(kind)
    snapshot = (list(rec.data["artifacts"]), list(rec.data["events"]))
    built, start = [], 0
    try:
        for i, k in enumerate(sizes, 1):
            chunk = {"index": i, "of": len(sizes), "group": group, "start": start, "stop": start + k}
            result = colab_jobs.build_job(kind, rec, spec, ledger, rates, rec.root / "jobs",
                                          month=month, chunk=chunk, route=route)
            built.append(result)
            rec.event("cli", "job_target", {"job_id": result["job_id"], "target": target,
                                            "kind": kind, **(detail or {}),
                                            "chunk": {"index": i, "of": len(sizes), "group": group}})
            start += k
    except BaseException:
        for r in built:
            shutil.rmtree(Path(r["notebook"]).parent, ignore_errors=True)
            try:
                ledger.settle(r["job_id"], 0)  # release; nothing ran
            except Exception:
                pass  # never mask the original error
        rec.rollback(snapshot)  # Record._save merges with the file, so only rollback removes this run's appends
        raise
    return built


def _modal_units(ledger, job_id, given):
    """Colab CU to settle. A Colab-run job needs --units. A job run on Modal (any Modal spend row,
    or moved to Modal) settles its Modal rows in USD and, against the CU caps, the Colab CU
    recorded at the move (modal-run --colab-units) plus --units for any Colab run after the move
    (optional, default 0)."""
    if not ledger.is_modal_job(job_id):
        if given is None:
            raise Stop(f"--units is required for job {job_id} (it has no Modal runs on the ledger)",
                       "Pass the CU Colab shows the run used")
        return given
    try:
        after = budget._check_units(0 if given is None else given)
    except ValueError as e:
        raise Stop(str(e), "Pass --units as the CU Colab showed after the move to Modal, >= 0")
    return round(ledger.colab_units_before_modal(job_id) + after, 6)


def _no_pending_modal(rec, ledger, job_id, what):
    """import and close settle the job from its Modal rows: never while one still holds a
    pending worst case (a run in flight, or one that died before recording its spend)."""
    pending = ledger.pending_modal_runs(job_id)
    if pending:
        raise Stop(f"job {job_id} has a pending Modal row ({', '.join(r['run_id'] for r in pending)}); "
                   f"it is not {what} while a run may be in flight or unsettled",
                   f"Wait for the request's result, or reconcile it from the Modal bill: {PROG} "
                   f"modal-settle {job_id} --root {rec.root} --usd <billed>; then rerun")


def _settled_as(ledger, job_id, units) -> str:
    if ledger.is_modal_job(job_id):
        return (f"settled from its Modal rows at {ledger.modal_job_usd(job_id)[0]:.4f} USD plus "
                f"{units:g} CU of Colab work")
    return f"settled {units:g} CU"


def _build_route(job) -> str:
    """The route a built job's manifest names ("local" for a locally composed music job), else None."""
    try:
        return _json(job["manifest"]).get("route")
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def cmd_import(args):
    rec = _record(args.root)
    job = next((j for j in _jobs(rec) if j["job_id"] == args.job_id), None)
    if job is None:
        raise Stop(f"unknown job {args.job_id}", f"{PROG} status --root {rec.root}")
    try:   # R3-02: a return of the section S job spends its run even when the job is imported, closed or superseded
        colab_jobs.mark_section_s_return(rec, args.job_id)
    except ValueError as e:
        raise Stop(f"job {args.job_id}: the section S run register could not be updated for this return: {e}",
                   "Hold for the owner: nothing was imported", code=4)
    if job["imported"]:
        raise Stop(f"job {args.job_id} is already imported", f"{PROG} status --root {rec.root}")
    if _ended(job) or job["unfinished"]:
        raise Stop(f"job {args.job_id} is superseded, closed or retired (or that is under way); it is never "
                   "imported", f"{PROG} status --root {rec.root}")
    extra = {}
    if job["kind"] == "reel_clips":
        extra = {"archive": Path(args.source), "archive_sha256": args.archive_sha256}
    local = job["kind"] == "music" and _build_route(job) == "local"   # composed on this machine: no ledger row
    if local:
        ledger, units = None, 0.0
    else:
        ledger = _ledger(rec, args)
        _no_pending_modal(rec, ledger, args.job_id, "imported")
        units = _modal_units(ledger, args.job_id, args.units)
    review = _redo_review(rec, job, Path(args.source)) if job["redo"] else None
    try:
        arts = importer.import_job(rec, {k: job[k] for k in ("job_id", "kind", "notebook",
                                                             "inputs_zip", "manifest")},
                                   args.source, ledger, units, **extra)
    except budget.BudgetExceeded as e:
        raise Stop(f"Import held: {e}. Nothing was imported; the reservation stays open.",
                   "Hold for the owner: the run used more CU than its reservation and the caps allow; never "
                   "settle past a cap", code=3)
    except importer.ImportHeld as e:
        raise Stop(f"Import held: {e}. Nothing was imported; the reservation stays open.",
                   "Re-download the complete output folder (or archive) of this exact job and rerun "
                   f"{PROG} import {args.job_id} ...; never rebuild or rerun the job to get past it.",
                   code=4)
    print(f"Imported {len(arts)} verified file(s) from {job['kind']} job {args.job_id}; "
          + ("composed locally, 0 CU and 0 US$ (no ledger row)." if local else
             f"{_settled_as(ledger, args.job_id, units)}."))
    if not local:
        _envelope_settle_import(rec, args.job_id, ledger)
    if job["kind"] == "edit":   # lessons 1 and 9: every edit candidate is checked at import, before any pick
        _print_import_check(rec, job)
    if job["kind"] == "stills":   # lesson 17: a gate that was intended but did not run is said at import
        unrun = _unrun_gates(rec, job)
        if unrun:
            print(f"GATE NOT RUN on {len(unrun)} candidate(s): {', '.join(unrun)}. Their face, hand, period or anchor "
                  "check did not run (see each <key>.gate.json notes); pick refuses them until the gate is rerun or "
                  "a reviewer looks and records --override KEY=\"<what you saw>\".")
    if job["kind"] == "sfx":
        detail = next(e["detail"] for e in reversed(rec.data["events"]) if e["stage"] == "import")
        if detail.get("sfx_review"):
            print("Review before use (title and description do not name the sound asked for): "
                  + ", ".join(detail["sfx_review"]) + ". Listen to each; delete none, simply leave it out of fx.json.")
        if detail.get("sfx_missing"):
            print("No CC0 or author-released sound was found for: " + ", ".join(detail["sfx_missing"]) + ".")
        folder = rec.root / "sfx" / args.job_id
        music = sorted({j["job_id"] for j in _jobs(rec) if j["kind"] == "music" and j["imported"] and not _ended(j)})
        stems = (f"--stems {music[-1]}" if len(music) == 1 else
                 f"--stems <one of: {', '.join(music)}>" if music else None)
        print(f"Sounds are in {folder} with licences.json beside them. To use them, list each in fx.json "
              f'({{"ambience": [{{"path": "{folder}/<name>-1.wav", "at", "gain_db", "fin", "fout"}}], "foley": [...]}}), '
              + (f"then {PROG} cue --root {rec.root} --film <n> --scene <scene id> {stems} --fx fx.json; "
                 if stems else f"and once the scene's music job is imported ({PROG} job music), run "
                               f"{PROG} cue --root {rec.root} --film <n> --scene <scene id> --stems <music job id> --fx fx.json; ")
              + "cue refuses any sound whose record is not CC0 or author-released public domain.")


# ---------------------------------------------------------------- ElevenLabs takes
    if job["redo"]:
        _record_redo(rec, job, review)
        _import_quality(rec, job)
    elif job["kind"] == "narration" and job["target"] == AUDITION_TARGET and not _preset_audition(job):
        _audition_report(rec, job)
    elif job["kind"] == "narration":
        _import_advisory(rec, job)
        _import_quality(rec, job)


def _take_target(rec, plan, target: str):
    """(canonical target, [(key, scene)]): a film's plan scenes keyed by scene_id, or a reel's one
    take keyed by the reel target (its lines are the units)."""
    m = re.fullmatch(r"(film|reel)-0*([1-9][0-9]*)", target or "")
    if not m:
        raise Stop(f"unknown target {target!r}", "Pass film-NN (a planned film) or reel-N (a scripted reel)")
    n = int(m.group(2))
    if m.group(1) == "film":
        films = plan["plan"]["films"]
        if n > len(films):
            raise Stop(f"unknown target {target!r}: the plan has {len(films)} film(s)",
                       f"{PROG} status --root {rec.root}")
        return _film_target(n), [(sc["scene_id"], sc) for sc in films[n - 1]["scenes"]]
    t = f"reel-{n}"
    script = _reel_script(rec, n)
    if script is None:
        raise Stop(f"unknown target {target!r}: reel {n} has no script",
                   f"{PROG} reel {n} --root {rec.root} --script <file>")
    if _plan_event(rec, n)[1] is not None:  # R27: new narration would unbind planned shots
        raise Stop(f"{t} shots are already planned from narration "
                   f"{_plan_event(rec, n)[1]['narration_job_id']}; new narration would unbind them",
                   "Re-voicing a reel: supersede (never ran) or close (ran) every reel_clips batch, "
                   f"then {PROG} reel {n} --root {rec.root} --script <script>, import the new take, "
                   "a fresh --plan-shots and new batches (references/reel-recipe.md)")
    return t, [(t, _reel_scene(script, n))]


def _take_inputs(args, todo, lang) -> list:
    """Every scene's tagged script checked against the plan text, and its one take found."""
    scripts, audio = Path(args.scripts), Path(args.audio)
    for d, what in ((scripts, "--scripts"), (audio, "--audio")):
        if not d.is_dir():
            raise Stop(f"{what} {d} is not a folder", f"Pass {what} <folder>")
    rows = []
    for key, sc in todo:
        units = voice_units(sc, {"description": ""}, None, lang, CONTINUOUS)
        script = scripts / f"{key}.txt"
        if not script.is_file():
            raise Stop(f"no tagged script {script.name} for {key} in {scripts}",
                       "Write one tagged script per scene (references/earnalism-voice.md)")
        try:
            take.check_script(" ".join(u["text"] for u in units), script.read_text(encoding="utf-8"))
        except ValueError as e:
            raise Stop(f"script {script.name} rejected: {e}",
                       "Fix the tagged script so its words are exactly the book's, then regenerate "
                       "that scene's take from the fixed script")
        found = [audio / f"{key}{ext}" for ext in TAKE_AUDIO if (audio / f"{key}{ext}").is_file()]
        if len(found) != 1:
            raise Stop(f"{'no' if not found else 'more than one'} take for {key} in {audio} "
                       f"(expected {key}.mp3 or {key}.wav)",
                       "Download exactly one take per scene, named <scene_id>.mp3")
        rows.append({"key": key, "units": units, "script": script, "audio": found[0]})
    return rows


def cmd_import_take(args):
    """File an ElevenLabs narration job: one continuous take per scene, sliced per voice unit."""
    if getattr(args, "manifest", None):   # take manifest v2: several voices (eav.eleven_import)
        from eav import eleven_import
        return eleven_import.import_manifest(sys.modules[__name__], args)
    if getattr(args, "eleven_ledger", None) or getattr(args, "redo_of", None):
        raise Stop("--eleven-ledger and --redo-of go with --manifest <takes-plan.json>", "Pass --manifest, or drop them")
    rec = _record(args.root)
    plan = _plan(rec)
    lang = plan["language"]
    v4 = _v4_model(rec) if args.model != "eleven_v3" else None  # a bad voice.json never blocks the v3 route
    per_passage = args.engine == "elevenlabs" and v4 is not None and args.model == v4
    if args.model not in TAKE_ENGINES.get(args.engine, ()) and not per_passage:
        raise Stop(f"engine/model {args.engine}/{args.model} is not the approved narration engine",
                   "Use --engine elevenlabs --model eleven_v3, or the Eleven v4 model_id of the title's "
                   f"{VOICE_SETTINGS} (references/earnalism-voice.md)")
    if not re.fullmatch(r"[A-Za-z0-9]{8,64}", args.voice_id or "") or not (args.voice_name or "").strip():
        raise Stop("--voice-id must be the ElevenLabs voice id and --voice-name its name",
                   "Pass the owner-picked voice (references/earnalism-voice.md)")
    try:
        credits = budget._check_units(args.credits)
    except (ValueError, TypeError):
        raise Stop(f"--credits must be the credits the generations used (>= 0), got {args.credits!r}",
                   "Read them from the ElevenLabs usage and rerun")
    if per_passage:
        return _import_passages(args, rec, plan, lang, credits)
    if args.no_retime:
        raise Stop("--no-retime is for Eleven v4 passage takes (the one-take route slices the take, it never retimes it)",
                   "Drop --no-retime")
    target, todo = _take_target(rec, plan, args.target)
    waiting = [j["job_id"] for j in _jobs(rec) if j["kind"] == "narration" and j["target"] == target
               and (j["unfinished"] or (not j["imported"] and not _ended(j)))]
    if waiting:
        raise Stop(f"{target} has narration job(s) {', '.join(waiting)} built and not ended (or a "
                   "supersede/close under way); two narrations of one target would conflict",
                   f"{PROG} supersede <job_id> --root {rec.root} --reason \"<why it never ran>\" (or close "
                   "it with its actual units if it ran), then rerun import-take")
    rows = _take_inputs(args, todo, lang)
    job_id = args.job_id or f"narration-{args.engine}-{uuid.uuid4().hex[:8]}"
    if not SLUG.fullmatch(job_id) or any(j["job_id"] == job_id for j in _jobs(rec)):
        raise Stop(f"job id {job_id!r} is not new or not lowercase letters, digits and hyphens",
                   "Drop --job-id or pass a new one")
    wav_dest, job_dest = rec.root / "narration" / job_id, rec.root / "jobs" / job_id
    if wav_dest.exists() or job_dest.exists():
        raise Stop(f"{wav_dest} or {job_dest} already exists", "Drop --job-id or pass a new one")
    ledger = _ledger(rec, args)
    stage = Path(tempfile.mkdtemp(dir=rec.root, prefix=".take-"))
    try:
        (stage / "wav").mkdir()
        for sub in ("scripts", "takes"):
            (stage / "job" / sub).mkdir(parents=True)
        scenes_out = []
        for r in rows:
            try:
                info = take.slice_take(r["audio"], r["units"], stage / "wav")
            except (ValueError, subprocess.CalledProcessError) as e:
                raise Stop(f"take {r['audio'].name} not sliced: {e}",
                           "Check it is the complete downloaded take of that scene, then rerun")
            shutil.copy2(r["script"], stage / "job" / "scripts" / r["script"].name)
            shutil.copy2(r["audio"], stage / "job" / "takes" / r["audio"].name)
            scenes_out.append({"key": r["key"], "audio": f"jobs/{job_id}/takes/{r['audio'].name}",
                               "audio_sha256": sha256_file(r["audio"]),
                               "script": f"jobs/{job_id}/scripts/{r['script'].name}",
                               "script_sha256": sha256_file(r["script"]), **info})
        estimated = [k for sc in scenes_out for k in sc["estimated"]]
        files = {f"narration/{job_id}/{p.name}": sha256_file(p) for p in sorted((stage / "wav").iterdir())}
        for sc in scenes_out:
            for k in ("audio", "script"):
                path = stage / "job" / Path(sc[k]).relative_to(f"jobs/{job_id}")
                if sha256_file(path) != sc[f"{k}_sha256"]:
                    raise Stop(f"copy of {sc[k]} differs from its source", "Rerun import-take")
                files[sc[k]] = sc[f"{k}_sha256"]
        manifest = {"schema": TAKE_SCHEMA, "job_id": job_id, "target": target, "kind": "narration",
                    "engine": args.engine, "model": args.model, "voice_id": args.voice_id,
                    "voice_name": args.voice_name, "credits": credits, "voice_style": CONTINUOUS,
                    "method": "eav.take.slice_take", "estimated_boundaries": estimated,
                    "scenes": scenes_out, "files": files}
        _write_json(stage / "job" / "take-manifest.json", manifest)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    month = _month()
    edition_id = rec.data["source"].get("edition_id")
    here = Path(os.path.relpath(rec.root.resolve(), ledger.path.parent.resolve())).as_posix()
    try:  # 0 Colab CU: the ledger records the job; the credits stay on the job
        ledger.reserve(rec.data["title_slug"], month, 0, job_id, edition_id=edition_id,
                       root=here if edition_id else None)
    except (ValueError, budget.BudgetExceeded) as e:
        shutil.rmtree(stage, ignore_errors=True)
        raise Stop(f"take not filed: {e}", f"{PROG} status --root {rec.root}")
    snapshot = (list(rec.data["artifacts"]), list(rec.data["events"]))
    parents = {p: p.exists() for p in (wav_dest.parent, job_dest.parent)}
    try:  # all or nothing: files, record rows; the 0 CU entry is settled either way
        for p in parents:
            p.mkdir(parents=True, exist_ok=True)
        (stage / "wav").rename(wav_dest)
        (stage / "job").rename(job_dest)
        meta = {"job_id": job_id, "job_kind": "narration", "engine": args.engine, "model": args.model}
        rec.add_artifact(TAKE_JOB, job_dest / "take-manifest.json",
                         {**meta, "forecast_units": 0.0, "month": month,
                          "manifest": f"jobs/{job_id}/take-manifest.json"})
        rec.event("cli", "job_target", {"job_id": job_id, "target": target, "kind": "narration",
                                        "voice_style": dict(CONTINUOUS), "engine": args.engine,
                                        "model": args.model, "voice": args.voice_name,
                                        "voice_id": args.voice_id, "credits": credits,
                                        "estimated_boundaries": estimated})
        arts = [rec.add_artifact("narration", wav_dest / p.name, meta) for p in sorted(wav_dest.iterdir())]
        for sc in scenes_out:
            rec.add_artifact("take_audio", rec.root / sc["audio"], {**meta, "key": sc["key"]})
            rec.add_artifact("take_script", rec.root / sc["script"], {**meta, "key": sc["key"]})
        rec.event("import", "accepted", {"job_id": job_id, "kind": "narration", "actual_units": 0,
                                         "engine": args.engine, "credits": credits,
                                         "manifest_sha256": sha256_file(job_dest / "take-manifest.json"),
                                         "files": [a["path"] for a in arts],
                                         "estimated_boundaries": estimated})
    except BaseException:
        try:
            rec.rollback(snapshot)
        finally:
            for p in (wav_dest, job_dest, stage):
                shutil.rmtree(p, ignore_errors=True)
            for p, existed in parents.items():
                if not existed:
                    try:
                        p.rmdir()
                    except OSError:
                        pass
            ledger.settle(job_id, 0)
        raise
    ledger.settle(job_id, 0)
    shutil.rmtree(stage, ignore_errors=True)
    n_units = sum(len(r["units"]) for r in rows)
    print(f"Imported ElevenLabs narration job {job_id} for {target}: {len(rows)} take(s) "
          f"({args.model}, voice {args.voice_name}), {n_units} unit WAVs sliced sample-exactly, "
          f"{credits:g} credits recorded on the job, 0 Colab CU.")
    if estimated:
        print("Estimated joins (no usable silence; listen there): after " + ", ".join(estimated))


def _v4_model(rec):
    """The owner-chosen Eleven v4 model id from the title's voice settings (<root>/voice.json), or None.
    Nothing is assumed: without the file only eleven_v3 imports."""
    path = rec.root / VOICE_SETTINGS
    if not path.is_file():
        return None
    try:
        model = json.loads(path.read_text(encoding="utf-8")).get("model_id")
    except (ValueError, AttributeError):
        raise Stop(f"{path} is not a JSON object", f'Write {{"model_id": "<the Eleven v4 model id>"}} in {path}')
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,63}", model):
        raise Stop(f"{path} has no valid model_id", f'Write {{"model_id": "<the Eleven v4 model id>"}} in {path}')
    if model in TAKE_ENGINES["elevenlabs"]:
        raise Stop(f"{path} names {model}, the one-take route's model, as the Eleven v4 id",
                   f'Write the Eleven v4 model id in {path}; {model} is imported without voice.json')
    return model


def _passage_files(scripts: Path, audio: Path, key: str) -> list:
    """[(passage id, tagged script path, take path)] of one scene, numbered p01.. without a gap."""
    found = {}
    for p in scripts.glob(f"{key}-p*.txt"):
        m = re.fullmatch(re.escape(key) + r"-p(\d{2})\.txt", p.name)
        if m:
            found[int(m.group(1))] = p
    if not found:
        raise Stop(f"no passage scripts {key}-p01.txt ... for {key} in {scripts}",
                   f"{PROG} split-passages <film-NN> --root <dir> --out <dir>, tag each passage, generate one "
                   "take per passage")
    rows = []
    for n in range(1, max(found) + 1):
        pid = f"{key}-p{n:02d}"
        if n not in found:
            raise Stop(f"passage script {pid}.txt is missing (numbering must run p01.. without a gap)",
                       f"Add {pid}.txt and its take {pid}.mp3")
        takes = [audio / f"{pid}{ext}" for ext in TAKE_AUDIO if (audio / f"{pid}{ext}").is_file()]
        if len(takes) != 1:
            raise Stop(f"{'no' if not takes else 'more than one'} take for passage {pid} in {audio} "
                       f"(expected {pid}.mp3 or {pid}.wav)", "Download exactly one take per passage, named <passage id>.mp3")
        rows.append((pid, found[n], takes[0]))
    return rows


def _scene_text(sc, lang):
    """(text, heading texts): the scene's units joined by a space within a block and a blank line between
    blocks, so paragraph and heading boundaries survive for the passage cuts and seams."""
    parts, prev, headings = [], None, set()
    for block, text, _ in _segments(sc, lang, _style(CONTINUOUS)):
        if prev is not None:
            parts.append(" " if block is prev else "\n\n")
        parts.append(text)
        if block.get("kind") == "heading":
            headings.add(" ".join(text.split()))
        prev = block
    return "".join(parts), headings


def _import_passages(args, rec, plan, lang, credits):
    """Eleven v4: one take per passage of a scene. Each passage is retimed, then voicechecked (against the
    film's saved profile when present); a scene whose passages all pass is joined into
    film/film-NN/voice/<scene>.wav, the file `cue` reads. A scene with a failed passage is listed for redo and
    not joined; the other scenes of the call still are. Credits are recorded on every run."""
    target, todo = _take_target(rec, plan, args.target)
    if not target.startswith("film-"):
        raise Stop(f"{target} is a reel: passage narration builds film scene voice", "Pass film-NN")
    scripts, audio = Path(args.scripts), Path(args.audio)
    for d, what in ((scripts, "--scripts"), (audio, "--audio")):
        if not d.is_dir():
            raise Stop(f"{what} {d} is not a folder", f"Pass {what} <folder>")
    cps = args.cps
    if not cps or cps <= 0:
        raise Stop(f"--cps must be a positive number of characters per second, got {args.cps!r}", "Fix --cps and rerun")
    if args.scene:
        todo = [t for t in todo if t[0] == args.scene]
        if not todo:
            raise Stop(f"{args.scene} is not a scene of {target}", f"{PROG} status --root {rec.root}")
    else:  # the scenes whose first passage script is present
        todo = [t for t in todo if (scripts / f"{t[0]}-p01.txt").is_file()]
        if not todo:
            raise Stop(f"no <scene>-p01.txt passage script of {target} in {scripts}",
                       f"{PROG} split-passages {target} --root {rec.root} --out <dir>, tag the passages, "
                       "generate one take per passage")
    voice_dir = rec.root / "film" / target / "voice"
    work = voice_dir / "passages"
    scenes, blocked = [], []
    for key, sc in todo:
        wav = voice_dir / f"{key}.wav"
        if wav.is_file() and not (voice_dir / f"{key}.passages.json").is_file():
            if args.scene:
                raise Stop(f"{wav} was placed by hand (no {key}.passages.json); it is not overwritten",
                           "Move that file away if the passages should replace it")
            blocked.append(key)
            continue
        text, headings = _scene_text(sc, lang)
        rows = _passage_files(scripts, audio, key)
        try:
            plain = passages.check_passage_scripts(text, [r[1].read_text(encoding="utf-8") for r in rows])
        except ValueError as e:
            raise Stop(f"passage scripts of {key} rejected: {e}",
                       "Fix the tagged passage scripts (the words are exactly the book's) and regenerate only "
                       "the passages whose script changed")
        scenes.append({"key": key, "rows": rows, "plain": plain, "headings": headings})
    if not scenes:
        raise Stop(f"every requested scene has a hand-placed wav ({', '.join(blocked)}); none is overwritten",
                   "Move the wav away if the passages should replace it")
    work.mkdir(parents=True, exist_ok=True)
    for sub in ("scripts", "takes"):
        (work / sub).mkdir(exist_ok=True)
    retimed = []
    for sc in scenes:
        for (pid, script, take_path), plain in zip(sc["rows"], sc["plain"]):
            shutil.copy2(script, work / "scripts" / script.name)
            shutil.copy2(take_path, work / "takes" / take_path.name)
            dst = work / f"{pid}.wav"
            if args.no_retime:   # G3: an already-retimed (owner-endorsed) take keeps every pause as it is
                retime.retime(take_path, dst, [], [])
            else:   # pauses matched to the punctuation by position; unpunctuated breaths keep place and length
                x = retime.read(take_path)
                a, b = passages._bounds(x)
                pauses = retime.detect_pauses(take_path)
                span = (a / retime.SR, b / retime.SR)
                retime.retime(take_path, dst, retime.plan_pauses(plain, pauses, zlib.crc32(pid.encode()), bounds=span), [])
                cl_ = retime.clauses(plain)
                for r_ in retime.match_pauses(plain, pauses, span):   # I1: reported, never filled from a breath
                    if r_["pause"] is None:
                        print(f"Note {pid}: no pause near the {r_['kind']} ending «{' '.join(cl_[r_['clause']][0].split()[-3:])}» "
                              f"(about {r_['expected_s']:.2f} s into the take); none is inserted, no breath is stretched "
                              "into it: listen there")
            retimed.append((sc, pid, dst, len(plain.strip()), len(retime.read(dst)) / retime.SR))
    tdata = _load_transcripts(args.transcripts) if args.transcripts else None
    words = {}   # passage id -> (transcript of the downloaded take, untagged passage text)
    if tdata is not None:
        for sc in scenes:
            for (pid, _, take_path), plain in zip(sc["rows"], sc["plain"]):
                text = _transcript_for(tdata, pid, take_path)
                if text is not None:
                    words[pid] = (text, plain)
    expected, measured = passages.expected_durations([r[3] for r in retimed], [r[4] for r in retimed], cps)
    if args.profile:
        pf = Path(args.profile)
        try:
            prof = json.loads(pf.read_text())
        except (OSError, ValueError):
            raise Stop(f"{pf} is not a readable voicecheck profile", "Fix --profile and rerun")
    elif (work / "voicecheck-profile.json").is_file():  # a redo run keeps the film's profile (voicecheck rule)
        prof = json.loads((work / "voicecheck-profile.json").read_text())
    else:
        prof = voicecheck.profile([r[2] for r in retimed])
        (work / "voicecheck-profile.json").write_text(json.dumps(prof, indent=1))
    saved_prof = not args.profile
    all_pids = {pid for sc in scenes for pid, _, _ in sc["rows"]}
    accepts = _reasons(args.accept, "--accept")
    unknown = sorted(set(accepts) - all_pids)
    if unknown:
        raise Stop(f"--accept names {', '.join(unknown)}, which is not a passage of this run",
                   f"Name passage ids of this run: {', '.join(sorted(all_pids))}")
    tried = _passage_attempts(rec, target)
    takes_sha = {pid: sha256_file(tk) for sc in scenes for pid, _, tk in sc["rows"]}
    results = {}
    failed, prev, last_key, unchecked = {}, None, None, False
    held = []
    for (sc, pid, dst, _, _), exp in zip(retimed, expected):
        prev = prev if last_key == sc["key"] else None
        # the ElevenLabs-aware limits (owner ruling 2 Dec 2026) apply to ElevenLabs passages as they do to its manifest route;
        # Parler's strict limits would fail a v4 passage for a 4 LU swing it makes between passages
        eng = "elevenlabs" if args.engine == "elevenlabs" else "parler"
        res = _words_note(voicecheck.check(dst, exp, prof, prev, *words[pid], engine=eng) if pid in words
                          else voicecheck.check(dst, exp, prof, prev, engine=eng), tdata)
        unchecked = unchecked or bool(res.get("not_run"))
        if not measured and "duration" in res["failures"]:  # only a guessed rate: a warning, not a failure
            res["failures"] = [f for f in res["failures"] if f != "duration"]
            res["warnings"] = res.get("warnings", []) + ["duration"]
            res["pass"] = False if res["failures"] else (None if res.get("not_run") else True)
        res["expected_s"] = round(exp, 3)
        if res["failures"] and pid in accepts:   # the operator's recorded override: joined, never a pass
            res["accepted"] = {"reason": accepts[pid], "failures": res["failures"]}
            res["failures"], res["pass"] = [], None
        (work / f"{pid}.voicecheck.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
        results[pid] = res
        if res["failures"]:
            attempts = len(tried.get(pid, set()) | {takes_sha[pid]})
            res["attempt"] = attempts
            (work / f"{pid}.voicecheck.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
            note = f"attempt {attempts} of {MAX_PASSAGE_ATTEMPTS}"
            if attempts >= MAX_PASSAGE_ATTEMPTS:
                held.append(pid)
                note += ": HELD for the owner, do not regenerate"
            failed.setdefault(sc["key"], []).append(f"{pid} ({', '.join(res['failures'])}; {note})")
        prev, last_key = dst, sc["key"]
    if saved_prof and tdata is not None:   # only takes accepted in this run enter the saved profile's median
        acc = voicecheck.accepted_cers({k: v for k, v in results.items() if "words" in v["metrics"]})
        if acc:
            (work / "voicecheck-profile.json").write_text(json.dumps(voicecheck.with_words(prof, acc), indent=1))
    for pid, r in sorted(results.items()):
        for code, v in sorted((r.get("warning_values") or {}).items()):
            print(f"Voicecheck WARNING {pid}: {code} measured {v['measured']:g} against the uncalibrated limit "
                  f"{v['limit']:g}; listen. Not a redo until the limit is calibrated on accepted v4 takes.")
        if r.get("accepted"):
            print(f"Accepted by the operator (--accept): {pid} despite {', '.join(r['accepted']['failures'])}: "
                  f"{r['accepted']['reason']}")
    if any("words" in r.get("warnings", []) for r in results.values()):
        print("Word check WARNING: CER above the provisional ceiling "
              f"{voicecheck.WORDS_CEILING:g} (fewer than {voicecheck.WORDS_MIN_TAKES} accepted takes with a "
              "transcript, so no calibrated median yet); listen to the listed passage(s). Not a redo.")
    if unchecked:
        print("Word check NOT RUN for passage(s) without a matching Whisper transcript (--transcripts, "
              "templates/words_cell.py.txt); a passing take is not word-checked.")
    if not measured:
        print(f"Warning: fewer than {passages.MIN_RUN} passages, so the expected duration is only the --cps "
              f"{cps:g} estimate: a duration miss is a warning, not a failure.")
    voice_json = rec.root / VOICE_SETTINGS
    joined = [sc for sc in scenes if sc["key"] not in failed]
    # the credits of THIS run (a redo's: its regenerated passages), recorded first, whether or not anything joins
    rec.event("import", "passages_checked", {"target": target, "model": args.model, "voice_id": args.voice_id,
                                             "credits": credits, "scenes": [sc["key"] for sc in scenes],
                                             "joined": [sc["key"] for sc in joined], "failed": failed,
                                             "takes": takes_sha,
                                             "failed_passages": sorted(p for p, r in results.items() if r["failures"]),
                                             "accepted": {p: r["accepted"]["reason"] for p, r in results.items()
                                                          if r.get("accepted")},
                                             "retime": not args.no_retime,
                                             "skipped_hand_placed": blocked})
    if joined:
        stage = Path(tempfile.mkdtemp(dir=rec.root, prefix=".passages-"))
        try:
            manifests = {}
            for sc in joined:
                ids = [r[0] for r in sc["rows"]]
                seams = passages.seam_lengths(sc["plain"], ids, sc["headings"])
                info = passages.join_passages([work / f"{i}.wav" for i in ids], stage / f"{sc['key']}.wav", seams,
                                              lead_in_s=passages.LEAD_IN_S, tail_s=passages.TAIL_S)
                manifests[sc["key"]] = {
                    "schema": PASSAGES_SCHEMA, "scene": sc["key"], "target": target, "engine": args.engine,
                    "model": args.model, "voice_json_sha256": sha256_file(voice_json), "voice_id": args.voice_id,
                    "voice_name": args.voice_name, "credits": credits, "cps": cps,
                    "retime": "off: the takes were imported as already retimed (--no-retime)" if args.no_retime
                    else "pauses matched to punctuation by position (retime.match_pauses)",
                    "passages": [{"id": pid, "script": f"film/{target}/voice/passages/scripts/{script.name}",
                                  "script_sha256": sha256_file(script),
                                  "take": f"film/{target}/voice/passages/takes/{tk.name}",
                                  "take_sha256": sha256_file(tk), "retimed": f"film/{target}/voice/passages/{pid}.wav",
                                  "retimed_by_import": not args.no_retime,
                                  "retimed_sha256": sha256_file(work / f"{pid}.wav"),
                                  "voicecheck": f"film/{target}/voice/passages/{pid}.voicecheck.json",
                                  "plain": plain,
                                  **({"accepted": results[pid]["accepted"]} if results[pid].get("accepted") else {})}
                                 for (pid, script, tk), plain in zip(sc["rows"], sc["plain"])],
                    "join": info, "wav_sha256": sha256_file(stage / f"{sc['key']}.wav")}
            voice_dir.mkdir(parents=True, exist_ok=True)
            snapshot = (list(rec.data["artifacts"]), list(rec.data["events"]))
            try:
                for sc in joined:
                    k = sc["key"]
                    _write_json(voice_dir / f"{k}.passages.json", manifests[k])
                    os.replace(stage / f"{k}.wav", voice_dir / f"{k}.wav")
                    meta = {"model": args.model, "passages": len(sc["rows"]), "voice_id": args.voice_id}
                    rec.add_artifact("scene_voice", voice_dir / f"{k}.wav", meta)
                    rec.add_artifact("passage_manifest", voice_dir / f"{k}.passages.json", meta)
                rec.event("import", "passages_joined", {"target": target, "engine": args.engine, "model": args.model,
                                                        "voice_id": args.voice_id, "retime": not args.no_retime,
                                                        "scenes": [sc["key"] for sc in joined],
                                                        "passages": sum(len(sc["rows"]) for sc in joined)})
            except BaseException:
                rec.rollback(snapshot)
                raise
        finally:
            shutil.rmtree(stage, ignore_errors=True)
    n = sum(len(sc["rows"]) for sc in joined)
    if joined:
        print(f"Imported {n} passage take(s) of {len(joined)} scene(s) for {target} ({args.model}, voice "
              f"{args.voice_name}): each " + ("kept as retimed (--no-retime, recorded)" if args.no_retime else "retimed")
              + f" and voicechecked, joined by {round(passages.XF_S * 1000)} ms "
              f"crossfades over room tone with a {passages.LEAD_IN_S:g} s lead-in and a {passages.TAIL_S:g} s tail "
              f"into {voice_dir}/<scene>.wav. Next: {PROG} scene-timing --root {rec.root} --film {int(target[5:])} "
              "--scene <ID> (the measured clause timing for plan-shots)")
    print(f"{credits:g} credits recorded for this run.")
    if blocked:
        print(f"Skipped (a hand-placed wav is never overwritten): {', '.join(blocked)}")
    if held:
        listing = "; ".join(f"{k}: {', '.join(v)}" for k, v in failed.items())
        raise Stop(f"passage(s) {', '.join(held)} failed voicecheck on {MAX_PASSAGE_ATTEMPTS} different takes: "
                   f"{listing}. Those scenes were not joined; no further take is generated",
                   "Stop regenerating and ask the owner: listen to the take and the voicecheck.json values, then "
                   f"either rerun the same import-take call with --accept <passage id>=\"<the owner's reason>\" "
                   "(recorded in the passage manifest) or change the passage's tagged script")
    if failed:
        listing = "; ".join(f"{k}: {', '.join(v)}" for k, v in failed.items())
        raise Stop(f"passage(s) failed voicecheck and are listed for redo: {listing}. Those scenes were not joined",
                   "Regenerate only those passages from the same tagged scripts, download each over its old "
                   "<passage id>.mp3 and rerun the same import-take call with --credits of that regeneration only "
                   f"(the profile {work / 'voicecheck-profile.json'} is reused)")


MAX_PASSAGE_ATTEMPTS = 3   # failed takes of one passage before the tool stops asking for regeneration


def _passage_attempts(rec, target) -> dict:
    """{passage id: {sha256 of each different take that failed voicecheck}} from the passages_checked events."""
    out = {}
    for e in rec.data["events"]:
        d = e["detail"]
        if e["stage"] == "import" and e["result"] == "passages_checked" and d.get("target") == target:
            for pid in d.get("failed_passages") or []:
                if (d.get("takes") or {}).get(pid):
                    out.setdefault(pid, set()).add(d["takes"][pid])
    return out


def cmd_split_passages(args):
    """Write the untagged passage scripts <scene>-p<NN>.txt (15-30 s, cut at sentence or paragraph ends)."""
    rec = _record(args.root)
    plan = _plan(rec)
    target, todo = _take_target(rec, plan, args.target)
    if not target.startswith("film-"):
        raise Stop(f"{target} is a reel: passages are for film scenes", "Pass film-NN")
    out = Path(args.out)
    files = {}
    for key, sc in todo:
        text, _ = _scene_text(sc, plan["language"])
        for n, p in enumerate(passages.split_passages(text, cps=args.cps), 1):
            files[out / f"{key}-p{n:02d}.txt"] = p.strip()
    clash = [p.name for p in files if p.exists()]
    if clash:
        raise Stop(f"{', '.join(clash[:3])} already exist in {out}; tagged scripts are never overwritten",
                   "Pass an empty --out folder")
    out.mkdir(parents=True, exist_ok=True)
    for path, text in files.items():
        path.write_text(text + "\n", encoding="utf-8")
    print(f"Wrote {len(files)} passage script(s) for {target} to {out} (about 15-30 s each at {args.cps:g} "
          f"characters/s). Next: tag each (references/earnalism-voice.md), generate one take per passage, "
          f"import-take {target} ...")


def _exchange_job(rec, job_id):
    """A pending narration/stills/music job the exchange may still serve."""
    job = next((j for j in _jobs(rec) if j["job_id"] == job_id), None)
    if job is None:
        raise Stop(f"unknown job {job_id}", f"{PROG} status --root {rec.root}")
    if job["kind"] not in exchange.KINDS:
        raise Stop(f"{job['kind']} jobs have their own Colab route (the Wan batch builder), not the "
                   "R2 exchange", f"{PROG} status --root {rec.root}")
    if job["imported"]:
        raise Stop(f"job {job_id} is already imported", f"{PROG} status --root {rec.root}")
    if _ended(job) or job["unfinished"]:
        raise Stop(f"job {job_id} is superseded or closed (or that is under way); the exchange never "
                   "serves it", f"{PROG} status --root {rec.root}")
    return job


def _r2_target(args):
    account = args.account or os.environ.get("EAV_R2_ACCOUNT", "")
    bucket = args.bucket or os.environ.get("EAV_R2_BUCKET", "")
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    try:
        exchange.endpoint(account, bucket)
    except exchange.ExchangeError as e:
        raise Stop(str(e), "Pass --account and --bucket (or set EAV_R2_ACCOUNT / EAV_R2_BUCKET)")
    if not token:
        raise Stop("CLOUDFLARE_API_TOKEN is not set",
                   "Export CLOUDFLARE_API_TOKEN (where the egress proxy injects the real token, any "
                   "placeholder value works); never paste a token into a file or the record")
    return account, bucket, token


def cmd_exchange_stage(args):
    """Upload inputs.zip and print the presign requests, or (--signed) write exchange.json."""
    rec = _record(args.root)
    if _exchange_events(rec, args.job_id, "modal_submitted") or _on_modal(rec, args.job_id) \
            or modal_requests.request_path(rec.root, args.job_id).is_file():
        raise Stop(f"job {args.job_id} was requested on Modal (a request file, a move to Modal or a Modal run); "
                   "staging it for Colab too could run it twice. Nothing was uploaded or staged.",
                   f"Fetch it once its request is done: {PROG} modal-fetch {args.job_id} --root {rec.root}; or "
                   f"{PROG} status --root {rec.root}")
    known = next((j for j in _jobs(rec) if j["job_id"] == args.job_id), None)
    if known is None or not (_ended(known) or known["unfinished"]):   # superseded/closed keep their own refusal
        _refuse_done(rec, _ledger(rec, args), args.job_id, known["kind"] if known else "<kind>")   # before any upload
    job = _exchange_job(rec, args.job_id)
    title, job_id = rec.data["title_slug"], job["job_id"]
    zip_path = job["inputs_zip"]
    zip_sha, zip_bytes = sha256_file(zip_path), zip_path.stat().st_size
    if zip_sha != _json(job["manifest"]).get("inputs_sha256"):
        raise Stop(f"{zip_path} differs from its build manifest", "Report this; never rebuild to get past it")
    if not args.signed:
        account, bucket, token = _r2_target(args)
        k = exchange.key(title, job_id, exchange.INPUTS)
        try:
            exchange.cloudflare_upload(account, bucket, k, zip_path, exchange.INPUT_TYPE, token)
        except exchange.ExchangeError as e:
            raise Stop(f"exchange not staged: {e}", "Check the account, bucket and token, then rerun")
        rec.event("job", "exchange_uploaded", {"job_id": job_id, "key": k, "sha256": zip_sha,
                                               "bytes": zip_bytes})
        print(f"Uploaded {zip_path.name} ({zip_bytes} bytes, sha256 {zip_sha}) to R2 key {k}.")
        print("Sign these two requests with Maison where the R2 credentials live (Render one-off job), "
              "and save both printed JSON lines to one file outside the repository:")
        for req in exchange.presign_requests(title, job_id):
            print("  " + exchange.presign_command(req))
        return
    uploads = [e for e in _exchange_events(rec, job_id, "exchange_uploaded")
               if e["detail"].get("sha256") == zip_sha]
    if not uploads:
        raise Stop(f"inputs.zip of {job_id} has not been uploaded to the exchange",
                   f"{PROG} exchange-stage {job_id} --root {rec.root} --account <id> --bucket <name>")
    try:
        rows = exchange.parse_signed(Path(args.signed).read_text(encoding="utf-8"))
        checked = exchange.check_signed(rows, title, job_id)
    except exchange.ExchangeError as e:
        raise Stop(f"exchange not staged: {e}", "Re-run the two presign_colab_exchange commands and pass "
                   "their exact output with --signed")
    doc = exchange.exchange_document(title, job_id, checked, zip_sha, zip_bytes)
    path = job["notebook"].parent / exchange.FILENAME
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    # Keys and expiry only: the URLs are capabilities and never enter record.json.
    rec.event("job", "exchange_staged", {"job_id": job_id, "inputs_key": checked["inputs_key"],
                                         "outputs_key": checked["outputs_key"],
                                         "inputs_sha256": zip_sha, "expires_at": doc["expires_at"]})
    print(f"Wrote {path} (gitignored; URLs expire {doc['expires_at']}). Put it next to the notebook in "
          "the job's Drive folder; never commit or paste it.")


def cmd_exchange_collect(args):
    """Download outputs.tar, safe-extract it inside the title root, then the normal import."""
    rec = _record(args.root)
    job = _exchange_job(rec, args.job_id)
    staged = _exchange_events(rec, job["job_id"], "exchange_staged")
    if not staged:
        raise Stop(f"job {job['job_id']} has no staged R2 exchange",
                   f"{PROG} exchange-stage {job['job_id']} --root {rec.root} --account <id> --bucket <name>")
    account, bucket, token = _r2_target(args)
    k = staged[-1]["detail"]["outputs_key"]
    ledger = _ledger(rec, args)
    _require_reservation(ledger, job["job_id"], rec)
    work = Path(tempfile.mkdtemp(dir=rec.root, prefix=".exchange-"))
    try:
        tar_path = work / exchange.OUTPUTS
        try:
            exchange.cloudflare_download(account, bucket, k, tar_path, token, exchange.MAX_OUTPUT_BYTES)
            tar_sha = sha256_file(tar_path)
            names = exchange.safe_extract(tar_path, work / "outputs")
        except exchange.ExchangeError as e:
            raise Stop(f"Import held: {e}. Nothing was imported; the reservation stays open.",
                       f"Check the notebook printed a 2xx upload, then rerun {PROG} exchange-collect "
                       f"{job['job_id']} ...; never rebuild or rerun the job to get past it.", code=4)
        try:
            arts = importer.import_job(rec, {kk: job[kk] for kk in ("job_id", "kind", "notebook",
                                                                    "inputs_zip", "manifest")},
                                       work / "outputs", ledger, args.units)
        except importer.ImportHeld as e:
            raise Stop(f"Import held: {e}. Nothing was imported; the reservation stays open.",
                       f"If the run ended INCOMPLETE or its outputs are wrong: {PROG} close "
                       f"{job['job_id']} --root {rec.root} --units <CU shown in Colab> --reason "
                       '"<what happened>"; never rebuild or rerun the job to get past it.', code=4)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    rec.event("job", "exchange_collected", {"job_id": job["job_id"], "outputs_key": k,
                                            "outputs_tar_sha256": tar_sha, "members": sorted(names)})
    print(f"Collected {k} (sha256 {tar_sha}) and imported {len(arts)} verified file(s) from "
          f"{job['kind']} job {job['job_id']}; settled {args.units:g} CU.")
    if job["kind"] == "edit":   # the same check `import` runs: a collected edit candidate is never left unchecked
        _print_import_check(rec, job)


# ---------------------------------------------------------------- Modal bills (references/modal-route.md)
def cmd_plan_month(args):
    """eav plan-month --month YYYY-MM --rates rates.json [--demand FILE] [--pick SLUG ...] [--forecast SLUG=USD ...]
    [--json]: Modal spend against the month cap, ElevenLabs credits free, and whether the film tier should wait.
    Read-only, exit 0 always when it can report; the ledger reserve stays the only enforcer."""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", args.month or ""):
        raise ValueError(f"--month must be YYYY-MM, not {args.month!r}")
    rates_path = Path(args.rates).resolve()
    rates = _json(rates_path)
    av = rates_path.parent
    ledger = budget.Ledger(Path(args.ledger) if args.ledger else av / "allowance-ledger.json")
    est = eleven.status(Path(args.eleven_ledger) if args.eleven_ledger else av / "elevenlabs-ledger.json")
    demand = _json(args.demand) if args.demand else None
    forecasts = {}
    for item in args.forecast or []:
        slug, sep, usd = item.partition("=")
        try:
            forecasts[slug] = float(usd)
        except ValueError:
            sep = ""
        if not slug or not sep or not math.isfinite(forecasts[slug]) or forecasts[slug] < 0:
            raise ValueError(f"--forecast must be SLUG=USD with USD a number of at least 0, not {item!r}")
    today = datetime.strptime(args.today, "%Y-%m-%d").date() if args.today else datetime.now(timezone.utc).date()
    plan = monthplan.build(rates, ledger, est, args.month, today, demand=demand, picks=tuple(args.pick or ()),
                           forecasts=forecasts, known_slugs=budget.known_title_slugs(av))
    print(json.dumps(plan, indent=2, ensure_ascii=False) if args.json else monthplan.format_text(plan))


def cmd_modal_reconcile(args):
    """Record the real Modal bill of a month (the US$ Modal's usage page shows); the cap then uses it plus the
    estimates of Modal jobs settled after it plus the forecasts of every open Modal job."""
    rec = _record(args.root)
    ledger = _ledger(rec, args)   # the pinned, shared ledger: its bills file is <ledger>.modal-bills.json
    rates = _json(args.rates) if args.rates else None
    try:
        cap = f"US${budget.modal_month_cap(rates):.2f}" if rates else \
            f"US${_modal_caps(args, ledger, rec.data['title_slug'])['month']:.2f}"
    except ValueError as e:
        if rates:
            raise Stop(f"nothing was recorded: {e}", "Fix modal_month_cap_usd in rates.json, or rerun without --rates")
        cap = "(cap: modal_month_cap_usd of rates.json)"
    estimates = ledger.modal_spent(args.month)   # raises on an unreadable bills file, before anything is written
    ledger.record_modal_bill(args.month, args.usd, f"modal-reconcile from {rec.data['title_slug']}")
    rec.event("job", "modal_reconciled", {"month": args.month, "usd": round(args.usd, 6)})
    spent = ledger.modal_spent(args.month)
    print(f"Recorded the Modal bill for {args.month}: US${args.usd:.2f} (in {ledger.bills_path}). The cap now counts "
          f"US${spent:.2f} of {cap} for {args.month} (this bill, the "
          "estimates of jobs settled after it and every open forecast)" + f"; before it the cap counted US${estimates:.2f}.")


def _preset_audition(job) -> bool:
    """This branch's storyteller preset audition (`job narration --audition`: variants of one voice), not main's
    Bengali casting audition (`audition`): both use the audition target."""
    try:
        with zipfile.ZipFile(job["inputs_zip"]) as z:
            return "variants" in (json.loads(z.read("job.json")).get("audition") or {})
    except (OSError, KeyError, ValueError, TypeError, zipfile.BadZipFile):
        return False


def _redo_review(rec, job, folder: Path) -> dict:
    """Before a redo job is imported: the truncation check of each new take in its source job's
    context (the median of every unit of the source job or chunk group, with the takes in use now
    and this job's new ones). unit_key -> {seconds, suspect (the suspect row or None)}. A missing
    new take is left to the import (which holds); a missing source take stops here, so nothing is
    imported without the check."""
    redo = job["redo"]
    src = next((j for j in _jobs(rec) if j["job_id"] == redo["source_job_id"]), None)
    logical = _source_logical(rec, src) if src is not None else None
    if logical is None:
        raise Stop(f"redo job {job['job_id']}: its source job {redo['source_job_id']} is not on record",
                   f"{PROG} status --root {rec.root}")
    members = logical["chunks"] if src["job_id"] in _chunk_ids(logical) else [src]
    new = {k: folder / f"{k}.wav" for k in redo["unit_keys"]}
    if not all(p.is_file() for p in new.values()):
        return None  # the import holds: the outputs miss a job item
    try:
        units = []
        for m in members:
            with zipfile.ZipFile(m["inputs_zip"]) as z:
                units += json.loads(z.read("job.json"))["units"]
        dirs = [rec.root / "narration" / m["job_id"] for m in members]
        takes = {k: rec.root / d["path"] for k, d in _replacements(rec, logical).items()}
        voices = _voices(rec, logical)
        if voices:  # the new takes' own segment report (in the downloaded manifest)
            with zipfile.ZipFile(job["inputs_zip"]) as z:
                rows = json.loads(z.read("job.json"))["units"]
            try:
                report = importer.segment_seconds_of(rows, _json(folder / "manifest.json")) or {}
            except (OSError, ValueError):
                report = {}  # the import itself holds a malformed report
            for k in new:
                if k in voices:
                    voices[k] = {**voices[k], "segment_seconds": report.get(k)}
        suspects = {}
        for s_ in qc.narration_suspects(units, film.Takes(dirs if len(dirs) > 1 else dirs[0],
                                                          {**takes, **new}), voices):
            suspects.setdefault(s_["unit_key"], s_)
        seconds = {k: qc._duration(p) for k, p in new.items()}
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as e:
        raise Stop(f"Import held: the truncation check of redo job {job['job_id']} could not run ({e}); "
                   "it needs the source job's imported takes. Nothing was imported; the reservation "
                   "stays open.", f"Restore the imported narration of {redo['source_job_id']} under "
                   f"{rec.root / 'narration'}, then rerun {PROG} import {job['job_id']} ...", code=4)
    return {k: {"seconds": round(seconds[k], 3), "suspect": suspects.get(k)} for k in new}


def _record_redo(rec, job, review):
    """After a redo job's import: record each new take that passed as its unit's take
    (narration/unit_replaced), and each that is still suspect (narration/unit_redo_suspect; the
    unit keeps the take it had and stays flagged until the owner accepts it or redoes it again)."""
    redo = job["redo"]
    if review is None:
        review = _redo_review(rec, job, rec.root / "narration" / job["job_id"])
    src = next(j for j in _jobs(rec) if j["job_id"] == redo["source_job_id"])
    logical = _source_logical(rec, src)
    before = _replacements(rec, logical)
    for k in redo["unit_keys"]:
        path = rec.root / "narration" / job["job_id"] / f"{k}.wav"
        original = rec.root / "narration" / src["job_id"] / f"{k}.wav"
        prev = rec.root / before[k]["path"] if k in before else original
        detail = {"job_id": job["job_id"], "source_job_id": src["job_id"], "unit_key": k,
                  "path": _rel(rec, path), "sha256": sha256_file(path),
                  "seconds": review[k]["seconds"],
                  "original_path": _rel(rec, original),
                  "original_sha256": sha256_file(original) if original.is_file() else None,
                  "previous_path": _rel(rec, prev)}
        if review[k]["suspect"] is None:
            rec.event("narration", "unit_replaced", detail)
            print(f"Unit {k}: the redone take ({review[k]['seconds']:.2f} s) passed the truncation "
                  f"check and now supplies {k} to {_used(logical)} in film, bundle-audio and "
                  f"preview (in place of {detail['previous_path']}, kept on disk; revert: {PROG} "
                  f"retire {job['job_id']} --root {rec.root} --reason \"<why>\").")
        else:
            rec.event("narration", "unit_redo_suspect", {**detail, "suspect": review[k]["suspect"]})
            _print_suspects([review[k]["suspect"]], f"Unit {k}: the redone take is itself suspect")
            print(f"  {k} keeps {detail['previous_path']} and stays flagged: listen, then "
                  f"--accept-qc {k} or redo it again (--redo-units {src['job_id']}:{k}).")
    if any(review[k]["suspect"] is None for k in redo["unit_keys"]):
        print(f"Films assembled before this are no longer current: re-assemble, qc, then bundle-audio.")


def _import_advisory(rec, job):
    """Advisory only (the import stands): list the job's suspect_truncated narration units."""
    try:
        with zipfile.ZipFile(job["inputs_zip"]) as z:
            units = json.loads(z.read("job.json"))["units"]
        suspects = qc.narration_suspects(units, rec.root / "narration" / job["job_id"],
                                         _voices(rec, job))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as e:
        print(f"Truncation check not run for {job['job_id']} ({e}); eav qc, film and bundle-audio run it.")
        return
    if suspects:
        _print_suspects(suspects, f"Import {job['job_id']} (advisory; film and bundle-audio refuse "
                        "them until --accept-qc names them)")
    else:
        print(f"No suspect_truncated narration unit in {job['job_id']}.")
    try:
        long_ = qc.overlong_suspects(qc.overlong_rows(units, rec.root / "narration" / job["job_id"],
                                                      _voices(rec, job)))
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as e:
        print(f"Overlong check not run for {job['job_id']} ({e}).")
        return
    if long_:  # repeated, babbled or stalled takes: redo them with job narration --redo-units
        print(f"Import {job['job_id']} (advisory): {len(long_)} narration unit(s) suspect_overlong "
              "(listen to each; redo with job narration --redo-units):")
        for r in long_:
            print(f"  {r['unit_key']}" + (f" [{r['voice']}]" if r.get("voice") else "")
                  + f": {'; '.join(r['reasons'])}")


def _section_s_ids(data) -> set:
    """Job ids the record's durable evidence ties to the section S exception: the run register, an artifact's
    meta or an event's detail carrying the section S authority hash. Read only."""
    auth = colab_jobs._SECTION_S_AUTHORITY
    ids = set()
    register = data.get("section_s_run")
    for run in (register.get("runs") if isinstance(register, dict) and isinstance(register.get("runs"), list) else []):
        if isinstance(run, dict) and isinstance(run.get("job_id"), str):
            ids.add(run["job_id"])
    for a in data.get("artifacts", []):
        meta = a.get("meta") or {}
        if isinstance(meta, dict) and meta.get("section_s_authority") == auth and isinstance(meta.get("job_id"), str):
            ids.add(meta["job_id"])
    for e in data.get("events", []):
        d = e.get("detail") or {}
        if isinstance(d, dict) and isinstance(d.get("job_id"), str) \
                and (d.get("authority_sha256") == auth or d.get("section_s_authority") == auth):
            ids.add(d["job_id"])
    return ids


def _is_section_s_job(rec, job) -> bool:
    """True when the job is the one-time section S job: its job.json or build manifest carries "section_s", or the
    record's register / authority marks its id. An ordinary job is False and nothing else is read."""
    if job["job_id"] in _section_s_ids(rec.data):
        return True
    if "section_s" in _job_json(job):
        return True
    try:
        manifest = _json(job["manifest"]) if job.get("manifest") else {}
    except (OSError, ValueError):
        manifest = {}
    return isinstance(manifest, dict) and "section_s" in manifest


def _section_s_run_of(rec, job_id):
    """(register, this job's run) read through colab_jobs; Stop when the register cannot be read or does not know it."""
    try:
        register, run = colab_jobs._section_s_registered_job(rec, job_id)
    except ValueError as e:
        raise Stop(f"job {job_id} is a section S job and its run register cannot be read: {e}. Nothing was requested.",
                   "Hold for the owner: never run a section S job without its register")
    if run is None:
        raise Stop(f"job {job_id} carries section S but the record's run register has no entry for it. Nothing was "
                   "requested.", "Hold for the owner: never run a section S job without its register")
    return register, run


def _section_s_recheck_void(rec, register, ledger):
    """R4-02: at request time the void under the RunPod replacement is still what it was when it was recorded. The
    register's own check (colab_jobs._section_s_void_evidence: outcome file, dispatch event, folder, progress and the
    pinned ledger entry) is called as it is, under the ledger lock, while the voided job has no close event (that
    check refuses a closed job by design). Once the voided job was closed (only at zero units, see _end_job) the
    narrowest check left is made here from the pinned ledger: its one entry is reserved, or settled at exactly 0."""
    void = register["runs"][0]
    try:
        pinned = colab_jobs._section_s_void_ledger(rec, ledger)
        with pinned.locked():
            if any(e.get("stage") == "job" and e.get("result") in ("closing", "closed")
                   and (e.get("detail") or {}).get("job_id") == void["job_id"] for e in rec.data.get("events", [])):
                entries = [e for e in pinned._load() if e.get("job_id") == void["job_id"]]
                if (len(entries) != 1 or entries[0].get("state") not in ("reserved", "settled")
                        or (entries[0]["state"] == "settled" and entries[0].get("units") != 0)):
                    raise ValueError("the voided job has no ledger entry, or a positive or unknown settlement")
            else:
                prior = next((p for p in colab_jobs._section_s_prior_jobs(rec) if p["job_id"] == void["job_id"]), None)
                if prior is None:
                    raise ValueError("the voided job's built packet is not found")
                colab_jobs._section_s_void_evidence(rec, prior, void.get("dispatcher"), void.get("void_evidence"),
                                                    pinned)
    except (ValueError, OSError, KeyError, TypeError) as e:
        raise Stop(f"the void under section S job {register['runs'][-1]['job_id']} no longer verifies against the "
                   f"pinned ledger: {e}. Nothing was requested.",
                   "Hold for the owner: a void contradicted by the ledger is never repaired in code")


def _section_s_run_gate(rec, job_id, backend, stage, ledger=None):
    """The section S exception CHECK of modal-request ("request") and modal-run ("run"; "dry" = its --dry-run):
    Modal is refused outright; RunPod only for THIS job id as the register's runpod run, with its packet verified
    and the run in state built ("request", "dry") or attempt_started ("run", set by modal-request). Nothing is
    marked here; modal-request marks the run after it wrote the request under a temporary name and before that file
    is renamed into place (_section_s_mark_started). At "request" the void evidence is re-checked (R4-02)."""
    register, run = _section_s_run_of(rec, job_id)
    if backend != "runpod":
        raise Stop(f"job {job_id} is the section S job: Modal is never used for it (only the RunPod fallback after "
                   "the recorded void). Nothing was requested.", "Hold for the owner: section S has one generation run")
    if run["route"] != "runpod":
        raise Stop(f"job {job_id} is the section S Colab run, not the RunPod replacement; it is not run on RunPod. "
                   "Nothing was requested.", "Hold for the owner: the Colab run is dispatched from Colab only")
    want = "attempt_started" if stage == "run" else "built"
    if run["state"] != want:
        raise Stop(f"job {job_id} is the section S RunPod run in state {run['state']}, not {want}; its one attempt is "
                   "not available again. Nothing was requested.", "Hold for the owner: never rerun or redispatch section S")
    try:
        colab_jobs._section_s_packet(rec, run)
    except ValueError as e:
        raise Stop(f"section S packet of {job_id} does not verify: {e}. Nothing was requested.",
                   "Never run a bundle that changed since it was built")
    if stage == "request":   # R4-02: the void is checked again against the pinned ledger, not only at its recording
        if len(register["runs"]) < 2 or register["runs"][0]["state"] != "void":
            raise Stop(f"job {job_id} is the section S RunPod run but the register holds no void run before it. Nothing "
                       "was requested.", "Hold for the owner: section S has one generation run")
        _section_s_recheck_void(rec, register, ledger)


def _section_s_refuse_contacted(rec, job, req_path):
    """R4-08: the run stage refuses a section S request whose provider was already contacted: the one run was
    already started. Ordinary jobs and requests without a contact time are not touched."""
    if not req_path.is_file() or not _is_section_s_job(rec, job):
        return
    contacted = modal_requests.read_request(req_path).get("modal_contacted_at")
    if contacted:
        raise Stop(f"section S job {job['job_id']} already contacted its provider at {contacted}: its one run was "
                   "already started and is never started again. Nothing was run.",
                   "Hold for the owner: reconcile the run by hand (modal-fetch, then import or close)")


def _section_s_mark_started(root, job_id):
    """The one mark of the exception, made by modal-request as its last step before the request file is written."""
    try:
        marked = colab_jobs.mark_section_s_attempt_started(
            Record.load(root), job_id, f"eav modal-request --backend runpod {job_id}")
    except ValueError as e:
        raise Stop(f"section S attempt of {job_id} was not marked started: {e}. Nothing was requested.",
                   "Hold for the owner: never start section S without its register mark")
    if marked is not True:
        raise Stop(f"section S attempt of {job_id} was not marked started. Nothing was requested.",
                   "Hold for the owner: never start section S without its register mark")


_VOID_CONFIRMATION = "POST_REQUEST_ASSIGNMENT_LIST_EMPTY"
_VOID_FLAGS = ("gpu_allocated", "model_loaded", "generation_started", "attempt_marker_possible")
_VOID_ATTEMPT_GAP_S, _VOID_LISTING_DELAY_S, _VOID_CLOSE_DELAY_S = 210, 30, 60


def _void_refuse(why):
    return Stop(f"section S void refused: {why}. Nothing was recorded, settled or started.",
                "Hold for the owner: the one run is not released without the six confirmed no-GPU attempts")


def _void_time(value, what):
    from datetime import datetime, timedelta
    try:
        at = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise _void_refuse(f"{what} has no readable time") from None
    if at.utcoffset() != timedelta(0):
        raise _void_refuse(f"{what} is not a UTC time")
    return at


def _client_sha256() -> str:
    """The sha256 of the allocation client integrated in this tree, read at run time."""
    import hashlib
    path = Path(__file__).resolve().parent.parent / "scripts" / "colab_cli_job.py"
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as e:
        raise _void_refuse(f"the allocation client {path.name} cannot be read ({e})") from None


def _void_events(rec, job_id, result):
    return [e.get("detail") or {} for e in rec.data.get("events", [])
            if e.get("stage") == "job" and e.get("result") == result and (e.get("detail") or {}).get("job_id") == job_id]


def _section_s_void_proof(rec, job_id, outcome_rel):
    """Everything the void needs that colab_jobs._section_s_void_evidence does not check: the client's start, six
    allocation attempts and the closing listing, read from the Record's events (each attempt: started_at <=
    request_ended_at <= at, the listing at least 30 s after the request ended, 210 s between one confirmation and the
    next request, the closing listing 60 s after the sixth), and the outcome file's agreement with them (start_id,
    client_sha256, closing_observation time and hash, and per attempt the three times and the evidence hash). Read
    only. Returns (dispatcher, evidence ref). The register state, the ledger entry, the dispatch mark, the
    outcome file's own fields, the folder and the closed/imported/runtime evidence stay with the register's own check."""
    from datetime import timedelta
    from eav import colab_jobs as jobs
    import hashlib
    import re
    authority = jobs._SECTION_S_AUTHORITY
    if _void_events(rec, job_id, "section_s_void"):
        raise _void_refuse("this job is already voided")
    starts = _void_events(rec, job_id, "section_s_colab_start")
    if len(starts) != 1:
        raise _void_refuse(f"the job needs exactly one section_s_colab_start event, found {len(starts)}")
    start = starts[0]
    if start.get("route") != "colab" or start.get("allocation_only") is not True:
        raise _void_refuse("the start event is not an allocation-only Colab start")
    if start.get("client_sha256") != _client_sha256():
        raise _void_refuse("the start event names an allocation client that is not the one integrated in this tree "
                           "(client_sha256 differs)")
    start_id = start.get("start_id")
    if not isinstance(start_id, str) or not start_id:
        raise _void_refuse("the start event has no start_id")
    dispatches = _void_events(rec, job_id, "section_s_dispatch")
    if len(dispatches) != 1:
        raise _void_refuse("the job needs exactly one section_s_dispatch mark")
    dispatcher = dispatches[0].get("dispatcher")
    identity = {k: start.get(k) for k in ("job_id", "authority_sha256", "input_zip_sha256", "dispatcher", "route",
                                           "allocation_only", "client_sha256", "start_id")}
    if identity["authority_sha256"] != authority or not isinstance(dispatcher, str) or not dispatcher.strip():
        raise _void_refuse("the start event's authority or dispatcher is missing or not this authority's")
    if any(dispatches[0].get(k) != identity[k] for k in ("job_id", "authority_sha256", "input_zip_sha256",
                                                          "dispatcher", "route", "allocation_only")):
        raise _void_refuse("the dispatch mark and the start event disagree on the job, authority, input hash or "
                           "dispatcher")
    started = _void_time(start.get("started_at"), "the start event")
    # every allocation event of the job belongs to this one start, with the same identity
    raw = [e.get("detail") or {} for e in rec.data.get("events", []) if e.get("stage") == "job"
           and e.get("result") in ("section_s_allocation_attempt", "section_s_allocation_close")
           and (e.get("detail") or {}).get("job_id") == job_id]
    for detail in raw:
        if any(detail.get(k) != v for k, v in identity.items()):
            raise _void_refuse("an allocation event does not carry the start event's identity "
                               "(job, authority, input hash, dispatcher, client or start_id)")
    attempts = _void_events(rec, job_id, "section_s_allocation_attempt")
    closes = _void_events(rec, job_id, "section_s_allocation_close")
    for a in attempts:
        if a.get("outcome") in ("UNKNOWN", "GPU_ALLOCATED") or a.get("gpu_allocated") is True:
            raise _void_refuse(f"attempt {a.get('attempt')} is {a.get('outcome')}: a runtime may exist and the job "
                               "stays on Colab")
    if len(attempts) != 6:
        raise _void_refuse(f"six allocation attempts are required, found {len(attempts)}")
    previous_at, times = None, []
    for number, a in enumerate(attempts, 1):
        if a.get("attempt") != number or type(a.get("attempt")) is not int:
            raise _void_refuse(f"the attempts are not recorded in order 1 to 6 (position {number} holds "
                               f"{a.get('attempt')!r})")
        if (a.get("outcome") != "NO_GPU_CONFIRMED" or a.get("evidence_status") != "CONFIRMED"
                or any(a.get(k) is not False for k in _VOID_FLAGS)):
            raise _void_refuse(f"attempt {number} is not a confirmed no-GPU, no-model outcome")
        if a.get("confirmation") != _VOID_CONFIRMATION:
            raise _void_refuse(f"attempt {number} has the confirmation method {a.get('confirmation')!r}, not "
                               f"{_VOID_CONFIRMATION}")
        if not isinstance(a.get("evidence_sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", a["evidence_sha256"]):
            raise _void_refuse(f"attempt {number} has no listing evidence hash")
        began = _void_time(a.get("started_at"), f"attempt {number}")
        ended = _void_time(a.get("request_ended_at"), f"attempt {number}'s request end")
        at = _void_time(a.get("at"), f"attempt {number}")
        if began < started:
            raise _void_refuse(f"attempt {number} began before the start event")
        if not began <= ended <= at:
            raise _void_refuse(f"attempt {number}'s times are not ordered started_at <= request_ended_at <= at")
        if at - ended < timedelta(seconds=_VOID_LISTING_DELAY_S):
            raise _void_refuse(f"attempt {number}'s listing was taken less than {_VOID_LISTING_DELAY_S} s after its "
                               "request ended")
        if previous_at is not None and began - previous_at < timedelta(seconds=_VOID_ATTEMPT_GAP_S):
            raise _void_refuse(f"attempt {number} began {(began - previous_at).total_seconds():g} s after attempt "
                               f"{number - 1}'s confirmation; at least {_VOID_ATTEMPT_GAP_S} s are required")
        previous_at = at
        times.append((began, ended, at))
    if len(closes) != 1:
        raise _void_refuse("the job needs exactly one section_s_allocation_close event"
                           + (" (missing)" if not closes else f" (found {len(closes)})"))
    close = closes[0]
    if close.get("assignments_empty") is not True or close.get("confirmation") != _VOID_CONFIRMATION \
            or not isinstance(close.get("evidence_sha256"), str) \
            or not re.fullmatch(r"[0-9a-f]{64}", close["evidence_sha256"]):
        raise _void_refuse("the closing listing does not confirm an empty account-wide assignment list")
    close_at = _void_time(close.get("at"), "the closing listing")
    if close_at - previous_at < timedelta(seconds=_VOID_CLOSE_DELAY_S):
        raise _void_refuse(f"the closing listing was taken less than {_VOID_CLOSE_DELAY_S} s after the sixth "
                           "confirmation")
    # the outcome file agrees with the events: identity, start_id, client hash, closing observation and, per attempt,
    # the three times and the evidence hash
    try:
        path = jobs._section_s_root_file(rec, outcome_rel)
        data = path.read_bytes()
        body = json.loads(data)
    except (ValueError, OSError) as e:
        raise _void_refuse(f"the outcome file {outcome_rel} cannot be read ({e})") from None
    if (not isinstance(body, dict) or body.get("job_id") != job_id or body.get("authority_sha256") != authority
            or body.get("input_zip_sha256") != identity["input_zip_sha256"] or body.get("dispatcher") != dispatcher):
        raise _void_refuse("the outcome file names another job, authority, input hash or dispatcher than the events")
    if body.get("start_id") != start_id:
        raise _void_refuse("the outcome file's start_id differs from the start event's")
    if body.get("client_sha256") != start.get("client_sha256"):
        raise _void_refuse("the outcome file's client_sha256 differs from the start event's")
    closing = body.get("closing_observation")
    if not isinstance(closing, dict):
        raise _void_refuse("the outcome file has no closing_observation")
    if _void_time(closing.get("at"), "the outcome file's closing observation") != close_at:
        raise _void_refuse("the outcome file's closing observation time differs from the closing event's")
    if closing.get("evidence_sha256") != close["evidence_sha256"]:
        raise _void_refuse("the outcome file's closing observation evidence_sha256 differs from the closing event's")
    rows = body.get("attempts")
    if not isinstance(rows, list) or len(rows) != 6 or any(not isinstance(r, dict) or r.get("attempt") != n
                                                           for n, r in enumerate(rows, 1)):
        raise _void_refuse("the outcome file's six attempts differ from the recorded allocation events (numbers)")
    for n, (row, event) in enumerate(zip(rows, attempts), 1):
        for key, recorded in zip(("started_at", "request_ended_at", "at"), times[n - 1]):
            if _void_time(row.get(key), f"outcome attempt {n}") != recorded:
                raise _void_refuse(f"the outcome file's attempt {n} {key} differs from the recorded allocation event")
        if row.get("evidence_sha256") != event["evidence_sha256"]:
            raise _void_refuse(f"the outcome file's attempt {n} evidence_sha256 differs from the recorded "
                               "allocation event")
    _void_check_sdk(start, body)
    _void_check_readings(rec, job_id, outcome_rel, start, close, attempts, body)
    return dispatcher, {"path": outcome_rel, "sha256": hashlib.sha256(data).hexdigest()}


def _void_check_sdk(start, body):
    """SR5-02: the start event and the outcome file both carry the SDK's version string (non-empty) and the sha256 of the
    SDK file the listing observer imported (64 lowercase hex), and they agree."""
    import re
    for key in ("sdk_version", "sdk_sha256"):
        a, b = start.get(key), body.get(key)
        if not isinstance(a, str) or not a.strip():
            raise _void_refuse(f"the start event has no {key}")
        if not isinstance(b, str) or not b.strip():
            raise _void_refuse(f"the outcome file has no {key}")
        if a != b:
            raise _void_refuse(f"the outcome file's {key} differs from the start event's")
    if not re.fullmatch(r"[0-9a-f]{64}", start["sdk_sha256"]):
        raise _void_refuse("the SDK file hash is not 64 lowercase hex characters")


def _void_check_readings(rec, job_id, outcome_rel, start, close, attempts, body):
    """SR5-01: the eight listing readings the client kept beside the outcome file. Each hash is recomputed from the stored
    reading with colab_jobs.section_s_reading_hash (the client's own serialisation) and must equal the event's and the
    outcome file's evidence_sha256; each reading's observed time must equal its event's time; each reading is a readable
    listing with zero assignments. A missing, extra, unreadable or unequal reading refuses."""
    from eav import colab_jobs as jobs
    keys = {"schema", "job_id", "start_id", "precondition", "attempts", "closing"}
    try:
        rel = jobs.section_s_readings_rel(outcome_rel)
        kept = json.loads(jobs._section_s_root_file(rec, rel).read_bytes())
    except (ValueError, OSError) as e:
        raise _void_refuse(f"the allocation readings file beside {outcome_rel} cannot be read ({e})") from None
    if (not isinstance(kept, dict) or set(kept) != keys or kept["schema"] != jobs.SECTION_S_READINGS_SCHEMA
            or kept["job_id"] != job_id or kept["start_id"] != start.get("start_id")):
        raise _void_refuse("the allocation readings file is malformed or names another job or start")
    if not isinstance(kept["attempts"], list) or len(kept["attempts"]) != 6:
        raise _void_refuse("the allocation readings file does not hold exactly six attempt readings")
    pre = body.get("precondition_observation")
    wanted = [("the preliminary reading", kept["precondition"], start.get("precondition_at"),
               start.get("precondition_evidence_sha256"),
               pre.get("evidence_sha256") if isinstance(pre, dict) else None,
               pre.get("at") if isinstance(pre, dict) else None)]
    for n, (reading, event) in enumerate(zip(kept["attempts"], attempts), 1):
        row = body["attempts"][n - 1]
        wanted.append((f"attempt {n}'s reading", reading, event.get("at"), event.get("evidence_sha256"),
                       row.get("evidence_sha256"), row.get("at")))
    wanted.append(("the closing reading", kept["closing"], close.get("at"), close.get("evidence_sha256"),
                   (body.get("closing_observation") or {}).get("evidence_sha256"),
                   (body.get("closing_observation") or {}).get("at")))
    for what, reading, at, event_hash, file_hash, file_at in wanted:
        if (not isinstance(reading, dict) or set(reading) != {"schema", "observed_at", "readable", "assignment_count"}
                or reading["schema"] != jobs.SECTION_S_LISTING_SCHEMA or reading["readable"] is not True
                or type(reading["assignment_count"]) is not int or reading["assignment_count"] != 0):
            raise _void_refuse(f"{what} is not a readable account-wide listing with zero assignments")
        try:
            digest = jobs.section_s_reading_hash(reading)
        except (TypeError, ValueError):
            raise _void_refuse(f"{what} cannot be serialised") from None
        if not (digest == event_hash == file_hash):
            raise _void_refuse(f"the hash of {what} does not equal the recorded evidence_sha256 of the event and of the "
                               "outcome file")
        seen = _void_time(reading["observed_at"], what)
        if seen != _void_time(at, f"{what}'s event") or seen != _void_time(file_at, f"{what}'s outcome entry"):
            raise _void_refuse(f"the observed time of {what} differs from its event's time")


def cmd_section_s_void(args):
    """Record the one section S void: six confirmed no-GPU Colab attempts, so the RunPod fallback may be built.
    Read-only checks first (cli.py: the client's events and the outcome file; colab_jobs: the register state, the
    open authority-tagged reservation in the pinned ledger, the dispatch mark, the outcome file's fields, the folder and
    the closed/imported/runtime evidence), then one colab_jobs.record_section_s_void with the pinned ledger. It builds,
    starts, releases and settles nothing."""
    from eav import colab_jobs as jobs
    rec = _record(args.root)
    ledger = _ledger(rec, args)   # the pinned ledger only: a different --ledger or EAV_LEDGER is refused here
    job_id = args.job_id
    rel = args.outcome or f"jobs/{job_id}/section-s-allocation-outcome.json"
    try:
        _, run = jobs._section_s_registered_job(rec, job_id)
    except ValueError as e:
        raise _void_refuse(f"the run register cannot be read ({e})") from None
    if run is None:
        raise _void_refuse(f"{job_id} is not a registered section S job")
    if run["state"] != "built" or run["route"] != "colab":
        raise _void_refuse(f"the run is in state {run['state']} on route {run['route']}; only the single built Colab "
                           "run can be voided (a spent, closed, returned or already voided run never)")
    dispatcher, evidence = _section_s_void_proof(rec, job_id, rel)
    try:
        jobs.section_s_reservation(rec, ledger, job_id)
        jobs.record_section_s_void(rec, job_id, dispatcher, evidence, ledger=ledger)
    except ValueError as e:
        raise _void_refuse(str(e)) from None
    print(f"Section S void recorded for {job_id}: six confirmed no-GPU attempts and an empty closing listing "
          f"({evidence['path']}, sha256 {evidence['sha256'][:12]}). The Colab run is void; the RunPod replacement "
          "may now be built. Nothing was started, settled or released.")
    print(f"Next: build the RunPod replacement (route runpod); commit {rec.path.name} with "
          f"{jobs._section_s_authority_file(rec).name}")


_SECTION_S_RECEIPT_NAMES = ("section-s-attempt.json", "model-pin-receipt.json")


def _refuse_section_s_folder(rec, src, folder=None):
    """R3-04: a raw pilot folder never passed import_job, so it cannot carry section S outputs into this record,
    whatever its self-attested job.json says: refused when its job id is in the record's section S register or
    authority evidence, when an item carries a section S marker (variant, native_size, source_derivative, a "--v-"
    key), or when one of its files or its inputs.zip is a packet hash of the register."""
    reasons = []
    if src.job_id in _section_s_ids(rec.data):
        reasons.append("its job id is registered as a section S job in this record")
    items = (src.job or {}).get("items") if isinstance(src.job, dict) else None
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        marks = [k for k in ("variant", "native_size", "source_derivative") if k in item]
        if isinstance(item.get("key"), str) and "--v-" in item["key"]:
            marks.append("a --v- key")
        if marks:
            reasons.append(f"item {item.get('key')!r} carries section S markers ({', '.join(marks)})")
            break
    register = rec.data.get("section_s_run")
    packet_hashes = set()
    for run in (register.get("runs") if isinstance(register, dict) and isinstance(register.get("runs"), list) else []):
        for ref in ((run or {}).get("packet") or {}).values() if isinstance(run, dict) else []:
            if isinstance(ref, dict) and isinstance(ref.get("sha256"), str):
                packet_hashes.add(ref["sha256"])
    seen = {sha for _, sha in src.files.values()} | {src.prov.get("input_zip_sha256")}
    if packet_hashes & seen:
        reasons.append("a file or its inputs.zip is a registered section S packet hash")
    # R4-03: what a relabelled return still carries: the run's two receipts, its variant file names, a packet hash
    # named in a receipt or manifest. A folder stripped of all of these is a hand-made pilot folder and stays
    # accepted: that is the limit of the self-attested folder route.
    roots = {Path(p).parent for p, _ in src.files.values()}
    if folder is not None:
        roots.add(Path(folder))
        roots.add(Path(folder) / "out")
    roots |= {r.parent for r in roots if r.name == "out"}
    receipts, texts = set(), []
    for root in roots:
        if not root.is_dir():
            continue
        for found in root.rglob("*.json"):
            if found.name in _SECTION_S_RECEIPT_NAMES:
                receipts.add(found.name)
        for name in _SECTION_S_RECEIPT_NAMES + ("manifest.json",):
            if (root / name).is_file():
                try:
                    texts.append((root / name).read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    pass
    if receipts:
        reasons.append(f"it holds {' and '.join(sorted(receipts))}, the receipts of a section S run")
    if any("--v-" in str(name) for name in src.files):
        reasons.append("a listed output name carries the section S variant marker (--v-)")
    if any(h in text for h in packet_hashes for text in texts):
        reasons.append("a receipt or manifest names a registered section S packet hash")
    if reasons:
        raise adopt.Refused(f"{src.job_id}: a raw folder cannot be adopted as section S output ({'; '.join(reasons)}); "
                            "section S outputs enter only through import_job into this record")


def _modal_job(rec, job_id, ledger, backend="modal", stage="run") -> dict:
    """The checks before Modal is ever contacted (modal-run, modal-request): the job exists, is
    neither imported nor ended, is runnable there and its inputs.zip matches the build manifest.
    The re-run guard ported from the HTTPS route: a job id already settled on the pinned ledger, or
    imported or collected in record.json, is refused (_refuse_done), and a -rN id needs its earlier
    job (_require_fix_base: -r1 means a fix)."""
    job = next((j for j in _jobs(rec) if j["job_id"] == job_id), None)
    if job is None:
        raise Stop(f"unknown job {job_id}", f"{PROG} status --root {rec.root}")
    if job["imported"] or _ended(job) or job["unfinished"]:
        raise Stop(f"job {job_id} is imported, superseded, closed or retired (or that is under way); "
                   "it is never run again", f"{PROG} status --root {rec.root}")
    _refuse_done(rec, ledger, job_id, job["kind"])
    _require_fix_base(rec, ledger, job_id)
    if job["kind"] not in modal_run.RUNNABLE_KINDS:
        raise Stop(f"{job['kind']} jobs cannot run on Modal (it runs {', '.join(modal_run.RUNNABLE_KINDS)})",
                   "Use the Wan worker for reel_clips; sfx is a CPU Colab job")
    if _exchange_events(rec, job_id, "exchange_uploaded") or _exchange_events(rec, job_id, "exchange_staged"):
        raise Stop(f"job {job_id} is on the Colab exchange route (its inputs.zip was uploaded for Colab); running it on "
                   "Modal too could run it twice. Nothing was requested.",
                   f"Collect it from Colab: {PROG} exchange-collect {job_id} --root {rec.root} --units <CU Colab shows>; "
                   f"or, if it ran but cannot be imported, {PROG} close {job_id} --root {rec.root} --units <CU> --reason "
                   '"<what happened>"')
    manifest = _json(job["manifest"])
    built = manifest.get("inputs_sha256")
    if not built or sha256_file(job["inputs_zip"]) != built:
        raise Stop(f"inputs.zip of {job_id} does not match its build manifest",
                   "Never run a bundle that changed since it was built; supersede it and rebuild")
    if job["kind"] in modal_run.BUILD_GPU_KINDS and sha256_file(job["notebook"]) != manifest.get("notebook_sha256"):
        raise Stop(f"{job['notebook'].name} of {job_id} differs from its build manifest; nothing was requested",
                   "Report this; never rebuild to get past it")
    # A run that already finished (ok) is imported, not paid for again: a re-run costs a cold
    # start and the model load, and its upload would replace the finished one. A request file
    # decides for its own runs (a `failed` request whose Modal run was ok but whose upload failed
    # is re-requested: it resumes from the volume); a local modal-run (its rows: `local`, or no
    # request file at all) is judged by its rows, whatever a later request file says.
    path = modal_requests.request_path(rec.root, job_id)
    req = modal_requests.read_request(path) if path.is_file() else None
    rows = ledger.modal_rows(job_id=job_id)
    local_ok = any(r["status"] == "ok" and (req is None or r.get("local")) for r in rows)
    finished = local_ok or (req is not None and req["status"] == "done")
    if finished:
        how = (f"{PROG} import {job_id} --root {rec.root} --from <the downloaded folder>" if local_ok
               else f"{PROG} modal-fetch {job_id} --root {rec.root}, then {PROG} import {job_id} "
               f"--root {rec.root} --from <the fetched folder>")
        raise Stop(f"job {job_id} already finished on Modal (done, not imported yet); it is imported, "
                   "never run again", f"{how}. If it can never be imported: {PROG} close {job_id} "
                   f"--root {rec.root} --reason \"<what happened>\", then rebuild it")
    if _is_section_s_job(rec, job):   # R3-01: the register decides (checks only; modal-request marks later)
        _section_s_run_gate(rec, job_id, backend, stage, ledger)
    return dict(job, built_sha256=built)


def _colab_units(args, cmd) -> float:
    if args.colab_units is None:
        raise Stop("--colab-units is required: the CU Colab already showed for this job (0 if it "
                   "never ran in Colab); they stay counted against the Colab caps",
                   f"{PROG} {cmd} {args.job_id} --root {args.root} --colab-units <CU, 0 if none>")
    try:
        return budget._check_units(args.colab_units)
    except ValueError as e:
        raise Stop(str(e), "Pass --colab-units as the CU Colab showed for this job, >= 0")


def _open_request(rec, job_id):
    """The job's request file if it is still requested/running (the workflow owns that run)."""
    path = modal_requests.request_path(rec.root, job_id)
    if not path.is_file():
        return None
    req = modal_requests.read_request(path)
    return req if req["status"] in modal_requests.OPEN else None


def _move_to_modal(rec, ledger, job_id, colab_units, now):
    try:  # the Colab CU already used stay on the CU caps; the rest of the reservation is released
        ledger.move_to_modal(job_id, now, colab_units)
    except KeyError as e:
        raise Stop(f"job {job_id} has no reservation on the ledger ({e}); Modal was not "
                   "contacted", f"{PROG} status --root {rec.root}")
    except ValueError as e:
        raise Stop(f"{e}; Modal was not contacted", f"{PROG} status --root {rec.root}")


def _modal_caps(args, ledger, slug) -> dict:
    """The Modal caps of the title `slug`, {"month", "title"}, from rates.json: --rates, else the rates.json beside
    the pinned ledger (production/audiovisual/rates.json; in the workflow, the checkout's copy). The title cap is the
    slug's modal_title_cap_usd_overrides entry, else modal_title_cap_usd; the override keys are checked against the
    title folders beside the ledger. Never defaulted: a missing file or a missing or invalid modal_month_cap_usd /
    modal_title_cap_usd / modal_title_cap_usd_overrides raises ValueError."""
    path = Path(getattr(args, "rates", None) or ledger.path.parent / "rates.json")
    rates = _modal_rates(args, ledger)
    try:
        return budget.modal_caps(rates, slug, budget.known_title_slugs(ledger.path.parent))
    except ValueError as e:
        raise ValueError(f"{path}: {e}") from None


def _modal_rates(args, ledger) -> dict:
    """rates.json for Modal: --rates, else the rates.json beside the pinned ledger. ValueError if unreadable."""
    path = Path(getattr(args, "rates", None) or ledger.path.parent / "rates.json")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"the Modal caps are read from {path}, which cannot be read ({e})") from None


def _modal_plan(args, ledger, job, backend="modal") -> dict:
    """modal_run.plan for the job: film_clips, retouch and edit take their GPU, time limit and worst case from the
    build manifest and the rates.json Modal table. ValueError when it cannot run on Modal. backend "runpod":
    runpod_run.plan, priced from rates.json runpod_usd_per_hour (references/runpod-route.md)."""
    if backend == "runpod":
        build = _json(job["manifest"]) if job["kind"] in modal_run.BUILD_GPU_KINDS else None
        return runpod_run.plan(job["notebook"], job["inputs_zip"], build=build, rates=_modal_rates(args, ledger))
    if job["kind"] not in modal_run.BUILD_GPU_KINDS:
        return modal_run.plan(job["notebook"], job["inputs_zip"])
    return modal_run.plan(job["notebook"], job["inputs_zip"], build=_json(job["manifest"]),
                          rates=_modal_rates(args, ledger))


def _plan_or_stop(args, ledger, job, backend="modal") -> dict:
    try:
        return _modal_plan(args, ledger, job, backend)
    except ValueError as e:
        name = "RunPod" if backend == "runpod" else "Modal"
        raise Stop(f"not requested: {e}. {name} was not contacted.",
                   f"Fix rates.json ({'runpod' if backend == 'runpod' else 'modal'}_usd_per_hour), or split the job "
                   "or run it on Colab")


def _reserve_modal(args, rec, job, colab_units, local=False, backend="modal"):
    """Both Modal dollar caps against the worst case (deadline + timeout margin at the kind's GPU rate x
    MODAL_OVERHEAD_FACTOR, pending rows counted), the move to Modal, then the provisional worst-case pending row. The row
    counts against the caps until the actual spend replaces it; if the process dies (Ctrl-C, kill,
    an error after the paid run) it stays pending until `modal-settle`. Returns
    (ledger, run_id, worst_usd)."""
    ledger, month = _ledger(rec, args), _month()
    plan = _plan_or_stop(args, ledger, job, backend)
    worst = plan["worst_usd"]   # the function timeout at the GPU's rate (the dearer GPU of a fallback list)
    with ledger.locked():   # the cap check and the pending row it allows are one step
        try:
            caps = _modal_caps(args, ledger, rec.data["title_slug"])
            ledger.check_modal(month, rec.data["title_slug"], worst, rec.data["source"].get("edition_id"),
                               caps=caps)
            _check_spill(ledger, plan, worst, caps)
        except budget.BudgetExceeded as e:
            raise Stop(f"Budget exceeded: {e}. Modal was not contacted.",
                       "Hold the job and ask the owner; never run past the Modal cap.", code=3)
        except ValueError as e:   # no caps in rates.json, or an unreadable bills file: fail closed
            raise Stop(f"Modal spend cannot be checked: {e}. Nothing was requested; Modal was not contacted.",
                       "Repair rates.json (modal_month_cap_usd, modal_title_cap_usd, modal_title_cap_usd_overrides) or the bills file from its "
                       "history or the owner's figures, then rerun", code=3)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _move_to_modal(rec, ledger, args.job_id, colab_units, now)
        run_id = ledger.record_modal_spend(month, args.job_id, worst, 0.0, "pending", now, local=local,
                                           backend=backend)
    return ledger, run_id, worst, plan


def _requested_run(args, rec, req_path, job):
    """modal-run --request: the request's --colab-units and pending row (the caps were checked and
    the row written by modal-request; it keeps counting until the run replaces it). The caps are
    checked again here; a cap that would be passed, or caps or a bills file that cannot be read,
    refuses the request before Modal is contacted."""
    if not req_path.is_file():
        raise Stop(f"no request file {req_path}", f"{PROG} modal-request {args.job_id} --root "
                   f"{rec.root} --colab-units <CU, 0 if none>")
    req = modal_requests.read_request(req_path)
    if req["status"] not in modal_requests.OPEN or req["job_id"] != args.job_id:
        raise Stop(f"request {req_path} is {req['status']} (job {req['job_id']}); only a requested "
                   "or running request is run", f"{PROG} status --root {rec.root}")
    colab_units = budget._check_units(req["colab_units"])
    if args.colab_units is not None and args.colab_units != colab_units:
        raise Stop(f"--colab-units {args.colab_units:g} differs from the request's {colab_units:g}",
                   "Drop --colab-units; the request carries it")
    ledger, run_id = _ledger(rec, args), req["pending_run_id"]
    with ledger.locked():   # the re-check, the row's move and the move to Modal are one step
        row = next((r for r in ledger.modal_rows(job_id=args.job_id)
                    if r["run_id"] == run_id and r["status"] == "pending"), None)
        if row is None:
            raise Stop(f"the request's row {run_id} is not pending on the ledger; Modal was not "
                       "contacted", f"Make a new request: {PROG} modal-request {args.job_id} --root "
                       f"{rec.root} --colab-units {colab_units:g}")
        # The request may run in a later UTC month (or after other spend): both caps are checked again
        # now, for the current month, with this row's worst case moved there, from the checkout's rates.json.
        month = _month()
        try:
            caps = _modal_caps(args, ledger, rec.data["title_slug"])
            plan = _modal_plan(args, ledger, job, modal_requests.backend(req))
            ledger.check_modal(month, rec.data["title_slug"], row["usd"],
                               rec.data["source"].get("edition_id"), exclude_run_id=run_id, caps=caps)
            _check_spill(ledger, plan, row["usd"], caps, exclude_run_id=run_id)
        except (budget.BudgetExceeded, ValueError) as e:
            what = "Budget exceeded" if isinstance(e, budget.BudgetExceeded) else "Modal spend cannot be checked"
            _refuse_request(ledger, req_path, f"{what} at run time: {e}")
            raise Stop(f"{what}: {e}. The request is refused, its pending row released and the "
                       f"job's CU reservation restored{_restored(ledger, args.job_id)}; Modal was not "
                       "contacted.", "Hold the job and ask the owner; never run past the Modal cap."
                       if isinstance(e, budget.BudgetExceeded) else "Repair rates.json or the bills file, then "
                       "make a new request", code=3)
        if not any(r["run_id"] == run_id for r in ledger.modal_rows(month=month)):
            ledger.move_modal_row(run_id, month)
        _move_to_modal(rec, ledger, args.job_id, colab_units,
                       datetime.now(timezone.utc).isoformat(timespec="seconds"))
    return ledger, run_id, colab_units


def _refuse_request(ledger, req_path, reason):
    """Before Modal is contacted: release the request's pending row, restore the job's CU
    reservation if it never reached Modal, and mark the request refused."""
    modal_requests.refuse(req_path, ledger, reason)


def _restored(ledger, job_id) -> str:
    """After a reservation may have been restored: the cap-overrun "hold this job" sentence
    (budget.Ledger.cap_overrun), prefixed for a message, or "" (not restored, or under the caps)."""
    if ledger.is_modal_job(job_id):
        return ""
    over = ledger.cap_overrun(job_id)
    return f"; {over}" if over else ""


def _not_started(args, rec, ledger, run_id, req_path, why):
    """modal-run failed after its pending row was written but before Modal was contacted (nothing
    was spent): a request is refused; a local run releases its row and restores the reservation.
    Best effort: the original error is what the operator sees."""
    try:
        if args.request:
            _refuse_request(ledger, req_path, f"modal-run failed before Modal was contacted: {why}")
        else:
            ledger.release_pending_modal(run_id)
            ledger.undo_move_to_modal(args.job_id)
        print(f"Modal was not contacted: the pending row {run_id} was released"
              + (" and the request refused" if args.request else "")
              + _restored(ledger, args.job_id))
    except Exception as e:  # never mask the original error
        print(f"could not release the pending row {run_id} ({e}); settle it at 0: {PROG} "
              f"modal-settle {args.job_id} --root {rec.root} --usd 0 --run {run_id}")


def _check_spill(ledger, plan, worst, caps, exclude_run_id=None):
    """A run that may still be going in the next UTC month (start + timeout + startup allowance)
    is checked against that month's cap too: if it ends there its row moves there."""
    later = _month_after(plan["timeout_seconds"] + modal_run.STARTUP_ALLOWANCE_S)
    if later != _month():
        ledger.check_modal_month(later, worst, exclude_run_id, cap=caps["month"])


def cmd_modal_run(args):
    """Run a built narration/stills/music notebook headlessly on Modal; the actual spend is appended
    to the ledger's modal_spend rows (caps from rates.json: modal_month_cap_usd per UTC month, shared, and modal_title_cap_usd or the title's override, per title, lifetime).
    The job's CU reservation is released when it moves to Modal; it settles in USD at import/close.
    --request (the modal-jobs workflow): reuse the request's pending row and --colab-units instead
    of writing a second row, and record the run's result in the request file.
    The owner's one spend route is the modal-jobs workflow (the shared monthly cap is enforced there):
    without --request inside GitHub Actions this refuses first, before the record, the ledger or Modal."""
    if not args.request or os.environ.get("GITHUB_ACTIONS") != "true":
        raise Stop("Modal runs only through the modal-jobs workflow: write a request with `eav modal-request` "
                   "and push it to the integration branch. Nothing was run, contacted or recorded.",
                   f"{PROG} modal-request {args.job_id} --root {args.root} --colab-units <CU>", code=3)
    rec = _record(args.root)
    req_path = modal_requests.request_path(rec.root, args.job_id)
    backend = modal_requests.backend(modal_requests.read_request(req_path)) if req_path.is_file() else "modal"
    job = _modal_job(rec, args.job_id, _ledger(rec, args), backend, "dry" if args.dry_run else "run")
    if args.request and not args.dry_run:
        _section_s_refuse_contacted(rec, job, req_path)   # R4-08
    if args.dry_run:  # checks and the exact remote plan only; nothing is executed or contacted
        plan = _plan_or_stop(args, _ledger(rec, args), job, backend)
        print(json.dumps({**plan, "dry_run": True, "forecast_usd": round(plan["forecast_usd"], 4),
                          "next": f"{PROG} modal-run {args.job_id} --root {rec.root}"}, sort_keys=True))
        return
    if not args.request and _open_request(rec, args.job_id):  # before any other refusal
        raise Stop(f"job {args.job_id} has an open Modal request ({req_path}); the workflow runs "
                   "it and nothing was run here", f"Once it is done: {PROG} modal-fetch "
                   f"{args.job_id} --root {rec.root}")
    gated = modal_run.gated_model_repo(job["notebook"])
    if gated and not os.environ.get("HF_TOKEN"):
        why = (f"{gated} is a gated Hugging Face model and HF_TOKEN is not set (a read token of the "
               "account that accepted its terms)")
        if args.request and _open_request(rec, args.job_id):
            ledger = _ledger(rec, args)
            _refuse_request(ledger, req_path, why)
            raise Stop(f"{why}. The request is refused, its pending row released and the job's CU "
                       f"reservation restored{_restored(ledger, args.job_id)}; Modal was not "
                       "contacted.",
                       "Add the HF_TOKEN repository secret, then make a new request", code=3)
        raise Stop(f"{why}. Modal was not contacted.", "Export HF_TOKEN, then rerun", code=3)
    if args.request and backend == "runpod" and _open_request(rec, args.job_id):
        why = _envelope_runner_refusal(args, rec, job, modal_requests.read_request(req_path))
        if why:
            ledger = _ledger(rec, args)
            _refuse_request(ledger, req_path, why)
            raise Stop(f"{why}. The request is refused, its pending row released and the job's CU reservation "
                       f"restored{_restored(ledger, args.job_id)}; RunPod was not contacted.",
                       f"Make a new request with {PROG} modal-request --backend runpod (it reserves the envelope)",
                       code=3)
    if args.request:
        ledger, run_id, colab_units = _requested_run(args, rec, req_path, job)
    else:
        colab_units = _colab_units(args, "modal-run")
        ledger, run_id, _, _ = _reserve_modal(args, rec, job, colab_units, local=True)
    download = Path(args.download) if args.download else rec.root / "modal-downloads"
    contacted = []

    def contact():  # immediately before Modal is contacted (the workflow reads modal_contacted_at)
        contacted.append(True)
        if args.request:
            req = modal_requests.read_request(req_path)
            req["modal_contacted_at"] = modal_requests.now()
            modal_requests.write_request(req_path, req)
    result = None
    try:
        if backend == "runpod":   # references/runpod-route.md: the same request, row and outputs, another GPU host
            result = runpod_run.run_runpod(
                job["notebook"], job["inputs_zip"], download, on_contact=contact,
                expected_sha256=job["built_sha256"], run_id=run_id, rates=_modal_rates(args, ledger),
                build=_json(job["manifest"]) if job["kind"] in modal_run.BUILD_GPU_KINDS else None)
        else:
            extra = ({"build": _json(job["manifest"]), "rates": _modal_rates(args, ledger)}
                     if job["kind"] in modal_run.BUILD_GPU_KINDS else {})
            result = modal_run.run_modal(job["notebook"], job["inputs_zip"], download, on_contact=contact,
                                         expected_sha256=job["built_sha256"], run_id=run_id, **extra)
    except BaseException as e:
        if not contacted:  # failed before Modal (or RunPod) was contacted: nothing was spent
            _not_started(args, rec, ledger, run_id, req_path, f"{type(e).__name__}: {e}")
            if isinstance(e, runpod_run.NotStarted):
                raise Stop(f"RunPod was not contacted: {e}", "Fix the cause, then make a new request", code=3)
        raise
    finally:
        if result is not None:
            month = _month()  # a run that ended in a later UTC month counts there (checked at start)
            row = next((r for r in ledger.modal_rows(job_id=args.job_id) if r["run_id"] == run_id),
                       None)
            if row is not None and row["status"] == "pending" and not any(
                    r["run_id"] == run_id for r in ledger.modal_rows(month=month)):
                ledger.move_modal_row(run_id, month)
            result["usd"] = ledger.finish_modal_spend(run_id, result["usd"], result["seconds"],
                                                      result["status"])
            if args.request:
                req = modal_requests.read_request(req_path)
                req["run"] = {"run_id": run_id, "seconds": result["seconds"], "usd": result["usd"],
                              "status": result["status"], "error": result["error"]}
                if backend == "runpod":   # which pod and GPU ran it (the RunPod console bill is by pod)
                    req["run"].update(backend="runpod", pod_id=result.get("pod_id"), gpu=result.get("gpu"))
                modal_requests.write_request(req_path, req)
    folder, status = result["folder"], result["status"]
    nxt = f"{PROG} import {args.job_id} --root {rec.root} --from {folder}"
    if status != "ok":
        again = (f"the workflow publishes this result; make a new request to resume from the volume: "
                 f"{PROG} modal-request {args.job_id} --root {rec.root} --colab-units {colab_units:g}"
                 if args.request else
                 f"rerun {PROG} modal-run {args.job_id} --root {rec.root} --colab-units "
                 f"{colab_units:g} to resume from the volume (only where Modal is reachable; from a "
                 f"Claude session use {PROG} modal-request instead)")
        nxt = (f"{again[0].upper() + again[1:]}; if it can never finish: {PROG} close "
               f"{args.job_id} --root {rec.root} --reason \"<what happened>\" (settles the Modal spend "
               f"recorded on the ledger plus the {colab_units:g} CU of Colab work)")
    print(json.dumps({"job_id": args.job_id, "seconds": round(result["seconds"], 1),
                      "usd": round(result["usd"], 4), "dry_run": False, "status": status,
                      "hard_stopped": status == "hard_stopped", "error": result["error"],
                      "folder": str(folder), "next": nxt}, sort_keys=True))
    if status in ("failed", "restarted"):
        raise Stop(f"remote run {status}: {result['error']}", nxt)


def cmd_modal_request(args):
    """Queue a Modal run for the modal-jobs GitHub Actions workflow: every modal-run check, the
    move to Modal and the worst-case pending row exactly as modal-run writes them (so the caps hold
    while the remote run is in flight), then production/audiovisual/modal-requests/<job_id>.json.
    Nothing here contacts Modal or commits: root commits the request with the ledger and pushes.
    --abandon: see _abandon_request."""
    if args.abandon:
        return _abandon_request(args)
    if args.reason is not None:
        raise Stop("--reason goes with --abandon only", f"Drop --reason, or add --abandon")
    rec = _record(args.root)
    if not modal_requests.valid_job_id(args.job_id):
        raise Stop(f"job id {args.job_id!r} does not match {modal_requests.JOB_ID_RE.pattern}; the "
                   "workflow refuses such a request", f"{PROG} status --root {rec.root}")
    backend = getattr(args, "backend", None) or "modal"
    job = _modal_job(rec, args.job_id, _ledger(rec, args), backend, "request")
    path = modal_requests.request_path(rec.root, args.job_id)
    old = None
    if path.is_file():
        old = modal_requests.read_request(path)
        if old["status"] in modal_requests.OPEN:
            raise Stop(f"job {args.job_id} already has a {old['status']} request ({path}); nothing "
                       "was written", f"Wait for the workflow, then {PROG} modal-fetch {args.job_id} "
                       f"--root {rec.root}")
    colab_units = _colab_units(args, "modal-request")
    try:
        title_root = rec.root.resolve().relative_to(modal_requests.repo_root(rec.root)).as_posix()
    except ValueError as e:
        raise Stop(str(e), "Run modal-request on a title root inside the repository checkout")
    if not modal_requests.TITLE_ROOT_RE.fullmatch(title_root):
        raise Stop(f"title root {title_root} is not under production/audiovisual/; the workflow "
                   "refuses such a request and nothing was written",
                   "Run modal-request on a title root under production/audiovisual/")
    # 12 Dec 2026: the job's inputs.zip goes to the private R2 media store (content-addressed, read
    # back) before anything is reserved; the workflow fetches it by this record (modal-inputs).
    from . import mediastore
    try:
        inputs = mediastore.push_inputs(job["inputs_zip"], mediastore.Bucket())
    except (mediastore.MediaError, modal_requests.R2Error, OSError) as e:
        raise Stop(f"inputs.zip of {args.job_id} could not be stored in R2: {e}. Nothing was "
                   "requested or reserved.", "Fix the R2 access, then rerun modal-request")
    if inputs["sha256"] != job["built_sha256"]:
        raise Stop(f"inputs.zip of {args.job_id} changed while it was stored; nothing was requested",
                   "Never run a bundle that changed since it was built; supersede it and rebuild")
    if backend == "runpod" and job["kind"] not in modal_run.RUNNABLE_KINDS:
        raise Stop(f"{job['kind']} jobs cannot run on RunPod", f"{PROG} status --root {rec.root}")
    if job["kind"] in LEARN_KINDS:   # spec 3.5: `eav learn` before every generation request
        _learn_first(rec)
    envelope = None
    if backend == "runpod":   # spec 3.7 / lesson 3 of 14 Dec: 17 jobs failed with "balance too low"
        plan0 = _plan_or_stop(args, _ledger(rec, args), job, backend)
        _runpod_preflight(rec, job, plan0, path)
        # 16 Dec 2026: the pilot envelope (provider ledger) is counted by this command, before the title ledger's row
        # and the request file; a refusal here writes nothing
        envelope = _envelope_reserve(args, rec, job, plan0, old)
    try:
        ledger, run_id, worst, plan = _reserve_modal(args, rec, job, colab_units, backend=backend)
    except BaseException:   # the title ledger refused or failed: the envelope row must not stay reserved
        _envelope_undo(envelope, "the title ledger did not take the request")
        raise
    # Order of this last part: preflight and ledger reservation (above), then the temporary request file, then the
    # run mark (section S), then the rename into place. Ordinary jobs write the request file directly.
    marked = False
    tmp = None
    section_s = _is_section_s_job(rec, job)
    document = {
        "schema": modal_requests.SCHEMA, "job_id": args.job_id, "title_root": title_root,
        "requested_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "requested", "colab_units": colab_units, "pending_run_id": run_id,
        "worst_case_usd": round(worst, 6),
        "gpu": plan["gpu"], "inputs": inputs, "backend": backend,
        **({"provider_key": envelope["key"]} if envelope else {}),
        "r2_prefix": modal_requests.r2_prefix(rec.data["title_slug"], args.job_id, run_id)}
    try:
        if section_s:
            # R4-05: the request is written under a temporary name the workflow never lists (it reads *.json only),
            # then the run is marked started, then the file is renamed into place. A failed write or mark uses up
            # nothing; only a failed rename leaves a marked run, and the finished request waits under its
            # temporary name for root to rename by hand.
            tmp = path.with_name(f".{args.job_id}.json.new")
            modal_requests.write_request(tmp, document)
            _section_s_mark_started(rec.root, args.job_id)   # the very last check
            marked = True
            _publish_request(tmp, path)
        else:
            modal_requests.write_request(path, document)
    except BaseException:  # no request file: the row it would carry must not stay pending
        if marked:   # the run is spent: keep the reservation counted in full and never un-mark in code
            print(f"The section S run of {args.job_id} is MARKED STARTED but there is no request file ({path}) and "
                  f"nothing was sent. Its reservation stays counted; the finished request is kept as {tmp}. Root "
                  "must reconcile this by hand.")
            raise
        if tmp is not None:   # nothing was marked: the temporary request goes, the reservation is released below
            try:
                Path(tmp).unlink()
            except FileNotFoundError:
                pass
            except OSError:
                print(f"The temporary request {tmp} could not be removed; delete it by hand (the workflow never "
                      "lists it).")
        _envelope_undo(envelope, "the request file was not written")
        try:
            ledger.release_pending_modal(run_id)
            if ledger.undo_move_to_modal(args.job_id):
                over = ledger.cap_overrun(args.job_id)
                if over:
                    print(f"The request file was not written; {over}.")
        except Exception:
            pass  # never mask the original error
        raise
    name, flow = ("RunPod", "runpod-jobs") if backend == "runpod" else ("Modal", "modal-jobs")
    print(f"{name} request written: {path} (worst case {worst:.4f} USD pending on the ledger as "
          f"{run_id}; {colab_units:g} CU of Colab work kept on the Colab caps). {name} was not "
          "contacted.")
    if envelope:
        print(f"Pilot envelope: US${envelope['units']} reserved as {envelope['key']} on the provider ledger "
              f"({envelope['ledger']}); commit it and its .anchor file with the request.")
    print(f"Then: commit {path} with the ledger {ledger.path} and push to {modal_requests.BRANCH}; "
          f"the {flow} workflow runs it; then {PROG} modal-fetch {args.job_id} --root {rec.root}")


def _publish_request(tmp, path):
    """The last step of a section S request: the finished temporary file becomes the request (one atomic rename)."""
    os.replace(tmp, path)


def _runpod_preflight(rec, job, plan, path):
    """Before a RunPod reservation: the job's expected cost at the measured rate beside its worst case (lesson 14), and
    the RunPod balance against this request plus every open RunPod request. A balance read here that does not cover the
    need stops before anything is reserved; a balance this session cannot read (RUNPOD_API_KEY is only the workflow's)
    is said so, and the runpod-jobs workflow's preflight step refuses the request before any pod is made."""
    from . import spendcheck, spendneed
    try:
        items = spendneed.items_of(rec.root / job["inputs_zip"])
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        items = None   # the expected figure is then not known; the worst case and the balance check still hold
    exp = spendneed.expected_usd(job["kind"], items, _rates_doc(rec)) if items is not None else None
    need, rows = spendneed.runpod_need(modal_requests.requests_dir(rec.root), (job["job_id"], plan["worst_usd"]))
    print(f"Spend facts for {job['job_id']} ({'?' if items is None else items} item(s)): expected "
          + (f"US${exp[0]:.2f} at the measured rate ({exp[1].split(':')[0]})" if exp else
             "not known (no measured RunPod rate for this kind in rates.json runpod_measured)")
          + f"; worst case US${plan['worst_usd']:.2f} (the reservation); RunPod need with the other open requests "
            f"US${need:.2f} ({len(rows)} request(s)).")
    result = spendcheck.check({"runpod_usd": need, "elevenlabs_credits": None, "vidiq_credits": None},
                              spendcheck.real_fetchers(), require=[])
    for line in spendcheck.report(result)[:1]:
        print(line)
    if result["problems"]:
        raise Stop("not requested: " + "; ".join(result["problems"]) + f". Nothing was reserved and {path.name} was "
                   "not written.", "Ask the owner to fund RunPod (auto top-up stays off) or plan fewer jobs")
    if result["providers"]["runpod"]["status"] == "unread":
        print("RunPod balance unread in this session; the runpod-jobs workflow reads it (preflight-spend --require "
              "runpod --runpod-requests) and refuses the request before any pod if it does not cover the need.")


ENVELOPE_LEDGER_ENV, ENVELOPE_POLICY_ENV = "EAV_PROVIDER_LEDGER", "EAV_PROVIDER_POLICY"


_DRILL_SAID = [None]


def _ceil_cent(x) -> Decimal:
    """The true value rounded up to the cent (never through a six-place rounding first)."""
    return Decimal(repr(float(x))).quantize(Decimal("0.01"), rounding=ROUND_CEILING)


def _envelope_paths():
    """(provider ledger, policy) of the pilot envelope: the shared defaults (provider_spend.DEFAULT_LEDGER and
    DEFAULT_POLICY). EAV_PROVIDER_LEDGER / EAV_PROVIDER_POLICY (empty = default) are refused when they differ from the
    defaults, unless the code runs under pytest (PYTEST_CURRENT_TEST) or EAV_PROVIDER_LEDGER_DRILL=1 is set; a drill
    names the file in use on every command, so an exported variable can never quietly move a production reservation."""
    from . import provider_spend as ps
    ledger = Path(os.environ.get(ENVELOPE_LEDGER_ENV) or ps.DEFAULT_LEDGER)
    policy = Path(os.environ.get(ENVELOPE_POLICY_ENV) or ps.DEFAULT_POLICY)
    if (ledger, policy) == (ps.DEFAULT_LEDGER, ps.DEFAULT_POLICY):
        return ledger, policy
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return ledger, policy
    if os.environ.get("EAV_PROVIDER_LEDGER_DRILL") != "1":
        raise Stop(f"{ENVELOPE_LEDGER_ENV} or {ENVELOPE_POLICY_ENV} points the pilot envelope away from the programme's "
                   "ledger and policy; that is refused outside tests. Nothing was reserved or written.",
                   f"Unset them, or set EAV_PROVIDER_LEDGER_DRILL=1 for a drill", code=3)
    if _DRILL_SAID[0] != (ledger, id(sys.stdout)):
        _DRILL_SAID[0] = (ledger, id(sys.stdout))
        print(f"DRILL: provider ledger {ledger}, not the programme's ledger")
    return ledger, policy


_SECTION_S_ENVELOPE_MARK = " | section_s authority "


def _section_s_envelope_suffix(rec, job_id) -> str:
    """SR5-05: the section S authority tag of the RunPod dollar reservation, in the closed shape of the title ledger's tag
    (budget.check_authority: kind section_s, authority_sha256, contract_sha256 of the run), written as the last part of the
    reservation's model_version (the provider ledger's row has no field of its own for it). ValueError when the register
    holds no such run."""
    from . import budget
    _, run = colab_jobs._section_s_registered_job(rec, job_id)
    if run is None or run.get("route") != "runpod":
        raise ValueError(f"{job_id} is not the registered section S RunPod run")
    tag = budget.check_authority({"kind": "section_s", "authority_sha256": colab_jobs._SECTION_S_AUTHORITY,
                                  "contract_sha256": run.get("contract_sha256")})
    return _SECTION_S_ENVELOPE_MARK + json.dumps(tag, sort_keys=True, separators=(",", ":"))


def _envelope_runner_refusal(args, rec, job, req):
    """The runner's check, read-only (it never writes the provider ledger): a RunPod request runs only with a
    provider_key that is an open reservation in this checkout's provider ledger, and a worst case (rounded up to the
    cent) not above the reserved amount. Returns the reason to refuse, or None."""
    from . import provider_spend as ps
    key = req.get("provider_key")
    if not key:
        return ("the RunPod request carries no provider ledger key (made before the request counted the pilot "
                "envelope), so the envelope has not counted it")
    ledger_path, _ = _envelope_paths()
    try:
        st = ps.read_states(ledger_path, lock=False).get(key)
    except ps.Refusal as e:
        return f"the provider ledger cannot be read ({e})"
    if st is None:
        return f"{key} is not on the committed provider ledger of this checkout (commit the ledger with the request)"
    if st["released"] or st["settles"]:
        return f"{key} is not an open reservation on the provider ledger ({'released' if st['released'] else 'settled'})"
    res = st["reserve"]   # the row must be this job's own: an open reservation of another job carries nothing
    try:
        want = {"provider": "runpod", "project": "earnalism", "request_id": args.job_id,
                "candidate_sha256": sha256_file(job["notebook"]), "source_sha256": job["built_sha256"]}
    except (OSError, KeyError) as e:
        return f"the job's notebook or built inputs cannot be identified ({e})"
    wrong = [k for k, v in want.items() if not v or res.get(k) != v]
    if _is_section_s_job(rec, job):   # SR5-05: the section S tag is re-checked before the RunPod request is built
        try:
            suffix = _section_s_envelope_suffix(rec, args.job_id)
        except (ValueError, KeyError, TypeError, OSError) as e:
            return f"the section S authority tag of {key} cannot be computed ({e})"
        version = res.get("model_version")
        if not isinstance(version, str) or not version.endswith(suffix) or version.count(_SECTION_S_ENVELOPE_MARK) != 1:
            return f"{key} does not carry the section S authority tag; it is not a reservation under this authority"
    if wrong or key.rpartition("#")[0] != args.job_id:
        return (f"{key} is not this job's reservation: it differs in {', '.join(wrong) or 'its key'} (provider, "
                "project, request id, the notebook's hash and the built inputs' hash must all be this job's)")
    try:
        worst = _ceil_cent(_plan_or_stop(args, _ledger(rec, args), job, "runpod")["worst_usd"])
    except Stop as e:
        return f"the run's worst case cannot be computed ({e.args[0] if e.args else e})"
    reserved = Decimal(st["reserve"]["worst_case_usd"])
    if worst > reserved:
        return f"the run's worst case US${worst} is above the US${reserved} reserved as {key}"
    return None


def _envelope_open(ledger_path, key) -> bool:
    """True when `key` is reserved on the provider ledger and neither settled nor released."""
    from . import provider_spend as ps
    try:
        st = ps.read_states(ledger_path).get(key)
    except ps.Refusal:
        return False
    return bool(st) and not st["released"] and not st["settles"]


def _envelope_reserve(args, rec, job, plan, old=None) -> dict:
    """RunPod only: reserve the job's worst case (rounded up to the cent, priced at the dearest GPU class of the
    job) on the shared provider ledger (provider runpod, request id = the job id, the next attempt) before anything
    else is written. A refusal (no receipt, no baseline, hard limit, attempts used up, an open earlier attempt)
    stops with the ledger's reasons. An earlier request of this job that was refused before any pod could exist has
    its open row released first (the attempt number it used stays used)."""
    from . import provider_spend as ps
    ledger_path, policy_path = _envelope_paths()
    if old is not None:
        _envelope_release_unstarted(old)
    try:
        tag_suffix = _section_s_envelope_suffix(rec, args.job_id) if _is_section_s_job(rec, job) else ""
        policy = ps.load_policy(policy_path)
        table = runpod_run.usd_rates(_modal_rates(args, _ledger(rec, args)))
        gpu = max(plan["gpus"], key=lambda c: table[c])   # the class whose ceiling prices the worst case
        units = _ceil_cent(plan["worst_usd"])
        done = [int(k.rpartition("#")[2]) for k in ps.read_states(ledger_path)
                if k.rpartition("#")[0] == args.job_id and k.rpartition("#")[2].isdigit()]
        r = ps.reserve(ledger_path, policy, provider="runpod", project="earnalism", request_id=args.job_id,
                       attempt=max(done, default=0) + 1, model=gpu,
                       model_version=f"runpod secure cloud; classes {', '.join(plan['gpus'])}; worst case priced at "
                                     "the dearest ceiling" + tag_suffix,
                       candidate_sha256=sha256_file(job["notebook"]), source_sha256=job["built_sha256"],
                       request={"units": format(units, "f")}, readiness=None)
    except (OSError, ValueError, KeyError, ps.Refusal) as e:
        raise Stop(f"not requested: the pilot envelope cannot be counted ({e}). Nothing was reserved or written.",
                   f"Fix it, then rerun; see docs/media-studio/spend/README.md", code=3)
    if r["verdict"] == "refused" or r.get("duplicate"):
        why = "; ".join(r["reasons"]) or "this attempt was reserved already"
        raise Stop(f"not requested: the pilot envelope (provider ledger) refused it: {why}. Nothing was reserved or "
                   "written.", "Hold the job and ask the owner; never run a RunPod job the envelope has not counted",
                   code=3)
    return {"key": r["key"], "units": format(units, "f"), "ledger": ledger_path, "policy": policy_path}


def _envelope_undo(envelope, why):
    """The command failed after the envelope reservation and before any pod could exist: release it. Best effort;
    the original error is what the operator sees."""
    if not envelope:
        return
    from . import provider_spend as ps
    try:
        r = ps.release(envelope["ledger"], envelope["key"], reason=f"never sent: {why}")
        print(f"Pilot envelope: {envelope['key']} released ({why})." if r["ok"] else
              f"Pilot envelope: {envelope['key']} could not be released ({'; '.join(r['reasons'])}); release it with "
              f"`{PROG} provider-spend release --key {envelope['key']} --reason \"<why>\"`.")
    except Exception as e:
        print(f"Pilot envelope: {envelope['key']} could not be released ({e}); it stays counted at its worst case.")


def _envelope_request(rec, job_id):
    """(request, key) of a RunPod request that carries a provider ledger key; (None, None) otherwise; (request, None)
    for a RunPod request made before the envelope was counted by the request (no key)."""
    path = modal_requests.request_path(rec.root, job_id)
    try:
        req = modal_requests.read_request(path) if path.is_file() else None
    except (OSError, ValueError):
        req = None
    if req is None or modal_requests.backend(req) != "runpod":
        return None, None
    if _envelope_foreign_key(req):
        return None, None
    return req, req.get("provider_key")


def _envelope_foreign_key(req) -> bool:
    """True, with one printed line, when the request's provider key names another job's reservation (a request file
    edited by hand): nothing on the provider ledger is released, settled or billed through such a key."""
    key = req.get("provider_key")
    if not key or key.rpartition("#")[0] == req.get("job_id"):
        return False
    print(f"Pilot envelope: request {req.get('job_id')} carries the provider key {key}, which is not its own; the "
          "provider ledger is not touched through it. Tell the owner.")
    return True


def _envelope_release_unstarted(req) -> bool:
    """A request refused before any pod could exist (no modal_contacted_at, not an abandoned one) frees its open
    provider row. Anything else stays counted at its worst case."""
    key = req.get("provider_key")
    if (not key or modal_requests.backend(req) != "runpod" or req.get("status") != modal_requests.REFUSED
            or req.get("modal_contacted_at") or str(req.get("error") or "").startswith("abandoned")):
        return False
    if _envelope_foreign_key(req):
        return False
    from . import provider_spend as ps
    ledger_path, _ = _envelope_paths()
    if not _envelope_open(ledger_path, key):
        return False
    r = ps.release(ledger_path, key, reason="request refused before any pod could exist")
    print(f"Pilot envelope: {key} released (the request was refused before RunPod was contacted)." if r["ok"] else
          f"Pilot envelope: {key} could not be released: {'; '.join(r['reasons'])}")
    return r["ok"]


def _envelope_settle_import(rec, job_id, ledger):
    """import, RunPod request with a key: settle the provider row at the run's recorded estimate (outcome ok, usage =
    the estimate rounded up to the cent, not reconciled). A run that did not end ok keeps its worst case."""
    req, key = _envelope_request(rec, job_id)
    if req is None:
        return
    if not key:
        print(f"Request {job_id} was made before the request counted the pilot envelope (no provider ledger key): "
              "the provider ledger is not touched here.")
        return
    from . import provider_spend as ps
    ledger_path, policy_path = _envelope_paths()
    row = next((r for r in ledger.modal_rows(job_id=job_id) if r["run_id"] == req.get("pending_run_id")), None)
    if row is None or row["status"] != "ok":
        print(f"Pilot envelope: {key} stays counted at its worst case (the run did not end ok on the ledger).")
        return
    try:
        st = ps.read_states(ledger_path).get(key)
        if st is None or st["released"]:
            print(f"Pilot envelope: {key} is {'released' if st else 'not on the provider ledger'}; nothing settled.")
            return
        if st["settles"] and st["settles"][-1]["outcome"] == "ok":
            print(f"Pilot envelope: {key} is already settled; nothing settled again.")
            return
        units = _ceil_cent(row["usd"])
        r = ps.settle(ledger_path, ps.load_policy(policy_path), key, outcome="ok", usage={"units": format(units, "f")})
    except (OSError, ValueError, ps.Refusal) as e:
        r = {"ok": False, "reasons": [str(e)]}
    print(f"Pilot envelope: {key} settled at the recorded estimate US${r['counted_usd']} (not yet reconciled with the "
          f"console bill; modal-settle records it)." if r["ok"] else
          f"Pilot envelope: {key} was NOT settled ({'; '.join(r['reasons'])}); it stays counted at its worst case. "
          f"Settle it: {PROG} provider-spend settle --key {key} --outcome ok --usage '{{\"units\": \"<US$>\"}}'")


def _envelope_bill(rec, ledger, job_id, changed, usd):
    """modal-settle, RunPod request with a key: the console bill goes on the provider row (billed_usd)."""
    req, key = _envelope_request(rec, job_id)
    if req is None:
        return
    if req.get("pending_run_id") not in changed:
        print(f"Pilot envelope: the bill was entered for run {', '.join(changed)}, not this request's run "
              f"{req.get('pending_run_id')}; nothing was recorded on the provider ledger"
              + (f". If it belongs to {key}: {PROG} provider-spend settle --key {key} --outcome ok --billed-usd <billed>"
                 if key else "."))
        return
    if not key:
        print(f"Request {job_id} was made before the request counted the pilot envelope (no provider ledger key): "
              "the provider ledger is not touched here.")
        return
    from . import provider_spend as ps
    ledger_path, policy_path = _envelope_paths()
    row = next((r for r in ledger.modal_rows(job_id=job_id) if r["run_id"] == req["pending_run_id"]), None)
    try:
        r = ps.settle(ledger_path, ps.load_policy(policy_path), key,
                      outcome="ok" if row and row["status"] == "ok" else "failed", billed_usd=format(Decimal(str(usd)), "f"))
    except (OSError, ValueError, ps.Refusal) as e:
        r = {"ok": False, "reasons": [str(e)]}
    print(f"Pilot envelope: {key} billed US${r['billed_usd']} recorded; it now counts US${r['counted_usd']}." if r["ok"]
          else f"Pilot envelope: {key} bill NOT recorded ({'; '.join(r['reasons'])})."
          + (f" The provider ledger keeps the earlier reconciled bill and cannot be rewritten; the title ledger now holds "
             f"US${usd:.4f}, so the two ledgers differ. Tell the owner: the correction is a decision of theirs, "
             "recorded with the evidence in docs/media-studio/spend/README.md." if any("reconciled" in x for x in r["reasons"])
             else ""))


def _rates_doc(rec) -> dict:
    """The rates.json the title's orchestrate.json names, else production/audiovisual/rates.json, else {}."""
    try:
        return _plan_rates(argparse.Namespace(rates=None), _title_config(rec.root)) or {}
    except (Stop, OSError, ValueError, TypeError):
        p = rec.root.resolve().parent / "rates.json"
        return _json(p) if p.is_file() else {}


def _abandon_request(args):
    """modal-request --abandon: a `running` request whose result never came back (the runner was
    lost) is refused, so the job can be requested again. A lost status never resubmits blindly:
    - refused while modal_contacted_at is set (Modal was reached: wait for the result, or reconcile
      with modal-settle);
    - refused until modal_requests.ABANDON_AFTER_S (the workflow's 300-minute job timeout plus 30
      minutes) have passed since the request was marked running (running_at; requested_at on a
      request from before running_at was recorded), so the lost run is certainly over;
    - its pending row is never released: the runner may have reached Modal without pushing
      modal_contacted_at, so the row keeps counting at its worst-case forecast until the owner
      settles it from the Modal bill (modal-settle --run, 0 when nothing was billed). The job stays
      moved to Modal (its CU reservation stays released)."""
    rec = _record(args.root)
    if args.colab_units is not None:
        raise Stop("--colab-units does not go with --abandon", "Drop --colab-units")
    if not modal_requests.valid_job_id(args.job_id):
        raise Stop(f"job id {args.job_id!r} does not match {modal_requests.JOB_ID_RE.pattern}",
                   f"{PROG} status --root {rec.root}")
    if not (args.reason or "").strip():
        raise Stop("--abandon needs --reason", f"{PROG} modal-request {args.job_id} --root {rec.root} "
                   "--abandon --reason \"<why it never reached Modal>\"")
    path = modal_requests.request_path(rec.root, args.job_id)
    if not path.is_file():
        raise Stop(f"no request file {path}", f"{PROG} status --root {rec.root}")
    req = modal_requests.read_request(path)
    if req["job_id"] != args.job_id or req["status"] != "running":
        raise Stop(f"request {path} is {req['status']}; only a running request is abandoned",
                   f"{PROG} status --root {rec.root}")
    if req.get("modal_contacted_at"):
        raise Stop(f"request {args.job_id} contacted Modal at {req['modal_contacted_at']}; it may have "
                   "been billed and is never abandoned",
                   f"Wait for the workflow's result, or reconcile from the Modal bill: {PROG} "
                   f"modal-settle {args.job_id} --root {rec.root} --usd <billed>")
    since = budget._when(req.get("running_at") or req.get("requested_at"))
    age = (datetime.now(timezone.utc) - since).total_seconds() if since else None
    if age is None or age < modal_requests.ABANDON_AFTER_S:
        wait = modal_requests.ABANDON_AFTER_S // 60
        raise Stop(f"request {args.job_id} was marked running "
                   + (f"{age / 60:.0f} minutes ago" if age is not None else "at an unknown time")
                   + f"; its run may still be running (the workflow job may run 300 minutes). Nothing was "
                   "changed and nothing is resubmitted.",
                   f"Check the modal-jobs run in GitHub Actions; abandon only {wait} minutes after it was marked "
                   "running, when the run is certainly over")
    ledger = _ledger(rec, args)
    run_id = req.get("pending_run_id")
    pending = [r["run_id"] for r in ledger.pending_modal_runs(args.job_id)]
    req.update(status=modal_requests.REFUSED, finished_at=modal_requests.now(),
               error=f"abandoned: {args.reason.strip()}; the pending row {run_id} stays counted until "
               "it is settled from the Modal bill")
    modal_requests.write_request(path, req)
    kept = (f"its pending row {run_id} stays counted at its worst case ({next(r['usd'] for r in ledger.modal_rows(job_id=args.job_id) if r['run_id'] == run_id):.4f} USD)"
            if run_id in pending else f"its row {run_id} was no longer pending and was left as it is")
    print(f"Request {args.job_id} abandoned (refused): this request's run recorded no Modal contact "
          f"(no modal_contacted_at on the branch), but a lost runner may have reached Modal without "
          f"pushing it, so {kept}; the job stays moved to Modal.")
    earlier = [r for r in ledger.modal_rows(job_id=args.job_id) if r["run_id"] != run_id]
    if earlier:
        print("Earlier Modal rows of this job are kept as they are: " + ", ".join(
            f"{r['run_id']} {r['status']}{' billed' if r.get('billed') else ''} {r['usd']:.4f} USD"
            for r in earlier) + ".")
    print(f"Check the Modal dashboard (app {modal_run.APP_NAME}) for a run of this request, then record what "
          f"it billed (0 if none): {PROG} modal-settle {args.job_id} --root {rec.root} --usd <billed> "
          f"--run {run_id}")
    print(f"Then: commit {path} with the ledger {ledger.path} and push; a new request may follow")


def _req_prefix(rec, req) -> str:
    """The request's own R2 prefix (older requests: the job prefix they recorded)."""
    return req.get("r2_prefix") or modal_requests.r2_prefix(rec.data["title_slug"], req["job_id"])


def cmd_r2_upload(args):
    """The workflow, after modal-run --request: upload the job folder to the private R2 bucket, read
    every object back, and finish the request (done/failed/hard_stopped, seconds, usd, files with
    sha256). The request is finished even when the upload fails, so the spend is never lost."""
    rec = _record(args.root)
    path = modal_requests.request_path(rec.root, args.job_id)
    req = modal_requests.read_request(path)
    if req["status"] not in modal_requests.OPEN:
        raise Stop(f"request {path} is already {req['status']}",
                   f"{PROG} modal-fetch {args.job_id} --root {rec.root}")
    run = req.get("run") or {}
    prefix = _req_prefix(rec, req)
    status = modal_requests.RUN_TO_REQUEST.get(run.get("status"), "failed")
    error = run.get("error") if run else "modal-run recorded no result"
    files, upload_error = [], None
    try:
        files = modal_requests.upload_folder(Path(args.source), prefix, modal_requests.default_opener(),
                                             os.environ.get(modal_requests.TOKEN_ENV) or None)
    except modal_requests.R2Error as e:
        upload_error = f"upload: {e}"
        status, error = "failed", f"{error}; {upload_error}" if error else upload_error
    req.update(status=status, seconds=run.get("seconds"), usd=run.get("usd"), error=error,
               r2_prefix=prefix, files=files,
               finished_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    modal_requests.write_request(path, req)
    print(f"Request {args.job_id}: {status}; {len(files)} verified file(s) under "
          f"r2://{modal_requests.R2_BUCKET}/{prefix}")
    try:  # the copy modal-fetch reads if the request cannot be pushed back to the branch
        modal_requests.put_result(prefix, req, modal_requests.default_opener(),
                                  os.environ.get(modal_requests.TOKEN_ENV) or None)
    except modal_requests.R2Error as e:
        upload_error = upload_error or f"result copy: {e}"
        print(f"The R2 copy {modal_requests.RESULT_NAME} was not written: {e}")
    if upload_error:
        raise Stop(upload_error, "Commit the request and the ledger anyway (the spend is recorded)")


def cmd_r2_probe(args):
    """The workflow, before the paid run: PUT, list, GET and DELETE a probe object under the job's
    R2 prefix with the runner's token. On failure the request is refused and its pending row
    released, so Modal is never paid for outputs that could not be uploaded."""
    rec = _record(args.root)
    path = modal_requests.request_path(rec.root, args.job_id)
    req = modal_requests.read_request(path)
    if req["status"] not in modal_requests.OPEN:
        raise Stop(f"request {path} is {req['status']}; only an open request is probed",
                   f"{PROG} status --root {rec.root}")
    prefix = _req_prefix(rec, req)
    try:
        key = modal_requests.probe(prefix, modal_requests.default_opener(),
                                   os.environ.get(modal_requests.TOKEN_ENV) or None)
    except modal_requests.R2Error as e:
        _refuse_request(_ledger(rec, args), path, f"R2 probe failed: {e}")
        raise Stop(f"R2 probe failed: {e}. The request is refused, its pending row released and the "
                   "job's CU reservation restored; Modal was not contacted.", "Fix the R2 token or API access, then modal-request again")
    print(f"R2 probe ok: put, listed, read back and deleted r2://{modal_requests.R2_BUCKET}/{key}")


def cmd_modal_inputs(args):
    """The workflow, before modal-run: put the request's inputs.zip (recorded by modal-request as
    `inputs`: {key, sha256, bytes} in the private R2 media store) at the job's inputs.zip path and
    verify its sha256. A request without `inputs` (written before 12 Dec 2026) uses the checkout's
    file as before. On failure the request is refused before Modal is contacted."""
    from . import mediastore
    rec = _record(args.root)
    path = modal_requests.request_path(rec.root, args.job_id)
    req = modal_requests.read_request(path)
    if req["status"] not in modal_requests.OPEN:
        raise Stop(f"request {path} is {req['status']}; only an open request gets its inputs",
                   f"{PROG} status --root {rec.root}")
    if "inputs" not in req:
        print(f"Request {args.job_id} records no inputs in R2 (an older request): modal-run uses the "
              "checkout's inputs.zip")
        return
    job = next((j for j in _jobs(rec) if j["job_id"] == args.job_id), None)
    try:
        if job is None or not job.get("inputs_zip"):
            raise mediastore.MediaError(f"job {args.job_id} has no inputs.zip on record")
        how = mediastore.fetch_inputs(req["inputs"], job["inputs_zip"], mediastore.Bucket())
    except (mediastore.MediaError, modal_requests.R2Error, OSError) as e:
        _refuse_request(_ledger(rec, args), path, f"inputs fetch failed: {e}")
        raise Stop(f"inputs fetch failed: {e}. The request is refused, its pending row released and the "
                   "job's CU reservation restored; Modal was not contacted.",
                   "Check the media store (media-check), then modal-request again")
    print(f"Inputs {how}: {job['inputs_zip']} ({req['inputs']['bytes']} bytes, sha256 "
          f"{req['inputs']['sha256']}) from r2://{modal_requests.R2_BUCKET}/{req['inputs']['key']}")


def cmd_modal_replay(args):
    """The workflow, when a push-back rebase conflicts: on the freshly fetched branch, re-apply this
    job's saved request file and its own ledger entry, and make its rows exactly the saved ones (a
    released row is never resurrected); every other job's entry and rows in the newer ledger are
    kept."""
    rec = _record(args.root)
    _ledger(rec, args)  # the pinned ledger, as every command checks it
    try:  # the same stdlib function the publish script runs (python3 -S -m eav.modal_requests replay)
        req = modal_requests.replay(args.job_id, rec.root, args.saved)
    except ValueError as e:
        raise Stop(str(e), "Pass the right --saved")
    print(f"Replayed request {args.job_id} ({req['status']}) and its ledger rows onto the current tree.")


def _fetchable_request(rec, args, path):
    """The branch request; if it is still open (the workflow could not push it back), the finished
    copy of this same request (same pending_run_id) that the workflow uploaded to the request's R2
    prefix as _request-result.json."""
    if not path.is_file():
        raise Stop(f"no request file {path}", f"Pull {modal_requests.BRANCH}; {PROG} status --root {rec.root}")
    req = modal_requests.read_request(path)
    if req["status"] not in modal_requests.OPEN:
        return req, False
    try:
        copy = modal_requests.get_result(_req_prefix(rec, req), modal_requests.default_opener())
    except modal_requests.R2Error as e:
        raise Stop(f"the R2 copy of request {args.job_id} is unreadable: {e}",
                   f"Pull {modal_requests.BRANCH} and rerun")
    if copy is not None and copy.get("job_id") == args.job_id \
            and copy.get("pending_run_id") == req.get("pending_run_id") \
            and copy["status"] not in modal_requests.OPEN:
        return copy, True
    raise Stop(f"request {args.job_id} is {req['status']}; the workflow has not finished it",
               f"Pull {modal_requests.BRANCH} and rerun once the request is done")


def cmd_modal_fetch(args):
    """Download a finished request's job folder from the private R2 bucket and verify every file's
    sha256 against the request. Never imports: the printed command does."""
    rec = _record(args.root)
    path = modal_requests.request_path(rec.root, args.job_id)
    req, from_r2 = _fetchable_request(rec, args, path)
    if from_r2:
        print(f"The branch request is stale; using the R2 copy ({req['status']}). Merge "
              f"{modal_requests.FALLBACK_BRANCH.format(job_id=args.job_id)} (or its -run-<id> "
              "variant named in the workflow log: the request and the ledger rows of this run) "
              "before import.")
    if req["status"] == modal_requests.REFUSED:
        _envelope_release_unstarted(req)
        raise Stop(f"request {args.job_id} was refused before Modal was contacted: {req.get('error')}",
                   f"Hold for the owner; then {PROG} modal-request {args.job_id} --root {rec.root} ...")
    if not req.get("files"):
        raise Stop(f"request {args.job_id} is {req['status']} with no uploaded files "
                   f"({req.get('error')})", f"{PROG} close {args.job_id} --root {rec.root} --reason "
                   "\"<what happened>\" (its Modal spend is on the ledger), or request it again")
    if args.into:
        dest = Path(args.into)
    else:
        downloads = rec.root / ".downloads"
        downloads.mkdir(parents=True, exist_ok=True)
        if not (downloads / ".gitignore").is_file():  # the outputs are never committed
            (downloads / ".gitignore").write_text("*\n", encoding="utf-8")
        dest = downloads / args.job_id
    prefix = _req_prefix(rec, req)
    try:
        modal_requests.fetch_folder(prefix, req["files"], dest, modal_requests.default_opener())
    except modal_requests.R2Error as e:
        raise Stop(f"fetch refused: {e}; nothing was written to {dest}",
                   f"Rerun {PROG} modal-fetch {args.job_id} --root {rec.root}; never copy files in by hand")
    print(f"Fetched {len(req['files'])} verified file(s) of {req['status']} request {args.job_id} "
          f"into {dest}. Nothing was imported.")
    print(f"Then: {PROG} import {args.job_id} --root {rec.root} --from {dest} (units come from the "
          "Modal rows)")


def _run_month(rec, job_id, run_id) -> str:
    """The UTC month a released row billed after all counts in (budget.Ledger.bill_modal_run
    prefers the month the ledger recorded when it released the row): the month of the request
    that issued run_id (its requested_at), else the current month (no record of the run)."""
    path = modal_requests.request_path(rec.root, job_id)
    if run_id and path.is_file():
        try:
            req = modal_requests.read_request(path)
        except (OSError, ValueError):
            req = None
        at = (req or {}).get("requested_at")
        if req and req.get("pending_run_id") == run_id and isinstance(at, str) \
                and re.fullmatch(r"\d{4}-\d\d", at[:7]):
            return at[:7]
    return _month()


def cmd_modal_settle(args):
    """Reconcile a job's Modal row(s) with the amount the Modal dashboard billed: its pending
    (interrupted) rows, else its one finished row still holding the estimate, or the row --run
    names (pending or finished). The row records billed: true and keeps estimated_usd; the caps
    read the rows."""
    rec = _record(args.root)
    ledger = _ledger(rec, args)
    try:
        budget._check_units(args.usd)
        changed = ledger.bill_modal_run(args.job_id, args.usd, args.run,
                                        month=_run_month(rec, args.job_id, args.run),
                                        at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    except ValueError as e:
        raise Stop(str(e), "Pass --usd as the amount billed, >= 0, and --run <run_id> to pick a row")
    except KeyError:
        raise Stop(f"job {args.job_id} has no pending or unbilled Modal run on the ledger",
                   f"Name the row to correct: {PROG} modal-settle {args.job_id} --root {rec.root} "
                   "--usd <billed> --run <run_id>")
    months = sorted({m["modal_spend"] for m in ledger._modal_records() for r in m["rows"]
                     if r.get("run_id") in changed})
    print(f"Reconciled Modal run(s) {', '.join(changed)} of job {args.job_id} at {args.usd:.4f} USD "
          f"billed (counts against the Modal dollar caps only, in {', '.join(months)}).")
    _envelope_bill(rec, ledger, args.job_id, changed, args.usd)


_ENDINGS = {"supersede": ("superseding", "superseded"), "close": ("closing", "closed")}


def _supersede_group(args):
    """supersede --group: every chunk of the group that is neither imported nor ended is superseded
    together (each with its own R23 intent/settle/result), so a rerun finishes an interrupted one."""
    rec = _record(args.root)
    job = next((j for j in _jobs(rec) if j["job_id"] == args.job_id), None)
    group = _find(rec, args.job_id) if job is None else _find(rec, (job["chunk"] or {}).get("group"))
    if group is None or "of" not in group:
        raise Stop(f"{args.job_id} is not a chunk or chunk group",
                   f"Drop --group: {PROG} supersede {args.job_id} --root {rec.root} --reason \"...\"")
    todo = [c["job_id"] for c in group["all_chunks"] if not c["imported"] and not _ended(c)]
    if not todo:
        raise Stop(f"chunk group {group['job_id']} has no never-run chunk left to supersede",
                   f"{PROG} status --root {rec.root}")
    ledger = _ledger(rec, args)
    ran = [j for j in todo if ledger.is_modal_job(j)]
    if ran:  # checked for every chunk before any write: a group is never half superseded
        raise Stop(f"chunk(s) {', '.join(ran)} of group {group['job_id']} ran on Modal; supersede is "
                   "for never-run jobs and nothing was superseded",
                   f"Close each chunk that ran: {PROG} close <chunk id> --root {rec.root} --reason "
                   "\"...\", then rebuild only it with --replace-chunk")
    for job_id in todo:
        _end_job(args, "supersede", job_id)


def _end_job(args, how, job_id=None):
    """supersede (never ran: settle 0) or close (ran, not imported: settle the ACTUAL units).

    R23: the intent is recorded first as a pending event, then the ledger is settled, then the
    final event is written; rerunning the same command after any failure finishes it.
    A chunk is superseded only with its whole group (supersede --group); close is per chunk."""
    pending_result, final = _ENDINGS[how]
    rec = _record(args.root)
    job_id = job_id or args.job_id
    job = next((j for j in _jobs(rec) if j["job_id"] == job_id), None)
    if job is None:
        raise Stop(f"unknown job {job_id}", f"{PROG} status --root {rec.root}")
    section_s = _is_section_s_job(rec, job)
    if how == "supersede" and section_s:
        raise Stop(f"job {job_id} is the section S job; it is never superseded. The only way to release its one run is "
                   "the recorded six-attempt no-GPU void (colab_jobs.record_section_s_void), then the RunPod replacement",
                   f"Nothing was changed: {PROG} status --root {rec.root}")
    if how == "supersede" and job["chunk"] and not getattr(args, "group", False):
        raise Stop(f"job {job_id} is chunk {job['chunk']['index']} of {job['chunk']['of']} of group "
                   f"{job['chunk']['group']}; one chunk is never superseded alone (the group would "
                   "stay incomplete forever)",
                   f"Supersede every never-run chunk of the group together: {PROG} supersede {job_id} "
                   f"--root {rec.root} --group --reason \"<why they never ran>\"")
    if job["imported"]:
        raise Stop(f"job {job_id} was imported; its outputs and spend stay on record",
                   f"{PROG} status --root {rec.root}")
    if _ended(job):
        raise Stop(f"job {job_id} is already {'superseded' if job['superseded'] else 'closed'}",
                   f"{PROG} status --root {rec.root}")
    events = rec.data["events"]
    pending = [e for e in events if e["stage"] == "job" and e["detail"].get("job_id") == job_id
               and e["result"] in ("superseding", "closing")]
    if pending and pending[-1]["result"] != pending_result:
        raise Stop(f"job {job_id} has an unfinished {pending[-1]['result'][:-3]}e; finish that one",
                   f"Rerun {PROG} {'close' if how == 'supersede' else 'supersede'} {job_id} "
                   f"--root {rec.root}")
    if not args.reason.strip():
        raise Stop("a reason is required", f"Pass --reason \"<{'why it never ran' if how == 'supersede' else 'what happened'}>\"")
    if how == "supersede" and (_exchange_events(rec, job_id, "modal_submitted") or _open_request(rec, job_id)):
        raise Stop(f"job {job_id} was sent to Modal and may have run; it is never superseded (supersede is "
                   "for jobs that never ran)", f"{PROG} status --root {rec.root}, then {PROG} "
                   f"close {job_id} --root {rec.root} --reason \"<what happened>\" once its request has finished")
    ledger = _ledger(rec, args)
    if how == "close":
        _no_pending_modal(rec, ledger, job_id, "closed")
        if section_s:   # R3-02: a closed section S job has run: spend the register before any CU is settled
            register, run = _section_s_run_of(rec, job_id)
            if run["state"] == "void":   # R4-01, R4-02: a void run never ran
                if len(register["runs"]) < 2:
                    raise Stop(f"job {job_id} is the voided section S Colab run and its RunPod replacement is not "
                               "built yet; closing it now would make the replacement impossible and lose the one "
                               "run with nothing generated. Nothing was settled.",
                               "Build the RunPod replacement first, then close this job at 0 units; or hold for the "
                               "owner")
                try:
                    void_units = budget._check_units(_modal_units(ledger, job_id, args.units))
                except ValueError as e:   # unknown or unparsable units fail closed
                    raise Stop(f"job {job_id} is a voided section S run and its units are not a valid number: {e}. "
                               "Nothing was settled.", "Pass --units 0, or hold for the owner")
                if void_units > 0:
                    raise Stop(f"job {job_id} is a voided section S run (it never ran) and cannot be closed with "
                               "units above 0: that contradicts the void. Nothing was settled.",
                               "Hold for the owner: units spent on a voided run contradict the six no-GPU attempts")
            if run["state"] != "void":   # a void run never ran; closing it must not spend the replacement
                try:
                    colab_jobs.mark_section_s_closed(rec, job_id)
                except ValueError as e:
                    raise Stop(f"job {job_id} is a section S job and its run could not be marked spent: {e}. Nothing "
                               "was settled.", "Hold for the owner: never close section S without spending its register")
    if how == "supersede" and ledger.is_modal_job(job_id):
        raise Stop(f"job {job_id} ran on Modal; supersede is for never-run jobs",
                   f"{PROG} close {job_id} --root {rec.root} --reason \"...\" (--units only for "
                   "Colab work after the move to Modal)")
    units = 0 if how == "supersede" else budget._check_units(_modal_units(ledger, job_id, args.units))
    entry = next((e for e in ledger._load() if e["job_id"] == job_id), None)
    # an entry an older HTTPS-route submit left ("modal" on the entry) settles at its recorded dollar forecast (fail
    # closed: the most it was allowed to cost); `eav modal-reconcile` records the real bill
    usd = (entry.get("modal") or {}).get("usd_forecast") if entry else None
    if pending:
        recorded = pending[-1]["detail"]["units"]
        if recorded != units:
            raise Stop(f"the interrupted {how} of {job_id} recorded {recorded:g} CU; it is finished "
                       "with the recorded units, never re-decided",
                       f"Rerun with --units {recorded:g}" if how == "close" else "Rerun supersede")
    else:
        if entry is None or entry["state"] != "reserved":
            raise Stop(f"job {job_id} has no open reservation on the ledger "
                       f"({'missing' if entry is None else entry['state']}); nothing to settle",
                       f"{PROG} status --root {rec.root}")
        detail = {"job_id": job_id, "units": units, "reason": args.reason}
        if ledger.is_modal_job(job_id):
            detail["runner"] = "modal"
        rec.event("job", pending_result, detail)
    if entry is None:
        raise Stop(f"job {job_id} is missing from the ledger", f"{PROG} status --root {rec.root}")
    if pending and pending[-1]["detail"].get("usd") is not None:
        usd = pending[-1]["detail"]["usd"]
    if entry["state"] == "reserved":
        try:
            ledger.settle(job_id, units, **({"modal": {"usd_estimate": float(usd or 0.0),
                                                       "usd_basis": "the recorded dollar forecast (retired HTTPS route)",
                                                       "settled_by": "close"}}
                                                 if entry.get("modal") else {}))
        except budget.BudgetExceeded as e:
            raise Stop(f"not settled: {e}. The reservation stays open and the {how} is unfinished",
                       "Hold for the owner: never settle past a cap", code=3)
    elif entry["units"] != units:
        raise Stop(f"ledger entry {job_id} was settled at {entry['units']:g} CU, not {units:g}",
                   "Report this; never edit the ledger by hand")
    reason = pending[-1]["detail"]["reason"] if pending else args.reason
    if how == "supersede":
        rec.event("job", final, {"job_id": job_id, "reason": reason})
        print(f"Superseded {job['kind']} job {job_id}: reservation of {entry['units']:.2f} CU "
              "released (settled at 0). Do not run its notebook.")
        req, _ = _envelope_request(rec, job_id)
        if req is not None:
            _envelope_release_unstarted(req)
    else:
        detail = {"job_id": job_id, "units": units, "ran": True, "imported": False, "reason": reason}
        if ledger.is_modal_job(job_id):
            detail.update(runner="modal", usd=round(ledger.modal_job_usd(job_id)[0], 6))
            how_much = (f"{_settled_as(ledger, job_id, units)} (CU reservation "
                        f"{entry.get('reserved_units', entry['units']):.2f})")
        else:
            how_much = f"settled at the actual {units:g} CU (reserved {entry['units']:.2f} CU)"
            if entry.get("modal"):   # a legacy HTTPS-route entry: its dollar forecast
                detail["usd"] = float(usd or 0.0)
                how_much += f" and US${float(usd or 0.0):.2f} of Modal spend (its recorded forecast)"
        rec.event("job", final, detail)
        print(f"Closed {job['kind']} job {job_id}: it ran but is not imported; {how_much}. "
              "Its outputs are not on record.")
        req, key = _envelope_request(rec, job_id)
        if key:
            print(f"Pilot envelope: {key} stays counted at its worst case until the console bill is recorded "
                  f"({PROG} modal-settle).")


def _failed_on_modal(rec, ledger, job) -> bool:
    """The job's Modal run ended without a result to import: its request finished failed or
    hard_stopped, or (no request file) its latest Modal row is not ok."""
    path = modal_requests.request_path(rec.root, job["job_id"])
    if path.is_file():
        return modal_requests.read_request(path)["status"] in ("failed", "hard_stopped")
    rows = sorted(ledger.modal_rows(job_id=job["job_id"]), key=lambda r: ledger.run_number(r["run_id"]))
    return bool(rows) and rows[-1]["status"] not in ("ok", "pending")


def _finished_on_modal(ledger, job_id) -> bool:
    """The job's newest Modal row is ok: the run finished and its outputs can still be recovered
    (imported, or re-requested to resume from the volume when only the upload failed)."""
    rows = sorted(ledger.modal_rows(job_id=job_id), key=lambda r: ledger.run_number(r["run_id"]))
    return bool(rows) and rows[-1]["status"] == "ok"


def cmd_retire(args):
    """Retire a plain job or a whole chunk group that a newer build replaced: it stays on record
    (artifacts, events, ledger rows) but film, bundle-audio, reels, next_action and status never use
    it as current again. Allowed when every job of it is imported, closed or superseded, or failed
    on Modal (closed first here, settling its Modal spend); refused while any of them has a pending
    Modal row or an open request, and while the newest Modal row of one not yet ended is ok (a
    finished, paid run: re-request or import it) unless --discard-finished (the owner gives up
    those outputs)."""
    rec = _record(args.root)
    reason = (args.reason or "").strip()
    if not reason:
        raise Stop("a reason is required", f"{PROG} retire {args.job_id} --root {rec.root} --reason "
                   "\"<what replaced it>\"")
    job = next((j for j in _jobs(rec) if j["job_id"] == args.job_id), None)
    if job is not None and job["chunk"]:
        raise Stop(f"{args.job_id} is chunk {job['chunk']['index']} of {job['chunk']['of']} of group "
                   f"{job['chunk']['group']}; a group is retired as a whole",
                   f"{PROG} retire {job['chunk']['group']} --root {rec.root} --reason \"{reason}\"")
    group = None if job is not None else _find(rec, args.job_id)
    if job is None and (group is None or "of" not in group):
        raise Stop(f"unknown job or chunk group {args.job_id}", f"{PROG} status --root {rec.root}")
    members = [job] if job is not None else group["all_chunks"]
    todo = [m for m in members if not m["retired"]]
    if not todo:
        raise Stop(f"{args.job_id} is already retired", f"{PROG} status --root {rec.root}")
    ledger = _ledger(rec, args)
    to_close, discarded = [], []
    for m in todo:  # every check before any write: a group is never half retired
        jid = m["job_id"]
        pending = ledger.pending_modal_runs(jid)
        if pending:
            raise Stop(f"job {jid} has a pending Modal row ({', '.join(r['run_id'] for r in pending)}); "
                       "nothing was retired",
                       f"Wait for its request, or reconcile it: {PROG} modal-settle {jid} --root "
                       f"{rec.root} --usd <billed>; then rerun")
        if _open_request(rec, jid):
            raise Stop(f"job {jid} has an open Modal request; nothing was retired",
                       f"Wait for the workflow, then {PROG} modal-fetch {jid} --root {rec.root}")
        if m["unfinished"]:
            raise Stop(f"job {jid} has an unfinished supersede/close; nothing was retired",
                       f"Rerun that {PROG} supersede|close {jid} --root {rec.root} command first")
        if m["imported"] or m["closed"] or m["superseded"]:
            continue
        if _finished_on_modal(ledger, jid):
            if not getattr(args, "discard_finished", False):
                raise Stop(f"job {jid} finished on Modal (its newest Modal row is ok): its paid outputs "
                           "can still be recovered, and nothing was retired",
                           f"Re-request it to resume from the volume (a cold start, no new "
                           f"generation): {PROG} modal-request {jid} --root {rec.root} --colab-units "
                           f"<CU>, then modal-fetch and import; or import a downloaded copy: {PROG} "
                           f"import {jid} --root {rec.root} --from <folder>. Only the owner gives "
                           f"those outputs up: rerun retire with --discard-finished")
            discarded.append(jid)
            to_close.append(jid)
            continue
        if _failed_on_modal(rec, ledger, m):
            to_close.append(jid)
            continue
        raise Stop(f"job {jid} is still live (built, running or waiting to be imported); only an "
                   "imported, closed, superseded or failed job is retired, and nothing was retired",
                   f"Import it, or supersede (never ran) / close (ran) it first: {PROG} status "
                   f"--root {rec.root}")
    lost = {jid: ledger.modal_job_usd(jid)[0] for jid in discarded}
    for jid in to_close:  # failed (or discarded) on Modal: settle its spend as a close, then retire
        why = ("finished on Modal, outputs discarded by the owner (--discard-finished)"
               if jid in discarded else "failed on Modal")
        _end_job(argparse.Namespace(root=args.root, ledger=args.ledger, units=None, group=False,
                                    reason=f"{why}; retired: {reason}"), "close", jid)
    rec = _record(args.root)
    ids = [m["job_id"] for m in todo]
    detail = {"job_id": args.job_id, "jobs": ids, "reason": reason, "closed_here": to_close}
    if discarded:
        detail["discarded_finished"] = discarded
    rec.event("job", "retired", detail)
    failed = [j for j in to_close if j not in discarded]
    print(f"Retired {args.job_id} ({', '.join(ids)}): kept on record with its outputs, events and "
          "ledger rows, never used as current by film, bundle-audio, reels, next_action or status."
          + (f" Closed first (failed on Modal, spend settled): {', '.join(failed)}." if failed else "")
          + (" Discarded finished Modal run(s) (--discard-finished): "
             + ", ".join(f"{j} ({lost[j]:.4f} USD paid)" for j in discarded)
             + "; those finished outputs are given up, never imported, and the spend stays on the "
             "ledger." if discarded else ""))


def cmd_supersede(args):
    """Release a never-run job: settle its reservation at 0 and record job/superseded (R19).
    A chunk only with --group: every never-run chunk of its group together."""
    if args.group:
        return _supersede_group(args)
    _end_job(args, "supersede")


def cmd_close(args):
    """A job that ran but cannot be imported: settle its actual units, record job/closed (R23)."""
    _end_job(args, "close")


def _film_clip_items(rec, t) -> dict:
    """key -> {"job_id", "item"}: the items of the film's imported film_clips jobs (a later job replaces a key)."""
    found = {}
    for j in _jobs(rec):
        if j["kind"] != "film_clips" or j["target"] != t or not j["imported"] or _ended(j):
            continue
        if j["adopted"]:   # G1: an adoption's items carry the shot they are bound to
            items = _job_json(j).get("items") or []
        else:
            with zipfile.ZipFile(j["inputs_zip"]) as z:
                items = json.loads(z.read("job.json")).get("items") or []
        for item in items:
            found[item["key"]] = {"job_id": j["job_id"], "item": item}
    return found


def _motion_verdicts(rec, files, sid, n) -> dict:
    """I12: the motion gate verdict of each Wan take of a shot, {take key: notes} of those that need review.
    A take whose <key>.motion.json says pass false (a clear stutter or jump) does not enter the film unless its key
    has a reason in picks/gate-overrides.json {"<key>": "<reason>"} (the file the still gate uses). A missing,
    unreadable or edited motion.json (its sha256 differs from the one recorded at import), one with no recorded
    motion_gate artifact (N3: a sidecar of a job imported before the record), or one naming another clip (its "sha256")
    never passes silently: the take is gated again on demand, here, and that verdict is used. needs_review takes are returned so `film --shots`
    prints them and records them in the film's meta, and qc lists them."""
    allowed = {}
    path = rec.root / "picks" / "gate-overrides.json"
    if path.is_file():
        allowed = {k: v for k, v in _json(path).items() if isinstance(v, str) and v.strip()}
    recorded = {a["path"]: a["sha256"] for a in (getattr(rec, "data", None) or {}).get("artifacts", [])
                if a["kind"] == "motion_gate"}
    review = {}
    for f in files:
        mj = f.with_name(f.stem + ".motion.json")
        gate = None
        if mj.is_file() and recorded.get(_root_path(rec, mj)) == sha256_file(mj):
            try:
                gate = json.loads(mj.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                gate = None
        if isinstance(gate, dict) and gate.get("sha256") not in (None, sha256_file(f)):
            gate = None   # the verdict of another clip with this name
        if not isinstance(gate, dict) or not isinstance(gate.get("pass"), bool):
            print(f"Motion gate: {f.stem} has no readable recorded motion.json; gating it now.")
            gate = motiongate.gate_clip(f)
        notes = "; ".join(str(x) for x in gate.get("notes") or [])
        if gate["pass"] is False and f.stem not in allowed:
            raise Stop(f"scene {sid} shot {n}: take {f.stem} failed the motion gate ({notes or 'motion gate failed'})",
                       f"Re-seed the shot, pick another take in clip-picks.json, or record why it stands: a reason "
                       f"in {path} ({{\"{f.stem}\": \"<reason>\"}}). Contact sheet: "
                       f"{f.with_name(str(gate.get('contact_sheet') or f.stem + '.contact.png'))}")
        if gate.get("needs_review") or (gate["pass"] is False and f.stem in allowed):
            review[f.stem] = {"scene": sid, "shot": n, "notes": notes or "needs review",
                              **({"override": allowed[f.stem]} if f.stem in allowed else {}),
                              "contact_sheet": f.with_name(str(gate.get("contact_sheet") or f.stem + ".contact.png"))
                              .relative_to(rec.root).as_posix()}
    return review


# ---------------------------------------------------------------- face and eye gate (owner request 28 Nov 2026)
FACE_OVERRIDE_PREFIX = "faces:"   # picks/gate-overrides.json {"faces:<key>": "<reason>"}: a face fail stands


def _face_overrides(rec) -> dict:
    """{key: reason} of picks/gate-overrides.json "faces:<key>" entries. A value is a reason, or {"reason", "sha256"}:
    the sha256 form stands only for the very file the owner looked at (a regenerated take with the same key does not
    inherit it)."""
    path = rec.root / "picks" / "gate-overrides.json"
    if not path.is_file():
        return {}
    out = {}
    for k, v in _json(path).items():
        if not k.startswith(FACE_OVERRIDE_PREFIX):
            continue
        if isinstance(v, str) and v.strip():
            out[k[len(FACE_OVERRIDE_PREFIX):]] = {"reason": v}
        elif isinstance(v, dict) and str(v.get("reason") or "").strip():
            out[k[len(FACE_OVERRIDE_PREFIX):]] = {"reason": v["reason"], "sha256": v.get("sha256")}
    return out


def _override_for(overrides, key, sha):
    o = overrides.get(key)
    if o and (not o.get("sha256") or o["sha256"] == sha):
        return o["reason"]
    return None


def _expects_face(shot) -> bool:
    """The shot plan names a character here (bible_refs), or frames a person (close-up, medium)."""
    framing = str(shot.get("framing") or "").lower()
    return bool(shot.get("bible_refs")) or any(w in framing for w in ("close", "medium"))


def _root_path(rec, path) -> str:
    """A media path as the face record keeps it: root-relative when inside the title root, else absolute (a pick may
    name a file outside the root; relative_to would raise ValueError and stop qc with a traceback)."""
    path = Path(path)
    try:
        return path.resolve().relative_to(rec.root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _scene_face_media(rec, t, sid) -> tuple:
    """([{"scene", "shot", "kind": clip|still, "key", "path" (root-relative), "sha256", "expect_face"}], [why a shot's
    media could not be found]) of one scene as it would be assembled now: the Wan takes of each shot's picked chain and
    the operator's picked stills (the stills folder of the last assembly as a fallback)."""
    film_dir = rec.root / "film" / t
    plan = film_dir / "shots" / f"{sid}.json"
    if not plan.is_file():
        return [], [f"scene {sid} has no shot plan {plan.name}"]
    sp = _json(plan)
    picks_path = film_dir / "clip-picks.json"
    picks = _json(picks_path) if picks_path.is_file() else {}
    clip_items = None
    found, missing = [], []
    try:
        picked = _scene_picks(rec, t, sid)
    except Stop as e:
        picked = {}
        missing.append(str(e))

    def entry(n, kind, key, path, shot):
        return {"scene": sid, "shot": n, "kind": kind, "key": key, "path": _root_path(rec, path),
                "sha256": sha256_file(path), "expect_face": _expects_face(shot),
                **({"illustration": True} if shot.get("motion") == "sketch" else {})}
    for shot in sp.get("shots") or []:
        n = shot.get("n")
        if shot.get("motion") in shotplan.CLIP_MOTIONS:   # wan and hosted clips are judged alike (a sketch is listed, not gated)
            if clip_items is None:
                clip_items = _film_clip_items(rec, t)
            try:
                keys = film.pick_wan_clips([c["item"] for c in clip_items.values()], sid, n, picks)
            except ValueError as e:
                missing.append(f"shot {n}: {e}")
                continue
            for k in keys:
                f = rec.root / "film_clips" / clip_items[k]["job_id"] / "clips" / f"{k}.mp4"
                (found.append(entry(n, "clip", k, f, shot)) if f.is_file()
                 else missing.append(f"shot {n}: clip {f} is missing"))
        elif shot.get("motion") in ("glide", "static"):   # a hosted shot's picked still is only its start still
            stem = f"{sid}-{n}"
            if stem in picked:
                found.append(entry(n, "still", stem, picked[stem]["path"], shot))
                continue
            still = next((p for p in sorted((film_dir / "stills").glob(f"{stem}.*"))
                          if p.suffix.lower() in film.STILL_EXTS), None) if (film_dir / "stills").is_dir() else None
            (found.append(entry(n, "still", stem, still, shot)) if still else
             missing.append(f"shot {n}: no picked still {stem} in {film_dir / 'stills'} (assemble with film --shots)"))
    return found, missing


def _faceless_declared(out_dir, key) -> bool:
    """Whether `<out_dir>/<key>.face.json` was written by `facegate --expect-no-face` (the operator's declaration that
    the shot shows no person): a qc rerun keeps that declaration instead of overwriting the verdict as a plain one, which
    the release pack would then hold. A missing, unreadable or malformed verdict declares nothing."""
    try:
        doc = json.loads((Path(out_dir) / f"{key}.face.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(doc, dict) and doc.get("expect_no_face") is True


def _scene_faces(rec, t, sid, recorded=None) -> dict:
    """Run the face gate over a scene's clips and stills into qc/faces/<scene>/ (cached by sha256) and draw the
    scene's face close-up sheet qc/<scene>-faces.jpg. `recorded`: the media film --shots recorded in the cut's meta
    (I3: qc judges what is in the cut); a recorded file that changed or vanished is `missing`, and a shot whose
    current pick differs from the cut is `stale` (the cut must be rebuilt). Without a record (a cut assembled before
    28 Nov) the current picks are judged and `unrecorded` is set. Returns {"sheet", "items", "flagged", "fails",
    "missing", "stale", "not_judged", "unrecorded", "error"}; a fail is a double or missing pupil without a recorded
    "faces:<key>" override."""
    out = rec.root / "qc" / "faces" / sid
    current, missing = _scene_face_media(rec, t, sid)
    stale = []
    if recorded is not None:
        inputs = list(recorded)
        rec_by, cur_by = {}, {}
        for m in inputs:
            rec_by.setdefault(m["shot"], []).append(m["sha256"])
        for m in current:
            cur_by.setdefault(m["shot"], []).append(m["sha256"])
        for n in sorted(set(rec_by) | set(cur_by)):
            if rec_by.get(n) != cur_by.get(n):
                stale.append(f"shot {n}: the cut has {', '.join(x[:12] for x in rec_by.get(n, [])) or 'nothing'}, the "
                             f"current pick is {', '.join(x[:12] for x in cur_by.get(n, [])) or 'nothing'}")
        missing = [x for x in missing if not x.startswith(f"scene {sid} has no shot plan")] if inputs else missing
    else:
        inputs = current
    overrides = _face_overrides(rec)
    items, flagged, fails, sections, not_judged = {}, [], [], [], []
    if not facegate.available():
        return {"sheet": None, "items": {}, "flagged": [], "fails": [], "missing": missing, "stale": stale,
                "not_judged": [], "unrecorded": recorded is None,
                "error": "OpenCV is not importable: the face gate cannot run"}
    for m in inputs:
        n, kind, key = m["shot"], m["kind"], m["key"]
        path = rec.root / m["path"]
        if not path.is_file() or sha256_file(path) != m["sha256"]:
            missing.append(f"shot {n}: {m['path']} {'changed since the cut was assembled' if path.is_file() else 'is missing'}"
                           " (rebuild the cut with film --shots)")
            continue
        if m.get("illustration"):   # a sketch shot: the face gate is for photographic faces (owner decision 7 Dec 2026)
            continue
        try:   # a still is named by its shot key (<scene>-<n>), a take by its own key
            r = facegate.gate(path, out, key=key, expect_face=m.get("expect_face", False),
                              expect_no_face=_faceless_declared(out, key) and not m.get("expect_face", False))
        except facegate.Unavailable as e:
            missing.append(f"shot {n}: {e}")
            continue
        verdict = ("fail" if not r["pass"] else "review" if r["needs_review"] else
                   "not judged" if r.get("not_judged") else "pass")
        reason = _override_for(overrides, key, r["sha256"])
        items[key] = {"shot": n, "kind": kind, "verdict": verdict, "sha256": r["sha256"],
                      "judged_fraction": r.get("judged_fraction"), "expect_face": r.get("expect_face"),
                      "face_json": _root_path(rec, out / f"{key}.face.json"),
                      "sheet": _root_path(rec, out / r["sheet"]) if r.get("sheet") else None,
                      **({"override": reason} if reason else {})}
        for f in r["findings"]:
            flagged.append({"scene": sid, "shot": n, "key": key, "kind": f["kind"], "severity": f["severity"],
                            "frames": f["frames"], "times": f["times"], "detail": f["detail"],
                            **({"override": reason} if reason and f["severity"] == "fail" else {})})
        if not r["pass"] and not reason:
            fails.append(key)
        if r.get("not_judged") or any(f["kind"] == "not_judged" for f in r["findings"]):
            not_judged.append(f"shot {n} {key}")
        if r.get("sheet"):
            sections.append((f"{sid} shot {n} {key} ({kind}): {verdict.upper()}"
                             + (f", judged in {r.get('face_frames', 0)}/{r.get('sampled', 1)} samples"
                                if kind == "clip" else "")
                             + (f" - override: {reason}" if reason and verdict == "fail" else ""),
                             out / r["sheet"]))
    sheet = facegate.scene_sheet(sections, rec.root / "qc" / f"{sid}-faces.jpg") if sections else None
    return {"sheet": sheet.relative_to(rec.root).as_posix() if sheet else None, "items": items, "flagged": flagged,
            "fails": fails, "missing": missing, "stale": stale, "not_judged": not_judged,
            "unrecorded": recorded is None, "error": None}


def _face_lines(sid, res) -> list:
    lines = []
    for f in res["flagged"]:
        where = (f"frames {f['frames'][0]}-{f['frames'][-1]} ({f['times'][0]:.2f}-{f['times'][-1]:.2f} s of the take)"
                 if f["times"] else "still")
        lines.append(f"FACE {f['severity'].upper()} {sid} shot {f['shot']} {f['key']}: {f['kind'].replace('_', ' ')}, "
                     f"{where}; {f['detail']}" + (f" (override: {f['override']})" if f.get("override") else ""))
    return lines


# ---------------------------------------------------------------- character-consistency gate (owner, 29 Nov 2026)
IDENTITY_FACES_NOTE = ("earrings and blouse colour are measured by the identity gate (qc item \"identity\", "
                       "qc/identity/<scene>-<character>.jpg); identity, age and marks are judged on the sheets")


def _identity_overrides(rec) -> dict:
    """{"<scene>-<shot>:<character>": {"reason", "sha256"?}} of picks/gate-overrides.json "identity:" entries. A value
    is a reason, or {"reason", "sha256"}: the sha256 form (a string, or a list for a shot of several takes) stands only
    for that exact media; a shot whose media changed does not inherit it."""
    path = rec.root / "picks" / "gate-overrides.json"
    if not path.is_file():
        return {}
    out = {}
    for k, v in _json(path).items():
        if not k.startswith(identitygate.OVERRIDE_PREFIX):
            continue
        key = k[len(identitygate.OVERRIDE_PREFIX):]
        if isinstance(v, str) and v.strip():
            out[key] = {"reason": v}
        elif isinstance(v, dict) and str(v.get("reason") or "").strip():
            out[key] = {"reason": v["reason"], "sha256": v.get("sha256")}
    return out


def _identity_override_for(overrides, key, shas):
    o = overrides.get(key)
    if not o:
        return None
    want = o.get("sha256")
    if not want:
        return o["reason"]
    want = {want} if isinstance(want, str) else set(want)
    return o["reason"] if set(shas) == want else None


def _bible_anchors(rec) -> tuple:
    """({character: anchor_file}, error) from <root>/specs/world-bible.json; anchor paths are repo-relative."""
    bible = rec.root / "specs" / "world-bible.json"
    if not bible.is_file():
        return {}, f"no world bible {bible} (each referenced character needs anchor_file)"
    try:
        chars = _json(bible).get("characters") or {}
    except (OSError, ValueError) as e:
        return {}, f"the world bible {bible} cannot be read: {e}"
    return {c: v["anchor_file"] for c, v in chars.items() if isinstance(v, dict) and isinstance(v.get("anchor_file"), dict)}, None


def _group_characters(rec) -> set:
    """Characters of the world bible that are a crowd or a group, never one face: no anchor_file and either
    "identity": "group" or an "anchor" text that says so ("none: a group ..."). No single anchor can judge them, so the
    identity gate leaves them out and says nothing is not run for them (adopted 8 Dec 2026, lessons.md); the face gate
    still judges every face in the frame."""
    bible = rec.root / "specs" / "world-bible.json"
    try:
        chars = _json(bible).get("characters") or {} if bible.is_file() else {}
    except (OSError, ValueError):
        return set()
    return {c for c, v in chars.items() if isinstance(v, dict) and not v.get("anchor_file")
            and (v.get("identity") == "group" or str(v.get("anchor") or "").lower().startswith("none: a group"))}


def _scene_identity(rec, t, sid, media) -> dict:
    """Run the character-consistency gate over one scene's media (the face media of the cut, or the current picks):
    each shot's bible_refs from its shot plan, joined with its media. Returns {"judged", "not_run", "fails" [override
    keys], "overridden" {key: reason}, "flagged" [{shot, character, verdict, reasons, key, override?}], "sheets"
    {character: root-relative path}, "json"}."""
    res = {"judged": False, "not_run": None, "fails": [], "overridden": {}, "flagged": [], "sheets": {}, "json": None}
    plan = rec.root / "film" / t / "shots" / f"{sid}.json"
    if not plan.is_file():
        return res
    groups = _group_characters(rec)
    refs = {s.get("n"): [c for c in s.get("bible_refs") or [] if c not in groups] for s in _json(plan).get("shots") or []
            if s.get("motion") != "sketch"}   # a pencil illustration is not judged against a photographic anchor
    by_shot = {}
    for m in media:
        if m.get("scene", sid) == sid and not m.get("illustration"):
            by_shot.setdefault(m["shot"], []).append({k: m[k] for k in ("key", "kind", "path", "sha256")})
    shots = [{"shot": n, "refs": refs[n], "media": by_shot[n]} for n in sorted(by_shot) if refs.get(n)]
    if not shots:
        return res
    res["judged"] = True
    anchors, err = _bible_anchors(rec)
    if err:
        res["not_run"] = err
        return res
    out = rec.root / "qc" / "identity"
    doc = identitygate.gate(rec.root, sid, shots, anchors, out)
    if doc.get("not_run"):
        res["not_run"] = doc["not_run"]
        return res
    res["json"] = _root_path(rec, out / f"{sid}.json")
    res["sheets"] = {c: _root_path(rec, p) for c, p in doc["sheets"].items()}
    overrides = _identity_overrides(rec)
    shas = {n: [m["sha256"] for m in ms] for n, ms in by_shot.items()}
    for c, cd in doc["characters"].items():
        for s in cd["shots"]:
            if s["verdict"] == "pass":
                continue
            key = f"{sid}-{s['shot']}:{c}"
            entry = {"shot": s["shot"], "character": c, "verdict": s["verdict"], "reasons": s["reasons"],
                     "key": identitygate.OVERRIDE_PREFIX + key, "sheet": res["sheets"].get(c)}
            if s["verdict"] == "fail":
                reason = _identity_override_for(overrides, key, shas.get(s["shot"], []))
                if reason:
                    entry["override"] = reason
                    res["overridden"][entry["key"]] = reason
                else:
                    res["fails"].append(entry["key"])
            res["flagged"].append(entry)
    return res


def _identity_lines(sid, res) -> list:
    return [f"IDENTITY {f['verdict'].upper()} {sid} shot {f['shot']} {f['character']}: {'; '.join(f['reasons'])}; "
            f"sheet {f['sheet']}" + (f" (override: {f['override']})" if f.get("override") else "")
            for f in res["flagged"]]


def cmd_fetch_models(args):
    """Download the identity gate's pinned weights (the only networked step), sha256-verified."""
    dest = Path(args.dir) if args.dir else identitygate.model_dir()
    try:
        files = identitygate.fetch(dest)
    except (ValueError, OSError) as e:
        raise Stop(f"fetch-models: {e}", f"Rerun {PROG} fetch-models; a pinned file that keeps failing its sha256 "
                   "is not used (the identity gate stays not run)") from None
    for f in files:
        print(f"{f}: sha256 verified")
    return 0


def cmd_edgegate(args):
    if not edgegate.available():
        raise Stop("OpenCV (opencv-python-headless) is not importable: the outline gate cannot run, so nothing passed",
                   "pip install -r skills/earnalism-audiovisual/software/requirements-touchup.txt and rerun")
    media = []
    for a in args.media:
        p = Path(a)
        if p.is_dir():
            media += sorted(x for x in p.iterdir() if x.suffix.lower() in facegate.CLIP_EXTS)
        elif p.is_file():
            media.append(p)
        else:
            raise Stop(f"{p} does not exist", "Fix the path and rerun")
    if not media:
        raise Stop("no clips given", "Pass clip files, or a folder of them")
    out = Path(args.out) if args.out else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    counts = {"pass": 0, "review": 0, "fail": 0}
    for m in media:
        r = edgegate.gate_clip(m, out, step=args.step, reuse=not args.fresh)
        st = edgegate.state(r)
        counts[st] += 1
        notes = "; ".join(f"{f.get('kind')} ({f.get('detail')})" if isinstance(f, dict) else str(f)
                          for f in (r.get("findings") or [])[:3])
        print(f"{st.upper()} {m.name}" + (f": {notes}" if notes else "") + (f" Sheet: {r['sheet']}" if r.get("sheet") else ""))
    print(f"{len(media)} clip(s): {counts['pass']} pass, {counts['review']} review, {counts['fail']} fail. Written beside each "
          "clip (or in --out): <key>.edges.json and <key>.edges.png; the clips are untouched. Thresholds are uncalibrated: "
          "open every sheet. Eyes, hands and identity are not measured here.")
    if counts["fail"]:
        raise Stop(f"{counts['fail']} clip(s) lost their outline", "Open the sheet at full size; redo the take, or record why it "
                   "stands in picks/gate-overrides.json as {\"edges:<key>\": \"<reason>\"}", code=5)


def cmd_facegate(args):
    if args.expect_face and args.expect_no_face:
        raise Stop("--expect-face and --expect-no-face contradict each other", "Pass at most one of them")
    if not facegate.available():
        raise Stop("OpenCV (opencv-python-headless) is not importable: the face gate cannot run, so nothing passed",
                   "pip install -r skills/earnalism-audiovisual/software/requirements-touchup.txt and rerun")
    media = []
    for a in args.media:
        p = Path(a)
        if p.is_dir():
            media += sorted(x for x in p.iterdir() if x.suffix.lower() in facegate.CLIP_EXTS | facegate.IMAGE_EXTS
                            and not x.name.endswith((".faces.png", ".contact.png", ".mask.png", ".before.png",
                                                     ".after.png", "-depth.png", ".depth.png")))
        elif p.is_file():
            media.append(p)
        else:
            raise Stop(f"{p} does not exist", "Fix the path and rerun")
    if not media:
        raise Stop("no clips or stills given", "Pass clip or still files, or a folder of them")
    out = Path(args.out) if args.out else None
    if out and args.expect_no_face and out.parent.name == "faces":   # qc/faces/<scene>: the release pack reads <scene>-<n>
        for m in media:   # facegate has no --key: the verdict is named after the file's stem
            if not re.fullmatch(rf"{re.escape(out.name)}-\d+[A-Za-z0-9]*(?:-c\d+)?", m.stem):
                print(f"NOTE {m.name}: its verdict is named {m.stem}.face.json, which the release pack never reads from "
                      f"{out}: it reads {out.name}-<n>.face.json (a still is <scene>-<n>, a clip its take key). Gate the "
                      f"assembled film/film-NN/stills/{out.name}-<n>.png, not a pick named <key>--cN")
    failed, cal = 0, None
    for m in media:
        try:
            r = facegate.gate(m, out, reuse=not args.fresh, expect_face=args.expect_face,
                              expect_no_face=args.expect_no_face)
            cal = r.get("calibrated_on")
        except facegate.Unavailable as e:
            failed += 1
            print(f"NOT RUN {m.name}: {e} (counts as a failure)")
            continue
        failed += not r["pass"]
        print(facegate.summary_line(r)
              + ((" faces_found=n/a (unreadable: no frame was judged)" if r.get("unreadable")
                  else f" faces_found={r['faces_found']}") if args.expect_no_face else "")
              + (f" Sheet: {r['sheet']}" if r.get("sheet") else ""))
    print(f"{len(media)} file(s) gated, {failed} failed. Written beside each file (or in --out): <key>.face.json and "
          "<key>.faces.png; the media are untouched. "
          + (f"Thresholds calibrated on the labels {cal[:12]} only (references/calibration/). " if cal
             else "Thresholds are uncalibrated. ") + "Identity and age "
          "are not measured: look at every sheet.")
    if failed:
        raise Stop(f"{failed} file(s) failed the face gate (or could not be gated)",
                   "Look at each sheet at full size; regenerate the still or take, or record why it stands in "
                   "picks/gate-overrides.json as {\"faces:<key>\": \"<reason>\"}", code=5)


def _shot_face_media(rec, t, sid, shot, asset, scene_picks) -> list:
    """The media film --shots puts on screen for one shot, as qc's face gate will judge it (I3)."""
    n, expect = shot["n"], _expects_face(shot)
    if "clips" in asset:   # a sketch clip is listed (I3: the cut's media) but marked: no face or identity gate judges it
        return [{"scene": sid, "shot": n, "kind": "clip", "key": f.stem, "path": _root_path(rec, f),
                 "sha256": sha256_file(f), "expect_face": expect,
                 **({"illustration": True} if shot.get("motion") == "sketch" else {})} for f in asset["clips"]]
    key = f"{sid}-{n}"
    if sid not in scene_picks:
        scene_picks[sid] = _scene_picks(rec, t, sid)
    src = scene_picks[sid].get(key, {}).get("path") or asset["image"]   # the pick itself, not the rebuilt link
    # the sha256 is the pick's own file, the one `path` names and qc re-hashes: the film step may show a trimmed copy
    # of it (letterbox bands), and a hash of that copy made every trimmed still read "changed since the cut"
    return [{"scene": sid, "shot": n, "kind": "still", "key": key, "path": _root_path(rec, src),
             "sha256": sha256_file(src if Path(src).is_absolute() else rec.root / src), "expect_face": expect}]


def _film_clip_in(film_dir, shots) -> dict:
    """Root's in-points for Wan shots, <film dir>/clip-in.json {"<scene>/<n>": seconds}: film --shots skips that much
    of the shot's clip chain (film.render_shot clip_in), so a take that holds still before it acts plays from nearer
    its action. A key that names no wan shot of this cut, or a value that is not seconds >= 0, stops the build."""
    path = Path(film_dir) / "clip-in.json"
    if not path.is_file():
        return {}
    data = _json(path)
    wan = {f"{s['scene_id']}/{s['n']}" for s in shots if s.get("motion") == "wan"}
    if not isinstance(data, dict):
        raise Stop(f"{path} must be an object {{\"<scene>/<n>\": seconds}}", f"Fix {path}")
    for k, v in data.items():
        if k not in wan or isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
            raise Stop(f"{path}: {k!r}: {v!r} is not an in-point (seconds >= 0) of a wan shot in this cut",
                       f"Fix or remove the entry in {path}")
    return data


def _shot_assets(rec, t, sid, shot, clip_items, picks, stills_dir, depth_maps=None, review=None) -> dict:
    """Inputs of one shot: its imported Wan clip(s), or its picked still (C2: the scene's picks only, linked into
    stills_dir as <scene>-<n>) and, for a layered glide, the depth map made of exactly that still (C1)."""
    n = shot["n"]
    if shot["motion"] in shotplan.CLIP_MOTIONS:
        try:
            keys = film.pick_wan_clips([c["item"] for c in clip_items.values()], sid, n, picks)
        except ValueError as e:
            raise Stop(f"scene {sid} shot {n}: {e}", f"Import the film_clips job for it ({PROG} job film_clips) "
                       "or name the take in clip-picks.json")
        files = [rec.root / "film_clips" / clip_items[k]["job_id"] / "clips" / f"{k}.mp4" for k in keys]
        absent = [f for f in files if not f.is_file()]
        if absent:
            raise Stop(f"scene {sid} shot {n}: clip {absent[0]} is missing", f"{PROG} status --root {rec.root}")
        for k, f in zip(keys, files):   # a hosted or sketch clip is re-hashed against its adoption (a copy, never a hard link)
            route = "hosted" if clip_items[k]["item"].get("hosted") else "sketch" if clip_items[k]["item"].get("sketch") else None
            if route:
                jid = clip_items[k]["job_id"]
                want = (_json(rec.root / "jobs" / jid / "adoption.json").get("files") or {}).get(f"clips/{k}.mp4")
                if want is None or sha256_file(f) != want:
                    raise Stop(f"scene {sid} shot {n}: the {route} clip {f} differs from the sha256 recorded at import "
                               f"(jobs/{jid}/adoption.json); it is not rendered", f"Restore it from the clip the spec names "
                               f"or import the {route} clip again ({PROG} import-{route} --root {rec.root} --spec <{route}.json>)")
        if shot["motion"] == "sketch":   # an illustration has no motion-gate meaning (owner decision 7 Dec 2026)
            return {"clips": files}
        found = _motion_verdicts(rec, files, sid, n)
        if review is not None:
            review.update(found)
        return {"clips": files}
    stem = f"{sid}-{n}"
    still = next((p for p in sorted(Path(stills_dir).iterdir()) if p.stem == stem and p.suffix.lower() in film.STILL_EXTS),
                 None)
    if still is None:
        raise Stop(f"scene {sid} shot {n} has no still {stem}.png in {stills_dir}", next_action(rec.root))
    assets = {"image": still}
    if shot["motion"] == "glide" and not (shot.get("camera") or {}).get("flat"):
        depth = (depth_maps or {}).get((f"{stem}.png", sha256_file(still)))
        if depth is None:
            raise Stop(f"scene {sid} shot {n} (glide) has no depth map of its picked still {stem}: depth maps come from "
                       "an imported film_clips job, which fills its depth_stills in from the scene's picks",
                       f"{PROG} job film_clips --root {rec.root} --film {int(t[5:])} --rates <rates.json> --spec "
                       f"<clips.json with \"scene\": \"{sid}\">, run it and import it (or set the shot flat)")
        assets["depth"] = depth
    if shot["motion"] in ("glide", "static"):   # a baked letterbox band fails qc black_bars: a trimmed copy, the pick stays as imported
        tdir = Path(stills_dir).parent / "stills-trimmed"
        d = assets.get("depth")
        timg = tdir / f"{stem}.png"
        tdepth = tdir / f"{stem}.depth.png" if d else None
        if film.trim_still_bands(still, timg, d, tdepth):
            assets["image"] = timg
            if d:
                assets["depth"] = tdepth
    return assets


def _unadopted_edit_picks(rec, keys: set) -> list:
    """WARNING lines for the shot still keys whose latest edit-job pick no adopted stills job binds (lesson 4: film
    --shots used only scene-bound stills and ignored such picks without a word)."""
    adopted = {(key, (b.get("source") or {}).get("sha256")) for (_, key), b in _adopted_bindings(rec).items()}
    out = []
    for j in _jobs(rec):
        if j["kind"] != "edit" or not j["imported"] or _ended(j):
            continue
        for cand, v in sorted((_latest_pick(rec, j["job_id"]) or {}).items()):
            key = colab_jobs.CANDIDATE_SUFFIX.sub("", cand)
            if key in keys and (key, v.get("sha256")) not in adopted:
                spec = rec.root / "picks" / f"{j['job_id']}.adopt-{key.rsplit('-', 1)[0]}.json"
                out.append(f"WARNING: {key} has a newer pick in edit job {j['job_id']} ({Path(v['file']).name}) that no "
                           f"adoption binds, so this cut does not use it: {PROG} adopt --root {rec.root} --spec "
                           f"{spec if spec.is_file() else '<adopt.json>'} --scene {key.rsplit('-', 1)[0]}")
    return out


def _adopted_bindings(rec) -> dict:
    """{(adopted stills job id, key): its binding in adoption.json} of every active adopted stills job (I2)."""
    out = {}
    for j in _jobs(rec):
        if j["adopted"] and j["kind"] == "stills" and not _ended(j):
            for key, b in ((_json(j["adoption"]).get("binding") or {}).get("stills") or {}).items():
                out[(j["job_id"], key)] = b
    return out


def _ungated_copy(b) -> bool:
    """A hand copy that no gated job output vouches for (untraced, or only a declared derivation): it has no gate
    verdict of its own, so it enters a film only on a recorded reason (I2)."""
    return bool(b.get("hand_copied")) and str((b.get("gate") or {}).get("why", "")).startswith("hand-copied")


def _release_blocker(job_id, key, b):
    """A still whose licence is not verified (None): a blocking item for release (I2), or None."""
    lic = b.get("licence") or {}
    if lic.get("licence") is not None:
        return None
    src = b.get("hand_copied") or b.get("source") or {}
    return {"key": key, "job_id": job_id, "file": src.get("file"), "sha256": src.get("sha256"),
            "licence": None, "blocker": "licence unverified (provenance untraced): the owner must clear it "
                                        "before any release"}


def _release_blockers(rec) -> list:
    return [x for (jid, key), b in sorted(_adopted_bindings(rec).items()) for x in [_release_blocker(jid, key, b)] if x]


def _cinematic_stills(rec, t, scenes, out) -> tuple:
    """C2: the stills of the cinematic film: for every glide or static shot, the operator's recorded pick of the
    scene's own stills jobs, linked into <film>/stills as <scene>-<n>. A shot with no pick stops the film; nothing
    falls back to an older film's still with the same key."""
    files, info, missing, touched = {}, {}, [], {}
    kinds = {j["job_id"]: j["kind"] for j in _jobs(rec)}
    for sid, sp, _ in scenes:
        picks = _scene_picks(rec, t, sid)
        for shot in _still_shots(sp):
            key = f"{sid}-{shot['n']}"
            if key not in picks:
                missing.append(key)
                continue
            files[key] = picks[key]["path"]
            info[key] = {"job_id": picks[key]["job_id"], "candidate": picks[key]["candidate"],
                         "sha256": picks[key]["sha256"]}
            if kinds.get(picks[key]["job_id"]) == "touchup":   # a repaint has no still-gate verdict of its own
                touched[key] = (sid, _expects_face(shot))
    if missing:
        raise Stop(f"shot(s) {', '.join(missing)} have no picked still of their scene's stills jobs; the film never "
                   "falls back to an older still with the same key",
                   f"Build the scene's stills job (spec \"scene\", one item per glide/static shot key, candidates), "
                   f"review the candidates and {PROG} pick --root {rec.root} --job <job> --choices <json>")
    adopted = _adopted_bindings(rec)
    path = rec.root / "picks" / "gate-overrides.json"
    allowed = {k: v for k, v in (_json(path).items() if path.is_file() else []) if isinstance(v, str) and v.strip()}
    ungated, blockers, overridden = [], [], {}
    for key, inf in info.items():
        b = adopted.get((inf["job_id"], key))
        if b is None:
            continue
        if _ungated_copy(b):
            if key in allowed:
                overridden[key] = allowed[key]
            else:
                ungated.append(key)
        blk = _release_blocker(inf["job_id"], key, b)
        if blk:
            blockers.append(blk)
    for key in touched:   # a picked touch-up stands only on a recorded reason, as an adopted hand copy does
        if key in allowed:
            overridden[key] = allowed[key]
        else:
            ungated.append(key)
    if ungated:
        raise Stop(f"still(s) {', '.join(ungated)} are hand copies or touch-ups with no still-gate verdict of their own "
                   "(untraced, a declared derivation, or a local repaint): they never enter the film ungated",
                   f"Look at each at full size and record why it stands (quote the source's gate): a reason in {path} "
                   + "{" + ", ".join(f'"{k}": "<reason>"' for k in ungated) + "}, or pick a gated job's candidate")
    face_fails = []
    if touched:   # the face and eye gate judges the touched file itself, now; a fail stands only on a "faces:" reason
        if not facegate.available():
            raise Stop(f"touched still(s) {', '.join(touched)} cannot be face-gated: OpenCV is not importable",
                       "pip install -r skills/earnalism-audiovisual/software/requirements-touchup.txt and rerun")
        face_over = _face_overrides(rec)
        for key, (sid, expect) in touched.items():
            fdir = rec.root / "qc" / "faces" / sid
            try:
                r = facegate.gate(files[key], fdir, key=key, expect_face=expect)
            except facegate.Unavailable as e:
                raise Stop(f"touched still {key} could not be face-gated: {e}", "Fix the file and rerun") from None
            reason = _override_for(face_over, key, r["sha256"])
            info[key]["faces"] = {"verdict": ("fail" if not r["pass"] else "review" if r["needs_review"] else
                                              "not judged" if r.get("not_judged") else "pass"),
                                  "sha256": r["sha256"], "expect_face": bool(expect),
                                  "face_json": (fdir / f"{key}.face.json").relative_to(rec.root).as_posix(),
                                  **({"override": reason} if reason else {})}
            if not r["pass"] and not reason:
                why = "; ".join(str(f["detail"]) for f in r["findings"] if f["severity"] == "fail")
                face_fails.append(f"{key} ({why or 'face gate failed'})")
    if face_fails:
        raise Stop("touched still(s) fail the face and eye gate: " + " | ".join(face_fails),
                   f"Look at qc/faces/<scene>/<key>.faces.png at full size; redo the touch-up, or record why it stands "
                   f"in {path} as {{\"faces:<key>\": \"<reason>\"}}")
    merged = out / "stills"
    if merged.exists():
        shutil.rmtree(merged)
    merged.mkdir(parents=True)
    for key, src in files.items():
        dst = merged / (key + src.suffix)
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
    extra = {**({"gate_overrides": overridden} if overridden else {}),
             **({"release_blockers": blockers} if blockers else {})}
    for blk in blockers:
        print(f"RELEASE BLOCKER {blk['key']}: {blk['blocker']} ({blk['job_id']}, sha256 {str(blk['sha256'])[:12]}...)")
    return merged, {"picks": info, **extra}


def _film_identity(rec, t, sids, face_media):
    """film --shots: the character-consistency gate over the media about to be cut, before anything is rendered.
    A fail without a recorded "identity:<scene>-<shot>:<character>" reason refuses the film (exit 5); not run is
    printed and qc fails until it runs."""
    fails = []
    for sid in sids:
        res = _scene_identity(rec, t, sid, [m for m in face_media if m["scene"] == sid])
        if res["not_run"]:
            print(f"IDENTITY GATE NOT RUN for scene {sid}: {res['not_run']}; qc fails until it runs")
            continue
        for line in _identity_lines(sid, res):
            print(line)
        if res["sheets"]:
            print(f"IDENTITY SHEET {sid}: " + ", ".join(res["sheets"].values())
                  + " (anchor and every shot: face, ears, torso). Look at it in the minute anomaly review.")
        fails += [(k, next(f for f in res["flagged"] if f["key"] == k)) for k in res["fails"]]
    if fails:
        path = rec.root / "picks" / "gate-overrides.json"
        raise Stop("character-consistency gate failed: " + " | ".join(
                       f"{k} ({'; '.join(f['reasons'])}; sheet {f['sheet']})" for k, f in fails),
                   f"Look at the sheet at full size; regenerate or re-pick the shot, or record why it stands in {path} "
                   f"as {{\"<key>\": \"<reason>\"}} or {{\"<key>\": {{\"reason\": \"...\", \"sha256\": \"<the shot's media "
                   f"sha256>\"}}}}, key " + ", ".join(k for k, _ in fails), code=5)


def _write_score_inputs(film_dir, scenes, scene_fr, timing) -> dict:
    """film-score's inputs of a whole `film --shots` cut: film/film-NN/timing.json (the clause timing on the film's
    timeline, offset film.TITLE_S) and narration.wav (the scenes' voices joined on the same frame-aligned starts as
    the scene mixes; none when a scene's voice file is absent, which leaves the narration checks unmeasured).
    Returns the sha256s for the cut's meta."""
    path = _write_json(film_dir / "timing.json", {"units": [
        {"unit_key": c["unit_key"], "start": round(film.TITLE_S + c["start"], 3),
         "end": round(film.TITLE_S + c["end"], 3)} for c in timing]})
    out = {"timing_sha256": sha256_file(path)}
    narration = film_dir / "narration.wav"
    voices = [film_dir / "voice" / f"{sid}.wav" for sid, _, _ in scenes]
    if all(v.is_file() for v in voices):
        film.join_scene_mixes(voices, scene_fr, narration)
        out["narration_sha256"] = sha256_file(narration)
    else:
        narration.unlink(missing_ok=True)
        print("NARRATION.WAV NOT WRITTEN: a scene has no voice file; film-score cannot measure sync and speech "
              "intelligibility until every scene's voice is imported and the film is assembled again.")
    return out


def _voiced_forms(rec, t) -> set:
    """{(take_id, book, spoken)} of the spoken forms (eav.spoken) the film's current narration takes were generated
    with: the take entries in force of target t's latest ElevenLabs narration job and its live redo jobs (the newest
    redo of a take wins), as import-take recorded them from the ledger (generation.spoken). A caption reading follows
    only a form the voice really says, so captions never contradict the narration."""
    job = _latest_job(rec, "narration", t)
    if job is None:
        return set()
    # a chunk group (_logical) carries no manifest of its own: its chunks in index order do; a redo names the group
    # or one of its chunks as its source
    parts = job.get("chunks") or [job]
    sources = {job["job_id"], *(c["job_id"] for c in parts)}
    chain = parts + sorted((j for j in _jobs(rec) if j["redo"] and j["redo"].get("source_job_id") in sources
                            and j["imported"] and not j["retired"]), key=lambda j: j["order"])
    takes = {}
    for j in chain:
        try:
            m = _json(j["manifest"])
        except (OSError, ValueError, TypeError):
            continue
        for e in m.get("takes") or [] if isinstance(m, dict) else []:
            if isinstance(e, dict) and e.get("take_id"):
                takes[e["take_id"]] = e
    out = set()
    for tid, e in takes.items():
        for f in ((e.get("generation") or {}).get("spoken") or {}).get("forms") or []:
            out.add((tid, f.get("book"), f.get("spoken")))
    return out


def _film_shots(args, rec, plan, t, scs):
    """cinematic film: every scene's approved shot plan, rendered shot by shot (glide, Wan, static; cached),
    joined at 24 fps with the scene mixes, a captions track, the title and credit cards, the logo and the END."""
    film_dir = rec.root / "film" / t
    lang = plan["language"]
    for need in ("title", "author"):
        if not getattr(args, need):
            raise Stop(f"--shots needs --{need} (the title card and the credits card)", f"Rerun with --{need}")
    if getattr(args, "narrator", None):   # R9 (owner, 28 Nov 2026): accepted, never rendered
        print(f"Note: --narrator {args.narrator!r} is accepted, but no narrator is named on screen; the "
              "narration is disclosed as AI-generated in the file metadata and on the edition's information panels.")
    only = getattr(args, "scene", None)   # G6: one scene's own cut, for its review; the whole film is untouched
    if only:
        scs = [sc for sc in scs if sc["scene_id"] == only]
        if not scs:
            raise Stop(f"scene {only} is not in film {args.film}", f"{PROG} status --root {rec.root}")
    stem = f"{t}-{only}" if only else t
    scenes = []
    for sc in scs:
        sid = sc["scene_id"]
        try:
            sp = shotplan.require_approved(film_dir, sid)
        except shotplan.NotApproved as e:
            raise Stop(str(e), f"{PROG} plan-shots --root {rec.root} --film {args.film} --scene {sid}")
        scene_mix = film_dir / "audio" / f"{sid}.mix.wav"
        if not scene_mix.is_file():
            raise Stop(f"scene {sid} has no mix {scene_mix}", f"{PROG} cue --root {rec.root} --film {args.film} --scene {sid} ...")
        stale = stale_mix_voice(film_dir, sid)
        if stale:
            raise Stop(stale, f"Re-time and remix the scene: scripts/retime_rows.py {sid} --write, plan-shots (approved), "
                              f"scripts/fx_from_plan.py, then {PROG} cue --root {rec.root} --film {args.film} --scene {sid} --fx ...")
        if abs(film._duration(scene_mix) - sp["seconds"]) > 0.15:
            raise Stop(f"the mix of scene {sid} is {film._duration(scene_mix):.2f} s but its shot plan is {sp['seconds']:.2f} s",
                       f"Remix the scene with {PROG} cue")
        try:
            film.check_shot_coverage(sid, sp["shots"], sp["seconds"])
        except ValueError as e:
            raise Stop(str(e), f"Re-plan the scene: {PROG} plan-shots --root {rec.root} --film {args.film} --scene {sid}")
        scenes.append((sid, sp, scene_mix))
    scene_fr = film.scene_frames([sp["seconds"] for _, sp, _ in scenes])
    picks_path = film_dir / "clip-picks.json"
    picks = _json(picks_path) if picks_path.is_file() else {}
    clip_items = _film_clip_items(rec, t)
    stills_dir, stills_info = _cinematic_stills(rec, t, scenes, film_dir)
    for line in _unadopted_edit_picks(rec, {f"{sid}-{s_['n']}" for sid, sp, _ in scenes for s_ in sp["shots"]}):
        print(line)   # lesson 4: an edit pick never reaches the film silently ignored
    depth_maps, review = _depth_maps(rec, t), {}
    shots, assets, units, timing, mixes, at = [], [], [], [], [], 0.0
    callout_items = []   # opt-in cartouches [(start, end, text, pos)] on the film timeline (shot plan "callouts")
    caption_top = []   # film-timeline spans of shots whose burned captions sit at the top (shot plan "caption")
    starts = [sum(scene_fr[:k]) / film.SHOT_FPS for k in range(len(scenes))]   # frame-aligned scene starts
    face_media, scene_picks = [], {}   # I3: the exact media of every shot, recorded for qc's face gate
    shot_spans = []   # every shot's span on the film timeline (after the title card), recorded for film-score
    for (sid, sp, scene_mix), at in zip(scenes, starts):
        for i, c in enumerate(_scene_clauses(film_dir, sid), 1):
            key = f"{sid}-{i:03d}"
            units.append({"unit_key": key, "text": c["text"]})
            timing.append({"unit_key": key, "start": round(at + c["start"], 3), "end": round(at + c["end"], 3)})
        for shot in sp["shots"]:
            shots.append({**shot, "scene_id": sid})
            if shot.get("caption") == "top":
                caption_top.append((round(film.TITLE_S + at + shot["start"], 3), round(film.TITLE_S + at + shot["end"], 3)))
            if shot.get("callouts"):   # C4, opt-in: the cartouches on the film timeline
                callout_items += callouts.film_timeline([(shot, round(film.TITLE_S + at + shot["start"], 3))])
            shot_spans.append({"scene_id": sid, "n": shot["n"], "motion": shot["motion"],
                               "start": round(film.TITLE_S + at + shot["start"], 3),
                               "end": round(film.TITLE_S + at + shot["end"], 3),
                               **({"key": f"{sid}-{shot['n']}"} if shot["motion"] not in shotplan.CLIP_MOTIONS else {}),
                               # the camera a glide was rendered with: a render-bound still-review defect (a parallax
                               # tear) stays open until the cut renders that still with another camera
                               **({"camera_sha256": stillreview.camera_sha(shot.get("camera"))}
                                  if shot["motion"] == "glide" else {})})
            assets.append(_shot_assets(rec, t, sid, shot, clip_items, picks, stills_dir, depth_maps, review))
            if shot["motion"] == "glide" and assets[-1].get("image"):
                band = film.still_band(assets[-1]["image"])   # a baked letterbox band fails qc black_bars after the encode
                if band:
                    raise Stop(f"scene {sid} shot {shot['n']}: the still keeps a flat black band of {band} px at its edge after "
                               "trimming (more than 22% of its height; qc black_bars would fail the film)",
                               "Regenerate the still (a fresh candidate and pick), then rerun film")
            face_media += _shot_face_media(rec, t, sid, shot, assets[-1], scene_picks)
        mixes.append(scene_mix)
    _film_identity(rec, t, [sid for sid, _, _ in scenes], face_media)
    durations = [s["end"] - s["start"] for s in shots]
    trans = [film.transition_seconds(s["transition_in"]) for s in shots[1:]]
    lens, overlaps = film.edit_lengths(durations, trans)
    cache = film_dir / "shots-cache"
    clip_in = _film_clip_in(film_dir, shots)
    clips = []
    for shot, a, ln in zip(shots, assets, lens):
        extra = {"clip_in": clip_in[f"{shot['scene_id']}/{shot['n']}"]} if f"{shot['scene_id']}/{shot['n']}" in clip_in else {}
        try:
            clips.append(film.render_shot({**shot, "seconds": ln, **extra}, a, cache))
        except ValueError as e:
            raise Stop(f"scene {shot['scene_id']} shot {shot['n']}: {e}", "Fix the shot plan's camera or the inputs")
    mixed = film_dir / "audio" / (f"{stem}.film-mix.wav" if only else "film.mix.wav")
    carry = dict(tails=[film_dir / "audio" / f"{sid}.tail.wav" for sid, _, _ in scenes],
                 voices=[film_dir / "voice" / f"{sid}.wav" for sid, _, _ in scenes]) if not only else {}
    film.join_scene_mixes(mixes, scene_fr, mixed, fade=True, **carry)   # each mix held to its frame-aligned scene length
    scored = {}   # what film-score reads of a whole film: its clause timing and its narration on the film's timeline
    if not only:
        scored = _write_score_inputs(film_dir, scenes, scene_fr, timing)
    try:
        cap_units = spoken.caption_units(units, spoken.load_root(rec.root), _voiced_forms(rec, t))   # eav.spoken
        vtt = film_dir / f"{stem}.vtt"
        vtt.write_text(film.captions(timing, cap_units, lang, offset=film.TITLE_S), encoding="utf-8")
        srt = film_dir / f"{stem}.srt"       # bundle-film reads the "subtitles" artifact as SRT
        srt.write_text(film.captions(timing, cap_units, lang, offset=film.TITLE_S, fmt="srt"), encoding="utf-8")
    except ValueError as e:
        raise Stop(f"captions: {e}", "Re-time the narration or split the clause in the planner input")
    fonts = Path(args.fonts) if args.fonts else None
    label = _film_label(rec)
    card = film.cards(args.title, args.author, film_dir / "cards", fonts, label=label, language=lang)
    common = dict(logo=Path(args.logo), end_card=Path(args.end_card), title_card=Path(card["cards"]["title"]),
                  credits_card=Path(card["cards"]["credits"]), captions_vtt=vtt, fonts_dir=fonts,
                  caption_top=caption_top, label=label, label_lang=lang)
    if callout_items:   # only a plan that asks changes the assembly: every other film keeps its exact call and graph
        common["callouts"] = callout_items
    kinds = film.xfade_kinds([s["transition_in"] for s in shots[1:]])
    if kinds:
        common["kinds"] = kinds
    out = film_dir / f"{stem}.mp4"
    info = film.assemble_shots(clips, lens, overlaps, mixed, out, **common)
    burned = None
    if args.burn:
        burned = film_dir / f"{stem}.burned.mp4"
        film.assemble_shots(clips, lens, overlaps, mixed, burned, burn=True, **common)
    m = mix.measure(out)
    audio_from = None
    if burned and m["true_peak"] > film.SHOT_TP_MAX:   # the two encodes' true peaks differ run to run: borrow the passing one
        mb = mix.measure(burned)
        if mb["true_peak"] <= film.SHOT_TP_MAX and abs(mb["lufs"] - FILM_LUFS) <= LUFS_TOL:
            film.remux_audio(out, burned, out)
            m, audio_from = mix.measure(out), burned.name
    if m["true_peak"] > film.SHOT_TP_MAX or abs(m["lufs"] - FILM_LUFS) > LUFS_TOL:   # R10
        raise Stop(f"QC failure: the film measures {m['lufs']:.1f} LUFS and {m['true_peak']:.1f} dBTP; the gate "
                   f"is {FILM_LUFS:g} +-{LUFS_TOL:g} LUFS and at most {film.SHOT_TP_MAX} dBTP",
                   "Re-balance the scene mixes (cue) and rerun film", code=5)
    meta = {"target": t, "mode": "shots", "lufs": m["lufs"], "true_peak": m["true_peak"], "stills": stills_info,
            "motion_review": review, "face_media": face_media, "shot_spans": shot_spans, **scored,
            "scenes": [s for s, _, _ in scenes], "shots": len(shots), "cards_sha256": sha256_file(film_dir / "cards" / "cards.json"),
            "captions_sha256": sha256_file(vtt), **({"caption_top": caption_top} if caption_top else {}),
            **({"audio_from": audio_from} if audio_from else {}), **info}
    if only:   # a scene's own cut: its own artifact kinds, so the whole film's record (and bundle-film) never sees it
        scene_meta = {"target": t, "scene": only}
        rec.add_artifact("scene_mix", mixed, scene_meta)
        rec.add_artifact("scene_captions", vtt, scene_meta)
        rec.add_artifact("scene_subtitles", srt, scene_meta)
        scene_wav = film_dir / "audio" / f"{only}.mix.wav"   # the mix this cut was made from (a re-mix re-films)
        rec.add_artifact("scene_film", out, {**meta, "scene": only,
                                             **({"mix_sha256": sha256_file(scene_wav)} if scene_wav.is_file() else {})})
        rec.event("film", "scene_assembled", {"target": t, "scene": only, "duration": info["duration"], "mode": "shots",
                                              **({"burned": str(burned)} if burned else {})})
    else:
        rec.add_artifact("mix", mixed, {"target": t})
        rec.add_artifact("captions", vtt, {"target": t})
        rec.add_artifact("subtitles", srt, {"target": t})
        rec.add_artifact("film", out, meta)
        rec.event("film", "assembled", {"target": t, "duration": info["duration"], "mode": "shots",
                                        **({"burned": str(burned)} if burned else {})})
    print(f"Assembled {out}: {info['duration']:.1f} s, {len(shots)} shots at 24 fps, {m['lufs']:.1f} LUFS, "
          f"TP {m['true_peak']:.1f} dBTP, captions {vtt.name}" + (f", burned-in rendition {burned.name}" if burned else "") + ".")
    if not only:
        _write_film_episodes(rec, t, args.film, film_dir, out, scenes, starts, timing)
    for key, r in sorted(review.items()):
        print(f"MOTION REVIEW {r['scene']} shot {r['shot']} take {key}: {r['notes']}"
              + (f" (passed on the recorded override: {r['override']})" if r.get("override") else "")
              + f"; look at {r['contact_sheet']} before the owner sees the cut.")
    for sid, _, _ in scenes:   # the minute anomaly review: the scene's face close-up sheet, qc enforces the gate
        try:
            faces = _scene_faces(rec, t, sid, [m for m in face_media if m["scene"] == sid])
        except Stop as e:      # the cut is already recorded: a face-gate lookup must not turn it into a failure
            print(f"FACE GATE NOT RUN for scene {sid}: {e}; qc will run it")
            continue
        for line in _face_lines(sid, faces):
            print(line)
        if faces["error"] or faces["missing"]:
            print(f"FACE GATE NOT RUN for part of scene {sid}: " + "; ".join(([faces["error"]] if faces["error"] else [])
                                                                       + faces["missing"]))
        print(f"FACE SHEET {sid}: " + (f"{rec.root / faces['sheet']}" if faces["sheet"] else "no face found in any shot")
              + " (face crops x3, flagged frames in red). Go through the minute anomaly checklist (SKILL.md) on it "
              "before the owner sees the cut; qc fails a double or missing pupil.")
        for x in faces["not_judged"]:
            print(f"FACE NOT JUDGED {sid} {x}: no eye on a face was found; look at it on the sheet")


def _write_film_episodes(rec, t, film_n, film_dir, out, shot_scenes, starts, timing) -> str:
    """After a whole-film `film --shots`: film/film-NN/film.episodes.json in the contract's shape, when the film has
    an episodes.plan.json. `shot_scenes` is [(scene_id, shot plan, mix)], `starts` the frame-aligned scene starts and
    `timing` the clause timing on the film's scene timeline (both without the title card). The cut is already
    recorded, so a list that cannot be written is reported loudly and any older list removed; it never fails the
    film. Returns "written", "no plan" or "not written: <why>"."""
    plan = episodes.read_plan(film_dir)
    if plan is None:
        return "no plan"
    stale = film_dir / "film.episodes.json"

    def refuse(why):
        stale.unlink(missing_ok=True)
        print(f"EPISODES NOT WRITTEN: {why}. film.episodes.json is not written, so bundle-film will not ship episodes.")
        return f"not written: {why}"
    ids = [sid for sid, _, _ in shot_scenes]
    order = [sid for e in plan["episodes"] for sid in e["scenes"]]
    if ids != order:
        return refuse(f"episodes.plan.json is for other scenes than this film's; rerun {PROG} episodes --root "
                      f"{rec.root} --film {film_n} --plan")
    names = {}
    names_file = film_dir / "episode-names.json"
    try:
        if names_file.is_file():
            raw = json.loads(names_file.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or not all(isinstance(v, str) for v in raw.values()):
                raise ValueError("it must be an object of episode number to phrase")
            names = {int(k): v for k, v in raw.items()}
    except (ValueError, OSError) as e:
        return refuse(f"{names_file} is not usable ({e}); it holds {{\"1\": \"<phrase>\", ...}}")
    try:
        duration_ms = round(float(film_bundle.probe(out)["format"]["duration"]) * 1000)
        mp4_sha = sha256_file(out)
        plan_row = _plan(rec)["plan"]["films"][film_n - 1]
        units = plan_row.get("unit_ids") or []
        unit = units[0] if len(units) == 1 and re.fullmatch(episodes._UUID, str(units[0])) else episodes.NIL_UNIT
        starts_ms = {sid: episodes._ms(plan["head_s"] + s) for sid, s in zip(ids, starts)}
        bare = episodes.cue_list(plan, starts, duration_ms, unit, mp4_sha, names, [], {})
        peaks = []
        for e in plan["episodes"]:
            at = [(starts_ms[sid] + episodes._ms(sp["peak"]["at"]) if isinstance(sp.get("peak"), dict)
                   and isinstance(sp["peak"].get("at"), (int, float)) else None)
                  for sid, sp, _ in shot_scenes if sid in e["scenes"]]
            at = [a for a in at if a is not None]
            peaks.append(at[-1] if at else None)
        clauses = [(episodes._ms(plan["head_s"] + c["start"]), episodes._ms(plan["head_s"] + c["end"])) for c in timing]
        recaps = episodes.snap_recaps([(x["start_ms"], x["end_ms"]) for x in bare["episodes"]], peaks, clauses)
        doc = episodes.cue_list(plan, starts, duration_ms, unit, mp4_sha, names, episodes.acts_for(plan, starts), recaps)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as e:
        return refuse(f"{type(e).__name__}: {e}")
    codes = episodes.validate(doc)
    if codes:
        lens = ", ".join(f"{(x['end_ms'] - x['start_ms']) / 1000:.0f}" for x in doc["episodes"])
        return refuse(f"the cue list breaks the episodes contract ({', '.join(codes)}; episode lengths {lens} s on the "
                      f"film timeline); rerun {PROG} episodes --root {rec.root} --film {film_n} --plan and re-assemble")
    stale.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rec.add_artifact("film_episodes", stale, {"target": t, "mp4_sha256": mp4_sha})
    held = [e["n"] for e in doc["episodes"][1:] if e["recap"] is None]
    print(f"Wrote {stale}: {len(doc['episodes'])} episodes, {len(doc['acts'])} act(s), {duration_ms} ms."
          + (f" No recap span fits episode(s) {', '.join(map(str, held))} (recap null)." if held else "")
          + (f" Episode name(s) {', '.join(map(str, episodes.placeholder_titles(doc)))} are still placeholders: root "
             f"writes {names_file.name}; bundle-film refuses placeholders." if episodes.placeholder_titles(doc) else ""))
    return "written"


def _shots_film_art(rec, t):
    """The latest whole-film `film --shots` cut of target t, or None."""
    found = [a for a in _artifacts(rec, "film", target=t) if a["meta"].get("mode") == "shots"]
    return found[-1] if found else None


def cmd_episodes(args):
    """eav episodes --film N: --plan partitions the film's scenes into 3-5 minute episodes (a run of whole scenes each)
    on the measured scene timing, acts from chapter headings, and writes film/film-NN/episodes.plan.json; --score
    scores the whole-film cut (E1-E4, gate 80); --approve is the owner's one approval of the title; --supersede
    withdraws it so the film may be planned again."""
    rec = _record(args.root)
    modes = [m for m in ("plan", "score", "approve", "supersede") if getattr(args, m)]
    if len(modes) != 1:
        raise Stop("episodes takes exactly one mode: --plan, --score, --approve or --supersede",
                   f"{PROG} episodes --root {rec.root} --film {args.film} --plan")
    _plan(rec)
    if not 1 <= args.film <= len(_plan(rec)["plan"]["films"]):
        raise Stop(f"film {args.film} is not in the plan", f"{PROG} status --root {rec.root}")
    t = _film_target(args.film)
    return {"plan": _episodes_plan, "score": _episodes_score, "approve": _episodes_approve,
            "supersede": _episodes_supersede}[modes[0]](rec, args, t)


def _episodes_plan(rec, args, t):
    held = episodes.approval_in_force(rec, t)
    if held:
        raise Stop(f"episodes --plan: the owner already approved {t}'s episodes ({held.get('by')}: \"{held.get('quote')}\"; "
                   f"cut {str(held.get('mp4_sha256'))[:12]}); planning again would silently replace the plan that was approved",
                   f"Only the owner may withdraw the approval: {PROG} episodes --root {rec.root} --film {args.film} "
                   f"--supersede --by <owner> --reason \"<why>\"; then rerun --plan, film --shots, qc, film-score and "
                   f"episodes --score, and approve the new cut")
    try:
        plan = episodes.plan_film(rec.root, args.film)
    except episodes.HeadingInsideScene as e:
        raise Stop(f"episodes --plan: scene {e.scene_id} has a chapter heading that is not its first line: a heading must "
                   f"open a scene (an act starts at a scene start), so the title is re-scened at that heading",
                   (f"Jobs are already built, so plan refuses; for scene {e.scene_id} use {_rebase_usage(rec.root)} "
                    f"(the owner decides how the scene is split)" if _jobs(rec) else
                   f"{PROG} plan --root {rec.root}   (no jobs are built yet, so this re-scenes the title at scene "
                   f"{e.scene_id}'s heading)")
                   + f"; then rerun {PROG} episodes --root {rec.root} --film {args.film} --plan") from None
    except ValueError as e:
        raise Stop(f"episodes --plan: {e}", f"Fix what it names (re-scene or scene-timing), then rerun "
                   f"{PROG} episodes --root {rec.root} --film {args.film} --plan") from None
    path = episodes.plan_path(rec.root / "film" / t)
    rec.add_artifact("episodes_plan", path, {"target": t})
    rec.event("episodes", "planned", {"target": t, "episodes": len(plan["episodes"]), "acts": len(plan["acts"])})
    for e in plan["episodes"]:
        print(f"Episode {e['n']}: {e['seconds']:.1f} s, act {e['act'] if e['act'] is not None else '-'}, "
              f"scenes {e['scenes'][0]}-{e['scenes'][-1]}"
              + ("" if episodes.TARGET_S[0] <= e["seconds"] <= episodes.TARGET_S[1] else " (outside 180-300 s: E4 loses points)"))
    print(f"Planned {len(plan['episodes'])} episodes ({len(plan['acts'])} act(s)) for {t}: {path}. Then plan-shots for "
          f"each scene (it prints E1/E3 advice for an episode's first and last scene).")
    return 0


def _episodes_inputs(rec, film_n, t, actual):
    """(plan, whole-film art, its cue-list art, current binding hashes) of the film's cut; Stop naming the command to run
    first when the plan, the cut or the cue list is missing or not of this cut. `actual`: hash the files now (approve)
    instead of reading the recorded sha256 (orchestrate's scan)."""
    film_dir = rec.root / "film" / t
    r = f"--root {rec.root}"
    plan = episodes.read_plan(film_dir)
    if plan is None:
        raise Stop(f"{t} has no episodes.plan.json", f"{PROG} episodes {r} --film {film_n} --plan")
    art = _shots_film_art(rec, t)
    if art is None:
        raise Stop(f"{t} has no whole-film cut yet", f"{PROG} film {r} --film {film_n} --shots --logo <approved logo lockup> "
                   "--end-card <approved END> --title <title> --author <author>, then qc, film-score and "
                   f"{PROG} episodes {r} --film {film_n} --score")
    mp4 = rec.root / art["path"]
    if not mp4.is_file():
        raise Stop(f"{art['path']} is missing", f"{PROG} film {r} --film {film_n} --shots ...")
    cues = [a for a in _artifacts(rec, "film_episodes", target=t)]
    cue = cues[-1] if cues else None
    cue_file = film_dir / "film.episodes.json"
    if cue is None or not cue_file.is_file():
        raise Stop(f"{t} has no film.episodes.json from its last assembly", f"{PROG} film {r} --film {film_n} --shots ... "
                   "(it writes film.episodes.json when the episodes plan is fine)")
    cur = {"mp4_sha256": sha256_file(mp4) if actual else art["sha256"],
           "episodes_sha256": sha256_file(cue_file) if actual else cue["sha256"],
           "shot_score_report_sha256": episodes.shot_report_sha256(rec.root, film_n),
           "review_sha256": episodes._sha(episodes.review_path(rec.root, film_n)),
           "plan_sha256": episodes.plan_sha256(film_dir), **episodes.adopted_binding(rec.root, film_n)}
    return plan, art, cue, cur


def _episodes_score(rec, args, t):
    n, r = args.film, f"--root {rec.root}"
    plan, art, cue, cur = _episodes_inputs(rec, n, t, actual=True)
    if cur["mp4_sha256"] != art["sha256"] or cue["meta"].get("mp4_sha256") != cur["mp4_sha256"]:
        raise Stop(f"{art['path']} changed since film --shots made it, or film.episodes.json is not of it",
                   f"{PROG} film {r} --film {n} --shots ...")
    cut, scores, reviews, timing = episodes.gather(rec.root, n, plan)
    cut["ends_with_credits"] = True   # film --shots always ends on the credits and the END card
    out = episodes.score_path(rec.root, n)
    doc = episodes.score(plan, cut, scores, reviews, timing, out=out, bind=cur)
    req = episodes.write_request(rec.root, n, plan, cut)
    rec.event("episodes", "scored", {"target": t, "film": n, "score": doc["score"], "passed": doc["passed"],
                                     "worst_episode": doc["worst_episode"], "path": _rel(rec, out),
                                     "json_sha256": sha256_file(out), **cur})
    print(f"{t} episode score {doc['score']:.1f}/100 (lowest of {len(doc['episodes'])} episodes; "
          + (f"≥{episodes.GATE} ok" if doc["passed"] else f"below {episodes.GATE}") + ")")
    for e in doc["episodes"]:
        print(f"  Episode {e['n']}: {e['total']:g}/100 (" + ", ".join(f"{c} {e[c]['points']:g}/{e[c]['max']}" for c in episodes.WEIGHTS) + ")")
        for f in e["findings"]:
            print(f"    {f}")
    if not reviews:
        print(f"  root's turn review is missing: root reads {_rel(rec, req)} and writes "
              f"{_rel(rec, episodes.review_path(rec.root, n))} ({episodes.REVIEW_SCHEMA}); then rerun {PROG} episodes {r} --film {n} --score")
    print(f"  written: {out}")
    return 0


def _spend_of(rec, n) -> dict:
    """{figure, reserve, used}: the owner's recorded figure of the film (None when none was decided), its reserve, and
    what the fix jobs have used of it on the ledger."""
    ev = next((e["detail"] for e in reversed(rec.data["events"]) if e["stage"] == "film_estimate"
               and e["result"] == "owner_decided" and e["detail"].get("film") == n), None)
    slug = rec.data["title_slug"]
    used = budget.reserve_used(_estimate_ledger(rec), slug, budget.film_job_ids(slug, n),
                               {j["job_id"]: j["forecast_units"] for j in _jobs(rec)})
    keep = ("usd", "cu", "figure_usd", "figure_cu", "takes", "candidates", "wan_res", "estimate_sha256")
    return {"figure": {k: ev[k] for k in keep if k in ev} if ev else None,
            "reserve": ev.get("reserve") if ev else None, "used": used}


def _episodes_approve(rec, args, t):
    n, r = args.film, f"--root {rec.root}"
    if not ((args.by or "").strip() and (args.quote or "").strip()):
        raise Stop("--approve is the owner's decision on the title: it needs --by <owner> and --quote \"<the owner's words>\"",
                   "Add --by and --quote (the owner's own words); orchestrate never records it")
    plan, art, cue, cur = _episodes_inputs(rec, n, t, actual=True)
    if cur["mp4_sha256"] != art["sha256"]:
        raise Stop(f"{art['path']} changed since film --shots made it", f"{PROG} film {r} --film {n} --shots ..., then qc, "
                   f"film-score and episodes --score")
    cue_doc = _json(rec.root / "film" / t / "film.episodes.json")
    if cur["episodes_sha256"] != cue["sha256"] or cue["meta"].get("mp4_sha256") != cur["mp4_sha256"]:
        raise Stop(f"film.episodes.json changed since film --shots wrote it, or it is not of this cut",
                   f"{PROG} film {r} --film {n} --shots ... (it writes the cue list again)")
    bad = episodes.validate(cue_doc)
    if bad:
        raise Stop(f"film.episodes.json breaks the episodes contract ({', '.join(bad)})", f"{PROG} episodes {r} --film {n} --plan, "
                   "then film --shots")
    ph = episodes.placeholder_titles(cue_doc)
    if ph:
        raise Stop(f"episode name(s) {', '.join(map(str, ph))} are still placeholders: the owner approves the names",
                   f"Root writes {rec.root / 'film' / t / 'episode-names.json'} ({{\"1\": \"<phrase>\", ...}}), then film --shots, "
                   f"qc, film-score, episodes --score")
    fs = _film_score_state(rec, art, actual=True)
    if not (fs["passed"] or fs["accepted"]):
        raise Stop(f"{t} has no film-score of at least {film_quality.FILM_QUALITY_MIN:g} for this cut"
                   + (f" (it scored {fs['score']:.1f}; the owner has not accepted it)" if fs["fresh"] else
                      " (no film quality score of this exact cut)"),
                   _film_score_next(rec, t, r) or f"{PROG} film-score {t} {r}")
    ev = episodes.latest_scored(rec, t)
    if ev is None:
        raise Stop(f"{t} has no episode score", f"{PROG} episodes {r} --film {n} --score")
    changed = [k for k in cur if ev.get(k) != cur[k]]
    score_file = episodes.score_path(rec.root, n)
    if not score_file.is_file() or sha256_file(score_file) != ev.get("json_sha256"):
        changed.append("episode_score")
    if changed:
        raise Stop(f"the episode score of {t} is stale: {', '.join(changed)} changed since it was made",
                   f"{PROG} episodes {r} --film {n} --score")
    doc = _json(score_file)
    given = args.accept_episode_score
    accepted = None
    if not episodes.passes(doc):
        if given is None or round(float(given), 1) != round(float(doc["score"]), 1):
            raise Stop(f"the episode score of {t} is {doc['score']:.1f}/100, below {episodes.GATE}"
                       + (f" (--accept-episode-score {given:g} is not its exact score)" if given is not None else ""),
                       f"Fix it (re-plan, re-plan the first and last scenes, root's review), or the owner accepts exactly "
                       f"this score: {PROG} episodes {r} --film {n} --approve --by <owner> --quote \"<words>\" "
                       f"--accept-episode-score {doc['score']:g}")
        accepted = doc["score"]
    elif given is not None:
        raise Stop(f"--accept-episode-score {given:g}: the episode score is {doc['score']:.1f}, not below {episodes.GATE}",
                   "Drop it and rerun")
    spend = _spend_of(rec, n)
    rec.event("episodes", "owner_approved", {
        "target": t, "film": n, "by": args.by.strip(), "quote": args.quote.strip(), "episode_score": doc["score"],
        "accepted_episode_score": accepted, "film_score": fs["score"], "film_score_accepted": fs["accepted"],
        "mp4_sha256": cur["mp4_sha256"], "episodes_sha256": cur["episodes_sha256"],
        "shot_score_report_sha256": cur["shot_score_report_sha256"],
        "episode_score_sha256": ev["json_sha256"], "review_sha256": cur["review_sha256"], "plan_sha256": cur["plan_sha256"],
        **{k: cur[k] for k in ("adopted_shot_scores_sha256",) if k in cur}, "spend": spend})
    print(f"Recorded the owner's approval of {t} ({args.by.strip()}): the film {cur['mp4_sha256'][:12]}, its "
          f"{len(plan['episodes'])} episodes, the shot score report and the episode score {doc['score']:.1f}"
          + (" (accepted below the gate)" if accepted is not None else "")
          + (f"; spend: figure US${spend['figure']['figure_usd']:.2f}, {spend['used']['cu']:.2f} CU of the reserve used"
             if spend["figure"] else "; no film-estimate decision on record") + ".")
    return 0


def _episodes_supersede(rec, args, t):
    if not ((args.by or "").strip() and (args.reason or "").strip()):
        raise Stop("--supersede is the owner's decision: it needs --by <owner> and --reason \"<why>\"",
                   f"{PROG} episodes --root {rec.root} --film {args.film} --supersede --by <owner> --reason \"<why>\"")
    held = episodes.approval_in_force(rec, t)
    if not held:
        raise Stop(f"{t} has no approval of its episodes to supersede", f"{PROG} episodes --root {rec.root} --film {args.film} --plan")
    rec.event("episodes", "approval_superseded", {"target": t, "film": args.film, "by": args.by.strip(),
                                                  "reason": args.reason.strip(), "mp4_sha256": held.get("mp4_sha256"),
                                                  "episodes_sha256": held.get("episodes_sha256")})
    print(f"Withdrew the approval of {t} (by {args.by.strip()}). The film may be planned again: {PROG} episodes "
          f"--root {rec.root} --film {args.film} --plan")
    return 0


def cmd_shot_score(args):
    """eav shot-score --film N [--scene ID]: score the film's shots (free CPU gates plus root's recorded adherence review)
    into quality/shots/<scene>.json. --request --kind K: write the contact sheets and review requests of the newest K
    round for root. --fix-spec --kind K --round N: write specs/fNN.<kind>-rN.json (only the regenerate shots)."""
    rec = _record(args.root)
    if not 1 <= args.film <= len(_plan(rec)["plan"]["films"]):
        raise Stop(f"film {args.film} is not in the plan", f"{PROG} status --root {rec.root}")
    if args.request and args.fix_spec:
        raise Stop("shot-score takes one mode: --request or --fix-spec", f"{PROG} shot-score --root {rec.root} --film {args.film}")
    if args.request or args.fix_spec:
        if not args.kind:
            raise Stop("--kind stills|film_clips is needed", f"{PROG} shot-score --root {rec.root} --film {args.film} "
                       f"{'--request' if args.request else '--fix-spec'} --kind stills")
    if args.request:
        family, files = shotscore.write_review_requests(rec, args.film, args.kind)
        if family is None:
            raise Stop(f"film {args.film} has no imported {args.kind} job to review", f"{PROG} status --root {rec.root}")
        left = adherence.pending(rec.root, family)
        print(f"Review request of {family}: {len(files)} batch(es) of up to {adherence.SHOTS_PER_BATCH} shots in "
              f"{adherence.shots_dir(rec.root)} ({', '.join(p.name for p in files) or 'none: every shot reuses a review'}). "
              f"Root reviews them and writes review-{family}-<k>.json; batches waiting: {left or 'none'}.")
        return 0
    if args.fix_spec:
        if not args.round or args.round < 1:
            raise Stop("--round N (1 or more) is needed with --fix-spec", f"{PROG} shot-score --root {rec.root} --film "
                       f"{args.film} --fix-spec --kind {args.kind} --round 1")
        skipped = []
        try:
            path = shotscore.fix_spec(rec.root, args.film, args.kind, args.round, rec.data["title_slug"], skipped)
        except ValueError as e:
            raise Stop(f"shot-score --fix-spec: {e}", f"{PROG} shot-score --root {rec.root} --film {args.film}") from None
        spec = _json(path)
        print(f"Wrote {path}: {len(spec['items'])} item(s) of {', '.join(spec['scenes'])} to regenerate with changed seeds "
              f"(job {args.kind} --spec {path.name}; orchestrate builds it inside the recorded reserve).")
        if skipped:
            print(f"NOTE: the review's note was not appended for {', '.join(sorted(set(skipped)))}: the generator refuses "
                  "negative or style words and over-long prompts; the seed still changes. Word the note positively "
                  "(what is there) in the review record to have it appended.")
        return 0
    try:
        res = shotscore.score_film(rec, args.film, only=[args.scene] if args.scene else None)
    except (ValueError, OSError, Stop) as e:
        raise Stop(f"shot-score: {e}", f"{PROG} status --root {rec.root}") from None
    if args.scene and args.scene not in res:
        raise Stop(f"scene {args.scene} has no shot plan (or is not in film {args.film})", f"{PROG} plan-shots --root {rec.root}")
    n = {"pass": 0, "review": 0, "blocked": 0, "fail": 0}
    for sid, r in res.items():
        for key, sc in sorted(r["scores"].items()):
            n[sc["status"]] += 1
            if sc["status"] != "pass" or sc["verdict"] != "pass":
                print(f"{key} ({sc['kind']}): {sc['total']:g} {sc['status']} -> {sc['verdict']}"
                      + (f"; unmeasured: {', '.join(sc['unmeasured'])}" if sc["unmeasured"] else "")
                      + (f"; blocked: {', '.join(sc['blocked'])}" if sc["blocked"] else ""))
        for key, why in sorted(r["unscored"].items()):
            print(f"{key}: not scored: {why}")
    print(f"Scored {sum(n.values())} shot(s) of {len(res)} scene(s) (pass at {shotscore.THRESHOLD}): "
          + ", ".join(f"{v} {k}" for k, v in n.items()) + f". Written to {adherence.shots_dir(rec.root)}.")
    return 0


def _patch_stills(rec, t) -> bool:
    """The film's stills come from picks and patches (this branch's route: candidates jobs, retouch, touchup or
    edit jobs, holds; _film_stills) rather than main's per-key rule (_stills_view, `retouch`)."""
    for j in _jobs(rec):
        if j["kind"] in PICK_KINDS and j["target"] == t and j["imported"] and not _ended(j):
            if j["kind"] in PATCH_KINDS or _candidate_files(_stills_files(rec, j["job_id"], j["kind"])):
                return True
    return bool(_held_keys(rec, t))


def _film_label(rec):
    """The AI-translation label of a derived language's film, from its record; there is no flag that drops it."""
    from . import makestate
    return makestate.AI_LABEL if rec.data["source"].get("ai_translation") is True else None


def cmd_film(args):
    rec = _record(args.root)
    plan = _plan(rec)
    t = _film_target(args.film)
    films = plan["plan"]["films"]
    if not 1 <= args.film <= len(films):
        raise Stop(f"film {args.film} is not in the plan", f"{PROG} status --root {rec.root}")
    if args.shots:
        return _film_shots(args, rec, plan, t, films[args.film - 1]["scenes"])
    if args.scene:
        raise Stop("--scene assembles one scene of a cinematic film", "Add --shots (and --title, --author)")
    planned = sorted(p.name for p in (rec.root / "film" / t / "shots").glob("*.input.json"))
    if planned:   # C3: the cinematic film is assembled shot by shot and gated by qc's film gates
        raise Stop(f"{t} has shot plans ({', '.join(planned[:3])}{' ...' if len(planned) > 3 else ''}): it is a "
                   "cinematic film, and the pre-cinematic assembly would skip its shots and qc's film gates",
                   f"{PROG} film --root {rec.root} --film {args.film} --shots --logo <lockup> --end-card <END> "
                   "--title <T> --author <A>")
    narr = _latest_job(rec, "narration", t)
    stale = _stale_narration(rec, t)
    if not narr and stale:
        raise Stop(f"{t}: imported narration {', '.join(_used(j) for j in stale)} is stale: it was made "
                   f"from the text before the source was rebased to revision "
                   f"{rec.data['source']['revision_id']}; film never uses it", next_action(rec.root))
    patched = _patch_stills(rec, t)
    if patched:
        have, sources = {}, {}
        if not narr or not _latest_job(rec, "stills", t):
            raise Stop(f"{t} needs imported narration and stills jobs" + _incomplete(rec, "narration", t),
                       next_action(rec.root))
    else:
        have, missing = _stills_view(rec, t)  # per key: the most recently imported still
        if not narr or not have or missing:
            raise Stop(f"{t} needs imported narration and stills jobs"
                       + _incomplete(rec, "narration", t) + _incomplete(rec, "stills", t)
                       + (f" (no imported still for key(s) {', '.join(missing)})" if have and missing else ""),
                       next_action(rec.root))
        _check_retouches(rec, t, have)
        sources = _stills_sources(have)
    lang = plan["language"]
    scs = films[args.film - 1]["scenes"]
    units = [u for sc in scs for u in voice_units(sc, {"description": ""}, None, lang, narr["style"])]
    accepted = _accept_qc(args, units)
    suspects = _truncation_gate(rec, [(narr, units)], accepted, f"film {t}")
    quality_ = _quality_gate(rec, narr, args, f"film {t}")
    out = rec.root / "film" / t
    out.mkdir(parents=True, exist_ok=True)
    timing, prov = _measured_track(rec, units, narr, out / "narration.wav")
    _write_json(out / "timing.json", {"units": timing, "provenance": prov})
    try:
        cap_units = spoken.caption_units(units, spoken.load_root(rec.root), _voiced_forms(rec, t))   # eav.spoken
    except ValueError as e:
        raise Stop(f"captions: {e}", f"Fix {rec.root / spoken.FILE}") from None
    (out / f"{t}.srt").write_text(film.subtitles(timing, cap_units), encoding="utf-8")
    if args.score:  # the bed never outlasts the narration; the END card follows it
        if not args.score_route:
            raise Stop("--score needs --score-route vcsl or ace-step:<music job id> for the record",
                       "Rerun with --score-route")
        score_info = {"route": _score_route(rec, args.score_route), "sha256": sha256_file(args.score)}
        _check_bed(Path(args.score), timing[-1]["end"], "narration")
        score = out / "score.wav"
        _ff("-i", args.score, "-t", f"{timing[-1]['end']:.3f}", "-ar", 48000, "-ac", 2, score)
    elif args.cues_job:
        cues = sorted(p for p in (rec.root / "music" / args.cues_job).iterdir()
                      if p.suffix.lower() in (".wav", ".flac", ".mp3"))
        if not cues:
            raise Stop(f"music job {args.cues_job} has no imported cues", next_action(rec.root))
        starts = [next(x["start"] for x in timing if x["unit_key"].startswith(sc["scene_id"] + "-"))
                  for sc in scs]
        k = min(len(cues), len(starts))
        bounds = [starts[(i * len(starts)) // k] for i in range(k)]
        bounds[0] = 0.0
        score = mix.arrange_cues(cues[:k], bounds, timing[-1]["end"], out / "score.wav")
        score_info = {"route": _score_route(rec, f"ace-step:{args.cues_job}"),
                      "sha256": sha256_file(score),
                      "cues_sha256": {c.name: sha256_file(c) for c in cues[:k]}}
    else:
        raise Stop("the film needs a score", "Pass --score <bed from earnalism-audiobook-score> "
                   "or --cues-job <imported ACE-Step music job>")
    try:
        m = mix.duck_and_master(out / "narration.wav", score, out / "mix.wav", FILM_LUFS)
    except ValueError as e:
        raise Stop(f"QC failure: {e}", "Re-balance the score bed and rerun film", code=5)
    if patched:
        stills_dir, stills_info = _film_stills(rec, t, out)
        stills_meta = {"stills": stills_info}
    else:
        stills_dir = {k: v["path"] for k, v in have.items()}
        try:   # this branch's record of the same choice (latest complete job as base, later subsets as patches)
            _, ours_info = _film_stills(rec, t, out)
        except Stop:
            ours_info = None
        stills_meta = {**({"stills": ours_info} if ours_info is not None else {}),
                       "stills_job_ids": list(sources),
                       # a retouched key: {job_id, retouch provenance}
                       "stills_by_key": {k: ({"job_id": v["job_id"], "retouch": v["retouch"]}
                                             if "retouch" in v else v["job_id"]) for k, v in have.items()},
                       "retouched_keys": sorted(k for k, v in have.items() if "retouch" in v)}
    info = film.assemble(plan["plan"], timing, stills_dir, out / "mix.wav",
                         Path(args.logo), Path(args.end_card), out / f"{t}.mp4",
                         film=args.film - 1, language=lang, style=narr["style"], label=_film_label(rec))
    for kind, p in (("timing", out / "timing.json"), ("subtitles", out / f"{t}.srt"),
                    ("mix", out / "mix.wav")):
        rec.add_artifact(kind, p, {"target": t})
    art = rec.add_artifact("film", out / f"{t}.mp4", {"target": t, "lufs": m["lufs"],
                                                "true_peak": m["true_peak"], "score": score_info,
                                                "narration_job_id": narr["job_id"],
                                                **stills_meta,
                                                "suspect_truncated": suspects,
                                                # unit -> sha256 of the redone take used for it
                                                "narration_replaced_units": {
                                                    k: v["sha256"] for k, v in
                                                    prov.get("replaced_units", {}).items()},
                                                "qc_accepted": sorted(accepted),
                                                **({"quality": quality_} if quality_ else {}),
                                                **({"cast": prov["cast"]} if "cast" in prov else {}),
                                                **({"expressive": {k: prov["expressive"][k] for k in
                                                                   ("table_sha256", "tone", "room_tone")}}
                                                   if "expressive" in prov else {}),
                                                **info})
    rec.event("film", "assembled", {"target": t, "duration": info["duration"]})
    print(f"Assembled {out / (t + '.mp4')}: {info['duration']:.1f} s, {m['lufs']:.1f} LUFS, "
          f"TP {m['true_peak']:.1f} dBTP, from narration job {_used(narr)}"
          + "".join(f" (unit {k} from redo {v['job_id']})"
                    for k, v in prov.get("replaced_units", {}).items())
          + ("" if patched else " and stills job"
             f"{'s' if len(sources) > 1 else ''} "
             + ", ".join(f"{j} ({len(k)} keys)" for j, k in sources.items())
             + "".join(f"; retouched: {k} ({v['retouch']['path']})" for k, v in have.items()
                       if "retouch" in v))
          + ". Maison video: eav bundle-film (full films go to Maison from private R2).")
    try:  # advisory here: the film stands; qc and social refuse it below the gate
        _print_film_score(rec, _score_film_art(rec, art))
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as e:
        print(f"Film score not computed ({type(e).__name__}: {e}); run {PROG} film-score {t} --root {rec.root}")


_CANDIDATE = re.compile(r"(?P<key>.+)--c(?P<n>[1-9][0-9]*)$")


PICK_KINDS = ("stills", "retouch", "touchup", "edit", "sheets")  # jobs whose <key>--cN candidates are picked
PATCH_KINDS = ("retouch", "touchup", "edit")  # always patches of picked candidates; never a base


REVIEW_ONLY_STEM = re.compile(r"--(?:mask|overlay|diff|compare)$")   # pictures filed beside candidates for a person to open
REVIEW_ONLY_KINDS = ("retouch_mask", "touchup_mask")                 # the record's kinds of those pictures


def _review_only(rec, path: Path) -> bool:
    """True for a file of a job folder that is not a picture of the job: a review-only mask or overlay (by its name, or
    by the kind the record filed it under), a hidden or temporary file, or anything that is not a regular file."""
    if path.name.startswith((".", "~")) or ".tmp" in path.suffixes or ".part" in path.suffixes or not path.is_file():
        return True
    if REVIEW_ONLY_STEM.search(path.stem):
        return True
    rel = path.relative_to(rec.root).as_posix()
    return any(a["path"] == rel and a["kind"] in REVIEW_ONLY_KINDS for a in rec.data["artifacts"])


def _stills_files(rec, job_id, kind="stills") -> dict:
    """{file stem: path} of one imported stills, sheets, retouch, touchup or edit job's pictures: its candidates and
    stills, never the review-only files beside them (`_review_only`: a <key>--mask.png, an overlay, a temporary
    file). The one place a job folder is listed: the check line, the still review, the import check and pick all
    read it, so a mask can no more be judged, reviewed or picked than it can enter the film."""
    folder = rec.root / kind / job_id
    return {p.stem: p for p in sorted(folder.iterdir())
            if p.suffix.lower() in film.STILL_EXTS and not _review_only(rec, p)}


def _candidate_files(files: dict) -> dict:
    """{key: {candidate number: path}} for the <key>--cN images of a candidates job."""
    out = {}
    for stem, path in files.items():
        m = _CANDIDATE.fullmatch(stem)
        if m:
            out.setdefault(m["key"], {})[int(m["n"])] = path
    return out


def _latest_pick(rec, job_id):
    picks = _artifacts(rec, "stills_pick", job_id=job_id)
    return picks[-1]["meta"]["choices"] if picks else None


def _job_gated(rec, job_id) -> bool:
    """Was the job's gate intended? The imported manifest's MODEL_INFO carries "gate" (recorded before the
    gate runs, so a gate that was skipped or failed still shows it), and every artifact of the job keeps it
    in its meta. Not inferred from the gate.json files on disk."""
    return any(isinstance((a["meta"].get("model") or {}).get("gate"), dict)
               for a in rec.data["artifacts"] if a["meta"].get("job_id") == job_id)


GATE_UNRUN_NOTES = ("face check did not run", "hand check did not run", "period check did not run",
                    "anchor similarity did not run")   # the stills cell's notes for an intended check that never ran


def _unrun_gates(rec, job) -> list:
    """The candidate keys of a gated stills job whose gate.json says an intended check did not run (lesson 17)."""
    if not _job_gated(rec, job["job_id"]):
        return []
    try:
        files = _stills_files(rec, job["job_id"], "stills")
    except OSError:
        return []
    return [key for key, path in sorted(files.items()) if _gate_of(path, True)[1] == "unrun"]


def _gate_of(path: Path, gated: bool):
    """The still's gate verdict (<stem>.gate.json beside it): (gate dict | None, level, why) with level None
    (nothing to say), "review" (needs review, advisory until the title is calibrated), "unrun" (an intended face,
    hand, period or anchor check did not run: blocks until rerun or reviewed, lesson 17) or "fail" (a certain
    fail: pass false and needs_review false). A gated job's missing or unreadable gate.json is "review"; a job
    that was never gated has no verdicts and blocks nothing."""
    gate_path = path.with_name(path.stem + ".gate.json")
    if not gate_path.is_file():
        return (None, "review", "no gate result for this candidate although the job's gate was intended "
                "(it was skipped, ran out of time or failed)") if gated else (None, None, None)
    try:
        gate = json.loads(gate_path.read_text(encoding="utf-8"))
        if not isinstance(gate, dict) or not isinstance(gate.get("pass"), bool):
            raise ValueError("not a gate verdict")
    except (OSError, ValueError):
        return None, "review", "its gate.json is unreadable"
    unrun = [str(n) for n in gate.get("notes") or [] if str(n).startswith(GATE_UNRUN_NOTES)]
    if unrun:   # batch lesson 17: a check that could not run never passes (spec 4), calibrated or not
        return gate, "unrun", "an intended gate check did not run: " + "; ".join(unrun)
    if gate["pass"] is True and not gate.get("needs_review"):
        return gate, None, None
    why = "; ".join(str(n) for n in gate.get("notes") or []) or ", ".join(gate.get("anachronisms") or []) or "failed"
    if gate.get("needs_review"):
        return gate, "review", "gate needs review: " + why
    return gate, "fail", "gate failed: " + why


def _reasons(items, flag):
    """{key: reason} from repeated KEY=reason flags."""
    out = {}
    for item in items or []:
        key, sep, reason = item.partition("=")
        if not sep or not key.strip() or not reason.strip():
            raise Stop(f"{flag} needs KEY=reason (a still key and why), not {item!r}",
                       f"e.g. {flag} f01s014-12=\"owner viewed it: the cylinder is a period lamp\"")
        out[key.strip()] = reason.strip()
    return out


def _latest_pick_overrides(rec, job_id) -> dict:
    picks = _artifacts(rec, "stills_pick", job_id=job_id)
    return dict(picks[-1]["meta"].get("overrides") or {}) if picks else {}


def cmd_pick(args):
    """Record the reviewer's choice among a stills, retouch, touchup or edit job's candidates (<key>--cN
    images; a retouch or touchup job's <key>--mask is for review only and never a candidate)."""
    rec = _record(args.root)
    job = next((j for j in _jobs(rec) if j["job_id"] == args.job), None)
    if job is None or job["kind"] not in PICK_KINDS or not job["imported"] or _ended(job):
        raise Stop(f"{args.job} is not an imported stills job",
                   f"{PROG} status --root {rec.root}; pick names an imported stills, retouch, "
                   "touchup or edit job with candidates")
    cands = _candidate_files(_stills_files(rec, args.job, job["kind"]))
    if not cands:
        raise Stop(f"stills job {args.job} has no candidate files (<key>--cN.png)",
                   "Build the redone shots with \"candidates\": N in the stills spec, import, review, pick")
    choices = _json(args.choices)
    if not isinstance(choices, dict):
        raise Stop("the choices file must be a JSON object {\"<key>\": <candidate number>}",
                   f"Fix {args.choices} and rerun pick")
    if not choices:
        raise Stop("the choices file has no choices", f"Name at least one key of {args.job}: "
                   f"{', '.join(sorted(cands))}")
    picked, overrides, advisories, blocked = {}, {}, {}, []
    review_over, fail_over = _reasons(args.override, "--override"), _reasons(args.override_fail, "--override-fail")
    paste_over = _reasons(getattr(args, "override_ref_paste", None), "--override-ref-paste")
    if paste_over and job["kind"] != "edit":
        raise Stop("--override-ref-paste goes with an edit job only", "Drop it")
    checked = _import_check(rec, job) if job["kind"] == "edit" else {}   # current check_version rows only, or a Stop
    masked = _masked_stems(rec, job) or {}   # None (unknown here): the current rows above say which were masked
    banded = []
    for key in list(review_over) + list(fail_over) + list(paste_over):
        if key not in choices:
            raise Stop(f"override names {key!r}, which is not in the choices file",
                       f"Name only keys you are picking: {', '.join(sorted(choices))}")
    gated = _job_gated(rec, args.job)
    calibrated = (rec.root / "gate-calibration.json").is_file()
    for key, n in choices.items():
        if key not in cands:
            raise Stop(f"{key!r} has no candidates in {args.job}",
                       f"Use one of: {', '.join(sorted(cands))}")
        if isinstance(n, bool) or not isinstance(n, int) or n not in cands[key]:
            raise Stop(f"{key!r} candidate {n!r} is not one of {args.job}'s "
                       f"{', '.join(str(c) for c in sorted(cands[key]))}",
                       f"Fix {args.choices} and rerun pick")
        path = cands[key][n]
        gate, level, why = _gate_of(path, gated)
        if level:
            record = {"candidate": n, "level": level, "why": why,
                      "gate": None if gate is None else {k: gate.get(k) for k in (
                          "pass", "needs_review", "anachronisms", "hands_detached", "eyes",
                          "anchor_similarity", "notes")}}
            if level == "fail":
                if key in fail_over:
                    overrides[key] = {**record, "reason": fail_over[key]}
                else:
                    blocked.append(f"{key} c{n}: {why} (certain fail: --override-fail {key}=\"<reason>\")")
            elif level == "unrun":   # lesson 17: never advisory, even before gate-calibration.json
                if key in review_over:
                    overrides[key] = {**record, "reason": review_over[key]}
                else:
                    blocked.append(f"{key} c{n}: {why} (rerun the gate, or look at its faces and hands yourself and "
                                   f"--override {key}=\"<what you saw>\")")
            elif calibrated:
                if key in review_over:
                    overrides[key] = {**record, "reason": review_over[key]}
                else:
                    blocked.append(f"{key} c{n}: {why} (--override {key}=\"<reason>\")")
            else:  # no gate-calibration.json yet: advisory, warned and recorded, never blocking
                advisories[key] = {"candidate": n, "why": why}
        digest = sha256_file(path)
        found = checked.get(digest) or {}
        paste = found.get("ref_paste") or {}
        if job["kind"] == "edit" and not found:
            blocked.append(f"{key} c{n}: not in the import check of {args.job} (the file changed after import?)")
        elif paste.get("verdict") == "unreviewed":   # a check that could not run never passes (spec 4)
            if key in paste_over:
                overrides[key] = {"candidate": n, "level": "ref_paste", "why": paste.get("detail"),
                                  "gate": None, "reason": paste_over[key]}
            else:
                blocked.append(f"{key} c{n}: the reference-paste check could not run ({paste.get('detail')}); look, "
                               f"then --override-ref-paste {key}=\"<what you saw>\"")
        elif paste.get("verdict") == "fail":   # lesson 1: Qwen pasted the face anchor whole instead of editing
            if key in paste_over:
                overrides[key] = {"candidate": n, "level": "ref_paste", "why": "reference paste (import check)",
                                  "gate": {k: v for k, v in paste.items() if k != "verdict"},
                                  "reason": paste_over[key]}
            else:
                blocked.append(f"{key} c{n}: a reference paste (closer to {paste.get('ref')} at "
                               f"{paste.get('ref_corr')} than to its source at {paste.get('source_corr')}; "
                               f"--override-ref-paste {key}=\"<what you saw>\")")
        leak = found.get("mask_outside") or {}
        if (path.stem in masked or found.get("masked") or leak) and leak.get("verdict") != "pass":
            # a masked edit passes only with a passing mask_outside row: a fail, an unreviewed or a missing row (a
            # report from before the row existed, a renamed file) all refuse, there is no override, and the refusal
            # is one mask_leak row of the defect ledger (once per candidate, whichever stage saw it first)
            from . import checkline, importcheck
            what = (f"changed {leak.get('pixels')} pixel(s) outside its mask (max difference {leak.get('max_diff')})"
                    if leak.get("verdict") == "fail" and leak.get("pixels") is not None else
                    leak.get("detail") or "has no passing mask_outside row in the import check")
            blocked.append(f"{key} c{n}: the masked edit {what}; the source stays untouched outside the mask or the "
                           "candidate is not used: rerun the item (no override)")
            importcheck.record_leak(rec.root, importcheck.leak_row(
                args.job, path.stem, digest, leak or {"verdict": "unreviewed"}, "pick",
                checkline.plan_resolver(rec.root)(path.stem), found.get("source_sha256"), _job_model(rec, args.job)))
        if (found.get("black_bands") or {}).get("verdict") == "fail":
            banded.append(f"{key} c{n} ({', '.join(f'{k} {v} px' for k, v in found['black_bands']['sides'].items())})")
        picked[key] = {"candidate": n, "file": path.relative_to(rec.root).as_posix(), "sha256": digest}
    if blocked:
        raise Stop("the gate does not pass: " + " | ".join(blocked),
                   "Pick a candidate whose gate passed, or look at it yourself and rerun with the "
                   "per-key override named above (the reason is recorded in the pick)")
    kept, new_advisories = {}, dict(advisories)
    # keep_prior (set by choose_apply only): a plain job also keeps the other keys' picks verbatim, not re-gated
    keep_prior = bool(getattr(args, "keep_prior", False))
    if job.get("scenes") or keep_prior:   # a film-wide job is picked scene by scene: the picks of the other scenes stay
        prior, prior_over = _latest_pick(rec, args.job) or {}, _latest_pick_overrides(rec, args.job)
        kept = {k: v for k, v in prior.items() if k not in picked and k in cands}
        overrides = {**{k: v for k, v in prior_over.items() if k in kept}, **overrides}
        if keep_prior:
            prior_adv = dict((_artifacts(rec, "stills_pick", job_id=args.job) or [{"meta": {}}])[-1]["meta"]
                             .get("advisories") or {})
            advisories = {**{k: v for k, v in prior_adv.items() if k in kept}, **advisories}
        picked = {**kept, **picked}
    version = len(_artifacts(rec, "stills_pick", job_id=args.job)) + 1
    extra = {**({"overrides": overrides} if overrides else {}), **({"advisories": advisories} if advisories else {})}
    author = {"decided_by": args.decided_by} if getattr(args, "decided_by", None) else {}  # old picks carry none
    path = _write_json(rec.root / "picks" / f"{args.job}.pick-{version}.json",
                       {"job_id": args.job, "choices": picked, **extra, **author})
    rec.add_artifact("stills_pick", path, {"job_id": args.job, "choices": picked,
                                           "version": version, **extra})
    rec.event("pick", "recorded", {"job_id": args.job, "version": version,
                                   "choices": {k: v["candidate"] for k, v in picked.items()},
                                   **({"overrides": {k: v["reason"] for k, v in overrides.items()}}
                                      if overrides else {}),
                                   **({"advisories": {k: v["why"] for k, v in advisories.items()}}
                                      if advisories else {}), **author})
    for key, adv in sorted(new_advisories.items()):
        print(f"WARNING (advisory until {rec.root.name}/gate-calibration.json exists): {key} c{adv['candidate']}: "
              f"{adv['why']}")
    now = {k: v for k, v in picked.items() if k not in kept}
    print(f"Picked {len(now)} still(s) of {args.job}: "
          + ", ".join(f"{k} -> c{v['candidate']}" for k, v in sorted(now.items()))
          + (f"; kept the earlier picks of {', '.join(sorted(kept))}" if kept else "")
          + ". The film uses only these candidates; a later pick replaces this one.")
    for line in banded:   # lesson 9: an edit returned a dark band or letterbox bars
        print(f"BLACK BANDS {line}: fix recipe centre_crop_rescale (local CPU, film.trim_still_bands) before adoption")
    if job["kind"] == "edit":   # lesson 4: an edit pick reaches the film only through a scene-bound adoption
        for scene, spec_path in _adopt_specs(rec, args.job, now):
            print(f"Adopt into {scene}: {PROG} adopt --root {rec.root} --spec {spec_path} --scene {scene} "
                  "(film --shots ignores an edit pick until it is adopted)")


def _warn_reference_precision(rec, job):
    """At import and exchange-collect of a reference fix (an edit job of the title's sheets and plates): one WARNING
    line when its manifest does not record a bf16 run (refsheets.precision_problem: no precision recorded, or a
    quantized one). A warning, never a refusal: a quantized leg is imported on purpose, to compare (15 Dec 2026);
    the freeze is what refuses it."""
    from . import refsheets
    row = next((j for j in _jobs(rec) if j["job_id"] == job["job_id"]), None)
    if row is None or row["kind"] != "edit" or row["target"] != REFS_TARGET:
        return
    problem = refsheets.precision_problem(rec, job["job_id"])
    if problem:
        print(f"WARNING: reference fix {job['job_id']}: {problem}. It is imported all the same (to look at or to "
              "compare); refpipe-freeze refuses every candidate of it.")


def _print_import_check(rec, job):
    from . import importcheck
    _warn_reference_precision(rec, job)
    try:
        rows = _import_check(rec, job).values()
    except Stop as e:
        print(f"IMPORT CHECK NOT RUN: {e.args[0] if e.args else e}; pick refuses these candidates until it runs")
        return
    paste = sorted(r["key"] for r in rows if (r.get("ref_paste") or {}).get("verdict") != "pass")
    banded = sorted(r["key"] for r in rows if (r.get("black_bands") or {}).get("verdict") == "fail")
    leaked = sorted(r["key"] for r in rows if r.get("mask_outside") and r["mask_outside"].get("verdict") != "pass")
    print(f"Import check ({importcheck.report_path(rec.root, job['job_id']).relative_to(rec.root)}): "
          f"{len(paste)} reference paste(s) or unchecked{': ' + ', '.join(paste) if paste else ''}; "
          f"{len(banded)} with black bands{': ' + ', '.join(banded) if banded else ''}"
          + (" (fix recipe centre_crop_rescale, local CPU)" if banded else "")
          + (f"; {len(leaked)} masked edit(s) changed pixels outside the mask or could not be checked (pick and the "
             f"reference freeze refuse them; one mask_leak row each in learning/defects.jsonl): "
             + ", ".join(leaked) if leaked else "") + ".")


def _job_model(rec, job_id):
    """The model configuration an imported job's candidates were made with (the `model` block the importer copied from
    the job's manifest onto each artifact), or None."""
    for a in rec.data["artifacts"]:
        if a["meta"].get("job_id") == job_id and isinstance(a["meta"].get("model"), dict):
            return a["meta"]["model"]
    return None


def _masked_stems(rec, job):
    """{candidate stem: mask} of an edit job's masked items ({} for any other job), read from its inputs.zip. The zip
    is built for the run and is not kept in git, so a checkout may lack it: the job's own record then says which
    candidates were masked (the mask_items of its run manifest's model block, which the importer copies onto every
    candidate; the edit cell has listed them since its first masked edit). None when neither the zip nor the record
    says: masked or not is then unknown, and no caller may pass a candidate on it (audit of 16 Dec 2026)."""
    from . import importcheck
    if job["kind"] != "edit":
        return {}
    try:
        return importcheck.masked_stems(rec.root / job["inputs_zip"])
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        model = _job_model(rec, job["job_id"])
        if model is None:
            return None
        items = model.get("mask_items")
        return dict(items) if isinstance(items, dict) else {}


def _import_check(rec, job) -> dict:
    """{sha256: candidate row} of an edit job's import check (lessons 1 and 9). Only a report of the current
    check_version counts, for any edit job, whether or not this checkout holds its inputs.zip: an older report may hold
    no mask row, or a pass from before the check was exact, and it cannot say that an item was not masked. A missing
    or older report is run again now; where that cannot be done (the zip is built for the run and is not kept in git)
    this stops, and the caller is never handed the older rows (audit of 16 Dec 2026: pick took a leaked candidate)."""
    from . import checkline, importcheck
    doc = importcheck.load(rec.root, job["job_id"])
    stale = doc is not None and doc.get("check_version") != importcheck.CHECK_VERSION
    if stale:
        doc = None
    if doc is None:
        try:
            doc = importcheck.check_files(rec.root, job["job_id"], rec.root / job["inputs_zip"],
                                          _stills_files(rec, job["job_id"], "edit"), checkline.plan_resolver(rec.root),
                                          _job_model(rec, job["job_id"]))
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
            report = importcheck.report_path(rec.root, job["job_id"]).relative_to(rec.root).as_posix()
            no_zip = not (rec.root / job["inputs_zip"]).is_file()
            raise Stop(f"the import check of {job['job_id']} cannot run: {e}"
                       + (f"; {report} is from before the exact mask check (it is not check version "
                          f"{importcheck.CHECK_VERSION}) and is no verdict" if stale else f"; there is no {report}")
                       + (f"; the job's {job['inputs_zip']} is not in this checkout (it is built for the run and is "
                          "not kept in git)" if no_zip else ""),
                       (f"Get a current check from the checkout that holds the zip (where the job was built, imported "
                        f"or collected): there, {PROG} check-candidates --root <title root> --job {job['job_id']} "
                        f"runs the import check again and writes {report}; bring that report here (it is kept in "
                        "git), or put the zip back in its place and rerun"
                        if no_zip else "Fix the job's inputs.zip or candidate files")
                       + "; a pick of an unchecked edit candidate is refused")
    return importcheck.by_sha(doc)


def _adopt_specs(rec, job_id, picked: dict) -> list:
    """[(scene, path)]: one adopt.json per scene of an edit pick ({scene, stills: {key: {job, file}}}), written to
    picks/<job>.adopt-<scene>.json for the printed adopt command."""
    by_scene = {}
    for key, v in sorted(picked.items()):
        scene = _SCENE_OF_KEY.match(key)
        if scene:
            by_scene.setdefault(scene.group(1), {})[key] = {"job": job_id, "file": Path(v["file"]).name}
    out = []
    for scene, stills in sorted(by_scene.items()):
        path = _write_json(rec.root / "picks" / f"{job_id}.adopt-{scene}.json", {"scene": scene, "stills": stills})
        out.append((scene, path))
    return out


_SCENE_OF_KEY = re.compile(r"(f\d+s\d+)-\d+$")


def _touchup_items(rec, t, spec) -> list:
    """Validate a touchup spec against the record: [(key, job, kind, name, path, sha256, ops, licence, frame)]; the
    licence is the source's verified model licence (I2: a derivation inherits only from a verified source), else
    None. A source with "frame": N is frame N (from 0) of a recorded take (.mp4) of an imported film_clips job, a
    take of the key's scene; frame is None for a still source."""
    sources = {j["job_id"]: j["kind"] for j in _jobs(rec) if j["kind"] in ("stills", "retouch")
               and j["target"] == t and j["imported"] and not _ended(j)}
    clip_jobs = {j["job_id"] for j in _jobs(rec) if j["kind"] == "film_clips"
                 and j["target"] == t and j["imported"] and not _ended(j)}
    takes = {(a["meta"].get("job_id"), Path(a["path"]).name): a for a in rec.data["artifacts"]
             if a["kind"] == "film_clips" and a["path"].endswith(".mp4") and a["meta"].get("job_id") in clip_jobs}
    recorded = {a["path"]: a["sha256"] for a in rec.data["artifacts"]
                if a["kind"] in ("stills", "retouch") and a["meta"].get("job_id") in sources}
    repos = {a["path"]: (a["meta"].get("model") or {}).get("repo") for a in rec.data["artifacts"]
             if a["kind"] in ("stills", "retouch") and a["meta"].get("job_id") in sources}
    film_keys = {colab_jobs.CANDIDATE_SUFFIX.sub("", Path(a["path"]).stem)
                 for a in rec.data["artifacts"] if a["kind"] == "stills"
                 and sources.get(a["meta"].get("job_id")) == "stills"}
    if not film_keys:
        raise Stop(f"{t} has no imported stills to touch up", next_action(rec.root))
    items = spec.get("items") if isinstance(spec, dict) else None
    if not isinstance(items, list) or not items:
        raise Stop("the touchup spec needs items: [{key, source: {job, file}, ops}]",
                   "Fix the spec per references/visual-style.md (Touch-up)")
    out, seen = [], set()
    for s in items:
        key = s.get("key") if isinstance(s, dict) else None
        if not isinstance(key, str) or colab_jobs.CANDIDATE_SUFFIX.search(key) or key.endswith("--mask"):
            raise Stop(f"touchup key {key!r} must be a still key (no --cN or --mask)", "Fix the spec")
        if key in seen:
            raise Stop(f"touchup key {key!r} appears twice; one item per still", "Fix the spec")
        seen.add(key)
        if key not in film_keys:
            raise Stop(f"touchup key {key!r} is not a still of {t}", "Fix the spec")
        src = s.get("source") or {}
        job, name = src.get("job"), src.get("file")
        if "frame" in src:   # a frame of a verified take (the clip-frame adoption route)
            out.append(_touchup_frame_item(rec, t, key, job, name, src["frame"], s.get("ops"), takes))
            continue
        if job not in sources:
            raise Stop(f"touchup {key!r}: source job {job!r} is not an imported stills or retouch job "
                       f"of {t}", f"{PROG} status --root {rec.root}")
        kind = sources[job]
        rel = f"{kind}/{job}/{name}"
        if not isinstance(name, str) or Path(name).name != name or rel not in recorded \
                or name.endswith("--mask.png"):
            raise Stop(f"touchup {key!r}: {name!r} is not a recorded still of {kind} job {job}",
                       "Name a recorded <key>.png or <key>--cN.png of that job")
        if colab_jobs.CANDIDATE_SUFFIX.sub("", Path(name).stem) != key:
            raise Stop(f"touchup {key!r}: source {name!r} is another still's file", "Fix the spec")
        path = rec.root / rel
        digest = sha256_file(path) if path.is_file() else None
        if digest != recorded[rel]:
            raise Stop(f"touchup {key!r}: {rel} sha256 {str(digest)[:12]} differs from the record's "
                       f"{recorded[rel][:12]}; the still changed since import", "Restore the imported file")
        repo = repos.get(rel)
        lic = {"model": repo, "licence": adopt.MODEL_LICENCES[repo]} if repo in adopt.MODEL_LICENCES else None
        out.append((key, job, kind, name, path, digest, s.get("ops"), lic, None))
    return out


def _touchup_refs_items(rec, spec) -> list:
    """touchup --refs: validate a reference fix spec (a near-miss sheet or plate) against the record, as
    _touchup_items does for film stills: [(key, job, kind, name, path, sha256, ops, licence, None)]. A key is an
    anchor-<name>-<state> or plate-<location>-<tod> name; its source is a recorded <key>--cN.png of an imported, un-ended
    refs job of kind sheets, edit or touchup (a sequenced fix starts from an earlier fix's candidate). The licence is the
    sheets artifact's model's when adopt knows it, else None, as for a film touch-up."""
    from . import refsheets
    sources = {j["job_id"]: j["kind"] for j in _jobs(rec) if j["kind"] in colab_jobs.REFS_FIX_KINDS
               and j["target"] == REFS_TARGET and j["imported"] and not _ended(j)}
    arts = {a["path"]: a for a in rec.data["artifacts"] if a["kind"] == sources.get(a["meta"].get("job_id"))}
    items = spec.get("items") if isinstance(spec, dict) else None
    if not isinstance(items, list) or not items:
        raise Stop("the touchup spec needs items: [{key, source: {job, file}, ops}]",
                   "Fix the spec per references/reference-pipeline.md (Fixing a near-miss sheet or plate)")
    out, seen = [], set()
    for s in items:
        key = s.get("key") if isinstance(s, dict) else None
        try:
            refsheets.section(key)
        except refsheets.RefStop as e:
            raise Stop(f"touchup --refs key {key!r}: {e}", "Name the sheet or plate itself (no --cN)") from None
        if key in seen:
            raise Stop(f"touchup key {key!r} appears twice; one item per sheet or plate", "Fix the spec")
        seen.add(key)
        if "crop" in s:
            raise Stop(f"touchup --refs {key!r}: a crop changes a reference's frame", "Drop \"crop\" from the item")
        src = s.get("source") or {}
        job, name = src.get("job"), src.get("file")
        if "frame" in src or job not in sources:
            raise Stop(f"touchup --refs {key!r}: source job {job!r} is not an imported sheets, edit or touchup job of "
                       f"{REFS_TARGET}", f"{PROG} status --root {rec.root}")
        kind = sources[job]
        rel = f"{kind}/{job}/{name}"
        if not isinstance(name, str) or Path(name).name != name or rel not in arts or name.endswith("--mask.png"):
            raise Stop(f"touchup --refs {key!r}: {name!r} is not a recorded candidate of {kind} job {job}",
                       "Name a recorded <key>--cN.png of that job")
        if colab_jobs.CANDIDATE_SUFFIX.sub("", Path(name).stem) != key:
            raise Stop(f"touchup --refs {key!r}: source {name!r} is another sheet's or plate's file", "Fix the spec")
        path, want = rec.root / rel, arts[rel]["sha256"]
        digest = sha256_file(path) if path.is_file() else None
        if digest != want:
            raise Stop(f"touchup --refs {key!r}: {rel} sha256 {str(digest)[:12]} differs from the record's "
                       f"{want[:12]}; the picture changed since import", "Restore the imported file")
        repo = (arts[rel]["meta"].get("model") or {}).get("repo")
        lic = {"model": repo, "licence": adopt.MODEL_LICENCES[repo]} if repo in adopt.MODEL_LICENCES else None
        out.append((key, job, kind, name, path, digest, s.get("ops"), lic, None))
    return out


def _touchup_frame_item(rec, t, key, job, name, frame, ops, takes) -> tuple:
    """One touchup item whose source is frame `frame` of a recorded take: verified now against its import sha256."""
    if not isinstance(frame, int) or isinstance(frame, bool) or frame < 0:
        raise Stop(f"touchup {key!r}: source frame must be a frame number from 0, not {frame!r}", "Fix the spec")
    art = takes.get((job, name)) if isinstance(name, str) else None
    if art is None:
        raise Stop(f"touchup {key!r}: {name!r} is not a recorded take (.mp4) of an imported film_clips job {job!r} "
                   f"of {t}", f"{PROG} status --root {rec.root}")
    if Path(name).stem.rpartition("-")[0] != key.rpartition("-")[0]:
        raise Stop(f"touchup {key!r}: take {name!r} is not a take of the key's scene", "Fix the spec")
    path = rec.root / art["path"]
    digest = sha256_file(path) if path.is_file() else None
    if digest != art["sha256"]:
        raise Stop(f"touchup {key!r}: {art['path']} sha256 {str(digest)[:12]} differs from the record's "
                   f"{art['sha256'][:12]}; the take changed since import", "Restore the imported file")
    repo = (art["meta"].get("model") or {}).get("repo")
    lic = {"model": repo, "licence": adopt.MODEL_LICENCES[repo]} if repo in adopt.MODEL_LICENCES else None
    return (key, job, "film_clips", name, path, digest, ops, lic, frame)


def _clip_frame(clip: Path, n: int, dest: Path):
    """Frame n (from 0) of a clip, decoded by ffmpeg (select=eq(n,N)) to a lossless PNG at dest."""
    try:
        _ff("-i", clip, "-vf", f"select=eq(n\\,{n})", "-fps_mode", "passthrough", "-frames:v", "1", dest)
    except subprocess.CalledProcessError:
        dest.unlink(missing_ok=True)
    if not dest.is_file():
        raise Stop(f"{clip.name} has no frame {n}", "Name a frame inside the take (frames count from 0)")


def _record_heal_refusal(rec, job_id, key, source_sha, op, refused) -> bool:
    """One heal_patch gate row for a heal op refused before drawing (once per source picture and box): what was
    measured, why it was refused and the route to take, so the lesson (this ground needs a masked edit) is learned."""
    from . import checkline, defects, patchgate
    box = op.get("box")
    if any(r.get("source") == "gate" and r.get("detector") == "heal_eligibility" and r.get("sha256") == source_sha
           and (r.get("detail") or {}).get("box") == box for r in defects.read(rec.root)):
        return False
    return defects.append(rec.root, {
        "kind": "heal_patch", "key": key, "source": "gate", "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "features": defects.features(checkline.plan_resolver(rec.root)(key) or {}),
        "detector": "heal_eligibility", "sha256": source_sha, "job": job_id,
        "detail": {"source_sha256": source_sha, "op": refused.op_no, "box": box, "stage": "touchup",
                   "measures": refused.report["measures"], "thresholds": refused.report["thresholds"],
                   "reasons": refused.report["reasons"], "severity": "blocking",
                   "recovery": patchgate.ROUTE, "disposition": "refused before drawing; the source is unchanged"}})


def cmd_touchup(args):
    """Repaint small defects in hand-placed boxes of imported stills (OpenCV, local, no model):
    one <key>--c1.png candidate and one <key>--mask.png (review only) per item, filed as an
    imported touchup job so pick and film treat it exactly like a retouch job."""
    import numpy as np
    from PIL import Image

    rec = _record(args.root)
    refs = bool(getattr(args, "refs", False))   # a reference fix: a near-miss sheet or plate, never a film still
    t = REFS_TARGET if refs else _film_target(args.film)
    spec = _json(args.spec)
    job_id = args.job_id
    if not SLUG.fullmatch(job_id or "") or any(j["job_id"] == job_id for j in _jobs(rec)):
        raise Stop(f"job id {job_id!r} is not new or not lowercase letters, digits and hyphens",
                   "Pass a new --job-id")
    if refs and isinstance(spec, dict) and "scene" in spec:
        raise Stop("a touchup --refs fixes a sheet or plate; it binds no scene", "Drop \"scene\" from the spec")
    items = _touchup_refs_items(rec, spec) if refs else _touchup_items(rec, t, spec)
    crops = {s["key"]: s["crop"] for s in spec["items"] if isinstance(s, dict) and "crop" in s}
    sid = spec.get("scene")   # a scene-bound touch-up: its pick is the shot's still (as a clip-touchup is adopted)
    if sid is not None and crops:   # a crop changes the frame (a Short's portrait still); the film keeps its own
        raise Stop("a touch-up with a crop cannot be bound to a scene: it would put a cropped frame in the film",
                   "Drop \"scene\" from the spec (a crop is a Short's still, picked by job)")
    if sid is not None:
        if not isinstance(sid, str) or not sid:
            raise Stop("touchup \"scene\" must be a scene id", "Fix the spec")
        try:   # R11: a scene-bound still enters only the approved paper edit
            shotplan.require_approved(rec.root / "film" / t, sid)
        except shotplan.NotApproved as e:
            raise Stop(f"touchup not made: {e}",
                       f"{PROG} plan-shots --root {rec.root} --film {int(t[5:])} --scene {sid} (approve it)")
        for key, job, kind, name, *_, lic, _frame in items:
            if key.rpartition("-")[0] != sid:   # the rule _scene_picks binds by
                raise Stop(f"touchup key {key!r} is not a key of scene {sid}", "Fix the spec")
            if lic is None:   # I2: a derivation inherits a licence only from a verified source
                raise Stop(f"touchup {key!r}: the model licence of {kind}/{job}/{name} is not on record (an unverified "
                           f"source), so its touch-up cannot be bound to scene {sid}",
                           "Touch up a still whose model licence is recorded (an imported stills or retouch job)")
    elif any(it[-1] is not None for it in items):
        raise Stop("a touch-up of a take's frame must be bound to a scene (spec \"scene\"): it becomes that shot's still",
                   "Add \"scene\" to the spec")
    dest, job_dest = rec.root / "touchup" / job_id, rec.root / "jobs" / job_id
    if dest.exists() or job_dest.exists():
        raise Stop(f"{dest} or {job_dest} already exists", "Pass a new --job-id")
    try:
        version = touchup.opencv_version()
    except ValueError as e:
        raise Stop(str(e), "pip install -r skills/earnalism-audiovisual/software/requirements-touchup.txt")
    stage = Path(tempfile.mkdtemp(dir=rec.root, prefix=".touchup-"))
    try:
        (stage / "out").mkdir()
        (stage / "job").mkdir()
        rows = []
        for key, job, kind, name, path, digest, ops, lic, frame in items:
            fsrc, source = None, f"{kind}/{job}/{name}"
            if frame is not None:   # the take's frame, kept beside the job as the touch-up's actual input
                fsrc = stage / "job" / f"{key}.frame-{frame}.png"
                _clip_frame(path, frame, fsrc)
                source, path = path.relative_to(rec.root).as_posix(), fsrc
            with Image.open(path) as im:
                img = np.asarray(im.convert("RGB"))
            crop = crops.get(key)
            healed = []
            try:
                edited, mask = touchup.apply(img, ops, rec.root, crop=crop, heal_reports=healed)
            except touchup.HealRefused as e:   # nothing was drawn; the refusal is kept so the route is learned
                _record_heal_refusal(rec, job_id, key, digest, ops[e.op_no - 1], e)
                raise Stop(f"touchup {key!r}: {e}",
                           "Leave the source as it is and fix it with a masked edit; the refusal is one heal_patch "
                           "row of learning/defects.jsonl") from None
            except ValueError as e:
                raise Stop(f"touchup {key!r}: {e}", "Fix the item's ops or crop") from None
            if crop is not None and ops is None:
                ops = []
            Image.fromarray(edited, "RGB").save(stage / "out" / f"{key}--c1.png")
            Image.fromarray(mask, "L").save(stage / "out" / f"{key}--mask.png")
            rows.append({"key": key, "source_job": job, "source_kind": kind, "source_file": name,
                         "source": source, "source_sha256": digest,
                         **({} if frame is None else {
                             "source_frame": frame, "source_frame_file": f"jobs/{job_id}/{fsrc.name}",
                             "source_frame_sha256": sha256_file(fsrc),
                             "frame_decoder": "ffmpeg select=eq(n,N), lossless PNG"}),
                         "ops": ops, **({} if crop is None else {"crop": crop}),
                         **({"heal_eligibility": healed} if healed else {}),
                         "licence": lic, "candidate": f"touchup/{job_id}/{key}--c1.png",
                         "candidate_sha256": sha256_file(stage / "out" / f"{key}--c1.png"),
                         "mask": f"touchup/{job_id}/{key}--mask.png",
                         "mask_sha256": sha256_file(stage / "out" / f"{key}--mask.png")})
        _write_json(stage / "job" / "touchup.json", spec)
        manifest = {"schema": TOUCHUP_SCHEMA, "job_id": job_id, "target": t, "kind": "touchup",
                    **({"scene": sid} if sid else {}),
                    "engine": "opencv", "opencv": version, "method": "eav.touchup.apply",
                    "spec_sha256": sha256_file(stage / "job" / "touchup.json"), "items": rows}
        _write_json(stage / "job" / "touchup-manifest.json", manifest)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    snapshot = (list(rec.data["artifacts"]), list(rec.data["events"]))
    parents = {p: p.exists() for p in (dest.parent, job_dest.parent)}
    try:  # all or nothing: files and record rows
        for p in parents:
            p.mkdir(parents=True, exist_ok=True)
        (stage / "out").rename(dest)
        (stage / "job").rename(job_dest)
        meta = {"job_id": job_id, "job_kind": "touchup", "engine": "opencv", "opencv": version}
        rec.add_artifact(TOUCHUP_JOB, job_dest / "touchup-manifest.json",
                         {**meta, "forecast_units": 0.0,
                          "manifest": f"jobs/{job_id}/touchup-manifest.json"})
        rec.add_artifact("touchup_spec", job_dest / "touchup.json", meta)
        rec.event("cli", "job_target", {"job_id": job_id, "target": t, "kind": "touchup",
                                        "engine": "opencv", **({"scene": sid} if sid else {})})
        arts = []
        for r in rows:
            src = {"key": r["key"], "source": r["source"], "source_sha256": r["source_sha256"],
                   **({k: r[k] for k in ("source_frame", "source_frame_sha256")} if "source_frame" in r else {})}
            if "source_frame" in r:   # the decoded frame: a derivation of the verified take, kept for review
                rec.add_artifact("touchup_source_frame", rec.root / r["source_frame_file"], {**meta, **src})
            # model provenance of the verified source (I2); no "gate": a touch-up has no gate verdict of its own
            prov = {"model": {"repo": r["licence"]["model"]}} if r["licence"] else {}
            arts.append(rec.add_artifact("touchup", rec.root / r["candidate"],
                                         {**meta, **src, **prov, "ops": r["ops"],
                                          **({"crop": r["crop"]} if "crop" in r else {})}))
            arts.append(rec.add_artifact("touchup_mask", rec.root / r["mask"], {**meta, **src}))
        for a, want in zip(arts, [h for r in rows for h in (r["candidate_sha256"], r["mask_sha256"])]):
            if a["sha256"] != want:
                raise Stop(f"{a['path']} changed while filing", "Rerun touchup with a new --job-id")
        rec.event("import", "accepted", {"job_id": job_id, "kind": "touchup", "actual_units": 0,
                                         "engine": "opencv", "opencv": version,
                                         "manifest_sha256": sha256_file(job_dest / "touchup-manifest.json"),
                                         "files": [a["path"] for a in arts]})
    except BaseException:
        try:
            rec.rollback(snapshot)
        finally:
            for p in (dest, job_dest, stage):
                shutil.rmtree(p, ignore_errors=True)
            for p, existed in parents.items():
                if not existed:
                    try:
                        p.rmdir()
                    except OSError:
                        pass
        raise
    shutil.rmtree(stage, ignore_errors=True)
    if refs:
        print(f"Fixed {len(rows)} reference(s) as job {job_id} (OpenCV {version}, 0 CU): "
              + ", ".join(r["key"] for r in rows) + ". Open every <key>--c1.png and <key>--mask.png at full size, then "
              f"{PROG} check-candidates --root {rec.root} --job {job_id}, the canon review (still-review sheet and "
              "record), the owner's sitting, and refpipe-freeze of a clean pick "
              "(references/reference-pipeline.md, Fixing a near-miss sheet or plate).")
        return
    print(f"Touched up {len(rows)} still(s) of {t} as job {job_id} (OpenCV {version}, 0 CU): "
          + ", ".join(r["key"] for r in rows) + ". Open every <key>--c1.png and <key>--mask.png at "
          f"full size, then {PROG} pick --root {rec.root} --job {job_id} --choices <json>"
          + (f" (bound to scene {sid}: the pick is that shot's still)." if sid else "."))
    for r in rows:
        if "source_frame" in r:
            print(f"{r['key']}: derived from frame {r['source_frame']} of the take {r['source']} (verified, sha256 "
                  f"{r['source_sha256'][:12]}...), decoded to {r['source_frame_file']} (sha256 "
                  f"{r['source_frame_sha256'][:12]}...).")
        if r["licence"]:
            print(f"WARNING {r['key']}: licence {r['licence']['licence']} ({r['licence']['model']}) inherited from "
                  f"{r['source']} (verified) by this touch-up (OpenCV, no model); it has no still-gate verdict of its "
                  "own: film --shots refuses it until picks/gate-overrides.json holds a reason for its key (quote the "
                  "source's gate), and face-gates the touched file (a fail needs a \"faces:<key>\" reason).")
        else:
            print(f"WARNING {r['key']}: the model licence of {r['source']} is not on record (an unverified source): "
                  "this touch-up cannot be bound to a scene or adopted.")


CLIP_TOUCHUP_SCHEMA = cliptouch.SCHEMA


def _clip_touchup_source(rec, key, src):
    """(job row, artifact, path, licence) of the clip an item touches up: a recorded Wan clip of this record (a
    film_clips job, an adoption, or an earlier clip touch-up), verified against the sha256 recorded with it."""
    if not isinstance(src, dict) or not src.get("job") or not src.get("file"):
        raise Stop(f"clip-touchup {key!r}: source needs {{\"job\", \"file\"}}", "Fix the spec")
    row = next((j for j in _jobs(rec) if j["job_id"] == src["job"]), None)
    if row is None or not row["imported"] or _ended(row) or row["kind"] not in ("film_clips", "clip_touchup"):
        raise Stop(f"clip-touchup {key!r}: {src['job']} is not an imported film_clips or clip_touchup job of this "
                   "record", "Fix the spec")
    art = next((a for a in rec.data["artifacts"] if a["kind"] in ("film_clips", "clip_touchup")
                and a["meta"].get("job_id") == src["job"] and Path(a["path"]).name == src["file"]), None)
    if art is None or src["file"] != f"{key}.mp4":
        raise Stop(f"clip-touchup {key!r}: {src['file']} is not the recorded clip {key}.mp4 of {src['job']}",
                   "Fix the spec")
    path = rec.root / art["path"]
    if not path.is_file() or sha256_file(path) != art["sha256"]:
        raise Stop(f"clip-touchup {key!r}: {art['path']} is missing or differs from its recorded sha256",
                   f"{PROG} status --root {rec.root}")
    lic = None
    if row["adopted"]:
        for b in ((_json(row["adoption"]).get("binding") or {}).get("clips") or {}).values():
            if any(tk.get("key") == key for tk in b.get("takes") or []):
                lic = b.get("licence")
    elif row["kind"] == "clip_touchup":
        lic = next((it.get("licence") for it in _json(row["manifest"]).get("items") or [] if it.get("key") == key), None)
    else:
        repo = ((art["meta"].get("model") or {}).get("repo"))
        if repo in adopt.MODEL_LICENCES:
            lic = {"model": repo, "licence": adopt.MODEL_LICENCES[repo]}
    if not lic or lic.get("model") not in adopt.MODEL_LICENCES:
        raise Stop(f"clip-touchup {key!r}: the model licence of {src['job']}/{src['file']} is not on record",
                   "Touch up only a clip whose model licence is recorded")
    item = next((it for it in _job_json(row).get("items") or [] if it.get("key") == key), None)
    return row, art, path, lic, item


def cmd_clip_touchup(args):
    """V1: remove a small fixed defect from imported Wan clips (OpenCV, local, no model, 0 CU) into NEW clip files,
    filed as an imported clip_touchup job (sha256 of source and output, the mask, the fill, the reason and the motion
    gate of the touched clip). `adopt` then binds the touched clip to its shot ("clips": {"<n>": {"job": <this job>,
    "takes": [<key>]}}), as a touched still is adopted."""
    rec = _record(args.root)
    t = _film_target(args.film)
    spec = _json(args.spec)
    job_id = args.job_id
    if not SLUG.fullmatch(job_id or "") or any(j["job_id"] == job_id for j in _jobs(rec)):
        raise Stop(f"job id {job_id!r} is not new or not lowercase letters, digits and hyphens", "Pass a new --job-id")
    items = spec.get("items") if isinstance(spec, dict) else None
    if not isinstance(items, list) or not items:
        raise Stop("the clip-touchup spec needs items: [{key, reason, source: {job, file}, mask, fill, mode}]",
                   "Fix the spec")
    sid = spec.get("scene")
    dest, job_dest = rec.root / "clip_touchup" / job_id, rec.root / "jobs" / job_id
    if dest.exists() or job_dest.exists():
        raise Stop(f"{dest} or {job_dest} already exists", "Pass a new --job-id")
    try:
        version = cliptouch.opencv_version()
    except ValueError as e:
        raise Stop(str(e), "pip install -r skills/earnalism-audiovisual/software/requirements-touchup.txt")
    seen, rows, sources = set(), [], []
    for it in items:
        key = it.get("key") if isinstance(it, dict) else None
        if not isinstance(key, str) or not SLUG.fullmatch(key) or key in seen:
            raise Stop(f"clip-touchup key {key!r} is not a clip key, or appears twice", "Fix the spec")
        if sid and not key.startswith(sid + "-"):
            raise Stop(f"clip-touchup key {key!r} is not a key of scene {sid}", "Fix the spec")
        if not str(it.get("reason") or "").strip():
            raise Stop(f"clip-touchup {key!r} needs the operator's \"reason\"", "Fix the spec")
        seen.add(key)
        sources.append((it, *_clip_touchup_source(rec, key, it.get("source"))))
    stage = Path(tempfile.mkdtemp(dir=rec.root, prefix=".cliptouch-"))
    try:
        (stage / "out").mkdir()
        (stage / "job").mkdir()
        for it, row, art, path, lic, item in sources:
            key = it["key"]
            src_sha = sha256_file(path)
            try:
                meas = cliptouch.apply_clip(path, {k: it[k] for k in ("mask", "fill", "mode") if k in it},
                                            stage / "out" / f"{key}.mp4", stage / "out")
            except (ValueError, subprocess.CalledProcessError) as e:
                raise Stop(f"clip-touchup {key!r}: {e}", "Fix the item's mask, fill or mode") from None
            if sha256_file(path) != src_sha:
                raise Stop(f"clip-touchup {key!r}: the source clip changed while it was read", "Rerun")
            gate = motiongate.gate_clip(stage / "out" / f"{key}.mp4")
            out_sha = sha256_file(stage / "out" / f"{key}.mp4")
            rows.append({"key": key, "reason": it["reason"].strip(), "source_job": row["job_id"],
                         "source": art["path"], "source_sha256": src_sha, "licence": lic,
                         "mask": it["mask"], "fill": it["fill"], "mode": it.get("mode", "plate"),
                         "output": f"clip_touchup/{job_id}/{key}.mp4", "output_sha256": out_sha,
                         "mask_png": f"clip_touchup/{job_id}/{key}.mask.png",
                         "mask_png_sha256": sha256_file(stage / "out" / f"{key}.mask.png"),
                         "measured": meas,
                         "motion_gate": {x: gate.get(x) for x in ("pass", "needs_review", "notes")},
                         "item": {**{k: v for k, v in (item or {"key": key}).items()
                                     if k not in ("prompt", "negative_prompt")}, "key": key}})
        _write_json(stage / "job" / "clip-touchup.json", spec)
        manifest = {"schema": CLIP_TOUCHUP_SCHEMA, "job_id": job_id, "target": t, "kind": "clip_touchup",
                    **({"scene": sid} if sid else {}), "engine": "opencv", "opencv": version,
                    "method": "eav.cliptouch.apply_clip", "spent_cu": 0,
                    "spec_sha256": sha256_file(stage / "job" / "clip-touchup.json"), "items": rows,
                    "job": {"items": [r["item"] for r in rows]}}
        _write_json(stage / "job" / "clip-touchup-manifest.json", manifest)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    snapshot = (list(rec.data["artifacts"]), list(rec.data["events"]))
    parents = {p: p.exists() for p in (dest.parent, job_dest.parent)}
    try:  # all or nothing: files and record rows
        for p in parents:
            p.mkdir(parents=True, exist_ok=True)
        (stage / "out").rename(dest)
        (stage / "job").rename(job_dest)
        meta = {"job_id": job_id, "job_kind": "clip_touchup", "engine": "opencv", "opencv": version}
        rec.add_artifact(TOUCHUP_JOB, job_dest / "clip-touchup-manifest.json",
                         {**meta, "forecast_units": 0.0, "manifest": f"jobs/{job_id}/clip-touchup-manifest.json"})
        rec.add_artifact("clip_touchup_spec", job_dest / "clip-touchup.json", meta)
        rec.event("cli", "job_target", {"job_id": job_id, "target": t, "kind": "clip_touchup", "engine": "opencv",
                                        **({"scene": sid} if sid else {})})
        arts = []
        for r in rows:
            src = {"key": r["key"], "source": r["source"], "source_sha256": r["source_sha256"],
                   "model": {"repo": r["licence"]["model"]}}
            arts.append(rec.add_artifact("clip_touchup", rec.root / r["output"], {**meta, **src}))
            if arts[-1]["sha256"] != r["output_sha256"]:
                raise Stop(f"{r['output']} changed while filing", "Rerun clip-touchup with a new --job-id")
            rec.add_artifact("clip_touchup_mask", rec.root / r["mask_png"], {**meta, "key": r["key"]})
            rec.add_artifact("motion_gate", dest / f"{r['key']}.motion.json", {**meta, "clip": f"{r['key']}.mp4"})
        rec.event("import", "accepted", {"job_id": job_id, "kind": "clip_touchup", "actual_units": 0,
                                         "engine": "opencv", "opencv": version,
                                         "manifest_sha256": sha256_file(job_dest / "clip-touchup-manifest.json"),
                                         "files": [a["path"] for a in arts]})
    except BaseException:
        try:
            rec.rollback(snapshot)
        finally:
            for p in (dest, job_dest, stage):
                shutil.rmtree(p, ignore_errors=True)
            for p, existed in parents.items():
                if not existed:
                    try:
                        p.rmdir()
                    except OSError:
                        pass
        raise
    shutil.rmtree(stage, ignore_errors=True)
    for r in rows:
        g, m_ = r["motion_gate"], r["measured"]
        print(f"Touched up clip {r['key']} as job {job_id} (OpenCV {version}, 0 CU): mask {m_['mask_pixels']} px in "
              f"{m_['mask_bbox']}, outside the mask PSNR {m_['outside_mask']['psnr_db']} dB, motion gate "
              f"{'pass' if g['pass'] else 'FAIL'}{' (needs review)' if g['needs_review'] else ''}. Source "
              f"{r['source']} unchanged (sha256 {r['source_sha256'][:12]}...), output sha256 {r['output_sha256'][:12]}...")
    print(f"Look at clip_touchup/{job_id}/<key>.before.png, .after.png and .mask.png at full size; then adopt the "
          f"touched clip: \"clips\": {{\"<shot>\": {{\"job\": \"{job_id}\", \"takes\": [\"<key>\"]}}}}.")
    return 0


def _refuse_gate_fails(rec, files, jobs, base):
    """A still whose gate.json is a certain fail (pass false, needs_review false) does not enter the film
    unless an override reason is recorded: in the pick that chose it (--override-fail) or, for a single image,
    in picks/gate-overrides.json {"<key>": "<reason>"}. needs_review stays advisory."""
    allowed = {}
    path = rec.root / "picks" / "gate-overrides.json"
    if path.is_file():
        allowed.update({k: v for k, v in _json(path).items() if isinstance(v, str) and v.strip()})
    for job, _, cands in jobs[base + 1:]:
        if cands:
            allowed.update({k: v.get("reason") for k, v in _latest_pick_overrides(rec, job["job_id"]).items()
                            if v.get("level") == "fail" and v.get("reason")})
    blocked = []
    for key, src in files.items():
        gate_path = src.with_name(src.stem + ".gate.json")
        if not gate_path.is_file():
            continue
        try:
            gate = json.loads(gate_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(gate, dict) and gate.get("pass") is False and not gate.get("needs_review") \
                and key not in allowed:
            blocked.append(f"{key} ({'; '.join(str(n) for n in gate.get('notes') or []) or 'gate failed'})")
    if blocked:
        raise Stop("the film's stills include a certain gate fail: " + " | ".join(sorted(blocked)),
                   f"Redo the still, pick another candidate, or record why it stands: --override-fail on "
                   f"{PROG} pick, or a reason in {rec.root / 'picks' / 'gate-overrides.json'} "
                   "({\"<key>\": \"<reason>\"})")


def _film_stills(rec, t, out):
    """The film's stills: the latest complete stills job, with any later imported job whose
    keys are all already in it applied as a patch (it replaces just those stills, e.g. one
    character regenerated). A candidates job (<key>--cN files) is never a base: it patches only
    its picked candidates, renamed to <key>, and contributes nothing until picked. A retouch,
    touchup or edit job is always such a patch (its <key>--mask files never enter the film). A held
    key whose film still is a picked edit is released: the edit is that shot's approved still.
    Linked into film/<t>/stills so the film reads one folder."""
    jobs = []
    for j in _jobs(rec):
        if j["kind"] in PICK_KINDS and j["target"] == t and j["imported"] and not _ended(j):
            files = _stills_files(rec, j["job_id"], j["kind"])
            cands = _candidate_files(files)
            if j["kind"] in PATCH_KINDS:
                files, cands = {}, cands or {"": {}}  # picks only; never a base or a whole job
            jobs.append((j, files, cands))
    base = None
    for i, (job, keys, cands) in enumerate(jobs):
        if cands:
            continue
        if base is None or not set(keys) <= set(jobs[base][1]):
            base = i
    if base is None:
        raise Stop(f"{t} has no ordinary stills job to use as a base (candidates jobs only patch)",
                   next_action(rec.root))
    files = dict(jobs[base][1])
    origin = {}  # key -> kind of the job its film still now comes from (patches only)
    patches, unpicked = [], []
    for job, keys, cands in jobs[base + 1:]:
        if not cands:
            files.update(keys)
            origin.update({k: job["kind"] for k in keys})
            patches.append(job["job_id"])
            continue
        choices = _latest_pick(rec, job["job_id"])
        if not choices:
            unpicked.append(job["job_id"])
            continue
        for key, c in choices.items():
            src = rec.root / c["file"]
            if sha256_file(src) != c["sha256"]:
                raise Stop(f"picked still {c['file']} changed since it was picked",
                           f"{PROG} pick --root {rec.root} --job {job['job_id']} --choices <json>")
            files[key] = src
            origin[key] = job["kind"]
        patches.append(job["job_id"])
    held, substitutes = _held_keys(rec, t), {}
    released = [k for k in held if origin.get(k) == "edit"]
    held = [k for k in held if k not in released]
    if held:
        files, substitutes = _apply_hold(files, held)
    _refuse_gate_fails(rec, files, jobs, base)
    merged = out / "stills"
    if merged.exists():
        shutil.rmtree(merged)
    merged.mkdir()
    for key, src in files.items():
        dst = merged / (key + src.suffix)  # a picked <key>--cN file lands as <key>
        try:
            os.link(src, dst)  # same disk: no copy of the image bytes
        except OSError:
            shutil.copy2(src, dst)
    meta = {"base": jobs[base][0]["job_id"], "patches": patches}
    if unpicked:
        meta["unpicked"] = unpicked
    if held:
        meta["held"] = sorted(held, key=_shot_order)
        meta["substitutes"] = substitutes
    if released:
        meta["released_by_edit"] = sorted(released, key=_shot_order)
    return merged, meta


def _shot_order(key):
    """Sort key of a still key f01s007-4: scene prefix, then the shot number."""
    scene, _, shot = key.rpartition("-")
    return (scene, int(shot) if shot.isdigit() else 0, key)


def _held_keys(rec, t) -> list:
    holds = _artifacts(rec, "stills_hold", target=t)
    return list(holds[-1]["meta"]["keys"]) if holds else []


def _apply_hold(files, held):
    """Held keys never use their own file: each takes the file of the nearest non-held key of its
    scene (the previous key in order, else the next). A scene with every shot held takes the last
    approved key of the previous scene, else the first approved key of the next one. Returns
    (files, {held key: {"use": substitute, "cross_scene": bool}})."""
    files = {k: v for k, v in files.items() if k not in held}
    universe = sorted(set(files) | set(held), key=_shot_order)
    approved = [k for k in universe if k not in held]
    if not approved:
        raise Stop("every shot of the film is held: no approved still to show",
                   f"Approve stills (pick) or release holds: {PROG} hold --root <dir> --film <n> --clear")
    subs = {}
    for key in sorted(held, key=_shot_order):
        scene = key.rpartition("-")[0]
        same = [k for k in universe if k.rpartition("-")[0] == scene]
        i = same.index(key)
        pick = next((k for k in reversed(same[:i]) if k not in held), None) \
            or next((k for k in same[i + 1:] if k not in held), None)
        cross = pick is None
        if cross:
            before = [k for k in approved if _shot_order(k)[0] < scene]
            pick = before[-1] if before else next(k for k in approved if _shot_order(k)[0] > scene)
        subs[key] = {"use": pick, "cross_scene": cross}
    out = dict(files)
    for key, sub in subs.items():
        out[key] = files[sub["use"]]
    return out, subs


def cmd_hold(args):
    """Record which shots of a film have no approved still: the film shows the nearest approved
    still of the same scene for them (latest call wins; --clear removes the holds)."""
    rec = _record(args.root)
    t = _film_target(args.film)
    if args.clear == bool(args.keys):
        raise Stop("hold needs exactly one of --keys or --clear",
                   f"{PROG} hold --root {rec.root} --film {args.film} --keys k1,k2 | --clear")
    keys = [] if args.clear else sorted({k.strip() for k in args.keys.split(",") if k.strip()},
                                        key=_shot_order)
    bad = [k for k in keys if not re.fullmatch(r".+-[0-9]+", k)]
    if bad:
        raise Stop(f"not a still key: {', '.join(bad)}", "Keys look like f01s007-4")
    version = len(_artifacts(rec, "stills_hold", target=t)) + 1
    path = _write_json(rec.root / "holds" / f"{t}.hold-{version}.json", {"target": t, "keys": keys})
    rec.add_artifact("stills_hold", path, {"target": t, "keys": keys, "version": version})
    rec.event("hold", "recorded", {"target": t, "version": version, "keys": keys})
    print(f"{len(keys)} shot(s) of {t} held" + (": " + ", ".join(keys) if keys else " (cleared)")
          + ". The film shows the nearest approved still of the same scene for them.")


def _line_ends(script, units, timing) -> list:
    """Measured end time of each reel line (a line may hold several sentences/units)."""
    lang = script["language"]
    ends, k = [], 0
    for line in reel.spoken(script):
        k += len(block_parts(line, lang))
        ends.append(timing[k - 1]["end"])
    if k != len(units):
        raise Stop("reel narration units do not match the script lines", "Report this as a bug")
    return ends


def _reel_track(rec, n, script, narr, folder):
    units = voice_units(_reel_scene(script, n), {"description": ""}, None, script["language"],
                        narr.get("style"))   # an imported take is continuous: its own pauses, none added
    timing, prov = _measured_track(rec, units, narr, folder / "narration.wav")
    return units, timing, prov


def _reel_set_script(rec, args, n, t, folder):
    script = _json(args.script)
    try:
        reel.validate_script(script)
    except ValueError as e:
        raise Stop(f"reel script rejected: {e}", "Fix the script per references/reel-recipe.md")
    built = _reel_narration(rec, n, imported=False)
    planned, detail = _plan_event(rec, n)
    if detail is not None:  # R27: re-voicing retires the plan only once none of its batches is active
        live = [j["job_id"] for j in _jobs(rec) if j["kind"] == "reel_clips" and j["target"] == t
                and j["order"] > planned and not _ended(j)]
        if live:
            raise Stop(f"{t} has active reel_clips batch(es) {', '.join(live)} of its shot plan",
                       "Re-voicing: supersede (never ran) or close (ran) each of them first; imported "
                       "clips cannot be retired, so re-voice as a new reel number instead")
    elif built and built["job_id"] not in _misfits(rec):
        raise Stop(f"{t} narration was already built from its script", f"{PROG} status --root {rec.root}")
    try:   # the public-site switch: while the website is hidden, no #theearnalism and no address in the caption
        caption = site.guard(site.strip_tags(reel.caption(script, args.hashtags or [])), f"{t} caption")
    except ValueError as e:
        raise Stop(f"reel caption refused: {e}", "Fix the script or hashtags so the caption names no website")
    _write_json(folder / "script.json", script)
    (folder / "caption.txt").write_text(caption + "\n", encoding="utf-8")
    for kind, name in (("reel_script", "script.json"), ("caption", "caption.txt")):
        rec.add_artifact(kind, folder / name, {"target": t})
    rec.event("reel", "scripted", {"target": t, "shots": "planned from the measured narration"})
    print(f"Reel {n}: script and caption written. Shots are planned after its narration is imported "
          f"and measured ({PROG} reel {n} --plan-shots).")


def _reel_plan_shots(rec, n, t, folder):
    script = _reel_script(rec, n)
    narr = _reel_narration(rec, n)
    if script is None or narr is None:
        raise Stop(f"{t} needs a script and its imported narration before shots are planned",
                   next_action(rec.root))
    if _planned_shots(rec, n)[0] is not None:
        raise Stop(f"{t} shots are already planned; re-planning would desynchronise its stills and clips",
                   f"{PROG} status --root {rec.root}")
    units, timing, prov = _reel_track(rec, n, script, narr, folder)
    seconds = timing[-1]["end"]
    try:
        reel.validate_script(script, narration_seconds=seconds)
    except ValueError as e:
        rec.event("reel", "narration_misfit", {"target": t, "narration_job_id": narr["job_id"],
                                               "narration_seconds": seconds})
        raise Stop(f"QC failure: {e}", next_action(rec.root), code=5)
    clip = colab_jobs.reel_clip_seconds()
    shots = reel.shot_list(script, clip, seconds, _line_ends(script, units, timing))
    _write_json(folder / "shots.json", shots)
    rec.add_artifact("shot_list", folder / "shots.json", {"target": t, "narration_job_id": narr["job_id"]})
    rec.event("reel", "shots_planned", {"target": t, "shots": len(shots), "clip_seconds": clip,
                                        "narration_seconds": seconds, "narration_job_id": narr["job_id"],
                                        "shots_sha256": sha256_file(folder / "shots.json")})
    print(f"Reel {n}: measured narration {seconds:.2f} s -> {len(shots)} shots of {clip:.4f} s "
          f"(last {shots[-1]['seconds']:.2f} s), in batches of at most {colab_jobs.MAX_CLIPS_PER_BATCH}.")


# ---------------------------------------------------------------- the $0 reel route: excerpt + still shots
_SENTENCE_END = ("।", "॥", ".", "!", "?", "…")
_CLOSERS = "”’\"')»] "


def _ends_sentence(text: str) -> bool:
    """The unit's text ends a sentence: its last character before closing quotes is a full stop (। . ! ? …)."""
    return (text or "").rstrip().rstrip(_CLOSERS).endswith(_SENTENCE_END)


def _film_unit_grid(rec, plan, parent) -> list:
    """[(unit dict, ends a sentence)] of the parent film narration job's grid (the plan's units in its voice style),
    in film order."""
    m = re.fullmatch(r"film-0*([1-9][0-9]*)", str(parent["target"] or ""))
    films = plan["plan"]["films"]
    if not m or int(m.group(1)) > len(films):
        raise Stop(f"{parent['job_id']} is not a film narration job of this plan", "Name the film's narration job")
    out = []
    for sc in films[int(m.group(1)) - 1]["scenes"]:
        units = voice_units(sc, {"description": ""}, None, plan["language"], parent.get("style"))
        bounds = unit_boundaries(sc, plan["language"], parent.get("style"))
        out += [(u, b != "clause" and _ends_sentence(u["text"])) for u, b in zip(units, bounds)]
    return out


def _reel_excerpt(rec, args, n, t, folder):
    """reel N --excerpt-of <film narration job> --span <first unit>..<last unit>: file the parent's own unit WAVs of
    a span of whole sentences, byte for byte, as reel-N narration (0 credits, the parent's engine and model, the
    span and every sha256 in the manifest). Nothing is generated; the script's lines must be exactly those words."""
    script = _reel_script(rec, n)
    if script is None:
        raise Stop(f"{t} needs its script before narration is filed", f"{PROG} reel {n} --root {rec.root} --script <script>")
    if _plan_event(rec, n)[1] is not None:
        raise Stop(f"{t} shots are already planned from its narration", f"{PROG} status --root {rec.root}")
    built = _reel_narration(rec, n, imported=False)
    if built and built["job_id"] not in _misfits(rec):
        raise Stop(f"{t} narration was already built from its script ({built['job_id']})",
                   f"{PROG} status --root {rec.root}")
    waiting = [j["job_id"] for j in _jobs(rec) if j["kind"] == "narration" and j["target"] == t
               and (j["unfinished"] or (not j["imported"] and not _ended(j)))]
    if waiting:
        raise Stop(f"{t} has narration job(s) {', '.join(waiting)} built and not ended",
                   f"{PROG} supersede <job_id> --root {rec.root} --reason \"<why>\", then rerun")
    span = re.fullmatch(r"([A-Za-z0-9-]+)\.\.([A-Za-z0-9-]+)", args.span or "")
    if not span:
        raise Stop(f"--span must be <first unit_key>..<last unit_key>, got {args.span!r}",
                   "Name the first and last voice unit of the excerpt, e.g. --span f01s023-001..f01s023-004")
    parent = _find(rec, args.excerpt_of)
    if parent is None:
        raise Stop(f"no job {args.excerpt_of} on record", f"{PROG} status --root {rec.root}")
    if parent["kind"] != "narration" or not str(parent["target"] or "").startswith("film-") or parent.get("redo"):
        raise Stop(f"{parent['job_id']} is not a film narration job", "Name the film's own narration job")
    if not parent["imported"] or _ended(parent) or _text_stale(rec, parent):
        raise Stop(f"{parent['job_id']} is not an imported, current film narration job",
                   "Name the narration the film uses")
    plan = _plan(rec)
    if script["language"] != plan["language"]:
        raise Stop(f"the reel script is in {script['language']}, the film narration in {plan['language']}",
                   "An excerpt keeps the film's language")
    grid = _film_unit_grid(rec, plan, parent)
    keys = [u["unit_key"] for u, _ in grid]
    first, last = span.groups()
    if first not in keys or last not in keys or keys.index(first) > keys.index(last):
        raise Stop(f"--span {args.span} does not name two units of {parent['job_id']} in film order",
                   "Use unit keys of the film's narration grid (e.g. its take manifest units)")
    i, j = keys.index(first), keys.index(last)
    if (i > 0 and not grid[i - 1][1]) or not grid[j][1]:
        raise Stop(f"--span {args.span} is not whole sentences: it must start after a sentence end and end on one",
                   "Move the span to sentence boundaries")
    picked = [u for u, _ in grid[i:j + 1]]
    style = parent.get("style")
    reel_units = voice_units(_reel_scene(script, n), {"description": ""}, None, script["language"], style)
    parts = sum(len(block_parts(line, script["language"])) for line in reel.spoken(script))
    norm = lambda x: " ".join(x.split())
    if parts != len(reel_units) or [norm(u["text"]) for u in reel_units] != [norm(u["text"]) for u in picked]:
        raise Stop(f"the {t} script does not match the words of --span {args.span} unit for unit "
                   f"({len(reel_units)} script units, {len(picked)} in the span)",
                   "Write the script's lines as exactly the span's sentences, then rerun")
    rows, summary = _job_units(rec, parent)
    detail = next((e["detail"] for e in rec.data["events"] if e["stage"] == "cli" and e["result"] == "job_target"
                   and e["detail"].get("job_id") == parent["job_id"]), {})
    replaced = _replacements(rec, parent)
    voices = _voices(rec, parent)
    wav_dir = _one_dir(rec, parent)
    job_id = f"narration-excerpt-{uuid.uuid4().hex[:8]}"
    wav_dest, job_dest = rec.root / "narration" / job_id, rec.root / "jobs" / job_id
    if wav_dest.exists() or job_dest.exists():
        raise Stop(f"{wav_dest} or {job_dest} already exists", "Rerun")
    parent_manifest = parent.get("manifest") if parent.get("manifest") and Path(parent["manifest"]).is_file() else None
    stage = Path(tempfile.mkdtemp(dir=rec.root, prefix=".excerpt-"))
    try:
        (stage / "wav").mkdir()
        (stage / "job").mkdir()
        unit_rows, ex_units, segs = [], [], {}
        for k, (ru, pu) in enumerate(zip(reel_units, picked)):
            src = film.unit_wav(wav_dir, pu["unit_key"])
            dst = stage / "wav" / f"{ru['unit_key']}.wav"
            shutil.copyfile(src, dst)
            sha = sha256_file(src)
            if sha256_file(dst) != sha:
                raise Stop(f"copy of {src} differs from its source", "Rerun")
            source_job = replaced[pu["unit_key"]]["job_id"] if pu["unit_key"] in replaced else (
                next((c["job_id"] for c in parent.get("chunks") or [parent]
                      if (rec.root / "narration" / c["job_id"]).resolve() == src.parent.resolve()), parent["job_id"]))
            ex_units.append({"unit_key": ru["unit_key"], "parent_unit_key": pu["unit_key"], "source_job_id": source_job,
                             "source_path": src.resolve().relative_to(rec.root.resolve()).as_posix(), "sha256": sha})
            row = dict(rows.get(pu["unit_key"]) or {"text": pu["text"]})
            row.update(unit_key=ru["unit_key"], wav=f"narration/{job_id}/{ru['unit_key']}.wav", wav_sha256=sha,
                       excerpt_of={"job_id": source_job, "unit_key": pu["unit_key"]})
            if "edges" in row:   # the excerpt's own ends are edges of the track: their silence is trimmed there
                row["edges"] = {"head": bool(row["edges"].get("head")) or k == 0,
                                "tail": bool(row["edges"].get("tail")) or k == len(picked) - 1}
            unit_rows.append(row)
            seconds = (voices.get(pu["unit_key"]) or {}).get("segment_seconds")
            if seconds is not None:
                segs[ru["unit_key"]] = seconds
        files = {f"narration/{job_id}/{p.name}": sha256_file(p) for p in sorted((stage / "wav").iterdir())}
        manifest = {"schema": jobunits.V2, "job_id": job_id, "target": t, "kind": "narration",
                    "engine": parent.get("engine", "parler"), "model": detail.get("model"),
                    "voice_id": detail.get("voice_id"), "voice_name": detail.get("voice"),
                    "credits": 0, "voice_style": style,
                    "method": "eav.cli reel --excerpt-of: the parent narration job's own unit WAVs copied byte for "
                              "byte as the reel's units; nothing was generated or billed",
                    "excerpt": {"parent_job_id": parent["job_id"], "parent_target": parent["target"],
                                "span": [first, last], "units": ex_units,
                                "parent_manifest": (Path(parent_manifest).resolve().relative_to(rec.root.resolve())
                                                    .as_posix() if parent_manifest else None),
                                "parent_manifest_sha256": sha256_file(parent_manifest) if parent_manifest else None,
                                "edges": "the first and last unit are track edges (their silence trimmed to the "
                                         "speech, room tone under it) when the parent rows carry edges"},
                    "units": unit_rows, "cast": summary, "takes": [], "frames": [], "files": files}
        _write_json(stage / "job" / "take-manifest.json", manifest)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    ledger = _ledger(rec, args)
    month = _month()
    edition_id = rec.data["source"].get("edition_id")
    here = Path(os.path.relpath(rec.root.resolve(), ledger.path.parent.resolve())).as_posix()
    try:   # 0 Colab CU and 0 credits: the ledger records the job like an import-take
        ledger.reserve(rec.data["title_slug"], month, 0, job_id, edition_id=edition_id,
                       root=here if edition_id else None)
    except (ValueError, budget.BudgetExceeded) as e:
        shutil.rmtree(stage, ignore_errors=True)
        raise Stop(f"excerpt not filed: {e}", f"{PROG} status --root {rec.root}")
    snapshot = (list(rec.data["artifacts"]), list(rec.data["events"]))
    parents = {p: p.exists() for p in (wav_dest.parent, job_dest.parent)}
    try:
        for p in parents:
            p.mkdir(parents=True, exist_ok=True)
        (stage / "wav").rename(wav_dest)
        (stage / "job").rename(job_dest)
        meta = {"job_id": job_id, "job_kind": "narration", "engine": manifest["engine"], "model": manifest["model"]}
        rec.add_artifact(TAKE_JOB, job_dest / "take-manifest.json",
                         {**meta, "forecast_units": 0.0, "month": month,
                          "manifest": f"jobs/{job_id}/take-manifest.json", "excerpt_of": parent["job_id"]})
        rec.event("cli", "job_target", {"job_id": job_id, "target": t, "kind": "narration", "voice_style": style,
                                        "engine": manifest["engine"], "model": manifest["model"],
                                        "voice": detail.get("voice"), "voice_id": detail.get("voice_id"),
                                        "credits": 0, "excerpt_of": parent["job_id"], "span": [first, last]})
        arts = [rec.add_artifact("narration", wav_dest / p.name, meta) for p in sorted(wav_dest.iterdir())]
        rec.event("import", "accepted", {"job_id": job_id, "kind": "narration", "actual_units": 0,
                                         "engine": manifest["engine"], "credits": 0,
                                         "manifest_sha256": sha256_file(job_dest / "take-manifest.json"),
                                         "files": [a["path"] for a in arts], "excerpt_of": parent["job_id"],
                                         "span": [first, last], **({"segment_seconds": segs} if segs else {})})
    except BaseException:
        try:
            rec.rollback(snapshot)
        finally:
            for p in (wav_dest, job_dest, stage):
                shutil.rmtree(p, ignore_errors=True)
            for p, existed in parents.items():
                if not existed:
                    try:
                        p.rmdir()
                    except OSError:
                        pass
            ledger.settle(job_id, 0)
        raise
    ledger.settle(job_id, 0)
    shutil.rmtree(stage, ignore_errors=True)
    print(f"Filed {job_id} as {t} narration: units {first}..{last} of {parent['job_id']} ({len(picked)} unit WAVs "
          f"copied byte for byte, model {manifest['model']}), 0 credits, 0 Colab CU. Next: {PROG} reel {n} "
          f"--root {rec.root} --plan-shots")


STILL_MOVES = ("glide", "pan")
PORTRAIT = 9 / 16


def _render_reel_still(source: Path, out: Path, frames: int, move: dict) -> dict:
    """One 1080x1920 reel shot of `frames` frames at reel.FPS from a still: a flat glide (push-in) of a 9:16 still,
    or a 9:16 window panning across a landscape still. Only a camera move; nothing is generated."""
    seconds = frames / reel.FPS
    if move["type"] == "glide":
        res = glide.render(source, None, out, seconds, flat=True, zoom=float(move.get("zoom", 0.04)),
                           pan_x=float(move.get("pan_x", 0)), pan_y=float(move.get("pan_y", 0)),
                           ease=move.get("ease", "both"), fps=reel.FPS, size=(reel.W, reel.H))
        return {**res, "renderer": "eav.glide.render"}
    res = glide.pan_window(source, out, seconds, x0=float(move["x0"]), x1=float(move["x1"]),
                           ease=move.get("ease", "both"), fps=reel.FPS, size=(reel.W, reel.H))
    return {**res, "renderer": "eav.glide.pan_window"}


def _still_source(rec, raw, base: Path):
    """(path, the latest recorded artifact of that file) of a still the reel shot is rendered from."""
    path = Path(raw)
    path = (path if path.is_absolute() else base / path).resolve()
    try:
        rel = path.relative_to(rec.root.resolve()).as_posix()
    except ValueError:
        raise Stop(f"{raw} is outside the title root", "Use a picked still recorded under the title root")
    arts = [a for a in rec.data["artifacts"] if a["path"] == rel and a["kind"] not in ("reel_clip", "reel")]
    if not path.is_file() or not arts:
        raise Stop(f"{rel} is not a recorded artifact of this title",
                   "Use a picked portrait still, a touchup crop or a film still the record holds")
    if sha256_file(path) != arts[-1]["sha256"]:
        raise Stop(f"{rel} no longer matches the sha256 recorded for it", "Restore the recorded file")
    return path, arts[-1]


def _reel_render_stills(rec, args, n, t, folder):
    """reel N --still-shots <spec>: render planned shots locally from recorded stills, 1080x1920, one shot length of
    frames each, and record each as a reel_clip of job_kind "reel_still" bound to the current plan and narration."""
    from PIL import Image
    shots, planned, narr_id = _bound_plan(rec, n)
    spec_path = Path(args.still_shots)
    spec = _json(spec_path)
    rows = spec.get("shots") if isinstance(spec, dict) else None
    if not isinstance(rows, list) or not rows:
        raise Stop("the still-shots spec needs \"shots\": [{id, source, move}]", "See references/reel-recipe.md")
    known = {sh["id"] for sh in shots}
    ids = [r.get("id") for r in rows]
    if len(set(ids)) != len(ids):
        raise Stop(f"a shot is named twice in {spec_path.name}", "Name each shot once")
    unknown = [str(i) for i in ids if i not in known]
    if unknown:
        raise Stop(f"shot id(s) {', '.join(unknown)} are not planned in reels/{t}/shots.json", "Use the ids from shots.json")
    wan = {}
    for j in _clip_jobs(rec, n, planned):
        for sc in _json(j["inputs_zip"].parent / "job.json")["scenes"]:
            wan[sc["id"]] = j["job_id"]
    clash = [f"{i} ({wan[i]})" for i in ids if i in wan]
    if clash:
        raise Stop(f"shot(s) {', '.join(clash)} are held by a reel_clips batch", "Leave them to that batch")
    held = _still_clips(rec, n, planned)
    again = [i for i in ids if i in held]
    if again and not args.replace:
        raise Stop(f"shot(s) {', '.join(again)} already have a still render", "Pass --replace to render them again")
    jobs_ = []
    for r in rows:
        move = r.get("move") or {}
        if move.get("type") not in STILL_MOVES:
            raise Stop(f"{r['id']}: move type must be glide or pan, not {move.get('type')!r}",
                       "glide (a push-in on a 9:16 still) or pan (a 9:16 window across a landscape still)")
        src, art = _still_source(rec, r.get("source") or "", spec_path.parent)
        with Image.open(src) as im:
            w, h = im.size
        if move["type"] == "glide" and abs(w / h - PORTRAIT) > 0.01 * PORTRAIT:
            raise Stop(f"{r['id']}: a glide needs a 9:16 still, {src.name} is {w}x{h}",
                       "Use a portrait pick or a 9:16 crop, or move: pan across a landscape still")
        if move["type"] == "pan":
            if w < h:
                raise Stop(f"{r['id']}: a pan needs a landscape still, {src.name} is {w}x{h}", "Use move: glide")
            if not all(isinstance(move.get(k), (int, float)) and 0 <= move[k] <= 1 for k in ("x0", "x1")):
                raise Stop(f"{r['id']}: a pan needs x0 and x1 between 0 and 1", "See references/reel-recipe.md")
        jobs_.append((r["id"], src, art, move))
    frames = int(round(colab_jobs.reel_clip_seconds() * reel.FPS))
    job_id = f"reel-still-{uuid.uuid4().hex[:8]}"
    dest = folder / "stills-clips" / job_id
    dest.mkdir(parents=True)
    done = []
    try:
        for shot, src, art, move in jobs_:
            out = dest / f"{shot}.mp4"
            info = _render_reel_still(src, out, frames, move)
            r_ = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height", "-of", "json", str(out)], check=True, capture_output=True,
                                text=True)
            st = json.loads(r_.stdout)["streams"][0]
            if (int(st["width"]), int(st["height"])) != (reel.W, reel.H) or \
                    film._duration(out) < frames / reel.FPS - 1 / (2 * reel.FPS):
                raise Stop(f"{shot}: the render is not {reel.W}x{reel.H} for {frames} frames", "Report this as a bug")
            done.append((shot, src, art, move, out, info))
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    for shot, src, art, move, out, info in done:
        rec.add_artifact("reel_clip", out, {
            "job_id": job_id, "job_kind": "reel_still", "target": t, "scene": shot, "plan_event": planned,
            "shots_sha256": sha256_file(folder / "shots.json"), "narration_job_id": narr_id,
            "source": {"path": src.resolve().relative_to(rec.root.resolve()).as_posix(), "sha256": art["sha256"],
                       "artifact_kind": art["kind"], "artifact_job_id": art["meta"].get("job_id")},
            "move": move, "renderer": info.get("renderer"), "frames": frames, "generated_motion": False,
            "credits": 0, "compute_units": 0})
    rec.event("reel", "still_clips", {"target": t, "job_id": job_id, "shots": [d[0] for d in done],
                                      "plan_event": planned, "narration_job_id": narr_id,
                                      "replaces": {i: held[i]["path"] for i in again}})
    left = [sh["id"] for sh in shots if sh["id"] not in _covered(rec, n, planned)]
    print(f"Rendered {len(done)} reel shot(s) of {t} locally from recorded stills ({job_id}, {reel.W}x{reel.H}, "
          f"{frames} frames each, $0): " + ", ".join(d[0] for d in done) + "."
          + (f" Still without a clip: {', '.join(left)}." if left else f" Every planned shot has a clip: "
             f"{PROG} reel {n} --root {rec.root} --score <bed> --score-route vcsl|ace-step:<job_id>"))


def cmd_reel(args):
    rec = _record(args.root)
    n, t = args.n, f"reel-{args.n}"
    folder = rec.root / "reels" / t
    if args.script:
        return _reel_set_script(rec, args, n, t, folder)
    if args.plan_shots:
        return _reel_plan_shots(rec, n, t, folder)
    if args.excerpt_of or args.span:
        if not (args.excerpt_of and args.span):
            raise Stop("--excerpt-of and --span go together", "Pass both")
        return _reel_excerpt(rec, args, n, t, folder)
    if args.still_shots:
        return _reel_render_stills(rec, args, n, t, folder)
    script = _reel_script(rec, n)
    if script is None or _plan_event(rec, n)[1] is None:
        raise Stop(f"{t} needs a script, its imported narration and a shot plan", next_action(rec.root))
    shots, planned, narr_id = _bound_plan(rec, n)  # R27: exactly the planned narration
    narr = _find(rec, narr_id)
    reel_units = voice_units(_reel_scene(script, n), {"description": ""}, None, script["language"])
    accepted = _accept_qc(args, reel_units)
    suspects = _truncation_gate(rec, [(narr, reel_units)], accepted, f"reel {t}")
    by_scene, jobs = {}, []
    for j in _clip_jobs(rec, n, planned, imported=True):
        jobs.append(j["job_id"])
        for a in _artifacts(rec, "reel_clip", job_id=j["job_id"]):
            if a["meta"]["scene"] in by_scene:
                raise Stop(f"shot {a['meta']['scene']} has clips in two batches", "Report this as a bug")
            by_scene[a["meta"]["scene"]] = rec.root / a["path"]
    stills = _still_clips(rec, n, planned)   # the $0 route: shots rendered locally from recorded stills
    for shot, a in stills.items():
        if shot in by_scene:
            raise Stop(f"shot {shot} has both a reel_clips clip and a still render", "Report this as a bug")
        if not (rec.root / a["path"]).is_file() or sha256_file(rec.root / a["path"]) != a["sha256"]:
            raise Stop(f"{a['path']} no longer matches its recorded sha256",
                       f"Render the shot again: {PROG} reel {n} --root {rec.root} --still-shots <spec> --replace")
        by_scene[shot] = rec.root / a["path"]
    jobs += list(dict.fromkeys(a["meta"]["job_id"] for a in stills.values()))
    missing = [sh["id"] for sh in shots if sh["id"] not in by_scene]
    if missing:
        raise Stop(f"{t}: no imported clip yet for shot(s) {', '.join(missing)}", next_action(rec.root))
    clips = [by_scene[sh["id"]] for sh in shots]
    _, _, prov = _reel_track(rec, n, script, narr, folder)
    durs = [film._duration(c) for c in clips]
    last = min(durs[-1], shots[-1]["seconds"])
    total = sum(durs[:-1]) + last
    spoken = film._duration(folder / "narration.wav")
    if spoken > total + reel.AUDIO_TOLERANCE_S:
        raise Stop(f"QC failure: narration {spoken:.2f} s is longer than the clips {total:.2f} s; "
                   "narration is never trimmed", "Report this as a bug: shots are planned from it", code=5)
    _ff("-i", folder / "narration.wav", "-af", f"apad=whole_dur={total:.3f}", "-ar", 48000,
        folder / "narration-padded.wav")
    audio, score_info = folder / "narration-padded.wav", None
    if args.score:
        if not args.score_route:
            raise Stop("--score needs --score-route vcsl or ace-step:<music job id> for the record",
                       "Rerun with --score-route")
        score_info = {"route": _score_route(rec, args.score_route), "sha256": sha256_file(args.score)}
        _check_bed(Path(args.score), total, "reel")
        _ff("-i", args.score, "-t", f"{total:.3f}", "-ar", 48000, folder / "score-cut.wav")
        try:
            mix.duck_and_master(audio, folder / "score-cut.wav", folder / "mix.wav", REEL_LUFS)
        except ValueError as e:
            raise Stop(f"QC failure: {e}", "Re-balance the reel score and rerun", code=5)
        audio = folder / "mix.wav"
    try:
        info = reel.assemble(clips, audio, folder / f"{t}.mp4", last_seconds=last)
    except ValueError as e:
        raise Stop(f"QC failure: {e}", "Fix the failing input and rerun", code=5)
    rec.add_artifact("narration_provenance", _write_json(folder / "narration-provenance.json", prov),
                     {"target": t, "narration_job_id": narr["job_id"]})
    rec.add_artifact("reel", folder / f"{t}.mp4", {"target": t, "score": score_info,
                                                   "narration_job_id": narr["job_id"],
                                                   "suspect_truncated": suspects,
                                                   "qc_accepted": sorted(accepted),
                                                   "clip_jobs": jobs,
                                                   "picture": ("reel_still" if stills and len(stills) == len(shots)
                                                               else "mixed" if stills else "reel_clips"), **info})
    rec.event("reel", "assembled", {"target": t, "seconds": info["seconds"]})
    print(f"Assembled {folder / (t + '.mp4')}: {info['seconds']:.1f} s from {len(clips)} clips in "
          f"{len(jobs)} batch(es), {info['lufs']:.1f} LUFS, narration job {_used(narr)}.")


def _assembled_narration(rec, target, artifact):
    """(narration job, its units) an assembled film/reel was built from, or None if unknown."""
    job = _find(rec, artifact["meta"].get("narration_job_id"))
    if job is None:
        return None
    if artifact["kind"] == "reel":
        n = int(target.split("-", 1)[1])
        script = _reel_script(rec, n)
        if script is None:
            return None
        return job, voice_units(_reel_scene(script, n), {"description": ""}, None, script["language"])
    plan = _plan(rec)
    scs = plan["plan"]["films"][int(target.split("-", 1)[1]) - 1]["scenes"]
    return job, [u for sc in scs for u in voice_units(sc, {"description": ""}, None, plan["language"])]


def cmd_owner_sitting(args):
    """Spec 3.7: record the owner's one sitting (sheets, voice, pronunciation list, quote) as <root>/owner-sitting.json
    (eav.owner-sitting/1); `schedule` starts narration, sheets and music only after it. Run only on the owner's words."""
    from . import schedule
    rec = _record(args.root)
    quote, by = (args.quote or "").strip(), (args.by or "").strip()
    if not quote or not by:
        raise Stop("owner-sitting needs the owner's own words (--quote) and who said them (--by)",
                   "Quote the owner exactly; never write the sitting for them")
    path = rec.root / "owner-sitting.json"
    if path.is_file() and not args.replace:
        raise Stop(f"{path} already records a sitting; nothing was written", "Add --replace for a new sitting")
    doc = {"schema": schedule.SITTING_SCHEMA, "quote": quote, "by": by,
           "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    _write_json(path, doc)
    rec.event("owner_sitting", "recorded", {"by": by, "quote": quote})
    print(f"Owner sitting recorded: {path} ({by}, {doc['at']}). Narration, sheets and music may start together "
          f"({PROG} schedule --root {rec.root}).")


def cmd_heard(args):
    """Lesson 10: record that a person listened to an approved plan's cut inside a phrase and that it holds."""
    rec = _record(args.root)
    film_dir = rec.root / "film" / _film_target(args.film)
    try:
        row = shotplan.mark_heard(film_dir, args.scene, args.shot, args.by)
    except ValueError as e:
        raise Stop(str(e), f"{PROG} plan-shots --root {rec.root} --film {args.film} --scene {args.scene} (it lists the "
                           "unheard splits)")
    rec.event("split_heard", f"{args.scene} shot {args.shot}", row)
    left = shotplan.unheard(film_dir, args.scene)
    print(f"Heard: {args.scene} shot {args.shot} (cut at {row['at_s']:.2f} s) by {row['by']}; "
          f"{len(left)} unheard split(s) left in {args.scene}.")


def cmd_qc(args):
    rec = _record(args.root)
    latest = {}
    for a in rec.data["artifacts"]:
        if a["kind"] in ("film", "reel"):
            latest[a["meta"]["target"]] = a
        elif a["kind"] == "scene_film":   # G6: a scene's own cut is checked with the same film gates
            latest[f"{a['meta']['target']}/{a['meta']['scene']}"] = a
    if not latest:
        raise Stop("nothing assembled yet", next_action(rec.root))
    film_scores = _film_score_gate(rec, args, "qc")  # every film: a current film score >= 80 (or accepted)
    out = rec.root / "qc"
    out.mkdir(exist_ok=True)
    report = {"advisory_only": ["contact sheets need a human/visual check"],
              "listening": "unassessed until the owner reviews the package", "items": {}}
    failed = []
    for target, a in sorted(latest.items()):
        video = rec.root / a["path"]
        m = mix.measure(video)
        # C1: one flat file per target ("film-01/f01s014" -> "film-01--f01s014"; "--" never occurs in a film or reel
        # target), so a scene cut and the whole film never share or nest an output path
        sheet_path = out / f"{target.replace('/', '--')}-contact.jpg"
        sheet_path.parent.mkdir(parents=True, exist_ok=True)
        sheet = qc.contact_sheet(video, sheet_path)
        lufs = REEL_LUFS if a["kind"] == "reel" else FILM_LUFS
        shots_film = a["kind"] in ("film", "scene_film") and a["meta"].get("mode") == "shots"   # R10: -1.5 dBTP
        checks = {"loudness": abs(m["lufs"] - lufs) <= LUFS_TOL,
                  "true_peak": m["true_peak"] <= (film.SHOT_TP_MAX if shots_film else TP_MAX)}
        item = {"sha256": sha256_file(video), **m, "contact_sheet": sheet.name}
        blockers = ((a["meta"].get("stills") or {}).get("release_blockers") or []) if a["kind"] != "reel" else []
        if blockers:   # I2: an unverified licence blocks release; qc fails until the owner clears it
            item["release_blockers"] = blockers
            checks["licences"] = False
            report["advisory_only"] += [f"{target} still {b['key']}: {b['blocker']}" for b in blockers]
        if shots_film:
            film_dir = rec.root / "film" / a["meta"]["target"]
            gate_checks, detail, not_run = qc.film_gates(video, film_dir, a["meta"]["scenes"], _plan(rec)["language"],
                                                         vtt=video.with_suffix(".vtt"))
            review = a["meta"].get("motion_review") or {}   # I12: advisory takes reach the owner's report
            if review:
                item["motion_review"] = review
                report["advisory_only"] += [f"{target} {r['scene']} shot {r['shot']}: Wan take {k} needs a look "
                                            f"({r['notes']}; {r['contact_sheet']})" for k, r in sorted(review.items())]
            words = sorted(p_.name[:-len(".voicecheck.json")] for p_ in
                           (film_dir / "voice" / "passages").glob("*.voicecheck.json")
                           if p_.name.split("-p")[0] in a["meta"]["scenes"]
                           and "words" in (json.loads(p_.read_text(encoding="utf-8")).get("not_run") or []))
            if words:   # M6: the passages whose word check did not run
                item["words_not_run"] = words
                report["advisory_only"].append(f"{target}: word check NOT RUN for {len(words)} passage(s): "
                                               + ", ".join(words))
            face_items, face_flagged, face_sheets, face_fails, face_missing = {}, [], {}, [], []
            face_stale, face_unjudged, unrecorded = [], [], False
            id_fails, id_not_run, id_flagged, id_sheets, id_json, id_over = [], [], [], {}, {}, {}
            recorded = a["meta"].get("face_media")   # I3: the media in the cut, recorded at film --shots
            for sid in a["meta"]["scenes"]:
                ires = _scene_identity(rec, a["meta"]["target"], sid,
                                       [m for m in recorded if m["scene"] == sid] if recorded is not None
                                       else _scene_face_media(rec, a["meta"]["target"], sid)[0])
                if ires["not_run"]:
                    id_not_run.append(f"{sid}: {ires['not_run']}")
                id_fails += ires["fails"]
                id_over.update(ires["overridden"])
                id_flagged += [{"scene": sid, **f} for f in ires["flagged"]]
                if ires["sheets"]:
                    id_sheets[sid] = ires["sheets"]
                    id_json[sid] = ires["json"]
                report["advisory_only"] += [f"{target} " + ln for ln in _identity_lines(sid, ires)
                                            if ln.startswith("IDENTITY REVIEW") or "(override:" in ln]
                fres = _scene_faces(rec, a["meta"]["target"], sid,
                                    None if recorded is None else [m for m in recorded if m["scene"] == sid])
                face_items.update(fres["items"])
                face_flagged += fres["flagged"]
                face_sheets[sid] = fres["sheet"]
                face_fails += fres["fails"]
                face_missing += ([fres["error"]] if fres["error"] else []) + fres["missing"]
                face_stale += [f"{sid} {x}" for x in fres["stale"]]
                face_unjudged += [f"{sid} {x}" for x in fres["not_judged"]]
                unrecorded |= fres["unrecorded"]
                report["advisory_only"] += [f"{target} " + ln for ln in _face_lines(sid, fres)
                                            if " REVIEW " in ln or "(override:" in ln]
            item["faces"] = {"sheets": face_sheets, "items": face_items, "flagged": face_flagged,
                             "not_judged": face_unjudged, "identity": IDENTITY_FACES_NOTE,
                             "judged": "the media recorded in the cut" if not unrecorded else
                                       "the current picks (this cut predates the face media record: rebuild it)"}
            if face_unjudged:
                report["advisory_only"].append(f"{target} faces NOT JUDGED (no eye on a face found): "
                                               + ", ".join(face_unjudged) + "; look at them on the face sheet")
            if unrecorded:
                report["advisory_only"].append(f"{target} faces: the cut has no face media record; the current picks "
                                               "were judged, not necessarily what is in the cut (rebuild with film --shots)")
            if face_stale:
                item["faces"]["stale"] = face_stale
                report["advisory_only"].append(f"{target} faces: the picks changed after the cut was assembled ("
                                               + "; ".join(face_stale) + "): faces fails until film --shots rebuilds it")
            if unrecorded:   # the current picks were judged, not the cut: no verdict on the cut until it is rebuilt
                face_missing.append("this cut predates the face media record, so what it shows was not judged "
                                    "(rebuild it with film --shots)")
            if face_missing:
                not_run["faces"] = "; ".join(face_missing)
            else:
                gate_checks["faces"] = not face_fails and not face_stale
            if face_fails:
                item["faces"]["fails"] = face_fails
            item["identity"] = {"sheets": id_sheets, "json": id_json, "flagged": id_flagged, "fails": id_fails,
                                **({"overrides": id_over} if id_over else {})}
            if id_not_run:   # missing weights, a character without anchor_file, a changed anchor: fails qc
                not_run["identity"] = "; ".join(id_not_run)
            else:            # a fail without a recorded reason, or a cut whose picks changed since it was assembled
                gate_checks["identity"] = not id_fails and not face_stale
            checks.update(gate_checks)
            unheard = {sid: u for sid in a["meta"]["scenes"] for u in [shotplan.unheard(film_dir, sid)] if u}
            if unheard:   # lesson 10: a cut inside a phrase is listened to (`heard`) or moved before delivery
                item["unheard_splits"] = unheard
                report["advisory_only"] += [f"{target} {sid} shot {u['shot']}: cut at {u['at_s']:.2f} s between "
                                            f"{u['before']!r} and {u['after']!r} not yet heard" for sid, us in
                                            sorted(unheard.items()) for u in us]
            checks["heard_splits"] = not unheard
            item["gates"] = detail
            item["not_run"] = not_run          # a gate that cannot run fails the QC, it never passes
            failed += [f"{target}:not_run:{g}" for g in not_run]
        if target in film_scores:
            item["film_score"] = film_scores[target]
        if a["kind"] == "reel":
            item["loop_ssim"] = qc.loop_score(video)
            checks["loop_close"] = item["loop_ssim"] >= LOOP_MIN
            # R26: the hook is spoken from 0.0-0.2 s (Parler's leading silence can delay it)
            narration = rec.root / "reels" / target / "narration.wav"
            onset = qc.speech_onset(narration) if narration.is_file() else None
            item["hook_onset_s"] = onset
            checks["hook_onset"] = onset is not None and 0.0 <= onset <= HOOK_ONSET_MAX_S
            checks["size_1080x1920"] = (a["meta"].get("width"), a["meta"].get("height")) == (1080, 1920)
        narration = _assembled_narration(rec, target, a)
        if narration is not None:  # advisory: film/bundle-audio refuse unaccepted ones themselves
            item["suspect_truncated"] = qc.narration_suspects(narration[1],
                                                              _one_dir(rec, narration[0]),
                                                              _voices(rec, narration[0]))
            item["qc_accepted"] = a["meta"].get("qc_accepted", [])
        item["checks"] = {k: "pass" if v else "fail" for k, v in checks.items()}
        failed += [f"{target}:{k}" for k, v in checks.items() if not v]
        report["items"][target] = item
    report["result"] = "fail" if failed else "pass"
    report["failed"] = failed
    rec.add_artifact("qc_report", _write_json(out / "report.json", report), {"failed": failed})
    rec.event("qc", report["result"], {"failed": failed})
    for target, item in report["items"].items():
        print(f"{target}: " + ", ".join(f"{k} {v}" for k, v in item["checks"].items())
              + f"; contact sheet qc/{item['contact_sheet']} (look at it)")
        faces = item.get("faces") or {}
        for f in faces.get("flagged") or []:
            where = (f"frames {f['frames'][0]}-{f['frames'][-1]}" if f["times"] else "still")
            print(f"  FACE {f['severity'].upper()} {f['scene']} shot {f['shot']} {f['key']}: {f['kind']} {where}"
                  + (f" (override: {f['override']})" if f.get("override") else ""))
        for x in faces.get("stale") or []:
            print(f"  FACE STALE {x}")
        for x in faces.get("not_judged") or []:
            print(f"  FACE NOT JUDGED {x}")
        for sid, sheet in (faces.get("sheets") or {}).items():
            print(f"  face sheet {sid}: {sheet or 'no face found'} (minute anomaly review: look at every tile)")
        ident = item.get("identity") or {}
        for f in ident.get("flagged") or []:
            print(f"  IDENTITY {f['verdict'].upper()} {f['scene']} shot {f['shot']} {f['character']}: "
                  f"{'; '.join(f['reasons'])}" + (f" (override: {f['override']})" if f.get("override") else ""))
        for sid, sheets in (ident.get("sheets") or {}).items():
            print(f"  identity sheet {sid}: {', '.join(sheets.values())} (Faces and Jewellery: look at every row)")
        if (item.get("not_run") or {}).get("identity"):
            print(f"  IDENTITY NOT RUN: {item['not_run']['identity']}")
        if item.get("suspect_truncated"):
            _print_suspects(item["suspect_truncated"], f"{target} (advisory; accepted by the owner: "
                            f"{', '.join(item['qc_accepted']) or 'none'})")
    if failed:
        raise Stop("QC failure: " + ", ".join(failed), next_action(rec.root), code=5)


def _qc_passed(rec) -> bool:
    """The latest qc came after the last film/reel assembly and passed (R26)."""
    events = rec.data["events"]
    last_media = max((i for i, e in enumerate(events)
                      if e["stage"] in ("film", "reel") and e["result"] == "assembled"), default=-1)
    qcs = [(i, e) for i, e in enumerate(events) if e["stage"] == "qc"]
    return bool(qcs) and qcs[-1][0] > last_media and qcs[-1][1]["result"] == "pass"


def cmd_bundle_audio(args):
    if getattr(args, "narration_only", False) or getattr(args, "review", False):
        # owner decision 29 Nov 2026 (--review: ElevenLabs plan Task 4); logic in eav/narration_bundle.py
        from eav import narration_bundle
        return narration_bundle.cmd(args)
    rec = _record(args.root)
    plan, src = _plan(rec), _json(rec.root / "source.json")
    lang = plan["language"]
    bundle = Path(args.out)
    if bundle.exists() and any(bundle.iterdir()):
        raise Stop(f"{bundle} is not empty", "Pass a new --out directory")
    scene_film = {}
    for i, f in enumerate(plan["plan"]["films"], 1):
        for sc in f["scenes"]:
            scene_film[sc["scene_id"]] = (i, sc)
    films = [_film_target(i) for i in range(1, len(plan["plan"]["films"]) + 1)]
    if not all(_current_films(rec, t) for t in films) or not _qc_passed(rec):
        raise Stop("bundle-audio needs every film assembled and a passing qc after the last assembly",
                   f"{PROG} qc --root {rec.root}, fix any failure, then the owner's review")
    if args.dry and (args.score_dir or args.score_route):
        raise Stop("--dry excludes --score-dir and --score-route", "Choose one")
    if args.profile == "audiobook":
        missing = [f"{k}.wav" for k in FRAME_UNITS
                   if not (args.frame_dir and (Path(args.frame_dir) / f"{k}.wav").is_file())]
        if missing:
            raise Stop("the audiobook opens with the title and author and ends with the closing word: pass "
                       f"--frame-dir <dir> holding {', '.join(f'{k}.wav' for k in FRAME_UNITS)} "
                       f"(missing: {', '.join(missing)}), narrated in the book's voice",
                       "Narrate the three units, then rerun bundle-audio --frame-dir <dir> "
                       "(or --profile film for the film-level master)")
    if not args.dry:
        if not args.score_dir:
            raise Stop("Maison audio carries narration with its background score: pass --score-dir "
                       "<dir> holding <unit_id>.wav per chapter (from `earnalism-audiobook-score`), or "
                       "--dry for narration only (recorded in the evidence draft)",
                       "Prepare one score bed per chapter, then rerun bundle-audio --score-dir <dir>")
        if not args.score_route:
            raise Stop("the evidence record must name the score's route and licence: pass --score-route "
                       "vcsl (CC0 VCSL editorial score) or ace-step:<imported music job id> (Apache-2.0)",
                       "Rerun bundle-audio with --score-route")
        args.score_route = _score_route(rec, args.score_route)
        missing = [u["unit_id"] for u in src["units"]
                   if not (Path(args.score_dir) / f"{u['unit_id']}.wav").is_file()]
        if missing:
            raise Stop(f"no chapter score for unit(s) {', '.join(missing)} in {args.score_dir}",
                       "Add <unit_id>.wav for every chapter, or rerun with --dry")
    groups, all_units = [], []
    for i, f in enumerate(plan["plan"]["films"], 1):
        job = _latest_job(rec, "narration", _film_target(i))
        style = job["style"] if job else None   # the units the job was built with (storyteller grouping)
        units = [u for sc in f["scenes"] for u in voice_units(sc, {"description": ""}, None, lang, style)]
        all_units += units
        if job:  # a missing job is refused per chapter below
            groups.append((job, units))
    args.qc_accepted = _accept_qc(args, all_units)
    args.suspect_truncated = _truncation_gate(rec, groups, args.qc_accepted, "bundle-audio")
    args.quality = {job["job_id"]: q for job, _ in groups
                    for q in [_quality_gate(rec, job, args, "bundle-audio")] if q}
    created = not bundle.exists()
    try:
        return _write_audio_bundle(rec, plan, src, lang, bundle, scene_film, args)
    except BaseException:  # the bundle was empty: leave nothing half-written behind
        if created:
            shutil.rmtree(bundle, ignore_errors=True)
        elif bundle.is_dir():
            for child in bundle.iterdir():
                shutil.rmtree(child) if child.is_dir() else child.unlink()
        raise


_PART_HEADING = re.compile(r"খণ্ড|ভাগ")


def _is_part(unit: dict) -> bool:
    """A unit is a part (not a chapter) when the plan flags it `part: true` or its title or a heading
    paragraph names it a খণ্ড or ভাগ."""
    heads = [p["text"] for p in unit["paragraphs"] if retime._HEADING_LINE.match(p["text"])]
    return bool(unit.get("part")) or any(_PART_HEADING.search(t) for t in [unit.get("title", ""), *heads])


def _audiobook_cues(args, bed, n: int, count: int, unit: dict) -> dict:
    """Title and author open the first unit, the closing word ends the last; a score bed (when given)
    plays only at the book's intro and outro, and at the start of a unit that is a part (units are
    chapters: they get no bed)."""
    frame = {k: Path(args.frame_dir) / f"{k}.wav" for k in FRAME_UNITS}
    cues = {}
    if n == 1:
        cues["opening"] = [frame["title"], frame["author"]]
    if n == count:
        cues["closing"] = frame["closing"]
    if bed:
        if n == 1:
            cues["intro"] = bed
        elif _is_part(unit):
            cues["part"] = bed
        if n == count:
            cues["outro"] = bed
        if getattr(args, "bed_throughout", None) is True:
            cues["under"] = bed   # owner Q1 = b (30 Nov 2026): also a quiet bed under the whole narration
    return cues


def _chapters(unit: dict, segs: list) -> list:
    """পরিচ্ছেদ markers: each heading paragraph (retime's heading rule) at its measured start; a unit
    with none, or with text before its first heading, also gets one at 0 titled with the unit."""
    start = {s["anchor_id"]: s["start_ms"] for s in segs}
    marks = [{"title": " ".join(p["text"].split()).lstrip("# ").rstrip("।. "), "start_ms": start[p["anchor_id"]]}
             for p in unit["paragraphs"] if retime._HEADING_LINE.match(p["text"])]
    if not marks or marks[0]["start_ms"] > segs[0]["start_ms"]:
        marks.insert(0, {"title": unit["title"], "start_ms": 0})
    return marks


def _narration_generators(rec, plan, job_ids, run_ids=()) -> list:
    """The evidence draft's narration generators: Parler jobs as one row (run_ids: every chunk and redo job
    actually voiced, in chunk order), each ElevenLabs take job as its own row (model, voice id and credits)."""
    ids = set(job_ids) | set(run_ids)
    jobs = [j for j in _jobs(rec) if j["job_id"] in ids]
    found = {j["job_id"] for j in jobs if j["engine"] == "parler"}
    parler = [i for i in run_ids if i in found] + sorted(found - set(run_ids))
    rows = []
    if parler:
        voices = sorted({j["voice"] or plan["voice"]["preset_key"] for j in jobs if j["job_id"] in parler})
        rows.append({"model": colab_jobs.NARRATION_REPO, "revision": colab_jobs.NARRATION_REVISION,
                     "licence": "Apache-2.0", "job_ids": parler,
                     "voice": voices[0] if len(voices) == 1 else voices})
    details = {e["detail"]["job_id"]: e["detail"] for e in rec.data["events"]
               if e["stage"] == "cli" and e["result"] == "job_target"}
    for j in sorted((j for j in jobs if j["engine"] != "parler"), key=lambda j: j["job_id"]):
        d = details[j["job_id"]]
        rows.append({"model": f"{d['engine']}/{d['model']}", "engine": d["engine"], "job_ids": [j["job_id"]],
                     "licence": "ElevenLabs paid-plan commercial licence (owner decision 2026-11-24)",
                     "voice": d["voice"], "voice_id": d["voice_id"], "credits": d["credits"]})
    return rows


def _passage_generators(rec, targets) -> list:
    """I11: the evidence draft's rows for Eleven v4 passage narration: model, voice and the credits of every
    import-take run of the film (passages_checked events, redos included)."""
    rows = []
    for t in sorted(targets):
        runs = [e["detail"] for e in rec.data["events"] if e["stage"] == "import"
                and e["result"] == "passages_checked" and e["detail"].get("target") == t]
        mans = [_json(rec.root / a["path"]) for a in rec.data["artifacts"] if a["kind"] == "passage_manifest"
                and a["path"].startswith(f"film/{t}/")]
        models = sorted({m["model"] for m in mans})
        rows.append({"model": [f"elevenlabs/{m}" for m in models] if len(models) != 1 else f"elevenlabs/{models[0]}",
                     "engine": "elevenlabs", "target": t, "route": "eleven-v4-passages",
                     "licence": "ElevenLabs paid-plan commercial licence (owner decision 2026-11-24)",
                     "voice": sorted({m["voice_name"] for m in mans}), "voice_id": sorted({m["voice_id"] for m in mans}),
                     "credits": sum(r.get("credits") or 0 for r in runs), "scenes": sorted({m["scene"] for m in mans})})
    return rows


def _unit_times(units, clauses) -> tuple:
    """Each voice unit's (start, end) from the scene's clause timing, by aligning their characters (whitespace
    aside). A unit edge on a clause edge takes the measured time; one inside a clause is placed by its characters
    (returned in `estimated`)."""
    def flat(t):
        return "".join(t.split())
    if flat("".join(c["text"] for c in clauses)) != flat("".join(u["text"] for u in units)):
        raise Stop("the scene's clause timing does not spell its voice units (the book's words)",
                   "Re-run scene-timing for the scene; never publish narration that differs from the book")
    edges, pos = [], 0
    for c in clauses:
        n = len(flat(c["text"]))
        edges.append((pos, pos + n, c["start"], c["end"]))
        pos += n

    def at(ch, end):
        for a, b, s0, s1 in edges:
            if (a <= ch < b) if not end else (a < ch <= b):
                if ch == (b if end else a):
                    return (s1 if end else s0), False
                return s0 + (s1 - s0) * (ch - a) / max(1, b - a), True
        return edges[-1][3], True
    out, est, pos = [], [], 0
    for u in units:
        n = len(flat(u["text"]))
        (s0, e0), (s1, e1) = at(pos, False), at(pos + n, True)
        out.append((s0, s1))
        if e0 or e1:
            est.append(u["unit_key"])
        pos += n
    return out, est


def _scene_voice_track(rec, t, scs, units, out: Path) -> tuple:
    """I11: the chapter wav of a unit narrated by the Eleven v4 passage route (its scenes' joined voices, back to
    back) and each voice unit's measured timing on it (from each scene's scene-timing clauses)."""
    film_dir = rec.root / "film" / t
    parts, timing, offset, est, shas = [], [], 0.0, [], {}
    for sc in scs:
        sid = sc["scene_id"]
        wav, tf = film_dir / "voice" / f"{sid}.wav", _timing_path(film_dir, sid)
        if not wav.is_file():
            raise Stop(f"scene {sid}: narration not imported yet (no {wav})", next_action(rec.root))
        if not tf.is_file() or _json(tf).get("voice_sha256") != sha256_file(wav):
            raise Stop(f"scene {sid} has no scene timing of its current voice", f"{PROG} scene-timing --root {rec.root} "
                       f"--film {int(t[5:])} --scene {sid}")
        x = retime.read(wav)
        mine = [u for u in units if u["unit_key"].startswith(sid + "-")]
        spans, e = _unit_times(mine, _json(tf)["timing"])
        timing += [{"unit_key": u["unit_key"], "start": round(offset + a, 3), "end": round(offset + b, 3)}
                   for u, (a, b) in zip(mine, spans)]
        est += e
        shas[sid] = sha256_file(wav)
        parts.append(x)
        offset += len(x) / retime.SR
    import numpy as np
    retime.write(out, np.concatenate(parts))
    return timing, {"wav_sha256": shas, "track_sha256": sha256_file(out), "scene_voice": shas, "estimated": est}


def _write_audio_bundle(rec, plan, src, lang, bundle, scene_film, args):
    rows, prov_units, job_ids, v4_targets, run_ids = [], {}, set(), set(), []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        bundle.mkdir(parents=True, exist_ok=True)
        for n, unit in enumerate(src["units"], 1):
            anchors = {p["anchor_id"] for p in unit["paragraphs"]}
            mine = [(fi, sc) for fi, sc in scene_film.values() if set(sc["anchor_ids"]) <= anchors]
            films_used = {fi for fi, _ in mine}
            if not mine or len(films_used) != 1:
                raise Stop(f"unit {unit['unit_id']} has no single planned film", "Re-plan the title")
            fi = films_used.pop()
            ft = _film_target(fi)
            job = _latest_job(rec, "narration", ft)
            style = job["style"] if job else CONTINUOUS
            if job:
                job_ids.add(job["job_id"])
                run_ids += [c for c in _chunk_ids(job) if c not in run_ids]  # chunk order
            units, tags, spoken = [], [], {}
            for _, sc in mine:
                vus = voice_units(sc, {"description": ""}, None, lang, style)
                tg = unit_anchors(sc, lang, style)
                if len(tg) == len(vus) and not style:
                    k = 0   # one unit per sentence part: a block's parts with their exact joiners rebuild it
                    for b in sc["blocks"]:
                        parts = block_parts(b["text"], lang)
                        spoken.setdefault(b["anchor_id"], []).append(
                            "".join(u["text"] + j for u, (_, _, j) in zip(vus[k:k + len(parts)], parts)))
                        k += len(parts)
                elif len(tg) == len(vus):   # grouped or continuous units: whole sentences, one space apart
                    for u, a in zip(vus, tg):
                        spoken.setdefault(a, []).append(u["text"])
                if len(tg) != len(vus):
                    raise Stop(f"scene {sc['scene_id']}: unit/anchor mismatch", "Report as a bug")
                units += vus
                tags += tg
            for p in unit["paragraphs"]:
                said = " ".join(spoken.get(p["anchor_id"], []))  # each block rebuilt from its units
                if said != " ".join(p["text"].split()):
                    raise Stop(f"paragraph {p['anchor_id']}: spoken units do not reproduce its text "
                               "exactly", "Refuse; never publish narration that differs from the book")
            chapter = td / f"unit-{n:03d}.wav"
            if job:
                timing, prov = _measured_track(rec, units, job, chapter)
            else:   # I11: the Eleven v4 passage route: the joined scene voices and their measured clause timing
                timing, prov = _scene_voice_track(rec, ft, [sc for _, sc in mine], units, chapter)
                v4_targets.add(ft)
            master, score_sha = td / f"unit-{n:03d}-master.wav", None
            audiobook = args.profile == "audiobook"
            offset, pauses, master_info = 0.0, [], {}
            try:
                if audiobook:  # own master: -18 LUFS, TP <= -2 dBTP, LRA 4-8 LU, mono 64 kbps, beds at part ends only
                    bed = None if args.dry else Path(args.score_dir) / f"{unit['unit_id']}.wav"
                    score_sha = sha256_file(bed) if bed else None
                    master_info = mix.master_audiobook(chapter, _audiobook_cues(
                        args, bed, n, len(src["units"]), unit), td / f"unit-{n:03d}.mp3")
                    offset = master_info["voice_offset_s"]
                    pauses = retime.detect_pauses(chapter)
                    mastered = "eav.mix.master_audiobook"
                elif args.dry:  # narration only, same -16 LUFS / -1 dBTP gate
                    mix.master(chapter, master, FILM_LUFS)
                    mastered = "eav.mix.master"
                else:  # R10: narration + best-fit score, ducked, -16 LUFS
                    bed = Path(args.score_dir) / f"{unit['unit_id']}.wav"
                    _check_bed(bed, timing[-1]["end"], f"chapter {unit['unit_id']} narration")
                    score_sha = sha256_file(bed)
                    cut = td / f"unit-{n:03d}-score.wav"
                    _ff("-i", bed, "-t", f"{timing[-1]['end']:.3f}", "-ar", 48000, "-ac", 2, cut)
                    mix.duck_and_master(chapter, cut, master, FILM_LUFS)
                    mastered = "eav.mix.duck_and_master"
            except ValueError as e:
                raise Stop(f"QC failure: {unit['unit_id']}: {e}",
                           "Re-balance that chapter (score bed or narration level) and rerun", code=5)
            mp3 = bundle / f"unit-{n:03d}.mp3"  # stereo keeps the master's measured loudness
            if audiobook:
                shutil.copy2(td / mp3.name, mp3)
            else:
                _ff("-i", master, "-ar", 48000, "-ac", 2, "-c:a", "libmp3lame", "-b:a", "96k",
                    *film.disclosure_metadata(), mp3)
            dur_ms = round(film._duration(mp3) * 1000)
            if isinstance(getattr(args, "unit_times", None), list):   # --review: each voice unit's place in the mix
                args.unit_times += [{"unit_id": unit["unit_id"], "unit_key": t["unit_key"],
                                     "start_s": round(t["start"] + offset, 3), "end_s": round(t["end"] + offset, 3)}
                                    for t in timing]
            segs, sents, unmeasured, mapping = [], [], [], {}
            for p in unit["paragraphs"]:
                times = [t for t, a in zip(timing, tags) if a == p["anchor_id"]]
                start, end = round((times[0]["start"] + offset) * 1000), round((times[-1]["end"] + offset) * 1000)
                if end > dur_ms:
                    if end - dur_ms > MP3_END_SLACK_MS:
                        raise Stop(f"{mp3.name}: measured narration ends after the MP3", "Report as a bug")
                    end = dur_ms
                segs.append({"anchor_id": p["anchor_id"], "start_offset_chars": 0,
                             "end_offset_chars": len(p["text"]), "start_ms": start, "end_ms": end})
                if audiobook:
                    got = retime.sentence_spans(p["text"], times[0]["start"], times[-1]["end"], pauses)
                    if got is None:  # too few pauses: the paragraph keeps paragraph-level timing
                        unmeasured.append(p["anchor_id"])
                        continue
                    spans, mapping[p["anchor_id"]] = got
                    ms = [(round((a + offset) * 1000), round((b + offset) * 1000)) for a, b in spans]
                    ms[0], ms[-1] = (start, ms[0][1]), (ms[-1][0], end)
                    sents += [{"anchor_id": p["anchor_id"], "sentence_index": i, "start_ms": a, "end_ms": b}
                              for i, (a, b) in enumerate(ms)]
            row = {"unit_id": unit["unit_id"], "mp3": mp3.name, "segments": segs}
            if audiobook:
                row.update(chapters=_chapters(unit, segs), sentences=sents)
            rows.append(row)
            prov_units[unit["unit_id"]] = {
                "narration_job_id": job["job_id"] if job else None, "wav_sha256": prov["wav_sha256"],
                **({"scene_voice": prov["scene_voice"], "timing_estimated": prov["estimated"]} if not job else {}),
                "chapter_wav_sha256": prov["track_sha256"], "mastered_with": mastered,
                "score_sha256": score_sha,
                "mp3_sha256": sha256_file(mp3), "mp3_duration_ms": dur_ms,
                "encoder": ("ffmpeg libmp3lame 64 kbps CBR mono 48 kHz" if audiobook
                            else "ffmpeg libmp3lame 96 kbps CBR stereo 48 kHz"),
                # gaps between consecutive voice units, [end_ms, next_start_ms]: where the preview may end
                "voice_unit_pauses_ms": [[round(a["end"] * 1000), round(b["start"] * 1000)]
                                         for a, b in zip(timing, timing[1:]) if b["start"] > a["end"]]}
            if audiobook:
                prov_units[unit["unit_id"]].update(
                    lufs=master_info["lufs"], true_peak_dbtp=master_info["true_peak"],
                    lra_lu=master_info["lra"], bed_under_voice_lu=master_info["bed_under_voice_lu"],
                    duck_db=master_info["duck_db"], release_s=master_info["release_s"],
                    voice_offset_ms=round(offset * 1000), sentences_unmeasured=unmeasured,
                    sentence_mapping=mapping)
            if "narration_chunk_job_ids" in prov:
                prov_units[unit["unit_id"]]["narration_chunk_job_ids"] = prov["narration_chunk_job_ids"]
            # multi-voice narration: who voiced each unit; expressive: pauses and room tone
            for k in ("cast", "unit_voices", "expressive"):
                if k in prov:
                    prov_units[unit["unit_id"]][k] = prov[k]
            if "replaced_units" in prov:  # units voiced by their redone take (--redo-units)
                prov_units[unit["unit_id"]]["replaced_units"] = prov["replaced_units"]
                run_ids += [v["job_id"] for v in prov["replaced_units"].values()
                            if v["job_id"] not in run_ids]
    done = getattr(args, "after_chapters", None)   # narration_bundle: the review mix, or its check (before any record)
    if callable(done) and done(bundle) is True:
        return None
    ids = sorted(job_ids)
    provenance = {"method": "eav.film.narration_track" if ids else "eav.cli scene voices + scene-timing",
                  "measured_with": "ffprobe",
                  "narration_job_id": (ids[0] if len(ids) == 1 else ids) if ids else None, "units": prov_units}
    if args.profile == "audiobook":
        provenance.update(profile="audiobook", sentence_splitter="eav.text.sentences",
                          frame_units_sha256={k: sha256_file(Path(args.frame_dir) / f"{k}.wav")
                                              for k in FRAME_UNITS})
    timing_path = _write_json(bundle / "timing.json", {"units": rows, "provenance": provenance})
    audio = [v["mp3_sha256"] for v in prov_units.values()]
    draft_path = rec.root / "maison" / EVIDENCE_DRAFT
    kept = _json(draft_path) if draft_path.is_file() else {}   # what bundle-film (narration) or the owner wrote there
    kept.pop("narration_only_release", None)   # this run's own key: stale once it is not a narration-only run
    draft = _write_json(draft_path, {**kept,
        "schema": EVIDENCE_SCHEMA,
        "status": "DRAFT_NOT_APPROVED: complete territories, term per territory, text-source licence "
                  "and cover provenance, then obtain the owner's approval; this CLI never marks clearance",
        "edition_slug": rec.data["title_slug"], "edition_id": rec.data["source"].get("edition_id"),
        "source_revision_id": rec.data["source"]["revision_id"],
        "source_content_sha256": rec.data["source"]["content_sha256"],
        "territories": [], "territories_note": "must equal the active whitelist "
        "(contracts/publication-policy.json / MAISON_PUBLICATION_TERRITORIES)",
        "formats": ["reader", "audio"], "audio_sha256": audio,
        "timing_json_sha256": sha256_file(timing_path), "term_per_territory": {},
        "text_source_licence": None, "cover_provenance": None,
        "generators": _narration_generators(rec, plan, job_ids, run_ids) + _passage_generators(rec, v4_targets),
        "dry_narration": bool(args.dry),
        "music": None if args.dry else {
            **_music_licence(args.score_route),
            "mix": (("a quiet score bed throughout the narration (never under the title or author), and at the "
                     "opening, part changes and closing, 24 LU under the voice, ducked a further 6 dB under "
                     "speech with a 1.5 s release (eav.mix.master_audiobook, -18 LUFS)"
                     if getattr(args, "bed_throughout", None) is True else
                     "score bed at the opening, part changes and closing only, 24 LU under the voice, ducked "
                     "6 dB with a 1.5 s release (eav.mix.master_audiobook, -18 LUFS)")
                    if args.profile == "audiobook" else
                    "per-chapter score bed, ducked under speech (eav.mix.duck_and_master, -16 LUFS)"),
            "score_sha256": {u: v["score_sha256"] for u, v in prov_units.items()}},
        "release_blockers": _release_blockers(rec),
        "owner_must_complete": ["territories", "term_per_territory", "text_source_licence",
                                "cover_provenance", "status", "owner_approval"]
        + (["release_blockers"] if _release_blockers(rec) else []),
        "owner_approval": None,
        "owner_approval_required": {"by": "<who approved>", "at": "<ISO 8601 time>"}})
    rec.add_artifact("evidence_draft", draft, {"bundle": str(bundle), "audio_sha256": audio})
    rec.event("bundle_audio", "drafted", {"bundle": str(bundle), "audio_sha256": audio,
                                          "timing_json_sha256": sha256_file(timing_path),
                                          "suspect_truncated": args.suspect_truncated,
                                          "qc_accepted": sorted(args.qc_accepted),
                                          **({"quality": args.quality} if getattr(args, "quality", None) else {})})
    print(f"Wrote Maison audio bundle {bundle} ({len(rows)} chapter MP3s, measured timing.json with "
          f"provenance) and evidence DRAFT {draft}, from narration job(s) {', '.join(ids)}"
          + (f" (chunks {', '.join(run_ids)})" if sorted(run_ids) != ids else "") + ".")
    print(f"Maison audio: complete and owner-approve the draft, save it under docs/evidence/, then on the "
          f"server: python manage.py attach_audiovisual_audio stage {rec.data['title_slug']} --publisher "
          f"<public_id> --bundle {bundle} --evidence docs/evidence/<file>.json; browser-test the staged "
          "revision, then attach_audiovisual_audio publish --browser-report <report.json>.")


def cmd_preview(args):
    rec = _record(args.root)
    src = _json(rec.root / "source.json")
    chapter = Path(args.bundle) / "unit-001.mp3"
    if not src["units"] or not chapter.is_file():
        raise Stop(f"{chapter} not found", f"{PROG} bundle-audio --root {rec.root} --out <bundle dir>")
    unit_id = src["units"][0]["unit_id"]
    try:  # the narration the bundle's chapter 1 was built from must still be the current one
        used = _json(Path(args.bundle) / "timing.json")["provenance"]["units"][unit_id]["narration_job_id"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Stop(f"{args.bundle}/timing.json does not name chapter 1's narration job ({e})",
                   f"{PROG} bundle-audio --root {rec.root} --out <new bundle dir>")
    job = _find(rec, used)
    current = _latest_job(rec, "narration", job["target"]) if job is not None else None
    if current is None or current["job_id"] != used:
        raise Stop(f"the bundle's chapter 1 was built from narration job {used}, which is not the "
                   f"current narration ({current['job_id'] if current else 'none'}; a retired or "
                   "replaced job is never used)",
                   f"{PROG} bundle-audio --root {rec.root} --out <new bundle dir>, then preview it")
    chapter_prov = _json(Path(args.bundle) / "timing.json")["provenance"]["units"][unit_id]
    keys = set(chapter_prov.get("wav_sha256") or {})
    built = {k: v["sha256"] for k, v in (chapter_prov.get("replaced_units") or {}).items()}
    now = {k: d["sha256"] for k, d in _replacements(rec, current).items() if k in keys}
    if built != now:
        raise Stop(f"the bundle's chapter 1 was built with redone narration take(s) "
                   f"{', '.join(f'{k} ({v[:12]})' for k, v in sorted(built.items())) or 'none'}, but "
                   f"the current ones are {', '.join(f'{k} ({v[:12]})' for k, v in sorted(now.items())) or 'none'}",
                   f"Re-assemble the film and rerun qc, then {PROG} bundle-audio --root {rec.root} "
                   "--out <new bundle dir>, then preview it")
    quality_ = _quality_gate(rec, current, args, "preview")
    out = Path(args.out)
    if out.exists() and any(out.iterdir()):
        raise Stop(f"{out} is not empty", "Pass a new --out directory")
    out.mkdir(parents=True, exist_ok=True)
    try:
        bundle_timing = _json(Path(args.bundle) / "timing.json")
        pauses = (((bundle_timing.get("provenance") or {}).get("units") or {}).get(unit_id) or {}).get(
            "voice_unit_pauses_ms")
        segments = ([{"start_ms": 0, "end_ms": pauses[0][0]}]
                    + [{"start_ms": a[1], "end_ms": b[0]} for a, b in zip(pauses, pauses[1:])]
                    + [{"start_ms": pauses[-1][1], "end_ms": pauses[-1][1] + 1}] if pauses else
                    next((u.get("segments") for u in bundle_timing.get("units") or []
                          if u.get("unit_id") == unit_id), None))
        record = preview.cut_preview(chapter, out / "preview.mp3", unit_id, segments)
    except ValueError as e:
        shutil.rmtree(out, ignore_errors=True)
        raise Stop(f"preview: {e}", "Give chapter 1 narration a pause within its first two minutes",
                   code=5)
    record["source_mp3_sha256"] = sha256_file(chapter)
    record["narration_job_id"] = used
    if quality_:
        record["quality"] = quality_
    path = _write_json(out / "preview.json", record)
    rec.event("preview", "cut", {"sha256": record["sha256"], "duration_ms": record["duration_ms"],
                                 "narration_job_id": used})
    print(f"Wrote preview clip {out / 'preview.mp3'} ({record['duration_ms']} ms, {record['bytes']} bytes) "
          f"from narration job {_used(current)} and measurement record {path}. Server: stage it as a preview_audio asset; its asset_id completes "
          "revision.validation_evidence['audio_preview'].")


def _status_section_s(rec, j):
    """R4-05: a section S run marked started whose request file does not exist is a state only root can reconcile:
    its one attempt is used and nothing was sent. Ordinary jobs print nothing here."""
    if j["job_id"] not in _section_s_ids(rec.data):
        return
    try:
        _, run = colab_jobs._section_s_registered_job(rec, j["job_id"])
    except ValueError:
        return
    if run and run["state"] == "attempt_started" and not modal_requests.request_path(rec.root, j["job_id"]).is_file():
        print(f"    SECTION S: attempt STARTED, no request file ({modal_requests.request_path(rec.root, j['job_id']).name}); "
              "the one run is used and nothing was sent. Root reconciles this by hand (a finished request may wait "
              f"as .{j['job_id']}.json.new); never request or run it again")


def cmd_status(args):
    root = Path(args.root)
    if (root / "record.json").is_file():
        rec = Record.load(root)
        s, title, month = rec.data["source"], rec.data["title_slug"], _month()
        ledger = _ledger(rec, args)
        print(f"{title}: revision {s['revision_id']} ({s['language']}), "
              f"{_title_spent(ledger, rec):.2f} CU spent/reserved for this title (lifetime cap "
              f"{_cap_note(ledger, title)}), {ledger.spent(None, month, colab_only=True):.2f} CU this month on Colab (all titles), "
              f"{_remaining(ledger, rec, month):.2f} CU remaining ({month}).")
        try:
            caps = _modal_caps(args, ledger, title)
            month_usd = f"${ledger.modal_spent(month):.2f}"
            print(f"modal: {month_usd} of ${caps['month']:.2f} this month (all titles: the latest bill, what "
                  f"settled after it and every open forecast); title: "
                  f"${ledger.modal_title_usd(title, s.get('edition_id')):.2f} of ${caps['title']:.2f} "
                  f"(UTC month {month}; the CU above are Colab work only, including Colab work on jobs that "
                  "later moved to Modal)")
        except ValueError as e:   # status still reports; every Modal request is refused until this is fixed
            print(f"modal: spend not shown ({e}); every Modal request is refused until it is fixed")
        for j in _jobs(rec):
            closed = next((e["detail"] for e in rec.data["events"] if e["result"] == "closed"
                           and e["detail"].get("job_id") == j["job_id"]), None)
            on_modal = ledger.is_modal_job(j["job_id"])
            spent = (f"{closed['usd']:.2f} USD on Modal + {closed['units']:.2f} CU Colab"
                     if closed and "usd" in closed else f"{closed['units']:.2f} CU" if closed else "")
            state = ("adopted (0 CU; imported media bound to its scene)" if j["adopted"]
                     else "imported" if j["imported"] else "superseded" if j["superseded"]
                     else f"closed (ran, not imported; {spent} settled)" if j["closed"]
                     else "supersede/close unfinished: rerun it" if j["unfinished"]
                     else (f"on Modal ({ledger.colab_units_before_modal(j['job_id']):.2f} CU of "
                           "Colab work kept, rest of the reservation released)") if on_modal
                     else "waiting for Colab")
            if j["retired"]:
                state = f"retired, never used as current ({state})"
            elif j["imported"] and _text_stale(rec, j):
                state = ("imported but STALE: made from the text before the source was rebased to "
                         f"{s['revision_id']}; film, bundle-audio and preview never use it")
            c = j["chunk"]
            part = f" chunk {c['index']}/{c['of']} of {c['group']}" if c else ""
            if j["redo"]:
                part = (f" redo of {j['redo']['source_job_id']} unit(s) "
                        f"{', '.join(j['redo']['unit_keys'])}")
            print(f"  {j['job_id']} {j['kind']} {j['target']}{part}: {state} "
                  f"(forecast {j['forecast_units']:.2f} CU)")
            _status_section_s(rec, j)
        for g in _logical(rec):
            if "of" in g:
                done = sum(c["imported"] for c in g["chunks"])
                state = ("retired: kept on record, never used as current" if g["retired"] else
                         "complete" if g["imported"] else
                         "dead: superseded" if g["superseded"] else
                         "incomplete: chunk " + ", ".join(map(str, sorted(g["missing"])))
                         + " closed; rebuild it with job --replace-chunk" if g["closed"]
                         else "incomplete")
                print(f"  group {g['job_id']} {g['kind']} {g['target']}: {done} of {g['of']} chunks "
                      f"imported ({state})")
        if _section_s_ids(rec.data):   # read-only: the register's own status (never repairs or dispatches)
            ss = colab_jobs.section_s_status(rec, ledger=ledger)
            if ss["state"] != "unused":
                print(f"  {ss['message']}")
        _status_redos(rec)
        _status_quality(rec)
        _status_cast(rec)
        rebases = [e["detail"] for e in rec.data["events"] if e["stage"] == "rebase_source"
                   and e["result"] == "ok"]
        if rebases:
            d = rebases[-1]
            print(f"  source rebased from {d['old_revision_id']} to {d['new_revision_id']} "
                  f"({len(d['changed_paragraphs'])} paragraph(s) changed: "
                  + (", ".join(f"¶{c['ordinal']}" for c in d["changed_paragraphs"]) or "none")
                  + "): film narration "
                  + (_rebase_narration_state(rec) if d["narration_stale"]
                     else "is unaffected (no narrated text changed); ")
                  + "stills and music are kept (text-independent: scene ids and still keys unchanged)")
        targets = list(dict.fromkeys(j["target"] for j in _jobs(rec) if j["kind"] == "stills"))
        for t in targets:  # per-key rule: which imported job supplies each still
            have, missing = _stills_view(rec, t)
            if not have and not missing:
                continue
            print(f"  stills {t}: {len(have)} key(s) supplied (per key, the most recently imported "
                  "non-retired job)" + (f"; no imported still yet for {', '.join(missing)}" if missing else ""))
            for job_id, keys in _stills_sources(have).items():
                print(f"    {job_id}: {', '.join(keys)}")
            for k, v in have.items():
                if "retouch" in v:
                    r = v["retouch"]
                    print(f"    retouched {k}: {r['path']} (from {r['source_path']}; {r['reason']})"
                          + ("" if v["intact"] else " -- MODIFIED or missing since recorded: restore "
                             "it from git or retouch-undo it"))
            for a in _stale_retouches(rec, t):
                m = a["meta"]
                print(f"    stale retouch {m['key']}: {a['path']} was made from {m['source_job_id']}, "
                      "which a newer stills import replaced for that key (not used; retouch the new "
                      "still if it still needs it)")


def _status_cast(rec):
    """The cast in use: from the latest film narration built with one, else what job narration
    would use now (or why it cannot)."""
    path = cast.cast_path(rec.root)
    built = None
    for j in sorted((j for j in _logical(rec) if j["kind"] == "narration" and not j.get("redo")
                     and str(j["target"] or "").startswith("film-") and not j["retired"]),
                    key=lambda j: j["order"]):
        rows, summary = _job_units(rec, j)
        if jobunits.voiced(summary):   # v1's bare {"gated": true} names no cast
            built = (j, rows, summary)
    if built:
        j, rows, c = built
        if isinstance(c.get("narrator"), dict):   # Parler: the eav.cast/1 speakers
            n = sum(1 for r in rows.values() if r.get("segments"))
            print(f"  cast {_used(j)} {j['target']}: narrator {c['narrator']['speaker']} "
                  f"({c['narrator']['gender']}, {c['narrator']['slot']}); characters "
                  + (", ".join(f"{k} {v}" for k, v in c["characters"].items()) or "none")
                  + f"; {n} segmented unit(s) of {len(rows)}")
        else:   # ElevenLabs take manifest v2: the voices of its per-unit voice map
            voices = sorted({s_.get("voice") for r in rows.values() for s_ in r.get("segments") or []
                             if s_.get("voice")})
            n = sum(1 for r in rows.values() if len(r.get("segments") or []) > 1)
            print(f"  cast {_used(j)} {j['target']}: {j.get('engine', 'elevenlabs')} voices "
                  f"{', '.join(voices) or 'none'}; {n} unit(s) joined from several takes of {len(rows)}")
    if not path.is_file():
        if not built:
            print("  cast: none (single-voice narration with the plan voice)")
        return
    if not (rec.root / "plan.json").is_file():
        print(f"  cast file {path}: checked against the source once the title is planned")
        return
    try:
        data, _ = _current_cast(rec, _plan(rec))
    except Stop as e:
        print(f"  cast file {path}: STALE or invalid, refused by job narration ({str(e)[:240]})")
        return
    lang = _plan(rec)["language"]
    try:
        c = cast.job_cast(data, cast.load_voices(language=lang), sha256_file(path), language=lang)
    except (KeyError, ValueError) as e:  # VoicesNotChosen is a ValueError
        print(f"  cast file {path}: narrator {data['narrator']['gender']}, "
              f"{len(data['characters'])} character(s), {len(data['units'])} segmented unit(s); "
              f"{e}")
        return
    if not built or built[2].get("cast_sha256") != c["cast_sha256"]:   # an ElevenLabs summary has none
        print(f"  cast file {path} (next film narration): narrator {c['narrator']['speaker']} "
              f"({c['narrator']['gender']}, {c['narrator']['slot']}); characters "
              + ", ".join(f"{k} {v['speaker']}" for k, v in c["characters"].items())
              + f"; {len(c['segments'])} segmented unit(s)")


def _film_narration(rec, t) -> dict | None:
    """{"job_id", "takes_set_sha256"} named by every scene-voice manifest of film t, or None when it has none. Scenes
    cut from different jobs or different takes never go into one film's evidence."""
    seen = {}
    for p in sorted((rec.root / "film" / t / "voice").glob("*.scene-voice.json")):
        man = _json(p)
        job, digest = man.get("job_id"), man.get("takes_set_sha256")
        if not job or not digest:
            raise Stop(f"the scene-voice manifest {p.name} of {t} names no narration job or takes digest",
                       f"{PROG} scene-voice <narration job> --root {rec.root} --film {t[-2:].lstrip('0')}")
        seen[p.name] = (job, digest)
    if len(set(seen.values())) > 1:
        raise Stop(f"the scene-voice manifests of {t} name different narrations: "
                   + "; ".join(f"{n}: {j} {d[:12]}" for n, (j, d) in seen.items()),
                   f"Rebuild every scene voice from the one approved narration: {PROG} scene-voice <job> "
                   f"--root {rec.root} --film {t[-2:].lstrip('0')}")
    if not seen:
        return None
    job, digest = next(iter(seen.values()))
    return {"job_id": job, "takes_set_sha256": digest}


def cmd_bundle_film(args):
    """Bundle one assembled, qc-passed film for Maison's private R2 delivery."""
    rec = _record(args.root)
    try:
        uuid.UUID(args.unit_id)
    except ValueError:
        raise Stop(f"--unit-id {args.unit_id!r} is not a UUID", "Pass the Maison unit's UUID")
    t = args.film
    films = _artifacts(rec, "film", target=t)
    subs = _artifacts(rec, "subtitles", target=t)
    if not films or not subs:
        raise Stop(f"{t} has no assembled film and subtitles in the record",
                   f"{PROG} film --root {rec.root}")
    mp4, srt = rec.root / films[-1]["path"], rec.root / subs[-1]["path"]
    reports = _artifacts(rec, "qc_report")
    item = None
    if _qc_passed(rec) and reports:
        report = _json(rec.root / reports[-1]["path"])
        item = report.get("items", {}).get(t)
    if (not item or report.get("result") != "pass"
            or any(v != "pass" for v in item.get("checks", {}).values())):
        raise Stop(f"bundle-film needs a passing film qc for {t} after its last assembly",
                   f"{PROG} qc --root {rec.root}")
    if item.get("sha256") != sha256_file(mp4) or films[-1]["sha256"] != item["sha256"]:
        raise Stop(f"the qc sha256 for {t} does not match the current film MP4",
                   f"{PROG} qc --root {rec.root}")
    bundle = Path(args.out)
    if bundle.exists() and any(bundle.iterdir()):
        raise Stop(f"{bundle} is not empty", "Pass a new --out directory")
    eps_path = None
    eps_arts = _artifacts(rec, "film_episodes", target=t)
    if eps_arts:
        eps_path = rec.root / eps_arts[-1]["path"]
        if not eps_path.is_file() or sha256_file(eps_path) != eps_arts[-1]["sha256"]:
            raise Stop(f"film.episodes.json of {t} changed since film --shots wrote it",
                       f"{PROG} film --root {rec.root} --shots ... (it writes the list again)")
    elif episodes.plan_path(rec.root / "film" / t).is_file():
        raise Stop(f"{t} has an episode plan but no film.episodes.json from its last assembly (film --shots writes it "
                   "only for a valid list)", f"Fix the cause it printed, then rerun {PROG} film --root {rec.root} --shots ...")
    narration = _film_narration(rec, t)   # refuses scene voices of different takes before anything is written
    label = _film_label(rec)
    lang = rec.data["source"].get("language") if label else None   # the child record's language
    if label and not lang:
        raise Stop("the translated film's record names no language", "Record the child's language, then rerun")
    manifest = film_bundle.build(mp4, srt, args.unit_id, bundle, episodes=eps_path, label=label, language=lang)
    u = manifest["units"][0]
    if narration:
        draft_path = rec.root / "maison" / EVIDENCE_DRAFT
        draft = _json(draft_path) if draft_path.is_file() else {
            "schema": EVIDENCE_SCHEMA, "edition_slug": rec.data["title_slug"],
            "status": "DRAFT_NOT_APPROVED: the film's narration only; this CLI never marks clearance"}
        draft["narration"] = narration
        _write_json(draft_path, draft)
        rec.add_artifact("evidence_draft", draft_path, {"bundle": str(bundle), "film": t})
    rec.event("bundle_film", "bundled", {"target": t, "bundle": str(bundle),
                                         "mp4_sha256": u["mp4_sha256"]})
    n_eps = len(json.loads((bundle / "film.episodes.json").read_text(encoding="utf-8"))["episodes"]) if eps_path else 0
    print(f"Bundled {t}: {u['bytes']} bytes, {u['duration_ms']} ms, mp4 {u['mp4_sha256'][:12]}"
          + (f", {n_eps} episodes" if n_eps else "") + ". Stage it with attach_audiovisual_film.")


def cmd_glide(args):
    flat = args.flat or args.depth == "-"
    depth = None if args.depth == "-" else Path(args.depth)
    for label, path in (("image", Path(args.image)), ("depth map", depth)):
        if path is not None and not path.is_file():
            raise Stop(f"{label} {path} does not exist", "Fix the path and rerun")
    res = glide.render(Path(args.image), depth, Path(args.out), args.seconds, zoom=args.zoom, pan_x=args.pan_x,
                       pan_y=args.pan_y, ease=args.ease, flat=flat, sweep=args.sweep, drain=args.drain)
    print(f"Glide {args.out}: {res['frames']} frames at 24 fps, overscan {res['base_overscan']:.3f}.")


def cmd_retime(args):
    src, text = Path(args.src), Path(args.text)
    for path in (src, text):
        if not path.is_file():
            raise Stop(f"{path} does not exist", "Fix the path and rerun")
    pauses = retime.detect_pauses(src)
    a, b = passages._bounds(retime.read(src))
    plan = retime.plan_pauses(text.read_text(encoding="utf-8"), pauses, args.seed, bounds=(a / retime.SR, b / retime.SR))
    cuts = [float(c) for c in args.cuts.split(",") if c.strip()] if args.cuts else []
    res = retime.retime(src, Path(args.dst), plan, cuts)
    print(json.dumps({"pauses": len(pauses), **res}))


def _load_transcripts(path) -> dict:
    """The Colab words cell's transcripts.json: {stem: {"sha256", "text"}} plus the model record."""
    pf = Path(path)
    try:
        data = json.loads(pf.read_text(encoding="utf-8"))
        if data.get("schema") != voicecheck.TRANSCRIPT_SCHEMA or not isinstance(data["takes"], dict):
            raise ValueError
    except (OSError, ValueError, KeyError, AttributeError):
        raise Stop(f"{pf} is not a transcripts.json written by the words cell",
                   "Run templates/words_cell.py.txt in Colab, download its transcripts.json and pass that")
    return data


def _transcript_for(data, stem, take_file):
    """The transcript text of one take, or None (not run) when absent or made for another file's bytes."""
    row = (data or {}).get("takes", {}).get(stem)
    if not isinstance(row, dict):
        return None
    if row.get("sha256") != voicecheck.sha256_file(take_file):
        print(f"Warning: the transcript of {stem} was made for different file bytes than {take_file}; "
              "it is not applied (word check NOT RUN). Transcribe the exact file you pass here, with no "
              "conversion in between (references/earnalism-voice.md).")
        return None
    return row.get("text")


def _words_note(res, data):
    w = res["metrics"].get("words")
    if data is not None and w and w["run"]:
        w["model"] = data.get("model")
    return res


def cmd_motiongate(args):
    clips = []
    for a in args.clips:
        p = Path(a)
        if p.is_dir():
            clips += sorted(p.glob("*.mp4"))
        elif p.is_file():
            clips.append(p)
        else:
            raise Stop(f"{p} does not exist", "Fix the path and rerun")
    if not clips:
        raise Stop("no .mp4 clips given", "Pass clip files or a folder of clips")
    out = Path(args.out) if args.out else None
    failed, cal = 0, None
    for c in clips:
        r = motiongate.gate_clip(c, out)
        cal = r.get("calibrated_on")
        verdict = "FAIL" if not r["pass"] else ("REVIEW" if r["needs_review"] else "pass")
        failed += not r["pass"]
        print(f"{verdict:6} {c.name}: " + ("; ".join(r["notes"]) or "smooth"))
    print(f"{len(clips)} clip(s) gated, {failed} failed. Written beside each clip (or in --out): "
          "<key>.motion.json and <key>.contact.png; the clips are untouched. "
          + (f"Thresholds calibrated on the labels {cal[:12]} only (references/calibration/)." if cal
             else "Thresholds are uncalibrated."))


def cmd_calibrate(args):
    """Evaluate (and with --propose search, with --record record) a gate's thresholds on labelled evidence."""
    if args.carry_over:
        try:
            measured = json.loads(Path(args.carry_over).read_text(encoding="utf-8"))
            link = calibrate.carry_over(args.gate, measured, measured.get("basis") or "")
        except (OSError, ValueError, AttributeError) as e:
            raise Stop(f"calibration refused: unreadable measurement {args.carry_over}: {e}",
                       "Make it with scripts/gate_equivalence.py", code=5)
        except calibrate.CalibrationRefused as e:
            raise Stop(f"calibration refused: {e}", "Nothing was recorded", code=5)
        print(f"Carried {args.gate} calibration over {link['from_code_sha256'][:12]} -> {link['to_code_sha256'][:12]} on "
              f"{link['measured']['pairs']} identical comparison(s) in {calibrate.record_path(args.gate)}.")
        return 0
    if not args.labels:
        raise Stop("calibrate needs --labels (or --carry-over MEASURED)", "Pass the labels file", code=2)
    try:
        labels, sha = calibrate.load_labels(args.labels)
        base = Path(args.base) if args.base else Path.cwd()
        if args.propose:
            p = calibrate.propose(args.gate, labels, base)
            res, thresholds = p["result"], p["thresholds"]
            for r in p["refused"]:
                print(f"REFUSED {r['changed'] or 'current values'}: misses {', '.join(r['missed'])}")
            print(f"Proposal ({p['tried']} candidate(s) tried): "
                  + (", ".join(f"{k} {v}" for k, v in p["changed"].items()) or "keep the current thresholds"))
        else:
            res, thresholds = calibrate.evaluate(args.gate, labels, None, base), None
        for row in res["items"]:
            got = row.get("predicted") or f"NOT AVAILABLE ({row['unavailable']})"
            print(f"{row['id']}: labelled {row['verdict']}, gate {got}")
        print(f"{args.gate} gate on {Path(args.labels).name} ({sha[:12]}): tp {res['tp']}, fp {res['fp']}, "
              f"tn {res['tn']}, fn {res['fn']}"
              + (f", reviews {res['reviews']} ({', '.join(res['reviewed'])}; a labelled pass predicted review is "
                 "not a false alarm)" if args.gate == "identity" and res["reviews"] else "")
              + (f"; missed {', '.join(res['missed'])}" if res["missed"] else "")
              + (f"; false alarms {', '.join(res['false_alarms'])}" if res["false_alarms"] else ""))
        if args.record:
            if args.propose and p["changed"]:
                raise calibrate.CalibrationRefused("--record records the gate's current thresholds only: adopt the "
                                                   "proposal in the gate's THRESHOLDS first, then rerun --record")
            doc = calibrate.record(args.gate, args.labels, None, base)
            print(f"Recorded {calibrate.record_path(args.gate)}: calibrated_on {doc['calibrated_on']}.")
        elif res["fn"] or res["unavailable"]:
            raise calibrate.CalibrationRefused(f"{len(res['missed'])} known-bad item(s) missed, "
                                               f"{len(res['unavailable'])} not available")
    except calibrate.CalibrationRefused as e:
        raise Stop(f"calibration refused: {e}", "Fix the labels or the thresholds; nothing was recorded", code=5)
    return 0


def cmd_lookbook_check(args):
    """Period check of the world bible (period_and_place, clean_frame, character lines) before any stills:
    prints each finding and exits 1 on any; "period:<term>" reasons in picks/gate-overrides.json are shown, not hidden."""
    rec = _record(args.root)
    bible = Path(args.bible) if args.bible else rec.root / "specs" / "world-bible.json"
    if not bible.is_file():
        raise Stop(f"{bible} does not exist", "Pass --bible <world-bible.json>")
    data = _json(bible)
    lexicon = periodcheck.load_lexicon()
    period = periodcheck.period_of(data, lexicon)
    findings = periodcheck.check(periodcheck.bible_texts(data, lexicon), lexicon, period)
    if findings:
        print(f"Look-book check ({period}): {len(findings)} period-wrong term(s) in {bible}:")
        print(periodcheck.describe(findings))
        held = periodcheck.overrides(rec.root)
        if any(f["term"] in held for f in findings):
            print("Recorded reasons stand in picks/gate-overrides.json for: "
                  + ", ".join(sorted({f["term"] for f in findings} & set(held)))
                  + " (job stills lets those terms through; this check still lists them)")
        print(f"Next: correct the bible, rerun {PROG} lookbook-check --root {rec.root}")
        return 1
    print(f"Look-book check ({period}): no period-wrong terms in {bible}.")
    return 0


def cmd_cost_report(args):
    """What a title's SETTLED ledger entries cost per job kind and per scene, and an estimate for a new title:
    N scenes times the median settled cost per scene, labelled with how many scenes it rests on. Read-only."""
    path = Path(args.ledger)
    if args.scenes is not None and args.scenes < 1:
        raise Stop(f"--scenes {args.scenes}: a new title has at least one scene", "Pass --scenes N with N >= 1")
    if not path.is_file():
        raise Stop(f"ledger {path} does not exist", "Pass --ledger <allowance-ledger.json>")
    summary = budget.cost_summary(json.loads(path.read_text(encoding="utf-8")), args.title)
    if not summary["kinds"]:
        raise Stop(f"no settled entries for title {args.title!r} in {path}", "Check --title against the ledger's slug")
    print(f"Settled cost of {args.title} (reserved, unsettled entries are not counted: {summary['open_reservations']} open)")
    print(f"{'kind':<12}{'jobs':>5}{'settled CU':>12}{'forecast CU':>13}{'overrun CU':>12}{'fixes':>7}"
          f"{'legacy 1st':>11}{'zero-cost':>10}")
    for kind, k in summary["kinds"].items():
        note = f"  ({k['no_forecast']} of {k['jobs']} without a recorded forecast)" if k["no_forecast"] else ""
        none = k["no_forecast"] == k["jobs"]   # nothing recorded: n/a, never a 0.00 that reads as "on forecast"
        fc, ov = ("n/a", "n/a") if none else (f"{k['forecast_cu']:.2f}", f"{k['overrun_cu']:.2f}")
        print(f"{kind:<12}{k['jobs']:>5}{k['settled_cu']:>12.2f}{fc:>13}{ov:>12}"
              f"{k['fixes']:>7}{k['legacy_first']:>11}{k['zero_cost']:>10}{note}")
    print(f"{'total':<12}{sum(k['jobs'] for k in summary['kinds'].values()):>5}{summary['settled_total_cu']:>12.2f}")
    legacy = sorted(j for k in summary["kinds"].values() for j in k["legacy_first_ids"])
    if legacy:   # owner 29 Nov 2026: -r1 means a fix; historical ids keep their names
        print("Counted as first attempts, not fixes (historical -rN ids with no earlier job of their base):")
        for j in legacy:
            print(f"  {j}: legacy -r{budget.fix_lineage(j)[1]} first attempt (no earlier job of its base), not a fix")
    costs = [x["settled_cu"] for x in summary["scenes"]]
    print("Per scene (settled only, jobs whose id names the scene):")
    for x in summary["scenes"]:
        print(f"  {x['scene']}  {x['settled_cu']:.2f} CU")
    if args.scenes is not None:
        if not costs:
            raise Stop("no scene in this ledger has a settled cost, so there is nothing to estimate from",
                       "Settle one scene's jobs first")
        med = statistics.median(costs)
        print(f"Estimate for {args.scenes} scene(s): {args.scenes} x {med:.2f} CU (median settled per scene) = "
              f"{args.scenes * med:.1f} CU, based on {len(costs)} scene(s) ({', '.join(x['scene'] for x in summary['scenes'])}) "
              f"of {args.title}. An estimate, not a forecast: each job still forecasts and reserves on its own.")
    return 0


def cmd_voicecheck(args):
    takes = [Path(t) for t in args.takes]
    for t in takes:
        if not t.is_file():
            raise Stop(f"{t} does not exist", "Fix the path and rerun")
    exp = [float(v) for v in args.expected.split(",")]
    if len(exp) not in (1, len(takes)):
        raise Stop("--expected needs one value or one per take", "Fix --expected and rerun")
    exp = exp * len(takes) if len(exp) == 1 else exp
    out = Path(args.out) if args.out else takes[0].parent
    out.mkdir(parents=True, exist_ok=True)
    data = _load_transcripts(args.transcripts) if args.transcripts else None
    if data is not None and not args.sources:
        raise Stop("--transcripts needs --sources <folder of <take-stem>.txt untagged book text>",
                   "Pass --sources; without source text the word check cannot run")
    words = {}   # take -> (transcript, source) where both exist
    for t in takes:
        src = Path(args.sources or ".") / f"{t.stem}.txt" if data is not None else None
        text = _transcript_for(data, t.stem, t) if src is not None and src.is_file() else None
        if text is not None:
            words[t] = (text, take.strip_tags(src.read_text(encoding="utf-8")))
    if args.profile:
        pf = Path(args.profile)
        if not pf.is_file():
            raise Stop(f"{pf} does not exist", "Fix --profile and rerun")
        prof = json.loads(pf.read_text())
    else:
        prof = voicecheck.profile(takes)
        (out / "voicecheck-profile.json").write_text(json.dumps(prof, indent=1))
    prev = Path(args.prev_tail) if args.prev_tail else None
    if prev is not None and not prev.is_file():
        raise Stop(f"{prev} does not exist", "Fix --prev-tail and rerun")
    failed, results = 0, {}
    for t, e in zip(takes, exp):
        r = _words_note(voicecheck.check(t, e, prof, prev, *words.get(t, (None, None))), data)
        prev = t
        results[t.stem] = r
        (t.parent if not args.out else out).joinpath(f"{t.stem}.voicecheck.json").write_text(
            json.dumps(r, indent=1, ensure_ascii=False))
        failed += bool(r["failures"])
        print(f"{t.name}: {'REDO ' + ','.join(r['failures']) if r['failures'] else 'PASS'}"
              + (" (word check NOT RUN: no matching transcript)" if r.get("not_run") else "")
              + (f" (word check WARNING: CER {r['metrics']['words']['cer']:.3f} above the provisional ceiling "
                 f"{r['metrics']['words']['threshold']:g}; listen)" if "words" in r.get("warnings", []) else "")
              + "".join(f" (WARNING {c}: measured {v['measured']:g} against the uncalibrated limit {v['limit']:g}; "
                        "listen, not a redo)" for c, v in sorted((r.get("warning_values") or {}).items())))
    if not args.profile and data is not None:   # the saved profile's median is of the accepted takes only
        acc = voicecheck.accepted_cers(results)
        if acc:
            (out / "voicecheck-profile.json").write_text(json.dumps(voicecheck.with_words(prof, acc), indent=1))
    print(f"Wrote <take>.voicecheck.json per take{'' if args.profile else ' and ' + str(out / 'voicecheck-profile.json')}.")
    if failed:
        print(f"Next: regenerate the {failed} REDO take(s), then rerun with --profile {out / 'voicecheck-profile.json'}")
        return 1
    return 0


def _music_roles(job, stems_dir) -> dict:
    """{stem key: drone|solo|phrase|None}: the role each item of the music job declared, else the word in its key."""
    declared = {i["key"]: i.get("role") for i in _job_json(job).get("items") or [] if isinstance(i, dict)}
    keys = sorted({p.stem for p in Path(stems_dir).iterdir() if p.is_file() and p.suffix.lower() in cue.STEM_EXTS})
    return {k: cue.stem_role(k, declared.get(k)) for k in keys}


def _cue_feedbacks(audio: Path, scene: str, lineage: list) -> list:
    """The recorded feedback of a scene whose candidate is in this lineage, oldest first: [(path, sha256, doc)]."""
    found = []
    for p in (audio / "feedback").glob(f"{scene}-*.json"):
        m = re.fullmatch(re.escape(scene) + r"-([0-9a-f]{12})(?:-(\d+))?\.json", p.name)
        if not m:
            continue
        try:
            doc = cue.load_feedback(p)
        except ValueError:
            continue
        if doc.get("candidate_sha256") in lineage:
            found.append(((lineage.index(doc["candidate_sha256"]), int(m.group(2) or 1)), p, doc))
    return [(p, sha256_file(p), doc) for _, p, doc in sorted(found, key=lambda f: f[0])]


def _cue_record_feedback(rec, args, film_dir: Path) -> int:
    """cue --feedback F.json: record the owner's notes on the current mix, bound to its sha256. Writes no mix."""
    audio = film_dir / "audio"
    wav = audio / f"{args.scene}.mix.wav"
    mj = wav.with_suffix(".json")
    if not wav.is_file() or not mj.is_file():
        raise Stop(f"scene {args.scene} has no mix to review ({wav})",
                   f"{PROG} cue --root {rec.root} --film {args.film} --scene {args.scene} --stems <music job>")
    fp = Path(args.feedback)
    if not fp.is_file():
        raise Stop(f"{fp} does not exist", "Fix --feedback and rerun")
    mix_json, mix_sha = _json(mj), sha256_file(wav)
    total = mix_json.get("seconds")
    if total is None:   # a mix written before mix.json recorded its length: the approved plan's
        try:
            total = shotplan.require_approved(film_dir, args.scene)["seconds"]
        except shotplan.NotApproved as e:
            raise Stop(str(e), f"{PROG} plan-shots --root {rec.root} --film {args.film} --scene {args.scene}")
    try:
        same_mix = [(p.name, d) for p, _, d in _cue_feedbacks(audio, args.scene, [mix_sha])]   # earlier records on it
        record = cue.validate_feedback(_json(fp), mix_json, mix_sha, sha256_file(mj), total, pending=same_mix)
    except ValueError as e:
        raise Stop(f"feedback not recorded: {e}", f"Fix {fp} (schema {cue.FEEDBACK_SCHEMA}) and rerun")
    (audio / "feedback").mkdir(parents=True, exist_ok=True)
    n = 1
    while True:   # immutable: a record is never overwritten; a second one on the same candidate is -2
        out = audio / "feedback" / f"{args.scene}-{mix_sha[:12]}{'' if n == 1 else f'-{n}'}.json"
        try:
            with open(out, "x", encoding="utf-8") as f:
                f.write(json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
            break
        except FileExistsError:
            n += 1
    sha = sha256_file(out)
    rec.event("cue", "feedback_recorded", {"scene": args.scene, "candidate_sha256": mix_sha,
                                           "base_plan_sha256": record["base_plan_sha256"],
                                           "record": out.resolve().relative_to(rec.root.resolve()).as_posix(),
                                           "sha256": sha, "keep": len(record["keep"]), "notes": len(record["notes"])})
    print(f"Recorded {out}: {len(record['keep'])} KEEP span(s), {len(record['notes'])} note(s) on mix {mix_sha[:12]}.")
    for line in cue.unapplied_notes([record]):
        print(f"Operator: {line} (not applied by cue; edit the scene's fx.json or the cue by hand)")
    print(f"Next: {PROG} cue --root {rec.root} --film {args.film} --scene {args.scene} --stems {mix_json.get('stems_job')}"
          " (the re-mix applies the recorded feedback; after a replace_stem run cue --pick first)")
    return 0


def cmd_cue(args):
    rec = _record(args.root)
    t = _film_target(args.film)
    if not args.scene:
        raise Stop("cue needs --scene (a cue belongs to one scene)", "Rerun with --scene <ID>")
    if args.feedback:
        return _cue_record_feedback(rec, args, rec.root / "film" / t)
    if not args.stems:
        raise Stop("cue needs --stems <imported music job> (or --feedback F.json to record review notes)",
                   "Rerun with --stems")
    job = next((j for j in _jobs(rec) if j["job_id"] == args.stems and j["kind"] == "music"
                and j["imported"] and not _ended(j)), None)
    stems_dir = rec.root / "music" / args.stems
    if job is None or not stems_dir.is_dir():   # I9/F13: an imported music job, never a folder copied by hand
        raise Stop(f"{args.stems} is not an imported music job of this title", next_action(rec.root))
    bank = None
    if _job_scenes(job) != [args.scene]:        # one cue per scene: never another scene's stems
        bank = bankcue.mood_banks(_job_json(job)) if not _job_scenes(job) else None
        if bank is not None:   # a shared mood bank: cued only deliberately (--bank, stems, --window), guarded below
            if not (args.bank and args.window and all(getattr(args, r) for r in cue.ROLES)) or args.pick:
                raise Stop(f"music job {args.stems} is a shared mood bank ({', '.join(sorted(bank['moods']))}), not "
                           f"scene {args.scene}'s own: a bank is cued only deliberately",
                           f"{PROG} cue --root {rec.root} --film {args.film} --scene {args.scene} --stems {args.stems} "
                           "--bank <mood> --drone <key> --solo <key> --phrase <key> --window <start_s> <end_s> "
                           "[--bed for a bed with no tonal claim] (no --pick: name each stem)")
    if bank is None and _job_scenes(job) != [args.scene]:
        raise Stop(f"music job {args.stems} is " + (f"scene {job['scene']}'s own" if job["scene"] else
                                                    "not bound to a scene") + f", not scene {args.scene}'s",
                   f"Build scene {args.scene}'s own stems: {PROG} job music --root {rec.root} --film {args.film} "
                   f"--rates <rates.json> --spec <music.json with \"scene\": \"{args.scene}\" and each item's \"role\">")
    film_dir = rec.root / "film" / t
    for other in sorted((film_dir / "audio").glob("*.mix.json")):
        doc = _json(other)
        if bank is None and doc.get("scene") != args.scene and doc.get("stems_job") == args.stems:
            raise Stop(f"scene {doc.get('scene')} already mixes stems of {args.stems}; a scene never borrows another "
                       "scene's cue", f"Build scene {args.scene}'s own music job")
    roles_of = _music_roles(job, stems_dir)
    jj = _job_json(job)
    composed = jj.get("route") == "local" or compose.COMPOSER in (jj.get("model"), jj.get("repo"))
    unlicensed = cue.stem_licence_problems(stems_dir, composed=composed)   # R6: a composed job's records, re-verified here
    if unlicensed:
        raise Stop("music stems without a licence record cue accepts: " + " | ".join(unlicensed),
                   "A locally composed cue needs its sample set, the CC0 source and each sample's sha256 "
                   "(licences.json beside the stems, rule \"owned-composition\"); rebuild the job with job music --local")
    audio = film_dir / "audio"
    mix_wav = audio / f"{args.scene}.mix.wav"
    prev = _json(mix_wav.with_suffix(".json")) if mix_wav.with_suffix(".json").is_file() else {}
    # the lineage: every reviewed candidate this mix descends from; their recorded feedback applies, accumulated
    lineage = list(prev.get("lineage") or [])
    if prev and mix_wav.is_file() and (not lineage or lineage[-1] != sha256_file(mix_wav)):   # no repeats
        lineage.append(sha256_file(mix_wav))
    feedbacks = _cue_feedbacks(audio, args.scene, lineage)
    voided = list(prev.get("voided_keep") or [])
    if args.void_keeps and not (args.by and args.by.strip() and args.reason and args.reason.strip()):
        raise Stop("--void-keeps needs --by <name> and --reason <text> (the owner's decision)",
                   "Rerun with the owner's name and reason, only on the owner's word")
    try:
        steer = cue.steer_from([d for _, _, d in feedbacks], prev.get("keep") or [], stems_job=args.stems,
                               voided=voided)
    except ValueError as e:
        raise Stop(str(e), f"Check {audio / 'feedback'}")
    for line in cue.unapplied_notes([d for _, _, d in feedbacks]):
        print(f"Operator: {line} (not applied by cue; edit the scene's fx.json or the cue by hand)")
    if args.pick:
        if not args.tonic:
            raise Stop("--pick needs --tonic (e.g. D)", "Rerun with --tonic")
        try:
            pick = cue.pick_stems(stems_dir, args.tonic, roles_of, exclude=steer.exclude)
        except ValueError as e:
            if "fix music job" in str(e):
                raise Stop(str(e), f"Build a fix music job for scene {args.scene} (the owner approves its -rN id)")
            raise Stop(str(e), "Label the music job's stems (spec item \"role\": drone|solo|phrase) and rebuild it")
        saved = cue.write_pick(stems_dir, args.tonic, pick)
        print(f"Picked {json.dumps(pick)} for tonic {args.tonic}, each within its family; saved {saved}. "
              f"Next: {PROG} cue --root {rec.root} --film {args.film} --scene {args.scene} --stems {args.stems} --fx <fx.json>")
        return 0
    try:
        sp = shotplan.require_approved(film_dir, args.scene)
    except shotplan.NotApproved as e:
        raise Stop(str(e), f"{PROG} plan-shots --root {rec.root} --film {args.film} --scene {args.scene}")
    if (sp.get("peak") or {}).get("at") is None:
        raise Stop(f"the shot plan of scene {args.scene} has no peak.at", "Set peak in the planner input and re-approve")
    roles = {r: getattr(args, r) for r in ("drone", "solo", "phrase")}
    if bank is None and not all(roles.values()):
        saved = stems_dir / "cue-pick.json"
        if not saved.is_file():
            raise Stop("cue needs --drone, --solo and --phrase (or a saved pick)", f"{PROG} cue --pick --tonic <note> first")
        roles = {r: roles[r] or _json(saved)[r] for r in roles}
    replaced = [f"{k} (the {r})" for r, k in roles.items() if k in steer.exclude]
    if replaced:
        raise Stop("stem(s) " + ", ".join(replaced) + " were replaced by score feedback (replace_stem)",
                   f"{PROG} cue --root {rec.root} --film {args.film} --scene {args.scene} --stems {args.stems} "
                   "--pick --tonic <note> (it picks among the stems left)")
    wrong = [f"{k} as the {r} ({roles_of.get(k) or 'unlabelled'})" for r, k in roles.items() if roles_of.get(k) != r]
    if wrong:
        raise Stop("stem roles do not match their families: " + ", ".join(wrong),
                   "Pick each role from its own family (cue --pick does), or label the stems in the music spec")
    bank_tmp = tempfile.TemporaryDirectory() if bank is not None else None
    bank_rec = None
    if bank is not None:
        try:
            bank_rec = _cue_bank_gate(rec, args, film_dir, bank, stems_dir, roles, sp, Path(bank_tmp.name))
        except Stop:
            bank_tmp.cleanup()
            raise
    try:
        return _cue_mix(rec, args, t, film_dir, job, stems_dir, roles, composed, sp, steer, feedbacks, lineage, voided,
                        roles_of, mix_wav, bank_rec, bank_tmp)
    finally:
        if bank_tmp is not None:
            bank_tmp.cleanup()


def _cue_bank_gate(rec, args, film_dir, bank, stems_dir, roles, sp, tmp) -> dict:
    """The guards of a mood-bank cue (eav/bankcue.py): key, variation, coverage, objective stem checks. Returns the
    record mix.json carries; a refusal is a Stop that names every failed guard and writes no mix."""
    s = sp["shots"]
    try:
        order = [sc["scene_id"] for sc in _plan(rec)["plan"]["films"][args.film - 1]["scenes"]]
    except (KeyError, IndexError, TypeError):
        order = []
    arc_path = rec.root / "make" / "inputs" / "score-arc.json"
    arc = _json(arc_path) if arc_path.is_file() else {}
    mixes = [_json(p) for p in sorted((film_dir / "audio").glob("*.mix.json"))]
    reach = bankcue.stem_reach([x["start"] for x in s], sp["peak"]["at"], sp["seconds"], cue.CARRY_S)
    try:
        return bankcue.gate(job_id=args.stems, banks=bank, mood=args.bank, roles=roles, window=tuple(args.window),
                            scene=args.scene, order=order, arc=arc, mixes=mixes, reach=reach, stems_dir=stems_dir,
                            tmp_dir=tmp, bed=args.bed)
    except bankcue.BankRefused as e:
        raise Stop(f"bank cue refused for scene {args.scene}: {e}",
                   "Choose stems, a window and a bank whose key is the scene's, that no neighbouring scene uses, "
                   "that pass the objective checks (or mark the cue --bed), or build the scene's own music job")


def _cue_mix(rec, args, t, film_dir, job, stems_dir, roles, composed, sp, steer, feedbacks, lineage, voided, roles_of,
             mix_wav, bank_rec, bank_tmp):
    audio = film_dir / "audio"
    voice = Path(args.voice) if args.voice else film_dir / "voice" / f"{args.scene}.wav"
    if not voice.is_file():
        raise Stop(f"the scene voice {voice} does not exist", "Pass --voice <retimed wav> or put it there")
    fx = _json(args.fx) if args.fx else {}
    base = Path(args.fx).parent if args.fx else Path(".")
    items = {k: [{**e, "path": str(base / e["path"])} for e in fx.get(k, [])] for k in ("ambience", "foley")}
    licences, refused = {}, []
    for e in (e for v in items.values() for e in v):   # I10: a licence on file for every sound, fail closed
        try:
            licences[e["path"]] = cue.sound_licence(e["path"], [stems_dir] if composed else [])
        except ValueError as err:
            refused.append(str(err))
    if refused:
        raise Stop("sound(s) without a licence on file: " + " | ".join(refused),
                   "Use CC0 or author-released public-domain sounds with their record: the imported film_clips "
                   "sfx/licences.json, or a licences.json beside your CC0 synthesis ({\"<file>\": {\"title\", "
                   "\"licence\": \"CC0-1.0\", \"author\", \"basis\": {\"rule\": \"cc0-synthesis\"}}})")
    try:
        stems = {r: cue.stem_path(stems_dir, k) for r, k in roles.items()}
    except ValueError as e:
        raise Stop(str(e), "Fix the stem keys and rerun")
    if bank_rec is not None:   # the windowed copies the gate wrote: scene_mix's own offsets count from the window start
        stems = {r: Path(bank_tmp.name) / f"{r}.wav" for r in roles}
    out = mix_wav
    new_void = []
    if args.void_keeps:   # owner only: KEEPs of an earlier narration are void; the records stay as written
        voice_sha = sha256_file(voice)
        new_void = [k for k in steer.keep if k.get("voice_sha256") != voice_sha]
        if not new_void:
            raise Stop("nothing to void: every KEEP this mix carries is of the current narration",
                       "Rerun cue without --void-keeps")
        at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        new_void = [{**k, "voided_for_voice_sha256": voice_sha, "by": args.by.strip(), "reason": args.reason.strip(),
                     "at": at} for k in new_void]
        steer.keep = [k for k in steer.keep if k.get("voice_sha256") == voice_sha]
    try:
        res = cue.scene_mix(voice, [s["start"] for s in sp["shots"]], sp["peak"]["at"], stems,
                            items["ambience"], items["foley"], out, sp["seconds"], steer, cue.CARRY_S)
    except ValueError as e:
        if str(e).startswith("narration changed"):
            raise Stop(str(e), "Restore the reviewed narration take, or, only on the owner's word, void the earlier "
                               f"KEEPs: {PROG} cue --root {rec.root} --film {args.film} --scene {args.scene} --stems "
                               f"{args.stems} --void-keeps --by <owner> --reason <why>")
        raise Stop(str(e), "Fix the cue input it names and rerun; no mix was written")
    amb = cue.ambience_share(items["ambience"], sp["seconds"])
    if not amb["ok"]:   # a warning, not a gate: the references keep a room bed under every scene
        print(f"warning: ambience covers {amb['share']:.0%} of scene {args.scene} (house target "
              f"{cue.AMBIENCE_MIN_SHARE:.0%}): add an ambience bed in fx.json")
    unplaced = qc.sound_on_picture(sp, list(items["ambience"]) + list(items["foley"]))   # R4, known now, not after a 40 min film
    if unplaced:
        print(f"warning: {len(unplaced)} planned sound(s) of scene {args.scene} are not placed in fx.json and qc "
              f"sound_on_picture will fail: " + "; ".join(unplaced[:6]) + (" ..." if len(unplaced) > 6 else "")
              + f". Build the file with scripts/fx_from_plan.py (a CC0 sound per planned name), then rerun cue")
    _write_json(out.with_suffix(".json"), {"scene": args.scene, "stems_job": args.stems, "stems": roles,
                                      "peak_at": sp["peak"]["at"], "voice": str(voice.resolve()),
                                      "fx": {k: [{**e, "path": str(Path(e["path"]).resolve()),
                                                  "licence": licences[e["path"]]} for e in v] for k, v in items.items()},
                                      **res, "bed": Path(res["bed"]).name, "seconds": sp["seconds"],
                                      "lineage": lineage, "feedback": [sha for _, sha, _ in feedbacks],
                                      "keep": steer.keep, "voided_keep": voided + new_void, "steer": steer.as_json(),
                                      **({"bank": bank_rec} if bank_rec is not None else {}),
                                      "listening": "unassessed"})
    if bank_rec is not None:
        rec.event("cue", "bank_cued", {"scene": args.scene, "job": args.stems, "mood": bank_rec["mood"],
                                       "stems": bank_rec["stems"], "window_s": bank_rec["window_s"],
                                       "bed": bank_rec["bed"], "looped": bank_rec["looped"]})
        print(f"Allowed bank cue: {bank_rec['allowed']}.")
    if new_void:
        rec.event("cue", "keeps_voided", {"scene": args.scene, "by": new_void[0]["by"], "reason": new_void[0]["reason"],
                                          "voice_sha256": new_void[0]["voided_for_voice_sha256"],
                                          "old_voice_sha256": sorted({k["voice_sha256"] for k in new_void}),
                                          "spans": [[k["start_ms"], k["end_ms"], k["bed_sha256"]] for k in new_void]})
        print(f"Voided {len(new_void)} KEEP span(s) of the earlier narration (by {new_void[0]['by']}); "
              "the feedback records stay as written. Listening is unassessed: review the new mix.")
    print(f"Mixed {out}: {res['lufs']:.1f} LUFS, {res['true_peak']:.1f} dBTP, voice over music {res['voice_over_music_db']:.1f} dB.")
    return 0


def cmd_review(args):
    """D7: record the owner's verdict on one scene film, bound to the film's sha256 (and the mix it was cut from).
    Run only on the owner's stated verdict, as `pick` is; a re-filmed scene needs a new review."""
    rec = _record(args.root)
    films = _plan(rec)["plan"]["films"]
    if not 1 <= args.film <= len(films) or not any(sc["scene_id"] == args.scene for sc in films[args.film - 1]["scenes"]):
        raise Stop(f"scene {args.scene} is not in film {args.film}", f"{PROG} status --root {rec.root}")
    by, notes = (args.by or "").strip(), (args.notes or "").strip()
    if not by:
        raise Stop("review needs --by (the owner, whose verdict this is)", "Rerun with --by <owner>")
    if args.verdict == "changes" and not notes:
        raise Stop("--verdict changes needs --notes (what the owner asked to change)", "Rerun with --notes \"...\"")
    t = _film_target(args.film)
    art = _scene_film(rec, t, args.scene)
    if art is None:
        raise Stop(f"scene {args.scene} has no scene film to review",
                   f"{PROG} film --root {rec.root} --film {args.film} --scene {args.scene} --shots ...")
    path = rec.root / art["path"]
    if not path.is_file() or sha256_file(path) != art["sha256"]:
        raise Stop(f"{art['path']} changed since it was assembled (or is missing); nothing was recorded",
                   f"Re-assemble it: {PROG} film --root {rec.root} --film {args.film} --scene {args.scene} --shots ...")
    mix_wav = rec.root / "film" / t / "audio" / f"{args.scene}.mix.wav"
    rec.event("review", "scene_reviewed", {"target": t, "scene": args.scene, "film": art["path"],
                                           "film_sha256": art["sha256"],
                                           "mix_sha256": sha256_file(mix_wav) if mix_wav.is_file() else None,
                                           "verdict": args.verdict, "by": by, "notes": notes})
    print(f"Recorded {by}'s verdict on scene {args.scene} ({art['path']}, {art['sha256'][:12]}): {args.verdict}"
          + (f"; notes: {notes}" if notes else "") + ".")
    return 0


def cmd_orchestrate(args):
    """The title coordinator (eav/orchestrate.py): status (default) or --run. Exit 3 when a cap stopped a build or a
    Modal request, 2 when another orchestrate holds the root."""
    from . import orchestrate
    _record(args.root)
    try:
        config = orchestrate.load_config(args.root, args.config)
        parallel = orchestrate.check_parallel(args.parallel if args.parallel is not None
                                              else config.get("parallel", orchestrate.PARALLEL_DEFAULT))
    except ValueError as e:
        raise Stop(str(e), f"Fix {args.config or Path(args.root) / orchestrate.CONFIG_NAME} or --parallel (1-4)")
    if not args.run:
        res = orchestrate.status(args.root, config)
        steps, caps = res["steps"], res["caps"]
    else:
        try:
            res = orchestrate.run(args.root, config, parallel)
        except orchestrate.Busy as e:
            raise Stop(str(e), "Wait for it to finish; one orchestrate per title root")
        rec = _record(args.root)
        steps = res.get("steps") or []
        caps = orchestrate.caps_lines(rec, config, _month())
        print(f"Ran {len(res['ran'])} step(s).")
    for line in orchestrate.status_lines(steps):
        print(line)
    for line in caps:
        print(line)
    print(f"Summary: {res['summary']}")
    if res.get("colab_prompt"):
        print(f"Colab batch prompt for the owner: {res['colab_prompt']}")
    if res.get("colab_reserved"):
        print(orchestrate.LEDGER_REMINDER)
    return 3 if res.get("cap") else 0


def _title_config(root) -> dict:
    """<root>/orchestrate.json as the title's own settings ({} when the file is missing). Read only here, for the Wan
    limit and the rates.json it names; orchestrate.py owns the file."""
    p = Path(root) / "orchestrate.json"
    if not p.is_file():
        return {}
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise Stop(f"{p} is not JSON: {e}", "Fix orchestrate.json") from None
    if not isinstance(cfg, dict):
        raise Stop(f"{p} must be a JSON object", "Fix orchestrate.json")
    if cfg.get("rates"):
        cfg["rates"] = str((p.parent / cfg["rates"]).resolve())
    return cfg


def _plan_rates(args, cfg):
    """rates.json for plan-shots: --rates, else the one orchestrate.json names, else None (the limit then falls back
    to its default and the cost is not estimated)."""
    path = getattr(args, "rates", None) or cfg.get("rates")
    if not path:
        return None
    try:
        return _json(path)
    except (OSError, ValueError) as e:
        raise Stop(f"rates.json {path} cannot be read: {e}", "Pass --rates <rates.json> or fix orchestrate.json") from None


STILLS_CANDIDATES_PER_SHOT = 3   # the runbook's stills job: 3 candidates per shot (the owner picks one)


def _scene_usd(sp: dict, rates: dict) -> float:
    """Estimated Modal US$ of one scene, each of its two GPU jobs priced alone with the forecast functions the real jobs
    use (colab_jobs.derive_compute, budget.gpu_seconds, modal_run.usd_estimate): the stills job (3 candidates per shot)
    and the film_clips job (every clip of every wan shot, continuations included, as shotplan.wan_clips_needed counts
    them, plus the depth map of every glide still). Jobs that batch several scenes share the fixed set-up, so batching
    lowers it. ValueError when rates.json lacks a measured rate."""
    shots = sp["shots"]
    wans = [s for s in shots if s["motion"] == "wan"]
    glides = [s for s in shots if s["motion"] == "glide"]
    clips = shotplan.wan_clips_needed(sp)
    stills = colab_jobs.derive_compute("stills", {}, rates, STILLS_CANDIDATES_PER_SHOT
                                       * sum(1 for s in shots if s["motion"] != "sketch"))   # a sketch has no still
    items = []
    for s in wans:
        w, h = (int(x) for x in s["wan_res"].split("x"))
        key = f"{sp['scene_id']}-{s['n']}".lower()
        for k in range(clips[s["n"]]):   # the take, then one continuation per further clip of the chain
            items.append({"key": key if k == 0 else f"{key}-c{k}", "image": f"{key}.png" if k == 0 else None,
                          "continue_from": None if k == 0 else (key if k == 1 else f"{key}-c{k - 1}"),
                          "seed": 0, "prompt": "x", "width": w, "height": h})
    items = items or [{"key": "depth", "image": "d.png", "seed": 0, "prompt": "x", "width": 1280, "height": 704}]
    film = colab_jobs.derive_compute("film_clips", {"items": items}, rates, len(items))
    if not wans:   # a scene of glides only still runs one depth-only job: its set-up and depth maps, no clip
        film["hd"] = film["sd"] = 0
        film["depth_s"] = 0
    film["depth_s"] += (rates["film_clips"].get("depth_s_per_image", colab_jobs.DEPTH_S_PER_IMAGE) * len(glides)
                        + (rates["film_clips"].get("depth_setup_s", colab_jobs.DEPTH_SETUP_S) if not wans else 0))
    names = {"l4": "L4", "a100": "A100-40GB"}
    return sum(modal_run.usd_estimate(budget.gpu_seconds(job, rates), [names[job.get("gpu", "l4")]], rates)
               for job in (stills, film))


def _print_forced_stretches(sp, timing, limit):
    """R1 at Parler pace: for each shot that holds over 6 s without a Wan beat, the legal cut times inside it (the
    measured pauses: scenevoice.cut_candidates), or, when there is none, that stretch as the only place for the scene's
    Wan shot (one performed action per 6 s)."""
    stretches = shotplan.long_stretches(sp)
    if not stretches or not timing:
        return
    cands = scenevoice.cut_candidates({"timing": timing, "length_s": sp["seconds"],
                                       "breath_min_s": (sp.get("breath_min") or {}).get("seconds"),
                                       "speech_end": sp.get("speech_end", sp["seconds"])})
    forced = 0
    for a, b in stretches:
        inside = [t for t in cands if a + 1e-9 < t < b - 1e-9]
        if inside:
            print(f"R1 stretch {a:.2f}-{b:.2f} s: legal cuts at " + ", ".join(f"{t:.2f}" for t in inside) + " s")
        else:
            forced += 1
            print(f"R1 stretch {a:.2f}-{b:.2f} s ({b - a:.1f} s): no legal cut (no measured pause inside); it is the "
                  f"only place for the scene's Wan shot ({math.ceil(round(b - a, 6) / shotplan.GAP_S)} actions)")
    if forced > limit:
        print(f"R12: {forced} stretches have no legal cut but the Wan limit is {limit} per scene: no plan meets R1 "
              "and R12; the owner decides")


def _pace_notes(rec, sp) -> list:
    """`P?` lines for plan-shots from the owner's confirmed style pack (stylepacks.pace_advice), [] for a title with no
    pack proposal. A pack that is only proposed gives one line naming the owner's command and no advice: the
    proposal is never used. Advice only: it changes no check or validate result and never refuses."""
    from . import stylepacks
    try:
        pk = _confirmed_input(rec, "style_pack")
    except Stop as e:
        return [f"P?: the style pack is proposed, not confirmed, so there is no pace advice ({e.next_action})"]
    return stylepacks.pace_advice(sp, pk["definition"]) if pk else []


def _shared_media(rec, film_no, sid):
    """None in a source root. In a derived language's child root (its source.json names `derived_from`), the media the
    source language picked for the scene (langedit.parent_media), which R13 checks the derived timing against."""
    src = rec.root / "source.json"
    derived = _json(src).get("derived_from") if src.is_file() else None
    if not derived:
        return None
    from . import langedit
    try:
        return langedit.parent_media(_record((rec.root / derived["root"]).resolve()), film_no, sid)
    except (ValueError, KeyError, OSError) as e:
        raise Stop(f"R13 cannot be checked: the source language has no usable media for scene {sid} ({e})",
                   f"Finish the source language's film first (its stills picked, its clips imported), then rerun "
                   f"{PROG} plan-shots --root {rec.root} --film {film_no} --scene {sid}") from None


def cmd_plan_shots(args):
    rec = _record(args.root)
    if args.approve and not (args.by and args.reviewer):
        raise Stop("--approve needs --by and --reviewer", "Pass both names: Claude plus an independent reviewer")
    if args.approve and args.by.strip().lower() == args.reviewer.strip().lower():
        raise Stop("approval needs an independent reviewer: --by and --reviewer must be different people",
                   "Have the reviewer approve, not the author")
    if args.allow_wan_over is not None and not args.approve:
        raise Stop("--allow-wan-over is the owner's override of the Wan limit and is recorded in an approval",
                   "Add --approve --by <name> --reviewer <name> --reason <why the owner allows it>")
    if args.allow_wan_over is not None and not (args.reason or "").strip():
        raise Stop("--allow-wan-over needs --reason (why the owner allows more Wan shots)", "Add --reason \"<owner's words>\"")
    films = _plan(rec)["plan"]["films"]
    if not 1 <= args.film <= len(films):
        raise Stop(f"film {args.film} is not in the plan ({len(films)} films)", f"{PROG} status --root {rec.root}")
    scene = next((sc for sc in films[args.film - 1]["scenes"] if sc["scene_id"] == args.scene), None)
    if scene is None:
        raise Stop(f"scene {args.scene} is not in film {args.film}", f"{PROG} status --root {rec.root}")
    film_dir = rec.root / "film" / _film_target(args.film)
    paths = shotplan.paths(film_dir, args.scene)
    if not paths["input"].is_file():
        raise Stop(f"no planner input at {paths['input']}",
                   f"Write it (Claude and the reviewer; format: {PROG} --help, plan-shots) and rerun")
    bible = Path(args.bible) if args.bible else rec.root / "specs" / "world-bible.json"
    if not bible.is_file():
        raise Stop(f"{bible} does not exist", "Pass --bible <world-bible.json>")
    cfg = _title_config(rec.root)
    rates = _plan_rates(args, cfg)
    try:
        limit, limit_from = shotplan.wan_limit(cfg, rates)
    except ValueError as e:
        raise Stop(str(e), "Set a whole number of Wan shots per scene, 0 or more, no higher than rates.json's; only "
                   "the owner allows more (--allow-wan-over)") from None
    inp = _json(paths["input"])
    timing_sha = None
    stale = _stale_timing(inp.get("timing"), _timing_path(film_dir, args.scene), inp.get("breath_min"))
    if stale:   # lesson 5 (14 Dec): seven scenes linted clean on an embedded timing older than the timing file
        raise Stop(f"the planner input's embedded \"timing\" does not match {_timing_path(film_dir, args.scene).name}: "
                   f"{stale}", f"Remove \"timing\" from {paths['input']} (the timing file is then read), or "
                   "replace it with the timing file's rows, and rerun plan-shots. Rows that split a timing-file row on a "
                   "measured pause are accepted only with the scene's \"breath_min\" grant (scripts/grant_breath.py)")
    if not inp.get("timing"):   # I6: the measured clause timing of scene-timing, its length_s included
        tf = _timing_path(film_dir, args.scene)
        if not tf.is_file():
            raise Stop(f"the planner input has no \"timing\" and there is no {tf.name}",
                       f"{PROG} scene-timing --root {rec.root} --film {args.film} --scene {args.scene}")
        measured = _json(tf)
        inp = {**inp, "timing": measured["timing"], **({} if "length_s" in inp else {"length_s": measured["length_s"]})}
        timing_sha = shotplan.input_sha256(tf)
    sp = shotplan.plan({**inp, "scene_id": args.scene, "text": scene["text"]}, inp.get("timing") or [], _json(bible))
    shared = _shared_media(rec, args.film, args.scene)   # R13: a derived language's pictures are the source's
    pipeline = rec.data.get("pipeline")
    learned = (learnrules.load(rec.root) or {}).get("lint") or []
    linted = shotlint.lint(sp, pipeline=pipeline, learned=learned)
    if pipeline == motionplan.PIPELINE:   # spec 3.6: at most 1 hosted motion shot in 10 across the whole film
        linted += [(c, m) for c, m in motionplan.check(_plan_shot_rows(film_dir, sp), orchestra.load_routing())
                   if c == "M1"]
    refused = [(c, m) for c, m in linted if pipeline == motionplan.PIPELINE and not c.endswith("?")]
    unheard = shotplan.unheard_splits({**inp, "scene_id": args.scene, "text": scene["text"]}, inp.get("timing") or [])
    if args.approve:
        if refused:   # spec 3.5: a learned rule past two hits, and the V/M hard codes, make the paper edit reframe
            raise Stop("not approved: the reference-v1 shot rules fail: "
                       + "; ".join(f"{c} {m}" for c, m in refused),
                       f"Reframe those shots in {paths['input']} and rerun plan-shots")
        try:
            sp = shotplan.approve(sp, args.by, args.reviewer, input_sha256=shotplan.input_sha256(paths["input"]),
                                  timing_sha256=timing_sha, wan_limit=limit, allow_wan_over=args.allow_wan_over,
                                  reason=args.reason, shared=shared, unheard_splits=unheard)
        except ValueError as e:
            raise Stop(f"not approved: {e}", f"Fix {paths['input']} and rerun plan-shots without --approve")
    shotplan.write(film_dir, sp)
    over = (sp.get("approved") or {}).get("wan_over")
    found = shotplan.check(sp, wan_limit=over["allowed"] if over else limit, shared=shared)
    for code, msg in found:
        print(f"{code}: {msg}")
    _print_forced_stretches(sp, inp.get("timing") or [], limit)
    ep_plan = episodes.read_plan(film_dir)
    if ep_plan and args.scene in ep_plan.get("scenes", {}):   # E1/E3: measured for the planner, never a refusal
        mark = ep_plan["scenes"][args.scene]
        ep = next((e for e in ep_plan["episodes"] if e["n"] == mark["episode"]), None)
        for line in shotplan.episode_advice(sp, inp.get("timing") or [], bool(ep and ep["scenes"][0] == args.scene),
                                            bool(mark.get("episode_end"))):
            print(f"{line}.")
    for line in _pace_notes(rec, sp):   # soft, like R7?: never a refusal, never part of `found`
        print(line)
    for code, msg in linted:   # L? advice; on reference-v1 the V/M/learned hard codes also refuse approval
        print(f"{code}: {msg}")
    for u in unheard:   # lesson 10: a cut between words with less than breath_min of silence is listened to
        print(f"unheard split: shot {u['shot']} starts at {u['at_s']:.2f} s between {u['before']!r} and {u['after']!r} "
              f"({u['pause_s']:.2f} s of silence); listen, then {PROG} heard --root {rec.root} --film {args.film} "
              f"--scene {args.scene} --shot {u['shot']} --by <name>")
    hard = [c for c, _ in found if not c.endswith("?")] + [c for c, _ in refused]
    try:
        usd = (f"estimated Modal cost per scene: US${_scene_usd(sp, rates):.2f} "
               "(estimate, each job priced alone; batching lowers it)") if rates else None
        usd = usd or "cost not estimated (no rates.json: pass --rates or name it in orchestrate.json)"
    except ValueError as e:
        usd = f"cost not estimated ({e})"
    print(f"Wrote {paths['plan']} and {paths['av']}: {len(sp['shots'])} shots, {sp['seconds']:.1f} s, "
          f"{len(shotplan.wan_shots(sp))} Wan shot(s) (limit {limit}, {limit_from}), "
          f"{sp['compute']['wan_clips']} Wan clip(s), about {sp['compute']['cu']} CU (planning estimate), {usd}"
          + (f"; approved by {sp['approved']['by']} with {sp['approved']['reviewer']}"
             + (f" (Wan limit overridden: {over['reason']})" if over else "") + "." if args.approve else
             ("; hard rules fail, fix the input." if hard else "; rules R1-R3 and R12 pass, ready for approval.")))
    return 1 if hard else 0


def _stale_timing(embedded, timing_file: Path, breath_min=None):
    """Lesson 5: why an input's embedded clause timing differs from the scene's timing file, else None. Compared row by
    row: the words of each clause, and start and end within TIMING_MATCH_S. No embedded timing or no file: None.

    One difference is allowed, and only when the input records a `breath_min` grant: the grant's own recipe
    (scripts/grant_breath.py) splits a timing-file row on a measured pause, so several embedded rows may stand for one
    file row. Their words joined must be the file row's words, the first must start and the last end where the file row
    does, they must follow each other in time, and each split must leave a gap no shorter than the grant's seconds.
    Anything else still stops."""
    if not embedded or not timing_file.is_file():
        return None
    current = _json(timing_file).get("timing") or []
    try:
        grant = float(breath_min["seconds"]) if isinstance(breath_min, dict) else None
    except (KeyError, TypeError, ValueError):
        grant = None
    if grant is None or len(embedded) <= len(current):
        if len(embedded) != len(current):
            return f"{len(embedded)} clauses embedded, {len(current)} in the file"
        groups = [[a] for a in embedded]
    else:
        groups, j = [], 0
        for i, b in enumerate(current, 1):
            want, got, k = str(b.get("text") or "").split(), [], j
            while k < len(embedded) and len(got) < len(want):
                got += str(embedded[k].get("text") or "").split()
                k += 1
            if k == j or got != want:
                return (f"clause {i} of the file reads {b.get('text')!r}; the embedded rows from row {j + 1} do not "
                        "join to those words")
            groups.append(embedded[j:k])
            j = k
        if j != len(embedded):
            return f"{len(embedded) - j} embedded rows are left over after the file's {len(current)} clauses"
    for i, (rows, b) in enumerate(zip(groups, current), 1):
        if " ".join(str(a.get("text") or "") for a in rows).split() != str(b.get("text") or "").split():
            return f"clause {i} reads {rows[0].get('text')!r} embedded, {b.get('text')!r} in the file"
        for k, a in (("start", rows[0]), ("end", rows[-1])):
            if abs(float(a.get(k) or 0) - float(b.get(k) or 0)) > TIMING_MATCH_S:
                return f"clause {i} {k} is {float(a.get(k) or 0):.3f} s embedded, {float(b.get(k) or 0):.3f} s in the file"
        for a, c in zip(rows, rows[1:]):
            gap = float(c.get("start") or 0) - float(a.get("end") or 0)
            if float(a.get("end") or 0) < float(a.get("start") or 0) or float(c.get("end") or 0) < float(c.get("start") or 0):
                return f"clause {i} is split into rows that end before they start"
            if gap < grant - 1e-9:
                return (f"clause {i} is split at {float(a.get('end') or 0):.3f} s on a gap of {gap:.3f} s, shorter than "
                        f"the breath_min grant of {grant:g} s")
    return None


TIMING_MATCH_S = 0.001


def _plan_shot_rows(film_dir: Path, sp) -> list:
    """Every shot of the film: the other scenes' plans on disk plus this scene's plan `sp` (spec 3.6's cap is per film)."""
    shots = list(sp.get("shots") or [])
    for p in sorted((film_dir / "shots").glob("*.json")):
        if p.name.endswith((".input.json", ".timing.json", ".heard.json")) or p.stem == sp.get("scene_id"):
            continue
        try:
            other = _json(p)
        except (OSError, ValueError):
            continue
        if isinstance(other, dict) and other.get("scene_id") and other.get("scene_id") != sp.get("scene_id"):
            shots += list(other.get("shots") or [])
    return shots


TIMING_SCHEMA = "earnalism.audiovisual-scene-timing.v1"
TIMING_MIN_PAUSE_S = 0.30   # after retime every punctuation pause is >= 0.34 s (0.40 - 15 %); a breath kept short is not


def _timing_path(film_dir, sid) -> Path:
    return shotplan.paths(film_dir, sid)["dir"] / f"{sid}.timing.json"


def _scene_clauses(film_dir, sid) -> list:
    """The scene's measured clause timing [{start, end, text}]: the planner input's own "timing", else the
    `scene-timing` file <scene>.timing.json beside it."""
    p = shotplan.paths(film_dir, sid)["input"]
    inp = _json(p) if p.is_file() else {}
    if inp.get("timing"):
        return inp["timing"]
    tf = _timing_path(film_dir, sid)
    return _json(tf)["timing"] if tf.is_file() else []


TIMING_TOLERANCE = (f"each clause boundary's pause within {retime.POS_TOL_CHARS} characters at the local speaking rate of "
                    f"its local estimate, {retime.POS_TOL_MIN_S:g}-{retime.POS_TOL_MAX_S:g} s (a pause already as "
                    f"long as its punctuation pause adds {retime.POS_TOL_LONG_FRAC:g} x its length, up to "
                    f"{retime.POS_TOL_LONG_MAX_S:g} s); see each boundary's tol_s")


def _passage_clauses(wav: Path, plain: str, offset: float, pid: str, threshold_db: float, min_pause: float,
                     merge_unpaused: bool = False) -> tuple:
    """(clauses, breaths, boundaries with their tolerance) of one retimed passage: its clauses (retime.clauses) with each boundary at the measured
    pause its punctuation matches by position (retime.match_pauses), and the pauses no mark explains (breaths inside
    a clause, kept as they are). A boundary with no pause near its words, or whose pause lies far from them, is a
    mislabelled clause: it stops, nothing is guessed. With merge_unpaused a COMMA-kind boundary (comma, semicolon,
    dash) the narrator did not pause at joins its two clauses into one timed clause (the narrator ran them together:
    no cut can fall there, and none is invented); a sentence end, turn or heading without its pause still stops."""
    original = plain
    plain, swapped = scenevoice._sentence_marked(original)   # English sentence ends ("."): retime's marks have none
    cl = retime.clauses(plain)
    x = retime.read(wav)
    a, b = passages._bounds(x)
    t0, t1 = a / retime.SR, b / retime.SR
    pauses = sorted((ps, pe) for ps, pe in retime.detect_pauses(wav, threshold_db, min_pause) if t0 < ps and pe < t1)
    rows = retime.match_pauses(plain, pauses, (t0, t1))

    def short(text):
        w = text.split()
        return text if len(w) <= 6 else " ".join(w[:3]) + " … " + " ".join(w[-2:])
    bad = []
    for r in rows:
        where = f"clause {r['clause'] + 1} «{short(cl[r['clause']][0])}» ({r['kind']})"
        if r["pause"] is None and merge_unpaused and (r["kind"] == "comma" or (r["kind"] == "sentence" and any(swapped))):
            continue   # run together by the narrator: one timed clause, no cut here (an English "." sentence end too)
        if r["pause"] is None:
            near = min(pauses, key=lambda p_: abs(p_[0] - r["expected_s"]), default=None)
            bad.append(f"{where} ends at no measured pause of at least {min_pause:g} s within {r['tol_s']:.2f} s of where "
                       f"its words put the end ({offset + r['expected_s']:.2f} s)"
                       + (f"; the nearest pause, at {offset + near[0]:.2f} s, is too far to be it and is not used" if near else ""))
        # a matched pause is always inside its window: match_pauses drops every pair outside it (tested), so no
        # second distance check is made here
    if bad:
        raise Stop(f"passage {pid}: the measured pauses do not match its punctuation by position: " + "; ".join(bad)
                   + f" ({len(pauses)} pause(s) of at least {min_pause:g} s for {len(rows)} clause boundar"
                   f"{'y' if len(rows) == 1 else 'ies'}); the clause times would be guessed, so none are written",
                   "Listen to the passage: tune --min-pause / --threshold-db until every clause boundary has its pause, "
                   "or time this scene's clauses by ear into the planner input's \"timing\"")
    used = {r["pause"] for r in rows if r["pause"] is not None}
    out, start, text = [], t0, []
    for i, (c, _) in enumerate(cl):
        text.append(c)
        if i < len(rows) and rows[i]["pause"] is not None:
            ps, pe = pauses[rows[i]["pause"]]
            out.append({"start": round(offset + start, 3), "end": round(offset + ps, 3), "text": " ".join(text)})
            start, text = pe, []
    out.append({"start": round(offset + start, 3), "end": round(offset + t1, 3), "text": " ".join(text)})
    breaths = [{"start": round(offset + ps, 3), "end": round(offset + pe, 3)}
               for j, (ps, pe) in enumerate(pauses) if j not in used]
    bounds_ = [{"passage": pid, "clause": r["clause"] + 1, "kind": r["kind"],
                "expected_s": round(offset + r["expected_s"], 3), "error_s": r["error_s"], "tol_s": r["tol_s"],
                "local_s_per_char": r["local_s_per_char"], **({"unpaused": True} if r["pause"] is None else {})}
               for r in rows]
    scenevoice._unmark(out, swapped)   # the rows spell the original text again
    return out, breaths, bounds_


def cmd_scene_timing(args):
    """I6 (F4, F5): the measured clause timing of a scene's voice for plan-shots, with its R9 lead-in and R4 tail.
    A passage-joined scene (Eleven v4) is timed passage by passage from its retimed takes and the join's offsets;
    a scene wav placed by hand is timed as one passage of the scene text. Writes film/film-NN/shots/<scene>.timing.json
    ({"timing": [{start, end, text}], "length_s", "lead_in_s", "tail_s", ...}); plan-shots reads it when the
    planner input has no "timing" of its own."""
    rec = _record(args.root)
    plan = _plan(rec)
    films = plan["plan"]["films"]
    if not 1 <= args.film <= len(films):
        raise Stop(f"film {args.film} is not in the plan ({len(films)} films)", f"{PROG} status --root {rec.root}")
    t = _film_target(args.film)
    sc = next((x for x in films[args.film - 1]["scenes"] if x["scene_id"] == args.scene), None)
    if sc is None:
        raise Stop(f"scene {args.scene} is not in film {args.film}", f"{PROG} status --root {rec.root}")
    film_dir = rec.root / "film" / t
    voice = film_dir / "voice" / f"{args.scene}.wav"
    if not voice.is_file():
        raise Stop(f"scene {args.scene} has no voice {voice}", next_action(rec.root))
    sv = _scene_voice_manifest_path(film_dir, args.scene)
    if sv.is_file():   # built by scene-voice from the owner-approved narration
        return _scene_timing_from_scene_voice(rec, plan, sc, t, args.film, voice, sv)
    manifest_path = film_dir / "voice" / f"{args.scene}.passages.json"
    rows, breaths, bounds_ = [], [], []
    if manifest_path.is_file():
        man = _json(manifest_path)
        if man.get("wav_sha256") != sha256_file(voice):
            raise Stop(f"{voice} is not the wav its passage manifest records", "Re-import the scene's passages")
        offsets = (man.get("join") or {}).get("offsets")
        if not offsets or len(offsets) != len(man["passages"]):
            raise Stop(f"the passage manifest of {args.scene} predates the join offsets", "Rerun the same import-take "
                       "call for the scene (no new takes or credits) to rejoin it with its lead-in, tail and offsets")
        plains = [p_.get("plain") for p_ in man["passages"]]
        if not all(plains):
            text, _ = _scene_text(sc, plan["language"])
            plains = passages.check_passage_scripts(text, [(rec.root / p_["script"]).read_text(encoding="utf-8")
                                                           for p_ in man["passages"]])
        for p_, plain, off in zip(man["passages"], plains, offsets):
            got, br, bd = _passage_clauses(rec.root / p_["retimed"], plain, off, p_["id"], args.threshold_db, args.min_pause,
                                           args.merge_unpaused)
            rows, breaths, bounds_ = rows + got, breaths + br, bounds_ + bd
    else:
        text, _ = _scene_text(sc, plan["language"])
        rows, breaths, bounds_ = _passage_clauses(voice, text, 0.0, args.scene, args.threshold_db, args.min_pause,
                                                  args.merge_unpaused)
    length = len(retime.read(voice)) / retime.SR
    lead, tail = rows[0]["start"], length - rows[-1]["end"]
    lo, hi = passages.LEAD_IN_RANGE
    out = _write_json(_timing_path(film_dir, args.scene), {
        "schema": TIMING_SCHEMA, "scene": args.scene, "timing": rows, "breaths": breaths, "boundaries": bounds_,
        "position_tolerance": TIMING_TOLERANCE, "length_s": round(length, 3),
        "speech_start": rows[0]["start"], "speech_end": rows[-1]["end"], "lead_in_s": round(lead, 3),
        "tail_s": round(tail, 3), "r9_lead_in_ok": lo <= lead <= hi, "voice_sha256": sha256_file(voice),
        "method": "eav.cli scene-timing: retime.clauses matched by position (retime.match_pauses) to "
                  "retime.detect_pauses per retimed passage; unmatched pauses are breaths inside a clause",
        "threshold_db": args.threshold_db, "min_pause_s": args.min_pause,
        "merge_unpaused": bool(args.merge_unpaused), "merged_boundaries": sum(1 for b_ in bounds_ if b_.get("unpaused"))})
    rec.add_artifact("scene_timing", out, {"target": t, "scene": args.scene})
    print(f"Timed {len(rows)} clause(s) of {args.scene}: speech {rows[0]['start']:.2f}-{rows[-1]['end']:.2f} s of "
          f"{length:.2f} s (lead-in {lead:.2f} s, tail {tail:.2f} s); wrote {out}."
          + (f" {sum(1 for b_ in bounds_ if b_.get('unpaused'))} unpaused comma(s) merged into their clauses."
             if any(b_.get("unpaused") for b_ in bounds_) else "")
          + (f" {len(breaths)} unpunctuated breath(s) kept inside their clauses: "
             + ", ".join(f"{b_['start']:.2f}-{b_['end']:.2f} s" for b_ in breaths) if breaths else ""))
    if not lo <= lead <= hi:
        print(f"WARNING R9: the first word lands {lead:.2f} s in, not {lo:g}-{hi:g} s: rejoin the scene (import-take "
              "pads the lead-in) before the paper edit")
    print(f"Next: write the planner input {shotplan.paths(film_dir, args.scene)['input']} without \"timing\" (this file "
          f"is read, length_s included), then {PROG} plan-shots --root {rec.root} --film {args.film} --scene {args.scene}")
    return 0


SCENE_VOICE_SCHEMA = "earnalism.audiovisual-scene-voice.v1"
SCENE_VOICE_PAUSE_DB = -38.0   # measured pauses inside a unit: -38 dBFS, at least shotplan.BREATH_MIN_S


def _scene_voice_manifest_path(film_dir, sid) -> Path:
    return film_dir / "voice" / f"{sid}.scene-voice.json"


def _boundary_in_unit(scs, per_scene, timing, track_wav):
    """Refusal 6 of scene-voice: the first scene whose units do not spell its text. When the film's units spell the
    film's text and a scene boundary falls inside a unit, the in-unit rule (scenevoice.split_unit_at) decides, and the
    scene is refused when it fails; otherwise the scene's units spell other words. Always raises Stop."""
    at = {t["unit_key"]: t for t in timing}
    allu = [u for us in per_scene for u in us]
    lens = [len(shotplan._words(sc["text"])) for sc in scs]
    if shotplan._words("".join(u["text"] for u in allu)) == "".join(shotplan._words(sc["text"]) for sc in scs):
        ends, acc = [], 0
        for n in lens[:-1]:
            acc += n
            ends.append(acc)
        cum, pauses = 0, None
        for u in allu:
            w = len(shotplan._words(u["text"]))
            for i, e in enumerate(ends):
                if cum < e < cum + w:
                    sid, key, want, pos = scs[i]["scene_id"], u["unit_key"], e - cum, 0
                    for pos, ch in enumerate(u["text"], 1):   # the character after the want-th spoken one
                        want -= 0 if ch.isspace() else 1
                        if want == 0:
                            break
                    pauses = retime.detect_pauses(track_wav, SCENE_VOICE_PAUSE_DB, shotplan.BREATH_MIN_S) \
                        if pauses is None else pauses
                    try:
                        t = scenevoice.split_unit_at(u["text"], pos, pauses, (at[key]["start"], at[key]["end"]))
                    except ValueError:
                        raise Stop(f"scene {sid}: boundary inside unit {key} has no measured pause of at least "
                                   f"{shotplan.BREATH_MIN_S:g} s within tolerance of its text position",
                                   "The text is never re-cut or re-spoken: re-plan the scenes so the boundary falls "
                                   "between units, or report as a bug") from None
                    raise Stop(f"scene {sid}: boundary inside unit {key} lies at the measured pause at {t:.2f} s, but "
                               "scene voices are cut only at unit edges (voice_units builds units per scene)",
                               "Report as a bug")
            cum += w
    for sc, units in zip(scs, per_scene):
        try:
            scenevoice.scene_units(sc, units)
        except ValueError as e:
            raise Stop(str(e), "The text is never re-cut or re-spoken: report as a bug") from None
    raise Stop("the film's voice units do not spell its scenes", "Report as a bug")


def _text_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _scene_voice_json(doc) -> str:
    """The exact text scene-voice and scene-timing write, so a re-derivation is byte for byte the same."""
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def _scene_timing_from_scene_voice(rec, plan, sc, t, film_no, voice: Path, man_path: Path) -> int:
    """scene-timing of a scene voice built by scene-voice: the timing is re-derived from its manifest (unit edges)
    and the wav (pauses inside units), never from the punctuation of a hand-placed wav; idempotent."""
    sid = sc["scene_id"]
    man = _json(man_path)
    rebuild = f"{PROG} scene-voice {man.get('job_id')} --root {rec.root} --film {film_no} (rebuild the scene voices)"
    if man.get("schema") != SCENE_VOICE_SCHEMA or man.get("wav_sha256") != sha256_file(voice):
        raise Stop(f"{voice} is not the wav its scene-voice manifest {man_path} records", rebuild)
    job = _find(rec, man.get("job_id"))
    if job is None:
        raise Stop(f"the scene-voice manifest {man_path} names unknown job {man.get('job_id')!r}", rebuild)
    style = job.get("style")
    units = voice_units(sc, {"description": ""}, None, plan["language"], *([style] if style is not None else []))
    try:
        units = scenevoice.scene_units(sc, units)
    except ValueError as e:
        raise Stop(str(e), rebuild) from None
    offs = [{k: u[k] for k in ("unit_key", "start", "end")} for u in man.get("units") or []]
    if [u["unit_key"] for u in units] != [o["unit_key"] for o in offs]:
        raise Stop(f"the scene-voice manifest {man_path} names other units than scene {sid} has now", rebuild)
    other = [u["unit_key"] for u, m in zip(units, man["units"]) if m.get("text_sha256") != _text_sha(u["text"])]
    if other:
        raise Stop(f"the scene-voice manifest {man_path} voiced other words for unit(s) {', '.join(other)} than "
                   f"scene {sid} has now; its audio is never timed against new text", rebuild)
    tim = _scene_voice_timing(sc, plan["language"], units, offs, voice)
    path = _timing_path(rec.root / "film" / t, sid)
    text = _scene_voice_json(tim)
    same = path.is_file() and path.read_text(encoding="utf-8") == text
    if not same:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        rec.add_artifact("scene_timing", path, {"target": t, "scene": sid, "job_id": man["job_id"],
                                                "takes_set_sha256": man.get("takes_set_sha256")})
    rows = tim["timing"]
    print(f"Timed {len(rows)} row(s) of {sid} from its scene-voice manifest (unit edges from the film track, "
          f"pauses measured inside units): speech {rows[0]['start']:.2f}-{rows[-1]['end']:.2f} s of "
          f"{tim['length_s']:.2f} s; {path} " + ("unchanged." if same else "written."))
    return 0


def _scene_voice_timing(sc, lang, units, offs, wav: Path) -> dict:
    """The TIMING_SCHEMA document of a scene voice (scene-voice writes it; scene-timing re-derives it from the
    manifest): unit edges from the film track (offs, in scene-wav seconds), each unit timed inside by
    scenevoice.unit_rows at the pauses measured on the scene wav. Stops when a unit's rows do not spell it or the
    scene's beats do not hold."""
    sid = sc["scene_id"]
    pauses = retime.detect_pauses(wav, SCENE_VOICE_PAUSE_DB, shotplan.BREATH_MIN_S)
    rows, breaths = [], []
    for u, o in zip(units, offs):
        try:
            got, br = scenevoice.unit_rows(u["text"], o["start"], o["end"], pauses)
        except ValueError as e:
            raise Stop(f"scene {sid}: unit {u['unit_key']}: {e}", "Report as a bug") from None
        rows += [{"start": round(r["start"], 3), "end": round(r["end"], 3), "text": r["text"],
                  "split": r["split"], "unit_key": u["unit_key"]} for r in got]
        breaths += [{"start": round(p[0], 3), "end": round(p[1], 3), "unit_key": u["unit_key"]} for p in br]
    text, _ = _scene_text(sc, lang)
    try:
        shotplan.beats(text, rows)
    except ValueError as e:
        raise Stop(f"scene {sid}: its timing does not hold ({e})", "Report as a bug") from None
    length = len(retime.read(wav)) / retime.SR
    wav_sha = sha256_file(wav)
    tim = {"schema": TIMING_SCHEMA, "scene": sid, "source": "scene_voice", "timing": rows, "breaths": breaths,
           "boundaries": [{"unit_key": o["unit_key"], "start": round(o["start"], 3),
                           "end": round(o["end"], 3)} for o in offs],
           "position_tolerance": TIMING_TOLERANCE, "length_s": round(length, 3),
           "speech_start": rows[0]["start"], "speech_end": rows[-1]["end"],
           "lead_in_s": round(rows[0]["start"], 3), "tail_s": round(length - rows[-1]["end"], 3),
           "r9_lead_in_ok": passages.LEAD_IN_RANGE[0] <= rows[0]["start"] <= passages.LEAD_IN_RANGE[1],
           "voice_sha256": wav_sha,
           "method": "eav.cli scene-voice: unit edges from the film track; inside a unit, punctuation "
                     "matched by position to measured pauses (retime.match_pauses), every other pause of at "
                     f"least {shotplan.BREATH_MIN_S:g} s a breath split by position (scenevoice.unit_rows)",
           "threshold_db": SCENE_VOICE_PAUSE_DB, "min_pause_s": shotplan.BREATH_MIN_S}
    return tim


def _build_scene_voices(rec, plan, film_no: int, ok: dict, td: Path) -> tuple:
    """Every scene voice of film film_no built into the folder td (nothing under the title is written):
    (built {target path: file in td}, track provenance, scenes, {scene_id: timing document}). `ok` is
    _approved_take_set's result."""
    t = _film_target(film_no)
    job, digest = ok["job"], ok["digest"]
    scs = plan["plan"]["films"][film_no - 1]["scenes"]
    lang, style = plan["language"], job.get("style")
    per_scene = [voice_units(sc, {"description": ""}, None, lang, *([style] if style is not None else []))
                 for sc in scs]
    summary = _job_units(rec, job)[1]
    film_dir = rec.root / "film" / t
    replaced = _replacements(rec, job)
    import numpy as np
    track_wav = td / "track.wav"
    timing, prov = _measured_track(rec, [u for us in per_scene for u in us], job, track_wav)
    track = retime.read(track_wav)
    if track.dtype != np.float32:
        raise Stop(f"the film track reads as {track.dtype}, not float32", "Report as a bug")
    try:   # Parler's expressive room tone; else the job's room_tone (dbfs, a file or a track span) or the default
        room = jobunits.room_tone(summary, rec.root, track, retime.SR)
    except ValueError as e:
        raise Stop(f"scene-voice: the room tone of {job['job_id']} cannot be used: {e}",
                   "Fix the room_tone of its take manifest cast, or drop it for the default")
    try:
        mine = [scenevoice.scene_units(sc, us) for sc, us in zip(scs, per_scene)]
    except ValueError:
        _boundary_in_unit(scs, per_scene, timing, track_wav)
    holders = _holders(rec, job, [u["unit_key"] for us in mine for u in us])
    built = {}   # target path -> temp file
    for sc, units in zip(scs, mine):
        sid = sc["scene_id"]
        keys = [u["unit_key"] for u in units]
        x, offs = scenevoice.slice_scene(track, retime.SR, timing, keys, room, sid)
        wav = td / f"{sid}.wav"
        retime.write(wav, x)
        y = retime.read(wav)
        n_lead = int(round(scenevoice.LEAD * retime.SR))
        a = int(round(timing[[t_["unit_key"] for t_ in timing].index(keys[0])]["start"] * retime.SR))
        span = len(x) - n_lead - int(round(scenevoice.TAIL * retime.SR))
        if len(y) != len(x) or not np.array_equal(y[n_lead:n_lead + span], track[a:a + span]):
            raise Stop(f"scene {sid}: the written voice does not keep the film track's samples", "Report as a bug")
        tim = _scene_voice_timing(sc, lang, units, offs, wav)
        wav_sha = sha256_file(wav)
        man = {"schema": SCENE_VOICE_SCHEMA, "scene": sid, "target": t, "job_id": job["job_id"],
               "takes_set_sha256": digest, "quality_score": ok["score"],
               "units": [{"unit_key": k, "source_job_id": replaced[k]["job_id"] if k in replaced else holders[k],
                          "wav_sha256": prov["wav_sha256"][k], "text_sha256": _text_sha(u["text"]),
                          "start": o["start"], "end": o["end"], "replaced": k in replaced}
                         for k, u, o in zip(keys, units, offs)],
               "lead_in_s": scenevoice.LEAD, "tail_s": scenevoice.TAIL, "rate": retime.SR,
               "room_tone": {k: room[k] for k in ("dbfs", "fade_ms", "smooth_ms")},
               "track_sha256": prov["track_sha256"], "wav_sha256": wav_sha,
               "method": "eav.cli scene-voice: cli._measured_track sliced at unit edges (scenevoice.slice_scene)"}
        for name, doc in ((f"{sid}.scene-voice.json", man), (f"{sid}.timing.json", tim)):
            (td / name).write_text(_scene_voice_json(doc), encoding="utf-8")
        built[film_dir / "voice" / f"{sid}.wav"] = wav
        built[_scene_voice_manifest_path(film_dir, sid)] = td / f"{sid}.scene-voice.json"
        built[_timing_path(film_dir, sid)] = td / f"{sid}.timing.json"
    return built, prov, scs, {sc["scene_id"]: json.loads((td / f"{sc['scene_id']}.timing.json").read_text(
        encoding="utf-8")) for sc in scs}


def cmd_scene_voice(args):
    """eav scene-voice <narration job> --film N (owner decision C, 30 Nov 2026): every scene voice of a film and its
    timing, cut from the owner-approved narration (_approved_take_set; Parler's expressive layer or ElevenLabs takes). The whole film track is rendered once
    with _measured_track (Listen's bundle-audio function), each scene is sliced from its first unit's start to its
    last unit's end, sample for sample, with a 0.85 s room-tone lead-in and a 2 s tail (scenevoice.slice_scene), and
    timed per unit (scenevoice.unit_rows). Every scene is built and checked in a temporary folder before any file
    is written; a rerun on unchanged takes rewrites nothing."""
    rec = _record(args.root)
    plan = _plan(rec)
    films = plan["plan"]["films"]
    if not 1 <= args.film <= len(films):
        raise Stop(f"film {args.film} is not in the plan ({len(films)} films)", f"{PROG} status --root {rec.root}")
    t = _film_target(args.film)
    ok = _approved_take_set(rec, args.job, args.film,
                            [k.strip() for k in (getattr(args, "accept_qc", None) or "").split(",") if k.strip()],
                            getattr(args, "accept_score", None))
    job, digest = ok["job"], ok["digest"]
    film_dir = rec.root / "film" / t
    with tempfile.TemporaryDirectory() as td:
        built, prov, scs, _ = _build_scene_voices(rec, plan, args.film, ok, Path(td))
        changed = [p for p, src in built.items() if not p.is_file() or p.read_bytes() != src.read_bytes()]
        if changed:
            for p, src in built.items():
                p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, p)
    if getattr(args, "rates", None):   # the same line film-estimate prints, from the timing just built
        print(_film_estimate_lines(rec, args.film, _json(args.rates), None, FILM_ESTIMATE_WAN_RES))
    line = (f"{len(scs)} scene voice(s) of {t} from {job['job_id']} (owner-approved narration, takes "
            f"{digest[:12]}, score {ok['score']:.1f})")
    if not changed:
        print(f"Scene voices unchanged: {line}; nothing rewritten.")
        return 0
    meta = {"target": t, "job_id": job["job_id"], "takes_set_sha256": digest}
    for sc in scs:
        sid = sc["scene_id"]
        rec.add_artifact("scene_voice", film_dir / "voice" / f"{sid}.wav", dict(meta, scene=sid))
        rec.add_artifact("scene_timing", _timing_path(film_dir, sid), dict(meta, scene=sid))
    rec.event("scene_voice", "built", {**meta, "score": ok["score"], "scenes": [sc["scene_id"] for sc in scs],
                                       "track_sha256": prov["track_sha256"], "qc_accepted": ok["qc_accepted"]})
    print(f"Built {line}: film/{t}/voice/<scene>.wav, <scene>.scene-voice.json and the scene timing.")
    print(f"Next: {next_action(rec.root)}")
    return 0


FILM_ESTIMATE_WAN_RES = "896x512"   # the planning resolution of an R1-forced Wan shot (spec C)
STILLS_CANDIDATES_KEY = "stills_candidates"


def stills_candidates(root, cfg=None) -> int:
    """Candidates per shot of a scene stills job (Task 8b, owner 30 Nov 2026: "1 candidate per shot"): the title's
    orchestrate.json stills_candidates (a whole number 1 to 3), else 1 for a title whose films take the owner-approved
    narration (_approved_title), else STILLS_CANDIDATES_PER_SHOT (3, every earlier title unchanged).
    ValueError naming the key for any other value."""
    # calibration: references/calibration/provenance.json "cli.stills_candidates"
    cfg = _title_config(root) if cfg is None else cfg
    if STILLS_CANDIDATES_KEY in cfg:
        n = cfg[STILLS_CANDIDATES_KEY]
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= STILLS_CANDIDATES_PER_SHOT:
            raise ValueError(f"orchestrate.json {STILLS_CANDIDATES_KEY} must be a whole number from 1 to "
                             f"{STILLS_CANDIDATES_PER_SHOT}, not {n!r}")
        return n
    if _approved_title(root):
        return 1
    return STILLS_CANDIDATES_PER_SHOT


def _approved_title(root) -> bool:
    """A title whose films take the owner-approved narration: a scene-voice manifest exists, or a film's
    current narration has an approval on record (_approved_voice), before scene-voice has run."""
    root = Path(root)
    if any(root.glob("film/film-*/voice/*.scene-voice.json")):
        return True
    try:
        rec = Record.load(root)
        films = _plan(rec)["plan"]["films"]
    except (OSError, ValueError, KeyError, Stop):
        return False
    return any(_approved_voice(rec, root, _film_target(i)) is not None for i in range(1, len(films) + 1))


_parler_title = _approved_title   # the name before the narration became engine-neutral


def stills_candidates_set(root, cfg=None) -> bool:
    """Whether the candidates per shot come from the title (its key, or the approved-narration default), not the default 3."""
    cfg = _title_config(root) if cfg is None else cfg
    return STILLS_CANDIDATES_KEY in cfg or _approved_title(root)


def _film_estimate(rec, film_no: int, rates: dict, candidates=None, wan_res=FILM_ESTIMATE_WAN_RES, docs=None,
                   cfg=None, worst=False):
    """The estimate of film film_no (filmestimate.estimate: the film-wide batched jobs, 2 takes per Wan shot and the 25 % reserve) over the R1-minimum plan of every scene
    (scenevoice.r1_min over scenevoice.cut_candidates of its timing: the timing files, or `docs` {scene: timing
    document}), plus {film, scenes, infeasible: scenes with no plan meeting R1-R3 and R12}. None when a scene has no
    timing yet. ValueError when rates.json lacks a measured rate. `cfg` is the orchestrate config the build uses
    (orchestrate's --config included; default <root>/orchestrate.json), so the candidates and Wan limit match it.
    `worst` adds the router's worst case of each planned job (filmestimate.estimate(worst=True)); the estimate the owner's
    decision binds is filmestimate.without_worst of it."""
    cfg = _title_config(rec.root) if cfg is None else cfg
    candidates = stills_candidates(rec.root, cfg) if candidates is None else candidates
    limit, _ = shotplan.wan_limit(cfg, rates)
    film_dir = rec.root / "film" / _film_target(film_no)
    plans, infeasible = {}, []
    scs = _plan(rec)["plan"]["films"][film_no - 1]["scenes"]
    for sc in scs:
        sid = sc["scene_id"]
        doc = (docs or {}).get(sid)
        if doc is None:
            tf = _timing_path(film_dir, sid)
            if not tf.is_file():
                return None
            doc = _json(tf)
        length = float(doc.get("length_s") or doc["timing"][-1]["end"])
        got = scenevoice.r1_min(scenevoice.cut_candidates(doc), length, limit)
        if got is None:
            infeasible.append(sid)
        else:
            plans[sid] = got
    est = filmestimate.estimate(plans, rates, candidates, wan_res, film=film_no, slug=rec.data["title_slug"], worst=worst)
    est.update(film=film_no, scenes=len(scs), infeasible=infeasible, wan_limit=limit)
    return est


def _modal_left(rec, rates, ledger) -> tuple:
    """(the title's Modal cap, spent, left) in US$."""
    slug = rec.data["title_slug"]
    cap = budget.modal_caps(rates, slug, budget.known_title_slugs(ledger.path.parent))["title"]
    spent = ledger.modal_title_usd(slug, rec.data["source"].get("edition_id"))
    return cap, spent, cap - spent


FILM_GPU_KINDS = ("stills", "film_clips", "music")   # the jobs a film estimate prices and its hold holds


def _film_modal_usd(rec, ledger, t) -> float:
    """US$ of Modal spend of film t's own stills, film_clips and music jobs so far (settled and pending rows, and an
    older HTTPS-route entry's estimate), as Ledger.modal_title_usd counts them for the title."""
    ids = {j["job_id"] for j in _jobs(rec) if j["target"] == t and j["kind"] in FILM_GPU_KINDS}
    rows = sum(r["usd"] for r in ledger.modal_rows() if r["job_id"] in ids)
    old = sum(ledger._modal_usd(e) for e in ledger._load() if e.get("job_id") in ids and e.get("modal"))
    return float(rows + old)


def _cu_over(est, sp, title_room, month_room) -> list:
    """The CU caps the film passes: the title's by the whole figure's CU, first pass and reserve (the ledger charges a
    Modal job's CU to the title cap too), the month's by the Colab part only (Modal is outside the Colab month cap)."""
    return [w for w, need, room in (("the title's", est["figure_cu"], title_room), ("the month's", sp["colab_cu"], month_room))
            if need > room + 1e-9]


def _film_estimate_text(rec, est, rates, ledger) -> str:
    cap, spent, left = _modal_left(rec, rates, ledger)
    sp = filmestimate.split(est, max(left, 0.0))
    month = _month()
    t_cap = budget.title_cap(ledger.path, rec.data["title_slug"], ledger.caps)
    t_used = _title_spent(ledger, rec)
    m_used = ledger.spent(None, month, colab_only=True)
    over = _cu_over(est, sp, t_cap - t_used, budget.MONTH_CAP - m_used)
    head = (f"{_film_target(est['film'])} estimate (R1-minimum plan, {est['candidates']} candidate(s) per shot, Wan "
            f"{est['wan_res']}, {est['takes']} take(s) per Wan shot): {est['shots']} shots, {est['wan_shots']} Wan "
            f"shot(s) / {est['wan_clips']} clip(s) in all takes; first pass US${est['usd']:.2f} / {est['cu']:.1f} CU + "
            f"{est['reserve']['share'] * 100:.0f} % reserve US${est['reserve']['usd']:.2f} / "
            f"{est['reserve']['cu']:.1f} CU = figure US${est['figure_usd']:.2f} / {est['figure_cu']:.1f} CU, all on "
            f"Modal or all on Colab (film-wide batched jobs, one set-up per job: {est['stills_jobs']} stills job(s), "
            f"{est['clips_jobs']} film_clips job(s)); the figure excludes music; a larger approved plan "
            "may cost more (it prices the R1-minimum plan)")
    if est["infeasible"]:
        head += (f"; no plan meets R1-R3 and R12 (at most {est['wan_limit']} Wan shot(s) per scene) in "
                 + ", ".join(est["infeasible"]) + ": those scenes are not counted and the owner decides")
    route = (f"Modal: US${spent:.2f} spent of the title's US${cap:.2f} cap, US${max(left, 0.0):.2f} left: "
             f"US${sp['modal_usd']:.2f} on Modal ({sp['modal_jobs']} job(s)); the rest on Colab: "
             f"{sp['colab_cu']:.1f} CU ({sp['colab_jobs']} job(s), the reserve included unless Modal has room for all of it) "
             f"against the month's {budget.MONTH_CAP:g} CU "
             f"({m_used:.1f} used, {month}); the whole figure's {est['figure_cu']:.1f} CU (Modal jobs included, as the ledger "
             f"charges them) against the title's {t_cap:g} CU ({t_used:.1f} used)"
             + (f"; over {' and '.join(over)} CU cap: the owner decides" if over else ""))
    return head + ".\n" + route + "."


def _estimate_ledger(rec):
    return _ledger(rec, argparse.Namespace(ledger=None))


def _film_estimate_lines(rec, film_no, rates, candidates, wan_res, docs=None) -> str:
    try:
        est = _film_estimate(rec, film_no, rates, candidates, wan_res, docs)
    except ValueError as e:
        return f"Film estimate: not available ({e})"
    if est is None:
        return f"Film estimate: not available (a scene of {_film_target(film_no)} has no timing yet)"
    try:
        return _film_estimate_text(rec, est, rates, _estimate_ledger(rec))
    except ValueError as e:
        return f"Film estimate: not available ({e})"


def cmd_film_estimate(args):
    """eav film-estimate --film N --rates <rates.json> [--candidates 1|2|3] [--wan-res 896x512|1280x704]: the
    batched figure of the film's R1-minimum plan against the title's remaining Modal cap, the rest in Colab CU
    against the title and month CU caps. Read-only, except --record --by <owner> --quote "<owner's words>", which
    records the owner's decision (film_estimate/owner_decided) on that exact figure."""
    rec = _record(args.root)
    films = _plan(rec)["plan"]["films"]
    if not 1 <= args.film <= len(films):
        raise Stop(f"film {args.film} is not in the plan ({len(films)} films)", f"{PROG} status --root {rec.root}")
    if args.record and not ((args.by or "").strip() and (args.quote or "").strip()):
        raise Stop("--record is the owner's decision on the figure: it needs --by <owner> and --quote \"<words>\"",
                   "Add --by and --quote (the owner's own words); orchestrate never records it")
    if not args.record and (args.by or args.quote):
        raise Stop("--by and --quote go with --record", "Add --record, or drop them")
    rates = _json(args.rates)
    docs = None
    film_dir = rec.root / "film" / _film_target(args.film)
    scs = films[args.film - 1]["scenes"]
    if not all(_timing_path(film_dir, sc["scene_id"]).is_file() for sc in scs):
        pv = _approved_voice(rec, rec.root, _film_target(args.film))
        if pv is None:
            raise Stop(f"a scene of {_film_target(args.film)} has no timing and the film has no owner-approved "
                       "narration to time it from", next_action(rec.root))
        ok = _approved_take_set(rec, pv["job_id"], args.film)
        with tempfile.TemporaryDirectory() as td:   # the scene-voice build in memory: nothing is written
            _, _, _, docs = _build_scene_voices(rec, _plan(rec), args.film, ok, Path(td))
    try:
        est = _film_estimate(rec, args.film, rates, args.candidates, args.wan_res, docs)
    except ValueError as e:
        raise Stop(f"film-estimate: {e}", f"Fix the input it names: the measured rates.json, or "
                   f"{rec.root / 'orchestrate.json'} ({STILLS_CANDIDATES_KEY} 1 to 3, the Wan limit)") from None
    try:
        if any((e["stage"], e["result"]) == ("make", "p6_aware") for e in rec.data["events"]):   # P6 (root ruling F6)
            full = _film_estimate(rec, args.film, rates, args.candidates, args.wan_res, docs, worst=True)
            print(f"{_film_target(args.film)} worst case US${full['worst_usd'] + full['reserve']['usd']:.2f} incl. "
                  f"reserve (the router's worst case for the planned jobs, the most modal-request may reserve for them: "
                  f"the figure the owner decides; the later paid jobs are re-priced on the approved shot plans); "
                  f"the minimum plan's figure US${est['figure_usd']:.2f} / {est['figure_cu']:.1f} CU below is for "
                  "information")
        print(_film_estimate_text(rec, est, rates, _estimate_ledger(rec)))
    except ValueError as e:
        raise Stop(f"film-estimate: {e}", "Fix rates.json (the Modal caps)") from None
    if args.record:
        record_film_estimate_decision(rec, args.film, est, args.by, args.quote)
        print(f"Recorded the owner's decision on the figure US${est['figure_usd']:.2f} / {est['figure_cu']:.1f} CU "
              f"(first pass US${est['usd']:.2f} / {est['cu']:.1f} CU + reserve) for "
              f"{_film_target(args.film)} (by {args.by.strip()}).")
    return 0


def record_film_estimate_decision(rec, film_no: int, est: dict, by: str, quote: str) -> None:
    """The one writer of film_estimate/owner_decided: the owner's decision on this exact figure. Called only by an
    owner-run command with the owner's own --by and --quote (film-estimate --record, make-quote --record)."""
    rec.event("film_estimate", "owner_decided", {
        "film": film_no, "usd": est["usd"], "cu": est["cu"], "figure_usd": est["figure_usd"],
        "figure_cu": est["figure_cu"], "reserve": est["reserve"], "takes": est["takes"],
        "candidates": est["candidates"], "wan_res": est["wan_res"], "estimate_sha256": filmestimate.sha256(est),
        "by": by.strip(), "quote": quote.strip()})


def _film_estimate_decision(rec, film_no: int, est: dict):
    """The latest owner event film_estimate/owner_decided that binds exactly this estimate (the same film, candidates,
    takes, Wan resolution and estimate sha256), or None."""
    sha = filmestimate.sha256(est)
    found = [e for e in rec.data["events"]
             if e["stage"] == "film_estimate" and e["result"] == "owner_decided"
             and e["detail"].get("film") == film_no and e["detail"].get("candidates") == est["candidates"]
             and e["detail"].get("takes") == est.get("takes")
             and e["detail"].get("wan_res") == est.get("wan_res") and e["detail"].get("estimate_sha256") == sha]
    return found[-1] if found else None


def recorded_reserve(decision, est=None):
    """{share, cu, usd} the owner's decision recorded as the reserve of the film's figure, or None (fail closed) when
    the event has none, it is not a finite non-negative number, or it differs from `est`'s own reserve (the sha binds
    the estimate, so a differing event was edited by hand)."""
    r = (decision or {}).get("detail", {}).get("reserve")
    if not isinstance(r, dict):
        return None
    try:
        cu, usd = float(r["cu"]), float(r["usd"])
    except (KeyError, TypeError, ValueError):
        return None
    if not all(math.isfinite(x) and x >= 0 for x in (cu, usd)) or isinstance(r["cu"], bool) or isinstance(r["usd"], bool):
        return None
    if est is not None and (r != est.get("reserve")):
        return None
    return {"share": r.get("share"), "cu": cu, "usd": usd}


def film_estimate_decided(rec, film_no: int, est: dict) -> bool:
    """An owner event film_estimate/owner_decided binds exactly this estimate: the same film, candidates, takes and Wan
    resolution, and the estimate's sha256 (PR #91 review M2: any other plan, cheaper ones included, is a new
    decision)."""
    return _film_estimate_decision(rec, film_no, est) is not None


# ---------------------------------------------------------------- adoption (G1)
ADOPT_DIRS = {"stills": "stills", "film_clips": "film_clips", "music": "music"}


def _relpath(path, root) -> str:
    return Path(os.path.relpath(Path(path).resolve(), Path(root).resolve())).as_posix()


def _adopt_sources(rec, spec, base):
    """A loader of the jobs an adoption may draw on, and every source it can trace hand-copied files to."""
    where_all = spec.get("sources") or {}
    if not isinstance(where_all, dict):
        raise adopt.Refused('"sources" must be {"<job id>": {"root": <title root>} | {"folder": <pilot job folder>}}')
    cache, others = {}, {}

    def load(job_id):
        if job_id in cache:
            return cache[job_id]
        where = where_all.get(job_id)
        if where is None:
            row = next((j for j in _jobs(rec) if j["job_id"] == job_id), None)
            if row is None:
                raise adopt.Refused(f"{job_id} is not a job of this record; say where it is in the spec's \"sources\" "
                                    f'({{"{job_id}": {{"root": "<title root>"}}}} or {{"folder": "<pilot job folder>"}})')
            if row["adopted"]:
                raise adopt.Refused(f"{job_id} is itself an adoption: adopt from the job that made the files")
            src = adopt.record_source(rec.root, row, rec.data["artifacts"], _job_json(row), "this record",
                                     destination_root=rec.root)
        elif isinstance(where, dict) and where.get("root"):
            root = (base / where["root"]).resolve()
            if not (root / "record.json").is_file():
                raise adopt.Refused(f"{job_id}: {root} holds no production record")
            if root not in others:
                others[root] = Record.load(root)
            other = others[root]
            row = next((j for j in _jobs(other) if j["job_id"] == job_id), None)
            if row is None:
                raise adopt.Refused(f"{job_id} is not a job of the record at {root}")
            src = adopt.record_source(other.root, row, other.data["artifacts"], _job_json(row), _relpath(root, rec.root),
                                     destination_root=rec.root)
        elif isinstance(where, dict) and where.get("folder"):
            folder = (base / where["folder"]).resolve()
            src = adopt.folder_source(folder, job_id, _relpath(folder, rec.root),
                                       destination_root=rec.root)
            _refuse_section_s_folder(rec, src, folder)
        else:
            raise adopt.Refused(f'"sources" entry of {job_id} needs "root" or "folder"')
        cache[job_id] = src
        return src

    def everything():
        """Every loadable source, for tracing a hand-copied file: the spec's sources and this record's jobs."""
        out = []
        for jid in list(where_all) + [j["job_id"] for j in _jobs(rec) if j["imported"] and not _ended(j)
                                      and not j["adopted"] and j["kind"] in PICK_KINDS + ("film_clips", "music")]:
            try:
                out.append(load(jid))
            except adopt.Refused:
                pass
        return out
    return load, everything


def _adopt_gate(rec, key, src, name, path, entry, advisories):
    """The pick gate of an adopted candidate, as `pick` applies it; returns the recorded verdict."""
    gated = isinstance(((src.prov.get("model") if src else None) or {}).get("gate"), dict)
    if src is not None and f"{Path(name).stem}.gate.json" in src.files:
        src.file(f"{Path(name).stem}.gate.json")
    gate, level, why = _gate_of(path, gated) if src is not None else (None, None, None)
    if src is None:
        return {"level": None, "why": "hand-copied file with no gate result of its own"}
    record = {"level": level, "why": why,
              "gate": None if gate is None else {k: gate.get(k) for k in ("pass", "needs_review", "anachronisms",
                                                                         "hands_detached", "eyes", "notes")}}
    if level == "fail":
        if not (entry.get("override_fail") or "").strip():
            raise adopt.Refused(f"{key}: {why} (a certain fail: give \"override_fail\": \"<reason>\" in its entry)")
        record["override_fail"] = entry["override_fail"]
    elif level == "unrun":   # lesson 17: an intended check that did not run is never advisory
        if not (entry.get("override") or "").strip():
            raise adopt.Refused(f"{key}: {why} (rerun the gate, or look at it and give \"override\": \"<what you "
                                "saw>\" in its entry)")
        record["override"] = entry["override"]
    elif level == "review":
        if (rec.root / "gate-calibration.json").is_file():
            if not (entry.get("override") or "").strip():
                raise adopt.Refused(f"{key}: {why} (give \"override\": \"<reason>\" in its entry)")
            record["override"] = entry["override"]
        else:
            advisories[key] = why
    return record


def _adopt_stills(rec, spec, base, sid, shots, load, everything, advisories):
    binding, files = {}, []
    for key, entry in sorted((spec.get("stills") or {}).items()):
        n = int(key.rpartition("-")[2]) if key.startswith(sid + "-") and key.rpartition("-")[2].isdigit() else None
        if n not in shots:
            raise adopt.Refused(f"still key {key!r} is not <scene>-<n> of a shot of scene {sid}")
        if shots[n]["motion"] == "hosted":   # its start still binds like any picked still; its clip only by import-hosted
            pass
        elif shots[n]["motion"] == "sketch":
            raise adopt.Refused(f"shot {n} of scene {sid} is a sketch shot: it has no still; its clip is imported only by "
                                f"`{PROG} import-sketch`")
        elif shots[n]["motion"] not in ("glide", "static"):
            raise adopt.Refused(f"shot {n} of scene {sid} is {shots[n]['motion']}: adopt its takes under \"clips\"")
        if not isinstance(entry, dict) or not entry.get("file"):
            raise adopt.Refused(f"{key}: an entry needs \"file\" (and \"job\", or a hand-copied file's \"reason\")")
        if entry.get("job"):
            src = load(entry["job"])
            if src.kind not in PICK_KINDS:
                raise adopt.Refused(f"{key}: {entry['job']} is a {src.kind} job, not a stills job")
            path, sha = src.file(Path(entry["file"]).name)
            lic = src.licence("image")
            gate = _adopt_gate(rec, key, src, path.name, path, entry, advisories)
            how = {"source": {**{k: src.prov.get(k) for k in ("origin", "record", "folder", "job_id", "kind",
                                                               "input_zip_sha256", "verified_against") if src.prov.get(k)},
                              "file": path.name, "sha256": sha}}
        else:
            path = (base / entry["file"]).resolve()
            if not path.is_file():
                raise adopt.Refused(f"{key}: hand-copied file {path} does not exist")
            if not (entry.get("reason") or "").strip():
                raise adopt.Refused(f"{key}: {path.name} is a hand-copied file (no job): it needs the operator's "
                                    "\"reason\", recorded with its sha256 and traced provenance")
            sha = sha256_file(path)
            traced = adopt.trace(sha, everything())
            lic, gate, src = None, None, None
            for t_ in traced:
                s_ = load(t_["job_id"])
                if t_["relation"].startswith("identical to the job's output") and s_.kind == "touchup":
                    # I2: a touch-up (OpenCV, no model) inherits the licence of its source still only when that source
                    # was verified at touch-up time (recorded as the output's model); it has no gate verdict of its own
                    if s_.model_repo() not in adopt.MODEL_LICENCES:
                        raise adopt.Refused(f"{key}: {path.name} is the output of touch-up {s_.job_id}, whose source "
                                            "still's model licence is not on record (an unverified source)")
                    lic, src = s_.licence("image"), s_
                    advisories[key] = (f"licence {lic['licence']} inherited from {s_.job_id}/{t_['file']}, a touch-up of "
                                       "a verified source still; no gate verdict of its own: film --shots needs a "
                                       "reason in picks/gate-overrides.json")
                    break
                if t_["relation"].startswith("identical to the job's output") and s_.kind in PICK_KINDS:
                    lic, src = s_.licence("image"), s_
                    gate = _adopt_gate(rec, key, s_, t_["file"], s_.file(t_["file"])[0], entry, advisories)
                    break
            declared = entry.get("from")
            if declared:
                if not isinstance(declared, dict) or not declared.get("job") or not declared.get("file"):
                    raise adopt.Refused(f"{key}: \"from\" needs {{\"job\", \"file\"}} (the job file it was derived from)")
                d_src = load(declared["job"])
                _, d_sha = d_src.file(Path(declared["file"]).name)
                declared = {"job_id": d_src.job_id, "file": Path(declared["file"]).name, "sha256": d_sha,
                            "relation": "identical" if d_sha == sha else
                            "derived by hand, as the operator declares (not byte-identical; not verified)"}
                if lic is None and d_src.kind in PICK_KINDS:   # only from a source verified just now (d_src.file)
                    lic = d_src.licence("image")
                    if declared["relation"] != "identical":
                        advisories[key] = (f"licence {lic['licence']} inherited from {d_src.job_id}/{declared['file']} "
                                           "(verified) by the operator's declared derivation, which is not verified; "
                                           "no gate verdict: film --shots needs a reason in picks/gate-overrides.json")
            if lic is None:
                lic = {"model": None, "licence": None, "note": "unverified: no job output matches it and none is declared"}
                advisories[key] = ("licence unverified (provenance untraced): a release blocker in film, qc and the "
                                   "clearance draft until the owner clears it; no gate verdict: film --shots needs a "
                                   "reason in picks/gate-overrides.json")
            how = {"hand_copied": {"file": _relpath(path, rec.root), "sha256": sha, "reason": entry["reason"].strip(),
                                   "traced": traced, **({"declared_from": declared} if declared else {})}}
            if gate is None:
                gate = {"level": None, "why": "hand-copied file with no gate result of its own"}
        binding[key] = {**how, "licence": lic, "gate": gate}
        files.append((path, f"{key}--c1{path.suffix.lower()}", sha, key))
    return binding, files


def _adopt_clips(rec, spec, base, sid, sp, shots, load):
    binding, files, items = {}, [], []
    need = shotplan.render_frames(sp["shots"])
    for n_s, entry in sorted((spec.get("clips") or {}).items(), key=lambda kv: int(kv[0])):
        n = int(n_s)
        if n in shots and shots[n]["motion"] == "hosted":
            raise adopt.Refused(f"clips entry {n_s}: shot {n} of scene {sid} is a hosted shot: its clip is imported only "
                                f"by `{PROG} import-hosted` (hashes, terms, credit caps and gates; references/hosted-clips.md)")
        if n in shots and shots[n]["motion"] == "sketch":
            raise adopt.Refused(f"clips entry {n_s}: shot {n} of scene {sid} is a sketch shot: its clip is imported only "
                                f"by `{PROG} import-sketch` (hashes, photo rights, label; references/film-recipe.md)")
        if n not in shots or shots[n]["motion"] != "wan":
            raise adopt.Refused(f"clips entry {n_s}: shot {n} of scene {sid} is not a wan shot of the approved plan")
        takes = entry.get("takes") if isinstance(entry, dict) else None
        if not entry.get("job") or not isinstance(takes, list) or not takes:
            raise adopt.Refused(f"clips entry {n}: needs \"job\" and \"takes\" (the take and its continuations, in order)")
        src = load(entry["job"])
        if src.kind not in ("film_clips", "clip_touchup"):
            raise adopt.Refused(f"shot {n}: {entry['job']} is a {src.kind} job, not a film_clips (Wan) job or a "
                                "clip touch-up of one")
        lic = src.licence("clip")
        chain, prev, frames = [], None, 0
        for k, key in enumerate(takes):
            if not str(key).startswith(sid + "-"):
                raise adopt.Refused(f"shot {n}: take {key!r} is not a key of scene {sid} (<scene>-...)")
            path, sha = src.file(f"{key}.mp4")
            item = src.item(key)
            if src.job.get("items") and item is None:
                raise adopt.Refused(f"shot {n}: {entry['job']} built no item {key!r}")
            item = dict(item or {"key": key})
            if (item.get("continue_from") or None) != prev:
                raise adopt.Refused(f"shot {n}: take {key} continues {item.get('continue_from') or 'nothing'} in "
                                    f"{entry['job']}, not {prev or 'nothing'}: list a take and its continuations in order")
            v = film._probe_video(path)
            if f"{v['width']}x{v['height']}" != shots[n].get("wan_res"):
                raise adopt.Refused(f"shot {n}: take {key} is {v['width']}x{v['height']}, but the approved plan's "
                                    f"wan_res is {shots[n].get('wan_res')}")
            frames += v["frames"] - (1 if k else 0)
            mj = src.motion.get(key)
            if mj is not None:
                if not Path(mj[0]).is_file() or sha256_file(mj[0]) != mj[1]:
                    mj = None   # an edited or missing verdict never passes: gated again on adoption
            chain.append({"key": key, "file": f"{key}.mp4", "sha256": sha, "frames": v["frames"],
                          "motion_gate": "recorded at import" if mj else "gated on adoption"})
            items.append({**{k_: v_ for k_, v_ in item.items() if k_ not in ("prompt", "negative_prompt")},
                          "key": key, "shot": n, "continue_from": prev, "width": v["width"], "height": v["height"],
                          "source_job": src.job_id})
            files.append((path, f"clips/{key}.mp4", sha, key, mj))
            prev = key
        if not shotplan.chain_covers(len(takes), need[n]) or frames < need[n] + shotplan.CHAIN_MARGIN:
            raise adopt.Refused(f"shot {n} renders {need[n]} frames plus a {shotplan.CHAIN_MARGIN}-frame margin, but "
                                f"the take {' -> '.join(takes)} plays {frames}: adopt its continuation too, or re-plan")
        art = entry.get("art")
        if art:
            a_path = (base / art.get("file", "")).resolve()
            if not a_path.is_file() or not (art.get("reason") or "").strip():
                raise adopt.Refused(f"shot {n}: \"art\" needs an existing \"file\" and the operator's \"reason\" "
                                    "(a hand-copied file)")
            a_sha = sha256_file(a_path)
            start = (src.item(takes[0]) or {}).get("image")
            want = src.images.get(start) if start else None
            if a_sha != want:
                raise adopt.Refused(f"shot {n}: art {a_path.name} (sha256 {a_sha[:12]}...) is not the start image "
                                    f"{start or '(none recorded)'} the take {takes[0]} was made from")
            art = {"file": _relpath(a_path, rec.root), "sha256": a_sha, "reason": art["reason"].strip(),
                   "relation": f"identical to the start image {start} of {src.job_id} item {takes[0]}"}
        binding[str(n)] = {"source": {k: src.prov.get(k) for k in ("origin", "record", "folder", "job_id", "kind",
                                                                   "input_zip_sha256", "verified_against") if src.prov.get(k)},
                           "takes": chain, "frames": frames, "needs_frames": need[n] + shotplan.CHAIN_MARGIN,
                           "licence": lic, **({"art": art} if art else {})}
    return binding, files, items


def _adopt_depth(rec, spec, sid, t, shots, still_binding, load):
    binding, files, depth_stills = {}, [], {}
    picks = None
    for key, entry in sorted((spec.get("depth") or {}).items()):
        n = int(key.rpartition("-")[2]) if key.startswith(sid + "-") and key.rpartition("-")[2].isdigit() else None
        if n not in shots or shots[n]["motion"] != "glide" or (shots[n].get("camera") or {}).get("flat"):
            raise adopt.Refused(f"depth {key!r}: not a layered (non-flat) glide shot of scene {sid}")
        if not isinstance(entry, dict) or not entry.get("job") or not entry.get("file"):
            raise adopt.Refused(f"depth {key}: needs \"job\" and \"file\" (<stem>.depth.png of a film_clips job)")
        src = load(entry["job"])
        name = Path(entry["file"]).name
        if src.kind != "film_clips" or not name.endswith(".depth.png"):
            raise adopt.Refused(f"depth {key}: {entry['job']}/{name} is not a film_clips job's depth map")
        path, sha = src.file(name)
        lic = src.licence("depth")
        if key in still_binding:
            still_sha = (still_binding[key].get("source") or still_binding[key].get("hand_copied"))["sha256"]
        else:
            picks = _scene_picks(rec, t, sid) if picks is None else picks
            if key not in picks:
                raise adopt.Refused(f"depth {key}: shot {n} has no picked still: a depth map is adopted only for the "
                                    "exact still it was made from")
            still_sha = picks[key]["sha256"]
        made_from = src.depth_image_sha(name)
        if made_from != still_sha:
            raise adopt.Refused(f"depth {key}: {src.job_id}/{name} was made from an image with sha256 "
                                f"{(made_from or 'unknown')[:12]}..., but the picked still of {key} is {still_sha[:12]}...: "
                                "no depth map matches it (a depth-only film_clips job makes one)")
        depth_stills[f"{key}.png"] = still_sha
        binding[key] = {"source": {k: src.prov.get(k) for k in ("origin", "record", "folder", "job_id",
                                                                 "verified_against") if src.prov.get(k)},
                        "file": name, "sha256": sha, "still_sha256": still_sha, "licence": lic,
                        **({"depth_model_evidence": src.prov["depth_model_evidence"]}
                           if src.prov.get("depth_model_evidence") else {})}
        files.append((path, f"depth/{key}.depth.png", sha, key, None))
    return binding, files, depth_stills


def _adopt_music(spec, load):
    entry = spec.get("music")
    if not entry:
        return {}, [], []
    if not isinstance(entry, dict) or not entry.get("job"):
        raise adopt.Refused('"music" needs "job" (and optional "keys", "roles": {"<key>": drone|solo|phrase})')
    src = load(entry["job"])
    if src.kind != "music":
        raise adopt.Refused(f"music: {entry['job']} is a {src.kind} job, not a music job")
    lic = src.licence("music")
    names = {Path(n).stem: n for n in adopt.stems(src)}
    keys = entry.get("keys") or sorted(names)
    roles = entry.get("roles") or {}
    bad = [k for k in keys if k not in names] + [k for k in roles if k not in keys]
    if bad:
        raise adopt.Refused(f"music: {', '.join(bad)} is not a stem of {src.job_id} being adopted")
    wrong = [f"{k}={r}" for k, r in roles.items() if r not in cue.ROLES]
    if wrong:
        raise adopt.Refused(f"music: roles must be one of {', '.join(cue.ROLES)} ({', '.join(wrong)})")
    files, items, stems = [], [], {}
    for k in keys:
        path, sha = src.file(names[k])
        files.append((path, names[k], sha, k, None))
        item = dict(src.item(k) or {"key": k})
        if roles.get(k):
            item["role"] = roles[k]
        items.append(item)
        stems[k] = {"file": names[k], "sha256": sha, **({"role": roles[k]} if roles.get(k) else {})}
    binding = {"source": {k: src.prov.get(k) for k in ("origin", "record", "folder", "job_id", "input_zip_sha256",
                                                       "verified_against") if src.prov.get(k)},
               "stems": stems, "licence": lic}
    if lic["model"] == compose.COMPOSER:   # the owned-composition records travel with the stems: cue re-verifies them
        path, sha = src.file(adopt.LICENCES)
        files.append((path, adopt.LICENCES, sha, "licences", None))
        binding["licences_sha256"] = sha
    return binding, files, items


def _adopt_write(rec, t, sid, jid, kind, doc, files, gate_overrides, picks=None, copy=False, motion_gate=True):
    """Place one adopted job's files (hard links, else copies, each re-verified; always copies with `copy`, as a hosted
    clip is placed), its adoption.json and its record rows, all or nothing. Clips without a recorded motion verdict are gated now; a clear fail stops.
    `motion_gate` False (a sketch clip, an illustration) places clips without a motion verdict."""
    dest = rec.root / ADOPT_DIRS[kind] / jid
    jobs_dir = rec.root / "jobs" / jid
    if dest.exists() or jobs_dir.exists():
        raise adopt.Refused(f"{dest} or {jobs_dir} already exists")
    stage = Path(tempfile.mkdtemp(dir=rec.root, prefix=".adopt-"))
    try:
        gates = []
        for src, rel, sha, key, mj in files:
            out = stage / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            try:
                if copy:
                    raise OSError("copy requested")
                os.link(src, out)
            except OSError:
                shutil.copy2(src, out)
            if sha256_file(out) != sha:
                raise adopt.Refused(f"the copy of {src} differs from it")
            if kind == "stills" and Path(src).with_name(Path(src).stem + ".gate.json").is_file():
                shutil.copy2(Path(src).with_name(Path(src).stem + ".gate.json"), out.with_name(out.stem + ".gate.json"))
            if rel.startswith("clips/") and motion_gate:
                if mj:
                    shutil.copy2(mj[0], out.with_name(f"{key}.motion.json"))
                    contact = Path(mj[0]).with_name(f"{key}.contact.png")
                    if contact.is_file():
                        shutil.copy2(contact, out.with_name(contact.name))
                    gate = json.loads(Path(mj[0]).read_text(encoding="utf-8"))
                else:
                    gate = motiongate.gate_clip(out)
                if gate.get("pass") is False and key not in gate_overrides:
                    raise adopt.Refused(f"take {key} failed the motion gate ({'; '.join(map(str, gate.get('notes') or []))}); "
                                        f"record why it stands in picks/gate-overrides.json ({{\"{key}\": \"<reason>\"}}) "
                                        "or adopt another take")
                gates.append((key, gate))
        dest.parent.mkdir(parents=True, exist_ok=True)
        stage.rename(dest)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    snapshot = (list(rec.data["artifacts"]), list(rec.data["events"]))
    try:
        doc = {**doc, "files": {rel: sha for _, rel, sha, _, _ in files},
               "motion_gates": {k: {x: g.get(x) for x in ("pass", "needs_review", "notes")} for k, g in gates}}
        path = _write_json(jobs_dir / "adoption.json", doc)
        meta = {"job_id": jid, "job_kind": kind, "adopted": True}
        rec.add_artifact(ADOPT_JOB, path, {**meta, "forecast_units": 0.0, "manifest": f"jobs/{jid}/adoption.json",
                                           "scene": sid})
        rec.event("cli", "job_target", {"job_id": jid, "target": t, "kind": kind, "scene": sid, "adopted": True})
        arts = []
        for src, rel, sha, key, _ in files:
            arts.append(rec.add_artifact(kind, dest / rel, {**meta, "adopted_from": str(src), "key": key}))
            gj = (dest / rel).with_name(Path(rel).stem + ".gate.json")
            if kind == "stills" and gj.is_file():
                rec.add_artifact(kind, gj, {**meta, "key": key})
        for key, _ in gates:
            rec.add_artifact("motion_gate", dest / "clips" / f"{key}.motion.json",
                             {**meta, "clip": f"{key}.mp4"})
        rec.event("import", "accepted", {"job_id": jid, "kind": kind, "actual_units": 0, "adopted": True,
                                         "files": [a["path"] for a in arts], "adoption_sha256": sha256_file(path)})
        if picks:
            ppath = _write_json(rec.root / "picks" / f"{jid}.pick-1.json", {"job_id": jid, "choices": picks,
                                                                            "adopted": True})
            rec.add_artifact("stills_pick", ppath, {"job_id": jid, "choices": picks, "version": 1, "adopted": True})
            rec.event("pick", "recorded", {"job_id": jid, "version": 1, "adopted": True,
                                           "choices": {k: v["candidate"] for k, v in picks.items()}})
    except BaseException:
        try:
            rec.rollback(snapshot)
        finally:
            shutil.rmtree(dest, ignore_errors=True)
            shutil.rmtree(jobs_dir, ignore_errors=True)
        raise
    return gates


def cmd_adopt(args):
    """G1: bind already-imported media (stills, Wan takes, depth maps, a music job) to one scene's approved shots,
    verified file by file and recorded as adopted jobs with their picks; 0 CU, idempotent."""
    rec = _record(args.root)
    spec_path = Path(args.spec)
    spec = _json(spec_path)
    base = spec_path.resolve().parent
    sid = spec.get("scene") if isinstance(spec, dict) else None
    if not isinstance(sid, str) or (args.scene and args.scene != sid):
        raise Stop("adopt.json needs \"scene\" (and --scene, if given, must name the same scene)",
                   "Fix adopt.json and rerun")
    args.scene = sid   # G6: the Next: line follows this scene
    plan = _plan(rec)
    i = next((k for k, f in enumerate(plan["plan"]["films"], 1) if any(sc["scene_id"] == sid for sc in f["scenes"])),
             None)
    if i is None:
        raise Stop(f"scene {sid} is not in the plan", f"{PROG} status --root {rec.root}")
    t = _film_target(i)
    film_dir = rec.root / "film" / t
    try:   # R11: media is bound to the shots of the approved paper edit only
        sp = shotplan.require_approved(film_dir, sid)
    except shotplan.NotApproved as e:
        raise Stop(f"not adopted: {e}", f"{PROG} plan-shots --root {rec.root} --film {i} --scene {sid} (approve it)")
    shots = {s["n"]: s for s in sp["shots"]}
    plan_sha = sha256_file(shotplan.paths(film_dir, sid)["plan"])
    overrides = {}
    gpath = rec.root / "picks" / "gate-overrides.json"
    if gpath.is_file():
        overrides = {k: v for k, v in _json(gpath).items() if isinstance(v, str) and v.strip()}
    advisories = {}
    try:
        load, everything = _adopt_sources(rec, spec, base)
        stills, still_files = _adopt_stills(rec, spec, base, sid, shots, load, everything, advisories)
        clips, clip_files, clip_items = _adopt_clips(rec, spec, base, sid, sp, shots, load)
        depth, depth_files, depth_stills = _adopt_depth(rec, spec, sid, t, shots, stills, load)
        music, music_files, music_items = _adopt_music(spec, load)
        if not (stills or clips or depth or music):
            raise adopt.Refused("adopt.json binds nothing (\"stills\", \"clips\", \"depth\", \"music\")")
        groups = []
        if stills:
            groups.append(("stills", "stills", {"stills": stills}, still_files,
                           {"scene": sid, "items": [{"key": f"{k}--c1", "base": k, "candidate": 1} for k in stills]}))
        if clips or depth:
            groups.append(("clips", "film_clips", {"clips": clips, "depth": depth}, clip_files + depth_files,
                           {"scene": sid, "items": clip_items, **({"depth_stills": depth_stills} if depth_stills else {})}))
        if music:
            composed = {"route": "local", "model": compose.COMPOSER} if music["licence"]["model"] == compose.COMPOSER \
                else {}   # what `cue` reads to re-verify an adopted composition's records (R6)
            groups.append(("music", "music", {"music": music}, music_files,
                           {"scene": sid, "items": music_items, **composed}))
        known = {j["job_id"] for j in _jobs(rec)}
        done, kept = [], []
        for tag, kind, binding, files, job in groups:
            jid = adopt.binding_id(sid, tag, {"binding": binding, "plan_sha256": plan_sha, "target": t})
            if jid in known:
                kept.append(jid)
                continue
            doc = {"schema": adopt.SCHEMA, "job_id": jid, "kind": kind, "target": t, "scene": sid,
                   "plan_sha256": plan_sha, "binding": binding, "job": job, "spent_cu": 0,
                   "spec": {"path": _relpath(spec_path, rec.root), "sha256": sha256_file(spec_path)}}
            picks = None
            if kind == "stills":
                picks = {k: {"candidate": 1, "file": f"stills/{jid}/{rel}", "sha256": sha}
                         for _, rel, sha, k in files}
            files = [f if len(f) == 5 else (*f, None) for f in files]
            gates = _adopt_write(rec, t, sid, jid, kind, doc, files, overrides, picks)
            done.append((jid, kind, len(files), gates))
    except adopt.Refused as e:
        raise Stop(f"not adopted: {e}. Nothing more was written", "Fix adopt.json (or the source it names) and rerun; "
                   "never edit a job's manifest or recorded sha256")
    if not done:
        print(f"Already adopted for scene {sid}: {', '.join(kept)}; nothing changed (0 CU).")
        return 0
    for jid, kind, count, gates in done:
        print(f"Adopted {count} file(s) as {kind} job {jid} for scene {sid} of {t}: verified by sha256, licences and "
              "provenance recorded, 0 CU" + (" (picks recorded)" if kind == "stills" else "") + ".")
        for key, g in gates:
            if g.get("needs_review") or g.get("pass") is False:
                print(f"MOTION REVIEW {key}: {'; '.join(map(str, g.get('notes') or [])) or 'needs review'} "
                      f"(passed on the recorded override: {overrides[key]})" if key in overrides else
                      f"MOTION REVIEW {key}: {'; '.join(map(str, g.get('notes') or [])) or 'needs review'}; look at its "
                      "contact sheet before the owner sees the cut.")
    for key, why in sorted(advisories.items()):
        print(f"WARNING {key}: {why}")
    if kept:
        print(f"Unchanged (already adopted): {', '.join(kept)}.")
    unbound = [f"{sid}-{s['n']}" for s in _depth_shots(sp)
               if f"{sid}-{s['n']}" not in depth and (f"{sid}-{s['n']}.png", (_scene_picks(rec, t, sid).get(
                   f"{sid}-{s['n']}") or {}).get("sha256")) not in _depth_maps(rec, t)]
    if unbound:
        print(f"Note: glide still(s) {', '.join(unbound)} have no depth map yet; film --shots refuses them until a "
              "matching depth map is adopted or a depth-only film_clips job makes one.")
    return 0


def _hosted_gates(rec, key, path, shot, entry, still, overrides) -> dict:
    """The face gate and the drift check of one hosted clip, as the film's own gates run them: a failure holds the clip
    unless its reason is recorded in picks/gate-overrides.json ("faces:<key>" or "drift:<key>"). Identity runs in
    `film --shots` on every clip, hosted ones included."""
    expect_no_face, expect_face = bool(entry.get("expect_no_face")), _expects_face(shot)
    if expect_no_face and expect_face:
        raise adopt.Refused(f"{key}: expect_no_face contradicts the approved plan, which names a character or frames a "
                            "person in this shot")
    if not facegate.available():
        raise adopt.Refused(f"{key}: OpenCV is not importable, so the face gate cannot run and nothing passed "
                            "(pip install -r software/requirements-touchup.txt)")
    gdir = rec.root / "hosted-gates" / key
    res = facegate.gate(path, gdir, key=key, expect_face=expect_face and not expect_no_face, expect_no_face=expect_no_face)
    out = {"face": {k: res.get(k) for k in ("pass", "needs_review", "notes", "expect_face", "expect_no_face",
                                            "faces_found")}}
    if not res["pass"]:
        why = overrides.get(f"faces:{key}")
        if not why:
            raise adopt.Refused(f"{key} failed the face gate ({'; '.join(map(str, res['notes']))}); look at {gdir / (key + '.faces.png')} "
                                f"and record why it stands in picks/gate-overrides.json ({{\"faces:{key}\": \"<reason>\"}}) "
                                "or make another clip")
        out["face"]["override"] = why
    d = hosted.drift(path, still)
    out["drift"] = d
    if not d["pass"]:
        why = overrides.get(f"drift:{key}")
        if not why:
            raise adopt.Refused(f"{key} drifted from its start still ({'; '.join(d['notes'])}); record why it stands in "
                                f"picks/gate-overrides.json ({{\"drift:{key}\": \"<reason>\"}}) or make another clip")
        d["override"] = why
    return out


def cmd_import_hosted(args):
    """Owner-approved hosted route (7 Dec 2026): import vidIQ clips for the `hosted` shots of one scene's approved plan, by
    hash, with the model's recorded terms, the credit caps and the same gates as a Wan take; 0 CU, no provider call."""
    rec = _record(args.root)
    spec_path = Path(args.spec)
    spec = _json(spec_path)
    base = spec_path.resolve().parent
    if not isinstance(spec, dict) or spec.get("schema") != hosted.SPEC_SCHEMA or not isinstance(spec.get("scene"), str) \
            or not isinstance(spec.get("clips"), list) or not spec["clips"]:
        raise Stop(f"hosted.json needs schema {hosted.SPEC_SCHEMA}, \"scene\" and a non-empty \"clips\" list",
                   "Fix hosted.json (references/hosted-clips.md) and rerun")
    sid = spec["scene"]
    args.scene = sid
    plan = _plan(rec)
    i = next((k for k, f in enumerate(plan["plan"]["films"], 1) if any(sc["scene_id"] == sid for sc in f["scenes"])), None)
    if i is None:
        raise Stop(f"scene {sid} is not in the plan", f"{PROG} status --root {rec.root}")
    t = _film_target(i)
    film_dir = rec.root / "film" / t
    try:
        sp = shotplan.require_approved(film_dir, sid)
    except shotplan.NotApproved as e:
        raise Stop(f"not imported: {e}", f"{PROG} plan-shots --root {rec.root} --film {i} --scene {sid} (approve it)")
    shots, need = {s["n"]: s for s in sp["shots"]}, shotplan.render_frames(sp["shots"])
    plan_sha = sha256_file(shotplan.paths(film_dir, sid)["plan"])
    overrides = {}
    gpath = rec.root / "picks" / "gate-overrides.json"
    if gpath.is_file():
        overrides = {k: v for k, v in _json(gpath).items() if isinstance(v, str) and v.strip()}
    ledger = _ledger(rec, args)
    credits = hosted.Credits(ledger)
    title = rec.data["title_slug"]
    stage = Path(tempfile.mkdtemp(dir=rec.root, prefix=".hosted-stage-"))   # hash-verified copies the gates look at
    try:
        with ledger.locked():
            rate = hosted.usd_per_credit()
            month, at = hosted.current_month(), hosted._now().isoformat(timespec="seconds")   # the import clock, not the spec's
            picks = _scene_picks(rec, t, sid)
            clips, items, files, rows, receipts, seen = {}, [], [], [], {}, set()
            for entry in spec["clips"]:
                n = entry.get("shot") if isinstance(entry, dict) else None
                if isinstance(n, bool) or not isinstance(n, int) or n not in shots or shots[n]["motion"] != "hosted":
                    raise adopt.Refused(f"clips entry shot {n!r}: not a hosted shot of the approved plan of scene {sid} "
                                        "(`hosted` is set in the planner input and approved only by plan-shots --approve)")
                if n in seen:
                    raise adopt.Refused(f"shot {n} appears twice in hosted.json; import one clip per shot")
                seen.add(n)
                v = hosted.vet_entry(entry, base, n, shots[n], need[n], root=rec.root, scene=sid)
                key = entry.get("key") or f"{sid}-{n}h"
                if not isinstance(key, str) or not key.startswith(sid + "-") or "/" in key or "\\" in key:
                    raise adopt.Refused(f"shot {n}: key {key!r} must be <scene>-... with no path separator")
                pick = picks.get(f"{sid}-{n}")
                if pick is None:
                    raise adopt.Refused(f"shot {n}: no picked start still {sid}-{n}; a hosted clip is made from the owner's picked still")
                if pick["sha256"] != entry["start_still_sha256"]:
                    raise adopt.Refused(f"shot {n}: start_still_sha256 {entry['start_still_sha256'][:12]}... is not the picked "
                                        f"still {sid}-{n} ({pick['sha256'][:12]}...)")
                staged = stage / f"{n}-{v['path'].name}"   # the gates see these bytes, which are the ones the spec's sha256 names
                shutil.copy2(v["path"], staged)
                if sha256_file(staged) != v["sha256"]:
                    raise adopt.Refused(f"shot {n}: {v['path'].name} changed while it was being read; nothing is imported")
                gates = _hosted_gates(rec, key, staged, shots[n], entry, pick["path"], overrides)
                r = v["receipt"]
                r["gates"] = gates
                r["key"] = key
                receipts[str(n)] = r
                lic = {"model": f"{r['provider']}/{r['model']}", "licence": "hosted-terms", "terms": r["terms"]}
                clips[str(n)] = {"source": {"origin": "hosted", "provider": r["provider"], "model": r["model"],
                                            "job_id": r["job_id"], "kind": "hosted_clips",
                                            "verified_against": "the sha256 the spec recorded, re-hashed by eav at import"},
                                 "takes": [{"key": key, "file": f"{key}.mp4", "sha256": v["sha256"],
                                            "frames": r["source"]["frames"], "motion_gate": "gated on adoption"}],
                                 "frames": r["film_frames_covered"], "needs_frames": r["needs_frames"], "licence": lic}
                items.append({"key": key, "shot": n, "continue_from": None, "width": int(r["source"]["size"].split("x")[0]),
                              "height": int(r["source"]["size"].split("x")[1]), "hosted": True, "model": r["model"],
                              "source_job": r["job_id"], "fps": r["source"]["fps"]})
                files.append((v["path"], f"clips/{key}.mp4", v["sha256"], key, None))
                rows.append({"at": at, "month": month, "title": title, "film": t, "scene": sid,
                             "shot": n, "key": key, "job_id": r["job_id"], "credits": r["credits"],
                             "model": r["model"], "clip_sha256": v["sha256"]})
            binding = {"clips": clips, "depth": {}, "hosted": receipts}
            jid = adopt.binding_id(sid, "hosted", {"binding": binding, "plan_sha256": plan_sha, "target": t})
            if jid in {j["job_id"] for j in _jobs(rec)}:
                print(f"Already imported for scene {sid}: {jid}; nothing changed (0 CU, no credits counted again).")
                return 0
            totals = credits.check(rows, title, t, rate)
            for r_ in rows:
                r_["adoption_job"] = jid
            doc = {"schema": adopt.SCHEMA, "job_id": jid, "kind": "film_clips", "target": t, "scene": sid,
                   "plan_sha256": plan_sha, "binding": binding, "job": {"scene": sid, "items": items}, "spent_cu": 0,
                   "hosted": {"credits": sum(r_["credits"] for r_ in rows), "caps": totals},
                   "spec": {"path": _relpath(spec_path, rec.root), "sha256": sha256_file(spec_path)}}
            new_ids = [r_["job_id"] for r_ in credits.fresh(rows)]   # a leftover row of this very clip is not added twice
            credits.append(rows)   # counted first: a failed write below takes them back, so the cap never under-counts
            try:
                gates = _adopt_write(rec, t, sid, jid, "film_clips", doc, files, overrides, None, copy=True)
            except BaseException:
                try:
                    credits.remove(new_ids)
                except Exception as e2:   # never mask the error that stopped the import; the retry counts the row once
                    print(f"WARNING: the credit rows of the failed import could not be taken back ({e2}); a retry of the "
                          "same clips counts them once", file=sys.stderr)
                raise
            try:
                facts = {"clips": [{"key": r_["key"], "provider": r_["provider"], "job_id": r_["job_id"], "model": r_["model"],
                                    "clip_sha256": r_["sha256"], "credits": r_["credits"],
                                    "terms_version": r_["terms"]["terms_version"], "read_by": r_["terms"]["read_by"],
                                    "read_on": r_["terms"]["read_on"]} for r_ in receipts.values()]}
                hosted.log_decision(rec.root, hosted.decision_row(
                    sid, t, [r_["key"] for r_ in rows], sum(r_["credits"] for r_ in rows),
                    f"film_clips/{jid}/ (adoption jobs/{jid}/adoption.json); credit ledger {credits.path.name}", totals, facts))
            except OSError as e:
                print(f"WARNING: the decisions.jsonl row could not be written ({e}); write it with scripts/decide.py")
    except adopt.Refused as e:
        raise Stop(f"not imported: {e}. Nothing more was written", "Fix hosted.json (or the clip it names) and rerun; "
                   "a hosted clip is never imported past its terms, caps or gates")
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    for r in receipts.values():
        geo = r["geometry"]
        print(f"Imported hosted clip {r['key']} ({r['model']} {r['resolution']}, {r['provider']} job {r['job_id']}, "
              f"{r['credits']} credits): {r['source']['size']} at {r['source']['fps']:g} fps, covers "
              f"{r['film_frames_covered']} film frames (needs {r['needs_frames']}); scaled x{geo['scale_factor']:g}, centre "
              f"crop {geo['crop_px_each_side']['x']}px/{geo['crop_px_each_side']['y']}px each side; terms "
              f"{r['terms']['terms_version']} read {r['terms']['read_on']} by {r['terms']['read_by']}; drift first "
              f"{r['gates']['drift']['first_mad']}, last {r['gates']['drift']['last_hist']}")
    for key, g in gates:
        if g.get("needs_review") or g.get("pass") is False:
            print(f"MOTION REVIEW {key}: {'; '.join(map(str, g.get('notes') or [])) or 'needs review'}; look at its contact "
                  "sheet before the owner sees the cut.")
    print(f"Credits: film {totals['film_credits_after']}/{totals['film_cap']}; month "
          f"{json.dumps(totals['month_credits_after'])}/{totals['month_cap']}; dollar check "
          + (f"US${totals['usd']['title_usd_after']:g} of US${totals['usd']['cap_usd']:g}" if totals["usd"]["checked"]
             else totals["usd"]["reason"]) + ".")
    return 0


def cmd_import_sketch(args):
    """Owner decision 7 Dec 2026 ("3D real face sketch"): import the pencil-portrait clips of the `sketch` shots of one
    scene's approved plan, drawn locally by scripts/sketch_reveal.py --photo from a CC0 or public-domain photograph; by
    hash, with the photo's rights listed in film/film-NN/sketch-rights.json; no gates (an illustration); 0 CU, no network."""
    rec = _record(args.root)
    spec_path = Path(args.spec)
    spec = _json(spec_path)
    base = spec_path.resolve().parent
    if not isinstance(spec, dict) or spec.get("schema") != sketch.SPEC_SCHEMA or not isinstance(spec.get("scene"), str) \
            or not isinstance(spec.get("clips"), list) or not spec["clips"]:
        raise Stop(f"sketch.json needs schema {sketch.SPEC_SCHEMA}, \"scene\" and a non-empty \"clips\" list",
                   "Fix sketch.json (references/film-recipe.md \"Sketch shots\") and rerun")
    sid = spec["scene"]
    args.scene = sid
    plan = _plan(rec)
    i = next((k for k, f in enumerate(plan["plan"]["films"], 1) if any(sc["scene_id"] == sid for sc in f["scenes"])), None)
    if i is None:
        raise Stop(f"scene {sid} is not in the plan", f"{PROG} status --root {rec.root}")
    t = _film_target(i)
    film_dir = rec.root / "film" / t
    try:
        sp = shotplan.require_approved(film_dir, sid)
    except shotplan.NotApproved as e:
        raise Stop(f"not imported: {e}", f"{PROG} plan-shots --root {rec.root} --film {i} --scene {sid} (approve it)")
    shots, need = {s["n"]: s for s in sp["shots"]}, shotplan.render_frames(sp["shots"])
    plan_sha = sha256_file(shotplan.paths(film_dir, sid)["plan"])
    try:
        sketch.rights_rows(film_dir)   # an unreadable rights file refuses before anything is written
        clips, items, files, receipts, seen = {}, [], [], {}, set()
        for entry in spec["clips"]:
            n = entry.get("shot") if isinstance(entry, dict) else None
            if isinstance(n, bool) or not isinstance(n, int) or n not in shots or shots[n]["motion"] != "sketch":
                raise adopt.Refused(f"clips entry shot {n!r}: not a sketch shot of the approved plan of scene {sid} "
                                    "(`sketch` is set in the planner input and approved only by plan-shots --approve)")
            if n in seen:
                raise adopt.Refused(f"shot {n} appears twice in sketch.json; import one clip per shot")
            seen.add(n)
            v = sketch.vet_entry(entry, base, n, shots[n], need[n])
            key = entry.get("key") or f"{sid}-{n}s"
            if not isinstance(key, str) or not key.startswith(sid + "-") or "/" in key or "\\" in key:
                raise adopt.Refused(f"shot {n}: key {key!r} must be <scene>-... with no path separator")
            r = v["receipt"]
            r["key"] = key
            receipts[str(n)] = r
            lic = {"model": "sketch_reveal.py", "licence": r["photo"]["licence"], "photo": r["photo"]}
            clips[str(n)] = {"source": {"origin": "sketch", "made_by": r["made_by"], "kind": "sketch_clips",
                                        "verified_against": "the sha256 the spec recorded, re-hashed by eav at import"},
                             "takes": [{"key": key, "file": f"{key}.mp4", "sha256": v["sha256"],
                                        "frames": r["source"]["frames"], "motion_gate": sketch.GATES}],
                             "frames": r["film_frames_covered"], "needs_frames": r["needs_frames"], "licence": lic}
            items.append({"key": key, "shot": n, "continue_from": None, "width": 1280, "height": 720, "sketch": True,
                          "person": r["person"], "fps": r["source"]["fps"]})
            files.append((v["path"], f"clips/{key}.mp4", v["sha256"], key, None))
        binding = {"clips": clips, "depth": {}, "sketch": receipts}
        jid = adopt.binding_id(sid, "sketch", {"binding": binding, "plan_sha256": plan_sha, "target": t})
        if jid in {j["job_id"] for j in _jobs(rec)}:
            print(f"Already imported for scene {sid}: {jid}; nothing changed (0 CU).")
            return 0
        doc = {"schema": adopt.SCHEMA, "job_id": jid, "kind": "film_clips", "target": t, "scene": sid,
               "plan_sha256": plan_sha, "binding": binding, "job": {"scene": sid, "items": items}, "spent_cu": 0,
               "sketch": {"gates": sketch.GATES, "authority": sketch.AUTHORITY, "cost": {"cu": 0, "credits": 0, "usd": 0}},
               "spec": {"path": _relpath(spec_path, rec.root), "sha256": sha256_file(spec_path)}}
        _adopt_write(rec, t, sid, jid, "film_clips", doc, files, {}, None, copy=True, motion_gate=False)
    except adopt.Refused as e:
        raise Stop(f"not imported: {e}. Nothing more was written", "Fix sketch.json (or the clip it names) and rerun; "
                   "a sketch clip is never imported without a rights-clear photo, its label or its hash")
    rows = [{"scene": sid, "shot": int(n), "key": r["key"], "person": r["person"], "label": r["label"],
             "clip_sha256": r["sha256"], "adoption_job": jid, **r["photo"]} for n, r in receipts.items()]
    try:
        sketch.rights_add(film_dir, rows)   # a growing list, not a recorded artifact: the adoption holds the hashes
    except (OSError, adopt.Refused) as e:
        print(f"WARNING: {sketch.RIGHTS_FILE} could not be written ({e}); write the photo rows of {jid} into it by hand")
    try:
        hosted.log_decision(rec.root, sketch.decision_row(sid, t, list(receipts.values())))
    except OSError as e:
        print(f"WARNING: the decisions.jsonl row could not be written ({e}); write it with scripts/decide.py")
    for r in receipts.values():
        geo = r["geometry"]
        print(f"Imported sketch clip {r['key']} ({r['person']}, label \"{r['label'].replace('|', ' / ')}\"): "
              f"{r['source']['size']} at {r['source']['fps']:g} fps, covers {r['film_frames_covered']} film frames (needs "
              f"{r['needs_frames']}); scaled x{geo['scale_factor']:g}, centre crop {geo['crop_px_each_side']['x']}px/"
              f"{geo['crop_px_each_side']['y']}px each side; photo \"{r['photo']['title']}\" by {r['photo']['author']} "
              f"({r['photo']['licence']}); gates {sketch.GATES}; 0 CU")
    print(f"Photo rights listed in {_relpath(sketch.rights_path(film_dir), rec.root)} for the rights sign-off.")
    return 0

def _status_redos(rec):
    """Per narration job: which units a redone take supplies, and redone takes still suspect."""
    jobs = {j["job_id"]: j for j in _jobs(rec)}
    for g in _logical(rec):
        if g["kind"] != "narration" or g.get("redo") or g["retired"]:
            continue
        members = set(_chunk_ids(g))
        replaced = _replacements(rec, g)
        flagged = {}
        for e in rec.data["events"]:
            d = e["detail"]
            if e["stage"] == "narration" and e["result"] in ("unit_replaced", "unit_redo_suspect") \
                    and d.get("source_job_id") in members:
                flagged[d["unit_key"]] = (e["result"], d)  # the latest redo of each unit
        if not replaced and not flagged:
            continue
        print(f"  narration {g['job_id']} {g['target']}: per-unit redo takes (originals kept on disk)")
        for k, d in sorted(replaced.items()):
            print(f"    {k}: uses {d['path']} ({d['seconds']:.2f} s, from {d['job_id']}) in place of "
                  f"{d['original_path']}")
        for k, (result, d) in sorted(flagged.items()):
            redo = jobs.get(d["job_id"]) or {}
            if result == "unit_redo_suspect" and not redo.get("retired"):
                use = replaced[k]["path"] if k in replaced else d["original_path"]
                print(f"    {k}: redone take {d['path']} ({d['seconds']:.2f} s, {d['job_id']}) is still "
                      f"suspect_truncated ({'; '.join(d['suspect']['reasons'])}); {use} stays in use "
                      "and flagged")
            elif result == "unit_replaced" and k not in replaced:
                print(f"    {k}: redo {d['job_id']} retired; back to "
                      f"{_replacements(rec, g).get(k, {}).get('path', d['original_path'])}")


REPO = Path(__file__).resolve().parents[4]
FONTS = {"bn": REPO / "billing" / "fonts" / "MaisonSansBengali.ttf",
         "en": REPO / "billing" / "fonts" / "MaisonSansLatin.ttf"}


def _public_text(text: str, where: str) -> str:
    """Public text passes the public-site switch's guard, or the command stops naming it."""
    try:
        return site.guard(text, where)
    except ValueError as e:
        raise Stop(str(e), "Remove the website's address from that text (contracts/public-site.json keeps it hidden)")


def _draft_kit_text(text: str) -> str:
    """A kit text under the draft line the upload checklist opens with (compliance review CR-01, 18 Dec 2026).

    The kit is written before any release decision, so every text in it says so on its first line. The cleared
    copy of a post is the one `release-gate --verify --export-package` writes for the exact candidate."""
    return social.UPLOAD_CHECKLIST.splitlines()[0] + "\n\n" + text


def cmd_social(args):
    """Write the DRAFT posting kit: tagged links, film descriptions, reel posts and quote cards."""
    rec = _record(args.root)
    plan = _plan(rec)
    _film_score_gate(rec, args, "social")  # a film description ships the film: its score passes (or accepted)
    src = _json(rec.root / "source.json")  # the cleared export init copied in (units and text)
    lang, campaign = plan["language"], rec.data["title_slug"]
    try:   # the public-site switch (owner, 12 Dec 2026): while hidden, no link, address or #theearnalism goes out
        public = site.is_public()
    except ValueError as e:
        raise Stop(str(e), "Restore contracts/public-site.json")
    if public and not args.site:
        raise Stop("the website is public (contracts/public-site.json): pass --site", "Pass --site https://...")
    url = (lambda source, content: social.campaign_url(args.site, src["edition_id"], campaign, source, content)) \
        if public else (lambda source, content: None)
    out = rec.root / "social"
    links, written = {}, []
    tags = site.tags(reel.REQUIRED_TAGS)
    for n, f in enumerate(plan["plan"]["films"], 1):
        t = _film_target(n)
        art = next((a for a in reversed(rec.data["artifacts"]) if a["kind"] == "film" and a["meta"].get("target") == t), None)
        if art is None:
            continue
        timing = _json(rec.root / "film" / t / "timing.json")["units"]
        units = [u for u in src["units"] if u["unit_id"] in f["unit_ids"]]
        marks = social.chapters(units, f["scenes"], timing)
        music = _music_licence(art["meta"]["score"]["route"])
        # No rights wording here (CR3-04, 18 Dec 2026): a draft is written before any release decision, so it names
        # the author and claims nothing; the rights line of the cleared post comes from the gate's export package.
        credits = [f"Text: {args.author}.",
                   "Narration: Earnalism Voice (AI narration).",
                   f"Music: {music['source_and_licence'].split(',')[0]}, {music['licence']}.",
                   "Visuals: AI-generated illustrations.",
                   social.HOW_MADE]
        link = url("youtube", t)
        if link:
            links[f"youtube-{t}"] = link
        path = out / f"youtube-{t}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_draft_kit_text(_public_text(
            social.film_description(args.title, args.author, link, marks, credits, tags), path.name)), encoding="utf-8")
        written.append((path, {"target": t, "chapters": len(marks)}))
        checklist = out / f"youtube-{t}-checklist.md"
        checklist.write_text(_public_text(social.upload_checklist(t, path.name), checklist.name), encoding="utf-8")
        written.append((checklist, {"target": t, "kind": "upload_checklist"}))
    for folder in sorted((rec.root / "reels").glob("reel-*")) if (rec.root / "reels").is_dir() else []:
        caption = folder / "caption.txt"
        if not (caption.is_file() and (folder / f"{folder.name}.mp4").is_file()):
            continue
        for platform, clickable in (("youtube", True), ("facebook", True), ("instagram", False)):
            key = f"{platform}-{folder.name}"
            link = url(platform, folder.name)
            if link:
                links[key] = link
            path = out / f"{key}.txt"
            text = site.strip_tags(caption.read_text(encoding="utf-8"))   # reel.caption keeps every brand tag
            path.write_text(_draft_kit_text(_public_text(social.reel_post(text, link, clickable), path.name)),
                            encoding="utf-8")
            written.append((path, {"target": folder.name, "platform": platform}))
    for i, quote in enumerate(args.quote or [], 1):
        text = social.verify_quote(quote, src["units"])
        content = f"quote-{i}"
        link = url("instagram", content)
        if link:
            links[f"instagram-{content}"] = link
        path = out / f"{content}.png"
        info = social.quote_card(text, args.author, site.footer(), FONTS.get(lang, FONTS["en"]), FONTS["en"],
                                 path, Path(args.background) if args.background else None, marks=lang != "bn")
        written.append((path, {"target": content, **info}))
    if not written:
        raise Stop("nothing to write: no assembled film, finished reel or --quote yet", next_action(rec.root))
    _write_json(out / "links.json", links)
    written.append((out / "links.json", {"count": len(links)}))
    for path, meta in written:
        rec.add_artifact("social_kit", path, meta)
    rec.event("social", "kit_written", {"files": len(written), "site": args.site if public else None,
                                        "website_public": public})
    print(f"Social kit (DRAFT, no publication clearance): {len(written)} file(s) in {out}. Nothing is posted; "
          "posting needs the owner's destination instruction and turning on each platform's AI-content label, and "
          "the cleared copy comes only from `release-gate --verify --export-package` for the exact candidate.")


def _retouch_target(args) -> str:
    given = [x for x in (args.target, args.film, args.reel) if x is not None]
    if len(given) != 1:
        raise Stop("name the still's target exactly once: --target film-NN|reel-N, --film N or --reel N",
                   f"{PROG} {args.command} {args.key} --root {args.root} --film 1 ...")
    if args.film is not None:
        return _film_target(args.film)
    if args.reel is not None:
        return f"reel-{args.reel}"
    if not re.fullmatch(r"film-\d{2,}|reel-\d+", args.target):
        raise Stop(f"--target {args.target!r} is not film-NN or reel-N", "Pass e.g. --target film-01")
    return args.target


def _rel(rec, path) -> str:
    return Path(path).resolve().relative_to(rec.root.resolve()).as_posix()


def _next_retouch_n(rec, key) -> int:
    """n for <key>-<n>.png: one past every recorded retouch of the key (any target) and every
    file already in stills/retouch/, so a number is never reused."""
    taken = [a["meta"]["n"] for a in rec.data["artifacts"]
             if a["kind"] == "still_retouch" and a["meta"].get("key") == key]
    folder = rec.root / "stills" / RETOUCH_DIR
    if folder.is_dir():
        pat = re.compile(re.escape(key) + r"-(\d+)\.png")
        taken += [int(m.group(1)) for p in folder.iterdir() if (m := pat.fullmatch(p.name))]
    return max(taken, default=0) + 1


def cmd_retouch(args):
    """Paint small defects (a bindi dot, an earring, stray lettering) out of the still that
    currently supplies a key, deterministically and at $0; the result supplies that key while
    its source import stays current."""
    from PIL import Image

    from . import retouch

    rec = _record(args.root)
    t = _retouch_target(args)
    redo = (f"{PROG} retouch {args.key} --root {rec.root} --target {t} --region x,y,w,h[:ellipse|rect|ink|text] "
            "--reason \"<what is removed>\"")
    reason = (args.reason or "").strip()
    if not reason:
        raise Stop("--reason is empty: say what the retouch removes (e.g. \"bindi dot on the "
                   "widow's forehead\")", redo)
    if any(j["job_id"] == RETOUCH_DIR for j in _jobs(rec)):
        raise Stop(f"a job named {RETOUCH_DIR} owns stills/{RETOUCH_DIR}/; retouches cannot be kept apart",
                   "Report this; never retouch into an imported job's folder")
    if args.job:   # the still of one job (the picked one), not the key's newest import
        cur = _job_still(rec, t, args.job, args.key)
        if cur is None:
            raise Stop(f"stills job {args.job!r} of {t} holds no still for key {args.key!r}", next_action(rec.root))
    else:
        cur = _stills_by_key(rec, t).get(args.key)
    if cur is None:
        raise Stop(f"{t} has no current still for key {args.key!r} (no imported, non-retired stills "
                   "job supplies it)", next_action(rec.root))
    _check_retouches(rec, t, {args.key: cur})
    try:
        regions = [retouch.parse_region(r) for r in args.region or []]
        src = cur["path"]
        src_sha = sha256_file(src)
        with Image.open(src) as im:
            im.load()
            out_img, method = retouch.retouch(im, regions, retouch.seed_from_sha(src_sha))
    except ValueError as e:
        raise Stop(f"retouch refused: {e}", "Retouch is for small defects only; to change a "
                   "character or the composition, write a new prompt and build a stills job for "
                   "that key (references/film-recipe.md)")
    n = _next_retouch_n(rec, args.key)
    out = rec.root / "stills" / RETOUCH_DIR / f"{args.key}-{n}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f".{out.name}.tmp")
    out_img.save(tmp, format="PNG")
    os.replace(tmp, out)
    prev = cur.get("retouch")
    meta = {"target": t, "key": args.key, "n": n, "source_path": _rel(rec, src),
            "source_sha256": src_sha, "source_job_id": cur["job_id"],
            "source_retouch": prev["path"] if prev else None, "regions": regions,
            "method": method, "output_sha256": sha256_file(out), "reason": reason}
    art = rec.add_artifact("still_retouch", out, meta)
    rec.event("retouch", "applied", {**meta, "path": art["path"]})
    print(f"Retouched {t} key {args.key}: {art['path']} from {meta['source_path']} "
          f"(job {cur['job_id']}{', retouch ' + str(prev['n']) if prev else ''}); {len(regions)} "
          f"region(s), {method['masked_pixels']} px masked, {method['iterations']} iterations"
          f"{'' if method['converged'] else ' (iteration cap reached)'}; sha256 {art['sha256'][:12]}. "
          "It supplies the key while that import stays current; look at it before the film uses it.")


def cmd_retouch_undo(args):
    """Retire the newest current retouch of a key: the key falls back to the retouch before it,
    else to its imported still. Kept on record (artifact, file, events)."""
    rec = _record(args.root)
    t = _retouch_target(args)
    reason = (args.reason or "").strip()
    if not reason:
        raise Stop("--reason is empty: say why the retouch is retired",
                   f"{PROG} retouch-undo {args.key} --root {rec.root} --target {t} --reason \"<why>\"")
    base = (_job_still(rec, t, args.job, args.key) if args.job else None) if args.job else \
        _stills_by_key(rec, t, retouched=False).get(args.key)
    if args.job and base is not None:
        base = {"job_id": base["job_id"], "path": base.get("import_path", base["path"])}
    chain = [a for a in _retouches(rec, t, args.key) if not a["undone"]
             and base is not None and a["meta"]["source_job_id"] == base["job_id"]]
    if not chain:
        stale = [a["path"] for a in _retouches(rec, t, args.key) if not a["undone"]]
        raise Stop(f"{t} key {args.key!r} has no current retouch"
                   + (f" (stale, already unused: {', '.join(stale)})" if stale else ""),
                   f"{PROG} status --root {rec.root}")
    head = chain[-1]
    rec.event("retouch", "undone", {"target": t, "key": args.key, "path": head["path"],
                                    "n": head["meta"]["n"], "reason": reason})
    now = (_job_still(rec, t, args.job, args.key) if args.job else None) or _stills_by_key(rec, t)[args.key]
    print(f"Retired retouch {head['path']} of {t} key {args.key} (kept on record); the key is now "
          f"supplied by {_rel(rec, now['path'])}.")


def cmd_make_quote(args):
    from . import makequote   # makequote imports this module
    return makequote.cmd_make_quote(args)


def cmd_make_review(args):
    from . import makereview   # makereview imports this module
    return makereview.cmd_make_review(args)


def cmd_promo(args):
    from . import promo   # promo imports this module
    return promo.cmd_promo(args)


def cmd_make_confirm(args):
    from . import makeinputs   # makeinputs imports this module
    return makeinputs.cmd_make_confirm(args)


EDGE_FX_DB = cue.STEM_DB["phrase"]     # an edge sting sits at the level of the cue's own melodic stem


def _measured_s(film_dir, sc) -> float:
    """A scene's measured length (scene-timing, or its shot plan) when there is one, else the plan's estimate."""
    return episodes._scene_seconds(film_dir, sc["scene_id"]) or float(sc["seconds"])


def _arc_edges(films, film_dir, arc):
    """[scorearc.edge_cues rows] of film `films`'s scenes on its episodes plan, each with the scene's start (s on
    the scene timeline, no title card) and length; [] when the film has no episodes plan."""
    from . import scorearc
    eps = episodes.read_plan(film_dir)
    if not eps:
        return [], {}
    secs = {sc["scene_id"]: _measured_s(film_dir, sc) for sc in films}
    order = [sid for e in eps["episodes"] for sid in e["scenes"]]
    starts, t = [], 0.0
    for sid in order:
        starts.append(t)
        t += secs[sid]
    rows = scorearc.edge_cues(arc, eps, starts, [secs[sid] for sid in order])
    return rows, dict(zip(order, starts))


def cmd_score_arc(args):
    """score-arc --root R --film N [--write-specs]: the owner-confirmed score arc, scene by scene for film N. With
    --write-specs, the scene's music spec (ACE-Step items, or the vcsl scene/seconds/edges for `job music --local`),
    its cue spec (tonic from the motif) and its fx spec (the edge stings) are written, each only where the file is
    absent. Refused without a confirmed arc. Never confirms, spends or composes anything."""
    from . import scorearc
    rec = _record(args.root)
    arc = _confirmed_input(rec, "score_arc", needed=True)
    films = _plan(rec)["plan"]["films"]
    if not 1 <= args.film <= len(films):
        raise Stop(f"film {args.film} is not in the plan ({len(films)} films)", f"{PROG} status --root {rec.root}")
    scs = films[args.film - 1]["scenes"]
    film_dir = rec.root / "film" / _film_target(args.film)
    route, skip, motif = arc["route"], list(arc.get("skip_scenes") or []), arc["motif"]
    print(f"Score arc (confirmed by the owner): route {route}, motif seed {motif['seed']}, {motif['tonic']} "
          f"{motif['mode']} at {motif['tempo_bpm']:g} bpm.")
    priced = None
    if route == scorearc.ROUTE_PAID:   # the build prices the jobs with the very function the quote used
        rates = _plan_rates(args, _title_config(rec.root))
        if rates is None:
            raise Stop("the ACE-Step route is paid and needs rates.json to price its music jobs",
                       f"Pass --rates <rates.json> (or name it in orchestrate.json)")
        try:
            priced = scorearc.music_jobs(arc, _plan(rec), rates)
        except ValueError as e:
            raise Stop(str(e), "Record a measured music rate in rates.json, or the owner re-confirms the arc with --choose vcsl")
        print(f"{len(priced)} ACE-Step music job(s), about US${sum(j['usd'] for j in priced):.2f} and "
              f"{sum(j['cu'] for j in priced):.1f} CU (rates.json music, an ESTIMATE until measured).")
    try:
        edges, start_of = _arc_edges(scs, film_dir, arc)
    except (KeyError, ValueError) as e:
        raise Stop(f"the episode edges cannot be placed: {e}", f"{PROG} episodes --root {rec.root} --film {args.film}")
    if skip:
        print(f"Already scored, left alone: {', '.join(s_ for s_ in skip if s_ in {sc['scene_id'] for sc in scs}) or 'none in this film'}.")
    from . import orchestrate
    slug = rec.data["title_slug"]
    wrote = []
    for sc in scs:
        sid, secs = sc["scene_id"], _measured_s(film_dir, sc)
        if not _arc_scene_open(arc, sid):
            print(f"  {sid}: " + ("already scored; the arc never touches it" if sid in skip else "not in the arc"))
            continue
        pal = arc["scenes"][sid]
        mine = [e for e in edges if e["scene"] == sid]
        print(f"  {sid}: {pal['mood']} ({pal['palette']['instrumentation']}, {pal['palette']['tonic']} "
              f"{pal['palette']['mode']}, {pal['palette']['tempo_bpm']:g} bpm), {secs:g} s"
              + (f"; edge: {', '.join(e['kind'] for e in mine)}" if mine else ""))
        if not args.write_specs:
            continue
        specs = rec.root / "specs"
        job = orchestrate._job_id(slug, "music", sid)
        if route == scorearc.ROUTE_PAID:
            music = scorearc.music_spec(arc, sid, float(sc["seconds"]))   # the seconds the quote and build price
        else:
            music = {"scene": sid, "seconds": secs, **({"edges": mine} if mine else {})}
        files = {f"{sid}.music.json": music, f"{sid}.cue.json": {"tonic": compose.scene_motif(arc, sid)["tonic"]}}
        if mine and route == scorearc.ROUTE_LOCAL:   # the stings are composed by the local route into music/<job>/
            files[f"{sid}.fx.json"] = {"foley": [
                {"path": f"../music/{job}/{compose.edge_key(sid, e['kind'])}.wav", "at": round(e["at_s"] - start_of[sid], 6),
                 "gain_db": EDGE_FX_DB, "fin": 0.0, "fout": 0.0} for e in mine]}
            files[f"{sid}.cue.json"]["fx"] = f"specs/{sid}.fx.json"
        for name, doc in files.items():
            if (specs / name).exists():
                print(f"    specs/{name} exists; left as it is")
            else:
                _write_json(specs / name, doc)
                wrote.append(f"specs/{name}")
    if args.write_specs:
        print(f"Wrote {len(wrote)} file(s): {', '.join(wrote) or 'none'}.")
    how = ("job music --local (0 CU, composed here from the CC0 VCSL samples)" if route == scorearc.ROUTE_LOCAL
           else "job music --rates <rates.json> (the priced ACE-Step jobs above)")
    print(f"Next: {PROG} " + (f"score-arc --root {rec.root} --film {args.film} --write-specs, then {PROG} " if not args.write_specs else "")
          + f"{how} --root {rec.root} --film {args.film} --spec specs/<scene>.music.json for each scene")
    return 0


def cmd_choose(args):
    """The pick judge: a blind request for root's reviewers, then --apply records the decision (eav/choose_run.py)."""
    from . import choose_run   # imported here only: choose_run (and choose_apply) import this module inside functions
    try:
        return choose_run.run(args)
    except choose_run.ChooseStop as e:   # raised as this module's own Stop, so main() catches it also as `python -m`
        raise Stop(str(e), e.next_action, e.code) from e


def cmd_retro(args):
    """What happened to root's autonomous picks afterwards: outcome rows into learning/ledger.jsonl (eav/learn_ledger.py)."""
    from . import learn_ledger   # imported here only, like cmd_choose
    try:
        return learn_ledger.run(args.root, args.film)
    except learn_ledger.LedgerError as e:
        raise Stop(str(e), e.next_action) from e


def cmd_evolve(args):
    """The bounded, resumable build -> critique -> retro -> tune driver (eav/evolve.py); it spends nothing and approves nothing."""
    from . import evolve   # imported here only, like cmd_retro
    try:
        return evolve.run(args.root, args.film, args.max_rounds)
    except (ValueError, OSError) as e:   # a bad --max-rounds, no record.json, an unreadable file: a STOP, never a traceback
        raise Stop(f"evolve: {type(e).__name__}: {e}", f"fix what it names, then {PROG} evolve --root {args.root} --film {args.film}") from e


def cmd_claims(args):
    """The claims ledger gate (eav/claims.py): every on-screen date, number, quotation and label of the film's approved shot
    plans has a verbatim, correctly hedged cite in the pinned chapter text, and (with a series manifest: --manifest, else
    <root>/manifest.json when present) that text is film N's chapter of the manuscript. Reads only; writes nothing,
    approves nothing."""
    from . import claims   # imported here only, like cmd_evolve
    rec = _record(args.root)
    film_dir = rec.root / "film" / _film_target(args.film)
    ledger = film_dir / "claims.json"
    if not ledger.is_file():
        raise Stop(f"no claims ledger at {ledger}", "Write it (schema eav.claims/1, references/series-build.md) and rerun")
    doc = _json(ledger)
    if not isinstance(doc, dict):
        raise Stop(f"{ledger} is not a JSON object", "Fix the ledger and rerun")
    src = doc.get("source") if isinstance(doc.get("source"), dict) else {}
    chapter = Path(str(src.get("path") or ""))
    chapter = chapter if chapter.is_absolute() else rec.root / chapter
    if not src.get("path") or not chapter.is_file():
        raise Stop(f"the ledger's source {src.get('path')!r} is not a readable chapter text", "Pin the chapter text under the title and set source.path")
    try:
        scenes = [sc["scene_id"] for sc in _plan(rec)["plan"]["films"][args.film - 1]["scenes"]]
    except (IndexError, KeyError, TypeError):
        raise Stop(f"film {args.film} is not in plan.json", f"{PROG} status --root {rec.root}") from None
    plans, problems = claims.load_plans(film_dir, scenes)
    if doc.get("film") != args.film:
        problems.append(f"claims: the ledger is for film {doc.get('film')!r}, not {args.film}")
    problems += claims.check(doc, chapter.read_bytes().decode("utf-8"), plans)   # bytes: a CRLF file hashes as it is on disk
    manifest = Path(args.manifest) if args.manifest else rec.root / "manifest.json"
    if args.manifest or manifest.is_file():   # a named manifest must be usable; the default only when it is there
        try:
            problems += claims.manifest_problems(doc, json.loads(manifest.read_text(encoding="utf-8")), args.film)
        except (OSError, ValueError) as e:
            problems.append(f"manifest: no usable series manifest at {manifest} ({type(e).__name__})")
    else:
        print("claims: no manifest.json; the release pack will hold until the source is bound")
    for line in claims.l12_advice(plans, doc.get("people") if isinstance(doc.get("people"), list) else []):
        print(line)
    for line in problems:
        print(line)
    if problems:
        raise Stop(f"{len(problems)} claims problem(s) in {ledger}", f"Fix the ledger or the shot plan, then {PROG} claims --root {rec.root} --film {args.film}", code=5)
    print(f"claims ledger ok: {len(doc.get('claims') or [])} claim(s), {len(plans)} shot plan(s)")


def cmd_series_pack(args):
    """The release pack with the legal and sensitivity hold (eav/seriespack.py): reads the film's claims, faceless-still
    verdicts (bound to the current picks' sha256), the owner's sensitivity and clearance files; writes film-NN/release-pack.json. `held` or
    `ready_for_owner_review` only: it approves, publishes and schedules nothing. Exit 0 only when ready for the owner's
    review; exit 5 when held (like the claims gate), so an exit-code gate never reads a hold as success."""
    from . import seriespack   # imported here only, like cmd_claims
    rec = _record(args.root)
    try:
        pack = seriespack.build(rec.root, args.film, clearance_path=args.clearance, sensitivity_path=args.sensitivity)
    except (ValueError, OSError) as e:
        raise Stop(f"series-pack: {e}", f"{PROG} status --root {rec.root}") from e
    print(f"release pack for film {args.film}: {pack['status']}")
    for line in pack["reasons"] + pack["notes"]:
        print(f"  {line}")
    out = rec.root / "film" / _film_target(args.film) / "release-pack.json"
    print(f"wrote {out}")
    if pack["status"] != seriespack.STATUS_READY:
        raise Stop(f"film {args.film} is held: {len(pack['reasons'])} reason(s) in {out}",
                   f"Clear what the reasons name, then {PROG} series-pack --root {rec.root} --film {args.film}", code=5)


def cmd_make(args):
    from . import make   # make imports this module
    return make.cmd_make(args)


def cmd_lang_root(args):
    """The derived language's child title root: text from the export's translations only, never a translation."""
    from . import langtext
    return langtext.build_child(args.root, args.lang)


def cmd_series_scaffold(args):
    """A book manuscript to a series scaffold (eav/bookseries.py): outline.md, one verbatim, cited episodes/NN.md per
    chapter, chapters/NN.txt and manifest.json (the chapter texts' and the manuscript's sha256). Writes text only; the reviewer's factcheck.json and the owner's sign-off are never written here. With --verify
    DIR it writes nothing and runs the strict verbatim check on every episode file of DIR."""
    from . import bookseries   # imported here only, like cmd_claims
    ms = Path(args.manuscript)
    try:
        text = ms.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise Stop(f"manuscript {ms} is unreadable: {e}", "Give a UTF-8 text or Markdown file") from e
    chapters = bookseries.split_chapters(text, args.heading_re)
    for ch in chapters:
        paras, chars = bookseries.chapter_stats(ch)
        title = ch.title if len(ch.title) <= 60 else ch.title[:60]
        print(f"chapter {ch.n}  {title}  {paras} paragraphs  {chars} chars")
    if args.expect is not None and len(chapters) != args.expect:
        raise ValueError(f"expected {args.expect} chapters, found {len(chapters)} (see the table above); fix --heading-re or "
                         "the manuscript, then rerun")
    if args.verify:
        problems = bookseries.verify_episodes(chapters, args.verify)
        for p in problems:
            print(p)
        if problems:
            print(f"Next: fix the {len(problems)} problem(s) above in the episode scripts, then rerun --verify")
            return 2
        print(f"verified {sum(1 for f in Path(args.verify).iterdir() if f.suffix == '.md')} episode(s) against the manuscript")
        return 0
    missing = [f for f in ("title", "language", "source_ref", "out") if not getattr(args, f)]
    if missing:
        raise Stop("series-scaffold needs " + ", ".join("--" + m.replace("_", "-") for m in missing) + " (or --verify DIR)",
                   "Give the missing options and rerun")
    story = None
    if args.story:
        try:
            raw = json.loads(Path(args.story).read_text(encoding="utf-8"))
            story = {int(k): v for k, v in raw.items()}
        except (OSError, UnicodeDecodeError, ValueError, AttributeError) as e:
            raise Stop(f"story file {args.story} must be JSON like {{\"1\": [\"line\", ...]}}: {e}",
                       "Fix the story file and rerun") from e
        if not all(isinstance(v, list) for v in story.values()):
            raise Stop(f"story file {args.story}: every chapter maps to a list of lines", "Fix the story file and rerun")
    res = bookseries.scaffold(chapters, args.out, title=args.title, language=args.language, source_ref=args.source_ref,
                              story=story, only=set(args.only) if args.only else None,
                              manuscript_sha256=hashlib.sha256(ms.read_bytes()).hexdigest())   # the file's bytes, as read
    print(f"series scaffold written: {res['outline']}")
    print(f"manifest: {res['manifest']} (chapters/NN.txt and their sha256; a claims ledger's source.path names "
          "chapters/NN.txt of its film and pins that sha256)")
    print("Copy the manifest, the outline, the chapter texts and the scripts into the title root (the folder claims and series-pack "
          "read; the clearance is bound to the film's episodes/NN.md bytes and the production record to the outline and scripts): "
          f"cp -r {Path(res['manifest'])} {Path(res['outline'])} {Path(args.out) / 'chapters'} {Path(args.out) / 'episodes'} <title root>/")
    print("episodes: " + ", ".join(str(n) for n in res["episodes"]))
    print(f"Next: read the scripts, then the reviewer writes factcheck.json beside {Path(res['outline']).name} and the owner signs "
          f"the scripts off ({PROG} source ... --series); {PROG} series-scaffold --manuscript ... --verify {Path(args.out) / 'episodes'} "
          "re-checks them against the book")


def cmd_sound_cues(args):
    """Narration-timed foley, ambience and the peak rest for one scene: writes the fx.json that `cue --fx` takes."""
    argv = ["--words", args.words, "--library", args.library, "--seconds", str(args.seconds), "--out", args.out]
    for flag, val in (("--lang", args.lang), ("--lexicon", args.lexicon), ("--base-bed", args.base_bed)):
        if val:
            argv += [flag, val]
    rc = soundcues.main(argv)
    print(f"Next: {PROG} cue --root <title root> --film <n> --scene <scene id> --stems <music job id> --fx {args.out} "
          "(read the report: every sound is the owner's licensed library, each lands on its word's onset)")
    return rc


SELF_NEXT = ("init-original", "sound-cues", "make", "make-quote", "make-confirm", "make-review", "promo", "packaging", "packaging-pick", "retention", "identity-film",
             "benchmark", "season", "analytics", "critique", "critique-loop", "choose", "retro", "evolve",
             "modal-inputs", "media-push", "media-pull", "media-check", "schedule", "motion-samples")   # these print their own single Next: line (main adds none)

ACCEPTANCE_PREFIXES = ("prove-", "measure-", "source-compare", "ref-compare")   # acceptance records sit beside the film route: its Next: line is not theirs

COMMANDS = {"make": cmd_make, "init": cmd_init, "init-original": lambda a: _growth("originaltitle", "cmd", a), "plan": cmd_plan, "rebase-source": cmd_rebase_source, "job": cmd_job,
            "audition": cmd_audition, "import": cmd_import,
            "import-take": cmd_import_take, "split-passages": cmd_split_passages,
            "split-takes": eleven.cmd_split_takes, "eleven": eleven.cmd_eleven, "provider-spend": lambda a: _growth("provider_spend", "cmd", a),
            "gemini-review": lambda a: _growth("gemini_review", "cmd", a),
            "intelligence-check": lambda a: _growth("intelligence", "cmd_check", a),
            "intelligence-query": lambda a: _growth("intelligence", "cmd_query", a),
            "audio-check": lambda a: _growth("audiocheck", "cmd", a),
            "release-gate": lambda a: _growth("releasegate", "cmd", a),
            "bench-plan": lambda a: _growth("benchplan", "cmd", a),
            "lang-root": cmd_lang_root,
            "supersede": cmd_supersede, "close": cmd_close, "pick": cmd_pick, "hold": cmd_hold, "touchup": cmd_touchup, "clip-touchup": cmd_clip_touchup, "glide": cmd_glide, "retime": cmd_retime, "voicecheck": cmd_voicecheck, "motiongate": cmd_motiongate, "facegate": cmd_facegate, "edgegate": cmd_edgegate, "calibrate": cmd_calibrate, "fetch-models": cmd_fetch_models, "lookbook-check": cmd_lookbook_check, "cost-report": cmd_cost_report,
            "cue": cmd_cue, "sound-cues": cmd_sound_cues, "plan-shots": cmd_plan_shots, "heard": cmd_heard, "owner-sitting": cmd_owner_sitting, "scene-timing": cmd_scene_timing, "episodes": cmd_episodes, "shot-score": cmd_shot_score,
            "scene-voice": cmd_scene_voice, "film-estimate": cmd_film_estimate, "make-quote": cmd_make_quote, "make-confirm": cmd_make_confirm, "make-review": cmd_make_review, "promo": cmd_promo, "score-arc": cmd_score_arc,
            "exchange-stage": cmd_exchange_stage, "exchange-collect": cmd_exchange_collect,
            "modal-reconcile": cmd_modal_reconcile, "plan-month": cmd_plan_month,
            "retouch": cmd_retouch, "retouch-undo": cmd_retouch_undo,
            "supersede": cmd_supersede, "close": cmd_close, "retire": cmd_retire,
            "modal-run": cmd_modal_run, "modal-settle": cmd_modal_settle,
            "modal-request": cmd_modal_request, "section-s-void": cmd_section_s_void, "r2-upload": cmd_r2_upload,
            "modal-fetch": cmd_modal_fetch, "r2-probe": cmd_r2_probe, "modal-replay": cmd_modal_replay,
            "modal-inputs": cmd_modal_inputs,
            "media-push": lambda a: _growth("mediastore", "cmd_media_push", a),
            "media-pull": lambda a: _growth("mediastore", "cmd_media_pull", a),
            "media-check": lambda a: _growth("mediastore", "cmd_media_check", a),
            "film": cmd_film, "reel": cmd_reel, "qc": cmd_qc, "status": cmd_status,
            "bundle-audio": cmd_bundle_audio,
            "bundle-film": cmd_bundle_film, "adopt": cmd_adopt, "import-hosted": cmd_import_hosted, "import-sketch": cmd_import_sketch, "preview": cmd_preview, "social": cmd_social,
            "score": cmd_score, "film-score": cmd_film_score, "review": cmd_review,
            "still-review": cmd_still_review,
            "orchestrate": cmd_orchestrate,
            "packaging": lambda a: _growth("packaging", "cmd_packaging", a),
            "packaging-pick": lambda a: _growth("packaging", "cmd_packaging_pick", a),
            "retention": lambda a: _growth("retention", "cmd_retention", a),
            "identity-film": lambda a: _growth("identityfilm", "cmd_identity_film", a),
            "benchmark": lambda a: _growth("benchmark", "cmd_benchmark", a),
            "season": lambda a: _growth("season", "cmd_season", a),
            "analytics": lambda a: _growth("analytics", "cmd_analytics", a),
            "critique": lambda a: _growth("critique", "cmd_critique", a),
            "critique-loop": lambda a: _growth("critique", "cmd_critique", a),
            "choose": cmd_choose, "retro": cmd_retro, "evolve": cmd_evolve, "claims": cmd_claims,
            "series-pack": cmd_series_pack, "series-scaffold": cmd_series_scaffold}


def _growth(module, name, args):
    """The growth engine commands (packaging, retention, benchmark, season, analytics): pure planners and checks that
    write only under make/ and never post, publish, spend or call a provider."""
    import importlib
    return getattr(importlib.import_module(f"eav.{module}"), name)(args)


def _parser():
    p = argparse.ArgumentParser(prog=PROG, description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, **kw):
        s = sub.add_parser(name, **kw)
        s.add_argument("--root", required=True)
        s.add_argument("--ledger", help="init pins it in record.json; later commands refuse any other")
        return s

    s = add("init")
    s.add_argument("source")
    s.add_argument("--slug")
    s.add_argument("--title-caps", help="the owner's title-caps.json to pin (default: the one beside the ledger, "
                                        "else the nearest one above it)")
    s.add_argument("--pipeline", choices=PIPELINES, default=PIPELINE_DEFAULT,
                   help="reference-v1 (default: references/model-policy.json and references/reference-pipeline.md) or "
                        "legacy (no pipeline key: the FLUX/Wan pipeline of the titles made before 14 Dec 2026)")
    add("plan").add_argument("--wpm", type=float, default=120)
    s = sub.add_parser("sound-cues", help="propose narration-timed foley, ambience and the peak rest for one scene from its "
                                          "word timings and the licensed sound library (writes the fx.json `cue --fx` takes)")
    s.add_argument("--words", required=True, help="the scene's word timings: JSON list of {t,start,end}")
    s.add_argument("--library", required=True, help="the sound directory (with licences.json)")
    s.add_argument("--seconds", type=float, required=True, help="the scene's length")
    s.add_argument("--lang", choices=("en", "bn"))
    s.add_argument("--lexicon")
    s.add_argument("--base-bed", help="library file for a quiet bed under the whole scene")
    s.add_argument("--out", required=True)
    s = sub.add_parser("lang-root", help="a derived language's labelled child title root <root>/langs/<lang>/ from the "
                                         "export's translations[lang] text; never translates, never overwrites")
    s.add_argument("--root", required=True)
    s.add_argument("--lang", required=True)
    s = add("rebase-source")
    s.add_argument("source", help="the corrected export of the same edition")
    s.add_argument("--reason", required=True, help="why the text was corrected (owner approval)")
    s.add_argument("--against", help="a saved copy (text or HTML) of the real source text; needed when the revision "
                                     "changes a word: every changed reading must stand in it")
    s.add_argument("--against-name", help="which printing or transcription --against is (title, year, where read)")
    s.add_argument("--against-url", help="where --against was read, for the record")
    s = add("job")
    s.add_argument("kind", choices=colab_jobs.KINDS)
    s.add_argument("--rates", required=True)
    s.add_argument("--spec")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--film", type=int, default=1)
    g.add_argument("--refs", action="store_true",
                   help="edit only: fix near-miss reference sheet or plate candidates (target refs; keys anchor-*/plate-*)")
    s.add_argument("--reel", type=int)
    s.add_argument("--clause", help="optional appended voice clause, <= 12 words")
    s.add_argument("--expressive", action="store_true",
                   help="narration: storyteller style (grouping, emotion direction, varied pauses)")
    s.add_argument("--directions", help="narration with --expressive: {unit_key: {emotion, clause}}")
    s.add_argument("--voice", help="narration: an OWNER_SELECTED storyteller preset_key")
    s.add_argument("--audition", help="narration: audition.json (3 passages x candidate presets)")
    s.add_argument("--list-units", action="store_true",
                   help="narration: print the unit keys and texts this job would use; build nothing")
    s.add_argument("--job-id")
    s.add_argument("--local", action="store_true",
                   help="music: compose the scene's stems from the CC0 VCSL samples in-process (0 CU, 0 US$, no ledger "
                        "row); --spec {\"scene\", \"seconds\", \"arc\"}; then import as usual")
    s.add_argument("--film-wide", action="store_true",
                   help="stills or film_clips: ONE job for the whole film, composed from every scene's "
                        "specs/<scene>.<kind>.json (needs --job-id <slug>-<kind>-fNN; a spec with \"scenes\" "
                        "does the same without this flag)")
    s.add_argument("--candidates", type=int, choices=(1, 2, 3),
                   help="stills: candidates per shot for every item (the title's stills_candidates; orchestrate "
                        "passes it)")
    s.add_argument("--within-reserve", metavar="ESTIMATE_SHA256",
                   help="orchestrate's automatic film-level fix job (<slug>-<kind>-fNN-rN): build it only if the owner "
                        "decided that estimate (film_estimate/owner_decided) and the job's whole forecast fits the "
                        "recorded 25 %% reserve less what the film's other fix jobs used; refused (exit 3) otherwise")
    s.add_argument("--redo-units", metavar="JOB_ID:UNIT_KEY[,UNIT_KEY...]",
                   help="narration only: redo just those units of an imported film narration job "
                        "(a chunk id for a chunked job) as <job_id>-u<k>, with its own settings; on "
                        "import each take that passes the truncation check replaces the unit's take")
    s.add_argument("--replace-chunk", help="a closed or superseded chunk id: rebuild only its items "
                   "as <chunk id>-r<k>; the group's other chunks are kept")
    s.add_argument("--resume", metavar="JOB_ID",
                   help="film_clips: reserve and write a resume session for a job its hard stop cut short")
    s.add_argument("--from", dest="source",
                   help="with --resume: the partial download (done.json and the finished clips) to skip")
    s = add("import-take", help="file an ElevenLabs narration job from one take per scene")
    s.add_argument("target", help="film-NN or reel-N")
    s.add_argument("--scripts", required=True, help="folder of <scene_id>.txt tagged scripts")
    s.add_argument("--audio", required=True, help="folder of <scene_id>.mp3 takes")
    s.add_argument("--engine", required=True)
    s.add_argument("--model", required=True)
    s.add_argument("--voice-id", help="the ElevenLabs voice id (not with --manifest: the takes plan names each voice)")
    s.add_argument("--voice-name")
    s.add_argument("--credits", type=float, help="credits the generations used (not with --manifest: the ledger's)")
    s.add_argument("--job-id")
    s.add_argument("--manifest", metavar="TAKES_PLAN",
                   help="ElevenLabs takes-plan.json (split-takes): import one take per same-voice run as a take "
                        "manifest v2 (several voices, per-voice voicecheck), credits from --eleven-ledger")
    s.add_argument("--eleven-ledger", help="with --manifest: the ElevenLabs credit ledger (eleven settle)")
    s.add_argument("--redo-of", metavar="JOB_ID",
                   help="with --manifest: the imported v2 job whose redone takes this run files, as <job>-u<k>")
    s.add_argument("--cps", type=float, default=passages.CPS_BN,
                   help="Eleven v4 passages: characters per second of narration, for each passage's expected "
                        f"duration (default {passages.CPS_BN:g}, an estimate; use the rate of the first real takes)")
    s.add_argument("--scene", help="Eleven v4 passages: import only this scene id (default: every scene whose "
                                   "<scene>-p01.txt is present)")
    s.add_argument("--profile", help="Eleven v4 passages: saved voicecheck-profile.json (default: the title's "
                                     "saved one under film/film-NN/voice/passages, else measured and saved)")
    s.add_argument("--transcripts", help="Eleven v4 passages: transcripts.json from the Colab words cell, keyed by "
                                         "<passage id>: turns on the Whisper word check (else recorded as not run)")
    s.add_argument("--no-retime", action="store_true",
                   help="Eleven v4 passages: the takes are already retimed (an owner-endorsed take): import them with "
                        "their pauses as they are; recorded in the passage manifest and the passages_checked event")
    s.add_argument("--accept", action="append", metavar="PID=reason",
                   help="Eleven v4 passages: join this passage despite its voicecheck failures (repeatable; the "
                        "reason is recorded in the passage manifest and the passages_checked event)")
    s = add("split-passages", help="write the untagged passage scripts of a film (Eleven v4)")
    s.add_argument("target", help="film-NN")
    s.add_argument("--out", required=True, help="folder for <scene_id>-p<NN>.txt")
    s.add_argument("--cps", type=float, default=passages.CPS_BN, help="characters per second used to size passages")
    s = add("split-takes", help="ElevenLabs: write the untagged take scripts and takes-plan.json of a film "
                                "(one take per same-voice run), or --assign-voices")
    s.add_argument("target", nargs="?", help="film-NN")
    s.add_argument("--out", help="an empty folder for <take_id>.txt, frames/ and takes-plan.json")
    s.add_argument("--min-s", type=float, default=eleven.MIN_S, help="narrator take length, seconds")
    s.add_argument("--max-s", type=float, default=eleven.MAX_S, help="narrator take length, seconds")
    s.add_argument("--cps", type=float, default=None,
                   help="characters per second (default: the narrator's measured rate in voices-elevenlabs.json "
                        "for the title's language)")
    s.add_argument("--assign-voices", action="store_true", help="write specs/cast-voices.json once (design 5.2)")
    s.add_argument("--title", help="the spoken title, exactly (default: the source's title)")
    s.add_argument("--author", help="the spoken author, exactly (required when the source names none)")
    s.add_argument("--closing", help="the spoken closing words, exactly (required; never defaulted)")
    from . import provider_spend
    sp = sub.add_parser("provider-spend", help="hosted-provider spend ledger (Gemini, Runway, Runpod): reserve the "
                                              "worst case before a billable call, settle or release after; status")
    spsub = sp.add_subparsers(dest="spend_command", required=True)

    def spend(name, help):
        s = spsub.add_parser(name, help=help)
        s.add_argument("--ledger", default=str(provider_spend.DEFAULT_LEDGER))
        s.add_argument("--policy", default=str(provider_spend.DEFAULT_POLICY))
        return s
    s = spend("reserve", "reserve one attempt's worst case (refused: exit 1, nothing written)")
    for flag in ("provider", "project", "request-id", "model", "model-version", "candidate-sha256", "source-sha256"):
        s.add_argument(f"--{flag}", required=True)
    s.add_argument("--attempt", type=int, default=1)
    s.add_argument("--request", required=True, help='JSON: {"input_tokens": {...}, "max_output_tokens": n, ...} '
                                                    'or {"units": "..."}')
    s.add_argument("--readiness", help="the provider's readiness receipt (default: beside the ledger)")
    s.add_argument("--purpose", choices=provider_spend.PURPOSES, default="work",
                   help="smoke: the policy's owner-authorised smoke allowance (default work: the full gate)")
    s = spend("settle", "record an attempt's usage and/or displayed bill (outcome unknown keeps the worst case)")
    s.add_argument("--key", required=True)
    s.add_argument("--outcome", required=True, choices=provider_spend.OUTCOMES)
    s.add_argument("--usage", help="JSON usage object")
    s.add_argument("--gemini-usage-metadata", help="JSON usageMetadata from a Gemini response")
    s.add_argument("--grounding-requests", type=int, default=0)
    s.add_argument("--billed-usd")
    s = spend("release", "free an attempt that was never sent")
    s.add_argument("--key", required=True)
    s.add_argument("--reason", required=True)
    spend("status", "totals, open and unreconciled attempts, readiness, and the ledger's limitation")
    s = spend("month", "record the provider's displayed spend outside this ledger (billing baseline) for a UTC month")
    for flag in ("provider", "project", "month", "baseline-usd", "read-at", "source"):
        s.add_argument(f"--{flag}", required=True)
    from . import gemini_review
    gemini_review.add_parsers(sub)
    from . import benchplan
    benchplan.add_parsers(sub)
    from . import audiocheck
    audiocheck.add_parsers(sub)
    from . import releasegate
    releasegate.add_parsers(sub)
    from . import originaltitle
    originaltitle.add_parsers(sub)
    e = sub.add_parser("eleven", help="the ElevenLabs credit ledger: reserve before, settle after, status")
    esub = e.add_subparsers(dest="eleven_command", required=True)
    r = esub.add_parser("reserve", help="reserve one ledger row per tagged script not yet generated")
    r.add_argument("--ledger", required=True)
    r.add_argument("--plan", required=True, help="takes-plan.json from split-takes")
    r.add_argument("--scripts", required=True, help="folder of the tagged <take_id>.txt (and frames/)")
    r.add_argument("--remaining", type=int, required=True, help="account remaining credits (account_get_usage)")
    r.add_argument("--rates", required=True, help="rates.json: elevenlabs_monthly_credits is the plan's monthly credits")
    r.add_argument("--redo", action="append", metavar="TAKE_ID=reason", help="voicecheck codes or owner:<note>")
    r.add_argument("--owner-round", action="append", metavar="TAKE_ID=owner's words",
                   help="one take past the three-take cap for TAKE_ID, only with the owner's own words approving it "
                        "after listening (recorded on the ledger row as owner_round)")
    r.add_argument("--explain", help="why a batch settled more than 2%% off its billed characters")
    r.add_argument("--reset-confirmed", action="store_true",
                   help="--remaining is above what the last settle left because the monthly credits reset")
    r.add_argument("--order", metavar="ORDER.json",
                   help="a narration order make wrote (make/narration/order-NNN.json): the batch must stay inside it "
                        "(its takes, rounds, redo reasons and max_credits); with it --redo may be left out")
    r.add_argument("--spoken-forms", metavar="SPOKEN.json",
                   help="the title's specs/spoken-forms.json: a take it names is billed and keyed on the text sent "
                        "(its spoken forms applied; eav.spoken), the tagged script keeps the book's words")
    r.add_argument("--lang", help="also apply the global spoken forms of this language (references/spoken-forms-<lang>"
                                  ".json, opt-in); eleven spoken takes the same --lang")
    r = esub.add_parser("spoken", help="print the exact text to send to ElevenLabs for a take (its spoken forms applied)")
    r.add_argument("--spoken-forms", required=True, metavar="SPOKEN.json")
    r.add_argument("--scripts", required=True, help="folder of the tagged <take_id>.txt")
    r.add_argument("--take", required=True)
    r.add_argument("--lang", help="also apply the global spoken forms of this language (as reserve --lang did)")
    r.add_argument("--out", help="also write the text to this file (outside the scripts folder)")
    for name, what in (("issue", "mark a reservation issued, immediately before its ElevenLabs call"),
                       ("release", "release an open reservation, with --reason"),
                       ("settle", "mark an open take generated with the credits billed")):
        r = esub.add_parser(name, help=what)
        r.add_argument("--ledger", required=True)
        r.add_argument("--take", required=True)
        r.add_argument("--script", help="the tagged script file sent (hashed as sent: outer whitespace stripped)")
        r.add_argument("--script-sha256", help="or that hash, as reserve printed it")
        r.add_argument("--key", help="the ledger key, to match it too")
        r.add_argument("--job-draft", help="when the take is reserved for more than one job draft")
    r = esub.choices["release"]
    r.add_argument("--reason", help="why (for an issued take: what ElevenLabs history shows)")
    r = esub.choices["settle"]
    r.add_argument("--generation-id", required=True)
    r.add_argument("--flow-id", required=True)
    r.add_argument("--session-id", required=True)
    r.add_argument("--credits", type=float, required=True)
    r.add_argument("--usage-after", type=float, required=True)
    esub.add_parser("status", help="open reservations, settled credits, blocked batches").add_argument(
        "--ledger", required=True)
    s = add("audition")
    s.add_argument("--rates", required=True)
    s.add_argument("--from", dest="source", help="the title (a sibling title root's slug) or the "
                   "cast.json whose story supplies the 3 passages (default: this root's own cast)")
    s.add_argument("--job-id", help="a fresh take of the same passages (default audition-<hash>)")
    s.add_argument("--style-audition", action="store_true",
                   help="the expressive layer instead: 4 of the cast story's own lines (calm "
                   "narration, a sad/fear narration line, two character lines with different "
                   "emotions) in the chosen voices with their composed descriptions, as job "
                   "style-audition-<hash>")
    s = add("import")
    s.add_argument("job_id")
    s.add_argument("--from", dest="source", required=True)
    s.add_argument("--units", type=float, help="the CU Colab shows; for a job run with modal-run: "
                   "only the CU of any Colab run after the move (optional, default 0)")
    s.add_argument("--archive-sha256")
    s = add("exchange-stage")
    s.add_argument("job_id")
    s.add_argument("--signed", help="file with the two JSON lines presign_colab_exchange printed")
    s.add_argument("--account", help="Cloudflare account id (else $EAV_R2_ACCOUNT)")
    s.add_argument("--bucket", help="private R2 bucket (else $EAV_R2_BUCKET)")
    s = add("exchange-collect")
    s.add_argument("job_id")
    s.add_argument("--units", type=float, required=True, help="the CU Colab shows the run used")
    s.add_argument("--account", help="Cloudflare account id (else $EAV_R2_ACCOUNT)")
    s.add_argument("--bucket", help="private R2 bucket (else $EAV_R2_BUCKET)")
    s = add("modal-reconcile", help="record the month's real Modal bill (the US$ Modal's usage page shows)")
    s.add_argument("--usd", type=float, required=True, help="the month's Modal bill so far, from Modal's usage page")
    s.add_argument("--month", required=True, help="YYYY-MM")
    s.add_argument("--rates", help="rates.json, to show the month cap (modal_month_cap_usd)")
    s = sub.add_parser("plan-month", help="the month's Modal and ElevenLabs headroom and the film-tier pause (read-only)")
    s.add_argument("--month", required=True, help="YYYY-MM")
    s.add_argument("--rates", required=True, help="rates.json; the ledgers are read from its folder unless given")
    s.add_argument("--ledger", help="the shared allowance ledger (default: allowance-ledger.json beside rates.json)")
    s.add_argument("--eleven-ledger", help="the ElevenLabs ledger (default: elevenlabs-ledger.json beside rates.json)")
    s.add_argument("--demand", help="the JSON of `manage.py demand_gate --json`; qualified titles are listed")
    s.add_argument("--pick", action="append", help="a title slug to check (repeatable)")
    s.add_argument("--forecast", action="append", help="SLUG=US$ from that title's film-estimate (repeatable)")
    s.add_argument("--today", help="YYYY-MM-DD (default: today, UTC)")
    s.add_argument("--json", action="store_true")
    s = add("modal-run")
    s.add_argument("job_id")
    s.add_argument("--download", help="where the job folder lands (default <root>/modal-downloads)")
    s.add_argument("--dry-run", action="store_true", help="check and print the remote plan and forecast; run nothing")
    s.add_argument("--colab-units", type=float, help="required for a run: the CU Colab already showed "
                   "for this job (0 if it never ran there); they stay on the Colab caps")
    s.add_argument("--request", action="store_true", help="the modal-jobs workflow: run the job's "
                   "request file, reusing its pending row and --colab-units")
    s.add_argument("--rates", help="rates.json with the Modal caps (default: the rates.json beside the ledger)")
    s = add("modal-request")
    s.add_argument("job_id")
    s.add_argument("--colab-units", type=float, help="required: as on modal-run, the CU Colab already "
                   "showed for this job (0 if it never ran there); at most its CU reservation")
    s.add_argument("--abandon", action="store_true", help="refuse a running request that never "
                   "reached Modal (no modal_contacted_at): release its row, restore the reservation")
    s.add_argument("--reason", help="with --abandon: why the run never reached Modal")
    s.add_argument("--rates", help="rates.json with the Modal caps (default: the rates.json beside the ledger)")
    s.add_argument("--backend", choices=modal_requests.BACKENDS, default="modal",
                   help="the GPU host: modal (the modal-jobs workflow) or runpod (the runpod-jobs workflow; "
                        "references/runpod-route.md); same caps, ledger rows and R2 exchange")
    s = add("section-s-void")
    s.add_argument("job_id")
    s.add_argument("--outcome", help="the allocation outcome file the client wrote, relative to the title root "
                   "(default jobs/<job_id>/section-s-allocation-outcome.json)")
    s = add("r2-upload")
    s.add_argument("job_id")
    s.add_argument("--from", dest="source", required=True, help="the downloaded job folder")
    s = add("r2-probe")
    s.add_argument("job_id")
    s = add("modal-inputs")
    s.add_argument("job_id")
    from . import mediastore
    mediastore.add_parsers(add)
    s = add("modal-replay")
    s.add_argument("job_id")
    s.add_argument("--saved", required=True, help="folder with this run's request.json and ledger.json")
    s = add("modal-fetch")
    s.add_argument("job_id")
    s.add_argument("--into", help="where the job folder lands (default <root>/.downloads/<job_id>)")
    s = add("modal-settle")
    s.add_argument("job_id")
    s.add_argument("--usd", type=float, required=True, help="the amount the Modal dashboard billed")
    s.add_argument("--run", help="the run_id of the row to reconcile (a pending or finished row)")
    s = add("supersede")
    s.add_argument("job_id")
    s.add_argument("--reason", required=True)
    s.add_argument("--group", action="store_true",
                   help="a chunk (or group id): supersede every never-run chunk of its group together")
    s = add("close")
    s.add_argument("job_id")
    s.add_argument("--units", type=float, help="the CU Colab shows the run used; for a job run with "
                   "modal-run: only the CU of any Colab run after the move (optional, default 0)")
    s.add_argument("--reason", required=True)
    s = add("pick", help="choose one candidate per redone still after review")
    s.add_argument("--job", required=True,
                   help="the imported stills, retouch, touchup or edit job with <key>--cN candidates")
    s.add_argument("--choices", required=True, help='JSON file {"<key>": <candidate number>, ...}')
    s.add_argument("--override", action="append", metavar="KEY=reason",
                   help="pick a candidate whose gate needs review after gate-calibration.json exists (repeatable; "
                   "the reason is recorded in the pick and its event)")
    s.add_argument("--override-fail", action="append", metavar="KEY=reason",
                   help="pick a candidate whose gate is a certain fail (repeatable; the reason is recorded)")
    s.add_argument("--override-ref-paste", action="append", metavar="KEY=reason",
                   help="pick an edit candidate the import check flagged as a reference paste, after a person looked "
                        "at it (repeatable; the reason is recorded in the pick)")
    s = add("import-hosted", help="import vidIQ hosted clips (MiniMax H3 768p, Veo 3.1 Lite/Fast 720p) for the hosted shots of "
                                  "one scene's approved plan, by hash, with recorded terms, credit caps and the Wan gates; 0 CU")
    s.add_argument("--spec", required=True, help=f"hosted.json {{\"schema\": \"{hosted.SPEC_SCHEMA}\", \"scene\", \"clips\": "
                    "[{shot, provider, model, resolution, prompt, start_still_sha256, job_id, credits, file, sha256, "
                    "retrieved_at}]}")
    s = add("import-sketch", help="import pencil-portrait clips (scripts/sketch_reveal.py --photo, from a CC0 or public-domain "
                                  "photograph) for the sketch shots of one scene's approved plan, by hash; no gates; 0 CU")
    s.add_argument("--spec", required=True, help=f"sketch.json {{\"schema\": \"{sketch.SPEC_SCHEMA}\", \"scene\", \"clips\": "
                    "[{shot, person, photo: {title, author, source_url, licence, retrieved_at, sha256}, label, seed, file, "
                    "sha256}]}")
    s = add("adopt", help="bind already-imported media (stills, Wan takes, depth maps, music) to one scene's approved "
                          "shots, verified by sha256, with recorded picks, licences and provenance; 0 CU")
    s.add_argument("--spec", required=True, help='adopt.json {"scene", "sources", "stills", "clips", "depth", "music"}')
    s.add_argument("--scene", help="the scene adopt.json binds (checked against its \"scene\")")
    s = add("hold", help="show the nearest approved still of the scene for shots with none yet")
    s.add_argument("--film", type=int, default=1)
    s.add_argument("--keys", help="comma-separated held still keys, e.g. f01s007-4,f01s007-5")
    s.add_argument("--clear", action="store_true", help="remove all holds of the film")
    s = add("clip-touchup", help="remove a small fixed defect from imported Wan clips into new clips (local)")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--spec", required=True, help='{"scene", "items": [{"key", "reason", "source": {"job", "file"}, '
                                                 '"mask", "fill", "mode"}]} (eav/cliptouch.py)')
    s.add_argument("--job-id", required=True)
    s = add("touchup", help="repaint small defects in hand-placed boxes of imported stills or a take's frame (local)")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--film", type=int)
    g.add_argument("--refs", action="store_true",
                   help="fix a near-miss reference sheet or plate candidate (keys anchor-*/plate-*; ops may heal)")
    s.add_argument("--spec", required=True, help='{"scene", "items": [{"key", "source": {"job", "file"[, "frame"]}, '
                                                 '"ops"}]}')
    s.add_argument("--job-id", required=True)
    s = sub.add_parser("glide", help="layered depth camera glide of one still (standalone: no record)")
    s.add_argument("image")
    s.add_argument("depth", help="16-bit PNG or .npy depth map, or - for flat")
    s.add_argument("out")
    s.add_argument("--seconds", type=float, required=True)
    s.add_argument("--zoom", type=float, default=0.12)
    s.add_argument("--pan-x", type=float, default=0.0)
    s.add_argument("--pan-y", type=float, default=0.0)
    s.add_argument("--ease", default="both", choices=glide.EASES)
    s.add_argument("--flat", action="store_true", help="single layer, no depth split (faces, close-ups)")
    s.add_argument("--sweep", choices=glide.SWEEPS)
    s.add_argument("--drain", action="store_true")
    s = sub.add_parser("retime", help="re-time narration pauses by punctuation with room tone (standalone: no record)")
    s.add_argument("src")
    s.add_argument("dst")
    s.add_argument("--text", required=True, help="the narrated script text (UTF-8)")
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--cuts", help="comma-separated cut times in the old timeline to map into the new one")
    s = sub.add_parser("motiongate", help="motion gate for Wan takes: stutter, jumps, contact sheet (standalone: no record; clips untouched)")
    s.add_argument("clips", nargs="+", help="clip .mp4 files or folders of them")
    s.add_argument("--out", help="folder for <key>.motion.json and <key>.contact.png (default: beside each clip)")
    s = sub.add_parser("facegate", help="face/eye anomaly gate for clips and stills: double or missing pupils, "
                       "asymmetry, eyes off the face (takes only), morphing, LED-like glows; face close-up sheet "
                       "(standalone: no record; media untouched)")
    s.add_argument("media", nargs="+", help="clip or still files, or folders of them")
    s.add_argument("--out", help="folder for <key>.face.json and <key>.faces.png (default: beside each file)")
    s.add_argument("--fresh", action="store_true", help="re-measure even when a matching face.json exists")
    s.add_argument("--expect-face", action="store_true",
                   help="every file shows a character: one where no face is judged is a review finding, not a pass")
    s.add_argument("--expect-no-face", action="store_true",
                   help="every file is a faceless still (map, document, back of a head): a face found, or a file "
                   "that cannot be read, fails; a pass means no face was found, not that none exists")
    s = sub.add_parser("edgegate", help="outline gate for clips: dark-outline loss round a figure, flicker, smear, fade "
                       "(standalone: no record; clips untouched)")
    s.add_argument("media", nargs="+", help="clip files, or folders of them")
    s.add_argument("--out", help="folder for <key>.edges.json and <key>.edges.png (default: beside each clip)")
    s.add_argument("--fresh", action="store_true", help="re-measure even when a matching edges.json exists")
    s.add_argument("--step", type=int, default=2, help="sample every Nth frame (default 2)")
    s = sub.add_parser("calibrate", help="evaluate, propose or record a gate's thresholds on labelled evidence "
                       "(standalone: no record; media untouched)")
    s.add_argument("--gate", required=True, choices=calibrate.GATES)
    s.add_argument("--labels", help="references/calibration/scene14-labels.json or another labels file (not with --carry-over)")
    s.add_argument("--base", help="folder the labels' paths are relative to (default: the current folder)")
    s.add_argument("--carry-over", metavar="MEASURED", help="the labelled files are gone: carry the recorded calibration over to "
                   "the gate's current code on a measurement file made by scripts/gate_equivalence.py (every compared verdict "
                   "identical); appends one link to the record's carried_over chain")
    s.add_argument("--propose", action="store_true", help="search the clear-fail threshold grid")
    s.add_argument("--record", action="store_true", help="record the current thresholds as calibrated (fn == 0 only)")
    s = sub.add_parser("fetch-models", help="download the identity gate's pinned YuNet and SFace weights over HTTPS, "
                       "sha256-verified (standalone: no record; the only networked step of the gate)")
    s.add_argument("--dir", help="where the weights go (default $EAV_MODEL_DIR, else production/audiovisual/models)")
    s = sub.add_parser("voicecheck", help="narration redo gate: flag robotic/monotone/flawed takes (standalone: no record)")
    s.add_argument("takes", nargs="+")
    s.add_argument("--expected", required=True, help="expected duration in seconds: one value, or one per take (comma-separated)")
    s.add_argument("--profile", help="saved voicecheck-profile.json; always pass it on redo runs (default: measured from the given takes and saved)")
    s.add_argument("--prev-tail", help="the take before the first listed one, for the join check")
    s.add_argument("--out", help="folder for the profile and results (default: beside each take)")
    s.add_argument("--transcripts", help="transcripts.json from the Colab words cell (Whisper): turns on the word check")
    s.add_argument("--sources", help="with --transcripts: folder of <take-stem>.txt, the untagged book text of each take")
    s = sub.add_parser("cost-report", help="settled CU per job kind and per scene from the ledger, and an estimate "
                       "for N scenes (standalone: reads the ledger only)")
    s.add_argument("--ledger", required=True)
    s.add_argument("--title", required=True, help="the title slug in the ledger, e.g. <slug>")
    s.add_argument("--scenes", type=int, help="scenes of the new title: prints N x the median settled cost per scene")
    s = add("lookbook-check", help="period check of the world bible before any stills (exit 1 on a finding)")
    s.add_argument("--bible", help="world bible (default <root>/specs/world-bible.json)")
    s = add("plan-shots", help="the paper edit: shot plan and two-column AV script for one scene (R11)")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--scene", required=True)
    s.add_argument("--bible", help="world bible (default <root>/specs/world-bible.json)")
    s.add_argument("--approve", action="store_true", help="record the approval; needs --by and --reviewer")
    s.add_argument("--by")
    s.add_argument("--reviewer")
    s.add_argument("--rates", help="rates.json for the Wan limit (film_max_wan_shots_per_scene) and the US$ estimate "
                                   "(default: the one orchestrate.json names)")
    s.add_argument("--allow-wan-over", type=int, metavar="N",
                   help="owner override of R12: approve a plan with exactly N Wan shots (its count); needs --approve, --by and --reason")
    s.add_argument("--reason", help="with --allow-wan-over: why the owner allows it (recorded in the approval)")
    s = add("owner-sitting", help="record the owner's one sitting (spec 3.7: sheets, voice, pronunciation list, quote) "
                                  "as owner-sitting.json; only on the owner's own words")
    s.add_argument("--quote", required=True, help="the owner's words, exactly")
    s.add_argument("--by", required=True, help="the owner")
    s.add_argument("--replace", action="store_true", help="replace an earlier sitting")
    s = add("heard", help="record that a person listened to an approved plan's cut inside a phrase (lesson 10: qc "
                          "refuses the film while any approved unheard split is not heard or moved)")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--scene", required=True)
    s.add_argument("--shot", type=int, required=True, help="the shot whose start is the cut")
    s.add_argument("--by", required=True, help="who listened")
    s = add("review", help="record the owner's verdict on one scene film (bound to its sha256); only on the owner's "
                           "stated verdict")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--scene", required=True)
    s.add_argument("--verdict", required=True, choices=("accept", "changes"))
    s.add_argument("--by", required=True, help="the owner, whose verdict this is")
    s.add_argument("--notes", default="", help="what the owner said (required with --verdict changes)")
    s = add("orchestrate", help="the title coordinator: every scene's state, waiting on whom; with --run it advances "
                                "each scene until it waits on someone (eav/orchestrate.py)")
    s.add_argument("--run", action="store_true", help="advance the scenes (without it: status only, nothing runs)")
    s.add_argument("--parallel", type=int, help="Modal jobs in flight at once, 1-4 (default orchestrate.json, else 2)")
    s.add_argument("--config", help="orchestrate.json (default <root>/orchestrate.json)")
    s = add("scene-timing", help="measured clause timing of a scene's voice for plan-shots (R9 lead-in, R4 tail)")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--scene", required=True)
    s.add_argument("--min-pause", type=float, default=TIMING_MIN_PAUSE_S,
                   help=f"shortest pause that ends a clause (default {TIMING_MIN_PAUSE_S:g} s)")
    s.add_argument("--threshold-db", type=float, default=-38.0, help="silence threshold (default -38 dBFS)")
    s.add_argument("--merge-unpaused", action="store_true",
                   help="a comma, semicolon or dash the narrator ran through without a pause joins its two clauses "
                        "into one timed clause (no cut is invented there); a sentence end without its pause still stops")
    s = add("episodes", help="the film's 3-5 minute episodes on scene ends (acts from chapter headings): "
                             "film/film-NN/episodes.plan.json")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--plan", action="store_true", help="partition the scenes (needs scene-timing for every scene)")
    s.add_argument("--score", action="store_true", help="the episode score E1-E4 (gate 80) of the whole-film cut")
    s.add_argument("--approve", action="store_true", help="the owner's one approval of the title (needs --by and --quote)")
    s.add_argument("--supersede", action="store_true", help="the owner withdraws the approval (needs --by and --reason)")
    s.add_argument("--by", help="with --approve or --supersede: the owner's name")
    s.add_argument("--quote", help="with --approve: the owner's own words")
    s.add_argument("--reason", help="with --supersede: why the approval is withdrawn")
    s.add_argument("--accept-episode-score", type=float, help="with --approve: the exact score below the gate the owner accepts")
    s = add("shot-score", help="the 0-100 shot score (pass 75) from the gates and root's adherence review; --request "
                               "writes the review request, --fix-spec the fix round's spec (free CPU, nothing spent)")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--scene", help="score only this scene (default: every scene of the film)")
    s.add_argument("--request", action="store_true", help="write the contact sheets and review requests of the newest round")
    s.add_argument("--fix-spec", action="store_true", help="write specs/fNN.<kind>-rN.json from the regenerate verdicts")
    s.add_argument("--kind", choices=shotscore.KINDS)
    s.add_argument("--round", type=int, help="with --fix-spec: the fix round (stills 1-2, film_clips 1)")
    s = add("scene-voice", help="every scene voice and its timing of a film, cut from the owner-approved "
                                "narration, Parler or ElevenLabs (no Eleven v4, no new takes)")
    s.add_argument("job", help="the film's current narration job (redo takes are applied through it)")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--rates", help="the measured rates.json: also print the film estimate (film-estimate)")
    s.add_argument("--accept-qc", help="unit keys the owner heard and accepted (a line the score flags truncation, "
                   "or a suspect_truncated unit); recorded for these takes")
    s.add_argument("--accept-score", type=float, metavar="SCORE",
                   help="the owner names the exact current score of a below-80 narration to cut scene voices from "
                        "it anyway (recorded; never waives a failed voicecheck)")
    s = add("film-estimate", help="the film's batched GPU figure (R1-minimum plan) against the title's Modal cap, "
                                  "the rest in Colab CU; read-only unless the owner's --record")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--rates", required=True)
    s.add_argument("--candidates", type=int, choices=(1, 2, 3),
                   help="candidates per shot for comparison (default: the title's, stills_candidates)")
    s.add_argument("--wan-res", choices=shotplan.WAN_RES, default=FILM_ESTIMATE_WAN_RES)
    s.add_argument("--record", action="store_true", help="the owner's decision on this figure (needs --by, --quote)")
    s.add_argument("--by")
    s.add_argument("--quote")
    s = add("make", help="the front door: init, plan, the whole-run quote, then the film stages until something waits "
                         "on someone; always one Next: line (never runs an owner decision)")
    s.add_argument("source", nargs="?", help="the cleared Maison export, a .md/.txt file or folder, or with --series "
                                             "the outline (needed until record.json exists)")
    s.add_argument("--series", action="store_true", help="the source is a series outline (.md) with episode scripts")
    s.add_argument("--rights", help="the owner's eav.source-rights/1 evidence (text/series, before init; "
                                    "references/sources.md); make never writes or infers it")
    s.add_argument("--slug", help="the title slug (text/series, before init; never inferred)")
    s.add_argument("--source-lang", dest="source_lang", choices=tuple(STORY_PROFILE),
                   help="the source's language (text/series, before init; never inferred)")
    s.add_argument("--langs", help="comma-separated en,bn (default: the source language)")
    s.add_argument("--rates", help="the measured rates.json (default: the one orchestrate.json names)")
    s.add_argument("--quote", action="store_true", help="print and write the whole-run quote only; runs nothing")
    s.add_argument("--config", help="orchestrate.json (default: <root>/orchestrate.json)")
    s.add_argument("--parallel", type=int, help="Modal requests at once, 1-4")
    s.add_argument("--monthly-credits", type=int, help="the ElevenLabs plan's monthly credits")
    s = add("make-quote", help="the whole-run quote (ElevenLabs credits, Colab CU, Modal US$); read-only unless the "
                               "owner's --record")
    s.add_argument("--rates", help="the measured rates.json (default: the one orchestrate.json names)")
    s.add_argument("--langs", help="comma-separated languages (default: the source language)")
    s.add_argument("--monthly-credits", type=int, help="the ElevenLabs plan's monthly credits (default eleven.MONTHLY_CREDITS)")
    s.add_argument("--eleven-ledger", help="the ElevenLabs credit ledger (default elevenlabs-ledger.json beside the allowance ledger)")
    s.add_argument("--record", action="store_true", help="the owner's decision on this quote (needs --sha, --by, --quote)")
    s.add_argument("--sha", help="with --record: the quote's sha256 the owner read")
    s.add_argument("--by")
    s.add_argument("--quote")
    s.add_argument("--accept-incomplete", action="store_true",
                   help="with --record: the owner accepts a quote that leaves something unpriced (named in the refusal)")
    s = add("make-confirm", help="the owner's confirmation of a proposed input (treatment+style_pack, cast, score_arc); "
                                 "read-only unless --record")
    s.add_argument("--slot", required=True, choices=("treatment+style_pack", "treatment", "style_pack", "cast", "score_arc"),
                   help="the owner's step: treatment+style_pack is one approval of both (treatment and style_pack are aliases)")
    s.add_argument("--record", action="store_true", help="the owner's confirmation of this proposal (needs --sha, --by, --quote)")
    s.add_argument("--sha", help="with --record: the sha256 the owner read (printed by make-confirm)")
    s.add_argument("--by")
    s.add_argument("--quote")
    s.add_argument("--choose", help="with --record: the owner's own pick where the proposal has none (a style pack id, "
                                    "<speaker>=<roster label>,... for missing cast voices, or a score route)")
    s = add("make-review", help="the owner's waiver of a blocking rubric item (--slot rubric) or review of the promo drafts "
                                "(--slot promo); read-only unless --record")
    s.add_argument("--slot", required=True, choices=("rubric", "promo"), help="rubric: a film's quality rubric report; promo: a language's draft")
    s.add_argument("--target", help="--slot rubric: the film, e.g. film-01")
    s.add_argument("--lang", help="the language of the report or the drafts (default: the title's source language)")
    s.add_argument("--record", action="store_true", help="the owner's decision on this report or draft (needs --sha, --by, --quote)")
    s.add_argument("--sha", help="with --record: the sha256 the owner read (printed by make-review)")
    s.add_argument("--waive", help="--slot rubric with --record: ITEM[,ITEM], the blocking items the owner waives for this exact report")
    s.add_argument("--by")
    s.add_argument("--quote")
    s.add_argument("--reason", help="with --waive: why (optional, recorded as given)")
    s = add("promo", help="cut the local promo drafts (trailer, reel with soft captions, thumbnail) of a film the owner "
                          "watched into a new make/promo/<lang>/draft-NNN; nothing is uploaded, staged or published")
    s.add_argument("--lang", help="the root's language (default: the title root's own language)")
    s.add_argument("--target", help="the film, e.g. film-01 (default: the first film)")
    s = add("score-arc", help="the owner-confirmed score arc for one film: each scene's plan; --write-specs writes its "
                              "music, cue and fx specs where absent (never overwrites)")
    s.add_argument("--film", type=int, default=1)
    s.add_argument("--write-specs", action="store_true", help="write specs/<scene>.music.json, .cue.json and .fx.json "
                                                              "where the file is absent")
    s.add_argument("--rates", help="rates.json (the ACE-Step route prices its music jobs; default: orchestrate.json's)")
    s = add("cue", help="per-scene music cue and film mix from ACE-Step stems (peak silence, smooth ducking)")
    s.add_argument("--film", type=int, default=1)
    s.add_argument("--scene")
    s.add_argument("--stems", help="imported music job id (music/<job>/<key>.wav); needed except with --feedback")
    s.add_argument("--pick", action="store_true", help="measure the stems and save the choice (needs --tonic)")
    s.add_argument("--tonic", help="e.g. D, F#, Bb (with --pick)")
    s.add_argument("--drone")
    s.add_argument("--solo")
    s.add_argument("--phrase")
    s.add_argument("--bank", help="cue a shared mood-bank music job: the bank's mood (e.g. neutral); needs --drone, "
                   "--solo, --phrase (that mood's stems) and --window; guards: key, adjacent-scene reuse, coverage, "
                   "objective stem checks")
    s.add_argument("--window", nargs=2, type=float, metavar=("START_S", "END_S"),
                   help="with --bank: the seconds of each stem to use (looped only if the job records a loop point)")
    s.add_argument("--bed", action="store_true",
                   help="with --bank: a bed with no tonal claim (waives the tonic-in-chroma check only; the key, "
                   "variation, coverage and pulse guards still apply)")
    s.add_argument("--voice", help="the scene's re-timed narration wav (default film/film-NN/voice/<scene>.wav)")
    s.add_argument("--fx", help="json {ambience: [...], foley: [...]}")
    s.add_argument("--void-keeps", action="store_true",
                   help="owner only, after new narration: void the KEEP spans of the earlier narration (needs --by and "
                   "--reason; recorded in mix.json voided_keep and the event cue/keeps_voided; never applied again)")
    s.add_argument("--by", help="with --void-keeps: who decided (the owner)")
    s.add_argument("--reason", help="with --void-keeps: why")
    s.add_argument("--feedback", help="record the owner's review of the current mix (schema "
                   "earnalism.audiovisual-cue-feedback.v1, bound to the mix's sha256); writes no mix. The next cue "
                   "applies it: KEEP spans kept sample-exact, notes steer the pick and the mix, never the narration")
    s = add("retire")
    s.add_argument("job_id", help="a plain job id or a chunk group id")
    s.add_argument("--reason", required=True, help="what replaced it")
    s.add_argument("--discard-finished", action="store_true",
                   help="owner only: also retire a job whose Modal run finished (ok), giving up its "
                   "paid outputs (re-request or import recovers them instead)")
    for name in ("retouch", "retouch-undo"):
        s = add(name)
        s.add_argument("key", help="the still's key, e.g. s03-2 or shot-04")
        s.add_argument("--target", help="film-NN or reel-N")
        s.add_argument("--film", type=int)
        s.add_argument("--reel", type=int)
        s.add_argument("--job", help="the stills job whose file to work on (the job the film picks the still "
                       "from), when it is not the key's newest import; see `status`")
        s.add_argument("--reason", required=True,
                       help="what is removed" if name == "retouch" else "why the retouch is retired")
        if name == "retouch":
            s.add_argument("--region", action="append", metavar="X,Y,W,H[:ellipse|rect]",
                           help="in the still's own pixels; repeatable; ellipse by default; each "
                           "<= 3%% of the image, all together <= 6%%")
    s = add("film")
    s.add_argument("--film", type=int, default=1)
    s.add_argument("--logo", required=True)
    s.add_argument("--end-card", required=True)
    s.add_argument("--score")
    s.add_argument("--score-route", help="vcsl or ace-step:<imported music job id>")
    s.add_argument("--cues-job")
    s.add_argument("--shots", action="store_true",
                   help="cinematic film: render every scene's approved shot plan (glide/Wan/static) from "
                        "film/film-NN/shots, join with the scene mixes (film/film-NN/audio), captions and cards")
    s.add_argument("--burn", action="store_true", help="--shots: also write a burned-in captions rendition")
    s.add_argument("--title", help="--shots: the title card's title")
    s.add_argument("--author", help="--shots: the author, for the title and credits cards")
    s.add_argument("--narrator", help="--shots: accepted for older calls and never rendered: no narration-voice "
                   "credit or AI notice appears on screen (R9, 28 Nov 2026); the credits card names the author only")
    s.add_argument("--fonts", help="--shots: Maison fonts folder (default static/maison/fonts)")
    s.add_argument("--scene", help="--shots: assemble this one scene (e.g. f01s014) into film-NN-<scene>.mp4 for its "
                                   "review; the whole film still needs every scene")
    s.add_argument("--accept-qc", metavar="UNIT_KEY,...",
                   help="suspect_truncated narration units the owner listened to and accepts")
    s.add_argument("--accept-score", type=float, metavar="SCORE",
                   help="expressive titles: the exact current narration quality score (below the "
                        "gate) the owner accepts after listening to its flagged lines")
    s = add("reel")
    s.add_argument("n", type=int)
    s.add_argument("--script")
    s.add_argument("--plan-shots", action="store_true",
                   help="plan the shots from the imported, measured reel narration")
    s.add_argument("--excerpt-of", metavar="JOB_ID",
                   help="file units of this film narration job (a span of whole sentences, --span) as the reel's "
                        "narration: the WAVs copied byte for byte, 0 credits")
    s.add_argument("--span", metavar="FIRST..LAST", help="--excerpt-of: the first and last unit_key of the span")
    s.add_argument("--still-shots", metavar="SPEC",
                   help="render planned shots locally (1080x1920, $0) from recorded stills: "
                        "{\"shots\": [{id, source, move: {type: glide|pan, ...}}]}")
    s.add_argument("--replace", action="store_true", help="--still-shots: render already rendered shots again")
    s.add_argument("--score")
    s.add_argument("--score-route", help="vcsl or ace-step:<imported music job id>")
    s.add_argument("--hashtags", nargs="*")
    s.add_argument("--accept-qc", metavar="UNIT_KEY,...",
                   help="assembly: suspect_truncated reel narration units the owner listened to and accepts")
    accept_film = dict(type=float, action="append", metavar="SCORE",
                       help="the exact current film quality score (below the gate, 80) of a film the "
                            "owner reviewed and accepts; repeat per film; recorded")
    add("qc").add_argument("--accept-film-score", **accept_film)
    s = add("status")
    s.add_argument("--scene", help="the next step of this one scene (e.g. f01s014): its cinematic flow, then film "
                                   "--shots --scene, qc and review; without it the whole film from its first scene")
    s = add("bundle-audio")
    s.add_argument("--out", required=True)
    s.add_argument("--score-dir", help="<unit_id>.wav score bed per chapter (default route)")
    s.add_argument("--score-route", help="with --score-dir: vcsl or ace-step:<imported music job id>")
    s.add_argument("--dry", action="store_true", help="narration only; recorded in the evidence draft")
    s.add_argument("--profile", choices=("audiobook", "film"), default="audiobook",
                   help="audiobook (default): own master, chapters, sentence timing; "
                        "film: the film-level -16 LUFS stereo 96 kbps master")
    s.add_argument("--frame-dir", help="audiobook: <dir> with title.wav, author.wav and closing.wav "
                                       "(the spoken opening and closing word)")
    s.add_argument("--accept-qc", metavar="UNIT_KEY,...",
                   help="suspect_truncated narration units the owner listened to and accepts")
    s.add_argument("--accept-score", type=float, metavar="SCORE",
                   help="expressive titles: the exact current narration quality score (below the "
                        "gate) the owner accepts after listening to its flagged lines")
    s.add_argument("--narration-only", action="store_true", help="owner-approved narration only (no films, qc or score bed): needs maison/narration-only-approval.json naming the current takes; see eav/narration_bundle.py")
    s.add_argument("--review", action="store_true", help="the owner's full-listen mix (implies --narration-only): writes review-mix.mp3, its sha256 and review.json to --out, and no bundle or evidence draft; needs no approval; a v2 approval names this hash; below the gate it takes --accept-score <exact current score> (the owner's listen, recorded); see eav/narration_bundle.py")
    s = add("bundle-film")
    s.add_argument("--film", required=True, help="film id, e.g. film-01")
    s.add_argument("--unit-id", required=True, help="the Maison unit UUID the film belongs to")
    s.add_argument("--out", required=True)
    s = add("preview")
    s.add_argument("--bundle", required=True, help="the bundle-audio output holding unit-001.mp3")
    s.add_argument("--out", required=True)
    s.add_argument("--accept-score", type=float, metavar="SCORE",
                   help="expressive titles: the exact current narration quality score (below the "
                        "gate) the owner accepts after listening to its flagged lines")
    s = add("score")
    s.add_argument("job_id", help="the film narration job or chunk group id (a chunk id names its group)")
    s.add_argument("--redo", action="store_true", help="below the gate: build the redo jobs of the "
                   "flagged lines (one job narration --redo-units per chunk)")
    s.add_argument("--rates", help="with --redo: the measured rates.json, as job narration takes")
    s = add("film-score")
    s.add_argument("film_id", help="the assembled film: 1, 01 or film-01")
    s = add("still-review", help="the visual review of every still and clip a cut shows (film-score and qc enforce it)")
    s.add_argument("action", choices=("sheet", "record", "flag", "status"))
    s.add_argument("--film", default="1", help="the assembled film (1, 01 or film-01)")
    s.add_argument("--out", help="sheet: an empty folder for the pictures, manifest.json and canon.md")
    s.add_argument("--all", action="store_true", help="sheet: every item, not only the unreviewed ones")
    s.add_argument("--batch", type=int, default=0, help="sheet: split the manifest into batches of this many")
    s.add_argument("--results", help="record: a JSON list of {key, sha256, verdict, defects:[{severity, kind, "
                   "detail}]}")
    s.add_argument("--reviewer", help="record/flag: who looked (root, a sub-agent's name, owner)")
    s.add_argument("--key", help="flag: the still or clip key in the cut")
    s.add_argument("--severity", choices=stillreview.SEVERITIES, default="high", help="flag: default high")
    s.add_argument("--kind", help="flag: anatomy, hands, extra_figure, identity, text, object, motion, ...")
    s.add_argument("--detail", help="flag: what is wrong, where in the frame (the owner's words where given)")
    s.add_argument("--source", choices=stillreview.SOURCES, default="owner", help="flag: default owner")
    s.add_argument("--job", help="sheet/record/status: the candidates of an imported stills, edit or sheets job "
                                 "instead of a cut (the check line reads these records; refpipe-freeze needs them)")
    s = add("social")
    s.add_argument("--accept-film-score", **accept_film)
    s.add_argument("--site", help="bare https origin, e.g. https://theearnalism.com; needed only while "
                   "contracts/public-site.json makes the website public")
    s.add_argument("--title", required=True, help="display title exactly as on the edition")
    s.add_argument("--author", required=True)
    s.add_argument("--quote", action="append", help="exact words from the book; one card each")
    s.add_argument("--background", help="an imported still to darken behind quote cards")
    # growth engine (design 2026-12-04): plans and checks only, nothing is posted
    s = add("packaging", help="3 title options and 3 thumbnail variants with reasons and checks (make/packaging/<film>)")
    s.add_argument("--film", required=True)
    s.add_argument("--lang", required=True)
    s.add_argument("--title", required=True, help="the film's title, exactly as the export gives it")
    s.add_argument("--hook", required=True, help="the film's hook line")
    s.add_argument("--still", action="append", help="a chosen still (repeat)")
    s.add_argument("--subject", action="append", help="the one subject of each --still, in the same order")
    s.add_argument("--options", help="an authored eav.packaging-input/1 file (3 titles, 3 thumbnails, reasons)")
    s.add_argument("--fonts-dir")
    s = add("packaging-pick", help="OWNER ONLY: record the owner's title and thumbnail pick (make never runs it)")
    s.add_argument("--film", required=True)
    s.add_argument("--title", type=int, required=True)
    s.add_argument("--thumbnail", type=int, required=True)
    s.add_argument("--by", required=True)
    s.add_argument("--quote", required=True)
    s.add_argument("--sha", required=True, help="the sha256 of the options.json the owner picked on")
    s = add("retention", help="the retention plan of one film (make/retention/<film>.json)")
    s.add_argument("--film", required=True)
    s.add_argument("--input", required=True, help="the eav.retention-input/1 file")
    s.add_argument("--shots-dir", help="default <root>/film/film-NN/shots")
    s.add_argument("--loop-reuse-max", type=int, default=2, help="times one motion asset may appear (default 2)")
    add("identity-film", help="roll the per-scene identity reports up per character over the whole film (qc/identity-film.json); advice only")
    s = add("benchmark", help="compare a film with the observed reference targets (never proven)")
    s.add_argument("--film", required=True)
    s.add_argument("--metrics", help="a JSON of metrics measured elsewhere")
    s = add("season", help="episodes, playlists, weekly slots and Shorts slots (make/season/season.json); a plan only")
    s.add_argument("--input", required=True, help="the eav.season-input/1 file")
    s.add_argument("--outline", help="take the episodes from a series outline")
    s = add("analytics", help="a YouTube Studio CSV export into the weekly report and one decision")
    s.add_argument("--csv", required=True)
    s.add_argument("--signups", help="JSON {video id or title: signups} from funnel_report")
    s.add_argument("--week", help="e.g. 2026-W49")
    s.add_argument("--out")
    s.add_argument("--record", action="store_true",
                   help="also write <root>/analytics/<week>.json and one decision row in <root>/decisions.jsonl (needs --week)")
    from . import critique   # the critique step (critique, critique-loop): its own command, never run by make
    critique.add_parsers(add)
    s = add("evolve", help="the bounded, resumable loop: orchestrate, critique, retro, accept one bounded policy change; stops "
                           "on met, round_limit, no_progress, over_reserve_or_cap, needs_owner or needs_root; spends nothing "
                           "of its own and approves nothing (eav/evolve.py)")
    s.add_argument("--film", type=int, default=1)
    s.add_argument("--max-rounds", type=int, default=3, help="judged rounds in all, across restarts (default 3)")
    s = add("claims", help="the claims ledger gate: every on-screen date, number, quotation and label of the film's approved shot "
                           "plans has a verbatim, hedged cite in the pinned chapter text (film-NN/claims.json); exit 5 on a problem; "
                           "prints the shot lint's L12? advice for the ledger's people")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--manifest", help="series-scaffold's manifest.json, binding the ledger's source to film N's chapter "
                   "(default <root>/manifest.json when it exists; without one the release pack holds)")
    s = add("series-pack", help="the release pack with the legal and sensitivity hold: film-NN/release-pack.json is `held` or "
                                "`ready_for_owner_review` (never approved or published) from the claims gate, the faceless-still "
                                "verdicts, the owner's sensitivity.json, the legal clearance and the script binding (the production "
                                "record built from the outline.md and episodes/ on disk); exit 5 when held; reads only")
    s.add_argument("--film", type=int, required=True)
    s.add_argument("--clearance", help="the owner's clearance file (default <root>/clearance.json)")
    s.add_argument("--sensitivity", help="the owner's sensitivity.json (default film-NN/sensitivity.json)")
    s = sub.add_parser("series-scaffold", help="a book manuscript to a series scaffold: outline.md, one verbatim, cited "
                                               "episodes/NN.md per chapter, chapters/NN.txt and manifest.json (writes text "
                                               "only; never a fact-check or a sign-off); "
                                               "prints one line per chapter; --verify DIR re-checks scripts strictly")
    s.add_argument("--manuscript", "--book", required=True, help="the book text (UTF-8)")
    s.add_argument("--heading-re", required=True, help="the chapter heading line, a regex with named groups (?P<n>..) and "
                   "(?P<title>..); compiled ASCII-only, so use [0-9] and anchor it (^...$)")
    s.add_argument("--expect", type=int, metavar="N", help="stop (exit 2, nothing written) unless the split yields exactly N chapters")
    s.add_argument("--verify", metavar="EPISODES_DIR", help="write nothing: run the strict verbatim check (dropped, reordered, "
                   "duplicated or story-rewritten paragraphs) on every NN.md of this folder; exit 2 on a problem")
    s.add_argument("--title", help="the series title (scaffold)")
    s.add_argument("--language", help="the manuscript's language code, never inferred (scaffold)")
    s.add_argument("--source-ref", help="the citation reference; chapter N is cited as REF#chapter-N (scaffold)")
    s.add_argument("--out", help="a new folder for outline.md and episodes/; nothing is overwritten (scaffold)")
    s.add_argument("--only", type=int, nargs="+", action="extend", metavar="N", help="scaffold just these chapters")
    s.add_argument("--story", help="JSON {\"<chapter>\": [\"promise\", \"re-hook\", ..., \"pointer\"]}: the owner's story lines")
    s = add("choose", help="the pick judge: a blind request for root's reviewers, then --apply records the winner "
                           "(a stills job's candidates, or a Wan shot's takes)")
    s.add_argument("--job", help="an imported stills, retouch, touchup or edit job: one request per still key")
    s.add_argument("--film", type=int, help="the film number of a clip shot (with --shot)")
    s.add_argument("--shot", metavar="SCENE/N", help="the Wan shot whose takes are judged, e.g. s14/3 (with --film)")
    s.add_argument("--apply", action="store_true",
                   help="read choose-review-NN-<reviewer>.json, rule, write report.json and record the winner "
                        "(stills only once choose/choose-state.json enables it; otherwise a recommendation)")
    s.add_argument("--revert", metavar="KEY", help="undo root's pick of KEY (a still key, or SCENE/N for a clip shot)")
    s.add_argument("--backtest", action="store_true",
                   help="run the judge blind over the owner's own historical stills picks (three or more candidates), "
                        "then write choose/backtest/report.json and choose/choose-state.json (eav/choose_backtest.py)")
    s = add("retro", help="what happened to root's autonomous picks afterwards: outcome rows into learning/ledger.jsonl, "
                          "the overrule and rework rates, a lesson candidate for any pattern seen twice (eav/learn_ledger.py)")
    s.add_argument("--film", type=int, required=True, help="the film number whose picks are read")
    from . import intelligence as _intelligence   # light: json, re and pathlib only
    s = sub.add_parser("intelligence-check", help="check the production-intelligence ledger (references/intelligence/): "
                                                 "schema, ids, status and default rules, evidence paths and "
                                                 "pointers, candidates, typed dispositions, supersede links")
    s.add_argument("--ledger", help="the ledger file (default: the skill's references/intelligence/ledger.jsonl)")
    s = sub.add_parser("intelligence-query", help="the ledger entries for one stage, one compact JSON line each "
                                                 "(id, statement, applies_when, status, default_eligible, "
                                                 "automation_ref, and a default's scope and provenance); the "
                                                 "whole ledger is checked first and nothing is printed if it fails")
    s.add_argument("--ledger", help="the ledger file (default: the skill's references/intelligence/ledger.jsonl)")
    s.add_argument("--stage", required=True, choices=_intelligence.STAGES)
    s.add_argument("--profile", help="a section profile id, or all (entries for every profile always match)")
    s.add_argument("--defaults-only", action="store_true",
                   help="only validated entries with a verified typed independent disposition (ACCEPT_DEFAULT)")
    s.add_argument("--status", nargs="+", choices=_intelligence.STATUSES,
                   help="only these statuses (default: every status except superseded)")
    for module in LANE_MODULES:   # reference pipeline lanes (14 Dec 2026): each registers its own commands
        try:
            lane = importlib.import_module(f"eav.{module}")
        except ModuleNotFoundError as e:
            if e.name != f"eav.{module}":
                raise
            continue
        lane.register(add, COMMANDS)
    return p


# The reference pipeline (owner, 14 Dec 2026) is built in lanes that each own one module; a lane's module defines
# register(add, commands): add(name, **kw) makes a subcommand with --root, and commands maps its name to cmd(args).
LANE_MODULES = ("cli_refpipe", "cli_checkloop", "cli_motion", "cli_prove", "cli_refcompare")


BUILD_NEXT = ("job", "supersede", "close")   # lesson 13: their "Next:" names the job this run built, else the newest open one


def _job_ids(args):
    """The record's job ids in build order, or None (no root or no record); read only for BUILD_NEXT commands."""
    if args.command not in BUILD_NEXT or not hasattr(args, "root") or not (Path(args.root) / "record.json").is_file():
        return None
    try:
        return [j["job_id"] for j in _jobs(Record.load(Path(args.root)))]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _built_now(args, before):
    """The job a "Next:" should name after a BUILD_NEXT command: the last job this run built, else (supersede, close)
    the newest open job. None when nothing applies."""
    after = _job_ids(args)
    if before is None or after is None:
        return None
    new = [j for j in after if j not in before]
    if new:
        return new[-1]
    if args.command == "job":
        return None
    rec = Record.load(Path(args.root))
    open_ = [j["job_id"] for j in _jobs(rec) if not j["imported"] and not _ended(j)]
    return open_[-1] if open_ else None


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    before = _job_ids(args)
    try:
        rc = COMMANDS[args.command](args)
        if rc:
            return rc
    except Stop as e:
        print(f"STOP: {e}")
        print(f"Next: {e.next_action}")
        return e.code
    except (OSError, json.JSONDecodeError, subprocess.CalledProcessError) as e:
        print(f"STOP: {type(e).__name__}: {e}")
        print("Next: fix the named file or input and rerun the same command")
        return 2
    except ValueError as e:  # a helper refused its input: report it, never a traceback
        print(f"STOP: {e}")
        print(f"Next: fix the input it names, then rerun; {PROG} status --root {args.root}"
              if hasattr(args, "root") else "Next: fix the input it names, then rerun")
        return 2
    if hasattr(args, "root") and args.command not in SELF_NEXT and not args.command.startswith(ACCEPTANCE_PREFIXES):
        print(f"Next: {next_action(args.root, _route_scene(args), prefer=_built_now(args, before))}")
    return 0


SCENE_ROUTE = ("status", "film", "adopt", "import-hosted", "import-sketch", "import-take", "scene-timing", "plan-shots", "cue", "review")   # G6: --scene scopes Next:


def _route_scene(args):
    return getattr(args, "scene", None) if args.command in SCENE_ROUTE else None


def _detach_stdin() -> None:
    """Point fd 0 at /dev/null. The CLI never reads stdin, but the ffmpeg children (most of them run
    without -nostdin) inherit it and read it for interactive keys: fed from a script on a shell's
    stdin (`bash -s`, `sh < chain.sh`, a detached chain), ffmpeg swallowed the lines after the
    `film` command, so `film-score` and `qc` never started."""
    try:
        fd = os.open(os.devnull, os.O_RDONLY)
        os.dup2(fd, 0)
        os.close(fd)
    except OSError:
        pass


if __name__ == "__main__":
    _detach_stdin()
    sys.exit(main())
