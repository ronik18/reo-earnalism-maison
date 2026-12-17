#!/usr/bin/env python3
"""Split the approved reading copy of script v7 into narration passages, one per spoken paragraph, word for word.

Writes voice/passages-v1.json. Nothing is sent anywhere. The text of each passage is the paragraph exactly as the
reading copy has it; the file refuses to be written if the word count is not the approved 1,393 or the reading copy's
hash is not the approved one. Run from anywhere: python3 make_passages.py [--check]
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
READING = HERE.parents[3] / "docs/media-studio/flagship/earth-stops/script-v7-reading.md"
OUT = HERE / "passages-v1.json"
APPROVED_READING_SHA256_PREFIX = "de0f10077f7a"     # full hash in the title's decisions.jsonl (owner_decision, 17 Dec 2026)
APPROVED_WORDS = 1393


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
    return {"schema": "earth-stops.passages/1", "source": "docs/media-studio/flagship/earth-stops/script-v7-reading.md",
            "source_sha256": digest, "words": words, "characters": sum(p["characters"] for p in out), "passages": out}


if __name__ == "__main__":
    doc = passages()
    text = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print("passages-v1.json matches the reading copy" if same else "STOP: passages-v1.json differs from the reading copy")
        raise SystemExit(0 if same else 1)
    OUT.write_text(text, encoding="utf-8")
    for p in doc["passages"]:
        print(p["id"], f'{p["words"]:4d} words {p["characters"]:5d} chars', p["heading"], "|", p["text"][:50])
    print("total", doc["words"], "words", doc["characters"], "characters ->", OUT.name)
