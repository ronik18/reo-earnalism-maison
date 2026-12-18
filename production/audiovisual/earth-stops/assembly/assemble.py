#!/usr/bin/env python3
"""Assemble the Earth-stops film from the edit decision list (edl-v5.json) and the narration master, on timing v5.

    python3 plan.py --edl edl-v5.json                      # the EDL (what each shot's source is, and its state)

    python3 assemble.py rehearsal --edl edl-v5.json --out rehearsal.mp4 [--captions earth-stops-v5.en.srt] [--crf 20]
    python3 assemble.py master    --edl edl-v5.json --edl-sha256 H --mix FILE --mix-sha256 H --captions SRT
                                  --size 1920x1080 --crf N --preset P --out master.mp4

REHEARSAL builds a timing-true 1920x1080 H.264 file of the whole film with the narration master as the only sound.  A shot
that is READY plays its clip; a shot that is MISSING, STALE or AMBIGUOUS is a plain slate (dark ground, 'SHOT nn - NOT
BUILT' or its state, the shot's narration from the captions, a running frame counter).  Every frame carries the corner mark
'REHEARSAL - NOT A MASTER'.  It is a flow check, never a master and never a release candidate.

MASTER refuses to run (builds nothing) unless every one of the 65 shots is READY (and none is a raw plate or a clip that no
review has accepted, unless --allow-unreviewed-clips), the EDL's sha256 is given and equal, the mix file is given with its
sha256 and equal, the captions file is given, and --size, --crf and --preset are given (the frozen contract fixes H.264/AAC/
faststart and 'the master is 1920x1080 or larger, 16:9'; the size, the quality and the preset are left open and are not chosen
here).  It writes MASTER and MASTER.sidecar.json binding the master's sha256 to the EDL's, every source's, the mix's, the
captions' and the timing's, with the encoder command and versions.

Both modes decode each shot to raw frames and stream them into ONE encoder: no frame of the film is ever stored.  Each shot is
cut to exactly its timing-v5 frame count (a decoder that gives more or fewer frames stops the build), at a constant 24 fps,
with no dropped or duplicated frame.  Sources accepted: finished clips in any container ffmpeg decodes (H.264 mp4, ProRes
mov) at the film size, and PNG frame sequences (scaled to the film size, no crop).  The captions are muxed as a separate
soft subtitle track (mov_text), never burnt in.  Use `taskset -c 0,1 nice -n 15` for the run.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import textwrap
import time
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import plan as P  # noqa: E402

AUDIO_TOL_S = 0.1
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MARK = "REHEARSAL \u2014 NOT A MASTER"
MIN_MASTER = (1920, 1080)
FILM_SHOTS = 65
SLATE_GROUND = "0x15171c"
SRT_TIME = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d{3}) --> (\d+):(\d\d):(\d\d)[,.](\d{3})")


class BuildError(Exception):
    pass


# ---- probes -------------------------------------------------------------------------------------------------------------

def probe(path):
    """{has_audio, duration, + width, height, fps, frames (packets), codec, pix_fmt} of a media file."""
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    out = {"has_audio": any(s["codec_type"] == "audio" for s in d["streams"]),
           "has_subtitles": any(s["codec_type"] == "subtitle" for s in d["streams"]),
           "duration": float(d["format"].get("duration", 0))}
    if v:
        num, den = (int(x) for x in v["r_frame_rate"].split("/"))
        out.update(width=v["width"], height=v["height"], fps=num / den if den else 0.0, codec=v["codec_name"],
                   pix_fmt=v.get("pix_fmt"), frames=int(v.get("nb_read_packets") or 0))
    if v:
        out.update(color_range=v.get("color_range"), color_space=v.get("color_space"), color_primaries=v.get("color_primaries"),
                   color_transfer=v.get("color_transfer"))
    return out


def audio_problem(audio_info, master_s, pad=False):
    if not audio_info["has_audio"]:
        return "the audio file has no audio stream"
    d = audio_info["duration"]
    if d > master_s + AUDIO_TOL_S:
        return f"audio is {d:.3f} s, longer than the master's {master_s:.3f} s by more than {AUDIO_TOL_S} s"
    if d < master_s - AUDIO_TOL_S and not pad:
        return f"audio is {d:.3f} s, shorter than the master's {master_s:.3f} s by more than {AUDIO_TOL_S} s"
    return None


def ffmpeg_version():
    return subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]


# ---- captions ---------------------------------------------------------------------------------------------------------

def parse_srt(text):
    """[{start, end, text}] in seconds.  Blocks without a timing row are ignored (the checker, not this, validates)."""
    cues = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        rows = block.split("\n")
        for i, r in enumerate(rows):
            m = SRT_TIME.search(r)
            if m:
                g = [int(x) for x in m.groups()]
                cues.append({"start": g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, "end": g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000,
                             "text": " ".join(x.strip() for x in rows[i + 1:] if x.strip())})
                break
    return cues


def cues_for_shot(cues, start_s, end_s):
    """The caption words that begin inside [start_s, end_s)."""
    return " ".join(c["text"] for c in cues if start_s <= c["start"] < end_s)


# ---- the EDL ------------------------------------------------------------------------------------------------------------

def load_edl(path):
    edl = json.loads(Path(path).read_text(encoding="utf-8"))
    if edl.get("schema") != "earth-stops.edl/1":
        raise BuildError("not an earth-stops EDL")
    pos = 0
    for r in edl["shots"]:
        if r["start_frame"] != pos:
            raise BuildError(f"shot {r['shot']}: starts at frame {r['start_frame']}, the shot before ends at {pos}")
        pos += r["frames"]
    if pos != edl["timing"]["master_frames"]:
        raise BuildError("the EDL's shots do not add up to the timing's master frames")
    return edl


def check_inputs(edl, timing_file, hash_file=P.sha256):
    """The files the EDL was built from are still the same bytes: timing, and the narration master named in it."""
    if hash_file(timing_file) != edl["timing"]["sha256"]:
        raise BuildError(f"{Path(timing_file).name} has changed since the EDL was written")
    n = edl["narration"]
    if hash_file(n["file"]) != n["sha256"]:
        raise BuildError("the narration master has changed since the EDL was written")


def verify_sources(edl, hash_file=P.sha256):
    """Re-hash every source of a READY shot against the EDL; [] when all agree, else the refusal reasons."""
    bad = []
    for r in edl["shots"]:
        s = r.get("source")
        if r["state"] != "READY" or not s:
            continue
        if s["form"] == "video":
            if hash_file(s["path"]) != s["sha256"]:
                bad.append(f"shot {r['shot']:02d}: {s['folder']}/{s['file']} is not the file the EDL recorded (sha256 differs)")
        else:
            for num, want in s["files"].items():
                f = Path(s["path"]) / (s["pattern"] % int(num))
                if not f.is_file() or hash_file(f) != want:
                    bad.append(f"shot {r['shot']:02d}: {f.name} is not the frame the EDL recorded")
                    break
    return bad


def review_pin_drift(edl, review_file=None, rulings_file=None, hash_file=P.sha256):
    """Reasons the review-state.json or source-rulings.json on disk is not the one the EDL was built from; [] when both agree.
    A null `review_state` pin (no file when the EDL was built) is a reason; a null `rulings` pin agrees only with an absent file."""
    review_file = Path(review_file or P.REVIEW_STATE)
    rulings_file = Path(rulings_file or P.RULINGS)
    bad = []
    pin = edl.get("review_state")
    if not pin:
        bad.append("the EDL pins no review-state.json (none existed when it was built); rebuild the EDL")
    elif not review_file.is_file():
        bad.append(f"{review_file.name} is missing; the EDL was built from it")
    elif hash_file(review_file) != pin["sha256"]:
        bad.append(f"{review_file.name} has changed since the EDL was written (sha256 differs); rebuild the EDL")
    pin = edl.get("rulings")
    if pin:
        if not rulings_file.is_file():
            bad.append(f"{rulings_file.name} is missing; the EDL was built from it")
        elif hash_file(rulings_file) != pin["sha256"]:
            bad.append(f"{rulings_file.name} has changed since the EDL was written (sha256 differs); rebuild the EDL")
    elif rulings_file.is_file():
        bad.append(f"{rulings_file.name} exists now but the EDL was built without it; rebuild the EDL")
    return bad


def current_review_refusals(edl, review_file=None):
    """Re-read each READY shot's selected build from the CURRENT review-state.json (plan.review_of, the reader the EDL used).
    A build whose disposition now is not what the EDL recorded, or is a NOT_ACCEPTED one (sent back, superseded, rebuilt), is refused
    whatever --allow-unreviewed-clips says; the other non-acceptances are left to the EDL-recorded check, which that flag overrides."""
    review_file = Path(review_file or P.REVIEW_STATE)
    try:
        state = P.read_json_file(review_file, "review")
    except P.PlanError as e:
        return [f"{e}; no shot's current review can be checked"]
    if not review_file.is_file():
        return [f"{review_file.name} is missing, so no shot's current review can be checked"]
    bad = []
    for r in edl["shots"]:
        s = r.get("source")
        if r["state"] != "READY" or not s or s.get("form") != "video":
            continue
        cur, code, text, _ = P.review_of(r["shot"], s["sha256"], state)
        if cur != s.get("review"):
            bad.append(f"shot {r['shot']:02d}: build {s['sha256'][:12]} is {cur} in the current {review_file.name}, the EDL recorded "
                       f"{s.get('review')}; rebuild the EDL")
        elif cur == "NOT_ACCEPTED":
            bad.append(f"shot {r['shot']:02d}: build {s['sha256'][:12]} is now {code} in the current {review_file.name}: {text}")
    return bad


def master_refusals(edl, edl_file, edl_sha_given, mix, mix_sha_given, captions, size, crf, preset, allow_unreviewed,
                    hash_file=P.sha256, review_file=None, rulings_file=None):
    """Every reason master mode must not run; [] means it may."""
    bad = review_pin_drift(edl, review_file, rulings_file, hash_file)
    if not bad:
        bad += current_review_refusals(edl, review_file)
    states = {k: v for k, v in edl["shots_by_state"].items() if k != "READY" and v}
    if len(edl["shots"]) != FILM_SHOTS:
        bad.append(f"the EDL has {len(edl['shots'])} shots, the film has {FILM_SHOTS}")
    for k, v in states.items():
        bad.append(f"{k} shots: {v}")
    if not edl_sha_given:
        bad.append("--edl-sha256 not given")
    elif hash_file(edl_file) != edl_sha_given:
        bad.append(f"the EDL file's sha256 is {hash_file(edl_file)}, not the {edl_sha_given} given")
    if not mix or not mix_sha_given:
        bad.append("--mix and --mix-sha256 are both required")
    elif not Path(mix).is_file():
        bad.append(f"the mix file {mix} does not exist")
    elif hash_file(mix) != mix_sha_given:
        bad.append(f"the mix file's sha256 is {hash_file(mix)}, not the {mix_sha_given} given")
    if not captions:
        bad.append("--captions not given")
    elif not Path(captions).is_file():
        bad.append(f"the captions file {captions} does not exist")
    if size is None:
        bad.append("--size not given (the contract says 1920x1080 or larger, 16:9; it is not chosen here)")
    else:
        if size[0] < MIN_MASTER[0] or size[1] < MIN_MASTER[1]:
            bad.append(f"--size {size[0]}x{size[1]} is below the contract's 1920x1080")
        if size[0] * 9 != size[1] * 16:
            bad.append(f"--size {size[0]}x{size[1]} is not 16:9")
    if crf is None or preset is None:
        bad.append("--crf and --preset are both required (not chosen here)")
    for r in edl["shots"]:
        s = r.get("source")
        if r["state"] == "READY" and s:
            if s.get("raw_plate"):
                bad.append(f"shot {r['shot']:02d}: its source is a raw moving plate (frames without the overlay), not a finished shot")
            if s.get("review") != "ACCEPTED" and not allow_unreviewed:
                bad.append(f"shot {r['shot']:02d}: no review has accepted this clip ({s.get('review')}); --allow-unreviewed-clips overrides")
    return bad


# ---- commands -----------------------------------------------------------------------------------------------------------

def _scale(size, conv):
    """The one conversion to the film's yuv420p, bt709, limited range.  `conv` is the source's declared conversion (from its tags
    or from a colour ruling); the input matrix and range are always stated, never left to ffmpeg's guess."""
    w, h = size
    inp = ""
    if conv.get("in_matrix"):
        inp += f":in_color_matrix={conv['in_matrix']}"
    inp += f":in_range={conv['in_range']}"
    return (f"scale={w}:{h}:flags=lanczos+accurate_rnd+full_chroma_int{inp}:out_color_matrix=bt709:out_range=tv,"
            f"format=yuv420p")


def decoder_cmd(row, size, threads=1):
    """ffmpeg command writing exactly row['frames'] raw yuv420p frames at the film size to stdout."""
    s, n = row["source"], row["frames"]
    col = s.get("colour") or {}
    conv = col.get("conversion")
    if not conv:
        raise BuildError(f"shot {row['shot']:02d}: the source has no declared colour conversion (untagged and no colour ruling)")
    declared = col.get("declared") or col
    if declared.get("primaries") not in P.SDR_PRIMARIES or declared.get("transfer") not in P.SDR_TRANSFER:
        raise BuildError(f"shot {row['shot']:02d}: unsupported primaries/transfer {declared.get('primaries')}/{declared.get('transfer')} "
                         "(the film is SDR bt709; no gamut or transfer conversion is made)")
    base = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-threads", str(threads)]
    if s["form"] == "video":
        vf = f"trim=start_frame={s['in_frame']}:end_frame={s['in_frame'] + n},setpts=PTS-STARTPTS,{_scale(size, conv)}"
        cmd = base + ["-i", s["path"], "-vf", vf]
    else:
        cmd = base + ["-framerate", str(P.FPS), "-start_number", str(s["first_file_number"]), "-i",
                      str(Path(s["path"]) / s["pattern"]), "-vf", _scale(size, conv)]
    return cmd + ["-an", "-fps_mode", "passthrough", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "yuv420p", "pipe:1"]


def _font_px(size, divisor, floor=8):
    return max(floor, size[1] // divisor)


def _textfile(dirpath, name, text):
    p = Path(dirpath) / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def slate_texts(row, narration, size):
    """(title, detail, narration lines) of a slate."""
    st = row["state"]
    title = f"SHOT {row['shot']:02d} \u2014 " + ("NOT BUILT" if st == "MISSING" else st)
    detail = [f"state {st}; plan: {row.get('expects') or '-'}"]
    for r in row.get("reasons", [])[:4]:
        detail.append(f"{r['code']}: {r['text']}")
    wrap = max(30, size[0] // 22)
    nar = textwrap.fill(narration, wrap) if narration else "(no narration in this shot)"
    return title, "\n".join(textwrap.fill(d, wrap + 12, subsequent_indent="  ") for d in detail), nar


def slate_cmd(row, narration, size, tmp):
    n = row["frames"]
    title, detail, nar = slate_texts(row, narration, size)
    f_t = _textfile(tmp, f"s{row['shot']}-t.txt", title)
    f_d = _textfile(tmp, f"s{row['shot']}-d.txt", detail)
    f_n = _textfile(tmp, f"s{row['shot']}-n.txt", nar)
    f_c = _textfile(tmp, f"s{row['shot']}-c.txt", f"frame %{{eif:n:d}} of {n}   (film frame {row['start_frame']} + n)")
    w, h = size
    dt = (f"drawtext=fontfile={FONT_BOLD}:textfile={f_t}:expansion=none:fontcolor=white:fontsize={_font_px(size, 12)}:x={w // 20}:y={h // 8},"
          f"drawtext=fontfile={FONT}:textfile={f_d}:expansion=none:fontcolor=0xaab0bb:fontsize={_font_px(size, 45)}:line_spacing=4:x={w // 20}:y={h * 3 // 10},"
          f"drawtext=fontfile={FONT}:textfile={f_n}:expansion=none:fontcolor=0xe6e6e6:fontsize={_font_px(size, 38)}:line_spacing=6:x={w // 20}:y={h * 11 // 20},"
          f"drawtext=fontfile={FONT}:textfile={f_c}:fontcolor=0xe0b040:fontsize={_font_px(size, 40)}:x={w // 20}:y={h * 9 // 10},"
          f"scale=out_color_matrix=bt709:out_range=tv,format=yuv420p")
    return ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-f", "lavfi", "-i", f"color=c={SLATE_GROUND}:s={w}x{h}:r={P.FPS}",
            "-vf", dt, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "yuv420p", "pipe:1"]


def mark_filter(size, tmp):
    f = _textfile(tmp, "mark.txt", MARK)
    return (f"drawtext=fontfile={FONT_BOLD}:textfile={f}:expansion=none:fontcolor=white:fontsize={_font_px(size, 36)}:"
            f"box=1:boxcolor=black@0.7:boxborderw={max(2, size[1] // 180)}:x={size[0] // 60}:y={size[1] // 60}")


def limiter_levels(bits=8):
    """(luma_min, luma_max, chroma_min, chroma_max) of legal (limited) range at `bits`: 16-235 / 16-240 at 8 bits, scaled for more."""
    s = 1 << (bits - 8)
    return 16 * s, 235 * s, 16 * s, 240 * s


def limiter_filter(bits=8):
    """The declared legal-range limiter, applied to the film's frames just before the delivery encode (rehearsal and master alike).
    It clips only values outside the legal range; in-range values pass unchanged."""
    ly0, ly1, lc0, lc1 = limiter_levels(bits)
    return f"lutyuv=y='clip(val,{ly0},{ly1})':u='clip(val,{lc0},{lc1})':v='clip(val,{lc0},{lc1})'"


def limiter_record(bits=8):
    ly0, ly1, lc0, lc1 = limiter_levels(bits)
    return {"name": "legal-range clip", "bit_depth": bits, "luma": [ly0, ly1], "chroma": [lc0, lc1], "filter": limiter_filter(bits),
            "position": "on the decoded frames, immediately before the delivery encode, after the shots are joined"}


OOR_SAMPLE_EVERY = 48       # one frame in 48 (every 2 s) of the encoded file


def measure_out_of_range(path, size, every=OOR_SAMPLE_EVERY, bits=8):
    """REPORT figure for the whole-film review (not a pass/fail threshold): the share of pixels outside the legal range on frames
    sampled from the ENCODED file: {sampled_frames, luma_share, chroma_share, any_share, ...}.  Chroma counts every U and V sample."""
    import numpy as np
    ly0, ly1, lc0, lc1 = limiter_levels(bits)
    w, h = size
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-i", str(path), "-map", "0:v:0", "-vf",
           f"select=not(mod(n\\,{every})),format=yuv420p", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "pipe:1"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise BuildError("could not sample the encoded file for the level report: " + r.stderr.decode(errors="replace")[-200:])
    fb = w * h * 3 // 2
    n = len(r.stdout) // fb
    ly = lc = ny = nc = 0
    for i in range(n):
        f = np.frombuffer(r.stdout, np.uint8, fb, i * fb)
        y, c = f[: w * h], f[w * h:]
        ly += int(((y < ly0) | (y > ly1)).sum())
        lc += int(((c < lc0) | (c > lc1)).sum())
        ny += y.size
        nc += c.size
    ys, cs = (ly / ny if ny else None), (lc / nc if nc else None)
    return {"sampled_frames": n, "sample_every_frames": every, "luma_out_of_range_share": ys, "chroma_out_of_range_share": cs,
            "any_sample_out_of_range_share": ((ly + lc) / (ny + nc) if ny else None),
            "note": "report figure on the encoded file for the whole-film review; not a pass/fail threshold"}


REHEARSAL_STAMP = "REHEARSAL, NOT A RELEASE MASTER: a flow check; never a release candidate"
OVERRIDE_STAMP = ("NOT A RELEASE MASTER: built with --allow-unreviewed-clips, so at least one clip has no independent clip acceptance; "
                  "this file is a rehearsal-grade draft")


def release_status(edl, mode, allow_unreviewed, slates=()):
    """{release_master, stamp}: a plain statement carried by the sidecar of every output.  Only a master built without the override,
    with every shot's clip accepted and no slate, is a release master candidate."""
    unreviewed = [r["shot"] for r in edl["shots"] if (r.get("source") or {}).get("review") != "ACCEPTED"]
    if mode == "rehearsal":
        return {"release_master": False, "stamp": REHEARSAL_STAMP}
    if slates or allow_unreviewed and unreviewed:
        return {"release_master": False, "stamp": OVERRIDE_STAMP, "shots_without_clip_acceptance": unreviewed, "slates": list(slates)}
    return {"release_master": True, "stamp": None}


def encoder_cmd(size, audio, out, master_s, preset, crf, threads, captions=None, vf=None):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{size[0]}x{size[1]}",
           "-framerate", str(P.FPS), "-i", "pipe:0", "-i", str(audio)]
    if captions:
        cmd += ["-i", str(captions)]
    cmd += ["-map", "0:v:0", "-map", "1:a:0"] + (["-map", "2:s:0"] if captions else [])
    if vf:
        cmd += ["-vf", vf]
    cmd += ["-af", f"apad=whole_dur={master_s:.6f},atrim=0:{master_s:.6f},aresample=48000",
            "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-preset", preset, "-crf", str(crf),
            "-r", str(P.FPS), "-g", str(2 * P.FPS), "-keyint_min", str(P.FPS), "-sc_threshold", "0",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2"]
    if captions:
        cmd += ["-c:s", "mov_text", "-metadata:s:s:0", "language=eng"]
    return cmd + ["-movflags", "+faststart", "-threads", str(threads), str(out)]


# ---- the build ----------------------------------------------------------------------------------------------------------

def stream_shot(cmd, nbytes_frame, n_frames, sink, label):
    """Run `cmd`, copy exactly n_frames frames of nbytes_frame bytes to sink; BuildError on a short or long stream or a failure."""
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err)
        want, got = nbytes_frame * n_frames, 0
        while got < want:
            chunk = p.stdout.read(min(1 << 22, want - got))
            if not chunk:
                break
            sink.write(chunk)
            got += len(chunk)
        extra = p.stdout.read(1)
        p.stdout.close()
        rc = p.wait()
        if got != want or extra:
            err.seek(0)
            raise BuildError(f"{label}: the decoder gave {got / nbytes_frame:.2f} frames, the timing needs exactly {n_frames}"
                             + (" (and more after)" if extra else "") + f"; {err.read().decode(errors='replace')[-300:]}")
        if rc != 0:
            err.seek(0)
            raise BuildError(f"{label}: decoder exit {rc}: {err.read().decode(errors='replace')[-300:]}")


def plays_clip(r, mode, include_rebuilt):
    """True when the shot's clip (not a slate) goes into the file."""
    if r["state"] == "READY":
        return True
    return bool(include_rebuilt and mode == "rehearsal" and r["state"] == "STALE" and r.get("source")
                and all(x["code"] in P.REBUILT_CODES for x in r["reasons"]))


def run_build(edl, mode, audio, out, size, preset, crf, threads, captions_srt=None, include_rebuilt=False, log=print):
    """Decode every shot and stream the frames into one encoder.  Returns {command, wall_seconds, slates}."""
    master_s = edl["timing"]["master_frames"] / P.FPS
    cues = parse_srt(Path(captions_srt).read_text(encoding="utf-8")) if captions_srt else []
    fbytes = size[0] * size[1] * 3 // 2
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    slates = []
    t0 = time.time()
    with tempfile.TemporaryDirectory(dir=str(out.parent)) as tmp:
        vf = limiter_filter() + ("," + mark_filter(size, tmp) if mode == "rehearsal" else "")
        cmd = encoder_cmd(size, audio, out, master_s, preset, crf, threads, captions_srt, vf)
        enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for r in edl["shots"]:
                use_clip = plays_clip(r, mode, include_rebuilt)
                if use_clip:
                    c = decoder_cmd(r, size, threads=1)
                else:
                    start_s = r["start_frame"] / P.FPS
                    c = slate_cmd(r, cues_for_shot(cues, start_s, start_s + r["frames"] / P.FPS), size, tmp)
                    slates.append(r["shot"])
                stream_shot(c, fbytes, r["frames"], enc.stdin, f"shot {r['shot']:02d}")
                log(f"  shot {r['shot']:02d} {'clip ' if use_clip else 'SLATE'} {r['frames']:4d} frames")
            enc.stdin.close()
        except BaseException:
            try:
                enc.stdin.close()
            except Exception:
                pass
            enc.kill()
            enc.wait()
            raise
        if enc.wait() != 0:
            raise BuildError(f"the encoder exited {enc.returncode}")
    return {"command": cmd, "wall_seconds": round(time.time() - t0, 1), "slates": slates}


def verify_output(path, master_frames, master_s, expect_subs):
    i = probe(path)
    if i["frames"] != master_frames:
        raise BuildError(f"the file has {i['frames']} frames, timing says {master_frames}")
    if abs(i["fps"] - P.FPS) > 1e-6:
        raise BuildError(f"the file is {i['fps']:g} fps")
    want = {"color_range": "tv", "color_space": "bt709", "color_primaries": "bt709", "color_transfer": "bt709"}
    got = {k: i.get(k) for k in want}
    if got != want:
        raise BuildError(f"the file is not tagged bt709 limited range explicitly: {got}")
    if abs(i["duration"] - master_s) > 0.05:
        raise BuildError(f"the file is {i['duration']:.3f} s, timing says {master_s:.3f} s")
    if expect_subs and not i["has_subtitles"]:
        raise BuildError("the captions track is missing from the file")
    return i


def _common(a):
    edl_file = Path(a.edl)
    edl = load_edl(edl_file)
    timing_file = P.EARTH / "timing" / edl["timing"]["file"]
    check_inputs(edl, timing_file)
    return edl_file, edl


def cmd_rehearsal(a):
    edl_file, edl = _common(a)
    size = tuple(int(x) for x in a.size.split("x"))
    master_s = edl["timing"]["master_frames"] / P.FPS
    audio = edl["narration"]["file"]
    ap_ = audio_problem(probe(audio), master_s)
    if ap_:
        print("REFUSED:", ap_)
        return 1
    bad = verify_sources(edl)
    if bad:
        print(f"REFUSED: {len(bad)} source(s) differ from the EDL; nothing was built")
        for b in bad:
            print("  -", b)
        return 1
    drift = review_pin_drift(edl)
    for d in drift:
        print("NOTICE (rehearsal only; a master would refuse):", d)
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        res = run_build(edl, "rehearsal", audio, a.out, size, a.preset, a.crf, a.threads, a.captions, a.include_rebuilt_clips)
        info = verify_output(a.out, edl["timing"]["master_frames"], master_s, bool(a.captions))
    except BuildError as e:
        print("FAILED:", e)
        return 2
    out = Path(a.out)
    side = out.with_suffix(".sidecar.json")
    side.write_text(json.dumps(_sidecar("rehearsal", out, info, size, a, edl, edl_file, res, drift), indent=1) + "\n", encoding="utf-8")
    print(f"rehearsal {a.out}: {info['frames']} frames, {info['duration']:.3f} s, {len(res['slates'])} slates {res['slates']}, "
          f"{res['wall_seconds']} s, sha256 {P.sha256(a.out)}")
    print("REHEARSAL - not a master, not a release candidate")
    if drift:
        print(f"NOTICE: this rehearsal ran on an EDL whose review-state/rulings pin is out of date ({len(drift)} difference(s) above); rebuild the EDL first")
    return 0


def cmd_master(a):
    edl_file, edl = _common(a)
    size = tuple(int(x) for x in a.size.split("x")) if a.size else None
    bad = master_refusals(edl, edl_file, a.edl_sha256, a.mix, a.mix_sha256, a.captions, size, a.crf, a.preset, a.allow_unreviewed_clips)
    if not bad:
        bad = verify_sources(edl)
    master_s = edl["timing"]["master_frames"] / P.FPS
    if not bad:
        ap_ = audio_problem(probe(a.mix), master_s)
        if ap_:
            bad.append(ap_)
    if bad:
        print(f"REFUSED: {len(bad)} problem(s); nothing was built")
        for b in bad:
            print("  -", b)
        return 1
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = Path(a.out)
    try:
        res = run_build(edl, "master", a.mix, out, size, a.preset, a.crf, a.threads, a.captions)
        info = verify_output(out, edl["timing"]["master_frames"], master_s, True)
    except BuildError as e:
        print("FAILED:", e)
        return 2
    sidecar = _sidecar("master", out, info, size, a, edl, edl_file, res, [], started)
    side = out.with_suffix(".sidecar.json")
    side.write_text(json.dumps(sidecar, indent=1) + "\n", encoding="utf-8")
    print(f"built {out} ({info['frames']} frames) in {res['wall_seconds']} s; sidecar {side}")
    print(sidecar["stamp"] if not sidecar["release_master"] else "release master candidate: still needs the independent whole-film review")
    return 0


def _sidecar(mode, out, info, size, a, edl, edl_file, res, drift, started=None):
    """The output's manifest: hashes, the declared limiter, the measured out-of-range share (a report figure), and the plain stamp."""
    sources = {f"{r['shot']:02d}": {k: r["source"][k] for k in ("lane", "folder", "form", "sha256", "pattern", "in_frame", "out_frame", "review", "colour") if k in r["source"]}
               | ({"files_sha256": r["source"]["files"]} if r["source"]["form"] != "video" else {})
               for r in edl["shots"] if r.get("source") and r["state"] == "READY"}
    allow = bool(getattr(a, "allow_unreviewed_clips", False))
    status = release_status(edl, mode, allow, res["slates"])
    try:
        oor = measure_out_of_range(out, size)
    except BuildError as e:
        oor = {"error": str(e)}
    audio = a.mix if mode == "master" else edl["narration"]["file"]
    caps = getattr(a, "captions", None)
    sc = {"schema": "earth-stops.master-sidecar/1", "kind": mode.upper(), "built_utc": started or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
          "wall_seconds": res["wall_seconds"], **status,
          "master": {"file": out.name, "sha256": P.sha256(out), "bytes": out.stat().st_size, "frames": info["frames"],
                     "size": list(size), "crf": a.crf, "preset": a.preset},
          "edl": {"file": Path(edl_file).name, "sha256": P.sha256(edl_file)},
          "timing": edl["timing"], "mix": {"file": Path(audio).name, "sha256": P.sha256(audio)},
          "captions": ({"file": Path(caps).name, "sha256": P.sha256(caps), "muxed_as": "mov_text soft track, not burnt in"} if caps else None),
          "narration_master": edl["narration"], "sources": sources, "slates": res["slates"],
          "allow_unreviewed_clips": allow, "pin_drift": list(drift),
          "limiter": limiter_record(), "out_of_range_report": oor,
          "encoder": {"ffmpeg_version": ffmpeg_version(), "command": res["command"]}}
    return sc


# ---- the levels check on a rehearsal file (shot 25 and another diagram shot; shot 24's sky) ------------------------------

VECTOR = P.ROOT / "docs/media-studio/render/vector"
LEVEL_TOL = 1.0                        # code values
GROUND_PATCH = (10, 40, 800, 1100)     # rows, columns: the middle of the top edge, clear of the corner mark, stars are rarer than the median
SKY_PATCH = (60, 140, 800, 1100)


def _hex(c):
    return [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def designed_ground(ground="G-space", params=VECTOR / "finish-params.json"):
    g = json.loads(Path(params).read_text(encoding="utf-8"))["grounds"][ground]
    return {"top": g["top"], "bottom": g["bottom"]}


def expected_ycc(ground, row, height=1080):
    """The designed ground at a frame row (a vertical gradient between its top and bottom colours, the lane's own recipe) as the
    film's 8-bit limited-range BT.709 Y, Cb, Cr."""
    t, b = _hex(ground["top"]), _hex(ground["bottom"])
    v = row / height
    r, g, bl = (t[i] * (1 - v) + b[i] * v for i in range(3))
    kr, kb = 0.2126, 0.0722
    y = kr * r + (1 - kr - kb) * g + kb * bl
    return (16 + 219 * y, 128 + 224 * (bl - y) / (2 * (1 - kb)), 128 + 224 * (r - y) / (2 * (1 - kr)))


def frame_planes(path, n, size=(1920, 1080)):
    """(Y, Cb, Cr) of decoded frame n as yuv420p planes, levels untouched."""
    w, h = size
    out = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-i", str(path), "-vf", f"select=eq(n\\,{n})",
                          "-frames:v", "1", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                         capture_output=True, check=True).stdout
    import numpy as np
    a = np.frombuffer(out, np.uint8)
    if a.size != w * h * 3 // 2:
        raise BuildError(f"{path}: frame {n} could not be read")
    return (a[:w * h].reshape(h, w), a[w * h:w * h * 5 // 4].reshape(h // 2, w // 2), a[w * h * 5 // 4:].reshape(h // 2, w // 2))


def patch_median(planes, box):
    import numpy as np
    r0, r1, c0, c1 = box
    return tuple(float(np.median(pl[a0:a1, b0:b1])) for pl, (a0, a1, b0, b1) in
                 zip(planes, [(r0, r1, c0, c1), (r0 // 2, r1 // 2, c0 // 2, c1 // 2), (r0 // 2, r1 // 2, c0 // 2, c1 // 2)]))


def levels_report(edl, video, vector=VECTOR, include_rebuilt=False):
    """Decode the rehearsal's frames and compare: the space ground of shot 25 and of one other diagram shot with the diagram lane's
    designed value (within LEVEL_TOL code values), and shot 24's sky with its source (same tolerance)."""
    rows = {r["shot"]: r for r in edl["shots"]}
    rep = {"tolerance_code_values": LEVEL_TOL, "ground": {}, "sky_shot_24": None, "ok": True}
    ground = designed_ground(params=vector / "finish-params.json")
    rep["designed_ground"] = ground
    # the other diagram shot: a READY one (a clip a review accepted) before any rebuilt-and-played one, lowest shot number first
    cands = [n for n, r in sorted(rows.items(), key=lambda kv: (kv[1]["state"] != "READY", kv[0])) if n != 25 and plays_clip(r, "rehearsal", include_rebuilt) and (r.get("source") or {}).get("lane") == "vector"
             and json.loads((vector / "shots" / f"shot-{n:02d}.json").read_text()).get("finish", {}).get("ground") == "G-space"]
    picks = [25] + cands[:1]
    for n in picks:
        r = rows[n]
        if not plays_clip(r, "rehearsal", include_rebuilt):
            rep["ground"][str(n)] = {"tested": False, "why": f"shot {n} is {r['state']} in this rehearsal (a slate)"}
            rep["ok"] = False
            continue
        planes = frame_planes(video, r["start_frame"])
        meas = patch_median(planes, GROUND_PATCH)
        want = expected_ycc(ground, (GROUND_PATCH[0] + GROUND_PATCH[1]) / 2)
        diff = [round(m - w, 2) for m, w in zip(meas, want)]
        ok = all(abs(d) <= LEVEL_TOL for d in diff)
        rep["ground"][str(n)] = {"tested": True, "measured_ycbcr": meas, "designed_ycbcr_bt709_limited": [round(x, 2) for x in want],
                                 "difference": diff, "ok": ok}
        rep["ok"] &= ok
    r24 = rows.get(24)
    if r24 and plays_clip(r24, "rehearsal", include_rebuilt):
        src = r24["source"]["path"]
        a = patch_median(frame_planes(src, r24["source"]["in_frame"]), SKY_PATCH)
        b = patch_median(frame_planes(video, r24["start_frame"]), SKY_PATCH)
        diff = [round(y - x, 2) for x, y in zip(a, b)]
        ok = all(abs(d) <= LEVEL_TOL for d in diff)
        rep["sky_shot_24"] = {"tested": True, "source_ycbcr": a, "rehearsal_ycbcr": b, "difference": diff, "ok": ok}
        rep["ok"] &= ok
    else:
        rep["sky_shot_24"] = {"tested": False, "why": f"shot 24 is {r24['state'] if r24 else 'absent'} in this rehearsal"}
        rep["ok"] = False
    return rep


def cmd_levels(a):
    edl = load_edl(a.edl)
    rep = levels_report(edl, a.video, include_rebuilt=a.include_rebuilt_clips)
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1))
    return 0 if rep["ok"] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    sub = ap.add_subparsers(dest="mode", required=True)
    r = sub.add_parser("rehearsal")
    r.add_argument("--edl", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--captions")
    r.add_argument("--size", default="1920x1080")
    r.add_argument("--preset", default="fast")
    r.add_argument("--crf", type=int, default=20)
    r.add_argument("--threads", type=int, default=2)
    r.add_argument("--include-rebuilt-clips", action="store_true",
                   help="play a clip whose only problem is 'rebuilt since its review' instead of a slate (still burnt as a rehearsal)")
    lv = sub.add_parser("check-levels")
    lv.add_argument("--edl", required=True)
    lv.add_argument("--video", required=True)
    lv.add_argument("--report")
    lv.add_argument("--include-rebuilt-clips", action="store_true", help="as the rehearsal was built")
    m = sub.add_parser("master")
    m.add_argument("--edl", required=True)
    m.add_argument("--edl-sha256")
    m.add_argument("--mix")
    m.add_argument("--mix-sha256")
    m.add_argument("--captions")
    m.add_argument("--size")
    m.add_argument("--preset")
    m.add_argument("--crf", type=int)
    m.add_argument("--threads", type=int, default=2)
    m.add_argument("--allow-unreviewed-clips", action="store_true")
    m.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        return {"rehearsal": cmd_rehearsal, "master": cmd_master, "check-levels": cmd_levels}[a.mode](a)
    except BuildError as e:
        print("REFUSED:", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
