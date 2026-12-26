# Version 8 assembly (master-v23): what is left, how to build, what the release gate needs afterwards

> Update, 25 December: both writers named below as missing now exist (`sound/gemini-review/v23/build_packets.py`,
> `master-v23/write_measurements.py`, 38 offline tests). Only the picture packet `es-v23-video-01` is built and sent;
> the sound result reused is v7's `es-v22-audio-01`, and there is no `es-v23-audio-01`.

Copied from master-v22. Narration, Mix 7, captions v7.6, timing v7, description v11, watermark, frame count 13323 and
`join_end.py` are version 7's. Contract v18. Nothing in master-v22* or master-v23a to d is written by these scripts.

## Changed for version 8

- Picture rows come from four lanes (`take_rows.py`). A shot no lane redrew must still be the clip version 7's edit list
  read, both in the rows and, after the build, in the new edit list.
- Shot 65 was redrawn, so the end sequence is rebuilt: `end_v12.py` is v11's build with the hold taken from the new
  card. Output in `media/end-sequence-v12/`, pinned in `inputs/build-inputs.json`; `SHOT65` in `run_master.py` moved.
  Against v11 only frames 0 to 47 (the hold) differ; the sound is the same v8 stream.
- `joins.py` refuses a join built from a superseded clip. `inputs/joins.json` (written by `joins.py --write`) names by
  sha256 the two clips each join was checked with: every cut that touches a redrawn shot, and the end sequence's hold.
  A clip changed afterwards refuses the build. `--write` also refuses a cut that was continuous in version 7 and is now
  worse, and an end sequence whose held frame is not the shot 65 clip. They are hash and pixel checks, not a review.
- Joins drawn from a neighbouring shot, measured on 25 December (mean frame difference, version 7 to version 8):
  18/19 2.66 to 2.66, 26/27 0.31 to 0.31, 37/38 3.09 to 1.28, 45/46 and 48/49 unchanged, 49/50 3.84 to 3.58,
  50/51 6.01 to 6.09, 51/52 11.74 to 12.10, 64/65 9.59 to 4.11 (the stale join of version 7, repaired),
  hold of 65 in the end sequence 1.04 (version 7's end sequence against the new card: 3.28, refused).
- `run_master.py --build` also refuses before the long encode when the end sequence has no recorded acceptance.

## Before the build

1. Independent reviews accept the clips of lanes b and c (a and d are filed).
2. An independent reviewer accepts `media/end-sequence-v12/earth-end-sequence-v12.mp4`; then record it as
   `files.end_sequence.accepted` in `inputs/build-inputs.json` (the reviewer, date, review file, what was not judged).
3. Add a rights row for the v12 bytes to `rights/assets.json` (the v11 row is the model; the sources are the same apart
   from the card of shot 65 and the two drivers). The rights gate refuses `--build` without it. It is the only one of
   the 13 build inputs it refuses today.
4. Put `media/end-sequence-v12/` in private storage (`eav media-push`, an upload): it is the only copy.
5. From the repository root, `PY` being a Python with numpy, Pillow and cv2:

        $PY -B production/audiovisual/earth-stops/master-v23/take_rows.py
        $PY -B production/audiovisual/earth-stops/master-v23/joins.py --write
        EAV_PY=$PY EAV_SCRATCH=<empty scratch folder> sh production/audiovisual/earth-stops/master-v23/release_build.sh \
            <the four lanes' review files>

   `release_build.sh` records the verdicts, builds, checks, measures R-D4 and, last, uploads `master-v23/media` to
   private storage. It needs 3 GB free in the scratch folder. If lane d changes shot 65 again, delete nothing: build the
   end sequence into a new folder, review it, and move `SHOT65` and the two pins.

## After the build: two records the AI review panel gate reads

Shapes from `skills/earnalism-audiovisual/software/eav/publication_contract.py` (`model_check`, `measurements`).

### 1. Gemini review build record, with `master_duration_s` and `span_s`

Writer: `sound/gemini-review/v23/build_packets.py`. **It does not exist yet.** Make it from
`sound/gemini-review/v22/build_packets.py` (run as `build_packets.py [MASTER] [--short ...]`; it writes `packets/` and
`build-meta.json` beside itself and sends nothing), with these changes:

- ids `es-v23-video-01` and `es-v23-audio-01`, default master `master-v23/media/private-master-v23.mp4`;
- in `meta`: `"master_duration_s"` = the master's duration from ffprobe (13323 frames at 24 fps, 555.125);
- in each entry of `meta["packets"]`: `"span_s": [0.0, master_duration_s]`, the part of this film it covers. The audio
  take with Shorts appended is longer than the span, which the gate allows; the span stays the film.

The v22 builder writes neither field. The gate also needs `schema` ending `.gemini-review-build/1`, `master_sha256`
equal to the film and one entry per `review_id` with the reviewed file's `sha256`. The duration must be within 0.5 s of
the publication package's `video.duration_s`. Every question of the v22 packets is in the committed rubric; keep their
wording. Sending is a paid call: check the standing authority and the ledger first. The gate also reads every other
finished review of these bytes, so an unfavourable one cannot be left out.

### 2. `eav.master-measurements/1`

Writer: **none in the repository.** It needs a small script, `master-v23/write_measurements.py`, run after
`release_build.sh` passes, writing `master-v23/records/measurements-v23.json` with exactly these keys:

    {"schema": "eav.master-measurements/1", "film_sha256": <master sha256>, "result": "PASS",
     "checks": [{"id": "...", "result": "PASS"}, ...],
     "sources": [{"path": "@repo/...", "sha256": "..."}, ...]}

- sources: `master-v23/records/check-master-v23.json` (written by `run_master.py --build` through `check_master.py`;
  has `sha256` and `all_pass`) and `master-v23/records/rd4-v23.json` (written by `measure_rd4.py`; `source_sha256`,
  `pass_by_frame`, `pass_whole_shots`);
- checks: only what those two reports show passing (R-F4, R-D1, R-D3, R-D4 by frame and by whole shots, decode,
  boundaries). The script must refuse if either report names another master or any value is not a pass. The gate
  refuses a JSON source whose `all_pass`, `pass` or `ok` is not true, or whose status-like keys say anything but PASS;
  it does not itself read `pass_by_frame`, so the script must.

The panel entry of the publication contract then cites this file as `measurements` and the build record as each model
check's `build`, and lists under `not_judged` what no reviewer judged.
