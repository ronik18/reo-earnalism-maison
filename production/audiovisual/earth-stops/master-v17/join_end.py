#!/usr/bin/env python3
"""assembly/assemble.py `master`, with the end sequence joined and the logo watermark laid in the same, single encode.
    python3 -B join_end.py PLAN.json master ...the assembler's own arguments...
The patched assembly copy named in PLAN is imported and every one of its refusals still runs; only these change:
the last shot is cut before its closing fade and the end sequence's frames follow it into the same encoder; the sound is the
mix cut at the same frame, then the end sequence's sound; the watermark graph of scripts/watermark.py follows the limiter.
The mix is silent from the last word on (its score was faded there), so the film's own score (the music stem the end sequence
already uses) is carried from the credits card to the glimpse; the closing hold before the card stays silent (contract es15).
    python3 -B join_end.py PLAN.json audio OUT.m4a      the sound alone, as the master will carry it, for the loudness check"""
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
PLAN = json.loads(Path(sys.argv[1]).read_text())
sys.path.insert(0, PLAN["asm"])
sys.path.insert(0, PLAN["scripts"])
import assemble as A      # noqa: E402
import watermark as W     # noqa: E402

FILM = PLAN["film_frames"]                     # the film's frames kept, closing fade cut
TOTAL = FILM + PLAN["end"]["frames"]
FPS = A.P.FPS
orig_stream, orig_encoder, orig_verify, orig_sidecar = A.stream_shot, A.encoder_cmd, A.verify_output, A._sidecar


class Head:
    """Passes the first n bytes on and drops the rest."""
    def __init__(self, sink, n):
        self.sink, self.left = sink, n

    def write(self, b):
        if self.left > 0:
            self.sink.write(b[:self.left])
            self.left -= len(b)


def stream_shot(cmd, nbytes, n, sink, label):
    if label != f"shot {PLAN['last_shot']:02d}":
        return orig_stream(cmd, nbytes, n, sink, label)
    orig_stream(cmd, nbytes, n, Head(sink, nbytes * (n - PLAN["trim_frames"])), label)
    end = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-i", PLAN["end"]["file"], "-an", "-vf", "format=yuv420p",
           "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "pipe:1"]
    orig_stream(end, nbytes, PLAN["end"]["frames"], sink, "end sequence")


STEREO = "aresample=48000,aformat=channel_layouts=stereo"


def lead_input():
    """The stem passage that ends where the glimpse's own passage begins, plus 0.5 s to cross-fade with it."""
    b = PLAN["bridge"]
    seconds = (b["end_frame"] - b["start_frame"]) / FPS
    return ["-ss", f"{b['glimpse_in_s'] - seconds:.6f}", "-t", f"{seconds + 0.5:.6f}", "-i", b["file"]]


def audio_graph(mix, end, lead):
    """[a] from the input numbers of the mix, the end sequence and the stem passage.  The glimpse fades in over 0.5 s and the
    same stem passage fades out over the same 0.5 s (both linear), so the score runs through the join unchanged."""
    b = PLAN["bridge"]
    film_s, end_s = FILM / FPS, PLAN["end"]["frames"] / FPS
    seconds = (b["end_frame"] - b["start_frame"]) / FPS
    return [
        f"[{mix}:a]{STEREO},apad=whole_dur={film_s:.6f},atrim=0:{film_s:.6f},asetpts=PTS-STARTPTS[a_film]",
        f"[{end}:a]{STEREO},apad=whole_dur={end_s:.6f},atrim=0:{end_s:.6f},asetpts=PTS-STARTPTS[a_end]",
        "[a_film][a_end]concat=n=2:v=0:a=1[a_joined]",
        f"[{lead}:a]{STEREO},volume={b['gain_db']}dB,afade=t=in:d={b['fade_in_s']},afade=t=out:st={seconds:.6f}:d=0.5,"
        f"adelay={b['start_frame'] * 48000 // FPS}S:all=1[a_lead]",
        "[a_joined][a_lead]amix=inputs=2:duration=first:normalize=0[a]",
    ]


def encoder_cmd(size, audio, out, master_s, preset, crf, threads, captions=None, vf=None):
    cmd = orig_encoder(size, audio, out, TOTAL / FPS, preset, crf, threads, captions, vf)
    paths, _ = W.assets(*size, PLAN["wm_dir"])
    at = cmd.index("-map")                     # the outputs' first option: the added inputs go before it
    first = cmd[:at].count("-i")
    cmd[at:at] = ["-i", PLAN["end"]["file"], *lead_input(), *W.inputs(paths)]
    off = W.parse_ranges(",".join(PLAN["mark_off"]))
    graph = ";".join([f"[0:v]{vf}[lim]",
                      W.filtergraph(*size, in_label="lim", first_input=first + 2, out_label="wm", off=off),
                      *audio_graph(1, first, first + 1)])
    for flag in ("-vf", "-af"):
        i = cmd.index(flag)
        del cmd[i:i + 2]
    cmd[cmd.index("0:v:0")] = "[wm]"
    cmd[cmd.index("1:a:0")] = "[a]"
    i = cmd.index("-map")
    cmd[i:i] = ["-filter_complex", graph]
    return cmd


def verify_output(path, master_frames, master_s, expect_subs):
    return orig_verify(path, TOTAL, TOTAL / FPS, expect_subs)


def sidecar(*args):
    sc = orig_sidecar(*args)
    # The assembler's own statement stands (master v15 forced it to false).  It covers the film's clips only, so the end sequence
    # joined here must carry its own recorded acceptance (build-inputs.json, end_sequence.accepted), or the file is not a candidate.
    if not PLAN.get("end_acceptance") and sc.get("release_master"):
        sc.update(release_master=False, stamp="NOT A RELEASE MASTER: the end sequence has no recorded independent acceptance")
    sc.update(
              film_frames=FILM, trimmed_fade_frames=PLAN["trim_frames"], end_sequence=PLAN["end"]["record"],
              watermark=PLAN["watermark"], end_card_score={k: v for k, v in PLAN["bridge"].items() if k != "file"})
    return sc


A.stream_shot, A.encoder_cmd, A.verify_output, A._sidecar = stream_shot, encoder_cmd, verify_output, sidecar

def audio_only(out):
    return subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", PLAN["mix"], "-i",
                           PLAN["end"]["file"], *lead_input(), "-filter_complex", ";".join(audio_graph(0, 1, 2)), "-map", "[a]",
                           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", out]).returncode


if __name__ == "__main__":
    sys.exit(audio_only(sys.argv[3]) if sys.argv[2] == "audio" else A.main(sys.argv[2:]))
