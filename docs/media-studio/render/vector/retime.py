#!/usr/bin/env python3
"""Re-time every shot spec of the vector lane to the measured narration (timing-v5.json).

  retime.py            rewrite shots/shot-NN.json: duration and cue times from the timing file
  retime.py --check    change nothing; exit 1 if any spec is out of date with the timing file
  retime.py --timing P read another timing file (same schema) instead of the default

Rules (the timing file's own, production/audiovisual/earth-stops/timing/make_timing.py `rules`, read through timing-v1.json):
  - duration = the shot's measured frames / 24, written rounded DOWN to 4 decimals so that Manim, which makes
    ceil(duration * 24) frames, makes exactly `frames` frames.
  - a spoken cue (anchor is a word) moves to the start of the word the plan anchors it on: among the words of the shot
    that equal the anchor (letters and digits only, lower case) the one whose plan offset 0.4 s * index is nearest the
    cue's plan time `t_plan`; its master time minus the shot's start is the new `t`.
    A spoken cue whose anchor is not a word of its shot is refused (ValueError naming the shot, cue and anchor; --check exits
    non-zero) unless the cue carries "unmeasured_ok": "<reason>": it then keeps its plan offset and is listed in the spec's
    `unmeasured_cues` and in its `timing` note.
  - an unspoken cue (anchor "t") keeps its plan offset; if that would break the order of the cues, or run past the end,
    all unspoken cues of the shot are scaled by measured duration / plan duration and then held in order.
  - a cue that shows text never starts later than 2.2 s before the end (kit rule K3: 1.5 s fully visible after the longest, 0.7 s, entrance), any other cue not later than 0.5 s before it; a `dur` that would pass the end is
    shortened (`dur_plan` keeps the plan value). Every such adjustment is written in `retime_log`.
The plan values stay beside the measured ones (`duration_plan`, cue `t_plan`, cue `dur_plan`), so a re-run after a
re-recorded take is mechanical: replace the timing file, run this script. The timing file's sha256 is in `timing_sha256`.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TIMING = ROOT / "production/audiovisual/earth-stops/timing/timing-v5.json"
TIMING_SHA256 = "66f22aa0e15904a34c0125cf386bcc464cc7e38fcc01ebc0a3ae5d345b1bb533"   # the pinned default (timing-v5, plan v4 amendment 4; v5 18 December 2026); main() refuses the default file if its hash differs
SHOTS = HERE / "shots"
FPS = 24
TAIL = 0.5          # latest start of a cue before the end of the shot (s)
TAIL_TEXT = 2.2     # a cue that shows text starts at least this long before the end: longest entrance 0.7 s (shot 62 'moon' label) + 1.5 s fully visible (kit rule K3)
MIN_DUR = 0.6       # a shortened `dur` never goes below this
WORD_STEP = 0.4     # the plan's seconds per word (150 wpm), used only to pick the nearest repeat of an anchor word


def norm(s: str) -> str:
    return re.sub(r"[^0-9a-z]", "", s.lower())


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def floor4(x: float) -> float:
    return math.floor(x * 1e4 + 1e-9) / 1e4


def load_timing(path: Path = TIMING) -> dict:
    t = json.loads(Path(path).read_text(encoding="utf-8"))
    if t.get("schema") != "earth-stops.timing/1" or t.get("fps") != FPS:
        raise SystemExit(f"{path}: not an earth-stops.timing/1 file at {FPS} fps")
    return t


def retime(spec: dict, timing: dict, tsha: str, tname: str = "timing-v5.json") -> dict:
    """Return the retimed copy of one spec (pure; the input is not changed)."""
    s = json.loads(json.dumps(spec))
    n = s["shot"]
    row = next((r for r in timing["shots"] if r["shot"] == n), None)
    if row is None:
        raise SystemExit(f"shot {n}: not in the timing file")
    s.setdefault("duration_plan", spec["duration"])
    plan_dur = float(s["duration_plan"])
    frames = int(row["frames"])
    dur = floor4(frames / FPS)
    start_s = row["start_frame"] / FPS
    words, w_start = timing["words"]["text"], timing["words"]["start_s"]
    w0 = row["first_word"] - 1 if row["words"] else None
    log: list[str] = []
    cues = s["cues"]
    for c in cues:
        c.setdefault("t_plan", c["t"])
        if "dur" in c:
            c.setdefault("dur_plan", c["dur"])
    # 1. spoken cues on their words, unspoken at their plan offset
    t_new: list[float | None] = []
    unmeasured: list[dict] = []
    for i, c in enumerate(cues):
        off = float(c["t_plan"])
        if c["anchor"] == "t":
            t_new.append(None)
            continue
        hits = [j for j in range(row["words"]) if norm(words[w0 + j]) == norm(c["anchor"])] if w0 is not None else []
        if not hits:
            # An anchor that is not a word of its shot: the script's wording changed, or the timing file bounds the shot
            # wrongly. A spoken cue must not pass silently on a guess (review VT-01): refuse, unless the cue itself says,
            # in the spec, why it is not measured ("unmeasured_ok": "<reason>"); it then keeps its plan offset and is listed.
            reason = c.get("unmeasured_ok")
            if not (isinstance(reason, str) and reason.strip()):
                raise ValueError(f"shot {n}: cue {i} ({c['action']}) is anchored on {c['anchor']!r}, which is not a word of the "
                                 f"shot (words {row['first_word']}..{row['first_word'] + row['words'] - 1} in the timing file); "
                                 "fix the anchor or, if the cue cannot be measured, give the cue an 'unmeasured_ok' reason")
            unmeasured.append({"cue": i, "action": c["action"], "anchor": c["anchor"], "reason": reason.strip()})
            log.append(f"anchor {c['anchor']!r} is not a word of the shot (words {row['first_word']}.."
                       f"{row['first_word'] + row['words'] - 1} in the timing file): cue kept at its plan offset (unmeasured_ok)")
            t_new.append(None)
            continue
        j = min(hits, key=lambda j: (abs(WORD_STEP * j - off), j))
        t_new.append(round(w_start[w0 + j] - start_s, 4))
    # 2. unspoken cues: keep the offset; scale all of them together when that breaks the order or the end
    def unspoken(scale):
        return [round(float(c["t_plan"]) * scale, 4) if t is None else t for c, t in zip(cues, t_new)]
    def ok(ts):
        spoken_ok = all(a <= b + 1e-9 for a, b in zip(ts, ts[1:]))
        end_ok = all(t <= dur - TAIL + 1e-9 for t0, t in zip(t_new, ts) if t0 is None)
        return spoken_ok and end_ok
    ts = unspoken(1.0)
    if not ok(ts) and any(t is None for t in t_new):
        sc = dur / plan_dur
        ts = unspoken(sc)
        log.append(f"unspoken cues scaled by {sc:.4f} (measured {dur} s / plan {plan_dur} s)")
    # 3. hold order, keep every cue 0.5 s from the end, shorten a dur that passes the end
    for i in range(1, len(ts)):
        if ts[i] < ts[i - 1]:
            log.append(f"cue {i} ({cues[i]['action']}) held at {ts[i - 1]} to keep the order (word at {ts[i]})")
            ts[i] = ts[i - 1]
    for i, c in enumerate(cues):
        tail = TAIL_TEXT if c.get("text") else TAIL
        latest = round(max(dur - tail, 0.0), 4)
        if ts[i] > latest + 1e-9:
            why = ("a fact must be fully visible for 1.5 s before the end (earlier than its word)" if c.get("text")
                   else f"a reveal needs {TAIL} s before the end")
            log.append(f"cue {i} ({c['action']}) moved from {ts[i]} to {latest}: {why}")
            ts[i] = latest
    for i in range(len(ts) - 2, -1, -1):          # moving the late ones earlier can break the order again
        ts[i] = min(ts[i], ts[i + 1])
    for i, c in enumerate(cues):
        c["t"] = ts[i]
        if "dur_plan" in c:
            room = round(dur - ts[i], 4)
            c["dur"] = round(min(float(c["dur_plan"]), room), 4) if room < float(c["dur_plan"]) else c["dur_plan"]
            if c["dur"] != c["dur_plan"]:
                log.append(f"cue {i} ({c['action']}) dur {c['dur_plan']} shortened to {c['dur']} to end with the shot")
    s["duration"] = dur
    s["frames"] = frames
    s["timing_sha256"] = tsha
    s["timing"] = (f"measured: duration and cue times from {tname} (frames {frames} at {FPS} fps, spoken cues on the "
                   "start of their anchor word, unspoken cues at their plan offset); t_plan, dur_plan and duration_plan keep "
                   "the 150-wpm paper values; re-run retime.py after a re-recorded take")
    if unmeasured:
        s["unmeasured_cues"] = unmeasured
        s["timing"] += ("; NOT MEASURED (kept at the plan offset, reason in unmeasured_cues): "
                        + ", ".join(f"cue {u['cue']} ({u['action']}, anchor {u['anchor']!r})" for u in unmeasured))
    else:
        s.pop("unmeasured_cues", None)
    if log:
        s["retime_log"] = log
    else:
        s.pop("retime_log", None)
    return s


def dumps(spec: dict) -> str:
    return json.dumps(spec, indent=2, ensure_ascii=False) + "\n"


def spec_files() -> list[Path]:
    return sorted(SHOTS.glob("shot-*.json"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="change nothing; exit 1 if a spec is out of date")
    ap.add_argument("--timing", type=Path, default=TIMING)
    a = ap.parse_args(argv)
    timing = load_timing(a.timing)
    tsha = sha256(a.timing)
    if a.timing == TIMING and tsha != TIMING_SHA256:
        raise SystemExit(f"{a.timing.name} has sha256 {tsha[:12]}, the pinned default is {TIMING_SHA256[:12]}: pass --timing to use another file")
    stale, todo = [], []
    for p in spec_files():
        old = json.loads(p.read_text(encoding="utf-8"))
        try:
            new = retime(old, timing, tsha, a.timing.name)
        except ValueError as e:          # a spoken cue whose anchor is gone: refuse before anything is written
            print(f"{p.name}: {e}", file=sys.stderr)
            return 1
        if new != old:
            stale.append(p.name)
            todo.append((p, new))
    if not a.check:
        for p, new in todo:
            p.write_text(dumps(new), encoding="utf-8")
    if a.check:
        if stale:
            print("out of date with the timing file: " + ", ".join(stale))
            return 1
        print(f"all {len(spec_files())} specs match {a.timing.name} (sha256 {tsha[:12]})")
        return 0
    print(f"retimed {len(stale)} of {len(spec_files())} specs to {a.timing.name} (sha256 {tsha[:12]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
