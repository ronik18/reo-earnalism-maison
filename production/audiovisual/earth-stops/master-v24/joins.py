#!/usr/bin/env python3
"""Refuses a join built from a superseded clip (lesson of 25 December 2026: shot 65 still dissolved from the old shot 64,
and the end sequence holds a frame of shot 65).

inputs/joins.json names, by sha256, the two clips each join was checked with: every cut that touches a redrawn shot, and
the end sequence's hold of shot 65.  A clip changed since (either side) refuses the build until that join is rebuilt or
looked at again and written afresh.

    joins.py --write [--ruled "NN:reason" ...]   after take_rows.py: measure each such cut and record it (python -B)
    joins.py                                     check the register against the rows in inputs/picture-fixes.json

--write refuses a cut that was continuous in version 8 (mean difference under CONTINUOUS) and is now worse, unless it is
ruled with a reason: that is what a clip drawn from a superseded neighbour looks like.  It also refuses an end sequence
whose held frame is not frame HOLD_FRAME of the shot 65 clip in use.  run_master.py runs the check on the edit list itself.
These are pixel and hash checks; they accept no clip.  Needs numpy and ffmpeg."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
V = Path(__file__).resolve().parent
E = V.parent
BASE_EDL = E / "master-v23/edl/edl-v23-master.json"        # version 8: every shot no lane redrew keeps its clip
REGISTER = V / "inputs/joins.json"
END, END_FROM, HOLD_FRAME = "end", 65, 179                  # end_sequence.py holds the card 0.545 s before its end
CONTINUOUS = 16.0      # version 8's dissolves and match cuts measured 0.3 to 11.7; its hard cuts 15.9 and more
SLACK = 1.0            # mean difference, and percentage points of pixels changed, a continuous cut may lose
HOLD_MAX = 1.8         # held frame against its source: the right card 1.0, version 8's card against version 8's 3.3


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def base_clips(edl=BASE_EDL):
    """{shot: (path, sha256, frames)} of an edit list; a path of another checkout is read under this one."""
    out = {}
    for s in json.loads(Path(edl).read_text())["shots"]:
        p = s["source"]["path"]
        q = Path(p) if Path(p).is_file() else E / p[p.find("media/"):]
        out[int(s["shot"])] = (q, s["source"]["sha256"], s["frames"])
    return out


def in_use():
    """Version 8's clips with the rows (accepted and pending) of inputs/picture-fixes.json over them."""
    clips = base_clips()
    d = json.loads((V / "inputs/picture-fixes.json").read_text())
    for r in d["rows"] + d["pending"]:
        clips[r["shot"]] = (E / "media" / r["folder"] / r["file"], r["sha256"], clips[r["shot"]][2])
    return clips


def end_pin():
    """(path, sha256, record) of the end sequence build-inputs.json pins."""
    f = json.loads((V / "inputs/build-inputs.json").read_text())["files"]["end_sequence"]
    p = E / f["path"]
    return p, f["sha256"], json.loads(p.with_suffix(".json").read_text())


def cuts(clips, base):
    """The cuts that touch a redrawn shot, as (m, m + 1)."""
    new = {n for n in clips if clips[n][1] != base[n][1]}
    return [(n - 1, n) for n in sorted(clips) if n - 1 in clips and (n in new or n - 1 in new)]


def problems(clips, base, register, end_sha, record):
    """Why the build may not go on. `clips` and `base` are {shot: (path, sha256, frames)}."""
    rows = {(r["from"], r["to"]): r for r in register.get("joins", [])}
    bad = []
    for m, n in cuts(clips, base) + [(END_FROM, END)]:
        r = rows.get((m, n))
        want = (clips[m][1], end_sha if n == END else clips[n][1])
        if not r:
            bad.append(f"join {m} to {n}: not checked (joins.py --write)")
        elif (r["from_sha256"], r["to_sha256"]) != want:
            bad.append(f"join {m} to {n}: checked with a superseded clip; rebuild the join or check it again")
    held = [s for s in record.get("sources", []) if s.get("role") == "hold_frame_of"]
    if not held or held[0]["sha256"] != clips[END_FROM][1]:
        bad.append("the end sequence holds a superseded clip of shot 65: rebuild it (master-v24d/end_v13.py) and pin it")
    return bad


def frame(path, n):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-vf",
                          f"select=eq(n\\,{n}),scale=480:270:in_color_matrix=bt709", "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(270, 480, 3).astype(np.int16)


def differ(a, b):
    """(mean absolute difference, per cent of pixels changed by more than 40 in any channel)."""
    d = np.abs(a - b)
    return [round(float(d.mean()), 2), round(float((d.max(axis=2) > 40).mean() * 100), 2)]


def worse(v7, now):
    return v7[0] < CONTINUOUS and (now[0] > v7[0] + SLACK or now[1] > v7[1] + SLACK)


def measure(clips, base, end_path, end_sha, ruled):
    rows, bad, cache = [], [], {}

    def at(c, n):
        if (c[1], n) not in cache:
            cache[c[1], n] = frame(c[0], n)
        return cache[c[1], n]

    for m, n in cuts(clips, base):
        for c in (clips[m], clips[n]):
            if not c[0].is_file() or sha(c[0]) != c[1]:
                bad.append(f"join {m} to {n}: {c[0].name} is missing or not the recorded clip")
        if bad:
            continue
        v7 = differ(at(base[m], base[m][2] - 1), at(base[n], 0))
        now = differ(at(clips[m], clips[m][2] - 1), at(clips[n], 0))
        row = {"from": m, "to": n, "kind": "continuous" if v7[0] < CONTINUOUS else "cut", "from_sha256": clips[m][1],
               "to_sha256": clips[n][1], "v8": v7, "v9": now}
        if worse(v7, now):
            if n in ruled:
                row["ruled"] = ruled[n]
            else:
                bad.append(f"join {m} to {n}: was continuous in version 8 ({v7}) and is worse now ({now})")
        rows.append(row)
    hold = differ(frame(end_path, 0), at(clips[END_FROM], HOLD_FRAME))
    if hold[0] > HOLD_MAX:
        bad.append(f"the end sequence's held frame is not the shot 65 clip in use (difference {hold})")
    rows.append({"from": END_FROM, "to": END, "kind": "hold", "from_sha256": clips[END_FROM][1], "to_sha256": end_sha,
                 "hold_difference": hold})
    return rows, bad


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--ruled", action="append", default=[], metavar="NN:reason", help="NN is the shot after the cut")
    a = ap.parse_args()
    clips, base = in_use(), base_clips()
    end_path, end_sha, record = end_pin()
    if not end_path.is_file() or sha(end_path) != end_sha:
        print("REFUSED: the pinned end sequence is missing or not the recorded file")
        return 1
    if a.write:
        ruled = {int(n): why for n, _, why in (x.partition(":") for x in a.ruled) if why}
        rows, bad = measure(clips, base, end_path, end_sha, ruled)
        bad += problems(clips, base, {"joins": rows}, end_sha, record)
        if not bad:
            REGISTER.write_text(json.dumps({"schema": "earth-stops.master-v24.joins/1", "joins": rows}, indent=1) + "\n")
            print(f"{len(rows)} joins recorded")
    else:
        register = json.loads(REGISTER.read_text()) if REGISTER.is_file() else {}
        bad = problems(clips, base, register, end_sha, record)
    for line in bad:
        print("REFUSED:", line)
    if not bad:
        print("joins ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
