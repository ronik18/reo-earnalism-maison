"""Compare a manuscript with the real source text it claims to follow.

Owner rule, 16 Dec 2026: "Ensure we check and compare with the real source text before updating a manuscript so that it
does not cause infringement and affects user experience." A word that reads wrong to a reviewer or a model is not
evidence: the edition is set beside a named source (a scan-backed transcription, a printed edition typed out, a saved
page) first, and a corrected revision is taken only when every changed reading is in that source.

Pure functions over text; nothing here reads the network. The caller saves the source page or text to a file and names
where it came from, so the comparison can be repeated. Letters, marks and digits are compared (NFC); spacing and
punctuation are not, as in prove.exact_text.
"""
import difflib
import hashlib
import html
import re
from pathlib import Path

from .prove import letters

SCHEMA = "eav.source-comparison/1"
CONTEXT = 6          # letters of the new reading's own surroundings that must stand in the source on each side


def source_text_of(raw: str) -> str:
    """The readable text of a saved source: text as it is, an HTML page without its markup, styles and scripts."""
    if "<" in raw and re.search(r"</\w+>", raw):
        raw = re.sub(r"<(style|script)\b[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
        raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return raw


def source_text(path) -> str:
    return source_text_of(Path(path).read_text(encoding="utf-8"))


def sha256_of(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compare(manuscript: str, source: str) -> dict:
    """The manuscript against the source, letter for letter. The source may carry more than the work (a page header, a
    table of contents, the next story): the manuscript is looked for inside it, from the first run of 30 letters the
    two share to the last. Returns {"manuscript_letters", "source_letters", "found" (False when no such run exists),
    "outside_letters" (source letters before and after the work), "differences": [{"manuscript", "source", "near"}]}."""
    a, b = letters(manuscript), letters(source)
    blocks = [m for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks() if m.size >= 30]
    if not blocks:
        return {"manuscript_letters": len(a), "source_letters": len(b), "found": False, "outside_letters": len(b),
                "differences": []}
    first, last = blocks[0], blocks[-1]
    start, end = max(0, first.b - first.a), min(len(b), last.b + last.size + (len(a) - last.a - last.size))
    body = b[start:end]
    diffs = [{"manuscript": a[i1:i2], "source": body[j1:j2], "near": a[max(0, i1 - 15):i2 + 15]}
             for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, body, autojunk=False).get_opcodes()
             if tag != "equal"]
    return {"manuscript_letters": len(a), "source_letters": len(b), "found": True,
            "outside_letters": len(b) - len(body), "differences": diffs}


def unsupported_changes(old: str, new: str, source: str, context: int = CONTEXT) -> list:
    """The readings a corrected text introduces that the source does not have. Each place the new text differs from the
    old is taken with `context` letters of the new text on each side; that stretch must stand in the source as it is.
    Returns [{"old", "new", "near"}] for each that does not; [] when every changed reading is in the source."""
    a, b, src = letters(old), letters(new), letters(source)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        window = b[max(0, j1 - context):j2 + context]
        if window not in src:
            out.append({"old": a[i1:i2], "new": b[j1:j2], "near": b[max(0, j1 - 15):j2 + 15]})
    return out


def record(manuscript_path, manuscript_text, source_path, name, url=None, changes=None, now=None) -> dict:
    """The comparison as a record that can be kept with the title: what was compared (both by sha256), where the source
    was read, and the result. `changes` is the unsupported_changes list of a corrected revision, when there is one."""
    source = source_text(source_path)
    got = compare(manuscript_text, source)
    doc = {"schema": SCHEMA, "manuscript": {"file": Path(manuscript_path).name, "sha256": sha256_of(manuscript_path)},
           "compared_with": {"name": name, "url": url, "file": Path(source_path).name, "sha256": sha256_of(source_path)},
           "result": got, "agrees": bool(got["found"] and not got["differences"])}
    if changes is not None:
        doc["unsupported_changes"] = changes
    if now:
        doc["at"] = now
    return doc
