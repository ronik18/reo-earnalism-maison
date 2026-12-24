#!/usr/bin/env python3
"""The text half of the Earth film's release pack for private master V14: chapters, the caption copy and one metadata
file per asset and platform (skills/earnalism-audiovisual/references/release-pack.md). No network.

    python3 -I production/audiovisual/earth-stops/release/make_pack.py

Writes chapters-v4.json, earth-stops.en.srt, demand.json and metadata/*.json. It refuses if a chapter start is not a
shot cut of V14 or the caption file is not the pinned one. Nothing here is reviewed, approved or published.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = HERE.parent
MASTER_SHA = "822418adf58a9efdc8df70fc33122f0d28818f522186111444ef6f5568c6d33e"
MASTER_FILE = "master-v14/media/private-master-v14.mp4"
SRT = TITLE / "captions/earth-stops-v7.5.en.srt"
SRT_SHA = "cfa0a9c5c0aa37d73b8e46bad3f777e92b7058d4f0bbbc2a4b5eaec525eb47a6"
EDL = TITLE / "master-v14/edl/edl-v14-master.json"
SECONDS = 555.125


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def put(path: Path, doc) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def chapters() -> str:
    old = json.loads((HERE / "chapters-v2.json").read_text())
    starts = {s["shot"]: s["start_frame"] for s in json.loads(EDL.read_text())["shots"]}
    out = []
    for c in old["chapters"]:
        if starts[c["first_shot"]] != round(c["start_s"] * 24):
            raise SystemExit(f"chapter {c['title']!r} does not start on its shot cut in V14")
        out.append({k: c[k] for k in ("index", "start_s", "label", "title", "first_shot")})
    text = "\n".join(f"{c['label']} {c['title']}" for c in out)
    put(HERE / "chapters-v4.json", {
        "schema": "earth-stops.chapters/1", "status": "checked against the shot cuts of V14; not reviewed",
        "master_sha256": MASTER_SHA, "film_seconds": SECONDS, "film_end_label": "9:15",
        "edl_sha256": sha(EDL), "chapters": out, "youtube_text": text})
    return text


UPLOAD = {"made_for_kids": False, "altered_or_synthetic_content": True, "website_link": None,
          "publication": "not authorised; the owner's release decision and timing"}

YOUTUBE = {"altered_or_synthetic_label": "ON: the owner's decision of 24 December 2026 (docs/media-studio/OWNER_AMENDMENTS_20261223.md section BQ)",
           "first_visibility": "private", "allow_embedding": True,
           "public_only_after": "every guardrail passes on this exact file and video ID (OWNER_AMENDMENTS_20261223.md CH for the film; the owner for Shorts)"}

CREDITS = json.loads((TITLE / "rights/disclosure.json").read_text(encoding="utf-8"))["description_credits"]
# The Shorts use no photograph and no 2012 composite, so those two credit lines and the film's source pointer are left out.
SHORT_CREDITS = [c for c in CREDITS if not c.startswith(("Image courtesy", "Satellite composite", "Sources for"))]


def main() -> None:
    if sha(SRT) != SRT_SHA:
        raise SystemExit("the caption file is not the pinned v7.5 file")
    shutil.copyfile(SRT, HERE / "earth-stops.en.srt")
    chapter_text = chapters()
    desc = re.search(r"<!-- PASTE-BEGIN -->\n(.*?)\n<!-- PASTE-END -->",
                     (HERE / "description-youtube-v6.md").read_text(encoding="utf-8"), re.S).group(1)
    if chapter_text not in desc:
        raise SystemExit("the description's chapter lines differ from chapters-v4.json")
    media = HERE / "media"
    film = {
        "schema": "earth-stops.metadata/1", "asset": "film", "platform": "youtube", **UPLOAD,
        "master_sha256": MASTER_SHA, "file": MASTER_FILE, **YOUTUBE,
        "note": "V14 is not a release master; re-pin this file to the accepted master",
        "search_phrase": "what would happen if Earth stopped rotating", "demand": "demand: not researched",
        "title": "What Would Happen If Earth Stopped Rotating?",
        "title_options": ["What Would Happen If Earth Stopped Rotating?",
                          "What If Earth Stopped Rotating? Three Cases, No Forecast",
                          "If Earth Stopped Rotating: Sun, Sea and Sky in Three Cases"],
        "title_pick_reason": "the contract's title, the search phrase first, true to the film, no forecast promised",
        "thumbnail": "release/media/thumb-1-if-earth-stopped.jpg",
        "thumbnail_options": ["release/media/thumb-1-if-earth-stopped.jpg",
                              "release/media/thumb-2-no-spin-left.jpg",
                              "release/media/thumb-3-three-ways.jpg"],
        "captions": {"file": "release/earth-stops.en.srt", "sha256": SRT_SHA, "language": "en"},
        "hashtags": ["#Earth", "#Space", "#Science"],
        "description_file": "release/description-youtube-v6.md", "description": desc,
        "x_draft": "What would happen if Earth stopped rotating? Three cases, and what the real Earth is doing. #Science",
    }
    put(HERE / "metadata/youtube-film.json", film)
    shorts = {
        1: {"title": "If Earth Had No Spin, Where Would the Sun Go?",
            "first": "If Earth had no spin, would the Sun still move across the sky?\n"
                     "A thought experiment in drawn diagrams. The full film gives the answer.",
            "sources": "Sources: NASA NSSDCA, Earth Fact Sheet; Wikipedia: Ecliptic, Sidereal time.",
            "after": "Post two to four days after the film."},
        2: {"title": "Is Earth Slowing to a Stop?",
            "first": "Is Earth slowing to a stop? Its spin is slowing on average, but not to a standstill.\n"
                     "Tides are the main brake.",
            "sources": "Sources: Measurement of the Earth's rotation: 720 BC to AD 2015 (Proc. R. Soc. A 472: 20160404); "
                       "NASA: Tides; Barker (2025), arXiv 2504.10941. The closing next-film picture is an AI image.",
            "after": "Post after Short 1; it points to the next film."},
    }
    for n, s in shorts.items():
        record = json.loads((media / f"earth-short-{n}.json").read_text())
        same = json.loads((HERE / "short-equivalence-v14.json").read_text())
        if same["v14_sha256"] != MASTER_SHA or same["shorts"][str(n)]["sha256"] != record["sha256"]:
            raise SystemExit(f"short {n} has no equivalence record against V14")
        common = {"schema": "earth-stops.metadata/1", **UPLOAD, "file": record["file"], "sha256": record["sha256"],
                  "cover": f"release/media/cover-short-{n}.jpg", "demand": "demand: not researched",
                  "master_sha256": MASTER_SHA, "cut_from_master_sha256": record["master"]["sha256"],
                  "picture_against_v14": "release/short-equivalence-v14.json",
                  "timing": s["after"]}
        body = "\n\n".join([s["first"], s["sources"], "\n".join(SHORT_CREDITS)])
        put(HERE / f"metadata/youtube-short-{n}.json", {
            **common, **YOUTUBE, "asset": f"short-{n}", "platform": "youtube", "title": s["title"],
            "description": body + "\n\n#Earth #Science #Shorts", "hashtags": ["#Earth", "#Science", "#Shorts"]})
        put(HERE / f"metadata/instagram-reel-{n}.json", {
            **common, "asset": f"reel-{n}", "platform": "instagram",
            "caption": body + "\n\n#Earth #Science #Astronomy", "hashtags": ["#Earth", "#Science", "#Astronomy"],
            "ai_label": "turn on the AI label: synthetic voice and AI music"
                        + (", AI image in the preview" if n == 2 else "")})
    put(HERE / "demand.json", {"demand": "demand: not researched",
                               "why": "no free research tool was used and no paid scorer is allowed while spending is zero"})
    for p in sorted((HERE / "metadata").glob("*.json")):
        print(p.name, sha(p))
    for p in (HERE / "chapters-v4.json", HERE / "earth-stops.en.srt"):
        print(p.name, sha(p))


if __name__ == "__main__":
    main()
