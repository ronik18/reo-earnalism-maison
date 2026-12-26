#!/usr/bin/env python3
"""Split the approved reading copy of script v7 into narration passages, one per spoken paragraph, word for word.

Writes voice/passages-v2.json (script v7.1) by default, voice/passages-v1.json (script v7) with --version 1. Nothing is sent anywhere. The text of each passage is the paragraph exactly as the
reading copy has it; the file refuses to be written if the word count is not the approved count or the reading copy's
hash is not the approved one. Run from anywhere: python3 make_passages.py [--version 1|2|3|4|5|6] [--check]
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FLAGSHIP = HERE.parents[3] / "docs/media-studio/flagship/earth-stops"
# version 1: script v7 as approved ("Approve script v7"); version 2: script v7.1, the same text with the owner's wording
# for the Moon's day (17 Dec 2026); version 3: script v7.2, v7.1 with the eleven wording changes the owner approved on
# 17 Dec 2026 (same twelve passages; seven of them change). Full hashes are in the title's decisions.jsonl. Default is the newest.
VERSIONS = {"1": ("script-v7-reading.md", "passages-v1.json", "de0f10077f7a", 1393),
            "2": ("script-v7.1-reading.md", "passages-v2.json", "3007c192defd", 1395),
            "3": ("script-v7.2-reading.md", "passages-v3.json", "5905c281dda0", 1369),
            "4": ("script-v7.3-reading.md", "passages-v4.json", "c36deced6c26", 1362),
            # version 5: script v7.4, v7.3 with one sentence of passage 8 in the owner's wording (17 Dec 2026)
            "5": ("script-v7.4-reading.md", "passages-v5.json", "9b2cd14cb7f2", 1358),
            # version 6: script v7.5, v7.4 with the owner's word "partly" in S43 (18 Dec 2026)
            "6": ("script-v7.5-reading.md", "passages-v6.json", "60e0a6105ec9", 1359)}
VERSION = sys.argv[sys.argv.index("--version") + 1] if "--version" in sys.argv else "2"
READING_NAME, OUT_NAME, APPROVED_READING_SHA256_PREFIX, APPROVED_WORDS = VERSIONS[VERSION]
READING = FLAGSHIP / READING_NAME
OUT = HERE / OUT_NAME


def passages():
    raw = READING.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if not digest.startswith(APPROVED_READING_SHA256_PREFIX):
        raise SystemExit(f"STOP: the reading copy's sha256 {digest[:12]} is not the approved {APPROVED_READING_SHA256_PREFIX}")
    out, heading, seen_first_heading = [], None, False
    for block in re.split(r"\n\s*\n", raw.decode("utf-8")):
        block = block.strip()
        if not block:
            continue
        if block.startswith("#"):
            seen_first_heading = block.startswith("## ") or seen_first_heading
            heading = block.lstrip("# ").strip() if block.startswith("##") else heading
            continue
        if not seen_first_heading:          # the note under the title is not spoken
            continue
        text = " ".join(block.split())
        out.append({"id": f"p{len(out) + 1:02d}", "heading": heading, "text": text, "words": len(text.split()),
                    "characters": len(text), "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()})
    words = sum(p["words"] for p in out)
    if words != APPROVED_WORDS:
        raise SystemExit(f"STOP: {words} spoken words, the approved script has {APPROVED_WORDS}")
    return {"schema": "earth-stops.passages/1", "source": f"docs/media-studio/flagship/earth-stops/{READING_NAME}",
            "source_sha256": digest, "words": words, "characters": sum(p["characters"] for p in out), "passages": out}


if __name__ == "__main__":
    doc = passages()
    text = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print(f"{OUT_NAME} matches the reading copy" if same else f"STOP: {OUT_NAME} differs from the reading copy")
        raise SystemExit(0 if same else 1)
    OUT.write_text(text, encoding="utf-8")
    for p in doc["passages"]:
        print(p["id"], f'{p["words"]:4d} words {p["characters"]:5d} chars', p["heading"], "|", p["text"][:50])
    print("total", doc["words"], "words", doc["characters"], "characters ->", OUT.name)
