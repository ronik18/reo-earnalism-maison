#!/usr/bin/env python3
"""The text half of the Earth film's release pack for private master V13: chapters, the caption copy and one metadata
file per asset and platform (skills/earnalism-audiovisual/references/release-pack.md). No network.

    python3 -I production/audiovisual/earth-stops/release/make_pack.py

Writes chapters-v3.json, earth-stops.en.srt, demand.json and metadata/*.json. It refuses if a chapter start is not a
shot cut of V13 or the caption file is not the pinned one. Nothing here is reviewed, approved or published.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = HERE.parent
MASTER_SHA = "b3065a0dca32c5748b5f4e5d3d9b0dfd968a8602b61cc869701a4ca8b2d12a59"
SRT = TITLE / "captions/earth-stops-v7.5.en.srt"
SRT_SHA = "cfa0a9c5c0aa37d73b8e46bad3f777e92b7058d4f0bbbc2a4b5eaec525eb47a6"
EDL = TITLE / "master-v13/edl/edl-v13-master.json"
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
            raise SystemExit(f"chapter {c['title']!r} does not start on its shot cut in V13")
        out.append({k: c[k] for k in ("index", "start_s", "label", "title", "first_shot")})
    text = "\n".join(f"{c['label']} {c['title']}" for c in out)
    put(HERE / "chapters-v3.json", {
        "schema": "earth-stops.chapters/1", "status": "checked against the shot cuts of V13; not reviewed",
        "master_sha256": MASTER_SHA, "film_seconds": SECONDS, "film_end_label": "9:15",
        "edl_sha256": sha(EDL), "chapters": out, "youtube_text": text})
    return text


UPLOAD = {"made_for_kids": False, "altered_or_synthetic_content": True, "website_link": None,
          "publication": "not authorised; the owner's release decision and timing"}

CREDITS = json.loads((TITLE / "rights/disclosure.json").read_text(encoding="utf-8"))["description_credits"]
# The Shorts use no photograph and no 2012 composite, so those two credit lines and the film's source pointer are left out.
SHORT_CREDITS = [c for c in CREDITS if not c.startswith(("Image courtesy", "Satellite composite", "Sources for"))]


def main() -> None:
    if sha(SRT) != SRT_SHA:
        raise SystemExit("the caption file is not the pinned v7.5 file")
    shutil.copyfile(SRT, HERE / "earth-stops.en.srt")
    chapter_text = chapters()
    desc = re.search(r"<!-- PASTE-BEGIN -->\n(.*?)\n<!-- PASTE-END -->",
                     (HERE / "description-youtube-v5.md").read_text(encoding="utf-8"), re.S).group(1)
    if chapter_text not in desc:
        raise SystemExit("the description's chapter lines differ from chapters-v3.json")
    media = HERE / "media"
    film = {
        "schema": "earth-stops.metadata/1", "asset": "film", "platform": "youtube", **UPLOAD,
        "master_sha256": MASTER_SHA, "note": "V13 is not a release master; re-pin this file to the accepted master",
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
        "description_file": "release/description-youtube-v5.md", "description": desc,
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
        common = {"schema": "earth-stops.metadata/1", **UPLOAD, "file": record["file"], "sha256": record["sha256"],
                  "cover": f"release/media/cover-short-{n}.jpg", "demand": "demand: not researched",
                  "timing": s["after"]}
        body = "\n\n".join([s["first"], s["sources"], "\n".join(SHORT_CREDITS)])
        put(HERE / f"metadata/youtube-short-{n}.json", {
            **common, "asset": f"short-{n}", "platform": "youtube", "title": s["title"],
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
    for p in (HERE / "chapters-v3.json", HERE / "earth-stops.en.srt"):
        print(p.name, sha(p))


if __name__ == "__main__":
    main()
