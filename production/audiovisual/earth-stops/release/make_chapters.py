#!/usr/bin/env python3
"""DRAFT v1, not reviewed, not approved.

Derive the YouTube chapter list of the Earth flagship film from the timing file and the scene list of the frozen
contract. Deterministic: the same inputs give the same bytes, except the single `made_at` field, which is given on the
command line (or read from the clock when it is not).

Rules (YouTube's own, as `skills/earnalism-audiovisual/software/eav/social.py` states them): at least three chapters,
the first at 0:00, each at least 10 seconds long. A chapter starts at the first frame of the first shot of its scene.
A scene shorter than ten seconds (measured between the whole-second labels YouTube would read) is merged into the
scene after it and keeps the earlier scene's title; a short last scene is merged into the one before it.

Usage, from the repository root:
    python3 -I production/audiovisual/earth-stops/release/make_chapters.py --made-at 2026-12-18T08:45:57Z
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
TITLE_ROOT = HERE.parent
DEFAULT_TIMING = TITLE_ROOT / "timing" / "timing-v7.json"
DEFAULT_CONTRACT = TITLE_ROOT / "prove" / "contract-v3.json"
DEFAULT_OUT = HERE / "chapters-v2.json"      # chapters-v1.json (timing v5) is kept as history

STATUS = "DRAFT v1, not reviewed, not approved"
MIN_CHAPTERS = 3
MIN_CHAPTER_S = 10.0
MAX_TITLE = 50

# Viewer-facing chapter titles, one per scene of the contract. Each is the scene's subject in words the script
# itself uses (its section headings and its sentences); none states a result the script does not state.
TITLES = {
    "es01": "Standing on the equator",
    "es02": "The question, exactly",
    "es03": "Case one: the ground stops",
    "es04": "Case two: a slow fade",
    "es05": "Case three: no spin left",
    "es06": "Case three: the sky",
    "es07": "Case three: how hot and how cold",
    "es08": "Case three: the weather",
    "es09": "Case three: the magnetic field",
    "es10": "Case three: the sea and the Moon",
    "es11": "Case three: the satellites",
    "es12": "Could anything do this?",
    "es13": "The answer",
    "es14": "The real Earth today",
    "es15": "The ending",
}

_SHOTS = re.compile(r"\(shots? (\d+)(?: to (\d+))?\)")


def stamp(seconds: float) -> str:
    """m:ss or h:mm:ss, the same format as eav.social.stamp (whole seconds, rounded down)."""
    s = int(seconds)
    h, m, s = s // 3600, s % 3600 // 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO))
    except ValueError:
        return path.name


def scene_shots(contract: dict) -> list[tuple[str, int, int]]:
    """(scene id, first shot, last shot) in contract order, read from each scene's expectation text."""
    out = []
    for sc in contract["scenes"]:
        m = _SHOTS.search(sc["expectation"])
        if not m:
            raise ValueError(f"scene {sc['scene']}: no shot range in its expectation")
        a = int(m.group(1))
        b = int(m.group(2) or a)
        if b < a:
            raise ValueError(f"scene {sc['scene']}: shot range runs backwards")
        out.append((sc["scene"], a, b))
    return out


def build(timing: dict, contract: dict, made_at: str, titles: dict | None = None,
          inputs: dict | None = None) -> dict:
    titles = TITLES if titles is None else titles
    fps = timing["fps"]
    shots = {s["shot"]: s for s in timing["shots"]}
    scenes = scene_shots(contract)
    ids = [s[0] for s in scenes]
    if sorted(ids) != sorted(titles):
        raise ValueError(f"scene ids and title table differ: {sorted(set(ids) ^ set(titles))}")
    for sid, title in titles.items():
        if len(title) > MAX_TITLE or "<" in title or ">" in title or not title.strip():
            raise ValueError(f"title of {sid} breaks the title rule: {title!r}")
    last_shot = max(shots)
    film_end = shots[last_shot]["end_frame"] / fps
    groups = []
    for sid, a, b in scenes:
        if a not in shots or b not in shots:
            raise ValueError(f"scene {sid}: shot missing from the timing file")
        start = shots[a]["start_frame"] / fps
        groups.append({"scenes": [sid], "title": titles[sid], "first_shot": a, "last_shot": b, "start_s": start})
    for prev, nxt in zip(groups, groups[1:]):
        if prev["last_shot"] + 1 != nxt["first_shot"]:
            raise ValueError(f"shots are not contiguous between {prev['scenes'][-1]} and {nxt['scenes'][0]}")
    if groups[0]["start_s"] != 0:
        raise ValueError("the first scene does not start at frame 0")

    def label_len(i: int) -> int:
        end = int(film_end) if i + 1 == len(groups) else int(groups[i + 1]["start_s"])
        return end - int(groups[i]["start_s"])

    changed = True
    while changed and len(groups) > 1:
        changed = False
        for i in range(len(groups)):
            if label_len(i) < MIN_CHAPTER_S:
                if i + 1 < len(groups):      # merge forward, keep this scene's title
                    groups[i]["scenes"] += groups[i + 1]["scenes"]
                    groups[i]["last_shot"] = groups[i + 1]["last_shot"]
                    del groups[i + 1]
                else:                        # last one is short: merge backward, keep the earlier title
                    groups[i - 1]["scenes"] += groups[i]["scenes"]
                    groups[i - 1]["last_shot"] = groups[i]["last_shot"]
                    del groups[i]
                changed = True
                break
    chapters = []
    for i, g in enumerate(groups):
        chapters.append({
            "index": i + 1,
            "start_s": round(g["start_s"], 6),
            "label": stamp(g["start_s"]),
            "title": g["title"],
            "scenes": g["scenes"],
            "first_shot": g["first_shot"],
            "last_shot": g["last_shot"],
            "length_s_at_labels": label_len(i),
        })
    doc = {
        "schema": "earth-stops.chapters/1",
        "status": STATUS,
        "made_at": made_at,
        "note": (f"Planned times from {Path((inputs or {}).get('timing', {}).get('path', 'timing-v5.json')).name} (the plan of the assembled film), not measured on a master: "
                 "no master exists. Redo against the master before upload."),
        "inputs": inputs or {},
        "fps": fps,
        "film_end_s": round(film_end, 6),
        "film_end_label": stamp(film_end),
        "rules": {"min_chapters": MIN_CHAPTERS, "min_chapter_s": MIN_CHAPTER_S, "max_title_chars": MAX_TITLE,
                  "first_label": "0:00", "label_rounding": "down to whole seconds",
                  "merge_rule": "a scene under 10 s between labels is merged into the next scene (title of the earlier "
                                "scene); a short last scene is merged into the one before"},
        "chapters": chapters,
        "youtube_text": "\n".join(f"{c['label']} {c['title']}" for c in chapters),
    }
    problems = validate(doc)
    if problems:
        raise ValueError("chapter rules broken: " + "; ".join(problems))
    return doc


def validate(doc: dict) -> list[str]:
    """Problems against YouTube's chapter rules and this file's own; empty when none. Pure."""
    out = []
    ch = doc.get("chapters")
    if not isinstance(ch, list) or len(ch) < MIN_CHAPTERS:
        return [f"fewer than {MIN_CHAPTERS} chapters"]
    end = doc.get("film_end_s")
    if not isinstance(end, (int, float)) or not math.isfinite(end) or end <= 0:
        return ["film_end_s missing or not a positive number"]
    if ch[0].get("start_s") != 0 or ch[0].get("label") != "0:00":
        out.append("the first chapter is not at 0:00")
    prev = None
    for i, c in enumerate(ch):
        s, label, title = c.get("start_s"), c.get("label"), c.get("title")
        if not isinstance(s, (int, float)) or not math.isfinite(s) or s < 0:
            out.append(f"chapter {i + 1}: start_s is not a non-negative number")
            continue
        if not isinstance(label, str) or not re.fullmatch(r"\d+:\d{2}(?::\d{2})?", label) or label != stamp(s):
            out.append(f"chapter {i + 1}: label {label!r} is not the stamp of start_s")
        if not isinstance(title, str) or not title.strip() or len(title) > MAX_TITLE or "<" in title or ">" in title:
            out.append(f"chapter {i + 1}: title missing, over {MAX_TITLE} characters or with an angle bracket")
        if prev is not None and s <= prev:
            out.append(f"chapter {i + 1}: starts at or before the chapter before it")
        prev = s
    if prev is not None and prev >= end:
        out.append("the last chapter does not start before the end of the film")
    labels = [int(c["start_s"]) for c in ch if isinstance(c.get("start_s"), (int, float))]
    for i, a in enumerate(labels):
        b = int(end) if i + 1 == len(labels) else labels[i + 1]
        if b - a < MIN_CHAPTER_S:
            out.append(f"chapter {i + 1}: shorter than {MIN_CHAPTER_S:g} s between its label and the next")
    text = doc.get("youtube_text")
    if text != "\n".join(f"{c.get('label')} {c.get('title')}" for c in ch):
        out.append("youtube_text does not equal the chapter lines")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--timing", type=Path, default=DEFAULT_TIMING)
    ap.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--made-at", default=None, help="UTC time stamp to record; the clock is read when absent")
    a = ap.parse_args(argv)
    made_at = a.made_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    timing = json.loads(a.timing.read_text(encoding="utf-8"))
    contract = json.loads(a.contract.read_text(encoding="utf-8"))
    inputs = {"timing": {"path": rel(a.timing), "sha256": sha256_file(a.timing)},
              "contract": {"path": rel(a.contract), "sha256": sha256_file(a.contract)}}
    doc = build(timing, contract, made_at, inputs=inputs)
    a.out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(doc["youtube_text"])
    print(f"film end {doc['film_end_label']} ({doc['film_end_s']} s); {len(doc['chapters'])} chapters; wrote {rel(a.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
