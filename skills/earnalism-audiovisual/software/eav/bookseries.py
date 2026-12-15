"""A book manuscript to a series scaffold: the chapter split, the outline, one verbatim cited script per chapter, and the
check that a script still says what the book says.

The scaffold writes text only: `outline.md` (schema `eav.series-outline/1`), `episodes/NN.md`, `chapters/NN.txt` (each
chapter's text exactly as the scripts were verified against it) and `manifest.json` (schema `eav.series-manifest/1`: the
sha256 of each chapter text and of the manuscript; a claims ledger's source must be its film's chapter there). It never
writes the reviewer's `factcheck.json` or the owner's rights sign-off; `series.build_series` keeps waiting on them. The chapter
heading is data (a regex with named groups `n` and `title`), so no title lives in this code.

Each chapter becomes one episode with the same number and one outline source `{"n": chapter n, "ref":
"<source_ref>#chapter-<n>"}`. Every block of the chapter is copied verbatim and ends with that source's marker `[n]`;
the owner's story lines go in as `<!-- story -->` blocks (no claim, no citation): the first at the very start
(the introduction: what the chapter covers), before the chapter-name lines (the chapter's own heading blocks), the last at
the end (the pointer), the ones between spread over the section breaks."""
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from . import claims, series

_HEADING = re.compile(r"^#{1,3}[ \t]+\S")
_TRAILING = re.compile(r"(?:[ \t]*\[\d+\])+[ \t]*\Z")
_MARKER = series.MARKER


@dataclass
class Chapter:
    n: int
    title: str
    text: str


# ------------------------------------------------------------------------------------------------ the split
# The heading regex is compiled with re.ASCII (so `\d` is [0-9]); still prefer [0-9] and anchor it (^...$) in the regex you pass.
def _lines(text: str) -> list[str]:
    return str(text).lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n").split("\n")


def _heads(lines: list[str], heading_re: str) -> list[tuple[int, int, str]]:
    try:
        rx = re.compile(heading_re, re.ASCII)   # \d, \w, \s match ASCII only: a body line in another script never heads a chapter
    except re.error as e:
        raise ValueError(f"the chapter heading regex is invalid: {e}") from e
    if not {"n", "title"} <= set(rx.groupindex):
        raise ValueError("the chapter heading regex needs the named groups (?P<n>...) and (?P<title>...)")
    heads = []
    for i, ln in enumerate(lines):
        m = rx.match(ln)
        if not m:
            continue
        if not re.fullmatch(r"[0-9]+", m.group("n") or ""):
            raise ValueError(f"line {i + 1}: the chapter number {m.group('n')!r} is not an ASCII integer")
        n = int(m.group("n"))
        title = (m.group("title") or "").strip()
        if not title:
            raise ValueError(f"line {i + 1}: chapter {n} has an empty title")
        if heads and n <= heads[-1][1]:
            raise ValueError(f"line {i + 1}: chapter numbers must strictly increase, got {n} after {heads[-1][1]}")
        heads.append((i, n, title))
    if not heads:
        raise ValueError("no chapter heading matches the heading regex")
    return heads


def split_chapters(text: str, heading_re: str) -> list[Chapter]:
    lines = _lines(text)
    heads = _heads(lines, heading_re)
    out = []
    for k, (i, n, title) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        out.append(Chapter(n, title, "\n".join(lines[i + 1:end]).strip("\n")))
    return out


def front_matter(text: str, heading_re: str) -> str:
    """What precedes the first chapter heading (title page, preface): never a chapter."""
    lines = _lines(text)
    return "\n".join(lines[:_heads(lines, heading_re)[0][0]]).strip("\n")


# ------------------------------------------------------------------------------------------------ blocks
def _blocks(lines: list[str]) -> list[dict]:
    """Blocks {kind: heading|paragraph|verse, lines} the way `sources.parse_markdown` cuts them: a blank line, a heading line
    (in column 0; an indented `#` line is plain text there too) and the change between `>` lines and plain lines each end a
    block."""
    out, cur, kind = [], [], None

    def flush():
        nonlocal cur, kind
        if cur:
            out.append({"kind": kind, "lines": cur})
        cur, kind = [], None

    for raw in lines:
        ln = raw.rstrip()
        verse = ln.lstrip().startswith(">") and not ln.startswith(("\t", "    "))
        if not ln.strip():
            flush()
        elif not verse and _HEADING.match(ln):    # as sources.parse_markdown: a heading starts in column 0 with 1-3 `#`
            flush()
            out.append({"kind": "heading", "lines": [ln]})
        else:
            k = "verse" if verse else "paragraph"
            if k != kind:
                flush()
            kind = k
            cur.append(ln)
    flush()
    return out


def _chapter_blocks(text: str) -> list[dict]:
    return _blocks(_lines(text))


def _script_blocks(text: str) -> list[dict]:
    """The script's blocks, `story` set on the block under a `<!-- story -->` marker line (the marker itself is not text);
    as in `series.parse_script`, the marker belongs to the next block even across blank lines."""
    out, cur, pending = [], [], False

    def flush():
        nonlocal cur, pending
        if cur:
            for k, b in enumerate(_blocks(cur)):
                b["story"] = pending and k == 0
                out.append(b)
            pending = False
        cur = []

    for ln in _lines(text):
        if series.STORY.match(ln):
            flush()
            pending = True
        elif not ln.strip():
            flush()
        else:
            cur.append(ln)
    flush()
    return out


def _text(b: dict) -> str:
    return claims.norm("\n".join(b["lines"]))


def verbatim_problems(script_text: str, chapter_text: str, strict: bool = False) -> list[str]:
    """Every spoken block of the script (story blocks are not book text and are skipped) must be a block of the chapter,
    word for word. Compared with `claims.norm` (NFC, whitespace runs collapsed) and nothing else: a curly quote, a dash or a
    no-break space that became its straight or plain twin is an edit. The trailing citation markers are not text.
    Returns one line per block that is not in the chapter. By default a chapter block the script leaves out is not a problem.
    With strict=True it also reports (a) every chapter block missing from the script's spoken blocks (a cited paragraph
    rewritten as a story block is missing), (b) spoken blocks out of chapter order, (c) a chapter block used twice."""
    book = [_text(b) for b in _chapter_blocks(chapter_text)]
    known = set(book)
    problems, k = [], 0
    used: set[int] = set()
    pos = 0
    for b in _script_blocks(script_text):
        if b["story"]:
            continue
        k += 1
        body = _TRAILING.sub("", "\n".join(b["lines"]))
        t = claims.norm(body)
        if t not in known:
            words = " ".join(body.split())
            problems.append(f"paragraph {k} is not verbatim in the chapter: \"{words[:80]}{'...' if len(words) > 80 else ''}\"")
            continue
        if not strict:
            continue
        ahead = next((i for i in range(pos, len(book)) if book[i] == t and i not in used), None)
        if ahead is not None:
            used.add(ahead)
            pos = ahead + 1
            continue
        earlier = next((i for i, x in enumerate(book) if x == t and i not in used), None)
        if earlier is not None:
            used.add(earlier)
            problems.append(f"script paragraph {k} is out of chapter order (chapter paragraph {earlier + 1})")
        else:
            first = next(i for i, x in enumerate(book) if x == t)
            problems.append(f"chapter paragraph {first + 1} is used twice in the script (script paragraph {k})")
    if strict:
        problems += [f"chapter paragraph {i + 1} is missing from the script: \"{book[i][:40]}\""
                     for i in range(len(book)) if i not in used]
    return problems


def verify_episodes(chapters: list[Chapter], episodes_dir) -> list[str]:
    """The strict check on every `NN.md` of a folder against the chapter with that number. One line per problem, each led
    by the file name; empty when clean. Reads only."""
    d = Path(episodes_dir)
    if not d.is_dir():
        return [f"{d} is not a folder"]
    by_n = {c.n: c for c in chapters}
    files = sorted(p for p in d.iterdir() if p.suffix == ".md")
    if not files:
        return [f"{d} has no episode .md files"]
    problems = []
    for f in files:
        if not re.fullmatch(r"[0-9]+", f.stem):
            problems.append(f"{f.name}: not an episode file name (NN.md)")
        elif int(f.stem) not in by_n:
            problems.append(f"{f.name}: no chapter {int(f.stem)} in the manuscript (chapters {sorted(by_n)})")
        else:
            try:
                text = f.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as e:
                problems.append(f"{f.name}: unreadable: {e}")
                continue
            problems += [f"{f.name}: {p}" for p in verbatim_problems(text, by_n[int(f.stem)].text, strict=True)]
    return problems


def chapter_stats(ch: Chapter) -> tuple[int, int]:
    """(paragraphs, characters) of a chapter, for the split table: a paragraph is any block that is not a heading."""
    return sum(b["kind"] != "heading" for b in _chapter_blocks(ch.text)), len(ch.text)


# ------------------------------------------------------------------------------------------------ the scaffold
def _slots(items: list[dict], first: int) -> list[int]:
    """Where a re-hook may go (insert before items[i]): the section breaks after the first paragraph, else any gap between blocks."""
    heads = [i for i, b in enumerate(items) if b["kind"] == "heading" and i >= first + 2]
    return heads or list(range(first + 2, len(items)))


def _episode(ch: Chapter, lines: list[str]) -> str:
    """The script text of one chapter: its blocks verbatim, each ending with `[n]`, the story lines placed around them. The
    first story line is the introduction (what the chapter covers) and comes first, before the chapter's own heading blocks
    (the chapter-name lines); the last is the pointer at the end; the others are re-hooks inside the chapter."""
    if _MARKER.search(ch.text):
        raise ValueError(f"chapter {ch.n} has text shaped like a citation marker ({_MARKER.search(ch.text).group(0).strip()}); "
                         "the series would read it as a source, so rewrite that spot in the book or scaffold by hand")
    items = _chapter_blocks(ch.text)
    first = next((i for i, b in enumerate(items) if b["kind"] != "heading"), None)
    if first is None:
        raise ValueError(f"chapter {ch.n} has no paragraph to speak")
    for ln in lines:
        if not isinstance(ln, str) or not ln.strip() or "\n" in ln or _MARKER.search(ln):
            raise ValueError(f"chapter {ch.n}: a story line must be one non-empty line with no [n] marker, got {ln!r}")
    promise = lines[:1]
    pointer = lines[-1:] if len(lines) > 1 else []
    rehooks = lines[1:-1]
    slots = _slots(items, first)
    if len(rehooks) > len(slots):
        raise ValueError(f"chapter {ch.n} has {len(slots)} place(s) for a re-hook and {len(rehooks)} were given; "
                         "give fewer story lines")
    at = {slots[int((j + 0.5) * len(slots) / len(rehooks))]: ln for j, ln in enumerate(rehooks)} if rehooks else {}
    mark = f" [{ch.n}]"
    out = [f"<!-- story -->\n{promise[0]}"] if promise else []      # the introduction opens the script, before the chapter-name lines
    for i, b in enumerate(items):
        if i in at:
            out.append(f"<!-- story -->\n{at[i]}")
        out.append("\n".join(b["lines"][:-1] + [b["lines"][-1] + mark]))
    if pointer:
        out.append(f"<!-- story -->\n{pointer[0]}")
    return "\n\n".join(out) + "\n"


def scaffold(chapters: list[Chapter], out_dir, *, title: str, language: str, source_ref: str,
             story: dict[int, list[str]] | None = None, only: set[int] | None = None,
             manuscript_sha256: str | None = None) -> dict:
    """Write `outline.md`, `episodes/NN.md`, `chapters/NN.txt` and `manifest.json` under out_dir for the chapters (or just
    those numbered in `only`) and return {"episodes": [n, ...], "outline": Path, "manifest": Path}. `chapters/NN.txt` holds
    `Chapter.text` as UTF-8 bytes, unchanged (no newline translation), so its sha256 is the manifest row's and the one a
    claims ledger pins; `manuscript_sha256` (the manuscript file's bytes, or None) is recorded as given. Everything is
    checked before anything is written; an existing file is never overwritten; the manifest is written last, so its
    presence means a whole scaffold. Writes no fact-check and no rights file."""
    for what, v in (("title", title), ("language", language), ("source_ref", source_ref)):
        if not isinstance(v, str) or not v.strip():
            raise ValueError(f"scaffold needs a {what}")
    if manuscript_sha256 is not None and not (isinstance(manuscript_sha256, str)
                                              and re.fullmatch(r"[0-9a-f]{64}", manuscript_sha256)):
        raise ValueError("manuscript_sha256 must be 64 lowercase hex digits or None")
    nums = [c.n for c in chapters]
    if not chapters or any(type(n) is not int for n in nums) or any(a >= b for a, b in zip(nums, nums[1:])):
        raise ValueError("chapter numbers must be integers that strictly increase")
    story = dict(story or {})
    for n in story:
        if n not in nums:
            raise ValueError(f"story lines are for chapter {n}, which is not in the manuscript (chapters {nums})")
    if only is not None:
        missing = sorted(set(only) - set(nums))
        if missing or not only:
            raise ValueError(f"--only asks for chapter {missing[0] if missing else '(none)'}; the manuscript has {nums}")
    chosen = [c for c in chapters if only is None or c.n in only]
    width = max(2, len(str(max(nums))))       # from the whole book, so a partial run names files like a full one
    refs = {c.n: f"{source_ref}#chapter-{c.n}" for c in chosen}
    scripts = {}
    for c in chosen:
        text = _episode(c, story.get(c.n) or [])
        name = f"episodes/{c.n:0{width}d}.md"
        series.parse_script(text, refs, name=name)                       # the series must accept what is written
        if (bad := verbatim_problems(text, c.text)):
            raise ValueError(f"{name} drifted from chapter {c.n}: {bad[0]}")
        scripts[c.n] = (name, text)
    outline = {"schema": series.OUTLINE_SCHEMA, "title": title.strip(), "language": language,
               "episodes": [{"n": c.n, "title": c.title, "script": scripts[c.n][0]} for c in chosen],
               "sources": [{"n": c.n, "ref": refs[c.n]} for c in chosen]}
    notes = (f"Scaffolded from {source_ref}: one episode per chapter, every paragraph verbatim and cited to its chapter. "
             "These notes are never spoken. The reviewer's factcheck.json and the owner's sign-off come separately.")
    texts = {c.n: (f"chapters/{c.n:0{width}d}.txt", c.text.encode("utf-8")) for c in chosen}
    manifest = {"schema": claims.MANIFEST_SCHEMA, "title": title.strip(), "source_ref": source_ref,
                "manuscript_sha256": manuscript_sha256,
                "chapters": [{"n": n, "file": name, "sha256": hashlib.sha256(raw).hexdigest()}
                             for n, (name, raw) in texts.items()]}
    out = Path(out_dir)
    targets = ([out / "outline.md", out / "manifest.json"] + [out / n for n, _ in scripts.values()]
               + [out / n for n, _ in texts.values()])
    for t in targets:
        if t.exists() or t.is_symlink():
            raise ValueError(f"{t} already exists; the scaffold never overwrites (use a new --out folder)")
    (out / "episodes").mkdir(parents=True, exist_ok=True)
    (out / "chapters").mkdir(parents=True, exist_ok=True)
    for name, text in scripts.values():
        with open(out / name, "x", encoding="utf-8", newline="\n") as f:
            f.write(text)
    for name, raw in texts.values():
        with open(out / name, "xb") as f:                                # bytes: exactly what the manifest hashes
            f.write(raw)
    with open(out / "outline.md", "x", encoding="utf-8", newline="\n") as f:
        f.write("---\n" + json.dumps(outline, ensure_ascii=False, indent=2) + "\n---\n\n" + notes + "\n")
    with open(out / "manifest.json", "x", encoding="utf-8", newline="\n") as f:   # last: its presence means a whole scaffold
        f.write(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return {"episodes": [c.n for c in chosen], "outline": out / "outline.md", "manifest": out / "manifest.json"}
