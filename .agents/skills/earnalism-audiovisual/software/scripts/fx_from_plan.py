#!/usr/bin/env python3
"""Build each scene's `cue --fx` file from the approved shot plans and a folder of CC0 sound files.

The shot plans list the sounds a shot needs (`sound.sfx`); `qc sound_on_picture` (R4) fails the film unless each is
placed over that shot. This script turns the plan into the placement:

  * a sound's file is its name lower-cased, apostrophes dropped, every other run of non-alphanumerics one hyphen
    (`low men's chuckles` -> `low-mens-chuckles.wav`);
  * a file of at least BED_MIN_S seconds is an ambience bed: shots that list it (gaps up to BED_BRIDGE_S) share one
    entry, a run near the scene edge reaching it (EDGE_FILL_S), so ambience covers most of the scene;
    one entry from the first shot's start to the last shot's end, faded in/out, chained when longer than the file;
  * a shorter file is foley: one entry from just after each listing shot starts, as long as the sound or the shot;
  * levels are relative to the scene's own narration (RMS of its voiced frames), so the sounds sit under the voice
    whatever the voice level: ambience `--amb-below` dB, foley `--foley-below` dB under it. The cue's
    ambience bus ducks under the voice again, and the cue refuses a mix outside the 16-18 dB music margin.

    python3 fx_from_plan.py --root <title root> --film 1 --sfx <dir> [--out <dir>] [--scene ID ...]

Writes `<out>/<scene>.fx.json` ({"ambience": [...], "foley": [...]}, absolute paths) and prints the sounds with no
file. A name with no file is an error (exit 1): fix the library, never drop the sound.
"""
import argparse
import json
import re
import sys
import wave
from pathlib import Path

import numpy as np

BED_MIN_S, MERGE_GAP_S, CHAIN_OVERLAP_S = 30.0, 1.0, 2.0
AMBIENCE_TARGET = 0.8   # cue.AMBIENCE_MIN_SHARE: the house target
BED_BRIDGE_S, EDGE_FILL_S = 8.0, 6.0   # a bed carries across a gap this short (ambience rarely stops mid-scene); a run within this of the scene edge reaches it
FADE_IN_S, FADE_OUT_S = 1.2, 1.5


def sound_file_stem(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower().replace("'", "").replace("’", ""))
    return s.strip("-")


def wav_seconds(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def voiced_rms_db(path: Path) -> float:
    """RMS (dBFS) of the loud frames of a wav: 50 ms frames within 15 dB of the 95th-percentile frame."""
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "24000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    n = 1200
    fr = x[: len(x) // n * n].reshape(-1, n)
    r = np.sqrt((fr ** 2).mean(axis=1) + 1e-12)
    top = np.percentile(r, 95)
    loud = r[r > top * 10 ** (-15 / 20)]
    return float(20 * np.log10(np.sqrt((loud ** 2).mean()) + 1e-12))


def merge_runs(spans: list, gap: float = MERGE_GAP_S) -> list:
    """[(start, end)] sorted, runs closer than `gap` merged."""
    out = []
    for a, b in sorted(spans):
        if out and a - out[-1][1] <= gap:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def bed_entries(path: Path, run: tuple, file_s: float, scene_s: float, gain: float, name: str) -> list:
    a, b = run
    b = min(b + 0.4, scene_s)           # a little past the last shot: the cut is soft, the next scene's tail takes over
    out, at, start = [], max(0.0, a - 0.3), 0.0
    while at < b - 0.05:
        dur = min(file_s - start, b - at)
        last = at + dur >= b - 1e-6
        out.append({"path": str(path), "sfx": name, "at": round(at, 3), "start": round(start, 3), "dur": round(dur, 3),
                    "gain_db": round(gain, 2), "fin": FADE_IN_S if not out else CHAIN_OVERLAP_S,
                    "fout": FADE_OUT_S if last else CHAIN_OVERLAP_S})
        if last:
            break
        at += dur - CHAIN_OVERLAP_S
        start = 0.0
    return out


def dominant_bed(fx: dict):
    """The ambience name that covers most of a scene's fx, or None."""
    cover = {}
    for e in fx.get("ambience") or []:
        cover[e["sfx"]] = cover.get(e["sfx"], 0.0) + e["dur"]
    return max(cover, key=cover.get) if cover else None


def build(shot_plan: dict, files: dict, voice_db: float, amb_below: float, foley_below: float,
          fallback: tuple = None) -> tuple:
    """(fx dict, missing names). `files` maps sound name -> (Path, seconds) for the names that have a file.
    `fallback` = (name, path, seconds): a bed laid under the whole scene when its plan lists no ambience, so the film
    never drops to silence (the previous scene's dominant bed: the place does not change on a cut)."""
    scene_s = float(shot_plan["seconds"])
    by_name, missing = {}, []
    for sh in sorted(shot_plan["shots"], key=lambda s: s["n"]):
        for name in (sh.get("sound") or {}).get("sfx") or []:
            if name not in files:
                if name not in missing:
                    missing.append(name)
                continue
            by_name.setdefault(name, []).append((float(sh["start"]), float(sh["end"])))
    amb, foley = [], []
    for name, spans in by_name.items():
        path, secs = files[name]
        if secs >= BED_MIN_S:
            runs = merge_runs(spans, BED_BRIDGE_S)
            if runs[0][0] <= EDGE_FILL_S:
                runs[0] = (0.0, runs[0][1])
            if scene_s - runs[-1][1] <= EDGE_FILL_S:
                runs[-1] = (runs[-1][0], scene_s)
            for run in runs:
                amb += bed_entries(path, run, secs, scene_s, voice_db - amb_below, name)
        else:
            for a, b in spans:
                at = a + 0.25
                dur = min(secs, max(0.3, b - at), scene_s - at)
                if dur > 0.05:
                    foley.append({"path": str(path), "sfx": name, "at": round(at, 3), "dur": round(dur, 3),
                                  "gain_db": round(voice_db - foley_below, 2), "fin": 0.02,
                                  "fout": round(min(0.6, dur / 2), 3)})
    covered = sum(e["dur"] for e in amb)
    if amb and covered < AMBIENCE_TARGET * scene_s:   # still thin: the scene's main bed runs from its first listing to the scene's end
        main = dominant_bed({"ambience": amb})
        path, secs = files[main]
        first = min(e["at"] for e in amb if e["sfx"] == main)   # never before the plan first lists it: day and night must not mix
        amb = [e for e in amb if e["sfx"] != main] + bed_entries(path, (first + 0.3, scene_s), secs, scene_s, voice_db - amb_below, main)
    if not amb and fallback:
        name, path, secs = fallback
        amb = bed_entries(path, (0.0, scene_s), secs, scene_s, voice_db - amb_below, name)
    key = lambda e: e["at"]
    return {"ambience": sorted(amb, key=key), "foley": sorted(foley, key=key)}, missing


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--film", type=int, default=1)
    ap.add_argument("--sfx", required=True, help="folder of CC0 wavs named by sound_file_stem")
    ap.add_argument("--out")
    ap.add_argument("--scene", action="append")
    ap.add_argument("--amb-below", type=float, default=26.0)
    ap.add_argument("--foley-below", type=float, default=23.0)
    a = ap.parse_args()
    root = Path(a.root)
    film = root / "film" / f"film-{a.film:02d}"
    out = Path(a.out) if a.out else film / "audio" / "fx"
    out.mkdir(parents=True, exist_ok=True)
    sfx = Path(a.sfx)
    stems = {p.stem: p for p in sfx.glob("*.wav")}
    bad, prev_bed = {}, None
    for plan_path in sorted((film / "shots").glob("*.json")):
        if plan_path.name.endswith((".input.json", ".timing.json")) or ".input" in plan_path.name:
            continue
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        if "shots" not in plan or (a.scene and plan.get("scene_id") not in a.scene):
            continue
        sid = plan["scene_id"]
        names = {n for sh in plan["shots"] for n in (sh.get("sound") or {}).get("sfx") or []}
        files = {n: (stems[sound_file_stem(n)], wav_seconds(stems[sound_file_stem(n)]))
                 for n in names if sound_file_stem(n) in stems}
        voice = film / "voice" / f"{sid}.wav"
        vdb = voiced_rms_db(voice)
        fb = None
        if prev_bed and sound_file_stem(prev_bed) in stems:
            fb = (prev_bed, stems[sound_file_stem(prev_bed)], wav_seconds(stems[sound_file_stem(prev_bed)]))
        fx, missing = build(plan, files, vdb, a.amb_below, a.foley_below, fb)
        prev_bed = dominant_bed(fx) or prev_bed
        for n in missing:
            bad.setdefault(n, []).append(sid)
        (out / f"{sid}.fx.json").write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{sid}: voice {vdb:.1f} dBFS, {len(fx['ambience'])} ambience, {len(fx['foley'])} foley")
    if bad:
        print("NO FILE for: " + "; ".join(f"{n} ({','.join(v)})" for n, v in bad.items()), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
