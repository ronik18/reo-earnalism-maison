# Earth stops: final assembly preparation (captions, assemble, check, dry run)

Status of this folder (17 December 2026): tools and tests only. Nothing here is a release candidate, nothing is approved, no
video or audio file is in git. Everything is computed from `timing/timing-v4.json` (64 shots plus the end card, 12,738
frames at 24 fps = 530.75 s) and `docs/media-studio/flagship/earth-stops/direction-manifest-v4.md`.

## Run

    # captions
    python3 captions/make_captions.py            # writes captions/earth-stops-v4.en.srt and .vtt  (--check compares)
    python3 captions/check_captions.py           # text, timing, line, overlap, length rules; exit 0 = machine rules pass

    # master: one finished clip per shot, shot-01.mp4 ... shot-65.mp4, exact frame count, 1920x1080, 24 fps, + one audio file
    python3 assembly/assemble.py --clips DIR --audio MIX.wav --out master.mp4 [--manifest m.json] [--preset medium] [--pad-audio]
    python3 assembly/check_master.py master.mp4 --report check.json [--exclude-shots 34]

    # dry run (animatic): placeholders and placed narration into scratch
    python3 assembly/make_dryrun.py --out DIR/clips1080 --size 1920x1080
    python3 assembly/make_dryrun.py --out DIR/audio --audio-only

    # tests
    /tmp/claude-0/s/225564268549/scratchpad/venv/bin/python -m pytest -p no:cacheprovider --basetemp=<scratch> -q assembly/tests captions/tests

`assemble.py` REFUSES (builds nothing) on a missing shot, a surplus shot number, a clip whose frame count, size, rate or codec is
wrong, a file with no audio, or audio not within 0.1 s of 530.75 s (`--pad-audio` pads a shorter one with silence, never a
longer one). It never re-times, trims, pads or scales a clip. Cuts are hard (no overlap). One re-encode: libx264 high,
yuv420p, 24 fps, 2 s closed GOP, crf 16; AAC 256 kb/s 48 kHz stereo; faststart. The manifest holds every clip's sha256, the
audio's, the master's, the timing file's, the command line and the ffmpeg version. The master's frame count is verified.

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

## What a real assembly still needs

Finished clips for 48 of 65 shots at timing v4's exact frames: the 17 diagram clips must be re-timed to v4 (they are v3 lengths);
the vector shots still to be made (11, 22, 28, 38, 44, 47, 48, 55, 63); the cards 41, 52, 58 and the end card 65 (108 frames); every
Earth plate shot (35) as a finished composite with overlays, and the three moving clips MV-1 (358 frames), MV-2 (226) and MV-3 (418)
that supply shots 01, 02, 05, 07, 13, 37, 59, 61, 64. The title overlay (inside shot 01) and the end
card (shot 65, 108 frames) with credits. The mix: narration, music and sound on the 530.75 s clock (the file `--audio` is
one finished mix, the exact length; the placed narration here has no music, no room tone and no loudness work). The English
captions reviewed by a human, then muxed or uploaded as the sidecar. Shot 34 has no plate until PL-11 is fit.
Then the contract's own checks on the real master: eav audio-check (R-C1), the independent look at R-D1 and R-D4 conditions.
