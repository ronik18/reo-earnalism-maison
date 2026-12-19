# Earth stops: final assembly (EDL, shot board, rehearsal, master gate, checks)

Status (18 December 2026, refresh 2): tools, tests and records only. Nothing here is a master or a release candidate, nothing is
approved, no video or audio file is in git. The film is on timing v5 (65 shots, 12,854 frames at 24 fps = 535.58 s), script v7.5,
narration master v5 and captions v5. `plan.py` reads `timing/timing-v5.json` by default (any version by argument:
`P.load_timing(4)`); the direction manifest is `docs/media-studio/flagship/earth-stops/direction-manifest-v4.md` with amendments 1 to 8.
No encode and no rehearsal build was run in this refresh; the shot board below is paper (hashes, container headers and the review
files), the newest one is `shot-board-<UTC date>T<hhmm>Z.json` with its summary `shot-board.md`.

## Run

    # 1. the edit decision list and the shot board: one row per shot, its source, its state
    python3 assembly/plan.py --edl OUT/edl-v5.json --board OUT/board.json [--cache OUT/hash-cache.json]   # several minutes cold (hashes and decodes), seconds warm

    # 2. a rehearsal (a flow check: slates where a shot is not ready, a corner mark on every frame, narration master v5 only)
    taskset -c 0,1 nice -n 15 python3 assembly/assemble.py rehearsal --edl OUT/edl-v5.json --out OUT/rehearsal.mp4 \
        --captions captions/earth-stops-v5.en.srt [--crf 20] [--preset fast] [--include-rebuilt-clips]

    # 3. the master (refuses unless all 65 shots are READY; the size, crf and preset are not defaulted)
    python3 assembly/assemble.py master --edl OUT/edl-v5.json --edl-sha256 H --mix MIX.wav --mix-sha256 H \
        --captions captions/earth-stops-v5.en.srt --size 1920x1080 --crf N --preset P --out OUT/master.mp4
    python3 assembly/check_master.py master.mp4 --report check.json [--exclude-shots 34]

    # captions
    python3 captions/make_captions.py --check ; python3 captions/check_captions.py

    # tests
    /tmp/claude-0/s/225564268549/scratchpad/venv/bin/python -B -m pytest -p no:cacheprovider --basetemp=<scratch> -q assembly/tests captions/tests

## The EDL and what each state means

Sources come from the stored `media/*/.media.json` manifests: finished clips `shot-NN.mov` (composite lane, ProRes 422 HQ) and
`shot-NN-finished.mp4` (diagram lane, H.264), both 1920x1080 at 24 fps; and PNG frame sequences `mv-N_NNNN.png` of the moving clips
(MV-1 at 1920x1080, MV-2 and MV-3 at 2560x1440, scaled to the film size with no crop; a sequence is a raw plate without its overlay,
so master mode refuses it). A tar archive of frames is noted, not read (today the only stored moving frames are 48 frames of MV-1
in one tar; the rest are in render scratch or still rendering).

The EDL has four states, which `assemble.py` reads:

* READY: the file is stored here, its sha256 equals the manifest's, it decodes, its frame count is exactly the shot's timing-v5
  frames, size and rate are right, and its colour is tagged or ruled (a sequence: every frame of the span is stored and hashes right).
  `review` says whether an independent review accepted that exact build.
* MISSING: no clip stored (or a sequence with frames still to come).
* STALE: the file differs from its manifest hash, or the frame count, size or rate or colour is wrong, or the build is not the one
  a review accepted (sent back, superseded, rebuilt after its review, or a proof on a superseded plate).
* AMBIGUOUS: two or more different builds are stored for the shot and no ruling names one. The EDL lists each with its own problems
  and picks none; root rules in `source-rulings.json` (`{"shots": {"10": {"sha256": ..., "by": ..., "at": ..., "reason": ...}}}`).
  The same bytes in two folders are one source.

## The shot board

`plan.py --board OUT.json` (`plan.board_of`) reads the EDL and says, shot by shot, what the film can be assembled from now, in seven
board states (`plan.board_state`):

| Board state | Meaning |
|---|---|
| READY-ACCEPTED | READY, and an independent review accepted this exact build as a clip (`review-state.json`) |
| READY-TAKEN | READY, and root's ruling takes this build as the clip after a review that gave no clip verdict (never an acceptance) |
| READY-UNREVIEWED | READY, but no clip acceptance: never reviewed, with a reviewer, or reviewed without a clip verdict |
| IN-FIX | the stored build was sent back; a fix pass is under way |
| MISSING | no usable clip stored |
| STALE | any other problem: a proof on a superseded plate, a changed file, a wrong frame count |
| AMBIGUOUS | several different builds and no ruling; the board lists every candidate and picks none |

Each board row also carries the decoded frame count and the container's packet count (`ffprobe -count_packets`, no decode) against
the timing's, the colour basis (tagged or ruled), the review disposition and evidence, every candidate with its problems, and, for
the nine shots that use the moving clips, the clip, the file numbers, the clip size and the plan's crop words. A clip acceptance is
never a shot or film acceptance; sound, cuts and real screens were not judged by those reviews.

## review-state.json (kept by root; this lane only reads it)

One row per reviewed shot: `status` (ACCEPTED_AS_CLIP, SENT_BACK, WITH_REVIEWER, STALE_PROOF), `accepted_sha256` (only builds a review
file or a root ruling accepted as clips), `evidence`, and `builds`, each build's own disposition: ACCEPTED_AS_CLIP, SENT_BACK,
SUPERSEDED, REVIEWED_NOT_ACCEPTED (judged without a clip verdict, never counts as accepted), TAKEN_AS_CLIP (root's ruling, also never
an acceptance), WITH_REVIEWER (built, review not answered). `open_items` and `pending_prove_defects` carry what a person or a later
registration still owes; they accept nothing. A build the row does not name counts as rebuilt after its review and is STALE until re-reviewed. `never_reviewed_shots`
lists the shots with no row. The tests tie every hash in it to a stored manifest entry of the same shot.

## Rulings (source-rulings.json, adopted; source-rulings-PROPOSED.json, never read)

The adopted file holds root's choices between stored builds of one shot and the colour declarations of untagged clips (see Colour).
The proposed file is the lane's own suggestion for root, with a `for_root` section for the shots it will not propose for.

## Moving clips: what the assembler has and lacks

Timing v5 needs MV-1 358 frames (shots 01: file numbers 1-251, 02: 252-358), MV-2 226 (05: 1-103, 07: 1-226, 13: 39-180), MV-3 419
(59: 1-69, 37: 70-209, 61: 70-223, 64: 224-419); the shots 03, 04 and 53 hold frame 358 of MV-1 as a still (PL-2). Supported now:
a complete, hash-checked `mv-N_NNNN.png` sequence in one folder, scaled to the film size by Lanczos with the declared colour, played in a
rehearsal. Missing for the moving shots: a finished composite clip made from the frames (the overlay, the crops of shots 05, 13, 37 and
64, the pushes and the 1.08 reverse push are the composite lane's work; the assembler plays finished 1920x1080 clips); reading
frames from a tar archive or an unpacked batch folder with a manifest (second-host batches arrive as archives); a still
read from one frame for PL-2; no crop or push in the decoder (by design: the plan's crop is a draft); frame numbering is 1-based and
the timing's span is 0-based, handled; the clips are rendered longer than the film needs (MV-1 370, MV-2 238, MV-3 430 frames
against 358, 226, 419), so a sequence folder holding the spare frames is fine and only the span is read.

## Colour: nothing is left to a decoder's guess

Every input declares range, matrix, primaries and transfer (`colour` in the EDL: from the file's tags, or from a colour ruling).
A file missing any tag is a finding (`colour_findings`, code UNTAGGED_COLOUR) and its shot is STALE (so a rehearsal slates it and
master mode refuses) unless `source-rulings.json` holds a colour ruling for that clip's sha256:
`{"colour": {"<sha256>": {"range": "tv", "matrix": "bt601", "primaries": "bt709", "transfer": "bt709", "by": ..., "at": ..., "reason": ...}}}`
(all four values, matrix and range among the supported names). The film is SDR bt709 and the decoder converts matrix and range only,
so primaries and transfer (tagged or ruled) must both be `bt709` (`plan.SDR_PRIMARIES`, `SDR_TRANSFER`): BT.2020, PQ, HLG, sRGB
transfer or any other value is not usable (STALE, UNTAGGED_COLOUR, "colour not usable: unsupported primaries/transfer ..."), and the
decoder refuses to build for it even from a hand-edited EDL. No HDR or gamut conversion is implemented. The decoder then states `in_color_matrix` and `in_range` in its scale filter
and converts to the film's bt709, limited range; PNG frames are declared RGB full range. The master and the rehearsal are tagged
bt709/bt709/bt709, limited range, explicitly, and the build stops if ffprobe does not read those tags back.
Measured on the stored diagram clips (untagged H.264, 18 December 2026): the encoded background Y is 20 at the top edge and 25 at the
bottom of the designed G-space ground (#02040A to #060B16); limited range predicts 19.6 and 25.1, full range 4.2 and 10.5, so the clips
are LIMITED range; BT.601 and BT.709 differ by under 0.3 code values on that dark ground, but flat token colours decide it: sky blue
#5BB8F0 is found at 658 pixels (shot 11) under BT.601 against 1 under BT.709, amber 920 against 127; the lane's encode is an untagged
rgb24-to-yuv420p swscale call, whose default is BT.601. `assemble.py check-levels --edl E --video REHEARSAL.mp4` decodes shot 25's first
frame and one other diagram shot's and compares the space ground with the designed value (within 1 code value), and shot 24's sky
with its source.

## Rehearsal and master

A REHEARSAL is for looking at the flow. A READY shot plays its clip; any other shot is a plain slate (dark ground, `SHOT nn - NOT
BUILT` or its state, the reasons, the shot's narration from captions v5, a running frame counter); every frame carries
`REHEARSAL - NOT A MASTER`. Each shot is decoded to raw frames and streamed into one encoder (nothing of the film is stored), cut
to exactly its frame count, constant 24 fps; libx264 high, yuv420p, bt709 limited range, 2 s closed GOP, faststart; AAC 256 kb/s
48 kHz stereo from the narration master v5 (its sha256 is checked against the media manifest, the narration record and the timing
file's record first, and the build stops if they differ). The captions go in as a separate soft track (mov_text), never burnt in.

MASTER refuses (builds nothing) unless every shot is READY, none is a raw plate, every clip is review-accepted (or
`--allow-unreviewed-clips`), the EDL's sha256 is given and equal, the mix file is given with its sha256 and equal, the captions and
`--size`, `--crf`, `--preset` are given (the contract fixes H.264/AAC/faststart and 1920x1080 or larger, 16:9; the rest is left open
and is not chosen here), and every source still hashes as the EDL recorded. It also refuses when `review-state.json` or
`source-rulings.json` is missing or differs (sha256) from the pin in the EDL (`review_state`, `rulings`; a null `review_state` pin
never passes), and it re-reads the current `review-state.json` for the exact selected build of every READY shot (`plan.review_of`):
a build that is now sent back, superseded or rebuilt is refused by shot whatever `--allow-unreviewed-clips` says, and a changed
review-state is refused even when the build is still accepted (rebuild the EDL). A REHEARSAL is a flow check and does not refuse on a
changed pin: it prints `NOTICE (rehearsal only; a master would refuse)` lines and a closing notice. `--allow-unreviewed-clips`
(never-reviewed, with-reviewer, reviewed-without-verdict and taken-as-clip builds) is recorded in the sidecar (`allow_unreviewed_clips`, and each
source's `review`); a master built with it has no clip acceptance behind it and is not a release master. It writes the master and `master.sidecar.json` (master,
EDL, every source, mix, captions, timing and narration hashes, encoder command and ffmpeg version).

### Legal-range limiter, sidecar stamp, malformed inputs (18 December, assembly follow-up)

* Before the delivery encode, in rehearsal and master alike, the joined frames pass a declared limiter (`lutyuv`: luma 16 to 235, chroma
  16 to 240 at 8 bits; `limiter_levels(bits)` gives the scaled values, 64 to 940 and 64 to 960 at 10 bits). It clips values outside the
  legal range and leaves in-range pixels bit-identical. The sidecar records it (`limiter`) and, after the encode, the share of
  out-of-range pixels on frames sampled (every 48th) from the ENCODED file (`out_of_range_report`: luma, chroma, any). That figure is
  for the whole-film review; there is no pass/fail threshold on it.
* Every output now has a sidecar (`OUT.sidecar.json`), rehearsal included. It carries `release_master` and, when false, a plain
  `stamp`: a rehearsal says `REHEARSAL, NOT A RELEASE MASTER`; a master built with `--allow-unreviewed-clips` (or one that plays a slate)
  says `NOT A RELEASE MASTER` and lists the shots without a clip acceptance. `check_master.py` refuses such a file with that reason
  (it reads the sidecar beside the file; a file with no sidecar, or a sidecar without `release_master: true`, is refused: it cannot be shown to be a release master. There is no bypass flag).
* A malformed `review-state.json` or `source-rulings.json` gives one refusal that names the file and the first problem (bad JSON with its
  line and column, or a part that is not the object or list it must be), from `plan.py`, and a refusal line (not a traceback) from the
  master gate.

## Earlier tools (timing v4 era), kept

`check_master.py` states its method in its docstring and prints it: R-F4 from ffprobe plus the atom order (faststart); R-D3 from
the container duration; frame count against timing v4; per-shot boundaries (mean absolute difference at each of the 64 cuts);
R-D1 as a frame-difference AID (160x90 grey; changing if the step difference to the frame before exceeds 0.10 or the
difference to the frame 12 earlier exceeds 0.50, on a 0-255 scale; a static interval is a maximal run of non-changing frames;
intervals over 6.0 s are listed with timecodes and shot numbers; small labels and thin lines can fall under the thresholds, so
it finds large static stretches only and the independent reviewer is the judge); R-D4 from the plan.

R-D4 as computed: the shots whose row in table 1 of the manifest has mode P and Counts = yes: 33 shots (01-05, 07, 08, 13, 15,
16, 18, 19, 23, 24, 26, 27, 29, 31, 34, 36, 37, 40, 42, 43, 45, 46, 53, 54, 56, 57, 59, 61, 64) = 5,511 frames = 229.6 s of
530.75 s = 43.3 % (limit 35 %), the same figure as the timing report. Shots 49 and 50 are plates the plan marks 'no' (planet 2.6 %
of the frame) and are not counted. Shot 34 is counted by the plan but amendment 3 says PL-11 is not fit and shot 34 has no plate;
without it the share is 42.1 %, still a pass (`--exclude-shots 34`). The per-shot frame-fill and overlay conditions on the finished
master are the reviewer's (contract procedure).

## Captions (R-F1)

132 cues in each file; maximum 18.4 characters a second on screen (19 cues are over 17, each because the speech itself runs faster; listed by the checker) Text is script v7.4's words as the script
prints them (1,358 words, no tag); at most 2 lines of 42 characters; each cue 1.0 to 7.0 s; cue start = first word start, end =
last word end plus a hold of at most 0.15 s, so the worst offset to the spoken words is 0 ms at the start and 150 ms at the end
(limit 200 ms). The 17 characters a second limit is met except in the listed cues where the speech itself is faster than 17 (the
voice runs 159 words a minute; 17 characters a second is about 3 words a second); the checker lists each with the spoken rate and
fails if the speech would have allowed 17. The word times are the generator's own alignment, not an independent hearing.
Breaks are by a dynamic programme (phrase ends first; never inside a number with its unit, a fixed phrase or a name). The
clause 'human-reviewed' of R-F1 is NOT met: no human has reviewed these files and they stay a machine draft until one does.

## What of the skill's own film path is reused, and what is not

Reused: `eav.film.CAP_*` limits and `eav.qc.check_captions` (run by `check_captions.py` at the skill's own limit of 20 characters a
second, as an extra check); the skill's FPS (24), libx264 high/yuv420p and CRF-near-lossless conventions, and the idea of
hashing every input into a manifest.
Not reused, and why: `film.assemble_shots` joins clips with xfade overlaps (a hard cut is a 1-frame xfade), adds a title card, logo,
credits card, fade-out and per-scene mixing, and takes lengths in seconds from a scene plan, so the picture length is
sum(frames) minus overlaps; this title needs every shot at exactly timing v4's frame count with no overlap, the title as an
overlay inside shot 01 and an end card that is shot 65. `film.captions` places cues per narration unit with up to 0.3 s lead and
1.0 s hold at 20 characters a second, which breaks the 200 ms rule of R-F1; this title times cues from word alignment. `qc.new_info_gaps`
(R1) measures similarity of zoom/pan-aligned frames at 4 fps; R-D1 here asks for a plain frame-difference aid at 24 fps with
timecodes, so `check_master.py` has its own. The skill's audio mix (`mix.py`, loudness limiting) is not run: the mix does not exist yet.

## Earlier passes

* Fix pass 1 (18 December, early): the EDL, rehearsal and master gate, colour declarations, tests; first source rulings; first
  review state of 18 shots.
* Timing v4 era: `check_master.py` and `make_dryrun.py` (a dry run of 17 finished vector clips and placeholders, 1,053 MB at
  1920x1080) are kept below; `make_dryrun.py` still uses the v4 placeholder recipe and the old narration takes and is not used for
  the film any more. The measured figures are from that v4 dry run.
* Refresh 2 (18 December, midday): the review state rebuilt for 65 shots from the review files of that day, per-build dispositions,
  the shot board, packet counts, the proposed rulings brought up to date.

## Measured dry run (this machine: 4 cores, shared, nice 10, ffmpeg -threads 2, one job at a time)

Placeholders: 17 finished vector clips (the 15 in `look/rollout/clips` plus shots 14 and 21 from `look/rollout/fix`; their frames
were made to timing v3 and were trimmed or last-frame-held to v4 for this dry run only, burnt "DRY RUN"), 35 Earth-plate shots as
held stills burnt "PLACEHOLDER STILL" (newest of plates4 to plates1; moving-clip shots use a still too), 13 grey slates (shots 11,
22, 28, 38, 41, 44, 47, 48, 52, 55, 58, 63 and the end card 65). Audio: the twelve selected takes placed on the master's clock from
the timing table (the preview `narration-preview-v4.mp3` does NOT line up: 521.17 s against a last word at 524.24 s).

| Step | 960x540 | 1920x1080 |
|---|---|---|
| placeholder clips (65) | 230 s | 403 s |
| assemble.py (preset medium, crf 16) | 116 s | 1,027 s |
| check_master.py | not run | 109 s (decode 106 s) |

Files (scratch, not in git): `/tmp/claude-0/s/225564268549/scratchpad/assembly/dryrun-540.mp4` sha256
`8589c765e0dfccad68296583acf90ff670092d890e2f9d9d0a533da775b433ae`; `dryrun-1080.mp4` sha256
`b4f8b4d5f00fb27dfa18f5faa90417c319b104c825ca1132a5e34256b7fa4ffb` (1,053,270,027 bytes); `audio/narration-placed.wav` sha256
`84d8948fa0d55ff8b341e396b7f7997e10723928d4071e340debc226e79c7564`. Manifests beside them. A real assembly of finished 1080 clips
will take about the 1080 build time again (the encode dominates: about 17 minutes; the ultrafast placeholders flatter nothing
here because the master is re-encoded at medium either way) plus the clip checks.

Check on the 1080 dry run (`dryrun-check-report.json`): R-F4 all pass, R-D3 pass (8:50.75), frames pass (12,738), audio pass,
R-D4 from the plan 43.3 % pass; R-D1 aid: 20 static intervals over 6 s (all on placeholders: Earth stills and slates; none on
the 17 diagram clips). That list is the map of where motion is still owed: shots 01-05 (37.5 s together: the MV-1 and MV-2
moving clips and PL-2), 07, 08, 11, 15-16, 18-19, 22, 36, 41, 43-46, 48-50, 52, 54-56, 63, 64. 8 shot starts show no visible
change at the cut (2, 3, 4, 5, 16, 19, 46 and 50: neighbouring shots that share one still, as the plan intends; real clips will
show a change).

