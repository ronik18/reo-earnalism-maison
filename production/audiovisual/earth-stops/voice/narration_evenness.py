#!/usr/bin/env python3
"""Evenness of the joined narration: loudness and pace per passage against the median of the twelve.

No listening model noticed a passage raised by 8 dB in the whole-narration control (round r14, check h4), so the
evenness is measured. Each passage is cut out of the joined file by the takes' own lengths and the join gap, and its
integrated loudness is read with ffmpeg ebur128. Limits: no passage more than 2.0 LU from the median loudness, none
more than 15 % from the median words per minute. A passage under 25 words is not rated for pace: its rate is set by
its pauses, not by the reading (passage 5 is a fifteen-word case heading; the absolute 110-190 words a minute of
narration_meters.py still applies to it). Usage: narration_evenness.py JOINED.mp3 [--gap 0.8] [--swap pNN=FILE]
"""
import argparse, json, re, statistics, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAKES = HERE / "takes-20261217"
LU_LIMIT, PACE_LIMIT, PACE_MIN_WORDS = 2.0, 0.15, 25


def seconds(p: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def lufs(joined: Path, start: float, dur: float) -> float:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i",
                          str(joined), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", err)[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("joined", type=Path)
    ap.add_argument("--gap", type=float, default=0.8)
    ap.add_argument("--swap", action="append", default=[], help="pNN=FILE: the joined file holds FILE for that passage")
    ap.add_argument("--extra-gap", action="append", default=[], help="pNN=SECONDS added after that passage")
    ap.add_argument("--version", choices=("4", "5"), default="4", help="4: takes-v4 and passages-v5 (script v7.4); 5: takes-v5 and passages-v6 (script v7.5)")
    args = ap.parse_args()
    sel = json.loads((HERE / "takes-20261217" / f"takes-v{args.version}.json").read_text())["selected"]
    words = {p["id"]: len(p["text"].split()) for p in json.loads((HERE / ("passages-v5.json" if args.version == "4" else "passages-v6.json")).read_text())["passages"]}
    swap = dict(s.split("=", 1) for s in args.swap)
    extra = {k: float(v) for k, v in (s.split("=", 1) for s in args.extra_gap)}
    rows, t = [], 0.0
    for pid in sorted(sel):
        src = Path(swap[pid]) if pid in swap else TAKES / f"{pid}-{sel[pid]}.mp3"
        dur = seconds(src)
        rows.append({"passage": pid, "words": words[pid], "start_s": round(t, 3), "seconds": round(dur, 3),
                     "lufs": lufs(args.joined, t, dur), "wpm": round(words[pid] / dur * 60, 1)})
        t += dur + args.gap + extra.get(pid, 0.0)
    med_l = statistics.median(r["lufs"] for r in rows)
    med_w = statistics.median(r["wpm"] for r in rows if r["words"] >= PACE_MIN_WORDS)
    for r in rows:
        r["lu_from_median"] = round(r["lufs"] - med_l, 2)
        r["pace_from_median"] = round(r["wpm"] / med_w - 1, 3)
        r["pace_rated"] = r["words"] >= PACE_MIN_WORDS
        r["inside"] = abs(r["lu_from_median"]) <= LU_LIMIT and (
            not r["pace_rated"] or abs(r["pace_from_median"]) <= PACE_LIMIT)
    doc = {"joined": args.joined.name, "joined_seconds": round(seconds(args.joined), 3), "laid_out_seconds": round(t - args.gap, 3),
           "limits": {"lu_from_median": LU_LIMIT, "pace_from_median": PACE_LIMIT,
                      "pace_rated_from_words": PACE_MIN_WORDS}, "median_lufs": med_l,
           "median_wpm": med_w, "passages": rows, "all_inside": all(r["inside"] for r in rows)}
    json.dump(doc, sys.stdout, indent=1)
    print()
    return 0 if doc["all_inside"] else 1


if __name__ == "__main__":
    sys.exit(main())
